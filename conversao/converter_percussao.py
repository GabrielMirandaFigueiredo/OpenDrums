#!/usr/bin/env python3
"""
OpenDrums — conversão da percussão real VCSL + FreePats para pack do motor.

Autorização: Gabriel autorizou baixar/processar em 28/12/2026 16:53 -03 e,
informado de que o material baixado não passou na verificação de risco de
execução e processar pode executar código, respondeu às 16:55 -03:
"Sim, autorizo processar mesmo assim".

Fontes (licença CC0 1.0 reconfirmada nos LICENSE baixados):
- VCSL (Versilian Studios LLC), github.com/sgossner/VCSL,
  commit 7f9e4b50cf48d03092cbcb8091c77bc67cd81409, download seletivo
  (sparse-checkout) só dos instrumentos da lista.
- FreePats World Percussion, github.com/freepats/world-percussion,
  commit e54eb2912a0d6d4444ab205d52f778e27da0fc96.
  picture.jpg é CC-BY 4.0 e NÃO entra no pack. Claves/conga do FreePats
  são gravações VCSL: não duplicadas (entram pela VCSL).

Regras (mapa percussao-mapa-conversao.json):
- Par estéreo único da fonte = stem "close" estéreo; mono = close mono.
  Sem overhead/room inventados; sala vem do reverb do plugin.
- Sem normalização/EQ/trim. Única conversão: FLAC (lossless) e resample
  48 kHz -> 44,1 kHz só onde a fonte é 48 kHz (claps VCSL e FreePats),
  para o pack ter um sample rate único; registrado por stem.
- Velocity: camadas reais da fonte (v1..v4 / pp..ff) dividem 1..127 em
  faixas iguais; round-robins reais viram takes. Articulação sem rótulo
  na fonte mantém nome da fonte (ex.: conga hit-n/hit-fm) — nada de
  inventar "slap" onde a fonte não diz.
- Síntese aprovada (timbales, surdo, pandeiro, tamborim, cuíca, caixa de
  samba) e djembe (decisão pendente) NÃO entram neste pack.
"""
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from converter import flac_streaminfo  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
VCSL = BASE / "fontes" / "vcsl"
FP = BASE / "fontes" / "freepats-world-percussion"
OUT = BASE / "packs" / "percussao"
SR = 44100

SI = "Idiophones/Struck Idiophones"
SM = "Membranophones/Struck Membranophones"
OM = "Membranophones/Other Membranophones"

