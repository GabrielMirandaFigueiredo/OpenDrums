// Testes do streaming com preload do ataque (decisão Gabriel 28/12/2026:
// Bleed C + streaming). Pack sintético do motor; nenhum sample do clone.
// Uso: test_streaming [dir_do_pack] [dir_testdata]
#include "opendrums/player.hpp"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>

static int failures = 0, checks = 0;
#define CHECK(cond, msg) do { ++checks; \
    if (!(cond)) { std::printf("FALHOU: %s (%s:%d)\n", msg, __FILE__, __LINE__); ++failures; } \
    else std::printf("ok: %s\n", msg); } while (0)

using namespace od2;
namespace fs = std::filesystem;

struct Buffers {
    static constexpr int N = 8192;
    float closeL[kNumStrips][N]{}, closeR[kNumStrips][N]{};
    float ohL[N]{}, ohR[N]{}, roomL[N]{}, roomR[N]{};
    VoiceOutputs outputs() {
        VoiceOutputs o{};
        for (int i = 0; i < kNumStrips; ++i) { o.closeL[i] = closeL[i]; o.closeR[i] = closeR[i]; }
        o.overheadL = ohL; o.overheadR = ohR; o.roomL = roomL; o.roomR = roomR;
        return o;
    }
    void clear() { std::memset(this, 0, sizeof(*this)); }
    bool equals(const Buffers& other, int n) const {
        for (int i = 0; i < kNumStrips; ++i)
            if (std::memcmp(closeL[i], other.closeL[i], sizeof(float) * std::size_t(n)) ||
                std::memcmp(closeR[i], other.closeR[i], sizeof(float) * std::size_t(n)))
                return false;
        return !std::memcmp(ohL, other.ohL, sizeof(float) * std::size_t(n)) &&
               !std::memcmp(ohR, other.ohR, sizeof(float) * std::size_t(n)) &&
               !std::memcmp(roomL, other.roomL, sizeof(float) * std::size_t(n)) &&
               !std::memcmp(roomR, other.roomR, sizeof(float) * std::size_t(n));
    }
    float peak(int n) const {
        float p = 0;
        for (int i = 0; i < kNumStrips; ++i)
            for (int s = 0; s < n; ++s)
                p = std::max(p, std::abs(closeL[i][s]));
        return p;
    }
};

static Rig makeRig(Kit&& kit) {
    Rig rig; std::string err;
    if (!rig.build(std::move(kit), err)) std::printf("Rig falhou: %s\n", err.c_str());
    return rig;
}

