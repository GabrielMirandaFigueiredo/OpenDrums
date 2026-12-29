#pragma once

// Parser JSON minimo (sem dependencias) p/ a resposta da API do GitHub
// no check for updates do OpenDrums (copia do Mr. M, namespace od::). Suporta objeto, array,
// string (escapes + \uXXXX com pares surrogate), numero, true/false/null.
// Entrada invalida -> parse() devolve false, sem excecao e sem crash
// (profundidade limitada). Nao e um parser JSON geral de producao: e o
// suficiente, e testado, p/ os dois formatos que o plugin consome.

#include <cctype>
#include <cmath>
#include <cstdint>
#include <map>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace od::json {

struct Value {
    enum class Type { Null, Bool, Number, String, Array, Object };
    Type type = Type::Null;
    bool boolean = false;
    double number = 0.0;
    std::string str;
    std::vector<Value> array;
    std::map<std::string, Value> object;

    bool isObject() const { return type == Type::Object; }
    bool isArray() const { return type == Type::Array; }
    bool isString() const { return type == Type::String; }
    bool isNumber() const { return type == Type::Number; }
    bool isBool() const { return type == Type::Bool; }

    const Value* find(const std::string& key) const {
        if (type != Type::Object) return nullptr;
        auto it = object.find(key);
        return it == object.end() ? nullptr : &it->second;
    }
    std::string getString(const std::string& key,
                          const std::string& fallback = {}) const {
        const Value* v = find(key);
        return (v != nullptr && v->isString()) ? v->str : fallback;
    }
    double getNumber(const std::string& key, double fallback = 0.0) const {
        const Value* v = find(key);
        return (v != nullptr && v->isNumber()) ? v->number : fallback;
    }
};

namespace detail {

inline void appendUtf8(std::string& out, uint32_t cp) {
    if (cp < 0x80) {
        out += (char)cp;
    } else if (cp < 0x800) {
        out += (char)(0xC0 | (cp >> 6));
        out += (char)(0x80 | (cp & 0x3F));
    } else if (cp < 0x10000) {
        out += (char)(0xE0 | (cp >> 12));
        out += (char)(0x80 | ((cp >> 6) & 0x3F));
        out += (char)(0x80 | (cp & 0x3F));
    } else {
        out += (char)(0xF0 | (cp >> 18));
        out += (char)(0x80 | ((cp >> 12) & 0x3F));
        out += (char)(0x80 | ((cp >> 6) & 0x3F));
        out += (char)(0x80 | (cp & 0x3F));
    }
}

struct Parser {
    const char* p;
    const char* end;
    static constexpr int kMaxDepth = 64;

