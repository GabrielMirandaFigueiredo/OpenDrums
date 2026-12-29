# OpenDrums — render e medição de todos os presets (66 + 8 percussão)

28/12/2026 · Tito (picos/gate) + Severa (dinâmica/balanço) · **nada publicado/push** · esquema **6 presets/kit = 66 + 8 de percussão segue PROPOSTA não aprovada por Gabriel** — rótulo mantido em todos os JSONs (`status: PROPOSTA-nao-aprovada-por-Gabriel`).

## Veredito

- **74/74 presets renderizados com áudio real dos packs convertidos** (11 kits + percussão + Frankensnare/Hat With The Phat nas trocas; sem proxy de peça). Gate + estresse + demo medidos true-peak 4× Catmull-Rom (o `measure` do motor).
- **21 presets clipavam ou passavam do portão** no desenho original e foram corrigidos com trim linear no master do preset (sem limiter escondido); depois da correção, o pior true-peak final entre gate/estresse/demo dos 74 é **-1.06 dBTP ≤ −1,0**.
- Demos por preset em `demos/<kit>/*-demo.wav` (16-bit, groove humanizado de ~9 s + cauda; percussão com padrão determinístico), já com o trim aplicado. LUFS-I por ffmpeg ebur128.
- Trims e status do gate gravados nos JSONs via `gerar_presets.py` (`MASTER_TRIM_DB`/`GATE_MEDIDO`/`PERC_TRIM_DB`); regenerar reproduz os JSONs. Nenhum outro campo de desenho foi alterado.

## Método (premissas nomeadas)

- Cadeia offline `render/render_todos.py` replicando motor/processor atuais: curva de velocity (vel/127)^0,35, piso intra-camada 0,82, `gain_db` calibrado peça/articulação/stem de cada pack (áudio intocado), volume/tune/micGain do preset, EQ4 RBJ → comp soft-knee → fader → pan → sends pós-fader, paralelo com comp, reverb por convolução com a IR gerada (seed 7; gate aplicado na sala gated), master sem limiter. SR nativo do kit (44,1 kHz; Jazz/Metal 48 kHz).
- **Leitura literal do JSON**: `volumeDb` da peça **e** `faderDb` da strip somam; `micGainDb` da peça **e** fader do bus Overhead/Room somam (duplicação do desenho pré-calibração — semântica pendente de decisão antes do loader de presets; se mudar, re-medir). Buses OH/Room sem comp e com sends 0 (preset não define). Humanização desligada (gate determinístico; vel127 é o teto).
- Gate: solos vel127 de toda peça presente (take de maior pico) + solos quentes (rimshot, chimbal aberto, bell) + varredura de velocity kick/snare + levada forte + virada + pior caso kick+snare+crash+hat aberto vel127 ×3 + pior caso quente com rimshot ×2. Estresse: todas as peças presentes vel127 no mesmo instante (critério mais estrito que o desenho original). Correção p/ max(gate, estresse, demo) ≤ −1,05 dBTP, trim em passos de 0,1 dB; trim é linear após toda a cadeia não-linear, então TP final = TP medido + trim.
- Stems `role=extra` (mid/vintage do Jazz, far/mid-side do Naked) somam no bus Room com micGain room; `china-wide-oh` no bus OH. Stems optional desligados por padrão (wet/wetter do Brushes, window/retro do Vintage, gain −60 dB) não somam. **O motor atual ainda não carrega `role=extra` nem overhead duplicado (Metal)** — achado p/ frente do motor; o render segue a intenção calibrada dos packs.

## Tabela por kit/preset

