#!/usr/bin/env python3
"""VERA — Naked Kit (Naked Drums, Wilkinson Audio) -> packs/naked-kit.

Mapeamento manual peca x camada a partir de Data/group/<peca>_<camada>.txt
(estrutura SFZ da fonte; nomes de arquivo sao obfuscados e NAO sao usados
como identidade de mic/peca). 6 camadas de mic nomeadas: Direct (close),
Overheads, Close Room (room), Far Rooms / Mid-Side / China Wide OH
(extra com bus nomeado). Crash/splash/china sem mic direto na fonte:
nenhum stem inventado. Mid-Side exposto como par estereo da fonte, sem
decodificar (registrado). Trims da fonte (master/articulacao/velocity)
preservados em source_trim_db por stem e somados na calibracao.
10 round-robins em tudo (seq_length=10), camadas 1/2/3/5 por articulacao.
Sem normalizacao/EQ/resample/trim; FLAC copiado bit a bit (mono/estereo
da fonte). Nenhum codigo da fonte executado.
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from pack_writer import write_pack, make_sem_bleed

ROOT = Path.home() / "workspace/opendrums"
SRC = ROOT / "fontes/naked-drums"
ND = SRC / "Wilkinson Audio/Naked Drums"
OUT = ROOT / "packs/naked-kit"
OUT_SB = ROOT / "packs/naked-kit-sem-bleed"
COMMIT = "407732a548606ac715ad8f3fbac63d9f4df77c0d"  # saida do clone shallow

VEL_RANGES = {"v1": [(1,127)], "v2": [(1,85),(86,127)],
              "v3": [(1,43),(44,85),(86,127)],
              "v5": [(1,27),(28,52),(53,77),(78,102),(103,127)]}
RR_WORDS = ["one","two","three","four","five","six","seven","eight","nine","ten"]

# camada: (sufixo_group, role, nome_stem, mic_layer, bus)
def L(suffix, role, name, layer, bus): return (suffix, role, name, layer, bus)
OH = lambda p: L(f"{p}_oh", "overhead", "overheads", "overheads", "overhead")
CR = lambda p: L(f"{p}_cr", "room", "close-room", "close-room", "room")
FR = lambda p: L(f"{p}_fr", "extra", "far-rooms", "far-rooms", "far-rooms")
MS = lambda p: L(f"{p}_ms", "extra", "mid-side", "mid-side", "mid-side")
CH = lambda p: L(f"{p}_ch", "extra", "china-wide-oh", "china-wide-oh", "china-wide-oh")
DI = lambda p, name="direct": L(f"{p}_di", "close", name, "direct", "close")

# peca: id, family, label, diametro, profundidade, slot, close_mics,
#       [(key, art_id, openness)], [camadas]
PIECES = [
 ("kick","kick","Bumbo 22\"",22,None,("kick",0,0),["kick-in","kick-sub"],
  [("$KEY_KICK","center",None)],
  [L("kick_in","close","kick-in","direct","close"),
   L("kick_sub","close","kick-sub","direct","close"),
   OH("kick"),CR("kick"),FR("kick"),MS("kick")]),
 ("snare1","snare","Caixa 1 (SNR1; Ayotte 14x5 ou Pearl 13x6.5 — fonte nao diz qual)",None,None,
  ("snare",1,0),["snare-top1","snare-top2","snare-bottom"],
  [("$KEY_SNR1","center",None),("$KEY_SIDE","sidestick",None)],
  [L("snare_top1","close","snare-top1","direct","close"),
   L("snare_top2","close","snare-top2","direct","close"),
   L("snare_bot","close","snare-bottom","direct","close"),
   OH("snare"),CR("snare"),FR("snare"),MS("snare")]),
 ("snare2","snare","Caixa 2 (SNR2, trocavel; Ayotte 14x5 ou Pearl 13x6.5 — fonte nao diz qual)",None,None,
  None,["snare-top1","snare-top2","snare-bottom"],
  [("$KEY_SNR2","center",None)],
  [L("snare_top1","close","snare-top1","direct","close"),
   L("snare_top2","close","snare-top2","direct","close"),
   L("snare_bot","close","snare-bottom","direct","close"),
   OH("snare"),CR("snare"),FR("snare"),MS("snare")]),
 ("tom10","tom","Tom 10\"",10,None,("tom1",2,0),["direct"],
  [("$KEY_TOM1","center",None)],[DI("tom1"),OH("tom1"),CR("tom1"),FR("tom1"),MS("tom1")]),
 ("tom12","tom","Tom 12\"",12,None,("tom2",3,0),["direct"],
  [("$KEY_TOM2","center",None)],[DI("tom2"),OH("tom2"),CR("tom2"),FR("tom2"),MS("tom2")]),
 ("tom13","tom","Tom 13\"",13,None,("tom3",4,0),["direct"],
  [("$KEY_TOM3","center",None)],[DI("tom3"),OH("tom3"),CR("tom3"),FR("tom3"),MS("tom3")]),
 ("tom14","tom","Tom 14\" (trocavel)",14,None,None,["direct"],
  [("$KEY_TOM4","center",None)],[DI("tom4"),OH("tom4"),CR("tom4"),FR("tom4"),MS("tom4")]),
 ("tom16","tom","Surdo 16\"",16,None,("floor",5,0),["direct"],
  [("$KEY_TOM5","center",None)],[DI("tom5"),OH("tom5"),CR("tom5"),FR("tom5"),MS("tom5")]),
 ("hihat","hihat","Chimbal",None,None,("hihat",6,1),["direct"],
  [("$KEY_HH_PDL","pedal",0.0),("$KEY_HH_TGH","tightly-closed",0.0),
   ("$KEY_HH_CLS","closed",0.15),("$KEY_HH_HLF","half-open",0.7),
   ("$KEY_HH_OPN","open",1.0)],
  [DI("hats"),OH("hats"),CR("hats"),FR("hats"),MS("hats"),CH("hats")]),
 ("ride","ride","Ride",None,None,("ride",9,0),["direct"],
  [("$KEY_RD_BOW","bow",None),("$KEY_RD_BEL","bell",None)],
  [DI("ride"),OH("ride"),CR("ride"),FR("ride"),MS("ride"),CH("ride")]),
 ("crash1","crash","Crash 1 (sem mic direto na fonte)",None,None,("crash1",7,0),[],
  [("$KEY_CRS1_EDG","edge",None),("$KEY_CRS1_BEL","bell",None),("$KEY_CRS1_EDG","choke",None)],
  [OH("crash1"),CR("crash1"),FR("crash1"),MS("crash1"),CH("crash1")]),
 ("crash2","crash","Crash 2 (sem mic direto na fonte)",None,None,("crash2",8,0),[],
  [("$KEY_CRS2_EDG","edge",None),("$KEY_CRS2_BEL","bell",None),("$KEY_CRS2_EDG","choke",None)],
  [OH("crash2"),CR("crash2"),FR("crash2"),MS("crash2"),CH("crash2")]),
 ("splash1","splash","Splash 1 (sem mic direto na fonte)",None,None,("splash",10,0),[],
  [("$KEY_SPL1","edge",None)],
  [OH("splash1"),CR("splash1"),FR("splash1"),MS("splash1"),CH("splash1")]),
 ("splash2","splash","Splash 2 (trocavel, sem mic direto)",None,None,None,[],
  [("$KEY_SPL2","edge",None)],
  [OH("splash2"),CR("splash2"),FR("splash2"),MS("splash2"),CH("splash2")]),
 ("china1","china","China 1 (sem mic direto na fonte)",None,None,("china",11,0),[],
  [("$KEY_CHN1","edge",None)],
  [OH("china1"),CR("china1"),FR("china1"),MS("china1"),CH("china1")]),
 ("china2","china","China 2 (trocavel, sem mic direto)",None,None,None,[],
  [("$KEY_CHN2","edge",None)],
  [OH("china2"),CR("china2"),FR("china2"),MS("china2"),CH("china2")]),
]

def parse_defines(text):
    return dict(re.findall(r"#define\s+(\$\w+)\s+(\S+)", text))

MACRO = parse_defines((ND / "Data/macro.txt").read_text())

def trim_value(tok, local):
    if tok is None: return 0.0
    if tok.startswith("$"):
        tok = local.get(tok, MACRO.get(tok, "0"))
    return float(tok)

def load_group(suffix, want_key, want_label):
    """-> (vel_ranges, {(layer_idx, rr): (Path, trim_db)}) p/ articulacao."""
    path = ND / "Data/group" / f"{suffix}.txt"
    text = path.read_text()
    local = parse_defines(text)
    m = re.search(r"master_volume=(\S+)", text)
    master_trim = trim_value(m.group(1) if m else None, local)
    for block in re.split(r"<group>", text)[1:]:
        if "sw_var" in block:
            continue  # modo variavel duplica samples do nao-variavel
        key = re.search(r"key=(\$\w+)", block)
        lab = re.search(r"group_label=\$(\w+)", block)
        if not key or key.group(1) != want_key:
            continue
        label = lab.group(1) if lab else ""
        # choke tem dois grupos (polyaft/key) com mesmos samples: primeiro basta
        if want_label == "choke" and label != "choke":
            continue
        if want_label != "choke" and label == "choke":
            continue
        gv = re.search(r"group_volume=(\S+)", block)
        art_trim = trim_value(gv.group(1) if gv else None, local)
        code = re.search(r"Data/file/(\w+)\.txt", block).group(1)
        region = re.search(r"Data/region/(v\d)\.txt", block).group(1)
        ftext = (ND / "Data/file" / f"{code}.txt").read_text()
        fdef = parse_defines(ftext)
        mic, art = fdef["$MIC"], fdef["$ART"]
        ranges = VEL_RANGES[region]
        out = {}
        for li in range(len(ranges)):
            vel = fdef[f"$VEL{li+1}"]
            vvol = float(fdef.get(f"$V{li+1}VOL", 0))
            for rr in range(1, 11):
                idx = (rr - 1) * len(ranges) + li + 1
                sample = f"{mic}_{art}_{vel}_{RR_WORDS[rr-1]}-{fdef[f'$CODE_{idx:02d}']}.flac"
                p = ND / "Samples" / sample
                assert p.exists(), f"sample faltando {p} ({suffix} {want_key})"
                out[(li, rr)] = (p, master_trim + art_trim + vvol)
        return ranges, out
    raise ValueError(f"articulacao nao achada: {suffix} {want_key} {want_label}")

def main():
    lic = (SRC / "LICENSE").read_text(errors="replace")
    readme = (SRC / "README.md").read_text(errors="replace")
    print("LICENSE head:", lic[:200].replace("\n", " | "))
    assert "Attribution 4.0 International" in lic and "by/4.0" in readme, \
        "licenca divergente do esperado CC-BY 4.0 - parar"
    pieces, used = [], set()
    for pid, fam, label, diam, depth, slot, close_mics, arts, layers_spec in PIECES:
        arts_out = []
        for key, aid, openness in arts:
            loaded = []
            for suffix, role, name, layer, bus in layers_spec:
                ranges, takes_map = load_group(suffix, key, aid)
                loaded.append((suffix, role, name, layer, bus, ranges, takes_map))
            ranges0 = loaded[0][5]
            for x in loaded[1:]:
                assert x[5] == ranges0, f"{pid}/{aid}: camadas divergem {x[0]}"
            layers = []
            for li, (vmin, vmax) in enumerate(ranges0):
                takes = []
                for rr in range(1, 11):
                    stems = []
                    for suffix, role, name, layer, bus, ranges, tmap in loaded:
                        p, trim = tmap[(li, rr)]
                        used.add(str(p.resolve()))
                        stems.append({"role": role, "name": name, "mic_layer": layer,
                                      "bus": bus, "source_mic": suffix,
                                      "source_trim_db": trim,
                                      "sources": [p],
                                      "source_files_rel": [str(p.relative_to(SRC))]})
                    takes.append({"source_ref": f"vel{vmin}-{vmax} rr{rr}", "stems": stems})
                layers.append({"vel_min": vmin, "vel_max": vmax, "takes": takes})
            arts_out.append({"id": aid, "source_ref": key, "openness": openness,
                             "layers": layers})
            print(f"{pid}/{aid}: {len(ranges0)} camadas x 10 RR, "
                  f"stems/take={len(layers[0]['takes'][0]['stems'])}")
        extra = {}
        if pid in ("snare1", "snare2"):
            extra = {"snare_identity_note": "fonte lista Ayotte 14x5 silver sparkle e Pearl 13x6.5 Joey Jordison, sem dizer qual e SNR1/SNR2; diametro nao inventado"}
        pieces.append({"id": pid, "family": fam, "label": label,
                       "diameter_in": diam, "depth_in": depth, "finish_id": None,
                       "close_mics_source": close_mics,
                       "slot": ({"id": slot[0], "family": "tom" if slot[0] in ("tom1","tom2","tom3","floor") else fam,
                                 "strip": slot[1], "choke_group": slot[2]} if slot else None),
                       "extra": extra, "articulations": arts_out})
    all_flac = {str(p.resolve()) for p in (ND / "Samples").glob("*.flac")}
    unused = sorted(all_flac - used)
    print(f"FLAC fonte={len(all_flac)} usados={len(used & all_flac)} nao_usados={len(unused)}")
    for u in unused[:20]:
        print("  nao usado:", Path(u).name)
    attribution = "Naked Kit samples: Naked Drums by Wilkinson Audio, licensed CC BY 4.0; SFZ version by kinwie."
    notice = f"""Naked Kit — OpenDrums pack
