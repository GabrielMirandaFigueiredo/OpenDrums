#!/usr/bin/env python3
"""Parser SFZ somente-leitura p/ mapeamento manual DORA (não executa nada da
fonte; só lê texto SFZ). Adaptado de conversao/kits/vera/sfz_parse.py.
Expande #include/#define, herança <global>/<master>/<group>/<region>.
Valores com espaço (sample=...) são cortados no próximo opcode conhecido.
Cada região ganha _sfz_file (arquivo onde o <region> apareceu, p/ resolver
sample relativo) — rastreado por expansão com marcadores."""
import re
from pathlib import Path

OPCODES = set("""sample lovel hivel lokey hikey key pitch_keycenter volume pan
seq_length seq_position lorand hirand group off_by off_mode trigger lochan hichan
amp_veltrack cutoff resonance fil_type tune transpose bend_up bend_down
pitch_veltrack lochanaft hichanaft sw_lokey sw_hikey sw_last sw_down sw_up
sw_previous sw_vel label default_path loop_mode loop_start loop_end offset end
delay ampeg_attack ampeg_decay ampeg_sustain ampeg_release ampeg_hold
ampeg_start width position rt_decay xfin_lovel xfin_hivel xfout_lovel
xfout_hivel xf_velcurve hint_ram_based amplitude amp_keytrack amp_keycenter
pan_keytrack pan_keycenter note_polyphony polyphony note_selfmask amp_random
pitch_random fil_random delay_random offset_random pan_random volume_random
tune_random bend_random global_volume master_volume group_volume
pitchlfo_freq pitchlfo_depth amplfo_freq amplfo_depth fillfo_freq fillfo_depth
eq1_freq eq1_bw eq1_gain eq2_freq eq2_bw eq2_gain eq3_freq eq3_bw eq3_gain
xfin_lokey xfin_hikey xfout_lokey xfout_hikey xf_keycurve""".split())
OP_RE = re.compile(r"(?<![\w$])([a-z][a-z0-9_]*)=")


def _expand(path, seen=None):
    path = Path(path)
    seen = seen or set()
    if path in seen:
        raise ValueError(f"include circular {path}")
    seen = seen | {path}
    text = path.read_text(errors="replace")
    lines = [re.sub(r"(^|\s)//.*$", "", ln) for ln in text.splitlines()]
    text = "\n".join(lines)

    def repl(m):
        inc = m.group(1).strip().strip('"')
        return _expand(path.parent / inc.replace("\\", "/"), seen)

    text = re.sub(r'#include\s+"([^"]+)"', repl, text)
    return text


def parse_opcodes(body):
    hits = [(m.start(), m.group(1), m.end()) for m in OP_RE.finditer(body)
            if m.group(1) in OPCODES or re.fullmatch(
                r"(lo|hi)(cc|hdcc)\d+|set_(hd)?cc\d+|amp_velcurve_\d+|"
                r"on_(lo|hi)cc\d+|ampeg_vel2\w+|locc\d+|hicc\d+", m.group(1))]
    op = {}
    for j, (start, name, end) in enumerate(hits):
        nxt = hits[j + 1][0] if j + 1 < len(hits) else len(body)
        op[name] = body[end:nxt].strip()
    return op


def parse_sfz(path):
    text = _expand(path)
    macros = {}

    def def_repl(m):
        macros[m.group(1)] = m.group(2)
        return ""

    text = re.sub(r"#define\s+(\$\w+)\s+(\S+)", def_repl, text)
    for k, v in macros.items():
        text = text.replace(k, v)
    parts = re.split(r"<(control|global|master|group|region|curve|effect|midi)>", text)
    regions, control = [], {}
    ctx = {"global": {}, "master": {}, "group": {}}
    for i in range(1, len(parts) - 1, 2):
        header, body = parts[i], parts[i + 1]
        op = parse_opcodes(body)
        if header == "control":
            control.update(op)
        elif header == "global":
            ctx = {"global": op, "master": {}, "group": {}}
        elif header == "master":
            ctx["master"] = op
            ctx["group"] = {}
        elif header == "group":
            ctx["group"] = op
        elif header == "region":
            merged = {}
            for lvl in ("global", "master", "group"):
                merged.update(ctx[lvl])
            merged.update(op)
            regions.append(merged)
    return {"control": control, "regions": regions, "macros": macros}
