#pragma once
#include <juce_gui_basics/juce_gui_basics.h>

// Dados do esqueleto, fiéis às decisões congeladas de 28/12/2026:
// 11 kits + percussão (LISTA-KITS-BATERIA.md), 8 salas sem mola
// (SALAS-REVERBS.md; plate/gated moram no Mixer), 18 grooves
// humanizados (grooves/index.json). Sem áudio: estado só de interface,
// com IDs de parâmetro prontos para o APVTS do motor (Ciro).

namespace od
{
struct KitInfo { const char* id; const char* name; const char* character; juce::uint32 shell; };
inline const KitInfo kits[] = {
    { "studio", "Studio Kit",    "Estúdio versátil pop/rock",      0xff8e1f24 },
    { "arena", "Arena Kit",     "Rock de arena, kit maior",       0xff1d3a6e },
    { "rusty", "Rusty Kit",     "Anos 80 gasto, caráter",         0xff6e4526 },
    { "unruly", "Unruly Kit",    "Lo-fi alto e sujo",              0xff55602e },
    { "jazz", "Jazz Kit",      "Madeira clara, kit menor",       0xffb98a52 },
    { "brushes", "Brushes Kit",   "Vassourinhas, bossa/jazz",       0xffa8641e },
    { "metal", "Metal Kit",     "Preto fosco, pedal duplo",       0xff232326 },
    { "extreme", "Extreme Kit",   "Death metal extremo",            0xff3a3a40 },
    { "naked", "Naked Kit",     "Branco cru, sem acabamento",     0xffd8d2c4 },
    { "vintage", "Vintage Kit",   "Dourado envelhecido anos 70",    0xff9a7a2e },
    { "garage", "Garage Kit",    "Pequeno e gasto, cru",           0xff5e4a3a },
    { "percussao", "Percussão",     "36 instrumentos + bibliotecas",  0xff7a4a20 },
};
inline constexpr int numKits = 12;

// 10 slots com posição na cena (SPRITES-HITTEST.md §4); splash/china/
// cowbell/tambourine seguem sem posição modelada — fora da tela Kit.
struct PieceInfo { const char* slot; const char* name; bool cymbal;
                   float sizeIn; int strip; const char* zones[3]; int numZones; };
inline const PieceInfo pieces[] = {
    { "kick",   "Bumbo",   false, 22.0f, 0, { "centro", "", "" }, 1 },
    { "snare",  "Caixa",   false, 14.0f, 1, { "centro", "borda (rimshot)", "aro (sidestick)" }, 3 },
    { "tom1",   "Tom 1",   false, 10.0f, 2, { "centro", "aro", "" }, 2 },
    { "tom2",   "Tom 2",   false, 12.0f, 3, { "centro", "aro", "" }, 2 },
    { "tom3",   "Surdo 1", false, 14.0f, 4, { "centro", "aro", "" }, 2 },
    { "floor",  "Surdo 2", false, 16.0f, 5, { "centro", "aro", "" }, 2 },
    { "hihat",  "Chimbal", true,  14.0f, 6, { "cúpula", "corpo", "borda (aberto)" }, 3 },
    { "crash1", "Crash 1", true,  16.0f, 7, { "cúpula", "corpo", "borda" }, 3 },
    { "crash2", "Crash 2", true,  18.0f, 8, { "cúpula", "corpo", "borda" }, 3 },
    { "ride",   "Ride",    true,  20.0f, 9, { "cúpula (bell)", "corpo", "borda" }, 3 },
};
inline constexpr int numPieces = 10;
inline constexpr int percKitIndex = 11;
// Percussão: 14 instrumentos nos strips (ordem dos slots do pack) +
// biblioteca completa do pack p/ troca de peça (44 peças reais).
struct PercInfo { const char* id; const char* name; };
inline const PercInfo percPieces[] = {
    {"cajon","Cajón"},{"quinto","Quinto"},{"conga","Conga"},{"tumba","Tumba"},
    {"bongo-macho","Bongô macho"},{"bongo-hembra","Bongô hembra"},
    {"cowbell","Cowbell"},{"agogo","Agogô"},{"maracas","Maracas"},
    {"claves","Claves"},{"woodblock-agudo","Woodblock agudo"},
    {"woodblock-grave","Woodblock grave"},{"cabasa","Cabasa"},
    {"shaker","Shaker"}};
inline constexpr int numPercPieces = 14;
inline const PercInfo percLibrary[] = {
    {"cajon","Cajón"},{"quinto","Quinto 11\""},{"conga","Conga 11,75\""},
    {"tumba","Tumba 12,5\""},{"bongo-macho","Bongô macho 7\""},
    {"bongo-hembra","Bongô hembra 8,5\""},{"cowbell","Cowbell 1"},
    {"cowbell-2","Cowbell 2"},{"agogo","Agogô"},{"maracas","Maracas (par)"},
    {"claves","Claves"},{"claves-2","Claves 2"},
    {"woodblock-grave","Woodblock grave"},{"woodblock-agudo","Woodblock agudo"},
    {"cabasa","Cabasa"},{"guiro-curto","Güiro curto"},{"guiro-medio","Güiro médio"},
    {"guiro-longo","Güiro longo"},{"guiro-hit","Güiro golpe"},
    {"shaker","Shaker grande"},{"shaker-pequeno","Shaker pequeno"},
    {"tambourine-meia-lua","Tambourine 1"},{"tambourine-2","Tambourine 2"},
    {"triangulo","Triângulo"},{"castanholas","Castanholas"},
    {"darbuka","Darbuka"},{"darbuka-freepats","Darbuka (FreePats)"},
    {"frame-drum","Frame drum grande"},{"frame-drum-pequeno","Frame drum pequeno"},
    {"ocean-drum","Ocean drum"},{"brake-drum","Brake drum"},
    {"mark-tree","Mark tree"},{"bell-tree","Bell tree"},
    {"finger-cymbals","Finger cymbals"},{"vibraslap","Vibraslap"},
    {"flexatone","Flexatone"},{"ratchet","Ratchet"},{"slapstick","Slapstick"},
    {"sleigh-bells","Sleigh bells"},{"palmas","Palmas"},
    {"cajon-flamenco","Cajón flamenco"},{"egg-shaker","Egg shaker"},
    {"hand-clap","Hand clap"},{"tambourine-freepats","Tambourine (FreePats)"}};
inline constexpr int numPercLibrary = 44;

// Sala padrão: Sala Grande (índice 5). Sem mola, por decisão de Gabriel.
inline const char* rooms[] = { "Seco", "Garagem", "Estúdio Pequeno",
    "Estúdio Principal", "Clube", "Sala Grande", "Igreja", "Estádio",
    "Plate", "Gated" };
inline const char* roomIds[] = { "seco", "garagem", "estudio-pequeno",
    "estudio-principal", "clube", "sala-grande", "igreja", "estadio",
    "plate", "gated" };
inline constexpr int numRooms = 10;      // 8 salas + plate + gated
inline constexpr int numSceneRooms = 8;  // plate/gated sem cenário próprio
inline constexpr int defaultRoom = 5;

struct GrooveInfo { const char* file; const char* style; const char* name;
                    int bpm; const char* meter; };
inline const GrooveInfo grooves[] = {
    { "01-rock-estrada",            "Rock",       "Rock Estrada",      112, "4/4" },
    { "02-rock-arrastado",          "Rock",       "Rock Arrastado",     84, "4/4" },
    { "03-pop-pista-leve",          "Pop",        "Pop Pista Leve",    104, "4/4" },
    { "04-pop-sincopado",           "Pop",        "Pop Sincopado",      92, "4/4" },
    { "05-worship-anthem",          "Worship",    "Worship Anthem",     72, "4/4" },
    { "06-worship-balada-6-8",      "Worship",    "Worship Balada 6/8", 60, "6/8" },
    { "07-bossa-nova-classica",     "Bossa Nova", "Bossa Clássica",     76, "4/4" },
    { "08-bossa-nova-moderna",      "Bossa Nova", "Bossa Moderna",      96, "4/4" },
    { "09-samba-de-enredo",         "Samba",      "Samba de Enredo",   100, "4/4" },
    { "10-samba-pagode",            "Samba",      "Pagode",             84, "4/4" },
    { "11-jazz-swing",              "Jazz",       "Jazz Swing",        140, "4/4" },
    { "12-jazz-valsa",              "Jazz",       "Jazz Valsa",        120, "3/4" },
    { "13-funk-classico",           "Funk",       "Funk Clássico",      98, "4/4" },
    { "14-funk-linear",             "Funk",       "Funk Linear",       106, "4/4" },
    { "15-metal-galope",            "Metal",      "Metal Galope",      160, "4/4" },
    { "16-metal-thrash-direto",     "Metal",      "Thrash Direto",     190, "4/4" },
    { "17-percussao-cajon-acustico","Percussão",  "Cajón Acústico",     96, "4/4" },
    { "18-percussao-bobobo-ensemble","Percussão", "Bobobo Ensemble",    88, "4/4" },
};
inline constexpr int numGrooves = 18;

// Presets de fábrica: 6/kit + 8 de percussão (aprovado por
// Gabriel em 29/12/2026; tradutor do processor,
// presets/<kit>/*.json). Nomes reais de
// cada kit, na ordem do catálogo; "" = kit sem esse índice.
inline const char* factoryPresetNames[numKits][8] = {
    { "Natural", "Punch", "Sala Grande", "Seco", "Studio 79", "Worship", "", "" },
    { "Natural", "Punch", "Sala Grande", "Seco", "Arena Gated", "Estádio 87", "", "" },
    { "Natural", "Punch", "Sala Grande", "Seco", "Ferrugem 80", "Estrada de Maços", "", "" },
    { "Natural", "Punch", "Sala Grande", "Seco", "Demo K7", "Punk de Quarto", "", "" },
    { "Natural", "Bebop Punch", "Sala Grande", "Seco", "Blue Note 57", "Swing de Clube", "", "" },
    { "Natural", "Brush Punch", "Sala Grande", "Seco", "Bossa Antiga", "Bossa", "", "" },
    { "Natural", "Punch", "Sala Grande", "Seco", "Gated 84", "Thrash Direto", "", "" },
    { "Natural", "Punch", "Sala Grande", "Seco", "Gated Death", "Blast", "", "" },
    { "Natural", "Punch", "Sala Grande", "Seco", "Tape Pop", "Pop Moderno", "", "" },
    { "Natural", "Punch", "Sala Grande Morta", "Seco", "Lo-Fi 73", "Seul 1973", "", "" },
    { "Natural", "Punch", "Sala Grande", "Booth Emprestado", "Fita Cassete", "Ensaio Cru", "", "" },
    { "Natural", "Samba de Enredo", "Pagode", "Bossa Percussiva",
      "Bobobo Ensemble", "Cajón Acústico", "Igreja Ambiente",
      "Objetos Sommerhack" },
};
inline constexpr int factoryPresetCount[numKits] = {
    6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 8 };

// IDs estáveis para o APVTS / MIDI Learn (padrão Mr. M).
namespace param
{
    inline const juce::String room       { "room" };
    inline const juce::String reverbMix  { "reverbMix" };
    inline const juce::String kit        { "kit" };
    inline const juce::String pieceVol   { "pieceVolume" };   // + índice da peça
    inline const juce::String pieceTune  { "pieceTuning" };   // + índice da peça
    inline const juce::String grooveBpm  { "grooveBpm" };
    inline const juce::String velocity   { "grooveVelocity" };
    inline const juce::String humanize   { "humanize" };
    inline const juce::String swing      { "swing" };
}

// Acabamento genérico do kit importado (sprite neutro, tamanho padrão
// do slot — medida real desconhecida, sem inventar; IMPORTAR-SFZ.md).
inline constexpr juce::uint32 genericShell = 0xff8a8578;

struct State
{
    int kit = 0, piece = 1, room = defaultRoom, preset = 0;
    int presetKit = 0; // kit do preset vigente (preset é o índice nele)
    // Kit importado selecionado ("Meus kits"); vazio = kit de fábrica.
    // Preset guarda id+hash do pack (integração com o motor).
    juce::String importedKitId, importedKitName;
    float reverbMix = 0.35f;
    float pieceVolume[14] = { .9f,.9f,.85f,.85f,.85f,.85f,.8f,.8f,.8f,.8f,.85f,.85f,.85f,.85f };
    int snareVariant = 0;   // 0=original; 1..6 caixa de outro kit (sprite)
    int frankenSnare = -1;  // >=0: caixa Frankensnare (índice da lista)
    bool hihat20 = false;   // Hat With The Phat 20" (sprite escalado)
    bool hihat20Down = false; // variante pitch-shifted "down" do Hat
    bool preferBleed = false;
    // Troca genérica de peça (v0.1.8): por slot de bateria, kit
    // doador instalado (ou frankensnare/hat-with-the-phat) + peça;
    // vazio = peça original. Percussão: peça da biblioteca por strip.
    juce::String swapDonorKit[numPieces], swapPieceId[numPieces];
    juce::String percSwapPiece[numPercPieces]; // Bleed C: padrão sem bleed; com bleed opt-in
    float pieceTuning[14] = {};              // semitons -12..+12
    int groove = 0; bool groovePlaying = false;
    // Variante exata da biblioteca (GrooveLibrary id); vazio = padrão
    // da página. Entra no undo (28/12/2026); groovePlaying não
    // (transporte) nem uiScale (preferência) nem piece (seleção).
    juce::String grooveVariantId;
    int grooveBpm = grooves[0].bpm;
    float velocity = 1.0f;                           // escala de velocity do groove
    float humanize = 0.7f, swing = 0.0f;
    float uiScale = 1.0f;                            // 1.0..1.6
};
} // namespace od

namespace od
{
// Caixas Frankensnare p/ troca (packs/frankensnare, 17 caixas + extras
// claps/guitar-chiks/tambourine fora da troca de caixa).
inline const char* frankenSnares[] = {
    "ash-10x6", "steel-12x5", "maple-14x5", "maple-14x65", "aluminum-14x8",
    "birch-14x8", "birch-prep-18x16", "poplar-20x6", "sympathy-80s",
    "sympathy-60s", "birch-13x9", "mystery-14x5", "sapele-16x7",
    "alder-20x12", "mahogany-22x5", "birch-prep-22x14", "ziggurat" };
inline constexpr int numFrankenSnares = 17;
// Kits doadores da caixa com sprite (snareVariant 1..6).
inline const char* snareDonorKits[] = { "arena", "vintage", "garage",
                                       "naked", "metal", "jazz" };
} // namespace od
