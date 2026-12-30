#include "UpdateService.h"
#include "UpdateChecker.h"

#include <atomic>
#include <functional>
#include <mutex>
#include <thread>
#include <vector>
#if JUCE_LINUX
 #include <dlfcn.h>
#endif

// Rede/dialogos do Check for Updates (padrao Mr. M v0.7.1): SOMENTE no
// clique do botao -- sem check automatico em background. Nada baixa nem
// executa sem confirmacao explicita; download so do repositório oficial
// via HTTPS (validado em UpdateChecker.h) e o instalador so abre apos
// uma segunda confirmacao, com o arquivo ja baixado e conferido.

namespace od::updateui {

const char* currentVersion() {
#if defined(OPENDRUMS_VERSION_STRING)
    return OPENDRUMS_VERSION_STRING;
#elif defined(JucePlugin_VersionString)
    return JucePlugin_VersionString;
#elif defined(JUCE_APPLICATION_VERSION_STRING)
    return JUCE_APPLICATION_VERSION_STRING;
#else
    return "0.0.0";  // sem versao do CMake: qualquer release e "nova"
#endif
}

void openDonatePage() {
    juce::URL(update::kDonateUrl).launchInDefaultBrowser();
}

namespace {

juce::String U(const char* s) { return juce::String::fromUTF8(s); }

update::Platform currentPlatform() {
#if JUCE_WINDOWS
    return update::Platform::Windows;
#elif JUCE_MAC
    return update::Platform::MacOS;
#elif JUCE_LINUX
    return update::Platform::Linux;
#else
    return update::Platform::Unknown;
#endif
}

juce::String platformInstallWarning() {
#if JUCE_WINDOWS
    return U("O Windows vai pedir confirmação de administrador (UAC) "
             "ao abrir o instalador.");
#elif JUCE_MAC
    return U("O instalador do sistema (macOS) vai abrir e pode pedir "
             "sua senha de administrador.");
#elif JUCE_LINUX
    return U("O gerenciador de pacotes vai abrir o .deb e pedir sua "
             "senha de administrador.");
#else
    return {};
#endif
}

void showInfo(juce::Component* parent, const juce::String& message) {
    juce::AlertWindow::showMessageBoxAsync(
        juce::AlertWindow::InfoIcon, "Check for Updates", message, "OK",
        parent);
}

// --- HTTP(S) minimo p/ o check for updates (copia do Mr. M) ---
// Windows/macOS: rede nativa do JUCE. Linux: JUCE_USE_CURL=1 exigiria
// headers do libcurl na compilacao e JUCE_USE_CURL=0 nao faz HTTPS,
// entao carregamos o libcurl do sistema via dlopen (sem linkar, sem
// dependencia nova no .deb; se nao houver libcurl, erro honesto).
// So HTTPS, so as URLs ja validadas pelo UpdateChecker.
struct HttpResponse {
    int status = 0;
    juce::String body;
};

#if JUCE_LINUX
struct CurlApi {
    void* handle = nullptr;
    void* (*easyInit)() = nullptr;
    int (*easySetopt)(void*, int, ...) = nullptr;
    int (*easyPerform)(void*) = nullptr;
    void (*easyCleanup)(void*) = nullptr;
    int (*easyGetinfo)(void*, int, ...) = nullptr;
    void* (*slistAppend)(void*, const char*) = nullptr;
    void (*slistFreeAll)(void*) = nullptr;
    int (*globalInit)(long) = nullptr;

