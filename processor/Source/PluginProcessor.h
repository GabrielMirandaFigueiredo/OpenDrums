// OpenDrums — processor JUCE (VST3/Standalone/AU) ligando o núcleo
// (motor/, C++17 puro) ao host: APVTS, MIDI sample-accurate, mixer,
// convolução das salas, presets JSON e troca atômica de Rig.
// Troca de kit/peça: o Rig novo é montado na thread de carga e publicado
// por ponteiro atômico; o engine antigo vira "cauda" (vozes terminam
// naturalmente, sem corte) e só é liberado — fora da thread de áudio —
// quando as vozes acabam. Render não aloca, não trava, não lê arquivo.
#pragma once

#include "FactoryPreset.h"
#include "GrooveSync.h"
#include "ImportedKit.h"
#include "Params.h"
#include "Preset.h"
#include "SfzImporter.h"

#include <juce_dsp/juce_dsp.h>

#include <atomic>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace odproc {

// Troca de peça vinda de OUTRO pack (biblioteca Frankensnare/Hat ou
// caixa de outro kit): só a peça pedida é decodificada (carga seletiva
// do motor), nunca a biblioteca inteira.
struct PieceSwap {
    std::string slot;     // slot do kit base: "snare", "hihat", ...
    std::string packDir;  // pack doador
    std::string pieceId;  // peça dentro do pack doador
};

struct RigUnit {
    od2::Rig rig;
    od2::DrumEngine engine;
    std::string kitId, kitPath;
    std::string kitName, kitHash;  // identidade do pack (ImportedKit.h)
    bool kitImported = false;
    std::map<std::string, std::string> slotPieces;
    std::vector<PieceSwap> swaps;  // p/ recarregar igual ao trocar o modo
    // Streaming x RAM (Settings load_all_ram; padrão streaming c/ preload)
    bool loadAllRam = false;
    std::size_t residentBytes = 0, fullBytes = 0;
    int streamedStems = 0, fallbackStems = 0;
};

