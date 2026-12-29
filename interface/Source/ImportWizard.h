#pragma once
#include "SfzImport.h"
#include "Glass.h"

// Assistente de importação SFZ em 3 passos (UX de IMPORTAR-SFZ.md):
//  1 análise    — peças/articulações/camadas detectadas, não mapeadas,
//                 opcodes ignorados, tamanho estimado (antes de converter);
//  2 mapeamento — tabela tecla -> slot editável só onde o GM não
//                 resolveu + nome/licença/atribuição obrigatórias;
//  3 conversão  — progresso com cancelamento -> kit em "Meus kits".
// Overlay glass âmbar sobre o editor; fala com o importador só pela
// interface sfz::SfzImportService (SfzImport.h).
namespace od
{
class ImportWizard : public juce::Component
{
public:
    explicit ImportWizard(sfz::SfzImportService& service);

    // Abre já com o plano analisado (passo 1).
    void openWithPlan(sfz::ImportPlan plan);
    void close();
    bool isOpen() const { return isVisible(); }
    int currentStep() const { return step; }

    // Screenshot/selftest: navega entre passos do plano já analisado e
    // preenche campos (sem inventar progresso nem conversão).
    void showStepForCapture(int stepToShow);
    // Selftest/screenshot: mesmo caminho do botão Continuar (no passo 2
    // inicia a conversão de verdade pelo serviço).
    void advanceForTest();
    bool isConverting() const { return converting; }
    bool hasConverted() const { return converted; }
    void fillFieldsForCapture(juce::String name, juce::String licence,
                              juce::String attribution);

    std::function<void(sfz::ImportedKitInfo kit, bool useNow)> onFinished;
    std::function<void()> onClosed;

    void paint(juce::Graphics&) override;
    void resized() override;
    void mouseDown(const juce::MouseEvent&) override {}  // modal: engole clique

private:
    struct MappingRow
    {
        sfz::UnmappedGroup group;
        juce::Label description;
        juce::ComboBox slotBox, articulationBox;
    };
    void setStep(int newStep);
    void rebuildPlanLines();
    void rebuildMappingRows();
    void refreshValidation();
    void startConversion();
    juce::Rectangle<int> panelBounds() const;

    sfz::SfzImportService& service;
    sfz::ImportPlan plan;
    int step = 1;
    bool converting = false, converted = false;
    float progress = 0.0f;
    juce::String progressStage, resultText;
    sfz::ImportedKitInfo resultKit;

    juce::Label title, subtitle;
    juce::TextButton backButton { "Voltar" }, nextButton { "Continuar" },
                     cancelButton { "Cancelar" },
                     useNowButton { U("Usar kit agora") },
                     closeButton { "Fechar" };
    // Passo 1: linhas do plano (rolável)
    struct PlanLine { juce::String text; int kind; };  // 0 corpo 1 título 2 aviso 3 ignorado
    std::vector<PlanLine> planLines;
    juce::Viewport planViewport;
    struct PlanView : juce::Component
    {
        const std::vector<PlanLine>* lines = nullptr;
        void paint(juce::Graphics&) override;
    } planView;
    // Passo 2: mapeamento + campos obrigatórios
    juce::Viewport mappingViewport;
    juce::Component mappingContent;
    juce::OwnedArray<MappingRow> mappingRows;
    juce::Label nameLabel, licenceLabel, attributionLabel, validationLabel;
    juce::TextEditor nameEditor, licenceEditor, attributionEditor;
    juce::Rectangle<int> progressArea;
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(ImportWizard)
};
} // namespace od
