// test_player.cpp - tests of the walking body (no window, no GPU): src/scene/Player.h on small rooms made here.
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_player.cpp -o test_player
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only player
// Header-only: there is no .cpp to add to the project. What is checked:
//   1. standing: the body rests on the floor (feet at the top of the floor, eye at the eye height) and a fall ends
//      there
//   2. walking: forward, back and sideways at the walking speed (after the short run-up of the acceleration); two keys
//      are not faster; looking up or down does not slow it; the walk direction (WishDirection) is a unit vector, (0, 0)
//      without keys
//   3. edges: a body that walks off one falls
//   4. states: the red cube stops the body in the evening and not in the storm night; standing on top of an object and
//      switching to the state in which it does not exist makes the body fall
//   5. falling off the floor puts the body back at the spawn point
//   6. FEEL: full speed in about 0.12 s and a stop in stopSeconds (0.24 s, v * T / 2 metres); a fall takes sqrt(2h / g)
//      at any frame rate; the air steers more slowly than the ground; a hard landing is reported once (for the camera
//      dip); a wall takes away the walk into it (no stored speed), also when the floor pushes in the same step
//   6b. MOMENTUM: three paces (walk, jog, sprint; sprint wins over walk); a jog keeps its speed through the air, a sprint
//      gives back what is more than airSpeedMax at the edge, keys let go in the air do not stop the body, a landing keeps
//      most of the speed; LandingSoon is 0 at the edge and rises before the contact
//   7. RAMPS AND STEPS: up and down ramps of 15 .. 32 degrees at full speed without a stop; walking DOWN a 27 degree
//      ramp the body stays on the ground in every frame (no small hops: the camera does not shake); a step down of 0.3
//      m keeps the body on the ground, one of 0.8 m does not; walking off an edge still falls
//   8. a long random run in the evening and the storm night: never a bad number, never inside a solid
//   9. bad input (NaN, zero or negative time, a huge frame, nonsense settings) changes nothing that matters
//  10. RUN-OFF REACH: the furthest that a sprinting body lands from an edge, on floors 0.6 to 3 m under it, is never
//      more than the rule of tests/reach.h, by which the maximal body of tests/test_route.cpp falls, and not far less
//  11. LANDING: a fall of more than 2.6 m leaves a recovery (slow, no sprint) and one of 1.5 m does not;
//      every landing leaves a LandWeight that dies away (there is no climb)
//  12. STANDING ON A SLOPE: standing still on 20, 30 and 50 degrees for 10 s moves the feet by less than 1 cm
// Returns 1 when a check fails.

#include "check.h"
#include "reach.h"
#include "scene/Player.h"
#include "scene/SceneData.h"
#include "scene/TriMesh.h"
#include "scene/WayBack.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <limits>
#include <memory>

namespace
{

using dl::Player;
using dl::Vec3;
namespace town = dl::town;

constexpr float kFloor = -1.0f; // the top of the floor of the default room
constexpr float kRowZ = 3.0f;   // the middle of the objects of the room
constexpr unsigned kEvening = dl::scene::kEvening; // the masks of a solid: in the evening, in the storm night, in both
constexpr unsigned kNight = dl::scene::kStorm;
constexpr unsigned kBoth = kEvening | kNight;
constexpr float kDt = 1.0f / 60.0f;  // UNITS: seconds, one frame
const Vec3 kAhead{0.0f, 0.0f, 1.0f}; // looking along +Z, as the camera does at the start

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

/// The distance that the run-up costs: starting from a stand, the body is behind a body that had full speed at once by
/// the integral of what is missing of v: over startShare of it at groundAccel, then over the rest at driveAccel.
float RunUpLoss()
{
    const Player::Settings s{};
    const float v = s.walkSpeed;
    const float rest = (1.0f - s.startShare) * v;
    return (v * v - rest * rest) / (2.0f * s.groundAccel) + rest * rest / (2.0f * s.driveAccel);
}

/// The solid of a test room: boxes and ramps as triangles. A box is given by its centre and size. What stands in the
/// evening and the storm night is the island of the room; what stands in one of them only is an extra solid of its
/// prop state (0 the evening, 1 the storm night: scene/SceneData.h), as the things of the town are (scene/Moments.h
/// SetExtra).
struct Room
{
    town::TriMesh both;
    town::TriMesh evening;
    town::TriMesh night;
    town::Moments moments;

    Room() : moments(&both)
    {
        moments.SetExtra(0, {&evening});
        moments.SetExtra(1, {&night});
    }
    Room(const Room&) = delete;
    Room& operator=(const Room&) = delete;

    void Quad(const Vec3& p0, const Vec3& p1, const Vec3& p2, const Vec3& p3, unsigned mask)
    {
        town::TriMesh& mesh = mask == kBoth ? both : (mask == kEvening ? evening : night);
        mesh.Add(p0, p1, p2);
        mesh.Add(p0, p2, p3);
    }

    void Box(float cx, float cy, float cz, float sx, float sy, float sz, unsigned mask = kBoth)
    {
        const float x0 = cx - 0.5f * sx, x1 = cx + 0.5f * sx;
        const float y0 = cy - 0.5f * sy, y1 = cy + 0.5f * sy;
        const float z0 = cz - 0.5f * sz, z1 = cz + 0.5f * sz;
        Quad({x0, y1, z0}, {x1, y1, z0}, {x1, y1, z1}, {x0, y1, z1}, mask); // top
        Quad({x0, y0, z0}, {x1, y0, z0}, {x1, y0, z1}, {x0, y0, z1}, mask); // bottom
        Quad({x0, y0, z0}, {x1, y0, z0}, {x1, y1, z0}, {x0, y1, z0}, mask); // south
        Quad({x0, y0, z1}, {x1, y0, z1}, {x1, y1, z1}, {x0, y1, z1}, mask); // north
        Quad({x0, y0, z0}, {x0, y0, z1}, {x0, y1, z1}, {x0, y1, z0}, mask); // west
        Quad({x1, y0, z0}, {x1, y0, z1}, {x1, y1, z1}, {x1, y1, z0}, mask); // east
    }

