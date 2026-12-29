#!/usr/bin/env python3
"""Luzia — Extreme Kit (Aasimonster2, DrumGizmo CC-BY 4.0) -> pack.

Fonte: fontes/extreme-kit/aasimonster2_1.zip (URL do manifest da demo:
drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip; wiki
kits:the_aasimonster não abriu no fetch em 28/12 — licença reconfirmada
no README.md dentro do zip: CC-BY 4.0). Leitor XML próprio a partir do
desenho do drumgizmo_reader.py do Otto (reuso registrado), estendido
com filechannel/channelmap que o Aasimonster usa.

Mapeamento manual (inventário §8):
- EXCLUÍDOS: canal Alesis/Trigger (DM5 "Speed Metal", sample de
  terceiro) e Snare trigger (DDrum) — não são microfones.
- 2 bumbos alternáveis: kick-r no slot kick, kick-l peça extra sem slot.
- Chinas 18" (slot china), 10" e 8" e Zilbel como peças extras sem slot.
- Crash stop = articulação "stop" (choke) de crash1/crash2.
- Hihat closed1/2/3: fonte não nomeia a diferença; articulações
  closed-1/2/3 com openness proposta registrada (não é dado da fonte).
- Caixa/chimbal omitidos na lista oficial da wiki — extraídos do XML
  (snare_on_center/off_center/rim_shot, hihat_closed1-3/open).
- Camadas: DrumGizmo não tem grupos de velocity; método do Otto
  (converter_otto.py layers_from_power, reusado p/ consistência entre
  kits DrumGizmo): cada sample vira camada (wave), fronteira
  127*sqrt(power/power_max) na média geométrica entre vizinhos;
  fronteiras colapsadas viram RR da mesma camada. Sem redução.
- Sem normalização/EQ/resample/trim; FLAC nativo por stem; calibração
  método Studio; variante -sem-bleed com hardlinks.
"""
import json, math, shutil, subprocess, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import packlib

ROOT = Path.home() / "workspace/opendrums"
FONTE = ROOT / "fontes/extreme-kit"
ZIP = FONTE / "aasimonster2_1.zip"
EXTRACT = FONTE / "extraido"

# instrumento-fonte -> (peça, articulação, openness|None)
ART = {
    "kick_r": ("kick-r", "hit", None),
    "kick_l": ("kick-l", "hit", None),
    "snare_on_center": ("snare", "hit", None),
    "snare_off_center": ("snare", "off-center", None),
    "snare_rim_shot": ("snare", "rimshot", None),
    "tom_1": ("tom1", "hit", None),
    "tom_2": ("tom2", "hit", None),
    "tom_3": ("tom3", "hit", None),
    "tom_4": ("floor", "hit", None),
    "hihat_closed1": ("hihat", "closed-1", 0.0),
    "hihat_closed2": ("hihat", "closed-2", 0.12),
    "hihat_closed3": ("hihat", "closed-3", 0.25),
    "hihat_open": ("hihat", "open", 1.0),
    "crash1": ("crash1", "hit", None),
    "crash1_stop": ("crash1", "stop", None),
    "crash2": ("crash2", "hit", None),
    "crash2_stop": ("crash2", "stop", None),
    "ride": ("ride", "hit", None),
    "ride_bell1": ("ride", "bell-1", None),
    "ride_bell2": ("ride", "bell-2", None),
    "china_18_inch": ("china-18", "hit", None),
    "china_10_inch": ("china-10", "hit", None),
    "china_8_inch": ("china-8", "hit", None),
    "zilbel": ("zilbel", "hit", None),
}
# peça -> (família, label, slot|None, strip, choke, diâmetro, close mics)
PIECES = {
    "kick-r": ("kick", "Bumbo direito", "kick", 0, 0, None, ["Kick R"]),
    "snare": ("snare", "Caixa", "snare", 1, 0, None, ["Snare top", "Snare bottom"]),
    "tom1": ("tom", "Tom 1", "tom1", 2, 0, None, ["Tom1"]),
    "tom2": ("tom", "Tom 2", "tom2", 3, 0, None, ["Tom2"]),
    "tom3": ("tom", "Tom 3", "tom3", 4, 0, None, ["Tom3"]),
    "floor": ("tom", "Surdo (tom 4)", "floor", 5, 0, None, ["Tom4"]),
    "hihat": ("hihat", "Chimbal", "hihat", 6, 1, None, ["Hihat"]),
    "crash1": ("cymbal", "Crash 1 16\"", "crash1", 7, 2, 16, []),
    "crash2": ("cymbal", "Crash 2 16\"", "crash2", 8, 3, 16, []),
    "ride": ("cymbal", "Ride", "ride", 9, 4, None, ["Ride"]),
    "china-18": ("cymbal", "China 18\"", "china", 10, 5, 18, []),
    "kick-l": ("kick", "Bumbo esquerdo (alternável)", None, None, 0, None, ["Kick L"]),
    "china-10": ("cymbal", "China Stagg 10\" (extra)", None, None, 6, 10, []),
    "china-8": ("cymbal", "China Stagg 8\" (extra)", None, None, 7, 8, []),
    "zilbel": ("cymbal", "Zilbel (extra)", None, None, 8, None, []),
}
MAIN_ART = {p: ("closed-1" if p == "hihat" else "hit") for p in PIECES}
EXCLUDED_CHANNELS = {"Alesis", "Snare trigger"}  # DM5 + trigger DDrum
STEM_NAME = {"Snare top": "snare-top", "Snare bottom": "snare-bottom",
             "Kick R": "kick-r", "Kick L": "kick-l", "Hihat": "hihat",
             "Ride": "ride", "Tom1": "tom1", "Tom2": "tom2",
             "Tom3": "tom3", "Tom4": "tom4"}
