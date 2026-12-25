// test_clockwork.cpp - the winding of the lighthouse's clockwork and its beam (src/scene/Clockwork.h, docs/DESIGN.md 5.4 beat 2), without a window.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_clockwork.cpp -o test_clockwork
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only clockwork
// What is checked: only a held E that the scene asks for winds; let go, the weight stays; wound, the beam goes round by itself; the
// parts stay between floor and ceiling and clear of each other; the glows of the beam overlap.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Clockwork.h"

#include <cmath>
#include <cstdio>

using namespace dl;
using town::Clockwork;

namespace
{
constexpr float kDt = 1.0f / 60.0f;

float Hold(Clockwork& clock, float seconds, bool held, bool asked = true)
{
    for (float t = 0.0f; t < seconds; t += kDt)
    {
        clock.Update(kDt, asked, held);
    }
    return clock.Share();
}

void TestWinding()
{
    Clockwork clock;
    CHECK(Hold(clock, 2.0f, true, false) == 0.0f); // before the scene asks, E is the scene's of before
    CHECK(Hold(clock, 5.0f, false) == 0.0f);
    const float half = Hold(clock, 3.0f, true);
    CHECK(half > 0.4f && half < 0.5f);
    const float stood = Hold(clock, 1.0f, false); // it runs out within the ease, and the ratchet holds
    CHECK(stood >= half && stood < half + 0.05f);
    CHECK(Hold(clock, 20.0f, false) == stood);
    CHECK(!clock.Wound() && clock.Beam() == 0.0f);
    Hold(clock, 4.0f, true);
    CHECK(clock.Wound() && clock.Share() == 1.0f);
}

void TestBeamGoesRound()
{
    Clockwork clock;
    Hold(clock, 7.0f, true);
    CHECK(clock.Wound());
    const float before = clock.Beam();
    Hold(clock, Clockwork::kLap, false); // without a hand on it, and with no scene that asks
    CHECK(std::fabs(clock.Beam() - before - 6.2832f) < 0.05f);
}

void TestParts()
{
    Clockwork clock;
    scene::SceneObject low[32];
    scene::SceneObject high[32];
    CHECK(town::AddClockwork(clock, low, 0, 32) == town::kClockParts);
    CHECK(town::AddClockwork(clock, low, 0, town::kClockParts - 1) == 0);
    Hold(clock, 7.0f, true);
    town::AddClockwork(clock, high, 0, 32);
    CHECK(std::fabs(high[4].position[1] - low[4].position[1] - town::kWeightUp) < 0.001f);
    for (int i = 0; i < town::kClockParts; ++i)
    {
        CHECK(low[i].position[1] - 0.5f * low[i].scale[1] >= town::kPostAt.y - 0.001f);  // over the floor
        CHECK(high[i].position[1] + 0.5f * high[i].scale[1] < town::kPostAt.y + 2.4f);   // under the ceiling
    }
    for (int i = 0; i < 40; ++i) // the handle goes round its axis, never through the post
    {
        Clockwork part;
        Hold(part, 0.15f * static_cast<float>(i), true);
        town::AddClockwork(part, low, 0, 32);
        const float y = low[3].position[1] - town::kPostAt.y - town::kCrankAt;
        const float z = low[3].position[2] - town::kPostAt.z;
        CHECK(std::fabs(std::hypot(y, z) - town::kCrankArm) < 0.001f);
        CHECK(low[3].position[0] + 0.5f * low[3].scale[0] < low[0].position[0] - 0.5f * low[0].scale[0]);
    }
}

void TestBeam()
{
    scene::SceneObject glows[32];
    CHECK(town::AddBeam(0.0f, glows, 0, 32) == town::kBeamGlows);
    CHECK(town::AddBeam(0.0f, glows, 30, 32) == 30);
    for (int i = 1; i < town::kBeamGlows; ++i)
    {
        const float apart = std::fabs(glows[i].position[2] - glows[i - 1].position[2]);
        CHECK(apart < 0.5f * glows[i].scale[0]); // each reaches past the middle of the one before: one beam
        CHECK(glows[i].glow < glows[i - 1].glow && glows[i].position[1] > 0.0f);
    }
}
} // namespace

int main()
{
    TestWinding();
    TestBeamGoesRound();
    TestParts();
    TestBeam();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
