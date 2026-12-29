// OpenDrums — motor novo: carga e validação de pack de kit (fase 2).
// Formato (MOTOR-NOVO.md §4): diretório com kit.json + audio/*.flac (um FLAC
// por stem) + LICENSE.txt/NOTICE.txt. Thread de carga apenas.
//
// Dois modos (decisão Gabriel 28/12/2026, Bleed C + streaming):
//  - streaming: só o preload do ataque de cada stem entra em RAM (padrão
//    150 ms); a cauda é decodificada do FLAC sob demanda pelas threads de
//    streaming (streaming.hpp), lossless e sem latência no disparo.
//    Stem que não dá p/ streamar (STREAMINFO sem total, prefixo ilegível
//    mas arquivo íntegro) cai p/ RAM completa — fallback contado no
//    relatório, nunca silencioso.
//  - loadAllRam ("carregar tudo na RAM" nas Settings): comportamento
//    antigo, arquivo inteiro decodificado na carga. É o padrão desta
//    biblioteca p/ ferramentas offline determinísticas; o processor
//    pede streaming salvo a opção ligada.
// Erro de conversão é erro (stem faltando, duração divergente, camada com
// buraco, sem licença) — nunca warning silencioso. Em streaming, a
// validação CRC da cauda é adiada p/ o decode da cauda (erro lá vira
// silêncio + contador, ver Streamer); header/preload são validados já.
#pragma once

#include "engine.hpp"
#include "flac.hpp"
#include "json.hpp"
#include "streaming.hpp"

#include <cmath>
#include <cstdio>
#include <fstream>
#include <set>
#include <sstream>
#include <thread>

