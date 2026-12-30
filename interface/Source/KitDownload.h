#pragma once
#include "Model.h"
#include "Glass.h"
#include "InterfacePrefs.h"
#include <atomic>
#include <cstring>
#include <functional>
#include <memory>
#include <mutex>
#include <thread>
#if JUCE_LINUX
 #include <dlfcn.h>
#endif

// Baixar kits dentro do plugin (melhoria aprovada por Gabriel,
// 28/12/2026 23:07 -03). Bleed C: padrão SEM bleed, com bleed é
// opt-in kit a kit; Studio sem bleed já vem incluso no instalador,
// o com bleed dele é download opcional como os outros.
//
// CORREÇÃO v0.1.7 (teste do Gabriel na v0.1.6): a base era um
// placeholder ".invalid" e os nomes esperados eram .zip que nunca
// existiram na release — baixar dentro do plugin sempre falhava.
// A release real publica, por kit/variante, o instalador do sistema:
//   Windows: opendrums-kit-<pack>-<sem|com>-bleed-Windows-Installer.exe
//   macOS:   opendrums-kit-<pack>-<sem|com>-bleed.pkg
//   Linux:   opendrums-kit-<pack>-<sem|com>-bleed.tar.zst (pack puro)
// (<pack> = <id>-kit; percussão/bibliotecas usam o próprio id, sempre
// "-sem-bleed".) A base padrão é a release oficial da MESMA versão do
// plugin; env OPENDRUMS_KIT_DOWNLOAD_BASE_URL ou o campo da tela
// trocam a base (placeholder salvo por versão antiga é ignorado).
// Windows/macOS: baixa com progresso e abre o instalador oficial
// (instala na raiz do sistema que o processor sonda). Linux: extrai o
// tar.zst p/ a raiz do usuário e instala sem sudo. Asset >1,9 GB vem
// partido em .part00/.part01… (Metal com bleed): baixa e remonta.
// Mirror file:// continua aceitando os .zip antigos (offline/USB):
//   opendrums-kit-<id>-sem-bleed.zip / opendrums-kit-<id>-com-bleed.zip
// Tamanhos do catálogo são os packs medidos — o instalador difere;
// progresso usa o Content-Length real quando o servidor dá.
namespace od::kitdl
{
// Base antiga (nunca publicada): só p/ reconhecer e ignorar o valor
// que a v0.1.6 possa ter gravado nas prefs.
inline constexpr const char* kKitDownloadBaseUrlPlaceholder =
    "https://PLACEHOLDER-NAO-PUBLICADO.invalid/opendrums/kits-v1";

inline juce::String pluginVersion()
{
#if defined(OPENDRUMS_VERSION_STRING)
    return OPENDRUMS_VERSION_STRING;
#elif defined(JucePlugin_VersionString)
    return JucePlugin_VersionString;
#else
    return "0.1.7";   // fallback sem macro de versão (download base)
#endif
}
// Release oficial da mesma versão: os kits casam com o plugin.
inline juce::String defaultBaseUrl()
{
    return "https://github.com/GabrielMirandaFigueiredo/OpenDrums/"
           "releases/download/v" + pluginVersion();
}

struct CatalogEntry
{
    const char* id;          // id da interface (Model.h) ou biblioteca
    const char* name;
    const char* character;
    double sizeNoBleedMB;    // pack medido; 0 = variante inexistente
    double sizeBleedMB;
    bool bleedVariant;       // fonte tem stems bleed (variante opt-in)
    bool includedNoBleed;    // já vem no instalador (Studio)
    bool library;            // biblioteca de troca (Frankensnare/Hat)
    const char* sha256NoBleed = "";  // preencher na publicação; vazio
    const char* sha256Bleed = "";    // = sem conferência de hash
    bool available = true;   // false = fora do painel (decisão pendente)
};

// Tamanhos reais dos packs convertidos (CONVERSAO-KITS.md 28/12/2026;
// Studio 318/762, percussão 54,9, Frankensnare 302,8, Hat completo
// c/ down 343,1). Unruly/Brushes/Naked: fonte sem stems bleed —
// variante única, decisão de bleed não os afeta.
inline const CatalogEntry catalog[] = {
    { "studio",    "Studio Kit",    "Estúdio versátil pop/rock",   318.0,  762.0, true,  true,  false },
    { "arena",     "Arena Kit",     "Rock de arena, kit maior",    147.4,  333.0, true,  false, false },
    { "rusty",     "Rusty Kit",     "Anos 80 gasto, caráter",      639.3,  660.1, true,  false, false },
    { "unruly",    "Unruly Kit",    "Lo-fi alto e sujo",           571.8,    0.0, false, false, false },
    { "jazz",      "Jazz Kit",      "Madeira clara, kit menor",    894.2, 1048.2, true,  false, false },
    { "brushes",   "Brushes Kit",   "Vassourinhas, bossa/jazz",    515.7,    0.0, false, false, false },
    { "metal",     "Metal Kit",     "Preto fosco, pedal duplo",    884.0, 2214.0, true,  false, false },
    { "extreme",   "Extreme Kit",   "Death metal extremo",         318.5,  884.0, true,  false, false },
    { "naked",     "Naked Kit",     "Branco cru, sem acabamento", 1289.2,    0.0, false, false, false },
    { "vintage",   "Vintage Kit",   "Dourado envelhecido anos 70",  62.1,   80.7, true,  false, false },
    { "garage",    "Garage Kit",    "Pequeno e gasto, cru",        120.5,  216.8, true,  false, false }, // ShittyKit: opcional separado c/ originais (decisão Gabriel 29/12)
    { "percussao", "Percussão",     "36 instrumentos + bibliotecas", 54.9,   0.0, false, false, false },
    { "frankensnare", "Frankensnare", "Biblioteca: 17 caixas trocáveis", 302.8, 0.0, false, false, true },
    { "hat-with-the-phat", "Hat With The Phat", "Biblioteca: chimbal 20\" (+ down)", 343.1, 0.0, false, false, true },
};
inline constexpr int numCatalog = 14;

// Pasta do pack no disco (mesma convenção do catálogo do processor,
// KitCatalog.h: <id>-kit-sem-bleed / <id>-kit; percussão e
// bibliotecas têm pasta própria única).
inline juce::String packFolder(const CatalogEntry& e, bool withBleed)
{
    if (e.library || juce::String(e.id) == "percussao") return e.id;
    return juce::String(e.id) + (withBleed ? "-kit" : "-kit-sem-bleed");
}
// Nome do asset real da release p/ este sistema (ver cabeçalho).
inline juce::String assetName(const CatalogEntry& e, bool withBleed)
{
    const juce::String pack = (e.library
                               || juce::String(e.id) == "percussao")
        ? juce::String(e.id) : juce::String(e.id) + "-kit";
    const juce::String name = "opendrums-kit-" + pack
        + (withBleed && e.bleedVariant ? "-com-bleed" : "-sem-bleed");
#if JUCE_WINDOWS
    return name + "-Windows-Installer.exe";
#elif JUCE_MAC
    return name + ".pkg";
#else
    return name + ".tar.zst";
#endif
}
// Mirror local file:// (offline): convenção .zip antiga, mantida.
inline juce::String archiveName(const CatalogEntry& e, bool withBleed)
{
    if (e.library)
        return "opendrums-biblioteca-" + juce::String(e.id) + ".zip";
    if (! e.bleedVariant)
        return "opendrums-kit-" + juce::String(e.id) + ".zip";
    return "opendrums-kit-" + juce::String(e.id)
         + (withBleed ? "-com-bleed.zip" : "-sem-bleed.zip");
}
inline double sizeMB(const CatalogEntry& e, bool withBleed)
{ return withBleed && e.bleedVariant ? e.sizeBleedMB : e.sizeNoBleedMB; }

// ------------------------------------------------------------- URLs
inline bool isPlaceholderBase(const juce::String& base)
{
    return base.containsIgnoreCase("PLACEHOLDER")
        || base.containsIgnoreCase(".invalid");
}
// HTTPS sempre; HTTP só p/ servidor local (teste/mirror na LAN do
// próprio usuário é decisão dele via campo — aqui, só localhost);
// file:// = mirror local/offline (USB, pasta compartilhada).
inline juce::String validateBaseUrl(const juce::String& base)
{
    const auto b = base.trim();
    if (b.isEmpty()) return U("URL base vazia.");
    if (isPlaceholderBase(b))
        return U("URL base é o placeholder antigo (nunca publicado). "
                 "Use a release oficial: ") + defaultBaseUrl();
    if (b.startsWithIgnoreCase("https://")) return {};
    if (b.startsWithIgnoreCase("file://")) return {};
    if (b.startsWithIgnoreCase("http://localhost")
        || b.startsWithIgnoreCase("http://127.0.0.1")
        || b.startsWithIgnoreCase("http://[::1]"))
        return {};
    return U("URL base recusada: use HTTPS (HTTP só em localhost; "
             "file:// p/ mirror local).");
}
inline juce::String resolveBaseUrl()
{
    const auto env = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_KIT_DOWNLOAD_BASE_URL", {});
    if (env.isNotEmpty()) return env;
    const auto saved = prefs::get("kitDownloadBaseUrl");
    // Placeholder gravado pela v0.1.6 não pode continuar quebrando.
    if (saved.isNotEmpty() && ! isPlaceholderBase(saved)) return saved;
    return defaultBaseUrl();
}
inline juce::String joinUrl(juce::String base, const juce::String& file)
{
    base = base.trim();
    while (base.endsWithChar('/')) base = base.dropLastCharacters(1);
    return base + "/" + file;
}

// ------------------------------------------------- onde os packs moram
// Destino gravável pelo usuário. No Linux é a mesma raiz que o
// processor já sonda (~/.local/share/opendrums/packs, KitCatalog.h);
// Windows/macOS o processor hoje sonda só a raiz do instalador
// (ProgramData / /Library) — ele precisa passar a sondar também esta
// raiz do usuário p/ o kit baixado tocar (ressalva de integração;
// interface não toca processor/).
inline juce::File downloadTargetRoot()
{
    const auto env = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_KIT_DOWNLOAD_DIR", {});
    if (env.isNotEmpty()) return juce::File(env);
#if JUCE_LINUX
    return juce::File::getSpecialLocation(juce::File::userHomeDirectory)
        .getChildFile(".local/share/opendrums/packs");
#else
    return juce::File::getSpecialLocation(
               juce::File::userApplicationDataDirectory)
        .getChildFile("Yaguarete Audio").getChildFile("OpenDrums")
        .getChildFile("packs");
#endif
}

// Raízes sondadas p/ "já instalado" (espelha KitCatalog::packRoots +
// destino de download). Env OPENDRUMS_KIT_DOWNLOAD_DETECT=target-only
// limita ao destino (selftest/screenshot de instalação limpa).
inline std::vector<juce::File> detectRoots()
{
    std::vector<juce::File> roots;
    auto add = [&](juce::File f) {
        if (f != juce::File() && f.isDirectory()) roots.push_back(f);
    };
    add(downloadTargetRoot());
    if (juce::SystemStats::getEnvironmentVariable(
            "OPENDRUMS_KIT_DOWNLOAD_DETECT", {}) == "target-only")
        return roots;
    const auto env = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_PACKS_DIR", {});
    if (env.isNotEmpty()) add(juce::File(env));
#if JUCE_WINDOWS
    for (const char* company : { "Yaguarete Audio", "Yaguareté Audio" })
        add(juce::File::getSpecialLocation(
                juce::File::commonApplicationDataDirectory)
                .getChildFile(company).getChildFile("OpenDrums")
                .getChildFile("packs"));
#elif JUCE_MAC
    for (const char* company : { "Yaguareté Audio", "Yaguarete Audio" })
        add(juce::File("/Library/Application Support").getChildFile(company)
                .getChildFile("OpenDrums").getChildFile("packs"));
#else
    add(juce::File("/usr/share/opendrums/packs"));
#endif
#ifdef OPENDRUMS_PACK_DIR
    // Standalone dev: packs/ do repo (pai do pack Studio de audição).
    add(juce::File(OPENDRUMS_PACK_DIR).getParentDirectory());
#endif
    return roots;
}

struct InstalledState
{
    bool noBleed = false, bleed = false;
    bool any() const { return noBleed || bleed; }
};
// O instalador grava TODA variante na pasta <id>-kit (stage_pack.py),
// com a variante nomeada no kit.json ("installer_variant"); a pasta
// <id>-kit-sem-bleed é a do download direto (Linux/mirror). Sem ler a
// variante, o Studio incluso (sem bleed) parecia "com bleed" e o menu
// não tinha como saber o que está instalado. Busca em fluxo (kit.json
// tem MBs; para no primeiro acerto).
inline int packBleedVariant(const juce::File& kitJson)
{   // 0 = sem bleed, 1 = com bleed, -1 = não nomeado
    std::unique_ptr<juce::FileInputStream> in(kitJson.createInputStream());
    if (in == nullptr || ! in->openedOk()) return -1;
    juce::String tail;
    std::vector<char> buffer(256 * 1024);
    while (! in->isExhausted())
    {
        const int read = in->read(buffer.data(), (int) buffer.size());
        if (read <= 0) break;
        const auto chunk = tail + juce::String::fromUTF8(buffer.data(), read);
        if (chunk.contains("\"installer_variant\""))
        {
            const auto after = chunk.fromFirstOccurrenceOf(
                "\"installer_variant\"", false, false)
                .substring(0, 64);   // só o valor, não o resto do chunk
            if (after.contains("\"none\"")) return 0;
            if (after.contains("\"full\"")) return 1;
        }
        if (chunk.contains("\"includes_bleed_stems\": false")
            || chunk.contains("\"includes_bleed_stems\":false"))
            return 0;
        tail = chunk.substring(juce::jmax(0, chunk.length() - 128));
    }
    return -1;
}
inline InstalledState detectInstalled(const CatalogEntry& e)
{
    InstalledState s;
    for (auto& root : detectRoots())
    {
        if (root.getChildFile(packFolder(e, false))
                .getChildFile("kit.json").existsAsFile())
            s.noBleed = true;
        const auto canonical = root.getChildFile(packFolder(e, true))
                                   .getChildFile("kit.json");
        if (canonical.existsAsFile())
        {
            if (! e.bleedVariant) s.noBleed = true;
            else if (packBleedVariant(canonical) == 0) s.noBleed = true;
            else s.bleed = true;   // full nomeado ou pack canônico
        }
    }
    return s;
}
// Entrada do catálogo pelo id da interface (menu esquerdo).
inline const CatalogEntry* catalogEntryForId(const juce::String& id)
{
    for (int i = 0; i < numCatalog; ++i)
        if (id == catalog[i].id) return &catalog[i];
    return nullptr;
}
inline juce::String installedLabel(const CatalogEntry& e,
                                   const InstalledState& s)
{
    if (e.bleedVariant && s.noBleed && s.bleed)
        return U("Instalado: sem bleed + com bleed");
    if (s.bleed) return U("Instalado: com bleed");
    if (s.noBleed)
        return e.includedNoBleed ? U("Incluso no instalador · instalado")
                                 : U("Instalado");
    if (e.includedNoBleed)
        return U("Incluso no instalador · não detectado aqui");
    return U("Não instalado");
}

// ------------------------------------------------------------ download
struct Job { int entryIndex = 0; bool withBleed = false; };
struct JobResult
{
    juce::String entryId, entryName, error;   // error vazio = ok
    bool withBleed = false;
    bool installerLaunched = false;  // Win/Mac: assistente aberto,
                                     // instalação conclui nele
    juce::File installedDir;         // pack instalado (Linux/mirror)
    juce::File downloadedFile;       // instalador baixado (Win/Mac)
};
struct Progress
{
    int jobIndex = 0, jobCount = 0;
    juce::String entryName, stage;            // Baixando/Extraindo/…
    juce::int64 bytesDone = 0, bytesTotal = -1;  // -1 = servidor não disse
};

namespace detail
{
inline bool copyLocalFile(const juce::File& src, const juce::File& dst,
                          const std::function<void(juce::int64, juce::int64)>& onBytes,
                          const std::function<bool()>& shouldCancel,
                          juce::String& error)
{
    std::unique_ptr<juce::FileInputStream> in(src.createInputStream());
    std::unique_ptr<juce::FileOutputStream> out(dst.createOutputStream());
    if (in == nullptr || ! in->openedOk())
    { error = U("Arquivo não encontrado no mirror local: ")
            + src.getFullPathName(); return false; }
    if (out == nullptr || ! out->openedOk())
    { error = U("Não foi possível gravar em: ") + dst.getFullPathName();
      return false; }
    const auto total = src.getSize();
    juce::int64 done = 0;
    std::vector<char> buffer(256 * 1024);
    while (! in->isExhausted())
    {
        if (shouldCancel && shouldCancel())
        { error = U("Download cancelado."); return false; }
        const int read = in->read(buffer.data(), (int) buffer.size());
        if (read <= 0) break;
        if (! out->write(buffer.data(), (size_t) read))
        { error = U("Falha ao gravar (disco cheio?): ")
                + dst.getFullPathName(); return false; }
        done += read;
        if (onBytes) onBytes(done, total);
    }
    out->flush();
    return true;
}

#if JUCE_LINUX
// Mesmo padrão do UpdateService: JUCE_USE_CURL=0 não faz HTTPS no
// Linux, então libcurl do sistema via dlopen (sem linkar).
struct CurlApi
{
    void* handle = nullptr;
    void* (*easyInit)() = nullptr;
    int (*easySetopt)(void*, int, ...) = nullptr;
    int (*easyPerform)(void*) = nullptr;
    void (*easyCleanup)(void*) = nullptr;
    int (*easyGetinfo)(void*, int, ...) = nullptr;
    int (*globalInit)(long) = nullptr;
    bool load()
    {
        if (handle != nullptr) return easyInit != nullptr;
        for (const char* name : { "libcurl.so.4", "libcurl.so" })
        { handle = dlopen(name, RTLD_NOW | RTLD_LOCAL);
          if (handle != nullptr) break; }
        if (handle == nullptr) return false;
        auto sym = [this](const char* n) { return dlsym(handle, n); };
        easyInit = (decltype(easyInit)) sym("curl_easy_init");
        easySetopt = (decltype(easySetopt)) sym("curl_easy_setopt");
        easyPerform = (decltype(easyPerform)) sym("curl_easy_perform");
        easyCleanup = (decltype(easyCleanup)) sym("curl_easy_cleanup");
        easyGetinfo = (decltype(easyGetinfo)) sym("curl_easy_getinfo");
        globalInit = (decltype(globalInit)) sym("curl_global_init");
        if (easyInit == nullptr || easySetopt == nullptr
            || easyPerform == nullptr || easyCleanup == nullptr)
            return false;
        static std::once_flag once;
        std::call_once(once, [this] {
            if (globalInit != nullptr) globalInit(3);  // CURL_GLOBAL_ALL
        });
        return true;
    }
};
struct CurlTransfer
{
    juce::FileOutputStream* file = nullptr;
    juce::int64 downloaded = 0;
    std::function<void(juce::int64, juce::int64)> onBytes;
    std::function<bool()> shouldCancel;
    bool writeFailed = false;
};
inline size_t curlWrite(char* ptr, size_t size, size_t nmemb, void* ud)
{
    auto* t = (CurlTransfer*) ud;
    const size_t bytes = size * nmemb;
    if (t->shouldCancel && t->shouldCancel()) return 0;
    if (! t->file->write(ptr, bytes)) { t->writeFailed = true; return 0; }
    t->downloaded += (juce::int64) bytes;
    if (t->onBytes) t->onBytes(t->downloaded, -1);
    return bytes;
}
inline int curlXfer(void* ud, long long dltotal, long long dlnow,
                    long long, long long)
{
    auto* t = (CurlTransfer*) ud;
    if (t->shouldCancel && t->shouldCancel()) return 1;  // aborta
    if (t->onBytes && dltotal > 0) t->onBytes(dlnow, dltotal);
    return 0;
}
#endif // JUCE_LINUX

inline bool httpDownload(const juce::String& url, const juce::File& dst,
                         const std::function<void(juce::int64, juce::int64)>& onBytes,
                         const std::function<bool()>& shouldCancel,
                         juce::String& error, int& httpStatus)
{
    httpStatus = 0;
    std::unique_ptr<juce::FileOutputStream> out(dst.createOutputStream());
    if (out == nullptr || ! out->openedOk())
    { error = U("Não foi possível gravar em: ") + dst.getFullPathName();
      return false; }
#if JUCE_LINUX
    CurlApi curl;
    if (! curl.load())
    { error = U("libcurl não encontrada no sistema — sem HTTPS no Linux.");
      return false; }
    void* easy = curl.easyInit();
    if (easy == nullptr) { error = U("Falha ao iniciar o download."); return false; }
    CurlTransfer transfer;
    transfer.file = out.get();
    transfer.onBytes = onBytes;
    transfer.shouldCancel = shouldCancel;
    auto setopt = [&](int option, auto value) {
        curl.easySetopt(easy, option, value); };
    setopt(10002, url.toRawUTF8());              // CURLOPT_URL
    setopt(20011, (void*) &curlWrite);           // WRITEFUNCTION
    setopt(10001, (void*) &transfer);            // WRITEDATA
    setopt(43, 0L);                              // NOPROGRESS = 0
    setopt(20219, (void*) &curlXfer);            // XFERINFOFUNCTION
    setopt(10057, (void*) &transfer);            // XFERINFODATA
    setopt(52, 1L);                              // FOLLOWLOCATION
    setopt(68, 5L);                              // MAXREDIRS
    setopt(156, 15000L);                         // CONNECTTIMEOUT_MS
    setopt(19, 1024L);                           // LOW_SPEED_LIMIT B/s
    setopt(20, 30L);                             // LOW_SPEED_TIME s
    setopt(181, 3L);                             // PROTOCOLS: HTTP|HTTPS
    setopt(182, 3L);                             // REDIR_PROTOCOLS
    // HTTP aqui só passou na validação se for localhost.
    const int result = curl.easyPerform(easy);
    long status = 0;
    if (curl.easyGetinfo != nullptr)
        curl.easyGetinfo(easy, 2097154, &status);  // RESPONSE_CODE
    curl.easyCleanup(easy);
    out->flush(); out.reset();
    if (shouldCancel && shouldCancel())
    { error = U("Download cancelado."); return false; }
    if (transfer.writeFailed)
    { error = U("Falha ao gravar (disco cheio?): ") + dst.getFullPathName();
      return false; }
    httpStatus = (int) status;
    if (result != 0 || status != 200)
    { error = U("Falha de rede ao baixar (HTTP ") + juce::String((int) status)
            + (result != 0 ? ", curl " + juce::String(result) : juce::String())
            + ") de " + url + U(". Nada foi instalado."); return false; }
    return true;
#else
    int status = 0;
    auto stream = juce::URL(url).createInputStream(
        juce::URL::InputStreamOptions(juce::URL::ParameterHandling::inAddress)
            .withConnectionTimeoutMs(15000)
            .withExtraHeaders("User-Agent: OpenDrums-Plugin\r\n")
            .withStatusCode(&status));
    httpStatus = status;
    if (stream == nullptr || status != 200)
    { error = U("Falha de rede ao baixar (HTTP ") + juce::String(status)
            + U(") de ") + url + U(". Nada foi instalado."); return false; }
    const auto total = stream->getTotalLength();
    juce::int64 done = 0;
    std::vector<char> buffer(256 * 1024);
    while (! stream->isExhausted())
    {
        if (shouldCancel && shouldCancel())
        { error = U("Download cancelado."); return false; }
        const int read = stream->read(buffer.data(), (int) buffer.size());
        if (read <= 0) break;
        if (! out->write(buffer.data(), (size_t) read))
        { error = U("Falha ao gravar (disco cheio?): ")
                + dst.getFullPathName(); return false; }
        done += read;
        if (onBytes) onBytes(done, total);
    }
    out->flush();
    return true;
#endif
}


// SHA-256 próprio (juce_cryptography não é linkado na interface):
// implementação padrão FIPS 180-4, conferida no selftest contra o
// vetor "abc". Só p/ verificar integridade do zip baixado.
struct Sha256
{
    juce::uint32 h[8] = { 0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                          0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19 };
    juce::uint64 totalBytes = 0;
    unsigned char block[64] = {};
    int blockLen = 0;
    static juce::uint32 rotr(juce::uint32 x, int n)
    { return (x >> n) | (x << (32 - n)); }
    void compress(const unsigned char* p)
    {
        static const juce::uint32 k[64] = {
            0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
            0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
            0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
            0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
            0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
            0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
            0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
            0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2 };
        juce::uint32 w[64];
        for (int i = 0; i < 16; ++i)
            w[i] = ((juce::uint32) p[i*4] << 24) | ((juce::uint32) p[i*4+1] << 16)
                 | ((juce::uint32) p[i*4+2] << 8) | (juce::uint32) p[i*4+3];
        for (int i = 16; i < 64; ++i)
        {
            const auto s0 = rotr(w[i-15],7) ^ rotr(w[i-15],18) ^ (w[i-15] >> 3);
            const auto s1 = rotr(w[i-2],17) ^ rotr(w[i-2],19) ^ (w[i-2] >> 10);
            w[i] = w[i-16] + s0 + w[i-7] + s1;
        }
        juce::uint32 a=h[0],b=h[1],c=h[2],d=h[3],e=h[4],f=h[5],g=h[6],hh=h[7];
        for (int i = 0; i < 64; ++i)
        {
            const auto S1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25);
            const auto ch = (e & f) ^ (~e & g);
            const auto t1 = hh + S1 + ch + k[i] + w[i];
            const auto S0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22);
            const auto maj = (a & b) ^ (a & c) ^ (b & c);
            const auto t2 = S0 + maj;
            hh=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
        }
        h[0]+=a; h[1]+=b; h[2]+=c; h[3]+=d;
        h[4]+=e; h[5]+=f; h[6]+=g; h[7]+=hh;
    }
    void update(const unsigned char* data, size_t len)
    {
        totalBytes += len;
        while (len > 0)
        {
            const int take = juce::jmin((int) len, 64 - blockLen);
            std::memcpy(block + blockLen, data, (size_t) take);
            blockLen += take; data += take; len -= (size_t) take;
            if (blockLen == 64) { compress(block); blockLen = 0; }
        }
    }
    juce::String hexDigest()
    {
        const juce::uint64 bits = totalBytes * 8;
        const unsigned char pad = 0x80;
        update(&pad, 1);
        const unsigned char zero = 0;
        while (blockLen != 56) update(&zero, 1);
        unsigned char lenBytes[8];
        for (int i = 0; i < 8; ++i)
            lenBytes[i] = (unsigned char) (bits >> (56 - i * 8));
        // sem contar no total: alimenta direto no bloco final
        std::memcpy(block + 56, lenBytes, 8);
        compress(block);
        juce::String out;
        for (auto v : h) out += juce::String::toHexString(v)
                                    .paddedLeft('0', 8);
        return out;
    }
};
inline juce::String sha256HexOfFile(const juce::File& file)
{
    std::unique_ptr<juce::FileInputStream> in(file.createInputStream());
    if (in == nullptr || ! in->openedOk()) return {};
    Sha256 sha;
    std::vector<unsigned char> buffer(256 * 1024);
    while (! in->isExhausted())
    {
        const int read = in->read(buffer.data(), (int) buffer.size());
        if (read <= 0) break;
        sha.update(buffer.data(), (size_t) read);
    }
    return sha.hexDigest();
}

