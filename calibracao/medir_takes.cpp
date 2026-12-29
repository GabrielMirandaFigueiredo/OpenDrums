// OpenDrums — medição p/ calibração de ganhos (CALIBRACAO-GANHOS.md).
// Carrega um pack (ou subset) pelo loader do motor e, para cada
// peça/articulação/camada/take, soma os stems como o motor soma
// (close/bleed com pan da peça na strip, overhead/room estéreo nos buses)
// e imprime CSV: pico, RMS total, RMS de ataque (100/300 ms).
// Uso: medir_takes <pack_dir> <unity|proposta|pack>
//   unity    = todos os ganhos 0 dB (antes: os 11 mics somando)
//   proposta = gain_db do pack + mapa de mic proposto (OH/room -5,
//              bleed -18, kick-back -3, snare-bottom -5)
//   pack     = só gain_db do pack (depois da calibração aplicada)
// Compilar: g++ -std=c++17 -O2 -Wall -Wextra -I../motor/include
//             medir_takes.cpp -o /tmp/medir_takes
#include "opendrums/pack.hpp"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <map>
#include <string>
#include <vector>

using namespace od2;

static double panOf(const std::string& piece) {
    static const std::map<std::string, double> pans = {
        {"kick", 0.0}, {"snare", -0.08}, {"tom1", -0.25}, {"floor1", 0.15},
        {"floor2", 0.30}, {"hihat", -0.35}, {"crash1", 0.35},
        {"crash2", -0.35}, {"ride", 0.30}};
    auto it = pans.find(piece);
    return it == pans.end() ? 0.0 : it->second;
}

static double micDb(const MicStem& s, const std::string& mode) {
    if (mode != "proposta") return 0.0;
    switch (s.kind) {
        case MicKind::Overhead: return -5.0;
        case MicKind::Room: return -5.0;
        case MicKind::Bleed: return -18.0;
        case MicKind::Close:
            if (s.name == "kick-back") return -3.0;
            if (s.name == "snare-bottom") return -5.0;
            return 0.0;
    }
    return 0.0;
}

int main(int argc, char** argv) {
    if (argc != 3) { std::fprintf(stderr, "uso: medir_takes <pack> <unity|proposta|pack>\n"); return 2; }
    const std::string mode = argv[2];
    Kit kit; PackReport rep; std::vector<std::string> errs;
    if (!loadPack(argv[1], kit, rep, errs)) {
        for (auto& e : errs) std::fprintf(stderr, "erro: %s\n", e.c_str());
        return 1;
    }
    std::fprintf(stderr, "pack %s: %d pecas %d takes %d stems %.0f MB\n", kit.id.c_str(),
                 rep.pieces, rep.takes, rep.stems, double(rep.decodedBytes) / 1048576.0);
    std::printf("piece,art,vel_min,vel_max,take,peak_db,rms_db,rms100_db,rms300_db,dur_s\n");
    std::vector<float> L, R;
    for (const auto& piece : kit.pieces) {
        const StereoGain pg = panGains(float(panOf(piece.id)));
        for (const auto& art : piece.articulations) {
            for (const auto& layer : art.layers) {
                int ti = 0;
                for (const auto& take : layer.roundRobin) {
                    const std::size_t n = take.frames();
                    L.assign(n, 0.0f); R.assign(n, 0.0f);
                    for (const auto& stem : take.stems) {
                        const double g = std::pow(10.0, (mode == "unity" ? 0.0
                            : stem.gainDb + micDb(stem, mode)) / 20.0);
                        const bool bus = stem.kind == MicKind::Overhead || stem.kind == MicKind::Room;
                        const double gl = g * (bus ? 1.0 : pg.l);
                        const double gr = g * (bus ? 1.0 : pg.r);
                        for (std::size_t i = 0; i < n && i < stem.left.size(); ++i) {
                            L[i] += float(stem.left[i] * gl);
                            R[i] += float((stem.isStereo() ? stem.right[i] : stem.left[i]) * gr);
                        }
                    }
                    auto stats = [&](std::size_t m) {
                        double pk = 0, ss = 0;
                        for (std::size_t i = 0; i < m; ++i) {
                            pk = std::max({pk, double(std::abs(L[i])), double(std::abs(R[i]))});
                            ss += double(L[i]) * L[i] + double(R[i]) * R[i];
                        }
                        return std::pair<double, double>{pk, std::sqrt(ss / (2.0 * double(m)))};
                    };
                    const std::size_t sr = std::size_t(take.sampleRate);
                    auto all = stats(n);
                    auto a100 = stats(std::min(n, sr / 10));
                    auto a300 = stats(std::min(n, sr * 3 / 10));
                    auto db = [](double x) { return 20.0 * std::log10(std::max(x, 1e-9)); };
                    std::printf("%s,%s,%d,%d,%d,%.2f,%.2f,%.2f,%.2f,%.2f\n",
                                piece.id.c_str(), art.id.c_str(), layer.velMin, layer.velMax, ti++,
                                db(all.first), db(all.second), db(a100.second), db(a300.second),
                                double(n) / take.sampleRate);
                }
            }
        }
    }
    return 0;
}
