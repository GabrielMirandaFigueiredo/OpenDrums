#include "OpenDrumsEditor.h"
#include "KitScene.h"
#include "GrooveLibrary.h"
#include "SfzImport.h"
#include "RealSfzImportService.h"
#include "StateHistory.h"
#include "KitDownload.h"
#include <cstdlib>
#include <cmath>
#include <juce_audio_formats/juce_audio_formats.h>

// Selftest da tela Kit real (Tito): cliques por alfa/zona, trocas de
// kit/sala/peça, placeholder cruzado, animação e arquivos de audição.
// Sai com código != 0 se algo falhar. Não abre dispositivo de áudio.
static int selftestKit()
{
    int fails = 0;
    auto check = [&](bool ok, const juce::String& name)
    {
        std::cout << (ok ? "PASS " : "FAIL ") << name << "\n";
        if (! ok) ++fails;
    };
    od::OpenDrumsEditor editor;
    editor.setSize(1280, 720);
    editor.setAuditionEnabled(false);
    auto& scene = editor.kitScene();
    auto& st = editor.state();

    auto hit = [&](float fx, float fy) { return scene.hitTestCanvas(fx, fy); };
    check(hit(0.372f, 0.750f).piece == 1 && hit(0.372f, 0.750f).zone == 0,
          "clique centro da caixa -> snare/centro");
    check(hit(0.372f + 0.92f * 0.0555f, 0.750f).piece == 1
              && hit(0.372f + 0.92f * 0.0555f, 0.750f).zone == 2,
          "clique aro da caixa -> snare/aro (sidestick)");
    check(hit(0.690f, 0.542f).piece == 9 && hit(0.690f, 0.542f).zone == 0,
          "clique cupula do ride -> ride/bell");
    check(hit(0.336f - 0.90f * 0.0496f, 0.476f).piece == 7
              && hit(0.336f - 0.90f * 0.0496f, 0.476f).zone == 2,
          "clique borda do crash1 -> crash1/borda");
    check(hit(0.496f, 0.836f).piece == 0, "clique bumbo -> kick");
    check(hit(0.261f, 0.683f).piece == 6, "clique chimbal -> hihat");
    check(hit(0.500f, 0.250f).piece == -1, "clique plateia -> nada");
    check(hit(0.080f, 0.850f).piece == -1, "clique palco vazio -> nada");
    check(hit(0.372f, 0.690f).piece == -1,
          "clique acima da caixa (alfa zero) -> nada");

    // Troca de kit/sala e placeholder cruzado nomeado.
    editor.setKitRoom(9, od::defaultRoom);            // Vintage / Sala Grande
    check(scene.sceneName() == "kit-vintage.jpg" && ! scene.sceneIsPlaceholder(),
          "kit Vintage na Sala Grande troca a cena");
    editor.setKitRoom(0, 4);                          // Studio / Clube
    check(scene.sceneName() == "sala-clube.jpg" && ! scene.sceneIsPlaceholder(),
          "sala Clube com Studio troca o cenario");
    editor.setKitRoom(1, 4);                          // Arena / Clube
    check(scene.sceneIsPlaceholder(),
          "Arena x Clube sem render -> placeholder nomeado");
    editor.setKitRoom(0, od::defaultRoom);

    // Troca visível de peça por sprite + chimbal 20" expande hit-test.
    auto original = scene.spriteFor(1);
    st.snareVariant = 2;                              // Vintage
    editor.selectPiece(1);
    check(scene.spriteFor(1).getPixelAt(70, 80)
              != original.getPixelAt(70, 80),
          "troca da caixa muda o sprite visivel");
    st.snareVariant = 0;
    check(hit(0.261f - 0.065f, 0.683f).piece != 6,
          "fora do chimbal 14in nao acerta");
    st.hihat20 = true; editor.selectPiece(6);
    check(hit(0.261f - 0.065f, 0.683f).piece == 6,
          "chimbal 20in expande a area clicavel");
    st.hihat20 = false; editor.selectPiece(1);

    // Animação por transform: balanço/pulso vivos e depois zerados.
    scene.freezeHitAt(7, 112, 0.10);
    check(std::abs(scene.animValue(7, 0.10)) > 0.001,
          "crash balanca apos batida");
    check(scene.animValue(7, 1.30) == 0.0, "balanco termina");
    scene.freezeHitAt(1, 112, 0.045);
    check(scene.animValue(1, 0.045) > 0.005, "caixa pulsa apos batida");

    // Audição: arquivo real do pack por slot/zona (tom2 = fallback nomeado).
    juce::AudioFormatManager formats;
    formats.registerBasicFormats();
    for (int p = 0; p < od::numPieces; ++p)
        for (int z = 0; z < od::pieces[p].numZones; ++z)
        {
            auto f = od::auditionFileFor(p, z);
            if (p == 3) { check(f.isEmpty(), "tom2 sem sample (nomeado)"); continue; }
            auto path = juce::File(OPENDRUMS_PACK_DIR).getChildFile("audio")
                            .getChildFile(f);
            std::unique_ptr<juce::AudioFormatReader> reader(
                formats.createReaderFor(path));
            check(path.existsAsFile() && reader != nullptr
                      && reader->lengthInSamples > 0,
                  "sample decodifica: " + juce::String(od::pieces[p].slot)
                      + "/" + od::articulationFor(p, z));
        }
    std::cout << (fails == 0 ? "SELFTEST KIT: TODOS PASSARAM\n"
                             : "SELFTEST KIT: " + juce::String(fails) + " FALHAS\n");
    return fails;
}

