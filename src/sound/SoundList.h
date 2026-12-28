// SoundList.h - the sounds the game needs (docs/DESIGN.md 10.8), from data/sounds.tsv: what each is, how it plays,
// on which bus, in which moment, and the file it is read from once one is chosen (until then it is silent, or
// a test tone with [sound] test_tones = 1).
// Rows:    seven columns split by tabs:
//            name    the name the game and the table of beats use (letters, digits and _)
//            kind    loop (a moment's ambience), point (a source heard by distance, looping), once (played once),
//                    step (a file of footsteps, sound/Steps.h: one of them at a time)
//            bus     ambience, music or effects (sound/Mix.h)
//            moment  night, noon or evening when it belongs to one, * when not
//            plays   empty: when the game says so; 3: by itself, 3 seconds after its moment is shown; 25-60: again and
//                    again, 25 to 60 seconds apart, while its moment is shown (a sound played once, of one moment)
//            file    the WAV under data/ (sounds/ computed, recorded/ cut from a recording), or empty while none is chosen
//            what    what it is, in words, for whoever chooses the file
//          A line that starts with # is a comment. A fault is refused with its line number, and nothing is kept.
// Plain C++, no Windows: tested without a sound device (tests/test_sound.cpp).
#pragma once

#include "scene/Day.h"
#include "scene/Tsv.h"
#include "sound/Mix.h"

#include <cmath>
#include <cstdlib>
#include <string>
#include <vector>

namespace dl::sound
{

/// One row of the list.
struct SoundInfo
{
    enum class Kind
    {
        Loop,
        Point,
        Once,
        Step
    };

    std::string name;
    Kind kind = Kind::Once;
    Bus bus = Bus::Effects;
    bool anyMoment = true;
    day::Moment moment = day::Moment::Night; ///< when not anyMoment
    float playsFrom = 0.0f;                  ///< UNITS: seconds: the least wait before it plays by itself
    float playsTo = 0.0f;                    ///< the longest; 0: it does not play by itself
    bool playsAgain = false;                 ///< it waits and plays again as long as its moment is shown
    std::string file;                        ///< "" while none is chosen
    std::string what;
    int row = 0;
};

class SoundList
{
  public:
    /// The list from the text of data/sounds.tsv. On a fault: false, `error` names the line, and none are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        std::vector<SoundInfo> sounds;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return AddRow(sounds, cells, number, error); });
        m_sounds = ok ? sounds : std::vector<SoundInfo>();
        return ok;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    /// The sound named `name`; nullptr when there is none.
    const SoundInfo* Find(const std::string& name) const
    {
        for (const SoundInfo& s : m_sounds)
        {
            if (s.name == name)
            {
                return &s;
            }
        }
        return nullptr;
    }

    const std::vector<SoundInfo>& Sounds() const
    {
        return m_sounds;
    }

  private:
    static bool ParseKind(const std::string& text, SoundInfo::Kind& out)
    {
        static const struct
        {
            const char* word;
            SoundInfo::Kind kind;
        } kKinds[] = {{"loop", SoundInfo::Kind::Loop},
                      {"point", SoundInfo::Kind::Point},
                      {"once", SoundInfo::Kind::Once},
                      {"step", SoundInfo::Kind::Step}};
        for (const auto& k : kKinds)
        {
            if (text == k.word)
            {
                out = k.kind;
                return true;
            }
        }
        return false;
    }

    static bool ParseBus(const std::string& text, Bus& out)
    {
        if (text == "ambience" || text == "music" || text == "effects")
        {
            out = text == "ambience" ? Bus::Ambience : text == "music" ? Bus::Music : Bus::Effects;
            return true;
        }
        return false;
    }

    /// "3" or "25-60" into the three numbers of `s`; false for anything else.
    static bool ParsePlays(const std::string& text, SoundInfo& s)
    {
        char* end = nullptr;
        s.playsFrom = std::strtof(text.c_str(), &end);
        s.playsTo = s.playsFrom;
        s.playsAgain = *end == '-';
        if (s.playsAgain)
        {
            s.playsTo = std::strtof(end + 1, &end);
        }
        return *end == '\0' && std::isfinite(s.playsTo) && s.playsFrom > 0.0f && s.playsTo >= s.playsFrom;
    }

    static bool AddRow(std::vector<SoundInfo>& sounds, const std::vector<std::string>& cells, int number,
                       std::string& error)
    {
        if (cells.size() != 7)
        {
            return tsv::Fail(error, number, "a sound has seven columns split by tabs");
        }
        SoundInfo s;
        s.row = number;
        s.name = cells[0];
        if (!day::IsName(s.name))
        {
            return tsv::Fail(error, number, "a sound's name is letters, digits and _");
        }
        for (const SoundInfo& other : sounds)
        {
            if (other.name == s.name)
            {
                return tsv::Fail(error, number, "the sound " + s.name + " has a row already");
            }
        }
        if (!ParseKind(cells[1], s.kind))
        {
            return tsv::Fail(error, number, "a kind is loop, point, once or step");
        }
        if (!ParseBus(cells[2], s.bus))
        {
            return tsv::Fail(error, number, "a bus is ambience, music or effects");
        }
        s.anyMoment = cells[3] == "*";
        if (!s.anyMoment && !day::MomentOf(cells[3], s.moment))
        {
            return tsv::Fail(error, number, "a moment is night, noon, evening or *");
        }
        if (s.kind == SoundInfo::Kind::Loop && (s.bus != Bus::Ambience || s.anyMoment))
        {
            return tsv::Fail(error, number, "a loop is the ambience of one moment");
        }
        if (!cells[4].empty() && (!ParsePlays(cells[4], s) || s.kind != SoundInfo::Kind::Once || s.anyMoment))
        {
            return tsv::Fail(error, number, "plays is empty, seconds (3) or a span (25-60), for a sound played once, of one moment");
        }
        s.file = cells[5];
        const std::size_t dot = s.file.rfind('.');
        if (!s.file.empty() && (dot == std::string::npos || s.file.substr(dot) != ".wav"))
        {
            return tsv::Fail(error, number, "a file is a .wav under data/, or empty");
        }
        s.what = cells[6];
        if (s.what.empty())
        {
            return tsv::Fail(error, number, "what it is stays written, for whoever chooses the file");
        }
        sounds.push_back(s);
        return true;
    }

    std::vector<SoundInfo> m_sounds;
};

/// The volume of the voice of `info` now: the gain of its moment in `fade` (1 for a sound of any moment), times
/// `distanceGain` for a point source or a step. A sound played once follows its moment too, so the thunder of the night fades
/// out with the night's ambience and is not heard at noon. A step has the loudness that it was asked for (Sound::Step).
inline float VoiceGain(const SoundInfo& info, const Crossfade& fade, float distanceGain)
{
    const float moment = info.anyMoment ? 1.0f : fade.Gain(info.moment);
    switch (info.kind)
    {
    case SoundInfo::Kind::Loop:
    case SoundInfo::Kind::Once:
        return moment;
    case SoundInfo::Kind::Point:
    case SoundInfo::Kind::Step:
        return moment * distanceGain;
    }
    return 0.0f;
}

} // namespace dl::sound
