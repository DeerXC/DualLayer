// Ledger.h - the engine of a table of rules (docs/DESIGN.md 3.14, 12.1): a later state is worked out from an earlier
// one, and no history is kept.
// Rule:      a row says: this thing, at a place that has all the facts of `need` and none of `forbid`, gives this
//            result. The first row that matches decides; a thing that no row matches is as it was. The same thing at
//            the same place gives the same result, whatever else happened and in whatever order.
// Table:     the rules are data, and so are the names of the things, the facts and the results: a row refers to them by
//            index. A new case is a new row here; what shows its result in the town is
//            code (scene/Ties.h kKept). Problems() reads a table back for rows that can
//            never match and names the table does not have.
// The table of the day is written from tools/map/island/rules.py into the town file (scene/Town.h `rules`). The
// return to the night asks it for the aerial (scene/Ties.h Storm); tests/test_ledger.cpp checks it on that table and on a
// small one of its own. Plain data, no Windows, no Direct3D.
#pragma once

#include <cstddef>
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace dl::ledger
{

/// Facts about a place, as bit flags: bit i is the fact `Table::facts[i]`.
using Facts = std::uint8_t;
inline constexpr std::size_t kMaxFacts = 8; ///< the bits of Facts

/// One row: thing `thing`, at a place that has all the facts of `need` and none of `forbid`, gives `result`.
struct Rule
{
    std::size_t thing; ///< an index into Table::things
    Facts need;
    Facts forbid;
    std::size_t result; ///< an index into Table::results
};

struct Table
{
    std::vector<std::string> things;
    std::vector<std::string> facts; ///< at most kMaxFacts
    std::vector<std::string> results;
    std::vector<Rule> rules;
};

/// The result for `thing` at a place with `facts`: the first row that matches decides. Empty when no row matches: the
/// thing is as it was.
inline std::optional<std::size_t> Apply(const Table& t, std::size_t thing, Facts facts)
{
    for (const Rule& r : t.rules)
    {
        if (r.thing == thing && (facts & r.need) == r.need && (facts & r.forbid) == 0)
        {
            return r.result;
        }
    }
    return std::nullopt;
}

/// Reads a table back. Every problem is a sentence; an empty list is a table that can be used (tests/test_ledger.cpp). WHY: the table is data,
/// so a wrong row must be found by a test and by the tool that writes it, before a player meets a rule that never
/// applies.
inline std::vector<std::string> Problems(const Table& t)
{
    std::vector<std::string> out;
    if (t.facts.size() > kMaxFacts)
    {
        out.push_back("more facts than the bits of Facts");
    }
    const unsigned named = t.facts.size() >= kMaxFacts ? 0xFFu : (1u << t.facts.size()) - 1u; // the bits with a name
    for (std::size_t i = 0; i < t.rules.size(); ++i)
    {
        const Rule& r = t.rules[i];
        const std::string row = "rule " + std::to_string(i) + ": ";
        if (r.thing >= t.things.size())
        {
            out.push_back(row + "a thing the table does not name");
        }
        if (r.result >= t.results.size())
        {
            out.push_back(row + "a result the table does not name");
        }
        if (((r.need | r.forbid) & ~named) != 0)
        {
            out.push_back(row + "a fact the table does not name");
        }
        if ((r.need & r.forbid) != 0)
        {
            out.push_back(row + "a fact that is needed and forbidden at once: it can never match");
        }
        // a row is dead when an earlier row of the same thing matches wherever it matches
        for (std::size_t j = 0; j < i; ++j)
        {
            const Rule& e = t.rules[j];
            if (e.thing == r.thing && (e.need & r.need) == e.need && (e.forbid & r.forbid) == e.forbid &&
                (e.need & e.forbid) == 0)
            {
                out.push_back(row + "it can never be reached: rule " + std::to_string(j) +
                              " matches wherever this one does");
                break;
            }
        }
    }
    return out;
}

} // namespace dl::ledger
