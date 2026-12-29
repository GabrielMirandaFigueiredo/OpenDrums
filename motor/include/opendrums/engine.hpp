// OpenDrums — motor novo: vozes multi-mic, choke, mapa MIDI, strips.
// Esqueleto testável sem JUCE. Regra RT: render() não aloca, não trava,
// não libera memória; takes são imutáveis e vivem no Rig (thread de carga).
#pragma once

#include "model.hpp"

#include <array>
#include <cstring>

namespace od2 {

// 14 strips aprovadas, nesta ordem (plaquetas do mixer).
inline constexpr std::array<const char*, 14> kStripIds = {
    "kick", "snare", "tom1", "tom2", "tom3", "floor", "hihat",
    "crash1", "crash2", "ride", "splash", "china", "cowbell", "tambourine"};
inline constexpr int kNumStrips = 14;

inline int stripIndex(const std::string& id) {
    for (int i = 0; i < kNumStrips; ++i) if (id == kStripIds[std::size_t(i)]) return i;
    return -1;
}

// ---------- mapa MIDI padrão (General MIDI + articulações estendidas) ----------
struct MidiTarget {
    const char* slot;
    const char* articulation;
};
inline std::optional<MidiTarget> defaultMidiTarget(int note) {
    switch (note) {
        case 35: case 36: return MidiTarget{"kick", "hit"};
        case 37: return MidiTarget{"snare", "sidestick"};
        case 38: return MidiTarget{"snare", "hit"};
        case 40: return MidiTarget{"snare", "rimshot"};
        case 41: case 43: return MidiTarget{"floor", "hit"};
        case 42: return MidiTarget{"hihat", "closed"};   // abertura real vem do CC
        case 44: return MidiTarget{"hihat", "pedal"};
        case 45: return MidiTarget{"tom3", "hit"};
        case 47: case 48: return MidiTarget{"tom2", "hit"};
        case 50: return MidiTarget{"tom1", "hit"};
        case 46: return MidiTarget{"hihat", "open"};     // abertura real vem do CC
        case 49: return MidiTarget{"crash1", "hit"};
        case 51: case 59: return MidiTarget{"ride", "hit"};
        case 52: return MidiTarget{"china", "hit"};
        case 53: return MidiTarget{"ride", "bell"};
        case 54: return MidiTarget{"tambourine", "hit"};
        case 55: return MidiTarget{"splash", "hit"};
        case 56: return MidiTarget{"cowbell", "hit"};
        case 57: return MidiTarget{"crash2", "hit"};
        default: return std::nullopt;
    }
}
inline constexpr int kHatCcDefault = 4; // CC4 = pedal do hi-hat (configurável)

// ---------- vozes ----------
struct Voice {
    const Take* take = nullptr;
    double pos = 0.0;      // posição comum a todos os stems (alinhamento de fase)
    double step = 1.0;     // tune + conversão de sample rate
    float gain = 1.0f;     // velocity * peça * camada
    float pan = 0.0f;
    float micGain[4] = {1.0f, 1.0f, 1.0f, 1.0f}; // close, overhead, room, bleed
    // Ganho resolvido por stem (gainDb/polaridade/micGain), pré-computado no
    // noteOn: render não chama pow() por amostra. Um ganho por STEM (não
    // por kind): pack real tem 2 close + bleed + OH + room no mesmo take;
    // a versão anterior só resolvia os 3 primeiros stems e o resto (OH,
    // room, bleed) entrava a unity — bug de ganho, não calibração.
    float stemGain[kMaxStemsPerTake] = {};
    float fade = 1.0f;
    float fadeStep = 0.0f; // >0 = esvanecendo (choke/roubo de voz)
    int strip = -1;
    int chokeGroup = 0;
    std::uint64_t order = 0;
    bool active = false;
    // Streaming: fontes da cauda seguradas pela voz (anti-evicção +
    // lifetime). Liberadas ao fim da voz/roubo/destruição do engine.
    std::array<std::shared_ptr<StreamSource>, kMaxStemsPerTake> streamSources;
    int streamCount = 0;
    void releaseStreams() {
        for (int i = 0; i < streamCount; ++i) {
            if (streamSources[std::size_t(i)])
                streamSources[std::size_t(i)]->activeVoices.fetch_sub(
                    1, std::memory_order_acq_rel);
            streamSources[std::size_t(i)].reset();
        }
        streamCount = 0;
    }
};

// Saídas do motor de vozes: close por strip + buses de mic do kit.
// Overhead/room NÃO entram na strip da peça: são a sala do kit inteiro.
struct VoiceOutputs {
    float* closeL[kNumStrips];
    float* closeR[kNumStrips];
    float* overheadL; float* overheadR;
    float* roomL;     float* roomR;
};

class VoiceEngine {
public:
    static constexpr int kMaxVoices = 128;
    ~VoiceEngine() { for (auto& v : voices_) v.releaseStreams(); }
    void prepare(double sr) { sr_ = sr; }
    // Estatísticas/época do streaming do kit (DrumEngine liga no prepare).
    void setStreamStats(std::shared_ptr<StreamStats> stats) {
        streamStats_ = std::move(stats);
    }
    int activeVoices() const {
        int n = 0; for (const auto& v : voices_) n += v.active ? 1 : 0; return n;
    }

