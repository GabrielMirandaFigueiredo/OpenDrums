#!/usr/bin/env python3
"""Unruly Kit (Unruly Drums, Karoryfer CC0) -> packs/unruly-kit (+sem-bleed).
AUTORIZAÇÃO: fonte sinalizada na verificação de risco de execução e o
processamento parou; Gabriel foi informado de que processar pode executar
código e autorizou explicitamente em 28/12/2026 19:12 -03 ("Sim, autorizo
o Unruly também"). Nenhum código da fonte executado — só leitura de SFZ
texto e áudio com nossas ferramentas.

Mapeamento manual (sem tons reais; todo tambor é caixa):
- kick 20" de marcha c/ esteiras: hit-clean/dirty/dirtiest (estados de
  esteira da fonte) + rimclick ponta/shank; stems close out + close in +
  overhead estéreo (oh). Rimclick: close cl + overhead.
- snare 14" principal: centro/borda/rimshot/sidestick/rimclick/brush
  (centro/dig/rimshot)/stir 1-4/flutter + tom-clean/tom-dirty (esteira
  desligada; sem mic bottom nessas folhas). Stems top+bottom+overhead
  (ohl/ohr). Identidade caixa preservada nos metadados.
- tom-high = caixa 13" (convertida de tom): articulação tom
  (tom-clean/dirty) como principal + todas as de caixa preservadas.
- floor = caixa 22": tom-clean/dirty (+edge) principal + articulações
  de caixa (sem rimshot na fonte; brush tem edge).
- hihat 14": 6 aberturas x ponta/shank/brush + foot-chik/splash/return;
  close + overhead (ohl/ohr). Folhas *_oh_map do chimbal apontam p/
  Samples/h14/oh inexistente e não são usadas pelos programas da fonte
  (que usam ohl/ohr) — ignoradas, registrado. muteg = grupos de mute em
  silêncio (*silence), sem áudio — hierarquia de choke registrada.
- crash1 16": edge/bow/brush/choke; ride 20": bow/bell/edge/brush/choke.
  Close + overhead estéreo. São também a proposta de pratos do Vintage.
- woodblock (hi/lo): peça sem slot, registrada p/ biblioteca de
  percussão sem duplicar sample. Ruídos incidentais (ns) idem, sem slot.
Sem bleed/room na fonte (close+overhead por peça; overhead capta o kit):
variante sem-bleed = mesmo conteúdo, hardlinks locais declarados.
Sem normalização/EQ/resample/trim; nativo 44,1 kHz."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from packlib import write_pack, make_sem_bleed  # noqa: E402
from sfz_parse import parse_sfz  # noqa: E402

ROOT = Path.home() / "workspace/opendrums"
SRC = ROOT / "fontes/unruly-drums"
MAP = SRC / "Programs/mappings"
AUTH = ("Fonte sinalizada na verificacao de risco de execucao e o "
        "processamento parou; Gabriel foi informado de que processar pode "
        "executar codigo e autorizou explicitamente em 28/12/2026 19:12 "
        "-03 ('Sim, autorizo o Unruly tambem'). Conversao retomada sob "
        "essa autorizacao; nenhum codigo da fonte executado.")

# tipo de stems: [(role, name, [mics-folha], source_mic)]
STEM_TYPES = {
    "snare": [("close", "top", ["top"], "top"), ("close", "bottom", ["btm"], "bottom"),
              ("overhead", "overhead", ["ohl", "ohr"], "ohl (L) + ohr (R)")],
    "snare_tom": [("close", "top", ["top"], "top"),
                  ("overhead", "overhead", ["ohl", "ohr"], "ohl (L) + ohr (R)")],
    "kick": [("close", "out", ["out"], "kick out"), ("close", "in", ["in"], "kick in"),
             ("overhead", "overhead", ["oh"], "oh (estereo)")],
    "cl_oh": [("close", "close", ["cl"], "close"),
              ("overhead", "overhead", ["oh"], "oh (estereo)")],
    "hat": [("close", "close", ["cl"], "close"),
            ("overhead", "overhead", ["ohl", "ohr"], "ohl (L) + ohr (R)")],
}


def snare_arts(code, tom_main=False, rimshot=True, brush_edge=False):
    """Articulações de uma caixa (code s13/s14/s22)."""
    arts = []
    if tom_main:
        arts += [("tom-clean", f"{code}_tom_clean", "snare_tom", None),
                 ("tom-dirty", f"{code}_tom_dirty", "snare_tom", None)]
        if code == "s22":
            arts += [("tom-clean-edge", "s22_tom_clean_edge", "snare_tom", None),
                     ("tom-dirty-edge", "s22_tom_dirty_edge", "snare_tom", None)]
    arts += [("center", f"{code}_center", "snare", None),
             ("edge", f"{code}_edge", "snare", None)]
    if rimshot:
        arts.append(("rimshot", f"{code}_rimshot", "snare", None))
    arts += [("sidestick", f"{code}_sstick", "snare", None),
             ("rimclick-tip", f"{code}_rctip", "snare", None),
             ("rimclick-shank", f"{code}_rcshank", "snare", None),
             ("brush-center", f"{code}_b_center", "snare", None),
             ("brush-dig", f"{code}_b_dig", "snare", None)]
    if rimshot:
        arts.append(("brush-rimshot", f"{code}_b_rimshot", "snare", None))
    if brush_edge:
        arts.append(("brush-edge", f"{code}_b_edge", "snare", None))
    arts += [(f"stir-{i}", f"{code}_stir_{i}", "snare", None) for i in (1, 2, 3, 4)]
    arts.append(("flutter", f"{code}_flutter", "snare", None))
    if not tom_main:
        arts += [("tom-clean", f"{code}_tom_clean", "snare_tom", None),
                 ("tom-dirty", f"{code}_tom_dirty", "snare_tom", None)]
    return arts


OPENINGS = [("tightly-closed", "tight", 0.0), ("closed", "closed", 0.15),
            ("loosely-closed", "loose", 0.35), ("quarter-open", "quarter", 0.55),
            ("half-open", "half", 0.75), ("open", "open", 1.0)]
HAT_ARTS = ([(f"{name}-tip", f"h14_{src}_tip", "hat", op) for name, src, op in OPENINGS]
            + [(f"{name}-shank", f"h14_{src}_shank", "hat", op) for name, src, op in OPENINGS]
            + [(f"{name}-brush", f"h14_{src}_brush", "hat", op) for name, src, op in OPENINGS]
            + [("foot-chik", "h14_footchik", "hat", 0.0),
               ("foot-splash", "h14_footsplash", "hat", 1.0),
               ("pedal-return", "h14_return", "hat", 0.0)])

# id, family, label, diameter, slot(id,strip,choke)|None, dir, arts, extra
PIECES = [
    ("kick", "kick", 'Bumbo de marcha 20" com esteiras', 20, ("kick", 0, 0), "k20",
     [("hit-clean", "k20_clean", "kick", None), ("hit-dirty", "k20_dirty", "kick", None),
      ("hit-dirtiest", "k20_dirtiest", "kick", None),
      ("rimclick-tip", "k20_rctip", "cl_oh", None),
      ("rimclick-shank", "k20_rcshank", "cl_oh", None)],
     {"source_identity": "bumbo de marcha 20in com duas esteiras de microcaixa",
      "snare_wire_states": "hit-clean/dirty/dirtiest = estados de esteira da fonte"}),
    ("snare", "snare", 'Caixa 14"', 14, ("snare", 1, 0), "s14",
     snare_arts("s14"),
     {"source_identity": "caixa 14in (principal do kit)",
      "tom_note": "tom-clean/tom-dirty = esteira desligada (tom medio na "
                  "articulacao tom, sem slot proprio)"}),
    ("tom-high", "tom", 'Tom agudo — caixa 13"', 13, ("tom1", 2, 0), "s13",
     snare_arts("s13", tom_main=True),
     {"source_identity": "caixa 13in convertida de tom, mapeada como tom agudo",
      "snare_identity_preserved": True}),
    ("floor", "tom", 'Surdo — caixa 22"', 22, ("floor", 5, 0), "s22",
     snare_arts("s22", tom_main=True, rimshot=False, brush_edge=True),
     {"source_identity": "caixa 22in construida p/ amostragem, mapeada como surdo",
      "snare_identity_preserved": True}),
    ("hihat", "hihat", 'Chimbal 14"', 14, ("hihat", 6, 1), "h14", HAT_ARTS,
     {"choke_hierarchy_source": "mute groups da fonte (muteg, *silence): "
      "fechado/chik/splash cortam abertos em hierarquia; reproduzir no motor"}),
    ("crash1", "crash", 'Crash 16"', 16, ("crash1", 7, 2), "c16",
     [("edge", "c16_edge", "cl_oh", None), ("bow", "c16_bow", "cl_oh", None),
      ("brush", "c16_brush", "cl_oh", None), ("choke", "c16_choke", "cl_oh", None)],
     {"vintage_proposal": "crash 16in proposto p/ Vintage Kit (edge/bow/brush/choke, close+overhead)"}),
    ("ride", "ride", 'Ride 20"', 20, ("ride", 9, 4), "r20",
     [("bow", "r20_bow", "cl_oh", None), ("bell", "r20_bell", "cl_oh", None),
      ("edge", "r20_edge", "cl_oh", None), ("brush", "r20_brush", "cl_oh", None),
      ("choke", "r20_choke", "cl_oh", None)],
     {"vintage_proposal": "ride 20in proposto p/ Vintage Kit (bow/bell/edge/brush/choke, close+overhead)"}),
    ("woodblock", "percussion", "Woodblock", None, None, "wb",
     [("hi", "wb_hi", "cl_oh", None), ("lo", "wb_lo", "cl_oh", None)],
     {"percussion_library": "woodblock hi/lo registrado p/ biblioteca de "
      "percussao; sample nao duplicado (referenciar este pack)"}),
    ("noises", "percussion", "Ruídos incidentais", None, None, "ns",
     [("kick-pedal-down", "kick_down", "cl_oh", None),
      ("kick-pedal-up", "kick_up", "cl_oh", None),
      ("kick-pedal-groan", "kick_groan", "cl_oh", None),
      ("hihat-pedal-down", "hh_pedal_down", "cl_oh", None),
      ("hihat-pedal-up", "hh_pedal_up", "cl_oh", None),
      ("stool-sit", "stool_sit", "cl_oh", None),
      ("stool-turn", "stool_turn", "cl_oh", None)],
     {"note": "ruidos incidentais da fonte (pedais/banco), sem slot"}),
]
MAIN = {"kick": "hit-dirty", "snare": "center", "tom-high": "tom-clean",
        "floor": "tom-clean", "hihat": "closed-tip", "crash1": "edge",
        "ride": "bow", "woodblock": "hi", "noises": "kick-pedal-down"}
TARGET = {"kick": -11.0, "snare": -10.5, "tom-high": -12.0, "floor": -11.0,
          "hihat": -16.0, "crash1": -12.5, "ride": -15.0, "woodblock": -14.0,
          "noises": -18.0}
PANS = {"kick": 0.0, "snare": -0.08, "tom-high": -0.25, "floor": 0.25,
        "hihat": -0.35, "crash1": -0.35, "ride": 0.35, "woodblock": 0.2,
        "noises": 0.0}
SNARE_OFFSETS = {"center": 1.0, "edge": -2.0, "rimshot": 3.0, "sidestick": -5.0,
                 "rimclick-tip": -7.0, "rimclick-shank": -6.0,
                 "brush-center": -5.0, "brush-dig": -3.0, "brush-rimshot": -1.0,
                 "brush-edge": -4.0, "stir-1": -9.0, "stir-2": -9.0,
                 "stir-3": -9.0, "stir-4": -9.0, "flutter": -7.0,
                 "tom-clean": 0.0, "tom-dirty": 0.5, "tom-clean-edge": -2.0,
                 "tom-dirty-edge": -1.5}
OFFSETS = {}
for pid, *_rest, arts, _x in [(p[0], p[6], p[7]) for p in PIECES]:
    pass
for p in PIECES:
    for aid, *_ in p[6]:
        if aid == MAIN[p[0]]:
            continue
        if p[0] in ("snare", "tom-high", "floor"):
            off = SNARE_OFFSETS[aid] - (1.0 if p[0] == "snare" else 0.0)
        elif p[0] == "kick":
            off = {"hit-clean": -1.0, "hit-dirtiest": 0.5,
                   "rimclick-tip": -10.0, "rimclick-shank": -9.0}[aid]
        elif p[0] == "hihat":
            base = {"tightly-closed": -2.0, "closed": 0.0, "loosely-closed": 0.5,
                    "quarter-open": 1.0, "half-open": 1.5, "open": 2.0}
            if aid == "foot-chik":
                off = -3.5
            elif aid == "foot-splash":
                off = -1.0
            elif aid == "pedal-return":
                off = -12.0
            else:
                opening, kind = aid.rsplit("-", 1)
                off = base[opening] + {"tip": 0.0, "shank": 2.0, "brush": -6.0}[kind]
        elif p[0] == "crash1":
            off = {"bow": -4.0, "brush": -8.0, "choke": -6.0}[aid]
        elif p[0] == "ride":
            off = {"bell": -2.0, "edge": 1.0, "brush": -8.0, "choke": -6.0}[aid]
        elif p[0] == "woodblock":
            off = {"lo": -1.0}[aid]
        else:
            off = -4.0
        OFFSETS[f"{p[0]}/{aid}"] = off


def parse_leaf(rel):
    regs = [r for r in parse_sfz(MAP / rel)["regions"]
            if "sample" in r and not r["sample"].startswith("*")]
    out = {}
    for r in regs:
        k = (int(r.get("lovel", 1)), int(r.get("hivel", 127)),
             int(r.get("seq_position", 1)))
        assert k not in out, f"{rel} duplicada {k}"
        path = (SRC / "Programs" / r["sample"].replace("\\", "/")).resolve()
        assert path.exists(), f"sample faltando {path} ({rel})"
        out[k] = path
    assert out, f"{rel} sem regiões"
    return out


def build():
    lic = (SRC / "LICENSE").read_text(errors="replace")
    assert "CC0 1.0 Universal" in lic, "LICENSE não confirma CC0 1.0 — parar"
    commit = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()
    pieces, used, summary = [], set(), []
    for pid, fam, label, diam, slot, sdir, arts_spec, extra in PIECES:
        arts = []
        for aid, prefix, stem_type, openness in arts_spec:
            stem_specs = []
            for role, name, mics, source_mic in STEM_TYPES[stem_type]:
                leaves = [(mic, parse_leaf(f"{sdir}/{prefix}_{mic}_map.sfz"))
                          for mic in mics]
                stem_specs.append((role, name, leaves, source_mic))
            keys = set(stem_specs[0][2][0][1])
            for role, name, leaves, _ in stem_specs:
                for mic, regs in leaves:
                    assert set(regs) == keys, \
                        f"{pid}/{aid} mic {mic} diverge camadas/RR"
            layers = {}
            for (lo, hi, seq) in sorted(keys):
                stems = []
                for role, name, leaves, source_mic in stem_specs:
                    srcs = [regs[(lo, hi, seq)] for _, regs in leaves]
                    for s in srcs:
                        used.add(str(s.relative_to(SRC.resolve())))
                    stems.append({"role": role, "name": name, "sources": srcs,
                                  "source_files_rel": [str(s.relative_to(SRC.resolve()))
                                                       for s in srcs],
                                  "source_mic": source_mic})
                layers.setdefault((lo, hi), []).append(
                    {"source_ref": f"seq{seq}", "stems": stems})
            expected = [{"role": r, "name": n} for r, n, _, _ in stem_specs]
            arts.append({"id": aid, "source_ref": f"mappings/{sdir}/{prefix}_*_map.sfz",
                         "openness": openness,
                         "extra": {"expected_stems": expected},
                         "layers": [{"vel_min": lo, "vel_max": hi, "takes": t}
                                    for (lo, hi), t in sorted(layers.items())]})
            summary.append({"piece": pid, "articulation": aid,
                            "layers": len(layers),
                            "takes": sum(len(v) for v in layers.values()),
                            "rr_per_layer": sorted({len(v) for v in layers.values()}),
                            "stems": [f"{r}:{n}" for r, n, _, _ in stem_specs]})
        pieces.append({"id": pid, "family": fam, "label": label,
                       "diameter_in": diam, "depth_in": None,
                       "finish_id": "unruly",
                       "close_mics_source": sorted({m for _, _, st, _ in arts_spec
                                                    for _, _, mics, _ in STEM_TYPES[st]
                                                    for m in mics}),
                       "slot": ({"id": slot[0], "family": fam, "strip": slot[1],
                                 "choke_group": slot[2]} if slot else None),
                       "extra": {"expected_stems": arts[0]["extra"]["expected_stems"],
                                 **extra},
                       "articulations": arts})
    all_samples = {str(p.relative_to(SRC)) for p in (SRC / "Samples").rglob("*")
                   if p.is_file()}
    unused = sorted(all_samples - used)
    attribution = "Unruly Kit samples: Unruly Drums by Karoryfer Samples (CC0)."
    cfg = {"id": "unruly-kit", "name": "Unruly Kit",
           "source": {"name": "Unruly Drums (Karoryfer Samples)",
                      "url": "https://github.com/sfzinstruments/karoryfer.unruly-drums",
                      "commit": commit, "license_spdx": "CC0-1.0",
                      "attribution": attribution,
                      "modifications": "Reorganized into OpenDrums pack format "
                      "(manual mapping; no real toms: 13in snare as high tom "
                      "and 22in snare as floor tom via their tom articulations, "
                      "snare identity preserved in metadata, 14in snare as main "
                      "snare with tom articulation; marching 20in kick snare-wire "
                      "states as articulations; stick/brush articulations kept; "
                      "woodblock and incidental noises as slotless pieces, "
                      "woodblock registered for the percussion library without "
                      "duplicating samples; overhead mono pairs joined lossless "
                      "stereo where the source has ohl/ohr). FLAC copied bit for "
                      "bit; stir/flutter WAV converted to FLAC lossless (PCM "
                      "verified). No normalization, EQ, compression, trimming or "
                      "resampling. No bleed/room stems in the source; none "
                      "invented. SFZ processing (tune/pan/align/deaden/punch/snap/"
                      "epic CCs, stir crossfade/length, envelopes, mute groups) "
                      "not baked; hi-hat mute-group hierarchy recorded in "
                      "metadata. Hi-hat *_oh_map leaves point to missing "
                      "Samples/h14/oh files and are unused by the source "
                      "programs; ignored."},
           "license_text": lic,
           "notice_text": f"Unruly Kit — OpenDrums pack\n{'=' * 60}\n\n{attribution}\n\n"
           f"Source: https://github.com/sfzinstruments/karoryfer.unruly-drums "
           f"(commit {commit})\nLicense: CC0-1.0 — full text in LICENSE.txt. "
           "Attribution is courtesy; CC0 does not require it.\n\n"
           "Modifications made for OpenDrums: samples reorganized into the "
           "OpenDrums pack format (kit.json + one FLAC per microphone stem; "
           "ohl/ohr mono overhead pairs joined into stereo overhead FLAC, "
           "lossless). The kit has no real toms: the 13-inch snare is mapped "
           "as high tom and the 22-inch snare as floor tom through their tom "
           "articulations, with snare identity preserved in metadata; the "
           "14-inch snare is the main snare. Woodblock is registered for the "
           "percussion library without duplicating samples. Stir/flutter WAV "
           "converted to FLAC lossless. No normalization, equalization, "
           "compression, trimming or resampling was applied.\n",
           "empty_slots": ["tom2", "tom3", "crash2", "splash", "china",
                           "cowbell", "tambourine"],
           "extra_kit": {"mic_layout": "close+overhead",
                         "authorization": AUTH,
                         "vintage_cymbal_proposal": {
                             "crash": "16in, articulations edge/bow/brush/choke, "
                                      "close+overhead stereo, piece crash1",
                             "ride": "20in, articulations bow/bell/edge/brush/"
                                     "choke, close+overhead stereo, piece ride",
                             "note": "proposta principal de pratos emprestados "
                                     "p/ Vintage Kit; registrar origem propria "
                                     "se Gabriel aprovar; nada embutido la"},
                         "percussion_registration": "woodblock hi/lo (piece "
                         "woodblock) p/ biblioteca de percussao, sem duplicar sample",
                         "empty_slot_note": "tom2 = articulacao tom da caixa 14in "
                         "(piece snare), sem slot proprio; sem tons reais na fonte"}}
    return cfg, pieces, summary, unused, commit


def main():
    cfg, pieces, summary, unused, commit = build()
    print(f"commit {commit}; peças {len(pieces)}; articulações {len(summary)}; "
          f"samples não usados {len(unused)}", flush=True)
    if unused:
        print("não usados:", unused[:20], flush=True)
    report = write_pack(cfg, pieces, ROOT / "packs/unruly-kit", jobs=2)
    cal_cfg = {"stem_gain_db": {"close": 0.0, "close:bottom": -5.0,
                                "close:in": -3.0, "overhead": -5.0},
               "optional_gain_db": -60.0, "pans": PANS,
               "main_articulation": MAIN, "target_peak_dbfs": TARGET,
               "art_offset_db": OFFSETS,
               "worst_case": [["kick", "hit-dirtiest"], ["snare", "rimshot"],
                              ["hihat", "open-shank"], ["floor", "tom-dirty"],
                              ["crash1", "edge"]]}
    cal_cfg_path = Path(__file__).with_name("calibracao-unruly-config.json")
    cal_cfg_path.write_text(json.dumps(cal_cfg, indent=1, ensure_ascii=False))
    subprocess.run([sys.executable, str(Path(__file__).with_name("calibrar_pack.py")),
                    str(ROOT / "packs/unruly-kit"), str(cal_cfg_path),
                    str(Path(__file__).with_name("calibracao-unruly-kit.json"))],
                   check=True)
    pack = ROOT / "packs/unruly-kit"
    rep = json.loads((pack / "relatorio-conversao.json").read_text())
    rep["pack_bytes"] = sum(p.stat().st_size for p in pack.rglob("*") if p.is_file())
    rep["pack_bytes_sem_bleed"] = rep["pack_bytes"] - \
        rep["pack_bytes_por_role"].get("bleed", 0)
    (pack / "relatorio-conversao.json").write_text(
        json.dumps(rep, indent=1, ensure_ascii=False))
    rep2 = make_sem_bleed(pack, ROOT / "packs/unruly-kit-sem-bleed")
    print("sem-bleed:", rep2["pack_bytes"], rep2["counts"], flush=True)
    Path(__file__).with_name("unruly-mapeamento.json").write_text(json.dumps(
        {"commit": commit, "authorization": AUTH, "summary": summary,
         "unused_samples": unused, "report": report, "report_sem_bleed": rep2},
        indent=1, ensure_ascii=False))
    subprocess.run([sys.executable,
                    str(Path(__file__).with_name("validar_pack_dora.py")),
                    str(pack), str(ROOT / "packs/unruly-kit-sem-bleed")],
                   check=True)


if __name__ == "__main__":
    main()
