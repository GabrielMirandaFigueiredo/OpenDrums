# Conversão — Arena Kit (`packs/arena-kit`), 28/12/2026

Frente CIRO (Arena+Jazz), equipe OpenDrums liderada por Zico. Nada publicado/push. Nenhum código/script da fonte foi executado; só leitura de áudio/texto SFZ com nossas ferramentas.

## Fonte e licença

MuldjordKit v1.0 (Tama Superstar de Lars Muldjord, gravado em 2010), porte SFZ/FLAC de kinwie. O LICENSE baixado é o texto completo da Creative Commons Attribution 4.0 International e o README declara CC BY 4.0 com link — confere com o inventário §2, sem divergência. O README pede para não contatar os autores originais sobre esta versão SFZ (não é termo da licença); a atribuição CC-BY e a linha "Drum samples provided by DrumGizmo.org" vão no NOTICE/kit.json. Árvore da fonte sem .git: 347.324.280 bytes, 4.064 FLACs.

- Fonte: https://github.com/sfzinstruments/DrumGizmo.MuldjordKit (commit `fc165714974aa843125ce88597f341b31376e1d5`), clone shallow em `fontes/muldjordkit-sfz/`.
- Licença reconfirmada no arquivo baixado: **CC-BY-4.0**; cópia em `LICENSE.txt` do pack (e da variante).
- Atribuição: Arena Kit samples: MuldjordKit by Lars Muldjord / the DrumGizmo team, licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); SFZ port by kinwie. Source: https://github.com/sfzinstruments/DrumGizmo.MuldjordKit. Drum samples provided by DrumGizmo.org.
- Modificações: Reorganized into OpenDrums pack format; overhead and ambience mono pairs joined into stereo FLAC (lossless, verified); mono stems copied bit-exact except snare-bottom stems, whose phase was inverted as advised by the source wiki (lossless negation, verified). Trigger channel omitted (not a microphone). Known faulty samples 3-RideL (double hit) and 1-HihatOpen (empty) omitted. No normalization, EQ, compression, trimming or resampling applied.

## Mapeamento (manual)

17 pastas de articulação da fonte mapeadas à mão (conversao/kits/ciro/converter_arena.py): KdrumL/R, Snare, SnareRest, Tom1–Tom4, HihatClosed/Open, CrashL/R, RideL/R + bells, China. 16 canais: 11 close mono (kick L/R, snare top/bottom, tom1–4, hihat, ride L/R) + overhead L/R e ambiência L/R juntados em stems estéreo lossless + trigger excluído. Close = mic próprio da peça; os outros 10 close viram bleed; crash1/crash2/china não têm mic close na fonte (só overhead/room/bleed, nenhum mic inventado). kick-r ocupa o slot kick e ride-r o slot ride; kick-l e ride-l são peças alternativas trocáveis (alternate_of kick/ride, sem slot/strip próprios — strips são únicas). Tom4 é o surdo (slot floor). Snare-bottom com fase invertida em todos os takes (close da caixa e bleed nas outras peças), negado lossless e flag phase_inverted no kit.json.

| Peça | Articulação | Camadas vel | Takes (RR/camada) |
|---|---|---|---|
| kick-r | hit | 5 | 26 (1/2/6/9/8) |
| kick-l | hit | 5 | 25 (1/5/5/5/9) |
| snare | hit | 5 | 56 (9/10/14/16/7) |
| snare | rest | 4 | 7 (1/2/2/2) |
| tom1 | hit | 4 | 9 (2/2/2/3) |
| tom2 | hit | 4 | 10 (1/3/3/3) |
| tom3 | hit | 4 | 10 (2/2/3/3) |
| floor | hit | 4 | 11 (2/3/3/3) |
| hihat | closed | 5 | 22 (5/5/4/5/3) |
| hihat | open | 5 | 17 (2/4/2/5/4) |
| crash1 | hit | 4 | 9 (2/2/2/3) |
| crash2 | hit | 4 | 10 (2/3/3/2) |
| ride-r | hit | 4 | 9 (1/3/2/3) |
| ride-r | bell | 4 | 8 (2/2/2/2) |
| ride-l | hit | 4 | 10 (1/2/5/2) |
| ride-l | bell | 1 | 3 (3) |
| china | hit | 4 | 10 (2/2/3/3) |

Velocity/RR medidos do region SFZ: tambores/pratos com 4–5 camadas e RR variável por camada (caixa: 5 camadas, 7–16 takes por camada, 56 takes); RideLBell tem 1 camada 1–127 com 3 RR (como na fonte). Chimbal só fechado/aberto (sem pedal, sem meio-aberto na fonte).

