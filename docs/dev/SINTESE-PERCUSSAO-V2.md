# OpenDrums — síntese de percussão v2 (lacunas)
28/12/2026 · Frente 4, paralela. Nada publicado/push. Gabriel julga de ouvido; nenhuma decisão estética foi tomada por ele aqui.

- Script: `sintese-percussao-v2.py` (numpy apenas, determinístico por seed)
- Demo: `demos/percussao-sintetizada-v2.wav` — 18,95 s, 44,1 kHz estéreo
- Anterior: `demo-sintese-percussao.py` + `demos/percussao-sintetizada-demo.wav`
- Escopo: só as lacunas sem fonte CC verificada (surdo, tamborim, pandeiro, cuíca, timbales, caixa de samba). Agogô/cowbell/shaker na demo são placeholders comparáveis à v1 — no kit final são sample real VCSL/FreePats.

## Como comparar (A/B)
Mesma ordem e mesmos instantes dos isolados da v1: surdo 0,30 s · tamborim 1,25 · pandeiro 2,20 · agogô agudo 3,15 · agogô grave 4,10 · cowbell 5,05 · timbale agudo 6,00 · timbale grave 6,95 · cuíca 7,90 · shaker 8,85. **Novo:** caixa de samba isolada em 9,80 s (não existia na v1). Groove: mesmo padrão e tempo da v1 (132 bpm, 4 compassos), deslocado de 10,40 s para **11,35 s** por causa da caixa isolada, e com caixa de samba em semicolcheias acentuadas somada ao padrão. A v2 não tem os ~6 s de silêncio final da v1.

## O que mudou no motor (todos os instrumentos)
1. **Membrana modal de verdade:** modos (m,n) com razões dos zeros de Bessel (1 · 1,593 · 2,136 · 2,296 · 2,653 · 2,918 · 3,155 · 3,500 · …), até 14 modos. Pares degenerados m≥1 levemente desafinados entre si → batimento lento como numa pele real. Modos altos levemente enrijecidos (pele de nylon). Posição do golpe controla quanto os modos m≥1 são excitados (centro = mais fundamental).
2. **Queda de pitch no ataque** por modulação de tensão, fase integrada analiticamente; profundidade cresce com a velocity (surdo até ~13%, timbale ~8,5%, caixa ~9%, tamborim ~4,5% em velocity máxima).
3. **Velocity contínua:** amplitude (v^1,35), brilho, queda de pitch, ruído de ataque/bordão/platinelas e duração mudam juntos. Na v1, velocity era quase só ganho. Picos medidos (seed fixa) em v=0,25/0,5/0,75/1,0: surdo 0,12/0,32/0,59/0,89 · caixa 0,08/0,26/0,51/0,85 · pandeiro 0,09/0,25/0,53/0,88.
4. **Variação por golpe (seed):** afinação ±0,4%, posição do golpe, amplitude/decaimento dos modos e realização do ruído. Espalhamento de RMS entre 8 seeds em v=0,8: 11–22% conforme o instrumento — anti-metralhadora, mas é variação audível (ver Severa).
5. **Ruído moldado em frequência** (pele, baqueta, bordão, platinelas como nuvem de grãos de microcolisões), em vez do ruído com média móvel/diferença da v1.
6. **Sem normalização por golpe e sem tanh:** a v1 normalizava cada hit a pico 1 (destruía nível relativo e velocity) e saturava o mix. A v2 soma linear, remove DC e normaliza só o pico final a −1 dBFS. Ganhos por instrumento calibrados por medição (pico/RMS de hits isolados), não no chute.

## Por instrumento
- **Surdo 18" (f0 66 Hz):** ataque macio de feltro (3–4 ms), baque grave de baqueta (90–650 Hz), casco de madeira (172/263/418 Hz, baixo), queda de pitch maior que os outros. Articulações no código: `aberto`, `abafado`, `aro` (demo: aberto).
- **Tamborim 6" (f0 920 Hz):** pele de nylon com enrijecimento, estalo de baqueta em banda alta que cresce mais rápido que o corpo, aro simpático bem baixo. `aberto`/`abafado` no código (demo: aberto). Dominante medido: 921 Hz.
- **Pandeiro 10" (f0 205 Hz):** pele grave + 5 pares de platinelas modelados como parciais metálicos inarmônicos com atraso de reação (0–22 ms) + nuvem de grãos (5,6–14,5 kHz). Golpe fraco quase não acorda as platinelas (limiar de excitação). `aberto`/`slap` no código (demo: aberto).
- **Timbales 13"/14" (f0 390/310 Hz):** pele modal + **casco de aço** (parciais inarmônicos 1,9–7,2 kHz, anel longo e baixo, mais presente em velocity alta) + estalo de baqueta fina. `pele`/`cascara`/`aro` no código (demo: pele — a cáscara, que é onde o casco mais aparece, ainda não foi ouvida).
- **Caixa de samba 12" (f0 320 Hz, novo):** pele alta + pele de resposta simpática + casco de metal + **bordão** em três camadas (ruído moldado 1,7–9,2 kHz, grãos de fio quicando com rebotes, cauda de zumbido simpático modulada ~87 Hz). Fraco = mais corpo; forte = estalo e fio dominam. `centro`/`rimshot`/`aro` no código (demo: centro + padrão no groove).
- **Cuíca:** glide de fricção por pontos de controle (365→655→465→520 Hz na subida; `descida` inverte), harmônicos filtrados por dois formantes do corpo que sobem com a pressão, amplitude acoplada à velocidade do glide, tremulação de mão ±1,2%, rugosidade stick-slip (AM irregular + ruído de fricção). Pitch medido por autocorrelação na demo: ~496→573→630→573→479 Hz ao longo do gesto.
- **Placeholders (agogô/cowbell/shaker):** sino modal com par desafinado (batimento) e shaker de grãos com inchamento de ataque. Só para a demo não ficar com buraco; serão substituídos por sample real.

