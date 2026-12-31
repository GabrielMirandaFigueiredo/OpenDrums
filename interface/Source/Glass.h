#pragma once
#include <juce_gui_basics/juce_gui_basics.h>

// Linguagem aprovada (interface-2-browser-lateral): vidro escuro
// translúcido, acento âmbar quente, cantos arredondados, borda fina.
// Luzia: âmbar casa com a luz quente da cena; azul frio só como rim.
namespace od
{
inline juce::String U(const char* s) { return juce::String::fromUTF8(s); }
inline const juce::Colour amber      { 0xffe8a33d };
inline const juce::Colour amberSoft  { 0xfff2c078 };
inline const juce::Colour ink        { 0xfff3ede2 };
inline const juce::Colour inkDim     { 0xffb9b2a4 };
inline const juce::Colour glassPanel { 0xd9141418 };
inline const juce::Colour glassCard  { 0xb324242c };
inline const juce::Colour glassLine  { 0x33ffffff };

inline void paintGlass(juce::Graphics& g, juce::Rectangle<float> r,
                       float corner = 12.0f, bool selected = false)
{
    g.setColour(selected ? juce::Colour(0xcc3a2a14) : glassCard);
    g.fillRoundedRectangle(r, corner);
    g.setColour(selected ? amber.withAlpha(0.85f) : glassLine);
    g.drawRoundedRectangle(r.reduced(0.5f), corner, selected ? 1.4f : 1.0f);
    if (selected) { // filete âmbar à esquerda, como no mockup aprovado
        g.setColour(amber);
        g.fillRoundedRectangle(r.withWidth(3.0f).reduced(0, corner * 0.6f), 1.5f);
    }
}

class GlassLookAndFeel : public juce::LookAndFeel_V4
{
public:
    GlassLookAndFeel()
    {
        setColour(juce::ComboBox::backgroundColourId, juce::Colour(0xcc1c1c22));
        setColour(juce::ComboBox::textColourId, ink);
        setColour(juce::ComboBox::outlineColourId, glassLine);
        setColour(juce::ComboBox::arrowColourId, amber);
        setColour(juce::PopupMenu::backgroundColourId, juce::Colour(0xf21a1a20));
        setColour(juce::PopupMenu::textColourId, ink);
        setColour(juce::PopupMenu::highlightedBackgroundColourId, juce::Colour(0xff4a3517));
        setColour(juce::PopupMenu::highlightedTextColourId, amberSoft);
        setColour(juce::TextButton::buttonColourId, juce::Colour(0xcc26262e));
        setColour(juce::TextButton::buttonOnColourId, juce::Colour(0xff4a3517));
        setColour(juce::TextButton::textColourOffId, ink);
        setColour(juce::TextButton::textColourOnId, amberSoft);
        setColour(juce::Label::textColourId, ink);
        setColour(juce::Slider::textBoxTextColourId, ink);
        setColour(juce::Slider::textBoxOutlineColourId, juce::Colours::transparentBlack);
        setColour(juce::ScrollBar::thumbColourId, juce::Colour(0x99e8a33d));
        setColour(juce::ScrollBar::trackColourId, juce::Colours::transparentBlack);
        setColour(juce::ScrollBar::backgroundColourId, juce::Colours::transparentBlack);
    }

    void drawRotarySlider(juce::Graphics& g, int x, int y, int w, int h,
                          float pos, float start, float end,
                          juce::Slider&) override
    {
        auto r = juce::Rectangle<float>((float) x, (float) y, (float) w, (float) h)
                     .reduced(3.0f);
        auto centre = r.getCentre();
        float radius = juce::jmin(r.getWidth(), r.getHeight()) * 0.5f;
        float angle = start + pos * (end - start);
        // arco de valor em âmbar sobre trilho escuro
        juce::Path track, value;
        track.addCentredArc(centre.x, centre.y, radius, radius, 0, start, end, true);
        value.addCentredArc(centre.x, centre.y, radius, radius, 0, start, angle, true);
        g.setColour(juce::Colour(0x55ffffff));
        g.strokePath(track, juce::PathStrokeType(3.0f, juce::PathStrokeType::curved,
                                                 juce::PathStrokeType::rounded));
        g.setColour(amber);
        g.strokePath(value, juce::PathStrokeType(3.0f, juce::PathStrokeType::curved,
                                                 juce::PathStrokeType::rounded));
        // corpo do knob: metal escuro com luz quente no topo
        auto body = juce::Rectangle<float>(radius * 1.55f, radius * 1.55f)
                        .withCentre(centre);
        juce::ColourGradient grad(juce::Colour(0xff4a4a52), body.getTopLeft(),
                                  juce::Colour(0xff17171c), body.getBottomRight(), false);
        g.setGradientFill(grad);
        g.fillEllipse(body);
        g.setColour(glassLine);
        g.drawEllipse(body, 1.0f);
        juce::Point<float> p1 = centre.getPointOnCircumference(radius * 0.45f, angle);
        juce::Point<float> p2 = centre.getPointOnCircumference(radius * 0.72f, angle);
        g.setColour(amberSoft);
        g.drawLine({ p1, p2 }, 2.4f);
    }

