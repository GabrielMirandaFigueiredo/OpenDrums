// OpenDrums — Mixer SSL: implementação vetorial placeholder dos componentes.
// Ver MixerComponents.h. Sem sprites/APVTS/core ainda; grade e cores vêm de
// MixerLayout.h, decisões pendentes de MixerOptions (um lugar só).
#include "MixerComponents.h"
#include <cmath>

namespace od::mixer_ui {
namespace {

juce::Font silk(float h, bool bold = false)
{
    return juce::Font(juce::FontOptions(h).withStyle(bold ? "Bold" : "Regular"));
}

// Knob cilíndrico: sombra, corpo de alumínio escuro, tampa colorida,
// indicador branco. Ângulo: -135° (min) .. +135° (max), 0° = topo.
void drawKnob(juce::Graphics& g, juce::Rectangle<float> area, L::Rgb cap,
              float value01, bool enabled)
{
    const float d = juce::jmin(area.getWidth(), area.getHeight());
    auto body = juce::Rectangle<float>(d, d).withCentre(area.getCentre());
    const float alpha = enabled ? 1.0f : 0.45f;
    g.setColour(juce::Colours::black.withAlpha(0.35f * alpha));
    g.fillEllipse(body.translated(0.0f, 2.0f));
    juce::ColourGradient metal(juce::Colour(0xff4a4f55), body.getTopLeft(),
                               juce::Colour(0xff23262a), body.getBottomRight(), false);
    g.setOpacity(alpha); g.setGradientFill(metal);
    g.fillEllipse(body);
    auto capArea = body.reduced(d * 0.16f);
    juce::ColourGradient capGrad(col(cap).brighter(0.25f), capArea.getTopLeft(),
                                 col(cap).darker(0.35f), capArea.getBottomRight(), false);
    g.setGradientFill(capGrad);
    g.fillEllipse(capArea);
    g.setOpacity(1.0f);
    g.setColour(juce::Colours::black.withAlpha(0.4f * alpha));
    g.drawEllipse(body, 1.0f);
    const float ang = juce::degreesToRadians(-135.0f + 270.0f * juce::jlimit(0.0f, 1.0f, value01));
    const auto c = body.getCentre();
    const float r0 = d * 0.20f, r1 = d * 0.46f;
    g.setColour(juce::Colours::white.withAlpha(alpha));
    g.drawLine(c.x + r0 * std::sin(ang), c.y - r0 * std::cos(ang),
               c.x + r1 * std::sin(ang), c.y - r1 * std::cos(ang), juce::jmax(1.5f, d * 0.06f));
}

// Ticks de escala em volta de um knob (min/centro/max).
void drawTicks(juce::Graphics& g, juce::Point<float> c, float radius, bool centreTick)
{
    g.setColour(col(L::kSilkscreen).withAlpha(0.8f));
    for (float deg : {-135.0f, -67.5f, 0.0f, 67.5f, 135.0f})
    {
        if (deg > -0.1f && deg < 0.1f && !centreTick) continue;
        const float a = juce::degreesToRadians(deg);
        g.drawLine(c.x + radius * std::sin(a), c.y - radius * std::cos(a),
                   c.x + (radius + 3.0f) * std::sin(a), c.y - (radius + 3.0f) * std::cos(a), 1.0f);
    }
}

void drawScrew(juce::Graphics& g, juce::Point<float> c)
{
    auto r = juce::Rectangle<float>(7.0f, 7.0f).withCentre(c);
    g.setColour(juce::Colour(0xff6d737a)); g.fillEllipse(r);
    g.setColour(juce::Colour(0xff3a3f45)); g.drawEllipse(r, 0.8f);
    g.drawLine(r.getX() + 1.5f, c.y, r.getRight() - 1.5f, c.y, 1.2f);
    g.drawLine(c.x, r.getY() + 1.5f, c.x, r.getBottom() - 1.5f, 1.2f);
}

// Faceplate: gradiente vertical sutil + sulco escuro na borda direita.
void paintFaceplate(juce::Graphics& g, juce::Rectangle<int> b, L::Rgb base)
{
    juce::ColourGradient grad(col(base).brighter(0.08f), 0.0f, 0.0f,
                              col(base).darker(0.10f), 0.0f, (float) b.getHeight(), false);
    g.setGradientFill(grad);
    g.fillRect(b);
    g.setColour(juce::Colours::black.withAlpha(0.45f));
    g.fillRect(b.getRight() - L::kGrooveW, b.getY(), L::kGrooveW, b.getHeight());
    g.setColour(juce::Colours::white.withAlpha(0.18f));
    g.fillRect(b.getX(), b.getY(), 1, b.getHeight());
}

void sectionTitle(juce::Graphics& g, juce::Rectangle<int> sec, const char* title,
                  bool leftAligned = false)
{
    g.setColour(col(L::kSilkscreen).withAlpha(0.55f));
    g.fillRect(sec.getX() + 6, sec.getY(), sec.getWidth() - 12, 1);
    g.setColour(col(L::kSilkscreen));
    g.setFont(silk(leftAligned ? 7.5f : 9.0f, true));
    auto r = sec.withHeight(13).translated(0, 2);
    if (leftAligned) r = r.withTrimmedLeft(6).withWidth(64);
    g.drawText(title, r, leftAligned ? juce::Justification::left
                                     : juce::Justification::centred);
}

void captionUnder(juce::Graphics& g, juce::Rectangle<int> knobBounds, const juce::String& text)
{
    g.setColour(col(L::kSilkscreen));
    g.setFont(silk(8.0f));
    g.drawText(text, knobBounds.getX() - 6, knobBounds.getBottom() + 1,
               knobBounds.getWidth() + 12, 10, juce::Justification::centred);
}

float clamp01(float v) { return juce::jlimit(0.0f, 1.0f, v); }

} // namespace

// --- SpriteKnob --------------------------------------------------------------
SpriteKnob::SpriteKnob(juce::String caption, L::Rgb capColour, float default01,
                       std::function<juce::String(float)> format)
    : caption_(std::move(caption)), cap_(capColour),
      value_(clamp01(default01)), default_(clamp01(default01)), format_(std::move(format))
{
    setTitle(caption_);
    refreshTooltip();
}
void SpriteKnob::refreshTooltip()
{
    if (format_) setTooltip(caption_ + ": " + format_(value_));
}
void SpriteKnob::setValue01(float v) { value_ = clamp01(v); refreshTooltip(); repaint(); }
void SpriteKnob::paint(juce::Graphics& g)
{
    auto b = getLocalBounds();
    auto knob = b.withHeight(b.getHeight() - 11); // reserva p/ rótulo embaixo
    drawTicks(g, knob.getCentre().toFloat(), knob.getWidth() * 0.5f + 1.0f, true);
    drawKnob(g, knob.toFloat(), cap_, value_, isEnabled());
    captionUnder(g, knob, caption_);
}
void SpriteKnob::mouseDown(const juce::MouseEvent& e)
{
    if (e.mods.isAltDown()) { setValue01(default_); return; }
    dragStartValue_ = value_;
}
void SpriteKnob::mouseDrag(const juce::MouseEvent& e)
{
    const float range = e.mods.isShiftDown() ? 600.0f : 180.0f; // Shift = fino
    setValue01(dragStartValue_ - (float) e.getDistanceFromDragStartY() / range);
}
void SpriteKnob::mouseDoubleClick(const juce::MouseEvent&) { setValue01(default_); }
void SpriteKnob::mouseWheelMove(const juce::MouseEvent&, const juce::MouseWheelDetails& w)
{
    setValue01(value_ + w.deltaY * 0.08f);
}

// --- ConcentricEqKnob ----------------------------------------------------------
ConcentricEqKnob::ConcentricEqKnob(Band band, const L::MixerOptions& options)
    : band_(band),
      cap_(band == Band::Hf ? L::kCapHf : band == Band::Hmf ? L::kCapHmf
           : band == Band::Lmf ? L::kCapLmf : L::lfCapColour(options)),
      hasQ_(band == Band::Hmf || band == Band::Lmf)
{
    setTitle(band == Band::Hf ? "EQ HF" : band == Band::Hmf ? "EQ HMF"
             : band == Band::Lmf ? "EQ LMF" : "EQ LF");
}
void ConcentricEqKnob::setValues(float f, float gn, float q)
{ freq_ = clamp01(f); gain_ = clamp01(gn); q_ = clamp01(q); repaint(); }
juce::Point<float> ConcentricEqKnob::centre() const
{ return { (float) L::kKnobRingD * 0.5f + 4.0f, getHeight() * 0.5f }; }
juce::Point<float> ConcentricEqKnob::qCentre() const
{ return { getWidth() - L::kKnobQD * 0.5f - 3.0f, getHeight() * 0.5f + 10.0f }; }
ConcentricEqKnob::Part ConcentricEqKnob::partAt(juce::Point<float> p) const
{
    if (hasQ_ && p.getDistanceFrom(qCentre()) <= L::kKnobQD * 0.5f + 2.0f) return Part::Q;
    const float r = p.getDistanceFrom(centre());
    if (r <= L::kKnobCentreD * 0.5f) return Part::Centre;
    if (r <= L::kKnobRingD * 0.5f + 3.0f) return Part::Ring;
    return Part::None;
}
float& ConcentricEqKnob::valueRef(Part p)
{ return p == Part::Ring ? freq_ : p == Part::Q ? q_ : gain_; }
float ConcentricEqKnob::defaultFor(Part p) const { return p == Part::Ring ? 0.5f : 0.5f; }

void ConcentricEqKnob::paint(juce::Graphics& g)
{
    const auto c = centre();
    // Anel externo (Hz): corpo maior, tampa da cor da banda em anel.
    auto ring = juce::Rectangle<float>((float) L::kKnobRingD, (float) L::kKnobRingD).withCentre(c);
    drawTicks(g, c, L::kKnobRingD * 0.5f + 1.0f, false);
    drawKnob(g, ring, cap_, freq_, isEnabled());
    // Centro (dB): knob menor sobreposto, mesma tampa, indicador próprio.
    auto mid = juce::Rectangle<float>((float) L::kKnobCentreD, (float) L::kKnobCentreD).withCentre(c);
    drawKnob(g, mid, cap_, gain_, isEnabled());
    // Rótulo da banda + extremos da escala (silkscreen).
    const char* name = band_ == Band::Hf ? "HF" : band_ == Band::Hmf ? "HMF"
                       : band_ == Band::Lmf ? "LMF" : "LF";
    const char* lo = band_ == Band::Hf ? "1.5k" : band_ == Band::Hmf ? "0.6k"
                     : band_ == Band::Lmf ? "0.2k" : "30";
    const char* hi = band_ == Band::Hf ? "16k" : band_ == Band::Hmf ? "7k"
                     : band_ == Band::Lmf ? "2.5k" : "450";
    g.setColour(col(L::kSilkscreen));
    g.setFont(silk(9.0f, true));
    g.drawText(name, 2, 0, 30, 11, juce::Justification::left);
    g.setFont(silk(7.5f));
    g.drawText(lo, 0, getHeight() - 10, 26, 10, juce::Justification::left);
    g.drawText(hi, 30, getHeight() - 10, 26, 10, juce::Justification::right);
    if (hasQ_)
    {
        auto q = juce::Rectangle<float>((float) L::kKnobQD, (float) L::kKnobQD).withCentre(qCentre());
        drawKnob(g, q, cap_, q_, isEnabled());
        g.setColour(col(L::kSilkscreen));
        g.setFont(silk(8.0f));
        g.drawText("Q", (int) qCentre().x - 8, (int) q.getY() - 11, 16, 10,
                   juce::Justification::centred);
    }
}
void ConcentricEqKnob::mouseDown(const juce::MouseEvent& e)
{
    dragPart_ = partAt(e.position);
    if (dragPart_ == Part::None) return;
    if (e.mods.isAltDown()) { valueRef(dragPart_) = defaultFor(dragPart_); repaint(); return; }
    dragStartValue_ = valueRef(dragPart_);
}
void ConcentricEqKnob::mouseDrag(const juce::MouseEvent& e)
{
    if (dragPart_ == Part::None) return;
    const float range = e.mods.isShiftDown() ? 600.0f : 180.0f;
    valueRef(dragPart_) = clamp01(dragStartValue_ - (float) e.getDistanceFromDragStartY() / range);
    repaint();
}
void ConcentricEqKnob::mouseDoubleClick(const juce::MouseEvent& e)
{
    const auto p = partAt(e.position);
    if (p != Part::None) { valueRef(p) = defaultFor(p); repaint(); }
}
void ConcentricEqKnob::mouseWheelMove(const juce::MouseEvent& e, const juce::MouseWheelDetails& w)
{
    // Scroll = ganho (dB); Shift+scroll = frequência (Hz) [proposta §2.2].
    float& v = e.mods.isShiftDown() ? freq_ : gain_;
    v = clamp01(v + w.deltaY * 0.08f);
    repaint();
}

// --- BeigeButton ---------------------------------------------------------------
BeigeButton::BeigeButton(juce::String label, L::Rgb ledColour)
    : juce::Button(label), led_(ledColour)
{
    setClickingTogglesState(true);
    setTitle(label);
}
void BeigeButton::paintButton(juce::Graphics& g, bool highlighted, bool down)
{
    auto b = getLocalBounds().toFloat().reduced(0.5f);
    if (down) b.translate(0.0f, 1.0f); // pressionado desce 1 px
    g.setColour(juce::Colours::black.withAlpha(0.35f));
    g.fillRoundedRectangle(b.translated(0.0f, 1.5f), 2.0f);
    auto base = col(L::kBeigeButton);
    if (highlighted && isEnabled()) base = base.brighter(0.06f);
    if (!isEnabled()) base = base.withSaturation(0.15f).darker(0.25f);
    juce::ColourGradient grad(base.brighter(0.10f), b.getTopLeft(),
                              base.darker(0.12f), b.getBottomLeft(), false);
    g.setGradientFill(grad);
    g.fillRoundedRectangle(b, 2.0f);
    g.setColour(juce::Colours::black.withAlpha(0.35f));
    g.drawRoundedRectangle(b, 2.0f, 0.8f);
    // LED no canto superior esquerdo.
    auto led = juce::Rectangle<float>(5.0f, 5.0f).withCentre({ b.getX() + 6.0f, b.getY() + 6.0f });
    const bool on = getToggleState() && isEnabled();
    g.setColour(on ? col(led_) : col(led_).darker(0.75f).withAlpha(0.55f));
    g.fillEllipse(led);
    if (on) { g.setColour(col(led_).withAlpha(0.35f)); g.fillEllipse(led.expanded(2.5f)); }
    g.setColour(col(L::kSilkscreen));
    g.setFont(silk(juce::jmin(10.0f, b.getHeight() * 0.52f), true));
    g.drawText(getButtonText(), b.toNearestInt(), juce::Justification::centred);
    if (hasKeyboardFocus(true))
    {
        g.setColour(col(L::kLedAmber));
        g.drawRoundedRectangle(b.expanded(1.5f), 3.0f, 1.2f);
    }
}

// --- LedMeter ------------------------------------------------------------------
LedMeter::LedMeter(Mode mode, juce::String caption)
    : mode_(mode), caption_(std::move(caption)) { setTitle(caption_); }
void LedMeter::setLevelDb(float db) { levelDb_ = db; repaint(); }
void LedMeter::setReductionDb(float db) { reductionDb_ = db; repaint(); }
void LedMeter::paint(juce::Graphics& g)
{
    auto b = getLocalBounds();
    g.setColour(col(L::kSilkscreen));
    g.setFont(silk(8.0f, true));
    g.drawText(caption_, b.withHeight(10), juce::Justification::centred);
    auto colArea = b.withTrimmedTop(11).withSizeKeepingCentre(L::kMeterW, b.getHeight() - 11);
    g.setColour(juce::Colour(0xff1c1e20));
    g.fillRoundedRectangle(colArea.toFloat(), 2.0f);
    constexpr int kSegs = 16;
    const float segH = (float) colArea.getHeight() / (float) kSegs;
    // Nível: 0 dB no topo .. -48 embaixo. GR: 0 no topo, acende p/ baixo até -20.
    const float frac = mode_ == Mode::Level
        ? clamp01((levelDb_ + 48.0f) / 51.0f)          // +3 .. -48
        : clamp01(-reductionDb_ / 20.0f);
    const int lit = (int) std::round(frac * kSegs);
    for (int i = 0; i < kSegs; ++i) // i=0 embaixo (nível) / topo (GR)
    {
        const float y = mode_ == Mode::Level
            ? colArea.getBottom() - (i + 1) * segH
            : colArea.getY() + i * segH;
        const float t = (float) i / (kSegs - 1); // 0=baixo/sem redução, 1=topo/máx
        L::Rgb c = mode_ == Mode::Level
            ? (t > 0.88f ? L::kLedRed : t > 0.72f ? L::kLedAmber : L::kLedGreen)
            : (t > 0.65f ? L::kLedRed : L::kLedAmber);
        const bool on = i < lit && isEnabled();
        g.setColour(on ? col(c) : col(c).darker(0.8f).withAlpha(0.35f));
        g.fillRect((float) colArea.getX() + 1.5f, y + 0.7f,
                   (float) colArea.getWidth() - 3.0f, segH - 1.4f);
    }
    // Escala impressa ao lado.
    g.setColour(col(L::kSilkscreen));
    g.setFont(silk(7.0f));
    const char* labelsLvl[] = { "0", "-6", "-12", "-24", "-48" };
    const char* labelsGr[]  = { "0", "-3", "-6", "-12", "-20" };
    const float posLvl[] = { 0.94f, 0.82f, 0.71f, 0.47f, 0.0f };
    const float posGr[]  = { 1.0f, 0.85f, 0.70f, 0.40f, 0.0f };
    for (int i = 0; i < 5; ++i)
    {
        const float t = mode_ == Mode::Level ? posLvl[i] : posGr[i];
        const float y = mode_ == Mode::Level
            ? colArea.getBottom() - t * colArea.getHeight()
            : colArea.getY() + (1.0f - t) * colArea.getHeight();
        g.drawText(mode_ == Mode::Level ? labelsLvl[i] : labelsGr[i],
                   colArea.getRight() + 2, (int) y - 4, 22, 8, juce::Justification::left);
    }
}

// --- SpriteFader ---------------------------------------------------------------
// Taper de console por tabela: (dB, posição 0..1 de baixo p/ cima).
namespace {
constexpr float kTaper[][2] = { {-60,0.00f},{-40,0.18f},{-20,0.42f},{-10,0.59f},
                                {-5,0.68f},{0,0.78f},{6,1.00f} };
float taperInterp(float x, int from, int to)
{
    for (int i = 1; i < 7; ++i)
        if (x <= kTaper[i][from] || i == 6)
        {
            const float t = (x - kTaper[i-1][from]) / (kTaper[i][from] - kTaper[i-1][from]);
            return kTaper[i-1][to] + juce::jlimit(0.0f, 1.0f, t) * (kTaper[i][to] - kTaper[i-1][to]);
        }
    return kTaper[6][to];
}
} // namespace
float SpriteFader::dbTo01(float db) { return taperInterp(juce::jlimit(-60.0f, 6.0f, db), 0, 1); }
float SpriteFader::dbFrom01(float v) { return taperInterp(clamp01(v), 1, 0); }

SpriteFader::SpriteFader(float defaultDb) : db_(defaultDb), defaultDb_(defaultDb)
{ setTitle("Fader"); }
void SpriteFader::setDb(float db)
{
    db_ = juce::jlimit(L::kFaderMinDb, L::kFaderMaxDb, db);
    setTooltip(juce::String(db_, 1) + " dB");
    repaint();
}
juce::Rectangle<float> SpriteFader::trackArea() const
{
    auto b = getLocalBounds().toFloat();
    const float travel = juce::jmin((float) L::kFaderTravel, b.getHeight() - L::kFaderCapH - 4.0f);
    return { b.getCentreX() - 3.0f, b.getCentreY() - travel * 0.5f, 6.0f, travel };
}
void SpriteFader::paint(juce::Graphics& g)
{
    const auto track = trackArea();
    g.setColour(juce::Colour(0xff1c1e20));
    g.fillRoundedRectangle(track, 3.0f);
    // Escala impressa dos dois lados.
    g.setColour(col(L::kSilkscreen));
    g.setFont(silk(7.5f));
    for (float db : { 6.0f, 0.0f, -5.0f, -10.0f, -20.0f, -40.0f })
    {
        const float y = track.getBottom() - dbTo01(db) * track.getHeight();
        const bool unity = db > -0.1f && db < 0.1f;
        g.setColour(col(L::kSilkscreen).withAlpha(unity ? 1.0f : 0.75f));
        g.fillRect(track.getX() - 7.0f, y - 0.5f, 5.0f, unity ? 1.6f : 1.0f);
        g.fillRect(track.getRight() + 2.0f, y - 0.5f, 5.0f, unity ? 1.6f : 1.0f);
        const auto txt = db > 0 ? "+" + juce::String((int) db) : juce::String((int) db);
        g.drawText(txt, (int) track.getX() - 30, (int) y - 4, 22, 8, juce::Justification::right);
        g.drawText(txt, (int) track.getRight() + 8, (int) y - 4, 22, 8, juce::Justification::left);
    }
    g.drawText("-inf", (int) track.getX() - 30, (int) track.getBottom() - 4, 22, 8,
               juce::Justification::right);
    // Cap bege com linha central.
    const float cy = track.getBottom() - dbTo01(db_) * track.getHeight();
    auto cap = juce::Rectangle<float>((float) L::kFaderCapW, (float) L::kFaderCapH)
                   .withCentre({ track.getCentreX(), cy });
    g.setColour(juce::Colours::black.withAlpha(0.35f));
    g.fillRoundedRectangle(cap.translated(0.0f, 2.0f), 2.0f);
    auto base = col(L::kBeigeButton);
    if (!isEnabled()) base = base.withSaturation(0.15f).darker(0.25f);
    juce::ColourGradient grad(base.brighter(0.12f), cap.getTopLeft(),
                              base.darker(0.15f), cap.getBottomLeft(), false);
    g.setGradientFill(grad);
    g.fillRoundedRectangle(cap, 2.0f);
    g.setColour(juce::Colours::black.withAlpha(0.4f));
    g.drawRoundedRectangle(cap, 2.0f, 0.8f);
    g.setColour(col(L::kLedRed).darker(0.2f));
    g.fillRect(cap.getX() + 2.0f, cy - 0.8f, cap.getWidth() - 4.0f, 1.6f);
}
void SpriteFader::setFromY(float y)
{
    const auto track = trackArea();
    setDb(dbFrom01((track.getBottom() - y) / track.getHeight()));
}
void SpriteFader::mouseDown(const juce::MouseEvent& e)
{
    if (e.mods.isAltDown()) { setDb(defaultDb_); return; }
    setFromY(e.position.y);
}
void SpriteFader::mouseDrag(const juce::MouseEvent& e) { setFromY(e.position.y); }
void SpriteFader::mouseDoubleClick(const juce::MouseEvent&) { setDb(defaultDb_); }
void SpriteFader::mouseWheelMove(const juce::MouseEvent&, const juce::MouseWheelDetails& w)
{ setDb(db_ + w.deltaY * 2.0f); }

// --- RouteButton ---------------------------------------------------------------
RouteButton::RouteButton() { setTitle("Saida"); }
void RouteButton::setMask(juce::uint32 mask) { mask_ = mask; repaint(); }
juce::String RouteButton::summary() const
{
    juce::StringArray parts;
    if (mask_ & 1u) parts.add("MST");
    for (int i = 0; i < 8; ++i)
        if (mask_ & (1u << (1 + i)))
            parts.add(juce::String(2 * i + 1) + "/" + juce::String(2 * i + 2));
    for (int i = 0; i < 16; ++i)
        if (mask_ & (1u << (9 + i))) parts.add("m" + juce::String(i + 1));
    return parts.isEmpty() ? juce::String::fromUTF8("\xe2\x80\x94") : parts.joinIntoString("+");
}
void RouteButton::paint(juce::Graphics& g)
{
    auto b = getLocalBounds().toFloat().reduced(0.5f);
    g.setColour(col(L::kNameplateBg).brighter(0.15f));
    g.fillRoundedRectangle(b, 2.0f);
    g.setColour(juce::Colours::black.withAlpha(0.4f));
    g.drawRoundedRectangle(b, 2.0f, 0.8f);
    g.setColour(col(L::kNameplateText));
    g.setFont(silk(9.5f, true));
    g.drawText(summary(), getLocalBounds(), juce::Justification::centred);
}
void RouteButton::mouseDown(const juce::MouseEvent&)
{
    if (!isEnabled()) return;
    juce::PopupMenu menu, stereo, mono;
    menu.addItem(1, "Master", true, (mask_ & 1u) != 0);
    for (int i = 0; i < 8; ++i)
        stereo.addItem(2 + i, "Estereo " + juce::String(2 * i + 1) + "/" + juce::String(2 * i + 2),
                       true, (mask_ & (1u << (1 + i))) != 0);
    for (int i = 0; i < 16; ++i)
        mono.addItem(10 + i, "Mono " + juce::String(i + 1), true,
                     (mask_ & (1u << (9 + i))) != 0);
    menu.addSubMenu("Pares estereo", stereo);
    menu.addSubMenu("Mono", mono);
    // Checklist: escolher alterna o destino e fecha (reabrir p/ outro).
    // [Limitação do esqueleto; CallOutBox proprio se incomodar — spec §6.]
    menu.showMenuAsync(juce::PopupMenu::Options().withTargetComponent(this),
        [this](int result) {
            if (result <= 0) return;
            const int bit = result == 1 ? 0 : result < 10 ? result - 1 : result - 1;
            mask_ ^= (1u << bit);
            repaint();
        });
}

// --- NamePlate -----------------------------------------------------------------
NamePlate::NamePlate(juce::String label) : label_(std::move(label)) {}
void NamePlate::setPresent(bool present) { present_ = present; repaint(); }
void NamePlate::paint(juce::Graphics& g)
{
    auto b = getLocalBounds().toFloat().reduced(0.5f);
    juce::ColourGradient grad(col(L::kNameplateBg).brighter(0.25f), b.getTopLeft(),
                              col(L::kNameplateBg), b.getBottomLeft(), false);
    g.setGradientFill(grad);
    g.fillRoundedRectangle(b, 2.0f);
    g.setColour(col(L::kNameplateText).withAlpha(present_ ? 1.0f : 0.4f));
    g.setFont(silk(10.5f, true));
    g.drawText(present_ ? label_ : juce::String::fromUTF8("\xe2\x80\x94"), getLocalBounds(),
               juce::Justification::centred);
}

// --- StripComponent ------------------------------------------------------------
namespace {
std::function<juce::String(float)> dbFmt(float lo, float hi, const char* unit)
{
    return [lo, hi, unit](float v) {
        return juce::String(lo + v * (hi - lo), 1) + " " + unit;
    };
}
} // namespace

StripComponent::StripComponent(int index, const L::MixerOptions& options)
    : index_(index), opt_(options),
      level_(LedMeter::Mode::Level, "LVL"), gr_(LedMeter::Mode::GainReduction, "GR"),
      dynThr_("THRESH", L::kCapDyn, 0.65f, dbFmt(-40, 0, "dB")),
      dynRatio_("RATIO", L::kCapDyn, 0.35f, dbFmt(1, 20, ":1")),
      dynMakeup_("MAKEUP", L::kCapDyn, 0.25f, dbFmt(0, 24, "dB")),
      dynRelease_("RELEASE", L::kCapDyn, 0.4f, dbFmt(50, 1000, "ms")),
      dynOn_("ON", L::kLedGreen), dynFast_("FAST", L::kLedAmber),
      hf_(ConcentricEqKnob::Band::Hf, options), hmf_(ConcentricEqKnob::Band::Hmf, options),
      lmf_(ConcentricEqKnob::Band::Lmf, options), lf_(ConcentricEqKnob::Band::Lf, options),
      hfBell_("BELL", L::kLedBlue), lfBell_("BELL", L::kLedBlue), eqOn_("EQ ON", L::kLedGreen),
      sendRev_("REV", L::kCapSendRev, 0.0f), sendPar_("PAR", L::kCapSendPar, 0.0f),
      pan_("PAN", L::kCapDyn, 0.5f), phase_(juce::String::fromUTF8("\xC3\x98"), L::kLedRed),
      cut_("CUT", L::kLedRed), solo_("SOLO", L::kLedAmber),
      plate_(L::kStripLabels[index])
{
    setTitle(L::kStripLabels[index]);
    if (opt_.showTrim)
        trim_ = std::make_unique<SpriteKnob>("TRIM", L::kCapDyn, 0.5f, dbFmt(-24, 24, "dB"));
    for (auto* c : std::initializer_list<juce::Component*>{
             &level_, &gr_, &dynThr_, &dynRatio_, &dynMakeup_, &dynRelease_,
             &dynOn_, &dynFast_, &hf_, &hmf_, &lmf_, &lf_, &hfBell_, &lfBell_,
             &eqOn_, &sendRev_, &sendPar_, &pan_, &phase_, &cut_, &solo_,
             &route_, &fader_, &plate_ })
        addAndMakeVisible(c);
    if (trim_) addAndMakeVisible(*trim_);
    setSize(L::kStripW, opt_.stripH);
}

int StripComponent::knobCount() const
{
    // dynamics 4 + EQ 10 (HF2+HMF3+LMF3+LF2) + sends 2 + pan 1 = 17 (+TRIM=18)
    return 17 + (opt_.showTrim ? 1 : 0);
}

void StripComponent::setPresent(bool present)
{
    present_ = present;
    plate_.setPresent(present);
    for (int i = 0; i < getNumChildComponents(); ++i)
        getChildComponent(i)->setEnabled(present);
    repaint();
}

void StripComponent::setDemoState(float levelDb, float grDb, float faderDb)
{
    level_.setLevelDb(levelDb);
    gr_.setReductionDb(grDb);
    fader_.setDb(faderDb);
}

juce::Rectangle<int> StripComponent::section(int idx) const
{
    const auto y = L::sectionOffsets(opt_);
    const auto h = L::sectionHeights(opt_);
    return { 0, y[(size_t) idx], L::kStripW, h[(size_t) idx] };
}

void StripComponent::resized()
{
    auto knobAt = [](juce::Component& c, int cx, int cy, int d)
    { c.setBounds(cx - d / 2, cy - d / 2, d, d + 11); }; // +11 = rótulo
    // Medidores
    {
        auto s = section(L::kSecMeters).reduced(L::kStripMarginX, 4);
        level_.setBounds(s.getX() + 2, s.getY(), 34, s.getHeight());
        gr_.setBounds(s.getCentreX() + 4, s.getY(), 34, s.getHeight());
    }
    // TRIM [pendente]
    if (trim_)
    {
        auto s = section(L::kSecTrim);
        knobAt(*trim_, L::kStripW / 2, s.getCentreY() - 5, L::kKnobSmallD);
    }
    // Dynamics 2x2 + ON/FAST
    {
        auto s = section(L::kSecDynamics);
        const int rowH = (s.getHeight() - 16 - 24) / 2;
        knobAt(dynThr_,     27, s.getY() + 16 + rowH / 2 - 4, L::kKnobDynD);
        knobAt(dynRatio_,   69, s.getY() + 16 + rowH / 2 - 4, L::kKnobDynD);
        knobAt(dynMakeup_,  27, s.getY() + 16 + rowH + rowH / 2 - 4, L::kKnobDynD);
        knobAt(dynRelease_, 69, s.getY() + 16 + rowH + rowH / 2 - 4, L::kKnobDynD);
        dynOn_.setBounds(10, s.getBottom() - 22, L::kButtonW, L::kButtonH);
        dynFast_.setBounds(52, s.getBottom() - 22, L::kButtonW, L::kButtonH);
    }
    // EQ: 4 bandas empilhadas; BELL ao lado de HF/LF; ON no rodapé do título
    {
        auto s = section(L::kSecEq).withTrimmedTop(15);
        const int bandH = s.getHeight() / 4;
        ConcentricEqKnob* bands[] = { &hf_, &hmf_, &lmf_, &lf_ };
        for (int i = 0; i < 4; ++i)
            bands[i]->setBounds(2, s.getY() + i * bandH, L::kStripW - 4, bandH);
        hfBell_.setBounds(58, s.getY() + 2, 34, 16);
        lfBell_.setBounds(58, s.getY() + 3 * bandH + 2, 34, 16);
        eqOn_.setBounds(L::kStripW - 42, section(L::kSecEq).getY() + 1, 38, 14);
    }
    // Sends
    {
        auto s = section(L::kSecSends);
        knobAt(sendRev_, 27, s.getCentreY() + 2, L::kKnobSmallD);
        knobAt(sendPar_, 69, s.getCentreY() + 2, L::kKnobSmallD);
    }
    // Pan + fase
    {
        auto s = section(L::kSecPanPhase);
        knobAt(pan_, 32, s.getCentreY() - 4, L::kKnobSmallD);
        phase_.setBounds(58, s.getCentreY() - 9, L::kButtonW, L::kButtonH);
    }
    // CUT / SOLO
    {
        auto s = section(L::kSecCutSolo);
        cut_.setBounds(7, s.getCentreY() - L::kCutSoloH / 2, L::kCutSoloW, L::kCutSoloH);
        solo_.setBounds(51, s.getCentreY() - L::kCutSoloH / 2, L::kCutSoloW, L::kCutSoloH);
    }
    // Rota, fader, plaqueta
    route_.setBounds(10, section(L::kSecRoute).getCentreY() - 10, 76, 20);
    fader_.setBounds(8, section(L::kSecFader).getY(), L::kStripW - 16,
                     section(L::kSecFader).getHeight());
    plate_.setBounds(8, section(L::kSecNameplate).getCentreY() - 10, L::kStripW - 16, 20);
}

void StripComponent::paint(juce::Graphics& g)
{
    paintFaceplate(g, getLocalBounds(), L::faceplateColour(opt_));
    drawScrew(g, { 10.0f, 7.0f });
    drawScrew(g, { (float) L::kStripW - 10.0f, 7.0f });
    drawScrew(g, { 10.0f, (float) getHeight() - 7.0f });
    drawScrew(g, { (float) L::kStripW - 10.0f, (float) getHeight() - 7.0f });
    sectionTitle(g, section(L::kSecDynamics), "DYNAMICS");
    sectionTitle(g, section(L::kSecEq), "EQUALISATION", true); // EQ ON à direita
    sectionTitle(g, section(L::kSecSends), "SENDS");
    if (!present_) // peça ausente: faceplate escurecida ~40% (spec §1)
    {
        g.setColour(juce::Colours::black.withAlpha(0.40f));
        g.fillRect(getLocalBounds());
    }
    else if (cut_.getToggleState()) // CUT ativo escurece levemente
    {
        g.setColour(juce::Colours::black.withAlpha(0.15f));
        g.fillRect(getLocalBounds());
    }
}

// --- BusStripComponent ---------------------------------------------------------
BusStripComponent::BusStripComponent(Kind kind, const L::MixerOptions& options)
    : kind_(kind), opt_(options),
      levelL_(LedMeter::Mode::Level, kind == Kind::Master ? "L" : "LVL"),
      levelR_(kind == Kind::Parallel ? LedMeter::Mode::GainReduction : LedMeter::Mode::Level,
              kind == Kind::Master ? "R" : kind == Kind::Parallel ? "GR" : "LVL"),
      plate_(kind == Kind::Parallel ? "PARALLEL" : kind == Kind::Reverb ? "REVERB" : "MASTER")
{
    setTitle(plate_.getName());
    addAndMakeVisible(levelL_);
    addAndMakeVisible(levelR_);
    addAndMakeVisible(fader_);
    addAndMakeVisible(plate_);
    if (kind_ == Kind::Parallel)
    {
        // Dynamics completa, SEM ON (core sempre comprime — spec §3).
        dynThr_     = std::make_unique<SpriteKnob>("THRESH", L::kCapDyn, 0.25f, dbFmt(-40, 0, "dB"));
        dynRatio_   = std::make_unique<SpriteKnob>("RATIO", L::kCapDyn, 0.37f, dbFmt(1, 20, ":1"));
        dynMakeup_  = std::make_unique<SpriteKnob>("MAKEUP", L::kCapDyn, 0.25f, dbFmt(0, 24, "dB"));
        dynRelease_ = std::make_unique<SpriteKnob>("RELEASE", L::kCapDyn, 0.07f, dbFmt(50, 1000, "ms"));
        dynFast_ = std::make_unique<BeigeButton>("FAST", L::kLedAmber);
        dynFast_->setToggleState(true, juce::dontSendNotification); // default do core
        for (auto* c : std::initializer_list<juce::Component*>{
                 dynThr_.get(), dynRatio_.get(), dynMakeup_.get(), dynRelease_.get(), dynFast_.get() })
            addAndMakeVisible(c);
    }
    if (kind_ == Kind::Master)
    {
        // DIM/MONO: proposta, parâmetro novo pendente de Gabriel (spec §3/§10).
        dim_ = std::make_unique<BeigeButton>("DIM", L::kLedAmber);
        mono_ = std::make_unique<BeigeButton>("MONO", L::kLedBlue);
        addAndMakeVisible(*dim_);
        addAndMakeVisible(*mono_);
    }
    fader_.setDb(kind_ == Kind::Master ? 0.0f : -8.0f); // returnDb default -8
    setSize(L::kStripW, opt_.stripH);
}

void BusStripComponent::setDemoState(float levelDb, float grDb, float faderDb)
{
    levelL_.setLevelDb(levelDb);
    if (kind_ == Kind::Parallel) levelR_.setReductionDb(grDb);
    else levelR_.setLevelDb(levelDb - 1.5f);
    fader_.setDb(faderDb);
}

juce::Rectangle<int> BusStripComponent::section(int idx) const
{
    const auto y = L::sectionOffsets(opt_);
    const auto h = L::sectionHeights(opt_);
    return { 0, y[(size_t) idx], L::kStripW, h[(size_t) idx] };
}

void BusStripComponent::resized()
{
    auto knobAt = [](juce::Component& c, int cx, int cy, int d)
    { c.setBounds(cx - d / 2, cy - d / 2, d, d + 11); };
    {
        auto s = section(L::kSecMeters).reduced(L::kStripMarginX, 4);
        levelL_.setBounds(s.getX() + 2, s.getY(), 34, s.getHeight());
        levelR_.setBounds(s.getCentreX() + 4, s.getY(), 34, s.getHeight());
    }
    if (dynThr_)
    {
        auto s = section(L::kSecDynamics);
        const int rowH = (s.getHeight() - 16 - 24) / 2;
        knobAt(*dynThr_,     27, s.getY() + 16 + rowH / 2 - 4, L::kKnobDynD);
        knobAt(*dynRatio_,   69, s.getY() + 16 + rowH / 2 - 4, L::kKnobDynD);
        knobAt(*dynMakeup_,  27, s.getY() + 16 + rowH + rowH / 2 - 4, L::kKnobDynD);
        knobAt(*dynRelease_, 69, s.getY() + 16 + rowH + rowH / 2 - 4, L::kKnobDynD);
        dynFast_->setBounds(31, s.getBottom() - 22, L::kButtonW, L::kButtonH);
    }
    if (dim_)
    {
        auto s = section(L::kSecCutSolo);
        dim_->setBounds(7, s.getCentreY() - L::kCutSoloH / 2, L::kCutSoloW, L::kCutSoloH);
        mono_->setBounds(51, s.getCentreY() - L::kCutSoloH / 2, L::kCutSoloW, L::kCutSoloH);
    }
    // Fader e plaqueta alinhados com as strips (mesma grade).
    fader_.setBounds(8, section(L::kSecFader).getY(), L::kStripW - 16,
                     section(L::kSecFader).getHeight());
    plate_.setBounds(8, section(L::kSecNameplate).getCentreY() - 10, L::kStripW - 16, 20);
}

void BusStripComponent::paint(juce::Graphics& g)
{
    paintFaceplate(g, getLocalBounds(), L::kFaceplateBus);
    drawScrew(g, { 10.0f, 7.0f });
    drawScrew(g, { (float) L::kStripW - 10.0f, 7.0f });
    drawScrew(g, { 10.0f, (float) getHeight() - 7.0f });
    drawScrew(g, { (float) L::kStripW - 10.0f, (float) getHeight() - 7.0f });
    if (kind_ == Kind::Parallel)
    {
        sectionTitle(g, section(L::kSecDynamics), "DYNAMICS");
        auto s = section(L::kSecEq);
        sectionTitle(g, s, "PARALLEL");
        g.setColour(col(L::kSilkscreen).withAlpha(0.75f));
        g.setFont(silk(8.5f));
        g.drawFittedText("sem ON: o core\nsempre comprime.\n\n[CUT do retorno:\nproposta]",
                         s.reduced(8, 24), juce::Justification::centredTop, 6);
    }
    if (kind_ == Kind::Reverb)
    {
        // Sala fica no topo (decisão registrada); aqui só retorno.
        // Espaço reservado p/ decay/pre-delay se Gabriel quiser (spec §3).
        auto s = section(L::kSecEq);
        sectionTitle(g, s, "REVERB");
        g.setColour(col(L::kSilkscreen).withAlpha(0.75f));
        g.setFont(silk(8.5f));
        g.drawFittedText("sala no topo;\nsends dosam.\n\n[decay/pre-delay:\npendente]",
                         s.reduced(8, 24), juce::Justification::centredTop, 6);
    }
    if (kind_ == Kind::Master)
    {
        auto s = section(L::kSecEq);
        sectionTitle(g, s, "MASTER");
        g.setColour(col(L::kSilkscreen).withAlpha(0.75f));
        g.setFont(silk(8.5f));
        g.drawFittedText("[DIM/MONO:\nproposta]",
                         section(L::kSecSends).reduced(8, 6),
                         juce::Justification::centredTop, 3);
    }
    // Rótulo do fader de retorno/master acima do fader.
    g.setColour(col(L::kSilkscreen));
    g.setFont(silk(8.5f, true));
    g.drawText(kind_ == Kind::Master ? "MASTER" : "RETURN",
               section(L::kSecRoute), juce::Justification::centred);
}

// --- MixerView -----------------------------------------------------------------
MixerView::MixerView(const L::MixerOptions& options) : opt_(options)
{
    setWantsKeyboardFocus(true);
    for (int i = 0; i < L::kStripCount; ++i)
    {
        strips_[(size_t) i] = std::make_unique<StripComponent>(i, opt_);
        stripRow_.addAndMakeVisible(*strips_[(size_t) i]);
    }
    stripRow_.setSize(L::kStripCount * L::kStripW, opt_.stripH);
    viewport_.setViewedComponent(&stripRow_, false);
    viewport_.setScrollBarsShown(false, true); // só horizontal
    viewport_.setScrollBarThickness(10);
    addAndMakeVisible(viewport_);
    const BusStripComponent::Kind kinds[L::kBusCount] = {
        BusStripComponent::Kind::Parallel, BusStripComponent::Kind::Reverb,
        BusStripComponent::Kind::Master };
    for (int i = 0; i < L::kBusCount; ++i)
    {
        buses_[(size_t) i] = std::make_unique<BusStripComponent>(kinds[i], opt_);
        addAndMakeVisible(*buses_[(size_t) i]);
    }
    startTimerHz(30); // medidores (spec §7); sem fonte, mantém demo
}

void MixerView::scrollToStrip(int i)
{
    viewport_.setViewPosition(i * L::kStripW, 0);
}

bool MixerView::keyPressed(const juce::KeyPress& key)
{
    const int cur = viewport_.getViewPositionX() / L::kStripW;
    if (key == juce::KeyPress::leftKey)  { scrollToStrip(juce::jmax(0, cur - 1)); return true; }
    if (key == juce::KeyPress::rightKey) { scrollToStrip(juce::jmin(L::kStripCount - 1, cur + 1)); return true; }
    return false;
}

void MixerView::timerCallback()
{
    if (!meterSource) return;
    for (int i = 0; i < L::kStripCount; ++i)
    {
        float lvl = -60.0f, gr = 0.0f;
        meterSource(i, lvl, gr);
        strips_[(size_t) i]->setDemoState(lvl, gr, strips_[(size_t) i]->fader().db());
    }
}

void MixerView::resized()
{
    auto b = getLocalBounds();
    b.removeFromLeft(L::kWoodSideW);
    b.removeFromRight(L::kWoodSideW);
    auto busArea = b.removeFromRight(L::kBusCount * L::kStripW);
    b.removeFromRight(L::kBusSeparatorW);
    viewport_.setBounds(b);
    for (int i = 0; i < L::kStripCount; ++i)
        strips_[(size_t) i]->setBounds(i * L::kStripW, 0, L::kStripW, opt_.stripH);
    for (int i = 0; i < L::kBusCount; ++i)
        buses_[(size_t) i]->setBounds(busArea.getX() + i * L::kStripW, 0,
                                      L::kStripW, opt_.stripH);
}

void MixerView::paint(juce::Graphics& g)
{
    // Laterais de madeira (placeholder vetorial; textura vem do pipeline 3D).
    for (int side = 0; side < 2; ++side)
    {
        auto r = side == 0 ? getLocalBounds().withWidth(L::kWoodSideW)
                           : getLocalBounds().withLeft(getWidth() - L::kWoodSideW);
        juce::ColourGradient grad(col(L::kWood).brighter(0.15f), r.getTopLeft().toFloat(),
                                  col(L::kWood).darker(0.25f), r.getBottomLeft().toFloat(), false);
        g.setGradientFill(grad);
        g.fillRect(r);
        g.setColour(juce::Colours::black.withAlpha(0.25f));
        for (int x = 3; x < L::kWoodSideW; x += 5)
            g.fillRect(r.getX() + x, 0, 1, getHeight());
    }
    // Separador com sombra antes dos buses fixos.
    const int sepX = getWidth() - L::kWoodSideW - L::kBusCount * L::kStripW - L::kBusSeparatorW;
    g.setColour(juce::Colours::black.withAlpha(0.5f));
    g.fillRect(sepX, 0, L::kBusSeparatorW, getHeight());
}

} // namespace od::mixer_ui
