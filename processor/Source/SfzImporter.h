// OpenDrums — importador SFZ do usuário (v1, decisão de Gabriel 28/12/2026).
//
// Converte um kit SFZ de bateria (one-shot por tecla/velocity/round-robin)
// para o pack interno do motor (kit.json + audio/*.flac), sem ffmpeg: leitura
// WAV/AIFF/FLAC/OGG e escrita FLAC pelos formatos do JUCE. É a versão de
// produção do protótipo conversao/importar_sfz.py (mesmo mapeamento GM,
// mesmas regras de camada/round-robin/multi-mic e mesmo relatório honesto
// do que não é representável), com as proteções de produção:
//   - sample/#include fora da pasta escolhida (pasta do .sfz) é bloqueado;
//   - licença/atribuição declaradas pelo usuário são obrigatórias e gravadas
//     no pack como NÃO verificadas (uso local, nada é redistribuído);
//   - conversão em diretório temporário + rename: cancelar/errar não deixa
//     pack pela metade; progresso e cancelamento por callback/job.
// Thread de carga apenas (aloca, lê/escreve arquivo); o render nunca toca
// nisto. Nada do kit importado é executado: só texto SFZ e áudio são lidos.
#pragma once

#include <juce_audio_formats/juce_audio_formats.h>

#include <atomic>
#include <cstdint>
#include <functional>
#include <map>
#include <mutex>
#include <optional>
#include <string>
#include <thread>
#include <vector>

namespace odsfz {

// Remapeamento manual por tecla (assistente de importação): tecla MIDI ->
// slot/articulação quando o GM não resolve ou o usuário quer outra peça.
struct MappingOverride {
    std::string slot;                 // ex.: "splash"
    std::string family;               // vazio = igual ao slot
    int strip = -1;                   // -1 = strip padrão do slot (tabela GM)
    int chokeGroup = 0;
    std::string articulation = "hit";
    std::optional<double> openness;   // hi-hat: 0 fechado .. 1 aberto
};
using MappingOverrides = std::map<int, MappingOverride>;
// Região de faixa larga sem pitch_keycenter: mapeada pela faixa lokey/hikey.
struct RangeMappingOverride {
    int lokey = -1, hikey = -1;
    MappingOverride mapping;
};

// Um stem planejado (uma região SFZ que vira um arquivo FLAC do pack).
struct StemPlan {
    std::string role;          // close | overhead | room | bleed
    std::string sample;        // como escrito no SFZ (relatório/source_files)
    std::string sourcePath;    // caminho absoluto resolvido, dentro da raiz
    double gainDb = 0.0;       // opcode volume (reversível, não baked)
    double pan = 0.0;          // -1..1 (opcode pan/100), aplicado na conversão
    double tuneSemitones = 0.0;// tune/100 + transpose, aplicado na conversão
    std::int64_t offset = 0;   // opcode offset (frames da fonte)
    std::int64_t end = -1;     // opcode end (-1 = até o fim)
    // Sondagem do arquivo-fonte (inspect): p/ estimativa e SR alvo.
    int sourceSampleRate = 0;
    int sourceChannels = 0;
    std::int64_t sourceFrames = 0;
};

struct TakePlan { std::vector<StemPlan> stems; };
struct LayerPlan {
    int velMin = 1, velMax = 127;
    std::vector<TakePlan> takes; // round-robin (take inteiro)
};
struct ArticulationPlan {
    std::string id;
    std::optional<double> openness;
    std::vector<LayerPlan> layers; // cobrem 1..127 sem buraco
};
struct PiecePlan {
    std::string slot, family, label;
    int strip = -1, chokeGroup = 0;
    std::vector<ArticulationPlan> articulations;
};

struct UnmappedRegion {
    std::optional<int> key;    // nullopt = faixa larga sem pitch_keycenter
    std::string sample, lokey, hikey; // como escrito no SFZ
    int lokeyNum = -1, hikeyNum = -1; // resolvidos (nome de nota incluso)
};
struct BlockedRegion {
    std::string sample;
    std::string reason;        // fora da pasta / ausente / ilegível / especial
};

// Plano de importação: o que a tela mostra ANTES de converter.
struct ImportPlan {
    std::string sfzPath;
    std::string rootDir;       // pasta escolhida (sandbox de leitura)
    std::vector<PiecePlan> pieces;
    std::vector<UnmappedRegion> unmapped;
    std::vector<BlockedRegion> blocked;
    std::vector<std::string> warnings;
    std::vector<std::string> ignoredSoundChangingOpcodes;
    std::vector<std::string> unknownOpcodes;
    int regionCount = 0;
    int totalStems = 0;
    int targetSampleRate = 0;  // SR único do pack (ver importSfz)
    std::int64_t estimatedDecodedBytes = 0; // float32 em RAM (aprox.)
    std::int64_t estimatedDiskBytes = 0;    // FLAC 24-bit do pack (aprox.)

