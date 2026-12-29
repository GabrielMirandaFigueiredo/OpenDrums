# OpenDrums — especificação de sprites e hit-testing da cena
28/12/2026 · Otto (modelagem 3D) + Ciro (integração) · frente de preparação, estado
congelado para Gabriel julgar ao acordar. Nada publicado, nenhuma decisão estética
final, nenhum arquivo aprovado alterado (hashes conferidos antes/depois da prova).
Blender **presente** (4.0.2, `/usr/bin/blender`) — pipeline provado com a caixa da
cena v1 (§9). A cena v2/kits/salas rodam em frente separada; isto aqui só consome a
cena quando ela for aprovada.

## 1. Modelo de composição (a decisão central)
A tela do kit é montada em camadas, todas na mesma câmera/luz da cena aprovada:

1. **Fundo por sala** (`bg/sala-<id>@2x.jpg`): cenário + palco + plateia, **sem**
   kit e sem hardware do kit. 8 salas = 8 fundos.
2. **Sombra de contato** por peça: blob gerado do alfa do sprite (multiply),
   tingido por sala em código. Sem isso a peça trocada "flutua".
3. **Peças** (`kits/<kit>/<slot>-<peça>@2x.png`): sprite recortado com alfa,
   desenhado na ordem `z` do `slots.json` (atrás → frente).
4. **Foreground por sala** (`fg/sala-<id>@2x.png`, alfa): o que fica **na frente**
   das peças — estantes/mics que cruzam os pratos, banquinho, pedal do bumbo,
   pedal do chimbal, baquetas/toalha. Sem esta camada, trocar um prato apaga o
   boom do overhead que passava na frente dele (furo clássico; Severa).
5. **Grade de cor por sala** aplicada em código sobre as peças (tint/curva por
   sala): a peça é renderizada uma vez sob a luz da Sala Grande e "religada" nas
   outras 7 salas por grade, não por 8 renders. **Ressalva honesta**: grade não
   muda direção de luz nem reflexo; nas salas extremas (Seco booth, Estádio à
   noite) pode não bastar. Plano B orçado em §8: renderizar as peças em 3
   famílias de luz (palco quente / estúdio neutro / noite fria) = 3× o custo de
   render e de assets das peças. **Decisão de Gabriel** após ver a primeira troca
   de sala com peça trocada — não decidir no escuro agora.

Silkscreen/texto: nenhum nos sprites (padrão Mr. M); rótulo de peça/sala é código.

## 2. Canvas, resolução e escala
- Canvas da cena @1,0×: **1280×720** (o tamanho da cena v1 aprovada; ocupa os 4/5
  direitos da Interface 2, browser lateral ~320 px → janela ~1600×720+barra).
- Master de render **2× = 2560×1440** (padrão Mr. M: sprites 2× para não borrar
  até a UI em 1,6×; em 1,6× a cena exibe 2048 px de largura < 2560 do master).
- UI redimensionável **0,65×–1,6×** por transform proporcional; offset/tamanho de
  cada sprite guardados em **fração do canvas** no manifesto — nenhum pixel
  absoluto no código da UI.
- Sprite é **recortado** (bbox do alfa + 4 px de margem), não full-frame: a caixa
  da prova ocupa 143×111 px @1× (1,2% do canvas) e 47 KB de PNG; full-frame
  transparente da mesma peça tem 416 KB. Recorte + offset é ~19× menor aqui.
- Fundo em JPG (sem alfa, foto cheia); peças/foreground em PNG RGBA. WebP lossy
  com alfa cortaria mais, mas exige conferir suporte no JUCE do projeto — fica
  como otimização posterior medida, não premissa.

## 3. Convenção de nomes e pastas (assets finais)
```
assets/
  bg/sala-<seco|garagem|estudio-pequeno|estudio-principal|clube|sala-grande|igreja|estadio>@2x.jpg
  fg/sala-<id>@2x.png
  kits/<kit>/<slot>-<peca>@2x.png          ex.: kits/rusty/floor-tom-18x16@2x.png
  biblioteca/frankensnare/<peca>@2x.png    ex.: biblioteca/frankensnare/maple-14x65@2x.png
  biblioteca/hat-phat/hihat-topo@2x.png, hihat-baixo@2x.png
  percussao/<instrumento>@2x.png
  sprites.json                             manifesto (offset, tamanho, pivô, zonas, z)
```
IDs em minúsculas ASCII com hífen, iguais aos IDs do motor (`kit.json`/`finishId`);
nome de arquivo nunca carrega marca de terceiro. Miniatura do browser lateral é
downscale do próprio sprite em código — zero render extra.

