// test_aims.cpp - what Nagi is about (src/scene/Aims.h, data/aims.tsv), without a window.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_aims.cpp -o test_aims
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only aims
// What is checked: wrong rows are refused; the first row that holds is the aim, and in the opening only the named one; it is said
// once, its second line once after its time, and what is found starts the time again; the shipped rows give an aim at every point of the story until Sora is found.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Aims.h"

#include <cstdio>

namespace
{

using dl::aim::Aims;
using dl::day::Day;
using dl::day::Moment;

void TestRows()
{
    Aims a;
    std::string error;
    CHECK(a.Parse("home\tstep\tgo home\tup the hill\nfirst\t!aerial noon\tit is noon\t\nboats\t!aerial\tthe boats\t\n", error));
    Aims seen;
    CHECK(seen.Parse("pole\tstep\tthe pole\tby day\tN2\n", error) && seen.Rows().front().photo == "N2" && a.Rows().front().photo.empty());
    CHECK(seen.Parse("hall\tstep\tthe hall\tupstairs\t\thall_upper\n", error) && seen.Rows().front().photo.empty() && seen.Rows().front().shot == "hall_upper");
    CHECK(a.Rows().size() == 3);
    for (const char* bad : {"home\tstep\tline\n", "ho me\tstep\tline\t\n", "home\t\tline\t\n", "home\tstep\t\t\n", "home\t!\tline\t\n", "home\tlamp=\tline\t\n",
                            "home\tstep\tline\thint\tN9\n", "home\tstep\tline\t\tN2\n", "home\tstep\tline\t\t\thall_upper\n", "home\tstep\ta\t\nhome\tstep\tb\t\n"})
    {
        CHECK(!a.Parse(bad, error) && error.find("line ") == 0 && a.Rows().size() == 3);
    }

    Day day;
    CHECK(a.Now(day, Moment::Night, true) == nullptr && !a.Name("nowhere") && a.Name("home"));
    CHECK(a.Now(day, Moment::Night, true)->name == "home");
    CHECK(a.Now(day, Moment::Noon, false)->name == "first" && a.Now(day, Moment::Night, false)->name == "boats");
    CHECK(a.Update(0.1f, day, Moment::Night, true) == "go home" && a.Update(0.1f, day, Moment::Night, true).empty());
    int said = 0;
    for (int i = 0; i < 300; ++i)
    {
        said += a.Update(1.0f, day, Moment::Night, true) == "up the hill" ? 1 : 0;
    }
    CHECK(said == 1);
    CHECK(a.Name("home"));
    a.Restart();
    a.Name("home");
    a.SetHintAfter(10.0f);
    CHECK(a.Update(1.0f, day, Moment::Night, true) == "go home");
    for (int i = 0; i < 9; ++i)
    {
        CHECK(a.Update(1.0f, day, Moment::Night, true).empty());
    }
    Day finds;
    finds.Set("bell");
    CHECK(a.Update(1.0f, finds, Moment::Night, true).empty()); // it would have come now
    said = 0;
    for (int i = 0; i < 30; ++i)
    {
        said += a.Update(1.0f, finds, Moment::Night, true) == "up the hill" ? 1 : 0;
    }
    CHECK(said == 1);
    CHECK(a.Update(0.1f, day, Moment::Night, false) == "the boats");
    day.Set("aerial");
    CHECK(a.Update(0.1f, day, Moment::Night, false).empty() && a.Now(day, Moment::Night, false) == nullptr);
}

void TestData()
{
    Aims a;
    std::string error;
    CHECK(a.Load("data/aims.tsv", error));
    Day noon; // the first noon: the lamp in the rain to come, and once it hangs the way back
    CHECK(a.Now(noon, Moment::Noon, false) != nullptr && a.Now(noon, Moment::Noon, false)->name == "noon_first");
    noon.Move("door_lantern", Moment::Noon, "eaves");
    CHECK(a.Now(noon, Moment::Noon, false)->name == "noon_hung" && a.Now(noon, Moment::Night, false)->name == "church");
    noon.Move("door_lantern", Moment::Noon, "yard");
    CHECK(a.Now(noon, Moment::Noon, false)->name == "noon_first");

    Day day;
    std::string last;
    int changes = 0;
    for (const char* flag : {"", "names_copied", "aerial", "sea_watch", "stair"})
    {
        if (*flag != '\0')
        {
            day.Set(flag);
        }
        const dl::aim::Aim* now = a.Now(day, Moment::Night, false);
        CHECK(now != nullptr);
        changes += now != nullptr && now->name != last ? 1 : 0;
        last = now != nullptr ? now->name : std::string();
    }
    CHECK(changes == 5);
    Day found; // a favour whose clue is found is the aim between the threads, one that is not found never
    found.Set("names_copied");
    found.Set("aerial");
    found.Learn("awning_broken");
    CHECK(a.Now(found, Moment::Night, false)->name == "both");
    found.Set("sea_watch");
    CHECK(a.Now(found, Moment::Night, false)->name == "hira");
    found.Set("awning");
    CHECK(a.Now(found, Moment::Night, false)->name == "stair");
    day.Set("sora");
    CHECK(a.Now(day, Moment::Night, false) == nullptr);
    for (const char* step : {"home", "sora"}) // the names the opening's steps use
    {
        CHECK(a.Name(step));
    }
}

} // namespace

int main()
{
    TestRows();
    TestData();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
