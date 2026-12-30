// OpenDrums — implementação do processor. Ver PluginProcessor.h.
#include "PluginProcessor.h"
#include "PluginEditor.h"
#include "../../interface/Source/EmbeddedData.h"

namespace odproc {
namespace {
// Studio Kit instalado (caminhos de instaladores/README.md): env tem
// prioridade (dev/teste); depois os caminhos por SO. Só devolve pasta
// com kit.json — fallback apontando p/ o nada fingiria protecao.
// Nota: instaladores/windows usa "Yaguarete Audio" e o README
// "Yaguareté Audio"; sonda as duas grafias ate unificar.
juce::File discoverStudioKit() {
    auto withKitJson = [](juce::File dir) {
        return dir.getChildFile("kit.json").existsAsFile() ? dir
                                                           : juce::File{};
    };
    const auto env = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_STUDIO_KIT_DIR", {});
    if (env.isNotEmpty())
        if (auto dir = withKitJson(juce::File(env)); dir != juce::File())
            return dir;
    std::vector<juce::File> candidates;
#if JUCE_WINDOWS
    for (const char* company : {"Yaguarete Audio", "Yaguareté Audio"})
        candidates.push_back(
            juce::File::getSpecialLocation(
                juce::File::commonApplicationDataDirectory)
                .getChildFile(company).getChildFile("OpenDrums")
                .getChildFile("packs").getChildFile("studio-kit"));
#elif JUCE_MAC
    for (const char* company : {"Yaguareté Audio", "Yaguarete Audio"})
        candidates.push_back(juce::File("/Library/Application Support")
                                 .getChildFile(company)
                                 .getChildFile("OpenDrums")
                                 .getChildFile("packs")
                                 .getChildFile("studio-kit"));
#else // Linux: .deb e tar/install.sh
    candidates.push_back(
        juce::File("/usr/share/opendrums/packs/studio-kit"));
    candidates.push_back(juce::File::getSpecialLocation(
                             juce::File::userHomeDirectory)
                             .getChildFile(".local/share/opendrums/packs")
                             .getChildFile("studio-kit"));
#endif
    for (auto& dir : candidates)
        if (auto found = withKitJson(dir); found != juce::File())
            return found;
    return {};
}
// Slot de uma strip: pelo id canônico (kits de bateria) ou pelo número
// da strip (percussão: slots cajon/quinto/... nas strips 0..13).
int slotIndexForStrip(const RigUnit& unit, int strip) {
    // Fallback de família: clique no tom2 de kit sem tom2 (Studio)
    // toca o tom vizinho em vez de silêncio (bug v0.1.6).
    const int byId =
        unit.rig.slotIndexWithFallback(od2::kStripIds[std::size_t(strip)]);
    if (byId >= 0) return byId;
    for (int i = 0; i < unit.rig.slotCount(); ++i)
        if (unit.rig.slot(i).strip == strip) return i;
    return -1;
}
} // namespace

OpenDrumsProcessor::OpenDrumsProcessor()
    : AudioProcessor(BusesProperties()
                         .withOutput("Main", juce::AudioChannelSet::stereo(), true)
                         .withOutput("Aux 1", juce::AudioChannelSet::stereo(), false)
                         .withOutput("Aux 2", juce::AudioChannelSet::stereo(), false)
                         .withOutput("Aux 3", juce::AudioChannelSet::stereo(), false)
                         .withOutput("Aux 4", juce::AudioChannelSet::stereo(), false)
                         .withOutput("Aux 5", juce::AudioChannelSet::stereo(), false)
                         .withOutput("Aux 6", juce::AudioChannelSet::stereo(), false)
                         .withOutput("Aux 7", juce::AudioChannelSet::stereo(), false)),
      apvts(*this, nullptr, "OpenDrumsParams", createParameterLayout()) {
    refs_.bind(apvts);
    mixer_.setTrimEnabled(kTrimEnabled);
    // Kit importado ausente/divergente: biblioteca + fallback Studio ja
    // valem p/ o primeiro setStateInformation/applyPreset, mesmo sem
    // editor aberto. Setters publicos sobrescrevem (interface/testes).
    setImportedLibraryDirs(
        {odsfz::importedKitsLibraryDir().getFullPathName().toStdString()});
    if (auto studio = discoverStudioKit(); studio != juce::File())
        setFallbackKit(studio.getFullPathName().toStdString());
    voiceBuf_.assign(std::size_t(32) * kChunk, 0.0f);
    sendL_.assign(kChunk, 0.0f); sendR_.assign(kChunk, 0.0f);
    revL_.assign(kChunk, 0.0f); revR_.assign(kChunk, 0.0f);
    revAltL_.assign(kChunk, 0.0f); revAltR_.assign(kChunk, 0.0f);
    for (auto& c : ccMap_) c.store(-1);
    startTimerHz(10);
}

OpenDrumsProcessor::~OpenDrumsProcessor() {
    stopTimer();
    sfzJob_.cancel();
    sfzJob_.join();
    if (inspectThread_.joinable()) inspectThread_.join();
    if (loaderThread_.joinable()) loaderThread_.join();
    delete grooveData_.exchange(nullptr);
    delete grooveGarbage_.exchange(nullptr);
    delete activeUnit_.exchange(nullptr);
    delete pendingUnit_.exchange(nullptr);
    delete garbageUnit_.exchange(nullptr);
    for (auto* t : tailUnits_) delete t;
}

void OpenDrumsProcessor::prepareToPlay(double sampleRate, int samplesPerBlock) {
    sampleRate_.store(sampleRate);
    mixer_.prepare(sampleRate, std::min(samplesPerBlock, kChunk));
    juce::dsp::ProcessSpec spec{sampleRate, juce::uint32(std::min(samplesPerBlock, kChunk)), 2};
    for (auto& c : convolutions_) c.prepare(spec);
    gate_.prepare(sampleRate);
    if (auto* u = activeUnit_.load()) u->engine.prepare(sampleRate, &u->rig);
    for (auto* t : tailUnits_) if (t) t->engine.prepare(sampleRate, &t->rig);
    currentRoom_ = -1; // força regenerar IR no novo SR
    maybeRegenerateIr(true);
}

bool OpenDrumsProcessor::isBusesLayoutSupported(const BusesLayout& layouts) const {
    if (layouts.getMainOutputChannelSet() != juce::AudioChannelSet::stereo())
        return false;
    for (int i = 1; i < layouts.outputBuses.size(); ++i) {
        const auto set = layouts.getChannelSet(false, i);
        if (!set.isDisabled() && set != juce::AudioChannelSet::stereo())
            return false;
    }
    return layouts.inputBuses.isEmpty() ||
           layouts.getMainInputChannelSet().isDisabled();
}

// ---------- carga / troca atômica de Rig ----------
RigUnit* OpenDrumsProcessor::buildUnit(
        const std::string& packDir,
        const std::map<std::string, std::string>& slotPieces,
        const std::vector<PieceSwap>& swaps,
        std::vector<std::string>& errors) {
    // Streaming com preload é o padrão; load_all_ram (Settings) volta
    // p/ tudo em RAM. O modo é lido na carga: trocar a opção recarrega.
    od2::LoadOptions loadOptions;
    loadOptions.loadAllRam = ParamRefs::b(refs_.loadAllRam);
    od2::Kit kit;
    od2::PackReport report;
    if (!od2::loadPack(packDir, kit, report, errors, {}, loadOptions))
        return nullptr;
    // Troca de peça de outro pack: decodifica SÓ a peça doadora (carga
    // seletiva) e anexa ao kit. Ids renomeados com o pack doador p/ não
    // colidir com peça homônima do kit base; slot religado por id.
    if (!swaps.empty()) {
        std::map<std::string, std::string> slotPieceId;
        for (const auto& slot : kit.slots)
            if (slot.piece) slotPieceId[slot.id] = slot.piece->id;
        kit.pieces.reserve(kit.pieces.size() + swaps.size());
        for (const auto& swap : swaps) {
            od2::Kit donor;
            od2::PackReport donorReport;
            std::vector<std::string> donorErrors;
            od2::loadPack(swap.packDir, donor, donorReport, donorErrors,
                          {swap.pieceId}, loadOptions);
            report.decodedBytes += donorReport.decodedBytes;
            report.fullDecodedBytes += donorReport.fullDecodedBytes;
            report.streamedStems += donorReport.streamedStems;
            report.fallbackStems += donorReport.fallbackStems;
            od2::Piece* found = nullptr;
            for (auto& piece : donor.pieces)
                if (piece.id == swap.pieceId) found = &piece;
            if (!found) {
                errors.push_back("peca de troca nao encontrada: " +
                                 swap.pieceId + " em " + swap.packDir);
                return nullptr;
            }
            // Erros do doador que não são a peça (biblioteca sem slots)
            // não invalidam a troca; os demais, sim.
            for (const auto& e : donorErrors)
                if (e.find("sem slots") == std::string::npos &&
                    e.find("aponta p/ peca ausente") == std::string::npos)
                    errors.push_back("pack doador " + swap.packDir + ": " + e);
            if (!errors.empty()) return nullptr;
            od2::Piece moved = std::move(*found);
            moved.id = donor.id + ":" + swap.pieceId;
            // Fontes da cauda religam no streamer do kit base (ou
            // materializam, se o base estiver em RAM completa).
            if (!od2::adoptPieceStreaming(kit, moved))
                errors.push_back("cauda da peca de troca ilegivel: " +
                                 swap.pieceId + " em " + swap.packDir);
            slotPieceId[swap.slot] = moved.id;
            kit.pieces.push_back(std::move(moved));
        }
        for (auto& slot : kit.slots) {
            slot.piece = nullptr;
            auto it = slotPieceId.find(slot.id);
            if (it == slotPieceId.end()) continue;
            for (const auto& piece : kit.pieces)
                if (piece.id == it->second) slot.piece = &piece;
        }
    }
    // Troca de peça: remapeia slot -> peça antes de montar o Rig.
    for (auto& slot : kit.slots) {
        auto it = slotPieces.find(slot.id);
        if (it == slotPieces.end()) continue;
        const od2::Piece* found = nullptr;
        for (const auto& p : kit.pieces) if (p.id == it->second) found = &p;
        if (!found) {
            errors.push_back("peca nao encontrada p/ slot " + slot.id + ": " + it->second);
            return nullptr;
        }
        slot.piece = found;
    }
    for (auto& e : od2::validateKit(kit)) errors.push_back(e);
    if (!errors.empty()) return nullptr;

    auto* unit = new RigUnit{};
    unit->kitId = kit.id;
    unit->kitPath = packDir;
    const PackIdentity ident = readPackIdentity(packDir);
    unit->kitName = ident.valid ? ident.name : kit.name;
    unit->kitHash = ident.hash;
    unit->kitImported = ident.imported;
    unit->swaps = swaps;
    unit->loadAllRam = loadOptions.loadAllRam;
    unit->residentBytes = report.decodedBytes;
    unit->fullBytes = report.fullDecodedBytes;
    unit->streamedStems = report.streamedStems;
    unit->fallbackStems = report.fallbackStems;
    for (const auto& slot : kit.slots)
        if (slot.piece) unit->slotPieces[slot.id] = slot.piece->id;
    std::string err;
    if (!unit->rig.build(std::move(kit), err)) {
        errors.push_back(err);
        delete unit;
        return nullptr;
    }
    unit->engine.prepare(sampleRate_.load(), &unit->rig);
    return unit;
}

void OpenDrumsProcessor::publishUnit(RigUnit* unit) {
    // Se já havia um pendente não consumido, ele nunca tocou: libera aqui
    // (thread de carga/mensagem, fora do áudio).
    if (auto* old = pendingUnit_.exchange(unit)) delete old;
    std::lock_guard<std::mutex> lock(statusMutex_);
    // Loudness: kit novo sem preset de fabrica vigente p/ ele usa o
    // trim de kit (mediana); o kit do preset mantem o trim do preset.
    if (loudnessPresetKitId_.empty() ||
        factoryKitBaseId(unit->kitId) != loudnessPresetKitId_)
        loudnessTrimDb_.store(loudnessTrimDbForKit(unit->kitId));
    if (!statusOverride_.empty()) {
        status_ = juce::String(statusOverride_);
        statusOverride_.clear();
    } else {
        status_ = "Kit: " + juce::String(unit->rig.kit().name) +
                  " (" + juce::String(unit->kitId) + ") — " +
                  (unit->loadAllRam
                       ? "RAM completa " +
                             juce::String(double(unit->residentBytes) / 1e6, 0) +
                             " MB"
                       : "streaming, preload " +
                             juce::String(double(unit->residentBytes) / 1e6, 0) +
                             " MB de " +
                             juce::String(double(unit->fullBytes) / 1e6, 0) +
                             " MB");
        if (unit->fallbackStems > 0)
            status_ += " (" + juce::String(unit->fallbackStems) +
                       " stems em RAM por fallback)";
    }
}

std::vector<PieceSwap> OpenDrumsProcessor::currentSwaps() const {
    if (!desiredSwaps_.empty()) return desiredSwaps_;
    auto* u = activeUnit_.load();
    return u ? u->swaps : std::vector<PieceSwap>{};
}

std::vector<std::string> OpenDrumsProcessor::loadKitSync(
        const std::string& packDir, std::map<std::string, std::string> slotPieces,
        std::vector<PieceSwap> swaps) {
    desiredKit_ = KitReference{};
    desiredSlotPieces_.clear();
    desiredSwaps_ = swaps;
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        lastKitWarning_.clear();
        statusOverride_.clear();
        loudnessPresetKitId_.clear();
    }
    return loadKitSyncInternal(packDir, std::move(slotPieces), std::move(swaps));
}