## Exclusões e ausências registradas

- Canal Trigger (252 takes × 1 arquivo) excluído: sinal de trigger DDrum, não microfone.
- 3-RideL (golpe duplo, bug conhecido da wiki): excluído da camada 32–63, que ficou com 2 RR (hits 2 e 4) — nenhum substituto inventado.
- 1-HihatOpen (vazio): arquivos em disco têm só 6 frames; o próprio region da fonte já o omite (começa no hit 2). Não usado; camada 1–25 do chimbal aberto ficou com os hits 2–3.
- KdrumR hit 19 não existe em disco nem no region (a fonte pula do 18 para o 20) — registrado, nada a excluir.
- Arquivo solto Samples/CrashL/1-CrashL-AmbR.ana (texto de análise FLAC) ignorado, não é áudio.
- Sem articulação de pedal/meio-aberto de chimbal, sem splash/cowbell/tambourine na fonte.
- Slots vazios: splash, cowbell, tambourine.

## Tamanhos e RAM

- Pack completo: **333,024,652 bytes (333.0 MB)**; por role: bleed 184.0 MB, close 27.1 MB, overhead 55.3 MB, room 64.4 MB.
- Variante sem bleed (`packs/arena-kit-sem-bleed`, FLACs via hardlinks locais declarados, kit.json/manifest próprios): **147,370,989 bytes (147.4 MB)**.
- RAM se carregar tudo: float32 **1426.0 MB** com bleed / 460.9 MB sem bleed; int16 713.0 MB / 230.5 MB.
- Contagens: 13 peças, 17 articulações, 70 camadas, 252 takes, 3276 stems ({'bleed': 2486, 'close': 286, 'overhead': 252, 'room': 252}). SR 44100 Hz, bit depth [24] (nativos, sem resample).
- Escrita dos stems: {'flac-copy-bit-exact': 2520, 'phase-invert-lossless': 252, 'stereo-join-lossless': 504} (lossless verificado por hash de PCM onde houve junção/inversão/conversão).

## Validação

- `conversao/validar_pack.py packs/arena-kit` — VALIDAÇÃO OK (13 peças, 17 articulações, 70 camadas, 252 takes, 3.276 stems; RAM float32 1.426,0 MB).
- `conversao/validar_pack.py packs/arena-kit-sem-bleed` — VALIDAÇÃO OK (790 stems; RAM float32 460,9 MB).
- `conversao/kits/ciro/validar_extra.py` nos dois packs — OK: nenhum stem de trigger, overhead/room únicos por take, phase_inverted só nos 252 stems snare-bottom do pack completo (63 close na variante), gain_db em peça/articulação/stem.
- Stems: 2.520 cópias FLAC bit a bit, 504 junções estéreo lossless verificadas por hash de PCM, 252 inversões de fase lossless verificadas (negado exato).

## Calibração de ganhos (método do Studio)

Bleed a −18 dB, overhead/room a −5 dB; alvos de pico por família; trims de articulação com teto [−6, +16] dB; só `gain_db` no kit.json, áudio intocado. Referência: vel127, camada do topo, mediana dos takes, pan padrão, faders/master unity, soma como o motor soma. Valores máquina em `calibracao/arena-jazz/calibracao-arena-kit.json`, medição em `calibracao/arena-jazz/medicao-arena-kit.csv`.

| Peça (articulação principal) | Pico solo vel127 antes (unity) | gain_db peça | Pico depois | Pico depois sem bleed | RMS100 depois |
|---|---|---|---|---|---|
| kick-r (hit) | -1.29 dBFS | -7.20 | -11.00 dBFS | -11.02 dBFS | -24.24 dBFS |
| kick-l (hit) | -5.78 dBFS | -5.36 | -11.00 dBFS | -10.98 dBFS | -24.18 dBFS |
| snare (hit) | -0.02 dBFS | -8.02 | -10.50 dBFS | -10.56 dBFS | -23.99 dBFS |
| tom1 (hit) | -1.38 dBFS | -8.81 | -12.00 dBFS | -12.01 dBFS | -26.79 dBFS |
| tom2 (hit) | -4.05 dBFS | -4.41 | -11.75 dBFS | -11.76 dBFS | -23.86 dBFS |
| tom3 (hit) | -5.14 dBFS | -3.96 | -11.50 dBFS | -11.47 dBFS | -22.14 dBFS |
| floor (hit) | 0.92 dBFS | -7.42 | -11.00 dBFS | -11.01 dBFS | -23.81 dBFS |
| hihat (closed) | -11.55 dBFS | -4.26 | -16.00 dBFS | -16.00 dBFS | -32.78 dBFS |
| crash1 (hit) | -2.95 dBFS | -4.52 | -12.50 dBFS | -12.51 dBFS | -26.53 dBFS |
| crash2 (hit) | -7.22 dBFS | -1.22 | -13.50 dBFS | -13.52 dBFS | -26.24 dBFS |
| ride-r (hit) | -16.21 dBFS | +2.66 | -15.00 dBFS | -15.06 dBFS | -29.32 dBFS |
| ride-l (hit) | -15.88 dBFS | +2.05 | -15.00 dBFS | -15.00 dBFS | -29.23 dBFS |
| china (hit) | -3.69 dBFS | -4.25 | -13.00 dBFS | -13.02 dBFS | -26.45 dBFS |

