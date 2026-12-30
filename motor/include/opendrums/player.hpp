// OpenDrums — motor novo: Rig imutável + DrumEngine (fases 1–2).
// Rig = Kit carregado + runtime por slot (RR, hi-hat, mics), montado na
// thread de carga. DrumEngine renderiza blocos sample-accurate a partir de
// eventos MIDI (nota/CC), com choke groups, hi-hat CC contínuo com
// histerese + chick/splash, humanização determinística (seed) e
// round-robin por take inteiro (stems alinhados). Zero alocação no render:
// arrays fixos, fila de agendamento fixa, nenhum contêiner cresce aqui.
#pragma once

#include "pack.hpp"

#include <array>
#include <cstring>

namespace od2 {

inline constexpr int kMaxSlots = 32;
// Tetos pelos packs reais convertidos (28/12/2026): Metal tem 75 camadas
// numa articulação, Hat 23 articulações, Rusty/Jazz/Unruly 21–22. Os
// tetos antigos (16/16) rejeitavam esses kits no Rig.
inline constexpr int kMaxArticulations = 32;
inline constexpr int kMaxLayers = 128;

struct SlotRuntime {
    int pieceIndex = -1;
    float gainDb = 0.0f;          // volume da peça no slot (preset)
    float tuneSemitones = 0.0f;   // offset além do tune da peça
    float pan = 0.0f;
    float micGain[4] = {1.0f, 1.0f, 1.0f, 1.0f}; // close, overhead, room, bleed
    // hi-hat: articulações com openness, ordenadas por abertura
    int hatArt[kMaxArticulations];
    float hatLevel[kMaxArticulations];
    int hatCount = 0;
    int pedalArt = -1;            // articulação "pedal" (chick), se houver
    SlotRuntime() { for (int i = 0; i < kMaxArticulations; ++i) hatArt[i] = -1; }
};

class Rig {
public:
    // Toma posse do Kit (move) e religa slot->peça por índice: ponteiro cru
    // não sobrevive a cópia do Kit, índice sobrevive.
    bool build(Kit&& kitIn, std::string& error) {
        if (int(kitIn.slots.size()) > kMaxSlots) { error = "slots demais p/ o Rig"; return false; }
        std::array<int, kMaxSlots> pieceIdx;
        pieceIdx.fill(-1);
        for (std::size_t i = 0; i < kitIn.slots.size(); ++i) {
            const Piece* p = kitIn.slots[i].piece;
            if (p && !kitIn.pieces.empty()) {
                const auto idx = p - kitIn.pieces.data();
                if (idx >= 0 && idx < int(kitIn.pieces.size())) pieceIdx[i] = int(idx);
            }
        }
        kit_ = std::move(kitIn);
        slotCount_ = int(kit_.slots.size());
        for (int i = 0; i < slotCount_; ++i) {
            Slot& slot = kit_.slots[std::size_t(i)];
            slot.piece = pieceIdx[std::size_t(i)] >= 0
                             ? &kit_.pieces[std::size_t(pieceIdx[std::size_t(i)])] : nullptr;
            SlotRuntime& rt = runtime_[std::size_t(i)];
            rt = SlotRuntime{};
            rt.pieceIndex = pieceIdx[std::size_t(i)];
            if (!slot.piece) continue;
            const Piece& piece = *slot.piece;
            if (int(piece.articulations.size()) > kMaxArticulations) {
                error = "articulacoes demais: " + piece.id; return false;
            }
            for (int a = 0; a < int(piece.articulations.size()); ++a) {
                const Articulation& art = piece.articulations[std::size_t(a)];
                if (int(art.layers.size()) > kMaxLayers) {
                    error = "camadas demais: " + piece.id + "/" + art.id; return false;
                }
                if (art.id == "pedal") rt.pedalArt = a;
                if (art.openness >= 0.0f && rt.hatCount < kMaxArticulations) {
                    int pos = rt.hatCount++;
                    while (pos > 0 && rt.hatLevel[pos - 1] > art.openness) {
                        rt.hatLevel[pos] = rt.hatLevel[pos - 1];
                        rt.hatArt[pos] = rt.hatArt[pos - 1];
                        --pos;
                    }
                    rt.hatLevel[pos] = art.openness;
                    rt.hatArt[pos] = a;
                }
            }
        }
        // mapa nota -> (slot, articulação) resolvido uma vez, fora do render.
        // Slot ausente no kit (ex.: Studio sem tom2, Jazz sem crash2) cai
        // p/ a peça vizinha da família — nota/clique nunca caem no vazio
        // (bug v0.1.6: tom2 do Studio mudo). Articulação ausente cai p/
        // "hit" da mesma peça (ex.: sidestick que o pack não tem).
        noteSlot_.fill(-1); noteArt_.fill(-1);
        for (int note = 0; note < 128; ++note) {
            auto target = defaultMidiTarget(note);
            if (!target) continue;
            const int s = slotIndexWithFallback(target->slot);
            if (s < 0) continue;
            const Piece* p = kit_.slots[std::size_t(s)].piece;
            if (!p) continue;
            for (int a = 0; a < int(p->articulations.size()); ++a)
                if (p->articulations[std::size_t(a)].id == target->articulation) {
                    noteSlot_[std::size_t(note)] = s;
                    noteArt_[std::size_t(note)] = a;
                    break;
                }
            if (noteSlot_[std::size_t(note)] < 0)
                for (int a = 0; a < int(p->articulations.size()); ++a)
                    if (p->articulations[std::size_t(a)].id == "hit") {
                        noteSlot_[std::size_t(note)] = s;
                        noteArt_[std::size_t(note)] = a;
                        break;
                    }
            // hi-hat sem articulação closed/open exata: cai p/ seleção por CC
            if (noteSlot_[std::size_t(note)] < 0 &&
                std::string(target->slot) == "hihat" &&
                runtime_[std::size_t(s)].hatCount > 0) {
                noteSlot_[std::size_t(note)] = s;
                noteArt_[std::size_t(note)] = -2; // -2 = escolher pela abertura
            }
        }
        return true;
    }

