# Extreme Kit (Aasimonster2) — relatório de conversão (Luzia, 28/12/2026)

## Fonte e licença
- Zip oficial `aasimonster2_1.zip` via `drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip` (caminho do manifest da demo; a wiki `kits:the_aasimonster` não abriu no fetch em 28/12, como no inventário §8). Download resumível em 4 ranges paralelos (conexão única ~20 MB/min).
- Tamanho do zip: 2416291882 bytes. **Licença CC-BY 4.0 reconfirmada no README.md dentro do zip** ("distributed under the Creative Commons Attribution 4.0 International license"), copiado verbatim p/ LICENSE.txt.
- Atribuição no NOTICE: Extreme Kit samples: The Aasimonster by the DrumGizmo team (kit of DIE / Execution Room; kit setup and sampling by Deva; edited and prepared by Chaot4 and Deva; bleed control by Henry Jarvinen), licensed CC BY 4.0. Drum samples provided by DrumGizmo.org.

## Mapeamento (manual, inventário §8)
- **Excluídos**: canal Alesis/DM5 (sample "Speed Metal" de terceiro) e Snare trigger (DDrum) — não são microfones.
- 2 bumbos alternáveis: kick-r no slot kick, kick-l peça extra sem slot. Chinas 18" (slot china), 10"/8" Stagg e Zilbel extras sem slot. Crash stop = articulação stop (choke).
- Lista oficial omite caixa/chimbal — extraídos do XML: snare hit/off-center/rimshot, hihat closed-1/2/3 + open (fonte não nomeia closed1/2/3; openness é proposta registrada, não dado da fonte). Ride hit/bell-1/bell-2.
- Camadas método Otto (wave): camada por sample ordenado por `power`, fronteira 127·sqrt(power/power_max), colapso vira RR. Sem redução de camadas/RR.
- Sem normalização/EQ/resample/trim; SR nativo. Fonte WAV float32 -> FLAC 24-bit (só quantização; pico global sem DM5/trigger = 0,99999988 <= 0 dBFS, sem clipping; stems verificados contra a fonte com tolerância de 1 LSB de 24 bits, canal a canal).

## Números medidos
- Peças 15 · articulações 24 · camadas 509 · takes 536 · stems 6432
- SR 44100 Hz · bit depth [24]
- Pack com bleed: **884.0 MB** · sem bleed: **318.5 MB** (bleed 565.5 MB, overhead 133.0 MB, room 131.2 MB, close 50.0 MB)
- RAM float32: 2781.5 MB com bleed · 940.3 MB sem bleed · int16 1390.7 MB com bleed
- Tempo de conversão: 898 s (jobs=2)
- Variante `packs/extreme-kit-sem-bleed` com hardlinks declarados (mesmo inode dos stems não-bleed; kit.json próprio).

## Camadas por instrumento (power)
| instrumento | samples | camadas | RR/camada (máx) |
|---|---|---|---|
| china_10_inch | 21 | 21 | 1 |
| china_18_inch | 20 | 20 | 1 |
| china_8_inch | 19 | 19 | 1 |
| crash1 | 19 | 19 | 1 |
| crash1_stop | 3 | 3 | 1 |
| crash2 | 19 | 19 | 1 |
| crash2_stop | 3 | 3 | 1 |
| hihat_closed1 | 20 | 20 | 1 |
| hihat_closed2 | 20 | 20 | 1 |
| hihat_closed3 | 21 | 21 | 1 |
| hihat_open | 23 | 23 | 1 |
| kick_l | 30 | 29 | 2 |
| kick_r | 24 | 23 | 2 |
| ride | 19 | 18 | 2 |
| ride_bell1 | 15 | 15 | 1 |
| ride_bell2 | 16 | 16 | 1 |
| snare_off_center | 23 | 23 | 1 |
| snare_on_center | 93 | 71 | 3 |
| snare_rim_shot | 33 | 31 | 2 |
| tom_1 | 22 | 22 | 1 |
| tom_2 | 23 | 23 | 1 |
| tom_3 | 24 | 24 | 1 |
| tom_4 | 23 | 23 | 1 |
| zilbel | 3 | 3 | 1 |

