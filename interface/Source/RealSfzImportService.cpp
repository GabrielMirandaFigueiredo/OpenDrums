#include "RealSfzImportService.h"
#include "Glass.h" // U() p/ UTF-8

#include "../../processor/Source/SfzImporter.h"

#include <atomic>
#include <map>
#include <set>
#include <thread>

namespace od::sfz
{
namespace
{
juce::String slotLabel(const std::string& slot)
{
    static const std::map<std::string, const char*> labels = {
        {"kick", "Bumbo"}, {"snare", "Caixa"}, {"tom1", "Tom 1"},
        {"tom2", "Tom 2"}, {"tom3", "Surdo 1"}, {"floor", "Surdo 2"},
        {"hihat", "Chimbal"}, {"crash1", "Crash 1"}, {"crash2", "Crash 2"},
        {"ride", "Ride"}, {"splash", "Splash"}, {"china", "China"},
        {"cowbell", "Cowbell"}, {"tambourine", "Tambourine"}};
    auto it = labels.find(slot);
    return it != labels.end() ? U(it->second) : juce::String(slot);
}
std::string familyForSlot(const std::string& slot)
{
    if (slot == "tom1" || slot == "tom2" || slot == "tom3" || slot == "floor")
        return "tom";
    if (slot == "crash1" || slot == "crash2" || slot == "ride" ||
        slot == "splash" || slot == "china")
        return "cymbal";
    if (slot == "cowbell" || slot == "tambourine")
        return "perc";
    return slot; // kick, snare, hihat
}
int chokeForSlot(const std::string& slot)
{
    if (slot == "hihat") return 1;
    if (slot == "crash1") return 2;
    if (slot == "crash2") return 3;
    if (slot == "ride") return 4;
    if (slot == "china") return 5;
    if (slot == "splash") return 6;
    return 0;
}
std::optional<double> opennessFor(const std::string& slot,
                                  const std::string& articulation)
{
    if (slot != "hihat") return std::nullopt;
    if (articulation == "closed" || articulation == "pedal") return 0.0;
    if (articulation == "semi-open") return 0.5;
    if (articulation == "open") return 1.0;
    return std::nullopt;
}

ImportPlan toUiPlan(const odsfz::ImportPlan& plan, juce::File sourceFile)
{
    ImportPlan ui;
    ui.sourceFile = sourceFile;
    ui.suggestedName = sourceFile.getFileNameWithoutExtension();
    ui.regionCount = plan.regionCount;
    ui.estimatedDiskBytes = plan.estimatedDiskBytes;
    ui.estimatedRamBytes = plan.estimatedDecodedBytes;
    for (const auto& piece : plan.pieces)
    {
        PlanPiece p;
        p.slot = piece.slot;
        p.label = slotLabel(piece.slot);
        p.strip = piece.strip;
        for (const auto& art : piece.articulations)
        {
            PlanArticulation a;
            a.id = art.id;
            a.layers = (int) art.layers.size();
            a.openness = art.openness ? (float) *art.openness : -1.0f;
            std::set<std::string> mics;
            for (const auto& layer : art.layers)
                for (const auto& take : layer.takes)
                {
                    ++a.takes;
                    a.stems += (int) take.stems.size();
                    for (const auto& stem : take.stems) mics.insert(stem.role);
                }
            for (const auto& mic : mics) a.mics.add(mic);
            p.articulations.push_back(std::move(a));
        }
        ui.pieces.push_back(std::move(p));
    }
    for (const auto& u : plan.unmapped)
        ui.unmapped.push_back({u.key ? *u.key : -1, u.lokeyNum, u.hikeyNum,
                               juce::String::fromUTF8(u.sample.c_str())});
    for (const auto& op : plan.ignoredSoundChangingOpcodes)
        ui.ignoredSoundChanging.add(op);
    for (const auto& op : plan.unknownOpcodes)
        ui.unknownOpcodes.add(op);
    for (const auto& w : plan.warnings)
        ui.warnings.add(juce::String::fromUTF8(w.c_str()));
    for (const auto& b : plan.blocked)
        ui.warnings.add(U("Bloqueado: ") +
                        juce::String::fromUTF8(b.sample.c_str()) + " — " +
                        juce::String::fromUTF8(b.reason.c_str()));
    return ui;
}

juce::int64 dirBytes(juce::File dir)
{
    juce::int64 bytes = 0;
    for (auto& f : dir.findChildFiles(juce::File::findFiles, true))
        bytes += f.getSize();
    return bytes;
}

// Lê um pack da biblioteca (kit.json) p/ a lista "Meus kits".
bool readPackInfo(juce::File packDir, ImportedKitInfo& kit)
{
    auto kitJson = packDir.getChildFile("kit.json");
    if (!kitJson.existsAsFile()) return false;
    kit.id = packDir.getFileName();
    kit.name = packDir.getFileName();
    kit.packDir = packDir;
    kit.diskBytes = dirBytes(packDir);
    auto parsed = juce::JSON::parse(kitJson.loadFileAsString());
    auto* obj = parsed.getDynamicObject();
    if (obj == nullptr) return true;
    if (obj->hasProperty("name")) kit.name = obj->getProperty("name").toString();
    if (obj->hasProperty("id")) kit.id = obj->getProperty("id").toString();
    if (auto* source = obj->getProperty("source").getDynamicObject())
    {
        kit.licence = source->getProperty("license_spdx").toString();
        kit.attribution = source->getProperty("attribution").toString();
        kit.sourceSfz = source->getProperty("name").toString();
    }
    // RAM estimada: frames × canais × float32 de todos os stems.
    juce::int64 ram = 0;
    if (auto* pieces = obj->getProperty("pieces").getArray())
        for (auto& pieceVar : *pieces)
            if (auto* piece = pieceVar.getDynamicObject())
                if (auto* arts = piece->getProperty("articulations").getArray())
                    for (auto& artVar : *arts)
                        if (auto* art = artVar.getDynamicObject())
                            if (auto* layers = art->getProperty("layers").getArray())
                                for (auto& layerVar : *layers)
                                    if (auto* layer = layerVar.getDynamicObject())
                                        if (auto* takes = layer->getProperty("takes").getArray())
                                            for (auto& takeVar : *takes)
                                                if (auto* take = takeVar.getDynamicObject())
                                                    if (auto* stems = take->getProperty("stems").getArray())
                                                        for (auto& stemVar : *stems)
                                                            if (auto* stem = stemVar.getDynamicObject())
                                                                ram += (juce::int64) stem->getProperty("frames") *
                                                                       (juce::int64) stem->getProperty("channels") * 4;
    kit.ramBytesEstimate = ram;
    return true;
}
} // namespace

struct RealSfzImportService::Impl
{
    odsfz::SfzImportJob job;
    std::thread analyseThread;
    ~Impl()
    {
        job.cancel();
        job.join();
        if (analyseThread.joinable()) analyseThread.join();
    }
};

RealSfzImportService::RealSfzImportService(juce::File libraryDirectory)
    : impl(std::make_unique<Impl>()), dir(libraryDirectory)
{
    if (dir == juce::File())
        dir = odsfz::importedKitsLibraryDir();
}
RealSfzImportService::~RealSfzImportService() = default;

void RealSfzImportService::analyse(
    juce::File sfzFile, std::function<void(ImportPlan, juce::String)> onDone)
{
    if (impl->analyseThread.joinable()) impl->analyseThread.join();
    impl->analyseThread = std::thread([sfzFile, onDone] {
        odsfz::ImportPlan plan;
        std::vector<std::string> errors;
        odsfz::inspectSfz(sfzFile.getFullPathName().toStdString(), {}, plan, errors);
        auto uiPlan = toUiPlan(plan, sfzFile);
        juce::String error = errors.empty()
            ? juce::String()
            : juce::String::fromUTF8(errors.front().c_str());
        juce::MessageManager::callAsync(
            [onDone, uiPlan = std::move(uiPlan), error] { onDone(uiPlan, error); });
    });
}

void RealSfzImportService::convert(
    ImportRequest request, std::function<void(float, juce::String)> onProgress,
    std::function<void(ImportedKitInfo, juce::String)> onDone)
{
    const auto missing = missingRequiredFields(request.name, request.licence,
                                               request.attribution);
    if (!missing.isEmpty())
    {
        onDone({}, U("Faltam campos obrigatórios: ") + missing.joinIntoString(", "));
        return;
    }
    dir.createDirectory();
    odsfz::ImportOptions options;
    options.name = request.name.toStdString();
    options.license = request.licence.toStdString();
    options.attribution = request.attribution.toStdString();
    options.outputDir = odsfz::freePackDirForName(dir, options.name)
                            .getFullPathName().toStdString();
    for (const auto& m : request.mappings)
    {
        if (m.slot.isEmpty()) continue; // usuário escolheu ignorar
        odsfz::MappingOverride override;
        override.slot = m.slot.toStdString();
        override.family = familyForSlot(override.slot);
        override.strip = -1; // slotChoices manda (10–13 incl.); -1 = padrão
        for (const auto& choice : slotChoices)
            if (override.slot == choice.slot) override.strip = choice.strip;
        override.chokeGroup = chokeForSlot(override.slot);
        override.articulation = m.articulation.toStdString();
        override.openness = opennessFor(override.slot, override.articulation);
        if (m.key >= 0)
            options.mapping[m.key] = override;
        else
            options.rangeMapping.push_back({m.lokey, m.hikey, override});
    }
    const juce::String sourceSfz = request.plan.sourceFile.getFullPathName();
    const bool started = impl->job.start(
        sourceSfz.toStdString(), std::move(options),
        [onProgress](double fraction, const std::string& stage) {
            if (!onProgress) return;
            juce::MessageManager::callAsync([onProgress, fraction, stage] {
                onProgress((float) fraction,
                           juce::String::fromUTF8(stage.c_str()));
            });
        },
        [this, onDone, request](const odsfz::ImportResult& result) {
            ImportedKitInfo kit;
            juce::String error;
            if (result.ok)
            {
                readPackInfo(juce::File(result.packDir), kit);
                kit.licence = request.licence;
                kit.attribution = request.attribution;
                kit.sourceSfz = request.plan.sourceFile.getFullPathName();
            }
            else
            {
                error = result.cancelled
                    ? U("Conversão cancelada — nenhum kit foi gravado.")
                    : (result.errors.empty()
                           ? U("Falha ao importar o SFZ.")
                           : juce::String::fromUTF8(result.errors.front().c_str()));
            }
            juce::MessageManager::callAsync(
                [onDone, kit, error] { onDone(kit, error); });
        });
    if (!started)
        onDone({}, U("Já há uma conversão de SFZ em andamento."));
}

void RealSfzImportService::cancelConversion() { impl->job.cancel(); }

std::vector<ImportedKitInfo> RealSfzImportService::listImported()
{
    std::vector<ImportedKitInfo> kits;
    if (dir.isDirectory())
        for (auto& sub : dir.findChildFiles(juce::File::findDirectories, false))
        {
            ImportedKitInfo kit;
            if (readPackInfo(sub, kit)) kits.push_back(std::move(kit));
        }
    std::sort(kits.begin(), kits.end(),
              [](const ImportedKitInfo& a, const ImportedKitInfo& b) {
                  return a.name.compareIgnoreCase(b.name) < 0;
              });
    return kits;
}

bool RealSfzImportService::removeImported(const juce::String& id,
                                          juce::String& errorOut)
{
    for (auto& kit : listImported())
        if (kit.id == id && kit.packDir != juce::File())
        {
            // Só apaga dentro da pasta da biblioteca, nunca fora dela.
            if (kit.packDir.getParentDirectory() != dir)
            {
                errorOut = U("Pack fora da pasta da biblioteca — não removido.");
                return false;
            }
            if (kit.packDir.deleteRecursively()) return true;
            errorOut = U("Não foi possível apagar a pasta do pack.");
            return false;
        }
    errorOut = U("Kit importado não encontrado.");
    return false;
}
} // namespace od::sfz