namespace od2 {

// Famílias compatíveis p/ troca de peça no slot (MOTOR-NOVO.md §3.1).
inline bool familyCompatible(const std::string& slotFamily, const std::string& pieceFamily) {
    if (slotFamily == pieceFamily) return true;
    auto group = [](const std::string& f) {
        if (f == "crash" || f == "ride" || f == "splash" || f == "china" || f == "cymbal")
            return 1;
        if (f == "tom" || f == "floor") return 2;
        return 0;
    };
    const int a = group(slotFamily), b = group(pieceFamily);
    return a != 0 && a == b;
}

struct LoadOptions {
    bool loadAllRam = true; // biblioteca: RAM; processor: streaming salvo Settings
    double preloadMs = kDefaultPreloadMs;
    std::size_t streamCacheBytes = kDefaultStreamCacheBytes;
    int streamWorkers = 4; // take com bleed = até 13 stems pedindo juntos
    int loadThreads = 0; // 0 = auto (até 8); decode do preload em paralelo
};

struct PackReport {
    std::size_t decodedBytes = 0; // float32 residente em RAM após a carga
    std::size_t fullDecodedBytes = 0; // quanto seria tudo em RAM
    bool streaming = false;
    double preloadMs = 0.0;
    int streamedStems = 0;  // cauda fora da RAM
    int fallbackStems = 0;  // streaming impossível: stem inteiro em RAM
    int pieces = 0, articulations = 0, layers = 0, takes = 0, stems = 0;
    double longestTakeSec = 0.0;
    std::set<int> sampleRates;
    std::set<std::string> micKinds; // quais mics o kit realmente tem
};

// Validação estrutural do Kit já montado (também usada em teste com mutações).
// Retorna lista de erros; vazia = válido.
inline std::vector<std::string> validateKit(const Kit& kit) {
    std::vector<std::string> errs;
    if (kit.id.empty()) errs.push_back("kit sem id");
    if (kit.license.empty()) errs.push_back("kit sem licenca (pack nao e gerado sem licenca confirmada)");
    if (kit.pieces.empty()) errs.push_back("kit sem pecas");
    if (kit.slots.empty()) errs.push_back("kit sem slots");
    std::set<std::string> pieceIds, slotIds;
    for (const auto& piece : kit.pieces) {
        if (!pieceIds.insert(piece.id).second) errs.push_back("peca duplicada: " + piece.id);
        if (piece.articulations.empty()) errs.push_back("peca sem articulacao: " + piece.id);
        std::set<std::string> artIds;
        for (const auto& art : piece.articulations) {
            const std::string where = piece.id + "/" + art.id;
            if (!artIds.insert(art.id).second) errs.push_back("articulacao duplicada: " + where);
            if (art.layers.empty()) { errs.push_back("articulacao sem camada: " + where); continue; }
            int expectMin = -1;
            for (const auto& layer : art.layers) {
                if (layer.velMin < 1 || layer.velMax > 127 || layer.velMin > layer.velMax)
                    errs.push_back("faixa de velocity invalida: " + where);
                if (expectMin >= 0 && layer.velMin != expectMin)
                    errs.push_back("camada com buraco/sobreposicao: " + where);
                expectMin = layer.velMax + 1;
                if (layer.roundRobin.empty()) errs.push_back("camada sem take: " + where);
                for (const auto& take : layer.roundRobin) {
                    if (take.stems.empty()) { errs.push_back("take sem stem: " + where); continue; }
                    if (take.stems.size() > std::size_t(kMaxStemsPerTake))
                        errs.push_back("take com stems demais: " + where);
                    if (take.sampleRate <= 0) errs.push_back("take sem sample rate: " + where);
                    // Close/bleed repetem (kick front+back, bleed de 7 mics).
                    // Overhead/room somam no bus e podem repetir com nome
                    // distinto (Metal: overhead estereo + oh-center mono);
                    // duplicado de verdade = mesmo kind+nome no take.
                    std::set<std::string> busKinds;
                    std::size_t frames = 0;
                    for (const auto& stem : take.stems) {
                        if ((stem.kind == MicKind::Overhead || stem.kind == MicKind::Room) &&
                            !busKinds.insert(std::to_string(int(stem.kind)) +
                                             ":" + stem.name).second)
                            errs.push_back("overhead/room duplicado no take: " + where);
                        if (stem.frames() == 0) errs.push_back("stem vazio: " + where);
                        if (stem.isStereo() && stem.right.size() != stem.left.size())
                            errs.push_back("stem estereo com canais divergentes: " + where);
                        if (stem.stream &&
                            (stem.stream->totalFrames != std::int64_t(stem.frames()) ||
                             stem.residentFrames() >= stem.frames() ||
                             stem.stream->preloadFrames !=
                                 std::int64_t(stem.residentFrames())))
                            errs.push_back("stem streamado inconsistente: " + where);
                        if (frames == 0) frames = stem.frames();
                        else if (stem.frames() != frames)
                            errs.push_back("stems do take com duracao divergente (alinhamento): " + where);
                        if (stem.delaySamples < 0) errs.push_back("delay de stem negativo: " + where);
                    }
                }
            }
        }
    }
    for (const auto& slot : kit.slots) {
        if (!slotIds.insert(slot.id).second) errs.push_back("slot duplicado: " + slot.id);
        if (!slot.piece) { errs.push_back("slot sem peca: " + slot.id); continue; }
        if (!familyCompatible(slot.family, slot.piece->family))
            errs.push_back("peca incompativel com slot " + slot.id + ": " + slot.piece->id);
        if (slot.strip < -1 || slot.strip >= kNumStrips)
            errs.push_back("strip fora de 0..13 no slot " + slot.id);
    }
    return errs;
}

namespace packdetail {
inline bool readFile(const std::string& path, std::vector<std::uint8_t>& out) {
    std::ifstream f(path, std::ios::binary);
    if (!f) return false;
    f.seekg(0, std::ios::end);
    const std::streamoff n = f.tellg();
    if (n < 0) return false;
    f.seekg(0);
    out.resize(std::size_t(n));
    return n == 0 || bool(f.read(reinterpret_cast<char*>(out.data()), n));
}
inline bool readText(const std::string& path, std::string& out) {
    std::vector<std::uint8_t> b;
    if (!readFile(path, b)) return false;
    out.assign(b.begin(), b.end());
    return true;
}
inline bool safeRelativePath(const std::string& p) {
    return !p.empty() && p[0] != '/' && p.find("..") == std::string::npos &&
           p.find('\\') == std::string::npos;
}

struct StemJob {
    std::size_t piece = 0, art = 0, layer = 0, take = 0, stem = 0;
    std::string file, kind;
    // resultado (preenchido pelo decode, agregado depois em ordem)
    bool ok = false, streamed = false, fallback = false;
    int sampleRate = 0;
    std::size_t residentBytes = 0, fullBytes = 0;
    std::string error;
};

inline bool decodeStemFull(const std::string& path, MicStem& stem,
                           StemJob& job, std::string& error) {
    std::vector<std::uint8_t> bytes;
    if (!readFile(path, bytes)) { error = "stem nao encontrado: " + job.file; return false; }
    FlacAudio audio;
    if (!decodeFlac(bytes, audio, error)) {
        error = "FLAC invalido " + job.file + ": " + error;
        return false;
    }
    if (audio.channels < 1 || audio.channels > 2) {
        error = "stem com canais != 1/2: " + job.file;
        return false;
    }
    stem.channels = audio.channels;
    stem.totalFrames = audio.frames;
    stem.left = std::move(audio.channel[0]);
    if (audio.channels == 2) stem.right = std::move(audio.channel[1]);
    else stem.right.clear();
    stem.stream.reset();
    job.sampleRate = audio.sampleRate;
    job.residentBytes = (stem.left.size() + stem.right.size()) * sizeof(float);
    job.fullBytes = job.residentBytes;
    return true;
}

// Streaming: lê só o prefixo comprimido necessário p/ o preload (64 KiB
// de cada vez) e decodifica até a fronteira; a cauda fica no disco.
inline void decodeStem(const std::string& base, const LoadOptions& options,
                       const std::shared_ptr<StreamStats>& stats,
                       MicStem& stem, StemJob& job) {
    const std::string path = base + job.file;
    std::string error;
    if (options.loadAllRam) {
        job.ok = decodeStemFull(path, stem, job, error);
        job.error = error;
        return;
    }
    std::ifstream file(path, std::ios::binary);
    if (!file) { job.error = "stem nao encontrado: " + job.file; return; }
    file.seekg(0, std::ios::end);
    const std::streamoff fileSize = file.tellg();
    if (fileSize < 0) { job.error = "stem nao encontrado: " + job.file; return; }
    file.seekg(0);
    std::vector<std::uint8_t> bytes;
    auto readMore = [&]() {
        const std::size_t want = std::min<std::size_t>(
            64u << 10, std::size_t(fileSize) - bytes.size());
        if (want == 0) return false;
        const std::size_t old = bytes.size();
        bytes.resize(old + want);
        file.read(reinterpret_cast<char*>(bytes.data() + old),
                  std::streamsize(want));
        bytes.resize(old + std::size_t(file.gcount()));
        return file.gcount() > 0;
    };
    readMore();
    FlacInfo info;
    while (true) {
        const bool complete = bytes.size() >= std::size_t(fileSize);
        const FlacStatus st = parseFlacMetadata(bytes, info, error, complete);
        if (st == FlacStatus::Ok) break;
        if (st == FlacStatus::NeedMore && readMore()) continue;
        // Metadata ilegível: fallback p/ carga completa decide o erro final.
        job.fallback = true;
        job.ok = decodeStemFull(path, stem, job, error);
        job.error = error;
        return;
    }
    if (info.channels < 1 || info.channels > 2) {
        job.error = "stem com canais != 1/2: " + job.file;
        return;
    }
    if (info.totalFrames <= 0) {
        // Sem total no STREAMINFO não há como endereçar a cauda: RAM.
        job.fallback = true;
        job.ok = decodeStemFull(path, stem, job, error);
        job.error = error;
        return;
    }
    const std::int64_t preload = std::max<std::int64_t>(
        1, std::int64_t(std::ceil(info.sampleRate * options.preloadMs / 1000.0)));
    FlacPrefix prefix;
    while (true) {
        const bool complete = bytes.size() >= std::size_t(fileSize);
        const FlacStatus st =
            decodeFlacUntil(bytes, complete, preload, prefix, error);
        if (st == FlacStatus::Ok) break;
        if (st == FlacStatus::NeedMore && readMore()) continue;
        // Prefixo ilegível mas arquivo talvez íntegro: fallback RAM;
        // se também falhar, o erro é o da carga completa (nomeado).
        job.fallback = true;
        job.ok = decodeStemFull(path, stem, job, error);
        job.error = error;
        return;
    }
    const std::int64_t resident = std::min(preload, info.totalFrames);
    stem.channels = info.channels;
    stem.totalFrames = info.totalFrames;
    stem.left.assign(prefix.channel[0].begin(),
                     prefix.channel[0].begin() + std::ptrdiff_t(resident));
    if (info.channels == 2)
        stem.right.assign(prefix.channel[1].begin(),
                          prefix.channel[1].begin() + std::ptrdiff_t(resident));
    else
        stem.right.clear();
    job.sampleRate = info.sampleRate;
    job.residentBytes = std::size_t(resident) * std::size_t(info.channels) *
                        sizeof(float);
    job.fullBytes = std::size_t(info.totalFrames) *
                    std::size_t(info.channels) * sizeof(float);
    if (info.totalFrames > resident) {
        stem.stream = std::make_shared<StreamSource>(
            path, info.channels, info.sampleRate, info.bitsPerSample,
            info.totalFrames, resident, prefix.streamStartFrame,
            prefix.streamStartOffset, stats);
        job.streamed = true;
    }
    job.ok = true;
}
} // namespace packdetail

// Carrega <dir>/kit.json + stems FLAC. Em erro retorna false com a lista
// completa (não para no primeiro) e kit fica inutilizável.
// onlyPieceIds não-vazio = carga seletiva (troca de peça vinda de
// biblioteca, ex. Frankensnare): só essas peças são decodificadas; as
// demais nem leem arquivo. Slots que apontam p/ peça fora do filtro
// viram erro nomeado, como qualquer slot sem peça.
inline bool loadPack(const std::string& dir, Kit& kit, PackReport& report,
                     std::vector<std::string>& errors,
                     const std::set<std::string>& onlyPieceIds = {},
                     const LoadOptions& optionsIn = {}) {
    using namespace packdetail;
    LoadOptions options = optionsIn;
    options.preloadMs = std::clamp(options.preloadMs, 10.0, 2000.0);
    errors.clear();
    report = PackReport{};
    report.streaming = !options.loadAllRam;
    report.preloadMs = options.loadAllRam ? 0.0 : options.preloadMs;
    kit = Kit{};
    const std::string base = (!dir.empty() && dir.back() == '/') ? dir : dir + "/";
    std::string text;
    if (!readText(base + "kit.json", text)) {
        errors.push_back("kit.json nao encontrado em " + dir);
        return false;
    }
    Json root;
    std::string jsonErr;
    if (!parseJson(text, root, jsonErr)) {
        errors.push_back("kit.json invalido: " + jsonErr);
        return false;
    }
    // Aceita camelCase (MOTOR-NOVO §4) e snake_case (conversor-piloto):
    // sem isso o loader nao carregava o pack convertido real.
    auto num2 = [](const Json& j, const char* a, const char* b, double def) {
        return j.find(a) ? j.getNumber(a, def) : j.getNumber(b, def);
    };
    auto str2 = [](const Json& j, const char* a, const char* b) {
        const std::string s = j.getString(a);
        return s.empty() ? j.getString(b) : s;
    };
    const int schema = int(num2(root, "schemaVersion", "schema_version", -1));
    if (schema != 1) errors.push_back("schemaVersion nao suportada: " + std::to_string(schema));
    kit.id = root.getString("id");
    kit.name = root.getString("name", kit.id);
    kit.license = root.getString("license");
    kit.attribution = root.getString("attribution");
    if (const Json* src = root.find("source"); src && src->type == Json::Type::Object) {
        if (kit.license.empty()) kit.license = str2(*src, "licenseSpdx", "license_spdx");
        if (kit.attribution.empty()) kit.attribution = src->getString("attribution");
    }

    // Esqueleto primeiro (índices estáveis), decode dos stems depois —
    // em paralelo, porque preload de kit pesado são milhares de FLACs.
    std::vector<StemJob> jobs;
    const auto* pieces = root.getArray("pieces");
    if (!pieces) errors.push_back("kit.json sem 'pieces'");
    if (pieces) {
        for (const Json& jp : *pieces) {
            Piece piece;
            piece.id = jp.getString("id");
            if (!onlyPieceIds.empty() && !onlyPieceIds.count(piece.id))
                continue; // carga seletiva: não decodifica esta peça
            piece.family = jp.getString("family");
            piece.label = jp.getString("label", piece.id);
            if (const Json* d = jp.find("diameterIn"); d && d->type == Json::Type::Number)
                piece.diameterIn = float(d->number);
            else if (const Json* d = jp.find("diameter_in"); d && d->type == Json::Type::Number)
                piece.diameterIn = float(d->number);
            if (const Json* d = jp.find("depthIn"); d && d->type == Json::Type::Number)
                piece.depthIn = float(d->number);
            else if (const Json* d = jp.find("depth_in"); d && d->type == Json::Type::Number)
                piece.depthIn = float(d->number);
            piece.finishId = str2(jp, "finishId", "finish_id");
            piece.gainDb = float(num2(jp, "gainDb", "gain_db", 0.0));
            piece.tuneSemitones = float(num2(jp, "tuneSemitones", "tune_semitones", 0.0));
            const std::size_t pieceIdx = kit.pieces.size();
            const auto* arts = jp.getArray("articulations");
            if (!arts) errors.push_back("peca sem 'articulations': " + piece.id);
            if (arts) for (const Json& ja : *arts) {
                Articulation art;
                art.id = ja.getString("id");
                art.openness = float(ja.getNumber("openness", -1.0));
                art.gainDb = float(num2(ja, "gainDb", "gain_db", 0.0));
                const std::size_t artIdx = piece.articulations.size();
                const auto* layers = ja.getArray("layers");
                if (!layers) errors.push_back("articulacao sem 'layers': " + piece.id + "/" + art.id);
                if (layers) for (const Json& jl : *layers) {
                    VelocityLayer layer;
                    layer.velMin = int(num2(jl, "velMin", "vel_min", 1));
                    layer.velMax = int(num2(jl, "velMax", "vel_max", 127));
                    const std::size_t layerIdx = art.layers.size();
                    const auto* takes = jl.getArray("takes");
                    if (!takes) errors.push_back("camada sem 'takes': " + piece.id + "/" + art.id);
                    if (takes) for (const Json& jt : *takes) {
                        Take take;
                        const std::size_t takeIdx = layer.roundRobin.size();
                        const auto* stems = jt.getArray("stems");
                        if (!stems) errors.push_back("take sem 'stems': " + piece.id + "/" + art.id);
                        if (stems) for (const Json& js : *stems) {
                            MicStem stem;
                            const std::string kind = str2(js, "kind", "role");
                            if (kind == "close") stem.kind = MicKind::Close;
                            else if (kind == "overhead") stem.kind = MicKind::Overhead;
                            else if (kind == "room") stem.kind = MicKind::Room;
                            else if (kind == "bleed") stem.kind = MicKind::Bleed;
                            // "extra" = mic de ambiência opcional nomeado
                            // (mid/vintage/wetter/far-rooms...), ganho
                            // calibrado no pack: soma no bus Room.
                            else if (kind == "extra") stem.kind = MicKind::Room;
                            else { errors.push_back("kind de mic desconhecido: " + kind); continue; }
                            stem.name = js.getString("name", kind);
                            stem.gainDb = float(num2(js, "gainDb", "gain_db", 0.0));
                            stem.invertPolarity = js.getBool("invertPolarity", false);
                            stem.delaySamples = int(js.getNumber("delaySamples", 0));
                            const std::string file = js.getString("file");
                            if (!safeRelativePath(file)) {
                                errors.push_back("caminho de stem inseguro/ausente: " + file);
                                continue;
                            }
                            StemJob job;
                            job.piece = pieceIdx; job.art = artIdx;
                            job.layer = layerIdx; job.take = takeIdx;
                            job.stem = take.stems.size();
                            job.file = file; job.kind = kind;
                            jobs.push_back(std::move(job));
                            take.stems.push_back(std::move(stem));
                        }
                        ++report.takes;
                        layer.roundRobin.push_back(std::move(take));
                    }
                    ++report.layers;
                    art.layers.push_back(std::move(layer));
                }
                ++report.articulations;
                piece.articulations.push_back(std::move(art));
            }
            ++report.pieces;
            kit.pieces.push_back(std::move(piece));
        }
    }

    // Streamer do kit (só em modo streaming): fontes registram depois do
    // decode; threads sobem mesmo com erro de slot (carga seletiva do
    // doador usa a peça apesar do erro "sem slots" — ver processor).
    std::shared_ptr<Streamer> streamer;
    std::shared_ptr<StreamStats> stats;
    if (!options.loadAllRam) {
        stats = std::make_shared<StreamStats>();
        streamer = std::make_shared<Streamer>(options.streamCacheBytes, stats);
        kit.streamer = streamer;
        kit.streamStats = stats;
        kit.streamedLoad = true;
    }

    auto runJob = [&](StemJob& job) {
        MicStem& stem = kit.pieces[job.piece].articulations[job.art]
                            .layers[job.layer].roundRobin[job.take]
                            .stems[job.stem];
        try {
            decodeStem(base, options, stats, stem, job);
        } catch (const std::exception& e) {
            job.ok = false;
            job.error = "falha ao decodificar " + job.file + ": " + e.what();
        }
    };
    int threads = options.loadThreads > 0
                      ? std::clamp(options.loadThreads, 1, 16)
                      : int(std::clamp(std::thread::hardware_concurrency(), 1u, 8u));
    if (threads <= 1 || jobs.size() < 8) {
        for (auto& job : jobs) runJob(job);
    } else {
        std::atomic<std::size_t> next{0};
        std::vector<std::thread> pool;
        for (int i = 0; i < threads; ++i)
            pool.emplace_back([&] {
                while (true) {
                    const std::size_t idx =
                        next.fetch_add(1, std::memory_order_relaxed);
                    if (idx >= jobs.size()) break;
                    runJob(jobs[idx]);
                }
            });
        for (auto& t : pool) t.join();
    }

    // Agrega em ordem: relatório, SR por take, erros nomeados.
    // (Take nasce com SR padrão 48000: zera p/ o primeiro stem definir.)
    for (auto& piece : kit.pieces)
        for (auto& art : piece.articulations)
            for (auto& layer : art.layers)
                for (auto& take : layer.roundRobin) take.sampleRate = 0.0;
    for (auto& job : jobs) {
        if (!job.ok) {
            if (!job.error.empty()) errors.push_back(job.error);
            continue;
        }
        report.decodedBytes += job.residentBytes;
        report.fullDecodedBytes += job.fullBytes;
        report.sampleRates.insert(job.sampleRate);
        report.micKinds.insert(job.kind);
        ++report.stems;
        if (job.streamed) ++report.streamedStems;
        if (job.fallback) ++report.fallbackStems;
        Take& take = kit.pieces[job.piece].articulations[job.art]
                         .layers[job.layer].roundRobin[job.take];
        if (take.sampleRate <= 0) take.sampleRate = double(job.sampleRate);
        else if (int(take.sampleRate) != job.sampleRate)
            errors.push_back("stems do take com SR divergente: " + job.file);
    }
    // Stem que falhou sai do take (como na carga sequencial antiga): o
    // erro nomeado já foi registrado; placeholder geraria erro duplicado.
    for (auto it = jobs.rbegin(); it != jobs.rend(); ++it) {
        if (it->ok) continue;
        auto& stems = kit.pieces[it->piece].articulations[it->art]
                          .layers[it->layer].roundRobin[it->take].stems;
        if (it->stem < stems.size())
            stems.erase(stems.begin() + std::ptrdiff_t(it->stem));
    }
    for (auto& piece : kit.pieces)
        for (auto& art : piece.articulations)
            for (auto& layer : art.layers)
                for (auto& take : layer.roundRobin)
                    if (take.sampleRate > 0)
                        report.longestTakeSec = std::max(
                            report.longestTakeSec,
                            double(take.frames()) / take.sampleRate);

    if (streamer) {
        for (auto& piece : kit.pieces)
            for (auto& art : piece.articulations)
                for (auto& layer : art.layers)
                    for (auto& take : layer.roundRobin)
                        for (auto& stem : take.stems)
                            if (stem.stream) streamer->registerSource(stem.stream);
        streamer->start(options.streamWorkers);
    }

    const auto* slots = root.getArray("slots");
    if (!slots) errors.push_back("kit.json sem 'slots'");
    if (slots) for (const Json& jslot : *slots) {
        Slot slot;
        slot.id = jslot.getString("id");
        slot.family = jslot.getString("family");
        if (const Json* st = jslot.find("strip")) {
            if (st->type == Json::Type::String) slot.strip = stripIndex(st->str);
            else if (st->type == Json::Type::Number) slot.strip = int(st->number);
        } else slot.strip = stripIndex(slot.id);
        slot.chokeGroup = int(num2(jslot, "chokeGroup", "choke_group", 0));
        const std::string pieceId = str2(jslot, "piece", "piece_id");
        for (const auto& p : kit.pieces)
            if (p.id == pieceId) { slot.piece = &p; break; }
        if (!slot.piece) errors.push_back("slot " + slot.id + " aponta p/ peca ausente: " + pieceId);
        kit.slots.push_back(slot);
    }
    // Ponteiros slot->peça: kit.pieces já não cresce mais a partir daqui;
    // quem move o Kit depois precisa religar (religamos no Rig, ver player.hpp).
    for (auto& e : validateKit(kit)) errors.push_back(std::move(e));
    return errors.empty();
}

} // namespace od2