std::vector<std::string> OpenDrumsProcessor::loadKitSyncInternal(
        const std::string& packDir, std::map<std::string, std::string> slotPieces,
        std::vector<PieceSwap> swaps) {
    std::lock_guard<std::mutex> lock(loadMutex_);
    loaderRunning_.store(true);
    std::vector<std::string> errors;
    if (auto* unit = buildUnit(packDir, slotPieces, swaps, errors)) publishUnit(unit);
    else {
        std::lock_guard<std::mutex> slock(statusMutex_);
        const juce::String detail = errors.empty() ? juce::String("desconhecido")
                                                   : juce::String(errors.front());
        status_ = statusOverride_.empty()
            ? "Erro ao carregar kit: " + detail
            : juce::String(statusOverride_) + " (fallback tambem falhou: " + detail + ")";
        statusOverride_.clear();
    }
    loaderRunning_.store(false);
    return errors;
}

void OpenDrumsProcessor::loadKitAsync(const std::string& packDir,
                                      std::map<std::string, std::string> slotPieces,
                                      std::vector<PieceSwap> swaps) {
    // Carga manual (editor): a intenção passa a ser este kit.
    desiredKit_ = KitReference{};
    desiredSlotPieces_.clear();
    desiredSwaps_ = swaps;
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        lastKitWarning_.clear();
        statusOverride_.clear();
        loudnessPresetKitId_.clear();
    }
    if (loaderThread_.joinable()) loaderThread_.join();
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        status_ = "Carregando kit...";
    }
    loaderThread_ = std::thread([this, packDir, slotPieces, swaps] {
        loadKitSyncInternal(packDir, slotPieces, swaps);
    });
}

void OpenDrumsProcessor::collectGarbage() {
    if (auto* g = garbageUnit_.exchange(nullptr)) delete g;
}

