// test_stairahead.cpp - tests of the stair under her feet or a step ahead (no window, no GPU): src/scene/StairAhead.h.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_stairahead.cpp -o test_stairahead
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only stairahead
// Walked here are a flight of the town's risers up and down, a slope without treads and a quay, along one line.
// What is checked:
//   1. the share: 1 up a flight, -1 down it, 0 on the flat, on a slope without treads and in the air; it changes by no jump
//   2. the going: that of the flight, found from its slope; the last one is kept on the flat
//   3. sooner: at a run the stair is there before the first tread is met, by more than at a walk
//   4. the pace: that of the gait of a stair with the whole share, that of the flat with none, never a faster one
// Returns 1 when a check fails.
#include "check.h"
#include "scene/StairAhead.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::town::StairAhead;

constexpr float kDt = 1.0f / 60.0f;

/// A flight from `from` to `to` metres along the line, its treads `going` apart; the floor is flat before and after it.
struct Way
{
    float from = 0.0f;
    float to = 0.0f;
    float going = 0.32f;
    float riser = StairAhead::kRiser; ///< below 0: down
    bool treads = true;

    float Height(float x) const
    {
        return (std::fmin(std::fmax(x, from), to) - from) / going * riser;
    }
};

struct Walker
{
    StairAhead stair;
    float x = 0.0f;

    void Step(const Way& way, float speed, bool grounded = true)
    {
        x += speed * kDt;
        stair.Update(
            grounded, speed, kDt, [&](float along) { return way.treads && x + along >= way.from && x + along <= way.to; },
            [&](float along, float& y)
            {
                y = way.Height(x + along);
                return true;
            });
    }
    void Go(const Way& way, float speed, float until)
    {
        while (x < until)
        {
            Step(way, speed);
        }
    }
};

bool Near(float a, float b, float by = 0.02f)
{
    return std::fabs(a - b) <= by;
}

void TestFlight()
{
    for (const float riser : {StairAhead::kRiser, -StairAhead::kRiser})
    {
        const Way way{5.0f, 12.0f, 0.36f, riser, true};
        Walker w;
        w.Go(way, 1.5f, 3.0f);
        CHECK(w.stair.Share() == 0.0f);
        float most = 0.0f;
        float last = 0.0f;
        while (w.x < 9.0f)
        {
            w.Step(way, 1.5f);
            most = std::fmax(most, std::fabs(w.stair.Share() - last));
            last = w.stair.Share();
        }
        CHECK(Near(w.stair.Share(), riser > 0.0f ? 1.0f : -1.0f));
        CHECK(Near(w.stair.Going(), 0.36f));
        CHECK(most < 0.2f);
        w.Go(way, 1.5f, 14.0f);
        CHECK(w.stair.Share() == 0.0f && w.stair.Going() > 0.3f);
    }
}

void TestNoStair()
{
    Walker slope;
    slope.Go({1.0f, 9.0f, 0.36f, StairAhead::kRiser, false}, 1.5f, 6.0f);
    CHECK(slope.stair.Share() == 0.0f); // a slope without treads
    Walker air;
    const Way way{0.0f, 9.0f};
    air.Go(way, 1.5f, 4.0f);
    for (int i = 0; i < 60; ++i)
    {
        air.Step(way, 0.0f, false);
    }
    CHECK(air.stair.Share() == 0.0f); // off the ground
}

void TestSooner()
{
    const Way way{10.0f, 20.0f};
    const auto met = [&way](float speed)
    {
        Walker w;
        while (w.stair.Share() == 0.0f && w.x < 12.0f)
        {
            w.Step(way, speed);
        }
        return w.x;
    };
    const float walk = met(1.5f);
    const float run = met(5.0f);
    CHECK(run < walk && walk < way.from);
    Walker w;
    w.Go(way, 5.0f, way.from);
    CHECK(w.stair.Share() > 0.75f); // most of it is there as the first tread is met at a run
}

void TestPace()
{
    Walker w;
    CHECK(w.stair.Pace(5.0f, 3.0f) == 1.0f);
    w.Go({0.0f, 20.0f}, 1.5f, 9.0f);
    CHECK(Near(w.stair.Pace(5.0f, 3.0f), 0.6f));
    CHECK(w.stair.Pace(2.0f, 3.0f) == 1.0f && w.stair.Pace(2.0f, 0.0f) == 1.0f);
}

} // namespace

int main()
{
    TestFlight();
    TestNoStair();
    TestSooner();
    TestPace();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
