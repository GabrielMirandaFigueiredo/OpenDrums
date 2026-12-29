#!/usr/bin/env python3
"""
OpenDrums — conversor de kits-fonte para o pack do motor novo (MOTOR-NOVO.md §4).

Uso:
  python3 converter.py drskit --fonte ~/workspace/opendrums/fontes/drskit-sfz \
      --saida ~/workspace/opendrums/packs/studio-kit [--sem-bleed] [--jobs 4]

Princípios (decisões aprovadas, não mudar sem Gabriel):
- Tabela de mapeamento escrita à mão por kit (MAPPINGS abaixo). Nada de
  mapeamento automático por nome de arquivo além do que a tabela declara.
- Sem normalização por arquivo, sem EQ/compressão, sem resample: sample rate
  e bit depth nativos preservados. Stem mono = FLAC da fonte copiado bit a
  bit; stem estéreo (overhead/room) = junção lossless dos dois mono da fonte
  (verificada por hash do PCM decodificado).
- Sem trim nesta versão: alinhamento close/overhead/room é o da fonte,
  intacto. O conversor MEDE silêncio inicial/final, pico, RMS e DC por stem
  e grava no kit.json; trim comum futuro usa esses números.
- Take = uma execução com todos os stems alinhados. Stem faltando ou
  duração divergente entre stems do take = erro de conversão (aborta).
- Licença viaja com o pack: LICENSE.txt (cópia da fonte) + NOTICE.txt
  (atribuição + modificações). Kit sem licença confirmada não é gerado:
  o conversor exige o arquivo LICENSE na fonte e confere o SPDX declarado
  na tabela contra o texto.
- Saída: kit.json + audio/*.flac + LICENSE.txt + NOTICE.txt +
  manifest.sha256 + relatorio-conversao.json (medições).

Reutilizável: kits sfzinstruments no mesmo formato (regiões SFZ com
lovel/hivel/seq_*) entram como nova entrada em MAPPINGS. Formatos
diferentes (DrumGizmo XML multicanal, pastas de WAV) ganham um leitor
novo que produz a mesma estrutura intermediária (peça→articulação→
camada→take→stems) e reusam escrita/validação/medição daqui.
"""
import argparse
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

# ---------------------------------------------------------------------------
# Tabela de mapeamento manual — DRSKit (Studio Kit)
# Fonte: sfzinstruments/DrumGizmo.DRSKit (CC-BY 4.0), estrutura conferida
# em 28/12/2026: Samples/<Articulação>/<hit>-<Articulação>-<Mic>.flac,
# 13 canais de mic, regiões em Data/region/<Articulação>.txt.
# ---------------------------------------------------------------------------

DRSKIT_MICS = [
    "Kdrum_back", "Kdrum_front", "Snare_top", "Snare_bottom",
    "Tom1", "Tom2", "Tom3", "Hihat", "Ride",
    "OHL", "OHR", "AmbL", "AmbR",
]
# Overhead e ambiência viram stems estéreo; o resto é mono.
DRSKIT_STEREO = {"overhead": ("OHL", "OHR"), "room": ("AmbL", "AmbR")}

