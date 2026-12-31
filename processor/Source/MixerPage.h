// OpenDrums — tela Mixer: console aprovado por Gabriel (v5, 28/12/2026)
// usando os SPRITES FOTORREALISTAS renderizados em Blender
// (mixer/sprites-v4, seeds 1-3 = desgaste não padronizado) como
// faceplate de cada strip — nada de visual vetorial genérico.
// Placa chumbo escura quente, knobs bege altos com disco colorido e
// traço radial alinhado, silkscreen densa com escalas, fita crepe
// rasgada com nome à mão (Caveat, caneta azul) embaixo de cada strip,
// sem lateral de madeira, logo Yaguareté na barra superior (editor).
// Função mantida: 18 knobs/strip (TRIM menor; DYNAMICS 2x2 + ON/FAST;
// EQ 4 bandas concêntrico anel=Hz centro=dB, Q nos médios, BELL HF/LF;
// SENDS REV/COMP em seção separada do PAN; MUTE/SOLO; caixa OUT com
// popup checklist das 25 rotas; fader longo com taper de console e
// medidores LEVEL/GR ao lado). 16 canais + buses Comp/Reverb/Master
// fixos à direita, estes como strips completas iguais às aprovadas,
// com contorno dourado. Sem marca de terceiros.
//
// Como funciona: o sprite aprovado é o fundo; por cima, só o que é
// dinâmico é redesenhado na mesma linguagem do render — disco do knob
// + traço na posição real do parâmetro, LED dos botões, texto da caixa
// OUT, cap do fader, segmentos dos medidores e a fita crepe. A fita
// mora numa faixa ABAIXO do sprite/curso do fader (correção v0.1.7:
// ela cobria o cap ao baixar o volume). Comp/Reverb/Master: mesma
// forma entre si, placa de metal um pouco mais clara que os canais
// (véu quente sobre o sprite + contorno dourado). Os
// controles JUCE invisíveis ficam mapeados nas coordenadas do render
// (mundo Blender: placa 0,96 x 9,6, origem no centro).
#pragma once

#include "PluginProcessor.h"
#include "BinaryData.h"

namespace odproc {
namespace mixerdetail {

inline juce::String U(const char* s) { return juce::String::fromUTF8(s); }

// ---- assets embutidos (sprites aprovados + fonte da fita) ----
inline const void* assetData(const char* filename, int& size) {
    for (int i = 0; i < BinaryData::namedResourceListSize; ++i)
        if (juce::String(BinaryData::originalFilenames[i]) == filename)
            return BinaryData::getNamedResource(
                BinaryData::namedResourceList[i], size);
    size = 0;
    return nullptr;
}
inline juce::Image stripSprite(int seed) {
    static juce::Image cache[3];
    const int idx = ((seed % 3) + 3) % 3;
    if (!cache[idx].isValid()) {
        int size = 0;
        const auto name =
            "strip-v5-seed" + juce::String(idx + 1) + ".png";
        if (auto* data = assetData(name.toRawUTF8(), size))
            cache[idx] = juce::ImageCache::getFromMemory(data, size_t(size));
    }
    return cache[idx];
}
inline juce::Font tapeFont(float height) {
    static juce::Typeface::Ptr face;
    if (face == nullptr) {
        int size = 0;
        if (auto* data = assetData("Caveat-Bold.ttf", size))
            face = juce::Typeface::createSystemTypefaceFor(data, size_t(size));
    }
    if (face != nullptr)
        return juce::Font(juce::FontOptions(face).withHeight(height));
    return juce::Font(juce::FontOptions(height).withStyle("Bold Italic"));
}

// Coordenadas do render aprovado (strip_ssl_v4.py) -> retângulo local.
inline juce::Rectangle<int> worldRect(juce::Rectangle<int> strip, float cx,
                                      float cy, float w, float h) {
    const float sx = float(strip.getWidth()) / 0.96f;
    const float sy = float(strip.getHeight()) / 9.6f;
    return {strip.getX() + int((cx - w / 2.0f + 0.48f) * sx),
            strip.getY() + int((4.8f - (cy + h / 2.0f)) * sy),
            juce::jmax(2, int(w * sx)), juce::jmax(2, int(h * sy))};
}

// Taper de console do fader (escala impressa no sprite):
// +6 / 0 / -5 / -10 / -20 / -40 / -inf em sextos do curso.
inline float faderDbToFrac(float db) { // 0 = topo, 1 = fundo
    static constexpr float pts[][2] = {{6, 0}, {0, 1.0f / 6}, {-5, 2.0f / 6},
                                       {-10, 3.0f / 6}, {-20, 4.0f / 6},
                                       {-40, 5.0f / 6}, {-60, 1}};
    if (db >= 6.0f) return 0.0f;
    for (int i = 1; i < 7; ++i)
        if (db >= pts[i][0]) {
            const float t = (db - pts[i][0]) / (pts[i - 1][0] - pts[i][0]);
            return pts[i][1] + t * (pts[i - 1][1] - pts[i][1]);
        }
    return 1.0f;
}
inline float faderFracToDb(float frac) {
    static constexpr float pts[][2] = {{0, 6}, {1.0f / 6, 0}, {2.0f / 6, -5},
                                       {3.0f / 6, -10}, {4.0f / 6, -20},
                                       {5.0f / 6, -40}, {1, -60}};
    frac = juce::jlimit(0.0f, 1.0f, frac);
    for (int i = 1; i < 7; ++i)
        if (frac <= pts[i][0]) {
            const float t = (frac - pts[i - 1][0]) / (pts[i][0] - pts[i - 1][0]);
            return pts[i - 1][1] + t * (pts[i][1] - pts[i - 1][1]);
        }
    return -60.0f;
}

// LookAndFeel invisível: desenha só o dinâmico sobre o sprite.
class SpriteLookAndFeel : public juce::LookAndFeel_V4 {
public:
    enum class KnobMode { cap, ring, none };
    KnobMode mode = KnobMode::cap;
    juce::Colour capColour{0xffa9a093};
    juce::Colour ledColour{0xff20e050};

