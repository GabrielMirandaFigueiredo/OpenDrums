// Render de prova das fases 1–2: carrega um pack (kit.json+FLAC) e toca
// um padrão pelo DrumEngine — groove, CC de hi-hat abrindo, chick/splash,
// crash com choke, fill e varredura de velocity. Soma simples de strips +
// buses OH/room (mixer completo é a fase 3). Uso:
//   render_prova [pack_dir] [saida.wav]
#include "opendrums/dsp.hpp"
#include "opendrums/player.hpp"

#include <cmath>
#include <cstdio>
#include <vector>

using namespace od2;

static bool writeWav16(const char* path, const std::vector<float>& l,
                       const std::vector<float>& r, int sr) {
    std::FILE* f = std::fopen(path, "wb");
    if (!f) return false;
    const std::uint32_t n = std::uint32_t(l.size());
    auto u32 = [&](std::uint32_t v) { std::fwrite(&v, 4, 1, f); };
    auto u16 = [&](std::uint16_t v) { std::fwrite(&v, 2, 1, f); };
    std::fwrite("RIFF", 1, 4, f); u32(36 + n * 4); std::fwrite("WAVEfmt ", 1, 8, f);
    u32(16); u16(1); u16(2); u32(std::uint32_t(sr)); u32(std::uint32_t(sr) * 4);
    u16(4); u16(16); std::fwrite("data", 1, 4, f); u32(n * 4);
    for (std::uint32_t i = 0; i < n; ++i) {
        for (float x : {l[i], r[i]}) {
            const auto v = std::int16_t(std::clamp(x, -1.0f, 1.0f) * 32767.0f);
            std::fwrite(&v, 2, 1, f);
        }
    }
    std::fclose(f);
    return true;
}