| Preset | Sala | Master antes | Trim | Master final | Gate TP → final | Estresse TP → final | Demo TP final | Demo LUFS-I |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| studio/Natural | estudio-principal | -5.0 | 0.0 | -5.0 | -7.30 → -7.30 | -1.54 → -1.54 | -8.69 | -30.3 |
| studio/Punch | estudio-pequeno | -8.3 | 0.0 | -8.3 | -5.44 → -5.44 | -1.09 → -1.09 | -8.28 | -31.4 |
| studio/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -9.59 → -9.59 | -3.89 → -3.89 | -11.19 | -32.5 |
| studio/Seco | seco | -6.0 | 0.0 | -6.0 | -6.43 → -6.43 | -1.12 → -1.12 | -7.88 | -30.2 |
| studio/Studio 79 | plate | -5.5 | 0.0 | -5.5 | -10.07 → -10.07 | -3.94 → -3.94 | -10.09 | -31.3 |
| studio/Worship | igreja | -6.5 | 0.0 | -6.5 | -9.15 → -9.15 | -5.35 → -5.35 | -10.38 | -36.2 |
| arena/Natural | estudio-principal | -5.0 | -1.3 | -6.3 | -5.24 → -6.54 | 0.23 → -1.07 | -10.47 | -32.5 |
| arena/Punch | estudio-pequeno | -6.0 | -4.1 | -10.1 | -3.74 → -7.84 | 3.04 → -1.06 | -11.84 | -34.1 |
| arena/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -7.53 → -7.53 | -2.32 → -2.32 | -11.48 | -33.3 |
| arena/Seco | seco | -4.5 | -3.3 | -7.8 | -4.45 → -7.75 | 2.19 → -1.11 | -10.47 | -33.2 |
| arena/Arena Gated | gated | -5.5 | 0.0 | -5.5 | -8.72 → -8.72 | -3.86 → -3.86 | -11.78 | -33.1 |
| arena/Estadio 87 | estadio | -6.5 | -4.1 | -10.6 | -3.05 → -7.15 | 3.01 → -1.09 | -10.96 | -33.6 |
| rusty/Natural | estudio-principal | -5.0 | 0.0 | -5.0 | -9.09 → -9.09 | -5.12 → -5.12 | -13.70 | -36.6 |
| rusty/Punch | estudio-pequeno | -6.0 | -3.4 | -9.4 | -4.56 → -7.96 | 2.34 → -1.06 | -13.32 | -36.0 |
| rusty/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -9.91 → -9.91 | -3.41 → -3.41 | -15.37 | -37.4 |
| rusty/Seco | seco | -4.5 | -2.3 | -6.8 | -5.82 → -8.12 | 1.18 → -1.12 | -13.12 | -35.7 |
| rusty/Ferrugem 80 | plate | -5.5 | -0.7 | -6.2 | -10.68 → -11.38 | -0.41 → -1.11 | -13.65 | -35.3 |
| rusty/Estrada de Macos | clube | -5.0 | 0.0 | -5.0 | -11.45 → -11.45 | -10.03 → -10.03 | -15.97 | -39.0 |
| unruly/Natural | estudio-principal | -5.0 | 0.0 | -5.0 | -4.53 → -4.53 | -6.22 → -6.22 | -7.46 | -29.4 |
| unruly/Punch | estudio-pequeno | -6.0 | 0.0 | -6.0 | -5.54 → -5.54 | -2.83 → -2.83 | -6.89 | -28.7 |
| unruly/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -6.90 → -6.90 | -8.48 → -8.48 | -10.06 | -31.5 |
| unruly/Seco | seco | -4.5 | 0.0 | -4.5 | -3.81 → -3.81 | -4.45 → -4.45 | -6.23 | -28.2 |
| unruly/Demo K7 | plate | -5.5 | 0.0 | -5.5 | -9.69 → -9.69 | -5.10 → -5.10 | -10.96 | -31.4 |
| unruly/Punk de Quarto | garagem | -6.0 | 0.0 | -6.0 | -8.07 → -8.07 | -4.10 → -4.10 | -9.47 | -26.0 |
| jazz/Natural | estudio-principal | -5.0 | 0.0 | -5.0 | -6.39 → -6.39 | -6.63 → -6.63 | -18.81 | -38.1 |
| jazz/Bebop Punch | estudio-pequeno | -6.0 | 0.0 | -6.0 | -4.83 → -4.83 | -4.83 → -4.83 | -17.57 | -35.2 |
| jazz/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -8.64 → -8.64 | -8.41 → -8.41 | -19.21 | -39.3 |
| jazz/Seco | seco | -4.5 | 0.0 | -4.5 | -4.86 → -4.86 | -4.84 → -4.84 | -17.71 | -35.7 |
| jazz/Blue Note 57 | plate | -5.5 | 0.0 | -5.5 | -6.69 → -6.69 | -6.78 → -6.78 | -19.24 | -37.1 |
| jazz/Swing de Clube | clube | -5.0 | 0.0 | -5.0 | -11.16 → -11.16 | -10.85 → -10.85 | -20.33 | -41.4 |
| brushes/Natural | estudio-principal | -5.0 | -0.7 | -5.7 | -2.41 → -3.11 | -0.43 → -1.13 | -10.53 | -34.4 |
| brushes/Brush Punch | estudio-pequeno | -6.0 | -2.1 | -8.1 | -0.66 → -2.76 | 0.98 → -1.12 | -10.73 | -34.1 |
| brushes/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -4.45 → -4.45 | -2.61 → -2.61 | -11.91 | -35.7 |
| brushes/Seco | seco | -4.5 | -2.2 | -6.7 | -1.03 → -3.23 | 1.14 → -1.06 | -10.73 | -34.3 |
| brushes/Bossa Antiga | plate | -5.5 | -0.1 | -5.6 | -2.75 → -2.85 | -1.00 → -1.10 | -10.51 | -33.9 |
| brushes/Bossa | estudio-pequeno | -5.0 | 0.0 | -5.0 | -9.23 → -9.23 | -7.70 → -7.70 | -14.24 | -37.0 |
| metal/Natural | estudio-principal | -5.0 | 0.0 | -5.0 | -6.16 → -6.16 | -4.55 → -4.55 | -7.80 | -27.7 |
| metal/Punch | estudio-pequeno | -6.0 | 0.0 | -6.0 | -5.20 → -5.20 | -1.66 → -1.66 | -6.69 | -27.5 |
| metal/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -8.15 → -8.15 | -6.83 → -6.83 | -9.41 | -29.2 |
| metal/Seco | seco | -4.5 | 0.0 | -4.5 | -6.30 → -6.30 | -2.74 → -2.74 | -6.72 | -27.1 |
| metal/Gated 84 | gated | -5.5 | 0.0 | -5.5 | -10.45 → -10.45 | -5.78 → -5.78 | -10.57 | -28.5 |
| metal/Thrash Direto | garagem | -7.0 | 0.0 | -7.0 | -10.29 → -10.29 | -6.77 → -6.77 | -10.10 | -27.7 |
| extreme/Natural | estudio-principal | -5.0 | 0.0 | -5.0 | -7.49 → -7.49 | -4.65 → -4.65 | -8.63 | -28.5 |
| extreme/Punch | estudio-pequeno | -6.0 | 0.0 | -6.0 | -5.23 → -5.23 | -1.91 → -1.91 | -6.94 | -27.1 |
| extreme/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -9.21 → -9.21 | -6.65 → -6.65 | -10.84 | -30.2 |
| extreme/Seco | seco | -4.5 | 0.0 | -4.5 | -5.58 → -5.58 | -2.70 → -2.70 | -6.88 | -27.2 |
| extreme/Gated Death | gated | -5.5 | 0.0 | -5.5 | -9.35 → -9.35 | -4.96 → -4.96 | -11.36 | -28.5 |
| extreme/Blast | seco | -7.0 | 0.0 | -7.0 | -11.80 → -11.80 | -3.65 → -3.65 | -11.17 | -29.7 |
| naked/Natural | estudio-principal | -5.0 | -0.4 | -5.4 | -4.93 → -5.33 | -0.71 → -1.11 | -7.63 | -28.8 |
| naked/Punch | estudio-pequeno | -6.0 | -2.0 | -8.0 | -2.40 → -4.40 | 0.94 → -1.06 | -8.73 | -30.4 |
| naked/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -7.14 → -7.14 | -2.93 → -2.93 | -9.54 | -30.2 |
| naked/Seco | seco | -4.5 | -2.0 | -6.5 | -3.12 → -5.12 | 0.93 → -1.07 | -7.46 | -29.6 |
| naked/Tape Pop | plate | -5.5 | 0.0 | -5.5 | -7.16 → -7.16 | -3.13 → -3.13 | -10.30 | -32.7 |
| naked/Pop Moderno | plate | -5.5 | -1.3 | -6.8 | -3.75 → -5.05 | 0.16 → -1.14 | -7.41 | -28.5 |
| vintage/Natural | estudio-principal | -5.0 | 0.0 | -5.0 | -7.07 → -7.07 | -7.15 → -7.15 | -13.40 | -33.7 |
| vintage/Punch | estudio-pequeno | -6.0 | 0.0 | -6.0 | -3.97 → -3.97 | -4.04 → -4.04 | -11.84 | -31.5 |
| vintage/Sala Grande Morta | sala-grande | -6.0 | 0.0 | -6.0 | -8.99 → -8.99 | -8.53 → -8.53 | -15.45 | -35.9 |
| vintage/Seco | seco | -4.5 | 0.0 | -4.5 | -5.19 → -5.19 | -5.28 → -5.28 | -11.10 | -32.1 |
| vintage/Lo-Fi 73 | plate | -5.5 | 0.0 | -5.5 | -10.52 → -10.52 | -10.72 → -10.72 | -16.39 | -34.1 |
| vintage/Seul 1973 | seco | -5.0 | 0.0 | -5.0 | -4.87 → -4.87 | -4.70 → -4.70 | -12.58 | -32.6 |
| garage/Natural | estudio-principal | -5.0 | 0.0 | -5.0 | -6.06 → -6.06 | -4.26 → -4.26 | -8.41 | -30.8 |
| garage/Punch | estudio-pequeno | -6.0 | 0.0 | -6.0 | -5.01 → -5.01 | -5.12 → -5.12 | -8.19 | -30.7 |
| garage/Sala Grande | sala-grande | -6.0 | 0.0 | -6.0 | -6.85 → -6.85 | -5.01 → -5.01 | -8.87 | -30.0 |
| garage/Booth Emprestado | seco | -4.5 | 0.0 | -4.5 | -4.85 → -4.85 | -4.78 → -4.78 | -8.89 | -30.9 |
| garage/Fita Cassete | plate | -5.5 | 0.0 | -5.5 | -10.55 → -10.55 | -8.12 → -8.12 | -12.68 | -32.1 |
| garage/Ensaio Cru | garagem | -6.0 | -6.9 | -12.9 | 5.68 → -1.22 | 5.83 → -1.07 | -3.43 | -22.6 |
| percussao/Natural | estudio-principal | -5.5 | -1.5 | -7.0 | 0.41 → -1.09 | 0.41 → -1.09 | -1.85 | -22.8 |
| percussao/Samba de Enredo | clube | -5.5 | 0.0 | -5.5 | -2.08 → -2.08 | -2.20 → -2.20 | -3.57 | -25.8 |
| percussao/Pagode | estudio-pequeno | -5.5 | -1.5 | -7.0 | 0.41 → -1.09 | 0.41 → -1.09 | -1.85 | -22.8 |
| percussao/Bossa Percussiva | estudio-pequeno | -5.5 | -1.5 | -7.0 | 0.41 → -1.09 | 0.41 → -1.09 | -1.85 | -22.8 |
| percussao/Bobobo Ensemble | sala-grande | -5.5 | 0.0 | -5.5 | -1.30 → -1.30 | -1.30 → -1.30 | -3.76 | -25.3 |
| percussao/Cajon Acustico | clube | -5.5 | -1.5 | -7.0 | 0.41 → -1.09 | 0.41 → -1.09 | -1.85 | -22.8 |
| percussao/Igreja Ambiente | igreja | -5.5 | -1.5 | -7.0 | 0.41 → -1.09 | 0.41 → -1.09 | -1.85 | -22.7 |
| percussao/Objetos Sommerhack | seco | -5.5 | 0.0 | -5.5 | -1.10 → -1.10 | -1.21 → -1.21 | -2.20 | -24.5 |

