// OpenDrums — Mixer SSL: grade, cores e DECISÕES PENDENTES (esqueleto desenhável)
// Spec completa: ../MIXER-SSL.md (§2 grade, §4 cores, §10 fila p/ Gabriel).
// Sem dependência de JUCE. Medidas em px no projeto @1.0x; tela escala 0.65x–1.6x.
#pragma once

#include <array>

namespace od::mixer_layout {

// ===========================================================================
// DECISÕES PENDENTES DE GABRIEL — trocar SÓ aqui (ou passar MixerOptions).
// Nenhum componente trava nestes valores; todos leem de MixerOptions, cujo
// default vem destas constantes. Fila completa: MIXER-SSL.md §10.
// ===========================================================================
enum class FaceplateTone { Chumbo, Grey, BlueGrey }; // Gabriel 28/12: cinza chumbo bem escuro
enum class LfCapColour   { Brown, Yellow };    // LF marrom (tarefa) × amarelo (brief)

inline constexpr bool          kDecisionShowTrim   = true;  // TRIM fica (Gabriel 28/12), menor e secao compacta = 18 knobs
inline constexpr int           kDecisionStripH     = 880;   // 768 (apertado) | 880 (meio-termo, recomendação §2) | 956 (soma honesta)
inline constexpr FaceplateTone kDecisionFaceplate  = FaceplateTone::Chumbo;   // cinza chumbo bem escuro (Gabriel 28/12)
inline constexpr LfCapColour   kDecisionLfCap      = LfCapColour::Brown;      // cor da tarefa

struct MixerOptions {
    bool          showTrim  = kDecisionShowTrim;
    int           stripH    = kDecisionStripH;
    FaceplateTone faceplate = kDecisionFaceplate;
    LfCapColour   lfCap     = kDecisionLfCap;
};

// --- Tela -------------------------------------------------------------------
inline constexpr float kScaleMin = 0.65f;
inline constexpr float kScaleMax = 1.60f;
inline constexpr int kStripCount = 14;
inline constexpr int kBusCount = 3;          // paralelo, reverb, master (fixos à direita)
inline constexpr int kWoodSideW = 18;        // lateral de madeira, cada lado
inline constexpr int kBusSeparatorW = 6;     // sulco + sombra antes dos buses

// Ordem canônica das strips (core/Mixer.hpp: kNumStrips = 14)
inline constexpr const char* kStripIds[kStripCount] = {
    "kick", "snare", "tom1", "tom2", "tom3", "floor", "hihat",
    "crash1", "crash2", "ride", "splash", "china", "cowbell", "tambourine"};
inline constexpr const char* kStripLabels[kStripCount] = {
    "KICK", "SNARE", "TOM 1", "TOM 2", "TOM 3", "FLOOR", "HI-HAT",
    "CRASH 1", "CRASH 2", "RIDE", "SPLASH", "CHINA", "COWBELL", "TAMB."};

// --- Strip: seções de cima a baixo (base @880 px; escalam p/ 768/956) -------
inline constexpr int kStripW = 96;
inline constexpr int kStripBaseH = 880;
inline constexpr int kStripMarginX = 8;
inline constexpr int kGrooveW = 2;

enum SectionIndex {
    kSecScrewsTop, kSecMeters, kSecTrim, kSecDynamics, kSecEq, kSecSends,
    kSecPanPhase, kSecCutSolo, kSecRoute, kSecFader, kSecNameplate,
    kSecScrewsBottom, kSecCount
};
struct Section { const char* name; int height; };
inline constexpr Section kSections[kSecCount] = {
    {"screws-top",    12},
    {"meters",         0},   // SEM medidores no topo: LEVEL+GR ao lado do fader (Gabriel 28/12)
    {"trim",          30},   // TRIM menor, secao compacta (Gabriel 28/12)
    {"dynamics",     148},   // 4 knobs 2x2 + ON/FAST
    {"eq",           232},   // 4 bandas concêntricas + BELL x2 + ON
    {"sends",         60},   // REV + PAR
    {"pan-phase",     52},   // pan + botão Ø
    {"mute-solo",     32},   // MUTE/SOLO, nao CUT
    {"route",         28},   // caixa seletora de saidas do plugin (OUT) -> popup checklist outMask 25 destinos: Master + 8 pares + 16 mono; roteamento interno p/ tracks da DAW, nao hardware
    {"fader",        246},   // fader LONGO (espaco dos medidores do topo) + medidores LEVEL/GR ao lado
    {"nameplate",     28},
    {"screws-bottom", 12},
}; // soma = 880

// Alturas efetivas p/ as opções dadas (escala proporcional; TRIM desligado
// transfere sua altura aos medidores, total inalterado).
inline std::array<int, kSecCount> sectionHeights(const MixerOptions& o)
{
    std::array<int, kSecCount> h{};
    const double s = double(o.stripH) / double(kStripBaseH);
    int sum = 0;
    for (int i = 0; i < kSecCount; ++i) { h[i] = int(kSections[i].height * s + 0.5); sum += h[i]; }
    h[kSecFader] += o.stripH - sum; // fecha o total no fader (seção elástica)
    if (!o.showTrim) { h[kSecFader] += h[kSecTrim]; h[kSecTrim] = 0; }
    return h;
}
inline std::array<int, kSecCount> sectionOffsets(const MixerOptions& o)
{
    const auto h = sectionHeights(o);
    std::array<int, kSecCount> y{}; int acc = 0;
    for (int i = 0; i < kSecCount; ++i) { y[i] = acc; acc += h[i]; }
    return y;
}

// --- Controles ----------------------------------------------------------------
inline constexpr int kKnobRingD = 44;        // anel externo concêntrico (Hz)
inline constexpr int kKnobCentreD = 28;      // centro concêntrico (dB)
inline constexpr int kKnobQD = 22;           // Q menor ao lado (bandas médias)
inline constexpr int kKnobDynD = 34;         // dynamics
inline constexpr int kKnobSmallD = 30;       // sends, pan
inline constexpr int kKnobTrimD = 22;        // TRIM menor (Gabriel 28/12)
inline constexpr int kButtonW = 34, kButtonH = 18;
inline constexpr int kCutSoloW = 38, kCutSoloH = 20;
inline constexpr int kFaderCapW = 34, kFaderCapH = 16;
inline constexpr int kFaderTravel = 220;      // percurso longo do fader (Gabriel 28/12)
inline constexpr float kFaderMinDb = -60.0f, kFaderMaxDb = 6.0f;
inline constexpr int kMeterW = 10;            // cada coluna LEVEL/GR ao lado do fader
inline constexpr int kSpriteOversample = 2;  // sprites futuros (Blender) em 2x
inline constexpr int kKnobFrames = 96;       // frames/filmstrip [confirmar pipeline Mr. M]
inline constexpr float kKnobSweepDeg = 270.0f;

// --- Cores (valores de partida; decisão final no screenshot) ------------------
struct Rgb { unsigned char r, g, b; };
inline constexpr Rgb kFaceplateChumbo   {0x26, 0x26, 0x2C}; // cinza chumbo bem escuro (Gabriel 28/12)
inline constexpr Rgb kFaceplateGrey     {0x8D, 0x8D, 0x8D}; // opção cinza puro
inline constexpr Rgb kFaceplateBlueGrey {0x92, 0x99, 0xA0}; // opção azul-acinzentada
inline constexpr Rgb kFaceplateBus      {0x76, 0x7E, 0x87}; // buses um tom abaixo
inline constexpr Rgb kSilkscreen        {0xE8, 0xE2, 0xD4}; // claro sobre chumbo
inline constexpr Rgb kBeigeButton       {0xE8, 0xDC, 0xC4};
inline constexpr Rgb kNameplateBg       {0x1C, 0x1E, 0x20};
inline constexpr Rgb kNameplateText     {0xF0, 0xE6, 0xD2};
inline constexpr Rgb kWood              {0x6B, 0x44, 0x26};
inline constexpr Rgb kCapHf  {0xC0, 0x39, 0x2B}; // vermelho
inline constexpr Rgb kCapHmf {0x27, 0xAE, 0x60}; // verde
inline constexpr Rgb kCapLmf {0x2E, 0x6F, 0xB8}; // azul
inline constexpr Rgb kCapLfBrown  {0x7B, 0x4B, 0x2A}; // marrom (tarefa)
inline constexpr Rgb kCapLfYellow {0xD9, 0xA4, 0x21}; // amarelo (brief)
inline constexpr Rgb kCapDyn {0x33, 0x36, 0x3A}; // dynamics/pan/trim
inline constexpr Rgb kCapSendRev {0x5B, 0xA8, 0xD8}; // [proposta]
inline constexpr Rgb kCapSendPar {0xE0, 0x7B, 0x2D}; // [proposta]
inline constexpr Rgb kLedGreen {0x2E, 0xCC, 0x71};
inline constexpr Rgb kLedAmber {0xF5, 0x9E, 0x0B};
inline constexpr Rgb kLedRed   {0xE7, 0x4C, 0x3C};
inline constexpr Rgb kLedBlue  {0x3D, 0x8B, 0xFD};

inline constexpr Rgb faceplateColour(const MixerOptions& o)
{ return o.faceplate == FaceplateTone::Chumbo ? kFaceplateChumbo
         : o.faceplate == FaceplateTone::Grey ? kFaceplateGrey : kFaceplateBlueGrey; }
inline constexpr Rgb lfCapColour(const MixerOptions& o)
{ return o.lfCap == LfCapColour::Brown ? kCapLfBrown : kCapLfYellow; }

} // namespace od::mixer_layout