## Auditoria de golpes duplos (ambiência/bumbo)
- Candidatos por onset (2º pico de envelope ≥40% do 1º após 30 ms, com vale): 127 stems close/room no total; 75 em room/kick-close. Candidato ≠ veredito — lista completa em relatorio-conversao.json (`onset_audit_candidates`) p/ conferência de ouvido. Nenhum sample excluído por isso (nota da fonte registrada).
  - `audio/kick-r-hit-v001-022-t01-close-kick-r.flac` 2º pico 34.9 ms, razão 0.43
  - `audio/kick-r-hit-v001-022-t01-room.flac` 2º pico 54.9 ms, razão 0.488
  - `audio/kick-r-hit-v080-089-t01-room.flac` 2º pico 74.8 ms, razão 0.424
  - `audio/kick-r-hit-v090-096-t01-room.flac` 2º pico 74.8 ms, razão 0.427
  - `audio/tom1-hit-v033-040-t01-room.flac` 2º pico 104.8 ms, razão 0.974
  - `audio/tom1-hit-v051-053-t01-room.flac` 2º pico 69.8 ms, razão 0.595
  - `audio/tom1-hit-v054-056-t01-room.flac` 2º pico 69.8 ms, razão 0.691
  - `audio/tom1-hit-v057-061-t01-room.flac` 2º pico 59.9 ms, razão 0.674
  - `audio/tom1-hit-v062-067-t01-room.flac` 2º pico 69.8 ms, razão 0.66
  - `audio/tom1-hit-v068-075-t01-room.flac` 2º pico 74.8 ms, razão 0.626
  - `audio/tom2-hit-v016-020-t01-room.flac` 2º pico 29.9 ms, razão 0.989
  - `audio/tom2-hit-v021-025-t01-room.flac` 2º pico 64.9 ms, razão 0.887
  - `audio/tom2-hit-v026-029-t01-room.flac` 2º pico 15.0 ms, razão 0.956
  - `audio/tom2-hit-v030-031-t01-room.flac` 2º pico 64.9 ms, razão 0.907
  - `audio/tom2-hit-v062-068-t01-room.flac` 2º pico 194.6 ms, razão 0.445

## Calibração de ganhos (método Studio, áudio intocado)
| peça | gain dB | pico topo antes (mapa mic) | depois | RMS100 depois |
|---|---|---|---|---|
| kick-r | -5.49 | -5.51 | -11.00 | -24.23 |
| snare | -4.50 | -6.00 | -10.50 | -24.44 |
| tom1 | -7.63 | -4.37 | -12.00 | -26.53 |
| tom2 | -4.19 | -7.31 | -11.50 | -23.39 |
| tom3 | -7.03 | -4.47 | -11.50 | -22.60 |
| floor | -3.69 | -7.31 | -11.00 | -23.29 |
| hihat | -8.96 | -7.04 | -16.00 | -31.00 |
| crash1 | -5.03 | -7.47 | -12.50 | -27.17 |
| crash2 | -2.42 | -11.08 | -13.50 | -26.19 |
| ride | -0.74 | -14.26 | -15.00 | -34.53 |
| china-18 | +2.23 | -15.23 | -13.00 | -28.53 |
| kick-l | -3.76 | -7.24 | -11.00 | -22.50 |
| china-10 | +0.22 | -13.72 | -13.50 | -25.94 |
| china-8 | +3.66 | -17.16 | -13.50 | -27.44 |
| zilbel | +3.00 | -16.50 | -13.50 | -28.28 |
- Pior caso vel127 (kick-r/hit, snare/hit, crash1/hit, hihat/open, floor/hit): unity 3.25 dBFS → calibrado **-3.97 dBFS**.
- Mapa de mic: overhead/room −5, bleed −18, snare-bottom −5, close 0; trim de articulação com teto [−6,+16] dB; gain de peça com teto [−12,+12] dB. Detalhe em `conversao/kits/luzia/extreme-calibracao.json`.

## Validação
```
pack: /home/hatch/workspace/opendrums/packs/extreme-kit
contagens contadas: {'pieces': 15, 'articulations': 24, 'layers': 509, 'takes': 536, 'stems': 6432}
RAM float32 (todos os stems): 2781.5 MB
VALIDAÇÃO OK — estrutura, JSON, FLACs, alinhamento e sha256 conferem.
pack: /home/hatch/workspace/opendrums/packs/extreme-kit-sem-bleed
contagens contadas: {'pieces': 15, 'articulations': 24, 'layers': 509, 'takes': 536, 'stems': 1650}
RAM float32 (todos os stems): 940.3 MB
VALIDAÇÃO OK — estrutura, JSON, FLACs, alinhamento e sha256 conferem.
```

## Auto-conferência Tito/Severa
- Tito: contagens/tamanhos/RAM medidos do pack real; camadas por instrumento na tabela; nenhum mic inventado (crash/china/zilbel sem close na fonte seguem sem close).
- Severa: CC-BY confirmado no zip e atribuição no NOTICE; DM5/trigger excluídos; modificações descritas no NOTICE; nada publicado/push; nenhum código da fonte executado.