TP em dBTP. Demo/groove e segmentos do gate por preset em `render/medicoes-todos.json`.

## Dinâmica e balanço (Severa)

- **studio**: LUFS-I das demos -36.2…-30.2 (dispersão 6.0 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.1…12.8 dB.
- **arena**: LUFS-I das demos -34.1…-32.5 (dispersão 1.6 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.1…10.9 dB.
- **rusty**: LUFS-I das demos -39.0…-35.3 (dispersão 3.7 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.0…11.8 dB.
- **unruly**: LUFS-I das demos -31.5…-26.0 (dispersão 5.5 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.2…19.8 dB.
- **jazz**: LUFS-I das demos -41.4…-35.2 (dispersão 6.2 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.0…4.5 dB.
- **brushes**: LUFS-I das demos -37.0…-33.9 (dispersão 3.1 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.0…3.7 dB.
- **metal**: LUFS-I das demos -29.2…-27.1 (dispersão 2.1 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.7…19.5 dB.
- **extreme**: LUFS-I das demos -30.2…-27.1 (dispersão 3.1 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.0…17.8 dB.
- **naked**: LUFS-I das demos -32.7…-28.5 (dispersão 4.2 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 1.4…12.1 dB.
- **vintage**: LUFS-I das demos -35.9…-31.5 (dispersão 4.4 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.1…10.3 dB.
- **garage**: LUFS-I das demos -32.1…-22.6 (dispersão 9.5 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.0…11.6 dB.
- **percussao**: LUFS-I das demos -25.8…-22.7 (dispersão 3.1 LU no mesmo groove, gênero à parte); GR máx. de strip no gate 0.3…3.8 dB.

- **Loudness entre kits é o maior desequilíbrio (Severa)**: demos de Jazz/Rusty ficam em −35…−41 LUFS-I e as de Metal/Extreme/Garage/Unruly em −26…−30, percussão em −23…−26 — trocar de kit salta até ~13 LU no mesmo groove. A calibração dos packs igualou pico por peça, não RMS/LUFS; igualar loudness entre kits/presets (offset de master por LUFS) é decisão de desenho pendente, não foi feita aqui porque mexeria no headroom medido.
- **Ensaio Cru (Garage) é outlier de desenho**: gate +5,68/estresse +5,83 dBTP antes do trim (−6,9 dB, o maior) e mesmo assim a demo mais alta dos kits (−22,6 LUFS-I). Causa provável: a compensação OH/sala dos pratos do Garage (+14/+15 dB sobre o arquétipo) soma com o arquétipo já quente do gênero (OH +6/room +4) — compensação contada duas vezes. Trim corrige o clipping; o balanço OH/sala dominante fica p/ Gabriel julgar de ouvido (proposta: teto na compensação).
- **13 dos 21 trims são só pelo estresse** (todas as peças vel127 juntas; gate e demo já passavam): Arena/Rusty/Naked/Brushes nos arquétipos quentes. É critério MIDI-possível mas musicalmente impossível; se Gabriel preferir gate musical (pior caso de 4 peças), esses masters sobem 0,1…4,1 dB — decisão nomeada, critério atual é o conservador.
- **Gate musical estourado em 8 presets** antes do trim: Brush Punch (−0,66), Brushes Seco (−1,03), Ensaio Cru (+5,68) e os 5 de percussão com layout principal (+0,41, cajón/maracas sem calibração a 0 dBFS na fonte). Demo estourada só nesses 6 (Ensaio Cru + percussão).
- **Percussão: diferenciação fraca entre presets** — os 5 com o mesmo layout têm pico e LUFS praticamente idênticos (só sala/reverb mudam; strips são as mesmas nos 8). E o pack não tem calibração de ganhos: cajón/maracas a ~0 dBFS contra agogô a −18 e quinto a −13 na camada do topo — balanço interno é da fonte, não do preset.
- Compressores de strip engajam de verdade nos arquétipos quentes (GR máx. 10–20 dB em Metal/Extreme/Unruly/Studio 79) e quase não engajam em Jazz/Brushes (≤4,5 dB) — thresholds desenhados pré-calibração; recalibrar de ouvido com Gabriel é o próximo passo de desenho. Paralelo com GR 21–25 dB e return baixo funciona como cola, como desenhado.

## Ressalvas e achados nomeados

- china: china pequena 10 — 1 preset(s): extreme/Blast
- cowbell: slot cowbell = woodblock — 6 preset(s): unruly/Natural, unruly/Punch, unruly/Sala Grande...
- cowbell: slot cowbell presente no preset mas sem peca no pack brushes (strip silenciosa) — 6 preset(s): brushes/Natural, brushes/Brush Punch, brushes/Sala Grande...
- crash1: crash1 do Arena — 1 preset(s): studio/Worship
- crash1: prato emprestado Unruly (PROPOSTA pendente Gabriel) — 6 preset(s): vintage/Natural, vintage/Punch, vintage/Sala Grande Morta...
- crash2: crash2 do Naked (sem close) — 1 preset(s): studio/Worship
- crash2: sizzle crash 17 — 1 preset(s): rusty/Ferrugem 80
- crash2: stack 3 pratos — 1 preset(s): rusty/Estrada de Macos
- hihat: Hat With The Phat 20 (so close estereo) — 1 preset(s): studio/Punch
- kick: cajon como bumbo — 1 preset(s): brushes/Bossa
- kick: kick L/R alternado: render com o direito (slot padrao) — 2 preset(s): arena/Estadio 87, extreme/Blast
- ride: prato emprestado Unruly (PROPOSTA pendente Gabriel) — 6 preset(s): vintage/Natural, vintage/Punch, vintage/Sala Grande Morta...
- ride: sizzle ride 19 — 2 preset(s): rusty/Ferrugem 80, rusty/Estrada de Macos
- snare: Ayotte 14x5: fonte nao diz se e snare1 ou snare2; render com snare1 (slot padrao) — 1 preset(s): naked/Pop Moderno
- snare: caixa Frankensnare birch 14x8 — 1 preset(s): studio/Worship
- snare: caixa Frankensnare maple 14x6.5, articulacao muted — 3 preset(s): studio/Studio 79, arena/Arena Gated, naked/Tape Pop
- splash: splash = Zilbel (extra do pack) — 6 preset(s): extreme/Natural, extreme/Punch, extreme/Sala Grande...
- strip 1 bobobo-bass: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Bobobo Ensemble
- strip 1 surdo: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Samba de Enredo
- strip 1 tronco: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Objetos Sommerhack
- strip 12 pandeiro: sem peca no pack percussao (sintese nao integrada; silenciosa) — 6 preset(s): percussao/Natural, percussao/Samba de Enredo, percussao/Pagode...
- strip 13 tamborim: sem peca no pack percussao (sintese nao integrada; silenciosa) — 6 preset(s): percussao/Natural, percussao/Samba de Enredo, percussao/Pagode...
- strip 2 bobobo-tenorL: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Bobobo Ensemble
- strip 2 cadeira: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Objetos Sommerhack
- strip 2 caixa-samba12: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Samba de Enredo
- strip 3 bobobo-tenorS: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Bobobo Ensemble
- strip 3 tamborim: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Samba de Enredo
- strip 4 bobobo-trebleL: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Bobobo Ensemble
- strip 4 estalo: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Objetos Sommerhack
- strip 5 bobobo-trebleS: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Bobobo Ensemble
- strip 5 obturador: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Objetos Sommerhack
- strip 5 pandeiro: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Samba de Enredo
- strip 6 cajon-gogodze: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Bobobo Ensemble
- strip 6 cuica: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Samba de Enredo
- strip 6 vidro-colher: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Objetos Sommerhack
- strip 7 repinique=caixa-samba12: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Samba de Enredo
- strip 7 timbale-agudo: sem peca no pack percussao (sintese nao integrada; silenciosa) — 5 preset(s): percussao/Natural, percussao/Pagode, percussao/Bossa Percussiva...
- strip 7 xicara: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Objetos Sommerhack
- strip 8 caneca-metal: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Objetos Sommerhack
- strip 8 timbale-grave: sem peca no pack percussao (sintese nao integrada; silenciosa) — 5 preset(s): percussao/Natural, percussao/Pagode, percussao/Bossa Percussiva...
- strip 9 surdo2=surdo: sem peca no pack percussao (sintese nao integrada; silenciosa) — 1 preset(s): percussao/Samba de Enredo
- strip 9 surdo: sem peca no pack percussao (sintese nao integrada; silenciosa) — 5 preset(s): percussao/Natural, percussao/Pagode, percussao/Bossa Percussiva...

## Decisões pendentes de Gabriel

1. **Esquema 6/kit (66) + 8 de percussão**: aprova, corta ou amplia? (rótulo PROPOSTA mantido)
2. Semântica `volumeDb`×`faderDb` e `micGainDb`×fader de bus OH/Room (hoje somam) antes do loader.
3. Pratos emprestados do Vintage (Unruly 16"/20" renderizados como proposta) e Worship multi-fonte.
4. Calibração de ganhos do pack de percussão (hoje sem `gain_db`: cajón/maracas a 0 dBFS, agogô a −18) e peças de síntese dos layouts (timbales/surdo/pandeiro/tamborim/cuíca/bobobo/objetos) fora do pack.
5. Nível de saída alvo dos presets: masters desenhados pré-calibração deixam headroom; subir o nível é decisão de desenho (com ou sem limiter de segurança), não correção de portão.

## Arquivos

- `render/render_todos.py` (+ `dsp_helper.cpp` com EQ/gate), `render/medicoes-todos.json`, `render/medicoes-<kit>.json`, `render/hashes-antes-todos.txt`
- `demos/<kit>/*-demo.wav` (74 demos, 16-bit, com trim aplicado)
- `gerar_presets.py` atualizado (trims + gate medido); JSONs regenerados