// Extrai o zip p/ staging validando caminho de cada entrada
// (zip-slip recusado) e devolve a pasta do pack extraída.
inline juce::File extractPack(const juce::File& zipFile,
                              const juce::String& expectedFolder,
                              const juce::File& stagingDir,
                              const std::function<bool()>& shouldCancel,
                              juce::String& error)
{
    juce::ZipFile zip(zipFile);
    if (zip.getNumEntries() == 0)
    { error = U("Arquivo baixado não é um zip válido (ou veio vazio).");
      return {}; }
    stagingDir.deleteRecursively();
    stagingDir.createDirectory();
    for (int i = 0; i < zip.getNumEntries(); ++i)
    {
        if (shouldCancel && shouldCancel())
        { error = U("Download cancelado."); return {}; }
        const auto* entry = zip.getEntry(i);
        const auto name = entry->filename.replaceCharacter('\\', '/');
        if (name.startsWithChar('/') || name.contains("../")
            || name == ".." || name.contains(":"))
        { error = U("Zip recusado: caminho inseguro na entrada “")
                + name + U("”."); return {}; }
        if (name.endsWithChar('/')) continue;   // pasta
        auto target = stagingDir.getChildFile(name);
        target.getParentDirectory().createDirectory();
        std::unique_ptr<juce::InputStream> in(zip.createStreamForEntry(i));
        std::unique_ptr<juce::FileOutputStream> out(
            target.createOutputStream());
        if (in == nullptr || out == nullptr || ! out->openedOk())
        { error = U("Falha ao extrair “") + name + U("” (disco cheio?).");
          return {}; }
        out->writeFromInputStream(*in, -1);
        out->flush();
    }
    // Formato A: pasta do pack na raiz do zip. Formato B: arquivos na
    // raiz (kit.json solto) — a pasta esperada é criada na instalação.
    auto nested = stagingDir.getChildFile(expectedFolder);
    if (nested.getChildFile("kit.json").existsAsFile()) return nested;
    if (stagingDir.getChildFile("kit.json").existsAsFile())
        return stagingDir;
    error = U("Zip sem kit.json (esperado em ") + expectedFolder
          + U("/kit.json ou na raiz) — pack recusado, nada instalado.");
    return {};
}
} // namespace detail