    void drawRotarySlider(juce::Graphics& g, int x, int y, int w, int h,
                          float pos, float, float, juce::Slider&) override {
        if (mode == KnobMode::none) return;
        const float side = float(juce::jmin(w, h));
        auto bounds = juce::Rectangle<float>(side, side)
                          .withCentre({x + w / 2.0f, y + h / 2.0f});
        const auto centre = bounds.getCentre();
        const float radius = side / 2.0f;
        const float angle =
            juce::degreesToRadians(-135.0f + 270.0f * pos);
        const juce::Point<float> dir{std::sin(angle), -std::cos(angle)};
        if (mode == KnobMode::ring) {
            // Anel Hz: repinta o anel bege (apaga o traço do render) e
            // desenha o traço radial na posição real.
            juce::Path annulus;
            annulus.setUsingNonZeroWinding(false);
            annulus.addEllipse(bounds);
            annulus.addEllipse(bounds.reduced(radius * 0.30f));
            juce::ColourGradient grad(juce::Colour(0xffc4bba9),
                                      bounds.getTopLeft(),
                                      juce::Colour(0xff8d8474),
                                      bounds.getBottomRight(), false);
            g.setGradientFill(grad);
            g.fillPath(annulus);
            g.setColour(juce::Colour(0xfff6f2e8));
            g.drawLine({centre + dir * (radius * 0.72f),
                        centre + dir * (radius * 0.97f)},
                       juce::jmax(1.4f, radius * 0.09f));
            return;
        }
        // Disco colorido do topo (cor amostrada do render aprovado)
        // + traço branco radial reto, centro -> borda, alinhado.
        auto cap = bounds.reduced(radius * 0.06f);
        juce::ColourGradient grad(capColour.brighter(0.28f),
                                  cap.getTopLeft(),
                                  capColour.darker(0.30f),
                                  cap.getBottomRight(), false);
        g.setGradientFill(grad);
        g.fillEllipse(cap);
        g.setColour(juce::Colour(0x44000000));
        g.drawEllipse(cap, 0.8f);
        g.setColour(juce::Colour(0xfff6f2e8));
        g.drawLine({centre + dir * (radius * 0.10f),
                    centre + dir * (radius * 0.88f)},
                   juce::jmax(1.4f, radius * 0.11f));
    }
    void drawLinearSlider(juce::Graphics&, int, int, int, int, float,
                          float, float, juce::Slider::SliderStyle,
                          juce::Slider&) override {} // cap pintado na strip
    void drawButtonBackground(juce::Graphics& g, juce::Button& b,
                              const juce::Colour&, bool, bool) override {
        // Só o LED: aceso na cor, apagado escuro sobre o LED do render.
        auto r = b.getLocalBounds().toFloat();
        const float d = juce::jmax(3.0f, r.getHeight() * 0.30f);
        auto led = juce::Rectangle<float>(d, d)
                       .withCentre({r.getX() + r.getWidth() * 0.16f,
                                    r.getY() + r.getHeight() * 0.30f});
        if (b.getToggleState()) {
            g.setColour(ledColour.withAlpha(0.35f));
            g.fillEllipse(led.expanded(d * 0.55f));
            g.setColour(ledColour);
        } else {
            g.setColour(juce::Colour(0xff23261f));
        }
        g.fillEllipse(led);
    }
    void drawButtonText(juce::Graphics&, juce::TextButton&, bool,
                        bool) override {} // rótulo já está no sprite
};

// Valor atual do controle com unidade (display ao mexer, pedido
// Gabriel): dB / Hz / Q / % / ms / ratio / pan conforme o parametro.
inline juce::String formatControlValue(const std::string& paramId,
                                       double value) {
    auto ends = [&](const char* suffix) {
        const std::string suf = suffix;
        return paramId.size() >= suf.size()
            && paramId.compare(paramId.size() - suf.size(),
                               suf.size(), suf) == 0;
    };
    auto num = [](double v, int decimals) {
        return juce::String(v, decimals).replaceCharacter('.', ',');
    };
    if (ends("_freq"))
        return value >= 1000.0 ? num(value / 1000.0, 2) + " kHz"
                               : num(value, 0) + " Hz";
    if (ends("_q")) return "Q " + num(value, 2);
    if (ends("_ratio")) return num(value, 1) + ":1";
    if (ends("_ms")) return num(value, value < 10.0 ? 1 : 0) + " ms";
    if (ends("send_rev") || ends("send_comp") || ends("rev_damping"))
        return num(value * 100.0, 0) + " %";
    if (ends("_pan") || paramId == "pan") {
        if (std::abs(value) < 0.005) return "C";
        return (value < 0 ? "L " : "R ") + num(std::abs(value) * 100.0, 0) + " %";
    }
    if (ends("rev_size") || ends("rev_width"))
        return num(value * 100.0, 0) + " %";
    if (ends("_gain") || ends("_db") || ends("fader_db")) {
        // Ganho de EQ e *_gain (sem sufixo _db no id): tambem e dB.
        if (value <= -59.95 && (ends("fader_db") || ends("return_db")))
            return juce::String::fromUTF8("-∞ dB");
        return (value > 0 ? "+" : "") + num(value, 1) + " dB";
    }
    return num(value, 2);
}
// Nome curto do controle p/ o display (sem o nome do canal).
inline juce::String shortControlName(const std::string& paramId,
                                     const juce::String& tooltip) {
    auto has = [&](const char* part) {
        return paramId.find(part) != std::string::npos; };
    if (has("trim")) return "TRIM";
    if (has("threshold")) return "THR";
    if (has("ratio")) return "RATIO";
    if (has("makeup")) return "MKUP";
    if (has("release")) return "REL";
    if (has("eq_")) {
        juce::String band = has("_hf_") ? "HF" : has("_hmf_") ? "HMF"
                          : has("_lmf_") ? "LMF" : "LF";
        return band + (has("_freq") ? " Hz" : has("_q") ? " Q" : " dB");
    }
    if (has("send_rev")) return "REV";
    if (has("send_comp")) return "COMP";
    if (has("pan")) return "PAN";
    if (has("fader") || has("return")) return "FADER";
    if (has("rev_size")) return "SIZE";
    if (has("predelay")) return "PRE-DLY";
    if (has("damping")) return "DAMP";
    if (has("width")) return "WIDTH";
    return tooltip;
}

// Slider do fader com taper de console (mouse casa com o cap pintado).
class FaderSlider : public juce::Slider {
public:
    FaderSlider() {
        setSliderStyle(juce::Slider::LinearVertical);
        setTextBoxStyle(juce::Slider::NoTextBox, false, 0, 0);
    }
    void mouseDown(const juce::MouseEvent& e) override { dragTo(e); }
    void mouseDrag(const juce::MouseEvent& e) override { dragTo(e); }

private:
    void dragTo(const juce::MouseEvent& e) {
        const float frac =
            float(e.position.y) / float(juce::jmax(1, getHeight()));
        setValue(faderFracToDb(frac), juce::sendNotificationSync);
    }
};

struct KnobCtl {
    SpriteLookAndFeel lnf;
    juce::Slider slider;
    std::unique_ptr<juce::AudioProcessorValueTreeState::SliderAttachment> att;
    std::string paramId;
    juce::String tooltip;
    float cx, cy, diameter;
    KnobCtl(juce::Component& parent,
            juce::AudioProcessorValueTreeState& apvts,
            const std::string& paramId, const juce::String& tooltip,
            float centreX, float centreY, float diam, juce::Colour cap,
            SpriteLookAndFeel::KnobMode mode = SpriteLookAndFeel::KnobMode::cap)
        : paramId(paramId), tooltip(tooltip),
          cx(centreX), cy(centreY), diameter(diam) {
        lnf.capColour = cap;
        lnf.mode = mode;
        slider.setLookAndFeel(&lnf);
        slider.setSliderStyle(juce::Slider::RotaryVerticalDrag);
        slider.setTextBoxStyle(juce::Slider::NoTextBox, false, 0, 0);
        slider.setTooltip(tooltip);
        parent.addAndMakeVisible(slider);
        att = std::make_unique<
            juce::AudioProcessorValueTreeState::SliderAttachment>(
            apvts, paramId, slider);
    }
    ~KnobCtl() { slider.setLookAndFeel(nullptr); }
};

struct ToggleCtl {
    SpriteLookAndFeel lnf;
    juce::TextButton button;
    std::unique_ptr<juce::AudioProcessorValueTreeState::ButtonAttachment> att;
    float cx, cy, w, h;
    ToggleCtl(juce::Component& parent,
              juce::AudioProcessorValueTreeState& apvts,
              const std::string& paramId, const juce::String& tooltip,
              float centreX, float centreY, float width, float height,
              juce::Colour led)
        : cx(centreX), cy(centreY), w(width), h(height) {
        lnf.ledColour = led;
        button.setLookAndFeel(&lnf);
        button.setClickingTogglesState(true);
        button.setTooltip(tooltip);
        parent.addAndMakeVisible(button);
        att = std::make_unique<
            juce::AudioProcessorValueTreeState::ButtonAttachment>(
            apvts, paramId, button);
    }
    ~ToggleCtl() { button.setLookAndFeel(nullptr); }
};

// Caixa OUT: popup checklist das 25 rotas (Master + 8 pares + 16 mono).
class RouteButton : public juce::TextButton {
public:
    RouteButton(juce::AudioProcessorValueTreeState& apvts, std::string paramId)
        : apvts_(apvts), paramId_(std::move(paramId)) {
        lnf_.mode = SpriteLookAndFeel::KnobMode::none;
        setLookAndFeel(&lnf_);
        refreshText();
        onClick = [this] { showPopup(); };
    }
    ~RouteButton() override { setLookAndFeel(nullptr); }
    void refreshText() {
        const int mask = maskValue();
        juce::StringArray parts;
        if (mask & 1) parts.add("Master");
        for (int p = 0; p < 8; ++p)
            if (mask & (1 << (1 + p)))
                parts.add(juce::String(2 * p + 1) + "/" + juce::String(2 * p + 2));
        for (int m = 0; m < 16; ++m)
            if (mask & (1 << (9 + m))) parts.add("m" + juce::String(m + 1));
        setButtonText("OUT: " + (parts.isEmpty() ? juce::String::fromUTF8("—")
                                                 : parts.joinIntoString(" + ")));
        setTooltip(U("Saídas do plugin p/ tracks da DAW (clique p/ escolher)"));
    }

private:
    int maskValue() const {
        if (auto* v = apvts_.getRawParameterValue(paramId_))
            return int(v->load());
        return 1;
    }
    void showPopup() {
        juce::PopupMenu menu;
        const int mask = maskValue();
        menu.addItem(1, "Master", true, (mask & 1) != 0);
        menu.addSeparator();
        for (int p = 0; p < 8; ++p)
            menu.addItem(2 + p, U("Estéreo ") + juce::String(2 * p + 1) + "/" +
                                    juce::String(2 * p + 2),
                         true, (mask & (1 << (1 + p))) != 0);
        menu.addSeparator();
        for (int m = 0; m < 16; ++m)
            menu.addItem(10 + m, "Mono " + juce::String(m + 1), true,
                         (mask & (1 << (9 + m))) != 0);
        menu.showMenuAsync(
            juce::PopupMenu::Options().withTargetComponent(this),
            [this](int result) {
                if (result <= 0) return;
                const int bit = result - 1;
                const int mask = maskValue() ^ (1 << bit);
                if (auto* param = apvts_.getParameter(paramId_))
                    param->setValueNotifyingHost(
                        param->convertTo0to1(float(mask)));
                refreshText();
                if (auto* parent = getParentComponent()) parent->repaint();
            });
    }
    SpriteLookAndFeel lnf_;
    juce::AudioProcessorValueTreeState& apvts_;
    std::string paramId_;
};
} // namespace mixerdetail

// Uma strip sobre o sprite aprovado (canal ou bus).
class SpriteStrip : public juce::Component {  // Component ja e MouseListener
public:
    enum class Meter { channel, parallel, reverb, master };
    SpriteStrip(OpenDrumsProcessor& proc, juce::String tapeName, int seed,
                bool bus, Meter meter, int channel)
        : processor_(proc), tapeName_(std::move(tapeName)), seed_(seed),
          bus_(bus), meter_(meter), channel_(channel) {}
    ~SpriteStrip() override { fader_.setLookAndFeel(nullptr); }

