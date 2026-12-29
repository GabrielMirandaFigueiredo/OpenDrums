#!/usr/bin/env python3
"""VERA — Brushes Kit (Swirly Drums, Karoryfer) -> packs/brushes-kit.

Mapeamento manual folha a folha (Programs/mappings/*.sfz + wet/ + wetter/):
dry = base close; wet = room opcional nomeado; wetter = extra bus
room-wetter opcional. Nenhum dos dois soma por padrao (optional, -60 dB
na calibracao). Sem normalizacao/EQ/resample/trim; WAV->FLAC lossless.
Percussao brushes (cowbell/djembe/bongos/darbouka) registrada em
metadados, sem duplicar audio no pack de bateria. Cajon = kick trocavel.
Autorizacao de Gabriel p/ processar apesar do sinal de risco de
execucao: 28/12/2026 18:06 -03 ("Sim, autorizo processar mesmo assim").
Nenhum codigo da fonte e executado: so leitura de SFZ texto e audio.
"""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sfz_parse import parse_sfz
from pack_writer import write_pack, make_sem_bleed

ROOT = Path.home() / "workspace/opendrums"
SRC = (ROOT / "fontes/swirly-drums").resolve()  # CI: ROOT e symlink
OUT = ROOT / "packs/brushes-kit"
OUT_SB = ROOT / "packs/brushes-kit-sem-bleed"

# spec de mic: (arquivo_mapping, nome_mic, regex_filtro_sample|None)
def S(f, mic, rx=None): return (f, mic, rx)

