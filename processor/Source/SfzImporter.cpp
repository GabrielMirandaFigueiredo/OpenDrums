// OpenDrums — importador SFZ do usuário: implementação. Ver SfzImporter.h.
// Porte fiel do protótipo conversao/importar_sfz.py (mapeamento GM,
// camadas/round-robin/multi-mic, relatório de não mapeadas e opcodes
// ignorados), trocando ffmpeg pelos formatos do JUCE e somando o sandbox
// de pasta, o cancelamento e a escrita atômica do pack.
#include "SfzImporter.h"

#include <algorithm>
#include <array>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <map>
#include <set>
#include <tuple>
#include <utility>

namespace odsfz {
namespace {

namespace fs = std::filesystem;

// ---------------------------------------------------------------- SHA-256
struct Sha256 {
    std::uint32_t h[8] = {0x6a09e667u, 0xbb67ae85u, 0x3c6ef372u, 0xa54ff53au,
                          0x510e527fu, 0x9b05688cu, 0x1f83d9abu, 0x5be0cd19u};
    std::uint64_t total = 0;
    std::uint8_t block[64] = {};
    std::size_t blockLen = 0;

    static std::uint32_t rotr(std::uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
    void compress(const std::uint8_t* p) {
        static constexpr std::uint32_t k[64] = {
            0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
            0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
            0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
            0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u,0xc6e00bf3u,0xd5a79147u,0x06ca6351u,0x14292967u,
            0x27b70a85u,0x2e1b2138u,0x4d2c6dfcu,0x53380d13u,0x650a7354u,0x766a0abbu,0x81c2c92eu,0x92722c85u,
            0xa2bfe8a1u,0xa81a664bu,0xc24b8b70u,0xc76c51a3u,0xd192e819u,0xd6990624u,0xf40e3585u,0x106aa070u,
            0x19a4c116u,0x1e376c08u,0x2748774cu,0x34b0bcb5u,0x391c0cb3u,0x4ed8aa4au,0x5b9cca4fu,0x682e6ff3u,
            0x748f82eeu,0x78a5636fu,0x84c87814u,0x8cc70208u,0x90befffau,0xa4506cebu,0xbef9a3f7u,0xc67178f2u};
        std::uint32_t w[64];
        for (int i = 0; i < 16; ++i)
            w[i] = (std::uint32_t(p[4 * i]) << 24) | (std::uint32_t(p[4 * i + 1]) << 16) |
                   (std::uint32_t(p[4 * i + 2]) << 8) | std::uint32_t(p[4 * i + 3]);
        for (int i = 16; i < 64; ++i) {
            const std::uint32_t s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
            const std::uint32_t s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16] + s0 + w[i - 7] + s1;
        }
        std::uint32_t a = h[0], b = h[1], c = h[2], d = h[3],
                      e = h[4], f = h[5], g = h[6], hh = h[7];
        for (int i = 0; i < 64; ++i) {
            const std::uint32_t s1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
            const std::uint32_t ch = (e & f) ^ (~e & g);
            const std::uint32_t t1 = hh + s1 + ch + k[i] + w[i];
            const std::uint32_t s0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
            const std::uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
            const std::uint32_t t2 = s0 + maj;
            hh = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
        }
        h[0] += a; h[1] += b; h[2] += c; h[3] += d;
        h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
    }
    void update(const std::uint8_t* p, std::size_t n) {
        total += n;
        while (n > 0) {
            const std::size_t take = std::min(n, sizeof(block) - blockLen);
            std::memcpy(block + blockLen, p, take);
            blockLen += take; p += take; n -= take;
            if (blockLen == sizeof(block)) { compress(block); blockLen = 0; }
        }
    }
    std::array<std::uint8_t, 32> finish() {
        const std::uint64_t bits = total * 8;
        const std::uint8_t pad = 0x80, zero = 0;
        update(&pad, 1);
        while (blockLen != 56) update(&zero, 1);
        std::uint8_t len[8];
        for (int i = 0; i < 8; ++i) len[i] = std::uint8_t(bits >> (56 - 8 * i));
        // sem contar os bytes de padding no total: escreve direto no bloco
        std::memcpy(block + 56, len, 8);
        compress(block);
        std::array<std::uint8_t, 32> out{};
        for (int i = 0; i < 8; ++i)
            for (int j = 0; j < 4; ++j)
                out[std::size_t(4 * i + j)] = std::uint8_t(h[i] >> (24 - 8 * j));
        return out;
    }
};

std::string hexDigest(const std::array<std::uint8_t, 32>& d) {
    static constexpr char hex[] = "0123456789abcdef";
    std::string s;
    s.reserve(64);
    for (auto b : d) { s += hex[b >> 4]; s += hex[b & 15]; }
    return s;
}

bool sha256File(const fs::path& path, std::string& outHex) {
    std::FILE* f = std::fopen(path.string().c_str(), "rb");
    if (!f) return false;
    Sha256 sha;
    std::uint8_t buf[65536];
    std::size_t n;
    while ((n = std::fread(buf, 1, sizeof(buf), f)) > 0) sha.update(buf, n);
    const bool ok = std::ferror(f) == 0;
    std::fclose(f);
    if (ok) outHex = hexDigest(sha.finish());
    return ok;
}

// ------------------------------------------------------------------ texto
std::string lower(std::string s) {
    for (auto& c : s) c = char(std::tolower((unsigned char)c));
    return s;
}
std::string trim(const std::string& s) {
    const auto b = s.find_first_not_of(" \t\r\n");
    if (b == std::string::npos) return {};
    const auto e = s.find_last_not_of(" \t\r\n");
    return s.substr(b, e - b + 1);
}
bool contains(const std::string& hay, const char* needle) {
    return hay.find(needle) != std::string::npos;
}
std::string jsonEscape(const std::string& s) {
    std::string out;
    for (char ch : s) {
        const auto c = (unsigned char)ch;
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (c < 0x20) {
                    char buf[8];
                    std::snprintf(buf, sizeof(buf), "\\u%04x", c);
                    out += buf;
                } else out += char(c);
        }
    }
    return out;
}
std::string jsonNum(double v) {
    if (std::abs(v - std::floor(v)) < 1e-9 && std::abs(v) < 1e15)
        return std::to_string((long long)v);
    char buf[64];
    std::snprintf(buf, sizeof(buf), "%.6g", v);
    return buf;
}
bool parseDouble(const std::string& s, double& out) {
    if (s.empty()) return false;
    char* end = nullptr;
    out = std::strtod(s.c_str(), &end);
    return end != s.c_str() && std::isfinite(out);
}
double opcodeNum(const std::map<std::string, std::string>& r, const char* name, double def) {
    auto it = r.find(name);
    double v;
    return (it != r.end() && parseDouble(it->second, v)) ? v : def;
}
// Tecla SFZ: número ou nome de nota (c4, f#3, eb2; c4 = 60).
bool parseKey(const std::string& raw, int& out) {
    const std::string s = lower(trim(raw));
    double v;
    if (parseDouble(s, v)) { out = int(std::lround(v)); return true; }
    static const std::map<char, int> base{{'c',0},{'d',2},{'e',4},{'f',5},{'g',7},{'a',9},{'b',11}};
    auto it = base.find(s.empty() ? '?' : s[0]);
    if (it == base.end()) return false;
    std::size_t i = 1;
    int semi = it->second;
    if (i < s.size() && (s[i] == '#' || s[i] == 's')) { ++semi; ++i; }
    else if (i < s.size() && s[i] == 'b') { --semi; ++i; }
    double oct;
    if (!parseDouble(s.substr(i), oct)) return false;
    out = int(std::lround(oct)) * 12 + 12 + semi;
    return true;
}

// ------------------------------------------------------- tabelas do mapa
struct GmSlot { const char* slot; const char* family; int strip; int choke;
                const char* art; double openness; bool hasOpenness; };
// Mesma tabela do protótipo/motor: tecla GM -> slot/strip/choke/articulação.
const std::map<int, GmSlot>& gmTable() {
    static const std::map<int, GmSlot> t = {
        {35, {"kick","kick",0,0,"hit",0,false}},
        {36, {"kick","kick",0,0,"hit",0,false}},
        {37, {"snare","snare",1,0,"sidestick",0,false}},
        {38, {"snare","snare",1,0,"hit",0,false}},
        {40, {"snare","snare",1,0,"rimshot",0,false}},
        {41, {"floor","tom",5,0,"hit",0,false}},
        {43, {"floor","tom",5,0,"hit",0,false}},
        {42, {"hihat","hihat",6,1,"closed",0.0,true}},
        {44, {"hihat","hihat",6,1,"pedal",0.0,true}},
        {45, {"tom3","tom",4,0,"hit",0,false}},
        {46, {"hihat","hihat",6,1,"open",1.0,true}},
        {47, {"tom2","tom",3,0,"hit",0,false}},
        {48, {"tom2","tom",3,0,"hit",0,false}},
        {49, {"crash1","cymbal",7,2,"hit",0,false}},
        {50, {"tom1","tom",2,0,"hit",0,false}},
        {51, {"ride","cymbal",9,4,"hit",0,false}},
        {52, {"china","cymbal",11,5,"hit",0,false}},
        {53, {"ride","cymbal",9,4,"bell",0,false}},
        {54, {"tambourine","perc",13,0,"hit",0,false}},
        {55, {"splash","cymbal",10,6,"hit",0,false}},
        {56, {"cowbell","perc",12,0,"hit",0,false}},
        {57, {"crash2","cymbal",8,3,"hit",0,false}},
        {59, {"ride","cymbal",9,4,"hit",0,false}},
    };
    return t;
}
int stripForSlot(const std::string& slot) {
    for (const auto& [key, g] : gmTable())
        if (slot == g.slot) return g.strip;
    return -1;
}

// Dicas de articulação no nome do sample (só refinam dentro da peça).
std::string articulationFor(const std::string& slot, const std::string& def,
                            const std::string& sampleLower) {
    struct Hint { std::vector<const char*> needles; const char* art; };
    static const std::vector<Hint> hints = {
        {{"rimshot", "rim_shot", "rim-shot", "rim shot"}, "rimshot"},
        {{"sidestick", "side_stick", "side-stick", "cross_stick", "cross-stick"}, "sidestick"},
        {{"bell"}, "bell"},
        {{"edge", "shank"}, "edge"},
        {{"choke", "grab", "mute"}, "choke"},
        {{"pedal", "foot", "chick"}, "pedal"},
        {{"semi", "half", "loose"}, "semi-open"},
        {{"open"}, "open"},
        {{"closed", "tight"}, "closed"},
        {{"brush"}, "brush"},
        {{"mallet"}, "mallet"},
    };
    for (const auto& h : hints) {
        bool hit = false;
        for (auto* n : h.needles) hit = hit || contains(sampleLower, n);
        if (!hit) continue;
        const std::string art = h.art;
        if (slot == "hihat" &&
            (art == "closed" || art == "pedal" || art == "semi-open" || art == "open"))
            return art;
        if (slot == "snare" && (art == "rimshot" || art == "sidestick" || art == "brush"))
            return art;
        if ((slot == "ride" || slot == "crash1" || slot == "crash2" ||
             slot == "splash" || slot == "china") &&
            (art == "bell" || art == "edge" || art == "choke" || art == "mallet"))
            return art;
    }
    return def;
}
std::optional<double> opennessFor(const std::string& art) {
    if (art == "closed" || art == "pedal") return 0.0;
    if (art == "semi-open") return 0.5;
    if (art == "open") return 1.0;
    return std::nullopt;
}
// Papel de mic pelo nome (multi-mic); sem dica reconhecível = close.
std::string micRole(const std::string& hayLower) {
    if (contains(hayLower, "overhead") || contains(hayLower, "over_head") ||
        contains(hayLower, "over-head") || contains(hayLower, "_oh_") ||
        contains(hayLower, "_oh.") || contains(hayLower, "/oh_") ||
        contains(hayLower, " ohl") || contains(hayLower, " ohr") ||
        contains(hayLower, "_ohl") || contains(hayLower, "_ohr"))
        return "overhead";
    if (contains(hayLower, "room") || contains(hayLower, "ambience") ||
        contains(hayLower, "ambient") || contains(hayLower, "_amb_") ||
        contains(hayLower, "_amb.") || contains(hayLower, "_ambl") ||
        contains(hayLower, "_ambr"))
        return "room";
    if (contains(hayLower, "bleed")) return "bleed";
    return "close";
}

const std::set<std::string>& supportedOpcodes() {
    static const std::set<std::string> s = {
        "sample", "default_path", "key", "lokey", "hikey", "pitch_keycenter",
        "lovel", "hivel", "seq_length", "seq_position", "group", "off_by",
        "off_mode", "volume", "pan", "tune", "transpose", "offset", "end",
        "trigger", "lorand", "hirand", "amp_veltrack", "output",
        "group_label", "region_label", "label"};
    return s;
}
// Opcodes que mudam o som de um jeito que o pack one-shot não representa:
// reportados no plano, nunca fingidos (envelope/filtro/LFO/loop/keyswitch/CC).
bool isSoundChanging(const std::string& op) {
    static const std::set<std::string> exact = {
        "cutoff", "resonance", "fil_type", "delay", "delay_random",
        "rt_decay", "pitch_keytrack", "amp_keytrack", "bend_up", "bend_down",
        "xfin_lokey", "xfin_hikey", "xfout_lokey", "xfout_hikey"};
    if (exact.count(op)) return true;
    static const char* prefixes[] = {
        "ampeg_", "fileg_", "pitcheg_", "amplfo_", "pitchlfo_", "fillfo_",
        "eq1_", "eq2_", "eq3_", "sw_", "on_locc", "on_hicc", "loop_",
        "fil_", "cutoff", "resonance", "lfo", "eg0", "curve"};
    for (auto* p : prefixes)
        if (op.rfind(p, 0) == 0) return true;
    return false;
}

// ------------------------------------------------------------- sandbox
// Raiz = pasta do .sfz escolhido. Tudo que o importador lê (includes e
// samples) precisa estar dentro dela, resolvendo ".." e symlinks.
fs::path canonicalOrLexical(const fs::path& p) {
    std::error_code ec;
    auto c = fs::canonical(p, ec);
    if (!ec) return c;
    return fs::weakly_canonical(p, ec);
}
bool isInside(const fs::path& root, const fs::path& p) {
    const std::string r = root.string(), s = p.string();
    return s == r || (s.size() > r.size() && s.compare(0, r.size(), r) == 0 &&
                      s[r.size()] == '/');
}
std::string slashes(std::string s) {
    std::replace(s.begin(), s.end(), '\\', '/');
    return s;
}

// -------------------------------------------------------------- parser
struct Region {
    std::map<std::string, std::string> op;
    fs::path sfzDir; // pasta do arquivo onde a região foi declarada
};
struct ParseState {
    fs::path root;
    std::map<std::string, std::string> defines;
    std::vector<std::string> includeStack; // ciclo de #include
    std::map<std::string, int> opcodeCounts;
    std::vector<std::string> warnings;
    std::vector<BlockedRegion> blocked;
};

std::string applyDefines(std::string v, const std::map<std::string, std::string>& defines) {
    for (int pass = 0; pass < 4; ++pass) {
        bool changed = false;
        for (const auto& [var, val] : defines) {
            std::size_t pos = 0;
            while ((pos = v.find(var, pos)) != std::string::npos) {
                v.replace(pos, var.size(), val);
                pos += val.size();
                changed = true;
            }
        }
        if (!changed) break;
    }
    return v;
}

// Absorve opcodes nome=valor de um trecho (valor vai até o próximo
// opcode=, como no protótipo; sample com espaço no nome funciona).
void absorbOpcodes(const std::string& chunk, std::map<std::string, std::string>& target,
                   std::map<std::string, int>& counts) {
    struct Hit { std::size_t start, valueStart; std::string name; };
    std::vector<Hit> hits;
    for (std::size_t i = 0; i < chunk.size();) {
        const unsigned char c = (unsigned char)chunk[i];
        const bool prevOk = i == 0 || !(std::isalnum((unsigned char)chunk[i - 1]) ||
                                        chunk[i - 1] == '_' || chunk[i - 1] == '$');
        if (prevOk && std::isalpha(c)) {
            std::size_t j = i;
            while (j < chunk.size() &&
                   (std::isalnum((unsigned char)chunk[j]) || chunk[j] == '_'))
                ++j;
            std::size_t k = j;
            while (k < chunk.size() && (chunk[k] == ' ' || chunk[k] == '\t')) ++k;
            if (k < chunk.size() && chunk[k] == '=') {
                hits.push_back({i, k + 1, lower(chunk.substr(i, j - i))});
                i = k + 1;
                continue;
            }
            i = j;
        } else ++i;
    }
    for (std::size_t h = 0; h < hits.size(); ++h) {
        const std::size_t end = h + 1 < hits.size() ? hits[h + 1].start : chunk.size();
        target[hits[h].name] = trim(chunk.substr(hits[h].valueStart,
                                                 end - hits[h].valueStart));
        counts[hits[h].name]++;
    }
}

bool readTextFile(const fs::path& p, std::string& out) {
    std::FILE* f = std::fopen(p.string().c_str(), "rb");
    if (!f) return false;
    char buf[65536];
    std::size_t n;
    while ((n = std::fread(buf, 1, sizeof(buf), f)) > 0) out.append(buf, n);
    const bool ok = std::ferror(f) == 0;
    std::fclose(f);
    return ok;
}

// Lê um SFZ (com #include/#define e herança control/global/master/group/
// region) e anexa as regiões já herdadas. Include fora da raiz é
// bloqueado; ciclo de include é ignorado com aviso.
void parseSfzFile(const fs::path& path, ParseState& st,
                  const std::map<std::string, std::string>& inherited,
                  std::vector<Region>& regions) {
    const std::string canon = canonicalOrLexical(path).string();
    if (std::find(st.includeStack.begin(), st.includeStack.end(), canon) !=
        st.includeStack.end()) {
        st.warnings.push_back("include circular ignorado: " + path.filename().string());
        return;
    }
    std::string text;
    if (!readTextFile(path, text)) {
        st.warnings.push_back("arquivo SFZ nao lido: " + path.string());
        return;
    }
    // Comentários // até o fim da linha (sem quebrar "://" de caminho/URL).
    {
        std::string clean;
        clean.reserve(text.size());
        for (std::size_t i = 0; i < text.size();) {
            if (text[i] == '/' && i + 1 < text.size() && text[i + 1] == '/' &&
                (i == 0 || text[i - 1] != ':')) {
                while (i < text.size() && text[i] != '\n') ++i;
            } else clean += text[i++];
        }
        text = std::move(clean);
    }

    st.includeStack.push_back(canon);
    std::map<std::string, std::string> scopes[4]; // control global master group
    std::string currentHeader;
    std::map<std::string, std::string> current; // opcodes do header atual
    bool hasCurrent = false;
    auto scopeIndex = [](const std::string& h) {
        if (h == "control") return 0;
        if (h == "global") return 1;
        if (h == "master") return 2;
        if (h == "group") return 3;
        return -1;
    };
    auto mergedAll = [&] {
        std::map<std::string, std::string> m = inherited;
        for (auto& s : scopes) for (auto& [k, v] : s) m[k] = v;
        return m;
    };
    std::function<void()> flush = [&] {
        if (!hasCurrent) return;
        if (currentHeader == "region")
            regions.push_back({current, path.parent_path()});
        else if (scopeIndex(currentHeader) >= 0)
            scopes[scopeIndex(currentHeader)] = current;
        hasCurrent = false;
        currentHeader.clear();
        current.clear();
    };

    std::size_t chunkStart = 0, search = 0;
    while (search < text.size()) {
        // próximo token estrutural: #include "...", #define $X v, <header>
        std::size_t tok = std::string::npos, tokEnd = std::string::npos;
        enum Kind { Include, Define, Header } kind = Header;
        std::string tokArg, tokName;
        for (std::size_t i = search; i < text.size(); ++i) {
            if (text.compare(i, 8, "#include") == 0) {
                const auto q1 = text.find('"', i);
                const auto q2 = q1 == std::string::npos ? q1 : text.find('"', q1 + 1);
                const auto nl = text.find('\n', i);
                if (q2 != std::string::npos && (nl == std::string::npos || q1 < nl)) {
                    tok = i; tokEnd = q2 + 1; kind = Include;
                    tokArg = text.substr(q1 + 1, q2 - q1 - 1);
                }
                break;
            }
            if (text.compare(i, 7, "#define") == 0) {
                std::size_t j = i + 7;
                while (j < text.size() && std::isspace((unsigned char)text[j])) ++j;
                std::size_t k = j;
                while (k < text.size() && !std::isspace((unsigned char)text[k])) ++k;
                std::size_t v = k;
                while (v < text.size() && (text[v] == ' ' || text[v] == '\t')) ++v;
                std::size_t ve = v;
                while (ve < text.size() && !std::isspace((unsigned char)text[ve])) ++ve;
                if (k > j && ve > v) {
                    tok = i; tokEnd = ve; kind = Define;
                    tokName = text.substr(j, k - j);
                    tokArg = text.substr(v, ve - v);
                }
                break;
            }
            if (text[i] == '<') {
                const auto gt = text.find('>', i);
                if (gt != std::string::npos && gt - i <= 16) {
                    const std::string name = lower(trim(text.substr(i + 1, gt - i - 1)));
                    static const std::set<std::string> headers = {
                        "control", "global", "master", "group", "region",
                        "curve", "effect"};
                    if (headers.count(name)) {
                        tok = i; tokEnd = gt + 1; kind = Header; tokName = name;
                        break;
                    }
                }
            }
        }
        if (tok == std::string::npos) break;
        if (hasCurrent && tok > chunkStart)
            absorbOpcodes(text.substr(chunkStart, tok - chunkStart), current,
                          st.opcodeCounts);
        if (kind == Define) {
            st.defines[tokName] = tokArg;
        } else if (kind == Include) {
            // escopo vigente vale p/ as regiões do include (como no protótipo)
            if (hasCurrent && scopeIndex(currentHeader) >= 0)
                scopes[scopeIndex(currentHeader)] = current;
            const std::string rel = slashes(applyDefines(tokArg, st.defines));
            const fs::path inc = canonicalOrLexical(path.parent_path() / rel);
            if (!isInside(st.root, inc)) {
                st.blocked.push_back({tokArg, "include fora da pasta escolhida"});
                st.warnings.push_back("include bloqueado (fora da pasta escolhida): " + tokArg);
            } else if (!fs::is_regular_file(inc)) {
                st.warnings.push_back("include nao encontrado: " + tokArg);
            } else {
                parseSfzFile(inc, st, mergedAll(), regions);
            }
        } else { // Header
            flush();
            const int idx = scopeIndex(tokName);
            if (idx >= 0) {
                for (int s = idx; s < 4; ++s) scopes[s].clear();
                currentHeader = tokName;
                current.clear();
                hasCurrent = true;
            } else if (tokName == "region") {
                currentHeader = tokName;
                current = mergedAll();
                hasCurrent = true;
            } else {
                st.warnings.push_back("header <" + tokName + "> ignorado (sem suporte)");
                currentHeader = tokName;
                current.clear();
                hasCurrent = true;
            }
        }
        chunkStart = tokEnd;
        search = tokEnd;
    }
    if (hasCurrent && text.size() > chunkStart)
        absorbOpcodes(text.substr(chunkStart), current, st.opcodeCounts);
    flush();
    st.includeStack.pop_back();
}

// ------------------------------------------------- resolução de sample
// Resolve o sample da região dentro da raiz. Retorna caminho absoluto ou
// vazio + motivo (bloqueado/ausente). Nunca lê fora da pasta escolhida.
fs::path resolveSample(const Region& r, const fs::path& root, std::string& reason) {
    std::string sample = slashes(trim(r.op.at("sample")));
    if (sample.size() >= 2 && sample.front() == '"' && sample.back() == '"')
        sample = sample.substr(1, sample.size() - 2);
    if (sample.empty() || sample[0] == '*') {
        reason = "sample especial do SFZ (" + sample + ") sem audio importavel";
        return {};
    }
    std::vector<fs::path> candidates;
    const fs::path samplePath(sample);
    if (samplePath.is_absolute()) {
        candidates.push_back(samplePath);
    } else {
        auto dp = r.op.find("default_path");
        if (dp != r.op.end() && !trim(dp->second).empty())
            candidates.push_back(r.sfzDir / slashes(trim(dp->second)) / samplePath);
        candidates.push_back(r.sfzDir / samplePath);
        candidates.push_back(root / samplePath);
    }
    bool sawOutside = false;
    for (const auto& cand : candidates) {
        const fs::path norm = canonicalOrLexical(cand);
        if (!isInside(root, norm)) { sawOutside = true; continue; }
        if (fs::is_regular_file(norm)) return norm;
        // Kits vindos do Windows: caixa do nome pode divergir no Linux/macOS.
        std::error_code ec;
        const fs::path dir = norm.parent_path();
        if (fs::is_directory(dir, ec)) {
            const std::string want = lower(norm.filename().string());
            for (const auto& entry : fs::directory_iterator(dir, ec)) {
                if (lower(entry.path().filename().string()) == want &&
                    entry.is_regular_file(ec)) {
                    const fs::path found = canonicalOrLexical(entry.path());
                    if (isInside(root, found)) return found;
                    sawOutside = true;
                }
            }
        }
    }
    reason = sawOutside ? "sample fora da pasta escolhida (bloqueado)"
                        : "sample nao encontrado na pasta escolhida";
    return {};
}

std::optional<int> regionKey(const std::map<std::string, std::string>& r) {
    int key;
    auto it = r.find("key");
    if (it != r.end() && parseKey(it->second, key)) return key;
    int lo = 0, hi = 127;
    if ((it = r.find("lokey")) != r.end()) parseKey(it->second, lo);
    if ((it = r.find("hikey")) != r.end()) parseKey(it->second, hi);
    if ((it = r.find("pitch_keycenter")) != r.end() && parseKey(it->second, key))
        return key;
    if (lo == hi) return lo;
    return std::nullopt; // faixa larga sem centro: mapeamento do usuário
}

juce::AudioFormatManager& formatManager() {
    // Um por thread de carga (AudioFormatManager não é thread-safe p/
    // registro; depois de registrado, createReaderFor é reentrante o
    // bastante p/ uso sequencial no job — mantemos thread_local).
    thread_local juce::AudioFormatManager fm;
    thread_local bool registered = [] {
        fm.registerFormat(new juce::WavAudioFormat(), false);
        fm.registerFormat(new juce::AiffAudioFormat(), false);
#if JUCE_USE_FLAC
        fm.registerFormat(new juce::FlacAudioFormat(), false);
#endif
#if JUCE_USE_OGGVORBIS
        fm.registerFormat(new juce::OggVorbisAudioFormat(), false);
#endif
        return true;
    }();
    (void)registered;
    return fm;
}

struct RegionWork {
    StemPlan stem;
    int velLo = 1, velHi = 127;
    int seq = 1;
    bool hasSeq = false, hasRand = false;
    double lorand = 0.0, hirand = 1.0;
};
struct ArtWork {
    std::string id;
    std::optional<double> openness;
    std::vector<RegionWork> regions;
};
struct PieceWork {
    PiecePlan piece;
    std::vector<ArtWork> arts;
};

// Fecha buracos de velocity estendendo a camada vizinha (reportado) e
// resolve sobreposições fundindo takes na camada anterior (reportado):
// o pack exige cobertura 1..127 sem buraco nem sobreposição.
std::vector<LayerPlan> normalizeLayers(
        std::map<std::pair<int, int>, std::vector<TakePlan>> byRange,
        std::vector<std::string>& warnings, const std::string& where) {
    std::vector<LayerPlan> out;
    for (auto& [range, takes] : byRange) {
        int lo = std::clamp(range.first, 1, 127);
        int hi = std::clamp(range.second, 1, 127);
        if (lo > hi) std::swap(lo, hi);
        if (out.empty()) {
            if (lo != 1)
                warnings.push_back(where + ": camada " + std::to_string(range.first) +
                                   "-" + std::to_string(range.second) +
                                   " estendida p/ 1-" + std::to_string(hi) +
                                   " (buraco de velocity na fonte)");
            out.push_back({1, hi, std::move(takes)});
        } else {
            const int fixedLo = out.back().velMax + 1;
            if (hi < fixedLo) {
                warnings.push_back(where + ": camada " + std::to_string(range.first) +
                                   "-" + std::to_string(range.second) +
                                   " sobreposta a anterior; takes fundidos como "
                                   "round-robin dela");
                for (auto& t : takes) out.back().takes.push_back(std::move(t));
                continue;
            }
            if (fixedLo != range.first)
                warnings.push_back(where + ": camada " + std::to_string(range.first) +
                                   "-" + std::to_string(range.second) +
                                   " ajustada p/ " + std::to_string(fixedLo) + "-" +
                                   std::to_string(hi) +
                                   " (buraco/sobreposicao de velocity na fonte)");
            out.push_back({fixedLo, hi, std::move(takes)});
        }
    }
    if (!out.empty() && out.back().velMax != 127) {
        warnings.push_back(where + ": camada superior estendida p/ " +
                           std::to_string(out.back().velMin) +
                           "-127 (buraco de velocity na fonte)");
        out.back().velMax = 127;
    }
    return out;
}

} // namespace

