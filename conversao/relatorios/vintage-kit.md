# Vintage Kit (Gogodze Phu Vol II) — conversão 28/12/2026

**Autorização registrada:** a fonte foi sinalizada na verificação de risco de execução durante o download e o processamento parou; Gabriel foi informado de que processar pode executar código e autorizou explicitamente em 28/12/2026 18:30 -03 ("Sim, autorizo Jazz e Vintage também"). Conversão retomada e concluída sob essa autorização. Nada publicado/push.

Fonte oficial `github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii`, clone shallow em `fontes/gogodze-phu-vol-ii/`, commit `69a0274cdc39c99c3098cde1bc3789690de86d62`. **Licença reconfirmada no download: CC0 1.0 Universal** (release atual; `LICENSE` copiado para o pack, crédito Karoryfer de cortesia no NOTICE). Nenhum código da fonte executado — só leitura de SFZ texto e áudio.

## Resultado

- `packs/vintage-kit`: **80667373 bytes (80.7 MB)**, 6 peças, 13 articulações, 62 camadas, 243 takes, 1458 stems, 44100 Hz, bit depth [16, 24] (1 arquivo 24-bit entre 1.700 de 16-bit, preservado).
- Por role: close 28.0 MB (inclui extras window/retro) · overhead 21.5 MB · room/front 11.7 MB · bleed 18.3 MB.
- `packs/vintage-kit-sem-bleed`: **62063422 bytes (62.1 MB)** materializado, 1056 stems; localmente hardlinks (declarado). Sem bleed = sem kick_mic/snare_mic nas peças alheias (close próprio de bumbo/caixa permanece).
- RAM: float32 **732.1 MB** com bleed, 548.0 MB sem; int16 366.1 / 274.0 MB.
- Slots vazios: tom3, crash1, crash2, ride, splash, china, cowbell, tambourine (fonte sem crash/ride próprios). Tamanhos de casco não informados na fonte: `diameter_in` null.
- Padding de silêncio em 3 stems (2 canais overhead divergentes side×oh e 1 retro curto; detalhe no JSON), nunca truncado. **Todos os 1.701 samples usados, 0 não usados.**
- Validação `validar_pack_dora.py` OK nos dois packs.

## Mapeamento — 7 mics nomeados

Em toda peça: `kick_mic` e `snare_mic` (close na própria peça, bleed nas demais), `side_mic`+`oh_mic` como par overhead estéreo (L=side, R=oh, pan do Kit.sfz; junção lossless), `front_mic` como room, `wndw_mic` (window) e `retro_mic` como extras **optional a −60 dB** (fora do mix padrão cc105=80 da fonte; não somam por padrão, recuperáveis). Processamento do SFZ (mic-mix/fidelity offsets e delays, transpose thud/fat/trash, envelopes) não baked. Caixa centro/borda/sidestick (keys 38/40/37), 3 tons bem abafados, chimbal 5 aberturas + pedal.

| Peça | Articulações (camadas×RR) |
|---|---|
| kick | hit (6×4) |
| snare | center (6×4); edge (5×4); sidestick (4×4) |
| tom-high | hit (5×4) |
| tom-mid | hit (5×4) |
| tom-low | hit (5×4) |
| hihat | tightly-closed (6×4); closed (4×4); loosely-closed (4×4); half-open (4×4); open (5×3); pedal (3×4) |

## Crash/ride emprestados — PROPOSTA para Gabriel julgar (nada embutido)

- **Principal: crash 16" + ride 20" do Unruly Kit** (baqueta, edge/bow e bow/bell/edge, close+overhead, CC0 igual à fonte, já aprovado; tamanhos menores e caráter sujo combinam com o kit morto anos 70).
- Alternativa: sizzle crash 17" + sizzle ride 19" do Rusty Kit (mais vintage, sizzle pode brigar com o seco).
- Alternativa 2: crash/ride de vassourinha do Swirly/Brushes Kit (muda o caráter).
Em qualquer escolha: metadado de origem próprio e mix lo-fi de preset p/ casar com os 7 mics.

## Calibração de ganhos (método Studio)

Mapa de mic: close 0 · overhead −5 · room/front −5 · bleed −18 · optional −60 dB. Áudio intocado. Valores em `conversao/kits/dora/calibracao-vintage-kit.json`.

| Peça | gain_db | pico vel127 antes (unity) → depois | RMS100 depois |
|---|---|---|---|
| kick (hit) | -10.18 | 2.23 → -11.00 dBFS | -23.37 |
| snare (center) | -5.33 | -3.37 → -10.50 dBFS | -25.48 |
| tom-high (hit) | -2.14 | -4.52 → -12.00 dBFS | -31.51 |
| tom-mid (hit) | -1.52 | -5.29 → -12.00 dBFS | -29.47 |
| tom-low (hit) | -1.32 | -4.78 → -11.00 dBFS | -24.18 |
| hihat (closed) | +9.02 | -20.05 → -16.00 dBFS | -34.29 |

Pior caso vel127 (kick/hit+snare/center+hihat/open+tom-low/hit): antes 6.02 dBFS → depois **-3.75 dBFS (-3.66 dBTP aprox. 4×)**. Chimbal nasceu muito baixo na fonte (−20,05 dBFS unity) e subiu +9,02 dB de peça — caráter lo-fi preservado nos stems.

## Auto-conferência Tito/Severa

- **Tito:** 6 peças/13 articulações, 1.701/1.701 samples, 7 mics em todo take conferidos; slots vazios nomeados; proposta de pratos registrada sem embutir.
- **Severa:** CC0 reconfirmado e guardado; autorização de Gabriel registrada acima e no `kit.json`; sem normalização/EQ/resample/trim (WAV→FLAC lossless verificado por PCM, inclusive o arquivo 24-bit); clipping unity (+6,02 pior caso) resolvido só com ganhos.
