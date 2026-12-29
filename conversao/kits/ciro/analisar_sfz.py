#!/usr/bin/env python3
"""CIRO — resume programas SFZ de uma fonte: regiões por key, dirs de sample,
sufixos, lovel/hivel/seq, volume/pan opcodes. Só leitura de texto.
Uso: analisar_sfz.py <arquivo.sfz> [...]"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sfz import parse_sfz  # noqa: E402

for arg in sys.argv[1:]:
    regions = parse_sfz(arg)
    print(f"\n===== {arg}: {len(regions)} regiões =====")
    keys = collections.Counter(r.get("key") or
                               f"{r.get('lokey')}-{r.get('hikey')}" for r in regions)
    print("keys:", dict(sorted(keys.items(), key=lambda x: str(x[0]))))
    dirs = collections.Counter()
    suffix = collections.Counter()
    vols = collections.Counter()
    for r in regions:
        s = r.get("_sample_rel", "")
        parts = s.split("/")
        dirs["/".join(parts[:-1])] += 1
        base = parts[-1]
        m = re.search(r"([_-][A-Za-z]+)\.[^.]+$", base)
        suffix[m.group(1) if m else "(sem sufixo)"] += 1
        if "volume" in r:
            vols[r["volume"]] += 1
    print("dirs de sample:")
    for d, n in dirs.most_common(40):
        print(f"  {n:5d} {d}")
    print("sufixos:", dict(suffix.most_common(20)))
    print("volume opcodes:", dict(vols.most_common(20)))
    for r in regions[:3]:
        print("ex:", {k: v for k, v in r.items() if not k.startswith("_")},
              r.get("_sample_rel"))
