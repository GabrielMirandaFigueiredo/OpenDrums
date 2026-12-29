# Unruly Kit (Unruly Drums) — conversão 28/12/2026

**Autorização registrada:** a fonte foi sinalizada na verificação de risco
de execução e o processamento parou; Gabriel foi informado de que processar
pode executar código e autorizou explicitamente em 28/12/2026 19:12 -03
("Sim, autorizo o Unruly também"). Conversão retomada e concluída sob essa
autorização, substituindo o relatório de bloqueio anterior. Nada
publicado/push. Nenhum código da fonte executado — só leitura de SFZ texto
e áudio com nossas ferramentas.

Fonte oficial `github.com/sfzinstruments/karoryfer.unruly-drums`, clone
shallow em `fontes/unruly-drums/`, commit
`9bf75c2a1392f190cd1c264645653629f0b3a097`. **Licença reconfirmada no
download: CC0 1.0 Universal** (`LICENSE` baixado confere; cópia no pack,
crédito Karoryfer de cortesia no NOTICE).

## Resultado

- `packs/unruly-kit`: **571752889 bytes (571,8 MB)**, 9 peças, 93
  articulações, 436 camadas, 1.736 takes, 4.260 stems, 44100 Hz, 16-bit.
- Por role: close 229,0 MB · overhead 339,5 MB. **Sem stems bleed/room na
  fonte** (close+overhead por peça; nenhum mic/room inventado) — logo
  `packs/unruly-kit-sem-bleed` (571752140 bytes) é o mesmo conteúdo,
  áudio em **hardlinks locais declarados** (materializar ao empacotar).
- RAM: float32 **4408,6 MB** com/sem bleed (igual); int16 2204,3 MB.
  Peso vem das caudas longas (pratos ~18–20 s, stir/flutter) e das 93
  articulações — redução/streaming é decisão de Gabriel com estes
  números, nada cortado aqui.
- Samples: **5.623 usados de 5.865** da fonte. Não usados: 241 FLACs
  duplicados de stir/flutter (o SFZ referencia os WAV, convertidos
  lossless com PCM verificado) + 1 WAV avulso não referenciado
  (`Samples/s13/btm/rr4/s14_stir_dl4_rr4.wav`). Zero padding de silêncio,
  zero stems vazios.
- Slots vazios: tom2 (é a articulação tom da caixa 14", sem slot
  próprio), tom3, crash2, splash, china, cowbell, tambourine.
- Validação `validar_pack_dora.py` **OK nos dois packs** (estrutura,
  velocity 1–127 sem buraco, FLAC STREAMINFO, alinhamento,
  expected_stems, licença, manifest sha256).

## Mapeamento manual — sem tons reais

| Peça (slot) | Identidade na fonte | Articulações |
|---|---|---|
| kick 20" | bumbo de marcha c/ esteiras | hit-clean/dirty/dirtiest (estados de esteira, 8×4 cada), rimclick ponta/shank |
| snare 14" | caixa principal | centro (8×4), borda, rimshot, sidestick, rimclick ponta/shank, brush centro/dig/rimshot, stir 1–4, flutter, tom-clean/dirty |
| tom-high (tom1) | **caixa 13"** como tom agudo | tom-clean/dirty (principal), + todas as de caixa (centro 9 camadas etc.) |
| floor | **caixa 22"** como surdo | tom-clean/dirty + tom edge (principal), centro/borda/sidestick/rimclick/brush centro/dig/edge, stir, flutter (sem rimshot na fonte) |
| hihat 14" | chimbal | 6 aberturas × ponta/shank/brush (18) + foot-chik, foot-splash, pedal-return |
| crash1 16" | crash | edge/bow/brush (5×4), choke |
| ride 20" | ride | bow (8×4)/bell/edge/brush, choke |
| woodblock (sem slot) | woodblock hi/lo | hi/lo (6×4) — registrado p/ biblioteca de percussão, sem duplicar sample |
| noises (sem slot) | ruídos incidentais | pedais de bumbo/chimbal, banco (sentar/girar) |

