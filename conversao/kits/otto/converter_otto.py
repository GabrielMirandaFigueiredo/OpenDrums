#!/usr/bin/env python3
"""Conversor OTTO: DrumGizmo (WAV multicanal + XML) -> pack OpenDrums.

Frentes: garage-kit (ShittyKit) e metal-kit (CrocellKit). Leitor em
drumgizmo_reader.py (reutilizável p/ Extreme/Aasimonster2).

Regras (decisões aprovadas, README de conversao/):
- Sem normalização/EQ/resample/trim: SR/bit depth nativos; cada canal
  do WAV vira stem FLAC mono bit-exato (ffmpeg channelmap, verificado
  por hash de PCM em amostra) ou par estéreo (overhead/room) idem.
  Única aritmética: decode M/S da sala do ShittyKit
  (L=(M+S)/2, R=(M-S)/2, arredondamento <=0,5 LSB de 24 bits).
- Roles: close (mic próprio), overhead, room, bleed (close de outra
  peça). OH center do Crocell = stem mono role overhead (extra).
- Ganho só em gain_db (calibração método Studio, CALIBRACAO-GANHOS.md);
  áudio intocado. Balanceamento OH/sala do Garage vai no gain_db.
- Streaming por arquivo, jobs<=2 (VM apertada). Nada do zip é executado:
  só WAV/XML/texto são lidos.

Uso:
  python3 converter_otto.py garage|metal [--jobs 2] [--so-inspecionar]
Saídas: packs/<kit>-kit e packs/<kit>-kit-sem-bleed (hardlinks locais
declarados no relatório; kit.json próprio sem stems bleed).
"""
import argparse, hashlib, json, math, os, shutil, struct, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from drumgizmo_reader import read_kit, find_kit_xml  # noqa: E402

ROOT = Path.home() / "workspace/opendrums"
THRESH = 10 ** (-60 / 20)

# ---------------------------------------------------------------- WAV ----
def wav_info(path):
    """Cabeçalho RIFF/RF64: fmt + data, sem ler o áudio."""
    with open(path, "rb") as f:
        head = f.read(12)
        if head[:4] not in (b"RIFF", b"RF64") or head[8:12] != b"WAVE":
            raise ValueError(f"não é WAV: {path}")
        rf64_data = None
        fmt = None
        while True:
            ch = f.read(8)
            if len(ch) < 8:
                break
            cid, size = ch[:4], struct.unpack("<I", ch[4:])[0]
            if cid == b"ds64":
                d = f.read(size)
                rf64_data = struct.unpack("<Q", d[8:16])[0]
                if size % 2: f.read(1)
            elif cid == b"fmt ":
                d = f.read(size)
                audio_fmt, channels, sr = struct.unpack("<HHI", d[:8])
                bits = struct.unpack("<H", d[14:16])[0]
                if audio_fmt == 0xFFFE and len(d) >= 40:  # extensible
                    audio_fmt = struct.unpack("<H", d[24:26])[0]
                fmt = dict(format=audio_fmt, channels=channels,
                           sample_rate=sr, bits=bits)
                if size % 2: f.read(1)
            elif cid == b"data":
                data_bytes = rf64_data if (size == 0xFFFFFFFF and rf64_data) else size
                fmt.update(data_offset=f.tell(), data_bytes=data_bytes)
                break
            else:
                f.seek(size + (size % 2), 1)
    fmt["frames"] = fmt["data_bytes"] // (fmt["channels"] * (fmt["bits"] // 8))
    return fmt


def iter_pcm(path, info, chunk_frames=32768):
    """Yield float64 (frames, canais) normalizado, streaming."""
    ch, bits, fmt = info["channels"], info["bits"], info["format"]
    bps = bits // 8
    remaining = info["frames"]
    with open(path, "rb") as f:
        f.seek(info["data_offset"])
        while remaining > 0:
            n = min(chunk_frames, remaining)
            raw = f.read(n * ch * bps)
            if len(raw) < n * ch * bps:
                n = len(raw) // (ch * bps)
                raw = raw[: n * ch * bps]
            if fmt == 3:  # float
                a = np.frombuffer(raw, dtype="<f4" if bits == 32 else "<f8")
                yield a.reshape(n, ch).astype(np.float64)
            elif bits == 16:
                a = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
                yield a.reshape(n, ch)
            elif bits == 24:
                b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
                v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8)
                     | (b[:, 2].astype(np.int32) << 16))
                v = np.where(v >= 1 << 23, v - (1 << 24), v)
                yield (v.astype(np.float64) / 8388608.0).reshape(n, ch)
            elif bits == 32:
                a = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
                yield a.reshape(n, ch)
            else:
                raise ValueError(f"WAV bits={bits} fmt={fmt} não suportado: {path}")
            remaining -= n


