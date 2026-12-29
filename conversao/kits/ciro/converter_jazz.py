#!/usr/bin/env python3
"""CIRO — Jazz Kit (Virtuosity Drums, Versilian/Karoryfer, CC0) -> packs/jazz-kit.

Autorização: Gabriel informou-se do risco de execução da fonte e respondeu
em 28/12/2026 18:30 -03 "Sim, autorizo Jazz e Vintage também". Nenhum
código/script da fonte é executado; só leitura de áudio/texto SFZ.

Mapeamento manual (keymap/manual da fonte + mapas SFZ por mic, idênticos
entre os 6 mics — verificado). 6 posições: kick close (Hummingbird),
snare close (Shure 545SD), overhead estéreo (Blue Hummingbirds), mid
estéreo (Samar VL-373A, extra/bus mid), room estéreo (sE RN17 NOS),
vintage mono (Shure Hercules anos 50, extra/bus vintage). Close de outra
peça = bleed (kick/snare mics capturam o kit; bleed "All" é o default da
fonte, CC102/CC104=127). Mid/room/vintage nascem DESLIGADOS no Full Kit
(set_cc107/109/111=0); a calibração os habilita baixos — decisão nomeada
no relatório, recuperável por gain_db.

Fora do pack (registrado): percussão embutida do Full Kit (VSCO 2/Karoryfer,
keys 54-84 exceto flat ride/sizzle), camadas "epic" (transpose -12, efeito),
kick dampen (filtro CC71), roll_end (release que reutiliza samples center),
silences de hi-hat (mute groups), rimshot snares-off (não gravado; a fonte
reutiliza stickshot2 snares-off nessa key). Roll contínuo (CC1, loop WAV)
vira articulação com 5 camadas de velocity pelos limites de crossfade CC1;
loop points do WAV não sobrevivem ao FLAC (declarado).
Sem normalização/EQ/resample/trim; 48 kHz/24 bits nativos.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from packlib import ROOT, build_pack, make_sem_bleed  # noqa: E402

SRC = ROOT / "fontes/virtuosity-drums"
COMMIT = "9f04cf9a734527edfbb0a4eee1f674e45bbf71bc"

# mic da fonte -> (role, name, bus) por peça; close só kick/snare
MICS = ["kickmic", "snaremic", "oh", "mid", "room", "lofi"]


def stem_role_name_bus(mic, piece_id):
    if mic == "kickmic":
        return ("close", "kick", None) if piece_id == "kick" else ("bleed", "kick", None)
    if mic == "snaremic":
        return ("close", "snare", None) if piece_id == "snare" else ("bleed", "snare", None)
    if mic == "oh":
        return ("overhead", "overhead", None)
    if mic == "mid":
        return ("extra", "mid", "mid")
    if mic == "room":
        return ("room", "room", None)
    if mic == "lofi":
        return ("extra", "vintage", "vintage")
    raise ValueError(mic)


# peça -> config (slots/strips como nos outros packs)
PIECES = {
    "kick": dict(family="kick", label="Bumbo", slot="kick", strip=0, choke=0,
                 close_mics=["kickmic"]),
    "snare": dict(family="snare", label="Caixa", slot="snare", strip=1, choke=0,
                  close_mics=["snaremic"]),
    "tom1": dict(family="tom", label="Tom agudo (high tom)", slot="tom1", strip=2,
                 choke=0, close_mics=[]),
    "floor": dict(family="tom", label="Surdo (low tom)", slot="floor", strip=5,
                  choke=0, close_mics=[]),
    "hihat": dict(family="hihat", label="Chimbal", slot="hihat", strip=6,
                  choke=1, close_mics=[]),
    "crash1": dict(family="cymbal", label="Crash", slot="crash1", strip=7,
                   choke=2, close_mics=[]),
    "ride": dict(family="cymbal", label="Ride", slot="ride", strip=9,
                 choke=4, close_mics=[]),
    "flat-ride": dict(family="cymbal", label="Flat ride", alternate_of="ride",
                      close_mics=[]),
}

# (peça, articulação, mapa SFZ base, openness, key do keymap default)
# Snares on/off: caixa e bumbo têm conjunto paralelo gravado (CC21 na fonte).
ARTICULATIONS = [
    ("kick", "hit", "kick_snon", None, 36),
    ("kick", "hit-snares-off", "kick_snoff", None, 35),
    ("snare", "stickshot", "snare_stickshot1", None, 37),
    ("snare", "center", "snare_center", None, 38),
    ("snare", "off-center", "snare_offcenter", None, 39),
    ("snare", "rimshot", "snare_rimshot", None, 40),
    ("snare", "stickshot-alt", "snare_stickshot2", None, 85),
    ("snare", "hand-muted", "snare_muted", None, 86),
    ("snare", "half-hand-muted", "snare_halfopen", None, 87),
    ("snare", "cross-stick", "snare_crossstick", None, 88),
    ("snare", "buzz", "snare_buzz", None, 93),
    ("snare", "flam", "snare_flam", None, 95),
    ("snare", "roll", "snare_roll", None, 96),
    ("snare", "stickshot-snares-off", "snareoff_stickshot1", None, 37),
    ("snare", "center-snares-off", "snareoff_center", None, 38),
    ("snare", "off-center-snares-off", "snareoff_offcenter", None, 39),
    ("snare", "stickshot-alt-snares-off", "snareoff_stickshot2", None, 85),
    ("snare", "hand-muted-snares-off", "snareoff_muted", None, 86),
    ("snare", "half-hand-muted-snares-off", "snareoff_halfopen", None, 87),
    ("snare", "cross-stick-snares-off", "snareoff_crossstick", None, 88),
    ("snare", "buzz-snares-off", "snareoff_buzz", None, 93),
    ("snare", "flam-snares-off", "snareoff_flam", None, 95),
    ("snare", "roll-snares-off", "snareoff_roll", None, 96),
    ("tom1", "center", "htom_center", None, 48),
    ("tom1", "off-center", "htom_offcenter", None, 50),
    ("floor", "center", "ltom_center", None, 41),
    ("floor", "off-center", "ltom_offcenter", None, 43),
    ("floor", "rimshot", "ltom_rimshot", None, 45),
    ("floor", "cross-stick", "ltom_crossstick", None, 47),
    ("floor", "hand-muted", "ltom_muted", None, 89),
    ("floor", "half-hand-muted", "ltom_halfopen", None, 91),
    ("hihat", "closed", "hh_closed", 0.0, 42),
    ("hihat", "pedal", "hh_pedal", 0.0, 44),
    ("hihat", "half-open", "hh_half", 0.5, 90),
    ("hihat", "three-quarter-open", "hh_34", 0.75, 94),
    ("hihat", "open", "hh_open", 1.0, 46),
    ("hihat", "splash", "hh_splash", 0.0, 92),
    ("crash1", "hit", "crash_crash", None, 49),
    ("crash1", "sizzle", "crash_sizzle", None, 57),
    ("ride", "hit", "ride_ride", None, 51),
    ("ride", "bell", "ride_bell", None, 53),
    ("flat-ride", "hit", "flatride_ride", None, 59),
    ("flat-ride", "crash", "flatride_crash", None, 55),
]

# roll: dinâmica por CC1 com crossfade na fonte (xfin/xfout); camadas de
# velocity pelos limites onde cada vl está "cheio" no crossfade.
ROLL_LAYERS = [(1, 25), (26, 51), (52, 76), (77, 102), (103, 127)]


def parse_map(mic, base):
    """Regiões do mapa de um mic: lista de dicts (sample rel à raiz, vel, seq)."""
    path = SRC / f"Programs/mappings/{mic}/{base}_map.sfz"
    regions = []
    for block in re.split(r"<region>", path.read_text(errors="replace"))[1:]:
        kv = dict(re.findall(r"(\w+)=(\S+)", block))
        if "sample" not in kv or kv["sample"].startswith("*"):
            continue
        # sample=../Samples/<mic>/... relativo a Programs/
        rel = kv["sample"].replace("\\", "/")
        assert rel.startswith("../Samples/"), f"sample inesperado {rel} em {path}"
        regions.append({
            "sample_rel": rel[3:],
            "vel_min": int(kv.get("lovel", 1)),
            "vel_max": int(kv.get("hivel", 127)),
            "seq_length": int(kv.get("seq_length", 1)),
            "seq_position": int(kv.get("seq_position", 1)),
        })
    return regions


def main():
    # licença reconfirmada antes (build_pack também confere)
    lic = (SRC / "LICENSE").read_text(errors="replace")
    if "CC0 1.0 Universal" not in lic:
        sys.exit("ERRO: LICENSE baixado não é CC0 1.0 Universal — parar/reportar")

    pieces_map = {}
    used_samples = set()
    for piece_id, art_id, base, openness, key in ARTICULATIONS:
        # mapa de referência (oh) define camadas/RR; os 6 mics têm regiões
        # idênticas (verificado na inspeção; reconferido aqui por contagem e
        # por sufixo de arquivo)
        ref = parse_map("oh", base)
        per_mic = {}
        for mic in MICS:
            regs = parse_map(mic, base)
            assert len(regs) == len(ref), f"{base}: {mic} {len(regs)} != oh {len(ref)}"
            per_mic[mic] = regs
        layers = {}
        for idx, r in enumerate(ref):
            if base.endswith("_roll"):
                vl = idx + 1
                assert vl <= len(ROLL_LAYERS), f"{base}: roll vl{vl} sem camada"
                vmin, vmax = ROLL_LAYERS[vl - 1]
            else:
                vmin, vmax = r["vel_min"], r["vel_max"]
            # stems: mesmo take nos 6 mics (sufixo idêntico, só muda o mic)
            suffix = Path(r["sample_rel"]).name.split("_", 1)[1]
            plan = []
            for mic in MICS:
                mr = per_mic[mic][idx]
                msuffix = Path(mr["sample_rel"]).name.split("_", 1)[1]
                assert msuffix == suffix, f"{base}[{idx}] {mic}: {msuffix} != {suffix}"
                assert (mr["vel_min"], mr["vel_max"], mr["seq_position"]) == \
                    (r["vel_min"], r["vel_max"], r["seq_position"]), \
                    f"{base}[{idx}] {mic}: vel/seq diverge do oh"
                src = SRC / mr["sample_rel"]
                if not src.exists():
                    sys.exit(f"stem faltando: {src}")
                used_samples.add(mr["sample_rel"])
                role, name, bus = stem_role_name_bus(mic, piece_id)
                entry = {"role": role, "name": name, "srcs": [src]}
                if bus:
                    entry["bus"] = bus
                plan.append(entry)
            m = re.search(r"_vl(\d+)(?:_rr(\d+))?\.", suffix)
            take = {"stems_plan": plan,
                    "source_map": f"Programs/mappings/*/{base}_map.sfz",
                    "source_suffix": suffix}
            if m:
                take["source_vl"] = int(m.group(1))
                if m.group(2):
                    take["source_rr"] = int(m.group(2))
            layers.setdefault((vmin, vmax), []).append(
                (r["seq_position"], take))
        expect = 1
        art_layers = []
        for (vmin, vmax), takes in sorted(layers.items()):
            assert vmin == expect, f"{base}: buraco velocity {vmin} != {expect}"
            expect = vmax + 1
            art_layers.append({"vel_min": vmin, "vel_max": vmax,
                               "takes": [t for _, t in sorted(takes)]})
        assert expect == 128, f"{base}: termina em {expect - 1}"
        art = {"id": art_id, "source": f"{base}_map.sfz", "source_key": key,
               "gain_db": 0.0, "layers": art_layers}
        if openness is not None:
            art["openness"] = openness
        if art_id.endswith("snares-off"):
            art["snares_off"] = True
        if base.endswith("_roll"):
            art["source_note"] = ("continuous roll: dynamics by CC1 crossfade "
                                  "in the source; velocity layers here follow "
                                  "the CC1 crossfade limits; loop points of "
                                  "the source WAV are not carried into FLAC")
        pieces_map.setdefault(piece_id, []).append(art)

    # completude: todos os samples de kit baixados usados exatamente 1x?
    on_disk = {str(p.relative_to(SRC)) for p in (SRC / "Samples").rglob("*.*")}
    unused = sorted(on_disk - used_samples)
    print(f"samples usados {len(used_samples)} de {len(on_disk)} em disco; "
          f"não usados: {len(unused)}")
    for u in unused[:20]:
        print("  não usado:", u)

    pieces, slots = [], []
    for piece_id, cfg in PIECES.items():
        piece = {"id": piece_id, "family": cfg["family"], "label": cfg["label"],
                 "diameter_in": None, "depth_in": None,
                 "finish_id": "jazz-virtuosity-house-kit", "gain_db": 0.0,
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
    attribution = ("Jazz Kit samples: Virtuosity Drums by Versilian Studios LLC "
                   "and Karoryfer Lecolds, performed by Austin McMahon (CC0).")
    exclusions = [
        {"item": "auxiliary percussion (Full Kit, VSCO 2/Karoryfer)",
         "reason": "fora do pack por decisão do inventário §5; opção p/ Gabriel "
                   "como peças avulsas de percussão"},
        {"item": "epic layers (transpose -12)",
         "reason": "efeito da fonte (CC113), não posição de microfone"},
        {"item": "kick dampen (CC71 filter), tune CCs, hi-hat silences",
         "reason": "controles/mute groups do SFZ, sem samples próprios"},
        {"item": "snare roll_end (release)",
         "reason": "reutiliza samples center vl4/8/12/16/20/24 por faixa de CC1; "
                   "sem samples novos"},
        {"item": "snare rimshot snares-off",
         "reason": "não gravado; a fonte reutiliza stickshot2 snares-off na key 40 "
                   "com snares off"},
    ]
    spec = {
        "kit_id": "jazz-kit", "kit_name": "Jazz Kit", "source_root": SRC,
        "license_file": SRC / "LICENSE",
        "license_must_contain": ["CC0 1.0 Universal"],
        "mic_layout": "kick+snare-close+overhead+mid+room+vintage+bleed",
        "extra_kit_fields": {
            "mic_positions": [
                {"name": "kick", "role": "close/bleed", "source_dir": "Samples/kickmic",
                 "mic": "Blue Hummingbird (kick)"},
                {"name": "snare", "role": "close/bleed", "source_dir": "Samples/snaremic",
                 "mic": "Shure 545SD (snare)"},
                {"name": "overhead", "role": "overhead", "source_dir": "Samples/oh",
                 "mic": "Blue Hummingbirds (stereo)"},
                {"name": "mid", "role": "extra", "bus": "mid", "source_dir": "Samples/mid",
                 "mic": "Samar VL-373A stereo ribbon"},
                {"name": "room", "role": "room", "source_dir": "Samples/room",
                 "mic": "sE RN17 pair, NOS (stereo)"},
                {"name": "vintage", "role": "extra", "bus": "vintage",
                 "source_dir": "Samples/lofi",
                 "mic": "Shure Hercules (1950s, lo-fi, mono)"},
            ],
            "source_defaults": ("Full Kit defaults: kick/snare/overhead on, bleed "
                                "All (CC102/CC104=127); mid/room/vintage OFF "
                                "(set_cc107/109/111=0). Pack calibration enables "
                                "mid/room/vintage at low gain_db; see report."),
            "unused_source_samples": unused,
        },
        "source": {
            "name": "Virtuosity Drums (Versilian Studios LLC and Karoryfer Lecolds, "
                    "performed by Austin McMahon)",
            "url": "https://github.com/sfzinstruments/virtuosity_drums",
            "commit": COMMIT, "license_spdx": "CC0-1.0",
            "attribution": attribution,
            "modifications": (
                "Reorganized into OpenDrums pack format; the six microphone "
                "positions are kept as separate stems (kick/snare close or bleed, "
                "overhead, mid, room, vintage); FLAC stems copied bit-exact, "
                "snare roll WAV stems converted to FLAC losslessly (loop points "
                "not carried over). Auxiliary percussion, epic transpose layers, "
                "kick dampen/tune controls, hi-hat silence mute groups and the "
                "roll release mapping (which reuses center samples) are omitted; "
                "snare rimshot with snares off was not recorded (the source "
                "reuses stickshot-alt snares-off). No normalization, EQ, "
                "compression, trimming or resampling applied."),
            "exclusions": exclusions,
        },
        "slots": slots, "empty_slots": empty, "pieces": pieces,
        "notice_text": (
            "Jazz Kit — OpenDrums pack\n" + "=" * 60 + f"\n\n{attribution}\n\n"
            "Source: https://github.com/sfzinstruments/virtuosity_drums "
            f"(commit {COMMIT})\n"
            "License: CC0-1.0 — full text in LICENSE.txt. Attribution above is "
            "a courtesy credit; CC0 does not require it.\n\n"
            "Modifications made for OpenDrums: samples reorganized into the "
            "OpenDrums pack format (kit.json + one FLAC per microphone stem); "
            "the six microphone positions of the source are preserved as "
            "separate stems (kick close, snare close, overhead, mid, room and "
            "vintage, with the kick/snare microphones also carrying bleed of "
            "the other pieces). FLAC stems are copied bit-exact; the snare "
            "roll stems, WAV in the source, were converted to FLAC losslessly "
            "(their loop points are not carried over). The auxiliary "
            "percussion of the Full Kit program, the epic transpose layers, "
            "kick dampen/tune controls, hi-hat silence mute groups and the "
            "roll release mapping (which reuses center samples) were omitted. "
            "No normalization, equalization, compression, trimming or "
            "resampling was applied.\n"),
    }
    json.dump({"unused": unused, "exclusions": exclusions},
              open(Path(__file__).parent / "jazz-exclusoes.json", "w"),
              indent=1, ensure_ascii=False)
    build_pack(spec, ROOT / "packs/jazz-kit",
               Path(__file__).parent / ".medicoes-jazz.json")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "sem-bleed":
        make_sem_bleed(ROOT / "packs/jazz-kit", ROOT / "packs/jazz-kit-sem-bleed")
    else:
        main()
