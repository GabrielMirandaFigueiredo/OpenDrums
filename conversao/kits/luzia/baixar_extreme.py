#!/usr/bin/env python3
"""Download resumível do aasimonster2_1.zip em 4 ranges paralelos
(servidor aceita Accept-Ranges; conexão única ~20 MB/min).
Reaproveita o prefixo já baixado. Verifica tamanho final exato."""
import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL = "https://drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip"
SIZE = 2416291882
DIR = Path.home() / "workspace/opendrums/fontes/extreme-kit"
ZIP = DIR / "aasimonster2_1.zip"
N = 4


def fetch(part, start, end):
    """Baixa [start,end] p/ part, retomando pelo tamanho atual."""
    while True:
        have = part.stat().st_size if part.exists() else 0
        if have >= end - start + 1:
            return part, have
        with open(part, "ab") as f:
            r = subprocess.run(
                ["curl", "-sS", "--fail", "-r", f"{start + have}-{end}", URL],
                stdout=f)
        if r.returncode != 0:
            print(f"{part.name}: curl rc={r.returncode}, retentando", flush=True)
            continue


def main():
    prefix = ZIP.stat().st_size if ZIP.exists() else 0
    print(f"prefixo existente: {prefix} bytes", flush=True)
    if prefix == SIZE:
        print("zip já completo"); return
    assert prefix < SIZE
    bounds_file = DIR / "partes.json"
    if bounds_file.exists():
        import json
        bounds = json.loads(bounds_file.read_text())
    else:
        step = (SIZE - prefix + N - 1) // N
        bounds = [[prefix + i * step, min(SIZE - 1, prefix + (i + 1) * step - 1)]
                  for i in range(N)]
        import json
        bounds_file.write_text(json.dumps(bounds))
    parts = [DIR / f"parte{i}.bin" for i in range(N)]
    with ThreadPoolExecutor(max_workers=N) as ex:
        for part, have in ex.map(lambda a: fetch(*a), zip(parts, *zip(*bounds))):
            print(part.name, have, flush=True)
    with open(ZIP, "ab") as f:
        for part in parts:
            with open(part, "rb") as t:
                while chunk := t.read(1 << 20):
                    f.write(chunk)
    final = ZIP.stat().st_size
    print(f"tamanho final {final} esperado {SIZE}")
    assert final == SIZE
    for part in parts:
        part.unlink()
    bounds_file.unlink()


if __name__ == "__main__":
    main()
