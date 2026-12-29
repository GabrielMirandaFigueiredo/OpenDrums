# OpenDrums — render e medição dos presets (frente Presets)

28/12/2026 · **nada publicado/push** · esquema 6/kit + 8 percussão segue **PROPOSTA não aprovada por Gabriel**.
**Superado em 28/12/2026 (noite) por `RELATORIO-RENDER-TODOS.md`** (74 presets com packs reais, sem proxies). Este relatório fica como histórico do Studio com proxies.
Retomada da tentativa interrompida por restart: reaproveitados os 74 JSONs, o gerador, a simulação de ganhos, o script de render e as demos `-antes` (pré-calibração, só referência histórica).

## Veredito

- **6 presets Studio (incl. Worship, base Studio) renderizados com áudio real e aprovados no portão: true-peak ≤ −1,0 dBTP** no gate e também no estresse "tudo junto vel127" após 1 ciclo de correção.
- **68 presets sem pack: não renderizados, nenhum áudio inventado.** Só simulação estática de ganhos (abaixo) + status "aguardando pack" nos JSONs.
- Correção aplicada (trim linear no master, via `MASTER_TRIM_DB` do gerador, campo `trimPortaoDb` no JSON): **Punch −2,3 dB** (master −6,0 → −8,3) e **Seco −1,5 dB** (−4,5 → −6,0). Motivo: no gate já passavam (−3,18 / −4,93 dBTP), mas no estresse clipavam (+1,25 / +0,43 dBTP); o trim traz o estresse a −1,05 / −1,07 dBTP. Os outros 4 não precisaram de correção. Re-render dos 2 corrigidos conferiu o previsto ao centésimo (trim linear).
- Status `gate.status` dos 6 Studio atualizado nos JSONs com os TP medidos; os demais 68 JSONs **inalterados** (hashes conferidos contra `render/hashes-antes.txt`: só os 6 `studio/*.json` mudaram).

## Premissas (nomeadas, p/ Tito conferir)

1. **Calibração usada**: `calibracao/calibracao-studio-kit.json` já estava aplicada no `packs/studio-kit/kit.json` (gain_db de peça/articulação/stem, bleed −18 dB, OH/room −5 dB). O render da tentativa anterior **ignorava** a calibração (curva velocity ^0,8, piso de camada 0,55, sem gain_db, sem bleed) — por isso as demos `-antes` clipavam (até +3,6 dBTP) e **não valem como medição**. O script foi corrigido para a cadeia atual do motor: velocity ^0,35, piso de camada 0,75, gain_db calibrado, bleed mono nos 2 canais da strip (micGain bleed 0 dB = default do processor; o preset não define).
2. Cadeia replicada offline (`render/render_presets.py` + `render/dsp_helper.cpp`, mesmas fórmulas do `dsp.hpp`): EQ4 RBJ → comp soft-knee 6 dB → fader → pan potência constante ×√2 → sends pós-fader; paralelo com comp do bus; reverb por convolução com a IR gerada (seed 7); master sem limiter. SR 44,1 kHz (nativo do pack). True-peak 4× Catmull-Rom (o `measure` do motor).
3. **Leitura literal do JSON**: `micGainDb` da peça (OH −4/room −10 etc.) **e** fader do bus OH/Room somam; `volumeDb` da peça **e** faderDb da strip somam. Se o loader de presets (ainda inexistente) interpretar diferente, as medições mudam — achado p/ Tito/Gabriel decidirem a semântica antes do loader.
4. **Proxies nomeados** (peça de fonte sem pack entra com a peça Studio equivalente): Punch hihat = Hat With The Phat 20" → hihat Studio; Studio 79 snare = Frankensnare maple muted → snare Studio; Worship snare = Frankensnare birch 14×8, crash1 Arena, crash2 Naked → equivalentes Studio. Worship medido é, portanto, "base Studio com desenho Worship", não as peças reais.
5. Humanização desligada no render (gate determinístico; vel127 é o teto de qualquer humanização de velocity). Round-robin: gate usa take de maior pico por camada (pior caso); demo usa RR sequencial.
6. Gate = solos vel127 (9 peças) + varredura de velocity kick/snare (16–127) + levada forte 2 compassos 120 bpm + virada + pior caso kick+snare+crash1+hat aberto vel127 ×3. Estresse = as 9 peças vel127 no mesmo instante, medido à parte e incluído no critério de correção (mais estrito que o desenho original, que o excluía).

## Studio — medições finais (áudio real)

