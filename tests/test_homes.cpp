// test_homes.cpp - the houses of the people on the list of names (src/scene/Homes.h, data/homes.tsv), without a window.
// What is checked: wrong tables are refused with the row named, and the rows before stay; a knock and the windows in each moment,
// before and after the flag; in the shipped rows everyone is on the list and among the people, a house has one flag, everyone on
// the list but Suzu, Haze and Sora has one home, and each line is there once and shorter than 24 characters.
// Returns 1 when a check fails.

#include "check.h"
#include "render/ShadeBody.h"
#include "scene/HomeDoors.h"
#include "scene/Homes.h"

#include <algorithm>
#include <cmath>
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
    const std::string shared = "none.noon\t\tall out\t\nnone.evening\t\tnobody in\t\nnone.night\t\tno answer\t\nnone.saved\t\tlight, nobody\t\n";
    Homes h;
    std::string error;
    CHECK(h.Parse(shared + "aji\tsawa\tbusy\tback\ntai\t\tflowers\tdry\n", lost, error));
    CHECK(h.Rows().size() == 2 && h.Find("sawa") == nullptr && h.Find("nobody") == nullptr);

    // each fault stands in line 5, after the four shared rows; `names` is what the error has to say
    struct Fault
    {
        const char* row;
        const char* names;
    };
    for (const Fault& f : {Fault{"aji\t\tbusy\n", "four columns"}, Fault{"none.noon\t\t\t\n", "four columns"},
                           Fault{"\t\tbusy\tback\n", "no person"},
                           Fault{"koi\t\tbusy\tback\n", "koi"}, Fault{"aji\tkoi\tbusy\tback\n", "koi"},
                           Fault{"aji\ttai\tbusy\tback\n", "tai is saved by stair"},
                           Fault{"aji\taji\tbusy\tback\n", "aji has a home"},
                           Fault{"none.night\t\tagain\t\n", "none.night"}})
    {
        CHECK(!h.Parse(shared + f.row, lost, error) && error.find("line 5:") == 0 && error.find(f.names) != std::string::npos);
        CHECK(h.Rows().size() == 2);
    }
    CHECK(!h.Parse(shared + "aji\tsawa\ta\tb\nsawa\t\ta\tb\n", lost, error) && error.find("line 6: sawa") == 0);
    CHECK(!h.Parse("none.noon\t\tall out\t\nnone.night\t\tno answer\t\n", lost, error) && error == "no row none.evening");
    CHECK(!h.Parse("none.noon\t\tall out\t\nnone.evening\t\tnobody in\t\n", lost, error) && error == "no row none.night");
    CHECK(!h.Parse("none.evening\t\tnobody in\t\nnone.night\t\tno answer\t\n", lost, error) && error == "no row none.noon");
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
        Home out = *aji;
        out.saved.clear(); // saved, and somewhere else on the island
        CHECK(h.Knock(out, Moment::Night, day).line == (saved ? "light, nobody" : "no answer"));
        CHECK(noon.who == "aji" && noon.line == "busy");
        out.noon = "sawa: he is at sea"; // another of the house, as the first one is out
        CHECK(h.Knock(out, Moment::Noon, day).who == "sawa" && h.Knock(out, Moment::Noon, day).line == "he is at sea");
        out.noon = "kare: no";           // nobody of this house: a line like any other
        CHECK(h.Knock(out, Moment::Noon, day).who == "aji");
        out.noon.clear();
        CHECK(h.Knock(out, Moment::Noon, day).who.empty() && h.Knock(out, Moment::Noon, day).line == "all out");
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
        Day saved;
        saved.Set(home.flag);
        for (const std::string& line : {home.noon.empty() ? home.noon : h.Knock(home, Moment::Noon, saved).line, home.saved.empty() ? home.saved : h.Knock(home, Moment::Night, saved).line})
        {
            CHECK(Characters(line) <= kLongest);
            CHECK(line.empty() || lines.insert(line).second); // empty: they stand elsewhere then
        }
    }
    for (const auto& [person, flag] : flags)
    {
        const bool without = person == "suzu" || person == "haze" || person == "gou" || person == "sora";
        CHECK(homes[person] == (without ? 0 : 1));
    }
    const Day none;
    CHECK(Characters(h.Knock(*h.Find("iwa"), Moment::Noon, none).line) <= kLongest);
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
    CHECK(homes.Parse("none.noon\t\tall out\t\nnone.evening\t\tnobody in\t\nnone.night\t\tno answer\t\nnone.saved\t\tlight, nobody\t\nhira\t\ta\tb\nkare\t\ta\tb\n", lost, error));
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

namespace
{
// The shadows at the windows: wrong rows are refused, and every shipped one is made and stays inside its pane whatever it does.
void TestShades()
{
    namespace shades = dl::shades;
    std::string text;
    std::string error;
    dl::talk::Talks people;
    dl::pages::Pages pages;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error) && pages.Load("data/lost.tsv", "data/facts.tsv", people, error));
    Homes homes;
    dl::home::Doors doors;
    CHECK(homes.Load("data/homes.tsv", pages.LostRows(), error) && doors.Load("data/doors.tsv", homes, error));
    std::vector<shades::Shade> rows;
    for (const char* wrong : {"masu\t9\tman\t0 1\tstands\n", "masu\t0\tman\t0\tstands\n", "masu\t0\tman\t0 1\tsings\n", "masu\t0\t\t0 1\tstands\n"})
    {
        CHECK(!shades::Parse(wrong, doors, rows, error) && rows.empty());
    }
    std::vector<shades::Body> bodies;
    CHECK(dl::tsv::ReadFile("data/shade_parts.tsv", text, error) && shades::MakeBodies(text, bodies, error) && bodies.size() == 9);
    CHECK(dl::tsv::ReadFile("data/shades.tsv", text, error) && shades::Parse(text, doors, rows, error) && !rows.empty());
    for (const shades::Shade& s : rows)
    {
        const auto body = std::find_if(bodies.begin(), bodies.end(), [&s](const shades::Body& b) { return b.name == s.figure; });
        const dl::home::Pane* pane = shades::PaneOf(doors, s.home, s.pane);
        CHECK(body != bodies.end() && pane != nullptr);
        if (body == bodies.end() || pane == nullptr)
        {
            continue;
        }
        float side = 0.0f;
        float top = 0.0f;
        for (float t = 0.0f; t < 90.0f; t += 0.2f)
        {
            const std::vector<dl::Affine> skin = shades::MatricesOf(s, t);
            for (const dl::SkinnedVertex& v : body->model.vertices)
            {
                float p[3];
                dl::TransformPoint(skin[v.joints[0]], v.position, p);
                side = std::max(side, std::fabs(p[0]));
                top = std::max(top, p[1]);
            }
        }
        if (side > 0.5f * pane->wide || top > pane->high)
        {
            std::printf("  %s %s: %.3f of %.3f to the side, %.3f of %.3f high\n", s.home.c_str(), s.figure.c_str(), static_cast<double>(side), static_cast<double>(0.5f * pane->wide),
                        static_cast<double>(top), static_cast<double>(pane->high));
        }
        CHECK(side <= 0.5f * pane->wide && top <= pane->high);
    }
}
} // namespace

int main()
{
    TestShades();
    TestRows();
    TestData();
    TestDoors();
    TestTownDoors();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