# pasta-fonte -> (peça, articulação, openness ou None)
# openness: proposta de calibração do hi-hat contínuo (0 fechado .. 1 aberto),
# a confirmar de ouvido por Gabriel; não é dado da fonte.
DRSKIT_ARTICULATIONS = {
    "Kdrum_without_contact": ("kick", "hit", None),
    "Kdrum_with_contact": ("kick", "hit-contact", None),
    "Snare": ("snare", "hit", None),
    "Snare_rest": ("snare", "rimshot", None),      # key 40 no keymap da fonte
    "Snare_rim": ("snare", "sidestick", None),     # key 37
    "Snare_whisker": ("snare", "whisker", None),
    "Snare_circle_whisker": ("snare", "circle-whisker", None),
    "Tom1": ("tom1", "hit", None),
    "Tom1_whisker": ("tom1", "whisker", None),
    "Tom2": ("floor1", "hit", None),               # surdo 1 (README da fonte)
    "Tom2_whisker": ("floor1", "whisker", None),
    "Tom3": ("floor2", "hit", None),               # surdo 2
    "Tom3_whisker": ("floor2", "whisker", None),
    "Hihat_closed_shank": ("hihat", "closed", 0.0),
    "Hihat_closed": ("hihat", "closed-tip", 0.12),
    "Hihat_semi_open": ("hihat", "semi-open", 0.5),
    "Hihat_open_tip": ("hihat", "open-tip", 0.85),
    "Hihat_open": ("hihat", "open", 1.0),
    "Hihat_foot": ("hihat", "pedal", 0.0),
    "Hihat_closed_whisker": ("hihat", "closed-whisker", 0.12),
    "Hihat_open_whisker": ("hihat", "open-whisker", 0.9),
    "Crash_left_shank": ("crash1", "hit", None),
    "Crash_left_tip": ("crash1", "tip", None),
    "Crash_left_whisker": ("crash1", "whisker", None),
    "Crash_right_shank": ("crash2", "hit", None),
    "Crash_right_tip": ("crash2", "tip", None),
    "Crash_right_whisker": ("crash2", "whisker", None),
    "Ride_tip": ("ride", "hit", None),
    "Ride_tip_bell": ("ride", "bell", None),
    "Ride_shank": ("ride", "shank", None),
    "Ride_shank_bell": ("ride", "shank-bell", None),
    "Ride_tip_chain": ("ride", "tip-chain", None),
    "Ride_tip_bell_chain": ("ride", "bell-chain", None),
    "Ride_rest": ("ride", "rest", None),
    "Ride_whisker": ("ride", "whisker", None),
}

# peça -> (família, label, slot, strip, chokeGroup, mics close próprios)
# strip: índice nas 14 strips aprovadas (MOTOR-NOVO.md §6).
# DRSKit: 1 tom suspenso + 2 surdos -> slots tom1, tom3, floor
# (tom2 fica vazio neste kit; splash/china/cowbell/tambourine idem).
# Crashes NÃO têm mic close na fonte (só overhead/ambiência + bleed).
DRSKIT_PIECES = {
    "kick":   ("kick",   "Bumbo",                    "kick",   0, 0, ["Kdrum_back", "Kdrum_front"]),
    "snare":  ("snare",  "Caixa",                    "snare",  1, 0, ["Snare_top", "Snare_bottom"]),
    "tom1":   ("tom",    "Tom suspenso",             "tom1",   2, 0, ["Tom1"]),
    "floor1": ("tom",    "Surdo 1",                  "tom3",   4, 0, ["Tom2"]),
    "floor2": ("tom",    "Surdo 2",                  "floor",  5, 0, ["Tom3"]),
    "hihat":  ("hihat",  "Chimbal Paiste Formula 602 Medium", "hihat", 6, 1, ["Hihat"]),
    "crash1": ("cymbal", "Crash esquerdo Paiste Giant Beat",  "crash1", 7, 2, []),
    "crash2": ("cymbal", "Crash direito Paiste Formula 602",  "crash2", 8, 3, []),
    "ride":   ("cymbal", "Ride Paiste Formula 602 thin crash", "ride", 9, 4, ["Ride"]),
}

MAPPINGS = {
    "drskit": {
        "kit_id": "studio-kit",
        "kit_name": "Studio Kit",
        "source_name": "DRSKit v1.0 (DrumGizmo team / Jes Eiler, DRSDrums; SFZ port by kinwie)",
        "source_url": "https://github.com/sfzinstruments/DrumGizmo.DRSKit",
        "license_spdx": "CC-BY-4.0",
        "license_must_contain": "Creative Commons Attribution 4.0",
        "attribution": (
            "Studio Kit samples: DRSKit by the DrumGizmo team "
            "(Lars Muldjord, Bent Bisballe Nyeng), kit lent by Jes Eiler of "
            "DRSDrums, licensed CC BY 4.0; SFZ port by kinwie. "
            "Drum samples provided by DrumGizmo.org."
        ),
        "finish_id": "studio-red-lacquer",  # visual proposto na lista; não é medida
        "mics": DRSKIT_MICS,
        "stereo_stems": DRSKIT_STEREO,
        "articulations": DRSKIT_ARTICULATIONS,
        "pieces": DRSKIT_PIECES,
        # caminho dentro do repo da fonte
        "samples_dir": "DrumGizmo/DRSKit/Samples",
        "region_dir": "DrumGizmo/DRSKit/Data/region",
        "macro_file": "DrumGizmo/DRSKit/Data/macro.txt",
    }
}

