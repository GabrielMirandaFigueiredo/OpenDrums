# Checklist leve — pacote para teste no REAPER

Preparado em 28/12/2026 às 22:16 (-03), enquanto Vera/Luzia e Ciro seguem
na interface/build. É trabalho de conferência documental: não dispara build,
render nem validação pesada e não disputa RAM com o caminho crítico.

## Antes de empacotar

- [ ] Testes da interface hospedada e do processor verdes no mesmo build.
- [ ] VST3 recompilado depois da integração; registrar data/hora e hash.
- [ ] Screenshots reais das 4 telas conferidos contra o binário empacotado.
- [ ] Studio é o kit padrão, sem bleed; demais kits e percussão são opcionais.
- [ ] Descoberta dos packs funciona sem caminho absoluto da máquina de trabalho.
- [ ] Streaming com preload do ataque ativo; opção de carregar tudo nas Settings.
- [ ] Kit importado por SFZ carrega; ausência do pack cai para Studio com aviso.
- [ ] Presets empacotados são os 74 medidos, com o gate de true-peak registrado.
- [ ] Saídas múltiplas do Mixer e arrastar MIDI dos Grooves conferidos.
- [ ] LICENSE/NOTICE e créditos por kit acompanham o pacote.
- [ ] Nada publicado/push antes da aprovação de Gabriel.

## Redistribuição sem disputar RAM/build

- Presets e Bleed C já fecharam; os donos não recebem build paralelo novo.
- A conferência final Tito/Severa dessas frentes fica na fila do marco
  “VST3 pronto”, quando houver um único artefato para julgar.
- Zico/coordenação aguarda Vera/Luzia e Ciro; silêncio do coordenador não é
  frente parada, é espera pelos filhos ativos.
