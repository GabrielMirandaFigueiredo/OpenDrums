# OpenDrums — desenho técnico do motor novo

28/12/2026 · Frente 2 (paralela) · Nada publicado, nenhum push, nenhum julgamento
estético — as decisões visuais e sonoras de Gabriel entram como requisitos.
Stack herdada do Mr. M: **C++17 + JUCE 8, VST3 + Standalone, AU no macOS**,
marca Yaguareté Audio. O código antigo foi lido só como texto de referência
(`core/Engine.hpp`, `Kit.hpp`, `Mixer.hpp`, `Eq.hpp`, `Compressor.hpp`,
`Reverb.hpp`, `Rig.hpp`, `plugin/MixView.h`); nada dele foi executado, buildado
ou copiado, e nenhum sample do clone é usado. Esqueleto testável deste desenho
em `motor/` (sem JUCE, sem samples): **46 verificações unitárias passaram**
em 28/12/2026 (g++ 13.3, `-Wall -Wextra -Werror`).

## 1. Requisitos que o motor tem de cumprir (decisões aprovadas)

- Multi-mic por peça: **close / overhead / room separados e dosáveis**.
- Choke groups; hi-hat **contínuo por CC**; humanização de timing e velocity.
- Reverbs das **8 salas** (Seco, Garagem, Estúdio Pequeno, Estúdio Principal,
  Clube, Sala Grande, Igreja, Estádio) **+ plate + gated; sem mola** (removida).
- **Knob de mix de reverb na tela do kit**, ao lado do seletor de sala.
- Mixer console: **14 strips** (kick, snare, tom1, tom2, tom3, floor, hihat,
  crash1, crash2, ride, splash, china, cowbell, tambourine) **+ buses
  paralelo / reverb / master**; EQ de 4 bandas com Hz/dB/Q; compressor por
  strip; sends de reverb e paralelo; fase (polaridade); mute/solo; pan;
  roteamento de saídas.
- **Presets de fábrica por kit** (proposta vigente: 6 por kit, 66 nos 11 kits),
  cada um renderizado e medido sem clipping antes de entrar.
- **Troca de peça visível** e **tamanhos reais** das peças na tela.
- 11 kits + bibliotecas Frankensnare (17 caixas) e Hat With The Phat (chimbal
  20", 12 articulações) + percussão híbrida (36 instrumentos + Gogodze Vol I +
  Sommerhack). Sem kits sintéticos, sem 808/909, grooves refeitos do zero
  (biblioteca fora desta frente; o motor só define a interface do player).

## 2. Arquitetura em camadas

```
┌ UI (JUCE, thread de mensagem) ─ Kit / Grooves / Mixer / Settings
│    sprites por peça+acabamento, cenário por sala, hit-test, animação
├ Processor (JUCE) ─ APVTS (parâmetros), estado/presets, MIDI Learn,
│    multi-out VST3/AU, latência declarada, Check for Updates, Donate
├ Núcleo (C++17 puro, sem JUCE — testável offline) ────────────────┐
│    Rig imutável · VoiceEngine multi-mic · Mixer (strips/buses)   │
│    EQ4 · Compressor · Reverb convolução · Humanizer · GroovePlayer│
└ Dados ─ packs de kit (kit.json + FLAC + LICENSE/NOTICE),
     presets JSON, IRs geradas por nós (seed fixa, sem IR de terceiros)
```

Regra que organiza tudo: **o núcleo não conhece JUCE, arquivo nem tela**.
Ele recebe um `Rig` imutável já carregado e parâmetros já resolvidos, e
renderiza blocos. É isso que permite teste unitário, render offline de
presets e medição sem abrir DAW — e é o que o esqueleto em `motor/` prova.

## 3. Estrutura de dados: kit / slot / peça / articulação / camada / take / mic

