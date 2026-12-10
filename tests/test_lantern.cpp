// test_lantern.cpp - tests of the lantern, its circle of the past and the traces (no window, no GPU):
// src/scene/Lantern.h, src/scene/Moments.h and the walking body on them (src/scene/Player.h SetTown). Built on a small
// town made here, so that it does not depend on the exported town:
//   A: a floor from z -10 to 16 at y 0 (a bridge over a gap), a wall across it at z 14 from y 0 to 3.
//   B: the same floor, broken: z -10 .. 0 and 6 .. 16 (a gap of 6 m, past any jump); no wall.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_lantern.cpp -o test_lantern
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only lantern
// What is checked:
//   1. the circle: a sphere; nothing without it
//   2. the solid with the circle: in A nothing changes; in B a ball over the gap is held inside the circle and not
//      outside it; a wall of A inside the circle is solid in B, outside it is not
//   3. the rules of the lantern: set down only in A and standing; on the floor of A ahead (at the feet at an edge);
//      taken up within reach in either moment; refused while the body stands on what only the circle keeps; allowed
//      elsewhere
//   4. the walk: in B the body cannot cross the gap; with the lantern set down on the bridge in A it walks across in B
//   5. the water of A is water inside the circle in B
//   6. traces: none until a change, coming up over kTraceRise, marked toward the colour of the lantern, gone with an
//      undo
//   7. the switch: carried, anywhere; set down, only with the feet inside its circle
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Lantern.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace
{

using dl::Player;
using dl::Vec3;
namespace town = dl::town;

constexpr float kDt = 1.0f / 60.0f;
constexpr float kR = 0.35f; // the radius of the body

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

void Floor(town::TriMesh& m, float z0, float z1)
{
    m.Add({-3.0f, 0.0f, z0}, {-3.0f, 0.0f, z1}, {3.0f, 0.0f, z1});
    m.Add({-3.0f, 0.0f, z0}, {3.0f, 0.0f, z1}, {3.0f, 0.0f, z0});
}

struct World
{
    town::TriMesh a;
    town::TriMesh b;
    town::Moments moments;

    World() : moments(&a, &b)
    {
        Floor(a, -10.0f, 16.0f);
        a.Add({-3.0f, 0.0f, 14.0f}, {-3.0f, 3.0f, 14.0f}, {3.0f, 3.0f, 14.0f}); // a wall of A across the floor at z 14
        a.Add({-3.0f, 0.0f, 14.0f}, {3.0f, 3.0f, 14.0f}, {3.0f, 0.0f, 14.0f});
        Floor(b, -10.0f, 0.0f);
        Floor(b, 6.0f, 16.0f);
        a.Build();
        b.Build();
    }
    World(const World&) = delete;
    World& operator=(const World&) = delete;
};

void TestCircle()
{
    town::Circle none;
    CHECK(!none.On() && !none.Contains({0.0f, 0.0f, 0.0f}));
    town::Circle c{{0.0f, 1.0f, 0.0f}, 2.0f};
    CHECK(c.Contains({0.0f, 2.9f, 0.0f}) && !c.Contains({0.0f, 3.1f, 0.0f}) && c.Contains({1.4f, 1.0f, 1.4f}) &&
          !c.Contains({1.5f, 1.0f, 1.5f}));
}

void TestSolid()
{
    World w;
    const Vec3 overGap{0.0f, 0.2f, 3.0f}; // a ball sunk into where the bridge of A is
    Vec3 p = overGap;
    CHECK(w.moments.PushOut(p, kR, 0) > 0.1f && Near(p.y, kR, 1e-4f)); // A: the bridge
    p = overGap;
    CHECK(w.moments.PushOut(p, kR, 1) == 0.0f); // B: the gap
    w.moments.SetCircle({{0.0f, town::kLanternUp, 3.0f}, town::kRadius});
    p = overGap;
    CHECK(w.moments.PushOut(p, kR, 1) > 0.1f && Near(p.y, kR, 1e-4f)); // B with the circle: the bridge of A
    p = overGap;
    CHECK(w.moments.PushOut(p, kR, 0) > 0.1f && Near(p.y, kR, 1e-4f)); // A with the circle: as before
    const Vec3 out{0.0f, 0.2f, 5.0f}; // over the gap, outside a circle that ends at z 4
    const town::Circle small{{0.0f, town::kLanternUp, 1.0f}, 3.0f};
    w.moments.SetCircle(small);
    Vec3 q = out;
    CHECK(w.moments.PushOut(q, kR, 1) == 0.0f);
    CHECK(w.moments.Supports({0.0f, 0.0f, 1.0f}, kR, 1) && !w.moments.Supports({0.0f, 0.0f, 5.0f}, kR, 1));
    // the wall of A: inside the circle in B it stops a ball, outside it does not
    w.moments.SetCircle({{0.0f, 1.0f, 13.0f}, 3.0f});
    Vec3 wall{0.0f, 1.0f, 13.8f};
    w.moments.PushOut(wall, kR, 1);
    CHECK(Near(wall.z, 14.0f - kR, 1e-3f));
    w.moments.SetCircle({{0.0f, 1.0f, 3.0f}, 3.0f});
    wall = {0.0f, 1.0f, 13.8f};
    w.moments.PushOut(wall, kR, 1);
    CHECK(Near(wall.z, 13.8f, 1e-4f));
    // the wall push: a wall of A is a wall in B inside the circle only; a floor is never a wall
    float wx = 0.0f;
    float wz = 0.0f;
    w.moments.SetCircle({{0.0f, 1.0f, 13.0f}, 3.0f});
    w.moments.WallPush({0.0f, 1.0f, 13.8f}, kR, 1, 0.6f, wx, wz);
    CHECK(Near(wx, 0.0f, 1e-4f) && Near(wz, -(kR - 0.2f), 1e-3f)); // pushed back from the wall at z 14
    wx = wz = 0.0f;
    w.moments.WallPush({0.0f, 1.0f, 13.8f}, kR, 0, 0.6f, wx, wz);
    CHECK(Near(wz, -(kR - 0.2f), 1e-3f)); // in A it is a wall with or without the circle
    wx = wz = 0.0f;
    w.moments.WallPush({0.0f, 0.3f, 8.0f}, kR, 0, 0.6f, wx, wz);
    CHECK(wx == 0.0f && wz == 0.0f); // a floor pushes up: no wall
    w.moments.SetCircle({{0.0f, 1.0f, 3.0f}, 3.0f});
    w.moments.WallPush({0.0f, 1.0f, 13.8f}, kR, 1, 0.6f, wx, wz);
    CHECK(wx == 0.0f && wz == 0.0f); // outside the circle the wall of A is not there in B
}

void TestRules()
{
    World w;
    town::Lantern l;
    using R = town::Lantern::Result;
    const Vec3 north{0.0f, 0.0f, 1.0f};
    CHECK(l.Carried() && !l.GetCircle().On());
    CHECK(l.Use({0.0f, 0.0f, 2.1f}, true, north, 1, kR, w.moments) == R::OnlyInPast); // not in B
    CHECK(l.Use({0.0f, 0.0f, 2.1f}, false, north, 0, kR, w.moments) == R::NoFloor);   // not in the air
    CHECK(l.Use({0.0f, 0.0f, 2.1f}, true, north, 0, kR, w.moments) == R::Put);        // in A, standing
    CHECK(!l.Carried() && Near(l.At().z, 2.1f + town::kPutAhead, 1e-4f) && Near(l.At().y, 0.0f, 1e-4f));
    CHECK(w.moments.GetCircle().On() && Near(w.moments.GetCircle().centre.y, town::kLanternUp, 1e-4f));
    CHECK(l.Use({0.0f, 0.0f, -8.0f}, true, north, 0, kR, w.moments) == R::Nothing); // out of reach: nothing
    // in B, standing on the bridge that only the circle keeps: refused; on the floor of B in reach: taken
    CHECK(l.Use({0.0f, 0.0f, 3.0f}, true, north, 1, kR, w.moments) == R::RefusedTake && !l.Carried());
    CHECK(l.Use({0.0f, 0.0f, 1.5f}, true, north, 0, kR, w.moments) == R::Taken && l.Carried() &&
          !w.moments.GetCircle().On());
    // at an edge (nothing of A ahead): at the feet
    CHECK(l.Use({0.0f, 0.0f, 15.6f}, true, north, 0, kR, w.moments) == R::Put && Near(l.At().z, 15.6f, 1e-4f));
    CHECK(l.Use({0.0f, 0.0f, 15.0f}, true, north, 1, kR, w.moments) == R::Taken); // taken up in B, on the floor of B
    // drawn: the lantern on the arm of its post, in both moments, only while it is set down
    dl::scene::SceneObject table[24] = {};
    CHECK(l.AddDraw(table, 0, 24) == 0);
    l.Use({0.0f, 0.0f, 2.1f}, true, north, 0, kR, w.moments);
    CHECK(l.AddDraw(table, 0, 24) == town::kLanternPlacedObjects);
    CHECK(l.AddDraw(table, 0, town::kLanternPlacedObjects - 1) == 0); // no room for all of it: none of it
    CHECK(l.AddDraw(nullptr, 0, 24) == 0);
    {
        bool both = true;
        float glow = 0.0f;
        float low = 10.0f;
        float glassY = 0.0f;
        for (int i = 0; i < town::kLanternPlacedObjects; ++i)
        {
            both = both && table[i].layerMask == dl::scene::kLayerBoth;
            low = std::min(low, table[i].position[1] - 0.5f * table[i].scale[1]);
            if (table[i].glow > glow && table[i].shape == dl::scene::ShapeKind::Sphere)
            {
                glow = table[i].glow;
            }
            if (table[i].glow > 1.0f && table[i].scale[0] > 0.1f) // the glass: it glows, wider than the flame in it
            {
                glassY = table[i].position[1];
            }
        }
        CHECK(both && glow > 2.0f);
        // the glass is where the circle of the lantern is centred, and the post stands on the floor it was set on
        CHECK(Near(glassY, l.At().y + town::kLanternUp, 0.01f));
        CHECK(Near(low, l.At().y, 0.01f));
        // the pole stands beside the lantern and is higher than the glass; the lantern hangs from its arm
        float pole = 0.0f;
        for (int i = 0; i < town::kLanternStandObjects; ++i)
        {
            pole = std::max(pole, table[i].position[1] + 0.5f * table[i].scale[1]);
        }
        CHECK(pole > l.At().y + town::kLanternUp + town::kLanternGlassBelowHook);
    }
    // the model alone: hung from a hook, swung by a tilt (+ puts its foot behind), its glass and the base of its flame
    {
        dl::scene::SceneObject m[16] = {};
        dl::Vec3 base{};
        dl::Vec3 glass{};
        const dl::Vec3 hook{1.0f, 2.0f, 3.0f};
        CHECK(town::AddLanternModel(m, 0, 16, hook, 0.0f, 0.0f, 0.0f, &base, &glass) == town::kLanternModelObjects);
        CHECK(Near(glass.y, hook.y - town::kLanternGlassBelowHook, 1e-5f) && Near(glass.x, hook.x, 1e-5f));
        CHECK(base.y < hook.y && base.y > glass.y);
        CHECK(town::AddLanternModel(m, 0, town::kLanternModelObjects - 1, hook, 0.0f, 0.0f, 0.0f) == 0);
        CHECK(town::AddLanternModel(m, 3, 16, hook, 0.0f, 0.0f, 0.0f) == 3 + town::kLanternModelObjects);
        dl::Vec3 swung{};
        town::AddLanternModel(m, 0, 16, hook, 0.0f, 0.5f, 0.0f, nullptr, &swung);
        CHECK(swung.z < hook.z - 0.1f && swung.y > glass.y); // the foot behind, the glass a little higher
        dl::Vec3 turned{};
        town::AddLanternModel(m, 0, 16, hook, 1.5707963f, 0.5f, 0.0f, nullptr, &turned); // turned east: behind is west
        CHECK(turned.x < hook.x - 0.1f && Near(turned.z, hook.z, 1e-3f));
        // the flame inside moves with the clock; the rest does not
        dl::scene::SceneObject m2[16] = {};
        town::AddLanternModel(m2, 0, 16, hook, 0.0f, 0.0f, 0.37f);
        bool still = true;
        bool moved = false;
        for (int i = 0; i < town::kLanternModelObjects; ++i)
        {
            const bool same = m[i].scale[1] == m2[i].scale[1] && m[i].glow == m2[i].glow;
            moved = moved || !same;
            still = still && (m[i].glow > 0.0f || same);
        }
        CHECK(moved && still);
    }
    l.Reset(w.moments);
    CHECK(l.Carried() && !w.moments.GetCircle().On());
}

/// Walks the body north from z -4 for `seconds` in `layer`; returns where its feet end.
Vec3 WalkNorth(World& w, int layer, float seconds)
{
    Player body;
    body.SetTown(&w.moments);
    body.SetSpawn({0.0f, 0.0f, -4.0f});
    body.Respawn();
    Player::Input in;
    in.moveForward = 1.0f;
    for (int i = 0; i < static_cast<int>(seconds / kDt); ++i)
    {
        body.Update(in, {0.0f, 0.0f, 1.0f}, layer, kDt);
        if (body.Feet().y < -5.0f)
        {
            break;
        }
    }
    return body.Feet();
}

// the switch belongs to the lantern (docs/DESIGN.md 3.1): carried, Tab works anywhere; set down, only inside its circle
void TestSwitch()
{
    World w;
    town::Lantern l;
    const Vec3 north{0.0f, 0.0f, 1.0f};
    CHECK(l.LetsSwitch({0.0f, 0.0f, -9.0f}) && l.LetsSwitch({0.0f, 30.0f, 40.0f})); // carried: anywhere
    CHECK(l.Use({0.0f, 0.0f, 2.1f}, true, north, 0, kR, w.moments) == town::Lantern::Result::Put);
    const Vec3 at = l.At();
    CHECK(l.LetsSwitch(at));                                           // standing at the lantern
    CHECK(l.LetsSwitch({at.x, at.y, at.z + town::kRadius - 0.3f}));    // near the rim, on its floor
    CHECK(!l.LetsSwitch({at.x, at.y, at.z + town::kRadius + 0.3f}));   // just outside
    CHECK(!l.LetsSwitch({at.x, at.y, at.z - 10.0f}));                  // left behind
    CHECK(!l.LetsSwitch({at.x, at.y + 5.0f, at.z}));                   // over it, out of the sphere
    CHECK(l.Use({at.x, at.y, at.z - 0.5f}, true, north, 0, kR, w.moments) == town::Lantern::Result::Taken);
    CHECK(l.LetsSwitch({at.x, at.y, at.z - 10.0f})); // taken up again: anywhere
}

void TestWalk()
{
    World w;
    // the same 14.5 m of walking at any walking speed of the body (3.3 s at 4.4 m/s; it was 2.5 s at 5.5 m/s): the time
    // is the distance over the speed, so that a change of the speed does not change what this test asks
    const float seconds = 14.5f / Player::Settings{}.walkSpeed;
    const Vec3 a = WalkNorth(w, 0, seconds);
    CHECK(a.z > 9.0f && Near(a.y, 0.0f, 0.05f)); // A: over the bridge
    const Vec3 b = WalkNorth(w, 1, seconds);
    CHECK(b.y < -1.0f); // B: into the gap
    town::Lantern l;
    CHECK(l.Use({0.0f, 0.0f, 2.1f}, true, {0.0f, 0.0f, 1.0f}, 0, kR, w.moments) == town::Lantern::Result::Put);
    const Vec3 c = WalkNorth(w, 1, seconds);
    std::printf("  with the lantern on the bridge, B: the body walked to z %.1f at y %.2f\n", static_cast<double>(c.z),
                static_cast<double>(c.y));
    CHECK(c.z > 9.0f && Near(c.y, 0.0f, 0.05f)); // B with the circle: across
}

void TestWater()
{
    town::TownData t; // a pool of A over the gap, its surface at y 1
    t.materials.push_back(town::Material{});
    const Vec3 corners[4] = {{-3.0f, 1.0f, 0.0f}, {-3.0f, 1.0f, 6.0f}, {3.0f, 1.0f, 6.0f}, {3.0f, 1.0f, 0.0f}};
    town::Polygon p;
    p.worlds = 1u;
    p.kind = town::Kind::Water;
    p.first = 0;
    p.count = 4;
    t.vertices.assign(corners, corners + 4);
    t.polygons.push_back(p);
    t.waters.push_back(0u);
    const Vec3 under{0.0f, 0.0f, 3.0f};
    const town::Circle circle{{0.0f, 0.5f, 3.0f}, town::kRadius};
    CHECK(t.Submerged(under, 0) && !t.Submerged(under, 1));
    CHECK(t.Submerged(under, 1, circle) && !t.Submerged(under, 1, town::Circle{}));
    const town::Circle small{{0.0f, 0.5f, 1.0f}, 2.0f}; // ends at z 3
    const Vec3 outside{0.0f, 0.0f, 5.0f};               // in the pool, outside that circle
    CHECK(t.Submerged(outside, 0) && !t.Submerged(outside, 1, small));
}

void TestTraces()
{
    town::Traces t;
    CHECK(t.Amount(3) == 0.0f);
    dl::scene::SceneObject o{};
    o.colorSrgb[0] = o.colorSrgb[1] = o.colorSrgb[2] = 0.2f;
    t.Mark(3, o);
    CHECK(o.glow == 0.0f && o.colorSrgb[0] == 0.2f);
    t.Changed(3);
    t.Update(0.5f * town::kTraceRise);
    const float half = t.Amount(3);
    CHECK(half > 0.3f && half < 0.7f);
    t.Changed(3); // a second change does not start it again
    t.Update(town::kTraceRise);
    CHECK(t.Amount(3) == 1.0f && t.Amount(4) == 0.0f);
    t.Mark(3, o);
    CHECK(Near(o.glow, town::kTraceGlow, 1e-6f) && o.colorSrgb[0] > o.colorSrgb[2] && o.colorSrgb[0] > 0.2f);
    t.Undo(3);
    CHECK(t.Amount(3) == 0.0f);
    t.Changed(-1);
    t.Changed(town::Traces::kMax);
    CHECK(t.Amount(-1) == 0.0f && t.Amount(town::Traces::kMax) == 0.0f);
}

} // namespace

int main()
{
    TestCircle();
    TestSolid();
    TestRules();
    TestSwitch();
    TestWalk();
    TestWater();
    TestTraces();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
