// OpenDrums — sincronia do groove com o transporte da DAW
// (28/12/2026). Funções puras (sem JUCE) p/ teste isolado; o
// processor lê o AudioPlayHead uma vez por bloco e injeta as
// notas do loop na posição derivada do ppqPosition da DAW.
//
// Regra: DAW tocando (playhead presente, isPlaying, BPM > 0) =>
// BPM da DAW manda e a posição no loop vem do ppq (alinhado ao
// compasso da DAW; seek/loop/start/stop refletidos a cada bloco,
// sem drift porque nada é acumulado). DAW parada ou standalone
// sem playhead => transporte interno atual (BPM da tela, posição
// acumulada). Swing/velocity/humanize seguem por cima, iguais
// nos dois modos.
#pragma once

#include <cmath>

namespace odproc {

struct DawTransport {
    bool present = false;   // há playhead com posição válida
    bool playing = false;
    double bpm = 0.0;
    double ppqPosition = 0.0; // em semínimas (quarter notes)
    int timeSigNumerator = 4;
    int timeSigDenominator = 4;
};

inline bool dawSyncActive(const DawTransport& daw) {
    return daw.present && daw.playing && daw.bpm > 0.0;
}

// Posição (ticks do .mid) dentro do loop p/ um ppq da DAW.
// ppq negativo (pré-roll/count-in) também cai no loop certo.
inline double grooveLoopTickFromPpq(double ppqPosition, int ppq,
                                    double loopTicks) {
    if (loopTicks <= 0.0 || ppq <= 0) return 0.0;
    double tick = std::fmod(ppqPosition * double(ppq), loopTicks);
    if (tick < 0.0) tick += loopTicks;
    return tick;
}

inline double grooveTicksPerSample(double bpm, int ppq, double sampleRate) {
    if (bpm <= 0.0 || ppq <= 0 || sampleRate <= 0.0) return 0.0;
    return bpm / 60.0 * double(ppq) / sampleRate;
}

// Evento (já com swing aplicado) vence no intervalo de 1 sample
// [wrapped, wrapped+ticksPerSample), com volta do loop.
inline bool grooveEventDue(double atTick, double wrapped,
                           double ticksPerSample, double loopTicks) {
    const double next = wrapped + ticksPerSample;
    return next < loopTicks
               ? (atTick >= wrapped && atTick < next)
               : (atTick >= wrapped || atTick < next - loopTicks);
}

} // namespace odproc
