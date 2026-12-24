// test_clues.cpp - the clues that a thing shows (src/scene/Clues.h, data/clues.tsv; no window, no GPU).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_clues.cpp -o test_clues
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only clues
// What is checked:
//   1. the rows; each fault refused with its line, nothing changed
//   2. a thing read, a photo entered and a thing come close to teach their fact once, and nothing else does
//   3. the real table: every fact has its line in data/facts.tsv, and the clues of the aerial's thread (data/help.tsv) can
//      all be learned, by this table or by a talk
// Returns 1 when a check fails.
#include "check.h"
#include "scene/Clues.h"
#include "scene/Help.h"
#include "scene/NotebookPages.h"
#include "scene/Talk.h"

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
    for (const char* bad : {"a\n", "a b\tread:x\n", "a\tread:\n", "a\tread\n", "a\tsmell:x\n", "a\tphoto:X9\n"})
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
    CHECK(c.Learn(day, "", nowhere).empty() && c.Learn(day, "board", nowhere).empty());
    CHECK(c.Learn(day, "paper", nowhere) == std::vector<std::string>{"a"} && day.Knows("a"));
    CHECK(c.Learn(day, "paper", nowhere).empty()); // once
    day.Enter("N2");
    CHECK(c.Learn(day, "", [](const std::string& name) { return name == "pole"; }) == (std::vector<std::string>{"b", "c"}));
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
    std::vector<std::string> taught;
    for (const dl::clue::Clue& r : c.All())
    {
        CHECK(pages.HasRow(r.fact));
        taught.push_back(r.fact);
    }
    for (const dl::talk::Entry& e : talks.Entries())
    {
        for (const dl::talk::Condition& k : e.when) // what a talk asks her to have found is shown by a clue
        {
            CHECK(k.kind != dl::talk::Condition::Kind::Found ||
                  std::any_of(c.All().begin(), c.All().end(), [&k](const dl::clue::Clue& r) { return r.fact == k.name; }));
        }
        for (const dl::talk::Effect& f : e.then)
        {
            if (f.kind == dl::talk::Effect::Kind::Learn)
            {
                taught.push_back(f.name);
            }
        }
    }
    for (const dl::help::Clue& r : help.Rows())
    {
        CHECK((r.thread != "aerial" && r.thread != "sea_watch") || std::find(taught.begin(), taught.end(), r.fact) != taught.end());
    }
}

} // namespace

int main()
{
    TestRows();
    TestLearn();
    TestReal();
    std::printf("clues: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
