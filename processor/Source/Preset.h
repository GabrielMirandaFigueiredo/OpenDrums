// OpenDrums — preset JSON versionado (fábrica e usuário, mesmo formato).
// MOTOR-NOVO.md §11: kit + peças por slot + mixer inteiro (APVTS) + sala
// + humanização. Valores desnormalizados (dB, Hz, bool) p/ leitura humana
// e migração: ID desconhecido é ignorado e reportado, parâmetro ausente
// mantém o valor corrente — preset da versão N abre na N+1.
#pragma once

#include "opendrums/json.hpp"

#include <juce_audio_processors/juce_audio_processors.h>

#include <map>
#include <string>
#include <vector>

namespace odproc {

inline constexpr int kPresetSchemaVersion = 1;

struct PresetData {
    std::string name = "Sem nome";
    std::string kitId;                 // id do pack (conferência)
    std::string kitPath;               // diretório do pack (carga; pode não existir noutra máquina)
    std::string kitName;               // nome legível (aviso de kit ausente)
    std::string kitHash;               // hash do pack importado (ImportedKit.h); "" = sem hash
    bool kitImported = false;          // kit importado pelo usuário (SFZ): ausente => aviso + fallback
    std::map<std::string, std::string> slotPieces; // slotId -> pieceId
    std::map<std::string, double> params;          // paramId -> valor real
};

namespace presetdetail {
inline std::string jsonEscape(const std::string& s) {
    std::string out;
    for (char c : s) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (static_cast<unsigned char>(c) < 0x20) {
                    char buf[8];
                    std::snprintf(buf, sizeof(buf), "\\u%04x", c);
                    out += buf;
                } else out += c;
        }
    }
    return out;
}
inline double paramRealValue(juce::RangedAudioParameter* p) {
    if (auto* f = dynamic_cast<juce::AudioParameterFloat*>(p)) return f->get();
    if (auto* b = dynamic_cast<juce::AudioParameterBool*>(p)) return b->get() ? 1.0 : 0.0;
    if (auto* i = dynamic_cast<juce::AudioParameterInt*>(p)) return i->get();
    if (auto* c = dynamic_cast<juce::AudioParameterChoice*>(p)) return c->getIndex();
    return p->convertFrom0to1(p->getValue());
}
inline void setParamRealValue(juce::RangedAudioParameter* p, double value) {
    p->setValueNotifyingHost(p->convertTo0to1(static_cast<float>(value)));
}
} // namespace presetdetail

// Captura o estado corrente do APVTS + kit p/ PresetData.
inline PresetData capturePreset(juce::AudioProcessorValueTreeState& apvts,
                                const std::string& name,
                                const std::string& kitId, const std::string& kitPath,
                                const std::map<std::string, std::string>& slotPieces,
                                const std::string& kitName = "",
                                const std::string& kitHash = "",
                                bool kitImported = false) {
    PresetData d;
    d.name = name; d.kitId = kitId; d.kitPath = kitPath; d.slotPieces = slotPieces;
    d.kitName = kitName; d.kitHash = kitHash; d.kitImported = kitImported;
    for (auto* p : apvts.processor.getParameters())
        if (auto* rp = dynamic_cast<juce::RangedAudioParameter*>(p))
            d.params[rp->paramID.toStdString()] = presetdetail::paramRealValue(rp);
    return d;
}

inline std::string presetToJson(const PresetData& d) {
    using namespace presetdetail;
    std::string out = "{\n";
    out += "  \"schemaVersion\": " + std::to_string(kPresetSchemaVersion) + ",\n";
    out += "  \"name\": \"" + jsonEscape(d.name) + "\",\n";
    out += "  \"kit\": {\"id\": \"" + jsonEscape(d.kitId) + "\", \"path\": \"" +
           jsonEscape(d.kitPath) + "\"";
    if (!d.kitName.empty()) out += ", \"name\": \"" + jsonEscape(d.kitName) + "\"";
    if (!d.kitHash.empty()) out += ", \"hash\": \"" + jsonEscape(d.kitHash) + "\"";
    if (d.kitImported) out += ", \"imported\": true";
    out += "},\n";
    out += "  \"slotPieces\": {";
    bool first = true;
    for (const auto& [slot, piece] : d.slotPieces) {
        out += first ? "" : ",";
        first = false;
        out += "\n    \"" + jsonEscape(slot) + "\": \"" + jsonEscape(piece) + "\"";
    }
    out += d.slotPieces.empty() ? "},\n" : "\n  },\n";
    out += "  \"params\": {";
    first = true;
    char num[64];
    for (const auto& [id, value] : d.params) {
        out += first ? "" : ",";
        first = false;
        std::snprintf(num, sizeof(num), "%.6g", value);
        out += "\n    \"" + jsonEscape(id) + "\": " + num;
    }
    out += "\n  }\n}\n";
    return out;
}

inline bool presetFromJson(const std::string& text, PresetData& out, std::string& error) {
    od2::Json root;
    if (!od2::parseJson(text, root, error)) return false;
    const int schema = int(root.getNumber("schemaVersion", -1));
    if (schema < 1 || schema > kPresetSchemaVersion) {
        error = "schemaVersion de preset nao suportada: " + std::to_string(schema);
        return false;
    }
    out = PresetData{};
    out.name = root.getString("name", "Sem nome");
    if (const od2::Json* kit = root.find("kit")) {
        out.kitId = kit->getString("id");
        out.kitPath = kit->getString("path");
        out.kitName = kit->getString("name");
        out.kitHash = kit->getString("hash");
        out.kitImported = kit->getBool("imported", false);
    }
    if (const od2::Json* sp = root.find("slotPieces");
        sp && sp->type == od2::Json::Type::Object)
        for (const auto& [slot, piece] : sp->object)
            if (piece.type == od2::Json::Type::String) out.slotPieces[slot] = piece.str;
    if (const od2::Json* params = root.find("params");
        params && params->type == od2::Json::Type::Object)
        for (const auto& [id, value] : params->object)
            if (value.type == od2::Json::Type::Number) out.params[id] = value.number;
    return true;
}

// Aplica os parâmetros no APVTS. Retorna IDs ignorados (desconhecidos).
inline std::vector<std::string> applyPresetParams(
        juce::AudioProcessorValueTreeState& apvts, const PresetData& d) {
    std::vector<std::string> ignored;
    for (const auto& [id, value] : d.params) {
        if (auto* p = apvts.getParameter(id))
            presetdetail::setParamRealValue(p, value);
        else
            ignored.push_back(id);
    }
    return ignored;
}

} // namespace odproc
