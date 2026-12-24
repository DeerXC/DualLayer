// test_town_player.cpp - the camera clearance of the town (scene/TownPlayer.h): the camera sphere stops in front of
// a wall of the state it is in, of either state during a ripple, and goes all the way where nothing or a post is in the way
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
    // a post 0.2 m thick with room on both sides: the camera goes on behind it, never stands in it, and nothing jumps as it is passed;
    // the same post with a wall at its side blocks as the wall does
    TriMesh post;
    const auto box = [](TriMesh& mesh, float x, float z, float half)
    {
        Quad(mesh, {x - half, 0, z - half}, {x + half, 0, z - half}, {x + half, 3, z - half}, {x - half, 3, z - half});
        Quad(mesh, {x + half, 0, z + half}, {x - half, 0, z + half}, {x - half, 3, z + half}, {x + half, 3, z + half});
        Quad(mesh, {x - half, 0, z + half}, {x - half, 0, z - half}, {x - half, 3, z - half}, {x - half, 3, z + half});
        Quad(mesh, {x + half, 0, z - half}, {x + half, 0, z + half}, {x + half, 3, z + half}, {x + half, 3, z - half});
    };
    box(post, 0.0f, -2.0f, 0.1f);
    post.Build();
    Moments p(nullptr);
    p.SetExtra(kEvening, {&post});
    for (int k = -60; k <= 60; ++k)
    {
        CHECK(CameraClearDistance(p, {0.01f * static_cast<float>(k), 1, 0}, forward, 3, kEvening, kEvening) == 3.0f);
    }
    const float before = CameraClearDistance(p, eye, forward, 2, kEvening, kEvening);
    CHECK(before > 1.4f && before < 1.75f); // the way ends in the post: the free place before it
    TriMesh walled;
    box(walled, 0.0f, -2.0f, 0.1f);
    Quad(walled, {0.1f, 0, -2}, {3, 0, -2}, {3, 3, -2}, {0.1f, 3, -2});
    walled.Build();
    Moments w(nullptr);
    w.SetExtra(kEvening, {&walled});
    CHECK(CameraClearDistance(w, eye, forward, 3, kEvening, kEvening) < 1.81f);
    std::printf("town_player: %d passed, %d failed\n", g_passed, g_failed);
    return g_failed != 0 ? 1 : 0;
}