namespace detail
{
// Baixa o asset; se a release o partiu (>1,9 GB: .part00, .part01…),
// remonta as partes em sequência. Progresso em bytes (total só quando
// é arquivo único e o servidor diz o tamanho).
inline bool downloadAsset(const juce::String& baseUrl,
                          const juce::String& asset,
                          const juce::File& dst,
                          const std::function<void(juce::int64, juce::int64)>& onBytes,
                          const std::function<bool()>& shouldCancel,
                          juce::String& error)
{
    dst.deleteFile();
    int status = 0;
    if (httpDownload(joinUrl(baseUrl, asset), dst, onBytes,
                     shouldCancel, error, status))
        return true;
    if (status != 404) { dst.deleteFile(); return false; }
    // Sem asset inteiro: tenta as partes.
    juce::int64 doneBefore = 0;
    for (int part = 0; part < 16; ++part)
    {
        const auto partName = asset + ".part"
            + juce::String(part).paddedLeft('0', 2);
        const auto partFile = dst.getSiblingFile(partName + ".tmp");
        partFile.deleteFile();
        auto progress = [&](juce::int64 done, juce::int64) {
            if (onBytes) onBytes(doneBefore + done, -1); };
        juce::String partError;
        int partStatus = 0;
        const bool ok = httpDownload(joinUrl(baseUrl, partName), partFile,
                                     progress, shouldCancel,
                                     partError, partStatus);
        if (! ok)
        {
            partFile.deleteFile();
            if (partStatus == 404 && part > 0)
                return true;   // acabaram as partes: remontado
            dst.deleteFile();
            error = part == 0
                ? U("Kit não encontrado na release (HTTP 404): ") + asset
                      + U(" — confira a URL base.")
                : partError;
            return false;
        }
        // Anexa a parte ao arquivo final.
        std::unique_ptr<juce::FileInputStream> in(
            partFile.createInputStream());
        std::unique_ptr<juce::FileOutputStream> out(
            dst.createOutputStream());
        if (in == nullptr || out == nullptr || ! out->openedOk()
            || ! out->setPosition(dst.getSize()))
        { error = U("Falha ao remontar as partes em ")
                + dst.getFullPathName();
          partFile.deleteFile(); dst.deleteFile(); return false; }
        out->writeFromInputStream(*in, -1);
        out->flush(); out.reset(); in.reset();
        doneBefore = dst.getSize();
        partFile.deleteFile();
        if (onBytes) onBytes(doneBefore, -1);
    }
    error = U("Asset partido em partes demais: ") + asset;
    dst.deleteFile();
    return false;
}

// Linux: pack puro em tar.zst. Extrai com o tar do sistema (zstd) p/
// staging e devolve a pasta do pack; erro nomeado se faltar tar/zstd.
inline juce::File extractTarZst(const juce::File& archive,
                                const juce::String& expectedFolder,
                                const juce::File& stagingDir,
                                juce::String& error)
{
    stagingDir.deleteRecursively();
    stagingDir.createDirectory();
    juce::ChildProcess tar;
    const juce::StringArray args { "tar", "--zstd", "-xf",
                                   archive.getFullPathName(),
                                   "-C", stagingDir.getFullPathName() };
    if (! tar.start(args))
    { error = U("Não foi possível executar o tar do sistema p/ "
                "extrair ") + archive.getFileName() + ".";
      return {}; }
    if (! tar.waitForProcessToFinish(10 * 60 * 1000))
    { tar.kill();
      error = U("Extração demorou demais e foi interrompida: ")
            + archive.getFileName() + ".";
      return {}; }
    const auto output = tar.readAllProcessOutput().trim();
    auto nested = stagingDir.getChildFile(expectedFolder);
    if (tar.getExitCode() != 0
        || ! nested.getChildFile("kit.json").existsAsFile())
    { error = U("Falha ao extrair ") + archive.getFileName()
            + U(" (tar/zstd do sistema; saída: ")
            + (output.isEmpty() ? U("sem saída") : output.substring(0, 200))
            + U("). Nada foi instalado.");
      return {}; }
    return nested;
}

// Troca a pasta do pack com backup/rollback. Devolve destino ou erro.
inline juce::File installExtracted(const juce::File& extracted,
                                   const juce::File& staging,
                                   const juce::File& targetRoot,
                                   const juce::String& folder,
                                   juce::String& error)
{
    const auto dest = targetRoot.getChildFile(folder);
    const auto backup = targetRoot.getChildFile(".downloads")
                            .getChildFile(folder + ".anterior");
    backup.deleteRecursively();
    const bool hadDest = dest.isDirectory();
    if (hadDest && ! dest.moveFileTo(backup))
    { error = U("Não foi possível substituir o pack existente em ")
            + dest.getFullPathName();
      return {}; }
    const bool moved = (extracted == staging)
        ? staging.moveFileTo(dest) : extracted.moveFileTo(dest);
    if (! moved)
    {
        if (hadDest) backup.moveFileTo(dest);
        error = U("Falha ao mover o pack p/ ") + dest.getFullPathName();
        return {};
    }
    backup.deleteRecursively();
    staging.deleteRecursively();
    return dest;
}
} // namespace detail