    const Kit& kit() const { return kit_; }
    Kit& kitMutable() { return kit_; } // carga/adoção de peça, fora do render
    bool streaming() const { return kit_.streamedLoad; }
    std::shared_ptr<StreamStats> streamStats() const { return kit_.streamStats; }
    // Offline (calibração A/B): zera gainDb de peça/articulação/stem p/
    // renderizar o "antes" sem recarregar o pack. Não usar no render RT.
    void zeroCalibrationGains() {
        for (auto& piece : kit_.pieces) {
            piece.gainDb = 0.0f;
            for (auto& art : piece.articulations) {
                art.gainDb = 0.0f;
                for (auto& layer : art.layers)
                    for (auto& take : layer.roundRobin)
                        for (auto& stem : take.stems) stem.gainDb = 0.0f;
            }
        }
    }
    int slotCount() const { return slotCount_; }
    const Slot& slot(int i) const { return kit_.slots[std::size_t(i)]; }
    SlotRuntime& runtime(int i) { return runtime_[std::size_t(i)]; }
    const SlotRuntime& runtime(int i) const { return runtime_[std::size_t(i)]; }
    int slotIndex(const std::string& id) const {
        for (int i = 0; i < slotCount_; ++i)
            if (kit_.slots[std::size_t(i)].id == id) return i;
        return -1;
    }
    // Slot pedido ou, se o kit não o tem, a peça vizinha da mesma
    // família (tons: tom1<tom2<tom3<floor, vizinho mais próximo, empate
    // p/ o mais agudo; pratos: crash2/splash/china -> crash presente).
    // -1 só se a família inteira estiver ausente. Usado pelo mapa MIDI
    // e pela audição (clique na cena).
    int slotIndexWithFallback(const std::string& id) const {
        const int exact = slotIndex(id);
        if (exact >= 0 && kit_.slots[std::size_t(exact)].piece) return exact;
        static const char* const kToms[] = {"tom1", "tom2", "tom3", "floor"};
        for (int i = 0; i < 4; ++i) {
            if (id != kToms[i]) continue;
            for (int d = 1; d < 4; ++d) {
                if (i - d >= 0) {
                    const int s = slotIndex(kToms[i - d]);
                    if (s >= 0 && kit_.slots[std::size_t(s)].piece) return s;
                }
                if (i + d < 4) {
                    const int s = slotIndex(kToms[i + d]);
                    if (s >= 0 && kit_.slots[std::size_t(s)].piece) return s;
                }
            }
            return -1;
        }
        if (id == "crash2" || id == "splash" || id == "china") {
            for (const char* alt : {"crash1", "crash2", "ride"}) {
                const int s = slotIndex(alt);
                if (s >= 0 && kit_.slots[std::size_t(s)].piece) return s;
            }
        }
        return exact;
    }
    int noteSlot(int note) const { return (note >= 0 && note < 128) ? noteSlot_[std::size_t(note)] : -1; }
    int noteArt(int note) const { return (note >= 0 && note < 128) ? noteArt_[std::size_t(note)] : -1; }

private:
    Kit kit_;
    int slotCount_ = 0;
    std::array<SlotRuntime, kMaxSlots> runtime_{};
    std::array<int, 128> noteSlot_{};
    std::array<int, 128> noteArt_{};
};

struct MidiEvent {
    enum class Type { NoteOn, NoteOff, ControlChange };
    int offset = 0;       // amostra dentro do bloco
    Type type = Type::NoteOn;
    int data1 = 0;        // nota ou CC
    int data2 = 0;        // velocity ou valor
};

struct EngineParams {
    float humanizeVelocity = 0.0f;  // 0..1
    float humanizeTiming = 0.0f;    // 0..1 (só atrasa; latência declarada na fase JUCE)
    float humanizeMaxMs = 12.0f;
    // ganho ~ (vel/127)^exp * ganho da camada. exp 0,35: as camadas
    // gravadas JÁ carregam a dinâmica (caixa: -24 -> -2,5 dBFS da camada
    // baixa à alta); 0,8 somava -15 dB no ghost e apagava a dinâmica
    // humanizada. 0,35 é só o resíduo (CALIBRACAO-GANHOS.md).
    float velocityCurveExp = 0.35f;
    float layerFloorGain = 0.82f;  // compensação intra-camada (model.hpp)
    int hatCc = kHatCcDefault;
    bool hatCcInvert = false;
    bool chickEnabled = true;
    bool splashEnabled = true;
    bool chokeOnNoteOff = false;    // e-drums: soltar = abafar prato
    float chokeFadeMs = 12.0f;      // choke de grupo (hat fechando é mais rápido, ver CC)
};

class DrumEngine {
public:
    void prepare(double sr, const Rig* rig) {
        sr_ = sr; rig_ = rig;
        voices_.prepare(sr);
        voices_.setStreamStats(rig ? rig->streamStats() : nullptr);
        resetState();
    }
    void setParams(const EngineParams& p) { params_ = p; }
    const EngineParams& params() const { return params_; }
    // Seed fixa = render offline reproduzível; reseta ao carregar preset.
    void resetSeeds(std::uint32_t seed = 42) {
        humanizer_ = Humanizer(seed);
        rrRng_.seed(seed ^ 0x9E3779B9u);
        std::memset(lastTake_, -1, sizeof(lastTake_));
        hatSelector_ = HatSelector{};
    }
    void resetState() {
        voices_.allSoundOff(1.0f);
        absSample_ = 0;
        scheduledCount_ = 0;
        openness_ = 0.0f; ccSeen_ = false; lastCcSample_ = -1;
        chick_ = PedalChick{}; chick_.prevOpenness = 0.0f;
        prevOpenness_ = 0.0f; prevCcSample_ = 0;
        lastChickSample_ = -1; splashArmed_ = false; hatWasOpen_ = false;
        droppedScheduled_ = 0;
        resetSeeds();
    }
    int activeVoices() const { return voices_.activeVoices(); }
    float hatOpenness() const { return openness_; }
    int droppedScheduled() const { return droppedScheduled_; }
    void allSoundOff(float fadeMs = 10.0f) { voices_.allSoundOff(fadeMs); scheduledCount_ = 0; }
    void chokeGroup(int group, float fadeMs) { voices_.choke(group, fadeMs); }

