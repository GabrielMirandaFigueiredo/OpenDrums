# Conversão — Jazz Kit (`packs/jazz-kit`), 28/12/2026

Frente CIRO (Arena+Jazz), equipe OpenDrums liderada por Zico. Nada publicado/push. Nenhum código/script da fonte foi executado; só leitura de áudio/texto SFZ com nossas ferramentas.

## Fonte e licença

Virtuosity Drums (kit da casa da Virtuosity Musical Instruments, Boston, tocado por Austin McMahon, só baquetas), Versilian Studios LLC + Karoryfer Lecolds. O LICENSE baixado é o texto completo da CC0 1.0 Universal — confere com o inventário §5, sem divergência; crédito de cortesia no NOTICE/kit.json (CC0 não exige). Autorização registrada: a fonte foi sinalizada na verificação de risco de execução e a frente parou sem processar; Gabriel foi informado de que processar pode executar código e respondeu em 28/12/2026 18:30 -03 "Sim, autorizo Jazz e Vintage também". Download completado da fonte oficial (clone shallow blob-filtered completado por sparse-checkout, incluindo Samples/perc e GUI por completude): árvore sem .git com 5.358 arquivos, ~1,4 GB; samples do kit 3.450 arquivos (6 mics × 575), percussão 1.408 arquivos fora do pack.

- Fonte: https://github.com/sfzinstruments/virtuosity_drums (commit `9f04cf9a734527edfbb0a4eee1f674e45bbf71bc`), clone shallow em `fontes/virtuosity-drums/`.
- Licença reconfirmada no arquivo baixado: **CC0-1.0**; cópia em `LICENSE.txt` do pack (e da variante).
- Atribuição: Jazz Kit samples: Virtuosity Drums by Versilian Studios LLC and Karoryfer Lecolds, performed by Austin McMahon (CC0).
- Modificações: Reorganized into OpenDrums pack format; the six microphone positions are kept as separate stems (kick/snare close or bleed, overhead, mid, room, vintage); FLAC stems copied bit-exact, snare roll WAV stems converted to FLAC losslessly (loop points not carried over). Auxiliary percussion, epic transpose layers, kick dampen/tune controls, hi-hat silence mute groups and the roll release mapping (which reuses center samples) are omitted; snare rimshot with snares off was not recorded (the source reuses stickshot-alt snares-off). No normalization, EQ, compression, trimming or resampling applied.

## Mapeamento (manual)

