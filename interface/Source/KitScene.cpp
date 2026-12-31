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

static juce::String baseName(const juce::String& path)
{
    return path.fromLastOccurrenceOf("/", false, false);
}
static juce::Rectangle<float> rectOf(const juce::var& v)
{
    return { (float) v[0], (float) v[1], (float) v[2], (float) v[3] };
}

void KitScene::loadAssets()
{
    // BinaryData: mapa nome original -> imagem (sem depender do mangling).
    juce::var manifesto;
    for (int i = 0; i < BinaryData::namedResourceListSize; ++i)
    {
        int size = 0;
        auto* data = BinaryData::getNamedResource(BinaryData::namedResourceList[i], size);
        juce::String original(BinaryData::originalFilenames[i]);
        if (data == nullptr) continue;
        if (original == "manifesto.json")
            manifesto = juce::JSON::parse(juce::String::fromUTF8(data, size));
        else
        {
            auto img = juce::ImageCache::getFromMemory(data, size);
            if (img.isValid()) images[original] = img;
        }
    }
    // Manifesto schema 2: fundos por sala + camadas/geometria por kit.
    if (auto* fundos = manifesto.getProperty("fundos", {}).getDynamicObject())
        for (auto& prop : fundos->getProperties())
            backgrounds[prop.name.toString()] =
                imageNamed(baseName(prop.value.toString()));
    if (auto* kitsObj = manifesto.getProperty("kits", {}).getDynamicObject())
        for (auto& prop : kitsObj->getProperties())
        {
            KitLayers layers;
            auto kitVar = prop.value;
            layers.hardware = imageNamed(baseName(
                kitVar.getProperty("hardware", "").toString()));
            layers.frente = imageNamed(baseName(
                kitVar.getProperty("frente", "").toString()));
            layers.hardwareRect = rectOf(kitVar.getProperty("hardwareRect", {}));
            layers.frenteRect = rectOf(kitVar.getProperty("frenteRect", {}));
            if (auto* slotsObj = kitVar.getProperty("slots", {})
                                     .getDynamicObject())
                for (int p = 0; p < numPieces; ++p)
                {
                    auto slot = slotsObj->getProperty(pieces[p].slot);
                    auto& g = layers.slots[(size_t) p];
                    g.present = (bool) slot.getProperty("presente", false);
                    g.z = (int) slot.getProperty("z", 0);
                    if (! g.present) continue;
                    g.rect = rectOf(slot.getProperty("rect", {}));
                    auto cen = slot.getProperty("centro", {});
                    auto rai = slot.getProperty("raio", {});
                    g.centre = { (float) cen[0], (float) cen[1] };
                    g.radius = { (float) rai[0], (float) rai[1] };
                    g.sprite = imageNamed(baseName(
                        slot.getProperty("arquivo", "").toString()));
                    g.present = g.sprite.isValid();
                }
            kitLayers[prop.name.toString()] = std::move(layers);
        }
}

const KitScene::KitLayers& KitScene::currentKit() const
{
    // Kit importado: acabamento generico = camadas do Studio (nomeado
    // no chip/tag); percussao tem camadas proprias sem slots de bateria.
    static const KitLayers empty;
    auto id = st.importedKitId.isNotEmpty() ? juce::String("studio")
                                            : juce::String(kits[st.kit].id);
    auto it = kitLayers.find(id);
    return it != kitLayers.end() ? it->second : empty;
}

void KitScene::syncFromState()
{
    // Sala troca SO o fundo; o kit vigente entra em camadas por cima.
    // Plate/gated nao tem cenario: fundo da Sala Grande, rotulo certo.
    auto roomId = juce::String(
        roomIds[st.room < numSceneRooms ? st.room : defaultRoom]);
    auto it = backgrounds.find(roomId);
    bgImage = it != backgrounds.end() ? it->second : juce::Image();
    currentScene = "bg-" + roomId + "+"
                   + (st.importedKitId.isNotEmpty() ? "studio"
                                                    : kits[st.kit].id);
    repaint();
}

bool KitScene::piecePresent(int piece) const
{
    return piece >= 0 && piece < numPieces
           && currentKit().slots[(size_t) piece].present;
}