Identidade "caixa" de 13"/22" preservada nos metadados
(`source_identity`, `snare_identity_preserved`). Mics: caixas
top+bottom+overhead (ohl/ohr unidos lossless estéreo; articulação tom
sem bottom, como na fonte), bumbo out+in+overhead estéreo (rimclick
close+overhead), demais close+overhead estéreo (chimbal ohl/ohr).
Folhas `h14_*_oh_map` apontam para `Samples/h14/oh` inexistente e não são
usadas pelos programas da fonte — ignoradas, registrado no kit.json.
`muteg` é grupo de mute em silêncio (`*silence`), sem áudio: hierarquia
de choke do chimbal registrada nos metadados. Processamento SFZ
(tune/pan/align/deaden/punch/snap/epic, stir crossfade, envelopes) não
baked. Sem normalização/EQ/resample/trim; FLAC da fonte copiado bit a
bit, WAV stir/flutter → FLAC lossless verificado.

## Crash/ride p/ Vintage — proposta registrada com precisão

- **Crash 16"** (piece `crash1`): edge, bow, brush, choke; 5 camadas ×
  4 RR (choke 1×4); close mono + overhead estéreo; 44,1 kHz/16-bit.
- **Ride 20"** (piece `ride`): bow 8×4, bell/edge/brush 6×4, choke 1×4;
  close mono + overhead estéreo.
É a proposta principal de pratos emprestados do Vintage Kit; nada
embutido lá sem decisão de Gabriel (origem própria no metadado se aprovar).

## Calibração de ganhos (método Studio)

Mapa de mic: close 0 · bottom −5 · kick-in −3 · overhead −5 dB. Áudio
intocado, manifest atualizado. Valores em
`conversao/kits/dora/calibracao-unruly-kit.json`.

| Peça (principal) | gain_db | pico vel127 antes (unity) → depois | RMS100 depois |
|---|---|---|---|
| kick (hit-dirty) | -8.19 | -1.99 → -11.00 dBFS | -24.44 |
| snare (center) | -3.83 | -3.99 → -10.50 dBFS | -22.10 |
| tom-high (tom-clean) | -7.84 | -1.33 → -12.00 dBFS | -22.71 |
| floor (tom-clean) | -3.16 | -3.52 → -11.00 dBFS | -26.67 |
| hihat (closed-tip) | -8.61 | -4.30 → -16.00 dBFS | -32.24 |
| crash1 (edge) | +2.75 | -12.50 → -12.50 dBFS | -24.48 |
| ride (bow) | -7.77 | -2.24 → -15.00 dBFS | -40.66 |
| woodblock (hi) | -4.04 | -5.38 → -14.00 dBFS | -34.13 |
| noises (kick-pedal-down) | +12.00 (teto) | -35.03 → -26.09 dBFS | -46.54 |

Pior caso vel127 (kick hit-dirtiest + snare rimshot + hihat open-shank +
floor tom-dirty + crash edge): antes **+5,87 dBFS (+5,95 dBTP aprox.)** →
depois **-0,85 dBFS (-0,76 dBTP aprox. 4×)** — sem clipping, mas margem
curta por usar rimshot/shank abertos no pior caso; preset com master
negativo (como Studio) resolve. Stir/flutter/pedal-return nascem muito
baixos e batem no teto de trim +16 dB (continuam textura suave, como na
fonte); ruídos incidentais no teto de peça +12 dB.

## Auto-conferência Tito/Severa

- **Tito:** 9 peças/93 articulações/436 camadas/1.736 takes/4.260 stems;
  5.623/5.865 samples com os 242 não usados explicados item a item no
  JSON; slots vazios nomeados; tamanhos/RAM com/sem bleed medidos;
  proposta de pratos do Vintage com tamanhos/articulações precisos.
- **Severa:** CC0 reconfirmado no LICENSE baixado e guardado; autorização
  de Gabriel (19:12) registrada aqui, no JSON e no `kit.json`; nenhum
  código da fonte executado; sem normalização/EQ/resample/trim; sem
  mic/room/bleed inventado; clipping unity (+5,87 pior caso) resolvido só
  com ganhos, margem final nomeada (-0,76 dBTP).
