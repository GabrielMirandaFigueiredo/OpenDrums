// OpenDrums — motor novo: modelo de dados (esqueleto testável, sem JUCE).
// Código original desta frente; nenhum sample nem código do clone antigo.
#pragma once

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <memory>
#include <optional>
#include <random>
#include <string>
#include <vector>

namespace od2 {

// ---------- utilidades ----------
inline float dbToLin(float db) { return std::pow(10.0f, db / 20.0f); }
inline float linToDb(float lin) { return 20.0f * std::log10(std::max(lin, 1e-9f)); }

// Pan law de potência constante: pan -1..1 -> ganhos L/R.
struct StereoGain { float l, r; };
inline StereoGain panGains(float pan) {
    const float p = std::clamp(pan, -1.0f, 1.0f);
    const float angle = (p + 1.0f) * 0.25f * 3.14159265358979f; // 0..pi/2
    return {std::cos(angle), std::sin(angle)};
}

// ---------- microfones ----------
// Um golpe (take) carrega todos os stems de mic alinhados no tempo.
// Overhead e room são capturas estéreo do kit inteiro naquele golpe,
// não canais isolados da peça — por isso somam em buses próprios.
// Bleed = mic close de OUTRA peça capturando esta (pack multi-mic real:
// até 11 stems/take). Sem kind próprio ele somava a unity na strip e
// duplicava a peça (caixa no mic do chimbal a -3,4 dBFS no Studio Kit:
// causa principal do pico cru +5,64 dBFS da prova de conversão).
enum class MicKind { Close, Overhead, Room, Bleed };
inline constexpr int kMaxStemsPerTake = 16; // 2 close + 7 bleed + OH + room = 11 no DRSKit

// ---------- streaming com preload do ataque ----------
// Decisão Gabriel 28/12/2026 (Bleed C + streaming): em modo streaming só
// o ataque (preload, padrão 150 ms) de cada stem fica em RAM — latência
// zero no disparo, porque ele já está na memória. A cauda é decodificada
// do FLAC (lossless, amostra idêntica à carga completa) por threads de
// streaming em chunks, com cache limitado e evicção LRU dos chunks de
// stems sem voz ativa. Render nunca lê arquivo, nunca trava e nunca
// espera: chunk ainda não decodificado = silêncio naquele trecho
// (underrun contado), nunca clique nem deslocamento no tempo. A opção
// "carregar tudo na RAM" (Settings) volta ao comportamento antigo.
inline constexpr std::int64_t kStreamChunkFrames = 16384; // ~341 ms @48k
inline constexpr std::int64_t kStreamLookaheadChunks = 2; // decode à frente da voz
inline constexpr double kDefaultPreloadMs = 150.0;
inline constexpr std::size_t kDefaultStreamCacheBytes = 64u << 20; // 64 MiB

struct StreamStats {
    std::atomic<std::uint64_t> underrunStemBlocks{0}; // stem-bloco sem chunk a tempo
    std::atomic<std::uint64_t> queueDrops{0};         // fila cheia: tenta no próximo bloco
    std::atomic<std::uint64_t> streamErrors{0};       // cauda ilegível: silêncio, sem crash
    std::atomic<std::uint64_t> chunksDecoded{0};
    std::atomic<std::uint64_t> chunksEvicted{0};
    std::atomic<std::int64_t> cachedBytes{0};         // chunks vivos no cache
    std::atomic<std::int64_t> retiredBytes{0};        // evictados aguardando época segura
    std::atomic<std::uint64_t> renderEpoch{0};        // ++ por bloco de render (RCU)
};

struct StreamChunk {
    std::vector<float> ch[2];
    std::int64_t startFrame = 0;
    int frames = 0;
    std::uint64_t seq = 0; // ordem de publicação (LRU)
    std::size_t bytes() const {
        return (ch[0].size() + ch[1].size()) * sizeof(float);
    }
};

struct StreamSource;
struct StreamScheduler {
    // blocking=false é o caminho do render: nunca espera lock (try_lock
    // no Streamer); false = fila cheia/ocupada, tenta no próximo bloco.
    virtual bool enqueue(std::shared_ptr<StreamSource> src, bool blocking) = 0;
    virtual ~StreamScheduler() = default;
};

// Fonte da cauda de UM stem. Vive enquanto o kit viver (shared_ptr no
// MicStem; fila/worker seguram referência temporária). Slots de chunk são
// ponteiros atômicos: worker publica, render lê sem lock, evicção troca
// p/ nullptr e só libera depois que a época de render avança (nenhum
// bloco pode estar lendo o chunk liberado).
struct StreamSource : std::enable_shared_from_this<StreamSource> {
    enum State : int { Idle = 0, Queued = 1, Streaming = 2, Done = 3, Error = 4 };

