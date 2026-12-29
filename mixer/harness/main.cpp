// Harness mínimo do esqueleto Mixer SSL: monta a MixerView com valores de
// demonstração, renderiza para PNG rotulado como ESQUELETO e confere a conta
// de knobs/seções. Sem janela (rodar sob xvfb-run no Linux headless).
// Uso: mixer_harness [saida.png]   (default: esqueleto-mixer.png)
#include "../MixerComponents.h"
#include <cstdio>

using namespace od::mixer_ui;
namespace L = od::mixer_layout;

int main(int argc, char** argv)
{
    juce::ScopedJuceInitialiser_GUI juceInit;
    const juce::File out = juce::File::getCurrentWorkingDirectory()
                               .getChildFile(argc > 1 ? argv[1] : "esqueleto-mixer.png");

    const L::MixerOptions opt; // decisões pendentes: defaults de MixerLayout.h
    MixerView view(opt);

    // Valores de demonstração variados (medidores, faders, estados).
    const float levels[L::kStripCount] = { -4,-7,-12,-15,-18,-10,-9,-6,-8,-11,-20,-60,-16,-14 };
    const float grs[L::kStripCount]    = { -3,-6,-2,-1,0,-4,0,-2,-1,0,0,0,0,-2 };
    const float faders[L::kStripCount] = { 0,-2,-5,-6,-7,-4,-3,-8,-9,-6,-12,0,-14,-10 };
    for (int i = 0; i < L::kStripCount; ++i)
    {
        view.strip(i).setDemoState(levels[i], grs[i], faders[i]);
        view.strip(i).panKnob().setValue01(0.5f + 0.04f * float(i - 6));
    }
    view.strip(11).setPresent(false); // china ausente neste kit: apagada, não some
    view.strip(10).cutButton().setToggleState(true, juce::dontSendNotification);
    view.strip(1).soloButton().setToggleState(true, juce::dontSendNotification);
    view.strip(0).phaseButton().setToggleState(true, juce::dontSendNotification);
    view.bus(0).setDemoState(-9.0f, -7.0f, -8.0f);  // paralelo
    view.bus(1).setDemoState(-13.0f, 0.0f, -8.0f);  // reverb
    view.bus(2).setDemoState(-5.0f, 0.0f, 0.0f);    // master

    // Largura mostra ~12 strips + buses fixos: a 13ª cortada indica a rolagem.
    constexpr int kBannerH = 34;
    const int width = 1500, height = opt.stripH + 10 + kBannerH; // +10: scrollbar
    view.setSize(width, opt.stripH + 10);

    juce::Image img(juce::Image::RGB, width, height, true);
    {
        juce::Graphics g(img);
        g.fillAll(juce::Colour(0xff202226));
        g.setColour(juce::Colours::white);
        g.setFont(juce::Font(juce::FontOptions(17.0f).withStyle("Bold")));
        g.drawText("ESQUELETO - tela Mixer console (desenho vetorial placeholder, "
                   "NAO e o visual final)  |  decisoes pendentes em MixerLayout.h",
                   12, 0, width - 24, kBannerH, juce::Justification::centredLeft);
        auto snapshot = view.createComponentSnapshot(view.getLocalBounds(), true, 1.0f);
        g.drawImageAt(snapshot, 0, kBannerH);
    }
    out.deleteFile();
    juce::FileOutputStream stream(out);
    if (!stream.openedOk() || !juce::PNGImageFormat().writeImageToStream(img, stream))
    {
        std::fprintf(stderr, "falha ao escrever %s\n", out.getFullPathName().toRawUTF8());
        return 1;
    }

    // Conferências rápidas do esqueleto.
    const auto heights = L::sectionHeights(opt);
    int total = 0; for (int h : heights) total += h;
    std::printf("strip: %dx%d  secoes somam %d  knobs/strip: %d (TRIM %s)\n",
                L::kStripW, opt.stripH, total, view.strip(0).knobCount(),
                opt.showTrim ? "ligado" : "desligado");
    std::printf("fader taper: -60dB=%.2f -20=%.2f -10=%.2f 0=%.2f +6=%.2f; "
                "inverso(0.78)=%.1f dB\n",
                SpriteFader::dbTo01(-60), SpriteFader::dbTo01(-20),
                SpriteFader::dbTo01(-10), SpriteFader::dbTo01(0),
                SpriteFader::dbTo01(6), SpriteFader::dbFrom01(0.78f));
    std::printf("screenshot: %s (%dx%d)\n", out.getFullPathName().toRawUTF8(), width, height);
    return (total == opt.stripH) ? 0 : 2;
}