// ---------- importação SFZ do usuário ----------
void OpenDrumsProcessor::inspectSfzAsync(
        const std::string& sfzPath, odsfz::MappingOverrides mapping,
        std::vector<odsfz::RangeMappingOverride> rangeMapping,
        std::function<void(const odsfz::ImportPlan&,
                           const std::vector<std::string>&)> callback) {
    if (inspectThread_.joinable()) inspectThread_.join();
    {
        std::lock_guard<std::mutex> lock(sfzCallbackMutex_);
        inspectCallback_ = std::move(callback);
        inspectReady_ = false;
    }
    inspectThread_ = std::thread(
        [this, sfzPath, mapping = std::move(mapping),
         rangeMapping = std::move(rangeMapping)] {
            odsfz::InspectOptions options;
            options.mapping = mapping;
            options.rangeMapping = rangeMapping;
            odsfz::ImportPlan plan;
            std::vector<std::string> errors;
            odsfz::inspectSfz(sfzPath, options, plan, errors);
            std::lock_guard<std::mutex> lock(sfzCallbackMutex_);
            inspectPlan_ = std::move(plan);
            inspectErrors_ = std::move(errors);
            inspectReady_ = true;
        });
}

bool OpenDrumsProcessor::importSfzAsync(
        SfzImportRequest request,
        std::function<void(const odsfz::ImportResult&)> callback) {
    if (sfzJob_.isRunning()) return false;
    const juce::File library = libraryDirs_.empty()
        ? odsfz::importedKitsLibraryDir()
        : juce::File(libraryDirs_.front());
    library.createDirectory();
    if (libraryDirs_.empty())
        libraryDirs_.push_back(library.getFullPathName().toStdString());
    odsfz::ImportOptions options;
    options.name = request.name;
    options.license = request.license;
    options.attribution = request.attribution;
    options.mapping = std::move(request.mapping);
    options.rangeMapping = std::move(request.rangeMapping);
    options.outputDir =
        odsfz::freePackDirForName(library, request.name)
            .getFullPathName().toStdString();
    {
        std::lock_guard<std::mutex> lock(sfzCallbackMutex_);
        importCallback_ = std::move(callback);
        importReady_ = false;
    }
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        status_ = "Importando kit SFZ...";
    }
    return sfzJob_.start(
        request.sfzPath, std::move(options),
        [this](double fraction, const std::string& stage) {
            std::lock_guard<std::mutex> lock(statusMutex_);
            status_ = "Importando kit SFZ: " +
                      juce::String(int(fraction * 100.0)) + "% — " +
                      juce::String::fromUTF8(stage.c_str());
        },
        [this](const odsfz::ImportResult& result) {
            std::lock_guard<std::mutex> lock(sfzCallbackMutex_);
            importResult_ = result;
            importReady_ = true;
        });
}

void OpenDrumsProcessor::deliverSfzCallbacks() {
    decltype(inspectCallback_) inspectCb;
    odsfz::ImportPlan plan;
    std::vector<std::string> errors;
    decltype(importCallback_) importCb;
    odsfz::ImportResult result;
    bool haveInspect = false, haveImport = false;
    {
        std::lock_guard<std::mutex> lock(sfzCallbackMutex_);
        if (inspectReady_) {
            haveInspect = true;
            inspectReady_ = false;
            inspectCb = std::move(inspectCallback_);
            plan = std::move(inspectPlan_);
            errors = std::move(inspectErrors_);
        }
        if (importReady_) {
            haveImport = true;
            importReady_ = false;
            importCb = std::move(importCallback_);
            result = std::move(importResult_);
        }
    }
    if (haveInspect && inspectCb) inspectCb(plan, errors);
    if (haveImport) {
        if (result.ok) {
            loadKitAsync(result.packDir);
        } else {
            std::lock_guard<std::mutex> lock(statusMutex_);
            status_ = result.cancelled
                ? juce::String("Importação SFZ cancelada")
                : "Erro ao importar SFZ: " +
                      (result.errors.empty()
                           ? juce::String("desconhecido")
                           : juce::String::fromUTF8(result.errors.front().c_str()));
        }
        if (importCb) importCb(result);
    }
}

juce::String OpenDrumsProcessor::kitStatus() const {
    std::lock_guard<std::mutex> lock(statusMutex_);
    return status_;
}
OpenDrumsProcessor::StreamingInfo OpenDrumsProcessor::streamingInfo() const {
    StreamingInfo info;
    info.loadAllRamParam = ParamRefs::b(refs_.loadAllRam);
    auto* u = activeUnit_.load();
    if (!u) return info;
    info.kitLoaded = true;
    info.loadAllRam = u->loadAllRam;
    info.residentMB = double(u->residentBytes) / 1e6;
    info.fullMB = double(u->fullBytes) / 1e6;
    info.streamedStems = u->streamedStems;
    info.fallbackStems = u->fallbackStems;
    if (auto stats = u->rig.streamStats()) {
        info.cacheMB = double(stats->cachedBytes.load()) / 1e6;
        info.underruns = stats->underrunStemBlocks.load();
        info.streamErrors = stats->streamErrors.load();
    }
    return info;
}
std::string OpenDrumsProcessor::currentKitPath() const {
    auto* u = activeUnit_.load();
    return u ? u->kitPath : std::string{};
}
std::string OpenDrumsProcessor::currentKitId() const {
    auto* u = activeUnit_.load();
    return u ? u->kitId : std::string{};
}
void OpenDrumsProcessor::setImportedLibraryDirs(std::vector<std::string> dirs) {
    libraryDirs_ = std::move(dirs);
}
void OpenDrumsProcessor::setFallbackKit(const std::string& packDir) {
    fallbackKitPath_ = packDir;
    const PackIdentity ident = readPackIdentity(packDir);
    fallbackKitName_ = ident.valid ? ident.name : std::string("Studio Kit");
}
std::string OpenDrumsProcessor::lastKitWarning() const {
    std::lock_guard<std::mutex> lock(statusMutex_);
    return lastKitWarning_;
}
void OpenDrumsProcessor::loadKitInternal(
        const std::string& packDir, std::map<std::string, std::string> slotPieces,
        bool loadSync, const std::string& statusOverride,
        std::vector<PieceSwap> swaps) {
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        statusOverride_ = statusOverride;
    }
    if (loadSync) {
        loadKitSyncInternal(packDir, std::move(slotPieces), std::move(swaps));
    } else {
        if (loaderThread_.joinable()) loaderThread_.join();
        loaderThread_ = std::thread([this, packDir, slotPieces, swaps] {
            loadKitSyncInternal(packDir, slotPieces, swaps);
        });
    }
}

// ---------- presets / estado ----------
PresetData OpenDrumsProcessor::captureCurrentPreset(const std::string& name) const {
    auto* u = activeUnit_.load();
    // Captura o que está tocando (se o fallback está no lugar do importado
    // ausente, o preset novo é do fallback — snapshot honesto).
    return capturePreset(const_cast<juce::AudioProcessorValueTreeState&>(apvts), name,
                         u ? u->kitId : "", u ? u->kitPath : "",
                         u ? u->slotPieces : std::map<std::string, std::string>{},
                         u ? u->kitName : "", u ? u->kitHash : "",
                         u ? u->kitImported : false);
}

std::vector<std::string> OpenDrumsProcessor::applyPreset(const PresetData& preset,
                                                          bool loadSync) {
    auto ignored = applyPresetParams(apvts, preset);
    presetName_ = preset.name;
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        loudnessPresetKitId_.clear();
        loudnessTrimDb_.store(loudnessTrimDbForKit(preset.kitId));
    }
    KitReference ref;
    ref.id = preset.kitId; ref.name = preset.kitName; ref.path = preset.kitPath;
    ref.hash = preset.kitHash; ref.imported = preset.kitImported;
    if (!ref.empty()) applyKitReference(ref, preset.slotPieces, loadSync);
    if (auto* unit = activeUnit_.load()) unit->engine.resetSeeds();
    return ignored;
}