    void drawLinearSlider(juce::Graphics& g, int x, int y, int w, int h,
                          float sliderPos, float, float,
                          juce::Slider::SliderStyle, juce::Slider&) override
    {
        auto track = juce::Rectangle<float>((float) x, y + h * 0.5f - 2.0f,
                                            (float) w, 4.0f);
        g.setColour(juce::Colour(0x44ffffff));
        g.fillRoundedRectangle(track, 2.0f);
        g.setColour(amber);
        g.fillRoundedRectangle(track.withWidth(sliderPos - x), 2.0f);
        g.setColour(ink);
        g.fillEllipse(sliderPos - 7.0f, y + h * 0.5f - 7.0f, 14.0f, 14.0f);
        g.setColour(amber);
        g.drawEllipse(sliderPos - 7.0f, y + h * 0.5f - 7.0f, 14.0f, 14.0f, 1.6f);
    }

    void drawButtonBackground(juce::Graphics& g, juce::Button& b,
                              const juce::Colour&, bool highlighted, bool down) override
    {
        auto r = b.getLocalBounds().toFloat().reduced(0.5f);
        bool on = b.getToggleState();
        g.setColour(on ? juce::Colour(0xdd4a3517)
                       : highlighted || down ? juce::Colour(0xdd33333c)
                                             : juce::Colour(0xb324242c));
        g.fillRoundedRectangle(r, 9.0f);
        g.setColour(on ? amber.withAlpha(0.9f) : glassLine);
        g.drawRoundedRectangle(r, 9.0f, 1.0f);
    }

    juce::Font getTextButtonFont(juce::TextButton&, int height) override
    { return juce::Font(juce::jmin(15.0f, height * 0.55f)); }
};

// Botão de lista (kit / estilo / groove) no vidro aprovado.
class GlassRow : public juce::Button
{
public:
    GlassRow(juce::String main, juce::String sub = {})
        : Button(main), mainText(std::move(main)), subText(std::move(sub)) {}
    void paintButton(juce::Graphics& g, bool highlighted, bool) override
    {
        auto r = getLocalBounds().toFloat().reduced(1.0f);
        paintGlass(g, r, 10.0f, getToggleState());
        if (highlighted && ! getToggleState())
        { g.setColour(juce::Colour(0x18ffffff)); g.fillRoundedRectangle(r, 10.0f); }
        auto text = r.reduced(14.0f, 4.0f);
        g.setColour(getToggleState() ? amberSoft : ink);
        g.setFont(juce::Font(15.5f, getToggleState() ? juce::Font::bold
                                                     : juce::Font::plain));
        if (subText.isEmpty())
            g.drawText(mainText, text, juce::Justification::centredLeft);
        else {
            g.drawText(mainText, text.removeFromTop(text.getHeight() * 0.58f),
                       juce::Justification::bottomLeft);
            g.setColour(inkDim); g.setFont(11.5f);
            g.drawText(subText, text, juce::Justification::topLeft);
        }
    }
private:
    juce::String mainText, subText;
};

// Miniatura vetorial da peça (placeholder até os sprites 3D da cena v2):
// casco na cor do kit, pele porosa clara / bronze martelado no prato.
class PieceThumb : public juce::Button
{
public:
    PieceThumb(int pieceIndex, juce::Colour shell)
        : Button({}), piece(pieceIndex), shellColour(shell) {}
    void setShell(juce::Colour c) { shellColour = c; repaint(); }
    void setImage(juce::Image img) { sprite = img; repaint(); }
    void setDisplayName(juce::String n, bool isCymbal)
    { displayName = std::move(n); cymbal = isCymbal; repaint(); }
    juce::String displayName; bool cymbal = false;
    void paintButton(juce::Graphics& g, bool highlighted, bool) override;
private:
    int piece; juce::Colour shellColour; juce::Image sprite;
};
} // namespace od
