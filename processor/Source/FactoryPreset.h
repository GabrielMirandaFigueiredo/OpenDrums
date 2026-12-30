// OpenDrums — tradutor de preset de fábrica (28/12/2026).
//
// Os 74 presets de presets/<kit>/*.json (11 kits x 6 + 8 de
// percussão, esquema aprovado por Gabriel em 29/12/2026)
// têm formato próprio de desenho. Este header traduz p/ o
// PresetData do processor (kit + slotPieces + parâmetros APVTS
// reais de Params.h), sem inventar parâmetro que não existe:
//
//   pieces[slot].volumeDb      -> slot_<slot>_gain_db
//   pieces[slot].tuneSemitones -> slot_<slot>_tune_st
//   pieces[slot].micGainDb.*   -> slot_<slot>_mic_{close,overhead,room}_db
//                                 (null = mic ausente na fonte -> -36 dB)
//   mixer.strips[]             -> strip_<canal>_* (EQ4/comp/fader/
//                                 pan/sends/mute/solo/fase/rota)
//   mixer.buses.overhead/room  -> strip_overhead_*/strip_room_*
//                                 (ausente, ex. percussão -> fader -60)
//   mixer.buses.parallel       -> par_* (só returnDb na percussão:
//                                 resto = padrão do render medido)
//   mixer.buses.reverb/room    -> rev_room/rev_return_db/rev_size/
//                                 rev_predelay_ms (extra sobre a sala)/
//                                 rev_damping/rev_width
//   mixer.buses.master.faderDb -> master_fader_db (JÁ inclui o
//                                 trimPortaoDb do gate medido —
//                                 somar de novo atenuaria 2x)
//   humanization               -> humanize_velocity (velocityPct/100)
//                                 humanize_timing (timingMs/12, teto
//                                 do motor); o liga/desliga do timing
//                                 (humanize_timing_on) NÃO é mexido
//                                 (padrão proposto: desligado ao vivo)
//
// Sem parâmetro correspondente (reportado em warnings, não
// fingido): articulationSet (sticks/brushes/mallets — quem manda
// é o pack), extrasDisponiveis, visualNote, seed da humanização,
// dampingLow (só dampingHigh -> rev_damping), mixKnob (o return
// medido manda), gate/caveats/coerenciaKit (metadado).
//
// Peça do próprio kit: slotPieces NÃO é forçado — o padrão do
// pack já é a peça do slot (ex. studio tom3 -> floor1; forçar
// "tom3" quebraria a carga). Peça de outra fonte (sourceKit !=
// kit: Frankensnare, Hat With The Phat, crash emprestado) vira
// FactorySwap p/ o processor resolver o pack doador (PieceSwap).
// Peça ausente (present:false): strip mutada/fader -60 vem do
// JSON e os mics vão a -36 — não quebra nem soa por engano.
//
// Semântica volumeDb x faderDb e micGainDb x fader de bus: somam,
// como no render que mediu o gate/LUFS (decisão pendente de
// Gabriel nomeada no relatório; mudar = re-medir).
#pragma once

#include "Loudness.h"
#include "Params.h"
#include "Preset.h"

#include <algorithm>
#include <array>
#include <string>
#include <vector>