## 4. Mapa peça ↔ slot ↔ strip (14 strips)
Ordem canônica do core (`MOTOR-NOVO.md` §6, `MIXER-SSL.md`): kick, snare, tom1,
tom2, tom3, floor, hihat, crash1, crash2, ride, splash, china, cowbell,
tambourine → strips 0–13. Slot é o lugar (posição/tamanho na cena, strip, choke);
peça é o instrumento sampleado trocável por família (motor §3). Configuração
máquina-legível em `sprites-pipeline/slots.json` (z, diâmetro canônico, objetos
da cena v1, animação, zonas).

| Slot | Strip | Ø canônico | Na cena v1 | Animação | Zonas de clique |
|---|---|---|---|---|---|
| kick | 0 | 22" | Bumbo + batedor | batedor gira | centro |
| snare | 1 | 14" | Caixa | pulso | centro/borda/aro (sidestick/rimshot) |
| tom1 | 2 | 10" | Tom1 | pulso | centro/aro |
| tom2 | 3 | 12" | Tom2 | pulso | centro/aro |
| tom3 | 4 | 13" | Surdo1* | pulso | centro/aro |
| floor | 5 | 16" | Surdo2 | pulso | centro/aro |
| hihat | 6 | 14" | ChimbalTopo+Baixo | abertura CC | cúpula/corpo/borda |
| crash1 | 7 | 16" | CrashEsq | balanço | cúpula/corpo/borda |
| crash2 | 8 | 18" | CrashDir | balanço | cúpula/corpo/borda |
| ride | 9 | 20" | Ride | balanço | cúpula/corpo/borda |
| splash | 10 | 10" | **sem posição** | balanço | corpo/borda |
| china | 11 | 18" | **sem posição** | balanço | corpo/borda |
| cowbell | 12 | ~6" | **sem posição** | pulso | corpo/boca |
| tambourine | 13 | ~10" | **sem posição** | balanço | pele/platinelas |

\* Studio tem 1 tom suspenso + 2 surdos; na v1 o Surdo1 ocupa a posição visual do
tom3. Confirmar na v2 se a posição canônica do tom3 é suspensa ou de chão — kits
diferem (Metal: 2 suspensos + 2 surdos; Jazz: 1+1) e a posição precisa servir a
todos sem a peça "pular" ao trocar de kit. **Furo nomeado (Severa)**: splash,
china, cowbell e tambourine têm strip mas **não têm lugar na cena v1**; a v2
precisa modelar as 4 posições canônicas (proposta: splash centro entre tons e
crash2; china extrema direita atrás do ride; cowbell sobre o bumbo; tambourine
junto ao chimbal) ou esses slots só existem no mixer. Peça ausente no kit: slot
vazio na cena (estante some junto? — proposta: some a peça, fica a estante vazia
só onde ela é do foreground; strip apagada no mixer, já decidido).

**Peças além dos 14 slots** (Arena 2 bumbos/2 rides, Metal 3 crashes/2 chinas/
2 splashes, Naked 5 tons, Rusty stack/sizzles, Extreme zilbel/chinas 8"/10"):
proposta de **posições extra** (`kick2`, `tom4`, `crash3`, `china2`, `splash2`,
`ride2` no `slots.json`) que compartilham a strip da família — o kit aparece
inteiro como foi sampleado, sem inventar strip nova. Alternativa (peça extra só
como troca no slot) esconde a identidade do kit. **Decisão de Gabriel**; o
orçamento em §8 conta as duas.

**Percussão**: cena própria na mesma câmera (conceito aprovado), mesmos 8 fundos;
36 instrumentos + bobobo×5 + cajón Gogodze + 8 objetos Sommerhack como sprites
no layout de percussão, strips remapeadas/reetiquetadas (proposta do motor §6,
decisão pendente). Sprite por instrumento, mesma convenção.

## 5. Lista de sprites por kit (cobertura Tito, do inventário)
Peças sampleadas por kit (`INVENTARIO-SAMPLES.md`) = sprites a renderizar, cada
uma no acabamento e **tamanho real** do kit. Ø conhecido entra no manifesto;
"não informado na fonte" usa o Ø canônico do slot, marcado como assumido.

