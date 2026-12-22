// test_clamber.cpp - the clamber of the walking body (src/scene/Player.h Clamber, docs/DESIGN.md 3.7 and 7.4), on
// walls made here: no window, no GPU, no town file.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_clamber.cpp -o test_clamber
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only clamber
// What is checked:
//   1. a ledge with a level top: 1.2, 1.6 and 2.0 m are clambered onto without a jump key, in about 0.6 s, and the body
//      stands on the top at the end; while it lasts the body is Clambering and carried (it never goes through the wall
//      below the top)
//   2. what is not a ledge: 2.3 m and 2.6 m (too high, also with a jump pressed all the time: the height is measured
//      from the feet, so a jump adds nothing), a wall with no top (a thin one), a pitched roof (not level), a top with
//      a ceiling 1.0 m over it (no room for the body)
//   2b. a thin wall standing on the top, over the way of the body, refuses the clamber (it is not free)
//   3. what is a step stays a step: 0.40 m is walked up without a clamber
//   4. a body that does not walk into the wall (standing against it, or walking along it) does not clamber
//   5. the numbers: a clamber of 0 m is off, the settings are pulled into their range
//   6. a grip (Player.h Grip): a marked ledge of 2.8 m is caught by a jump into it, the body hangs and then stands on the
//      top; the same ledge unmarked, a marked ledge of 3.3 m, a walk into the marked ledge with no jump, and a grip of
//      the storm night alone in the evening refuse it; Moments::GripAt finds a line in reach and at its height only
//   6b. the harbour office: a landing 1.3 m deep and 4.0 m up on a wall, a stone of 1.2 m in front of it; a jump from the
//      stone catches the marked edge of the landing (2.8 m up), also from under the edge
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>

