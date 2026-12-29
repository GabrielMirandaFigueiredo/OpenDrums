#!/usr/bin/env python3
"""VERA — gera conversao/relatorios/<kit>.md/.json a partir do pack +
calibracao + mapeamento. Uso: gerar_relatorio.py brushes|naked
Texto especifico por kit fica em NOTAS abaixo (manual, conferido)."""
import json, sys
from pathlib import Path

ROOT = Path.home() / "workspace/opendrums"
VERA = Path(__file__).parent

NOTAS = {
 "brushes": {
  "titulo": "Brushes Kit (Swirly Drums) — conversão 28/12/2026",
  "fonte": "github.com/sfzinstruments/karoryfer.swirly-drums",
  "licenca": "CC0 1.0 (arquivo `license` da fonte, copiado para `LICENSE.txt` do pack; crédito Karoryfer de cortesia no `NOTICE.txt`)",
  "autorizacao": "Gabriel foi informado de que a fonte Swirly foi sinalizada na verificação de risco de execução e de que processar pode executar código mesmo parecendo áudio/texto; ele respondeu em 28/12/2026 18:06 -03: \"Sim, autorizo processar mesmo assim\". Registrado aqui conforme pedido. Nenhum código da fonte foi executado — só leitura de SFZ texto e áudio (WAV→FLAC lossless verificado por PCM).",
  "mapeamento": """Mapeamento manual folha a folha (`Programs/mappings/*.sfz`, `wet/`, `wetter/`). Dry = base close; wet = room opcional nomeado (`role=room`, primeiro mic; mic extra de wet = `role=extra bus=room`); wetter = `role=extra bus=room-wetter` opcional. Wet/wetter não somam por padrão (`optional=true`, `default_enabled=false`, gain −60 dB na calibração) — sem duplicar ambiência com o reverb de sala. Fonte não tem overhead nem bleed: nenhum mic inventado; layout declarado `close+room-optional` e validação pela `validar_pack_vera.py` (equivalente à compartilhada sem enfraquecer; a compartilhada exige overhead+room em todo take, que a fonte não tem — precedente Rusty). Variante `-sem-bleed` é idêntica em áudio (não há stems bleed na fonte; wet/wetter são camadas de sala, não bleed, e ficam), com `audio/` em hardlinks locais declarados.

Stir/flutter como articulações próprias: stir-slow (dl1), stir-fast (dl2), camadas superiores stir-slow-top (dl3) e stir-fast-top (dl4, vel≥40 no SFZ, normalizadas p/ 1–127 da articulação; motor sobrepõe à base, sem mixar). Flutter-slow/-fast trazem só os samples de flutter; a base stir (dl1/dl2) do SFZ não é duplicada (`base_articulation` nos metadados). Os samples de flutter são os mesmos nas duas articulações na fonte — repetidos como takes das duas, declarado. Tons 8/10/12/13/16" (slots tom1=10, tom2=12, tom3=13, floor=16; 8" trocável sem slot). Crash quebrado ocupa crash2 e splash rachado é peça de efeito trocável sem slot. Cajón entra como peça kick trocável (`kick-cajon`, rear+front), sem slot. Percussão brushes (cowbell, djembe, bongôs agudo/grave, darbouka) registrada em `percussion_registered` no kit.json com camadas/RR medidos, sem duplicar áudio no pack de bateria. Kick hit-buzz (buzz simpático da caixa) e ruídos de pedal/dig-release como articulações próprias. Envelopes/curvas/CC do SFZ não foram baked no áudio.""",
 },
 "naked": {
  "titulo": "Naked Kit (Naked Drums) — conversão 28/12/2026",
  "fonte": "github.com/sfzinstruments/WilkinsonAudio.NakedDrums",
  "licenca": "CC-BY 4.0 (LICENSE/README da fonte; atribuição a Wilkinson Audio, SFZ por kinwie, no `NOTICE.txt` e no kit.json)",
  "autorizacao": "Sem sinal de risco nesta fonte. Nenhum código da fonte foi executado — só leitura de SFZ texto e áudio.",
  "mapeamento": """Mapeamento manual peça × camada a partir de `Data/group/<peça>_<camada>.txt` (estrutura SFZ da fonte; nomes de arquivo são obfuscados e não foram usados como identidade de mic/peça). As 6 camadas de mic nomeadas: Direct (`role=close`; kick in+sub, caixa top1+top2+bottom, tons/chimbal/ride direct), Overheads (`role=overhead`), Close Room (`role=room`), Far Rooms, Mid-Side e China Wide OH (`role=extra` com bus nomeado; China Wide OH só nos pratos/chimbal/ride, como na fonte). Crash/splash/china sem mic direto na fonte — nenhum stem inventado, só OH/Close Room/Far/Mid-Side/China Wide. Mid-Side exposto como par estéreo da fonte, sem decodificar (escolha registrada no kit.json; decodificação/largura é controle do motor). Trims da fonte (master/articulação/velocity, ex.: direct chimbal −12, ride −9, OH bumbo +6, compensação de velocity das camadas baixas do bumbo) preservados em `source_trim_db` por stem e somados no `gain_db` calibrado.

**Divergência 10 RR × RR único resolvida medindo:** são **10 round-robins em tudo** (`seq_length=10`, seq_position 1–10 em `Data/region/v*.txt`), camadas de velocity 5 (bumbo/caixas), 3 (tons/chimbal/ride/crash edge/china), 2 (splash) e 1 (sidestick/pedal/bell/choke). O RR único era do download seletivo da demo. Duas caixas trocáveis (`snare1` no slot, `snare2` sem slot; sidestick na snare1): a fonte lista Ayotte 14×5 e Pearl 13×6,5 sem dizer qual é SNR1/SNR2, então diâmetro não foi inventado. Tons 10/12/13/14/16" (slots tom1=10, tom2=12, tom3=13, floor=16; 14" trocável). Modo variável de chimbal (CC4) e choke por poly-aftertouch/tecla duplicam os mesmos samples no SFZ — não duplicados no pack. Não há stems de bleed de mic direto na fonte (cada peça só no seu direct + camadas), então a variante `-sem-bleed` é idêntica em áudio, com hardlinks locais declarados. Stem direct do pedal de chimbal é silêncio na fonte nos 10 RR (pedal só aparece nas camadas OH/room/etc.) — preservado e registrado, não inventado.""",
 },
}