| Preset | Sala | Master antes | Trim | Master final | Gate TP (dBTP) | Estresse TP | Demo TP | Demo LUFS-I | Status |
|---|---|---|---|---|---|---|---|---|---|
| studio-natural | estudio-principal | -5.0 | +0.0 | -5.0 | -7.53 | -1.51 | -5.16 | -27.2 | MEDIDO ✓ |
| studio-punch | estudio-pequeno | -6.0 | -2.3 | -8.3 | -5.48 | -1.05 | -5.49 | -28.2 | MEDIDO ✓ |
| studio-sala-grande | sala-grande | -6.0 | +0.0 | -6.0 | -9.81 | -3.90 | -7.66 | -29.3 | MEDIDO ✓ |
| studio-seco | seco | -4.5 | -1.5 | -6.0 | -6.43 | -1.07 | -4.60 | -27.2 | MEDIDO ✓ |
| studio-studio-79 | plate | -5.5 | +0.0 | -5.5 | -10.12 | -4.01 | -10.04 | -27.7 | MEDIDO ✓ |
| studio-worship | igreja | -6.5 | +0.0 | -6.5 | -8.65 | -3.08 | -9.21 | -30.9 | MEDIDO ✓ |
Segmentos do gate (TP dBTP, antes do trim; Punch/Seco subtrair 2,3/1,5): solos vel127 −8,91 / −5,47 / −11,47 / −6,39 / −13,56 / −10,55; levada forte −7,64 / −3,57 / −9,81 / −5,47 / −10,79 / −9,10; pior caso −7,53 / −3,18 / −10,05 / −4,93 / −10,12 / −8,65 (Natural/Punch/Sala/Seco/79/Worship). Detalhe completo em `render/medicoes-calibrado-antes-trim.json` e `render/medicoes-final-completo.json`.

Demos finais (24-bit, groove `01-rock-estrada`, Worship `05-worship-anthem`): `demos-studio/01-natural-final.wav` … `06-worship-final.wav`. As `-calibrado-antes-trim` e `-antes` ficam como referência do antes/depois.

## Dinâmica (Severa)

- **Consistência de loudness boa após a correção**: LUFS-I das demos no mesmo groove entre −27,2 e −29,3 (dispersão 2,1 LU); Worship −30,9 em groove mais espaçado. Nenhum preset "grita" ao trocar.
- **Headroom de sobra no gate** (margem de 4,5 a 9,1 dB além do portão): é consequência da calibração (peças a −10,5…−16 dBFS no topo) somada a masters desenhados pré-calibração (−4,5…−6,5). Não subi os masters para "usar" o headroom: isso reintroduziria clipping no estresse e mexeria no desenho não aprovado. Se Gabriel quiser presets mais quentes, o caminho é decisão de desenho (master +2…+3 dB com limiter de segurança ou aceitar clip no estresse), não correção de portão.
- **Compressores de strip quase não engajam** em Natural/Sala/Worship (GR máx. ≤1,4 dB nas strips; o desenho é anterior à calibração e os thresholds ficaram altos p/ os níveis calibrados). Punch (GR 6,6–8,1) e Studio 79 (GR 6,8–12,8, o mais esmagado, coerente com a proposta vintage) engajam de verdade. Paralelo: GR 8,8–23,8 dB com return baixo — funciona como cola, não como volume. Recalibrar thresholds p/ os níveis pós-calibração é o próximo passo de desenho, de ouvido, com Gabriel — não foi feito neste ciclo (escopo era portão/clipping).
- Crest factor das demos (TP−LUFS ≈ 18–22 dB): transientes preservados, sem esmagamento de master (não há limiter). Punch é o mais denso; Sala Grande/Worship os mais abertos — coerente com as intenções.

## Demais 68 presets — simulação, aguardando pack

`render/simulacao-ganhos.json` (tentativa anterior, reaproveitada): `staticHead = −(ganho estático da strip mais quente + master)`, assumindo pico de sample a 0 dBFS, sem compressão/EQ. É **índice relativo de desenho, não previsão de clipping**: com calibração nos moldes do Studio (peças ≈ −11 dBFS no topo), o headroom real tende a ~10 dB maior que o staticHead — foi o que o Studio mostrou (staticHead −9,2 no Punch, gate medido −3,18 dBTP antes do trim). Nenhum trim foi aplicado nesses 68 com base na simulação. Os desenhos relativamente mais quentes (staticHead mais negativo) são os de gênero: Thrash Direto −17,9, Punk de Quarto −15,7, Blast −15,0 — candidatos a atenção no render quando os packs existirem. Cada kit precisa da própria calibração + render de gate antes de qualquer preset ser "de fábrica".