    void skipWs() {
        while (p < end && (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r')) ++p;
    }
    bool consume(char c) {
        skipWs();
        if (p < end && *p == c) { ++p; return true; }
        return false;
    }
    bool literal(const char* lit) {
        skipWs();
        size_t n = std::string(lit).size();
        if ((size_t)(end - p) >= n && std::string(p, p + n) == lit) {
            p += n;
            return true;
        }
        return false;
    }
    bool hex4(uint32_t& out) {
        if (end - p < 4) return false;
        out = 0;
        for (int i = 0; i < 4; ++i) {
            char c = *p++;
            out <<= 4;
            if (c >= '0' && c <= '9') out += (uint32_t)(c - '0');
            else if (c >= 'a' && c <= 'f') out += (uint32_t)(c - 'a' + 10);
            else if (c >= 'A' && c <= 'F') out += (uint32_t)(c - 'A' + 10);
            else return false;
        }
        return true;
    }
    bool parseString(std::string& out) {
        skipWs();
        if (p >= end || *p != '"') return false;
        ++p;
        out.clear();
        while (p < end) {
            unsigned char c = (unsigned char)*p++;
            if (c == '"') return true;
            if (c < 0x20) return false;  // controle cru nao e JSON valido
            if (c != '\\') { out += (char)c; continue; }
            if (p >= end) return false;
            char e = *p++;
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
                    uint32_t cp = 0;
                    if (!hex4(cp)) return false;
                    if (cp >= 0xD800 && cp <= 0xDBFF) {  // surrogate alto
                        const char* save = p;
                        uint32_t lo = 0;
                        if (end - p >= 6 && p[0] == '\\' && p[1] == 'u') {
                            p += 2;
                            if (hex4(lo) && lo >= 0xDC00 && lo <= 0xDFFF)
                                cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00);
                            else { p = save; cp = 0xFFFD; }
                        } else {
                            cp = 0xFFFD;
                        }
                    } else if (cp >= 0xDC00 && cp <= 0xDFFF) {
                        cp = 0xFFFD;  // surrogate baixo solto
                    }
                    appendUtf8(out, cp);
                    break;
                }
                default: return false;
            }
        }
        return false;  // string nao terminada
    }
    bool parseNumber(Value& out) {
        skipWs();
        const char* start = p;
        if (p < end && *p == '-') ++p;
        if (p >= end || !std::isdigit((unsigned char)*p)) return false;
        if (*p == '0') ++p;
        else while (p < end && std::isdigit((unsigned char)*p)) ++p;
        if (p < end && *p == '.') {
            ++p;
            if (p >= end || !std::isdigit((unsigned char)*p)) return false;
            while (p < end && std::isdigit((unsigned char)*p)) ++p;
        }
        if (p < end && (*p == 'e' || *p == 'E')) {
            ++p;
            if (p < end && (*p == '+' || *p == '-')) ++p;
            if (p >= end || !std::isdigit((unsigned char)*p)) return false;
            while (p < end && std::isdigit((unsigned char)*p)) ++p;
        }
        try {
            out.number = std::stod(std::string(start, p));
        } catch (...) {
            return false;
        }
        if (!std::isfinite(out.number)) return false;
        out.type = Value::Type::Number;
        return true;
    }
    bool parseValue(Value& out, int depth) {
        if (depth > kMaxDepth) return false;
        skipWs();
        if (p >= end) return false;
        switch (*p) {
            case '{': {
                ++p;
                out.type = Value::Type::Object;
                if (consume('}')) return true;
                while (true) {
                    std::string key;
                    if (!parseString(key)) return false;
                    if (!consume(':')) return false;
                    Value v;
                    if (!parseValue(v, depth + 1)) return false;
                    out.object[std::move(key)] = std::move(v);
                    if (consume(',')) continue;
                    return consume('}');
                }
            }
            case '[': {
                ++p;
                out.type = Value::Type::Array;
                if (consume(']')) return true;
                while (true) {
                    Value v;
                    if (!parseValue(v, depth + 1)) return false;
                    out.array.push_back(std::move(v));
                    if (consume(',')) continue;
                    return consume(']');
                }
            }
            case '"':
                out.type = Value::Type::String;
                return parseString(out.str);
            case 't':
                if (!literal("true")) return false;
                out.type = Value::Type::Bool; out.boolean = true; return true;
            case 'f':
                if (!literal("false")) return false;
                out.type = Value::Type::Bool; out.boolean = false; return true;
            case 'n':
                if (!literal("null")) return false;
                out.type = Value::Type::Null; return true;
            default:
                return parseNumber(out);
        }
    }
};

}  // namespace detail

inline bool parse(const std::string& text, Value& out) {
    detail::Parser parser{text.data(), text.data() + text.size()};
    if (!parser.parseValue(out, 0)) return false;
    parser.skipWs();
    return parser.p == parser.end;  // lixo depois do valor = invalido
}

// Escapa uma string p/ escrita JSON (UTF-8 passa direto).
inline std::string escape(const std::string& s) {
    std::string out = "\"";
    for (unsigned char c : s) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (c < 0x20) {
                    const char* hex = "0123456789abcdef";
                    out += "\\u00";
                    out += hex[c >> 4];
                    out += hex[c & 0xF];
                } else {
                    out += (char)c;
                }
        }
    }
    out += '"';
    return out;
}

}  // namespace od::json
