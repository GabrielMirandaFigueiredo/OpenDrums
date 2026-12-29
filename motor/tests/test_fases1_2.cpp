// Testes das fases 1–2: pack kit.json+FLAC, Rig/DrumEngine sample-accurate,
// choke, hi-hat CC+histerese+chick/splash, humanização determinística,
// round-robin por take (stems alinhados), zero alocação no render.
// Uso: test_fases1_2 [dir_do_pack] [dir_testdata]
#include "opendrums/player.hpp"
#include "opendrums/dsp.hpp"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <new>

// --- contador de alocações (prova de zero alocação no render) ---
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wmismatched-new-delete"
static bool g_countAllocs = false;
static long g_allocCount = 0;
void* operator new(std::size_t n) {
    if (g_countAllocs) ++g_allocCount;
    void* p = std::malloc(n ? n : 1);
    if (!p) throw std::bad_alloc();
    return p;
}
void* operator new[](std::size_t n) { return operator new(n); }
void operator delete(void* p) noexcept { std::free(p); }
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }
void operator delete[](void* p, std::size_t) noexcept { std::free(p); }
#pragma GCC diagnostic pop

static int failures = 0, checks = 0;
#define CHECK(cond, msg) do { ++checks; \
    if (!(cond)) { std::printf("FALHOU: %s (%s:%d)\n", msg, __FILE__, __LINE__); ++failures; } \
    else std::printf("ok: %s\n", msg); } while (0)

using namespace od2;

struct Buffers {
    static constexpr int N = 8192;
    float closeL[kNumStrips][N]{}, closeR[kNumStrips][N]{};
    float ohL[N]{}, ohR[N]{}, roomL[N]{}, roomR[N]{};
    VoiceOutputs outputs() {
        VoiceOutputs o{};
        for (int i = 0; i < kNumStrips; ++i) { o.closeL[i] = closeL[i]; o.closeR[i] = closeR[i]; }
        o.overheadL = ohL; o.overheadR = ohR; o.roomL = roomL; o.roomR = roomR;
        return o;
    }
    void clear() { std::memset(this, 0, sizeof(*this)); }
};

static Take dcTake(float closeAmp, float ohAmp, float roomAmp, int frames = 48000,
                   double sr = 48000.0) {
    Take t; t.sampleRate = sr;
    MicStem c; c.kind = MicKind::Close; c.left.assign(std::size_t(frames), closeAmp);
    MicStem o; o.kind = MicKind::Overhead;
    o.left.assign(std::size_t(frames), ohAmp); o.right.assign(std::size_t(frames), ohAmp);
    MicStem r; r.kind = MicKind::Room;
    r.left.assign(std::size_t(frames), roomAmp); r.right.assign(std::size_t(frames), roomAmp);
    t.stems = {c, o, r};
    return t;
}
static Articulation dcArt(const char* id, float openness, float amp, int takes = 1) {
    Articulation a; a.id = id; a.openness = openness;
    VelocityLayer l; l.velMin = 1; l.velMax = 127;
    for (int i = 0; i < takes; ++i) l.roundRobin.push_back(dcTake(amp, amp * 0.1f, amp * 0.01f));
    a.layers = {l};
    return a;
}
// Kit em memória: kick (3 takes RR), hihat (closed/half/open/pedal), crash.
static Kit makeDcKit() {
    Kit kit; kit.id = "dc"; kit.license = "CC0-1.0";
    Piece kick; kick.id = "k"; kick.family = "kick";
    Articulation ka; ka.id = "hit";
    VelocityLayer kl; kl.velMin = 1; kl.velMax = 127;
    for (int i = 0; i < 3; ++i)
        kl.roundRobin.push_back(dcTake(0.1f * float(i + 1), 0.01f * float(i + 1),
                                       0.001f * float(i + 1)));
    ka.layers = {kl}; kick.articulations = {ka};
    Piece hat; hat.id = "h"; hat.family = "hihat";
    hat.articulations = {dcArt("closed", 0.0f, 0.2f), dcArt("half", 0.5f, 0.4f),
                         dcArt("open", 1.0f, 0.8f), dcArt("pedal", -1.0f, 0.3f)};
    Piece crash; crash.id = "c"; crash.family = "cymbal";
    crash.articulations = {dcArt("hit", -1.0f, 0.6f)};
    kit.pieces = {kick, hat, crash};
    kit.slots = {{"kick", "kick", 0, 0, &kit.pieces[0]},
                 {"hihat", "hihat", 6, 1, &kit.pieces[1]},
                 {"crash1", "cymbal", 7, 2, &kit.pieces[2]}};
    return kit;
}
static Rig makeRig(Kit&& kit) {
    Rig rig; std::string err;
    if (!rig.build(std::move(kit), err)) std::printf("Rig falhou: %s\n", err.c_str());
    return rig;
}
static bool readBytes(const std::string& path, std::vector<std::uint8_t>& out) {
    std::FILE* f = std::fopen(path.c_str(), "rb");
    if (!f) return false;
    std::fseek(f, 0, SEEK_END);
    long n = std::ftell(f);
    std::fseek(f, 0, SEEK_SET);
    out.resize(std::size_t(n));
    bool ok = std::fread(out.data(), 1, out.size(), f) == out.size();
    std::fclose(f);
    return ok;
}

