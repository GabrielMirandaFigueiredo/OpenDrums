# mixer/ — esqueleto desenhável da tela Mixer SSL (Frente 4, 2ª rodada, 28/12/2026)

Componentes JUCE reais e compiláveis conforme [`../MIXER-SSL.md`](../MIXER-SSL.md),
com **desenho vetorial placeholder** (sem sprites do Blender ainda) e **sem
ligação com APVTS/core** — valores vivem nos componentes. Nada publicado/push.
Screenshot: [`esqueleto-mixer.png`](esqueleto-mixer.png) — **esqueleto, não é o
visual final** (rótulo também na faixa superior da imagem).

## Arquivos

- `MixerLayout.h` — grade da strip, cores e **decisões pendentes de Gabriel
  num único lugar** (topo do arquivo / `MixerOptions`): TRIM como 18º knob
  (`kDecisionShowTrim`), altura 768/880/956 (`kDecisionStripH`, default 880),
  faceplate cinza × azul-acinzentada, LF marrom × amarelo. Trocar a constante
  (ou passar `MixerOptions` ao construtor) muda a tela sem tocar nos componentes.
  Sem TRIM, a altura do slot vai para os medidores e a strip fica com 17 knobs.
- `MixerComponents.h/.cpp` — componentes:
  - `SpriteKnob` (placeholder vetorial): arrasto vertical (Shift = fino),
    scroll, Alt/duplo-clique = reset, tooltip com valor formatado.
  - `ConcentricEqKnob`: anel Hz + centro dB com hit-test por raio, Q menor em
    HMF/LMF, scroll = dB, Shift+scroll = Hz, cores por banda, escala silkscreen.
  - `LedMeter`: nível (verde/âmbar/vermelho) e GR (cima→baixo), escala impressa.
  - `BeigeButton`: bege com LED por função, hover/pressionado/latch/foco.
  - `SpriteFader`: taper de console por tabela (−60…+6 dB, 0 dB a 78% do curso),
    escala dos dois lados, cap bege com linha vermelha.
  - `RouteButton`: popup checklist das 25 rotas (Master/8 pares/16 mono),
    rótulo resumido ("MST", "MST+3/4"…). Limitação: menu fecha a cada clique.
  - `NamePlate`, `StripComponent` (14, ordem canônica; peça ausente apagada e
    inerte, CUT escurece), `BusStripComponent` (Paralelo com dynamics sem ON,
    Reverb só retorno, Master L/R + DIM/MONO propostos), `MixerView`
    (viewport horizontal das 14 strips, 3 buses fixos, laterais de madeira,
    ←/→ rolam uma strip, timer de medidores 30 Hz com fonte plugável).
- `harness/main.cpp` — monta a tela com valores de demonstração (china ausente,
  CUT/SOLO/Ø ativos), renderiza o PNG rotulado e confere soma das seções,
  conta de knobs e taper do fader.
- `CMakeLists.txt` — JUCE 8.0.9 via FetchContent, como no Mr. M.

## Compilar e rodar

```sh
cmake -S . -B build          # baixa JUCE 8.0.9; ou reuse um checkout local:
# cmake -S . -B build -DFETCHCONTENT_SOURCE_DIR_JUCE=/caminho/para/JUCE
cmake --build build -j4
xvfb-run -a ./build/mixer_harness esqueleto-mixer.png
```

(`xvfb-run` só é preciso em Linux sem display; o harness não abre janela.)

## O que falta (fora deste esqueleto)

1. **Decisões de Gabriel** (fila §10 da spec) — constantes já isoladas acima;
   também cores dos sends, DIM/MONO, CUT do paralelo, decay/pre-delay no mixer,
   comportamento do scroll sobre a strip.
2. **Sprites do Blender** (filmstrips de knob por cor, cap, botões, faceplate,
   madeira) trocando o desenho vetorial sem mexer na grade.
3. **Ligação real**: APVTS (IDs `stripNN_*`, `par_*`, `rev_*`, `master_*`),
   medidores do core (`takeStripPeak`, `stripGainReductionDb`, master L/R),
   ranges de `Compressor.hpp` a confirmar, medidores de retorno paralelo/reverb
   (core ainda não expõe — pendência de DSP, spec §9).
4. Escala 0,65×–1,6× da tela inteira, scrollbar discreta/mini-mapa, balão de
   valor ao arrastar fader/knob (hoje: tooltip), ordem de Tab/acessibilidade
   completa, popup de rotas que não fecha a cada clique.