class OpenDrumsProcessor : public juce::AudioProcessor,
                           private juce::Timer {
public:
    OpenDrumsProcessor();
    ~OpenDrumsProcessor() override;

    void prepareToPlay(double sampleRate, int samplesPerBlock) override;
    void releaseResources() override {}
    bool isBusesLayoutSupported(const BusesLayout& layouts) const override;
    void processBlock(juce::AudioBuffer<float>&, juce::MidiBuffer&) override;
    using AudioProcessor::processBlock;

    juce::AudioProcessorEditor* createEditor() override;
    bool hasEditor() const override { return true; }

    const juce::String getName() const override { return "OpenDrums"; }
    bool acceptsMidi() const override { return true; }
    bool producesMidi() const override { return false; }
    bool isMidiEffect() const override { return false; }
    double getTailLengthSeconds() const override { return 4.0; }
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int) override {}
    const juce::String getProgramName(int) override { return "Default"; }
    void changeProgramName(int, const juce::String&) override {}
    void getStateInformation(juce::MemoryBlock& destData) override;
    void setStateInformation(const void* data, int sizeInBytes) override;

    // ---- API p/ editor/presets/testes (thread de mensagem) ----
    juce::AudioProcessorValueTreeState apvts;
    // Carga assíncrona de pack (diretório com kit.json). slotPieces
    // opcional remapeia peça por slot (troca de peça / preset).
    void loadKitAsync(const std::string& packDir,
                      std::map<std::string, std::string> slotPieces = {},
                      std::vector<PieceSwap> swaps = {});
    // Versão síncrona (testes/standalone): monta e publica; a troca
    // acontece no próximo processBlock. Retorna erros (vazio = ok).
    std::vector<std::string> loadKitSync(
        const std::string& packDir,
        std::map<std::string, std::string> slotPieces = {},
        std::vector<PieceSwap> swaps = {});
    bool kitLoaded() const { return activeUnit_.load() != nullptr; }
    // Streaming: estado p/ Settings/UI (modo, RAM residente vs total,
    // cache, underruns/erros da cauda). load_all_ram é o parâmetro APVTS;
    // trocar recarrega o kit atual no modo novo via timer.
    struct StreamingInfo {
        bool kitLoaded = false;
        bool loadAllRam = false;      // modo do kit ativo
        bool loadAllRamParam = false; // opção vigente nas Settings
        double residentMB = 0.0, fullMB = 0.0, cacheMB = 0.0;
        int streamedStems = 0, fallbackStems = 0;
        std::uint64_t underruns = 0, streamErrors = 0;
    };
    StreamingInfo streamingInfo() const;
    juce::String kitStatus() const;
    std::string currentKitPath() const;
    std::string currentKitId() const;
    // Trocas vigentes (pedidas ou do kit ativo) p/ a tela restaurar.
    std::vector<PieceSwap> currentSwaps() const;
    // Biblioteca de kits importados + fallback (Studio Kit). Ligado no
    // construtor (antes de setStateInformation da DAW, que pode vir sem
    // editor aberto): biblioteca = odsfz::importedKitsLibraryDir()
    // (env OPENDRUMS_IMPORTED_KITS_DIR ou <dados>/OpenDrums/MeusKits);
    // fallback = Studio Kit descoberto nos caminhos do instalador
    // (env OPENDRUMS_STUDIO_KIT_DIR tem prioridade; só entra se houver
    // kit.json). Interface/instalador podem sobrescrever pelos setters.
    // Sem fallback encontrado, kit importado ausente mantém o kit atual.
    void setImportedLibraryDirs(std::vector<std::string> dirs);
    void setFallbackKit(const std::string& packDir);
    std::vector<std::string> importedLibraryDirs() const { return libraryDirs_; }
    std::string fallbackKitPath() const { return fallbackKitPath_; }
    // Aviso vigente de kit importado ausente/divergente ("" = nenhum).
    // A UI mostra como banner; kitStatus() também carrega o texto.
    std::string lastKitWarning() const;
    PresetData captureCurrentPreset(const std::string& name) const;
    // Aplica preset: parâmetros já; kit resolvido por id+hash (caminho salvo
    // ou biblioteca) e carregado se mudar. Kit importado ausente/divergente:
    // aviso + fallback p/ o Studio Kit, parâmetros aplicados mesmo assim —
    // nunca quebra o projeto. Retorna IDs de parâmetro ignorados (migração).
    // loadSync=true só p/ testes/standalone determinístico.
    std::vector<std::string> applyPreset(const PresetData& preset, bool loadSync = false);
    // Preset de fabrica (FactoryPreset.h): traduz o JSON de
    // presets/<kit>/, aplica os parametros, troca o kit se for de
    // outro (pecas emprestadas viram PieceSwap) e ajusta o trim de
    // loudness do preset. Kit nao instalado: parametros aplicados,
    // kit atual mantido, aviso no status (nunca quebra o projeto).
    struct FactoryPresetResult {
        bool ok = false;
        std::string status;
        std::vector<std::string> warnings;
        std::vector<PieceSwap> swaps; // trocas resolvidas e carregadas
        std::string kitId, presetId, presetName, roomId;
        int roomIndex = -1;
        double loudnessTrimDb = 0.0;
    };
    FactoryPresetResult applyFactoryPreset(const std::string& kitId,
                                           int presetIndex,
                                           bool preferBleed,
                                           bool loadSync = false);
    // Trim de loudness vigente (<= 0 dB; Loudness.h) p/ UI/testes.
    double loudnessTrimDb() const { return loudnessTrimDb_.load(); }
    // ---- importação SFZ do usuário (v1; SfzImporter.h) ----
    // Analyse sem converter (thread de carga); callback na thread de
    // mensagem com o plano (peças/não mapeadas/bloqueadas/ignorados).
    void inspectSfzAsync(
        const std::string& sfzPath, odsfz::MappingOverrides mapping,
        std::vector<odsfz::RangeMappingOverride> rangeMapping,
        std::function<void(const odsfz::ImportPlan&,
                           const std::vector<std::string>&)> callback);
    struct SfzImportRequest {
        std::string sfzPath, name, license, attribution; // licença/atribuição obrigatórias
        odsfz::MappingOverrides mapping;
        std::vector<odsfz::RangeMappingOverride> rangeMapping;
    };
    // Converte p/ pack na biblioteca de kits importados (libraryDirs_[0]
    // se configurada, senão odsfz::importedKitsLibraryDir()) e carrega o
    // kit ao terminar. Progresso em kitStatus()/sfzImportProgress();
    // callback na thread de mensagem. False se já houver importação.
    bool importSfzAsync(
        SfzImportRequest request,
        std::function<void(const odsfz::ImportResult&)> callback = {});
    void cancelSfzImport() { sfzJob_.cancel(); }
    bool sfzImportRunning() const { return sfzJob_.isRunning(); }
    double sfzImportProgress() const { return sfzJob_.progress(); }
    // Audição (clique na peça): slot na ordem das strips, velocity 1..127.
    void triggerAudition(int stripIndex, int velocity);
    // Audição por zona: tenta as articulações candidatas na ordem (ex.:
    // aro da caixa -> sidestick, rimshot, hit) no kit ativo; sem kit ou
    // sem candidata, cai na articulação 0. Retorna a articulação que vai
    // soar ("" sem kit) p/ a tela nomear sem fingir.
    std::string triggerAuditionArt(
        int stripIndex, int velocity,
        const std::vector<std::string>& articulationCandidates);
    // Peças vigentes por slot (p/ a tela refletir troca/preset).
    std::map<std::string, std::string> currentSlotPieces() const;

    // ---- player de grooves (tela Grooves v2) ----
    // Carrega o .mid da variante e toca em loop no BPM dado, injetando
    // as notas no motor (humanização do motor por cima, via parâmetros).
    // Swing atrasa as semicolcheias ímpares; velocityScale escala 0.25..1.5.
    bool loadGrooveMidi(const std::string& midiPath, double bpm, int bars,
                        double beatsPerBar = 4.0);
    void setGroovePlaying(bool on);
    bool groovePlaying() const { return groovePlaying_.load(); }
    void setGrooveTempo(double bpm) { grooveBpm_.store(bpm); }
    void setGrooveSwing(float swing01) { grooveSwing_.store(swing01); }
    void setGrooveVelocityScale(float s) { grooveVelScale_.store(s); }
    double groovePosition01() const; // playhead 0..1 do loop
    double grooveLoopTicks() const;  // ticks do loop carregado (teste)
    // Sincronia com a DAW (GrooveSync.h): true enquanto o groove
    // esta seguindo o transporte/BPM da DAW.
    bool grooveSyncedToDaw() const { return grooveSynced_.load(); }
    double grooveDawBpm() const { return grooveDawBpm_.load(); }

    // ---- MIDI Learn (Settings) ----
    // Alvos: 0 reverb mix, 1 volume da peça selecionada, 2 tuning da
    // peça selecionada, 3 humanize, 4 swing, 5 BPM, 6 tocar/parar,
    // 7 próximo kit, 8 próxima sala. Contínuos de parâmetro (0,1,2,3)
    // aplicam direto no APVTS; 4/5 guardam valor p/ a tela; 6/7/8 viram
    // ação pendente que o editor consome (takeMidiAction).
    void beginMidiLearn(int target);   // -1 cancela
    int midiLearnTarget() const { return learnTarget_.load(); }
    int midiCcForTarget(int target) const;
    void clearMidiLearn();
    int takeMidiAction();              // -1 = nenhuma; senão alvo 6/7/8
    float midiSwing() const { return grooveSwing_.load(); }
    double midiBpm() const { return grooveBpm_.load(); }
    void setSelectedStrip(int strip) { selectedStrip_.store(strip); }
    MixerCore& mixer() { return mixer_; }
    int activeVoices() const { return activeVoices_.load(std::memory_order_relaxed); }

