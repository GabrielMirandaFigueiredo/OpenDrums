# OpenDrums — Tela Mixer "console SSL 9000": especificação e esqueleto
28/12/2026 · Frente 5 (paralela) · **nada publicado, sem push, sem julgamento estético novo**
Fontes: `BRIEF-VISUAL.md` (decisões do Mixer) + leitura como texto de
`OpenDrums/plugin/MixView.h`, `core/Mixer.hpp`, `core/Eq.hpp` (clone da auditoria;
nenhum código executado/buildado). Direção de Gabriel conforme a tarefa da frente.

> **Divergências brief × tarefa (para Heitor conferir / Gabriel decidir — segui a tarefa):**
> 1. Faceplate: brief diz "azul-acinzentada clara"; tarefa diz "cinza". Spec usa cinza
>    azulado neutro (meio-termo nomeado, §4) — decisão final de Gabriel no screenshot.
> 2. Cores do EQ: brief "vermelho/amarelo/verde/azul"; tarefa "vermelho/verde/azul/marrom".
>    Spec usa as da tarefa (HF vermelho, HMF verde, LMF azul, LF marrom).
> 3. Dynamics: brief "threshold/ratio/attack/release"; tarefa e core atual
>    "threshold/ratio/makeup/release + ON/FAST" (attack vira botão FAST). Spec segue o core.
> 4. **Conta de knobs não fecha:** tarefa diz 18 = dynamics 4 + EQ 11 + sends 2 + pan 1,
>    mas o EQ do core tem **10** knobs (HF 2 + HMF 3 + LMF 3 + LF 2; `EqParams` não tem
>    11º parâmetro; o `eq_[11]` do `MixView.h` atual também lista só 10 no comentário).
>    Total real hoje = **17**. Para fechar 18 sem inventar, a spec reserva o slot do
>    **TRIM de entrada** no topo da strip (a SSL 9000 tem trim; útil p/ nivelar kits),
>    marcado `[PENDENTE Gabriel]`: se ele recusar, a strip fica com 17 knobs e o slot
>    vira respiro/medidor maior. Nenhum parâmetro novo entra sem o ok dele.

---

## 1. Conceito e regras fixas

- Console analógica fotorrealista, channel strip por channel strip, **1 canal por strip,
  1 fader por strip**. Cara de SSL 9000: faceplate cinza, knobs cilíndricos com tampa
  colorida, botões bege, silkscreen impresso, parafusos nos cantos, laterais de madeira
  nas bordas da tela. **Sem logo/marca de terceiros** (nem "SSL" escrito; só a linguagem
  visual). Marca na tela: Yaguareté Audio, discreta, na barra superior herdada.
- Sem glassmorphism nesta tela (vidro translúcido fica em Kit/Grooves).
- **14 strips** na ordem canônica do core (`kNumStrips = 14`):
  kick, snare, tom1, tom2, tom3, floor, hihat, crash1, crash2, ride, splash, china,
  cowbell, tambourine — com **rolagem horizontal**.
- **3 buses fixos à direita**, fora da rolagem, sempre visíveis:
  **Paralelo** (compressão paralela), **Reverb** (retorno), **Master**.
- Cadeia por strip (core, `Mixer.hpp`): fase → EQ → compressor → fader → mute/solo →
  pan → sends (reverb, paralelo) → saídas. A ordem visual de cima a baixo segue a
  convenção de console (dynamics/EQ em cima, fader embaixo), não a ordem do sinal.
- Peça ausente no kit (ex.: kit sem china): strip continua visível, **apagada**
  (faceplate escurecida ~40%, controles inertes, plaqueta com "—"), nunca some —
  posição das strips é memória muscular. (O `MixView` atual já tem `present_`/`setSlot`.)

## 2. Grade da strip (de cima a baixo)

Unidade base de projeto (escala 1,0×): **strip = 96 px de largura × 768 px de altura**
(área útil da tela Mixer ≈ 768 px em janela 1280×860 com barra superior; tudo escala
junto, §7). Medidas abaixo em px @1,0× e em fração da largura da strip (W=96).