    // Disparo direto (clique na peça / groove player), sem mapa MIDI.
    void triggerSlot(int slotIdx, int artIdx, int velocity, bool humanizeTiming = true) {
        fire(slotIdx, artIdx, velocity, humanizeTiming);
    }

    // Eventos ordenados por offset. Soma nos buffers (não limpa).
    void render(const MidiEvent* events, int nEvents, const VoiceOutputs& out, int n) {
        if (!rig_ || n <= 0) return;
        int cursor = 0;
        for (int e = 0; e < nEvents; ++e) {
            const int off = std::clamp(events[e].offset, cursor, n);
            renderUntil(out, cursor, off);
            cursor = off;
            curOffset_ = off;
            handleEvent(events[e]);
        }
        curOffset_ = n;
        renderUntil(out, cursor, n);
        absSample_ += n;
        curOffset_ = 0;
    }

private:
    std::int64_t nowSample() const { return absSample_ + curOffset_; }
    struct Scheduled {
        std::int64_t atSample = 0; // absoluto
        int slot = -1, art = -1, velocity = 0;
    };
    static constexpr int kMaxScheduled = 512;

    void renderSlice(const VoiceOutputs& out, int from, int to) {
        if (to <= from) return;
        VoiceOutputs o = out;
        for (int i = 0; i < kNumStrips; ++i) {
            if (o.closeL[i]) o.closeL[i] += from;
            if (o.closeR[i]) o.closeR[i] += from;
        }
        if (o.overheadL) o.overheadL += from;
        if (o.overheadR) o.overheadR += from;
        if (o.roomL) o.roomL += from;
        if (o.roomR) o.roomR += from;
        voices_.render(o, to - from);
    }
    // Renderiza [from,to) disparando agendados (humanização) na amostra certa.
    void renderUntil(const VoiceOutputs& out, int from, int to) {
        int cursor = from;
        while (true) {
            int nextIdx = -1;
            std::int64_t nextAt = 0;
            for (int i = 0; i < scheduledCount_; ++i) {
                const std::int64_t rel = scheduled_[std::size_t(i)].atSample - absSample_;
                if (rel < to && (nextIdx < 0 || scheduled_[std::size_t(i)].atSample < nextAt)) {
                    nextIdx = i; nextAt = scheduled_[std::size_t(i)].atSample;
                }
            }
            if (nextIdx < 0) break;
            const int at = int(std::clamp<std::int64_t>(nextAt - absSample_, cursor, to));
            renderSlice(out, cursor, at);
            cursor = at;
            const Scheduled s = scheduled_[std::size_t(nextIdx)];
            scheduled_[std::size_t(nextIdx)] = scheduled_[std::size_t(--scheduledCount_)];
            fireNow(s.slot, s.art, s.velocity);
        }
        renderSlice(out, cursor, to);
    }

