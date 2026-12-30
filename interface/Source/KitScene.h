#pragma once
#include "Model.h"
#include "Glass.h"

// Cena interativa da tela Kit — composicao em camadas (correcao v0.1.6):
//  fundo da sala SEM kit (8 renders) + hardware do kit (estantes/mics/
//  extras) + sprite de cada peca do kit vigente (z-order) + frente
//  (banquinho/pedais). Trocar de sala troca SO o fundo: o kit atual
//  aparece em qualquer sala (antes: render unico kit-x-sala mostrava o
//  Studio fora da Sala Grande). Animacao move a propria camada da peca
//  (antes: sprite por cima da peca assada na cena = fantasma/bug).
//  Hit-test = alfa do sprite da peca NESTE kit (geometria projetada da
//  config 3D de cada kit, manifesto schema 2); peca ausente no kit
//  (crash2 do Garage, tom2 do Jazz...) nao tem sprite nem hitbox.
// Assets: interface/tools/gerar-camadas-kit.py.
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
    // "bg-<sala>+<kit>" da composicao vigente (testes/screenshot).
    juce::String sceneName() const { return currentScene; }
    bool sceneIsPlaceholder() const { return false; }  // sem placeholder
    juce::Image spriteFor(int piece) const;   // sprite vigente (com troca)
    bool piecePresent(int piece) const;       // peca existe neste kit?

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
    struct SlotGeom { bool present = false;
                      juce::Rectangle<float> rect; juce::Point<float> centre;
                      juce::Point<float> radius; int z = 0; juce::Image sprite; };
    struct KitLayers { juce::Image hardware, frente;
                       juce::Rectangle<float> hardwareRect, frenteRect;
                       std::array<SlotGeom, numPieces> slots; };
    void loadAssets();
    juce::Image imageNamed(const juce::String& filename) const;
    const KitLayers& currentKit() const;
    juce::Rectangle<float> slotRectCanvas(int piece) const; // com escala 20"
    void timerCallback() override;
    double nowSeconds() const;

    State& st;
    std::map<juce::String, juce::Image> images;      // por nome de arquivo
    std::map<juce::String, KitLayers> kitLayers;     // por id do kit
    std::map<juce::String, juce::Image> backgrounds; // por id da sala
    juce::Image bgImage;
    juce::String currentScene, status;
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
