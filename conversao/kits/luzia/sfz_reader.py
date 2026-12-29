#!/usr/bin/env python3
"""Luzia — leitor SFZ genérico (texto; nada baixado é executado).

Pronto p/ Frankensnare/Hat quando Gabriel autorizar o checkout das
fontes sinalizadas na verificação de risco (28/12/2026). Suporta
#include, <group>/<region> com herança de opcodes, $variáveis simples
via #define, e devolve regiões com sample/lovel/hivel/seq_*/group/
off_by/key/volume/pan. O mapeamento peça→articulação continua manual
(tabela por biblioteca), como manda conversao/README.md.
"""
import re
from pathlib import Path


def _expand(path, seen=None):
    seen = seen or set()
    path = Path(path)
    if path in seen:
        return ""
    seen.add(path)
    text = path.read_text(errors="replace")
    out = []
    for line in text.splitlines():
        m = re.match(r'\s*#include\s+"([^"]+)"', line)
        if m:
            out.append(_expand(path.parent / m.group(1), seen))
        else:
            out.append(line)
    return "\n".join(out)


def parse_sfz(path):
    text = _expand(path)
    defines = dict(re.findall(r"#define\s+(\$\w+)\s+(\S+)", text))
    for k, v in defines.items():
        text = text.replace(k, v)
    text = re.sub(r"//[^\n]*", "", text)
    regions, group = [], {}
    # tokens: <header> ou opcode=valor (valor pode ter espaços só em sample=)
    tokens = re.findall(r"<(\w+)>|(\w+)=([^\s<]+(?: [^=\s<]+(?=\s+\w+=|\s*<|$))*)",
                        text)
    current = None
    for header, key, val in tokens:
        if header:
            if header == "group":
                group = {}
                current = group
            elif header == "region":
                current = dict(group)
                regions.append(current)
            else:
                current = {}
            continue
        if current is not None and key:
            current[key] = val.strip()
    for r in regions:
        for k in ("lovel", "hivel", "seq_length", "seq_position", "key",
                  "lokey", "hikey", "group", "off_by"):
            if k in r:
                try:
                    r[k] = int(float(r[k]))
                except ValueError:
                    pass
        r.setdefault("lovel", 1)
        r.setdefault("hivel", 127)
        r.setdefault("seq_length", 1)
        r.setdefault("seq_position", 1)
    return regions