    bool load() {
        if (handle != nullptr) return easyInit != nullptr;
        for (const char* name : {"libcurl.so.4", "libcurl.so"}) {
            handle = dlopen(name, RTLD_NOW | RTLD_LOCAL);
            if (handle != nullptr) break;
        }
        if (handle == nullptr) return false;
        auto sym = [this](const char* n) { return dlsym(handle, n); };
        easyInit = (decltype(easyInit))sym("curl_easy_init");
        easySetopt = (decltype(easySetopt))sym("curl_easy_setopt");
        easyPerform = (decltype(easyPerform))sym("curl_easy_perform");
        easyCleanup = (decltype(easyCleanup))sym("curl_easy_cleanup");
        easyGetinfo = (decltype(easyGetinfo))sym("curl_easy_getinfo");
        slistAppend = (decltype(slistAppend))sym("curl_slist_append");
        slistFreeAll = (decltype(slistFreeAll))sym("curl_slist_free_all");
        globalInit = (decltype(globalInit))sym("curl_global_init");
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

struct CurlTransfer {
    std::string body;
    juce::FileOutputStream* file = nullptr;
    long long downloaded = 0;
    std::function<void(double)> progress;
    std::function<bool()> shouldAbort;
    long long expectedSize = 0;
};

size_t curlWrite(char* ptr, size_t size, size_t nmemb, void* userdata) {
    auto* transfer = (CurlTransfer*)userdata;
    size_t bytes = size * nmemb;
    if (transfer->shouldAbort && transfer->shouldAbort()) return 0;
    if (transfer->file != nullptr) {
        if (!transfer->file->write(ptr, bytes)) return 0;
        transfer->downloaded += (long long)bytes;
        if (transfer->progress && transfer->expectedSize > 0)
            transfer->progress((double)transfer->downloaded
                               / (double)transfer->expectedSize);
    } else {
        transfer->body.append(ptr, bytes);
        if (transfer->body.size() > 4 * 1024 * 1024) return 0;  // teto API
    }
    return bytes;
}

// Executa um GET HTTPS via libcurl (dlopen). Devolve status HTTP (0 se
// nem conectou). Constantes CURLOPT_* da ABI estavel do libcurl.
int curlGet(const juce::String& url, const juce::StringArray& headers,
            int timeoutMs, CurlTransfer& transfer,
            bool totalTimeout = true) {
    CurlApi curl;
    if (!curl.load()) return 0;
    void* easy = curl.easyInit();
    if (easy == nullptr) return 0;
    void* headerList = nullptr;
    if (curl.slistAppend != nullptr)
        for (const auto& header : headers)
            headerList = curl.slistAppend(headerList, header.toRawUTF8());
    auto setopt = [&](int option, auto value) {
        curl.easySetopt(easy, option, value);
    };
    setopt(10002, url.toRawUTF8());                    // CURLOPT_URL
    setopt(20011, (void*)&curlWrite);                  // WRITEFUNCTION
    setopt(10001, (void*)&transfer);                   // WRITEDATA
    if (headerList != nullptr) setopt(10023, headerList);  // HTTPHEADER
    setopt(52, 1L);                                    // FOLLOWLOCATION
    setopt(68, 5L);                                    // MAXREDIRS
    setopt(156, (long)timeoutMs);                      // CONNECTTIMEOUT_MS
    if (totalTimeout)
        setopt(155, (long)(timeoutMs * 4));            // TIMEOUT_MS total
    else {
        // Download do instalador (>300 MB): sem teto total (60 s
        // matava conexao lenta); so desiste se travar de verdade.
        setopt(19, 1024L);                             // LOW_SPEED_LIMIT
        setopt(20, 30L);                               // LOW_SPEED_TIME
    }
    setopt(181, 2L);                                   // PROTOCOLS: HTTPS
    setopt(182, 2L);                                   // REDIR_PROTOCOLS
    int result = curl.easyPerform(easy);
    long status = 0;
    if (curl.easyGetinfo != nullptr)
        curl.easyGetinfo(easy, 2097154, &status);      // RESPONSE_CODE
    if (headerList != nullptr && curl.slistFreeAll != nullptr)
        curl.slistFreeAll(headerList);
    curl.easyCleanup(easy);
    return result == 0 ? (int)status : 0;
}
#endif  // JUCE_LINUX

HttpResponse httpGet(const juce::String& url,
                     const juce::StringArray& headers, int timeoutMs) {
    HttpResponse response;
#if JUCE_LINUX
    CurlTransfer transfer;
    response.status = curlGet(url, headers, timeoutMs, transfer);
    if (response.status == 200)
        response.body = juce::String::fromUTF8(transfer.body.c_str(),
                                               (int)transfer.body.size());
#else
    int status = 0;
    auto stream = juce::URL(url).createInputStream(
        juce::URL::InputStreamOptions(
            juce::URL::ParameterHandling::inAddress)
            .withConnectionTimeoutMs(timeoutMs)
            .withExtraHeaders(headers.joinIntoString("\r\n") + "\r\n")
            .withStatusCode(&status));
    response.status = status;
    if (stream != nullptr && status == 200)
        response.body = stream->readEntireStreamAsString();
#endif
    return response;
}

// Baixa p/ arquivo com progresso (0..1) e cancelamento. Erro vazio = ok.
juce::String httpDownload(const juce::String& url, const juce::File& target,
                          long long expectedSize,
                          const std::function<void(double)>& progress,
                          const std::function<bool()>& shouldAbort) {
    target.deleteFile();
    std::unique_ptr<juce::FileOutputStream> out(target.createOutputStream());
    if (out == nullptr || !out->openedOk())
        return U("Não foi possível gravar em:\n") + target.getFullPathName();
#if JUCE_LINUX
    CurlTransfer transfer;
    transfer.file = out.get();
    transfer.progress = progress;
    transfer.shouldAbort = shouldAbort;
    transfer.expectedSize = expectedSize;
    int status = curlGet(url, {"User-Agent: OpenDrums-Plugin"}, 15000,
                         transfer, false);
    out->flush();
    out.reset();
    if (shouldAbort && shouldAbort()) {
        target.deleteFile();
        return U("Download cancelado.");
    }
    if (status != 200) {
        target.deleteFile();
        return U("Falha de rede ao baixar (HTTP ") + juce::String(status)
             + ").";
    }
    return {};
#else
    int status = 0;
    auto stream = juce::URL(url).createInputStream(
        juce::URL::InputStreamOptions(
            juce::URL::ParameterHandling::inAddress)
            .withConnectionTimeoutMs(15000)
            .withExtraHeaders("User-Agent: OpenDrums-Plugin\r\n")
            .withStatusCode(&status));
    if (stream == nullptr || status != 200) {
        out.reset();
        target.deleteFile();
        return U("Falha de rede ao baixar (HTTP ") + juce::String(status)
             + ").";
    }
    const long long total = expectedSize > 0 ? expectedSize
                                             : stream->getTotalLength();
    std::vector<char> buffer(65536);
    long long done = 0;
    while (!stream->isExhausted()) {
        if (shouldAbort && shouldAbort()) {
            out.reset();
            target.deleteFile();
            return U("Download cancelado.");
        }
        int read = stream->read(buffer.data(), (int)buffer.size());
        if (read <= 0) break;
        out->write(buffer.data(), (size_t)read);
        done += read;
        if (progress && total > 0) progress((double)done / (double)total);
    }
    out->flush();
    return {};
#endif
}

// Download com progresso (janela modal do JUCE, thread propria,
// cancelavel). Verifica o tamanho final contra o anunciado na release.
// Destino: pasta temporaria do sistema (o instalador principal passa de
// 300 MB com o Studio incluso; nada e instalado sem confirmacao).
struct InstallerDownload : public juce::ThreadWithProgressWindow {
    update::Asset asset;
    juce::File target;
    juce::String error;
    std::function<void(juce::File, juce::String)> onComplete;

    explicit InstallerDownload(update::Asset a)
        : juce::ThreadWithProgressWindow(
              U("Baixando atualização..."), true, true),
          asset(std::move(a)) {
        target = juce::File::getSpecialLocation(
                     juce::File::tempDirectory)
                     .getChildFile(juce::String::fromUTF8(asset.name.c_str()));
    }

    void run() override {
        setStatusMessage(U("Baixando ")
                         + juce::String::fromUTF8(asset.name.c_str())
                         + "...");
        error = httpDownload(
            juce::String::fromUTF8(asset.downloadUrl.c_str()), target,
            asset.sizeBytes,
            [this](double fraction) { setProgress(fraction); },
            [this] { return threadShouldExit(); });
        if (error.isEmpty() && asset.sizeBytes > 0
            && target.getSize() != asset.sizeBytes) {
            error = U("Download incompleto (tamanho diferente do "
                      "anunciado na release). Nada foi instalado.");
            target.deleteFile();
        }
    }

    void threadComplete(bool userPressedCancel) override {
        if (userPressedCancel && error.isEmpty())
            error = U("Download cancelado.");
        auto callback = std::move(onComplete);
        auto finishedTarget = target;
        auto finishedError = error;
        delete this;
        if (callback) callback(finishedTarget, finishedError);
    }
};

void downloadAndOfferInstaller(juce::Component* parent,
                               const update::Asset& asset) {
    if (!update::isAllowedDownloadUrl(asset.downloadUrl)) {
        showInfo(parent,
                 U("URL de download fora do repositório oficial - "
                   "recusado. Nada foi baixado."));
        return;
    }
    auto* download = new InstallerDownload(asset);
    juce::Component::SafePointer<juce::Component> safe(parent);
    download->onComplete = [safe](juce::File target, juce::String error) {
        if (error.isNotEmpty()) {
            showInfo(safe.getComponent(), error);
            return;
        }
        // Confirmacao explicita antes de abrir o instalador.
        auto* dialog = new juce::AlertWindow(
            U("Download concluído"),
            U("Instalador baixado para:\n") + target.getFullPathName()
                + U("\n\nAbrir o instalador agora? ")
                + platformInstallWarning()
                + U("\nFeche a DAW para concluir a instalação e reabra "
                    "o plugin para aplicar a atualização."),
            juce::AlertWindow::InfoIcon, safe.getComponent());
        dialog->addButton(U("Abrir instalador"), 1,
                          juce::KeyPress(juce::KeyPress::returnKey));
        dialog->addButton(U("Depois"), 0,
                          juce::KeyPress(juce::KeyPress::escapeKey));
        dialog->enterModalState(
            true,
            juce::ModalCallbackFunction::create(
                [safe, dialog, target](int result) {
                    delete dialog;
                    if (result != 1) return;
                    if (!target.startAsProcess())
                        showInfo(safe.getComponent(),
                                 U("Não foi possível abrir o instalador "
                                   "automaticamente. Ele está em:\n")
                                     + target.getFullPathName());
                }),
            false);
    };
    download->launchThread();  // janela de progresso modal, cancelavel
}

void showUpdateDialog(juce::Component* parent,
                      const update::Release& release) {
    auto asset = update::chooseAsset(release, currentPlatform());
    juce::String message = U("Versão atual: ") + currentVersion()
                         + U("\nNova versão: ")
                         + juce::String::fromUTF8(release.tag.c_str());
    auto notes = update::summarizeNotes(release.notes);
    if (!notes.empty())
        message += U("\n\nNovidades:\n")
                 + juce::String::fromUTF8(notes.c_str());
    if (asset.has_value()) {
        message += U("\n\nBaixar o instalador agora? ")
                 + platformInstallWarning();
        if (asset->sizeBytes > 0)
            message += U("\nDownload: ")
                     + juce::String(asset->sizeBytes / (1024.0 * 1024.0), 1)
                     + " MB ("
                     + juce::String::fromUTF8(asset->name.c_str()) + ").";
    } else {
        message += U("\n\nEsta release não traz instalador para este "
                     "sistema. Voce pode abrir a página da release no "
                     "navegador.");
    }
    auto* dialog = new juce::AlertWindow(U("Nova versão disponível"),
                                         message,
                                         juce::AlertWindow::InfoIcon,
                                         parent);
    if (asset.has_value())
        dialog->addButton(U("Baixar"), 1,
                          juce::KeyPress(juce::KeyPress::returnKey));
    else
        dialog->addButton(U("Abrir página da release"), 2);
    dialog->addButton(U("Depois"), 0,
                      juce::KeyPress(juce::KeyPress::escapeKey));
    juce::Component::SafePointer<juce::Component> safe(parent);
    dialog->enterModalState(
        true,
        juce::ModalCallbackFunction::create(
            [safe, dialog, asset, release](int result) {
                delete dialog;
                if (result == 1 && asset.has_value())
                    downloadAndOfferInstaller(safe.getComponent(), *asset);
                else if (result == 2
                         && update::isAllowedReleasePageUrl(release.htmlUrl))
                    juce::URL(juce::String::fromUTF8(release.htmlUrl.c_str()))
                        .launchInDefaultBrowser();
            }),
        false);
}

std::atomic<bool> checkBusy{false};

}  // namespace

void checkForUpdates(juce::Component* parent, juce::TextButton* button) {
    if (checkBusy.exchange(true)) return;  // ja verificando
    if (button != nullptr) {
        button->setButtonText(U("Verificando..."));
        button->setEnabled(false);
    }
    juce::Component::SafePointer<juce::Component> safeParent(parent);
    juce::Component::SafePointer<juce::TextButton> safeButton(button);
    std::thread([safeParent, safeButton] {
        auto response = httpGet(
            update::kLatestReleaseApiUrl,
            {"User-Agent: OpenDrums-Plugin",
             "Accept: application/vnd.github+json"},
            8000);
        int status = response.status;
        juce::String body = response.body;
        juce::MessageManager::callAsync([safeParent, safeButton, status,
                                         body] {
            checkBusy.store(false);
            if (safeButton != nullptr) {
                safeButton->setButtonText("Check for Updates");
                safeButton->setEnabled(true);
            }
            auto* parent = safeParent.getComponent();
            auto release = body.isNotEmpty()
                               ? update::parseLatestReleaseJson(
                                     body.toStdString())
                               : std::nullopt;
            if (!release.has_value()) {
                showInfo(parent,
                         U("Não foi possível verificar agora (sem "
                           "conexão ou GitHub indisponível")
                             + (status != 0
                                    ? ", HTTP " + juce::String(status)
                                    : juce::String())
                             + U("). Nada foi alterado."));
                return;
            }
            if (!update::isUpdateAvailable(currentVersion(), release->tag)) {
                showInfo(parent,
                         U("Você já está na versão mais recente (")
                             + currentVersion() + ").");
                return;
            }
            showUpdateDialog(parent, *release);
        });
    }).detach();
}

}  // namespace od::updateui
