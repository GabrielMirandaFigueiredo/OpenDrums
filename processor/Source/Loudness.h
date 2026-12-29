// OpenDrums — equilíbrio de loudness entre kits/presets (28/12/2026).
//
// Fonte dos números: presets/RELATORIO-RENDER-TODOS.md — LUFS-I
// (ffmpeg ebur128) da demo de cada um dos 74 presets de fábrica,
// já com o trim de portão aplicado (pior true-peak -1,06 dBTP).
// As demos variam de -41,4 (jazz/Swing de Clube) a -22,6 LUFS-I
// (garage/Ensaio Cru): trocar de kit saltava até ~13-15 LU.
//
// Regra (decisão de implementação, Gabriel julga de ouvido):
// trim de saída = min(0, ALVO - LUFS medido), ALVO = -32,0 LUFS-I
// (perto da mediana dos 74, -31,35). Só atenua quem está alto —
// nunca amplifica, então o gate true-peak <= -1,0 dBTP medido
// continua valendo (atenuação só aumenta a folga). Quem está
// abaixo do alvo (Jazz/Rusty) fica como está: sem amplificar não
// dá p/ igualar por baixo, e a diferença restante é nomeada.
// Nos presets "Natural" a dispersão cai de 15,3 LU
// (-38,1 Jazz .. -22,8 Percussão) p/ 6,1 LU (-38,1 .. -32,0).
//
// Por preset usa o LUFS da demo daquele preset; por kit (troca de
// kit sem preset) usa a mediana dos LUFS dos presets do kit.
// O trim NÃO mexe no master_fader_db (o fader do usuário continua
// dele): é ganho interno pós-master, com rampa p/ não clicar,
// desligável nas Settings ("Equilibrar volume entre kits",
// parâmetro loudness_balance_on, padrão ligado).
#pragma once

#include <algorithm>
#include <string>

namespace odproc {

inline constexpr double kLoudnessTargetLufs = -32.0;

// Trim (<= 0 dB) p/ um loudness medido. LUFS inválido (0/NaN) = 0.
inline double loudnessTrimDbForLufs(double lufs) {
    if (!(lufs < 0.0)) return 0.0;
    return std::min(0.0, kLoudnessTargetLufs - lufs);
}

// Mediana de LUFS-I das demos dos presets de cada kit
// (RELATORIO-RENDER-TODOS.md, tabela por kit/preset).
struct KitLoudness { const char* kitId; double medianLufs; };
inline const KitLoudness kKitLoudness[] = {
    {"studio", -31.35}, {"arena", -33.25}, {"rusty", -36.3},
    {"unruly", -29.05}, {"jazz", -37.6},   {"brushes", -34.35},
    {"metal", -27.7},   {"extreme", -28.5}, {"naked", -29.9},
    {"vintage", -33.15}, {"garage", -30.75}, {"percussao", -22.8},
};

// Id base do kit a partir do id do pack ("studio-kit-sem-bleed" ->
// "studio", "percussao" -> "percussao"). "" se não for de fábrica.
inline std::string factoryKitBaseId(const std::string& packId) {
    for (const auto& k : kKitLoudness) {
        const std::string base = k.kitId;
        if (packId == base || packId == base + "-kit" ||
            packId == base + "-kit-sem-bleed")
            return base;
    }
    return {};
}

// Trim por kit (troca de kit sem preset). Kit desconhecido/importado
// = 0 dB (sem medição, sem chute).
inline double loudnessTrimDbForKit(const std::string& kitId) {
    const std::string base = factoryKitBaseId(kitId);
    for (const auto& k : kKitLoudness)
        if (base == k.kitId) return loudnessTrimDbForLufs(k.medianLufs);
    return 0.0;
}

} // namespace odproc
