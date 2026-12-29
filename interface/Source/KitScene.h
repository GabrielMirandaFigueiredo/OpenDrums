#pragma once
#include "Model.h"
#include "Glass.h"

// Cena interativa da tela Kit (frente Interface Kit real, 28/12/2026).
// Composição honesta com os renders que existem hoje:
//  - sala = Sala Grande  -> cena completa do kit escolhido (12 renders);
//  - kit = Studio        -> cena completa da sala escolhida (8 renders);
//  - outra combinação    -> cena da sala (kit Studio) + aviso nomeado de
//    placeholder (não há render kit×sala nem fundo sem kit ainda).
// Sprites por slot (assets/kit-real, manifesto em frações do canvas
// 1280×720) entram por cima para: troca visível de peça, hover/seleção e
// animação de batida por transform (SPRITES-HITTEST.md §6/§7).
// Hit-testing = alfa do sprite (limiar 0,35), maior z ganha; zona de
// articulação por raio normalizado a partir do centro do manifesto.
namespace od
{
struct KitHit { int piece = -1; int zone = 0; float radiusNorm = 0.0f; };

class KitScene : public juce::Component, private juce::Timer
{
public:
    explicit KitScene(State& s);
    ~KitScene() override = default;

    void paint(juce::Graphics&) override;
    void mouseMove(const juce::MouseEvent&) override;
    void mouseExit(const juce::MouseEvent&) override;
    void mouseDown(const juce::MouseEvent&) override;

    // Reage a kit/sala/troca do State (browser e seletor de sala).
    void syncFromState();
    void setStatus(juce::String text) { status = std::move(text); repaint(); }
    juce::String sceneName() const { return currentScene; }
    bool sceneIsPlaceholder() const { return placeholder; }
    juce::Image spriteFor(int piece) const;   // sprite vigente (com troca)

    // Clique numa peça: seleciona + audiciona (callback do KitPage).
    std::function<void(int piece, int zone, int velocity)> onAudition;
    std::function<void(int piece)> onSelect;

    void triggerHit(int piece, int velocity);          // animação agora
    // Congela a animação numa fase (screenshot real rotulado / testes).
    void freezeHitAt(int piece, int velocity, double phaseSeconds);
    double animValue(int piece, double elapsedSeconds) const; // p/ testes
    void setHoverPiece(int piece) { hover = piece; repaint(); }

    // Hit-test em fração do canvas da cena (0..1) — núcleo testável.
    KitHit hitTestCanvas(float fx, float fy) const;
    juce::Point<float> canvasToLocal(float fx, float fy) const;

private:
    struct SlotGeom { juce::Rectangle<float> rect; juce::Point<float> centre;
                      juce::Point<float> radius; int z = 0; juce::Image sprite; };
    void loadAssets();
    juce::Image imageNamed(const juce::String& filename) const;
    juce::Rectangle<float> slotRectCanvas(int piece) const; // com escala 20"
    void timerCallback() override;
    double nowSeconds() const;

    State& st;
    std::map<juce::String, juce::Image> images;      // por nome de arquivo
    std::array<SlotGeom, numPieces> slots;
    std::array<juce::Image, 7> snareVariants;        // 0=original
    juce::Image sceneImage;
    juce::String currentScene, status;
    bool placeholder = false;
    int hover = -1;
    std::array<double, numPieces> hitStart {};       // segundos (hi-res)
    std::array<int, numPieces> hitVelocity {};
    double frozenNow = -1.0;                          // >=0: tempo congelado
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(KitScene)
};

// Arquivo do pack Studio (overhead estéreo) p/ slot+zona; vazio se o pack
// não tem a peça (tom2) — quem chama nomeia o fallback, não finge.
juce::String auditionFileFor(int piece, int zone);
juce::String articulationFor(int piece, int zone);
} // namespace od
