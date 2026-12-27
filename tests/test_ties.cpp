// test_ties.cpp - tests of the line that is untied and tied again and of what the storm makes of it (no window, no GPU):
// src/scene/Ties.h, src/scene/KnotWork.h, src/scene/LanternWork.h and their place in src/scene/ScenePlay.h.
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
//      a thing that is no rope (8.6): the keg is taken up and put down, not where she stands, and kept over the line of the storms;
//      the candles are changed for the lamps and back, and the lamps burn in the night
//   4. the same through a play: the flag comes with the return to the night and is in the save's Day
// Returns 1 when a check fails.
#include "check.h"
#include "scene/ScenePlay.h"
#include "scene/KnotWork.h"
#include "scene/LanternWork.h"
#include "scene/Swing.h"
#include "scene/Ties.h"

#include <cmath>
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
                     "bunting_line\tlamp_pole\t5 1.8 0\ttied down\t\n"
                     "bunting_line\tloose\t0 0 9 / -4 0 5\t\t\n";

const Vec3 kAtAerial{0.5f, 0.0f, 0.5f};
const Vec3 kAtLamp{5.5f, 0.0f, 0.0f};
const Vec3 kAtEnd{-4.5f, 0.0f, 4.5f}; ///< where the line lies once it was let go of in the evening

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
    CHECK(t.All().size() == 5 && t.All()[0].Find("lamp_pole") != nullptr);
    CHECK(t.All()[0].Saves() == nullptr && t.All()[1].Saves() != nullptr && t.All()[1].Find("ring") != nullptr && t.All()[1].places.front().facts.empty());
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
        "a\tend\t-\t\t\na\tloose\t0 0 0 / 1 0 0\t\t\n",                 // a thing without a rope
        "a\tend\t0 0 0\t\t\na\tloose\t0 0 0\t\t\n",                     // one point
        "a\tend\t0 0 0\t\t\na\tloose\t0 0 0 / 1 0\t\t\n",               // two numbers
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
    CHECK(t.NextKnot({50.0f, 0.0f, 50.0f}, Moment::Noon, day) == nullptr && t.NextKnot(kAtAerial, Moment::Noon, day) != nullptr); // told before E too
    CHECK(t.Use(kAtAerial, Moment::Noon, day) == Act::Untie && t.Held() != nullptr);
    const dl::Vec3* next = t.NextKnot(kAtAerial, Moment::Noon, day); // where the view turns: the other post, not the one it came from
    CHECK(next != nullptr && std::hypot(next->x - kAtLamp.x, next->z - kAtLamp.z) < std::hypot(next->x - kAtAerial.x, next->z - kAtAerial.z));
    CHECK(t.Use({2.5f, 0, 0}, Moment::Noon, day) == Act::None && t.Held() != nullptr);
    CHECK(t.Use(kAtLamp, Moment::Noon, day) == Act::Tie && t.Held() == nullptr);
    CHECK(day.Where("bunting_line", Moment::Evening) == "lamp_pole");
    CHECK(t.Offer(kAtAerial, Moment::Noon, day) == Act::None && t.Offer(kAtLamp, Moment::Evening, day) == Act::Untie);

    // tied back where it was: nothing is noted, so a change at noon still reaches the evening
    Day same;
    CHECK(t.Use(kAtAerial, Moment::Evening, same) == Act::Untie && t.Use(kAtAerial, Moment::Evening, same) == Act::Tie);
    CHECK(same.Where("bunting_line", Moment::Evening).empty());
    // moved and brought back in two goes too
    CHECK(t.Use(kAtAerial, Moment::Evening, same) == Act::Untie && t.Use(kAtLamp, Moment::Evening, same) == Act::Tie);
    CHECK(same.Where("bunting_line", Moment::Evening) == "lamp_pole");
    CHECK(t.Use(kAtLamp, Moment::Evening, same) == Act::Untie && t.Use(kAtAerial, Moment::Evening, same) == Act::Tie);
    CHECK(same.Where("bunting_line", Moment::Evening).empty());

    // mended at noon, undone in the evening and let go: on the ground, and what was done at noon still counts
    Day mended = day;
    CHECK(t.Use(kAtLamp, Moment::Evening, mended) == Act::Untie && t.LetGo(Moment::Evening, mended));
    CHECK(t.All()[0].Lies(mended, Moment::Evening) && !AerialBent(t, mended, Moment::Night) && !tie::FlagsLeft(t, mended));

    // walked off with it: the farthest place is 11.2 m from the end
    CHECK(t.Use(kAtLamp, Moment::Noon, day) == Act::Untie);
    CHECK(!t.Update({0, 0, -3}, Moment::Noon, day) && t.Held() != nullptr);
    CHECK(t.Update({0, 0, -5}, Moment::Noon, day) && t.Held() == nullptr);
    CHECK(day.Where("bunting_line", Moment::Noon).empty() && !t.LetGo(Moment::Noon, day));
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

