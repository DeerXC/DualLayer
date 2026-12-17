// test_ledger.cpp - tests of the engine of a table of rules (no window, no GPU, no town file): src/scene/Ledger.h,
// docs/DESIGN.md 3.14.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_ledger.cpp -o test_ledger
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only ledger
// The table is a small one made here (paper and a candle, three facts of a place). What is checked:
//   1. the table has no problem
//   2. need and forbid: every combination of the three facts gives what an oracle written another way (nested
//      conditions, not a table) says
//   3. the first row that matches decides, and a thing that no row matches is as it was
//   4. the table is the rule: a row put in front changes the answer and no code
//   5. every kind of wrong table is found by Problems(), by name, and the right table is not blamed
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Ledger.h"

#include <cstdio>
#include <optional>
#include <string>
#include <vector>

namespace
{

using namespace dl::ledger;

constexpr std::size_t kPaper = 0, kCandle = 1, kRope = 2; // things (the rope has no row)
constexpr Facts kOpen = 1u << 0, kEaves = 1u << 1, kTide = 1u << 2;
constexpr std::size_t kWashed = 0, kSoaked = 1, kOut = 2; // results
constexpr int kPlaces = 8;                                // every combination of the three facts

Table Small()
{
    Table t;
    t.things = {"paper", "candle", "rope"};
    t.facts = {"open sky", "under the eaves", "below the tide line"};
    t.results = {"washed away", "soaked", "out"};
    t.rules = {
        {kPaper, kTide, 0, kWashed},
        {kPaper, kOpen, kEaves, kSoaked},
        {kCandle, kOpen, kEaves, kOut},
        {kCandle, kTide, 0, kOut},
    };
    return t;
}

std::optional<std::size_t> PaperOracle(Facts f)
{
    if ((f & kTide) != 0)
    {
        return kWashed;
    }
    if ((f & kOpen) != 0 && (f & kEaves) == 0)
    {
        return kSoaked;
    }
    return std::nullopt;
}

std::optional<std::size_t> CandleOracle(Facts f)
{
    const bool rained = (f & kOpen) != 0 && (f & kEaves) == 0;
    return rained || (f & kTide) != 0 ? std::optional<std::size_t>(kOut) : std::nullopt;
}

bool Mentions(const std::vector<std::string>& problems, const char* words)
{
    for (const std::string& p : problems)
    {
        if (p.find(words) != std::string::npos)
        {
            return true;
        }
    }
    return false;
}

void TestTable()
{
    const std::vector<std::string> problems = Problems(Small());
    for (const std::string& p : problems)
    {
        std::printf("    problem: %s\n", p.c_str());
    }
    CHECK(problems.empty());
}

void TestNeedAndForbid()
{
    const Table t = Small();
    int wrong = 0;
    for (int i = 0; i < kPlaces; ++i)
    {
        const Facts f = static_cast<Facts>(i);
        wrong += Apply(t, kPaper, f) == PaperOracle(f) ? 0 : 1;
        wrong += Apply(t, kCandle, f) == CandleOracle(f) ? 0 : 1;
    }
    CHECK(wrong == 0);
}

void TestFirstMatch()
{
    const Table t = Small();
    CHECK(Apply(t, kPaper, kOpen | kTide) == kWashed); // rows 0 and 1 both match: the first decides
    CHECK(Apply(t, kPaper, kOpen) == kSoaked);
    CHECK(!Apply(t, kPaper, kOpen | kEaves).has_value()); // forbidden: as it was
    CHECK(!Apply(t, kRope, kOpen | kTide).has_value());   // no row for the thing: as it was
}

void TestTableIsTheRule()
{
    Table t = Small();
    t.rules.insert(t.rules.begin(), Rule{kPaper, kOpen, 0, kOut});
    CHECK(Apply(t, kPaper, kOpen | kTide) == kOut);
    CHECK(Apply(t, kCandle, kTide) == kOut); // the other rows are as they were
    CHECK(Apply(Small(), kPaper, kOpen | kTide) == kWashed);
}

/// The small table with one defect, and the words that must be found for it.
struct Defect
{
    const char* name;
    Table table;
    const char* says;
};

void TestProblems()
{
    const Table base = Small();
    std::vector<Defect> defects;
    {
        Table t = base;
        t.rules[0].forbid = kTide;
        defects.push_back({"need and forbid overlap", t, "needed and forbidden"});
    }
    {
        Table t = base;
        t.rules.push_back(Rule{kPaper, kTide | kEaves, 0, kSoaked}); // rule 0 matches wherever it does
        defects.push_back({"a narrower row after a wider one", t, "never be reached"});
    }
    {
        Table t = base;
        t.rules.push_back(Rule{3, 0, 0, kOut});
        defects.push_back({"a thing with no name", t, "thing the table does not name"});
    }
    {
        Table t = base;
        t.rules.push_back(Rule{kRope, 0, 0, 3});
        defects.push_back({"a result with no name", t, "result the table does not name"});
    }
    {
        Table t = base;
        t.rules.push_back(Rule{kRope, 1u << 3, 0, kOut});
        defects.push_back({"a fact with no name", t, "fact the table does not name"});
    }
    {
        Table t = base;
        t.facts.resize(kMaxFacts + 1, "more");
        defects.push_back({"more facts than bits", t, "more facts"});
    }
    int notFound = 0;
    for (const Defect& d : defects)
    {
        const std::vector<std::string> p = Problems(d.table);
        if (!Mentions(p, d.says))
        {
            ++notFound;
            std::printf("    not found: %s (looking for \"%s\", %zu problems)\n", d.name, d.says, p.size());
        }
    }
    CHECK(notFound == 0);
    CHECK(Problems(base).empty());
}

} // namespace

int main()
{
    TestTable();
    TestNeedAndForbid();
    TestFirstMatch();
    TestTableIsTheRule();
    TestProblems();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
