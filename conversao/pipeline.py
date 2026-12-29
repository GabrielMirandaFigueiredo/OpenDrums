#!/usr/bin/env python3
"""Pipeline em estágios do OpenDrums (Zico, 28/12/2026 19:56 -03).

Objetivo: eficácia/velocidade sem perder qualidade. A VM tem RAM apertada
(6,8/7,8 GiB usados na auditoria das 19:56) e conversões concorrentes já
variaram de 68 s (Rusty) a 2.926 s (Brushes) por contenção. Portanto:

  download   até 2 simultâneos (rede, pouca CPU)
  conversao  até 2 simultâneas (CPU/RAM; sem-bleed deriva do pack cheio)
  validacao  até 2 simultâneas (hash/FLAC, pode rodar enquanto outra converte)
  render     1 por vez (Blender pesado nunca compete com conversão)
  leve       até 4 (relatório, painel, inspeção de texto)

Uso:
  python3 pipeline.py run --estagio conversao -- python3 converter_x.py ...
  python3 pipeline.py status

Slots são arquivos com flock em /tmp/opendrums-pipeline/; quem não pega
slot espera na fila do estágio (não duplica trabalho nem estoura a RAM).
Nenhum comando é inventado aqui: o pipeline só limita concorrência.
"""
import argparse, fcntl, os, subprocess, sys, time

# Integração (28/12 21:43 -03): build 1 por vez (dentro dele -j2; -j4
# estourava os 7,8 GiB e brigava com swap), preset 2 em paralelo,
# screenshot 1 (display/xvfb), juiz em lote só em marco (2 frentes).
LIMITES = {"download": 2, "conversao": 2, "validacao": 2, "render": 1,
           "leve": 4, "build": 1, "preset": 2, "screenshot": 1, "juiz": 2}
BASE = "/tmp/opendrums-pipeline"


def adquirir(estagio):
    os.makedirs(BASE, exist_ok=True)
    while True:
        for i in range(LIMITES[estagio]):
            caminho = os.path.join(BASE, f"{estagio}-{i}.lock")
            fh = open(caminho, "w")
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fh.write(str(os.getpid())); fh.flush()
                return fh, caminho
            except BlockingIOError:
                fh.close()
        time.sleep(2)


def status():
    os.makedirs(BASE, exist_ok=True)
    for estagio, limite in LIMITES.items():
        ocupados = 0
        for i in range(limite):
            caminho = os.path.join(BASE, f"{estagio}-{i}.lock")
            if not os.path.exists(caminho):
                continue
            fh = open(caminho, "w")
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(fh, fcntl.LOCK_UN)
            except BlockingIOError:
                ocupados += 1
            fh.close()
        print(f"{estagio}: {ocupados}/{limite} slots ocupados")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run")
    run.add_argument("--estagio", choices=sorted(LIMITES), required=True)
    run.add_argument("comando", nargs=argparse.REMAINDER)
    sub.add_parser("status")
    args = ap.parse_args()
    if args.cmd == "status":
        status(); return 0
    comando = args.comando[1:] if args.comando[:1] == ["--"] else args.comando
    if not comando:
        ap.error("informe o comando após --")
    fh, _ = adquirir(args.estagio)
    try:
        return subprocess.call(comando)
    finally:
        fcntl.flock(fh, fcntl.LOCK_UN); fh.close()


if __name__ == "__main__":
    sys.exit(main())
