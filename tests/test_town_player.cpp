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
    // a wall of the storm night only (layer 1, scene::StateOfLayer): an extra solid of that layer (as a thing of the town is),
    // over no island; layer 0 is the evening
    TriMesh b;
    Quad(b, {-2, -1, -2}, {2, -1, -2}, {2, 3, -2}, {-2, 3, -2});
    b.Build();
    Moments m(nullptr);
    m.SetExtra(1, {&b});
    const Vec3 eye{0, 1, 0};
    const Vec3 forward{0, 0, 1};
    CHECK(CameraClearDistance(m, eye, forward, 4, 0, false) == 4.0f);
    const float blocked = CameraClearDistance(m, eye, forward, 4, 1, false);
    CHECK(blocked > 1.5f && blocked < 1.81f);
    CHECK(CameraClearDistance(m, eye, forward, 4, 0, true) == blocked);
    CHECK(CameraClearDistance(m, {0, 1, -2}, forward, 4, 1, false) == 0.0f);
    std::printf("town_player: %d passed, %d failed\n", g_passed, g_failed);
    return g_failed != 0 ? 1 : 0;
}