```
Kit ── slots[] ──► Slot { id, família, strip, chokeGroup, posição na cena }
 │                    └─ peça escolhida (do kit ou de biblioteca)
 └─ pieces[] ──► Piece { id, família, label, diâmetro/depth reais (pol.),
                          finishId (sprite), gainDb, tune }
                    └─ articulations[] { id, openness (só hi-hat) }
                         └─ layers[] { velMin, velMax }
                              └─ takes[] (round-robin)
                                   └─ stems[] { kind: close|overhead|room,
                                                áudio, gainDb, polaridade, delay }
```

Decisões de modelagem (e o porquê):

1. **Slot ≠ peça.** O slot é o lugar (strip do mixer, choke, posição/tamanho
   na cena, mapa MIDI); a peça é o instrumento sampleado. Trocar a caixa por
   uma Frankensnare troca a peça do slot `snare` sem tocar strip, mapa ou
   preset de mixer. Compatibilidade por família (crash/ride/splash/china =
   `cymbal`; tom/floor = `tom` etc.), validada na troca.
2. **Take é a unidade de round-robin.** Um take é uma execução gravada com
   todos os stems de mic **alinhados na mesma posição de leitura**. O RR
   escolhe o take inteiro — nunca close de um take com overhead de outro,
   o que quebraria fase e bleed. (No motor antigo a mistura de mics era fixa
   na conversão; é exatamente o defeito que este desenho elimina.)
3. **Overhead e room são capturas estéreo do kit inteiro naquele golpe**,
   não canais isolados da peça: o overhead da caixa contém bleed do resto.
   Por isso eles **não somam na strip da peça** e sim em buses próprios
   (§6) — com nível por peça aplicado antes da soma (`micGain[close|oh|room]`
   por slot, guardado no preset). Kit sem stem de room/overhead simplesmente
   não tem o stem: o motor não inventa mic que a fonte não gravou; o send de
   reverb compensa. A conversão registra quais mics cada kit realmente tem.
4. **Camada de velocity com ganho de compensação** dentro da faixa (topo =
   1, base ≈ 0,55) para não haver salto audível entre camadas vizinhas.
   Crossfade entre camadas vizinhas fica como opção desligada por padrão
   (dobra vozes; só ligar se a calibração mostrar degrau).
5. **Round-robin sem repetir o take anterior**, com RNG de seed fixa:
   render offline e teste são reproduzíveis; a seed reseta ao carregar preset.
