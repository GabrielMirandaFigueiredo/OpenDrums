// Teste puro do Check for Updates + Donate (interface/Source/
// UpdateChecker.h): versoes, parse de release fake (fixture local, sem
// rede), URL permitida/proibida, escolha de asset por sistema e resumo
// de notas. Sem JUCE: compila e roda em segundos.
#include "../../interface/Source/UpdateChecker.h"

#include <cstdio>
#include <string>

using namespace od::update;

static int failures = 0;
static int checks = 0;

#define CHECK(cond)                                                     \
    do {                                                                \
        ++checks;                                                       \
        if (!(cond)) {                                                  \
            ++failures;                                                 \
            std::printf("FALHOU %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                               \
    } while (0)

static const char* kReleaseJson = R"JSON({
  "tag_name": "v1.0.0",
  "name": "OpenDrums 1.0.0",
  "body": "## Novidades\n- **Studio** refeito\n- Correcoes de bleed\n\nDetalhes na pagina.",
  "html_url": "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/tag/v1.0.0",
  "assets": [
    {"name": "OpenDrums-Windows-Installer.exe", "size": 347000000,
     "browser_download_url": "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/download/v1.0.0/OpenDrums-Windows-Installer.exe"},
    {"name": "OpenDrums-macOS.pkg", "size": 347000000,
     "browser_download_url": "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/download/v1.0.0/OpenDrums-macOS.pkg"},
    {"name": "opendrums_1.0.0_amd64.deb", "size": 347000000,
     "browser_download_url": "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/download/v1.0.0/opendrums_1.0.0_amd64.deb"},
    {"name": "opendrums-kit-arena-sem-bleed_1.0.0_amd64.deb", "size": 900000000,
     "browser_download_url": "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/download/v1.0.0/opendrums-kit-arena-sem-bleed_1.0.0_amd64.deb"},
    {"name": "OpenDrums-Linux.tar.zst", "size": 347000000,
     "browser_download_url": "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/download/v1.0.0/OpenDrums-Linux.tar.zst"}
  ]
})JSON";

int main() {
    // --- versoes ---
    CHECK(parseVersion("v1.0.0").valid);
    CHECK(parseVersion("0.1.0").valid);
    CHECK(parseVersion("1.0").valid && parseVersion("1.0").patch == 0);
    CHECK(parseVersion("v2.3.4-rc1").valid);
    CHECK(!parseVersion("").valid);
    CHECK(!parseVersion("abc").valid);
    CHECK(!parseVersion("1.x.0").valid);
    CHECK(!parseVersion("1.0.0.1").valid);
    CHECK(compareVersions(parseVersion("1.0.0"), parseVersion("0.1.0")) > 0);
    CHECK(compareVersions(parseVersion("0.1.0"), parseVersion("0.1.0")) == 0);
    CHECK(compareVersions(parseVersion("0.9.9"), parseVersion("1.0.0")) < 0);
    CHECK(isUpdateAvailable("0.1.0", "v1.0.0"));
    CHECK(!isUpdateAvailable("1.0.0", "v1.0.0"));
    CHECK(!isUpdateAvailable("1.0.1", "v1.0.0"));
    CHECK(!isUpdateAvailable("dev", "v1.0.0"));   // atual invalida: nao oferece
    CHECK(!isUpdateAvailable("0.1.0", "lixo"));   // tag invalida: nao oferece

    // --- constantes (repo/pagina oficiais, ancora #apoio) ---
    CHECK(std::string(kLatestReleaseApiUrl)
          == "https://api.github.com/repos/GabrielMirandaFigueiredo/"
             "OpenDrums/releases/latest");
    CHECK(std::string(kDonateUrl)
          == "https://gabrielmirandafigueiredo.github.io/OpenDrums/#apoio");

    // --- parse da release fake ---
    auto release = parseLatestReleaseJson(kReleaseJson);
    CHECK(release.has_value());
    if (release.has_value()) {
        CHECK(release->tag == "v1.0.0");
        CHECK(release->assets.size() == 5);
        CHECK(isAllowedReleasePageUrl(release->htmlUrl));

        // escolha de asset por sistema (nomes reais de instaladores/)
        auto win = chooseAsset(*release, Platform::Windows);
        CHECK(win.has_value()
              && win->name == "OpenDrums-Windows-Installer.exe");
        auto mac = chooseAsset(*release, Platform::MacOS);
        CHECK(mac.has_value() && mac->name == "OpenDrums-macOS.pkg");
        auto lin = chooseAsset(*release, Platform::Linux);
        CHECK(lin.has_value() && lin->name == "opendrums_1.0.0_amd64.deb");
        CHECK(lin.has_value() && lin->sizeBytes == 347000000);
        CHECK(!chooseAsset(*release, Platform::Unknown).has_value());

        // resumo de notas sem markdown basico
        auto notes = summarizeNotes(release->notes);
        CHECK(notes.find("Novidades") != std::string::npos);
        CHECK(notes.find("Studio refeito") != std::string::npos);
        CHECK(notes.find("**") == std::string::npos);
        CHECK(notes.find("##") == std::string::npos);
    }
    // JSON quebrado / sem tag / tag invalida -> nullopt, sem crash
    CHECK(!parseLatestReleaseJson("").has_value());
    CHECK(!parseLatestReleaseJson("{quebrado").has_value());
    CHECK(!parseLatestReleaseJson("{}").has_value());
    CHECK(!parseLatestReleaseJson("{\"tag_name\":\"release-final\"}")
               .has_value());
    CHECK(!parseLatestReleaseJson("[1,2,3]").has_value());

    // --- nomes de asset ---
    CHECK(matchesAssetName(Platform::Windows,
                           "OpenDrums-Windows-Installer.exe"));
    CHECK(!matchesAssetName(Platform::Windows, "OpenDrums-kit-arena.exe"));
    CHECK(matchesAssetName(Platform::MacOS, "OpenDrums-macOS.pkg"));
    CHECK(!matchesAssetName(Platform::MacOS, "OpenDrums-macOS.dmg"));
    CHECK(matchesAssetName(Platform::Linux, "opendrums_1.0.0_amd64.deb"));
    CHECK(matchesAssetName(Platform::Linux, "OpenDrums-Linux.deb"));
    CHECK(!matchesAssetName(Platform::Linux,
                            "opendrums-kit-arena-sem-bleed_1.0.0_amd64.deb"));
    CHECK(!matchesAssetName(Platform::Linux, "opendrums__amd64.deb"));
    CHECK(!matchesAssetName(Platform::Linux, "opendrums_abc_amd64.deb"));
    CHECK(!matchesAssetName(Platform::Linux, "OpenDrums-Linux.tar.zst"));

    // --- URL de download: so repo oficial ---
    const std::string ok =
        "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/"
        "download/v1.0.0/OpenDrums-Windows-Installer.exe";
    CHECK(isAllowedDownloadUrl(ok));
    CHECK(!isAllowedDownloadUrl(
        "https://github.com/GabrielMirandaFigueiredo/Mr-M-VST3/releases/"
        "download/v1.0.0/OpenDrums-Windows-Installer.exe"));  // outro repo
    CHECK(!isAllowedDownloadUrl(
        "https://github.com/outro/OpenDrums/releases/download/v1.0.0/x.exe"));
    CHECK(!isAllowedDownloadUrl(
        "http://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/"
        "download/v1.0.0/x.exe"));  // sem HTTPS
    CHECK(!isAllowedDownloadUrl(
        "https://github.com.evil.example/GabrielMirandaFigueiredo/"
        "OpenDrums/releases/download/v1.0.0/x.exe"));
    CHECK(!isAllowedDownloadUrl(
        "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/"
        "download/../x.exe"));
    CHECK(!isAllowedDownloadUrl(
        "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/"
        "download/v1.0.0/sub/x.exe"));
    CHECK(!isAllowedDownloadUrl(
        "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/"
        "download/v1.0.0/x.exe?token=1"));
    CHECK(!isAllowedDownloadUrl(""));
    CHECK(!isAllowedReleasePageUrl("https://example.com/releases/tag/v1"));
    CHECK(!isAllowedReleasePageUrl(
        "https://github.com/GabrielMirandaFigueiredo/OpenDrums/releases/"));

    // asset com URL proibida nao e escolhido (release adulterada)
    Release evil;
    evil.tag = "v9.9.9";
    evil.assets.push_back(
        {"OpenDrums-Windows-Installer.exe",
         "https://evil.example/OpenDrums-Windows-Installer.exe", 1});
    CHECK(!chooseAsset(evil, Platform::Windows).has_value());
    // release sem asset do sistema -> nullopt (dialogo oferece a pagina)
    Release empty;
    empty.tag = "v9.9.9";
    CHECK(!chooseAsset(empty, Platform::Linux).has_value());

    std::printf("test_update_checker: %d checks, %d falhas\n", checks,
                failures);
    return failures == 0 ? 0 : 1;
}