def stem_stats(path, info, stems):
    """Pico/RMS/DC/silêncios por stem numa passada streaming.
    stems: [{role,name,channels,kind,src:[índices]}] kind mono|stereo|ms."""
    acc = [dict(peak=0.0, sumsq=0.0, s=0.0, n=0, first=None, last=0)
           for _ in stems]
    pos = 0
    for block in iter_pcm(path, info):
        for a, st in zip(acc, stems):
            if st["kind"] == "ms":
                m, s = block[:, st["src"][0]], block[:, st["src"][1]]
                sig = np.stack([(m + s) / 2, (m - s) / 2], axis=1)
            else:
                sig = block[:, st["src"]]
            a["peak"] = max(a["peak"], float(np.max(np.abs(sig))) if sig.size else 0.0)
            a["sumsq"] += float(np.dot(sig.ravel(), sig.ravel()))
            a["s"] += float(np.sum(sig)); a["n"] += sig.size
            above = np.flatnonzero(np.max(np.abs(sig), axis=1) > THRESH)
            if len(above):
                if a["first"] is None: a["first"] = pos + int(above[0])
                a["last"] = pos + int(above[-1])
        pos += block.shape[0]
    sr, frames = info["sample_rate"], info["frames"]
    out = []
    for a in acc:
        out.append({
            "peak_dbfs": round(20 * math.log10(a["peak"]), 2) if a["peak"] > 0 else None,
            "rms_dbfs": round(10 * math.log10(a["sumsq"] / a["n"]), 2) if a["sumsq"] > 0 else None,
            "dc": round(a["s"] / a["n"], 6) if a["n"] else 0.0,
            "lead_silence_ms": round(1000 * (a["first"] or 0) / sr, 2),
            "tail_silence_ms": round(1000 * (frames - 1 - a["last"]) / sr, 2),
            "empty": a["peak"] == 0.0,
        })
    return out


def encode_stems(wav_path, stems, dests, level=8):
    """Um ffmpeg por take: channelmap bit-exato / pan só p/ decode M/S."""
    n = len(stems)
    parts = [f"[0:a]asplit={n}" + "".join(f"[a{i}]" for i in range(n))]
    for i, st in enumerate(stems):
        if st["kind"] == "ms":
            m, s = st["src"]
            parts.append(f"[a{i}]pan=stereo|c0=0.5*c{m}+0.5*c{s}|c1=0.5*c{m}-0.5*c{s}[o{i}]")
        elif st["channels"] == 2:
            parts.append(f"[a{i}]channelmap=map={st['src'][0]}|{st['src'][1]}:channel_layout=stereo[o{i}]")
        else:
            parts.append(f"[a{i}]channelmap=map={st['src'][0]}:channel_layout=mono[o{i}]")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(wav_path),
           "-filter_complex", ";".join(parts)]
    for i, d in enumerate(dests):
        cmd += ["-map", f"[o{i}]", "-c:a", "flac",
                "-compression_level", str(level), str(d)]
    subprocess.run(cmd, check=True)


def _take_job(job):
    """Processa um take: stats + encode. Roda em processo filho (jobs<=2)."""
    wav, stems, dests, level = job
    info = wav_info(wav)
    stats = stem_stats(wav, info, stems)
    encode_stems(wav, stems, dests, level)
    return info, stats, [os.path.getsize(d) for d in dests]


# ------------------------------------------------------------- calibração --
PANS = {"kick": 0.0, "snare": -0.08, "tom1": -0.25, "tom2": -0.10,
        "floor1": 0.15, "floor2": 0.30, "hihat": -0.35, "crash1": 0.35,
        "crash2": -0.35, "crash3": 0.10, "ride": 0.30, "china1": -0.45,
        "china2": 0.45, "splash1": -0.20, "splash2": 0.20}
