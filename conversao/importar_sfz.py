#!/usr/bin/env python3
"""
OpenDrums — protótipo de importador SFZ do usuário -> pack interno.

Uso:
  python3 importar_sfz.py inspect kit.sfz
  python3 importar_sfz.py import kit.sfz --saida ~/.../packs/meu-kit \
      --nome "Meu Kit" --licenca "declarada pelo usuario" \
      --atribuicao "Samples do usuario" [--mapeamento mapa.json]

Escopo do protótipo (ver IMPORTAR-SFZ.md): SFZ de bateria "one-shot"
(regiões por tecla/velocity/round-robin), convertendo para o mesmo pack
kit.json + audio/*.flac dos kits de fábrica. Não é um player SFZ geral:
envelopes, filtros, LFOs, keyswitches e condições de CC são reportados
como ignorados, nunca fingidos.
"""
import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# tecla GM -> (slot, família, strip, choke, articulação padrão, openness)
GM = {
    35: ("kick", "kick", 0, 0, "hit", None),
    36: ("kick", "kick", 0, 0, "hit", None),
    37: ("snare", "snare", 1, 0, "sidestick", None),
    38: ("snare", "snare", 1, 0, "hit", None),
    40: ("snare", "snare", 1, 0, "rimshot", None),
    41: ("floor", "tom", 5, 0, "hit", None),
    43: ("floor", "tom", 5, 0, "hit", None),
    42: ("hihat", "hihat", 6, 1, "closed", 0.0),
    44: ("hihat", "hihat", 6, 1, "pedal", 0.0),
    45: ("tom3", "tom", 4, 0, "hit", None),
    46: ("hihat", "hihat", 6, 1, "open", 1.0),
    47: ("tom2", "tom", 3, 0, "hit", None),
    48: ("tom2", "tom", 3, 0, "hit", None),
    49: ("crash1", "cymbal", 7, 2, "hit", None),
    50: ("tom1", "tom", 2, 0, "hit", None),
    51: ("ride", "cymbal", 9, 4, "hit", None),
    52: ("china", "cymbal", 11, 5, "hit", None),
    53: ("ride", "cymbal", 9, 4, "bell", None),
    54: ("tambourine", "perc", 13, 0, "hit", None),
    55: ("splash", "cymbal", 10, 6, "hit", None),
    56: ("cowbell", "perc", 12, 0, "hit", None),
    57: ("crash2", "cymbal", 8, 3, "hit", None),
    59: ("ride", "cymbal", 9, 4, "hit", None),
}

# dicas de articulação no nome do sample/grupo (só refinam dentro da peça)
ART_HINTS = [
    (r"rimshot|rim[_ -]?shot", "rimshot"),
    (r"side[_ -]?stick|sidestick|cross[_ -]?stick", "sidestick"),
    (r"bell", "bell"),
    (r"edge|shank", "edge"),
    (r"choke|grab|mute", "choke"),
    (r"pedal|foot|chick", "pedal"),
    (r"semi|half|loose", "semi-open"),
    (r"open", "open"),
    (r"closed|tight", "closed"),
    (r"brush", "brush"),
    (r"mallet", "mallet"),
]
OPENNESS = {"closed": 0.0, "pedal": 0.0, "semi-open": 0.5, "open": 1.0}

MIC_HINTS = [
    (r"overhead|over[_ -]?head|[_/ -]oh[_/ .-]|ohl|ohr", "overhead"),
    (r"room|ambience|ambient|[_/ -]amb[_/ .-]|ambl|ambr", "room"),
    (r"bleed", "bleed"),
    (r"close|direct|dry|top|bottom|front|back|inside|outside", "close"),
]

SUPPORTED = {
    "sample", "default_path", "key", "lokey", "hikey", "pitch_keycenter",
    "lovel", "hivel", "seq_length", "seq_position", "group", "off_by",
    "off_mode", "volume", "pan", "tune", "transpose", "offset", "end",
    "trigger", "lorand", "hirand", "amp_veltrack", "output",
}
# opcodes que mudam o som de forma que o pack não representa: reportar alto
SOUND_CHANGING = {
    "ampeg_attack", "ampeg_decay", "ampeg_sustain", "ampeg_release",
    "cutoff", "resonance", "fil_type", "loop_mode", "loop_start",
    "loop_end", "pitchlfo_depth", "amplfo_depth", "eq1_gain", "eq2_gain",
    "eq3_gain", "sw_lokey", "sw_hikey", "sw_last", "on_locc", "on_hicc",
    "delay", "delay_random", "rt_decay",
}

