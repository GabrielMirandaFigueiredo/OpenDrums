# sprites-pipeline — OpenDrums
Especificação completa em `../SPRITES-HITTEST.md` (§13 = estado 28/12 23:07).
Otto (sprites). **Não renderizar lote final** antes de a frente visual aprovar
iluminação/pratos/cenários; a fila única de render é dela — este pipeline
recusa competir (`--lock`).

- `slots.json` (schema 2) — 14 slots + 6 posições extra (z/strip/Ø canônico/
  zonas por raio, `objetosV1` e `objetosV2` vazio p/ a cena nova), 11 kits,
  bibliotecas (Frankensnare 17, Hat 20"), 8 salas (bg/fg/família de luz),
  limiares de validação, convenção de nomes, peças doadoras.
- `export_sprites.py` — roda dentro do Blender; peça em holdout+região,
  `--camada bg|fg` p/ fundo/foreground de sala, `--objects` p/ nomes da cena
  nova, `--queue fila.json`, `--skip-existing`, `--lock` (fila única).
  Nunca salva o `.blend`; recusa `aprovado/`, `blender/`, `interface/assets/`.
  `blender -b <cena.blend> --python export_sprites.py -- --slot snare --kit studio --peca snare --out renders/snare-snare@2x.png --dry-run`
- `postprocess.py` — recorte por alfa, hitmask 1/4, sombra, manifesto com
  offset/tamanho/centro/raio/pivô em fração do canvas, escala de tamanho
  real (Ø peça/Ø canônico) e estatísticas de alfa. Chave `kit/peça`,
  `bg/sala`, `fg/sala` (sem `--kit`, chave = slot, compatível com a prova).
  `python3 postprocess.py renders/snare-snare@2x.png snare assets/kits/studio --kit studio --peca snare`
- `validate.py` — manifesto × arquivos, alfa, tamanho real, hit-test simulado
  (centro/zonas, maior z ganha), orçamento. `python3 validate.py prova`
- `validate.py --inventario` — existe × falta a partir dos `packs/*/kit.json`
  + interface: escreve `inventario.json` (193 peças, matriz kit×sala 11×8,
  doadoras por slot) e `placeholders.json` (placeholder nomeado p/ tudo sem
  render final). `--strict` vira gate do lote (sai 1 se falta final).
- `prova/` — prova com a caixa da cena v1. Não é asset final.

Estado (28/12 23:07): 203 sprites esperados, **0 finais** no padrão novo;
interface tem 16 sprites placeholder geométricos 1× e 18/88 cenas kit×sala
1× (70 cruzamentos placeholder nomeado). Detalhe em `../SPRITES-HITTEST.md` §13.
