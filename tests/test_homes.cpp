// test_homes.cpp - the houses of the people on the list of names (src/scene/Homes.h, data/homes.tsv), without a window.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_homes.cpp -o test_homes
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only homes
// What is checked: wrong tables are refused with the row named, and the rows before stay; a knock and the windows in each moment,
// before and after the flag; in the shipped rows everyone is on the list and among the people, a house has one flag, everyone on
// the list but Suzu, Haze and Sora has one home, and each line is there once and shorter than 24 characters.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/HomeDoors.h"
#include "scene/Homes.h"

#include <cstdio>
#include <map>
#include <set>

namespace
{

using dl::day::Day;
using dl::day::Moment;
using dl::home::Answer;
using dl::home::Home;
using dl::home::Homes;

constexpr int kLongest = 23; ///< characters of a line

/// The characters of a UTF-8 text: every byte but those that carry a character on (10xxxxxx).
int Characters(const std::string& text)
{
    int count = 0;
    for (char c : text)
    {
        count += (static_cast<unsigned char>(c) & 0xC0) != 0x80 ? 1 : 0;
    }
    return count;
}

void TestRows()
{
    const std::vector<dl::pages::Lost> lost = {
        {"boats", "aerial", "aji", "Aji"}, {"boats", "aerial", "sawa", "Sawa"}, {"stair", "stair", "tai", "Tai"}};
    const std::string shared = "none.evening\t\tnobody in\t\nnone.night\t\tno answer\t\n";
    Homes h;
    std::string error;
    CHECK(h.Parse(shared + "aji\tsawa\tbusy\tback\ntai\t\tflowers\tdry\n", lost, error));
    CHECK(h.Rows().size() == 2 && h.Find("sawa") == nullptr && h.Find("nobody") == nullptr);

    // each fault stands in line 3, after the two shared rows; `names` is what the error has to say
    struct Fault
    {
        const char* row;
        const char* names;
    };
    for (const Fault& f : {Fault{"aji\t\tbusy\n", "four columns"}, Fault{"aji\t\t\tback\n", "four columns"},
                           Fault{"aji\t\tbusy\t\n", "aji"}, Fault{"\t\tbusy\tback\n", "no person"},
                           Fault{"koi\t\tbusy\tback\n", "koi"}, Fault{"aji\tkoi\tbusy\tback\n", "koi"},
                           Fault{"aji\ttai\tbusy\tback\n", "tai is saved by stair"},
                           Fault{"aji\taji\tbusy\tback\n", "aji has a home"},
                           Fault{"none.night\t\tagain\t\n", "none.night"}})
    {
        CHECK(!h.Parse(shared + f.row, lost, error) && error.find("line 3:") == 0 && error.find(f.names) != std::string::npos);
        CHECK(h.Rows().size() == 2);
    }
    CHECK(!h.Parse(shared + "aji\tsawa\ta\tb\nsawa\t\ta\tb\n", lost, error) && error.find("line 4: sawa") == 0);
    CHECK(!h.Parse("none.night\t\tno answer\t\n", lost, error) && error == "no row none.evening");
    CHECK(!h.Parse("none.evening\t\tnobody in\t\n", lost, error) && error == "no row none.night");
    CHECK(!h.Load("data/no_such_file.tsv", lost, error) && h.Rows().size() == 2);

    const Home* aji = h.Find("aji");
    CHECK(aji != nullptr);
    if (aji == nullptr)
    {
        return;
    }
    Day day;
    day.Set("stair"); // the flag of another house changes nothing here
    for (bool saved : {false, true})
    {
        if (saved)
        {
            day.Set("aerial");
        }
        const Answer noon = h.Knock(*aji, Moment::Noon, day);
        const Answer evening = h.Knock(*aji, Moment::Evening, day);
        const Answer night = h.Knock(*aji, Moment::Night, day);
        CHECK(noon.who == "aji" && noon.line == "busy");
        CHECK(evening.who.empty() && evening.line == "nobody in");
        CHECK(night.who == (saved ? "aji" : "") && night.line == (saved ? "back" : "no answer"));
        CHECK(!Homes::Lit(*aji, Moment::Noon, day) && !Homes::Lit(*aji, Moment::Evening, day));
        CHECK(Homes::Lit(*aji, Moment::Night, day) == saved);
    }
}

void TestData()
{
    dl::talk::Talks people;
    dl::pages::Pages pages;
    Homes h;
    std::string error;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error));
    CHECK(pages.Load("data/lost.tsv", "data/facts.tsv", people, error));
    const bool loaded = h.Load("data/homes.tsv", pages.LostRows(), error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("%s\n", error.c_str());
        return;
    }
    CHECK(h.Rows().size() == 12);

    std::map<std::string, std::string> flags;
    for (const dl::pages::Lost& l : pages.LostRows())
    {
        flags[l.person] = l.flag;
    }
    std::map<std::string, int> homes;
    std::set<std::string> lines;
    for (const Home& home : h.Rows())
    {
        std::vector<std::string> all = home.others;
        all.push_back(home.door);
        for (const std::string& person : all)
        {
            ++homes[person];
            CHECK(people.FindPerson(person) != nullptr);
            CHECK(flags.count(person) == 1 && flags[person] == home.flag);
        }
        for (const std::string& line : {home.noon, home.saved})
        {
            CHECK(Characters(line) <= kLongest);
            CHECK(lines.insert(line).second);
        }
    }
    for (const auto& [person, flag] : flags)
    {
        const bool without = person == "suzu" || person == "haze" || person == "sora";
        CHECK(homes[person] == (without ? 0 : 1));
    }
    const Day none;
    for (Moment m : {Moment::Evening, Moment::Night})
    {
        const Answer a = h.Knock(h.Rows().front(), m, none);
        CHECK(a.who.empty() && !a.line.empty() && Characters(a.line) <= kLongest);
    }
}