OPCODE_RE = re.compile(r"(?<![\w$])([A-Za-z][\w]*)\s*=")
HEADER_RE = re.compile(r"<(control|global|master|group|region|curve|effect)>")


def slug(text, fallback="kit"):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text or fallback


def read_sfz(path, defines=None, seen=None):
    """Lê SFZ com #include/#define; devolve (regiões herdadas, opcodes, avisos)."""
    path = Path(path)
    defines = {} if defines is None else defines
    seen = set() if seen is None else seen
    warnings = []
    if path.resolve() in seen:
        return [], Counter(), [f"include circular ignorado: {path}"]
    seen.add(path.resolve())
    text = path.read_text(errors="replace")
    # comentários // até o fim da linha (sem quebrar caminhos com //)
    text = re.sub(r"(?m)(?<!:)//.*$", "", text)

    regions = []
    opcodes = Counter()
    # escopos herdáveis: control -> global -> master -> group -> region
    scopes = {"control": {}, "global": {}, "master": {}, "group": {}}
    current = None  # (header, dict acumulado)

    def flush():
        nonlocal current
        if current and current[0] == "region":
            regions.append(dict(current[1]))
        current = None

    # tokeniza preservando #include/#define e headers
    pos = 0
    for m in re.finditer(r"#include\s+\"([^\"]+)\"|#define\s+(\$\w+)\s+(\S+)|"
                         r"<(control|global|master|group|region|curve|effect)>",
                         text):
        chunk = text[pos:m.start()]
        if current is not None:
            _absorb(chunk, current[1], opcodes)
        pos = m.end()
        if m.group(1):  # #include
            inc = (path.parent / m.group(1).replace("\\", "/"))
            if inc.exists():
                sub, sub_op, sub_warn = read_sfz(inc, defines, seen)
                # regiões do include herdam os escopos vigentes aqui
                base = {}
                for name in ("control", "global", "master", "group"):
                    base.update(scopes[name])
                for r in sub:
                    merged = dict(base)
                    merged.update(r)
                    regions.append(merged)
                opcodes.update(sub_op)
                warnings += sub_warn
            else:
                warnings.append(f"include nao encontrado: {m.group(1)}")
        elif m.group(2):  # #define
            defines[m.group(2)] = m.group(3)
        else:
            header = m.group(4)
            flush()
            if header in scopes:
                # novo escopo zera os escopos abaixo dele
                order = ["control", "global", "master", "group"]
                for name in order[order.index(header):]:
                    scopes[name] = {}
                current = (header, scopes[header])
            elif header == "region":
                merged = {}
                for name in ("control", "global", "master", "group"):
                    merged.update(scopes[name])
                current = ("region", merged)
            else:
                warnings.append(f"header <{header}> ignorado (sem suporte)")
                current = (header, {})
    if current is not None:
        _absorb(text[pos:], current[1], opcodes)
    flush()

    for r in regions:
        for k, v in list(r.items()):
            for var, val in defines.items():
                v = v.replace(var, val)
            r[k] = v
        r["_sfz_dir"] = str(path.parent)
    return regions, opcodes, warnings


def _absorb(chunk, target, opcodes):
    matches = list(OPCODE_RE.finditer(chunk))
    for i, m in enumerate(matches):
        name = m.group(1).lower()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(chunk)
        value = chunk[m.end():end].strip()
        target[name] = value
        opcodes[name] += 1


def region_key(r):
    if "key" in r:
        return int(float(r["key"]))
    lo = int(float(r.get("lokey", 0)))
    hi = int(float(r.get("hikey", 127)))
    center = r.get("pitch_keycenter")
    if center is not None:
        return int(float(center))
    if lo == hi:
        return lo
    return None  # faixa larga sem centro: precisa de mapeamento do usuário


