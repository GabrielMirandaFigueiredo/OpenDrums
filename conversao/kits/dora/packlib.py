#!/usr/bin/env python3
"""Escrita de pack OpenDrums (formato studio-kit) p/ kits DORA
(Rusty/Unruly/Vintage, Karoryfer CC0). Convenções alinhadas a
conversao/kits/vera/pack_writer.py; medição/escrita via libsndfile
(ctypes, sem fork ffmpeg por arquivo; jobs<=2, VM apertada).

Entrada montada à mão por kit (mapeamento manual, sem automático):
pieces: [{id,family,label,diameter_in,depth_in,finish_id,close_mics_source,
  slot:{id,family,strip,choke_group}|None, extra:{...},
  articulations:[{id,source_ref,openness?,extra?,
    layers:[{vel_min,vel_max,takes:[{source_ref,stems:[
      {role,name,sources:[Path,...],source_files_rel:[...],
       mic_layer?,bus?,optional?,default_enabled?,source_mic?}]}]}]}]}]

Regras: sem normalização/EQ/resample/trim; SR/bps nativos; FLAC da fonte
copiado bit a bit quando é o stem inteiro; WAV->FLAC lossless verificado
por PCM; 2 mono->estéreo lossless verificado; stem mais curto que o take
completado com silêncio no fim (padding registrado, nunca truncado).
"""
import ctypes
import hashlib
import json
import math
import os
import shutil
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

CACHE = Path(__file__).with_name(".medicoes-dora.json")
_sf = ctypes.CDLL("libsndfile.so.1")


class _Info(ctypes.Structure):
    _fields_ = [("frames", ctypes.c_longlong), ("samplerate", ctypes.c_int),
                ("channels", ctypes.c_int), ("format", ctypes.c_int),
                ("sections", ctypes.c_int), ("seekable", ctypes.c_int)]


_sf.sf_open.restype = ctypes.c_void_p
_sf.sf_readf_int.restype = ctypes.c_longlong
_sf.sf_writef_int.restype = ctypes.c_longlong
_SFM_READ, _SFM_WRITE = 0x10, 0x20
# major: FLAC=0x170000 WAV=0x010000; subtype PCM_16=2 PCM_24=3 PCM_32=4 FLOAT=6
_SUBTYPE_BPS = {1: 8, 2: 16, 3: 24, 4: 32, 5: 8, 6: 32, 7: 64}


def snd_info(path):
    info = _Info()
    h = _sf.sf_open(str(path).encode(), _SFM_READ, ctypes.byref(info))
    if not h:
        raise ValueError(f"libsndfile não abre {path}")
    _sf.sf_close(ctypes.c_void_p(h))
    return {"sample_rate": info.samplerate, "channels": info.channels,
            "bit_depth": _SUBTYPE_BPS.get(info.format & 0xFFFF, 0),
            "frames": int(info.frames), "format": info.format}


def read_pcm_int(path):
    """PCM int32 normalizado libsndfile (24-bit <<8). Devolve (info, arr f x ch)."""
    info = _Info()
    h = _sf.sf_open(str(path).encode(), _SFM_READ, ctypes.byref(info))
    if not h:
        raise ValueError(f"libsndfile não abre {path}")
    buf = np.empty((max(info.frames, 0), info.channels), dtype=np.int32)
    n = 0
    if info.frames:
        n = _sf.sf_readf_int(ctypes.c_void_p(h),
                             buf.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
                             info.frames)
    _sf.sf_close(ctypes.c_void_p(h))
    meta = {"sample_rate": info.samplerate, "channels": info.channels,
            "bit_depth": _SUBTYPE_BPS.get(info.format & 0xFFFF, 0),
            "frames": int(n), "format": info.format}
    return meta, buf[:n]


