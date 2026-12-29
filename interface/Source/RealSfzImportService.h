#pragma once
#include "SfzImport.h"

// Serviço de produção do contrato od::sfz::SfzImportService, ligado ao
// importador C++ (processor/Source/SfzImporter.*): analyse parseia o SFZ
// de verdade (sem converter), convert grava o pack FLAC na biblioteca
// com progresso/cancelamento, list/remove leem a biblioteca real.
// Callbacks sempre na message thread, como o contrato pede.
//
// É o serviço que o editor usa (integração final, 28/12/2026). Nenhum
// pack falso é escrito: sem licença/atribuição declaradas, convert
// devolve erro e nada é gravado.
namespace od::sfz
{
class RealSfzImportService : public SfzImportService
{
public:
    explicit RealSfzImportService(juce::File libraryDirectory = {});
    ~RealSfzImportService() override;

    void analyse(juce::File, std::function<void(ImportPlan, juce::String)>) override;
    void convert(ImportRequest, std::function<void(float, juce::String)>,
                 std::function<void(ImportedKitInfo, juce::String)>) override;
    void cancelConversion() override;
    std::vector<ImportedKitInfo> listImported() override;
    bool removeImported(const juce::String&, juce::String&) override;
    juce::File libraryDir() const override { return dir; }

private:
    struct Impl;
    std::unique_ptr<Impl> impl;
    juce::File dir;
};
} // namespace od::sfz