    std::string path;
    int channels = 1;
    int sampleRate = 48000;
    int bitsPerSample = 24;
    std::int64_t totalFrames = 0;
    std::int64_t preloadFrames = 0;    // [0, preload) está no MicStem
    std::int64_t streamStartFrame = 0; // amostra do frame em streamStartOffset
    std::size_t streamStartOffset = 0; // byte do frame que contém a fronteira
    std::vector<std::atomic<StreamChunk*>> slots;
    // Por chunk: byte/amostra do frame FLAC que contém o início do chunk
    // (-1 = ainda não descoberto; worker descobre ao decodificar).
    std::vector<std::int64_t> chunkFrameOffset;
    std::vector<std::int64_t> chunkFrameStart;
    std::atomic<std::int64_t> requestedUpTo{0};
    std::atomic<int> activeVoices{0};
    // Pedido offline (requestAll/materializar): worker decodifica mesmo
    // sem voz ativa. Pedido de voz que já acabou é descartado pelo
    // worker — decodificar cauda de golpe morto rouba CPU do golpe vivo.
    std::atomic<bool> offlineRequest{false};
    std::atomic<int> state{Idle};
    std::shared_ptr<StreamStats> stats;
    std::weak_ptr<StreamScheduler> scheduler;

    StreamSource(std::string p, int ch, int sr, int bps, std::int64_t total,
                 std::int64_t preload, std::int64_t startFrame,
                 std::size_t startOffset, std::shared_ptr<StreamStats> st)
        : path(std::move(p)), channels(ch), sampleRate(sr), bitsPerSample(bps),
          totalFrames(total), preloadFrames(preload),
          streamStartFrame(startFrame), streamStartOffset(startOffset),
          stats(std::move(st)) {
        const std::int64_t tail = std::max<std::int64_t>(0, total - preload);
        const std::size_t nChunks =
            std::size_t((tail + kStreamChunkFrames - 1) / kStreamChunkFrames);
        slots = std::vector<std::atomic<StreamChunk*>>(nChunks);
        for (auto& s : slots) s.store(nullptr, std::memory_order_relaxed);
        chunkFrameOffset.assign(nChunks, -1);
        chunkFrameStart.assign(nChunks, -1);
        if (nChunks > 0) {
            chunkFrameOffset[0] = std::int64_t(streamStartOffset);
            chunkFrameStart[0] = streamStartFrame;
        }
        requestedUpTo.store(preload, std::memory_order_relaxed);
    }
    StreamSource(const StreamSource&) = delete;
    StreamSource& operator=(const StreamSource&) = delete;
    ~StreamSource() {
        for (auto& s : slots) delete s.load(std::memory_order_relaxed);
    }

