// TalkPlay.h - a talk as it is played (docs/DESIGN.md 3.11): whom E would talk to, the line said now, and what the talk
// leaves on the Day. What is said is scene/Talk.h, how it looks render/Subtitle.h.
// Start:   E beside a person who has something to say now (an entry whose conditions hold). No choices: E only goes on.
// End:     E on the last line ends the talk and notes it on the Day (talk::Apply). Walking off kLeave ends it at once and
//          notes nothing: what was not heard to the end was not said.
// First:   the exchange of a first meeting (the secret) goes on by itself into what the person has to say.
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
            if (off <= nearest && std::fabs(s->feet.y - feet.y) <= kStorey &&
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
        m_at = with.feet;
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
        Apply(m_entry, day, m_moment);
        const bool first = std::any_of(m_entry.when.begin(), m_entry.when.end(),
                                       [](const Condition& c) { return c.kind == Condition::Kind::First; });
        const Entry* more = first ? talks.Pick(m_entry.person, day, m_moment, std::string()) : nullptr;
        if (more == nullptr)
        {
            m_running = false;
            return;
        }
        m_entry = *more;
        m_line = 0;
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
    Vec3 m_at{};
    day::Moment m_moment = day::Moment::Noon;
    bool m_running = false;
    float m_alpha = 0.0f;

    static float Ground(const Vec3& a, const Vec3& b)
    {
        return std::hypot(a.x - b.x, a.z - b.z);
    }
};

} // namespace dl::talk
