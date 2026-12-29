# Assets da página de download

- `logo-yaguarete.svg`, `pix-qr.svg`, `revolut-qr.svg` — SVG de verdade (texto).
- `preview-*.svg` — wrappers SVG com a imagem WebP embutida em base64
  (960×540), padrão Mr. M: o conector de push do GitHub só aceita UTF-8,
  então binário não entra direto no repositório.

## Demos de áudio — MP3 via .b64 (ligado em 29/12/2026)

Os players de kit da página (`../index.html`) apontam para
`assets/NN-<kit>.mp3`. Como o push do conector só aceita UTF-8, os MP3
vivem aqui como `*.mp3.b64` (13 demos, ~6,7 MB de MP3 a 192 kbps;
percussão 160 kbps, cortada em 80 s com fade) e o workflow
`.github/workflows/pages.yml` decodifica `.b64 -> .mp3` antes de publicar
no GitHub Pages. Fonte: WAVs reais de `demos/kits`, `demos/candidatos` e
`demos/percussao-vcsl-freepats-demo.wav` (samples reais, sem síntese;
estrutura: golpes isolados por peça + levada a partir de 8,15 s).

**Garage Kit:** incluído — Gabriel decidiu em 29/12/2026 o Garage como
download opcional separado com os originais do ShittyKit e descrição das
modificações (ver `../../NOTICE.md`, seção 4).
