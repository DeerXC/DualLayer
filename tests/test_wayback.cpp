// test_wayback.cpp - tests of when and where the body is brought back (no window, no GPU): src/scene/WayBack.h.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_wayback.cpp -o test_wayback
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only wayback
// What is checked: water takes the body for a while and then brings it back once; a fall out of the town and the player's key do so
// at once, and the key is no fall; a body that hangs still in the air comes back after a second, one that falls does not; the safe
// place follows only a body that has stood long enough, on the ground, where the town says so, and is not asked for before.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/WayBack.h"

#include <cstdio>

namespace
{

using dl::Vec3;
using dl::town::WayBack;

constexpr float kStep = 1.0f / 60.0f;

/// Frames until the body comes back; 0: it did not in ten seconds. `falls`: UNITS: metres a frame.
int FramesUntilBack(WayBack& way, WayBack::Body body, float falls)
{
    for (int frame = 1; frame <= 600; ++frame)
    {
        body.feet.y -= falls;
        if (way.Update(body, kStep))
        {
            return frame;
        }
    }
    return 0;
}

void TestBack()
{
    WayBack way;
    way.Begin({1.0f, 2.0f, 3.0f});
    WayBack::Body body;
    body.inWater = true;
    CHECK(!way.Sinking() && !way.Update(body, kStep) && way.Sinking());
    const int sank = FramesUntilBack(way, body, 0.01f);
    CHECK(sank > 25 && sank < 40 && !way.Sinking() && way.Falls() == 1 && way.Safe().x == 1.0f); // 0.55 s

    body = {};
    body.lost = true;
    CHECK(way.Update(body, kStep) && way.Falls() == 2);
    body = {};
    body.asked = true;
    CHECK(way.Update(body, kStep) && way.Falls() == 2);

    body = {};
    const int hung = FramesUntilBack(way, body, 0.0f);
    CHECK(hung > 55 && hung < 66 && way.Falls() == 3);
    CHECK(FramesUntilBack(way, body, 0.05f) == 0); // it falls
    body.grounded = true;
    CHECK(FramesUntilBack(way, body, 0.0f) == 0); // it stands
}

void TestSafe()
{
    WayBack way;
    way.Begin({});
    int asked = 0;
    const auto stand = [&](const Vec3& feet, bool grounded, int frames, bool town)
    {
        for (int i = 0; i < frames; ++i)
        {
            way.Stand(feet, grounded, kStep,
                      [&]
                      {
                          ++asked;
                          return town;
                      });
        }
    };
    stand({5.0f, 0.0f, 0.0f}, true, 25, true);
    CHECK(asked == 0 && way.Safe().x == 0.0f); // not long enough
    stand({5.0f, 0.0f, 0.0f}, false, 1, true); // a hop breaks it off
    stand({5.0f, 0.0f, 0.0f}, true, 25, true);
    CHECK(asked == 0);
    stand({6.0f, 0.0f, 0.0f}, true, 10, true);
    CHECK(asked > 0 && way.Safe().x == 6.0f);
    stand({7.0f, 0.0f, 0.0f}, true, 60, false); // on a roof
    CHECK(way.Safe().x == 6.0f);
    WayBack::Body body;
    body.inWater = true;
    way.Update(body, kStep);
    stand({8.0f, 0.0f, 0.0f}, true, 60, true); // on the ground of the sea
    CHECK(way.Safe().x == 6.0f);
}

} // namespace

int main()
{
    TestBack();
    TestSafe();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
