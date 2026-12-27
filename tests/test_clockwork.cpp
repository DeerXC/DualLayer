// test_clockwork.cpp - the winding of the lighthouse's clockwork and its beam (src/scene/Clockwork.h, docs/DESIGN.md 5.4 beat 2), without a window.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_clockwork.cpp -o test_clockwork
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only clockwork
// What is checked: only a held E that the scene asks for winds; let go, the turn is ended and the weight stays; the crank keeps
// the times of her hands, without a jump; wound, the beam goes round by itself; the handle that is drawn
// keeps to its circle and the weight never sinks; the glows of the beam overlap.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Clockwork.h"
#include "scene/ClockworkParts.h"

#include <cmath>
#include <cstdio>
#include <iterator>
#include <string>
#include <vector>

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

constexpr float kWhole = Clockwork::kIn + Clockwork::kTurns * Clockwork::kTurnSeconds; // of holding, from the bottom to the top

void TestWinding()
{
    Clockwork clock;
    CHECK(Hold(clock, 2.0f, true, false) == 0.0f); // before the scene asks, E is the scene's of before
    CHECK(Hold(clock, 5.0f, false) == 0.0f);
    const float some = Hold(clock, Clockwork::kIn + 1.5f * Clockwork::kTurnSeconds, true);
    CHECK(some > 1.4f / Clockwork::kTurns && some < 1.6f / Clockwork::kTurns && clock.Winding());
    const float stood = Hold(clock, 1.0f, false); // let go within the second turn, it ends that turn
    CHECK(stood == 2.0f / Clockwork::kTurns && !clock.Winding());
    CHECK(Hold(clock, 20.0f, false) == stood);
    CHECK(!clock.Wound() && clock.Beam() == 0.0f);
    Hold(clock, kWhole, true);
    CHECK(clock.Wound() && clock.Share() == 1.0f && !clock.Winding());
}

/// The crank as the clips of her hands need it.
void TestHands()
{
    Clockwork clock;
    CHECK(clock.Crank() == Clockwork::kRest);
    clock.Update(kDt, true, true);
    CHECK(clock.Winding() && clock.Turns() == 0.0f);
    float before = clock.Crank();
    float most = 0.0f;
    float when = kDt;
    for (; when < kWhole + 0.2f; when += kDt)
    {
        clock.Update(kDt, true, when < 1.0f); // let go in the first turn
        if (when < Clockwork::kTaken - kDt)
        {
            CHECK(clock.Crank() == Clockwork::kRest); // it waits for the fist
        }
        if (clock.Winding())
        {
            const float step = std::remainder(clock.Crank() - before, 6.2832f);
            CHECK(step >= 0.0f);
            most = std::max(most, step);
        }
        before = clock.Crank();
    }
    const float even = 6.2832f * kDt / Clockwork::kTurnSeconds;
    CHECK(most < 1.5f * even); // no jump where the clips meet
    CHECK(clock.Turns() == 1.0f && std::fabs(clock.Crank() - Clockwork::kRest) < 0.001f);
}

void TestBeamGoesRound()
{
    Clockwork clock;
    Hold(clock, kWhole + 0.1f, true);
    CHECK(clock.Wound());
    const float before = clock.Beam();
    Hold(clock, Clockwork::kLap, false); // without a hand on it, and with no scene that asks
    CHECK(std::fabs(clock.Beam() - before - 6.2832f) < 0.05f);
}

/// The parts that are drawn (scene/ClockworkParts.h) as this clockwork moves them.
void TestParts()
{
    town::ClockworkParts parts;
    std::string error;
    CHECK(parts.Load("data/clockwork.tsv", error));
    Clockwork clock;
    const Vec3 axle{-5.18f, 59.52f, 14.2f}; // where her clips have the crank (data/motion/player.toml, loop.wind)
    const Vec3 rest = parts.HandleAt(clock.Crank());
    CHECK(rest.y < axle.y + 0.15f && rest.z > axle.z); // before the top, on her left
    float before = parts.WeightAt(clock.Share()).y;
    for (int i = 0; i < 80; ++i) // held and let go again and again: the handle keeps to its circle, the weight never sinks
    {
        Hold(clock, 0.15f, i % 9 != 8);
        const Vec3 hand = parts.HandleAt(clock.Crank());
        CHECK(std::fabs(std::hypot(hand.y - axle.y, hand.z - axle.z) - 0.16f) < 0.001f);
        const float height = parts.WeightAt(clock.Share()).y;
        CHECK(height >= before);
        before = height;
    }
    CHECK(clock.Wound() && std::fabs(before - parts.WeightAt(1.0f).y) < 0.001f);
}