def mic_role(r):
    hay = (r.get("sample", "") + " " + r.get("group_label", "")).lower()
    for pattern, role in MIC_HINTS:
        if re.search(pattern, hay):
            return role
    return "close"


def articulation_for(slot, default_art, r):
    hay = r.get("sample", "").lower()
    for pattern, art in ART_HINTS:
        if re.search(pattern, hay):
            if slot == "hihat" and art in OPENNESS:
                return art
            if slot == "snare" and art in ("rimshot", "sidestick", "brush"):
                return art
            if slot in ("ride", "crash1", "crash2", "splash", "china") and \
                    art in ("bell", "edge", "choke", "mallet"):
                return art
    return default_art


def plan(sfz_path, mapping=None):
    """Analisa o SFZ e devolve o plano de importação (sem converter áudio)."""
    mapping = mapping or {}
    regions, opcodes, warnings = read_sfz(sfz_path)
    pieces = {}          # slot -> dict da peça
    unmapped = []
    ignored_sound = sorted(set(opcodes) & SOUND_CHANGING)
    unknown = sorted(set(opcodes) - SUPPORTED - SOUND_CHANGING)

    for r in regions:
        if "sample" not in r:
            continue
        if r.get("trigger", "attack") not in ("attack", "first", "legato"):
            warnings.append(f"trigger={r['trigger']} nao suportado: regiao fora")
            continue
        key = region_key(r)
        override = mapping.get(str(key)) if key is not None else None
        if override:
            slot = override["slot"]
            family, strip, choke = override.get("family", slot), \
                override.get("strip", -1), override.get("choke_group", 0)
            art = override.get("articulation", "hit")
            openness = override.get("openness")
        elif key in GM:
            slot, family, strip, choke, art, openness = GM[key]
            art = articulation_for(slot, art, r)
            if slot == "hihat":
                openness = OPENNESS.get(art, openness)
        else:
            unmapped.append({"key": key, "sample": r["sample"],
                             "lokey": r.get("lokey"), "hikey": r.get("hikey")})
            continue
        piece = pieces.setdefault(slot, {
            "id": slot, "family": family, "label": slot, "slot": slot,
            "strip": strip, "choke_group": choke, "articulations": {}})
        a = piece["articulations"].setdefault(
            art, {"id": art, "openness": openness, "regions": []})
        a["regions"].append(r)

    # agrupa regiões em camadas/takes/stems
    for piece in pieces.values():
        for art in piece["articulations"].values():
            takes = defaultdict(list)   # (vel_min, vel_max, seq) -> stems
            for r in art["regions"]:
                vel = (int(float(r.get("lovel", 1))),
                       int(float(r.get("hivel", 127))))
                seq = int(float(r.get("seq_position", 1)))
                takes[(vel, seq)].append(r)
            layers = defaultdict(list)
            for (vel, seq), stems in sorted(takes.items()):
                layers[vel].append((seq, stems))
            art["layers"] = _normalize_layers(layers, warnings,
                                              f"{piece['id']}/{art['id']}")
            del art["regions"]
    return {"pieces": pieces, "unmapped": unmapped, "warnings": warnings,
            "opcodes": dict(opcodes), "ignored_sound_changing": ignored_sound,
            "unknown_opcodes": unknown, "region_count": len(regions)}


def _normalize_layers(layers, warnings, where):
    """Camadas precisam cobrir 1..127 sem buraco (validador do pack).
    Buracos são fechados estendendo a camada vizinha e reportados."""
    if not layers:
        return []
    ranges = sorted(layers)
    fixed = []
    for i, (lo, hi) in enumerate(ranges):
        new_lo = 1 if i == 0 else fixed[-1][1] + 1
        new_hi = 127 if i == len(ranges) - 1 else hi
        if (new_lo, new_hi) != (lo, hi):
            warnings.append(
                f"{where}: camada {lo}-{hi} estendida p/ {new_lo}-{new_hi} "
                f"(buraco de velocity na fonte)")
        fixed.append((new_lo, new_hi))
    return [{"vel_min": lo, "vel_max": hi,
             "takes": [stems for _, stems in sorted(layers[rng])]}
            for rng, (lo, hi) in zip(ranges, fixed)]


