# Grooves do OpenDrums

- `*.json` + `*.mid.b64` (raiz) — as 18 levadas-fonte.
- `humanizados/` — as mesmas 18 com humanização (JSON + MIDI em `.mid.b64`;
  o CMake decodifica para a pasta de build, ver `../tools/decode_assets.py`).
- `biblioteca.tar.gz.b64` — biblioteca do browser: **864 variantes**
  (36 famílias × 8 seções × 3 variantes; 1.729 arquivos JSON+MIDI +
  `index.json`), empacotada num único arquivo texto porque o push do
  repositório só aceita UTF-8 e tem teto de arquivos por snapshot.
  O CMake extrai para `<build>/decoded/grooves/biblioteca/`.
  Estrutura e contagem: `biblioteca-MANIFEST.md`.
- Geradores: `build_grooves.py`, `build_biblioteca.py`,
  `verify_biblioteca.py`.

Licença dos grooves: [licença a definir pelo autor] (ver `../README.md`).
