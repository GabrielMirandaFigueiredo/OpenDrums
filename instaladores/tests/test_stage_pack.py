#!/usr/bin/env python3
"""Teste sintetico do stage_pack.py (sem sample real)."""
import json, subprocess, sys, tempfile
from pathlib import Path
TOOLS = Path(__file__).parent.parent / "tools"
def make_pack(root: Path):
    (root / "audio").mkdir(parents=True)
    stems = []
    for role, name in [("close", "kick-back"), ("bleed", "snare-top"), ("overhead", "oh")]:
        f = f"audio/kick-{role}-{name}.flac"
        (root / f).write_bytes(b"fLaC" + b"\0" * 100)
        stems.append({"role": role, "name": name, "file": f})
    kit = {"id": "mini", "name": "Mini", "includes_bleed_stems": True,
           "counts": {"stems": 3},
           "pieces": [{"id": "kick", "articulations": [{"id": "hit", "layers": [
               {"vel_min": 1, "vel_max": 127, "takes": [{"stems": stems}]}]}]}]}
    (root / "kit.json").write_text(json.dumps(kit))
    (root / "LICENSE.txt").write_text("CC0"); (root / "NOTICE.txt").write_text("n")
with tempfile.TemporaryDirectory() as td:
    td = Path(td); make_pack(td / "mini")
    for bleed, expect in [("full", 3), ("none", 2)]:
        out = subprocess.run([sys.executable, str(TOOLS / "stage_pack.py"),
                              str(td / "mini"), str(td / f"out-{bleed}"),
                              "--bleed", bleed], capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        r = json.loads(out.stdout)
        assert r["stems_kept"] == expect, r
        kit = json.loads((td / f"out-{bleed}" / "kit.json").read_text())
        assert kit["includes_bleed_stems"] is (bleed == "full")
        assert (td / f"out-{bleed}" / "LICENSE.txt").exists()
        assert (td / f"out-{bleed}" / "manifest.sha256").exists()
    print("test_stage_pack OK")
