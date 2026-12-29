// Medição real do streaming: RAM residente (preload) vs total, tempo de
// carga e RSS do processo, em kit pesado. Uso:
//   measure_streaming <packDir> [preloadMs] [--ram] [--play]
// --play: dispara peças em tempo real por ~4 s (sleep por bloco) e
// reporta underruns/erros/cache — simula o uso na DAW, não render offline.
#include "opendrums/player.hpp"

#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <thread>

using namespace od2;

static long rssKb(const char* field) {
    std::ifstream f("/proc/self/status");
    std::string line;
    while (std::getline(f, line))
        if (line.rfind(field, 0) == 0) {
            long kb = 0;
            std::sscanf(line.c_str() + std::strlen(field), "%ld", &kb);
            return kb;
        }
    return -1;
}

int main(int argc, char** argv) {
    std::setvbuf(stdout, nullptr, _IOLBF, 0);
    if (argc < 2) {
        std::printf("uso: measure_streaming <packDir> [preloadMs] [--ram] [--play]\n");
        return 2;
    }
    const std::string packDir = argv[1];
    LoadOptions options;
    options.loadAllRam = false;
    bool play = false;
    for (int i = 2; i < argc; ++i) {
        if (!std::strcmp(argv[i], "--ram")) options.loadAllRam = true;
        else if (!std::strcmp(argv[i], "--play")) play = true;
        else options.preloadMs = std::atof(argv[i]);
    }
    const long rssBefore = rssKb("VmRSS:");
    Kit kit;
    PackReport report;
    std::vector<std::string> errors;
    const auto t0 = std::chrono::steady_clock::now();
    const bool ok = loadPack(packDir, kit, report, errors, {}, options);
    const auto t1 = std::chrono::steady_clock::now();
    if (!ok) {
        for (std::size_t i = 0; i < errors.size() && i < 20; ++i)
            std::printf("erro: %s\n", errors[i].c_str());
        if (errors.size() > 20)
            std::printf("... e mais %zu erros\n", errors.size() - 20);
        // Mesmo com erro, o relatorio mede o que carregou.
        std::printf("residente=%.1f MB total-RAM=%.1f MB stems=%d "
                    "streamados=%d fallback=%d\n",
                    double(report.decodedBytes) / 1e6,
                    double(report.fullDecodedBytes) / 1e6, report.stems,
                    report.streamedStems, report.fallbackStems);
        return 1;
    }
    const double loadMs =
        std::chrono::duration<double, std::milli>(t1 - t0).count();
    std::printf("kit %s (%s) modo=%s preload=%.0fms\n", kit.name.c_str(),
                kit.id.c_str(), report.streaming ? "streaming" : "RAM",
                report.preloadMs);
    std::printf("pecas=%d takes=%d stems=%d streamados=%d fallback=%d\n",
                report.pieces, report.takes, report.stems,
                report.streamedStems, report.fallbackStems);
    std::printf("residente=%.1f MB  total-RAM=%.1f MB  razao=%.1f%%\n",
                double(report.decodedBytes) / 1e6,
                double(report.fullDecodedBytes) / 1e6,
                100.0 * double(report.decodedBytes) /
                    double(std::max<std::size_t>(1, report.fullDecodedBytes)));
    std::printf("carga=%.0f ms  RSS antes=%.0f MB depois=%.0f MB pico=%.0f MB\n",
                loadMs, rssBefore / 1024.0, rssKb("VmRSS:") / 1024.0,
                rssKb("VmHWM:") / 1024.0);

    if (play) {
        Rig rig;
        std::string err;
        if (!rig.build(std::move(kit), err)) {
            std::printf("Rig falhou: %s\n", err.c_str());
            return 1;
        }
        DrumEngine engine;
        engine.prepare(48000, &rig);
        static float closeL[kNumStrips][512], closeR[kNumStrips][512];
        static float ohL[512], ohR[512], roomL[512], roomR[512];
        VoiceOutputs out{};
        for (int i = 0; i < kNumStrips; ++i) {
            out.closeL[i] = closeL[i]; out.closeR[i] = closeR[i];
        }
        out.overheadL = ohL; out.overheadR = ohR;
        out.roomL = roomL; out.roomR = roomR;
        const char* groove[] = {"kick", "snare", "hihat", "crash1",
                                "kick", "snare", "ride", "floor"};
        const auto playStart = std::chrono::steady_clock::now();
        int step = 0;
        for (int block = 0; block < 375; ++block) { // ~4 s a 512/48k
            if (block % 24 == 0) { // golpe a cada ~256 ms
                const int slot = rig.slotIndex(groove[step++ % 8]);
                if (slot >= 0 && rig.slot(slot).piece &&
                    !rig.slot(slot).piece->articulations.empty())
                    engine.triggerSlot(slot, 0, 110, false);
            }
            for (int i = 0; i < kNumStrips; ++i) {
                std::memset(closeL[i], 0, sizeof(closeL[i]));
                std::memset(closeR[i], 0, sizeof(closeR[i]));
            }
            std::memset(ohL, 0, sizeof(ohL)); std::memset(ohR, 0, sizeof(ohR));
            std::memset(roomL, 0, sizeof(roomL)); std::memset(roomR, 0, sizeof(roomR));
            engine.render(nullptr, 0, out, 512);
            const auto target = playStart + std::chrono::microseconds(
                                               std::int64_t(block + 1) * 512 *
                                               1000000 / 48000);
            std::this_thread::sleep_until(target);
        }
        auto stats = rig.streamStats();
        if (stats) {
            std::printf("play 4s tempo-real: vozes=%d underruns=%llu erros=%llu "
                        "chunks=%llu cache=%.1f MB RSS=%.0f MB pico=%.0f MB\n",
                        engine.activeVoices(),
                        (unsigned long long)stats->underrunStemBlocks.load(),
                        (unsigned long long)stats->streamErrors.load(),
                        (unsigned long long)stats->chunksDecoded.load(),
                        double(stats->cachedBytes.load()) / 1e6,
                        rssKb("VmRSS:") / 1024.0, rssKb("VmHWM:") / 1024.0);
        }
    }
    return 0;
}
