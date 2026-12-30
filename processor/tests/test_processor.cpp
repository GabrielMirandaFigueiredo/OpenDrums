// Teste do processor OpenDrums com o pack sintético do motor.
// Sem display, sem sample do clone antigo. Sai != 0 se algo falhar.
#include "PluginProcessor.h"
#include "../../interface/Source/EmbeddedData.h"
#include "MixerPage.h"

#include <cmath>
#include <cstdlib>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>

static int failures = 0, checks = 0;
#define CHECK(cond, msg) do { ++checks; if (!(cond)) { ++failures; \
    std::printf("FALHOU: %s (linha %d)\n", msg, __LINE__); } } while (0)

using namespace odproc;

static void setParam(OpenDrumsProcessor& p, const char* id, float value) {
    auto* param = p.apvts.getParameter(id);
    if (param) param->setValueNotifyingHost(param->convertTo0to1(value));
}

struct Render {
    juce::AudioBuffer<float> buf{16, 512};
    double peak = 0, rms = 0;
    void run(OpenDrumsProcessor& p, juce::MidiBuffer midi, int blocks = 20) {
        peak = 0; double sumSq = 0; long count = 0;
        for (int b = 0; b < blocks; ++b) {
            buf.clear();
            juce::MidiBuffer m = (b == 0) ? midi : juce::MidiBuffer{};
            p.processBlock(buf, m);
            for (int ch = 0; ch < 2; ++ch)
                for (int i = 0; i < buf.getNumSamples(); ++i) {
                    const float s = buf.getSample(ch, i);
                    peak = std::max(peak, double(std::abs(s)));
                    sumSq += double(s) * s; ++count;
                }
        }
        rms = std::sqrt(sumSq / std::max(1L, count));
    }
    // Mede só a segunda metade (cauda), ignorando o ataque seco.
    void runTail(OpenDrumsProcessor& p, juce::MidiBuffer midi, int blocks = 120) {
        double sumSq = 0; long count = 0; peak = 0;
        for (int b = 0; b < blocks; ++b) {
            buf.clear();
            juce::MidiBuffer m = (b == 0) ? midi : juce::MidiBuffer{};
            p.processBlock(buf, m);
            if (b < blocks / 2) continue;
            for (int ch = 0; ch < 2; ++ch)
                for (int i = 0; i < buf.getNumSamples(); ++i) {
                    const float v = buf.getSample(ch, i);
                    peak = std::max(peak, double(std::abs(v)));
                    sumSq += double(v) * v; ++count;
                }
        }
        rms = std::sqrt(sumSq / std::max(1L, count));
    }
    double channelPeak(int ch) const { // último bloco apenas
        double pk = 0;
        for (int i = 0; i < buf.getNumSamples(); ++i)
            pk = std::max(pk, double(std::abs(buf.getSample(ch, i))));
        return pk;
    }
};

static juce::MidiBuffer note(int n, int vel = 110, int offset = 0) {
    juce::MidiBuffer m;
    m.addEvent(juce::MidiMessage::noteOn(1, n, juce::uint8(vel)), offset);
    return m;
}

