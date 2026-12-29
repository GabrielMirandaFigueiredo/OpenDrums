#!/usr/bin/env python3
"""Teste do importador SFZ com kit sintético gerado aqui (sem sample de
terceiros): multi-mic, round-robin, camadas com buraco, include/define,
opcode de envelope ignorado-com-aviso e região fora do GM."""
import json
import math
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).parent
SR = 44100


def make_wav(path, freq, seconds=0.25, channels=1, gain=0.5):
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = int(SR * seconds)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(SR)
        data = bytearray()
        for i in range(frames):
            env = math.exp(-i / (SR * 0.06))
            v = int(32767 * gain * env * math.sin(2 * math.pi * freq * i / SR))
            for _ in range(channels):
                data += struct.pack("<h", v)
        w.writeframes(bytes(data))


def main():
    tmp = Path(tempfile.mkdtemp(prefix="sfz-test-"))
    src = tmp / "kit"
    # kick: 2 camadas, close+overhead+room na camada forte
    make_wav(src / "kick_close_soft.wav", 60)
    make_wav(src / "kick_close_hard.wav", 55)
    make_wav(src / "kick_oh_hard.wav", 55, channels=2, gain=0.2)
    make_wav(src / "kick_room_hard.wav", 55, channels=2, gain=0.1)
    # snare: 1 camada com buraco (20-100) e 2 round-robins
    make_wav(src / "snare_rr1.wav", 220)
    make_wav(src / "snare_rr2.wav", 235)
    make_wav(src / "snare_rimshot.wav", 330)
    # hihat fechado/aberto + crash estéreo único + nota fora do GM
    make_wav(src / "hat_closed.wav", 8000, 0.08, gain=0.3)
    make_wav(src / "hat_open.wav", 7000, 0.6, gain=0.3)
    make_wav(src / "crash.wav", 5000, 0.8, channels=2, gain=0.3)
    make_wav(src / "mystery.wav", 440)

    (src / "hats.sfz").write_text(
        "<group> key=42\n<region> sample=hat_closed.wav\n"
        "<group> key=46\n<region> sample=hat_open.wav\n")
    (src / "kit.sfz").write_text(f"""
#define $VEL 100
<control> default_path=
<global> ampeg_release=0.5
<group> key=36
<region> sample=kick_close_soft.wav lovel=1 hivel=64
<region> sample=kick_close_hard.wav lovel=65 hivel=127 volume=-2
<region> sample=kick_oh_hard.wav lovel=65 hivel=127
<region> sample=kick_room_hard.wav lovel=65 hivel=127
<group> key=38 seq_length=2
<region> sample=snare_rr1.wav lovel=20 hivel=$VEL seq_position=1
<region> sample=snare_rr2.wav lovel=20 hivel=$VEL seq_position=2
<group> key=40
<region> sample=snare_rimshot.wav
<group> key=49
<region> sample=crash.wav pan=10
<group> key=60
<region> sample=mystery.wav
#include "hats.sfz"
""")
    out = tmp / "pack"
    subprocess.run([sys.executable, str(HERE / "importar_sfz.py"), "inspect",
                    str(src / "kit.sfz")], check=True, capture_output=True)
    subprocess.run([sys.executable, str(HERE / "importar_sfz.py"), "import",
                    str(src / "kit.sfz"), "--saida", str(out),
                    "--nome", "Kit Sintetico SFZ",
                    "--licenca", "CC0-1.0 (sintetico, gerado no teste)",
                    "--atribuicao", "Kit sintetico do teste do OpenDrums"],
                   check=True)
    kit = json.loads((out / "kit.json").read_text())
    slots = {s["id"] for s in kit["slots"]}
    assert slots == {"kick", "snare", "hihat", "crash1"}, slots
    assert kit["counts"]["pieces"] == 4, kit["counts"]
    report = kit["import_report"]
    assert any(u["key"] == 60 for u in report["unmapped"]), report
    assert "ampeg_release" in report["ignored_sound_changing_opcodes"], report
    assert any("buraco" in w for w in report["warnings"]), report["warnings"]
    snare = next(p for p in kit["pieces"] if p["id"] == "snare")
    hit = next(a for a in snare["articulations"] if a["id"] == "hit")
    assert hit["layers"][0]["vel_min"] == 1 and hit["layers"][0]["vel_max"] == 127
    assert len(hit["layers"][0]["takes"]) == 2, "round-robin"
    kick = next(p for p in kit["pieces"] if p["id"] == "kick")
    hard = kick["articulations"][0]["layers"][1]["takes"][0]["stems"]
    assert {s["role"] for s in hard} == {"close", "overhead", "room"}, hard
    assert len({s["frames"] for s in hard}) == 1, "stems alinhados"

    val = subprocess.run([sys.executable, str(HERE / "validar_pack.py"), str(out)],
                         capture_output=True, text=True)
    print(val.stdout)
    assert val.returncode == 0, val.stdout + val.stderr

    # motor C++ carrega o pack importado (loadPack + validateKit)
    harness = tmp / "load.cpp"
    harness.write_text(
        '#include "opendrums/pack.hpp"\n#include <cstdio>\n'
        'int main(int,char**argv){od2::Kit k;od2::PackReport r;'
        'std::vector<std::string> e;bool ok=od2::loadPack(argv[1],k,r,e);'
        'for(auto&x:e)printf("ERRO %s\\n",x.c_str());'
        'printf("ok=%d pieces=%d takes=%d stems=%d ram=%.1fMB\\n",ok,'
        'r.pieces,r.takes,r.stems,r.decodedBytes/1e6);return ok?0:1;}\n')
    exe = tmp / "load"
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-I", str(HERE.parent / "motor" / "include"),
                    str(harness), "-o", str(exe)], check=True)
    run = subprocess.run([str(exe), str(out)], capture_output=True, text=True)
    print(run.stdout)
    assert run.returncode == 0, run.stdout + run.stderr
    print(f"TESTE IMPORTADOR SFZ OK (pack em {out})")


if __name__ == "__main__":
    main()