    void handleEvent(const MidiEvent& e) {
        if (e.type == MidiEvent::Type::ControlChange) {
            if (e.data1 == params_.hatCc) onHatCc(e.data2);
            return;
        }
        const int slotIdx = rig_->noteSlot(e.data1);
        if (slotIdx < 0) return;
        if (e.type == MidiEvent::Type::NoteOff || e.data2 == 0) {
            if (params_.chokeOnNoteOff) {
                const int g = rig_->slot(slotIdx).chokeGroup;
                if (g > 0) voices_.choke(g, 30.0f);
            }
            return;
        }
        int artIdx = rig_->noteArt(e.data1);
        const SlotRuntime& rt = rig_->runtime(slotIdx);
        const bool isHat = rt.hatCount > 0 && (e.data1 == 42 || e.data1 == 46 || artIdx == -2);
        if (isHat) {
            // Abertura real do CC se recente (< 2 s); senão infere da nota.
            const bool ccRecent = ccSeen_ && (nowSample() - lastCcSample_) < std::int64_t(2.0 * sr_);
            const float open = ccRecent ? openness_ : (e.data1 == 46 ? 1.0f : 0.0f);
            const int pick = hatSelector_.select(rt.hatLevel, rt.hatCount, open);
            if (pick >= 0) artIdx = rt.hatArt[pick];
        }
        if (artIdx >= 0) fire(slotIdx, artIdx, e.data2, true);
    }

    void onHatCc(int value) {
        const float open = opennessFromCc(value, params_.hatCcInvert);
        const double nowSec = double(nowSample()) / sr_;
        const double dt = std::max(1e-4, double(nowSample() - prevCcSample_) / sr_);
        const float closeSpeed = (prevOpenness_ - open) / float(dt); // + fechando
        const float openSpeed = (open - prevOpenness_) / float(dt);
        openness_ = open; ccSeen_ = true; lastCcSample_ = nowSample();

        const int hatSlot = rig_->slotIndex("hihat");
        const int chickVel = chick_.update(open, nowSec);
        bool chokedByChick = false;
        if (hatSlot >= 0 && chickVel > 0) {
            lastChickSample_ = nowSample();
            splashArmed_ = true;
            if (params_.chickEnabled && rig_->runtime(hatSlot).pedalArt >= 0) {
                fire(hatSlot, rig_->runtime(hatSlot).pedalArt, chickVel, false);
                chokedByChick = true; // noteOn do grupo já esvanece as abertas
            }
        }
        // Fechar o pedal abafa vozes abertas mesmo sem chick audível
        // (inclusive fechamento gradual, em vários CCs); fade mais curto
        // quanto mais rápido o fechamento (3..15 ms).
        if (open > 0.25f) hatWasOpen_ = true;
        if (hatSlot >= 0 && !chokedByChick && hatWasOpen_ && open <= 0.12f) {
            const int g = rig_->slot(hatSlot).chokeGroup;
            if (g > 0) voices_.choke(g, std::clamp(15.0f - closeSpeed * 2.0f, 3.0f, 15.0f));
            hatWasOpen_ = false;
        }
        if (chokedByChick) hatWasOpen_ = false;
        // Splash: abrir rápido logo após o chick.
        if (hatSlot >= 0 && params_.splashEnabled && splashArmed_ &&
            lastChickSample_ >= 0 && nowSample() - lastChickSample_ < std::int64_t(0.3 * sr_) &&
            prevOpenness_ < 0.5f && open >= 0.5f && openSpeed > 2.5f) {
            splashArmed_ = false;
            const SlotRuntime& rt = rig_->runtime(hatSlot);
            if (rt.hatCount > 0) {
                const int vel = std::clamp(int(35.0f + openSpeed * 8.0f), 1, 127);
                fire(hatSlot, rt.hatArt[rt.hatCount - 1], vel, false);
            }
        }
        prevOpenness_ = open;
        prevCcSample_ = nowSample();
    }

