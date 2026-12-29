# OpenDrums — motor novo (núcleo C++17 puro, sem JUCE)

Desenho completo em `../MOTOR-NOVO.md`. Nada aqui é o plugin nem foi
publicado; nenhum código/sample do clone antigo. Estado em 28/12/2026:
**esqueleto aprovado (46 verificações) + fases 1–2 implementadas**
(49 verificações novas), tudo verde com `-Wall -Wextra -Werror`.

## O que as fases 1–2 cobrem

**Fase 1 — núcleo até tocar kit multi-mic** (`model.hpp`, `engine.hpp`,
`player.hpp`):

- `Rig` imutável (Kit carregado + runtime por slot) e `DrumEngine`
  sample-accurate: eventos MIDI (nota/CC) fatiam o bloco no offset exato.
- Vozes multi-mic (até 128, roubo voz-em-fade → mais antiga): close na
  strip da peça, overhead/room nos buses próprios, nível de mic por peça,
  pan de potência constante, tune ± semitons × SR nativo/host,
  interpolação cúbica Catmull-Rom, ganhos de stem pré-computados.
- Choke groups com fade (grupo no golpe novo, fechamento do pedal com
  fade proporcional à velocidade, note-off opcional p/ e-drums).
- Hi-hat contínuo por CC (padrão CC4, invertível): abertura lida no
  golpe, articulação mais próxima **com histerese**, inferência 42/46 sem
  CC recente, **chick** por fechamento rápido e **splash** por abertura
  rápida após o chick.
- Humanização determinística (seed fixa, reseta no preset): velocity com
  desvio proporcional (teto ±18%) e timing só-atraso agendado em fila
  fixa (latência declarada é decisão da fase JUCE, §8/§13 do desenho).
- Round-robin **por take inteiro** (close/overhead/room do mesmo take,
  stems alinhados), sem repetir o anterior, estado por slot/articulação/
  camada, determinístico com seed.
- **Zero alocação no render** (provado por contador de `operator new`
  em 50 blocos com eventos/CC/chick/agendamento).

**Fase 2 — pack convertido** (`json.hpp`, `flac.hpp`, `pack.hpp`):

- Formato: diretório com `kit.json` (schemaVersion 1: slots, peças com
  tamanho real/finish/gain/tune, articulações com `openness`, camadas de
  velocity, takes, stems `close|overhead|room` com arquivo/gainDb/
  polaridade/delay, licença SPDX + atribuição) + `audio/*.flac` (um FLAC
  por stem) + `LICENSE.txt`/`NOTICE.txt`/`manifest.sha256`.
- Loader da thread de carga: parser JSON próprio, **decodificador FLAC
  próprio** (constant/verbatim/fixed/LPC, Rice com partições/escape,
  decorrelação L/S·R/S·M/S, wasted bits, CRC-8/16 conferidos; validado
  sample-exato contra o encoder do ffmpeg em mono 24-bit e estéreo
  16-bit) decodificando p/ float32 em RAM, SR nativo preservado.
- Validação com erro nomeado (não warning): sem licença, camada com
  buraco/sobreposição, stem faltando/duplicado, duração ou SR divergente
  entre stems do take, peça incompatível com o slot, caminho inseguro.
  Relatório de carga: peças/takes/stems, MB decodificados, SRs e mics
  que o kit realmente tem.
- **Pack-piloto do Studio Kit ainda não existe** (`../packs/studio-kit/`
  ausente nesta rodada): `testdata/synthetic-kit/` é um pack sintético
  mínimo no mesmo formato (7 peças, 24 takes, 72 stems FLAC 24-bit,
  sons sintetizados por `tools/make_synthetic_pack.py`, CC0) só p/
  validar o caminho ponta a ponta. Trocar pelo piloto = apontar o
  loader p/ o diretório novo, sem mudar código.

## Prova

`prova-fases1-2.wav` (14,4 s, 48 kHz): groove renderizado pelo motor
tocando o pack sintético — CC abrindo o hat, chick/splash, crash com
choke por note-off, fill e varredura de velocity, humanização com seed.
Gerado por `tools/render_prova.cpp`; soma simples de strips + buses
OH/room com escala final p/ −1 dBTP (pico cru +4,6 dBTP: ganho de
calibração/preset é fase 7, não limiter escondido).

