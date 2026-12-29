# OpenDrums — presets de fábrica (desenho)

28/12/2026, madrugada · Maestro de presets · **estado congelado p/ Gabriel julgar ao acordar; nada publicado/push, nada aprovado alterado.**

> ⚠️ **O esquema 6 presets/kit = 66 é PROPOSTA ainda não aprovada por Gabriel** (idem os 8 de percussão). Valores são desenho plausível p/ calibrar de ouvido com os packs reais. **Atualização 28/12/2026 (noite): os 66 + 8 foram renderizados e medidos com os packs convertidos** — gate/estresse/demo true-peak ≤ −1,0 dBTP após trim de master em 21 presets; tabela completa, demos e ressalvas em `presets/RELATORIO-RENDER-TODOS.md`. O esquema continua proposta não aprovada.

## Entrega

- `presets/<kit>/01..06-*.json` — 66 presets (11 kits × 6), `presets/percussao/01..08-*.json`, `presets/index.json`, gerador determinístico `presets/gerar_presets.py` (regenerar = mesmo resultado; editar o gerador, não os JSONs à mão).
- Cada JSON: nome, intenção musical, peças por slot (com trocas e `sourceKit`), volume/tuning (semitons) por peça, mic gains close/overhead/room (`null` onde a fonte não tem o mic — nunca mic inventado), 14 strips (EQ 4 bandas Hz/dB/Q + bell LF/HF, compressor thr/ratio/attackMs+fastAttack/release/makeup, fader −60..+6, pan, sends Rev/Comp 0..1, mute/solo/fase/rota), buses Overhead/Room/Paralelo/Reverb/Master, sala + mix/size/pré-delay/damping/width, humanização (velocity %, timing ms, seed fixa), gate de medição e ressalvas.

## Os 66 + 8

5 funções por kit (Natural · Punch · Sala Grande · Seco · Vintage, com nome do kit) + 1 de gênero:

| Kit | Presets (sala) |
|---|---|
| studio | 1. Natural (estúdio-principal) · 2. Punch (estúdio-pequeno) · 3. Sala Grande · 4. Seco · 5. Studio 79 (plate) · **6. Worship (igreja)** |
| arena | Natural · Punch · Sala Grande · Seco · Arena Gated (gated) · **Estádio 87 (estádio)** |
| rusty | Natural · Punch · Sala Grande · Seco · Ferrugem 80 (plate) · **Estrada de Maços (clube)** |
| unruly | Natural · Punch · Sala Grande · Seco · Demo K7 (plate) · **Punk de Quarto (garagem)** |
| jazz | Natural · Bebop Punch · Sala Grande · Seco · Blue Note 57 (plate) · **Swing de Clube (clube)** |
| brushes | Natural · Brush Punch · Sala Grande · Seco · Bossa Antiga (plate) · **Bossa (estúdio-pequeno, cajón no bumbo)** |
| metal | Natural · Punch · Sala Grande · Seco · Gated 84 (gated) · **Thrash Direto (garagem)** |
| extreme | Natural · Punch · Sala Grande · Seco · Gated Death (gated) · **Blast (seco)** |
| naked | Natural · Punch · Sala Grande · Seco · Tape Pop (plate) · **Pop Moderno (plate)** |
| vintage | Natural · Punch · Sala Grande Morta · Seco · Lo-Fi 73 (plate) · **Seul 1973 (seco)** |
| garage | Natural · Punch · Sala Grande · Booth Emprestado (seco) · Fita Cassete (plate) · **Ensaio Cru (garagem)** |
| percussão (8) | Natural · Samba de Enredo (clube) · Pagode · Bossa Percussiva · Bobobo Ensemble (sala-grande) · Cajón Acústico (clube) · Igreja Ambiente (igreja) · Objetos Sommerhack (seco) — layouts de 14 strips remapeadas (proposta pendente, MOTOR-NOVO fila 5) |

