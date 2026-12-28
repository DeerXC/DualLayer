// Help.h - help when stuck (docs/DESIGN.md 10.9): the one line that Nagi cannot let go of, at the top of the notebook's
// page of what she knows, worked out from a Day and the seconds without progress. It points to a place to read, never
// to an act.
// Clues:    data/help.tsv, one row a clue of a thread (DESIGN 8.8 to 8.11): the thread's flag, the known fact that
//           marks the clue read, the place (the name of a place of the town file, town::TownData::places), the vague
//           line and the exact line. The rows of a thread stand together; the threads come in the order of their
//           first rows, the clues of a thread in the order of its rows.
// Read:     a clue is read when the Day knows its fact (day::Day::Knows). Whatever shows the clue (the log paper, a
//           photo entered, a talk with learn:NAME) teaches that fact, so help and the page of facts ask one record.
//           The talks record what they teach in data/talk.tsv, the things and the photos in data/clues.tsv
//           (scene/Clues.h). A clue that nothing teaches is one help would stay on for ever: tests/test_clues.cpp finds it.
// Target:   the first unread clue of the open thread whose clue she found last (Followed), of the one before it when every
//           clue of that one is read, and with no clue of an open thread the first in the order of the rows. None when every thread is done or every clue of the open threads is read.
// Level:    1, the vague line, until [help] exact_seconds without progress; then 2, the exact line, with the pencil
//           circle on the map at the place (none for a clue with no place). The notebook icon shows once, as the
//           level turns to 2 (IconNow).
// Progress: Stuck counts the seconds of play it is given and starts again when the Day gains a fact or a flag, which
//           is also the only way the target can change.
// A line the author has not written yet is empty in the data; the mark ? is shown instead (pages::kPlaceholder, the
// one mark of the notebook for every line not written yet).
// Help asks only the Day and the seconds, so it is a pure function and can be tested without a town.
// Plain C++, no Windows: tested without a window (tests/test_help.cpp).
// UNITS: seconds.
#pragma once

#include "core/Config.h"
#include "scene/Day.h"
#include "scene/NotebookPages.h"
#include "scene/Talk.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <set>
#include <string>
#include <vector>

namespace dl::help
{

/// The flags of the four threads (DESIGN 8), the only ones help leads through: the favours are optional (8.6).
inline const std::vector<std::string>& Threads()
{
    static const std::vector<std::string> flags = {"aerial", "sea_watch", "stair", "sora"};
    return flags;
}

/// The numbers of [help] in the config.
struct HelpSettings
{
    float exactSeconds = 180.0f; ///< 10 .. 1800: seconds without progress before the exact line (DESIGN 10.9)
    bool aimsAloud = false; ///< Nagi says her aim as it changes; false: it stands in the notebook alone
    float aimHintSeconds = 60.0f; ///< 5 .. 1800: with one aim and nothing found, before its hint (DESIGN 10.1; scene/Aims.h)
};

inline HelpSettings Sanitize(const HelpSettings& in)
{
    const HelpSettings d{};
    HelpSettings s;
    s.aimsAloud = in.aimsAloud;
    s.exactSeconds = std::isfinite(in.exactSeconds) ? std::clamp(in.exactSeconds, 10.0f, 1800.0f) : d.exactSeconds;
    s.aimHintSeconds = std::isfinite(in.aimHintSeconds) ? std::clamp(in.aimHintSeconds, 5.0f, 1800.0f) : d.aimHintSeconds;
    return s;
}

inline HelpSettings ReadHelpSettings(const Config& c)
{
    const HelpSettings d{};
    HelpSettings s;
    s.exactSeconds = c.GetFloat("help", "exact_seconds", d.exactSeconds);
    s.aimsAloud = c.GetBool("help", "aims_aloud", d.aimsAloud);
    s.aimHintSeconds = c.GetFloat("help", "aim_hint_seconds", d.aimHintSeconds);
    return Sanitize(s);
}

/// One clue of data/help.tsv.
struct Clue
{
    std::string thread; ///< the flag that marks its thread done (one of Threads)
    std::string fact;   ///< the known fact that marks it read
    std::string place;  ///< a place of the town file by name (tests/test_map.cpp); "" where the town has none
    std::string vague;  ///< the line of level 1; "" while not written
    std::string exact;  ///< the line of level 2; "" while not written
};

/// What help says for a Day.
struct Hint
{
    bool any = false;    ///< false: no clue to point at; no line, no circle
    std::string thread;  ///< the thread of the clue
    std::string fact;    ///< the clue's fact
    std::string place;   ///< where the circle goes
    int level = 1;       ///< 1 vague, 2 exact
    std::string line;    ///< as written at the top of the page of facts
    bool circle = false; ///< the pencil circle on the map at `place` (never when `place` is empty)
};

/// Whether the notebook icon shows now (DESIGN 10.9: once, in the corner): `now` is exact and `before` was not exact
/// about the same clue.
inline bool IconNow(const Hint& before, const Hint& now)
{
    const bool wasExact = before.any && before.level == 2 && before.fact == now.fact;
    return now.any && now.level == 2 && !wasExact;
}

class Clues
{
  public:
    /// The clues from the text of data/help.tsv. On a fault: false, `error` names the line, and none are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        std::vector<Clue> clues;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return Add(clues, cells, number, error); });
        m_clues = ok ? clues : std::vector<Clue>();
        return ok;
    }