# alvos de pico somado vel127 (método Studio; extras = proposta registrada)
TARGETS = {"kick": -11.0, "snare": -10.5, "tom1": -12.0, "tom2": -11.8,
           "floor1": -11.5, "floor2": -11.0, "hihat": -16.0,
           "crash1": -12.5, "crash2": -13.5, "crash3": -13.5,
           "ride": -15.0, "china1": -13.0, "china2": -13.0,
           "splash1": -14.0, "splash2": -14.0}


def pan_gains(pan):
    ang = (max(-1.0, min(1.0, pan)) + 1.0) * 0.25 * math.pi
    return math.cos(ang), math.sin(ang)


def summed_stats(wav, info, stems, piece_id, stem_gain_db):
    """Soma como o motor: close/bleed com pan da peça, OH/room nos buses.
    Devolve pico/RMS100/RMS do take somado (antes do gain de peça/art)."""
    gl, gr = pan_gains(PANS.get(piece_id, 0.0))
    peak = sumsq = sumsq100 = 0.0
    n100 = info["sample_rate"] // 10
    pos = 0
    for block in iter_pcm(wav, info):
        L = np.zeros(block.shape[0]); R = np.zeros(block.shape[0])
        for st in stems:
            g = 10 ** (stem_gain_db(st) / 20)
            if st["kind"] == "ms":
                m, s = block[:, st["src"][0]], block[:, st["src"][1]]
                L += g * (m + s) / 2; R += g * (m - s) / 2
            elif st["channels"] == 2:
                L += g * block[:, st["src"][0]]; R += g * block[:, st["src"][1]]
            elif st["role"] == "overhead":  # OH center mono: bus, centro
                L += g * block[:, st["src"][0]] * math.sqrt(0.5)
                R += g * block[:, st["src"][0]] * math.sqrt(0.5)
            else:
                L += g * gl * block[:, st["src"][0]]
                R += g * gr * block[:, st["src"][0]]
        peak = max(peak, float(np.max(np.abs(L))), float(np.max(np.abs(R))))
        sumsq += float(np.dot(L, L) + np.dot(R, R))
        if pos < n100:
            k = min(n100 - pos, len(L))
            sumsq100 += float(np.dot(L[:k], L[:k]) + np.dot(R[:k], R[:k]))
        pos += block.shape[0]
    frames = info["frames"]
    db = lambda x: round(20 * math.log10(max(x, 1e-9)), 2)
    return {"peak_dbfs": db(peak),
            "rms_dbfs": db(math.sqrt(sumsq / (2 * frames))),
            "rms100_dbfs": db(math.sqrt(sumsq100 / (2 * min(n100, frames))))}


def summed_block(wav, info, stems, piece_id, gain_db_total, pos, n):
    """Bloco [pos,pos+n) da soma de um take (zeros alem do fim)."""
    gl, gr = pan_gains(PANS.get(piece_id, 0.0))
    L = np.zeros(n); R = np.zeros(n)
    if pos >= info["frames"]:
        return L, R
    # le so o trecho necessario (seek por frame)
    ch, bits = info["channels"], info["bits"]
    bps = bits // 8
    take_n = min(n, info["frames"] - pos)
    with open(wav, "rb") as f:
        f.seek(info["data_offset"] + pos * ch * bps)
        raw = f.read(take_n * ch * bps)
    if info["format"] == 3:
        block = np.frombuffer(raw, dtype="<f4").reshape(take_n, ch).astype(np.float64)
    elif bits == 24:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8)
             | (b[:, 2].astype(np.int32) << 16))
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        block = (v.astype(np.float64) / 8388608.0).reshape(take_n, ch)
    elif bits == 16:
        block = (np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0).reshape(take_n, ch)
    else:
        block = (np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0).reshape(take_n, ch)
    g0 = 10 ** (gain_db_total / 20)
    for st in stems:
        g = g0 * 10 ** (st["gain_db"] / 20)
        if st["kind"] == "ms":
            m, sd = block[:, st["src"][0]], block[:, st["src"][1]]
            L[:take_n] += g * (m + sd) / 2; R[:take_n] += g * (m - sd) / 2
        elif st["channels"] == 2:
            L[:take_n] += g * block[:, st["src"][0]]
            R[:take_n] += g * block[:, st["src"][1]]
        elif st["role"] == "overhead":
            L[:take_n] += g * math.sqrt(0.5) * block[:, st["src"][0]]
            R[:take_n] += g * math.sqrt(0.5) * block[:, st["src"][0]]
        else:
            L[:take_n] += g * gl * block[:, st["src"][0]]
            R[:take_n] += g * gr * block[:, st["src"][0]]
    return L, R


