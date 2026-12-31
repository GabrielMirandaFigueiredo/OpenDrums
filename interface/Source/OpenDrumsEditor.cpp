#include "BinaryData.h"
#include "OpenDrumsEditor.h"
#include "GrooveLibrary.h"
#include "KitScene.h"
#include "AuditionPlayer.h"
#include "UpdateService.h"

#ifndef OPENDRUMS_VERSION_STRING
#define OPENDRUMS_VERSION_STRING "0.1.7"
#endif

namespace od
{
// Tempos (seminimas) por compasso p/ loop/regua do groove:
// 6/8 e 3/4 duram 3 seminimas; o resto da biblioteca e 4/4.
inline double beatsPerBarFor(const juce::String& meter)
{ return (meter == "6/8" || meter == "3/4") ? 3.0 : 4.0; }
// ---------------------------------------------------------------- páginas
class KitPage : public juce::Component
{
public:
    KitPage(State& s, sfz::SfzImportService& service,
            std::function<void()> importRequested,
            const HostCallbacks& hostCallbacks,
            std::function<void(juce::String, juce::String)> stateChanged,
            std::function<void()> gestureEnd,
            std::function<void()> downloadRequested)
        : st(s), host(hostCallbacks), sfzService(service),
          onImportRequested(std::move(importRequested)),
          onStateChanged(std::move(stateChanged)),
          onGestureEnd(std::move(gestureEnd)),
          onDownloadRequested(std::move(downloadRequested)), scene(s)
    {
        kitViewport.setViewedComponent(&kitContent, false);
        kitViewport.setScrollBarsShown(true, false);
        addAndMakeVisible(kitViewport);
        rebuildBrowser();

        for (int i = 0; i < numPercPieces; ++i)
        {
            auto* th = thumbs.add(new PieceThumb(i, juce::Colour(kits[st.kit].shell)));
            th->setRadioGroupId(2);
            th->setClickingTogglesState(true);
            th->setTooltip(U("Clique p/ selecionar e ouvir"));
            th->onClick = [this, i] { selectPiece(i); audition(i, 0, 112); };
            addAndMakeVisible(th);
        }
        scene.onSelect = [this](int p) { selectPiece(p); };
        scene.onAudition = [this](int p, int zone, int vel) { audition(p, zone, vel); };
        addAndMakeVisible(scene);

        auto setupKnob = [this](juce::Slider& k, juce::Label& l, const char* name)
        {
            k.setSliderStyle(juce::Slider::RotaryVerticalDrag);
            k.setTextBoxStyle(juce::Slider::TextBoxBelow, false, 56, 16);
            addAndMakeVisible(k);
            l.setText(name, juce::dontSendNotification);
            l.setJustificationType(juce::Justification::centred);
            l.setColour(juce::Label::textColourId, inkDim);
            l.setFont(11.0f);
            addAndMakeVisible(l);
        };
        volume.setRange(0.0, 1.0, 0.01);
        volume.onValueChange = [this] { st.pieceVolume[st.piece] = (float) volume.getValue(); notifyPieceParams();
            if (onStateChanged) onStateChanged(U("Volume da peça"), "pieceVolume" + juce::String(st.piece)); };
        volume.onDragEnd = [this] { if (onGestureEnd) onGestureEnd(); };
        tuning.setRange(-12.0, 12.0, 0.1);
        tuning.onValueChange = [this] { st.pieceTuning[st.piece] = (float) tuning.getValue(); notifyPieceParams();
            if (onStateChanged) onStateChanged(U("Tuning da peça"), "pieceTuning" + juce::String(st.piece)); };
        tuning.onDragEnd = [this] { if (onGestureEnd) onGestureEnd(); };
        setupKnob(volume, volumeLabel, "Volume");
        setupKnob(tuning, tuningLabel, "Tuning");
        pieceName.setFont(juce::Font(15.0f, juce::Font::bold));
        pieceName.setColour(juce::Label::textColourId, amberSoft);
        addAndMakeVisible(pieceName);
        swapBox.onChange = [this] { applySwap(); };
        addAndMakeVisible(swapBox);
        swapNote.setFont(10.5f);
        swapNote.setColour(juce::Label::textColourId, inkDim);
        addAndMakeVisible(swapNote);
        auditionButton.setButtonText(U("Ouvir Peça"));
        auditionButton.onClick = [this] { scene.triggerHit(st.piece, 112); audition(st.piece, 0, 112); };
        addAndMakeVisible(auditionButton);
        sync();
    }

    void selectPiece(int p) { st.piece = p; sync(); }
    void setStatusText(juce::String text) { scene.setStatus(std::move(text)); }
    void notifyPieceParams()
    {
        if (host.onPieceParams)
            host.onPieceParams(st.piece, st.pieceVolume[st.piece],
                               st.pieceTuning[st.piece]);
    }
    KitScene& kitScene() { return scene; }
    void setAuditionEnabled(bool e) { player.setEnabled(e); }
    // Biblioteca mudou (importou/removeu): reconstrói "Meus kits".
    void refreshImportedKits() { rebuildBrowser(); sync(); resized(); }
    const std::vector<int>& installedKitIndices() const
    { return installedKits; }

    void audition(int piece, int zone, int velocity)
    {
        if (host.hosted && host.onAudition)
        {   // Hospedada: quem toca é o motor (kit vigente, com troca).
            scene.setStatus(host.onAudition(piece, zone, velocity));
            return;
        }
        if (st.importedKitId.isNotEmpty())
        {   // Sem fingir som de fábrica: audição do pack importado é do motor.
            scene.setStatus(U("Kit importado: audição pelo motor na integração"));
            return;
        }
        auto file = auditionFileFor(piece, zone);
        juce::String note;
        if (file.isEmpty())   // tom2: slot vazio no pack Studio
        {
            file = auditionFileFor(2, zone == 0 ? 0 : 1);
            note = U(" [tom2 sem sample no pack — placeholder tom1]");
        }
        auto path = juce::File(OPENDRUMS_PACK_DIR).getChildFile("audio").getChildFile(file);
        float gain = st.pieceVolume[piece] * (float) velocity / 127.0f;
        auto result = player.play(path, gain);
        scene.setStatus(U("Audição: ") + U(pieces[piece].name) + U(" · ")
                        + U(pieces[piece].zones[zone]) + " -> "
                        + articulationFor(piece == 3 ? 2 : piece, zone)
                        + " (vel " + juce::String(velocity) + ") · " + result + note);
    }

    void sync()
    {
        bool imported = st.importedKitId.isNotEmpty();
        for (int i = 0; i < numKits; ++i)
            if (factoryRowByKit[i] != nullptr)
                factoryRowByKit[i]->setToggleState(! imported && i == st.kit,
                                               juce::dontSendNotification);
        for (size_t i = 0; i < importedKits.size(); ++i)
            if (importedRows[(int) i] != nullptr)
                importedRows[(int) i]->setToggleState(
                    imported && importedKits[i].id == st.importedKitId,
                    juce::dontSendNotification);
        const bool perc = ! imported && st.kit == percKitIndex;
        const int shown = perc ? numPercPieces : numPieces;
        if (st.piece >= shown) st.piece = 0;
        for (int i = 0; i < numPercPieces; ++i)
        {
            thumbs[i]->setVisible(i < shown);
            thumbs[i]->setToggleState(i == st.piece, juce::dontSendNotification);
            thumbs[i]->setShell(juce::Colour(imported ? genericShell
                                                      : kits[st.kit].shell));
            thumbs[i]->setDisplayName(
                perc ? U(percPieces[i].name)
                     : (i < numPieces ? U(pieces[i].name) : juce::String()),
                ! perc && i < numPieces && pieces[i].cymbal);
            thumbs[i]->setImage(imported || perc ? juce::Image()
                                                 : scene.spriteFor(i));
        }
        pieceName.setText(perc
            ? U(percPieces[st.piece].name) + U("  ·  strip ")
                  + juce::String(st.piece + 1)
                  + (st.percSwapPiece[st.piece].isNotEmpty()
                         ? U("  ·  trocado") : juce::String())
            : U(pieces[st.piece].name) + U("  ·  ")
                  + juce::String(pieces[st.piece].sizeIn, 0) + "\""
                  + (imported ? U(" (padrão do slot)") : U(""))
                  + U("  ·  strip ") + juce::String(pieces[st.piece].strip + 1),
            juce::dontSendNotification);
        rebuildSwapOptions();
        volume.setValue(st.pieceVolume[st.piece], juce::dontSendNotification);
        tuning.setValue(st.pieceTuning[st.piece], juce::dontSendNotification);
        scene.syncFromState();
        ensureSelectedKitVisible();
        repaint();
    }

    // Browser rola só o necessário p/ o kit selecionado aparecer
    // (sem layout ainda, não rola: resized chama de novo).
    void ensureSelectedKitVisible()
    {
        if (st.importedKitId.isNotEmpty()
            || factoryRowByKit[st.kit] == nullptr
            || kitViewport.getHeight() <= 0)
            return;
        const int rowY = factoryRowByKit[st.kit]->getY();
        const int viewY = kitViewport.getViewPositionY();
        const int viewH = kitViewport.getHeight();
        if (rowY < viewY)
            kitViewport.setViewPosition(0, rowY);
        else if (rowY + 44 > viewY + viewH)
            kitViewport.setViewPosition(0, rowY + 44 - viewH);
    }

    void paint(juce::Graphics& g) override
    {
        auto panel = getLocalBounds().removeFromLeft(getWidth() / 5);
        g.setColour(glassPanel);
        g.fillRect(panel);
        g.setColour(glassLine);
        g.drawVerticalLine(panel.getRight() - 1, 0.0f, (float) getHeight());
        auto head = [&](juce::Rectangle<int> r, const juce::String& t)
        {
            g.setColour(inkDim); g.setFont(juce::Font(11.0f, juce::Font::bold));
            g.drawText(t, r, juce::Justification::centredLeft);
        };
        head(kitsTitle, "KITS");
        head(piecesTitle, U("PEÇAS  ·  clique para ouvir"));
        paintGlass(g, cardArea.toFloat(), 12.0f);
    }

    void resized() override
    {
        auto b = getLocalBounds();
        auto panel = b.removeFromLeft(b.getWidth() / 5).reduced(12, 10);
        scene.setBounds(b);
        kitsTitle = panel.removeFromTop(18);
        const bool percLayout = st.importedKitId.isEmpty()
                                && st.kit == percKitIndex;
        kitViewport.setBounds(panel.removeFromTop(percLayout ? 188 : 238));
        layoutBrowser();
        ensureSelectedKitVisible();
        panel.removeFromTop(8);
        piecesTitle = panel.removeFromTop(18);
        int cell = (panel.getWidth() - 16) / 5;
        const bool perc = st.importedKitId.isEmpty()
                          && st.kit == percKitIndex;
        auto grid = panel.removeFromTop(cell * (perc ? 3 : 2) + 8);
        for (int i = 0; i < numPercPieces; ++i)
            thumbs[i]->setBounds(grid.getX() + (i % 5) * (cell + 4),
                                 grid.getY() + (i / 5) * (cell + 4), cell, cell);
        panel.removeFromTop(10);
        cardArea = panel;
        auto card = panel.reduced(12, 8);
        pieceName.setBounds(card.removeFromTop(22));
        swapBox.setBounds(card.removeFromTop(30).reduced(0, 2));
        swapNote.setBounds(card.removeFromTop(28));
        auto knobs = card.removeFromTop(juce::jmin(92, card.getHeight() - 34));
        auto half = knobs.getWidth() / 2;
        volume.setBounds(knobs.getX(), knobs.getY(), half, knobs.getHeight() - 18);
        tuning.setBounds(knobs.getX() + half, knobs.getY(), half, knobs.getHeight() - 18);
        volumeLabel.setBounds(knobs.getX(), knobs.getBottom() - 18, half, 16);
        tuningLabel.setBounds(knobs.getX() + half, knobs.getBottom() - 18, half, 16);
        auditionButton.setBounds(card.removeFromTop(32).reduced(0, 2));
    }

private:
    // Browser lateral: "Kits de fábrica" + "Meus kits" (importados SFZ)
    // + atalho de importação. Reconstruído quando a biblioteca muda.
    void rebuildBrowser()
    {
        kitContent.removeAllChildren();
        factoryRows.clear(); importedRows.clear(); browserHeaders.clear();
        browserItems.clear();
        for (auto*& row : factoryRowByKit) row = nullptr;
        installedKits.clear();
        auto header = [this](const char* text)
        {
            auto* l = browserHeaders.add(new juce::Label());
            l->setText(U(text), juce::dontSendNotification);
            l->setFont(juce::Font(10.5f, juce::Font::bold));
            l->setColour(juce::Label::textColourId, inkDim);
            kitContent.addAndMakeVisible(l);
            browserItems.push_back({ l, 22 });
        };
        header("MEUS KITS  ·  IMPORTADOS SFZ");
        importedKits = sfzService.listImported();
        if (importedKits.empty())
        {
            auto* l = browserHeaders.add(new juce::Label());
            l->setText(U("Nenhum kit importado ainda."),
                       juce::dontSendNotification);
            l->setFont(12.0f);
            l->setColour(juce::Label::textColourId, inkDim);
            kitContent.addAndMakeVisible(l);
            browserItems.push_back({ l, 26 });
        }
        for (auto& kit : importedKits)
        {
            auto* row = importedRows.add(new GlassRow(
                kit.name, U("Meus kits · ") + sfz::formatBytes(kit.diskBytes)));
            row->setRadioGroupId(1);
            row->setClickingTogglesState(true);
            auto id = kit.id, name = kit.name;
            row->onClick = [this, id, name] {
                st.importedKitId = id; st.importedKitName = name; sync();
                if (host.onImportedKit) host.onImportedKit(id, name);
                if (onStateChanged) onStateChanged(U("Kit importado"), {});
            };
            kitContent.addAndMakeVisible(row);
            browserItems.push_back({ row, 44 });
        }
        auto* importRow = importedRows.add(new GlassRow(
            U("+ Importar kit SFZ…"), U("Settings › Biblioteca")));
        importRow->onClick = [this] { if (onImportRequested) onImportRequested(); };
        kitContent.addAndMakeVisible(importRow);
        browserItems.push_back({ importRow, 44 });
        // Só kits baixados/instalados (pedido Gabriel, teste v0.1.6):
        // o resto mora na tela "Baixar kits", entrada separada abaixo.
        // Studio entra sempre: vem incluso no instalador.
        header("KITS INSTALADOS");
        for (int i = 0; i < numKits; ++i)
        {
            const auto* entry = kitdl::catalogEntryForId(kits[i].id);
            const auto installed = entry != nullptr
                ? kitdl::detectInstalled(*entry)
                : kitdl::InstalledState {};
            const bool included = entry != nullptr && entry->includedNoBleed;
            if (! installed.any() && ! included) continue;
            installedKits.push_back(i);
            juce::String variant;
            if (installed.noBleed && installed.bleed)
                variant = U(" · sem + com bleed");
            else if (installed.bleed)
                variant = U(" · com bleed");
            else if (installed.noBleed)
                variant = included ? U(" · incluso, sem bleed")
                                   : U(" · sem bleed");
            else
                variant = U(" · incluso no instalador");
            auto* row = factoryRows.add(new GlassRow(
                U(kits[i].name), U(kits[i].character) + variant));
            factoryRowByKit[i] = row;
            row->setRadioGroupId(1);
            row->setClickingTogglesState(true);
            row->onClick = [this, i] {
                st.kit = i; st.importedKitId = {}; st.importedKitName = {};
                sync();
                if (host.onFactoryKit) host.onFactoryKit(i);
                if (onStateChanged) onStateChanged(U("Troca de kit"), {});
            };
            kitContent.addAndMakeVisible(row);
            browserItems.push_back({ row, 44 });
        }
        auto* downloadRow = importedRows.add(new GlassRow(
            U("⬇ Baixar kits…"),
            U("Kits opcionais da release oficial · sem bleed padrão")));
        downloadRow->onClick = [this] {
            if (onDownloadRequested) onDownloadRequested(); };
        kitContent.addAndMakeVisible(downloadRow);
        browserItems.push_back({ downloadRow, 44 });
        layoutBrowser();
    }
    void layoutBrowser()
    {
        int w = juce::jmax(160, kitViewport.getWidth() - 8), y = 0;
        for (auto& item : browserItems)
        {
            item.first->setBounds(0, y, w,
                                  item.second == 44 ? 40 : item.second - 2);
            y += item.second;
        }
        kitContent.setSize(w, y);
    }

