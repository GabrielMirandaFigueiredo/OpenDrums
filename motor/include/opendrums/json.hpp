// OpenDrums — motor novo: parser JSON mínimo p/ kit.json/presets.
// Thread de carga apenas (aloca); o render nunca toca nisto. Sem dependências.
#pragma once

#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <map>
#include <memory>
#include <string>
#include <vector>

namespace od2 {

struct Json {
    enum class Type { Null, Bool, Number, String, Array, Object };
    Type type = Type::Null;
    bool boolean = false;
    double number = 0.0;
    std::string str;
    std::vector<Json> array;
    std::map<std::string, Json> object;

    bool isNull() const { return type == Type::Null; }
    const Json* find(const std::string& key) const {
        if (type != Type::Object) return nullptr;
        auto it = object.find(key);
        return it == object.end() ? nullptr : &it->second;
    }
    std::string getString(const std::string& key, const std::string& fallback = "") const {
        const Json* j = find(key);
        return (j && j->type == Type::String) ? j->str : fallback;
    }
    double getNumber(const std::string& key, double fallback = 0.0) const {
        const Json* j = find(key);
        return (j && j->type == Type::Number) ? j->number : fallback;
    }
    bool getBool(const std::string& key, bool fallback = false) const {
        const Json* j = find(key);
        return (j && j->type == Type::Bool) ? j->boolean : fallback;
    }
    const std::vector<Json>* getArray(const std::string& key) const {
        const Json* j = find(key);
        return (j && j->type == Type::Array) ? &j->array : nullptr;
    }
};

class JsonParser {
public:
    // Retorna false e preenche error (com posição) em JSON inválido.
    bool parse(const std::string& text, Json& out, std::string& error) {
        s_ = &text; pos_ = 0; depth_ = 0;
        skipWs();
        if (!parseValue(out)) { error = err_; return false; }
        skipWs();
        if (pos_ != text.size()) { error = "lixo apos o valor JSON em " + std::to_string(pos_); return false; }
        return true;
    }
private:
    const std::string* s_ = nullptr;
    std::size_t pos_ = 0;
    int depth_ = 0;
    std::string err_;
    bool fail(const char* msg) { err_ = std::string(msg) + " em " + std::to_string(pos_); return false; }
    char peek() const { return pos_ < s_->size() ? (*s_)[pos_] : '\0'; }
    void skipWs() { while (pos_ < s_->size() && std::isspace((unsigned char)(*s_)[pos_])) ++pos_; }
    bool consume(char c) { if (peek() == c) { ++pos_; return true; } return false; }
    bool literal(const char* lit) {
        const std::size_t n = std::char_traits<char>::length(lit);
        if (s_->compare(pos_, n, lit) == 0) { pos_ += n; return true; }
        return false;
    }
    bool parseValue(Json& out) {
        if (++depth_ > 200) return fail("profundidade excessiva");
        bool ok = false;
        const char c = peek();
        if (c == '{') ok = parseObject(out);
        else if (c == '[') ok = parseArray(out);
        else if (c == '"') { out.type = Json::Type::String; ok = parseString(out.str); }
        else if (literal("true")) { out.type = Json::Type::Bool; out.boolean = true; ok = true; }
        else if (literal("false")) { out.type = Json::Type::Bool; out.boolean = false; ok = true; }
        else if (literal("null")) { out.type = Json::Type::Null; ok = true; }
        else ok = parseNumber(out);
        --depth_;
        return ok;
    }
    bool parseObject(Json& out) {
        out.type = Json::Type::Object; ++pos_; skipWs();
        if (consume('}')) return true;
        while (true) {
            skipWs();
            std::string key;
            if (peek() != '"' || !parseString(key)) return fail("chave de objeto esperada");
            skipWs();
            if (!consume(':')) return fail("':' esperado");
            skipWs();
            Json val;
            if (!parseValue(val)) return false;
            out.object[std::move(key)] = std::move(val);
            skipWs();
            if (consume('}')) return true;
            if (!consume(',')) return fail("',' ou '}' esperado");
        }
    }
    bool parseArray(Json& out) {
        out.type = Json::Type::Array; ++pos_; skipWs();
        if (consume(']')) return true;
        while (true) {
            skipWs();
            Json val;
            if (!parseValue(val)) return false;
            out.array.push_back(std::move(val));
            skipWs();
            if (consume(']')) return true;
            if (!consume(',')) return fail("',' ou ']' esperado");
        }
    }
    bool hex4(std::uint32_t& cp) {
        if (pos_ + 4 > s_->size()) return fail("\\u truncado");
        cp = 0;
        for (int i = 0; i < 4; ++i) {
            const char c = (*s_)[pos_++];
            cp <<= 4;
            if (c >= '0' && c <= '9') cp += std::uint32_t(c - '0');
            else if (c >= 'a' && c <= 'f') cp += std::uint32_t(c - 'a' + 10);
            else if (c >= 'A' && c <= 'F') cp += std::uint32_t(c - 'A' + 10);
            else return fail("hex invalido em \\u");
        }
        return true;
    }
    static void appendUtf8(std::string& out, std::uint32_t cp) {
        if (cp < 0x80) out += char(cp);
        else if (cp < 0x800) {
            out += char(0xC0 | (cp >> 6)); out += char(0x80 | (cp & 0x3F));
        } else if (cp < 0x10000) {
            out += char(0xE0 | (cp >> 12)); out += char(0x80 | ((cp >> 6) & 0x3F));
            out += char(0x80 | (cp & 0x3F));
        } else {
            out += char(0xF0 | (cp >> 18)); out += char(0x80 | ((cp >> 12) & 0x3F));
            out += char(0x80 | ((cp >> 6) & 0x3F)); out += char(0x80 | (cp & 0x3F));
        }
    }
    bool parseString(std::string& out) {
        if (!consume('"')) return fail("string esperada");
        out.clear();
        while (true) {
            if (pos_ >= s_->size()) return fail("string nao terminada");
            const char c = (*s_)[pos_++];
            if (c == '"') return true;
            if ((unsigned char)c < 0x20) return fail("controle cru em string");
            if (c != '\\') { out += c; continue; }
            if (pos_ >= s_->size()) return fail("escape truncado");
            const char e = (*s_)[pos_++];
            switch (e) {
                case '"': out += '"'; break;
                case '\\': out += '\\'; break;
                case '/': out += '/'; break;
                case 'b': out += '\b'; break;
                case 'f': out += '\f'; break;
                case 'n': out += '\n'; break;
                case 'r': out += '\r'; break;
                case 't': out += '\t'; break;
                case 'u': {
                    std::uint32_t cp = 0;
                    if (!hex4(cp)) return false;
                    if (cp >= 0xD800 && cp <= 0xDBFF && pos_ + 1 < s_->size() &&
                        (*s_)[pos_] == '\\' && (*s_)[pos_ + 1] == 'u') {
                        pos_ += 2;
                        std::uint32_t lo = 0;
                        if (!hex4(lo)) return false;
                        if (lo >= 0xDC00 && lo <= 0xDFFF)
                            cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00);
                    }
                    appendUtf8(out, cp);
                    break;
                }
                default: return fail("escape invalido");
            }
        }
    }
    bool parseNumber(Json& out) {
        const std::size_t start = pos_;
        if (peek() == '-') ++pos_;
        if (peek() == '0') ++pos_;
        else if (std::isdigit((unsigned char)peek()))
            while (std::isdigit((unsigned char)peek())) ++pos_;
        else return fail("valor invalido");
        if (peek() == '.') {
            ++pos_;
            if (!std::isdigit((unsigned char)peek())) return fail("fracao invalida");
            while (std::isdigit((unsigned char)peek())) ++pos_;
        }
        if (peek() == 'e' || peek() == 'E') {
            ++pos_;
            if (peek() == '+' || peek() == '-') ++pos_;
            if (!std::isdigit((unsigned char)peek())) return fail("expoente invalido");
            while (std::isdigit((unsigned char)peek())) ++pos_;
        }
        out.type = Json::Type::Number;
        out.number = std::strtod(s_->substr(start, pos_ - start).c_str(), nullptr);
        return std::isfinite(out.number) || fail("numero nao finito");
    }
};

inline bool parseJson(const std::string& text, Json& out, std::string& error) {
    JsonParser p;
    return p.parse(text, out, error);
}

} // namespace od2