6. **Tamanho real é dado, não chute:** `diameterIn`/`depthIn` opcionais.
   Desconhecido = ausente no manifesto e marcado para confirmar na fonte;
   a tela usa o diâmetro para escalar o sprite (Hat With The Phat entra a
   20" no slot do chimbal, maior que um chimbal comum — é o esperado).
7. **Licença viaja com o kit:** manifesto carrega SPDX + texto de atribuição
   (CC-BY entra no NOTICE e na tela About); pack sem licença confirmada não
   é gerado pelo conversor.

## 4. Formato convertido dos samples (pack de kit)

Um diretório por kit, versionado e autossuficiente:

```
kits/studio/
  kit.json          manifesto (schemaVersion, peças, articulações, camadas,
                    takes, stems, tamanhos, finishId, licença/atribuição)
  audio/*.flac      um FLAC por stem (lossless, 24-bit quando a fonte é)
  LICENSE.txt  NOTICE.txt
  manifest.sha256   integridade; conversor e instalador conferem
```

- **Conversor offline** (ferramenta nossa, fora do plugin): lê as fontes nos
  formatos em que elas vêm (DrumGizmo XML, SFZ dos Karoryfer, pastas de WAV),
  com uma tabela de mapeamento **escrita à mão por kit** (fonte → slot/peça/
  articulação/camada/take/mic). Mapeamento automático por nome de arquivo é
  onde esse tipo de projeto apodrece; mão humana + validação automática.
- **Sem normalização por arquivo** (destruiria relação de velocity e de mic).
  O conversor mede e grava `gainDb` de calibração por peça (referência:
  golpe velocity ~100, janela RMS do ataque) e por stem; o equilíbrio final
  é do preset de fábrica, não da conversão.
- **Trim comum a todos os stems do take** (mesmo offset), para preservar o
  alinhamento close↔overhead↔room; relatório de DC, pico, silêncio e cauda
  cortada por take. Take com stem faltando ou duração divergente = erro de
  conversão, não warning silencioso.
- **Sample rate nativo preservado** no pack (44,1 ou 48 kHz conforme a
  fonte); em runtime o passo de leitura é `tune × srcSR/hostSR`. Nada de
  resample destrutivo na conversão.
- **Carga:** FLAC decodificado para float32 em RAM na troca de kit (thread de
  carga, §9), peça trocada carrega só ela. O conversor reporta MB decodificados
  por kit; se algum kit estourar o orçamento de RAM a definir com os números
  reais na mão, a alternativa é int16 com ganho por stem — decisão com dado,
  não agora. Streaming de disco fica fora: cauda de prato não pode depender
  de disco no meio do render.
- IRs de reverb **não são arquivos de terceiros**: geradas pelo nosso código
  com seed fixa (§7), em runtime ou pré-geradas no build com o mesmo código.

## 5. Fluxo de áudio

```
MIDI host / groove player / clique na peça
  → mapa nota→(slot, articulação) · CC pedal→abertura do hi-hat
  → humanização (velocity sempre; timing conforme §8)
  → seleção de camada + take (RR) → Voice (posição única p/ todos os stems)
  → stems: close ──► strip da peça ─┐
           overhead ► bus Overhead ─┤
           room ────► bus Room ─────┤
                                    ▼
  strip: Ø fase → EQ4 → compressor → fader → mute/solo → pan
         ├─► send reverb (pós-fader) ──► bus Reverb ──┐
         ├─► send paralelo (pós-fader) ► bus Paralelo ┤ (compressor esmagador)
         └─► rota de saída (master e/ou multi-out)    ▼
                                              bus Master → saída 1/2
```

- **Vozes:** até 128 simultâneas, cada uma lendo até 3 stems com a mesma
  posição (tune ± semitons por peça; interpolação cúbica em produção — o
  esqueleto usa linear só para o teste ser legível). Roubo de voz: primeiro
  voz em fade, depois a mais antiga; fade curto sempre, clique nunca.
- **Choke:** grupo por slot (hi-hat = grupo próprio; crash pode ter o seu).
  Novo golpe no grupo esvanece as vozes anteriores do grupo (fade ~5–15 ms
  conforme o caso: fechar o chimbal é rápido, abafar crash é mais lento).
  Choke manual de prato: note-off ou aftertouch polifônico quando habilitado
  nas Settings (e-drums), além de notas de choke dedicadas no mapa estendido.
- **Sample-accurate:** eventos MIDI dentro do bloco disparam na amostra
  certa (o bloco é fatiado nos offsets dos eventos), inclusive CC do pedal.
- **Pan law** de potência constante; fader com taper de console (−60…+6 dB,
  −∞ no fim do curso). Mute/solo: solo em qualquer strip silencia as outras
  strips, nunca os buses de retorno (reverb/paralelo/overhead/room têm
  mute/solo próprios e "solo-safe" por padrão).

## 6. Mixer: 14 strips + buses — e o lugar do overhead/room

Strip (×14, ordem e plaquetas aprovadas): kick, snare, tom1–3, floor, hihat,
crash1–2, ride, splash, china, cowbell, tambourine. Cada uma:

| Seção | Controles |
|---|---|
| Entrada | Ø fase (polaridade do close), medidor LED + GR |
| EQ 4 bandas | on/off; LF shelf/bell, LMF bell, HMF bell, HF shelf/bell — **Hz, dB e Q em todas** (±15 dB; faixas estilo SSL: LF 30–450 Hz, LMF 0,2–2,5 kHz, HMF 0,6–7 kHz, HF 1,5–16 kHz) |
| Dynamics | on/off; threshold, ratio, attack (contínuo 0,1–100 ms), release, makeup; joelho suave fixo |
| Sends | reverb e paralelo, pós-fader (pré-fader como opção por send fica para decisão, §13) |
| Saída | pan, CUT (mute), SOLO, fader, rota de saída |

Buses: **Paralelo** (compressor dedicado + return), **Reverb** (§7, return =
o mesmo parâmetro do knob de mix na tela do kit — um parâmetro só, dois
controles sincronizados, nunca dois ganhos em série escondidos) e **Master**
(fader + medidor; limiter de segurança **não** entra sem decisão, §13).

**Overhead e Room precisam de casa.** As decisões aprovadas listam 14 strips
+ paralelo/reverb/master, mas overhead/room separados (também aprovados) são
buses estéreo do kit e precisam de fader, EQ, sends e rota próprios — jogar
overhead dentro da strip de cada peça processaria o bleed da sala com o EQ e
o compressor de cada peça e impediria dosar a sala como um todo. Proposta
deste desenho: **dois buses de mic (Overhead e Room) com channel strip
completa**, visualmente como buses (não como peças), além dos três buses
aprovados. É a decisão nº 1 da fila do Gabriel (§13); a estrutura de dados
suporta os dois caminhos, mas o mixer da tela muda.

**Percussão:** 36 instrumentos não cabem em 14 strips de bateria. Proposta:
no kit de percussão as mesmas 14 strips são **remapeadas e reetiquetadas**
pelo layout (cajón na strip 1, congas nas seguintes…), com o mapa guardado no
preset; peças da biblioteca entram por troca no slot. Alternativa (mixer de
percussão separado com mais strips) custa tela e parâmetros — decisão §13.

**Roteamento de saídas:** até 8 pares estéreo (16 canais) em VST3/AU;
cada strip/bus escolhe master e/ou um par direto (máscara, não exclusivo —
dá para ouvir no master e gravar separado ao mesmo tempo). Standalone e
host sem multi-out: tudo cai no master. Layout de buses negociado com o
host; o núcleo sempre renderiza os 16 canais e o processor entrega os que
existirem.

## 7. Reverbs: 8 salas + plate + gated (sem mola)

Um motor de convolução, IR gerada por nós por sala (ruído amortecido
exponencial, decorrelacionado L/R, reflexões iniciais por taps, pré-delay e
damping por sala — alvos de RT60/pré-delay de `SALAS-REVERBS.md`: Garagem
0,6 s, Estúdio Pequeno 0,8 s, Clube 1,1 s, Estúdio Principal 1,4 s/25 ms,
Sala Grande 2,2 s/40 ms, Estádio 3,0 s/80 ms com ecos de arquibancada,
Igreja 3,5 s; **Seco = bypass**, só mics). Plate = IR densa e brilhante sem
reflexões iniciais; gated = IR + gate com sidechain do send (hold/release
anos 80). Cenário e luz trocam com a sala; plate/gated não trocam cenário.

- **Convolução particionada FFT** (primeira partição pequena = latência
  zero; partições crescentes para a cauda). Convolução direta só como
  referência de teste (está no esqueleto).
- Controles por sala: **mix** (return; é o knob da tela do kit), tamanho
  (escala o RT60 0,4–2×), pré-delay extra, damping de agudos e graves,
  largura. Mudar tamanho/damping regenera a IR **fora da thread de áudio**
  (debounce) e faz crossfade de ~50 ms entre motores — nunca clique, nunca
  travar o render.
- **Uma engine ou duas?** Sala e plate/gated ao mesmo tempo exigiriam dois
  convolvers e dois returns. Proposta: **um motor, 10 tipos** (8 salas +
  plate + gated) selecionados no bus de reverb; a tela do kit mostra as
  8 salas e, se o tipo for plate/gated, indica isso no seletor sem trocar o
  cenário. Decisão §13 (custo de CPU de dois convolvers é pagável; a dúvida
  é de uso, não de técnica).
- Nível dos mics de sala (bus Room) é **separado** do reverb, como aprovado:
  sala gravada do kit + sala gerada dosam independentes. No Seco, o knob de
  mix não tem o que dosar se o tipo for a sala — proposta: no Seco ele dosa
  o bus Room (a "sala" que resta), com o rótulo deixando isso claro; ou
  fica desabilitado. Decisão §13.

## 8. Hi-hat contínuo, humanização e o problema da latência

- **Hi-hat:** CC configurável (padrão **CC4**, invertível para pedal ao
  contrário) → abertura 0..1 lida **no instante do golpe**. As articulações
  da fonte têm abertura declarada no manifesto (fechado, meio, aberto…; o
  Hat With The Phat traz 12); o motor escolhe a mais próxima com histerese
  (pedal parado na fronteira não oscila). Notas 42/46 continuam funcionando
  para quem programa sem CC (abertura inferida da nota quando não há CC
  recente). Fechar o pedal choka as vozes abertas do grupo, com fade
  proporcional à velocidade de fechamento. **Chick** do pedal (nota 44 ou
  fechamento rápido cruzando o limiar) e **splash** (abertura rápida após
  chick) são detectados do CC com velocity estimada — comportamento de
  e-drum de verdade. Crossfade entre duas aberturas vizinhas (duas vozes)
  fica como refinamento opcional: com fontes de poucas aberturas, o salto
  entre articulações é o caráter do sample, não defeito a esconder.
- **Humanização de velocity:** desvio proporcional com seed, por peça e
  global; não apaga acento intencional (desvio relativo, teto ±18% no máximo).
- **Humanização de timing tem custo físico:** atrasar golpe que já chegou
  exige buffer — ou seja, **latência declarada** ao host (DAW compensa na
  reprodução; tocando ao vivo, vira atraso no dedo). Desenho: timing
  humanizado vale sempre para **groove player e audição** (o motor agenda,
  pode adiantar e atrasar em torno do grid sem latência extra) e, para MIDI
  do host, é **opcional com latência fixa declarada** (ex.: 12 ms) ligada
  por um interruptor explícito. Padrão proposto: desligado para MIDI ao
  vivo. Decisão §13 — é a segunda mais importante da fila.

## 9. Threading (regras duras)

| Thread | Faz | Nunca faz |
|---|---|---|
| Áudio | render, vozes, mixer, convolução, lê parâmetros suavizados | alocar, travar mutex, ler arquivo, liberar memória |
| Mensagem (UI) | tela, APVTS, presets, MIDI Learn | tocar em voz ou buffer de áudio |
| Carga | decodifica FLAC, monta Rig novo, gera IR | bloquear UI ou áudio |
| Coleta | libera Rigs/IRs antigos após o crossfade | liberar algo que o áudio ainda lê |

- **Troca de kit/peça:** monta-se um `Rig` imutável novo na thread de carga e
  publica-se com um ponteiro atômico; vozes antigas terminam em fade curto
  sobre o Rig antigo, que só é liberado depois (epoch/garbage adiado). A
  troca de peça visível é a mesma operação em miniatura (carrega uma peça).
- **Parâmetros:** APVTS → snapshot de valores lido por bloco, com suavização
  (rampa ~5–20 ms) em fader/pan/sends/mix para não zippar; EQ/compressor
  recalculam coeficientes só quando o valor muda de fato.
- **Filas lock-free SPSC:** UI→áudio (audição ao clicar na peça), áudio→UI
  (golpes para animação, medidores por atômicos). Groove player agenda notas
  com offset de amostra na mesma fila de eventos do MIDI do host — um caminho
  só de disparo, humanização e choke valem para os dois.
- **Estado/preset** salva fora da thread de áudio; recall aplica parâmetros e
  dispara carga de kit/peças se o preset trocar peças.

## 10. Mapa MIDI padrão (editável, com MIDI Learn)

General MIDI como base (o que DAW e groove esperam), extensões configuráveis:

| Nota | Slot/articulação | Nota | Slot/articulação |
|---|---|---|---|
| 35, 36 | kick hit | 49 / 57 | crash1 / crash2 |
| 37 | snare sidestick | 51, 59 | ride bow |
| 38 | snare hit | 53 | ride bell |
| 40 | snare rimshot | 52 | china |
| 50 / 48,47 / 45 | tom1 / tom2 / tom3 | 55 | splash |
| 43, 41 | floor | 56 | cowbell |
| 42 / 44 / 46 | hihat fechado/pedal/aberto (+CC4) | 54 | tambourine |

Extensões no mapa editável (defaults a validar): borda do chimbal, ride edge,
rim de tons, choke de pratos, e o mapa da percussão (36 instrumentos não
cabem no GM — mapa próprio documentado no preset e exportável). Canal MIDI
filtrável por strip; curva de velocity global + por peça; note-off ignorado
exceto choke habilitado. **MIDI Learn** herdado do Mr. M (Settings), valendo
para parâmetros do mixer e para remapear notas.

## 11. Parâmetros do plugin e presets

- **Automatizáveis (APVTS, IDs estáveis para sempre):** por strip ~29
  (fader, pan, mute, solo, fase, 2 sends, rota, EQ on+4×(Hz/dB/Q)+2 bell,
  comp on+threshold/ratio/attack/release/makeup) × 14 ≈ 406; buses
  paralelo/reverb/master e Overhead/Room ≈ 80; por slot volume/tune/pan +
  3 níveis de mic ≈ 84; globais (humanização, curva, mix de reverb) ≈ 15.
  **Total ≈ 580 parâmetros.** É muito, mas é o que uma console de verdade
  expõe; a alternativa (parâmetros só do que está na tela) quebra automação
  e recall. IDs nunca mudam depois da v1 — preset antigo tem de abrir.
- **Não automatizáveis (estado, não parâmetro):** kit, peças escolhidas,
  sala/cenário, groove selecionado. Trocar kit por automação no meio da
  música é pedir dropout; sala pode virar parâmetro choice com crossfade se
  Gabriel quiser (decisão §13).
- **Preset** (JSON versionado, fábrica e usuário no mesmo formato): kit +
  peças por slot, volume/tune/mics por peça, mixer inteiro, sala+reverb,
  humanização, mapa MIDI se alterado. 6 de fábrica por kit conforme a lista
  aprovada (Natural, Punch, Sala Grande, Seco, Vintage, gênero do kit);
  Worship é preset/curadoria, não kit novo. Usuário salva por cima, como no
  Mr. M. Migração de schema com teste: preset da versão N abre na N+1.

## 12. Plano de testes

1. **Unitários do núcleo** (sem JUCE, sem samples reais — padrão do esqueleto
   em `motor/`, que já cobre camada/RR/choke/multi-mic/hat CC/humanização/
   EQ/compressor/IR/gate/medição): crescer para mixer inteiro, roteamento,
   mute/solo, sends, roubo de voz, tune, troca de Rig.
2. **Render offline determinístico:** MIDI de referência (levada forte +
   varredura de velocity por peça + pior caso simultâneo kick+snare+crash+
   hat) renderizado a 44,1/48/96 kHz; comparação com golden por tolerância
   (RMS e pico), não bit a bit entre plataformas.
3. **Medição de presets sem clipping (portão de entrada):** cada preset de
   fábrica renderiza a referência acima; exige **true-peak ≤ −1,0 dBTP**
   (medição 4× oversampled; a do esqueleto é aproximação Catmull-Rom para
   teste, a de produção usa filtro de oversampling) e reporta RMS/LUFS
   aproximado. Preset que clipa volta para ajuste de trim **no preset** —
   não se resolve com limiter escondido no master.
4. **Convolução:** particionada × direta (erro máximo), troca de sala sem
   clique (energia do crossfade), Seco = bypass exato, gated corta no hold.
5. **Threading/RT:** stress de troca de kit durante render, TSan no núcleo,
   verificação de zero alocação no render (contador de `new` em build de
   teste), blocos de 32 a 4096 amostras, sample rates 44,1–192 kHz.
6. **Conversor:** validação de manifesto (camadas sem buraco, stems
   alinhados, licença presente, tamanhos declarados ou ausentes), relatório
   por kit conferido à mão na primeira conversão de cada fonte.
7. **Plugin:** pluginval (VST3), AU validation no macOS, matriz de DAWs que
   Gabriel usa (REAPER primeiro), multi-out, recall de estado, automação de
   um parâmetro de cada seção, latência declarada conferida com impulso.

## 13. Ordem de implementação, riscos e fila de decisões

**Ordem proposta** (cada fase com critério de saída verificável):

1. Núcleo: Rig/vozes/multi-mic/choke/hat/humanização (esqueleto → produção,
   interpolação cúbica, sample-accurate). *Saída: testes unitários + render
   offline de um kit de brinquedo.*
2. Conversor + 1 kit real completo (Studio/DRSKit) ponta a ponta.
   *Saída: relatório de conversão e MB/RAM reais; decide-se float × int16.*
3. Mixer completo + buses + roteamento + medidores. *Saída: null-test de
   bypass, solo/mute/sends testados.*
4. Reverb convolução particionada + 10 tipos + crossfade. *Saída: erro vs.
   direta e CPU medidos; demos de sala para Gabriel julgar.*
5. Processor JUCE: APVTS, estado, multi-out, MIDI Learn, latência.
   *Saída: pluginval + REAPER.*
6. UI: telas Kit (browser lateral aprovado), Mixer console, Grooves,
   Settings — sprites/cenários das frentes visuais. *Saída: screenshot real
   para aprovação antes de qualquer push visual.*
7. Presets de fábrica medidos (66) + conversão dos demais kits/bibliotecas/
   percussão. *Saída: relatório de clipping zerado.*
8. Instaladores Win/Linux/Mac + página, no pipeline do Mr. M.

**Riscos principais:** heterogeneidade das fontes (nem todo kit tem
overhead/room de verdade — o manifesto registra e o preset compensa; nunca
fingir mic); licenças a reconfirmar no download (CC-BY com atribuição;
ShittyKit tem pedidos extras do autor a registrar; AVL/Salamander CC-BY-SA
fora, como já decidido); tamanho total dos packs e do instalador; CPU da
convolução em máquinas fracas (mitigação: qualidade de convolução
configurável); AU com assinatura/notarização; ~580 parâmetros e automação
em DAWs antigas; articulações de hi-hat escassas em alguns kits (o CC escolhe
entre o que existe); tamanhos de peça desconhecidos em parte das fontes.

**Fila de julgamento/decisões para Gabriel** (nada disso trava as fases 1–2):

1. Overhead/Room como **dois buses com strip completa** no mixer (proposta
   deste desenho) ou só faders de retorno enxutos?
2. Humanização de timing no MIDI ao vivo: **desligada por padrão** (proposta),
   ligada com latência declarada, ou sempre ligada?
3. Reverb: **um motor com 10 tipos** (proposta) ou sala + plate/gated
   simultâneos com dois returns?
4. No **Seco**, o knob de mix dosa o bus Room (proposta) ou desabilita?
5. Percussão reusa as **14 strips remapeadas/reetiquetadas** (proposta) ou
   mixer próprio?
6. Master com **limiter de segurança opcional** (desligado por padrão) ou
   sem limiter, só medidor?
7. Sala automatizável via parâmetro (crossfade) ou só estado/preset?
8. Sends com opção pré-fader por strip, ou só pós-fader (proposta)?
9. HPF por strip na seção de EQ (console de verdade tem; não foi pedido) —
   entra ou não?
10. Teto de RAM por kit e tamanho de instalador aceitáveis (decide float32
    × int16 e quantos kits vão no instalador base × download separado).