/// The torn bunting of the storm night (DESIGN 8.8): on the bent pole unless she took the line off it in the evening, and the same after a save.
void TestFlagsLeft()
{
    Ties t = Lines();
    const auto left = [&t](const Day& day) // as it is, and as a save gives it back
    {
        const char* path = "test_ties_flags.tmp";
        std::string error;
        Day kept;
        CHECK(day.SaveFile(path) && kept.LoadFile(path, error));
        std::filesystem::remove(path);
        CHECK(tie::FlagsLeft(t, kept) == tie::FlagsLeft(t, day) && AerialBent(t, kept, Moment::Night) == AerialBent(t, day, Moment::Night));
        return tie::FlagsLeft(t, day);
    };
    Day day;
    CHECK(left(day)); // never untied
    t.Use(kAtAerial, Moment::Noon, day);
    t.LetGo(Moment::Noon, day);
    CHECK(left(day) && day.Where("bunting_line", Moment::Night).empty()); // left loose at noon: somebody ties it on again

    Day lamp;
    t.Use(kAtAerial, Moment::Evening, lamp);
    t.Use(kAtLamp, Moment::Evening, lamp);
    CHECK(!left(lamp) && AerialBent(t, lamp, Moment::Night));

    Day carried;
    t.Use(kAtAerial, Moment::Evening, carried);
    t.LetGo(Moment::Evening, carried);
    CHECK(!left(carried) && AerialBent(t, carried, Moment::Night) && !Saved(t, carried) && t.Held() == nullptr);
    Day back = carried; // the next time she ties it to the pole herself
    CHECK(t.Use(kAtEnd, Moment::Evening, back) == Act::TakeUp && t.Use(kAtAerial, Moment::Evening, back) == Act::Tie);
    CHECK(left(back));
    t.Use(kAtAerial, Moment::Noon, carried); // and the right act at noon still counts after the vain one of the evening
    t.Use(kAtLamp, Moment::Noon, carried);
    CHECK(!left(carried) && !AerialBent(t, carried, Moment::Night) && Saved(t, carried));
}

/// Let go of in the evening the line lies on the ground, however she let go, and is there the next time too; at noon somebody ties it again (DESIGN 3.6).
void TestLies()
{
    const ledger::Table rules = Rules();
    const char* path = "test_ties_lies.tmp";
    std::string error;
    ScenePlay play;
    play.Ties() = Lines();
    play.SetRules(&rules);
    Ties& t = play.Ties();
    const tie::Line& line = t.All()[0];
    const auto lies = [&] { return line.Lies(play.Progress(), Moment::Evening); };
    play.Follow(Moment::Evening, {});
    CHECK(!lies() && t.Offer(kAtEnd, Moment::Evening, play.Progress()) == Act::None);

    // carried off: she comes back to it, and a save keeps it
    CHECK(t.Use(kAtAerial, Moment::Evening, play.Progress()) == Act::Untie);
    play.Follow(Moment::Night, {});
    play.Follow(Moment::Evening, {});
    CHECK(lies() && t.Offer(kAtAerial, Moment::Evening, play.Progress()) == Act::None && t.Offer(kAtLamp, Moment::Evening, play.Progress()) == Act::None);
    Day kept;
    CHECK(play.Progress().SaveFile(path) && kept.LoadFile(path, error) && line.Lies(kept, Moment::Evening));
    std::filesystem::remove(path);
    Vec3 knot{};
    float post = 1.0f;
    CHECK(t.KnotAt(kAtEnd, Moment::Evening, play.Progress(), knot, post) && knot.x == -4.0f && knot.z == 5.0f && post == 0.0f);

    // picked up and walked off with: it falls again, and is tied to the lamp the time after
    CHECK(t.Use(kAtEnd, Moment::Evening, play.Progress()) == Act::TakeUp && t.Held() == &line);
    CHECK(t.Update({0, 0, -5}, Moment::Evening, play.Progress()) && t.Held() == nullptr && lies());
    CHECK(t.Use(kAtEnd, Moment::Evening, play.Progress()) == Act::TakeUp && t.Use(kAtLamp, Moment::Evening, play.Progress()) == Act::Tie && !lies());

    // noon: tied to the pole again, in every way of letting go, and nothing lies there in the evening
    ScenePlay noon;
    noon.Ties() = Lines();
    noon.Follow(Moment::Noon, {});
    CHECK(noon.Ties().Use(kAtAerial, Moment::Noon, noon.Progress()) == Act::Untie && noon.Ties().Update({0, 0, -5}, Moment::Noon, noon.Progress()));
    CHECK(noon.Ties().Use(kAtAerial, Moment::Noon, noon.Progress()) == Act::Untie);
    noon.Follow(Moment::Evening, {});
    CHECK(noon.Ties().Offer(kAtAerial, Moment::Evening, noon.Progress()) == Act::Untie && !noon.Ties().All()[0].Lies(noon.Progress(), Moment::Evening));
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
    // with both in reach it goes to the other one, though the one it came from is nearer
    Day other;
    CHECK(t.Use({20.5f, 0, 0}, Moment::Noon, other) == Act::Untie && t.Use({20.5f, 0, 0}, Moment::Noon, other) == Act::Tie &&
          t.All()[1].Tied(other, Moment::Noon).name == "ring");
    CHECK(t.Use({22, 0, 0}, Moment::Evening, day) == Act::Untie && t.Use({20, 0, 0}, Moment::Evening, day) == Act::Tie);
    CHECK(tie::Storm(t, rules, day, error) && !day.Has("awning")); // taken off again in the evening
}

