#!/usr/bin/env python3
"""CIRO — Arena Kit (MuldjordKit, DrumGizmo / SFZ kinwie) -> packs/arena-kit.
Mapeamento manual abaixo (conferido na fonte baixada). Regras: sem
normalização/EQ/resample/trim; trigger fora; snare-bottom com fase
invertida (modificação registrada); samples com bug conhecidos
3-RideL / 1-HihatOpen excluídos e registrados; 2 bumbos e 2 rides
alternáveis (kick-r/ride-r nos slots, kick-l/ride-l como peças
alternativas sem slot próprio)."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from packlib import ROOT, build_pack, make_sem_bleed, measure  # noqa: E402

SRC = ROOT / "fontes/muldjordkit-sfz"
# preenchidos após inspeção da fonte (ver relatorio)
SAMPLES_DIR = "DrumGizmo/MuldjordKit/Samples"
REGION_DIR = "DrumGizmo/MuldjordKit/Data/region"
MACRO_FILE = "DrumGizmo/MuldjordKit/Data/macro.txt"
# 16 canais da fonte (README): 11 close mono + OH L/R + Amb L/R + Trigger
MICS = ["KdrumL", "KdrumR", "Snare_top", "Snare_bottom", "Tom1", "Tom2",
        "Tom3", "Tom4", "Hihat", "RideL", "RideR", "OHL", "OHR",
        "AmbL", "AmbR", "Trigger"]
STEREO = {"overhead": ("OHL", "OHR"), "room": ("AmbL", "AmbR")}
TRIGGER_MICS = ["Trigger"]
MIC_NAMES = {"KdrumL": "kick-l", "KdrumR": "kick-r",
             "Snare_top": "snare-top", "Snare_bottom": "snare-bottom",
             "Tom1": "tom1", "Tom2": "tom2", "Tom3": "tom3", "Tom4": "tom4",
             "Hihat": "hihat", "RideL": "ride-l", "RideR": "ride-r"}
# pasta -> (peça, articulação, openness) — keymap da fonte entre parênteses
ARTICULATIONS = {
    "KdrumL": ("kick-l", "hit", None),          # key 35
    "KdrumR": ("kick-r", "hit", None),          # key 36
    "Snare": ("snare", "hit", None),            # key 38
    "SnareRest": ("snare", "rest", None),       # key 37
    "Tom1": ("tom1", "hit", None),              # key 48
    "Tom2": ("tom2", "hit", None),              # key 47
    "Tom3": ("tom3", "hit", None),              # key 45
    "Tom4": ("floor", "hit", None),             # key 41, surdo
    "HihatClosed": ("hihat", "closed", 0.0),    # key 42
    "HihatOpen": ("hihat", "open", 1.0),        # key 46
    "CrashL": ("crash1", "hit", None),          # key 49, sem mic close
    "CrashR": ("crash2", "hit", None),          # key 57, sem mic close
    "RideL": ("ride-l", "hit", None),           # key 59
    "RideLBell": ("ride-l", "bell", None),      # key 55
    "RideR": ("ride-r", "hit", None),           # key 51
    "RideRBell": ("ride-r", "bell", None),      # key 53
    "China": ("china", "hit", None),            # key 52, sem mic close
}
# peça -> config; kick-r/ride-r ocupam os slots, kick-l/ride-l são
# alternativas trocáveis (alternate_of), sem slot/strip próprios.
PIECES = {
    "kick-r": dict(family="kick", label="Bumbo direito", slot="kick", strip=0,
                   choke=0, close_mics=["KdrumR"]),
    "kick-l": dict(family="kick", label="Bumbo esquerdo", alternate_of="kick",
                   close_mics=["KdrumL"]),
    "snare": dict(family="snare", label="Caixa", slot="snare", strip=1,
                  choke=0, close_mics=["Snare_top", "Snare_bottom"]),
    "tom1": dict(family="tom", label="Tom suspenso 1", slot="tom1", strip=2,
                 choke=0, close_mics=["Tom1"]),
    "tom2": dict(family="tom", label="Tom suspenso 2", slot="tom2", strip=3,
                 choke=0, close_mics=["Tom2"]),
    "tom3": dict(family="tom", label="Tom suspenso 3", slot="tom3", strip=4,
                 choke=0, close_mics=["Tom3"]),
    "floor": dict(family="tom", label="Surdo", slot="floor", strip=5,
                  choke=0, close_mics=["Tom4"]),
    "hihat": dict(family="hihat", label="Chimbal", slot="hihat", strip=6,
                  choke=1, close_mics=["Hihat"]),
    "crash1": dict(family="cymbal", label="Crash esquerdo", slot="crash1",
                   strip=7, choke=2, close_mics=[]),
    "crash2": dict(family="cymbal", label="Crash direito", slot="crash2",
                   strip=8, choke=3, close_mics=[]),
    "ride-r": dict(family="cymbal", label="Ride direito", slot="ride",
                   strip=9, choke=4, close_mics=["RideR"]),
    "ride-l": dict(family="cymbal", label="Ride esquerdo", alternate_of="ride",
                   close_mics=["RideL"]),
    "china": dict(family="cymbal", label="China", slot="china", strip=11,
                  choke=5, close_mics=[]),
}
BUG_HITS = {("RideL", 3), ("HihatOpen", 1)}  # (pasta, hit) — wiki/inventário §2


def parse_macros(path):
    macros = {}
    for line in Path(path).read_text(errors="replace").splitlines():
        for m in re.finditer(r"#define\s+(\$\w+)\s+(\S+)", line):
            macros[m.group(1)] = m.group(2)
    return macros


def parse_region_file(path, macros):
    hits = []
    for line in Path(path).read_text(errors="replace").splitlines():
        line = line.strip()
        if not line.startswith("<region>"):
            continue
        line = re.sub(r"(?<!\s)(lovel|hivel|seq_length|seq_position|"
                      r"amp_velcurve_\d+|sample|key|lokey|hikey|"
                      r"pitch_keycenter|volume|pan|group|off_by|trigger|"
                      r"lochan|hichan|amp_veltrack|cutoff|resonance)=",
                      r" \1=", line)
        kv = dict(re.findall(r"(\w+)=(\S+)", line))
        m = re.search(r"/(\d+)-", kv.get("sample", ""))
        if not m:
            raise ValueError(f"region sem hit em {path}: {line}")
        hits.append({"hit": int(m.group(1)),
                     "vel_min": int(macros.get(kv["lovel"], kv["lovel"])),
                     "vel_max": int(macros.get(kv["hivel"], kv["hivel"])),
                     "seq_length": int(kv.get("seq_length", "1")),
                     "seq_position": int(kv.get("seq_position", "1"))})
    return hits


def mic_stem_name(mic):
    return MIC_NAMES[mic]


def main():
    commit = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()
    macros = parse_macros(SRC / MACRO_FILE)
    samples_dir = SRC / SAMPLES_DIR
    on_disk = {p.name for p in samples_dir.iterdir() if p.is_dir()}
    unmapped = on_disk - set(ARTICULATIONS)
    if unmapped:
        sys.exit(f"pastas sem mapeamento: {sorted(unmapped)}")
    missing = set(ARTICULATIONS) - on_disk
    if missing:
        sys.exit(f"pastas mapeadas inexistentes: {sorted(missing)}")

    exclusions = []
    pieces_map = {}
    for folder, (piece_id, art_id, openness) in sorted(ARTICULATIONS.items()):
        hits = parse_region_file(SRC / REGION_DIR / f"{folder}.txt", macros)
        # hits em disco que o region da fonte não mapeia (ex.: 1-HihatOpen,
        # vazio, já omitido pelo autor do SFZ): registrar, não usar
        disk_hits = {int(f.name.split("-")[0]) for f in
                     (samples_dir / folder).glob("*.flac")}
        for dh in sorted(disk_hits - {h["hit"] for h in hits}):
            exclusions.append({"folder": folder, "hit": dh,
                               "reason": "em disco mas fora do region da fonte "
                                         "(bug conhecido 1-HihatOpen vazio)"
                                         if (folder, dh) in BUG_HITS else
                                         "em disco mas fora do region da fonte"})
        layers = {}
        for h in hits:
            if (folder, h["hit"]) in BUG_HITS:
                exclusions.append({"folder": folder, "hit": h["hit"],
                                   "vel_min": h["vel_min"], "vel_max": h["vel_max"],
                                   "seq_position": h["seq_position"],
                                   "seq_length": h["seq_length"],
                                   "reason": "bug conhecido (wiki/inventário §2)"})
                continue
            layers.setdefault((h["vel_min"], h["vel_max"]), []).append(h)
        # camada que ficou vazia após exclusão: funde faixa na camada vizinha
        all_ranges = sorted({(h["vel_min"], h["vel_max"]) for h in hits})
        layer_list = []
        for vmin, vmax in all_ranges:
            if (vmin, vmax) in layers:
                layer_list.append([vmin, vmax, layers[(vmin, vmax)]])
            else:
                exclusions.append({"folder": folder, "layer_vazia": [vmin, vmax],
                                   "reason": "camada só tinha sample com bug; "
                                             "faixa fundida na camada seguinte"})
                if layer_list:
                    layer_list[-1][1] = vmax
                else:
                    layer_list.append([vmin, vmax, None])  # funde p/ frente
        # resolve fusão p/ frente (primeira camada vazia)
        fixed = []
        pending_min = None
        for vmin, vmax, hs in layer_list:
            if hs is None:
                pending_min = vmin if pending_min is None else pending_min
                continue
            if pending_min is not None:
                vmin = pending_min; pending_min = None
            fixed.append((vmin, vmax, hs))
        expect = 1
        art_layers = []
        for vmin, vmax, hs in fixed:
            assert vmin == expect, f"{folder}: buraco velocity {vmin} != {expect}"
            expect = vmax + 1
            takes = []
            for h in sorted(hs, key=lambda x: x["seq_position"]):
                takes.append({"source_hit": h["hit"], "stems_plan": []})
            art_layers.append({"vel_min": vmin, "vel_max": vmax, "takes": takes})
        assert expect == 128, f"{folder}: termina em {expect-1}"
        art = {"id": art_id, "source_folder": folder, "gain_db": 0.0,
               "layers": art_layers}
        if openness is not None:
            art["openness"] = openness
        pieces_map.setdefault(piece_id, []).append(art)

    # plano de stems
    stereo_mics = {m for pair in STEREO.values() for m in pair}
    for piece_id, arts in pieces_map.items():
        close_mics = PIECES[piece_id]["close_mics"]
        for art in arts:
            for layer in art["layers"]:
                for take in layer["takes"]:
                    hit, folder = take["source_hit"], art["source_folder"]
                    plan = []
                    for mic in MICS:
                        if mic in stereo_mics or mic in TRIGGER_MICS:
                            continue
                        src = samples_dir / folder / f"{hit}-{folder}-{mic}.flac"
                        if not src.exists():
                            sys.exit(f"stem faltando: {src}")
                        role = "close" if mic in close_mics else "bleed"
                        plan.append({"role": role, "name": mic_stem_name(mic),
                                     "srcs": [src],
                                     "invert": mic_stem_name(mic) == "snare-bottom"})
                    for role, (ml, mr) in STEREO.items():
                        sl = samples_dir / folder / f"{hit}-{folder}-{ml}.flac"
                        sr = samples_dir / folder / f"{hit}-{folder}-{mr}.flac"
                        if not sl.exists() or not sr.exists():
                            sys.exit(f"stem estéreo faltando: {sl} / {sr}")
                        plan.append({"role": role, "name": role, "srcs": [sl, sr]})
                    take["stems_plan"] = plan

    pieces, slots = [], []
    for piece_id, cfg in PIECES.items():
        piece = {"id": piece_id, "family": cfg["family"], "label": cfg["label"],
                 "diameter_in": None, "depth_in": None,
                 "finish_id": "arena-tama-superstar", "gain_db": 0.0,
                 "close_mics_source": cfg["close_mics"],
                 "articulations": pieces_map.get(piece_id, [])}
        if cfg.get("alternate_of"):
            piece["alternate_of"] = cfg["alternate_of"]
        pieces.append(piece)
        if cfg.get("slot"):
            slots.append({"id": cfg["slot"], "family": cfg["family"],
                          "strip": cfg["strip"], "choke_group": cfg["choke"],
                          "piece_id": piece_id})
    all_slots = ["kick", "snare", "tom1", "tom2", "tom3", "floor", "hihat",
                 "crash1", "crash2", "ride", "splash", "china", "cowbell",
                 "tambourine"]
    empty = [s for s in all_slots if s not in {x["id"] for x in slots}]
    attribution = ("Arena Kit samples: MuldjordKit by Lars Muldjord / the "
                   "DrumGizmo team, licensed under CC BY 4.0 "
                   "(https://creativecommons.org/licenses/by/4.0/); SFZ port "
                   "by kinwie. Source: "
                   "https://github.com/sfzinstruments/DrumGizmo.MuldjordKit. "
                   "Drum samples provided by DrumGizmo.org.")
    spec = {
        "kit_id": "arena-kit", "kit_name": "Arena Kit", "source_root": SRC,
        "license_file": SRC / "LICENSE",
        "license_must_contain": ["Creative Commons Attribution 4.0"],
        "source": {
            "name": "MuldjordKit (Lars Muldjord / DrumGizmo team; SFZ port by kinwie)",
            "url": "https://github.com/sfzinstruments/DrumGizmo.MuldjordKit",
            "commit": commit, "license_spdx": "CC-BY-4.0",
            "attribution": attribution,
            "modifications": (
                "Reorganized into OpenDrums pack format; overhead and ambience "
                "mono pairs joined into stereo FLAC (lossless, verified); mono "
                "stems copied bit-exact except snare-bottom stems, whose phase "
                "was inverted as advised by the source wiki (lossless negation, "
                "verified). Trigger channel omitted (not a microphone). Known "
                "faulty samples 3-RideL (double hit) and 1-HihatOpen (empty) "
                "omitted. No normalization, EQ, compression, trimming or "
                "resampling applied."),
            "exclusions": exclusions,
        },
        "slots": slots, "empty_slots": empty, "pieces": pieces,
        "notice_text": (
            "Arena Kit — OpenDrums pack\n" + "=" * 60 + f"\n\n{attribution}\n\n"
            f"Source: https://github.com/sfzinstruments/DrumGizmo.MuldjordKit "
            f"(commit {commit})\n"
            "License: CC-BY-4.0 — full text in LICENSE.txt.\n\n"
            "Modifications made for OpenDrums: samples reorganized into the "
            "OpenDrums pack format (kit.json + one FLAC per microphone stem); "
            "overhead and ambience left/right mono files joined into stereo "
            "FLAC files (lossless); mono stems copied bit-exact except the "
            "snare-bottom microphone stems, whose phase was inverted as "
            "advised by the DrumGizmo wiki (lossless negation, verified and "
            "flagged phase_inverted in kit.json). The trigger channel was "
            "omitted (it is a trigger signal, not a microphone). Known faulty "
            "samples 3-RideL (double hit) and 1-HihatOpen (empty) were "
            "omitted. No normalization, equalization, compression, trimming "
            "or resampling was applied. Microphone stems are grouped as "
            "close / overhead / room / bleed in kit.json. If you release "
            "music made with this kit and there are album credits, please "
            "include: Drum samples provided by DrumGizmo.org.\n"),
    }
    json.dump(exclusions, open(Path(__file__).parent / "arena-exclusoes.json", "w"),
              indent=1, ensure_ascii=False)
    print("exclusões:", json.dumps(exclusions, ensure_ascii=False))
    build_pack(spec, ROOT / "packs/arena-kit",
               Path(__file__).parent / ".medicoes-arena.json")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sem-bleed":
        make_sem_bleed(ROOT / "packs/arena-kit", ROOT / "packs/arena-kit-sem-bleed")
    else:
        main()
