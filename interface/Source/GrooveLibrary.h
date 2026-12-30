#pragma once
#include "Model.h"
#include "Glass.h"   // U() (UTF-8)
#include "GroovePatterns.h"
#include "EmbeddedData.h"

// Biblioteca de grooves (browser v2) — gênero > família/BPM > seção >
// variante, lida do index real grooves/biblioteca/index.json
// (864 variantes · 36 famílias · 9 gêneros · 8 seções em 28/12/2026).
//
// Caminho (esqueleto standalone): variável de ambiente
// OPENDRUMS_BIBLIOTECA (pasta da biblioteca ou o próprio index.json)
// > OPENDRUMS_BIBLIOTECA_DIR do CMake (cache, padrão
// ../grooves/biblioteca) > candidatos relativos ao executável/CWD.
// No plugin, a biblioteca vai embutida no binário (EmbeddedData.h)
// e é extraída p/ a pasta de dados do usuário na primeira abertura.
//
// FALLBACK nomeado: sem index legível, volta o modelo placeholder de
// 90 variantes (18 grooves aprovados × 5 seções presentes, desenho de
// GroovePatterns.h, drag do .mid humanizado inteiro) e a UI rotula
// "Fallback placeholder" — nunca finge ser a biblioteca real.
namespace od
{
// Taxonomia de seções (ordem de exibição na árvore e no filtro Tipo/Seção)
inline const char* grooveSections[] = { "Intro", "Verse", "Pre Chorus",
    "Chorus", "Bridge", "Fills", "Pickups", "Endings" };
inline constexpr int numGrooveSections = 8;
// Seções do fallback placeholder (as que os 18 grooves já têm)
inline constexpr int presentSections[] = { 0, 1, 3, 5, 7 };

struct GrooveVariant
{
    juce::String id;        // midiRel (chave estável) ou "01-.../verse"
    int groove = 0;         // levada-fonte em grooves[] (estado/transporte)
    juce::String genre, family, section, name;   // name = "Verse 01"
    juce::String variantLabel;                   // "01".."03" (filtro)
    juce::String playStyle;  // playing_style do index (descrição)
    juce::String meter, lead, leaderPiece;       // lead = rótulo PT
    juce::String pattern;    // grades resumidas do index (desenho)
    juce::String jsonRel, midiRel;               // relativos à biblioteca
    juce::String searchHay;                      // minúsculas, pré-computado
    int sectionIndex = 0, variant = 1, bpm = 0, bars = 0, events = 0;
    bool originalFamily = false;
};

struct GrooveLibraryData
{
    std::vector<GrooveVariant> variants;
    bool fromIndex = false;
    juce::File bibliotecaDir;   // pasta do index (vazia no fallback)
    juce::String note;          // rótulo p/ UI (real ou fallback nomeado)
};

namespace detail
{
inline juce::String fold(const juce::String& s)   // p/ casar nomes c/ acento
{
    auto out = s.toLowerCase();
    const char* from[] = { "á", "à", "â", "ã", "é", "ê", "í", "ó", "ô",
                           "õ", "ú", "ç" };
    const char* to[] = { "a", "a", "a", "a", "e", "e", "i", "o", "o",
                         "o", "u", "c" };
    for (int i = 0; i < 12; ++i) out = out.replace(U(from[i]), to[i]);
    return out;
}
inline int sourceGrooveIndex(const juce::String& sourceGroove)
{
    for (int g = 0; g < numGrooves; ++g)
        if (fold(U(grooves[g].name)) == fold(sourceGroove)) return g;
    return 0;
}
inline juce::String leadLabel(const juce::String& piece)
{
    if (piece == "hat")          return U("Chimbal fechado");
    if (piece == "hatopen")      return U("Chimbal aberto");
    if (piece == "ride")         return "Ride";
    if (piece == "ridebell")     return U("Ride (sino)");
    if (piece == "shaker")       return "Shaker";
    if (piece == "tamborim")     return "Tamborim";
    if (piece == "repique")      return "Repique";
    if (piece == "agogo")        return U("Agogô");
    if (piece == "tom1")         return "Tom 1";
    if (piece == "cajon_tap")    return U("Cajón (tap)");
    if (piece == "bobobo_tenor") return "Bobobo tenor";
    return piece;
}
inline int sectionIndexOf(const juce::String& section)
{
    for (int s = 0; s < numGrooveSections; ++s)
        if (section == grooveSections[s]) return s;
    return 0;
}
inline void finishVariant(GrooveVariant& v)
{
    v.searchHay = (v.genre + " " + v.family + " " + v.section + " "
                   + v.name + " " + v.playStyle + " " + v.lead + " "
                   + v.leaderPiece).toLowerCase();
}

// Modelo placeholder (fallback nomeado): 18 grooves × 5 seções = 90.
inline std::vector<GrooveVariant> placeholderLibrary()
{
    std::vector<GrooveVariant> lib;
    for (int g = 0; g < numGrooves; ++g)
        for (int s : presentSections)
        {
            GrooveVariant v;
            v.groove = g;
            v.sectionIndex = s;
            v.genre = U(grooves[g].style);
            v.family = U(grooves[g].name);
            v.section = grooveSections[s];
            v.variant = 1;
            v.variantLabel = "01";
            v.name = v.section + " 01";
            v.playStyle = U("placeholder: index.json não encontrado");
            v.lead = U("—");
            v.meter = grooves[g].meter;
            v.bpm = grooves[g].bpm;
            v.bars = (s == 5 || s == 7) ? 1 : 2;
            v.originalFamily = true;
            v.id = juce::String(grooves[g].file) + "/" + v.section.toLowerCase()
                       .replaceCharacter(' ', '-');
            finishVariant(v);
            lib.push_back(std::move(v));
        }
    return lib;
}

inline juce::File indexFileIn(const juce::File& dirOrFile)
{
    if (dirOrFile.isDirectory())
        return dirOrFile.getChildFile("index.json");
    return dirOrFile;   // já é o index.json
}
} // namespace detail

// dirOverride não-vazio = usa só ele (selftest do fallback).
inline GrooveLibraryData loadGrooveLibrary(const juce::File& dirOverride = {})
{
    std::vector<juce::File> candidates;
    if (dirOverride != juce::File())
        candidates.push_back(dirOverride);
    else
    {
        auto env = juce::SystemStats::getEnvironmentVariable(
            "OPENDRUMS_BIBLIOTECA", {});
        if (env.isNotEmpty()) candidates.push_back(juce::File(env));
        // Biblioteca embutida no binário (plugin instalado): sem ela,
        // o caminho de build não existe na máquina do usuário e a
        // tela caía no placeholder com .mid inexistente (v0.1.6).
        if (auto embedded = embeddedDataRoot(); embedded != juce::File())
            candidates.push_back(
                embedded.getChildFile("grooves/biblioteca"));
       #ifdef OPENDRUMS_BIBLIOTECA_DIR
        candidates.push_back(juce::File(OPENDRUMS_BIBLIOTECA_DIR));
       #endif
        auto exeDir = juce::File::getSpecialLocation(
            juce::File::currentExecutableFile).getParentDirectory();
        auto cwd = juce::File::getCurrentWorkingDirectory();
        for (auto base : { exeDir, cwd })
            for (auto rel : { "../grooves/biblioteca",
                              "../../grooves/biblioteca",
                              "grooves/biblioteca" })
                candidates.push_back(base.getChildFile(rel));
    }

    for (auto& cand : candidates)
    {
        auto indexFile = detail::indexFileIn(cand);
        if (! indexFile.existsAsFile()) continue;
        auto parsed = juce::JSON::parse(indexFile);
        auto* arr = parsed.getArray();
        if (arr == nullptr || arr->isEmpty()) continue;

        GrooveLibraryData data;
        data.fromIndex = true;
        data.bibliotecaDir = indexFile.getParentDirectory();
        data.variants.reserve((size_t) arr->size());
        for (auto& item : *arr)
        {
            auto* obj = item.getDynamicObject();
            if (obj == nullptr) continue;
            auto str = [&](const char* k) {
                return obj->getProperty(k).toString(); };
            auto num = [&](const char* k) {
                return (int) obj->getProperty(k); };
            GrooveVariant v;
            v.genre = str("genre");
            v.family = str("family");
            v.section = str("section");
            v.sectionIndex = detail::sectionIndexOf(v.section);
            v.variant = juce::jmax(1, num("variant"));
            v.variantLabel = juce::String(v.variant).paddedLeft('0', 2);
            v.name = v.section + " " + v.variantLabel;
            v.bpm = num("bpm");
            v.meter = str("meter");
            v.bars = juce::jmax(1, num("bars"));
            v.events = num("events");
            v.leaderPiece = str("leader_piece");
            v.lead = detail::leadLabel(v.leaderPiece);
            v.playStyle = str("playing_style");
            v.pattern = str("pattern");
            v.jsonRel = str("json");
            v.midiRel = str("midi");
            v.originalFamily = (bool) obj->getProperty("original_family");
            v.groove = detail::sourceGrooveIndex(str("source_groove"));
            v.id = v.midiRel.isNotEmpty() ? v.midiRel
                : v.genre + "/" + v.family + "/" + v.name;
            if (v.genre.isEmpty() || v.family.isEmpty()) continue;
            detail::finishVariant(v);
            data.variants.push_back(std::move(v));
        }
        if (data.variants.empty()) continue;

        juce::StringArray genres, families, sections;
        for (auto& v : data.variants)
        {
            genres.addIfNotAlreadyThere(v.genre);
            families.addIfNotAlreadyThere(v.genre + "/" + v.family);
            sections.addIfNotAlreadyThere(v.section);
        }
        data.note = U("Biblioteca real · index.json · ")
            + juce::String(genres.size()) + U(" gêneros · ")
            + juce::String(families.size()) + U(" famílias · ")
            + juce::String(sections.size()) + U(" seções");
        return data;
    }

    GrooveLibraryData fallback;
    fallback.variants = detail::placeholderLibrary();
    fallback.note = U("Fallback placeholder: index.json não encontrado · ")
        + juce::String((int) fallback.variants.size())
        + U(" variantes (defina OPENDRUMS_BIBLIOTECA)");
    return fallback;
}

inline std::vector<GrooveVariant> buildGrooveLibrary()
{
    return loadGrooveLibrary().variants;
}

// Eventos do desenho rítmico: x 0..1 na frase, lane 0..4
// (pratos / chimbal-percussão aguda / caixa / tons / bumbo-grave), vel 0..1.
// Do campo "pattern" do index (grades líder/grave/backbeat resumidas —
// não é a grade completa do JSON da variante); no fallback, dos eventos
// empacotados de GroovePatterns.h. Só a linha visível paga o parse.
struct PatternDot { float x; int lane; float vel; };
inline std::vector<PatternDot> patternFor(const GrooveVariant& v)
{
    std::vector<PatternDot> dots;
    if (v.pattern.isNotEmpty())
    {
        auto laneOf = [](const juce::String& piece) {
            if (piece == "ride" || piece == "ridebell"
                || piece.startsWith("crash")) return 0;
            if (piece == "hat" || piece == "hatopen" || piece == "shaker"
                || piece == "tamborim" || piece == "agogo") return 1;
            if (piece == "tom1" || piece == "tom2" || piece == "tom3"
                || piece == "surdo1") return 3;
            if (piece == "kick" || piece == "surdo2"
                || piece == "cajon_bass" || piece == "bobobo_bass") return 4;
            return 2;   // snare/rim/repique/cajon_slap/tenores…
        };
        for (auto& part : juce::StringArray::fromTokens(v.pattern, " ", ""))
        {
            auto piece = part.upToFirstOccurrenceOf(":", false, false);
            auto grid = part.fromFirstOccurrenceOf(":", false, false)
                            .removeCharacters("|");
            if (grid.isEmpty()) continue;
            int lane = laneOf(piece);
            for (int i = 0; i < grid.length(); ++i)
            {
                auto c = grid[i];
                if (c == '.') continue;
                float vel = c == 'X' ? 1.0f : c == 'x' ? 0.7f
                          : c == 'm' ? 0.5f : 0.3f;   // g = ghost
                dots.push_back({ ((float) i + 0.5f) / (float) grid.length(),
                                 lane, vel });
            }
        }
        return dots;
    }
    for (int i = 0; i < numGroovePatternEvents; ++i)
    {
        auto p = groovePatternEvents[i];
        if ((int) (p >> 24) != v.groove
            || (int) ((p >> 21) & 0x7) != v.sectionIndex) continue;
        dots.push_back({ ((float) ((p >> 15) & 0x3f) + 0.5f) / 64.0f,
                         (int) ((p >> 12) & 0x7),
                         (float) ((p >> 5) & 0x7f) / 127.0f });
    }
    return dots;
}
} // namespace od