def worst_case_peak(events):
    """events: [(wav, info, stems, piece_id, gain_db_total)] disparados
    juntos em t=0 (vel127, camada do topo). Pico real da soma."""
    total = max(e[1]["frames"] for e in events)
    peak = 0.0
    for pos in range(0, total, 32768):
        n = min(32768, total - pos)
        L = np.zeros(n); R = np.zeros(n)
        for wav, info, stems, pid, gdb in events:
            l, r = summed_block(wav, info, stems, pid, gdb, pos, n)
            L += l; R += r
        peak = max(peak, float(np.max(np.abs(L))), float(np.max(np.abs(R))))
    return round(20 * math.log10(max(peak, 1e-9)), 2)


# --------------------------------------------------------------- camadas ---
def layers_from_velocity_groups(inst):
    """Grupos fixos (formato antigo) -> camadas 1..127 contíguas."""
    by_name = {s["name"]: s for s in inst["samples"]}
    groups = sorted(inst["velocity_groups"], key=lambda g: g["lower"])
    layers, expect = [], 1
    for i, g in enumerate(groups):
        vel_max = 127 if i == len(groups) - 1 else max(expect, round(g["upper"] * 127))
        layers.append({"vel_min": expect, "vel_max": vel_max,
                       "samples": [by_name[n] for n in g["samplerefs"]]})
        expect = vel_max + 1
    return layers


def layers_from_power(inst):
    """Formato novo (DGEdit): samples contínuos ordenados por `power`
    (sem grupos RR na fonte — medido no CrocellKit: powers formam uma
    rampa contínua). Cada sample vira uma camada (estilo "wave");
    velocity do centro = 127*sqrt(power/power_max) (power ~ energia,
    amplitude ~ sqrt), fronteira na média geométrica entre vizinhos.
    Samples cuja fronteira colapsa no mesmo velocity (topo denso)
    são agrupados como round-robins da mesma camada — powers quase
    iguais, variância de loudness desprezível. Sem redução: todos os
    samples entram; redução é decisão de Gabriel com estes números."""
    samples = sorted(inst["samples"], key=lambda s: s["power"])
    pmax = samples[-1]["power"]
    bounds = []
    for a, b in zip(samples, samples[1:]):
        boundary = math.sqrt(a["power"] * b["power"])
        bounds.append(round(127 * math.sqrt(boundary / pmax)))
    layers, cur, expect = [], [samples[0]], 1
    for i, bound in enumerate(bounds):
        if bound >= expect:  # fecha camada em bound
            layers.append({"vel_min": expect, "vel_max": min(bound, 126),
                           "samples": cur})
            expect = min(bound, 126) + 1
            cur = [samples[i + 1]]
        else:  # colapsou: mesmo velocity -> RR da camada atual
            cur.append(samples[i + 1])
    layers.append({"vel_min": expect, "vel_max": 127, "samples": cur})
    diag = {"samples": len(samples), "layers": len(layers),
            "rr_por_camada": [len(l["samples"]) for l in layers],
            "power_min": samples[0]["power"], "power_max": pmax}
    return layers, diag


# ------------------------------------------------------------------ pack ---
ART_OFFSETS = {  # relativo à articulação principal (método Studio)
    "rimshot": -3.5, "sidestick": -6.0, "whisker": -12.0,
    "closed-tip": -4.0, "open": 1.0, "open-tip": -3.0, "semi-open": 1.5,
    "pedal": -3.5, "tip": -3.0, "bell": 1.5, "shank": 2.5,
    "hit-contact": 0.5, "left": 0.0, "right": 0.0,
}


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(pack):
    lines = []
    for p in sorted(pack.rglob("*")):
        if p.is_file() and p.name not in ("manifest.sha256",
                                          "relatorio-conversao.json"):
            lines.append(f"{sha256_file(p)}  {p.relative_to(pack)}")
    (pack / "manifest.sha256").write_text("\n".join(lines) + "\n")
    return len(lines)


