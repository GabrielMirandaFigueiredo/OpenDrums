#!/usr/bin/env python3
"""Vintage Kit (Gogodze Phu Vol II, Karoryfer CC0) -> packs/vintage-kit
(+sem-bleed). AUTORIZAÇÃO: fonte sinalizada na verificação de risco de
execução; Gabriel autorizou explicitamente em 28/12/2026 18:30 -03
("Sim, autorizo Jazz e Vintage também") após ser informado do sinal.
Mapeamento manual: 7 mics nomeados em toda peça — kick_mic, snare_mic,
oh_mic+side_mic (par overhead L=side/R=oh, pan do Kit.sfz, junção
lossless), front_mic (room), wndw_mic e retro_mic (extras optional,
fora do mix padrão cc105=80 da fonte; -60 dB, não somam por padrão).
Kick/snare mic = close na própria peça, bleed nas outras.
Sem crash/ride na fonte; proposta de pratos emprestados só registrada
no relatório, nada embutido. Sem normalização/EQ/resample/trim."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from packlib import write_pack, make_sem_bleed  # noqa: E402
from sfz_parse import parse_sfz  # noqa: E402

ROOT = Path.home() / "workspace/opendrums"
SRC = ROOT / "fontes/gogodze-phu-vol-ii"
MAP = SRC / "Programs/mappings"
AUTH = ("Fonte sinalizada na verificacao de risco de execucao; Gabriel "
        "autorizou explicitamente em 28/12/2026 18:30 -03 "
        "('Sim, autorizo Jazz e Vintage tambem') apos ser informado do sinal.")

# peça -> (família,label,slot,strip,choke, [(art, prefixo-folha, key|None, openness)])
PIECES = [
    ("kick", "kick", "Bumbo", "kick", 0, 0,
     [("hit", "kick", None, None)]),
    ("snare", "snare", "Caixa", "snare", 1, 0,
     [("center", "snare", 38, None), ("edge", "snare", 40, None),
      ("sidestick", "snare", 37, None)]),
    ("tom-high", "tom", "Tom agudo (bem abafado)", "tom1", 2, 0,
     [("hit", "tomh", None, None)]),
    ("tom-mid", "tom", "Tom médio (bem abafado)", "tom2", 3, 0,
     [("hit", "tomm", None, None)]),
    ("tom-low", "tom", "Surdo (bem abafado)", "floor", 5, 0,
     [("hit", "toml", None, None)]),
    ("hihat", "hihat", "Chimbal", "hihat", 6, 1,
     [("tightly-closed", "ht", None, 0.0), ("closed", "hc", None, 0.15),
      ("loosely-closed", "hl", None, 0.35), ("half-open", "hh", None, 0.7),
      ("open", "ho", None, 1.0), ("pedal", "hf", None, 0.0)]),
]
MAIN = {"kick": "hit", "snare": "center", "tom-high": "hit", "tom-mid": "hit",
        "tom-low": "hit", "hihat": "closed"}
TARGET = {"kick": -11.0, "snare": -10.5, "tom-high": -12.0, "tom-mid": -12.0,
          "tom-low": -11.0, "hihat": -16.0}
PANS = {"kick": 0.0, "snare": -0.08, "tom-high": -0.25, "tom-mid": 0.0,
        "tom-low": 0.25, "hihat": -0.35}
OFFSETS = {"snare/edge": -3.0, "snare/sidestick": -6.0,
           "hihat/tightly-closed": -2.0, "hihat/loosely-closed": 0.5,
           "hihat/half-open": 1.5, "hihat/open": 2.0, "hihat/pedal": -3.5}


def parse_leaf(rel, key=None):
    regs = [r for r in parse_sfz(MAP / rel)["regions"] if "sample" in r]
    out = {}
    for r in regs:
        if key is not None and int(r.get("lokey", -1)) != key:
            continue
        k = (int(r.get("lovel", 1)), int(r.get("hivel", 127)),
             int(r.get("seq_position", 1)))
        assert k not in out, f"{rel} duplicada {k}"
        path = (SRC / "Programs" / r["sample"].replace("\\", "/")).resolve()
        assert path.exists(), f"sample faltando {path}"
        out[k] = path
    assert out, f"{rel} sem regiões (key={key})"
    return out


def stems_for(piece_id, prefix, key):
    """7 mics -> 6 stems (oh+side juntos)."""
    def leaf(mic):
        return parse_leaf(f"{prefix}_{mic}_mic.sfz", key)
    kick_role = "close" if piece_id == "kick" else "bleed"
    snare_role = "close" if piece_id == "snare" else "bleed"
    return [
        (kick_role, "kick", [("kick", leaf("kick"))], {}),
        (snare_role, "snare", [("snare", leaf("snare"))], {}),
        ("overhead", "overhead", [("side", leaf("side")), ("oh", leaf("oh"))],
         {"source_mic": "side_mic (L) + oh_mic (R)"}),
        ("room", "front", [("front", leaf("front"))], {}),
        ("close", "window", [("wndw", leaf("wndw"))],
         {"optional": True, "mic_layer": "window", "bus": "extra",
          "default_enabled": False}),
        ("close", "retro", [("retro", leaf("retro"))],
         {"optional": True, "mic_layer": "retro", "bus": "extra",
          "default_enabled": False}),
    ]


def build():
    lic = (SRC / "LICENSE").read_text(errors="replace")
    assert "CC0 1.0 Universal" in lic, "LICENSE não confirma CC0 1.0 — parar"
    commit = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()
    pieces, used, summary = [], set(), []
    for pid, fam, label, slot_id, strip, choke, arts_spec in PIECES:
        arts = []
        for aid, prefix, key, openness in arts_spec:
            stem_specs = stems_for(pid, prefix, key)
            keys = set(stem_specs[0][2][0][1])
            for role, name, leaves, _ in stem_specs:
                for mic, regs in leaves:
                    assert set(regs) == keys, \
                        f"{pid}/{aid} mic {mic} diverge camadas/RR"
            layers = {}
            for (lo, hi, seq) in sorted(keys):
                stems = []
                for role, name, leaves, extra in stem_specs:
                    srcs = [regs[(lo, hi, seq)] for _, regs in leaves]
                    for s in srcs:
                        used.add(str(s.relative_to(SRC.resolve())))
                    stems.append({"role": role, "name": name, "sources": srcs,
                                  "source_files_rel": [str(s.relative_to(SRC.resolve()))
                                                       for s in srcs],
                                  "source_mic": extra.get(
                                      "source_mic",
                                      f"{leaves[0][0]}_mic"),
                                  **{k: v for k, v in extra.items()
                                     if k != "source_mic"}})
                layers.setdefault((lo, hi), []).append(
                    {"source_ref": f"seq{seq}", "stems": stems})
            expected = [{"role": r, "name": n} for r, n, _, _ in stem_specs]
            arts.append({"id": aid, "source_ref": f"mappings/{prefix}_*_mic.sfz",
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
                       "diameter_in": None, "depth_in": None,
                       "finish_id": "vintage-lofi",
                       "close_mics_source": ["kick_mic", "snare_mic", "oh_mic",
                                             "side_mic", "front_mic",
                                             "wndw_mic", "retro_mic"],
                       "slot": {"id": slot_id, "family": fam, "strip": strip,
                                "choke_group": choke},
                       "extra": {"expected_stems": arts[0]["extra"]["expected_stems"],
                                 "diameter_note": "tamanho nao informado na fonte"},
                       "articulations": arts})
    all_samples = {str(p.relative_to(SRC)) for p in (SRC / "Samples").rglob("*")
                   if p.is_file()}
    unused = sorted(all_samples - used)
    attribution = "Vintage Kit samples: Gogodze Phu Vol II by Karoryfer Samples (CC0)."
    cfg = {"id": "vintage-kit", "name": "Vintage Kit",
           "source": {"name": "Gogodze Phu Vol II (Karoryfer Samples)",
                      "url": "https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii",
                      "commit": commit, "license_spdx": "CC0-1.0",
                      "attribution": attribution,
                      "modifications": "Reorganized into OpenDrums pack format "
                      "(manual mapping; 7 named microphones preserved: kick, "
                      "snare, overhead pair side/oh joined lossless stereo, "
                      "front, window and retro as optional extra stems); WAV "
                      "converted to FLAC lossless (PCM verified). No "
                      "normalization, EQ, compression, trimming or resampling. "
                      "SFZ processing (mic-mix CC, fidelity offsets/delays, "
                      "transpose thud/fat/trash layers, envelopes) not baked. "
                      "No crash/ride in the source; none embedded."},
           "license_text": lic,
           "notice_text": f"Vintage Kit — OpenDrums pack\n{'=' * 60}\n\n{attribution}\n\n"
           f"Source: https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii "
           f"(commit {commit})\nLicense: CC0-1.0 — full text in LICENSE.txt. "
           "Attribution is courtesy; CC0 does not require it.\n\n"
           "Modifications made for OpenDrums: samples reorganized into the "
           "OpenDrums pack format (kit.json + one FLAC per microphone stem; "
           "side/oh mono pair joined into stereo overhead FLAC, lossless; "
           "window/retro microphones kept as optional extra stems, off by "
           "default as in the source default mix). WAV converted to FLAC "
           "lossless. No normalization, equalization, compression, trimming "
           "or resampling was applied. The source has no crash or ride; "
           "none was embedded.\n",
           "empty_slots": ["tom3", "crash1", "crash2", "ride", "splash",
                           "china", "cowbell", "tambourine"],
           "extra_kit": {"mic_layout": "close+overhead+room-front+bleed+extra-window-retro",
                         "authorization": AUTH,
                         "crash_ride_proposal": {
                             "principal": "crash 16in + ride 20in do Unruly Kit (CC0)",
                             "alternativas": ["sizzle crash 17in + sizzle ride 19in do Rusty Kit",
                                              "crash/ride de vassourinha do Swirly/Brushes Kit"],
                             "embedded": False,
                             "note": "proposta p/ Gabriel julgar; nada embutido sem decisao dele"}}}
    return cfg, pieces, summary, unused, commit


def main():
    cfg, pieces, summary, unused, commit = build()
    print(f"commit {commit}; peças {len(pieces)}; articulações {len(summary)}; "
          f"samples não usados {len(unused)}")
    report = write_pack(cfg, pieces, ROOT / "packs/vintage-kit", jobs=2)
    cal_cfg = {"stem_gain_db": {"close": 0.0, "overhead": -5.0, "room": -5.0,
                                "bleed": -18.0},
               "optional_gain_db": -60.0, "pans": PANS,
               "main_articulation": MAIN, "target_peak_dbfs": TARGET,
               "art_offset_db": OFFSETS,
               "worst_case": [["kick", "hit"], ["snare", "center"],
                              ["hihat", "open"], ["tom-low", "hit"]]}
    cal_cfg_path = Path(__file__).with_name("calibracao-vintage-config.json")
    cal_cfg_path.write_text(json.dumps(cal_cfg, indent=1, ensure_ascii=False))
    subprocess.run([sys.executable, str(Path(__file__).with_name("calibrar_pack.py")),
                    str(ROOT / "packs/vintage-kit"), str(cal_cfg_path),
                    str(Path(__file__).with_name("calibracao-vintage-kit.json"))],
                   check=True)
    pack = ROOT / "packs/vintage-kit"
    rep = json.loads((pack / "relatorio-conversao.json").read_text())
    rep["pack_bytes"] = sum(p.stat().st_size for p in pack.rglob("*") if p.is_file())
    rep["pack_bytes_sem_bleed"] = rep["pack_bytes"] - \
        rep["pack_bytes_por_role"].get("bleed", 0)
    (pack / "relatorio-conversao.json").write_text(
        json.dumps(rep, indent=1, ensure_ascii=False))
    rep2 = make_sem_bleed(pack, ROOT / "packs/vintage-kit-sem-bleed")
    print("sem-bleed:", rep2["pack_bytes"], rep2["counts"])
    Path(__file__).with_name("vintage-mapeamento.json").write_text(json.dumps(
        {"commit": commit, "authorization": AUTH, "summary": summary,
         "unused_samples": unused, "report": report, "report_sem_bleed": rep2},
        indent=1, ensure_ascii=False))
    subprocess.run([sys.executable,
                    str(Path(__file__).with_name("validar_pack_dora.py")),
                    str(pack), str(ROOT / "packs/vintage-kit-sem-bleed")],
                   check=True)


if __name__ == "__main__":
    main()
