// test_player.cpp - tests of the walking body (no window, no GPU): src/scene/Player.h on small rooms made here.
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_player.cpp -o test_player
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only player
// Header-only: there is no .cpp to add to the project. What is checked:
//   1. standing: the body rests on the floor (feet at the top of the floor, eye at the eye height) and a fall ends
//      there
//   2. walking: forward, back and sideways at the walking speed (after the short run-up of the acceleration); two keys
//      are not faster; looking up or down does not slow it; the walk direction (WishDirection) is a unit vector, (0, 0)
//      without keys
//   3. jumping: a jump rises exactly the jump height, the landing is reported once, a jump pressed shortly before
//      the landing happens at the landing (jump buffer), a jump shortly after leaving an edge still works (coyote time)
//   4. states: the red cube stops the body in the evening and not in the storm night; standing on top of an object and
//      switching to the state in which it does not exist makes the body fall; the cylinder can be jumped onto
//   5. falling off the floor puts the body back at the spawn point
//   6. FEEL: full speed in about 0.12 s and a stop in stopSeconds (0.24 s, v * T / 2 metres); the jump has ONE height (a tap and a held key
//      are the same), a round arc (the fall is a little faster than the rise, 1.5 m, up in 0.33 s, down in 0.30 s);
//      the air steers more slowly than the ground; a hard landing is reported once (for the camera dip); a wall takes
//      away the walk into it (no stored speed), also when the floor pushes in the same step; the running jump covers
//      2.4 .. 3.0 m (the level design relies on it) and a jump takes 0.55 .. 0.70 s; the air bends the way of the body
//      by less than 1.1 m in a whole jump (it is committed)
//   6b. MOMENTUM: three paces (walk, jog, sprint; sprint wins over walk); a walk jump keeps its speed through the air, a sprint gives back what is more than airSpeedMax at
//      take-off, keys let go in the air do not stop the body, a landing keeps most of the speed; Launch is 1 at the
//      take-off and 0 after 0.14 s, LandingSoon rises before the contact and is 0 in the rise
//   7. RAMPS AND STEPS: up and down ramps of 15 .. 32 degrees at full speed without a stop; walking DOWN a 27 degree
//      ramp the body stays on the ground in every frame (no small hops: the camera does not shake); a step down of 0.3
//      m keeps the body on the ground, one of 0.8 m does not; walking off an edge still falls
//   8. a long random run in the evening and the storm night: never a bad number, never inside a solid
//   9. bad input (NaN, zero or negative time, a huge frame, nonsense settings) changes nothing that matters
//  10. JUMP REACH: the furthest gap that a sprinting body crosses (the jump pressed about the edge, on the level, 1 m
//      up and 1.65 m up) is never more than the rule of tests/reach.h, which the maximal body of tests/test_route.cpp
//      jumps by, and not far less
//  11. LANDING: a fall of more than 2.6 m leaves a recovery (slow, no sprint) and a full jump does not;
//      every landing leaves a LandWeight that dies away (there is no climb)
//  12. STANDING ON A SLOPE: standing still on 20, 30 and 50 degrees for 10 s moves the feet by less than 1 cm
// Returns 1 when a check fails.

#include "check.h"
#include "reach.h"
#include "scene/Player.h"
#include "scene/SceneData.h"
#include "scene/TriMesh.h"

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
/// v^2 / (2 a).
float RunUpLoss()
{
    const Player::Settings s{};
    return s.walkSpeed * s.walkSpeed / (2.0f * s.groundAccel);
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
            input.jumpPressed = false; // a key goes down once
        }
    }

    void PlaceFeet(const Vec3& feet)
    {
        player.Place({feet.x, feet.y + player.GetSettings().eyeHeight, feet.z});
    }
};

Player::Input Keys(float forward, float right = 0.0f, bool jump = false)
{
    Player::Input input;
    input.moveForward = forward;
    input.moveRight = right;
    input.jumpPressed = jump;
    return input;
}

