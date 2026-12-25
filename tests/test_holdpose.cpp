// test_holdpose.cpp - tests of the arms round what is carried (src/render/HoldPose.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_holdpose.cpp src/render/HoldPose.cpp src/render/SkinClip.cpp
//       src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_holdpose
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only holdpose
// What is checked: holding nothing leaves the pose; a keg takes both arms to the fingers in the set time and no leg; a line takes one arm
// and passes to the other; from one thing to the next an arm goes by its own clip; a missing clip leaves the pose.
// Returns 1 when a check fails.
#include "check.h"
#include "render/HoldPose.h"

#include <cmath>
#include <cstdio>
#include <string>

namespace
{

using dl::ClipPose;
using dl::Holds;

const float kAhead[3] = {0.0f, 0.0f, 1.0f};
const char* const kNames[] = {"hips", "leftUpperArm", "leftIndexProximal", "leftUpperLeg", "rightUpperArm", "rightHand"};

/// A clip of one frame with every joint turned by `angle` radians.
dl::SkinClip Clip(float angle)
{
    dl::SkinClip clip;
    clip.frames = 1;
    clip.rise = clip.side = {0.0f};
    for (int j = 0; j < 6; ++j)
    {
        clip.joints.push_back(j);
        clip.turns.push_back(dl::AffineToQuat(dl::RotationAxis(kAhead, angle)));
    }
    return clip;
}

float Angle(const ClipPose& p, int joint)
{
    const dl::Quat& q = p.turns[static_cast<std::size_t>(joint)];
    return 2.0f * std::atan2(q.z, q.w);
}

/// The pose at rest after `seconds` more of holding.
ClipPose After(dl::HoldPose& hold, Holds holds, const dl::LineHands& line, float seconds)
{
    ClipPose p;
    for (int f = 0; f < static_cast<int>(std::lround(seconds * 100.0f)); ++f)
    {
        p.turns.assign(6, dl::Quat{});
        hold.Apply(p, holds, line, 0.01f);
    }
    return p;
}

bool Near(float a, float b)
{
    return std::fabs(a - b) < 0.01f;
}

} // namespace

int main()
{
    dl::SkinModel model;
    for (const char* name : kNames)
    {
        dl::SkinJoint j;
        j.name = name;
        model.joints.push_back(j);
    }
    const dl::SkinClip keg = Clip(1.0f);
    const dl::SkinClip left = Clip(0.5f);
    const dl::SkinClip right = Clip(-0.5f);
    dl::HoldPose hold;
    hold.Set(model, &keg, &left, &right);

    const dl::LineHands inLeft{{true, false}, {true, false}};
    const dl::LineHands inRight{{false, true}, {false, true}};
    const dl::LineHands inBoth{{true, true}, {true, false}};
    const dl::LineHands trailing{{false, false}, {true, false}};
    ClipPose p = After(hold, Holds::None, {}, 0.5f);
    CHECK(Near(Angle(p, 1), 0.0f) && Near(Angle(p, 4), 0.0f));

    p = After(hold, Holds::Keg, {}, 0.12f);
    CHECK(Angle(p, 1) > 0.3f && Angle(p, 1) < 0.7f); // on the way
    p = After(hold, Holds::Keg, {}, 0.2f);
    CHECK(Near(Angle(p, 1), 1.0f) && Near(Angle(p, 2), 1.0f) && Near(Angle(p, 4), 1.0f) && Near(Angle(p, 5), 1.0f));
    CHECK(Near(Angle(p, 0), 0.0f) && Near(Angle(p, 3), 0.0f)); // hips and legs are the gait's

    p = After(hold, Holds::Rope, inRight, 0.24f);
    CHECK(Angle(p, 4) >= 0.0f && Angle(p, 4) < 0.1f); // the keg is let go of first
    p = After(hold, Holds::Rope, inRight, 0.4f);
    CHECK(Near(Angle(p, 4), -0.5f) && Near(Angle(p, 1), 0.0f));
    p = After(hold, Holds::Rope, inBoth, 0.4f);
    CHECK(Near(Angle(p, 4), -0.5f) && Near(Angle(p, 1), 0.5f)); // passed with both hands up
    p = After(hold, Holds::Rope, inLeft, 0.4f);
    CHECK(Near(Angle(p, 4), 0.0f) && Near(Angle(p, 1), 0.5f));
    p = After(hold, Holds::Rope, trailing, 0.4f);
    CHECK(Near(Angle(p, 1), 0.0f) && Near(Angle(p, 2), 0.5f)); // the arm hangs, the fist stays closed
    p = After(hold, Holds::None, {}, 0.4f);
    CHECK(Near(Angle(p, 1), 0.0f));

    hold.Set(model, nullptr, &left, &right);
    p = After(hold, Holds::Keg, {}, 0.4f);
    CHECK(Near(Angle(p, 1), 0.0f) && Near(Angle(p, 4), 0.0f));

    const dl::SkinClip lamp = Clip(0.7f); // a lamp takes the right arm, the left one swings on
    hold.Set(model, nullptr, nullptr, nullptr, &lamp);
    p = After(hold, Holds::Lamp, {}, 0.4f);
    CHECK(Near(Angle(p, 1), 0.0f) && Near(Angle(p, 4), 0.7f) && Near(Angle(p, 5), 0.7f));
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
