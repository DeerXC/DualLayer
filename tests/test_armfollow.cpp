// test_armfollow.cpp - tests of the arms that follow the body a little late (src/render/ArmFollow.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_armfollow.cpp src/render/ArmFollow.cpp src/render/SkinClip.cpp
//       src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_armfollow
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only armfollow
// What is checked, on two arms built in memory: a pose that stays is left as it is; behind a forearm that turns evenly the shown
// one is the set time late; a turn that stops is passed a little and then met; the hand trails the swing of the upper arm though
// its own turn never changes; a time of 0 shows the pose; 30 and 120 frames a second end alike; a long frame does not blow up; a bent
// arm that moves for a minute keeps its size; a model without arms is left alone.
// Returns 1 when a check fails.
#include "check.h"
#include "render/ArmFollow.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>

namespace
{

using dl::ClipPose;
using dl::Quat;

const float kAhead[3] = {0.0f, 0.0f, 1.0f};

dl::SkinModel Figure()
{
    dl::SkinModel model;
    const auto add = [&model](const std::string& name, int parent, float x) {
        dl::SkinJoint j;
        j.name = name;
        j.parent = parent;
        j.localBind = dl::RotationAxis(kAhead, 0.2f); // a rest turn of its own, as a rig may have
        j.localBind.m[3][0] = x;
        model.joints.push_back(j);
        return static_cast<int>(model.joints.size()) - 1;
    };
    const int chest = add("chest", -1, 0.0f);
    for (const float side : {-1.0f, 1.0f})
    {
        const std::string s = side < 0.0f ? "left" : "right";
        add(s + "Hand", add(s + "LowerArm", add(s + "UpperArm", chest, 0.1f * side), 0.24f * side), 0.22f * side);
    }
    return model;
}

ClipPose Pose(const dl::SkinModel& model, const char* joint, float angle)
{
    ClipPose p;
    p.turns.resize(model.joints.size());
    p.turns[static_cast<std::size_t>(dl::FindJoint(model, joint))] = dl::AffineToQuat(dl::RotationAxis(kAhead, angle));
    return p;
}

/// UNITS: radians round the axis ahead.
float Angle(const dl::SkinModel& model, const ClipPose& p, const char* joint)
{
    const Quat q = p.turns[static_cast<std::size_t>(dl::FindJoint(model, joint))];
    return 2.0f * std::atan2(q.z, q.w);
}

bool Near(float a, float b, float e)
{
    return std::fabs(a - b) <= e;
}

} // namespace

int main()
{
    const dl::SkinModel model = Figure();
    dl::ArmFollow follow;
    CHECK(!follow.Set(dl::SkinModel{}, {}));
    ClipPose none;
    follow.Apply(dl::SkinModel{}, none, 0.016f);
    CHECK(follow.Set(model, {0.04f, 0.06f}));
    for (int f = 0; f < 5; ++f)
    {
        ClipPose p = Pose(model, "leftLowerArm", 0.7f);
        follow.Apply(model, p, 1.0f / 60.0f);
        CHECK(Near(Angle(model, p, "leftLowerArm"), 0.7f, 1.0e-4f) && Near(Angle(model, p, "leftHand"), 0.0f, 1.0e-3f));
    }

    // 3 rad/s, evenly: 0.04 s late is 0.12 rad behind; then it stops at 1.5
    for (const int rate : {30, 60, 120})
    {
        follow.Set(model, {0.04f, 0.06f});
        const float dt = 1.0f / static_cast<float>(rate);
        float most = 0.0f;
        for (int f = 0; f <= rate; ++f)
        {
            const float t = static_cast<float>(f) * dt;
            ClipPose p = Pose(model, "rightLowerArm", 3.0f * std::min(t, 0.5f));
            follow.Apply(model, p, dt);
            const float shown = Angle(model, p, "rightLowerArm");
            if (Near(t, 0.4f, 0.5f * dt))
            {
                CHECK(Near(3.0f * t - shown, 0.12f, 0.02f));
            }
            most = std::max(most, shown);
            if (f == rate)
            {
                CHECK(Near(shown, 1.5f, 0.005f));
            }
        }
        CHECK(most > 1.505f && most < 1.56f);
    }

    // the upper arm swings, the hand's own turn stays 0: the hand is behind the arm, and not further than allowed
    follow.Set(model, {0.0f, 0.06f});
    float trail = 0.0f;
    for (int f = 0; f <= 30; ++f)
    {
        ClipPose p = Pose(model, "leftUpperArm", 0.05f * static_cast<float>(f));
        follow.Apply(model, p, 1.0f / 60.0f);
        CHECK(Near(Angle(model, p, "leftUpperArm"), 0.05f * static_cast<float>(f), 1.0e-4f)); // a time of 0: the pose
        trail = Angle(model, p, "leftHand");
    }
    CHECK(Near(trail, -0.18f, 0.03f));
    ClipPose jump = Pose(model, "leftUpperArm", 1.4f + 3.0f);
    follow.Apply(model, jump, 1.0f / 60.0f);
    CHECK(std::fabs(Angle(model, jump, "leftHand")) <= dl::ArmFollow::kFar + 1.0e-3f);
    ClipPose late = Pose(model, "leftUpperArm", 0.3f);
    follow.Apply(model, late, 2.0f);
    CHECK(Near(Angle(model, late, "leftUpperArm"), 0.3f, 1.0e-4f) && Near(Angle(model, late, "leftHand"), 0.0f, 1.0e-3f));
    // a bent arm that moves for a minute keeps its size
    follow.Set(model, {0.03f, 0.05f});
    float longest = 0.0f;
    float shortest = 2.0f;
    for (int f = 0; f < 3600; ++f)
    {
        ClipPose p = Pose(model, "leftLowerArm", 1.9f + 0.4f * std::sin(0.1f * static_cast<float>(f)));
        follow.Apply(model, p, 1.0f / 60.0f);
        const Quat q = p.turns[static_cast<std::size_t>(dl::FindJoint(model, "leftLowerArm"))];
        const float length = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w);
        longest = std::max(longest, length);
        shortest = std::min(shortest, length);
    }
    CHECK(longest < 1.0001f && shortest > 0.9999f);
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
