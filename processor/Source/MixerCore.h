// OpenDrums — mixer do processor (JUCE-free, testável offline).
// 14 strips de peça + buses Overhead/Room com strip completa (proposta
// MOTOR-NOVO.md §6, decisão de Gabriel pendente: a estrutura suporta
// return enxuto escondendo controles na tela, sem mudar parâmetro),
// bus Paralelo (compressor), send de Reverb (convolução fica no
// processor JUCE) e Master. Cadeia por strip (MIXER-SSL.md §1):
// TRIM -> fase -> EQ4 -> compressor -> fader -> mute/solo -> pan ->
// sends Rev/Comp (pós-fader) -> rota de saída.
// Rota (outMask): bit0 = Master; bits1..8 = pares estéreo 0..7
// (canais 2p/2p+1; par 0 soma nos canais principais junto do master,
// pré-fader de master); bits9..24 = canais mono 0..15.
// Solo em qualquer strip/bus de mic silencia as outras strips; os
// returns Paralelo/Reverb são solo-safe (não somem com solo alheio),
// mas os sends nascem pós-mute, então strip silenciada não alimenta
// return nenhum. Render não aloca: buffers fixos dimensionados no prepare.
#pragma once

#include "opendrums/dsp.hpp"
#include "opendrums/engine.hpp"

#include <array>
#include <atomic>
#include <cmath>
#include <cstring>

namespace odproc {

inline constexpr int kNumMicBuses = 2;                 // overhead, room
inline constexpr int kNumChannels = od2::kNumStrips + kNumMicBuses; // 16
inline constexpr int kMaxOutChannels = 16;             // 8 pares estéreo
inline constexpr int kRouteMaster = 1 << 0;
inline constexpr int kDefaultRoute = kRouteMaster;

struct StripParams {
    float trimDb = 0.0f;      // [PENDENTE Gabriel: 17 x 18 knobs] ver Params.h
    bool phase = false;
    od2::EqParams eq;
    od2::CompParams comp;
    bool compFast = false;    // FAST (MIXER-SSL) = attack forçado a 0,1 ms;
                              // attack contínuo (MOTOR-NOVO) continua existindo
    float faderDb = 0.0f;     // -60..+6, -60 = -inf (fim do curso)
    bool mute = false;        // SOLO/MUTE (não CUT — correção de Gabriel)
    bool solo = false;
    float pan = 0.0f;
    float sendRev = 0.0f;     // 0..1 pós-fader
    float sendComp = 0.0f;    // send p/ bus Paralelo ("Comp" na tela)
    int routeMask = kDefaultRoute;
};

struct ParallelParams {
    od2::CompParams comp{true, -30.0f, 8.0f, 1.0f, 120.0f, 6.0f, 6.0f};
    bool fast = true;
    float returnDb = -8.0f;
    bool mute = false;
    int routeMask = kDefaultRoute;
};

struct ReverbReturnParams {
    float returnDb = -8.0f;   // = knob de mix da tela do kit (um parâmetro só)
    float damping = 0.3f;     // 0..1, polo passa-baixas no return (aprox.)
    float width = 1.0f;       // 0 mono .. 2 largo (M/S no return)
    bool mute = false;
    int routeMask = kDefaultRoute;
};

struct MasterParams {
    float faderDb = 0.0f;
    bool dim = false;         // [proposta MIXER-SSL §3, Gabriel decide a tela]
    bool mono = false;        // idem
};

struct MixerParams {
    std::array<StripParams, kNumChannels> strip; // 0..13 peças, 14 overhead, 15 room
    ParallelParams parallel;
    ReverbReturnParams reverb;
    MasterParams master;
};

// Entradas de um bloco: close por strip + overhead/room (VoiceOutputs do motor).
struct MixerInputs {
    const float* closeL[od2::kNumStrips];
    const float* closeR[od2::kNumStrips];
    const float* overheadL; const float* overheadR;
    const float* roomL;     const float* roomR;
};

class MixerCore {
public:
    void prepare(double sr, int maxBlock) {
        sr_ = sr;
        maxBlock_ = std::max(1, maxBlock);
        for (auto& c : channels_) { c.eq.prepare(sr); c.comp.prepare(sr); }
        parallelComp_.prepare(sr);
        reset();
    }
    void reset() {
        for (auto& c : channels_) {
            c.eq.prepare(sr_); c.comp.prepare(sr_);
            c.lastEq = od2::EqParams{}; c.lastComp = od2::CompParams{};
            c.paramsInit = false;
            c.faderSm = 1.0f; c.panSm = 0.0f; c.trimSm = 1.0f;
            c.sendRevSm = 0.0f; c.sendCompSm = 0.0f;
            c.grDb.store(0.0f, std::memory_order_relaxed);
        }
        parallelComp_.prepare(sr_);
        dampL_ = dampR_ = 0.0f;
        firstBlock_ = true;
    }
    // TRIM liga/desliga sem tocar parâmetro nem preset (variante 17/18 knobs).
    void setTrimEnabled(bool on) { trimEnabled_ = on; }
    bool trimEnabled() const { return trimEnabled_; }

