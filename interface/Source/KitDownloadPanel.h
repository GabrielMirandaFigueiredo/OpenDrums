#pragma once
#include "KitDownload.h"
#include "SfzImport.h"   // formatBytes

// Tela "Baixar kits" (overlay glass/âmbar sobre o editor, mesmo
// padrão do assistente SFZ). Bleed C na cara: cada kit com variante
// tem "Sem bleed" marcado por padrão e "Com bleed" opt-in; Studio
// sem bleed consta como incluso no instalador. Seleção + total em
// MB, fila sequencial com progresso/cancelamento e erro visível.
// Base padrão = release oficial da mesma versão (KitDownload.h);
// Windows/macOS abrem o instalador oficial do kit, Linux instala o
// pack direto na pasta do usuário.
namespace od
{
class KitDownloadPanel : public juce::Component
{
public:
    KitDownloadPanel()
    {
        title.setText(U("Baixar kits"), juce::dontSendNotification);
        title.setFont(juce::Font(20.0f, juce::Font::bold));
        title.setColour(juce::Label::textColourId, amberSoft);
        addAndMakeVisible(title);
        subtitle.setText(
            U("Padrão sem bleed (leve) · com bleed é opt-in por kit · "
              "Studio sem bleed já vem incluso · baixa da release oficial v")
                + kitdl::pluginVersion(),
            juce::dontSendNotification);
        subtitle.setFont(12.5f);
        subtitle.setColour(juce::Label::textColourId, inkDim);
        addAndMakeVisible(subtitle);
        closeButton.setButtonText(U("Fechar"));
        closeButton.onClick = [this] { close(); };
        addAndMakeVisible(closeButton);

        viewport.setViewedComponent(&content, false);
        viewport.setScrollBarsShown(true, false);
        addAndMakeVisible(viewport);
        for (int i = 0; i < kitdl::numCatalog; ++i)
        {
            if (! kitdl::catalog[i].available) continue; // ex.: Garage/ShittyKit
            auto* row = rows.add(new Row());
            row->entryIndex = i;
            const auto& e = kitdl::catalog[i];
            row->check.setButtonText({});
            row->check.setClickingTogglesState(true);
            row->check.onClick = [this] { refreshSummary(); };
            content.addAndMakeVisible(row->check);
            row->name.setText(U(e.name) + (e.library ? U("  · biblioteca")
                                                     : juce::String()),
                              juce::dontSendNotification);
            row->name.setFont(juce::Font(14.5f, juce::Font::bold));
            row->name.setColour(juce::Label::textColourId, ink);
            content.addAndMakeVisible(row->name);
            row->detail.setFont(11.5f);
            row->detail.setColour(juce::Label::textColourId, inkDim);
            content.addAndMakeVisible(row->detail);
            row->status.setFont(11.5f);
            row->status.setColour(juce::Label::textColourId, amberSoft);
            row->status.setJustificationType(juce::Justification::centredRight);
            content.addAndMakeVisible(row->status);
            row->noBleed.setButtonText(U("Sem bleed"));
            row->bleed.setButtonText(U("Com bleed"));
            for (auto* b : { &row->noBleed, &row->bleed })
            {
                b->setClickingTogglesState(true);
                b->setRadioGroupId(100 + i);
                b->onClick = [this, row] {
                    row->withBleed = row->bleed.getToggleState();
                    refreshRow(row);
                    refreshSummary();
                };
                content.addAndMakeVisible(b);
            }
            row->noBleed.setToggleState(true, juce::dontSendNotification);
            row->bleed.setVisible(e.bleedVariant);
            row->noBleed.setVisible(e.bleedVariant);
        }

        baseLabel.setText(U("Release (URL base):"), juce::dontSendNotification);
        baseLabel.setFont(11.5f);
        baseLabel.setColour(juce::Label::textColourId, inkDim);
        addAndMakeVisible(baseLabel);
        baseEditor.setText(kitdl::resolveBaseUrl(), juce::dontSendNotification);
        baseEditor.setColour(juce::TextEditor::backgroundColourId,
                             juce::Colour(0xcc1c1c22));
        baseEditor.setColour(juce::TextEditor::textColourId, ink);
        baseEditor.setColour(juce::TextEditor::outlineColourId, glassLine);
        baseEditor.setColour(juce::TextEditor::focusedOutlineColourId, amber);
        baseEditor.setTooltip(U("Padrão: release oficial da mesma versão "
                                "do plugin no GitHub. Env "
                                "OPENDRUMS_KIT_DOWNLOAD_BASE_URL tem "
                                "prioridade sobre este campo."));
        baseEditor.onFocusLost = [this] {
            prefs::set("kitDownloadBaseUrl", baseEditor.getText().trim());
            refreshSummary();
        };
        addAndMakeVisible(baseEditor);
        targetLabel.setFont(11.0f);
        targetLabel.setColour(juce::Label::textColourId, inkDim);
        addAndMakeVisible(targetLabel);

        summary.setFont(juce::Font(13.0f, juce::Font::bold));
        summary.setColour(juce::Label::textColourId, amberSoft);
        addAndMakeVisible(summary);
        status.setFont(12.5f);
        status.setColour(juce::Label::textColourId, ink);
        // Erro precisa caber inteiro (2 linhas), não truncar.
        status.setMinimumHorizontalScale(0.85f);
        addAndMakeVisible(status);
        downloadButton.setButtonText(U("Baixar e instalar selecionados"));
        downloadButton.onClick = [this] { startDownload(); };
        addAndMakeVisible(downloadButton);
        cancelButton.setButtonText(U("Cancelar download"));
        cancelButton.setEnabled(false);
        cancelButton.onClick = [this] {
            downloader.cancel();
            status.setText(U("Cancelando…"), juce::dontSendNotification);
        };
        addAndMakeVisible(cancelButton);
        setVisible(false);
    }

