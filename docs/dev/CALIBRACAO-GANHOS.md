# OpenDrums — calibração de ganhos (Studio Kit + motor)

28/12/2026 · frente Calibração de ganhos · **nada publicado/push.**
Demo A/B em `demos/calibracao-ganhos/` (mesma levada humanizada aprovada,
Rock Estrada). Valores máquina em `calibracao/calibracao-studio-kit.json`,
aplicados no `packs/studio-kit/kit.json` (áudio intocado, sem
normalização/EQ/trim; `manifest.sha256` atualizado na linha do kit.json).

## Diagnóstico (por que clipava: pico cru +5,64 dBFS na prova)

1. **Os 11 mics somando a unity.** Cada take tem 2 close + 7 bleed +
   overhead + room. Bleed não é detalhe: a caixa aparece no mic do
   chimbal a −3,4 dBFS e no do ride a −6,6 dBFS (camada do topo).
   Somar tudo duplica a peça. No SFZ da fonte, o bleed em estéreo nasce
   desligado (`set_hdcc$bleed_all=0`); ele só é full nos canais multi,
   onde cada mic tem fader próprio na DAW.
2. **Bug de ganho no motor:** `Voice::stemGain[3]` só resolvia os 3
   primeiros stems do take; overhead, room e bleed (stems 4–11) entravam
   a unity, ignorando `gainDb` e `micGain`. O pack real também não
   carregava: loader esperava camelCase/≤3 stems/kind único, o conversor
   gerou snake_case com bleed e 2 close por peça.
3. **Dinâmica contada duas vezes:** camadas gravadas já vão de −24 a
   −2,5 dBFS (caixa); a curva `(vel/127)^0,8` somava −15 dB no ghost e
   o floor de camada 0,55 (−5,2 dB) invertia o golpe na fronteira de
   camada (medido: caixa vel 111 = −2,9 dBFS, vel 112 = −7,3 dBFS).

## Método

Referência: velocity 127, camada do topo, pan padrão por peça,
`micGain`/faders/master unity, 44,1 kHz, soma como o motor soma
(close/bleed na strip com pan, overhead/room estéreo nos buses).
Medição take a take somado (`calibracao/medir_takes.cpp`, CSVs em
`calibracao/medicao-*.csv`), mediana dos takes da camada do topo.
Alvo de pico por família — equilíbrio musical, **não** normalização
igual (chimbal/ride abaixo de bumbo/caixa) — conferido contra RMS de
ataque (100 ms): depois da calibração os RMS100 das peças principais
ficam entre −23,9 (floor1) e −26,3 dBFS (caixa), chimbal −30,3 e
ride-tip −28,2. Articulações com alvo relativo à principal e teto de
trim [−6, +16] dB para não apagar caráter nem levantar ruído.

## Valores

Mapa de mic (stem `gain_db`, igual p/ todas as peças): close principal
0 · kick-back −3 · snare-bottom −5 · overhead −5 · room −5 ·
**bleed −18** (cola sem duplicar; recuperável pelo `mic_bleed_db`).

| Peça | gain_db | pico solo vel127 antes (unity) → depois | RMS100 depois |
|---|---|---|---|
| kick | −6,40 | −4,45 → −11,0 | −25,2 |
| snare | −4,50 | −3,41 → −10,5 | −26,3 |
| tom1 | −6,88 | −2,99 → −12,0 | −26,1 |
| floor1 (tom3) | −9,30 | −2,62 → −11,5 | −23,9 |
| floor2 (floor) | −9,73 | −0,68 → −11,0 | −25,4 |
| hihat | −6,08 | −9,12 → −16,0 | −30,3 |
| crash1 | +7,88 | −15,32 → −12,5 | −25,7 |
| crash2 | +9,97 | −17,41 → −13,5 | −26,2 |
| ride | +2,35 | −10,63 → −15,0 | −28,2 |

Crash sobe porque não tem mic close na fonte (só overhead/room/bleed).
Trim de articulação (`gain_db` na articulação, novo no schema/motor):
kick hit-contact −1,64 · snare rimshot +15,81, sidestick +8,53,
whisker +1,69, circle-whisker +16,00 (teto) · tom/floor whisker
+2,11/+3,37/+0,43 · hihat closed-tip +1,43, open +0,23, open-tip
+2,06, semi-open −0,75, pedal +11,62, closed-whisker +7,53,
open-whisker +4,81 · crash1 tip −1,21, whisker +12,14 · crash2 tip
−6,00 (teto), whisker +1,12 · ride bell −5,87, bell-chain −6,00
(teto), shank −6,00 (teto), shank-bell −6,00 (teto), tip-chain −0,91,
rest −0,46, whisker +5,47. Rimshot/sidestick/pedal nasciam 15–17 dB
abaixo da articulação principal na fonte — inutilizáveis sem trim.