    /// A ramp along +Z whose top runs from (z0, y0) to (z1, y1), between x0 and x1, a slab of 0.2 m under its top.
    void Ramp(float x0, float x1, float z0, float y0, float z1, float y1, unsigned mask = kBoth)
    {
        const float dz = z1 - z0;
        const float dy = y1 - y0;
        const float length = std::sqrt(dz * dz + dy * dy);
        const float nz = -dy / length * 0.2f; // 0.2 m under the top, at a right angle to it
        const float ny = dz / length * 0.2f;
        Quad({x0, y0, z0}, {x1, y0, z0}, {x1, y1, z1}, {x0, y1, z1}, mask);
        Quad({x0, y0 - ny, z0 - nz}, {x1, y0 - ny, z0 - nz}, {x1, y1 - ny, z1 - nz}, {x0, y1 - ny, z1 - nz}, mask);
        Quad({x0, y0, z0}, {x0, y1, z1}, {x0, y1 - ny, z1 - nz}, {x0, y0 - ny, z0 - nz}, mask);
        Quad({x1, y0, z0}, {x1, y1, z1}, {x1, y1 - ny, z1 - nz}, {x1, y0 - ny, z0 - nz}, mask);
        Quad({x0, y0, z0}, {x1, y0, z0}, {x1, y0 - ny, z0 - nz}, {x0, y0 - ny, z0 - nz}, mask);
        Quad({x0, y1, z1}, {x1, y1, z1}, {x1, y1 - ny, z1 - nz}, {x0, y1 - ny, z1 - nz}, mask);
    }

    void Build()
    {
        both.Build();
        evening.Build();
        night.Build();
    }
};

/// A player in a room (BORROWED: the room outlives the world). Without a room: the default one, a floor of 24 x 24 m
/// (x -12 .. 12, z -9 .. 15) with its top at kFloor, in the evening and the storm night.
struct World
{
    std::unique_ptr<Room> own;
    Player player;
    int state = 0; // the prop state: 0 the evening, 1 the storm night (scene/SceneData.h)

    explicit World(const Room* room = nullptr)
    {
        if (room == nullptr)
        {
            own = std::make_unique<Room>();
            own->Box(0.0f, kFloor - 0.1f, kRowZ, 24.0f, 0.2f, 24.0f);
            own->Build();
            room = own.get();
        }
        player.SetTown(&room->moments);
        player.SetSpawn({0.0f, kFloor, -3.0f});
        player.Respawn();
    }

    void Run(float seconds, Player::Input input = {}, Vec3 look = kAhead, float dt = kDt)
    {
        const int frames = static_cast<int>(std::lround(seconds / dt));
        for (int i = 0; i < frames; ++i)
        {
            player.Update(input, look, state, dt);
        }
    }

