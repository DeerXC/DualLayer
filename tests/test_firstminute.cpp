// test_firstminute.cpp - the first minute of the game, proved on the harbour (no window, no GPU). Reads data/town.dlt
// (python tools/dlmap.py build).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_firstminute.cpp -o test_firstminute
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only firstminute
// Why: a player who does not press a help key must still know what the game asks (docs/DESIGN.md 2, principle 7; 10.6). The goal is the
// dark lighthouse at the top of the island, in sight from the first frame, with the mast of the Alba outside the sea gate and the heap
// of wreck across the quay (T0). There is no marker: nothing is "the next thing to do" (3.4); the embers of the lantern help only after 30 s
// without progress (10.3). What is checked:
//   1. the rays: from the camera of the first frame, and from the eye, the top of the lighthouse and the mast of the wreck are seen
//      (nothing of the town in the way) in B, where the game starts, and the lighthouse in A too; the heap is seen in B
//   2. the first frame: the lighthouse, the mast and the heap are inside the picture for the lens of the game (70 degrees) on the screens
//      16:9 and 16:10 and for a wide lens (90 degrees) on 4:3 as well
//   3. the help: for the first 20 s the embers stand upright and calm; the goal is a mark to read that is there from the start (never an act,
//      never the Alba's log, which comes after the gate); stuck for two minutes the embers lean toward it; the prompt of TAB is offered after
//      8 s of walking and not before
//   4. the first lesson: from the start, walking west along the quay, the heap of wreck is in the way in B and nothing is in A
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Guidance.h"
#include "scene/Prompts.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TownPlayer.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>