# peça -> (label, [(articulação, raiz, padrão glob)])
# raiz: "V" = VCSL, "F" = FreePats/samples
PIECES = [
    ("cajon", "Cajón", [
        ("hit1", "V", f"{SI}/Cajon/Cajon_hit1_*.wav"),
        ("hit2", "V", f"{SI}/Cajon/Cajon_hit2_*.wav"),
        ("hit3", "V", f"{SI}/Cajon/Cajon_hit3_*.wav"),
    ]),
    ("quinto", "Quinto 11\"", [
        ("hit-n", "V", f"{SM}/Conga/Quinto_HitN_*.wav"),
        ("hit-fm1", "V", f"{SM}/Conga/Quinto_HitFM1_*.wav"),
    ]),
    ("conga", "Conga 11,75\"", [
        ("hit-n", "V", f"{SM}/Conga/Conga_HitN_*.wav"),
        ("hit-fm", "V", f"{SM}/Conga/Conga_HitFM_*.wav"),
    ]),
    ("tumba", "Tumba 12,5\"", [
        ("hit-n", "V", f"{SM}/Conga/Tumba_HitN_*.wav"),
        ("hit-fm", "V", f"{SM}/Conga/Tumba_HitFM_*.wav"),
    ]),
    ("bongo-macho", "Bongô macho 7\"", [
        ("hit", "V", f"{SM}/Bongos/BongoH_Hit1_*.wav"),
        ("muted", "V", f"{SM}/Bongos/BongoH_HitMuted1_*.wav"),
        ("roll", "V", f"{SM}/Bongos/BongoH_Roll_*.wav"),
    ]),
    ("bongo-hembra", "Bongô hembra 8,5\"", [
        ("hit", "V", f"{SM}/Bongos/BongoL_Hit1_*.wav"),
        ("muted", "V", f"{SM}/Bongos/BongoL_HitMuted2_*.wav"),
        ("roll", "V", f"{SM}/Bongos/BongoL_Roll_*.wav"),
    ]),
    ("cowbell", "Cowbell 1", [
        ("normal", "V", f"{SI}/Cowbells/Cowbell1_Normal_*.wav"),
        ("muted", "V", f"{SI}/Cowbells/Cowbell1_Muted_*.wav"),
        ("hit", "V", f"{SI}/Cowbells/Cowbell1_Hit_*.wav"),
    ]),
    ("cowbell-2", "Cowbell 2", [
        ("normal", "V", f"{SI}/Cowbells/Cowbell2_Normal_*.wav"),
        ("muted", "V", f"{SI}/Cowbells/Cowbell2_Muted_*.wav"),
        ("double", "V", f"{SI}/Cowbells/Cowbell2_Double_*.wav"),
    ]),
    ("agogo", "Agogô", [
        ("sino-agudo", "V", f"{SI}/Agogo Bells/Agogo_High_*.wav"),
        ("sino-grave", "V", f"{SI}/Agogo Bells/Agogo_Low_*.wav"),
    ]),
    ("maracas", "Maracas (par)", [
        ("fw", "F", "Maracas/01_*.flac"),
        ("bw", "F", "Maracas/02_*.flac"),
        ("bw-wav", "F", "Maracas/02_*.wav"),
    ]),
    ("claves", "Claves", [
        ("hit", "V", f"{SI}/Claves/Claves1_Hit_*.wav"),
    ]),
    ("claves-2", "Claves 2", [
        ("hit", "V", f"{SI}/Claves/Claves2_Hit_*.wav"),
    ]),
    ("woodblock-grave", "Woodblock grave (~1365 Hz medido)", [
        ("hit", "V", f"{SI}/Woodblock/wood_click_*.wav"),
        ("hit3", "V", f"{SI}/Woodblock/wood_click3_*.wav"),
    ]),
    ("woodblock-agudo", "Woodblock agudo (~2846 Hz medido)", [
        ("hit", "V", f"{SI}/Woodblock/wood_click2_*.wav"),
    ]),
    ("cabasa", "Cabasa", [
        ("hit", "V", f"{SI}/Cabasa/Cabasa1_Hit_*.wav"),
        ("rub", "V", f"{SI}/Cabasa/Cabasa1_Rub_*.wav"),
    ]),
    ("guiro-curto", "Güiro curto (fast)", [
        ("raspado", "V", f"{SI}/Guiro/Guiro_Fast_*.wav"),
    ]),
    ("guiro-medio", "Güiro médio (med)", [
        ("raspado", "V", f"{SI}/Guiro/Guiro_Med_*.wav"),
    ]),
    ("guiro-longo", "Güiro longo (slow)", [
        ("raspado", "V", f"{SI}/Guiro/Guiro_Slow_*.wav"),
    ]),
    ("guiro-hit", "Güiro golpe", [
        ("hit", "V", f"{SI}/Guiro/Guiro_Hit_*.wav"),
    ]),
    ("shaker", "Shaker grande", [
        ("hit", "V", f"{SI}/Shaker, Large/LShaker_Hit_*.wav"),
        ("shake-down", "V", f"{SI}/Shaker, Large/LShaker_Shake1D_*.wav"),
        ("shake-up", "V", f"{SI}/Shaker, Large/LShaker_Shake1U_*.wav"),
    ]),
    ("shaker-pequeno", "Shaker pequeno", [
        ("double-down", "V", f"{SI}/Shaker, Small/Mid_ShakerDouble_Down_*.wav"),
        ("double-up", "V", f"{SI}/Shaker, Small/Mid_ShakerDouble_Up_*.wav"),
        ("roll-fast", "V", f"{SI}/Shaker, Small/Mid_Shaker_Roll_Fast_*.wav"),
        ("slap", "V", f"{SI}/Shaker, Small/Mid_Shaker_Slap_*.wav"),
    ]),
    ("tambourine-meia-lua", "Tambourine 1", [
        ("hit", "V", f"{SI}/Tambourine 1/Tamb1_Hit_*.wav"),
        ("shake", "V", f"{SI}/Tambourine 1/Tamb1_Shake_*.wav"),
        ("roll", "V", f"{SI}/Tambourine 1/Tamb1_Roll_*.wav"),
    ]),
    ("tambourine-2", "Tambourine 2", [
        ("hit", "V", f"{SI}/Tambourine 2/Tamb2_Hit_*.wav"),
        ("shake", "V", f"{SI}/Tambourine 2/Tamb2_Shake_*.wav"),
        ("roll", "V", f"{SI}/Tambourine 2/Tamb2_Roll_*.wav"),
    ]),
    ("triangulo", "Triângulo 1", [
        ("hit", "V", f"{SI}/Triangles/Triangle1_Hit_*.wav"),
        ("hit-m", "V", f"{SI}/Triangles/Triangle1_HitM_*.wav"),
        ("hit-fm", "V", f"{SI}/Triangles/Triangle1_[Hh]itFM_*.wav"),
        ("roll", "V", f"{SI}/Triangles/Triangle1_Roll_*.wav"),
    ]),
    ("castanholas", "Castanholas", [
        ("hit", "F", "Castanets/*.flac"),
    ]),
    ("darbuka", "Darbuka (VCSL, hits sem rótulo)", [
        (f"hit-{i}", "V", f"{SM}/Darbuka/Darbuka_{i}_hit_*.wav") for i in range(1, 6)
    ]),
    ("darbuka-freepats", "Darbuka (FreePats)", [
        ("doum", "F", "Darbuka/doom_*.flac"),
        ("tek", "F", "Darbuka/tak_*.flac"),
        ("ka", "F", "Darbuka/pa_*.flac"),
    ]),
    ("frame-drum", "Frame drum grande", [
        ("hit", "V", f"{SM}/Frame Drum/HDrumL_Hit_*.wav"),
        ("muted", "V", f"{SM}/Frame Drum/HDrumL_HitMuted_*.wav"),
        ("hand", "V", f"{SM}/Frame Drum/HDrumL_Hand_*.wav"),
    ]),
    ("frame-drum-pequeno", "Frame drum pequeno", [
        ("hit", "V", f"{SM}/Frame Drum/HDrumS_Hit_*.wav"),
        ("muted", "V", f"{SM}/Frame Drum/HDrumS_HitMuted_*.wav"),
        ("hand", "V", f"{SM}/Frame Drum/HDrumS_Hand_*.wav"),
    ]),
    ("ocean-drum", "Ocean drum", [
        ("onda", "V", f"{OM}/Ocean Drum/OceanDrum_Sus_*.wav"),
    ]),
    ("brake-drum", "Brake drum 1", [
        ("hammer", "V", f"{SI}/Brake Drum/BrakeDrum1_Hammer_*.wav"),
        ("susp", "V", f"{SI}/Brake Drum/BrakeDrum1_Susp_*.wav"),
        ("yarn-mallet", "V", f"{SI}/Brake Drum/BrakeDrum1_YarnM_*.wav"),
        ("bowed", "V", f"{SI}/Brake Drum/BrakeDrum1_Bowed_*.wav"),
    ]),
    ("mark-tree", "Mark tree (windchimes legacy)", [
        ("asc", "V", f"{SI}/Mark Trees/Legacy/windchimes_asc*.wav"),
        ("desc", "V", f"{SI}/Mark Trees/Legacy/windchimes_desc*.wav"),
        ("fast-asc", "V", f"{SI}/Mark Trees/Legacy/windchimes_fastAsc*.wav"),
        ("slow-asc", "V", f"{SI}/Mark Trees/Legacy/windchimes_slowAsc*.wav"),
        ("slow-desc", "V", f"{SI}/Mark Trees/Legacy/windchimes_slowDesc*.wav"),
        ("random", "V", f"{SI}/Mark Trees/Legacy/windchimes_random*.wav"),
    ]),
    ("bell-tree", "Bell tree", [
        ("stroke", "V", f"{SI}/Bell Tree/Stroke/*.wav"),
        ("individual", "V", f"{SI}/Bell Tree/Individual/*.wav"),
    ]),
    ("finger-cymbals", "Finger cymbals", [
        ("hit", "V", f"{SI}/Finger Cymbals/*.wav"),
    ]),
    ("vibraslap", "Vibraslap (legacy)", [
        ("hit", "V", f"{SI}/Vibraslap/Legacy/*.wav"),
    ]),
    ("flexatone", "Flexatone", [
        ("hit", "V", f"{SI}/Flexatone/flexatone[12].wav"),
        ("long", "V", f"{SI}/Flexatone/flexatone_long*.wav"),
        ("extralong", "V", f"{SI}/Flexatone/flexatone_extralong.wav"),
        ("fast", "V", f"{SI}/Flexatone/flexatone_fast.wav"),
        ("slap", "V", f"{SI}/Flexatone/flexatone_slap*.wav"),
    ]),
    ("ratchet", "Ratchet 1", [
        ("crank", "V", f"{SI}/Ratchet/Ratchet1_Crank_*.wav"),
        ("fast", "V", f"{SI}/Ratchet/Ratchet1_Fast_*.wav"),
        ("slow", "V", f"{SI}/Ratchet/Ratchet1_Slow_*.wav"),
    ]),
    ("slapstick", "Slapstick", [
        ("quiet", "V", f"{SI}/Slapstick/slapstick_quiet_*.wav"),
        ("hit", "V", f"{SI}/Slapstick/slapstick_rr*.wav"),
    ]),
    ("sleigh-bells", "Sleigh bells", [
        ("hit", "V", f"{SI}/Sleigh Bells/Sleighbells_Hit_*.wav"),
        ("shake", "V", f"{SI}/Sleigh Bells/sleighbell*_shake*.wav"),
        ("hit-legacy", "V", f"{SI}/Sleigh Bells/sleighbell2_hit_*.wav"),
    ]),
    ("palmas", "Palmas (claps VCSL)", [
        ("grupo", "V", f"{SI}/Claps/Clap_*.wav"),
        ("solo", "V", f"{SI}/Claps/SoloClap_*.wav"),
    ]),
    ("cajon-flamenco", "Cajón flamenco (FreePats)", [
        ("pos1", "F", "CajonFlamenco/1*.flac"),
        ("pos2", "F", "CajonFlamenco/2*.flac"),
    ]),
    ("egg-shaker", "Egg shaker (FreePats)", [
        ("slow", "F", "EggShaker/slow_*.wav"),
        ("fast", "F", "EggShaker/fast_*.*"),
        ("soft", "F", "EggShaker/soft_*.wav"),
    ]),
    ("hand-clap", "Hand clap (FreePats)", [
        ("hit", "F", "HandClap/*.flac"),
    ]),
    ("tambourine-freepats", "Tambourine (FreePats)", [
        ("hit", "F", "Tambourine/[0-9]*.flac"),
        ("fast", "F", "Tambourine/fast_*.wav"),
    ]),
]

