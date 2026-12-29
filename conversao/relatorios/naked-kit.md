# Naked Kit (Naked Drums) — conversão 28/12/2026

Fonte oficial `github.com/sfzinstruments/WilkinsonAudio.NakedDrums`, clone shallow em `fontes/naked-drums/`, commit `407732a548606ac715ad8f3fbac63d9f4df77c0d`. **Licença reconfirmada no download: CC-BY 4.0 (LICENSE/README da fonte; atribuição a Wilkinson Audio, SFZ por kinwie, no `NOTICE.txt` e no kit.json).** Nada publicado/push.

Sem sinal de risco nesta fonte. Nenhum código da fonte foi executado — só leitura de SFZ texto e áudio.

## Resultado

- `packs/naked-kit`: **1289181271 bytes (1289.2 MB)**, 16 peças, 26 articulações, 68 camadas, 680 takes, 3840 stems, 44100 Hz / [24] bits nativos, sem normalização/EQ/resample/trim.
- Por role: close 114.1 MB, extra 756.6 MB, overhead 277.0 MB, room 138.2 MB.
- `packs/naked-kit-sem-bleed`: **1289187457 bytes (1289.2 MB)** materializado, 3840 stems; localmente `audio/` são **hardlinks** para o pack principal (declarado; instalador materializa).
- RAM tudo carregado: float32 **3850.7 MB** com bleed, 3850.7 MB sem; int16 1925.3 MB com, 1925.3 MB sem.
- Slots vazios: cowbell, tambourine.
- Padding de silêncio: 946 stems (diferenças de 1 frame entre camadas, completados no fim p/ alinhamento, ataque intacto); stems vazios: 10 (direct do pedal de chimbal, silêncio na fonte).
- Validação: `validar_pack_vera.py` OK nos dois packs e `conversao/validar_pack.py` (compartilhado) OK no pack principal (manifest sha256, alinhamento, velocity 1–127, licença/atribuição).

## Mapeamento (manual)

Mapeamento manual peça × camada a partir de `Data/group/<peça>_<camada>.txt` (estrutura SFZ da fonte; nomes de arquivo são obfuscados e não foram usados como identidade de mic/peça). As 6 camadas de mic nomeadas: Direct (`role=close`; kick in+sub, caixa top1+top2+bottom, tons/chimbal/ride direct), Overheads (`role=overhead`), Close Room (`role=room`), Far Rooms, Mid-Side e China Wide OH (`role=extra` com bus nomeado; China Wide OH só nos pratos/chimbal/ride, como na fonte). Crash/splash/china sem mic direto na fonte — nenhum stem inventado, só OH/Close Room/Far/Mid-Side/China Wide. Mid-Side exposto como par estéreo da fonte, sem decodificar (escolha registrada no kit.json; decodificação/largura é controle do motor). Trims da fonte (master/articulação/velocity, ex.: direct chimbal −12, ride −9, OH bumbo +6, compensação de velocity das camadas baixas do bumbo) preservados em `source_trim_db` por stem e somados no `gain_db` calibrado.

**Divergência 10 RR × RR único resolvida medindo:** são **10 round-robins em tudo** (`seq_length=10`, seq_position 1–10 em `Data/region/v*.txt`), camadas de velocity 5 (bumbo/caixas), 3 (tons/chimbal/ride/crash edge/china), 2 (splash) e 1 (sidestick/pedal/bell/choke). O RR único era do download seletivo da demo. Duas caixas trocáveis (`snare1` no slot, `snare2` sem slot; sidestick na snare1): a fonte lista Ayotte 14×5 e Pearl 13×6,5 sem dizer qual é SNR1/SNR2, então diâmetro não foi inventado. Tons 10/12/13/14/16" (slots tom1=10, tom2=12, tom3=13, floor=16; 14" trocável). Modo variável de chimbal (CC4) e choke por poly-aftertouch/tecla duplicam os mesmos samples no SFZ — não duplicados no pack. Não há stems de bleed de mic direto na fonte (cada peça só no seu direct + camadas), então a variante `-sem-bleed` é idêntica em áudio, com hardlinks locais declarados. Stem direct do pedal de chimbal é silêncio na fonte nos 10 RR (pedal só aparece nas camadas OH/room/etc.) — preservado e registrado, não inventado.