============================================================

{attribution}

Source: https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums (commit {COMMIT})
License: CC-BY-4.0 — full text in LICENSE.txt.

Modifications made for OpenDrums: samples reorganized into the OpenDrums
pack format (kit.json + one FLAC per microphone stem), copied bit-exact.
No normalization, equalization, compression, trimming or resampling was
applied. The six source mic layers are preserved and named in kit.json:
Direct (close), Overheads, Close Room, Far Rooms, Mid-Side (exposed as
the source stereo pair, not decoded) and China Wide OH (cymbals only).
Crashes, splashes and chinas have no direct microphone in the source and
none was invented. Source volume trims (master/articulation/velocity)
are preserved per stem as source_trim_db and included in the calibrated
gain_db. Both snares (SNR1/SNR2) are included as interchangeable pieces;
the source does not state which is the Ayotte and which is the Pearl.
"""
    cfg = {"id": "naked-kit", "name": "Naked Kit",
           "source": {"name": "Naked Drums (Wilkinson Audio; SFZ by kinwie)",
                      "url": "https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums",
                      "commit": COMMIT, "license_spdx": "CC-BY-4.0",
                      "attribution": attribution,
                      "modifications": "Reorganized into OpenDrums pack; FLAC copied bit-exact; 6 mic layers named (Direct/Overheads/Close Room/Far Rooms/Mid-Side exposed as source stereo pair not decoded/China Wide OH); crash/splash/china without direct mic, none invented; source trims preserved as source_trim_db; two snares interchangeable. No normalization/EQ/compression/trim/resample."},
           "license_text": lic, "notice_text": notice,
           "empty_slots": ["cowbell", "tambourine"],
           "extra_kit": {"mic_layout": "direct+overhead+close-room+far-rooms+mid-side+china-wide-oh",
                         "mid_side": "exposed as source stereo pair, not decoded; width/decode is a motor control",
                         "round_robin": 10,
                         "source_flac_total": len(all_flac),
                         "source_flac_used": len(used & all_flac),
                         "source_flac_unused": len(unused)}}
    report = write_pack(cfg, pieces, OUT, jobs=2)
    rep_sb = make_sem_bleed(OUT, OUT_SB)
    print("sem-bleed:", json.dumps({k: rep_sb[k] for k in
          ("kit","pack_bytes","counts","includes_bleed")}, ensure_ascii=False))
    Path(__file__).with_name("naked-mapeamento.json").write_text(json.dumps(
        {"commit": COMMIT, "unused": [Path(u).name for u in unused]},
        indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
