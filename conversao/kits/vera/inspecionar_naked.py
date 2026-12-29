#!/usr/bin/env python3
"""Inspeção somente-leitura da fonte Naked: estrutura, SFZ/region, mics,
camadas/RR por articulação. Não executa nada da fonte."""
import collections, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sfz_parse import parse_sfz

root = Path(sys.argv[1]).expanduser()
files = [p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
print("arquivos:", len(files), "bytes:", sum(p.stat().st_size for p in files))
by_ext = collections.Counter(p.suffix.lower() for p in files)
print("extensões:", dict(by_ext))
print("\n-- não-áudio --")
for p in sorted(files):
    if p.suffix.lower() not in (".flac", ".wav", ".ogg", ".mp3", ".png", ".jpg"):
        print(p.relative_to(root), p.stat().st_size)
audio = [p for p in files if p.suffix.lower() in (".flac", ".wav")]
dirs = collections.Counter(str(p.parent.relative_to(root)) for p in audio)
print("\n-- pastas de áudio (n arquivos) --")
for d, n in sorted(dirs.items()):
    print(n, d)
print("\n-- exemplos de nome por pasta --")
for d in sorted(dirs):
    ex = sorted(p.name for p in audio if str(p.parent.relative_to(root)) == d)[:3]
    print(d, ex)
# SFZs: regiões, samples referenciados, lovel/hivel/seq
for sfz in sorted(p for p in files if p.suffix.lower() == ".sfz"):
    try:
        parsed = parse_sfz(sfz)
    except Exception as e:
        print("\nSFZ ERRO", sfz.relative_to(root), e); continue
    regs = parsed["regions"]
    if not regs:
        print(f"\nSFZ {sfz.relative_to(root)}: 0 regiões, control={parsed['control']}")
        continue
    keys = collections.Counter()
    for r in regs:
        keys[(r.get("lokey"), r.get("hikey"), r.get("key"))] += 1
    print(f"\nSFZ {sfz.relative_to(root)}: {len(regs)} regiões")
    for r in regs[:5]:
        print("  ", {k: r[k] for k in sorted(r) if k in
              ("sample","lokey","hikey","key","lovel","hivel","seq_length",
               "seq_position","lorand","hirand","group","off_by","volume","pan",
               "amp_veltrack","default_path")})