| Kit | Peças (sprites) | Tamanhos reais conhecidos |
|---|---|---|
| Studio | 9: kick, snare, tom1, floor×2, hihat(2), crash×2, ride | nenhum informado → canônicos assumidos |
| Arena | 13: kick×2, tom×3, floor, snare, hihat(2), crash×2, ride×2, china | nenhum informado |
| Rusty | 13: kick, snare, tom 22/18/15/14, hihat(2), ride, crash, china, sizzle-ride, sizzle-crash, stack | kick 24×18, snare 14×8, hihat 14, ride 22, crash 17, china 18, sizzles 19/17, stack 21+16+14 |
| Unruly | 8: kick, snare 22/14/13, hihat(2), crash, ride, woodblock | kick 20, hihat 14, crash 16, ride 20 |
| Jazz | 7: kick, snare, hihat(2), tom, floor, crash, ride | nenhum informado |
| Brushes | 15: kick, cajón, snare, hihat(2), crash, ride, splash, china, crash quebrado, splash rachado, tom 16/13/12/10/8 | kick/cajón 20, tons como listados |
| Metal | 14: kick, tom×2, floor×2, snare, hihat(2), crash×3, ride, china×2, splash×2 | nenhum informado |
| Extreme | 14: kick×2, tom×3, floor, snare, hihat(2), crash×2, china, china 8, china 10, zilbel, ride | crash 16, china 18/8/10 |
| Naked | 16: kick, tom 10/12/13/14/16, snare 14×5 + 13×6,5, splash×2, crash×2, china×2, ride, hihat(2) | cascos como listados; pratos não informados |
| Vintage | 8: kick, snare, tom×3, hihat(2) + crash/ride **emprestados** (proposta Unruly 16/20, aguardando Gabriel) | pratos conforme a escolha |
| Garage | 7: kick, snare, tom, floor, crash, ride, hihat(2) | kick 18, snare 14×5, tom 12, floor 14 |
| Frankensnare | 17 peças de caixa/efeito (incl. tom/bumbo preparados e sympathy — não são 17 caixas convencionais) | 10×6 a 22×5, conforme inventário §12.1 |
| Hat With The Phat | 1 peça, 2 sprites (topo/baixo) | **20"** — entra maior que chimbal comum, é o esperado |
| Percussão | ~50 (36 + bobobo×5 + cajón + 8 Sommerhack) | maioria visual proposta, não medida |

Total bateria+bibliotecas: **~142 peças** (≈154 sprites contando topo/baixo de
cada chimbal) + ~50 de percussão + 8 fundos + 8 foregrounds. Troca de peça no
browser só oferece peça da mesma família do slot (validação do motor); o sprite
trocado escala por `Øpeça/Øcanônico` em torno do pivô do slot quando o tamanho
real difere — ex.: Frankensnare 10" no slot da caixa aparece menor, Hat 20"
maior. Profundidade (depth) muda o casco, não a pele: sprite próprio já traz a
profundidade certa; escala só corrige diâmetro.

## 6. Estados e animação (sem filmstrip por peça)
Renderizar filmstrip de batida para ~190 peças é custo sem retorno; a animação é
**transform em código** sobre o sprite base, com pivô no manifesto:
- **Pratos (crash/ride/splash/china/tambourine)**: balanço = rotação oscilante
  em torno do pivô da cúpula/montagem, amplitude ∝ velocity (teto ~2,5° crash,
  ~1° ride), decaimento ~1,2 s. **Choke**: balanço congela e amortece em ~80 ms
  com leve inclinação residual — sem sprite de mão (mão renderizada por prato
  viraria boneco; se Gabriel quiser mão, é decisão estética dele com mockup).
- **Tambores**: pulso de escala 1,000→1,015→1,000 em ~90 ms + brilho breve na
  pele (overlay radial em código). Rimshot/sidestick: pulso menor + flash no aro.
- **Chimbal**: topo e baixo são sprites separados; abertura do CC4 = translação
  vertical do topo (contínua, 0 = fechado encostando, máx. = aberto) + pedal no
  foreground acompanha. Fechado/aberto/meio-aberto saem do mesmo par de sprites.
- **Bumbo**: batedor é sprite próprio girando até a pele; pedal no foreground.
- **Stir/flutter de vassourinha** (Rusty/Unruly/Brushes): sem animação dedicada
  na v1 — pulso sustentado de baixa amplitude enquanto a articulação soa.
  Nomeado como limitação, não escondido.
Ressalva: rotação 2D de prato é aproximação; se no screenshot real parecer falso,
o upgrade é filmstrip de 5 frames só dos pratos (~60 peças × 5 = 300 renders
extras) — decidir vendo, não antes.

