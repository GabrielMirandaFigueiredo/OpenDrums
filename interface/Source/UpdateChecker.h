#pragma once

// Logica pura (sem JUCE, sem rede) do "Check for Updates" e do botao
// "Donate" do OpenDrums (Yaguarete Audio), padrao Mr. M: comparacao de
// versoes, parsing da resposta da API do GitHub, escolha do asset do
// sistema e validacao das URLs. A rede em si (thread, timeout, download
// com progresso, lancar instalador) vive em UpdateService.cpp; aqui fica
// tudo que da p/ testar com fixture local
// (processor/tests/test_update_checker.cpp, sem rede).
//
// Seguranca: so aceita download de
// https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/download/...
// e o servico so baixa/executa apos confirmacao explicita do usuario.
// Nao ha check automatico em background: so no clique do botao.
// Donate abre a secao de apoio (#apoio, Pix/Revolut) da pagina oficial;
// nenhum dado de pagamento novo mora no plugin.

#include "JsonMini.h"
#include <cctype>
#include <optional>
#include <string>
#include <vector>

namespace od::update {

inline constexpr const char* kLatestReleaseApiUrl =
    "https://api.github.com/repos/GabrielMirandaFigueiredo/OpenDrums/"
    "releases/latest";
inline constexpr const char* kDownloadUrlPrefix =
    "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/"
    "download/";
inline constexpr const char* kReleasePageUrlPrefix =
    "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/";
// Pagina de download/apoio (GitHub Pages do repo OpenDrums); a ancora
// #apoio e a secao Pix/Revolut de docs-rascunho/index.html.
inline constexpr const char* kDonateUrl =
    "https://gabrielmirandafigueiredo.github.io/OpenDrums/#apoio";

struct Version {
    int major = 0, minor = 0, patch = 0;
    bool valid = false;
};

// Aceita "v1.0.0", "1.0.0", "1.0" (= 1.0.0), sufixo "-rc1"/"+build"
// ignorado na comparacao. Qualquer outra coisa -> valid=false.
inline Version parseVersion(const std::string& text) {
    Version v;
    size_t i = 0;
    while (i < text.size() && std::isspace((unsigned char)text[i])) ++i;
    if (i < text.size() && (text[i] == 'v' || text[i] == 'V')) ++i;
    int parts[3] = {0, 0, 0};
    int count = 0;
    while (count < 3) {
        if (i >= text.size() || !std::isdigit((unsigned char)text[i]))
            return v;  // invalida
        long n = 0;
        while (i < text.size() && std::isdigit((unsigned char)text[i])) {
            n = n * 10 + (text[i] - '0');
            if (n > 100000) return v;
            ++i;
        }
        parts[count++] = (int)n;
        if (i < text.size() && text[i] == '.') { ++i; continue; }
        break;
    }
    // Depois dos numeros so pode vir sufixo (-..., +...) ou espaco.
    if (i < text.size() && text[i] != '-' && text[i] != '+'
        && !std::isspace((unsigned char)text[i]))
        return v;
    v.major = parts[0];
    v.minor = parts[1];
    v.patch = parts[2];
    v.valid = true;
    return v;
}

// -1 / 0 / +1. Versao invalida compara como menor que qualquer valida.
inline int compareVersions(const Version& a, const Version& b) {
    if (a.valid != b.valid) return a.valid ? 1 : -1;
    if (!a.valid) return 0;
    if (a.major != b.major) return a.major < b.major ? -1 : 1;
    if (a.minor != b.minor) return a.minor < b.minor ? -1 : 1;
    if (a.patch != b.patch) return a.patch < b.patch ? -1 : 1;
    return 0;
}

inline bool isUpdateAvailable(const std::string& currentVersion,
                              const std::string& latestTag) {
    auto current = parseVersion(currentVersion);
    auto latest = parseVersion(latestTag);
    return current.valid && latest.valid
           && compareVersions(latest, current) > 0;
}

enum class Platform { Windows, MacOS, Linux, Unknown };

// Nomes reais dos instaladores principais (instaladores/):
//   Windows: OpenDrums-Windows-Installer.exe (windows/OpenDrums.iss,
//            OutputName padrao)
//   macOS:   OpenDrums-macOS.pkg             (macos/build-pkg.sh)
//   Linux:   opendrums_<versao>_amd64.deb    (linux/build-packages.sh,
//            make_deb "opendrums") -- nome com versao, casa por padrao;
//            "OpenDrums-Linux.deb" tambem e aceito se a release publicar
//            esse alias. Pacotes de kit (opendrums-kit-...) NAO casam:
//            update baixa so o instalador principal (plugin + Studio).
inline bool matchesAssetName(Platform platform, const std::string& name) {
    switch (platform) {
        case Platform::Windows:
            return name == "OpenDrums-Windows-Installer.exe";
        case Platform::MacOS:
            return name == "OpenDrums-macOS.pkg";
        case Platform::Linux: {
            if (name == "OpenDrums-Linux.deb") return true;
            const std::string prefix = "opendrums_";
            const std::string suffix = "_amd64.deb";
            if (name.size() <= prefix.size() + suffix.size()) return false;
            if (name.rfind(prefix, 0) != 0) return false;
            if (name.compare(name.size() - suffix.size(), suffix.size(),
                             suffix) != 0)
                return false;
            const std::string version = name.substr(
                prefix.size(), name.size() - prefix.size() - suffix.size());
            return parseVersion(version).valid;
        }
        default:
            return false;
    }
}

struct Asset {
    std::string name;
    std::string downloadUrl;  // browser_download_url
    long long sizeBytes = 0;
};

struct Release {
    std::string tag;       // ex.: "v1.0.0"
    std::string name;      // titulo da release
    std::string notes;     // body (markdown)
    std::string htmlUrl;   // pagina da release
    std::vector<Asset> assets;
};

// Parse da resposta de GET /repos/.../releases/latest. JSON invalido ou
// sem tag_name -> nullopt (o servico mostra erro de rede/formato).
inline std::optional<Release> parseLatestReleaseJson(const std::string& text) {
    json::Value root;
    if (!json::parse(text, root) || !root.isObject()) return std::nullopt;
    Release r;
    r.tag = root.getString("tag_name");
    if (r.tag.empty() || !parseVersion(r.tag).valid) return std::nullopt;
    r.name = root.getString("name");
    r.notes = root.getString("body");
    r.htmlUrl = root.getString("html_url");
    if (const auto* assets = root.find("assets");
        assets != nullptr && assets->isArray()) {
        for (const auto& a : assets->array) {
            if (!a.isObject()) continue;
            Asset asset;
            asset.name = a.getString("name");
            asset.downloadUrl = a.getString("browser_download_url");
            asset.sizeBytes = (long long)a.getNumber("size", 0.0);
            if (!asset.name.empty() && !asset.downloadUrl.empty())
                r.assets.push_back(std::move(asset));
        }
    }
    return r;
}

// So baixa do repositorio oficial, via HTTPS, caminho de release.
inline bool isAllowedDownloadUrl(const std::string& url) {
    const std::string prefix = kDownloadUrlPrefix;
    if (url.rfind(prefix, 0) != 0) return false;
    std::string rest = url.substr(prefix.size());
    // "<tag>/<arquivo>": exige os dois trechos, sem "..", espacos,
    // aspas, query/fragmento nem subpasta extra no nome do arquivo.
    auto slash = rest.find('/');
    if (slash == std::string::npos || slash == 0 || slash + 1 >= rest.size())
        return false;
    if (rest.find('/', slash + 1) != std::string::npos) return false;
    if (rest.find("..") != std::string::npos) return false;
    for (char c : rest)
        if (std::isspace((unsigned char)c) || c == '"' || c == '\''
            || c == '\\' || c == '?' || c == '#')
            return false;
    return true;
}

// Pagina da release que o dialogo pode abrir no navegador: so a do
// repositorio oficial.
inline bool isAllowedReleasePageUrl(const std::string& url) {
    const std::string prefix = kReleasePageUrlPrefix;
    if (url.rfind(prefix, 0) != 0 || url.size() == prefix.size())
        return false;
    for (char c : url)
        if (std::isspace((unsigned char)c) || c == '"' || c == '\'')
            return false;
    return true;
}

// Asset do sistema na release, ja validando nome e URL. nullopt se a
// release nao traz instalador p/ este sistema (dialogo oferece a pagina).
inline std::optional<Asset> chooseAsset(const Release& release,
                                        Platform platform) {
    for (const auto& a : release.assets)
        if (matchesAssetName(platform, a.name)
            && isAllowedDownloadUrl(a.downloadUrl))
            return a;
    return std::nullopt;
}

// Resumo das notas p/ o dialogo: primeiras linhas nao vazias, sem
// marcacao markdown basica (#, **), cortado com reticencias.
inline std::string summarizeNotes(const std::string& notes,
                                  size_t maxChars = 600, int maxLines = 8) {
    std::string out;
    int lines = 0;
    size_t pos = 0;
    while (pos <= notes.size() && lines < maxLines) {
        size_t nl = notes.find('\n', pos);
        std::string line = notes.substr(
            pos, nl == std::string::npos ? std::string::npos : nl - pos);
        pos = nl == std::string::npos ? notes.size() + 1 : nl + 1;
        // Limpa CR, espacos das pontas e marcacao inicial.
        while (!line.empty() && (line.back() == '\r' || line.back() == ' '))
            line.pop_back();
        size_t s = line.find_first_not_of(" \t#>-*");
        if (s == std::string::npos) continue;
        line = line.substr(s);
        std::string clean;
        for (size_t i = 0; i < line.size(); ++i) {
            if (line[i] == '*' && i + 1 < line.size() && line[i + 1] == '*') {
                ++i;  // pula "**"
                continue;
            }
            if (line[i] == '`') continue;
            clean += line[i];
        }
        if (!out.empty()) out += "\n";
        out += clean;
        ++lines;
        if (out.size() > maxChars) break;
    }
    if (out.size() > maxChars) {
        out = out.substr(0, maxChars);
        auto lastSpace = out.rfind(' ');
        if (lastSpace != std::string::npos && lastSpace > maxChars / 2)
            out = out.substr(0, lastSpace);
        out += "...";
    }
    return out;
}

}  // namespace od::update