int ImportPlan::countArticulations() const {
    int n = 0;
    for (auto& p : pieces) n += int(p.articulations.size());
    return n;
}
int ImportPlan::countLayers() const {
    int n = 0;
    for (auto& p : pieces) for (auto& a : p.articulations) n += int(a.layers.size());
    return n;
}
int ImportPlan::countTakes() const {
    int n = 0;
    for (auto& p : pieces) for (auto& a : p.articulations)
        for (auto& l : a.layers) n += int(l.takes.size());
    return n;
}

bool inspectSfz(const std::string& sfzPath, const InspectOptions& options,
                ImportPlan& plan, std::vector<std::string>& errors) {
    plan = ImportPlan{};
    errors.clear();
    const fs::path sfz(sfzPath);
    std::error_code ec;
    if (!fs::is_regular_file(sfz, ec)) {
        errors.push_back("arquivo SFZ nao encontrado: " + sfzPath);
        return false;
    }
    plan.sfzPath = sfzPath;
    const fs::path root = canonicalOrLexical(
        sfz.has_parent_path() ? sfz.parent_path() : fs::path("."));
    plan.rootDir = root.string();

    ParseState st;
    st.root = root;
    std::vector<Region> regions;
    parseSfzFile(sfz, st, {}, regions);
    plan.regionCount = int(regions.size());
    plan.warnings = st.warnings;
    plan.blocked = st.blocked;
    for (const auto& [op, count] : st.opcodeCounts) {
        (void)count;
        if (supportedOpcodes().count(op)) continue;
        if (isSoundChanging(op)) plan.ignoredSoundChangingOpcodes.push_back(op);
        else plan.unknownOpcodes.push_back(op);
    }
    std::sort(plan.ignoredSoundChangingOpcodes.begin(),
              plan.ignoredSoundChangingOpcodes.end());
    std::sort(plan.unknownOpcodes.begin(), plan.unknownOpcodes.end());

    // #define vale p/ o arquivo inteiro (como no protótipo).
    for (auto& r : regions)
        for (auto& [k, v] : r.op) v = applyDefines(v, st.defines);

    std::vector<PieceWork> work;
    std::map<std::string, std::size_t> pieceIndex;
    std::map<std::string, std::array<int, 3>> probeCache; // path -> sr,ch,frames(hi/lo)
    std::map<std::string, std::int64_t> probeFrames;
    std::set<std::string> warnedOnce;
    auto warnOnce = [&](const std::string& key, const std::string& msg) {
        if (warnedOnce.insert(key).second) plan.warnings.push_back(msg);
    };

    for (const auto& r : regions) {
        auto sampleIt = r.op.find("sample");
        if (sampleIt == r.op.end() || trim(sampleIt->second).empty()) continue;
        const std::string trigger = lower(trim(
            r.op.count("trigger") ? r.op.at("trigger") : std::string("attack")));
        if (trigger != "attack" && trigger != "first" && trigger != "legato") {
            warnOnce("trigger" + trigger,
                     "trigger=" + trigger + " nao suportado: regiao fora do pack");
            continue;
        }
        const auto key = regionKey(r.op);
        int lokeyNum = -1, hikeyNum = -1;
        if (r.op.count("lokey")) parseKey(r.op.at("lokey"), lokeyNum);
        if (r.op.count("hikey")) parseKey(r.op.at("hikey"), hikeyNum);
        if (lokeyNum < 0 && key) lokeyNum = *key;
        if (hikeyNum < 0 && key) hikeyNum = *key;
        std::string slot, family, art;
        int strip = -1, choke = 0;
        std::optional<double> openness;
        const MappingOverride* overridePtr = nullptr;
        if (key) {
            auto it = options.mapping.find(*key);
            if (it != options.mapping.end()) overridePtr = &it->second;
        } else {
            for (const auto& rm : options.rangeMapping)
                if (rm.lokey == lokeyNum && rm.hikey == hikeyNum)
                    overridePtr = &rm.mapping;
        }
        if (overridePtr) {
            const auto& o = *overridePtr;
            slot = o.slot;
            family = o.family.empty() ? o.slot : o.family;
            strip = o.strip >= 0 ? o.strip : stripForSlot(slot);
            choke = o.chokeGroup;
            art = o.articulation;
            openness = o.openness;
        } else if (key && gmTable().count(*key)) {
            const auto& g = gmTable().at(*key);
            slot = g.slot; family = g.family; strip = g.strip; choke = g.choke;
            art = articulationFor(slot, g.art, lower(sampleIt->second));
            openness = slot == "hihat" ? opennessFor(art)
                       : (g.hasOpenness ? std::optional<double>(g.openness)
                                        : std::nullopt);
        } else {
            plan.unmapped.push_back({key, sampleIt->second,
                                     r.op.count("lokey") ? r.op.at("lokey") : "",
                                     r.op.count("hikey") ? r.op.at("hikey") : "",
                                     lokeyNum, hikeyNum});
            continue;
        }

        std::string reason;
        const fs::path src = resolveSample(r, root, reason);
        if (src.empty()) {
            plan.blocked.push_back({sampleIt->second, reason});
            continue;
        }
        // Sondagem (só cabeçalho): formato suportado? SR/canais/frames.
        const std::string srcStr = src.string();
        if (!probeCache.count(srcStr)) {
            std::unique_ptr<juce::AudioFormatReader> reader(
                formatManager().createReaderFor(juce::File(srcStr)));
            if (!reader || reader->sampleRate <= 0 || reader->lengthInSamples <= 0 ||
                reader->numChannels == 0) {
                probeCache[srcStr] = {0, 0, 0};
                probeFrames[srcStr] = 0;
            } else {
                probeCache[srcStr] = {int(std::lround(reader->sampleRate)),
                                      int(reader->numChannels), 0};
                probeFrames[srcStr] = reader->lengthInSamples;
                if (reader->numChannels > 2)
                    warnOnce("ch" + srcStr,
                             "sample com mais de 2 canais (usados os 2 primeiros): " +
                             sampleIt->second);
            }
        }
        const auto probe = probeCache[srcStr];
        if (probe[0] <= 0) {
            plan.blocked.push_back({sampleIt->second,
                "formato de audio nao suportado ou ilegivel (WAV/AIFF/FLAC/OGG)"});
            continue;
        }

        RegionWork w;
        w.stem.sample = sampleIt->second;
        w.stem.sourcePath = srcStr;
        w.stem.sourceSampleRate = probe[0];
        w.stem.sourceChannels = probe[1];
        w.stem.sourceFrames = probeFrames[srcStr];
        const std::string hay = lower(sampleIt->second + " " +
            (r.op.count("group_label") ? r.op.at("group_label") : std::string()));
        w.stem.role = micRole(hay);
        w.stem.gainDb = opcodeNum(r.op, "volume", 0.0);
        if (w.stem.gainDb < -60.0 || w.stem.gainDb > 24.0) {
            warnOnce("vol", "volume fora de -60..+24 dB limitado ao importar");
            w.stem.gainDb = std::clamp(w.stem.gainDb, -60.0, 24.0);
        }
        w.stem.pan = std::clamp(opcodeNum(r.op, "pan", 0.0), -100.0, 100.0) / 100.0;
        w.stem.tuneSemitones = opcodeNum(r.op, "tune", 0.0) / 100.0 +
                               opcodeNum(r.op, "transpose", 0.0);
        if (std::abs(w.stem.tuneSemitones) > 24.0) {
            warnOnce("tune", "tune/transpose alem de +-24 semitons limitado");
            w.stem.tuneSemitones = std::clamp(w.stem.tuneSemitones, -24.0, 24.0);
        }
        w.stem.offset = std::max<std::int64_t>(
            0, (std::int64_t)std::llround(opcodeNum(r.op, "offset", 0.0)));
        w.stem.end = r.op.count("end")
            ? (std::int64_t)std::llround(opcodeNum(r.op, "end", -1.0)) : -1;
        if (std::abs(opcodeNum(r.op, "amp_veltrack", 100.0) - 100.0) > 1e-9)
            warnOnce("veltrack",
                     "amp_veltrack != 100 nao representado (curva do motor vale)");
        if (std::abs(opcodeNum(r.op, "output", 0.0)) > 1e-9)
            warnOnce("output", "output != 0 ignorado (roteamento e do mixer)");

        w.velLo = int(std::lround(opcodeNum(r.op, "lovel", 1.0)));
        w.velHi = int(std::lround(opcodeNum(r.op, "hivel", 127.0)));
        if (w.velLo > w.velHi) std::swap(w.velLo, w.velHi);
        w.velLo = std::clamp(w.velLo, 1, 127);
        w.velHi = std::clamp(w.velHi, 1, 127);
        w.hasSeq = r.op.count("seq_position") > 0;
        w.seq = std::max(1, int(std::lround(opcodeNum(r.op, "seq_position", 1.0))));
        w.hasRand = r.op.count("lorand") || r.op.count("hirand");
        w.lorand = opcodeNum(r.op, "lorand", 0.0);
        w.hirand = opcodeNum(r.op, "hirand", 1.0);

        auto pit = pieceIndex.find(slot);
        if (pit == pieceIndex.end()) {
            PieceWork pw;
            pw.piece = {slot, family, slot, strip, choke, {}};
            work.push_back(std::move(pw));
            pit = pieceIndex.emplace(slot, work.size() - 1).first;
        }
        auto& arts = work[pit->second].arts;
        auto ait = std::find_if(arts.begin(), arts.end(),
                                [&](const ArtWork& a) { return a.id == art; });
        if (ait == arts.end()) {
            arts.push_back({art, openness, {}});
            ait = arts.end() - 1;
        }
        ait->regions.push_back(std::move(w));
    }

    // Agrupa regiões em camadas/takes/stems.
    std::map<int, int> srVotes;
    for (auto& pw : work) {
        PiecePlan piece = pw.piece;
        for (auto& aw : pw.arts) {
            // lorand/hirand (aleatório) vira round-robin aproximado.
            std::map<std::tuple<int, int, double, double>, int> randSeq;
            std::map<std::pair<int, int>, int> nextSeq;
            bool usedRand = false;
            for (auto& w : aw.regions) {
                const auto velKey = std::make_pair(w.velLo, w.velHi);
                if (w.hasSeq)
                    nextSeq[velKey] = std::max(nextSeq[velKey], w.seq + 1);
            }
            for (auto& w : aw.regions) {
                if (w.hasSeq || !w.hasRand) continue;
                usedRand = true;
                const auto rk = std::make_tuple(w.velLo, w.velHi, w.lorand, w.hirand);
                auto it = randSeq.find(rk);
                if (it == randSeq.end()) {
                    int& next = nextSeq[{w.velLo, w.velHi}];
                    if (next == 0) next = 1;
                    it = randSeq.emplace(rk, next++).first;
                }
                w.seq = it->second;
            }
            if (usedRand)
                plan.warnings.push_back(piece.slot + "/" + aw.id +
                    ": lorand/hirand convertido em round-robin aproximado");

            std::map<std::tuple<int, int, int>, TakePlan> takes;
            for (auto& w : aw.regions)
                takes[{w.velLo, w.velHi, w.seq}].stems.push_back(w.stem);
            std::map<std::pair<int, int>, std::vector<TakePlan>> byRange;
            for (auto& [tk, take] : takes) {
                // overhead/room são buses: um de cada por take (motor).
                std::set<std::string> busSeen;
                for (auto& stem : take.stems) {
                    if ((stem.role == "overhead" || stem.role == "room") &&
                        !busSeen.insert(stem.role).second) {
                        plan.warnings.push_back(piece.slot + "/" + aw.id + ": " +
                            stem.role + " duplicado no take (" + stem.sample +
                            ") rebaixado p/ close");
                        stem.role = "close";
                    }
                }
                if (take.stems.size() > 16) {
                    plan.warnings.push_back(piece.slot + "/" + aw.id +
                        ": take com mais de 16 stems; extras fora do pack");
                    take.stems.resize(16);
                }
                byRange[{std::get<0>(tk), std::get<1>(tk)}].push_back(std::move(take));
            }
            ArticulationPlan art;
            art.id = aw.id;
            art.openness = aw.openness;
            art.layers = normalizeLayers(std::move(byRange), plan.warnings,
                                         piece.slot + "/" + aw.id);
            piece.articulations.push_back(std::move(art));
        }
        plan.pieces.push_back(std::move(piece));
    }
    std::sort(plan.pieces.begin(), plan.pieces.end(),
              [](const PiecePlan& a, const PiecePlan& b) {
                  return a.strip != b.strip ? a.strip < b.strip : a.slot < b.slot;
              });
    std::set<int> stripsSeen;
    for (auto& p : plan.pieces)
        if (p.strip >= 0 && !stripsSeen.insert(p.strip).second)
            plan.warnings.push_back("strip " + std::to_string(p.strip) +
                                    " repetida entre pecas (slot " + p.slot + ")");

    for (auto& p : plan.pieces) for (auto& a : p.articulations)
        for (auto& l : a.layers) for (auto& t : l.takes)
            for (auto& s : t.stems) {
                ++plan.totalStems;
                srVotes[s.sourceSampleRate]++;
            }
    if (!srVotes.empty()) {
        plan.targetSampleRate = std::max_element(
            srVotes.begin(), srVotes.end(),
            [](const auto& a, const auto& b) {
                return a.second != b.second ? a.second < b.second
                                            : a.first < b.first;
            })->first;
        if (srVotes.size() > 1) {
            std::string list;
            for (auto& [sr, n] : srVotes) list += (list.empty() ? "" : ", ") +
                                                  std::to_string(sr);
            plan.warnings.push_back("sample rates mistos (" + list +
                "): stems reamostrados p/ " +
                std::to_string(plan.targetSampleRate) + " Hz no pack");
        }
    }
    for (auto& p : plan.pieces) for (auto& a : p.articulations)
        for (auto& l : a.layers) for (auto& t : l.takes)
            for (auto& s : t.stems) {
                std::int64_t frames = s.sourceFrames - s.offset;
                if (s.end > s.offset) frames = std::min(frames, s.end - s.offset);
                frames = std::max<std::int64_t>(0, frames);
                const double ratio = std::pow(2.0, s.tuneSemitones / 12.0);
                const double out = frames / ratio *
                    double(plan.targetSampleRate) / double(s.sourceSampleRate);
                const int ch = (s.sourceChannels == 1 && std::abs(s.pan) > 1e-9)
                                   ? 2 : std::min(s.sourceChannels, 2);
                plan.estimatedDecodedBytes +=
                    std::int64_t(out) * ch * 4;
                // FLAC 24-bit de bateria comprime ~40%: estimativa honesta.
                plan.estimatedDiskBytes +=
                    std::int64_t(out * ch * 3 * 0.6);
            }
    return true;
}