    void rebuildSwapOptions()
    {
        swapBox.clear(juce::dontSendNotification);
        const bool perc = st.importedKitId.isEmpty()
                          && st.kit == percKitIndex;
        if (st.importedKitId.isNotEmpty())
        {
            swapBox.addItem(U("Peça do kit importado"), 1);
            swapBox.setSelectedId(1, juce::dontSendNotification);
            swapNote.setText(U("Kit importado: acabamento genérico na cena."),
                             juce::dontSendNotification);
            return;
        }
        if (perc)
        {
            swapBox.addItem(U(percPieces[st.piece].name)
                                + U(" (original)"), 1);
            for (int i = 0; i < numPercLibrary; ++i)
                if (st.percSwapPiece[st.piece] != percLibrary[i].id
                    || true)
                    swapBox.addItem(U(percLibrary[i].name), 100 + i);
            int sel = 1;
            for (int i = 0; i < numPercLibrary; ++i)
                if (st.percSwapPiece[st.piece] == percLibrary[i].id)
                    sel = 100 + i;
            swapBox.setSelectedId(sel, juce::dontSendNotification);
            swapNote.setText(U("Biblioteca de percussão: troca vale p/ o som."),
                             juce::dontSendNotification);
            return;
        }
        swapBox.addItem(U(pieces[st.piece].name) + U(" original do kit"), 1);
        // Doadores: mesmo slot dos kits instalados (sem percussão).
        for (int k : installedKits)
        {
            if (k == st.kit || k == percKitIndex) continue;
            swapBox.addItem(U(pieces[st.piece].name) + U(" do ")
                                + U(kits[k].name), 10 + k);
        }
        if (st.piece == 1)
            for (int i = 0; i < numFrankenSnares; ++i)
                swapBox.addItem(U("Frankensnare: ") + frankenSnares[i],
                                100 + i);
        if (st.piece == 6)
        {
            swapBox.addItem(U("Hat With The Phat 20\" "), 200);
            swapBox.addItem(U("Hat With The Phat 20\" down"), 201);
        }
        int sel = 1;
        const auto donor = st.swapDonorKit[st.piece];
        if (donor == "frankensnare")
            for (int i = 0; i < numFrankenSnares; ++i)
                if (st.swapPieceId[st.piece] == frankenSnares[i])
                    sel = 100 + i;
        else if (donor == "hat-with-the-phat")
            sel = st.swapPieceId[st.piece] == "hihat-20-down" ? 201 : 200;
        else if (donor.isNotEmpty())
            for (int k = 0; k < numKits; ++k)
                if (donor == kits[k].id) sel = 10 + k;
        swapBox.setSelectedId(sel, juce::dontSendNotification);
        swapNote.setText(U("Doadores dos kits instalados; troca vale p/ som e cena."),
                         juce::dontSendNotification);
    }
    void applySwap()
    {
        if (st.importedKitId.isNotEmpty()) return;
        const int id = swapBox.getSelectedId();
        const bool perc = st.kit == percKitIndex;
        if (perc)
        {
            st.percSwapPiece[st.piece] = id >= 100
                ? juce::String(percLibrary[id - 100].id) : juce::String();
        }
        else if (id == 1)
        {
            st.swapDonorKit[st.piece] = {}; st.swapPieceId[st.piece] = {};
            if (st.piece == 1) { st.frankenSnare = -1; st.snareVariant = 0; }
            if (st.piece == 6) { st.hihat20 = false; st.hihat20Down = false; }
        }
        else if (id >= 200)
        {
            st.swapDonorKit[st.piece] = "hat-with-the-phat";
            st.swapPieceId[st.piece] = id == 201 ? "hihat-20-down" : "hihat-20";
            st.hihat20 = true; st.hihat20Down = id == 201;
        }
        else if (id >= 100)
        {
            st.swapDonorKit[st.piece] = "frankensnare";
            st.swapPieceId[st.piece] = frankenSnares[id - 100];
            st.frankenSnare = id - 100; st.snareVariant = 0;
        }
        else
        {
            const int k = id - 10;
            st.swapDonorKit[st.piece] = kits[k].id;
            // id da peça doadora = slot (naked snare = snare1)
            st.swapPieceId[st.piece] =
                (juce::String(kits[k].id) == "naked" && st.piece == 1)
                    ? "snare1" : pieces[st.piece].slot;
            if (st.piece == 1)
            {
                st.frankenSnare = -1; st.snareVariant = 0;
                for (int i = 0; i < 6; ++i)
                    if (st.swapDonorKit[st.piece] == snareDonorKits[i])
                        st.snareVariant = i + 1;
            }
        }
        sync();
        if (host.onSwapChanged) host.onSwapChanged();
        if (onStateChanged) onStateChanged(U("Troca de peça"), {});
    }