namespace odproc {

// Catálogo dos 74 (presets/index.json) + LUFS-I da demo de cada um
// (presets/RELATORIO-RENDER-TODOS.md, ffmpeg ebur128, com trim de
// portão aplicado). Ordem = ordem da caixa de preset da tela.
struct FactoryPresetEntry {
    const char* kitId;
    const char* presetId;
    const char* name;
    const char* file;      // relativo à pasta de presets
    double demoLufs;
};
inline const std::array<FactoryPresetEntry, 74>& factoryPresetCatalog() {
    static const std::array<FactoryPresetEntry, 74> catalog = {{
    {"studio", "studio-natural", "Natural", "studio/01-natural.json", -30.3},
    {"studio", "studio-punch", "Punch", "studio/02-punch.json", -31.4},
    {"studio", "studio-sala-grande", "Sala Grande", "studio/03-sala-grande.json", -32.5},
    {"studio", "studio-seco", "Seco", "studio/04-seco.json", -30.2},
    {"studio", "studio-studio-79", "Studio 79", "studio/05-studio-79.json", -31.3},
    {"studio", "studio-worship", "Worship", "studio/06-worship.json", -36.2},
    {"arena", "arena-natural", "Natural", "arena/01-natural.json", -32.5},
    {"arena", "arena-punch", "Punch", "arena/02-punch.json", -34.1},
    {"arena", "arena-sala-grande", "Sala Grande", "arena/03-sala-grande.json", -33.3},
    {"arena", "arena-seco", "Seco", "arena/04-seco.json", -33.2},
    {"arena", "arena-arena-gated", "Arena Gated", "arena/05-arena-gated.json", -33.1},
    {"arena", "arena-estadio-87", "Estadio 87", "arena/06-estadio-87.json", -33.6},
    {"rusty", "rusty-natural", "Natural", "rusty/01-natural.json", -36.6},
    {"rusty", "rusty-punch", "Punch", "rusty/02-punch.json", -36.0},
    {"rusty", "rusty-sala-grande", "Sala Grande", "rusty/03-sala-grande.json", -37.4},
    {"rusty", "rusty-seco", "Seco", "rusty/04-seco.json", -35.7},
    {"rusty", "rusty-ferrugem-80", "Ferrugem 80", "rusty/05-ferrugem-80.json", -35.3},
    {"rusty", "rusty-estrada-de-macos", "Estrada de Macos", "rusty/06-estrada-de-macos.json", -39.0},
    {"unruly", "unruly-natural", "Natural", "unruly/01-natural.json", -29.4},
    {"unruly", "unruly-punch", "Punch", "unruly/02-punch.json", -28.7},
    {"unruly", "unruly-sala-grande", "Sala Grande", "unruly/03-sala-grande.json", -31.5},
    {"unruly", "unruly-seco", "Seco", "unruly/04-seco.json", -28.2},
    {"unruly", "unruly-demo-k7", "Demo K7", "unruly/05-demo-k7.json", -31.4},
    {"unruly", "unruly-punk-de-quarto", "Punk de Quarto", "unruly/06-punk-de-quarto.json", -26.0},
    {"jazz", "jazz-natural", "Natural", "jazz/01-natural.json", -38.1},
    {"jazz", "jazz-bebop-punch", "Bebop Punch", "jazz/02-bebop-punch.json", -35.2},
    {"jazz", "jazz-sala-grande", "Sala Grande", "jazz/03-sala-grande.json", -39.3},
    {"jazz", "jazz-seco", "Seco", "jazz/04-seco.json", -35.7},
    {"jazz", "jazz-blue-note-57", "Blue Note 57", "jazz/05-blue-note-57.json", -37.1},
    {"jazz", "jazz-swing-de-clube", "Swing de Clube", "jazz/06-swing-de-clube.json", -41.4},
    {"brushes", "brushes-natural", "Natural", "brushes/01-natural.json", -34.4},
    {"brushes", "brushes-brush-punch", "Brush Punch", "brushes/02-brush-punch.json", -34.1},
    {"brushes", "brushes-sala-grande", "Sala Grande", "brushes/03-sala-grande.json", -35.7},
    {"brushes", "brushes-seco", "Seco", "brushes/04-seco.json", -34.3},
    {"brushes", "brushes-bossa-antiga", "Bossa Antiga", "brushes/05-bossa-antiga.json", -33.9},
    {"brushes", "brushes-bossa", "Bossa", "brushes/06-bossa.json", -37.0},
    {"metal", "metal-natural", "Natural", "metal/01-natural.json", -27.7},
    {"metal", "metal-punch", "Punch", "metal/02-punch.json", -27.5},
    {"metal", "metal-sala-grande", "Sala Grande", "metal/03-sala-grande.json", -29.2},
    {"metal", "metal-seco", "Seco", "metal/04-seco.json", -27.1},
    {"metal", "metal-gated-84", "Gated 84", "metal/05-gated-84.json", -28.5},
    {"metal", "metal-thrash-direto", "Thrash Direto", "metal/06-thrash-direto.json", -27.7},
    {"extreme", "extreme-natural", "Natural", "extreme/01-natural.json", -28.5},
    {"extreme", "extreme-punch", "Punch", "extreme/02-punch.json", -27.1},
    {"extreme", "extreme-sala-grande", "Sala Grande", "extreme/03-sala-grande.json", -30.2},
    {"extreme", "extreme-seco", "Seco", "extreme/04-seco.json", -27.2},
    {"extreme", "extreme-gated-death", "Gated Death", "extreme/05-gated-death.json", -28.5},
    {"extreme", "extreme-blast", "Blast", "extreme/06-blast.json", -29.7},
    {"naked", "naked-natural", "Natural", "naked/01-natural.json", -28.8},
    {"naked", "naked-punch", "Punch", "naked/02-punch.json", -30.4},
    {"naked", "naked-sala-grande", "Sala Grande", "naked/03-sala-grande.json", -30.2},
    {"naked", "naked-seco", "Seco", "naked/04-seco.json", -29.6},
    {"naked", "naked-tape-pop", "Tape Pop", "naked/05-tape-pop.json", -32.7},
    {"naked", "naked-pop-moderno", "Pop Moderno", "naked/06-pop-moderno.json", -28.5},
    {"vintage", "vintage-natural", "Natural", "vintage/01-natural.json", -33.7},
    {"vintage", "vintage-punch", "Punch", "vintage/02-punch.json", -31.5},
    {"vintage", "vintage-sala-grande-morta", "Sala Grande Morta", "vintage/03-sala-grande-morta.json", -35.9},
    {"vintage", "vintage-seco", "Seco", "vintage/04-seco.json", -32.1},
    {"vintage", "vintage-lo-fi-73", "Lo-Fi 73", "vintage/05-lo-fi-73.json", -34.1},
    {"vintage", "vintage-seul-1973", "Seul 1973", "vintage/06-seul-1973.json", -32.6},
    {"garage", "garage-natural", "Natural", "garage/01-natural.json", -30.8},
    {"garage", "garage-punch", "Punch", "garage/02-punch.json", -30.7},
    {"garage", "garage-sala-grande", "Sala Grande", "garage/03-sala-grande.json", -30.0},
    {"garage", "garage-booth-emprestado", "Booth Emprestado", "garage/04-booth-emprestado.json", -30.9},
    {"garage", "garage-fita-cassete", "Fita Cassete", "garage/05-fita-cassete.json", -32.1},
    {"garage", "garage-ensaio-cru", "Ensaio Cru", "garage/06-ensaio-cru.json", -22.6},
    {"percussao", "percussao-natural", "Natural", "percussao/01-natural.json", -22.8},
    {"percussao", "percussao-samba-de-enredo", "Samba de Enredo", "percussao/02-samba-de-enredo.json", -25.8},
    {"percussao", "percussao-pagode", "Pagode", "percussao/03-pagode.json", -22.8},
    {"percussao", "percussao-bossa-percussiva", "Bossa Percussiva", "percussao/04-bossa-percussiva.json", -22.8},
    {"percussao", "percussao-bobobo-ensemble", "Bobobo Ensemble", "percussao/05-bobobo-ensemble.json", -25.3},
    {"percussao", "percussao-cajon-acustico", "Cajon Acustico", "percussao/06-cajon-acustico.json", -22.8},
    {"percussao", "percussao-igreja-ambiente", "Igreja Ambiente", "percussao/07-igreja-ambiente.json", -22.7},
    {"percussao", "percussao-objetos-sommerhack", "Objetos Sommerhack", "percussao/08-objetos-sommerhack.json", -24.5},
    }};
    return catalog;
}

// Presets de um kit, na ordem do catálogo (índice da tela).
inline std::vector<const FactoryPresetEntry*> factoryPresetsForKit(
        const std::string& kitId) {
    std::vector<const FactoryPresetEntry*> out;
    for (const auto& e : factoryPresetCatalog())
        if (kitId == e.kitId) out.push_back(&e);
    return out;
}

struct FactorySwap {
    std::string slot;
    std::string sourceKit;  // frankensnare/hat-with-the-phat/arena/...
    std::string pieceId;    // id da peça DENTRO do pack doador
};

struct FactoryPresetTranslation {
    bool ok = false;
    std::string error;
    PresetData preset;                    // kitId/kitName/params prontos
    std::vector<FactorySwap> swaps;
    std::vector<std::string> warnings;    // o que não mapeou (honesto)
    std::string roomId;
    int roomIndex = -1;                   // índice em od2::roomSpecs()
    double loudnessTrimDb = 0.0;          // <= 0 (Loudness.h)
};

namespace factorydetail {

inline bool num(const od2::Json& obj, const char* key, double& out) {
    const od2::Json* j = obj.find(key);
    if (j && j->type == od2::Json::Type::Number) { out = j->number; return true; }
    return false;
}
inline double numOr(const od2::Json& obj, const char* key, double fallback) {
    double v;
    return num(obj, key, v) ? v : fallback;
}
inline int channelIndex(const std::string& slot) {
    for (int i = 0; i < kNumChannels; ++i)
        if (slot == channelIds()[std::size_t(i)]) return i;
    return -1;
}

// Id da peça no pack doador a partir do pieceId do desenho.
// Os nomes do desenho nem sempre são os do pack convertido.
inline std::string donorPieceId(const std::string& pieceId) {
    static const std::pair<const char*, const char*> kMap[] = {
        {"frankensnare:maple-14x6.5-muted", "maple-14x65"}, // muted = articulação
        {"frankensnare:birch-14x8", "birch-14x8"},
        {"hat-with-the-phat:20pol", "hihat-20"},
        {"unruly:crash16-emprestado", "crash1"},
        {"unruly:ride20-emprestado", "ride"},
        {"unruly:crash16-EMPRESTADO-proposta", "crash1"},
        {"unruly:ride20-EMPRESTADO-proposta", "ride"},
    };
    for (const auto& [from, to] : kMap)
        if (pieceId == from) return to;
    const auto colon = pieceId.find(':');
    return colon == std::string::npos ? pieceId
                                      : pieceId.substr(colon + 1);
}

// Strip neutra completa (p/ resetar o que o preset não define e
// p/ os buses Overhead/Room, que no desenho só têm fader/EQ HF).
inline void neutralStrip(std::map<std::string, double>& p, int ch) {
    auto id = [&](const char* n) { return stripParamId(ch, n); };
    p[id("trim_db")] = 0; p[id("phase")] = 0; p[id("eq_on")] = 0;
    p[id("eq_lf_freq")] = 100; p[id("eq_lf_gain")] = 0;
    p[id("eq_lf_q")] = 0.9; p[id("eq_lf_bell")] = 0;
    p[id("eq_lmf_freq")] = 500; p[id("eq_lmf_gain")] = 0; p[id("eq_lmf_q")] = 1;
    p[id("eq_hmf_freq")] = 3000; p[id("eq_hmf_gain")] = 0; p[id("eq_hmf_q")] = 1;
    p[id("eq_hf_freq")] = 8000; p[id("eq_hf_gain")] = 0;
    p[id("eq_hf_q")] = 0.9; p[id("eq_hf_bell")] = 0;
    p[id("comp_on")] = 0; p[id("comp_threshold_db")] = -18;
    p[id("comp_ratio")] = 4; p[id("comp_attack_ms")] = 10;
    p[id("comp_release_ms")] = 150; p[id("comp_makeup_db")] = 0;
    p[id("comp_fast")] = 0;
    p[id("send_rev")] = 0; p[id("send_comp")] = 0; p[id("pan")] = 0;
    p[id("mute")] = 0; p[id("solo")] = 0; p[id("fader_db")] = 0;
    p[id("route_mask")] = kDefaultRoute;
}

inline void translateStrip(std::map<std::string, double>& p, int ch,
                           const od2::Json& strip) {
    neutralStrip(p, ch);
    auto id = [&](const char* n) { return stripParamId(ch, n); };
    if (const od2::Json* eq = strip.find("eq")) {
        p[id("eq_on")] = eq->getBool("on", false) ? 1 : 0;
        // Desenho completo (bateria): bandas lf/lmf/hmf/hf.
        auto band = [&](const char* key, const char* freq,
                        const char* gain, const char* q, const char* bell) {
            const od2::Json* b = eq->find(key);
            if (!b) return;
            double v;
            if (num(*b, "freqHz", v)) p[id(freq)] = v;
            if (num(*b, "gainDb", v)) p[id(gain)] = v;
            if (num(*b, "q", v)) p[id(q)] = v;
            if (bell) p[id(bell)] = b->getBool("bell", false) ? 1 : 0;
        };
        band("lf", "eq_lf_freq", "eq_lf_gain", "eq_lf_q", "eq_lf_bell");
        band("lmf", "eq_lmf_freq", "eq_lmf_gain", "eq_lmf_q", nullptr);
        band("hmf", "eq_hmf_freq", "eq_hmf_gain", "eq_hmf_q", nullptr);
        band("hf", "eq_hf_freq", "eq_hf_gain", "eq_hf_q", "eq_hf_bell");
        // Desenho enxuto (percussão/buses): só ganhos LF/HF.
        double v;
        if (num(*eq, "lfGainDb", v)) p[id("eq_lf_gain")] = v;
        if (num(*eq, "hfGainDb", v)) p[id("eq_hf_gain")] = v;
    }
    if (const od2::Json* comp = strip.find("comp")) {
        p[id("comp_on")] = comp->getBool("on", false) ? 1 : 0;
        p[id("comp_threshold_db")] = numOr(*comp, "thresholdDb", -18);
        p[id("comp_ratio")] = numOr(*comp, "ratio", 4);
        p[id("comp_attack_ms")] = numOr(*comp, "attackMs", 10);
        p[id("comp_release_ms")] = numOr(*comp, "releaseMs", 150);
        p[id("comp_makeup_db")] = numOr(*comp, "makeupDb", 0);
        p[id("comp_fast")] = comp->getBool("fastAttack", false) ? 1 : 0;
    }
    p[id("fader_db")] = numOr(strip, "faderDb", 0);
    p[id("pan")] = numOr(strip, "pan", 0);
    p[id("send_rev")] = numOr(strip, "sendReverb", 0);
    p[id("send_comp")] = numOr(strip, "sendParallel", 0);
    p[id("mute")] = strip.getBool("mute", false) ? 1 : 0;
    p[id("solo")] = strip.getBool("solo", false) ? 1 : 0;
    p[id("phase")] = strip.getBool("phaseInvert", false) ? 1 : 0;
    // route: desenho só usa "master" (= rota padrão); outro valor
    // não tem tradução conhecida e fica na padrão.
}

} // namespace factorydetail

// Traduz o JSON de fábrica. demoLufs vem do catálogo (medição do
// relatório); sem entrada no catálogo, passe 0 (trim 0).
inline FactoryPresetTranslation translateFactoryPreset(
        const std::string& jsonText, double demoLufs = 0.0) {
    using namespace factorydetail;
    FactoryPresetTranslation out;
    od2::Json root;
    if (!od2::parseJson(jsonText, root, out.error)) return out;
    if (int(root.getNumber("schemaVersion", -1)) != 1) {
        out.error = "schemaVersion de preset de fabrica nao suportada";
        return out;
    }
    const std::string kitId = root.getString("kit");
    if (kitId.empty()) { out.error = "preset de fabrica sem kit"; return out; }
    out.preset.name = root.getString("name", "Sem nome");
    out.preset.kitId = kitId;
    out.preset.kitName = root.getString("kitName", kitId);
    out.loudnessTrimDb = loudnessTrimDbForLufs(demoLufs);
    auto& p = out.preset.params;

    const std::string articulation = root.getString("articulationSet");
    if (!articulation.empty() && articulation != "sticks")
        out.warnings.push_back("articulationSet '" + articulation +
                               "' sem parametro: quem manda e o pack do kit");

    // ---- peças por slot (bateria; percussão não tem pieces) ----
    int absent = 0, nullMics = 0;
    if (const od2::Json* pieces = root.find("pieces");
        pieces && pieces->type == od2::Json::Type::Object) {
        for (const auto& [slot, piece] : pieces->object) {
            const int ch = channelIndex(slot);
            if (ch < 0 || ch >= od2::kNumStrips) {
                out.warnings.push_back("slot desconhecido ignorado: " + slot);
                continue;
            }
            auto id = [&](const char* n) { return slotParamId(ch, n); };
            const bool present = piece.getBool("present", false);
            if (!present) {
                ++absent;
                p[id("gain_db")] = -24;
                p[id("tune_st")] = 0;
                p[id("mic_close_db")] = -36;
                p[id("mic_overhead_db")] = -36;
                p[id("mic_room_db")] = -36;
                p[id("mic_bleed_db")] = 0;
                continue;
            }
            p[id("gain_db")] = numOr(piece, "volumeDb", 0);
            p[id("tune_st")] = numOr(piece, "tuneSemitones", 0);
            const od2::Json* mic = piece.find("micGainDb");
            auto micDb = [&](const char* key) {
                double v;
                if (mic && num(*mic, key, v)) return v;
                ++nullMics;
                return -36.0; // mic ausente na fonte: nunca inventado
            };
            p[id("mic_close_db")] = micDb("closeDb");
            p[id("mic_overhead_db")] = micDb("overheadDb");
            p[id("mic_room_db")] = micDb("roomDb");
            p[id("mic_bleed_db")] = 0; // bleed calibrado no pack (-18 dB)
            const std::string sourceKit = piece.getString("sourceKit", kitId);
            if (sourceKit != kitId) {
                FactorySwap swap;
                swap.slot = slot;
                swap.sourceKit = sourceKit;
                swap.pieceId = donorPieceId(piece.getString("pieceId"));
                out.swaps.push_back(swap);
                if (piece.getString("pieceId").find("muted") !=
                    std::string::npos)
                    out.warnings.push_back(
                        "peca '" + piece.getString("pieceId") +
                        "': articulacao muted existe no pack, mas a nota "
                        "MIDI padrao toca o hit (sem parametro p/ forcar)");
            }
        }
    } else {
        // Percussão: slots são os instrumentos do layout; volume/
        // tune/mic por peça não existem no desenho — neutro.
        for (int ch = 0; ch < od2::kNumStrips; ++ch) {
            auto id = [&](const char* n) { return slotParamId(ch, n); };
            p[id("gain_db")] = 0; p[id("tune_st")] = 0;
            p[id("mic_close_db")] = 0; p[id("mic_overhead_db")] = 0;
            p[id("mic_room_db")] = 0; p[id("mic_bleed_db")] = 0;
        }
        out.warnings.push_back(
            "percussao: layout de strips remapeadas e proposta pendente; "
            "pecas de sintese fora do pack ficam silenciosas");
    }
    if (absent > 0)
        out.warnings.push_back(std::to_string(absent) +
                               " peca(s) ausente(s) no preset: strip mutada, mics em -36 dB");
    if (nullMics > 0)
        out.warnings.push_back(std::to_string(nullMics) +
                               " mic(s) null na fonte -> -36 dB (mic nao inventado)");

    // ---- mixer: strips + buses ----
    const od2::Json* mixer = root.find("mixer");
    if (!mixer) { out.error = "preset de fabrica sem mixer"; return out; }
    if (const auto* strips = mixer->find("strips");
        strips && strips->type == od2::Json::Type::Array) {
        for (const auto& strip : strips->array) {
            int ch = channelIndex(strip.getString("slot"));
            if (ch < 0) { // percussão: "strip" 1..14 na ordem do layout
                const int n = int(strip.getNumber("strip", 0));
                if (n >= 1 && n <= od2::kNumStrips) ch = n - 1;
            }
            if (ch < 0 || ch >= od2::kNumStrips) {
                out.warnings.push_back("strip sem canal conhecido ignorada");
                continue;
            }
            translateStrip(p, ch, strip);
        }
    }
    const od2::Json* buses = mixer->find("buses");
    auto bus = [&](const char* key) -> const od2::Json* {
        return buses ? buses->find(key) : nullptr;
    };
    // Overhead/Room: strip completa neutra + fader (+ EQ HF) do desenho.
    for (const auto& [key, ch] : {std::pair<const char*, int>{"overhead", 14},
                                  {"room", 15}}) {
        neutralStrip(p, ch);
        if (const od2::Json* b = bus(key)) {
            p[stripParamId(ch, "fader_db")] = numOr(*b, "faderDb", 0);
            if (const od2::Json* eq = b->find("eq")) {
                p[stripParamId(ch, "eq_on")] =
                    eq->getBool("on", false) ? 1 : 0;
                p[stripParamId(ch, "eq_hf_gain")] =
                    numOr(*eq, "hfGainDb", 0);
            }
        } else {
            p[stripParamId(ch, "fader_db")] = -60; // sem bus no desenho
        }
    }
    // Paralelo: desenho completo ou só returnDb (percussão: resto =
    // padrão usado no render que mediu gate/LUFS).
    const od2::Json* par = bus("parallel");
    p["par_threshold_db"] = par ? numOr(*par, "thresholdDb", -30) : -30;
    p["par_ratio"] = par ? numOr(*par, "ratio", 8) : 8;
    p["par_attack_ms"] = par ? numOr(*par, "attackMs", 1) : 1;
    p["par_release_ms"] = par ? numOr(*par, "releaseMs", 120) : 120;
    p["par_makeup_db"] = par ? numOr(*par, "makeupDb", 6) : 6;
    p["par_fast"] = (!par || par->getBool("fastAttack", true)) ? 1 : 0;
    p["par_return_db"] = par ? numOr(*par, "returnDb", -30) : -30;
    p["par_mute"] = 0;
    p["par_route_mask"] = kDefaultRoute;

    // ---- sala / reverb ----
    const od2::Json* room = root.find("room");
    out.roomId = room ? room->getString("id") : "";
    const auto& specs = od2::roomSpecs();
    for (int i = 0; i < int(specs.size()); ++i)
        if (out.roomId == specs[std::size_t(i)].id) out.roomIndex = i;
    if (out.roomIndex < 0) {
        out.warnings.push_back("sala desconhecida '" + out.roomId +
                               "': mantida a sala corrente");
    } else {
        p["rev_room"] = out.roomIndex;
        const auto& spec = specs[std::size_t(out.roomIndex)];
        // preDelayMs do desenho é absoluto; o parâmetro é o extra
        // sobre o pré-delay da sala (generateIr soma os dois).
        const double pre = room ? numOr(*room, "preDelayMs", spec.predelayMs)
                                : spec.predelayMs;
        p["rev_predelay_ms"] = std::max(0.0, pre - spec.predelayMs);
        p["rev_size"] = room ? numOr(*room, "size", 1.0) : 1.0;
        p["rev_damping"] = room ? numOr(*room, "dampingHigh", spec.damping)
                                : spec.damping;
        p["rev_width"] = room ? numOr(*room, "width", 1.0) : 1.0;
    }
    const od2::Json* rev = bus("reverb");
    if (rev && rev->find("returnDb"))
        p["rev_return_db"] = numOr(*rev, "returnDb", -13);
    else if (room && room->find("mixKnob"))
        p["rev_return_db"] = -60.0 + numOr(*room, "mixKnob", 0.35) * 66.0;
    p["rev_mute"] = 0;
    p["rev_route_mask"] = kDefaultRoute;

    // ---- master (fader já inclui o trim do portão medido) ----
    const od2::Json* master = bus("master");
    p["master_fader_db"] = master ? numOr(*master, "faderDb", -5) : -5;
    p["master_dim"] = 0;
    p["master_mono"] = 0;

    // ---- humanização ----
    if (const od2::Json* hum = root.find("humanization")) {
        p["humanize_velocity"] =
            std::clamp(numOr(*hum, "velocityPct", 0) / 100.0, 0.0, 1.0);
        // timingMs -> fração do teto de 12 ms do motor, com o
        // timing LIGADO quando o preset pede timing (senão o valor
        // era morto: humanize_timing_on nascia desligado).
        p["humanize_timing"] =
            std::clamp(numOr(*hum, "timingMs", 0) / 12.0, 0.0, 1.0);
        p["humanize_timing_on"] = p["humanize_timing"] > 0.0 ? 1.0 : 0.0;
    }
    out.ok = true;
    return out;
}

} // namespace odproc
