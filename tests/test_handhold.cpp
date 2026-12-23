// test_handhold.cpp - tests of the hands on a ledge (src/render/HandHold.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_handhold.cpp src/render/HandHold.cpp src/render/FootIk.cpp
//       src/render/SkinClip.cpp src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_handhold
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only handhold
// What is checked, on two arms built in memory (shoulders 1.2 m up, upper arm and forearm 0.25 m): the edge is found for
// each hand, also of a wall met at an angle and one a hand's breadth off the body's; at full weight both wrists are on
// the edge whatever the heading, and stay there in the world while the body rises; the bones keep their lengths; the
// fingers point over the edge with the palm down; the fingers lie on the top; the elbows point out; at weight 0 nothing moves, half way is between;
// a hold out of reach stretches the arm toward it.
// Returns 1 when a check fails.
#include "check.h"
#include "render/HandHold.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Affine;

bool Near(float a, float b, float tolerance = 1.0e-3f)
{
    return std::fabs(a - b) <= tolerance;
}

float Distance(const float a[3], const float b[3])
{
    return std::sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]));
}

/// Hips, then an arm to each side in a T-pose; the joints' axes are the model's.
dl::SkinModel Arms()
{
    dl::SkinModel model;
    const auto add = [&model](const char* name, int parent, float x, float y)
    {
        dl::SkinJoint joint;
        joint.name = name;
        joint.parent = parent;
        joint.localBind.m[3][0] = x;
        joint.localBind.m[3][1] = y;
        model.joints.push_back(joint);
        return static_cast<int>(model.joints.size()) - 1;
    };
    const int hips = add("hips", -1, 0.0f, 0.9f);
    for (const float side : {-1.0f, 1.0f})
    {
        const bool left = side < 0.0f;
        const int upper = add(left ? "leftUpperArm" : "rightUpperArm", hips, 0.12f * side, 0.3f);
        const int lower = add(left ? "leftLowerArm" : "rightLowerArm", upper, 0.25f * side, 0.0f);
        int bone = add(left ? "leftHand" : "rightHand", lower, 0.25f * side, 0.0f);
        bone = add(left ? "leftIndexProximal" : "rightIndexProximal", bone, 0.075f * side, 0.0f);
        bone = add(left ? "leftIndexIntermediate" : "rightIndexIntermediate", bone, 0.035f * side, 0.0f);
        add(left ? "leftIndexDistal" : "rightIndexDistal", bone, 0.022f * side, 0.0f);
    }
    return model;
}

/// Where joint `j` of the pose is in the world.
void World(const dl::SkinModel& model, const std::vector<Affine>& turns, int j, const float feet[3], float yaw, float out[3])
{
    const float* p = dl::PoseGlobals(model, turns)[static_cast<std::size_t>(j)].m[3];
    out[0] = feet[0] + std::cos(yaw) * p[0] + std::sin(yaw) * p[2];
    out[1] = feet[1] + p[1];
    out[2] = feet[2] - std::sin(yaw) * p[0] + std::cos(yaw) * p[2];
}

/// A wall 1.3 m high whose face is z = 5 + slope x.
dl::FloorProbe Wall(float slope)
{
    return [slope](float x, float z, float yTop, float yBottom, float& y)
    {
        y = 1.3f;
        return z >= 5.0f + slope * x && y <= yTop && y >= yBottom;
    };
}

} // namespace

