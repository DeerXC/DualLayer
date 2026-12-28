// TalkPlay.h - a talk as it is played (docs/DESIGN.md 3.11): whom E would talk to, the line said now, and what the talk
// leaves on the Day. What is said is scene/Talk.h, how it looks render/Subtitle.h.
// Pace:    a line comes letter by letter, as fast as its speaker talks (people.tsv) and with a breath at the signs of a pause. E while it
//          comes shows the whole of it, E again goes on, so nobody waits for a slow speaker and nobody skips a line by haste.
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
#include "core/Text.h"
#include "scene/Day.h"
#include "scene/Stands.h"
#include "scene/Talk.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <optional>
#include <string>
#include <vector>

namespace dl::talk
{

inline constexpr float kReach = 2.15f; ///< UNITS: metres on the ground between the feet, for E: over a stall or a table too (test_route TestWalkedUpTo)
inline constexpr float kLeave = 3.5f;  ///< UNITS: metres at which the talk is over: farther than kReach, so a step aside keeps it
inline constexpr float kStorey = 1.2f; ///< UNITS: metres of height between the feet that still count as the same floor
inline constexpr float kFade = 0.15f;  ///< UNITS: seconds

/// The entries of the opening's people begin with this and are named, never picked: they belong to no moment that a photo leads to.
inline const std::string kOpening = kNamedOnly;

/// Whether someone whose feet are at `them` is near enough to `her` for E.
inline bool InReach(const Vec3& them, const Vec3& her)
{
    return std::hypot(them.x - her.x, them.z - her.z) <= kReach && std::fabs(them.y - her.y) <= kStorey;
}

/// An entry and the line of it that is said.
struct Said
{
    Entry entry;
    std::size_t line = 0;
};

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
            if (off <= nearest && s->person != kKeptFrom && InReach(s->feet, feet) && // Sora cannot be talked to (DESIGN 9)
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
        return entry != nullptr && Say(*entry, stand::BodyOf(with), moment);
    }

    /// Begins with `entry`, said by someone at `at`.
    bool Say(const Entry& entry, const Vec3& at, day::Moment moment)
    {
        m_whole = false;
        m_now = {entry, 0};
        m_lineFor = 0.0f;
        m_later.reset();
        m_at = at;
        m_moment = moment;
        m_running = true;
        return true;
    }

    /// The common speed of speech, UNITS: characters a second; 0: every line is there at once.
    void SetSpeed(float lettersPerSecond)
    {
        m_speed = lettersPerSecond;
    }

    /// How many characters of the line of now have been spoken.
    std::size_t Spoken(const Talks& talks) const
    {
        const Line* line = Shown();
        if (line == nullptr)
        {
            return 0;
        }
        const Person* who = talks.FindPerson(line->speaker);
        return m_whole ? text::Letters(line->text) : text::Spoken(line->text, m_lineFor, m_speed * (who != nullptr ? who->pace : 1.0f));
    }

    /// E while a talk runs: the rest of the line that is still coming, then the next line, or the end.
    void Next(const Talks& talks, day::Day& day)
    {
        if (!m_running)
        {
            return;
        }
        if (const Line* line = Shown(); line != nullptr && Spoken(talks) < text::Letters(line->text))
        {
            m_whole = true;
            return;
        }
        m_whole = false;
        if (!OnLastLine())
        {
            ++m_now.line;
            m_lineFor = 0.0f;
            return;
        }
        if (const Entry* more = NoteAndGoOn(talks, day))
        {
            m_now = {*more, 0};
            m_lineFor = 0.0f;
        }
        else if (m_later && StillSaid(m_later->entry, day))
        {
            m_now = *m_later;
            m_lineFor = 0.0f;
            m_later.reset();
        }
        else
        {
            m_running = false;
        }
    }

