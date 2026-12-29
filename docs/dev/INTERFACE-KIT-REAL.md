# OpenDrums — tela Kit real: o que está ligado × placeholder

28/12/2026 · frente Interface Kit real · nada publicado, nenhum push.
Screenshot real do código em `screenshots/kit-real-*.png` (faixa inferior
rotula a tela em todas). Selftest do Tito: `--selftest`
(saída guardada em `selftest-kit.txt`).

## Ligado de verdade

- **Cena como fundo, troca de kit e de sala visíveis.** Browser lateral
  glass (12 kits + percussão, rolável) troca a cena completa do kit na
  Sala Grande (renders `blender/kits/preview-kit-*.png`; Studio = cena
  Sala Grande **v2**). Seletor de sala (8, sem mola) + knob de mix de
  reverb ao lado trocam o cenário com o kit Studio (renders
  `blender/salas/preview-sala-*.png`). Assets embutidos (2,9 MB) gerados
  por `tools/gerar-assets-kit.py` a partir dos renders existentes.
- **Browser de peças**: 10 slots com posição na cena (bumbo, caixa,
  tom1, tom2, surdo1/tom3, surdo2/floor, chimbal, crash1, crash2, ride),
  miniatura = sprite da peça, card com Volume/Tuning, strip e troca.
- **Troca visível de peça por sprite**: caixa com 6 variantes reais
  (Arena/Vintage/Garage/Naked/Metal/Jazz) recortadas das cenas dos kits
  com a máscara alfa do sprite da prova do pipeline (mesma câmera/posição,
  conferido por overlay) e desenhadas sobre a cena no offset do manifesto;
  chimbal 20" (Hat With The Phat) por escala 20/14 do sprite em torno do
  centro (SPRITES-HITTEST.md §5), com hit-test expandido junto.
- **Hit-testing por máscara de alfa** (`Source/KitScene.cpp`): alfa do
  sprite com limiar 0,35, maior `z` do manifesto ganha (caixa 60 >
  chimbal 55 > surdo2 50 > … > crashes 20), fundo não audiciona, hover
  com silhueta tingida + contorno e cursor de mão. Geometria em frações
  do canvas 1280×720 (`assets/kit-real/manifesto.json`), cover-fit sem
  distorção em qualquer tamanho de janela.
- **Zonas de articulação** por raio normalizado (spec §7): caixa
  centro/borda/aro → hit/rimshot/sidestick; pratos cúpula/corpo/borda →
  tip/hit, ride bell/hit/shank; chimbal cúpula/corpo/borda →
  closed-tip/closed/open; tons centro/aro → hit/whisker.
- **Audição audível no standalone**: clique toca o stem overhead estéreo
  do pack Studio convertido (`packs/studio-kit/audio/*-overhead.flac`,
  camada ~vel 100) via `AuditionPlayer` (JUCE audio devices/formats,
  vozes sobrepostas, ganho = volume da peça × velocity da zona).
  Dispositivo só abre no primeiro clique; sem device, o status nomeia o
  motivo em vez de fingir silêncio. Status na cena mostra
  peça · zona → articulação (vel).
- **Animação de batida por transform** (spec §6, timer 60 Hz): prato
  balança em torno do centro (teto ~2,5°, ride ~1°, decaimento ~1,2 s),
  tambor pulsa 1,5% em ~90 ms + brilho breve, chimbal desce (chick).
  Amplitude proporcional à velocity da zona.
- **Selftest (Tito)**: `--selftest` cobre clique centro/aro da caixa,
  cúpula do ride, borda do crash, bumbo, chimbal, fundo (plateia/palco/
  alfa zero acima da caixa), troca de kit/sala, placeholder cruzado,
  troca de sprite da caixa, expansão do chimbal 20", animação viva e
  encerrada, e existência + decodificação FLAC de cada sample
  slot×zona. Resultado nesta entrega: **SELFTEST KIT: TODOS PASSARAM,
  exit 0** (51 PASS no total incluindo os testes da frente Grooves,
  que dividem o mesmo `--selftest`).

## Placeholder nomeado (não fingido)

