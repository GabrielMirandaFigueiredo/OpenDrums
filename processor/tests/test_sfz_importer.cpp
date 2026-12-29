// Teste do importador SFZ C++ (processor/Source/SfzImporter.*) com kit
// sintético gerado aqui — nenhum sample de terceiros. Prova inspect,
// import (WAV/AIFF/FLAC/OGG -> FLAC, sem ffmpeg), validação estrutural,
// loadPack do motor, bloqueio fora da pasta, cancelamento, licença
// obrigatória, mapeamento manual e o job assíncrono.
// Uso: test_sfz_importer [pasta-base]  (com pasta, mantém o pack p/
// conferir com conversao/validar_pack.py; sem pasta, usa temp e limpa)
#include "SfzImporter.h"

#include "opendrums/pack.hpp"

#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <thread>

namespace fs = std::filesystem;
static int failures = 0, checks = 0;
#define CHECK(cond, msg) do { ++checks; if (!(cond)) { ++failures; \
    std::printf("FALHOU: %s (linha %d)\n", msg, __LINE__); } } while (0)

static constexpr int kSr = 44100;

static bool writeTone(const fs::path& path, std::unique_ptr<juce::AudioFormat> format,
                      double freq, double seconds = 0.25, int channels = 1,
                      float gain = 0.5f) {
    fs::create_directories(path.parent_path());
    const int frames = int(kSr * seconds);
    juce::AudioBuffer<float> buffer(channels, frames);
    for (int i = 0; i < frames; ++i) {
        const float v = gain * float(std::exp(-i / (kSr * 0.06))) *
                        float(std::sin(2.0 * juce::MathConstants<double>::pi *
                                       freq * i / kSr));
        for (int ch = 0; ch < channels; ++ch) buffer.setSample(ch, i, v);
    }
    auto stream = std::make_unique<juce::FileOutputStream>(
        juce::File(path.string()));
    if (!stream->openedOk()) return false;
    std::unique_ptr<juce::OutputStream> base = std::move(stream);
    auto writer = format->createWriterFor(base,
        juce::AudioFormatWriterOptions()
            .withSampleRate(kSr)
            .withNumChannels(channels)
            .withBitsPerSample(16));
    if (!writer) return false;
    return writer->writeFromAudioSampleBuffer(buffer, 0, frames);
}
static bool writeWav(const fs::path& p, double f, double s = 0.25, int ch = 1,
                     float g = 0.5f) {
    return writeTone(p, std::make_unique<juce::WavAudioFormat>(), f, s, ch, g);
}
static std::string readText(const fs::path& p) {
    std::ifstream in(p, std::ios::binary);
    std::ostringstream ss;
    ss << in.rdbuf();
    return ss.str();
}
static const odsfz::PiecePlan* findPiece(const odsfz::ImportPlan& plan,
                                         const std::string& slot) {
    for (auto& p : plan.pieces) if (p.slot == slot) return &p;
    return nullptr;
}

