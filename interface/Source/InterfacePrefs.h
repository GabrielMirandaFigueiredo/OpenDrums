#pragma once
#include <juce_gui_basics/juce_gui_basics.h>

// Preferências locais da INTERFACE (não são preset nem estado do
// motor): guia de boas-vindas já visto, URL base de download de kits
// editada pelo usuário. Arquivo simples chave=valor em
// <dados do usuário>/OpenDrums/interface-prefs.txt; env
// OPENDRUMS_PREFS_FILE troca o caminho (selftest/screenshot não tocam
// as prefs reais). Várias instâncias na DAW: última que grava vence.
namespace od::prefs
{
inline juce::File prefsFile()
{
    const auto env = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_PREFS_FILE", {});
    if (env.isNotEmpty()) return juce::File(env);
    return juce::File::getSpecialLocation(
               juce::File::userApplicationDataDirectory)
        .getChildFile("OpenDrums")
        .getChildFile("interface-prefs.txt");
}

inline juce::String get(const juce::String& key,
                        const juce::String& fallback = {})
{
    const auto file = prefsFile();
    if (! file.existsAsFile()) return fallback;
    for (auto& line : juce::StringArray::fromLines(file.loadFileAsString()))
    {
        const auto eq = line.indexOfChar('=');
        if (eq > 0 && line.substring(0, eq).trim() == key)
            return line.substring(eq + 1).trim();
    }
    return fallback;
}

inline void set(const juce::String& key, const juce::String& value)
{
    const auto file = prefsFile();
    juce::StringArray lines;
    if (file.existsAsFile())
        lines = juce::StringArray::fromLines(file.loadFileAsString());
    bool replaced = false;
    for (auto& line : lines)
    {
        const auto eq = line.indexOfChar('=');
        if (eq > 0 && line.substring(0, eq).trim() == key)
        { line = key + "=" + value; replaced = true; }
    }
    if (! replaced) lines.add(key + "=" + value);
    file.getParentDirectory().createDirectory();
    file.replaceWithText(lines.joinIntoString("\n") + "\n");
}

// Guia de boas-vindas: mostra só na primeira abertura. Env
// OPENDRUMS_SKIP_ONBOARDING=1 suprime (screenshot/selftest/CI).
inline bool onboardingSeen()
{
    if (juce::SystemStats::getEnvironmentVariable(
            "OPENDRUMS_SKIP_ONBOARDING", {}) == "1")
        return true;
    return get("onboardingSeen") == "1";
}
inline void markOnboardingSeen() { set("onboardingSeen", "1"); }
} // namespace od::prefs