// Arquivo do preset de fábrica: env OPENDRUMS_PRESETS_DIR, pasta
// "presets" irmã da pasta "packs" do instalador (KitCatalog.h) e —
// só em build de desenvolvimento — OPENDRUMS_DEV_PRESETS_DIR
// (CMake, padrão ../presets; release deve passar vazio e o
// instalador precisa entregar a pasta presets junto dos packs).
static juce::File findFactoryPresetFile(const FactoryPresetEntry& entry) {
    std::vector<juce::File> roots;
    const auto env = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_PRESETS_DIR", {});
    if (env.isNotEmpty()) roots.push_back(juce::File(env));
    for (const auto& packRoot : packRoots())
        roots.push_back(packRoot.getParentDirectory().getChildFile("presets"));
    // Dados embutidos no binário (EmbeddedData.h): é o que faz o
    // preset funcionar na máquina do usuário, sem pasta instalada.
    if (auto embedded = od::embeddedDataRoot(); embedded != juce::File())
        roots.push_back(embedded.getChildFile("presets"));
#ifdef OPENDRUMS_DEV_PRESETS_DIR
    if (juce::String(OPENDRUMS_DEV_PRESETS_DIR).isNotEmpty())
        roots.push_back(juce::File(OPENDRUMS_DEV_PRESETS_DIR));
#endif
    for (const auto& root : roots) {
        auto file = root.getChildFile(entry.file);
        if (file.existsAsFile()) return file;
    }
    return {};
}

OpenDrumsProcessor::FactoryPresetResult
OpenDrumsProcessor::applyFactoryPreset(const std::string& kitId,
                                       int presetIndex, bool preferBleed,
                                       bool loadSync) {
    FactoryPresetResult result;
    result.kitId = kitId;
    const auto presets = factoryPresetsForKit(kitId);
    if (presetIndex < 0 || presetIndex >= int(presets.size())) {
        result.status = "Preset de fabrica inexistente p/ o kit " + kitId;
        return result;
    }
    const FactoryPresetEntry& entry = *presets[std::size_t(presetIndex)];
    result.presetId = entry.presetId;
    result.presetName = entry.name;
    const juce::File file = findFactoryPresetFile(entry);
    if (file == juce::File()) {
        result.status = "Arquivo do preset nao encontrado: " +
                        std::string(entry.file) +
                        " (pasta de presets nao instalada?)";
        return result;
    }
    const auto translation = translateFactoryPreset(
        file.loadFileAsString().toStdString(), entry.demoLufs);
    result.warnings = translation.warnings;
    result.roomId = translation.roomId;
    result.roomIndex = translation.roomIndex;
    result.loudnessTrimDb = translation.loudnessTrimDb;
    if (!translation.ok) {
        result.status = "Preset de fabrica ilegivel: " + translation.error;
        return result;
    }

    // Parâmetros já (mesma filosofia do applyPreset: som muda mesmo
    // se o kit estiver ausente nesta máquina).
    applyPresetParams(apvts, translation.preset);
    presetName_ = entry.name;
    if (auto* unit = activeUnit_.load()) unit->engine.resetSeeds();

    // Kit do preset (variante Bleed C) + peças emprestadas.
    const CatalogEntry catalog = resolveFactoryKit(kitId, preferBleed);
    std::vector<PieceSwap> swaps;
    for (const auto& swap : translation.swaps) {
        std::string donorDir;
        if (swap.sourceKit == "frankensnare" ||
            swap.sourceKit == "hat-with-the-phat")
            donorDir = libraryPackDir(swap.sourceKit);
        else
            donorDir = resolveFactoryKit(swap.sourceKit, preferBleed).packDir;
        if (donorDir.empty()) {
            result.warnings.push_back(
                "peca emprestada sem pack nesta maquina: " + swap.slot +
                " <- " + swap.sourceKit + ":" + swap.pieceId +
                " (fica a peca do kit)");
            continue;
        }
        swaps.push_back({swap.slot, donorDir, swap.pieceId});
    }
    result.swaps = swaps;

    auto* active = activeUnit_.load();
    const bool activeIsKit = active &&
        factoryKitBaseId(active->kitId) == kitId;
    if (catalog.packDir.empty() && !activeIsKit) {
        // Kit não instalado: mantém o atual, avisa, e NÃO aplica o
        // trim do preset (seria trim de outro kit sobre este som).
        result.ok = true;
        result.loudnessTrimDb = loudnessTrimDb_.load();
        result.status = "Preset " + std::string(entry.name) +
                        " aplicado nos parametros, mas o kit " + kitId +
                        " nao esta instalado nesta maquina — kit atual mantido";
        std::lock_guard<std::mutex> lock(statusMutex_);
        lastKitWarning_ = result.status;
        status_ = juce::String(result.status);
        return result;
    }

    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        loudnessPresetKitId_ = kitId;
        loudnessTrimDb_.store(translation.loudnessTrimDb);
        lastKitWarning_.clear();
    }
    if (!catalog.packDir.empty()) {
        desiredKit_ = KitReference{};
        desiredKit_.id = kitId;
        desiredKit_.name = translation.preset.kitName;
        desiredKit_.path = catalog.packDir;
        desiredSlotPieces_.clear();
        desiredSwaps_ = swaps;
        const bool sameLoad = active && active->kitPath == catalog.packDir &&
            active->swaps.size() == swaps.size() &&
            std::equal(active->swaps.begin(), active->swaps.end(),
                       swaps.begin(),
                       [](const PieceSwap& a, const PieceSwap& b) {
                           return a.slot == b.slot &&
                                  a.packDir == b.packDir &&
                                  a.pieceId == b.pieceId;
                       }) &&
            active->loadAllRam == ParamRefs::b(refs_.loadAllRam);
        if (!sameLoad) {
            if (loadSync) {
                const auto errors =
                    loadKitSyncInternal(catalog.packDir, {}, swaps);
                if (!errors.empty()) {
                    result.ok = false;
                    result.status = "Preset aplicado nos parametros, mas o "
                                    "kit falhou ao carregar: " +
                                    errors.front();
                    return result;
                }
            } else {
                loadKitInternal(catalog.packDir, {}, false, "", swaps);
            }
        }
    }
    result.ok = true;
    result.status = "Preset: " + std::string(entry.name) + " (" + kitId + ")";
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        status_ = juce::String(result.status);
    }
    return result;
}