def write_flac(path, arr_int32, sr, bit_depth):
    subtype = {16: 2, 24: 3, 32: 4}[bit_depth]
    info = _Info()
    info.samplerate = sr
    info.channels = arr_int32.shape[1]
    info.format = 0x170000 | subtype
    h = _sf.sf_open(str(path).encode(), _SFM_WRITE, ctypes.byref(info))
    if not h:
        raise ValueError(f"libsndfile não cria {path}")
    a = np.ascontiguousarray(arr_int32, dtype=np.int32)
    if len(a):
        _sf.sf_writef_int(ctypes.c_void_p(h),
                          a.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), len(a))
    _sf.sf_close(ctypes.c_void_p(h))


def flac_streaminfo(path):
    with open(path, "rb") as f:
        head = f.read(42)
    if head[:4] != b"fLaC":
        raise ValueError(f"não é FLAC: {path}")
    si = head[8:42]
    return {"sample_rate": (si[10] << 12) | (si[11] << 4) | (si[12] >> 4),
            "channels": ((si[12] >> 1) & 0x7) + 1,
            "bit_depth": (((si[12] & 0x1) << 4) | (si[13] >> 4)) + 1,
            "frames": int.from_bytes(si[14:18], "big") & ((1 << 36) - 1)}


def measure(path):
    meta, a = read_pcm_int(path)
    frames, ch = a.shape
    if frames == 0:
        return {**meta, "peak_dbfs": None, "rms_dbfs": None, "dc": 0.0,
                "lead_silence_ms": None, "tail_silence_ms": None, "empty": True}
    x = a.astype(np.float64) / 2**31
    peak = float(np.max(np.abs(x)))
    rms = float(np.sqrt(np.mean(x * x)))
    env = np.max(np.abs(x), axis=1)
    above = np.flatnonzero(env > 10 ** (-60 / 20))
    first = int(above[0]) if len(above) else frames
    last = int(above[-1]) if len(above) else -1
    sr = meta["sample_rate"]
    return {**meta, "frames": int(frames),
            "peak_dbfs": round(20 * math.log10(peak), 2) if peak > 0 else None,
            "rms_dbfs": round(20 * math.log10(rms), 2) if rms > 0 else None,
            "dc": round(float(np.mean(x)), 6),
            "lead_silence_ms": round(1000 * first / sr, 2),
            "tail_silence_ms": round(1000 * (frames - 1 - last) / sr, 2)
            if last >= 0 else round(1000 * frames / sr, 2),
            "empty": peak == 0.0}


def _measure_job(p):
    return p, measure(p)


def measure_all(paths, jobs=2):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}

    def key(p):
        st = Path(p).stat()
        return f"{p}|{st.st_size}|{int(st.st_mtime)}"

    todo = [p for p in paths if key(p) not in cache]
    print(f"medindo {len(todo)} de {len(paths)} arquivos-fonte "
          f"({len(paths) - len(todo)} do cache), jobs={jobs}", flush=True)
    if todo:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            for p, m in ex.map(_measure_job, todo, chunksize=32):
                cache[key(p)] = m
        CACHE.write_text(json.dumps(cache))
    return {p: cache[key(p)] for p in paths}


def _write_job(job):
    """kind copy|convert|join (+pad_frames>frames). Verifica lossless PCM."""
    kind, srcs, dest, pad_frames = job
    dest = Path(dest)
    if kind == "copy" and pad_frames == 0:
        shutil.copyfile(srcs[0], dest)
        return str(dest), True
    metas, arrs = [], []
    for s in srcs:
        m, a = read_pcm_int(s)
        metas.append(m)
        arrs.append(a)
    sr = metas[0]["sample_rate"]
    bps = max(m["bit_depth"] for m in metas)  # fonte pode misturar 16/24-bit
    if len(arrs) == 2:  # 2 mono -> estéreo
        assert arrs[0].shape[1] == 1 and arrs[1].shape[1] == 1
        n = max(len(arrs[0]), len(arrs[1]))
        out = np.zeros((n, 2), dtype=np.int32)
        out[:len(arrs[0]), 0] = arrs[0][:, 0]
        out[:len(arrs[1]), 1] = arrs[1][:, 0]
    else:
        out = arrs[0]
    if pad_frames > len(out):
        out = np.vstack([out, np.zeros((pad_frames - len(out), out.shape[1]),
                                        dtype=np.int32)])
    write_flac(dest, out, sr, bps)
    # verificação lossless: relê e compara PCM (padding = zeros)
    _, back = read_pcm_int(dest)
    ok = back.shape == out.shape and bool(np.array_equal(back, out))
    return str(dest), ok


