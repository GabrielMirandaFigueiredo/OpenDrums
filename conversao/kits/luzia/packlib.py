#!/usr/bin/env python3
"""Luzia — biblioteca comum de conversão OpenDrums (Extreme/Frankensnare/Hat).

Formato = packs/studio-kit (kit.json snake_case, audio/*.flac,
LICENSE/NOTICE/manifest/relatorio). Sem normalização/EQ/resample/trim:
SR/bit depth nativos, stems extraídos lossless p/ FLAC (verificado por
hash de PCM no canal extraído quando a fonte é WAV/FLAC).
Calibração = método Studio (CALIBRACAO-GANHOS.md): mapa de mic
(OH/room -5, bleed -18, close secundário nomeado), pico mediano da
camada do topo somado como o motor soma (pan por peça, OH/room nos
buses), alvo por família, trim de articulação com teto [-6,+16] dB,
gain de peça com teto [-12,+12] dB. Áudio intocado; só gain_db.
"""
import hashlib, json, math, os, shutil, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path.home() / "workspace/opendrums"

PANS = {"kick": 0.0, "snare": -0.08, "tom1": -0.25, "tom2": -0.1,
        "tom3": 0.15, "floor": 0.30, "hihat": -0.35, "crash1": 0.35,
        "crash2": -0.35, "ride": 0.30, "splash": 0.2, "china": -0.3,
        "cowbell": 0.1, "tambourine": -0.2}
# alvo de pico somado vel127 (dBFS) por slot/família — equilíbrio Studio
TARGET = {"kick": -11.0, "snare": -10.5, "tom1": -12.0, "tom2": -11.5,
          "tom3": -11.5, "floor": -11.0, "hihat": -16.0, "crash1": -12.5,
          "crash2": -13.5, "ride": -15.0, "splash": -14.0, "china": -13.0,
          "cowbell": -14.0, "tambourine": -14.0}
FAMILY_TARGET = {"kick": -11.0, "snare": -10.5, "tom": -11.5,
                 "hihat": -16.0, "cymbal": -13.5, "percussion": -14.0}
# offset de articulação relativo à principal (dB), por palavra-chave
ART_OFFSET_RULES = [
    ("rimshot", -3.5), ("sidestick", -6.0), ("cross-stick", -6.0),
    ("pedal", -3.5), ("chik", -3.5), ("splash-pedal", -2.0),
    ("bell", 1.5), ("shank", 2.5), ("edge", 1.0), ("tip", -3.0),
    ("open", 1.0), ("semi", 1.5), ("loose", 0.5), ("sizzle", 0.5),
    ("tight", -2.0), ("squash", -2.0), ("brush", -10.0), ("whisker", -12.0),
    ("stir", -12.0), ("flutter", -12.0), ("muted", -6.0), ("mute", -6.0),
    ("prepared", -4.0), ("sympathy", -6.0), ("off", -4.0), ("rest", -8.0),
    ("clutch", -6.0), ("return", -10.0), ("raise", -10.0), ("drop", -4.0),
    ("contact", 0.5), ("choke", -2.0), ("down", 0.0),
]
STEM_GAIN = {"overhead": -5.0, "room": -5.0, "bleed": -18.0, "close": 0.0}
CLOSE_SECONDARY = {"kick-back": -3.0, "snare-bottom": -5.0}


def stem_gain(role, name):
    if role == "close" and name in CLOSE_SECONDARY:
        return CLOSE_SECONDARY[name]
    return STEM_GAIN[role]


def flac_streaminfo(path):
    with open(path, "rb") as f:
        head = f.read(42)
    if head[:4] != b"fLaC" or head[4] & 0x7F != 0:
        raise ValueError(f"não é FLAC/STREAMINFO: {path}")
    si = head[8:42]
    return {"sample_rate": (si[10] << 12) | (si[11] << 4) | (si[12] >> 4),
            "channels": ((si[12] >> 1) & 0x7) + 1,
            "bit_depth": (((si[12] & 0x1) << 4) | (si[13] >> 4)) + 1,
            "frames": int.from_bytes(si[14:18], "big") & ((1 << 36) - 1)}


