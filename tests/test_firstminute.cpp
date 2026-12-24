// test_firstminute.cpp - the first minute of the game, proved on the harbour (no window, no GPU). Reads data/town.dlt
// (python tools/dlmap.py build).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_firstminute.cpp -o test_firstminute
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only firstminute
// Why: a player who does not ask for help must still know what the game asks (docs/DESIGN.md 2, principle 7; 10.6). The goal is the
// dark lighthouse at the top of the island, in sight from the first frame. There is no marker: nothing is "the next thing to
// do" (3.4); help comes only when the player is stuck (10.9). What is checked:
//   1. the rays: from the camera of the first frame, and from the eye, the shaft of the lighthouse is seen (nothing of the town
//      that is solid in the evening is in the way: the island, the props and the things)
//   2. the first frame: the shaft of the lighthouse is inside the picture for the lens of the game ([camera] fov_deg) on the screens
//      16:9 and 16:10 and for a wide lens (90 degrees) on 4:3 as well
//   3. the opening: the game opens in the evening
// Returns 1 when a check fails.

#include "check.h"
#include "scene/FollowCamera.h"
#include "scene/Moments.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TownPlayer.h"

#include <algorithm>
#include <array>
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
    town::TriMesh island;
    std::array<town::TriMesh, dl::scene::kStateCount> props; ///< [state]: its solid props, as app/TownSession.cpp builds them
    town::Moments moments;
    town::Things things;
    Meshes()
        : island(Town().BuildMesh(town::TownData::kBase)),
          props(Town().BuildProps()), moments(&island, props)
    {
        things.Init(Town());
        things.ApplyTo(moments);
    }
    Meshes(const Meshes&) = delete;
    Meshes& operator=(const Meshes&) = delete;
};

/// UNITS: metres: the ball that Blocked moves along the line, and its step: less than the ball is wide, so no thin wall is stepped over.
constexpr float kSightRadius = 0.02f;
constexpr float kSightStep = 0.03f;

/// True when something solid in `state` lies on the line from `from` to `to`: the island, the props of the state or a thing.
bool Blocked(const town::Moments& moments, const Vec3& from, const Vec3& to, int state)
{
    const Vec3 d = tri::Sub(to, from);
    const int steps = static_cast<int>(std::ceil(std::sqrt(tri::Dot(d, d)) / kSightStep));
    for (int i = 0; i <= steps; ++i)
    {
        const float f = static_cast<float>(i) / static_cast<float>(steps);
        Vec3 ball{from.x + d.x * f, from.y + d.y * f, from.z + d.z * f};
        if (moments.PushOut(ball, kSightRadius, state) > 0.0f)
        {
            return true;
        }
    }
    return false;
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
    const Vec3 level{v.pivot.x, v.pivot.y + dl::follow::Lift(s, s.distance, dl::follow::RestFovDeg(s)), v.pivot.z};
    const float pull = dl::follow::Pull(
        s, town::CameraClearDistance(m.moments, level, dl::follow::Forward(v.yaw, playerPitch), s.distance, t.startState, t.startState));
    v.fov = dl::follow::FovDeg(s, pull);
    v.pitch = dl::follow::ViewPitch(s, playerPitch, pull);
    const Vec3 forward = dl::follow::Forward(v.yaw, v.pitch);
    float boom = s.distance;
    for (int pass = 0; pass < 2; ++pass) // the lift follows the boom, the boom the lift: twice is settled to a millimetre
    {
        const Vec3 centre{v.pivot.x, v.pivot.y + dl::follow::Lift(s, boom, v.fov), v.pivot.z};
        boom = town::CameraClearDistance(m.moments, centre, forward, s.distance, t.startState, t.startState);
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

/// `p` moved `by` metres toward `from`: a point on the outside of the thing that `p` is in (the lighthouse is a solid: a ray to a
/// point inside it meets its own faces).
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

void TestRays()
{
    static Meshes m;
    const View v = FirstFrame(m);
    std::printf("  first frame: yaw %.2f pitch %.2f, eye %.1f %.1f %.1f, camera %.1f %.1f %.1f\n", static_cast<double>(v.yaw),
                static_cast<double>(v.pitch), static_cast<double>(v.eye.x), static_cast<double>(v.eye.y),
                static_cast<double>(v.eye.z), static_cast<double>(v.camera.x), static_cast<double>(v.camera.y),
                static_cast<double>(v.camera.z));
    const Vec3 lighthouse = LighthouseShaft();
    const int state = Town().startState;
    CHECK(!Blocked(m.moments, v.camera, Toward(v.camera, lighthouse, 0.2f), state) && !Blocked(m.moments, v.eye, Toward(v.eye, lighthouse, 0.2f), state));
    CHECK(Blocked(m.moments, v.camera, Toward(v.camera, lighthouse, -1.0f), state)); // a line that goes on into the shaft meets it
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
    const Vec3 p = LighthouseShaft();
    float worst = 0.0f;
    int outside = 0;
    for (const auto& [fov, aspect] : {std::pair<float, float>{v.fov, 16.0f / 9.0f}, {v.fov, 16.0f / 10.0f}, {90.0f, 16.0f / 9.0f},
                                       {90.0f, 16.0f / 10.0f}, {90.0f, 4.0f / 3.0f}})
    {
        // inside the frame: over the roofs the shaft is seen just under the top edge
        float x = 0.0f;
        float y = 0.0f;
        const bool in = Project(v, p, fov, aspect, x, y) && std::fabs(x) <= 1.0f && std::fabs(y) <= 1.0f;
        if (!in)
        {
            std::printf("  outside: lens %.0f aspect %.2f point %.1f %.1f %.1f (%.2f %.2f)\n", static_cast<double>(fov),
                        static_cast<double>(aspect), static_cast<double>(p.x), static_cast<double>(p.y), static_cast<double>(p.z),
                        static_cast<double>(x), static_cast<double>(y));
        }
        outside += in ? 0 : 1;
        if (in)
        {
            worst = std::max({worst, std::fabs(x), std::fabs(y)});
        }
    }
    std::printf("  inside the picture for the lens and screens of the game; the nearest to an edge: %.2f of the half\n",
                static_cast<double>(worst));
    CHECK(outside == 0);
}

void TestOpening()
{
    CHECK(Town().startState == dl::scene::kStateEvening); // the game opens in the evening
}

} // namespace

int main()
{
    TestRays();
    TestFirstFrame();
    TestOpening();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
