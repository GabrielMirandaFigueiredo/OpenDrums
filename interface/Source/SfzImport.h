#pragma once
#include <juce_gui_basics/juce_gui_basics.h>

// Importação de kit SFZ do usuário (decisão de Gabriel, 28/12/2026:
// entra na v1). Este header é o CONTRATO entre a interface (Vera) e o
// importador C++ (Ciro): a UI não parseia SFZ nem converte áudio — ela
// pede um plano, deixa o usuário resolver o que o GM não resolveu e
// acompanha a conversão. Os campos espelham o plano do protótipo
// testado (conversao/importar_sfz.py: plan() -> pieces/unmapped/
// warnings/ignored_sound_changing/unknown_opcodes/region_count), para
// o importador de produção preencher as mesmas estruturas.
//
// Fluxo: analyse(arquivo) -> ImportPlan (sem converter nada)
//        usuário edita mapeamento/nome/licença -> ImportRequest
//        convert(request) -> progresso + ImportedKitInfo (pack pronto)
//        listImported()/removeImported() -> biblioteca "Meus kits"
// Callbacks sempre na message thread. Conversão roda fora da UI
// (thread de carga do importador) com progresso e cancelamento.

namespace od::sfz
{
// ------------------------------------------------------------- plano
struct PlanArticulation
{
    juce::String id;                 // "hit", "rimshot", "bell", "open"…
    int layers = 0;                  // camadas de velocity (cobrem 1–127)
    int takes = 0;                   // round-robins somados das camadas
    int stems = 0;                   // arquivos de áudio (mic × take)
    juce::StringArray mics;          // "close"/"overhead"/"room"/"bleed"
    float openness = -1.0f;          // chimbal: 0 fechado … 1 aberto (CC4)
};

struct PlanPiece
{
    juce::String slot;               // "kick", "snare", "hihat", "crash1"…
    juce::String label;              // nome p/ tela ("Bumbo", "Caixa"…)
    int strip = -1;                  // strip do mixer (-1 = sem strip fixo)
    std::vector<PlanArticulation> articulations;
    int layers() const { int n = 0; for (auto& a : articulations) n += a.layers; return n; }
    int takes()  const { int n = 0; for (auto& a : articulations) n += a.takes;  return n; }
    int stems()  const { int n = 0; for (auto& a : articulations) n += a.stems;  return n; }
};

// Região que o mapa GM não resolveu (tecla fora do GM ou faixa larga
// sem pitch_keycenter): a UI agrupa por tecla e o usuário aponta o
// slot/articulação — nunca se chuta mapeamento.
struct UnmappedRegion
{
    int key = -1;                    // tecla MIDI; -1 = faixa sem centro
    int lokey = -1, hikey = -1;
    juce::String sample;             // caminho como escrito no SFZ
};

struct ImportPlan
{
    juce::File sourceFile;
    juce::String suggestedName;      // do nome do arquivo/pasta
    int regionCount = 0;
    std::vector<PlanPiece> pieces;   // detectadas via GM
    std::vector<UnmappedRegion> unmapped;
    juce::StringArray ignoredSoundChanging; // ampeg_*, filtro, LFO… (alto)
    juce::StringArray unknownOpcodes;       // desconhecidos (baixo)
    juce::StringArray warnings;             // buraco de velocity, SR misto…
    juce::int64 estimatedDiskBytes = 0;     // pack FLAC resultante
    juce::int64 estimatedRamBytes = 0;      // PCM decodificado em RAM

