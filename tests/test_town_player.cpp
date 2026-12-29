// test_town_player.cpp - the camera clearance of the town (scene/TownPlayer.h): the camera sphere stops in front of
// a wall of the state it is in, of either state during a ripple, and goes all the way where nothing or a post is in the way
// (no window, no GPU).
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
    // a wall 0.6 m behind her: the view has to look further down until 1.2 m are free; nothing with room enough, or without the wall
    const Vec3 close{0, 1, -1.4f};
    const float rise = RiseFor(m, close, 0.0f, -0.1f, 1.2f, 1.2f, kNight, kNight);
    CHECK(rise > 0.8f && rise <= 1.2f);
    CHECK(CameraClearDistance(m, close, {0, std::sin(-0.1f - rise), std::cos(-0.1f - rise)}, 1.2f, kNight, kNight) >= 1.2f);
    CHECK(RiseFor(m, eye, 0.0f, -0.1f, 1.2f, 1.2f, kNight, kNight) == 0.0f && RiseFor(m, close, 0.0f, -0.1f, 1.2f, 1.2f, kNoon, kNoon) == 0.0f);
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
    // the pier between two windows of a room is no post, though it is as narrow; without the ceiling it is one
    TriMesh room;
    box(room, 0.0f, -2.0f, 0.15f);
    Quad(room, {-3, 0, -2}, {3, 0, -2}, {3, 0.9f, -2}, {-3, 0.9f, -2});
    Quad(room, {-3, 2.1f, -2}, {3, 2.1f, -2}, {3, 3, -2}, {-3, 3, -2});
    room.Build();
    TriMesh ceiling;
    Quad(ceiling, {-3, 3, -2}, {3, 3, -2}, {3, 3, 3}, {-3, 3, 3});
    ceiling.Build();
    Moments open(nullptr);
    open.SetExtra(kEvening, {&room});
    Moments roofed(nullptr);
    roofed.SetExtra(kEvening, {&room, &ceiling});
    const Vec3 head{0, 1.5f, 0};
    CHECK(CameraClearDistance(open, head, forward, 3, kEvening, kEvening) == 3.0f);
    CHECK(CameraClearDistance(roofed, head, forward, 3, kEvening, kEvening) < 1.81f);
    // by a window the camera stays in the room, by a door as wide it goes out, a bench outside or none
    for (const bool window : {true, false})
    {
        TriMesh opening;
        Quad(opening, {-3, 3, -2.2f}, {3, 3, -2.2f}, {3, 3, 3}, {-3, 3, 3});
        if (window)
        {
            Quad(opening, {-1, 0.9f, -2.2f}, {1, 0.9f, -2.2f}, {1, 0.9f, -1.9f}, {-1, 0.9f, -1.9f});
        }
        else
        {
            Quad(opening, {-1, 0.9f, -2.8f}, {1, 0.9f, -2.8f}, {1, 0.9f, -2.4f}, {-1, 0.9f, -2.4f});
        }
        opening.Build();
        Moments seen(nullptr);
        seen.SetExtra(kEvening, {&opening});
        const float d = CameraClearDistance(seen, head, forward, 3, kEvening, kEvening);
        CHECK(window ? d < 1.9f : d == 3.0f);
    }
    // what is thick or long is a wall, met in its middle, at its edge or end-on: the camera stays before it at every reach. WHY every reach:
    // a solid is a shell, and a sphere past its front face touches nothing
    struct Solid
    {
        float halfWide, front, deep;
    };
    for (const Solid& s : {Solid{0.45f, 1.75f, 0.9f}, Solid{0.30f, 1.70f, 0.6f}, Solid{0.25f, 1.80f, 3.0f}, Solid{0.15f, 1.80f, 2.0f}})
    {
        TriMesh thick;
        const float x = s.halfWide, z0 = -s.front, z1 = -s.front - s.deep;
        Quad(thick, {x, 0, z0}, {-x, 0, z0}, {-x, 3, z0}, {x, 3, z0});
        Quad(thick, {-x, 0, z1}, {x, 0, z1}, {x, 3, z1}, {-x, 3, z1});
        Quad(thick, {-x, 0, z0}, {-x, 0, z1}, {-x, 3, z1}, {-x, 3, z0});
        Quad(thick, {x, 0, z1}, {x, 0, z0}, {x, 3, z0}, {x, 3, z1});
        thick.Build();
        Moments t(nullptr);
        t.SetExtra(kEvening, {&thick});
        for (const float shift : {0.0f, 0.1f, -0.13f})
        {
            for (float reach = 1.0f; reach <= 4.0f; reach += 0.25f)
            {
                const float d = CameraClearDistance(t, {shift, 1, 0}, forward, reach, kEvening, kEvening);
                CHECK(d <= s.front - 0.19f);
                CHECK(d >= (std::min)(reach, s.front - 0.45f));
            }
        }
    }
    std::printf("town_player: %d passed, %d failed\n", g_passed, g_failed);
    return g_failed != 0 ? 1 : 0;
}
