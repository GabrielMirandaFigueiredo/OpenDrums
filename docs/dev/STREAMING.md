# Streaming com preload do ataque — implementado (28/12/2026)

Decisão do Gabriel 28/12/2026 21:03 -03: **Bleed C + streaming**.
Este documento é o relatório da frente do motor/processor (Ciro).
Nada publicado, nenhum push.

## O que foi implementado

- **Preload do ataque**: na carga, só os primeiros **150 ms** de cada
  stem ficam em RAM (float32). O disparo lê do preload — **latência
  zero no ataque**, sem esperar disco.
- **Cauda sob demanda**: 4 threads de streaming decodificam o FLAC
  (lossless, amostra idêntica à carga completa) em chunks de
  16.384 frames (~341 ms @48k), com lookahead de 2 chunks à frente da
  voz. O worker retoma direto do frame FLAC que contém a fronteira do
  preload (offset guardado na carga), sem redecodificar o ataque, e lê
  o arquivo em blocos de 256 KiB (não carrega o FLAC inteiro).
- **Cache limitado**: 64 MiB por kit, evicção LRU só de chunks de stems
  sem voz ativa; chunk de voz ativa nunca é evictado (o orçamento pode
  ser excedido temporariamente em vez de silenciar o golpe). Liberação
  por época de render (RCU): nenhum bloco lê chunk liberado.
- **Pedido morto não decodifica**: se a voz acabou antes de a cauda
  chegar, o worker descarta o pedido — decodificar cauda de golpe morto
  roubava CPU do golpe vivo (Studio: 825 underruns → 0 com o descarte
  + 4 workers, medido abaixo).
- **Render nunca espera**: não lê arquivo, não trava (fila com
  try_lock), não aloca no caminho de chunk. Chunk atrasado = silêncio
  naquele trecho + contador de underrun; nunca clique nem atraso do
  restante do golpe.
- **Opção "carregar tudo na RAM"**: parâmetro APVTS `load_all_ram`
  ("Load All Samples Into RAM", padrão **desligado** = streaming),
  guardado no estado do host e no preset JSON como qualquer parâmetro.
  Trocar a opção recarrega o kit atual (mesmas peças/swaps) no modo
  novo via timer do processor; se a recarga falhar, o kit antigo segue
  tocando. A tela de Settings (frente da interface) liga o toggle neste
  parâmetro e pode ler `OpenDrumsProcessor::streamingInfo()` (modo,
  RAM residente × total, cache, underruns/erros). O status do kit nomeia
  o modo e os MB.
- **Fallback seguro**:
  - Stem sem total no STREAMINFO ou prefixo ilegível com arquivo
    íntegro → stem inteiro em RAM, contado em `fallbackStems` e no
    status. Arquivo realmente inválido continua erro nomeado de carga.
  - Cauda ilegível em tempo de execução (arquivo removido/corrompido)
    → silêncio naquele stem + `streamErrors` contado; o ataque já
    tocou. Sem crash, sem espera.
  - Peça de outro pack (troca de peça) religa as fontes ao streamer do
    kit base; kit base em RAM materializa a cauda da peça doadora.
  - Biblioteca do motor (`loadPack`) mantém padrão RAM completa p/
    ferramentas offline determinísticas; o processor pede streaming
    salvo `load_all_ram`. Offline pode usar
    `requestAllStreaming` + `waitStreamingIdle`.
- **Carga em paralelo**: decode do preload em até 8 threads (kit pesado
  são milhares de FLACs). Decoder FLAC virou incremental por frame
  (`parseFlacMetadata`/`decodeFlacFrame`/`decodeFlacUntil`, NeedMore em
  prefixo cortado) e o leitor de bits ganhou acumulador de 64 bits.

## Correções colaterais necessárias p/ kit pesado tocar

- Validador rejeitava o Metal inteiro: overhead estéreo + `oh-center`
  mono no mesmo take eram "overhead duplicado". Agora duplicado é
  mesmo kind+nome; overhead/room repetidos somam no bus (o engine já
  suportava).
- Tetos do Rig rejeitavam packs reais: 16 camadas/articulações contra
  Metal 75 camadas, Hat 23 articulações, Rusty/Jazz/Unruly 21–22.
  Tetos novos: 128 camadas, 32 articulações.
- SR por take na carga paralela: primeiro stem define (Take nasce com
  48000 padrão e kits 44.1k eram todos "SR divergente").

## Números medidos (preload 150 ms, VM 1,5 CPU compartilhada)

`motor/tools/measure_streaming <pack> 150 [--play]`; residente =
preload float32; RSS do processo após a carga; play = 4 s em tempo
real disparando peças a cada ~256 ms. Tempos de carga sob contenção de
CPU de outras frentes compilando — no PC do Gabriel, com mais núcleos,
tende a ser bem menor.

