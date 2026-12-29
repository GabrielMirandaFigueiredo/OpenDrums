# OpenDrums — testes da importação SFZ (Tito/Severa)

28/12/2026 · Frente: preset com kit importado + plano de testes.
Decisão de Gabriel (17:18 -03): importar SFZ entra na v1.
Nada publicado/push. `conversao/kits/`, `packs/` e `fontes/` não foram tocados.

## 1. Preset/estado com kit importado — implementado e testado

- `processor/Source/ImportedKit.h` (novo, sem JUCE): SHA-256 próprio,
  identidade do pack e resolução por **id+hash**.
  - Hash do pack = SHA-256 do `manifest.sha256` (o importador sempre o
    escreve, listando o SHA-256 de cada arquivo). Sem manifesto, o hash é
    calculado sobre o conteúdo no mesmo formato de linhas — pack íntegro
    tem o mesmo hash com ou sem o arquivo. Limite honesto: trocar um sample
    sem regenerar o manifesto não muda o hash; verificação arquivo a
    arquivo é do importador/validador, não de abrir preset.
  - Kit importado = `mic_layout: "imported"` no `kit.json`.
  - Resolução: caminho salvo → `<biblioteca>/<nome-da-pasta>` → varredura
    dos packs da biblioteca por id+hash (caminho absoluto de outra máquina
    não vale; id+hash valem). Id igual com hash diferente **não** carrega
    em silêncio: procura outra cópia e, se nenhuma casa, é divergente.
- `processor/Source/Preset.h`: `PresetData` ganha `kitName`, `kitHash`,
  `kitImported`; JSON guarda em `kit{name,hash,imported}`. Schema continua
  1 (campos opcionais): preset antigo abre com defaults, leitor antigo
  ignora os campos novos.
- `processor/Source/PluginProcessor.{h,cpp}`:
  - `RigUnit` guarda nome/hash/importado; captura de preset copia a
    identidade do que está tocando (snapshot honesto: se o fallback está
    no lugar do importado ausente, preset novo é do fallback).
  - `applyPreset(preset, loadSync=false)` e `setStateInformation` resolvem
    pela mesma via. Parâmetros são aplicados **antes** e em todos os casos.
  - Ausente: aviso `kit importado ausente: "Nome" (id) — usando Studio Kit`
    (nome real do fallback) em `lastKitWarning()` e `kitStatus()` — o aviso
    sobrevive à publicação assíncrona do fallback. Peças do preset importado
    não são aplicadas ao fallback (peças padrão dele).
  - Hash divergente: aviso `kit importado divergente: ... hash diferente
    do preset — usando ...` + fallback.
  - Sem fallback configurado: mantém o kit atual (ou silêncio se nenhum),
    com aviso — nunca quebra o projeto da DAW.
  - Estado da DAW guarda a referência **desejada** (o importado), não o
    fallback que está tocando: reabrir na máquina que tem o kit restaura o
    importado. Carga manual pelo editor limpa a referência desejada.
  - Quem conhece os caminhos é a interface/instalador:
    `processor.setFallbackKit(<pasta do Studio Kit>)` e
    `processor.setImportedLibraryDirs({<pasta da biblioteca>})`;
    banner a partir de `lastKitWarning()`/`kitStatus()`.

### Teste automatizado

`processor/tests/test_processor.cpp` (+24 verificações; total 59, 0 falhas,
3 execuções seguidas). Kit importado de teste = pack sintético copiado p/
temp com id/nome próprios e `mic_layout: "imported"` (nenhum sample real).
Cobre: vetor SHA-256 conhecido; hash com/sem manifesto igual; presente
(carrega, captura id+hash+nome, JSON roundtrip); preset antigo sem hash;
ausente (aviso, fallback soa, parâmetros aplicados, peça inexistente no
fallback ignorada); biblioteca resolve por id+hash com caminho salvo
errado; hash divergente (aviso, não carrega, fallback); estado da DAW
restaura o importado depois do fallback; estado com kit sumido avisa e
cai p/ o fallback soando.

```
cmake --build processor/build --target test_processor -j4
./processor/build/test_processor   # 59 verificacoes, 0 falhas
```

## 2. Checklist da importação — executado no protótipo

`conversao/checklist_sfz.py` cobra o requisito de produção do protótipo
`conversao/importar_sfz.py` (kit sintético em temp). Sai 1 enquanto houver
FALHA — é o placar p/ o importador C++ zerar. Resultado 28/12/2026:
**27 itens: 9 OK, 12 FALHA, 6 DEPENDE**. O teste original do protótipo
segue verde (`python3 conversao/test_importar_sfz.py`: 4 peças, 6
articulações, 7 camadas, 8 takes, 10 stems, validador e motor OK).

OK no protótipo: mapeamento GM tecla→slot (23 teclas) e articulações
(rimshot/sidestick/bell/pedal); não mapeadas reportadas (39, 60, faixa
larga sem `pitch_keycenter`) e `--mapeamento` manual resolve;
`trigger=release` fora com aviso; opcodes que mudam o som reportados
(ampeg/cutoff/loop/sw/delay) e desconhecido reportado; multi-mic
close/overhead/room/bleed no mesmo take; CLI recusa sem
`--licenca/--atribuicao`.