/// The keg and the candles: lines without a rope, asked of the real table's answers for them (tests/test_ledger.cpp holds it to these).
void TestBare()
{
    Ties t;
    std::string error;
    CHECK(t.Parse("loft_keg\tend\t-\t\t\nloft_keg\tquay\t0 1.3 0\tbelow the tide line, open sky\t0.25\nloft_keg\troof\t9 5.6 0\topen sky\t0.25\n"
                  "door_candles\tend\t-\t\t\ndoor_candles\tcandles\t30 1.2 0\topen sky\t1.8\ndoor_candles\tlamps\t30 1.2 0\topen sky\t1.8\n",
                  error));
    CHECK(!t.Parse("x\tend\t0 0 0\t\t\nx\ta\t-\t\t\nx\tb\t1 0 0\t\t\n", error)); // only an end can be missing
    CHECK(!t.Parse("bucket\tend\t-\t\t\nbucket\ta\t0 0 0\t\t\nbucket\tb\t1 0 0\t\t\n", error) && error.find("bucket") == 0); // no thing to show
    const auto& keg = t.All()[0];
    const auto& candles = t.All()[1];
    CHECK(keg.bare && !keg.Changes() && candles.bare && candles.Changes());
    ledger::Table rules{{"the aerial", "the barrel", "a candle", "a lamp under glass"},
                        {"open sky", tie::kAerialFact, "below the tide line"},
                        {"noise", "received", "washed away", "out", "lit"},
                        {{0, 2, 0, 0}, {0, 0, 0, 1}, {1, 4, 0, 2}, {2, 1, 0, 3}, {3, 0, 0, 4}}};
    Day day;
    CHECK(tie::Storm(t, rules, day, error) && !day.Has("barrel") && !day.Has("candles"));
    // the keg: up with it, any way she likes, and down beside her
    const Vec3 quay{1.0f, 1.0f, 0.0f};
    const Vec3 roof{8.0f, 5.3f, 0.0f};
    CHECK(t.Offer(quay, Moment::Night, day) == Act::None);
    CHECK(t.Use(quay, Moment::Evening, day) == Act::TakeUp && t.Held() == &keg);
    CHECK(!t.Update({90, 0, 90}, Moment::Evening, day) && t.Held() == &keg); // nothing holds it back
    CHECK(t.Offer({30, 1, 0}, Moment::Evening, day) == Act::None);          // her hands are full
    CHECK(t.Offer({8.8f, 5.3f, 0}, Moment::Evening, day) == Act::None);     // she stands where it would be
    CHECK(t.Offer({8.6f, 5.3f, 0}, Moment::Evening, day) == Act::PutDown);  // walked up to it, a hand's breadth is enough
    CHECK(t.Offer({8, 1, 0}, Moment::Evening, day) == Act::None);           // below the roof
    CHECK(t.Use(roof, Moment::Evening, day) == Act::PutDown && t.Held() == nullptr);
    CHECK(keg.Tied(day, Moment::Noon).name == "quay" && keg.Tied(day, Moment::Night).name == "roof");
    CHECK(tie::Storm(t, rules, day, error) && day.Has("barrel"));
    // left in the middle of the way, it is on the quay again
    CHECK(t.Use(roof, Moment::Evening, day) == Act::TakeUp && t.LetGo(Moment::Evening, day));
    CHECK(tie::Storm(t, rules, day, error) && !day.Has("barrel"));
    // the candles: from either of the two blocks, and once
    const Vec3 block{31.5f, 1.0f, 2.5f};
    CHECK(t.Use(block, Moment::Noon, day) == Act::Change && t.Held() == nullptr && candles.Tied(day, Moment::Evening).name == "lamps");
    CHECK(tie::Storm(t, rules, day, error) && day.Has("candles"));
    CHECK(t.Use(block, Moment::Noon, day) == Act::None && t.Use(block, Moment::Evening, day) == Act::None);
    CHECK(tie::Storm(t, rules, day, error) && day.Has("candles"));
    rules.results.back() = "bright";
    CHECK(!tie::Storm(t, rules, day, error)); // a table without its result is refused
}

