#include "KitScene.h"
#include "BinaryData.h"
#include <cmath>

namespace od
{
// Variantes de caixa com sprite real (recorte das cenas dos kits com a
// máscara alfa do sprite da prova). Frankensnare ainda não tem sprite.
static const char* snareVariantFiles[] = {
    "snare.png", "snare-arena.png", "snare-vintage.png", "snare-garage.png",
    "snare-naked.png", "snare-metal.png", "snare-jazz.png" };

// Articulação do pack Studio por slot×zona (kit.json do pack; overhead).
// tom2 é slot vazio no pack -> sem arquivo (fallback nomeado no KitPage).
struct ArtRow { const char* art; const char* file; };
static const ArtRow artTable[numPieces][3] = {
    { { "hit", "kick-hit-v085-105-t01-overhead.flac" }, {}, {} },
    { { "hit", "snare-hit-v096-111-t01-overhead.flac" },
      { "rimshot", "snare-rimshot-v096-127-t01-overhead.flac" },
      { "sidestick", "snare-sidestick-v077-101-t01-overhead.flac" } },
    { { "hit", "tom1-hit-v085-105-t01-overhead.flac" },
      { "whisker", "tom1-whisker-v077-101-t01-overhead.flac" }, {} },
    { { "", "" }, { "", "" }, {} },                       // tom2: sem sample
    { { "hit", "floor1-hit-v085-105-t01-overhead.flac" },
      { "whisker", "floor1-whisker-v077-101-t01-overhead.flac" }, {} },
    { { "hit", "floor2-hit-v085-105-t01-overhead.flac" },
      { "whisker", "floor2-whisker-v077-101-t01-overhead.flac" }, {} },
    { { "closed-tip", "hihat-closed-tip-v085-105-t01-overhead.flac" },
      { "closed", "hihat-closed-v077-101-t01-overhead.flac" },
      { "open", "hihat-open-v077-101-t01-overhead.flac" } },
    { { "tip", "crash1-tip-v077-101-t01-overhead.flac" },
      { "hit", "crash1-hit-v096-127-t01-overhead.flac" },
      { "hit", "crash1-hit-v096-127-t01-overhead.flac" } },
    { { "tip", "crash2-tip-v077-101-t01-overhead.flac" },
      { "hit", "crash2-hit-v077-101-t01-overhead.flac" },
      { "hit", "crash2-hit-v077-101-t01-overhead.flac" } },
    { { "bell", "ride-bell-v077-101-t01-overhead.flac" },
      { "hit", "ride-hit-v077-101-t01-overhead.flac" },
      { "shank", "ride-shank-v077-101-t01-overhead.flac" } },
};
juce::String auditionFileFor(int piece, int zone)
{
    if (piece < 0 || piece >= numPieces || zone < 0 || zone > 2) return {};
    return artTable[piece][zone].file;
}
juce::String articulationFor(int piece, int zone)
{
    if (piece < 0 || piece >= numPieces || zone < 0 || zone > 2) return {};
    return artTable[piece][zone].art;
}

KitScene::KitScene(State& s) : st(s)
{
    loadAssets();
    hitStart.fill(-100.0);
    setMouseCursor(juce::MouseCursor::NormalCursor);
    syncFromState();
}

juce::Image KitScene::imageNamed(const juce::String& filename) const
{
    auto it = images.find(filename);
    return it != images.end() ? it->second : juce::Image();
}

void KitScene::loadAssets()
{
    // BinaryData: mapa nome original -> imagem (sem depender do mangling).
    for (int i = 0; i < BinaryData::namedResourceListSize; ++i)
    {
        int size = 0;
        auto* data = BinaryData::getNamedResource(BinaryData::namedResourceList[i], size);
        juce::String original(BinaryData::originalFilenames[i]);
        if (data == nullptr) continue;
        if (original.endsWith(".json"))
        {
            auto parsed = juce::JSON::parse(juce::String::fromUTF8(data, size));
            auto* slotsObj = parsed.getProperty("slots", {}).getDynamicObject();
            if (slotsObj == nullptr) continue;
            for (int p = 0; p < numPieces; ++p)
            {
                auto slot = slotsObj->getProperty(pieces[p].slot);
                auto off = slot.getProperty("offsetFracaoCanvas", {});
                auto tam = slot.getProperty("tamanhoFracaoCanvas", {});
                auto cen = slot.getProperty("centroFracaoCanvas", {});
                auto rai = slot.getProperty("raioFracaoCanvas", {});
                slots[(size_t) p].rect = { (float) off[0], (float) off[1],
                                           (float) tam[0], (float) tam[1] };
                slots[(size_t) p].centre = { (float) cen[0], (float) cen[1] };
                slots[(size_t) p].radius = { (float) rai[0], (float) rai[1] };
                slots[(size_t) p].z = (int) slot.getProperty("z", 0);
            }
        }
        else
        {
            auto img = juce::ImageCache::getFromMemory(data, size);
            if (img.isValid()) images[original] = img;
        }
    }
    for (int p = 0; p < numPieces; ++p)
        slots[(size_t) p].sprite = imageNamed(juce::String(pieces[p].slot) + ".png");
    for (int i = 0; i < 7; ++i)
        snareVariants[(size_t) i] = imageNamed(snareVariantFiles[i]);
}

void KitScene::syncFromState()
{
    // Cena vigente: kit na Sala Grande ou Studio na sala; cruzamento sem
    // render vira placeholder nomeado (nunca imagem inventada).
    // Kit importado não tem render próprio: cena da sala (Studio) como
    // fundo genérico nomeado no chip/tag — acabamento genérico.
    if (st.importedKitId.isNotEmpty())
    {
        currentScene = st.room == defaultRoom
            ? "kit-studio.jpg"
            : "sala-" + juce::String(roomIds[st.room]) + ".jpg";
        placeholder = false;
    }
    else if (st.room == defaultRoom)
    {
        currentScene = "kit-" + juce::String(kits[st.kit].id) + ".jpg";
        placeholder = false;
    }
    else if (st.kit == 0)
    {
        currentScene = "sala-" + juce::String(roomIds[st.room]) + ".jpg";
        placeholder = false;
    }
    else
    {
        currentScene = "sala-" + juce::String(roomIds[st.room]) + ".jpg";
        placeholder = true;
    }
    sceneImage = imageNamed(currentScene);
    repaint();
}

juce::Image KitScene::spriteFor(int piece) const
{
    if (piece == 1 && st.snareVariant > 0 && st.snareVariant < 7)
        return snareVariants[(size_t) st.snareVariant];
    return slots[(size_t) piece].sprite;
}

juce::Rectangle<float> KitScene::slotRectCanvas(int piece) const
{
    auto r = slots[(size_t) piece].rect;
    if (piece == 6 && st.hihat20)   // 20"/14" em torno do centro (spec §5)
        r = r.withSizeKeepingCentre(r.getWidth() * 20.0f / 14.0f,
                                    r.getHeight() * 20.0f / 14.0f);
    return r;
}

KitHit KitScene::hitTestCanvas(float fx, float fy) const
{
    KitHit best;
    int bestZ = -1;
    for (int p = 0; p < numPieces; ++p)
    {
        auto r = slotRectCanvas(p);
        if (! r.contains(fx, fy)) continue;
        auto img = spriteFor(p);
        if (! img.isValid()) continue;
        int px = juce::jlimit(0, img.getWidth() - 1,
                              (int) ((fx - r.getX()) / r.getWidth() * img.getWidth()));
        int py = juce::jlimit(0, img.getHeight() - 1,
                              (int) ((fy - r.getY()) / r.getHeight() * img.getHeight()));
        if (img.getPixelAt(px, py).getAlpha() <= 89) continue;  // limiar 0,35
        if (slots[(size_t) p].z <= bestZ) continue;
        auto c = slots[(size_t) p].centre;
        auto rad = slots[(size_t) p].radius;
        if (p == 6 && st.hihat20) rad *= 20.0f / 14.0f;
        float rn = std::sqrt(std::pow((fx - c.x) / rad.x, 2.0f)
                             + std::pow((fy - c.y) / rad.y, 2.0f));
        int zone = 0;
        if (pieces[p].cymbal)
            zone = rn < 0.28f ? 0 : (rn < 0.85f ? 1 : 2);
        else if (pieces[p].numZones == 3)
            zone = rn < 0.62f ? 0 : (rn < 0.88f ? 1 : 2);
        else if (pieces[p].numZones == 2)
            zone = rn < 0.80f ? 0 : 1;
        best = { p, zone, rn };
        bestZ = slots[(size_t) p].z;
    }
    return best;
}

juce::Point<float> KitScene::canvasToLocal(float fx, float fy) const
{
    float scale = juce::jmax(getWidth() / 1280.0f, getHeight() / 720.0f);
    float dw = 1280.0f * scale, dh = 720.0f * scale;
    return { (getWidth() - dw) * 0.5f + fx * dw,
             (getHeight() - dh) * 0.5f + fy * dh };
}

double KitScene::nowSeconds() const
{
    return frozenNow >= 0.0 ? frozenNow
                            : juce::Time::getMillisecondCounterHiRes() * 0.001;
}

double KitScene::animValue(int piece, double t) const
{
    // Transform de batida (spec §6): prato balança, tambor pulsa.
    if (t < 0.0 || t > 1.2) return 0.0;
    float vel = (float) hitVelocity[(size_t) piece] / 127.0f;
    if (pieces[piece].cymbal)
    {
        double maxAngle = (piece == 9 ? 0.017 : 0.044) * (0.4 + 0.6 * vel);
        return maxAngle * std::sin(2.0 * juce::MathConstants<double>::pi * 3.2 * t)
               * std::exp(-3.0 * t);
    }
    if (t < 0.09) return 0.015 * std::sin(juce::MathConstants<double>::pi * t / 0.09);
    return 0.004 * std::sin(2.0 * juce::MathConstants<double>::pi * 9.0 * (t - 0.09))
           * std::exp(-14.0 * (t - 0.09));
}

void KitScene::triggerHit(int piece, int velocity)
{
    frozenNow = -1.0;
    hitStart[(size_t) piece] = nowSeconds();
    hitVelocity[(size_t) piece] = velocity;
    startTimerHz(60);
    repaint();
}

void KitScene::freezeHitAt(int piece, int velocity, double phaseSeconds)
{
    hitVelocity[(size_t) piece] = velocity;
    frozenNow = 1000.0;
    hitStart[(size_t) piece] = frozenNow - phaseSeconds;
    stopTimer();
    repaint();
}

void KitScene::timerCallback()
{
    bool any = false;
    for (int p = 0; p < numPieces; ++p)
        if (nowSeconds() - hitStart[(size_t) p] < 1.2) any = true;
    repaint();
    if (! any) stopTimer();
}

void KitScene::mouseMove(const juce::MouseEvent& e)
{
    float scale = juce::jmax(getWidth() / 1280.0f, getHeight() / 720.0f);
    float dw = 1280.0f * scale, dh = 720.0f * scale;
    float fx = (e.position.x - (getWidth() - dw) * 0.5f) / dw;
    float fy = (e.position.y - (getHeight() - dh) * 0.5f) / dh;
    auto hit = hitTestCanvas(fx, fy);
    if (hit.piece != hover) { hover = hit.piece; repaint(); }
    setMouseCursor(hit.piece >= 0 ? juce::MouseCursor::PointingHandCursor
                                  : juce::MouseCursor::NormalCursor);
}

void KitScene::mouseExit(const juce::MouseEvent&)
{
    hover = -1;
    repaint();
}

void KitScene::mouseDown(const juce::MouseEvent& e)
{
    float scale = juce::jmax(getWidth() / 1280.0f, getHeight() / 720.0f);
    float dw = 1280.0f * scale, dh = 720.0f * scale;
    float fx = (e.position.x - (getWidth() - dw) * 0.5f) / dw;
    float fy = (e.position.y - (getHeight() - dh) * 0.5f) / dh;
    auto hit = hitTestCanvas(fx, fy);
    if (hit.piece < 0) return;                    // fundo não audiciona
    int velocity = hit.zone == 0 ? 112 : (hit.zone == 1 ? 100 : 92);
    if (onSelect) onSelect(hit.piece);
    triggerHit(hit.piece, velocity);
    if (onAudition) onAudition(hit.piece, hit.zone, velocity);
}

void KitScene::paint(juce::Graphics& g)
{
    auto b = getLocalBounds().toFloat();
    g.setColour(juce::Colour(0xff0c0c10));
    g.fillRect(b);
    float scale = juce::jmax(b.getWidth() / 1280.0f, b.getHeight() / 720.0f);
    float dw = 1280.0f * scale, dh = 720.0f * scale;
    juce::Rectangle<float> dest((b.getWidth() - dw) * 0.5f,
                                (b.getHeight() - dh) * 0.5f, dw, dh);
    {
        juce::Graphics::ScopedSaveState save(g);
        g.reduceClipRegion(getLocalBounds());
        if (sceneImage.isValid())
            g.drawImage(sceneImage, dest, juce::RectanglePlacement::fillDestination);

        auto drawSprite = [&](int p, juce::AffineTransform extra, float alpha,
                              bool tint)
        {
            auto img = spriteFor(p);
            if (! img.isValid()) return;
            auto r = slotRectCanvas(p);
            auto local = juce::Rectangle<float>(
                dest.getX() + r.getX() * dw, dest.getY() + r.getY() * dh,
                r.getWidth() * dw, r.getHeight() * dh);
            auto transform = juce::AffineTransform::scale(
                                 local.getWidth() / img.getWidth(),
                                 local.getHeight() / img.getHeight())
                                 .translated(local.getX(), local.getY())
                                 .followedBy(extra);
            if (tint) g.setColour(amber.withAlpha(alpha));
            else g.setOpacity(alpha);
            g.drawImageTransformed(img, transform, tint);
            g.setOpacity(1.0f);
        };

        // Peça trocada cobre a original da cena (sprite por cima, z-order).
        if (st.snareVariant > 0)
            drawSprite(1, {}, 1.0f, false);
        if (st.hihat20)
            drawSprite(6, {}, 1.0f, false);

        double now = nowSeconds();
        for (int p = 0; p < numPieces; ++p)
        {
            double t = now - hitStart[(size_t) p];
            if (t < 0.0 || t > 1.2) continue;
            double v = animValue(p, t);
            auto c = canvasToLocal(slots[(size_t) p].centre.x,
                                   slots[(size_t) p].centre.y);
            juce::AffineTransform extra;
            if (pieces[p].cymbal && p != 6)
                extra = juce::AffineTransform::rotation((float) v, c.x, c.y)
                            .followedBy(juce::AffineTransform::scale(1.02f, 1.02f, c.x, c.y));
            else if (p == 6)
                extra = juce::AffineTransform::translation(0.0f,
                            (float) (3.0 * std::exp(-9.0 * t)
                                     * std::sin(juce::MathConstants<double>::pi
                                                * juce::jmin(t / 0.12, 1.0))));
            else
                extra = juce::AffineTransform::scale(1.0f + (float) v,
                                                     1.0f + (float) v, c.x, c.y);
            drawSprite(p, extra, 1.0f, false);
            if (t < 0.16)   // brilho breve na pele/prato
                drawSprite(p, extra, (float) (0.20 * (1.0 - t / 0.16)), true);
        }

        // Hover/seleção: silhueta alfa tingida leve + contorno da pele.
        // (Uma vez por peça: tinte duplo fazia a caixa parecer trocada.)
        for (int p = 0; p < numPieces; ++p)
        {
            bool isHover = (p == hover), isSelected = (p == st.piece);
            if (! isHover && ! isSelected) continue;
            drawSprite(p, {}, isHover ? 0.10f : 0.05f, true);
            auto c = canvasToLocal(slots[(size_t) p].centre.x,
                                   slots[(size_t) p].centre.y);
            auto rad = slots[(size_t) p].radius;
            if (p == 6 && st.hihat20) rad *= 20.0f / 14.0f;
            juce::Rectangle<float> ring(c.x - rad.x * dw, c.y - rad.y * dh,
                                        rad.x * dw * 2, rad.y * dh * 2);
            g.setColour(amber.withAlpha(isHover ? 0.95f : 0.55f));
            g.drawEllipse(ring, isHover ? 2.0f : 1.4f);
        }
    }

    // Chip kit·sala + avisos nomeados (nenhuma screenshot sem rótulo).
    auto chip = juce::Rectangle<float>(16.0f, 14.0f,
        st.importedKitId.isNotEmpty() ? 440.0f : 340.0f, 30.0f);
    paintGlass(g, chip, 15.0f);
    g.setColour(ink); g.setFont(juce::Font(13.5f, juce::Font::bold));
    g.drawText(st.importedKitId.isNotEmpty()
                   ? st.importedKitName + U("  ·  Meus kits  ·  ")
                         + U(rooms[st.room])
                   : U(kits[st.kit].name) + U("  ·  ") + U(rooms[st.room]),
               chip.reduced(14.0f, 0), juce::Justification::centredLeft);
    juce::String tagText = st.importedKitId.isNotEmpty()
        ? U("Kit importado (SFZ) · acabamento genérico · tamanho padrão do slot")
        : placeholder
        ? U("PLACEHOLDER: ") + U(kits[st.kit].name) + U(" ainda não renderizado em ")
              + U(rooms[st.room]) + U(" — cena mostra Studio nesta sala")
        : (st.room == defaultRoom
               ? U("Cena do kit na Sala Grande (render v2/kits) · clique nas peças")
               : U("Cena Studio em ") + U(rooms[st.room]) + U(" (render das salas) · clique nas peças"));
    auto tag = juce::Rectangle<float>(b.getRight() - 516.0f, b.getBottom() - 40.0f,
                                      500.0f, 26.0f);
    paintGlass(g, tag, 13.0f);
    g.setColour(placeholder ? juce::Colour(0xffffb37a) : amberSoft);
    g.setFont(11.5f);
    g.drawText(tagText, tag, juce::Justification::centred);
    if (status.isNotEmpty())
    {
        auto stRect = juce::Rectangle<float>(16.0f, b.getBottom() - 40.0f,
                                             430.0f, 26.0f);
        paintGlass(g, stRect, 13.0f);
        g.setColour(ink); g.setFont(12.0f);
        g.drawText(status, stRect.reduced(12.0f, 0),
                   juce::Justification::centredLeft);
    }
}
} // namespace od