FALHA no protótipo (produção tem que corrigir):
1. `on_locc1` cai em "desconhecidos", não em "ignorados que mudam o som"
   (SFZ real usa `on_loccN`/`on_hiccN`).
2. `lorand/hirand` não vira round-robin nem avisa: as duas regiões viram
   stems do mesmo take (soam juntas) — IMPORTAR-SFZ.md prometia RR
   aproximado com aviso.
3. Overhead duplicado no take passa no plano; o motor rejeita o pack
   (`validateKit`: overhead/room duplicado) — detectar no plano.
4. `--licenca "" --atribuicao ""` é aceito e gera pack com
   `license_spdx: ""` (inválido p/ o motor). Vazio tem que recusar.
5. Caminho fora da pasta **não** é bloqueado: `sample=../../...`,
   caminho absoluto e `#include "../..."` importam normalmente.
6. Falha no meio deixa pack parcial em disco (FLAC já convertido, sem
   `kit.json`); reimportar sobre pack velho mistura arquivo stale no
   manifesto. Produção: temp + rename atômico, destino conferido.
7. `inspect` não reporta sample ausente (plano diz que está tudo bem;
   a importação quebra no meio).
8. SFZ malformado (`key=abc`) levanta `ValueError` cru, sem erro legível.
9. Camadas de velocity sobrepostas (1–100/50–127) são encolhidas p/
   1–100/101–127 com aviso dizendo "estendida (buraco)" — muda o
   mapeamento e o aviso mente sobre o motivo.

DEPENDE do importador C++/UX (não executável no protótipo): cancelamento
com progresso sem deixar parcial; assistente em 3 passos com mapeamento
editável; kit no browser "Meus kits" com sprite genérico; conversão sem
ffmpeg na thread de carga; merge de vários `.sfz` por mic/keyswitch;
preset ausente→fallback (coberto no processor, seção 1).

Nota de integração: durante esta frente, o importador C++
(`processor/Source/SfzImporter.{h,cpp}`, agente paralelo) já declara no
cabeçalho bloquear caminho fora da pasta, licença/atribuição obrigatórias,
temp+rename e cancelamento, e escreve `mic_layout: "imported"` +
`manifest.sha256` no mesmo formato de linhas — compatível com o hash da
seção 1. **Não verificado por esta frente** (só lido o cabeçalho e o
trecho do manifesto); o checklist acima mede o protótipo Python. Rodar o
mesmo placar contra o importador C++ é o próximo passo de QA.

## 3. Ligação UX/instalador — fechada (28/12/2026, integração final)

- `setFallbackKit` (Studio Kit) e `setImportedLibraryDirs` (biblioteca)
  são chamados no **construtor do processor**, antes de qualquer
  `setStateInformation`/`applyPreset` e sem depender de editor aberto:
  biblioteca via `odsfz::importedKitsLibraryDir()` (env
  `OPENDRUMS_IMPORTED_KITS_DIR`); Studio descoberto nos caminhos do
  instalador (Win `%ProgramData%\Yaguarete Audio\OpenDrums\packs\
  studio-kit`, macOS `/Library/Application Support/Yaguareté Audio/…`,
  Linux `/usr/share/opendrums/packs/studio-kit` e
  `~/.local/share/opendrums/packs/studio-kit`; env
  `OPENDRUMS_STUDIO_KIT_DIR` tem prioridade) e só entra com `kit.json`
  presente — sem Studio instalado, vale o comportamento anterior (aviso
  + mantém kit atual). Divergência a unificar: Windows grava
  "Yaguarete Audio" (`instaladores/windows/packs.iss.inc`) e o README dos
  instaladores diz "Yaguareté Audio"; a descoberta sonda as duas.
- Banner de aviso a partir de `lastKitWarning()`: faixa própria no
  editor placeholder do processor e `OpenDrumsEditor::setKitWarning()`
  na interface (demonstração rotulada em
  `interface/screenshots/sfz-6-banner-kit-ausente-demo.png`).
- Editor da interface trocou o esqueleto pelo `RealSfzImportService`
  (esqueleto/plano de exemplo removidos); selftest/screenshots usam
  fixture SFZ sintético em `/tmp` com análise/conversão reais.
  `slotChoices` corrigido p/ strips do motor (splash 10, china 11,
  cowbell 12, tambourine 13).
- Ao remover kit da biblioteca com preset/projeto aberto usando-o: o
  próximo abrir de preset/estado já cai no fluxo ausente→fallback.
- Pendência honesta: a interface final ainda não é hospedada pelo
  processor (standalone + editor placeholder separados) — selecionar
  "Meus kits" na interface não carrega o pack no motor ainda; quem
  carrega é o fluxo do processor (importar pelo placeholder/preset).