/// The lantern at the lighthouse door: one press at noon and it burns in the night; a second press does nothing.
void TestLantern()
{
    Ties t;
    std::string error;
    CHECK(t.Parse("door_lantern\tend\t-\t\t\ndoor_lantern\tyard\t0 1 0\topen sky\t0.6\ndoor_lantern\teaves\t0 1 0\tunder the eaves\t0.6\n", error));
    ledger::Table rules{{"the aerial", "a candle"}, {"open sky", tie::kAerialFact, tie::kEavesFact}, {"noise", "received", "out", "lit"},
                        {{0, 2, 0, 0}, {0, 0, 0, 1}, {1, 1, 0, 2}, {1, 4, 0, 3}}};
    Day day;
    const Vec3 beside{1.2f, 0, 0};
    CHECK(tie::Storm(t, rules, day, error) && !day.Has("lantern"));
    CHECK(t.Offer(beside, Moment::Noon, day) == Act::Hang && t.Use(beside, Moment::Noon, day) == Act::Hang && t.Held() == nullptr);
    CHECK(tie::Storm(t, rules, day, error) && day.Has("lantern"));
    CHECK(t.Offer(beside, Moment::Noon, day) == Act::None && t.Use(beside, Moment::Evening, day) == Act::None && day.Has("lantern"));
}

/// E a metre and a half from a knot: she walks up, turns, the line changes as the hands are there, then she is free.
void TestKnotWork()
{
    constexpr float kDt = 1.0f / 60.0f;
    constexpr float kPace = 1.0f;
    constexpr float kPost = 0.1f;
    const dl::Vec3 knot{0.0f, 1.6f, 1.5f};
    for (const float wall : {0.0f, 0.8f}) // nothing in the way, and a post that stops her 0.8 m before the knot
    {
        tie::KnotWork work;
        dl::Vec3 feet{};
        float heading = 2.0f;
        int starts = 0;
        int changes = 0;
        float sinceStart = 0.0f;
        work.Begin(knot, kPost, feet, kPace);
        CHECK(work.Busy() && work.WalksUp());
        int frames = 0;
        for (; work.Busy() && frames < 600; ++frames)
        {
            const tie::KnotWork::Now now = work.Update(kDt, feet, heading);
            sinceStart += starts > 0 ? kDt : 0.0f;
            starts += now.starts ? 1 : 0;
            changes += now.changes ? 1 : 0;
            CHECK(!now.starts || std::fabs(heading) < tie::KnotWork::kFacing);
            CHECK(!now.changes || std::fabs(sinceStart - tie::KnotWork::kChange) < 2.0f * kDt);
            feet.z = work.WalksUp() ? std::fmin(feet.z + kPace * kDt, knot.z - wall) : feet.z;
            heading += (work.Heading(feet) - heading) * 0.2f;
        }
        CHECK(starts == 1 && changes == 1 && frames < (wall > 0.0f ? 165 : 180));
        CHECK(std::fabs(knot.z - feet.z - std::fmax(wall, tie::KnotWork::kArm + kPost)) < 0.03f);
    }
    // round the corner of a table she comes nearer at 0.6 of her pace and still gets to the knot
    tie::KnotWork round;
    Vec3 at{};
    round.Begin(knot, kPost, at, kPace);
    while (round.WalksUp())
    {
        at.z += 0.6f * kPace * kDt;
        round.Update(kDt, at, 0.0f);
    }
    CHECK(std::fabs(knot.z - at.z - tie::KnotWork::kArm - kPost) < 0.03f);
    tie::KnotWork stopped;
    stopped.Begin(knot, kPost, {}, kPace);
    stopped.Stop();
    CHECK(!stopped.Busy() && !stopped.Update(kDt, {}, 0.0f).changes);
}