def probe(path):
    if str(path).endswith(".flac"):
        i = flac_streaminfo(path)
        return {"sample_rate": i["sample_rate"], "channels": i["channels"],
                "bit_depth": i["bit_depth"], "sample_fmt": "s32"}
    if str(path).endswith(".wav"):
        import struct
        with open(path, "rb") as f:
            head = f.read(12)
            fmt = None
            while True:
                ch = f.read(8)
                if len(ch) < 8:
                    break
                cid, size = ch[:4], struct.unpack("<I", ch[4:])[0]
                if cid == b"fmt ":
                    d = f.read(size)
                    audio_fmt, channels, sr = struct.unpack("<HHI", d[:8])
                    bits = struct.unpack("<H", d[14:16])[0]
                    if audio_fmt == 0xFFFE and len(d) >= 40:
                        audio_fmt = struct.unpack("<H", d[24:26])[0]
                    fmt = (audio_fmt, channels, sr, bits)
                    break
                f.seek(size + (size % 2), 1)
        audio_fmt, channels, sr, bits = fmt
        return {"sample_rate": sr, "channels": channels,
                "bit_depth": 24 if audio_fmt == 3 else bits,
                "sample_fmt": "flt" if audio_fmt == 3 else "s32"}
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=sample_rate,channels,bits_per_raw_sample,bits_per_sample,sample_fmt,duration",
         "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    bits = int(s.get("bits_per_raw_sample") or s.get("bits_per_sample") or 0)
    # fonte float32 (DrumGizmo DGEdit): FLAC sai 24-bit (ffmpeg), pico
    # <=0 dBFS conferido; quantização registrada, sem clipping
    if s.get("sample_fmt") in ("flt", "fltp"):
        bits = 24
    return {"sample_rate": int(s["sample_rate"]), "channels": int(s["channels"]),
            "bit_depth": bits, "sample_fmt": s.get("sample_fmt")}