    // Dispara um take. Se chokeGroup > 0, vozes anteriores do grupo
    // esvanecem (hi-hat fechando, crash abafado) — fade curto, sem clique.
    // srcSampleRate: SR nativo do take (0 = mesmo do host). Passo de leitura
    // = tune * srcSR/hostSR, sem resample destrutivo na conversão.
    void noteOn(const Take& take, int strip, int chokeGroup, float gain, float pan,
                float tuneSemitones, const float micGain[4], float chokeFadeMs = 12.0f,
                double srcSampleRate = 0.0) {
        if (chokeGroup > 0) choke(chokeGroup, chokeFadeMs);
        Voice* slot = nullptr;
        for (auto& v : voices_) if (!v.active) { slot = &v; break; }
        if (!slot) slot = stealVoice();
        Voice& v = *slot;
        v.releaseStreams(); // voz roubada/reutilizada solta a cauda antiga
        v = Voice{};
        v.take = &take;
        const double srcSr = srcSampleRate > 0.0 ? srcSampleRate : take.sampleRate;
        v.step = std::pow(2.0, tuneSemitones / 12.0) * (srcSr > 0.0 ? srcSr / sr_ : 1.0);
        v.gain = gain; v.pan = pan; v.strip = strip; v.chokeGroup = chokeGroup;
        for (int k = 0; k < 4; ++k) v.micGain[k] = micGain[k];
        for (std::size_t s = 0; s < take.stems.size() && s < std::size_t(kMaxStemsPerTake); ++s) {
            const MicStem& stem = take.stems[s];
            const int k = stem.kind == MicKind::Close ? 0
                        : stem.kind == MicKind::Overhead ? 1
                        : stem.kind == MicKind::Room ? 2 : 3;
            v.stemGain[s] = dbToLin(stem.gainDb) * (stem.invertPolarity ? -1.0f : 1.0f)
                            * micGain[k];
            if (stem.stream && v.streamCount < kMaxStemsPerTake) {
                // Ataque já está na RAM (preload): disparo sem latência.
                // A cauda é pedida agora p/ chegar antes do preload acabar.
                stem.stream->activeVoices.fetch_add(1, std::memory_order_acq_rel);
                v.streamSources[std::size_t(v.streamCount++)] = stem.stream;
                stem.stream->requestRange(
                    0, stem.stream->preloadFrames +
                           kStreamLookaheadChunks * kStreamChunkFrames);
            }
        }
        v.order = ++order_;
        v.active = true;
    }

    void choke(int group, float fadeMs = 12.0f) {
        const float step = float(1.0 / std::max(1.0, fadeMs * 0.001 * sr_));
        for (auto& v : voices_)
            if (v.active && v.chokeGroup == group && v.fadeStep == 0.0f) v.fadeStep = step;
    }

    void allSoundOff(float fadeMs = 10.0f) {
        const float step = float(1.0 / std::max(1.0, fadeMs * 0.001 * sr_));
        for (auto& v : voices_) if (v.active && v.fadeStep == 0.0f) v.fadeStep = step;
    }