/// The lantern from its stone to its hook: from three sides of the stone, the last nearer than her hands need.
void TestLanternWork()
{
    using Work = tie::LanternWork;
    constexpr float kDt = 1.0f / 60.0f;
    constexpr float kPace = 1.04f;
    constexpr float kBody = 0.42f; // nearer than this the stone stops her middle
    const Vec3 stone{0.0f, 0.86f, 0.0f};
    const Vec3 hook{-0.1f, 1.55f, 2.7f};
    const Vec3 stand{0.3f, 0.0f, 2.62f};
    const auto off = [](const Vec3& a, const Vec3& b) { return std::hypot(a.x - b.x, a.y - b.y, a.z - b.z); };
    for (const Vec3& start : {Vec3{0.4f, 0, 1.5f}, Vec3{1.5f, 0, 0}, Vec3{-0.3f, 0, 0.3f}})
    {
        Work work;
        Vec3 feet = start;
        float heading = 1.0f;
        int takes = 0;
        int hangs = 0;
        int changes = 0;
        Vec3 ring = stone;
        work.Begin(stone, hook, stand, feet, kPace);
        int frames = 0;
        for (; work.Busy() && frames < 900; ++frames)
        {
            const Work::Now now = work.Update(kDt, feet, heading);
            takes += now.takes ? 1 : 0;
            hangs += now.hangs ? 1 : 0;
            changes += now.changes ? 1 : 0;
            if (now.takes || now.hangs) // the ring is where the clip has it: ahead of her and to her right
            {
                const Vec3& place = now.takes ? stone : hook;
                const Work::Reach reach = now.takes ? Work::kTake : Work::kHang;
                const float dx = place.x - feet.x;
                const float dz = place.z - feet.z;
                CHECK(std::fabs(dx * std::sin(heading) + dz * std::cos(heading) - reach.ahead) < 0.03f);
                CHECK(std::fabs(dx * std::cos(heading) - dz * std::sin(heading) - reach.right) < 0.03f);
            }
            const Vec3 fist{feet.x + 0.3f * std::cos(heading), 1.0f, feet.z - 0.3f * std::sin(heading)};
            const Vec3 before = ring;
            ring = work.Moves() ? work.Ring(fist) : changes > 0 ? hook : stone;
            CHECK(off(ring, before) < 0.2f); // half a metre from this fist to the ring goes in steps too
            const float way = work.Heading(feet);
            feet.x += std::sin(way) * kPace * work.Pace(feet) * kDt;
            feet.z += std::cos(way) * kPace * work.Pace(feet) * kDt;
            const float away = std::hypot(feet.x, feet.z);
            const float out = std::fmax(kBody / away, 1.0f);
            feet = {feet.x * out, 0.0f, feet.z * out};
            heading += std::remainder(way - heading, 6.2831853f) * 0.2f;
        }
        CHECK(takes == 1 && hangs == 1 && changes == 1 && frames < 600);
        CHECK(off(feet, stand) < 0.02f);
    }
    // something holds her half way to the hook: the work ends, and nothing has changed
    Work held;
    held.Begin(stone, hook, stand, {0.0f, 0.0f, 0.431f}, kPace);
    bool carried = false;
    bool changed = false;
    for (int i = 0; i < 300; ++i)
    {
        changed = held.Update(kDt, {0.0f, 0.0f, 0.431f}, held.Heading({0.0f, 0.0f, 0.431f})).changes || changed;
        carried = carried || held.Moves();
    }
    CHECK(carried && !changed && !held.Busy() && !held.Moves());
    held.Begin(stone, hook, stand, {1.0f, 0.0f, 0.0f}, kPace); // the same on the way to the stone
    for (int i = 0; i < 60; ++i)
    {
        CHECK(!held.Update(kDt, {1.0f, 0.0f, 0.0f}, 0.0f).takes);
    }
    CHECK(!held.Busy());
    held.Begin(stone, hook, stand, {1.0f, 0.0f, 0.0f}, kPace);
    held.Stop();
    CHECK(!held.Busy() && !held.Update(kDt, {}, 0.0f).changes);
}

