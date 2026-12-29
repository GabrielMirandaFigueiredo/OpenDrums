#!/usr/bin/env python3
"""Inspeção somente-leitura de fonte Karoryfer: árvore, LICENSE, SFZs,
regiões por arquivo (keys, samples, opcodes). Não executa código da fonte.
Uso: inspecionar_fonte.py <fontes/slug> [max_exemplos]"""
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sfz_parse import parse_sfz  # noqa: E402

root = Path(sys.argv[1])
print("== commit ==")
print(subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                     capture_output=True, text=True).stdout.strip())
print("== topo ==")
for p in sorted(root.iterdir()):
    if p.name == ".git":
        continue
    n = sum(1 for _ in p.rglob("*") if _.is_file()) if p.is_dir() else 1
    sz = sum(_.stat().st_size for _ in p.rglob("*") if _.is_file()) if p.is_dir() \
        else p.stat().st_size
    print(f"{p.name:40s} arquivos={n:6d} bytes={sz}")
for lic in sorted(root.glob("*[Ll][Ii][Cc]*")) + sorted(root.glob("*[Rr][Ee][Aa][Dd]*")):
    if lic.is_file():
        txt = lic.read_text(errors="replace")
        print(f"\n== {lic.name} ({len(txt)} chars) ==")
        print(txt[:2000])
exts = Counter(p.suffix.lower() for p in root.rglob("*")
               if p.is_file() and ".git" not in p.parts)
print("\n== extensões ==", dict(exts))
sfzs = sorted(p for p in root.rglob("*.sfz") if ".git" not in p.parts)
print(f"\n== {len(sfzs)} SFZ ==")
for s in sfzs:
    print(" ", s.relative_to(root), s.stat().st_size)
for s in sfzs:
    try:
        parsed = parse_sfz(s)
    except Exception as e:
        print(f"\n--- {s.relative_to(root)}: ERRO parse {e}")
        continue
    regs = [r for r in parsed["regions"] if "sample" in r]
    if not regs:
        continue
    keys = Counter()
    for r in regs:
        k = r.get("key") or (f"{r.get('lokey')}-{r.get('hikey')}"
                             if "lokey" in r else "?")
        keys[k] += 1
    opcodes = Counter()
    for r in regs:
        opcodes.update(r.keys())
    print(f"\n--- {s.relative_to(root)}: {len(regs)} regiões c/ sample; "
          f"control={parsed['control']}")
    print("  keys:", dict(sorted(keys.items(), key=lambda kv: str(kv[0]))))
    print("  opcodes:", dict(opcodes.most_common()))
    # padrões de sample: troca dígitos por #
    pats = Counter(re.sub(r"\d+", "#", r["sample"]) for r in regs)
    for pat, n in sorted(pats.items()):
        print(f"    {n:5d}  {pat}")