CLOSE_CHANNELS = list(STEM_NAME)  # 10 mics close; OH/Amb são buses


def layers_from_power(samples):
    """Método Otto (layers_from_power): camada por sample (wave),
    fronteira 127*sqrt(power/power_max); colapso -> RR."""
    samples = sorted(samples, key=lambda s: s["power"])
    pmax = samples[-1]["power"]
    bounds = []
    for a, b in zip(samples, samples[1:]):
        boundary = math.sqrt(a["power"] * b["power"])
        bounds.append(round(127 * math.sqrt(boundary / pmax)))
    layers, cur, expect = [], [samples[0]], 1
    for i, bound in enumerate(bounds):
        if bound >= expect:
            layers.append({"vel_min": expect, "vel_max": min(bound, 126),
                           "samples": cur})
            expect = min(bound, 126) + 1
            cur = [samples[i + 1]]
        else:
            cur.append(samples[i + 1])
    layers.append({"vel_min": expect, "vel_max": 127, "samples": cur})
    diag = {"samples": len(samples), "layers": len(layers),
            "rr_por_camada": [len(l["samples"]) for l in layers],
            "power_min": samples[0]["power"], "power_max": pmax}
    return layers, diag


def main():
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    if not (EXTRACT / "aasimonster2").exists():
        print("extraindo zip (só leitura; nada executado)...", flush=True)
        with zipfile.ZipFile(ZIP) as z:
            bad = z.testzip()
            assert bad is None, f"zip corrompido em {bad}"
            z.extractall(EXTRACT)
    base = EXTRACT / "aasimonster2"
    readme = (base / "README.md").read_text(errors="replace")
    assert "Creative Commons Attribution 4.0" in readme, "licença não confirmada"
    kit_xml = ET.parse(base / "aasimonster.xml").getroot()
    instruments = {}
    for inst in kit_xml.find("instruments").iter("instrument"):
        instruments[inst.get("name")] = inst.get("file")
    unmapped = set(instruments) - set(ART)
    assert not unmapped, f"instrumentos sem mapeamento: {unmapped}"
    assert set(ART) <= set(instruments), set(ART) - set(instruments)

    pieces = {}
    diag = {}
    for inst_name, (piece_id, art_id, openness) in sorted(ART.items()):
        ipath = base / instruments[inst_name]
        root = ET.parse(ipath).getroot()
        samples = []
        for s in root.iter("sample"):
            chans = {}
            for af in s.iter("audiofile"):
                chans[af.get("channel")] = (af.get("file"),
                                            int(af.get("filechannel")) - 1)
            samples.append({"name": s.get("name"),
                            "power": float(s.get("power")), "chans": chans})
        layers, d = layers_from_power(samples)
        diag[inst_name] = d
        close = PIECES[piece_id][6]
        art = {"id": art_id, "source_instrument": inst_name, "layers": []}
        if openness is not None:
            art["openness"] = openness
        for layer in layers:
            takes = []
            for s in layer["samples"]:
                files = {f for f, _ in s["chans"].values()}
                assert len(files) == 1, (inst_name, s["name"], files)
                wav = ipath.parent / next(iter(files))
                rel = str(wav.relative_to(base))
                stems = []
                for ch in CLOSE_CHANNELS:
                    role = "close" if ch in close else "bleed"
                    stems.append({"role": role, "name": STEM_NAME[ch],
                                  "src": wav, "channels_idx": [s["chans"][ch][1]],
                                  "source_files": [f"aasimonster2/{rel}#{ch}"]})
                stems.append({"role": "overhead", "name": "overhead", "src": wav,
                              "channels_idx": [s["chans"]["OH L"][1],
                                               s["chans"]["OH R"][1]],
                              "source_files": [f"aasimonster2/{rel}#OH L",
                                               f"aasimonster2/{rel}#OH R"]})
                stems.append({"role": "room", "name": "room", "src": wav,
                              "channels_idx": [s["chans"]["Amb L"][1],
                                               s["chans"]["Amb R"][1]],
                              "source_files": [f"aasimonster2/{rel}#Amb L",
                                               f"aasimonster2/{rel}#Amb R"]})
                takes.append({"source_hit": s["name"], "power": s["power"],
                              "stems": stems})
            art["layers"].append({"vel_min": layer["vel_min"],
                                  "vel_max": layer["vel_max"], "takes": takes})
        pieces.setdefault(piece_id, []).append(art)

    pieces_list = []
    for pid, (family, label, slot, strip, choke, diam, close) in PIECES.items():
        pieces_list.append({
            "id": pid, "family": family, "label": label,
            "diameter_in": diam, "depth_in": None,
            "finish_id": "extreme-black", "gain_db": 0.0,
            "close_mics_source": close, "slot": slot, "strip": strip,
            "choke_group": choke, "articulations": pieces[pid]})
    attribution = ("Extreme Kit samples: The Aasimonster by the DrumGizmo "
                   "team (kit of DIE / Execution Room; kit setup and "
                   "sampling by Deva; edited and prepared by Chaot4 and "
                   "Deva; bleed control by Henry Jarvinen), licensed "
                   "CC BY 4.0. Drum samples provided by DrumGizmo.org.")
    cfg = {
        "id": "extreme-kit", "name": "Extreme Kit",
        "source": {
            "name": "The Aasimonster2 v2.1 (DrumGizmo team; DIE / Execution Room)",
            "url": "https://drumgizmo.org/wiki/doku.php?id=kits:the_aasimonster",
            "download_url": "https://drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip",
            "license_spdx": "CC-BY-4.0", "attribution": attribution,
            "modifications": (
                "Reorganized into OpenDrums pack format; each microphone "
                "channel of the multichannel WAV files extracted to its own "
                "FLAC stem (verified against source); overhead and ambience "
                "pairs joined into stereo FLAC. Alesis DM5 module channel "
                "and snare trigger channel excluded (not microphones). "
                "Velocity layers derived from DrumGizmo sample power "
                "(one layer per sample, wave-style). No normalization, EQ, "
                "compression, trimming or resampling applied. Source WAVs "
                "are float32; FLAC stems are 24-bit (quantization only, "
                "source peak <= 0 dBFS verified, no clipping).")},
        "license_text": readme,
        "notice": (
            "Extreme Kit — OpenDrums pack\n" + "=" * 60 + "\n\n"
            + attribution + "\n\n"
            "Source: https://drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip"
            " (Aasimonster2 v2.1, August 2018)\n"
            "License: CC-BY-4.0 — statement in LICENSE.txt (README.md from "
            "the source zip, copied verbatim).\n\n"
            "Modifications made for OpenDrums: samples reorganized into "
            "the OpenDrums pack format (kit.json + one FLAC per microphone "
            "stem); multichannel WAV channels extracted losslessly; "
            "overhead/ambience pairs joined into stereo FLAC; the Alesis "
            "DM5 module channel (third-party sample) and the snare "
            "trigger channel were excluded; velocity layers were derived "
            "from the DrumGizmo sample power values. No normalization, "
            "equalization, compression, trimming or resampling was "
            "applied. Stems are grouped as close / overhead / room / "
            "bleed in kit.json.\n"),
        "notes": {
            "excluded_channels": sorted(EXCLUDED_CHANNELS),
            "extra_pieces_sem_slot": ["kick-l", "china-10", "china-8", "zilbel"],
            "hihat_closed_variants": "fonte nao nomeia closed1/2/3; "
                                     "openness e proposta, nao dado da fonte",
            "official_piece_list_omits": ["snare", "hihat"],
        },
    }
    out = ROOT / "packs/extreme-kit"
    kit, report = packlib.write_pack(cfg, pieces_list, out, jobs=jobs,
                                     audit_roles=("room", "close"))
    report["layers_diag"] = diag
    report["zip_bytes"] = ZIP.stat().st_size
    cal = packlib.calibrate(out, kit, MAIN_ART)
    report["calibration"] = cal
    packlib.finalize(out, kit, report)
    sem = packlib.make_sem_bleed(out, kit)
    print("sem-bleed:", json.dumps(sem))
    (ROOT / "conversao/kits/luzia/extreme-calibracao.json").write_text(
        json.dumps(cal, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