# peca: id, family, label, diametro, slot(id,strip,choke)|None, close_mics, arts
# art: id, [specs dry], openness|None, extra|None
PIECES = [
 ("kick","kick","Bumbo de marcha 20\" (vassourinhas)",20,("kick",0,0),
  ["kick-reso","kick-beater"],[
  ("hit",[S("kick.sfz","kick-reso",r"_reso\.wav$"),S("kick.sfz","kick-beater",r"_beater\.wav$")],None,None),
  ("hit-buzz",[S("kick_buzz.sfz","dry")],None,{"note":"bumbo com buzz simpatico da caixa (kick_buzz); no SFZ entra sobre o hit com CC proprio, aqui articulacao propria sem duplicar o hit"}),
  ("pedal-noise",[S("kick_pedal_noise.sfz","dry")],None,None),
 ]),
 ("kick-cajon","kick","Cajon como bumbo (pedal, trocavel)",None,None,
  ["cajon-rear","cajon-front"],[
  ("hit",[S("kick_cajon.sfz","cajon-rear",r"_rear\.wav$"),S("kick_cajon.sfz","cajon-front",r"_front\.wav$")],None,None),
 ]),
 ("snare","snare","Caixa (vassourinhas)",None,("snare",1,0),
  ["snare-top","snare-bottom"],[
  ("center",[S("snare_main_top.sfz","snare-top"),S("snare_main_btm.sfz","snare-bottom")],None,None),
  ("edge",[S("snare_edge_top.sfz","snare-top"),S("snare_edge_btm.sfz","snare-bottom")],None,None),
  ("dig",[S("snare_dig_top.sfz","snare-top"),S("snare_dig_btm.sfz","snare-bottom")],None,None),
  ("dig-release",[S("snare_dig_release.sfz","snare-top",r"_top\.wav$"),S("snare_dig_release.sfz","snare-bottom",r"_btm\.wav$")],None,None),
  ("stir-slow",[S("snare_stir_on_notes.sfz","snare-top",r"stir_dl1_skin"),S("snare_stir_on_notes.sfz","snare-bottom",r"stir_dl1_rr")],None,{"note":"stir longo (dl1); duracao/envelope do SFZ nao baked"}),
  ("stir-slow-top",[S("snare_stir_on_notes.sfz","snare-top",r"stir_dl3_skin"),S("snare_stir_on_notes.sfz","snare-bottom",r"stir_dl3_rr")],None,{"note":"camada superior do stir longo (dl3, vel>=40 no SFZ) sobre stir-slow; motor sobrepoe, sem mixar/duplicar"}),
  ("stir-fast",[S("snare_stir_on_notes.sfz","snare-top",r"stir_dl2_skin"),S("snare_stir_on_notes.sfz","snare-bottom",r"stir_dl2_rr")],None,{"note":"stir curto (dl2)"}),
  ("stir-fast-top",[S("snare_stir_on_notes.sfz","snare-top",r"stir_dl4_skin"),S("snare_stir_on_notes.sfz","snare-bottom",r"stir_dl4_rr")],None,{"note":"camada superior do stir curto (dl4, vel>=40 no SFZ) sobre stir-fast"}),
  ("flutter-slow",[S("snare_flutter_on_notes.sfz","snare-top",r"flutter_skin"),S("snare_flutter_on_notes.sfz","snare-bottom",r"flutter_rr")],None,{"note":"flutter sobre base stir-slow (dl1) no SFZ; base nao duplicada, motor sobrepoe stir-slow","base_articulation":"stir-slow"}),
  ("flutter-fast",[S("snare_flutter_on_notes.sfz","snare-top",r"flutter_skin"),S("snare_flutter_on_notes.sfz","snare-bottom",r"flutter_rr")],None,{"note":"flutter sobre base stir-fast (dl2) no SFZ; mesmos samples de flutter do flutter-slow na fonte (arquivos repetidos no pack, como takes das duas articulacoes)","base_articulation":"stir-fast"}),
 ]),
 ("tom8","tom","Tom 8\"",8,None,["dry"],[("hit",[S("tom_vhi.sfz","dry")],None,None)]),
 ("tom10","tom","Tom 10\"",10,("tom1",2,0),["dry"],[("hit",[S("tom_mhi.sfz","dry")],None,None)]),
 ("tom12","tom","Tom 12\"",12,("tom2",3,0),["dry"],[("hit",[S("tom_xmed.sfz","dry")],None,None)]),
 ("tom13","tom","Tom 13\"",13,("tom3",4,0),["dry"],[("hit",[S("tom_mlow.sfz","dry")],None,None)]),
 ("tom16","tom","Surdo 16\"",16,("floor",5,0),["dry"],[("hit",[S("tom_floor.sfz","dry")],None,None)]),
 ("hihat","hihat","Chimbal (vassourinhas)",None,("hihat",6,1),["dry"],[
  ("tightly-closed",[S("hat_tight.sfz","dry")],0.0,None),
  ("closed",[S("hat_closed.sfz","dry")],0.15,None),
  ("loosely-closed",[S("hat_loose.sfz","dry")],0.35,{"note":"hat_sizzling na fonte"}),
  ("quarter-open",[S("hat_quarter.sfz","dry")],0.5,None),
  ("half-open",[S("hat_half.sfz","dry")],0.7,None),
  ("open",[S("hat_open.sfz","dry")],1.0,None),
  ("pedal",[S("hat_foot.sfz","dry")],0.0,None),
  ("pedal-splash",[S("hat_splash.sfz","dry")],0.6,{"note":"hat_footsplash na fonte"}),
  ("pedal-noise",[S("hat_pedal_noise.sfz","dry")],0.0,{"note":"pedal_return na fonte"}),
 ]),
 ("crash","crash","Crash (vassourinhas)",None,("crash1",7,0),["dry"],[("hit",[S("crash.sfz","dry")],None,None)]),
 ("crash-broken","crash","Crash quebrado (efeito, trocavel)",None,("crash2",8,0),["dry"],[("hit",[S("crash_broken.sfz","dry")],None,None)]),
 ("ride","ride","Ride (vassourinhas)",None,("ride",9,0),["dry"],[("hit",[S("ride.sfz","dry")],None,None)]),
 ("splash","splash","Splash (vassourinhas)",None,("splash",10,0),["dry"],[("hit",[S("splash.sfz","dry")],None,None)]),
 ("splash-broken","splash","Splash rachado (efeito, trocavel)",None,None,["dry"],[("hit",[S("splash_broken.sfz","dry")],None,None)]),
 ("china","china","China (vassourinhas)",None,("china",11,0),["dry"],[("hit",[S("china.sfz","dry")],None,None)]),
]

PERCUSSION = [("cowbell","cowbell.sfz"),("djembe","djembe.sfz"),
              ("bongo-agudo","hbongo.sfz"),("bongo-grave","lbongo.sfz"),
              ("darbouka","darbouka.sfz")]

def rr_key(sample, region):
    m = re.search(r"_rr(\d+)", sample)
    if m: return int(m.group(1))
    m = re.search(r"_(\d+)_(top|btm)\.wav$", sample)
    if m: return int(m.group(1))
    if region.get("seq_position"): return int(region["seq_position"])
    return round(float(region.get("lorand", 0)) * 1000) + 1

