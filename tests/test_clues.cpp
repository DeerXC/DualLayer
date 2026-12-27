// test_clues.cpp - the clues that a thing shows (src/scene/Clues.h, data/clues.tsv; no window, no GPU).
// What is checked:
//   1. the rows; each fault refused with its line, nothing changed
//   2. a thing read, a photo entered and a thing come close to teach their fact once, and nothing else does
//   3. the real table: every fact has its line in data/facts.tsv, and every clue that help leads to or a talk asks for (data/help.tsv,
//      data/talk.tsv) can be learned in the game as it is: from a thing of data/town.dlt, a photo with a place, or a talk
// Returns 1 when a check fails.
#include "check.h"
#include "scene/Clues.h"
#include "scene/Help.h"
#include "scene/NotebookPages.h"
#include "scene/PhotoSpots.h"
#include "scene/Talk.h"
#include "scene/Town.h"

#include <algorithm>
#include <cstdio>

namespace
{

using dl::clue::Clues;

void TestRows()
{
    Clues c;
    std::string error;
    CHECK(c.Parse("# a note\n\na\tread:the paper\nb\tphoto:N2\nb\tnear:the pole\n", error) && c.All().size() == 3);
    CHECK(c.All()[0].name == "the paper" && c.All()[2].by == dl::clue::By::Near);
    for (const char* bad : {"a\n", "a b\tread:x\n", "a\tread:\n", "a\tread\n", "a\tsmell:x\n", "a\tphoto:X9\n", "a\tread:x\tb c\n", "a\tread:x\tb\tc\n", "a\tread:x\tb\tnoon\td e\n", "a\tread:x\tb\tnoon\td\te\n"})
    {
        CHECK(!c.Parse(bad, error) && error.find("line 1:") == 0 && c.All().size() == 3);
    }
}

void TestLearn()
{
    Clues c;
    std::string error;
    CHECK(c.Parse("a\tread:paper\nb\tphoto:N2\nc\tnear:pole\n", error));
    dl::day::Day day;
    const auto nowhere = [](const std::string&) { return false; };
    CHECK(c.Learn(day, dl::day::Moment::Noon, "", nowhere).empty() && c.Learn(day, dl::day::Moment::Noon, "board", nowhere).empty());
    CHECK(c.Learn(day, dl::day::Moment::Noon, "paper", nowhere) == std::vector<std::string>{"a"} && day.Knows("a"));
    CHECK(c.Learn(day, dl::day::Moment::Noon, "paper", nowhere).empty()); // once
    day.Enter("N2");
    CHECK(c.Learn(day, dl::day::Moment::Noon, "", [](const std::string& name) { return name == "pole"; }) == (std::vector<std::string>{"b", "c"}));
    // until: the stage is empty once the flag is set
    CHECK(c.Parse("dress\tphoto:N2\tsung\n", error));
    dl::day::Day after;
    after.Enter("N2");
    after.Set("sung");
    CHECK(c.Learn(after, dl::day::Moment::Noon, "", nowhere).empty() && c.Learn(day, dl::day::Moment::Noon, "", nowhere).size() == 1);
    // moment: the pole is the same thing in the evening, and tells it at noon alone
    CHECK(c.Parse("tied\tnear:pole\tmended\tnoon\n", error));
    dl::day::Day walked;
    const auto here = [](const std::string&) { return true; };
    CHECK(c.Learn(walked, dl::day::Moment::Evening, "", here).empty() && !walked.Knows("tied"));
    CHECK(c.Learn(walked, dl::day::Moment::Noon, "", here) == std::vector<std::string>{"tied"});
    // after: not looked at before the flag or the fact is there
    CHECK(c.Parse("open\tnear:candles\tlit\t\tsaved\n", error));
    dl::day::Day early;
    CHECK(c.Learn(early, dl::day::Moment::Night, "", here).empty());
    early.Learn("saved");
    CHECK(c.Learn(early, dl::day::Moment::Night, "", here) == std::vector<std::string>{"open"});
}

void TestReal()
{
    Clues c;
    dl::pages::Pages pages;
    dl::help::Clues help;
    dl::talk::Talks talks;
    std::string error;
    CHECK(c.Load("data/clues.tsv", error) && !c.All().empty());
    CHECK(help.Load("data/help.tsv", error));
    CHECK(talks.Load("data/people.tsv", "data/talk.tsv", error));
    CHECK(pages.Load("data/lost.tsv", "data/facts.tsv", talks, error));
    // WHY the town and the photos: a table can name a thing that the map does not have. The game then asks for a clue that nobody
    // can find, and cannot be finished (Suzu's letters, 2026-12-24); only what is there teaches.
    dl::town::TownData town;
    dl::photo::PhotoSpots spots;
    CHECK(town.Load(dl::town::kPath, error) && spots.Load("data/photos.tsv", error));
    std::vector<std::string> taught;
    for (const dl::clue::Clue& r : c.All())
    {
        CHECK(pages.HasRow(r.fact));
        const bool there = r.by == dl::clue::By::Photo
                               ? std::any_of(spots.All().begin(), spots.All().end(), [&r](const dl::photo::Spot& s) { return s.id == r.name && s.placed; })
                               : std::any_of(town.things.begin(), town.things.end(), [&r](const auto& t) { return t.name == r.name; });
        if (there)
        {
            taught.push_back(r.fact);
        }
    }
    for (const dl::talk::Entry& e : talks.Entries())
    {
        for (const dl::talk::Effect& f : e.then)
        {
            if (f.kind == dl::talk::Effect::Kind::Learn)
            {
                taught.push_back(f.name);
            }
        }
    }
    const auto shown = [&taught](const std::string& fact, const char* asks)
    {
        const bool ok = std::find(taught.begin(), taught.end(), fact) != taught.end();
        if (!ok)
        {
            std::printf("  %s asks for %s, and nothing in the game shows it\n", asks, fact.c_str());
        }
        return ok;
    };
    for (const dl::talk::Entry& e : talks.Entries())
    {
        for (const dl::talk::Condition& k : e.when)
        {
            CHECK(k.kind != dl::talk::Condition::Kind::Found || shown(k.name, "a talk"));
        }
    }
    for (const dl::help::Clue& r : help.Rows())
    {
        CHECK(shown(r.fact, "help"));
    }
}

/// A thing is known by one look of kLookSeconds; looking away begins it anew, and each thing has its own.
void TestLooks()
{
    dl::clue::Looks looks;
    const float half = 0.6f * dl::clue::kLookSeconds;
    CHECK(!looks.Held("pole", true, half) && !looks.Held("awning", true, half));
    CHECK(looks.Held("pole", true, half));
    CHECK(!looks.Held("awning", false, half) && !looks.Held("awning", true, half) && looks.Held("awning", true, half));
}

} // namespace

int main()
{
    TestRows();
    TestLearn();
    TestLooks();
    TestReal();
    std::printf("clues: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