juce::Image KitScene::spriteFor(int piece) const
{
    if (piece < 0 || piece >= numPieces) return {};
    // Caixa trocada: sprite da caixa do kit doador (geometria da caixa
    // vigente; o sprite e desenhado no rect dela).
    if (st.swapDonorKit[piece].isNotEmpty()
        && st.swapDonorKit[piece] != "frankensnare"
        && st.swapDonorKit[piece] != "hat-with-the-phat")
    {
        auto it = kitLayers.find(st.swapDonorKit[piece].toStdString());
        if (it != kitLayers.end()
            && it->second.slots[(size_t) piece].sprite.isValid())
            return it->second.slots[(size_t) piece].sprite;
    }
    if (piece == 1 && st.snareVariant > 0 && st.snareVariant < 7)
    {
        auto it = kitLayers.find(snareDonorKits[st.snareVariant - 1]);
        if (it != kitLayers.end())
            return it->second.slots[1].sprite;
    }
    return currentKit().slots[(size_t) piece].sprite;
}

juce::Rectangle<float> KitScene::slotRectCanvas(int piece) const
{
    auto r = currentKit().slots[(size_t) piece].rect;
    if (piece == 6 && st.hihat20)   // 20"/14" em torno do centro
    {
        auto c = currentKit().slots[(size_t) piece].centre;
        r = r.withSizeKeepingCentre(r.getWidth() * 20.0f / 14.0f,
                                    r.getHeight() * 20.0f / 14.0f)
             .withCentre(c);
    }
    return r;
}

