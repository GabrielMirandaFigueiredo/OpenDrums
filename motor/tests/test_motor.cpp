// Testes do esqueleto do motor novo — samples sintéticos gerados aqui,
// nenhum sample do clone antigo nem de kits reais.
#include "opendrums/dsp.hpp"
#include "opendrums/engine.hpp"

#include <cstdio>
#include <cstring>

static int failures = 0;
#define CHECK(cond, msg) do { \
    if (!(cond)) { std::printf("FALHOU: %s (%s:%d)\n", msg, __FILE__, __LINE__); ++failures; } \
    else std::printf("ok: %s\n", msg); } while (0)

using namespace od2;

static Take makeTake(float closeAmp, float ohAmp, float roomAmp, int frames = 4800) {
    Take t;
    MicStem close; close.kind = MicKind::Close;
    close.left.assign(std::size_t(frames), closeAmp);
    MicStem oh; oh.kind = MicKind::Overhead;
    oh.left.assign(std::size_t(frames), ohAmp);
    oh.right.assign(std::size_t(frames), ohAmp);
    MicStem room; room.kind = MicKind::Room;
    room.left.assign(std::size_t(frames), roomAmp);
    room.right.assign(std::size_t(frames), roomAmp);
    t.stems = {close, oh, room};
    return t;
}

struct Buffers {
    static constexpr int N = 512;
    float closeL[kNumStrips][N]{}, closeR[kNumStrips][N]{};
    float ohL[N]{}, ohR[N]{}, roomL[N]{}, roomR[N]{};
    VoiceOutputs outputs() {
        VoiceOutputs o{};
        for (int i = 0; i < kNumStrips; ++i) { o.closeL[i] = closeL[i]; o.closeR[i] = closeR[i]; }
        o.overheadL = ohL; o.overheadR = ohR; o.roomL = roomL; o.roomR = roomR;
        return o;
    }
};

