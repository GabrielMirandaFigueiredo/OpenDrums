#!/usr/bin/env python3
"""VERA — validador de pack (equivalente ao conversao/validar_pack.py,
sem enfraquecer; difere so onde a fonte nao tem o mic que o validador
compartilhado exige: Brushes nao tem overhead na fonte, entao o layout
declarado close+room-optional exige close>=1 e overhead/room unicos em
vez de overhead+room obrigatorios. Naked tem overhead+room e passa
tambem no validador compartilhado.)
Checa schema, LICENSE/NOTICE/atribuicao, manifest sha256 arquivo a
arquivo, velocity 1-127 sem buraco, stems FLAC/SR/canais/frames,
alinhamento por take, slots/strips, counts, roles permitidos,
extra so com bus+mic_layer, optional com gain_db<=-40.
Uso: validar_pack_vera.py <pack> [...]"""
import collections, hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from pack_writer import flac_streaminfo

ALLOWED = {"close", "overhead", "room", "bleed", "extra"}
EXTRA_ALLOWED = {"prova.wav", "relatorio-conversao.json", "manifest.sha256"}

def validate(pack_dir):
    pack = Path(pack_dir).expanduser(); errors = []
    kit = json.loads((pack / "kit.json").read_text())
    for f in ["schema_version","id","name","source","sample_rate","slots","pieces","counts"]:
        if f not in kit: errors.append(f"kit.json sem '{f}'")
    src = kit.get("source", {})
    for f in ["license_spdx","attribution","url","modifications"]:
        if not src.get(f): errors.append(f"source sem '{f}'")
    for name in ["LICENSE.txt","NOTICE.txt","manifest.sha256"]:
        if not (pack / name).exists(): errors.append(f"{name} faltando")
    if (pack / "NOTICE.txt").exists() and src.get("attribution"):
        if src["attribution"].split(".")[0] not in (pack / "NOTICE.txt").read_text():
            errors.append("atribuicao nao aparece no NOTICE.txt")
    listed = {}
    for line in (pack / "manifest.sha256").read_text().splitlines():
        if line.strip():
            h, rel = line.split("  ", 1); listed[rel] = h
    for rel, h in listed.items():
        p = pack / rel
        if not p.exists(): errors.append(f"manifest lista inexistente: {rel}")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != h:
            errors.append(f"sha256 diverge: {rel}")
    on_disk = {str(p.relative_to(pack)) for p in pack.rglob("*") if p.is_file()}
    extra = on_disk - set(listed) - EXTRA_ALLOWED
    if extra: errors.append(f"arquivos fora do manifest: {sorted(extra)[:10]}")
    piece_ids = {p["id"] for p in kit["pieces"]}; strips = []
    for slot in kit["slots"]:
        if slot["piece_id"] not in piece_ids: errors.append(f"slot {slot['id']} peca inexistente")
        if not (0 <= slot["strip"] <= 13): errors.append(f"slot {slot['id']} strip fora")
        strips.append(slot["strip"])
    if len(strips) != len(set(strips)): errors.append("strips duplicadas")
    counts = {"pieces":0,"articulations":0,"layers":0,"takes":0,"stems":0}
    ram = ram_nb = ram_default = 0; roles = collections.Counter()
    layout = kit.get("mic_layout")
    for piece in kit["pieces"]:
        counts["pieces"] += 1
        if "gain_db" not in piece: errors.append(f"{piece['id']} sem gain_db")
        for art in piece["articulations"]:
            counts["articulations"] += 1
            if "gain_db" not in art: errors.append(f"{piece['id']}/{art['id']} sem gain_db")
            expect = 1
            for layer in art["layers"]:
                counts["layers"] += 1
                if layer["vel_min"] != expect:
                    errors.append(f"{piece['id']}/{art['id']}: vel {layer['vel_min']}!={expect}")
                expect = layer["vel_max"] + 1
                if not layer["takes"]: errors.append(f"{piece['id']}/{art['id']} camada sem takes")
                for take in layer["takes"]:
                    counts["takes"] += 1
                    frames = set(); seen = collections.Counter()
                    for s in take["stems"]:
                        counts["stems"] += 1; roles[s["role"]] += 1; seen[s["role"]] += 1
                        frames.add(s["frames"])
                        ram += s["frames"] * s["channels"]
                        if s["role"] != "bleed": ram_nb += s["frames"] * s["channels"]
                        if not s.get("optional"): ram_default += s["frames"] * s["channels"]
                        if s["role"] not in ALLOWED: errors.append(f"role invalido {s['role']}")
                        if s["role"] == "extra" and not (s.get("bus") and s.get("mic_layer")):
                            errors.append(f"extra sem bus/mic_layer: {s['file']}")
                        if s.get("optional") and s.get("gain_db", 0) > -40:
                            errors.append(f"optional somando por padrao: {s['file']} gain {s.get('gain_db')}")
                        p = pack / s["file"]
                        if not p.exists(): errors.append(f"stem faltando {s['file']}"); continue
                        info = flac_streaminfo(p)
                        if info["sample_rate"] != kit["sample_rate"]: errors.append(f"{s['file']} SR diverge")
                        if info["channels"] != s["channels"]: errors.append(f"{s['file']} canais divergem")
                        if info["frames"] != s["frames"]: errors.append(f"{s['file']} frames divergem")
                    if len(frames) != 1: errors.append(f"{piece['id']}/{art['id']} take desalinhado {frames}")
                    if seen["overhead"] > 1 or seen["room"] > 1:
                        errors.append(f"{piece['id']}/{art['id']} overhead/room duplicado")
                    if layout == "close+room-optional":
                        if seen["close"] < 1: errors.append(f"{piece['id']}/{art['id']} take sem close")
                    elif seen["overhead"] < 1 or seen["room"] < 1:
                        errors.append(f"{piece['id']}/{art['id']} take sem overhead/room")
                    if not (1 <= len(take["stems"]) <= 16):
                        errors.append(f"{piece['id']}/{art['id']} stems={len(take['stems'])}")
            if expect != 128: errors.append(f"{piece['id']}/{art['id']} termina {expect-1}")
    if counts != kit["counts"]: errors.append(f"counts {kit['counts']} x {counts}")
    print(f"pack {pack}: counts={counts} roles={dict(roles)}")
    print(f"RAM float32 {ram*4/1e6:.1f} MB | sem bleed {ram_nb*4/1e6:.1f} MB | "
          f"so default {ram_default*4/1e6:.1f} MB | int16 {ram*2/1e6:.1f} MB")
    if errors:
        print(f"{len(errors)} ERRO(S):"); [print("-", e) for e in errors[:50]]
        return errors
    print("VALIDACAO VERA OK")
    return []

if __name__ == "__main__":
    sys.exit(1 if any(validate(p) for p in sys.argv[1:]) else 0)