private:
    void timerCallback() override; // coleta lixo, debounce de IR, latência
    RigUnit* buildUnit(const std::string& packDir,
                       const std::map<std::string, std::string>& slotPieces,
                       const std::vector<PieceSwap>& swaps,
                       std::vector<std::string>& errors);
    void publishUnit(RigUnit* unit);
    // Resolve a referência de kit do preset/estado e carrega o kit, o
    // fallback ou mantém o atual (com aviso). Thread de mensagem.
    void applyKitReference(const KitReference& ref,
                           const std::map<std::string, std::string>& slotPieces,
                           bool loadSync,
                           std::vector<PieceSwap> swaps = {});
    std::vector<std::string> loadKitSyncInternal(
        const std::string& packDir,
        std::map<std::string, std::string> slotPieces,
        std::vector<PieceSwap> swaps = {});
    void loadKitInternal(const std::string& packDir,
                         std::map<std::string, std::string> slotPieces,
                         bool loadSync, const std::string& statusOverride = "",
                         std::vector<PieceSwap> swaps = {});
    void collectGarbage();
    void maybeRegenerateIr(bool force = false);
    void renderChunk(juce::AudioBuffer<float>& buffer, const juce::MidiBuffer& midi,
                     int startSample, int numSamples,
                     const DawTransport& daw);

    ParamRefs refs_;
    MixerCore mixer_;
    std::atomic<RigUnit*> activeUnit_{nullptr};
    std::atomic<RigUnit*> pendingUnit_{nullptr};
    std::atomic<RigUnit*> garbageUnit_{nullptr};
    std::array<RigUnit*, 4> tailUnits_{}; // só thread de áudio
    std::atomic<int> activeVoices_{0};
    std::atomic<double> sampleRate_{48000.0};
    std::atomic<int> auditionStrip_{-1};
    std::atomic<int> auditionVelocity_{100};
    std::atomic<int> auditionArt_{0};
    std::atomic<int> selectedStrip_{1};

    // Groove player: eventos (tick, nota, vel, on/off) imutáveis após a
    // carga; troca por ponteiro atômico, lixo coletado no timer.
    struct GrooveData {
        struct Event { double tick; int note; int velocity; bool on; };
        std::vector<Event> events;
        double loopTicks = 0.0;   // ticks por loop (ppq * tempos/compasso * compassos)
        int ppq = 480;
    };
    std::atomic<GrooveData*> grooveData_{nullptr};
    std::atomic<GrooveData*> grooveGarbage_{nullptr};
    std::atomic<bool> groovePlaying_{false};
    std::atomic<double> grooveBpm_{112.0};
    std::atomic<float> grooveSwing_{0.0f}, grooveVelScale_{1.0f};
    double grooveTickPos_ = 0.0;              // só thread de áudio
    std::atomic<double> groovePos01_{0.0};
    std::atomic<bool> grooveSynced_{false};
    std::atomic<double> grooveDawBpm_{0.0};
    // Loudness (Loudness.h): trim <= 0 dB pos-master. O valor alvo
    // troca na thread de mensagem (preset/kit); o ganho corrente
    // rampa na thread de audio p/ nao clicar.
    std::atomic<double> loudnessTrimDb_{0.0};
    float loudnessGainCurrent_ = 1.0f;        // só thread de áudio
    // Preset de fabrica vigente (p/ o trim nao ser sobrescrito
    // pelo trim de kit quando o pack do preset publica).
    std::string loudnessPresetKitId_;         // thread de mensagem/carga

    // MIDI Learn: mapa CC->alvo (-1 livre), alvo aguardando CC, ação
    // pendente p/ o editor. Persistido no estado do host.
    std::array<std::atomic<int>, 128> ccMap_{};
    std::atomic<int> learnTarget_{-1};
    std::atomic<int> pendingMidiAction_{-1};
    void handleMidiCc(int cc, int value);     // thread de áudio

    std::thread loaderThread_;
    std::mutex loadMutex_;      // serializa cargas
    std::atomic<bool> loaderRunning_{false};
    int modeReloadAttempted_ = -1; // timer: 1 tentativa por troca de modo
    // Importação SFZ: job + entrega de callbacks pelo timer (mensagem).
    odsfz::SfzImportJob sfzJob_;
    std::thread inspectThread_;
    std::mutex sfzCallbackMutex_;
    std::function<void(const odsfz::ImportPlan&,
                       const std::vector<std::string>&)> inspectCallback_;
    odsfz::ImportPlan inspectPlan_;
    std::vector<std::string> inspectErrors_;
    bool inspectReady_ = false;
    std::function<void(const odsfz::ImportResult&)> importCallback_;
    odsfz::ImportResult importResult_;
    bool importReady_ = false;
    void deliverSfzCallbacks();
    mutable std::mutex statusMutex_;
    juce::String status_{"Nenhum kit carregado (placeholder)"};
    std::string presetName_ = "Default";
    // Kit que o preset/projeto pede (pode estar ausente, com fallback
    // tocando): o estado da DAW guarda ESTA referência, p/ reabrir na
    // máquina que tem o kit restaurar o importado, não o fallback.
    KitReference desiredKit_;
    std::map<std::string, std::string> desiredSlotPieces_;
    // Trocas de peca vigentes/pedidas: persistem no estado da DAW
    // (slot + pack doador + peca) e voltam ao reabrir o projeto.
    std::vector<PieceSwap> desiredSwaps_;
    std::vector<std::string> libraryDirs_;
    std::string fallbackKitPath_, fallbackKitName_;
    std::string lastKitWarning_;   // protegido por statusMutex_
    std::string statusOverride_;   // aviso que sobrevive à publicação do fallback

    // Reverb: duas convoluções p/ crossfade de sala sem clique.
    juce::dsp::Convolution convolutions_[2];
    int activeConv_ = 0;
    std::atomic<bool> convSwapPending_{false};
    int convFadeLeft_ = 0, convFadeTotal_ = 1;
    bool reverbBypass_ = false;      // Seco
    std::atomic<bool> reverbBypassPending_{false};
    int currentRoom_ = -1;
    float currentSize_ = -1.0f, currentPredelay_ = -1.0f;
    int irDebounceTicks_ = 0;
    od2::ReverbGate gate_;
    bool gateActive_ = false;

    // Buffers fixos do render (dimensionados no prepare, teto 8192).
    static constexpr int kChunk = 8192;
    std::vector<float> voiceBuf_; // (14*2 + 2 + 2) canais x kChunk
    std::vector<float> sendL_, sendR_, revL_, revR_, revAltL_, revAltR_;
    float* outPtrs_[kMaxOutChannels] = {};

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(OpenDrumsProcessor)
};

} // namespace odproc
