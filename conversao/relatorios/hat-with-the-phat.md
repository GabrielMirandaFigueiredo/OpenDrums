# The Hat With The Phat (Karoryfer) — relatório de conversão (Luzia, 28/12/2026)

## Autorização e fonte
- Fonte sinalizada na verificação de risco de execução; Gabriel autorizou em **28/12/2026 18:06 -03** ("Sim, autorizo processar mesmo assim").
- Repo oficial sfzinstruments/Karoryfer.TheHatWithThePhat, commit `afa76f2c9c88e2e27d72a0c2216b1eae3c47b835`, tarball 666.3 MB em `fontes/hat-with-the-phat.tar.gz`, extraído em `fontes/hat-with-the-phat-src/`.
- **Licença CC0 1.0 confirmada** no LICENSE da release atual do repo, copiado p/ LICENSE.txt. Página antiga diz GPL3 — nenhum pacote antigo GPL baixado.

## Mapeamento
- Chimbal **20"** peça trocável `hihat-20`: 6 aberturas (squash/xtight/closed/loose/sizz/open) × bow/edge/bell + chik, splash, clutch-drop, clutch-raise, pedal-return = 23 articulações/peça. Camadas/RR do SFZ (4 RR; bow/edge/bell 4–5 camadas conforme abertura).
- **Choke hierárquico** da fonte (mute_groups.sfz) registrado por articulação no kit.json: `choke_level` 0=squash…5=open e `muted_by` (fechado corta aberto, não o contrário; splash corta splash; return/raise não cortam). Openness é proposta de calibração registrada, não dado da fonte.
- Stem único close estéreo por take (fonte é par estéreo 24-bit/44,1 kHz; sem overhead inventado). Sem normalização/EQ/resample/trim; caudas longas preservadas (abertos até ~21 s).

## Conjunto "down" — decisão de Gabriel
- Incluído como peça-variação nomeada `hihat-20-down` (pitch-shift oitava abaixo, mesma estrutura).
- **Com down: 343.1 MB** · **sem down (enxuto): ~206.5 MB** · down sozinho: 136.5 MB de stems (40% do pack). RAM float32 com down 1305.0 MB; sem down cai proporcionalmente (~785.7 MB estimado). Gabriel decide enxuto × completo; remover a peça é trivial (não foi descartado silenciosamente).

## Números medidos
- Peças 2 · articulações 46 · camadas 178 · takes 712 · stems 712 (356 normais + 356 down)
- Pack 343.1 MB · sem bleed (não há bleed) — sem variante -sem-bleed. RAM float32 1305.0 MB · int16 652.5 MB.
- Tempo de conversão 471 s (jobs=2).

## Calibração (método Studio, áudio intocado)
- hihat-20: gain -8.62 dB, pico closed-bow -7.38 → -16.00 dBFS (alvo hihat -16).
- hihat-20-down: gain -7.96 dB, pico closed-bow -8.04 → -16.00 dBFS (alvo hihat -16).
- Pior caso (['hihat-20/closed-bow']): unity -6.03 → calibrado -14.65 dBFS. Ruídos de pedal/clutch seguem suaves mesmo no teto de trim +16 dB (registrado). Detalhe em `conversao/kits/luzia/hat-calibracao.json`.

## Validação
```
pack: packs/hat-with-the-phat
contagens: 2 peças, 46 articulações, 178 camadas, 712 takes, 712 stems
RAM float32: 1305.0 MB
VALIDAÇÃO OK — estrutura, JSON, FLACs, alinhamento e sha256 conferem.
```

## Auto-conferência Tito/Severa
- Tito: 6×3+5 articulações conferidas contra mappings da fonte; tamanhos com/sem down medidos.
- Severa: CC0 da release atual confirmado; GPL antigo evitado; autorização registrada; nada publicado/push.