    // Soma (não limpa) nos buffers. Interpolação cúbica Catmull-Rom (fase 1;
    // sinc janelada fica como refinamento medido, mesmo contrato).
    // Zero alocação: só arrays fixos e leitura dos stems imutáveis.
    void render(const VoiceOutputs& out, int n) {
        if (streamStats_)
            streamStats_->renderEpoch.fetch_add(1, std::memory_order_relaxed);
        for (auto& v : voices_) {
            if (!v.active || !v.take) continue;
            // Streaming: mantém o decode à frente da voz e conta underrun
            // (chunk necessário neste bloco ainda não chegou = silêncio
            // naquele trecho; o ataque nunca espera, é preload).
            if (v.streamCount > 0) {
                const std::int64_t blockEnd =
                    std::int64_t(v.pos + v.step * n) + 2;
                for (std::size_t sIdx = 0; sIdx < v.take->stems.size(); ++sIdx) {
                    const MicStem& stem = v.take->stems[sIdx];
                    if (!stem.stream) continue;
                    const std::int64_t from =
                        std::max<std::int64_t>(0, std::int64_t(v.pos) -
                                                      stem.delaySamples);
                    const std::int64_t needEnd = blockEnd - stem.delaySamples;
                    if (!stem.stream->rangeReady(from, needEnd) && streamStats_)
                        streamStats_->underrunStemBlocks.fetch_add(
                            1, std::memory_order_relaxed);
                    stem.stream->requestRange(
                        from, needEnd + kStreamLookaheadChunks * kStreamChunkFrames);
                }
            }
            const StereoGain pg = panGains(v.pan);
            for (int i = 0; i < n; ++i) {
                if (v.fadeStep > 0.0f) {
                    v.fade -= v.fadeStep;
                    if (v.fade <= 0.0f) {
                        v.active = false; v.releaseStreams(); break;
                    }
                }
                const double p = v.pos + v.step * i;
                if (p >= double(v.take->frames())) {
                    v.active = false; v.releaseStreams(); break;
                }
                const float g = v.gain * v.fade;
                for (std::size_t sIdx = 0; sIdx < v.take->stems.size(); ++sIdx) {
                    const MicStem& stem = v.take->stems[sIdx];
                    const double sp = p - stem.delaySamples;
                    if (sp < 0.0 || sp >= double(stem.frames())) continue;
                    const std::size_t idx = std::size_t(sp);
                    const float frac = float(sp - double(idx));
                    // stem.sample(): preload/RAM ou chunk streamado;
                    // chunk ausente = 0 (underrun), nunca espera.
                    auto sampleAt = [&](int ch) {
                        if (frac == 0.0f) return stem.sample(ch, std::int64_t(idx));
                        auto at = [&](long j) {
                            return (j < 0 || j >= long(stem.frames()))
                                       ? 0.0f
                                       : stem.sample(ch, j);
                        };
                        const float p0 = at(long(idx) - 1),
                                    p1 = stem.sample(ch, std::int64_t(idx));
                        const float p2 = at(long(idx) + 1), p3 = at(long(idx) + 2);
                        const float t = frac, t2 = t * t, t3 = t2 * t;
                        return 0.5f * ((2.0f * p1) + (-p0 + p2) * t +
                                       (2.0f * p0 - 5.0f * p1 + 4.0f * p2 - p3) * t2 +
                                       (-p0 + 3.0f * p1 - 3.0f * p2 + p3) * t3);
                    };
                    float sl = sampleAt(0);
                    float srgt = stem.isStereo() ? sampleAt(1) : sl;
                    const float mg = g * (sIdx < std::size_t(kMaxStemsPerTake) ? v.stemGain[sIdx] : 0.0f);
                    float* dstL = nullptr; float* dstR = nullptr;
                    float panL = 1.0f, panR = 1.0f;
                    switch (stem.kind) {
                        case MicKind::Bleed: // cola na strip da peça disparada (ganho baixo calibrado)
                        case MicKind::Close:
                            if (v.strip < 0 || v.strip >= kNumStrips) continue;
                            dstL = out.closeL[v.strip]; dstR = out.closeR[v.strip];
                            panL = pg.l; panR = pg.r;
                            sl *= mg; srgt *= mg;
                            break;
                        case MicKind::Overhead:
                            dstL = out.overheadL; dstR = out.overheadR;
                            sl *= mg; srgt *= mg;
                            break;
                        case MicKind::Room:
                            dstL = out.roomL; dstR = out.roomR;
                            sl *= mg; srgt *= mg;
                            break;
                    }
                    if (!dstL || !dstR) continue;
                    // Stem mono de close recebe pan; overhead/room já são a imagem estéreo.
                    if (stem.kind == MicKind::Close && !stem.isStereo()) {
                        dstL[i] += sl * panL * 1.41421356f;
                        dstR[i] += srgt * panR * 1.41421356f;
                    } else {
                        dstL[i] += sl; dstR[i] += srgt;
                    }
                }
            }
            if (v.active) v.pos += v.step * n;
        }
    }

private:
    // Roubo: voz em fade primeiro; senão a mais antiga e mais silenciosa.
    Voice* stealVoice() {
        Voice* best = &voices_[0];
        for (auto& v : voices_) {
            if (v.fadeStep > 0.0f) return &v;
            if (v.order < best->order) best = &v;
        }
        return best;
    }
    double sr_ = 48000.0;
    std::array<Voice, kMaxVoices> voices_{};
    std::uint64_t order_ = 0;
    std::shared_ptr<StreamStats> streamStats_;
};

} // namespace od2
