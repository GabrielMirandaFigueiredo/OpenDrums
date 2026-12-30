#pragma once
#include "Glass.h"
#include "InterfacePrefs.h"

// Primeira abertura guiada (melhoria aprovada por Gabriel,
// 28/12/2026 23:07 -03): 4 passos curtos em overlay glass/âmbar,
// dispensável a qualquer momento (Pular/×) e não repete — a marca
// fica nas prefs da interface (InterfacePrefs.h). Reabre pelo botão
// "Guia de boas-vindas" nas Settings. Logo no topo continua visível
// atrás do véu; o cartão não cobre a barra superior.
namespace od
{
class Onboarding : public juce::Component
{
public:
    Onboarding()
    {
        title.setFont(juce::Font(21.0f, juce::Font::bold));
        title.setColour(juce::Label::textColourId, amberSoft);
        addAndMakeVisible(title);
        body.setFont(14.5f);
        body.setColour(juce::Label::textColourId, ink);
        body.setJustificationType(juce::Justification::topLeft);
        addAndMakeVisible(body);
        stepLabel.setFont(11.5f);
        stepLabel.setColour(juce::Label::textColourId, inkDim);
        addAndMakeVisible(stepLabel);
        skipButton.setButtonText(U("Pular guia"));
        skipButton.onClick = [this] { finish(); };
        addAndMakeVisible(skipButton);
        backButton.setButtonText(U("Anterior"));
        backButton.onClick = [this] { setStep(step - 1); };
        addAndMakeVisible(backButton);
        nextButton.onClick = [this] {
            if (step >= numSteps - 1) finish();
            else setStep(step + 1);
        };
        addAndMakeVisible(nextButton);
        setVisible(false);
    }

    // Mostra se nunca viu (primeira abertura); force = reabrir manual.
    void maybeShow(bool force = false)
    {
        if (! force && prefs::onboardingSeen()) return;
        setStep(0);
        setVisible(true);
        toFront(false);
        repaint();
    }
    void finish()
    {
        prefs::markOnboardingSeen();   // não repete
        setVisible(false);
        if (onFinished) onFinished();
    }
    bool isShowing() const { return isVisible(); }
    int currentStep() const { return step; }
    void setStepForCapture(int s) { setStep(s); }
    std::function<void()> onFinished;

    static constexpr int numSteps = 4;

    void paint(juce::Graphics& g) override
    {
        // Véu só abaixo da barra superior (logo/topo seguem visíveis).
        g.setColour(juce::Colour(0x990a0a0e));
        g.fillRect(getLocalBounds().withTrimmedTop(56));
        paintGlass(g, cardBounds().toFloat(), 16.0f);
        // Pontinhos de progresso.
        auto card = cardBounds().reduced(26, 20);
        auto dots = card.removeFromBottom(14);
        const int dot = 8, gap = 10;
        int x = dots.getCentreX() - (numSteps * dot + (numSteps - 1) * gap) / 2;
        for (int i = 0; i < numSteps; ++i)
        {
            g.setColour(i == step ? amber : juce::Colour(0x55ffffff));
            g.fillEllipse((float) x, (float) dots.getCentreY() - dot / 2.0f,
                          (float) dot, (float) dot);
            x += dot + gap;
        }
    }

    void resized() override
    {
        auto card = cardBounds().reduced(26, 20);
        stepLabel.setBounds(card.removeFromTop(18));
        title.setBounds(card.removeFromTop(32));
        card.removeFromTop(6);
        body.setBounds(card.removeFromTop(118));
        card.removeFromBottom(18);   // pontinhos (paint)
        auto buttons = card.removeFromBottom(40);
        nextButton.setBounds(buttons.removeFromRight(150).reduced(0, 3));
        buttons.removeFromRight(10);
        backButton.setBounds(buttons.removeFromRight(110).reduced(0, 3));
        skipButton.setBounds(buttons.removeFromLeft(110).reduced(0, 3));
    }

    void mouseDown(const juce::MouseEvent&) override {}  // modal

private:
    struct Step { const char* title; const char* body; };
    static const Step& stepAt(int i)
    {
        static const Step steps[numSteps] = {
            { "Bem-vindo ao OpenDrums",
              "Bateria acústica fotorrealista da Yaguareté Audio. "
              "Clique numa peça do kit para ouvir (o lugar do clique "
              "escolhe a zona: centro, borda, cúpula) ou use o botão "
              "“Ouvir Peça”. Troque de kit no browser à esquerda e "
              "ajuste volume/tuning da peça selecionada no cartão." },
            { "Sala, reverb e Mixer",
              "No topo, o seletor de sala muda o cenário e o som; o "
              "knob Reverb ao lado dosa a sala sem abrir o Mixer; "
              "plate e gated também estão no seletor de sala. "
              "A aba Mixer é o console SSL: um canal por peça, com "
              "EQ de 4 bandas e compressão." },
            { "Grooves p/ tocar e arrastar",
              "Na aba Grooves, filtre por gênero/família/seção, "
              "aperte ▶ Tocar para ouvir com o kit atual e arraste "
              "o MIDI direto p/ a sua DAW. BPM, velocity, humanize "
              "e swing ficam no transporte, embaixo." },
            { "Kits e apoio",
              "Em “Baixar kits” (browser da tela Kit ou Settings) "
              "você baixa os kits opcionais: sem bleed é o padrão "
              "leve, com bleed é opt-in; o Studio já vem incluso. "
              "Settings também importa kit SFZ seu e mapeia MIDI "
              "Learn. O menu esquerdo mostra só os kits instalados; "
              "no topo ficam Desfazer/Refazer e o Check for Updates. "
              "Gostou? O botão "
              "Donate nas Settings apoia a Yaguareté Audio." },
        };
        return steps[juce::jlimit(0, numSteps - 1, i)];
    }
    void setStep(int s)
    {
        step = juce::jlimit(0, numSteps - 1, s);
        stepLabel.setText(U("GUIA RÁPIDO · PASSO ") + juce::String(step + 1)
                              + " DE " + juce::String(numSteps),
                          juce::dontSendNotification);
        title.setText(U(stepAt(step).title), juce::dontSendNotification);
        body.setText(U(stepAt(step).body), juce::dontSendNotification);
        backButton.setEnabled(step > 0);
        nextButton.setButtonText(step >= numSteps - 1 ? U("Começar")
                                                      : U("Próximo"));
        repaint();
    }
    juce::Rectangle<int> cardBounds() const
    {
        auto area = getLocalBounds().withTrimmedTop(56).withTrimmedBottom(24);
        return area.withSizeKeepingCentre(juce::jmin(620, area.getWidth() - 48),
                                          320);
    }
    int step = 0;
    juce::Label title, body, stepLabel;
    juce::TextButton skipButton, backButton, nextButton;
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(Onboarding)
};
} // namespace od
