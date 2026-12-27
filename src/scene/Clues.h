// Clues.h - the clues that a thing shows (docs/DESIGN.md 8.8 to 8.11): data/clues.tsv says which thing read, which photo
// entered or which thing come close to becomes which known fact. What a person says is in the talks (scene/Talk.h).
// Threading: none. Plain C++, no Windows: tested without a window (tests/test_clues.cpp).
#pragma once

#include "scene/Day.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <map>
#include <optional>
#include <string>
#include <vector>

namespace dl::clue
{

constexpr float kCloseMetres = 4.0f; ///< UNITS: metres on the ground at which a thing is seen for what it is. TUNE: 2 .. 6
constexpr float kLookTurn = 0.44f;   ///< UNITS: radians to either side of the view's middle in which a thing is looked at. TUNE: 0.3 .. 0.6
constexpr float kLookSeconds = 1.2f; ///< the look it takes before the notebook has it. TUNE: 0.8 .. 2

enum class By
{
    Read,
    Photo,
    Near
};

struct Clue
{
    std::string fact;
    By by = By::Read;
    std::string name; ///< of the thing or the photo
    std::string until; ///< a flag from which it is no longer there to be seen; empty: always
    std::optional<day::Moment> moment; ///< the only moment that shows it; none: any
    std::string after; ///< a flag or a known fact from which on it is seen; empty: from the start
};

/// How long she has looked at each thing without looking away.
/// WHY: by nearness alone the notebook wrote down a thing that stood behind her, or told it before the player had seen it.
class Looks
{
  public:
    /// Called once a frame for a thing; true from kLookSeconds of one look on.
    bool Held(const std::string& thing, bool seen, float dt)
    {
        float& seconds = m_seconds[thing];
        seconds = seen ? seconds + dt : 0.0f;
        return seconds >= kLookSeconds;
    }

  private:
    std::map<std::string, float> m_seconds;
};

class Clues
{
  public:
    /// Reads the table; false with the line's fault in `error`, and nothing is changed.
    bool Parse(const std::string& table, std::string& error)
    {
        std::vector<Clue> rows;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return Add(rows, cells, number, error); });
        if (ok)
        {
            m_rows = rows;
        }
        return ok;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    const std::vector<Clue>& All() const
    {
        return m_rows;
    }

    /// What `day` learns by now, in the moment `now`, as it is written into it: from the thing `read` in this frame (empty: none), from the
    /// photos entered, and from the things that `isNear` (a name to a bool) says she has looked at from near. Gives back the new facts.
    template <typename NearFn>
    std::vector<std::string> Learn(day::Day& day, day::Moment now, const std::string& read, NearFn isNear) const
    {
        std::vector<std::string> out;
        for (const Clue& c : m_rows)
        {
            const bool early = !c.after.empty() && !day.Has(c.after) && !day.Knows(c.after);
            if (early || day.Knows(c.fact) || (!c.until.empty() && day.Has(c.until)) || (c.moment && *c.moment != now))
            {
                continue;
            }
            const bool shown = c.by == By::Read ? c.name == read : c.by == By::Photo ? day.Entered(c.name) : isNear(c.name);
            if (shown && day.Learn(c.fact))
            {
                out.push_back(c.fact);
            }
        }
        return out;
    }

  private:
    static bool Add(std::vector<Clue>& rows, const std::vector<std::string>& cells, int number, std::string& error)
    {
        if (cells.size() < 2 || cells.size() > 5)
        {
            return tsv::Fail(error, number, "a row has two to five columns: fact, shown, until, moment, after");
        }
        if (!day::IsName(cells[0]))
        {
            return tsv::Fail(error, number, "fact is not a name: " + cells[0]);
        }
        const std::size_t colon = cells[1].find(':');
        const std::string word = cells[1].substr(0, colon);
        Clue c;
        c.fact = cells[0];
        c.name = colon == std::string::npos ? std::string() : cells[1].substr(colon + 1);
        if ((word != "read" && word != "photo" && word != "near") || c.name.empty())
        {
            return tsv::Fail(error, number, "shown is read:THING, photo:ID or near:THING");
        }
        c.by = word == "read" ? By::Read : word == "photo" ? By::Photo : By::Near;
        if (c.by == By::Photo && std::find(day::Photos().begin(), day::Photos().end(), c.name) == day::Photos().end())
        {
            return tsv::Fail(error, number, "no photo " + c.name);
        }
        if (cells.size() >= 3)
        {
            c.until = cells[2];
            if (!day::IsName(c.until))
            {
                return tsv::Fail(error, number, "until is not a flag: " + c.until);
            }
        }
        if (cells.size() >= 4 && !cells[3].empty())
        {
            day::Moment moment{};
            if (!day::MomentOf(cells[3], moment))
            {
                return tsv::Fail(error, number, "moment is night, noon or evening: " + cells[3]);
            }
            c.moment = moment;
        }
        if (cells.size() == 5)
        {
            c.after = cells[4];
            if (!day::IsName(c.after))
            {
                return tsv::Fail(error, number, "after is not a flag or a fact: " + c.after);
            }
        }
        rows.push_back(c);
        return true;
    }

    std::vector<Clue> m_rows;
};

} // namespace dl::clue
