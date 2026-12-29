// OpenDrums — motor novo: DSP do mixer (EQ 4 bandas, compressor, reverb
// gerado, medição). Esqueleto testável sem JUCE; coeficientes RBJ originais.
#pragma once

#include "model.hpp"

#include <array>
#include <cmath>
#include <vector>

namespace od2 {

// ---------- biquad (RBJ) ----------
struct Biquad {
    float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0;
    float x1 = 0, x2 = 0, y1 = 0, y2 = 0;
    void reset() { x1 = x2 = y1 = y2 = 0; }
    float process(float x) {
        const float y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
        x2 = x1; x1 = x; y2 = y1; y1 = y;
        return y;
    }
    static Biquad peaking(double sr, float freq, float gainDb, float q) {
        const double A = std::pow(10.0, gainDb / 40.0);
        const double w = 2.0 * 3.14159265358979323846 * std::clamp<double>(freq, 10.0, sr * 0.49) / sr;
        const double alpha = std::sin(w) / (2.0 * std::max(0.1f, q));
        const double cw = std::cos(w);
        const double a0 = 1.0 + alpha / A;
        Biquad b;
        b.b0 = float((1.0 + alpha * A) / a0);
        b.b1 = float(-2.0 * cw / a0);
        b.b2 = float((1.0 - alpha * A) / a0);
        b.a1 = float(-2.0 * cw / a0);
        b.a2 = float((1.0 - alpha / A) / a0);
        return b;
    }
    static Biquad lowShelf(double sr, float freq, float gainDb, float q) {
        const double A = std::pow(10.0, gainDb / 40.0);
        const double w = 2.0 * 3.14159265358979323846 * std::clamp<double>(freq, 10.0, sr * 0.49) / sr;
        const double alpha = std::sin(w) / (2.0 * std::max(0.1f, q));
        const double cw = std::cos(w), sq = 2.0 * std::sqrt(A) * alpha;
        const double a0 = (A + 1) + (A - 1) * cw + sq;
        Biquad b;
        b.b0 = float(A * ((A + 1) - (A - 1) * cw + sq) / a0);
        b.b1 = float(2 * A * ((A - 1) - (A + 1) * cw) / a0);
        b.b2 = float(A * ((A + 1) - (A - 1) * cw - sq) / a0);
        b.a1 = float(-2 * ((A - 1) + (A + 1) * cw) / a0);
        b.a2 = float(((A + 1) + (A - 1) * cw - sq) / a0);
        return b;
    }
    static Biquad highShelf(double sr, float freq, float gainDb, float q) {
        const double A = std::pow(10.0, gainDb / 40.0);
        const double w = 2.0 * 3.14159265358979323846 * std::clamp<double>(freq, 10.0, sr * 0.49) / sr;
        const double alpha = std::sin(w) / (2.0 * std::max(0.1f, q));
        const double cw = std::cos(w), sq = 2.0 * std::sqrt(A) * alpha;
        const double a0 = (A + 1) - (A - 1) * cw + sq;
        Biquad b;
        b.b0 = float(A * ((A + 1) + (A - 1) * cw + sq) / a0);
        b.b1 = float(-2 * A * ((A - 1) + (A + 1) * cw) / a0);
        b.b2 = float(A * ((A + 1) + (A - 1) * cw - sq) / a0);
        b.a1 = float(2 * ((A - 1) - (A + 1) * cw) / a0);
        b.a2 = float(((A + 1) - (A - 1) * cw - sq) / a0);
        return b;
    }
};

// ---------- EQ 4 bandas (Hz / dB / Q em todas) ----------
// LF shelf|bell, LMF bell, HMF bell, HF shelf|bell — linguagem SSL 9000
// aprovada, implementação própria. Q nas shelves controla a inclinação.
struct EqBandParams {
    float freqHz = 1000.0f;
    float gainDb = 0.0f;   // -15..+15
    float q = 0.9f;        // 0.4..8
    bool bell = true;      // só LF/HF alternam; LMF/HMF sempre bell
};
struct EqParams {
    bool on = false;
    EqBandParams lf{100.0f, 0.0f, 0.9f, false};
    EqBandParams lmf{500.0f, 0.0f, 1.0f, true};
    EqBandParams hmf{3000.0f, 0.0f, 1.0f, true};
    EqBandParams hf{8000.0f, 0.0f, 0.9f, false};
};

class Eq4 {
public:
    void prepare(double sr) { sr_ = sr; rebuild(); }
    void setParams(const EqParams& p) { p_ = p; rebuild(); }
    void process(float* l, float* r, int n) {
        if (!p_.on) return;
        for (int i = 0; i < n; ++i) {
            float a = l[i], b = r[i];
            for (int band = 0; band < 4; ++band) {
                a = filters_[band][0].process(a);
                b = filters_[band][1].process(b);
            }
            l[i] = a; r[i] = b;
        }
    }
private:
    void rebuild() {
        auto keepState = [](Biquad& dst, Biquad src) {
            src.x1 = dst.x1; src.x2 = dst.x2; src.y1 = dst.y1; src.y2 = dst.y2;
            dst = src;
        };
        keepState(filters_[0][0], p_.lf.bell ? Biquad::peaking(sr_, p_.lf.freqHz, p_.lf.gainDb, p_.lf.q)
                                             : Biquad::lowShelf(sr_, p_.lf.freqHz, p_.lf.gainDb, p_.lf.q));
        keepState(filters_[0][1], filters_[0][0]);
        keepState(filters_[1][0], Biquad::peaking(sr_, p_.lmf.freqHz, p_.lmf.gainDb, p_.lmf.q));
        keepState(filters_[1][1], filters_[1][0]);
        keepState(filters_[2][0], Biquad::peaking(sr_, p_.hmf.freqHz, p_.hmf.gainDb, p_.hmf.q));
        keepState(filters_[2][1], filters_[2][0]);
        keepState(filters_[3][0], p_.hf.bell ? Biquad::peaking(sr_, p_.hf.freqHz, p_.hf.gainDb, p_.hf.q)
                                             : Biquad::highShelf(sr_, p_.hf.freqHz, p_.hf.gainDb, p_.hf.q));
        keepState(filters_[3][1], filters_[3][0]);
    }
    double sr_ = 48000.0;
    EqParams p_;
    std::array<std::array<Biquad, 2>, 4> filters_;
};

// ---------- compressor feed-forward, stereo-linked, soft knee ----------
struct CompParams {
    bool on = false;
    float thresholdDb = -18.0f; // -40..0
    float ratio = 4.0f;         // 1..20
    float attackMs = 10.0f;     // 0.1..100 (contínuo; substitui fast/slow)
    float releaseMs = 150.0f;   // 20..1200
    float makeupDb = 0.0f;      // 0..24
    float kneeDb = 6.0f;
};

class Compressor {
public:
    void prepare(double sr) { sr_ = sr; updateCoeffs(); }
    void setParams(const CompParams& p) { p_ = p; updateCoeffs(); }
    float gainReductionDb() const { return grDb_; }
    void process(float* l, float* r, int n) {
        if (!p_.on) { grDb_ = 0.0f; return; }
        const float makeup = dbToLin(p_.makeupDb);
        for (int i = 0; i < n; ++i) {
            const float peak = std::max(std::abs(l[i]), std::abs(r[i]));
            const float coef = peak > env_ ? atk_ : rel_;
            env_ = coef * env_ + (1.0f - coef) * peak;
            const float envDb = linToDb(env_);
            float over = envDb - p_.thresholdDb;
            float gr = 0.0f;
            if (over > -p_.kneeDb * 0.5f) {
                const float slope = 1.0f - 1.0f / std::max(1.0f, p_.ratio);
                if (over >= p_.kneeDb * 0.5f) gr = over * slope;
                else { const float t = over + p_.kneeDb * 0.5f; gr = slope * t * t / (2.0f * p_.kneeDb); }
            }
            grDb_ = gr;
            const float g = dbToLin(-gr) * makeup;
            l[i] *= g; r[i] *= g;
        }
    }
private:
    void updateCoeffs() {
        auto coef = [this](float ms) {
            return float(std::exp(-1.0 / (std::max(0.01f, ms) * 0.001 * sr_)));
        };
        atk_ = coef(p_.attackMs);
        rel_ = coef(p_.releaseMs);
    }
    double sr_ = 48000.0;
    CompParams p_;
    float atk_ = 0, rel_ = 0, env_ = 0, grDb_ = 0;
};

// ---------- reverb: IR gerada por nós (sem IR de terceiros) ----------
// Ruído exponencialmente amortecido, decorrelacionado L/R, pré-delay e
// damping de agudos por polo simples durante a geração. No produto, a
// convolução é particionada (FFT); aqui, convolução direta p/ teste.
struct RoomSpec {
    const char* id;
    float rt60Sec;
    float predelayMs;
    float damping;     // 0 brilhante .. 1 escuro
    float earlyLevel;  // reflexões iniciais (taps) relativas à cauda
};

// As 8 salas aprovadas + plate + gated (SEM mola — removida por Gabriel).
inline const std::array<RoomSpec, 10>& roomSpecs() {
    static const std::array<RoomSpec, 10> rooms = {{
        {"seco",             0.0f,  0.0f, 0.0f, 0.0f},  // bypass: só mics
        {"garagem",          0.6f,  5.0f, 0.25f, 0.8f},
        {"estudio-pequeno",  0.8f, 10.0f, 0.55f, 0.4f},
        {"estudio-principal",1.4f, 25.0f, 0.40f, 0.5f},
        {"clube",            1.1f, 15.0f, 0.35f, 0.9f},
        {"sala-grande",      2.2f, 40.0f, 0.45f, 0.6f},
        {"igreja",           3.5f, 30.0f, 0.60f, 0.3f},
        {"estadio",          3.0f, 80.0f, 0.30f, 1.0f},
        {"plate",            1.8f,  0.0f, 0.15f, 0.0f},  // densa, sem cenário
        {"gated",            1.2f,  0.0f, 0.20f, 0.2f},  // cauda cortada por gate
    }};
    return rooms;
}

struct StereoIr { std::vector<float> l, r; };

inline StereoIr generateIr(const RoomSpec& spec, double sr, std::uint32_t seed = 7,
                           float sizeScale = 1.0f, float extraPredelayMs = 0.0f) {
    StereoIr ir;
    if (spec.rt60Sec <= 0.0f) return ir; // seco = sem IR (bypass)
    const float rt60 = spec.rt60Sec * std::clamp(sizeScale, 0.4f, 2.0f);
    const std::size_t pre = std::size_t((spec.predelayMs + extraPredelayMs) * 0.001 * sr);
    const std::size_t tail = std::size_t(rt60 * sr);
    ir.l.assign(pre + tail, 0.0f);
    ir.r.assign(pre + tail, 0.0f);
    std::mt19937 rng(seed);
    std::uniform_real_distribution<float> u(-1.0f, 1.0f);
    const float dampCoef = 1.0f - std::clamp(spec.damping, 0.0f, 1.0f) * 0.85f;
    float lpL = 0, lpR = 0;
    double energy = 0.0;
    for (std::size_t i = 0; i < tail; ++i) {
        const float t = float(i) / float(sr);
        const float env = std::pow(10.0f, -3.0f * t / rt60); // -60 dB em RT60
        lpL += dampCoef * (u(rng) - lpL);
        lpR += dampCoef * (u(rng) - lpR);
        ir.l[pre + i] = lpL * env;
        ir.r[pre + i] = lpR * env;
        energy += double(ir.l[pre + i]) * ir.l[pre + i];
    }
    // Normaliza energia p/ troca de sala não explodir nem sumir o nível.
    const float norm = energy > 0 ? float(1.0 / std::sqrt(energy)) * 0.5f : 1.0f;
    for (auto& s : ir.l) s *= norm;
    for (auto& s : ir.r) s *= norm;
    return ir;
}

// Convolução direta (referência/teste; produção = particionada FFT).
inline void convolveDirect(const float* in, int n, const std::vector<float>& ir, float* out) {
    for (int i = 0; i < n; ++i) {
        double acc = 0.0;
        const int kmax = std::min<int>(i + 1, int(ir.size()));
        for (int k = 0; k < kmax; ++k) acc += double(in[i - k]) * ir[std::size_t(k)];
        out[i] = float(acc);
    }
}

// Gate do reverb gated: abre no golpe, segura, corta com release curto.
struct ReverbGate {
    float holdMs = 180.0f, releaseMs = 60.0f, thresholdDb = -30.0f;
    float gain = 0.0f;
    double holdLeft = 0.0;
    void prepare(double sr) { sr_ = sr; }
    float process(float sidechainPeak) {
        if (linToDb(sidechainPeak) > thresholdDb) holdLeft = holdMs * 0.001 * sr_;
        float target = 0.0f;
        if (holdLeft > 0) { holdLeft -= 1.0; target = 1.0f; }
        const float coef = target > gain ? 0.5f
            : float(std::exp(-1.0 / (std::max(1.0f, releaseMs) * 0.001 * sr_)));
        gain = coef * gain + (1.0f - coef) * target;
        return gain;
    }
private:
    double sr_ = 48000.0;
};

// ---------- medição (presets sem clipping) ----------
struct LevelReport {
    float peakDb = -120.0f;
    float truePeakDb = -120.0f; // aprox. 4x por interpolação Catmull-Rom
    float rmsDb = -120.0f;
    bool clips(float ceilingDb = -1.0f) const { return truePeakDb > ceilingDb; }
};

inline LevelReport measure(const float* l, const float* r, int n) {
    LevelReport rep;
    double sumSq = 0.0;
    float peak = 0.0f, tp = 0.0f;
    auto at = [](const float* x, int i, int n) { return x[std::clamp(i, 0, n - 1)]; };
    for (int i = 0; i < n; ++i) {
        peak = std::max({peak, std::abs(l[i]), std::abs(r[i])});
        sumSq += double(l[i]) * l[i] + double(r[i]) * r[i];
        for (const float* ch : {l, r}) {
            const float p0 = at(ch, i - 1, n), p1 = ch[i], p2 = at(ch, i + 1, n), p3 = at(ch, i + 2, n);
            for (float t : {0.25f, 0.5f, 0.75f}) {
                const float v = 0.5f * ((2 * p1) + (-p0 + p2) * t +
                    (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                    (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t);
                tp = std::max(tp, std::abs(v));
            }
        }
    }
    rep.peakDb = linToDb(peak);
    rep.truePeakDb = linToDb(std::max(tp, peak));
    rep.rmsDb = n > 0 ? linToDb(float(std::sqrt(sumSq / (2.0 * n)))) : -120.0f;
    return rep;
}

} // namespace od2