/// The lantern in a turn on the spot, in the walk after it and set down on its hook, at three frame rates.
void TestSwing()
{
    constexpr float kDegree = 0.01745329f;
    for (const float dt : {1.0f / 144.0f, 1.0f / 60.0f, 1.0f / 20.0f})
    {
        dl::Swing swing;
        const auto play = [&](float from, float to, const auto& handAt) {
            float most = 0.0f;
            for (float t = from; t < to; t += dt)
            {
                swing.Update(dt, handAt(t));
                most = std::fmax(most, std::hypot(swing.Lean().x, swing.Lean().z) / kDegree);
            }
            return most;
        };
        const auto still = [](float) { return Vec3{0.0f, 1.0f, 0.35f}; };
        CHECK(play(0.0f, 0.5f, still) == 0.0f && swing.Still()); // not from where it hung before
        const auto turn = [](float t) { const float a = 12.6f * std::fmin(t, 0.2f); return Vec3{0.35f * std::sin(a), 1.0f, 0.35f * std::cos(a)}; };
        const float turned = play(0.0f, 0.8f, turn);
        CHECK(turned > 3.0f && turned < 7.0f);
        CHECK(play(0.8f, 2.3f, turn) < turned && play(2.3f, 3.0f, turn) < 0.5f);
        CHECK(play(3.0f, 4.0f, turn) < 0.25f && swing.Still());
        swing.Rest();
        const auto walk = [](float t) { return Vec3{0.02f * std::sin(6.0f * t), 1.0f, 1.04f * t + 0.02f * std::sin(12.0f * t)}; };
        play(0.0f, 2.0f, walk);
        CHECK(play(2.0f, 4.0f, walk) < 2.5f);
    }
    // a stall of a second with the hand far away, again and again: it leans, and does not swing itself up
    dl::Swing slow;
    for (int i = 0; i < 40; ++i)
    {
        slow.Update(1.0f, {i % 2 == 0 ? 0.0f : 3.0f, 0.0f, 0.0f});
        CHECK(std::fabs(slow.Lean().x) < 15.0f * kDegree);
    }
    const Vec3 before = slow.Lean();
    slow.Update(0.0f, {9.0f, 0.0f, 0.0f});
    CHECK(slow.Lean().x == before.x); // a pause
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
    CHECK(play.Ties().Held() == nullptr && !play.Progress().Has("aerial") && tie::FlagsLeft(play.Ties(), play.Progress()));

    play.Follow(Moment::Evening, {}); // carried off from the evening
    CHECK(play.Ties().Use(kAtAerial, Moment::Evening, play.Progress()) == Act::Untie);
    for (int i = 0; i < 15 && play.Moment() != Moment::Night; ++i)
    {
        play.Update(in);
    }
    CHECK(play.Moment() == Moment::Night && !tie::FlagsLeft(play.Ties(), play.Progress()));
}

void TestLeave()
{
    const char* path = "test_ties_leave.tmp";
    const ledger::Table rules = Rules();
    std::string error;
    std::filesystem::remove(path);
    {
        ScenePlay first; // before the first photo: a save would tell that she knows the camera
        CHECK(first.OpenSave(path, error) && first.Leave() && !std::filesystem::exists(path));
        first.Follow(Moment::Noon, {}); // but what is done in the first photo is kept
        CHECK(first.Leave() && std::filesystem::exists(path));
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
    // the results the night has not shown go with the save, and are given once
    play.Progress().Set("aerial");
    play.Progress().Set("stair");
    const std::set<std::string> shown{"stair"};
    CHECK(play.Leave(&shown) && kept.LoadFile(path, error));
    CHECK(kept.TakeUnseen() == std::set<std::string>{"aerial"} && kept.TakeUnseen().empty());
    std::filesystem::remove(path);
}

/// A try in vain is told by one reason: the hour if she was there in the evening, else that the line went back to its first place.
void TestVain()
{
    CHECK(dl::tie::VainScene("bunting_line", true, Moment::Noon) == "bunting_line_loose");
    CHECK(dl::tie::VainScene("bunting_line", true, Moment::Evening) == "bunting_line_late");
    CHECK(dl::tie::VainScene("bunting_line", false, Moment::Evening) == "bunting_line_late");
}

} // namespace

int main()
{
    TestTable();
    TestHands();
    TestStorm();
    TestFlagsLeft();
    TestLies();
    TestBentKnot();
    TestKept();
    TestBare();
    TestLantern();
    TestKnotWork();
    TestLanternWork();
    TestSwing();
    TestPlay();
    TestLeave();
    TestVain();
    std::printf("ties: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