MIC_STEM_NAME = {
    "Kdrum_back": "kick-back", "Kdrum_front": "kick-front",
    "Snare_top": "snare-top", "Snare_bottom": "snare-bottom",
    "Tom1": "tom1", "Tom2": "tom2", "Tom3": "tom3",
    "Hihat": "hihat", "Ride": "ride",
}


# ---------------------------------------------------------------------------
# FLAC: leitura do STREAMINFO (sem decodificar) e medição por decodificação
# ---------------------------------------------------------------------------

def flac_streaminfo(path):
    """SR, canais, bit depth e total de frames do cabeçalho FLAC."""
    with open(path, "rb") as f:
        head = f.read(42)
    if head[:4] != b"fLaC":
        raise ValueError(f"não é FLAC: {path}")
    # primeiro bloco de metadados deve ser STREAMINFO (tipo 0, 34 bytes)
    if head[4] & 0x7F != 0:
        raise ValueError(f"primeiro bloco não é STREAMINFO: {path}")
    si = head[8:42]
    sr = (si[10] << 12) | (si[11] << 4) | (si[12] >> 4)
    channels = ((si[12] >> 1) & 0x7) + 1
    bps = (((si[12] & 0x1) << 4) | (si[13] >> 4)) + 1
    frames = int.from_bytes(si[14:18], "big") & ((1 << 36) - 1)
    return {"sample_rate": sr, "channels": channels, "bit_depth": bps,
            "frames": frames}


def measure_flac(path):
    """Decodifica via ffmpeg e mede pico/RMS/DC/silêncios. Sem numpy aqui:
    roda em processo filho e devolve só números."""
    info = flac_streaminfo(path)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path),
         "-f", "f32le", "-ac", "1", "-"],  # mono p/ medição (stems mono; estéreo: soma)
        capture_output=True, check=True).stdout
    n = len(raw) // 4
    if n == 0:
        return {**info, "peak_dbfs": None, "rms_dbfs": None, "dc": 0.0,
                "lead_silence_ms": None, "tail_silence_ms": None, "empty": True}
    import numpy as np
    vals = np.frombuffer(raw[: n * 4], dtype="<f4").astype(np.float64)
    peak = float(np.max(np.abs(vals)))
    sumsq = float(np.dot(vals, vals))
    s = float(np.sum(vals))
    thresh = 10 ** (-60 / 20)  # -60 dBFS
    above = np.flatnonzero(np.abs(vals) > thresh)
    first = int(above[0]) if len(above) else None
    last = int(above[-1]) if len(above) else 0
    sr = info["sample_rate"]
    return {
        **info,
        "peak_dbfs": round(20 * math.log10(peak), 2) if peak > 0 else None,
        "rms_dbfs": round(10 * math.log10(sumsq / n), 2) if sumsq > 0 else None,
        "dc": round(s / n, 6),
        "lead_silence_ms": round(1000 * (first or 0) / sr, 2),
        "tail_silence_ms": round(1000 * (n - 1 - last) / sr, 2),
        "empty": peak == 0.0,
    }


