// OpenDrums — motor novo: decodificador FLAC próprio.
// Subconjunto completo do formato de frame: constant/verbatim/fixed/LPC,
// Rice com partições e escape, decorrelação L/S, R/S e M/S, wasted bits,
// CRC-8 do header e CRC-16 do frame conferidos. Sem libFLAC (sem headers
// nas três plataformas e o pack é nosso); validado sample-exato contra o
// encoder do ffmpeg nos testes. Render nunca chama isto: decodifica na
// thread de carga (preload) e nas threads de streaming (cauda).
//
// Streaming (decisão Gabriel 28/12/2026, Bleed C + streaming): o decoder
// é incremental por frame — parseFlacMetadata + decodeFlacFrame sobre um
// prefixo do arquivo devolvem NeedMore quando o frame está cortado, o
// que permite (a) carregar só o preload do ataque sem ler o arquivo
// inteiro e (b) retomar a cauda direto do offset do frame que contém a
// fronteira do preload, sem redecodificar o ataque. FLAC é lossless:
// amostra do streaming == amostra da carga completa, bit a bit.
#pragma once

#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
#if defined(_MSC_VER)
#include <intrin.h>
#endif

namespace od2 {

struct FlacAudio {
    int sampleRate = 0;
    int channels = 0;
    int bitsPerSample = 0;
    std::int64_t frames = 0;
    std::vector<std::vector<float>> channel; // [canal][frame], -1..1
};

struct FlacInfo {
    int sampleRate = 0;
    int channels = 0;
    int bitsPerSample = 0;
    std::int64_t totalFrames = 0; // 0 = STREAMINFO não declara (fallback RAM)
    std::size_t dataOffset = 0;   // primeiro frame, logo após a metadata
};

// NeedMore só com complete=false (prefixo de arquivo): o chamador lê mais
// bytes e tenta de novo. Com complete=true, truncamento é Error.
enum class FlacStatus { Ok, NeedMore, Error };

namespace flacdetail {

// Leitor de bits MSB-first com acumulador de 64 bits (o decode do
// preload são milhares de stems: bit a bit era o gargalo da carga).
// Bits além do fim valem zero e marcam overrun (NeedMore no prefixo).
struct BitReader {
    const std::uint8_t* data = nullptr;
    std::size_t size = 0;
    std::size_t bytePos = 0; // próximo byte a carregar no acumulador
    std::uint64_t acc = 0;
    int accBits = 0;
    bool overrun = false;

