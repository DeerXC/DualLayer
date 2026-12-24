// test_ties.cpp - tests of the line that is untied and tied again and of what the storm makes of it (no window, no GPU):
// src/scene/Ties.h and its place in src/scene/ScenePlay.h.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_ties.cpp src/core/Config.cpp -o test_ties
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only ties
// What is checked:
//   1. the table: data/ties.tsv reads; each kind of wrong row is refused with its line number and changes nothing; a line
//      with a knot not placed yet is not in the game
//   2. the hands: untied only where it is tied, tied to any of its places, in reach only, never in the night; let go of,
//      by leaving or by walking off, it is tied to the first place again
//   3. the tries of docs/DESIGN.md 8.8: doing nothing, untying alone and untying in the evening leave noise; tied to the
//      lamp's pole at noon the aerial stands and the flag is set; tied back, it is cleared
//      a knot on the aerial moves with the pole as it bends; what a rope holds (the awning) is whole when the rope was on the
//      ring by the night
//   4. the same through a play: the flag comes with the return to the night and is in the save's Day
// Returns 1 when a check fails.
#include "check.h"
#include "scene/ScenePlay.h"
#include "scene/Ties.h"

#include <cstdio>
#include <filesystem>
#include <string>

namespace
{

using namespace dl;
using day::Day;
using day::Moment;
using tie::Act;
using tie::Ties;

const char* kTable = "bunting_line\tend\t0 3 10\t\t\n"
                     "bunting_line\taerial\t0 1.8 0\tthe aerial's line, tied down\t\n"
                     "bunting_line\tlamp_pole\t5 1.8 0\ttied down\t\n";

const Vec3 kAtAerial{0.5f, 0.0f, 0.5f};
const Vec3 kAtLamp{5.5f, 0.0f, 0.0f};

/// The rows of the aerial in tools/map/island/rules.py; tests/test_ledger.cpp holds the real table to the same answers.
ledger::Table Rules()
{
    return {{"the aerial"}, {"open sky", tie::kAerialFact}, {"noise", "received"}, {{0, 2, 0, 0}, {0, 0, 0, 1}}};
}

Ties Lines()
{
    Ties t;
    std::string error;
    CHECK(t.Parse(kTable, error));
    return t;
}

void TestTable()
{
    Ties t;
    std::string error;
    CHECK(t.Load("data/ties.tsv", error));
    CHECK(t.All().size() == 2 && t.All()[0].Find("lamp_pole") != nullptr);
    CHECK(!t.All()[0].Holds() && t.All()[1].Holds() && t.All()[1].Find("ring") != nullptr && t.All()[1].places.front().facts.empty());
    CHECK(t.All()[0].places.front().Has(tie::kAerialFact) && !t.All()[0].Find("lamp_pole")->Has(tie::kAerialFact));

    const char* wrong[] = {
        "a\tend\t0 0 0\t\n",                                             // four columns
        "a\tpole\t0 0 0\t\t\n",                                          // no end first
        "a\tend\t0 0\t\t\n",                                             // two numbers
        "a\tend\t0 0 0\t\t\na\tp\t0 0 0 / 1 0 0\topen sky\t\na\tq\t0 0 0\t\t\n", // bent, and not the aerial
        "a\tend\t0 0 0\topen sky\t\n",                                   // facts on the end
        "a\tend\t0 0 0\t\t\na\tp\t0 0 0\t\t\n",                            // one place
        "a\tend\t0 0 0\t\t\na\tp\t0 0 0\t\t\na\tp\t1 0 0\t\t\n",             // a place twice
        "a\tend\t0 0 0\t\t\na\tp\t0 0 0\t\tthick\na\tq\t0 0 0\t\t\n", // no radius
        "a b\tend\t0 0 0\t\t\n",                                         // no name
        "a\tend\t0 0 0\t\t\na\tp\t0 0 0\t\t\na\tq\t0 0 0\t\t\nb\tend\t?\t\t\nb\tp\t?\t\t\nb\tq\t?\t\t\na\tend\t0 0 0\t\t\n", // apart
    };
    t = Lines();
    for (const char* w : wrong)
    {
        error.clear();
        CHECK(!t.Parse(w, error) && !error.empty());
        CHECK(t.All().size() == 1 && t.All()[0].name == "bunting_line");
    }
    CHECK(t.Parse("a\tend\t0 0 0\t\t\na\tp\t0 1 0\t\t\na\tq\t?\t\t\n", error) && !t.All()[0].placed);
    CHECK(t.Offer({0, 0, 0}, Moment::Noon, Day{}) == Act::None);
}

void TestHands()
{
    Ties t = Lines();
    Day day;
    CHECK(t.Offer(kAtAerial, Moment::Night, day) == Act::None);
    CHECK(t.Offer(kAtLamp, Moment::Noon, day) == Act::None);
    CHECK(t.Offer({0, 0, 2}, Moment::Noon, day) == Act::None);     // too far
    CHECK(t.Offer({0, -1.5f, 0}, Moment::Noon, day) == Act::None); // too high
    CHECK(t.Use(kAtAerial, Moment::Noon, day) == Act::Untie && t.Held() != nullptr);
    CHECK(t.Use({2.5f, 0, 0}, Moment::Noon, day) == Act::None && t.Held() != nullptr);
    CHECK(t.Use(kAtLamp, Moment::Noon, day) == Act::Tie && t.Held() == nullptr);
    CHECK(day.Where("bunting_line", Moment::Evening) == "lamp_pole");
    CHECK(t.Offer(kAtAerial, Moment::Noon, day) == Act::None && t.Offer(kAtLamp, Moment::Evening, day) == Act::Untie);

    // tied back where it was: nothing is noted, so a change at noon still reaches the evening
    Day same;
    CHECK(t.Use(kAtAerial, Moment::Evening, same) == Act::Untie && t.Use(kAtAerial, Moment::Evening, same) == Act::Tie);
    CHECK(same.Where("bunting_line", Moment::Evening).empty());

    // walked off with it: the farthest place is 11.2 m from the end
    CHECK(t.Use(kAtLamp, Moment::Noon, day) == Act::Untie);
    CHECK(!t.Update({0, 0, -3}, Moment::Noon, day) && t.Held() != nullptr);
    CHECK(t.Update({0, 0, -5}, Moment::Noon, day) && t.Held() == nullptr);
    CHECK(day.Where("bunting_line", Moment::Noon) == "aerial" && !t.LetGo(Moment::Noon, day));
}

bool Saved(const Ties& t, Day& day)
{
    std::string error;
    CHECK(tie::Storm(t, Rules(), day, error) && error.empty());
    return day.Has("aerial");
}

void TestStorm()
{
    Ties t = Lines();
    Day day;
    CHECK(!Saved(t, day)); // nothing done
    CHECK(!AerialBent(t, day, Moment::Noon) && AerialBent(t, day, Moment::Evening) && AerialBent(t, day, Moment::Night));

    t.Use(kAtAerial, Moment::Noon, day); // the second try: untied and left
    t.LetGo(Moment::Noon, day);
    CHECK(!Saved(t, day));

    t.Use(kAtAerial, Moment::Evening, day); // the third: in the evening, when it is bent
    t.Use(kAtLamp, Moment::Evening, day);
    CHECK(!Saved(t, day));

    Day noon;
    t.Use(kAtAerial, Moment::Noon, noon); // the act
    t.Use(kAtLamp, Moment::Noon, noon);
    CHECK(Saved(t, noon) && !AerialBent(t, noon, Moment::Evening));
    t.Use(kAtLamp, Moment::Evening, noon); // undone in the evening
    t.Use(kAtAerial, Moment::Evening, noon);
    CHECK(!AerialBent(t, noon, Moment::Evening) && !Saved(t, noon));

    std::string error;
    ledger::Table empty;
    Day kept;
    kept.Set("aerial");
    CHECK(!tie::Storm(t, empty, kept, error) && !error.empty() && kept.Has("aerial"));
}

void TestBentKnot()
{
    Ties t;
    std::string error;
    CHECK(t.Parse("a\tend\t0 3 10\t\t\na\taerial\t0 1.8 0 / -1 1.7 0\tthe aerial's line\t0.1\na\tlamp\t5 1.8 0\t\t\n", error));
    const tie::Place& aerial = *t.All()[0].Find("aerial");
    CHECK(aerial.post == 0.1f && t.All()[0].Find("lamp")->post == 0.0f);
    Day day;
    CHECK(t.KnotIn(aerial, day, Moment::Noon).x == 0.0f && t.KnotIn(aerial, day, Moment::Evening).x == -1.0f);
    CHECK(t.Offer({-2.4f, 0, 0}, Moment::Noon, day) == Act::None && t.Offer({-2.4f, 0, 0}, Moment::Evening, day) == Act::Untie);
    day.Move("a", Moment::Noon, "lamp");
    CHECK(t.KnotIn(aerial, day, Moment::Evening).x == 0.0f); // the line taken off at noon: the pole stands
}

/// The awning: whole in the night when its rope was on the ring by then, whatever hangs on the aerial.
void TestKept()
{
    Ties t;
    std::string error;
    CHECK(t.Parse(std::string(kTable) + "awning_rope\tend\t20 3 0\t\t\nawning_rope\tpole\t20 1.8 0\t\t0.05\n"
                                        "awning_rope\tring\t22 1.8 0\ttied down\t\n",
                  error));
    Day day;
    CHECK(!tie::Storm(t, Rules(), day, error) && error.find("the awning") != std::string::npos); // a table without it is refused
    ledger::Table rules = Rules();
    rules.things.push_back("the awning");
    rules.facts.push_back("tied down");
    rules.results.push_back("smashes something");
    rules.rules.push_back({1, 0, 4, 2});
    CHECK(tie::Storm(t, rules, day, error) && !day.Has("awning") && !day.Has("aerial"));
    CHECK(t.Use({20, 0, 0}, Moment::Noon, day) == Act::Untie && t.Use({22, 0, 0}, Moment::Noon, day) == Act::Tie);
    CHECK(!t.All()[1].Kept(day));
    CHECK(tie::Storm(t, rules, day, error) && day.Has("awning") && !day.Has("aerial"));
    CHECK(t.All()[1].Kept(day) && !t.All()[0].Kept(day));
    CHECK(t.Use({22, 0, 0}, Moment::Evening, day) == Act::Untie && t.Use({20, 0, 0}, Moment::Evening, day) == Act::Tie);
    CHECK(tie::Storm(t, rules, day, error) && !day.Has("awning")); // taken off again in the evening
}

void TestPlay()
{
    const ledger::Table rules = Rules();
    ScenePlay play;
    play.Ties() = Lines();
    play.SetRules(&rules);
    play.Follow(Moment::Noon, {});
    ScenePlay::Input in;
    in.camera.dt = 0.1f;
    in.camera.allowed = true;
    in.camera.raiseHeld = true;
    in.camera.feet = kAtAerial;
    CHECK(play.Ties().Use(kAtAerial, Moment::Noon, play.Progress()) == Act::Untie);
    for (int i = 0; i < 10; ++i)
    {
        play.Update(in);
    }
    CHECK(play.Camera().Raised() == 0.0f); // the hands are full
    CHECK(play.Ties().Use(kAtLamp, Moment::Noon, play.Progress()) == Act::Tie);
    CHECK(!play.Progress().Has("aerial")); // the night has not come yet
    in.camera.raiseHeld = false;
    in.returnHeld = true;
    for (int i = 0; i < 15 && play.Moment() != Moment::Night; ++i)
    {
        CHECK(play.Update(in).error.empty());
    }
    CHECK(play.Moment() == Moment::Night && play.Progress().Has("aerial"));

    play.Follow(Moment::Noon, {}); // untied again and carried off into the night: tied to the aerial behind her
    CHECK(play.Ties().Use(kAtLamp, Moment::Noon, play.Progress()) == Act::Untie);
    for (int i = 0; i < 15 && play.Moment() != Moment::Night; ++i)
    {
        play.Update(in);
    }
    CHECK(play.Ties().Held() == nullptr && !play.Progress().Has("aerial"));
}

void TestLeave()
{
    const char* path = "test_ties_leave.tmp";
    const ledger::Table rules = Rules();
    std::string error;
    std::filesystem::remove(path);
    {
        ScenePlay first; // before the first return: a save would tell that she has been back
        CHECK(first.OpenSave(path, error) && first.Leave() && !std::filesystem::exists(path));
    }
    CHECK(Day().SaveFile(path));
    ScenePlay play;
    play.SetRules(&rules);
    CHECK(play.OpenSave(path, error) && play.Returned());
    play.Progress().Learn("bent");
    play.Follow(Moment::Noon, {});
    Day kept;
    // inside a photo: settled as a return does it, then saved, and the game stands in the night
    CHECK(play.Leave() && play.Moment() == Moment::Night && kept.LoadFile(path, error) && kept.Knows("bent"));
    play.Progress().Learn("later"); // left in the night: what came since is saved too
    CHECK(play.Leave() && kept.LoadFile(path, error) && kept.Knows("later"));
    std::filesystem::remove(path);
}

} // namespace

int main()
{
    TestTable();
    TestHands();
    TestStorm();
    TestBentKnot();
    TestKept();
    TestPlay();
    TestLeave();
    std::printf("ties: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