// Um job, bloqueante (roda na thread do KitDownloader; selftest chama
// direto). Progresso/cancelamento por callback.
inline JobResult downloadOne(const Job& job, const juce::String& baseUrl,
                             const juce::File& targetRoot,
                             const std::function<void(Progress)>& onProgress,
                             const std::function<bool()>& shouldCancel)
{
    const auto& e = catalog[juce::jlimit(0, numCatalog - 1, job.entryIndex)];
    JobResult result;
    result.entryId = e.id;
    result.entryName = U(e.name);
    result.withBleed = job.withBleed && e.bleedVariant;
    auto fail = [&](juce::String error) { result.error = std::move(error);
                                          return result; };

    if (auto baseError = validateBaseUrl(baseUrl); baseError.isNotEmpty())
        return fail(baseError);
    targetRoot.createDirectory();
    const auto workDir = targetRoot.getChildFile(".downloads");
    workDir.createDirectory();
    auto report = [&](const char* stage, juce::int64 done, juce::int64 total) {
        if (onProgress)
            onProgress({ 0, 1, result.entryName, U(stage), done, total });
    };
    auto onBytes = [&](juce::int64 done, juce::int64 total) {
        report("Baixando", done, total); };
    const auto folder = packFolder(e, result.withBleed);
    juce::String error;

    // Mirror local file://: .zip antigo, instala direto na raiz.
    if (baseUrl.trim().startsWithIgnoreCase("file://"))
    {
        const auto archive = archiveName(e, result.withBleed);
        const auto partFile = workDir.getChildFile(archive + ".part");
        partFile.deleteFile();
        report("Baixando", 0, -1);
        auto srcDir = juce::File(juce::URL(baseUrl.trim()).getLocalFile());
        if (! detail::copyLocalFile(srcDir.getChildFile(archive), partFile,
                                    onBytes, shouldCancel, error))
        { partFile.deleteFile(); return fail(error); }
        report("Extraindo", 0, -1);
        const auto staging = workDir.getChildFile("staging-" + folder);
        auto extracted = detail::extractPack(partFile, folder, staging,
                                             shouldCancel, error);
        partFile.deleteFile();
        if (extracted == juce::File())
        { staging.deleteRecursively(); return fail(error); }
        report("Instalando", 0, -1);
        auto dest = detail::installExtracted(extracted, staging,
                                             targetRoot, folder, error);
        if (dest == juce::File())
        { staging.deleteRecursively(); return fail(error); }
        result.installedDir = dest;
        return result;
    }

    // Studio sem bleed nao tem asset avulso na release (vai no
    // instalador principal): nao pedir URL que responde 404.
    if (e.includedNoBleed && ! result.withBleed)
        return fail(U("O Studio sem bleed já vem no instalador "
                      "principal do OpenDrums — não há download "
                      "avulso dele. Para a variante com bleed, "
                      "marque “com bleed”."));
    // Release oficial (HTTPS): asset real do sistema, com partes.
    const auto asset = assetName(e, result.withBleed);
    const auto downloaded = workDir.getChildFile(asset);
    report("Baixando", 0, -1);
    if (! detail::downloadAsset(baseUrl, asset, downloaded,
                                onBytes, shouldCancel, error))
        return fail(error);
    result.downloadedFile = downloaded;

#if JUCE_LINUX
    // Pack puro: extrai e instala na raiz do usuário (sem sudo).
    report("Extraindo", 0, -1);
    const auto staging = workDir.getChildFile("staging-" + folder);
    const juce::String packId = (e.library
                                 || juce::String(e.id) == "percussao")
        ? juce::String(e.id) : juce::String(e.id) + "-kit";
    auto extracted = detail::extractTarZst(downloaded, packId,
                                           staging, error);
    if (extracted == juce::File())
    { staging.deleteRecursively(); return fail(error); }
    report("Instalando", 0, -1);
    auto dest = detail::installExtracted(extracted, staging,
                                         targetRoot, folder, error);
    if (dest == juce::File())
    { staging.deleteRecursively(); return fail(error); }
    downloaded.deleteFile();
    result.installedDir = dest;
    return result;
#else
    // Windows/macOS: o instalador oficial instala na raiz do sistema
    // (a que o processor sonda). Abrir o assistente é a instalação;
    // o menu atualiza quando a tela de download fecha.
    report("Abrindo instalador", downloaded.getSize(), downloaded.getSize());
    if (! downloaded.startAsProcess())
        return fail(U("Baixou, mas não foi possível abrir o instalador "
                      "automaticamente. Ele está em: ")
                    + downloaded.getFullPathName());
    result.installerLaunched = true;
    return result;
#endif
}