    std::int64_t chunkCount() const { return std::int64_t(slots.size()); }
    std::int64_t chunkStart(std::int64_t i) const {
        return preloadFrames + i * kStreamChunkFrames;
    }
    bool chunkReady(std::int64_t i) const {
        return i >= 0 && i < chunkCount() &&
               slots[std::size_t(i)].load(std::memory_order_acquire) != nullptr;
    }
    // Todos os chunks que cobrem [from, upTo) da cauda estão no cache?
    bool rangeReady(std::int64_t from, std::int64_t upTo) const {
        const std::int64_t begin = std::max(from, preloadFrames);
        const std::int64_t end = std::min(upTo, totalFrames);
        if (begin >= end) return true;
        const std::int64_t first = (begin - preloadFrames) / kStreamChunkFrames;
        const std::int64_t last = (end - 1 - preloadFrames) / kStreamChunkFrames;
        for (std::int64_t i = first; i <= last; ++i)
            if (!chunkReady(i)) return false;
        return true;
    }
    float sample(int ch, std::int64_t idx) const {
        if (idx < preloadFrames || idx >= totalFrames) return 0.0f;
        const std::int64_t rel = idx - preloadFrames;
        StreamChunk* chunk =
            slots[std::size_t(rel / kStreamChunkFrames)].load(
                std::memory_order_acquire);
        if (!chunk) return 0.0f; // underrun: silêncio, nunca espera
        const std::int64_t off = idx - chunk->startFrame;
        if (off < 0 || off >= chunk->frames) return 0.0f;
        const auto& data = chunk->ch[ch == 1 && channels == 2 ? 1 : 0];
        return off < std::int64_t(data.size()) ? data[std::size_t(off)] : 0.0f;
    }
    // Pede decode até upTo (render: blocking=false; offline/teste: true,
    // com retry após erro). Retorna true se já está pronto ou enfileirou.
    bool requestRange(std::int64_t from, std::int64_t upTo, bool blocking = false) {
        if (blocking) offlineRequest.store(true, std::memory_order_release);
        upTo = std::min(upTo, totalFrames);
        std::int64_t cur = requestedUpTo.load(std::memory_order_relaxed);
        while (cur < upTo &&
               !requestedUpTo.compare_exchange_weak(cur, upTo,
                                                    std::memory_order_relaxed)) {
        }
        if (rangeReady(from, upTo)) return true;
        int expected = state.load(std::memory_order_relaxed);
        while (expected == Idle || expected == Done || (blocking && expected == Error)) {
            if (state.compare_exchange_weak(expected, Queued,
                                            std::memory_order_acq_rel))
                break;
            if (expected != Idle && expected != Done && !(blocking && expected == Error))
                return false; // já enfileirado/streamando
        }
        if (expected != Idle && expected != Done && !(blocking && expected == Error))
            return false;
        auto sched = scheduler.lock();
        if (!sched || !sched->enqueue(shared_from_this(), blocking)) {
            state.store(Idle, std::memory_order_release);
            if (stats && !blocking)
                stats->queueDrops.fetch_add(1, std::memory_order_relaxed);
            return false;
        }
        return true;
    }
};

struct MicStem {
    MicKind kind = MicKind::Close;
    std::string name;          // mic de origem ("snare-top", "hihat"...) p/ bleed/roteamento futuro
    std::vector<float> left;   // RAM: tudo, ou só o preload em streaming. Mono: right vazio
    std::vector<float> right;
    float gainDb = 0.0f;       // calibração da conversão (não normalização por arquivo)
    bool invertPolarity = false;
    int delaySamples = 0;      // alinhamento opcional do mic (>= 0)
    int channels = 0;          // 0 = inferir de right (stems em memória/teste)
    std::int64_t totalFrames = 0; // 0 = left.size() (carga completa)
    std::shared_ptr<StreamSource> stream; // cauda fora da RAM (streaming)
    std::size_t frames() const {
        return totalFrames > 0 ? std::size_t(totalFrames) : left.size();
    }
    std::size_t residentFrames() const { return left.size(); }
    bool isStereo() const { return channels ? channels == 2 : !right.empty(); }
    float sample(int ch, std::int64_t idx) const {
        if (idx < 0) return 0.0f;
        if (idx < std::int64_t(left.size()))
            return (ch == 1 && isStereo()) ? right[std::size_t(idx)]
                                           : left[std::size_t(idx)];
        return stream ? stream->sample(ch, idx) : 0.0f;
    }
};

// Um take = uma execução gravada: mesma posição de leitura em todos os stems.
// Round-robin escolhe o take inteiro; nunca mistura close de um take com
// overhead de outro (quebraria fase e bleed).
struct Take {
    std::vector<MicStem> stems;
    double sampleRate = 48000.0; // SR nativo do pack (preservado na conversão);
                                 // passo de leitura = tune * sampleRate/hostSR
    const MicStem* stem(MicKind k) const {
        for (const auto& s : stems) if (s.kind == k) return &s;
        return nullptr;
    }
    std::size_t frames() const {
        std::size_t n = 0;
        for (const auto& s : stems) n = std::max(n, s.frames());
        return n;
    }
};

struct VelocityLayer {
    int velMin = 1;
    int velMax = 127;
    std::vector<Take> roundRobin; // takes alternativos da mesma camada
};

struct Articulation {
    std::string id;                 // "hit", "rimshot", "closed", "open", "bell"...
    float openness = -1.0f;         // só hi-hat: 0 fechado .. 1 aberto; -1 = não se aplica
    float gainDb = 0.0f;            // trim de calibração da articulação (CALIBRACAO-GANHOS.md)
    std::vector<VelocityLayer> layers; // ordenadas por velMin, sem buracos (validado na conversão)
};

struct Piece {
    std::string id;        // "studio-snare-14x55"
    std::string family;    // kick, snare, tom, hihat, cymbal, perc...
    std::string label;
    std::optional<float> diameterIn; // tamanho real; nullopt = desconhecido (nunca inventar)
    std::optional<float> depthIn;
    std::string finishId;  // sprite/material na tela (troca de peça visível)
    float gainDb = 0.0f;
    float tuneSemitones = 0.0f;
    std::vector<Articulation> articulations;
    const Articulation* articulation(const std::string& id) const {
        for (const auto& a : articulations) if (a.id == id) return &a;
        return nullptr;
    }
};

// Slot = lugar no kit (strip, choke, posição). Peça de família compatível
// entra em qualquer slot da família, vinda de qualquer kit/biblioteca.
struct Slot {
    std::string id;        // kick, snare, tom1... (ver strips)
    std::string family;
    int strip = -1;        // 0..13 ou -1 (percussão remapeia; ver MOTOR-NOVO.md)
    int chokeGroup = 0;    // 0 = sem choke; hi-hat = 1; crashes podem ter grupo próprio
    const Piece* piece = nullptr;
};

struct Kit {
    std::string id;
    std::string name;
    std::string license;   // SPDX + atribuição (CC-BY entra no NOTICE e na tela About)
    std::string attribution;
    std::vector<Piece> pieces;
    std::vector<Slot> slots;
    // Streaming: scheduler (Streamer, streaming.hpp) + estatísticas.
    // Nulo em carga completa ("carregar tudo na RAM"). Destruir o Kit
    // para as threads de streaming antes de liberar os stems (ordem de
    // destruição dos membros: streamer/stats declarados por último,
    // destruídos primeiro; a fila segura as fontes até o join).
    std::shared_ptr<StreamScheduler> streamer;
    std::shared_ptr<StreamStats> streamStats;
    bool streamedLoad = false;
};

// ---------- seleção de camada e round-robin ----------
// Camada cuja faixa contém a velocity; fora das faixas, a mais próxima.
inline const VelocityLayer* selectLayer(const Articulation& art, int velocity) {
    if (art.layers.empty()) return nullptr;
    const int v = std::clamp(velocity, 1, 127);
    for (const auto& l : art.layers)
        if (v >= l.velMin && v <= l.velMax) return &l;
    const VelocityLayer* best = &art.layers.front();
    int bestDist = 1000;
    for (const auto& l : art.layers) {
        const int d = v < l.velMin ? l.velMin - v : v - l.velMax;
        if (d < bestDist) { bestDist = d; best = &l; }
    }
    return best;
}

// Round-robin sem repetir o take anterior (evita "metralhadora" audível).
// Determinístico com seed: testes e renders offline reproduzíveis.
struct RoundRobin {
    std::mt19937 rng;
    int last = -1;
    explicit RoundRobin(std::uint32_t seed = 1) : rng(seed) {}
    int next(int count) {
        if (count <= 1) { last = 0; return 0; }
        std::uniform_int_distribution<int> dist(0, count - 1);
        int pick = dist(rng);
        if (pick == last) pick = (pick + 1) % count;
        last = pick;
        return pick;
    }
};

// Ganho de compensação dentro da camada: velocity no topo da camada = 1,
// na base = floor (evita salto de volume entre camadas vizinhas).
// floor 0,82 (-1,7 dB): degrau gravado entre camadas vizinhas no Studio
// Kit é ~1-3 dB nas camadas altas; o floor antigo 0,55 (-5,2 dB) fazia o
// golpe INVERTER na fronteira (bater mais forte = mais baixo). Medido em
// CALIBRACAO-GANHOS.md.
inline float layerVelocityGain(const VelocityLayer& layer, int velocity, float floorGain = 0.82f) {
    const int span = std::max(1, layer.velMax - layer.velMin);
    const float t = std::clamp(float(velocity - layer.velMin) / float(span), 0.0f, 1.0f);
    return floorGain + (1.0f - floorGain) * t;
}

// ---------- hi-hat contínuo (CC) ----------
// openness 0..1 a partir do CC (padrão CC4; invertível p/ pedais ao contrário).
inline float opennessFromCc(int ccValue, bool invert = false) {
    float v = std::clamp(ccValue, 0, 127) / 127.0f;
    return invert ? 1.0f - v : v;
}

// Escolhe a articulação de abertura mais próxima, com histerese para não
// oscilar entre duas articulações quando o pedal fica na fronteira.
struct HatSelector {
    int current = -1;
    float hysteresis = 0.04f;
    // opennessLevels: aberturas das articulações disponíveis, ordenadas.
    int select(const std::vector<float>& opennessLevels, float openness) {
        return select(opennessLevels.data(), int(opennessLevels.size()), openness);
    }
    // Versão sem alocação (array fixo do player, caminho de render).
    int select(const float* opennessLevels, int count, float openness) {
        if (count <= 0) return -1;
        int best = 0;
        float bestDist = 1e9f;
        for (int i = 0; i < count; ++i) {
            float d = std::abs(opennessLevels[std::size_t(i)] - openness);
            if (i == current) d -= hysteresis; // favorece ficar onde está
            if (d < bestDist) { bestDist = d; best = i; }
        }
        current = best;
        return best;
    }
};

// Detecta "chick" do pedal: fechamento rápido cruzando o limiar.
// Retorna velocity estimada 1..127, ou 0 se não houve chick.
struct PedalChick {
    float prevOpenness = 1.0f;
    double prevTimeSec = 0.0;
    int update(float openness, double timeSec) {
        const double dt = std::max(1e-4, timeSec - prevTimeSec);
        const float speed = (prevOpenness - openness) / float(dt); // fechando = positivo
        const bool crossed = prevOpenness > 0.12f && openness <= 0.12f;
        prevOpenness = openness;
        prevTimeSec = timeSec;
        if (!crossed || speed < 1.5f) return 0; // fechamento lento = sem chick
        return std::clamp(int(30.0f + speed * 18.0f), 1, 127);
    }
};

// ---------- humanização ----------
// Seed fixa = mesmo render offline. Timing só atrasa (nunca adianta além do
// buffer de latência declarado); ver MOTOR-NOVO.md §humanização.
struct Humanizer {
    std::mt19937 rng;
    explicit Humanizer(std::uint32_t seed = 42) : rng(seed) {}
    // amount 0..1; devolve atraso em ms, 0..maxMs*amount (distribuição triangular)
    float timingDelayMs(float amount, float maxMs = 12.0f) {
        if (amount <= 0.0f) return 0.0f;
        std::uniform_real_distribution<float> u(0.0f, 1.0f);
        const float tri = 0.5f * (u(rng) + u(rng)); // concentra perto do centro
        return tri * maxMs * std::clamp(amount, 0.0f, 1.0f);
    }
    // velocity humanizada: desvio proporcional, sem apagar acentos intencionais
    int velocity(int vel, float amount) {
        if (amount <= 0.0f) return vel;
        std::uniform_real_distribution<float> u(-1.0f, 1.0f);
        const float dev = u(rng) * 0.18f * std::clamp(amount, 0.0f, 1.0f);
        return std::clamp(int(std::round(vel * (1.0f + dev))), 1, 127);
    }
};

} // namespace od2