| # | Seção | Altura | Conteúdo |
|---|--------|-------:|----------|
| 0 | Parafusos + respiro | 14 | 2 parafusos Phillips nos cantos superiores |
| 1 | Medidores | 92 | LED de nível vertical (esq.) + LED de gain reduction (dir.), escala impressa ao lado |
| 2 | TRIM `[PENDENTE]` | 52 | knob cinza pequeno + rótulo TRIM (ver divergência 4) |
| 3 | DYNAMICS | 168 | título silkscreen; 4 knobs em grade 2×2; botões ON e FAST |
| 4 | EQUALISATION | 252 | título; 4 bandas empilhadas (HF, HMF, LMF, LF), knobs concêntricos; botões BELL (HF/LF) e ON |
| 5 | SENDS | 64 | 2 knobs pequenos lado a lado: REV, PAR |
| 6 | PAN + fase | 56 | knob de pan centrado; botão Ø (fase) ao lado |
| 7 | CUT / SOLO | 34 | 2 botões bege largos lado a lado |
| 8 | Seletor de saída | 30 | botão-plaqueta com destino resumido (ex.: "MST", "MST+3/4") → popup checklist |
| 9 | Fader | 150 | fader longo vertical, escala impressa dos dois lados, cap bege |
| 10 | Plaqueta do canal | 30 | nome da peça (KICK, SNARE…) em plaqueta escura com texto claro |
| 11 | Parafusos + respiro | 14 | 2 parafusos nos cantos inferiores |
| | **Total** | **956** → ver nota | |

**Nota de altura (Severa):** a soma honesta das seções (956) passa dos 768 mirados.
Não escondo isso com fonte miúda. Três saídas, decisão de Gabriel com screenshot:
(a) janela padrão mais alta (Mixer pede ~1000 px de altura @1,0×; em tela 1080p cabe
com barra superior, sem folga); (b) comprimir Dynamics para 1 fileira de 4 knobs
menores e EQ com concêntricos mais apertados (ganha ~110 px, knobs de 44→36 px);
(c) rolagem vertical da strip (ruim: fader e plaqueta somem). **Recomendação: (a) com
um pouco de (b)** — altura de projeto 880 px, EQ 252→232, dynamics 168→148,
medidores 92→80, fader 150→140. A grade do esqueleto (`mixer/MixerLayout.h`) usa a
versão 880 e cada seção é constante nomeada, fácil de reequilibrar.

Larguras internas: margem lateral 8 px; knobs grandes Ø44 (anel externo concêntrico),
centro Ø28, Q Ø22, knobs de dynamics Ø34, sends/pan/trim Ø30, botões bege 34×18
(CUT/SOLO 38×20), fader: trilho 6 px centrado, cap 34×16, curso 118 px.
Divisórias entre seções: linha silkscreen fina + título da seção em caixa alta
espaçada, como console de verdade (DYNAMICS, EQUALISATION, SENDS).

### 2.1 Dynamics (4 knobs + 2 botões)
Grade 2×2: THRESHOLD | RATIO / MAKEUP | RELEASE. Tampas pretas/cinza-escuras com
indicador branco (dynamics não usa cor de banda). Botões bege ON (liga o compressor)
e FAST (attack rápido) embaixo da grade, lado a lado. LED de GR no topo (§2, seção 1)
só acende com ON ligado.

### 2.2 EQ (10 knobs concêntricos + 3 botões) — estilo SSL
Cada banda é um **conjunto concêntrico**: anel externo = frequência (Hz), centro =
ganho (dB); nas bandas médias, um knob menor de Q ao lado (canto inferior direito do
conjunto). Ordem de cima a baixo: HF, HMF, LMF, LF.
- HF: anel Hz + centro dB, tampa **vermelha**; botão BELL (shelf↔bell) ao lado.
- HMF: anel Hz + centro dB, tampa **verde**; Q menor ao lado.
- LMF: anel Hz + centro dB, tampa **azul**; Q menor ao lado.
- LF: anel Hz + centro dB, tampa **marrom**; botão BELL ao lado.
- Botão ON do EQ no rodapé da seção (ou ao lado do título EQUALISATION).
Interação concêntrica: arrastar no anel gira Hz, no centro gira dB (hit-test por raio);
scroll do mouse sobre o conjunto = dB, com Shift = Hz (proposta; confirmar no teste).
Indicadores: linha branca no anel e no centro, independentes. Escala silkscreen em
volta de cada conjunto com os extremos da banda (ex.: HF 1.5k–16k, ±15).

