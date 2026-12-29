# OpenDrums — brief visual aprovado
28/12/2026 · decisão de Gabriel · conceito congelado em `aprovado/conceito-3-sala-grande-aprovado-2026-12-28.webp` (mockup gerado, não screenshot do plugin)

## Direção escolhida
- **Conceito 3 — Sala grande** como cenário/luz principal: palco de teatro, plateia vazia ao fundo, cortina vermelha distante, spotlights com névoa leve, rim light azul frio contra luz quente no kit.
- Perspectiva: câmera atrás e um pouco acima do banco, olhando por cima do kit para o cenário (referência enviada por Gabriel em 28/12/2026). Banco e pedal do bumbo no primeiro plano inferior; caixa à esquerda do centro; dois tons de rack; dois surdos à direita; chimbal à esquerda; crashes/ride acima; estantes de microfone ao redor.
- Kit de referência do conceito: cascos de maple vermelho laqueado com veio visível, ferragens cromadas, peles porosas com marcas de baqueta, pratos de bronze martelados. Sem marcas/logotipos de terceiros; marca Yaguareté Audio.
- Troca de peça visível: cada peça intercambiável é sprite renderizado na mesma câmera/luz, casando acabamento, cor e tamanho ao trocar.
- Cenário muda conforme o reverb: mesma câmera e kit, cenário e iluminação trocam por sala. Salas a refazer (visual e som): garagem, estúdio pequeno/médio/grande, club pequeno/médio/grande, sala grande/palco (principal), estádio — lista final a confirmar com Gabriel.
- Conceitos 1 (estúdio) e 2 (garagem) ficam como referência para os cenários de reverb correspondentes, na mesma linguagem.

## Pipeline (know-how do Mr. M)
- Otto: modelagem 3D do kit, peças e cenários no Blender. Vera: controles renderizados. Luzia: materiais e iluminação. Dora: referências medidas. Ciro: integração JUCE (hit-test mapeado, animação de golpe, interface redimensionável). Tito testa; Heitor e Severa julgam cada tarefa e o conjunto — exceto decisões estéticas que Gabriel reservar ("Eu julgo").
- Preview rápido antes de render pesado; folha de referência medida; checklist visual; comparativo A/B; estado aprovado congelado antes de alterar; screenshot real do código para aprovação de Gabriel antes de qualquer push visual. Mockup nunca é apresentado como plugin.
- Orçamento em % do limite semanal; nunca gastar tokens adicionais; informar % ao final de cada resposta.

## Interface (decisão de Gabriel, 28/12/2026)
- **Interface 2 — browser lateral** escolhida entre três mockups (minimalista, browser lateral, faixa de mixer inferior), congelada em `aprovado/interface-2-browser-lateral-2026-12-28.webp`.
- Barra superior fina escura translúcida: abas Kit, Grooves, Mixer, Settings; seletor de sala (reverb) no topo direito, com knob de mix de reverb ao lado na tela do kit para dosar a quantidade sem abrir o mixer (pedido de Gabriel em 28/12/2026).
- Painel esquerdo (~1/5 da largura): lista de kits, miniaturas de peças para troca, Volume e Tuning da peça selecionada embaixo.
- Cena ocupa os 4/5 direitos; vidro escuro com acento âmbar quente. Pacote herdado do Mr. M: presets, Settings com MIDI Learn, Check for Updates, Donate com xicrinha, redimensionável.

## Decisões sonoras registradas (28/12/2026)
- Retirar kits sintéticos. Kits abertos melhores aprovados como direção: Swirly Drums, Virtuosity Drums, Frankensnare, CrocellKit (conferir licença de cada um antes de incluir).
- Motor novo: microfones separados por peça, choke, hi-hat contínuo por CC, humanização.
- Apagar toda a biblioteca de grooves/intros/viradas MIDI e refazer do zero.
- Reverbes refeitos em cenário e som.
- Gravar kits próprios: não é possível atualmente; quem sabe um dia.
- Tela Mixer como console analógica fotorrealista (decisão de Gabriel em 28/12/2026): faceplates de metal escuro, laterais de madeira, VU meters analógicos iluminados, knobs físicos de EQ (tampas coloridas) e compressor por canal, pan, botões mute/solo iluminados, faders longos com escala impressa e plaquetas com nome do canal. Sem glassmorphism nessa tela; o vidro translúcido fica nas telas Kit/Grooves.
- Refinamento do Mixer (Gabriel, 28/12/2026): channel strip por channel strip, mais parecido com uma SSL 9000 — faceplate azul-acinzentada clara, medidor LED no topo, seção Dynamics (threshold/ratio/attack/release), Equalisation de 4 bandas com knobs coloridos clássicos (vermelho/amarelo/verde/azul), pan, botões CUT e SOLO iluminados e fader longo com escala; plaqueta com nome do canal. Sem logo/marca de terceiros no produto final.
