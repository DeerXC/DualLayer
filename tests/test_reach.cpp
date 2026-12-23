// test_reach.cpp - tests of the hand that takes the camera from her back (src/render/CameraReach.h; no window, no GPU), on a
// figure built in code: hips, chest, neck, two straight arms along x, and the camera on the back of the chest.
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_reach.cpp src/render/CameraReach.cpp src/render/FootIk.cpp
//       src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_reach
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only reach
// What is checked: a figure without a camera is left alone, and so is one at share 0; the camera does not move before the hand
// has it; from then on the palm keeps its place on it, and it goes from her back to her right side and up; no joint jumps between
// two frames, and the elbow stays out of the body; the forearm keeps its length. The pose is a function of the share alone, so
// the way back needs no test of its own.
// Returns 1 when a check fails.
#include "check.h"
#include "render/CameraReach.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

using dl::Affine;

dl::SkinModel Figure(bool camera)
{
    dl::SkinModel model;
    const auto add = [&model](const char* name, int parent, float x, float y, float z) {
        dl::SkinJoint j;
        j.name = name;
        j.parent = parent;
        j.localBind.m[3][0] = x, j.localBind.m[3][1] = y, j.localBind.m[3][2] = z;
        model.joints.push_back(j);
        return static_cast<int>(model.joints.size()) - 1;
    };
    const int hips = add("hips", -1, 0.0f, 0.9f, 0.0f);
    const int chest = add("chest", hips, 0.0f, 0.25f, 0.0f);
    add("neck", chest, 0.0f, 0.25f, 0.0f);
    for (const float side : {-1.0f, 1.0f})
    {
        const std::string s = side < 0.0f ? "left" : "right";
        const int upper = add((s + "UpperArm").c_str(), chest, side * 0.12f, 0.20f, 0.0f);
        const int lower = add((s + "LowerArm").c_str(), upper, side * 0.24f, 0.0f, 0.0f);
        add((s + "Hand").c_str(), lower, side * 0.22f, 0.0f, 0.0f);
    }
    if (camera)
    {
        const int j = add("camera", chest, 0.05f, 0.03f, -0.10f);
        const float up[3] = {0.0f, 1.0f, 0.0f};
        Affine turned = dl::RotationAxis(up, 3.14159265f); // its lens looks back
        for (int k = 0; k < 3; ++k)
        {
            turned.m[3][k] = model.joints[static_cast<std::size_t>(j)].localBind.m[3][k];
        }
        model.joints[static_cast<std::size_t>(j)].localBind = turned;
    }
    return model;
}

float Distance(const float a[3], const float b[3])
{
    return std::sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]));
}

} // namespace

int main()
{
    const dl::SkinModel bare = Figure(false);
    dl::CameraReach none;
    CHECK(!none.Set(bare));
    std::vector<Affine> still(bare.joints.size());
    CHECK(!none.Apply(bare, still, 0.5f));

    const dl::SkinModel model = Figure(true);
    dl::CameraReach reach;
    CHECK(reach.Set(model));
    std::vector<Affine> rest(model.joints.size()); // the arms hang, a little off the body
    const float ahead[3] = {0.0f, 0.0f, 1.0f};
    rest[static_cast<std::size_t>(dl::FindJoint(model, "rightUpperArm"))] = dl::RotationAxis(ahead, -1.3f);
    rest[static_cast<std::size_t>(dl::FindJoint(model, "leftUpperArm"))] = dl::RotationAxis(ahead, 1.3f);
    std::vector<Affine> turns = rest;
    CHECK(!reach.Apply(model, turns, 0.0f));
    const std::size_t camera = static_cast<std::size_t>(dl::FindJoint(model, "camera"));
    const std::size_t hand = static_cast<std::size_t>(dl::FindJoint(model, "rightHand"));
    const std::size_t lower = static_cast<std::size_t>(dl::FindJoint(model, "rightLowerArm"));
    std::vector<Affine> before = dl::PoseGlobals(model, rest);
    const Affine hung = before[camera];
    float held[3] = {};
    float most = 0.0f;
    float side = 0.0f;
    float elbow = 1.0f;
    constexpr int kFrames = 42; // 0.35 s at 120 frames a second
    for (int f = 1; f <= kFrames; ++f)
    {
        const float share = static_cast<float>(f) / kFrames;
        turns = rest;
        CHECK(reach.Apply(model, turns, share));
        const std::vector<Affine> now = dl::PoseGlobals(model, turns);
        for (std::size_t j = 0; j < now.size(); ++j)
        {
            most = std::max(most, Distance(now[j].m[3], before[j].m[3]));
        }
        CHECK(std::fabs(Distance(now[lower].m[3], now[hand].m[3]) - 0.22f) < 1.0e-3f);
        const float inHand[3] = {0.07f, 0.0f, 0.0f}; // the palm: the arm lies along x at rest
        float palm[3];
        float onCamera[3];
        dl::TransformPoint(now[hand], inHand, palm);
        dl::TransformPoint(dl::Inverse(now[camera]), palm, onCamera);
        if (share <= dl::CameraReach::kHold)
        {
            CHECK(Distance(now[camera].m[3], hung.m[3]) < 0.05f); // only the chest's turn moves it
        }
        else if (held[0] == 0.0f)
        {
            std::copy(onCamera, onCamera + 3, held);
        }
        else
        {
            CHECK(Distance(onCamera, held) < 0.03f); // the arm is long enough for all but a little of the way
        }
        elbow = std::min(elbow, std::hypot(now[lower].m[3][0], now[lower].m[3][2]));
        side = std::max(side, now[camera].m[3][0]);
        before = now;
    }
    CHECK(most < 0.09f);
    CHECK(elbow > 0.15f); // beside the body, not in it
    CHECK(side > 0.12f);                                 // to her right side
    CHECK(before[camera].m[3][1] > hung.m[3][1] + 0.01f); // and up
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
