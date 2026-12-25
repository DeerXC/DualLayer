// test_sight.cpp - Sora's sight without a window (src/scene/Sight.h, docs/DESIGN.md 3.15).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_sight.cpp src/core/Config.cpp -o test_sight
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only sight
// What is checked:
//   1. the cone: just inside and just outside its two sides and its far edge, the far edge itself, the facing of
//      any length, the heights left out, a facing turned to +X, a facing of no length that sees nothing
//   2. behind her: outside the cone and no fade, at any distance; the stop holds there too
//   3. the fade: 0 at the far edge, 1 at the stop distance and nearer, a straight line between, 0 outside the cone
//   4. the stop: just inside and just outside the stop distance
//   5. the finale: two of the three threads leave the stop; the third lifts it, the fade still works; the three names
//      are flags of scene/Day.h Threads
//   6. the line: once on coming up to the stop, not again while held there, again after stepping back [sight] rearm
//      or after Reset at a new noon visit
//   7. the watch: they meet at noon on one level only; a step nearer inside the circle is held, one away is not, none
//      after the finale is open; the line stays its 3 s; the fade follows and goes when they no longer meet
//   8. [sight]: read and held to its ranges, the defaults those of config/default.ini
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Sight.h"
#include "scene/Walk.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>

namespace
{

using dl::Vec3;
using dl::day::Day;
using dl::sight::Look;
using dl::sight::Seen;
using dl::sight::SightSettings;

constexpr float kPi = 3.14159265f;

/// The place `distance` from (0, 0, 0) on the ground, `degrees` from +Z toward +X.
Vec3 At(float distance, float degrees)
{
    const float a = degrees * kPi / 180.0f;
    return {distance * std::sin(a), 0.0f, distance * std::cos(a)};
}

const Vec3 kSora{0.0f, 0.0f, 0.0f};
const Vec3 kAhead{0.0f, 0.0f, 1.0f}; // facing +Z

void TestCone()
{
    const SightSettings s{}; // 90 degrees, 12 m, stop 4 m
    const Day day;
    // the sides: half of 90 each way
    CHECK(Look(kSora, kAhead, At(8.0f, 44.0f), day, s).inCone);
    CHECK(!Look(kSora, kAhead, At(8.0f, 46.0f), day, s).inCone);
    CHECK(Look(kSora, kAhead, At(8.0f, -44.0f), day, s).inCone);
    CHECK(!Look(kSora, kAhead, At(8.0f, -46.0f), day, s).inCone);
    // the far edge, itself inside
    CHECK(Look(kSora, kAhead, At(11.99f, 0.0f), day, s).inCone);
    CHECK(Look(kSora, kAhead, At(12.0f, 0.0f), day, s).inCone);
    CHECK(!Look(kSora, kAhead, At(12.01f, 0.0f), day, s).inCone);
    // a facing of any length, the heights left out: 6 m up and 11 m ahead is 11 m on the ground, inside 12, where
    // measured through the air (12.5 m) it would be outside
    CHECK(Look(kSora, {0.0f, 3.0f, 5.0f}, At(8.0f, 44.0f), day, s).inCone);
    CHECK(Look(kSora, kAhead, {0.0f, 6.0f, 11.0f}, day, s).inCone);
    // Sora elsewhere, facing +X: ahead of her along +X in, along +Z out
    const Vec3 sora{10.0f, 2.0f, -5.0f};
    const Vec3 east{1.0f, 0.0f, 0.0f};
    CHECK(Look(sora, east, {16.0f, 0.0f, -5.0f}, day, s).inCone);
    CHECK(!Look(sora, east, {10.0f, 0.0f, 1.0f}, day, s).inCone);
    // a narrower cone of 30 degrees: 14 off the facing in, 16 out
    SightSettings narrow;
    narrow.angle = 30.0f;
    CHECK(Look(kSora, kAhead, At(8.0f, 14.0f), day, narrow).inCone);
    CHECK(!Look(kSora, kAhead, At(8.0f, 16.0f), day, narrow).inCone);
    // a facing of no length on the ground sees nothing
    const Seen none = Look(kSora, {0.0f, 1.0f, 0.0f}, At(8.0f, 0.0f), day, s);
    CHECK(!none.inCone && none.fade == 0.0f);
    // the distance is measured on the ground
    CHECK(std::fabs(Look(kSora, kAhead, {3.0f, 9.0f, 4.0f}, day, s).distance - 5.0f) < 1.0e-5f);
}

void TestBehind()
{
    const SightSettings s{};
    const Day day;
    for (float d : {1.0f, 3.0f, 6.0f, 11.0f})
    {
        const Seen seen = Look(kSora, kAhead, At(d, 180.0f), day, s);
        CHECK(!seen.inCone && seen.fade == 0.0f);
    }
    // the side, square to her facing: outside a cone of 90
    CHECK(!Look(kSora, kAhead, At(6.0f, 90.0f), day, s).inCone);
    // near her back the stop holds all the same (DESIGN 8.11: whenever she comes near)
    CHECK(Look(kSora, kAhead, At(3.0f, 180.0f), day, s).stopped);
}

void TestFade()
{
    const SightSettings s{};
    const Day day;
    const auto fade = [&](float d) { return Look(kSora, kAhead, At(d, 0.0f), day, s).fade; };
    CHECK(fade(12.0f) == 0.0f);
    CHECK(std::fabs(fade(10.0f) - 0.25f) < 1.0e-5f);
    CHECK(std::fabs(fade(8.0f) - 0.5f) < 1.0e-5f);
    CHECK(std::fabs(fade(6.0f) - 0.75f) < 1.0e-5f);
    CHECK(fade(4.0f) == 1.0f && fade(2.0f) == 1.0f && fade(0.0f) == 1.0f);
    // rising as she comes nearer, never above 1
    bool rising = true;
    float last = -1.0f;
    for (float d = 12.0f; d >= 0.0f; d -= 0.25f)
    {
        const float f = fade(d);
        rising = rising && f >= last && f <= 1.0f;
        last = f;
    }
    CHECK(rising);
    // the same distance at the side of the cone fades as much as on its middle line
    CHECK(std::fabs(Look(kSora, kAhead, At(8.0f, 40.0f), day, s).fade - 0.5f) < 1.0e-5f);
    // outside: nothing
    CHECK(Look(kSora, kAhead, At(8.0f, 60.0f), day, s).fade == 0.0f);
    CHECK(fade(12.5f) == 0.0f);
}

void TestStop()
{
    const SightSettings s{};
    const Day day;
    CHECK(Look(kSora, kAhead, At(3.9f, 0.0f), day, s).stopped);
    CHECK(!Look(kSora, kAhead, At(4.1f, 0.0f), day, s).stopped);
}

void TestFinale()
{
    const SightSettings s{};
    Day day;
    // the three names are flags a Day keeps for the threads
    for (const char* flag : dl::sight::kFinaleThreads)
    {
        const auto& t = dl::day::Threads();
        CHECK(std::find(t.begin(), t.end(), std::string(flag)) != t.end());
    }
    day.Set("aerial");
    day.Set("sea_watch");
    day.Set("awning");
    day.Set("candles");
    CHECK(!dl::sight::FinaleOpen(day) && Look(kSora, kAhead, At(2.0f, 0.0f), day, s).stopped);
    day.Set("stair");
    CHECK(dl::sight::FinaleOpen(day));
    const Seen seen = Look(kSora, kAhead, At(2.0f, 0.0f), day, s);
    CHECK(!seen.stopped && seen.inCone && seen.fade == 1.0f);
    CHECK(!Look(kSora, kAhead, At(1.0f, 180.0f), day, s).stopped);
    // the stair alone does not open it
    Day stairOnly;
    stairOnly.Set("stair");
    CHECK(!dl::sight::FinaleOpen(stairOnly));
}

void TestLine()
{
    const SightSettings s{}; // stop 4 m, rearm 1 m
    const Day day;
    dl::sight::StopLine line;
    const auto said = [&](float d) { return line.Update(Look(kSora, kAhead, At(d, 180.0f), day, s), s); };
    CHECK(!said(8.0f));
    CHECK(said(3.9f));   // comes up to the stop
    CHECK(!said(4.0f));  // held on the circle
    CHECK(!said(4.5f));  // a step back, not far enough
    CHECK(!said(3.95f)); // up again: not said again
    CHECK(!said(5.5f));  // back beyond 4 + 1
    CHECK(said(3.99f));  // up again: said
    // the visit ends with her held on the circle; at the next noon visit the line is said again
    CHECK(!said(4.0f));
    line.Reset();
    CHECK(said(4.0f));
    // the finale: never said
    Day done;
    done.Set("aerial");
    done.Set("sea_watch");
    done.Set("stair");
    dl::sight::StopLine open;
    CHECK(!open.Update(Look(kSora, kAhead, At(2.0f, 0.0f), done, s), s));
    CHECK(std::string(dl::sight::kStopEntry) == "sight.stop");
}

void TestWalk()
{
    using dl::Vec3;
    dl::walk::Ways ways;
    std::string error;
    CHECK(ways.Parse("N1\t0 0 0; 0 0 4; 4 1 4\n", error));
    CHECK(ways.Find("N2") == nullptr && ways.Find("N1") != nullptr && ways.Find("N1")->size() == 3);
    CHECK(!ways.Parse("E1\t0 0 0; 1 0 0\n", error)); // she is met at noon only
    CHECK(!ways.Parse("N1\t0 0 0\n", error));
    CHECK(!ways.Parse("N1\t0 0 0; 0 0 0\n", error));
    CHECK(!ways.Parse("N1\t0 0 0; 1 0 x\n", error));
    CHECK(ways.Find("N1")->size() == 3); // the ways of before are kept

    dl::walk::Walker sora;
    CHECK(!sora.There() && sora.AtEnd());
    sora.Start(ways.Find("N1"));
    const float dt = 1.0f / 60.0f;
    const auto pass = [&](float seconds, const Vec3& nagi)
    {
        for (float t = 0.0f; t < seconds; t += dt)
        {
            sora.Update(dt, nagi);
        }
    };
    pass(5.0f, {0.0f, 20.0f, 0.0f});
    CHECK(sora.Feet().z == 0.0f); // Nagi is on the tower above: not near
    pass(1.0f, {0.0f, 0.0f, 3.0f});
    CHECK(sora.Feet().z == 0.0f); // in her way
    pass(1.0f, {0.0f, 0.0f, -5.0f});
    CHECK(std::fabs(sora.Feet().z - dl::walk::kSpeed) < 0.05f);
    pass(10.0f, {0.0f, 30.0f, -5.0f}); // once off she goes on, to the end
    CHECK(sora.AtEnd() && sora.Feet().x == 4.0f && sora.Feet().y == 1.0f);
    CHECK(std::fabs(sora.Yaw() - 1.5708f) < 0.1f); // along the last stretch, +x
    sora.Start(nullptr);
    CHECK(!sora.There());

    CHECK(ways.Load("data/sora.tsv", error));
    CHECK(ways.Find("N1") != nullptr && ways.Find("N2") != nullptr && ways.Find("N3") != nullptr && ways.Find("N6") != nullptr);
}

void TestWatch()
{
    using dl::day::Moment;
    using dl::sight::Meets;
    CHECK(Meets(true, Moment::Noon, 1.0f, 3.4f) && !Meets(true, Moment::Noon, 1.0f, 3.6f)); // a street above
    CHECK(!Meets(false, Moment::Noon, 1.0f, 1.0f) && !Meets(true, Moment::Evening, 1.0f, 1.0f));

    const SightSettings s{};
    const Vec3 sora{0, 0, 0};
    const Vec3 facing{0, 0, 1};
    Day day;
    dl::sight::Watch w;
    CHECK(!w.HoldsBack(true, sora, {0, 0, 4.2f}, {0, 0, 4.1f}, day, s)); // still outside
    CHECK(!w.HoldsBack(true, sora, {0, 0, 3.0f}, {0, 0, 3.1f}, day, s)); // inside, on her way out
    CHECK(!w.HoldsBack(false, sora, {0, 0, 4.1f}, {0, 0, 3.9f}, day, s));
    CHECK(!w.Update(true, Look(sora, facing, {0, 0, 4.1f}, day, s), s, 0.0f));
    CHECK(w.HoldsBack(true, sora, {0, 0, 4.1f}, {0, 0, 3.9f}, day, s));
    // held at 4.1 m, outside the circle: the line begins all the same, once, and stays 3 s
    constexpr float kDt = 0.125f;
    CHECK(w.Update(true, Look(sora, facing, {0, 0, 4.1f}, day, s), s, kDt));
    CHECK(!w.Update(true, Look(sora, facing, {0, 0, 4.1f}, day, s), s, kDt));
    for (int i = 0; i < 21; ++i)
    {
        w.Update(true, Look(sora, facing, {0, 0, 4.1f}, day, s), s, kDt);
    }
    CHECK(w.LineLeft() > 0.0f && w.Fade() > 0.95f && w.Fade() < 1.0f);
    w.Update(false, Look(sora, facing, {0, 0, 4.1f}, day, s), s, kDt);
    CHECK(w.LineLeft() == 0.0f);
    for (int i = 0; i < 24; ++i)
    {
        w.Update(false, Look(sora, facing, {0, 0, 4.1f}, day, s), s, kDt);
    }
    CHECK(w.Fade() < 0.01f);
    w.NewVisit();
    CHECK(w.Update(true, Look(sora, facing, {0, 0, 4.0f}, day, s), s, kDt)); // said again in another photo

    for (const char* flag : dl::sight::kFinaleThreads)
    {
        day.Set(flag);
    }
    CHECK(!w.HoldsBack(true, sora, {0, 0, 4.1f}, {0, 0, 3.9f}, day, s));
}

void TestSettings()
{
    using dl::sight::ReadSightSettings;
    dl::Config c;
    c.ParseString("[sight]\nangle = 400\ndistance = 1\nstop_distance = 9\nrearm = nan\n");
    const SightSettings r = ReadSightSettings(c);
    CHECK(r.angle == 180.0f && r.distance == 2.0f && r.stopDistance == 1.5f && r.rearm == SightSettings{}.rearm);
    c.ParseString("[sight]\nangle = 60\ndistance = 20\nstop_distance = 6\nrearm = 2\n");
    const SightSettings t = ReadSightSettings(c);
    CHECK(t.angle == 60.0f && t.distance == 20.0f && t.stopDistance == 6.0f && t.rearm == 2.0f);
    // the numbers read are the ones used: 60 degrees, so 31 off the facing is outside, 29 inside; 20 m of reach
    const Day day;
    CHECK(Look(kSora, kAhead, At(10.0f, 29.0f), day, t).inCone);
    CHECK(!Look(kSora, kAhead, At(10.0f, 31.0f), day, t).inCone);
    CHECK(std::fabs(Look(kSora, kAhead, At(13.0f, 0.0f), day, t).fade - 0.5f) < 1.0e-5f);
    CHECK(Look(kSora, kAhead, At(5.9f, 180.0f), day, t).stopped);
    // a stop distance not finite in a short cone stays inside it
    c.ParseString("[sight]\ndistance = 3\nstop_distance = inf\n");
    CHECK(ReadSightSettings(c).stopDistance == 2.5f);
    // the shipped config writes the defaults
    dl::Config shipped;
    if (shipped.LoadFile("config/default.ini").errors.empty())
    {
        const SightSettings d{};
        const SightSettings s = ReadSightSettings(shipped);
        CHECK(shipped.Has("sight", "angle") && shipped.Has("sight", "distance"));
        CHECK(shipped.Has("sight", "stop_distance") && shipped.Has("sight", "rearm"));
        CHECK(s.angle == d.angle && s.distance == d.distance && s.stopDistance == d.stopDistance && s.rearm == d.rearm);
    }
    else
    {
        CHECK(false); // config/default.ini not found from the working directory
    }
}

} // namespace

int main()
{
    TestCone();
    TestBehind();
    TestFade();
    TestStop();
    TestFinale();
    TestLine();
    TestWalk();
    TestWatch();
    TestSettings();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