## 7. Hit-testing
- **Máscara = alfa do sprite**, limiar 0,35, reduzida a 1/4 do canvas (320×180)
  em runtime a partir do PNG — nenhum arquivo de máscara no pacote final (a
  máscara da prova é só auditoria visual).
- **Prioridade por sobreposição**: maior `z` ganha (peça da frente recebe o
  clique). Ordem em `slots.json`; ex.: caixa (60) > chimbal (55) > floor (50) >
  tons (40–45) > ride (35) > bumbo (30) > crashes (20) > china (15). Hardware do
  foreground **não** é clicável (clique atravessa estante/mic até a peça atrás).
- **Zonas de articulação** dentro da peça, por raio normalizado a partir do
  centro/pivô do manifesto: caixa centro <0,62 / borda 0,62–0,88 / aro >0,88;
  prato cúpula <0,28 / corpo 0,28–0,85 / borda >0,85; chimbal idem. Clique
  audiciona a articulação da zona (centro/rimshot/sidestick; bow/bell/edge) pelo
  mesmo caminho de disparo do MIDI (motor §8) — choke e humanização valem igual.
- **Hover**: contorno da máscara + leve brilho; cursor indica peça. Clique em
  área sem peça não faz nada (não audiciona fundo). Teclado: Tab percorre slots
  na ordem das strips, Enter audiciona (acessibilidade mínima, padrão Mixer).
