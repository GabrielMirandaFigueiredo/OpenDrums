# OpenDrums — importar SFZ de outros kits (proposta + protótipo)

28/12/2026 · Pergunta de Gabriel (17:15 -03): "pode haver a opção do
usuário importar os SFZ de outros drum kits que quiser?"
**Resposta curta: sim, é viável e o motor já está pronto para isso** —
o pack interno (`kit.json` + FLAC por stem) é exatamente o formato de
destino, e o protótipo abaixo já converte um SFZ de exemplo para um
pack que o validador e o motor C++ aceitam. Nada publicado/push; a
conversão dos 10 kits de fábrica não foi tocada.

## Protótipo entregue e testado

- `conversao/importar_sfz.py` — `inspect` (analisa sem converter) e
  `import` (gera pack completo: `kit.json`, `audio/*.flac`,
  `LICENSE.txt`, `NOTICE.txt`, `manifest.sha256`, relatório de
  importação dentro do manifesto).
- `conversao/test_importar_sfz.py` — kit SFZ **sintético gerado no
  próprio teste** (nenhum sample de terceiros): include/define,
  multi-mic close+overhead+room, 2 round-robins, camada com buraco de
  velocity, articulação rimshot, hi-hat fechado/aberto, crash estéreo,
  região fora do mapa GM e opcode de envelope.
- Resultado: **4 peças, 6 articulações, 7 camadas, 8 takes, 10 stems**;
  `validar_pack.py` OK; motor C++ (`loadPack` + `validateKit`,
  `-Wall -Wextra -Werror`) carrega o pack: `ok=1 pieces=4 takes=8
  stems=10`. Único toque fora do protótipo: o validador passou a aceitar
  `mic_layout: "imported"` (mics parciais são legítimos num kit do
  usuário; o motor não inventa mic que a fonte não tem).

## Importador C++ no plugin (implementado, 28/12/2026)

Gabriel decidiu: **importar SFZ entra na v1**. O importador de produção
está em `processor/Source/SfzImporter.{h,cpp}` (namespace `odsfz`), sem
ffmpeg: lê WAV/AIFF/FLAC/OGG e escreve FLAC 24-bit pelos formatos do
JUCE 8.0.9. Porte fiel do protótipo (mapeamento GM, camadas com buraco
fechado e reportado, `seq_*` e `lorand/hirand`→round-robin, multi-mic
por nome, `volume`→`gain_db`, `pan`/`tune`/`transpose`/`offset`/`end`
na conversão, relatório de não mapeadas/bloqueadas/opcodes ignorados),
mais o que a produção exige:

- **Sandbox**: sample ou `#include` fora da pasta do `.sfz` escolhido é
  bloqueado e reportado (resolvendo `..` e symlinks); nada é executado.
- **Licença/atribuição** declaradas pelo usuário são obrigatórias e vão
  gravadas no pack (`LICENSE.txt` + `source.license_verified: false`).
- **Job assíncrono** com progresso/cancelamento; conversão em pasta
  temporária + rename atômico (cancelar não deixa pack pela metade).
- **SR misto** entre stems é reamostrado p/ um SR único (o mais comum;
  uniforme é preservado) — o validador exige SR único no pack.
- Integração (fechada em 28/12/2026): API no processor
  (`inspectSfzAsync`/`importSfzAsync`/`cancelSfzImport`, kit importado
  carrega ao terminar) + botão no editor placeholder; o editor da
  interface usa o serviço real
  `interface/Source/RealSfzImportService.{h,cpp}` (analyse/convert/
  list/remove na biblioteca `OpenDrums/MeusKits`, env
  `OPENDRUMS_IMPORTED_KITS_DIR`) — o esqueleto/plano de exemplo foi
  removido; selftest e screenshots rodam análise/conversão reais sobre
  kit SFZ sintético gerado em `/tmp` (fixture nomeado em
  `interface/Source/Main.cpp`, nenhum sample de terceiros).
