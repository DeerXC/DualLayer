// Mix.h - the sums of the sound (docs/DESIGN.md 10.8): the volumes of the buses, the crossfade of the moments'
// ambience, the fall of a source's loudness with distance, and the test tones that stand in for files not yet chosen.
// sound/Sound.cpp hands these numbers to XAudio2. Plain C++, no Windows: tested without a window or a sound device
// (tests/test_sound.cpp).
// UNITS:  a gain is an amplitude, 0 .. 1 (1: as recorded); seconds; metres; a sample is 16 bits, mono.
#pragma once

#include "core/Config.h"
#include "scene/Camera.h"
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
/// click. (Not "near" and "far": the Windows headers make those two words empty.)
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

/// Where a source lies for the listener.
struct Bearing
{
    float right = 0.0f;  ///< -1 at the left .. 1 at the right
    float behind = 0.0f; ///< 0 ahead or beside .. 1 right behind
};

/// The bearing of a source that lies `toward` the ears (seen from above; its length 0 .. 1 says how much of one direction it
/// has), for a view whose unit vector to the right is `viewRight`.
/// WHY the view's and not her own: the player turns the view to look for a sound, and left and right are those of the screen.
/// The distance is measured from her, so that the camera's boom does not change the loudness.
inline Bearing BearingOf(const Vec3& toward, const Vec3& viewRight)
{
    const float right = toward.x * viewRight.x + toward.z * viewRight.z;
    const float ahead = toward.z * viewRight.x - toward.x * viewRight.z; // forward is the right turned by a quarter
    return {std::clamp(right, -1.0f, 1.0f), std::clamp(-ahead, 0.0f, 1.0f)};
}

/// The way from `ears` to a point `at` for BearingOf. Within kBeside metres it shortens to nothing, so a source that she
/// stands on is in the middle and does not jump from ear to ear at one step past it.
inline constexpr float kBeside = 2.0f;
inline Vec3 TowardPoint(const Vec3& ears, const Vec3& at)
{
    const float dx = at.x - ears.x;
    const float dz = at.z - ears.z;
    const float scale = 1.0f / std::max(std::sqrt(dx * dx + dz * dz), kBeside);
    return {dx * scale, 0.0f, dz * scale};
}

/// The gains of the two ears for a source at `right` (-1 .. 1): cos and sin of an angle, whose squares add up to the same
/// power everywhere, so a source that passes by does not swell or dip; 1 and 1 in the middle, as without a direction.
/// WHY not to the very end (kWidest): a sound in one ear alone is unnatural with headphones, since a head never hides all of
/// it; at 0.7 the far ear is 12 dB down. Rejected: X3DAudio, which does the same sums for loudspeakers all round and hides them.
struct Ears
{
    float left = 1.0f;
    float right = 1.0f;
};
inline constexpr float kWidest = 0.7f;
inline Ears EarsOf(float right)
{
    const float angle = (1.0f + kWidest * right) * 0.5f * kHalfPi;
    return {std::cos(angle) * 1.41421356f, std::sin(angle) * 1.41421356f};
}

/// Where the highs of a point source are cut (UNITS: Hz): what is far loses them on the way, 2.5 octaves at `outer`, and what
/// is behind loses one more to the head. 8000 lets everything through (Sound::SetAmbience).
inline float PointCutoff(float distance, float inner, float outer, float behind)
{
    const float far01 = std::clamp((distance - inner) / (outer - inner), 0.0f, 1.0f);
    return 8000.0f * std::pow(0.5f, 2.5f * far01 + behind);
}

/// How long a bearing takes to follow most of the way (UNITS: seconds): a cut of the camera makes no click.
inline constexpr float kTurnSeconds = 0.08f;

/// The ambience makes room for a sound that leads (a point source of the music's bus: the radio, a song): down by up to
/// kRoomDecibels as that is heard in full, over kRoomSeconds. `lead` is the gain of the loudest of them now; its root, so that
/// a faint one, which needs the room most, gets a good part of it.
inline constexpr float kRoomDecibels = 5.0f;
inline constexpr float kRoomSeconds = 0.8f;
inline float RoomGain(float lead)
{
    return std::pow(10.0f, -kRoomDecibels * std::sqrt(std::clamp(lead, 0.0f, 1.0f)) / 20.0f);
}

/// What is heard of the moment behind the photo in the viewfinder (DESIGN 3.1): the clearer the photo, the louder and the less dull, and
/// open only at the match. The duller part is what a wall or a distance does to a sound: the highs go first.
class PhotoHeard
{
  public:
    /// Once a frame. `clear`: photo::Viewfinder::Clear of the photo shown, 0 for none.
    void Follow(float clear, bool matched, float seconds)
    {
        const float part = 1.0f - std::exp(-seconds / kFollows);
        m_clear += (std::clamp(clear, 0.0f, 1.0f) - m_clear) * part;
        m_open += ((matched ? 1.0f : 0.0f) - m_open) * part;
    }
    float Gain() const
    {
        const float gain = std::pow(m_clear, 0.8f) * (0.6f + 0.4f * m_open); // UNITS: of the whole at the match
        return gain > 0.002f ? gain : 0.0f;
    }
    /// UNITS: Hz; along octaves, as the ear counts them.
    float Cutoff() const
    {
        constexpr float kDull = 700.0f;  // TUNE: 400 .. 1000
        constexpr float kLast = 3500.0f; // just before the match
        const float shut = kDull * std::pow(kLast / kDull, m_clear);
        return shut * std::pow(8000.0f / shut, m_open);
    }

  private:
    static constexpr float kFollows = 0.25f; ///< UNITS: seconds: no click as the camera comes down, and none at the match
    float m_clear = 0.0f;
    float m_open = 0.0f;
};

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

/// The world as it is heard while a photo is entered (Sound::SetOpen): 0 nothing, a half a room behind a wall, 1 all of it.
inline float OpenGain(float open)
{
    return open * open;
}
inline float OpenCutoff(float open)
{
    return 500.0f * std::pow(8000.0f / 500.0f, open);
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