def load_spec(prefix, spec):
    """prefix ''|wet/|wetter/ -> {(lovel,hivel): {rr: Path}} ou None se folha ausente/vazia."""
    fname, mic, rx = spec
    path = SRC / "Programs" / "mappings" / prefix / fname
    if not path.exists():
        return None
    regs = parse_sfz(path)["regions"]
    out = {}
    for r in regs:
        sample = r.get("sample", "")
        if not sample or sample == "*silence":
            continue
        if rx and not re.search(rx, sample):
            continue
        # stir/flutter: folhas tem grupos p/ duas notas com mesmos samples;
        # deduplica por (vel,rr,sample)
        lovel = int(r.get("lovel", 1)); hivel = int(r.get("hivel", 127))
        # camada superior do stir nasce vel>=40: normaliza p/ 1-127 da articulacao
        if "stir_dl3" in sample or "stir_dl4" in sample:
            lovel, hivel = 1, 127
        key = (lovel, hivel)
        rr = rr_key(sample, r)
        p = (SRC / "Programs" / sample.replace("\\", "/")).resolve()
        prev = out.setdefault(key, {}).get(rr)
        if prev is not None and prev != p:
            raise ValueError(f"{prefix}{fname} {mic} vel{key} rr{rr}: {prev} x {p}")
        out[key][rr] = p
    return out or None

def build_art(piece_id, art):
    aid, specs, openness, extra = art
    dry = [load_spec("", s) for s in specs]
    assert all(dry), f"{piece_id}/{aid}: folha dry ausente"
    vel_ranges = sorted(dry[0].keys())
    for d in dry[1:]:
        assert sorted(d.keys()) == vel_ranges, f"{piece_id}/{aid}: camadas divergem entre mics"
    # camadas contiguas 1..127 (se fonte comeca >1, estende a primeira p/ baixo? nao: erro)
    assert vel_ranges[0][0] == 1 and vel_ranges[-1][1] == 127, f"{piece_id}/{aid}: vel {vel_ranges}"
    layers_opt = {}
    missing = []
    for prefix, layer_name in (("wet/", "wet"), ("wetter/", "wetter")):
        loaded = [load_spec(prefix, s) for s in specs]
        if any(x is None for x in loaded):
            # folha opcional ausente p/ algum mic: registra, usa as presentes
            for s, x in zip(specs, loaded):
                if x is None:
                    missing.append(f"{prefix}{s[0]}:{s[1]}")
        layers_opt[layer_name] = loaded
    layers = []
    used = set()
    for vel in vel_ranges:
        rrs = sorted(dry[0][vel].keys())
        for d in dry[1:]:
            assert sorted(d[vel].keys()) == rrs, f"{piece_id}/{aid} vel{vel}: RR divergem"
        takes = []
        for rr in rrs:
            stems = []
            for (fname, mic, rx), d in zip(specs, dry):
                p = d[vel][rr]; used.add(str(p))
                name = f"{mic}-dry" if mic != "dry" else "dry"
                stems.append({"role": "close", "name": name, "mic_layer": "dry",
                              "bus": "close", "source_mic": mic,
                              "sources": [p],
                              "source_files_rel": [str(p.relative_to(SRC))]})
            for layer_name in ("wet", "wetter"):
                for i, ((fname, mic, rx), d) in enumerate(zip(specs, layers_opt[layer_name])):
                    if d is None or vel not in d or rr not in d[vel]:
                        continue
                    p = d[vel][rr]; used.add(str(p))
                    name = f"{mic}-{layer_name}" if mic != "dry" else layer_name
                    if layer_name == "wet" and i == 0:
                        role, bus = "room", "room"
                    elif layer_name == "wet":
                        role, bus = "extra", "room"
                    else:
                        role, bus = "extra", "room-wetter"
                    stems.append({"role": role, "name": name, "mic_layer": layer_name,
                                  "bus": bus, "source_mic": mic,
                                  "optional": True, "default_enabled": False,
                                  "sources": [p],
                                  "source_files_rel": [str(p.relative_to(SRC))]})
            takes.append({"source_ref": f"vel{vel[0]}-{vel[1]} rr{rr}", "stems": stems})
        layers.append({"vel_min": vel[0], "vel_max": vel[1], "takes": takes})
    art_out = {"id": aid, "source_ref": ",".join(s[0] for s in specs),
               "openness": openness, "layers": layers}
    ex = dict(extra or {})
    if missing:
        ex["optional_layers_missing_in_source"] = missing
    if ex:
        art_out["extra"] = ex
    return art_out, used, missing