namespace {

// Reamostragem cúbica (Catmull-Rom) p/ tune/transpose e SR misto.
// step = frames da fonte por frame de saída.
std::vector<float> resampleCubic(const float* in, std::int64_t inFrames, double step,
                                 std::int64_t outFrames) {
    std::vector<float> out(std::size_t(outFrames), 0.0f);
    if (inFrames <= 0) return out;
    auto at = [&](std::int64_t i) {
        return in[std::size_t(std::clamp<std::int64_t>(i, 0, inFrames - 1))];
    };
    for (std::int64_t i = 0; i < outFrames; ++i) {
        const double pos = double(i) * step;
        const auto i0 = std::int64_t(std::floor(pos));
        const double t = pos - double(i0);
        const double p0 = at(i0 - 1), p1 = at(i0), p2 = at(i0 + 1), p3 = at(i0 + 2);
        out[std::size_t(i)] = float(0.5 * ((2.0 * p1) + (-p0 + p2) * t +
            (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t +
            (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t * t * t));
    }
    return out;
}

// Lê e converte um stem: offset/end, tune + SR alvo, pan. Volume NÃO é
// baked (vira gain_db no kit.json, reversível no mixer).
bool convertStem(const StemPlan& stem, int targetSr,
                 juce::AudioBuffer<float>& out, std::string& error) {
    std::unique_ptr<juce::AudioFormatReader> reader(
        formatManager().createReaderFor(juce::File(stem.sourcePath)));
    if (!reader) {
        error = "nao consegui ler o sample: " + stem.sample;
        return false;
    }
    const int channels = std::min<int>(int(reader->numChannels), 2);
    const std::int64_t total = reader->lengthInSamples;
    const std::int64_t start = std::clamp<std::int64_t>(stem.offset, 0, total);
    std::int64_t frames = total - start;
    if (stem.end > stem.offset) frames = std::min(frames, stem.end - stem.offset);
    if (frames <= 0) {
        error = "sample vazio apos offset/end: " + stem.sample;
        return false;
    }
    juce::AudioBuffer<float> raw(channels, int(frames));
    if (!reader->read(&raw, 0, int(frames), start, true, channels > 1)) {
        error = "falha lendo o sample: " + stem.sample;
        return false;
    }
    const double step = std::pow(2.0, stem.tuneSemitones / 12.0) *
                        double(stem.sourceSampleRate) / double(targetSr);
    const std::int64_t outFrames = std::max<std::int64_t>(
        1, std::llround(double(frames) / step));
    std::vector<std::vector<float>> chans;
    for (int ch = 0; ch < channels; ++ch)
        chans.push_back(std::abs(step - 1.0) < 1e-12
            ? std::vector<float>(raw.getReadPointer(ch),
                                 raw.getReadPointer(ch) + frames)
            : resampleCubic(raw.getReadPointer(ch), frames, step, outFrames));

    if (channels == 1 && std::abs(stem.pan) > 1e-9) {
        // mono -> estéreo, lei de potência constante (como o protótipo)
        const double angle = (stem.pan + 1.0) * juce::MathConstants<double>::pi / 4.0;
        const float gl = float(std::cos(angle)), gr = float(std::sin(angle));
        std::vector<float> right = chans[0];
        for (auto& v : chans[0]) v *= gl;
        for (auto& v : right) v *= gr;
        chans.push_back(std::move(right));
    } else if (channels == 2 && std::abs(stem.pan) > 1e-9) {
        // estéreo: balance preservando unity no centro
        const float gl = float(stem.pan > 0 ? 1.0 - stem.pan : 1.0);
        const float gr = float(stem.pan < 0 ? 1.0 + stem.pan : 1.0);
        for (auto& v : chans[0]) v *= gl;
        for (auto& v : chans[1]) v *= gr;
    }
    out.setSize(int(chans.size()), int(outFrames));
    for (std::size_t ch = 0; ch < chans.size(); ++ch)
        out.copyFrom(int(ch), 0, chans[ch].data(), int(outFrames));
    return true;
}

bool writeFlac(const fs::path& dest, const juce::AudioBuffer<float>& buffer,
               int sampleRate, const CancelCallback& shouldCancel,
               std::string& error) {
    juce::FlacAudioFormat flac;
    auto stream = std::make_unique<juce::FileOutputStream>(juce::File(dest.string()));
    if (!stream->openedOk()) {
        error = "nao consegui criar " + dest.filename().string();
        return false;
    }
    std::unique_ptr<juce::OutputStream> base = std::move(stream);
    auto writer = flac.createWriterFor(base,
        juce::AudioFormatWriterOptions()
            .withSampleRate(double(sampleRate))
            .withNumChannels(buffer.getNumChannels())
            .withBitsPerSample(24)
            .withQualityOptionIndex(8)); // como o protótipo (compression_level 8)
    if (!writer) {
        error = "encoder FLAC do JUCE recusou " + dest.filename().string();
        return false;
    }
    constexpr int kChunk = 65536;
    for (int pos = 0; pos < buffer.getNumSamples(); pos += kChunk) {
        if (shouldCancel && shouldCancel()) return false; // cancelado
        const int n = std::min(kChunk, buffer.getNumSamples() - pos);
        if (!writer->writeFromAudioSampleBuffer(buffer, pos, n)) {
            error = "falha escrevendo " + dest.filename().string();
            return false;
        }
    }
    writer.reset(); // fecha e grava o STREAMINFO final
    return true;
}

bool writeText(const fs::path& path, const std::string& text) {
    std::FILE* f = std::fopen(path.string().c_str(), "wb");
    if (!f) return false;
    const bool ok = std::fwrite(text.data(), 1, text.size(), f) == text.size();
    return std::fclose(f) == 0 && ok;
}

std::string padNum(int v, int width) {
    char buf[32];
    std::snprintf(buf, sizeof(buf), "%0*d", width, v);
    return buf;
}

} // namespace

ImportResult importSfz(const ImportPlan& plan, const ImportOptions& options,
                       const ProgressCallback& progress,
                       const CancelCallback& shouldCancel) {
    ImportResult result;
    auto fail = [&](const std::string& msg) {
        result.errors.push_back(msg);
        return result;
    };
    if (trim(options.name).empty()) return fail("nome do kit e obrigatorio");
    if (trim(options.license).empty())
        return fail("licenca declarada pelo usuario e obrigatoria");
    if (trim(options.attribution).empty())
        return fail("atribuicao declarada pelo usuario e obrigatoria");
    if (trim(options.outputDir).empty()) return fail("pasta de destino vazia");
    if (!plan.hasMappablePieces())
        return fail("nenhuma regiao mapeavel no SFZ (ver nao mapeadas/bloqueadas)");
    if (plan.targetSampleRate <= 0) return fail("plano sem sample rate alvo");

    const fs::path outDir = fs::path(options.outputDir);
    std::error_code ec;
    if (fs::exists(outDir, ec) &&
        !(fs::is_directory(outDir, ec) && fs::is_empty(outDir, ec)))
        return fail("pasta de destino ja existe e nao esta vazia: " + options.outputDir);
    const fs::path parent = outDir.has_parent_path() ? outDir.parent_path()
                                                     : fs::path(".");
    fs::create_directories(parent, ec);
    const fs::path tmpDir = parent / (outDir.filename().string() + ".tmp-importing-" +
        std::to_string(juce::Random::getSystemRandom().nextInt(1 << 30)));
    fs::create_directories(tmpDir / "audio", ec);
    if (ec) return fail("nao consegui criar pasta temporaria de importacao");
    auto cleanupTmp = [&] { fs::remove_all(tmpDir, ec); };
    auto cancelled = [&] { return shouldCancel && shouldCancel(); };

    const fs::path root = canonicalOrLexical(plan.rootDir);
    result.kitId = slugify(options.name);
    result.pieces = int(plan.pieces.size());
    result.articulations = plan.countArticulations();
    result.layers = plan.countLayers();
    result.takes = plan.countTakes();
    result.stems = plan.totalStems;

    // Converte take a take (stems alinhados por pad de silêncio).
    struct StemJson { const StemPlan* stem; std::string file; int channels;
                      std::int64_t frames; };
    std::map<const TakePlan*, std::vector<StemJson>> takeStems;
    int stemsDone = 0;
    for (const auto& piece : plan.pieces)
        for (const auto& art : piece.articulations)
            for (const auto& layer : art.layers) {
                int takeIdx = 0;
                for (const auto& take : layer.takes) {
                    ++takeIdx;
                    std::vector<juce::AudioBuffer<float>> buffers;
                    int stemIdx = 0;
                    for (const auto& stem : take.stems) {
                        ++stemIdx;
                        if (cancelled()) {
                            cleanupTmp();
                            result.cancelled = true;
                            return fail("importacao cancelada pelo usuario");
                        }
                        if (!isInside(root, canonicalOrLexical(stem.sourcePath))) {
                            cleanupTmp();
                            return fail("sample fora da pasta escolhida (bloqueado): " +
                                        stem.sample);
                        }
                        juce::AudioBuffer<float> buffer;
                        std::string error;
                        if (!convertStem(stem, plan.targetSampleRate, buffer, error)) {
                            cleanupTmp();
                            return fail(error);
                        }
                        buffers.push_back(std::move(buffer));
                        (void)stemIdx;
                    }
                    std::int64_t target = 0;
                    for (auto& b : buffers)
                        target = std::max<std::int64_t>(target, b.getNumSamples());
                    std::vector<StemJson> jsons;
                    stemIdx = 0;
                    for (const auto& stem : take.stems) {
                        ++stemIdx;
                        auto& buffer = buffers[std::size_t(stemIdx - 1)];
                        if (buffer.getNumSamples() < target) {
                            juce::AudioBuffer<float> padded(
                                buffer.getNumChannels(), int(target));
                            padded.clear();
                            padded.copyFrom(0, 0, buffer, 0, 0,
                                            buffer.getNumSamples());
                            if (buffer.getNumChannels() > 1)
                                padded.copyFrom(1, 0, buffer, 1, 0,
                                                buffer.getNumSamples());
                            buffer = std::move(padded);
                        }
                        const std::string fname =
                            piece.slot + "-" + art.id + "-v" +
                            padNum(layer.velMin, 3) + "-" + padNum(layer.velMax, 3) +
                            "-t" + padNum(takeIdx, 2) + "-" + stem.role + "-" +
                            std::to_string(stemIdx) + ".flac";
                        std::string error;
                        if (!writeFlac(tmpDir / "audio" / fname, buffer,
                                       plan.targetSampleRate, shouldCancel, error)) {
                            cleanupTmp();
                            if (cancelled()) {
                                result.cancelled = true;
                                return fail("importacao cancelada pelo usuario");
                            }
                            return fail(error);
                        }
                        jsons.push_back({&stem, "audio/" + fname,
                                         buffer.getNumChannels(), target});
                        ++stemsDone;
                        if (progress)
                            progress(0.95 * double(stemsDone) /
                                         std::max(1, plan.totalStems),
                                     "Convertendo " + stem.sample);
                    }
                    takeStems[&take] = std::move(jsons);
                }
            }
    if (cancelled()) {
        cleanupTmp();
        result.cancelled = true;
        return fail("importacao cancelada pelo usuario");
    }

    // kit.json (mesmo schema snake_case dos kits de fábrica/protótipo).
    std::string j;
    j += "{\n \"schema_version\": 1,\n";
    j += " \"id\": \"" + jsonEscape(result.kitId) + "\",\n";
    j += " \"name\": \"" + jsonEscape(options.name) + "\",\n";
    j += " \"mic_layout\": \"imported\",\n";
    j += " \"source\": {\n";
    j += "  \"name\": \"SFZ importado pelo usuario: " +
         jsonEscape(fs::path(plan.sfzPath).filename().string()) + "\",\n";
    j += "  \"url\": \"local\",\n";
    j += "  \"license_spdx\": \"" + jsonEscape(options.license) + "\",\n";
    j += "  \"attribution\": \"" + jsonEscape(options.attribution) + "\",\n";
    j += "  \"license_declared_by_user\": true,\n";
    j += "  \"license_verified\": false,\n";
    j += "  \"modifications\": \"Importado pelo OpenDrums: regioes SFZ convertidas "
         "para pack interno (FLAC), mapeamento GM, volume como gain_db, "
         "tune/pan/offset aplicados na conversao.\"\n },\n";
    j += " \"sample_rate\": " + std::to_string(plan.targetSampleRate) + ",\n";
    j += " \"slots\": [";
    bool first = true;
    for (const auto& p : plan.pieces) {
        j += first ? "\n" : ",\n"; first = false;
        j += "  {\"id\": \"" + p.slot + "\", \"family\": \"" + p.family +
             "\", \"strip\": " + std::to_string(p.strip) +
             ", \"choke_group\": " + std::to_string(p.chokeGroup) +
             ", \"piece_id\": \"" + p.slot + "\"}";
    }
    j += "\n ],\n \"pieces\": [";
    first = true;
    for (const auto& p : plan.pieces) {
        j += first ? "\n" : ",\n"; first = false;
        j += "  {\"id\": \"" + p.slot + "\", \"family\": \"" + p.family +
             "\", \"label\": \"" + jsonEscape(p.label) +
             "\", \"finish_id\": \"imported\", \"articulations\": [";
        bool firstArt = true;
        for (const auto& a : p.articulations) {
            j += firstArt ? "\n" : ",\n"; firstArt = false;
            j += "   {\"id\": \"" + a.id + "\"";
            if (a.openness) j += ", \"openness\": " + jsonNum(*a.openness);
            j += ", \"layers\": [";
            bool firstLayer = true;
            for (const auto& l : a.layers) {
                j += firstLayer ? "\n" : ",\n"; firstLayer = false;
                j += "    {\"vel_min\": " + std::to_string(l.velMin) +
                     ", \"vel_max\": " + std::to_string(l.velMax) + ", \"takes\": [";
                bool firstTake = true;
                for (const auto& t : l.takes) {
                    j += firstTake ? "\n" : ",\n"; firstTake = false;
                    j += "     {\"stems\": [";
                    bool firstStem = true;
                    for (const auto& s : takeStems[&t]) {
                        j += firstStem ? "\n" : ",\n"; firstStem = false;
                        j += "      {\"role\": \"" + s.stem->role +
                             "\", \"name\": \"" + s.stem->role +
                             "\", \"file\": \"" + s.file +
                             "\", \"channels\": " + std::to_string(s.channels) +
                             ", \"frames\": " + std::to_string(s.frames) +
                             ", \"gain_db\": " + jsonNum(s.stem->gainDb) +
                             ", \"source_files\": [\"" +
                             jsonEscape(s.stem->sample) + "\"]}";
                    }
                    j += "\n     ]}";
                }
                j += "\n    ]}";
            }
            j += "\n   ]}";
        }
        j += "\n  ]}";
    }
    j += "\n ],\n \"counts\": {\"pieces\": " + std::to_string(result.pieces) +
         ", \"articulations\": " + std::to_string(result.articulations) +
         ", \"layers\": " + std::to_string(result.layers) +
         ", \"takes\": " + std::to_string(result.takes) +
         ", \"stems\": " + std::to_string(result.stems) + "},\n";
    j += " \"import_report\": {\n";
    j += "  \"region_count\": " + std::to_string(plan.regionCount) + ",\n";
    j += "  \"unmapped\": [";
    first = true;
    for (const auto& u : plan.unmapped) {
        j += first ? "" : ", "; first = false;
        j += "{\"key\": " + (u.key ? std::to_string(*u.key) : std::string("null")) +
             ", \"sample\": \"" + jsonEscape(u.sample) +
             "\", \"lokey\": \"" + jsonEscape(u.lokey) +
             "\", \"hikey\": \"" + jsonEscape(u.hikey) + "\"}";
    }
    j += "],\n  \"blocked\": [";
    first = true;
    for (const auto& b : plan.blocked) {
        j += first ? "" : ", "; first = false;
        j += "{\"sample\": \"" + jsonEscape(b.sample) + "\", \"reason\": \"" +
             jsonEscape(b.reason) + "\"}";
    }
    auto stringList = [&](const char* name, const std::vector<std::string>& v,
                          bool last) {
        j += std::string("  \"") + name + "\": [";
        bool f = true;
        for (const auto& s : v) {
            j += f ? "" : ", "; f = false;
            j += "\"" + jsonEscape(s) + "\"";
        }
        j += last ? "]\n" : "],\n";
    };
    j += "],\n";
    stringList("warnings", plan.warnings, false);
    stringList("ignored_sound_changing_opcodes",
               plan.ignoredSoundChangingOpcodes, false);
    stringList("unknown_opcodes", plan.unknownOpcodes, true);
    j += " }\n}\n";

    if (!writeText(tmpDir / "kit.json", j) ||
        !writeText(tmpDir / "LICENSE.txt",
                   "Licença declarada pelo usuário na importação: " +
                   options.license +
                   "\nAtribuição declarada pelo usuário: " +
                   options.attribution + "\n"
                   "Declaração do usuário, não verificada pelo OpenDrums. "
                   "O OpenDrums não verifica nem redistribui este kit; o uso "
                   "é responsabilidade de quem importou.\n") ||
        !writeText(tmpDir / "NOTICE.txt", options.attribution + "\n")) {
        cleanupTmp();
        return fail("falha escrevendo metadados do pack");
    }
    if (progress) progress(0.97, "Gerando manifesto do pack");

    // manifest.sha256 (todos os arquivos menos ele mesmo).
    std::vector<std::string> relFiles;
    for (const auto& entry : fs::recursive_directory_iterator(tmpDir, ec))
        if (entry.is_regular_file(ec))
            relFiles.push_back(
                fs::relative(entry.path(), tmpDir, ec).generic_string());
    std::sort(relFiles.begin(), relFiles.end());
    std::string manifest;
    for (const auto& rel : relFiles) {
        std::string hash;
        if (!sha256File(tmpDir / rel, hash)) {
            cleanupTmp();
            return fail("falha calculando sha256 de " + rel);
        }
        manifest += hash + "  " + rel + "\n";
    }
    if (!writeText(tmpDir / "manifest.sha256", manifest)) {
        cleanupTmp();
        return fail("falha escrevendo manifest.sha256");
    }

    // Publica: rename atômico no mesmo filesystem.
    if (fs::exists(outDir, ec)) fs::remove(outDir, ec); // pasta vazia conferida acima
    fs::rename(tmpDir, outDir, ec);
    if (ec) {
        cleanupTmp();
        return fail("falha publicando o pack em " + options.outputDir);
    }
    result.ok = true;
    result.packDir = options.outputDir;
    if (progress) progress(1.0, "Kit importado");
    return result;
}

ImportResult importSfzFile(const std::string& sfzPath, const ImportOptions& options,
                           const ProgressCallback& progress,
                           const CancelCallback& shouldCancel) {
    ImportPlan plan;
    std::vector<std::string> errors;
    InspectOptions inspectOptions;
    inspectOptions.mapping = options.mapping;
    inspectOptions.rangeMapping = options.rangeMapping;
    if (!inspectSfz(sfzPath, inspectOptions, plan, errors)) {
        ImportResult r;
        r.errors = errors;
        return r;
    }
    if (progress) progress(0.0, "Analisando " +
                           fs::path(sfzPath).filename().string());
    return importSfz(plan, options, progress, shouldCancel);
}

// ------------------------------------------------------------------- job
SfzImportJob::~SfzImportJob() {
    cancel();
    join();
}
bool SfzImportJob::start(std::string sfzPath, ImportOptions options,
                         ProgressCallback progress,
                         std::function<void(const ImportResult&)> done) {
    if (running_.load()) return false;
    join();
    cancel_.store(false);
    progress_.store(0.0);
    {
        std::lock_guard<std::mutex> lock(stageMutex_);
        stage_ = "Analisando...";
    }
    running_.store(true);
    thread_ = std::thread([this, sfzPath = std::move(sfzPath),
                           options = std::move(options),
                           progress = std::move(progress),
                           done = std::move(done)] {
        auto result = importSfzFile(
            sfzPath, options,
            [this, &progress](double fraction, const std::string& stage) {
                progress_.store(fraction);
                {
                    std::lock_guard<std::mutex> lock(stageMutex_);
                    stage_ = stage;
                }
                if (progress) progress(fraction, stage);
            },
            [this] { return cancel_.load(); });
        running_.store(false);
        if (done) done(result);
    });
    return true;
}
std::string SfzImportJob::stage() const {
    std::lock_guard<std::mutex> lock(stageMutex_);
    return stage_;
}
void SfzImportJob::join() {
    if (thread_.joinable()) thread_.join();
}

// --------------------------------------------------------------- utilidades
juce::File importedKitsLibraryDir() {
    // Mesma convenção da interface (SfzImport.cpp): env p/ testes/standalone,
    // senão <dados do usuário>/OpenDrums/MeusKits.
    const auto env = juce::SystemStats::getEnvironmentVariable(
        "OPENDRUMS_IMPORTED_KITS_DIR", {});
    if (env.isNotEmpty()) return juce::File(env);
    return juce::File::getSpecialLocation(
               juce::File::userApplicationDataDirectory)
        .getChildFile("OpenDrums")
        .getChildFile("MeusKits");
}
juce::File freePackDirForName(const juce::File& libraryDir,
                              const std::string& kitName) {
    const std::string slug = slugify(kitName);
    auto candidate = libraryDir.getChildFile(slug);
    for (int n = 2; candidate.exists(); ++n)
        candidate = libraryDir.getChildFile(slug + "-" + std::to_string(n));
    return candidate;
}
std::string slugify(const std::string& text, const std::string& fallback) {
    std::string out;
    for (std::size_t i = 0; i < text.size();) {
        const unsigned char c = (unsigned char)text[i];
        std::uint32_t cp = c;
        int len = 1;
        if ((c & 0xE0) == 0xC0 && i + 1 < text.size()) {
            cp = ((c & 0x1F) << 6) | ((unsigned char)text[i + 1] & 0x3F);
            len = 2;
        } else if ((c & 0xF0) == 0xE0 && i + 2 < text.size()) {
            cp = ((c & 0x0F) << 12) | (((unsigned char)text[i + 1] & 0x3F) << 6) |
                 ((unsigned char)text[i + 2] & 0x3F);
            len = 3;
        } else if ((c & 0xF8) == 0xF0 && i + 3 < text.size()) {
            cp = 0x10000; len = 4;
        }
        i += std::size_t(len);
        char folded = 0;
        if (cp < 128) folded = char(std::tolower(int(cp)));
        else if ((cp >= 0xC0 && cp <= 0xC5) || (cp >= 0xE0 && cp <= 0xE5)) folded = 'a';
        else if (cp == 0xC7 || cp == 0xE7) folded = 'c';
        else if ((cp >= 0xC8 && cp <= 0xCB) || (cp >= 0xE8 && cp <= 0xEB)) folded = 'e';
        else if ((cp >= 0xCC && cp <= 0xCF) || (cp >= 0xEC && cp <= 0xEF)) folded = 'i';
        else if (cp == 0xD1 || cp == 0xF1) folded = 'n';
        else if ((cp >= 0xD2 && cp <= 0xD6) || (cp >= 0xF2 && cp <= 0xF6)) folded = 'o';
        else if ((cp >= 0xD9 && cp <= 0xDC) || (cp >= 0xF9 && cp <= 0xFC)) folded = 'u';
        if ((folded >= 'a' && folded <= 'z') || (folded >= '0' && folded <= '9'))
            out += folded;
        else if (!out.empty() && out.back() != '-')
            out += '-';
    }
    while (!out.empty() && out.back() == '-') out.pop_back();
    return out.empty() ? fallback : out;
}

namespace detail {
std::string sha256Hex(const void* data, std::size_t size) {
    Sha256 sha;
    sha.update(static_cast<const std::uint8_t*>(data), size);
    return hexDigest(sha.finish());
}
} // namespace detail

} // namespace odsfz