| Kit | Stems | Residente | Total em RAM | RSS pós-carga | Carga | Play: cache / underruns / erros |
|---|---|---|---|---|---|---|
| Metal com bleed | 9.854 | **327,5 MB** | 8.912,6 MB | 368 MB | 29,7 s | 29,6 MB / 19 / 0 |
| Metal sem bleed (padrão Bleed C) | 3.137 | **134,0 MB** | 3.470,5 MB | 151 MB | 12,1 s | 11,5 MB / 0 / 0 |
| Rusty com bleed | 4.466 | **167,0 MB** | 4.974,3 MB | 196 MB | 16,1 s | 15,6 MB / 0 / 0 |
| Rusty sem bleed | 4.066 | **156,4 MB** | 4.816,8 MB | 183 MB | 25,9 s¹ | — |
| Studio com bleed | 5.093 | **158,5 MB** | 2.414,5 MB | 183 MB | 14,8 s | 40,2 MB / 0 / 0 |

¹ Medido antes do leitor de bits rápido e sob contenção maior.

Validação da estimativa: residente + cache fica em **~150–360 MB/kit**
nos kits pesados medidos — dentro da faixa estimada de 150–400 MB
(DECISAO-RAM-BLEED.md), inclusive no pior caso (Metal com bleed:
327,5 + 29,6 = 357 MB; RSS total do processo no play: 397 MB).
Fallback: **0 stems** em todos os kits medidos. Os 19 underruns do
Metal com bleed foram sob contenção de CPU da VM (load average ~6 em
1,5 CPU); nos demais kits, zero.

## Testes

- `motor/tests/test_streaming.cpp` (30 verificações): prefixo FLAC
  sample-exato e NeedMore; residente ≪ total; cauda de todos os stems
  sample-exata vs RAM (3,18 M amostras, 0 divergências); ataque no
  primeiro bloco idêntico ao RAM; render da cauda idêntico bloco a
  bloco sem underrun; cache respeita orçamento com evicção LRU e
  coleta por época; fallback STREAMINFO sem total; cauda ilegível =
  silêncio + erro contado.
- Motor: `ctest` 3/3 (test_motor, test_fases1_2, test_streaming).
- Processor: `test_processor` (72 verificações, 0 falhas) cobre
  parâmetro `load_all_ram` (padrão streaming), status/modo, residente
  < total, ligar = tudo residente, preset guarda a opção, desligar
  volta ao streaming. `test_sfz_importer` (57 checagens) segue verde
  com o `loadPack` novo. O alvo `test_processor` não linkava desde que
  o editor hospedado entrou no `PluginProcessor.cpp` (fontes da
  interface faltando no alvo); corrigido no CMake p/ linkar as mesmas
  fontes do plugin.

## Arquivos

- `motor/include/opendrums/model.hpp` — StreamSource/StreamStats,
  MicStem com preload + cauda, constantes (150 ms, chunk, cache).
- `motor/include/opendrums/streaming.hpp` — Streamer (workers, fila,
  cache LRU/RCU, descarte de pedido morto), requestAll/materializar/
  adotar peça.
- `motor/include/opendrums/flac.hpp` — decoder incremental por frame.
- `motor/include/opendrums/pack.hpp` — LoadOptions/PackReport, carga
  paralela, preload/fallback, validador overhead/room.
- `motor/include/opendrums/engine.hpp` — voz pede cauda no disparo e
  mantém lookahead; underrun contado; época de render.
- `motor/include/opendrums/player.hpp` — tetos do Rig, stats no engine.
- `motor/tests/test_streaming.cpp`, `motor/tools/measure_streaming.cpp`,
  `motor/CMakeLists.txt` (Threads + novos alvos).
- `processor/Source/Params.h` — `load_all_ram`.
- `processor/Source/PluginProcessor.h/.cpp` — modo na carga (base +
  doador), adoção de peça, status com MB, `streamingInfo()`, recarga
  ao trocar a opção, mesmo-kit considera o modo.
- `processor/tests/test_processor.cpp` — checks do modo/opção.

## Ressalvas honestas

- Tempo de carga do preload em kit pesado ainda é alto nesta VM
  (12–30 s sob contenção). O gargalo é decodificar 150 ms × milhares
  de stems; paralelismo já está no teto de núcleos. Se incomodar no PC
  real, as alavancas são preload menor (100 ms ≈ −33% de RAM e de
  decode) ou cache de preload em disco — decisão do Gabriel com o
  número do PC dele.
- Validação CRC da cauda é adiada p/ o decode da cauda (header e
  preload são validados na carga). Cauda corrompida aparece como
  silêncio + contador, não como erro de carga.
- HDD lento: preload de 150 ms + lookahead de ~680 ms cobre seek
  típico, mas disco muito lento pode gerar underrun (silêncio breve na
  cauda, ataque intacto). `load_all_ram` é a saída p/ quem tem RAM.
- Um render por Rig é o contrato atual (época RCU assume uma thread de
  áudio por kit, como o restante do engine).
- A tela de Settings em si é da frente de interface: o contrato aqui é
  o parâmetro `load_all_ram` + `streamingInfo()`.
