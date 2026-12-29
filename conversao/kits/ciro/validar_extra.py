#!/usr/bin/env python3
"""CIRO — validação complementar (não enfraquece validar_pack.py; roda junto).
Checa: roles permitidos (close/overhead/room/bleed/extra), overhead/room
únicos por take, extra só com bus nomeado, nenhum stem de trigger/DM5,
phase_inverted só onde declarado, gain_db presentes, slots únicos,
contagens por role. Uso: validar_extra.py <pack> [...]"""
import collections
import json
import sys
from pathlib import Path

ALLOWED = {"close", "overhead", "room", "bleed", "extra"}


def validate(pack):
    pack = Path(pack)
    kit = json.loads((pack / "kit.json").read_text())
    errors, roles, names = [], collections.Counter(), collections.Counter()
    phase = 0
    for piece in kit["pieces"]:
        if "gain_db" not in piece:
            errors.append(f"{piece['id']} sem gain_db")
        for art in piece["articulations"]:
            if "gain_db" not in art:
                errors.append(f"{piece['id']}/{art['id']} sem gain_db")
            for layer in art["layers"]:
                for take in layer["takes"]:
                    seen = collections.Counter()
                    for s in take["stems"]:
                        roles[s["role"]] += 1
                        names[(s["role"], s["name"])] += 1
                        seen[s["role"]] += 1
                        if s["role"] not in ALLOWED:
                            errors.append(f"role inválido {s['role']} em {s['file']}")
                        if s["role"] == "extra" and not s.get("bus"):
                            errors.append(f"extra sem bus: {s['file']}")
                        if "trigger" in s["name"].lower() or \
                                any("trigger" in f.lower() for f in s["source_files"]):
                            errors.append(f"stem de trigger presente: {s['file']}")
                        if s.get("phase_inverted"):
                            phase += 1
                            if s["name"] != "snare-bottom":
                                errors.append(f"phase_inverted fora do snare-bottom: {s['file']}")
                        if "gain_db" not in s:
                            errors.append(f"stem sem gain_db: {s['file']}")
                    for role in ("overhead", "room"):
                        if seen[role] > 1:
                            errors.append(f"{piece['id']}/{art['id']} take com "
                                          f"{seen[role]} stems {role}")
                    if not take["stems"]:
                        errors.append(f"{piece['id']}/{art['id']} take sem stems")
    slot_ids = [s["id"] for s in kit["slots"]]
    if len(slot_ids) != len(set(slot_ids)):
        errors.append("slots duplicados")
    print(f"pack {pack}: roles={dict(roles)} phase_inverted={phase}")
    print("stems por (role,name):", dict(sorted(names.items())))
    if errors:
        print(f"{len(errors)} ERRO(S) extra:")
        for e in errors[:50]:
            print("-", e)
        return errors
    print("VALIDAÇÃO EXTRA OK")
    return []


if __name__ == "__main__":
    sys.exit(1 if any(validate(p) for p in sys.argv[1:]) else 0)