def write_pack(cfg, pieces, out_dir, jobs=2):
    t0 = time.time()
    out = Path(out_dir)
    srcs = set()
    counts = {"pieces": 0, "articulations": 0, "layers": 0, "takes": 0, "stems": 0}
    for piece in pieces:
        counts["pieces"] += 1
        for art in piece["articulations"]:
            counts["articulations"] += 1
            expect = 1
            for layer in art["layers"]:
                counts["layers"] += 1
                assert layer["vel_min"] == expect, \
                    f"{piece['id']}/{art['id']} buraco vel {layer['vel_min']}!={expect}"
                expect = layer["vel_max"] + 1
                assert layer["takes"], f"{piece['id']}/{art['id']} camada sem take"
                for take in layer["takes"]:
                    counts["takes"] += 1
                    assert 1 <= len(take["stems"]) <= 16
                    roles = [s["role"] for s in take["stems"]]
                    assert roles.count("overhead") <= 1 and roles.count("room") <= 1, roles
                    for s in take["stems"]:
                        counts["stems"] += 1
                        for f in s["sources"]:
                            assert Path(f).exists(), f"fonte faltando {f}"
                            srcs.add(str(f))
            assert expect == 128, f"{piece['id']}/{art['id']} termina {expect - 1}"
    measured = measure_all(sorted(srcs), jobs=jobs)
    srs = {m["sample_rate"] for m in measured.values()}
    assert len(srs) == 1, f"SR misturados {srs}"
    sr = srs.pop()
    bps = sorted({m["bit_depth"] for m in measured.values()})
    if out.exists():
        shutil.rmtree(out)
    (out / "audio").mkdir(parents=True)
    jobs_list, size_by_role, frames_by_role, padded, empty_stems = [], {}, {}, [], []
    pieces_json, slots_json = [], []
    for piece in pieces:
        arts_json = []
        for art in piece["articulations"]:
            layers_json = []
            for layer in art["layers"]:
                takes_json = []
                for ti, take in enumerate(layer["takes"], 1):
                    stem_frames = []
                    for s in take["stems"]:
                        ms = [measured[str(f)] for f in s["sources"]]
                        # par mono->estereo pode divergir de frames na fonte:
                        # canal curto completado com silencio no fim (registrado)
                        stem_frames.append(max(m["frames"] for m in ms))
                    take_frames = max(stem_frames)
                    base = (f"{piece['id']}-{art['id']}-v{layer['vel_min']:03d}-"
                            f"{layer['vel_max']:03d}-t{ti:02d}")
                    stems_json = []
                    for s, fr in zip(take["stems"], stem_frames):
                        dest_rel = f"audio/{base}-{s['role']}-{s['name']}.flac"
                        src_list = [str(f) for f in s["sources"]]
                        is_flac = all(f.lower().endswith(".flac") for f in src_list)
                        src_min = min(measured[str(f)]["frames"] for f in src_list)
                        pad = take_frames if src_min < take_frames else 0
                        if pad:
                            padded.append({"file": dest_rel, "from_frames": src_min,
                                           "to_frames": take_frames})
                        if len(src_list) == 2:
                            kind = "join"
                        elif is_flac and not pad:
                            kind = "copy"
                        else:
                            kind = "convert"
                        jobs_list.append((kind, src_list, str(out / dest_rel), pad))
                        m = measured[src_list[0]]
                        if len(src_list) == 2:
                            m2 = measured[src_list[1]]
                            peaks = [x for x in (m["peak_dbfs"], m2["peak_dbfs"])
                                     if x is not None]
                            rms = round(10 * math.log10(
                                (10 ** (m["rms_dbfs"] / 10) +
                                 10 ** (m2["rms_dbfs"] / 10)) / 2), 2) \
                                if m["rms_dbfs"] is not None else None
                            entry_m = {"peak_dbfs": max(peaks) if peaks else None,
                                       "rms_dbfs": rms,
                                       "dc": round((m["dc"] + m2["dc"]) / 2, 6),
                                       "lead_silence_ms": min(m["lead_silence_ms"],
                                                              m2["lead_silence_ms"]),
                                       "tail_silence_ms": min(m["tail_silence_ms"],
                                                              m2["tail_silence_ms"])}
                            channels = 2
                        else:
                            entry_m = {k: m[k] for k in
                                       ("peak_dbfs", "rms_dbfs", "dc",
                                        "lead_silence_ms", "tail_silence_ms")}
                            channels = m["channels"]
                        if m["empty"]:
                            empty_stems.append(dest_rel)
                        entry = {"role": s["role"], "name": s["name"],
                                 "file": dest_rel, "channels": channels,
                                 "frames": take_frames, "gain_db": 0.0, **entry_m,
                                 "source_files": s.get("source_files_rel") or src_list,
                                 "bytes": 0}
                        for k in ("mic_layer", "bus", "optional", "default_enabled",
                                  "source_mic"):
                            if k in s:
                                entry[k] = s[k]
                        if pad:
                            entry["padded_silence_frames"] = take_frames - src_min
                        stems_json.append(entry)
                        frames_by_role[s["role"]] = frames_by_role.get(s["role"], 0) \
                            + take_frames * channels
                    takes_json.append({"source_ref": take.get("source_ref"),
                                       "stems": stems_json})
                layers_json.append({"vel_min": layer["vel_min"],
                                    "vel_max": layer["vel_max"],
                                    "takes": takes_json})
            art_json = {"id": art["id"], "source_ref": art.get("source_ref"),
                        "layers": layers_json}
            if art.get("openness") is not None:
                art_json["openness"] = art["openness"]
            if art.get("extra"):
                art_json.update(art["extra"])
            arts_json.append(art_json)
        pj = {"id": piece["id"], "family": piece["family"], "label": piece["label"],
              "diameter_in": piece.get("diameter_in"),
              "depth_in": piece.get("depth_in"),
              "finish_id": piece.get("finish_id"), "gain_db": 0.0,
              "close_mics_source": piece.get("close_mics_source", []),
              "articulations": arts_json}
        if piece.get("extra"):
            pj.update(piece["extra"])
        pieces_json.append(pj)
        if piece.get("slot"):
            slots_json.append({**piece["slot"], "piece_id": piece["id"]})
    print(f"escrevendo {len(jobs_list)} stems em {out} (jobs={jobs})...", flush=True)
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        results = list(ex.map(_write_job, jobs_list, chunksize=16))
    bad = [r for r in results if r[1] is False]
    assert not bad, f"lossless/padding falhou: {bad[:5]}"
    for pj in pieces_json:
        for art in pj["articulations"]:
            for layer in art["layers"]:
                for take in layer["takes"]:
                    for s in take["stems"]:
                        s["bytes"] = (out / s["file"]).stat().st_size
                        size_by_role[s["role"]] = size_by_role.get(s["role"], 0) + s["bytes"]
    kit = {"schema_version": 1, "id": cfg["id"], "name": cfg["name"],
           "source": cfg["source"], "sample_rate": sr, "bit_depth": bps,
           "includes_bleed_stems": any(
               s["role"] == "bleed" for pj in pieces_json
               for a in pj["articulations"] for l in a["layers"]
               for t in l["takes"] for s in t["stems"]),
           "slots": slots_json, "empty_slots": cfg.get("empty_slots", []),
           "pieces": pieces_json, "counts": counts}
    if cfg.get("extra_kit"):
        kit.update(cfg["extra_kit"])
    (out / "kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False))
    (out / "LICENSE.txt").write_text(cfg["license_text"])
    (out / "NOTICE.txt").write_text(cfg["notice_text"])
    write_manifest(out)
    pack_bytes = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    ram = sum(frames_by_role.values()) * 4
    ram_nb = sum(v for k, v in frames_by_role.items() if k != "bleed") * 4
    report = {"kit": cfg["id"], "source_commit": cfg["source"].get("commit"),
              "pack_bytes": pack_bytes, "pack_bytes_por_role": size_by_role,
              "pack_bytes_sem_bleed": pack_bytes - size_by_role.get("bleed", 0),
              "ram_float32_bytes": ram, "ram_float32_sem_bleed_bytes": ram_nb,
              "ram_int16_bytes": ram // 2, "ram_int16_sem_bleed_bytes": ram_nb // 2,
              "sample_rate": sr, "bit_depth": bps, "counts": counts,
              "empty_slots": cfg.get("empty_slots", []),
              "stems_padded_silence": len(padded), "padded_detail": padded[:20],
              "empty_stems": empty_stems,
              "tempo_conversao_s": round(time.time() - t0, 1),
              "includes_bleed": kit["includes_bleed_stems"]}
    (out / "relatorio-conversao.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report, indent=1, ensure_ascii=False), flush=True)
    return report


def write_manifest(out):
    out = Path(out)
    lines = []
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name != "manifest.sha256":
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                         f"{p.relative_to(out)}")
    (out / "manifest.sha256").write_text("\n".join(lines) + "\n")


def make_sem_bleed(pack_dir, out_dir):
    """Variante sem stems bleed: hardlinks locais p/ áudio (declarado),
    kit.json filtrado, manifest próprio. Instalador deve materializar.
    Se o kit não tem bleed, variante = mesmo conteúdo (registrado)."""
    pack, out = Path(pack_dir), Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    (out / "audio").mkdir(parents=True)
    kit = json.loads((pack / "kit.json").read_text())
    tinha_bleed = kit.get("includes_bleed_stems", False)
    kit["id"] = kit["id"] + "-sem-bleed"
    kit["includes_bleed_stems"] = False
    counts = {"pieces": 0, "articulations": 0, "layers": 0, "takes": 0, "stems": 0}
    for piece in kit["pieces"]:
        counts["pieces"] += 1
        for art in piece["articulations"]:
            counts["articulations"] += 1
            for layer in art["layers"]:
                counts["layers"] += 1
                for take in layer["takes"]:
                    counts["takes"] += 1
                    take["stems"] = [s for s in take["stems"] if s["role"] != "bleed"]
                    counts["stems"] += len(take["stems"])
                    for s in take["stems"]:
                        dst = out / s["file"]
                        if not dst.exists():
                            os.link(pack / s["file"], dst)
    kit["counts"] = counts
    (out / "kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False))
    for name in ("LICENSE.txt", "NOTICE.txt"):
        shutil.copyfile(pack / name, out / name)
    write_manifest(out)
    rep = json.loads((pack / "relatorio-conversao.json").read_text())
    rep2 = dict(rep)
    rep2["kit"] = kit["id"]
    rep2["includes_bleed"] = False
    rep2["counts"] = counts
    rep2["pack_bytes"] = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    # RAM sem bleed recalculada dos stems restantes
    frames = sum(s["frames"] * s["channels"] for piece in kit["pieces"]
                 for a in piece["articulations"] for l in a["layers"]
                 for t in l["takes"] for s in t["stems"])
    rep2["ram_float32_bytes"] = frames * 4
    rep2["ram_float32_sem_bleed_bytes"] = frames * 4
    rep2["ram_int16_bytes"] = frames * 2
    rep2["ram_int16_sem_bleed_bytes"] = frames * 2
    rep2["hardlinks_locais_audio"] = True
    rep2["nota"] = ("audio/ sao hardlinks locais p/ o pack principal; "
                    "materializar ao empacotar" +
                    ("" if tinha_bleed else
                     "; kit-fonte nao tem stems bleed: variante = mesmo conteudo"))
    (out / "relatorio-conversao.json").write_text(
        json.dumps(rep2, indent=1, ensure_ascii=False))
    return rep2
