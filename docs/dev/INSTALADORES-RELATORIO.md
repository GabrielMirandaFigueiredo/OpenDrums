# Relatório — OpenDrums, frente Instaladores (28/12/2026)

Nada publicado, nenhum push, nenhum release/tag. Pipeline montado em
`~/workspace/opendrums/instaladores/` no padrão Mr. M, com a decisão
de tamanho como variante configurável. **Gabriel não precisa decidir
bleed nem único/por-kit para o pipeline existir** — as quatro
combinações saem dos mesmos scripts (`--bleed full|none` ×
`--mode bundle|per-kit|plugin-only`, inputs do workflow).

## O que foi montado
| Peça | Arquivo |
|---|---|
| Staging de pack por variante (reescreve `kit.json` sem bleed, regenera manifest reaproveitando hashes, valida referências) | `tools/stage_pack.py` |
| Estimativa de tamanhos | `tools/estimate_sizes.py` |
| Windows: Inno Setup com componente por kit, tipos Completa/Só plugin/Personalizada; por-kit = 1 `.exe` do plugin + 1 por kit | `windows/OpenDrums.iss` + `tools/gen_windows_include.py` |
| Linux: `.deb` (zstd-1) + tar portátil; por-kit = deb/tar.zst por kit com `Depends: opendrums` | `linux/build-packages.sh`, `linux/install.sh` |
| macOS: `.pkg` de produto com escolha por kit (bundle) ou `.pkg` por kit + `.dmg`, sem notarização (como Mr. M) | `macos/build-pkg.sh` |
| CI: matrix Win/Linux/Mac universal, inputs bleed/mode, packs via `vars.PACKS_ARCHIVE_URL` (fora do repo), checksums, release só em tag, split de asset >1,9 GB | `.github/workflows/installers.yml` |
| Teste sintético do staging | `tests/test_stage_pack.py` (verde) |

FLAC já é comprimido: instalador ganha ~0–3% sobre o pack, então
compressão é rápida de propósito (Inno `zip`, deb `zstd-1`, tar.zst).
LZMA2/xz sobre áudio custaria muito tempo de build por quase nada.

## Tamanhos por variante
Medido (prova real, Studio Kit): pack com bleed **762 MB** → sem
bleed **315,5 MB** (1.463 stems mantidos, 3.630 de bleed removidos;
roles close 537/overhead 463/room 463). Plugin: `.deb` **11 MB**,
tar.gz **9,5 MB** (binário ~13 MB/formato). Kit sem bleed: `.deb`
**294 MB**, tar.zst **293 MB**.

Estimado p/ 11 kits (extrapolação do piloto, `CONVERSAO-PILOTO.md`;
não é medição dos outros 10): **com bleed ≈9–11 GB** (centro da
minha conta: 9,98 GB); **sem bleed ≈4–6 GB** na premissa do piloto
(minha faixa de sensibilidade, se kits com menos mics perderem menos
bleed: 4,2–7,4 GB). Fora da conta: Frankensnare (tamanho não
informado na fonte), Hat (~0,64 GB de fonte), percussão (~0,2–0,5 GB).
Por kit com bleed, o maior é o Metal/Crocell ≈2,7 GB estimados —
**sozinho passa do limite de 2 GiB por asset de release do GitHub**,
mesmo no modo por-kit; o workflow já parte em `.partNN`, mas a
experiência de juntar partes é ruim (ver riscos).

Leitura prática p/ a decisão: por-kit + sem bleed = download inicial
de ~10 MB (plugin) + 0,06–0,9 GB por kit escolhido; bundle com
bleed = um download de ~10 GB que o GitHub nem hospeda num arquivo só.

## Prova local Linux (real, não sintética)
Binário já compilado do processor + Studio Kit de verdade, variante
`none`/`per-kit`: 4 artefatos gerados em 2m14s nesta VM (1,5 CPU),
`install.sh` em HOME falso instalou VST3 + standalone + kit,
`kit.json` instalado sem bleed e sem referência pendurada, LICENSE/
NOTICE presentes, `ldd` sem lib faltando, include do Inno gerado com
o kit e tamanho. Log/checksums em `prova-linux/`; artefatos grandes
apagados após medir. Bundle completo e Windows/macOS **não** foram
executados aqui (sem Inno/pkgbuild nesta máquina) — scripts validados
por sintaxe (`bash -n`, YAML parse, teste do staging), não por build.

## Tito — conferência de scripts (1 ciclo, corrigido)
1. **`/tmp` tmpfs de 512 MB estourava o staging** do pack (erro real
   na 1ª prova). Workdir movido p/ o disco da saída, hardlinks em vez
   de cópia. Sem isso, o CI quebraria igual com kits de GBs.
2. **Setgid herdado (2755) fazia o `dpkg-deb` recusar o pacote** e
   iria no payload. `chmod g-s` explícito nos diretórios do `.deb`.