    State& st;
    const HostCallbacks& host;
    sfz::SfzImportService& sfzService;
    std::function<void()> onImportRequested;
    std::function<void(juce::String, juce::String)> onStateChanged;
    std::function<void()> onGestureEnd, onDownloadRequested;
    KitScene scene;
    AuditionPlayer player;
    juce::Viewport kitViewport; juce::Component kitContent;
    juce::OwnedArray<GlassRow> factoryRows, importedRows;
    GlassRow* factoryRowByKit[numKits] = {};
    std::vector<int> installedKits;   // índices visíveis no menu
    juce::OwnedArray<juce::Label> browserHeaders;
    std::vector<std::pair<juce::Component*, int>> browserItems;
    std::vector<sfz::ImportedKitInfo> importedKits;
    juce::OwnedArray<PieceThumb> thumbs;
    juce::Label pieceName, swapNote, volumeLabel, tuningLabel;
    juce::ComboBox swapBox;
    juce::TextButton auditionButton;
    juce::Slider volume, tuning;
    juce::Rectangle<int> kitsTitle, piecesTitle, cardArea;
};

// ---------------------------------------------------------------- grooves
// Browser de biblioteca v2 (organização pedida por Gabriel a partir da
// referência: filtros no topo, árvore de pastas, lista de grooves;
// identidade glass âmbar nossa, sem marca/layout de terceiros).
// Dados: GrooveLibrary.h — index real da biblioteca (864 variantes);
// sem index, fallback placeholder nomeado na própria tela.
class DragMidiButton : public juce::TextButton
{
public:
    std::function<juce::File()> fileForDrag;
    DragMidiButton() : TextButton("Arrastar MIDI p/ DAW") {}
    void mouseDrag(const juce::MouseEvent& e) override
    {
        if (e.getDistanceFromDragStart() < 6 || ! fileForDrag) return;
        auto f = fileForDrag();
        if (f.existsAsFile())
            juce::DragAndDropContainer::performExternalDragDropOfFiles(
                { f.getFullPathName() }, false, this);
    }
};

namespace
{
// Linha clicável genérica (filtro / árvore) com contagem à direita.
struct CountRow : juce::Component
{
    juce::String label; int count = 0, indent = 0;
    bool selected = false, dim = false, expandable = false, expanded = false, bold = false;
    std::function<void(bool onTriangle)> onPick;
    void mouseDown(const juce::MouseEvent& e) override
    { if (onPick) onPick(expandable && e.x < indent + 18); }
    void mouseEnter(const juce::MouseEvent&) override { repaint(); }
    void mouseExit(const juce::MouseEvent&) override { repaint(); }
    void paint(juce::Graphics& g) override
    {
        auto r = getLocalBounds().toFloat().reduced(1.0f, 0.5f);
        if (selected) paintGlass(g, r, 7.0f, true);
        else if (isMouseOver())
        { g.setColour(juce::Colour(0x14ffffff)); g.fillRoundedRectangle(r, 7.0f); }
        int x = indent + 4;
        if (expandable)
        {
            juce::Path tri;
            float cx = (float) x + 5.0f, cy = r.getCentreY();
            if (expanded) tri.addTriangle(cx - 4, cy - 2.5f, cx + 4, cy - 2.5f, cx, cy + 3.5f);
            else          tri.addTriangle(cx - 2.5f, cy - 4, cx - 2.5f, cy + 4, cx + 3.5f, cy);
            g.setColour(selected ? amber : inkDim); g.fillPath(tri);
            x += 16;
        }
        g.setColour(dim ? inkDim.withAlpha(0.45f)
                        : selected ? amberSoft : ink);
        g.setFont(juce::Font(12.5f, selected || bold
                                        ? juce::Font::bold : juce::Font::plain));
        g.drawText(label, x, 0, getWidth() - x - 34, getHeight(),
                   juce::Justification::centredLeft);
        g.setColour(dim ? inkDim.withAlpha(0.4f) : inkDim);
        g.setFont(11.0f);
        g.drawText(juce::String(count), getWidth() - 36, 0, 30, getHeight(),
                   juce::Justification::centredRight);
    }
};

// Coluna de filtro do topo: título + selo n/N + lista rolável de valores
// com contagens facetadas. Clique seleciona; clique de novo limpa.
struct FilterColumn : juce::Component
{
    juce::String title, selected;                 // selected vazio = sem filtro
    juce::StringArray values;
    std::vector<int> counts;
    std::function<void()> onChange;
    juce::Viewport viewport; juce::Component content;
    juce::OwnedArray<CountRow> rows;
    FilterColumn()
    {
        viewport.setViewedComponent(&content, false);
        viewport.setScrollBarsShown(true, false);
        addAndMakeVisible(viewport);
    }
    void refresh()
    {
        rows.clear();
        for (int i = 0; i < values.size(); ++i)
        {
            auto* row = rows.add(new CountRow());
            row->label = values[i]; row->count = counts[(size_t) i];
            row->dim = counts[(size_t) i] == 0;
            row->selected = values[i] == selected;
            row->onPick = [this, i](bool) {
                selected = (selected == values[i] ? juce::String() : values[i]);
                if (onChange) onChange();
            };
            content.addAndMakeVisible(row);
        }
        resized(); repaint();
    }
    void paint(juce::Graphics& g) override
    {
        paintGlass(g, getLocalBounds().toFloat().reduced(0.5f), 10.0f);
        g.setColour(inkDim); g.setFont(juce::Font(10.5f, juce::Font::bold));
        g.drawText(title.toUpperCase(), 10, 4, getWidth() - 52, 18,
                   juce::Justification::centredLeft);
        g.setColour(selected.isEmpty() ? inkDim : amber);
        g.setFont(10.5f);
        g.drawText((selected.isEmpty() ? "0/" : "1/") + juce::String(values.size()),
                   getWidth() - 44, 4, 36, 18, juce::Justification::centredRight);
    }
    void resized() override
    {
        viewport.setBounds(getLocalBounds().reduced(4, 2).withTrimmedTop(22));
        int w = juce::jmax(80, viewport.getWidth() - 8);
        content.setSize(w, (int) rows.size() * 20);
        for (int i = 0; i < (int) rows.size(); ++i)
            rows[i]->setBounds(0, i * 20, w, 20);
    }
};

// Linha da lista: play, favorito, desenho rítmico (pattern do index),
// nome, família/BPM. Arrastar a linha leva o .mid da variante p/ a DAW.
// Reciclada pela ListBox (virtualizada): só as linhas visíveis existem.
struct GrooveRow : juce::Component, juce::SettableTooltipClient
{
    const GrooveVariant* v = nullptr;
    std::vector<PatternDot> dots;
    bool selected = false, favourite = false, playing = false;
    std::function<void()> onSelect, onPlay, onFavourite;
    std::function<juce::File()> fileForDrag;
    void setVariant(const GrooveVariant& nv, bool sel, bool fav, bool play)
    {
        if (v != &nv) { v = &nv; dots = patternFor(nv); }
        selected = sel; favourite = fav; playing = play;
        setTooltip(nv.genre + U(" › ") + nv.family + U(" › ") + nv.name
                   + U(" — ") + nv.playStyle
                   + (nv.events > 0 ? U(" · ") + juce::String(nv.events)
                                          + " eventos"
                                    : juce::String())
                   + (nv.midiRel.isNotEmpty() ? "\n" + nv.midiRel
                                              : juce::String()));
        repaint();
    }
    void mouseDown(const juce::MouseEvent& e) override
    {
        if (e.x < 42) { if (onPlay) onPlay(); }
        else if (e.x < 72) { if (onFavourite) onFavourite(); }
        else if (onSelect) onSelect();
    }
    void mouseDrag(const juce::MouseEvent& e) override
    {
        if (e.getMouseDownX() < 72 || e.getDistanceFromDragStart() < 6
            || ! fileForDrag) return;
        auto f = fileForDrag();
        if (f.existsAsFile())
            juce::DragAndDropContainer::performExternalDragDropOfFiles(
                { f.getFullPathName() }, false, this);
    }
    void mouseEnter(const juce::MouseEvent&) override { repaint(); }
    void mouseExit(const juce::MouseEvent&) override { repaint(); }
    void paint(juce::Graphics& g) override
    {
        auto r = getLocalBounds().toFloat().reduced(1.0f);
        paintGlass(g, r, 9.0f, selected);
        if (isMouseOver() && ! selected)
        { g.setColour(juce::Colour(0x12ffffff)); g.fillRoundedRectangle(r, 9.0f); }
        // play
        auto playR = juce::Rectangle<float>(8, r.getCentreY() - 13, 26, 26);
        g.setColour(playing ? amber : juce::Colour(0x5526262e));
        g.fillRoundedRectangle(playR, 7.0f);
        g.setColour(playing ? juce::Colour(0xff1a1408) : amberSoft);
        if (playing) g.fillRect(playR.reduced(8.0f));
        else { juce::Path t; auto c = playR.getCentre();
               t.addTriangle(c.x - 4, c.y - 6, c.x - 4, c.y + 6, c.x + 7, c.y);
               g.fillPath(t); }
        // estrela de favorito
        juce::Path star; auto sc = juce::Point<float>(57, r.getCentreY());
        for (int i = 0; i < 10; ++i)
        {
            float rad = (i % 2 == 0) ? 8.0f : 3.4f;
            float a = -juce::MathConstants<float>::halfPi
                    + i * juce::MathConstants<float>::pi / 5.0f;
            auto p = sc.getPointOnCircumference(rad, a);
            if (i == 0) star.startNewSubPath(p); else star.lineTo(p);
        }
        star.closeSubPath();
        if (favourite) { g.setColour(amber); g.fillPath(star); }
        else { g.setColour(inkDim.withAlpha(0.7f));
               g.strokePath(star, juce::PathStrokeType(1.2f)); }
        // desenho rítmico: 5 lanes (pratos/chimbal/caixa/tons/bumbo)
        int nameW = 118, famW = 196;
        auto roll = juce::Rectangle<float>(80, r.getY() + 6,
            (float) getWidth() - 80 - nameW - famW - 14, r.getHeight() - 12);
        g.setColour(juce::Colour(0x22000000)); g.fillRoundedRectangle(roll, 6.0f);
        g.setColour(juce::Colour(0x1affffff));
        int beats = v->bars * (v->meter == "6/8" ? 2
                               : v->meter == "3/4" ? 3 : 4);
        for (int beat = 1; beat < beats; ++beat)
            g.drawVerticalLine((int) (roll.getX() + roll.getWidth() * beat
                                          / (float) beats),
                               roll.getY() + 2, roll.getBottom() - 2);
        for (auto& d : dots)
        {
            float x = roll.getX() + 4 + (roll.getWidth() - 8) * d.x;
            float y = roll.getY() + 4 + (roll.getHeight() - 8) * d.lane / 4.0f;
            float rad = 1.4f + 1.8f * d.vel;
            g.setColour((d.lane == 2 ? amberSoft : amber)
                            .withAlpha(0.35f + 0.65f * d.vel));
            g.fillEllipse(x - rad, y - rad, rad * 2, rad * 2);
        }
        // nome + família
        int tx = getWidth() - nameW - famW - 6;
        g.setColour(selected ? amberSoft : ink);
        g.setFont(juce::Font(13.5f, juce::Font::bold));
        g.drawText(v->name, tx, 0, nameW, getHeight(),
                   juce::Justification::centredLeft);
        g.setColour(inkDim); g.setFont(12.0f);
        g.drawText(v->family + U("  ·  ") + juce::String(v->bpm) + " BPM  ·  "
                       + v->meter,
                   tx + nameW, 0, famW, getHeight(),
                   juce::Justification::centredLeft);
    }
};
} // namespace

class GroovesPage : public juce::Component, private juce::Timer,
                    private juce::ListBoxModel
{
public:
    GroovesPage(State& s, const HostCallbacks& h,
                std::function<void(juce::String, juce::String)> stateChanged,
                std::function<void()> gestureEnd)
        : st(s), host(h), onStateChanged(std::move(stateChanged)),
          onGestureEnd(std::move(gestureEnd)),
          libraryData(loadGrooveLibrary()),
                                     library(libraryData.variants)
    {
        // "Variante" (01/02/03) no lugar do antigo "Estilo de tocada"
        // provisório: playing_style do index é descrição da variação
        // (vai no tooltip da linha), não categoria de filtro.
        const char* titles[] = { "Gênero", "Variante",
                                 "Tipo / Seção", "Compasso",
                                 "Peça líder" };
        for (int i = 0; i < 5; ++i)
        {
            auto* col = filters.add(new FilterColumn());
            col->title = U(titles[i]);
            col->onChange = [this] { rebuildAll(); };
            addAndMakeVisible(col);
        }
        search.setTextToShowWhenEmpty(
            U("Buscar groove, família, gênero…"), inkDim);
        search.setColour(juce::TextEditor::backgroundColourId,
                         juce::Colour(0xcc1c1c22));
        search.setColour(juce::TextEditor::textColourId, ink);
        search.setColour(juce::TextEditor::outlineColourId, glassLine);
        search.setColour(juce::TextEditor::focusedOutlineColourId, amber);
        search.onTextChange = [this] { rebuildAll(); };
        addAndMakeVisible(search);
        clearAll.setButtonText("Limpar tudo");
        clearAll.onClick = [this] {
            for (auto* c : filters) c->selected = {};
            search.setText({}, juce::dontSendNotification);
            treeGenre = treeFamily = {}; treeSection = -1;
            favOnly.setToggleState(false, juce::dontSendNotification);
            rebuildAll();
        };
        addAndMakeVisible(clearAll);
        favOnly.setButtonText(U("★ Favoritos"));
        favOnly.setClickingTogglesState(true);
        favOnly.onClick = [this] { rebuildAll(); };
        addAndMakeVisible(favOnly);
        resultLabel.setColour(juce::Label::textColourId, inkDim);
        resultLabel.setFont(12.0f);
        addAndMakeVisible(resultLabel);
        libraryNote.setText(libraryData.note, juce::dontSendNotification);
        libraryNote.setFont(11.0f);
        libraryNote.setColour(juce::Label::textColourId,
            libraryData.fromIndex ? inkDim : amberSoft.withAlpha(0.85f));
        libraryNote.setJustificationType(juce::Justification::centredRight);
        addAndMakeVisible(libraryNote);

        treeViewport.setViewedComponent(&treeContent, false);
        treeViewport.setScrollBarsShown(true, false);
        addAndMakeVisible(treeViewport);
        // Lista virtualizada (ListBox): 864 variantes sem criar 864
        // componentes; só as linhas visíveis existem e são recicladas.
        listBox.setModel(this);
        listBox.setRowHeight(46);
        listBox.setColour(juce::ListBox::backgroundColourId,
                          juce::Colours::transparentBlack);
        listBox.setColour(juce::ListBox::outlineColourId,
                          juce::Colours::transparentBlack);
        listBox.getVerticalScrollBar().setColour(
            juce::ScrollBar::thumbColourId, glassLine);
        addAndMakeVisible(listBox);

        play.setClickingTogglesState(true);
        play.onClick = [this] { setPlaying(play.getToggleState()); };
        addAndMakeVisible(play);
        nowPlaying.setFont(juce::Font(13.0f, juce::Font::bold));
        nowPlaying.setColour(juce::Label::textColourId, amberSoft);
        addAndMakeVisible(nowPlaying);
        syncLabel.setFont(juce::Font(11.5f, juce::Font::bold));
        syncLabel.setColour(juce::Label::textColourId, amber);
        syncLabel.setJustificationType(juce::Justification::centred);
        syncLabel.setTooltip(U("Groove seguindo o transporte e o BPM da DAW"));
        addAndMakeVisible(syncLabel);
        drag.fileForDrag = [this] { return midiFileFor(selectedVariant()); };
        drag.setTooltip(libraryData.fromIndex
            ? U("Arrasta o .mid da variante selecionada (seção isolada) p/ a DAW")
            : U("Fallback: arrasta o .mid humanizado inteiro do groove"));
        addAndMakeVisible(drag);

        auto slider = [this](juce::Slider& sl, juce::Label& l,
                             const char* name, double lo, double hi)
        {
            sl.setSliderStyle(juce::Slider::LinearHorizontal);
            sl.setRange(lo, hi, 1);
            sl.setTextBoxStyle(juce::Slider::TextBoxRight, false, 52, 20);
            addAndMakeVisible(sl);
            l.setText(U(name), juce::dontSendNotification);
            l.setColour(juce::Label::textColourId, inkDim);
            l.setFont(11.5f);
            addAndMakeVisible(l);
        };
        slider(bpm, bpmLabel, "Tempo (BPM)", 40, 220);
        bpm.onValueChange = [this] { st.grooveBpm = (int) bpm.getValue(); notifyParams();
            if (onStateChanged) onStateChanged(U("BPM do groove"), "grooveBpm"); };
        bpm.onDragEnd = [this] { if (onGestureEnd) onGestureEnd(); };
        slider(velocity, velocityLabel, "Velocity %", 25, 150);
        velocity.onValueChange = [this] {
            st.velocity = (float) velocity.getValue() / 100.0f; notifyParams();
            if (onStateChanged) onStateChanged(U("Velocity do groove"), "grooveVelocity"); };
        velocity.onDragEnd = [this] { if (onGestureEnd) onGestureEnd(); };
        slider(humanize, humanizeLabel, "Humanize", 0, 100);
        humanize.onValueChange = [this] {
            st.humanize = (float) humanize.getValue() / 100.0f; notifyParams();
            if (onStateChanged) onStateChanged(U("Humanize"), "humanize"); };
        humanize.onDragEnd = [this] { if (onGestureEnd) onGestureEnd(); };
        slider(swing, swingLabel, "Swing", 0, 75);
        swing.onValueChange = [this] {
            st.swing = (float) swing.getValue() / 100.0f; notifyParams();
            if (onStateChanged) onStateChanged(U("Swing"), "swing"); };
        swing.onDragEnd = [this] { if (onGestureEnd) onGestureEnd(); };

        selectedId = library.front().id;
        for (auto& v : library)   // padrão: Rock Estrada › Verse 01
            if (v.family == "Rock Estrada" && v.section == "Verse"
                && v.variant == 1) { selectedId = v.id; break; }
        expanded.insert("Rock");
        expanded.insert("Rock/Rock Estrada");
        if (st.grooveVariantId.isNotEmpty())
            for (auto& v : library)
                if (v.id == st.grooveVariantId) selectedId = v.id;
        st.grooveVariantId = selectedId;
        rebuildAll(); sync();
    }

    void sync()
    {
        // Undo/A-B pode ter trocado a variante pelo State.
        if (st.grooveVariantId.isNotEmpty()
            && st.grooveVariantId != selectedId)
            for (auto& v : library)
                if (v.id == st.grooveVariantId)
                { selectedId = v.id; st.groove = v.groove; break; }
        bpm.setValue(st.grooveBpm, juce::dontSendNotification);
        velocity.setValue(st.velocity * 100.0f, juce::dontSendNotification);
        humanize.setValue(st.humanize * 100.0f, juce::dontSendNotification);
        swing.setValue(st.swing * 100.0f, juce::dontSendNotification);
        play.setToggleState(st.groovePlaying, juce::dontSendNotification);
        play.setButtonText(st.groovePlaying ? "Parar" : U("▶ Tocar"));
        auto& v = selectedVariant();
        nowPlaying.setText(v.genre + U(" › ") + v.family + U(" › ") + v.name
                               + U("  ·  ") + v.meter + U("  ·  ")
                               + juce::String(v.bars)
                               + (v.bars == 1 ? " compasso" : " compassos")
                               + (v.events > 0 ? U("  ·  ")
                                     + juce::String(v.events) + " eventos"
                                               : juce::String()),
                           juce::dontSendNotification);
        nowPlaying.setTooltip(v.playStyle
            + (v.midiRel.isNotEmpty() ? "\n" + v.midiRel : juce::String()));
        listBox.updateContent();   // refresca só as linhas visíveis
        repaint();
    }

    void paint(juce::Graphics& g) override
    {
        g.setColour(juce::Colour(0xff101014)); g.fillAll();
        paintGlass(g, treeArea.toFloat(), 12.0f);
        paintGlass(g, listArea.toFloat(), 12.0f);
        paintGlass(g, transportArea.toFloat(), 14.0f);
        g.setColour(inkDim); g.setFont(juce::Font(10.5f, juce::Font::bold));
        g.drawText(U("BIBLIOTECA  ·  gênero › família › seção"),
                   treeArea.reduced(12, 6).removeFromTop(16),
                   juce::Justification::centredLeft);
        auto head = listArea.reduced(12, 6).removeFromTop(16);
        g.drawText(U("★"), head.withWidth(66), juce::Justification::centred);
        g.drawText(U("DESENHO RÍTMICO"), head.withTrimmedLeft(68),
                   juce::Justification::centredLeft);
        int contentW = juce::jmax(320, listBox.getWidth() - 8);
        int nameX = listArea.getX() + 6 + contentW - 320;
        g.drawText("NOME", nameX, head.getY(), 118, head.getHeight(),
                   juce::Justification::centredLeft);
        g.drawText(U("FAMÍLIA"), nameX + 118, head.getY(), 196,
                   head.getHeight(), juce::Justification::centredLeft);
        // régua do transporte com playhead
        auto ruler = rulerArea.toFloat();
        g.setColour(juce::Colour(0x33ffffff));
        int beats = (int) (selectedVariant().bars
                           * beatsPerBarFor(selectedVariant().meter));
        for (int i = 0; i <= beats; ++i)
        {
            float x = ruler.getX() + ruler.getWidth() * (float) i / (float) beats;
            g.drawVerticalLine((int) x, ruler.getY(), ruler.getBottom());
        }
        if (st.groovePlaying)
        {
            float x = ruler.getX() + ruler.getWidth() * playhead;
            g.setColour(amber);
            g.drawLine(x, ruler.getY() - 3.0f, x, ruler.getBottom() + 3.0f, 2.0f);
        }
    }

    void resized() override
    {
        auto b = getLocalBounds().reduced(12, 10);
        auto strip = b.removeFromTop(146);
        int colW = (strip.getWidth() - 4 * 8) / 5;
        for (auto* col : filters)
        { col->setBounds(strip.removeFromLeft(colW)); strip.removeFromLeft(8); }
        b.removeFromTop(8);
        auto searchRow = b.removeFromTop(36);
        search.setBounds(searchRow.removeFromLeft(330).reduced(0, 2));
        searchRow.removeFromLeft(8);
        clearAll.setBounds(searchRow.removeFromLeft(112).reduced(0, 2));
        searchRow.removeFromLeft(8);
        favOnly.setBounds(searchRow.removeFromLeft(122).reduced(0, 2));
        searchRow.removeFromLeft(12);
        libraryNote.setBounds(searchRow.removeFromRight(430));
        resultLabel.setBounds(searchRow);
        b.removeFromTop(8);
        auto transport = b.removeFromBottom(98);
        b.removeFromBottom(8);
        treeArea = b.removeFromLeft(336);
        b.removeFromLeft(10);
        listArea = b;
        treeViewport.setBounds(treeArea.reduced(6, 4).withTrimmedTop(24));
        listBox.setBounds(listArea.reduced(6, 4).withTrimmedTop(24));
        layoutTree();

        transportArea = transport;
        auto t = transport.reduced(16, 8);
        auto top = t.removeFromTop(34);
        play.setBounds(top.removeFromLeft(112).reduced(0, 1));
        top.removeFromLeft(12);
        drag.setBounds(top.removeFromRight(196).reduced(0, 1));
        syncLabel.setBounds(top.removeFromRight(84));
        top.removeFromRight(12);
        nowPlaying.setBounds(top);
        rulerArea = t.removeFromTop(12).reduced(2, 2);
        auto sliders = t.removeFromTop(40);
        int col = sliders.getWidth() / 4;
        auto place = [&](juce::Slider& sl, juce::Label& l, int i)
        {
            auto c = juce::Rectangle<int>(sliders.getX() + i * col,
                                          sliders.getY(), col - 20,
                                          sliders.getHeight());
            l.setBounds(c.removeFromTop(16));
            sl.setBounds(c.removeFromTop(26));
        };
        place(bpm, bpmLabel, 0); place(velocity, velocityLabel, 1);
        place(humanize, humanizeLabel, 2); place(swing, swingLabel, 3);
    }

private:
    const GrooveVariant& selectedVariant() const
    {
        for (auto& v : library) if (v.id == selectedId) return v;
        return library.front();
    }
    juce::File midiFileFor(const GrooveVariant& v) const
    {
        if (libraryData.fromIndex && v.midiRel.isNotEmpty())
            return libraryData.bibliotecaDir.getChildFile(v.midiRel);
        auto dev = juce::File(OPENDRUMS_GROOVES_DIR) // fallback placeholder
            .getChildFile(juce::String(grooves[v.groove].file) + ".mid");
        if (dev.existsAsFile()) return dev;
        // Instalado: o caminho de build não existe; usa o embutido.
        if (auto embedded = embeddedDataRoot(); embedded != juce::File())
            return embedded.getChildFile("grooves/humanizados")
                .getChildFile(juce::String(grooves[v.groove].file) + ".mid");
        return dev;
    }
    static const juce::String& fieldOf(const GrooveVariant& v, int c)
    {
        switch (c) {
            case 0: return v.genre;   case 1: return v.variantLabel;
            case 2: return v.section; case 3: return v.meter;
            default: return v.lead;
        }
    }
    void notifyParams()
    {
        if (host.onGrooveParams)
            host.onGrooveParams(st.grooveBpm, st.velocity, st.humanize,
                                st.swing);
    }
    void setPlaying(bool on)
    {
        st.groovePlaying = on;
        if (on) startTimerHz(30); else { stopTimer(); playhead = 0.0f; }
        if (host.onGroovePlay)
        {
            auto& v = selectedVariant();
            if (! host.onGroovePlay(midiFileFor(v), st.grooveBpm, v.bars,
                                    beatsPerBarFor(v.meter), on)
                && on)
            {   // .mid não carregou: não finge play (host nomeou o erro)
                st.groovePlaying = false;
                stopTimer();
                playhead = 0.0f;
            }
            else
                notifyParams();
        }
        sync();
    }
public:
    // Play/stop vindo de fora (MIDI Learn): mesmo caminho do botão.
    void togglePlaying() { setPlaying(! st.groovePlaying); }
private:
    void selectVariant(const GrooveVariant& v, bool adoptTempo)
    {
        selectedId = v.id;
        st.groove = v.groove;
        st.grooveVariantId = v.id;
        if (adoptTempo) st.grooveBpm = v.bpm;
        if (st.groovePlaying && host.onGroovePlay)
        {   // trocar de variante tocando troca o loop no motor
            host.onGroovePlay(midiFileFor(v), st.grooveBpm, v.bars,
                              beatsPerBarFor(v.meter), true);
            notifyParams();
        }
        sync();
        if (onStateChanged) onStateChanged(U("Troca de groove"), {});
    }

    // Filtros do topo + busca + favoritos (sem a seleção da árvore).
    // q vem pronto de rebuildAll (864 variantes: nada de realocar por item).
    bool passesFilters(const GrooveVariant& v, const juce::String& q,
                       int skipColumn = -1) const
    {
        for (int i = 0; i < 5; ++i)
            if (i != skipColumn && filters[i]->selected.isNotEmpty()
                && filters[i]->selected != fieldOf(v, i)) return false;
        if (favOnly.getToggleState() && favourites.count(v.id) == 0)
            return false;
        return q.isEmpty() || v.searchHay.contains(q);
    }
    bool passesTree(const GrooveVariant& v) const
    {
        if (treeGenre.isNotEmpty() && v.genre != treeGenre) return false;
        if (treeFamily.isNotEmpty() && v.family != treeFamily) return false;
        if (treeSection >= 0 && v.sectionIndex != treeSection) return false;
        return true;
    }

    void rebuildAll()
    {
        auto q = search.getText().trim().toLowerCase();
        // quem passa nos filtros (sem árvore) — base p/ facetas e árvore
        filterPass.assign(library.size(), 0);
        for (size_t i = 0; i < library.size(); ++i)
            filterPass[i] = passesFilters(library[i], q) ? 1 : 0;
        // colunas de filtro com contagens facetadas (exclui a própria)
        for (int c = 0; c < 5; ++c)
        {
            auto* col = filters[c];
            col->values.clear(); col->counts.clear();
            if (c == 2)
                for (auto* sec : grooveSections) col->values.add(sec);
            else
                for (auto& v : library)
                    col->values.addIfNotAlreadyThere(fieldOf(v, c));
            for (auto& val : col->values)
            {
                int n = 0;
                for (auto& v : library)
                    if (fieldOf(v, c) == val && passesFilters(v, q, c)) ++n;
                col->counts.push_back(n);
            }
            col->refresh();
        }
        rebuildTree();
        rebuildList();
        juce::StringArray seen;
        for (int idx : filtered)
            seen.addIfNotAlreadyThere(library[(size_t) idx].genre + "/"
                                      + library[(size_t) idx].family);
        resultLabel.setText(juce::String((int) filtered.size())
                                + U(" variantes · ")
                                + juce::String(seen.size())
                                + U(" famílias"),
                            juce::dontSendNotification);
        sync();
    }

    void rebuildTree()
    {
        treeRows.clear();
        juce::StringArray genres;
        for (auto& v : library) genres.addIfNotAlreadyThere(v.genre);
        auto countWhere = [this](std::function<bool(const GrooveVariant&)> pred)
        {
            int n = 0;
            for (size_t i = 0; i < library.size(); ++i)
                if (filterPass[i] && pred(library[i])) ++n;
            return n;
        };
        for (auto& genre : genres)
        {
            int gc = countWhere([&](const GrooveVariant& v) { return v.genre == genre; });
            auto* grow = treeRows.add(new CountRow());
            grow->label = genre; grow->count = gc; grow->indent = 2; grow->bold = true;
            grow->expandable = true; grow->expanded = expanded.count(genre) > 0;
            grow->selected = treeGenre == genre && treeFamily.isEmpty();
            grow->onPick = [this, genre](bool onTriangle) {
                if (onTriangle) toggleExpanded(genre);
                else {
                    bool same = treeGenre == genre && treeFamily.isEmpty();
                    treeGenre = same ? juce::String() : genre;
                    treeFamily = {}; treeSection = -1;
                    if (! same) expanded.insert(genre);
                    rebuildAll();
                }
            };
            treeContent.addAndMakeVisible(grow);
            if (! grow->expanded) continue;
            juce::StringArray fams;
            for (auto& v : library)
                if (v.genre == genre) fams.addIfNotAlreadyThere(v.family);
            for (auto& fam : fams)
            {
                int bpmOf = 0;
                for (auto& v : library)
                    if (v.genre == genre && v.family == fam) bpmOf = v.bpm;
                auto key = genre + "/" + fam;
                auto* frow = treeRows.add(new CountRow());
                frow->label = fam + U("  ·  ") + juce::String(bpmOf) + " BPM";
                frow->count = countWhere([&](const GrooveVariant& v) {
                    return v.genre == genre && v.family == fam; });
                frow->indent = 20; frow->expandable = true;
                frow->expanded = expanded.count(key) > 0;
                frow->selected = treeGenre == genre && treeFamily == fam
                                 && treeSection < 0;
                frow->onPick = [this, genre, fam, key](bool onTriangle) {
                    if (onTriangle) toggleExpanded(key);
                    else {
                        bool same = treeGenre == genre && treeFamily == fam
                                    && treeSection < 0;
                        treeGenre = same ? juce::String() : genre;
                        treeFamily = same ? juce::String() : fam;
                        treeSection = -1;
                        if (! same) expanded.insert(key);
                        rebuildAll();
                    }
                };
                treeContent.addAndMakeVisible(frow);
                if (! frow->expanded) continue;
                for (int s = 0; s < numGrooveSections; ++s)
                {
                    auto* srow = treeRows.add(new CountRow());
                    srow->label = grooveSections[s];
                    srow->count = countWhere([&](const GrooveVariant& v) {
                        return v.genre == genre && v.family == fam
                               && v.sectionIndex == s; });
                    srow->indent = 44; srow->dim = srow->count == 0;
                    srow->selected = treeGenre == genre && treeFamily == fam
                                     && treeSection == s;
                    srow->onPick = [this, genre, fam, s](bool) {
                        bool same = treeGenre == genre && treeFamily == fam
                                    && treeSection == s;
                        treeGenre = same ? juce::String() : genre;
                        treeFamily = same ? juce::String() : fam;
                        treeSection = same ? -1 : s;
                        rebuildAll();
                    };
                    treeContent.addAndMakeVisible(srow);
                }
            }
        }
        layoutTree();
    }
    void toggleExpanded(const juce::String& key)
    {
        if (expanded.count(key)) expanded.erase(key);
        else expanded.insert(key);
        rebuildTree(); repaint();
    }
    void layoutTree()
    {
        int w = juce::jmax(160, treeViewport.getWidth() - 8);
        treeContent.setSize(w, (int) treeRows.size() * 23);
        for (int i = 0; i < (int) treeRows.size(); ++i)
            treeRows[i]->setBounds(0, i * 23, w, 23);
    }

    void rebuildList()
    {
        double scroll = listBox.getVerticalScrollBar().getCurrentRangeStart();
        filtered.clear();
        for (size_t i = 0; i < library.size(); ++i)
            if (filterPass[i] && passesTree(library[i]))
                filtered.push_back((int) i);
        listBox.updateContent();
        listBox.getVerticalScrollBar().setCurrentRangeStart(scroll);
    }

    // ListBoxModel: virtualização — a ListBox só cria/recicla as
    // linhas visíveis (~8), mesmo com 864 variantes filtradas.
    int getNumRows() override { return (int) filtered.size(); }
    void paintListBoxItem(int, juce::Graphics&, int, int, bool) override {}
    juce::Component* refreshComponentForRow(
        int row, bool, juce::Component* existing) override
    {
        if (row < 0 || row >= (int) filtered.size())
        { delete existing; return nullptr; }
        auto* comp = dynamic_cast<GrooveRow*>(existing);
        if (comp == nullptr) { delete existing; comp = new GrooveRow(); }
        int idx = filtered[(size_t) row];
        const auto& v = library[(size_t) idx];
        comp->setVariant(v, v.id == selectedId,
                         favourites.count(v.id) > 0,
                         st.groovePlaying && v.id == selectedId);
        comp->onSelect = [this, idx] { selectVariant(library[(size_t) idx], true); };
        comp->onPlay = [this, idx] {
            const auto& var = library[(size_t) idx];
            bool wasThis = selectedId == var.id && st.groovePlaying;
            selectVariant(var, true);
            setPlaying(! wasThis);
        };
        comp->onFavourite = [this, idx] {
            const auto& var = library[(size_t) idx];
            if (favourites.count(var.id)) favourites.erase(var.id);
            else favourites.insert(var.id);
            if (favOnly.getToggleState()) rebuildAll(); else sync();
        };
        comp->fileForDrag = [this, idx] {
            return midiFileFor(library[(size_t) idx]); };
        return comp;
    }
    void timerCallback() override
    {
        const bool synced = host.grooveSyncedToDaw
                            && host.grooveSyncedToDaw();
        syncLabel.setText(synced ? "Sync DAW" : "",
                          juce::dontSendNotification);
        if (host.hosted && host.groovePosition01)
            playhead = (float) host.groovePosition01(); // playhead do motor
        else
        {
            float beats = (float) (selectedVariant().bars
                                   * beatsPerBarFor(selectedVariant().meter));
            playhead += (float) st.grooveBpm / 60.0f / 30.0f / beats;
            if (playhead >= 1.0f) playhead -= 1.0f;
        }
        repaint(rulerArea.expanded(4));
    }

    State& st;
    const HostCallbacks& host;
    GrooveLibraryData libraryData;
    const std::vector<GrooveVariant>& library;
    std::vector<int> filtered;
    std::vector<char> filterPass;
    std::set<juce::String> favourites, expanded;
    std::function<void(juce::String, juce::String)> onStateChanged;
    std::function<void()> onGestureEnd;
    juce::String selectedId, treeGenre, treeFamily;
    int treeSection = -1;
    float playhead = 0.0f;
    juce::OwnedArray<FilterColumn> filters;
    juce::TextEditor search;
    juce::TextButton clearAll, favOnly, play { U("▶ Tocar") };
    juce::Label resultLabel, libraryNote, nowPlaying, syncLabel;
    juce::Viewport treeViewport;
    juce::Component treeContent;
    juce::OwnedArray<CountRow> treeRows;
    juce::ListBox listBox;
    juce::Slider bpm, velocity, humanize, swing;
    juce::Label bpmLabel, velocityLabel, humanizeLabel, swingLabel;
    DragMidiButton drag;
    juce::Rectangle<int> treeArea, listArea, transportArea, rulerArea;
};

// --------------------------------------------------------------- settings
// MIDI Learn à esquerda; à direita Biblioteca (kits SFZ importados,
// v1) sobre Geral. Importar abre o assistente de 3 passos (editor).
class SettingsPage : public juce::Component
{
public:
    SettingsPage(State& s, sfz::SfzImportService& service,
                 std::function<void()> importRequested,
                 std::function<void()> libraryChanged,
                 std::function<void(juce::String, juce::String)> useKit,
                 const HostCallbacks& hostCallbacks,
                 std::function<void(juce::String, juce::String)> stateChanged,
                 std::function<void()> downloadRequested,
                 std::function<void()> onboardingRequested)
        : st(s), host(hostCallbacks), sfzService(service),
          onImportRequested(std::move(importRequested)),
          onLibraryChanged(std::move(libraryChanged)),
          onUseKit(std::move(useKit)),
          onStateChanged(std::move(stateChanged)),
          onDownloadRequested(std::move(downloadRequested)),
          onOnboardingRequested(std::move(onboardingRequested))
    {
        const char* targets[] = { "Reverb Mix (knob da tela Kit)",
            "Volume da peça selecionada", "Tuning da peça selecionada",
            "Humanize", "Swing", "BPM do groove",
            "Tocar / parar groove", "Próximo kit", "Próxima sala" };
        for (auto* t : targets)
        {
            rows.add(new Row()); auto& row = *rows.getLast();
            row.name.setText(U(t), juce::dontSendNotification);
            addAndMakeVisible(row.name);
            row.cc.setText(U("—"), juce::dontSendNotification);
            row.cc.setColour(juce::Label::textColourId, inkDim);
            row.cc.setJustificationType(juce::Justification::centred);
            addAndMakeVisible(row.cc);
            row.learn.setButtonText("MIDI Learn");
            int idx = (int) rows.size() - 1;
            row.learn.onClick = [this, idx] { toggleLearn(idx); };
            addAndMakeVisible(row.learn);
        }
        clearAll.setButtonText("Limpar todos os CCs");
        clearAll.onClick = [this] {
            for (auto* r : rows) r->cc.setText(U("—"), juce::dontSendNotification);
            learning = -1; refreshLearnButtons();
            if (host.onClearMidiLearn) host.onClearMidiLearn();
        };
        addAndMakeVisible(clearAll);

        // Biblioteca — Meus kits (SFZ importado pelo usuário, uso local)
        importButton.setButtonText(U("Importar kit SFZ…"));
        importButton.onClick = [this] {
            if (onImportRequested) onImportRequested();
        };
        addAndMakeVisible(importButton);
        downloadButton.setButtonText(U("⬇ Baixar kits…"));
        downloadButton.setTooltip(U("Kits opcionais: sem bleed padrão, com bleed opt-in"));
        downloadButton.onClick = [this] {
            if (onDownloadRequested) onDownloadRequested(); };
        addAndMakeVisible(downloadButton);
        libraryPath.setFont(11.5f);
        libraryPath.setColour(juce::Label::textColourId, inkDim);
        libraryPath.setText(U("Pasta da biblioteca: ")
                                + sfzService.libraryDir().getFullPathName(),
                            juce::dontSendNotification);
        addAndMakeVisible(libraryPath);
        libraryViewport.setViewedComponent(&libraryContent, false);
        libraryViewport.setScrollBarsShown(true, false);
        addAndMakeVisible(libraryViewport);
        libraryStatus.setFont(12.0f);
        libraryStatus.setColour(juce::Label::textColourId, amberSoft);
        addAndMakeVisible(libraryStatus);
        refreshLibrary();

        scaleLabel.setText("Tamanho da interface", juce::dontSendNotification);
        addAndMakeVisible(scaleLabel);
        for (auto pct : { 100, 125, 160 })  // 65/80% quebravam o layout (QA v0.1.7)
            scaleBox.addItem(juce::String(pct) + "%", pct);
        scaleBox.setSelectedId(100, juce::dontSendNotification);
        scaleBox.onChange = [this] {
            st.uiScale = scaleBox.getSelectedId() / 100.0f;
            if (auto* top = getTopLevelComponent())
                top->setSize((int) (baseW * st.uiScale), (int) (baseH * st.uiScale));
        };
        addAndMakeVisible(scaleBox);

        bleedToggle.setButtonText(U("Kits com bleed (quando instalado)"));
        bleedToggle.setClickingTogglesState(true);
        bleedToggle.setToggleState(st.preferBleed, juce::dontSendNotification);
        bleedToggle.setTooltip(U("Bleed C: padrão sem bleed; com bleed é opt-in por kit na página de download"));
        bleedToggle.onClick = [this] {
            st.preferBleed = bleedToggle.getToggleState();
            if (host.onBleedPreference) host.onBleedPreference(st.preferBleed);
            status.setText(st.preferBleed
                ? U("Preferência: com bleed (recarrega o kit se a variante existir).")
                : U("Preferência: sem bleed (padrão Bleed C)."),
                juce::dontSendNotification);
            if (onStateChanged)
                onStateChanged(U("Preferência de bleed"), {});
        };
        addAndMakeVisible(bleedToggle);
        ramToggle.setButtonText(U("Carregar tudo na RAM (sem streaming)"));
        ramToggle.setClickingTogglesState(true);
        ramToggle.setTooltip(U("Padrão: streaming com preload do ataque. Ligado: kit inteiro na RAM (recarrega)."));
        ramToggle.onClick = [this] {
            if (host.onLoadAllRam) host.onLoadAllRam(ramToggle.getToggleState());
            refreshCcLabels();
        };
        addAndMakeVisible(ramToggle);
        loudnessToggle.setButtonText(U("Equilibrar volume entre kits"));
        loudnessToggle.setClickingTogglesState(true);
        loudnessToggle.setToggleState(true, juce::dontSendNotification);
        loudnessToggle.setTooltip(U("Abaixa os kits/presets mais altos p/ trocar de kit sem salto de volume (nunca amplifica)"));
        loudnessToggle.onClick = [this] {
            if (host.onLoudnessBalance)
                host.onLoudnessBalance(loudnessToggle.getToggleState());
            status.setText(loudnessToggle.getToggleState()
                ? U("Volume equilibrado entre kits: ligado.")
                : U("Volume equilibrado entre kits: desligado (nível original de cada kit)."),
                juce::dontSendNotification);
        };
        addAndMakeVisible(loudnessToggle);
        streamingLabel.setFont(11.5f);
        streamingLabel.setColour(juce::Label::textColourId, inkDim);
        addAndMakeVisible(streamingLabel);
        // Check for Updates + Donate (padrão Mr. M, UpdateService):
        // update só no clique, download só do repo oficial com
        // confirmação; Donate abre a seção #apoio (Pix/Revolut) da
        // página oficial. Nada automático em background.
        updates.setButtonText("Check for Updates");
        updates.setTooltip(U("Verifica se há versão nova no GitHub (só ao clicar)"));
        updates.onClick = [this] {
            updateui::checkForUpdates(this, &updates);
        };
        donate.setButtonText("Donate");
        donate.setTooltip(U("Apoiar a Yaguareté Audio (Pix / Revolut)"));
        donate.onClick = [this] {
            status.setText(U("Donate: abrindo a seção de apoio (Pix/Revolut) no navegador…"),
                           juce::dontSendNotification);
            updateui::openDonatePage();
        };
        addAndMakeVisible(updates); addAndMakeVisible(donate);
        guideButton.setButtonText(U("Guia de boas-vindas"));
        guideButton.setTooltip(U("Reabre o guia rápido da primeira abertura"));
        guideButton.onClick = [this] {
            if (onOnboardingRequested) onOnboardingRequested(); };
        addAndMakeVisible(guideButton);
        status.setFont(12.5f);
        status.setColour(juce::Label::textColourId, amberSoft);
        addAndMakeVisible(status);
        about.setText(U("OpenDrums v" OPENDRUMS_VERSION_STRING
                        " · Yaguareté Audio — bateria acústica fotorrealista."),
                      juce::dontSendNotification);
        about.setFont(12.5f); about.setColour(juce::Label::textColourId, inkDim);
        addAndMakeVisible(about);
    }
    static constexpr int baseW = 1280, baseH = 720;

