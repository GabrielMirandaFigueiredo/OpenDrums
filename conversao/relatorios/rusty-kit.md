# Rusty Kit (Big Rusty Drums) — conversão 28/12/2026

Fonte oficial `github.com/sfzinstruments/karoryfer.big-rusty-drums`, clone shallow em `fontes/big-rusty-drums/`, commit `f07ce00df34a46b6b08375be56fe116cf15782bc`. **Licença reconfirmada no download: CC0 1.0 Universal** (`LICENSE` da fonte copiado para `LICENSE.txt` do pack; crédito Karoryfer de cortesia no `NOTICE.txt`). Nenhum código da fonte executado — só leitura de SFZ texto e áudio. Nada publicado/push.

## Resultado

- `packs/rusty-kit`: **660120727 bytes (660.1 MB)**, 13 peças, 104 articulações, 469 camadas, 1845 takes, 4466 stems, 44100 Hz / [16] bits nativos.
- Por role: close 233.5 MB · overhead 402.6 MB · bleed 20.6 MB. Bleed = mic da caixa (`sn`) em bumbo/tons (único bleed da fonte; sem room na fonte, nenhum mic inventado).
- `packs/rusty-kit-sem-bleed`: **639251882 bytes (639.3 MB)** materializado, 4066 stems; localmente `audio/` são **hardlinks** para o pack principal (declarado; instalador materializa).
- RAM tudo carregado: float32 **4974.3 MB** com bleed, 4816.8 MB sem; int16 2487.2 MB com, 2408.4 MB sem. Alto pelas caudas longas (ride mallet 20,7 s) e overhead estéreo em todo take — streaming/int16 é decisão de motor/instalador, registrada.
- Slots vazios: splash, cowbell, tambourine. Crash sizzle ocupa crash2; ride sizzle e stack são peças extras sem slot (trocáveis).
- Padding de silêncio: 0 stems; stems vazios: 0. **Todos os 4.466 samples da fonte usados, 0 não usados.**
- Validação: `conversao/kits/dora/validar_pack_dora.py` OK nos dois packs (equivalente ao `validar_pack.py` sem enfraquecer: conjunto exato de stems declarado por articulação em vez de exigir room que a fonte não tem; manifest sha256, alinhamento, velocity 1–127, licença/atribuição).

## Mapeamento (manual, folha SFZ por mic)

Baqueta/vassourinha/maço como articulações da mesma peça. Tamanhos reais do inventário §3 nos metadados (bumbo 24×18, caixa 14×8, tons 14×14/15×15/18×16/22×16, chimbal 14, crash 17, sizzle crash 17, ride 22, sizzle ride 19, china 18; stack 21+16+14 em `stack_components_in`, `diameter_in` null). Stir/flutter: base e topo como articulações separadas (`brush-stir-long/-top`, `-short/-top`, `brush-flutter`; no SFZ o topo entra atrasado, vel≥40, sobre a base — motor sobrepõe, sem mixar nem duplicar sample; base do flutter no SFZ é o stir-short). Caixa com tom de concerto RMIF 13" (`tall-*`) e com tamborine (`prep-*`) preservadas. Chimbal ponta 6 aberturas, shank 4, brushes 6, pedal/chik/splash/ruídos. Stack e sizzles/china como pratos extras. Camadas de processamento do SFZ (transpose punch/snap/epic, envelopes, níveis CC) não foram baked no áudio. Folhas `k_rc_sn/k_sc_sn/k_tc_sn` da fonte apontam para samples inexistentes e não são usadas pelos maps — clicks do bumbo ficam close+overhead.

