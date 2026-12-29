#!/usr/bin/env python3
"""CIRO — leitor SFZ somente-leitura (texto): #define, #include, default_path,
herança <global>/<master>/<group>/<region>. Não executa nada da fonte.
Devolve regiões com opcodes resolvidos (macros substituídas) e sample path
absoluto candidato."""
import re
from pathlib import Path


def _read(path):
    return Path(path).read_text(errors="replace")


def expand(path, defines=None, depth=0, root_dir=None):
    """Expande #include/#define recursivamente; devolve texto."""
    if depth > 10:
        raise ValueError(f"#include profundo demais em {path}")
    defines = {} if defines is None else defines
    root_dir = Path(path).parent if root_dir is None else root_dir
    out = []
    for line in _read(path).splitlines():
        stripped = line.strip()
        # comentários // (fora de valores: SFZ não tem // em sample normalmente,
        # mas paths Windows usam \ ; removemos só ' //' precedido de espaço)
        m = re.match(r'#define\s+(\$\w+)\s+(.+)$', stripped)
        if m:
            defines[m.group(1)] = m.group(2).strip()
            continue
        includes = re.findall(r'#include\s+"([^"]+)"', stripped)
        if includes:
            for inc_rel in includes:
                rel = inc_rel.replace("\\", "/")
                inc = Path(path).parent / rel
                if not inc.exists():
                    alt = root_dir / rel
                    if alt.exists():
                        inc = alt
                out.append(expand(inc, defines, depth + 1, root_dir))
            continue
        out.append(line)
    text = "\n".join(out)
    # substitui macros (mais longas primeiro p/ não quebrar prefixos)
    for k in sorted(defines, key=len, reverse=True):
        text = text.replace(k, defines[k])
    return text


HEADER_RE = re.compile(r'<(global|master|group|region|control|curve|effect|midi)>')
OPCODE_RE = re.compile(r'(\w+)=([^\s]+(?:\s(?!\w+=)[^\s]+)*)')


def parse_sfz(path):
    """Regiões: lista de dict opcode->valor (strings), com '_sample_abs'."""
    text = expand(path)
    # remove comentários de linha
    text = re.sub(r'(?m)^\s*//.*$', '', text)
    parts = HEADER_RE.split(text)
    # parts: [pre, header, body, header, body, ...]
    scopes = {"global": {}, "master": {}, "group": {}}
    default_path = ""
    regions = []
    for i in range(1, len(parts) - 1, 2):
        header, body = parts[i], parts[i + 1]
        # opcodes podem vir colados (lovel=1hivel=...): separa conhecidos
        body = re.sub(r"(?<!\s)(lovel|hivel|seq_length|seq_position|sample|"
                      r"key|lokey|hikey|pitch_keycenter|volume|pan|group|"
                      r"off_by|trigger|amp_veltrack|default_path|"
                      r"amp_velcurve_\d+|lochan|hichan|lorand|hirand)=",
                      r" \1=", body)
        kv = {}
        for m in OPCODE_RE.finditer(body):
            kv[m.group(1)] = m.group(2).strip()
        if header == "control":
            if "default_path" in kv:
                default_path = kv["default_path"].replace("\\", "/")
            continue
        if header in scopes:
            scopes[header] = kv
            if header == "global":
                scopes["master"] = {}; scopes["group"] = {}
            elif header == "master":
                scopes["group"] = {}
            continue
        if header == "region":
            merged = {}
            for scope in ("global", "master", "group"):
                merged.update(scopes[scope])
            merged.update(kv)
            sample = merged.get("sample", "").replace("\\", "/")
            if sample:
                cand = Path(path).parent / default_path / sample
                merged["_sample_abs"] = str(cand)
                merged["_sample_rel"] = sample
            regions.append(merged)
    return regions