void TestBeam()
{
    static scene::SceneObject glows[town::kBeamGlows + 6];
    const float aside[3] = {200.0f, 60.0f, 0.0f};
    constexpr int room = static_cast<int>(std::size(glows));
    CHECK(town::AddBeam(0.0f, aside, 0.0f, glows, 0, room) == town::kBeamGlows + 2);
    CHECK(town::AddBeam(0.0f, aside, 0.0f, glows, 20, room) == 20);
    // from behind the tower, along the beam, the far end is no brighter than from the side: near the vanishing point it is nearly gone
    static scene::SceneObject along[town::kBeamGlows + 6];
    const float behind[3] = {town::kLanternAt.x, town::kLanternAt.y + 6.0f, town::kLanternAt.z - 26.0f};
    CHECK(town::AddBeam(0.0f, behind, 0.0f, along, 0, room) == town::kBeamGlows + 2);
    CHECK(along[town::kBeamGlows - 12].glow < 0.3f * glows[town::kBeamGlows - 12].glow);
    std::vector<PointLight> lamps;
    const float above[3] = {town::kLanternAt.x, town::kLanternAt.y + 14.0f, town::kLanternAt.z - 34.0f};
    town::BeamLight(0.0f, above, lamps);
    CHECK(lamps.size() == std::size(town::kBeamPools) + 2 && lamps[0].pos[2] > town::kLanternAt.z + 30.0f); // on the side that the beam goes to
    for (std::size_t i = 0; i < std::size(town::kBeamPools); ++i) // each behind its piece of the beam for the eye: on one line with it
    {
        const Vec3 piece = town::BeamAt(0.0f, town::kBeamPools[i].away);
        const float k = (lamps[i].pos[1] - above[1]) / (piece.y - above[1]);
        CHECK(k > 1.0f && std::fabs(above[2] + (piece.z - above[2]) * k - lamps[i].pos[2]) < 0.01f);
    }
    std::vector<PointLight> within;
    const float inRoom[3] = {town::kLanternAt.x - 1.0f, town::kLanternAt.y - 1.0f, town::kLanternAt.z};
    town::BeamLight(0.0f, inRoom, within);
    CHECK(within.size() == 2); // in the lamp room: the marks of the water alone
    // the marks of the water: the lens is as far before the nearer one as that is before the farther (shaders/water.hlsli WaterBeam)
    const PointLight& nearer = lamps[lamps.size() - 2];
    const PointLight& farther = lamps.back();
    CHECK(std::fabs(2.0f * nearer.pos[1] - farther.pos[1] - town::kLanternAt.y) < 0.01f && std::fabs(2.0f * nearer.pos[2] - farther.pos[2] - town::kLanternAt.z) < 0.01f);
    CHECK(nearer.range > 500.0f && farther.range > 500.0f && nearer.pos[1] > farther.pos[1] && farther.pos[1] > 0.0f);
    // it dazzles the eye it goes over, and no other
    const float before[3] = {town::kLanternAt.x, 70.0f, town::kLanternAt.z + 30.0f};
    CHECK(town::BeamDazzle(0.0f, before) > 0.99f && town::BeamDazzle(0.9f, before) < 0.01f && town::BeamDazzle(6.2831853f, before) > 0.99f);
    for (int i = 1; i < town::kBeamGlows; ++i)
    {
        const float apart = std::fabs(glows[i].position[2] - glows[i - 1].position[2]);
        CHECK(apart < 0.5f * glows[i].scale[0]); // each reaches past the middle of the one before: one beam
        CHECK(glows[i].glow >= 0.0f && glows[i].position[1] > 0.0f);
    }
}
} // namespace

int main()
{
    TestWinding();
    TestHands();
    TestBeamGoesRound();
    TestParts();
    TestBeam();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