/// The table the map tool writes beside data/town.dlt: the nine homes of the courts, each with its door.
void TestTownDoors()
{
    dl::talk::Talks people;
    dl::pages::Pages pages;
    Homes homes;
    dl::home::Doors doors;
    std::string error;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error) && pages.Load("data/lost.tsv", "data/facts.tsv", people, error));
    CHECK(homes.Load("data/homes.tsv", pages.LostRows(), error) && doors.Load("data/doors.tsv", homes, error));
    CHECK(doors.Rows().size() == 9);
    for (const dl::home::Door& d : doors.Rows())
    {
        CHECK(doors.InReach(d.at) == &d);
    }
}

} // namespace

void TestDoors()
{
    std::string error;
    const std::vector<dl::pages::Lost> lost = {{"shop", "awning", "hira", "Hira"}, {"stair", "stair", "kare", "Kare"}};
    Homes homes;
    CHECK(homes.Parse("none.evening\t\tnobody in\t\nnone.night\t\tno answer\t\nhira\t\ta\tb\nkare\t\ta\tb\n", lost, error));
    dl::home::Doors doors;
    CHECK(doors.Parse("door\thira\t1 5 2\npane\thira\t1 6.5 3\t0.8 1 90\ndoor\tkare\t2 5 2\n", homes, error));
    CHECK(doors.InReach({1.2f, 5.0f, 2.0f}) != nullptr && doors.InReach({1.2f, 5.0f, 2.0f})->home == "hira");
    CHECK(doors.InReach({1.9f, 5.0f, 2.0f})->home == "kare"); // of two the nearer one
    CHECK(doors.InReach({1.0f, 8.0f, 2.0f}) == nullptr);      // a floor higher
    CHECK(doors.InReach({4.0f, 5.0f, 2.0f}) == nullptr);
    dl::scene::SceneObject out[8];
    dl::day::Day today;
    CHECK(doors.AddLit(homes, dl::day::Moment::Night, today, {}, out, 0, 8) == 0);
    today.Set("awning");
    CHECK(doors.AddLit(homes, dl::day::Moment::Night, today, {}, out, 0, 8) == 4); // the pane and its glow
    CHECK(doors.AddLit(homes, dl::day::Moment::Night, today, {500.0f, 0.0f, 0.0f}, out, 0, 8) == 3);
    CHECK(doors.AddLit(homes, dl::day::Moment::Noon, today, {}, out, 0, 8) == 0);
    CHECK(doors.AddLit(homes, dl::day::Moment::Night, today, {}, out, 7, 8) == 7);
    for (const char* bad : {"door\tnobody\t1 2 3\n", "door\thira\t1 2\n", "door\thira\t1 2 3\ndoor\thira\t1 2 3\n", "pane\thira\t1 2 3\t1 0 0\n", "gate\thira\t1 2 3\n"})
    {
        CHECK(!doors.Parse(bad, homes, error) && !error.empty() && doors.Rows().empty());
    }
}

int main()
{
    TestRows();
    TestData();
    TestDoors();
    TestTownDoors();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