    // Lista de kits importados (nome, tamanho, usar/remover).
    void refreshLibrary()
    {
        libraryContent.removeAllChildren();
        libraryRows.clear();
        importedKits = sfzService.listImported();
        if (importedKits.empty())
        {
            auto* row = libraryRows.add(new LibraryRow());
            row->name.setText(U("Nenhum kit importado ainda — importe um drum kit SFZ seu (uso local)."),
                              juce::dontSendNotification);
            row->name.setColour(juce::Label::textColourId, inkDim);
            row->name.setFont(12.5f);
            libraryContent.addAndMakeVisible(row->name);
        }
        for (auto& kit : importedKits)
        {
            auto* row = libraryRows.add(new LibraryRow());
            row->name.setText(kit.name
                                  + (kit.id == st.importedKitId
                                         ? U("  ● em uso") : U("")),
                              juce::dontSendNotification);
            row->name.setFont(juce::Font(13.5f, juce::Font::bold));
            row->name.setColour(juce::Label::textColourId,
                                kit.id == st.importedKitId ? amberSoft : ink);
            libraryContent.addAndMakeVisible(row->name);
            row->detail.setText(
                sfz::formatBytes(kit.diskBytes) + U(" em disco")
                + (kit.ramBytesEstimate > 0
                       ? U(" · ~") + sfz::formatBytes(kit.ramBytesEstimate)
                             + U(" RAM")
                       : U(""))
                + (kit.licence.isNotEmpty() ? U(" · ") + kit.licence : U("")),
                juce::dontSendNotification);
            row->detail.setFont(11.5f);
            row->detail.setColour(juce::Label::textColourId, inkDim);
            libraryContent.addAndMakeVisible(row->detail);
            row->use.setButtonText("Usar");
            auto id = kit.id, name = kit.name;
            row->use.onClick = [this, id, name] {
                if (onUseKit) onUseKit(id, name);
            };
            libraryContent.addAndMakeVisible(row->use);
            row->remove.setButtonText("Remover");
            row->remove.onClick = [this, id, name] { confirmRemove(id, name); };
            libraryContent.addAndMakeVisible(row->remove);
        }
        resized(); repaint();
    }