    void open()
    {
        baseEditor.setText(kitdl::resolveBaseUrl(),
                           juce::dontSendNotification);
        refreshInstalled();
        refreshSummary();
        setVisible(true);
        toFront(false);
        repaint();
    }
    void close() { setVisible(false); if (onClosed) onClosed(); }
    bool isOpen() const { return isVisible(); }
    bool isDownloading() const { return downloader.busy(); }
    std::function<void()> onClosed;
    // Kit(s) instalado(s): editor pode recarregar o browser/status.
    std::function<void(std::vector<kitdl::JobResult>)> onFinished;

    // Screenshot/selftest: marca seleção sem rede (estado real da UI).
    void selectForCapture(int entryIndex, bool withBleed)
    {
        Row* found = nullptr;
        for (auto* r : rows) if (r->entryIndex == entryIndex) found = r;
        if (auto* row = found)
        {
            row->withBleed = withBleed && kitdl::catalog[entryIndex].bleedVariant;
            row->bleed.setToggleState(row->withBleed,
                                      juce::dontSendNotification);
            row->noBleed.setToggleState(! row->withBleed,
                                        juce::dontSendNotification);
            row->check.setToggleState(true, juce::dontSendNotification);
            refreshRow(row);
        }
        refreshSummary();
    }
    juce::String summaryText() const { return summary.getText(); }

    void paint(juce::Graphics& g) override
    {
        g.setColour(juce::Colour(0xb30a0a0e)); g.fillAll();
        paintGlass(g, panelBounds().toFloat(), 16.0f);
        // Barra de progresso (fração real do arquivo atual; sem
        // Content-Length, faixa indeterminada nomeada no status).
        if (! progressArea.isEmpty() && downloader.busy())
        {
            auto bar = progressArea.toFloat();
            g.setColour(juce::Colour(0x33ffffff));
            g.fillRoundedRectangle(bar, 4.0f);
            if (progressFraction >= 0.0f)
            {
                g.setColour(amber);
                g.fillRoundedRectangle(
                    bar.withWidth(bar.getWidth()
                                  * juce::jlimit(0.0f, 1.0f, progressFraction)),
                    4.0f);
            }
        }
        // Vidro das linhas: coordenadas do conteúdo -> painel,
        // recortado no viewport (rola junto com a lista).
        juce::Graphics::ScopedSaveState clip(g);
        g.reduceClipRegion(viewport.getBounds());
        for (auto* row : rows)
            if (row->bounds.getHeight() > 0)
            {
                auto r = row->bounds.translated(
                    viewport.getX() - viewport.getViewPositionX(),
                    viewport.getY() - viewport.getViewPositionY());
                paintGlass(g, r.toFloat().reduced(1.0f), 10.0f,
                           row->check.getToggleState()
                               && row->check.isEnabled());
            }
    }

