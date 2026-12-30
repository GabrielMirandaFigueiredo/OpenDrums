// OpenDrums — parâmetros APVTS (IDs estáveis; nunca renomear depois da v1).
// Mapa: MOTOR-NOVO.md §6/§11 + MIXER-SSL.md §5 (sends Rev/Comp em seção
// própria, SOLO/MUTE — não CUT). Contagem: 16 canais de mixer (14 strips
// + Overhead/Room) x 30 + 14 slots x 5 + buses/globais = ~579.
// TRIM: o parâmetro sempre existe (preset/automação não quebram), mas o
// DSP e a tela obedecem a OPENDRUMS_ENABLE_TRIM (CMake, padrão ligado =
// 18 knobs). Gabriel decide 17 x 18; desligar = variante de um flag,
// sem migração de preset. Idem DIM/MONO/CUT-do-paralelo: parâmetro
// existe, a tela final decide se mostra.
#pragma once

#include "MixerCore.h"
#include "opendrums/player.hpp"

#include <juce_audio_processors/juce_audio_processors.h>

#include <array>
#include <memory>
#include <string>
#include <vector>

#ifndef OPENDRUMS_ENABLE_TRIM
#define OPENDRUMS_ENABLE_TRIM 1
#endif

namespace odproc {

inline constexpr bool kTrimEnabled = OPENDRUMS_ENABLE_TRIM != 0;

// Nomes dos 16 canais de mixer (14 strips aprovadas + 2 buses de mic).
inline const std::array<const char*, kNumChannels>& channelIds() {
    static const std::array<const char*, kNumChannels> ids = {
        "kick", "snare", "tom1", "tom2", "tom3", "floor", "hihat",
        "crash1", "crash2", "ride", "splash", "china", "cowbell",
        "tambourine", "overhead", "room"};
    return ids;
}
inline const std::array<const char*, kNumChannels>& channelLabels() {
    static const std::array<const char*, kNumChannels> labels = {
        "Kick", "Snare", "Tom 1", "Tom 2", "Tom 3", "Floor", "Hi-Hat",
        "Crash 1", "Crash 2", "Ride", "Splash", "China", "Cowbell",
        "Tambourine", "Overhead", "Room"};
    return labels;
}

inline std::string stripParamId(int channel, const char* name) {
    return std::string("strip_") + channelIds()[std::size_t(channel)] + "_" + name;
}
inline std::string slotParamId(int slot, const char* name) {
    return std::string("slot_") + od2::kStripIds[std::size_t(slot)] + "_" + name;
}

namespace detail {
inline juce::NormalisableRange<float> logRange(float lo, float hi) {
    juce::NormalisableRange<float> r(lo, hi);
    r.setSkewForCentre(std::sqrt(lo * hi));
    return r;
}
} // namespace detail

inline juce::AudioProcessorValueTreeState::ParameterLayout createParameterLayout() {
    using namespace juce;
    AudioProcessorValueTreeState::ParameterLayout layout;
    auto addFloat = [&](const std::string& id, const String& name,
                        NormalisableRange<float> range, float def) {
        layout.add(std::make_unique<AudioParameterFloat>(
            ParameterID{id, 1}, name, range, def));
    };
    auto addBool = [&](const std::string& id, const String& name, bool def) {
        layout.add(std::make_unique<AudioParameterBool>(ParameterID{id, 1}, name, def));
    };
    auto addInt = [&](const std::string& id, const String& name, int lo, int hi, int def) {
        layout.add(std::make_unique<AudioParameterInt>(ParameterID{id, 1}, name, lo, hi, def));
    };

    // ---- 16 canais de mixer ----
    for (int ch = 0; ch < kNumChannels; ++ch) {
        const String label = channelLabels()[std::size_t(ch)];
        auto id = [&](const char* n) { return stripParamId(ch, n); };
        addFloat(id("trim_db"), label + " Trim", {-24.0f, 24.0f, 0.1f}, 0.0f);
        addBool(id("phase"), label + " Phase", false);
        addBool(id("eq_on"), label + " EQ On", false);
        // EQ 4 bandas: Hz (log) / dB / Q em todas; BELL só LF/HF.
        addFloat(id("eq_lf_freq"), label + " EQ LF Hz", detail::logRange(30.0f, 450.0f), 100.0f);
        addFloat(id("eq_lf_gain"), label + " EQ LF dB", {-15.0f, 15.0f, 0.1f}, 0.0f);
        addFloat(id("eq_lf_q"), label + " EQ LF Q", detail::logRange(0.4f, 8.0f), 0.9f);
        addBool(id("eq_lf_bell"), label + " EQ LF Bell", false);
        addFloat(id("eq_lmf_freq"), label + " EQ LMF Hz", detail::logRange(200.0f, 2500.0f), 500.0f);
        addFloat(id("eq_lmf_gain"), label + " EQ LMF dB", {-15.0f, 15.0f, 0.1f}, 0.0f);
        addFloat(id("eq_lmf_q"), label + " EQ LMF Q", detail::logRange(0.4f, 8.0f), 1.0f);
        addFloat(id("eq_hmf_freq"), label + " EQ HMF Hz", detail::logRange(600.0f, 7000.0f), 3000.0f);
        addFloat(id("eq_hmf_gain"), label + " EQ HMF dB", {-15.0f, 15.0f, 0.1f}, 0.0f);
        addFloat(id("eq_hmf_q"), label + " EQ HMF Q", detail::logRange(0.4f, 8.0f), 1.0f);
        addFloat(id("eq_hf_freq"), label + " EQ HF Hz", detail::logRange(1500.0f, 16000.0f), 8000.0f);
        addFloat(id("eq_hf_gain"), label + " EQ HF dB", {-15.0f, 15.0f, 0.1f}, 0.0f);
        addFloat(id("eq_hf_q"), label + " EQ HF Q", detail::logRange(0.4f, 8.0f), 0.9f);
        addBool(id("eq_hf_bell"), label + " EQ HF Bell", false);
        // Dynamics: attack contínuo (MOTOR) + FAST (MIXER-SSL) coexistem;
        // FAST ligado força attack 0,1 ms. Gabriel decide o que a tela mostra.
        addBool(id("comp_on"), label + " Comp On", false);
        addFloat(id("comp_threshold_db"), label + " Comp Threshold", {-40.0f, 0.0f, 0.1f}, -18.0f);
        addFloat(id("comp_ratio"), label + " Comp Ratio", detail::logRange(1.0f, 20.0f), 4.0f);
        addFloat(id("comp_attack_ms"), label + " Comp Attack", detail::logRange(0.1f, 100.0f), 10.0f);
        addFloat(id("comp_release_ms"), label + " Comp Release", detail::logRange(20.0f, 1200.0f), 150.0f);
        addFloat(id("comp_makeup_db"), label + " Comp Makeup", {0.0f, 24.0f, 0.1f}, 0.0f);
        addBool(id("comp_fast"), label + " Comp Fast", false);
        // Sends Rev/Comp (seção própria, pós-fader), pan, SOLO/MUTE, fader, rota.
        NormalisableRange<float> sendRange(0.0f, 1.0f);
        sendRange.setSkewForCentre(0.25f); // taper de áudio
        // Send Rev nasce aberto nas peças (0,25 = preset Natural): com
        // 0 em tudo, trocar de sala/knob de reverb convolvia silêncio
        // e o cenário mudava sem o som mudar (bug v0.1.6). Buses
        // Overhead/Room e percussão avulsa nascem fechados.
        addFloat(id("send_rev"), label + " Send Rev", sendRange,
                 ch < 10 ? 0.25f : 0.0f);
        addFloat(id("send_comp"), label + " Send Comp", sendRange, 0.0f);
        addFloat(id("pan"), label + " Pan", {-1.0f, 1.0f, 0.01f}, 0.0f);
        addBool(id("mute"), label + " Mute", false);
        addBool(id("solo"), label + " Solo", false);
        addFloat(id("fader_db"), label + " Fader", {-60.0f, 6.0f, 0.1f}, 0.0f);
        addInt(id("route_mask"), label + " Route", 0, (1 << 25) - 1, kDefaultRoute);
    }

    // ---- 14 slots (peça): volume/tune/níveis de mic ----
    // (pan do slot do MOTOR-NOVO §11 fica de fora: o pan da strip cobre;
    //  divergência nomeada p/ Gabriel/Tito conferirem.)
    for (int s = 0; s < od2::kNumStrips; ++s) {
        const String label = channelLabels()[std::size_t(s)];
        auto id = [&](const char* n) { return slotParamId(s, n); };
        addFloat(id("gain_db"), label + " Piece Gain", {-24.0f, 24.0f, 0.1f}, 0.0f);
        addFloat(id("tune_st"), label + " Tune", {-12.0f, 12.0f, 0.01f}, 0.0f);
        addFloat(id("mic_close_db"), label + " Mic Close", {-36.0f, 12.0f, 0.1f}, 0.0f);
        addFloat(id("mic_overhead_db"), label + " Mic Overhead", {-36.0f, 12.0f, 0.1f}, 0.0f);
        addFloat(id("mic_room_db"), label + " Mic Room", {-36.0f, 12.0f, 0.1f}, 0.0f);
        addFloat(id("mic_bleed_db"), label + " Mic Bleed", {-36.0f, 24.0f, 0.1f}, 0.0f); // calibracao no pack: -18 dB (CALIBRACAO-GANHOS.md)
    }

    // ---- Bus Paralelo (Comp) ----
    addFloat("par_threshold_db", "Parallel Threshold", {-40.0f, 0.0f, 0.1f}, -30.0f);
    addFloat("par_ratio", "Parallel Ratio", detail::logRange(1.0f, 20.0f), 8.0f);
    addFloat("par_attack_ms", "Parallel Attack", detail::logRange(0.1f, 100.0f), 1.0f);
    addFloat("par_release_ms", "Parallel Release", detail::logRange(20.0f, 1200.0f), 120.0f);
    addFloat("par_makeup_db", "Parallel Makeup", {0.0f, 24.0f, 0.1f}, 6.0f);
    addBool("par_fast", "Parallel Fast", true);
    addFloat("par_return_db", "Parallel Return", {-60.0f, 6.0f, 0.1f}, -8.0f);
    addBool("par_mute", "Parallel Mute", false);
    addInt("par_route_mask", "Parallel Route", 0, (1 << 25) - 1, kDefaultRoute);

    // ---- Bus Reverb: sala (8 + plate + gated, sem mola) + return/mix ----
    StringArray rooms;
    for (const auto& r : od2::roomSpecs()) rooms.add(r.id);
    layout.add(std::make_unique<AudioParameterChoice>(
        ParameterID{"rev_room", 1}, "Reverb Room", rooms, 5)); // sala-grande
    addFloat("rev_return_db", "Reverb Mix", {-60.0f, 6.0f, 0.1f}, -8.0f);
    addFloat("rev_size", "Reverb Size", detail::logRange(0.4f, 2.0f), 1.0f);
    addFloat("rev_predelay_ms", "Reverb Pre-Delay", {0.0f, 200.0f, 0.1f}, 0.0f);
    addFloat("rev_damping", "Reverb Damping", {0.0f, 1.0f, 0.01f}, 0.3f);
    addFloat("rev_width", "Reverb Width", {0.0f, 2.0f, 0.01f}, 1.0f);
    addBool("rev_mute", "Reverb Mute", false);
    addInt("rev_route_mask", "Reverb Route", 0, (1 << 25) - 1, kDefaultRoute);

    // ---- Master ----
    addFloat("master_fader_db", "Master Fader", {-60.0f, 6.0f, 0.1f}, 0.0f);
    addBool("master_dim", "Master Dim", false);
    addBool("master_mono", "Master Mono", false);

    // ---- Globais / motor ----
    addFloat("humanize_velocity", "Humanize Velocity", {0.0f, 1.0f, 0.01f}, 0.0f);
    addFloat("humanize_timing", "Humanize Timing", {0.0f, 1.0f, 0.01f}, 0.0f);
    addBool("humanize_timing_on", "Humanize Timing On", false); // padrão proposto: desligado ao vivo
    addFloat("velocity_curve", "Velocity Curve", {0.0f, 2.0f, 0.01f}, 0.35f); // camadas ja carregam a dinamica (CALIBRACAO-GANHOS.md)
    addInt("hat_cc", "Hi-Hat CC", 0, 127, od2::kHatCcDefault);
    addBool("hat_cc_invert", "Hi-Hat CC Invert", false);
    addBool("hat_chick_on", "Pedal Chick", true);
    addBool("hat_splash_on", "Pedal Splash", true);
    addBool("choke_on_note_off", "Choke On Note-Off", false);
    // Settings (decisão Gabriel 28/12/2026, Bleed C + streaming): padrão
    // é streaming com preload do ataque; ligado = carregar tudo na RAM.
    // Trocar recarrega o kit no modo novo (timer do processor). Entra no
    // estado do host e no preset como qualquer parâmetro APVTS.
    addBool("load_all_ram", "Load All Samples Into RAM", false);
    // Settings: equilibrar loudness entre kits/presets atenuando os
    // altos (Loudness.h; trim <= 0 dB pos-master, gate preservado).
    // Padrao ligado; entra no estado do host e no preset.
    addBool("loudness_balance_on", "Equilibrar volume entre kits", true);

    return layout;
}

// Snapshot resolvido por bloco a partir dos ponteiros crus do APVTS
// (sem alocação, sem lookup por string no caminho de áudio).
struct ParamRefs {
    struct Strip {
        std::atomic<float>*trim, *phase, *eqOn;
        std::atomic<float>*lfF, *lfG, *lfQ, *lfBell, *lmfF, *lmfG, *lmfQ;
        std::atomic<float>*hmfF, *hmfG, *hmfQ, *hfF, *hfG, *hfQ, *hfBell;
        std::atomic<float>*compOn, *thr, *ratio, *atk, *rel, *makeup, *fast;
        std::atomic<float>*sendRev, *sendComp, *pan, *mute, *solo, *fader, *route;
    };
    struct Slot { std::atomic<float>*gain, *tune, *micClose, *micOh, *micRoom, *micBleed; };
    std::array<Strip, kNumChannels> strip;
    std::array<Slot, od2::kNumStrips> slot;
    std::atomic<float>*parThr, *parRatio, *parAtk, *parRel, *parMakeup, *parFast,
        *parReturn, *parMute, *parRoute;
    std::atomic<float>*revRoom, *revReturn, *revSize, *revPredelay, *revDamping,
        *revWidth, *revMute, *revRoute;
    std::atomic<float>*masterFader, *masterDim, *masterMono;
    std::atomic<float>*humVel, *humTiming, *humTimingOn, *velCurve, *hatCc,
        *hatInvert, *chick, *splash, *chokeNoteOff, *loadAllRam,
        *loudnessBalance;

