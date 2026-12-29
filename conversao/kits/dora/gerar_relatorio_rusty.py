#!/usr/bin/env python3
"""Relatório Rusty conversao/relatorios/rusty-kit.{md,json} a partir dos
JSONs de mapeamento/calibração gerados na conversão."""
import json
from pathlib import Path

ROOT = Path.home() / "workspace/opendrums"
D = Path(__file__).parent
mp = json.loads((D / "rusty-mapeamento.json").read_text())
cal = json.loads((D / "calibracao-rusty-kit.json").read_text())
rep, rep2 = mp["report"], mp["report_sem_bleed"]
# bytes finais pós-calibração
rep = json.loads((ROOT / "packs/rusty-kit/relatorio-conversao.json").read_text())
rep2 = json.loads((ROOT / "packs/rusty-kit-sem-bleed/relatorio-conversao.json").read_text())
mb = lambda b: round(b / 1e6, 1)  # noqa: E731

pieces = {}
for s in mp["summary"]:
    pieces.setdefault(s["piece"], []).append(s)

out = {"kit": "rusty-kit", "source": "Big Rusty Drums (Karoryfer Samples)",
       "source_url": "https://github.com/sfzinstruments/karoryfer.big-rusty-drums",
       "commit": mp["commit"], "license_spdx": "CC0-1.0",
       "license_reconfirmed_in_download": True,
       "pack": "packs/rusty-kit", "pack_sem_bleed": "packs/rusty-kit-sem-bleed",
       "hardlinks_locais_sem_bleed": True,
       "counts": rep["counts"], "counts_sem_bleed": rep2["counts"],
       "pack_bytes": rep["pack_bytes"], "pack_bytes_sem_bleed": rep2["pack_bytes"],
       "pack_bytes_por_role": rep["pack_bytes_por_role"],
       "ram_float32_bytes": rep["ram_float32_bytes"],
       "ram_float32_sem_bleed_bytes": rep["ram_float32_sem_bleed_bytes"],
       "ram_int16_bytes": rep["ram_int16_bytes"],
       "ram_int16_sem_bleed_bytes": rep["ram_int16_sem_bleed_bytes"],
       "sample_rate": rep["sample_rate"], "bit_depth": rep["bit_depth"],
       "empty_slots": rep["empty_slots"],
       "stems_padded_silence": rep["stems_padded_silence"],
       "empty_stems": rep["empty_stems"],
       "unused_source_samples": mp["unused_samples"],
       "articulations": mp["summary"], "calibration": cal,
       "validation": "validar_pack_dora.py OK nos dois packs (equivalente ao "
                     "validar_pack.py, expected_stems exato por articulação; "
                     "sem room na fonte, nenhum mic inventado)"}
(ROOT / "conversao/relatorios/rusty-kit.json").write_text(
    json.dumps(out, indent=1, ensure_ascii=False))

lines = []
lines.append("# Rusty Kit (Big Rusty Drums) — conversão 28/12/2026\n")
lines.append(f"Fonte oficial `github.com/sfzinstruments/karoryfer.big-rusty-drums`, "
             f"clone shallow em `fontes/big-rusty-drums/`, commit `{mp['commit']}`. "
             "**Licença reconfirmada no download: CC0 1.0 Universal** "
             "(`LICENSE` da fonte copiado para `LICENSE.txt` do pack; crédito "
             "Karoryfer de cortesia no `NOTICE.txt`). Nenhum código da fonte "
             "executado — só leitura de SFZ texto e áudio. Nada publicado/push.\n")
lines.append("## Resultado\n")
lines.append(f"- `packs/rusty-kit`: **{rep['pack_bytes']} bytes ({mb(rep['pack_bytes'])} MB)**, "
             f"{rep['counts']['pieces']} peças, {rep['counts']['articulations']} articulações, "
             f"{rep['counts']['layers']} camadas, {rep['counts']['takes']} takes, "
             f"{rep['counts']['stems']} stems, {rep['sample_rate']} Hz / {rep['bit_depth']} bits nativos.")
lines.append(f"- Por role: close {mb(rep['pack_bytes_por_role']['close'])} MB · "
             f"overhead {mb(rep['pack_bytes_por_role']['overhead'])} MB · "
             f"bleed {mb(rep['pack_bytes_por_role']['bleed'])} MB. "
             "Bleed = mic da caixa (`sn`) em bumbo/tons (único bleed da fonte; "
             "sem room na fonte, nenhum mic inventado).")
lines.append(f"- `packs/rusty-kit-sem-bleed`: **{rep2['pack_bytes']} bytes "
             f"({mb(rep2['pack_bytes'])} MB)** materializado, "
             f"{rep2['counts']['stems']} stems; localmente `audio/` são "
             "**hardlinks** para o pack principal (declarado; instalador materializa).")
lines.append(f"- RAM tudo carregado: float32 **{mb(rep['ram_float32_bytes'])} MB** com bleed, "
             f"{mb(rep['ram_float32_sem_bleed_bytes'])} MB sem; int16 "
             f"{mb(rep['ram_int16_bytes'])} MB com, {mb(rep['ram_int16_sem_bleed_bytes'])} MB sem. "
             "Alto pelas caudas longas (ride mallet 20,7 s) e overhead estéreo em todo take — "
             "streaming/int16 é decisão de motor/instalador, registrada.")
lines.append("- Slots vazios: splash, cowbell, tambourine. Crash sizzle ocupa crash2; "
             "ride sizzle e stack são peças extras sem slot (trocáveis).")