    void addKnob(const std::string& paramId, const juce::String& tooltip,
                 float cx, float cy, float diameter, juce::Colour cap,
                 mixerdetail::SpriteLookAndFeel::KnobMode mode =
                     mixerdetail::SpriteLookAndFeel::KnobMode::cap) {
        knobs_.push_back(std::make_unique<mixerdetail::KnobCtl>(
            *this, processor_.apvts, paramId, tooltip, cx, cy, diameter, cap,
            mode));
        auto& knob = *knobs_.back();
        knob.slider.addMouseListener(this, false);
        knob.slider.onValueChange = [this, &knob] {
            if (valueVisible_ && valueSource_ == &knob.slider)
                showValue(knob.paramId, knob.tooltip,
                          knob.slider.getValue(),
                          knob.slider.getBounds());
        };
    }
    void addToggle(const std::string& paramId, const juce::String& tooltip,
                   float cx, float cy, float w, float h, juce::Colour led) {
        toggles_.push_back(std::make_unique<mixerdetail::ToggleCtl>(
            *this, processor_.apvts, paramId, tooltip, cx, cy, w, h, led));
    }
    void setRoute(const std::string& paramId) {
        route_ = std::make_unique<mixerdetail::RouteButton>(processor_.apvts,
                                                            paramId);
        addAndMakeVisible(*route_);
    }
    void setFader(const std::string& paramId, const juce::String& tooltip) {
        faderParamId_ = paramId;
        faderTooltip_ = tooltip;
        fader_.setLookAndFeel(&faderLnf_);
        fader_.setTooltip(tooltip);
        addAndMakeVisible(fader_);
        faderAtt_ = std::make_unique<
            juce::AudioProcessorValueTreeState::SliderAttachment>(
            processor_.apvts, paramId, fader_);
        fader_.addMouseListener(this, false);
        fader_.onValueChange = [this] {
            repaint(faderArea_);
            if (valueVisible_ && valueSource_ == &fader_)
                showValue(faderParamId_, faderTooltip_, fader_.getValue(),
                          faderArea_);
        };
    }