    void fire(int slotIdx, int artIdx, int velocity, bool humanizeTiming) {
        if (humanizeTiming && params_.humanizeTiming > 0.0f) {
            const float delayMs = humanizer_.timingDelayMs(params_.humanizeTiming,
                                                           params_.humanizeMaxMs);
            const std::int64_t delay = std::int64_t(delayMs * 0.001 * sr_ + 0.5);
            if (delay > 0) {
                if (scheduledCount_ >= kMaxScheduled) { ++droppedScheduled_; return; }
                scheduled_[std::size_t(scheduledCount_++)] =
                    Scheduled{nowSample() + delay, slotIdx, artIdx, velocity};
                return;
            }
        }
        fireNow(slotIdx, artIdx, velocity);
    }

    void fireNow(int slotIdx, int artIdx, int velocity) {
        if (slotIdx < 0 || slotIdx >= rig_->slotCount()) return;
        const Slot& slot = rig_->slot(slotIdx);
        const SlotRuntime& rt = rig_->runtime(slotIdx);
        if (!slot.piece || artIdx < 0 || artIdx >= int(slot.piece->articulations.size())) return;
        const Articulation& art = slot.piece->articulations[std::size_t(artIdx)];
        const int vel = humanizer_.velocity(std::clamp(velocity, 1, 127),
                                            params_.humanizeVelocity);
        const VelocityLayer* layer = selectLayer(art, vel);
        if (!layer || layer->roundRobin.empty()) return;
        const int layerIdx = int(layer - art.layers.data());
        // Round-robin do take inteiro, sem repetir o anterior (por slot/art/camada).
        const int count = int(layer->roundRobin.size());
        int pick = 0;
        if (count > 1) {
            std::uniform_int_distribution<int> dist(0, count - 1);
            pick = dist(rrRng_);
            if (pick == lastTake_[slotIdx][artIdx][layerIdx]) pick = (pick + 1) % count;
        }
        lastTake_[slotIdx][artIdx][layerIdx] = pick;
        const Take& take = layer->roundRobin[std::size_t(pick)];
        const float gain = layerVelocityGain(*layer, vel, params_.layerFloorGain) *
                           std::pow(float(vel) / 127.0f, params_.velocityCurveExp) *
                           dbToLin(slot.piece->gainDb + art.gainDb + rt.gainDb);
        voices_.noteOn(take, slot.strip, slot.chokeGroup, gain, rt.pan,
                       slot.piece->tuneSemitones + rt.tuneSemitones, rt.micGain,
                       params_.chokeFadeMs, take.sampleRate);
    }

    double sr_ = 48000.0;
    const Rig* rig_ = nullptr;
    VoiceEngine voices_;
    EngineParams params_;
    Humanizer humanizer_{42};
    std::mt19937 rrRng_{42};
    HatSelector hatSelector_;
    PedalChick chick_;
    std::int16_t lastTake_[kMaxSlots][kMaxArticulations][kMaxLayers];
    std::array<Scheduled, kMaxScheduled> scheduled_{};
    int scheduledCount_ = 0;
    int droppedScheduled_ = 0;
    std::int64_t absSample_ = 0;
    int curOffset_ = 0; // dentro do bloco corrente (sample-accurate)
    float openness_ = 0.0f, prevOpenness_ = 0.0f;
    bool ccSeen_ = false;
    std::int64_t lastCcSample_ = -1, prevCcSample_ = 0, lastChickSample_ = -1;
    bool splashArmed_ = false;
    bool hatWasOpen_ = false;
};

} // namespace od2
