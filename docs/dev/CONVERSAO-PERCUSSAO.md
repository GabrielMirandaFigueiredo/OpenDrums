# OpenDrums — conversão da percussão VCSL + FreePats

28/12/2026 · nada publicado, nenhum push.

## Autorização

Gabriel autorizou baixar/processar em 28/12 16:53 -03. Informado de que o
material baixado das fontes oficiais não passou na verificação de risco de
execução e que processar pode executar código mesmo parecendo áudio/texto,
respondeu às 16:55 -03: "Sim, autorizo processar mesmo assim".

## Licenças reconfirmadas nos arquivos baixados

- **VCSL** (Versilian Studios LLC): `LICENSE` = CC0 1.0 Universal; README
  confirma CC0, uso comercial sem royalties/crédito. Commit
  `7f9e4b50cf48d03092cbcb8091c77bc67cd81409`. Download seletivo
  (sparse-checkout) só dos instrumentos da lista: 366 WAV, ~205 MB.
- **FreePats World Percussion**: `LICENSE.txt` = CC0 1.0 Universal; README
  confirma CC0. Commit `e54eb2912a0d6d4444ab205d52f778e27da0fc96`.
  Ressalvas: `picture.jpg` é CC-BY 4.0 e **não entrou** no pack;
  claves/conga do FreePats são gravações VCSL — não duplicadas.

## Pack gerado — `packs/percussao/`

- **44 peças, 107 articulações, 178 camadas de velocity, 434 takes/stems.**
- **Tamanho: 54,9 MB. RAM float32 (tudo carregado): 252,0 MB;
  int16: 126,0 MB.**
- Conversão em 169,9 s (`conversao/converter_percussao.py`, tabela manual).
- Validação independente OK (`conversao/validar_pack.py`, adaptado para
  `mic_layout: close-only`): estrutura, JSON, FLACs, sha256 arquivo a
  arquivo conferem.
- Formato: `kit.json` + `audio/*.flac` + `LICENSE.txt` (as duas CC0) +
  `NOTICE.txt` + `manifest.sha256` + `relatorio-conversao.json`.
- 14 slots da cena principal nas strips 0–13 (cajón, quinto, conga, tumba,
  bongô macho/hembra, cowbell, agogô, maracas, claves, woodblock
  agudo/grave, cabasa, shaker); demais peças são biblioteca por troca.

## Regras aplicadas e divergências honestas

- Par estéreo único da fonte = stem `close` estéreo; mono = close mono.
  Sem overhead/room inventados; sala vem do reverb.
- Sem normalização/EQ/trim. Única conversão: FLAC lossless e resample
  48 kHz → 44,1 kHz em 171 stems (claps VCSL + FreePats) para sample rate
  único do pack; registrado por stem (`resampled_to_44100`).
- Velocity: camadas reais da fonte dividem 1..127 em faixas iguais;
  round-robins reais são os takes. Fonte sem camada = 1 camada, RR como
  takes (ex.: castanholas, maracas).
- Rótulos da fonte preservados onde ela não nomeia a articulação:
  congas/quinto/tumba `hit-n`/`hit-fm` (não assumido slap/abafado),
  darbuka VCSL `hit-1..5` sem rótulo + darbuka FreePats doum/tek/ka
  rotulada, triângulo `hit`/`hit-m`/`hit-fm`/`roll`.
- Woodblock: grave medido ~1365 Hz (camadas pp/mp/f/ff), agudo medido
  ~2846 Hz com **1 único sample** na fonte — lacuna registrada.
- Agogô grave tem v1–v2 (sem v3 na fonte); finger cymbals, 1 sample.
- Extras além das 30 peças reais do mapa de 38: cowbell 2, claves 2,
  güiro médio/golpe, shaker pequeno, tambourine 2, frame drum pequeno,
  bell tree, palmas, cajón flamenco, egg shaker, hand clap e tambourine
  FreePats — biblioteca por troca, sem custo de cena.
- **Não entram neste pack:** síntese aprovada (timbales, surdo, pandeiro,
  tamborim, cuíca, caixa de samba — integração ao motor é outra frente) e
  djembe (Swirly é brushes; decisão de Gabriel pendente).

## Demo de escuta

`demos/percussao-vcsl-freepats-demo.wav` — 107 articulações isoladas,
camada mais forte, take 1, 135,0 s, pico −1,0 dBFS, sem EQ/reverb/
compressão. Tempos e pico de fonte por articulação em
`demos/percussao-vcsl-freepats-demo.txt`. Escuta e julgamento: Gabriel.
