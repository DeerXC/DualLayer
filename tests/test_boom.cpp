// test_boom.cpp - the distance of the follow camera when walls come and go, and what is cut away before it (scene/Boom.h,
// docs/DESIGN.md 3.7), without a window.
// What is checked: no jump in or out; never nearer than kLeast; a door passed in a moment does not pump it; a room keeps it shorter; the
// cut reaches the wall and never her; the frame rate changes nothing.
// Returns 1 when a check fails.
#include "check.h"
#include "scene/Boom.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

using dl::follow::Boom;

int main()
{
    constexpr float kFrame = 1.0f / 60.0f;
    // a wall at once right behind her: she is never lost, and the camera never jumps
    Boom boom;
    boom.Reset(3.0f);
    float last = 3.0f;
    float fastest = 0.0f;
    for (int i = 0; i < 60; ++i)
    {
        const float now = boom.Update(0.1f, 3.0f, true, kFrame);
        fastest = std::max(fastest, std::fabs(now - last) / kFrame);
        CHECK(now >= Boom::kLeast - 1.0e-3f && now <= last + 1.0e-4f);
        last = now;
    }
    CHECK(std::fabs(last - Boom::kLeast) < 0.01f && fastest < 12.0f);
    // free again: it waits, then goes out without passing its place
    for (float t = 0.0f; t < Boom::kWait - 2.0f * kFrame; t += kFrame)
    {
        CHECK(std::fabs(boom.Update(3.0f, 3.0f, true, kFrame) - Boom::kLeast) < 0.02f);
    }
    for (int i = 0; i < 120; ++i)
    {
        const float now = boom.Update(3.0f, 3.0f, true, kFrame);
        CHECK(now <= 3.0f + 1.0e-3f && std::fabs(now - last) / kFrame < 12.0f);
        last = now;
    }
    CHECK(std::fabs(last - 3.0f) < 0.01f);
    // a gap between two pillars does not let it out
    boom.Reset(1.5f);
    boom.Update(1.5f, 3.0f, true, kFrame);
    for (int i = 0; i < 6; ++i)
    {
        CHECK(std::fabs(boom.Update(3.0f, 3.0f, true, kFrame) - 1.5f) < 0.02f);
    }
    // a room, and a player who has set the camera nearer than kLeast
    for (int i = 0; i < 120; ++i)
    {
        boom.Update(9.0f, Boom::kRoom, true, kFrame);
    }
    CHECK(std::fabs(boom.Length() - Boom::kRoom) < 0.01f);
    for (int i = 0; i < 120; ++i)
    {
        boom.Update(9.0f, 1.0f, true, kFrame);
    }
    CHECK(std::fabs(boom.Length() - 1.0f) < 0.01f);
    // outside it does not stay behind a wall: there within a sixth of a second, and nearer than kLeast
    boom.Reset(3.0f);
    for (int i = 0; i < 10; ++i)
    {
        boom.Update(0.4f, 3.0f, false, kFrame);
    }
    CHECK(boom.Length() < 0.4f + Boom::kFace && boom.Length() >= 0.4f);
    // the cut: nothing before a free way; up to the wall; never into her
    CHECK(Boom::Cut(2.0f, 2.0f) == 0.0f && Boom::Cut(1.2f, 3.0f) == 0.0f);
    CHECK(std::fabs(Boom::Cut(3.0f, 1.0f) - (2.0f - Boom::kFace + Boom::kThings)) < 1.0e-4f); // with what stands before the wall
    for (float clear = 1.2f; clear > 0.0f; clear -= 0.01f)
    {
        const float step = Boom::Cut(1.2f, clear - 0.01f) - Boom::Cut(1.2f, clear);
        CHECK(step >= 0.0f && step < 0.021f); // no jump where the cut begins or where it reaches the things
    }
    CHECK(std::fabs(Boom::Cut(1.2f, -1.0f) - (1.2f - Boom::kBody)) < 1.0e-4f && Boom::Cut(0.2f, 0.0f) == 0.0f);
    // stepping back toward the camera she is before the point it turns round: less is cut, by as much; walking away changes nothing
    CHECK(std::fabs(Boom::Cut(1.2f, -1.0f, 0.28f) - (0.92f - Boom::kBody)) < 1.0e-4f && Boom::Cut(1.2f, -1.0f, -0.28f) == Boom::Cut(1.2f, -1.0f));
    // her back to a wall outside: from any short way the eye is kFromHead from her head once the view has swung down, and her head stays in the picture
    for (int k = 0; k <= 30; ++k)
    {
        const float length = 0.05f * static_cast<float>(k);
        for (const float down : {0.1f, 0.5f, 0.9f, 1.1f})
        {
            const float back = length * std::cos(down);
            const float high = length * std::sin(down) + Boom::Over(length, down);
            CHECK(length < Boom::kFromHead || Boom::Over(length, down) < 1.0e-3f);
            CHECK(length < 0.05f || std::atan2(high, back) <= down + Boom::kInPicture + 1.0e-3f);
            CHECK(down < 1.1f || std::hypot(back, high) >= Boom::kFromHead - 1.0e-3f);
        }
    }
    // the same at 30 frames a second as at 120
    Boom slow;
    Boom fast;
    slow.Reset(3.0f);
    fast.Reset(3.0f);
    for (int i = 0; i < 6; ++i)
    {
        slow.Update(1.5f, 3.0f, true, 1.0f / 30.0f);
        for (int k = 0; k < 4; ++k)
        {
            fast.Update(1.5f, 3.0f, true, 1.0f / 120.0f);
        }
    }
    CHECK(std::fabs(slow.Length() - fast.Length()) < 0.01f);
    std::printf("boom: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
