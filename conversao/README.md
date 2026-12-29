# OpenDrums — conversão de kits para packs do motor novo

Ferramentas da conversão-piloto (28/12/2026, Studio Kit/DRSKit) e dos
próximos kits. Desenho do formato em `../docs/dev/MOTOR-NOVO.md` §4; inventário e
plano por kit em `../docs/dev/INVENTARIO-SAMPLES.md`. Os packs gerados são assets de release, nunca arquivos do repositório; fontes originais idem (ver `.gitignore`).

## Arquivos

- `converter.py` — conversor. Tabela de mapeamento **manual** por kit
  (`MAPPINGS`); leitor SFZ reutilizável para os kits sfzinstruments no
  mesmo formato (regiões com `lovel/hivel/seq_*`). Formatos diferentes
  (DrumGizmo XML multicanal, pastas de WAV) ganham um leitor novo que
  produz a mesma estrutura peça→articulação→camada→take→stems.
- `validar_pack.py` — validador independente: schema do `kit.json`,
  camadas 1–127 sem buraco, stems existentes/FLAC/alinhados por take,
  `manifest.sha256` arquivo a arquivo, licença/atribuição presentes.
- `prova_render.cpp` — harness que toca o pack com o esqueleto do motor
  (`../motor/include`): seleção de camada/RR/choke/vozes multi-mic são o
  código do esqueleto; JSON/FLAC são ponte externa (o esqueleto ainda não
  lê packs — fase 2 do MOTOR-NOVO.md §13).

## Regras da conversão (decisões aprovadas)

- Sem normalização por arquivo, sem EQ/compressão, sem resample, sem trim
  nesta versão: SR/bit depth nativos, alinhamento de mic intacto. O
  conversor mede pico/RMS/DC/silêncios por stem e grava no `kit.json`.
- Stem mono = FLAC da fonte copiado bit a bit. Overhead/room = junção
  lossless dos dois mono da fonte, verificada por hash do PCM.
- Roles de stem: `close` (mic próprio da peça, pode haver 2: kick
  back/front, snare top/bottom), `overhead`, `room`, `bleed` (mic close
  de outra peça capturando esta — preservado; `--sem-bleed` gera pack sem
  eles). Peça sem mic close na fonte (crashes do DRSKit) não ganha stem
  inventado.
- Take com stem faltando ou duração divergente = erro, aborta.
- Licença reconfirmada na fonte antes de gerar: sem `LICENSE` compatível
  com o SPDX da tabela, nenhum pack é gerado. `LICENSE.txt` + `NOTICE.txt`
  (atribuição + modificações) viajam no pack.

## Uso

```sh
# fonte oficial (exemplo Studio Kit)
git clone --depth 1 https://github.com/sfzinstruments/DrumGizmo.DRSKit.git \
    ~/workspace/opendrums/fontes/drskit-sfz

python3 converter.py drskit \
    --fonte ~/workspace/opendrums/fontes/drskit-sfz \
    --saida ~/workspace/opendrums/packs/studio-kit

python3 validar_pack.py ~/workspace/opendrums/packs/studio-kit

g++ -std=c++17 -O2 -Wall -Wextra -Werror -I../motor/include \
    prova_render.cpp -o /tmp/prova_render
/tmp/prova_render ~/workspace/opendrums/packs/studio-kit \
    ~/workspace/opendrums/packs/studio-kit/prova.wav
```

Saída do pack: `kit.json`, `audio/*.flac` (um por stem),
`LICENSE.txt`, `NOTICE.txt`, `manifest.sha256`,
`relatorio-conversao.json` (medições: tamanhos, RAM estimada, contagens,
tempo). Relatório da piloto em `../CONVERSAO-PILOTO.md`.
