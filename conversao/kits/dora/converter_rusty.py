#!/usr/bin/env python3
"""Rusty Kit (Big Rusty Drums, Karoryfer CC0) -> packs/rusty-kit (+sem-bleed).
Mapeamento MANUAL peça->articulação->folha SFZ por mic (tabela abaixo,
conferida nos Programs/mappings/*_map*.sfz da fonte). Baqueta/vassourinha/
maço = articulações; stir/flutter base e topo como articulações separadas
(no SFZ o topo entra atrasado e vel>=40 sobre a base — motor deve sobrepor;
não mixamos nem duplicamos sample). Camadas transpose/punch/snap/epic do
SFZ são processamento, não stems: fora, registrado no relatório.
Sem normalização/EQ/resample/trim; SR/bps nativos."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from packlib import write_pack, make_sem_bleed  # noqa: E402
from sfz_parse import parse_sfz  # noqa: E402

ROOT = Path.home() / "workspace/opendrums"
SRC = ROOT / "fontes/big-rusty-drums"
MAP = SRC / "Programs/mappings"

# stem templates: (role, name, sufixo da folha)
CL_OH = [("close", None, "cl"), ("overhead", "overhead", "oh")]
CL_OH_SN = [("close", None, "cl"), ("overhead", "overhead", "oh"),
            ("bleed", "snare", "sn")]
SN_MICS = [("close", "snare-top", "top"), ("close", "snare-bottom", "btm"),
           ("overhead", "overhead", "oh")]


def leaf(base, suffix):
    return f"{base}_{suffix}.sfz"


def art(aid, base, stems, openness=None, extra=None):
    return {"id": aid, "base": base, "stems": stems,
            "openness": openness, "extra": extra or {}}


def tom_arts(p, extra18=False):
    arts = [art("hit", f"tom_{p}/tom_{p}", CL_OH_SN),
            art("brush", f"tom_{p}/tom_{p}_brush", CL_OH_SN),
            art("mallet", f"tom_{p}/tom_{p}_mallet", CL_OH_SN),
            art("rim-click", f"tom_{p}/tom_{p}_rc", CL_OH),
            art("shell-click", f"tom_{p}/tom_{p}_sc", CL_OH)]
    if extra18:
        arts += [
            art("brush-dig", "tom_18/tom_18_bdig", CL_OH_SN),
            art("brush-release", "tom_18/tom_18_brelease", CL_OH),
            art("brush-stir-long", "tom_18/tom_18_stir1", CL_OH),
            art("brush-stir-long-top", "tom_18/tom_18_stir3", CL_OH,
                extra={"layer_role": "stir-top", "source_lovel": 40}),
            art("brush-stir-short", "tom_18/tom_18_stir2", CL_OH),
            art("brush-stir-short-top", "tom_18/tom_18_stir4", CL_OH,
                extra={"layer_role": "stir-top", "source_lovel": 40}),
            art("brush-flutter", "tom_18/tom_18_flutter", CL_OH,
                extra={"note": "no SFZ a base do flutter e o stir-short (stir2)"}),
        ]
    return arts


def cym_arts(prefix_dir, p, main_base, extra_arts=()):
    arts = [art("hit", f"{prefix_dir}/{main_base}", CL_OH)]
    arts += list(extra_arts)
    arts += [art("brush", f"{prefix_dir}/{p}_brush", CL_OH),
             art("mallet", f"{prefix_dir}/{p}_mallet", CL_OH),
             art("choke", f"{prefix_dir}/{p}_choke", CL_OH)]
    return arts


PIECES = [
    {"id": "kick", "family": "kick", "label": "Bumbo 24x18", "diameter_in": 24,
     "depth_in": 18, "slot": ("kick", "kick", 0, 0), "close_name": "kick",
     "arts": [
         {"id": "hit", "leaves": [("close", "kick", "kick_24/k_kick.sfz"),
                                  ("overhead", "overhead", "kick_24/k_oh.sfz"),
                                  ("bleed", "snare", "kick_24/k_sn.sfz")]},
         {"id": "hit-open", "leaves": [("close", "kick", "kick_24/k_nodamp_kick.sfz"),
                                       ("overhead", "overhead", "kick_24/k_nodamp_oh.sfz"),
                                       ("bleed", "snare", "kick_24/k_nodamp_sn.sfz")],
          "extra": {"note": "bumbo sem abafamento (nodamp)"}},
         art("rim-click", "kick_24/k_rc", CL_OH),
         art("shell-click", "kick_24/k_sc", CL_OH),
         art("tomholder-click", "kick_24/k_tc", CL_OH),
         art("pedal-hit", "kick_24/k_phit", CL_OH),
         art("pedal-return", "kick_24/k_preturn", CL_OH),
     ]},
    {"id": "snare", "family": "snare", "label": "Caixa de madeira 14x8",
     "diameter_in": 14, "depth_in": 8, "slot": ("snare", "snare", 1, 0),
     "close_name": "snare-top",
     "arts": [
         art("center", "snare_14/sn_center", SN_MICS),
         art("edge", "snare_14/sn_edge", SN_MICS),
         art("rimshot", "snare_14/sn_rims", SN_MICS),
         art("sidestick", "snare_14/sn_ss", SN_MICS),
         art("rim-click", "snare_14/sn_rc", SN_MICS),
         art("shell-click", "snare_14/sn_sc", SN_MICS),
         art("tall-center", "snare_14/sn_tcenter", SN_MICS,
             extra={"prep": "tom de concerto RMIF 13in sobre a caixa"}),
         art("tall-sidestick", "snare_14/sn_tss", SN_MICS,
             extra={"prep": "tom de concerto RMIF 13in sobre a caixa"}),
         art("tall-rimshot", "snare_14/sn_trims", SN_MICS,
             extra={"prep": "tom de concerto RMIF 13in sobre a caixa"}),
         art("prep-center", "snare_14/sn_pcenter", SN_MICS,
             extra={"prep": "tamborine sobre a caixa"}),
         art("prep-rimshot", "snare_14/sn_prims", SN_MICS,
             extra={"prep": "tamborine sobre a caixa"}),
         art("brush-center", "snare_14/sn_brush", SN_MICS),
         art("brush-dig", "snare_14/sn_bdig", SN_MICS),
         art("brush-release", "snare_14/sn_brelease", SN_MICS),
         art("brush-stir-long", "snare_14/sn_stir1", SN_MICS),
         art("brush-stir-long-top", "snare_14/sn_stir3", SN_MICS,
             extra={"layer_role": "stir-top", "source_lovel": 40}),
         art("brush-stir-short", "snare_14/sn_stir2", SN_MICS),
         art("brush-stir-short-top", "snare_14/sn_stir4", SN_MICS,
             extra={"layer_role": "stir-top", "source_lovel": 40}),
         art("brush-flutter", "snare_14/sn_flutter", SN_MICS,
             extra={"note": "no SFZ a base do flutter e o stir-short (stir2)"}),
         art("mallet-center", "snare_14/sn_mallet", SN_MICS),
     ]},
    {"id": "tom14", "family": "tom", "label": "Tom 14x14", "diameter_in": 14,
     "depth_in": 14, "slot": ("tom1", "tom", 2, 0), "close_name": "tom14",
     "arts": tom_arts(14)},
    {"id": "tom15", "family": "tom", "label": "Tom 15x15", "diameter_in": 15,
     "depth_in": 15, "slot": ("tom2", "tom", 3, 0), "close_name": "tom15",
     "arts": tom_arts(15)},
    {"id": "tom18", "family": "tom", "label": "Surdo 18x16", "diameter_in": 18,
     "depth_in": 16, "slot": ("tom3", "tom", 4, 0), "close_name": "tom18",
     "arts": tom_arts(18, extra18=True)},
    {"id": "tom22", "family": "tom", "label": "Surdo 22x16 (bumbo RMIF deitado)",
     "diameter_in": 22, "depth_in": 16, "slot": ("floor", "tom", 5, 0),
     "close_name": "tom22", "arts": tom_arts(22)},
    {"id": "hihat", "family": "hihat", "label": "Chimbal Sabian HHX Evolution 14",
     "diameter_in": 14, "depth_in": None, "slot": ("hihat", "hihat", 6, 1),
     "close_name": "hihat",
     "arts": [
         art("tightly-closed", "hihat_14/ht_tc", CL_OH, 0.0),
         art("closed", "hihat_14/ht_cl", CL_OH, 0.15),
         art("loosely-closed", "hihat_14/ht_lc", CL_OH, 0.35),
         art("quarter-open", "hihat_14/ht_qo", CL_OH, 0.55),
         art("half-open", "hihat_14/ht_ho", CL_OH, 0.8),
         art("open", "hihat_14/ht_open", CL_OH, 1.0),
         art("shank-tightly-closed", "hihat_14/ht_tc_s", CL_OH, 0.0),
         art("shank-closed", "hihat_14/ht_cl_s", CL_OH, 0.15),
         art("shank-loosely-closed", "hihat_14/ht_lc_s", CL_OH, 0.35),
         art("shank-quarter-open", "hihat_14/ht_qo_s", CL_OH, 0.55),
         art("brush-tightly-closed", "hihat_14/ht_tc_brush", CL_OH, 0.0),
         art("brush-closed", "hihat_14/ht_cl_brush", CL_OH, 0.15),
         art("brush-loosely-closed", "hihat_14/ht_lc_brush", CL_OH, 0.35),
         art("brush-quarter-open", "hihat_14/ht_qo_brush", CL_OH, 0.55),
         art("brush-half-open", "hihat_14/ht_ho_brush", CL_OH, 0.8),
         art("brush-open", "hihat_14/ht_open_brush", CL_OH, 1.0),
         art("pedal", "hihat_14/ht_chik", CL_OH, 0.0),
         art("pedal-splash", "hihat_14/ht_footspl", CL_OH, 0.5),
         art("pedal-hit", "hihat_14/ht_phit", CL_OH),
         art("pedal-return", "hihat_14/ht_preturn", CL_OH),
         art("return", "hihat_14/ht_return", CL_OH),
         art("shaft-hit", "hihat_14/ht_perc", CL_OH),
     ]},
    {"id": "crash17", "family": "cymbal", "label": "Crash Sabian AAX V-Crash 17",
     "diameter_in": 17, "depth_in": None, "slot": ("crash1", "cymbal", 7, 2),
     "close_name": "crash17", "arts": cym_arts("crash_17", "cr", "cr")},
    {"id": "crash-sizzle17", "family": "cymbal", "label": "Sizzle crash 17",
     "diameter_in": 17, "depth_in": None, "slot": ("crash2", "cymbal", 8, 3),
     "close_name": "crash-sizzle17",
     "arts": [art("hit", "crash_sizzle_17/crs_cr", CL_OH),
              art("bow", "crash_sizzle_17/crs_rd", CL_OH),
              art("bell", "crash_sizzle_17/crs_bl", CL_OH),
              art("brush", "crash_sizzle_17/crs_brush", CL_OH),
              art("mallet", "crash_sizzle_17/crs_mallet", CL_OH),
              art("choke", "crash_sizzle_17/crs_choke", CL_OH)]},
    {"id": "ride22", "family": "cymbal", "label": "Ride Sabian Big & Ugly King 22",
     "diameter_in": 22, "depth_in": None, "slot": ("ride", "cymbal", 9, 4),
     "close_name": "ride22",
     "arts": [art("bow", "ride_22/rd", CL_OH),
              art("bell", "ride_22/rd_bl", CL_OH),
              art("edge", "ride_22/rd_ed", CL_OH),
              art("brush", "ride_22/rd_brush", CL_OH),
              art("mallet", "ride_22/rd_mallet", CL_OH),
              art("choke", "ride_22/rd_choke", CL_OH)]},
    {"id": "ride-sizzle19", "family": "cymbal", "label": "Sizzle ride 19",
     "diameter_in": 19, "depth_in": None, "slot": None,
     "close_name": "ride-sizzle19",
     "arts": [art("bow", "ride_sizzle_19/rds", CL_OH),
              art("bell", "ride_sizzle_19/rds_bl", CL_OH),
              art("edge", "ride_sizzle_19/rds_ed", CL_OH),
              art("brush", "ride_sizzle_19/rds_brush", CL_OH),
              art("mallet", "ride_sizzle_19/rds_mallet", CL_OH),
              art("choke", "ride_sizzle_19/rds_choke", CL_OH)]},
    {"id": "china18", "family": "cymbal", "label": "China Sabian HHX Evolution 18",
     "diameter_in": 18, "depth_in": None, "slot": ("china", "cymbal", 11, 5),
     "close_name": "china18", "arts": cym_arts("china_18", "cn", "cn")},
    {"id": "stack", "family": "cymbal",
     "label": "Stack (ride Trowa 21 + crash Trowa 16 + meio chimbal Polmuz 14)",
     "diameter_in": None, "depth_in": None, "slot": None, "close_name": "stack",
     "extra": {"stack_components_in": [21, 16, 14]},
     "arts": [art("middle", "stack_3_layer/st_mid", CL_OH),
              art("edge", "stack_3_layer/st_ed", CL_OH)]},
]

MAIN = {"kick": "hit", "snare": "center", "tom14": "hit", "tom15": "hit",
        "tom18": "hit", "tom22": "hit", "hihat": "closed", "crash17": "hit",
        "crash-sizzle17": "hit", "ride22": "bow", "ride-sizzle19": "bow",
        "china18": "hit", "stack": "middle"}
TARGET = {"kick": -11.0, "snare": -10.5, "tom14": -12.0, "tom15": -12.0,
          "tom18": -11.5, "tom22": -11.0, "hihat": -16.0, "crash17": -12.5,
          "crash-sizzle17": -13.5, "ride22": -15.0, "ride-sizzle19": -15.0,
          "china18": -13.0, "stack": -13.0}
PANS = {"kick": 0.0, "snare": -0.08, "tom14": -0.3, "tom15": -0.15,
        "tom18": 0.15, "tom22": 0.3, "hihat": -0.35, "crash17": 0.35,
        "crash-sizzle17": -0.35, "ride22": 0.3, "ride-sizzle19": -0.3,
        "china18": 0.45, "stack": -0.45}
OFFSET_RULES = [
    ("hit-open", 1.0), ("edge", 2.5), ("bell", 1.5), ("bow", -3.0),
    ("rimshot", -3.5), ("sidestick", -6.0), ("tall-center", -2.0),
    ("tall-sidestick", -6.0), ("tall-rimshot", -3.5), ("prep-center", -2.0),
    ("prep-rimshot", -3.5), ("brush-center", -10.0), ("brush-dig", -8.0),
    ("brush-release", -18.0), ("brush-stir", -12.0), ("brush-flutter", -12.0),
    ("mallet-center", -6.0), ("brush", -12.0), ("mallet", -6.0),
    ("choke", -16.0), ("rim-click", -14.0), ("shell-click", -14.0),
    ("tomholder-click", -16.0), ("pedal-hit", -18.0), ("pedal-return", -20.0),
    ("return", -18.0), ("shaft-hit", -12.0), ("pedal-splash", -2.0),
    ("pedal", -3.5),
]
HIHAT_OFFSET = {"tightly-closed": -2.0, "loosely-closed": 0.5,
                "quarter-open": 1.0, "half-open": 1.5, "open": 2.0,
                "shank-tightly-closed": 0.0, "shank-closed": 2.0,
                "shank-loosely-closed": 2.5, "shank-quarter-open": 3.0,
                "brush-tightly-closed": -10.0, "brush-closed": -8.0,
                "brush-loosely-closed": -7.5, "brush-quarter-open": -7.0,
                "brush-half-open": -6.5, "brush-open": -6.0}
SNARE_EDGE_OFFSET = -3.0


def offset_for(piece_id, aid):
    if piece_id == "hihat" and aid in HIHAT_OFFSET:
        return HIHAT_OFFSET[aid]
    if piece_id == "snare" and aid == "edge":
        return SNARE_EDGE_OFFSET
    if piece_id == "stack" and aid == "edge":
        return 2.0
    for prefix, off in OFFSET_RULES:
        if aid == prefix or aid.startswith(prefix + "-") or \
                (prefix == "brush-stir" and aid.startswith("brush-stir")):
            return off
    raise SystemExit(f"sem offset p/ {piece_id}/{aid}")


def parse_leaf(rel):
    regs = [r for r in parse_sfz(MAP / rel)["regions"] if "sample" in r]
    out = {}
    for r in regs:
        key = (int(r.get("lovel", 1)), int(r.get("hivel", 127)),
               int(r.get("seq_position", 1)))
        assert key not in out, f"{rel} região duplicada {key}"
        sample = r["sample"].replace("\\", "/")
        path = (SRC / "Programs" / sample).resolve()
        assert path.exists(), f"sample faltando {path} ({rel})"
        out[key] = path
    return out


def build():
    lic = (SRC / "LICENSE").read_text(errors="replace")
    assert "CC0 1.0 Universal" in lic, "LICENSE não confirma CC0 1.0 — parar"
    commit = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()
    pieces, used, summary = [], set(), []
    for spec in PIECES:
        arts = []
        for a in spec["arts"]:
            if "leaves" in a:
                leaves = a["leaves"]
            else:
                leaves = [(role, name or spec["close_name"],
                           leaf(a["base"], suffix))
                          for role, name, suffix in a["stems"]]
            parsed = [(role, name, rel, parse_leaf(rel))
                      for role, name, rel in leaves]
            keys = set(parsed[0][3])
            for role, name, rel, regs in parsed[1:]:
                assert set(regs) == keys, \
                    f"{spec['id']}/{a['id']} folha {rel} diverge camadas/RR"
            layers = {}
            for (lo, hi, seq) in sorted(keys):
                stems = []
                for role, name, rel, regs in parsed:
                    src = regs[(lo, hi, seq)]
                    used.add(str(src.relative_to(SRC.resolve())))
                    stems.append({"role": role, "name": name, "sources": [src],
                                  "source_files_rel": [str(src.relative_to(SRC.resolve()))],
                                  "source_mic": rel})
                layers.setdefault((lo, hi), []).append(
                    {"source_ref": f"seq{seq}", "stems": stems})
            art_json = {"id": a["id"],
                        "source_ref": ";".join(rel for _, _, rel, _ in parsed),
                        "openness": a.get("openness"),
                        "extra": {**(a.get("extra") or {}),
                                  "expected_stems": [{"role": r, "name": n}
                                                     for r, n, _, _ in parsed]},
                        "layers": [{"vel_min": lo, "vel_max": hi, "takes": takes}
                                   for (lo, hi), takes in sorted(layers.items())]}
            arts.append(art_json)
            summary.append({"piece": spec["id"], "articulation": a["id"],
                            "layers": len(layers),
                            "takes": sum(len(v) for v in layers.values()),
                            "rr_per_layer": sorted({len(v) for v in layers.values()}),
                            "stems": [f"{r}:{n}" for r, n, _, _ in parsed]})
        slot = None
        if spec["slot"]:
            sid, fam, strip, choke = spec["slot"]
            slot = {"id": sid, "family": fam, "strip": strip, "choke_group": choke}
        expected = arts[0]["extra"]["expected_stems"]
        pieces.append({"id": spec["id"], "family": spec["family"],
                       "label": spec["label"], "diameter_in": spec["diameter_in"],
                       "depth_in": spec["depth_in"], "finish_id": "big-rusty",
                       "close_mics_source": [e["name"] for e in expected
                                             if e["role"] == "close"],
                       "slot": slot,
                       "extra": {**(spec.get("extra") or {}),
                                 "expected_stems": expected},
                       "articulations": arts})
    all_samples = {str(p.relative_to(SRC)) for p in (SRC / "Samples").rglob("*")
                   if p.is_file()}
    unused = sorted(all_samples - used)
    attribution = "Rusty Kit samples: Big Rusty Drums by Karoryfer Samples (CC0)."
    cfg = {"id": "rusty-kit", "name": "Rusty Kit",
           "source": {"name": "Big Rusty Drums (Karoryfer Samples)",
                      "url": "https://github.com/sfzinstruments/karoryfer.big-rusty-drums",
                      "commit": commit, "license_spdx": "CC0-1.0",
                      "attribution": attribution,
                      "modifications": "Reorganized into OpenDrums pack format "
                      "(manual piece/articulation/layer/RR/mic mapping from the "
                      "source SFZ leaf mappings); FLAC stems copied bit-exact, "
                      "WAV stems (stir/flutter) converted to FLAC lossless "
                      "(PCM verified). No normalization, EQ, compression, "
                      "trimming or resampling applied. SFZ processing layers "
                      "(transpose punch/snap/epic, envelopes, CC mixer levels) "
                      "are not baked into audio. Stir top layers are separate "
                      "articulations (brush-stir-*-top) for the engine to layer."},
           "license_text": lic,
           "notice_text": f"Rusty Kit — OpenDrums pack\n{'=' * 60}\n\n{attribution}\n\n"
           f"Source: https://github.com/sfzinstruments/karoryfer.big-rusty-drums "
           f"(commit {commit})\nLicense: CC0-1.0 — full text in LICENSE.txt. "
           "Attribution is courtesy; CC0 does not require it.\n\n"
           "Modifications made for OpenDrums: samples reorganized into the "
           "OpenDrums pack format (kit.json + one FLAC per microphone stem: "
           "close / overhead / bleed snare microphone where the source has it; "
           "no room microphone exists in the source and none was invented). "
           "FLAC stems copied bit-exact; WAV stems converted to FLAC lossless. "
           "No normalization, equalization, compression, trimming or resampling "
           "was applied.\n",
           "empty_slots": ["splash", "cowbell", "tambourine"],
           "extra_kit": {"mic_layout": "close+overhead+bleed-snare"}}
    return cfg, pieces, summary, unused, commit


def main():
    cfg, pieces, summary, unused, commit = build()
    print(f"commit {commit}; peças {len(pieces)}; articulações {len(summary)}; "
          f"samples não usados {len(unused)}")
    for u in unused[:40]:
        print("  unused:", u)
    report = write_pack(cfg, pieces, ROOT / "packs/rusty-kit", jobs=2)
    cal_cfg = {"stem_gain_db": {"close": 0.0, "close:snare-bottom": -5.0,
                                "overhead": -5.0, "bleed": -18.0},
               "pans": PANS, "main_articulation": MAIN,
               "target_peak_dbfs": TARGET,
               "art_offset_db": {f"{s['piece']}/{s['articulation']}":
                                 offset_for(s["piece"], s["articulation"])
                                 for s in summary
                                 if s["articulation"] != MAIN[s["piece"]]},
               "worst_case": [["kick", "hit"], ["snare", "center"],
                              ["crash17", "hit"], ["hihat", "open"],
                              ["tom22", "hit"]]}
    cal_cfg_path = Path(__file__).with_name("calibracao-rusty-config.json")
    cal_cfg_path.write_text(json.dumps(cal_cfg, indent=1, ensure_ascii=False))
    subprocess.run([sys.executable, str(Path(__file__).with_name("calibrar_pack.py")),
                    str(ROOT / "packs/rusty-kit"), str(cal_cfg_path),
                    str(Path(__file__).with_name("calibracao-rusty-kit.json"))],
                   check=True)
    # atualiza bytes finais no relatorio (kit.json mudou na calibração)
    for pack_name in ("rusty-kit",):
        pack = ROOT / "packs" / pack_name
        rep = json.loads((pack / "relatorio-conversao.json").read_text())
        rep["pack_bytes"] = sum(p.stat().st_size for p in pack.rglob("*") if p.is_file())
        rep["pack_bytes_sem_bleed"] = rep["pack_bytes"] - \
            rep["pack_bytes_por_role"].get("bleed", 0)
        (pack / "relatorio-conversao.json").write_text(
            json.dumps(rep, indent=1, ensure_ascii=False))
    rep2 = make_sem_bleed(ROOT / "packs/rusty-kit", ROOT / "packs/rusty-kit-sem-bleed")
    print("sem-bleed:", rep2["pack_bytes"], rep2["counts"])
    Path(__file__).with_name("rusty-mapeamento.json").write_text(json.dumps(
        {"commit": commit, "summary": summary, "unused_samples": unused,
         "report": report, "report_sem_bleed": rep2}, indent=1, ensure_ascii=False))
    subprocess.run([sys.executable,
                    str(Path(__file__).with_name("validar_pack_dora.py")),
                    str(ROOT / "packs/rusty-kit"),
                    str(ROOT / "packs/rusty-kit-sem-bleed")], check=True)


if __name__ == "__main__":
    main()
