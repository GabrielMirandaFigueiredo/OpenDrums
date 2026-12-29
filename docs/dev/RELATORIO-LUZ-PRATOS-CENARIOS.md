# OpenDrums — foco visual antes de subir (Gabriel 28/12 23:02–23:06)

Zico liderando Otto (modelagem), Luzia (materiais/luz), Vera (posições/controles),
Dora (referências), Tito (conferência), Heitor e Severa (julgamento).
**Nada publicado/push. GitHub espera a aprovação visual do Gabriel.**

## Diagnóstico (antes)

- Pratos: bronze saturado (0.72, 0.45, 0.13) com bump de ruído escala 55 /
  força 0.55 → leitura de "folha de ouro amassada"; perfil de 6 pontos sem
  cúpula legível, sem sulcos concêntricos, china igual a crash.
- Luz: key frontal + spots azuis saturados + Filmic Medium High Contrast →
  peles e pratos estourados, fundo lavado de azul, cortina rosa, cascos sem
  faixa de reflexo (luz pontual não desenha especular alongado).
- Resolução: cenas da interface em 1280×720 JPG ~100 KB e sprites ~150 px,
  exibidos até 1,6× (2048 px) → upscale borrado no tamanho máximo.
- Cenários: salas corretas mas vazias/pouco personalizadas.

## O que mudou

### Pratos (`blender/pratos_luz.py`, compartilhado por kits/Sala Grande/salas)
- Perfil por tipo: crash, ride (cúpula maior), hi-hat (arco plano), splash,
  china com flange virada para cima; 128 segmentos.
- Bronze B20 dessaturado com variantes por caráter do kit: polido
  (Studio/Arena/Naked), tradicional (Jazz/Brushes), escuro
  (Unruly/Metal/Extreme), gasto (Rusty/Vintage/Garage).
- Sulcos concêntricos de torno (bump + roughness, máscara fora da cúpula),
  martelamento raso em duas escalas + deformação geométrica < 0,5 mm só no
  arco; cúpula mais polida que o arco; anisotropia 0,45; borda fina com bevel.
- Posições/ergonomia aprovadas mantidas (pratos baixos e perto do kit).

### Iluminação e reflexos
- Softboxes emissivos invisíveis para a câmera (topo, tiras laterais, frente
  baixa): faixa especular alongada em casco laqueado, cromo e prato.
- Key quente lateral maior e mais suave, fill frio fraco, rim azul
  dessaturado e mais fraco, spots da sala/cortina reduzidos, névoa mais fina.
- AgX no lugar de Filmic Medium High Contrast (highlight com gradiente,
  sem mancha branca); peles/cortina/poltronas escurecidas; cromo mais polido;
  piso menos especular (some o risco de luz no palco).
- Salas: Estúdio Principal mais claro; Igreja/Estádio menos estourados;
  softboxes em todas as salas com intensidade por ambiente.

### Cenários detalhados por lugar (`cena_salas.py`)
- **Garagem**: bancada com pegboard de ferramentas (chaves, chaves de fenda,
  martelo, caixa de ferramentas), pneus empilhados, **roda de carro**
  encostada com aro/raios, escada, skate, capacete, galão, prateleiras,
  guitarra + baixo + amps + pedalboard, placa GARAGEM.
- **Clube**: bar com prateleiras de garrafas, banquetas e copos; mais mesas
  e cadeiras (laterais), globo espelhado, posters, neon circular, cardápio,
  guitarra/baixo/amps/teclado no palco, plantas.
- **Seco (booth)**: fone no suporte, estante de partitura, violão, placa
  REC, relógio, mesinha com água/caderno, cabo enrolado.
- **Estúdio Pequeno**: guitarra, violão, baixo, amp, teclado, pedalboard,
  estante de livros/discos, disco de ouro, luminária de piso, cases.
- **Estúdio Principal**: piano de cauda, rack com 3 guitarras + baixo,
  amps, teclado, rack outboard com LEDs, disco de ouro ×2, placa ON AIR,
  sofá, luminária lava, planta.
- **Igreja**: tubos de órgão, piano, violão/amp/teclado, hinários nos
  bancos, banners, flores, candelabros, cruz no altar.
- **Estádio**: line array + subwoofers, truss, barreiras, bandeiras, placas
  laterais, guitarra/baixo/amps/teclado.
- **Sala Grande**: estantes/cadeiras de orquestra, contrabaixo, violão,
  amps discretos, ribalta.
- Sem marcas de terceiros; kit legível e câmera aprovada mantidos.

### Resolução HD (plano medido)
- Uso máximo da interface: 1280×720 × 1,6 = **2048×1152**. Alvo: render
  2560×1440 → asset 2048×1152 (downscale = antialiasing), WebP/JPG q90+.
- Sprites de peça: regenerar em 2–3× do tamanho de exibição pelo pipeline
  holdout existente (`sprites-pipeline/`), mantendo manifesto/frações.
- Regeneração completa dos assets só depois da aprovação visual (evita
  renderizar 19 cenas HD duas vezes na máquina de 4 núcleos/8 GB).

## Previews para julgamento
- `luz-pratos-v2/antes/` × `luz-pratos-v2/depois/`: Studio, kits
  (Metal/Jazz/Naked/Arena), salas e percussão em render real Cycles.
- Contact sheets antes/depois + zoom em prato/casco no tamanho de uso.
- Painel: `painel-progresso-2306-visual.png`.

## Ressalvas honestas
- Render é o gargalo: máquina disputada com build; previews em 20–32
  samples com denoiser (final HD em samples maiores).
- Decoração é procedural de baixo polígono: lê bem no tamanho de uso,
  não é asset fotorrealista de close.
- Assets HD e sprites ainda não regenerados — aguardam aprovação.

## Julgamento interno (Tito/Heitor/Severa + checklist Dora)
- Checklist mensurável da Dora aplicado: cúpula 20-30% do diâmetro, sulcos
  3-12% de variação, martelamento 2-5% irregular com 30-50% de área lisa,
  highlight estourado <1-2%, bronze dourado-acastanhado.
- Severa reprovou o PRIMEIRO render rápido (640x360, sem névoa, exposição
  antiga): pratos bege foscos, luz chapada, fundo lavado. Correções aplicadas
  depois disso: exposição -0.28, key/fill reduzidos, softboxes mais fracos,
  bronze polido mais profundo. Os previews finais desta pasta já são pós-correção.
- Ressalva que permanece para o Gabriel julgar: sulcos/martelamento leem
  melhor no zoom do que no tamanho de uso; cortina da Sala Grande ainda é o
  fundo mais chapado; roda de carro da Garagem fica parcialmente atrás do amp.
