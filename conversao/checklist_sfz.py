#!/usr/bin/env python3
"""Checklist executável da importação SFZ (frente Tito/Severa, 28/12/2026).

Cada item cobra o requisito de PRODUÇÃO (IMPORTAR-SFZ.md) do protótipo
atual (importar_sfz.py). OK = cumpre; FALHA = protótipo não cumpre (o
importador C++ tem que corrigir — sair != 0 é o esperado enquanto houver
FALHA); DEPENDE = só existe no importador C++/UX, não dá p/ executar aqui.

Uso: python3 conversao/checklist_sfz.py
Não toca em conversao/kits/, packs/ nem fontes/: tudo em diretório temp.
"""
import importlib.util
import json
import math
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("importar_sfz", HERE / "importar_sfz.py")
imp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(imp)

RESULTS = []


def check(item, status, detail=""):
    RESULTS.append((item, status, detail))
    print(f"[{status:7}] {item}" + (f" — {detail}" if detail else ""))


def make_wav(path, freq=440, seconds=0.1, channels=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    sr = 44100
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(sr)
        frames = b"".join(
            struct.pack("<h", int(16000 * math.sin(2 * math.pi * freq * i / sr)))
            for i in range(int(sr * seconds)) for _ in range(channels))
        w.writeframes(frames)


def plan_of(tmp, text, files=("a.wav",)):
    src = tmp / "kit"
    src.mkdir(parents=True, exist_ok=True)
    for f in files:
        make_wav(src / f)
    (src / "kit.sfz").write_text(text)
    return imp.plan(src / "kit.sfz"), src


def cli(*args):
    return subprocess.run([sys.executable, str(HERE / "importar_sfz.py"), *args],
                          capture_output=True, text=True)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="sfz-checklist-"))

    # 1. Mapeamento GM completo (tecla -> slot)
    esperado = {35: "kick", 36: "kick", 37: "snare", 38: "snare", 40: "snare",
                41: "floor", 42: "hihat", 43: "floor", 44: "hihat", 45: "tom3",
                46: "hihat", 47: "tom2", 48: "tom2", 49: "crash1", 50: "tom1",
                51: "ride", 52: "china", 53: "ride", 54: "tambourine",
                55: "splash", 56: "cowbell", 57: "crash2", 59: "ride"}
    texto = "".join(f"<region> key={k} sample=a.wav\n" for k in esperado)
    plano, _ = plan_of(tmp / "gm", texto)
    obtidos = {s for s in plano["pieces"]}
    check("mapeamento GM tecla->slot", "OK" if obtidos == set(esperado.values())
          else "FALHA", f"slots={sorted(obtidos)}")
    # articulações por tecla: 40 rimshot, 37 sidestick, 53 bell, 44 pedal
    arts = {slot: set(p["articulations"]) for slot, p in plano["pieces"].items()}
    check("articulacoes GM (rimshot/sidestick/bell/pedal)",
          "OK" if {"rimshot", "sidestick"} <= arts["snare"] and "bell" in arts["ride"]
          and "pedal" in arts["hihat"] else "FALHA", str(arts))

    # 2. Não mapeadas: fora do GM, faixa larga sem centro, override do usuário
    plano, _ = plan_of(tmp / "unmapped",
                       "<region> key=39 sample=a.wav\n"          # hand clap
                       "<region> key=60 sample=a.wav\n"
                       "<region> lokey=30 hikey=40 sample=a.wav\n")
    check("regioes nao mapeadas reportadas (39/60/faixa larga)",
          "OK" if len(plano["unmapped"]) == 3 and not plano["pieces"] else "FALHA",
          f"unmapped={plano['unmapped']}")
    src = tmp / "unmapped" / "kit"
    plano2 = imp.plan(src / "kit.sfz",
                      {"60": {"slot": "cowbell", "family": "perc", "strip": 12}})
    check("mapeamento manual (--mapeamento) resolve nao mapeada",
          "OK" if "cowbell" in plano2["pieces"] else "FALHA")
    plano, _ = plan_of(tmp / "trigger",
                       "<region> key=38 sample=a.wav trigger=release\n")
    check("trigger=release fora + aviso",
          "OK" if not plano["pieces"] and plano["warnings"] else "FALHA",
          str(plano["warnings"]))

    # 3. Opcodes ignorados reportados (os que mudam o som, alto)
    plano, _ = plan_of(tmp / "opcodes",
                       "<global> ampeg_release=0.5 cutoff=800 loop_mode=loop_sustain\n"
                       "<region> key=38 sample=a.wav sw_last=24 on_locc1=64 "
                       "delay=0.1 xyz_foo=3\n")
    ign = set(plano["ignored_sound_changing"])
    check("opcodes que mudam som reportados",
          "OK" if {"ampeg_release", "cutoff", "loop_mode", "sw_last", "delay"} <= ign
          else "FALHA", f"ignorados={sorted(ign)}")
    check("on_loccN reportado como ignorado-que-muda-som",
          "OK" if any(o.startswith("on_locc") for o in ign) else "FALHA",
          f"desconhecidos={plano['unknown_opcodes']} (on_locc1 cai aqui)")
    check("opcode desconhecido reportado",
          "OK" if "xyz_foo" in plano["unknown_opcodes"] else "FALHA")
    # lorand/hirand: IMPORTAR-SFZ.md promete round-robin aproximado com aviso
    plano, _ = plan_of(tmp / "rand",
                       "<region> key=38 sample=a.wav lorand=0 hirand=0.5\n"
                       "<region> key=38 sample=b.wav lorand=0.5 hirand=1\n",
                       files=("a.wav", "b.wav"))
    takes = plano["pieces"]["snare"]["articulations"]["hit"]["layers"][0]["takes"]
    check("lorand/hirand vira round-robin com aviso",
          "OK" if len(takes) == 2 and plano["warnings"] else "FALHA",
          f"takes={len(takes)} stems_no_take={len(takes[0])} avisos={plano['warnings']}")

    # 4. Multi-mic e kit estéreo simples
    plano, _ = plan_of(tmp / "mic",
                       "<region> key=36 sample=kick_close.wav\n"
                       "<region> key=36 sample=kick_oh.wav\n"
                       "<region> key=36 sample=kick_room.wav\n"
                       "<region> key=36 sample=snare_bleed.wav\n",
                       files=("kick_close.wav", "kick_oh.wav", "kick_room.wav",
                              "snare_bleed.wav"))
    stems = plano["pieces"]["kick"]["articulations"]["hit"]["layers"][0]["takes"][0]
    roles = sorted(imp.mic_role(r) for r in stems)
    check("multi-mic close/overhead/room/bleed no mesmo take",
          "OK" if roles == ["bleed", "close", "overhead", "room"] else "FALHA",
          str(roles))
    plano, _ = plan_of(tmp / "micdup",
                       "<region> key=36 sample=kick_oh_l.wav\n"
                       "<region> key=36 sample=kick_oh_r.wav\n",
                       files=("kick_oh_l.wav", "kick_oh_r.wav"))
    check("overhead duplicado detectado no plano (motor rejeita o pack)",
          "FALHA" if not plano["warnings"] else "OK",
          f"avisos={plano['warnings']} (2 stems overhead no take passam no plano)")

    # 5. Licença/atribuição obrigatórias
    _, src = plan_of(tmp / "lic", "<region> key=36 sample=a.wav\n")
    r = cli("import", str(src / "kit.sfz"), "--saida", str(tmp / "lic" / "out"),
            "--nome", "X")
    check("sem --licenca/--atribuicao a CLI recusa",
          "OK" if r.returncode != 0 else "FALHA", f"exit={r.returncode}")
    r = cli("import", str(src / "kit.sfz"), "--saida", str(tmp / "lic" / "out2"),
            "--nome", "X", "--licenca", "", "--atribuicao", "")
    kit = {}
    if (tmp / "lic" / "out2" / "kit.json").exists():
        kit = json.loads((tmp / "lic" / "out2" / "kit.json").read_text())
    check("licenca/atribuicao vazias recusadas",
          "OK" if r.returncode != 0 else "FALHA",
          f"exit={r.returncode} license_spdx={kit.get('source', {}).get('license_spdx')!r}")

    # 6. Caminho fora da pasta escolhida bloqueado (produção)
    fora = tmp / "fora"
    make_wav(fora / "segredo.wav")
    _, src = plan_of(tmp / "escape", "<region> key=36 sample=../../fora/segredo.wav\n")
    r = cli("import", str(src / "kit.sfz"), "--saida", str(tmp / "escape" / "out"),
            "--nome", "X", "--licenca", "CC0", "--atribuicao", "teste")
    check("sample ../ fora da pasta bloqueado",
          "OK" if r.returncode != 0 else "FALHA",
          f"exit={r.returncode} (protótipo resolve relativo e importa)")
    _, src = plan_of(tmp / "escape2",
                     f"<region> key=36 sample={fora / 'segredo.wav'}\n")
    r = cli("import", str(src / "kit.sfz"), "--saida", str(tmp / "escape2" / "out"),
            "--nome", "X", "--licenca", "CC0", "--atribuicao", "teste")
    check("sample com caminho absoluto bloqueado",
          "OK" if r.returncode != 0 else "FALHA", f"exit={r.returncode}")
    (tmp / "escape3").mkdir(exist_ok=True)
    (tmp / "escape3" / "externo.sfz").write_text("<region> key=36 sample=a.wav\n")
    _, src = plan_of(tmp / "escape3", '#include "../externo.sfz"\n')
    plano = imp.plan(src / "kit.sfz")
    check("#include fora da pasta bloqueado",
          "OK" if not plano["pieces"] else "FALHA",
          f"pecas={list(plano['pieces'])}")

    # 7. Falha no meio / cancelamento: nada parcial, nada velho misturado
    _, src = plan_of(tmp / "partial",
                     "<region> key=36 sample=a.wav\n"
                     "<region> key=38 sample=nao-existe.wav\n")
    out = tmp / "partial" / "out"
    r = cli("import", str(src / "kit.sfz"), "--saida", str(out),
            "--nome", "X", "--licenca", "CC0", "--atribuicao", "teste")
    restos = sorted(p.name for p in out.rglob("*") if p.is_file()) if out.exists() else []
    check("falha no meio nao deixa pack parcial",
          "OK" if r.returncode != 0 and not restos else "FALHA",
          f"exit={r.returncode} restos={restos}")
    _, src = plan_of(tmp / "stale", "<region> key=36 sample=a.wav\n")
    out = tmp / "stale" / "out"
    (out / "audio").mkdir(parents=True)
    make_wav(out / "audio" / "velho.flac")  # resto de importação anterior
    r = cli("import", str(src / "kit.sfz"), "--saida", str(out),
            "--nome", "X", "--licenca", "CC0", "--atribuicao", "teste")
    manifesto = (out / "manifest.sha256").read_text() if (out / "manifest.sha256").exists() else ""
    check("reimportar sobre pack velho nao mistura arquivo stale",
          "OK" if r.returncode == 0 and "velho.flac" not in manifesto else "FALHA",
          "velho.flac entrou no manifesto" if "velho.flac" in manifesto else "")
    check("cancelamento da conversao (progresso + abortar sem parcial)",
          "DEPENDE", "protótipo não tem cancelamento; importador C++/UX")

    # 8. Plano honesto antes de converter
    plano, _ = plan_of(tmp / "missing", "<region> key=36 sample=sumiu.wav\n",
                       files=())
    check("inspect reporta sample ausente antes de converter",
          "OK" if plano["warnings"] else "FALHA",
          f"pecas={list(plano['pieces'])} avisos={plano['warnings']}")
    try:
        plano, _ = plan_of(tmp / "malformed", "<region> key=abc sample=a.wav\n")
        check("SFZ malformado vira erro legivel", "FALHA", "não levantou nem avisou")
    except Exception as e:  # noqa: BLE001 - é exatamente o que estamos medindo
        check("SFZ malformado vira erro legivel", "FALHA",
              f"exceção crua {type(e).__name__}: {e}")
    plano, _ = plan_of(tmp / "overlap",
                       "<region> key=38 sample=a.wav lovel=1 hivel=100\n"
                       "<region> key=38 sample=b.wav lovel=50 hivel=127\n",
                       files=("a.wav", "b.wav"))
    layers = plano["pieces"]["snare"]["articulations"]["hit"]["layers"]
    faixas = [(l["vel_min"], l["vel_max"]) for l in layers]
    check("camadas sobrepostas reportadas sem encolher em silencio",
          "OK" if faixas == [(1, 100), (50, 127)] else "FALHA",
          f"faixas={faixas} avisos={plano['warnings']}")

    # 9. Depende do importador C++/UX (não executável no protótipo)
    for item, why in [
        ("assistente 3 passos: plano -> mapeamento editavel -> conversao",
         "UX; protótipo tem inspect/import + --mapeamento"),
        ("kit importado no browser 'Meus kits' + sprite generico", "UX/interface"),
        ("conversao sem ffmpeg (JUCE WAV/AIFF/FLAC/OGG) na thread de carga",
         "importador C++; protótipo usa ffmpeg"),
        ("merge de varios .sfz por mic / keyswitch basico", "robustez v1.x"),
        ("preset com kit importado ausente -> aviso + Studio Kit",
         "processor: coberto por processor/tests/test_processor.cpp (59 checks)"),
    ]:
        check(item, "DEPENDE", why)

    falhas = [r for r in RESULTS if r[1] == "FALHA"]
    print(f"\n{len(RESULTS)} itens: "
          f"{sum(1 for r in RESULTS if r[1] == 'OK')} OK, "
          f"{len(falhas)} FALHA, "
          f"{sum(1 for r in RESULTS if r[1] == 'DEPENDE')} DEPENDE")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
