# Metal Kit (CrocellKit 1.1) — relatório de conversão OTTO
28/12/2026 · Nada publicado/push. Pack local p/ Gabriel julgar.
**Sem redução de camadas/RR** — números abaixo p/ Gabriel decidir.

## Fonte e licença (reconfirmado)
- Wiki oficial `kits:crocellkit`; URL extraída do href da página:
  https://drumgizmo.org/kits/CrocellKit/CrocellKit1_1.zip
  (5.646.502.341 bytes). Download: `curl -C -` inicial + partes por
  HTTP range em paralelo (servidor limita ~0,15–0,27 MB/s por conexão;
  2 reinícios do serviço mataram os curls e as partes foram retomadas
  por range) p/ `fontes/metal-kit/`. **md5 confere com a wiki**:
  `fa2be0f847bcd8ddef3830c1523690d3`. Nada do zip executado; só
  WAV/XML/texto lidos (fotos `_pictures/` nem extraídas).
- Licença: wiki — "The CrocellKit drumkit is released under the
  Creative Commons Attribution 4.0 International License. When the
  samples are used in a composition, any context in which other
  credits (e.g. to performers) are presented must include an
  attribution." README.md no zip confirma CC-BY 4.0 e os papéis:
  kit de Andreas (Crocell), mic setup de Jacob Olsen (JBOSound),
  amostrado/preparado por Lars Muldjord. Atribuição no NOTICE +
  **"Drum samples provided by DrumGizmo.org"**.

## Conversão
- Leitor reutilizável `conversao/kits/otto/drumgizmo_reader.py`
  (documentado p/ Luzia reusar no Extreme — README da pasta);
  conversor `converter_otto.py metal --jobs 2`, mapeamento manual em
  `configs_otto.py` (METAL). Kit XML usado: `CrocellKit_full.xml`
  (default/small/tiny são subconjuntos).
- 758 WAVs **float32 48 kHz 15 canais** → stems FLAC **24 bits** por
  mic (FLAC não guarda float; quantização ≤1 LSB de 24 bits medida em
  amostra, sem clipping — pico máximo de stem na fonte −8,79 dBFS),
  **sem normalização/EQ/resample/trim**. Ordem dos canais no WAV vem
  do `filechannel` (alfabética), não da ordem do kit XML.
- 15 canais: Amb L/R (room estéreo), OH L/R (overhead estéreo),
  **OHCenter** (stem mono extra role overhead, gain −8), close de
  chimbal/ride/caixa topo+fundo/tom1/tom2/surdo1/surdo2/bumbo
  dentro+fora. Bleed = close das outras peças (main=false na fonte,
  conferido instrumento a instrumento). **Triggers: não há canal de
  trigger neste kit** (15 canais são todos microfones).
- Peças: 15 (bumbo pedal duplo L/R como articulações hit/left, caixa
  hit/rimshot/sidestick/rest, chimbal 6 articulações, 2 tons, 2
  surdos, **3 crashes** (CrashRXtra = crash3), ride+bell, **2 chinas,
  2 splashes**). Slots nas 14 strips: crash3/china2/splash2 ficam
  como peças extras sem slot (biblioteca de troca); cowbell e
  tambourine vazios. Tamanhos de casco/prato: fonte não informa =
  null, nada inventado.
- Variante `packs/metal-kit-sem-bleed` com **hardlinks locais
  declarados** + kit.json próprio.

## Camadas/RR reais medidos (antes de qualquer redução)
Fonte DGEdit sem grupos de velocity: powers formam rampa contínua
(caixa: 98 samples, power 0,0099→3,29). Conversão: **1 sample = 1
camada** (velocity do centro = 127·√(power/power_max)), merge só
onde a fronteira de velocity colapsa (viram RR da camada).
Total: **758 takes, 718 camadas, 27 articulações**. Por instrumento
(samples→camadas): caixa 98→75 (RR máx. 4 no topo denso), bumbo R
49→49, L 51→48, chimbal fechado 41→41, sem pedal 42→42, semi 36,
aberto 47→41, tom1 45→42, tom2 39→34, surdos 29/34, crash L/R/extra
25/21/8, ride 37, bell 18, china L/R 16/25, splash L/R 11/8.
**Redução NÃO aplicada** — é decisão de Gabriel com os números de
tamanho/RAM abaixo (ex.: sem bleed já cai p/ 884 MB; reduzir camadas
da caixa/chimbal é onde há gordura, se ele quiser).

