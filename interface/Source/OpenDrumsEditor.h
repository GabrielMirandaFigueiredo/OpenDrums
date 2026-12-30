#pragma once
#include "Model.h"
#include "Glass.h"
#include "SfzImport.h"
#include "RealSfzImportService.h"
#include "ImportWizard.h"
#include "StateHistory.h"
#include "KitDownloadPanel.h"
#include "Onboarding.h"

// Esqueleto de interface do OpenDrums (Vera + Luzia, 28/12/2026).
// Telas Kit / Grooves / Settings na linguagem glass aprovada; Mixer é
// frente separada (console SSL) e entra como aba desabilitada.
// Sem áudio e sem decisão estética final: aguardando julgamento de Gabriel.
namespace od
{
// Ponte com o processor quando hospedada no plugin (integração
// 28/12/2026). Standalone deixa tudo vazio e mantém o comportamento
// de esqueleto/audição local; hospedada, cada ação vai ao motor.
struct HostCallbacks
{
    bool hosted = false;
    std::function<void(int kitIndex)> onFactoryKit;
    // Preset de fabrica: kit+indice no kit; syncUi=true quando o
    // clique veio da caixa de preset (host reflete kit/sala na tela),
    // false ao reaplicar via desfazer. Retorna se aplicou.
    std::function<bool(int kitIndex, int presetIndex, bool syncUi)>
        onFactoryPreset;
    // Equilibrar volume entre kits (Settings, padrao ligado).
    std::function<void(bool on)> onLoudnessBalance;
    std::function<bool()> loudnessBalance;
    std::function<void(juce::String id, juce::String name)> onImportedKit;
    std::function<void(int room)> onRoom;
    std::function<void(float mix01)> onReverbMix;
    std::function<void(int piece, float volume01, float tuneSt)> onPieceParams;
    // Retorna o texto de status (articulação que soou / motivo).
    std::function<juce::String(int piece, int zone, int velocity)> onAudition;
    std::function<void()> onSwapChanged;      // lê State (caixa/chimbal)
    std::function<void(bool preferBleed)> onBleedPreference;
    // Streaming (padrão) x tudo na RAM (Settings, decisão Bleed C +
    // streaming): toggle + linha de status residente/total.
    std::function<void(bool loadAllRam)> onLoadAllRam;
    std::function<bool()> loadAllRam;
    std::function<juce::String()> streamingStatus;
    // false = .mid não carregou (host nomeia o erro); a tela desliga
    // o play em vez de fingir que está tocando.
    std::function<bool(juce::File midi, int bpm, int bars,
                       double beatsPerBar, bool playing)>
        onGroovePlay;
    std::function<void(int bpm, float velocity, float humanize, float swing)>
        onGrooveParams;
    std::function<double()> groovePosition01; // playhead do motor
    std::function<bool()> grooveSyncedToDaw;  // seguindo a DAW
    std::function<void(int target)> onMidiLearn;   // -1 cancela
    std::function<void()> onClearMidiLearn;
    std::function<int(int target)> midiCcForTarget; // -1 = sem CC
    std::function<int()> midiLearnTarget;           // alvo aguardando CC
};

class KitPage;
class KitScene;
class GroovesPage;
class SettingsPage;

class OpenDrumsEditor : public juce::Component,
                        public juce::DragAndDropContainer
{
public:
    enum class Tab { kit, grooves, mixer, settings };
    OpenDrumsEditor();
    ~OpenDrumsEditor() override;

    void paint(juce::Graphics&) override;
    void resized() override;
    void showTab(Tab);
    Tab currentTab() const { return tab; }
    State& state() { return st; }
    const State& state() const { return st; }
    void refreshFromState();
    // Tela Kit real: acesso p/ screenshot rotulado e selftest (Tito).
    void setKitRoom(int kit, int room);
    KitScene& kitScene();
    void selectPiece(int piece);
    void setAuditionEnabled(bool enabled);
    void auditionPiece(int piece, int zone, int velocity);
    // Importação SFZ (v1): biblioteca "Meus kits" + assistente.
    sfz::RealSfzImportService& importService() { return sfzService; }
    // Banner de aviso de kit (ex.: lastKitWarning() do processor quando
    // o preset pede kit importado ausente/divergente e cai p/ o Studio).
    // Texto vazio esconde o banner.
    void setKitWarning(juce::String warning);
    juce::String kitWarning() const { return kitWarningText; }
    ImportWizard& importWizard() { return wizard; }
    void openImportWizard();                    // seletor de arquivo .sfz
    void openImportWizardForFile(juce::File);   // analisa e abre o passo 1
    void refreshImportedKits();                 // browser Kit + Settings
    void selectImportedKit(juce::String id, juce::String name);
    // Hospedagem no processor: callbacks + página Mixer (console SSL,
    // criada pelo processor porque liga no APVTS). Sem mixerPage, a
    // aba Mixer fica desabilitada (standalone/esqueleto).
    void setHostCallbacks(HostCallbacks callbacks);
    void setMixerPage(std::unique_ptr<juce::Component> page);
    juce::Component* mixerPageComponent() { return mixerPage.get(); }
    const HostCallbacks& host() const { return hostCallbacks; }
    // Estado vindo do host (preset/DAW): kit/sala/reverb sem disparar
    // os callbacks de volta.
    void syncFromHost(int kitIndex, juce::String importedId,
                      juce::String importedName, int room, float reverbMix01,
                      bool resetHistory = true);
    void setStatusText(juce::String text); // status na cena do kit
    // Ações vindas de MIDI Learn (host consome takeMidiAction e chama).
    void nextKit();
    void nextRoom();
    void toggleGroovePlaying();
    void refreshSettingsCc();
    // Melhorias 28/12/2026 23:07: desfazer/refazer, baixar kits
    // dentro do plugin, primeira abertura guiada.
    // Undo cobre o State da interface (kit/sala/reverb/peças/groove/
    // bleed); Mixer (APVTS) e toggle de RAM moram no host, fora dele.
    bool undo();
    bool redo();
    bool canUndo() const { return undoHistory.canUndo(); }
    bool canRedo() const { return undoHistory.canRedo(); }
    void openKitDownload();
    KitDownloadPanel& kitDownloadPanel() { return downloadPanel; }
    void showOnboarding(bool force = true);
    bool onboardingVisible() const { return onboarding.isShowing(); }
    Onboarding& onboardingGuide() { return onboarding; }
    bool keyPressed(const juce::KeyPress& key) override;

    static constexpr int baseWidth = 1280, baseHeight = 720;

private:
    // Histórico: baseline = último estado confirmado; cada
    // mutação chama noteStateChanged (páginas via callback).
    void noteStateChanged(juce::String label, juce::String coalesceKey = {});
    void endHistoryGesture();
    void applyStateFromHistory(const State& snapshot, juce::String status);
    void notifyHostFullState();
    void syncTopBarFromState();
    void refreshHistoryButtons();
    void rebuildPresetBox();  // só kits instalados

    State st;
    int appliedPresetKit = 0, appliedPreset = 0; // ultimo aplicado no host
    bool applyingState = false;   // aplicando snapshot/sync: não registra
    State historyBaseline;
    history::UndoHistory undoHistory;
    KitDownloadPanel downloadPanel;
    Onboarding onboarding;
    HostCallbacks hostCallbacks;
    juce::Image logoImage;
    Tab tab = Tab::kit;
    GlassLookAndFeel lnf;

    juce::Label brand, presetLabel, reverbLabel;
    juce::ComboBox presetBox, roomBox;
    juce::Slider reverbKnob;
    juce::TextButton tabKit { "Kit" }, tabGrooves { "Grooves" },
                     tabMixer { "Mixer" }, tabSettings { "Settings" };
    juce::TextButton undoButton, redoButton;
    juce::TextButton updatesButton;   // Check for Updates (topo)

    sfz::RealSfzImportService sfzService;
    juce::Label kitWarningBanner;
    juce::String kitWarningText;
    ImportWizard wizard { sfzService };
    std::unique_ptr<juce::FileChooser> sfzChooser;
    std::unique_ptr<KitPage> kitPage;
    std::unique_ptr<GroovesPage> groovesPage;
    std::unique_ptr<juce::Component> mixerPage;
    std::unique_ptr<SettingsPage> settingsPage;
    juce::Rectangle<int> pageArea;
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(OpenDrumsEditor)
};
} // namespace od
