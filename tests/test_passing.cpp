// test_passing.cpp - what is said as Nagi comes past a place (src/scene/Passing.h, data/passing.tsv), without a window.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_passing.cpp -o test_passing
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only passing
// What is checked: wrong rows are refused; a line comes in its place, on its floor and in its moment, once, and again after a restart;
// every shipped row names a sequence of data/beats.tsv that leaves her free and is over within 6 s, and every sequence pass_ has a row.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/BeatPlay.h"
#include "scene/Passing.h"

#include <cstdio>

namespace
{

using dl::day::Day;
using dl::day::Moment;
using dl::passing::Passing;
using dl::passing::Passings;

void TestRows()
{
    Passings p;
    std::string error;
    CHECK(p.Parse("empty\tnight !aerial\t0 14 0\t3\nfull\tnight aerial\t0 14 0\t3\nfull\tnight aerial\t50 14 0\t3\n", error));
    for (const char* bad : {"a\tnight\t0 0 0\n", "a b\tnight\t0 0 0\t1\n", "a\t\t0 0 0\t1\n", "a\t!\t0 0 0\t1\n", "a\tnight\t0 0\t1\n",
                            "a\tnight\t0 0 0 0\t1\n", "a\tnight\t0 0 0\t0\n", "a\tnight\t0 0 0\tx\n"})
    {
        CHECK(!p.Parse(bad, error) && error.find("line ") == 0 && p.Rows().size() == 3);
    }

    Day day;
    CHECK(p.Said({4.0f, 14.0f, 0.0f}, day, Moment::Night) == nullptr);  // beside it
    CHECK(p.Said({0.0f, 17.0f, 0.0f}, day, Moment::Night) == nullptr);  // the floor over it
    CHECK(p.Said({1.0f, 14.5f, 1.0f}, day, Moment::Noon) == nullptr);   // another moment
    const std::string* said = p.Said({1.0f, 14.5f, 1.0f}, day, Moment::Night);
    CHECK(said != nullptr && *said == "empty");
    CHECK(p.Said({1.0f, 14.5f, 1.0f}, day, Moment::Night) == nullptr); // once
    day.Set("aerial");
    said = p.Said({50.0f, 14.0f, 0.0f}, day, Moment::Night);
    CHECK(said != nullptr && *said == "full");
    CHECK(p.Said({0.0f, 14.0f, 0.0f}, day, Moment::Night) == nullptr); // said at its other place
    p.Restart();
    CHECK(p.Said({0.0f, 14.0f, 0.0f}, day, Moment::Night) != nullptr);
}

void TestShipped()
{
    Passings p;
    dl::beats::Beats beats;
    dl::talk::Talks talks;
    std::string error;
    CHECK(talks.Load("data/people.tsv", "data/talk.tsv", error));
    CHECK(p.Load("data/passing.tsv", error) && beats.Load("data/beats.tsv", talks, error));
    std::set<std::string> named;
    for (const Passing& row : p.Rows())
    {
        named.insert(row.name);
        const dl::beats::Sequence* s = beats.Find(row.name);
        CHECK(s != nullptr);
        if (s == nullptr)
        {
            std::printf("  no sequence %s\n", row.name.c_str());
            continue;
        }
        dl::beats::BeatPlay play;
        play.Start(*s);
        std::vector<const dl::beats::Step*> done;
        for (int i = 0; i < 60 && play.Playing(); ++i)
        {
            play.Update(0.1f, {}, {}, done);
            CHECK(!play.Locked());
        }
        CHECK(!play.Playing());
    }
    for (const dl::beats::Sequence& s : beats.Sequences())
    {
        CHECK(s.name.rfind("pass_", 0) != 0 || named.count(s.name) == 1);
    }
}

} // namespace

int main()
{
    TestRows();
    TestShipped();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
