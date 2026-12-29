# OpenDrums — interface final hospedada no processor

28/12/2026 · Vera (controles/interface) + Luzia (materiais/luz) ·
**nada publicado, nenhum push.** Decisão de Gabriel aplicada:
**Bleed C + streaming**.

Screenshots reais do código (faixa inferior rotula todas):
`screenshots/hospedado-1-kit.png`, `hospedado-2-grooves.png`,
`hospedado-3-mixer-v5.png`, `hospedado-4-settings.png` — geradas pelo
selftest hospedado, não mockup.

## O que está ligado de verdade

- **Hospedagem**: `processor/Source/PluginEditor.h`
  (`OpenDrumsPluginEditor`) hospeda o mesmo `od::OpenDrumsEditor` do
  standalone via `HostCallbacks`; o editor placeholder saiu. Janela
  redimensionável 0,65×–1,6× com proporção fixa. Ao abrir sem kit,
  carrega o Studio instalado; estado/preset da DAW sincroniza
  kit/sala/reverb na tela (`syncFromHost`) e o banner de kit
  importado ausente/divergente continua valendo.
- **Kit (browser lateral aprovado)**: 11 kits + Percussão + "Meus
  kits" (SFZ) no topo carregam no motor via packs convertidos
  (`processor/Source/KitCatalog.h`: env `OPENDRUMS_PACKS_DIR`, pastas
  do instalador por SO e, só em dev, `OPENDRUMS_DEV_PACKS_DIR`).
  **Bleed C**: variante sem bleed preferida; com bleed só se for a
  única instalada ou se o usuário ligar "Kits com bleed" nas
  Settings. Kit não instalado vira banner nomeado, nunca silêncio
  fingido. Browser rola até o kit selecionado.
- **Troca de peça sonora**: caixa de outro kit (6, com sprite),
  **Frankensnare (17)** e **Hat With The Phat 20"** (normal e down)
  entram no Rig via `PieceSwap` — só a peça doadora é decodificada
  (carga seletiva nova no motor, `loadPack(..., onlyPieceIds)`),
  nunca a biblioteca inteira. Sprite de troca só onde já existia
  (caixa de kit, chimbal escalado); Frankensnare sem sprite, nomeado
  na tela.
- **Audition por zona no motor**: clique na cena/miniatura dispara
  `triggerAuditionArt` com candidatas por zona (aro→sidestick etc.);
  o status nomeia a articulação que realmente soou no kit vigente
  (inclusive percussão, resolvida pela strip). Volume/Tuning da peça
  vão aos parâmetros do slot.
- **Logo no topo** (onça Yaguareté) no mesmo lugar nas quatro telas,
  como no Mixer v5 aprovado; **knob de mix de reverb na tela Kit** ao
  lado do seletor de sala, ligado em `rev_return_db` (mesmo parâmetro
  do return do Mixer).
- **Grooves v2**: browser da biblioteca real (864 variantes) com
  play no motor — o `.mid` da variante toca em loop no processor
  (BPM/velocity/swing da tela, humanize nos parâmetros do motor,
  playhead vindo do motor) e arrastar MIDI p/ DAW continua.
- **Mixer v5 em código JUCE** (`processor/Source/MixerPage.h`):
  faceplate cinza chumbo sem madeira, TRIM menor (18 knobs), DYNAMICS
  2×2 + ON/FAST, EQ concêntrico Hz/dB + Q (HF vermelho, HMF verde,
  LMF azul, LF marrom) + BELL/ON, SENDS REV/COMP separados do PAN,
  SOLO/MUTE, caixa **OUT com popup checklist das 25 rotas**, fader
  longo com medidores LEVEL/GR reais ao lado, fita crepe com nome em
  cada strip; 14 strips + Overhead/Room + buses Comp/Reverb/Master
  com borda dourada, tudo ligado ao APVTS por attachments.
- **Settings**: MIDI Learn real (9 alvos; contínuos aplicam no APVTS,
  tocar/próximo kit/próxima sala viram ação do editor; mapa de CC
  persistido no estado do host), Meus kits com importação SFZ real
  (selecionar carrega o pack importado no motor), tamanho da
  interface, preferência de bleed, **streaming × tudo na RAM**
  (`load_all_ram` + linha de status residente/total/cache/underruns
  de `streamingInfo()`), Check for Updates/Donate nomeados como
  pendentes da página (nada no ar).