| Peça | Articulações (camadas×RR) |
|---|---|
| kick | center (5×10) |
| snare1 | center (5×10); sidestick (1×10) |
| snare2 | center (5×10) |
| tom10 | center (3×10) |
| tom12 | center (3×10) |
| tom13 | center (3×10) |
| tom14 | center (3×10) |
| tom16 | center (3×10) |
| hihat | pedal (1×10); tightly-closed (3×10); closed (3×10); half-open (3×10); open (3×10) |
| ride | bow (3×10); bell (1×10) |
| crash1 | edge (3×10); bell (1×10); choke (1×10) |
| crash2 | edge (3×10); bell (1×10); choke (1×10) |
| splash1 | edge (2×10) |
| splash2 | edge (2×10) |
| china1 | edge (3×10) |
| china2 | edge (3×10) |

## Calibração de ganhos (método Studio)

Mapa de mic: {"close": 0.0, "close:snare-bottom": -5.0, "close:kick-sub": -3.0, "close:snare-top2": -3.0, "overhead": -6.0, "room": -9.0, "extra": -12.0, "extra:china-wide-oh": -12.0, "bleed": -18.0} dB; stems optional a −60 dB. Pico mediano da camada do topo (vel127) → alvo por peça; articulações com offset relativo e teto de trim [−6,+16] dB. Áudio intocado, só `gain_db` no `kit.json` + manifest atualizado (também na variante sem-bleed, gerada depois da calibração). Valores em `conversao/kits/vera/calibracao-naked-kit.json`.

| Peça | gain_db | pico solo vel127 antes (unity) → depois | RMS100 depois |
|---|---|---|---|
| kick (center) | -1.36 | -6.08 → -11.00 dBFS | -21.38 |
| snare1 (center) | -7.54 | 0.10 → -10.50 dBFS | -26.84 |
| snare2 (center) | -6.62 | 2.49 → -10.50 dBFS | -24.69 |
| tom10 (center) | -5.71 | -5.40 → -12.00 dBFS | -27.54 |
| tom12 (center) | -6.96 | -2.54 → -12.01 dBFS | -27.82 |
| tom13 (center) | -4.34 | -3.46 → -11.50 dBFS | -25.51 |
| tom14 (center) | -1.98 | -7.34 → -11.50 dBFS | -25.32 |
| tom16 (center) | -1.84 | -9.05 → -11.00 dBFS | -24.26 |
| hihat (closed) | +1.52 | -7.03 → -16.00 dBFS | -30.04 |
| ride (bow) | -3.24 | -2.83 → -14.99 dBFS | -34.63 |
| crash1 (edge) | +4.90 | -6.96 → -12.50 dBFS | -25.80 |
| crash2 (edge) | +5.05 | -7.75 → -13.49 dBFS | -27.14 |
| splash1 (edge) | +4.74 | -2.83 → -14.00 dBFS | -27.77 |
| splash2 (edge) | +2.13 | -5.63 → -14.00 dBFS | -28.31 |
| china1 (edge) | +4.80 | -5.78 → -13.00 dBFS | -27.51 |
| china2 (edge) | +2.77 | -4.49 → -13.00 dBFS | -27.55 |

Pior caso vel127 (kick/center+snare1/center+crash1/edge+hihat/open+tom16/center): antes pico 3.82 dBFS (3.87 dBTP aprox. 4×) → depois **-3.34 dBFS (-3.33 dBTP)**.

## Auto-conferência Tito/Severa

- **Tito (completude):** 16 peças/26 articulações conferidas contra `Data/group/*.txt`; **3.840/3.840 FLAC da fonte usados, 0 não usados**. 10 RR medidos em tudo, camadas 5/3/2/1 por articulação (divergência com a demo resolvida: RR único era do download seletivo). Duas caixas trocáveis, crash/splash/china sem direct sem stem inventado, slots vazios cowbell/tambourine nomeados, identidade SNR1/SNR2 (Ayotte × Pearl) não inventada.
- **Severa (licença/clipping/caráter):** CC-BY 4.0 reconfirmado no LICENSE/README baixados; atribuição Wilkinson Audio + SFZ kinwie no NOTICE/kit.json. Sem normalização/EQ/resample/trim (FLAC copiado bit a bit; padding só de 1 frame no fim em 946 stems). Clipping de unity (+3,82 dBFS no pior caso, caixa2 solo +2,49) resolvido só com ganhos incluindo trims da fonte; pior caso calibrado −3,33 dBTP aprox. Mid-Side exposto sem decodificar, registrado. RAM float32 de 3.850,7 MB com as 6 camadas é decisão de motor/instalador (streaming/int16 ou camadas sob demanda), registrada. Julgamento final de ouvido é de Gabriel.
