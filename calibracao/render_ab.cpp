// OpenDrums — render A/B da calibração de ganhos (CALIBRACAO-GANHOS.md).
// Mesma levada (CSV de eventos), dois renders pelo motor real:
//   antes  = ganhos do pack zerados, mics unity (11 mics somando),
//            curva antiga (exp 0,8, floor de camada 0,55)
//   depois = gain_db do pack (peça/articulação/stem), curva nova
//            (exp 0,35, floor 0,82), micGain unity, faders/master unity
// Saída: WAV float32 estéreo 44,1 kHz (sem trim; medição no Python).
// Uso: render_ab <pack_dir> <eventos.csv> <antes.wav> <depois.wav> [segundos]
// eventos.csv: tempo_s,peca,articulacao,velocity_midi
// Compilar: g++ -std=c++17 -O2 -Wall -Wextra -I../motor/include
//             render_ab.cpp -o /tmp/render_ab
#include "opendrums/player.hpp"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

using namespace od2;

struct Ev { double t; std::string piece, art; int vel; };

static bool writeWavFloat(const char* path, const std::vector<float>& l,
                          const std::vector<float>& r, int sr) {
    std::FILE* f = std::fopen(path, "wb");
    if (!f) return false;
    const std::uint32_t n = std::uint32_t(l.size());
    auto u32 = [&](std::uint32_t v) { std::fwrite(&v, 4, 1, f); };
    auto u16 = [&](std::uint16_t v) { std::fwrite(&v, 2, 1, f); };
    std::fwrite("RIFF", 1, 4, f); u32(36 + n * 8); std::fwrite("WAVEfmt ", 1, 8, f);
    u32(16); u16(3); u16(2); u32(std::uint32_t(sr)); u32(std::uint32_t(sr) * 8);
    u16(8); u16(32); std::fwrite("data", 1, 4, f); u32(n * 8);
    for (std::uint32_t i = 0; i < n; ++i) {
        std::fwrite(&l[i], 4, 1, f);
        std::fwrite(&r[i], 4, 1, f);
    }
    std::fclose(f);
    return true;
}

static const std::map<std::string, float> kPans = {
    {"kick", 0.0f}, {"snare", -0.08f}, {"tom1", -0.25f}, {"floor1", 0.15f},
    {"floor2", 0.30f}, {"hihat", -0.35f}, {"crash1", 0.35f},
    {"crash2", -0.35f}, {"ride", 0.30f}};

