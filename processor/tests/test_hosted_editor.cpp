// Selftest + screenshots da interface hospedada no processor
// (Vera+Luzia, 28/12/2026). Uso:
//   xvfb-run -a ./test_hosted_editor [--screenshot <dir>] [--all-kits]
// Sem --all-kits carrega só kits leves (RAM da VM compartilhada com as
// outras frentes); --all-kits carrega os 11 + percussão um a um
// (Bleed C: sem bleed preferido), liberando o anterior a cada troca.
// Screenshots são do código real, com a faixa de rótulo do editor.
#include "../Source/PluginEditor.h"

#include <cmath>
#include <iostream>

using namespace odproc;

static int fails = 0;
static void check(bool ok, const juce::String& name) {
    std::cout << (ok ? "PASS " : "FAIL ") << name << "\n";
    if (!ok) ++fails;
}

static void renderBlocks(OpenDrumsProcessor& proc, int blocks = 8,
                         juce::MidiBuffer midi = {}) {
    juce::AudioBuffer<float> buffer(2, 512);
    for (int i = 0; i < blocks; ++i) {
        buffer.clear();
        juce::MidiBuffer m = i == 0 ? midi : juce::MidiBuffer{};
        proc.processBlock(buffer, m);
    }
}

static void settle(OpenDrumsProcessor& proc) {
    // No plugin o timer coleta tails/garbage; no teste, bombear a
    // message loop e renderizar ate a troca pendente publicar.
    for (int i = 0; i < 40; ++i) {
        juce::MessageManager::getInstance()->runDispatchLoopUntil(10);
        renderBlocks(proc, 20);
    }
}

static float renderPeak(OpenDrumsProcessor& proc, int blocks = 40) {
    juce::AudioBuffer<float> buffer(2, 512);
    float peak = 0.0f;
    for (int i = 0; i < blocks; ++i) {
        buffer.clear();
        juce::MidiBuffer m;
        proc.processBlock(buffer, m);
        peak = juce::jmax(peak, buffer.getMagnitude(0, 512));
    }
    return peak;
}

static bool saveScreenshot(juce::Component& editor, const juce::File& file) {
    auto image = editor.createComponentSnapshot(editor.getLocalBounds());
    file.deleteFile(); // FileOutputStream não trunca: sem isto o PNG
                       // novo é anexado e o leitor vê a imagem antiga
    juce::FileOutputStream stream(file);
    if (!stream.openedOk()) return false;
    juce::PNGImageFormat png;
    return png.writeImageToStream(image, stream);
}