// Selftest da biblioteca de grooves (Tito): contagens/árvore contra o
// index real, .mid de cada variante no disco, desenho parseável e
// fallback nomeado sem index.
static int selftestGrooves()
{
    int fails = 0;
    auto check = [&](bool ok, const juce::String& name)
    {
        std::cout << (ok ? "PASS " : "FAIL ") << name << "\n";
        if (! ok) ++fails;
    };
    auto data = od::loadGrooveLibrary();
    check(data.fromIndex, "index.json real carregado");
    juce::StringArray genres, families;
    std::map<juce::String, int> perGenre, perSection, perVariant;
    int midiMissing = 0, emptyPattern = 0, badLane = 0;
    for (auto& v : data.variants)
    {
        genres.addIfNotAlreadyThere(v.genre);
        families.addIfNotAlreadyThere(v.genre + "/" + v.family);
        ++perGenre[v.genre]; ++perSection[v.section];
        ++perVariant[v.variantLabel];
        if (! data.bibliotecaDir.getChildFile(v.midiRel).existsAsFile())
            ++midiMissing;
        auto dots = od::patternFor(v);
        if (dots.empty()) ++emptyPattern;
        for (auto& d : dots)
            if (d.lane < 0 || d.lane > 4 || d.x < 0.0f || d.x > 1.0f)
                ++badLane;
    }
    std::cout << "biblioteca: " << (int) data.variants.size()
              << " variantes, " << families.size() << " familias, "
              << genres.size() << " generos, " << perSection.size()
              << " secoes\n";
    check((int) data.variants.size() == families.size() * 24,
          "variantes = familias x 24 (8 secoes x 3)");
    bool genreEven = true, sectionEven = true;
    for (auto& [g, n] : perGenre)
        genreEven = genreEven && n * genres.size() == (int) data.variants.size();
    for (auto& [sec, n] : perSection)
        sectionEven = sectionEven
            && n * (int) perSection.size() == (int) data.variants.size();
    check(genreEven, "variantes iguais por genero");
    check(sectionEven && perSection.size() == od::numGrooveSections,
          "108 por secao (8 secoes)");
    check(perVariant.size() == 3, "variantes 01/02/03");
    check(midiMissing == 0, ".mid existe p/ toda variante (drag real)");
    check(emptyPattern == 0 && badLane == 0,
          "desenho do pattern parseavel em toda variante");
    auto fb = od::loadGrooveLibrary(juce::File("/nonexistent-opendrums"));
    check(! fb.fromIndex && (int) fb.variants.size() == 90
              && fb.note.contains("Fallback placeholder"),
          "sem index -> fallback placeholder nomeado (90)");
    check(! od::patternFor(fb.variants.front()).empty(),
          "fallback mantem desenho dos eventos reais");
    std::cout << (fails == 0 ? "SELFTEST GROOVES: TODOS PASSARAM\n"
                             : "SELFTEST GROOVES: " + juce::String(fails)
                                   + " FALHAS\n");
    return fails;
}

// Fixture sintético de teste/screenshot: kit SFZ gerado em /tmp com
// tons escritos aqui — nenhum sample de terceiros. É a única "seed" que
// resta, nomeada como fixture; produção usa RealSfzImportService.
static bool writeFixtureTone(juce::File file, double freq, double seconds)
{
    file.getParentDirectory().createDirectory();
    const int sr = 44100, frames = (int) (sr * seconds);
    juce::AudioBuffer<float> buffer(1, frames);
    for (int i = 0; i < frames; ++i)
        buffer.setSample(0, i, 0.5f * (float) std::exp(-i / (sr * 0.06))
            * (float) std::sin(2.0 * juce::MathConstants<double>::pi
                               * freq * i / sr));
    auto stream = std::make_unique<juce::FileOutputStream>(file);
    if (! stream->openedOk()) return false;
    std::unique_ptr<juce::OutputStream> base = std::move(stream);
    juce::WavAudioFormat wav;
    auto writer = wav.createWriterFor(base,
        juce::AudioFormatWriterOptions().withSampleRate(sr)
            .withNumChannels(1).withBitsPerSample(16));
    return writer != nullptr
        && writer->writeFromAudioSampleBuffer(buffer, 0, frames);
}
static juce::File makeSyntheticSfzFixture(juce::File dir)
{
    dir.createDirectory();
    bool ok = true;
    auto tone = [&](const char* name, double f, double s = 0.25) {
        ok = writeFixtureTone(dir.getChildFile(name), f, s) && ok; };
    tone("kick_soft.wav", 60); tone("kick_hard.wav", 55);
    tone("kick_oh_hard.wav", 55); tone("snare.wav", 220);
    tone("snare_overhead.wav", 220); tone("snare_rimshot.wav", 330);
    tone("hat_closed.wav", 8000, 0.08); tone("hat_open.wav", 7000, 0.6);
    tone("crash.wav", 5000, 0.8); tone("splash.wav", 6000);
    tone("china.wav", 4500); tone("cowbell.wav", 800);
    tone("tambourine.wav", 900); tone("clap1.wav", 440);
    tone("clap2.wav", 460); tone("shaker.wav", 6500, 0.15);
    auto sfz = dir.getChildFile("kit-sintetico.sfz");
    ok = sfz.replaceWithText(
        "<global> ampeg_attack=0.01\n"
        "<group> key=36\n"
        "<region> sample=kick_soft.wav lovel=1 hivel=80\n"
        "<region> sample=kick_hard.wav lovel=81 hivel=127\n"
        "<region> sample=kick_oh_hard.wav lovel=81 hivel=127\n"
        "<group> key=38\n"
        "<region> sample=snare.wav\n"
        "<region> sample=snare_overhead.wav\n"
        "<group> key=40\n<region> sample=snare_rimshot.wav\n"
        "<group> key=42\n<region> sample=hat_closed.wav\n"
        "<group> key=46\n<region> sample=hat_open.wav\n"
        "<group> key=49\n<region> sample=crash.wav\n"
        "<group> key=55\n<region> sample=splash.wav\n"
        "<group> key=52\n<region> sample=china.wav\n"
        "<group> key=56\n<region> sample=cowbell.wav\n"
        "<group> key=54\n<region> sample=tambourine.wav\n"
        "<group> key=60\n"
        "<region> sample=clap1.wav\n<region> sample=clap2.wav\n"
        "<group> key=61\n<region> sample=shaker.wav\n") && ok;
    return ok ? sfz : juce::File();
}
// Analyse/convert do serviço real são assíncronos (callback na message
// thread): bombeia o dispatch loop até concluir ou estourar o prazo.
static bool pumpUntil(std::function<bool()> done, int timeoutMs = 30000)
{
    const auto start = juce::Time::getMillisecondCounter();
    while (! done())
    {
        if ((int) (juce::Time::getMillisecondCounter() - start) > timeoutMs)
            return false;
        juce::MessageManager::getInstance()->runDispatchLoopUntil(20);
    }
    return true;
}

