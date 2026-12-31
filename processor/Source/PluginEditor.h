// OpenDrums — editor do plugin: hospeda a interface final
// (../../interface/Source/OpenDrumsEditor: Kit browser lateral aprovado,
// Grooves v2, Mixer v5, Settings) ligada ao processor/motor.
// Bleed C (decisão Gabriel 28/12/2026): carrega a variante sem bleed do
// pack instalado, com bleed só se for a única ou se o usuário preferir
// nas Settings. Streaming com preload é frente do motor; aqui a carga é
// a do pack inteiro (troca de peça decodifica só a peça doadora).
// Nada publicado.
#pragma once

#include "KitCatalog.h"
#include "MixerPage.h"
#include "PluginProcessor.h"
#include "../../interface/Source/OpenDrumsEditor.h"

namespace odproc {

class OpenDrumsPluginEditor : public juce::AudioProcessorEditor,
                              private juce::Timer {
public:
    explicit OpenDrumsPluginEditor(OpenDrumsProcessor& p)
        : AudioProcessorEditor(p), processor_(p) {
        addAndMakeVisible(ui_);
        ui_.setMixerPage(std::make_unique<MixerPage>(processor_));

        od::HostCallbacks host;
        host.hosted = true;
        host.onFactoryKit = [this](int kit) { loadFactoryKit(kit); };
        host.onFactoryPreset = [this](int kit, int preset, bool syncUi) {
            return applyFactoryPreset(kit, preset, syncUi);
        };
        host.onLoudnessBalance = [this](bool on) {
            if (auto* param =
                    processor_.apvts.getParameter("loudness_balance_on"))
                param->setValueNotifyingHost(on ? 1.0f : 0.0f);
        };
        host.loudnessBalance = [this] {
            auto* v = processor_.apvts.getRawParameterValue(
                "loudness_balance_on");
            return v == nullptr || v->load() > 0.5f;
        };
        host.onImportedKit = [this](juce::String id, juce::String name) {
            loadImportedKit(id, name);
        };
        host.onRoom = [this](int room) { setRoom(room); };
        host.onReverbMix = [this](float mix01) { setReverbMix(mix01); };
        host.onPieceParams = [this](int piece, float volume01, float tuneSt) {
            setPieceParams(piece, volume01, tuneSt);
        };
        host.onAudition = [this](int piece, int zone, int velocity) {
            return audition(piece, zone, velocity);
        };
        host.onSwapChanged = [this] { reloadCurrentKit(); };
        host.onBleedPreference = [this](bool) { reloadCurrentKit(); };
        host.onLoadAllRam = [this](bool on) {
            if (auto* param = processor_.apvts.getParameter("load_all_ram"))
                param->setValueNotifyingHost(on ? 1.0f : 0.0f);
        };
        host.loadAllRam = [this] {
            return processor_.streamingInfo().loadAllRamParam;
        };
        host.streamingStatus = [this] {
            const auto info = processor_.streamingInfo();
            if (!info.kitLoaded)
                return juce::String::fromUTF8("Streaming: nenhum kit carregado.");
            return juce::String::fromUTF8(info.loadAllRam
                                              ? "Tudo na RAM: "
                                              : "Streaming (preload): ")
                   + juce::String::formatted("%.0f MB residentes de %.0f MB"
                                               " - cache %.0f MB - underruns ",
                                               info.residentMB, info.fullMB,
                                               info.cacheMB)
                   + juce::String((juce::int64) info.underruns);
        };
        host.onGroovePlay = [this](juce::File midi, int bpm, int bars,
                                   double beatsPerBar, bool playing) {
            if (playing &&
                !processor_.loadGrooveMidi(
                    midi.getFullPathName().toStdString(), bpm, bars,
                    beatsPerBar)) {
                // Sem .mid não há play: nomeia em vez de tocar silêncio.
                processor_.setGroovePlaying(false);
                ui_.setKitWarning(processor_.kitStatus());
                ui_.setStatusText(processor_.kitStatus());
                return false;
            }
            processor_.setGroovePlaying(playing);
            return true;
        };
        host.onGrooveParams = [this](int bpm, float velocity, float humanize,
                                     float swing) {
            processor_.setGrooveTempo(bpm);
            processor_.setGrooveVelocityScale(velocity);
            processor_.setGrooveSwing(swing);
            setParam("humanize_velocity", humanize);
            setParam("humanize_timing", humanize);
            // Slider Humanize liga o timing junto (antes nascia
            // desligado e metade do slider era morta); 0 desliga.
            setParam("humanize_timing_on", humanize > 0.0f ? 1.0f : 0.0f);
        };
        host.groovePosition01 = [this] {
            return processor_.groovePosition01();
        };
        host.grooveSyncedToDaw = [this] {
            return processor_.grooveSyncedToDaw();
        };
        host.onMidiLearn = [this](int target) {
            processor_.beginMidiLearn(target);
        };
        host.onClearMidiLearn = [this] { processor_.clearMidiLearn(); };
        host.midiCcForTarget = [this](int target) {
            return processor_.midiCcForTarget(target);
        };
        host.midiLearnTarget = [this] {
            return processor_.midiLearnTarget();
        };
        ui_.setHostCallbacks(std::move(host));

        setResizable(true, true);
        setResizeLimits(od::OpenDrumsEditor::baseWidth,
                        od::OpenDrumsEditor::baseHeight,
                        int(od::OpenDrumsEditor::baseWidth * 1.6),
                        int(od::OpenDrumsEditor::baseHeight * 1.6));
        getConstrainer()->setFixedAspectRatio(
            double(od::OpenDrumsEditor::baseWidth) /
            od::OpenDrumsEditor::baseHeight);
        setSize(od::OpenDrumsEditor::baseWidth,
                od::OpenDrumsEditor::baseHeight);

        syncFromProcessor();
        // Ao abrir sem kit (projeto novo), carrega o Studio instalado —
        // o kit padrão que sempre acompanha o plugin. Se um preset/estado
        // já pediu outro kit, ele já está carregando/carregado.
        if (!processor_.kitLoaded() &&
            processor_.currentKitId().empty())
            loadFactoryKit(ui_.state().kit);
        startTimerHz(8);
    }

    void resized() override { ui_.setBounds(getLocalBounds()); }
    od::OpenDrumsEditor& ui() { return ui_; }

    // ---- ações (também usadas pelo selftest/screenshot) ----
    void loadFactoryKit(int kitIndex) {
        const auto& info = od::kits[kitIndex];
        const auto entry =
            resolveFactoryKit(info.id, ui_.state().preferBleed);
        if (entry.packDir.empty()) {
            ui_.setKitWarning(
                juce::String::fromUTF8("Kit não instalado nesta máquina: ") +
                juce::String::fromUTF8(info.name) +
                juce::String::fromUTF8(
                    " — baixe o kit na página (sem bleed é o padrão)."));
            ui_.setStatusText(juce::String::fromUTF8("Sem pack: ") +
                              juce::String::fromUTF8(info.name));
            return;
        }
        ui_.setKitWarning({});
        currentPackDir_ = entry.packDir;
        currentFactoryKit_ = kitIndex;
        processor_.loadKitAsync(entry.packDir, {}, currentSwaps());
        // Troca pedida sem o pack doador instalado era no-op silencioso
        // (mesmo sample, bug v0.1.6): nomeia o que falta baixar.
        if (const auto missing = missingSwapDonor(); missing.isNotEmpty())
            ui_.setKitWarning(missing);
        ui_.setStatusText(
            juce::String::fromUTF8("Carregando ") +
            juce::String::fromUTF8(info.name) +
            (entry.withBleed ? juce::String::fromUTF8(" (com bleed)")
                             : juce::String::fromUTF8(" (sem bleed)")) +
            "…");
    }

    // Preset de fabrica clicado na caixa (ou reaplicado no
    // desfazer): processor traduz/aplica/troca o kit; aqui a
    // tela reflete kit, sala, reverb, pecas e trocas do preset.
    bool applyFactoryPreset(int kitIndex, int presetIndex, bool syncUi) {
        if (kitIndex < 0 || kitIndex >= od::numKits) return false;
        const auto result = processor_.applyFactoryPreset(
            od::kits[kitIndex].id, presetIndex, ui_.state().preferBleed);
        if (!result.ok) {
            ui_.setKitWarning(juce::String::fromUTF8(result.status.c_str()));
            ui_.setStatusText(juce::String::fromUTF8(result.status.c_str()));
            return false;
        }
        currentFactoryKit_ = kitIndex;
        if (!syncUi) return true;
        auto& st = ui_.state();
        st.kit = kitIndex;
        st.presetKit = kitIndex;
        st.preset = presetIndex;
        st.importedKitId = {};
        st.importedKitName = {};
        // Trocas de peca do preset na tela (sprite/status honestos).
        st.snareVariant = 0;
        st.frankenSnare = -1;
        st.hihat20 = false;
        st.hihat20Down = false;
        for (const auto& swap : result.swaps) {
            if (swap.slot == "hihat" &&
                swap.pieceId.find("hihat-20") == 0)
                st.hihat20 = true;
            if (swap.slot == "snare")
                for (int i = 0; i < od::numFrankenSnares; ++i)
                    if (swap.pieceId == od::frankenSnares[i])
                        st.frankenSnare = i;
        }
        // Volume/tuning das pecas da tela = parametros aplicados.
        for (int i = 0; i < od::numPieces; ++i) {
            const int strip = od::pieces[i].strip;
            if (auto* v = processor_.apvts.getRawParameterValue(
                    slotParamId(strip, "gain_db")))
                st.pieceVolume[i] =
                    juce::jlimit(0.0f, 1.0f, (v->load() + 24.0f) / 30.0f);
            if (auto* v = processor_.apvts.getRawParameterValue(
                    slotParamId(strip, "tune_st")))
                st.pieceTuning[i] = v->load();
        }
        float mix01 = st.reverbMix;
        if (auto* v = processor_.apvts.getRawParameterValue("rev_return_db"))
            mix01 = juce::jlimit(0.0f, 1.0f, (v->load() + 60.0f) / 66.0f);
        // Plate/gated entram no seletor de sala (indices 8/9).
        const int room = (result.roomIndex >= 0 &&
                          result.roomIndex < od::numRooms)
                             ? result.roomIndex
                             : st.room;
        ui_.syncFromHost(kitIndex, {}, {}, room, mix01, false);
        ui_.setKitWarning(result.warnings.empty()
                              ? juce::String()
                              : juce::String::fromUTF8(
                                    result.warnings.front().c_str()));
        ui_.setStatusText(
            juce::String::fromUTF8(result.status.c_str()));
        return true;
    }

    void loadImportedKit(juce::String id, juce::String name) {
        KitReference ref;
        ref.id = id.toStdString();
        ref.name = name.toStdString();
        ref.imported = true;
        const auto res =
            resolveKitReference(ref, processor_.importedLibraryDirs());
        if (res.status != KitResolveStatus::Found) {
            ui_.setKitWarning(
                juce::String::fromUTF8("Kit importado ausente: \"") + name +
                "\" (" + id + ")");
            return;
        }
        ui_.setKitWarning({});
        currentPackDir_ = res.resolvedPath;
        currentFactoryKit_ = -1;
        processor_.loadKitAsync(res.resolvedPath);
        ui_.setStatusText(juce::String::fromUTF8("Carregando kit importado ") +
                          name + "…");
    }

    void reloadCurrentKit() {
        if (ui_.state().importedKitId.isNotEmpty()) return;
        loadFactoryKit(ui_.state().kit);
    }

    void setRoom(int room) {
        if (auto* param = processor_.apvts.getParameter("rev_room"))
            param->setValueNotifyingHost(
                param->convertTo0to1(float(room)));
    }
    void setReverbMix(float mix01) {
        // Knob 0..100% -> rev_return_db -60..+6 (mesmo parâmetro do
        // return do Mixer; um só, como especificado).
        setParam("rev_return_db", -60.0f + mix01 * 66.0f);
    }
    void setPieceParams(int piece, float volume01, float tuneSt) {
        const int strip = od::pieces[piece].strip;
        processor_.setSelectedStrip(strip);
        // Volume 0..1 da tela -> gain_db -24..+6 (0.8 ≈ 0 dB no padrão).
        setParam(slotParamId(strip, "gain_db"), -24.0f + volume01 * 30.0f);
        setParam(slotParamId(strip, "tune_st"), tuneSt);
    }
    juce::String audition(int piece, int zone, int velocity) {
        const bool perc = ui_.state().kit == od::percKitIndex
                          && ui_.state().importedKitId.isEmpty();
        const int strip = perc ? piece : od::pieces[piece].strip;
        processor_.setSelectedStrip(strip);
        const auto art = processor_.triggerAuditionArt(
            strip, velocity, articulationCandidates(piece, zone));
        const juce::String name = juce::String::fromUTF8(
            perc ? od::percPieces[piece].name : od::pieces[piece].name);
        if (art.empty())
            return juce::String::fromUTF8("Audição: ") + name +
                   juce::String::fromUTF8(
                       " — nenhum kit carregado ainda (carregando?)");
        return juce::String::fromUTF8("Audição: ") + name + " · " +
               (perc ? juce::String::fromUTF8("hit")
                     : juce::String::fromUTF8(od::pieces[piece].zones[zone])) +
               " -> " + juce::String(art) + " (vel " +
               juce::String(velocity) + ") · motor";
    }

    // Troca de peça vigente: genérica por slot (v0.1.8) — doador
    // instalado/Frankensnare/Hat; percussão: biblioteca do próprio
    // pack. Legado caixa/chimbal continua espelhado no State.
    std::vector<PieceSwap> currentSwaps() const {
        std::vector<PieceSwap> swaps;
        const auto& st = ui_.state();
        if (st.kit == od::percKitIndex && st.importedKitId.isEmpty()) {
            const auto entry = resolveFactoryKit("percussao", false);
            if (!entry.packDir.empty())
                for (int i = 0; i < od::numPercPieces; ++i)
                    if (st.percSwapPiece[i].isNotEmpty())
                        swaps.push_back({od2::kStripIds[std::size_t(i)],
                                         entry.packDir,
                                         st.percSwapPiece[i].toStdString()});
            return swaps;
        }
        for (int i = 0; i < od::numPieces; ++i) {
            const auto donor = st.swapDonorKit[i];
            if (donor.isEmpty()) continue;
            std::string dir;
            if (donor == "frankensnare" || donor == "hat-with-the-phat")
                dir = libraryPackDir(donor.toStdString());
            else
                dir = resolveFactoryKit(donor.toStdString(),
                                        st.preferBleed).packDir;
            if (!dir.empty())
                swaps.push_back({od::pieces[i].slot, dir,
                                 st.swapPieceId[i].toStdString()});
        }
        return swaps;
    }

    // Troca de peça vigente cujo pack doador não está instalado (""
    // = tudo presente ou nenhuma troca pedida).
    juce::String missingSwapDonor() const {
        const auto& st = ui_.state();
        auto warn = [](const juce::String& what) {
            return juce::String::fromUTF8("Troca de peça não aplicada: ") +
                   what +
                   juce::String::fromUTF8(
                       " não está instalado nesta máquina — baixe o kit/"
                       "biblioteca; tocando a peça original do kit.");
        };
        if (st.frankenSnare >= 0 && st.frankenSnare < od::numFrankenSnares &&
            libraryPackDir("frankensnare").empty())
            return warn(juce::String::fromUTF8("a biblioteca Frankensnare"));
        if (st.snareVariant >= 1 && st.snareVariant <= 6) {
            const std::string donorId =
                od::snareDonorKits[st.snareVariant - 1];
            if (resolveFactoryKit(donorId, st.preferBleed).packDir.empty())
                return warn(juce::String::fromUTF8("o kit doador ") +
                            juce::String(donorId));
        }
        for (int i = 0; i < od::numPieces; ++i) {
            const auto donor = st.swapDonorKit[i];
            if (donor.isEmpty()) continue;
            const bool missing =
                (donor == "frankensnare" || donor == "hat-with-the-phat")
                    ? libraryPackDir(donor.toStdString()).empty()
                    : resolveFactoryKit(donor.toStdString(),
                                        st.preferBleed).packDir.empty();
            if (missing)
                return warn(juce::String::fromUTF8("o kit doador ")
                            + donor);
        }
        if (st.hihat20 && libraryPackDir("hat-with-the-phat").empty())
            return warn(juce::String::fromUTF8(
                "a biblioteca Hat With The Phat"));
        return {};
    }

    // Estado do processor -> tela (abrir projeto/preset na DAW).
    void syncFromProcessor() {
        int room = od::defaultRoom;
        if (auto* v = processor_.apvts.getRawParameterValue("rev_room"))
            room = int(v->load());
        float mix01 = 0.35f;
        if (auto* v = processor_.apvts.getRawParameterValue("rev_return_db"))
            mix01 = (v->load() + 60.0f) / 66.0f;
        int kitIndex = ui_.state().kit;
        juce::String importedId, importedName;
        const std::string kitId = processor_.currentKitId();
        if (!kitId.empty()) {
            bool factory = false;
            for (int i = 0; i < od::numKits; ++i) {
                const std::string base = od::kits[i].id;
                if (kitId == base + "-kit" ||
                    kitId == base + "-kit-sem-bleed" || kitId == base) {
                    kitIndex = i;
                    factory = true;
                    break;
                }
            }
            if (!factory) {
                importedId = juce::String(kitId);
                importedName = importedId;
            }
        }
        // Trocas de peca vigentes -> tela (reabrir editor/projeto
        // nao pode mostrar peca original com som trocado).
        {
            auto& st = ui_.state();
            st.snareVariant = 0;
            st.frankenSnare = -1;
            st.hihat20 = false;
            st.hihat20Down = false;
            for (int i = 0; i < od::numPieces; ++i)
                st.swapDonorKit[i] = st.swapPieceId[i] = {};
            for (int i = 0; i < od::numPercPieces; ++i)
                st.percSwapPiece[i] = {};
            for (const auto& swap : processor_.currentSwaps()) {
                // Genérico: slot -> índice; doador pela pasta do pack.
                for (int i = 0; i < od::numPercPieces; ++i)
                    if (swap.slot == od2::kStripIds[std::size_t(i)]
                        && juce::File(swap.packDir).getFileName()
                               == "percussao")
                        st.percSwapPiece[i] = swap.pieceId;
                for (int i = 0; i < od::numPieces; ++i)
                    if (swap.slot == od::pieces[i].slot) {
                        const auto folder = juce::File(swap.packDir)
                                                .getFileName();
                        st.swapPieceId[i] = swap.pieceId;
                        if (folder == "frankensnare"
                            || folder == "hat-with-the-phat")
                            st.swapDonorKit[i] = folder;
                        else
                            for (int k = 0; k < od::numKits; ++k)
                                if (folder.startsWith(
                                        juce::String(od::kits[k].id)
                                        + "-kit"))
                                    st.swapDonorKit[i] = od::kits[k].id;
                    }
                if (swap.slot == "hihat" &&
                    swap.pieceId.find("hihat-20") == 0) {
                    st.hihat20 = true;
                    st.hihat20Down = swap.pieceId == "hihat-20-down";
                }
                if (swap.slot == "snare") {
                    for (int i = 0; i < od::numFrankenSnares; ++i)
                        if (swap.pieceId == od::frankenSnares[i])
                            st.frankenSnare = i;
                    if (st.frankenSnare < 0) {
                        const auto folder = juce::File(swap.packDir)
                                                .getFileName().toStdString();
                        for (int i = 0; i < 6; ++i)
                            if (folder.rfind(
                                    std::string(od::snareDonorKits[i])
                                        + "-kit", 0) == 0)
                                st.snareVariant = i + 1;
                    }
                }
            }
        }
        ui_.syncFromHost(kitIndex, importedId, importedName, room, mix01);
        const auto warning = processor_.lastKitWarning();
        ui_.setKitWarning(warning.empty()
                              ? juce::String()
                              : juce::String::fromUTF8(warning.c_str()));
    }

private:
    void setParam(const std::string& id, float value) {
        if (auto* param = processor_.apvts.getParameter(id))
            param->setValueNotifyingHost(param->convertTo0to1(value));
    }
    // Zona da cena -> articulações candidatas nos packs reais (ordem de
    // preferência; o motor escolhe a primeira que o kit tem).
    static std::vector<std::string> articulationCandidates(int piece,
                                                           int zone) {
        using V = std::vector<std::string>;
        switch (piece) {
            case 0: return V{"hit", "hit-contact", "center"};
            case 1:
                if (zone == 0) return V{"hit", "center", "hit-center"};
                if (zone == 1) return V{"rimshot", "edge", "hit"};
                return V{"sidestick", "rimshot", "hit"};
            case 6:
                if (zone == 0)
                    return V{"closed-tip", "closed", "xtight-bell",
                             "squash-bell", "hit"};
                if (zone == 1)
                    return V{"closed", "closed-tip", "xtight-bow",
                             "squash-bow", "hit"};
                return V{"open", "open-tip", "loose-bow", "hit"};
            case 7: case 8:
                if (zone == 0) return V{"tip", "bell", "hit"};
                if (zone == 1) return V{"hit", "bow", "tip"};
                return V{"edge", "crash", "hit"};
            case 9:
                if (zone == 0) return V{"bell", "hit"};
                if (zone == 1) return V{"hit", "tip", "bow"};
                return V{"shank", "edge", "hit"};
            default: // tons/surdos
                return zone == 0 ? V{"hit", "center"}
                                 : V{"whisker", "rim", "hit"};
        }
    }
    void timerCallback() override {
        switch (processor_.takeMidiAction()) {
            case 6: ui_.toggleGroovePlaying(); break;
            case 7: ui_.nextKit(); break;
            case 8: ui_.nextRoom(); break;
            default: break;
        }
        ui_.refreshSettingsCc();
        const auto warning = processor_.lastKitWarning();
        if (!warning.empty())
            ui_.setKitWarning(juce::String::fromUTF8(warning.c_str()));
        // Falha de carga (kit/troca) mantém o kit anterior tocando;
        // sem isto parecia "troquei e continuou o mesmo sample".
        const auto status = processor_.kitStatus();
        if (status.startsWith("Erro ao carregar kit") &&
            status != lastLoadErrorShown_) {
            lastLoadErrorShown_ = status;
            ui_.setKitWarning(status);
            ui_.setStatusText(status);
        }
    }
    OpenDrumsProcessor& processor_;
    od::OpenDrumsEditor ui_;
    std::string currentPackDir_;
    juce::String lastLoadErrorShown_;
    int currentFactoryKit_ = 0;
};

} // namespace odproc
