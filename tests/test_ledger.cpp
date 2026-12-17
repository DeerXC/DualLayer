// test_ledger.cpp - tests of the rules of the day (no window, no GPU): src/scene/Ledger.h on the table of
// docs/DESIGN.md 3.14 as the town file holds it (tools/map/island/rules.py, cooked by python tools/dlmap.py build).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_ledger.cpp -o test_ledger
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only ledger
// What is checked:
//   1. the table read from data/town.dlt has no problem, and names every thing, fact and result used below
//   2. each rule of 3.14 fires, or leaves the thing as it was, on the facts the design gives: wind (8.6 the awning,
//      8.8 the bunting), radio (8.8), load (8.10), rain (8.6 the candles), tide (8.6 the barrel, 8.9 the quay)
//   3. the causal rule (3.3): an act at noon reaches the evening and the night, an act in the evening reaches the
//      night only, an act in the night reaches neither
//   4. the engine on a small table of its own: the first row that matches decides, a row put in front changes the
//      answer and no code, and every kind of wrong table is found by Problems()
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Ledger.h"
#include "scene/Town.h"

#include <cstdio>
#include <optional>
#include <string>
#include <vector>

namespace
{

using namespace dl;
using ledger::Apply;
using ledger::Facts;
using ledger::Problems;
using ledger::Rule;
using ledger::Table;

const Table& Rules()
{
    static town::TownData data;
    static bool loaded = false;
    if (!loaded)
    {
        std::string error;
        loaded = data.Load(town::kPath, error);
        if (!loaded)
        {
            std::printf("  cannot load %s: %s\n", town::kPath, error.c_str());
        }
    }
    return data.rules;
}

/// The index of `name` in `names`; the size of `names` (an index no row has) when it is missing.
std::size_t IndexOf(const std::vector<std::string>& names, const char* name)
{
    for (std::size_t i = 0; i < names.size(); ++i)
    {
        if (names[i] == name)
        {
            return i;
        }
    }
    std::printf("    the table does not name \"%s\"\n", name);
    return names.size();
}

std::size_t Thing(const char* name)
{
    return IndexOf(Rules().things, name);
}

Facts Fact(const char* name)
{
    const std::size_t i = IndexOf(Rules().facts, name);
    return i < ledger::kMaxFacts ? static_cast<Facts>(1u << i) : 0;
}

std::optional<std::size_t> Result(const char* name)
{
    return IndexOf(Rules().results, name);
}

const std::optional<std::size_t> kAsItWas = std::nullopt;

void TestTheTable()
{
    const Table& t = Rules();
    std::printf("  rules: %zu things, %zu facts, %zu results, %zu rows\n", t.things.size(), t.facts.size(),
                t.results.size(), t.rules.size());
    CHECK(!t.rules.empty());
    const std::vector<std::string> problems = Problems(t);
    for (const std::string& p : problems)
    {
        std::printf("    problem: %s\n", p.c_str());
    }
    CHECK(problems.empty());
}

void TestWind()
{
    const Table& t = Rules();
    const Facts open = Fact("open sky");
    const Facts tied = Fact("tied down");
    CHECK(Apply(t, Thing("a light thing"), open) == Result("blown away"));
    CHECK(Apply(t, Thing("a light thing"), open | tied) == kAsItWas);
    CHECK(Apply(t, Thing("the bunting line"), open) == Result("blown away"));
    CHECK(Apply(t, Thing("the bunting line"), open | tied) == kAsItWas);
    // 8.6: the awning on its wooden pole smashes the window; tied to the iron ring it stays
    CHECK(Apply(t, Thing("the awning"), open) == Result("smashes something"));
    CHECK(Apply(t, Thing("the awning"), open | tied) == kAsItWas);
}

void TestRadio()
{
    const Table& t = Rules();
    // 8.8: the bunting on the aerial's line gives noise; tied to the street lamp instead, the warning is received
    CHECK(Apply(t, Thing("the aerial"), Fact("the aerial's line") | Fact("open sky")) == Result("noise"));
    CHECK(Apply(t, Thing("the aerial"), Fact("open sky")) == Result("received"));
}

void TestLoad()
{
    const Table& t = Rules();
    const Facts load = Fact("bearing a load");
    CHECK(Apply(t, Thing("the timber prop"), load) == Result("broken"));       // 8.10: the stair falls
    CHECK(Apply(t, Thing("a crate of apples"), load) == Result("broken"));     // 8.10: the first try that fails
    CHECK(Apply(t, Thing("the block"), load) == Result("standing"));           // 8.10: the act
    CHECK(Apply(t, Thing("the timber prop"), Fact("open sky")) == kAsItWas); // no weight on it
}

void TestRain()
{
    const Table& t = Rules();
    const Facts open = Fact("open sky");
    const Facts eaves = Fact("under the eaves");
    CHECK(Apply(t, Thing("a candle"), open) == Result("out")); // 8.6: the candles at the church door
    CHECK(Apply(t, Thing("a candle"), eaves) == Result("lit"));
    CHECK(Apply(t, Thing("a lamp under glass"), open) == Result("lit")); // 8.6: the favour
    CHECK(Apply(t, Thing("paper"), open) == Result("soaked"));
    CHECK(Apply(t, Thing("paper"), eaves) == Result("whole"));
}

void TestTide()
{
    const Table& t = Rules();
    const Facts tide = Fact("below the tide line");
    CHECK(Apply(t, Thing("a person"), tide | Fact("open sky")) == Result("flooded")); // 8.9: the stage on the quay
    CHECK(Apply(t, Thing("a person"), Fact("under the eaves")) == kAsItWas);         // 8.9: in the church
    CHECK(Apply(t, Thing("the barrel"), tide) == Result("washed away"));             // 8.6: outside the net loft
    CHECK(Apply(t, Thing("the barrel"), Fact("open sky")) == kAsItWas);              // carried above the line
}

/// One thing at one place: what the state of a moment holds.
struct Placed
{
    std::size_t thing;
    Facts facts;
};

/// What the player did in a moment: the thing at a place made another, or the same at a place of other facts.
struct Act
{
    std::size_t at; ///< an index into the state
    Placed now;
};

/// The state of the next moment before the storm: the earlier state plus the acts (DESIGN 3.3). No history is kept.
std::vector<Placed> Next(std::vector<Placed> state, const std::vector<Act>& acts)
{
    for (const Act& a : acts)
    {
        state[a.at] = a.now;
    }
    return state;
}

/// The night: the table applied to every thing of the evening's state.
std::vector<std::optional<std::size_t>> Night(const std::vector<Placed>& evening)
{
    std::vector<std::optional<std::size_t>> out;
    for (const Placed& p : evening)
    {
        out.push_back(Apply(Rules(), p.thing, p.facts));
    }
    return out;
}

void TestCausalRule()
{
    const Facts open = Fact("open sky");
    const Facts lineOpen = static_cast<Facts>(Fact("the aerial's line") | open);
    constexpr std::size_t kAerial = 0, kDoor = 1; // the places of the state
    const std::vector<Placed> noon = {{Thing("the aerial"), lineOpen}, {Thing("a candle"), open}};
    const Act untie{kAerial, {Thing("the aerial"), open}}; // 8.8: the bunting tied to the street lamp instead
    const Act lamp{kDoor, {Thing("a lamp under glass"), open}}; // 8.6: the candles replaced

    // nothing done: noise and the candles out
    const std::vector<std::optional<std::size_t>> idle = Night(Next(noon, {}));
    CHECK(idle[kAerial] == Result("noise") && idle[kDoor] == Result("out"));

    // an act at noon reaches the evening and the night
    const std::vector<Placed> noonActed = Next(noon, {untie});
    const std::vector<Placed> evening = Next(noonActed, {});
    CHECK(evening[kAerial].facts == open);
    CHECK(Night(evening)[kAerial] == Result("received"));

    // an act in the evening reaches the night, and noon is as it was
    const std::vector<Placed> eveningActed = Next(Next(noon, {}), {lamp});
    CHECK(noon[kDoor].thing == Thing("a candle"));
    CHECK(Night(eveningActed)[kDoor] == Result("lit"));

    // an act in the night reaches neither: Next and Night only run forward, so noon and the evening are made from
    // nothing of the night
    const std::vector<Placed> nightActed = Next(Next(noon, {}), {lamp}); // the lamp put at the door in the night
    CHECK(nightActed[kDoor].thing == Thing("a lamp under glass"));
    CHECK(noon[kDoor].thing == Thing("a candle") && Next(noon, {})[kDoor].thing == Thing("a candle"));
    CHECK(Night(Next(noon, {}))[kDoor] == Result("out"));
}

// ---- the engine on a small table of its own

constexpr std::size_t kPaper = 0, kCandle = 1, kRope = 2; // things (the rope has no row)
constexpr Facts kOpen = 1u << 0, kEaves = 1u << 1, kTide = 1u << 2;
constexpr std::size_t kWashed = 0, kSoaked = 1, kOut = 2; // results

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
        t.facts.resize(ledger::kMaxFacts + 1, "more");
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
    TestTheTable();
    TestWind();
    TestRadio();
    TestLoad();
    TestRain();
    TestTide();
    TestCausalRule();
    TestFirstMatch();
    TestTableIsTheRule();
    TestProblems();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
