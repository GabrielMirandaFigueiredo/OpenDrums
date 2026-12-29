# Brushes Kit (Swirly Drums) — conversão 28/12/2026

Fonte oficial `github.com/sfzinstruments/karoryfer.swirly-drums`, clone shallow em `fontes/swirly-drums/`, commit `c40dafe0011cb2e54c0c220ff0fa308a11fc60f5`. **Licença reconfirmada no download: CC0 1.0 (arquivo `license` da fonte, copiado para `LICENSE.txt` do pack; crédito Karoryfer de cortesia no `NOTICE.txt`).** Nada publicado/push.

Gabriel foi informado de que a fonte Swirly foi sinalizada na verificação de risco de execução e de que processar pode executar código mesmo parecendo áudio/texto; ele respondeu em 28/12/2026 18:06 -03: "Sim, autorizo processar mesmo assim". Registrado aqui conforme pedido. Nenhum código da fonte foi executado — só leitura de SFZ texto e áudio (WAV→FLAC lossless verificado por PCM).

## Resultado

- `packs/brushes-kit`: **515652813 bytes (515.7 MB)**, 15 peças, 34 articulações, 294 camadas, 1178 takes, 4100 stems, 44100 Hz / [16] bits nativos, sem normalização/EQ/resample/trim.
- Por role: close 98.3 MB, extra 246.2 MB, room 167.7 MB.
- `packs/brushes-kit-sem-bleed`: **515659502 bytes (515.7 MB)** materializado, 4100 stems; localmente `audio/` são **hardlinks** para o pack principal (declarado; instalador materializa).
- RAM tudo carregado: float32 **3622.9 MB** com bleed, 3622.9 MB sem; int16 1811.4 MB com, 1811.4 MB sem.
- Slots vazios: cowbell, tambourine.
- Padding de silêncio: 2892 stems (completados no fim p/ alinhamento, ataque intacto, registrado por stem); stems vazios: 0.
- Validação: `validar_pack_vera.py` OK nos dois packs (manifest sha256, alinhamento, velocity 1–127, licença/atribuição, optional a −60 dB). RAM só com stems default (dry): float32 750,4 MB; os 3.622,9 MB são com wet+wetter opcionais carregados e padding de alinhamento.

## Mapeamento (manual)

Mapeamento manual folha a folha (`Programs/mappings/*.sfz`, `wet/`, `wetter/`). Dry = base close; wet = room opcional nomeado (`role=room`, primeiro mic; mic extra de wet = `role=extra bus=room`); wetter = `role=extra bus=room-wetter` opcional. Wet/wetter não somam por padrão (`optional=true`, `default_enabled=false`, gain −60 dB na calibração) — sem duplicar ambiência com o reverb de sala. Fonte não tem overhead nem bleed: nenhum mic inventado; layout declarado `close+room-optional` e validação pela `validar_pack_vera.py` (equivalente à compartilhada sem enfraquecer; a compartilhada exige overhead+room em todo take, que a fonte não tem — precedente Rusty). Variante `-sem-bleed` é idêntica em áudio (não há stems bleed na fonte; wet/wetter são camadas de sala, não bleed, e ficam), com `audio/` em hardlinks locais declarados.

Stir/flutter como articulações próprias: stir-slow (dl1), stir-fast (dl2), camadas superiores stir-slow-top (dl3) e stir-fast-top (dl4, vel≥40 no SFZ, normalizadas p/ 1–127 da articulação; motor sobrepõe à base, sem mixar). Flutter-slow/-fast trazem só os samples de flutter; a base stir (dl1/dl2) do SFZ não é duplicada (`base_articulation` nos metadados). Os samples de flutter são os mesmos nas duas articulações na fonte — repetidos como takes das duas, declarado. Tons 8/10/12/13/16" (slots tom1=10, tom2=12, tom3=13, floor=16; 8" trocável sem slot). Crash quebrado ocupa crash2 e splash rachado é peça de efeito trocável sem slot. Cajón entra como peça kick trocável (`kick-cajon`, rear+front), sem slot. Percussão brushes (cowbell, djembe, bongôs agudo/grave, darbouka) registrada em `percussion_registered` no kit.json com camadas/RR medidos, sem duplicar áudio no pack de bateria. Kick hit-buzz (buzz simpático da caixa) e ruídos de pedal/dig-release como articulações próprias. Envelopes/curvas/CC do SFZ não foram baked no áudio.