KitHit KitScene::hitTestCanvas(float fx, float fy) const
{
    // Alfa do sprite da peca NESTE kit; peca ausente nao acerta nada.
    KitHit best;
    int bestZ = -1;
    const auto& kit = currentKit();
    for (int p = 0; p < numPieces; ++p)
    {
        const auto& g = kit.slots[(size_t) p];
        if (! g.present) continue;
        auto r = slotRectCanvas(p);
        if (! r.contains(fx, fy)) continue;
        auto img = spriteFor(p);
        if (! img.isValid()) continue;
        int px = juce::jlimit(0, img.getWidth() - 1,
                              (int) ((fx - r.getX()) / r.getWidth() * img.getWidth()));
        int py = juce::jlimit(0, img.getHeight() - 1,
                              (int) ((fy - r.getY()) / r.getHeight() * img.getHeight()));
        if (img.getPixelAt(px, py).getAlpha() <= 89) continue;  // limiar 0,35
        if (g.z <= bestZ) continue;
        auto rad = g.radius;
        if (p == 6 && st.hihat20) rad *= 20.0f / 14.0f;
        float rn = std::sqrt(std::pow((fx - g.centre.x) / rad.x, 2.0f)
                             + std::pow((fy - g.centre.y) / rad.y, 2.0f));
        int zone = 0;
        if (pieces[p].cymbal)
            zone = rn < 0.28f ? 0 : (rn < 0.85f ? 1 : 2);
        else if (pieces[p].numZones == 3)
            zone = rn < 0.62f ? 0 : (rn < 0.88f ? 1 : 2);
        else if (pieces[p].numZones == 2)
            zone = rn < 0.80f ? 0 : 1;
        best = { p, zone, rn };
        bestZ = g.z;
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
    // Amplitude da batida, identidade em t=0 e no fim (sem pop):
    // prato = balanco (inclinacao), tambor = pulso de escala.
    if (t < 0.0 || t > 1.2) return 0.0;
    float vel = (float) hitVelocity[(size_t) piece] / 127.0f;
    if (pieces[piece].cymbal)
    {
        double maxAmp = (piece == 9 ? 0.030 : 0.055) * (0.4 + 0.6 * vel);
        return maxAmp * std::sin(2.0 * juce::MathConstants<double>::pi * 2.6 * t)
               * std::exp(-2.8 * t);
    }
    double amp = 0.010 * (0.4 + 0.6 * vel);
    if (t < 0.09) return amp * std::sin(juce::MathConstants<double>::pi * t / 0.09);
    return amp * 0.35 * std::sin(2.0 * juce::MathConstants<double>::pi * 9.0 * (t - 0.09))
           * std::exp(-14.0 * (t - 0.09));
}

void KitScene::triggerHit(int piece, int velocity)
{
    if (! piecePresent(piece)) return;   // sem peca visual, sem animacao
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
    const auto& kit = currentKit();
    {
        juce::Graphics::ScopedSaveState save(g);
        g.reduceClipRegion(getLocalBounds());
        if (bgImage.isValid())
            g.drawImage(bgImage, dest, juce::RectanglePlacement::fillDestination);

        auto drawLayer = [&](const juce::Image& img,
                             juce::Rectangle<float> r,
                             juce::AffineTransform extra, float alpha,
                             bool tint)
        {
            if (! img.isValid() || r.isEmpty()) return;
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

        // Hardware atras das pecas (estantes, mics, pratos extras).
        drawLayer(kit.hardware, kit.hardwareRect, {}, 1.0f, false);

        // Pecas do kit em z-order; a animacao move a propria camada.
        std::array<int, numPieces> order;
        for (int p = 0; p < numPieces; ++p) order[(size_t) p] = p;
        std::sort(order.begin(), order.end(), [&](int a, int c) {
            return kit.slots[(size_t) a].z < kit.slots[(size_t) c].z; });
        double now = nowSeconds();
        for (int p : order)
        {
            if (! kit.slots[(size_t) p].present) continue;
            auto img = spriteFor(p);
            auto r = slotRectCanvas(p);
            double t = now - hitStart[(size_t) p];
            juce::AffineTransform extra;
            bool animating = t >= 0.0 && t <= 1.2;
            if (animating)
            {
                double v = animValue(p, t);
                auto c = canvasToLocal(kit.slots[(size_t) p].centre.x,
                                       kit.slots[(size_t) p].centre.y);
                if (p == 6)   // chimbal: desce e volta (px do canvas)
                    extra = juce::AffineTransform::translation(0.0f,
                        (float) (0.006 * dh * std::exp(-7.0 * t)
                                 * std::sin(juce::MathConstants<double>::pi
                                            * juce::jmin(t / 0.12, 1.0))));
                else if (pieces[p].cymbal)
                    // Balanco = inclinacao (escala Y) + giro minimo em
                    // torno do sino; envelope zero no inicio/fim.
                    extra = juce::AffineTransform::scale(1.0f, 1.0f + (float) v,
                                                         c.x, c.y)
                            .followedBy(juce::AffineTransform::rotation(
                                            (float) (v * 0.18), c.x, c.y));
                else
                    extra = juce::AffineTransform::scale(1.0f + (float) v,
                                                         1.0f + (float) v,
                                                         c.x, c.y);
            }
            drawLayer(img, r, extra, 1.0f, false);
            if (animating && t < 0.16)   // brilho breve na pele/prato
                drawLayer(img, r, extra,
                          (float) (0.20 * (1.0 - t / 0.16)), true);
            // Hover/seleção: silhueta alfa tingida leve + contorno.
            bool isHover = (p == hover), isSelected = (p == st.piece);
            if (isHover || isSelected)
            {
                drawLayer(img, r, extra, isHover ? 0.10f : 0.05f, true);
                auto c = canvasToLocal(kit.slots[(size_t) p].centre.x,
                                       kit.slots[(size_t) p].centre.y);
                auto rad = kit.slots[(size_t) p].radius;
                if (p == 6 && st.hihat20) rad *= 20.0f / 14.0f;
                juce::Rectangle<float> ring(c.x - rad.x * dw, c.y - rad.y * dh,
                                            rad.x * dw * 2, rad.y * dh * 2);
                g.setColour(amber.withAlpha(isHover ? 0.95f : 0.55f));
                g.drawEllipse(ring, isHover ? 2.0f : 1.4f);
            }
        }

        // Frente: banquinho/pedais por cima das pecas.
        drawLayer(kit.frente, kit.frenteRect, {}, 1.0f, false);
    }

    // Chip kit·sala + tag nomeada (nenhuma screenshot sem rótulo).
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
        ? U("Kit importado (SFZ) · acabamento genérico sobre ")
              + U(rooms[st.room])
        : U(kits[st.kit].name) + U(" em ") + U(rooms[st.room])
              + U(" · clique nas peças");
    auto tag = juce::Rectangle<float>(b.getRight() - 516.0f, b.getBottom() - 40.0f,
                                      500.0f, 26.0f);
    paintGlass(g, tag, 13.0f);
    g.setColour(amberSoft);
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