// Fila sequencial (um kit por vez: banda/disco), thread própria,
// progresso e cancelamento. Estado compartilhado: fechar o editor no
// meio cancela e desanexa — a thread termina sozinha sem tocar UI
// morta (callbacks via SafePointer do chamador + flag de vida).
class KitDownloader
{
public:
    ~KitDownloader() { cancel(); }
    bool busy() const { return state != nullptr && state->running.load(); }
    void cancel()
    { if (state != nullptr) state->cancelled.store(true); }

    void start(std::vector<Job> jobs, juce::String baseUrl,
               juce::File targetRoot,
               std::function<void(Progress)> onProgress,
               std::function<void(std::vector<JobResult>)> onDone)
    {
        if (busy() || jobs.empty()) return;
        auto shared = std::make_shared<Shared>();
        state = shared;
        std::thread([shared, jobs = std::move(jobs),
                     baseUrl = std::move(baseUrl),
                     targetRoot = std::move(targetRoot),
                     onProgress = std::move(onProgress),
                     onDone = std::move(onDone)] {
            std::vector<JobResult> results;
            for (int i = 0; i < (int) jobs.size(); ++i)
            {
                if (shared->cancelled.load())
                {
                    const auto& e = catalog[juce::jlimit(
                        0, numCatalog - 1, jobs[(size_t) i].entryIndex)];
                    JobResult r;
                    r.entryId = e.id; r.entryName = U(e.name);
                    r.withBleed = jobs[(size_t) i].withBleed;
                    r.error = U("Download cancelado.");
                    results.push_back(std::move(r));
                    continue;
                }
                auto progress = [&](Progress p) {
                    p.jobIndex = i;
                    p.jobCount = (int) jobs.size();
                    if (onProgress)
                        juce::MessageManager::callAsync(
                            [onProgress, p] { onProgress(p); });
                };
                results.push_back(downloadOne(
                    jobs[(size_t) i], baseUrl, targetRoot, progress,
                    [shared] { return shared->cancelled.load(); }));
            }
            shared->running.store(false);
            if (onDone)
                juce::MessageManager::callAsync(
                    [onDone, results] { onDone(results); });
        }).detach();
    }

private:
    struct Shared
    {
        std::atomic<bool> running { true }, cancelled { false };
    };
    std::shared_ptr<Shared> state;
};
} // namespace od::kitdl