    // reverbSendL/R: saída do send somado (processor convolui e devolve
    // via addReverbReturn no mesmo bloco — convolução JUCE é latência 0
    // na primeira partição; se um dia tiver latência, declarar no host).
    void render(const MixerInputs& in, const MixerParams& p,
                float* reverbSendL, float* reverbSendR,
                float* const* out, int numOut, int n) {
        n = std::min(n, maxBlock_);
        std::memset(reverbSendL, 0, sizeof(float) * std::size_t(n));
        std::memset(reverbSendR, 0, sizeof(float) * std::size_t(n));
        std::memset(parL_, 0, sizeof(float) * std::size_t(n));
        std::memset(parR_, 0, sizeof(float) * std::size_t(n));
        std::memset(masterL_, 0, sizeof(float) * std::size_t(n));
        std::memset(masterR_, 0, sizeof(float) * std::size_t(n));
        for (int ch = 0; ch < numOut && ch < kMaxOutChannels; ++ch)
            std::memset(out[ch], 0, sizeof(float) * std::size_t(n));

        bool anySolo = false;
        for (const auto& s : p.strip) anySolo = anySolo || s.solo;

        for (int i = 0; i < kNumChannels; ++i) {
            const float* srcL = i < od2::kNumStrips ? in.closeL[i]
                                : (i == 14 ? in.overheadL : in.roomL);
            const float* srcR = i < od2::kNumStrips ? in.closeR[i]
                                : (i == 14 ? in.overheadR : in.roomR);
            if (!srcL || !srcR) continue;
            processStrip(i, srcL, srcR, p.strip[std::size_t(i)], anySolo,
                         reverbSendL, reverbSendR, out, numOut, n);
        }

        // Bus Paralelo: compressor sempre ligado (core), return dosado.
        applyCompParams(parallelComp_, lastParComp_, p.parallel.comp, p.parallel.fast, true);
        parallelComp_.process(parL_, parR_, n);
        parGrDb_.store(parallelComp_.gainReductionDb(), std::memory_order_relaxed);
        const float parGain = smooth(parReturnSm_, faderGain(p.parallel.returnDb), n);
        if (!p.parallel.mute)
            route(parL_, parR_, parGain, p.parallel.routeMask, out, numOut, n);
        updatePeak(parPeak_, parL_, parR_, n);
        // master é somado em finishBlock, depois do return de reverb
        pendingMaster_ = p.master;
        pendingReverb_ = p.reverb;
    }

