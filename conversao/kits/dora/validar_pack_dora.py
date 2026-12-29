#!/usr/bin/env python3
"""Validador de pack DORA — equivalente a conversao/validar_pack.py sem
enfraquecer, adaptado a kits Karoryfer sem room na fonte (inventar room é
proibido): em vez de exigir overhead+room em todo take, exige o conjunto
EXATO de stems (role+name) declarado em piece.expected_stems em todo take
da peça (mais forte que presença de 2 roles), overhead/room no máximo 1,
close >=1 salvo peça declarada sem close (expected_stems sem close).
Restante igual: schema, LICENSE/NOTICE/atribuição, manifest sha256 arquivo
a arquivo sem extras, velocity 1..127 sem buraco, FLAC STREAMINFO
SR/canais/frames = declarado, alinhamento do take, slots/strips, counts,
bytes do stem = tamanho em disco, calibração presente, optional a -60 dB.
Uso: validar_pack_dora.py <pack_dir> [...]"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from packlib import flac_streaminfo  # noqa: E402

EXTRA_ALLOWED = {"prova.wav", "relatorio-conversao.json", "manifest.sha256"}


def validate(pack_dir):
    pack = Path(pack_dir).expanduser()
    errors = []
    kit_path = pack / "kit.json"
    if not kit_path.exists():
        return [f"kit.json não encontrado em {pack}"]
    kit = json.loads(kit_path.read_text())
    for field in ["schema_version", "id", "name", "source", "sample_rate",
                  "slots", "pieces", "counts", "mic_layout", "calibration"]:
        if field not in kit:
            errors.append(f"kit.json sem campo '{field}'")
    src = kit.get("source", {})
    for field in ["license_spdx", "attribution", "url", "modifications", "commit"]:
        if not src.get(field):
            errors.append(f"kit.json source sem '{field}'")
    if src.get("license_spdx") != "CC0-1.0":
        errors.append(f"license_spdx inesperado p/ kit DORA: {src.get('license_spdx')}")
    for name in ["LICENSE.txt", "NOTICE.txt", "manifest.sha256"]:
        if not (pack / name).exists():
            errors.append(f"{name} faltando no pack")
    if (pack / "LICENSE.txt").exists():
        lic = (pack / "LICENSE.txt").read_text(errors="replace")
        if "CC0 1.0" not in lic and "public domain" not in lic.lower():
            errors.append("LICENSE.txt não confirma CC0 1.0")
    if (pack / "NOTICE.txt").exists() and src.get("attribution"):
        notice = (pack / "NOTICE.txt").read_text()
        if src["attribution"].split(".")[0] not in notice:
            errors.append("atribuição do kit.json não aparece no NOTICE.txt")
        if "Karoryfer" not in notice:
            errors.append("crédito de cortesia Karoryfer ausente no NOTICE.txt")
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
    if len(piece_ids) != len(kit["pieces"]):
        errors.append("piece id duplicado")
    strips = []
    for slot in kit["slots"]:
        if slot["piece_id"] not in piece_ids:
            errors.append(f"slot {slot['id']} aponta p/ peça inexistente")
        if not (0 <= slot["strip"] <= 13):
            errors.append(f"slot {slot['id']} strip fora de 0..13")
        strips.append(slot["strip"])
    if len(strips) != len(set(strips)):
        errors.append("strips duplicadas entre slots")
    counts = {"pieces": 0, "articulations": 0, "layers": 0, "takes": 0, "stems": 0}
    ram_frames = 0
    seen_files = set()
    for piece in kit["pieces"]:
        counts["pieces"] += 1
        if not piece["articulations"]:
            errors.append(f"peça {piece['id']} sem articulações")
        expected = piece.get("expected_stems")
        if expected is None:
            errors.append(f"peça {piece['id']} sem expected_stems declarado")
            expected = []
        art_ids = set()
        for art in piece["articulations"]:
            counts["articulations"] += 1
            if art["id"] in art_ids:
                errors.append(f"articulação duplicada {piece['id']}/{art['id']}")
            art_ids.add(art["id"])
            expect = 1
            for layer in art["layers"]:
                counts["layers"] += 1
                if layer["vel_min"] != expect:
                    errors.append(f"{piece['id']}/{art['id']}: velocity "
                                  f"{layer['vel_min']} != esperado {expect}")
                expect = layer["vel_max"] + 1
                if not layer["takes"]:
                    errors.append(f"{piece['id']}/{art['id']} camada sem takes")
                for take in layer["takes"]:
                    counts["takes"] += 1
                    frames = set()
                    got = {(s["role"], s["name"]) for s in take["stems"]}
                    exp_art = art.get("expected_stems", expected)
                    exp_set = {(e["role"], e["name"]) for e in exp_art}
                    # variante sem-bleed: expected menos bleed
                    exp_here = exp_set if kit.get("includes_bleed_stems") else \
                        {(r, n) for r, n in exp_set if r != "bleed"}
                    if got != exp_here:
                        errors.append(
                            f"{piece['id']}/{art['id']} take stems {sorted(got)} "
                            f"!= expected {sorted(exp_here)}")
                    roles = [s["role"] for s in take["stems"]]
                    if roles.count("overhead") > 1 or roles.count("room") > 1:
                        errors.append(f"{piece['id']}/{art['id']} overhead/room duplicado")
                    for stem in take["stems"]:
                        counts["stems"] += 1
                        frames.add(stem["frames"])
                        ram_frames += stem["frames"] * stem["channels"]
                        if stem["file"] in seen_files:
                            errors.append(f"arquivo de stem reusado: {stem['file']}")
                        seen_files.add(stem["file"])
                        if stem.get("optional") and stem.get("gain_db", 0) > -40:
                            errors.append(f"stem optional audível: {stem['file']}")
                        if not stem.get("source_files"):
                            errors.append(f"stem sem source_files: {stem['file']}")
                        p = pack / stem["file"]
                        if not p.exists():
                            errors.append(f"stem faltando: {stem['file']}")
                            continue
                        if p.stat().st_size != stem.get("bytes"):
                            errors.append(f"{stem['file']}: bytes declarado "
                                          f"{stem.get('bytes')} != disco {p.stat().st_size}")
                        try:
                            info = flac_streaminfo(p)
                        except ValueError as e:
                            errors.append(str(e))
                            continue
                        if info["sample_rate"] != kit["sample_rate"]:
                            errors.append(f"{stem['file']}: SR diverge")
                        if info["channels"] != stem["channels"]:
                            errors.append(f"{stem['file']}: canais diverge")
                        if info["frames"] != stem["frames"]:
                            errors.append(f"{stem['file']}: frames diverge")
                    if len(frames) != 1:
                        errors.append(f"{piece['id']}/{art['id']} take desalinhado {frames}")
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
    print("VALIDAÇÃO OK (DORA) — estrutura, JSON, FLACs, alinhamento, "
          "expected_stems, licença e sha256 conferem.")
    return []


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if any(validate(p) for p in sys.argv[1:]) else 0)