Trims de articulação (gain_db, pico final vel127):
- snare: rest -0.77 → -16.50
- hihat: open +0.49 → -15.00
- ride-r: bell -6.00 → -7.75
- ride-l: bell -4.63 → -13.50

Avisos do solver:
- ride-r/bell: trim no teto -6.0 dB (final -7.75, alvo -13.5)

Pior caso somado (kick-r/hit vel127, snare/hit vel127, crash1/hit vel127, hihat/open vel127, floor/hit vel127, simultâneos, pior combo de RR entre 2016 testados): antes (unity) **6.05 dBFS**, depois (calibrado) **-3.00 dBFS** (pico de amostra renderizado em Python somando os stems como o motor; true-peak não medido).

## Auto-conferência Tito/Severa (item a item)

- [Tito/completude] 17/17 pastas da fonte mapeadas; 252 takes = 253 hits do region − 1 bug (3-RideL); 1-HihatOpen já fora do region e com 6 frames em disco; trigger fora; 2 bumbos e 2 rides presentes como peças (kick-r/ride-r nos slots, kick-l/ride-l alternáveis); china presente; slots vazios splash/cowbell/tambourine declarados.
- [Severa/licença] CC-BY 4.0 reconfirmada no LICENSE baixado (texto completo) e no README; LICENSE.txt + NOTICE.txt com atribuição, fonte, commit, modificações (fase do snare-bottom, trigger e bugs omitidos) e linha "Drum samples provided by DrumGizmo.org" nos dois packs.
- [Tito/clipping] Pico solo vel127 depois da calibração entre −16,0 (hihat fechado) e −10,5 dBFS (caixa) nas articulações principais; pior caso somado vel127 (kick-r+caixa+crash1+hihat aberto+surdo, pior combo entre 2.016 combos de RR) +6,05 dBFS antes → −3,00 dBFS depois, sem trim escondido.
- [Severa/caráter] Só gain_db (peça/articulação/stem), nenhum compressor/limiter/EQ/normalização por arquivo; dinâmica das camadas intacta; bleed preservado a −18 dB e recuperável; ride-r bell segue alto (−7,75 dBFS) pelo teto de trim −6 dB do método — caráter da fonte, não achatado à força.
- [Tito/equilíbrio] RMS100 depois: caixa −24,0, bumbos −24,2, surdo −23,8, tons −22,1 a −26,8, crashes/china −26,2 a −26,5, rides −29,3, hihat fechado −32,8 dBFS — hierarquia musical do Studio mantida (hihat/ride abaixo de bumbo/caixa).

## Ressalvas / decisões para Gabriel

- ride-r/bell: trim no teto −6 dB, pico final −7,75 dBFS (alvo −13,5). Se Gabriel quiser exceção ao teto só p/ esse bell, é um número no kit.json — decisão de ouvido dele.
- Chimbal sem pedal/meio-aberto e caixa sem rimshot nomeado na fonte (SnareRest key 37 tratado como "rest" com offset de sidestick); articulações que faltam entram por troca de peça de outros kits/bibliotecas.
- kick-l/ride-l sem slot/strip próprios (alternate_of): a troca de peça no motor precisa aceitar peça alternativa no slot kick/ride — confirmar na integração (Zico).
- True-peak não medido (só pico de amostra renderizado); margem de 3,0 dB no pior caso vel127 com tudo unity, antes de preset/master.
- Julgar de ouvido: equilíbrio kick-l × kick-r (igualados em pico, RMS100 quase igual) e o bell do ride direito.
