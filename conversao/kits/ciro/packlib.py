#!/usr/bin/env python3
"""CIRO (Arena+Jazz) — biblioteca de conversão p/ pack OpenDrums.

Mesmas regras da piloto Studio: sem normalização/EQ/compressão/resample/trim;
SR/bit depth nativos; stem mono FLAC da fonte copiado bit a bit; pares mono
L/R juntados em estéreo lossless (verificado por hash de PCM); take alinhado
(mesmo nº de frames em todos os stems) ou a conversão aborta registrando.
Exceções declaradas por stem: inversão de fase (Arena snare-bottom) e
conversão WAV->FLAC lossless se a fonte for WAV (verificado por PCM).
Nenhum código da fonte é executado; só lemos áudio/texto com ffmpeg/nossas
ferramentas. Jobs=1 por padrão (VM apertada, frentes em paralelo).
"""
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path.home() / "workspace/opendrums"


def flac_streaminfo(path):
    with open(path, "rb") as f:
        head = f.read(42)
    if head[:4] != b"fLaC" or head[4] & 0x7F != 0:
        raise ValueError(f"não é FLAC STREAMINFO: {path}")
    si = head[8:42]
    sr = (si[10] << 12) | (si[11] << 4) | (si[12] >> 4)
    ch = ((si[12] >> 1) & 0x7) + 1
    bps = (((si[12] & 0x1) << 4) | (si[13] >> 4)) + 1
    frames = int.from_bytes(si[14:18], "big") & ((1 << 36) - 1)
    return {"sample_rate": sr, "channels": ch, "bit_depth": bps, "frames": frames}