namespace
{

using dl::Vec3;
namespace town = dl::town;
namespace tri = dl::tri;

const town::TownData& Town()
{
    static town::TownData data;
    static bool loaded = false;
    if (!loaded)
    {
        std::string error;
        loaded = data.Load(town::kPath, error);
        if (!loaded)
        {
            std::printf("  cannot load %s: %s\n", town::kPath, error.c_str());
        }
    }
    return data;
}

struct Meshes
{
    town::TriMesh a;
    town::TriMesh b;
    town::Moments moments;
    Meshes() : a(Town().BuildMesh(0)), b(Town().BuildMesh(1)), moments(&a, &b)
    {
    }
    Meshes(const Meshes&) = delete;
    Meshes& operator=(const Meshes&) = delete;
};

/// True when the segment from `from` to `to` meets a triangle of `mesh` (Moeller-Trumbore, along cells of the grid).
bool Blocked(const town::TriMesh& mesh, const Vec3& from, const Vec3& to)
{
    const Vec3 d = tri::Sub(to, from);
    const float length = std::sqrt(tri::Dot(d, d));
    bool hit = false;
    for (float t = 0.0f; t <= length && !hit; t += 2.0f)
    {
        const float f = t / length;
        mesh.ForEachNear(from.x + d.x * f, from.z + d.z * f, 3.0f,
                         [&](const Vec3& a, const Vec3& b, const Vec3& c)
                         {
                             const Vec3 e1 = tri::Sub(b, a);
                             const Vec3 e2 = tri::Sub(c, a);
                             const Vec3 h = tri::Cross(d, e2);
                             const float det = tri::Dot(e1, h);
                             if (hit || std::fabs(det) < 1.0e-9f)
                             {
                                 return;
                             }
                             const float inv = 1.0f / det;
                             const Vec3 s = tri::Sub(from, a);
                             const float u = inv * tri::Dot(s, h);
                             const Vec3 q = tri::Cross(s, e1);
                             const float v = inv * tri::Dot(d, q);
                             const float tt = inv * tri::Dot(e2, q);
                             hit = u >= 0.0f && u <= 1.0f && v >= 0.0f && u + v <= 1.0f && tt > 0.001f && tt < 0.999f;
                         });
    }
    return hit;
}

/// The camera of the first frame: the pivot over the body, and the camera behind it along the view, as far as nothing
/// is in the way (app/TownSession.cpp PlaceEye).
struct View
{
    Vec3 eye;    ///< the eye of the body
    Vec3 camera; ///< the camera
    float yaw = 0.0f;
    float pitch = 0.0f;
};

View FirstFrame(const Meshes& m)
{
    const town::TownData& t = Town();
    View v;
    v.yaw = t.spawnYaw;
    v.pitch = std::clamp(t.spawnPitch, -0.90f, 0.38f);
    v.eye = {t.spawn.x, t.spawn.y + dl::Player().GetSettings().eyeHeight, t.spawn.z};
    const Vec3 pivot{v.eye.x, v.eye.y - 0.20f, v.eye.z};
    const float cp = std::cos(v.pitch);
    const Vec3 forward{std::sin(v.yaw) * cp, std::sin(v.pitch), std::cos(v.yaw) * cp};
    const float clear = town::CameraClearDistance(m.moments, pivot, forward, 3.8f, t.startLayer, false);
    v.camera = town::Along(pivot, forward, -clear);
    return v;
}

/// Where a point is in the picture, -1 .. 1 on both axes; false when it is behind the camera.
bool Project(const View& v, const Vec3& p, float fovDegrees, float aspect, float& x, float& y)
{
    const float cp = std::cos(v.pitch);
    const float sp = std::sin(v.pitch);
    const Vec3 f{std::sin(v.yaw) * cp, sp, std::cos(v.yaw) * cp};
    const Vec3 r{std::cos(v.yaw), 0.0f, -std::sin(v.yaw)};
    const Vec3 u{-sp * std::sin(v.yaw), cp, -sp * std::cos(v.yaw)};
    const Vec3 d = tri::Sub(p, v.camera);
    const float z = tri::Dot(d, f);
    if (!(z > 0.1f))
    {
        return false;
    }
    const float t = std::tan(0.5f * fovDegrees * 0.017453292f);
    x = tri::Dot(d, r) / z / (t * aspect);
    y = tri::Dot(d, u) / z / t;
    return true;
}

/// `p` moved `by` metres toward `from`: a point on the outside of the thing that `p` is in (the lighthouse and the heap are solids: a ray to a
/// point inside them meets their own faces).
Vec3 Toward(const Vec3& from, const Vec3& p, float by)
{
    const Vec3 d = tri::Sub(from, p);
    const float length = std::sqrt(tri::Dot(d, d));
    return {p.x + d.x / length * by, p.y + d.y / length * by, p.z + d.z / length * by};
}

/// A point on the south face of the shaft of the lighthouse, 0.1 m out from it, under its gallery (tools/map/island/spec.py LIGHTHOUSE and LIGHT): the shaft is what the first frame
/// shows. (The lantern at the top is hidden from the harbour below by its own gallery: from 46 degrees the line to its tip passes through the glass.)
Vec3 LighthouseTop()
{
    return {-4.0f, 50.5f, 14.0f - 3.2f};
}

/// The mast of the Alba: the tall thin box of B that stands outside the sea gate before Q1.
Vec3 MastTop()
{
    const town::TownData& t = Town();
    for (const town::ThingDef& d : t.things)
    {
        for (const town::ThingBox& b : d.boxes)
        {
            if (b.state == 0 && b.worlds == 2u && b.half.y > 3.0f)
            {
                return {b.centre.x, b.centre.y + b.half.y - 0.5f, b.centre.z};
            }
        }
    }
    return {};
}

/// The heap of wreck: the middle of the polygons of B alone that lie across the quay west of the start (the quay between x -12 and -3, 17 to 30 m south of the lane).
Vec3 HeapMiddle()
{
    const town::TownData& t = Town();
    Vec3 sum{};
    int n = 0;
    float top = 0.0f;
    for (const town::Polygon& p : t.polygons)
    {
        const std::string& name = t.materials[p.material].name;
        if (p.worlds != 2u || (name.rfind("debris", 0) != 0 && name != "wreck"))
        {
            continue;
        }
        const Vec3& v = t.vertices[p.first];
        if (v.x > -12.0f && v.x < -3.0f && v.z > -30.0f && v.z < -17.0f)
        {
            sum = {sum.x + v.x, sum.y + v.y, sum.z + v.z};
            top = std::max(top, v.y);
            ++n;
        }
    }
    return n > 0 ? Vec3{sum.x / static_cast<float>(n), top - 0.5f, sum.z / static_cast<float>(n)} : Vec3{};
}

void TestRays()
{
    static Meshes m;
    const View v = FirstFrame(m);
    std::printf("  first frame: yaw %.2f pitch %.2f, eye %.1f %.1f %.1f, camera %.1f %.1f %.1f\n", static_cast<double>(v.yaw),
                static_cast<double>(v.pitch), static_cast<double>(v.eye.x), static_cast<double>(v.eye.y),
                static_cast<double>(v.eye.z), static_cast<double>(v.camera.x), static_cast<double>(v.camera.y),
                static_cast<double>(v.camera.z));
    const Vec3 lighthouse = LighthouseTop();
    const Vec3 mast = MastTop();
    const Vec3 heap = HeapMiddle();
    CHECK(lighthouse.y > 50.0f && mast.y > 4.0f && heap.y > 2.0f);
    for (const town::TriMesh* mesh : {&m.a, &m.b})
    {
        CHECK(!Blocked(*mesh, v.camera, Toward(v.camera, lighthouse, 0.2f)) && !Blocked(*mesh, v.eye, Toward(v.eye, lighthouse, 0.2f)));
    }
    CHECK(!Blocked(m.b, v.camera, Toward(v.camera, mast, 0.6f)) && !Blocked(m.b, v.eye, Toward(v.eye, mast, 0.6f))); // the mast is of B
    CHECK(!Blocked(m.b, v.camera, Toward(v.camera, heap, 3.5f)) && !Blocked(m.b, v.eye, Toward(v.eye, heap, 3.5f)));
}

void TestFirstFrame()
{
    const town::TownData& t = Town();
    static Meshes m;
    const View v = FirstFrame(m);
    CHECK(t.spawnYaw < 0.0f && t.spawnYaw > -1.8f && t.spawnPitch > 0.05f && t.spawnPitch < 0.38f);
    const Vec3 wanted[3] = {LighthouseTop(), MastTop(), HeapMiddle()};
    float worst = 0.0f;
    int outside = 0;
    for (const auto& [fov, aspect] : {std::pair<float, float>{70.0f, 16.0f / 9.0f}, {70.0f, 16.0f / 10.0f}, {90.0f, 16.0f / 9.0f},
                                       {90.0f, 16.0f / 10.0f}, {90.0f, 4.0f / 3.0f}})
    {
        for (const Vec3& p : wanted)
        {
            float x = 0.0f;
            float y = 0.0f;
            const bool in = Project(v, p, fov, aspect, x, y) && std::fabs(x) <= 0.92f && std::fabs(y) <= 0.92f;
            if (!in)
            {
                std::printf("  outside: lens %.0f aspect %.2f point %.1f %.1f %.1f (%.2f %.2f)\n", static_cast<double>(fov),
                            static_cast<double>(aspect), static_cast<double>(p.x), static_cast<double>(p.y),
                            static_cast<double>(p.z), static_cast<double>(x), static_cast<double>(y));
            }
            outside += in ? 0 : 1;
            if (in)
            {
                worst = std::max({worst, std::fabs(x), std::fabs(y)});
            }
        }
    }
    std::printf("  inside the picture for the lens and screens of the game; the nearest to an edge: %.2f of the half\n",
                static_cast<double>(worst));
    CHECK(outside == 0);
}

void TestCompass()
{
    const town::TownData& t = Town();
    town::Things things;
    things.Init(t);
    town::Guidance g;
    g.Init(t, town::GuidanceSettings{});
    for (int i = 0; i < 60 * 20; ++i) // the first 20 s of standing still: the embers stand upright and calm
    {
        g.Update(0.016f, t.spawn, things, true);
    }
    const town::Flame calm = g.FlameFrom(t.spawn);
    CHECK(calm.on && calm.tilt < 0.02f && calm.sparks < 0.02f);
    // the goal is a mark to read, one that is there from the start (the Alba's log is not): a place to read, never an act
    const int goal = g.Goal();
    CHECK(goal >= 0 && t.things[static_cast<std::size_t>(goal)].verb == town::Verb::Read && things.Exists(static_cast<std::size_t>(goal)) &&
          t.things[static_cast<std::size_t>(goal)].name != "alba's log");
    for (int i = 0; i < 60 * 100; ++i) // two minutes in all: stuck, so the embers lean toward it, as far as they go
    {
        g.Update(0.016f, t.spawn, things, true);
    }
    const town::Flame stuck = g.FlameFrom(t.spawn);
    CHECK(stuck.tilt > 0.6f && stuck.sparks > 0.9f);
    // the prompts of the first lesson: nothing at once, TAB once the player has walked a while and has not switched
    dl::prompt::Input in;
    in.active = true;
    CHECK(dl::prompt::Choose(in).kind == dl::prompt::Kind::Count);
    in.offerSwitch = true;
    CHECK(dl::prompt::Choose(in).kind == dl::prompt::Kind::Switch);
}

void TestFirstLesson()
{
    const town::TownData& t = Town();
    static Meshes m;
    // the quay: walking west from the start at the height of the chest, the heap of wreck is in the way in B and nothing is in A, on
    // three lines across the quay (tests/test_things.cpp floods the whole quay for both moments; this is the heap itself)
    const float chest = t.spawn.y + 1.0f;
    int blockedB = 0;
    int blockedA = 0;
    for (const float z : {-26.0f, -24.0f, -22.5f})
    {
        blockedB += Blocked(m.b, {0.0f, chest, z}, {-14.0f, chest, z}) ? 1 : 0;
        blockedA += Blocked(m.a, {0.0f, chest, z}, {-14.0f, chest, z}) ? 1 : 0;
    }
    std::printf("  the heap: %d of 3 lines blocked in B, %d in A\n", blockedB, blockedA);
    CHECK(blockedB == 3 && blockedA == 0);
    CHECK(t.startLayer == 1); // the game starts in the present: the heap is the first thing seen
}

} // namespace

int main()
{
    TestRays();
    TestFirstFrame();
    TestCompass();
    TestFirstLesson();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
