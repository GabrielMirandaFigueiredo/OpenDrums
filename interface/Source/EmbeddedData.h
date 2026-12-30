#pragma once
#include <juce_core/juce_core.h>

// Dados de fábrica embutidos no binário (presets/*.json +
// grooves/biblioteca + grooves/humanizados/*.mid, zip gerado no CMake
// por tools/make_embedded_data.py). Sem isto, o plugin instalado só
// achava presets/grooves em caminhos da máquina de build
// (OPENDRUMS_DEV_*_DIR / OPENDRUMS_BIBLIOTECA_DIR): no Windows do
// usuário, preset não encontrava o arquivo e groove tocava silêncio
// (bugs v0.1.6). Extrai uma vez p/ a pasta de dados do usuário
// (versionada) e devolve a raiz: <raiz>/presets, <raiz>/grooves/...
// Build sem dados embutidos (interface standalone de dev): {}.
#ifdef OPENDRUMS_HAS_EMBEDDED_DATA
#include <OpenDrumsDataBin.h>
#endif

namespace od
{
inline juce::File embeddedDataRoot()
{
#ifndef OPENDRUMS_HAS_EMBEDDED_DATA
    return {};
#else
    static const juce::File root = [] {
        int size = 0;
        const char* data = OpenDrumsDataBin::namedResourceListSize > 0
            ? OpenDrumsDataBin::getNamedResource(
                  OpenDrumsDataBin::namedResourceList[0], size)
            : nullptr;
        if (data == nullptr || size <= 0) return juce::File{};
       #ifndef OPENDRUMS_VERSION_STRING
        #define OPENDRUMS_VERSION_STRING "dev"
       #endif
        auto dir = juce::File::getSpecialLocation(
                       juce::File::userApplicationDataDirectory)
                       .getChildFile("Yaguarete Audio/OpenDrums")
                       .getChildFile("embedded-data-"
                                     OPENDRUMS_VERSION_STRING);
        auto marker = dir.getChildFile(".ok");
        if (marker.loadFileAsString().getIntValue() == size
            && dir.getChildFile("presets").isDirectory()
            && dir.getChildFile("grooves/biblioteca/index.json")
                   .existsAsFile())
            return dir;
        dir.createDirectory();
        juce::MemoryInputStream stream(data, (size_t) size, false);
        juce::ZipFile zip(stream);
        if (zip.uncompressTo(dir, true).failed()) return juce::File{};
        marker.replaceWithText(juce::String(size));
        return dir;
    }();
    return root;
#endif
}
} // namespace od