**Worship (curadoria nomeada, não é kit novo):** base Studio + caixa Frankensnare birch 14"×8", crash1 do Arena, crash2 do Naked, ride/chimbal Studio (Paiste 602), sala Igreja mix 0,50, send de reverb da caixa 0,85, paralelo −16 dB, tuning −0,45 st, visual branco perolado. Implica carregar peças de 4 fontes — custo de RAM/carga a medir na conversão; alternativa enxuta (só Studio+Frankensnare) se pesar.

## Coerência com kits/salas reais (Tito)

- Só as 8 salas + plate + gated; **sem mola** em nenhum JSON. Plate OU gated por preset (motor único proposto — não os dois juntos).
- Rusty/Unruly sem room na fonte → `roomDb: null`, sala vem do reverb. Brushes: room = versão wet (não somar dry+wet). Garage: pratos só OH+sala, com a compensação +14/+15 dB da demo; no Seco, room zerado de verdade. Naked: crash sem close. Jazz/Garage/Vintage sem crash2/china/splash → strip presente, mutada, fader −60 (memória muscular do mixer).
- Unruly sem tons: tom1 = caixa 13" esteira off, floor = caixa 22" esteira off, slot cowbell = woodblock. Vintage sem crash/ride: emprestados Unruly 16"/20" marcados `EMPRESTADO-proposta` em todos os 6 — **pendente da decisão de Gabriel** (alternativas sizzle Rusty / brushes Swirly no inventário). Extreme: splash = Zilbel, china = china pequena 10" no Blast, DM5/trigger fora. Trocas de biblioteca só onde fazem sentido: Frankensnare maple muted nos Vintage de Studio/Arena/Naked, Hat With The Phat 20" no Punch do Studio.
- EQ dentro das faixas SSL do MIXER-SSL (LF 30–450, LMF 0,2–2,5k, HMF 0,6–7k, HF 1,5–16k, ±15 dB); checagem automática: 0 erros de faixa/sala/ausência.

## Diferença sonora desenhada (Severa) + ciclo de correção

Vetor numérico por preset (sala/mix, buses, humanização, faders/sends/EQ/comp das strips presentes); distância euclidiana entre presets do mesmo kit. **1º passe:** pares fracos Punch≈Pop Moderno (5,7), Punch≈Thrash (6,2), Worship≈Sala Grande (10,0) e Seco do Garage ainda com room de prato. **Correção (ciclo único):** gênero afastado do Punch (Pop vira plate molhado e lento; Thrash vira garagem seca, ratio 7, paralelo 0,85), Worship mais igreja/caixa molhada/tuning baixo, Ensaio Cru com OH/sala +6/+4, room do Seco zerado, EQ Vintage sem escala em Jazz/Brushes. **Resultado:** menor distância intra-kit 9,8 (Jazz Natural×Seco — par legitimamente próximo: mesmo kit limpo, muda sala/close), demais ≥10,1. Ressalva honesta: distância de parâmetros ≠ diferença ouvida; só o render com packs reais prova.

## Portão futuro (antes de qualquer preset entrar)

Render de referência (levada forte + varredura de velocity + pior caso kick+snare+crash+hat) medido **true-peak ≤ −1,0 dBTP** (oversampling 4×), com RMS/LUFS reportados. Preset que clipar volta p/ trim **no preset** — sem limiter escondido no master (master já nasce −4,5..−7 dB como margem de desenho, o que não garante nada sem medição).

## Fila de julgamento p/ Gabriel

1. Esquema 6/kit (66) + 8 de percussão: aprova, corta ou amplia?
2. Nomes de gênero e o Worship como curadoria multi-fonte (RAM) × versão enxuta.
3. Crash/ride emprestados do Vintage (Unruly proposto) — trava os 6 do Vintage.
4. Overhead/Room como buses com strip completa (assumido nos JSONs; decisão já na fila do motor).
5. Portão −1,0 dBTP feito preset a preset (RELATORIO-RENDER-TODOS.md); resta calibrar de ouvido (loudness entre kits, Ensaio Cru, thresholds de comp) — só então "de fábrica".