/// The jump key is up. The input has no state of the key after the press (the jump has one height), so this is Keys:
/// the tests that let the key go say so by calling it.
Player::Input Released(float forward = 0.0f)
{
    return Keys(forward);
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

void TestJumping()
{
    for (float h : {0.5f, 1.2f, 2.0f}) // a held jump rises the jump height, measured as the highest point of the feet
    {
        World w;
        Player::Settings s;
        s.jumpHeight = h;
        w.player.SetSettings(s);
        w.Run(0.3f);
        w.Run(0.02f, Keys(0.0f, 0.0f, true));
        float top = kFloor;
        for (int i = 0; i < 240; ++i)
        {
            w.Run(kDt);
            top = w.player.Feet().y > top ? w.player.Feet().y : top;
        }
        CHECK(Near(top - kFloor, h, 0.03f));
        CHECK(w.player.Grounded() && Near(w.player.Feet().y, kFloor, 0.005f)); // and it is back down
    }
    {
        World w; // the landing is reported once, with the peak
        w.Run(0.3f);
        w.Run(kDt, Keys(0.0f, 0.0f, true));
        float peak = -1.0f;
        int landings = 0;
        for (int i = 0; i < 240; ++i)
        {
            w.Run(kDt);
            float p = 0.0f;
            if (w.player.ConsumeLanding(p))
            {
                ++landings;
                peak = p;
            }
        }
        CHECK(landings == 1 && Near(peak, w.player.GetSettings().jumpHeight, 0.03f));
        float none = 0.0f;
        CHECK(!w.player.ConsumeLanding(none));
    }
    {
        World w; // no jump in the air
        w.Run(0.3f);
        w.Run(kDt, Keys(0.0f, 0.0f, true));
        w.Run(0.3f);
        const float vBefore = w.player.VerticalSpeed();
        w.Run(kDt, Keys(0.0f, 0.0f, true)); // pressed in the air, far from the ground: nothing happens now
        CHECK(w.player.VerticalSpeed() <= vBefore + 0.1f);
    }
    {
        World w; // a jump pressed a moment before the landing happens at the landing (jump buffer)
        w.Run(0.3f);
        w.Run(kDt, Keys(0.0f, 0.0f, true));
        int guard = 0;
        const float fine = 1.0f / 240.0f; // a finer clock: the body falls fast and could skip the window
        while (!(w.player.VerticalSpeed() < 0.0f && w.player.Feet().y - kFloor < 0.12f) && guard++ < 2400)
        {
            w.Run(fine, {}, kAhead, fine);
        }
        CHECK(guard < 2400);
        w.Run(fine, Keys(0.0f, 0.0f, true), kAhead, fine); // pressed less than 0.12 m above the floor
        float rising = 0.0f;
        for (int i = 0; i < 12; ++i)
        {
            w.Run(kDt);
            rising = w.player.VerticalSpeed() > rising ? w.player.VerticalSpeed() : rising;
        }
        CHECK(rising > 5.0f);
    }
    {
        World w; // no jump with jump height 0
        Player::Settings s;
        s.jumpHeight = 0.0f;
        w.player.SetSettings(s);
        w.Run(0.3f);
        w.Run(0.5f, Keys(0.0f, 0.0f, true));
        float p = 0.0f;
        CHECK(!w.player.ConsumeLanding(p) && Near(w.player.Feet().y, kFloor, 0.005f));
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
        World w; // coyote time: a jump right after leaving the edge still works
        CHECK(walkOff(w));
        w.Run(dt, Keys(1.0f, 0.0f, true), kAhead, dt);
        CHECK(w.player.VerticalSpeed() > 5.0f);
    }
    {
        World w; // 0.2 s after leaving the edge it does not
        CHECK(walkOff(w));
        w.Run(0.2f, Keys(1.0f), kAhead, dt);
        w.Run(dt, Keys(1.0f, 0.0f, true), kAhead, dt);
        CHECK(w.player.VerticalSpeed() < 1.0f);
    }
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
    {
        World w(&room); // the block can be jumped onto from the floor (the jump height is above its height)
        w.PlaceFeet({1.1f - 1.1f, kFloor, kRowZ});
        w.Run(0.3f);
        w.Run(kDt, Keys(1.0f, 0.0f, true), east);
        w.Run(0.3f, Keys(1.0f),
              east); // forward for a short time only: a longer walk crosses the top and leaves on the other side
        w.Run(0.6f);
        CHECK(w.player.Grounded() && w.player.Feet().y > blockTop - 0.1f);
    }
}

/// The highest point of the feet above the floor in a jump from a stand, and the seconds up and down.
struct Arc
{
    float peak = 0.0f;
    float up = 0.0f;
    float down = 0.0f;
};

Arc JumpArc(bool holdUntilLanding)
{
    World w;
    w.Run(0.3f);
    const float dt = 1.0f / 240.0f;
    w.Run(dt, Keys(0.0f, 0.0f, true), kAhead, dt); // the key goes down (and is held in this step)
    while (w.player.Grounded()) // the knees bend first
    {
        w.Run(dt, holdUntilLanding ? Keys(0.0f) : Released(), kAhead, dt);
    }
    Arc arc;
    bool risen = false;
    for (int i = 0; i < 2400; ++i)
    {
        w.Run(dt, holdUntilLanding ? Keys(0.0f) : Released(), kAhead, dt);
        arc.peak = w.player.Feet().y - kFloor > arc.peak ? w.player.Feet().y - kFloor : arc.peak;
        if (!risen && w.player.VerticalSpeed() <= 0.0f)
        {
            risen = true;
            arc.up = static_cast<float>(i + 1) * dt;
        }
        if (risen && w.player.Grounded())
        {
            arc.down = static_cast<float>(i + 1) * dt - arc.up;
            break;
        }
    }
    return arc;
}

void TestFeel()
{
    const Player::Settings s{};
    {
        World w; // the run-up: not full speed in the first frame (a body with weight), full speed after 0.15 s
        w.Run(0.3f);
        w.Run(kDt, Keys(1.0f));
        CHECK(w.player.WalkSpeedNow() > 0.3f && w.player.WalkSpeedNow() < 0.2f * s.walkSpeed);
        w.Run(0.10f, Keys(1.0f));
        CHECK(w.player.WalkSpeedNow() > 0.75f * s.walkSpeed && w.player.WalkSpeedNow() < s.walkSpeed);
        w.Run(0.05f, Keys(1.0f));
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
        World w; // turning round on the ground brakes first, then runs back (stopSeconds and 0.12 s: weight, not a cursor)
        w.Run(0.5f, Keys(1.0f));
        w.Run(0.1f, Keys(-1.0f));
        CHECK(w.player.WalkSpeedNow() < s.walkSpeed - 0.5f && w.player.TurningBack());
        w.Run(s.stopSeconds + 0.1f, Keys(-1.0f));
        CHECK(Near(w.player.WalkSpeedNow(), s.walkSpeed, 1e-3f));
    }
    {
        const Arc full = JumpArc(true);  // the key held: the jump has one height, and a round arc
        const Arc tap = JumpArc(false);  // the key let go at once: the same
        CHECK(Near(full.peak, s.jumpHeight, 0.03f));
        CHECK(Near(tap.peak, full.peak, 0.01f));
        CHECK(full.up > 0.0f && full.down > 0.0f && full.down < 0.97f * full.up); // the fall is a little faster
        CHECK(full.down > 0.80f * full.up);                                        // .. and not a drop
        CHECK(full.up > 0.30f && full.up < 0.36f);
        CHECK(full.up + full.down > 0.55f && full.up + full.down < 0.70f);
        std::printf("  jump: up %.3f s, down %.3f s, full %.2f m, key let go at once %.2f m\n",
                    static_cast<double>(full.up),
                    static_cast<double>(full.down), static_cast<double>(full.peak), static_cast<double>(tap.peak));
    }
    {
        World w; // letting go of the key in the rise changes nothing (the jump has one height)
        w.Run(0.3f);
        w.Run(kDt, Keys(0.0f, 0.0f, true));
        float top = 0.0f;
        for (int i = 0; i < 144; ++i)
        {
            w.Run(kDt, i < 6 ? Keys(0.0f) : Released());
            top = w.player.Feet().y - kFloor > top ? w.player.Feet().y - kFloor : top;
        }
        CHECK(top > s.jumpHeight - 0.03f && top < s.jumpHeight + 0.03f);
    }
    {
        // the air steers more slowly than the ground: the same 0.1 s of a key to the side after full speed forward
        // takes the body on the ground further to the side than in the air (a brake is slow on both: stopSeconds)
        World air;
        air.Run(0.5f, Keys(1.0f));
        air.Run(kDt, Keys(1.0f, 0.0f, true));
        const float airStart = air.player.Feet().x;
        air.Run(0.1f, Keys(0.0f, 1.0f));
        const float airDrift = std::fabs(air.player.Feet().x - airStart);
        World ground;
        ground.Run(0.5f, Keys(1.0f));
        const float groundStart = ground.player.Feet().x;
        ground.Run(0.1f, Keys(0.0f, 1.0f));
        const float groundDrift = std::fabs(ground.player.Feet().x - groundStart);
        CHECK(groundDrift > airDrift + 0.05f);
    }
    {
        // a jump is committed: a key to the side pressed 0.2 s after take-off, forward still held, bends the way by
        // about a metre by the landing (the ground turns the body at once)
        World w;
        w.Run(0.5f, Keys(1.0f));
        const float x0 = w.player.Feet().x;
        w.Run(kDt, Keys(1.0f, 0.0f, true));
        int guard = 0;
        do
        {
            w.Run(kDt, guard > 12 ? Keys(1.0f, 1.0f) : Keys(1.0f));
        } while (!w.player.Grounded() && guard++ < 200);
        CHECK(guard > 30 && guard < 60);
        const float bent = w.player.Feet().x - x0;
        std::printf("  a jump with a key to the side from 0.2 s bends the way by %.2f m\n", static_cast<double>(bent));
        CHECK(bent > 0.3f && bent < 1.1f);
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
        World slide(&room);
        slide.PlaceFeet({1.0f, kFloor, 0.0f});
        slide.Run(0.5f, Keys(1.0f), {0.7071f, 0.0f, 0.7071f});
        CHECK(slide.player.Feet().z > 0.8f && slide.player.Feet().x < 2.0f - 0.25f - 0.3f);
    }
    {
        // the running jump on the flat floor: the town is built round it
        World w;
        w.PlaceFeet({0.0f, kFloor, -8.0f}); // the floor runs from z = -9 to z = 15
        w.Run(0.5f, Keys(1.0f));
        const float dt = 1.0f / 240.0f;
        const float takeoff = w.player.Feet().z;
        w.Run(dt, Keys(1.0f, 0.0f, true), kAhead, dt);
        int guard = 0;
        do
        {
            w.Run(dt, Keys(1.0f), kAhead, dt);
        } while (!w.player.Grounded() && guard++ < 2400);
        const float distance = w.player.Feet().z - takeoff;
        std::printf("  running jump: %.2f m\n", static_cast<double>(distance));
        CHECK(distance > 2.4f && distance < 3.0f);
    }
}

/// Momentum: what the body keeps in the air and at a landing, and what it tells the figure (Launch, LandingSoon).
void TestMomentum()
{
    const Player::Settings s{};
    const float dt = 1.0f / 240.0f;
    {
        // a walk jump keeps its speed all the way through the air (a body that is not asked for more or less)
        World w;
        w.Run(0.5f, Keys(1.0f));
        w.Run(dt, Keys(1.0f, 0.0f, true), kAhead, dt);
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
        World w;
        Player::Input run = Keys(1.0f);
        run.sprint = true;
        w.Run(0.6f, run);
        CHECK(Near(w.player.WalkSpeedNow(), s.walkSpeed * s.sprintMultiplier, 0.01f));
        w.Run(dt, Keys(1.0f, 0.0f, true), kAhead, dt);
        w.Run(0.20f, Keys(1.0f), kAhead, dt);
        CHECK(!w.player.Grounded() && Near(w.player.WalkSpeedNow(), s.airSpeedMax, 0.05f));
    }
    {
        // keys let go in the air do not stop the body: after 0.3 s it still goes at four fifths of its speed
        World w;
        w.Run(0.5f, Keys(1.0f));
        w.Run(dt, Keys(1.0f, 0.0f, true), kAhead, dt);
        w.Run(0.3f, Keys(0.0f), kAhead, dt);
        CHECK(!w.player.Grounded() && w.player.WalkSpeedNow() > 0.8f * s.walkSpeed);
    }
    {
        // a landing with the keys held keeps most of the speed (a hard one costs a part of it, a soft one nothing)
        World w;
        w.Run(0.5f, Keys(1.0f));
        w.Run(kDt, Keys(1.0f, 0.0f, true));
        int guard = 0;
        while (!w.player.Grounded() && guard++ < 200)
        {
            w.Run(kDt, Keys(1.0f));
        }
        CHECK(w.player.Grounded() && w.player.WalkSpeedNow() > 0.7f * s.walkSpeed);
        World hop; // a hop of 0.3 m: a few hundredths lost at most
        Player::Settings low;
        low.jumpHeight = 0.3f;
        hop.player.SetSettings(low);
        hop.Run(0.5f, Keys(1.0f));
        hop.Run(kDt, Keys(1.0f, 0.0f, true));
        guard = 0;
        while (!hop.player.Grounded() && guard++ < 200)
        {
            hop.Run(kDt, Keys(1.0f));
        }
        CHECK(hop.player.WalkSpeedNow() > 0.94f * s.walkSpeed);
    }
    {
        // Launch: 1 at the take-off, 0 after 0.14 s, 0 when the body walks; LandingSoon: 0 in the rise, 0 at the top,
        // near 1 just before the contact, 0 on the ground
        World w;
        w.Run(0.3f);
        CHECK(w.player.Launch() == 0.0f && w.player.LandingSoon() == 0.0f);
        w.Run(dt, Keys(0.0f, 0.0f, true), kAhead, dt);
        CHECK(w.player.Grounded() && w.player.Launch() == 0.0f); // out of a stand the knees bend first ..
        int steps = 1;
        for (; w.player.Grounded() && steps < 200; ++steps)
        {
            CHECK(w.player.Squatting());
            w.Run(dt, Keys(0.0f), kAhead, dt);
        }
        const float waited = static_cast<float>(steps) * dt;
        CHECK(!w.player.Squatting() && Near(waited, w.player.GetSettings().squatSeconds, 0.02f));
        CHECK(w.player.Launch() > 0.9f);
        World runs; // .. and a body that moves jumps at once
        runs.Run(0.5f, Keys(1.0f));
        runs.Run(dt, Keys(1.0f, 0.0f, true), kAhead, dt);
        CHECK(!runs.player.Grounded() && !runs.player.Squatting());
        w.Run(0.10f, Keys(0.0f), kAhead, dt);
        CHECK(w.player.Launch() > 0.0f && w.player.Launch() < 0.5f && w.player.LandingSoon() == 0.0f);
        w.Run(0.06f, Keys(0.0f), kAhead, dt);
        CHECK(w.player.Launch() == 0.0f);
        float soonAtTop = 1.0f;
        float soonMax = 0.0f;
        float soonAt03 = 0.0f; // the value when the feet are 0.3 m over the floor: the figure is reaching already
        bool seen = false;
        for (int i = 0; i < 400 && !w.player.Grounded(); ++i)
        {
            w.Run(dt, Keys(0.0f), kAhead, dt);
            if (std::fabs(w.player.VerticalSpeed()) < 0.5f)
            {
                soonAtTop = w.player.LandingSoon();
            }
            soonMax = w.player.LandingSoon() > soonMax ? w.player.LandingSoon() : soonMax;
            if (!seen && w.player.VerticalSpeed() < -2.0f && w.player.Feet().y - kFloor < 0.30f)
            {
                soonAt03 = w.player.LandingSoon();
                seen = true;
            }
        }
        CHECK(soonAtTop == 0.0f && soonMax > 0.9f && seen && soonAt03 > 0.3f);
        w.Run(0.1f);
        CHECK(w.player.Grounded() && w.player.LandingSoon() == 0.0f && w.player.Launch() == 0.0f);
    }
}

/// A fall of 4 m: the body walks slowly for a moment (no sprint) and lands heavily; a full jump on the level does
/// neither.
void TestLanding()
{
    const Player::Settings s{};
    {
        World w;
        w.Run(0.5f, Keys(1.0f));
        w.Run(kDt, Keys(1.0f, 0.0f, true));
        int guard = 0;
        do
        {
            w.Run(kDt, Keys(1.0f));
        } while (!w.player.Grounded() && guard++ < 200);
        CHECK(w.player.Grounded() && !w.player.Recovering()); // a full jump of 1.6 m is not a fall
        CHECK(Near(w.player.LastDrop(), s.jumpHeight, 0.1f));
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
        input.jumpPressed = next() < 0.01f;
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
    nonsense.jumpHeight = infinity;
    nonsense.groundAccel = -5.0f;
    nonsense.stopSeconds = notANumber;
    nonsense.airAccel = infinity;
    nonsense.fallGravityScale = 0.0f;
    nonsense.airSpeedMax = -3.0f;
    s.player.SetSettings(nonsense);
    const Player::Settings fixed = s.player.GetSettings();
    CHECK(std::isfinite(fixed.radius) && fixed.radius >= 0.05f && fixed.radius <= 1.0f);
    CHECK(fixed.eyeHeight >= fixed.radius + 0.1f - 1e-6f && fixed.walkSpeed <= 20.0f && fixed.gravity >= 1.0f &&
          fixed.jumpHeight <= 5.0f);
    CHECK(fixed.groundAccel >= 1.0f && std::isfinite(fixed.stopSeconds) && fixed.airAccel <= 1000.0f &&
          fixed.fallGravityScale >= 1.0f && fixed.airSpeedMax >= 1.0f);
    s.player.Respawn();
    s.Run(1.0f);
    CHECK(std::isfinite(s.player.Feet().y));
}

/// One run at a gap: the body runs at the edge of a floor and presses the jump `offset` metres of running after the
/// edge (negative: before it; after it is the coyote time), holding forward, and lands or does not on a floor `rise`
/// over the first, `gap` away.
bool CrossesGap(float gap, float rise, bool sprint, float offset)
{
    Room room;
    room.Box(0.0f, -0.1f, -10.0f, 20.0f, 0.2f, 20.0f);             // the first floor: its top at 0, its edge at z = 0
    // the second floor: its top at rise, its edge at z = gap
    room.Box(0.0f, rise - 0.1f, gap + 10.0f, 20.0f, 0.2f, 20.0f);
    room.Build();
    World w(&room);
    w.PlaceFeet({0.0f, 0.0f, -12.0f});
    Player::Input input = Keys(1.0f);
    input.sprint = sprint;
    bool pressed = false;
    for (int frame = 0; frame < 300; ++frame)
    {
        input.jumpPressed = !pressed && w.player.Feet().z >= offset;
        pressed = pressed || input.jumpPressed;
        w.player.Update(input, kAhead, 0, kDt);
        const Vec3 f = w.player.Feet();
        if (pressed && w.player.Grounded())
        {
            return f.z > gap - 0.35f && std::fabs(f.y - rise) < 0.05f;
        }
        if (f.y < rise - 3.0f)
        {
            return false;
        }
    }
    return false;
}

/// The furthest gap that the real body crosses (from a sprint, the jump pressed at any of several moments about the
/// edge), found from above in steps of 0.05 m.
float FurthestGap(float rise, float from)
{
    for (float gap = from; gap > 1.0f; gap -= 0.05f)
    {
        for (float offset = -0.5f; offset <= 1.2f; offset += 0.1f)
        {
            if (CrossesGap(gap, rise, true, offset))
            {
                return gap;
            }
        }
    }
    return 0.0f;
}

/// reach.h is the rule by which the maximal body of the route solver jumps (docs/DESIGN.md 3.7 and 11). It must never
/// be less than what the controller does (else a way round a puzzle is not seen), and it must not be far above it (else
/// the proof asks too much of the town).
void TestJumpReach()
{
    const Player::Settings s{};
    for (const float rise : {0.0f, 0.8f, 1.4f})
    {
        const float rule = dl::reach::JumpReach(s, rise);
        const float measured = FurthestGap(rise, rule + 0.4f);
        std::printf("  jump reach, floor %+.2f m: controller %.2f m, rule %.2f m\n", static_cast<double>(rise),
                    static_cast<double>(measured), static_cast<double>(rule));
        CHECK(measured <= rule);
        CHECK(measured >= rule - 0.35f);
    }
    // a flight of more than the apex is not a jump
    CHECK(dl::reach::JumpReach(s, s.jumpHeight + 0.1f) == 0.0f);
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
    TestWalking();
    TestJumping();
    TestEdge();
    TestStates();
    TestFeel();
    TestRampsAndSteps();
    TestJumpReach();
    TestMomentum();
    TestLanding();
    TestRandomRun();
    TestBadInput();
    TestStandOnSlope();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
