#!/usr/bin/env python3
"""Luzia — The Hat With The Phat (Karoryfer CC0) -> pack biblioteca.

Autorização Gabriel 28/12/2026 18:06 -03. Fonte: fontes/
hat-with-the-phat-src (tarball commit afa76f2 do repo oficial, release
CC0; pacote antigo GPL não baixado). Chimbal 20" peça trocável:
6 aberturas × bow/edge/bell + chik/splash/clutch drop/raise/pedal
return. Choke hierárquico da fonte (mute_groups.sfz) registrado por
articulação (choke_level/muted_by). Conjunto pitch-shifted "down"
incluído como peça-variação nomeada hihat-20-down; tamanho com/sem
medido no relatório p/ Gabriel decidir enxuto × completo.
Stem único close estéreo (fonte é par estéreo; sem overhead inventado).
Sem normalização/EQ/resample/trim; WAV 24-bit -> FLAC nativo.
Sem bleed -> sem variante -sem-bleed.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import packlib
from converter_frankensnare import layers_from_mapping
import converter_frankensnare as cf

ROOT = Path.home() / "workspace/opendrums"
SRC = (ROOT / "fontes/hat-with-the-phat-src").resolve()  # CI: ROOT e symlink
COMMIT = "afa76f2c9c88e2e27d72a0c2216b1eae3c47b835"
cf.SRC = SRC  # layers_from_mapping lê da fonte do Hat

OPENNESS = [("squash", 0.0, 0), ("xtight", 0.08, 1), ("closed", 0.2, 2),
            ("loose", 0.45, 3), ("sizz", 0.7, 4), ("open", 1.0, 5)]
# muted_by resumido de mute_groups.sfz (hierarquia da fonte)
MUTED_BY = {
    0: ["chik", "clutch-drop", "splash"],
    1: ["squash", "chik", "clutch-drop", "splash"],
    2: ["xtight", "squash", "chik", "clutch-drop", "splash"],
    3: ["closed", "xtight", "squash", "chik", "clutch-drop", "splash"],
    4: ["loose", "closed", "xtight", "squash", "chik", "clutch-drop", "splash"],
    5: ["sizz", "loose", "closed", "xtight", "squash", "chik",
        "clutch-drop", "splash"],
}


def articulations(suffix):
    arts = []
    for opening, openness, level in OPENNESS:
        for hit in ("bow", "edge", "bell"):
            arts.append({
                "id": f"{opening}-{hit}",
                "source_mapping": f"hat_20_{opening}_{hit}_{suffix}",
                "openness": openness, "choke_level": level,
                "muted_by": MUTED_BY[level],
                "layers": layers_from_mapping(
                    f"hat_20_{opening}_{hit}_map", [""]) if suffix == "map"
                else layers_down(f"hat_20_{opening}_{hit}")})
    for art_id, base in [("chik", "hat_20_chik"), ("splash", "hat_20_splash"),
                         ("clutch-drop", "hat_20_drop"),
                         ("clutch-raise", "hat_20_raise"),
                         ("pedal-return", "hat_20_return")]:
        arts.append({
            "id": art_id, "source_mapping": f"{base}_{suffix}",
            "openness": 0.0 if art_id in ("chik", "clutch-drop") else None,
            "choke_level": None,
            "muted_by": ["splash"] if art_id == "splash" else [],
            "layers": layers_from_mapping(base + "_map", [""])
            if suffix == "map"
            else layers_down(base)})
    for a in arts:
        if a["openness"] is None:
            del a["openness"]
    return arts


def layers_down(base):
    """Mapping *_down.sfz (mesma estrutura, samples *_down.wav)."""
    # layers_from_mapping monta <base>_<mic>.sfz; com mic='down' lê
    # <base>_down.sfz e o stem vira close/down — renomeia p/ close
    layers = layers_from_mapping(base, ["down"])
    for layer in layers:
        for take in layer["takes"]:
            for s in take["stems"]:
                s["name"] = "close"
    return layers


def main():
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    license_text = (SRC / "LICENSE").read_text(errors="replace")
    assert "CC0 1.0 Universal" in license_text
    pieces = []
    for pid, label, suffix in [
            ("hihat-20", "Chimbal 20\" (dois rides)", "map"),
            ("hihat-20-down", "Chimbal 20\" down (pitch-shift -8va, variação)",
             "down")]:
        pieces.append({
            "id": pid, "family": "hihat", "label": label,
            "diameter_in": 20, "depth_in": None,
            "finish_id": "hat-with-the-phat", "gain_db": 0.0,
            "close_mics_source": ["close"], "slot": None, "strip": None,
            "choke_group": 1, "articulations": articulations(suffix)})
    attribution = ("Hi-hat library samples: The Hat With The Phat by "
                   "Karoryfer Samples (CC0).")
    cfg = {
        "id": "hat-with-the-phat", "name": "The Hat With The Phat",
        "mic_layout": "imported",
        "library": {"type": "hihat", "suggested_slot": "hihat",
                    "variacao_down": "hihat-20-down"},
        "notes": {
            "autorizacao": "Gabriel autorizou processar a fonte sinalizada "
                           "em 2026-12-28 18:06 -03",
            "choke_hierarquico": "fechado corta aberto, nao o contrario; "
                                 "choke_level 0=squash..5=open, muted_by "
                                 "por articulacao (mute_groups.sfz)",
            "down": "conjunto pitch-shifted oitava abaixo incluido como "
                    "peca-variacao; tamanho com/sem no relatorio p/ "
                    "Gabriel decidir enxuto x completo",
            "openness": "proposta de calibracao, nao dado da fonte",
        },
        "source": {
            "name": "The Hat With The Phat by Karoryfer Samples",
            "url": "https://github.com/sfzinstruments/Karoryfer.TheHatWithThePhat",
            "commit": COMMIT, "license_spdx": "CC0-1.0",
            "attribution": attribution,
            "modifications": (
                "Reorganized into OpenDrums pack format (one stereo FLAC "
                "close stem per take, as recorded). The pitch-shifted "
                "'down' set is included as a named variation piece. No "
                "normalization, EQ, compression, trimming or resampling "
                "applied.")},
        "license_text": license_text,
        "notice": (
            "The Hat With The Phat — OpenDrums pack\n" + "=" * 60 + "\n\n"
            + attribution + "\n\n"
            f"Source: https://github.com/sfzinstruments/"
            f"Karoryfer.TheHatWithThePhat (commit {COMMIT})\n"
            "License: CC0-1.0 — full text in LICENSE.txt.\n\n"
            "Modifications made for OpenDrums: samples reorganized into "
            "the OpenDrums pack format (kit.json + one FLAC per take). "
            "No normalization, equalization, compression, trimming or "
            "resampling was applied.\n"),
    }
    out = ROOT / "packs/hat-with-the-phat"
    kit, report = packlib.write_pack(cfg, pieces, out, jobs=jobs)
    report["source_commit"] = COMMIT
    report["tarball_bytes"] = (ROOT / "fontes/hat-with-the-phat.tar.gz").stat().st_size
    # tamanho com/sem down (bytes de stems por peça)
    by_piece = {}
    for piece in kit["pieces"]:
        by_piece[piece["id"]] = sum(
            s["bytes"] for a in piece["articulations"]
            for l in a["layers"] for t in l["takes"] for s in t["stems"])
    report["stem_bytes_por_peca"] = by_piece
    main_art = {p["id"]: "closed-bow" for p in pieces}
    cal = packlib.calibrate(out, kit, main_art)
    report["calibration"] = cal
    packlib.finalize(out, kit, report)
    (ROOT / "conversao/kits/luzia/hat-calibracao.json").write_text(
        json.dumps(cal, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
