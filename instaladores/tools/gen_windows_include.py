#!/usr/bin/env python3
"""Gera packs.iss.inc (Components+Files do Inno Setup) a partir dos
packs ja preparados (stage_pack.py) em <staged>/packs/<kit-id>.
Sem packs: gera include vazio (instalador so do plugin).
Uso: gen_windows_include.py <staged-packs-dir> <saida.inc>"""
import json, re, sys
from pathlib import Path
staged, out = Path(sys.argv[1]), Path(sys.argv[2])
kits = sorted(p for p in staged.iterdir() if (p / "kit.json").is_file()) if staged.is_dir() else []
lines = ["; GERADO por tools/gen_windows_include.py - nao editar a mao.",
         "[Components]",
         'Name: "plugin"; Description: "Plugin VST3 + standalone"; Types: full compact custom; Flags: fixed']
for k in kits:
    # Inno Setup: Name de componente so aceita letras/digitos/underscore
    # (hifen em "kit_studio-kit" = "Name invalido" no ISCC, v0.1.4).
    comp = "kit_" + re.sub(r"[^A-Za-z0-9_]", "_", k.name)
    kit = json.loads((k / "kit.json").read_text(encoding="utf-8"))
    name = kit.get("name", k.name)
    mb = sum(p.stat().st_size for p in k.rglob("*") if p.is_file()) / 1e6
    # Bleed C: rotulo da variante no componente; Studio sem bleed e o kit
    # incluso leve do instalador principal (fixo, tambem no tipo compact).
    com_bleed = (kit.get("installer_variant") or {}).get("bleed") == "full" \
        or kit.get("includes_bleed_stems") is True
    variante = "com bleed (opt-in)" if com_bleed else "sem bleed"
    if k.name == "studio-kit" and not com_bleed:
        lines.append(f'Name: "{comp}"; Description: "Kit {name} - {variante}, incluso ({mb:.0f} MB)"; Types: full compact custom; Flags: fixed')
    else:
        lines.append(f'Name: "{comp}"; Description: "Kit {name} - {variante} ({mb:.0f} MB)"; Types: full custom')
lines += ["", "[Files]"]
for k in kits:
    comp = "kit_" + re.sub(r"[^A-Za-z0-9_]", "_", k.name)
    lines.append(
        f'Source: "{{#StagedDir}}\\packs\\{k.name}\\*"; '
        f'DestDir: "{{commonappdata}}\\Yaguarete Audio\\OpenDrums\\packs\\{k.name}"; '
        f'Components: {comp}; Flags: recursesubdirs createallsubdirs ignoreversion')
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{len(kits)} kit(s) -> {out}")
