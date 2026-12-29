#pragma once
#include <juce_audio_devices/juce_audio_devices.h>
#include <juce_audio_formats/juce_audio_formats.h>

// Audição do standalone: toca o stem overhead (estéreo) do pack Studio
// convertido, por slot+zona. No plugin, o mesmo clique vai para o
// processor (triggerAudition + articulação — ver RELATORIO-KIT-REAL.md).
// Dispositivo de áudio só abre no primeiro clique (screenshot/headless
// não abre device); falha vira status nomeado, nunca silêncio fingido.
namespace od
{
class AuditionPlayer
{
public:
    AuditionPlayer();
    ~AuditionPlayer();
    // Retorna status p/ a UI ("tocando …" ou o motivo de não tocar).
    juce::String play(const juce::File& file, float gain);
    bool deviceReady() const { return ready; }
    void setEnabled(bool e) { enabled = e; }

private:
    struct Voice
    {
        juce::AudioTransportSource transport;
        std::unique_ptr<juce::AudioFormatReaderSource> reader;
    };
    bool ensureDevice(juce::String& error);
    juce::AudioFormatManager formats;
    juce::MixerAudioSource mixer;
    juce::AudioSourcePlayer player;
    juce::AudioDeviceManager deviceManager;
    std::vector<std::unique_ptr<Voice>> voices;
    bool ready = false, enabled = true;
};
} // namespace od