def main():
    lic_path = SRC / "license"
    lic = lic_path.read_text(errors="replace")
    print("LICENSE head:", lic[:400].replace("\n", " | "))
    assert "CC0" in lic, "licenca divergente do esperado CC0 1.0 - parar"
    # commit registrado da saida do clone shallow (sem rodar git dentro da fonte)
    commit = "c40dafe0011cb2e54c0c220ff0fa308a11fc60f5"
    print("commit", commit)
    pieces, used_all, missing_all = [], set(), []
    for pid, fam, label, diam, slot, close_mics, arts in PIECES:
        arts_out = []
        for art in arts:
            a, used, missing = build_art(pid, art)
            arts_out.append(a); used_all |= used; missing_all += [f"{pid}/{art[0]}:{m}" for m in missing]
            nl = len(a["layers"]); rr = len(a["layers"][0]["takes"])
            print(f"{pid}/{art[0]}: {nl} camadas x {rr} RR, stems/take={len(a['layers'][0]['takes'][0]['stems'])}")
        pieces.append({"id": pid, "family": fam, "label": label,
                       "diameter_in": diam, "depth_in": None, "finish_id": None,
                       "close_mics_source": close_mics,
                       "slot": ({"id": slot[0], "family": fam if slot[0] not in ("tom1","tom2","tom3","floor") else "tom",
                                 "strip": slot[1], "choke_group": slot[2]} if slot else None),
                       "articulations": arts_out})
    # percussao brushes registrada, sem audio no pack
    perc = []
    for name, fname in PERCUSSION:
        d = load_spec("", (fname, "dry", None))
        perc.append({"id": name, "source_mapping": f"Programs/mappings/{fname}",
                     "layers": len(d), "round_robin": len(next(iter(d.values()))),
                     "samples_dry": sum(len(v) for v in d.values()),
                     "note": "percussao com vassourinhas registrada p/ biblioteca de percussao; audio nao duplicado no brushes-kit"})
        print("perc registrada", perc[-1])
    all_wav = {str(p.resolve()) for p in (SRC / "Samples").rglob("*.wav")}
    unused = sorted(all_wav - used_all)
    perc_wav = {u for u in unused if any(f"/{d}/" in u for d in
                ("cowbell","djembe","hbongo","lbongo","darbouka"))}
    print(f"WAV fonte={len(all_wav)} usados={len(used_all & all_wav)} "
          f"nao_usados={len(unused)} (percussao={len(perc_wav)}, outros={len(unused)-len(perc_wav)})")
    for u in unused:
        if u not in perc_wav:
            print("  nao usado (fora percussao):", Path(u).relative_to(SRC))
    attribution = "Brushes Kit samples: Swirly Drums by Karoryfer Samples (CC0)."
    notice = f"""Brushes Kit — OpenDrums pack
============================================================

{attribution}

Source: https://github.com/sfzinstruments/karoryfer.swirly-drums (commit {commit})
License: CC0-1.0 — full text in LICENSE.txt.

Modifications made for OpenDrums: samples reorganized into the OpenDrums
pack format (kit.json + one FLAC per microphone stem); WAV converted to
FLAC losslessly. No normalization, equalization, compression, trimming
or resampling was applied. The dry version is the close base; the wet
version is an optional room layer and the wetter version an optional
extra room layer (both off by default, -60 dB in the calibrated gains,
named wet/wetter in kit.json). Brushes percussion (cowbell, djembe,
bongos, darbouka) is registered in kit.json metadata only and its audio
is not duplicated in this drum pack. The cajon kick is an interchangeable
kick piece.
"""
    cfg = {"id": "brushes-kit", "name": "Brushes Kit",
           "source": {"name": "Swirly Drums (Karoryfer Samples)",
                      "url": "https://github.com/sfzinstruments/karoryfer.swirly-drums",
                      "commit": commit, "license_spdx": "CC0-1.0",
                      "attribution": attribution,
                      "modifications": "Reorganized into OpenDrums pack; WAV->FLAC lossless; dry=close base, wet=optional room, wetter=optional extra room layer (off by default); brushes percussion registered in metadata without duplicating audio; cajon as interchangeable kick. No normalization/EQ/compression/trim/resample."},
           "license_text": lic, "notice_text": notice,
           "empty_slots": ["cowbell", "tambourine"],
           "extra_kit": {"mic_layout": "close+room-optional",
                         "percussion_registered": perc,
                         "optional_layers_missing_in_source": missing_all,
                         "source_wav_total": len(all_wav),
                         "source_wav_used": len(used_all & all_wav),
                         "source_wav_unused_percussion": len(perc_wav),
                         "source_wav_unused_other": len(unused) - len(perc_wav)}}
    report = write_pack(cfg, pieces, OUT, jobs=2)
    rep_sb = make_sem_bleed(OUT, OUT_SB)
    print("sem-bleed:", json.dumps({k: rep_sb[k] for k in
          ("kit","pack_bytes","counts","includes_bleed")}, ensure_ascii=False))
    Path(__file__).with_name("brushes-mapeamento.json").write_text(json.dumps(
        {"commit": commit, "missing_optional": missing_all, "percussion": perc,
         "unused_other": [str(Path(u).relative_to(SRC)) for u in unused if u not in perc_wav]},
        indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