| Preset | Sala | Master | Trim | Master final | Gate TP | Estresse TP | Demo TP | LUFS | Status |
|---|---|---|---|---|---|---|---|---|---|
| arena-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -0.9 dB) |
| arena-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -9.2 dB) |
| arena-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +1.8 dB) |
| arena-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -4.2 dB) |
| arena-arena-gated | gated | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -5.0 dB) |
| arena-estadio-87 | estadio | -6.5 | — | -6.5 | — | — | — | — | aguardando pack (simulação staticHead -8.5 dB) |
| brushes-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead +0.2 dB) |
| brushes-brush-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -3.9 dB) |
| brushes-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +2.5 dB) |
| brushes-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -2.0 dB) |
| brushes-bossa-antiga | plate | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +0.9 dB) |
| brushes-bossa | estudio-pequeno | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead +4.8 dB) |
| extreme-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -5.8 dB) |
| extreme-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -11.1 dB) |
| extreme-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -3.7 dB) |
| extreme-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -7.4 dB) |
| extreme-gated-death | gated | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -10.5 dB) |
| extreme-blast | seco | -7.0 | — | -7.0 | — | — | — | — | aguardando pack (simulação staticHead -15.0 dB) |
| garage-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -0.9 dB) |
| garage-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -9.2 dB) |
| garage-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +1.8 dB) |
| garage-booth-emprestado | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -4.2 dB) |
| garage-fita-cassete | plate | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -5.0 dB) |
| garage-ensaio-cru | garagem | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +5.9 dB) |
| jazz-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead +0.2 dB) |
| jazz-bebop-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -3.9 dB) |
| jazz-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +2.5 dB) |
| jazz-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -2.0 dB) |
| jazz-blue-note-57 | plate | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +0.9 dB) |
| jazz-swing-de-clube | clube | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead +4.3 dB) |
| metal-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -5.8 dB) |
| metal-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -11.1 dB) |
| metal-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -3.7 dB) |
| metal-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -7.4 dB) |
| metal-gated-84 | gated | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -10.5 dB) |
| metal-thrash-direto | garagem | -7.0 | — | -7.0 | — | — | — | — | aguardando pack (simulação staticHead -17.9 dB) |
| naked-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -0.9 dB) |
| naked-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -9.2 dB) |
| naked-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +1.8 dB) |
| naked-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -4.2 dB) |
| naked-tape-pop | plate | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -5.0 dB) |
| naked-pop-moderno | plate | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -7.9 dB) |
| percussao-natural | estudio-principal | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +2.0 dB) |
| percussao-samba-de-enredo | clube | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +2.0 dB) |
| percussao-pagode | estudio-pequeno | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +2.0 dB) |
| percussao-bossa-percussiva | estudio-pequeno | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +2.0 dB) |
| percussao-bobobo-ensemble | sala-grande | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +2.0 dB) |
| percussao-cajon-acustico | clube | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +2.0 dB) |
| percussao-igreja-ambiente | igreja | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +2.0 dB) |
| percussao-objetos-sommerhack | seco | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead +2.0 dB) |
| rusty-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -0.9 dB) |
| rusty-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -9.2 dB) |
| rusty-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +1.8 dB) |
| rusty-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -4.2 dB) |
| rusty-ferrugem-80 | plate | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -5.0 dB) |
| rusty-estrada-de-macos | clube | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead +2.3 dB) |
| unruly-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -0.9 dB) |
| unruly-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -9.2 dB) |
| unruly-sala-grande | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +1.8 dB) |
| unruly-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -4.2 dB) |
| unruly-demo-k7 | plate | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -5.0 dB) |
| unruly-punk-de-quarto | garagem | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -15.7 dB) |
| vintage-natural | estudio-principal | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -0.9 dB) |
| vintage-punch | estudio-pequeno | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead -9.2 dB) |
| vintage-sala-grande-morta | sala-grande | -6.0 | — | -6.0 | — | — | — | — | aguardando pack (simulação staticHead +1.8 dB) |
| vintage-seco | seco | -4.5 | — | -4.5 | — | — | — | — | aguardando pack (simulação staticHead -4.2 dB) |
| vintage-lo-fi-73 | plate | -5.5 | — | -5.5 | — | — | — | — | aguardando pack (simulação staticHead -5.0 dB) |
| vintage-seul-1973 | seco | -5.0 | — | -5.0 | — | — | — | — | aguardando pack (simulação staticHead -4.3 dB) |
## Arquivos

- `render/render_presets.py` (corrigido p/ calibração; `--only id,id` p/ re-render parcial; backup pré-correção em `render/render_presets.py.bak-pre-calibracao`), `render/dsp_helper.cpp`
- `render/medicoes-antes.json` (pré-calibração, histórico), `render/medicoes-calibrado-antes-trim.json`, `render/medicoes-final.json` (Punch/Seco corrigidos), `render/medicoes-final-completo.json` (6 finais)
- `render/simulacao-ganhos.json`, `render/hashes-antes.txt`
- `demos-studio/*-final.wav` (6), `*-calibrado-antes-trim.wav`, `*-antes.wav`
- `gerar_presets.py`: `MASTER_TRIM_DB` + `GATE_MEDIDO` (regenerar reproduz os JSONs atuais)

## Pendências nomeadas

1. Semântica micGain da peça × fader do bus OH/Room e volumeDb × faderDb (premissa 3) — decidir antes do loader de presets; se mudar, re-medir.
2. Proxies do Punch/79/Worship: re-medir quando Frankensnare/Hat With The Phat/crashes Arena/Naked tiverem pack.
3. Thresholds de comp pré-calibração (Severa, acima) e decisão sobre nível de saída alvo dos presets.
4. 68 presets aguardando conversão+calibração dos respectivos packs; simulação não substitui o gate.