    // Display do valor atual (screenshot/selftest): mesmo balao do
    // arrasto, com o valor vigente do parametro.
    bool showControlValueForCapture(const std::string& paramIdSuffix) {
        for (auto& knob : knobs_)
            if (knob->paramId.size() >= paramIdSuffix.size()
                && knob->paramId.compare(
                       knob->paramId.size() - paramIdSuffix.size(),
                       paramIdSuffix.size(), paramIdSuffix) == 0) {
                valueSource_ = &knob->slider;
                showValue(knob->paramId, knob->tooltip,
                          knob->slider.getValue(), knob->slider.getBounds());
                return true;
            }
        if (faderParamId_.size() >= paramIdSuffix.size()
            && faderParamId_.compare(
                   faderParamId_.size() - paramIdSuffix.size(),
                   paramIdSuffix.size(), paramIdSuffix) == 0) {
            valueSource_ = &fader_;
            showValue(faderParamId_, faderTooltip_, fader_.getValue(),
                      faderArea_);
            return true;
        }
        return false;
    }

    void refreshMeters() {
        if (valueVisible_ && valueHideAtMs_ > 0
            && juce::Time::getMillisecondCounter() >= valueHideAtMs_)
            hideValue();
        float peak = 0.0f;
        switch (meter_) {
            case Meter::channel:
                peak = processor_.mixer().takeStripPeak(channel_);
                grDb_ = processor_.mixer().stripGainReductionDb(channel_);
                break;
            case Meter::parallel:
                peak = processor_.mixer().takeParallelPeak();
                grDb_ = processor_.mixer().parallelGainReductionDb();
                break;
            case Meter::reverb:
                peak = processor_.mixer().takeReverbPeak();
                grDb_ = 0.0f;
                break;
            case Meter::master:
                peak = juce::jmax(processor_.mixer().takeMasterPeak(0),
                                  processor_.mixer().takeMasterPeak(1));
                grDb_ = 0.0f;
                break;
        }
        level_ = juce::jmax(peak, level_ * 0.82f);
        repaint(meterArea_);
        if (route_) {
            const auto before = route_->getButtonText();
            route_->refreshText();
            if (route_->getButtonText() != before) repaint(routeArea_);
        }
    }

    // Faixa da fita abaixo do curso do fader: o sprite (e todo o
    // mapeamento worldRect) ocupa só a área acima dela.
    static int tapeBandHeight(juce::Rectangle<int> b) {
        return int(juce::jmax(26.0f, b.getHeight() * 0.048f));
    }
    static juce::Rectangle<int> spriteBounds(juce::Rectangle<int> b) {
        return b.withTrimmedBottom(tapeBandHeight(b));
    }

    void paint(juce::Graphics& g) override {
        const auto bounds = getLocalBounds();
        const auto sprite = spriteBounds(bounds);
        // Faixa da fita; buses com fundo um pouco mais claro.
        g.fillAll(bus_ ? juce::Colour(0xff2e2a24)
                       : juce::Colour(0xff1d1b19));
        // Sprite aprovado (cacheado já no tamanho da área do sprite).
        if (!scaledSprite_.isValid() ||
            scaledSprite_.getWidth() != sprite.getWidth() ||
            scaledSprite_.getHeight() != sprite.getHeight()) {
            auto src = mixerdetail::stripSprite(seed_);
            scaledSprite_ = src.isValid()
                                ? src.rescaled(sprite.getWidth(),
                                               sprite.getHeight(),
                                               juce::Graphics::highResamplingQuality)
                                : juce::Image();
        }
        if (scaledSprite_.isValid())
            g.drawImageAt(scaledSprite_, sprite.getX(), sprite.getY());
        else {
            g.setColour(juce::Colour(0xff2b2825));
            g.fillRect(sprite);
        }

        if (bus_) {
            // Placa mais clara (mesma p/ Comp/Reverb/Master): véu
            // quente translúcido sobre o sprite aprovado.
            g.setColour(juce::Colour(0x30ffe9c4));
            g.fillRect(sprite);
            g.setColour(juce::Colour(0x18ffffff));
            g.fillRect(sprite.withHeight(sprite.getHeight() / 3));
        }
        paintFader(g, sprite);
        paintMeters(g, sprite);
        paintRoute(g, sprite);
        paintTape(g, bounds);
        paintValueBubble(g, bounds);
        if (bus_) { // contorno dourado dos buses, como no aprovado
            g.setColour(juce::Colour(0xffc9a24e));
            g.drawRect(bounds, 2);
            g.setColour(juce::Colour(0x66ffe9c4));
            g.drawRect(bounds.reduced(2), 1);
        }
    }

