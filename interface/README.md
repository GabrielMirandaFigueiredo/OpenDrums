# OpenDrums — interface (Kit / Grooves / Mixer / Settings)

Vera (controles/interface) + Luzia (materiais/luz), 28/12/2026.
**Hospedada no processor** (`RELATORIO-HOSPEDAGEM.md`): no plugin, as
quatro telas ligam no motor via `HostCallbacks` (Bleed C + streaming).
O standalone desta pasta segue esqueleto sem áudio p/ julgamento, com
a aba Mixer desabilitada (a página do Mixer v5 vive no processor e é
injetada ao hospedar). Nenhuma decisão estética final, nada publicado.

## O que tem

- **Barra superior glass**: marca Yaguareté Audio, seletor de preset, abas
  Kit/Grooves/Mixer/Settings (Mixer só hospedada), seletor de sala (8 salas, padrão
  Sala Grande, **sem mola**) e **knob de mix de reverb ao lado do seletor**,
  visível na tela Kit (pedido de Gabriel).
- **Kit**: browser lateral esquerdo (~1/5) com os 11 kits + Percussão
  (rolável), grade de miniaturas das 9 peças na cor do casco do kit,
  card da peça selecionada com **Volume** e **Tuning** (−12…+12 st) e dica
  de troca (Frankensnare na caixa, Hat With The Phat 20" no chimbal).
  Cena Sala Grande **v1 aprovada como fundo placeholder rotulado** nos 4/5
  direitos; chip com kit + sala sobre a cena.
- **Grooves v2 (browser de biblioteca)**: ligado ao index real
  `../grooves/biblioteca/index.json` — **864 variantes · 36 famílias ·
  9 gêneros · 8 seções**. Filtros no topo (gênero, variante 01/02/03,
  tipo/seção, compasso, peça líder — contagens facetadas do index,
  clique de novo limpa; `playing_style` é descrição da variação e vai
  no tooltip da linha), busca + **Limpar tudo** + só favoritos, árvore
  gênero › família/BPM › seção (Intro/Verse/Pre Chorus/Chorus/Bridge/
  Fills/Pickups/Endings, expansível, com contagens), lista
  **virtualizada** (ListBox: só as linhas visíveis existem) com desenho
  rítmico do campo `pattern` do index (grades líder/grave/backbeat
  resumidas), nome, família, estrela e play; transporte embaixo
  (tocar/parar + régua com playhead, **Tempo/BPM, Velocity, Humanize,
  Swing**) e **Arrastar MIDI p/ DAW** (botão ou arrastar a linha; `.mid`
  da própria variante/seção). Caminho da biblioteca: env
  `OPENDRUMS_BIBLIOTECA` > cache CMake `OPENDRUMS_BIBLIOTECA_DIR`
  (padrão `../grooves/biblioteca`) > relativo ao executável/CWD.
  **Fallback nomeado**: sem index legível, volta o modelo placeholder
  de 90 variantes (18 grooves × 5 seções) rotulado na tela.
  Screenshot: `screenshots/grooves-v2-browser.png`.
- **Settings**: **MIDI Learn** (9 alvos, estado "aguardando CC", limpar
  todos), tamanho da interface 65–160%, **Check for Updates** e
  **Donate Pix/Revolut** (padrão Mr. M; updater consulta a release mais recente e só baixa após confirmação).
- **Importação SFZ (v1, decisão de Gabriel 28/12/2026)**: Settings ›
  **Biblioteca — Meus kits** com botão **"Importar kit SFZ…"**, lista de
  kits importados (nome, tamanho em disco/RAM, licença, Usar/Remover com
  confirmação) e pasta da biblioteca; **assistente em 3 passos** (overlay
  glass): 1 análise (peças/articulações/camadas/takes/stems detectados,
  não mapeadas, opcodes ignorados — os que mudam o som em destaque —,
  avisos, tamanho estimado disco/RAM), 2 mapeamento editável tecla→slot/
  articulação só onde o GM não resolveu + nome/licença/atribuição
  **obrigatórias** (Continuar bloqueado sem elas), 3 conversão com
  progresso/etapa/cancelar → "Usar kit agora". Kit importado entra no
  browser da tela Kit na seção **"Meus kits"** (no topo, com atalho de
  importação) com **acabamento genérico** (miniaturas neutras sem sprite
  de fábrica, tamanho padrão do slot nomeado, cena da sala, chip/tag
  nomeando o kit importado; audição não finge som de fábrica).
  Contrato com o importador C++ em `Source/SfzImport.h`
  (`ImportPlan`/`ImportRequest`/`SfzImportService`); o editor usa o
  **serviço real** `Source/RealSfzImportService.*` sobre
  `../processor/Source/SfzImporter.*` (integração final 28/12/2026, sem
  plano de exemplo): análise parseia o SFZ escolhido, conversão grava o
  pack FLAC na biblioteca (`OPENDRUMS_IMPORTED_KITS_DIR` ou
  `<dados do usuário>/OpenDrums/MeusKits`) com progresso/cancelamento, e
  a lista lê packs reais com `kit.json` (tamanho real, remover só dentro
  da pasta). Slots do passo 2 seguem as strips do motor (splash/china/
  cowbell/tambourine = 10–13). Banner de kit importado ausente/
  divergente: `OpenDrumsEditor::setKitWarning(lastKitWarning())`.
  Screenshots `screenshots/sfz-1..6-*.png`: análise/conversão **reais**
  sobre kit SFZ sintético gerado em `/tmp` pelo próprio `--screenshot`
  (nenhum sample de terceiros; sfz-6 é demonstração rotulada do banner).
- Janela **redimensionável 0,65×–1,6×** sobre 1280×720, proporção fixa.
- Faixa inferior em todas as telas: "ESQUELETO DE INTERFACE — não é o
  plugin final", para nenhuma screenshot circular sem rótulo.

## Arquivos

- `Source/Model.h` — dados congelados (kits/peças/salas/grooves) + IDs de
  parâmetro prontos para o APVTS (`room`, `reverbMix`, `pieceVolume<i>`…).
- `Source/Glass.h` — LookAndFeel glass âmbar, linhas de lista, miniaturas.
- `Source/OpenDrumsEditor.h/.cpp` — as 3 telas + barra superior.
- `Source/SfzImport.h/.cpp` — contrato de dados/serviço da importação SFZ
  (plano, pedido, biblioteca, slots/strips do motor).
- `Source/RealSfzImportService.h/.cpp` — serviço de produção sobre o
  importador C++ do processor (analyse/convert/list/remove reais).
- `Source/ImportWizard.h/.cpp` — assistente de importação em 3 passos.
- `Source/Main.cpp` — hospedeiro standalone + `--screenshot <dir>` +
  `--selftest` (Kit/Grooves/SFZ real sobre fixture sintético em `/tmp`).
- `assets/cena-sala-grande-v1-placeholder.jpg` — cópia reduzida da cena v1
  aprovada (original intacto em `../aprovado/`), só fundo placeholder.
- `screenshots/` — PNGs rotulados das 3 telas, gerados pelo próprio código.

## Compilar / rodar

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2   # RAM apertada: -j4 briga com swap (ver ../integracao/CAMINHO-CRITICO.md)
./build/OpenDrumsInterface_artefacts/Release/"OpenDrums Interface (esqueleto)"
./build/OpenDrumsInterface_artefacts/Release/"OpenDrums Interface (esqueleto)" --screenshot screenshots
xvfb-run -a ./build/OpenDrumsInterface_artefacts/Release/"OpenDrums Interface (esqueleto)" --selftest
```

JUCE 8.0.9 (mesma versão do Mr. M): reaproveita a cópia local em
`../../minimoog-vst3/build/_deps/juce-src` se existir; senão baixa a tag
oficial. Na integração, `juce_add_gui_app` vira `juce_add_plugin` (VST3) e o
mesmo `OpenDrumsEditor` é hospedado pelo processador do motor do Ciro.

## Ressalvas nomeadas

1. Miniaturas de peças são vetoriais placeholder — sprites 3D por peça só
   depois da cena v2 aprovada (troca visível/hit-test dependem disso).
2. Trocar de sala ainda não troca o cenário (só a Sala Grande v1 existe
   aprovada); o seletor já guarda o estado e o chip sobre a cena atualiza.
3. Presets: nomes provisórios do esquema proposto 6/kit, ainda sem
   aprovação explícita do esquema.
4. MIDI Learn ligado ao motor; Check for Updates e Donate funcionais
   (release/Pages entram no ar na publicação).
5. Groove "tocar" anima o playhead; áudio entra com o motor. Arrastar MIDI
   usa o caminho da biblioteca no repositório (no plugin, biblioteca
   embutida como BinaryData). Desenho da linha é o `pattern` resumido do
   index, não a grade completa do JSON da variante.
6. Fontes do sistema; fonte manuscrita da fita crepe é do Mixer.
7. Importação SFZ: análise/conversão reais ligadas no editor
   (`RealSfzImportService`). Ainda falta a interface final ser hospedada
   pelo processor (hoje standalone + editor placeholder do processor):
   selecionar kit importado aqui não carrega o pack no motor, e audição/
   troca de peça avulsa com peça importada entram nessa hospedagem.

## Fila de julgamento (Gabriel)

- Densidade do browser: lista de kits com subtítulo ou só nomes (mockup)?
- Card da peça embaixo (como aqui) ou flutuando sobre a cena?
- Knob de reverb só na tela Kit (atual) ou sempre visível?
- Grooves: transporte embaixo (atual) ou faixa superior?
- Settings em dois cards (atual) ou lista única?
- "Meus kits" no topo do browser (atual, visível sem rolar) ou depois
  dos kits de fábrica? Assistente como overlay (atual) ou tela própria?
