#!/usr/bin/env python3
"""Zip de dados de fábrica embutido no plugin (presets + grooves).

Uso: make_embedded_data.py --presets <dir> --grooves <dir decodificado>
     --out <opendrums-data.zip>
Estrutura no zip: presets/<kit>/*.json, grooves/biblioteca/** (index +
.mid), grooves/humanizados/*.mid. Ver interface/Source/EmbeddedData.h.
"""
import argparse
import os
import zipfile

FIXED_DATE = (2026, 12, 30, 0, 0, 0)


def add_tree(zf, base, arc_prefix, suffixes):
    count = 0
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if d != "__pycache__"]
        for name in sorted(fn):
            if not name.endswith(suffixes):
                continue
            src = os.path.join(dp, name)
            arc = arc_prefix + "/" + os.path.relpath(src, base)
            info = zipfile.ZipInfo(arc.replace(os.sep, "/"), FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(src, "rb") as fh:
                zf.writestr(info, fh.read())
            count += 1
    return count


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--presets", required=True)
    ap.add_argument("--grooves", required=True,
                    help="pasta grooves decodificada (biblioteca/ + humanizados/)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    total = 0
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as zf:
        total += add_tree(zf, args.presets, "presets", (".json",))
        # Biblioteca: index + .mid bastam em runtime (o JSON de cada
        # variante não é lido pelo plugin; fora p/ não inchar o binário).
        bib = os.path.join(args.grooves, "biblioteca")
        total += add_tree(zf, bib, "grooves/biblioteca", (".mid",))
        index = os.path.join(bib, "index.json")
        info = zipfile.ZipInfo("grooves/biblioteca/index.json", FIXED_DATE)
        info.compress_type = zipfile.ZIP_DEFLATED
        with open(index, "rb") as fh:
            zf.writestr(info, fh.read())
        total += 1
        total += add_tree(zf, os.path.join(args.grooves, "humanizados"),
                          "grooves/humanizados", (".mid",))
    if total == 0:
        raise SystemExit("make_embedded_data: nenhum arquivo (presets/grooves vazios?)")
    print(f"make_embedded_data: {total} arquivos em {args.out}")


if __name__ == "__main__":
    main()