// Selftest da importacao SFZ (integracao final): servico REAL sobre o
// fixture sintetico em /tmp — analyse parseia de verdade, convert grava
// pack FLAC na biblioteca temporaria, assistente abre com o plano real
// e Meus kits lista/seleciona o pack convertido. Nenhum plano de
// exemplo, nenhum sample de terceiros.
static int selftestSfz()
{
    int fails = 0;
    auto check = [&](bool ok, const juce::String& name)
    {
        std::cout << (ok ? "PASS " : "FAIL ") << name << "\n";
        if (! ok) ++fails;
    };
    auto tmp = juce::File::getSpecialLocation(juce::File::tempDirectory)
                   .getChildFile("opendrums-sfz-selftest");
    tmp.deleteRecursively(); tmp.createDirectory();
    auto library = tmp.getChildFile("MeusKits");
    // Editor (servico real) resolve a biblioteca por esta env.
    setenv("OPENDRUMS_IMPORTED_KITS_DIR",
           library.getFullPathName().toRawUTF8(), 1);
    auto sfzFile = makeSyntheticSfzFixture(tmp.getChildFile("kit-sintetico"));
    check(sfzFile.existsAsFile(), "fixture SFZ sintetico gerado em /tmp");
    od::sfz::RealSfzImportService service(library);

    od::sfz::ImportPlan plan; juce::String analyseError = "x"; bool analysed = false;
    service.analyse(sfzFile,
        [&](od::sfz::ImportPlan p, juce::String e) {
            plan = std::move(p); analyseError = e; analysed = true; });
    check(pumpUntil([&] { return analysed; }) && analyseError.isEmpty(),
          "analyse real conclui sem erro");
    check(plan.pieces.size() == 8 && plan.totalArticulations() == 10
              && plan.totalLayers() == 11 && plan.totalTakes() == 11
              && plan.totalStems() == 13 && plan.regionCount == 16
              && plan.estimatedDiskBytes > 0 && plan.estimatedRamBytes > 0,
          "plano real: 8 pecas/10 articulacoes/11 camadas/11 takes/13 stems/16 regioes");
    auto stripOf = [&](const char* slot) {
        for (auto& p : plan.pieces) if (p.slot == slot) return p.strip;
        return -99; };
    check(stripOf("splash") == 10 && stripOf("china") == 11
              && stripOf("cowbell") == 12 && stripOf("tambourine") == 13,
          "plano real: splash/china/cowbell/tambourine nas strips 10-13 do motor");
    bool choicesOk = true;
    for (int i = 0; i < od::sfz::numSlotChoices; ++i)
        choicesOk = choicesOk && od::sfz::slotChoices[i].strip == i;
    check(choicesOk, "slotChoices na ordem das strips do motor (0-13)");
    auto groups = od::sfz::groupUnmapped(plan);
    check(groups.size() == 2 && groups[0].key == 60
              && groups[0].regionCount == 2 && groups[1].key == 61,
          "nao mapeadas reais agrupadas por tecla p/ passo 2");
    check(plan.ignoredSoundChanging.contains("ampeg_attack"),
          "opcode que muda o som reportado como ignorado");
    check(od::sfz::formatBytes(685617) == "670 KB"
              && od::sfz::formatBytes(54 * 1024) == "54,0 KB",
          "formatBytes arredonda >=100 e usa virgula decimal");
    check(od::sfz::missingRequiredFields("Kit", "", "").size() == 2
              && od::sfz::missingRequiredFields("Kit", "CC BY", "Autor").isEmpty(),
          "nome/licenca/atribuicao obrigatorios no passo 2");

    // Sem licenca/atribuicao o servico real recusa e nao grava nada.
    od::sfz::ImportRequest refused;
    refused.plan = plan; refused.name = "Kit Sintetico";
    juce::String refusedError;
    service.convert(refused, [](float, juce::String) {},
        [&](od::sfz::ImportedKitInfo, juce::String e) { refusedError = e; });
    check(refusedError.isNotEmpty() && service.listImported().empty(),
          "convert sem licenca/atribuicao recusado, biblioteca vazia");

    od::sfz::ImportRequest request;
    request.plan = plan; request.name = "Kit Sintetico SFZ";
    request.licence = "CC0 (fixture sintetico)";
    request.attribution = "Gerado em /tmp p/ teste";
    request.mappings.push_back({ 60, 60, 60, "tom1", "hit" });
    request.mappings.push_back({ 61, 61, 61, "", "hit" });
    od::sfz::ImportedKitInfo kit; juce::String convertError = "x";
    bool converted = false; float lastProgress = 0.0f;
    service.convert(request,
        [&](float f, juce::String) { lastProgress = f; },
        [&](od::sfz::ImportedKitInfo k, juce::String e) {
            kit = std::move(k); convertError = e; converted = true; });
    check(pumpUntil([&] { return converted; }) && convertError.isEmpty()
              && kit.name == "Kit Sintetico SFZ" && kit.diskBytes > 0
              && kit.packDir.getChildFile("kit.json").existsAsFile()
              && kit.packDir.getChildFile("LICENSE.txt").existsAsFile(),
          "conversao real grava pack (kit.json + LICENSE) na biblioteca");
    std::cout << "progresso final da conversao: " << lastProgress << "\n";
    auto listed = service.listImported();
    check(listed.size() == 1 && listed[0].id == kit.id
              && listed[0].packDir == kit.packDir,
          "kit convertido aparece na biblioteca (Meus kits)");
    juce::String removeError;
    check(! service.removeImported("nao-existe", removeError)
              && removeError.isNotEmpty(),
          "remover id desconhecido falha nomeado");

    // Assistente no editor (servico real): abre no passo 1 com o plano
    // real, passo 2 acessivel, Meus kits seleciona o pack convertido.
    od::OpenDrumsEditor editor;
    editor.setSize(1280, 720);
    editor.setAuditionEnabled(false);
    check(editor.importService().libraryDir() == library,
          "editor usa biblioteca da env (servico real, nao esqueleto)");
    editor.openImportWizardForFile(sfzFile);
    check(pumpUntil([&] { return editor.importWizard().isOpen(); })
              && editor.importWizard().currentStep() == 1,
          "assistente abre no passo 1 (analise real)");
    editor.importWizard().showStepForCapture(2);
    editor.importWizard().fillFieldsForCapture("Kit", "", "");
    check(editor.importWizard().currentStep() == 2,
          "passo 2 (mapeamento) acessivel p/ captura/teste");
    editor.importWizard().close();
    check(! editor.importWizard().isOpen(), "assistente fecha");
    editor.refreshImportedKits();
    editor.selectImportedKit(kit.id, kit.name);
    check(editor.state().importedKitId == kit.id,
          "kit importado real selecionavel no browser (Meus kits)");
    // Banner de aviso de kit (lastKitWarning do processor).
    editor.setKitWarning("kit importado ausente: \"X\" (x) — usando Studio Kit");
    check(editor.kitWarning().contains("ausente"), "banner de aviso de kit mostra");
    editor.setKitWarning({});
    check(editor.kitWarning().isEmpty(), "banner some sem aviso");

    check(service.removeImported(kit.id, removeError)
              && ! kit.packDir.exists() && service.listImported().empty(),
          "remover apaga o pack dentro da pasta da biblioteca");
    tmp.deleteRecursively();
    unsetenv("OPENDRUMS_IMPORTED_KITS_DIR");
    std::cout << (fails == 0 ? "SELFTEST SFZ: TODOS PASSARAM\n"
                             : "SELFTEST SFZ: " + juce::String(fails)
                                   + " FALHAS\n");
    return fails;
}



