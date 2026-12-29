# OpenDrums — processor JUCE (fase 5 do MOTOR-NOVO)

28/12/2026 · Ciro + Vera/Luzia · Nada publicado, nenhum push. Liga o
núcleo (`../motor/`, C++17 puro, fases 1–2 verdes) ao host: **VST3 +
Standalone (+AU macOS)**, JUCE 8.0.9, stack do Mr. M. Editor é a
**interface final hospedada** (`../interface/RELATORIO-HOSPEDAGEM.md`):
Kit com browser lateral, Grooves v2, Mixer v5 e Settings ligados ao
motor; decisão estética final é de Gabriel.

## O que tem

- **`Source/Params.h`** — APVTS com **595 parâmetros** (IDs estáveis):
  16 canais de mixer (14 strips aprovadas + buses **Overhead/Room** com
  strip completa, proposta MOTOR-NOVO §6) × 31 (TRIM, fase, EQ 4 bandas
  Hz/dB/Q + BELL LF/HF, dynamics com attack contínuo **e** FAST, sends
  **Rev/Comp** pós-fader em seção própria, pan, **SOLO/MUTE**, fader
  −60…+6, rota `outMask` 25 destinos) + 14 slots × 5 (gain/tune/mics
  close/overhead/room) + bus Paralelo + bus Reverb (sala choice das
  8 salas + plate + gated, **sem mola**; `rev_return_db` é o knob de
  mix da tela do kit — um parâmetro só) + Master + globais (humanização,
  curva, CC do hi-hat, chick/splash, choke note-off).
- **TRIM 17 × 18 knobs** — variante de um flag: CMake
  `-DOPENDRUMS_ENABLE_TRIM=ON|OFF` (padrão ON). O parâmetro sempre
  existe; desligado, fica dormente no DSP e a tela final esconde o
  knob. Preset/automação não quebram nos dois sentidos. **Gabriel
  decide.**
- **`Source/MixerCore.h`** — mixer JUCE-free testável: cadeia
  TRIM→fase→EQ→comp→fader→mute/solo→pan→sends→rota, solo-safe nos
  returns, suavização ~10 ms, medidores atômicos (pico pré-fader, GR,
  master L/R, returns), saída até 16 canais (8 pares; master = canais
  1/2 com fader/DIM/MONO). Rota: bit0 master, bits1–8 pares 0–7,
  bits9–24 mono 0–15.
- **`Source/PluginProcessor.*`** — MIDI sample-accurate p/ o
  `DrumEngine`, audição por clique, convolução JUCE das IRs geradas
  pelo núcleo com **crossfade de ~50 ms** na troca de sala (duas
  convoluções), gate no tipo gated, Seco = bypass, debounce de
  size/pré-delay, latência declarada de 12 ms só com humanização de
  timing ligada (padrão desligada ao vivo, proposta §8).
- **Streaming com preload** (decisão Gabriel 28/12/2026, Bleed C +
  streaming; detalhe e números em `../STREAMING.md`) — padrão: preload
  de 150 ms/stem em RAM + cauda FLAC lossless sob demanda (cache
  64 MiB/kit). Parâmetro APVTS `load_all_ram` ("Load All Samples Into
  RAM", padrão desligado) nas Settings: ligar recarrega o kit atual
  tudo em RAM; entra no estado do host e no preset. Status nomeia modo
  e MB; `streamingInfo()` expõe residente × total/cache/underruns p/
  a tela de Settings.
- **Troca atômica de Rig** — pack carrega em thread própria
  (`loadKitAsync`), Rig novo publicado por ponteiro atômico; o engine
  antigo vira cauda (vozes terminam naturalmente) e é liberado fora da
  thread de áudio quando as vozes acabam. Troca de peça = recarga com
  `slotPieces` remapeado e validado por família.
- **`Source/Preset.h`** — preset **JSON versionado** (schema 1): kit
  (id+path), peças por slot e todos os parâmetros desnormalizados.
  ID desconhecido é ignorado e reportado; ausente mantém o corrente
  (migração N→N+1). Estado do host (ValueTree) guarda o mesmo +
  recarrega o kit ao abrir o projeto.
- **`Source/PluginEditor.h`** — hospeda `od::OpenDrumsEditor`
  (interface/) via `HostCallbacks` e injeta o Mixer: kit de fábrica
  pelo catálogo Bleed C (`Source/KitCatalog.h`: sem bleed preferido,
  com bleed opt-in nas Settings), kit importado (Meus kits) no motor,
  sala, knob de reverb do Kit em `rev_return_db`, volume/tuning e
  audition por zona da peça, troca de peça entre packs (Frankensnare/
  Hat/doadores, carga seletiva da peça), groove player (loop do `.mid`
  no motor, BPM/velocity/swing/humanize), MIDI Learn real (9 alvos,
  mapa de CC no estado do host), toggle streaming × tudo na RAM.
- **`Source/MixerPage.h`** — Mixer v5 em código JUCE ligado ao APVTS:
  14 strips + Overhead/Room + buses Comp/Reverb/Master, TRIM menor,
  dynamics 2×2, EQ concêntrico Hz/dB + Q, sends REV/COMP, SOLO/MUTE,
  OUT com popup das 25 rotas, medidores LEVEL/GR reais, fita crepe.
  Vetorial funcional, não o render aprovado — Gabriel julga.

## Build e teste

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
# offline, reaproveitando o JUCE já baixado do Mr. M:
#   -DOPENDRUMS_JUCE_DIR=~/workspace/minimoog-vst3/build/_deps/juce-src
../integracao/build_rapido.sh   # 1 build por vez, -j2 (RAM), caminho crítico
./build/test_processor   # pack sintético do motor; sem sample do clone
xvfb-run -a ./build/test_hosted_editor --screenshot ../interface/screenshots
xvfb-run -a ./build/test_hosted_editor --all-kits  # 11 kits + percussão no motor
```

## Ressalvas honestas

- Ao abrir sem kit, o editor carrega o Studio instalado; o pack
  `studio-kit-sem-bleed` ainda não existe, então o Studio carrega a
  variante com bleed (status nomeia). Build de release: passar
  `-DOPENDRUMS_DEV_PACKS_DIR=` vazio e embutir a biblioteca de grooves.
- Overhead/Room como strip completa e sala como parâmetro automatizável
  são **propostas** (decisões 1 e 7 do MOTOR-NOVO §13): a estrutura
  suporta return enxuto/estado sem mudar IDs.
- Dynamics tem attack contínuo (MOTOR) **e** FAST (MIXER-SSL): FAST
  força 0,1 ms. A tela final mostra um ou outro — Gabriel decide.
- Pan de slot (§11) ficou de fora: o pan da strip cobre. Nomeado p/
  Tito conferir.
- Damping do reverb é polo passa-baixas no return (aproximação), não
  regeneração de IR; largura é M/S no return.
- MIDI Learn e grooves player estão ligados; Check for Updates/Donate
  funcionais (release/Pages entram no ar na publicação). Groove
  sincroniza com BPM/transporte da DAW quando ela está tocando.
- No Seco o knob de mix não dosa o bus Room (decisão 4 pendente): hoje
  o return simplesmente silencia.
