// OpenDrums — Mixer SSL: componentes JUCE desenháveis (ESQUELETO funcional)
// Spec: ../MIXER-SSL.md (§6 componentes, §5 parâmetros, §7 comportamento).
//
// Estado: desenho VETORIAL placeholder (sem sprites do Blender ainda), sem
// ligação com APVTS/core — valores vivem nos componentes (0..1 / dB) para o
// harness renderizar e para testar interação. A ligação real entra trocando
// setValue01/value01 por attachments, sem mexer na grade (MixerLayout.h).
// Decisões pendentes de Gabriel: MixerOptions em MixerLayout.h (único lugar).
#pragma once

#include <juce_gui_basics/juce_gui_basics.h>
#include <functional>
#include <memory>
#include "MixerLayout.h"

namespace od::mixer_ui {

namespace L = mixer_layout;
inline juce::Colour col(L::Rgb c) { return juce::Colour(c.r, c.g, c.b); }

// ---------------------------------------------------------------------------
// Knob cilíndrico com tampa colorida (placeholder vetorial do SpriteKnob).
// Arrasto vertical, scroll, Alt-clique ou duplo-clique = reset ao default.
class SpriteKnob : public juce::Component, public juce::SettableTooltipClient {
public:
    SpriteKnob(juce::String caption, L::Rgb capColour,
               float default01 = 0.5f, std::function<juce::String(float)> format = {});
    void setValue01(float v);
    float value01() const { return value_; }
    void setCapColour(L::Rgb c) { cap_ = c; repaint(); }
    void paint(juce::Graphics&) override;
    void mouseDown(const juce::MouseEvent&) override;
    void mouseDrag(const juce::MouseEvent&) override;
    void mouseDoubleClick(const juce::MouseEvent&) override;
    void mouseWheelMove(const juce::MouseEvent&, const juce::MouseWheelDetails&) override;
private:
    juce::String caption_;
    L::Rgb cap_;
    float value_, default_;
    float dragStartValue_ = 0.0f;
    std::function<juce::String(float)> format_;
    void refreshTooltip();
};

// ---------------------------------------------------------------------------
// Conjunto concêntrico de EQ estilo SSL: anel externo = Hz, centro = dB,
// Q menor ao lado nas bandas médias (HMF/LMF). Hit-test por raio decide qual
// gira. Scroll = dB; Shift+scroll = Hz; Alt/duplo-clique reseta a parte.
class ConcentricEqKnob : public juce::Component {
public:
    enum class Band { Hf, Hmf, Lmf, Lf };
    ConcentricEqKnob(Band band, const L::MixerOptions& options);
    void setValues(float freq01, float gain01, float q01 = 0.5f);
    float freq01() const { return freq_; }
    float gain01() const { return gain_; }
    float q01()    const { return q_; }
    void paint(juce::Graphics&) override;
    void mouseDown(const juce::MouseEvent&) override;
    void mouseDrag(const juce::MouseEvent&) override;
    void mouseDoubleClick(const juce::MouseEvent&) override;
    void mouseWheelMove(const juce::MouseEvent&, const juce::MouseWheelDetails&) override;
private:
    enum class Part { None, Ring, Centre, Q };
    Band band_;
    L::Rgb cap_;
    bool hasQ_;
    float freq_ = 0.5f, gain_ = 0.5f, q_ = 0.5f;
    Part dragPart_ = Part::None;
    float dragStartValue_ = 0.0f;
    juce::Point<float> centre() const;
    juce::Point<float> qCentre() const;
    Part partAt(juce::Point<float>) const;
    float& valueRef(Part);
    float defaultFor(Part) const;
};

// ---------------------------------------------------------------------------
// Botão bege com LED embutido (ON/FAST/BELL/Ø/CUT/SOLO/DIM/MONO).
// Estados: repouso/hover/pressionado/latch/desabilitado (spec §4).
class BeigeButton : public juce::Button {
public:
    BeigeButton(juce::String label, L::Rgb ledColour);
    void paintButton(juce::Graphics&, bool highlighted, bool down) override;
private:
    L::Rgb led_;
};

// ---------------------------------------------------------------------------
// Coluna de LEDs: nível (baixo->cima, verde/âmbar/vermelho) ou gain
// reduction (cima->baixo, âmbar/vermelho). Escala silkscreen ao lado.
class LedMeter : public juce::Component {
public:
    enum class Mode { Level, GainReduction };
    explicit LedMeter(Mode mode, juce::String caption);
    void setLevelDb(float db);        // Level: -60..+3
    void setReductionDb(float db);    // GR: 0..-20 (negativo = redução)
    void paint(juce::Graphics&) override;
private:
    Mode mode_;
    juce::String caption_;
    float levelDb_ = -60.0f, reductionDb_ = 0.0f;
};

// ---------------------------------------------------------------------------
// Fader longo vertical, escala impressa -60..+6 dB (tabela de taper de
// console), cap bege. Arrasto, scroll, Alt/duplo-clique = 0 dB.
class SpriteFader : public juce::Component, public juce::SettableTooltipClient {
public:
    explicit SpriteFader(float defaultDb = 0.0f);
    void setDb(float db);
    float db() const { return db_; }
    void paint(juce::Graphics&) override;
    void mouseDown(const juce::MouseEvent&) override;
    void mouseDrag(const juce::MouseEvent&) override;
    void mouseDoubleClick(const juce::MouseEvent&) override;
    void mouseWheelMove(const juce::MouseEvent&, const juce::MouseWheelDetails&) override;
    static float dbTo01(float db);
    static float dbFrom01(float v01);
private:
    float db_, defaultDb_;
    juce::Rectangle<float> trackArea() const;
    void setFromY(float y);
};

// ---------------------------------------------------------------------------
// Botão-plaqueta de saída -> popup checklist das 25 rotas do core
// (Master, 8 pares estéreo, 16 mono; outMask aceita vários destinos).
// Bit 0 = Master, bits 1..8 = pares 1/2..15/16, bits 9..24 = mono 1..16.
class RouteButton : public juce::Component {
public:
    RouteButton();
    void setMask(juce::uint32 mask);
    juce::uint32 mask() const { return mask_; }
    juce::String summary() const;
    void paint(juce::Graphics&) override;
    void mouseDown(const juce::MouseEvent&) override;
private:
    juce::uint32 mask_ = 1u; // só Master (kDefaultRoute)
};

// Plaqueta com nome da peça; peça ausente = "—" e strip apagada/inerte.
class NamePlate : public juce::Component {
public:
    explicit NamePlate(juce::String label);
    void setPresent(bool present);
    void paint(juce::Graphics&) override;
private:
    juce::String label_;
    bool present_ = true;
};

// ---------------------------------------------------------------------------
// Uma channel strip completa (17 knobs; 18 com TRIM — decisão pendente).
class StripComponent : public juce::Component {
public:
    StripComponent(int index, const L::MixerOptions& options = {});
    void setPresent(bool present);
    bool present() const { return present_; }
    int knobCount() const; // p/ conferir 17 × 18 no harness
    // Valores de demonstração p/ screenshot (sem core ligado).
    void setDemoState(float levelDb, float grDb, float faderDb);
    void paint(juce::Graphics&) override;
    void resized() override;
    // Acesso p/ harness/teste de interação (attachments entram aqui depois).
    SpriteKnob& panKnob() { return pan_; }
    SpriteFader& fader() { return fader_; }
    BeigeButton& cutButton() { return cut_; }
    BeigeButton& soloButton() { return solo_; }
    BeigeButton& phaseButton() { return phase_; }
private:
    int index_;
    L::MixerOptions opt_;
    bool present_ = true;
    LedMeter level_, gr_;
    std::unique_ptr<SpriteKnob> trim_; // só existe se options.showTrim
    SpriteKnob dynThr_, dynRatio_, dynMakeup_, dynRelease_;
    BeigeButton dynOn_, dynFast_;
    ConcentricEqKnob hf_, hmf_, lmf_, lf_;
    BeigeButton hfBell_, lfBell_, eqOn_;
    SpriteKnob sendRev_, sendPar_, pan_;
    BeigeButton phase_, cut_, solo_;
    RouteButton route_;
    SpriteFader fader_;
    NamePlate plate_;
    juce::Rectangle<int> section(int idx) const;
};

// ---------------------------------------------------------------------------
// Bus fixo à direita: Paralelo (dynamics sem ON + retorno + GR), Reverb
// (retorno; sala fica no topo), Master (L/R + fader; DIM/MONO propostos).
class BusStripComponent : public juce::Component {
public:
    enum class Kind { Parallel, Reverb, Master };
    BusStripComponent(Kind kind, const L::MixerOptions& options = {});
    void setDemoState(float levelDb, float grDb, float faderDb);
    void paint(juce::Graphics&) override;
    void resized() override;
private:
    Kind kind_;
    L::MixerOptions opt_;
    LedMeter levelL_, levelR_; // R só no Master; nos outros vira GR/nível
    std::unique_ptr<SpriteKnob> dynThr_, dynRatio_, dynMakeup_, dynRelease_;
    std::unique_ptr<BeigeButton> dynFast_, dim_, mono_;
    SpriteFader fader_;
    NamePlate plate_;
    juce::Rectangle<int> section(int idx) const;
};

// ---------------------------------------------------------------------------
// Tela Mixer: viewport horizontal com as 14 strips + 3 buses fixos +
// laterais de madeira. Timer de medidores ~30 Hz (fonte plugável; sem core
// ligado, mantém os valores de demonstração).
class MixerView : public juce::Component, private juce::Timer {
public:
    explicit MixerView(const L::MixerOptions& options = {});
    // Fonte de medidores futura: (stripIndex, levelDb&, grDb&) por tick.
    std::function<void(int, float&, float&)> meterSource;
    StripComponent& strip(int i) { return *strips_[(size_t) i]; }
    BusStripComponent& bus(int i) { return *buses_[(size_t) i]; }
    void scrollToStrip(int i);
    void paint(juce::Graphics&) override;
    void resized() override;
    bool keyPressed(const juce::KeyPress&) override;
private:
    void timerCallback() override;
    L::MixerOptions opt_;
    juce::Viewport viewport_;
    juce::Component stripRow_; // conteúdo rolável: 14 strips lado a lado
    std::unique_ptr<StripComponent> strips_[L::kStripCount];
    std::unique_ptr<BusStripComponent> buses_[L::kBusCount];
};

} // namespace od::mixer_ui