def decode(path, channels_idx=None, nch_hint=None):
    """Decodifica p/ float64 [frames, ch]. channels_idx: extrai canais."""
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)]
    if channels_idx is not None:
        for i, c in enumerate(channels_idx):
            cmd += ["-map_channel", f"0.0.{c}"]
        if len(channels_idx) > 1:
            cmd += ["-filter_complex",
                    "".join(f"[{i}:a]" for i in range(len(channels_idx))) +
                    f"amerge=inputs={len(channels_idx)}[a]", "-map", "[a]"]
    cmd += ["-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    nch = len(channels_idx) if channels_idx else (nch_hint or probe(path)["channels"])
    a = np.frombuffer(raw, dtype="<f4")
    a = a[: len(a) // nch * nch].reshape(-1, nch).astype(np.float64)
    return a


def measure_array(a, sr):
    n = len(a)
    if n == 0:
        return {"frames": 0, "peak_dbfs": None, "rms_dbfs": None, "dc": 0.0,
                "lead_silence_ms": None, "tail_silence_ms": None, "empty": True}
    peak = float(np.max(np.abs(a)))
    rms = float(np.sqrt(np.mean(a * a)))
    mono = np.max(np.abs(a), axis=1)
    above = np.flatnonzero(mono > 10 ** (-60 / 20))
    first = int(above[0]) if len(above) else 0
    last = int(above[-1]) if len(above) else 0
    return {"frames": n,
            "peak_dbfs": round(20 * math.log10(peak), 2) if peak > 0 else None,
            "rms_dbfs": round(10 * math.log10(rms * rms), 2) if rms > 0 else None,
            "dc": round(float(np.mean(a)), 6),
            "lead_silence_ms": round(1000 * first / sr, 2),
            "tail_silence_ms": round(1000 * (n - 1 - last) / sr, 2),
            "empty": peak == 0.0}


def onset_audit(a, sr):
    """Golpes duplos: 2º pico de envelope (janela 5ms) após 30ms, com vale
    entre eles < 60% do menor pico e 2º pico >= 40% do 1º. Candidato, não
    veredito — registrado p/ conferência."""
    mono = np.max(np.abs(a), axis=1)
    w = max(1, sr // 200)
    m = len(mono) // w
    if m < 20:
        return None
    env = mono[: m * w].reshape(m, w).max(axis=1)
    pk = env.max()
    if pk <= 0:
        return None
    i1 = int(np.argmax(env))
    # procura 2º máximo local longe do 1º (>30ms = 6 janelas)
    best = None
    for i in range(m):
        if abs(i - i1) < 6:
            continue
        if env[i] >= 0.4 * pk and (i == 0 or env[i] >= env[i - 1]) and \
           (i == m - 1 or env[i] >= env[i + 1]):
            lo, hi = min(i, i1), max(i, i1)
            valley = env[lo:hi + 1].min()
            if valley < 0.6 * min(env[i], pk):
                if best is None or env[i] > env[best[0]]:
                    best = (i, float(env[i] / pk), float(valley / pk))
    if best is None:
        return None
    return {"second_peak_ms": round(best[0] * w * 1000 / sr, 1),
            "first_peak_ms": round(i1 * w * 1000 / sr, 1),
            "second_over_first": round(best[1], 3),
            "valley_over_first": round(best[2], 3)}


def _take_job(job):
    """job: (src, [(channels_idx|None, dest, audit), ...]) — 1 decode +
    1 ffmpeg por take (todos os stems), medições por stem, lossless
    verificado canal a canal contra a fonte."""
    src, items = job
    info = probe(src)
    sr = info["sample_rate"]
    full = decode(src, nch_hint=info["channels"])
    n = len(items)
    parts = [f"[0:a]asplit={n}" + "".join(f"[a{i}]" for i in range(n))]
    for i, (ch_idx, dest, audit, pad_to) in enumerate(items):
        if ch_idx is None:
            parts.append(f"[a{i}]anull[o{i}]")
        elif len(ch_idx) == 2:
            parts.append(f"[a{i}]channelmap=map={ch_idx[0]}|{ch_idx[1]}"
                         f":channel_layout=stereo[o{i}]")
        else:
            parts.append(f"[a{i}]channelmap=map={ch_idx[0]}"
                         f":channel_layout=mono[o{i}]")
        if pad_to:
            parts[-1] = parts[-1].replace(f"[o{i}]",
                f"[p{i}];[p{i}]apad=whole_len={pad_to}[o{i}]")
    if len(items) == 1 and items[0][0] is None and not items[0][3] \
            and str(src).endswith(".flac"):
        shutil.copyfile(src, items[0][1])  # FLAC da fonte, bit a bit
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src),
               "-filter_complex", ";".join(parts)]
        for i, (ch_idx, dest, audit, pad_to) in enumerate(items):
            cmd += ["-map", f"[o{i}]", "-c:a", "flac",
                    "-compression_level", "8", str(dest)]
        subprocess.run(cmd, check=True, capture_output=True)
    outs = []
    for ch_idx, dest, audit, pad_to in items:
        a = full if ch_idx is None else full[:, list(ch_idx)]
        if pad_to and len(a) < pad_to:
            a = np.vstack([a, np.zeros((pad_to - len(a), a.shape[1]))])
        meas = measure_array(a, sr)
        # lossless: MD5 do STREAMINFO FLAC == MD5 do PCM da fonte
        # (bit depth nativo, interleaved) — sem decodificar o FLAC
        bits = info["bit_depth"]
        if bits in (16, 24) and not pad_to and \
                info.get("sample_fmt") not in ("flt", "fltp"):
            q = np.round(a * 2 ** (bits - 1)).astype(np.int64)
            if bits == 24:
                bb = np.empty(q.shape + (3,), dtype=np.uint8)
                bb[..., 0] = q & 0xff
                bb[..., 1] = (q >> 8) & 0xff
                bb[..., 2] = (q >> 16) & 0xff
                raw = bb.tobytes()
            else:
                raw = q.astype("<i2").tobytes()
            with open(dest, "rb") as f:
                si = f.read(42)[8:42]
            lossless = hashlib.md5(raw).hexdigest() == si[18:34].hex()
        else:
            b = decode(dest)
            lossless = a.shape == b.shape and bool(
                np.max(np.abs(a - b)) <= 1.0 / 2**23)
        out = {**meas, "sample_rate": sr, "bit_depth": info["bit_depth"],
               "channels": a.shape[1], "lossless": lossless,
               "bytes": Path(dest).stat().st_size}
        if audit:
            out["onset"] = onset_audit(a, sr)
        outs.append(out)
    return outs


def pan_gains(pan):
    ang = (max(-1.0, min(1.0, pan)) + 1.0) * 0.25 * math.pi
    return math.cos(ang), math.sin(ang)


def summed_take_peak(pack_dir, piece, art, layer, take, mode):
    """Soma stems como o motor: close/bleed com pan, OH/room nos buses.
    mode: 'unity' | 'proposta' (mapa de mic) | 'pack' (gain_db gravados)."""
    pan = PANS.get(piece.get("slot") or piece["id"],
                   {"snare": -0.08, "hihat": -0.35}.get(piece.get("family"), 0.0))
    gl, gr = pan_gains(pan)
    L = R = None
    for s in take["stems"]:
        a = decode(Path(pack_dir) / s["file"])
        if mode == "unity":
            g = 1.0
        elif mode == "proposta":
            g = 10 ** (stem_gain(s["role"], s["name"]) / 20)
        else:
            g = 10 ** (s.get("gain_db", 0.0) / 20)
        bus = s["role"] in ("overhead", "room")
        l = a[:, 0] * g * (1.0 if bus else gl)
        r = (a[:, 1] if a.shape[1] > 1 else a[:, 0]) * g * (1.0 if bus else gr)
        if L is None:
            L, R = l.copy(), r.copy()
        else:
            n = min(len(L), len(l)); L[:n] += l[:n]; R[:n] += r[:n]
    sr = piece["_sr"]
    pk = max(np.max(np.abs(L)), np.max(np.abs(R)))
    n100 = min(len(L), sr // 10)
    rms100 = math.sqrt((np.sum(L[:n100]**2) + np.sum(R[:n100]**2)) / (2 * n100))
    db = lambda x: round(20 * math.log10(max(x, 1e-9)), 2)
    return {"peak_db": db(pk), "rms100_db": db(rms100)}, (L, R)


def calibrate(pack_dir, kit, main_art):
    """Método Studio. main_art: piece_id -> articulação principal.
    Retorna (relatório calibração, pior caso unity/pack)."""
    import statistics as st
    report = {"stem_gain_db": {**STEM_GAIN,
                               **{f"close:{k}": v for k, v in CLOSE_SECONDARY.items()}},
              "pieces": {}}
    # medição proposta (mapa de mic, sem gain de peça/art) da camada do topo
    med = {}
    for piece in kit["pieces"]:
        piece["_sr"] = kit["sample_rate"]
        for art in piece["articulations"]:
            top = max(art["layers"], key=lambda l: l["vel_max"])
            peaks, rms = [], []
            for take in top["takes"]:
                m, _ = summed_take_peak(pack_dir, piece, art, top, take, "proposta")
                peaks.append(m["peak_db"]); rms.append(m["rms100_db"])
            med[(piece["id"], art["id"])] = {
                "peak_db": round(st.median(peaks), 2),
                "rms100_db": round(st.median(rms), 2),
                "n_takes": len(peaks), "vel_max": top["vel_max"]}
    for piece in kit["pieces"]:
        pid = piece["id"]
        main = main_art[pid]
        target = TARGET.get(piece.get("slot") or "", FAMILY_TARGET.get(piece["family"], -13.0))
        m = med[(pid, main)]
        gain = max(-12.0, min(12.0, round(target - m["peak_db"], 2)))
        piece["gain_db"] = gain
        entry = {"gain_db": gain, "main_articulation": main,
                 "target_peak_dbfs": target, "measured_peak_dbfs": m["peak_db"],
                 "rms100_dbfs": m["rms100_db"], "articulations": {}}
        for art in piece["articulations"]:
            mm = med[(pid, art["id"])]
            if art["id"] == main:
                trim = 0.0
            else:
                off = next((v for k, v in ART_OFFSET_RULES if k in art["id"]), -2.0)
                want = target + off
                trim = round(max(-6.0, min(16.0, want - (mm["peak_db"] + gain))), 2)
            art["gain_db"] = trim
            entry["articulations"][art["id"]] = {
                "gain_db": trim, "measured_peak_dbfs": mm["peak_db"],
                "final_peak_dbfs": round(mm["peak_db"] + gain + trim, 2),
                "rms100_dbfs": mm["rms100_db"],
                "final_rms100_dbfs": round(mm["rms100_db"] + gain + trim, 2),
                "n_takes_top": mm["n_takes"]}
        report["pieces"][pid] = entry
    for piece in kit["pieces"]:
        for art in piece["articulations"]:
            for layer in art["layers"]:
                for take in layer["takes"]:
                    for s in take["stems"]:
                        s["gain_db"] = stem_gain(s["role"], s["name"])
    kit["calibration"] = {
        "date": "2026-12-28", "doc": "CALIBRACAO-GANHOS.md (metodo Studio)",
        "reference": "velocity 127, camada do topo, pan padrao, micGain/faders/master unity",
        "note": "gain_db de peca/articulacao/stem calibrados; audio sem normalizacao/EQ/trim"}
    # pior caso: kick+snare+crash+hihat aberto+floor (o que existir), take
    # mais alto da camada do topo, ataques alinhados, unity × calibrado
    worst = {}
    for mode in ("unity", "pack"):
        L = R = None
        used = []
        want_slots = ["kick", "snare", "crash1", "hihat", "floor"]
        if not any(p.get("slot") in want_slots for p in kit["pieces"]):
            # biblioteca de pecas trocaveis: pior caso = peca principal
            # mais alta (1 peca) — registrado em pieces
            want_slots = []
        slots_iter = want_slots or [None]
        for slot in slots_iter:
            cand = [p for p in kit["pieces"] if p.get("slot") == slot] \
                if slot else kit["pieces"][:1]
            if not cand:
                continue
            piece = cand[0]
            art_id = main_art[piece["id"]]
            if slot == "hihat":
                open_arts = [a for a in piece["articulations"] if "open" in a["id"]]
                if open_arts:
                    art_id = open_arts[0]["id"]
            art = next(a for a in piece["articulations"] if a["id"] == art_id)
            top = max(art["layers"], key=lambda l: l["vel_max"])
            best = None
            for take in top["takes"]:
                m, (l, r) = summed_take_peak(pack_dir, piece, art, top, take, mode)
                if mode == "pack":
                    gg = 10 ** ((piece["gain_db"] + art.get("gain_db", 0)) / 20)
                    l, r = l * gg, r * gg
                    m = {"peak_db": round(m["peak_db"] + piece["gain_db"] + art.get("gain_db", 0), 2)}
                if best is None or m["peak_db"] > best[0]:
                    best = (m["peak_db"], l, r)
            used.append(f"{piece['id']}/{art_id}")
            if L is None:
                L, R = best[1].copy(), best[2].copy()
            else:
                n = min(len(L), len(best[1])); L[:n] += best[1][:n]; R[:n] += best[2][:n]
        pk = max(np.max(np.abs(L)), np.max(np.abs(R)))
        worst[mode] = {"peak_dbfs": round(20 * math.log10(max(pk, 1e-9)), 2),
                       "pieces": used}
    for piece in kit["pieces"]:
        piece.pop("_sr", None)
    report["worst_case"] = worst
    return report


def write_pack(cfg, pieces, out_dir, jobs=2, audit_roles=()):
    """cfg: metadados do kit; pieces: estrutura com stems
    {role,name,src,channels_idx,source_files}. Escreve pack completo
    (sem calibração — calibrate() depois + finalize())."""
    t0 = time.time()
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "audio").mkdir(parents=True)
    plan = []  # (job, stem_dict, dest_rel)
    for piece in pieces:
        for art in piece["articulations"]:
            for layer in art["layers"]:
                for ti, take in enumerate(layer["takes"], 1):
                    base = (f"{piece['id']}-{art['id']}"
                            f"-v{layer['vel_min']:03d}-{layer['vel_max']:03d}-t{ti:02d}")
                    for s in take["stems"]:
                        dest_rel = f"audio/{base}-{s['role']}-{s['name']}.flac" \
                            if s["role"] in ("close", "bleed") else \
                            f"audio/{base}-{s['role']}.flac"
                        plan.append(((str(s["src"]), s.get("channels_idx"),
                                      str(out_dir / dest_rel),
                                      s["role"] in audit_roles,
                                      s.get("pad_to_frames")), s, dest_rel))
    print(f"[{cfg['id']}] codificando {len(plan)} stems, jobs={jobs}...", flush=True)
    # agrupa por arquivo-fonte (take): 1 job por take
    groups, order = {}, []
    for idx, (job, s, dest_rel) in enumerate(plan):
        src = job[0]
        if src not in groups:
            groups[src] = []
            order.append(src)
        groups[src].append(idx)
    take_jobs = [(src, [(plan[i][0][1], plan[i][0][2], plan[i][0][3],
                          plan[i][0][4]) for i in groups[src]])
                 for src in order]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        grouped = list(ex.map(_take_job, take_jobs, chunksize=4))
    results = [None] * len(plan)
    for src, outs in zip(order, grouped):
        for i, m in zip(groups[src], outs):
            results[i] = m
    counts = {"pieces": len(pieces), "articulations": 0, "layers": 0,
              "takes": 0, "stems": 0}
    size_by_role, frames_by_role, audit_hits = {}, {}, []
    srs, bps = set(), set()
    for (job, s, dest_rel), m in zip(plan, results):
        if not m["lossless"]:
            raise SystemExit(f"ERRO lossless falhou: {dest_rel}")
        srs.add(m["sample_rate"]); bps.add(m["bit_depth"])
        entry = {"role": s["role"], "name": s["name"], "file": dest_rel,
                 "channels": m["channels"], "frames": m["frames"],
                 "gain_db": 0.0, "peak_dbfs": m["peak_dbfs"],
                 "rms_dbfs": m["rms_dbfs"], "dc": m["dc"],
                 "lead_silence_ms": m["lead_silence_ms"],
                 "tail_silence_ms": m["tail_silence_ms"],
                 "source_files": s["source_files"], "bytes": m["bytes"]}
        s.clear(); s.update(entry)
        size_by_role[s["role"]] = size_by_role.get(s["role"], 0) + m["bytes"]
        frames_by_role[s["role"]] = frames_by_role.get(s["role"], 0) + \
            m["frames"] * m["channels"]
        counts["stems"] += 1
        if m.get("onset"):
            audit_hits.append({"file": dest_rel, **m["onset"]})
    if len(srs) != 1:
        raise SystemExit(f"ERRO SR misturados: {srs}")
    # alinhamento por take
    for piece in pieces:
        counts["articulations"] += len(piece["articulations"])
        for art in piece["articulations"]:
            counts["layers"] += len(art["layers"])
            expect = 1
            for layer in art["layers"]:
                if layer["vel_min"] != expect:
                    raise SystemExit(f"ERRO velocity {piece['id']}/{art['id']} "
                                     f"{layer['vel_min']} != {expect}")
                expect = layer["vel_max"] + 1
                counts["takes"] += len(layer["takes"])
                for take in layer["takes"]:
                    frames = {s["frames"] for s in take["stems"]}
                    if len(frames) != 1:
                        raise SystemExit(f"ERRO desalinhado {piece['id']}/"
                                         f"{art['id']}: {frames}")
            if expect != 128:
                raise SystemExit(f"ERRO velocity termina {expect-1}: "
                                 f"{piece['id']}/{art['id']}")
    slots = [{"id": p["slot"], "family": p["family"], "strip": p["strip"],
              "choke_group": p.get("choke_group", 0), "piece_id": p["id"]}
             for p in pieces if p.get("slot")]
    empty = [s for s in ["kick", "snare", "tom1", "tom2", "tom3", "floor",
                         "hihat", "crash1", "crash2", "ride", "splash",
                         "china", "cowbell", "tambourine"]
             if s not in {x["id"] for x in slots}]
    pieces_json = []
    for p in pieces:
        pj = {k: v for k, v in p.items()
              if k not in ("slot", "strip", "choke_group")}
        pj.setdefault("gain_db", 0.0)
        pieces_json.append(pj)
    kit = {"schema_version": 1, "id": cfg["id"], "name": cfg["name"],
           "source": cfg["source"], "sample_rate": srs.pop(),
           "bit_depth": sorted(bps),
           "includes_bleed_stems": "bleed" in size_by_role,
           "slots": slots, "empty_slots": empty, "pieces": pieces_json,
           "counts": counts}
    if cfg.get("mic_layout"):
        kit["mic_layout"] = cfg["mic_layout"]
    for k in ("library", "notes"):
        if cfg.get(k):
            kit[k] = cfg[k]
    # slot por peça p/ calibração (não vai pro JSON final via finalize)
    for pj, p in zip(pieces_json, pieces):
        pj["_slot_tmp"] = p.get("slot")
        pj["slot"] = p.get("slot")
    (out_dir / "LICENSE.txt").write_text(cfg["license_text"])
    (out_dir / "NOTICE.txt").write_text(cfg["notice"])
    report = {"kit": cfg["id"], "counts": counts, "empty_slots": empty,
              "pack_bytes_por_role": size_by_role,
              "ram_float32_bytes": sum(frames_by_role.values()) * 4,
              "ram_float32_sem_bleed_bytes":
                  sum(v for k, v in frames_by_role.items() if k != "bleed") * 4,
              "ram_int16_bytes": sum(frames_by_role.values()) * 2,
              "sample_rate": kit["sample_rate"], "bit_depth": kit["bit_depth"],
              "includes_bleed": kit["includes_bleed_stems"],
              "onset_audit_candidates": audit_hits,
              "tempo_conversao_s": round(time.time() - t0, 1)}
    return kit, report


def finalize(out_dir, kit, report):
    out_dir = Path(out_dir)
    for p in kit["pieces"]:
        p.pop("_slot_tmp", None)
        p.pop("slot", None)  # interno da calibração; schema Studio não tem
    (out_dir / "kit.json").write_text(
        json.dumps(kit, indent=1, ensure_ascii=False))
    lines = []
    for p in sorted(out_dir.rglob("*")):
        if p.is_file() and p.name not in ("manifest.sha256",
                                          "relatorio-conversao.json"):
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            lines.append(f"{h}  {p.relative_to(out_dir)}")
    (out_dir / "manifest.sha256").write_text("\n".join(lines) + "\n")
    report["pack_bytes"] = sum(p.stat().st_size for p in out_dir.rglob("*")
                               if p.is_file())
    report["pack_bytes_sem_bleed"] = report["pack_bytes"] - \
        report["pack_bytes_por_role"].get("bleed", 0)
    (out_dir / "relatorio-conversao.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in report.items()
                      if k != "onset_audit_candidates"}, indent=1))
    return report


