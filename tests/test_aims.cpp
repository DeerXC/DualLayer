// test_aims.cpp - what Nagi is about (src/scene/Aims.h, data/aims.tsv), without a window.
// What is checked: wrong rows are refused; the first row that holds is the aim, and before it that of the thread whose clue was found last; it is said
// once, its second line once after its time, and what is found starts the time again; the shipped rows give an aim at every point of the story until Sora is found.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Aims.h"
#include "scene/Help.h"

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
    CHECK(a.Parse("home\t-\tstart\tgo home\tup the hill\nfirst\t-\t!aerial noon\tit is noon\t\nboats\taerial\t!aerial\tthe boats\t\n", error));
    Aims seen;
    CHECK(seen.Parse("pole\t-\tstart\tthe pole\tby day\tN2\n", error) && seen.Rows().front().photo == "N2" && a.Rows().front().photo.empty());
    CHECK(seen.Parse("hall\t-\tstart\tthe hall\tupstairs\t\thall_upper\n", error) && seen.Rows().front().photo.empty() && seen.Rows().front().shot == "hall_upper");
    CHECK(a.Rows().size() == 3);
    for (const char* bad : {"home\t-\tstart\tline\n", "ho me\t-\tstart\tline\t\n", "home\t-\t\tline\t\n", "home\t-\tstart\t\t\n", "home\t-\t!\tline\t\n", "home\t-\tlamp=\tline\t\n",
                            "home\t-\tstart\tline\thint\tN9\n", "home\t-\tstart\tline\t\tN2\n", "home\t-\tstart\tline\t\t\thall_upper\n", "home\t-\tstart\ta\t\nhome\t-\tstart\tb\t\n"})
    {
        CHECK(!a.Parse(bad, error) && error.find("line ") == 0 && a.Rows().size() == 3);
    }

    Day day;
    Day begun;
    begun.Set("start");
    CHECK(a.Now(begun, Moment::Night, {})->name == "home");
    CHECK(a.Now(day, Moment::Noon, {})->name == "first" && a.Now(day, Moment::Night, {})->name == "boats");
    CHECK(a.Update(0.1f, begun, Moment::Night, {}) == "go home" && a.Update(0.1f, begun, Moment::Night, {}).empty());
    int said = 0;
    for (int i = 0; i < 300; ++i)
    {
        said += a.Update(1.0f, begun, Moment::Night, {}) == "up the hill" ? 1 : 0;
    }
    CHECK(said == 1);
    a.Restart();
    a.SetHintAfter(10.0f);
    CHECK(a.Update(1.0f, begun, Moment::Night, {}) == "go home");
    for (int i = 0; i < 9; ++i)
    {
        CHECK(a.Update(1.0f, begun, Moment::Night, {}).empty());
    }
    Day finds;
    finds.Set("start");
    finds.Set("bell");
    CHECK(a.Update(1.0f, finds, Moment::Night, {}).empty()); // it would have come now
    said = 0;
    for (int i = 0; i < 30; ++i)
    {
        said += a.Update(1.0f, finds, Moment::Night, {}) == "up the hill" ? 1 : 0;
    }
    CHECK(said == 1);
    CHECK(a.Update(0.1f, day, Moment::Night, {}) == "the boats");
    day.Set("aerial");
    CHECK(a.Update(0.1f, day, Moment::Night, {}).empty() && a.Now(day, Moment::Night, {}) == nullptr);
}

void TestData()
{
    Aims a;
    std::string error;
    CHECK(a.Load("data/aims.tsv", error));
    Day noon; // the first noon: the lamp in the rain to come, and once it hangs the way back
    CHECK(a.Now(noon, Moment::Noon, {}) != nullptr && a.Now(noon, Moment::Noon, {})->name == "noon_first");
    noon.Move("door_lantern", Moment::Noon, "eaves");
    CHECK(a.Now(noon, Moment::Noon, {})->name == "noon_hung" && a.Now(noon, Moment::Night, {})->name == "church");
    noon.Move("door_lantern", Moment::Noon, "yard");
    CHECK(a.Now(noon, Moment::Noon, {})->name == "noon_first");

    Day day;
    std::string last;
    int changes = 0;
    for (const char* flag : {"", "names_copied", "aerial", "sea_watch", "stair"})
    {
        if (*flag != '\0')
        {
            day.Set(flag);
        }
        const dl::aim::Aim* now = a.Now(day, Moment::Night, {});
        CHECK(now != nullptr);
        changes += now != nullptr && now->name != last ? 1 : 0;
        last = now != nullptr ? now->name : std::string();
    }
    CHECK(changes == 5);
    Day found; // a favour whose clue is found is the aim between the threads, one that is not found never
    found.Set("names_copied");
    found.Set("aerial");
    found.Learn("awning_broken");
    CHECK(a.Now(found, Moment::Night, {})->name == "quay");
    found.Set("sea_watch");
    CHECK(a.Now(found, Moment::Night, {})->name == "hira");
    found.Set("awning");
    CHECK(a.Now(found, Moment::Night, {})->name == "stair");
    // the clues in any order: she is about the thread of the newest one, and about nothing before the names are read
    dl::help::Clues clues;
    CHECK(clues.Load("data/help.tsv", error));
    const auto aim = [&](const Day& d) { return a.Now(d, Moment::Night, clues.Followed(d))->name; };
    Day any;
    any.Learn("suzu_letters");
    CHECK(aim(any) == "church");
    any.Set("names_copied");
    CHECK(aim(any) == "letters");
    any.Learn("broken_prop");
    CHECK(aim(any) == "stair");
    any.Learn("spare_key"); // the clues of the family have no aim before the three are done
    CHECK(aim(any) == "stair");
    any.Set("stair");
    CHECK(aim(any) == "letters");
    any.Set("sea_watch");
    CHECK(aim(any) == "boats_left");
    day.Set("sora");
    CHECK(a.Now(day, Moment::Night, {}) == nullptr);
}

} // namespace

int main()
{
    TestRows();
    TestData();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