// Selftest das melhorias 28/12/2026 23:07 (Vera): desfazer/refazer
// com coalescência de arrasto, comparação A/B, catálogo/download de
// kits (mirror file:// em /tmp, cancelamento, zip-slip, placeholder)
// e guia de primeira abertura (prefs temporárias, não repete).
static bool writeZipFixture(juce::File zipFile,
                            std::vector<std::pair<juce::File, juce::String>> entries)
{
    zipFile.getParentDirectory().createDirectory();
    zipFile.deleteFile();
    juce::ZipFile::Builder builder;
    for (auto& [file, stored] : entries)
        builder.addFile(file, 0, stored);   // sem compressao (fixture)
    std::unique_ptr<juce::FileOutputStream> out(zipFile.createOutputStream());
    return out != nullptr && out->openedOk() && builder.writeToStream(*out, nullptr);
}
static int selftestMelhorias()
{
    int fails = 0;
    auto check = [&](bool ok, const juce::String& name)
    {
        std::cout << (ok ? "PASS " : "FAIL ") << name << "\n";
        if (! ok) ++fails;
    };
    namespace hist = od::history;
    namespace kitdl = od::kitdl;

    // --- historico puro: empilha, coalesce arrasto, undo/redo
    od::State base, cur = base;
    hist::UndoHistory history;
    cur.kit = 1;
    history.noteChanged(base, cur, "kit", {}, 1000);
    base = cur;
    for (float mix : { 0.40f, 0.50f, 0.60f })   // arrasto do knob
    {
        cur.reverbMix = mix;
        history.noteChanged(base, cur, "reverb", "reverbMix", 1100);
        base = cur;
    }
    check(history.undoDepth() == 2,
          "arrasto coalescido: 3 mudancas = 1 entrada (+ troca de kit)");
    od::State out;
    check(history.undo(cur, out) && out.kit == 1
              && std::abs(out.reverbMix - 0.35f) < 1e-6f,
          "undo do arrasto volta ao pre-arrasto (reverb 35%)");
    cur = out;
    check(history.undo(cur, out) && out.kit == 0, "undo da troca de kit");
    cur = out;
    check(history.redo(cur, out) && out.kit == 1, "redo da troca de kit");
    cur = out; cur.room = 4;
    history.noteChanged(base, cur, "sala", {}, 2000);
    check(! history.canRedo(), "mudanca nova limpa o refazer");
    od::State selA, selB = selA;
    selB.piece = 5; selB.uiScale = 1.25f; selB.groovePlaying = true;
    check(hist::statesEqual(selA, selB),
          "selecao/escala/transporte fora do historico");
    hist::applySnapshot(selB, selA);
    check(selB.piece == 5 && selB.uiScale == 1.25f && selB.groovePlaying,
          "aplicar snapshot preserva selecao/escala/transporte");

    // --- A/B puro
    od::State initial;
    hist::ABCompare ab(initial);
    od::State edited = initial; edited.kit = 6; edited.reverbMix = 0.8f;
    ab.storeActive(edited);
    check(ab.switchTo(1, edited, out) && out.kit == 0
              && ab.active() == 1 && ab.slotsDiffer(),
          "A/B: trocar guarda o A editado e aplica o B inicial");
    ab.copyActiveToOther(out);
    check(! ab.slotsDiffer(), "A/B: copiar ativo sobre o outro iguala");
    check(! ab.switchTo(1, out, out), "A/B: trocar p/ o slot ativo e no-op");

    // --- catalogo Bleed C
    check(kitdl::numCatalog == 14, "catalogo: 11 kits + percussao + 2 bibliotecas");
    const auto& studio = kitdl::catalog[0];
    check(kitdl::catalog[10].available,
          "Garage opcional separado no painel (decisao 29/12)");
    check(studio.includedNoBleed && studio.bleedVariant,
          "Studio incluso sem bleed, com bleed opt-in");
    bool bleedFlags = true;
    for (int i = 0; i < kitdl::numCatalog; ++i)
    {
        const auto& e = kitdl::catalog[i];
        const juce::String id = e.id;
        const bool expectBleed = id != "unruly" && id != "brushes"
            && id != "naked" && id != "percussao" && ! e.library;
        bleedFlags = bleedFlags && e.bleedVariant == expectBleed
            && e.sizeNoBleedMB > 0
            && (! e.bleedVariant || e.sizeBleedMB > e.sizeNoBleedMB);
    }
    check(bleedFlags,
          "bleed opt-in so onde a fonte tem stems; tamanhos medidos > 0");
    check(kitdl::archiveName(kitdl::catalog[6], false)
              == "opendrums-kit-metal-sem-bleed.zip"
          && kitdl::archiveName(kitdl::catalog[6], true)
              == "opendrums-kit-metal-com-bleed.zip"
          && kitdl::archiveName(kitdl::catalog[11], false)
              == "opendrums-kit-percussao.zip"
          && kitdl::packFolder(kitdl::catalog[6], true) == "metal-kit",
          "convencao de nomes zip/pasta do pack");
    check(kitdl::isPlaceholderBase(kitdl::kKitDownloadBaseUrlPlaceholder)
          && kitdl::validateBaseUrl(kitdl::kKitDownloadBaseUrlPlaceholder)
                 .contains("placeholder"),
          "URL base placeholder nomeada e recusada sem rede");
    check(kitdl::validateBaseUrl("https://example.com/kits").isEmpty()
          && kitdl::validateBaseUrl("http://example.com/kits").isNotEmpty()
          && kitdl::validateBaseUrl("http://127.0.0.1:8000/kits").isEmpty()
          && kitdl::validateBaseUrl("file:///tmp/kits").isEmpty(),
          "HTTPS ok; HTTP so localhost; file:// mirror local ok");

    // --- download real via mirror file:// em /tmp
    auto tmp = juce::File::getSpecialLocation(juce::File::tempDirectory)
                   .getChildFile("opendrums-kitdl-selftest");
    tmp.deleteRecursively(); tmp.createDirectory();
    auto mirror = tmp.getChildFile("mirror");
    auto packs = tmp.getChildFile("packs");
    auto src = tmp.getChildFile("src");
    src.createDirectory();
    auto kitJson = src.getChildFile("kit.json");
    kitJson.replaceWithText("{\"id\":\"arena\"}\n");
    auto dummy = src.getChildFile("kick.flac");
    dummy.replaceWithText("fixture-sem-audio-real");
    check(writeZipFixture(
              mirror.getChildFile("opendrums-kit-arena-sem-bleed.zip"),
              { { kitJson, "arena-kit-sem-bleed/kit.json" },
                { dummy, "arena-kit-sem-bleed/audio/kick.flac" } }),
          "fixture zip do kit gerado em /tmp");
    const auto mirrorBase = "file://" + mirror.getFullPathName();
    float lastFraction = -1.0f;
    auto result = kitdl::downloadOne(
        { 1, false }, mirrorBase, packs,
        [&](kitdl::Progress p) {
            if (p.bytesTotal > 0)
                lastFraction = (float) p.bytesDone / (float) p.bytesTotal;
        },
        [] { return false; });
    check(result.error.isEmpty()
              && packs.getChildFile("arena-kit-sem-bleed/kit.json")
                     .existsAsFile()
              && lastFraction > 0.99f,
          "download file:// instala pack (kit.json no destino, progresso 100%)");
    check(! packs.getChildFile(".downloads").getChildFile(
              "opendrums-kit-arena-sem-bleed.zip.part").exists(),
          ".part removido apos instalar");

    // formato B: kit.json na raiz do zip
    check(writeZipFixture(
              mirror.getChildFile("opendrums-kit-garage-sem-bleed.zip"),
              { { kitJson, "kit.json" }, { dummy, "audio/kick.flac" } }),
          "fixture zip formato raiz gerado");
    result = kitdl::downloadOne({ 10, false }, mirrorBase, packs,
                                nullptr, [] { return false; });
    check(result.error.isEmpty()
              && packs.getChildFile("garage-kit-sem-bleed/kit.json")
                     .existsAsFile(),
          "zip com kit.json na raiz instala na pasta esperada");

    // zip-slip recusado
    check(writeZipFixture(
              mirror.getChildFile("opendrums-kit-jazz-sem-bleed.zip"),
              { { kitJson, "jazz-kit-sem-bleed/kit.json" },
                { dummy, "../evil.txt" } }),
          "fixture zip-slip gerado");
    result = kitdl::downloadOne({ 4, false }, mirrorBase, packs,
                                nullptr, [] { return false; });
    check(result.error.contains("inseguro")
              && ! tmp.getChildFile("evil.txt").exists()
              && ! packs.getChildFile("jazz-kit-sem-bleed").exists(),
          "zip-slip recusado, nada fora do staging");

    // cancelamento no meio da copia
    auto big = src.getChildFile("big.bin");
    {
        std::unique_ptr<juce::FileOutputStream> out(big.createOutputStream());
        std::vector<char> zeros(1024 * 1024, 0);
        for (int i = 0; i < 16; ++i) out->write(zeros.data(), zeros.size());
    }
    check(writeZipFixture(
              mirror.getChildFile("opendrums-kit-vintage-sem-bleed.zip"),
              { { kitJson, "vintage-kit-sem-bleed/kit.json" },
                { big, "vintage-kit-sem-bleed/audio/big.flac" } }),
          "fixture zip grande gerado p/ cancelamento");
    bool sawProgress = false;
    result = kitdl::downloadOne(
        { 9, false }, mirrorBase, packs,
        [&](kitdl::Progress p) { if (p.bytesDone > 0) sawProgress = true; },
        [&] { return sawProgress; });
    check(result.error.contains("cancelado")
              && ! packs.getChildFile("vintage-kit-sem-bleed").exists(),
          "cancelar no meio: erro nomeado, pack nao instalado");

    // placeholder: erro nomeado, sem tentar rede
    result = kitdl::downloadOne({ 1, false },
                                kitdl::kKitDownloadBaseUrlPlaceholder,
                                packs, nullptr, [] { return false; });
    check(result.error.contains("placeholder"),
          "download com placeholder recusado nomeado");

    // SHA-256 vetor conhecido
    auto abc = src.getChildFile("abc.txt");
    abc.replaceWithText("abc");
    check(kitdl::detail::sha256HexOfFile(abc)
              == "ba7816bf8f01cfea414140de5dae2223"
                 "b00361a396177a9cb410ff61f20015ad",
          "SHA-256 proprio confere com o vetor FIPS (abc)");

    // deteccao de instalado (so destino, env de teste)
    setenv("OPENDRUMS_KIT_DOWNLOAD_DIR", packs.getFullPathName().toRawUTF8(), 1);
    setenv("OPENDRUMS_KIT_DOWNLOAD_DETECT", "target-only", 1);
    auto arenaState = kitdl::detectInstalled(kitdl::catalog[1]);
    auto metalState = kitdl::detectInstalled(kitdl::catalog[6]);
    check(arenaState.noBleed && ! arenaState.bleed
              && ! metalState.noBleed && ! metalState.bleed,
          "deteccao: Arena sem bleed instalado, Metal nao");

    // --- editor: onboarding nao repete + undo/A-B + painel
    auto prefsFile = tmp.getChildFile("interface-prefs.txt");
    prefsFile.deleteFile();
    setenv("OPENDRUMS_PREFS_FILE", prefsFile.getFullPathName().toRawUTF8(), 1);
    unsetenv("OPENDRUMS_SKIP_ONBOARDING");
    {
        od::OpenDrumsEditor editor;
        editor.setSize(1280, 720);
        editor.setAuditionEnabled(false);
        check(editor.onboardingVisible(),
              "primeira abertura mostra o guia");
        editor.onboardingGuide().finish();
        check(! editor.onboardingVisible()
                  && prefsFile.loadFileAsString().contains("onboardingSeen=1"),
              "dispensar grava a marca nas prefs");
    }
    {
        od::OpenDrumsEditor editor;
        editor.setSize(1280, 720);
        editor.setAuditionEnabled(false);
        check(! editor.onboardingVisible(), "guia nao repete na 2a abertura");
        editor.showOnboarding(true);
        check(editor.onboardingVisible(), "guia reabre manual (Settings)");
        editor.onboardingGuide().finish();

        check(! editor.canUndo(), "editor comeca sem desfazer");
        editor.nextKit();
        check(editor.state().kit == 1 && editor.canUndo(),
              "troca de kit entra no historico");
        check(editor.undo() && editor.state().kit == 0, "undo no editor");
        check(editor.redo() && editor.state().kit == 1, "redo no editor");
        editor.setABSlot(1);
        check(editor.activeABSlot() == 1 && editor.state().kit == 0,
              "A/B: B guarda o estado inicial");
        editor.nextRoom();
        editor.setABSlot(0);
        check(editor.state().kit == 1
                  && editor.state().room == od::defaultRoom
                  && editor.abSlotsDiffer(),
              "A/B: voltar ao A restaura kit/sala dele");
        editor.copyABToOther();
        check(! editor.abSlotsDiffer(), "A/B: A->B iguala os slots");

        editor.openKitDownload();
        check(editor.kitDownloadPanel().isOpen(), "tela Baixar kits abre");
        editor.kitDownloadPanel().selectForCapture(6, true);  // Metal c/ bleed
        check(editor.kitDownloadPanel().summaryText().contains("1 kit"),
              "selecao com bleed soma no total da tela");
        editor.kitDownloadPanel().close();
    }
    unsetenv("OPENDRUMS_KIT_DOWNLOAD_DIR");
    unsetenv("OPENDRUMS_KIT_DOWNLOAD_DETECT");
    setenv("OPENDRUMS_SKIP_ONBOARDING", "1", 1);
    tmp.deleteRecursively();
    std::cout << (fails == 0 ? "SELFTEST MELHORIAS: TODOS PASSARAM\n"
                             : "SELFTEST MELHORIAS: " + juce::String(fails)
                                   + " FALHAS\n");
    return fails;
}