1. **Combinação kit × sala sem render** (ex.: Arena no Clube): não há
   fundo sem kit nem foreground ainda, então a cena mostra o Studio
   naquela sala e a faixa sobre a cena diz
   "PLACEHOLDER: Arena Kit ainda não renderizado em Clube". Some quando
   o pipeline entregar `bg/sala-*` + sprites holdout por peça (spec §1).
2. **Sprites dos slots** (exceto a caixa, que usa o sprite holdout real
   da prova `sprites-pipeline/prova/snare.png`): recortes da cena v2 com
   máscara geométrica calibrada — servem para hit-test/animação/troca,
   mas não são o sprite holdout final (luz/oclusão do lote Blender).
   Blender existe nesta VM em `~/workspace/tools-blender/` (outras
   frentes renderizando); o lote holdout é a próxima etapa natural.
3. **Troca de peça** só onde há sprite: caixa (6 variantes de kit) e
   chimbal 20" (escala). Frankensnare (17) e demais peças: card nomeia
   "sem sprite de troca ainda". Áudio da troca também não muda (pack
   único Studio convertido); troca sonora entra com os packs/processor.
4. **Audição**: só overhead do pack Studio, sem close mics/bleed, sem
   reverb da sala (knob guarda estado; convolução é do processor) e sem
   round-robin (take 1 da camada). **Tom2 é slot vazio no pack Studio**:
   audiciona com sample do tom1 e o status nomeia o placeholder.
   No plugin, o clique deve ir ao processor — hoje
   `triggerAudition(strip, velocity)` sempre dispara articulação 0;
   falta estender para articulação da zona (gap nomeado p/ integração).
5. **Chimbal** é um sprite só (topo+baixo): abertura CC contínua e pedal
   do foreground dependem dos sprites separados da spec §6.
   Splash/china/cowbell/tambourine seguem sem posição na cena (fora da
   tela, como na spec §4). Percussão troca a cena, mas sem hit-test
   próprio (layout de percussão é frente separada).
6. Volume/Tuning e mix de reverb guardam estado (IDs prontos p/ APVTS);
   tuning não afina a audição do standalone.

## Julgamento visual (Heitor/Severa) e ciclo de correção

Coerência com a cena aprovada: a cena é o próprio render (v2/kits/salas)
sem recolorir; browser glass e chip seguem a Interface 2 aprovada.
Correções aplicadas após ver os screenshots reais: (1) tinte de
hover+seleção desenhado duas vezes deixava a caixa dourada como se
estivesse trocada — agora uma vez, mais leve; (2) miniaturas de peça
ganharam fundo claro (sprite escuro sumia no vidro); (3) lista de kits
mostra 5 itens inteiros em vez de cortar o Jazz no meio; (4) screenshot
da troca mostra o card da caixa com a variante Vintage selecionada e o
crash em balanço congelado em fase visível. Resíduo conhecido: balanço
2D do prato revela um fio do prato original atrás (sem foreground/bg
limpo ainda) — mitigado com escala 1,02 durante a animação; julgar no
screenshot `kit-real-2`.

## Como rodar

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2        # -j alto estourou memória com frentes paralelas
./build/OpenDrumsInterface_artefacts/Release/"OpenDrums Interface (esqueleto)"
./build/OpenDrumsInterface_artefacts/Release/"OpenDrums Interface (esqueleto)" --selftest
./build/OpenDrumsInterface_artefacts/Release/"OpenDrums Interface (esqueleto)" --screenshot screenshots
python3 tools/gerar-assets-kit.py   # regenera assets/kit-real dos renders
```

Arquivos novos: `Source/KitScene.h/.cpp`, `Source/AuditionPlayer.h/.cpp`,
`tools/gerar-assets-kit.py`, `assets/kit-real/` (cenas, sprites,
manifesto), screenshots `kit-real-1..5`. `Model.h` ganhou IDs de
kit/sala, 10 peças com slot/strip/zonas e estado de troca; Grooves e
Settings seguem como estavam (frente Grooves mexeu em paralelo e foi
preservada).
