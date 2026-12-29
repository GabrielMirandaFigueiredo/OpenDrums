# Conversão-piloto — Studio Kit (DRSKit), 28/12/2026

Autorização de Gabriel registrada às 03:24 -03, após aviso de risco de
execução e pesquisa sem relatos de problema de segurança com o kit.
Fonte: `fontes/drskit-sfz` (sfzinstruments/DrumGizmo.DRSKit, CC-BY 4.0,
commit b01448990a31f722542f1812e56159a97a6a2a82). Nada publicado/push.

## Resultado

- Pack gerado em `packs/studio-kit`: **761.993.678 bytes (~762 MB)**,
  9 peças, 35 articulações, 172 camadas, 463 takes, 5.093 stems,
  44,1 kHz / 24 bits, sem normalização/EQ/trim.
- Por role: bleed 444,0 MB · overhead 126,6 MB · room 123,5 MB ·
  close 64,4 MB. **Sem bleed: 318,0 MB** (o bleed é 58% do pack).
- RAM se carregar tudo em float32: **2.414,5 MB com bleed;
  922,3 MB sem bleed**; int16: 1.207,2 MB com bleed.
- 926 stems estéreo (overhead/room) verificados lossless por hash de PCM.
- Validação independente OK (estrutura, JSON, FLACs, alinhamento, sha256)
  em 2min45s.
- Prova de render com o motor: 42 eventos, 30 takes, 330 FLACs lidos,
  10,70 s de áudio, pico cru +5,64 dBFS (calibração de ganhos ainda
  provisória), trim de −6,64 dB na prova → pico final −1,00 dBFS.
  Tempo da prova 263 s e RSS máx. 216 MB — dominado por decodificar via
  ffmpeg arquivo a arquivo (harness), não pelo motor.
- Tempo de conversão: **32min15s** nesta máquina (1,5 CPU), incluindo
  medir 6.019 arquivos-fonte, escrever 5.093 stems e verificar lossless.
  Cache de medições gravado (`conversao/.medicoes-drskit.json`); reruns
  pulam a medição.

## Correções feitas no conversor durante a piloto

1. Parser SFZ: opcodes colados no valor anterior
   (`seq_length=1seq_position=1`, `hivel=$v41hamp_velcurve_1=...`)
   agora são separados antes do parse.
2. Bug de paralelização: `_merge`/`_check` locais não eram pickláveis
   (falha após a medição); viraram funções de módulo.
3. Medição com numpy + cache por path/tamanho/mtime.

## Extrapolação para os 11 kits (premissas explícitas)

Premissas: tamanhos-fonte do INVENTARIO-SAMPLES.md §219; razão
pack/fonte medida aqui = 762/754 ≈ **1,01 com bleed** e
318/754 ≈ **0,42 sem bleed**, válida para fonte já em FLAC;
Crocell/Aasimonster são zip WAV multicanal — FLAC por mic estimado em
40–60% do zip (estimativa, não medição); bleed proporcional ao DRSKit
só nos kits multi-mic grandes (Karoryfer têm menos mics, então o
"sem bleed" deles cai menos).

- Kits com fonte FLAC (9 dos 11): fonte somada ≈ 6,07 GB →
  pack ≈ **6,1 GB com bleed / ≈ 2,6 GB sem bleed**.
- Crocell + Aasimonster (WAV): fonte ≈ 7,7 GB → pack estimado
  **3,1–4,6 GB**.
- **Total 11 kits: ≈ 9–11 GB com bleed; ≈ 4–6 GB sem bleed**
  (fora Frankensnare, Hat e percussão). Instalador único nesse tamanho
  é decisão de projeto: download por kit ou pacote enxuto sem bleed
  são as saídas óbvias para Gabriel decidir.
- RAM por kit carregado: ordem de 0,9–2,4 GB em float32 nos kits
  multi-mic grandes; um kit por vez na memória.

## Ressalvas

- Slots vazios no Studio Kit: tom2, splash, china, cowbell, tambourine
  (a fonte não tem; entram por troca de peça de outros kits/bibliotecas).
- Pico cru da prova +5,64 dBFS: **calibrado em 28/12/2026** (ver
  `CALIBRACAO-GANHOS.md`): pior caso vel127 a −2,66 dBTP, groove a
  −5,02 dBFS, sem trim escondido.
- Tempo de conversão é desta VM com 1,5 CPU; na máquina de Gabriel
  deve ser bem menor. Conversão é etapa de build, não do usuário.