### 2.3 Sends, pan, fase, CUT/SOLO, saída
- SENDS: REV (tampa azul-clara) e PAR (tampa laranja) — cores distintas das bandas
  para não confundir com EQ; rótulo silkscreen embaixo de cada um. `[cores: proposta,
  Gabriel julga no screenshot]`
- PAN: knob cinza com detente central (clique duplo/Alt-clique volta ao centro, como
  todos os knobs: reset ao default). Escala L–C–R impressa.
- Fase: botão bege Ø (inverte polaridade), LED vermelho quando ativo.
- CUT (mute) e SOLO: botões bege largos; CUT ativo = LED vermelho + strip escurece
  levemente; SOLO ativo = LED âmbar piscando devagar nas strips cortadas pelo solo
  alheio (convenção de console) — `[piscar: proposta]`.
- Saída: o core aceita **múltiplos destinos por strip** (`outMask`, 25 rotas: Master,
  8 pares estéreo, 16 mono). Um ComboBox simples (como no `MixView` atual) não expressa
  isso: o controle é um botão-plaqueta que abre **popup com checklist** das 25 rotas,
  agrupadas (Master / Estéreo 1/2…15/16 / Mono 1…16), e o rótulo resume ("MST",
  "MST+3/4", "5+6"…). Default: só Master (`kDefaultRoute`).

### 2.4 Fader e plaqueta
Fader longo, escala impressa **−60 … +6 dB** (faixa do core), marca de unidade (0)
destacada, números em +6/0/−5/−10/−20/−40/−∞. Cap bege com linha central. Leitura
numérica ao arrastar (tooltip/balãozinho com dB, some ao soltar) — console não tem
display, mas o usuário de plugin precisa do número. Plaqueta embaixo: nome da peça
em caixa alta; clique na plaqueta = selecionar a peça (sincroniza com a tela Kit)
`[proposta]`.

### 2.5 Medidores
- Nível: coluna de LEDs (verde → âmbar → vermelho), pico com queda lenta
  (comportamento já existente no `Meter` atual), escala 0/−6/−12/−24/−48 impressa.
  Fonte: `takeStripPeak()` do core (pico linear desde a última leitura).
- GR: coluna menor, acende **de cima para baixo** (redução), LEDs âmbar/vermelho,
  escala 0/−3/−6/−12/−20. Fonte: `stripGainReductionDb()`.
- Master: par L/R (`takeMasterPeak(0/1)`); Paralelo: GR (`parallelGainReductionDb()`)
  + nível do retorno `[nível do retorno e do reverb: core ainda não expõe — pendência
  de DSP, §9]`.

## 3. Buses fixos à direita

Mesma largura de strip (96 px), faceplate um tom mais escura para separar visualmente,
separador vertical com sombra. Ordem: **PARALELO | REVERB | MASTER** (master por último,
na borda, como console).

- **Paralelo:** plaqueta "PARALLEL"; dynamics completa igual à strip (threshold, ratio,
  makeup, release, FAST; **sem ON** — o core sempre comprime, `comp.on` é ignorado);
  medidor de GR + nível; fader de retorno (`returnDb`, default −8); CUT do retorno
  `[proposta: precisa de parâmetro novo]`. Defaults do core: thr −30, ratio 8,
  makeup +6, release 120 ms, FAST ligado.
- **Reverb:** plaqueta "REVERB"; seletor de sala **não** duplica aqui (fica no topo,
  decisão registrada; o knob de mix na tela Kit e os sends por strip dosam a
  quantidade); fader de retorno (`returnDb`, default −8); medidor de nível do retorno
  `[core não expõe ainda]`; espaço reservado para decay/pre-delay se Gabriel quiser
  controles do reverb no mixer `[PENDENTE — parâmetros de `ReverbParams` não lidos
  nesta frente]`.
- **Master:** plaqueta "MASTER"; medidores L/R grandes; fader master (`masterDb`);
  botões DIM e MONO `[proposta: parâmetros novos, Gabriel decide]`; laterais de
  madeira fecham a tela depois do master.

## 4. Materiais, cores, tipografia