def pcm_md5(path):
    """Hash do PCM decodificado (s32le, canais nativos) — prova de lossless."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s32le", "-"],
        capture_output=True, check=True).stdout
    return hashlib.md5(raw).hexdigest()


# ---------------------------------------------------------------------------
# Leitor SFZ (formato sfzinstruments: macro.txt + region/<pasta>.txt)
# ---------------------------------------------------------------------------

def parse_macros(path):
    macros = {}
    for line in Path(path).read_text(errors="replace").splitlines():
        for m in re.finditer(r"#define\s+(\$\w+)\s+(\S+)", line):
            macros[m.group(1)] = m.group(2)
    return macros


def parse_region_file(path, macros):
    """Devolve hits: [{hit, vel_min, vel_max, seq_length, seq_position}]."""
    hits = []
    text = Path(path).read_text(errors="replace")
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("<region>"):
            continue
        # valores podem vir colados no próximo opcode (seq_length=1seq_position=1,
        # hivel=$v41hamp_velcurve_1=...): separa opcodes conhecidos antes de parsear
        line = re.sub(
            r"(?<!\s)(lovel|hivel|seq_length|seq_position|amp_velcurve_\d+|"
            r"sample|key|lokey|hikey|pitch_keycenter|volume|pan|group|off_by|"
            r"trigger|lochan|hichan|amp_veltrack|cutoff|resonance)=",
            r" \1=", line)
        kv = dict(re.findall(r"(\w+)=(\S+)", line))
        def resolve(v):
            return macros.get(v, v)
        sample = kv.get("sample", "")
        m = re.search(r"/(\d+)-", sample)
        if not m:
            raise ValueError(f"region sem número de hit em {path}: {line}")
        hits.append({
            "hit": int(m.group(1)),
            "vel_min": int(resolve(kv["lovel"])),
            "vel_max": int(resolve(kv["hivel"])),
            "seq_length": int(kv.get("seq_length", "1")),
            "seq_position": int(kv.get("seq_position", "1")),
        })
    return hits


# ---------------------------------------------------------------------------
# Conversão
# ---------------------------------------------------------------------------

def merge_stereo(left, right, dest):
    """Junta dois FLAC mono num FLAC estéreo lossless (nível 8)."""
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(left), "-i", str(right),
         "-filter_complex", "[0:a][1:a]join=inputs=2:channel_layout=stereo[a]",
         "-map", "[a]", "-c:a", "flac", "-compression_level", "8", str(dest)],
        check=True)


def _merge_job(job):
    merge_stereo(*job)
    return str(job[2])


def _check_job(job):
    left, right, dest = job
    def raw(p):
        return subprocess.run(["ffmpeg", "-v", "error", "-i", str(p),
                               "-f", "s32le", "-ac", "1", "-"],
                              capture_output=True, check=True).stdout
    import array
    la = array.array("i"); la.frombytes(raw(left))
    ra = array.array("i"); ra.frombytes(raw(right))
    inter = array.array("i", bytes(8 * len(la)))
    inter[0::2] = la; inter[1::2] = ra
    return hashlib.md5(inter.tobytes()).hexdigest() == pcm_md5(dest)


def convert(kit_key, source_root, out_dir, include_bleed=True, jobs=4):
    t0 = time.time()
    cfg = MAPPINGS[kit_key]
    source_root = Path(source_root).expanduser()
    out_dir = Path(out_dir).expanduser()
    samples_dir = source_root / cfg["samples_dir"]
    region_dir = source_root / cfg["region_dir"]

    # --- licença: sem confirmação, não gera pack ---
    license_src = source_root / "LICENSE"
    if not license_src.exists():
        sys.exit(f"ERRO: LICENSE não encontrado em {source_root} — pack não gerado.")
    license_text = license_src.read_text(errors="replace")
    if cfg["license_must_contain"] not in license_text:
        sys.exit(f"ERRO: LICENSE da fonte não confirma {cfg['license_spdx']} — pack não gerado.")
    commit = None
    git = subprocess.run(["git", "-C", str(source_root), "rev-parse", "HEAD"],
                         capture_output=True, text=True)
    if git.returncode == 0:
        commit = git.stdout.strip()

    macros = parse_macros(source_root / cfg["macro_file"])

    # --- estrutura intermediária: peça -> articulação -> camada -> takes ---
    pieces = {}
    errors = []
    for folder, (piece_id, art_id, openness) in sorted(cfg["articulations"].items()):
        region_file = region_dir / f"{folder}.txt"
        if not region_file.exists():
            errors.append(f"region file faltando: {region_file}")
            continue
        hits = parse_region_file(region_file, macros)
        layers = {}
        for h in hits:
            layers.setdefault((h["vel_min"], h["vel_max"]), []).append(h)
        art = {"id": art_id, "source_folder": folder, "layers": []}
        if openness is not None:
            art["openness"] = openness
        for (vmin, vmax) in sorted(layers):
            takes = []
            for h in sorted(layers[(vmin, vmax)], key=lambda x: x["seq_position"]):
                takes.append({"source_hit": h["hit"], "stems": []})
            art["layers"].append({"vel_min": vmin, "vel_max": vmax, "takes": takes})
        # validação: camadas cobrem 1..127 sem buraco nem sobreposição
        expect = 1
        for layer in art["layers"]:
            if layer["vel_min"] != expect:
                errors.append(f"{folder}: buraco/sobreposição de velocity em {layer['vel_min']} (esperado {expect})")
            expect = layer["vel_max"] + 1
        if expect != 128:
            errors.append(f"{folder}: camadas terminam em {expect - 1}, não 127")
        pieces.setdefault(piece_id, []).append(art)

    # pastas na fonte que a tabela não mapeia = erro (nada some em silêncio)
    on_disk = {p.name for p in samples_dir.iterdir() if p.is_dir()}
    unmapped = on_disk - set(cfg["articulations"])
    if unmapped:
        errors.append(f"pastas da fonte sem mapeamento na tabela: {sorted(unmapped)}")
    if errors:
        sys.exit("ERROS DE CONVERSÃO:\n- " + "\n- ".join(errors))

    # --- plano de stems por take ---
    # role: close (mic próprio) | overhead | room | bleed (mic close de outra peça)
    plan = []  # (dest_rel, [fontes], role, stem_name, take_ref)
    for piece_id, arts in pieces.items():
        close_mics = cfg["pieces"][piece_id][5]
        for art in arts:
            for layer in art["layers"]:
                for ti, take in enumerate(layer["takes"], 1):
                    hit = take["source_hit"]
                    base = f"{piece_id}-{art['id']}-v{layer['vel_min']:03d}-{layer['vel_max']:03d}-t{ti:02d}"
                    for mic in cfg["mics"]:
                        src = samples_dir / art["source_folder"] / f"{hit}-{art['source_folder']}-{mic}.flac"
                        if not src.exists():
                            sys.exit(f"ERRO: stem faltando na fonte: {src}")
                    for mic in cfg["mics"]:
                        if mic in ("OHL", "OHR", "AmbL", "AmbR"):
                            continue
                        role = "close" if mic in close_mics else "bleed"
                        if role == "bleed" and not include_bleed:
                            continue
                        name = MIC_STEM_NAME[mic]
                        src = samples_dir / art["source_folder"] / f"{hit}-{art['source_folder']}-{mic}.flac"
                        plan.append((f"audio/{base}-{role}-{name}.flac", [src], role, name, take))
                    for role, (ml, mr) in cfg["stereo_stems"].items():
                        sl = samples_dir / art["source_folder"] / f"{hit}-{art['source_folder']}-{ml}.flac"
                        sr_ = samples_dir / art["source_folder"] / f"{hit}-{art['source_folder']}-{mr}.flac"
                        plan.append((f"audio/{base}-{role}.flac", [sl, sr_], role, role, take))

    # --- medição de todos os arquivos-fonte únicos (paralelo) ---
    unique_srcs = sorted({str(s) for _, srcs, *_ in plan for s in srcs})
    # cache de medições (path+tamanho+mtime): reruns não remedem a fonte inteira
    cache_file = Path(__file__).with_name(f".medicoes-{kit_key}.json")
    cache = {}
    if cache_file.exists():
        cache = json.loads(cache_file.read_text())
    def cache_key(p):
        st = Path(p).stat()
        return f"{p}|{st.st_size}|{int(st.st_mtime)}"
    todo = [p for p in unique_srcs if cache_key(p) not in cache]
    print(f"medindo {len(todo)} de {len(unique_srcs)} arquivos-fonte "
          f"({len(unique_srcs) - len(todo)} do cache) com {jobs} processos...")
    if todo:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            for p, m in zip(todo, ex.map(measure_flac, todo, chunksize=16)):
                cache[cache_key(p)] = m
        cache_file.write_text(json.dumps(cache))
    measured = {p: cache[cache_key(p)] for p in unique_srcs}

    # validação de alinhamento: todos os stems do take, mesmo nº de frames/SR
    sr_set = {m["sample_rate"] for m in measured.values()}
    bps_set = {m["bit_depth"] for m in measured.values()}
    if len(sr_set) != 1:
        sys.exit(f"ERRO: sample rates misturados na fonte: {sr_set}")
    sample_rate = sr_set.pop()
    for piece_id, arts in pieces.items():
        for art in arts:
            for layer in art["layers"]:
                for take in layer["takes"]:
                    frames = set()
                    for mic in cfg["mics"]:
                        src = samples_dir / art["source_folder"] / \
                            f"{take['source_hit']}-{art['source_folder']}-{mic}.flac"
                        frames.add(measured[str(src)]["frames"])
                    if len(frames) != 1:
                        sys.exit(f"ERRO: stems desalinhados em {art['source_folder']} "
                                 f"hit {take['source_hit']}: frames={frames}")

    # --- escrita dos FLACs ---
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "audio").mkdir(parents=True)
    print(f"escrevendo {len(plan)} stems em {out_dir} ...")
    merge_jobs = []
    for dest_rel, srcs, role, name, take in plan:
        dest = out_dir / dest_rel
        if len(srcs) == 1:
            shutil.copyfile(srcs[0], dest)  # bit a bit, sem geração de perda
        else:
            merge_jobs.append((srcs[0], srcs[1], dest))
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        list(ex.map(_merge_job, merge_jobs, chunksize=8))

    # verificação lossless dos estéreos: PCM do merge == interleave dos mono
    print(f"verificando lossless de {len(merge_jobs)} stems estéreo...")
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        checks = list(ex.map(_check_job, merge_jobs, chunksize=8))
    if not all(checks):
        sys.exit(f"ERRO: {checks.count(False)} stems estéreo NÃO são lossless")

    # --- monta kit.json com medições ---
    counts = {"pieces": 0, "articulations": 0, "layers": 0, "takes": 0, "stems": 0}
    size_by_role = {}
    frames_by_role = {}
    stem_index = {}
    for dest_rel, srcs, role, name, take in plan:
        dest = out_dir / dest_rel
        m = measured[str(srcs[0])]
        entry = {
            "role": role, "name": name, "file": dest_rel,
            "channels": 2 if len(srcs) == 2 else 1,
            "frames": m["frames"], "gain_db": 0.0,
            "peak_dbfs": m["peak_dbfs"], "rms_dbfs": m["rms_dbfs"],
            "dc": m["dc"], "lead_silence_ms": m["lead_silence_ms"],
            "tail_silence_ms": m["tail_silence_ms"],
            "source_files": [str(s.relative_to(source_root)) for s in srcs],
            "bytes": dest.stat().st_size,
        }
        take["stems"].append(entry)
        size_by_role[role] = size_by_role.get(role, 0) + entry["bytes"]
        frames_by_role[role] = frames_by_role.get(role, 0) + entry["frames"] * entry["channels"]
        counts["stems"] += 1

    pieces_json = []
    slots_json = []
    for piece_id in cfg["pieces"]:
        family, label, slot, strip, choke, close_mics = cfg["pieces"][piece_id]
        arts = pieces.get(piece_id, [])
        # calibração: RMS do ataque não medido aqui; gain_db da peça = 0 e o
        # preset de fábrica equilibra (MOTOR-NOVO §4). Pico/RMS por stem vão
        # no manifesto para essa calibração ser feita com número, não ouvido cego.
        pieces_json.append({
            "id": piece_id, "family": family, "label": label,
            "diameter_in": None, "depth_in": None,  # não informado na fonte
            "finish_id": cfg["finish_id"], "gain_db": 0.0,
            "close_mics_source": close_mics,
            "articulations": [
                {k: v for k, v in art.items()} for art in arts
            ],
        })
        slots_json.append({"id": slot, "family": family, "strip": strip,
                           "choke_group": choke, "piece_id": piece_id})
        counts["pieces"] += 1
        counts["articulations"] += len(arts)
        for art in arts:
            counts["layers"] += len(art["layers"])
            counts["takes"] += sum(len(l["takes"]) for l in art["layers"])

    empty_slots = [s for s in ["kick", "snare", "tom1", "tom2", "tom3", "floor",
                               "hihat", "crash1", "crash2", "ride", "splash",
                               "china", "cowbell", "tambourine"]
                   if s not in {x["id"] for x in slots_json}]

    kit = {
        "schema_version": 1,
        "id": cfg["kit_id"],
        "name": cfg["kit_name"],
        "source": {
            "name": cfg["source_name"], "url": cfg["source_url"],
            "commit": commit, "license_spdx": cfg["license_spdx"],
            "attribution": cfg["attribution"],
            "modifications": (
                "Reorganized into OpenDrums pack format; overhead and ambience "
                "mono pairs joined into stereo FLAC (lossless, verified); mono "
                "stems copied bit-exact. No normalization, EQ, compression, "
                "trimming or resampling applied."
            ),
        },
        "sample_rate": sample_rate,
        "bit_depth": sorted(bps_set),
        "includes_bleed_stems": include_bleed,
        "slots": slots_json,
        "empty_slots": empty_slots,
        "pieces": pieces_json,
        "counts": counts,
    }
    (out_dir / "kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False))

    # --- LICENSE / NOTICE / manifest ---
    (out_dir / "LICENSE.txt").write_text(license_text)
    (out_dir / "NOTICE.txt").write_text(
        f"{cfg['kit_name']} — OpenDrums pack\n"
        f"{'=' * 60}\n\n{cfg['attribution']}\n\n"
        f"Source: {cfg['source_url']}"
        + (f" (commit {commit})" if commit else "") + "\n"
        f"License: {cfg['license_spdx']} — full text in LICENSE.txt.\n\n"
        "Modifications made for OpenDrums: samples reorganized into the "
        "OpenDrums pack format (kit.json + one FLAC per microphone stem); "
        "overhead and ambience left/right mono files joined into stereo "
        "FLAC files (lossless); mono stems copied bit-exact. No "
        "normalization, equalization, compression, trimming or resampling "
        "was applied. Microphone stems are grouped as close / overhead / "
        "room / bleed (close microphones of other pieces) in kit.json.\n"
    )
    manifest_lines = []
    for p in sorted(out_dir.rglob("*")):
        if p.is_file() and p.name != "manifest.sha256":
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            manifest_lines.append(f"{h}  {p.relative_to(out_dir)}")
    (out_dir / "manifest.sha256").write_text("\n".join(manifest_lines) + "\n")

    # --- medições finais ---
    pack_bytes = sum(p.stat().st_size for p in out_dir.rglob("*") if p.is_file())
    source_bytes = sum(p.stat().st_size for p in source_root.rglob("*")
                       if p.is_file() and ".git" not in p.parts)
    source_flac_bytes = sum(Path(s).stat().st_size for s in unique_srcs)
    # RAM: float32 por amostra-canal de todos os stems
    ram_total = sum(frames_by_role.values()) * 4
    ram_no_bleed = sum(v for k, v in frames_by_role.items() if k != "bleed") * 4
    report = {
        "kit": cfg["kit_id"], "source_commit": commit,
        "source_tree_bytes_sem_git": source_bytes,
        "source_flac_usados_bytes": source_flac_bytes,
        "pack_bytes": pack_bytes,
        "pack_bytes_por_role": size_by_role,
        "pack_bytes_sem_bleed": pack_bytes - size_by_role.get("bleed", 0),
        "ram_float32_bytes": ram_total,
        "ram_float32_sem_bleed_bytes": ram_no_bleed,
        "ram_int16_bytes": ram_total // 2,
        "sample_rate": sample_rate, "bit_depth": sorted(bps_set),
        "counts": counts, "empty_slots": empty_slots,
        "stereo_lossless_verificados": len(merge_jobs),
        "tempo_conversao_s": round(time.time() - t0, 1),
        "includes_bleed": include_bleed,
    }
    (out_dir / "relatorio-conversao.json").write_text(
        json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kit", choices=sorted(MAPPINGS))
    ap.add_argument("--fonte", required=True, help="raiz do repo da fonte oficial")
    ap.add_argument("--saida", required=True, help="diretório do pack")
    ap.add_argument("--sem-bleed", action="store_true",
                    help="exclui stems bleed (mics close de outras peças)")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    convert(args.kit, args.fonte, args.saida,
            include_bleed=not args.sem_bleed, jobs=args.jobs)