int main() {
    juce::ScopedJuceInitialiser_GUI juceInit;
    OpenDrumsProcessor proc;
    proc.setRateAndBufferSizeDetails(48000.0, 512);
    proc.prepareToPlay(48000.0, 512);

    const int numParams = proc.getParameters().size();
    std::printf("parametros APVTS: %d (TRIM %s)\n", numParams,
                kTrimEnabled ? "ligado/18 knobs" : "desligado/17 knobs");
    CHECK(numParams > 550 && numParams < 620, "contagem de parametros ~579");
    CHECK(proc.apvts.getParameter("strip_kick_send_rev") != nullptr, "send Rev existe");
    CHECK(proc.apvts.getParameter("strip_kick_send_comp") != nullptr, "send Comp existe");
    CHECK(proc.apvts.getParameter("strip_kick_solo") != nullptr, "SOLO existe");
    CHECK(proc.apvts.getParameter("strip_kick_mute") != nullptr, "MUTE existe");
    CHECK(proc.apvts.getParameter("strip_kick_trim_db") != nullptr, "TRIM existe");
    CHECK(proc.apvts.getParameter("strip_overhead_fader_db") != nullptr, "bus Overhead existe");
    CHECK(proc.apvts.getParameter("strip_room_fader_db") != nullptr, "bus Room existe");
    CHECK(proc.apvts.getParameter("load_all_ram") != nullptr,
          "Settings load_all_ram existe");
    CHECK(proc.apvts.getRawParameterValue("load_all_ram")->load() < 0.5f,
          "padrao e streaming (load_all_ram desligado)");
    CHECK(proc.getLatencySamples() == 0, "latencia 0 sem humanize timing");

    // Sem kit: silêncio, sem crash.
    Render r;
    r.run(proc, note(36));
    CHECK(r.peak == 0.0, "sem kit = silencio");

    // Carrega pack sintético e toca kick+snare+hat.
    auto errors = proc.loadKitSync(OD_SYNTHETIC_KIT);
    for (auto& e : errors) std::printf("erro de carga: %s\n", e.c_str());
    CHECK(errors.empty(), "pack sintetico carrega");
    r.run(proc, juce::MidiBuffer{}, 1); // consome o pendente
    {
        const auto info = proc.streamingInfo();
        std::printf("streaming: residente %.2f MB de %.2f MB, %d stems\n",
                    info.residentMB, info.fullMB, info.streamedStems);
        CHECK(info.kitLoaded && !info.loadAllRam && info.streamedStems > 0,
              "kit carrega em streaming por padrao");
        CHECK(info.residentMB < info.fullMB,
              "preload residente menor que o total em RAM");
        CHECK(proc.kitStatus().contains("streaming"),
              "status nomeia o modo streaming");
    }
    juce::MidiBuffer groove;
    groove.addEvent(juce::MidiMessage::noteOn(1, 36, juce::uint8(120)), 0);
    groove.addEvent(juce::MidiMessage::noteOn(1, 38, juce::uint8(110)), 0);
    groove.addEvent(juce::MidiMessage::noteOn(1, 42, juce::uint8(90)), 128);
    r.run(proc, groove, 40);
    std::printf("groove: pico %.3f rms %.4f vozes %d\n", r.peak, r.rms, proc.activeVoices());
    CHECK(r.peak > 0.05, "kit sintetico soa");
    CHECK(r.peak < 2.0, "sem explosao de nivel");

    // MUTE do kick silencia o kick (snare continua). Return de
    // reverb mutado: a cauda do groove anterior não é vazamento do
    // mute (send nasce aberto desde a correção v0.1.6).
    setParam(proc, "rev_mute", 1.0f);
    setParam(proc, "strip_kick_mute", 1.0f);
    setParam(proc, "strip_snare_mute", 1.0f);
    setParam(proc, "strip_hihat_mute", 1.0f);
    setParam(proc, "strip_overhead_mute", 1.0f);
    setParam(proc, "strip_room_mute", 1.0f);
    r.run(proc, juce::MidiBuffer{}, 10); // assenta a rampa anti-clique do mute
    r.run(proc, groove, 40);
    CHECK(r.peak < 0.001, "MUTE em tudo = silencio");
    setParam(proc, "strip_kick_mute", 0.0f);
    setParam(proc, "strip_snare_mute", 0.0f);
    setParam(proc, "strip_hihat_mute", 0.0f);
    setParam(proc, "strip_overhead_mute", 0.0f);
    setParam(proc, "strip_room_mute", 0.0f);

    // SOLO do snare: kick sozinho não soa.
    setParam(proc, "strip_snare_solo", 1.0f);
    r.run(proc, note(36), 40);
    CHECK(r.peak < 0.001, "SOLO alheio silencia kick");
    r.run(proc, note(38), 40);
    CHECK(r.peak > 0.02, "SOLO deixa o snare soar");
    setParam(proc, "strip_snare_solo", 0.0f);
    setParam(proc, "rev_mute", 0.0f);

    // Send Rev: com send alto e return alto, cauda > sem send.
    setParam(proc, "strip_snare_send_rev", 1.0f);
    setParam(proc, "rev_return_db", 0.0f);
    r.runTail(proc, note(38), 120); // cauda da Sala Grande
    const double withRev = r.rms;
    setParam(proc, "strip_snare_send_rev", 0.0f);
    r.runTail(proc, note(38), 120);
    std::printf("reverb: rms com send %.5f sem send %.5f\n", withRev, r.rms);
    CHECK(withRev > r.rms * 1.2, "send Rev alimenta a convolucao");

    // Seco = bypass: send alto não gera cauda de reverb.
    setParam(proc, "strip_snare_send_rev", 1.0f);
    setParam(proc, "rev_room", 0.0f); // seco
    // troca de sala é via timer (mensagem); aqui força espera curta
    juce::MessageManager::getInstance()->runDispatchLoopUntil(350);
    r.runTail(proc, note(38), 120);
    std::printf("seco: rms %.5f (com sala era %.5f)\n", r.rms, withRev);
    CHECK(r.rms < withRev, "Seco corta o reverb");
    setParam(proc, "rev_room", 5.0f); // sala-grande
    juce::MessageManager::getInstance()->runDispatchLoopUntil(350);
    setParam(proc, "strip_snare_send_rev", 0.0f);

    // Send Comp (paralelo): return alto aumenta o nível.
    setParam(proc, "strip_kick_send_comp", 1.0f);
    setParam(proc, "par_return_db", 0.0f);
    r.run(proc, note(36, 120), 40);
    const double withPar = r.rms;
    setParam(proc, "strip_kick_send_comp", 0.0f);
    r.run(proc, note(36, 120), 40);
    std::printf("paralelo: rms com send %.5f sem %.5f\n", withPar, r.rms);
    CHECK(withPar > r.rms, "send Comp alimenta o bus paralelo");

    // TRIM: +12 dB no kick aumenta o pico (se a variante estiver ligada).
    r.run(proc, note(36, 100), 40);
    const double basePeak = r.peak;
    setParam(proc, "strip_kick_trim_db", 12.0f);
    r.run(proc, note(36, 100), 40);
    std::printf("trim: pico base %.3f com +12dB %.3f\n", basePeak, r.peak);
    if (kTrimEnabled) CHECK(r.peak > basePeak * 1.5, "TRIM ligado afeta o DSP");
    else CHECK(std::abs(r.peak - basePeak) < basePeak * 0.3, "TRIM desligado e dormente");
    setParam(proc, "strip_kick_trim_db", 0.0f);

    // Rota: kick só p/ par 1 (canais 2/3), fora do master.
    // (Return de reverb mutado p/ isolar a rota do seco.)
    setParam(proc, "rev_mute", 1.0f);
    setParam(proc, "strip_kick_route_mask", float(1 << 2)); // par 1
    setParam(proc, "strip_overhead_mute", 1.0f);
    setParam(proc, "strip_room_mute", 1.0f);
    r.run(proc, note(36, 120), 10);
    std::printf("rota: master %.4f aux2/3 %.4f\n", r.channelPeak(0), r.channelPeak(2));
    CHECK(r.channelPeak(2) > 0.01, "rota p/ par auxiliar chega");
    CHECK(r.channelPeak(0) < 0.001, "fora do master nao vaza p/ master");
    setParam(proc, "strip_kick_route_mask", 1.0f);
    setParam(proc, "strip_overhead_mute", 0.0f);
    setParam(proc, "strip_room_mute", 0.0f);
    setParam(proc, "rev_mute", 0.0f);

    // Preset JSON: captura, muda, reaplica, confere.
    setParam(proc, "strip_kick_fader_db", -7.5f);
    setParam(proc, "rev_return_db", -14.0f);
    PresetData preset = proc.captureCurrentPreset("Teste");
    const std::string json = presetToJson(preset);
    PresetData back;
    std::string err;
    CHECK(presetFromJson(json, back, err), "preset JSON parseia");
    CHECK(back.kitId == preset.kitId && !back.kitId.empty(), "preset guarda kit");
    CHECK(back.slotPieces.count("kick") == 1, "preset guarda pecas por slot");
    setParam(proc, "strip_kick_fader_db", 0.0f);
    setParam(proc, "rev_return_db", -8.0f);
    auto ignored = proc.applyPreset(back);
    CHECK(ignored.empty(), "preset reaplica sem IDs ignorados");
    CHECK(std::abs(proc.apvts.getRawParameterValue("strip_kick_fader_db")->load() + 7.5f) < 0.01f,
          "preset restaura fader");
    CHECK(std::abs(proc.apvts.getRawParameterValue("rev_return_db")->load() + 14.0f) < 0.01f,
          "preset restaura reverb mix");
    // Migração: ID desconhecido é ignorado, não quebra.
    back.params["parametro_do_futuro"] = 3.0;
    ignored = proc.applyPreset(back);
    CHECK(ignored.size() == 1, "ID desconhecido reportado e ignorado");

    // Estado do host (get/setStateInformation) roundtrip.
    juce::MemoryBlock state;
    proc.getStateInformation(state);
    setParam(proc, "master_fader_db", -20.0f);
    proc.setStateInformation(state.getData(), int(state.getSize()));
    CHECK(std::abs(proc.apvts.getRawParameterValue("master_fader_db")->load()) < 0.01f,
          "estado do host restaura parametros");
    juce::MessageManager::getInstance()->runDispatchLoopUntil(800); // carga assincrona
    r.run(proc, note(36, 120), 40);
    CHECK(r.peak > 0.02, "kit recarrega pelo estado e soa");

    // Troca de Rig com cauda: dispara crash longo, troca o kit no meio,
    // render continua sem crash e o novo kit responde.
    r.run(proc, note(49, 120), 5);
    errors = proc.loadKitSync(OD_SYNTHETIC_KIT);
    CHECK(errors.empty(), "troca de Rig carrega");
    r.run(proc, juce::MidiBuffer{}, 40);
    CHECK(r.peak > 0.0, "cauda do Rig antigo continua soando");
    r.run(proc, note(38, 120), 40);
    CHECK(r.peak > 0.02, "Rig novo responde apos troca");

    // Settings load_all_ram: ligar recarrega tudo em RAM; desligar volta
    // ao streaming. Preset/estado guardam a opcao como parametro APVTS.
    setParam(proc, "load_all_ram", 1.0f);
    errors = proc.loadKitSync(OD_SYNTHETIC_KIT);
    CHECK(errors.empty(), "recarga em RAM completa ok");
    r.run(proc, note(36, 120), 5); // consome o pendente
    {
        const auto info = proc.streamingInfo();
        CHECK(info.loadAllRam && info.streamedStems == 0 &&
                  std::abs(info.residentMB - info.fullMB) < 0.01,
              "load_all_ram: tudo residente");
        PresetData ramPreset = proc.captureCurrentPreset("RAM");
        CHECK(ramPreset.params.count("load_all_ram") == 1 &&
                  ramPreset.params["load_all_ram"] > 0.5,
              "preset guarda load_all_ram");
    }
    setParam(proc, "load_all_ram", 0.0f);
    errors = proc.loadKitSync(OD_SYNTHETIC_KIT);
    CHECK(errors.empty(), "volta p/ streaming ok");
    r.run(proc, note(36, 120), 5);
    CHECK(!proc.streamingInfo().loadAllRam &&
              proc.streamingInfo().streamedStems > 0,
          "desligar load_all_ram volta ao streaming");

    // Humanize timing ligado declara latência (via timer).
    setParam(proc, "humanize_timing", 0.5f);
    setParam(proc, "humanize_timing_on", 1.0f);
    juce::MessageManager::getInstance()->runDispatchLoopUntil(350);
    std::printf("latencia com humanize timing: %d amostras\n", proc.getLatencySamples());
    CHECK(proc.getLatencySamples() == int(0.012 * 48000), "latencia declarada 12ms");
    setParam(proc, "humanize_timing_on", 0.0f);


    // ---- kit importado (SFZ): preset guarda id+hash; ausente/divergente
    // avisa e cai p/ o fallback sem quebrar (decisão 28/12/2026) ----
    CHECK(sha256Hex(std::string("abc")) ==
          "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
          "sha256 vetor conhecido");
    namespace fs = std::filesystem;
    const fs::path tmp = fs::temp_directory_path() / "opendrums-test-imported";
    std::error_code ec;
    fs::remove_all(tmp, ec);
    const fs::path libDir = tmp / "biblioteca";
    const fs::path importedDir = libDir / "meu-kit";
    fs::create_directories(libDir);
    fs::copy(OD_SYNTHETIC_KIT, importedDir, fs::copy_options::recursive);
    auto rewriteManifest = [](const fs::path& dir) {
        std::vector<std::string> rels;
        for (auto& e : fs::recursive_directory_iterator(dir))
            if (e.is_regular_file() && e.path().filename() != "manifest.sha256")
                rels.push_back(fs::relative(e.path(), dir).generic_string());
        std::sort(rels.begin(), rels.end());
        std::ofstream out(dir / "manifest.sha256");
        for (const auto& rel : rels) {
            std::ifstream in(dir / rel, std::ios::binary);
            std::vector<std::uint8_t> bytes((std::istreambuf_iterator<char>(in)),
                                            std::istreambuf_iterator<char>());
            out << sha256Hex(bytes) << "  " << rel << "\n";
        }
    };
    {   // vira "kit importado": id/nome próprios + mic_layout imported
        std::ifstream in(importedDir / "kit.json");
        std::string text((std::istreambuf_iterator<char>(in)),
                         std::istreambuf_iterator<char>());
        auto swap = [&](const std::string& from, const std::string& to) {
            const auto pos = text.find(from);
            if (pos != std::string::npos) text.replace(pos, from.size(), to);
        };
        swap("\"synthetic-test-kit\"", "\"meu-kit-importado\"");
        swap("Kit sintetico de teste (nao e kit real)", "Meu Kit Importado");
        swap("\"schemaVersion\": 1,", "\"schemaVersion\": 1, \"mic_layout\": \"imported\",");
        std::ofstream out(importedDir / "kit.json");
        out << text;
    }
    rewriteManifest(importedDir);
    const PackIdentity ident = readPackIdentity(importedDir.string());
    CHECK(ident.valid && ident.imported && ident.id == "meu-kit-importado",
          "identidade do pack importado");
    CHECK(ident.hash.size() == 64, "hash do pack calculado");
    {   // sem manifesto, hash de conteúdo == hash do manifesto íntegro
        fs::rename(importedDir / "manifest.sha256", tmp / "manifest.bak");
        CHECK(computePackHash(importedDir.string()) == ident.hash,
              "hash sem manifesto confere");
        fs::rename(tmp / "manifest.bak", importedDir / "manifest.sha256");
    }

    proc.setImportedLibraryDirs({libDir.string()});
    proc.setFallbackKit(OD_SYNTHETIC_KIT); // papel do Studio Kit no teste

    // Presente: carrega, captura preset com id+hash+imported, JSON roundtrip.
    errors = proc.loadKitSync(importedDir.string());
    CHECK(errors.empty(), "kit importado carrega");
    r.run(proc, note(36, 120), 5); // consome o pendente
    CHECK(proc.currentKitId() == "meu-kit-importado", "importado ativo");
    PresetData impPreset = proc.captureCurrentPreset("Com importado");
    CHECK(impPreset.kitImported && impPreset.kitHash == ident.hash &&
          impPreset.kitName == "Meu Kit Importado",
          "preset guarda id+hash+nome do importado");
    const std::string impJson = presetToJson(impPreset);
    PresetData impBack;
    CHECK(presetFromJson(impJson, impBack, err) && impBack.kitImported &&
          impBack.kitHash == ident.hash, "JSON do preset guarda hash/imported");
    // Preset antigo (sem hash/imported) continua abrindo.
    PresetData oldPreset;
    CHECK(presetFromJson("{\"schemaVersion\":1,\"name\":\"velho\","
                         "\"kit\":{\"id\":\"x\",\"path\":\"/nada\"},\"params\":{}}",
                         oldPreset, err) && !oldPreset.kitImported &&
          oldPreset.kitHash.empty(), "preset antigo sem hash abre");

    // Ausente: caminho de outra máquina + biblioteca vazia => aviso +
    // fallback tocando + parâmetros aplicados (projeto não quebra).
    proc.setImportedLibraryDirs({(tmp / "vazia").string()});
    PresetData absent = impBack;
    absent.kitPath = "/outra/maquina/meu-kit";
    absent.slotPieces = {{"kick", "peca-que-so-existe-no-importado"}};
    setParam(proc, "strip_kick_fader_db", -3.0f);
    absent.params["strip_kick_fader_db"] = -9.0;
    proc.applyPreset(absent, true);
    r.run(proc, note(36, 120), 20);
    std::printf("ausente: aviso=%s kit=%s pico=%.3f\n",
                proc.lastKitWarning().c_str(), proc.currentKitId().c_str(), r.peak);
    CHECK(proc.lastKitWarning().find("kit importado ausente") != std::string::npos,
          "aviso kit importado ausente");
    CHECK(proc.kitStatus().contains("kit importado ausente"),
          "status carrega o aviso apos fallback");
    CHECK(proc.currentKitId() == "synthetic-test-kit", "fallback ativo");
    CHECK(r.peak > 0.02, "fallback soa");
    CHECK(std::abs(proc.apvts.getRawParameterValue("strip_kick_fader_db")->load() + 9.0f) < 0.01f,
          "parametros aplicados mesmo sem o kit");

    // Biblioteca resolve por id+hash mesmo com caminho salvo errado.
    proc.setImportedLibraryDirs({libDir.string()});
    PresetData viaLib = impBack;
    viaLib.kitPath = "/outra/maquina/meu-kit";
    proc.applyPreset(viaLib, true);
    // Caudas de trocas anteriores podem ocupar os slots: timer coleta o
    // lixo e o pendente entra nos blocos seguintes.
    for (int i = 0; i < 10 && proc.currentKitId() != "meu-kit-importado"; ++i) {
        juce::MessageManager::getInstance()->runDispatchLoopUntil(200);
        r.run(proc, note(36, 120), 20);
    }
    CHECK(proc.currentKitId() == "meu-kit-importado", "biblioteca acha por id+hash");
    CHECK(proc.lastKitWarning().empty(), "sem aviso quando acha na biblioteca");

    // Hash divergente: mesmo id, pack mudado (manifesto regenerado) =>
    // não carrega em silêncio; aviso + fallback.
    { std::ofstream touch(importedDir / "NOTICE.txt", std::ios::app); touch << "mudou\n"; }
    rewriteManifest(importedDir);
    CHECK(readPackIdentity(importedDir.string()).hash != ident.hash,
          "hash muda quando o pack muda");
    proc.applyPreset(impBack, true);
    for (int i = 0; i < 10 && proc.currentKitId() != "synthetic-test-kit"; ++i) {
        juce::MessageManager::getInstance()->runDispatchLoopUntil(200);
        r.run(proc, note(36, 120), 20);
    }
    std::printf("divergente: aviso=%s kit=%s\n",
                proc.lastKitWarning().c_str(), proc.currentKitId().c_str());
    CHECK(proc.lastKitWarning().find("divergente") != std::string::npos,
          "aviso de hash divergente");
    CHECK(proc.currentKitId() == "synthetic-test-kit",
          "divergente nao carrega; fallback ativo");

    // Estado da DAW guarda a referência desejada (importado), não o
    // fallback: restaurando o pack, o mesmo estado volta ao importado.
    juce::MemoryBlock impState;
    proc.getStateInformation(impState);
    {   // desfaz a mudança => hash volta ao do preset/estado
        std::ifstream in(importedDir / "NOTICE.txt");
        std::string text((std::istreambuf_iterator<char>(in)),
                         std::istreambuf_iterator<char>());
        const auto pos = text.rfind("mudou\n");
        if (pos != std::string::npos) text.erase(pos);
        std::ofstream out(importedDir / "NOTICE.txt");
        out << text;
    }
    rewriteManifest(importedDir);
    CHECK(readPackIdentity(importedDir.string()).hash == ident.hash,
          "hash restaurado");
    auto waitKit = [&](const char* id) {
        // Carga assíncrona + caudas: espera em tempo de parede, renderizando.
        for (int i = 0; i < 100 && proc.currentKitId() != id; ++i) {
            juce::MessageManager::getInstance()->runDispatchLoopUntil(100);
            r.run(proc, juce::MidiBuffer{}, 10);
        }
    };
    proc.setStateInformation(impState.getData(), int(impState.getSize()));
    waitKit("meu-kit-importado");
    r.run(proc, note(36, 120), 5);
    CHECK(proc.currentKitId() == "meu-kit-importado",
          "estado da DAW restaura importado (nao o fallback)");
    CHECK(proc.lastKitWarning().empty(), "sem aviso apos restaurar");

    // Estado com kit sumido da biblioteca: aviso + fallback, sem crash.
    fs::rename(importedDir, tmp / "meu-kit-escondido");
    proc.setStateInformation(impState.getData(), int(impState.getSize()));
    waitKit("synthetic-test-kit");
    r.run(proc, note(36, 120), 20);
    CHECK(proc.lastKitWarning().find("kit importado ausente") != std::string::npos,
          "estado sem kit avisa ausente");
    CHECK(proc.currentKitId() == "synthetic-test-kit" && r.peak > 0.02,
          "estado sem kit cai p/ fallback e soa");
    fs::rename(tmp / "meu-kit-escondido", importedDir);
    fs::remove_all(tmp, ec);

    // Ligacao no construtor (integracao final): biblioteca e fallback
    // Studio ja configurados antes de qualquer editor/setState, via env
    // (OPENDRUMS_IMPORTED_KITS_DIR / OPENDRUMS_STUDIO_KIT_DIR).
    setenv("OPENDRUMS_IMPORTED_KITS_DIR", "/tmp/od-biblioteca-teste", 1);
    setenv("OPENDRUMS_STUDIO_KIT_DIR", OD_SYNTHETIC_KIT, 1);
    {
        OpenDrumsProcessor wired;
        CHECK(wired.importedLibraryDirs().size() == 1 &&
                  wired.importedLibraryDirs()[0] == "/tmp/od-biblioteca-teste",
              "construtor liga biblioteca de importados (env)");
        CHECK(fs::weakly_canonical(wired.fallbackKitPath()) ==
                  fs::weakly_canonical(OD_SYNTHETIC_KIT),
              "construtor liga fallback Studio (env, com kit.json)");
    }
    setenv("OPENDRUMS_STUDIO_KIT_DIR", "/tmp/od-sem-kit-json", 1);
    {
        OpenDrumsProcessor unwired;
        CHECK(unwired.fallbackKitPath().empty() ||
                  unwired.fallbackKitPath() != "/tmp/od-sem-kit-json",
              "fallback nao aponta p/ pasta sem kit.json");
    }
    unsetenv("OPENDRUMS_IMPORTED_KITS_DIR");
    unsetenv("OPENDRUMS_STUDIO_KIT_DIR");


    // ---------- presets de fabrica: tradutor + loudness + sync ----------
    {
        namespace fs2 = std::filesystem;
        auto readFile = [](const fs2::path& p) {
            std::ifstream in(p);
            return std::string((std::istreambuf_iterator<char>(in)),
                               std::istreambuf_iterator<char>());
        };
        const fs2::path presetsDir = OPENDRUMS_PRESETS_DIR_TEST;
        CHECK(factoryPresetCatalog().size() == 74,
              "catalogo tem 74 presets de fabrica");
        int translated = 0, unknownParams = 0;
        for (const auto& entry : factoryPresetCatalog()) {
            const auto text = readFile(presetsDir / entry.file);
            CHECK(!text.empty(), "arquivo do preset de fabrica existe");
            const auto tr = translateFactoryPreset(text, entry.demoLufs);
            if (tr.ok) ++translated;
            CHECK(tr.loudnessTrimDb <= 0.0,
                  "trim de loudness nunca amplifica (gate preservado)");
            for (const auto& [id, value] : tr.preset.params)
                if (proc.apvts.getParameter(id) == nullptr) ++unknownParams;
        }
        CHECK(translated == 74, "74/74 presets traduzem");
        CHECK(unknownParams == 0,
              "tradutor so gera parametros APVTS reais");

        const auto studio = translateFactoryPreset(
            readFile(presetsDir / "studio/01-natural.json"), -30.3);
        auto param = [&](const FactoryPresetTranslation& tr,
                         const char* id) {
            auto it = tr.preset.params.find(id);
            return it == tr.preset.params.end() ? -999.0 : it->second;
        };
        CHECK(studio.ok && studio.preset.kitId == "studio", "studio natural traduz");
        CHECK(std::abs(param(studio, "slot_kick_gain_db") - 1.0) < 1e-9,
              "volumeDb -> slot gain");
        CHECK(std::abs(param(studio, "slot_kick_tune_st") + 0.2) < 1e-9,
              "tuneSemitones -> slot tune");
        CHECK(std::abs(param(studio, "slot_kick_mic_overhead_db") + 4.0) < 1e-9,
              "micGainDb overhead -> slot mic");
        CHECK(std::abs(param(studio, "strip_kick_fader_db") - 0.5) < 1e-9,
              "faderDb -> strip fader (soma com volumeDb, como no render)");
        CHECK(std::abs(param(studio, "strip_kick_eq_lf_gain") - 1.0) < 1e-9,
              "EQ LF -> strip eq");
        CHECK(std::abs(param(studio, "strip_kick_comp_threshold_db") + 20.0) < 1e-9,
              "comp threshold -> strip comp");
        CHECK(std::abs(param(studio, "strip_overhead_fader_db") + 4.0) < 1e-9,
              "bus overhead -> strip overhead");
        CHECK(std::abs(param(studio, "strip_room_fader_db") + 10.0) < 1e-9,
              "bus room -> strip room");
        CHECK(param(studio, "rev_room") == 3, "sala estudio-principal -> rev_room 3");
        CHECK(std::abs(param(studio, "master_fader_db") + 5.0) < 1e-9,
              "master fader do preset");
        CHECK(std::abs(param(studio, "humanize_velocity") - 0.08) < 1e-9,
              "humanize velocityPct -> 0..1");
        CHECK(param(studio, "strip_tom2_mute") == 1 &&
                  param(studio, "slot_tom2_mic_close_db") == -36,
              "peca ausente: strip mutada e mics em -36");
        CHECK(std::abs(studio.loudnessTrimDb + 1.7) < 1e-9,
              "trim studio natural = -32 - (-30.3) = -1.7 dB");

        const auto arenaPunch = translateFactoryPreset(
            readFile(presetsDir / "arena/02-punch.json"), -34.1);
        CHECK(std::abs(param(arenaPunch, "master_fader_db") + 10.1) < 1e-9,
              "master ja inclui trim do portao (nao soma 2x)");
        CHECK(arenaPunch.loudnessTrimDb == 0.0,
              "preset abaixo do alvo nao e atenuado nem amplificado");

        const auto worship = translateFactoryPreset(
            readFile(presetsDir / "studio/06-worship.json"), -36.2);
        CHECK(worship.swaps.size() == 3,
              "worship: 3 pecas emprestadas viram swap");
        CHECK(param(worship, "rev_room") == 6, "worship sala igreja");
        CHECK(std::abs(param(worship, "rev_predelay_ms") - 25.0) < 1e-9,
              "pre-delay absoluto vira extra sobre a sala (55-30)");

        const auto perc = translateFactoryPreset(
            readFile(presetsDir / "percussao/01-natural.json"), -22.8);
        CHECK(perc.ok && std::abs(param(perc, "strip_kick_fader_db") - 1.5) < 1e-9,
              "percussao strip 1 (cajon) -> canal 0");
        CHECK(param(perc, "strip_overhead_fader_db") == -60,
              "percussao sem bus overhead -> fader -60");
        CHECK(std::abs(param(perc, "master_fader_db") + 7.0) < 1e-9,
              "percussao master com trim do portao incluido");
        CHECK(std::abs(perc.loudnessTrimDb + 9.2) < 1e-9,
              "trim percussao natural = -9.2 dB");

        // Loudness por kit (medianas do relatorio).
        CHECK(std::abs(loudnessTrimDbForKit("metal-kit-sem-bleed") + 4.3) < 1e-9,
              "trim de kit metal = -4.3 dB");
        CHECK(loudnessTrimDbForKit("jazz-kit") == 0.0,
              "jazz abaixo do alvo: trim 0 (sem amplificar)");
        CHECK(loudnessTrimDbForKit("kit-importado-qualquer") == 0.0,
              "kit sem medicao: trim 0");
        CHECK(proc.apvts.getParameter("loudness_balance_on") != nullptr &&
                  proc.apvts.getRawParameterValue("loudness_balance_on")
                          ->load() > 0.5f,
              "equilibrar volume entre kits existe e nasce ligado");

        // Sync puro: ppq -> tick do loop, seek/loop/pre-roll.
        CHECK(std::abs(grooveLoopTickFromPpq(8.0, 480, 480 * 16) - 3840) < 1e-9,
              "ppq 8 = meio do loop de 4 compassos");
        CHECK(std::abs(grooveLoopTickFromPpq(16.0, 480, 480 * 16)) < 1e-9,
              "ppq no fim do loop volta ao inicio");
        CHECK(std::abs(grooveLoopTickFromPpq(-1.0, 480, 480 * 16) -
                       (480 * 16 - 480)) < 1e-9,
              "ppq negativo (pre-roll) cai no loop certo");
        CHECK(grooveEventDue(10, 0, 20, 100) && !grooveEventDue(50, 0, 20, 100),
              "evento vence na janela do sample");
        CHECK(grooveEventDue(5, 95, 20, 100),
              "evento apos a volta do loop vence");

        // Aplicar preset de outro kit troca o kit (percussao, sync).
        setenv("OPENDRUMS_PRESETS_DIR", OPENDRUMS_PRESETS_DIR_TEST, 1);
        const auto applied = proc.applyFactoryPreset("percussao", 0, false,
                                                     true);
        for (const auto& w : applied.warnings)
            std::printf("aviso preset: %s\n", w.c_str());
        CHECK(applied.ok, "applyFactoryPreset percussao ok");
        for (int i = 0; i < 2000 && proc.currentKitId() != "percussao"; ++i) {
            juce::MessageManager::getInstance()->runDispatchLoopUntil(5);
            r.run(proc, juce::MidiBuffer{}, 5); // espera caudas liberarem
        }
        std::printf("preset percussao: status=%s kit=%s\n",
                    proc.kitStatus().toRawUTF8(),
                    proc.currentKitId().c_str());
        CHECK(proc.currentKitId() == "percussao",
              "preset de kit diferente trocou o kit");
        CHECK(std::abs(proc.loudnessTrimDb() + 9.2) < 1e-9,
              "trim do preset vigente apos aplicar");
        CHECK(std::abs(proc.apvts.getRawParameterValue("master_fader_db")
                           ->load() + 7.0f) < 0.01f,
              "parametros do preset aplicados no APVTS");

        // Loudness no audio: mesmo disparo, ligado atenua ~-9.2 dB.
        setParam(proc, "humanize_velocity", 0.0f);
        auto auditionPeak = [&] {
            proc.triggerAudition(0, 127);
            r.run(proc, juce::MidiBuffer{}, 60);
            const double peak = r.peak;
            r.run(proc, juce::MidiBuffer{}, 200); // cauda morre
            return peak;
        };
        const double peakBalanced = auditionPeak();
        setParam(proc, "loudness_balance_on", 0.0f);
        const double peakRaw = auditionPeak();
        setParam(proc, "loudness_balance_on", 1.0f);
        std::printf("loudness percussao: pico equilibrado %.4f, cru %.4f\n",
                    peakBalanced, peakRaw);
        CHECK(peakRaw > 0.01 && peakBalanced < peakRaw * 0.45,
              "equilibrar atenua o kit alto no audio (sem amplificar)");

        // Groove sincronizado com a DAW (playhead falso).
        struct FakePlayHead : juce::AudioPlayHead {
            double bpm = 60.0, ppq = 0.0;
            bool playing = true;
            juce::Optional<PositionInfo> getPosition() const override {
                PositionInfo info;
                info.setBpm(bpm);
                info.setPpqPosition(ppq);
                info.setIsPlaying(playing);
                info.setTimeSignature(TimeSignature{4, 4});
                return info;
            }
        } playHead;
        CHECK(proc.loadGrooveMidi(
                  std::string(OPENDRUMS_GROOVES_DIR) +
                      "/01-rock-estrada.mid",
                  112.0, 4),
              "groove carrega p/ teste de sync");
        proc.setPlayHead(&playHead);
        proc.setGroovePlaying(true);
        playHead.ppq = 8.0; // meio do loop de 4 compassos
        r.run(proc, juce::MidiBuffer{}, 1);
        CHECK(proc.grooveSyncedToDaw(), "groove sincronizado com a DAW");
        CHECK(std::abs(proc.grooveDawBpm() - 60.0) < 1e-9,
              "BPM da DAW manda no groove");
        CHECK(std::abs(proc.groovePosition01() - 0.5) < 0.01,
              "posicao do loop derivada do ppq (seek refletido)");
        playHead.ppq = 0.0; // seek p/ o inicio / volta do loop
        r.run(proc, juce::MidiBuffer{}, 1);
        CHECK(proc.groovePosition01() < 0.01,
              "seek da DAW refletido sem drift");
        playHead.playing = false; // DAW parada: transporte interno
        r.run(proc, juce::MidiBuffer{}, 1);
        CHECK(!proc.grooveSyncedToDaw(),
              "DAW parada volta ao transporte interno");
        proc.setGroovePlaying(false);
        proc.setPlayHead(nullptr);
        unsetenv("OPENDRUMS_PRESETS_DIR");
    }

    // ---- regressões v0.1.6 (teste do Gabriel no Windows/REAPER) ----
    {
        // (3) Sala muda o som sem preset: send Rev nasce aberto.
        OpenDrumsProcessor proc2;
        proc2.setRateAndBufferSizeDetails(48000.0, 512);
        proc2.prepareToPlay(48000.0, 512);
        CHECK(proc2.apvts.getRawParameterValue("strip_snare_send_rev")
                      ->load() > 0.2f,
              "send Rev da caixa nasce aberto (sala audivel sem preset)");
        CHECK(proc2.apvts.getRawParameterValue("strip_overhead_send_rev")
                      ->load() == 0.0f,
              "send Rev do bus Overhead nasce fechado");
        CHECK(proc2.loadKitSync(OD_SYNTHETIC_KIT).empty(),
              "sintetico carrega p/ teste de sala");
        r.run(proc2, juce::MidiBuffer{}, 1);
        setParam(proc2, "rev_room", 5.0f); // sala-grande
        juce::MessageManager::getInstance()->runDispatchLoopUntil(350);
        r.runTail(proc2, note(38), 120);
        const double roomTail = r.rms;
        setParam(proc2, "rev_room", 0.0f); // seco
        juce::MessageManager::getInstance()->runDispatchLoopUntil(350);
        r.runTail(proc2, note(38), 120);
        std::printf("sala padrao: cauda sala-grande %.5f seco %.5f\n",
                    roomTail, r.rms);
        CHECK(roomTail > r.rms * 1.2,
              "trocar de cenario muda o reverb sem tocar em send/preset");

        // (4)+(5) Dados embutidos: preset e groove sem pasta instalada.
        const auto embedded = od::embeddedDataRoot();
        CHECK(embedded != juce::File() &&
                  embedded.getChildFile("presets/studio/01-natural.json")
                      .existsAsFile(),
              "preset de fabrica embutido no binario");
        CHECK(embedded.getChildFile("grooves/biblioteca/index.json")
                  .existsAsFile() &&
                  embedded.getChildFile(
                              "grooves/humanizados/01-rock-estrada.mid")
                      .existsAsFile(),
              "grooves embutidos no binario (biblioteca + humanizados)");
        CHECK(proc2.loadGrooveMidi("/caminho/de/build/que/nao/existe/"
                                   "01-rock-estrada.mid", 112.0, 4),
              "groove com caminho de build cai p/ o .mid embutido");
        CHECK(!proc2.loadGrooveMidi("/nao/existe/groove-inventado.mid",
                                    112.0, 4),
              "groove inexistente falha nomeado (sem play mudo)");
        setenv("OPENDRUMS_PRESETS_DIR", "/nao/existe/presets", 1);
        const auto presetEmbedded =
            proc2.applyFactoryPreset("studio", 0, false, true);
        unsetenv("OPENDRUMS_PRESETS_DIR");
        CHECK(presetEmbedded.ok,
              "preset de fabrica aplica sem pasta de presets instalada");

        // (1)+(2) Pack real do Studio (se presente nesta máquina):
        // tom2 ausente no pack toca o vizinho; troca Frankensnare
        // muda o sample de verdade.
        namespace fs3 = std::filesystem;
        const fs3::path studioPack = OPENDRUMS_PACK_DIR;
        const fs3::path frankenPack =
            studioPack.parent_path() / "frankensnare";
        if (fs3::exists(studioPack / "kit.json")) {
            OpenDrumsProcessor proc3;
            proc3.setRateAndBufferSizeDetails(48000.0, 512);
            proc3.prepareToPlay(48000.0, 512);
            CHECK(proc3.loadKitSync(studioPack.string()).empty(),
                  "studio real carrega");
            r.run(proc3, juce::MidiBuffer{}, 1);
            r.run(proc3, note(48, 120), 60); // tom2 (nota GM)
            std::printf("tom2 studio (nota 48): pico %.4f\n", r.peak);
            CHECK(r.peak > 0.01,
                  "tom2 do Studio soa (fallback p/ tom vizinho)");
            const auto art = proc3.triggerAuditionArt(3, 120, {"hit"});
            CHECK(!art.empty(), "clique no tom2 do Studio dispara audição");
            r.run(proc3, juce::MidiBuffer{}, 60);
            CHECK(r.peak > 0.01, "audicao do tom2 do Studio soa");

            auto captureSnare = [&](OpenDrumsProcessor& p) {
                std::vector<float> out;
                juce::AudioBuffer<float> buf(16, 512);
                for (int b = 0; b < 40; ++b) {
                    buf.clear();
                    juce::MidiBuffer m = b == 0 ? note(38, 120)
                                                : juce::MidiBuffer{};
                    p.processBlock(buf, m);
                    for (int i = 0; i < 512; ++i)
                        out.push_back(buf.getSample(0, i));
                }
                return out;
            };
            if (fs3::exists(frankenPack / "kit.json")) {
                const auto before = captureSnare(proc3);
                const auto swapErrors = proc3.loadKitSync(
                    studioPack.string(), {},
                    {{"snare", frankenPack.string(), "maple-14x65"}});
                for (auto& e : swapErrors)
                    std::printf("erro troca: %s\n", e.c_str());
                CHECK(swapErrors.empty(), "troca Frankensnare carrega");
                r.run(proc3, juce::MidiBuffer{}, 1);
                CHECK(proc3.currentSlotPieces()["snare"] ==
                          "frankensnare:maple-14x65",
                      "slot da caixa aponta p/ a peca trocada");
                const auto after = captureSnare(proc3);
                double diff = 0.0, energy = 0.0;
                for (std::size_t i = 0; i < before.size(); ++i) {
                    diff += std::abs(before[i] - after[i]);
                    energy += std::abs(before[i]);
                }
                std::printf("troca caixa: diff %.2f energia %.2f\n",
                            diff, energy);
                CHECK(energy > 0.0 && diff > energy * 0.2,
                      "trocar a caixa muda o sample (nao e o mesmo)");
            }
        }
    }

    // ---- gates QA v0.1.7 ----
    {
        // Presets Vintage: crash/ride emprestados resolvem p/ ids
        // reais do pack Unruly (crash1/ride), nao "crash16-emprestado".
        const auto presetsDir = std::filesystem::path(
            OPENDRUMS_PRESETS_DIR_TEST);
        for (const char* f : {"01-natural", "02-punch",
                              "03-sala-grande-morta", "04-seco",
                              "05-lo-fi-73", "06-seul-1973"}) {
            std::ifstream in(presetsDir / "vintage" /
                             (std::string(f) + ".json"));
            std::string json((std::istreambuf_iterator<char>(in)),
                             std::istreambuf_iterator<char>());
            const auto tr = translateFactoryPreset(json, -33.0);
            bool crashOk = false, rideOk = false;
            for (const auto& sw : tr.swaps) {
                if (sw.slot == "crash1")
                    crashOk = sw.sourceKit == "unruly" &&
                              sw.pieceId == "crash1";
                if (sw.slot == "ride")
                    rideOk = sw.sourceKit == "unruly" &&
                             sw.pieceId == "ride";
            }
            CHECK(tr.ok && crashOk && rideOk,
                  "preset Vintage: swaps crash1/ride do Unruly");
            // Humanize do preset liga o timing junto.
            auto it = tr.preset.params.find("humanize_timing_on");
            auto itT = tr.preset.params.find("humanize_timing");
            CHECK(it != tr.preset.params.end() &&
                      itT != tr.preset.params.end() &&
                      (itT->second <= 0.0 || it->second == 1.0),
                  "preset: humanize timing ligado quando pedido");
        }
        // Balao de valor: ganho de EQ em dB com sinal.
        CHECK(mixerdetail::formatControlValue(
                  "strip_kick_eq_hf_gain", 3.5) == "+3,5 dB",
              "balao EQ gain mostra dB");
        CHECK(mixerdetail::formatControlValue(
                  "strip_kick_eq_lf_gain", -2.0) == "-2,0 dB",
              "balao EQ gain negativo em dB");
        // Groove 6/8 e 3/4: loop de 3 seminimas/compasso.
        OpenDrumsProcessor proc4;
        proc4.setRateAndBufferSizeDetails(48000.0, 512);
        proc4.prepareToPlay(48000.0, 512);
        CHECK(proc4.loadGrooveMidi(
                  std::string(OPENDRUMS_GROOVES_DIR) +
                      "/06-worship-balada-6-8.mid",
                  60.0, 2, 3.0),
              "groove 6/8 carrega");
        const double loop68 = proc4.grooveLoopTicks();
        CHECK(proc4.loadGrooveMidi(
                  std::string(OPENDRUMS_GROOVES_DIR) +
                      "/06-worship-balada-6-8.mid",
                  60.0, 2, 4.0),
              "groove recarrega");
        CHECK(loop68 > 0 && std::abs(loop68 * 4.0 / 3.0 -
                                     proc4.grooveLoopTicks()) < 1e-9,
              "loop 6/8 = 3/4 do loop 4/4 (sem silencio no fim)");
        // Swaps persistem no estado da DAW e voltam ao reabrir.
        namespace fs4 = std::filesystem;
        const fs4::path studioPack = OPENDRUMS_PACK_DIR;
        const fs4::path frankenPack =
            studioPack.parent_path() / "frankensnare";
        if (fs4::exists(studioPack / "kit.json") &&
            fs4::exists(frankenPack / "kit.json")) {
            CHECK(proc4.loadKitSync(
                      studioPack.string(), {},
                      {{"snare", frankenPack.string(), "maple-14x5"}})
                      .empty(),
                  "kit com swap carrega p/ teste de estado");
            r.run(proc4, juce::MidiBuffer{}, 2);
            juce::MemoryBlock state;
            proc4.getStateInformation(state);
            OpenDrumsProcessor proc5;
            proc5.setRateAndBufferSizeDetails(48000.0, 512);
            proc5.prepareToPlay(48000.0, 512);
            proc5.setStateInformation(state.getData(),
                                      int(state.getSize()));
            const auto swaps = proc5.currentSwaps();
            CHECK(swaps.size() == 1 && swaps[0].slot == "snare" &&
                      swaps[0].pieceId == "maple-14x5",
                  "swap persiste no estado e volta ao reabrir");
            for (int i = 0; i < 1500 &&
                            proc5.currentSlotPieces().count("snare") == 0;
                 ++i) {
                juce::MessageManager::getInstance()
                    ->runDispatchLoopUntil(20);
                r.run(proc5, juce::MidiBuffer{}, 5);
            }
            std::printf("restore swap: kit=%s status=%s aviso=%s snare=%s\n",
                        proc5.currentKitId().c_str(),
                        proc5.kitStatus().toRawUTF8(),
                        proc5.lastKitWarning().c_str(),
                        proc5.currentSlotPieces().count("snare")
                            ? proc5.currentSlotPieces()["snare"].c_str()
                            : "(sem slot)");
            CHECK(proc5.currentSlotPieces()["snare"] ==
                      "frankensnare:maple-14x5",
                  "kit restaurado toca com a peca trocada");
        }
    }

    std::printf("%d verificacoes, %d falhas\n", checks, failures);
    return failures == 0 ? 0 : 1;
}