    void resized() override {
        const auto b = spriteBounds(getLocalBounds());
        scaledSprite_ = {};
        for (auto& k : knobs_)
            k->slider.setBounds(mixerdetail::worldRect(b, k->cx, k->cy,
                                                       k->diameter,
                                                       k->diameter));
        for (auto& t : toggles_)
            t->button.setBounds(mixerdetail::worldRect(b, t->cx, t->cy, t->w,
                                                       t->h));
        routeArea_ = mixerdetail::worldRect(b, 0.0f, -2.30f, 0.84f, 0.20f);
        if (route_) route_->setBounds(routeArea_);
        faderArea_ = mixerdetail::worldRect(b, -0.20f, -3.69f, 0.40f, 2.10f);
        fader_.setBounds(faderArea_);
        meterArea_ = mixerdetail::worldRect(b, 0.26f, -3.69f, 0.36f, 2.14f);
    }

private:
    void showValue(const std::string& paramId, const juce::String& tooltip,
                   double value, juce::Rectangle<int> anchor) {
        valueVisible_ = true;
        valueTitle_ = mixerdetail::shortControlName(paramId, tooltip);
        valueText_ = mixerdetail::formatControlValue(paramId, value);
        valueAnchor_ = anchor;
        repaint();
    }
    void hideValue() {
        if (! valueVisible_) return;
        valueVisible_ = false;
        valueSource_ = nullptr;
        valueHideAtMs_ = 0;
        repaint();
    }
    // Mexer no knob/fader mostra o valor; soltar esconde. Wheel
    // mostra e some sozinho (refreshMeters confere o prazo).
    void mouseDown(const juce::MouseEvent& e) override {
        valueHideAtMs_ = 0;
        updateValueFromEvent(e);
    }
    void mouseDrag(const juce::MouseEvent& e) override {
        updateValueFromEvent(e);
    }
    void mouseUp(const juce::MouseEvent&) override { hideValue(); }
    void mouseWheelMove(const juce::MouseEvent& e,
                        const juce::MouseWheelDetails&) override {
        updateValueFromEvent(e);
        if (valueVisible_)
            valueHideAtMs_ = juce::Time::getMillisecondCounter() + 900;
    }
    void updateValueFromEvent(const juce::MouseEvent& e) {
        if (e.eventComponent == &fader_) {
            valueSource_ = &fader_;
            showValue(faderParamId_, faderTooltip_, fader_.getValue(),
                      faderArea_);
            return;
        }
        for (auto& knob : knobs_)
            if (e.eventComponent == &knob->slider) {
                valueSource_ = &knob->slider;
                showValue(knob->paramId, knob->tooltip,
                          knob->slider.getValue(), knob->slider.getBounds());
                return;
            }
    }
    void paintValueBubble(juce::Graphics& g, juce::Rectangle<int> b) {
        if (! valueVisible_) return;
        const int w = juce::jmin(b.getWidth() - 2, 66);
        const int h = 32;
        int x = valueAnchor_.getCentreX() - w / 2;
        x = juce::jlimit(b.getX() + 1, b.getRight() - w - 1, x);
        int y = valueAnchor_.getY() - h - 4;
        if (y < b.getY() + 2) y = valueAnchor_.getBottom() + 4;
        y = juce::jlimit(b.getY() + 2, b.getBottom() - h - 2, y);
        auto r = juce::Rectangle<float>(float(x), float(y), float(w),
                                        float(h));
        g.setColour(juce::Colour(0x55000000));
        g.fillRoundedRectangle(r.translated(0.0f, 2.0f), 6.0f);
        g.setColour(juce::Colour(0xf2161410));
        g.fillRoundedRectangle(r, 6.0f);
        g.setColour(juce::Colour(0xffc9a24e));
        g.drawRoundedRectangle(r, 6.0f, 1.2f);
        g.setColour(juce::Colour(0xffb8ab90));
        g.setFont(juce::Font(juce::FontOptions(8.5f).withStyle("Bold")));
        g.drawText(valueTitle_,
                   r.withHeight(12.0f).translated(0.0f, 2.0f).toNearestInt(),
                   juce::Justification::centred);
        g.setColour(juce::Colour(0xfff2c66d));
        g.setFont(juce::Font(juce::FontOptions(12.5f).withStyle("Bold")));
        g.drawText(valueText_,
                   r.withTrimmedTop(13.0f).toNearestInt(),
                   juce::Justification::centred);
    }