int main(int argc, char** argv) {
    juce::ScopedJuceInitialiser_GUI juceInit;
    juce::String screenshotDir;
    bool allKits = false;
    for (int i = 1; i < argc; ++i) {
        juce::String arg(argv[i]);
        if (arg == "--screenshot" && i + 1 < argc) screenshotDir = argv[++i];
        else if (arg == "--all-kits") allKits = true;
    }

    OpenDrumsProcessor proc;
    proc.prepareToPlay(48000.0, 512);
    // Pré-carrega um kit leve: sem isso o editor carrega o Studio async
    // ao abrir (2,4 GB de RAM com bleed nesta máquina, até o streaming)
    // e o teste competiria por memória com as outras frentes.
    proc.loadKitSync(resolveFactoryKit("vintage", false).packDir);
    renderBlocks(proc, 2);
    // Editor real hospedado.
    std::unique_ptr<juce::AudioProcessorEditor> editorBase(proc.createEditor());
    auto* editor = dynamic_cast<OpenDrumsPluginEditor*>(editorBase.get());
    check(editor != nullptr, "createEditor hospeda a interface final");
    if (!editor) return 1;
    editor->setSize(1280, 720);
    auto& ui = editor->ui();
    ui.setAuditionEnabled(false);
    check(ui.host().hosted, "callbacks do host ligados");
    ui.showTab(od::OpenDrumsEditor::Tab::mixer);
    check(ui.currentTab() == od::OpenDrumsEditor::Tab::mixer,
          "aba Mixer habilitada no plugin");
    ui.showTab(od::OpenDrumsEditor::Tab::kit);

    // Catálogo Bleed C: 11 kits + percussão resolvem p/ pack instalado.
    for (int i = 0; i < od::numKits; ++i) {
        const auto entry = resolveFactoryKit(od::kits[i].id, false);
        check(!entry.packDir.empty(),
              juce::String("catalogo resolve ") + od::kits[i].id +
                  (entry.withBleed ? " (com bleed: unica variante)"
                                   : " (sem bleed)"));
    }
    check(!libraryPackDir("frankensnare").empty(), "biblioteca Frankensnare");
    check(!libraryPackDir("hat-with-the-phat").empty(), "biblioteca Hat");

    // Carga real no motor: kits leves (ou todos com --all-kits).
    const std::vector<int> lightKits = {9, 10, 1, 11}; // vintage, garage, arena, percussao
    std::vector<int> toLoad;
    if (allKits)
        for (int i = 0; i < od::numKits; ++i) toLoad.push_back(i);
    else
        toLoad = lightKits;
    for (int kitIndex : toLoad) {
        const auto entry = resolveFactoryKit(od::kits[kitIndex].id, false);
        auto errors = proc.loadKitSync(entry.packDir);
        settle(proc);
        check(errors.empty() && proc.kitLoaded(),
              juce::String("motor carrega ") + od::kits[kitIndex].id +
                  " (" + proc.currentKitId() + ")" +
                  (errors.empty() ? "" : " erro: " + errors.front()));
        // Audition por zona soa (energia no render).
        const auto art = proc.triggerAuditionArt(1, 112, {"hit", "center"});
        const float peak = renderPeak(proc, 30);
        check(!art.empty() && peak > 0.001f,
              juce::String("audition caixa ") + od::kits[kitIndex].id +
                  " art=" + art + " peak=" + juce::String(peak, 3));
    }

    // Troca de peça: Frankensnare + Hat sobre o Vintage (leve).
    {
        const auto vintage = resolveFactoryKit("vintage", false);
        std::vector<PieceSwap> swaps = {
            {"snare", libraryPackDir("frankensnare"), "maple-14x5"},
            {"hihat", libraryPackDir("hat-with-the-phat"), "hihat-20"}};
        auto errors = proc.loadKitSync(vintage.packDir, {}, swaps);
        settle(proc);
        const auto pieces = proc.currentSlotPieces();
        check(errors.empty() &&
                  pieces.count("snare") &&
                  pieces.at("snare").find("maple-14x5") != std::string::npos &&
                  pieces.count("hihat") &&
                  pieces.at("hihat").find("hihat-20") != std::string::npos,
              "troca Frankensnare+Hat entra no Rig" +
                  (errors.empty() ? juce::String()
                                  : " erro: " + juce::String(errors.front())));
        const auto art = proc.triggerAuditionArt(
            1, 112, {"sidestick", "rimshot", "hit"});
        check(art == "sidestick",
              "audition aro -> sidestick da Frankensnare (" + art + ")");
        check(renderPeak(proc, 30) > 0.001f, "caixa trocada soa");
    }

    // Sala + knob de reverb da tela Kit -> parâmetros do motor.
    editor->setRoom(4); // Clube
    check(int(proc.apvts.getRawParameterValue("rev_room")->load()) == 4,
          "seletor de sala -> rev_room");
    editor->setReverbMix(0.5f);
    check(std::abs(proc.apvts.getRawParameterValue("rev_return_db")->load() -
                   (-27.0f)) < 0.2f,
          "knob reverb Kit 50% -> rev_return_db -27 dB");
    editor->setPieceParams(1, 0.8f, 2.0f);
    check(std::abs(proc.apvts.getRawParameterValue("slot_snare_tune_st")
                       ->load() - 2.0f) < 0.01f,
          "tuning da peca -> slot_snare_tune_st");

    // Groove toca no motor (loop do .mid da biblioteca).
    {
        auto midi = juce::File(OPENDRUMS_BIBLIOTECA_DIR)
                        .getChildFile("Rock/Rock Estrada 112/Verse/verse-01.mid");
        check(midi.existsAsFile(), "mid do groove existe: " + midi.getFullPathName());
        check(proc.loadGrooveMidi(midi.getFullPathName().toStdString(), 112, 2),
              "groove carrega no processor");
        proc.setGroovePlaying(true);
        const float peak = renderPeak(proc, 200);
        check(peak > 0.001f && proc.groovePosition01() > 0.0,
              "groove soa no motor peak=" + juce::String(peak, 3));
        proc.setGroovePlaying(false);
    }

    // MIDI Learn: ensina CC 21 p/ reverb, depois move o CC.
    {
        proc.beginMidiLearn(0);
        juce::MidiBuffer teach;
        teach.addEvent(juce::MidiMessage::controllerEvent(1, 21, 100), 0);
        renderBlocks(proc, 1, teach);
        check(proc.midiCcForTarget(0) == 21, "MIDI Learn grava CC21");
        juce::MidiBuffer move;
        move.addEvent(juce::MidiMessage::controllerEvent(1, 21, 127), 0);
        renderBlocks(proc, 1, move);
        check(proc.apvts.getRawParameterValue("rev_return_db")->load() > 5.0f,
              "CC aprendido move o reverb mix");
        proc.clearMidiLearn();
        check(proc.midiCcForTarget(0) == -1, "limpar CCs funciona");
    }

    // Kit importado: pack sintético do motor via Meus kits simulado
    // (resolve + carrega pelo mesmo caminho do browser).
    {
        juce::File synthetic = juce::File(OPENDRUMS_DEV_PACKS_DIR)
                                   .getParentDirectory()
                                   .getChildFile("motor/testdata/synthetic-kit");
        if (synthetic.getChildFile("kit.json").existsAsFile()) {
            auto errors = proc.loadKitSync(
                synthetic.getFullPathName().toStdString());
            renderBlocks(proc, 2);
            check(errors.empty() && proc.kitLoaded(),
                  "pack importado (sintetico) carrega no motor");
        }
    }

    // Screenshots reais rotuladas das 4 telas (+ kit trocado).
    if (screenshotDir.isNotEmpty()) {
        auto dir = juce::File(screenshotDir);
        dir.createDirectory();
        // Volta p/ um kit leve p/ a cena refletir estado real.
        const auto vintage = resolveFactoryKit("vintage", false);
        proc.loadKitSync(vintage.packDir, {},
                         {{"snare", libraryPackDir("frankensnare"),
                           "maple-14x5"}});
        renderBlocks(proc, 4);
        ui.syncFromHost(9, {}, {}, 5, 0.5f);
        ui.state().frankenSnare = 2; // maple-14x5
        ui.selectPiece(1);
        ui.setStatusText(juce::String::fromUTF8(
            "Vintage (sem bleed) · caixa Frankensnare maple-14x5 · motor"));
        // Screenshot limpo: faders em 0 dB (estado normal de uso).
        for (int ch = 0; ch < kNumChannels; ++ch)
            if (auto* param = proc.apvts.getParameter(
                    stripParamId(ch, "fader_db")))
                param->setValueNotifyingHost(param->convertTo0to1(0.0f));
        struct Shot { od::OpenDrumsEditor::Tab tab; const char* file; };
        const Shot shots[] = {
            {od::OpenDrumsEditor::Tab::kit, "v017-hospedado-1-kit.png"},
            {od::OpenDrumsEditor::Tab::grooves, "v017-hospedado-2-grooves.png"},
            {od::OpenDrumsEditor::Tab::mixer,
             "v017-hospedado-3-mixer-fita-abaixo-fader.png"},
            {od::OpenDrumsEditor::Tab::settings,
             "v017-hospedado-4-settings-updates.png"},
        };
        // Display de valor ao mexer: baloes de knob (dB), EQ (Hz) e
        // fader (dB no fundo do curso, fita abaixo sem cobrir o cap).
        if (auto* param = proc.apvts.getParameter(
                stripParamId(0, "trim_db")))
            param->setValueNotifyingHost(param->convertTo0to1(3.0f));
        if (auto* mixer = dynamic_cast<MixerPage*>(ui.mixerPageComponent())) {
            check(mixer->showControlValueForCapture(0, "trim_db"),
                  "balao de valor: TRIM do Kick");
            check(mixer->showControlValueForCapture(1, "eq_hf_freq"),
                  "balao de valor: EQ HF Hz da Snare");
            check(mixer->showControlValueForCapture(2, "fader_db"),
                  "balao de valor: fader do Tom 1");
        }
        ui.onboardingGuide().finish();  // sem overlay nas capturas
        for (const auto& shot : shots) {
            ui.showTab(shot.tab);
            editor->resized();
            const bool ok = saveScreenshot(*editor, dir.getChildFile(shot.file));
                check(ok, juce::String("screenshot ") + shot.file);
        }
        // Painel Baixar kits (5a captura, sem onboarding por cima).
        ui.showTab(od::OpenDrumsEditor::Tab::kit);
        ui.openKitDownload();
        editor->resized();
        check(saveScreenshot(*editor,
                             dir.getChildFile("v017-hospedado-5-baixar-kits.png")),
              "screenshot v017-hospedado-5-baixar-kits.png");
        ui.kitDownloadPanel().setVisible(false);
        // Percussão v0.1.8: nomes reais, sem banner dev.
        const auto perc = resolveFactoryKit("percussao", false);
        if (!perc.packDir.empty()) {
            proc.loadKitSync(perc.packDir, {}, {});
            renderBlocks(proc, 4);
            ui.syncFromHost(11, {}, {}, 5, 0.35f);
            ui.selectPiece(0);
            ui.showTab(od::OpenDrumsEditor::Tab::kit);
            editor->resized();
            check(saveScreenshot(*editor,
                    dir.getChildFile("v018-percussao-kit.png")),
                  "screenshot v018-percussao-kit.png");
            ui.showTab(od::OpenDrumsEditor::Tab::mixer);
            editor->resized();
            check(saveScreenshot(*editor,
                    dir.getChildFile("v018-percussao-mixer.png")),
                  "screenshot v018-percussao-mixer.png");
        }
        ui.showTab(od::OpenDrumsEditor::Tab::kit);
    }

    std::cout << (fails == 0 ? "SELFTEST HOSPEDADO: TODOS PASSARAM\n"
                             : "SELFTEST HOSPEDADO: " +
                                   juce::String(fails) + " FALHAS\n");
    return fails == 0 ? 0 : 1;
}