    void PlaceFeet(const Vec3& feet)
    {
        player.Place({feet.x, feet.y + player.GetSettings().eyeHeight, feet.z});
    }
};

Player::Input Keys(float forward, float right = 0.0f)
{
    Player::Input input;
    input.moveForward = forward;
    input.moveRight = right;
    return input;
}

/// A floor at `height` whose edge is at z = 0, and past it a floor at 0: what a body that runs along +Z falls onto.
void TwoFloors(Room& room, float height)
{
    room.Box(0.0f, height - 0.1f, -10.0f, 20.0f, 0.2f, 20.0f);
    room.Box(0.0f, -0.1f, 10.0f, 20.0f, 0.2f, 40.0f);
    room.Build();
}

/// Runs along +Z from 4 m before the edge of TwoFloors until the feet have left the ground; false when they never do.
bool RunOff(World& w, float height, const Player::Input& input, float dt = kDt)
{
    w.PlaceFeet({0.0f, height, -4.0f});
    w.Run(0.1f);
    for (int i = 0; i < 1200; ++i)
    {
        w.Run(dt, input, kAhead, dt);
        if (!w.player.Grounded())
        {
            return true;
        }
    }
    return false;
}

/// Goes on with `input` until the body stands.
void Fall(World& w, const Player::Input& input, float dt = kDt)
{
    for (int i = 0; i < 2400 && !w.player.Grounded(); ++i)
    {
        w.Run(dt, input, kAhead, dt);
    }
}

void TestStanding()
{
    World w;
    w.Run(1.0f);
    CHECK(w.player.Grounded());
    CHECK(Near(w.player.Feet().y, kFloor, 0.005f));
    CHECK(Near(w.player.Eye().y, kFloor + w.player.GetSettings().eyeHeight, 0.005f));
    CHECK(Near(w.player.VerticalSpeed(), 0.0f, 0.5f));
    CHECK(Near(w.player.Feet().x, 0.0f, 1e-3f) && Near(w.player.Feet().z, -3.0f, 1e-3f)); // it did not drift
    for (int state = 0; state < 2; ++state) // a fall from a height ends on the floor, in the evening and the storm night
    {
        World f;
        f.state = state;
        f.player.Place({0.0f, 6.0f, -3.0f});
        f.Run(0.2f);
        CHECK(!f.player.Grounded()); // still in the air
        f.Run(1.5f);
        CHECK(f.player.Grounded() && Near(f.player.Feet().y, kFloor, 0.005f));
    }
}

/// Someone in the way holds her where she was, frame after frame (app/TownSessionSight.cpp KeepFromSora): she stands there on the
/// ground, and the way back does not take her for one wedged in the air.
void TestHeldBack()
{
    for (const bool carried : {true, false})
    {
        World w;
        w.Run(0.5f);
        town::WayBack way;
        way.Begin(w.player.SolidFeet());
        int back = 0;
        Player::Input ahead;
        ahead.moveForward = 1.0f;
        for (int i = 0; i < 180; ++i)
        {
            const Vec3 before = w.player.SolidFeet();
            w.Run(kDt, ahead);
            carried ? w.player.Carry(before) : w.PlaceFeet(before);
            town::WayBack::Body body;
            body.feet = w.player.SolidFeet();
            body.grounded = w.player.Grounded();
            back += way.Update(body, kDt) ? 1 : 0;
        }
        CHECK(carried ? back == 0 : back > 0); // the second is what the first is there for
    }
}

void TestWalking()
{
    const float speed = Player().GetSettings().walkSpeed;
    const float walked = 0.5f * speed - RunUpLoss(); // 0.5 s from a stand
    {
        World w; // forward: along +Z
        w.Run(0.5f, Keys(1.0f));
        CHECK(Near(w.player.Feet().z, -3.0f + walked, 0.05f) && Near(w.player.Feet().x, 0.0f, 0.01f));
        CHECK(w.player.Grounded() && Near(w.player.Feet().y, kFloor, 0.005f)); // and it stays on the floor
        CHECK(Near(w.player.WishDirection().z, 1.0f, 1e-4f) && Near(w.player.WishDirection().x, 0.0f, 1e-4f));
        w.Run(kDt);
        CHECK(Near(w.player.WishDirection().x, 0.0f, 1e-6f) &&
              Near(w.player.WishDirection().z, 0.0f, 1e-6f)); // no key, no wish
    }
    {
        World w; // back
        w.Run(0.5f, Keys(-1.0f));
        CHECK(Near(w.player.Feet().z, -3.0f - walked, 0.05f));
    }
    {
        World w; // sideways: right of +Z is +X
        w.Run(0.5f, Keys(0.0f, 1.0f));
        CHECK(Near(w.player.Feet().x, walked, 0.05f) && Near(w.player.Feet().z, -3.0f, 0.01f));
        CHECK(Near(w.player.WishDirection().x, 1.0f, 1e-4f));
        World l;
        l.Run(0.5f, Keys(0.0f, -1.0f));
        CHECK(Near(l.player.Feet().x, -walked, 0.05f));
    }
    {
        World w; // two keys together: the same speed, at 45 degrees; the wish is still a unit vector
        w.Run(0.5f, Keys(1.0f, 1.0f));
        const float dx = w.player.Feet().x;
        const float dz = w.player.Feet().z + 3.0f;
        CHECK(Near(std::sqrt(dx * dx + dz * dz), walked, 0.05f) && Near(dx, dz, 0.01f));
        const Vec3 wish = w.player.WishDirection();
        CHECK(Near(std::sqrt(wish.x * wish.x + wish.z * wish.z), 1.0f, 1e-4f));
    }
    {
        World w; // looking up or down does not change the speed on the ground
        w.Run(0.5f, Keys(1.0f), {0.0f, 0.7071f, 0.7071f});
        CHECK(Near(w.player.Feet().z, -3.0f + walked, 0.05f));
        World d;
        d.Run(0.5f, Keys(1.0f), {0.0f, -0.7071f, 0.7071f});
        CHECK(Near(d.player.Feet().z, -3.0f + walked, 0.05f));
    }
    {
        World w; // looking along +X: forward is +X
        w.Run(0.5f, Keys(1.0f), {1.0f, 0.0f, 0.0f});
        CHECK(Near(w.player.Feet().x, walked, 0.05f) && Near(w.player.Feet().z, -3.0f, 0.01f));
        World g; // looking straight up: no direction on the ground, no walking
        g.Run(0.5f, Keys(1.0f), {0.0f, 1.0f, 0.0f});
        CHECK(Near(g.player.Feet().x, 0.0f, 1e-3f) && Near(g.player.Feet().z, -3.0f, 1e-3f));
    }
    {
        World w; // the walking speed can be changed, and 0 means standing still
        Player::Settings s;
        s.walkSpeed = 0.0f;
        w.player.SetSettings(s);
        w.Run(0.5f, Keys(1.0f));
        CHECK(Near(w.player.Feet().z, -3.0f, 1e-3f));
    }
}

void TestEdge()
{
    // walk +Z off the end of the floor (it ends at z = 15), with a clock of 1/120 s so that the moment is found exactly
    const float dt = 1.0f / 120.0f;
    const auto walkOff = [&](World& w)
    {
        w.PlaceFeet({0.0f, kFloor, 14.0f});
        w.Run(0.3f, Keys(0.0f), kAhead, dt);
        int guard = 0;
        while (w.player.Grounded() && guard++ < 1200)
        {
            w.Run(dt, Keys(1.0f), kAhead, dt);
        }
        return guard < 1200;
    };
    {
        World w; // the fall ends at the spawn point
        CHECK(walkOff(w));
        bool respawned = false;
        for (int i = 0; i < 600 && !respawned; ++i)
        {
            w.Run(kDt, Keys(1.0f));
            respawned = w.player.JustRespawned();
        }
        CHECK(respawned);
        CHECK(Near(w.player.Feet().x, 0.0f, 1e-4f) && Near(w.player.Feet().y, kFloor, 1e-4f) &&
              Near(w.player.Feet().z, -3.0f, 1e-4f));
        CHECK(Near(w.player.VerticalSpeed(), 0.0f, 1e-4f) && Near(w.player.WalkSpeedNow(), 0.0f, 1e-6f));
        w.Run(kDt); // and the flag is off one frame later
        CHECK(!w.player.JustRespawned());
        w.Run(1.0f);
        CHECK(w.player.Grounded());
    }
    {
        World w; // the spawn point can be moved
        w.player.SetSpawn({2.0f, kFloor, -4.0f});
        w.player.Respawn();
        CHECK(Near(w.player.Feet().x, 2.0f, 1e-5f) && Near(w.player.Feet().z, -4.0f, 1e-5f));
    }
}

void TestStates()
{
    // the room: the floor, a red cube in the evening (1.6 m), a grey block in the evening (1.3 x 1.4 x 1.3 m), a steep
    // ramp (60 degrees) in the storm night
    Room room;
    room.Box(0.0f, kFloor - 0.1f, kRowZ, 24.0f, 0.2f, 24.0f);
    room.Box(-3.3f, kFloor + 0.8f, kRowZ, 1.6f, 1.6f, 1.6f, kEvening);
    room.Box(1.1f, kFloor + 0.7f, kRowZ, 1.3f, 1.4f, 1.3f, kEvening);
    const float run = 1.0f / std::sqrt(3.0f);
    room.Ramp(-1.0f, 1.0f, 5.0f, kFloor, 5.0f + 3.0f * run, kFloor + 3.0f, kNight);
    room.Build();
    const float cubeTop = kFloor + 1.6f;
    const float blockTop = kFloor + 1.4f;
    const Vec3 east{1.0f, 0.0f, 0.0f};
    {
        World a(&room); // walking east into the red cube: stopped in the evening ...
        a.PlaceFeet({-6.0f, kFloor, kRowZ});
        a.Run(1.0f, Keys(1.0f), east);
        CHECK(a.player.Feet().x < -3.3f - 0.5f);
        World b(&room); // ... free in the storm night
        b.state = 1;
        b.PlaceFeet({-6.0f, kFloor, kRowZ});
        b.Run(1.0f, Keys(1.0f), east);
        CHECK(b.player.Feet().x > -3.3f + 0.3f);
    }
    {
        World w(&room); // standing on top of the red cube (the evening), then the state changes to the storm night: the
                        // cube is gone, the body falls
        w.PlaceFeet({-3.3f, cubeTop + 0.2f, kRowZ});
        w.Run(1.0f);
        CHECK(w.player.Grounded() && Near(w.player.Feet().y, cubeTop, 0.01f));
        w.state = 1;
        w.Run(0.1f);
        CHECK(!w.player.Grounded() && w.player.VerticalSpeed() < -1.0f);
        w.Run(1.5f);
        CHECK(w.player.Grounded() && Near(w.player.Feet().y, kFloor, 0.01f));
    }
    {
        // a steep side is not a place to stand: on a ramp of 60 degrees (the storm night) the body is not grounded and slides off
        World w(&room);
        w.state = 1;
        w.PlaceFeet({0.0f, kFloor + 1.0f, 5.0f + 1.0f * run + 0.05f}); // a little above the middle of the slope
        int groundedFrames = 0;
        float fastest = 0.0f;
        for (int i = 0; i < 12; ++i)
        {
            w.Run(kDt);
            if (w.player.Feet().y > kFloor + 0.05f) // on the slope, not yet at the foot of it
            {
                groundedFrames += w.player.Grounded() ? 1 : 0;
            }
            fastest = w.player.SlideSpeed() > fastest ? w.player.SlideSpeed() : fastest;
        }
        CHECK(groundedFrames == 0);
        CHECK(fastest > 0.5f);
        w.Run(2.0f);
        CHECK(w.player.Grounded() && Near(w.player.Feet().y, kFloor, 0.01f));
        const float restZ = w.player.Feet().z;
        w.Run(0.5f);
        CHECK(w.player.SlideSpeed() < 1e-4f && Near(w.player.Feet().z, restZ, 0.01f));
    }
    {
        World w(&room); // the block is a place to stand as well
        w.PlaceFeet({1.1f, blockTop + 0.3f, kRowZ});
        w.Run(1.0f);
        CHECK(w.player.Grounded() && Near(w.player.Feet().y, blockTop, 0.01f));
    }
}

void TestFeel()
{
    const Player::Settings s{};
    {
        World w; // the run-up: over half the speed within 0.1 s, the rest with the push of the first step (0.31 s)
        w.Run(0.3f);
        w.Run(kDt, Keys(1.0f));
        CHECK(w.player.WalkSpeedNow() > 0.3f && w.player.WalkSpeedNow() < 0.2f * s.walkSpeed);
        w.Run(0.08f, Keys(1.0f));
        CHECK(w.player.WalkSpeedNow() > 0.55f * s.walkSpeed && w.player.WalkSpeedNow() < 0.7f * s.walkSpeed);
        w.Run(0.25f, Keys(1.0f));
        CHECK(Near(w.player.WalkSpeedNow(), s.walkSpeed, 1e-3f));
        const float z = w.player.Feet().z; // the stop: in stopSeconds, over v * T / 2, as BrakeLeft said at its start
        w.Run(kDt);
        const float left = w.player.BrakeLeft() + (w.player.Feet().z - z);
        CHECK(w.player.Braking() && !w.player.TurningBack());
        CHECK(Near(left, s.walkSpeed * s.stopSeconds / 2.0f, 0.02f));
        w.Run(s.stopSeconds - 2.0f * kDt);
        CHECK(w.player.WalkSpeedNow() > 0.0f); // not yet still a frame before the end
        w.Run(2.0f * kDt);
        CHECK(Near(w.player.WalkSpeedNow(), 0.0f, 1e-6f) && !w.player.Braking() && w.player.BrakeLeft() == 0.0f);
        // a step of the body moves after its speed is lowered, so it ends about v h / 2 short of v T / 2 (4 cm here)
        const float braked = w.player.Feet().z - z;
        CHECK(Near(braked, s.walkSpeed * s.stopSeconds / 2.0f, 0.05f) && Near(braked, left, 0.05f));
        std::printf("  stop from %.1f m/s: %.3f m in %.2f s (BrakeLeft said %.3f m)\n", s.walkSpeed, braked,
                    s.stopSeconds, left);
    }
    {
        World w; // turning round on the ground brakes first, stands turnHoldSeconds, then runs back
        w.Run(0.5f, Keys(1.0f));
        w.Run(0.1f, Keys(-1.0f));
        CHECK(w.player.WalkSpeedNow() < s.walkSpeed - 0.5f && w.player.TurningBack());
        w.Run(s.stopSeconds - 0.1f + 0.5f * s.turnHoldSeconds, Keys(-1.0f));
        CHECK(w.player.WalkSpeedNow() == 0.0f); // still between the two
        w.Run(0.5f * s.turnHoldSeconds + 0.35f, Keys(-1.0f));
        CHECK(Near(w.player.WalkSpeedNow(), s.walkSpeed, 1e-3f));
    }
    {
        World w; // a turn aside never stands
        w.Run(0.5f, Keys(1.0f));
        float slowest = s.walkSpeed;
        for (int i = 0; i < 40; ++i)
        {
            w.Run(kDt, Keys(-0.3f, 1.0f));
            slowest = std::fmin(slowest, w.player.WalkSpeedNow());
        }
        CHECK(slowest > 0.5f);
    }
    for (const float step : {1.0f / 30.0f, 1.0f / 60.0f, 1.0f / 240.0f}) // a fall of 3 m takes as long at any frame rate
    {
        World w;
        w.PlaceFeet({0.0f, kFloor + 3.0f, 0.0f});
        float seconds = 0.0f;
        while (!w.player.Grounded() && seconds < 2.0f)
        {
            w.Run(step, {}, kAhead, step);
            seconds += step;
        }
        CHECK(Near(seconds, std::sqrt(2.0f * 3.0f / s.gravity), step + 0.01f));
    }
    {
        // the air steers more slowly than the ground: the same 0.1 s of a key to the side after full speed forward
        // takes the body on the ground further to the side than in the air (a brake is slow on both: stopSeconds)
        Room room;
        TwoFloors(room, 3.0f);
        World air(&room);
        CHECK(RunOff(air, 3.0f, Keys(1.0f)));
        air.Run(0.1f, Keys(0.0f, 1.0f));
        CHECK(!air.player.Grounded());
        World ground;
        ground.Run(0.5f, Keys(1.0f));
        ground.Run(0.1f, Keys(0.0f, 1.0f));
        CHECK(std::fabs(ground.player.Feet().x) > std::fabs(air.player.Feet().x) + 0.05f);
    }
    {
        World w; // a hard landing is reported once, with the falling speed; walking on the floor is not a landing
        w.Run(1.0f, Keys(1.0f));
        float speed = 0.0f;
        CHECK(!w.player.ConsumeImpact(speed));
        w.player.Place({0.0f, 4.0f + s.eyeHeight, 0.0f});
        w.Run(1.5f);
        CHECK(w.player.ConsumeImpact(speed) && speed > 8.0f && speed < 40.0f);
        CHECK(Near(w.player.LastDrop(), 4.0f - kFloor, 0.1f)); // placed at 4 m, over a floor at kFloor
        CHECK(!w.player.ConsumeImpact(speed));
    }
    {
        // a wall takes away the walk into it: walking straight into a still wall leaves no speed into the wall, also
        // with the floor under the body (the feet ball touches both in the same step); at 45 degrees the body slides
        // along the wall
        Room room;
        room.Box(0.0f, kFloor - 0.1f, 0.0f, 20.0f, 0.2f, 20.0f);
        room.Box(2.0f, kFloor + 1.25f, 0.0f, 0.5f, 2.5f, 6.0f); // a wall
        room.Build();
        World w(&room);
        w.PlaceFeet({0.0f, kFloor, 0.0f});
        for (int i = 0; i < 60; ++i)
        {
            w.Run(kDt, Keys(1.0f), {1.0f, 0.0f, 0.0f});
        }
        CHECK(w.player.Feet().x < 2.0f - 0.25f - 0.3f);
        float worst = 0.0f; // in every frame at the wall, not only on average
        for (int i = 0; i < 30; ++i)
        {
            w.Run(kDt, Keys(1.0f), {1.0f, 0.0f, 0.0f});
            worst = w.player.WalkSpeedNow() > worst ? w.player.WalkSpeedNow() : worst;
        }
        CHECK(worst < 0.3f);
        CHECK(Near(w.player.Facing().x, 1.0f, 1e-3f)); // straight into it: she faces it
        World slide(&room);
        slide.PlaceFeet({1.0f, kFloor, 0.0f});
        slide.Run(0.5f, Keys(1.0f), {0.7071f, 0.0f, 0.7071f});
        CHECK(slide.player.Feet().z > 0.8f && slide.player.Feet().x < 2.0f - 0.25f - 0.3f);
        CHECK(Near(slide.player.Facing().z, 1.0f, 1e-3f) && Near(slide.player.WishDirection().z, 0.7071f, 1e-3f)); // she faces along it
    }
}

/// Momentum: what the body keeps in the air and at a landing, and what it tells the figure (LandingSoon).
/// A turn on the run bends the way at turnRate and keeps the pace; a start behind the figure begins slower.
void TestTurnedWays()
{
    const Player::Settings s{};
    {
        World w;
        w.Run(0.6f, Keys(1.0f));
        const float right = 1.57079633f;
        w.Run(0.5f * right / s.turnRate, Keys(0.0f, 1.0f));
        const Vec3 at = w.player.Feet();
        CHECK(Near(w.player.WalkSpeedNow(), s.walkSpeed, 0.01f)); // no cut corner
        w.Run(kDt, Keys(0.0f, 1.0f));
        const float way = std::atan2(w.player.Feet().x - at.x, w.player.Feet().z - at.z);
        CHECK(way > 0.35f * right && way < 0.75f * right);
        w.Run(0.6f * right / s.turnRate, Keys(0.0f, 1.0f));
        const Vec3 then = w.player.Feet();
        w.Run(kDt, Keys(0.0f, 1.0f));
        CHECK(Near(std::atan2(w.player.Feet().x - then.x, w.player.Feet().z - then.z), right, 0.02f));
    }
    {
        World ahead;
        World behind;
        Player::Input keys = Keys(1.0f);
        ahead.Run(0.3f);
        behind.Run(0.3f);
        keys.heading = 0.0f;
        ahead.Run(0.1f, keys);
        keys.heading = 3.14159265f;
        behind.Run(0.1f, keys);
        CHECK(ahead.player.WalkSpeedNow() > 0.55f * s.walkSpeed && behind.player.WalkSpeedNow() < 0.45f * s.walkSpeed);
        behind.Run(0.35f, keys);
        CHECK(Near(behind.player.WalkSpeedNow(), s.walkSpeed, 1e-3f));
    }
}

void TestMomentum()
{
    const Player::Settings s{};
    const float dt = 1.0f / 240.0f;
    Room room;
    TwoFloors(room, 3.0f);
    {
        // a jog keeps its speed all the way through the air (a body that is not asked for more or less)
        World w(&room);
        CHECK(RunOff(w, 3.0f, Keys(1.0f), dt));
        float least = 1.0e9f;
        float most = 0.0f;
        for (int i = 0; i < 60; ++i)
        {
            w.Run(dt, Keys(1.0f), kAhead, dt);
            least = w.player.WalkSpeedNow() < least ? w.player.WalkSpeedNow() : least;
            most = w.player.WalkSpeedNow() > most ? w.player.WalkSpeedNow() : most;
        }
        CHECK(!w.player.Grounded() && least > s.walkSpeed - 0.05f && most < s.walkSpeed + 0.05f);
    }
    {
        // three paces on the ground: the walk (stroll), the jog, and the sprint, which wins over the walk
        World walk;
        Player::Input slow = Keys(1.0f);
        slow.stroll = true;
        walk.Run(0.6f, slow);
        CHECK(walk.player.Grounded() && Near(walk.player.WalkSpeedNow(), s.strollSpeed, 0.01f));
        slow.sprint = true;
        walk.Run(0.6f, slow);
        CHECK(Near(walk.player.WalkSpeedNow(), s.walkSpeed * s.sprintMultiplier, 0.01f));
        World jog;
        jog.Run(0.6f, Keys(1.0f));
        CHECK(Near(jog.player.WalkSpeedNow(), s.walkSpeed, 0.01f));
    }
    {
        // a sprint gives back what is more than the air keeps, in a few hundredths of a second, and keeps the rest
        World w(&room);
        Player::Input run = Keys(1.0f);
        run.sprint = true;
        CHECK(RunOff(w, 3.0f, run, dt));
        CHECK(Near(w.player.WalkSpeedNow(), s.walkSpeed * s.sprintMultiplier, 0.1f));
        w.Run(0.20f, Keys(1.0f), kAhead, dt);
        CHECK(!w.player.Grounded() && Near(w.player.WalkSpeedNow(), s.airSpeedMax, 0.05f));
    }
    {
        // keys let go in the air do not stop the body: after 0.3 s it still goes at four fifths of its speed
        World w(&room);
        CHECK(RunOff(w, 3.0f, Keys(1.0f), dt));
        w.Run(0.3f, Keys(0.0f), kAhead, dt);
        CHECK(!w.player.Grounded() && w.player.WalkSpeedNow() > 0.8f * s.walkSpeed);
    }
    {
        // a landing with the keys held keeps most of the speed (a hard one costs a part of it, a soft one nothing)
        World w(&room);
        CHECK(RunOff(w, 3.0f, Keys(1.0f)));
        Fall(w, Keys(1.0f));
        CHECK(w.player.Grounded() && w.player.WalkSpeedNow() > 0.7f * s.walkSpeed);
        Room low;
        TwoFloors(low, 0.6f);
        World kerb(&low);
        CHECK(RunOff(kerb, 0.6f, Keys(1.0f)));
        Fall(kerb, Keys(1.0f));
        CHECK(kerb.player.WalkSpeedNow() > 0.9f * s.walkSpeed);
    }
    {
        // LandingSoon: 0 on the ground and at the edge, near 1 just before the contact
        World w(&room);
        CHECK(RunOff(w, 3.0f, Keys(1.0f), dt));
        CHECK(w.player.LandingSoon() == 0.0f);
        float soonMax = 0.0f;
        float soonAt03 = 0.0f; // the value when the feet are 0.3 m over the floor: the figure is reaching already
        for (int i = 0; i < 400 && !w.player.Grounded(); ++i)
        {
            w.Run(dt, Keys(1.0f), kAhead, dt);
            soonMax = w.player.LandingSoon() > soonMax ? w.player.LandingSoon() : soonMax;
            soonAt03 = w.player.Feet().y > 0.3f ? w.player.LandingSoon() : soonAt03;
        }
        CHECK(soonMax > 0.9f && soonAt03 > 0.3f);
        w.Run(0.1f);
        CHECK(w.player.Grounded() && w.player.LandingSoon() == 0.0f);
    }
}

/// A fall of 4 m: the body walks slowly for a moment (no sprint) and lands heavily; one of 1.5 m does
/// neither.
void TestLanding()
{
    const Player::Settings s{};
    {
        Room room;
        TwoFloors(room, 1.5f);
        World w(&room);
        CHECK(RunOff(w, 1.5f, Keys(1.0f)));
        Fall(w, Keys(1.0f));
        CHECK(w.player.Grounded() && !w.player.Recovering()); // 1.5 m is not a long fall
        CHECK(Near(w.player.LastDrop(), 1.5f, 0.1f));
        CHECK(w.player.LandWeight() > 0.5f && w.player.LandWeight() < 0.7f); // but the knees bend
        w.Run(0.5f, Keys(1.0f));
        CHECK(Near(w.player.LandWeight(), 0.0f, 1e-6f)); // and it dies away
        CHECK(Near(w.player.WalkSpeedNow(), s.walkSpeed, 1e-3f));
    }
    {
        World w; // a fall of 4 m
        w.Run(0.5f, Keys(1.0f));
        w.player.Place({w.player.Feet().x, 4.0f + s.eyeHeight + kFloor, w.player.Feet().z});
        int guard = 0;
        Player::Input run = Keys(1.0f);
        run.sprint = true;
        do
        {
            w.Run(kDt, run);
        } while (!w.player.Grounded() && guard++ < 600);
        CHECK(w.player.Grounded() && w.player.Recovering());
        CHECK(w.player.LandWeight() > 0.75f);
        w.Run(0.10f, run); // sprint held: a body that recovers walks slowly and does not sprint
        CHECK(w.player.WalkSpeedNow() < 0.6f * s.walkSpeed);
        w.Run(0.8f, run);
        CHECK(!w.player.Recovering());
        CHECK(Near(w.player.WalkSpeedNow(), s.walkSpeed * s.sprintMultiplier, 1e-2f)); // and then it sprints again
    }
    {
        World w; // walking on the floor is not a landing
        w.Run(0.5f, Keys(1.0f));
        CHECK(Near(w.player.LandWeight(), 0.0f, 1e-6f) && !w.player.Recovering());
    }
}

void TestRampsAndSteps()
{
    // a ramp of many pieces, as the town's ground is: no seam between two of them stops the body at any pace
    for (const float pace : {0.6f, 0.75f, 1.0f, 1.36f})
    {
        Room room;
        room.Box(0.0f, kFloor - 0.1f, -5.0f, 10.0f, 0.2f, 10.0f);
        for (int k = 0; k < 24; ++k)
        {
            const float z = 0.5f * static_cast<float>(k);
            const float low = kFloor + 0.61f * z;
            const float high = kFloor + 0.61f * (z + 0.5f);
            room.Quad({-1.0f, low, z}, {1.0f, low, z}, {1.0f, high, z + 0.5f}, {-1.0f, high, z + 0.5f}, kBoth);
        }
        room.Build();
        World up(&room);
        up.PlaceFeet({0.0f, kFloor, -4.0f});
        up.player.SetPace(pace);
        up.Run(0.6f, Keys(1.0f));
        float slowest = 100.0f;
        for (int k = 0; k < 600 && up.player.Feet().z < 11.0f; ++k)
        {
            up.Run(kDt, Keys(1.0f));
            slowest = std::fmin(slowest, up.player.WalkSpeedNow());
        }
        CHECK(up.player.Feet().z >= 11.0f && slowest > 0.95f * pace * Player::Settings{}.walkSpeed);
    }
    // up and down ramps of 15 .. 32 degrees, 8 m long, between two floors
    for (float degrees : {15.0f, 22.0f, 27.0f, 32.0f})
    {
        const float rise = std::tan(degrees * 3.14159265f / 180.0f) * 8.0f;
        Room room;
        room.Box(0.0f, kFloor - 0.1f, -5.0f, 10.0f, 0.2f, 10.0f);
        room.Ramp(-1.0f, 1.0f, 0.0f, kFloor, 8.0f, kFloor + rise);
        room.Box(0.0f, kFloor + rise - 0.1f, 14.0f, 10.0f, 0.2f, 12.0f);
        room.Build();
        World up(&room);
        up.PlaceFeet({0.0f, kFloor, -2.0f});
        float t = 0.0f;
        while (up.player.Feet().z < 9.0f && t < 6.0f)
        {
            up.Run(kDt, Keys(1.0f));
            t += kDt;
        }
        CHECK(up.player.Feet().z >= 9.0f && Near(up.player.Feet().y, kFloor + rise, 0.05f));
        World down(&room);
        down.PlaceFeet({0.0f, kFloor + rise, 10.0f});
        down.Run(0.3f);
        int airFrames = 0;
        float lowestEye = 100.0f;
        bool eyeWentUp = false; // walking down, the eye must only go down (a hop would lift it)
        t = 0.0f;
        while (down.player.Feet().z > -2.0f && t < 6.0f)
        {
            down.Run(kDt, Keys(1.0f), {0.0f, 0.0f, -1.0f});
            t += kDt;
            airFrames += down.player.Grounded() ? 0 : 1;
            eyeWentUp = eyeWentUp || down.player.Eye().y > lowestEye + 1e-3f;
            lowestEye = down.player.Eye().y < lowestEye ? down.player.Eye().y : lowestEye;
        }
        CHECK(down.player.Feet().z <= -2.0f && Near(down.player.Feet().y, kFloor, 0.02f));
        if (degrees <=
            27.0f) // the ramps of the town are at most 27 degrees: down them the body never leaves the ground
        {
            CHECK(airFrames == 0 && !eyeWentUp);
        }
    }
    {
        // a step down of 0.3 m keeps the body on the ground; one of 0.8 m does not (it falls, and lands; a step of
        // 0.5 m is either: it depends on the moment at which the body crosses the edge)
        for (float drop : {0.3f, 0.8f})
        {
            Room room;
            room.Box(0.0f, kFloor - 0.1f, -2.0f, 6.0f, 0.2f, 4.0f);
            room.Box(0.0f, kFloor - drop - 0.1f, 3.0f, 6.0f, 0.2f, 6.0f);
            room.Build();
            World w(&room);
            w.PlaceFeet({0.0f, kFloor, -1.0f});
            w.Run(0.3f);
            int airFrames = 0;
            for (int i = 0; i < 60; ++i)
            {
                w.Run(kDt, Keys(1.0f));
                airFrames += w.player.Grounded() ? 0 : 1;
            }
            CHECK(Near(w.player.Feet().y, kFloor - drop, 0.02f));
            CHECK(drop < Player::kSnapDown ? airFrames == 0 : airFrames > 0);
        }
    }
}

/// True when none of the three balls of the body overlaps a solid of `state` by more than a little.
bool BodyIsClear(const Room& room, const Player& p, int state)
{
    for (int i = 0; i < 3; ++i)
    {
        const Vec3 c = p.Ball(i);
        Vec3 pushed = c;
        if (room.moments.PushOut(pushed, p.GetSettings().radius, state) > 4e-3f)
        {
            return false;
        }
    }
    return true;
}

void TestRandomRun()
{
    unsigned state = 2024u;
    const auto next = [&state]()
    {
        state = state * 1664525u + 1013904223u;
        return static_cast<float>((state >> 8) & 0xFFFFu) / 65535.0f; // 0 .. 1
    };
    Room room; // the floor, a red cube and a block in the evening, a steep ramp and a pillar in the storm night
    room.Box(0.0f, kFloor - 0.1f, kRowZ, 24.0f, 0.2f, 24.0f);
    room.Box(-3.3f, kFloor + 0.8f, kRowZ, 1.6f, 1.6f, 1.6f, kEvening);
    room.Box(1.1f, kFloor + 0.7f, kRowZ, 1.3f, 1.4f, 1.3f, kEvening);
    room.Box(4.0f, kFloor + 1.5f, 6.0f, 0.8f, 3.0f, 0.8f, kNight);
    room.Ramp(-1.0f, 1.0f, 8.0f, kFloor, 9.7f, kFloor + 3.0f, kNight);
    room.Build();
    World w(&room);
    int bad = 0;
    int respawns = 0;
    int unclear = 0;
    Player::Input input;
    Vec3 look = kAhead;
    for (int i = 0; i < 40000; ++i)
    {
        if (i % 45 == 0) // a new wish every 0.75 s
        {
            input.moveForward = std::floor(next() * 3.0f) - 1.0f; // -1, 0, 1
            input.moveRight = std::floor(next() * 3.0f) - 1.0f;
            const float yaw = 6.2831853f * next();
            const float pitch = (next() - 0.5f) * 2.4f;
            look = {std::sin(yaw) * std::cos(pitch), std::sin(pitch), std::cos(yaw) * std::cos(pitch)};
        }
        if (i % 700 == 0)
        {
            w.state = 1 - w.state; // the state changes, often while the body is inside the other state's objects
        }
        const float dt = 1.0f / 200.0f + next() * (1.0f / 20.0f - 1.0f / 200.0f);
        w.player.Update(input, look, w.state, dt);
        const Vec3 f = w.player.Feet();
        if (!(std::isfinite(f.x) && std::isfinite(f.y) && std::isfinite(f.z) &&
              std::isfinite(w.player.VerticalSpeed()) && std::isfinite(w.player.WalkSpeedNow())))
        {
            ++bad;
        }
        if (w.player.JustRespawned())
        {
            ++respawns;
        }
        else if (!BodyIsClear(room, w.player, w.state))
        {
            ++unclear;
        }
        if (f.y < kFloor - 21.0f || f.y > kFloor + 20.0f ||
            w.player.WalkSpeedNow() > w.player.GetSettings().walkSpeed + 1e-3f)
        {
            ++bad;
        }
    }
    CHECK(bad == 0);
    CHECK(unclear == 0);
    if (unclear != 0)
    {
        std::printf("  (%d steps ended with a ball inside a solid)\n", unclear);
    }
    CHECK(respawns > 0 && respawns < 600);
}

void TestBadInput()
{
    const float notANumber = std::numeric_limits<float>::quiet_NaN();
    const float infinity = std::numeric_limits<float>::infinity();
    World w;
    w.Run(0.5f);
    const Vec3 before = w.player.Feet();
    w.player.Update(Keys(1.0f), kAhead, 0, notANumber); // no time, no change
    w.player.Update(Keys(1.0f), kAhead, 0, -1.0f);
    w.player.Update(Keys(1.0f), kAhead, 0, 0.0f);
    CHECK(Near(w.player.Feet().x, before.x, 1e-6f) && Near(w.player.Feet().z, before.z, 1e-6f) &&
          Near(w.player.Feet().y, before.y, 1e-6f));
    w.player.Update(Keys(notANumber, infinity), kAhead, 0,
                    kDt); // bad keys and a bad direction: no walking, no bad numbers
    w.player.Update(Keys(1.0f), {notANumber, 0.0f, 1.0f}, 0, kDt);
    CHECK(std::isfinite(w.player.Feet().x) && std::isfinite(w.player.Feet().y) && std::isfinite(w.player.Feet().z));
    CHECK(Near(w.player.Feet().x, before.x, 1e-3f) && Near(w.player.Feet().z, before.z, 1e-3f));
    World bad; // a number that is no state: nothing is solid, the body falls and comes back at the spawn point
    bad.state = 7;
    bad.Run(3.0f);
    CHECK(std::isfinite(bad.player.Feet().y));
    World stall; // a huge frame (a stall) is cut to 0.1 s: the body stays on the floor and does not tunnel
    stall.Run(0.5f);
    stall.player.Update(Keys(1.0f), kAhead, 0, 5.0f);
    CHECK(Near(stall.player.Feet().y, kFloor, 0.01f) && stall.player.Feet().z < -3.0f + 0.6f);
    World p; // a place that is not a number is ignored
    const Vec3 spot = p.player.Feet();
    p.player.Place({notANumber, 0.0f, 0.0f});
    p.player.SetSpawn({infinity, 0.0f, 0.0f});
    CHECK(Near(p.player.Feet().x, spot.x, 1e-6f) && Near(p.player.Feet().y, spot.y, 1e-6f));
    World s; // nonsense settings are pulled into a range that works, and the body still stands
    Player::Settings nonsense;
    nonsense.radius = notANumber;
    nonsense.eyeHeight = -4.0f;
    nonsense.walkSpeed = 1.0e9f;
    nonsense.gravity = 0.0f;
    nonsense.groundAccel = -5.0f;
    nonsense.stopSeconds = notANumber;
    nonsense.airAccel = infinity;
    nonsense.airSpeedMax = -3.0f;
    s.player.SetSettings(nonsense);
    const Player::Settings fixed = s.player.GetSettings();
    CHECK(std::isfinite(fixed.radius) && fixed.radius >= 0.05f && fixed.radius <= 1.0f);
    CHECK(fixed.eyeHeight >= fixed.radius + 0.1f - 1e-6f && fixed.walkSpeed <= 20.0f && fixed.gravity >= 1.0f);
    CHECK(fixed.groundAccel >= 1.0f && std::isfinite(fixed.stopSeconds) && fixed.airAccel <= 1000.0f &&
          fixed.airSpeedMax >= 1.0f);
    s.player.Respawn();
    s.Run(1.0f);
    CHECK(std::isfinite(s.player.Feet().y));
}

/// How far past the edge of a floor `drop` metres over the next the feet touch down, out of a sprint, started from
/// `lead` metres before the edge (the frame that leaves the edge falls differently each time).
float LandsAt(float drop, float lead)
{
    Room room;
    TwoFloors(room, drop);
    World w(&room);
    w.PlaceFeet({0.0f, drop, -lead});
    Player::Input input = Keys(1.0f);
    input.sprint = true;
    w.Run(0.1f);
    bool left = false;
    for (int frame = 0; frame < 600; ++frame)
    {
        w.Run(kDt, input);
        left = left || !w.player.Grounded();
        if (left && w.player.Grounded())
        {
            return w.player.Feet().z;
        }
    }
    return 0.0f;
}

/// reach.h is the rule by which the maximal body of the route solver runs off an edge (docs/DESIGN.md 3.7 and 11). It
/// must never be less than what the controller does (else a way round a puzzle is not seen), and it must not be far
/// above it (else the proof asks too much of the town).
void TestRunOffReach()
{
    const Player::Settings s{};
    for (const float drop : {0.6f, 1.5f, 3.0f})
    {
        const float rule = dl::reach::RunOffReach(s, -drop);
        float measured = 0.0f;
        for (float lead = 4.0f; lead < 4.12f; lead += 0.01f)
        {
            measured = std::fmax(measured, LandsAt(drop, lead));
        }
        std::printf("  run off an edge of %.2f m: controller %.2f m, rule %.2f m\n", static_cast<double>(drop),
                    static_cast<double>(measured), static_cast<double>(rule));
        CHECK(measured <= rule);
        CHECK(measured >= rule - 0.45f);
    }
    CHECK(dl::reach::RunOffReach(s, 0.1f) == 0.0f); // nothing rises in the air
}

/// Stands on a ramp of `degrees` (along +Z) for `seconds` without keys; returns how far the feet moved on the ground
/// (metres) and whether the body still stands.
float SlopeDrift(float degrees, float seconds, bool& grounded)
{
    Room room;
    room.Box(0.0f, kFloor - 0.1f, kRowZ, 24.0f, 0.2f, 24.0f);
    const float run = 8.0f;
    const float rise = run * std::tan(degrees * 3.14159265f / 180.0f);
    room.Ramp(-2.0f, 2.0f, 0.0f, kFloor, run, kFloor + rise);
    room.Build();
    World w(&room);
    w.PlaceFeet({0.0f, kFloor + 0.5f * rise + 0.05f, 0.5f * run});
    w.Run(0.5f); // settle on the slope
    const Vec3 a = w.player.Feet();
    w.Run(seconds);
    const Vec3 b = w.player.Feet();
    grounded = w.player.Grounded();
    return std::sqrt((b.x - a.x) * (b.x - a.x) + (b.z - a.z) * (b.z - a.z));
}

/// 12. STANDING ON A SLOPE: a body that stands still on a slope it can stand on does not creep down it (the push of
///     the ground is straight up and there is no gravity while it stands): less than 1 cm in 10 s.
void TestStandOnSlope()
{
    for (float degrees : {20.0f, 30.0f, 50.0f})
    {
        bool grounded = false;
        const float drift = SlopeDrift(degrees, 10.0f, grounded);
        std::printf("  standing on %.0f degrees for 10 s: drift %.4f m\n", degrees, drift);
        CHECK(grounded && drift < 0.01f);
    }
}

} // namespace

int main()
{
    TestStanding();
    TestHeldBack();
    TestWalking();
    TestEdge();
    TestStates();
    TestFeel();
    TestRampsAndSteps();
    TestRunOffReach();
    TestTurnedWays();
    TestMomentum();
    TestLanding();
    TestRandomRun();
    TestBadInput();
    TestStandOnSlope();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
