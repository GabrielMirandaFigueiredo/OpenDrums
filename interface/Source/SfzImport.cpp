#include "SfzImport.h"
#include "Glass.h"   // U() p/ UTF-8
#include <cmath>

namespace od::sfz
{
std::vector<UnmappedGroup> groupUnmapped(const ImportPlan& plan)
{
    std::vector<UnmappedGroup> groups;
    for (auto& r : plan.unmapped)
    {
        auto it = std::find_if(groups.begin(), groups.end(),
            [&](const UnmappedGroup& g) {
                return g.key == r.key && g.lokey == r.lokey
                       && g.hikey == r.hikey;
            });
        if (it == groups.end())
        {
            groups.push_back({ r.key, r.lokey, r.hikey, 0, r.sample });
            it = groups.end() - 1;
        }
        ++it->regionCount;
    }
    return groups;
}

juce::StringArray missingRequiredFields(const juce::String& name,
                                        const juce::String& licence,
                                        const juce::String& attribution)
{
    juce::StringArray missing;
    if (name.trim().isEmpty())        missing.add(U("nome do kit"));
    if (licence.trim().isEmpty())     missing.add(U("licença"));
    if (attribution.trim().isEmpty()) missing.add(U("atribuição"));
    return missing;
}

juce::String formatBytes(juce::int64 bytes)
{
    if (bytes < 1024) return juce::String(bytes) + " B";
    double v = (double) bytes;
    const char* units[] = { "KB", "MB", "GB" };
    int u = -1;
    while (v >= 1024.0 && u < 2) { v /= 1024.0; ++u; }
    // String(v, 0) no JUCE nao e "zero casas" (e precisao padrao):
    // >= 100 arredonda p/ inteiro, senao 1 casa com virgula decimal.
    return (v >= 100.0 ? juce::String((int) std::round(v))
                       : juce::String(v, 1).replace(".", ","))
           + " " + units[u];
}

} // namespace od::sfz
