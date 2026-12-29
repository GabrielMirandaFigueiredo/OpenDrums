#!/usr/bin/env python3
"""Tamanhos REAIS dos packs por variante (Bleed C).

Fonte unica: kit_sizes.json, transcrito de CONVERSAO-KITS.md
(28/12/2026, packs convertidos e validados). Substitui a antiga
extrapolacao do piloto Studio. Nome do arquivo mantido por
compatibilidade com README/RELATORIO.

Bleed C (decisao de Gabriel): padrao SEM bleed, com bleed e opt-in
kit a kit; Studio incluso leve sem bleed (318 MB) no instalador
principal. Kits com has_bleed=false nao tem stems de bleed na fonte:
variante unica.
"""
import json
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "kit_sizes.json").read_text(encoding="utf-8"))
KITS = DATA["kits"]
PLUGIN_MB = DATA["plugin_mb_aprox"]


def totals():
    sem = sum(k["sem_bleed_mb"] for k in KITS)
    com = sum(k["com_bleed_mb"] for k in KITS)
    studio = next(k for k in KITS if k.get("incluso_sem_bleed"))
    return sem, com, PLUGIN_MB + studio["sem_bleed_mb"]


if __name__ == "__main__":
    print(f"{'kit':38} {'sem bleed (padrao)':>18} {'com bleed (opt-in)':>18}")
    for k in KITS:
        nota = "" if k["has_bleed"] else "  (fonte sem bleed)"
        print(f"{k['name']:38} {k['sem_bleed_mb']:15.1f} MB {k['com_bleed_mb']:15.1f} MB{nota}")
    sem, com, principal = totals()
    print(f"{'TOTAL packs (11 kits+perc.+bibliotecas)':38} {sem:15.1f} MB {com:15.1f} MB")
    print(f"Com plugin (~{PLUGIN_MB} MB): tudo sem bleed {sem + PLUGIN_MB:.1f} MB; "
          f"tudo com bleed {com + PLUGIN_MB:.1f} MB.")
    print(f"Instalador principal (plugin + Studio sem bleed): ~{principal:.0f} MB "
          "antes da compressao final (FLAC: ganho ~0-3%).")
    print("Nota: soma dos itens arredondados de CONVERSAO-KITS.md; o total "
          "publicado la (~6.471 MB sem bleed) difere ~10 MB por arredondamento.")
