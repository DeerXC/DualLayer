// Aims.h - what Nagi is about, in her own words (docs/DESIGN.md 10.1): one line for each stretch of the game, from data/aims.tsv.
// She says it once as it changes; from then on it is the first line of the notebook. It says why she goes, never what to do there.
// Which:  the first row whose conditions hold for the day, so a save, a chapter and a return all give the same one without a record of
//         their own. The rows of the thread that the player follows, the one of the clue found last (help::Clues::Followed), go before
//         the order of the table: whoever has read Suzu's letters is about Suzu, whatever comes first in the table.
// Stuck:  a row may have a second line, said once after [help] aim_hint_seconds with the same aim and nothing found: the hint, and with it the photo or the
//         place she thinks of. WHY not with the first: after a try in vain it told the answer before the player had looked for one.
// Rejected: a mark in the world or on the screen's edge, because the player then follows the mark and no longer looks at the town.
// Plain C++, no Windows: tested without a window (tests/test_aims.cpp).
// UNITS: seconds.
#pragma once

#include "scene/Day.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <string>
#include <vector>

namespace dl::aim
{

struct Aim
{
    std::string name;
    std::string thread; ///< the thread of data/help.tsv that it is about; "" for none
    std::vector<std::string> when; ///< all of them hold: noon, evening, night, a flag, a known fact, or THING=PLACE where it stands, each with ! for not
    std::string line;
    std::string stuck; ///< "" for a row without one
    std::string photo; ///< the photo she thinks of with the second line, shown beside it; "" for none
    std::string shot;  ///< the place she names, a shot of data/ending.tsv that is seen as she says the second line; "" for none
};

class Aims
{
  public:
    /// The rows of data/aims.tsv. On a fault: false, `error` names the line, and what was read before stays.
    bool Parse(const std::string& table, std::string& error)
    {
        std::vector<Aim> aims;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return Add(aims, cells, number, error); });
        if (ok)
        {
            m_aims = std::move(aims);
        }
        return ok;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    const std::vector<Aim>& Rows() const
    {
        return m_aims;
    }

    /// The aim of now, nullptr for none. `followed`: the open threads she has a clue of, the newest first.
    const Aim* Now(const day::Day& day, day::Moment moment, const std::vector<std::string>& followed) const
    {
        for (const std::string& thread : followed)
        {
            if (const Aim* a = First(day, moment, &thread); a != nullptr)
            {
                return a;
            }
        }
        return First(day, moment, nullptr);
    }

    /// UNITS: seconds with one aim, and nothing found, before its second line.
    void SetHintAfter(float seconds)
    {
        m_hintAfter = seconds;
    }

    /// Once a frame while she is free to go. What she says now: the line of a new aim, or its second line; "" for nothing.
    std::string Update(float dt, const day::Day& day, day::Moment moment, const std::vector<std::string>& followed)
    {
        const Aim* now = Now(day, moment, followed);
        const std::string name = now != nullptr ? now->name : std::string();
        if (name != m_said)
        {
            m_said = name;
            m_for = 0.0f;
            m_hinted = false;
            return now != nullptr ? now->line : std::string();
        }
        const std::size_t found = day.Facts().size() + day.Flags().size();
        m_for = found != m_found ? 0.0f : m_for; // whoever finds something is not stuck
        m_found = found;
        const float before = m_for;
        m_for += dt;
        if (now == nullptr || m_hinted || before >= m_hintAfter || m_for < m_hintAfter)
        {
            return {};
        }
        m_hinted = true;
        return now->stuck;
    }

    /// A new game or another one goes on: its aim is said anew.
    void Restart()
    {
        m_said.clear();
        m_for = 0.0f;
    }

  private:
    std::vector<Aim> m_aims;
    std::string m_said;
    float m_for = 0.0f;       ///< UNITS: seconds since it was said, or since something was found
    float m_hintAfter = 60.0f; ///< UNITS: seconds: [help] aim_hint_seconds
    std::size_t m_found = 0;  ///< the facts and the flags of the day at that time
    bool m_hinted = false;    ///< the second line was said

    /// The first row that holds, of one thread or (`thread` null) of all.
    const Aim* First(const day::Day& day, day::Moment moment, const std::string* thread) const
    {
        const auto a = std::find_if(m_aims.begin(), m_aims.end(), [&](const Aim& one)
                                    { return (thread == nullptr || one.thread == *thread) && day::Holds(one.when, day, moment); });
        return a != m_aims.end() ? &*a : nullptr;
    }

    static bool Add(std::vector<Aim>& aims, const std::vector<std::string>& cells, int number, std::string& error)
    {
        if (cells.size() < 5 || cells.size() > 7 || !day::IsName(cells[0]) || (cells[1] != "-" && !day::IsName(cells[1])) || cells[2].empty() || cells[3].empty())
        {
            return tsv::Fail(error, number, "an aim has five columns split by tabs: name, thread (- for none), when, line, stuck (may be empty), and a photo and a shot, or neither");
        }
        Aim a{cells[0], cells[1] == "-" ? std::string() : cells[1], {}, cells[3], cells[4], cells.size() > 5 ? cells[5] : std::string(), cells.size() > 6 ? cells[6] : std::string()};
        if (!a.photo.empty() && std::find(day::Photos().begin(), day::Photos().end(), a.photo) == day::Photos().end())
        {
            return tsv::Fail(error, number, "there is no photo " + a.photo);
        }
        if (a.stuck.empty() && !(a.photo.empty() && a.shot.empty()))
        {
            return tsv::Fail(error, number, "a photo and a shot come with the second line, and there is none");
        }
        if (!day::ReadConditions(cells[2], a.when))
        {
            return tsv::Fail(error, number, "a condition is a name, or THING=PLACE, with ! before it for not");
        }
        for (const Aim& other : aims)
        {
            if (other.name == a.name)
            {
                return tsv::Fail(error, number, "the aim " + a.name + " is there already");
            }
        }
        aims.push_back(a);
        return true;
    }
};

} // namespace dl::aim