| Peça | Articulações (camadas×RR) |
|---|---|
| kick | hit (22×4); hit-buzz (11×4); pedal-noise (1×4) |
| kick-cajon | hit (13×4) |
| snare | center (12×4); edge (10×4); dig (6×4); dig-release (1×6); stir-slow (1×4); stir-slow-top (1×4); stir-fast (1×4); stir-fast-top (1×4); flutter-slow (1×4); flutter-fast (1×4) |
| tom8 | hit (9×4) |
| tom10 | hit (10×4) |
| tom12 | hit (10×4) |
| tom13 | hit (12×4) |
| tom16 | hit (12×4) |
| hihat | tightly-closed (15×4); closed (12×4); loosely-closed (11×4); quarter-open (10×4); half-open (9×4); open (14×4); pedal (6×4); pedal-splash (6×4); pedal-noise (1×4) |
| crash | hit (12×4) |
| crash-broken | hit (12×4) |
| ride | hit (15×4) |
| splash | hit (12×4) |
| splash-broken | hit (12×4) |
| china | hit (12×4) |

## Calibração de ganhos (método Studio)

Mapa de mic: {"close": 0.0, "close:snare-bottom-dry": -3.0, "close:kick-beater-dry": -5.0, "close:cajon-front-dry": -10.0, "room": -5.0, "extra": -5.0, "overhead": -5.0, "bleed": -18.0} dB; stems optional a −60 dB. Pico mediano da camada do topo (vel127) → alvo por peça; articulações com offset relativo e teto de trim [−6,+16] dB. Áudio intocado, só `gain_db` no `kit.json` + manifest atualizado (também na variante sem-bleed, gerada depois da calibração). Valores em `conversao/kits/vera/calibracao-brushes-kit.json`.

| Peça | gain_db | pico solo vel127 antes (unity) → depois | RMS100 depois |
|---|---|---|---|
| kick (hit) | -7.10 | -0.58 → -11.00 dBFS | -23.10 |
| kick-cajon (hit) | -5.98 | -3.94 → -11.00 dBFS | -22.13 |
| snare (center) | -6.00 | -3.37 → -10.50 dBFS | -25.71 |
| tom8 (hit) | +6.00 | -18.50 → -12.50 dBFS | -29.57 |
| tom10 (hit) | +4.91 | -16.91 → -12.00 dBFS | -27.59 |
| tom12 (hit) | +6.78 | -18.78 → -12.00 dBFS | -27.03 |
| tom13 (hit) | +8.24 | -19.74 → -11.50 dBFS | -26.19 |
| tom16 (hit) | +5.64 | -16.64 → -11.00 dBFS | -26.34 |
| hihat (closed) | -6.53 | -9.47 → -16.00 dBFS | -30.81 |
| crash (hit) | +6.81 | -19.31 → -12.50 dBFS | -28.84 |
| crash-broken (hit) | +0.32 | -13.82 → -13.50 dBFS | -28.63 |
| ride (hit) | -0.30 | -14.70 → -15.00 dBFS | -31.84 |
| splash (hit) | +6.83 | -20.83 → -14.00 dBFS | -29.08 |
| splash-broken (hit) | +4.47 | -18.97 → -14.50 dBFS | -31.09 |
| china (hit) | +6.43 | -19.43 → -13.00 dBFS | -27.34 |

Pior caso vel127 (kick/hit+snare/center+crash/hit+hihat/open+tom16/hit): antes pico 4.16 dBFS (4.27 dBTP aprox. 4×) → depois **-2.44 dBFS (-2.35 dBTP)**.

## Auto-conferência Tito/Severa

- **Tito (completude):** 15 peças/34 articulações conferidas folha a folha; camadas/RR medidos no SFZ (kick 22 camadas, caixa centro 12, chimbal tight 15/open 14, tudo ×4 RR, dig-release ×6). WAV da fonte: 4.796 total, 4.076 usados, 636 de percussão brushes registrados sem duplicar, 84 não referenciados por nenhum SFZ da fonte (hat_foot vl7–9, footsplash vl7, snare_dig vl10, pedal_down, nas 3 versões) — não inventei camada para eles. Wet/wetter de kick-beater e cajon-front não existem na fonte (só reso/rear), registrado em `optional_layers_missing_in_source`. Slots vazios cowbell/tambourine nomeados.
- **Severa (licença/clipping/caráter):** CC0 1.0 reconfirmado no arquivo `license` baixado e guardado no pack; autorização de Gabriel de 28/12 18:06 -03 registrada acima, nenhum código da fonte executado. Sem normalização/EQ/resample/trim (WAV→FLAC lossless verificado por PCM; padding de silêncio só no fim, 2.892 stems, porque wet é mais longo que dry). Clipping de unity (+4,16 dBFS no pior caso) resolvido só com ganhos; pior caso calibrado −2,35 dBTP aprox. RMS100 de pratos/chimbal abaixo dos tambores é caráter brush da fonte. Julgamento final de ouvido é de Gabriel.
