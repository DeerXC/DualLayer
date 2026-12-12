// test_firstminute.cpp - the first minute of the game, proved on the harbour (no window, no GPU). Reads data/town.dlt
// (python tools/dlmap.py build).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_firstminute.cpp -o test_firstminute
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only firstminute
// Why: a player who does not press a help key must still know what the game asks (docs/DESIGN.md 2, principle 7; 10.6). The goal is the
// dark lighthouse at the top of the island, in sight from the first frame, with the mast of the Alba outside the sea gate and the heap
// of wreck across the quay (T0). There is no marker: nothing is "the next thing to do" (3.4); the embers of the lantern help only after 30 s
// without progress (10.3). What is checked:
//   1. the rays: from the camera of the first frame, and from the eye, the shaft of the lighthouse and the mast of the wreck are seen
//      (nothing of the town in the way) in B, where the game starts, and the lighthouse in A too; the heap is seen in B
//   2. the first frame: the shaft of the lighthouse (inside the frame), the mast and the heap (8 % in from its edge) are inside the picture for the lens of the game ([camera] fov_deg) on the screens
//      16:9 and 16:10 and for a wide lens (90 degrees) on 4:3 as well
//   3. the help: for the first 20 s the embers stand upright and calm; the goal is a mark to read that is there from the start (never an act,
//      never the Alba's log, which comes after the gate); stuck for two minutes the embers lean toward it; the prompt of TAB is offered after
//      8 s of walking and not before
//   4. the first lesson: from the start, walking west along the quay, the heap of wreck is in the way in B and nothing is in A
//   5. the first voice: the boatman (scene/Town.h kFirstVoice) is a mark of B beside the start, seen from the eye, on the page of the
//      lighthouse; heard, he is read without a question begun, so the embers lead elsewhere; the lit window of the lock keeper's hut is
//      seen past the heap from the first frame and is in the picture
// Returns 1 when a check fails.

#include "check.h"
#include "scene/FollowCamera.h"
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

/// The camera of the first frame: the follow camera settled, as app/TownSession.cpp PlaceEye places it with the numbers of
/// [camera] (scene/FollowCamera.h): the orbit centre over the pivot, the boom swung up and the lens widened as far as a
/// wall pulls it in, the camera behind the centre as far as nothing is in the way.
struct View
{
    Vec3 eye;    ///< the eye of the body
    Vec3 pivot;  ///< the middle of the head, which the camera orbits
    Vec3 camera; ///< the camera
    float yaw = 0.0f;
    float pitch = 0.0f;  ///< the camera's own pitch (the player's, swung down when pulled in)
    float fov = 55.0f;   ///< UNITS: degrees, vertical: the lens of this view
};