    /// `photo` is shown to the other person. False, nothing changed, when no talk runs or nothing is said to it.
    bool Show(const Talks& talks, day::Day& day, const std::string& photo)
    {
        const Entry* answer = m_running ? talks.Answer(m_now.entry.person, day, m_moment, photo) : nullptr;
        if (answer == nullptr)
        {
            return false;
        }
        if (!OnLastLine())
        {
            if (!m_later) // else this is an answer cut short by another photo: what the first one cut is still kept
            {
                m_later = m_now;
            }
        }
        else if (const Entry* more = NoteAndGoOn(talks, day))
        {
            m_later = Said{*more, 0};
        }
        m_whole = false;
        m_now = {*answer, 0};
        m_lineFor = 0.0f;
        return true;
    }

    /// Once a frame: the fade, and the end by walking off or by leaving the moment. True when the talk was broken off.
    bool Update(float dt, const Vec3& feet, day::Moment moment)
    {
        const bool left = m_running && (moment != m_moment || Ground(m_at, feet) > kLeave || std::fabs(m_at.y - feet.y) > kLeave);
        m_running = m_running && !left;
        const float step = dt > 0.0f ? dt / kFade : 0.0f;
        m_alpha = std::clamp(m_alpha + (m_running ? step : -step), 0.0f, 1.0f);
        m_lineFor += dt;
        return left;
    }

    bool Running() const
    {
        return m_running;
    }
    /// Whether she talks with herself (scene/Where.h): there is nobody to turn to.
    bool Alone() const
    {
        return m_now.entry.person == kPlayer;
    }
    /// The person of the talk, and where they stand.
    const std::string& With() const
    {
        return m_now.entry.person;
    }
    const Vec3& At() const
    {
        return m_at;
    }
    /// The line on the screen, nullptr when nothing is left to be seen; Alpha 0 .. 1 of it.
    const Line* Shown() const
    {
        return m_alpha > 0.0f && m_now.line < m_now.entry.lines.size() ? &m_now.entry.lines[m_now.line] : nullptr;
    }
    float Alpha() const
    {
        return m_alpha;
    }
    /// Whether the line has had the time it takes to read. It stays until E, so a key told beside it waits for this and not for its end.
    bool LineRead() const
    {
        const Line* line = Shown();
        return line != nullptr && m_lineFor >= text::ReadSeconds(line->text);
    }

  private:
    Said m_now;
    std::optional<Said> m_later; ///< what the talk takes up after the answer to a photo: the entry it cut short, or what follows
    Vec3 m_at{};
    day::Moment m_moment = day::Moment::Noon;
    bool m_running = false;
    float m_alpha = 0.0f;
    float m_lineFor = 0.0f; ///< UNITS: seconds the line of now has been on the screen
    float m_speed = 0.0f;   ///< SetSpeed
    bool m_whole = false;   ///< E has shown the rest of the line of now

    bool OnLastLine() const
    {
        return m_now.line + 1 >= m_now.entry.lines.size();
    }

    /// Whether what a photo cut short is still to be said: the answer may have set a flag that it does not go with. A first meeting and
    /// the photo of the moment are not asked again, because the answer itself has ended them.
    bool StillSaid(Entry cut, const day::Day& day) const
    {
        std::erase_if(cut.when, [](const Condition& c) { return c.kind == Condition::Kind::First || c.kind == Condition::Kind::AnyPhoto ||
                                                                c.kind == Condition::Kind::Photo; });
        return Holds(cut, day, m_moment, std::string());
    }

    /// The entry said to its end is noted; what the person goes on with by itself after a first meeting, if anything.
    const Entry* NoteAndGoOn(const Talks& talks, day::Day& day) const
    {
        if (m_now.entry.id.rfind(kNamedOnly, 0) == 0 || m_now.entry.id.rfind(kThroughDoor, 0) == 0)
        {
            return nullptr; // the festival night is before the story, and behind a door nobody is met: nothing is learned
        }
        Apply(m_now.entry, day, m_moment);
        const bool first = std::any_of(m_now.entry.when.begin(), m_now.entry.when.end(),
                                       [](const Condition& c) { return c.kind == Condition::Kind::First; });
        return first ? talks.Pick(m_now.entry.person, day, m_moment, std::string(), true) : nullptr;
    }

    static float Ground(const Vec3& a, const Vec3& b)
    {
        return std::hypot(a.x - b.x, a.z - b.z);
    }
};

} // namespace dl::talk
