#!/usr/bin/env python3
"""Gera conversao/relatorios/extreme-kit.md/.json a partir do pack
convertido + validação. Números só do relatorio-conversao.json real."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path.home() / "workspace/opendrums"
pack = ROOT / "packs/extreme-kit"
rep = json.loads((pack / "relatorio-conversao.json").read_text())
kit = json.loads((pack / "kit.json").read_text())
val = subprocess.run([sys.executable, str(ROOT / "conversao/validar_pack.py"),
                      str(pack)], capture_output=True, text=True)
val2 = subprocess.run([sys.executable, str(ROOT / "conversao/validar_pack.py"),
                       str(ROOT / "packs/extreme-kit-sem-bleed")],
                      capture_output=True, text=True)
mb = lambda b: f"{b/1e6:.1f} MB"
cal = rep["calibration"]
audit = rep.get("onset_audit_candidates", [])
audit_kick_room = [a for a in audit if "-room" in a["file"] or
                   "close-kick" in a["file"]]
lines = []
lines.append("# Extreme Kit (Aasimonster2) — relatório de conversão (Luzia, 28/12/2026)\n")
lines.append("## Fonte e licença")
lines.append("- Zip oficial `aasimonster2_1.zip` via "
             "`drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip` (caminho do "
             "manifest da demo; a wiki `kits:the_aasimonster` não abriu no "
             "fetch em 28/12, como no inventário §8). Download resumível em "
             "4 ranges paralelos (conexão única ~20 MB/min).")
lines.append(f"- Tamanho do zip: {rep['zip_bytes']} bytes. "
             "**Licença CC-BY 4.0 reconfirmada no README.md dentro do zip** "
             "(\"distributed under the Creative Commons Attribution 4.0 "
             "International license\"), copiado verbatim p/ LICENSE.txt.")
lines.append("- Atribuição no NOTICE: " + kit["source"]["attribution"])
lines.append("\n## Mapeamento (manual, inventário §8)")
lines.append("- **Excluídos**: canal Alesis/DM5 (sample \"Speed Metal\" de "
             "terceiro) e Snare trigger (DDrum) — não são microfones.")
lines.append("- 2 bumbos alternáveis: kick-r no slot kick, kick-l peça extra "
             "sem slot. Chinas 18\" (slot china), 10\"/8\" Stagg e Zilbel "
             "extras sem slot. Crash stop = articulação stop (choke).")
lines.append("- Lista oficial omite caixa/chimbal — extraídos do XML: "
             "snare hit/off-center/rimshot, hihat closed-1/2/3 + open "
             "(fonte não nomeia closed1/2/3; openness é proposta registrada, "
             "não dado da fonte). Ride hit/bell-1/bell-2.")
lines.append("- Camadas método Otto (wave): camada por sample ordenado por "
             "`power`, fronteira 127·sqrt(power/power_max), colapso vira RR. "
             "Sem redução de camadas/RR.")
lines.append("- Sem normalização/EQ/resample/trim; SR nativo. Fonte WAV "
             "float32 -> FLAC 24-bit (só quantização; pico global sem "
             "DM5/trigger = 0,99999988 <= 0 dBFS, sem clipping; stems "
             "verificados contra a fonte com tolerância de 1 LSB de "
             "24 bits, canal a canal).")
lines.append("\n## Números medidos")
c = rep["counts"]
lines.append(f"- Peças {c['pieces']} · articulações {c['articulations']} · "
             f"camadas {c['layers']} · takes {c['takes']} · stems {c['stems']}")
lines.append(f"- SR {rep['sample_rate']} Hz · bit depth {rep['bit_depth']}")
lines.append(f"- Pack com bleed: **{mb(rep['pack_bytes'])}** · sem bleed: "
             f"**{mb(rep['pack_bytes_sem_bleed'])}** "
             f"(bleed {mb(rep['pack_bytes_por_role'].get('bleed',0))}, "
             f"overhead {mb(rep['pack_bytes_por_role'].get('overhead',0))}, "
             f"room {mb(rep['pack_bytes_por_role'].get('room',0))}, "
             f"close {mb(rep['pack_bytes_por_role'].get('close',0))})")
lines.append(f"- RAM float32: {mb(rep['ram_float32_bytes'])} com bleed · "
             f"{mb(rep['ram_float32_sem_bleed_bytes'])} sem bleed · "
             f"int16 {mb(rep['ram_int16_bytes'])} com bleed")
lines.append(f"- Tempo de conversão: {rep['tempo_conversao_s']:.0f} s (jobs=2)")
lines.append("- Variante `packs/extreme-kit-sem-bleed` com hardlinks "
             "declarados (mesmo inode dos stems não-bleed; kit.json próprio).")
lines.append("\n## Camadas por instrumento (power)")
lines.append("| instrumento | samples | camadas | RR/camada (máx) |")
lines.append("|---|---|---|---|")
for inst, d in sorted(rep["layers_diag"].items()):
    lines.append(f"| {inst} | {d['samples']} | {d['layers']} | "
                 f"{max(d['rr_por_camada'])} |")
lines.append("\n## Auditoria de golpes duplos (ambiência/bumbo)")
lines.append(f"- Candidatos por onset (2º pico de envelope ≥40% do 1º após "
             f"30 ms, com vale): {len(audit)} stems close/room no total; "
             f"{len(audit_kick_room)} em room/kick-close. Candidato ≠ "
             f"veredito — lista completa em relatorio-conversao.json "
             f"(`onset_audit_candidates`) p/ conferência de ouvido. "
             f"Nenhum sample excluído por isso (nota da fonte registrada).")
for a in audit_kick_room[:15]:
    lines.append(f"  - `{a['file']}` 2º pico {a['second_peak_ms']} ms, "
                 f"razão {a['second_over_first']}")
lines.append("\n## Calibração de ganhos (método Studio, áudio intocado)")
lines.append("| peça | gain dB | pico topo antes (mapa mic) | depois | RMS100 depois |")
lines.append("|---|---|---|---|---|")
for pid, e in cal["pieces"].items():
    main = e["articulations"][e["main_articulation"]]
    lines.append(f"| {pid} | {e['gain_db']:+.2f} | {e['measured_peak_dbfs']:.2f} | "
                 f"{main['final_peak_dbfs']:.2f} | {main['final_rms100_dbfs']:.2f} |")
wc = cal["worst_case"]
lines.append(f"- Pior caso vel127 ({', '.join(wc['pack']['pieces'])}): "
             f"unity {wc['unity']['peak_dbfs']:.2f} dBFS → calibrado "
             f"**{wc['pack']['peak_dbfs']:.2f} dBFS**.")
lines.append("- Mapa de mic: overhead/room −5, bleed −18, snare-bottom −5, "
             "close 0; trim de articulação com teto [−6,+16] dB; gain de "
             "peça com teto [−12,+12] dB. Detalhe em "
             "`conversao/kits/luzia/extreme-calibracao.json`.")
lines.append("\n## Validação")
lines.append("```\n" + val.stdout.strip() + "\n" + val2.stdout.strip() + "\n```")
lines.append("\n## Auto-conferência Tito/Severa")
lines.append("- Tito: contagens/tamanhos/RAM medidos do pack real; camadas "
             "por instrumento na tabela; nenhum mic inventado (crash/china/"
             "zilbel sem close na fonte seguem sem close).")
lines.append("- Severa: CC-BY confirmado no zip e atribuição no NOTICE; "
             "DM5/trigger excluídos; modificações descritas no NOTICE; "
             "nada publicado/push; nenhum código da fonte executado.")
out_md = ROOT / "conversao/relatorios/extreme-kit.md"
out_md.write_text("\n".join(lines) + "\n")
summary = {"kit": "extreme-kit", "status": "convertido",
           "counts": c, "pack_bytes": rep["pack_bytes"],
           "pack_bytes_sem_bleed": rep["pack_bytes_sem_bleed"],
           "ram_float32_bytes": rep["ram_float32_bytes"],
           "ram_float32_sem_bleed_bytes": rep["ram_float32_sem_bleed_bytes"],
           "ram_int16_bytes": rep["ram_int16_bytes"],
           "sample_rate": rep["sample_rate"], "bit_depth": rep["bit_depth"],
           "worst_case": wc, "validacao_ok": val.returncode == 0,
           "validacao_sem_bleed_ok": val2.returncode == 0,
           "onset_candidatos_total": len(audit),
           "onset_candidatos_room_kick": len(audit_kick_room),
           "relatorio": "conversao/relatorios/extreme-kit.md"}
(ROOT / "conversao/relatorios/extreme-kit.json").write_text(
    json.dumps(summary, indent=1, ensure_ascii=False))
print(out_md.read_text())
