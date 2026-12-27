// Homes.h - the houses of the people on the list of names (docs/DESIGN.md 3.11): who lives behind which door, and what a knock
// brings, from data/homes.tsv. A name on the list gets a door and a voice; at night the door shows whether the name is saved.
// Knock:  at noon somebody answers from inside, unless all of the house are out in the town; in the evening the house is empty, as all are at the festival; in the storm
//         night it is silent until the flag that saves the household is set, and then somebody answers.
//         A saved house whose people stand elsewhere on the island has its light on and nobody in.
// Lit:    the windows, in the night only and by the same flag: a lit window means that something was saved (DESIGN 10.7).
// Flag:   taken from the parsed list (data/lost.tsv) as the table is read. Rejected: a column of its own here, because the
//         same fact in two files can come to differ. One household has one flag, so a house is never half saved.
// Doors:  where a door and its windows stand: scene/HomeDoors.h.
// Rejected: rows of data/talk.tsv, because a talk needs a person in the picture, and here nobody is seen.
// Plain C++, no Windows: tested without a window (tests/test_homes.cpp).
#pragma once

#include "scene/Day.h"
#include "scene/NotebookPages.h"
#include "scene/Tsv.h"

#include <string>
#include <utility>
#include <vector>

namespace dl::home
{

inline constexpr char kOut[] = "none.noon";     ///< the row of the caption for a house whose people are out in the town at noon
inline constexpr char kEmpty[] = "none.evening"; ///< the row of the caption for a house whose people are out
inline constexpr char kSilent[] = "none.night";  ///< the row of the caption for a house of the lost
inline constexpr char kAway[] = "none.saved";   ///< the row of the caption for a saved house whose people are still out

struct Home
{
    std::string door;                ///< who answers: a person of data/lost.tsv; the house goes by this name
    std::vector<std::string> others; ///< who else lives there
    std::string noon;
    std::string saved; ///< the line in the night once the flag is set; empty: nobody is in
    std::string flag;  ///< of everyone in the house, from data/lost.tsv
};

/// What a knock brings.
struct Answer
{
    std::string who; ///< the key of the person who speaks; "" for a caption
    std::string line;
};

class Homes
{
  public:
    /// The rows of data/homes.tsv, everyone in them checked against the parsed list `lost` (pages::Pages::LostRows). On a
    /// fault: false, `error` names the line, and what was read before stays.
    bool Parse(const std::string& table, const std::vector<pages::Lost>& lost, std::string& error)
    {
        Homes read;
        if (!tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                          { return read.Add(cells, number, lost, error); }))
        {
            return false;
        }
        for (const auto& [caption, row] : {std::pair{&read.m_out, kOut}, std::pair{&read.m_empty, kEmpty}, std::pair{&read.m_silent, kSilent}, std::pair{&read.m_away, kAway}})
        {
            if (caption->empty())
            {
                error = std::string("no row ") + row;
                return false;
            }
        }
        *this = std::move(read);
        return true;
    }

    bool Load(const char* path, const std::vector<pages::Lost>& lost, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, lost, error);
    }

    const std::vector<Home>& Rows() const
    {
        return m_homes;
    }

    /// The house whose door is `person`'s; nullptr for none. Who else lives there has no door, so no house is found twice.
    const Home* Find(const std::string& person) const
    {
        for (const Home& h : m_homes)
        {
            if (h.door == person)
            {
                return &h;
            }
        }
        return nullptr;
    }

    Answer Knock(const Home& home, day::Moment moment, const day::Day& day) const
    {
        if (moment == day::Moment::Evening)
        {
            return {"", m_empty};
        }
        if (moment == day::Moment::Noon)
        {
            return home.noon.empty() ? Answer{"", m_out} : Said(home, home.noon);
        }
        if (!day.Has(home.flag))
        {
            return {"", m_silent};
        }
        return home.saved.empty() ? Answer{"", m_away} : Said(home, home.saved);
    }

    /// Whether the windows are lit. By day they stay dark, so that light in a window keeps its one meaning.
    static bool Lit(const Home& home, day::Moment moment, const day::Day& day)
    {
        return moment == day::Moment::Night && day.Has(home.flag);
    }

  private:
    std::vector<Home> m_homes;
    std::string m_out;
    std::string m_empty;
    std::string m_silent;
    std::string m_away;

    bool Add(const std::vector<std::string>& cells, int number, const std::vector<pages::Lost>& lost, std::string& error)
    {
        const bool shared = !cells.empty() && (cells[0] == kOut || cells[0] == kEmpty || cells[0] == kSilent || cells[0] == kAway);
        if (cells.size() != 4 || (shared && cells[2].empty()))
        {
            return tsv::Fail(error, number,
                             "a home has four columns split by tabs: door, others, noon, saved night (all but the door may be empty)");
        }
        if (shared)
        {
            std::string& caption = cells[0] == kOut ? m_out : cells[0] == kEmpty ? m_empty : cells[0] == kSilent ? m_silent : m_away;
            if (!caption.empty() || !cells[1].empty() || !cells[3].empty())
            {
                return tsv::Fail(error, number, cells[0] + " is one row with its caption in the third column alone");
            }
            caption = cells[2];
            return true;
        }
        Home home{cells[0], tsv::Words(cells[1]), cells[2], cells[3], ""};
        std::vector<std::string> people = home.others;
        people.insert(people.begin(), home.door);
        for (std::size_t i = 0; i < people.size(); ++i)
        {
            const std::string& person = people[i];
            const std::string flag = FlagOf(person, lost);
            if (flag.empty())
            {
                return tsv::Fail(error, number, "no person \"" + person + "\" in data/lost.tsv");
            }
            if (i > 0 && flag != home.flag)
            {
                return tsv::Fail(error, number, person + " is saved by " + flag + ", " + home.door + " by " + home.flag);
            }
            home.flag = flag;
            bool housed = false;
            for (std::size_t k = 0; k < i; ++k)
            {
                housed = housed || people[k] == person;
            }
            for (const Home& other : m_homes)
            {
                housed = housed || other.door == person;
                for (const std::string& o : other.others)
                {
                    housed = housed || o == person;
                }
            }
            if (housed)
            {
                return tsv::Fail(error, number, person + " has a home already");
            }
        }
        m_homes.push_back(std::move(home));
        return true;
    }

    /// `line` of the house: after "sawa: " it is said by sawa, who lives there too, else by the one whose door it is.
    static Answer Said(const Home& home, const std::string& line)
    {
        for (const std::string& other : home.others)
        {
            if (line.starts_with(other + ": "))
            {
                return {other, line.substr(other.size() + 2)};
            }
        }
        return {home.door, line};
    }

    static std::string FlagOf(const std::string& person, const std::vector<pages::Lost>& lost)
    {
        for (const pages::Lost& l : lost)
        {
            if (l.person == person)
            {
                return l.flag;
            }
        }
        return "";
    }
};

} // namespace dl::home