    void paintFader(juce::Graphics& g, juce::Rectangle<int> b) {
        // Apaga o cap do render com a placa (gradiente quente amostrado),
        // redesenha slot + ticks e o cap na posição real (taper console).
        auto column = mixerdetail::worldRect(b, -0.20f, -3.69f, 0.38f, 2.12f);
        juce::ColourGradient plate(
            bus_ ? juce::Colour(0xff554c40) : juce::Colour(0xff38332f),
            column.getTopLeft().toFloat(),
            bus_ ? juce::Colour(0xff3a352d) : juce::Colour(0xff242322),
            column.getBottomLeft().toFloat(), false);
        g.setGradientFill(plate);
        g.fillRect(column);
        const auto slot = mixerdetail::worldRect(b, -0.20f, -3.69f, 0.035f,
                                                 2.06f);
        g.setColour(juce::Colour(0xff100f0e));
        g.fillRoundedRectangle(slot.toFloat(), 2.0f);
        g.setColour(juce::Colour(0xffe8e2d4));
        for (int i = 0; i <= 6; ++i) {
            const float y = slot.getY() + slot.getHeight() * i / 6.0f;
            g.fillRect(float(slot.getCentreX()) - 7.0f, y, 4.0f, 1.0f);
            g.fillRect(float(slot.getCentreX()) + 3.0f, y, 4.0f, 1.0f);
        }
        const float frac =
            mixerdetail::faderDbToFrac(float(fader_.getValue()));
        const float capY = slot.getY() + frac * float(slot.getHeight());
        auto cap = juce::Rectangle<float>(float(column.getWidth()) * 0.92f,
                                          juce::jmax(9.0f, column.getHeight() * 0.055f))
                       .withCentre({float(slot.getCentreX()), capY});
        g.setColour(juce::Colour(0x77000000));
        g.fillRoundedRectangle(cap.translated(0.0f, 2.0f), 2.0f);
        juce::ColourGradient capGrad(juce::Colour(0xffe6d9bc),
                                     cap.getTopLeft(),
                                     juce::Colour(0xffb3a284),
                                     cap.getBottomLeft(), false);
        g.setGradientFill(capGrad);
        g.fillRoundedRectangle(cap, 2.0f);
        g.setColour(juce::Colour(0xff8e1f24));
        g.fillRect(cap.getX() + 2.0f, cap.getCentreY() - 1.0f,
                   cap.getWidth() - 4.0f, 2.0f);
    }
    void paintMeters(juce::Graphics& g, juce::Rectangle<int> b) {
        // LEVEL + GR ao lado do fader, 24 segmentos como no render.
        const struct { float x; float frac; bool gr; } cols[2] = {
            {0.17f, juce::jlimit(0.0f, 1.0f, level_), false},
            {0.35f, juce::jlimit(0.0f, 1.0f, -grDb_ / 20.0f), true}};
        for (const auto& col : cols) {
            auto area = mixerdetail::worldRect(b, col.x, -3.69f, 0.135f, 2.12f);
            g.setColour(juce::Colour(0xff100f0e));
            g.fillRoundedRectangle(area.toFloat(), 2.0f);
            const int n = 24;
            const float segH = float(area.getHeight()) / n;
            for (int i = 0; i < n; ++i) { // i = 0 embaixo
                const float t = float(i) / n;
                const bool lit = col.gr ? (t >= 1.0f - col.frac)
                                        : (t <= col.frac);
                juce::Colour c = col.gr ? juce::Colour(0xffffc020)
                                 : i > 20 ? juce::Colour(0xffff2010)
                                 : i > 16 ? juce::Colour(0xffffc020)
                                          : juce::Colour(0xff20e050);
                auto seg = juce::Rectangle<float>(
                    float(area.getX()) + 1.5f,
                    float(area.getBottom()) - (i + 1) * segH + 1.0f,
                    float(area.getWidth()) - 3.0f, segH - 2.0f);
                g.setColour(lit ? c : c.withAlpha(0.13f));
                g.fillRect(seg);
            }
        }
    }
    void paintRoute(juce::Graphics& g, juce::Rectangle<int> b) {
        auto area = mixerdetail::worldRect(b, 0.0f, -2.30f, 0.84f, 0.20f);
        g.setColour(juce::Colour(0xff141416));
        g.fillRoundedRectangle(area.toFloat(), 2.0f);
        g.setColour(juce::Colour(0xfff6f2e8));
        g.setFont(juce::Font(juce::FontOptions(
            juce::jmax(7.0f, area.getHeight() * 0.62f))));
        g.drawText(route_ ? route_->getButtonText()
                          : juce::String("OUT: Master"),
                   area, juce::Justification::centred);
    }
    void paintTape(juce::Graphics& g, juce::Rectangle<int> b) {
        // Fita crepe rasgada + nome à mão em caneta azul (como no v5),
        // na faixa abaixo do sprite: nunca na frente do cap do fader,
        // nem com o volume no fundo do curso.
        const float bandH = float(tapeBandHeight(b));
        auto r = juce::Rectangle<float>(float(b.getWidth()) - 4.0f,
                                        bandH - 4.0f)
                     .withCentre(juce::Point<float>(
                         float(b.getCentreX()),
                         float(b.getBottom()) - bandH / 2.0f));
        juce::Random rng(seed_ * 7919 + tapeName_.length() * 131);
        juce::Path tape;
        const int steps = 8;
        for (int i = 0; i <= steps; ++i) {
            const float x = r.getX() + r.getWidth() * i / steps;
            const float y = r.getY() + rng.nextFloat() * 3.0f;
            if (i == 0) tape.startNewSubPath(x, y); else tape.lineTo(x, y);
        }
        for (int i = steps; i >= 0; --i) {
            const float x = r.getX() + r.getWidth() * i / steps;
            tape.lineTo(x, r.getBottom() - rng.nextFloat() * 3.0f);
        }
        tape.closeSubPath();
        g.setColour(juce::Colour(0x55000000));
        g.fillPath(tape, juce::AffineTransform::translation(0.0f, 2.0f));
        juce::ColourGradient tapeGrad(juce::Colour(0xffe2d2ac),
                                      r.getTopLeft(),
                                      juce::Colour(0xffc9b489),
                                      r.getBottomRight(), false);
        g.setGradientFill(tapeGrad);
        g.fillPath(tape);
        g.setColour(juce::Colour(0x2a785c38));
        for (int i = 0; i < 26; ++i) { // fibras da fita
            const float x = r.getX() + rng.nextFloat() * r.getWidth();
            const float y = r.getY() + rng.nextFloat() * r.getHeight();
            g.drawLine(x, y, x + 2.0f + rng.nextFloat() * 4.0f,
                       y + rng.nextFloat() - 0.5f, 0.6f);
        }
        float fontH = r.getHeight() * 0.92f;
        auto font = mixerdetail::tapeFont(fontH);
        const float textW =
            font.getStringWidthFloat(tapeName_);
        if (textW > r.getWidth() - 4.0f && textW > 0.0f)
            font = mixerdetail::tapeFont(fontH * (r.getWidth() - 4.0f) / textW);
        g.setFont(font);
        g.setColour(juce::Colour(0xff1c204a)); // caneta esferográfica azul
        juce::Graphics::ScopedSaveState save(g);
        g.addTransform(juce::AffineTransform::rotation(
            (seed_ % 3 - 1) * 0.022f, r.getCentreX(), r.getCentreY()));
        g.drawText(tapeName_, r.toNearestInt(), juce::Justification::centred);
    }

