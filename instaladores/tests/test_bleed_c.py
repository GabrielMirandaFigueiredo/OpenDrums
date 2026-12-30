#!/usr/bin/env python3
"""Testes Bleed C: padrao sem bleed, tamanhos reais, include Windows."""
import json, re, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
import estimate_sizes as es

# Tamanhos reais de CONVERSAO-KITS.md (soma dos itens arredondados)
sem, com, principal = es.totals()
assert abs(sem - 6461.5) < 0.1, sem
assert abs(com - 9276.3) < 0.1, com
assert principal == 331, principal
studio = next(k for k in es.KITS if k["id"] == "studio-kit")
assert (studio["sem_bleed_mb"], studio["com_bleed_mb"]) == (318, 762)
assert {k["id"] for k in es.KITS if not k["has_bleed"]} == {
    "unruly-kit", "brushes-kit", "naked-kit", "percussao",
    "frankensnare", "hat-with-the-phat"}

# stage_pack sem --bleed = sem bleed (padrao Bleed C)
TOOLS = Path(__file__).parent.parent / "tools"
with tempfile.TemporaryDirectory() as td:
    td = Path(td); (td / "mini/audio").mkdir(parents=True)
    stems = []
    for role in ("close", "bleed"):
        f = f"audio/k-{role}.flac"; (td / "mini" / f).write_bytes(b"fLaC" + b"\0" * 10)
        stems.append({"role": role, "name": role, "file": f})
    kit = {"id": "mini", "name": "Mini", "includes_bleed_stems": True,
           "pieces": [{"id": "kick", "articulations": [{"id": "hit", "layers": [
               {"vel_min": 1, "vel_max": 127, "takes": [{"stems": stems}]}]}]}]}
    (td / "mini/kit.json").write_text(json.dumps(kit))
    (td / "mini/LICENSE.txt").write_text("CC0")
    out = subprocess.run([sys.executable, str(TOOLS / "stage_pack.py"),
                          str(td / "mini"), str(td / "out")],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    r = json.loads(out.stdout)
    assert r["bleed"] == "none" and r["stems_kept"] == 1 and r["stems_dropped"] == 1, r

    # gen_windows_include: Studio sem bleed = fixo + compact; com bleed = opt-in
    for variant, expect in (("none", "sem bleed, incluso"), ("full", "com bleed (opt-in)")):
        staged = td / f"staged-{variant}/studio-kit"; staged.mkdir(parents=True)
        k = dict(kit, id="studio-kit", name="Studio Kit",
                 includes_bleed_stems=(variant == "full"),
                 installer_variant={"bleed": variant})
        (staged / "kit.json").write_text(json.dumps(k))
        inc = td / f"packs-{variant}.inc"
        out = subprocess.run([sys.executable, str(TOOLS / "gen_windows_include.py"),
                              str(staged.parent), str(inc)],
                             capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        text = inc.read_text()
        assert expect in text, text
        # Inno Setup: Name so letras/digitos/underscore (hifen = erro
        # "Name invalido" no ISCC, v0.1.4); Components casa com o Name.
        names = re.findall(r'^Name: "([^"]+)"', text, re.M)
        assert names and all(re.fullmatch(r"[A-Za-z0-9_]+", n) for n in names), names
        assert "kit_studio_kit" in names and "Components: kit_studio_kit;" in text, text
        if variant == "none":
            assert "Types: full compact custom; Flags: fixed" in text, text
print("test_bleed_c OK")
