// test_effects.cpp - tests of the drawn effects of the town loop (no window, no GPU): src/scene/TownEffects.h.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_effects.cpp -o test_effects
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only effects
// What is checked:
//   1. the sea: two planes, one in the states before the storm (noon, evening, festival) and one in the storm night, at
//      the level asked for, wider than the far plane round any eye, moving in steps (so the pattern of the waves does
//      not slide), drawn as the sea material; nothing when the table is full
//   2. the bunting: a rope from end to end without a gap, hanging in the middle; whole pieces only in a full table
// Returns 1 when a check fails.

#include "check.h"
#include "scene/TownEffects.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Vec3;
using namespace dl::scene;
namespace tn = dl::town;

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

void TestSea()
{
    SceneObject sea[4] = {};
    const float level = -6.2f;
    CHECK(tn::AddSea({123.0f, 4.0f, -77.0f}, sea, 0, 4, level) == 2);
    CHECK(sea[0].states == kIntact && sea[1].states == kStorm);
    CHECK(sea[0].position[1] == level && sea[0].shape == ShapeKind::SeaGrid && sea[0].scale[0] == 1.0f && sea[0].scale[1] == 1.0f);
    CHECK(sea[0].checker == kMatSea && sea[1].checker == kMatSea);
    // the grid (kSeaHalf metres to each side, render/MeshData.h MakeSeaGrid) reaches past the far plane in every direction the eye can
    // look (the island has sea all round)
    CHECK(sea[0].position[0] - tn::kSeaHalf <= 123.0f - tn::kViewDistance);
    CHECK(sea[0].position[0] + tn::kSeaHalf >= 123.0f + tn::kViewDistance);
    CHECK(sea[0].position[2] - tn::kSeaHalf <= -77.0f - tn::kViewDistance);
    CHECK(sea[0].position[2] + tn::kSeaHalf >= -77.0f + tn::kViewDistance);
    // it moves in steps of kSeaSnap: a small move of the eye leaves it where it is
    SceneObject moved[2] = {};
    CHECK(tn::AddSea({123.0f + 4.0f, 4.0f, -77.0f + 3.0f}, moved, 0, 2, level) == 2);
    CHECK(moved[0].position[0] == sea[0].position[0] && moved[0].position[2] == sea[0].position[2]);
    // a table without room, and the count it was given
    CHECK(tn::AddSea({0.0f, 4.0f, -77.0f}, sea, 3, 4, level) == 4); // room for one: the plane before the storm only
    CHECK(tn::AddSea({0.0f, 4.0f, -77.0f}, sea, 4, 4, level) == 4);
    CHECK(tn::AddSea({0.0f, 4.0f, -77.0f}, nullptr, 0, 4, level) == 0);
}

} // namespace

/// The end of a rope piece, by the renderer's order (render/ModelsScene.cpp): stretched along z, tilted, turned, placed.
Vec3 EndOf(const SceneObject& o, float side)
{
    const float half = 0.5f * side * o.scale[2];
    return {o.position[0] + half * std::cos(o.tilt) * std::sin(o.yaw), o.position[1] - half * std::sin(o.tilt),
            o.position[2] + half * std::cos(o.tilt) * std::cos(o.yaw)};
}

bool Same(const Vec3& a, const Vec3& b)
{
    return Near(a.x, b.x, 1e-3f) && Near(a.y, b.y, 1e-3f) && Near(a.z, b.z, 1e-3f);
}

void TestPerson()
{
    dl::scene::SceneObject out[4]{};
    const float grey[3] = {0.5f, 0.5f, 0.5f};
    CHECK(tn::AddPerson({2.0f, 1.0f, 3.0f}, 1.5707963f, 1.6f, grey, dl::scene::kNoon, out, 0, 4) == 3);
    CHECK(std::fabs(out[0].position[1] - 0.5f * out[0].scale[1] - 1.0f) < 1e-4f);                // the cloak on the floor
    CHECK(std::fabs(out[1].position[1] + 0.5f * out[1].scale[1] - 2.6f) < 1e-4f);                // the head at its height
    CHECK(out[2].position[0] > 2.1f && std::fabs(out[2].position[2] - 3.0f) < 1e-4f);            // the nose to the east
    CHECK(tn::AddPerson({}, 0.0f, 1.6f, grey, dl::scene::kNoon, out, 2, 4) == 2);                // no room: nothing of them
}

