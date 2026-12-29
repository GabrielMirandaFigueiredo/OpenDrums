#!/usr/bin/env python3
"""CIRO — inspeciona fonte baixada (só leitura de texto/áudio-header).
Uso: inspecionar_fonte.py <dir>"""
import collections
import os
import sys
from pathlib import Path

root = Path(sys.argv[1])
print("root:", root)
for p in sorted(root.iterdir()):
    if p.name == ".git":
        continue
    print(" ", p.name, "dir" if p.is_dir() else p.stat().st_size)
exts = collections.Counter()
total = 0
for dirpath, dirnames, filenames in os.walk(root):
    if ".git" in dirnames:
        dirnames.remove(".git")
    for fn in filenames:
        exts[Path(fn).suffix.lower()] += 1
        total += os.path.getsize(os.path.join(dirpath, fn))
print("arquivos por extensão:", dict(exts.most_common()))
print("bytes sem .git:", total)
for name in ("LICENSE", "LICENSE.txt", "license", "license.txt", "README.md",
             "README.txt", "README"):
    p = root / name
    if p.exists():
        print(f"\n===== {name} ({p.stat().st_size} bytes) =====")
        print(p.read_text(errors="replace")[:4000])
# diretórios com áudio (2 níveis) e contagens
print("\ndiretórios (relativo: nº arquivos diretos):")
for dirpath, dirnames, filenames in os.walk(root):
    if ".git" in dirnames:
        dirnames.remove(".git")
    rel = Path(dirpath).relative_to(root)
    if len(rel.parts) <= 3 and filenames:
        print(f"  {rel}: {len(filenames)} ex: {sorted(filenames)[:3]}")
# SFZ/txt de mapeamento
print("\narquivos .sfz/.txt/.xml (até 80):")
n = 0
for p in sorted(root.rglob("*")):
    if ".git" in p.parts or not p.is_file():
        continue
    if p.suffix.lower() in (".sfz", ".xml") or (
            p.suffix.lower() == ".txt" and p.stat().st_size < 200000):
        print(" ", p.relative_to(root), p.stat().st_size)
        n += 1
        if n >= 80:
            break