def audio_info(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=sample_rate,channels,bits_per_sample",
         "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    data = json.loads(out)
    stream = data["streams"][0]
    return {"sample_rate": int(stream["sample_rate"]),
            "channels": int(stream["channels"]),
            "duration": float(data["format"]["duration"])}


def convert_stem(src, dest, region, target_frames=None):
    """Converte um stem p/ FLAC aplicando offset/end/tune/pan da região.
    Volume NÃO é baked: vira gain_db do stem (reversível no mixer)."""
    filters = []
    offset = int(float(region.get("offset", 0)))
    end = region.get("end")
    info = audio_info(src)
    if offset:
        filters.append(f"atrim=start_sample={offset}")
    if end is not None and int(float(end)) > offset:
        filters.append(f"atrim=end_sample={int(float(end)) - offset}")
    tune = float(region.get("tune", 0)) / 100.0 + float(region.get("transpose", 0))
    if tune:
        ratio = 2 ** (tune / 12.0)
        filters.append(f"asetrate={info['sample_rate']}*{ratio:.6f}")
        filters.append(f"aresample={info['sample_rate']}")
    pan = float(region.get("pan", 0)) / 100.0
    if pan and info["channels"] == 1:
        left = math.cos((pan + 1) * math.pi / 4)
        right = math.sin((pan + 1) * math.pi / 4)
        filters.append(f"pan=stereo|c0={left:.4f}*c0|c1={right:.4f}*c0")
    if target_frames:
        filters.append(f"apad=whole_len={target_frames}")
        filters.append(f"atrim=end_sample={target_frames}")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src)]
    if filters:
        cmd += ["-af", ",".join(filters)]
    cmd += ["-c:a", "flac", "-compression_level", "8", str(dest)]
    subprocess.run(cmd, check=True)
    return audio_info(dest)


def import_pack(sfz_path, out_dir, name, license_text, attribution,
                mapping=None):
    sfz_path = Path(sfz_path).expanduser()
    out_dir = Path(out_dir).expanduser()
    planned = plan(sfz_path, mapping)
    if not planned["pieces"]:
        raise SystemExit("nenhuma regiao mapeavel (ver inspect/unmapped)")
    (out_dir / "audio").mkdir(parents=True, exist_ok=True)

    counts = Counter()
    sample_rates = set()
    pieces_json, slots_json = [], []
    for slot in sorted(planned["pieces"], key=lambda s: planned["pieces"][s]["strip"]):
        piece = planned["pieces"][slot]
        counts["pieces"] += 1
        slots_json.append({"id": slot, "family": piece["family"],
                           "strip": piece["strip"],
                           "choke_group": piece["choke_group"],
                           "piece_id": slot})
        arts_json = []
        for art in piece["articulations"].values():
            counts["articulations"] += 1
            layers_json = []
            for layer in art["layers"]:
                counts["layers"] += 1
                takes_json = []
                for take_idx, stems in enumerate(layer["takes"], 1):
                    counts["takes"] += 1
                    # 1ª passagem: converte e mede; 2ª iguala frames do take
                    converted = []
                    for stem_idx, r in enumerate(stems, 1):
                        src = _resolve_sample(r)
                        role = mic_role(r)
                        fname = (f"{slot}-{art['id']}-v{layer['vel_min']:03d}-"
                                 f"{layer['vel_max']:03d}-t{take_idx:02d}-"
                                 f"{role}-{stem_idx}.flac")
                        dest = out_dir / "audio" / fname
                        info = convert_stem(src, dest, r)
                        frames = round(info["duration"] * info["sample_rate"])
                        converted.append((r, dest, fname, role, info, frames))
                        sample_rates.add(info["sample_rate"])
                    target = max(c[5] for c in converted)
                    stems_json = []
                    for r, dest, fname, role, info, frames in converted:
                        if frames != target:  # pad de silêncio = alinhamento
                            info = convert_stem(_resolve_sample(r), dest, r,
                                                target_frames=target)
                            frames = target
                        counts["stems"] += 1
                        stems_json.append({
                            "role": role, "name": role, "file": f"audio/{fname}",
                            "channels": info["channels"], "frames": frames,
                            "gain_db": float(r.get("volume", 0)),
                            "source_files": [r["sample"]]})
                    takes_json.append({"stems": stems_json})
                layers_json.append({"vel_min": layer["vel_min"],
                                    "vel_max": layer["vel_max"],
                                    "takes": takes_json})
            art_json = {"id": art["id"], "layers": layers_json}
            if art["openness"] is not None:
                art_json["openness"] = art["openness"]
            arts_json.append(art_json)
        pieces_json.append({"id": slot, "family": piece["family"],
                            "label": piece["label"], "finish_id": "imported",
                            "articulations": arts_json})

    if len(sample_rates) != 1:
        planned["warnings"].append(
            f"sample rates mistos {sorted(sample_rates)}: pack declara o maior; "
            "motor usa SR por take, validador atual exige SR unico")
    kit = {
        "schema_version": 1,
        "id": slug(name),
        "name": name,
        "mic_layout": "imported",
        "source": {
            "name": f"SFZ importado pelo usuario: {sfz_path.name}",
            "url": "local",
            "license_spdx": license_text,
            "attribution": attribution,
            "modifications": "Importado pelo OpenDrums: regioes SFZ convertidas "
                             "para pack interno (FLAC), mapeamento GM, volume "
                             "como gain_db, tune/pan/offset aplicados na conversao.",
        },
        "sample_rate": max(sample_rates),
        "slots": slots_json,
        "pieces": pieces_json,
        "counts": dict(counts),
        "import_report": {
            "region_count": planned["region_count"],
            "unmapped": planned["unmapped"],
            "warnings": planned["warnings"],
            "ignored_sound_changing_opcodes": planned["ignored_sound_changing"],
            "unknown_opcodes": planned["unknown_opcodes"],
        },
    }
    (out_dir / "kit.json").write_text(json.dumps(kit, indent=1, ensure_ascii=False))
    (out_dir / "LICENSE.txt").write_text(
        f"Licenca declarada pelo usuario na importacao: {license_text}\n"
        "O OpenDrums nao verifica nem redistribui este kit; o uso e "
        "responsabilidade de quem importou.\n")
    (out_dir / "NOTICE.txt").write_text(attribution + "\n")
    lines = []
    for p in sorted(out_dir.rglob("*")):
        if p.is_file() and p.name != "manifest.sha256":
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            lines.append(f"{h}  {p.relative_to(out_dir)}")
    (out_dir / "manifest.sha256").write_text("\n".join(lines) + "\n")
    return kit