    void paint(juce::Graphics& g) override
    {
        g.setColour(juce::Colour(0xff101014)); g.fillAll();
        paintGlass(g, learnCard.toFloat(), 14.0f);
        paintGlass(g, libraryCard.toFloat(), 14.0f);
        paintGlass(g, generalCard.toFloat(), 14.0f);
        g.setColour(amberSoft); g.setFont(juce::Font(15.0f, juce::Font::bold));
        g.drawText("MIDI Learn", learnCard.reduced(18, 12).removeFromTop(22),
                   juce::Justification::centredLeft);
        g.drawText(U("Biblioteca — Meus kits"),
                   libraryCard.reduced(18, 12).removeFromTop(22),
                   juce::Justification::centredLeft);
        g.drawText("Geral", generalCard.reduced(18, 12).removeFromTop(22),
                   juce::Justification::centredLeft);
        g.setColour(inkDim); g.setFont(12.0f);
        g.drawText("Clique em MIDI Learn e mova um controle. CC salvo no preset.",
                   learnCard.reduced(18, 12).withTrimmedTop(24).removeFromTop(18),
                   juce::Justification::centredLeft);
    }

    void resized() override
    {
        auto b = getLocalBounds().reduced(28, 18);
        learnCard = b.removeFromLeft(520);
        b.removeFromLeft(20);
        libraryCard = b.removeFromTop(280);
        b.removeFromTop(16);
        generalCard = b;

        auto rowsArea = learnCard.reduced(18, 12).withTrimmedTop(52);
        for (auto* rp : rows)
        {
            auto& r = *rp;
            auto line = rowsArea.removeFromTop(46);
            r.learn.setBounds(line.removeFromRight(118).reduced(0, 7));
            r.cc.setBounds(line.removeFromRight(64));
            r.name.setBounds(line);
        }
        clearAll.setBounds(rowsArea.removeFromTop(44).removeFromLeft(210).reduced(0, 5));

        auto lib = libraryCard.reduced(18, 12);
        auto libHead = lib.removeFromTop(38);
        importButton.setBounds(libHead.removeFromRight(186).reduced(0, 2));
        libHead.removeFromRight(8);
        downloadButton.setBounds(libHead.removeFromRight(150).reduced(0, 2));
        lib.removeFromTop(2);
        libraryPath.setBounds(lib.removeFromTop(20));
        libraryStatus.setBounds(lib.removeFromBottom(22));
        libraryViewport.setBounds(lib);
        int w = juce::jmax(300, libraryViewport.getWidth() - 8);
        libraryContent.setSize(w, (int) libraryRows.size() * 52);
        for (int i = 0; i < (int) libraryRows.size(); ++i)
        {
            auto& r = *libraryRows[i];
            auto line = juce::Rectangle<int>(0, i * 52, w, 52).reduced(2, 4);
            if (r.remove.getButtonText().isNotEmpty())
            {
                r.remove.setBounds(line.removeFromRight(104).reduced(0, 6));
                line.removeFromRight(8);
                r.use.setBounds(line.removeFromRight(76).reduced(0, 6));
                line.removeFromRight(10);
            }
            r.name.setBounds(line.removeFromTop(22));
            r.detail.setBounds(line.removeFromTop(20));
        }

        auto gen = generalCard.reduced(18, 12).withTrimmedTop(38);
        auto scaleRow = gen.removeFromTop(34);
        scaleLabel.setBounds(scaleRow.removeFromLeft(170));
        scaleBox.setBounds(scaleRow.removeFromLeft(130).reduced(0, 2));
        gen.removeFromTop(6);
        bleedToggle.setBounds(gen.removeFromTop(28).removeFromLeft(320).reduced(0, 2));
        ramToggle.setBounds(gen.removeFromTop(28).removeFromLeft(360).reduced(0, 2));
        loudnessToggle.setBounds(gen.removeFromTop(28).removeFromLeft(320).reduced(0, 2));
        streamingLabel.setBounds(gen.removeFromTop(18));
        gen.removeFromTop(2);
        auto btnRow = gen.removeFromTop(36);
        updates.setBounds(btnRow.removeFromLeft(200).reduced(0, 3));
        btnRow.removeFromLeft(10);
        donate.setBounds(btnRow.removeFromLeft(110).reduced(0, 3));
        btnRow.removeFromLeft(10);
        guideButton.setBounds(btnRow.removeFromLeft(180).reduced(0, 3));
        gen.removeFromTop(6);
        status.setBounds(gen.removeFromTop(22));
        about.setBounds(gen.removeFromTop(36));
    }

private:
    struct Row { juce::Label name, cc; juce::TextButton learn; };
    struct LibraryRow { juce::Label name, detail;
                        juce::TextButton use, remove; };
    void confirmRemove(juce::String id, juce::String name)
    {
        juce::AlertWindow::showOkCancelBox(
            juce::AlertWindow::WarningIcon, U("Remover kit importado"),
            U("Remover “") + name
                + U("” da biblioteca? O pack convertido é apagado; "
                    "o SFZ original seu não é tocado."),
            "Remover", "Cancelar", this,
            juce::ModalCallbackFunction::create([this, id, name](int result) {
                if (result != 1) return;
                juce::String error;
                if (sfzService.removeImported(id, error))
                {
                    if (st.importedKitId == id)
                    { st.importedKitId = {}; st.importedKitName = {}; }
                    libraryStatus.setText(U("“") + name + U("” removido."),
                                          juce::dontSendNotification);
                    refreshLibrary();
                    if (onLibraryChanged) onLibraryChanged();
                }
                else
                    libraryStatus.setText(error, juce::dontSendNotification);
            }));
    }
    void toggleLearn(int idx)
    {
        learning = (learning == idx ? -1 : idx);
        refreshLearnButtons();
        if (host.onMidiLearn) host.onMidiLearn(learning);
        status.setText(learning >= 0
            ? (host.hosted ? U("Aguardando CC… mova um controle MIDI.")
                           : U("Aguardando CC… mova um controle MIDI."))
            : "", juce::dontSendNotification);
    }
public:
    // Undo/A-B aplicou snapshot: reflete toggles do State.
    void syncFromState()
    {
        bleedToggle.setToggleState(st.preferBleed,
                                   juce::dontSendNotification);
        refreshLibrary();
    }
    // Reflete CCs aprendidos (host) nas linhas; chamado ao abrir a tela
    // e pelo timer do editor hospedado.
    void refreshCcLabels()
    {
        if (host.loadAllRam)
            ramToggle.setToggleState(host.loadAllRam(),
                                     juce::dontSendNotification);
        if (host.loudnessBalance)
            loudnessToggle.setToggleState(host.loudnessBalance(),
                                          juce::dontSendNotification);
        if (host.streamingStatus)
            streamingLabel.setText(host.streamingStatus(),
                                   juce::dontSendNotification);
        if (! host.midiCcForTarget) return;
        for (int i = 0; i < (int) rows.size(); ++i)
        {
            const int cc = host.midiCcForTarget(i);
            rows[i]->cc.setText(cc >= 0 ? "CC " + juce::String(cc) : U("—"),
                                juce::dontSendNotification);
        }
        const int waiting = host.midiLearnTarget ? host.midiLearnTarget() : -1;
        if (waiting != learning) { learning = waiting; refreshLearnButtons(); }
    }
private:
    void refreshLearnButtons()
    {
        for (int i = 0; i < (int) rows.size(); ++i)
        {
            rows[i]->learn.setButtonText(i == learning ? U("Aguardando CC…")
                                                               : "MIDI Learn");
            rows[i]->learn.setToggleState(i == learning,
                                                  juce::dontSendNotification);
        }
    }
    State& st;
    const HostCallbacks& host;
    sfz::SfzImportService& sfzService;
    std::function<void()> onImportRequested, onLibraryChanged;
    std::function<void(juce::String, juce::String)> onUseKit;
    std::function<void(juce::String, juce::String)> onStateChanged;
    std::function<void()> onDownloadRequested, onOnboardingRequested;
    juce::OwnedArray<Row> rows; int learning = -1;
    juce::OwnedArray<LibraryRow> libraryRows;
    std::vector<sfz::ImportedKitInfo> importedKits;
    juce::TextButton clearAll, updates, donate, importButton, bleedToggle,
        ramToggle, loudnessToggle, downloadButton, guideButton;
    juce::Label streamingLabel;
    juce::Label scaleLabel, status, about, libraryPath, libraryStatus;
    juce::ComboBox scaleBox;
    juce::Viewport libraryViewport;
    juce::Component libraryContent;
    juce::Rectangle<int> learnCard, libraryCard, generalCard;
};

// ------------------------------------------------------------- miniaturas
void PieceThumb::paintButton(juce::Graphics& g, bool highlighted, bool)
{
    auto r = getLocalBounds().toFloat().reduced(1.0f);
    paintGlass(g, r, 10.0f, getToggleState());
    if (highlighted && ! getToggleState())
    { g.setColour(juce::Colour(0x14ffffff)); g.fillRoundedRectangle(r, 10.0f); }
    if (sprite.isValid())
    {
        auto area = r.withTrimmedBottom(16.0f).reduced(3.0f);
        g.setColour(juce::Colour(0x2effffff));
        g.fillRoundedRectangle(area, 6.0f);
        g.drawImage(sprite, area, juce::RectanglePlacement::centred
                                      | juce::RectanglePlacement::onlyReduceInSize);
        g.setColour(getToggleState() ? amberSoft : inkDim);
        g.setFont(10.5f);
        g.drawText(displayName, r.removeFromBottom(15.0f),
                   juce::Justification::centred);
        return;
    }
    auto c = r.withTrimmedBottom(16.0f).getCentre();
    float rad = juce::jmin(r.getWidth(), r.getHeight() - 16.0f) * 0.34f;
    if (cymbal)
    {
        juce::ColourGradient bronze(juce::Colour(0xfff0c060), c.x - rad, c.y - rad,
                                    juce::Colour(0xff8a5c18), c.x + rad, c.y + rad, false);
        g.setGradientFill(bronze);
        g.fillEllipse(c.x - rad, c.y - rad * 0.42f, rad * 2, rad * 0.84f);
        g.setColour(juce::Colour(0x66000000));
        g.drawEllipse(c.x - rad * 0.62f, c.y - rad * 0.26f, rad * 1.24f, rad * 0.52f, 1.0f);
        g.setColour(juce::Colour(0xff5c3d10));
        g.fillEllipse(c.x - 3.0f, c.y - 3.0f, 6.0f, 6.0f);
    }
    else
    {
        auto shell = juce::Rectangle<float>(c.x - rad, c.y - rad * 0.25f,
                                            rad * 2, rad * 1.05f);
        juce::ColourGradient grad(shellColour.brighter(0.35f), shell.getTopLeft(),
                                  shellColour.darker(0.45f), shell.getBottomRight(), false);
        g.setGradientFill(grad);
        g.fillRoundedRectangle(shell, 4.0f);
        g.setColour(juce::Colour(0xffe8e0cc));           // pele porosa
        g.fillEllipse(c.x - rad, c.y - rad * 0.62f, rad * 2, rad * 0.74f);
        g.setColour(juce::Colour(0xff9a958a));           // aro cromado
        g.drawEllipse(c.x - rad, c.y - rad * 0.62f, rad * 2, rad * 0.74f, 1.6f);
        g.setColour(juce::Colour(0x2a000000));           // marca de baqueta
        g.fillEllipse(c.x - rad * 0.3f, c.y - rad * 0.38f, rad * 0.6f, rad * 0.26f);
    }
    g.setColour(getToggleState() ? amberSoft : inkDim);
    g.setFont(10.5f);
    g.drawText(displayName, r.removeFromBottom(15.0f),
               juce::Justification::centred);
}

// ----------------------------------------------------------------- editor
OpenDrumsEditor::OpenDrumsEditor()
{
    setLookAndFeel(&lnf);
    // Logo Yaguareté no topo, mesmo lugar nas quatro telas (escolha de
    // Gabriel no Mixer v5, estendida às demais).
    for (int i = 0; i < BinaryData::namedResourceListSize; ++i)
        if (juce::String(BinaryData::originalFilenames[i])
                == "logo-yaguarete.png")
        {
            int size = 0;
            auto* data = BinaryData::getNamedResource(
                BinaryData::namedResourceList[i], size);
            logoImage = juce::ImageFileFormat::loadFrom(data, (size_t) size);
        }
    brand.setText(U("YAGUARETÉ AUDIO  ·  OpenDrums"), juce::dontSendNotification);
    brand.setFont(juce::Font(13.0f, juce::Font::bold));
    brand.setColour(juce::Label::textColourId, ink);
    addAndMakeVisible(brand);

    presetLabel.setText("Preset", juce::dontSendNotification);
    presetLabel.setColour(juce::Label::textColourId, inkDim);
    presetLabel.setFont(11.5f);
    addAndMakeVisible(presetLabel);
    // Presets agrupados por kit INSTALADO (mesma regra do menu
    // esquerdo; rebuildPresetBox apos o KitPage existir e a cada
    // refresh da biblioteca). Id = kit*10 + indice + 1.
    presetBox.setTextWhenNothingSelected("Preset");
    presetBox.setTooltip(U("Preset de fábrica — clicar aplica o som e troca o kit se for de outro"));
    presetBox.onChange = [this] {
        const int id = presetBox.getSelectedId() - 1;
        if (id < 0) return;
        st.presetKit = id / 10;
        st.preset = id % 10;
        st.kit = st.presetKit;
        st.importedKitId = {}; st.importedKitName = {};
        appliedPresetKit = st.presetKit;
        appliedPreset = st.preset;
        if (hostCallbacks.onFactoryPreset)
            hostCallbacks.onFactoryPreset(st.presetKit, st.preset, true);
        else
            setStatusText(U("Preset: ")
                          + U(factoryPresetNames[st.presetKit][st.preset])
                          + U(" (esqueleto sem motor)"));
        noteStateChanged(U("Preset"), {});
    };
    addAndMakeVisible(presetBox);

    auto tabButton = [this](juce::TextButton& b, Tab t, int group)
    {
        b.setRadioGroupId(group);
        b.setClickingTogglesState(true);
        b.onClick = [this, t] { showTab(t); };
        addAndMakeVisible(b);
    };
    tabButton(tabKit, Tab::kit, 10);
    tabButton(tabGrooves, Tab::grooves, 10);
    tabButton(tabMixer, Tab::mixer, 10);
    tabButton(tabSettings, Tab::settings, 10);
    tabMixer.setEnabled(false);   // habilita quando o processor hospeda
    tabMixer.setTooltip(U("Mixer console SSL — disponível no plugin"));

    for (int i = 0; i < numRooms; ++i) roomBox.addItem(U(rooms[i]), i + 1);
    roomBox.setSelectedId(st.room + 1, juce::dontSendNotification);
    roomBox.onChange = [this] {
        st.room = roomBox.getSelectedId() - 1;
        if (kitPage) kitPage->sync();
        if (hostCallbacks.onRoom) hostCallbacks.onRoom(st.room);
        noteStateChanged(U("Troca de sala"), {});
    };
    addAndMakeVisible(roomBox);

    reverbKnob.setSliderStyle(juce::Slider::RotaryVerticalDrag);
    reverbKnob.setRange(0.0, 100.0, 1.0);
    reverbKnob.setValue(st.reverbMix * 100.0f, juce::dontSendNotification);
    reverbKnob.setTextBoxStyle(juce::Slider::NoTextBox, false, 0, 0);
    reverbKnob.setTooltip("Mix de reverb da sala (sem abrir o Mixer)");
    reverbKnob.onValueChange = [this] {
        st.reverbMix = (float) reverbKnob.getValue() / 100.0f;
        reverbLabel.setText("Reverb " + juce::String((int) reverbKnob.getValue()) + "%",
                            juce::dontSendNotification);
        if (hostCallbacks.onReverbMix)
            hostCallbacks.onReverbMix(st.reverbMix);
        noteStateChanged(U("Mix de reverb"), "reverbMix");
    };
    reverbKnob.onDragEnd = [this] { endHistoryGesture(); };
    addAndMakeVisible(reverbKnob);
    reverbLabel.setText("Reverb 35%", juce::dontSendNotification);
    reverbLabel.setFont(11.0f);
    reverbLabel.setColour(juce::Label::textColourId, amberSoft);
    reverbLabel.setJustificationType(juce::Justification::centred);
    addAndMakeVisible(reverbLabel);

    // Desfazer/refazer + Check for Updates (topo, ao lado do preset;
    // padrão Mr. M — visível em qualquer tela, pedido Gabriel v0.1.6).
    undoButton.setButtonText(U("↶"));
    redoButton.setButtonText(U("↷"));
    undoButton.onClick = [this] { undo(); };
    redoButton.onClick = [this] { redo(); };
    addAndMakeVisible(undoButton);
    addAndMakeVisible(redoButton);
    updatesButton.setButtonText("Check for Updates");
    updatesButton.setTooltip(U("Verificar atualização: procura versão "
                               "nova no GitHub (só ao clicar)"));
    updatesButton.onClick = [this] {
        updateui::checkForUpdates(this, &updatesButton); };
    addAndMakeVisible(updatesButton);

    auto stateChanged = [this](juce::String label, juce::String key) {
        noteStateChanged(std::move(label), std::move(key)); };
    auto gestureEnd = [this] { endHistoryGesture(); };
    kitPage = std::make_unique<KitPage>(st, sfzService,
                                        [this] { openImportWizard(); },
                                        hostCallbacks, stateChanged,
                                        gestureEnd,
                                        [this] { openKitDownload(); });
    groovesPage = std::make_unique<GroovesPage>(st, hostCallbacks,
                                                stateChanged, gestureEnd);
    settingsPage = std::make_unique<SettingsPage>(
        st, sfzService, [this] { openImportWizard(); },
        [this] { refreshImportedKits(); },
        [this](juce::String id, juce::String name) {
            selectImportedKit(id, name); showTab(Tab::kit);
        }, hostCallbacks, stateChanged,
        [this] { openKitDownload(); },
        [this] { showOnboarding(true); });
    addAndMakeVisible(*kitPage);
    rebuildPresetBox();
    addChildComponent(*groovesPage);
    addChildComponent(*settingsPage);
    // Assistente SFZ por cima de tudo (overlay modal glass).
    wizard.onFinished = [this](sfz::ImportedKitInfo kit, bool useNow) {
        refreshImportedKits();
        if (useNow) { selectImportedKit(kit.id, kit.name); showTab(Tab::kit); }
    };
    addChildComponent(wizard);
    // Banner de aviso de kit (lastKitWarning do processor): faixa âmbar
    // sob a barra superior, escondida sem aviso. Por cima das páginas,
    // abaixo do assistente modal.
    kitWarningBanner.setFont(juce::Font(13.0f, juce::Font::bold));
    kitWarningBanner.setColour(juce::Label::textColourId,
                               juce::Colour(0xffffd9a0));
    kitWarningBanner.setColour(juce::Label::backgroundColourId,
                               juce::Colour(0xf23a2408));
    kitWarningBanner.setJustificationType(juce::Justification::centred);
    addChildComponent(kitWarningBanner);
    // Baixar kits + guia de primeira abertura: overlays acima das
    // páginas e do banner; guia por cima de tudo na 1ª abertura.
    downloadPanel.onFinished = [this](std::vector<kitdl::JobResult> results) {
        int ok = 0;
        for (auto& r : results) if (r.error.isEmpty()) ++ok;
        if (ok > 0)
            setStatusText(juce::String(ok)
                          + U(" kit(s) baixado(s) — selecione no menu "
                              "de kits instalados."));
        refreshImportedKits();
    };
    // Fechar a tela de download relê o disco: kit que o assistente
    // instalou (Win/Mac) entra no menu sem reabrir o plugin.
    downloadPanel.onClosed = [this] { refreshImportedKits(); };
    addChildComponent(downloadPanel);
    addChildComponent(onboarding);
    wizard.toFront(false);
    downloadPanel.toFront(false);
    onboarding.toFront(false);
    // Baseline do histórico depois das páginas (Grooves fixa a
    // variante padrão no State ao construir).
    historyBaseline = st;
    refreshHistoryButtons();
    setSize(baseWidth, baseHeight);
    showTab(Tab::kit);
    onboarding.maybeShow();   // só na primeira abertura (prefs)
}

OpenDrumsEditor::~OpenDrumsEditor() { setLookAndFeel(nullptr); }

void OpenDrumsEditor::showTab(Tab t)
{
    tab = t;
    kitPage->setVisible(t == Tab::kit);
    groovesPage->setVisible(t == Tab::grooves);
    if (mixerPage) mixerPage->setVisible(t == Tab::mixer);
    settingsPage->setVisible(t == Tab::settings);
    if (t == Tab::settings) settingsPage->refreshCcLabels();
    tabKit.setToggleState(t == Tab::kit, juce::dontSendNotification);
    tabGrooves.setToggleState(t == Tab::grooves, juce::dontSendNotification);
    tabMixer.setToggleState(t == Tab::mixer, juce::dontSendNotification);
    tabSettings.setToggleState(t == Tab::settings, juce::dontSendNotification);
    // Knob de mix de reverb ao lado do seletor de sala, na tela Kit
    // (pedido de Gabriel); nas outras telas a sala continua visível.
    reverbKnob.setVisible(t == Tab::kit);
    reverbLabel.setVisible(t == Tab::kit);
    resized(); repaint();
}

void OpenDrumsEditor::setKitRoom(int kit, int room)
{
    // Acerto direto (screenshot/selftest/host): sincroniza a baseline
    // sem virar entrada de desfazer.
    st.kit = kit; st.room = room;
    roomBox.setSelectedId(room + 1, juce::dontSendNotification);
    kitPage->sync();
    historyBaseline = st;
}
KitScene& OpenDrumsEditor::kitScene() { return kitPage->kitScene(); }
void OpenDrumsEditor::selectPiece(int p) { kitPage->selectPiece(p); }
void OpenDrumsEditor::setAuditionEnabled(bool e) { kitPage->setAuditionEnabled(e); }
void OpenDrumsEditor::auditionPiece(int p, int zone, int vel)
{ kitPage->audition(p, zone, vel); }

void OpenDrumsEditor::openImportWizard()
{
    sfzChooser = std::make_unique<juce::FileChooser>(
        U("Escolha o drum kit SFZ"), juce::File(), "*.sfz");
    sfzChooser->launchAsync(
        juce::FileBrowserComponent::openMode
            | juce::FileBrowserComponent::canSelectFiles,
        [this](const juce::FileChooser& chooser) {
            auto file = chooser.getResult();
            if (file != juce::File()) openImportWizardForFile(file);
        });
}

void OpenDrumsEditor::openImportWizardForFile(juce::File file)
{
    sfzService.analyse(file,
        [this](sfz::ImportPlan plan, juce::String error) {
            if (error.isNotEmpty())
            {
                juce::AlertWindow::showMessageBoxAsync(
                    juce::AlertWindow::WarningIcon,
                    U("Não deu para analisar o SFZ"), error);
                return;
            }
            wizard.setBounds(getLocalBounds());
            wizard.openWithPlan(std::move(plan));
        });
}

void OpenDrumsEditor::refreshImportedKits()
{
    kitPage->refreshImportedKits();
    rebuildPresetBox();
    settingsPage->refreshLibrary();
}

void OpenDrumsEditor::rebuildPresetBox()
{
    // Só presets do kit selecionado (pedido Gabriel, 31/12/2026).
    presetBox.clear(juce::dontSendNotification);
    if (st.importedKitId.isNotEmpty())
    {
        presetBox.addItem(U("Sem presets de fábrica (kit importado)"), 1);
        presetBox.setSelectedId(1, juce::dontSendNotification);
        presetBox.setEnabled(false);
        return;
    }
    presetBox.setEnabled(true);
    const int k = juce::jlimit(0, numKits - 1, st.kit);
    for (int i = 0; i < factoryPresetCount[k]; ++i)
        presetBox.addItem(U(factoryPresetNames[k][i]), k * 10 + i + 1);
    const int sel = st.presetKit == k ? k * 10 + st.preset + 1
                                      : k * 10 + 1;
    presetBox.setSelectedId(sel, juce::dontSendNotification);
}

void OpenDrumsEditor::selectImportedKit(juce::String id, juce::String name)
{
    st.importedKitId = id;
    st.importedKitName = name;
    kitPage->sync();
    settingsPage->refreshLibrary();
    if (hostCallbacks.onImportedKit) hostCallbacks.onImportedKit(id, name);
    noteStateChanged(U("Kit importado"), {});
}

void OpenDrumsEditor::setHostCallbacks(HostCallbacks callbacks)
{
    hostCallbacks = std::move(callbacks);
    repaint();
}

void OpenDrumsEditor::setMixerPage(std::unique_ptr<juce::Component> page)
{
    mixerPage = std::move(page);
    if (mixerPage)
    {
        addChildComponent(*mixerPage);
        tabMixer.setEnabled(true);
        tabMixer.setTooltip(U("Mixer console SSL 9000"));
    }
    resized();
}

void OpenDrumsEditor::syncFromHost(int kitIndex, juce::String importedId,
                                   juce::String importedName, int room,
                                   float reverbMix01, bool resetHistory)
{
    if (kitIndex >= 0 && kitIndex < numKits) st.kit = kitIndex;
    st.importedKitId = std::move(importedId);
    st.importedKitName = std::move(importedName);
    st.room = juce::jlimit(0, numRooms - 1, room);
    st.reverbMix = juce::jlimit(0.0f, 1.0f, reverbMix01);
    roomBox.setSelectedId(st.room + 1, juce::dontSendNotification);
    presetBox.setSelectedId(st.presetKit * 10 + st.preset + 1,
                            juce::dontSendNotification);
    reverbKnob.setValue(st.reverbMix * 100.0f, juce::dontSendNotification);
    reverbLabel.setText("Reverb " + juce::String((int) (st.reverbMix * 100))
                            + "%", juce::dontSendNotification);
    kitPage->sync();
    settingsPage->refreshLibrary();
    appliedPresetKit = st.presetKit;
    appliedPreset = st.preset;
    if (resetHistory)
    {
        // Estado vindo da DAW: histórico recomeça dele. Clique em
        // preset (resetHistory=false) entra no desfazer.
        undoHistory.clear();
        historyBaseline = st;
    }
    refreshHistoryButtons();
}

void OpenDrumsEditor::setStatusText(juce::String text)
{
    kitPage->setStatusText(std::move(text));
}

void OpenDrumsEditor::nextKit()
{
    // Só kits instalados (mesma regra do menu esquerdo).
    const auto& installed = kitPage->installedKitIndices();
    if (! installed.empty())
    {
        int next = installed.front();
        for (int idx : installed)
            if (idx > st.kit) { next = idx; break; }
        st.kit = next;
    }
    else
        st.kit = 0;   // Studio incluso
    st.importedKitId = {}; st.importedKitName = {};
    kitPage->sync();
    if (hostCallbacks.onFactoryKit) hostCallbacks.onFactoryKit(st.kit);
    noteStateChanged(U("Troca de kit"), {});
}

void OpenDrumsEditor::nextRoom()
{
    st.room = (st.room + 1) % numRooms;
    roomBox.setSelectedId(st.room + 1, juce::dontSendNotification);
    kitPage->sync();
    if (hostCallbacks.onRoom) hostCallbacks.onRoom(st.room);
    noteStateChanged(U("Troca de sala"), {});
}

void OpenDrumsEditor::toggleGroovePlaying() { groovesPage->togglePlaying(); }
void OpenDrumsEditor::refreshSettingsCc() { settingsPage->refreshCcLabels(); }

void OpenDrumsEditor::setKitWarning(juce::String warning)
{
    kitWarningText = std::move(warning);
    kitWarningBanner.setText(kitWarningText.isEmpty()
                                 ? juce::String()
                                 : U("⚠ ") + kitWarningText,
                             juce::dontSendNotification);
    kitWarningBanner.setVisible(kitWarningText.isNotEmpty());
    resized();
    if (kitWarningText.isNotEmpty()) kitWarningBanner.toFront(false);
    wizard.toFront(false);   // assistente modal continua por cima
    downloadPanel.toFront(false);
    onboarding.toFront(false);
    repaint();
}

void OpenDrumsEditor::refreshFromState()
{
    applyingState = true;
    roomBox.setSelectedId(st.room + 1, juce::dontSendNotification);
    presetBox.setSelectedId(st.presetKit * 10 + st.preset + 1,
                                juce::dontSendNotification);
    reverbKnob.setValue(st.reverbMix * 100.0f, juce::sendNotificationSync);
    kitPage->sync(); groovesPage->sync(); settingsPage->syncFromState();
    applyingState = false;
    historyBaseline = st;
    refreshHistoryButtons();
}

// ------------------------------------------- histórico / overlays
void OpenDrumsEditor::noteStateChanged(juce::String label,
                                       juce::String coalesceKey)
{
    rebuildPresetBox();
    if (applyingState) return;
    undoHistory.noteChanged(historyBaseline, st, label, coalesceKey);
    historyBaseline = st;
    refreshHistoryButtons();
}
void OpenDrumsEditor::endHistoryGesture() { undoHistory.endGesture(); }

void OpenDrumsEditor::refreshHistoryButtons()
{
    undoButton.setEnabled(undoHistory.canUndo());
    redoButton.setEnabled(undoHistory.canRedo());
    undoButton.setTooltip(undoHistory.canUndo()
        ? U("Desfazer: ") + undoHistory.undoLabel() + " (Ctrl+Z)"
        : U("Desfazer (nada p/ desfazer)"));
    redoButton.setTooltip(undoHistory.canRedo()
        ? U("Refazer: ") + undoHistory.redoLabel() + " (Ctrl+Shift+Z)"
        : U("Refazer (nada p/ refazer)"));
}

void OpenDrumsEditor::syncTopBarFromState()
{
    roomBox.setSelectedId(st.room + 1, juce::dontSendNotification);
    presetBox.setSelectedId(st.presetKit * 10 + st.preset + 1,
                                juce::dontSendNotification);
    reverbKnob.setValue(st.reverbMix * 100.0f, juce::dontSendNotification);
    reverbLabel.setText("Reverb " + juce::String((int) (st.reverbMix * 100))
                            + "%", juce::dontSendNotification);
}

void OpenDrumsEditor::notifyHostFullState()
{
    const bool presetChanged = st.presetKit != appliedPresetKit
                               || st.preset != appliedPreset;
    if (presetChanged && hostCallbacks.onFactoryPreset)
    {
        appliedPresetKit = st.presetKit;
        appliedPreset = st.preset;
        hostCallbacks.onFactoryPreset(st.presetKit, st.preset, false);
        // O preset ja carregou o kit dele (com as trocas de peca);
        // so carrega outro kit se o snapshot pede kit diferente.
        if (st.importedKitId.isEmpty() && st.kit == st.presetKit)
        {
            if (hostCallbacks.onRoom) hostCallbacks.onRoom(st.room);
            if (hostCallbacks.onReverbMix)
                hostCallbacks.onReverbMix(st.reverbMix);
            if (hostCallbacks.onPieceParams)
                for (int i = 0; i < numPieces; ++i)
                    hostCallbacks.onPieceParams(i, st.pieceVolume[i],
                                                st.pieceTuning[i]);
            if (hostCallbacks.onBleedPreference)
                hostCallbacks.onBleedPreference(st.preferBleed);
            if (hostCallbacks.onGrooveParams)
                hostCallbacks.onGrooveParams(st.grooveBpm, st.velocity,
                                             st.humanize, st.swing);
            return;
        }
    }
    if (st.importedKitId.isNotEmpty())
    { if (hostCallbacks.onImportedKit)
          hostCallbacks.onImportedKit(st.importedKitId, st.importedKitName); }
    else if (hostCallbacks.onFactoryKit)
        hostCallbacks.onFactoryKit(st.kit);
    if (hostCallbacks.onRoom) hostCallbacks.onRoom(st.room);
    if (hostCallbacks.onReverbMix) hostCallbacks.onReverbMix(st.reverbMix);
    if (hostCallbacks.onPieceParams)
        for (int i = 0; i < numPieces; ++i)
            hostCallbacks.onPieceParams(i, st.pieceVolume[i],
                                        st.pieceTuning[i]);
    if (hostCallbacks.onSwapChanged) hostCallbacks.onSwapChanged();
    if (hostCallbacks.onBleedPreference)
        hostCallbacks.onBleedPreference(st.preferBleed);
    if (hostCallbacks.onGrooveParams)
        hostCallbacks.onGrooveParams(st.grooveBpm, st.velocity,
                                     st.humanize, st.swing);
}

void OpenDrumsEditor::applyStateFromHistory(const State& snapshot,
                                            juce::String status)
{
    applyingState = true;
    history::applySnapshot(st, snapshot);
    syncTopBarFromState();
    kitPage->sync();
    groovesPage->sync();
    settingsPage->syncFromState();
    applyingState = false;
    historyBaseline = st;
    notifyHostFullState();
    refreshHistoryButtons();
    if (status.isNotEmpty()) setStatusText(std::move(status));
    repaint();
}

bool OpenDrumsEditor::undo()
{
    State out;
    const auto label = undoHistory.undoLabel();
    if (! undoHistory.undo(st, out)) return false;
    applyStateFromHistory(out, U("Desfeito: ") + label);
    return true;
}
bool OpenDrumsEditor::redo()
{
    State out;
    const auto label = undoHistory.redoLabel();
    if (! undoHistory.redo(st, out)) return false;
    applyStateFromHistory(out, U("Refeito: ") + label);
    return true;
}


void OpenDrumsEditor::openKitDownload()
{
    downloadPanel.setBounds(getLocalBounds());
    downloadPanel.open();
}
void OpenDrumsEditor::showOnboarding(bool force)
{
    onboarding.setBounds(getLocalBounds());
    onboarding.maybeShow(force);
}

bool OpenDrumsEditor::keyPressed(const juce::KeyPress& key)
{
    // Só com foco na interface (não rouba tecla da DAW sem foco);
    // campo de texto focado mantém o desfazer dele.
    if (dynamic_cast<juce::TextEditor*>(
            juce::Component::getCurrentlyFocusedComponent()) != nullptr)
        return false;
    const auto mods = key.getModifiers();
    if (mods.isCommandDown() || mods.isCtrlDown())
    {
        const auto code = key.getKeyCode();
        if (code == 'z' || code == 'Z')
            return mods.isShiftDown() ? redo() : undo();
        if (code == 'y' || code == 'Y')
            return redo();
    }
    return false;
}

void OpenDrumsEditor::paint(juce::Graphics& g)
{
    g.setColour(juce::Colour(0xff0c0c10)); g.fillAll();
    auto top = getLocalBounds().removeFromTop(56);
    g.setColour(juce::Colour(0xe6121216)); g.fillRect(top);
    g.setColour(glassLine);
    g.drawHorizontalLine(55, 0.0f, (float) getWidth());
    auto foot = getLocalBounds().removeFromBottom(24);
    g.setColour(juce::Colour(0xf21a1408)); g.fillRect(foot);
    g.setColour(amber);
    g.drawHorizontalLine(foot.getY(), 0.0f, (float) getWidth());
    g.setFont(juce::Font(11.5f, juce::Font::bold));
    g.drawText(U("OpenDrums v" OPENDRUMS_VERSION_STRING
                 " · Yaguareté Audio"),
               foot, juce::Justification::centred);
    if (logoImage.isValid())
        g.drawImage(logoImage,
                    juce::Rectangle<float>(10.0f, 6.0f, 36.0f, 44.0f),
                    juce::RectanglePlacement::centred
                        | juce::RectanglePlacement::onlyReduceInSize);
}

void OpenDrumsEditor::resized()
{
    auto b = getLocalBounds();
    auto top = b.removeFromTop(56).reduced(10, 8);
    top.removeFromLeft(38); // logo desenhada no paint
    brand.setBounds(top.removeFromLeft(176));
    presetLabel.setBounds(top.removeFromLeft(42));
    presetBox.setBounds(top.removeFromLeft(148).reduced(0, 4));
    top.removeFromLeft(8);
    undoButton.setBounds(top.removeFromLeft(34).reduced(1, 4));
    redoButton.setBounds(top.removeFromLeft(34).reduced(1, 4));
    top.removeFromLeft(8);
    updatesButton.setBounds(top.removeFromLeft(168).reduced(1, 4));
    // direita: seletor de sala + knob de reverb ao lado
    auto right = top.removeFromRight(276);
    roomBox.setBounds(right.removeFromLeft(172).reduced(0, 4));
    right.removeFromLeft(8);
    reverbKnob.setBounds(right.removeFromLeft(44));
    reverbLabel.setBounds(right.removeFromLeft(52));
    // abas centradas no espaço restante (encolhem em janela estreita)
    int tabW = juce::jlimit(76, 104, (top.getWidth() - 18) / 4);
    int total = tabW * 4 + 18;
    auto tabs = top.withSizeKeepingCentre(total, top.getHeight());
    for (auto* btn : { &tabKit, &tabGrooves, &tabMixer, &tabSettings })
        btn->setBounds(tabs.removeFromLeft(tabW).reduced(3, 4));
    b.removeFromBottom(24);
    pageArea = b;
    if (kitWarningBanner.isVisible())
        kitWarningBanner.setBounds(b.removeFromTop(30));
    wizard.setBounds(getLocalBounds());
    downloadPanel.setBounds(getLocalBounds());
    onboarding.setBounds(getLocalBounds());
    kitPage->setBounds(b);
    groovesPage->setBounds(b);
    if (mixerPage) mixerPage->setBounds(b);
    settingsPage->setBounds(b);
}
} // namespace od