int main()
{
    const dl::SkinModel model = Arms();
    dl::HandHold hands;
    CHECK(!dl::HandHold{}.Set(dl::SkinModel{}));
    CHECK(hands.Set(model));

    const float edge[3] = {0.0f, 1.3f, 5.05f}; // the body's own look was 5 cm off
    hands.Grab(edge, 0.0f, 1.0f, Wall(0.3f));
    for (const int k : {0, 1})
    {
        const float* at = hands.Place(k);
        CHECK(Near(at[0], k == 0 ? -0.24f : 0.24f));
        CHECK(at[2] >= 5.0f + 0.3f * at[0] && at[2] < 5.005f + 0.3f * at[0]); // the edge itself
        CHECK(Near(at[1], 1.3f));
    }
    hands.Grab(edge, 0.0f, 1.0f, nullptr); // nothing known of the floor: straight across
    CHECK(hands.Place(0)[2] == hands.Place(1)[2] && Near(hands.Place(0)[2], 5.05f));

    // hanging, the wrist is before the wall and under the edge; pressing, over it; between them it never cuts the corner
    CHECK(dl::HandHold::Rolled(-0.3f) == 0.0f && dl::HandHold::Rolled(0.5f) == 1.0f);
    for (int i = 0; i <= 20; ++i)
    {
        float ahead = 0.0f;
        float above = 0.0f;
        dl::HandHold::Wrist(0.05f * static_cast<float>(i), ahead, above);
        CHECK(ahead < 0.0f || above > 0.02f);
    }

    CHECK(dl::HandHold::Reach(0.4f, 0.5f) == 1.0f && dl::HandHold::Reach(0.7f, 0.5f) == 0.0f); // the arm straight, then past it

    hands.Grab(edge, 0.0f, 1.0f, Wall(0.0f));
    const std::vector<Affine> rest(model.joints.size());
    for (const float up : {0.0f, 0.2f, 0.4f}) // the body rises past its hands
    {
        for (const float yaw : {0.0f, 0.4f})
        {
            const float feet[3] = {0.0f, up, 4.7f};
            std::vector<Affine> turns = rest;
            hands.Apply(model, turns, 1.0f, 1.0f, feet, yaw);
            const std::vector<Affine> g = dl::PoseGlobals(model, turns);
            for (const int k : {0, 1})
            {
                const int upper = 1 + 6 * k;
                float wrist[3];
                World(model, turns, upper + 2, feet, yaw, wrist);
                float ahead = 0.0f;
                float above = 0.0f;
                const float rolled = dl::HandHold::Rolled(1.2f + up - 1.3f); // the shoulders are 1.2 m over the feet
                dl::HandHold::Wrist(rolled, ahead, above);
                const float held[3] = {hands.Place(k)[0], hands.Place(k)[1] + above, hands.Place(k)[2] + ahead};
                CHECK(Distance(wrist, held) < 1.0e-3f);
                const float* shoulder = g[static_cast<std::size_t>(upper)].m[3];
                const float* elbow = g[static_cast<std::size_t>(upper + 1)].m[3];
                const Affine& hand = g[static_cast<std::size_t>(upper + 2)];
                CHECK(Near(Distance(shoulder, elbow), 0.25f) && Near(Distance(elbow, hand.m[3]), 0.25f));
                const float side = k == 0 ? -1.0f : 1.0f;
                CHECK(side * elbow[0] > side * 0.5f * (shoulder[0] + hand.m[3][0])); // the elbow out
                // the fingers (out to the side at rest) over the edge, which is ahead in the world, tipped up as it hangs; the
                // palm turned to what it holds
                const float tip = side * hand.m[0][1];
                CHECK(rolled < 1.0f ? tip > 0.0f : Near(tip, 0.0f));
                const float flat = std::sqrt(1.0f - tip * tip);
                CHECK(Near(side * hand.m[0][0], -std::sin(yaw) * flat) && Near(side * hand.m[0][2], std::cos(yaw) * flat));
                CHECK(Near(hand.m[1][1], flat));
                // hanging, the last bone of a finger is on the top past the edge and points a little down; pressing, all level
                const Affine& last = g[static_cast<std::size_t>(upper + 5)];
                float end[3];
                World(model, turns, upper + 5, feet, yaw, end);
                CHECK(end[2] > hands.Place(k)[2] + 0.02f && end[1] > 1.3f && end[1] < (rolled > 0.0f && rolled < 1.0f ? 1.38f : 1.34f));
                CHECK(side * last.m[0][1] < 0.0f && side * last.m[0][1] > -0.6f);
            }
        }
    }

    const float feet[3] = {0.0f, 0.0f, 4.7f};
    std::vector<Affine> none = rest;
    hands.Apply(model, none, 0.0f, 0.0f, feet, 0.0f);
    CHECK(Near(dl::PoseGlobals(model, none)[3].m[3][0], -0.62f));
    std::vector<Affine> one = rest;
    hands.Apply(model, one, 0.5f, 0.0f, feet, 0.0f);
    float half[3];
    World(model, one, 3, feet, 0.0f, half);
    CHECK(Near(half[0], 0.5f * (-0.62f + hands.Place(0)[0]), 0.01f)); // the left half way, the right as it was
    CHECK(Near(dl::PoseGlobals(model, one)[9].m[3][0], 0.62f));

    // half way to the edge with the clip's arm through the wall: the wrist is kept before it
    for (const float weight : {0.2f, 0.5f, 0.8f})
    {
        const float close[3] = {0.0f, 0.0f, 4.95f};
        std::vector<Affine> ahead = rest;
        const float upward[3] = {0.0f, 1.0f, 0.0f};
        ahead[1] = dl::RotationAxis(upward, 1.5707963f); // the left arm straight ahead, 0.5 m on: into the stone
        CHECK(dl::PoseGlobals(model, ahead)[3].m[3][2] > 0.4f);
        hands.Apply(model, ahead, weight, 0.0f, close, 0.0f);
        float wrist[3];
        World(model, ahead, 3, close, 0.0f, wrist);
        CHECK(wrist[1] > 1.3f || wrist[2] < 5.0f);
    }

    const float far[3] = {0.0f, -1.0f, 4.7f}; // the edge 2.3 m over the feet: the arm straight toward it
    std::vector<Affine> stretched = rest;
    hands.Apply(model, stretched, 1.0f, 1.0f, far, 0.0f);
    const std::vector<Affine> g = dl::PoseGlobals(model, stretched);
    CHECK(Near(Distance(g[1].m[3], g[3].m[3]), 0.5f, 5.0e-3f) && g[3].m[3][1] > 1.6f);

    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed != 0 ? 1 : 0;
}