43 articulações mapeadas à mão (conversao/kits/ciro/converter_jazz.py) a partir do keymap default e dos mapas SFZ por mic (Programs/mappings/<mic>/*_map.sfz, regiões idênticas nos 6 mics — reconfirido no conversor). Peças: kick (hit snares on/off), snare (21 articulações: stickshot/center/off-center/rimshot/stickshot-alt/hand-muted/half-hand-muted/cross-stick/buzz/flam/roll + conjunto snares-off sem rimshot), tom1=high tom (center/off-center), floor=low tom (center/off-center/rimshot/cross-stick/hand-muted/half-hand-muted), hihat (closed/pedal/half-open/three-quarter-open/open/splash, com openness), crash1 (hit/sizzle), ride (hit/bell) e flat-ride (hit/crash) como peça alternável do ride (alternate_of, sem slot/strip próprios). 6 posições de mic nomeadas conforme a fonte, 1 stem por posição em todo take: kick close (Hummingbird, mono), snare close (Shure 545SD, mono), overhead (Blue Hummingbirds, estéreo), mid (Samar VL-373A ribbon, estéreo, role extra/bus mid), room (sE RN17 NOS, estéreo), vintage (Shure Hercules anos 50, mono, role extra/bus vintage). Close = mic próprio (só kick e caixa têm); nos outros takes kick/snare mics são bleed (a fonte grava o kit inteiro neles; bleed 'All' é o default CC102/CC104=127). Nenhum mic inventado: tom/chimbal/pratos não ganham close. Tamanhos das peças não informados na fonte (diameter/depth null).

| Peça | Articulação | Camadas vel | Takes (RR/camada) |
|---|---|---|---|
| kick | hit | 4 | 16 (4/4/4/4) |
| kick | hit-snares-off | 4 | 16 (4/4/4/4) |
| snare | stickshot | 8 | 8 (1/1/1/1/1/1/1/1) |
| snare | center | 36 | 36 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | off-center | 36 | 36 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | rimshot | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | stickshot-alt | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | hand-muted | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | half-hand-muted | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | cross-stick | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | buzz | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | flam | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | roll | 5 | 5 (1/1/1/1/1) |
| snare | stickshot-snares-off | 10 | 10 (1/1/1/1/1/1/1/1/1/1) |
| snare | center-snares-off | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | off-center-snares-off | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | stickshot-alt-snares-off | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | hand-muted-snares-off | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | half-hand-muted-snares-off | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | cross-stick-snares-off | 10 | 10 (1/1/1/1/1/1/1/1/1/1) |
| snare | buzz-snares-off | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | flam-snares-off | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| snare | roll-snares-off | 5 | 5 (1/1/1/1/1) |
| tom1 | center | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| tom1 | off-center | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| floor | center | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| floor | off-center | 12 | 12 (1/1/1/1/1/1/1/1/1/1/1/1) |
| floor | rimshot | 10 | 10 (1/1/1/1/1/1/1/1/1/1) |
| floor | cross-stick | 10 | 10 (1/1/1/1/1/1/1/1/1/1) |
| floor | hand-muted | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| floor | half-hand-muted | 16 | 16 (1/1/1/1/1/1/1/1/1/1/1/1/1/1/1/1) |
| hihat | closed | 4 | 16 (4/4/4/4) |
| hihat | pedal | 3 | 12 (4/4/4) |
| hihat | half-open | 4 | 16 (4/4/4/4) |
| hihat | three-quarter-open | 4 | 16 (4/4/4/4) |
| hihat | open | 4 | 12 (3/3/3/3) |
| hihat | splash | 1 | 4 (4) |
| crash1 | hit | 3 | 12 (4/4/4) |
| crash1 | sizzle | 3 | 12 (4/4/4) |
| ride | hit | 3 | 12 (4/4/4) |
| ride | bell | 3 | 9 (3/3/3) |
| flat-ride | hit | 3 | 12 (4/4/4) |
| flat-ride | crash | 4 | 4 (1/1/1/1) |

Velocity/RR medidos nos mapas (corrige a leitura do inventário/manual): as 36 camadas wave sem RR existem só na caixa center e off-center (faixas de 3–4 de velocity); demais articulações de tambor têm 8–16 camadas sem RR (caixa stickshot 8, rimshot/buzz/flam 12, muted/cross-stick/stickshot-alt 16, snares-off 10–12; tons 10–16). Bumbo e pratos: 3–4 camadas com RR — bumbo 4×4, hihat 4 camadas ×4 RR (open ×3, pedal 3×4, splash 1 camada ×4 RR), crash/sizzle/ride/flat-ride 3×4 (ride bell ×3, flat-ride crash 4 camadas sem RR). Roll contínuo: na fonte é loop WAV com dinâmica por CC1 e crossfade entre 5 vl; no pack virou articulação de 5 camadas de velocity pelos limites do crossfade CC1 (1–25/26–51/52–76/77–102/103–127), stems WAV→FLAC lossless, loop points não carregados (declarado no kit.json). amp_veltrack/curvas da fonte (caixa/tons 0 = só camadas; bumbo/chimbal/crash 100 com amp_velcurve_1=0,4; ride/flat/pedal/splash 50) não viajam no pack: a dinâmica é das camadas + curva residual do motor (exp 0,35), como no método do Studio. SR 48 kHz / 24 bits nativos em todos os stems (sem resample p/ 44,1).

## Exclusões e ausências registradas

- Percussão embutida do Full Kit (VSCO 2/Karoryfer): fora do pack por decisão do inventário §5. Na fonte baixada são 1.408 arquivos / ~310 MB em Samples/perc (close/mid/oh/room; sem kick/vintage, alguns só overhead): cowbell, vibraslap, bongôs, conga, tumba, timbales, agogô, cabasa, shaker, whistle, guiro, claves, woodblock, cuíca, triângulo, sleigh bell, bell tree, tambourine. Opção registrada p/ Gabriel: virar peças avulsas de percussão (não substitui a lista aprovada).
- Camadas 'epic' (cópias transpose −12 dos mics oh/mid/room/vintage, CC113): efeito da fonte, não posição de microfone — fora.
- Kick dampen (filtro CC71), tune por peça (CC72/76/81/86/90) e silences de hi-hat (mute groups, sample *silence): controles do SFZ sem samples próprios — fora; choke do hi-hat fica p/ o motor (choke_group).
- Roll_end (release do roll): reutiliza samples center vl4/8/12/16/20/24 por faixa de CC1, sem samples novos — fora; o roll em si entrou como articulação com 5 camadas (ver mapeamento).
- Rimshot com snares off: não gravado na fonte (a key 40 com snares off reutiliza stickshot-alt snares-off) — articulação não inventada; stickshot-alt-snares-off está no pack.
- GUI do Sforzando e programas Basic/single-mic: não são samples do kit; o mapeamento veio do Full Kit (02-full-kit.sfz) + keymap default.
- Slots vazios: tom2, tom3, crash2, splash, china, cowbell, tambourine.

## Tamanhos e RAM

- Pack completo: **1,048,192,058 bytes (1048.2 MB)**; por role: bleed 153.4 MB, close 37.0 MB, extra 379.2 MB, overhead 225.4 MB, room 250.7 MB.
- Variante sem bleed (`packs/jazz-kit-sem-bleed`, FLACs via hardlinks locais declarados, kit.json/manifest próprios): **894,246,873 bytes (894.2 MB)**.
- RAM se carregar tudo: float32 **3291.5 MB** com bleed / 2694.5 MB sem bleed; int16 1645.7 MB / 1347.2 MB.
- Contagens: 8 peças, 43 articulações, 453 camadas, 575 takes, 3450 stems ({'close': 326, 'bleed': 824, 'overhead': 575, 'extra': 1150, 'room': 575}). SR 48000 Hz, bit depth [24] (nativos, sem resample).
- Escrita dos stems: {'flac-copy-bit-exact': 3390, 'wav-to-flac-lossless': 60} (lossless verificado por hash de PCM onde houve junção/inversão/conversão).

## Validação

- `conversao/validar_pack.py packs/jazz-kit` — VALIDAÇÃO OK antes e depois da calibração (8 peças, 43 articulações, 453 camadas, 575 takes, 3.450 stems; RAM float32 3.291,5 MB).
- `conversao/validar_pack.py packs/jazz-kit-sem-bleed` — VALIDAÇÃO OK antes e depois da calibração (2.626 stems; RAM float32 2.694,5 MB).
- `conversao/kits/ciro/validar_extra.py` nos dois packs — OK: roles close 326 / bleed 824 / overhead 575 / extra 1.150 (mid 575 + vintage 575, com bus) / room 575 no completo; nenhum stem de trigger; overhead/room únicos por take; gain_db em peça/articulação/stem.
- Stems: 3.390 cópias FLAC bit a bit, 60 conversões WAV→FLAC lossless verificadas por hash de PCM (roll); alinhamento de frames idêntico nos 6 mics em todos os 575 takes (medido na fonte e no validador).

## Calibração de ganhos (método do Studio)

Bleed a −18 dB, overhead/room a −5 dB, mid (extra) a −8 dB e vintage (extra) a −12 dB (na fonte nascem desligados — ver ressalvas); offsets de articulação novos nomeados: off-center −1, stickshot/stickshot-alt/hand-muted −6, half-hand-muted −3, sizzle −1, three-quarter-open +1,25, hihat splash −8, flat-ride crash +2,5 dB relativos à principal (snares-off herda o offset da articulação base); alvos de pico por família; trims de articulação com teto [−6, +16] dB; só `gain_db` no kit.json, áudio intocado. Referência: vel127, camada do topo, mediana dos takes, pan padrão, faders/master unity, soma como o motor soma. Valores máquina em `calibracao/arena-jazz/calibracao-jazz-kit.json`, medição em `calibracao/arena-jazz/medicao-jazz-kit.csv`.

| Peça (articulação principal) | Pico solo vel127 antes (unity) | gain_db peça | Pico depois | Pico depois sem bleed | RMS100 depois |
|---|---|---|---|---|---|
| kick (hit) | -1.09 dBFS | -8.17 | -11.00 dBFS | -11.01 dBFS | -20.67 dBFS |
| snare (center) | 3.29 dBFS | -9.64 | -10.50 dBFS | -10.61 dBFS | -25.09 dBFS |
| tom1 (center) | 0.12 dBFS | -6.31 | -12.00 dBFS | -12.13 dBFS | -23.38 dBFS |
| floor (center) | -0.94 dBFS | -4.85 | -11.00 dBFS | -10.79 dBFS | -21.80 dBFS |
| hihat (closed) | -5.49 dBFS | -5.44 | -16.00 dBFS | -16.03 dBFS | -34.46 dBFS |
| crash1 (hit) | -6.61 dBFS | +1.18 | -12.50 dBFS | -12.48 dBFS | -27.48 dBFS |
| ride (hit) | -11.23 dBFS | +1.45 | -15.00 dBFS | -15.05 dBFS | -34.30 dBFS |
| flat-ride (hit) | -9.16 dBFS | -0.88 | -15.01 dBFS | -14.99 dBFS | -35.71 dBFS |

Trims de articulação (gain_db, pico final vel127):
- kick: hit-snares-off -1.12 → -11.00
- snare: stickshot +0.29 → -16.50; off-center +0.08 → -11.50; rimshot -3.02 → -14.00; stickshot-alt +3.30 → -16.50; hand-muted -0.78 → -16.50; half-hand-muted +2.00 → -13.50; cross-stick +4.87 → -16.50; buzz +0.13 → -16.50; flam +1.63 → -11.50; roll +2.61 → -16.50; stickshot-snares-off +1.15 → -16.50; center-snares-off +1.91 → -10.50; off-center-snares-off +4.20 → -11.50; stickshot-alt-snares-off +4.23 → -16.50; hand-muted-snares-off +1.35 → -16.50; half-hand-muted-snares-off +5.75 → -13.50; cross-stick-snares-off +2.96 → -16.50; buzz-snares-off +2.97 → -16.50; flam-snares-off +3.66 → -11.50; roll-snares-off +3.83 → -16.50
- tom1: off-center +4.98 → -13.00
- floor: off-center +2.66 → -12.00; rimshot +0.49 → -14.50; cross-stick +4.18 → -17.00; hand-muted -2.91 → -17.00; half-hand-muted -2.57 → -14.00
- hihat: pedal +6.24 → -19.50; half-open +5.48 → -14.50; three-quarter-open +3.50 → -14.75; open -0.86 → -15.00; splash +10.76 → -24.00
- crash1: sizzle -1.04 → -13.50
- ride: bell +2.80 → -13.50
- flat-ride: crash +1.71 → -12.50

Pior caso somado (kick/hit vel127, snare/center vel127, crash1/hit vel127, hihat/open vel127, floor/center vel127, simultâneos, pior combo de RR entre 48 testados): antes (unity) **7.52 dBFS**, depois (calibrado) **-5.05 dBFS** (pico de amostra renderizado em Python somando os stems como o motor; true-peak não medido).

## Auto-conferência Tito/Severa (item a item)

- [Tito/completude] 43/43 articulações do kit mapeadas à mão (converter_jazz.py); 575 takes × 6 mics = 3.450 stems = 3.450/3.450 samples de kit da fonte usados exatamente 1 vez (0 não usados, 0 stems vazios); mapas SFZ idênticos entre os 6 mics (reconfirido região a região no conversor); alinhamento de frames perfeito nos 575 takes; flat-ride como peça alternável do ride; slots vazios tom2/tom3/crash2/splash/china/cowbell/tambourine declarados.
- [Severa/licença+autorização] CC0 1.0 reconfirmada no LICENSE baixado (texto completo CC0 1.0 Universal, sha256 a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499), sem divergência com o inventário §5; crédito de cortesia Versilian/Karoryfer/Austin McMahon no NOTICE/kit.json dos dois packs. A fonte foi sinalizada na verificação de risco de execução e a frente parou sem processar; Gabriel foi informado de que processar pode executar código e respondeu em 28/12/2026 18:30 -03: "Sim, autorizo Jazz e Vintage também" — retomada sob essa autorização, sem executar código/script da fonte (só leitura de áudio/SFZ/PDF com nossas ferramentas).
- [Tito/clipping] Pico solo vel127 depois da calibração entre −16,0 (hihat fechado) e −10,5 dBFS (caixa) nas articulações principais; pior caso somado vel127 (kick/hit+caixa/center+crash1/hit+hihat/open+surdo/center, pior combo entre 48 combos de RR) +7,52 dBFS antes (unity, 6 mics somando) → −5,05 dBFS depois, sem trim escondido e sem nenhum trim de articulação no teto [−6,+16].
- [Severa/caráter] Só gain_db (peça/articulação/stem), nenhum compressor/limiter/EQ/normalização por arquivo/resample/trim; 3.390 stems FLAC copiados bit a bit e 60 stems de roll WAV→FLAC lossless verificado por hash de PCM; dinâmica das camadas intacta (caixa center close: −34,9 dBFS na camada 1–3 → −1,2 na 124–127, progressão monotônica com variância natural da gravação wave); bleed preservado a −18 dB e recuperável; articulações suaves (stickshot/cross-stick/buzz/roll a −16,5, hihat splash a −24,0 dBFS) continuam suaves.
- [Tito/equilíbrio] RMS100 depois: kick −20,7, surdo −21,8, tom1 −23,4, caixa −25,1, crash −27,5, hihat fechado −34,5, ride −34,3, flat-ride −35,7 dBFS. Picos nos alvos do método, mas kick/surdo têm RMS100 quente (ressonância longa do kit de jazz + mid/room/vintage habilitados baixos na calibração, quando na fonte nascem desligados) — equilíbrio final é julgamento de ouvido de Gabriel/preset, nomeado nas ressalvas.

## Ressalvas / decisões para Gabriel

- Tamanho/RAM: pack completo 1.048,2 MB e RAM float32 3.291,5 MB se carregar tudo (sem bleed 894,2 MB / 2.694,5 MB; int16 1.645,7 / 1.347,2 MB) — é o kit mais pesado até aqui: 6 mics, 48 kHz e caudas longas (takes de até ~14,5 s). Extra (mid+vintage 379,2 MB) + room (250,7 MB) são 60% do pack; um recorte kick/snare/overhead (default da fonte) seria ~415,9 MB com bleed / ~262,5 MB sem bleed. Decisão de Gabriel/Zico: download por kit, stems extra/room opcionais ou streaming/lazy-load no motor — nada foi cortado na conversão.
- Mid/room/vintage nascem DESLIGADOS no Full Kit (set_cc107/109/111=0; default da fonte é kick+snare+overhead com bleed All). A calibração os habilita baixos (room −5, mid −8, vintage −12 dB de stem) p/ o pack soar como kit completo no motor; quem quiser o default da fonte baixa esses gain_db (ou os buses) — julgamento de ouvido de Gabriel.
- RMS100 de kick (−20,7) e surdo (−21,8) quente frente à caixa (−25,1) com picos nos alvos: ressonância do kit + mics de sala habilitados. Se soar boomy, o ajuste é gain_db de peça/preset, não normalização.
- Roll sem loop: os 5 takes são loops de 9,9–14,3 s convertidos p/ FLAC sem loop points; sustentar roll além disso pede loop no motor (pontos originais estão nos WAV da fonte) ou retrigger. Roll_end de release não entrou (reutiliza center).
- flat-ride sem slot/strip próprios (alternate_of ride): a troca de peça no motor precisa aceitar peça alternativa no slot ride — confirmar na integração (Zico), como kick-l/ride-l do Arena.
- True-peak não medido (só pico de amostra renderizado); margem de 5,05 dB no pior caso vel127 com tudo unity, antes de preset/master.
- Percussão embutida (1.408 arquivos) baixada e fora do pack: opção p/ Gabriel aprovar como peças avulsas; cowbell/tambourine dos slots seguem vazios neste kit.
