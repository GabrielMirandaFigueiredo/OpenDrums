// OpenDrums — catálogo de packs instalados (Bleed C, decisão Gabriel
// 28/12/2026): a página de download oferece por kit "sem bleed" (padrão)
// ou "com bleed" (opt-in); no plugin, o browser carrega a variante
// instalada — sem bleed preferida, com bleed se for a única presente
// (ex.: Studio nesta máquina, cujo pack sem bleed ainda não foi gerado)
// ou se o usuário ligar "com bleed" nas Settings e ela existir.
// Raízes sondadas (nesta ordem): env OPENDRUMS_PACKS_DIR, pasta de packs
// do instalador por SO (instaladores/README.md), e — só em build de
// desenvolvimento — OPENDRUMS_DEV_PACKS_DIR (CMake, padrão ../packs;
// build de release deve passar vazio p/ não embutir caminho da máquina).
#pragma once

#include <juce_core/juce_core.h>

#include <string>
#include <vector>

namespace odproc {

struct CatalogEntry {
    std::string id;        // id da interface: studio, arena, ..., percussao
    std::string packDir;   // "" = não instalado nesta máquina
    bool withBleed = false; // variante encontrada é a com bleed
    bool bothInstalled = false;
};

inline std::vector<juce::File> packRoots() {
    std::vector<juce::File> roots;
    auto add = [&](juce::File f) {
        if (f != juce::File() && f.isDirectory()) roots.push_back(f);
    };
    const auto env = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_PACKS_DIR", {});
    if (env.isNotEmpty()) add(juce::File(env));
    // Raiz do usuário: kits baixados DENTRO do plugin (v0.1.8, sem
    // instalador externo) moram aqui em Windows/macOS/Linux e têm
    // prioridade sobre a raiz do instalador do sistema.
    const auto dlEnv = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_KIT_DOWNLOAD_DIR", {});
    if (dlEnv.isNotEmpty()) add(juce::File(dlEnv));
#if JUCE_WINDOWS || JUCE_MAC
    add(juce::File::getSpecialLocation(
            juce::File::userApplicationDataDirectory)
            .getChildFile("Yaguarete Audio").getChildFile("OpenDrums")
            .getChildFile("packs"));
#endif
#if JUCE_WINDOWS
    for (const char* company : {"Yaguarete Audio", "Yaguareté Audio"})
        add(juce::File::getSpecialLocation(
                juce::File::commonApplicationDataDirectory)
                .getChildFile(company).getChildFile("OpenDrums")
                .getChildFile("packs"));
#elif JUCE_MAC
    for (const char* company : {"Yaguareté Audio", "Yaguarete Audio"})
        add(juce::File("/Library/Application Support").getChildFile(company)
                .getChildFile("OpenDrums").getChildFile("packs"));
#else
    add(juce::File("/usr/share/opendrums/packs"));
    add(juce::File::getSpecialLocation(juce::File::userHomeDirectory)
            .getChildFile(".local/share/opendrums/packs"));
#endif
#ifdef OPENDRUMS_DEV_PACKS_DIR
    if (juce::String(OPENDRUMS_DEV_PACKS_DIR).isNotEmpty())
        add(juce::File(OPENDRUMS_DEV_PACKS_DIR));
#endif
    return roots;
}

// Pasta do pack <folder> em alguma raiz (com kit.json), ou File{}.
inline juce::File findPackFolder(const std::string& folder) {
    for (const auto& root : packRoots()) {
        auto dir = root.getChildFile(folder);
        if (dir.getChildFile("kit.json").existsAsFile()) return dir;
    }
    return {};
}

// Resolve um kit de fábrica p/ a variante pedida (Bleed C).
// preferBleed=false (padrão): sem-bleed se existir, senão com bleed.
// preferBleed=true: com bleed se existir, senão sem-bleed.
inline CatalogEntry resolveFactoryKit(const std::string& id, bool preferBleed) {
    CatalogEntry e;
    e.id = id;
    if (id == "percussao") { // pack único, sem variante de bleed
        auto dir = findPackFolder("percussao");
        if (dir != juce::File()) e.packDir = dir.getFullPathName().toStdString();
        return e;
    }
    auto noBleed = findPackFolder(id + "-kit-sem-bleed");
    auto bleed = findPackFolder(id + "-kit");
    e.bothInstalled = noBleed != juce::File() && bleed != juce::File();
    auto pick = preferBleed ? (bleed != juce::File() ? bleed : noBleed)
                            : (noBleed != juce::File() ? noBleed : bleed);
    if (pick != juce::File()) {
        e.packDir = pick.getFullPathName().toStdString();
        e.withBleed = pick == bleed;
    }
    return e;
}

// Bibliotecas de troca de peça (Frankensnare / Hat With The Phat).
inline std::string libraryPackDir(const std::string& folder) {
    auto dir = findPackFolder(folder);
    return dir == juce::File() ? std::string{}
                               : dir.getFullPathName().toStdString();
}

} // namespace odproc
