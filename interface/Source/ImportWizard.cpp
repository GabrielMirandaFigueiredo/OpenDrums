#include "ImportWizard.h"

namespace od
{
namespace
{
void styleEditor(juce::TextEditor& e, const juce::String& placeholder)
{
    e.setTextToShowWhenEmpty(placeholder, inkDim);
    e.setColour(juce::TextEditor::backgroundColourId, juce::Colour(0xcc1c1c22));
    e.setColour(juce::TextEditor::textColourId, ink);
    e.setColour(juce::TextEditor::outlineColourId, glassLine);
    e.setColour(juce::TextEditor::focusedOutlineColourId, amber);
    e.setFont(14.0f);
}
juce::String noteName(int key)   // 60 -> "C4"
{
    static const char* names[] = { "C","C#","D","D#","E","F",
                                   "F#","G","G#","A","A#","B" };
    if (key < 0 || key > 127) return {};
    return juce::String(names[key % 12]) + juce::String(key / 12 - 1);
}
} // namespace

ImportWizard::ImportWizard(sfz::SfzImportService& s) : service(s)
{
    title.setText(U("Importar kit SFZ"), juce::dontSendNotification);
    title.setFont(juce::Font(19.0f, juce::Font::bold));
    title.setColour(juce::Label::textColourId, amberSoft);
    addAndMakeVisible(title);
    subtitle.setFont(12.5f);
    subtitle.setColour(juce::Label::textColourId, inkDim);
    addAndMakeVisible(subtitle);

    planViewport.setViewedComponent(&planView, false);
    planViewport.setScrollBarsShown(true, false);
    addChildComponent(planViewport);
    mappingViewport.setViewedComponent(&mappingContent, false);
    mappingViewport.setScrollBarsShown(true, false);
    addChildComponent(mappingViewport);

    auto field = [this](juce::Label& l, juce::TextEditor& e,
                        const char* label, const juce::String& placeholder)
    {
        l.setText(U(label), juce::dontSendNotification);
        l.setFont(12.5f);
        l.setColour(juce::Label::textColourId, inkDim);
        addChildComponent(l);
        styleEditor(e, placeholder);
        e.onTextChange = [this] { refreshValidation(); };
        addChildComponent(e);
    };
    field(nameLabel, nameEditor, "Nome do kit *",
          U("Como o kit aparece em “Meus kits”"));
    field(licenceLabel, licenceEditor, "Licença *",
          U("Ex.: CC BY 4.0, uso pessoal, comprado de…"));
    field(attributionLabel, attributionEditor, "Atribuição *",
          U("Autor/fonte do kit, como deve ser creditado"));
    validationLabel.setFont(12.0f);
    validationLabel.setColour(juce::Label::textColourId,
                              juce::Colour(0xffffb37a));
    addChildComponent(validationLabel);

    backButton.onClick = [this] { if (step > 1) setStep(step - 1); };
    cancelButton.onClick = [this] {
        if (converting) service.cancelConversion();
        else close();
    };
    nextButton.onClick = [this] {
        if (step == 1) setStep(2);
        else if (step == 2) { setStep(3); startConversion(); }
    };
    useNowButton.onClick = [this] {
        auto kit = resultKit; close();
        if (onFinished) onFinished(kit, true);
    };
    closeButton.onClick = [this] {
        if (converted && onFinished) { auto kit = resultKit; close();
                                       onFinished(kit, false); }
        else close();
    };
    for (auto* b : { &backButton, &nextButton, &cancelButton,
                     &useNowButton, &closeButton })
        addAndMakeVisible(b);
    setVisible(false);
}

juce::Rectangle<int> ImportWizard::panelBounds() const
{
    return getLocalBounds().withSizeKeepingCentre(
        juce::jmin(920, getWidth() - 48), juce::jmin(580, getHeight() - 40));
}

void ImportWizard::openWithPlan(sfz::ImportPlan newPlan)
{
    plan = std::move(newPlan);
    converted = converting = false;
    progress = 0.0f; progressStage = {}; resultText = {};
    nameEditor.setText(plan.suggestedName, juce::dontSendNotification);
    licenceEditor.clear(); attributionEditor.clear();
    rebuildPlanLines();
    rebuildMappingRows();
    setVisible(true);
    toFront(false);
    setStep(1);
}

void ImportWizard::close()
{
    setVisible(false);
    if (onClosed) onClosed();
}

void ImportWizard::setStep(int newStep)
{
    step = newStep;
    subtitle.setText(plan.sourceFile.getFileName(),
                     juce::dontSendNotification);
    planViewport.setVisible(step == 1);
    mappingViewport.setVisible(step == 2);
    for (auto* c : { (juce::Component*) &nameLabel, (juce::Component*) &nameEditor,
                     (juce::Component*) &licenceLabel, (juce::Component*) &licenceEditor,
                     (juce::Component*) &attributionLabel,
                     (juce::Component*) &attributionEditor,
                     (juce::Component*) &validationLabel })
        c->setVisible(step == 2);
    backButton.setVisible(step == 2);
    nextButton.setVisible(step < 3);
    nextButton.setButtonText(step == 1 ? "Continuar"
                                        : U("Converter e importar"));
    cancelButton.setVisible(step < 3 || converting);
    useNowButton.setVisible(step == 3 && converted);
    closeButton.setVisible(step == 3 && ! converting);
    refreshValidation();
    resized(); repaint();
}

void ImportWizard::rebuildPlanLines()
{
    planLines.clear();
    auto add = [this](juce::String t, int kind = 0)
    { planLines.push_back({ std::move(t), kind }); };
    add(U("Recurso para drum kits SFZ. Kit melódico/multisample de teclado importa mal — "
          "o que não cabe no pack aparece abaixo antes de converter."), 2);
    add(U("Detectado: ") + juce::String((int) plan.pieces.size())
        + U(" peças · ") + juce::String(plan.totalArticulations())
        + U(" articulações · ") + juce::String(plan.totalLayers())
        + U(" camadas de velocity · ") + juce::String(plan.totalTakes())
        + U(" takes (round-robin) · ") + juce::String(plan.totalStems())
        + U(" stems · ") + juce::String(plan.regionCount)
        + U(" regiões no SFZ"), 1);
    add(U("Tamanho estimado: ") + sfz::formatBytes(plan.estimatedDiskBytes)
        + U(" em disco (pack FLAC) · ") + sfz::formatBytes(plan.estimatedRamBytes)
        + U(" em RAM ao carregar"), 1);
    for (auto& p : plan.pieces)
    {
        juce::String arts;
        for (auto& a : p.articulations)
            arts += (arts.isEmpty() ? juce::String() : U("  ·  ")) + a.id + " ("
                    + juce::String(a.layers) + " cam, "
                    + juce::String(a.takes) + " takes, "
                    + a.mics.joinIntoString("+").replace("overhead", "oh") + ")";
        add(p.label + "  [" + p.slot + "]   " + arts);
    }
    auto groups = sfz::groupUnmapped(plan);
    if (! groups.empty())
    {
        add(U("Não mapeadas pelo GM (você resolve no passo 2):"), 1);
        for (auto& g : groups)
            add(U("  tecla ") + (g.key >= 0
                    ? juce::String(g.key) + " (" + noteName(g.key) + ")"
                    : U("faixa ") + juce::String(g.lokey) + U("–")
                          + juce::String(g.hikey) + U(" sem centro"))
                + U(" · ") + juce::String(g.regionCount)
                + U(" regiões · ex.: ") + g.exampleSample, 2);
    }
    if (! plan.ignoredSoundChanging.isEmpty())
        add(U("Opcodes que mudam o som e serão IGNORADOS (pack é one-shot): ")
            + plan.ignoredSoundChanging.joinIntoString(", "), 3);
    if (! plan.unknownOpcodes.isEmpty())
        add(U("Opcodes desconhecidos ignorados: ")
            + plan.unknownOpcodes.joinIntoString(", "));
    for (auto& w : plan.warnings) add(U("Aviso: ") + w, 2);
    add(U("Uso local: o OpenDrums não redistribui nem sobe o seu kit. "
          "A licença declarada no passo 2 fica gravada no pack (não verificada)."));
    planView.lines = &planLines;
    planView.setSize(juce::jmax(400, planViewport.getWidth() - 8),
                     (int) planLines.size() * 21 + 8);
    planView.repaint();
}

void ImportWizard::PlanView::paint(juce::Graphics& g)
{
    if (lines == nullptr) return;
    int y = 4;
    for (auto& line : *lines)
    {
        g.setColour(line.kind == 1 ? amberSoft
                    : line.kind == 3 ? juce::Colour(0xffff9a7a)
                    : line.kind == 2 ? juce::Colour(0xffffb37a) : ink);
        g.setFont(juce::Font(line.kind == 1 ? 13.5f : 12.5f,
                             line.kind == 1 ? juce::Font::bold
                                            : juce::Font::plain));
        g.drawText(line.text, 8, y, getWidth() - 16, 20,
                   juce::Justification::centredLeft);
        y += 21;
    }
}

void ImportWizard::rebuildMappingRows()
{
    mappingRows.clear();
    for (auto& group : sfz::groupUnmapped(plan))
    {
        auto* row = mappingRows.add(new MappingRow());
        row->group = group;
        row->description.setText(
            U("Tecla ") + (group.key >= 0
                ? juce::String(group.key) + " (" + noteName(group.key) + ")"
                : U("faixa ") + juce::String(group.lokey) + U("–")
                      + juce::String(group.hikey))
            + U(" · ") + juce::String(group.regionCount)
            + U(" regiões · ") + group.exampleSample,
            juce::dontSendNotification);
        row->description.setFont(12.5f);
        mappingContent.addAndMakeVisible(row->description);
        row->slotBox.addItem(U("Ignorar estas regiões"), 1);
        for (int i = 0; i < sfz::numSlotChoices; ++i)
            row->slotBox.addItem(U(sfz::slotChoices[i].label), i + 2);
        row->slotBox.setSelectedId(1, juce::dontSendNotification);
        mappingContent.addAndMakeVisible(row->slotBox);
        for (int i = 0; i < sfz::numArticulationChoices; ++i)
            row->articulationBox.addItem(sfz::articulationChoices[i], i + 1);
        row->articulationBox.setSelectedId(1, juce::dontSendNotification);
        mappingContent.addAndMakeVisible(row->articulationBox);
    }
    resized();
}

void ImportWizard::refreshValidation()
{
    if (step != 2) { nextButton.setEnabled(true); return; }
    auto missing = sfz::missingRequiredFields(
        nameEditor.getText(), licenceEditor.getText(),
        attributionEditor.getText());
    nextButton.setEnabled(missing.isEmpty());
    validationLabel.setText(
        missing.isEmpty()
            ? U("Licença/atribuição são declaradas por você e gravadas no pack (não verificadas).")
            : U("Obrigatório preencher: ") + missing.joinIntoString(", ")
                  + U(" — sem isso não converte."),
        juce::dontSendNotification);
}

void ImportWizard::startConversion()
{
    sfz::ImportRequest request;
    request.plan = plan;
    request.name = nameEditor.getText().trim();
    request.licence = licenceEditor.getText().trim();
    request.attribution = attributionEditor.getText().trim();
    for (auto* row : mappingRows)
    {
        sfz::MappingChoice choice;
        choice.key = row->group.key;
        choice.lokey = row->group.lokey;
        choice.hikey = row->group.hikey;
        int slotIdx = row->slotBox.getSelectedId() - 2;
        if (slotIdx >= 0) choice.slot = sfz::slotChoices[slotIdx].slot;
        choice.articulation = row->articulationBox.getText();
        request.mappings.push_back(std::move(choice));
    }
    converting = true; converted = false; progress = 0.0f;
    progressStage = U("Começando…");
    setStep(3);
    service.convert(std::move(request),
        [this](float frac, juce::String stage) {
            progress = frac; progressStage = std::move(stage);
            repaint(progressArea.expanded(4));
        },
        [this](sfz::ImportedKitInfo kit, juce::String error) {
            converting = false;
            if (error.isNotEmpty())
            { resultText = error; }
            else
            {
                converted = true; resultKit = std::move(kit);
                progress = 1.0f;
                resultText = U("“") + resultKit.name
                    + U("” importado para Meus kits (")
                    + sfz::formatBytes(resultKit.diskBytes) + U(")");
            }
            setStep(3);
        });
}

void ImportWizard::advanceForTest()
{
    if (step == 1) setStep(2);
    else if (step == 2) { setStep(3); startConversion(); }
}

void ImportWizard::showStepForCapture(int stepToShow)
{
    // Só navega entre passos já analisados (selftest/screenshot). Não
    // inventa progresso: o passo 3 só mostra conversão de verdade.
    setStep(stepToShow);
}

void ImportWizard::fillFieldsForCapture(juce::String name, juce::String licence,
                                        juce::String attribution)
{
    nameEditor.setText(name, juce::dontSendNotification);
    licenceEditor.setText(licence, juce::dontSendNotification);
    attributionEditor.setText(attribution, juce::dontSendNotification);
    refreshValidation();
}

void ImportWizard::paint(juce::Graphics& g)
{
    g.setColour(juce::Colour(0xb30a0a0d));
    g.fillAll();
    auto panel = panelBounds().toFloat();
    paintGlass(g, panel, 16.0f);
    g.setColour(glassLine);
    g.drawRoundedRectangle(panel.reduced(0.5f), 16.0f, 1.0f);
    // Indicador de passos 1·2·3
    const char* steps[] = { "1 · Análise", "2 · Mapeamento",
                            "3 · Conversão" };
    auto head = panelBounds().reduced(24, 16).removeFromTop(64);
    int x = head.getRight() - 3 * 138;
    for (int i = 0; i < 3; ++i)
    {
        auto r = juce::Rectangle<float>((float) (x + i * 138),
                                        (float) head.getY() + 2.0f,
                                        130.0f, 30.0f);
        paintGlass(g, r, 15.0f, step == i + 1);
        g.setColour(step == i + 1 ? amberSoft : inkDim);
        g.setFont(juce::Font(12.5f, step == i + 1 ? juce::Font::bold
                                                  : juce::Font::plain));
        g.drawText(U(steps[i]), r, juce::Justification::centred);
    }
    if (step == 2 && mappingRows.isEmpty())
    {
        g.setColour(inkDim); g.setFont(13.0f);
        g.drawText(U("Tudo foi mapeado pelo GM — nada para resolver aqui. "
                     "Só nome, licença e atribuição abaixo."),
                   mappingViewport.getBounds(), juce::Justification::centred);
    }
    if (step == 3)
    {
        auto area = panelBounds().reduced(48, 16)
                        .withTrimmedTop(150).removeFromTop(120);
        g.setColour(ink); g.setFont(juce::Font(15.0f, juce::Font::bold));
        g.drawText(converted ? U("Kit importado")
                             : converting ? U("Convertendo…")
                                          : U("Conversão interrompida"),
                   area.removeFromTop(26), juce::Justification::centred);
        progressArea = area.removeFromTop(54).reduced(40, 12);
        auto bar = progressArea.toFloat();
        g.setColour(juce::Colour(0x44ffffff));
        g.fillRoundedRectangle(bar, 8.0f);
        g.setColour(amber);
        g.fillRoundedRectangle(bar.withWidth(bar.getWidth()
                                                 * juce::jlimit(0.0f, 1.0f, progress)),
                               8.0f);
        g.setColour(inkDim); g.setFont(12.5f);
        g.drawText(resultText.isNotEmpty() ? resultText
                       : progressStage + "  "
                             + juce::String((int) (progress * 100.0f)) + "%",
                   area.removeFromTop(40), juce::Justification::centred);
    }
}

void ImportWizard::resized()
{
    auto panel = panelBounds().reduced(24, 16);
    auto head = panel.removeFromTop(64);
    title.setBounds(head.removeFromTop(30).removeFromLeft(300));
    subtitle.setBounds(head.removeFromTop(24).withWidth(560));
    auto footer = panel.removeFromBottom(44);
    cancelButton.setBounds(footer.removeFromLeft(130).reduced(0, 5));
    backButton.setBounds(footer.removeFromLeft(110).reduced(4, 5));
    nextButton.setBounds(footer.removeFromRight(210).reduced(0, 5));
    useNowButton.setBounds(footer.removeFromRight(190).reduced(0, 5));
    closeButton.setBounds(footer.removeFromRight(130).reduced(4, 5));
    panel.removeFromBottom(10);

    planViewport.setBounds(panel);
    planView.setSize(juce::jmax(400, planViewport.getWidth() - 8),
                     (int) planLines.size() * 21 + 8);

    auto fields = panel.removeFromBottom(3 * 58 + 30);
    auto fieldRow = [&fields](juce::Label& l, juce::TextEditor& e)
    {
        auto row = fields.removeFromTop(58);
        l.setBounds(row.removeFromTop(20));
        e.setBounds(row.removeFromTop(34));
    };
    fieldRow(nameLabel, nameEditor);
    fieldRow(licenceLabel, licenceEditor);
    fieldRow(attributionLabel, attributionEditor);
    validationLabel.setBounds(fields.removeFromTop(28));
    panel.removeFromBottom(8);
    mappingViewport.setBounds(panel);
    int w = juce::jmax(400, mappingViewport.getWidth() - 8);
    mappingContent.setSize(w, juce::jmax(1, (int) mappingRows.size()) * 44);
    for (int i = 0; i < (int) mappingRows.size(); ++i)
    {
        auto row = juce::Rectangle<int>(0, i * 44, w, 44).reduced(2, 5);
        mappingRows[i]->articulationBox.setBounds(row.removeFromRight(150));
        row.removeFromRight(8);
        mappingRows[i]->slotBox.setBounds(row.removeFromRight(190));
        row.removeFromRight(10);
        mappingRows[i]->description.setBounds(row);
    }
}
} // namespace od
