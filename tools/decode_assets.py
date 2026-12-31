#!/usr/bin/env python3
"""Decodifica os assets binarios versionados como .b64 (texto UTF-8).

Padrao Mr. M: o conector de push do GitHub so aceita UTF-8, entao imagens,
fonte, MIDI e o pacote da biblioteca de grooves vivem no repo como .b64 e
sao decodificados na configuracao do CMake para <build>/decoded/, espelhando
os caminhos do repositorio:

  interface/assets/**/*.b64        -> decoded/interface/assets/**
  grooves/*.mid.b64                -> decoded/grooves/*.mid
  grooves/humanizados/*.mid.b64    -> decoded/grooves/humanizados/*.mid
  grooves/biblioteca.tar.gz.b64    -> decoded/grooves/biblioteca/** (1.729 arquivos)

Tambem copia os JSON vizinhos (manifesto da interface, grooves humanizados)
para a arvore decodificada ficar completa em runtime/dev.

Uso: decode_assets.py --root <raiz do repo> --out <pasta de saida>
"""
import argparse
import base64
import io
import os
import shutil
import tarfile


def decode_b64(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(src, "rb") as fh:
        data = base64.b64decode(fh.read())
    with open(dst, "wb") as fh:
        fh.write(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    out = os.path.abspath(args.out)

    count = 0
    for rel_dir in ("interface/assets", "grooves"):
        base = os.path.join(root, rel_dir)
        if not os.path.isdir(base):
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d != "__pycache__"]
            for name in sorted(fn):
                src = os.path.join(dp, name)
                rel = os.path.relpath(src, root)
                if name.endswith(".b64") and name != "biblioteca.tar.gz.b64":
                    decode_b64(src, os.path.join(out, rel[:-4]))
                    count += 1
                elif name.endswith(".json") and (
                    rel_dir == "interface/assets" or "humanizados" in rel
                ):
                    dst = os.path.join(out, rel)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    count += 1

    bundle = os.path.join(root, "grooves", "biblioteca.tar.gz.b64")
    parts = [bundle + f".part{i:02d}" for i in range(16)
             if os.path.exists(bundle + f".part{i:02d}")]
    if parts or os.path.exists(bundle):
        # Biblioteca expandida v0.1.8: .b64 partido (limite do push).
        raw = base64.b64decode(b"".join(open(x, "rb").read()
                                         for x in parts)
                               if parts else open(bundle, "rb").read())
        dest = os.path.join(out, "grooves")
        os.makedirs(dest, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
            members = tar.getmembers()
            for m in members:
                # So caminhos relativos simples dentro de biblioteca/.
                parts = m.name.split("/")
                if m.name.startswith("/") or ".." in parts or parts[0] != "biblioteca":
                    raise SystemExit(f"caminho inseguro no pacote: {m.name}")
            tar.extractall(dest, members=members, filter="data")
        count += len(members)

    print(f"decode_assets: {count} arquivos em {out}")


if __name__ == "__main__":
    main()