    void bind(juce::AudioProcessorValueTreeState& apvts) {
        auto get = [&](const std::string& id) {
            auto* p = apvts.getRawParameterValue(id);
            jassert(p != nullptr);
            return p;
        };
        for (int ch = 0; ch < kNumChannels; ++ch) {
            auto id = [&](const char* n) { return stripParamId(ch, n); };
            Strip& s = strip[std::size_t(ch)];
            s.trim = get(id("trim_db")); s.phase = get(id("phase")); s.eqOn = get(id("eq_on"));
            s.lfF = get(id("eq_lf_freq")); s.lfG = get(id("eq_lf_gain"));
            s.lfQ = get(id("eq_lf_q")); s.lfBell = get(id("eq_lf_bell"));
            s.lmfF = get(id("eq_lmf_freq")); s.lmfG = get(id("eq_lmf_gain")); s.lmfQ = get(id("eq_lmf_q"));
            s.hmfF = get(id("eq_hmf_freq")); s.hmfG = get(id("eq_hmf_gain")); s.hmfQ = get(id("eq_hmf_q"));
            s.hfF = get(id("eq_hf_freq")); s.hfG = get(id("eq_hf_gain"));
            s.hfQ = get(id("eq_hf_q")); s.hfBell = get(id("eq_hf_bell"));
            s.compOn = get(id("comp_on")); s.thr = get(id("comp_threshold_db"));
            s.ratio = get(id("comp_ratio")); s.atk = get(id("comp_attack_ms"));
            s.rel = get(id("comp_release_ms")); s.makeup = get(id("comp_makeup_db"));
            s.fast = get(id("comp_fast"));
            s.sendRev = get(id("send_rev")); s.sendComp = get(id("send_comp"));
            s.pan = get(id("pan")); s.mute = get(id("mute")); s.solo = get(id("solo"));
            s.fader = get(id("fader_db")); s.route = get(id("route_mask"));
        }
        for (int i = 0; i < od2::kNumStrips; ++i) {
            auto id = [&](const char* n) { return slotParamId(i, n); };
            Slot& s = slot[std::size_t(i)];
            s.gain = get(id("gain_db")); s.tune = get(id("tune_st"));
            s.micClose = get(id("mic_close_db")); s.micOh = get(id("mic_overhead_db"));
            s.micRoom = get(id("mic_room_db")); s.micBleed = get(id("mic_bleed_db"));
        }
        parThr = get("par_threshold_db"); parRatio = get("par_ratio");
        parAtk = get("par_attack_ms"); parRel = get("par_release_ms");
        parMakeup = get("par_makeup_db"); parFast = get("par_fast");
        parReturn = get("par_return_db"); parMute = get("par_mute");
        parRoute = get("par_route_mask");
        revRoom = get("rev_room"); revReturn = get("rev_return_db");
        revSize = get("rev_size"); revPredelay = get("rev_predelay_ms");
        revDamping = get("rev_damping"); revWidth = get("rev_width");
        revMute = get("rev_mute"); revRoute = get("rev_route_mask");
        masterFader = get("master_fader_db"); masterDim = get("master_dim");
        masterMono = get("master_mono");
        humVel = get("humanize_velocity"); humTiming = get("humanize_timing");
        humTimingOn = get("humanize_timing_on"); velCurve = get("velocity_curve");
        hatCc = get("hat_cc"); hatInvert = get("hat_cc_invert");
        chick = get("hat_chick_on"); splash = get("hat_splash_on");
        chokeNoteOff = get("choke_on_note_off");
        loadAllRam = get("load_all_ram");
        loudnessBalance = get("loudness_balance_on");
    }