    void refill() {
        while (accBits <= 56 && bytePos < size) {
            acc = (acc << 8) | data[bytePos++];
            accBits += 8;
        }
    }
    // Bytes efetivamente consumidos (bytePos menos os já no acumulador).
    std::size_t consumedBytes() const {
        return bytePos - std::size_t(accBits / 8);
    }
    std::uint32_t read(int bits) {
        if (bits <= 0) return 0;
        refill();
        if (accBits < bits) {
            overrun = true;
            const std::uint64_t v = acc << (bits - accBits);
            acc = 0; accBits = 0;
            return std::uint32_t(bits == 32 ? v : v & ((1ull << bits) - 1));
        }
        const int shift = accBits - bits;
        const std::uint64_t v = acc >> shift;
        acc = shift ? (acc & ((1ull << shift) - 1)) : 0;
        accBits = shift;
        return std::uint32_t(bits == 32 ? v : v & ((1ull << bits) - 1));
    }
    std::int32_t readSigned(int bits) {
        if (bits <= 0) return 0;
        const std::uint32_t v = read(bits);
        if (bits == 32) return std::int32_t(v);
        const std::uint32_t sign = 1u << (bits - 1);
        return std::int32_t((v ^ sign) - sign);
    }
    std::int64_t readSigned64(int bits) {
        if (bits <= 32) return readSigned(bits);
        const std::uint64_t hi = read(bits - 32);
        const std::uint64_t lo = read(32);
        std::uint64_t v = (hi << 32) | lo;
        const std::uint64_t sign = 1ull << (bits - 1);
        return std::int64_t((v ^ sign) - sign);
    }
    // Rice: quociente unário (zeros + 1), resto, zigzag.
    std::int32_t readRice(int param) {
        std::uint32_t q = 0;
        while (true) {
            refill();
            if (accBits == 0) { overrun = true; return 0; }
            if (acc == 0) {
                q += std::uint32_t(accBits);
                acc = 0; accBits = 0;
                if (q > 0xFFFFFFu) { overrun = true; return 0; }
                continue;
            }
            const std::uint64_t aligned = acc << (64 - accBits);
#if defined(_MSC_VER)
            unsigned long lz = 0;
            _BitScanReverse64(&lz, aligned);
            const int zeros = 63 - int(lz);
#else
            const int zeros = __builtin_clzll(aligned);
#endif
            q += std::uint32_t(zeros);
            if (q > 0xFFFFFFu) { overrun = true; return 0; }
            read(zeros + 1); // zeros + o bit 1
            break;
        }
        const std::uint32_t v = (q << param) | (param ? read(param) : 0);
        return std::int32_t((v >> 1) ^ std::uint32_t(-std::int32_t(v & 1u)));
    }
    void alignByte() {
        const int drop = accBits % 8;
        if (drop) read(drop);
    }
};

inline std::uint8_t crc8(const std::uint8_t* d, std::size_t n) {
    std::uint8_t crc = 0;
    for (std::size_t i = 0; i < n; ++i) {
        crc ^= d[i];
        for (int b = 0; b < 8; ++b)
            crc = (crc & 0x80) ? std::uint8_t((crc << 1) ^ 0x07) : std::uint8_t(crc << 1);
    }
    return crc;
}
inline std::uint16_t crc16(const std::uint8_t* d, std::size_t n) {
    std::uint16_t crc = 0;
    for (std::size_t i = 0; i < n; ++i) {
        crc ^= std::uint16_t(d[i]) << 8;
        for (int b = 0; b < 8; ++b)
            crc = (crc & 0x8000) ? std::uint16_t((crc << 1) ^ 0x8005) : std::uint16_t(crc << 1);
    }
    return crc;
}

} // namespace flacdetail

inline FlacStatus parseFlacMetadata(const std::vector<std::uint8_t>& bytes,
                                    FlacInfo& info, std::string& error,
                                    bool complete = true) {
    auto fail = [&](const char* m) { error = m; return FlacStatus::Error; };
    auto truncated = [&](const char* m) {
        if (!complete) return FlacStatus::NeedMore;
        error = m; return FlacStatus::Error;
    };
    if (bytes.size() < 4) return truncated("nao e FLAC (magic ausente)");
    if (std::memcmp(bytes.data(), "fLaC", 4) != 0)
        return fail("nao e FLAC (magic ausente)");
    std::size_t pos = 4;
    int streamSr = 0, streamCh = 0, streamBps = 0;
    std::int64_t streamTotal = 0;
    bool haveStreamInfo = false;
    while (true) {
        if (pos + 4 > bytes.size()) return truncated("metadata truncada");
        const bool last = (bytes[pos] & 0x80) != 0;
        const int type = bytes[pos] & 0x7F;
        const std::size_t len = (std::size_t(bytes[pos + 1]) << 16) |
                                (std::size_t(bytes[pos + 2]) << 8) | bytes[pos + 3];
        pos += 4;
        if (pos + len > bytes.size()) return truncated("bloco de metadata truncado");
        if (type == 0) {
            if (len < 34) return fail("STREAMINFO curto");
            const std::uint8_t* s = bytes.data() + pos;
            streamSr = (int(s[10]) << 12) | (int(s[11]) << 4) | (s[12] >> 4);
            streamCh = int((s[12] >> 1) & 0x7) + 1;
            streamBps = int(((s[12] & 1) << 4) | (s[13] >> 4)) + 1;
            streamTotal = (std::int64_t(s[13] & 0xF) << 32) |
                          (std::int64_t(s[14]) << 24) | (std::int64_t(s[15]) << 16) |
                          (std::int64_t(s[16]) << 8) | s[17];
            haveStreamInfo = true;
        } else if (type == 127) {
            return fail("tipo de metadata invalido");
        }
        pos += len;
        if (last) break;
    }
    if (!haveStreamInfo || streamSr <= 0 || streamCh < 1 || streamCh > 8 ||
        streamBps < 4 || streamBps > 32)
        return fail("STREAMINFO invalido");
    if (streamTotal > 400000000) return fail("FLAC grande demais p/ carga em RAM");
    info.sampleRate = streamSr;
    info.channels = streamCh;
    info.bitsPerSample = streamBps;
    info.totalFrames = streamTotal;
    info.dataOffset = pos;
    return FlacStatus::Ok;
}

// Decodifica UM frame a partir de bytes[pos]. out = [canal][frame] do
// frame (assign). nextPos = offset do frame seguinte.
inline FlacStatus decodeFlacFrame(const std::vector<std::uint8_t>& bytes,
                                  std::size_t pos, const FlacInfo& info,
                                  std::vector<std::vector<float>>& out,
                                  std::int64_t& frameFrames, std::size_t& nextPos,
                                  std::string& error, bool complete = true) {
    using namespace flacdetail;
    frameFrames = 0;
    nextPos = pos;
    if (pos >= bytes.size()) {
        if (!complete) return FlacStatus::NeedMore;
        error = "frame truncado (sync)";
        return FlacStatus::Error;
    }
    BitReader br;
    br.data = bytes.data(); br.size = bytes.size(); br.bytePos = pos;
    // Truncamento vira NeedMore no modo prefixo; erro estrutural com os
    // bytes presentes continua Error (CRC errado não melhora lendo mais).
    auto fail = [&](const char* m) {
        if (!complete && br.overrun) return FlacStatus::NeedMore;
        error = m;
        return FlacStatus::Error;
    };
    const std::size_t frameStart = pos;
    if (br.read(14) != 0x3FFE) {
        if (!complete && br.overrun) return FlacStatus::NeedMore;
        return fail("sync de frame ausente");
    }
    br.read(1); // reservado
    br.read(1); // blocking strategy
    const int bsCode = int(br.read(4));
    const int srCode = int(br.read(4));
    const int chAssign = int(br.read(4));
    const int bpsCode = int(br.read(3));
    br.read(1); // reservado
    // número codificado (UTF-8 do FLAC): pula os bytes
    {
        const std::uint8_t first = pos + 4 < bytes.size() ? bytes[pos + 4] : 0;
        int len = 1;
        if (first & 0x80) { len = 0; while (len < 8 && (first & (0x80 >> len))) ++len; }
        for (int i = 0; i < len; ++i) br.read(8);
    }
    static const int kSrTable[12] = {0, 88200, 176400, 192000, 8000, 16000,
                                     22050, 24000, 32000, 44100, 48000, 96000};
    int blockSize = 0;
    if (bsCode == 1) blockSize = 192;
    else if (bsCode >= 2 && bsCode <= 5) blockSize = 576 << (bsCode - 2);
    else if (bsCode == 6) blockSize = int(br.read(8)) + 1;
    else if (bsCode == 7) blockSize = int(br.read(16)) + 1;
    else if (bsCode >= 8) blockSize = 256 << (bsCode - 8);
    else return fail("blocksize code reservado");
    int frameSr = info.sampleRate;
    if (srCode < 12) { if (srCode) frameSr = kSrTable[srCode]; }
    else if (srCode == 12) frameSr = int(br.read(8)) * 1000;
    else if (srCode == 13) frameSr = int(br.read(16));
    else if (srCode == 14) frameSr = int(br.read(16)) * 10;
    else return fail("sample rate code invalido");
    if (br.overrun) return fail("frame truncado (header)");
    if (frameSr != info.sampleRate) return fail("sample rate muda entre frames");
    int frameBps = info.bitsPerSample;
    switch (bpsCode) {
        case 0: break;
        case 1: frameBps = 8; break;
        case 2: frameBps = 12; break;
        case 4: frameBps = 16; break;
        case 5: frameBps = 20; break;
        case 6: frameBps = 24; break;
        case 7: frameBps = 32; break;
        default: return fail("bits-per-sample code reservado");
    }
    const std::size_t headerBytes = br.consumedBytes() - frameStart;
    const std::uint8_t storedCrc8 = std::uint8_t(br.read(8));
    if (br.overrun) return fail("frame truncado (header)");
    if (crc8(bytes.data() + frameStart, headerBytes) != storedCrc8)
        return fail("CRC-8 do header nao confere");

    int nCh = 0;
    if (chAssign <= 7) nCh = chAssign + 1;
    else if (chAssign <= 10) nCh = 2;
    else return fail("channel assignment reservado");
    if (nCh != info.channels) return fail("canais mudam entre frames");

    std::vector<std::int64_t> sub[8];
    for (int ch = 0; ch < nCh; ++ch) {
        int bps = frameBps;
        if ((chAssign == 8 && ch == 1) || (chAssign == 9 && ch == 0) ||
            (chAssign == 10 && ch == 1))
            bps += 1; // canal "side" carrega 1 bit a mais
        br.read(1); // padding
        const int subType = int(br.read(6));
        int wasted = 0;
        if (br.read(1)) {
            wasted = 1;
            while (!br.read(1)) { if (++wasted > 32 || br.overrun) return fail("wasted bits absurdo"); }
        }
        const int effBps = bps - wasted;
        if (effBps <= 0) return fail("wasted bits >= bps");
        auto& samples = sub[ch];
        samples.assign(std::size_t(blockSize), 0);
        if (subType == 0) { // constant
            const std::int64_t v = br.readSigned64(effBps);
            for (auto& s : samples) s = v;
        } else if (subType == 1) { // verbatim
            for (auto& s : samples) s = br.readSigned64(effBps);
        } else if ((subType & 0x38) == 0x08 || (subType & 0x20)) {
            const bool lpc = (subType & 0x20) != 0;
            const int order = lpc ? (subType & 0x1F) + 1 : (subType & 0x07);
            if (!lpc && order > 4) return fail("ordem fixed invalida");
            if (order > blockSize) return fail("ordem do preditor > blocksize");
            for (int i = 0; i < order; ++i)
                samples[std::size_t(i)] = br.readSigned64(effBps);
            std::int64_t coef[32] = {};
            int shift = 0;
            if (lpc) {
                const int precision = int(br.read(4)) + 1;
                if (precision == 16) return fail("precisao LPC invalida");
                shift = br.readSigned(5);
                for (int i = 0; i < order; ++i) coef[i] = br.readSigned(precision);
            }
            // residual Rice com partições
            const int method = int(br.read(2));
            if (method > 1) return fail("metodo de residual reservado");
            const int partOrder = int(br.read(4));
            const int partitions = 1 << partOrder;
            if (blockSize % partitions != 0) return fail("particoes nao dividem o bloco");
            const int perPart = blockSize / partitions;
            if (perPart < order) return fail("particao menor que a ordem");
            const int paramBits = method == 0 ? 4 : 5;
            const int escape = method == 0 ? 0xF : 0x1F;
            std::vector<std::int32_t> residual(std::size_t(blockSize - order));
            int rIdx = 0;
            for (int p = 0; p < partitions; ++p) {
                const int count = perPart - (p == 0 ? order : 0);
                const int param = int(br.read(paramBits));
                if (param == escape) {
                    const int rawBits = int(br.read(5));
                    for (int i = 0; i < count; ++i)
                        residual[std::size_t(rIdx++)] =
                            rawBits ? std::int32_t(br.readSigned64(rawBits)) : 0;
                } else {
                    for (int i = 0; i < count; ++i)
                        residual[std::size_t(rIdx++)] = br.readRice(param);
                }
                if (br.overrun) return fail("frame truncado (residual)");
            }
            for (int i = order; i < blockSize; ++i) {
                std::int64_t pred = 0;
                if (lpc) {
                    std::int64_t acc = 0;
                    for (int k = 0; k < order; ++k)
                        acc += coef[k] * samples[std::size_t(i - 1 - k)];
                    pred = shift >= 0 ? (acc >> shift) : (acc << -shift);
                } else {
                    switch (order) {
                        case 0: pred = 0; break;
                        case 1: pred = samples[std::size_t(i - 1)]; break;
                        case 2: pred = 2 * samples[std::size_t(i - 1)] - samples[std::size_t(i - 2)]; break;
                        case 3: pred = 3 * samples[std::size_t(i - 1)] - 3 * samples[std::size_t(i - 2)] + samples[std::size_t(i - 3)]; break;
                        default: pred = 4 * samples[std::size_t(i - 1)] - 6 * samples[std::size_t(i - 2)] + 4 * samples[std::size_t(i - 3)] - samples[std::size_t(i - 4)]; break;
                    }
                }
                samples[std::size_t(i)] = pred + residual[std::size_t(i - order)];
            }
        } else {
            return fail("tipo de subframe reservado");
        }
        if (br.overrun) return fail("frame truncado (subframe)");
        if (wasted)
            for (auto& s : samples) s <<= wasted;
    }
    br.alignByte();
    const std::size_t crcPos = br.consumedBytes();
    const std::uint16_t storedCrc16 = std::uint16_t(br.read(16));
    if (br.overrun) return fail("frame truncado (CRC-16)");
    if (crc16(bytes.data() + frameStart, crcPos - frameStart) != storedCrc16)
        return fail("CRC-16 do frame nao confere");
    nextPos = br.consumedBytes();

    // decorrelação estéreo
    if (chAssign == 8) {          // left, side = L-R
        for (int i = 0; i < blockSize; ++i)
            sub[1][std::size_t(i)] = sub[0][std::size_t(i)] - sub[1][std::size_t(i)];
    } else if (chAssign == 9) {   // side = L-R, right
        for (int i = 0; i < blockSize; ++i)
            sub[0][std::size_t(i)] = sub[1][std::size_t(i)] + sub[0][std::size_t(i)];
    } else if (chAssign == 10) {  // mid, side
        for (int i = 0; i < blockSize; ++i) {
            std::int64_t mid = sub[0][std::size_t(i)] * 2;
            const std::int64_t side = sub[1][std::size_t(i)];
            mid |= (side & 1);
            sub[0][std::size_t(i)] = (mid + side) / 2;
            sub[1][std::size_t(i)] = (mid - side) / 2;
        }
    }
    const double scale = 1.0 / double(std::int64_t(1) << (frameBps - 1));
    out.assign(std::size_t(nCh), {});
    for (int ch = 0; ch < nCh; ++ch) {
        out[std::size_t(ch)].resize(std::size_t(blockSize));
        for (int i = 0; i < blockSize; ++i)
            out[std::size_t(ch)][std::size_t(i)] =
                float(double(sub[ch][std::size_t(i)]) * scale);
    }
    frameFrames = blockSize;
    return FlacStatus::Ok;
}

// Prefixo decodificado até targetFrames (preload do ataque). channel pode
// passar do alvo em até um frame FLAC: o chamador apara p/ o preload
// exato. streamStart* = onde a cauda retoma: o frame que contém a
// fronteira do alvo (redecodificado pela thread de streaming, descartando
// a parte já em RAM) ou o frame seguinte, se a fronteira caiu exata.
struct FlacPrefix {
    FlacInfo info;
    std::vector<std::vector<float>> channel;
    std::int64_t framesDecoded = 0;
    std::int64_t streamStartFrame = 0;   // amostra do frame em streamStartOffset
    std::size_t streamStartOffset = 0;   // byte no arquivo
    bool reachedTotal = false;           // decodificou o arquivo inteiro
};

inline FlacStatus decodeFlacUntil(const std::vector<std::uint8_t>& bytes,
                                  bool complete, std::int64_t targetFrames,
                                  FlacPrefix& out, std::string& error) {
    out = FlacPrefix{};
    const FlacStatus meta = parseFlacMetadata(bytes, out.info, error, complete);
    if (meta != FlacStatus::Ok) return meta;
    out.channel.assign(std::size_t(out.info.channels), {});
    std::size_t pos = out.info.dataOffset;
    out.streamStartFrame = 0;
    out.streamStartOffset = pos;
    while (out.framesDecoded < targetFrames &&
           (out.info.totalFrames == 0 || out.framesDecoded < out.info.totalFrames)) {
        if (pos >= bytes.size()) {
            if (!complete) return FlacStatus::NeedMore;
            if (out.info.totalFrames > 0 && out.framesDecoded < out.info.totalFrames) {
                error = "FLAC truncado (frames faltando)";
                return FlacStatus::Error;
            }
            break;
        }
        const std::int64_t frameStartSample = out.framesDecoded;
        const std::size_t frameStartOffset = pos;
        std::vector<std::vector<float>> frame;
        std::int64_t frameFrames = 0;
        std::size_t nextPos = pos;
        const FlacStatus st = decodeFlacFrame(bytes, pos, out.info, frame,
                                              frameFrames, nextPos, error, complete);
        if (st != FlacStatus::Ok) return st;
        for (int ch = 0; ch < out.info.channels; ++ch)
            out.channel[std::size_t(ch)].insert(
                out.channel[std::size_t(ch)].end(),
                frame[std::size_t(ch)].begin(), frame[std::size_t(ch)].end());
        out.framesDecoded += frameFrames;
        pos = nextPos;
        if (out.framesDecoded > targetFrames) {
            // fronteira dentro deste frame: cauda retoma dele
            out.streamStartFrame = frameStartSample;
            out.streamStartOffset = frameStartOffset;
        } else {
            out.streamStartFrame = out.framesDecoded;
            out.streamStartOffset = pos;
        }
    }
    if (out.info.totalFrames > 0) {
        if (out.framesDecoded > out.info.totalFrames) {
            error = "frames alem do STREAMINFO";
            return FlacStatus::Error;
        }
        out.reachedTotal = out.framesDecoded == out.info.totalFrames;
    } else {
        out.reachedTotal = complete && pos >= bytes.size();
    }
    return FlacStatus::Ok;
}

// Carga completa (modo "tudo na RAM" e fallback): mesmo decoder, arquivo
// inteiro, validação total idêntica à de antes do streaming.
inline bool decodeFlac(const std::vector<std::uint8_t>& bytes, FlacAudio& out,
                       std::string& error) {
    FlacInfo info;
    if (parseFlacMetadata(bytes, info, error, true) != FlacStatus::Ok)
        return false;
    out = FlacAudio{};
    out.sampleRate = info.sampleRate;
    out.channels = info.channels;
    out.bitsPerSample = info.bitsPerSample;
    out.channel.assign(std::size_t(info.channels), {});
    if (info.totalFrames > 0)
        for (auto& c : out.channel) c.reserve(std::size_t(info.totalFrames));
    std::size_t pos = info.dataOffset;
    while (pos < bytes.size()) {
        std::vector<std::vector<float>> frame;
        std::int64_t frameFrames = 0;
        std::size_t nextPos = pos;
        if (decodeFlacFrame(bytes, pos, info, frame, frameFrames, nextPos,
                            error, true) != FlacStatus::Ok)
            return false;
        for (int ch = 0; ch < info.channels; ++ch)
            out.channel[std::size_t(ch)].insert(
                out.channel[std::size_t(ch)].end(),
                frame[std::size_t(ch)].begin(), frame[std::size_t(ch)].end());
        out.frames += frameFrames;
        pos = nextPos;
        if (out.frames > 400000000) {
            error = "FLAC grande demais p/ carga em RAM";
            return false;
        }
    }
    if (info.totalFrames > 0 && out.frames != info.totalFrames) {
        error = "total de frames difere do STREAMINFO";
        return false;
    }
    if (out.frames == 0) {
        error = "FLAC sem audio";
        return false;
    }
    return true;
}

} // namespace od2