def make_sem_bleed(pack_dir, kit):
    """Variante -sem-bleed com hardlinks declarados (mesmo inode)."""
    import copy
    src = Path(pack_dir)
    dst = Path(str(pack_dir) + "-sem-bleed")
    if dst.exists():
        shutil.rmtree(dst)
    (dst / "audio").mkdir(parents=True)
    kit2 = copy.deepcopy(kit)
    kit2["id"] = kit["id"] + "-sem-bleed"
    kit2["includes_bleed_stems"] = False
    n_hard = 0
    for piece in kit2["pieces"]:
        for art in piece["articulations"]:
            for layer in art["layers"]:
                for take in layer["takes"]:
                    take["stems"] = [s for s in take["stems"]
                                     if s["role"] != "bleed"]
                    for s in take["stems"]:
                        os.link(src / s["file"], dst / s["file"])
                        n_hard += 1
    kit2["counts"] = dict(kit["counts"])
    kit2["counts"]["stems"] = n_hard
    for name in ("LICENSE.txt", "NOTICE.txt"):
        shutil.copyfile(src / name, dst / name)
    (dst / "kit.json").write_text(json.dumps(kit2, indent=1, ensure_ascii=False))
    lines = []
    for p in sorted(dst.rglob("*")):
        if p.is_file() and p.name != "manifest.sha256":
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                         f"{p.relative_to(dst)}")
    (dst / "manifest.sha256").write_text("\n".join(lines) + "\n")
    total = sum(p.stat().st_size for p in dst.rglob("*") if p.is_file())
    return {"dir": str(dst), "bytes": total, "hardlinks": n_hard,
            "counts": kit2["counts"]}


def probe_frames(path):
    """Frames de FLAC (STREAMINFO) ou WAV (ffprobe duration*SR)."""
    if str(path).endswith(".flac"):
        return flac_streaminfo(path)["frames"]
    info = probe(path)
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True,
        check=True).stdout.strip()
    return round(float(out) * info["sample_rate"])