- Faceplate: cinza azulado neutro (base ≈ #8A9199 a #9AA1A8 com textura de metal
  escovado sutil e vinheta por strip), strips separadas por sulco escuro de 2 px.
  Buses um tom abaixo (≈ #767E87). `[valores de partida p/ o Blender, não decisão]`
- Knobs: cilindro de alumínio escuro com tampa colorida (EQ) ou preta/cinza
  (dynamics/pan/trim), indicador branco gravado, sombra projetada suave para baixo.
- Botões: bege/marfim (≈ #E8DCC4), relevo, LED embutido no canto superior.
- Silkscreen: texto impresso escuro (≈ #2B2F33) sobre a faceplate; títulos de seção
  em caixa alta com tracking largo; rótulos de knob embaixo do knob, 8–9 px @1,0×;
  números de escala 7–8 px. Fonte: sans humanista condensada estilo console
  (ex.: licenças livres a confirmar na implementação — não embutir fonte de terceiro
  sem licença). Sem logo de terceiros em nenhum lugar.
- Plaquetas: fundo quase preto, texto marfim, leve brilho de acrílico.
- Madeira: laterais esquerda/direita da tela (faixas de ~18 px), mesma madeira do
  conceito aprovado do kit, para amarrar as telas.

### Estados dos botões (todos)
Repouso (bege, LED apagado) · hover (bege clareia ~4%) · pressionado momentâneo
(desce 1 px, sombra interna) · ativo/latch (LED aceso na cor da função: ON verde,
FAST âmbar, BELL azul, Ø vermelho, CUT vermelho, SOLO âmbar) · desabilitado
(strip de peça ausente: tudo dessaturado/escurecido, sem hover). Foco de teclado:
anel fino âmbar (acessibilidade; console não tem, plugin precisa).

## 5. Mapa de parâmetros

IDs propostos (APVTS): `stripNN_<nome>` com NN=00…13 na ordem canônica;
buses `par_*`, `rev_*`, `master_*`. Ranges/defaults vindos do core onde lidos;
`[confirmar]` = não lido nesta frente (Compressor.hpp/Reverb.hpp fora do escopo).

| Controle | Parâmetro core | Range | Default |
|---|---|---|---|
| Fader | `StripParams.faderDb` | −60…+6 dB | 0 |
| Pan | `pan` | −1…+1 | 0 |
| CUT / SOLO / Ø | `mute` / `solo` / `phase` | bool | off |
| Send reverb / paralelo | `sendReverb` / `sendParallel` | 0…1 | 0 |
| Saída | `outMask` (25 rotas) | bitmask | só Master |
| Dyn threshold/ratio/makeup/release | `comp.*` | `[confirmar em Compressor.hpp]` | `[confirmar]` |
| Dyn ON / FAST | `comp.on` / `comp.fastAttack` | bool | `[confirmar]` |
| EQ ON | `eq.on` | bool | off |
| HF Hz / dB / BELL | `eq.hfFreq/hfGain/hfBell` | 1.5k–16k Hz / ±15 dB / bool | 8k / 0 / shelf |
| HMF Hz / dB / Q | `eq.hmfFreq/hmfGain/hmfQ` | 0.6k–7k / ±15 `[Q: confirmar]` | 3k / 0 / 1 |
| LMF Hz / dB / Q | `eq.lmfFreq/lmfGain/lmfQ` | 0.2k–2.5k / ±15 `[Q: confirmar]` | 800 / 0 / 1 |
| LF Hz / dB / BELL | `eq.lfFreq/lfGain/lfBell` | 30–450 Hz / ±15 / bool | 100 / 0 / shelf |
| TRIM `[PENDENTE]` | — (não existe no core) | proposta −24…+24 dB | 0 |
| Paralelo: dyn + retorno | `ParallelBusParams` | idem dyn; retorno dB | thr −30, ratio 8, makeup +6, rel 120 ms, FAST on, retorno −8 |
| Reverb: retorno | `ReverbBusParams.returnDb` | dB `[range confirmar]` | −8 |
| Master | `masterDb` | `[confirmar; proposta −60…+6]` | 0 |

Frequências de EQ em escala logarítmica no knob (skew), ganhos lineares com detente
suave em 0. Sends: taper de áudio (skew ~0,5) `[proposta]`.

## 6. Componentes JUCE necessários

Reaproveitar o que o `MixView.h` atual já tem de estrutura (KnobCell, Meter,
ChannelStrip, MixView com Viewport + buses fixos) e trocar a pele/composição:

- `MixerView` (tela): `juce::Viewport` horizontal (strips) + 3 bus strips fixas +
  laterais de madeira; timer de medidores (~30 Hz) lendo os picos do core.
- `StripComponent` ×14 e `BusStripComponent` ×3 (variantes paralelo/reverb/master).
- `SpriteKnob` (subclasse de `juce::Slider` rotary ou Component próprio): desenha
  frame de filmstrip pré-renderizado; arrasto vertical, scroll, Alt-clique reset,
  digitação de valor com clique duplo `[proposta]`.
- `ConcentricEqKnob`: dois `SpriteKnob` sobrepostos com hit-test por raio
  (anel × centro) + Q menor ao lado; é o componente mais delicado da tela.
- `SpriteFader`: `juce::Slider` linear vertical com cap de sprite e escala desenhada.
- `BeigeButton`: `juce::ToggleButton` com sprites de estado + LED (ON/FAST/BELL/Ø/
  CUT/SOLO/DIM/MONO).
- `LedMeter`: nível e GR (evolução do `Meter` atual), LEDs desenhados ou sprite de
  coluna com máscara por nível.
- `RouteButton` + popup checklist (`juce::PopupMenu` com itens marcáveis agrupados,
  ou `juce::CallOutBox` próprio se o menu ficar feio na pele de console).
- `NamePlate`: plaqueta com nome da peça, estado presente/ausente.
- Attachments APVTS: `SliderAttachment`, `ButtonAttachment` (já usados hoje);
  `outMask` via parâmetro int + listener (não é attachment padrão).
- LookAndFeel próprio mínimo (popup de rotas, tooltip de valor, scrollbar discreta
  estilo console — fina, escura, só aparece no hover `[proposta]`).

## 7. Comportamento

- **Rolagem horizontal:** viewport só das 14 strips; buses e madeira fixos.
  Scroll do mouse sobre a área de strips = rola horizontalmente, **exceto** sobre
  knob/fader (aí ajusta o controle) `[conflito clássico: testar com Gabriel]`.
  Arrastar o fundo da faceplate também rola. Teclas ←/→ rolam uma strip.
  Indicador discreto de posição (mini-mapa ou scrollbar fina embaixo).
- **Redimensionamento 0,65×–1,6×** herdado do Mr. M: a tela inteira escala por
  transform/relayout proporcional a partir do projeto @1,0×; sprites renderizados
  em 2× para não borrar até 1,6×. Em 0,65× a strip tem ~62 px — rótulos de 8 px
  viram ~5 px: aceitável como "vista geral", mas conferir legibilidade no screenshot
  (Severa). Altura acompanha a largura (proporção travada da tela Mixer).
- **Sprites do Blender (Vera):** filmstrips de knob por cor de tampa
  (vermelho/verde/azul/marrom/preto/cinza/azul-claro/laranja), anel externo e centro
  como sprites separados (giram independentes), Q menor, cap de fader, botões bege
  (repouso/pressionado + LED como camada), faceplate como textura tileável com
  sulcos, parafusos, madeira. Resolução 2× do tamanho @1,0×; frames de knob:
  64–128 por volta útil (270°) `[confirmar com o pipeline do Mr. M]`. Silkscreen
  (texto/escalas) desenhado em código por cima da textura — texto em sprite borra
  ao escalar e impede tradução.
- **Medidores:** timer 30 Hz, queda balística suave, peak-hold curto; sem alocação
  no timer; leitura via atomics que o core já expõe.
- **Presets/Settings/Updates/Donate:** pacote herdado do Mr. M fica na barra superior;
  preset guarda também o estado completo do mixer (é APVTS, vem de graça).
- **Acessibilidade mínima:** ordem de Tab por strip de cima a baixo, foco visível,
  nomes acessíveis ("Kick EQ HF gain") nos controles.

## 8. Esqueleto de código (só estrutura, sem build)

Em `mixer/` (não compila sozinho de propósito; é mapa para o Ciro):
- `MixerLayout.h` — constantes da grade (§2), cores, tamanhos, ordem das strips,
  tabela de seções; sem dependência de JUCE.
- `MixerComponents.h` — declarações das classes da §6 com membros e assinaturas,
  comentadas com a seção da spec; inclui JUCE só como referência de tipos.
- `README.md` — como usar o esqueleto e o que falta decidir.

## 9. Ordem de implementação sugerida

1. **Decisões de Gabriel** (fila §10) — principalmente altura da tela e o 18º knob.
2. Grade em código com retângulos coloridos (sem sprite) + screenshot real p/ ele
   aprovar proporções (estado aprovado congelado, regra do Mr. M).
3. Componentes funcionais com desenho vetorial simples: SpriteKnob (placeholder),
   concêntrico com hit-test por raio, fader, botões, medidores, popup de rotas;
   ligar ao APVTS/core existente; Tito testa interação (arrasto, scroll, reset).
4. Pendências de DSP: medidores de retorno (paralelo/reverb), ranges de
   `Compressor.hpp`, TRIM/DIM/MONO/CUT-do-paralelo se aprovados.
5. Sprites do Blender (Vera) + faceplate/madeira (Otto/Luzia); trocar a pele sem
   mexer na grade; screenshot real → aprovação de Gabriel antes de qualquer push.
6. Heitor confere contra as decisões; Severa caça controle faltando (checklist §5
   × tela, um a um); ciclo extra só nos reprovados.

## 10. Fila para Gabriel

1. Altura da tela: janela ~1000 px, comprimir knobs, ou meio-termo 880 px (§2)?
2. O 18º knob: TRIM de entrada no topo, ou strip com 17 knobs mesmo?
3. Faceplate cinza puro ou cinza azulado claro (brief × tarefa)?
4. Cores de EQ marrom no LF (tarefa) ou amarelo (brief)? Cores dos sends (proposta)?
5. Controles novos propostos: DIM/MONO no master, CUT no retorno do paralelo,
   decay/pre-delay do reverb no mixer — entram ou não?
6. Scroll do mouse sobre a strip rola a tela ou só ajusta knob sob o cursor?


## Atualização v4 — correções de Gabriel (28/12/2026 15:03)

- Botão MASTER removido. No lugar, **caixa seletora de saídas do plugin**
  (plaqueta `OUT  Master · 1/2  ▾` na strip) mostrando os destinos ativos;
  clique abre popup checklist dos 25 destinos do `outMask` (Master + 8 pares
  estéreo 1/2..15/16 + 16 mono). É roteamento interno do plugin para tracks
  da DAW (uma track do VST enviando peças separadas para outras tracks, mixando
  cada peça separadamente), **não** saída de hardware da interface.
- **TRIM fica**, menor (knob e seção compactos) — 18 knobs por strip.
- **Medidores saem do topo**; LEVEL e GR ficam **ao lado do fader**, na mesma
  altura do curso.
- **Fader bem mais longo** com o espaço liberado (curso ~220 px @1.0x no
  esqueleto, contra 118 antes).
- Placa metálica **cinza chumbo bem escuro** (`#26262C`), silkscreen claro.
- Mantidos: fita crepe com nome à mão, traços dos knobs alinhados, sends
  REV/COMP em seção própria, DYNAMICS no lugar, MUTE/SOLO, só "EQ", desgaste
  natural não padronizado, padrão de materiais do Mr. M.
- Sem lateral de madeira na tela do Mixer (Gabriel 28/12 15:16).

## Atualização v5 — logo na barra superior (Gabriel 28/12/2026 15:20)

- Logo da onça Yaguareté Audio (rosto dourado, mesma arte do Mr. M) na
  **barra superior da tela, à esquerda das abas** Kit/Grooves/Mixer/Settings,
  altura ~52 px numa barra de 66 px @1.0x, cor dourada original sobre o
  fundo escuro da barra. Escolha de Gabriel entre as opções (placa do
  Master, barra superior, cada strip, rodapé).
- A barra superior é **compartilhada** entre Kit, Grooves, Mixer e Settings:
  a logo fica no mesmo lugar e tamanho nas quatro telas, como identidade
  única do plugin. Seletor de sala e knob de mix de reverb seguem à direita.
- Composição v5 = v4 aprovada + só essa adição
  (`mixer/compor_mixer_v5.py` → `mixer/mixer-realista-v5.png`).