def main():
    which = sys.argv[1]
    kit_id = f"{which}-kit"
    pack = ROOT / "packs" / kit_id
    pack_sb = ROOT / "packs" / f"{kit_id}-sem-bleed"
    kit = json.loads((pack / "kit.json").read_text())
    rep = json.loads((pack / "relatorio-conversao.json").read_text())
    rep_sb = json.loads((pack_sb / "relatorio-conversao.json").read_text())
    cal = json.loads((VERA / f"calibracao-{kit_id}.json").read_text())
    notas = NOTAS[which]
    # tabela pecas/articulacoes
    rows = []
    for p in kit["pieces"]:
        arts = []
        for a in p["articulations"]:
            nl = len(a["layers"]); rr = len(a["layers"][0]["takes"])
            arts.append(f"{a['id']} ({nl}×{rr})")
        rows.append(f"| {p['id']} | {'; '.join(arts)} |")
    cal_rows = []
    for pid, e in cal["pieces"].items():
        main = e["main_articulation"]
        cal_rows.append(f"| {pid} ({main}) | {e['gain_db']:+.2f} | "
                        f"{e['peak_antes_unity_dbfs']:.2f} → "
                        f"{e['articulations'][main]['peak_depois_medido_dbfs']:.2f} dBFS | "
                        f"{e['articulations'][main]['rms100_depois_medido_dbfs']:.2f} |")
    wc_a, wc_d = cal["worst_case_antes_unity"], cal["worst_case_depois"]
    mb = lambda b: f"{b/1e6:.1f} MB"
    md = f"""# {notas['titulo']}

Fonte oficial `{notas['fonte']}`, clone shallow em `fontes/{'swirly-drums' if which=='brushes' else 'naked-drums'}/`, commit `{kit['source']['commit']}`. **Licença reconfirmada no download: {notas['licenca']}.** Nada publicado/push.

{notas['autorizacao']}

## Resultado

- `packs/{kit_id}`: **{rep['pack_bytes']} bytes ({mb(rep['pack_bytes'])})**, {rep['counts']['pieces']} peças, {rep['counts']['articulations']} articulações, {rep['counts']['layers']} camadas, {rep['counts']['takes']} takes, {rep['counts']['stems']} stems, {rep['sample_rate']} Hz / {rep['bit_depth']} bits nativos, sem normalização/EQ/resample/trim.
- Por role: {', '.join(f"{k} {mb(v)}" for k, v in sorted(rep['pack_bytes_por_role'].items()))}.
- `packs/{kit_id}-sem-bleed`: **{rep_sb['pack_bytes']} bytes ({mb(rep_sb['pack_bytes'])})** materializado, {rep_sb['counts']['stems']} stems; localmente `audio/` são **hardlinks** para o pack principal (declarado; instalador materializa).
- RAM tudo carregado: float32 **{mb(rep['ram_float32_bytes'])}** com bleed, {mb(rep['ram_float32_sem_bleed_bytes'])} sem; int16 {mb(rep['ram_int16_bytes'])} com, {mb(rep['ram_int16_sem_bleed_bytes'])} sem.
- Slots vazios: {', '.join(kit.get('empty_slots') or []) or 'nenhum'}.
- Padding de silêncio: {rep['stems_padded_silence']} stems (completados no fim p/ alinhamento, ataque intacto, registrado por stem); stems vazios: {len(rep['empty_stems'])}.
- Validação: ver seção Auto-conferência (números medidos na execução).

## Mapeamento (manual)

{notas['mapeamento']}

| Peça | Articulações (camadas×RR) |
|---|---|
{chr(10).join(rows)}

## Calibração de ganhos (método Studio)

Mapa de mic: {json.dumps(cal['stem_gain_db'], ensure_ascii=False)} dB; stems optional a −60 dB. Pico mediano da camada do topo (vel127) → alvo por peça; articulações com offset relativo e teto de trim [−6,+16] dB. Áudio intocado, só `gain_db` no `kit.json` + manifest atualizado (também na variante sem-bleed, gerada depois da calibração). Valores em `conversao/kits/vera/calibracao-{kit_id}.json`.

| Peça | gain_db | pico solo vel127 antes (unity) → depois | RMS100 depois |
|---|---|---|---|
{chr(10).join(cal_rows)}

Pior caso vel127 ({'+'.join(wc_d['pieces'])}): antes pico {wc_a['peak_dbfs']:.2f} dBFS ({wc_a.get('true_peak_dbtp_approx4x')} dBTP aprox. 4×) → depois **{wc_d['peak_dbfs']:.2f} dBFS ({wc_d.get('true_peak_dbtp_approx4x')} dBTP)**.

## Auto-conferência Tito/Severa

- **Tito (completude):** a preencher com contagens medidas da execução.
- **Severa (licença/clipping/caráter):** a preencher.
"""
    out_md = ROOT / "conversao/relatorios" / f"{kit_id}.md"
    out_md.write_text(md)
    summary = {"kit": kit_id, "date": "2026-12-28", "status": "converted",
               "source": kit["source"], "counts": rep["counts"],
               "pack_bytes": rep["pack_bytes"],
               "pack_bytes_por_role": rep["pack_bytes_por_role"],
               "pack_sem_bleed_bytes": rep_sb["pack_bytes"],
               "counts_sem_bleed": rep_sb["counts"],
               "ram_float32_bytes": rep["ram_float32_bytes"],
               "ram_float32_sem_bleed_bytes": rep["ram_float32_sem_bleed_bytes"],
               "ram_int16_bytes": rep["ram_int16_bytes"],
               "ram_int16_sem_bleed_bytes": rep["ram_int16_sem_bleed_bytes"],
               "sample_rate": rep["sample_rate"], "bit_depth": rep["bit_depth"],
               "empty_slots": kit.get("empty_slots"),
               "stems_padded_silence": rep["stems_padded_silence"],
               "empty_stems": rep["empty_stems"],
               "calibration": {"stem_gain_db": cal["stem_gain_db"],
                               "pieces": {pid: {"gain_db": e["gain_db"],
                                                "main_articulation": e["main_articulation"],
                                                "peak_antes_unity_dbfs": e["peak_antes_unity_dbfs"],
                                                "peak_depois_dbfs": e["articulations"][e["main_articulation"]]["peak_depois_medido_dbfs"]}
                                          for pid, e in cal["pieces"].items()},
                               "worst_case_antes": wc_a, "worst_case_depois": wc_d},
               "hardlinks_locais_audio_sem_bleed": True}
    (ROOT / "conversao/relatorios" / f"{kit_id}.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False))
    print("->", out_md)

if __name__ == "__main__":
    main()