View FirstFrame(const Meshes& m)
{
    const town::TownData& t = Town();
    const dl::follow::Settings s;
    View v;
    v.yaw = t.spawnYaw;
    const float playerPitch = std::clamp(t.spawnPitch, s.pitchMin, s.pitchMax);
    v.eye = {t.spawn.x, t.spawn.y + dl::Player().GetSettings().eyeHeight, t.spawn.z};
    v.pivot = {v.eye.x, v.eye.y - s.pivotDrop, v.eye.z};
    const Vec3 level{v.pivot.x, v.pivot.y + dl::follow::Lift(s, s.distance, s.fovDeg), v.pivot.z};
    const float pull = dl::follow::Pull(
        s, town::CameraClearDistance(m.moments, level, dl::follow::Forward(v.yaw, playerPitch), s.distance, t.startLayer, false));
    v.fov = dl::follow::FovDeg(s, pull);
    v.pitch = dl::follow::ViewPitch(s, playerPitch, pull);
    const Vec3 forward = dl::follow::Forward(v.yaw, v.pitch);
    float boom = s.distance;
    for (int pass = 0; pass < 2; ++pass) // the lift follows the boom, the boom the lift: twice is settled to a millimetre
    {
        const Vec3 centre{v.pivot.x, v.pivot.y + dl::follow::Lift(s, boom, v.fov), v.pivot.z};
        boom = town::CameraClearDistance(m.moments, centre, forward, s.distance, t.startLayer, false);
        v.camera = town::Along(centre, forward, -boom);
    }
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

/// A point on the south face of the shaft of the lighthouse, 0.1 m out from it, the highest that the follow camera's 55 degrees shows over the roofs
/// (tools/map/island/spec.py LIGHTHOUSE and LIGHT: the door at 40 m, the lamp room at 58.4 m; the point 5 m over the door, where the shaft is 3.73 m round its axis): the shaft is what the first frame shows. (The
/// lantern at the top is hidden from the harbour below by its own gallery; the whole tower, near the top edge, is for the framed shot of the
/// opening, docs/DESIGN.md 3.7, decided with the author 2026-12-11.)
Vec3 LighthouseShaft()
{
    return {-4.0f, 45.0f, 14.0f - 3.83f};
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
    const Vec3 lighthouse = LighthouseShaft();
    const Vec3 mast = MastTop();
    const Vec3 heap = HeapMiddle();
    CHECK(lighthouse.y > 40.0f && mast.y > 4.0f && heap.y > 2.0f);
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
    // the figure is drawn only when the camera stands 0.85 m or more behind the body (app/TownSessionDraw.cpp
    // BuildDrawTable): the first frame shows the child
    const Vec3 back = tri::Sub(v.camera, v.pivot);
    const float boom = std::sqrt(tri::Dot(back, back));
    CHECK(boom >= 0.85f);
    const Vec3 wanted[3] = {LighthouseShaft(), MastTop(), HeapMiddle()};
    float worst = 0.0f;
    int outside = 0;
    for (const auto& [fov, aspect] : {std::pair<float, float>{v.fov, 16.0f / 9.0f}, {v.fov, 16.0f / 10.0f}, {90.0f, 16.0f / 9.0f},
                                       {90.0f, 16.0f / 10.0f}, {90.0f, 4.0f / 3.0f}})
    {
        for (int k = 0; k < 3; ++k)
        {
            const Vec3& p = wanted[k];
            // a margin of 8 % of the half, but the shaft of the lighthouse only inside the frame: over the roofs it is seen just
            // under the top edge
            const float edge = k == 0 ? 1.0f : 0.92f;
            float x = 0.0f;
            float y = 0.0f;
            const bool in = Project(v, p, fov, aspect, x, y) && std::fabs(x) <= edge && std::fabs(y) <= edge;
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
    things.Hear(town::kFirstVoice); // as the game does at the start (app/TownSession.cpp): the boatman is heard, not a goal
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

/// The lit window of the lock keeper's hut by his door: the middle of the vertices of B alone that shine in the east wall of the hut
/// (more than 1.75 m east of the slot on his table, past the lamp on the inner sill; within 3 m of it along the wall), the wall that
/// faces the pier, in the plan's polygons or the hand-made art. {} when there are none.
Vec3 HutWindow()
{
    const town::TownData& t = Town();
    Vec3 table{};
    bool found = false;
    for (const town::SlotDef& s : t.slots)
    {
        if (s.name == "P3 on his table")
        {
            table = s.at;
            found = true;
        }
    }
    Vec3 sum{};
    int n = 0;
    const auto add = [&](const Vec3& v) {
        const float dx = v.x - table.x;
        if (dx > 1.75f && dx < 4.0f && std::fabs(v.z - table.z) < 3.0f)
        {
            sum = {sum.x + v.x, sum.y + v.y, sum.z + v.z};
            ++n;
        }
    };
    for (const town::Polygon& p : t.polygons)
    {
        if (!found || p.worlds != 2u || !t.materials[p.material].shinesB)
        {
            continue;
        }
        add(t.vertices[p.first]);
    }
    for (const town::ArtMesh& m : t.art)
    {
        if (found && m.worlds == 2u && t.materials[m.material].shinesB)
        {
            for (const town::ArtVertex& v : m.vertices)
            {
                add(v.position);
            }
        }
    }
    return n > 0 ? Vec3{sum.x / static_cast<float>(n), sum.y / static_cast<float>(n), sum.z / static_cast<float>(n)} : Vec3{};
}

void TestFirstVoice()
{
    const town::TownData& t = Town();
    static Meshes m;
    const View v = FirstFrame(m);
    // the boatman: a mark to read of B, beside the start, seen from the eye, written on the page of the lighthouse
    int index = -1;
    for (std::size_t i = 0; i < t.things.size(); ++i)
    {
        if (t.things[i].name == town::kFirstVoice && t.things[i].verb == town::Verb::Read)
        {
            index = static_cast<int>(i);
        }
    }
    CHECK(index >= 0);
    if (index < 0)
    {
        return;
    }
    const town::ThingDef& d = t.things[static_cast<std::size_t>(index)];
    const float dx = d.handle.x - t.spawn.x;
    const float dz = d.handle.z - t.spawn.z;
    CHECK(d.item == "Q4" && !d.text.empty() && std::sqrt(dx * dx + dz * dz) < 4.0f);
    CHECK(!Blocked(m.b, v.eye, d.handle));
    // heard at the start: read, its line is the words, and the question the player is on is still none
    town::Things things;
    things.Init(t);
    CHECK(things.Exists(static_cast<std::size_t>(index)));
    CHECK(things.Hear(town::kFirstVoice) == index && things.IsRead(static_cast<std::size_t>(index)) && things.Text() == d.text &&
          things.LastRead().empty());
    CHECK(things.Hear("nobody") == -1 && things.Text().empty());
    // the embers never lead to him, standing beside the body
    town::Guidance g;
    g.Init(t, town::GuidanceSettings{});
    g.Update(0.016f, t.spawn, things, true);
    CHECK(g.Goal() >= 0 && g.Goal() != index);
    // the lit window of his hut: seen past the heap from the eye and the camera of the first frame, and in the picture
    const Vec3 window = HutWindow();
    CHECK(window.y > 1.0f);
    // the glass of the art lies back in its reveal (0.22 m), behind the face of the plan's wall, which has no window holes:
    // the line is measured to the face of the opening, 0.35 m short of the glass
    CHECK(!Blocked(m.b, v.eye, Toward(v.eye, window, 0.35f)) && !Blocked(m.b, v.camera, Toward(v.camera, window, 0.35f)));
    float x = 0.0f;
    float y = 0.0f;
    CHECK(Project(v, window, v.fov, 16.0f / 9.0f, x, y) && std::fabs(x) <= 0.92f && std::fabs(y) <= 0.92f);
    std::printf("  the boatman %.1f m from the start; the hut window at %.1f %.1f %.1f, in the picture at %.2f %.2f\n",
                static_cast<double>(std::sqrt(dx * dx + dz * dz)), static_cast<double>(window.x),
                static_cast<double>(window.y), static_cast<double>(window.z), static_cast<double>(x),
                static_cast<double>(y));
}

} // namespace

int main()
{
    TestRays();
    TestFirstFrame();
    TestCompass();
    TestFirstLesson();
    TestFirstVoice();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
