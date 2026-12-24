// Sound.h - the game's sound (docs/DESIGN.md 10.8), its core version: XAudio2 with three buses (sound/Mix.h) and a
// voice for every sound of data/sounds.tsv (sound/SoundList.h), holding its WAV; while none is chosen it is silent, or
// a test tone when Start is asked for tones.
// The moments' ambience is crossfaded, a point source is heard by its distance, a sound of the effects is played once.
// X3DAudio (direction, Doppler) and the footsteps come later. Without a sound device the game goes on silent: Start
// says why, and every call after it does nothing.
// Threading: the game's thread only (XAudio2 mixes on a thread of its own; the settings made here are passed to it).
#pragma once

#include "core/Config.h"
#include "scene/Day.h"
#include "sound/Mix.h"
#include "sound/SoundList.h"
#include "sound/Wav.h"

#include <cstdint>
#include <memory>
#include <string>
#include <vector>

struct IXAudio2;
struct IXAudio2MasteringVoice;
struct IXAudio2SubmixVoice;
struct IXAudio2SourceVoice;

namespace dl::sound
{

struct EngineWatch; // Sound.cpp: XAudio2's engine callback

class Sound
{
  public:
    Sound(); // in Sound.cpp, where EngineWatch is whole
    ~Sound();
    Sound(const Sound&) = delete;
    Sound& operator=(const Sound&) = delete;

    /// The engine, the buses and a voice for every sound of `list` but the footsteps, each file read from `folder`;
    /// the loops and the points start at once, silent until their moment or their distance lets them be heard. False,
    /// with `error` said, when XAudio2 cannot start or a file cannot be read: nothing plays then.
    /// `tones`: a sound with no file has its test tone; without it such a sound has no voice, and Play of it does nothing.
    bool Start(const SoundList& list, const std::string& folder, std::string& error, bool tones = true);

    /// Every voice gone and the engine closed (also on destruction).
    void Stop();

    bool Running() const
    {
        return m_master != nullptr;
    }

    /// Whether the last Start found no sound device. One can be plugged in later, so Start is worth another call.
    bool NoDevice() const
    {
        return m_noDevice;
    }
    /// While there is no device: true once every kRetrySeconds of the `seconds` it is told, when Start should be called
    /// again (Sound.cpp).
    bool RetryDue(float seconds);

    /// Whether XAudio2 reported a critical error (the device removed, the audio service restarted): every voice is
    /// silent from then on, and the game should Stop and Start again. Logged once, in the Update after it came.
    bool Lost() const;

    /// The master's and the buses' volumes (the config's [sound], again after F5).
    void SetVolumes(const Volumes& volumes);

    /// The ambience of `moment` at once (the start of a game); ShowMoment: crossfaded over the next Updates.
    void JumpToMoment(day::Moment moment);
    void ShowMoment(day::Moment moment);

    /// The sound `name` played from its start: once for a one-shot; a point source started again from its beginning
    /// and heard in full until SetDistance says how far it is (a beat plays Suzu's song at the ending this way), and
    /// when XAudio2 refuses to start it, tried again at each Update until it plays. A loop of the ambience is the
    /// moment's and is left as it is.
    void Play(const std::string& name);

    /// The listener's distance to the point source `name`, and where it is heard fully (`inner`) and not at all
    /// (`outer`), in metres.
    void SetDistance(const std::string& name, float distance, float inner, float outer);

    /// `seconds` of the game: the crossfade moved on (`fadeSeconds` all the way) and the gain of every voice set
    /// (VoiceGain: a loop, a point and a sound played once by their moment, a point also by its distance).
    void Update(float seconds, float fadeSeconds);

    /// The samples the voice of `name` has played since it last started (the sound test); 0 when there is no such
    /// voice.
    std::uint64_t SamplesPlayed(const std::string& name) const;

    /// The volume the voice of `name` is set to now (its gain of the mix); 0 when there is no such voice.
    float Volume(const std::string& name) const;

  private:
    struct Voice
    {
        SoundInfo info;
        Wave wave;                            ///< the samples XAudio2 reads: kept here while the voice lives
        IXAudio2SourceVoice* source = nullptr;
        float distanceGain = 0.0f;            ///< a point source: DistanceGain of the last SetDistance
        bool retry = false;                   ///< a point source whose Play failed: started again at each Update
    };

    Voice* Find(const std::string& name) const;
    /// XAudio2's mastering limiter put on the master; false when it cannot be made.
    bool AddLimiter();
    /// The voice's samples queued (once, or looping) and the voice started; false when XAudio2 refuses either.
    bool SubmitAndStart(Voice& voice);

    std::unique_ptr<EngineWatch> m_watch; ///< told of a critical error on XAudio2's thread
    bool m_lostLogged = false;
    bool m_comToUndo = false;
    bool m_noDevice = false;      ///< the last Start found no sound device
    float m_silentSeconds = 0.0f; ///< UNITS: seconds without a device since the last try (RetryDue)
    IXAudio2* m_engine = nullptr;
    IXAudio2MasteringVoice* m_master = nullptr;
    IXAudio2SubmixVoice* m_buses[static_cast<int>(Bus::Count)] = {};
    std::vector<std::unique_ptr<Voice>> m_voices; ///< each at its own address, so the samples never move
    Volumes m_volumes;
    Crossfade m_fade;
};

/// --sound-test: Start on data/sounds.tsv with the master at 0 (silent, so it can run at any hour), half a second in
/// each moment with every sound played, then whether each voice played samples while its own volume was above 0: 0
/// when all did and the engine was not lost (SoundTestCode), 1 when one did not, the engine was lost or the sound could
/// not start (logs/dual.log).
int RunSoundTest(const Config& config);

} // namespace dl::sound
