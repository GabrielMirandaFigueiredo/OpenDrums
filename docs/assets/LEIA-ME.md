# Assets da página de download

- `logo-yaguarete.svg`, `pix-qr.svg`, `revolut-qr.svg` — SVG de verdade (texto).
- `preview-*.svg` — wrappers SVG com a imagem WebP embutida em base64
  (960×540), padrão Mr. M: o conector de push do GitHub só aceita UTF-8,
  então binário não entra direto no repositório.

## Demos de áudio — fora do repositório (pendente)

Os players de kit da página (`../index.html`) apontam para
`assets/NN-<kit>.mp3` (13 demos, ~8,6 MB no total, 192 kbps). Esses MP3
**não estão neste repositório** pelo limite de tamanho/UTF-8 do push.
Opções para ligar os players, a decidir antes de divulgar a página:

1. adicionar os `.mp3` a `docs/assets/` por git direto ou upload web
   (binário, fora do conector); ou
2. publicar os demos como assets de uma release e ajustar os caminhos
   `audio:` em `index.html` para as URLs da release.

**Exceção — Garage Kit:** a demo `11-shittykit.mp3` não deve ser
publicada antes da decisão de Gabriel sobre os pedidos extras do autor
do ShittyKit além da CC BY 4.0 (ver `../../NOTICE.md`, seção 4). O mesmo
vale para o pack convertido do Garage e para qualquer WAV/XML original:
nada disso está neste repositório.