void OpenDrumsProcessor::applyKitReference(
        const KitReference& ref,
        const std::map<std::string, std::string>& slotPieces, bool loadSync,
        std::vector<PieceSwap> swaps) {
    desiredKit_ = ref;
    desiredSlotPieces_ = slotPieces;
    desiredSwaps_ = swaps;
    const KitResolution res = resolveKitReference(ref, libraryDirs_);
    auto* active = activeUnit_.load();
    if (res.status == KitResolveStatus::Found) {
        {
            std::lock_guard<std::mutex> lock(statusMutex_);
            lastKitWarning_.clear();
        }
        const bool sameSwaps = active &&
            active->swaps.size() == swaps.size() &&
            std::equal(active->swaps.begin(), active->swaps.end(),
                       swaps.begin(),
                       [](const PieceSwap& a, const PieceSwap& b) {
                           return a.slot == b.slot &&
                                  a.packDir == b.packDir &&
                                  a.pieceId == b.pieceId;
                       });
        const bool sameKit = active && active->kitId == res.found.id &&
            (ref.hash.empty() || active->kitHash == ref.hash) &&
            active->slotPieces == slotPieces && sameSwaps &&
            active->loadAllRam == ParamRefs::b(refs_.loadAllRam);
        if (!sameKit)
            loadKitInternal(res.resolvedPath, slotPieces, loadSync, "",
                            swaps);
        return;
    }
    // Ausente ou divergente: parâmetros já foram aplicados; aqui só o kit.
    const std::string label = "\"" + (ref.name.empty() ? ref.id : ref.name) + "\" (" +
                              ref.id + ")";
    std::string warning;
    if (ref.imported && res.status == KitResolveStatus::HashMismatch)
        warning = "kit importado divergente: " + label +
                  " esta na biblioteca com hash diferente do preset";
    else if (ref.imported)
        warning = "kit importado ausente: " + label;
    else
        warning = "kit nao encontrado: " + label;
    if (!fallbackKitPath_.empty() && ref.imported) {
        warning += " — usando " + fallbackKitName_;
        {
            std::lock_guard<std::mutex> lock(statusMutex_);
            lastKitWarning_ = warning;
            status_ = juce::String(warning);
        }
        const bool fallbackActive = active && active->kitPath == fallbackKitPath_ &&
            active->loadAllRam == ParamRefs::b(refs_.loadAllRam);
        // Peças do preset importado não existem no fallback: peças padrão.
        if (!fallbackActive)
            loadKitInternal(fallbackKitPath_, {}, loadSync, warning);
    } else {
        warning += active ? " — mantido o kit atual"
                          : " — nenhum kit carregado";
        std::lock_guard<std::mutex> lock(statusMutex_);
        lastKitWarning_ = warning;
        status_ = juce::String(warning);
    }
}

void OpenDrumsProcessor::getStateInformation(juce::MemoryBlock& destData) {
    juce::ValueTree state("OpenDrums");
    state.setProperty("schemaVersion", kPresetSchemaVersion, nullptr);
    state.setProperty("presetName", juce::String(presetName_), nullptr);
    state.setProperty("loudnessTrimDb", loudnessTrimDb_.load(), nullptr);
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        state.setProperty("loudnessPresetKitId",
                          juce::String(loudnessPresetKitId_), nullptr);
    }
    KitReference ref = desiredKit_;
    std::map<std::string, std::string> refPieces = desiredSlotPieces_;
    std::vector<PieceSwap> refSwaps = desiredSwaps_;
    if (ref.empty()) {
        if (auto* u = activeUnit_.load()) {
            ref.id = u->kitId; ref.name = u->kitName; ref.path = u->kitPath;
            ref.hash = u->kitHash; ref.imported = u->kitImported;
            refPieces = u->slotPieces;
            if (refSwaps.empty()) refSwaps = u->swaps;
        }
    }
    if (!ref.empty()) {
        state.setProperty("kitId", juce::String(ref.id), nullptr);
        state.setProperty("kitPath", juce::String(ref.path), nullptr);
        state.setProperty("kitName", juce::String(ref.name), nullptr);
        state.setProperty("kitHash", juce::String(ref.hash), nullptr);
        state.setProperty("kitImported", ref.imported, nullptr);
        juce::ValueTree pieces("SlotPieces");
        for (const auto& [slot, piece] : refPieces)
            pieces.setProperty(juce::String(slot), juce::String(piece), nullptr);
        state.addChild(pieces, -1, nullptr);
        juce::ValueTree swapTree("PieceSwaps");
        for (const auto& swap : refSwaps) {
            juce::ValueTree node("Swap");
            node.setProperty("slot", juce::String(swap.slot), nullptr);
            node.setProperty("packDir", juce::String(swap.packDir), nullptr);
            node.setProperty("pieceId", juce::String(swap.pieceId), nullptr);
            swapTree.addChild(node, -1, nullptr);
        }
        state.addChild(swapTree, -1, nullptr);
    }
    juce::ValueTree learn("MidiLearn");
    for (int cc = 0; cc < 128; ++cc) {
        const int target = ccMap_[std::size_t(cc)].load();
        if (target >= 0)
            learn.setProperty("cc" + juce::String(cc), target, nullptr);
    }
    state.addChild(learn, -1, nullptr);
    state.addChild(apvts.copyState(), -1, nullptr);
    if (auto xml = state.createXml()) copyXmlToBinary(*xml, destData);
}

void OpenDrumsProcessor::setStateInformation(const void* data, int sizeInBytes) {
    auto xml = getXmlFromBinary(data, sizeInBytes);
    if (!xml || !xml->hasTagName("OpenDrums")) return;
    auto state = juce::ValueTree::fromXml(*xml);
    presetName_ = state.getProperty("presetName", "Default").toString().toStdString();
    loudnessTrimDb_.store(std::min(
        0.0, double(state.getProperty("loudnessTrimDb", 0.0))));
    {
        std::lock_guard<std::mutex> lock(statusMutex_);
        loudnessPresetKitId_ =
            state.getProperty("loudnessPresetKitId", "").toString().toStdString();
    }
    if (auto params = state.getChildWithName(apvts.state.getType()); params.isValid())
        apvts.replaceState(params);
    if (auto learn = state.getChildWithName("MidiLearn"); learn.isValid()) {
        for (auto& c : ccMap_) c.store(-1);
        for (int i = 0; i < learn.getNumProperties(); ++i) {
            const auto name = learn.getPropertyName(i).toString();
            if (name.startsWith("cc")) {
                const int cc = name.substring(2).getIntValue();
                if (cc >= 0 && cc < 128)
                    ccMap_[std::size_t(cc)].store(
                        int(learn.getProperty(name)));
            }
        }
    }
    KitReference ref;
    ref.id = state.getProperty("kitId", "").toString().toStdString();
    ref.path = state.getProperty("kitPath", "").toString().toStdString();
    ref.name = state.getProperty("kitName", "").toString().toStdString();
    ref.hash = state.getProperty("kitHash", "").toString().toStdString();
    ref.imported = bool(state.getProperty("kitImported", false));
    if (!ref.empty()) {
        std::map<std::string, std::string> pieces;
        if (auto sp = state.getChildWithName("SlotPieces"); sp.isValid())
            for (int i = 0; i < sp.getNumProperties(); ++i) {
                const auto name = sp.getPropertyName(i);
                pieces[name.toString().toStdString()] =
                    sp.getProperty(name).toString().toStdString();
            }
        std::vector<PieceSwap> swaps;
        if (auto st = state.getChildWithName("PieceSwaps"); st.isValid())
            for (int i = 0; i < st.getNumChildren(); ++i) {
                const auto node = st.getChild(i);
                PieceSwap swap{
                    node.getProperty("slot", "").toString().toStdString(),
                    node.getProperty("packDir", "").toString().toStdString(),
                    node.getProperty("pieceId", "").toString().toStdString()};
                if (swap.slot.empty() || swap.pieceId.empty()) continue;
                // Caminho salvo pode nao existir nesta maquina:
                // re-resolve pelo nome da pasta do pack doador.
                if (!juce::File(swap.packDir)
                         .getChildFile("kit.json").existsAsFile()) {
                    const auto folder = juce::File(swap.packDir)
                                            .getFileName().toStdString();
                    std::string resolved = libraryPackDir(folder);
                    if (resolved.empty()) {
                        std::string base = folder;
                        bool bleed = true;
                        const std::string sem = "-kit-sem-bleed";
                        const std::string kit = "-kit";
                        if (base.size() > sem.size() &&
                            base.compare(base.size() - sem.size(),
                                         sem.size(), sem) == 0) {
                            base.erase(base.size() - sem.size());
                            bleed = false;
                        } else if (base.size() > kit.size() &&
                                   base.compare(base.size() - kit.size(),
                                                kit.size(), kit) == 0)
                            base.erase(base.size() - kit.size());
                        resolved = resolveFactoryKit(base, bleed).packDir;
                    }
                    if (!resolved.empty()) swap.packDir = resolved;
                }
                swaps.push_back(swap);
            }
        applyKitReference(ref, pieces, false, swaps);
    }
}

