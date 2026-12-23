// test_town_player.cpp - the camera clearance of the town (scene/TownPlayer.h): the camera sphere stops in front of
// a wall of the state it is in, of either state during a ripple, and goes all the way where nothing is in the way
// (no window, no GPU). g++ -std=c++20 -Wall -Wextra -I src tests/test_town_player.cpp -o test_town_player
// MSVC (Developer PowerShell): .\tests\run_tests.ps1 -Only town_player
// Returns 1 when a check fails.

#include "check.h"
#include "scene/TownPlayer.h"

#include <cmath>
#include <cstdio>

using namespace dl;
using namespace dl::town;

static void Quad(TriMesh& mesh, Vec3 a, Vec3 b, Vec3 c, Vec3 d)
{
    mesh.Add(a, b, c);
    mesh.Add(a, c, d);
}

int main()
{
    // a wall of the storm night only : an extra solid of that prop state (as a thing of the town is),
    // over no island
    TriMesh b;
    Quad(b, {-2, -1, -2}, {2, -1, -2}, {2, 3, -2}, {-2, 3, -2});
    b.Build();
    Moments m(nullptr);
    m.SetExtra(scene::kStateStorm, {&b});
    const Vec3 eye{0, 1, 0};
    const Vec3 forward{0, 0, 1};
    constexpr int kEvening = scene::kStateEvening;
    constexpr int kNight = scene::kStateStorm;
    constexpr int kNoon = scene::kStateNoon;
    CHECK(CameraClearDistance(m, eye, forward, 4, kEvening, kEvening) == 4.0f);
    const float blocked = CameraClearDistance(m, eye, forward, 4, kNight, kNight);
    CHECK(blocked > 1.5f && blocked < 1.81f);
    CHECK(CameraClearDistance(m, eye, forward, 4, kEvening, kNight) == blocked);
    CHECK(CameraClearDistance(m, eye, forward, 4, kNight, kNoon) == blocked);
    CHECK(CameraClearDistance(m, eye, forward, 4, kNoon, kEvening) == 4.0f); // a ripple between two states without the wall
    CHECK(CameraClearDistance(m, {0, 1, -2}, forward, 4, kNight, kNight) == 0.0f);
    std::printf("town_player: %d passed, %d failed\n", g_passed, g_failed);
    return g_failed != 0 ? 1 : 0;
}