3. **`install.sh --pack <relativo>` quebrava** pelo `cd` inicial.
   Caminho resolvido antes do `cd`.
4. Re-hash de GBs a cada build removido: manifest reaproveita os
   hashes da fonte p/ arquivos intactos.
5. Modo por-kit no Windows era só componente desmarcável num `.exe`
   único; agora o workflow compila `.exe` do plugin + um por kit.

## Severa — riscos
- **Hospedagem dos packs é o gargalo, não o instalador.** 9–11 GB não
  cabem no repo nem num asset de release (2 GiB/arquivo); Crocell com
  bleed estoura sozinho. Opções a decidir: por-kit sem bleed (cabe),
  split `.partNN` (feio), ou hospedagem externa (custo/conta novos).
  `PACKS_ARCHIVE_URL` também precisa de um lugar p/ o CI baixar os
  packs — hoje não existe.
- **Processor não descobre a biblioteca ainda**: carrega kit por pasta
  manual e o preset guarda caminho absoluto (quebra entre máquinas).
  Antes de publicar: descoberta nos caminhos propostos (README) e
  preset resolvendo por `kit id`. Sem isso o instalador instala e o
  plugin não acha.
- **Sem assinatura**: Windows SmartScreen e Gatekeeper no macOS vão
  avisar (igual ao Mr. M; texto já nos LEIA-ME). Assinatura/notarização
  = contas pagas, decisão de Gabriel.
- **Licenças**: LICENSE/NOTICE acompanham cada kit no staging, mas as
  licenças dos 11 kits ainda precisam ser reconfirmadas na conversão
  (CC-BY exige atribuição visível também no plugin/NOTICE geral).
- **AppId do Inno e identifiers do macOS são novos e devem congelar
  antes da 1ª release**; trocar depois quebra upgrade/desinstalação.
- Desinstalar remove os kits instalados junto (comportamento padrão);
  se Gabriel quiser preservar biblioteca entre versões, é regra nova.
- Versão `0.1.0` duplicada no workflow — ligar na fonte única
  (`processor/CMakeLists.txt`) antes da release, como no Mr. M.
- Ícone próprio ainda não existe (TODO no `.iss`); layout do repo
  futuro (`processor/` + `instaladores/` na raiz) é premissa do
  workflow — ajustar quando o repo nascer.

## O que falta para publicar (quando Gabriel autorizar)
1. Decidir bleed × único/por-kit (ou publicar por-kit sem bleed e
   bundle depois — o pipeline aceita os dois sem retrabalho).
2. Converter os 10 kits restantes + Frankensnare/Hat/percussão e
   reconfirmar licenças; medir tamanhos reais e trocar as estimativas.
3. Processor: descoberta automática da biblioteca + preset por kit id;
   ícone final; Check for Updates/Donate se quiser paridade com Mr. M.
4. Criar o repo, hospedar os packs p/ o CI (`PACKS_ARCHIVE_URL`),
   rodar o workflow em dispatch, testar os 3 instaladores em máquina
   limpa de cada sistema, preencher versão/tamanhos/links nos
   rascunhos de `docs-rascunho/` e só então tag/release.

## Atualização Bleed C — 28/12/2026 (noite, Dora+Otto)

Gabriel decidiu **Bleed C**: escolha por kit na página, padrão sem
bleed, Studio incluso leve sem bleed, com bleed opt-in kit a kit.
Pipeline atualizado (nada publicado/push):

- Padrões novos em tudo: `--mode per-kit --bleed both`
  (Linux/macOS/workflow) e `stage_pack.py --bleed none` por padrão.
  Principal = plugin + Studio sem bleed (≈331 MB); pacotes
  `-sem-bleed` por kit e `-com-bleed` opt-in só onde a fonte tem
  bleed; Studio só tem pacote separado com bleed.
- Tamanhos reais de `CONVERSAO-KITS.md` em `tools/kit_sizes.json`
  (a extrapolação do piloto acima está **superada**): packs
  6.461,5 MB sem bleed / 9.276,3 MB com bleed (+plugin ≈13 MB).
  Ressalva: o Studio sem bleed staged de verdade mede 315,5 MB
  (pack_bytes), contra os 318 MB arredondados do documento — a
  página usa os números do documento, como pedido.
- Windows: principal compila só com Studio sem bleed (componente
  fixo/compact); por-kit compila um `.exe` por kit e variante.
  macOS idem em `.pkg`. Bundle/plugin-only seguem disponíveis.
- Validação: `tests/test_stage_pack.py` + `tests/test_bleed_c.py`
  verdes, `bash -n`, YAML parse, e prova sintética Linux ponta a
  ponta (principal só com Studio sem bleed; Arena sem+com; Studio
  só com; Unruly só sem). Windows/macOS não executados nesta VM.