void TestKnot()
{
    SceneObject out[8] = {};
    const Vec3 at{2.0f, 1.6f, 3.0f};
    CHECK(tn::AddKnot(at, {2.0f, 5.0f, 9.0f}, 0.1f, dl::scene::kNoon, 0.0f, out, 0, 8) == 6);
    CHECK(out[0].scale[0] > 0.2f && out[2].position[1] - out[0].position[1] < 0.1f); // round the post, close together
    CHECK(out[3].position[2] > 3.1f && std::fabs(out[3].position[0] - 2.0f) < 1e-4f); // the knot faces where the line comes from
    for (int k = 4; k < 6; ++k)
    {
        // the upper end of a tail is in the knot, by the turns of the renderer: the tilt round x, then the yaw
        const float up = 0.5f * out[k].scale[1];
        const float y = out[k].position[1] + up * std::cos(out[k].tilt);
        const float across = up * std::sin(out[k].tilt);
        CHECK(std::fabs(y - at.y) < 1e-4f && std::fabs(out[k].position[0] + across * std::sin(out[k].yaw) - out[3].position[0]) < 1e-4f);
    }
    CHECK(tn::AddKnot(at, at, 0.1f, dl::scene::kNoon, 0.0f, out, 3, 8) == 3 && tn::AddKnot(at, at, 0.0f, dl::scene::kNoon, 0.0f, out, 0, 8) == 0);
    CHECK(tn::AddKnot(at, at, 0.1f, dl::scene::kNoon, 0.0f, out, 0, 8, 0.5f) == 2 && out[1].scale[0] < out[0].scale[0]); // half made: one turn, and one that comes
    CHECK(tn::AddKnot(at, at, 0.1f, dl::scene::kNoon, 0.0f, out, 0, 8, 0.0f) == 0);
}

void TestBunting()
{
    static SceneObject out[128] = {};
    const Vec3 from{-1.0f, 4.0f, 2.0f};
    const Vec3 to{5.0f, 2.0f, -3.0f};
    const int n = tn::AddBunting(from, to, dl::scene::kNoon, 0.7f, out, 0, 128);
    CHECK(n > 10);
    float lowest = 1e9f;
    Vec3 end = from;
    int flags = 0;
    for (int k = 0; k < n; ++k)
    {
        CHECK(out[k].states == dl::scene::kNoon);
        if (out[k].scale[0] < 0.015f)
        {
            ++flags;
            CHECK(std::hypot(out[k].position[0] - to.x, out[k].position[2] - to.z) > 0.3f); // the end to tie with is bare
            continue;
        }
        CHECK(Same(EndOf(out[k], -1.0f), end)); // no gap in the rope
        end = EndOf(out[k], 1.0f);
        lowest = std::fmin(lowest, out[k].position[1]);
    }
    CHECK(Same(end, to) && flags > 9);
    static SceneObject longer[128] = {};
    const Vec3 on{to.x + 0.1f * (to.x - from.x), to.y + 0.1f * (to.y - from.y), to.z + 0.1f * (to.z - from.z)};
    CHECK(tn::AddBunting(from, on, dl::scene::kNoon, 0.7f, longer, 0, 128) > n);
    for (int k = 0; k < 2 * flags - 2; ++k) // carried on, the flags stay where they are on the line, each in its colour
    {
        CHECK(longer[k].colorSrgb[0] == out[k].colorSrgb[0] && std::fabs(longer[k].position[0] - out[k].position[0]) < 0.05f);
    }
    CHECK(lowest < 2.6f && lowest > 1.8f); // it hangs
    CHECK(tn::AddBunting(from, to, dl::scene::kNoon, 0.0f, out, 0, 7) == 6); // no room: whole pairs only
    CHECK(tn::AddBunting(from, from, dl::scene::kNoon, 0.0f, out, 0, 128) == 1 && std::isfinite(out[0].yaw + out[0].tilt));
}

/// Let go of: straight down and along the ground without a gap, no flag in the ground, none across the foot of the wall.
void TestFallen()
{
    static SceneObject out[128] = {};
    const Vec3 from{-6.0f, 6.8f, -20.4f};
    const std::vector<Vec3> way{{-5.9f, 1.0f, -20.5f}, {-5.0f, 1.0f, -21.3f}, {-3.2f, 1.0f, -21.7f}};
    const int n = tn::AddFallen(from, way, dl::scene::kIntact, 0.7f, out, 0, 128);
    Vec3 end = from;
    int hung = 0;
    int lying = 0;
    for (int k = 0; k < n; ++k)
    {
        const SceneObject& o = out[k];
        if (o.scale[0] > 0.015f && o.scale[0] < 0.02f) // the rope
        {
            CHECK(Same(EndOf(o, -1.0f), end));
            end = EndOf(o, 1.0f);
            continue;
        }
        const bool flat = o.scale[1] < 0.01f;
        ++(flat ? lying : hung);
        CHECK(flat ? o.position[1] - 0.5f * o.scale[1] >= 1.0f && o.position[1] < 1.02f : o.position[1] > 1.2f);
        CHECK(std::hypot(o.position[0] - way.back().x, o.position[2] - way.back().z) > 0.6f); // the end to pick up is bare
    }
    CHECK(std::hypot(end.x - way.back().x, end.z - way.back().z) < 0.01f && end.y > 1.0f && end.y < 1.02f);
    CHECK(hung > 9 && lying > 2);
    CHECK(tn::AddFallen(from, way, dl::scene::kIntact, 0.0f, out, 0, 5) == 5);
}

int main()
{
    TestSea();
    TestPerson();
    TestKnot();
    TestBunting();
    TestFallen();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
