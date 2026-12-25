// Aims.h - what Nagi is about, in her own words (docs/DESIGN.md 10.1): one line for each stretch of the game, from data/aims.tsv.
// She says it once as it changes; from then on it is the first line of the notebook. It says why she goes, never what to do there.
// Which:  the opening names it by a step (props aim=NAME in data/beats.tsv); from the first photo on it is the first row whose
//         conditions hold for the day, so a save, a chapter and a return all give the same one without a record of their own.
// Stuck:  the opening and the first photo have no help of the notebook yet (scene/Help.h begins with the copied names). There a row
//         has a second line, said once after kStuck seconds with the same aim.
// Rejected: a mark in the world or on the screen's edge, because the player then follows the mark and no longer looks at the town.
// Plain C++, no Windows: tested without a window (tests/test_aims.cpp).
// UNITS: seconds.
#pragma once

#include "scene/Day.h"
#include "scene/Tsv.h"

#include <sstream>
#include <string>
#include <vector>

namespace dl::aim
{

inline constexpr float kStuck = 90.0f; ///< with one aim before its second line. TUNE: 60 .. 180
inline constexpr char kByStep[] = "step"; ///< the condition of a row that only a step of the opening names

struct Aim
{
    std::string name;
    std::vector<std::string> when; ///< all of them hold: noon, evening, night, a flag, a known fact, or THING=PLACE where it stands, each with ! for not
    std::string line;
    std::string stuck; ///< "" for a row without one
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

    /// A step of the opening names the aim. False: no such row.
    bool Name(const std::string& name)
    {
        for (const Aim& a : m_aims)
        {
            if (a.name == name)
            {
                m_named = name;
                return true;
            }
        }
        return false;
    }

    /// The aim of now, nullptr for none. `opening`: only what a step has named counts.
    const Aim* Now(const day::Day& day, day::Moment moment, bool opening) const
    {
        for (const Aim& a : m_aims)
        {
            const bool step = a.when.size() == 1 && a.when.front() == kByStep;
            if (opening ? a.name == m_named : !step && Holds(a, day, moment))
            {
                return &a;
            }
        }
        return nullptr;
    }

    /// Once a frame while she is free to go. What she says now: the line of a new aim, or its second line; "" for nothing.
    std::string Update(float dt, const day::Day& day, day::Moment moment, bool opening)
    {
        const Aim* now = Now(day, moment, opening);
        const std::string name = now != nullptr ? now->name : std::string();
        if (name != m_said)
        {
            m_said = name;
            m_for = 0.0f;
            return now != nullptr ? now->line : std::string();
        }
        const float before = m_for;
        m_for += dt;
        return now != nullptr && before < kStuck && m_for >= kStuck ? now->stuck : std::string();
    }

    /// A new game or another one goes on: its aim is said anew.
    void Restart()
    {
        m_named.clear();
        m_said.clear();
        m_for = 0.0f;
    }

  private:
    std::vector<Aim> m_aims;
    std::string m_named; ///< by the last step
    std::string m_said;
    float m_for = 0.0f; ///< since it was said

    static bool Holds(const Aim& a, const day::Day& day, day::Moment moment)
    {
        for (const std::string& c : a.when)
        {
            const bool no = c.front() == '!';
            const std::string name = no ? c.substr(1) : c;
            day::Moment at = day::Moment::Night;
            const std::size_t is = name.find('=');
            const bool yes = is != std::string::npos   ? day.Where(name.substr(0, is), moment) == name.substr(is + 1)
                             : day::MomentOf(name, at) ? at == moment
                                                       : day.Has(name) || day.Knows(name);
            if (yes == no)
            {
                return false;
            }
        }
        return true;
    }

    static bool Add(std::vector<Aim>& aims, const std::vector<std::string>& cells, int number, std::string& error)
    {
        if (cells.size() != 4 || !day::IsName(cells[0]) || cells[1].empty() || cells[2].empty())
        {
            return tsv::Fail(error, number, "an aim has four columns split by tabs: name, when, line, stuck (may be empty)");
        }
        Aim a{cells[0], {}, cells[2], cells[3]};
        std::istringstream words(cells[1]);
        for (std::string w; words >> w;)
        {
            const std::string name = w.front() == '!' ? w.substr(1) : w;
            const std::size_t is = name.find('=');
            if (!day::IsName(name.substr(0, is)) || (is != std::string::npos && !day::IsName(name.substr(is + 1))))
            {
                return tsv::Fail(error, number, "a condition is a name, or THING=PLACE, with ! before it for not");
            }
            a.when.push_back(w);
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