    // Soma o return do reverb (já convoluído) e fecha o bloco no master.
    void finishBlock(const float* revL, const float* revR,
                     float* const* out, int numOut, int n) {
        n = std::min(n, maxBlock_);
        // damping (polo 1) + largura M/S + return, sobre cópia local
        const float dampCoef = 1.0f - std::clamp(pendingReverb_.damping, 0.0f, 1.0f) * 0.7f;
        const float gain = smooth(revReturnSm_, faderGain(pendingReverb_.returnDb), n);
        for (int i = 0; i < n; ++i) {
            dampL_ += dampCoef * (revL[i] - dampL_);
            dampR_ += dampCoef * (revR[i] - dampR_);
            const float mid = 0.5f * (dampL_ + dampR_);
            const float side = 0.5f * (dampL_ - dampR_) * pendingReverb_.width;
            tmpL_[i] = (mid + side) * gain;
            tmpR_[i] = (mid - side) * gain;
        }
        updatePeak(revPeak_, tmpL_, tmpR_, n);
        if (!pendingReverb_.mute)
            route(tmpL_, tmpR_, 1.0f, pendingReverb_.routeMask, out, numOut, n);

        float mg = smooth(masterSm_, faderGain(pendingMaster_.faderDb), n);
        if (pendingMaster_.dim) mg *= od2::dbToLin(-12.0f);
        for (int i = 0; i < n; ++i) {
            float l = masterL_[i] * mg, r = masterR_[i] * mg;
            if (pendingMaster_.mono) { const float m = 0.5f * (l + r); l = r = m; }
            masterL_[i] = l; masterR_[i] = r;
        }
        updatePeak(masterPeakL_, masterL_, masterL_, n);
        updatePeak(masterPeakR_, masterR_, masterR_, n);
        if (numOut > 0 && out[0]) for (int i = 0; i < n; ++i) out[0][i] += masterL_[i];
        if (numOut > 1 && out[1]) for (int i = 0; i < n; ++i) out[1][i] += masterR_[i];
        firstBlock_ = false;
    }

    // Medidores p/ a tela (thread de mensagem lê; áudio só faz max atômico).
    float takeStripPeak(int i) { return stripPeak_[std::size_t(i)].exchange(0.0f); }
    float stripGainReductionDb(int i) const {
        return channels_[std::size_t(i)].grDb.load(std::memory_order_relaxed);
    }
    float takeMasterPeak(int ch) { return (ch == 0 ? masterPeakL_ : masterPeakR_).exchange(0.0f); }
    float takeParallelPeak() { return parPeak_.exchange(0.0f); }
    float takeReverbPeak() { return revPeak_.exchange(0.0f); }
    float parallelGainReductionDb() const { return parGrDb_.load(std::memory_order_relaxed); }

    static float faderGain(float db) { return db <= -59.9f ? 0.0f : od2::dbToLin(db); }

private:
    struct ChannelState {
        od2::Eq4 eq;
        od2::Compressor comp;
        od2::EqParams lastEq{};
        od2::CompParams lastComp{};
        bool lastFast = false;
        bool paramsInit = false;
        float faderSm = 1.0f, panSm = 0.0f, trimSm = 1.0f;
        float sendRevSm = 0.0f, sendCompSm = 0.0f;
        std::atomic<float> grDb{0.0f};
    };

    // Suavizacao por bloco com constante de tempo ~10 ms: o coeficiente
    // escala com o tamanho do bloco (aplicar coef. por amostra 1x/bloco
    // daria rampa de segundos — defeito pego pelo teste do processor).
    float smooth(float& state, float target, int n) {
        if (firstBlock_) { state = target; return state; }
        const float coef = float(1.0 - std::exp(-double(n) / (0.010 * sr_)));
        state += coef * (target - state);
        return state;
    }
    static void updatePeak(std::atomic<float>& peak, const float* l, const float* r, int n) {
        float m = 0.0f;
        for (int i = 0; i < n; ++i) m = std::max({m, std::abs(l[i]), std::abs(r[i])});
        float cur = peak.load(std::memory_order_relaxed);
        while (m > cur && !peak.compare_exchange_weak(cur, m, std::memory_order_relaxed)) {}
    }
    static bool eqEqual(const od2::EqParams& a, const od2::EqParams& b) {
        return std::memcmp(&a, &b, sizeof(a)) == 0;
    }
    void applyCompParams(od2::Compressor& comp, od2::CompParams& last,
                         const od2::CompParams& want, bool fast, bool forceOn) {
        od2::CompParams eff = want;
        if (forceOn) eff.on = true;
        if (fast) eff.attackMs = 0.1f;
        if (std::memcmp(&eff, &last, sizeof(eff)) != 0) {
            comp.setParams(eff);
            last = eff;
        }
    }
    void route(const float* l, const float* r, float gain, int mask,
               float* const* out, int numOut, int n) {
        if (mask & kRouteMaster)
            for (int i = 0; i < n; ++i) { masterL_[i] += l[i] * gain; masterR_[i] += r[i] * gain; }
        for (int pair = 0; pair < 8; ++pair) {
            if (!(mask & (1 << (1 + pair)))) continue;
            const int cl = 2 * pair, cr = cl + 1;
            if (cl < numOut && out[cl]) for (int i = 0; i < n; ++i) out[cl][i] += l[i] * gain;
            if (cr < numOut && out[cr]) for (int i = 0; i < n; ++i) out[cr][i] += r[i] * gain;
        }
        for (int ch = 0; ch < 16; ++ch) {
            if (!(mask & (1 << (9 + ch)))) continue;
            if (ch < numOut && out[ch])
                for (int i = 0; i < n; ++i) out[ch][i] += 0.5f * (l[i] + r[i]) * gain;
        }
    }