## Selftests

- `processor/build/test_hosted_editor --all-kits` (xvfb): **TODOS
  PASSARAM** — os 11 kits + percussão carregam no motor um a um
  (Studio com bleed; demais sem bleed) e a audition da caixa soa em
  todos (peak 0,20–0,35), troca Frankensnare+Hat, sala/reverb/tuning,
  groove soando, MIDI Learn, pack importado, screenshots.
  Achado corrigido no caminho: Jazz/Brushes/Naked não carregavam —
  stems `extra` (mics de ambiência nomeados) eram desconhecidos do
  loader; agora somam no bus Room com o ganho calibrado do pack
  (`motor/include/opendrums/pack.hpp`).
- Regressão: `test_processor` 72 verificações/0 falhas,
  `test_sfz_importer` 57/0, `--selftest` do standalone da interface
  verde. VST3 e Standalone compilam/linkam
  (`processor/build/OpenDrums_artefacts/Release/`).
- Nota de ambiente: a VM perdeu os headers de desenvolvimento X11
  (Xrandr/Xinerama/Xcursor) num restart; os CMakeLists detectam a
  ausência e compilam sem essas extensões opcionais do JUCE nesta
  máquina (CI com headers mantém o padrão).

## Pendências honestas

1. **Studio sem bleed não existe ainda** (`packs/studio-kit-sem-bleed`
   ausente): o kit padrão carrega a variante com bleed (status nomeia
   "(com bleed)"). Gerar o pack sem bleed é da frente de conversão;
   com streaming o custo de RAM caiu, mas o download do instalador
   continua 762 MB em vez de 318 MB.
2. **Presets**: seletor mostra os nomes do esquema proposto 6/kit
   (não aprovado) e ainda não aplica som — tooltip nomeia isso.
   Aplicar preset JSON existente é o próximo passo natural após a
   aprovação do esquema.
3. **Cenas**: combinação kit×sala sem render continua placeholder
   nomeado; sprites holdout, Frankensnare sem sprite de troca e
   percussão sem hit-test próprio seguem como no RELATORIO-KIT-REAL.
4. **Mixer em 1280×720 é denso** (19 strips): legível, mas o v5
   aprovado é quase quadrado — em 125–160% fica confortável. Se
   Gabriel quiser, a janela pode crescer de altura só na aba Mixer.
5. **Groove player** não sincroniza com o transporte da DAW (loop
   livre no BPM da tela) e o swing é atraso de semicolcheia ímpar
   simples; sincronia com host é passo seguinte.
6. **Updates/Donate** sem link real até a página publicar (QR
   Pix/Revolut padrão Mr. M).
7. Build de release precisa passar `-DOPENDRUMS_DEV_PACKS_DIR=`
   (vazio) e embutir a biblioteca de grooves como BinaryData — hoje
   os caminhos de dev apontam para a árvore do repositório.

## Correção 28/12 22:52–22:58 -03 (Gabriel: "o mixer está diferente do combinado")
Mixer refeito sobre os sprites fotorrealistas aprovados do v5
(`interface/assets/mixer-v5/strip-v5-seed{1,2,3}.png`, render Blender
sprites-v4) embutidos via BinaryData, com Caveat-Bold p/ a fita crepe.
Controles JUCE invisíveis mapeados nas coordenadas do render; só o
dinâmico é redesenhado (disco+traço do knob, anel Hz, LED, caixa OUT,
cap do fader com taper de console, meters LEVEL/GR, fita com nome à
mão). Buses Comp/Reverb/Master como strips completas com contorno
dourado, como no aprovado. Função mantida: 18 knobs, REV/COMP, OUT
checklist 25 rotas, meters ao lado do fader, logo no topo.
Botão "Audicionar peça" -> "Ouvir Peça" (Gabriel 22:56); tooltip e
cabeçalho "clique audiciona" -> "clique para ouvir"; restam só
comentários de código com "audiciona". Selftest hospedado: todos
passaram; screenshot nova em screenshots/hospedado-3-mixer-v5.png.
