// TalkPlay.h - a talk as it is played (docs/DESIGN.md 3.11): whom E would talk to, the line said now, and what the talk
// leaves on the Day. What is said is scene/Talk.h, how it looks render/Subtitle.h.
// Start:   E beside a person who has something to say now (an entry whose conditions hold). No choices: E only goes on.
// End:     E on the last line ends the talk and notes it on the Day (talk::Apply). Walking off kLeave ends it at once and
//          notes nothing: what was not heard to the end was not said.
// First:   the exchange of a first meeting (the secret) goes on by itself into what the person has to say.
// Photo:   shown in the middle of a talk it is answered at once (Talks::Answer). A line that was the last one has been heard and
//          is noted; an entry that was cut short is taken up again at its line after the answer, so no photo can lose a clue.
// Fade:    the subtitle comes and goes over kFade; the last line stays while it goes.
// Kept:    a copy of the entry, so the tables may be read again (F5) in the middle of a talk.
// Plain C++, no Windows: tested without a window (tests/test_talkplay.cpp). UNITS: metres, seconds.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Stands.h"
#include "scene/Talk.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <string>
#include <vector>

namespace dl::talk
{

inline constexpr float kReach = 1.9f;  ///< UNITS: metres on the ground between the feet, for E
inline constexpr float kLeave = 3.5f;  ///< UNITS: metres at which the talk is over: farther than kReach, so a step aside keeps it
inline constexpr float kStorey = 1.2f; ///< UNITS: metres of height between the feet that still count as the same floor
inline constexpr float kFade = 0.15f;  ///< UNITS: seconds

class TalkPlay
{
  public:
    /// Whom E would talk to: the nearest of `there` in reach with something to say. nullptr: nobody, or a talk runs.
    static const stand::Stand* Offer(const Talks& talks, const std::vector<const stand::Stand*>& there, const Vec3& feet,
                                     const day::Day& day, day::Moment moment)
    {
        const stand::Stand* best = nullptr;
        float nearest = kReach;
        for (const stand::Stand* s : there)
        {
            const float off = Ground(s->feet, feet);
            if (off <= nearest && s->person != kKeptFrom && // Sora cannot be talked to (DESIGN 9)
                std::fabs(s->feet.y - feet.y) <= kStorey &&
                talks.Pick(s->person, day, moment, std::string()) != nullptr)
            {
                best = s;
                nearest = off;
            }
        }
        return best;
    }

    /// Begins to talk with `with`. False when nothing is to be said.
    bool Start(const Talks& talks, const stand::Stand& with, const day::Day& day, day::Moment moment)
    {
        const Entry* entry = talks.Pick(with.person, day, moment, std::string());
        if (entry == nullptr)
        {
            return false;
        }
        m_entry = *entry;
        m_line = 0;
        m_waits = false;
        m_at = stand::BodyOf(with);
        m_moment = moment;
        m_running = true;
        return true;
    }

    /// E while a talk runs: the next line, or the end.
    void Next(const Talks& talks, day::Day& day)
    {
        if (!m_running)
        {
            return;
        }
        if (m_line + 1 < m_entry.lines.size())
        {
            ++m_line;
            return;
        }
        const Entry* more = Finish(talks, day);
        if (more != nullptr)
        {
            m_entry = *more;
            m_line = 0;
        }
        else if (m_waits)
        {
            m_entry = m_cut;
            m_line = m_cutLine;
            m_waits = false;
        }
        else
        {
            m_running = false;
        }
    }

    /// `photo` is shown to the other person. False, nothing changed, when no talk runs or nothing is said to it.
    bool Show(const Talks& talks, day::Day& day, const std::string& photo)
    {
        const Entry* answer = m_running ? talks.Answer(m_entry.person, day, m_moment, photo) : nullptr;
        if (answer == nullptr)
        {
            return false;
        }
        const Entry said = *answer;
        if (m_line + 1 < m_entry.lines.size())
        {
            if (!m_waits) // else this is an answer cut short by another photo: what the first one cut is still kept
            {
                m_cut = m_entry;
                m_cutLine = m_line;
                m_waits = true;
            }
        }
        else if (const Entry* more = Finish(talks, day))
        {
            m_cut = *more;
            m_cutLine = 0;
            m_waits = true;
        }
        m_entry = said;
        m_line = 0;
        return true;
    }

    /// Once a frame: the fade, and the end by walking off or by leaving the moment. True when the talk was broken off.
    bool Update(float dt, const Vec3& feet, day::Moment moment)
    {
        const bool left = m_running && (moment != m_moment || Ground(m_at, feet) > kLeave || std::fabs(m_at.y - feet.y) > kLeave);
        m_running = m_running && !left;
        const float step = dt > 0.0f ? dt / kFade : 0.0f;
        m_alpha = std::clamp(m_alpha + (m_running ? step : -step), 0.0f, 1.0f);
        return left;
    }

    bool Running() const
    {
        return m_running;
    }
    /// The person of the talk, and where they stand.
    const std::string& With() const
    {
        return m_entry.person;
    }
    const Vec3& At() const
    {
        return m_at;
    }
    /// The line on the screen, nullptr when nothing is left to be seen; Alpha 0 .. 1 of it.
    const Line* Shown() const
    {
        return m_alpha > 0.0f && m_line < m_entry.lines.size() ? &m_entry.lines[m_line] : nullptr;
    }
    float Alpha() const
    {
        return m_alpha;
    }

  private:
    Entry m_entry;
    std::size_t m_line = 0;
    Entry m_cut; ///< the entry a photo cut short, taken up again at m_cutLine while m_waits
    std::size_t m_cutLine = 0;
    bool m_waits = false;
    Vec3 m_at{};
    day::Moment m_moment = day::Moment::Noon;
    bool m_running = false;
    float m_alpha = 0.0f;

    /// The entry said to its end is noted; what the person goes on with by itself after a first meeting, if anything.
    const Entry* Finish(const Talks& talks, day::Day& day) const
    {
        Apply(m_entry, day, m_moment);
        const bool first = std::any_of(m_entry.when.begin(), m_entry.when.end(),
                                       [](const Condition& c) { return c.kind == Condition::Kind::First; });
        return first ? talks.Pick(m_entry.person, day, m_moment, std::string()) : nullptr;
    }

    static float Ground(const Vec3& a, const Vec3& b)
    {
        return std::hypot(a.x - b.x, a.z - b.z);
    }
};

} // namespace dl::talk