    void processStrip(int idx, const float* srcL, const float* srcR,
                      const StripParams& s, bool anySolo,
                      float* reverbSendL, float* reverbSendR,
                      float* const* out, int numOut, int n) {
        ChannelState& c = channels_[std::size_t(idx)];
        const float trim = smooth(c.trimSm, trimEnabled_ ? od2::dbToLin(s.trimDb) : 1.0f, n);
        const float phase = s.phase ? -1.0f : 1.0f;
        for (int i = 0; i < n; ++i) {
            tmpL_[i] = srcL[i] * trim * phase;
            tmpR_[i] = srcR[i] * trim * phase;
        }
        if (!c.paramsInit || !eqEqual(c.lastEq, s.eq)) {
            c.eq.setParams(s.eq); c.lastEq = s.eq;
        }
        c.eq.process(tmpL_, tmpR_, n);
        od2::CompParams eff = s.comp;
        if (s.compFast) eff.attackMs = 0.1f;
        if (!c.paramsInit || std::memcmp(&eff, &c.lastComp, sizeof(eff)) != 0) {
            c.comp.setParams(eff); c.lastComp = eff;
        }
        c.paramsInit = true;
        c.comp.process(tmpL_, tmpR_, n);
        c.grDb.store(c.comp.gainReductionDb(), std::memory_order_relaxed);
        updatePeak(stripPeak_[std::size_t(idx)], tmpL_, tmpR_, n); // pré-fader (console)

        const bool audible = !s.mute && (!anySolo || s.solo);
        const float fader = smooth(c.faderSm, audible ? faderGain(s.faderDb) : 0.0f, n);
        const float pan = smooth(c.panSm, s.pan, n);
        const float sendRev = smooth(c.sendRevSm, s.sendRev, n);
        const float sendComp = smooth(c.sendCompSm, s.sendComp, n);
        if (fader == 0.0f && !firstBlock_) {
            // ainda assim zera sends: fader 0 = sends 0 (pós-fader)
            return;
        }
        // pan de potência constante sobre sinal já estéreo: balanço L/R
        const od2::StereoGain pg = od2::panGains(pan);
        const float gl = fader * pg.l * 1.41421356f;
        const float gr = fader * pg.r * 1.41421356f;
        for (int i = 0; i < n; ++i) {
            const float l = tmpL_[i] * gl, r = tmpR_[i] * gr;
            tmpL_[i] = l; tmpR_[i] = r;
            reverbSendL[i] += l * sendRev;
            reverbSendR[i] += r * sendRev;
            parL_[i] += l * sendComp;
            parR_[i] += r * sendComp;
        }
        route(tmpL_, tmpR_, 1.0f, s.routeMask, out, numOut, n);
    }

    static constexpr int kMaxBlockCap = 8192;
    double sr_ = 48000.0;
    int maxBlock_ = 512;
    bool trimEnabled_ = true;
    bool firstBlock_ = true;
    std::array<ChannelState, kNumChannels> channels_;
    od2::Compressor parallelComp_;
    od2::CompParams lastParComp_{};
    float parReturnSm_ = 0.4f, revReturnSm_ = 0.4f, masterSm_ = 1.0f;
    float dampL_ = 0.0f, dampR_ = 0.0f;
    MasterParams pendingMaster_{};
    ReverbReturnParams pendingReverb_{};
    float tmpL_[kMaxBlockCap], tmpR_[kMaxBlockCap];
    float parL_[kMaxBlockCap], parR_[kMaxBlockCap];
    float masterL_[kMaxBlockCap], masterR_[kMaxBlockCap];
    std::array<std::atomic<float>, kNumChannels> stripPeak_{};
    std::atomic<float> masterPeakL_{0}, masterPeakR_{0}, parPeak_{0}, revPeak_{0}, parGrDb_{0};
};

} // namespace odproc