int main(int argc, char** argv) {
    // Sem GUI: só formatos de áudio/File do JUCE (headless).
    const bool keep = argc > 1;
    const fs::path base = keep ? fs::path(argv[1])
        : fs::temp_directory_path() / ("opendrums-sfz-test-" +
              std::to_string(juce::Random::getSystemRandom().nextInt(1 << 30)));
    const fs::path src = base / "kit";
    fs::remove_all(base);
    fs::create_directories(src / "samples");

    // SHA-256 conhecido (manifest do pack depende dele).
    CHECK(odsfz::detail::sha256Hex("abc", 3) ==
          "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
          "sha256 de 'abc'");
    CHECK(odsfz::slugify("Kit Sintético SFZ") == "kit-sintetico-sfz", "slug com acento");

    // Kit sintético: kick multi-mic (WAV+FLAC+AIFF), snare RR + rimshot
    // OGG, hi-hat via #include, crash estéreo, tom lorand/hirand,
    // cowbell com offset, splash com tune, china mono com pan, tambourine
    // via default_path, nota fora do GM, sample fora da pasta e ausente.
    bool wrote = true;
    wrote &= writeWav(src / "kick_close_soft.wav", 60);
    wrote &= writeWav(src / "kick_close_hard.wav", 55);
    wrote &= writeTone(src / "kick_oh_hard.flac",
                       std::make_unique<juce::FlacAudioFormat>(), 55, 0.25, 2, 0.2f);
    wrote &= writeTone(src / "kick_room_hard.aiff",
                       std::make_unique<juce::AiffAudioFormat>(), 55, 0.25, 2, 0.1f);
    wrote &= writeWav(src / "snare_rr1.wav", 220);
    wrote &= writeWav(src / "snare_rr2.wav", 235);
    wrote &= writeTone(src / "snare_rimshot.ogg",
                       std::make_unique<juce::OggVorbisAudioFormat>(), 330);
    wrote &= writeWav(src / "hat_closed.wav", 8000, 0.08, 1, 0.3f);
    wrote &= writeWav(src / "hat_open.wav", 7000, 0.6, 1, 0.3f);
    wrote &= writeWav(src / "crash.wav", 5000, 0.8, 2, 0.3f);
    wrote &= writeWav(src / "tom_a.wav", 140);
    wrote &= writeWav(src / "tom_b.wav", 150);
    wrote &= writeWav(src / "cowbell.wav", 800);
    wrote &= writeWav(src / "splash.wav", 6000);
    wrote &= writeWav(src / "china.wav", 4500);
    wrote &= writeWav(src / "samples" / "tamb hit.wav", 900);
    wrote &= writeWav(src / "mystery.wav", 440);
    wrote &= writeWav(src / "mystery2.wav", 460);
    wrote &= writeWav(base / "outside.wav", 440); // fora da pasta escolhida
    CHECK(wrote, "samples sinteticos escritos (wav/aiff/flac/ogg)");

    std::ofstream(src / "hats.sfz") <<
        "<group> key=42\n<region> sample=hat_closed.wav\n"
        "<group> key=46\n<region> sample=hat_open.wav\n";
    std::ofstream(src / "kit.sfz") << R"SFZ(
#define $VEL 100
<control> default_path=
<global> ampeg_release=0.5 foo_opcode=3
<group> key=36
<region> sample=kick_close_soft.wav lovel=1 hivel=64
<region> sample=kick_close_hard.wav lovel=65 hivel=127 volume=-2
<region> sample=kick_oh_hard.flac lovel=65 hivel=127
<region> sample=kick_room_hard.aiff lovel=65 hivel=127
<group> key=38 seq_length=2
<region> sample=snare_rr1.wav lovel=20 hivel=$VEL seq_position=1
<region> sample=snare_rr2.wav lovel=20 hivel=$VEL seq_position=2
<group> key=40
<region> sample=snare_rimshot.ogg
<group> key=49
<region> sample=crash.wav pan=10
<group> key=50
<region> sample=tom_a.wav lorand=0 hirand=0.5
<region> sample=tom_b.wav lorand=0.5 hirand=1
<group> key=56
<region> sample=cowbell.wav offset=4410
<group> key=55
<region> sample=splash.wav tune=1200
<group> key=e3
<region> sample=china.wav pan=-100
<group> key=54 default_path=samples/
<region> sample=tamb hit.wav
<group> key=60
<region> sample=mystery.wav
<group> key=51
<region> sample=../outside.wav
<group> key=57
<region> sample=nao_existe.wav
<group> lokey=72 hikey=84
<region> sample=mystery2.wav
#include "../evil.sfz"
#include "hats.sfz"
)SFZ";
    std::ofstream(base / "evil.sfz") <<
        "<group> key=36\n<region> sample=outside.wav\n";
    const std::string sfzPath = (src / "kit.sfz").string();

    // ---- inspect ----
    odsfz::ImportPlan plan;
    std::vector<std::string> errors;
    CHECK(odsfz::inspectSfz(sfzPath, {}, plan, errors), "inspect ok");
    CHECK(plan.pieces.size() == 9, "9 pecas detectadas");
    CHECK(plan.countArticulations() == 11, "11 articulacoes");
    CHECK(plan.countLayers() == 12, "12 camadas");
    CHECK(plan.countTakes() == 14, "14 takes");
    CHECK(plan.totalStems == 16, "16 stems");
    CHECK(plan.targetSampleRate == kSr, "SR alvo preservado");
    CHECK(plan.estimatedDecodedBytes > 0, "estimativa de RAM");
    CHECK(plan.unmapped.size() == 2 && plan.unmapped[0].key == 60 &&
          !plan.unmapped[1].key && plan.unmapped[1].lokeyNum == 72 &&
          plan.unmapped[1].hikeyNum == 84,
          "nota 60 e faixa larga fora do GM reportadas, nao chutadas");
    CHECK(plan.blocked.size() == 3, "3 bloqueios (sample fora, ausente, include fora)");
    bool blockedOutside = false, blockedMissing = false, blockedInclude = false;
    for (auto& b : plan.blocked) {
        blockedOutside |= b.reason.find("fora da pasta") != std::string::npos;
        blockedMissing |= b.reason.find("nao encontrado") != std::string::npos;
        blockedInclude |= b.reason.find("include fora") != std::string::npos;
    }
    CHECK(blockedOutside, "sample fora da pasta bloqueado");
    CHECK(blockedMissing, "sample ausente reportado");
    CHECK(blockedInclude, "include fora da pasta bloqueado");
    CHECK(std::find(plan.ignoredSoundChangingOpcodes.begin(),
                    plan.ignoredSoundChangingOpcodes.end(),
                    "ampeg_release") != plan.ignoredSoundChangingOpcodes.end(),
          "ampeg_release reportado como ignorado");
    CHECK(std::find(plan.unknownOpcodes.begin(), plan.unknownOpcodes.end(),
                    "foo_opcode") != plan.unknownOpcodes.end(),
          "opcode desconhecido reportado");
    bool holeWarned = false, randWarned = false;
    for (auto& w : plan.warnings) {
        holeWarned |= w.find("buraco de velocity") != std::string::npos;
        randWarned |= w.find("lorand/hirand") != std::string::npos;
    }
    CHECK(holeWarned, "buraco de velocity reportado");
    CHECK(randWarned, "lorand/hirand reportado");
    const auto* kick = findPiece(plan, "kick");
    CHECK(kick && kick->articulations[0].layers.size() == 2, "kick com 2 camadas");
    if (kick) {
        const auto& hard = kick->articulations[0].layers[1].takes[0].stems;
        std::set<std::string> roles;
        for (auto& s : hard) roles.insert(s.role);
        CHECK(roles == std::set<std::string>({"close", "overhead", "room"}),
              "multi-mic close+overhead+room");
    }
    const auto* snare = findPiece(plan, "snare");
    CHECK(snare && snare->articulations.size() == 2, "snare hit+rimshot");
    if (snare) {
        const auto& hit = snare->articulations[0];
        CHECK(hit.layers[0].velMin == 1 && hit.layers[0].velMax == 127,
              "camada da caixa estendida p/ 1-127");
        CHECK(hit.layers[0].takes.size() == 2, "round-robin seq_position");
    }
    const auto* tom = findPiece(plan, "tom1");
    CHECK(tom && tom->articulations[0].layers[0].takes.size() == 2,
          "lorand/hirand virou 2 takes RR");

    // ---- import ----
    const fs::path packDir = base / "pack";
    odsfz::ImportOptions options;
    options.name = "Kit Sintético SFZ";
    options.license = "CC0-1.0 (sintetico, gerado no teste)";
    options.attribution = "Kit sintetico do teste do OpenDrums";
    options.outputDir = packDir.string();
    double lastProgress = -1.0;
    bool monotonic = true;
    auto result = odsfz::importSfz(plan, options,
        [&](double fraction, const std::string&) {
            monotonic &= fraction >= lastProgress;
            lastProgress = fraction;
        });
    for (auto& e : result.errors) std::printf("import erro: %s\n", e.c_str());
    CHECK(result.ok, "import ok");
    CHECK(monotonic && lastProgress == 1.0, "progresso monotonico ate 1.0");
    CHECK(result.kitId == "kit-sintetico-sfz", "kit id slug");
    CHECK(fs::is_regular_file(packDir / "kit.json"), "kit.json gerado");
    CHECK(fs::is_regular_file(packDir / "manifest.sha256"), "manifest gerado");
    const std::string license = readText(packDir / "LICENSE.txt");
    CHECK(license.find("não verificada") != std::string::npos &&
          license.find("declarada pelo usuário") != std::string::npos,
          "licenca gravada como declarada e nao verificada");
    CHECK(readText(packDir / "NOTICE.txt").find(options.attribution) !=
          std::string::npos, "atribuicao no NOTICE");

    od2::Json kit;
    std::string jsonErr;
    CHECK(od2::parseJson(readText(packDir / "kit.json"), kit, jsonErr),
          "kit.json parseia");
    const od2::Json* counts = kit.find("counts");
    CHECK(counts && counts->getNumber("pieces") == 9 &&
          counts->getNumber("stems") == 16, "counts no kit.json");
    const od2::Json* source = kit.find("source");
    CHECK(source && source->getBool("license_declared_by_user") &&
          !source->getBool("license_verified", true),
          "source marca licenca declarada/nao verificada");
    // gain_db do volume, frames de offset/tune, canais do pan mono.
    bool gainOk = false, cowFrames = false, splashFrames = false, chinaStereo = false;
    if (const auto* pieces = kit.getArray("pieces"))
        for (const auto& p : *pieces)
            if (const auto* arts = p.getArray("articulations"))
                for (const auto& a : *arts)
                    if (const auto* layers = a.getArray("layers"))
                        for (const auto& l : *layers)
                            if (const auto* takes = l.getArray("takes"))
                                for (const auto& t : *takes)
                                    if (const auto* stems = t.getArray("stems"))
                                        for (const auto& s : *stems) {
                                            const std::string file = s.getString("file");
                                            if (file.find("kick-hit-v065") != std::string::npos &&
                                                s.getString("role") == "close")
                                                gainOk = s.getNumber("gain_db") == -2.0;
                                            if (p.getString("id") == "cowbell")
                                                cowFrames = s.getNumber("frames") == 6615;
                                            if (p.getString("id") == "splash")
                                                splashFrames =
                                                    std::abs(s.getNumber("frames") - 5513) <= 1;
                                            if (p.getString("id") == "china")
                                                chinaStereo = s.getNumber("channels") == 2;
                                        }
    CHECK(gainOk, "volume virou gain_db -2 (nao baked)");
    CHECK(cowFrames, "offset aplicado (11025-4410=6615 frames)");
    CHECK(splashFrames, "tune +1200 cents encurtou p/ metade");
    CHECK(chinaStereo, "pan em mono virou estereo");

    // ---- motor carrega o pack importado ----
    od2::Kit loaded;
    od2::PackReport report;
    std::vector<std::string> loadErrors;
    const bool loadOk = od2::loadPack(packDir.string(), loaded, report, loadErrors);
    for (auto& e : loadErrors) std::printf("loadPack erro: %s\n", e.c_str());
    CHECK(loadOk, "loadPack aceita o pack importado");
    CHECK(od2::validateKit(loaded).empty(), "validateKit sem erros");
    CHECK(report.pieces == 9 && report.takes == 14 && report.stems == 16,
          "contagens do motor conferem");
    CHECK(report.sampleRates == std::set<int>({kSr}), "SR unico no pack");

    // ---- cancelamento nao deixa pack pela metade ----
    std::atomic<bool> cancel{false};
    auto cancelOptions = options;
    cancelOptions.outputDir = (base / "pack-cancel").string();
    auto cancelled = odsfz::importSfzFile(sfzPath, cancelOptions,
        [&](double fraction, const std::string&) {
            if (fraction > 0.0) cancel.store(true);
        },
        [&] { return cancel.load(); });
    CHECK(!cancelled.ok && cancelled.cancelled, "cancelamento reportado");
    CHECK(!fs::exists(base / "pack-cancel"), "pack cancelado nao publicado");
    bool tmpLeft = false;
    for (const auto& e : fs::directory_iterator(base))
        tmpLeft |= e.path().filename().string().find("tmp-importing") !=
                   std::string::npos;
    CHECK(!tmpLeft, "temporario de importacao limpo");

    // ---- licenca/atribuicao obrigatorias ----
    auto noLicense = options;
    noLicense.license.clear();
    noLicense.outputDir = (base / "pack-sem-licenca").string();
    auto refused = odsfz::importSfzFile(sfzPath, noLicense);
    CHECK(!refused.ok && !fs::exists(base / "pack-sem-licenca"),
          "sem licenca declarada nao importa");

    // ---- mapeamento manual da nota fora do GM ----
    odsfz::InspectOptions mapped;
    mapped.mapping[60] = {"ride", "cymbal", 9, 4, "hit", std::nullopt};
    mapped.rangeMapping.push_back(
        {72, 84, {"cowbell", "perc", 12, 0, "hit", std::nullopt}});
    odsfz::ImportPlan mappedPlan;
    CHECK(odsfz::inspectSfz(sfzPath, mapped, mappedPlan, errors), "inspect mapeado");
    CHECK(mappedPlan.unmapped.empty() && findPiece(mappedPlan, "ride") != nullptr,
          "mapeamento manual resolve nota 60 e faixa 72-84");

    // ---- SR misto reamostrado p/ SR unico do pack ----
    {
        const fs::path mixSrc = base / "kit-sr-misto";
        fs::create_directories(mixSrc);
        // kick 48 kHz (escrito a mao: writeTone usa kSr) via buffer direto
        juce::AudioBuffer<float> buf48(1, 12000);
        for (int i = 0; i < 12000; ++i)
            buf48.setSample(0, i, 0.4f * float(std::sin(2.0 * 3.14159265 * 60 * i / 48000)));
        auto stream = std::make_unique<juce::FileOutputStream>(
            juce::File((mixSrc / "kick48.wav").string()));
        std::unique_ptr<juce::OutputStream> baseStream = std::move(stream);
        juce::WavAudioFormat wav;
        auto writer = wav.createWriterFor(baseStream,
            juce::AudioFormatWriterOptions().withSampleRate(48000)
                .withNumChannels(1).withBitsPerSample(16));
        CHECK(writer && writer->writeFromAudioSampleBuffer(buf48, 0, 12000),
              "sample 48k escrito");
        writer.reset();
        writeWav(mixSrc / "snare44.wav", 220);
        std::ofstream(mixSrc / "mix.sfz") <<
            "<group> key=36\n<region> sample=kick48.wav\n"
            "<group> key=38\n<region> sample=snare44.wav\n";
        auto mixOptions = options;
        mixOptions.outputDir = (base / "pack-sr-misto").string();
        auto mixed = odsfz::importSfzFile((mixSrc / "mix.sfz").string(), mixOptions);
        CHECK(mixed.ok, "import com SR misto ok");
        od2::Kit mixKit; od2::PackReport mixReport;
        std::vector<std::string> mixErrors;
        CHECK(od2::loadPack(mixOptions.outputDir, mixKit, mixReport, mixErrors) &&
              mixReport.sampleRates.size() == 1,
              "pack de SR misto sai com SR unico e carrega");
    }

    // ---- job assincrono ----
    odsfz::SfzImportJob job;
    std::atomic<bool> doneCalled{false};
    odsfz::ImportResult jobResult;
    auto jobOptions = options;
    jobOptions.outputDir = (base / "pack-async").string();
    CHECK(job.start(sfzPath, jobOptions, {},
                    [&](const odsfz::ImportResult& r) {
                        jobResult = r;
                        doneCalled.store(true);
                    }),
          "job assincrono iniciou");
    for (int i = 0; i < 600 && !doneCalled.load(); ++i)
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
    job.join();
    CHECK(doneCalled.load() && jobResult.ok, "job assincrono concluiu");
    CHECK(job.progress() == 1.0, "progresso do job em 1.0");
    CHECK(fs::is_regular_file(base / "pack-async" / "kit.json"),
          "pack do job publicado");

    std::printf("pack importado em %s\n", packDir.string().c_str());
    std::printf("%s: %d checagens, %d falhas\n",
                failures ? "TESTE IMPORTADOR SFZ FALHOU" : "TESTE IMPORTADOR SFZ OK",
                checks, failures);
    if (!keep) fs::remove_all(base);
    return failures ? 1 : 0;
}