    OpenDrumsProcessor& processor_;
public:
    void setTapeName(juce::String n)
    { if (tapeName_ != n) { tapeName_ = std::move(n); repaint(); } }
    juce::String tapeName_;
    int seed_;
    bool bus_;
    Meter meter_;
    int channel_;
    std::vector<std::unique_ptr<mixerdetail::KnobCtl>> knobs_;
    std::vector<std::unique_ptr<mixerdetail::ToggleCtl>> toggles_;
    std::unique_ptr<mixerdetail::RouteButton> route_;
    mixerdetail::SpriteLookAndFeel faderLnf_;
    mixerdetail::FaderSlider fader_;
    std::unique_ptr<juce::AudioProcessorValueTreeState::SliderAttachment>
        faderAtt_;
    juce::Image scaledSprite_;
    juce::Rectangle<int> routeArea_, faderArea_, meterArea_;
    float level_ = 0.0f, grDb_ = 0.0f;
    // Display do valor atual ao mexer knob/fader.
    std::string faderParamId_;
    juce::String faderTooltip_;
    bool valueVisible_ = false;
    juce::String valueTitle_, valueText_;
    juce::Rectangle<int> valueAnchor_;
    juce::Component* valueSource_ = nullptr;
    juce::uint32 valueHideAtMs_ = 0;
};

namespace mixerdetail {
// Cores dos discos amostradas do render aprovado.
inline const juce::Colour kCapGrey{0xffa9a093}, kCapRed{0xfff29c8a},
    kCapGreen{0xff96b98d}, kCapBlue{0xff98b2cc}, kCapBrown{0xffba957a},
    kCapLightBlue{0xffadbdc8}, kCapOrange{0xffd99f7a};
inline const juce::Colour kLedGreen{0xff20e050}, kLedYellow{0xffffc020};

inline std::unique_ptr<SpriteStrip> makeChannelStrip(
    OpenDrumsProcessor& proc, int channel) {
    static const char* tapeNames[kNumChannels] = {
        "Kick", "Snare", "Tom 1", "Tom 2", "Tom 3", "Floor", "HiHat",
        "Crash 1", "Crash 2", "Ride", "Splash", "China", "Cowbell",
        "Tambourine", "Overhead", "Room"};
    auto strip = std::make_unique<SpriteStrip>(
        proc, tapeNames[channel], channel, false,
        SpriteStrip::Meter::channel, channel);
    auto id = [&](const char* n) { return stripParamId(channel, n); };
    const juce::String label = channelLabels()[std::size_t(channel)];
    strip->addKnob(id("trim_db"), label + " TRIM", 0.10f, 4.50f, 0.19f,
                   kCapGrey);
    strip->addKnob(id("comp_threshold_db"), label + " THR", -0.23f, 3.82f,
                   0.29f, kCapGrey);
    strip->addKnob(id("comp_ratio"), label + " RATIO", 0.23f, 3.82f, 0.29f,
                   kCapGrey);
    strip->addKnob(id("comp_makeup_db"), label + " MKUP", -0.23f, 3.28f,
                   0.29f, kCapGrey);
    strip->addKnob(id("comp_release_ms"), label + " REL", 0.23f, 3.28f,
                   0.29f, kCapGrey);
    strip->addToggle(id("comp_on"), label + " Dynamics ON", -0.23f, 2.86f,
                     0.30f, 0.16f, kLedGreen);
    strip->addToggle(id("comp_fast"), label + " FAST", 0.23f, 2.86f, 0.30f,
                     0.16f, kLedYellow);
    struct Band { const char* key; const char* name; float y;
                  juce::Colour cap; bool bell; };
    const Band bands[4] = {{"hf", "HF", 2.20f, kCapRed, true},
                           {"hmf", "HMF", 1.56f, kCapGreen, false},
                           {"lmf", "LMF", 0.92f, kCapBlue, false},
                           {"lf", "LF", 0.28f, kCapBrown, true}};
    for (const auto& band : bands) {
        const std::string base = "eq_" + std::string(band.key) + "_";
        const juce::String bl = label + " EQ " + band.name;
        // concêntrico: anel Hz atrás, centro dB na frente
        strip->addKnob(id((base + "freq").c_str()), bl + " Hz", -0.14f,
                       band.y, 0.44f, band.cap,
                       SpriteLookAndFeel::KnobMode::ring);
        strip->addKnob(id((base + "gain").c_str()), bl + " dB", -0.14f,
                       band.y, 0.26f, band.cap);
        if (band.bell)
            strip->addToggle(id((base + "bell").c_str()), bl + " BELL",
                             0.31f, band.y, 0.25f, 0.15f, kLedYellow);
        else
            strip->addKnob(id((base + "q").c_str()), bl + " Q", 0.31f,
                           band.y, 0.20f, band.cap);
    }
    strip->addToggle(id("eq_on"), label + " EQ ON", 0.31f, -0.12f, 0.25f,
                     0.15f, kLedGreen);
    strip->addKnob(id("send_rev"), label + " Send REV", -0.23f, -0.72f,
                   0.26f, kCapLightBlue);
    strip->addKnob(id("send_comp"), label + " Send COMP", 0.23f, -0.72f,
                   0.26f, kCapOrange);
    strip->addKnob(id("pan"), label + " PAN", -0.14f, -1.50f, 0.28f,
                   kCapGrey);
    strip->addToggle(id("phase"), label + U(" Fase Ø"), 0.28f, -1.50f,
                     0.24f, 0.15f, kLedYellow);
    strip->addToggle(id("mute"), label + " MUTE", -0.23f, -2.02f, 0.38f,
                     0.18f, juce::Colour(0xffff2010));
    strip->addToggle(id("solo"), label + " SOLO", 0.23f, -2.02f, 0.38f,
                     0.18f, kLedYellow);
    strip->setRoute(id("route_mask"));
    strip->setFader(id("fader_db"), label + " Fader");
    return strip;
}

inline std::unique_ptr<SpriteStrip> makeBusStrip(OpenDrumsProcessor& proc,
                                                 int which) {
    // 0 = Comp (paralelo), 1 = Reverb, 2 = Master — strips completas
    // iguais às aprovadas; controles do bus nas posições correspondentes.
    const char* names[3] = {"Comp", "Reverb", "Master"};
    const SpriteStrip::Meter meters[3] = {SpriteStrip::Meter::parallel,
                                          SpriteStrip::Meter::reverb,
                                          SpriteStrip::Meter::master};
    auto strip = std::make_unique<SpriteStrip>(proc, names[which],
                                               16 + which, true,
                                               meters[which], -1);
    if (which == 0) {
        strip->addKnob("par_threshold_db", "Comp THR", -0.23f, 3.82f, 0.29f,
                       kCapGrey);
        strip->addKnob("par_ratio", "Comp RATIO", 0.23f, 3.82f, 0.29f,
                       kCapGrey);
        strip->addKnob("par_makeup_db", "Comp MKUP", -0.23f, 3.28f, 0.29f,
                       kCapGrey);
        strip->addKnob("par_release_ms", "Comp REL", 0.23f, 3.28f, 0.29f,
                       kCapGrey);
        strip->addToggle("par_fast", "Comp FAST", 0.23f, 2.86f, 0.30f,
                         0.16f, kLedYellow);
        strip->addToggle("par_mute", "Comp MUTE", -0.23f, -2.02f, 0.38f,
                         0.18f, juce::Colour(0xffff2010));
        strip->setRoute("par_route_mask");
        strip->setFader("par_return_db", "Comp Fader");
    } else if (which == 1) {
        strip->addKnob("rev_size", "Reverb SIZE", -0.23f, 3.82f, 0.29f,
                       kCapLightBlue);
        strip->addKnob("rev_predelay_ms", "Reverb PRE-DLY", 0.23f, 3.82f,
                       0.29f, kCapLightBlue);
        strip->addKnob("rev_damping", "Reverb DAMP", -0.23f, 3.28f, 0.29f,
                       kCapLightBlue);
        strip->addKnob("rev_width", "Reverb WIDTH", 0.23f, 3.28f, 0.29f,
                       kCapLightBlue);
        strip->addToggle("rev_mute", "Reverb MUTE", -0.23f, -2.02f, 0.38f,
                         0.18f, juce::Colour(0xffff2010));
        strip->setRoute("rev_route_mask");
        strip->setFader("rev_return_db",
                        U("Reverb Fader (mesmo mix da tela Kit)"));
    } else {
        strip->addToggle("master_dim", "Master DIM", -0.23f, -2.02f, 0.38f,
                         0.18f, kLedYellow);
        strip->addToggle("master_mono", "Master MONO", 0.23f, -2.02f,
                         0.38f, 0.18f, kLedYellow);
        strip->setFader("master_fader_db", "Master Fader");
    }
    return strip;
}
} // namespace mixerdetail

class MixerPage : public juce::Component, private juce::Timer {
public:
    explicit MixerPage(OpenDrumsProcessor& proc) : processor_(proc) {
        for (int ch = 0; ch < kNumChannels; ++ch) {
            auto* strip = strips_.add(
                mixerdetail::makeChannelStrip(processor_, ch).release());
            addAndMakeVisible(strip);
        }
        for (int which = 0; which < 3; ++which) {
            auto* bus = buses_.add(
                mixerdetail::makeBusStrip(processor_, which).release());
            addAndMakeVisible(bus);
        }
        startTimerHz(24);
    }
    void paint(juce::Graphics& g) override {
        g.fillAll(juce::Colour(0xff141312));
    }
    // Fitas com nome real do kit vigente: percussão troca os nomes
    // de bateria pelos instrumentos (Cajón, Quinto, Conga...).
    void refreshTapeNames() {
        const bool perc = processor_.currentKitId() == "percussao";
        static const char* drum[14] = {
            "Kick","Snare","Tom 1","Tom 2","Tom 3","Floor","HiHat",
            "Crash 1","Crash 2","Ride","Splash","China","Cowbell",
            "Tambourine"};
        static const char* percNames[14] = {
            "Cajon","Quinto","Conga","Tumba","Bongo M","Bongo H",
            "Cowbell","Agogo","Maracas","Claves","Woodb. Ag",
            "Woodb. Gr","Cabasa","Shaker"};
        for (int ch = 0; ch < strips_.size() && ch < 14; ++ch)
            strips_[ch]->setTapeName(perc ? percNames[ch] : drum[ch]);
    }
    // Screenshot: balao de valor de um controle (canal + sufixo do
    // parametro, ex.: 0/"trim_db", 1/"fader_db").
    bool showControlValueForCapture(int channel,
                                    const std::string& paramIdSuffix) {
        if (channel < 0 || channel >= strips_.size()) return false;
        return strips_[channel]->showControlValueForCapture(paramIdSuffix);
    }
    void resized() override {
        auto b = getLocalBounds();
        const int total = strips_.size() + buses_.size();
        const int stripW = b.getWidth() / total;
        int x = b.getX();
        for (auto* strip : strips_) {
            strip->setBounds(x, b.getY(), stripW, b.getHeight());
            x += stripW;
        }
        for (int i = 0; i < buses_.size(); ++i) {
            auto* bus = buses_[i];
            bus->setBounds(x, b.getY(),
                           (b.getRight() - x) / (buses_.size() - i),
                           b.getHeight());
            x = bus->getRight();
        }
    }

private:
    void timerCallback() override {
        if (!isVisible()) return;
        refreshTapeNames();
        for (auto* strip : strips_) strip->refreshMeters();
        for (auto* bus : buses_) bus->refreshMeters();
    }
    OpenDrumsProcessor& processor_;
    juce::OwnedArray<SpriteStrip> strips_;
    juce::OwnedArray<SpriteStrip> buses_;
};

} // namespace odproc