int main(int argc, char** argv) {
    const std::string packDir = argc > 1 ? argv[1] : "testdata/synthetic-kit";
    const std::string testdata = argc > 2 ? argv[2] : "testdata";

    // --- JSON ---
    {
        Json j; std::string err;
        CHECK(parseJson(R"({"a":[1,2.5,"xé",true,null],"b":{"c":-3e2}})", j, err),
              "JSON aninhado parseia");
        CHECK(j.getArray("a") && j.getArray("a")->size() == 5 &&
              (*j.getArray("a"))[2].str == "x\xc3\xa9", "JSON unicode/escape");
        CHECK(j.find("b") && j.find("b")->getNumber("c") == -300.0, "JSON numero expoente");
        CHECK(!parseJson("{\"a\":}", j, err) && !err.empty(), "JSON invalido = erro com posicao");
        CHECK(!parseJson("[1,2] lixo", j, err), "JSON com lixo no fim = erro");
    }

    // --- FLAC sample-exato (valores conhecidos, encoder ffmpeg) ---
    {
        std::vector<std::uint8_t> bytes; FlacAudio a; std::string err;
        CHECK(readBytes(testdata + "/flac-known-mono24.flac", bytes) &&
              decodeFlac(bytes, a, err), "FLAC mono 24-bit decodifica");
        bool exact = a.channels == 1 && a.bitsPerSample == 24 && a.frames == 10000;
        for (int i = 0; exact && i < 10000; ++i) {
            const double want = double(((std::int64_t(i) * 1234567) % 2000001) - 1000000) / 8388608.0;
            if (std::abs(a.channel[0][std::size_t(i)] - want) > 1e-7) exact = false;
        }
        CHECK(exact, "FLAC mono 24-bit sample-exato");
        CHECK(readBytes(testdata + "/flac-known-stereo16.flac", bytes) &&
              decodeFlac(bytes, a, err), "FLAC estereo 16-bit decodifica");
        bool exact2 = a.channels == 2 && a.frames == 8000;
        for (int i = 0; exact2 && i < 8000; ++i) {
            const double wl = std::trunc(20000 * std::sin(i * 0.05)) / 32768.0;
            double wr = std::trunc(-15000 * std::cos(i * 0.031)) + (i == 4000 ? 30000 : 0);
            wr = std::max(-32768.0, std::min(32767.0, wr)) / 32768.0;
            if (std::abs(a.channel[0][std::size_t(i)] - wl) > 1e-6 ||
                std::abs(a.channel[1][std::size_t(i)] - wr) > 1e-6) exact2 = false;
        }
        CHECK(exact2, "FLAC estereo 16-bit sample-exato (decorrelacao)");
        bytes[bytes.size() - 20] ^= 0xFF; // dentro do ultimo frame: CRC-16 pega
        CHECK(!decodeFlac(bytes, a, err), "FLAC corrompido = erro (CRC), nao audio errado");
        CHECK(!decodeFlac({'R', 'I', 'F', 'F'}, a, err), "nao-FLAC = erro");
    }

    // --- pack sintético: carga, relatório, validação ---
    Rig packRig;
    {
        Kit kit; PackReport rep; std::vector<std::string> errs;
        const bool ok = loadPack(packDir, kit, rep, errs);
        for (auto& e : errs) std::printf("  pack erro: %s\n", e.c_str());
        CHECK(ok, "pack sintetico carrega (kit.json + FLAC por stem)");
        CHECK(rep.pieces == 7 && rep.stems == 72 && rep.takes == 24,
              "relatorio do pack: 7 pecas, 24 takes, 72 stems");
        CHECK(rep.sampleRates.count(48000) && rep.micKinds.size() == 3,
              "pack registra SR nativo e mics reais (close/oh/room)");
        CHECK(rep.decodedBytes > 0 && rep.longestTakeSec > 2.0,
              "relatorio traz MB decodificados e maior take");
        std::string err;
        CHECK(packRig.build(std::move(kit), err), "Rig monta do pack");
        CHECK(packRig.slotIndex("hihat") >= 0 &&
              packRig.runtime(packRig.slotIndex("hihat")).hatCount == 3,
              "hi-hat do pack tem 3 aberturas ordenadas");
        Kit bad; PackReport r2; std::vector<std::string> e2;
        CHECK(!loadPack(packDir + "-inexistente", bad, r2, e2) && !e2.empty(),
              "pack ausente = erro nomeado");
    }
    {
        Kit kit = makeDcKit();
        CHECK(validateKit(kit).empty(), "kit em memoria valido");
        Kit noLic = makeDcKit(); noLic.license.clear();
        CHECK(!validateKit(noLic).empty(), "sem licenca = invalido");
        Kit gap = makeDcKit();
        gap.pieces[0].articulations[0].layers.push_back(gap.pieces[0].articulations[0].layers[0]);
        gap.pieces[0].articulations[0].layers[0].velMax = 60;
        gap.pieces[0].articulations[0].layers[1].velMin = 70; // buraco 61..69
        CHECK(!validateKit(gap).empty(), "camada com buraco = invalido");
        Kit mis = makeDcKit();
        mis.pieces[0].articulations[0].layers[0].roundRobin[0].stems[1].left.pop_back();
        mis.pieces[0].articulations[0].layers[0].roundRobin[0].stems[1].right.pop_back();
        CHECK(!validateKit(mis).empty(), "stem com duracao divergente = invalido");
        Kit fam = makeDcKit(); fam.slots[0].family = "snare";
        CHECK(!validateKit(fam).empty(), "peca incompativel com slot = invalido");
    }

    // --- motor tocando o pack: close na strip, OH/room nos buses ---
    {
        DrumEngine eng; eng.prepare(48000, &packRig);
        Buffers buf; auto out = buf.outputs();
        MidiEvent ev[] = {{0, MidiEvent::Type::NoteOn, 36, 110},
                          {0, MidiEvent::Type::NoteOn, 38, 110},
                          {100, MidiEvent::Type::NoteOn, 42, 90}};
        eng.render(ev, 3, out, 4096);
        double eKick = 0, eSnare = 0, eOh = 0, eRoom = 0, eTom = 0;
        for (int i = 0; i < 4096; ++i) {
            eKick += buf.closeL[0][i] * double(buf.closeL[0][i]);
            eSnare += buf.closeL[1][i] * double(buf.closeL[1][i]);
            eTom += buf.closeL[2][i] * double(buf.closeL[2][i]);
            eOh += buf.ohL[i] * double(buf.ohL[i]);
            eRoom += buf.roomL[i] * double(buf.roomL[i]);
        }
        CHECK(eKick > 0 && eSnare > 0 && eTom == 0, "pack: kick/snare nas strips certas");
        CHECK(eOh > 0 && eRoom > 0, "pack: overhead e room soam nos buses");
    }

    // --- sample-accurate + SR nativo + tune ---
    {
        Rig rig = makeRig(makeDcKit());
        DrumEngine eng; eng.prepare(48000, &rig);
        Buffers buf; auto out = buf.outputs();
        MidiEvent ev[] = {{100, MidiEvent::Type::NoteOn, 36, 127}};
        eng.render(ev, 1, out, 512);
        CHECK(buf.closeL[0][99] == 0.0f && buf.closeL[0][100] > 0.0f,
              "evento dispara na amostra exata do offset");
        // take 24 kHz em host 48 kHz dura o dobro; tune +12 volta ao normal
        VoiceEngine ve; ve.prepare(48000);
        Take t = dcTake(0.5f, 0, 0, 480, 24000.0);
        float mic[4] = {1, 1, 1, 1};
        ve.noteOn(t, 0, 0, 1.0f, 0.0f, 0.0f, mic);
        Buffers b2; auto o2 = b2.outputs(); ve.render(o2, 1200);
        CHECK(b2.closeL[0][900] > 0.0f && b2.closeL[0][1000] == 0.0f,
              "SR nativo 24k em host 48k: passo de leitura 0.5");
    }

    // --- round-robin por take: stems do mesmo take, sem repetir ---
    {
        Rig rig = makeRig(makeDcKit());
        DrumEngine eng; eng.prepare(48000, &rig);
        float prev = -1; bool repeat = false, aligned = true;
        for (int hit = 0; hit < 60; ++hit) {
            Buffers buf; auto out = buf.outputs();
            MidiEvent ev[] = {{0, MidiEvent::Type::NoteOn, 36, 127}};
            eng.render(ev, 1, out, 64);
            const float close = buf.closeL[0][10], oh = buf.ohL[10], room = buf.roomL[10];
            // close mono pan centro: closeL = amp*gain; oh = amp*0.1*gain...
            if (std::abs(oh / close - 0.1f) > 0.01f ||
                std::abs(room / close - 0.01f) > 0.002f) aligned = false;
            if (close == prev) repeat = true;
            prev = close;
            eng.allSoundOff(0.01f);
            Buffers drain; auto od = drain.outputs(); eng.render(nullptr, 0, od, 64);
        }
        CHECK(aligned, "RR escolhe take inteiro (close/oh/room do mesmo take)");
        CHECK(!repeat, "RR nunca repete o take anterior (60 golpes)");
    }

    // --- hi-hat CC: seleção, histerese, inferência sem CC ---
    {
        HatSelector sel;
        const float levels[3] = {0.0f, 0.5f, 1.0f};
        CHECK(sel.select(levels, 3, 0.24f) == 0, "hat: fronteira 0.24 = fechado");
        CHECK(sel.select(levels, 3, 0.26f) == 0, "hat: histerese segura em 0.26");
        CHECK(sel.select(levels, 3, 0.32f) == 1, "hat: 0.32 troca p/ meio");
        CHECK(sel.select(levels, 3, 0.24f) == 1, "hat: histerese segura voltando");
        CHECK(sel.select(levels, 3, 0.18f) == 0, "hat: 0.18 volta p/ fechado");

        Rig rig = makeRig(makeDcKit());
        auto hatAmp = [&](DrumEngine& eng, int note) {
            Buffers buf; auto out = buf.outputs();
            MidiEvent ev[] = {{0, MidiEvent::Type::NoteOn, note, 127}};
            eng.render(ev, 1, out, 1024); // apos o fade do choke da voz anterior
            return buf.closeL[6][700];
        };
        DrumEngine e1; e1.prepare(48000, &rig);
        CHECK(std::abs(hatAmp(e1, 42) - 0.2f) < 0.01f, "sem CC: nota 42 = fechado");
        DrumEngine e2; e2.prepare(48000, &rig);
        CHECK(std::abs(hatAmp(e2, 46) - 0.8f) < 0.01f, "sem CC: nota 46 = aberto");
        DrumEngine e3; e3.prepare(48000, &rig);
        Buffers b; auto o = b.outputs();
        MidiEvent cc[] = {{0, MidiEvent::Type::ControlChange, 4, 64}};
        e3.render(cc, 1, o, 64);
        CHECK(std::abs(hatAmp(e3, 42) - 0.4f) < 0.01f, "com CC4=64: nota 42 = meio-aberto");
        MidiEvent cc2[] = {{0, MidiEvent::Type::ControlChange, 4, 127}};
        Buffers b2; auto o2 = b2.outputs(); e3.render(cc2, 1, o2, 4800);
        CHECK(std::abs(hatAmp(e3, 42) - 0.8f) < 0.01f, "com CC4=127: nota 42 = aberto");
    }

    // --- chick, splash e choke por fechamento ---
    {
        Rig rig = makeRig(makeDcKit());
        DrumEngine eng; eng.prepare(48000, &rig);
        auto sendCc = [&](int value, int block) {
            Buffers buf; auto out = buf.outputs();
            MidiEvent ev[] = {{0, MidiEvent::Type::ControlChange, 4, value}};
            eng.render(ev, 1, out, block);
            return buf.closeL[6][block - 1];
        };
        sendCc(127, 480);                    // pedal aberto
        const float chickAmp = sendCc(0, 480); // fecha em 10 ms = chick
        CHECK(chickAmp > 0.05f, "fechamento rapido gera chick (articulacao pedal)");
        const float splashAmp = sendCc(127, 480); // abre rapido logo apos
        CHECK(splashAmp > 0.2f, "abertura rapida apos chick gera splash");
        // fechamento lento: sem chick, mas abafa a voz aberta
        DrumEngine slow; slow.prepare(48000, &rig);
        Buffers b; auto o = b.outputs();
        MidiEvent open[] = {{0, MidiEvent::Type::NoteOn, 46, 127}};
        slow.render(open, 1, o, 480);
        float tail = 1.0f;
        for (int v = 127; v >= 0; v -= 4) { // ~1.6 s fechando
            Buffers bb; auto oo = bb.outputs();
            MidiEvent ev[] = {{0, MidiEvent::Type::ControlChange, 4, v}};
            slow.render(ev, 1, oo, 2400);
            tail = bb.closeL[6][2399];
        }
        CHECK(std::abs(tail) < 0.01f, "fechar pedal abafa hat aberto (sem chick lento)");
    }

    // --- choke group (crash) e note-off opcional ---
    {
        Rig rig = makeRig(makeDcKit());
        DrumEngine eng; eng.prepare(48000, &rig);
        Buffers b; auto o = b.outputs();
        MidiEvent hit[] = {{0, MidiEvent::Type::NoteOn, 49, 127}};
        eng.render(hit, 1, o, 480);
        eng.chokeGroup(2, 10.0f);
        float tail = 1.0f;
        for (int i = 0; i < 4; ++i) {
            Buffers bb; auto oo = bb.outputs(); eng.render(nullptr, 0, oo, 480);
            tail = bb.closeL[7][479];
        }
        CHECK(std::abs(tail) < 0.001f, "choke group apaga crash");
        EngineParams p; p.chokeOnNoteOff = true; eng.setParams(p);
        Buffers b2; auto o2 = b2.outputs(); eng.render(hit, 1, o2, 480);
        MidiEvent off[] = {{0, MidiEvent::Type::NoteOff, 49, 0}};
        Buffers b3; auto o3 = b3.outputs(); eng.render(off, 1, o3, 4800);
        CHECK(std::abs(b3.closeL[7][4799]) < 0.001f, "note-off abafa quando habilitado");
    }

    // --- humanização determinística (velocity + timing) ---
    {
        Rig rig = makeRig(makeDcKit());
        auto runPattern = [&](std::uint32_t seed, Buffers& buf) {
            DrumEngine eng; eng.prepare(48000, &rig);
            EngineParams p; p.humanizeVelocity = 1.0f; p.humanizeTiming = 1.0f;
            eng.setParams(p); eng.resetSeeds(seed);
            auto out = buf.outputs();
            MidiEvent ev[] = {{0, MidiEvent::Type::NoteOn, 36, 100},
                              {500, MidiEvent::Type::NoteOn, 42, 90},
                              {1000, MidiEvent::Type::NoteOn, 49, 110},
                              {1500, MidiEvent::Type::NoteOn, 36, 80}};
            eng.render(ev, 4, out, 4096);
        };
        Buffers a, b, c;
        runPattern(7, a); runPattern(7, b); runPattern(8, c);
        CHECK(std::memcmp(a.closeL, b.closeL, sizeof(a.closeL)) == 0 &&
              std::memcmp(a.ohL, b.ohL, sizeof(a.ohL)) == 0,
              "mesma seed = render identico (humanizacao+RR)");
        CHECK(std::memcmp(a.closeL, c.closeL, sizeof(a.closeL)) != 0,
              "seed diferente = render diferente");
        // timing só atrasa, no máximo humanizeMaxMs
        DrumEngine eng; eng.prepare(48000, &rig);
        EngineParams p; p.humanizeTiming = 1.0f; p.humanizeMaxMs = 12.0f;
        eng.setParams(p);
        Buffers buf; auto out = buf.outputs();
        MidiEvent ev[] = {{0, MidiEvent::Type::NoteOn, 36, 127}};
        eng.render(ev, 1, out, 4096);
        int onset = -1;
        for (int i = 0; i < 4096; ++i) if (buf.closeL[0][i] != 0.0f) { onset = i; break; }
        CHECK(onset >= 0 && onset <= int(0.012 * 48000) + 1,
              "timing humanizado atrasa no maximo o teto (12 ms)");
    }

    // --- zero alocação no render (eventos, CC, chick, agendamento) ---
    {
        DrumEngine eng; eng.prepare(48000, &packRig);
        EngineParams p; p.humanizeVelocity = 0.7f; p.humanizeTiming = 0.7f;
        eng.setParams(p);
        Buffers buf; auto out = buf.outputs();
        MidiEvent ev[] = {{0, MidiEvent::Type::ControlChange, 4, 127},
                          {10, MidiEvent::Type::NoteOn, 36, 120},
                          {100, MidiEvent::Type::NoteOn, 38, 110},
                          {200, MidiEvent::Type::NoteOn, 42, 90},
                          {300, MidiEvent::Type::ControlChange, 4, 0},
                          {400, MidiEvent::Type::NoteOn, 49, 127}};
        eng.render(ev, 6, out, 1024); // aquecimento
        buf.clear();
        g_allocCount = 0; g_countAllocs = true;
        for (int blk = 0; blk < 50; ++blk) eng.render(ev, 6, out, 1024);
        g_countAllocs = false;
        CHECK(g_allocCount == 0, "zero alocacao em 50 blocos de render com eventos");
        CHECK(eng.activeVoices() <= VoiceEngine::kMaxVoices, "vozes limitadas a 128");
    }

    // --- roubo de voz sob stress ---
    {
        Rig rig = makeRig(makeDcKit());
        DrumEngine eng; eng.prepare(48000, &rig);
        Buffers buf; auto out = buf.outputs();
        for (int i = 0; i < 300; ++i) {
            MidiEvent ev[] = {{0, MidiEvent::Type::NoteOn, 49, 127}};
            eng.render(ev, 1, out, 32);
            buf.clear();
        }
        CHECK(eng.activeVoices() <= 128 && eng.activeVoices() > 0,
              "300 golpes: roubo mantem <=128 vozes");
    }

    if (failures) std::printf("\n%d FALHA(S) em %d verificacoes\n", failures, checks);
    else std::printf("\nTODOS OS TESTES PASSARAM (%d verificacoes)\n", checks);
    return failures ? 1 : 0;
}