// ---------- reverb: IR gerada, crossfade entre convoluções ----------
void OpenDrumsProcessor::maybeRegenerateIr(bool force) {
    const int room = int(ParamRefs::v(refs_.revRoom));
    const float size = ParamRefs::v(refs_.revSize);
    const float predelay = ParamRefs::v(refs_.revPredelay);
    if (!force && room == currentRoom_ && size == currentSize_ &&
        predelay == currentPredelay_)
        return;
    currentRoom_ = room; currentSize_ = size; currentPredelay_ = predelay;
    const auto& spec = od2::roomSpecs()[std::size_t(std::clamp(room, 0, 9))];
    gateActive_ = std::string(spec.id) == "gated";
    if (spec.rt60Sec <= 0.0f) { // Seco = bypass (só mics)
        reverbBypassPending_.store(true);
        convSwapPending_.store(true);
        return;
    }
    const double sr = sampleRate_.load();
    od2::StereoIr ir = od2::generateIr(spec, sr, 7, size, predelay);
    juce::AudioBuffer<float> buf(2, int(ir.l.size()));
    std::copy(ir.l.begin(), ir.l.end(), buf.getWritePointer(0));
    std::copy(ir.r.begin(), ir.r.end(), buf.getWritePointer(1));
    const int inactive = 1 - activeConv_;
    convolutions_[inactive].loadImpulseResponse(
        std::move(buf), sr, juce::dsp::Convolution::Stereo::yes,
        juce::dsp::Convolution::Trim::no, juce::dsp::Convolution::Normalise::no);
    reverbBypassPending_.store(false);
    convSwapPending_.store(true);
}

void OpenDrumsProcessor::timerCallback() {
    collectGarbage();
    if (auto* trash = grooveGarbage_.exchange(nullptr)) delete trash;
    deliverSfzCallbacks();
    // Settings load_all_ram trocou: recarrega o kit atual (mesmas peças
    // e swaps) no modo novo. Uma tentativa por troca — se a recarga
    // falhar, o kit antigo segue tocando e não martela a cada tick.
    if (auto* unit = activeUnit_.load()) {
        const bool wantRam = ParamRefs::b(refs_.loadAllRam);
        if (unit->loadAllRam == wantRam) {
            modeReloadAttempted_ = -1;
        } else if (!loaderRunning_.load() && !pendingUnit_.load() &&
                   modeReloadAttempted_ != int(wantRam) &&
                   !unit->kitPath.empty()) {
            modeReloadAttempted_ = int(wantRam);
            loadKitInternal(unit->kitPath, unit->slotPieces, false, "",
                            unit->swaps);
        }
    }
    // Debounce de tamanho/pré-delay: regenerar IR a cada tick de knob
    // custaria CPU; 300 ms parado = regenera uma vez.
    const int room = int(ParamRefs::v(refs_.revRoom));
    if (room != currentRoom_) maybeRegenerateIr();
    else if (ParamRefs::v(refs_.revSize) != currentSize_ ||
             ParamRefs::v(refs_.revPredelay) != currentPredelay_) {
        if (++irDebounceTicks_ >= 3) { irDebounceTicks_ = 0; maybeRegenerateIr(); }
    } else irDebounceTicks_ = 0;
    // Latência declarada só com humanização de timing ligada (proposta
    // MOTOR-NOVO §8: desligada ao vivo por padrão).
    const int wantLatency = ParamRefs::b(refs_.humTimingOn)
        ? int(0.012 * sampleRate_.load()) : 0;
    if (getLatencySamples() != wantLatency) setLatencySamples(wantLatency);
}

void OpenDrumsProcessor::triggerAudition(int stripIndex, int velocity) {
    auditionArt_.store(0);
    auditionVelocity_.store(std::clamp(velocity, 1, 127));
    auditionStrip_.store(stripIndex);
}

std::string OpenDrumsProcessor::triggerAuditionArt(
        int stripIndex, int velocity,
        const std::vector<std::string>& articulationCandidates) {
    auto* unit = activeUnit_.load();
    if (!unit || stripIndex < 0 || stripIndex >= od2::kNumStrips) return {};
    const int slotIdx = slotIndexForStrip(*unit, stripIndex);
    if (slotIdx < 0 || !unit->rig.slot(slotIdx).piece) return {};
    const auto& arts = unit->rig.slot(slotIdx).piece->articulations;
    int chosen = arts.empty() ? -1 : 0;
    for (const auto& cand : articulationCandidates) {
        bool hit = false;
        for (int i = 0; i < int(arts.size()); ++i)
            if (arts[std::size_t(i)].id == cand) { chosen = i; hit = true; break; }
        if (hit) break;
    }
    if (chosen < 0) return {};
    auditionArt_.store(chosen);
    auditionVelocity_.store(std::clamp(velocity, 1, 127));
    auditionStrip_.store(stripIndex);
    return arts[std::size_t(chosen)].id;
}

std::map<std::string, std::string> OpenDrumsProcessor::currentSlotPieces() const {
    auto* u = activeUnit_.load();
    return u ? u->slotPieces : std::map<std::string, std::string>{};
}

// ---------- groove player ----------
bool OpenDrumsProcessor::loadGrooveMidi(const std::string& midiPath,
                                        double bpm, int bars,
                                        double beatsPerBar) {
    juce::File file(midiPath);
    if (!file.existsAsFile()) {
        // Caminho de dev/build não existe na máquina do usuário:
        // procura o mesmo .mid nos dados embutidos (humanizados e
        // biblioteca) antes de desistir (bug v0.1.6: play mudo).
        if (auto embedded = od::embeddedDataRoot();
            embedded != juce::File()) {
            const auto name = file.getFileName();
            auto human = embedded.getChildFile("grooves/humanizados")
                             .getChildFile(name);
            if (human.existsAsFile()) {
                file = human;
            } else {
                auto found = embedded.getChildFile("grooves/biblioteca")
                                 .findChildFiles(juce::File::findFiles,
                                                 true, name);
                if (!found.isEmpty()) file = found.getFirst();
            }
        }
    }
    juce::FileInputStream stream(file);
    if (!stream.openedOk()) {
        std::lock_guard<std::mutex> lock(statusMutex_);
        status_ = "Groove nao encontrado: " + file.getFileName();
        return false;
    }
    juce::MidiFile midi;
    if (!midi.readFrom(stream)) return false;
    const int ppq = midi.getTimeFormat() > 0 ? midi.getTimeFormat() : 480;
    auto* data = new GrooveData{};
    data->ppq = ppq;
    double maxTick = 0.0;
    for (int t = 0; t < midi.getNumTracks(); ++t) {
        const auto* track = midi.getTrack(t);
        if (!track) continue;
        for (int i = 0; i < track->getNumEvents(); ++i) {
            const auto& msg = track->getEventPointer(i)->message;
            if (!msg.isNoteOnOrOff()) continue;
            GrooveData::Event e;
            e.tick = msg.getTimeStamp(); // em ticks (timeFormat = ppq)
            e.note = msg.getNoteNumber();
            e.velocity = msg.isNoteOn() ? msg.getVelocity() : 0;
            e.on = msg.isNoteOn() && msg.getVelocity() > 0;
            data->events.push_back(e);
            maxTick = std::max(maxTick, e.tick);
        }
    }
    if (data->events.empty()) { delete data; return false; }
    std::sort(data->events.begin(), data->events.end(),
              [](const GrooveData::Event& a, const GrooveData::Event& b) {
                  return a.tick < b.tick;
              });
    // Compasso real do groove (6/8 e 3/4 = 3 seminimas/compasso):
    // loop em 4/4 ganhava silencio no fim e dessincronizava da DAW.
    const double beats = beatsPerBar > 0.0 ? beatsPerBar : 4.0;
    data->loopTicks = bars > 0 ? double(ppq) * beats * bars
                               : std::ceil(maxTick / (ppq * beats))
                                     * ppq * beats;
    if (data->loopTicks <= 0) data->loopTicks = ppq * beats;
    grooveBpm_.store(bpm > 0 ? bpm : 112.0);
    if (auto* old = grooveData_.exchange(data)) {
        if (auto* trash = grooveGarbage_.exchange(old)) delete trash;
    }
    return true;
}