    static float v(const std::atomic<float>* p) { return p->load(std::memory_order_relaxed); }
    static bool b(const std::atomic<float>* p) { return v(p) > 0.5f; }

    void readMixer(MixerParams& out) const {
        for (int ch = 0; ch < kNumChannels; ++ch) {
            const Strip& s = strip[std::size_t(ch)];
            StripParams& d = out.strip[std::size_t(ch)];
            d.trimDb = v(s.trim); d.phase = b(s.phase);
            d.eq.on = b(s.eqOn);
            d.eq.lf = {v(s.lfF), v(s.lfG), v(s.lfQ), b(s.lfBell)};
            d.eq.lmf = {v(s.lmfF), v(s.lmfG), v(s.lmfQ), true};
            d.eq.hmf = {v(s.hmfF), v(s.hmfG), v(s.hmfQ), true};
            d.eq.hf = {v(s.hfF), v(s.hfG), v(s.hfQ), b(s.hfBell)};
            d.comp.on = b(s.compOn); d.comp.thresholdDb = v(s.thr);
            d.comp.ratio = v(s.ratio); d.comp.attackMs = v(s.atk);
            d.comp.releaseMs = v(s.rel); d.comp.makeupDb = v(s.makeup);
            d.compFast = b(s.fast);
            d.sendRev = v(s.sendRev); d.sendComp = v(s.sendComp);
            d.pan = v(s.pan); d.mute = b(s.mute); d.solo = b(s.solo);
            d.faderDb = v(s.fader); d.routeMask = int(v(s.route));
        }
        out.parallel.comp.on = true;
        out.parallel.comp.thresholdDb = v(parThr);
        out.parallel.comp.ratio = v(parRatio);
        out.parallel.comp.attackMs = v(parAtk);
        out.parallel.comp.releaseMs = v(parRel);
        out.parallel.comp.makeupDb = v(parMakeup);
        out.parallel.fast = b(parFast);
        out.parallel.returnDb = v(parReturn);
        out.parallel.mute = b(parMute);
        out.parallel.routeMask = int(v(parRoute));
        out.reverb.returnDb = v(revReturn);
        out.reverb.damping = v(revDamping);
        out.reverb.width = v(revWidth);
        out.reverb.mute = b(revMute);
        out.reverb.routeMask = int(v(revRoute));
        out.master.faderDb = v(masterFader);
        out.master.dim = b(masterDim);
        out.master.mono = b(masterMono);
    }

