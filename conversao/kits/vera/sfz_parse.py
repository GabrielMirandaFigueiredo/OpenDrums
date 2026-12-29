#!/usr/bin/env python3
"""Parser SFZ somente-leitura p/ mapeamento manual (não executa nada da fonte).
Expande #include/#define, herança <global>/<master>/<group>/<region>.
Valores com espaço (sample=...) são cortados no próximo opcode conhecido."""
import re
from pathlib import Path

OPCODES = set("""sample lovel hivel lokey hikey key pitch_keycenter volume pan
seq_length seq_position lorand hirand group off_by off_mode trigger lochan hichan
amp_veltrack amp_velcurve_1 amp_velcurve_2 amp_velcurve_3 amp_velcurve_4
amp_velcurve_5 amp_velcurve_6 amp_velcurve_7 amp_velcurve_8 cutoff resonance
fil_type tune transpose bend_up bend_down pitch_veltrack lochanaft hichanaft
locc1 hicc1 locc2 hicc2 locc64 hicc64 locc65 hicc65 sw_lokey sw_hikey sw_last
sw_down sw_up sw_previous sw_vel label default_path loop_mode loop_start loop_end
offset end delay ampeg_attack ampeg_decay ampeg_sustain ampeg_release ampeg_hold
ampeg_start ampeg_vel2attack ampeg_vel2decay ampeg_vel2hold ampeg_vel2release
ampeg_vel2sustain ampeg_vel2delay pitchlfo_freq pitchlfo_depth amplfo_freq
amplfo_depth fillfo_freq fillfo_depth eq1_freq eq1_bw eq1_gain eq2_freq eq2_bw
eq2_gain eq3_freq eq3_bw eq3_gain width position rt_decay xfin_lovel xfin_hivel
xfout_lovel xfout_hivel xfin_lokey xfin_hikey xfout_lokey xfout_hikey xf_velcurve
xf_keycurve hint_ram_based set_cc1 set_cc64 set_hdcc1 set_hdcc64 lorand hirand
lohdcc1 hihdcc1 lohdcc64 hihdcc64 lohdcc65 hihdcc65 lohdcc66 hihdcc66
lohdcc67 hihdcc67 lohdcc68 hihdcc68 lohdcc69 hihdcc69 lohdcc70 hihdcc70
lohdcc71 hihdcc71 lohdcc72 hihdcc72 lohdcc73 hihdcc73 lohdcc74 hihdcc74
lohdcc75 hihdcc75 lohdcc76 hihdcc76 lohdcc77 hihdcc77 lohdcc78 hihdcc78
lohdcc79 hihdcc79 lohdcc80 hihdcc80 lohdcc81 hihdcc81 lohdcc82 hihdcc82
lohdcc83 hihdcc83 lohdcc84 hihdcc84 lohdcc85 hihdcc85 lohdcc86 hihdcc86
lohdcc87 hihdcc87 lohdcc88 hihdcc88 lohdcc89 hihdcc89 lohdcc90 hihdcc90
lohdcc91 hihdcc91 lohdcc92 hihdcc92 lohdcc93 hihdcc93 lohdcc94 hihdcc94
lohdcc95 hihdcc95 lohdcc96 hihdcc96 lohdcc97 hihdcc97 lohdcc98 hihdcc98
lohdcc99 hihdcc99 lohdcc100 hihdcc100 lohdcc101 hihdcc101 lohdcc102 hihdcc102
on_locc1 on_hicc1 on_locc64 on_hicc64 note_polyphony polyphony note_selfmask
amp_random pitch_random fil_random delay_random offset_random pan_random
volume_random tune_random bend_random global_volume master_volume group_volume
amplitude amp_keytrack amp_keycenter pan_keytrack pan_keycenter""".split())
# opcodes com sufixo numérico genérico (loccN, set_hdccN, ampeg_...)
OP_RE = re.compile(r"(?<![\w$])([a-z][a-z0-9_]*(?:\$[A-Za-z0-9_]+)?)=")

def _expand(path, seen=None):
    path = Path(path)
    seen = seen or set()
    if path in seen: raise ValueError(f"include circular {path}")
    seen = seen | {path}
    text = path.read_text(errors="replace")
    # comentários // (fora de caminho: heurística — // no início ou após espaço)
    lines = []
    for line in text.splitlines():
        line = re.sub(r"(^|\s)//.*$", "", line)
        lines.append(line)
    text = "\n".join(lines)
    def repl(m):
        inc = m.group(1).strip().strip('"')
        inc_path = (path.parent / inc.replace("\\", "/"))
        return _expand(inc_path, seen)
    text = re.sub(r'#include\s+"([^"]+)"', repl, text)
    return text

def parse_sfz(path):
    text = _expand(path)
    macros = {}
    def def_repl(m):
        macros[m.group(1)] = m.group(2)
        return ""
    text = re.sub(r"#define\s+(\$\w+)\s+(\S+)", def_repl, text)
    for k, v in macros.items():
        text = text.replace(k, v)
    # headers
    parts = re.split(r"<(control|global|master|group|region|curve|effect|midi)>", text)
    # parts: [pre, header, body, header, body, ...]
    regions = []
    ctx = {"global": {}, "master": {}, "group": {}}
    control = {}
    for i in range(1, len(parts)-1, 2):
        header, body = parts[i], parts[i+1]
        op = parse_opcodes(body)
        if header == "control":
            control.update(op)
        elif header == "global":
            ctx = {"global": op, "master": {}, "group": {}}
        elif header == "master":
            ctx["master"] = op; ctx["group"] = {}
        elif header == "group":
            ctx["group"] = op
        elif header == "region":
            merged = {}
            for lvl in ("global", "master", "group"):
                merged.update(ctx[lvl])
            merged.update(op)
            regions.append(merged)
    return {"control": control, "regions": regions, "macros": macros}

def parse_opcodes(body):
    # encontra posições de opcodes conhecidos
    # aceita qualquer opcode token= (incl. sufixos _oncc$MACRO, locc$MACRO);
    # caminhos de sample destas fontes não contêm '='
    hits = [(m.start(), m.group(1), m.end()) for m in OP_RE.finditer(body)]
    op = {}
    for j, (start, name, end) in enumerate(hits):
        nxt = hits[j+1][0] if j+1 < len(hits) else len(body)
        val = body[end:nxt].strip()
        op[name] = val
    return op