namespace
{

using dl::Player;
using dl::Vec3;
namespace town = dl::town;

constexpr float kDt = 1.0f / 60.0f;

/// A closed box.
void Block(town::TriMesh& m, float x0, float x1, float y0, float y1, float z0, float z1)
{
    const Vec3 v[8] = {{x0, y0, z0}, {x1, y0, z0}, {x1, y0, z1}, {x0, y0, z1},
                       {x0, y1, z0}, {x1, y1, z0}, {x1, y1, z1}, {x0, y1, z1}};
    const int q[6][4] = {{0, 1, 2, 3}, {4, 5, 6, 7}, {0, 1, 5, 4}, {1, 2, 6, 5}, {2, 3, 7, 6}, {3, 0, 4, 7}};
    for (const auto& f : q)
    {
        m.Add(v[f[0]], v[f[1]], v[f[2]]);
        m.Add(v[f[0]], v[f[2]], v[f[3]]);
    }
}

struct Scene
{
    town::TriMesh mesh;
    Scene()
    {
        Block(mesh, -30.0f, 30.0f, -1.0f, 0.0f, -30.0f, 30.0f); // the ground, top at y = 0
    }
    void Finish()
    {
        mesh.Build();
    }
};

struct Walk
{
    float top = -1.0e9f;      ///< UNITS: metres: the highest the feet were
    float endY = 0.0f;
    float endZ = 0.0f;
    float clamberSeconds = 0.0f;
    float edgeY = 0.0f;       ///< UNITS: metres: the edge it holds (Player::ClimbNow)
    float edgeZ = 1.0e9f;
    float progress = 0.0f;    ///< the most of the way up that was said
    bool jumped = false;
    bool ended = false;       ///< the clamber was over by the end
    float worstInside = 0.0f; ///< UNITS: metres: how far into the wall (below its top) the body went at the most
};

/// Walks along +z from z = -3 toward a wall that starts at z = 0, for `seconds`. `jump` presses the jump key all the
/// time; `along`: walks along x instead (beside the wall); `still`: no key at all.
Walk Run(const town::TriMesh& mesh, float topY, float seconds, bool jump = false, bool along = false, bool still = false)
{
    town::Moments moments(&mesh);
    Player body;
    body.SetTown(&moments);
    body.SetSpawn({0.0f, 0.0f, -3.0f});
    body.Respawn();
    for (int i = 0; i < 30; ++i)
    {
        body.Update({}, {0.0f, 0.0f, 1.0f}, 0, kDt);
    }
    Walk w;
    Player::Input in;
    in.moveForward = still ? 0.0f : 1.0f;
    in.moveRight = 0.0f;
    Vec3 look{0.0f, 0.0f, 1.0f};
    if (along)
    {
        in.moveForward = 0.0f;
        in.moveRight = 1.0f; // right of +z is +x: along the wall, not into it
        body.Respawn();
        body.Place({0.0f, 1.55f, -0.4f});
        for (int i = 0; i < 30; ++i)
        {
            body.Update({}, look, 0, kDt);
        }
    }
    bool wasClambering = false;
    for (int i = 0; i < static_cast<int>(seconds / kDt); ++i)
    {
        in.jumpPressed = jump && (i % 20 == 0);
        body.Update(in, look, 0, kDt);
        const Vec3 f = body.SolidFeet();
        w.top = std::max(w.top, f.y);
        w.jumped = w.jumped || body.Jumping();
        if (body.Clambering())
        {
            w.clamberSeconds += kDt;
            w.edgeY = body.ClimbNow().edge.y;
            w.edgeZ = body.ClimbNow().edge.z;
            w.progress = std::max(w.progress, body.ClimbNow().progress);
            wasClambering = true;
            if (f.z > 0.0f - 0.2f && f.y < topY - 0.05f)
            {
                w.worstInside = std::max(w.worstInside, f.z); // over the face of the wall below its top
            }
        }
        w.ended = wasClambering && !body.Clambering();
    }
    w.endY = body.SolidFeet().y;
    w.endZ = body.SolidFeet().z;
    return w;
}

/// A ledge: a box from z = 0 to z = 12, `h` high (deep enough that the body does not walk off it).
Walk Ledge(float h, bool jump = false)
{
    Scene s;
    Block(s.mesh, -4.0f, 4.0f, 0.0f, h, 0.0f, 12.0f);
    s.Finish();
    return Run(s.mesh, h, 2.0f, jump);
}

void TestLedges()
{
    for (const float h : {1.2f, 1.6f, 2.0f})
    {
        const Walk w = Ledge(h);
        CHECK(std::fabs(w.endY - h) < 0.03f); // stands on the top
        CHECK(w.endZ > 0.1f);                 // and on it, not in front of it
        CHECK(!w.jumped);                     // with no jump
        const float seconds = 0.6f * (0.6f + 0.4f * h); // a higher ledge takes longer
        CHECK(w.clamberSeconds > seconds - 0.05f && w.clamberSeconds < seconds + 0.05f);
        CHECK(std::fabs(w.edgeZ) < 0.01f && std::fabs(w.edgeY - h) < 0.01f); // the edge the hands are set on
        CHECK(w.progress > 0.9f);
        CHECK(w.ended);
        CHECK(w.worstInside < 0.05f); // up the face before over the edge
    }
}

void TestNotLedges()
{
    for (const float h : {2.3f, 2.6f, 3.0f})
    {
        const Walk w = Ledge(h);
        CHECK(w.top < 0.1f && w.clamberSeconds == 0.0f);
        const Walk j = Ledge(h, true); // a jump pressed all the time adds nothing
        CHECK(j.top < 1.65f && j.clamberSeconds == 0.0f);
    }
    {
        Scene s; // a wall with no top: 0.2 m thick
        Block(s.mesh, -4.0f, 4.0f, 0.0f, 1.6f, 0.0f, 0.2f);
        s.Finish();
        const Walk w = Run(s.mesh, 1.6f, 2.0f);
        CHECK(w.clamberSeconds == 0.0f && w.top < 0.1f);
    }
    {
        Scene s; // a pitched roof: the face of an eave 1.6 m high, then a slope rising 0.6 m over 3 m (11 degrees: not level)
        const Vec3 a{-4.0f, 0.0f, 0.0f}, b{4.0f, 0.0f, 0.0f}, c{-4.0f, 1.6f, 0.0f}, d{4.0f, 1.6f, 0.0f};
        const Vec3 e{-4.0f, 2.2f, 3.0f}, f{4.0f, 2.2f, 3.0f};
        s.mesh.Add(a, b, d);
        s.mesh.Add(a, d, c);
        s.mesh.Add(c, d, f);
        s.mesh.Add(c, f, e);
        s.mesh.Add(e, f, {4.0f, 0.0f, 3.0f});
        s.mesh.Add(e, {4.0f, 0.0f, 3.0f}, {-4.0f, 0.0f, 3.0f});
        s.Finish();
        const Walk w = Run(s.mesh, 1.6f, 2.0f);
        CHECK(w.clamberSeconds == 0.0f);
    }
    {
        Scene s; // a ledge of 1.2 m with a ceiling 1.0 m over its top: no room for the body
        Block(s.mesh, -4.0f, 4.0f, 0.0f, 1.2f, 0.0f, 3.0f);
        Block(s.mesh, -4.0f, 4.0f, 2.2f, 2.6f, 0.0f, 3.0f);
        s.Finish();
        const Walk w = Run(s.mesh, 1.2f, 2.0f);
        CHECK(w.clamberSeconds == 0.0f);
    }
}

void TestWallOverTheTop()
{
    // a ledge of 1.2 m with a wall of half a metre standing on it 0.3 m from its face (the sill of the upper door of the harbour office,
    // beside the door): the top is not free, and a ball inside so thin a wall is pushed only a little, but not the body on its way in
    Scene s;
    Block(s.mesh, -4.0f, 4.0f, 0.0f, 1.2f, 0.0f, 12.0f);
    Block(s.mesh, -4.0f, 4.0f, 1.2f, 4.0f, 0.3f, 0.8f);
    s.Finish();
    const Walk w = Run(s.mesh, 1.2f, 2.0f);
    CHECK(w.clamberSeconds == 0.0f && w.top < 0.1f);
    Scene open; // the same without the wall: a clamber
    Block(open.mesh, -4.0f, 4.0f, 0.0f, 1.2f, 0.0f, 12.0f);
    open.Finish();
    CHECK(Run(open.mesh, 1.2f, 2.0f).clamberSeconds > 0.5f);
}

void TestStepIsNotClamber()
{
    const Walk w = Ledge(0.40f);
    CHECK(w.clamberSeconds == 0.0f);
    CHECK(std::fabs(w.endY - 0.40f) < 0.03f);
}

void TestNotWalkingInto()
{
    Scene s;
    Block(s.mesh, -4.0f, 4.0f, 0.0f, 1.6f, 0.0f, 3.0f);
    s.Finish();
    const Walk still = Run(s.mesh, 1.6f, 1.5f, false, false, true);
    CHECK(still.clamberSeconds == 0.0f);
    const Walk along = Run(s.mesh, 1.6f, 1.5f, false, true, false);
    CHECK(along.clamberSeconds == 0.0f);
}

struct Catch
{
    float endY = 0.0f;
    float endZ = 0.0f;
    float seconds = 0.0f; ///< UNITS: seconds the climb lasted
    bool hung = false;    ///< Hanging was true at some time
    bool ended = false;
};

/// Walks along +z toward a ledge `h` high from z = 0 (marked when `grips` has a line on its edge) and presses the jump once
/// at z = -1.0 (none when `jump` is false); `layer` is the game's layer the body is in (0 the evening, 1 the storm
/// night: scene::StateOfLayer).
Catch Jump(float h, const std::vector<town::Grip>& grips, bool jump = true, int layer = 0)
{
    Scene s;
    Block(s.mesh, -4.0f, 4.0f, 0.0f, h, 0.0f, 12.0f);
    s.Finish();
    town::Moments moments(&s.mesh);
    moments.SetGrips(&grips);
    Player body;
    body.SetTown(&moments);
    body.SetSpawn({0.0f, 0.0f, -3.0f});
    body.Respawn();
    const Vec3 look{0.0f, 0.0f, 1.0f};
    for (int i = 0; i < 30; ++i)
    {
        body.Update({}, look, layer, kDt);
    }
    Player::Input in;
    in.moveForward = 1.0f;
    bool pressed = false;
    bool was = false;
    Catch c;
    for (int i = 0; i < static_cast<int>(3.0f / kDt); ++i)
    {
        in.jumpPressed = jump && !pressed && body.SolidFeet().z > -1.0f;
        pressed = pressed || in.jumpPressed;
        body.Update(in, look, layer, kDt);
        if (body.Clambering())
        {
            c.seconds += kDt;
            was = true;
        }
        c.hung = c.hung || body.Hanging();
        c.ended = was && !body.Clambering();
    }
    c.endY = body.SolidFeet().y;
    c.endZ = body.SolidFeet().z;
    return c;
}

void TestGrips()
{
    const std::uint8_t both = dl::scene::kEvening | dl::scene::kStorm; // the prop states of a grip: the evening and the night
    const std::vector<town::Grip> at28{{{-4.0f, 2.8f, 0.0f}, {4.0f, 2.8f, 0.0f}, both}};
    const Catch c = Jump(2.8f, at28);
    CHECK(std::fabs(c.endY - 2.8f) < 0.03f && c.endZ > 0.1f); // on the top
    CHECK(c.hung && c.ended);
    CHECK(c.seconds > 1.0f && c.seconds < 1.2f);
    CHECK(Jump(2.8f, {}).endY < 0.1f);                        // unmarked: closed to the jump
    CHECK(Jump(2.8f, at28, false).endY < 0.1f);               // a walk does not catch a grip
    const std::vector<town::Grip> at33{{{-4.0f, 3.3f, 0.0f}, {4.0f, 3.3f, 0.0f}, both}};
    CHECK(Jump(3.3f, at33).endY < 0.1f);                      // over gripHeight
    const std::vector<town::Grip> onlyNight{{{-4.0f, 2.8f, 0.0f}, {4.0f, 2.8f, 0.0f}, dl::scene::kStorm}};
    CHECK(Jump(2.8f, onlyNight, true, 0).endY < 0.1f);            // a grip of the storm night in the evening (layer 0)
    CHECK(std::fabs(Jump(2.8f, onlyNight, true, 1).endY - 2.8f) < 0.03f); // and in the storm night (layer 1)
    // GripAt: in reach in plan, at the height of the line, past its ends only within reach
    town::TriMesh none;
    none.Build();
    town::Moments m(&none);
    m.SetGrips(&at28);
    CHECK(m.GripAt(0.0f, 2.8f, 0.3f, 0, 0.4f));
    CHECK(!m.GripAt(0.0f, 2.8f, 0.6f, 0, 0.4f));
    CHECK(!m.GripAt(0.0f, 2.5f, 0.0f, 0, 0.4f));
    CHECK(m.GripAt(4.3f, 2.8f, 0.0f, 1, 0.4f) && !m.GripAt(4.5f, 2.8f, 0.0f, 1, 0.4f));
}

/// The landing of the harbour office: a wall from z = 2.6, a landing from z = 1.3 to it, top 4.0 m, 0.25 m thick; a
/// stone of 1.2 m from z = 0.05 to 1.25; its edge a grip. The body stands on the stone at z `from` and jumps at once
/// toward the wall. Returns the height of the feet at the end.
float FromStone(float from)
{
    Scene s;
    Block(s.mesh, -4.0f, 4.0f, 0.0f, 8.0f, 2.6f, 4.0f);
    Block(s.mesh, -1.1f, 1.1f, 3.75f, 4.0f, 1.3f, 2.6f);
    Block(s.mesh, -0.6f, 0.6f, 0.0f, 1.2f, 0.05f, 1.25f);
    s.Finish();
    const std::uint8_t both = dl::scene::kEvening | dl::scene::kStorm;
    const std::vector<town::Grip> lip{{{-1.1f, 4.0f, 1.3f}, {1.1f, 4.0f, 1.3f}, both}};
    town::Moments moments(&s.mesh);
    moments.SetGrips(&lip);
    Player body;
    body.SetTown(&moments);
    body.SetSpawn({0.0f, 1.2f, from});
    body.Respawn();
    const Vec3 look{0.0f, 0.0f, 1.0f};
    for (int i = 0; i < 30; ++i)
    {
        body.Update({}, look, 0, kDt);
    }
    Player::Input in;
    in.moveForward = 1.0f;
    for (int i = 0; i < static_cast<int>(3.0f / kDt); ++i)
    {
        in.jumpPressed = i == 1;
        body.Update(in, look, 0, kDt);
    }
    return body.SolidFeet().y;
}

void TestSettings()
{
    Player p;
    Player::Settings s;
    s.clamberHeight = 9.0f;
    s.clamberSeconds = -1.0f;
    p.SetSettings(s);
    CHECK(p.GetSettings().clamberHeight <= 2.4f);
    CHECK(p.GetSettings().clamberSeconds >= 0.2f);
    s.gripHeight = 9.0f;
    s.gripSeconds = 0.0f;
    p.SetSettings(s);
    CHECK(p.GetSettings().gripHeight <= 3.2f && p.GetSettings().gripSeconds >= 0.4f);
    s.gripHeight = 3.0f;
    s.gripSeconds = 1.1f;
    s.clamberHeight = 0.0f;
    s.clamberSeconds = 0.6f;
    Player off;
    off.SetSettings(s);
    Scene sc;
    Block(sc.mesh, -4.0f, 4.0f, 0.0f, 1.6f, 0.0f, 3.0f);
    sc.Finish();
    town::Moments moments(&sc.mesh);
    off.SetTown(&moments);
    off.SetSpawn({0.0f, 0.0f, -3.0f});
    off.Respawn();
    Player::Input in;
    in.moveForward = 1.0f;
    for (int i = 0; i < 150; ++i)
    {
        off.Update(in, {0.0f, 0.0f, 1.0f}, 0, kDt);
    }
    CHECK(!off.Clambering() && off.SolidFeet().y < 0.1f); // a clamber of 0 m is off
}

} // namespace

int main()
{
    TestLedges();
    TestNotLedges();
    TestWallOverTheTop();
    TestStepIsNotClamber();
    TestNotWalkingInto();
    TestGrips();
    CHECK(std::fabs(FromStone(0.5f) - 4.0f) < 0.03f);  // from the middle of the stone
    CHECK(std::fabs(FromStone(1.05f) - 4.0f) < 0.03f); // from its inner edge, the head under the landing
    TestSettings();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
