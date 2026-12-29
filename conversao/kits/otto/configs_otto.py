"""Mapeamentos manuais OTTO (nada automático por nome além do declarado)."""
from pathlib import Path
ROOT = Path.home() / "workspace/opendrums"

def _metal_stem_gain(s):
    if s["role"] == "bleed": return -18.0
    if s["role"] == "room": return -5.0
    if s["role"] == "overhead": return -8.0 if s["name"] == "oh-center" else -5.0
    if s["name"] == "snare-bottom": return -5.0
    if s["name"] == "kick-outside": return -3.0
    return 0.0

METAL = {
    "kit_id": "metal-kit", "kit_name": "Metal Kit",
    "fonte_dir": "fontes/metal-kit/extraido/CrocellKit",
    "kit_xml": "CrocellKit_full.xml",  # full = todos instrumentos/canais; default/small/tiny são subconjuntos
    "zip_name": "CrocellKit1_1.zip", "zip_md5": "fa2be0f847bcd8ddef3830c1523690d3",
    "zip_bytes": 5646502341,
    "source_name": "CrocellKit 1.1 (DrumGizmo team; kit of Andreas, Crocell; mic setup Jacob Olsen, JBOSound; sampled/prepared by Lars Muldjord)",
    "source_url": "https://drumgizmo.org/wiki/doku.php?id=kits:crocellkit",
    "attribution": "Metal Kit samples: CrocellKit by the DrumGizmo team — kit of Andreas (Crocell), microphone setup by Jacob Olsen (JBOSound), sampled and prepared by Lars Muldjord — licensed under CC BY 4.0. Drum samples provided by DrumGizmo.org.",
    "modifications": "Multichannel WAV split into one FLAC per microphone stem (native 48 kHz; source WAV is float32, FLAC stems are 24-bit with quantization <= 1 LSB at 24 bits and no clipping — max source stem peak -8.79 dBFS; no normalization/EQ/compression/trimming/resampling); overhead/ambience pairs joined as stereo FLAC, OH center kept as extra mono overhead stem; bleed stems are the close microphones of other pieces (main=false in the source channelmap); velocity layers derived from the source sample power ramp (one layer per sample, merged only where velocity boundaries collapse); gains are calibration metadata in kit.json only.",
    "license_file": ROOT / "packs/studio-kit/LICENSE.txt",  # texto integral CC BY 4.0
    "notice": None,  # preenchido abaixo
    "finish_id": "metal-black",
    "flac_level": 5,
    "channels_order": ["AmbLeft", "AmbRight", "OHLeft", "OHRight", "OHCenter",
                       "Hihat", "Ride", "SnareTop", "SnareBottom", "Tom1",
                       "Tom2", "FTom1", "FTom2", "KDrumInside", "KDrumOutside"],
    # canal -> (nome do stem, bus, peça dona do close)
    "channel_map": {
        "AmbLeft": ("room", "room", None), "AmbRight": ("room", "room", None),
        "OHLeft": ("overhead", "overhead", None), "OHRight": ("overhead", "overhead", None),
        "OHCenter": ("oh-center", "overhead", None),
        "Hihat": ("hihat", "close", "hihat"), "Ride": ("ride", "close", "ride"),
        "SnareTop": ("snare-top", "close", "snare"),
        "SnareBottom": ("snare-bottom", "close", "snare"),
        "Tom1": ("tom1", "close", "tom1"), "Tom2": ("tom2", "close", "tom2"),
        "FTom1": ("floor1", "close", "floor1"), "FTom2": ("floor2", "close", "floor2"),
        "KDrumInside": ("kick-inside", "close", "kick"),
        "KDrumOutside": ("kick-outside", "close", "kick"),
    },
    "stereo": {"overhead": ("overhead", ["OHLeft", "OHRight"], "stereo"),
               "room": ("room", ["AmbLeft", "AmbRight"], "stereo")},
    "oh_center": "OHCenter",
    # instrumento -> (peça, articulação, openness)
    "instruments": {
        "KDrumR": ("kick", "hit", None), "KDrumL": ("kick", "left", None),
        "Snare": ("snare", "hit", None), "SnareRimShot": ("snare", "rimshot", None),
        "SnareRim": ("snare", "sidestick", None), "SnareRest": ("snare", "rest", None),
        "HihatClosed": ("hihat", "closed", 0.0),
        "HihatClosedNoPedal": ("hihat", "closed-no-pedal", 0.05),
        "HihatSemiOpen": ("hihat", "semi-open", 0.5),
        "HihatOpen": ("hihat", "open", 1.0),
        "HihatPedal": ("hihat", "pedal", 0.0),
        "HihatPedalHit": ("hihat", "pedal-hit", 0.0),
        "Tom1": ("tom1", "hit", None), "Tom2": ("tom2", "hit", None),
        "FTom1": ("floor1", "hit", None), "FTom2": ("floor2", "hit", None),
        "CrashL": ("crash1", "hit", None), "CrashLStopped": ("crash1", "stopped", None),
        "CrashR": ("crash2", "hit", None), "CrashRStopped": ("crash2", "stopped", None),
        "CrashRXtra": ("crash3", "hit", None),
        "RideR": ("ride", "hit", None), "RideRBell": ("ride", "bell", None),
        "ChinaL": ("china1", "hit", None), "ChinaR": ("china2", "hit", None),
        "SplashL": ("splash1", "hit", None), "SplashR": ("splash2", "hit", None),
    },
    "piece_order": ["kick", "snare", "tom1", "tom2", "floor1", "floor2",
                    "hihat", "crash1", "crash2", "ride", "splash1", "china1",
                    "crash3", "china2", "splash2"],
    # peça -> (família, label, slot|None, strip, choke, diâmetro, profundidade)
    # tamanhos não informados na fonte (inventário §7): null, nunca inventar
    "pieces": {
        "kick": ("kick", "Bumbo (pedal duplo)", "kick", 0, 0, None, None),
        "snare": ("snare", "Caixa", "snare", 1, 0, None, None),
        "tom1": ("tom", "Tom suspenso 1", "tom1", 2, 0, None, None),
        "tom2": ("tom", "Tom suspenso 2", "tom2", 3, 0, None, None),
        "floor1": ("tom", "Surdo 1", "tom3", 4, 0, None, None),
        "floor2": ("tom", "Surdo 2", "floor", 5, 0, None, None),
        "hihat": ("hihat", "Chimbal", "hihat", 6, 1, None, None),
        "crash1": ("cymbal", "Crash esquerdo", "crash1", 7, 2, None, None),
        "crash2": ("cymbal", "Crash direito", "crash2", 8, 3, None, None),
        "ride": ("cymbal", "Ride", "ride", 9, 4, None, None),
        "splash1": ("cymbal", "Splash esquerdo", "splash", 10, 5, None, None),
        "china1": ("cymbal", "China esquerdo", "china", 11, 6, None, None),
        # peças extras sem slot nas 14 strips: biblioteca de troca
        "crash3": ("cymbal", "Crash extra (direito)", None, None, 7, None, None),
        "china2": ("cymbal", "China direito", None, None, 8, None, None),
        "splash2": ("cymbal", "Splash direito", None, None, 9, None, None),
    },
    "main_articulation": {"kick": "hit", "snare": "hit", "tom1": "hit",
                          "tom2": "hit", "floor1": "hit", "floor2": "hit",
                          "hihat": "closed", "crash1": "hit", "crash2": "hit",
                          "crash3": "hit", "ride": "hit", "china1": "hit",
                          "china2": "hit", "splash1": "hit", "splash2": "hit"},
    "art_offsets": {"left": 0.0, "rest": -6.0, "closed-no-pedal": 0.0,
                    "pedal-hit": -3.5, "stopped": -3.0},
    "stem_gain_db": _metal_stem_gain,
}
METAL["notice"] = f"""Metal Kit — OpenDrums pack
============================================================

{METAL['attribution']}

Source: https://drumgizmo.org/wiki/doku.php?id=kits:crocellkit
Download: https://drumgizmo.org/kits/CrocellKit/CrocellKit1_1.zip (md5 fa2be0f847bcd8ddef3830c1523690d3)
License: CC-BY-4.0 — full text in LICENSE.txt. The source README.md states:
"This kit is distributed under the Creative Commons Attribution 4.0
International license (https://creativecommons.org/licenses/by/4.0/)."
When the samples are used in a composition, any context in which other
credits (e.g. to performers) are presented must include an attribution.

Modifications made for OpenDrums: {METAL['modifications']}
"""