- Preset/estado com kit importado ausente/divergente: o construtor do
  processor já liga `setImportedLibraryDirs({biblioteca})` e
  `setFallbackKit(Studio)` (descoberto nos caminhos do instalador, env
  `OPENDRUMS_STUDIO_KIT_DIR` com prioridade, só com `kit.json`) antes de
  qualquer `setStateInformation`; banner a partir de `lastKitWarning()`
  no editor placeholder e via `OpenDrumsEditor::setKitWarning()` na
  interface. Slots do passo 2 = strips do motor (splash 10, china 11,
  cowbell 12, tambourine 13).
- Teste: `processor/tests/test_sfz_importer.cpp` (kit sintético gerado
  no teste, 57 checagens: inspect, import dos 4 formatos, validação,
  `loadPack`, sandbox, cancelamento, SR misto, mapeamento manual por
  tecla e por faixa, job). `validar_pack.py` aprova o pack gerado.

## Como funciona (desenho)

1. **Importar = converter uma vez**, não tocar SFZ ao vivo. O usuário
   escolhe o `.sfz`; o plugin analisa, mostra o plano (peças detectadas,
   regiões não mapeadas, opcodes ignorados) e, com o OK dele, converte
   para um pack na pasta de kits do usuário. Daí em diante o kit
   importado é um kit como os outros: mixer, presets, grooves,
   multi-out, troca de peça.
2. **Mapeamento de peças**: tecla GM → slot/strip/choke (mesma tabela do
   mapa MIDI do motor: 36 bumbo, 38 caixa, 40 rimshot, 42/46 chimbal,
   49/57 crashes, 51/53 ride, 50/48/45/43 tons/surdo, 55 splash,
   52 china, 56 cowbell, 54 tambourine). Nome do sample refina a
   articulação dentro da peça (rimshot, sidestick, bell, edge, choke,
   pedal/semi-open/open no chimbal → `openness` p/ CC4). Região fora do
   GM ou faixa larga sem `pitch_keycenter` **não é chutada**: entra na
   lista "não mapeadas" e o assistente de importação deixa o usuário
   apontar slot/articulação (o protótipo já aceita `--mapeamento` JSON
   por tecla; na UI isso vira uma tabelinha editável).
3. **Camadas e round-robin**: `lovel/hivel` → camada de velocity;
   `seq_length/seq_position` → takes de round-robin (take inteiro, como
   nos kits de fábrica). Buraco de velocity é fechado estendendo a
   camada vizinha **e reportado** (o validador exige cobertura 1–127).
   `lorand/hirand` (aleatório) vira round-robin aproximado, com aviso.
4. **Multi-mic**: regiões da mesma tecla/camada/take com nomes de mic
   reconhecíveis (`overhead/oh`, `room/amb`, `bleed`, resto = close)
   viram stems do mesmo take, alinhados por pad de silêncio até o maior
   frame. Kit SFZ comum (um sample estéreo já mixado por golpe) entra
   como um stem close estéreo — overhead/room do mixer ficam mudos e a
   sala vem do reverb, igual ao kit de percussão. **Não se inventa mic.**
5. **Opcodes suportados no protótipo**: `sample`, `default_path`,
   `#include`, `#define`, herança control/global/master/group/region,
   `key/lokey/hikey/pitch_keycenter`, `lovel/hivel`,
   `seq_length/seq_position`, `group/off_by/off_mode` (lidos; choke vem
   do slot), `volume` (vira `gain_db` do stem, reversível), `pan` e
   `tune/transpose` e `offset/end` (aplicados na conversão),
   `trigger` (só attack/first/legato), `amp_veltrack`/`output` (lidos).
6. **Limites honestos** (reportados no plano, nunca fingidos):
   envelopes (`ampeg_*`), filtro, LFO, loop, keyswitch (`sw_*`),
   condições de CC (`on_locc`), `delay`, release triggers e curvas
   `<curve>` **não** são representáveis no pack de one-shot de bateria.
   Kit SFZ melódico/multisample de teclado importaria mal — o recurso é
   para **drum kits**, e a tela de importação diz isso. Formatos
   vizinhos fora do escopo inicial: `.ariax`/ARIA (alguns kits
   sfzinstruments), DrumGizmo XML, Kontakt/DecentSampler.