// Hospedeiro standalone do esqueleto (o plugin VST3 hospeda o mesmo
// OpenDrumsEditor). Uso:
//   OpenDrumsInterface                     -> janela redimensionável
//   OpenDrumsInterface --screenshot <dir>  -> PNGs rotulados das 3 telas
class MainWindow : public juce::DocumentWindow
{
public:
    MainWindow() : DocumentWindow("OpenDrums — esqueleto de interface",
                                  juce::Colour(0xff0c0c10),
                                  DocumentWindow::allButtons)
    {
        setUsingNativeTitleBar(true);
        setContentOwned(new od::OpenDrumsEditor(), true);
        setResizable(true, true);
        // Redimensionável 0,65×–1,6× sobre 1280×720, proporção fixa (Mr. M).
        if (auto* c = getConstrainer())
        {
            c->setFixedAspectRatio(1280.0 / 720.0);
            c->setSizeLimits(832, 468, 2048, 1152);
        }
        centreWithSize(1280, 720);
        setVisible(true);
    }
    void closeButtonPressed() override
    { juce::JUCEApplication::getInstance()->systemRequestedQuit(); }
};

class App : public juce::JUCEApplication
{
public:
    const juce::String getApplicationName() override { return "OpenDrumsInterface"; }
    const juce::String getApplicationVersion() override { return "0.1.0-esqueleto"; }
    void initialise(const juce::String& commandLine) override
    {
        auto args = juce::StringArray::fromTokens(commandLine, true);
        if (args.contains("--selftest"))
        {
            // Selftest nao mostra guia nem toca prefs reais
            // (selftestMelhorias controla as envs da parte dele).
            setenv("OPENDRUMS_SKIP_ONBOARDING", "1", 1);
            setenv("OPENDRUMS_PREFS_FILE",
                   juce::File::getSpecialLocation(juce::File::tempDirectory)
                       .getChildFile("opendrums-selftest-prefs.txt")
                       .getFullPathName().toRawUTF8(), 1);
            setApplicationReturnValue(selftestKit() + selftestGrooves()
                                          + selftestSfz()
                                          + selftestMelhorias() == 0 ? 0 : 1);
            quit();
            return;
        }
        int shot = args.indexOf("--screenshot");
        if (shot >= 0 && shot + 1 < args.size())
        {
            screenshot(args[shot + 1]);
            quit();
            return;
        }
        window = std::make_unique<MainWindow>();
    }
    void shutdown() override { window.reset(); }

private:
    void screenshot(const juce::String& dirPath)
    {
        // Biblioteca temporaria desde o inicio: screenshot nao vaza kit
        // importado real do usuario (fixture SFZ abaixo recria a pasta).
        setenv("OPENDRUMS_IMPORTED_KITS_DIR",
               juce::File::getSpecialLocation(juce::File::tempDirectory)
                   .getChildFile("opendrums-sfz-screenshot")
                   .getChildFile("MeusKits").getFullPathName().toRawUTF8(), 1);
        // Screenshot nao mostra guia por cima das telas nem toca prefs.
        setenv("OPENDRUMS_SKIP_ONBOARDING", "1", 1);
        setenv("OPENDRUMS_PREFS_FILE",
               juce::File::getSpecialLocation(juce::File::tempDirectory)
                   .getChildFile("opendrums-screenshot-prefs.txt")
                   .getFullPathName().toRawUTF8(), 1);
        auto dir = juce::File(dirPath);
        dir.createDirectory();
        od::OpenDrumsEditor editor;
        editor.setSize(1280, 720);
        struct Shot { od::OpenDrumsEditor::Tab tab; const char* file; };
        const Shot shots[] = {
            { od::OpenDrumsEditor::Tab::kit,      "esqueleto-1-kit.png" },
            { od::OpenDrumsEditor::Tab::grooves,  "esqueleto-2-grooves.png" },
            { od::OpenDrumsEditor::Tab::grooves,  "grooves-v2-browser.png" },
            { od::OpenDrumsEditor::Tab::settings, "esqueleto-3-settings.png" },
        };
        auto snap = [&](const char* fileName)
        {
            auto img = editor.createComponentSnapshot(editor.getLocalBounds());
            auto file = dir.getChildFile(fileName);
            file.deleteFile();
            juce::FileOutputStream out(file);
            juce::PNGImageFormat png;
            png.writeImageToStream(img, out);
            std::cout << file.getFullPathName() << " "
                      << img.getWidth() << "x" << img.getHeight() << "\n";
        };
        for (auto& s : shots) { editor.showTab(s.tab); snap(s.file); }

        // Tela Kit real (rotulada na propria faixa inferior da UI).
        editor.setAuditionEnabled(false);
        editor.showTab(od::OpenDrumsEditor::Tab::kit);
        editor.setKitRoom(0, od::defaultRoom);
        editor.selectPiece(1);
        editor.kitScene().setHoverPiece(1);
        snap("kit-real-1-studio-sala-grande.png");
        editor.state().snareVariant = 2;              // caixa Vintage
        editor.selectPiece(1);
        editor.kitScene().setHoverPiece(-1);
        editor.auditionPiece(1, 0, 112);
        editor.kitScene().freezeHitAt(7, 112, 0.06);  // crash balancando
        snap("kit-real-2-troca-caixa-balanco.png");
        editor.state().snareVariant = 0;
        editor.setKitRoom(0, 4);                      // Studio / Clube
        editor.selectPiece(1);
        snap("kit-real-3-studio-clube.png");
        editor.setKitRoom(9, od::defaultRoom);        // Vintage / Sala Grande
        snap("kit-real-4-vintage-sala-grande.png");
        editor.setKitRoom(1, 4);                      // Arena / Clube
        snap("kit-real-5-placeholder-arena-clube.png");

        // Importacao SFZ real (v1): fixture sintetico gerado em /tmp
        // (nenhum sample de terceiros), analise e conversao de verdade
        // pelo RealSfzImportService do editor, biblioteca temporaria.
        auto sfzTmp = juce::File::getSpecialLocation(
                          juce::File::tempDirectory)
                          .getChildFile("opendrums-sfz-screenshot");
        sfzTmp.deleteRecursively(); sfzTmp.createDirectory();
        auto sfzLibrary = sfzTmp.getChildFile("MeusKits");
        setenv("OPENDRUMS_IMPORTED_KITS_DIR",
               sfzLibrary.getFullPathName().toRawUTF8(), 1);
        auto sfzFile = makeSyntheticSfzFixture(
            sfzTmp.getChildFile("kit-sintetico"));
        od::OpenDrumsEditor sfzEditor;
        sfzEditor.setSize(1280, 720);
        sfzEditor.setAuditionEnabled(false);
        auto snapSfz = [&](const char* fileName)
        {
            auto img = sfzEditor.createComponentSnapshot(
                sfzEditor.getLocalBounds());
            auto file = dir.getChildFile(fileName);
            file.deleteFile();
            juce::FileOutputStream out(file);
            juce::PNGImageFormat png;
            png.writeImageToStream(img, out);
            std::cout << file.getFullPathName() << " "
                      << img.getWidth() << "x" << img.getHeight() << "\n";
        };
        sfzEditor.showTab(od::OpenDrumsEditor::Tab::settings);
        snapSfz("sfz-1-settings-biblioteca.png");
        sfzEditor.openImportWizardForFile(sfzFile);
        if (! pumpUntil([&] { return sfzEditor.importWizard().isOpen(); }))
        {
            std::cout << "ERRO: assistente nao abriu (analise real)\n";
            setApplicationReturnValue(1);
            return;
        }
        snapSfz("sfz-2-assistente-1-analise-real.png");
        sfzEditor.importWizard().advanceForTest();   // passo 2
        sfzEditor.importWizard().fillFieldsForCapture(
            od::U("Kit Sintético SFZ (fixture /tmp)"),
            "CC0 (fixture sintetico)",
            od::U("Gerado em /tmp p/ teste — nenhum sample de terceiros"));
        snapSfz("sfz-3-assistente-2-mapeamento-real.png");
        sfzEditor.importWizard().advanceForTest();   // converte de verdade
        if (! pumpUntil([&] {
                return sfzEditor.importWizard().hasConverted()
                    || (sfzEditor.importWizard().currentStep() == 3
                        && ! sfzEditor.importWizard().isConverting());
            }))
        {
            std::cout << "ERRO: conversao real nao terminou\n";
            setApplicationReturnValue(1);
            return;
        }
        snapSfz("sfz-4-assistente-3-conversao-real.png");
        sfzEditor.importWizard().close();
        sfzEditor.refreshImportedKits();
        auto imported = sfzEditor.importService().listImported();
        if (! imported.empty())
            sfzEditor.selectImportedKit(imported[0].id, imported[0].name);
        sfzEditor.showTab(od::OpenDrumsEditor::Tab::kit);
        sfzEditor.selectPiece(1);
        sfzEditor.auditionPiece(1, 0, 112);   // status honesto, sem som falso
        snapSfz("sfz-5-meus-kits-real.png");
        // Banner de kit ausente: demonstracao rotulada no proprio texto
        // (o texto real vem de lastKitWarning() do processor).
        sfzEditor.setKitWarning(od::U(
            "kit importado ausente: \"Kit do Usuario\" (kit-do-usuario) "
            "— usando Studio Kit (demonstracao rotulada do banner)"));
        snapSfz("sfz-6-banner-kit-ausente-demo.png");
        sfzEditor.setKitWarning({});
        unsetenv("OPENDRUMS_IMPORTED_KITS_DIR");

        // Melhorias 28/12/2026 23:07 (nomes novos, sem cache):
        // guia de primeira abertura, Baixar kits (instalacao limpa
        // simulada por env: destino temporario vazio) e topo com
        // desfazer/A-B ativos.
        auto dlTmp = juce::File::getSpecialLocation(
                         juce::File::tempDirectory)
                         .getChildFile("opendrums-kitdl-screenshot");
        dlTmp.deleteRecursively(); dlTmp.createDirectory();
        setenv("OPENDRUMS_KIT_DOWNLOAD_DIR",
               dlTmp.getChildFile("packs").getFullPathName().toRawUTF8(), 1);
        setenv("OPENDRUMS_KIT_DOWNLOAD_DETECT", "target-only", 1);
        od::OpenDrumsEditor melEditor;
        melEditor.setSize(1280, 720);
        melEditor.setAuditionEnabled(false);
        auto snapMel = [&](const char* fileName)
        {
            auto img = melEditor.createComponentSnapshot(
                melEditor.getLocalBounds());
            auto file = dir.getChildFile(fileName);
            file.deleteFile();
            juce::FileOutputStream out(file);
            juce::PNGImageFormat png;
            png.writeImageToStream(img, out);
            std::cout << file.getFullPathName() << " "
                      << img.getWidth() << "x" << img.getHeight() << "\n";
        };
        melEditor.showTab(od::OpenDrumsEditor::Tab::kit);
        melEditor.showOnboarding(true);
        snapMel("melhorias-1-onboarding-passo1-20261228-2307.png");
        melEditor.onboardingGuide().setStepForCapture(3);
        snapMel("melhorias-2-onboarding-passo4-20261228-2307.png");
        melEditor.onboardingGuide().finish();
        melEditor.openKitDownload();
        melEditor.kitDownloadPanel().selectForCapture(1, false);  // Arena s/ bleed
        melEditor.kitDownloadPanel().selectForCapture(6, true);   // Metal c/ bleed
        melEditor.kitDownloadPanel().selectForCapture(9, false);  // Vintage s/ bleed
        snapMel("melhorias-3-baixar-kits-20261228-2307.png");
        melEditor.kitDownloadPanel().close();
        melEditor.nextKit();        // desfazer acende
        melEditor.setABSlot(1);     // B ativo, difere do A
        melEditor.nextRoom();
        snapMel("melhorias-4-topo-undo-ab-20261228-2307.png");
        unsetenv("OPENDRUMS_KIT_DOWNLOAD_DIR");
        unsetenv("OPENDRUMS_KIT_DOWNLOAD_DETECT");
    }
    std::unique_ptr<MainWindow> window;
};

START_JUCE_APPLICATION(App)
