# Frankensnare (Karoryfer) — relatório de conversão (Luzia, 28/12/2026)

## Autorização e fonte
- Fonte sinalizada na verificação de risco de execução; Gabriel foi informado e autorizou em **28/12/2026 18:06 -03** ("Sim, autorizo processar mesmo assim"). Conversão retomada com essa autorização.
- Repo oficial sfzinstruments/karoryfer.frankensnare, commit `9151c2d79fcbb73c65d63f78918d4ba7abc91a81`, tarball 366.9 MB em `fontes/frankensnare.tar.gz`, extraído em `fontes/frankensnare-src/`.
- **Licença CC0 1.0 confirmada** no arquivo `license` da release atual, copiado p/ LICENSE.txt. Crédito de cortesia no NOTICE.

## Mapeamento
- **17 itens como peças trocáveis** com nome/tamanho reais (ash 10×6, steel 12×5, maple 14×5 e 14×6,5, aluminum 14×8, birch 14×8, tom birch preparado 18×16, poplar 20×6, sympathy 80s/60s, birch 13×9, mystery 14×5, sapele 16×7, alder 20×12, mahogany 22×5, bumbo birch preparado 22×14, ziggurat) — peças de caixa/efeito, sem prometer 17 caixas convencionais. Sympathy sem tamanho confirmado no SFZ: diameter null registrado (inventário cita 20×20/22×16 sem mapear 60s/80s).
- Extras como peças: claps (person 1/2/3/stack), guitar chiks (acoustic/electric), tambourine. Total 20 peças.
- Articulações do SFZ: hit/sidestick/brush/stir-1..4/muted/rimshot/prepared/tight/tambourine-top/level-1/2 conforme peça. Mics top/bottom close mono + overhead estéreo; sympathy com mics nomeados da fonte (btm/clst/in/oh/out/snom + room no 60s). Sem room inventado nas demais.
- Layering de performance do SFZ (transpose ±12, filtros, width) não convertido — não são samples. Programas 12/23/24 têm CC top/bottom trocados na fonte; stem nomeado pela pasta.
- Stir com durações divergentes entre mics: pad de silêncio no fim dos stems curtos p/ alinhar takes (sem trim/perda), registrado no NOTICE/kit.json.
- Sem normalização/EQ/resample/trim; FLAC da fonte copiado bit a bit, WAV (stir) p/ FLAC nativo. SR 44,1 kHz, bit depth 16/24 conforme fonte.

## Números medidos
- Peças 20 · articulações 57 · camadas 289 · takes 1164 · stems 3520
- Pack: **302.8 MB** (close 153.9 MB, overhead 145.9 MB, room 0.6 MB). **Sem bleed** (só mics da própria peça) — sem variante -sem-bleed; com/sem bleed = mesmo tamanho.
- RAM float32 1858.8 MB · int16 929.4 MB (biblioteca inteira; uso real é 1 peça por vez).
- Tempo de conversão 918 s (jobs=2).

## Calibração (método Studio, áudio intocado)
| peça | gain dB | pico topo antes | depois |
|---|---|---|---|
| ash-10x6 | -3.46 | -7.04 | -10.50 |
| steel-12x5 | -4.64 | -5.86 | -10.50 |
| maple-14x5 | -3.79 | -6.71 | -10.50 |
| maple-14x65 | -2.89 | -7.61 | -10.50 |
| aluminum-14x8 | -7.44 | -3.06 | -10.50 |
| birch-14x8 | -10.76 | 0.26 | -10.50 |
| birch-prep-18x16 | -7.62 | -2.88 | -10.50 |
| poplar-20x6 | -7.98 | -2.52 | -10.50 |
| sympathy-80s | -8.45 | -2.05 | -10.50 |
| sympathy-60s | -12.00 | 1.90 | -10.10 |
| birch-13x9 | -6.03 | -4.47 | -10.50 |
| mystery-14x5 | -4.21 | -6.29 | -10.50 |
| sapele-16x7 | -4.76 | -5.74 | -10.50 |
| alder-20x12 | -6.75 | -3.75 | -10.50 |
| mahogany-22x5 | -3.97 | -6.53 | -10.50 |
| birch-prep-22x14 | -7.27 | -3.23 | -10.50 |
| ziggurat | -8.31 | -2.19 | -10.50 |
| claps | -7.80 | -6.20 | -14.00 |
| guitar-chiks | -8.01 | -5.99 | -14.00 |
| tambourine | -6.89 | -7.11 | -14.00 |
- Pior caso (peça principal ['ash-10x6/hit']): unity -1.10 → calibrado -7.90 dBFS. Alvo snare -10,5 dBFS por peça (troca de caixa sem salto de nível); trim de articulação teto [-6,+16]. Detalhe em `conversao/kits/luzia/frankensnare-calibracao.json`.

## Validação
```
pack: packs/frankensnare
contagens: 20 peças, 57 articulações, 289 camadas, 1164 takes, 3520 stems
RAM float32: 1858.8 MB
VALIDAÇÃO OK — estrutura, JSON, FLACs, alinhamento e sha256 conferem.
```

## Auto-conferência Tito/Severa
- Tito: 17 itens + 3 extras conferidos contra programas 02–30/99 da fonte; contagens medidas; nenhum mic inventado.
- Severa: CC0 confirmado e guardado; autorização de Gabriel registrada; nada publicado/push.