int main(int argc, char** argv) {
    const std::string packDir = argc > 1 ? argv[1] : "testdata/synthetic-kit";
    const std::string testdata = argc > 2 ? argv[2] : "testdata";

    // --- FLAC prefixo: amostras idênticas às da carga completa ---
    {
        std::ifstream f(testdata + "/flac-known-stereo16.flac", std::ios::binary);
        std::vector<std::uint8_t> bytes((std::istreambuf_iterator<char>(f)),
                                        std::istreambuf_iterator<char>());
        FlacAudio full; std::string err;
        CHECK(decodeFlac(bytes, full, err), "prefixo: carga completa de referencia");
        // prefixo cortado no meio: NeedMore, nao erro nem audio errado
        std::vector<std::uint8_t> cut(bytes.begin(), bytes.begin() + 200);
        FlacPrefix prefix;
        CHECK(decodeFlacUntil(cut, false, 1000, prefix, err) == FlacStatus::NeedMore,
              "prefixo cortado = NeedMore");
        CHECK(decodeFlacUntil(bytes, true, 1000, prefix, err) == FlacStatus::Ok &&
                  prefix.framesDecoded >= 1000,
              "prefixo decodifica ate o alvo");
        bool same = true;
        for (int ch = 0; ch < 2 && same; ++ch)
            for (std::int64_t i = 0; i < prefix.framesDecoded; ++i)
                if (prefix.channel[std::size_t(ch)][std::size_t(i)] !=
                    full.channel[std::size_t(ch)][std::size_t(i)])
                    same = false;
        CHECK(same, "prefixo sample-exato vs carga completa (lossless)");
        CHECK(prefix.streamStartFrame <= 1000 &&
                  prefix.streamStartOffset < bytes.size(),
              "fronteira do preload enderecavel p/ retomar a cauda");
    }

    // --- carga streaming vs RAM completa ---
    Kit fullKit, streamKit;
    PackReport fullRep, streamRep;
    std::vector<std::string> errs;
    LoadOptions ramOpts; ramOpts.loadAllRam = true;
    CHECK(loadPack(packDir, fullKit, fullRep, errs, {}, ramOpts),
          "carga completa (loadAllRam) ok");
    CHECK(!fullKit.streamer && fullRep.streamedStems == 0 &&
              fullRep.decodedBytes == fullRep.fullDecodedBytes,
          "loadAllRam: tudo residente, sem streamer");
    LoadOptions streamOpts;
    streamOpts.loadAllRam = false;
    streamOpts.preloadMs = 10.0; // preload curto: forca cauda em todo stem
    streamOpts.streamCacheBytes = 256u << 20; // sem eviccao neste bloco
    CHECK(loadPack(packDir, streamKit, streamRep, errs, {}, streamOpts),
          "carga streaming ok");
    for (auto& e : errs) std::printf("  erro: %s\n", e.c_str());
    CHECK(streamRep.streaming && streamRep.streamedStems > 0,
          "streaming: stems com cauda fora da RAM");
    CHECK(streamRep.fullDecodedBytes == fullRep.fullDecodedBytes,
          "streaming: total full confere com a carga completa");
    CHECK(streamRep.decodedBytes * 4 < streamRep.fullDecodedBytes,
          "streaming: residente (preload) muito menor que o total");
    std::printf("  residente %.2f MB de %.2f MB (%d stems streamados, %d fallback)\n",
                double(streamRep.decodedBytes) / 1048576.0,
                double(streamRep.fullDecodedBytes) / 1048576.0,
                streamRep.streamedStems, streamRep.fallbackStems);

    // --- cauda sample-exata depois de decodificar tudo ---
    {
        requestAllStreaming(streamKit);
        CHECK(waitStreamingIdle(streamKit, 30000), "streaming: fila drena");
        std::int64_t mismatches = 0, compared = 0;
        for (std::size_t p = 0; p < streamKit.pieces.size(); ++p)
            for (std::size_t a = 0; a < streamKit.pieces[p].articulations.size(); ++a)
                for (std::size_t l = 0; l < streamKit.pieces[p].articulations[a].layers.size(); ++l)
                    for (std::size_t t = 0; t < streamKit.pieces[p].articulations[a].layers[l].roundRobin.size(); ++t) {
                        const auto& sTake = streamKit.pieces[p].articulations[a].layers[l].roundRobin[t];
                        const auto& fTake = fullKit.pieces[p].articulations[a].layers[l].roundRobin[t];
                        for (std::size_t s = 0; s < sTake.stems.size(); ++s) {
                            const MicStem& ss = sTake.stems[s];
                            const MicStem& fstem = fTake.stems[s];
                            for (std::int64_t i = 0; i < std::int64_t(ss.frames()); ++i) {
                                ++compared;
                                if (ss.sample(0, i) != fstem.sample(0, i)) ++mismatches;
                                if (ss.isStereo() && ss.sample(1, i) != fstem.sample(1, i))
                                    ++mismatches;
                            }
                        }
                    }
        std::printf("  comparadas %lld amostras, %lld divergencias\n",
                    (long long)compared, (long long)mismatches);
        CHECK(compared > 1000000 && mismatches == 0,
              "cauda streamada sample-exata vs RAM (FLAC lossless)");
        CHECK(streamKit.streamStats->streamErrors.load() == 0,
              "streaming sem erros de decode");
    }

    // --- ataque sem latencia + render da cauda identico ao RAM ---
    {
        Kit sKit, fKit; PackReport r1, r2; std::vector<std::string> e1, e2;
        loadPack(packDir, sKit, r1, e1, {}, streamOpts);
        loadPack(packDir, fKit, r2, e2, {}, ramOpts);
        Rig sRig = makeRig(std::move(sKit));
        Rig fRig = makeRig(std::move(fKit));
        DrumEngine sEng, fEng;
        sEng.prepare(48000, &sRig);
        fEng.prepare(48000, &fRig);
        const int kick = sRig.slotIndex("kick");
        CHECK(kick >= 0, "slot kick existe no pack sintetico");
        sEng.triggerSlot(kick, 0, 110, false);
        fEng.triggerSlot(kick, 0, 110, false);
        Buffers sb, fb;
        // Primeiro bloco IMEDIATO, sem esperar worker: so preload.
        sb.clear(); fb.clear();
        sEng.render(nullptr, 0, sb.outputs(), 256);
        fEng.render(nullptr, 0, fb.outputs(), 256);
        CHECK(sb.peak(256) > 0.0f, "ataque toca no primeiro bloco (latencia zero)");
        CHECK(sb.equals(fb, 256), "ataque identico ao RAM (preload)");
        bool tailSame = true;
        for (int block = 0; block < 40; ++block) {
            waitStreamingIdle(sRig.kitMutable(), 30000);
            sb.clear(); fb.clear();
            sEng.render(nullptr, 0, sb.outputs(), 4096);
            fEng.render(nullptr, 0, fb.outputs(), 4096);
            if (!sb.equals(fb, 4096)) tailSame = false;
        }
        CHECK(tailSame, "render da cauda identico ao RAM bloco a bloco");
        CHECK(sRig.streamStats()->underrunStemBlocks.load() == 0,
              "sem underrun com worker acompanhando");
    }

    // --- cache limitado: eviccao LRU + coleta por epoca ---
    {
        Kit kit; PackReport rep; std::vector<std::string> e;
        LoadOptions opts = streamOpts;
        opts.streamCacheBytes = 256u << 10; // 256 KiB: forca eviccao
        CHECK(loadPack(packDir, kit, rep, e, {}, opts), "carga p/ teste de cache");
        requestAllStreaming(kit);
        CHECK(waitStreamingIdle(kit, 30000), "cache: fila drena");
        auto stats = kit.streamStats;
        std::printf("  cache %lld bytes (orcamento %zu), evictados %llu chunks\n",
                    (long long)stats->cachedBytes.load(), opts.streamCacheBytes,
                    (unsigned long long)stats->chunksEvicted.load());
        CHECK(stats->cachedBytes.load() <= std::int64_t(opts.streamCacheBytes),
              "cache respeita o orcamento apos eviccao");
        CHECK(stats->chunksEvicted.load() > 0, "eviccao LRU aconteceu");
        // Avanca a epoca de render e coleta os aposentados.
        stats->renderEpoch.fetch_add(10);
        streamerOf(kit)->collectRetired();
        CHECK(stats->retiredBytes.load() == 0,
              "chunks aposentados liberados apos a epoca segura");
    }

    // --- fallback: STREAMINFO sem total = stem inteiro em RAM ---
    {
        const fs::path tmp = fs::temp_directory_path() / "opendrums-test-streaming-pack";
        std::error_code ec;
        fs::remove_all(tmp, ec);
        fs::copy(packDir, tmp, fs::copy_options::recursive, ec);
        CHECK(!ec, "copia do pack p/ teste de fallback");
        // Zera o total de frames do primeiro FLAC (STREAMINFO bytes 13..17
        // do bloco, offset 21..25 do arquivo).
        fs::path firstFlac;
        for (auto& entry : fs::directory_iterator(tmp / "audio"))
            if (entry.path().extension() == ".flac") { firstFlac = entry.path(); break; }
        {
            std::fstream f(firstFlac, std::ios::binary | std::ios::in | std::ios::out);
            f.seekp(21);
            char b = 0;
            f.seekg(21); f.read(&b, 1);
            b = char(b & 0xF0);
            f.seekp(21); f.write(&b, 1);
            const char zeros[4] = {};
            f.write(zeros, 4);
        }
        Kit kit; PackReport rep; std::vector<std::string> e;
        const bool ok = loadPack(tmp.string(), kit, rep, e, {}, streamOpts);
        CHECK(ok, "pack com STREAMINFO sem total carrega (fallback)");
        CHECK(rep.fallbackStems >= 1, "fallback p/ RAM contado no relatorio");
        fs::remove_all(tmp, ec);
    }

    // --- fallback seguro: cauda ilegivel = silencio + erro, sem crash ---
    {
        auto stats = std::make_shared<StreamStats>();
        auto streamer = std::make_shared<Streamer>(1u << 20, stats);
        MicStem stem;
        stem.kind = MicKind::Close;
        stem.channels = 1;
        stem.totalFrames = 100000;
        stem.left.assign(100, 0.5f); // preload
        stem.stream = std::make_shared<StreamSource>(
            "/nonexistent/opendrums-cauda.flac", 1, 48000, 24, 100000, 100,
            0, 0, stats);
        streamer->registerSource(stem.stream);
        streamer->start(1);
        Take take; take.sampleRate = 48000; take.stems = {stem};
        VoiceEngine ve; ve.prepare(48000); ve.setStreamStats(stats);
        const float micGain[4] = {1, 1, 1, 1};
        ve.noteOn(take, 0, 0, 1.0f, 0.0f, 0.0f, micGain);
        Buffers buf; buf.clear();
        ve.render(buf.outputs(), 512); // passa do preload p/ a cauda ausente
        streamer->waitIdle(5000);
        CHECK(buf.peak(100) > 0.0f, "ataque (preload) toca mesmo sem cauda");
        float tailPeak = 0;
        for (int i = 200; i < 512; ++i)
            tailPeak = std::max(tailPeak, std::abs(buf.closeL[0][i]));
        CHECK(tailPeak == 0.0f, "cauda ilegivel = silencio (fallback seguro)");
        CHECK(stats->streamErrors.load() >= 1, "erro de cauda contado");
        streamer->stop();
    }

    if (failures)
        std::printf("\n%d FALHAS em %d verificacoes\n", failures, checks);
    else
        std::printf("\nTODOS OS TESTES PASSARAM (%d verificacoes)\n", checks);
    return failures ? 1 : 0;
}