## Tito — níveis e clipping (medido no WAV final)
| Trecho | Pico | RMS (janela de 0,9 s) |
|---|---|---|
| Surdo 0,30 s | −1,62 dBFS | −14,6 dBFS |
| Tamborim 1,25 s | −1,00 dBFS | −24,4 |
| Pandeiro 2,20 s | −1,54 | −22,0 |
| Agogô agudo 3,15 s | −2,64 | −15,8 |
| Agogô grave 4,10 s | −1,33 | −16,2 |
| Cowbell 5,05 s | −2,30 | −19,8 |
| Timbale agudo 6,00 s | −1,75 | −18,3 |
| Timbale grave 6,95 s | −1,31 | −17,8 |
| Cuíca 7,90 s | −2,39 | −16,9 |
| Shaker 8,85 s | −1,56 | −24,5 |
| Caixa 9,80 s | −2,01 | −24,1 |
| Groove 11,35 s→ | −1,98 | −15,3 |

Arquivo inteiro: pico **−1,00 dBFS**, true peak estimado (oversampling 4×) **−0,99 dBTP**, RMS −17,1 dBFS, DC ≈ 2×10⁻⁶, **zero amostras clipadas**, sem NaN. Pico pré-normalização 0,918 — ou seja, a normalização quase não precisou mexer; não há compressão escondida. Observações: (1) a cauda do surdo (τ≈0,5 s) ainda soa sob o tamborim isolado — mesmo espaçamento da v1, mantido para comparabilidade; (2) tamborim/caixa/shaker têm pico alto e RMS baixo (transiente curto), esperado; (3) render leva ~40 s nesta VM compartilhada (~10 s de CPU) — para o plugin, isto é modelo de referência, não código de tempo real.

## Severa — onde ainda soa sintético, sem maquiagem
Não ouvi a demo (análise é numérica/espectral); isto é julgamento sobre o modelo, para Gabriel confirmar ou derrubar de ouvido:
- **Cuíca é o elo mais fraco.** Formante + glide suave tende a "sirene afinada"; a cuíca real tem stick-slip caótico, quebras de registro e ruído de pano que este modelo só imita com AM irregular. Se soar eletrônica, é aqui primeiro.
- **Platinelas do pandeiro:** grãos + parciais não reproduzem pares de metal se chocando e sendo abafados pela mão; risco de soar como chocalho genérico de alta frequência, sem o "tch" articulado do pandeiro de samba. A articulação de polegar/dedos (grave–tapa–platinela) não está na demo.
- **Bordão da caixa:** ruído moldado + grãos é a aproximação clássica e soa como tal em hit isolado — falta a simpatia real dos fios com a pele de resposta (buzz que responde ao groove dos outros instrumentos não existe aqui).
- **Casco dos timbales foi inventado, não medido:** frequências/amplitudes plausíveis de aço, sem referência de um timbale real. Pode estar metálico demais ou de menos — e a cáscara nem entrou na demo.
- **Surdo:** sem não-linearidade de pele/couro em velocity máxima nem peso de sala; em monitor pequeno o fundamental de 66 Hz some e sobra só o baque — julgar em fone/caixa que reproduza grave.
- **Tamborim:** sem virada (o giro que produz a frase clássica) e sem abafamento de dedo na demo; isolado pode soar "caixinha aguda" em vez de tamborim.
- **Variação por golpe pode passar do ponto:** RMS variando 11–22% entre hits de mesma velocity é mais que um tocador consistente; se o groove soar irregular de timbre, reduzir o jitter é ajuste de um parâmetro.
- **Afinações são escolhidas, não medidas** (66/205/310/320/390/920 Hz): plausíveis para os tamanhos, mas sem referência gravada aprovada por Gabriel. Idem curvas de velocity — desenhadas, não validadas contra instrumento real.
- **Sem sala, sem vazamento entre peças, sem simpatia entre instrumentos** — é síntese seca mono com pan; a sala vem da frente de reverbs. Não julgar "presença" por esta demo.

## O que Gabriel julga de ouvido
1. Surdo: grave e peso bastam? Afinação de 66 Hz agrada ou quer mais alto/baixo?
2. Tamborim: estalo × corpo — soa tamborim ou caixinha?
3. Pandeiro: quantidade/brilho das platinelas; o grave aparece?
4. Timbales: casco metálico na medida ou exagerado? (E pedir demo de cáscara/aro se quiser julgar.)
5. Caixa de samba: bordão seco ou molhado demais? Afinação alta o bastante?
6. Cuíca: glide crível ou sirene? Contorno subida agrada?
7. Groove: balanço entre peças e se a variação por golpe soa humana ou irregular.
8. Se quiser: demo de escada de velocity (mesmo instrumento em v=0,25→1,0) e das articulações que ficaram só no código (abafados, slap, cáscara, rimshot, cuíca descida) — não entraram para manter a demo comparável à v1.

## Como rodar
`python3 ~/workspace/opendrums/sintese-percussao-v2.py` — regenera a demo idêntica (seeds fixas). Funções por instrumento aceitam `(velocity, seed, articulation)` para reuso no motor novo.

Aprovada por Gabriel em 28/12/2026 após ouvir a demo v2.