void OpenDrumsProcessor::setGroovePlaying(bool on) {
    groovePlaying_.store(on);
    if (!on) {
        groovePos01_.store(0.0);
        grooveSynced_.store(false);
    }
}
double OpenDrumsProcessor::groovePosition01() const {
    return groovePos01_.load();
}
double OpenDrumsProcessor::grooveLoopTicks() const {
    auto* g = grooveData_.load();
    return g ? g->loopTicks : 0.0;
}

// ---------- MIDI Learn ----------
void OpenDrumsProcessor::beginMidiLearn(int target) {
    learnTarget_.store(target);
}
int OpenDrumsProcessor::midiCcForTarget(int target) const {
    for (int cc = 0; cc < 128; ++cc)
        if (ccMap_[std::size_t(cc)].load() == target) return cc;
    return -1;
}
void OpenDrumsProcessor::clearMidiLearn() {
    for (auto& c : ccMap_) c.store(-1);
    learnTarget_.store(-1);
}
int OpenDrumsProcessor::takeMidiAction() {
    return pendingMidiAction_.exchange(-1);
}

void OpenDrumsProcessor::handleMidiCc(int cc, int value) {
    if (cc < 0 || cc >= 128) return;
    const int learning = learnTarget_.load();
    if (learning >= 0) {
        for (auto& c : ccMap_)
            if (c.load() == learning) c.store(-1);
        ccMap_[std::size_t(cc)].store(learning);
        learnTarget_.store(-1);
        return; // o CC que ensina não dispara a ação
    }
    const int target = ccMap_[std::size_t(cc)].load();
    if (target < 0) return;
    const float norm = float(value) / 127.0f;
    auto setParam = [&](const std::string& id, float v) {
        if (auto* param = apvts.getParameter(id))
            param->setValueNotifyingHost(param->convertTo0to1(v));
    };
    switch (target) {
        case 0: setParam("rev_return_db", -60.0f + norm * 66.0f); break;
        case 1: setParam(slotParamId(selectedStrip_.load(), "gain_db"),
                         -24.0f + norm * 48.0f); break;
        case 2: setParam(slotParamId(selectedStrip_.load(), "tune_st"),
                         -12.0f + norm * 24.0f); break;
        case 3: setParam("humanize_velocity", norm);
                setParam("humanize_timing", norm);
                setParam("humanize_timing_on", norm > 0.0f ? 1.0f : 0.0f);
                break;
        case 4: grooveSwing_.store(norm * 0.75f); break;
        case 5: grooveBpm_.store(40.0 + norm * 180.0); break;
        case 6: case 7: case 8:
            if (value >= 64) pendingMidiAction_.store(target);
            break;
        default: break;
    }
}

// ---------- render ----------
void OpenDrumsProcessor::processBlock(juce::AudioBuffer<float>& buffer,
                                      juce::MidiBuffer& midi) {
    juce::ScopedNoDenormals noDenormals;
    // Transporte da DAW (1 leitura por bloco, sem alocacao): o
    // groove segue BPM/ppq da DAW enquanto ela toca (GrooveSync.h).
    DawTransport daw;
    if (auto* playHead = getPlayHead()) {
        if (auto pos = playHead->getPosition()) {
            daw.present = true;
            daw.playing = pos->getIsPlaying();
            daw.bpm = pos->getBpm().orFallback(0.0);
            daw.ppqPosition = pos->getPpqPosition().orFallback(0.0);
            if (auto sig = pos->getTimeSignature()) {
                daw.timeSigNumerator = sig->numerator;
                daw.timeSigDenominator = sig->denominator;
            }
        }
    }
    const int total = buffer.getNumSamples();
    for (int start = 0; start < total; start += kChunk)
        renderChunk(buffer, midi, start, std::min(kChunk, total - start),
                    daw);
    midi.clear();
}

