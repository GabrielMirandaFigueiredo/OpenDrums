# OpenDrums — pipeline de instaladores

Padrão Mr. M: Windows Inno Setup, Linux `.deb` + tar portátil,
macOS `.pkg` + `.dmg` via GitHub Actions.

**Bleed C (decisão de Gabriel, 28/12/2026):** escolha por kit na
página de download, **padrão sem bleed**, com bleed é **opt-in kit a
kit**; **Studio incluso leve sem bleed** (318 MB) no instalador
principal (≈331 MB com o plugin). Padrões de todos os scripts e do
workflow: `--mode per-kit --bleed both`, ou seja:

- instalador principal: plugin + Studio sem bleed;
- 1 pacote opcional por kit `-sem-bleed` (padrão);
- 1 pacote `-com-bleed` (opt-in) só p/ kits com stems de bleed na
  fonte — Studio só ganha pacote separado com bleed (o sem já vai
  incluso); Unruly, Brushes, Naked, Percussão, Frankensnare e Hat
  têm variante única (fonte sem bleed).
- `--bleed none|full` gera só aquela variante por kit (o principal
  segue com Studio sem bleed); `--mode bundle` = variante única com
  todos os kits (`both` vira sem bleed); `--mode plugin-only` = só o
  principal.

Tamanhos reais da conversão (`../docs/dev/CONVERSAO-KITS.md`) em
`tools/kit_sizes.json`; `tools/estimate_sizes.py` imprime a tabela:
tudo sem bleed 6.461,5 MB de packs (6.474,5 com plugin), tudo com
bleed 9.276,3 MB (9.289,3 com plugin) — soma dos itens arredondados.

## Peças
- `tools/stage_pack.py <pack> <dest> [--bleed none|full]` — prepara
  um kit na variante (padrão `none`). Sem bleed = remove stems
  `role=bleed` **e reescreve o `kit.json`**
  (`includes_bleed_stems=false`), regenera `manifest.sha256`
  reaproveitando hashes da fonte, mantém LICENSE/NOTICE e valida
  referências × disco (sem órfãos).
- `tools/gen_windows_include.py` — gera `windows/packs.iss.inc`
  (componentes do Inno, um por kit, variante e tamanho na descrição;
  Studio sem bleed = componente fixo, também no tipo compact).
- `tools/kit_sizes.json` + `tools/estimate_sizes.py` — tamanhos
  reais por variante e totais Bleed C.
- `linux/build-packages.sh` / `linux/install.sh`,
  `macos/build-pkg.sh`, `windows/OpenDrums.iss`,
  `../.github/workflows/installers.yml` (push/PR compilam sem packs;
  dispatch com bleed/mode, padrões `both`/`per-kit`; release só em tag
  `v*`; packs vêm de `vars.PACKS_ARCHIVE_URL` ou de um `packs-src/` já
  presente, nunca do repo — sem packs o workflow não falha, sai só o
  plugin com aviso; assets >1,9 GB são partidos em `.partNN`).
- Nomes dos instaladores principais (os que o Check for Updates procura):
  `OpenDrums-Windows-Installer.exe`, `OpenDrums-macOS.pkg`,
  `OpenDrums-Linux.deb` (+ `OpenDrums-macOS.dmg`, `OpenDrums-Linux.tar.zst`,
  `OpenDrums-Windows.zip`). Kits: `opendrums-kit-<kit>-sem-bleed.*` /
  `-com-bleed.*` por sistema.
- **Garage Kit fora por padrão**: o workflow remove `garage-kit` dos packs
  até a decisão de Gabriel sobre os pedidos extras do autor do ShittyKit
  (`../NOTICE.md`, seção 4); só entra com `vars.INCLUDE_GARAGE_KIT=true`.
- `tests/test_stage_pack.py` e `tests/test_bleed_c.py` — testes
  sintéticos do staging, dos padrões e dos totais.

## Biblioteca de kits (proposta, a confirmar)
Windows `%ProgramData%\Yaguareté Audio\OpenDrums\packs\<kit>` ·
macOS `/Library/Application Support/Yaguareté Audio/OpenDrums/packs/<kit>` ·
Linux `/usr/share/opendrums/packs/<kit>` (.deb) ou
`~/.local/share/opendrums/packs/<kit>` (tar/`install.sh`).
O processor hoje carrega kit por pasta escolhida à mão; a descoberta
automática dessa biblioteca ainda precisa ser implementada nele.

## Contrato com o Check for Updates (plugin)

O botão "Check for Updates" (Settings) consulta
`api.github.com/repos/GabrielMirandaFigueiredo/OpenDrums/releases/latest`
e baixa **só o instalador principal** do sistema, pelo nome exato do
asset na release (`interface/Source/UpdateChecker.h`, testado em
`processor/tests/test_update_checker.cpp`):

- Windows: `OpenDrums-Windows-Installer.exe`
- macOS: `OpenDrums-macOS.pkg`
- Linux: `OpenDrums-Linux.deb` (nome primário gerado pelo
  `build-packages.sh` do repo; alias versionado também aceito)

Renomear o instalador principal numa release quebra o update de quem já
tem o plugin — pacote de kit (`opendrums-kit-...`) nunca é baixado pelo
updater. O botão "Donate" abre
`https://gabrielmirandafigueiredo.github.io/OpenDrums/#apoio`.