def wav_info(path):
    with open(path, "rb") as f:
        data = f.read(1 << 20)
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError(f"não é WAV: {path}")
    pos, fmt, data_bytes = 12, None, None
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        if cid == b"fmt ":
            audio_fmt, ch, sr = struct.unpack("<HHI", data[pos + 8:pos + 16])
            bits = struct.unpack("<H", data[pos + 22:pos + 24])[0]
            fmt = {"sample_rate": sr, "channels": ch, "bit_depth": bits,
                   "audio_format": audio_fmt}
            if audio_fmt == 0xFFFE and size >= 40:  # extensible: subformat GUID
                fmt["audio_format"] = struct.unpack("<H", data[pos + 32:pos + 34])[0]
        elif cid == b"data":
            data_bytes = size
            if fmt:
                break
        pos += 8 + size + (size & 1)
    if not fmt or data_bytes is None:
        raise ValueError(f"WAV sem fmt/data no 1º MB: {path}")
    block = fmt["channels"] * ((fmt["bit_depth"] + 7) // 8)
    fmt["frames"] = data_bytes // block
    return fmt


def audio_info(path):
    p = str(path).lower()
    if p.endswith(".flac"):
        return flac_streaminfo(path)
    if p.endswith((".wav", ".wave")):
        return wav_info(path)
    raise ValueError(f"formato não suportado: {path}")


def decode_f32(path):
    """Decodifica p/ float32 interleaved (canais nativos). Um arquivo por vez."""
    info = audio_info(path)
    raw = subprocess.run(["ffmpeg", "-threads", "1", "-v", "error", "-i", str(path),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    vals = np.frombuffer(raw, dtype="<f4")
    ch = info["channels"]
    vals = vals[: (len(vals) // ch) * ch].reshape(-1, ch)
    return info, vals


def measure(path):
    """Pico/RMS/DC/silêncios do arquivo (todos os canais), streaming por chunks
    via decode completo de UM arquivo (takes são curtos; nada de kit em RAM)."""
    info, vals = decode_f32(path)
    if len(vals) == 0:
        return {**info, "peak_dbfs": None, "rms_dbfs": None, "dc": 0.0,
                "lead_silence_ms": None, "tail_silence_ms": None, "empty": True,
                "peak_linear": 0.0}
    flat = vals.astype(np.float64)
    peak = float(np.max(np.abs(flat)))
    rms = float(np.sqrt(np.mean(flat ** 2)))
    mono_max = np.max(np.abs(vals), axis=1)
    thresh = 10 ** (-60 / 20)
    above = np.flatnonzero(mono_max > thresh)
    first = int(above[0]) if len(above) else 0
    last = int(above[-1]) if len(above) else 0
    sr = info["sample_rate"]
    return {
        **info,
        "peak_dbfs": round(20 * math.log10(peak), 2) if peak > 0 else None,
        "rms_dbfs": round(20 * math.log10(rms), 2) if rms > 0 else None,
        "dc": round(float(np.mean(flat)), 6),
        "lead_silence_ms": round(1000 * first / sr, 2),
        "tail_silence_ms": round(1000 * (len(vals) - 1 - last) / sr, 2),
        "empty": peak == 0.0,
        "peak_linear": peak,
        "frames_decoded": int(len(vals)),
    }


def pcm_s32(path):
    return subprocess.run(["ffmpeg", "-threads", "1", "-v", "error", "-i", str(path),
                           "-f", "s32le", "-"], capture_output=True, check=True).stdout


def _flac_encode_raw(raw_s32, sr, ch, bps, dest):
    """Codifica PCM s32le (valores já na escala do bit depth) em FLAC bps."""
    cmd = ["ffmpeg", "-threads", "1", "-v", "error", "-y", "-f", "s32le", "-ar", str(sr),
           "-ac", str(ch), "-i", "-", "-c:a", "flac",
           "-compression_level", "8", "-sample_fmt", "s32",
           "-bits_per_raw_sample", str(bps), str(dest)]
    subprocess.run(cmd, input=raw_s32, check=True)


def write_stem(srcs, dest, invert=False):
    """Escreve um stem. srcs: 1 arquivo (mono/estéreo) ou 2 mono (L,R).
    Devolve dict com método e verificação lossless (hash de PCM)."""
    infos = [audio_info(s) for s in srcs]
    sr = infos[0]["sample_rate"]; bps = infos[0]["bit_depth"]
    assert all(i["sample_rate"] == sr and i["bit_depth"] == bps for i in infos), \
        f"SR/bps divergentes em {srcs}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if len(srcs) == 1 and not invert and str(srcs[0]).lower().endswith(".flac"):
        shutil.copyfile(srcs[0], dest)
        return {"method": "flac-copy-bit-exact", "lossless_verified": True}
    if len(srcs) == 2:
        assert all(i["channels"] == 1 for i in infos), f"par não-mono: {srcs}"
        la = np.frombuffer(pcm_s32(srcs[0]), dtype="<i4").astype(np.int64)
        ra = np.frombuffer(pcm_s32(srcs[1]), dtype="<i4").astype(np.int64)
        assert len(la) == len(ra), f"L/R frames divergem: {srcs}"
        if invert:
            la, ra = -la, -ra
        inter = np.empty(len(la) * 2, dtype="<i4")
        inter[0::2] = la.astype("<i4"); inter[1::2] = ra.astype("<i4")
        _flac_encode_raw(inter.tobytes(), sr, 2, bps, dest)
        ok = hashlib.md5(pcm_s32(dest)).hexdigest() == \
            hashlib.md5(inter.tobytes()).hexdigest()
        return {"method": "stereo-join-lossless" + ("+phase-invert" if invert else ""),
                "lossless_verified": bool(ok)}
    # 1 arquivo: WAV->FLAC ou inversão de fase
    ch = infos[0]["channels"]
    arr = np.frombuffer(pcm_s32(srcs[0]), dtype="<i4").astype(np.int64)
    if invert:
        # escala s32 do ffmpeg: valor = amostra << (32-bps). Negar na escala
        # s32 equivale a negar a amostra; checa overflow do mínimo.
        if np.any(arr == -2**31):
            raise ValueError(f"overflow ao inverter fase (amostra mínima): {srcs[0]}")
        arr = -arr
    raw = arr.astype("<i4").tobytes()
    _flac_encode_raw(raw, sr, ch, bps, dest)
    ok = hashlib.md5(pcm_s32(dest)).hexdigest() == hashlib.md5(raw).hexdigest()
    method = ("phase-invert-lossless" if invert else "wav-to-flac-lossless")
    return {"method": method, "lossless_verified": bool(ok)}


def _measure_worker(path):
    return path, measure(path)


class MeasureCache:
    def __init__(self, cache_file):
        self.file = Path(cache_file)
        self.cache = json.loads(self.file.read_text()) if self.file.exists() else {}
        self.dirty = 0

    def get(self, path):
        st = Path(path).stat()
        key = f"{path}|{st.st_size}|{int(st.st_mtime)}"
        if key not in self.cache:
            self.cache[key] = measure(path)
            self.dirty += 1
            if self.dirty % 200 == 0:
                self.save()
                print(f"  medidos {self.dirty} (cache {len(self.cache)})", flush=True)
        return self.cache[key]

    def save(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(self.cache))


def build_pack(spec, out_dir, cache_file):
    """spec: ver converters arena/jazz. Gera pack completo + relatorio-conversao.json.
    spec['pieces']: lista ordenada de dicts peça (schema kit.json) com
    articulations->layers->takes; cada take tem 'stems_plan':
    [{role,name,srcs:[Path...],invert?:bool,extra?:dict}] e metadados do take.
    """
    t0 = time.time()
    out_dir = Path(out_dir)
    src_root = Path(spec["source_root"])
    # licença: reconfirmar antes de gerar qualquer coisa
    lic_text = Path(spec["license_file"]).read_text(errors="replace")
    for needle in spec["license_must_contain"]:
        if needle not in lic_text:
            sys.exit(f"ERRO licença: '{needle}' não está em {spec['license_file']} — pack NÃO gerado")
    cache = MeasureCache(cache_file)

    # plano (antes de medir/escrever)
    plan = []  # (dest_rel, stem_plan, take_ref)
    take_refs = []  # (piece, art, layer, ti, take)
    for piece in spec["pieces"]:
        for art in piece["articulations"]:
            for layer in art["layers"]:
                for ti, take in enumerate(layer["takes"], 1):
                    take_refs.append((piece, art, layer, ti, take))
                    base = (f"{piece['id']}-{art['id']}-v{layer['vel_min']:03d}-"
                            f"{layer['vel_max']:03d}-t{ti:02d}")
                    for sp in take["stems_plan"]:
                        dest_rel = f"audio/{base}-{sp['role']}-{sp['name']}.flac"
                        plan.append((dest_rel, sp, take))
    # medição dos arquivos-fonte únicos, jobs=2 (VM apertada)
    unique = sorted({str(s) for _, sp, _ in plan for s in sp["srcs"]})
    todo = []
    for path in unique:
        st = Path(path).stat()
        if f"{path}|{st.st_size}|{int(st.st_mtime)}" not in cache.cache:
            todo.append(path)
    print(f"medindo {len(todo)} de {len(unique)} arquivos-fonte (jobs=2)...", flush=True)
    if todo:
        from multiprocessing import Pool
        with Pool(2) as pool:
            for i, (path, m) in enumerate(
                    pool.imap_unordered(_measure_worker, todo, chunksize=8), 1):
                st = Path(path).stat()
                cache.cache[f"{path}|{st.st_size}|{int(st.st_mtime)}"] = m
                if i % 500 == 0:
                    print(f"  medidos {i}/{len(todo)}", flush=True)
                    cache.save()
        cache.save()
    # alinhamento + SR/bps
    sr_set, bps_set = set(), set()
    for piece, art, layer, ti, take in take_refs:
        frames = set()
        for sp in take["stems_plan"]:
            for s in sp["srcs"]:
                m = cache.get(s)
                sr_set.add(m["sample_rate"]); bps_set.add(m["bit_depth"])
                frames.add(m["frames_decoded"])
        if len(frames) != 1:
            raise SystemExit(
                f"ERRO alinhamento {piece['id']}/{art['id']} "
                f"v{layer['vel_min']}-{layer['vel_max']} take{ti}: frames={frames}")
        take["_frames"] = frames.pop()
    if len(sr_set) != 1:
        raise SystemExit(f"ERRO: SR misturados {sr_set}")
    sample_rate = sr_set.pop()
    print(f"{spec['kit_id']}: {len(plan)} stems planejados, SR {sample_rate}, bps {sorted(bps_set)}")

    if out_dir.exists():
        # só apaga pack nosso conhecido (tem kit.json com mesmo id)
        kj = out_dir / "kit.json"
        if not kj.exists() or json.loads(kj.read_text()).get("id") != spec["kit_id"]:
            sys.exit(f"ERRO: {out_dir} existe e não é pack {spec['kit_id']} — não apago")
        shutil.rmtree(out_dir)
    (out_dir / "audio").mkdir(parents=True)

    methods = {}
    for i, (dest_rel, sp, take) in enumerate(plan, 1):
        dest = out_dir / dest_rel
        res = write_stem(sp["srcs"], dest, invert=bool(sp.get("invert")))
        if not res["lossless_verified"]:
            raise SystemExit(f"ERRO lossless falhou: {dest_rel}")
        methods[res["method"]] = methods.get(res["method"], 0) + 1
        m = cache.get(sp["srcs"][0])
        # pico/rms do stem: p/ par L/R combina os dois canais medidos
        if len(sp["srcs"]) == 2:
            m2 = cache.get(sp["srcs"][1])
            peak = max(m["peak_linear"], m2["peak_linear"])
            rms_lin = math.sqrt((10 ** (m["rms_dbfs"] / 10) +
                                 10 ** (m2["rms_dbfs"] / 10)) / 2) \
                if m["rms_dbfs"] is not None and m2["rms_dbfs"] is not None else None
            peak_db = round(20 * math.log10(peak), 2) if peak > 0 else None
            rms_db = round(20 * math.log10(rms_lin), 2) if rms_lin else None
            dc = round((m["dc"] + m2["dc"]) / 2, 6)
            lead = min(x for x in (m["lead_silence_ms"], m2["lead_silence_ms"]) if x is not None)
            tail = min(x for x in (m["tail_silence_ms"], m2["tail_silence_ms"]) if x is not None)
            channels = 2
        else:
            peak_db, rms_db, dc = m["peak_dbfs"], m["rms_dbfs"], m["dc"]
            lead, tail = m["lead_silence_ms"], m["tail_silence_ms"]
            channels = m["channels"]
        entry = {
            "role": sp["role"], "name": sp["name"], "file": dest_rel,
            "channels": channels, "frames": take["_frames"], "gain_db": 0.0,
            "peak_dbfs": peak_db, "rms_dbfs": rms_db,
            "dc": -dc if sp.get("invert") else dc,
            "lead_silence_ms": lead, "tail_silence_ms": tail,
            "source_files": [str(Path(s).relative_to(src_root)) for s in sp["srcs"]],
            "bytes": dest.stat().st_size,
        }
        if sp.get("invert"):
            entry["phase_inverted"] = True
        if sp.get("bus"):
            entry["bus"] = sp["bus"]
        take.setdefault("stems", []).append(entry)
        if i % 1000 == 0:
            print(f"  escritos {i}/{len(plan)}", flush=True)

    # limpa plano e monta kit.json
    counts = {"pieces": 0, "articulations": 0, "layers": 0, "takes": 0, "stems": 0}
    size_by_role, frames_by_role = {}, {}
    for piece in spec["pieces"]:
        counts["pieces"] += 1
        for art in piece["articulations"]:
            counts["articulations"] += 1
            for layer in art["layers"]:
                counts["layers"] += 1
                for take in layer["takes"]:
                    counts["takes"] += 1
                    take.pop("stems_plan", None); take.pop("_frames", None)
                    for s in take["stems"]:
                        counts["stems"] += 1
                        size_by_role[s["role"]] = size_by_role.get(s["role"], 0) + s["bytes"]
                        frames_by_role[s["role"]] = frames_by_role.get(s["role"], 0) + \
                            s["frames"] * s["channels"]
    kit = {
        "schema_version": 1, "id": spec["kit_id"], "name": spec["kit_name"],
        "source": spec["source"], "sample_rate": sample_rate,
        "bit_depth": sorted(bps_set), "includes_bleed_stems": True,
        "slots": spec["slots"], "empty_slots": spec["empty_slots"],
        "pieces": spec["pieces"], "counts": counts,
    }
    if spec.get("mic_layout"):
        kit["mic_layout"] = spec["mic_layout"]
    if spec.get("extra_kit_fields"):
        kit.update(spec["extra_kit_fields"])
    (out_dir / "kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False))
    (out_dir / "LICENSE.txt").write_text(lic_text)
    (out_dir / "NOTICE.txt").write_text(spec["notice_text"])
    write_manifest(out_dir)

    pack_bytes = sum(p.stat().st_size for p in out_dir.rglob("*") if p.is_file())
    ram = sum(frames_by_role.values())
    report = {
        "kit": spec["kit_id"], "source_commit": spec["source"].get("commit"),
        "pack_bytes": pack_bytes, "pack_bytes_por_role": size_by_role,
        "pack_bytes_sem_bleed": pack_bytes - size_by_role.get("bleed", 0),
        "ram_float32_bytes": ram * 4,
        "ram_float32_sem_bleed_bytes": (ram - frames_by_role.get("bleed", 0)) * 4,
        "ram_int16_bytes": ram * 2,
        "ram_int16_sem_bleed_bytes": (ram - frames_by_role.get("bleed", 0)) * 2,
        "sample_rate": sample_rate, "bit_depth": sorted(bps_set),
        "counts": counts, "empty_slots": spec["empty_slots"],
        "stem_write_methods": methods,
        "tempo_conversao_s": round(time.time() - t0, 1),
        "includes_bleed": True,
    }
    (out_dir / "relatorio-conversao.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return report


def write_manifest(out_dir):
    out_dir = Path(out_dir)
    lines = []
    for p in sorted(out_dir.rglob("*")):
        if p.is_file() and p.name != "manifest.sha256":
            h = hashlib.sha256()
            with open(p, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            lines.append(f"{h.hexdigest()}  {p.relative_to(out_dir)}")
    (out_dir / "manifest.sha256").write_text("\n".join(lines) + "\n")


def make_sem_bleed(pack_dir, variant_dir):
    """Variante sem stems bleed: FLACs via hardlink local (declarado),
    kit.json/manifest próprios. Calibração (gain_db) preservada."""
    pack_dir, variant_dir = Path(pack_dir), Path(variant_dir)
    kit = json.loads((pack_dir / "kit.json").read_text())
    if variant_dir.exists():
        kj = variant_dir / "kit.json"
        if not kj.exists() or json.loads(kj.read_text()).get("id") != kit["id"] + "-sem-bleed":
            sys.exit(f"ERRO: {variant_dir} existe e não é variante esperada — não apago")
        shutil.rmtree(variant_dir)
    (variant_dir / "audio").mkdir(parents=True)
    counts = {"pieces": 0, "articulations": 0, "layers": 0, "takes": 0, "stems": 0}
    size_by_role, frames_by_role = {}, {}
    for piece in kit["pieces"]:
        counts["pieces"] += 1
        for art in piece["articulations"]:
            counts["articulations"] += 1
            for layer in art["layers"]:
                counts["layers"] += 1
                for take in layer["takes"]:
                    counts["takes"] += 1
                    kept = []
                    for s in take["stems"]:
                        if s["role"] == "bleed":
                            continue
                        src, dst = pack_dir / s["file"], variant_dir / s["file"]
                        try:
                            os.link(src, dst)
                        except OSError:
                            shutil.copyfile(src, dst)
                        kept.append(s)
                        counts["stems"] += 1
                        size_by_role[s["role"]] = size_by_role.get(s["role"], 0) + s["bytes"]
                        frames_by_role[s["role"]] = frames_by_role.get(s["role"], 0) + \
                            s["frames"] * s["channels"]
                    take["stems"] = kept
    kit["id"] = kit["id"] + "-sem-bleed"
    kit["name"] = kit["name"] + " (sem bleed)"
    kit["includes_bleed_stems"] = False
    kit["counts"] = counts
    kit["variant"] = {
        "of": kit["id"].replace("-sem-bleed", ""),
        "note": ("Variante sem stems bleed; arquivos FLAC locais via hardlink "
                 "para o pack completo (mesmo conteúdo, manifest próprio). "
                 "gain_db de calibração preservados do pack completo."),
    }
    (variant_dir / "kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False))
    shutil.copyfile(pack_dir / "LICENSE.txt", variant_dir / "LICENSE.txt")
    notice = (pack_dir / "NOTICE.txt").read_text()
    (variant_dir / "NOTICE.txt").write_text(
        notice + "\nVariant note: this is the no-bleed variant — bleed stems "
        "(close microphones of other pieces) are omitted; all other stems, "
        "attribution and licence are identical to the full pack.\n")
    write_manifest(variant_dir)
    pack_bytes = sum(p.stat().st_size for p in variant_dir.rglob("*") if p.is_file())
    ram = sum(frames_by_role.values())
    report = {
        "kit": kit["id"], "variant_of": kit["variant"]["of"],
        "pack_bytes": pack_bytes, "pack_bytes_por_role": size_by_role,
        "ram_float32_bytes": ram * 4, "ram_int16_bytes": ram * 2,
        "sample_rate": kit["sample_rate"], "bit_depth": kit["bit_depth"],
        "counts": counts, "includes_bleed": False,
        "hardlinks_locais": True,
    }
    (variant_dir / "relatorio-conversao.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return report