    void resized() override
    {
        auto panel = panelBounds().reduced(22, 16);
        auto head = panel.removeFromTop(30);
        closeButton.setBounds(head.removeFromRight(96).reduced(0, 1));
        title.setBounds(head);
        subtitle.setBounds(panel.removeFromTop(20));
        panel.removeFromTop(8);
        auto foot = panel.removeFromBottom(134);
        viewport.setBounds(panel);
        const int w = juce::jmax(520, viewport.getWidth() - 10);
        const int rowH = 52;
        content.setSize(w, rowH * (int) rows.size());
        for (int i = 0; i < rows.size(); ++i)
        {
            auto& row = *rows[i];
            auto line = juce::Rectangle<int>(0, i * rowH, w, rowH)
                            .reduced(4, 3);
            row.bounds = line;
            row.check.setBounds(line.removeFromLeft(30).withSizeKeepingCentre(22, 22));
            auto right = line.removeFromRight(300);
            row.status.setBounds(right.removeFromTop(22));
            auto bleedRow = right.removeFromTop(24);
            row.bleed.setBounds(bleedRow.removeFromRight(108).reduced(2, 1));
            row.noBleed.setBounds(bleedRow.removeFromRight(108).reduced(2, 1));
            row.name.setBounds(line.removeFromTop(22));
            row.detail.setBounds(line.removeFromTop(20));
        }
        auto baseRow = foot.removeFromTop(30);
        baseLabel.setBounds(baseRow.removeFromLeft(118));
        baseEditor.setBounds(baseRow.reduced(0, 2));
        targetLabel.setBounds(foot.removeFromTop(18));
        progressArea = foot.removeFromTop(10).reduced(0, 1);
        auto actionRow = foot.removeFromTop(38);
        downloadButton.setBounds(actionRow.removeFromRight(210).reduced(0, 3));
        actionRow.removeFromRight(10);
        cancelButton.setBounds(actionRow.removeFromRight(170).reduced(0, 3));
        summary.setBounds(actionRow);
        status.setBounds(foot.removeFromTop(38));
    }

    void mouseDown(const juce::MouseEvent&) override {}  // modal

private:
    struct Row
    {
        int entryIndex = 0;
        bool withBleed = false;   // Bleed C: padrão sem bleed
        kitdl::InstalledState installed;
        juce::TextButton check;
        juce::Label name, detail, status;
        juce::TextButton noBleed, bleed;
        juce::Rectangle<int> bounds;
    };

    juce::Rectangle<int> panelBounds() const
    {
        return getLocalBounds().withSizeKeepingCentre(
            juce::jmin(980, getWidth() - 48),
            juce::jmin(640, getHeight() - 40));
    }

    void refreshInstalled()
    {
        for (auto* row : rows)
        {
            row->installed = kitdl::detectInstalled(
                kitdl::catalog[row->entryIndex]);
            refreshRow(row);
        }
#if JUCE_LINUX
        targetLabel.setText(
            U("Destino: ") + kitdl::downloadTargetRoot().getFullPathName()
                + U("  ·  tamanhos ≈ pack medido"),
            juce::dontSendNotification);
#else
        targetLabel.setText(
            U("Baixa o instalador oficial do kit e abre o assistente "
              "(instala p/ todos os usuários)  ·  tamanhos ≈ pack medido"),
            juce::dontSendNotification);
#endif
    }

    void refreshRow(Row* row)
    {
        const auto& e = kitdl::catalog[row->entryIndex];
        const bool variantInstalled = row->withBleed
            ? row->installed.bleed : row->installed.noBleed;
        row->detail.setText(
            U(e.character) + U("  ·  ")
                + (e.bleedVariant
                       ? (row->withBleed
                              ? U("com bleed ≈ ") : U("sem bleed ≈ "))
                       : U("≈ "))
                + juce::String(kitdl::sizeMB(e, row->withBleed), 0)
                + " MB",
            juce::dontSendNotification);
        row->status.setText(kitdl::installedLabel(e, row->installed),
                            juce::dontSendNotification);
        // Já tem a variante escolhida: não baixa de novo (a outra
        // variante, se faltar, continua baixável — opt-in bleed).
        // Studio sem bleed ja vai no instalador principal e NAO tem
        // asset avulso na release: selecionar gerava download 404.
        const bool includedOnly = e.includedNoBleed && ! row->withBleed;
        row->check.setEnabled(! variantInstalled && ! includedOnly
                              && ! downloader.busy());
        if (variantInstalled || includedOnly)
            row->check.setToggleState(false, juce::dontSendNotification);
        repaint();
    }

    std::vector<kitdl::Job> selectedJobs() const
    {
        std::vector<kitdl::Job> jobs;
        for (auto* row : rows)
            if (row->check.getToggleState() && row->check.isEnabled())
                jobs.push_back({ row->entryIndex, row->withBleed });
        return jobs;
    }