CONFIGS = {"metal": METAL}  # garage entra após inspeção do zip

def _garage_stem_gain(s):
    # Balanceamento MEDIDO nos takes do topo (28/12): close ~-2 dBFS,
    # OH -9..-17, sala M/S decodificada -5..-7 (sala quente, ao
    # contrário do Studio room -18). Mapa Studio OH/room -5/-5 com
    # balanceamento desta fonte: OH +5 -> 0, room -3 -> -8. Diverge
    # dos +16/+17 dB da demo (mix da demo, não pico do take do topo);
    # registrado no relatório p/ Gabriel julgar de ouvido. Só gain_db.
    if s["role"] == "bleed": return -18.0
    if s["role"] == "overhead": return 0.0
    if s["role"] == "room": return -8.0
    return 0.0

GARAGE = {
    "kit_id": "garage-kit", "kit_name": "Garage Kit",
    "fonte_dir": "fontes/garage-kit/extraido/ShittyKit",
    "kit_xml": "ShittyKit.xml",
    "zip_name": "ShittyKit1_2.zip", "zip_md5": "cbab008a3a4413c6e85b1439d36fe63f",
    "zip_bytes": 369655148,
    "source_name": "ShittyKit 1.2 by Herr Doktor Sardonicus (Stagg Gia 5th hand, Pont-à-Mousson/Saint-Gobain cymbals)",
    "source_url": "https://drumgizmo.org/wiki/doku.php?id=kits:shittykit",
    "attribution": "Garage Kit samples: ShittyKit by Herr Doktor Sardonicus, licensed under CC BY 4.0.",
    "modifications": "8-channel WAV split into one FLAC per microphone stem (lossless, native sample rate/bit depth, no normalization/EQ/compression/trimming/resampling); overhead pair joined as stereo FLAC; unprocessed M/S room pair decoded to stereo L=(M+S)/2, R=(M-S)/2 (Room-L taken as Mid, Room-R as Side — see conversion report); fixed velocity groups of the source mapped to velocity layers without resampling (HH-pdl group gap 0.3-0.5 filled by extending the previous layer); bleed stems are the close microphones of other pieces; overhead/room balance gain is calibration metadata in kit.json only, not baked into audio.",
    "license_file": ROOT / "packs/studio-kit/LICENSE.txt",
    "notice": None,
    "finish_id": "garage-worn",
    "flac_level": 8,
    "channels_order": ["kick", "snare", "Tom", "Floor", "OH-L", "OH-R",
                       "Room-L", "Room-R"],
    "channel_map": {
        "kick": ("kick", "close", "kick"), "snare": ("snare", "close", "snare"),
        "Tom": ("tom1", "close", "tom1"), "Floor": ("floor2", "close", "floor2"),
        "OH-L": ("overhead", "overhead", None), "OH-R": ("overhead", "overhead", None),
        "Room-L": ("room", "room", None), "Room-R": ("room", "room", None),
    },
    "stereo": {"overhead": ("overhead", ["OH-L", "OH-R"], "stereo"),
               "room": ("room", ["Room-L", "Room-R"], "ms")},
    "oh_center": None,
    "instruments": {
        "kick": ("kick", "hit", None),
        "snare-Dyn-RH": ("snare", "hit", None),
        "snare-Dyn-LH": ("snare", "hit-left", None),
        "snare-Hrd-LH": ("snare", "hard-left", None),
        "snare-RmClk": ("snare", "sidestick", None),
        "Tom-RH": ("tom1", "hit", None), "Tom-LH": ("tom1", "left", None),
        "Floor-RH": ("floor2", "hit", None), "Floor-LH": ("floor2", "left", None),
        "HH-closed": ("hihat", "closed", 0.0),
        "HH-open": ("hihat", "open", 1.0),
        "HH-pdl": ("hihat", "pedal", 0.0),
        "Crash1": ("crash1", "hit", None), "Crash2": ("crash2", "hit", None),
        "ride": ("ride", "hit", None), "ride-bell": ("ride", "bell", None),
    },
    "piece_order": ["kick", "snare", "tom1", "floor2", "hihat",
                    "crash1", "crash2", "ride"],
    "pieces": {
        "kick": ("kick", "Bumbo Stagg Gia 18\"", "kick", 0, 0, 18, None),
        "snare": ("snare", "Caixa 14\"×5\"", "snare", 1, 0, 14, 5),
        "tom1": ("tom", "Tom 12\"", "tom1", 2, 0, 12, None),
        "floor2": ("tom", "Surdo 14\"", "floor", 5, 0, 14, None),
        "hihat": ("hihat", "Chimbal Pont-à-Mousson", "hihat", 6, 1, None, None),
        "crash1": ("cymbal", "Crash 1 Pont-à-Mousson", "crash1", 7, 2, None, None),
        "crash2": ("cymbal", "Crash 2 Pont-à-Mousson", "crash2", 8, 3, None, None),
        "ride": ("cymbal", "Ride Pont-à-Mousson", "ride", 9, 4, None, None),
    },
    "main_articulation": {"kick": "hit", "snare": "hit", "tom1": "hit",
                          "floor2": "hit", "hihat": "closed",
                          "crash1": "hit", "crash2": "hit", "ride": "hit"},
    "art_offsets": {"hit-left": 0.0, "hard-left": 0.0, "left": 0.0},
    "stem_gain_db": _garage_stem_gain,
}
GARAGE["notice"] = f"""Garage Kit — OpenDrums pack
============================================================

{GARAGE['attribution']}

Source: https://drumgizmo.org/wiki/doku.php?id=kits:shittykit
Download: https://drumgizmo.org/kits/ShittyKit/ShittyKit1_2.zip (md5 cbab008a3a4413c6e85b1439d36fe63f)
License: CC-BY-4.0 — full text in LICENSE.txt. The source licence.html states:
"Shittykit for drumgizmo by Herr Doktor Sardonicus is licensed under a
Creative Commons Attribution 4.0 International License."

Modifications made for OpenDrums: {GARAGE['modifications']}

Author's additional requests (readmefirst.txt in the source archive,
quoted literally; these are the author's requests, NOT terms of the
CC BY 4.0 license):
"Feel free to use this kit and redistribute it. You'll just have to let
as is the files in the archive. If you wanna modify the kit, feel free
to do so, BUT you have to:
-Leave the original file(s) unchanged and add a copy of your modified file(s)
-describe your modification(s) in this file you're reading WITHOUT deleting what's yet in it
-Let me eventually know what you've changed. I'll be happy to hear about it.
On top of this, if you make a nki, sfz, blabla bank, you MUST leave the
original and unmodified .wav and xml drumgizmo files with your archive."
Redistribution decision (original files included vs. link to source)
is pending with the project owner; nothing is redistributed before it.
"""
CONFIGS["garage"] = GARAGE