7. **Áudio**: protótipo usa ffmpeg (WAV/FLAC/AIFF/OGG → FLAC). **No
   plugin não pode depender de ffmpeg**: a versão de produção usa os
   formatos do JUCE (WAV/AIFF/FLAC/OGG) para ler e escrever FLAC, na
   thread de carga, com barra de progresso e cancelamento. Sample rate
   nativo preservado; SR misto entre stems é reportado (o motor lê SR
   por take; o validador atual pede SR único — relaxar na produção).

## Licenças do usuário

- Importar é **uso local**: o OpenDrums não redistribui, não sobe e não
  embute o kit de ninguém. A tela pede a declaração do usuário
  (licença + atribuição, campos obrigatórios no protótipo) e grava isso
  no pack (`LICENSE.txt` diz "declarada pelo usuário, não verificada").
- Preset que usa kit importado guarda o **id + hash do pack**; em outra
  máquina sem o kit, o preset abre com aviso "kit importado ausente" e
  cai para o Studio Kit — nunca quebra o projeto da DAW.
- Segurança: importador só lê texto SFZ e áudio; caminho de sample fora
  da pasta escolhida é bloqueado na produção (o protótipo resolve
  relativo ao SFZ); nada do kit importado é executado.

## UX proposta (Kit/Settings)

- **Settings → Biblioteca**: botão "Importar kit SFZ…", lista de kits
  importados (nome, tamanho em disco/RAM, remover), pasta da biblioteca.
- **Assistente em 3 passos** (glass âmbar, como o resto): 1) análise —
  peças/articulações/camadas detectadas, não mapeadas, opcodes
  ignorados, tamanho estimado; 2) mapeamento — tabela tecla → slot
  editável só onde o GM não resolveu, nome do kit, licença/atribuição;
  3) conversão com progresso → kit aparece no browser lateral da tela
  Kit, na seção "Meus kits", com acabamento genérico (sprite neutro;
  tamanho real desconhecido = tamanho padrão do slot, sem inventar
  medida). Troca de peça: peça importada entra no slot da família,
  igual às bibliotecas.

## Esforço e riscos

| Etapa | Esforço estimado | Risco |
|---|---|---|
| Protótipo Python (este) | feito e testado | — |
| Importador C++ no plugin (parser + conversão JUCE, thread de carga) | **feito e testado** (28/12) | formatos de áudio exóticos; SFZ malformado |
| Assistente de importação na UI + biblioteca em Settings | **feito e ligado ao importador real** (28/12) | tela p/ Gabriel julgar (screenshots sfz-1..6) |
| Robustez: SFZ multi-arquivo por mic (merge de vários .sfz), keyswitch básico, testes com kits reais variados | 1 ciclo | heterogeneidade infinita do SFZ "selvagem" |

Risco principal não é técnico, é de expectativa: SFZ de bateria bem
comportado (Karoryfer, sfzinstruments padrão, kits GM) importa quase
perfeito; SFZ com envelope/filtro/keyswitch perde essas camadas — por
isso o plano de importação mostra o que será ignorado **antes** de
converter. Não trava a conversão dos kits de fábrica: arquivos
separados, único toque compartilhado foi o `mic_layout: "imported"` no
validador.

## Decisões para Gabriel

1. ~~Recurso entra na v1?~~ **Decidido por Gabriel em 28/12/2026
   (17:18): entra na v1** — importador C++ implementado (acima).
2. Assistente com mapeamento editável já na v1, ou v1 só GM automático
   + relatório do que ficou fora?
3. Kit importado pode ser usado como **peça avulsa** nos outros kits
   (troca de peça) já na v1, ou só como kit inteiro?