    /// The clues of the file at `path`. On a fault the clues before stay as they were.
    bool Load(const char* path, std::string& error)
    {
        std::string text;
        Clues loaded;
        if (!tsv::ReadFile(path, text, error) || !loaded.Parse(text, error))
        {
            return false;
        }
        m_clues = loaded.m_clues;
        return true;
    }

    const std::vector<Clue>& Rows() const
    {
        return m_clues;
    }

    /// The facts of the clues that no entry of `talks` teaches (learn:NAME), in the order of the rows: those that a
    /// thing or a photo has to teach (data/clues.tsv). For the tests of the shipped data.
    std::vector<std::string> Untaught(const talk::Talks& talks) const
    {
        std::vector<std::string> out;
        for (const Clue& c : m_clues)
        {
            if (!talks.Teaches(c.fact))
            {
                out.push_back(c.fact);
            }
        }
        return out;
    }

    /// The open threads she has a clue of, the one of the newest clue first: what the player follows (DESIGN 10.1).
    std::vector<std::string> Followed(const day::Day& day) const
    {
        std::vector<std::string> threads;
        for (auto fact = day.Trail().rbegin(); fact != day.Trail().rend(); ++fact)
        {
            const auto c = std::find_if(m_clues.begin(), m_clues.end(), [&](const Clue& one) { return one.fact == *fact; });
            if (c != m_clues.end() && !day.Has(c->thread) && std::find(threads.begin(), threads.end(), c->thread) == threads.end())
            {
                threads.push_back(c->thread);
            }
        }
        return threads;
    }

    /// The clue help points at for `day`, nullptr for none.
    const Clue* Target(const day::Day& day) const
    {
        for (const std::string& thread : Followed(day))
        {
            for (const Clue& c : m_clues)
            {
                if (c.thread == thread && !day.Knows(c.fact))
                {
                    return &c;
                }
            }
        }
        for (const Clue& c : m_clues)
        {
            if (!day.Has(c.thread) && !day.Knows(c.fact))
            {
                return &c;
            }
        }
        return nullptr;
    }

    /// What help says for `day` after `seconds` without progress.
    Hint For(const day::Day& day, float seconds, const HelpSettings& settings) const
    {
        Hint h;
        const Clue* clue = Target(day);
        if (clue == nullptr)
        {
            return h;
        }
        h.any = true;
        h.thread = clue->thread;
        h.fact = clue->fact;
        h.place = clue->place;
        h.level = seconds >= Sanitize(settings).exactSeconds ? 2 : 1; // NaN compares false: level 1
        const std::string& written = h.level == 2 ? clue->exact : clue->vague;
        h.line = written.empty() ? std::string(1, pages::kPlaceholder) : written;
        h.circle = h.level == 2 && !h.place.empty(); // a clue with no place has nowhere to circle
        return h;
    }

  private:
    static bool Add(std::vector<Clue>& clues, const std::vector<std::string>& cells, int number, std::string& error)
    {
        if (cells.size() != 5)
        {
            return tsv::Fail(error, number, "a clue has five columns split by tabs: thread, fact, place, vague, exact");
        }
        const Clue c{cells[0], cells[1], cells[2], cells[3], cells[4]};
        bool thread = false;
        for (const std::string& t : Threads())
        {
            thread = thread || t == c.thread;
        }
        if (!thread)
        {
            return tsv::Fail(error, number, "the thread " + c.thread + " is not aerial, sea_watch, stair or sora");
        }
        if (!day::IsName(c.fact))
        {
            return tsv::Fail(error, number, "the fact is a name: letters, digits and _");
        }
        const bool startsThread = clues.empty() || clues.back().thread != c.thread;
        for (const Clue& other : clues)
        {
            if (other.fact == c.fact)
            {
                return tsv::Fail(error, number, "the fact " + c.fact + " has a row already");
            }
            if (startsThread && other.thread == c.thread) // the thread was met before, with another one after it
            {
                return tsv::Fail(error, number, "the rows of the thread " + c.thread + " do not stand together");
            }
        }
        clues.push_back(c);
        return true;
    }

    std::vector<Clue> m_clues; ///< in the order of the rows
};

/// The seconds without progress: those given to Update, started again when the Day gains a fact or a flag.
class Stuck
{
  public:
    /// `dt`: the seconds of play since the last call (the session gives none while the notebook is open, a talk runs
    /// or the game is paused); `day` as it stands now.
    void Update(float dt, const day::Day& day)
    {
        // a fact or a flag gained, or a flag the storm took back (scene/Ties.h), which is news too
        if (day.Facts() != m_facts || day.Flags() != m_flags)
        {
            m_facts = day.Facts(); // progress: help is vague again
            m_flags = day.Flags();
            m_seconds = 0.0f;
            return;
        }
        if (dt > 0.0f && std::isfinite(dt))
        {
            m_seconds += dt;
        }
    }

    float Seconds() const
    {
        return m_seconds;
    }

  private:
    std::set<std::string> m_facts; ///< of the Day at the last progress
    std::set<std::string> m_flags;
    float m_seconds = 0.0f;
};

} // namespace dl::help
