// OpenDrums — identidade e resolução de kit importado (SFZ) p/ preset/estado.
//
// Decisão Gabriel 28/12/2026 (IMPORTAR-SFZ.md): preset que usa kit importado
// guarda id + hash do pack; em máquina sem o kit, abre com aviso
// "kit importado ausente" e cai para o Studio Kit — nunca quebra o projeto.
//
// Hash do pack = SHA-256 do manifest.sha256 (o importador sempre o escreve;
// ele lista o SHA-256 de cada arquivo do pack). Sem manifesto, o hash é
// calculado sobre o conteúdo no mesmo formato de linhas
// "<sha256>  <caminho-relativo>\n" ordenadas — ou seja, pack íntegro tem o
// mesmo hash com ou sem o arquivo de manifesto. Limite honesto: trocar um
// sample sem regenerar o manifesto não muda o hash (verificação arquivo a
// arquivo é trabalho do importador/validador, não de abrir preset).
//
// Sem JUCE de propósito: resolução é testável isolada e roda na thread de
// mensagem (lê só kit.json + manifesto, nunca decodifica áudio).
#pragma once

#include "opendrums/json.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

namespace odproc {

// ---------- SHA-256 (implementação própria, FIPS 180-4) ----------
inline std::string sha256Hex(const void* data, std::size_t len) {
    static constexpr std::uint32_t k[64] = {
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
    std::uint32_t h[8] = {0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
                          0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    const auto* bytes = static_cast<const std::uint8_t*>(data);
    std::vector<std::uint8_t> msg;
    if (len) msg.assign(bytes, bytes + len);
    const std::uint64_t bitLen = std::uint64_t(len) * 8;
    msg.push_back(0x80);
    while (msg.size() % 64 != 56) msg.push_back(0);
    for (int i = 7; i >= 0; --i) msg.push_back(std::uint8_t(bitLen >> (8 * i)));
    auto rotr = [](std::uint32_t x, int n) { return (x >> n) | (x << (32 - n)); };
    for (std::size_t off = 0; off < msg.size(); off += 64) {
        std::uint32_t w[64];
        for (int i = 0; i < 16; ++i)
            w[i] = (std::uint32_t(msg[off + 4*i]) << 24) | (std::uint32_t(msg[off + 4*i + 1]) << 16) |
                   (std::uint32_t(msg[off + 4*i + 2]) << 8) | std::uint32_t(msg[off + 4*i + 3]);
        for (int i = 16; i < 64; ++i) {
            const std::uint32_t s0 = rotr(w[i-15], 7) ^ rotr(w[i-15], 18) ^ (w[i-15] >> 3);
            const std::uint32_t s1 = rotr(w[i-2], 17) ^ rotr(w[i-2], 19) ^ (w[i-2] >> 10);
            w[i] = w[i-16] + s0 + w[i-7] + s1;
        }
        std::uint32_t a=h[0],b=h[1],c=h[2],d=h[3],e=h[4],f=h[5],g=h[6],hh=h[7];
        for (int i = 0; i < 64; ++i) {
            const std::uint32_t S1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25);
            const std::uint32_t ch = (e & f) ^ (~e & g);
            const std::uint32_t t1 = hh + S1 + ch + k[i] + w[i];
            const std::uint32_t S0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22);
            const std::uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
            const std::uint32_t t2 = S0 + maj;
            hh=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
        }
        h[0]+=a; h[1]+=b; h[2]+=c; h[3]+=d; h[4]+=e; h[5]+=f; h[6]+=g; h[7]+=hh;
    }
    static constexpr char hex[] = "0123456789abcdef";
    std::string out;
    out.reserve(64);
    for (std::uint32_t v : h)
        for (int i = 7; i >= 0; --i) out += hex[(v >> (4 * i)) & 0xf];
    return out;
}
inline std::string sha256Hex(const std::string& s) { return sha256Hex(s.data(), s.size()); }
inline std::string sha256Hex(const std::vector<std::uint8_t>& v) {
    return sha256Hex(v.data(), v.size());
}

namespace importeddetail {
inline bool readBytes(const std::filesystem::path& p, std::vector<std::uint8_t>& out) {
    std::ifstream f(p, std::ios::binary);
    if (!f) return false;
    f.seekg(0, std::ios::end);
    const std::streamoff n = f.tellg();
    if (n < 0) return false;
    f.seekg(0);
    out.resize(std::size_t(n));
    return n == 0 || bool(f.read(reinterpret_cast<char*>(out.data()), n));
}
} // namespace importeddetail

// Hash do pack (ver cabeçalho). "" se o diretório não existe/está vazio.
inline std::string computePackHash(const std::string& packDir) {
    namespace fs = std::filesystem;
    std::error_code ec;
    const fs::path dir(packDir);
    if (!fs::is_directory(dir, ec)) return {};
    std::vector<std::uint8_t> manifest;
    if (importeddetail::readBytes(dir / "manifest.sha256", manifest) && !manifest.empty())
        return sha256Hex(manifest);
    // Sem manifesto: mesmo formato de linhas, sobre o conteúdo.
    std::vector<std::string> rels;
    for (auto it = fs::recursive_directory_iterator(dir, ec);
         !ec && it != fs::recursive_directory_iterator(); it.increment(ec)) {
        if (!it->is_regular_file(ec)) continue;
        if (it->path().filename() == "manifest.sha256") continue;
        rels.push_back(fs::relative(it->path(), dir, ec).generic_string());
    }
    if (rels.empty()) return {};
    std::sort(rels.begin(), rels.end());
    std::string lines;
    for (const auto& rel : rels) {
        std::vector<std::uint8_t> bytes;
        if (!importeddetail::readBytes(dir / fs::path(rel), bytes)) return {};
        lines += sha256Hex(bytes) + "  " + rel + "\n";
    }
    return sha256Hex(lines);
}

struct PackIdentity {
    bool valid = false;     // kit.json legível com id
    std::string id;
    std::string name;
    std::string hash;       // computePackHash; "" se não deu p/ calcular
    bool imported = false;  // mic_layout == "imported" no kit.json
};

// Lê só kit.json + manifesto (barato; não decodifica áudio).
inline PackIdentity readPackIdentity(const std::string& packDir) {
    PackIdentity id;
    if (packDir.empty()) return id;
    std::vector<std::uint8_t> bytes;
    if (!importeddetail::readBytes(std::filesystem::path(packDir) / "kit.json", bytes))
        return id;
    od2::Json root;
    std::string err;
    if (!od2::parseJson(std::string(bytes.begin(), bytes.end()), root, err)) return id;
    id.id = root.getString("id");
    id.name = root.getString("name", id.id);
    std::string layout = root.getString("mic_layout");
    if (layout.empty()) layout = root.getString("micLayout");
    id.imported = layout == "imported";
    id.valid = !id.id.empty();
    if (id.valid) id.hash = computePackHash(packDir);
    return id;
}

// Referência a um kit como guardada no preset/estado da DAW.
struct KitReference {
    std::string id;
    std::string name;   // p/ aviso legível quando o kit não está na máquina
    std::string path;   // onde estava quando o preset foi salvo (pode não existir aqui)
    std::string hash;   // hash do pack importado; "" = preset antigo/sem hash
    bool imported = false;
    bool empty() const { return id.empty() && path.empty(); }
};

enum class KitResolveStatus { Found, Missing, HashMismatch };

struct KitResolution {
    KitResolveStatus status = KitResolveStatus::Missing;
    std::string resolvedPath;   // válido se Found (ou o divergente, se HashMismatch)
    PackIdentity found;         // identidade do candidato encontrado/divergente
};

// Procura o kit da referência: caminho salvo, depois biblioteca do usuário
// (<lib>/<nome-da-pasta> e varredura dos packs de <lib> por id+hash — o
// caminho absoluto de outra máquina não vale, id+hash valem).
// Casa = id igual e (hash da referência vazio ou igual). Id igual com hash
// diferente NÃO é carregado em silêncio: continua procurando outra cópia e,
// se nenhuma casa, devolve HashMismatch p/ o chamador avisar + fallback.
inline KitResolution resolveKitReference(const KitReference& ref,
                                         const std::vector<std::string>& libraryDirs) {
    namespace fs = std::filesystem;
    KitResolution result;
    std::vector<std::string> candidates;
    auto addCandidate = [&](const fs::path& p) {
        if (p.empty()) return;
        const std::string s = p.lexically_normal().string();
        if (std::find(candidates.begin(), candidates.end(), s) == candidates.end())
            candidates.push_back(s);
    };
    if (!ref.path.empty()) addCandidate(fs::path(ref.path));
    std::error_code ec;
    for (const auto& lib : libraryDirs) {
        if (lib.empty()) continue;
        addCandidate(fs::path(lib)); // a própria biblioteca pode ser um pack
        if (!ref.path.empty())
            addCandidate(fs::path(lib) / fs::path(ref.path).filename());
        std::vector<fs::path> subdirs;
        for (auto it = fs::directory_iterator(lib, ec);
             !ec && it != fs::directory_iterator(); it.increment(ec))
            if (it->is_directory(ec)) subdirs.push_back(it->path());
        std::sort(subdirs.begin(), subdirs.end());
        for (const auto& sub : subdirs) addCandidate(sub);
    }
    for (const auto& cand : candidates) {
        const PackIdentity ident = readPackIdentity(cand);
        if (!ident.valid) continue;
        if (!ref.id.empty() && ident.id != ref.id) continue;
        if (ref.hash.empty() || ident.hash == ref.hash) {
            result.status = KitResolveStatus::Found;
            result.resolvedPath = cand;
            result.found = ident;
            return result;
        }
        if (result.status != KitResolveStatus::HashMismatch) {
            result.status = KitResolveStatus::HashMismatch;
            result.resolvedPath = cand;
            result.found = ident;
        }
    }
    return result;
}

} // namespace odproc