Motor: curva de velocity exp **0,8 → 0,35** (resíduo; a dinâmica é das
camadas), floor intra-camada **0,55 → 0,82**, `MicKind::Bleed` +
`micGain[4]`, ganho resolvido por stem (até 16/take), loader aceita
snake_case do conversor e camelCase do MOTOR-NOVO, validação permite
multi-close/bleed (overhead/room continuam únicos). Processor: default
`velocity_curve` 0,35 e novo parâmetro `slot_*_mic_bleed_db` (0 dB =
calibração do pack). Harness `conversao/prova_render.cpp` atualizado
para a mesma fórmula/ganhos (sem o trim de mic 0,5 antigo).

## Resultado medido (render pelo motor, mesma levada)

| Trecho | Antes (unity, curva antiga) | Depois (calibrado) |
|---|---|---|
| Groove Rock Estrada | pico **+0,64 dBFS** (+0,97 dBTP), RMS −23,17 | pico **−5,02 dBFS/dBTP**, RMS −28,76 |
| Pior caso vel127 ×3 (kick+snare+crash+hat aberto+surdo) | pico **+6,22 dBFS** | pico −2,73 dBFS, **−2,66 dBTP** |
| Sweep caixa vel10→127 | −41,5 → 0,0, inversão −4,4 dB em 111→112 | −38,7 → −7,2, maior degrau −1,0 dB |

Margem p/ presets: pior caso a −2,66 dBTP com tudo unity; preset de
fábrica nasce com master −4,5…−6,5 dB e volume de peça até +2,5 dB
(líquido −2…−4 dB) — folga mesmo com reverb/paralelo. True-peak é
aproximação por oversampling 4× (scipy), não medidor certificado.

## Tito (picos/equilíbrio) + Severa (dinâmica/caráter) + 1 ciclo

Tito: equilíbrio conferido em pico **e** RMS100 (tabela acima); groove
e pior caso sem clipping com margem; RMS do groove calibrado (−28,76)
praticamente igual ao da demo humanizada aprovada (−28,98), com pico
4 dB mais baixo. Severa: crest do groove 23,81 → 23,74 dB (sem
achatamento — só ganhos, nenhum compressor/limiter); faixa dinâmica
da caixa 41,5 → 31,5 dB com ghost audível e acento preservado;
articulações suaves (whisker/rest/tip) continuam suaves pelos tetos.
**Ciclo de correção aplicado:** rimshot/sidestick/pedal estavam
enterrados no rascunho (teto +12 e offsets conservadores) → teto +16,
offsets revistos; floor de camada 0,75 → 0,82 reduziu o degrau de
fronteira (caixa 111→112: −1,5 → −0,7 dB). Renders finais são os
corrigidos. Resíduo nomeado: degraus de ~1–1,5 dB em algumas
fronteiras são variância de take RR, não da curva; circle-whisker
segue textura muito suave (−36,4 dBFS de pico) mesmo no teto.

## Ressalvas / pendências nomeadas

- **Presets de fábrica precisam de rebase:** foram desenhados sobre
  unity (micGain overhead −4/room −10 **e** bus overhead −4/room −10).
  Sobre a base calibrada isso seca demais (overhead total −13, room
  −25 no Natural). `micGainDb`/faders de bus agora são **desvios da
  base calibrada**; rebase é da frente de presets, não foi mexido aqui.
- Bleed soma na strip da peça disparada (ganho baixo). Roteamento
  "mic de origem" (bleed da caixa na strip do chimbal, como console
  multi-mic) é decisão de desenho futura; o stem já carrega `name`.
- Calibração é do Studio Kit. Outros kits: mesmo método
  (`calibracao/calibrar.py` + alvos por família), valores próprios.
- Reconversão do pack apaga os ganhos: reaplicar com
  `calibracao/aplicar_calibracao.py` (idempotente).
- Julgamento final de ouvido é de Gabriel: comparar
  `01-ANTES-trim-1dB` × `03-DEPOIS-levelmatch`.