    void readEngine(od2::EngineParams& out) const {
        out.humanizeVelocity = v(humVel);
        out.humanizeTiming = b(humTimingOn) ? v(humTiming) : 0.0f;
        out.velocityCurveExp = v(velCurve);
        out.hatCc = int(v(hatCc));
        out.hatCcInvert = b(hatInvert);
        out.chickEnabled = b(chick);
        out.splashEnabled = b(splash);
        out.chokeOnNoteOff = b(chokeNoteOff);
    }

    // Aplica volume/tune/mics do slot no runtime do Rig ativo.
    // (Rig é imutável nas peças; runtime é o ajuste vivo do preset.)
    void applySlots(od2::Rig& rig) const {
        for (int i = 0; i < od2::kNumStrips; ++i) {
            const int slotIdx = rig.slotIndex(od2::kStripIds[std::size_t(i)]);
            if (slotIdx < 0) continue;
            od2::SlotRuntime& rt = rig.runtime(slotIdx);
            const Slot& s = slot[std::size_t(i)];
            rt.gainDb = v(s.gain);
            rt.tuneSemitones = v(s.tune);
            rt.micGain[0] = od2::dbToLin(v(s.micClose));
            rt.micGain[1] = od2::dbToLin(v(s.micOh));
            rt.micGain[2] = od2::dbToLin(v(s.micRoom));
            rt.micGain[3] = od2::dbToLin(v(s.micBleed));
        }
    }
};

} // namespace odproc