## Números medidos
| | com bleed | sem bleed |
|---|---|---|
| peças/articulações/camadas/takes | 15/27/718/758 | idem |
| stems | 9.854 | 3.137 |
| áudio FLAC | 2.214.140.626 B (~2,21 GB) | 883.648.488 B (~884 MB) |
| RAM float32 (tudo) | 8.912,6 MB | 3.470,5 MB |
| RAM int16 (tudo) | 4.456,3 MB | 1.735,2 MB |

Por role (com bleed): bleed 1.330 MB (60%) · overhead 451 MB ·
room 302 MB · close 131 MB. Validação independente OK nos dois
packs. Conversão ~9,5 min (jobs=2, FLAC nível 5).

## Calibração de ganhos (método Studio, só gain_db; áudio intocado)
Mapa de mic: close 0 · kick-outside −3 · snare-bottom −5 ·
overhead −5 · oh-center −8 · room −5 · bleed −18. Pico do topo =
take mais forte da camada do topo (1 take/camada no formato wave —
ressalva: sem mediana de RR como no Studio).

| peça | gain | pico unity → com mapa → calibrado (alvo) |
|---|---|---|
| kick | +3,84 | −11,44 → −14,84 → −11,0 |
| snare | +3,90 | −9,89 → −14,40 → −10,5 |
| tom1/tom2 | −2,18/+1,10 | −9,82→−12,0 / −12,90→−11,8 |
| floor1/floor2 | +3,29/+1,59 | −14,79→−11,5 / −12,59→−11,0 |
| hihat | +6,82 | −22,82 → −16,0 |
| crash1/crash2 | +6,12/+8,13 | −18,62→−12,5 / −21,63→−13,5 |
| crash3 | **+12,00 (teto)** | −27,73 → **−15,73** (alvo −13,5 não atingido) |
| ride | +6,94 | −21,94 → −15,0 |
| china1/china2 | +8,11/+10,64 | −21,11→−13,0 / −23,64→−13,0 |
| splash1/splash2 | **+12,00 (teto)** | −31,11→**−19,11** / −28,96→**−16,96** (alvo −14) |

Trims: kick left −0,95 · rimshot −2,14 · sidestick +11,42 · rest
+2,33 · chimbal semi +0,04/open +0,15/pedal +6,36 · crash stopped
+0,96/−2,06 · ride bell −2,60. **Pior caso** (kick+snare+hihat
aberto+crash1+floor2 vel127, soma real): **−4,98 dBFS** calibrado
(unity −5,46; o kit nasce baixo, a calibração sobe sem clipar).
Splash/crash3 no teto de gain do método Studio: subir além de +12
levanta bleed/ruído junto — decisão de ouvido de Gabriel.

## Auto-conferência Tito/Severa
- Tito: 27 instrumentos da fonte = 27 articulações, nenhum fora;
  758 samples = 758 takes; md5/tamanhos/contagens medidos; sem-bleed
  validado à parte; peças extras sem slot declaradas.
- Severa: única aritmética é float32→FLAC24 declarada (≤1 LSB, sem
  clipping); bleed/OH center preservados; nenhuma redução escondida;
  atribuição completa + linha DrumGizmo.org. Ressalvas: calibração
  por take único do topo, splash/crash3 abaixo do alvo pelo teto,
  velocity por √(power) é mapeamento nosso (fonte não publica
  faixas) — Gabriel julga de ouvido.
