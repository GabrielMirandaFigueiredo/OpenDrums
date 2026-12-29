#pragma once
#include "Model.h"
#include <cmath>
#include <vector>

// Desfazer/refazer + comparação A/B do estado da interface
// (melhorias aprovadas por Gabriel, 28/12/2026 23:07 -03).
//
// O que entra: tudo que o State guarda e muda o som/escolha — kit
// (fábrica/importado), sala, reverb, volume/tuning por peça, troca de
// caixa/chimbal, preferência de bleed, preset, groove + BPM/velocity/
// humanize/swing. O que NÃO entra (preservado ao aplicar snapshot):
// piece (seleção), uiScale (preferência), groovePlaying (transporte).
// Parâmetros do Mixer (APVTS do processor) e o toggle de RAM moram no
// host: fora deste histórico — ressalva nomeada, não fingir cobertura.
//
// Modelo: o editor guarda o último estado confirmado; cada mutação
// chama noteChanged(antes, depois, rótulo, chaveDeCoalescência).
// Arrastar um knob gera dezenas de mudanças com a mesma chave: dentro
// da janela, só a primeira empilha (desfazer volta ao pré-arrasto).
namespace od::history
{
inline bool statesEqual(const State& a, const State& b)
{
    auto near = [](float x, float y) { return std::abs(x - y) < 1.0e-6f; };
    if (a.kit != b.kit || a.room != b.room || a.preset != b.preset || a.presetKit != b.presetKit
        || a.importedKitId != b.importedKitId
        || a.importedKitName != b.importedKitName
        || ! near(a.reverbMix, b.reverbMix)
        || a.snareVariant != b.snareVariant
        || a.frankenSnare != b.frankenSnare
        || a.hihat20 != b.hihat20 || a.hihat20Down != b.hihat20Down
        || a.preferBleed != b.preferBleed
        || a.groove != b.groove || a.grooveVariantId != b.grooveVariantId
        || a.grooveBpm != b.grooveBpm
        || ! near(a.velocity, b.velocity)
        || ! near(a.humanize, b.humanize) || ! near(a.swing, b.swing))
        return false;
    for (int i = 0; i < numPieces; ++i)
        if (! near(a.pieceVolume[i], b.pieceVolume[i])
            || ! near(a.pieceTuning[i], b.pieceTuning[i]))
            return false;
    return true;
}

// Aplica o snapshot preservando seleção/escala/transporte vigentes.
inline void applySnapshot(State& target, const State& snapshot)
{
    const int piece = target.piece;
    const float scale = target.uiScale;
    const bool playing = target.groovePlaying;
    target = snapshot;
    target.piece = piece;
    target.uiScale = scale;
    target.groovePlaying = playing;
}

class UndoHistory
{
public:
    static constexpr int maxEntries = 100;
    static constexpr juce::int64 coalesceWindowMs = 900;

    // Registra uma mutação já aplicada (before -> after). Sem mudança
    // real, nada empilha. Mesma chave dentro da janela = mesmo gesto
    // (arrasto): mantém a entrada original (pré-gesto) no topo.
    void noteChanged(const State& before, const State& after,
                     juce::String label, juce::String coalesceKey = {},
                     juce::int64 nowMs = juce::Time::getMillisecondCounter())
    {
        if (statesEqual(before, after)) return;
        const bool coalesce = coalesceKey.isNotEmpty()
            && coalesceKey == lastKey
            && nowMs - lastMs <= coalesceWindowMs
            && ! undoStack.empty();
        if (! coalesce)
        {
            undoStack.push_back({ before, std::move(label) });
            if ((int) undoStack.size() > maxEntries)
                undoStack.erase(undoStack.begin());
        }
        redoStack.clear();
        lastKey = coalesceKey;
        lastMs = nowMs;
    }

    // Fim de gesto (soltou o knob): próximo arrasto é entrada nova.
    void endGesture() { lastKey = {}; }

    bool canUndo() const { return ! undoStack.empty(); }
    bool canRedo() const { return ! redoStack.empty(); }
    juce::String undoLabel() const
    { return canUndo() ? undoStack.back().label : juce::String(); }
    juce::String redoLabel() const
    { return canRedo() ? redoStack.back().label : juce::String(); }
    int undoDepth() const { return (int) undoStack.size(); }

    // current = estado vigente; devolve o estado a aplicar.
    bool undo(const State& current, State& out)
    {
        if (! canUndo()) return false;
        auto entry = undoStack.back();
        undoStack.pop_back();
        redoStack.push_back({ current, entry.label });
        out = entry.state;
        endGesture();
        return true;
    }
    bool redo(const State& current, State& out)
    {
        if (! canRedo()) return false;
        auto entry = redoStack.back();
        redoStack.pop_back();
        undoStack.push_back({ current, entry.label });
        out = entry.state;
        endGesture();
        return true;
    }
    void clear() { undoStack.clear(); redoStack.clear(); endGesture(); }

private:
    struct Entry { State state; juce::String label; };
    std::vector<Entry> undoStack, redoStack;
    juce::String lastKey;
    juce::int64 lastMs = 0;
};

// Comparação A/B: dois slots de estado; editar mexe só no slot ativo.
// Trocar de slot guarda o vigente e aplica o outro. O editor limpa o
// undo ao trocar (histórico é do slot; misturar corromperia o outro).
class ABCompare
{
public:
    explicit ABCompare(const State& initial)
        : slots{ initial, initial } {}

    int active() const { return activeSlot; }          // 0=A, 1=B
    const State& slot(int i) const { return slots[i & 1]; }
    bool slotsDiffer() const { return ! statesEqual(slots[0], slots[1]); }

    // Mantém o slot ativo espelhando o estado vigente (a cada edição).
    void storeActive(const State& current) { slots[activeSlot] = current; }

    // Troca p/ o slot pedido; devolve o estado a aplicar (false se já
    // estava nele — nada a fazer).
    bool switchTo(int target, const State& current, State& out)
    {
        target &= 1;
        if (target == activeSlot) return false;
        slots[activeSlot] = current;
        activeSlot = target;
        out = slots[activeSlot];
        return true;
    }

    // Copia o slot ativo sobre o outro (A→B ou B→A).
    void copyActiveToOther(const State& current)
    {
        slots[activeSlot] = current;
        slots[1 - activeSlot] = current;
    }

    // Estado externo novo (preset da DAW): os dois slots recomeçam dele.
    void reset(const State& state)
    { slots[0] = slots[1] = state; activeSlot = 0; }

private:
    State slots[2];
    int activeSlot = 0;
};
} // namespace od::history
