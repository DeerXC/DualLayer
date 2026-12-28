// Aims.h - what Nagi is about, in her own words (docs/DESIGN.md 10.1): one line for each stretch of the game, from data/aims.tsv.
// It is the first line of the notebook and is never said aloud: a question of hers or what she cannot let go of, not the next step.
// Which:  the first row whose conditions hold for the day, so a save, a chapter and a return all give the same one without a record of
//         their own. The rows of the thread that the player follows, the one of the clue found last (help::Clues::Followed), go before
//         the order of the table: whoever has read Suzu's letters is about Suzu, whatever comes first in the table.
// Rejected: the line said as it changes, and a hint said after a minute, because the player then did what she had said.
// Rejected: a mark in the world or on the screen's edge, because the player then follows the mark and no longer looks at the town.
// Plain C++, no Windows: tested without a window (tests/test_aims.cpp).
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

  private:
    std::vector<Aim> m_aims;

    /// The first row that holds, of one thread or (`thread` null) of all.
    const Aim* First(const day::Day& day, day::Moment moment, const std::string* thread) const
    {
        const auto a = std::find_if(m_aims.begin(), m_aims.end(), [&](const Aim& one)
                                    { return (thread == nullptr || one.thread == *thread) && day::Holds(one.when, day, moment); });
        return a != m_aims.end() ? &*a : nullptr;
    }

    static bool Add(std::vector<Aim>& aims, const std::vector<std::string>& cells, int number, std::string& error)
    {
        if (cells.size() != 4 || !day::IsName(cells[0]) || (cells[1] != "-" && !day::IsName(cells[1])) || cells[2].empty() || cells[3].empty())
        {
            return tsv::Fail(error, number, "an aim has four columns split by tabs: name, thread (- for none), when, line");
        }
        Aim a{cells[0], cells[1] == "-" ? std::string() : cells[1], {}, cells[3]};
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