# 14 strips da cena principal (MOTOR-NOVO.md: percussão reusa as 14 strips)
SLOTS = ["cajon", "quinto", "conga", "tumba", "bongo-macho", "bongo-hembra",
         "cowbell", "agogo", "maracas", "claves", "woodblock-agudo",
         "woodblock-grave", "cabasa", "shaker"]

VEL_ORDER = {"pp": 0, "p": 1, "mp": 2, "mf": 3, "f": 4, "ff": 5, "fff": 6,
             "quiet": 0}


def layer_key(name):
    m = re.search(r"_vl(\d+)", name) or re.search(r"_v(\d+)(?:_|\.)", name)
    if m:
        return int(m.group(1))
    m = re.search(r"_(pp|mp|mf|fff|ff|p|f)(?:_|\.)", name)
    if m:
        return VEL_ORDER[m.group(1)]
    return None


def probe(path):
    if path.suffix.lower() == ".flac":
        i = flac_streaminfo(path)
        return i["sample_rate"], i["channels"], i["bit_depth"], i["frames"]
    import wave
    with wave.open(str(path)) as w:
        return (w.getframerate(), w.getnchannels(), w.getsampwidth() * 8,
                w.getnframes())


def decode_f32(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ar", str(SR),
         "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def convert_one(job):
    src, dest, bits = job
    fmt = "s16" if bits <= 16 else "s32"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ar", str(SR),
           "-sample_fmt", fmt]
    if bits == 24:
        cmd += ["-bits_per_raw_sample", "24"]
    cmd += ["-c:a", "flac", str(dest)]
    subprocess.run(cmd, check=True)
    x = decode_f32(dest)
    info = flac_streaminfo(dest)
    ch = info["channels"]
    frames = info["frames"]
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    rms = float(np.sqrt(np.mean(x.astype(np.float64) ** 2))) if x.size else 0.0
    mono = x.reshape(-1, ch).max(axis=1) if ch > 1 else x
    above = np.where(np.abs(mono) > 0.001)[0]
    lead = float(above[0]) / SR * 1000 if above.size else frames / SR * 1000
    tail = float(frames - 1 - above[-1]) / SR * 1000 if above.size else 0.0
    return {
        "channels": ch, "frames": frames,
        "peak_dbfs": round(20 * math.log10(peak), 2) if peak > 0 else -999.0,
        "rms_dbfs": round(20 * math.log10(rms), 2) if rms > 0 else -999.0,
        "dc": float(np.mean(x)) if x.size else 0.0,
        "lead_silence_ms": round(lead, 2), "tail_silence_ms": round(tail, 2),
        "bytes": dest.stat().st_size,
    }