def build_pack(cfg, jobs=2):
    """cfg: ver configs_otto.py. Gera pack com bleed + sem-bleed (hardlinks),
    calibração aplicada no kit.json, manifest e relatorio-conversao.json."""
    t0 = time.time()
    fonte = ROOT / cfg["fonte_dir"]          # pasta extraída do zip oficial
    pack = ROOT / "packs" / cfg["kit_id"]
    pack_nb = ROOT / "packs" / (cfg["kit_id"] + "-sem-bleed")
    kit = read_kit(fonte, fonte / cfg["kit_xml"])
    assert kit["channels"] == cfg["channels_order"], (kit["channels"], cfg["channels_order"])
    unmapped = set(kit["instruments"]) - set(cfg["instruments"]) - set(cfg.get("excluded_instruments", []))
    if unmapped:
        raise SystemExit(f"instrumentos sem mapeamento: {sorted(unmapped)}")

    # plano de stems por peça (mesmo p/ todos os takes da peça)
    def stem_plan(piece_id):
        plan = []
        for ch, (name, bus, owner) in cfg["channel_map"].items():
            if bus == "close":
                role = "close" if owner == piece_id else "bleed"
                plan.append(dict(role=role, name=name, channels=1, kind="mono", ch=[ch]))
        for bus in ("overhead", "room"):
            spec = cfg["stereo"][bus]  # (nome, [chL,chR], kind stereo|ms)
            plan.append(dict(role=bus, name=spec[0], channels=2, kind=spec[2], ch=spec[1]))
        if cfg.get("oh_center"):
            plan.append(dict(role="overhead", name="oh-center", channels=1,
                             kind="mono", ch=[cfg["oh_center"]]))
        order = {"close": 0, "bleed": 1, "overhead": 2, "room": 3}
        return sorted(plan, key=lambda s: order[s["role"]])

    stem_gain = cfg["stem_gain_db"]  # função stem->dB (calibração)
    pieces = {}
    take_jobs, job_meta = [], []
    layer_diag = {}
    for inst_name, (piece_id, art_id, openness) in cfg["instruments"].items():
        inst = kit["instruments"][inst_name]
        if inst["velocity_groups"]:
            layers = layers_from_velocity_groups(inst)
            layer_diag[inst_name] = {"samples": len(inst["samples"]),
                                     "layers": len(layers),
                                     "rr_por_camada": [len(l["samples"]) for l in layers]}
        else:
            layers, diag = layers_from_power(inst)
            layer_diag[inst_name] = diag
        plan = stem_plan(piece_id)
        # confere bleed pela definição da fonte (main=true), quando há
        if inst.get("main_channels"):
            main_close = {c for c in inst["main_channels"]
                          if cfg["channel_map"][c][1] == "close"}
            own_close = {c for c, (n, b, o) in cfg["channel_map"].items()
                         if b == "close" and o == piece_id}
            if main_close != own_close:
                print(f"AVISO {inst_name}: main close {sorted(main_close)} "
                      f"!= close próprio {sorted(own_close)}")
        art = {"id": art_id, "source_instrument": inst_name, "layers": []}
        if openness is not None:
            art["openness"] = openness
        for layer in layers:
            takes = []
            for ti, sample in enumerate(layer["samples"], 1):
                files = {af["file"] for af in sample["audiofiles"].values()}
                assert len(files) == 1, (inst_name, sample["name"], files)
                rel = files.pop()
                wav = Path(inst["instrument_dir"]) / rel
                # índice de canal no WAV: filechannel ou ordem dos audiofile
                idx = {}
                for pos, (ch, af) in enumerate(sample["audiofiles"].items()):
                    idx[ch] = (af["filechannel"] - 1) if af["filechannel"] else pos
                stems = [dict(role=s["role"], name=s["name"], channels=s["channels"],
                              kind=s["kind"], ch=s["ch"],
                              src=[idx[c] for c in s["ch"]],
                              gain_db=stem_gain(s)) for s in plan]
                dests, stem_json = [], []
                for s in stems:
                    fname = (f"audio/{piece_id}-{art_id}-v{layer['vel_min']:03d}-"
                             f"{layer['vel_max']:03d}-t{ti:02d}-{s['role']}-{s['name']}.flac")
                    dests.append(str(pack / fname))
                    stem_json.append({**{k: s[k] for k in ("role", "name", "channels", "gain_db")},
                                      "file": fname,
                                      "source_files": [str(wav.relative_to(fonte))],
                                      "source_channels": s["ch"]})
                take = {"source_sample": sample["name"],
                        "source_power": sample["power"], "stems": stem_json}
                takes.append(take)
                take_jobs.append((str(wav), stems, dests, cfg.get("flac_level", 8)))
                job_meta.append((piece_id, art_id, layer, take, wav, stems))
            art["layers"].append({"vel_min": layer["vel_min"],
                                  "vel_max": layer["vel_max"], "takes": takes})
        p = pieces.setdefault(piece_id, {"id": piece_id, "articulations": []})
        p["articulations"].append(art)

    (pack / "audio").mkdir(parents=True, exist_ok=True)
    print(f"{cfg['kit_id']}: {len(take_jobs)} takes, "
          f"{sum(len(j[1]) for j in take_jobs)} stems, jobs={jobs}")
    results = []
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for i, res in enumerate(ex.map(_take_job, take_jobs, chunksize=4)):
            results.append(res)
            if (i + 1) % 100 == 0:
                print(f"  {i+1}/{len(take_jobs)} takes ({time.time()-t0:.0f}s)", flush=True)

    sr = bits = None
    for (info, stats, sizes), (piece_id, art_id, layer, take, wav, stems) in zip(results, job_meta):
        sr, bits = info["sample_rate"], info["bits"]
        take["frames"] = info["frames"]
        for sj, st in zip(take["stems"], stats):
            sj.update(frames=info["frames"], **st)
        for sj, sz in zip(take["stems"], sizes):
            sj["bytes"] = sz

    # ---- calibração (método Studio): pico somado mediano da camada do topo
    calib = {}
    for piece_id, p in pieces.items():
        main_art = cfg["main_articulation"][piece_id]
        art_meas = {}
        for art in p["articulations"]:
            top = max(art["layers"], key=lambda l: l["vel_max"])
            meas = []
            for take in top["takes"]:
                meta = next(m for m in job_meta if m[3] is take)
                wav, stems = meta[4], meta[5]
                meas.append(summed_stats(wav, wav_info(wav), stems, piece_id,
                                         lambda s: s["gain_db"]))
            med = {k: sorted(m[k] for m in meas)[len(meas) // 2]
                   for k in ("peak_dbfs", "rms_dbfs", "rms100_dbfs")}
            med["n_takes_topo"] = len(meas)
            unity = []
            for take in top["takes"]:
                meta = next(m for m in job_meta if m[3] is take)
                unity.append(summed_stats(meta[4], wav_info(meta[4]), meta[5],
                                          piece_id, lambda s: 0.0)["peak_dbfs"])
            med["unity_peak_dbfs"] = sorted(unity)[len(unity) // 2]
            art_meas[art["id"]] = med
        target = TARGETS[piece_id]
        gain = max(-12.0, min(12.0, round(target - art_meas[main_art]["peak_dbfs"], 2)))
        calib[piece_id] = {"gain_db": gain, "main_articulation": main_art,
                           "target_peak_dbfs": target, "articulations": {}}
        for art in p["articulations"]:
            m = art_meas[art["id"]]
            if art["id"] == main_art:
                trim = 0.0
            else:
                off = cfg.get("art_offsets", {}).get(art["id"],
                                                     ART_OFFSETS.get(art["id"], 0.0))
                want = target + off
                trim = round(max(-6.0, min(16.0, want - (m["peak_dbfs"] + gain))), 2)
            art["gain_db"] = trim
            calib[piece_id]["articulations"][art["id"]] = {
                "gain_db": trim, "measured_peak_dbfs": m["peak_dbfs"],
                "final_peak_dbfs": round(m["peak_dbfs"] + gain + trim, 2),
                "rms100_dbfs": m["rms100_dbfs"],
                "final_rms100_dbfs": round(m["rms100_dbfs"] + gain + trim, 2),
                "unity_peak_dbfs": m["unity_peak_dbfs"],
                "n_takes_topo": m["n_takes_topo"]}
        p["gain_db"] = gain
        print(f"calib {piece_id}: gain {gain:+.2f} (pico topo "
              f"{art_meas[main_art]['peak_dbfs']} -> {target})")

    # pior caso real: kick+snare+hihat aberto+crash1+floor2 vel127 juntos
    wc_pieces = [("kick", cfg["main_articulation"]["kick"]),
                 ("snare", cfg["main_articulation"]["snare"]),
                 ("hihat", "open" if any(a["id"] == "open" for a in pieces["hihat"]["articulations"])
                  else cfg["main_articulation"]["hihat"]),
                 ("crash1", cfg["main_articulation"]["crash1"]),
                 ("floor2", cfg["main_articulation"]["floor2"])]
    def wc_events(calibrated):
        ev = []
        for pid, art_id in wc_pieces:
            if pid not in pieces:
                continue
            art = next(a for a in pieces[pid]["articulations"] if a["id"] == art_id)
            top = max(art["layers"], key=lambda l: l["vel_max"])
            # take do topo com maior pico somado (pior RR)
            best = None
            for take in top["takes"]:
                meta = next(m for m in job_meta if m[3] is take)
                pk = summed_stats(meta[4], wav_info(meta[4]), meta[5], pid,
                                  lambda s: s["gain_db"])["peak_dbfs"]
                if best is None or pk > best[0]:
                    best = (pk, meta)
            meta = best[1]
            gdb = (calib[pid]["gain_db"] + art["gain_db"]) if calibrated else 0.0
            stems = meta[5] if calibrated else [dict(s, gain_db=0.0) for s in meta[5]]
            ev.append((meta[4], wav_info(meta[4]), stems, pid, gdb))
        return ev
    worst = worst_case_peak(wc_events(True))
    worst_unity = worst_case_peak(wc_events(False))
    worst_bound = 20 * math.log10(sum(
        10 ** (calib[pid]["articulations"][cfg["main_articulation"][pid]]
               ["final_peak_dbfs"] / 20)
        for pid in ("kick", "snare", "hihat", "crash1", "floor2")
        if pid in calib))

    # ---- kit.json
    slots, pieces_json = [], []
    for piece_id in cfg["piece_order"]:
        fam, label, slot, strip, choke, dia, depth = cfg["pieces"][piece_id]
        p = pieces[piece_id]
        pieces_json.append({
            "id": piece_id, "family": fam, "label": label,
            "diameter_in": dia, "depth_in": depth,
            "finish_id": cfg["finish_id"], "gain_db": p["gain_db"],
            "choke_group": choke,
            "close_mics_source": [c for c, (n, b, o) in cfg["channel_map"].items()
                                  if b == "close" and o == piece_id],
            "articulations": p["articulations"]})
        if slot:
            slots.append({"id": slot, "family": fam, "strip": strip,
                          "choke_group": choke, "piece_id": piece_id})
    counts = {"pieces": len(pieces_json),
              "articulations": sum(len(p["articulations"]) for p in pieces_json),
              "layers": sum(len(a["layers"]) for p in pieces_json for a in p["articulations"]),
              "takes": sum(len(l["takes"]) for p in pieces_json for a in p["articulations"] for l in a["layers"]),
              "stems": sum(len(t["stems"]) for p in pieces_json for a in p["articulations"] for l in a["layers"] for t in l["takes"])}
    kit_json = {
        "schema_version": 1, "id": cfg["kit_id"], "name": cfg["kit_name"],
        "source": {"name": cfg["source_name"], "url": cfg["source_url"],
                   "license_spdx": "CC-BY-4.0", "attribution": cfg["attribution"],
                   "modifications": cfg["modifications"],
                   "zip": cfg["zip_name"], "zip_md5": cfg["zip_md5"]},
        "sample_rate": sr, "bit_depth": [bits], "includes_bleed_stems": True,
        "slots": slots,
        "empty_slots": [s for s in ("kick", "snare", "tom1", "tom2", "tom3",
                                    "floor", "hihat", "crash1", "crash2", "ride",
                                    "splash", "china", "cowbell", "tambourine")
                        if s not in {x["id"] for x in slots}],
        "pieces": pieces_json, "counts": counts,
        "calibration": {"date": "2026-12-28", "doc": "CALIBRACAO-GANHOS.md",
                        "method": "metodo Studio: pico somado mediano camada do topo vel127, alvo por familia, trim articulacao [-6,+16]",
                        "pieces": calib,
                        "worst_case_peak_dbfs": worst, "worst_case_unity_peak_dbfs": worst_unity,
                        "worst_case_peak_dbfs_upper_bound": round(worst_bound, 2),
                        "note": "gain_db de peca/articulacao/stem; audio sem normalizacao/EQ/trim/resample"},
    }
    (pack / "kit.json").write_text(json.dumps(kit_json, indent=1, ensure_ascii=False))
    shutil.copy(cfg["license_file"], pack / "LICENSE.txt")
    (pack / "NOTICE.txt").write_text(cfg["notice"])
    n_manifest = write_manifest(pack)

    # ---- medições tamanho/RAM com e sem bleed
    def measure(include_bleed):
        total = frames_ch = 0
        by_role = {}
        for p in pieces_json:
            for a in p["articulations"]:
                for l in a["layers"]:
                    for t in l["takes"]:
                        for s in t["stems"]:
                            if s["role"] == "bleed" and not include_bleed:
                                continue
                            total += s["bytes"]
                            frames_ch += s["frames"] * s["channels"]
                            by_role[s["role"]] = by_role.get(s["role"], 0) + s["bytes"]
        return total, by_role, frames_ch
    pack_bytes, by_role, fch = measure(True)
    nb_bytes, _, fch_nb = measure(False)
    report = {
        "kit": cfg["kit_id"], "zip": cfg["zip_name"], "zip_md5": cfg["zip_md5"],
        "zip_bytes": cfg["zip_bytes"], "sample_rate": sr, "bit_depth": [bits],
        "counts": counts, "layer_diag": layer_diag,
        "pack_audio_bytes": pack_bytes, "pack_bytes_por_role": by_role,
        "pack_audio_bytes_sem_bleed": nb_bytes,
        "ram_float32_bytes": fch * 4, "ram_int16_bytes": fch * 2,
        "ram_float32_sem_bleed_bytes": fch_nb * 4,
        "ram_int16_sem_bleed_bytes": fch_nb * 2,
        "calibration": calib,
        "worst_case_peak_dbfs": worst, "worst_case_unity_peak_dbfs": worst_unity,
                        "worst_case_peak_dbfs_upper_bound": round(worst_bound, 2),
        "tempo_conversao_s": round(time.time() - t0, 1),
        "includes_bleed": True, "manifest_files": n_manifest,
    }
    (pack / "relatorio-conversao.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False))

    # ---- variante sem bleed: hardlinks locais (declarados) + kit.json próprio
    if pack_nb.exists():
        shutil.rmtree(pack_nb)
    (pack_nb / "audio").mkdir(parents=True)
    nb = json.loads(json.dumps(kit_json))
    nb["id"] = cfg["kit_id"] + "-sem-bleed"
    nb["includes_bleed_stems"] = False
    nb_counts = dict(counts); nb_counts["stems"] = 0
    for p in nb["pieces"]:
        for a in p["articulations"]:
            for l in a["layers"]:
                for t in l["takes"]:
                    t["stems"] = [s for s in t["stems"] if s["role"] != "bleed"]
                    nb_counts["stems"] += len(t["stems"])
                    for s in t["stems"]:
                        dst = pack_nb / s["file"]
                        if not dst.exists():
                            os.link(pack / s["file"], dst)
    nb["counts"] = nb_counts
    (pack_nb / "kit.json").write_text(json.dumps(nb, indent=1, ensure_ascii=False))
    shutil.copy(pack / "LICENSE.txt", pack_nb / "LICENSE.txt")
    (pack_nb / "NOTICE.txt").write_text(cfg["notice"])
    write_manifest(pack_nb)
    report["sem_bleed"] = {"dir": str(pack_nb), "hardlinks_locais": True,
                           "counts": nb_counts}
    (pack / "relatorio-conversao.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps({k: report[k] for k in
                      ("counts", "pack_audio_bytes", "pack_audio_bytes_sem_bleed",
                       "ram_float32_bytes", "ram_float32_sem_bleed_bytes",
                       "tempo_conversao_s")}, indent=1))
    return report


if __name__ == "__main__":
    from configs_otto import CONFIGS
    ap = argparse.ArgumentParser()
    ap.add_argument("kit", choices=sorted(CONFIGS))
    ap.add_argument("--jobs", type=int, default=2)
    args = ap.parse_args()
    build_pack(CONFIGS[args.kit], jobs=min(args.jobs, 2))
