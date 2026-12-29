# OpenDrums — manual do plugin

<!-- OpenDrums (Yaguareté Audio) — manual em desenvolvimento; itens [PENDENTE]/[PENDING]/[PENDIENTE] só viram promessa na primeira release. Screenshots reais substituem os placeholders; mockup nunca é apresentado como plugin. -->

<p align="center"><b>Yaguareté Audio</b></p>

<p align="center"><b>Download: <a href="https://gabrielmirandafigueiredo.github.io/OpenDrums/">página de instalação</a></b> [PENDENTE: links ativos na primeira release]</p>

> **[PENDENTE: screenshot real — tela Kit, Studio Kit na Sala Grande]**
> `docs/images/kit-sala-grande.png`

O **OpenDrums**, da **Yaguareté Audio**, é uma bateria acústica virtual
(VST3 + standalone [PENDENTE: confirmar formatos finais, incl. AU no macOS])
feita a partir de gravações reais de kits abertos, com percussão, salas que
mudam cenário e som juntos, grooves humanizados e uma mesa de mixagem de
console analógica clássica. A câmera fica atrás e um pouco acima do
banquinho, olhando por cima do kit para o cenário: você vê a bateria como o
baterista vê. Ao abrir, o plugin mostra o kit na **Sala Grande** (palco de
teatro, cortina vermelha, plateia vazia); trocar de sala troca o cenário
inteiro, a luz e o reverb ao mesmo tempo.

São **11 kits de bateria**, bibliotecas de troca de caixa e de chimbal,
**36 instrumentos de percussão** mais duas bibliotecas de percussão, **8
salas** e dois reverbs de efeito no mixer (plate e gated). Cada kit tem
visual próprio sobre uma base compartilhada — cor, acabamento e tamanho na
tela acompanham a peça real que foi gravada — e trocar uma peça troca o que
você vê e o que você ouve.