    void refreshSummary(bool updateStatus = true)
    {
        for (auto* row : rows)
            row->check.setButtonText(row->check.getToggleState()
                                         ? U("✓") : juce::String());
        const auto jobs = selectedJobs();
        double totalMB = 0.0;
        for (auto& job : jobs)
            totalMB += kitdl::sizeMB(kitdl::catalog[job.entryIndex],
                                     job.withBleed);
        // Total dinamico: recalcula a cada marcar/desmarcar e a cada
        // troca sem/com bleed (refreshSummary nos dois cliques).
        summary.setText(
            jobs.empty()
                ? U("Nenhum kit selecionado · total 0 MB")
                : juce::String((int) jobs.size())
                      + (jobs.size() == 1 ? U(" kit selecionado")
                                          : U(" kits selecionados"))
                      + U(" · total do download ≈ ")
                      + (totalMB >= 1024.0
                             ? juce::String(totalMB / 1024.0, 2) + " GB"
                             : juce::String(totalMB, 0) + " MB"),
            juce::dontSendNotification);
        downloadButton.setEnabled(! jobs.empty() && ! downloader.busy());
        if (updateStatus && ! downloader.busy())
        {
            const auto baseError = kitdl::validateBaseUrl(
                baseEditor.getText());
            status.setText(baseError.isNotEmpty()
                               ? baseError
                               : U("Pronto p/ baixar da release oficial "
                                   "(um kit por vez, com progresso)."),
                           juce::dontSendNotification);
        }
        repaint();
    }

    void startDownload()
    {
        const auto jobs = selectedJobs();
        if (jobs.empty() || downloader.busy()) return;
        const auto base = baseEditor.getText().trim();
        if (auto error = kitdl::validateBaseUrl(base); error.isNotEmpty())
        {
            status.setText(error, juce::dontSendNotification);
            return;
        }
        prefs::set("kitDownloadBaseUrl", base);
        cancelButton.setEnabled(true);
        downloadButton.setEnabled(false);
        progressFraction = -1.0f;
        juce::Component::SafePointer<KitDownloadPanel> safe(this);
        downloader.start(
            jobs, base, kitdl::downloadTargetRoot(),
            [safe](kitdl::Progress p) {
                if (safe == nullptr) return;
                auto* self = safe.getComponent();
                self->progressFraction = p.bytesTotal > 0
                    ? (float) p.bytesDone / (float) p.bytesTotal : -1.0f;
                self->status.setText(
                    p.stage + " " + p.entryName + " ("
                        + juce::String(p.jobIndex + 1) + "/"
                        + juce::String(p.jobCount) + ")"
                        + (p.bytesTotal > 0
                               ? " · " + sfz::formatBytes(p.bytesDone)
                                     + " de " + sfz::formatBytes(p.bytesTotal)
                               : (p.bytesDone > 0
                                      ? " · " + sfz::formatBytes(p.bytesDone)
                                      : juce::String())),
                    juce::dontSendNotification);
                self->repaint();
            },
            [safe](std::vector<kitdl::JobResult> results) {
                if (safe == nullptr) return;
                auto* self = safe.getComponent();
                self->cancelButton.setEnabled(false);
                self->progressFraction = -1.0f;
                int installed = 0, launched = 0;
                juce::String errors;
                for (auto& r : results)
                    if (r.error.isNotEmpty())
                        errors += (errors.isEmpty() ? juce::String()
                                                   : U(" · "))
                            + r.entryName + ": " + r.error;
                    else if (r.installerLaunched) ++launched;
                    else ++installed;
                juce::String message;
                if (installed > 0)
                    message += juce::String(installed)
                        + U(" kit(s) instalado(s) — já aparece(m) no "
                            "menu de kits ao fechar esta tela. ");
                if (launched > 0)
                    message += juce::String(launched)
                        + U(" instalador(es) aberto(s) — conclua o "
                            "assistente; o menu de kits atualiza ao "
                            "fechar esta tela. ");
                if (errors.isNotEmpty())
                    message += U("Erro: ") + errors;
                if (message.isEmpty())
                    message = U("Nada foi baixado.");
                self->refreshInstalled();
                self->refreshSummary(false);  // não apaga o resultado
                self->status.setColour(juce::Label::textColourId,
                    errors.isNotEmpty() ? juce::Colour(0xffffb0a0) : ink);
                self->status.setText(message,
                                     juce::dontSendNotification);
                if (self->onFinished) self->onFinished(results);
            });
    }

    kitdl::KitDownloader downloader;
    juce::Label title, subtitle, baseLabel, targetLabel, summary, status;
    juce::TextButton closeButton, downloadButton, cancelButton;
    juce::TextEditor baseEditor;
    juce::Viewport viewport;
    juce::Component content;
    juce::OwnedArray<Row> rows;
    juce::Rectangle<int> progressArea;
    float progressFraction = -1.0f;
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(KitDownloadPanel)
};
} // namespace od