int main(int argc, char** argv) {
    const std::string packDir = argc > 1 ? argv[1] : "testdata/synthetic-kit";
    const char* outPath = argc > 2 ? argv[2] : "prova-fases1-2.wav";
    Kit kit; PackReport rep; std::vector<std::string> errs;
    if (!loadPack(packDir, kit, rep, errs)) {
        for (auto& e : errs) std::printf("erro: %s\n", e.c_str());
        return 1;
    }
    std::printf("pack %s: %d pecas, %d takes, %d stems, %.1f MB decodificados\n",
                kit.id.c_str(), rep.pieces, rep.takes, rep.stems,
                double(rep.decodedBytes) / 1048576.0);
    Rig rig; std::string err;
    if (!rig.build(std::move(kit), err)) { std::printf("rig: %s\n", err.c_str()); return 1; }
    // pans/ganhos simples de prova (mixer console = fase 3)
    auto setSlot = [&](const char* id, float pan, float oh, float room) {
        const int i = rig.slotIndex(id);
        if (i < 0) return;
        rig.runtime(i).pan = pan;
        rig.runtime(i).micGain[1] = oh;
        rig.runtime(i).micGain[2] = room;
    };
    setSlot("kick", 0.0f, 0.7f, 0.6f);  setSlot("snare", -0.08f, 0.9f, 0.8f);
    setSlot("tom1", -0.25f, 0.8f, 0.7f); setSlot("floor", 0.3f, 0.8f, 0.7f);
    setSlot("hihat", -0.35f, 0.9f, 0.6f); setSlot("crash1", 0.35f, 1.0f, 0.9f);
    setSlot("ride", 0.3f, 0.9f, 0.7f);

    constexpr double kSr = 48000.0;
    constexpr double kBpm = 100.0;
    const double beat = 60.0 / kBpm;
    struct Ev { double t; MidiEvent::Type type; int d1, d2; };
    std::vector<Ev> evs;
    auto note = [&](double t, int n, int v) { evs.push_back({t, MidiEvent::Type::NoteOn, n, v}); };
    auto cc = [&](double t, int v) { evs.push_back({t, MidiEvent::Type::ControlChange, 4, v}); };

    // 4 compassos de groove; CC abre o hat no 3º, chick+splash no 4º
    for (int bar = 0; bar < 4; ++bar) {
        const double b0 = bar * 4 * beat;
        for (int e = 0; e < 8; ++e) {
            const double t = b0 + e * beat / 2;
            if (bar == 2) cc(t, int(e * 127 / 7));        // abrindo...
            else if (bar == 3 && e == 0) cc(t, 127);
            note(t, 42, e % 2 ? 70 : 95);                  // hat (abertura via CC)
        }
        note(b0, 36, 115); note(b0 + 2.5 * beat, 36, 105);
        if (bar == 1) note(b0 + 3.5 * beat, 36, 95);
        note(b0 + beat, 38, 112); note(b0 + 3 * beat, 38, 118);
        if (bar == 0) note(b0, 49, 110);                   // crash de entrada
        if (bar == 3) {
            cc(b0 + 2 * beat, 0);                          // chick (fecha rápido)
            cc(b0 + 2.25 * beat, 127);                     // splash (abre rápido)
            note(b0 + 3.5 * beat, 50, 105);                // fill tom -> surdo
            note(b0 + 3.75 * beat, 43, 112);
        }
    }
    const double t1 = 4 * 4 * beat;
    note(t1, 49, 120); note(t1, 36, 120);                  // crash final...
    evs.push_back({t1 + beat, MidiEvent::Type::NoteOff, 49, 0}); // ...abafado (choke)
    cc(t1, 0);
    // varredura de velocity da caixa (camadas) + ride
    for (int i = 0; i < 8; ++i) {
        note(t1 + (2 + i * 0.5) * beat, 38, 18 + i * 15);
        note(t1 + (2 + i * 0.5) * beat, 51, 60 + i * 7);
    }
    const double totalSec = t1 + 8 * beat;

    DrumEngine eng; eng.prepare(kSr, &rig);
    EngineParams p;
    p.humanizeVelocity = 0.35f; p.humanizeTiming = 0.25f;
    p.chokeOnNoteOff = true;
    eng.setParams(p); eng.resetSeeds(20261228);

    const int total = int(totalSec * kSr);
    std::vector<float> mixL(std::size_t(total), 0.0f), mixR(std::size_t(total), 0.0f);
    constexpr int kBlock = 512;
    float closeL[kNumStrips][kBlock], closeR[kNumStrips][kBlock];
    float ohL[kBlock], ohR[kBlock], roomL[kBlock], roomR[kBlock];
    std::sort(evs.begin(), evs.end(), [](const Ev& a, const Ev& b) { return a.t < b.t; });
    std::size_t nextEv = 0;
    int maxVoices = 0;
    for (int pos = 0; pos < total; pos += kBlock) {
        const int n = std::min(kBlock, total - pos);
        for (int i = 0; i < kNumStrips; ++i)
            std::memset(closeL[i], 0, sizeof(float) * std::size_t(n)),
            std::memset(closeR[i], 0, sizeof(float) * std::size_t(n));
        std::memset(ohL, 0, sizeof(float) * std::size_t(n));
        std::memset(ohR, 0, sizeof(float) * std::size_t(n));
        std::memset(roomL, 0, sizeof(float) * std::size_t(n));
        std::memset(roomR, 0, sizeof(float) * std::size_t(n));
        VoiceOutputs out{};
        for (int i = 0; i < kNumStrips; ++i) { out.closeL[i] = closeL[i]; out.closeR[i] = closeR[i]; }
        out.overheadL = ohL; out.overheadR = ohR; out.roomL = roomL; out.roomR = roomR;
        MidiEvent blockEvs[64]; int nEv = 0;
        while (nextEv < evs.size() && int(evs[nextEv].t * kSr) < pos + n && nEv < 64) {
            const int off = std::clamp(int(evs[nextEv].t * kSr) - pos, 0, n - 1);
            blockEvs[nEv++] = MidiEvent{off, evs[nextEv].type, evs[nextEv].d1, evs[nextEv].d2};
            ++nextEv;
        }
        eng.render(blockEvs, nEv, out, n);
        maxVoices = std::max(maxVoices, eng.activeVoices());
        for (int i = 0; i < n; ++i) {
            float l = ohL[i] * 0.8f + roomL[i] * 0.7f;
            float r = ohR[i] * 0.8f + roomR[i] * 0.7f;
            for (int s = 0; s < kNumStrips; ++s) { l += closeL[s][i]; r += closeR[s][i]; }
            mixL[std::size_t(pos + i)] = l;
            mixR[std::size_t(pos + i)] = r;
        }
    }
    LevelReport before = measure(mixL.data(), mixR.data(), total);
    float scale = 1.0f;
    if (before.truePeakDb > -1.0f) scale = dbToLin(-1.0f - before.truePeakDb);
    for (auto& x : mixL) x *= scale;
    for (auto& x : mixR) x *= scale;
    LevelReport after = measure(mixL.data(), mixR.data(), total);
    if (!writeWav16(outPath, mixL, mixR, int(kSr))) {
        std::printf("nao consegui escrever %s\n", outPath);
        return 1;
    }
    std::printf("prova: %.1f s, pico antes %.2f dBTP, escala %.3f, pico %.2f dBTP, "
                "RMS %.2f dB, max %d vozes -> %s\n",
                totalSec, before.truePeakDb, scale, after.truePeakDb, after.rmsDb,
                maxVoices, outPath);
    return 0;
}
