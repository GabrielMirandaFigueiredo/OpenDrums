#!/usr/bin/env python3
"""
OpenDrums — validador de pack convertido (independente do conversor).

Uso: python3 validar_pack.py ~/workspace/opendrums/packs/studio-kit

Confere, sem confiar no conversor:
- kit.json parseia e tem os campos do schema v1 (MOTOR-NOVO.md §4);
- LICENSE.txt e NOTICE.txt presentes, atribuição no manifesto e no NOTICE;
- manifest.sha256 confere arquivo a arquivo (e não há arquivo fora dele,
  exceto prova.wav / relatorio-conversao.json gerados depois);
- camadas de velocity cobrem 1..127 sem buraco/sobreposição em toda
  articulação; takes >= 1 por camada;
- todo stem referenciado existe, é FLAC válido (STREAMINFO), com
  SR/canais/frames iguais aos declarados no kit.json;
- stems de um mesmo take têm o mesmo nº de frames (alinhamento de fase);
- slots apontam para peças existentes; strips dentro de 0..13 e únicas.
Sai com código != 0 e lista de erros se algo falhar.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from converter import flac_streaminfo  # noqa: E402

EXTRA_ALLOWED = {"prova.wav", "relatorio-conversao.json", "manifest.sha256"}


def validate(pack_dir):
    pack = Path(pack_dir).expanduser()
    errors = []
    kit_path = pack / "kit.json"
    if not kit_path.exists():
        return [f"kit.json não encontrado em {pack}"]
    kit = json.loads(kit_path.read_text())

    for field in ["schema_version", "id", "name", "source", "sample_rate",
                  "slots", "pieces", "counts"]:
        if field not in kit:
            errors.append(f"kit.json sem campo '{field}'")
    src = kit.get("source", {})
    for field in ["license_spdx", "attribution", "url", "modifications"]:
        if not src.get(field):
            errors.append(f"kit.json source sem '{field}'")

    for name in ["LICENSE.txt", "NOTICE.txt", "manifest.sha256"]:
        if not (pack / name).exists():
            errors.append(f"{name} faltando no pack")
    if (pack / "NOTICE.txt").exists() and src.get("attribution"):
        notice = (pack / "NOTICE.txt").read_text()
        if src["attribution"].split(".")[0] not in notice:
            errors.append("atribuição do kit.json não aparece no NOTICE.txt")

    # manifest.sha256
    listed = {}
    if (pack / "manifest.sha256").exists():
        for line in (pack / "manifest.sha256").read_text().splitlines():
            if not line.strip():
                continue
            h, rel = line.split("  ", 1)
            listed[rel] = h
        for rel, h in listed.items():
            p = pack / rel
            if not p.exists():
                errors.append(f"manifest lista arquivo inexistente: {rel}")
            elif hashlib.sha256(p.read_bytes()).hexdigest() != h:
                errors.append(f"sha256 diverge: {rel}")
        on_disk = {str(p.relative_to(pack)) for p in pack.rglob("*") if p.is_file()}
        extra = on_disk - set(listed) - EXTRA_ALLOWED
        if extra:
            errors.append(f"arquivos fora do manifest: {sorted(extra)[:10]}")

    piece_ids = {p["id"] for p in kit["pieces"]}
    strips = []
    for slot in kit["slots"]:
        if slot["piece_id"] not in piece_ids:
            errors.append(f"slot {slot['id']} aponta p/ peça inexistente {slot['piece_id']}")
        if not (0 <= slot["strip"] <= 13):
            errors.append(f"slot {slot['id']} strip fora de 0..13: {slot['strip']}")
        strips.append(slot["strip"])
    if len(strips) != len(set(strips)):
        errors.append("strips duplicadas entre slots")

    counts = {"pieces": 0, "articulations": 0, "layers": 0, "takes": 0, "stems": 0}
    ram_frames = 0
    for piece in kit["pieces"]:
        counts["pieces"] += 1
        if not piece["articulations"]:
            errors.append(f"peça {piece['id']} sem articulações")
        for art in piece["articulations"]:
            counts["articulations"] += 1
            expect = 1
            for layer in art["layers"]:
                counts["layers"] += 1
                if layer["vel_min"] != expect:
                    errors.append(f"{piece['id']}/{art['id']}: velocity "
                                  f"{layer['vel_min']} != esperado {expect}")
                expect = layer["vel_max"] + 1
                if not layer["takes"]:
                    errors.append(f"{piece['id']}/{art['id']} camada "
                                  f"{layer['vel_min']}-{layer['vel_max']} sem takes")
                for take in layer["takes"]:
                    counts["takes"] += 1
                    frames = set()
                    roles = [s["role"] for s in take["stems"]]
                    expected = art.get("expected_stems",
                                       piece.get("expected_stems"))
                    if expected:
                        # fonte sem room/overhead (ex.: Karoryfer Rusty/
                        # Unruly): inventar mic e proibido; em vez de
                        # exigir overhead+room, exige o conjunto EXATO
                        # (role+name) declarado pelo conversor em todo
                        # take -- mais forte que presenca de 2 roles.
                        # Variante sem-bleed: expected menos bleed.
                        exp_set = {(e["role"], e["name"]) for e in expected}
                        if not kit.get("includes_bleed_stems"):
                            exp_set = {(r, n) for r, n in exp_set
                                       if r != "bleed"}
                        got = {(s["role"], s["name"]) for s in take["stems"]}
                        if got != exp_set:
                            errors.append(
                                f"{piece['id']}/{art['id']} take stems "
                                f"{sorted(got)} != expected {sorted(exp_set)}")
                        for role in ("overhead", "room"):
                            if roles.count(role) > 1:
                                errors.append(f"{piece['id']}/{art['id']} take com {role} duplicado")
                    elif kit.get("mic_layout") == "close+room-optional":
                        # Brushes (Swirly): fonte sem overhead; close
                        # obrigatorio, room opcional, nenhum duplicado
                        if "close" not in roles:
                            errors.append(f"{piece['id']}/{art['id']} take sem close")
                        for role in ("overhead", "room"):
                            if roles.count(role) > 1:
                                errors.append(f"{piece['id']}/{art['id']} take com {role} duplicado")
                    elif kit.get("mic_layout") == "close-only":
                        # percussão: par estéreo/mono único da fonte = close;
                        # sem overhead/room inventados (sala vem do reverb)
                        if roles != ["close"]:
                            errors.append(f"{piece['id']}/{art['id']} take "
                                          f"close-only com roles {roles}")
                    elif kit.get("mic_layout") == "imported":
                        # kit SFZ do usuario: mics parciais sao legitimos
                        # (motor nao inventa mic); so overhead/room nao duplicam
                        for role in ("overhead", "room"):
                            if roles.count(role) > 1:
                                errors.append(f"{piece['id']}/{art['id']} take com {role} duplicado")
                    elif "overhead" not in roles or "room" not in roles:
                        errors.append(f"{piece['id']}/{art['id']} take sem overhead/room")
                    for stem in take["stems"]:
                        counts["stems"] += 1
                        frames.add(stem["frames"])
                        ram_frames += stem["frames"] * stem["channels"]
                        p = pack / stem["file"]
                        if not p.exists():
                            errors.append(f"stem faltando: {stem['file']}")
                            continue
                        try:
                            info = flac_streaminfo(p)
                        except ValueError as e:
                            errors.append(str(e))
                            continue
                        if info["sample_rate"] != kit["sample_rate"]:
                            errors.append(f"{stem['file']}: SR {info['sample_rate']} "
                                          f"!= {kit['sample_rate']}")
                        if info["channels"] != stem["channels"]:
                            errors.append(f"{stem['file']}: canais {info['channels']} "
                                          f"!= declarado {stem['channels']}")
                        if info["frames"] != stem["frames"]:
                            errors.append(f"{stem['file']}: frames {info['frames']} "
                                          f"!= declarado {stem['frames']}")
                    if len(frames) != 1:
                        errors.append(f"{piece['id']}/{art['id']} take com stems "
                                      f"desalinhados: {frames}")
            if expect != 128:
                errors.append(f"{piece['id']}/{art['id']}: camadas terminam em {expect - 1}")

    if counts != kit["counts"]:
        errors.append(f"counts divergem: manifesto {kit['counts']} × contado {counts}")

    print(f"pack: {pack}")
    print(f"contagens contadas: {counts}")
    print(f"RAM float32 (todos os stems): {ram_frames * 4 / 1e6:.1f} MB")
    if errors:
        print(f"\n{len(errors)} ERRO(S):")
        for e in errors[:50]:
            print(f"- {e}")
        return errors
    print("VALIDAÇÃO OK — estrutura, JSON, FLACs, alinhamento e sha256 conferem.")
    return []


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(1 if validate(sys.argv[1]) else 0)