int main() {
    // --- camadas e round-robin ---
    Articulation art; art.id = "hit";
    art.layers = {{1, 40, {}}, {41, 90, {}}, {91, 127, {}}};
    CHECK(selectLayer(art, 1)->velMax == 40, "camada suave");
    CHECK(selectLayer(art, 64)->velMin == 41, "camada media");
    CHECK(selectLayer(art, 127)->velMin == 91, "camada forte");
    CHECK(layerVelocityGain(art.layers[1], 41) < layerVelocityGain(art.layers[1], 90),
          "ganho cresce dentro da camada");
    RoundRobin rr(123);
    int prev = -1; bool repeated = false;
    for (int i = 0; i < 200; ++i) { int p = rr.next(4); if (p == prev) repeated = true; prev = p; }
    CHECK(!repeated, "round-robin nunca repete o take anterior");
    RoundRobin a(9), b(9);
    CHECK(a.next(5) == b.next(5) && a.next(5) == b.next(5), "round-robin deterministico com seed");

    // --- hi-hat CC ---
    CHECK(opennessFromCc(0) == 0.0f && opennessFromCc(127) == 1.0f, "CC4 0..127 -> abertura 0..1");
    CHECK(opennessFromCc(127, true) == 0.0f, "CC invertido p/ pedal ao contrario");
    HatSelector hat;
    std::vector<float> levels = {0.0f, 0.25f, 0.5f, 0.75f, 1.0f};
    CHECK(hat.select(levels, 0.02f) == 0, "hat fechado");
    CHECK(hat.select(levels, 0.48f) == 2, "hat meio-aberto");
    CHECK(hat.select(levels, 0.98f) == 4, "hat aberto");
    PedalChick chick; chick.update(0.9f, 0.0);
    CHECK(chick.update(0.05f, 0.05) > 0, "fechamento rapido gera chick");
    PedalChick slow; slow.update(0.9f, 0.0);
    CHECK(slow.update(0.05f, 2.0) == 0, "fechamento lento nao gera chick");

    // --- humanizacao ---
    Humanizer h1(42), h2(42);
    CHECK(h1.timingDelayMs(1.0f) == h2.timingDelayMs(1.0f), "humanizacao deterministica com seed");
    Humanizer h3(1);
    bool inRange = true;
    for (int i = 0; i < 500; ++i) {
        float d = h3.timingDelayMs(1.0f, 12.0f);
        if (d < 0.0f || d > 12.0f) inRange = false;
        int v = h3.velocity(100, 1.0f);
        if (v < 80 || v > 120) inRange = false;
    }
    CHECK(inRange, "humanizacao dentro dos limites");
    CHECK(h3.timingDelayMs(0.0f) == 0.0f && h3.velocity(100, 0.0f) == 100, "humanizacao 0 = exato");

    // --- mapa MIDI e strips ---
    CHECK(kNumStrips == 14 && stripIndex("hihat") == 6 && stripIndex("tambourine") == 13,
          "14 strips na ordem aprovada");
    CHECK(defaultMidiTarget(36)->slot == std::string("kick"), "nota 36 = kick");
    CHECK(defaultMidiTarget(38)->articulation == std::string("hit"), "nota 38 = snare hit");
    CHECK(defaultMidiTarget(53)->articulation == std::string("bell"), "nota 53 = ride bell");
    CHECK(!defaultMidiTarget(60).has_value(), "nota sem mapa = nada");

    // --- vozes multi-mic: close na strip, OH/room nos buses ---
    {
        VoiceEngine eng; eng.prepare(48000);
        Take t = makeTake(0.5f, 0.25f, 0.125f);
        float mic[4] = {1.0f, 1.0f, 1.0f, 1.0f};
        eng.noteOn(t, stripIndex("snare"), 0, 1.0f, 0.0f, 0.0f, mic);
        Buffers buf; auto out = buf.outputs();
        eng.render(out, Buffers::N);
        CHECK(std::abs(buf.closeL[1][100] - 0.5f) < 0.01f, "close mono com pan centro na strip da caixa");
        CHECK(std::abs(buf.ohL[100] - 0.25f) < 0.001f, "overhead no bus overhead");
        CHECK(std::abs(buf.roomR[100] - 0.125f) < 0.001f, "room no bus room");
        CHECK(buf.closeL[0][100] == 0.0f, "nada vaza p/ strip do kick");
        // micGain zera overhead sem afetar close
        VoiceEngine eng2; eng2.prepare(48000);
        float mic2[4] = {1.0f, 0.0f, 0.0f, 0.0f};
        eng2.noteOn(t, 1, 0, 1.0f, 0.0f, 0.0f, mic2);
        Buffers buf2; auto out2 = buf2.outputs();
        eng2.render(out2, Buffers::N);
        CHECK(buf2.ohL[100] == 0.0f && buf2.closeL[1][100] > 0.4f, "nivel de mic por peca independente");
    }

    // --- choke: segundo golpe do grupo apaga o primeiro ---
    {
        VoiceEngine eng; eng.prepare(48000);
        Take t = makeTake(1.0f, 0.0f, 0.0f, 48000);
        float mic[4] = {1, 1, 1, 1};
        eng.noteOn(t, 6, 1, 1.0f, 0.0f, 0.0f, mic);          // hat aberto
        Buffers b1; auto o1 = b1.outputs(); eng.render(o1, Buffers::N);
        eng.noteOn(t, 6, 1, 0.0f, 0.0f, 0.0f, mic, 5.0f);    // fechado (ganho 0) choka
        float tail = 1.0f;
        for (int blk = 0; blk < 10; ++blk) {
            Buffers b; auto o = b.outputs(); eng.render(o, Buffers::N);
            tail = b.closeL[6][Buffers::N - 1];
        }
        CHECK(std::abs(tail) < 0.001f, "choke apaga a voz anterior do grupo");
    }

    // --- tune: +12 semitons dobra a velocidade de leitura ---
    {
        VoiceEngine eng; eng.prepare(48000);
        Take t = makeTake(1.0f, 0.0f, 0.0f, 800);
        float mic[4] = {1, 1, 1, 1};
        eng.noteOn(t, 0, 0, 1.0f, 0.0f, 12.0f, mic);
        Buffers b; auto o = b.outputs(); eng.render(o, Buffers::N);
        CHECK(b.closeL[0][300] > 0.0f && b.closeL[0][450] == 0.0f,
              "tune +12 consome o sample 2x mais rapido");
    }

    // --- EQ: bypass exato; shelf de graves levanta DC; peaking corta ---
    {
        Eq4 eq; eq.prepare(48000);
        float l[256], r[256];
        for (int i = 0; i < 256; ++i) l[i] = r[i] = 0.5f;
        EqParams p; p.on = false; p.lf.gainDb = 12.0f;
        eq.setParams(p); eq.process(l, r, 256);
        CHECK(l[255] == 0.5f, "EQ desligado = bypass exato");
        EqParams p2; p2.on = true; p2.lf = {100.0f, 12.0f, 0.9f, false};
        eq.setParams(p2);
        for (int blk = 0; blk < 40; ++blk) { for (int i = 0; i < 256; ++i) l[i] = r[i] = 0.1f; eq.process(l, r, 256); }
        CHECK(l[255] > 0.3f, "LF shelf +12 dB levanta graves");
    }

    // --- compressor: reduz acima do threshold, makeup compensa ---
    {
        Compressor comp; comp.prepare(48000);
        CompParams cp; cp.on = true; cp.thresholdDb = -20.0f; cp.ratio = 10.0f;
        cp.attackMs = 0.1f; cp.releaseMs = 100.0f;
        comp.setParams(cp);
        float l[4800], r[4800];
        for (int i = 0; i < 4800; ++i) l[i] = r[i] = 0.5f; // -6 dB, 14 dB acima
        comp.process(l, r, 4800);
        CHECK(comp.gainReductionDb() > 8.0f, "compressor reduz sinal acima do threshold");
        CHECK(l[4799] < 0.25f, "saida comprimida menor que entrada");
        Compressor off; off.prepare(48000);
        float x[4] = {0.5f, -0.5f, 0.25f, 0.0f}, y[4] = {0.5f, -0.5f, 0.25f, 0.0f};
        off.process(x, y, 4);
        CHECK(x[0] == 0.5f && x[1] == -0.5f, "compressor desligado = bypass");
    }

    // --- salas: 8 + plate + gated, sem mola; seco = bypass ---
    {
        const auto& rooms = roomSpecs();
        CHECK(rooms.size() == 10, "8 salas + plate + gated");
        bool hasSpring = false;
        for (const auto& s : rooms) if (std::strstr(s.id, "mola") || std::strstr(s.id, "spring")) hasSpring = true;
        CHECK(!hasSpring, "sem mola (removida por Gabriel)");
        StereoIr seco = generateIr(rooms[0], 48000);
        CHECK(seco.l.empty(), "seco gera IR vazia (bypass)");
        StereoIr sala = generateIr(rooms[5], 48000); // sala grande 2.2s + 40ms
        CHECK(sala.l.size() > std::size_t(2.2 * 48000), "IR da sala grande tem RT60 + pre-delay");
        bool predelaySilent = true;
        for (int i = 0; i < int(0.035 * 48000); ++i) if (sala.l[std::size_t(i)] != 0.0f) predelaySilent = false;
        CHECK(predelaySilent, "pre-delay silencioso antes da cauda");
        // energia decai: segunda metade bem mais fraca que o inicio da cauda
        double e1 = 0, e2 = 0;
        std::size_t pre = std::size_t(0.04 * 48000);
        for (std::size_t i = pre; i < pre + 4800; ++i) e1 += double(sala.l[i]) * sala.l[i];
        for (std::size_t i = sala.l.size() - 4800; i < sala.l.size(); ++i) e2 += double(sala.l[i]) * sala.l[i];
        CHECK(e2 < e1 * 0.01, "cauda decai (RT60)");
        // convolucao com impulso = a propria IR
        float imp[8] = {1, 0, 0, 0, 0, 0, 0, 0}, outc[8];
        std::vector<float> ir = {0.5f, 0.25f, 0.125f};
        convolveDirect(imp, 8, ir, outc);
        CHECK(outc[0] == 0.5f && outc[1] == 0.25f && outc[2] == 0.125f, "convolucao de referencia correta");
        // gate fecha depois do hold
        ReverbGate gate; gate.prepare(48000); gate.holdMs = 10; gate.releaseMs = 5;
        float g = 0;
        for (int i = 0; i < 480; ++i) g = gate.process(0.5f);
        CHECK(g > 0.9f, "gate abre no golpe");
        for (int i = 0; i < 4800; ++i) g = gate.process(0.0f);
        CHECK(g < 0.05f, "gate corta a cauda (gated anos 80)");
    }

    // --- medicao / clipping de preset ---
    {
        float l[1024], r[1024];
        for (int i = 0; i < 1024; ++i) l[i] = r[i] = 0.5f * std::sin(i * 0.1f);
        LevelReport rep = measure(l, r, 1024);
        CHECK(rep.peakDb < -5.0f && !rep.clips(-1.0f), "sinal a -6 dB nao clipa");
        for (int i = 0; i < 1024; ++i) l[i] = r[i] = 1.2f;
        CHECK(measure(l, r, 1024).clips(-1.0f), "sinal acima de 0 dBFS clipa");
        CHECK(std::abs(dbToLin(0.0f) - 1.0f) < 1e-6f && std::abs(linToDb(1.0f)) < 1e-4f,
              "conversao dB<->linear");
        StereoGain centre = panGains(0.0f), left = panGains(-1.0f);
        CHECK(std::abs(centre.l - centre.r) < 1e-6f && left.r < 1e-6f && left.l > 0.99f,
              "pan law potencia constante");
    }

    std::printf(failures ? "\n%d FALHA(S)\n" : "\nTODOS OS TESTES PASSARAM\n", failures);
    return failures ? 1 : 0;
}