    int totalArticulations() const
    { int n = 0; for (auto& p : pieces) n += (int) p.articulations.size(); return n; }
    int totalLayers() const { int n = 0; for (auto& p : pieces) n += p.layers(); return n; }
    int totalTakes()  const { int n = 0; for (auto& p : pieces) n += p.takes();  return n; }
    int totalStems()  const { int n = 0; for (auto& p : pieces) n += p.stems();  return n; }
};

// Não mapeadas agrupadas por tecla (uma linha editável por tecla).
struct UnmappedGroup
{
    int key = -1, lokey = -1, hikey = -1, regionCount = 0;
    juce::String exampleSample;
};
std::vector<UnmappedGroup> groupUnmapped(const ImportPlan&);

// Slots que o usuário pode apontar no passo 2 (mesma família/strip do
// mapa GM do motor: kStripIds em motor/include/opendrums/engine.hpp —
// splash/china/cowbell/tambourine são as strips 10–13, sem posição na
// cena, mas com strip própria no mixer — ver IMPORTAR-SFZ.md §2).
struct SlotChoice { const char* slot; const char* label; int strip; };
inline const SlotChoice slotChoices[] = {
    { "kick", "Bumbo", 0 }, { "snare", "Caixa", 1 },
    { "tom1", "Tom 1", 2 }, { "tom2", "Tom 2", 3 },
    { "tom3", "Surdo 1", 4 }, { "floor", "Surdo 2", 5 },
    { "hihat", "Chimbal", 6 }, { "crash1", "Crash 1", 7 },
    { "crash2", "Crash 2", 8 }, { "ride", "Ride", 9 },
    { "splash", "Splash", 10 }, { "china", "China", 11 },
    { "cowbell", "Cowbell", 12 }, { "tambourine", "Tambourine", 13 },
};
inline constexpr int numSlotChoices = 14;
// Articulações oferecidas no passo 2 (o importador valida por família).
inline const char* articulationChoices[] = {
    "hit", "rimshot", "sidestick", "bell", "edge", "choke",
    "closed", "semi-open", "open", "pedal", "brush", "mallet",
};
inline constexpr int numArticulationChoices = 12;

// ------------------------------------------------------------ pedido
struct MappingChoice
{
    int key = -1;                    // tecla (ou -1 p/ faixa: usa lokey)
    int lokey = -1, hikey = -1;
    juce::String slot;               // vazio = ignorar estas regiões
    juce::String articulation = "hit";
};

struct ImportRequest
{
    ImportPlan plan;
    juce::String name;
    juce::String licence;            // obrigatória (declarada, não verificada)
    juce::String attribution;        // obrigatória
    std::vector<MappingChoice> mappings;  // só onde o GM não resolveu
};

// Campos obrigatórios do passo 2; devolve os que faltam (p/ tela/teste).
juce::StringArray missingRequiredFields(const juce::String& name,
                                        const juce::String& licence,
                                        const juce::String& attribution);

// -------------------------------------------------------- biblioteca
struct ImportedKitInfo
{
    juce::String id;                 // slug estável (preset guarda id+hash)
    juce::String name;
    juce::File packDir;              // pasta do pack na biblioteca
    juce::int64 diskBytes = 0;
    juce::int64 ramBytesEstimate = 0;
    juce::String licence, attribution, sourceSfz;
};

juce::String formatBytes(juce::int64 bytes);

// ----------------------------------------------------------- serviço
// Implementação de produção: RealSfzImportService (importador C++ em
// processor/Source/SfzImporter.*, conversão JUCE fora da UI). A UI só
// conhece esta interface; não há plano de exemplo em produção.
class SfzImportService
{
public:
    virtual ~SfzImportService() = default;

    // Analisa sem converter. onDone(plano, erro): erro vazio = sucesso.
    virtual void analyse(juce::File sfzFile,
        std::function<void(ImportPlan, juce::String)> onDone) = 0;

    // Converte p/ pack na biblioteca. onProgress(0..1, etapa);
    // onDone(kit, erro). Cancelável via cancelConversion().
    virtual void convert(ImportRequest request,
        std::function<void(float, juce::String)> onProgress,
        std::function<void(ImportedKitInfo, juce::String)> onDone) = 0;
    virtual void cancelConversion() = 0;

    virtual std::vector<ImportedKitInfo> listImported() = 0;
    // Remove o pack da biblioteca (só dentro de libraryDir()).
    virtual bool removeImported(const juce::String& id,
                                juce::String& errorOut) = 0;
    virtual juce::File libraryDir() const = 0;
};

} // namespace od::sfz
