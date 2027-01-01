// test_ripple.cpp - tests of the change from one scenery to another (docs/DESIGN.md 3.1, 12.1; no window, no GPU):
// src/scene/Scenery.h, src/render/LayerRipple.h. The composite has two sceneries on the screen: the one that is left, outside
// the circle, and the one that is entered, inside it.
// Header-only: there is no .cpp to add to the project. What is checked:
//   1. the sceneries of the moments of a Day and of the festival night, all different, and their names
//   2. every pair of them, both ways: idle -> open -> done; the scenery entered becomes the one on the screen
//   3. two sceneries that share their props or their light are two sceneries; going to the one on the screen is no ripple
//   4. 0 seconds is a cut
//   5. a change asked for while a ripple runs is refused and changes nothing
//   6. the opening only grows while it opens, and stays in 0 .. 1
//   7. a held ripple stands still, for every pair
//   8. the farthest-corner distance (the radius at which the circle covers the whole screen)
// Returns 1 when a check fails.

#include "check.h"
#include "render/LayerRipple.h"
#include "scene/Scenery.h"

#include <cmath>
#include <cstdio>
#include <vector>

using dl::day::Moment;
using dl::scene::Scenery;
using dl::scene::SceneryOf;

namespace
{

/// The three moments of a Day, the festival night, and the calm of the ending (the storm's props, the clear night's light).
const std::vector<Scenery> kAll = {SceneryOf(Moment::Noon), SceneryOf(Moment::Evening), SceneryOf(Moment::Night),
                                   dl::scene::kFestivalNight, dl::scene::kCalm};

bool Near(float a, float b, float eps = 1e-4f)
{
    return std::fabs(a - b) <= eps;
}

/// A ripple that shows `s`.
dl::LayerRipple Showing(const Scenery& s)
{
    dl::LayerRipple r;
    r.GoTo(s, 0.0f);
    return r;
}

void TestSceneries()
{
    CHECK(SceneryOf(Moment::Noon) == (Scenery{dl::scene::kStateNoon, dl::kLightNoon}));
    CHECK(SceneryOf(Moment::Evening) == (Scenery{dl::scene::kStateEvening, dl::kLightEvening}));
    CHECK(SceneryOf(Moment::Night) == (Scenery{dl::scene::kStateStorm, dl::kLightNight}));
    CHECK(dl::scene::kFestivalNight == (Scenery{dl::scene::kStateFestival, dl::kLightClear}));
    for (std::size_t i = 0; i < kAll.size(); ++i)
    {
        for (std::size_t k = 0; k < i; ++k)
        {
            CHECK(!(kAll[i] == kAll[k]));
        }
    }
    const char* const names[] = {"noon", "evening", "night", "clear", "calm"};
    for (std::size_t i = 0; i < kAll.size(); ++i)
    {
        Scenery s;
        CHECK(dl::scene::SceneryByName(names[i], s) && s == kAll[i]);
    }
    Scenery kept = dl::scene::kCalm;
    CHECK(!dl::scene::SceneryByName("dawn", kept) && !dl::scene::SceneryByName("", kept) && kept == dl::scene::kCalm);
    CHECK(dl::LayerRipple{}.OnScreen() == SceneryOf(Moment::Evening)); // the game opens in the evening
}

void TestEveryPair()
{
    for (const Scenery& from : kAll)
    {
        for (const Scenery& to : kAll)
        {
            dl::LayerRipple r = Showing(from);
            CHECK(!r.Active() && r.OnScreen() == from && r.Target() == from && Near(r.Opened(), 0.0f));
            CHECK(r.GoTo(to, 1.0f));
            if (from == to)
            {
                CHECK(!r.Active() && r.OnScreen() == from && r.Target() == from);
                continue;
            }
            CHECK(r.Active() && r.OnScreen() == from && r.Target() == to);
            r.Update(0.5f);
            CHECK(r.Active() && Near(r.Opened(), 0.875f)); // eased: fast at the start (1 - 0.5^3)
            CHECK(r.OnScreen() == from && r.Target() == to);
            r.Update(0.6f);
            CHECK(!r.Active() && r.OnScreen() == to && r.Target() == to && Near(r.Opened(), 0.0f));
            r.Update(1.0f); // an idle ripple ignores the clock
            CHECK(!r.Active() && r.OnScreen() == to);
        }
    }
}

void TestCut()
{
    for (float seconds : {0.0f, -3.0f, std::nanf("")})
    {
        dl::LayerRipple r;
        CHECK(r.GoTo(SceneryOf(Moment::Noon), seconds));
        CHECK(!r.Active() && r.OnScreen() == SceneryOf(Moment::Noon) && r.Target() == SceneryOf(Moment::Noon));
    }
}

void TestRefusal()
{
    dl::LayerRipple r = Showing(SceneryOf(Moment::Night));
    CHECK(r.GoTo(SceneryOf(Moment::Noon), 1.0f));
    r.Update(0.4f);
    const float before = r.Opened();
    CHECK(!r.GoTo(SceneryOf(Moment::Evening), 1.0f)); // another scenery
    CHECK(!r.GoTo(SceneryOf(Moment::Night), 1.0f));   // the way back
    CHECK(!r.GoTo(SceneryOf(Moment::Noon), 1.0f));    // the one it goes to
    CHECK(!r.GoTo(SceneryOf(Moment::Evening), 0.0f)); // a cut
    CHECK(r.Active() && Near(r.Opened(), before));
    CHECK(r.OnScreen() == SceneryOf(Moment::Night) && r.Target() == SceneryOf(Moment::Noon));
    r.Update(0.7f);
    CHECK(!r.Active() && r.OnScreen() == SceneryOf(Moment::Noon));
    CHECK(r.GoTo(SceneryOf(Moment::Night), 1.0f)); // done: the next one is taken
}

void TestMonotonic()
{
    dl::LayerRipple r;
    r.GoTo(SceneryOf(Moment::Night), 1.0f);
    float last = -1.0f;
    int steps = 0;
    while (r.Active() && steps < 100)
    {
        r.Update(0.05f);
        if (r.Active())
        {
            CHECK(r.Opened() >= last && r.Opened() >= 0.0f && r.Opened() <= 1.0f);
            last = r.Opened();
        }
        ++steps;
    }
    CHECK(!r.Active() && steps >= 19 && steps <= 22); // about 1 s / 0.05 s
    CHECK(last > 0.99f);                              // it was almost fully open before it finished
}

/// The way into a photo: the print stands, then comes nearer, ever faster, and is the whole picture before its time is over.
void TestPrint()
{
    dl::LayerRipple r;
    CHECK(r.GoTo(SceneryOf(Moment::Noon), 1.0f, dl::LayerRipple::Shape::Print));
    r.Update(0.2f);
    CHECK(r.Opens() == dl::LayerRipple::Shape::Print && Near(r.Opened(), 0.0f));
    float last = 0.0f;
    float step = 0.0f;
    for (int i = 0; i < 49; ++i)
    {
        r.Update(0.01f);
        CHECK(r.Opened() - last >= step - 1e-4f);
        step = r.Opened() - last;
        last = r.Opened();
    }
    CHECK(last > 0.6f && last < 1.0f);
    r.Update(0.05f); // it fills the screen, and the eye still gets used to the light
    CHECK(r.Active() && Near(r.Opened(), 1.0f) && r.Passed() > dl::LayerRipple::kFills);
    r.Update(0.3f);
    CHECK(!r.Active() && r.OnScreen() == SceneryOf(Moment::Noon));
    CHECK(r.GoTo(SceneryOf(Moment::Night), 1.0f) && r.Opens() == dl::LayerRipple::Shape::Round); // the way back is the circle
}

/// Two times: at the shutter what is left stops, and before the print opens nothing moves at all; a photo is alive as soon as it is seen. On the way
/// back the night waits and then goes on.
void TestPaces()
{
    using Ripple = dl::LayerRipple;
    Ripple r;
    CHECK(Near(r.OuterPace(), 1.0f) && Near(r.TargetPace(), 1.0f) && Near(r.Shows(), 0.0f));
    r.GoTo(SceneryOf(Moment::Night), 0.0f);
    CHECK(r.GoTo(SceneryOf(Moment::Noon), 1.0f, Ripple::Shape::Print));
    CHECK(Near(r.OuterPace(), 1.0f) && Near(r.PrintLight().flash, 1.0f));
    r.Update(Ripple::kStops + 0.01f);
    CHECK(Near(r.OuterPace(), 0.0f) && Near(r.TargetPace(), 0.0f) && Near(r.Shows(), 0.0f) && Near(r.PrintLight().developed, 0.0f));
    r.Update(Ripple::kOpen - Ripple::kStops);
    CHECK(Near(r.OuterPace(), 0.0f) && Near(r.TargetPace(), 1.0f) && Near(r.Shows(), 1.0f) && Near(r.Flown(), 0.0f));
    float flown = 0.0f; // the speed is that of the way: summed up it is the way
    while (r.Active() && r.Passed() < Ripple::kFills)
    {
        r.Update(0.001f);
        flown += 0.001f * r.FlySpeed();
    }
    CHECK(Near(flown, Ripple::kFlies, 0.1f) && Near(r.Flown(), Ripple::kFlies) && r.PrintLight().dazzle > 0.9f);
    r.Update(1.0f);
    CHECK(r.GoTo(SceneryOf(Moment::Night), 1.0f));
    CHECK(Near(r.TargetPace(), 0.0f) && Near(r.OuterPace(), 1.0f));
    while (r.Active() && r.Passed() < 0.96f) // never next to nothing: what is posed divides by the step
    {
        r.Update(0.0001f);
        CHECK(r.TargetPace() == 0.0f || r.TargetPace() >= Ripple::kStirs);
    }
    CHECK(Near(r.TargetPace(), 1.0f));
    // what is heard: silence at the shutter, all of it at the end
    CHECK(Near(Ripple().Heard(), 1.0f));
    Ripple heard;
    heard.GoTo(SceneryOf(Moment::Noon), 1.0f, Ripple::Shape::Print);
    heard.Update(Ripple::kOpens);
    CHECK(Near(heard.Heard(), 0.0f));
    heard.Update(Ripple::kFills - Ripple::kOpens);
    CHECK(Near(heard.Heard(), 1.0f));
}

/// The print stands whole on the screen with its paper, and at the end the paper is past the screen's edges.
void TestPrintSquare()
{
    const dl::PrintSquare first = dl::PrintAt(0.0f, 0.78f, 16.0f / 9.0f);
    CHECK(Near(first.half, 0.39f) && first.foot > 2.0f * first.edge);
    CHECK(first.half + first.foot < 0.5f);
    const dl::PrintSquare last = dl::PrintAt(1.0f, 0.78f, 16.0f / 9.0f);
    CHECK(Near(last.half, 8.0f / 9.0f));
    CHECK(Near(dl::PrintAt(1.0f, 0.78f, 0.5f).half, 0.5f)); // a window higher than wide
}

void TestHold()
{
    // --perf and --shots: the circle stands where it was put, both sceneries on the screen, and time does not move it
    for (const Scenery& from : kAll)
    {
        for (const Scenery& to : kAll)
        {
            dl::LayerRipple r = Showing(from);
            r.Hold(to, 0.5f);
            r.Update(5.0f);
            CHECK(r.Active() && Near(r.Opened(), 0.875f) && r.OnScreen() == from && r.Target() == to);
        }
    }
}

void TestFarthestCorner()
{
    // the middle of a 16 : 9 screen: the corner is sqrt((0.5 * 16/9)^2 + 0.5^2) screen heights away
    const float aspect = 16.0f / 9.0f;
    const float expected = std::sqrt((0.5f * aspect) * (0.5f * aspect) + 0.25f);
    CHECK(Near(dl::FarthestCornerDistance(0.5f, 0.5f, aspect), expected));
    // the top-left corner of a 2 : 1 screen: the far corner is the bottom right, sqrt(2^2 + 1^2)
    CHECK(Near(dl::FarthestCornerDistance(0.0f, 0.0f, 2.0f), std::sqrt(5.0f), 1e-5f));
    CHECK(Near(dl::FarthestCornerDistance(1.0f, 1.0f, 2.0f), std::sqrt(5.0f), 1e-5f));
}

} // namespace

int main()
{
    TestSceneries();
    TestEveryPair();
    TestCut();
    TestRefusal();
    TestMonotonic();
    TestHold();
    TestPrint();
    TestPaces();
    TestPrintSquare();
    TestFarthestCorner();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
