#!/usr/bin/env python3
"""CIRO — gera conversao/relatorios/<kit>.md + .json a partir do pack,
da calibração e das notas manuais (notas-<kit>.json nesta pasta)."""
import collections
import json
import sys
from pathlib import Path

ROOT = Path.home() / "workspace/opendrums"
CIRO = Path(__file__).parent


def mb(n):
    return round(n / 1e6, 1)


def main(kit_id):
    pack = ROOT / "packs" / kit_id
    variant = ROOT / "packs" / f"{kit_id}-sem-bleed"
    kit = json.loads((pack / "kit.json").read_text())
    rep = json.loads((pack / "relatorio-conversao.json").read_text())
    vrep = json.loads((variant / "relatorio-conversao.json").read_text()) \
        if variant.exists() else None
    cal = json.loads((ROOT / f"calibracao/arena-jazz/calibracao-{kit_id}.json")
                     .read_text())
    worst = json.loads((ROOT / f"calibracao/arena-jazz/pior-caso-{kit_id}.json")
                       .read_text())
    notas = json.loads((CIRO / f"notas-{kit_id}.json").read_text())

    roles = collections.Counter()
    piece_rows = []
    for p in kit["pieces"]:
        arts = []
        for a in p["articulations"]:
            takes = sum(len(l["takes"]) for l in a["layers"])
            rr = [len(l["takes"]) for l in a["layers"]]
            arts.append({"id": a["id"], "source": a.get("source_folder") or
                         a.get("source"),
                         "layers": len(a["layers"]), "takes": takes,
                         "rr_por_camada": rr,
                         "vel_ranges": [[l["vel_min"], l["vel_max"]]
                                        for l in a["layers"]]})
            for l in a["layers"]:
                for t in l["takes"]:
                    for s in t["stems"]:
                        roles[s["role"]] += 1
        piece_rows.append({"id": p["id"], "label": p["label"],
                           "alternate_of": p.get("alternate_of"),
                           "gain_db": p["gain_db"], "articulations": arts})

    summary = {
        "kit": kit_id, "name": kit["name"], "date": "2026-12-28",
        "source": kit["source"], "sample_rate": kit["sample_rate"],
        "bit_depth": kit["bit_depth"], "counts": kit["counts"],
        "stems_por_role": dict(roles), "empty_slots": kit["empty_slots"],
        "slots": kit["slots"], "pieces": piece_rows,
        "pack_bytes": rep["pack_bytes"], "pack_mb": mb(rep["pack_bytes"]),
        "pack_bytes_por_role": rep["pack_bytes_por_role"],
        "pack_sem_bleed_bytes": vrep["pack_bytes"] if vrep else None,
        "pack_sem_bleed_mb": mb(vrep["pack_bytes"]) if vrep else None,
        "ram_float32_mb": mb(rep["ram_float32_bytes"]),
        "ram_float32_sem_bleed_mb": mb(rep["ram_float32_sem_bleed_bytes"]),
        "ram_int16_mb": mb(rep["ram_int16_bytes"]),
        "ram_int16_sem_bleed_mb": mb(rep["ram_int16_sem_bleed_bytes"]),
        "stem_write_methods": rep.get("stem_write_methods"),
        "calibration": {"stem_gain_db": cal["stem_gain_db"],
                        "pieces": cal["pieces"], "warnings": cal["warnings"]},
        "worst_case": worst,
        "notas": notas,
    }
    out_json = ROOT / f"conversao/relatorios/{kit_id}.json"
    out_json.write_text(json.dumps(summary, indent=1, ensure_ascii=False))

    L = []
    L.append(f"# Conversão — {kit['name']} (`packs/{kit_id}`), 28/12/2026\n")
    L.append("Frente CIRO (Arena+Jazz), equipe OpenDrums liderada por Zico. "
             "Nada publicado/push. Nenhum código/script da fonte foi executado; "
             "só leitura de áudio/texto SFZ com nossas ferramentas.\n")
    L.append("## Fonte e licença\n")
    L.append(notas["fonte_licenca"] + "\n")
    L.append(f"- Fonte: {kit['source']['url']} (commit `{kit['source']['commit']}`), "
             f"clone shallow em `fontes/{notas['fonte_slug']}/`.")
    L.append(f"- Licença reconfirmada no arquivo baixado: **{kit['source']['license_spdx']}**; "
             "cópia em `LICENSE.txt` do pack (e da variante).")
    L.append(f"- Atribuição: {kit['source']['attribution']}")
    L.append(f"- Modificações: {kit['source']['modifications']}\n")
    L.append("## Mapeamento (manual)\n")
    L.append(notas["mapeamento"] + "\n")
    L.append("| Peça | Articulação | Camadas vel | Takes (RR/camada) |")
    L.append("|---|---|---|---|")
    for p in piece_rows:
        for a in p["articulations"]:
            L.append(f"| {p['id']} | {a['id']} | {a['layers']} | "
                     f"{a['takes']} ({'/'.join(map(str, a['rr_por_camada']))}) |")
    L.append("")
    L.append(notas.get("mapeamento_notas", "") + "\n")
    L.append("## Exclusões e ausências registradas\n")
    for e in notas["exclusoes"]:
        L.append(f"- {e}")
    L.append(f"- Slots vazios: {', '.join(kit['empty_slots']) or 'nenhum'}.\n")
    L.append("## Tamanhos e RAM\n")
    L.append(f"- Pack completo: **{rep['pack_bytes']:,} bytes ({mb(rep['pack_bytes'])} MB)**; "
             f"por role: " + ", ".join(
                 f"{k} {mb(v)} MB" for k, v in sorted(rep["pack_bytes_por_role"].items())) + ".")
    if vrep:
        L.append(f"- Variante sem bleed (`packs/{kit_id}-sem-bleed`, FLACs via "
                 f"hardlinks locais declarados, kit.json/manifest próprios): "
                 f"**{vrep['pack_bytes']:,} bytes ({mb(vrep['pack_bytes'])} MB)**.")
    L.append(f"- RAM se carregar tudo: float32 **{mb(rep['ram_float32_bytes'])} MB** com bleed / "
             f"{mb(rep['ram_float32_sem_bleed_bytes'])} MB sem bleed; int16 "
             f"{mb(rep['ram_int16_bytes'])} MB / {mb(rep['ram_int16_sem_bleed_bytes'])} MB.")
    L.append(f"- Contagens: {kit['counts']['pieces']} peças, "
             f"{kit['counts']['articulations']} articulações, "
             f"{kit['counts']['layers']} camadas, {kit['counts']['takes']} takes, "
             f"{kit['counts']['stems']} stems ({dict(roles)}). "
             f"SR {kit['sample_rate']} Hz, bit depth {kit['bit_depth']} (nativos, sem resample).")
    L.append(f"- Escrita dos stems: {rep.get('stem_write_methods')} "
             "(lossless verificado por hash de PCM onde houve junção/inversão/conversão).\n")
    L.append("## Validação\n")
    for v in notas["validacao"]:
        L.append(f"- {v}")
    L.append("")
    L.append("## Calibração de ganhos (método do Studio)\n")
    L.append("Bleed a −18 dB, overhead/room a −5 dB"
             + notas.get("calibracao_extra", "") +
             "; alvos de pico por família; trims de articulação com teto "
             "[−6, +16] dB; só `gain_db` no kit.json, áudio intocado. "
             "Referência: vel127, camada do topo, mediana dos takes, pan "
             "padrão, faders/master unity, soma como o motor soma. "
             f"Valores máquina em `calibracao/arena-jazz/calibracao-{kit_id}.json`, "
             f"medição em `calibracao/arena-jazz/medicao-{kit_id}.csv`.\n")
    L.append("| Peça (articulação principal) | Pico solo vel127 antes (unity) | "
             "gain_db peça | Pico depois | Pico depois sem bleed | RMS100 depois |")
    L.append("|---|---|---|---|---|---|")
    for pid, e in cal["pieces"].items():
        L.append(f"| {pid} ({e['main_articulation']}) | "
                 f"{e['measured_peak_unity_dbfs']:.2f} dBFS | {e['gain_db']:+.2f} | "
                 f"{e['final_peak_dbfs']:.2f} dBFS | "
                 f"{e['final_peak_sem_bleed_dbfs']:.2f} dBFS | "
                 f"{e['rms100_final_dbfs']:.2f} dBFS |")
    L.append("")
    L.append("Trims de articulação (gain_db, pico final vel127):")
    for pid, e in cal["pieces"].items():
        trims = [f"{aid} {a['gain_db']:+.2f} → {a['final_peak_dbfs']:.2f}"
                 for aid, a in e["articulations"].items()
                 if aid != e["main_articulation"]]
        if trims:
            L.append(f"- {pid}: " + "; ".join(trims))
    if cal["warnings"]:
        L.append("\nAvisos do solver:")
        for w in cal["warnings"]:
            L.append(f"- {w}")
    L.append(f"\nPior caso somado ({', '.join(worst['events'])}, simultâneos, "
             f"pior combo de RR entre {worst['pack']['combos_tested']} testados): "
             f"antes (unity) **{worst['unity']['peak_dbfs']:.2f} dBFS**, depois "
             f"(calibrado) **{worst['pack']['peak_dbfs']:.2f} dBFS** "
             "(pico de amostra renderizado em Python somando os stems como o "
             "motor; true-peak não medido).\n")
    L.append("## Auto-conferência Tito/Severa (item a item)\n")
    for item in notas["checklist"]:
        L.append(f"- {item}")
    L.append("\n## Ressalvas / decisões para Gabriel\n")
    for r in notas["ressalvas"]:
        L.append(f"- {r}")
    L.append("")
    out_md = ROOT / f"conversao/relatorios/{kit_id}.md"
    out_md.write_text("\n".join(L))
    print(f"-> {out_md}\n-> {out_json}")


if __name__ == "__main__":
    main(sys.argv[1])
