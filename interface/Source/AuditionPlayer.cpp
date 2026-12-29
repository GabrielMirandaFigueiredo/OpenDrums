#include "AuditionPlayer.h"

namespace od
{
AuditionPlayer::AuditionPlayer()
{
    formats.registerBasicFormats();   // inclui FLAC
    player.setSource(&mixer);
}

AuditionPlayer::~AuditionPlayer()
{
    deviceManager.removeAudioCallback(&player);
    player.setSource(nullptr);
    for (auto& v : voices) mixer.removeInputSource(&v->transport);
}

bool AuditionPlayer::ensureDevice(juce::String& error)
{
    if (ready) return true;
    error = deviceManager.initialiseWithDefaultDevices(0, 2);
    if (error.isNotEmpty()) return false;
    deviceManager.addAudioCallback(&player);
    ready = true;
    return true;
}

juce::String AuditionPlayer::play(const juce::File& file, float gain)
{
    if (! enabled) return "audio desligado neste modo";
    if (! file.existsAsFile())
        return "sample nao encontrado: " + file.getFileName();
    juce::String error;
    if (! ensureDevice(error))
        return "sem dispositivo de audio (" + error + ")";
    std::unique_ptr<juce::AudioFormatReader> reader(formats.createReaderFor(file));
    if (reader == nullptr) return "nao leu o sample: " + file.getFileName();
    auto voice = std::make_unique<Voice>();
    voice->reader = std::make_unique<juce::AudioFormatReaderSource>(reader.release(), true);
    voice->transport.setSource(voice->reader.get(), 0, nullptr,
                               voice->reader->getAudioFormatReader()->sampleRate);
    voice->transport.setGain(juce::jlimit(0.0f, 1.0f, gain));
    mixer.addInputSource(&voice->transport, false);
    voice->transport.start();
    voices.push_back(std::move(voice));
    // Limpa vozes terminadas (clique repetido nao acumula sem limite).
    for (auto it = voices.begin(); it != voices.end();)
    {
        if (! (*it)->transport.isPlaying() && voices.size() > 8)
        {
            mixer.removeInputSource(&(*it)->transport);
            it = voices.erase(it);
        }
        else ++it;
    }
    return "tocando " + file.getFileName();
}
} // namespace od