Não há kits sintéticos nem drum machines eletrônicas no OpenDrums: tudo aqui
é bateria e percussão acústicas (com uma parte da percussão brasileira
sintetizada pela própria Yaguareté Audio onde não havia gravação aberta —
ver [Percussão](#percussão) e [Créditos e licenças](#créditos-e-licenças-dos-samples)).

## Sumário

- [Instalação (Windows, Linux e Mac)](#instalação-windows-linux-e-mac)
- [Início rápido: primeiro som em 1 minuto](#início-rápido-primeiro-som-em-1-minuto)
- [A tela Kit e o browser lateral](#a-tela-kit-e-o-browser-lateral)
- [Os 11 kits](#os-11-kits)
- [Troca de peças: caixas e chimbal](#troca-de-peças-caixas-e-chimbal)
- [Percussão](#percussão)
- [Salas e reverbs](#salas-e-reverbs)
- [Grooves humanizados](#grooves-humanizados)
- [Mixer: a console](#mixer-a-console)
- [Presets](#presets)
- [MIDI, MIDI Learn e Settings](#midi-midi-learn-e-settings)
- [Atualizações (Check for Updates)](#atualizações-check-for-updates)
- [Créditos e licenças dos samples](#créditos-e-licenças-dos-samples)
- [Apoiar o projeto (Donate)](#apoiar-o-projeto-donate)
- [Ressalvas honestas](#ressalvas-honestas)

## Instalação (Windows, Linux e Mac)

[PENDENTE: links dos instaladores, versão e tamanhos — dependem da conversão
dos samples e da primeira release. Nenhum número de tamanho/espaço em disco é
prometido neste rascunho.]

O OpenDrums instala o plugin **e** a biblioteca de samples. Reserve espaço em
disco para os dois: [PENDENTE: espaço total instalado, por sistema].

### Windows

1. Baixe e rode o instalador **[PENDENTE: nome final, ex. `OpenDrums-Windows-Installer.exe`]**.
   Ele instala o plugin em `C:\Program Files\Common Files\VST3`, o standalone
   e os samples em [PENDENTE: pasta final], com desinstalador.
2. Alternativa portátil: [PENDENTE: confirmar se haverá zip portátil e como os
   samples acompanham].
3. Na sua DAW, reescaneie os plugins VST3 e insira o **OpenDrums** numa track
   de instrumento/MIDI. Na lista da DAW ele aparece como **"OpenDrums"**, do
   fabricante **Yaguareté Audio**.
4. Sem DAW: abra o standalone pelo menu Iniciar e escolha sua interface de
   áudio/MIDI nas opções de áudio dele.

> O instalador do Windows não tem assinatura digital [PENDENTE: confirmar na
> release], então o SmartScreen pode avisar na primeira execução.

### Linux (Debian/Ubuntu e portátil)

1. **`.deb`**: baixe **[PENDENTE: nome final, ex. `OpenDrums-Linux.deb`]** e
   instale com `sudo apt install ./OpenDrums-Linux.deb`. O VST3 vai para
   `/usr/lib/vst3` e os samples para [PENDENTE: pasta final].
2. **Portátil**: descompacte **[PENDENTE: nome final, ex. `OpenDrums-Linux.tar.gz`]**
   e rode `./install.sh` dentro da pasta — instala só para o seu usuário, sem
   sudo: VST3 em `~/.vst3` e samples em [PENDENTE: pasta final].
3. Reescaneie os plugins VST3 na sua DAW e insira o **OpenDrums**.

### Mac (macOS)

1. Baixe **[PENDENTE: nome final, ex. `OpenDrums-macOS.pkg` / `.dmg`]** e siga
   o instalador. Ele instala o VST3 em `/Library/Audio/Plug-Ins/VST3`
   [PENDENTE: confirmar AU em `/Library/Audio/Plug-Ins/Components`], o
   standalone em `/Applications` e os samples em [PENDENTE: pasta final].
   [PENDENTE: confirmar binário universal Apple Silicon + Intel.]
2. **Aviso importante:** o instalador **não é assinado nem notarizado** pela
   Apple (o projeto não tem conta Apple Developer) [PENDENTE: confirmar na
   release], então o Gatekeeper pode bloquear a primeira abertura. Se
   acontecer: clique com o botão direito no arquivo → **Abrir**, ou libere em
   **Ajustes do Sistema → Privacidade e Segurança → "Abrir mesmo assim"**.
3. Reescaneie os plugins na sua DAW e insira o **OpenDrums**.

## Início rápido: primeiro som em 1 minuto

1. Insira o OpenDrums numa track e toque: ao abrir, ele já vem com um kit
   pronto na **Sala Grande**. Clique nas peças do kit na tela — cada peça
   soa (e se move) ao clique; a força do clique vira velocidade
   [PENDENTE: confirmar comportamento final do clique].
2. No painel lateral esquerdo, troque de **kit** e ouça o mesmo groove em
   outra bateria.
3. No topo direito, troque de **sala**: o cenário, a luz e o reverb mudam
   juntos. Dose a quantidade de reverb no **knob ao lado do seletor de
   sala**, sem abrir o mixer.
4. Abra a aba **Grooves**, escolha uma levada e aperte o play: ela toca com
   humanização (dinâmica e microtiming de baterista, não grade robótica).
5. Abra a aba **Mixer** e misture como numa console: fader, pan, EQ e
   compressor por canal, com os retornos de reverb e de compressão paralela
   à direita.

Se não sair som: confira se a track está armada para MIDI (ou clique direto
nas peças), o volume master no Mixer e se nenhum canal está em MUTE/SOLO
esquecido.

## A tela Kit e o browser lateral

> **[PENDENTE: screenshot real — browser lateral com lista de kits e peças]**
> `docs/images/browser-lateral.png`

A interface tem uma barra superior fina e escura com as abas **Kit**,
**Grooves**, **Mixer** e **Settings**, o seletor de sala no topo direito e o
knob de mix de reverb ao lado dele. Nas telas Kit e Grooves, o painel
lateral esquerdo (cerca de 1/5 da largura, vidro escuro com acento âmbar)
é o browser: lista de kits, miniaturas das peças para troca e, embaixo,
**Volume** e **Tuning** (afinação) da peça selecionada. A cena do kit ocupa
o restante da janela. A janela é redimensionável [PENDENTE: faixa final de
escala].

Trocar de peça é visível: a peça nova entra na mesma câmera e luz, com cor,
material e tamanho próprios — uma caixa de outra cor aparece de outra cor, e
o chimbal de 20" da biblioteca aparece grande de verdade.

## Os 11 kits

Cada kit é uma bateria real gravada com microfones separados (close,
overhead e sala como buses do mixer, nos kits multi-mic), com camadas de
velocidade e round-robins das gravações originais. O caráter abaixo é o da
gravação de origem; os presets de fábrica mostram cada kit em vários
contextos (ver [Presets](#presets)).

| Kit | Visual | Caráter |
|---|---|---|
| **Studio Kit** | Vermelho laqueado, caixa cromada | Estúdio versátil pop/rock, multi-mic. O kit da cena de abertura |
| **Arena Kit** | Azul profundo, configuração maior, 3 tons | Rock de arena, multi-mic |
| **Rusty Kit** | Marrom ferrugem gasto, anos 80 | Rock/indie com caráter; baquetas, vassourinhas e maços |
| **Unruly Kit** | Verde-oliva sujo e desgastado | Lo-fi/indie alto e sujo |
| **Jazz Kit** | Madeira natural clara, kit menor | Jazz com baquetas, multi-mic |
| **Brushes Kit** | Âmbar quente, kit pequeno | Vassourinhas: bossa, jazz, indie folk |
| **Metal Kit** | Preto fosco, pedal duplo, mais pratos | Metal, multi-mic |
| **Extreme Kit** | Grafite com detalhes vermelhos escuros | Death metal extremo |
| **Naked Kit** | Branco cru / natural sem acabamento | Estúdio alternativo, multi-mic |
| **Vintage Kit** | Dourado envelhecido anos 70 | Lo-fi close-mic [PENDENTE: crash/ride do Vintage — a gravação de origem não tem crash/ride próprios; os pratos que completam o kit serão de outra biblioteca aberta e creditados peça a peça] |
| **Garage Kit** | Kit pequeno gasto de garagem | Cru, sem processamento — a garagem de verdade |

Além dos 11 kits, há um **preset de mix Worship** (não é um kit de samples
novo): curadoria de peças dos kits acima com presets de mixer/EQ/reverb para
worship/pop brasileiro, visual branco perolado como identidade do preset, sem
download extra.

## Troca de peças: caixas e chimbal

> **[PENDENTE: screenshot real — biblioteca de caixas no browser]**
> `docs/images/biblioteca-caixas.png`

- **Biblioteca de caixas** — 17 caixas de tamanhos variados para trocar em
  qualquer kit, cada uma com cor, material e tamanho próprios na tela.
- **Biblioteca de chimbal** — um chimbal montado com dois rides de 20", com
  12 articulações, para trocar no chimbal de qualquer kit. Na tela ele
  aparece no tamanho real de 20": é um chimbal grande e pesado, e soa como
  tal.

A peça trocada entra no canal correspondente do mixer, com o mesmo EQ,
compressor e sends que você já tinha ajustado [PENDENTE: confirmar
comportamento final ao trocar de peça].

## Percussão

> **[PENDENTE: screenshot real — cena de percussão]**
> `docs/images/percussao.png`

A percussão tem cena própria, na mesma câmera e luz do kit: **36
instrumentos**, nem todos visíveis ao mesmo tempo — cena principal fixa,
estante/mesinha com os pequenos e biblioteca por troca de peça visível.

- **Cena principal:** cajón, quinto, conga, tumba, bongôs (macho e hembra),
  timbales agudo e grave, surdo, cowbell, agogô, pandeiro, tamborim e
  maracas — com articulações próprias (aberto/abafado/slap nas congas,
  grave/slap/tap no cajón, pele/cáscara/aro nos timbales etc.).
- **Estante e mesinha:** claves, woodblocks agudo e grave, cabasa, güiros
  curto e longo, shaker, tambourine meia-lua, triângulo, castanholas.
- **Biblioteca por troca:** darbuka, frame drum/bendir, ocean drum, djembe,
  cuíca (subida/descida), caixa de samba de 12", brake drum, mark tree,
  finger cymbals, vibraslap, flexatone, ratchet, slapstick e sleigh bells.

Mais duas bibliotecas aprovadas entram na percussão:

- **Tambores ganenses bobobo e cajón** (biblioteca de percussão).
- **Percussão de objetos**: tronco, cadeira, palma, estalo, obturador de
  câmera, vidro, xícara e caneca — para a levada que pede o som da cozinha,
  não o do estúdio.

A percussão é híbrida: a maioria dos instrumentos são gravações reais abertas
(CC0); onde não havia gravação aberta — timbales, surdo, pandeiro, tamborim,
cuíca e caixa de samba — o som é síntese própria da Yaguareté Audio, sem
sample de terceiro. As fontes, peça a peça, estão em
[Créditos e licenças](#créditos-e-licenças-dos-samples).

## Salas e reverbs

> **[PENDENTE: screenshots reais — o mesmo kit nas 8 salas]**
> `docs/images/salas/*.png`

Cada sala muda **cenário, luz e som juntos**, na mesma câmera atrás do kit.
O reverb de cada sala é convolução com impulso gerado/modelado pela
Yaguareté Audio (sem impulso de terceiros), somado aos microfones de sala e
overhead do próprio kit.

| Sala | Cenário | Som | Uso |
|---|---|---|---|
| **Seco** | Booth pequeno de estúdio: paredes de placas acústicas e difusores de madeira, carpete, janelinha para a técnica | Sem reverb de sala; só microfones próximos e overhead | Programar, mixar do zero, som íntimo |
| **Garagem** | Tijolos, luz âmbar, janela azul do entardecer | Curto e brilhante, reflexões rápidas de parede dura | Ensaio, rock cru; o Garage Kit em casa |
| **Estúdio Pequeno** | Sala tratada de madeira clara, painéis acústicos, luz neutra | Controlado, cauda curta e escura | Pop, worship, gravação limpa |
| **Estúdio Principal** | Madeira quente, janela para a técnica | Amplo e musical | O som clássico de disco |
| **Clube** | Palco pequeno, mesas e luzes coloridas de casa de show | Vivo, reflexões laterais marcadas | Ao vivo pequeno, jazz e blues |
| **Sala Grande** | Palco de teatro, plateia vazia, cortina vermelha, névoa leve | Grande e quente | A sala-assinatura do plugin; é a que abre por padrão |
| **Igreja** | Nave de pedra, vitrais, luz entrando de lado | Longo e difuso, graves longos | Worship, baladas, percussão ambiente |
| **Estádio** | Arena aberta à noite, arquibancada e refletores | Enorme, com ecos discretos de arquibancada | Rock de arena, Metal e Extreme |

Dois reverbs de efeito vivem no mixer, sem trocar o cenário:

- **Plate** — placa clássica de estúdio, densa e brilhante, para caixa e
  para a levada inteira.
- **Gated** — reverb com gate anos 80, cauda cortada; o parceiro natural dos
  presets Vintage e do Rusty Kit.

Não há reverb de mola (spring) no OpenDrums — foi testado e retirado.

Controles por sala: quantidade (mix), tamanho, pré-delay, amortecimento de
agudos e graves, e nível dos microfones de sala separado do reverb
[PENDENTE: confirmar quais controles ficam expostos na interface final]. Na
tela do kit, o **knob de mix de reverb ao lado do seletor de sala** dosa a
quantidade sem abrir o mixer. No Seco, esse knob não tem reverb de sala para
dosar: a sala é seca de propósito.

## Grooves humanizados

> **[PENDENTE: screenshot real — tela Grooves]**
> `docs/images/grooves.png`

A aba **Grooves** traz **18 levadas** (2 por estilo), cada uma com as seções
que uma música pede: **intro, verso, refrão e virada**. As levadas foram
feitas para soar como baterista, não como grade: a humanização trabalha
dinâmica por peça, microtiming por estilo, variação correlacionada entre as
peças e as camadas reais de velocidade dos kits — a mesma levada não sai
idêntica a cada volta [PENDENTE: confirmar controles finais de
humanização/Feel expostos na tela Grooves].

Você pode tocar os grooves dentro do plugin para compor e arrastar o MIDI
para a sua DAW [PENDENTE: confirmar arrastar-e-soltar de MIDI e exportação
na versão final], ou tocar o kit com seu controlador/bateria eletrônica: o
motor tem choke de pratos e hi-hat contínuo por CC [PENDENTE: confirmar mapa
MIDI/notas final e publicar a tabela aqui].

## Mixer: a console

> **[PENDENTE: screenshot real — tela Mixer]**
> `docs/images/mixer.png`

A tela Mixer é a exceção visual do plugin: nada de vidro translúcido — é uma
**console analógica clássica de grande formato**, gasta de estúdio, com
desgaste natural de décadas, laterais de madeira e **fita crepe com o nome
de cada canal escrito à mão**. É linguagem visual de console clássica; não é
produto de nenhum fabricante de consoles e não usa logo de terceiros.

- **1 canal por strip, 1 fader por strip**: 14 strips (bumbo, caixa, tons,
  surdo, chimbal, crashes, ride, splash, china, cowbell, tambourine
  [PENDENTE: confirmar lista/ordem final das strips, incl. como overhead e
  sala aparecem]) com rolagem horizontal, e **3 buses fixos à direita**,
  sempre visíveis: **Paralelo** (compressão paralela), **Reverb** (retorno)
  e **Master**.
- **Dynamics por canal**: compressor com threshold, ratio, makeup e release,
  botões ON e FAST (attack rápido) e medidor de redução de ganho.
- **EQ de 4 bandas** com knobs concêntricos: o anel externo gira a
  frequência (Hz), o centro gira o ganho (dB) e, nas bandas médias, um knob
  menor ajusta o Q. Bandas altas e baixas alternam entre shelf e bell.
- **Sends em seção própria**, separados do pan: **Rev** (para o reverb) e
  **Comp** (para a compressão paralela), cada um com seu knob.
- **Pan**, inversão de fase, **SOLO** e **MUTE** iluminados, medidores LED de
  nível e de redução de ganho no topo da strip e **faders longos** com
  escala impressa.
- Peça que o kit não tem: a strip continua no lugar, apagada — a posição dos
  canais é memória muscular e não muda de kit para kit.

[PENDENTE: decisão de Gabriel — TRIM de entrada no topo da strip (18º knob)
ou strip com 17 knobs; altura final da tela Mixer; controles extras do
Master. Este manual não promete nenhum deles até a decisão.]

## Presets

[PENDENTE: esquema final de presets aguardando aprovação — a proposta é 6
presets de fábrica por kit (66 nos 11 kits). Os nomes abaixo são exemplos da
proposta, não lista final.]

Cada kit nasce com presets de fábrica usando compressor, EQ, reverbs e os
microfones de sala/overhead embutidos — por exemplo Natural, Punch, Sala
Grande, Seco, Vintage e um preset de gênero por kit (Worship no Studio,
Bossa no Brushes, Blast no Extreme). Cada preset de fábrica é renderizado e
medido sem clipping antes de entrar.

Um preset guarda: peças escolhidas (incl. caixa/chimbal trocados), volumes,
afinação, faders e pans, níveis de microfone close/overhead/sala, EQ e
compressor por canal e nos buses, sala/reverb e quantidade, e humanização.
Presets seus salvam por cima, como no Mr. M [PENDENTE: confirmar pastas,
formato de exportar/importar e comportamento final da barra de presets].

## MIDI, MIDI Learn e Settings

- **MIDI Learn**: clique com o botão direito em qualquer controle → *MIDI
  Learn* → mexa um knob/fader do seu controlador: aquele CC passa a comandar
  o parâmetro. A tela **Settings** mostra e edita todos os CCs atribuídos
  (digite o número, *Learn* ou *Clear* por parâmetro). O mapa fica salvo no
  projeto da DAW, não nos presets [PENDENTE: confirmar CCs reservados e
  detalhes finais, no padrão do Mr. M].
- **Settings**: ajustes do músico que não entram nos presets [PENDENTE:
  lista final — no padrão do Mr. M: curva de velocidade, afinação geral,
  qualidade/CPU, ganho de saída].
- **Automação**: os controles do mixer e da tela do kit são parâmetros
  automatizáveis da DAW [PENDENTE: confirmar lista/nomes finais].
- **Bateria eletrônica/controlador**: choke de pratos e hi-hat contínuo por
  CC [PENDENTE: mapa de notas final].

## Atualizações (Check for Updates)

O botão **Check for Updates** verifica — **só quando você clica**, sem
checagem automática em segundo plano — se há uma versão mais nova. Se houver,
ele mostra a versão e um resumo das novidades e pergunta antes de qualquer
coisa: só com a sua confirmação ele baixa o instalador do seu sistema e abre
o instalador. Ao final, feche a DAW para concluir e reabra o plugin. Sem
conexão, ele apenas avisa — nada é baixado nem alterado. [PENDENTE: confirmar
repositório/URL oficiais do OpenDrums; nenhum link é prometido neste
rascunho.]

## Créditos e licenças dos samples

O OpenDrums usa gravações de bateria e percussão de autores que as liberaram
sob licenças Creative Commons. Os samples foram convertidos, recortados,
remapeados e mixados a partir dos canais de microfone originais para este
plugin. **Nenhum autor abaixo endossa o OpenDrums ou a Yaguareté Audio.**
O texto completo, com fonte e modificações de cada kit, está no arquivo
**NOTICE** instalado com o plugin [PENDENTE: caminho/nome final] e na tela
About/Créditos. Resumo:

**Agradecimento:** obrigado ao **SFZ Instruments** e à **comunidade SFZ**
([sfzinstruments.github.io/drums](https://sfzinstruments.github.io/drums/)),
que mantêm o catálogo e os repositórios de onde vieram vários destes kits
(Studio, Arena, Rusty, Unruly, Jazz, Brushes, Naked, Vintage, Frankensnare,
The Hat With The Phat e Gogodze Phu Vol I) em formato SFZ aberto. Este
agradecimento soma-se aos créditos por kit/autor abaixo.

**CC BY 4.0 — atribuição obrigatória**
(https://creativecommons.org/licenses/by/4.0/)

- Studio Kit: **DRSKit**, da equipe DrumGizmo, kit emprestado por Jes Eiler
  (DRSDrums); porte SFZ de kinwie.
- Arena Kit: **MuldjordKit**, de Lars Muldjord / equipe DrumGizmo; porte SFZ
  de kinwie.
- Metal Kit: **CrocellKit**, da equipe DrumGizmo — kit de Andreas (Crocell),
  microfones de Jacob Olsen (JBOSound), amostragem de Lars Muldjord.
  [PENDENTE: confirmar grafias/papéis no download final.]
- Extreme Kit: **The Aasimonster**, da equipe DrumGizmo (kit da banda DIE /
  Execution Room). O canal de sample do módulo de trigger e os canais de
  trigger do pacote original foram omitidos.
- Naked Kit: **Naked Drums**, de Wilkinson Audio; versão SFZ de kinwie.
- Garage Kit: **ShittyKit**, de Herr Doktor Sardonicus [PENDENTE: confirmar
  forma do crédito]. [PENDENTE: pedidos extras do autor além da CC BY —
  decisão de Gabriel antes de qualquer redistribuição.]
- Percussão de objetos: **Sommerhack 2016 Kit**, de DrumGizmo.org.

> **Drum samples provided by DrumGizmo.org.** Se você publicar música feita
> com os kits DrumGizmo e houver créditos do álbum, inclua essa linha nos
> créditos.

**CC0 1.0 — crédito voluntário** (a licença não exige atribuição;
https://creativecommons.org/publicdomain/zero/1.0/)

- Rusty Kit: **Big Rusty Drums** — Karoryfer Samples
- Unruly Kit: **Unruly Drums** — Karoryfer Samples
- Jazz Kit: **Virtuosity Drums** — Versilian Studios LLC e Karoryfer Lecolds,
  tocado por Austin McMahon
- Brushes Kit: **Swirly Drums** — Karoryfer Samples
- Vintage Kit: **Gogodze Phu Vol II** — Karoryfer Samples [PENDENTE: pratos
  emprestados, a decidir e creditar]
- Biblioteca de caixas: **Frankensnare** — Karoryfer Samples
- Biblioteca de chimbal: **The Hat With The Phat** — Karoryfer Samples
- Percussão: **Gogodze Phu Vol I** — Karoryfer Samples; **VCSL** — Versilian
  Studios LLC; **FreePats World Percussion** — Xavimart, Gonzalo e Roberto
  (claves/conga da VCSL)

Parte da percussão brasileira é síntese própria do OpenDrums, sem samples de
terceiros. Material Creative Commons é fornecido "como está", sem garantia
dos licenciantes. [PENDENTE: licença do próprio OpenDrums — código, presets,
grooves, síntese e arte — decisão de Gabriel.]

## Apoiar o projeto (Donate)

Se o OpenDrums te ajudou a fazer música, considere apoiar o desenvolvimento —
cada contribuição ajuda a manter os plugins da Yaguareté Audio gratuitos. O
botão **Donate** na barra superior abre as opções: **Pix** (Brasil) e
**Revolut** (fora do Brasil). [QR Pix e link Revolut na página de download, seção #apoio]

## Ressalvas honestas

- **Rascunho**: este manual foi escrito antes da primeira release. Tudo que
  está marcado [PENDENTE] — links, versão, tamanhos, formatos, mapa MIDI,
  esquema de presets, controles finais — só vira promessa depois de
  confirmado no produto. Screenshot de verdade substitui cada placeholder;
  mockup nunca é apresentado como plugin.
- **Tamanho**: a biblioteca de samples é grande por natureza (kits multi-mic
  com camadas reais). O tamanho final do instalador e o espaço instalado só
  serão anunciados com os números da conversão na mão.
- **Instaladores sem assinatura**: Windows (SmartScreen) e macOS (Gatekeeper,
  sem notarização) podem avisar na primeira abertura, como explicado na
  instalação [PENDENTE: confirmar na release].
- **Nome e fabricante**: o produto se chama **OpenDrums**, da **Yaguareté
  Audio**. A console do Mixer segue a linguagem visual das consoles
  analógicas clássicas de grande formato, sem logo nem endosso de nenhum
  fabricante.
- **Licenças**: nenhuma redistribuição dos samples acontece antes de as
  confirmações de licença do NOTICE estarem fechadas (incl. os pedidos
  extras do autor do Garage Kit e o uso somente das releases CC0 atuais das
  bibliotecas que já tiveram outra licença).


## Downloads e kits (Bleed C)

Os packs de samples **não vivem neste repositório** (são gigabytes): são
downloads selecionáveis por kit, publicados como assets de release. O
instalador principal traz o plugin + **Studio Kit sem bleed** incluso
(≈331 MB); cada kit extra tem pacote `-sem-bleed` (padrão) e, quando a
fonte tem vazamento entre microfones, pacote `-com-bleed` opt-in. Nomes
dos instaladores principais: `OpenDrums-Windows-Installer.exe`,
`OpenDrums-macOS.pkg` e `OpenDrums-Linux.deb` (+ `.dmg`/tar portátil).
Página de download: https://gabrielmirandafigueiredo.github.io/OpenDrums/
[PENDENTE: links ativos na primeira release.]

## Compilar do código-fonte

Requer CMake ≥ 3.22, compilador C++17 e Python 3 (decodifica os assets
`.b64` versionados — imagens, fonte, MIDI e a biblioteca de grooves —
para a pasta de build; padrão Mr. M). O JUCE 8.0.9 é baixado na
configuração, ou aponte `-DOPENDRUMS_JUCE_DIR=<pasta>` para uma cópia local.

```sh
cmake -S processor -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target OpenDrums_VST3 OpenDrums_Standalone
# macOS: some o alvo OpenDrums_AU
```

Estrutura: `motor/` (núcleo C++ sem JUCE), `processor/` (plugin JUCE),
`interface/` (editor), `mixer/`, `grooves/` (18 levadas + biblioteca de
864 variantes em `biblioteca.tar.gz.b64`), `presets/` (JSON), `conversao/`
(scripts que geram os packs a partir das fontes), `instaladores/` +
`.github/workflows/` (Windows Inno, Linux .deb+tar, macOS .pkg+.dmg,
release por tag `v*`) e `docs/` (página de download). Sem os packs, o
plugin compila e abre, mas não tem kit para tocar: os packs vêm dos
assets de release ou da conversão local (`conversao/`).

## Licença

Samples de terceiros: ver [NOTICE.md](NOTICE.md) (CC BY 4.0 com atribuição
obrigatória e CC0 com crédito voluntário; agradecimento ao SFZ Instruments
e à comunidade SFZ). Licença do código/presets/grooves/arte do próprio
OpenDrums: **[licença a definir pelo autor]** — ainda não há arquivo
`LICENSE` neste repositório.

---

*Versões deste manual: Português (este arquivo) · [English](README.en.md) ·
[Español](README.es.md) [PENDENTE: confirmar nomes finais dos arquivos].*