def main():
    t0 = time.time()
    # licença reconfirmada antes de gerar qualquer coisa
    for lic in [VCSL / "LICENSE", FP / "LICENSE.txt"]:
        txt = lic.read_text(errors="ignore")
        assert "CC0 1.0 Universal" in txt, f"licença CC0 não confirmada em {lic}"
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "audio").mkdir(parents=True)

    jobs, pending = [], []  # pending: (stem_dict, src, dest)
    pieces, counts = [], {"pieces": 0, "articulations": 0, "layers": 0,
                          "takes": 0, "stems": 0}
    gaps = []
    for pid, label, arts in PIECES:
        piece = {"id": pid, "family": "percussion", "label": label,
                 "diameter_in": None, "depth_in": None, "finish_id": None,
                 "gain_db": 0.0, "close_mics_source": ["close"],
                 "articulations": []}
        for art_id, root_key, pattern in arts:
            root = VCSL if root_key == "V" else FP / "samples"
            files = sorted(root.glob(pattern))
            files = [f for f in files if f.is_file()]
            if not files:
                gaps.append(f"{pid}/{art_id}: nenhum arquivo em {pattern}")
                continue
            groups = {}
            for f in files:
                groups.setdefault(layer_key(f.name), []).append(f)
            keys = sorted(groups, key=lambda k: -1 if k is None else k)
            n = len(keys)
            layers = []
            for li, k in enumerate(keys):
                vmin = 1 + round(li * 127 / n)
                vmax = round((li + 1) * 127 / n)
                takes = []
                for ti, src in enumerate(sorted(groups[k]), 1):
                    sr0, ch0, bits0, _ = probe(src)
                    fname = (f"audio/{pid}-{art_id}-v{vmin:03d}-{vmax:03d}"
                             f"-t{ti:02d}-close.flac")
                    dest = OUT / fname
                    stem = {"role": "close", "name": "close", "file": fname,
                            "gain_db": 0.0,
                            "source_files": [str(src.relative_to(BASE))],
                            "source_sample_rate": sr0,
                            "resampled_to_44100": sr0 != SR}
                    jobs.append((src, dest, bits0))
                    pending.append(stem)
                    takes.append({"source_hit": ti, "stems": [stem]})
                    counts["takes"] += 1
                    counts["stems"] += 1
                layers.append({"vel_min": vmin, "vel_max": vmax, "takes": takes})
                counts["layers"] += 1
            piece["articulations"].append(
                {"id": art_id, "source_folder": pattern, "layers": layers})
            counts["articulations"] += 1
        if piece["articulations"]:
            pieces.append(piece)
            counts["pieces"] += 1
        else:
            gaps.append(f"{pid}: peça sem articulações")

    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(convert_one, jobs))
    ram_frames = 0
    for stem, res in zip(pending, results):
        stem.update(res)
        ram_frames += res["frames"] * res["channels"]

    slots = [{"id": pid, "family": "percussion", "strip": i, "choke_group": 0,
              "piece_id": pid} for i, pid in enumerate(SLOTS)]
    kit = {
        "schema_version": 1, "id": "percussao", "name": "Percussão",
        "source": {
            "name": "VCSL (Versilian Studios LLC) + FreePats World Percussion",
            "url": "https://github.com/sgossner/VCSL",
            "commit": "7f9e4b50cf48d03092cbcb8091c77bc67cd81409",
            "license_spdx": "CC0-1.0",
            "attribution": ("Percussion samples: VCSL by Versilian Studios LLC "
                            "(CC0) and FreePats World Percussion (CC0)."),
            "modifications": ("Reorganized into OpenDrums pack format; WAV/FLAC "
                              "converted to FLAC (lossless); 48 kHz sources "
                              "resampled to 44.1 kHz for a single pack sample "
                              "rate. No normalization, EQ, compression or "
                              "trimming applied. FreePats picture.jpg (CC-BY "
                              "4.0) not included; claves/conga FreePats are "
                              "VCSL recordings and were not duplicated."),
            "extra_sources": [{
                "name": "FreePats World Percussion",
                "url": "https://github.com/freepats/world-percussion",
                "commit": "e54eb2912a0d6d4444ab205d52f778e27da0fc96",
                "license_spdx": "CC0-1.0",
            }],
        },
        "sample_rate": SR, "bit_depth": [16, 24],
        "includes_bleed_stems": False, "mic_layout": "close-only",
        "slots": slots, "empty_slots": [], "pieces": pieces,
        "counts": counts,
        "gaps": gaps,
    }
    (OUT / "kit.json").write_text(json.dumps(kit, ensure_ascii=False, indent=1))
    (OUT / "LICENSE.txt").write_text(
        "VCSL — CC0 1.0 Universal (texto completo da fonte)\n"
        + "=" * 70 + "\n" + (VCSL / "LICENSE").read_text()
        + "\n\nFreePats World Percussion — CC0 1.0 Universal\n"
        + "=" * 70 + "\n" + (FP / "LICENSE.txt").read_text())
    (OUT / "NOTICE.txt").write_text(
        "OpenDrums — Percussão (pack de samples reais)\n\n"
        "Percussion samples: VCSL by Versilian Studios LLC (CC0) and "
        "FreePats World Percussion (CC0).\n\n"
        "VCSL: https://github.com/sgossner/VCSL "
        "(commit 7f9e4b50cf48d03092cbcb8091c77bc67cd81409), CC0 1.0.\n"
        "FreePats World Percussion: https://github.com/freepats/world-percussion "
        "(commit e54eb2912a0d6d4444ab205d52f778e27da0fc96), CC0 1.0.\n"
        "Claves/conga do FreePats são gravações da VCSL (não duplicadas). "
        "picture.jpg do FreePats é CC-BY 4.0 e não foi incluída.\n\n"
        "Modificações: reorganização no formato de pack do OpenDrums; "
        "conversão lossless para FLAC; resample 48 kHz -> 44,1 kHz onde a "
        "fonte era 48 kHz. Sem normalização, EQ, compressão ou trim.\n")
    # manifest
    lines = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  "
                         f"{p.relative_to(OUT)}")
    (OUT / "manifest.sha256").write_text("\n".join(lines) + "\n")
    pack_bytes = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    report = {
        "counts": counts, "gaps": gaps,
        "pack_bytes": pack_bytes, "pack_mb": round(pack_bytes / 1e6, 1),
        "ram_float32_mb": round(ram_frames * 4 / 1e6, 1),
        "ram_int16_mb": round(ram_frames * 2 / 1e6, 1),
        "conversion_seconds": round(time.time() - t0, 1),
        "pieces": [p["id"] for p in pieces],
    }
    (OUT / "relatorio-conversao.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1))
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
