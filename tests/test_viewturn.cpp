// test_viewturn.cpp - tests of the view that turns by itself in play (no window, no GPU): src/scene/ViewTurn.h, docs/DESIGN.md 3.7.
// Why: the picture was cut to its targets, and the player lost the view (a play test of 2026-12-28). A frame that turns faster than view::kMost, or a
// jump as the mouse takes the view over, fails here; a played run reports the same of the whole game (TownSession::WatchTurn).
#include "check.h"
#include "scene/ViewTurn.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>

namespace
{
using dl::Vec3;
using dl::view::Glance;
using dl::view::HeldWay;
constexpr float kStep = 1.0f / 60.0f;
constexpr float kLeast = -0.9f;
constexpr float kMostUp = 0.38f;

/// A view with a glance in it, and the fastest turn seen so far.
struct Eyes
{
    Glance glance;
    Vec3 at{};
    float yaw = 0.0f;
    float pitch = 0.0f;
    float rests = 9.0f;  ///< UNITS: seconds since the mouse moved
    float fastest = 0.0f;
    float sharpest = 0.0f; ///< the greatest change of the speed in one frame
    float speed = 0.0f;

    void Run(float seconds, float dt = kStep)
    {
        for (float t = 0.0f; t < seconds; t += dt)
        {
            const float wasYaw = yaw;
            const float wasPitch = pitch;
            glance.Update(yaw, pitch, at, rests, kLeast, kMostUp, dt);
            const float now = dl::view::Between(wasYaw, wasPitch, yaw, pitch) / dt;
            fastest = std::fmax(fastest, now);
            sharpest = std::fmax(sharpest, std::fabs(now - speed));
            speed = now;
        }
    }
};

Vec3 Off(float yaw, float up = 0.0f)
{
    return {10.0f * std::sin(yaw), up, 10.0f * std::cos(yaw)};
}

float Apart(float a, float b)
{
    return std::fabs(std::remainder(a - b, dl::view::kRound));
}

/// There, held, and back, whatever the angle and the length of a frame: softly at both ends, longer for a longer way, never past the greatest speed.
void TestPace()
{
    for (const float dt : {1.0f / 144.0f, kStep, 1.0f / 30.0f})
    {
        float before = 0.0f;
        for (const float angle : {0.2f, 0.8f, 1.6f, 3.1f})
        {
            Eyes eyes;
            eyes.yaw = 3.0f; // across the seam of the circle
            eyes.glance.Start(Off(3.0f + angle), 2.0f);
            float took = 0.0f;
            while (Apart(eyes.yaw, 3.0f + angle) > 1.0e-3f && took < 9.0f)
            {
                eyes.Run(0.5f * dt, dt);
                took += dt;
            }
            CHECK(took > before && took < 0.7f + 1.1f * angle);
            before = took;
            eyes.Run(1.0f, dt);
            CHECK(Apart(eyes.yaw, 3.0f + angle) < 1.0e-3f && eyes.glance.Looks());
            eyes.Run(7.0f, dt);
            CHECK(!eyes.glance.Active() && Apart(eyes.yaw, 3.0f) < 1.0e-3f && std::fabs(eyes.pitch) < 1.0e-3f);
            CHECK(eyes.fastest < 1.001f * dl::view::kMost && eyes.sharpest < 0.2f * dl::view::kMost);
        }
    }
}

/// The mouse at any moment of it: the view stays where it is to a few degrees, without a jump, and never goes back.
void TestHandBack()
{
    for (const float at : {0.1f, 0.5f, 1.0f, 2.0f, 3.2f, 4.2f})
    {
        Eyes eyes;
        eyes.glance.Start(Off(1.8f), 1.5f);
        eyes.Run(at);
        const float yaw = eyes.yaw;
        const float speed = eyes.speed;
        eyes.glance.LetGo();
        eyes.Run(kStep);
        CHECK(Apart(eyes.yaw, yaw) <= speed * kStep + 1.0e-4f);
        eyes.Run(5.0f);
        CHECK(!eyes.glance.Active() && Apart(eyes.yaw, yaw) < 0.11f && eyes.fastest < 1.001f * dl::view::kMost);
    }
}

/// A key: she walks on, the view goes to the target and stays there. Nothing used: it goes back, after two looks in a row to where the first began.
void TestTouch()
{
    Eyes eyes;
    eyes.glance.Start(Off(1.0f), 1.0f);
    eyes.Run(0.5f);
    eyes.glance.Touch();
    eyes.Run(6.0f);
    CHECK(!eyes.glance.Active() && Apart(eyes.yaw, 1.0f) < 1.0e-3f);

    Eyes two;
    two.glance.Start(Off(1.0f), 2.0f);
    two.Run(2.0f);
    two.glance.Start(Off(-0.5f), 1.0f);
    two.Run(9.0f);
    CHECK(!two.glance.Active() && Apart(two.yaw, 0.0f) < 1.0e-3f && two.fastest < 1.001f * dl::view::kMost && two.sharpest < 0.2f);

    // she runs past what she looks at, a metre and a half away: it is followed no faster
    Eyes past;
    past.glance.Start({1.5f, 0.0f, 4.0f}, 4.0f);
    for (int i = 0; i < 300; ++i)
    {
        past.at.z += 4.5f * kStep;
        past.Run(0.5f * kStep, kStep);
    }
    CHECK(past.fastest < 1.001f * dl::view::kMost);
}

/// Against a hand that turns nothing begins; one that never rests keeps the view.
void TestWaits()
{
    Eyes eyes;
    eyes.rests = 0.0f;
    eyes.glance.Start(Off(1.0f), 1.0f);
    eyes.Run(0.5f);
    CHECK(eyes.yaw == 0.0f && eyes.glance.Active() && !eyes.glance.Looks());
    eyes.rests = 1.0f;
    eyes.Run(1.5f);
    CHECK(eyes.yaw > 0.5f);
    Eyes busy;
    busy.rests = 0.0f;
    busy.glance.Start(Off(1.0f), 1.0f);
    busy.Run(1.2f);
    busy.rests = 1.0f;
    busy.Run(1.0f);
    CHECK(busy.yaw == 0.0f && !busy.glance.Active());
    busy.glance.Start(Off(1.0f, 30.0f), 1.0f, true); // a scene that has stopped her; far over her the view goes up as far as the player's
    busy.Run(2.0f);
    CHECK(std::fabs(busy.pitch - kMostUp) < 1.0e-3f);
}

/// A held key goes on over the ground while the view turns; the hand brings the two together again; let go of, the keys go by the picture.
void TestHeldWay()
{
    HeldWay way;
    float yaw = 0.0f;
    for (int i = 0; i < 60; ++i)
    {
        yaw += 0.02f;
        way.Turned(0.02f, true);
        CHECK(std::fabs(way.Yaw(yaw)) < 1.0e-5f);
    }
    yaw += 0.3f; // away from it: she turns with the hand
    way.ByHand(0.3f);
    CHECK(std::fabs(way.Yaw(yaw) - 0.3f) < 1.0e-5f);
    float last = way.Yaw(yaw);
    for (int i = 0; i < 100; ++i) // back toward it: her way stays until the view has come to it, and never jumps
    {
        yaw -= 0.02f;
        way.ByHand(-0.02f);
        CHECK(std::fabs(way.Yaw(yaw) - last) < 0.0201f);
        last = way.Yaw(yaw);
    }
    CHECK(std::fabs(way.Yaw(yaw) - yaw) < 1.0e-5f);
    way.Turned(0.5f, true);
    way.Turned(0.0f, false);
    CHECK(way.Yaw(1.0f) == 1.0f);
}

} // namespace

int main()
{
    TestPace();
    TestHandBack();
    TestTouch();
    TestWaits();
    TestHeldWay();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
