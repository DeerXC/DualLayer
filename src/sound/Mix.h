// Mix.h - the sums of the sound (docs/DESIGN.md 10.8): the volumes of the buses, the crossfade of the moments'
// ambience, the fall of a source's loudness with distance, and the test tones that stand in for files not yet chosen.
// sound/Sound.cpp hands these numbers to XAudio2. Plain C++, no Windows: tested without a window or a sound device
// (tests/test_sound.cpp).
// UNITS:  a gain is an amplitude, 0 .. 1 (1: as recorded); seconds; metres; a sample is 16 bits, mono.
#pragma once

#include "core/Config.h"
#include "scene/Day.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace dl::sound
{

constexpr float kHalfPi = 1.5707963f;

/// The three buses every sound goes through (DESIGN 10.8), each with a volume of its own.
enum class Bus
{
    Ambience, ///< the loop of each moment
    Music,    ///< the music and the voices heard in the picture: the festival's loudspeaker, Suzu's song, the radio
    Effects,  ///< sounds played once
    Count
};

/// The volumes of the mix: the master and one for each bus.
struct Volumes
{
    float master = 0.8f;
    float ambience = 0.6f;
    float music = 0.8f;
    float effects = 0.9f;
};

/// The volumes of the config's [sound], each held to 0 .. 1; a key not written keeps the value of Volumes. Read again
/// after F5.
inline Volumes ReadVolumes(const Config& config)
{
    const Volumes d;
    const auto read = [&config](const char* key, float fallback)
    { return std::clamp(config.GetFloat("sound", key, fallback), 0.0f, 1.0f); };
    return {read("master", d.master), read("ambience", d.ambience), read("music", d.music),
            read("effects", d.effects)};
}

constexpr float kCrossfadeSeconds = 3.0f; ///< the ambience from one moment to the next, when the config has no value

/// [sound] crossfade_seconds, held to 0 .. 30 s.
inline float ReadCrossfadeSeconds(const Config& config)
{
    return std::clamp(config.GetFloat("sound", "crossfade_seconds", kCrossfadeSeconds), 0.0f, 30.0f);
}

/// The least distance between a point source's inner and outer radius (sound/Sources.h): with none, DistanceGain would
/// drop from 1 to 0 in one step, the click its curve is there to avoid.
constexpr float kMinFalloff = 1.0f; ///< metres

/// How far the sea is heard from the nearest quay wall or rock of the coast (sound/Shore.h): it has no row in
/// data/sources.tsv, since no thing of the map stands for it.
struct SeaReach
{
    float inner = 3.0f;  ///< metres: heard in full within this
    float outer = 40.0f; ///< metres: silent from here
};

/// [sound] sea_inner (0 or more) and sea_outer (at least kMinFalloff beyond it).
inline SeaReach ReadSeaReach(const Config& config)
{
    const SeaReach d;
    SeaReach reach;
    reach.inner = std::max(config.GetFloat("sound", "sea_inner", d.inner), 0.0f);
    reach.outer = std::max(config.GetFloat("sound", "sea_outer", d.outer), reach.inner + kMinFalloff);
    return reach;
}

/// The ambience of the three moments, crossfaded (DESIGN 10.8: one loop a moment, crossfaded on a change of moment).
/// Each moment has a level that runs toward 1 for the moment shown and toward 0 for the others, all the way in the
/// fade's seconds; its gain is sin(level * pi / 2). In a fade from one moment to another the levels are 1 - t and t,
/// so the gains are cos and sin of t * pi / 2, and their squares, the power of the two loops together, add up to 1 at
/// every t: two loops that are not alike sound as loud mid-way as at either end, where a straight fade of the gains
/// would dip by half the power (3 dB) in the middle. A change of moment mid-fade goes on from the levels as they are,
/// with no jump; three loops are heard then, and their sines' squares no longer add up to 1 (half-way from noon to
/// the evening and then toward the night, they fall to about 0.38, 4 dB down). So each gain is divided by the square
/// root of that sum: the power is 1 with any number of loops, and with two the sum is 1 already and nothing changes.
class Crossfade
{
  public:
    static constexpr int kMoments = 3; ///< night, noon, evening, in the order of day::Moment

    /// `moment` at once, every other moment silent (the start of a game).
    void Jump(day::Moment moment)
    {
        m_shown = static_cast<int>(moment);
        for (int i = 0; i < kMoments; ++i)
        {
            m_level[i] = i == m_shown ? 1.0f : 0.0f;
        }
    }

    /// The moment whose loop the fade runs toward.
    void Show(day::Moment moment)
    {
        m_shown = static_cast<int>(moment);
    }

    /// `seconds` of the fade, which takes `fadeSeconds` all the way (0: at once).
    void Advance(float seconds, float fadeSeconds)
    {
        const float step = fadeSeconds > 0.0f ? seconds / fadeSeconds : 1.0f;
        for (int i = 0; i < kMoments; ++i)
        {
            const float target = i == m_shown ? 1.0f : 0.0f;
            m_level[i] = m_level[i] < target ? std::min(m_level[i] + step, target)
                                             : std::max(m_level[i] - step, target);
        }
    }

    /// The gain of the loop of `moment` now.
    float Gain(day::Moment moment) const
    {
        float power = 0.0f;
        for (float level : m_level)
        {
            power += std::sin(level * kHalfPi) * std::sin(level * kHalfPi);
        }
        // power is above 0: the level of the moment shown only rises, and one level starts at 1
        return std::sin(m_level[static_cast<int>(moment)] * kHalfPi) / std::sqrt(std::max(power, 1.0e-6f));
    }

  private:
    int m_shown = 0;
    float m_level[kMoments] = {1.0f, 0.0f, 0.0f};
};

/// The gain of a source heard `distance` away (Suzu's song, the radio, the loudspeaker): 1 within `inner`, 0 from
/// `outer` on, and between them ((outer - distance) / (outer - inner))^2. It falls fastest near the source, as a voice
/// does when one walks off, and comes to 0 at `outer` with no step, so the source can be stopped there without a
/// click. X3DAudio's direction and Doppler are left out of the core version (DESIGN 10.8). (Not "near" and "far":
/// the Windows headers make those two words empty.)
inline float DistanceGain(float distance, float inner, float outer)
{
    if (distance <= inner)
    {
        return 1.0f;
    }
    if (distance >= outer)
    {
        return 0.0f;
    }
    const float t = (outer - distance) / (outer - inner);
    return t * t;
}

/// How long the ambience takes to change as she comes under a roof or leaves it.
constexpr float kRoofSeconds = 0.6f;

/// What a roof does to the ambience, `roof` 0 in the open .. 1 under one: its gain (6 dB down) and where its highs are
/// cut (UNITS: Hz), both along octaves, as the ear counts them.
inline float RoofGain(float roof)
{
    return std::pow(0.5f, roof);
}
inline float RoofCutoff(float roof)
{
    return 8000.0f * std::pow(900.0f / 8000.0f, roof);
}

/// The frequency of the test tone of the `index`-th sound of the list: semitones up from 220 Hz over two octaves, so
/// that the sounds can be told apart by ear before their files are chosen.
inline float ToneFrequency(std::size_t index)
{
    return 220.0f * std::pow(2.0f, static_cast<float>(index % 24) / 12.0f);
}

/// A test tone standing in for a sound with no file yet: a sine near `frequency` Hz, `seconds` long at `rate` samples
/// a second, `gain` loud. A loop holds a whole number of cycles (its frequency moved to the nearest that fits), so
/// its end meets its start with no click; a tone played once fades in and out over 5 ms for the same reason.
inline std::vector<std::int16_t> Tone(float frequency, float seconds, int rate, float gain, bool loop)
{
    const int count = std::max(1, static_cast<int>(std::lround(seconds * static_cast<float>(rate))));
    float hz = frequency;
    if (loop)
    {
        const long cycles = std::max(1L, std::lround(frequency * static_cast<float>(count) / static_cast<float>(rate)));
        hz = static_cast<float>(cycles) * static_cast<float>(rate) / static_cast<float>(count);
    }
    const float edge = 0.005f * static_cast<float>(rate); // 5 ms of fade at either end of a tone played once
    std::vector<std::int16_t> out(static_cast<std::size_t>(count));
    for (int i = 0; i < count; ++i)
    {
        const double phase = 2.0 * 3.14159265358979 * static_cast<double>(hz) * i / rate;
        float v = gain * static_cast<float>(std::sin(phase));
        if (!loop)
        {
            v *= std::min({1.0f, static_cast<float>(i) / edge, static_cast<float>(count - 1 - i) / edge});
        }
        out[static_cast<std::size_t>(i)] = static_cast<std::int16_t>(std::lround(v * 32767.0f));
    }
    return out;
}

/// The exit code of --sound-test (Sound.cpp RunSoundTest): 0 only when no voice ran silent and the engine was not lost
/// on the way. WHY the loss: after a critical error (the device removed) every voice is silent from then on, while the
/// samples counted before it still made the voices look heard.
inline int SoundTestCode(int silentVoices, bool lost)
{
    return silentVoices == 0 && !lost ? 0 : 1;
}

} // namespace dl::sound