- Ambiguidade residual conhecida: prato grande trocado (Hat 20") cobre parte da
  caixa — o `z` resolve deterministicamente (caixa na frente), mas a área
  clicável do chimbal encolhe; registrar no teste com o Hat montado.

## 8. Orçamento de tamanho e de render (estimativa com base medida)
Base medida na prova (§9): caixa cromada @1× recortada = 47 KB PNG (142×110,
32 samples, ruído infla o PNG; com 96 samples tende a comprimir melhor). A 2×,
~120–180 KB por peça média; prato é diagonal fina com muito alfa vazio
(comprime melhor por área); bumbo/floor são os maiores.
- Peças bateria+bibliotecas: ~154 sprites × ~140 KB ≈ **22 MB**
- Percussão: ~50 × ~80 KB ≈ **4 MB**
- Fundos: 8 × JPG 2560×1440 (~0,8–1,5 MB) ≈ **8–12 MB**; foregrounds 8 × PNG
  majoritariamente transparente ≈ **2–4 MB**
- **Total visual estimado: ~36–42 MB** (referência: assets do Mr. M = 35 MB).
  Teto proposto: **45 MB**; acima disso, WebP ou fundo 1,5× entram na conversa.
  Plano B de 3 famílias de luz (§1): peças ×3 → total ~80 MB, estoura o teto —
  outro motivo para decidir só com a grade vista na tela.
- Render (medido, §9): peça em holdout+região a 1280×720/32 samples = 69 s
  nesta VM. Lote final a 2×/96 samples ≈ 12× os pixel-samples → ordem de
  **10–15 min por peça reflexiva, dezenas de horas de VM** para ~210 renders,
  em lote sem julgamento no meio. Alavancas: samples adaptativos, `--raio 4`
  (preview, 24 s) para peças não-reflexivas, processos em paralelo. Decidir
  samples/qualidade com Gabriel antes do lote; não é bloqueio de preparação.

## 9. Prova do pipeline (feita, cena v1, sem tocar em aprovado)
Blender 4.0.2 presente. Trabalhado sobre **cópia** do `.blend` em `/tmp`;
`export_sprites.py` nunca salva o `.blend` e recusa escrever em `aprovado/` ou
`blender/`. Hashes de `blender/sala-grande.blend` e da cena aprovada idênticos
antes/depois.
- `--dry-run` no slot snare: casou raiz `Caixa` + 25 descendentes, 0 faltantes.
  Slot splash: recusado com motivo (sem posição na v1) — furo vira erro, não
  sprite vazio silencioso.
- Render da caixa isolada (Cycles, 1280×720, 32 samples, filme transparente):
  sprite recortado 143×111, offset (0,316; 0,694) do canvas, máscara de hit-test
  alinhada pixel a pixel sobre a cena aprovada (ver `prova/hitmask-sobre-v1.png`).
- **Achado importante**: sprite renderizado isolado difere da peça na cena —
  diferença média de RGB 48/255 nos pixels opacos (sem bounce/oclusão dos
  vizinhos, sem névoa, 32 vs 96 samples). Ou seja: **isolar e renderizar muda a
  luz da peça**.

## 10. Resultado do teste de holdout (ciclo de correção, medido)
Renderizar a peça com o resto da cena em **holdout** (transparente no alfa,
presente na luz/oclusão) resolve a maior parte:
| Método (caixa, 1280×720, 32 samples) | Dif. média RGB vs v1 | Tempo nesta VM |
|---|---|---|
| Isolado (só a peça) | 48,1 | ~55 s |
| Holdout cena inteira, full-frame | 13,9 | 12m51 |
| Holdout só objetos ≤4 m + região da peça | 23,6 | 24 s |
| **Holdout cena inteira + região da peça** | **14,0** | **69 s** |
Adotado: **holdout total + render só na região** (border projetada da peça) —
mesma fidelidade do full-frame, 11× mais rápido. O resíduo de ~14 é compatível
com ruído de 32 vs 96 samples numa peça cromada sem denoiser (build local sem
OpenImageDenoiser — registrado no script); conferir no lote com samples finais.
Detalhe de pipeline: holdout deixa ruído de alfa baixo na região inteira; o
`postprocess.py` subtrai piso de ruído e recorta com limiar 90 (sem isso o
"recorte" era a região toda). Área ocluida da peça (atrás de estante/peça)
continua fora do sprite: foreground cobre estante/mic; troca que revele área
ocluida por outra peça é o resíduo conhecido (§12).

## 11. Fila de julgamento de Gabriel
1. Grade de cor por sala (§1) basta, ou 3 famílias de luz? — decidir vendo a
   primeira troca de sala com peça trocada, não agora.
2. Posições canônicas de splash/china/cowbell/tambourine na v2 (§4) e tom3
   suspenso × chão.
3. Posições extra para peças além dos 14 slots (§4) × só troca no slot.
4. Choke sem mão (§6) e balanço 2D de prato — julgar no screenshot real.
5. Teto de 45 MB de assets visuais (§8).
6. Crash/ride emprestados do Vintage (já na fila do inventário) — o sprite segue
   a escolha de ouvido.

## 12. Ressalvas (Severa) e cobertura (Tito)
- Cobertura: toda peça sampleada dos 11 kits + 2 bibliotecas + percussão tem
  linha na §5; peça sem sprite só se a posição não existir na cena (4 slots +
  extras, nomeados). Kit sem a peça → slot vazio + strip apagada, nunca sprite
  de outra peça disfarçado.
- Tamanhos "não informado na fonte" viram Ø canônico **assumido e marcado** no
  manifesto (`diametroAssumido: true`); quando a conversão medir o tamanho real,
  o sprite re-escala sem re-render.
- Luz da peça trocada entre salas é o risco visual nº 1 (§1/§9); o nº 2 é
  oclusão (foreground resolve estante/mic; peça atrás de peça resolve por `z`,
  mas área ocluida revelada numa troca precisa do preenchimento da §9).
- Nada aqui aprova estética: posições, grade e animação são proposta técnica
  para Gabriel julgar com screenshot real da v2.

## 13. Estado 28/12/2026 23:07 — pipeline pronto p/ o padrão visual novo (Otto)
Gabriel aprovou as melhorias; outra frente roda em paralelo em
iluminação/pratos/cenários (`blender/`, renders de cena — **não tocados aqui**).
Esta frente só preparou o consumo: quando a frente visual aprovar, o lote é
export → postprocess → validate, sem redesenhar nada. Inventário medido dos
`packs/*/kit.json` + interface (`validate.py --inventario` →
`sprites-pipeline/inventario.json` + `placeholders.json`); substitui as
estimativas da §5 onde divergirem.

### Inventário existe × falta (medido)
- **Peças**: 193 = 149 bateria/bibliotecas + 44 percussão. Por kit: Studio 9,
  Arena 13, Rusty 13, Unruly 9, Jazz 8, Brushes 15, Metal 15, Extreme 15,
  Naked 16, Vintage 6, Garage 8; Frankensnare 20 (17 trocáveis + claps/
  guitar-chiks/tambourine p/ percussão), Hat 2 (hihat-20 + variação down,
  que **reusa** o sprite), percussão 44. `noises` (Unruly) é efeito sem
  sprite próprio. **Sprites esperados: 203** (chimbal = topo+baixo separados);
  **finais no padrão novo: 0**.
- **O que existe hoje é placeholder**: interface com 16 sprites 1× de recorte
  geométrico (10 slots do Studio + 6 variantes de caixa arena/vintage/garage/
  naked/metal/jazz; a caixa base é o holdout v1 da prova) — sem splash/china/
  cowbell/tambourine, chimbal único (sem topo/baixo), Frankensnare 0/17,
  Hat 0/2 (interface só escala o retângulo 20/14). Previews de kit (10 +
  Studio na Sala Grande) e de sala (7 + Sala Grande) existem em `blender/`,
  mas são cena assada, não sprite/bg/fg.
- **Kit × sala 11×8 = 88**: 18 com cena 1× na interface (11 kits na Sala
  Grande + Studio nas outras 7 salas), **70 cruzamentos placeholder
  nomeado**. O modelo em camadas resolve sem 70 renders: **8 fundos + 8
  foregrounds (0/16 finais)** + sprites + grade por sala compõem as 88.
- **Tamanho real**: Ø conhecido em 56/193 peças; 137 usam Ø canônico
  **assumido e marcado**. Escalas extremas já calculadas: Hat 20/14 = 1,43;
  Frankensnare ash 10" = 0,71 até mahogany/birch-prep 22" = 1,57 no slot da
  caixa; Rusty tom22 no floor (16") = 1,38. Validação avisa fora de
  [0,5; 1,6] e confere a escala gravada no manifesto.
- **Peças doadoras** (pool de troca por slot, kits + bibliotecas): snare 29
  (11 kits + 17 Frankensnare + snare2 do Naked), hihat 12 (11 + Hat),
  kick 11, tom1 11, floor 11, crash1 10, ride 10, crash2 8, tom2/tom3 7,
  china 6, china2/splash/splash2/kick2/ride2/tom4/crash3/cowbell menores.
  Vintage crash/ride seguem **proposta não embutida** (principal: Unruly
  16"/20"; sprite reusa o da doadora com grade, sem render cópia antes da
  decisão de Gabriel).
- **Placeholders nomeados: 277** em `placeholders.json` (191 peças sem
  render final + 16 bg/fg + 70 cruzamentos kit×sala), cada um com arquivo
  esperado, motivo e dependência. Nenhum PNG placeholder materializado de
  propósito: placeholder é nome/estado, nunca imagem que possa ser
  confundida com asset final.

### O que o pipeline já valida (testado leve, sem render)
- `slots.json` schema 2: slots/posições extra com z, strip, Ø canônico,
  zonas por raio, `objetosV1` + `objetosV2` (vazio até a cena nova nomear),
  kits/bibliotecas/salas, limiares, convenção de nomes, doadoras.
- `export_sprites.py`: peça em holdout+região, `--camada bg|fg`,
  `--objects` p/ nomes da cena nova, `--queue`, `--skip-existing`, sidecar
  com kit/peça/sala/Ø; **lock de fila única** (recusa render se a frente
  visual estiver renderizando — RAM ~7,8 GiB) e recusa de escrita em
  `aprovado/`, `blender/`, `interface/assets/`. Sem Blender, sai com uso.
- `postprocess.py`: recorte, hitmask 1/4 no limiar 0,35, sombra proporcional,
  manifesto chaveado `kit/peça`/`bg/sala`/`fg/sala` com centro/raio/pivô,
  escala de tamanho real e estatísticas de alfa (histograma, leve).
- `validate.py`: manifesto×arquivos, alfa (máximo/cobertura/semi-transparente/
  borda do recorte), tamanho real, **hit-test simulado** a 1/4 do canvas
  (centro acerta, maior z ganha, zonas por raio alcançáveis), orçamento
  45 MB; `--inventario` regenera inventário/placeholders, `--strict` é o
  gate do lote. Testes: prova v1 verde, inventário gerado, sprite sintético
  2× (Hat 20", escala 1,4286) + fundo de sala em `/tmp` verdes.

### O que depende da frente visual (nada disso é desta frente)
1. Aprovação de iluminação/pratos/cenários e os **nomes de objetos da cena
   nova** (preencher `objetosV2` ou passar `--objects`), incluindo posições
   canônicas de splash/china/cowbell/tambourine e das posições extra.
2. Liberar a **fila única de render** p/ o lote (203 sprites + 16 bg/fg a
   2×; ordem de dezenas de horas de VM pela §8 — decidir samples com Gabriel).
3. Julgamento de Gabriel: grade por sala × 3 famílias de luz, posições
   extra, crash/ride do Vintage, choke/balanço (§11, inalterada).
