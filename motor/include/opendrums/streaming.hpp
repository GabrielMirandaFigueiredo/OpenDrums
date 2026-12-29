// OpenDrums — motor novo: threads de streaming da cauda dos stems.
// Ver model.hpp (StreamSource) e flac.hpp (decoder incremental).
// Contrato RT: o render só enfileira pedido (try_lock, fila pré-alocada)
// e lê chunks publicados por ponteiro atômico. Quem lê disco e decodifica
// FLAC são estas threads. Falha de disco/FLAC na cauda = silêncio naquele
// stem + contador de erro (fallback seguro), nunca crash nem espera.
#pragma once

#include "flac.hpp"
#include "model.hpp"

#include <chrono>
#include <condition_variable>
#include <deque>
#include <fstream>
#include <mutex>
#include <thread>

namespace od2 {

class Streamer : public StreamScheduler,
                 public std::enable_shared_from_this<Streamer> {
public:
    explicit Streamer(std::size_t cacheBudgetBytes = kDefaultStreamCacheBytes,
                      std::shared_ptr<StreamStats> stats = nullptr)
        : cacheBudget_(cacheBudgetBytes),
          stats_(stats ? std::move(stats) : std::make_shared<StreamStats>()) {}
    ~Streamer() override { stop(); }
    Streamer(const Streamer&) = delete;
    Streamer& operator=(const Streamer&) = delete;

    const std::shared_ptr<StreamStats>& stats() const { return stats_; }
    std::size_t cacheBudget() const { return cacheBudget_; }
    void setCacheBudget(std::size_t bytes) { cacheBudget_ = bytes; }

    // Registra a fonte (carga/adoção de peça): liga o scheduler e entra
    // no registro varrido pela evicção LRU. Thread de carga/mensagem.
    void registerSource(const std::shared_ptr<StreamSource>& src) {
        if (!src) return;
        src->scheduler = weak_from_this();
        // Estatísticas do kit destino (peça doadora nasce com as do pack
        // dela; sem migrar, cache/underrun da peça não contariam aqui).
        src->stats = stats_;
        std::lock_guard<std::mutex> lock(registryMutex_);
        registry_.push_back(src);
    }

    void start(int workers = 2) {
        if (started_) return;
        started_ = true;
        stop_.store(false, std::memory_order_release);
        workers = std::clamp(workers, 1, 8);
        for (int i = 0; i < workers; ++i)
            threads_.emplace_back([this] { workerLoop(); });
    }

    // Para e junta as threads. Chamado na destruição do kit (fora do
    // render, vozes já encerradas — mesma garantia dos takes).
    void stop() {
        if (!started_) { freeRetired(true); return; }
        stop_.store(true, std::memory_order_release);
        cv_.notify_all();
        for (auto& t : threads_) if (t.joinable()) t.join();
        threads_.clear();
        started_ = false;
        {
            std::lock_guard<std::mutex> lock(mutex_);
            queue_.clear();
        }
        freeRetired(true);
    }
    bool started() const { return started_; }

    bool enqueue(std::shared_ptr<StreamSource> src, bool blocking) override {
        std::unique_lock<std::mutex> lock(mutex_, std::defer_lock);
        if (blocking) lock.lock();
        else if (!lock.try_lock()) return false; // render nunca espera
        if (stop_.load(std::memory_order_acquire) || queue_.size() >= kQueueCap)
            return false;
        queue_.push_back(std::move(src));
        lock.unlock();
        cv_.notify_one();
        return true;
    }

    // Offline/teste/materialização: espera fila vazia e workers ociosos.
    bool waitIdle(int timeoutMs = 30000) {
        const auto deadline = std::chrono::steady_clock::now() +
                              std::chrono::milliseconds(timeoutMs);
        while (std::chrono::steady_clock::now() < deadline) {
            bool empty;
            {
                std::lock_guard<std::mutex> lock(mutex_);
                empty = queue_.empty();
            }
            if (empty && activeWorkers_.load(std::memory_order_acquire) == 0) {
                evictIfNeeded();
                return true;
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        return false;
    }

    // Libera chunks evictados cuja época de render já passou (RCU).
    // Chamado pelos workers; a UI/teste pode chamar p/ coletar sem render.
    void collectRetired() { freeRetired(false); }

private:
    static constexpr std::size_t kQueueCap = 4096;

    void workerLoop() {
        while (true) {
            std::shared_ptr<StreamSource> src;
            {
                std::unique_lock<std::mutex> lock(mutex_);
                cv_.wait(lock, [&] {
                    return stop_.load(std::memory_order_acquire) || !queue_.empty();
                });
                if (stop_.load(std::memory_order_acquire)) return;
                src = queue_.front();
                queue_.pop_front();
            }
            activeWorkers_.fetch_add(1, std::memory_order_acq_rel);
            process(src);
            activeWorkers_.fetch_sub(1, std::memory_order_acq_rel);
            evictIfNeeded();
            freeRetired(false);
        }
    }

    void process(const std::shared_ptr<StreamSource>& src) {
        src->state.store(StreamSource::Streaming, std::memory_order_release);
        while (!stop_.load(std::memory_order_acquire)) {
            if (src->activeVoices.load(std::memory_order_acquire) == 0 &&
                !src->offlineRequest.load(std::memory_order_acquire)) {
                // Golpe já acabou: não decodifica cauda morta.
                src->state.store(StreamSource::Idle, std::memory_order_release);
                return;
            }
            const std::int64_t requested =
                src->requestedUpTo.load(std::memory_order_acquire);
            std::int64_t missing = -1;
            for (std::int64_t i = 0; i < src->chunkCount(); ++i) {
                if (src->chunkStart(i) >= requested) break;
                if (!src->chunkReady(i)) { missing = i; break; }
            }
            if (missing < 0) {
                const bool all = src->rangeReady(src->preloadFrames, src->totalFrames);
                if (all) src->offlineRequest.store(false, std::memory_order_release);
                src->state.store(all ? StreamSource::Done : StreamSource::Idle,
                                 std::memory_order_release);
                return;
            }
            if (!decodeFrom(src, missing, requested)) {
                if (stop_.load(std::memory_order_acquire)) {
                    src->state.store(StreamSource::Idle, std::memory_order_release);
                } else {
                    // Fallback seguro: ataque já tocou; cauda vira silêncio
                    // e o erro fica contado p/ a UI mostrar.
                    src->state.store(StreamSource::Error, std::memory_order_release);
                    stats_->streamErrors.fetch_add(1, std::memory_order_relaxed);
                }
                return;
            }
        }
        src->state.store(StreamSource::Idle, std::memory_order_release);
    }

    // Decodifica sequencialmente a partir do frame que contém o chunk
    // `firstMissing` (offset conhecido) ou da fronteira do preload,
    // publicando chunks até cobrir `requested` ou o fim do stem.
    bool decodeFrom(const std::shared_ptr<StreamSource>& src,
                    std::int64_t firstMissing, std::int64_t requested) {
        std::int64_t frameOffset = src->chunkFrameOffset[std::size_t(firstMissing)];
        std::int64_t frameSample = src->chunkFrameStart[std::size_t(firstMissing)];
        if (frameOffset < 0) {
            frameOffset = std::int64_t(src->streamStartOffset);
            frameSample = src->streamStartFrame;
        }
        std::ifstream file(src->path, std::ios::binary);
        if (!file) return false;
        file.seekg(std::streamoff(frameOffset));
        if (!file) return false;

        FlacInfo info;
        info.sampleRate = src->sampleRate;
        info.channels = src->channels;
        info.bitsPerSample = src->bitsPerSample;
        info.totalFrames = src->totalFrames;

        std::vector<std::uint8_t> buffer;
        std::int64_t baseOffset = frameOffset; // byte de buffer[0] no arquivo
        std::size_t pos = 0;                   // próximo frame em buffer
        bool eof = false;
        std::int64_t curSample = frameSample;
        std::unique_ptr<StreamChunk> filling;
        std::int64_t fillingIdx = -1;

        auto publish = [&](std::unique_ptr<StreamChunk>&& chunk, std::int64_t idx) {
            StreamChunk* raw = chunk.release();
            raw->seq = seqCounter_.fetch_add(1, std::memory_order_relaxed) + 1;
            StreamChunk* expected = nullptr;
            if (src->slots[std::size_t(idx)].compare_exchange_strong(
                    expected, raw, std::memory_order_acq_rel)) {
                stats_->cachedBytes.fetch_add(std::int64_t(raw->bytes()),
                                              std::memory_order_relaxed);
                stats_->chunksDecoded.fetch_add(1, std::memory_order_relaxed);
            } else {
                delete raw; // outro worker publicou antes
            }
        };

        while (curSample < src->totalFrames &&
               !stop_.load(std::memory_order_acquire)) {
            if (src->activeVoices.load(std::memory_order_acquire) == 0 &&
                !src->offlineRequest.load(std::memory_order_acquire))
                break; // voz acabou no meio: para de decodificar
            if (src->rangeReady(src->preloadFrames, requested))
                break; // pedido coberto (chunk parcial em curso é descartado)
            std::vector<std::vector<float>> frame;
            std::int64_t frameFrames = 0;
            std::size_t nextPos = pos;
            std::string error;
            FlacStatus st = decodeFlacFrame(buffer, pos, info, frame, frameFrames,
                                            nextPos, error, eof);
            if (st == FlacStatus::NeedMore) {
                const std::size_t oldSize = buffer.size();
                buffer.resize(oldSize + (256u << 10));
                file.read(reinterpret_cast<char*>(buffer.data() + oldSize),
                          std::streamsize(256u << 10));
                const std::size_t got = std::size_t(file.gcount());
                buffer.resize(oldSize + got);
                if (got == 0) eof = true;
                continue;
            }
            if (st != FlacStatus::Ok || frameFrames <= 0) return false;
            const std::int64_t frameByteOffset = baseOffset + std::int64_t(pos);
            pos = nextPos;
            if (pos > (1u << 20)) { // compacta: memória do worker é O(frame)
                buffer.erase(buffer.begin(), buffer.begin() + std::ptrdiff_t(pos));
                baseOffset += std::int64_t(pos);
                pos = 0;
            }
            const std::int64_t frameEnd = curSample + frameFrames;
            if (frameEnd > src->totalFrames) return false; // STREAMINFO mentiu
            // Descobre offset dos chunks que começam neste frame (seek futuro).
            for (std::int64_t i = 0; i < src->chunkCount(); ++i) {
                const std::int64_t cs = src->chunkStart(i);
                if (cs >= frameEnd) break;
                if (cs >= curSample && src->chunkFrameOffset[std::size_t(i)] < 0) {
                    src->chunkFrameOffset[std::size_t(i)] = frameByteOffset;
                    src->chunkFrameStart[std::size_t(i)] = curSample;
                }
            }
            // Preenche os chunks que este frame cobre (só a cauda).
            const std::int64_t segBegin = std::max(curSample, src->preloadFrames);
            std::int64_t at = segBegin;
            while (at < frameEnd) {
                const std::int64_t idx = (at - src->preloadFrames) / kStreamChunkFrames;
                const std::int64_t chunkBegin = src->chunkStart(idx);
                const std::int64_t chunkEnd =
                    std::min(chunkBegin + kStreamChunkFrames, src->totalFrames);
                const std::int64_t segEnd = std::min(frameEnd, chunkEnd);
                if (!src->chunkReady(idx)) {
                    if (!filling || fillingIdx != idx) {
                        if (filling) publish(std::move(filling), fillingIdx);
                        filling = std::make_unique<StreamChunk>();
                        fillingIdx = idx;
                        filling->startFrame = chunkBegin;
                        filling->frames = int(chunkEnd - chunkBegin);
                        for (int ch = 0; ch < src->channels; ++ch)
                            filling->ch[ch].assign(std::size_t(filling->frames), 0.0f);
                    }
                    for (int ch = 0; ch < src->channels; ++ch)
                        for (std::int64_t s = at; s < segEnd; ++s)
                            filling->ch[ch][std::size_t(s - chunkBegin)] =
                                frame[std::size_t(ch)][std::size_t(s - curSample)];
                    if (segEnd == chunkEnd) publish(std::move(filling), idx);
                } else if (filling && fillingIdx == idx) {
                    filling.reset(); // já publicado por outro caminho
                    fillingIdx = -1;
                }
                at = segEnd;
            }
            curSample = frameEnd;
        }
        if (filling) {
            // Só publica chunk completo; parcial volta a ser pedido depois.
            if (filling->startFrame + filling->frames <= curSample)
                publish(std::move(filling), fillingIdx);
        }
        if (stop_.load(std::memory_order_acquire)) return true;
        if (src->activeVoices.load(std::memory_order_acquire) == 0 &&
            !src->offlineRequest.load(std::memory_order_acquire))
            return true; // abortado por voz encerrada, não é erro
        // Sucesso = cobriu o pedido ou chegou ao fim; EOF antes = erro.
        return src->rangeReady(src->preloadFrames, requested) ||
               curSample >= src->totalFrames;
    }

    // Cache limitado: evicta LRU de stems sem voz ativa e sem decode em
    // curso. Chunk de voz ativa nunca é evictado (orçamento pode ser
    // excedido temporariamente — preferível a silêncio no meio do golpe).
    void evictIfNeeded() {
        if (stats_->cachedBytes.load(std::memory_order_relaxed) <=
            std::int64_t(cacheBudget_))
            return;
        std::unique_lock<std::mutex> evictLock(evictMutex_, std::try_to_lock);
        if (!evictLock.owns_lock()) return;
        std::vector<std::weak_ptr<StreamSource>> registry;
        {
            std::lock_guard<std::mutex> lock(registryMutex_);
            registry = registry_;
            // limpa fontes mortas de kits/peças descartados
            registry_.erase(std::remove_if(registry_.begin(), registry_.end(),
                                           [](const std::weak_ptr<StreamSource>& w) {
                                               return w.expired();
                                           }),
                            registry_.end());
        }
        // Uma varredura só: coleta candidatos de fontes inativas, ordena
        // por seq (LRU) e evicta até caber. Revarrer o registro inteiro
        // (milhares de stems) por chunk evictado era O(n²) e travava o
        // worker em kit pesado.
        struct Candidate {
            std::uint64_t seq;
            std::shared_ptr<StreamSource> src;
            std::int64_t idx;
        };
        std::vector<Candidate> candidates;
        for (auto& weak : registry) {
            auto src = weak.lock();
            if (!src) continue;
            if (src->activeVoices.load(std::memory_order_acquire) > 0) continue;
            const int st = src->state.load(std::memory_order_acquire);
            if (st == StreamSource::Streaming || st == StreamSource::Queued)
                continue;
            for (std::int64_t i = 0; i < src->chunkCount(); ++i) {
                StreamChunk* chunk =
                    src->slots[std::size_t(i)].load(std::memory_order_acquire);
                if (chunk) candidates.push_back({chunk->seq, src, i});
            }
        }
        std::sort(candidates.begin(), candidates.end(),
                  [](const Candidate& a, const Candidate& b) {
                      return a.seq < b.seq;
                  });
        for (auto& cand : candidates) {
            if (stats_->cachedBytes.load(std::memory_order_relaxed) <=
                std::int64_t(cacheBudget_))
                break;
            // Voz pode ter começado depois da varredura: não evicta dela.
            if (cand.src->activeVoices.load(std::memory_order_acquire) > 0)
                continue;
            StreamChunk* chunk = cand.src->slots[std::size_t(cand.idx)].exchange(
                nullptr, std::memory_order_acq_rel);
            if (!chunk) continue;
            stats_->cachedBytes.fetch_sub(std::int64_t(chunk->bytes()),
                                          std::memory_order_relaxed);
            stats_->chunksEvicted.fetch_add(1, std::memory_order_relaxed);
            std::lock_guard<std::mutex> lock(retiredMutex_);
            retired_.push_back({chunk, stats_->renderEpoch.load(
                                           std::memory_order_acquire)});
            stats_->retiredBytes.fetch_add(std::int64_t(chunk->bytes()),
                                           std::memory_order_relaxed);
        }
        // Sem candidato (tudo ativo): excede o orçamento, sem silêncio.
    }

    void freeRetired(bool force) {
        std::lock_guard<std::mutex> lock(retiredMutex_);
        const std::uint64_t epoch =
            stats_->renderEpoch.load(std::memory_order_acquire);
        auto it = retired_.begin();
        while (it != retired_.end()) {
            // +2 épocas: nenhum bloco que leu o ponteiro continua rodando.
            if (force || epoch >= it->second + 2) {
                stats_->retiredBytes.fetch_sub(
                    std::int64_t(it->first->bytes()), std::memory_order_relaxed);
                delete it->first;
                it = retired_.erase(it);
            } else {
                ++it;
            }
        }
    }

    std::size_t cacheBudget_;
    std::shared_ptr<StreamStats> stats_;
    std::mutex mutex_;
    std::condition_variable cv_;
    std::deque<std::shared_ptr<StreamSource>> queue_;
    std::vector<std::thread> threads_;
    bool started_ = false;
    std::atomic<bool> stop_{false};
    std::atomic<int> activeWorkers_{0};
    std::atomic<std::uint64_t> seqCounter_{0};
    std::mutex registryMutex_;
    std::vector<std::weak_ptr<StreamSource>> registry_;
    std::mutex evictMutex_;
    std::mutex retiredMutex_;
    std::vector<std::pair<StreamChunk*, std::uint64_t>> retired_;
};

inline std::shared_ptr<Streamer> streamerOf(Kit& kit) {
    return std::dynamic_pointer_cast<Streamer>(kit.streamer);
}

// Pede a cauda inteira de todos os stems (offline/teste/materialização).
inline void requestAllStreaming(Kit& kit) {
    for (auto& piece : kit.pieces)
        for (auto& art : piece.articulations)
            for (auto& layer : art.layers)
                for (auto& take : layer.roundRobin)
                    for (auto& stem : take.stems)
                        if (stem.stream)
                            stem.stream->requestRange(0, stem.stream->totalFrames,
                                                      true);
}

inline bool waitStreamingIdle(Kit& kit, int timeoutMs = 30000) {
    auto streamer = streamerOf(kit);
    return !streamer || streamer->waitIdle(timeoutMs);
}

// Traz a cauda p/ a RAM (fallback: peça streamada entrando em kit RAM,
// ou desligar streaming sem recarregar). False = trecho ilegível virou
// silêncio (erro contado nas estatísticas), nunca crash.
inline bool materializeStem(MicStem& stem) {
    if (!stem.stream) return true;
    auto src = stem.stream;
    src->activeVoices.fetch_add(1, std::memory_order_acq_rel); // anti-evicção
    int idleTries = 0;
    while (!src->rangeReady(src->preloadFrames, src->totalFrames)) {
        src->requestRange(0, src->totalFrames, true);
        const int st = src->state.load(std::memory_order_acquire);
        if (st == StreamSource::Error) break;
        if (st == StreamSource::Idle &&
            !src->rangeReady(src->preloadFrames, src->totalFrames)) {
            // fila cheia ou scheduler morto: tenta de novo um pouco,
            // depois desiste p/ silêncio (fallback, sem travar a carga)
            if (++idleTries > 5000) break;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    const bool ok = src->rangeReady(src->preloadFrames, src->totalFrames);
    std::vector<float> left(std::size_t(src->totalFrames), 0.0f);
    std::vector<float> right;
    if (src->channels == 2) right.assign(std::size_t(src->totalFrames), 0.0f);
    for (std::int64_t i = 0; i < src->totalFrames; ++i) {
        left[std::size_t(i)] = stem.sample(0, i);
        if (src->channels == 2) right[std::size_t(i)] = stem.sample(1, i);
    }
    stem.left = std::move(left);
    stem.right = std::move(right);
    stem.channels = src->channels;
    stem.totalFrames = src->totalFrames;
    stem.stream.reset();
    src->activeVoices.fetch_sub(1, std::memory_order_acq_rel);
    return ok;
}

// Peça vinda de outro pack (troca de peça): religa as fontes ao streamer
// do kit destino; kit destino em RAM materializa a cauda.
inline bool adoptPieceStreaming(Kit& dst, Piece& piece) {
    auto streamer = streamerOf(dst);
    bool ok = true;
    for (auto& art : piece.articulations)
        for (auto& layer : art.layers)
            for (auto& take : layer.roundRobin)
                for (auto& stem : take.stems) {
                    if (!stem.stream) continue;
                    if (streamer) streamer->registerSource(stem.stream);
                    else ok = materializeStem(stem) && ok;
                }
    return ok;
}

} // namespace od2