## Rodar

```sh
g++ -std=c++17 -Wall -Wextra -Werror -O2 -Iinclude tests/test_motor.cpp -o /tmp/test_motor && /tmp/test_motor
g++ -std=c++17 -Wall -Wextra -Werror -O2 -Iinclude tests/test_fases1_2.cpp -o /tmp/test_f12 && /tmp/test_f12
g++ -std=c++17 -Wall -Wextra -Werror -O2 -Iinclude tools/render_prova.cpp -o /tmp/render_prova
/tmp/render_prova testdata/synthetic-kit prova-fases1-2.wav
# ou: cmake -B build && cmake --build build && ctest --test-dir build
python3 tools/make_synthetic_pack.py   # regenera o pack sintético (requer ffmpeg)
```

## Streaming com preload (28/12/2026)

Decisão do Gabriel (Bleed C + streaming): preload de 150 ms/stem em RAM
(latência zero no ataque), cauda FLAC lossless decodificada sob demanda
por 4 threads em chunks com cache de 64 MiB/kit e evicção LRU; opção
"carregar tudo na RAM" no processor (`load_all_ram`). Relatório,
números medidos em kit pesado e ressalvas em `../STREAMING.md`.
`loadPack` da biblioteca mantém padrão RAM (offline determinístico);
streaming é `LoadOptions{loadAllRam=false}`.

## Arquivos

- `include/opendrums/model.hpp` — kit/slot/peça/articulação/camada/take/
  stem, seleção de camada, RR, hi-hat CC/histerese/chick, humanização.
- `include/opendrums/engine.hpp` — 14 strips, mapa MIDI, vozes multi-mic.
- `include/opendrums/player.hpp` — `Rig` + `DrumEngine` (fases 1–2).
- `include/opendrums/pack.hpp` — carga/validação de pack + relatório
  (paralela; preload/fallback em streaming).
- `include/opendrums/streaming.hpp` — threads de cauda, cache LRU/RCU.
- `include/opendrums/flac.hpp` / `json.hpp` — decodificador FLAC
  incremental por frame e parser JSON próprios.
- `include/opendrums/dsp.hpp` — EQ4, compressor, IRs das 8 salas +
  plate/gated (sem mola), gate, medição (esqueleto; uso no mixer é fase 3+).
- `tests/test_motor.cpp` (46) · `tests/test_fases1_2.cpp` (49) ·
  `tests/test_streaming.cpp` (30) · `tools/measure_streaming.cpp`
  (RAM/RSS/play em kit real) · `tools/render_prova.cpp` ·
  `tools/make_synthetic_pack.py` ·
  `testdata/` (pack sintético + FLACs de valores conhecidos).

## O que falta (fases seguintes do desenho)

3. Mixer completo (14 strips + buses OH/room/paralelo/reverb/master,
   EQ/comp/sends/pan/mute/solo/roteamento multi-out, medidores) —
   decisão nº 1 da fila do Gabriel (buses OH/room com strip completa).
4. Reverb por convolução particionada FFT + 10 tipos + crossfade de sala
   (hoje: geração de IR + convolução direta de referência no `dsp.hpp`).
5. Processor JUCE (APVTS ~580 parâmetros, estado/presets, MIDI Learn,
   multi-out VST3/AU, latência declarada da humanização de timing).
6. UI (Kit com browser lateral, Mixer console, Grooves, Settings).
7. Presets de fábrica medidos sem clipping + conversão dos 11 kits/
   bibliotecas/percussão (conversor offline com mapeamento à mão por kit;
   o pack sintético **não** substitui o piloto do Studio Kit p/ medir
   MB/RAM reais e decidir float32 × int16).
8. Instaladores Win/Linux/Mac + página, no pipeline do Mr. M.

Ressalvas honestas: o decodificador FLAC é prova de contrato validada
contra o ffmpeg (não contra todos os encoders/arquivos reais dos kits);
a curva de velocity foi calibrada com o Studio Kit real (exp 0,35,
floor de camada 0,82, bleed como kind próprio — ver
`../CALIBRACAO-GANHOS.md`); ganhos do pack sintético seguem provisórios; threading de troca de Rig (ponteiro atômico +
coleta adiada) está desenhada mas só entra com o processor JUCE — hoje o
`Rig` é trocado fora do render.