lines.append(f"- Padding de silêncio: {rep['stems_padded_silence']} stems; stems vazios: "
             f"{len(rep['empty_stems'])}. **Todos os 4.466 samples da fonte usados, 0 não usados.**")
lines.append("- Validação: `conversao/kits/dora/validar_pack_dora.py` OK nos dois packs "
             "(equivalente ao `validar_pack.py` sem enfraquecer: conjunto exato de stems "
             "declarado por articulação em vez de exigir room que a fonte não tem; "
             "manifest sha256, alinhamento, velocity 1–127, licença/atribuição).\n")
lines.append("## Mapeamento (manual, folha SFZ por mic)\n")
lines.append("Baqueta/vassourinha/maço como articulações da mesma peça. Tamanhos reais do "
             "inventário §3 nos metadados (bumbo 24×18, caixa 14×8, tons 14×14/15×15/18×16/22×16, "
             "chimbal 14, crash 17, sizzle crash 17, ride 22, sizzle ride 19, china 18; stack "
             "21+16+14 em `stack_components_in`, `diameter_in` null). Stir/flutter: base e topo "
             "como articulações separadas (`brush-stir-long/-top`, `-short/-top`, `brush-flutter`; "
             "no SFZ o topo entra atrasado, vel≥40, sobre a base — motor sobrepõe, sem mixar nem "
             "duplicar sample; base do flutter no SFZ é o stir-short). Caixa com tom de concerto "
             "RMIF 13\" (`tall-*`) e com tamborine (`prep-*`) preservadas. Chimbal ponta 6 aberturas, "
             "shank 4, brushes 6, pedal/chik/splash/ruídos. Stack e sizzles/china como pratos extras. "
             "Camadas de processamento do SFZ (transpose punch/snap/epic, envelopes, níveis CC) não "
             "foram baked no áudio. Folhas `k_rc_sn/k_sc_sn/k_tc_sn` da fonte apontam para samples "
             "inexistentes e não são usadas pelos maps — clicks do bumbo ficam close+overhead.\n")
lines.append("| Peça | Articulações (camadas×RR) |")
lines.append("|---|---|")
for pid, arts in pieces.items():
    desc = "; ".join(f"{a['articulation']} ({a['layers']}×{a['rr_per_layer'][0]})"
                     for a in arts)
    lines.append(f"| {pid} | {desc} |")
lines.append("\n## Calibração de ganhos (método Studio)\n")
lines.append("Mapa de mic: close 0 · snare-bottom −5 · overhead −5 · bleed −18 dB. "
             "Pico mediano da camada do topo (vel127) → alvo por peça; articulações com "
             "offset relativo e teto de trim [−6,+16] dB. Áudio intocado, só `gain_db` "
             "no `kit.json` + manifest atualizado. Valores em "
             "`conversao/kits/dora/calibracao-rusty-kit.json`.\n")
lines.append("| Peça | gain_db | pico solo vel127 antes (unity) → depois | RMS100 depois |")
lines.append("|---|---|---|---|")
for pid, e in cal["pieces"].items():
    main = e["articulations"][e["main_articulation"]]
    lines.append(f"| {pid} ({e['main_articulation']}) | {e['gain_db']:+.2f} | "
                 f"{e['peak_antes_unity_dbfs']:.2f} → {main['peak_final_dbfs']:.2f} dBFS | "
                 f"{main['rms100_final_dbfs']:.2f} |")
wc_a, wc_d = cal["worst_case_antes_unity"], cal["worst_case_depois"]
lines.append(f"\nPior caso vel127 ({'+'.join(wc_d['pieces'])}): antes pico "
             f"{wc_a['peak_dbfs']:.2f} dBFS ({wc_a['true_peak_dbtp_approx4x']:.2f} dBTP aprox. 4×) → "
             f"depois **{wc_d['peak_dbfs']:.2f} dBFS ({wc_d['true_peak_dbtp_approx4x']:.2f} dBTP)**. "
             "Nenhuma articulação acima de −6 dBFS no pico final mediano.\n")
lines.append("## Auto-conferência Tito/Severa\n")
lines.append("- **Tito (completude):** 13 peças/104 articulações conferidas folha a folha contra "
             "`Programs/mappings/*_map*.sfz`; 4.466/4.466 samples usados; camadas/RR medidos no "
             "SFZ (kick 14 camadas, caixa centro 10, ride bow 10×3 RR etc.), não inferidos. "
             "Slots vazios e peças sem slot nomeados.")
lines.append("- **Severa (licença/clipping/caráter):** CC0 reconfirmado no LICENSE baixado e "
             "guardado no pack; sem normalização/EQ/resample/trim (FLAC copiado bit a bit, WAV "
             "stir/flutter → FLAC lossless verificado por PCM); clipping de unity (+4,54 dBFS no "
             "pior caso, bumbo solo +3,84) resolvido só com ganhos; trims no teto registrados no "
             "JSON (ex.: brush-release/stir-long +16, ainda suaves por desenho; clicks/mallet de "
             "tom −6). RMS100 de pratos/chimbal abaixo dos tambores é caráter de pico da fonte, "
             "não achatamento — julgamento final de ouvido é de Gabriel.")
(ROOT / "conversao/relatorios/rusty-kit.md").write_text("\n".join(lines) + "\n")
print("relatorios/rusty-kit.md+json escritos")