| Peça | Articulações (camadas×RR) |
|---|---|
| kick | hit (14×4); hit-open (6×4); rim-click (5×4); shell-click (4×4); tomholder-click (3×4); pedal-hit (1×4); pedal-return (1×4) |
| snare | center (10×4); edge (7×4); rimshot (6×4); sidestick (4×4); rim-click (6×4); shell-click (4×4); tall-center (6×4); tall-sidestick (5×4); tall-rimshot (5×4); prep-center (7×4); prep-rimshot (7×4); brush-center (8×4); brush-dig (5×4); brush-release (1×4); brush-stir-long (1×4); brush-stir-long-top (1×4); brush-stir-short (1×4); brush-stir-short-top (1×4); brush-flutter (1×4); mallet-center (8×4) |
| tom14 | hit (6×4); brush (5×4); mallet (7×4); rim-click (5×4); shell-click (4×4) |
| tom15 | hit (7×4); brush (5×4); mallet (7×4); rim-click (4×4); shell-click (4×4) |
| tom18 | hit (8×4); brush (5×4); mallet (7×4); rim-click (4×4); shell-click (4×4); brush-dig (4×4); brush-release (1×4); brush-stir-long (1×4); brush-stir-long-top (1×4); brush-stir-short (1×4); brush-stir-short-top (1×4); brush-flutter (1×4) |
| tom22 | hit (7×4); brush (5×4); mallet (7×4); rim-click (4×4); shell-click (4×4) |
| hihat | tightly-closed (8×4); closed (6×4); loosely-closed (6×4); quarter-open (4×4); half-open (4×4); open (6×4); shank-tightly-closed (9×4); shank-closed (4×4); shank-loosely-closed (5×4); shank-quarter-open (4×4); brush-tightly-closed (5×4); brush-closed (5×4); brush-loosely-closed (5×4); brush-quarter-open (4×4); brush-half-open (4×4); brush-open (4×4); pedal (5×4); pedal-splash (4×4); pedal-hit (1×4); pedal-return (1×4); return (1×4); shaft-hit (5×4) |
| crash17 | hit (5×4); brush (4×4); mallet (4×4); choke (1×4) |
| crash-sizzle17 | hit (6×4); bow (7×3); bell (5×4); brush (4×4); mallet (4×4); choke (1×4) |
| ride22 | bow (10×3); bell (4×4); edge (4×4); brush (4×4); mallet (4×4); choke (1×4) |
| ride-sizzle19 | bow (10×3); bell (4×4); edge (4×4); brush (4×4); mallet (4×3); choke (1×4) |
| china18 | hit (5×4); brush (4×4); mallet (5×4); choke (1×4) |
| stack | middle (6×4); edge (6×4) |

## Calibração de ganhos (método Studio)

Mapa de mic: close 0 · snare-bottom −5 · overhead −5 · bleed −18 dB. Pico mediano da camada do topo (vel127) → alvo por peça; articulações com offset relativo e teto de trim [−6,+16] dB. Áudio intocado, só `gain_db` no `kit.json` + manifest atualizado. Valores em `conversao/kits/dora/calibracao-rusty-kit.json`.

| Peça | gain_db | pico solo vel127 antes (unity) → depois | RMS100 depois |
|---|---|---|---|
| kick (hit) | -11.24 | 3.84 → -11.00 dBFS | -24.87 |
| snare (center) | -5.10 | -3.05 → -10.50 dBFS | -24.76 |
| tom14 (hit) | -5.38 | -3.42 → -12.00 dBFS | -24.11 |
| tom15 (hit) | -5.43 | -1.91 → -12.00 dBFS | -22.28 |
| tom18 (hit) | -7.66 | -3.25 → -11.50 dBFS | -22.41 |
| tom22 (hit) | -6.86 | -3.98 → -11.00 dBFS | -24.20 |
| hihat (closed) | -9.42 | -2.17 → -16.00 dBFS | -38.40 |
| crash17 (hit) | -5.81 | -6.27 → -12.50 dBFS | -34.17 |
| crash-sizzle17 (hit) | -4.30 | -8.64 → -13.50 dBFS | -26.70 |
| ride22 (bow) | -9.82 | -1.66 → -15.00 dBFS | -36.45 |
| ride-sizzle19 (bow) | -9.66 | -5.34 → -15.00 dBFS | -34.29 |
| china18 (hit) | -6.09 | -6.91 → -13.00 dBFS | -29.29 |
| stack (middle) | -6.74 | -5.56 → -13.00 dBFS | -26.22 |

Pior caso vel127 (kick/hit+snare/center+crash17/hit+hihat/open+tom22/hit): antes pico 4.54 dBFS (4.63 dBTP aprox. 4×) → depois **-8.13 dBFS (-8.12 dBTP)**. Nenhuma articulação acima de −6 dBFS no pico final mediano.

## Auto-conferência Tito/Severa

- **Tito (completude):** 13 peças/104 articulações conferidas folha a folha contra `Programs/mappings/*_map*.sfz`; 4.466/4.466 samples usados; camadas/RR medidos no SFZ (kick 14 camadas, caixa centro 10, ride bow 10×3 RR etc.), não inferidos. Slots vazios e peças sem slot nomeados.
- **Severa (licença/clipping/caráter):** CC0 reconfirmado no LICENSE baixado e guardado no pack; sem normalização/EQ/resample/trim (FLAC copiado bit a bit, WAV stir/flutter → FLAC lossless verificado por PCM); clipping de unity (+4,54 dBFS no pior caso, bumbo solo +3,84) resolvido só com ganhos; trims no teto registrados no JSON (ex.: brush-release/stir-long +16, ainda suaves por desenho; clicks/mallet de tom −6). RMS100 de pratos/chimbal abaixo dos tambores é caráter de pico da fonte, não achatamento — julgamento final de ouvido é de Gabriel.