def _resolve_sample(region):
    sample = region["sample"].replace("\\", "/")
    base = Path(region.get("_sfz_dir", "."))
    default = region.get("default_path", "").replace("\\", "/")
    for cand in (base / default / sample, base / sample, Path(sample)):
        if cand.exists():
            return cand
    raise SystemExit(f"sample nao encontrado: {sample} (base {base})")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("inspect")
    pi.add_argument("sfz")
    pi.add_argument("--mapeamento")
    pm = sub.add_parser("import")
    pm.add_argument("sfz")
    pm.add_argument("--saida", required=True)
    pm.add_argument("--nome", required=True)
    pm.add_argument("--licenca", required=True,
                    help="licenca declarada pelo usuario (obrigatoria)")
    pm.add_argument("--atribuicao", required=True)
    pm.add_argument("--mapeamento")
    args = ap.parse_args()
    mapping = json.loads(Path(args.mapeamento).read_text()) if args.mapeamento else None
    if args.cmd == "inspect":
        planned = plan(args.sfz, mapping)
        summary = {
            "regioes": planned["region_count"],
            "pecas": {slot: {a: len(art["layers"]) for a, art in
                             p["articulations"].items()}
                      for slot, p in planned["pieces"].items()},
            "nao_mapeadas": planned["unmapped"],
            "avisos": planned["warnings"],
            "opcodes_que_mudam_som_ignorados": planned["ignored_sound_changing"],
            "opcodes_desconhecidos": planned["unknown_opcodes"],
        }
        print(json.dumps(summary, indent=1, ensure_ascii=False))
    else:
        kit = import_pack(args.sfz, args.saida, args.nome, args.licenca,
                          args.atribuicao, mapping)
        print(f"pack importado: {args.saida} counts={kit['counts']}")
        for w in kit["import_report"]["warnings"]:
            print("aviso:", w)


if __name__ == "__main__":
    main()
