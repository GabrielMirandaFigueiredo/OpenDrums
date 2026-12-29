#!/usr/bin/env python3
"""Luzia — Frankensnare (Karoryfer CC0) -> pack biblioteca de caixas.

Autorização Gabriel 28/12/2026 18:06 -03 p/ processar fonte sinalizada
na verificação de risco. Fonte: fontes/frankensnare-src (tarball do
commit 9151c2d do repo oficial; LICENSE CC0 confirmado).
17 itens como peças trocáveis (nome/tamanho reais; sympathy sem tamanho
confirmado no SFZ = null registrado) + extras claps/chiks/tambourine.
Mics top/bottom (close mono) + overhead (estéreo) conforme SFZ;
sympathy com mics nomeados da fonte (btm/clst/in/oh/out/snom/room).
Camadas/RR do SFZ (lovel/hivel/seq_position). Camadas de layering do
SFZ (transpose ±12, filtros, width) NÃO são samples: ignoradas e
registradas. Sem normalização/EQ/resample/trim; FLAC nativo 16-bit.
Sem bleed (só mics da própria peça) -> sem variante -sem-bleed.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import packlib
from sfz_reader import parse_sfz

ROOT = Path.home() / "workspace/opendrums"
SRC = (ROOT / "fontes/frankensnare-src").resolve()  # CI: ROOT e symlink
COMMIT = "9151c2d79fcbb73c65d63f78918d4ba7abc91a81"

# peça -> (label, diâmetro, profundidade, [(articulação, base_mapping)])
# base_mapping: Programs/mappings/<base>_<mic>.sfz, mic em top/btm/oh
# (sympathy/extras tratados à parte)
PIECES = [
    ("ash-10x6", "Caixa ash 10\"×6\"", 10, 6,
     [("hit", "10_basic"), ("sidestick", "10_basic_ss"), ("brush", "10_brush")]),
    ("steel-12x5", "Caixa steel 12\"×5\"", 12, 5,
     [("hit", "12_basic"), ("sidestick", "12_basic_ss")]),
    ("maple-14x5", "Caixa maple 14\"×5\"", 14, 5,
     [("hit", "14d_basic"), ("sidestick", "14d_basic_ss"),
      ("brush", "14d_brush"), ("stir-1", "14d_stir1"), ("stir-2", "14d_stir2"),
      ("stir-3", "14d_stir3"), ("stir-4", "14d_stir4")]),
    ("maple-14x65", "Caixa maple 14\"×6,5\"", 14, 6.5,
     [("hit", "14p_basic"), ("sidestick", "14p_basic_ss"),
      ("muted", "14p_muted")]),
    ("aluminum-14x8", "Caixa aluminum 14\"×8\"", 14, 8,
     [("hit", "14a_basic"), ("sidestick", "14a_basic_ss"),
      ("rimshot", "14a_rims")]),
    ("birch-14x8", "Caixa birch 14\"×8\"", 14, 8,
     [("hit", "14s_basic"), ("sidestick", "14s_basic_ss")]),
    ("birch-prep-18x16", "Tom birch preparado 18\"×16\"", 18, 16,
     [("prepared", "18_prep")]),
    ("poplar-20x6", "Caixa poplar 20\"×6\"", 20, 6,
     [("hit", "20_basic"), ("sidestick", "20_basic_ss"),
      ("brush", "20_brush"), ("stir-1", "20_stir1"), ("stir-2", "20_stir2"),
      ("stir-3", "20_stir3"), ("stir-4", "20_stir4"),
      ("prepared", "20_prep"), ("prepared-sidestick", "20_prep_ss")]),
    ("birch-13x9", "Caixa birch 13\"×9\"", 13, 9,
     [("hit", "13b_basic"), ("sidestick", "13b_ss"),
      ("rimshot", "13b_rimshot"), ("tambourine-top", "13b_tamb")]),
    ("mystery-14x5", "Caixa mystery wood 14\"×5\"", 14, 5,
     [("hit", "14t"), ("sidestick", "14t_ss")]),
    ("sapele-16x7", "Caixa sapele 16\"×7\"", 16, 7,
     [("hit", "16_basic"), ("sidestick", "16_ss")]),
    ("alder-20x12", "Caixa alder 20\"×12\"", 20, 12,
     [("hit", "20m_basic"), ("sidestick", "20m_ss"), ("tight", "20m_tight")]),
    ("mahogany-22x5", "Caixa mahogany 22\"×5\"", 22, 5,
     [("hit", "22_basic"), ("sidestick", "22_ss"), ("brush", "22_brush"),
      ("prepared-spring", "22_spring")]),
    ("birch-prep-22x14", "Bumbo birch preparado 22\"×14\"", 22, 14,
     [("prepared", "22_prep")]),
    ("ziggurat", "Ziggurat (3 tambores)", None, None,
     [("level-1", "ziggurat_lev1"), ("level-2", "ziggurat_lev2")]),
]
SYMPATHY = [
    ("sympathy-80s", "Sympathy snare 80s", "symp_80s",
     ["btm", "clst", "in", "oh", "out", "snom"]),
    ("sympathy-60s", "Sympathy snare 60s", "symp_60s",
     ["btm", "clst", "in", "oh", "out", "room", "snom"]),
]
EXTRAS = [
    ("claps", "Palmas (extras)", [("person-1", "claps_person1"),
     ("person-2", "claps_person2"), ("person-3", "claps_person3"),
     ("stack", "claps_stack")]),
    ("guitar-chiks", "Guitar chiks (extras)", [("acoustic", "chiks_ac"),
     ("electric", "chiks_el")]),
    ("tambourine", "Tambourine (extra)", [("hit", "tamb")]),
]
MIC_ROLE = {"top": ("close", "snare-top"), "btm": ("close", "snare-bottom"),
            "oh": ("overhead", "overhead"), "room": ("room", "room")}


def layers_from_mapping(base, mics):
    """mics: lista de sufixos; devolve layers com stems por take."""
    per_mic = {}
    for mic in mics:
        path = SRC / "Programs/mappings" / f"{base}_{mic}.sfz" \
            if mic else SRC / "Programs/mappings" / f"{base}.sfz"
        regions = parse_sfz(path)
        layers = {}
        for r in regions:
            if "sample" not in r:
                continue
            layers.setdefault((r["lovel"], r["hivel"]), []).append(r)
        per_mic[mic] = {k: sorted(v, key=lambda r: r["seq_position"])
                        for k, v in layers.items()}
    keys = sorted(per_mic[mics[0]])
    for mic in mics:
        assert sorted(per_mic[mic]) == keys, (base, mic, "camadas divergem")
    out = []
    for (vmin, vmax) in keys:
        n = len(per_mic[mics[0]][(vmin, vmax)])
        takes = []
        for i in range(n):
            stems = []
            for mic in mics:
                r = per_mic[mic][(vmin, vmax)][i]
                sample = (SRC / "Programs" / r["sample"]).resolve()
                assert sample.exists(), sample
                role, name = MIC_ROLE.get(mic, ("close", mic or "close"))
                stems.append({"role": role, "name": name, "src": sample,
                              "channels_idx": None,
                              "source_files": [str(sample.relative_to(SRC))]})
            takes.append({"source_hit": Path(
                per_mic[mics[0]][(vmin, vmax)][i]["sample"]).name,
                "stems": stems})
        out.append({"vel_min": vmin, "vel_max": vmax, "takes": takes})
    # camadas SFZ podem não cobrir 1..127 (ex.: extras 1 camada): estende
    # as bordas p/ cobertura total, registrado no relatório
    if out[0]["vel_min"] != 1:
        out[0]["vel_min"] = 1
    if out[-1]["vel_max"] != 127:
        out[-1]["vel_max"] = 127
    for a, b in zip(out, out[1:]):
        if b["vel_min"] != a["vel_max"] + 1:
            b["vel_min"] = a["vel_max"] + 1
    return out


def main():
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    license_text = (SRC / "license").read_text(errors="replace")
    assert "CC0 1.0 Universal" in license_text
    pieces, main_art = [], {}
    for pid, label, diam, depth, arts in PIECES:
        pieces.append({
            "id": pid, "family": "snare", "label": label,
            "diameter_in": diam, "depth_in": depth,
            "finish_id": "frankensnare", "gain_db": 0.0,
            "close_mics_source": ["top", "btm"], "slot": None,
            "strip": None, "choke_group": 0,
            "articulations": [{"id": a, "source_mapping": b,
                               "layers": layers_from_mapping(b, ["top", "btm", "oh"])}
                              for a, b in arts]})
        main_art[pid] = arts[0][0]
    for pid, label, base, mics in SYMPATHY:
        pieces.append({
            "id": pid, "family": "snare", "label": label,
            "diameter_in": None, "depth_in": None,
            "finish_id": "frankensnare", "gain_db": 0.0,
            "close_mics_source": [m for m in mics if m not in ("oh", "room")],
            "slot": None, "strip": None, "choke_group": 0,
            "articulations": [{"id": "hit", "source_mapping": base,
                               "layers": layers_from_mapping(base, mics)}]})
        main_art[pid] = "hit"
    for pid, label, arts in EXTRAS:
        pieces.append({
            "id": pid, "family": "percussion", "label": label,
            "diameter_in": None, "depth_in": None,
            "finish_id": "frankensnare", "gain_db": 0.0,
            "close_mics_source": ["close"], "slot": None,
            "strip": None, "choke_group": 0,
            "articulations": [{"id": a, "source_mapping": b,
                               "layers": layers_from_mapping(b, [""])}
                              for a, b in arts]})
        main_art[pid] = arts[0][0]
    # ordena: sympathy entre poplar e birch-13x9 (ordem da fonte 16/17)
    order = [p[0] for p in PIECES[:8]] + ["sympathy-80s", "sympathy-60s"] + \
            [p[0] for p in PIECES[8:]] + [e[0] for e in EXTRAS]
    pieces.sort(key=lambda p: order.index(p["id"]))
    attribution = "Snare library samples: Frankensnare by Karoryfer Samples (CC0)."
    cfg = {
        "id": "frankensnare", "name": "Frankensnare",
        "mic_layout": "imported",
        "library": {"type": "snare", "suggested_slot": "snare",
                    "pieces_trocaveis": 17, "extras": ["claps", "guitar-chiks",
                                                       "tambourine"]},
        "notes": {
            "autorizacao": "Gabriel autorizou processar a fonte sinalizada "
                           "em 2026-12-28 18:06 -03",
            "sympathy_tamanho": "nao confirmado no SFZ (inventario cita "
                                "20x20 e 22x16 sem mapear 60s/80s)",
            "layering_sfz_ignorado": "transpose +-12/filtros/width do SFZ "
                                     "sao performance, nao samples",
            "top_btm_trocados": "programas 12/23/24: CC de bottom controla "
                                "arquivos top e vice-versa; stem nomeado "
                                "pela pasta da fonte",
        },
        "source": {
            "name": "Frankensnare by Karoryfer Samples",
            "url": "https://github.com/sfzinstruments/karoryfer.frankensnare",
            "commit": COMMIT, "license_spdx": "CC0-1.0",
            "attribution": attribution,
            "modifications": (
                "Reorganized into OpenDrums pack format (one FLAC per "
                "microphone stem; top/bottom close, overhead, and named "
                "sympathy microphones as in the source SFZ). SFZ layering "
                "performance controls (transpose/filter/width copies) not "
                "converted. Shorter stir microphone stems padded with "
                "silence at the end to align takes (no trimming). No "
                "normalization, EQ, compression, trimming or resampling "
                "applied.")},
        "license_text": license_text,
        "notice": (
            "Frankensnare — OpenDrums pack\n" + "=" * 60 + "\n\n"
            + attribution + "\n\n"
            f"Source: https://github.com/sfzinstruments/karoryfer.frankensnare"
            f" (commit {COMMIT})\n"
            "License: CC0-1.0 — full text in LICENSE.txt.\n\n"
            "Modifications made for OpenDrums: samples reorganized into "
            "the OpenDrums pack format (kit.json + one FLAC per microphone "
            "stem). No normalization, equalization, compression, trimming "
            "or resampling was applied.\n"),
    }
    # stir: durações divergem entre mics na fonte -> pad de silêncio no
    # fim dos stems curtos até o maior (alinhamento, sem trim/perda)
    n_pad = 0
    for piece in pieces:
        for art in piece["articulations"]:
            for layer in art["layers"]:
                for take in layer["takes"]:
                    frames = [packlib.probe_frames(s["src"])
                              for s in take["stems"]]
                    if len(set(frames)) > 1:
                        for s in take["stems"]:
                            s["pad_to_frames"] = max(frames)
                            n_pad += 1
    print(f"stems com pad de alinhamento: {n_pad}", flush=True)
    out = ROOT / "packs/frankensnare"
    kit, report = packlib.write_pack(cfg, pieces, out, jobs=jobs)
    report["source_commit"] = COMMIT
    report["tarball_bytes"] = (ROOT / "fontes/frankensnare.tar.gz").stat().st_size
    cal = packlib.calibrate(out, kit, main_art)
    report["calibration"] = cal
    packlib.finalize(out, kit, report)
    (ROOT / "conversao/kits/luzia/frankensnare-calibracao.json").write_text(
        json.dumps(cal, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