static bool render(Rig& rig, const std::vector<Ev>& evs,
                   bool calibrated, double totalSec, const char* outPath) {
    // slot/art por peça
    std::map<std::string, std::pair<int, std::map<std::string, int>>> index;
    for (int i = 0; i < rig.slotCount(); ++i) {
        const Slot& slot = rig.slot(i);
        if (!slot.piece) continue;
        auto& entry = index[slot.piece->id];
        entry.first = i;
        for (int a = 0; a < int(slot.piece->articulations.size()); ++a)
            entry.second[slot.piece->articulations[std::size_t(a)].id] = a;
        auto pan = kPans.find(slot.piece->id);
        rig.runtime(i).pan = pan == kPans.end() ? 0.0f : pan->second;
    }
    constexpr double kSr = 44100.0;
    DrumEngine eng; eng.prepare(kSr, &rig);
    EngineParams p;
    p.humanizeVelocity = 0.0f; p.humanizeTiming = 0.0f; // levada já humanizada
    if (!calibrated) { p.velocityCurveExp = 0.8f; p.layerFloorGain = 0.55f; }
    eng.setParams(p); eng.resetSeeds(20261228);

    const int total = int(totalSec * kSr);
    std::vector<float> mixL(std::size_t(total), 0.0f), mixR(std::size_t(total), 0.0f);
    constexpr int kBlock = 512;
    std::vector<float> closeL[kNumStrips], closeR[kNumStrips];
    for (int i = 0; i < kNumStrips; ++i) {
        closeL[i].assign(kBlock, 0.0f); closeR[i].assign(kBlock, 0.0f);
    }
    std::vector<float> ohL(kBlock), ohR(kBlock), roomL(kBlock), roomR(kBlock);
    std::size_t nextEv = 0;
    for (int pos = 0; pos < total;) {
        while (nextEv < evs.size() && int(evs[nextEv].t * kSr) <= pos) {
            const Ev& e = evs[nextEv++];
            auto it = index.find(e.piece);
            if (it == index.end() || !it->second.second.count(e.art)) {
                std::fprintf(stderr, "evento sem slot/art: %s/%s\n", e.piece.c_str(), e.art.c_str());
                return false;
            }
            eng.triggerSlot(it->second.first, it->second.second[e.art], e.vel, false);
        }
        int chunk = std::min(kBlock, total - pos);
        if (nextEv < evs.size())
            chunk = std::min(chunk, int(evs[nextEv].t * kSr) - pos);
        if (chunk <= 0) continue;
        for (int i = 0; i < kNumStrips; ++i) {
            std::memset(closeL[i].data(), 0, sizeof(float) * std::size_t(chunk));
            std::memset(closeR[i].data(), 0, sizeof(float) * std::size_t(chunk));
        }
        std::memset(ohL.data(), 0, sizeof(float) * std::size_t(chunk));
        std::memset(ohR.data(), 0, sizeof(float) * std::size_t(chunk));
        std::memset(roomL.data(), 0, sizeof(float) * std::size_t(chunk));
        std::memset(roomR.data(), 0, sizeof(float) * std::size_t(chunk));
        VoiceOutputs out{};
        for (int i = 0; i < kNumStrips; ++i) { out.closeL[i] = closeL[i].data(); out.closeR[i] = closeR[i].data(); }
        out.overheadL = ohL.data(); out.overheadR = ohR.data();
        out.roomL = roomL.data(); out.roomR = roomR.data();
        eng.render(nullptr, 0, out, chunk);
        for (int i = 0; i < chunk; ++i) {
            float l = ohL[std::size_t(i)] + roomL[std::size_t(i)];
            float r = ohR[std::size_t(i)] + roomR[std::size_t(i)];
            for (int s = 0; s < kNumStrips; ++s) { l += closeL[s][std::size_t(i)]; r += closeR[s][std::size_t(i)]; }
            mixL[std::size_t(pos + i)] = l;
            mixR[std::size_t(pos + i)] = r;
        }
        pos += chunk;
    }
    double pk = 0, ss = 0;
    for (int i = 0; i < total; ++i) {
        pk = std::max({pk, double(std::abs(mixL[std::size_t(i)])), double(std::abs(mixR[std::size_t(i)]))});
        ss += double(mixL[std::size_t(i)]) * mixL[std::size_t(i)] + double(mixR[std::size_t(i)]) * mixR[std::size_t(i)];
    }
    std::printf("%s: pico %.2f dBFS RMS %.2f dBFS -> %s\n", calibrated ? "depois" : "antes ",
                20 * std::log10(pk), 10 * std::log10(ss / (2.0 * total)), outPath);
    return writeWavFloat(outPath, mixL, mixR, int(kSr));
}

int main(int argc, char** argv) {
    if (argc < 5) { std::fprintf(stderr, "uso: render_ab <pack> <eventos.csv> <antes.wav> <depois.wav> [seg]\n"); return 2; }
    std::vector<Ev> evs;
    std::ifstream in(argv[2]);
    std::string line;
    double lastT = 0;
    while (std::getline(in, line)) {
        if (line.empty() || line[0] == '#') continue;
        std::stringstream ss(line);
        std::string t, piece, art, vel;
        std::getline(ss, t, ','); std::getline(ss, piece, ',');
        std::getline(ss, art, ','); std::getline(ss, vel, ',');
        evs.push_back({std::stod(t), piece, art, std::stoi(vel)});
        lastT = std::max(lastT, evs.back().t);
    }
    const double totalSec = argc > 5 ? std::stod(argv[5]) : lastT + 4.0;
    Kit kit; PackReport rep; std::vector<std::string> errs;
    if (!loadPack(argv[1], kit, rep, errs)) {
        for (auto& e : errs) std::fprintf(stderr, "erro: %s\n", e.c_str());
        return 1;
    }
    std::fprintf(stderr, "pack %s: %d takes %d stems %.0f MB\n", kit.id.c_str(),
                 rep.takes, rep.stems, double(rep.decodedBytes) / 1048576.0);
    Rig rig; std::string err;
    if (!rig.build(std::move(kit), err)) { std::fprintf(stderr, "rig: %s\n", err.c_str()); return 1; }
    if (!render(rig, evs, true, totalSec, argv[4])) return 1;   // depois (calibrado)
    rig.zeroCalibrationGains();                                 // antes (unity)
    if (!render(rig, evs, false, totalSec, argv[3])) return 1;
    return 0;
}