    bool hasMappablePieces() const { return !pieces.empty(); }
    int countArticulations() const;
    int countLayers() const;
    int countTakes() const;
};

struct InspectOptions {
    MappingOverrides mapping;
    std::vector<RangeMappingOverride> rangeMapping;
};

// Analisa o SFZ sem converter áudio (sonda só o cabeçalho dos samples).
// Retorna false em erro fatal (arquivo ilegível); plano parcial + errors
// nos demais casos. Regiões não mapeadas/bloqueadas vão no plano, nunca
// são chutadas nem lidas fora da pasta do .sfz.
bool inspectSfz(const std::string& sfzPath, const InspectOptions& options,
                ImportPlan& plan, std::vector<std::string>& errors);

struct ImportOptions {
    std::string name;          // nome do kit (obrigatório)
    std::string license;       // declarada pelo usuário (obrigatória)
    std::string attribution;   // declarada pelo usuário (obrigatória)
    std::string outputDir;     // destino do pack (não pode já existir cheio)
    MappingOverrides mapping;  // usado se o plano for refeito aqui dentro
    std::vector<RangeMappingOverride> rangeMapping;
};

struct ImportResult {
    bool ok = false;
    bool cancelled = false;
    std::string packDir, kitId;
    std::vector<std::string> errors;
    int pieces = 0, articulations = 0, layers = 0, takes = 0, stems = 0;
};

// fraction 0..1 (monotônica), stage = descrição curta p/ a tela.
using ProgressCallback = std::function<void(double fraction, const std::string& stage)>;
// Retornar true pede cancelamento (checado entre stems e na escrita).
using CancelCallback = std::function<bool()>;

// Converte o plano em pack. Síncrono: chamar na thread de carga/job.
// Sample rates mistos são reamostrados p/ um SR único (o mais comum; o
// validador do pack exige SR único e o motor exige SR igual dentro do
// take) e isso é reportado nos warnings do plano/relatório. SR uniforme
// é preservado como está.
ImportResult importSfz(const ImportPlan& plan, const ImportOptions& options,
                       const ProgressCallback& progress = {},
                       const CancelCallback& shouldCancel = {});

// Atalho: inspect + import na mesma chamada (thread de carga).
ImportResult importSfzFile(const std::string& sfzPath, const ImportOptions& options,
                           const ProgressCallback& progress = {},
                           const CancelCallback& shouldCancel = {});

// Job assíncrono com progresso/cancelamento (a UI faz polling ou usa os
// callbacks, que rodam na thread do job — quem chama marshall p/ a
// thread de mensagem se precisar).
class SfzImportJob {
public:
    SfzImportJob() = default;
    ~SfzImportJob();
    SfzImportJob(const SfzImportJob&) = delete;
    SfzImportJob& operator=(const SfzImportJob&) = delete;

    // False se já houver um job rodando.
    bool start(std::string sfzPath, ImportOptions options,
               ProgressCallback progress = {},
               std::function<void(const ImportResult&)> done = {});
    void cancel() { cancel_.store(true); }
    bool isRunning() const { return running_.load(); }
    double progress() const { return progress_.load(); }
    std::string stage() const;
    void join();

private:
    std::thread thread_;
    std::atomic<bool> running_{false}, cancel_{false};
    std::atomic<double> progress_{0.0};
    mutable std::mutex stageMutex_;
    std::string stage_;
};

// Pasta da biblioteca de kits importados do usuário (criada sob demanda
// por quem importa) e destino livre p/ um nome de kit dentro dela.
juce::File importedKitsLibraryDir();
juce::File freePackDirForName(const juce::File& libraryDir, const std::string& kitName);
std::string slugify(const std::string& text, const std::string& fallback = "kit");

namespace detail {
// SHA-256 próprio (manifest.sha256 do pack) — sem depender de módulo extra.
std::string sha256Hex(const void* data, std::size_t size);
} // namespace detail

} // namespace odsfz