void OpenDrumsProcessor::renderChunk(juce::AudioBuffer<float>& buffer,
                                     const juce::MidiBuffer& midi,
                                     int startSample, int n,
                                     const DawTransport& daw) {
    // Troca atômica: pendente vira ativo; ativo vira cauda.
    if (auto* pending = pendingUnit_.load()) {
        bool slotFree = false;
        for (auto* t : tailUnits_) slotFree = slotFree || t == nullptr;
        if (slotFree && pendingUnit_.compare_exchange_strong(pending, nullptr)) {
            if (auto* old = activeUnit_.exchange(pending)) {
                for (auto*& t : tailUnits_) if (!t) { t = old; break; }
            }
        }
    }
    RigUnit* unit = activeUnit_.load();

    // Buffers de voz zerados (32 canais: close L/R x14, oh L/R, room L/R, folga)
    std::fill(voiceBuf_.begin(), voiceBuf_.end(), 0.0f);
    auto chan = [&](int i) { return voiceBuf_.data() + std::size_t(i) * kChunk; };
    od2::VoiceOutputs vout{};
    for (int i = 0; i < od2::kNumStrips; ++i) {
        vout.closeL[i] = chan(2 * i);
        vout.closeR[i] = chan(2 * i + 1);
    }
    vout.overheadL = chan(28); vout.overheadR = chan(29);
    vout.roomL = chan(30);     vout.roomR = chan(31);

    // Parâmetros resolvidos por bloco (sem alocação).
    od2::EngineParams engineParams;
    refs_.readEngine(engineParams);
    MixerParams mixerParams;
    refs_.readMixer(mixerParams);

    if (unit) {
        unit->engine.setParams(engineParams);
        refs_.applySlots(unit->rig);
        // Audição pendente dispara no início do bloco.
        const int audition = auditionStrip_.exchange(-1);
        if (audition >= 0 && audition < od2::kNumStrips) {
            const int slotIdx = slotIndexForStrip(*unit, audition);
            if (slotIdx >= 0 && unit->rig.slot(slotIdx).piece &&
                !unit->rig.slot(slotIdx).piece->articulations.empty()) {
                const int art = std::clamp(
                    auditionArt_.load(), 0,
                    int(unit->rig.slot(slotIdx).piece->articulations.size()) - 1);
                unit->engine.triggerSlot(slotIdx, art,
                                         auditionVelocity_.load(), false);
            }
        }
        // MIDI do bloco -> eventos do núcleo (sample-accurate).
        od2::MidiEvent events[1024];
        int nEvents = 0;
        for (const auto meta : midi) {
            if (nEvents >= 1024) break;
            const int off = meta.samplePosition - startSample;
            if (off < 0 || off >= n) continue;
            const auto msg = meta.getMessage();
            od2::MidiEvent e;
            e.offset = off;
            if (msg.isNoteOn()) {
                e.type = od2::MidiEvent::Type::NoteOn;
                e.data1 = msg.getNoteNumber(); e.data2 = msg.getVelocity();
            } else if (msg.isNoteOff()) {
                e.type = od2::MidiEvent::Type::NoteOff;
                e.data1 = msg.getNoteNumber(); e.data2 = 0;
            } else if (msg.isController()) {
                handleMidiCc(msg.getControllerNumber(),
                             msg.getControllerValue());
                e.type = od2::MidiEvent::Type::ControlChange;
                e.data1 = msg.getControllerNumber(); e.data2 = msg.getControllerValue();
            } else continue;
            events[nEvents++] = e;
        }
        // Groove em loop: DAW tocando manda (BPM + posicao do ppq,
        // sem acumular = sem drift; seek/loop/start refletidos a
        // cada bloco). DAW parada/sem playhead: transporte interno
        // no BPM da tela, como antes.
        if (groovePlaying_.load()) {
            if (auto* groove = grooveData_.load()) {
                const double sr = sampleRate_.load();
                const bool synced = dawSyncActive(daw);
                grooveSynced_.store(synced);
                grooveDawBpm_.store(synced ? daw.bpm : 0.0);
                const double bpm = synced ? daw.bpm : grooveBpm_.load();
                if (synced) {
                    // ppq no inicio deste chunk (bloco pode fatiar).
                    const double ppqHere = daw.ppqPosition +
                        double(startSample) * bpm / 60.0 / sr;
                    grooveTickPos_ = grooveLoopTickFromPpq(
                        ppqHere, groove->ppq, groove->loopTicks);
                }
                const double ticksPerSample =
                    grooveTicksPerSample(bpm, groove->ppq, sr);
                const double swingTicks =
                    grooveSwing_.load() * groove->ppq / 4.0; // fração da semi
                for (int i = 0; i < n && nEvents < 1024; ++i) {
                    double pos = grooveTickPos_ + i * ticksPerSample;
                    const double wrapped = std::fmod(pos, groove->loopTicks);
                    for (const auto& ge : groove->events) {
                        double at = ge.tick;
                        // Swing: semicolcheias ímpares atrasam.
                        const long semi = long(std::llround(at / (groove->ppq / 4.0)));
                        if (semi % 2 == 1) at += swingTicks;
                        const bool due = grooveEventDue(
                            at, wrapped, ticksPerSample, groove->loopTicks);
                        if (!due) continue;
                        od2::MidiEvent e;
                        e.offset = i;
                        e.type = ge.on ? od2::MidiEvent::Type::NoteOn
                                       : od2::MidiEvent::Type::NoteOff;
                        e.data1 = ge.note;
                        e.data2 = ge.on ? std::clamp(int(ge.velocity *
                                            grooveVelScale_.load()), 1, 127) : 0;
                        events[nEvents++] = e;
                        if (nEvents >= 1024) break;
                    }
                }
                grooveTickPos_ = std::fmod(grooveTickPos_ + n * ticksPerSample,
                                           groove->loopTicks);
                groovePos01_.store(grooveTickPos_ / groove->loopTicks);
                std::sort(events, events + nEvents,
                          [](const od2::MidiEvent& a, const od2::MidiEvent& b) {
                              return a.offset < b.offset;
                          });
            }
        }
        unit->engine.render(events, nEvents, vout, n);
    }
    // Caudas: sem eventos novos, vozes terminam naturalmente.
    int voices = unit ? unit->engine.activeVoices() : 0;
    for (auto*& tail : tailUnits_) {
        if (!tail) continue;
        tail->engine.render(nullptr, 0, vout, n);
        voices += tail->engine.activeVoices();
        if (tail->engine.activeVoices() == 0) {
            RigUnit* done = tail;
            RigUnit* expected = nullptr;
            if (garbageUnit_.compare_exchange_strong(expected, done)) tail = nullptr;
            // se o slot de lixo está ocupado, fica p/ o próximo bloco
        }
    }
    activeVoices_.store(voices, std::memory_order_relaxed);

    MixerInputs in{};
    for (int i = 0; i < od2::kNumStrips; ++i) {
        in.closeL[i] = vout.closeL[i];
        in.closeR[i] = vout.closeR[i];
    }
    in.overheadL = vout.overheadL; in.overheadR = vout.overheadR;
    in.roomL = vout.roomL;         in.roomR = vout.roomR;

    const int numOut = std::min(buffer.getNumChannels(), kMaxOutChannels);
    for (int ch = 0; ch < numOut; ++ch)
        outPtrs_[ch] = buffer.getWritePointer(ch) + startSample;
    mixer_.render(in, mixerParams, sendL_.data(), sendR_.data(), outPtrs_, numOut, n);

    // Convolução do send de reverb (+ crossfade de sala ~50 ms).
    if (convSwapPending_.exchange(false)) {
        activeConv_ = 1 - activeConv_;
        reverbBypass_ = reverbBypassPending_.load();
        convFadeTotal_ = std::max(1, int(0.050 * sampleRate_.load()));
        convFadeLeft_ = convFadeTotal_;
    }
    auto convolveInto = [&](juce::dsp::Convolution& conv, float* l, float* r) {
        std::copy(sendL_.begin(), sendL_.begin() + n, l);
        std::copy(sendR_.begin(), sendR_.begin() + n, r);
        float* chans[2] = {l, r};
        juce::dsp::AudioBlock<float> block(chans, 2, std::size_t(n));
        juce::dsp::ProcessContextReplacing<float> ctx(block);
        conv.process(ctx);
    };
    if (reverbBypass_) {
        std::fill(revL_.begin(), revL_.begin() + n, 0.0f);
        std::fill(revR_.begin(), revR_.begin() + n, 0.0f);
    } else {
        convolveInto(convolutions_[activeConv_], revL_.data(), revR_.data());
        if (convFadeLeft_ > 0) {
            convolveInto(convolutions_[1 - activeConv_], revAltL_.data(), revAltR_.data());
            for (int i = 0; i < n && convFadeLeft_ > 0; ++i, --convFadeLeft_) {
                const float t = 1.0f - float(convFadeLeft_) / float(convFadeTotal_);
                revL_[std::size_t(i)] = revAltL_[std::size_t(i)] * (1.0f - t) +
                                        revL_[std::size_t(i)] * t;
                revR_[std::size_t(i)] = revAltR_[std::size_t(i)] * (1.0f - t) +
                                        revR_[std::size_t(i)] * t;
            }
        }
        if (gateActive_) {
            for (int i = 0; i < n; ++i) {
                const float peak = std::max(std::abs(sendL_[std::size_t(i)]),
                                            std::abs(sendR_[std::size_t(i)]));
                const float g = gate_.process(peak);
                revL_[std::size_t(i)] *= g;
                revR_[std::size_t(i)] *= g;
            }
        }
    }
    mixer_.finishBlock(revL_.data(), revR_.data(), outPtrs_, numOut, n);

    // Equilibrio de loudness (Loudness.h): trim <= 0 dB pos-master
    // no par principal, com rampa no chunk p/ nao clicar ao trocar
    // de kit/preset. Desligado nas Settings = ganho 1.
    {
        const float target = ParamRefs::b(refs_.loudnessBalance)
            ? float(std::pow(10.0, loudnessTrimDb_.load() / 20.0))
            : 1.0f;
        if (target != loudnessGainCurrent_ || target != 1.0f) {
            // Rampa de ~5 ms: sem clique e sem deixar o ataque
            // passar no ganho antigo ao trocar de kit/preset.
            const int ramp = std::max(
                1, std::min(n, int(0.005 * sampleRate_.load())));
            const float step = (target - loudnessGainCurrent_) /
                               float(ramp);
            float gain = loudnessGainCurrent_;
            for (int i = 0; i < n; ++i) {
                if (i < ramp) gain += step;
                else gain = target;
                if (numOut > 0 && outPtrs_[0]) outPtrs_[0][i] *= gain;
                if (numOut > 1 && outPtrs_[1]) outPtrs_[1][i] *= gain;
            }
            loudnessGainCurrent_ = target;
        }
    }
}

juce::AudioProcessorEditor* OpenDrumsProcessor::createEditor() {
    return new OpenDrumsPluginEditor(*this);
}

} // namespace odproc

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() {
    return new odproc::OpenDrumsProcessor();
}
