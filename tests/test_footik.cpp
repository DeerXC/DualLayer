// test_footik.cpp - tests of the foot IK (src/render/FootIk.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_footik.cpp src/render/FootIk.cpp src/render/StepPlan.cpp src/render/SkinClip.cpp
//       src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_footik
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only footik
// What is checked: Inverse undoes a matrix; a matrix turned into a quaternion and back is the same (also past half a
// turn, where the trace is negative); TurnFromTo takes one direction onto another; the two-bone solve keeps both
// bones' lengths, puts the ankle on a reachable target, takes an unreachable one at full reach on the same line, keeps
// the knee on the side it was bent to and bends a straight leg toward the pole. On a pair of legs built in memory
// (hips 1 m up, thigh and shin 0.45 m, the ankles 0.1 m up): flat floor leaves the pose as it was; a step under the
// left foot lifts that ankle by the step and leaves the right; a step down lowers the hips by its depth, sets the left
// ankle on it and bends the right knee forward with the ankle where it was; weight 0 changes nothing; over the swing
// speed a swinging foot is left to the clip while the planted one is lifted; a landing's dip lowers the hips while
// the ankles stay on the floor; coming down from the air the ankles are the clip's as they land; feet that a pose has under the ground are put on it. The lock holds a foot that is low and still in the world, lets go past lockRelease, by
// a fast move of the clip's ankle in the world and before it would pull a bent knee straight, with no jump.
// On a flight: the way to a plan's place and back, the hips of a descent, a stop with the feet two treads apart, a link to another place,
// and times set to 0.
// Returns 1 when a check fails.
#include "check.h"
#include "render/FootIk.h"
#include "render/StepPlan.h"
#include "render/SkinClip.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace
{

using dl::Affine;

constexpr float kPi = 3.14159265f;

bool Near(float a, float b, float tolerance = 1.0e-3f)
{
    return std::fabs(a - b) <= tolerance;
}

bool SameMatrix(const Affine& a, const Affine& b, float tolerance = 1.0e-4f)
{
    for (int r = 0; r < 4; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            if (!Near(a.m[r][c], b.m[r][c], tolerance))
            {
                return false;
            }
        }
    }
    return true;
}

float Distance(const float a[3], const float b[3])
{
    return std::sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]));
}

Affine Move(float x, float y, float z)
{
    Affine a;
    a.m[3][0] = x;
    a.m[3][1] = y;
    a.m[3][2] = z;
    return a;
}

// hips; per side upper leg, lower leg, foot, toes. The left leg is at -X (a VRM 1.0 figure faces +Z, its left at -X).
dl::SkinModel Legs()
{
    dl::SkinModel model;
    const auto add = [&model](const char* name, int parent, float x, float y, float z) {
        dl::SkinJoint j;
        j.name = name;
        j.parent = parent;
        j.localBind = Move(x, y, z);
        model.joints.push_back(j);
    };
    add("hips", -1, 0.0f, 1.0f, 0.0f);
    add("leftUpperLeg", 0, -0.1f, 0.0f, 0.0f);
    add("leftLowerLeg", 1, 0.0f, -0.45f, 0.0f);
    add("leftFoot", 2, 0.0f, -0.45f, 0.0f);
    add("leftToes", 3, 0.0f, -0.05f, 0.12f);
    add("rightUpperLeg", 0, 0.1f, 0.0f, 0.0f);
    add("rightLowerLeg", 5, 0.0f, -0.45f, 0.0f);
    add("rightFoot", 6, 0.0f, -0.45f, 0.0f);
    add("rightToes", 7, 0.0f, -0.05f, 0.12f);
    const std::vector<Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < model.joints.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    return model;
}

constexpr int kHips = 0;
constexpr int kLeftUpper = 1;
constexpr int kLeftLower = 2;
constexpr int kLeftFoot = 3;
constexpr int kRightUpper = 5;
constexpr int kRightLower = 6;
constexpr int kRightFoot = 7;

const float* Place(const std::vector<Affine>& g, int j)
{
    return g[static_cast<std::size_t>(j)].m[3];
}

void CheckLengths(const std::vector<Affine>& g)
{
    CHECK(Near(Distance(Place(g, kLeftUpper), Place(g, kLeftLower)), 0.45f));
    CHECK(Near(Distance(Place(g, kLeftLower), Place(g, kLeftFoot)), 0.45f));
    CHECK(Near(Distance(Place(g, kRightUpper), Place(g, kRightLower)), 0.45f));
    CHECK(Near(Distance(Place(g, kRightLower), Place(g, kRightFoot)), 0.45f));
}

void TestMatrices()
{
    const float axis[3] = {0.48f, 0.6f, 0.64f};
    Affine a = dl::RotationAxis(axis, 0.9f);
    a.m[3][0] = 1.0f;
    a.m[3][1] = -2.0f;
    a.m[3][2] = 0.5f;
    CHECK(SameMatrix(dl::Compose(a, dl::Inverse(a)), Affine{}));
    CHECK(SameMatrix(dl::Compose(dl::Inverse(a), a), Affine{}));
    // to a quaternion and back, round each axis and past half a turn (the trace is then negative)
    const float axes[4][3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}, {0.48f, 0.6f, 0.64f}};
    for (const auto& k : axes)
    {
        for (float angle : {0.3f, 2.0f, 3.0f})
        {
            const Affine r = dl::RotationAxis(k, angle);
            CHECK(SameMatrix(dl::QuatToAffine(dl::AffineToQuat(r)), r));
        }
    }
    // a turn from one direction onto another
    const float from[3] = {0.0f, -1.0f, 0.2f};
    const float to[3] = {0.3f, 0.5f, 0.8f};
    const Affine t = dl::TurnFromTo(from, to);
    float out[3];
    dl::TransformPoint(t, from, out);
    const float fl = std::sqrt(0.0f + 1.0f + 0.04f);
    const float tl = std::sqrt(0.09f + 0.25f + 0.64f);
    for (int k = 0; k < 3; ++k)
    {
        CHECK(Near(out[k] / fl, to[k] / tl));
    }
    const float back[3] = {0.0f, 1.0f, -0.2f};
    dl::TransformPoint(dl::TurnFromTo(from, back), from, out);
    CHECK(Near(out[1], 1.0f) && Near(out[2], -0.2f));
}

void TestTwoBone()
{
    const float hip[3] = {0.0f, 1.0f, 0.0f};
    const float knee[3] = {0.0f, 0.56f, 0.08f}; // a little bent forward, as a clip would
    const float ankle[3] = {0.0f, 0.1f, 0.0f};
    const float pole[3] = {0.0f, 0.0f, 1.0f};
    const float thigh = Distance(hip, knee);
    const float shin = Distance(knee, ankle);
    float k[3];
    float a[3];
    // reachable: the ankle on the target, both bones as long, the knee still forward
    const float target[3] = {0.05f, 0.35f, 0.1f};
    dl::SolveTwoBone(hip, knee, ankle, target, pole, k, a);
    CHECK(Near(Distance(a, target), 0.0f));
    CHECK(Near(Distance(hip, k), thigh));
    CHECK(Near(Distance(k, a), shin));
    CHECK(k[2] > 0.1f);
    // out of reach: full reach on the line from the hip toward the target
    const float far[3] = {0.0f, -1.0f, 0.0f};
    dl::SolveTwoBone(hip, knee, ankle, far, pole, k, a);
    CHECK(Near(Distance(hip, a), thigh + shin, 2.0e-3f));
    CHECK(Near(a[0], 0.0f) && Near(a[2], 0.0f) && a[1] < hip[1]);
    CHECK(Near(Distance(hip, k), thigh) && Near(Distance(k, a), shin));
    // a knee bent back (to -Z) stays bent back
    const float kneeBack[3] = {0.0f, 0.56f, -0.08f};
    dl::SolveTwoBone(hip, kneeBack, ankle, target, pole, k, a);
    CHECK(k[2] < target[2]);
    // a straight leg bends toward the pole
    const float straightKnee[3] = {0.0f, 0.55f, 0.0f};
    const float near[3] = {0.0f, 0.4f, 0.0f};
    dl::SolveTwoBone(hip, straightKnee, ankle, near, pole, k, a);
    CHECK(k[2] > 0.1f);
    CHECK(Near(Distance(a, near), 0.0f));
    // a leg nearly straight with its target a little aside bends the way its knee faces, not out to the side: the
    // plane of hip, knee and target would be across the body here
    const float nearlyStraight[3] = {0.0f, 0.55f, 0.004f};
    const float aside[3] = {0.05f, 0.12f, 0.0f};
    const float faces[3] = {0.0f, 0.0f, 1.0f};
    dl::SolveTwoBone(hip, nearlyStraight, ankle, aside, pole, k, a);
    const float sideways = std::fabs(k[0] - 0.5f * (hip[0] + a[0]));
    dl::SolveTwoBone(hip, nearlyStraight, ankle, aside, pole, k, a, faces);
    CHECK(Near(Distance(a, aside), 0.0f));
    CHECK(k[2] > 0.05f && std::fabs(k[0] - 0.5f * (hip[0] + a[0])) < 0.01f);
    std::printf("  a straight leg reaching aside: the knee %.3f m to the side by its plane, %.3f by its front\n",
                sideways, std::fabs(k[0] - 0.5f * (hip[0] + a[0])));
}

struct Floor
{
    float left = 0.0f;  ///< the floor's height where x < 0
    float right = 0.0f; ///< where x >= 0
};

dl::FloorProbe ProbeOf(const Floor& floor)
{
    return [floor](float x, float, float yTop, float yBottom, float& y) {
        y = x < 0.0f ? floor.left : floor.right;
        return y <= yTop && y >= yBottom;
    };
}

// The legs after Apply with the given floor, pose and settings.
std::vector<Affine> Solve(const dl::SkinModel& model, std::vector<Affine> turns, const Floor& floor, float weight,
                          float speed, float dip, dl::FootIk* keep = nullptr)
{
    dl::FootIk ik;
    dl::FootIk& use = keep != nullptr ? *keep : ik;
    if (keep == nullptr)
    {
        CHECK(use.Set(model, dl::FootIkSettings{}));
    }
    const float feet[3] = {0.0f, 0.0f, 0.0f};
    use.Apply(model, turns, 0.0f, dip, weight, speed, feet, 0.0f, ProbeOf(floor), 1.0f / 60.0f);
    return turns;
}

// The lock: a planted foot stays where it was put down while the body moves under it, lets go past lockRelease and
// goes back to the clip's ankle in lockReturnSeconds; a jump of the body (a respawn) lets go at once.
void TestLock()
{
    const dl::SkinModel model = Legs();
    const dl::FootIkSettings s;
    dl::FootIk ik;
    CHECK(ik.Set(model, s));
    const float dt = 1.0f / 60.0f;
    const auto step = [&](float x)
    {
        std::vector<Affine> turns(model.joints.size());
        const float feet[3] = {x, 0.0f, 0.0f};
        ik.Apply(model, turns, 0.0f, 0.0f, 1.0f, 0.0f, feet, 0.0f, ProbeOf(Floor{}), dt);
        return dl::PoseGlobals(model, turns);
    };
    step(0.0f);
    CHECK(ik.Locked(0) && ik.Locked(1));
    // the body 6 cm on at 0.3 m/s: the clip's ankles move under lockSpeed in the world, so the feet stay there,
    // 6 cm back in the model
    std::vector<Affine> g;
    int i = 0;
    while (++i <= 12)
    {
        g = step(0.005f * static_cast<float>(i));
    }
    CHECK(ik.Locked(0));
    CHECK(Near(Place(g, kLeftFoot)[0], -0.16f) && Near(Place(g, kRightFoot)[0], 0.04f));
    CheckLengths(g);
    while (ik.Locked(0) && i < 40)
    {
        g = step(0.005f * static_cast<float>(i++));
    }
    const float letGo = 0.005f * static_cast<float>(i - 1);
    CHECK(letGo > 0.1f && letGo < 0.11f);                    // past lockRelease: let go, on the way back
    CHECK(Place(g, kLeftFoot)[0] < -0.15f);
    for (int k = 0; k < 20; ++k)
    {
        g = step(letGo); // standing (a step of 0.3 s): back on the clip's ankle, then put down there again
    }
    CHECK(Near(Place(g, kLeftFoot)[0], -0.1f, 2.0e-3f));
    CHECK(ik.Locked(0));
    g = step(5.0f); // a respawn
    CHECK(Near(Place(g, kLeftFoot)[0], -0.1f, 2.0e-3f));
    for (int k = 0; k < 20; ++k)
    {
        step(5.0f); // put down again
    }
    CHECK(ik.Locked(0));
    step(5.06f); // 6 cm in a frame: the clip's ankle runs at 3.6 m/s in the world, so it is not held
    CHECK(!ik.Locked(0) && !ik.Locked(1));
    // a body that moves at a walk from the first frame on a clip that stands still: its feet run in the world, so
    // they are never held (as a low swing of a clip's foot)
    dl::FootIk moving;
    CHECK(moving.Set(model, s));
    bool held = false;
    for (int f = 0; f < 30; ++f)
    {
        std::vector<Affine> turns(model.joints.size());
        const float feet[3] = {0.0f, 0.0f, 1.2f * s.lockSpeed * dt * static_cast<float>(f)};
        moving.Apply(model, turns, 0.0f, 0.0f, 1.0f, 1.0f, feet, 0.0f, ProbeOf(Floor{}), dt);
        held = held || (f > 0 && (moving.Locked(0) || moving.Locked(1)));
    }
    CHECK(!held);
}

// The knee's bend (radians) of the left leg in g: pi less the inner angle at the knee.
float LeftBend(const std::vector<Affine>& g)
{
    const float* a = Place(g, kLeftUpper);
    const float* b = Place(g, kLeftLower);
    const float* c = Place(g, kLeftFoot);
    float u[3];
    float v[3];
    for (int k = 0; k < 3; ++k)
    {
        u[k] = a[k] - b[k];
        v[k] = c[k] - b[k];
    }
    const float d = (u[0] * v[0] + u[1] * v[1] + u[2] * v[2]) / (Distance(a, b) * Distance(c, b));
    return kPi - std::acos(std::clamp(d, -1.0f, 1.0f));
}

// A held foot behind a bent leg, the body moving on: it lets go before it pulls the knee straight, and the knee's
// bend never jumps from a frame to the next, walking (the way back along the ground) or on the spot (a step, lifted).
void TestLockStretch(float speed)
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const float dt = 1.0f / 60.0f;
    // the left thigh 20 degrees back, the knee bent 30: the foot behind the hip (a push-off)
    const auto about = [](float radians)
    {
        return dl::QuatToAffine(dl::Quat{std::sin(radians / 2), 0.0f, 0.0f, std::cos(radians / 2)});
    };
    std::vector<Affine> clip(model.joints.size());
    clip[kLeftUpper] = about(0.349f);
    clip[kLeftLower] = about(-0.524f);
    CHECK(Near(LeftBend(dl::PoseGlobals(model, clip)), 0.524f, 1e-3f));
    std::vector<float> bends;
    float letGoAt = -1.0f;
    for (int f = 0; f < 60; ++f)
    {
        std::vector<Affine> turns = clip;
        const float feet[3] = {0.0f, 0.0f, 0.005f * static_cast<float>(f)};
        ik.Apply(model, turns, 0.0f, 0.0f, 1.0f, speed, feet, 0.0f, ProbeOf(Floor{}), dt);
        bends.push_back(LeftBend(dl::PoseGlobals(model, turns)));
        if (f > 0 && letGoAt < 0.0f && !ik.Locked(0))
        {
            letGoAt = feet[2];
        }
    }
    CHECK(letGoAt > 0.0f && letGoAt < 0.11f); // by the stretch or lockRelease
    // the knee kept about its 10 degrees of bend or more, and no frame kinks the bend's curve: its change from one
    // frame to the next changes by under 3 degrees (the way back's ease is 1.7; a jump back at the release was 8 or
    // more)
    float least = 10.0f;
    float kink = 0.0f;
    for (std::size_t f = 1; f + 1 < bends.size(); ++f)
    {
        least = std::min(least, bends[f]);
        kink = std::max(kink, std::fabs(bends[f + 1] - 2.0f * bends[f] + bends[f - 1]));
    }
    CHECK(least > 0.15f);
    CHECK(kink < 0.05f);
}

// A turn on the spot: under 45 degrees the feet stay; past it one foot steps (lifted at its middle), then the other.
void TestTurnSteps()
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const float dt = 1.0f / 60.0f;
    float lifted = 0.0f;
    bool bothUp = false;
    int steps = 0;
    bool was[2] = {true, true};
    for (int f = 0; f <= 60; ++f)
    {
        const float yaw = 3.14159265f * static_cast<float>(f) / 60.0f; // half a circle in a second
        std::vector<Affine> turns(model.joints.size());
        const float feet[3] = {0.0f, 0.0f, 0.0f};
        ik.Apply(model, turns, 0.0f, 0.0f, 1.0f, 0.0f, feet, yaw, ProbeOf(Floor{}), dt);
        const std::vector<Affine> g = dl::PoseGlobals(model, turns);
        if (f == 12) // 36 degrees: both still held
        {
            CHECK(ik.Locked(0) && ik.Locked(1));
        }
        lifted = std::max({lifted, Place(g, kLeftFoot)[1] - 0.1f, Place(g, kRightFoot)[1] - 0.1f});
        bothUp = bothUp || (!ik.Locked(0) && !ik.Locked(1));
        for (int k = 0; k < 2; ++k)
        {
            steps += was[k] && !ik.Locked(k) ? 1 : 0;
            was[k] = ik.Locked(k);
        }
        CheckLengths(g);
    }
    CHECK(steps >= 3 && steps <= 8);
    CHECK(!bothUp);
    CHECK(lifted > 0.03f && lifted < 0.06f);
}

// a body coming down on flat ground, the IK off in the air: the ground found under it is not in the feet as it lands
void TestComingDown()
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const float dt = 1.0f / 60.0f;
    for (const float up : {0.6f, 0.45f, 0.3f, 0.15f, 0.0f})
    {
        std::vector<Affine> turns(model.joints.size());
        const float feet[3] = {0.0f, up, 0.0f};
        ik.Apply(model, turns, 0.0f, 0.0f, up > 0.0f ? 0.0f : 1.0f, 4.4f, feet, 0.0f, ProbeOf(Floor{}), dt);
        const std::vector<Affine> g = dl::PoseGlobals(model, turns);
        CHECK(Near(Place(g, kLeftFoot)[1], 0.1f) && Near(Place(g, kRightFoot)[1], 0.1f));
        CHECK(Near(Place(g, kHips)[1], 1.0f));
    }
}

// a pose whose feet are under the ground, as half way between a crouch and a stand: they are put on it, the hips stay
void TestSunk()
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const float feet[3] = {0.0f, 0.0f, 0.0f};
    std::vector<Affine> turns(model.joints.size());
    turns[kHips].m[3][1] = -0.10f;
    ik.Apply(model, turns, -0.10f, 0.0f, 1.0f, 0.0f, feet, 0.0f, ProbeOf(Floor{}), 1.0f / 60.0f);
    const std::vector<Affine> g = dl::PoseGlobals(model, turns);
    CHECK(Near(Place(g, kHips)[1], 0.9f));
    CHECK(Place(g, kLeftFoot)[1] > 0.08f && Place(g, kLeftFoot)[1] < 0.101f);
    CHECK(Place(g, kRightFoot)[1] > 0.08f && Place(g, kRightFoot)[1] < 0.101f);
    CHECK(Place(g, kLeftLower)[2] > 0.05f); // the knee gives
    CheckLengths(g);
}

void TestLegs()
{
    const dl::SkinModel model = Legs();
    const std::vector<Affine> rest(model.joints.size());
    // flat floor: as it was
    {
        const std::vector<Affine> g = dl::PoseGlobals(model, Solve(model, rest, Floor{}, 1.0f, 0.0f, 0.0f));
        CHECK(Near(Place(g, kLeftFoot)[1], 0.1f) && Near(Place(g, kRightFoot)[1], 0.1f));
        CHECK(Near(Place(g, kHips)[1], 1.0f));
    }
    // a step 0.2 m up under the left foot: that ankle lifted, the right one and the hips where they were
    {
        const std::vector<Affine> g = dl::PoseGlobals(model, Solve(model, rest, Floor{0.2f, 0.0f}, 1.0f, 0.0f, 0.0f));
        CHECK(Near(Place(g, kLeftFoot)[1], 0.3f));
        CHECK(Near(Place(g, kLeftFoot)[0], -0.1f) && Near(Place(g, kLeftFoot)[2], 0.0f));
        CHECK(Near(Place(g, kRightFoot)[1], 0.1f));
        CHECK(Near(Place(g, kHips)[1], 1.0f));
        CHECK(Place(g, kLeftLower)[2] > 0.05f); // the knee goes forward
        CheckLengths(g);
    }
    // a step 0.2 m down under the left foot: the hips down by it, the left ankle on it, the right knee bent forward
    {
        dl::FootIk ik;
        CHECK(ik.Set(model, dl::FootIkSettings{}));
        const std::vector<Affine> g =
            dl::PoseGlobals(model, Solve(model, rest, Floor{-0.2f, 0.0f}, 1.0f, 0.0f, 0.0f, &ik));
        CHECK(Near(ik.HipsDrop(), -0.2f));
        CHECK(Near(Place(g, kHips)[1], 0.8f));
        CHECK(Near(Place(g, kLeftFoot)[1], -0.1f));
        CHECK(Near(Place(g, kRightFoot)[1], 0.1f));
        CHECK(Place(g, kRightLower)[2] > 0.1f);
        CheckLengths(g);
    }
    // weight 0: nothing moves
    {
        const std::vector<Affine> turns = Solve(model, rest, Floor{0.2f, -0.3f}, 0.0f, 0.0f, 0.0f);
        const std::vector<Affine> a = dl::SkinMatrices(model, turns);
        const std::vector<Affine> b = dl::SkinMatrices(model, rest);
        bool same = true;
        for (std::size_t j = 0; j < a.size(); ++j)
        {
            same = same && SameMatrix(a[j], b[j]);
        }
        CHECK(same);
    }
    // over the swing speed: the left foot swung up in the clip is left as it is; the planted right one is lifted
    {
        std::vector<Affine> swung = rest;
        const float x[3] = {1.0f, 0.0f, 0.0f};
        swung[kLeftUpper] = dl::RotationAxis(x, -kPi / 3.0f); // the thigh forward and up: the ankle 0.45 m up
        const std::vector<Affine> before = dl::PoseGlobals(model, swung);
        CHECK(Place(before, kLeftFoot)[1] > 0.4f);
        const std::vector<Affine> g = dl::PoseGlobals(model, Solve(model, swung, Floor{0.2f, 0.2f}, 1.0f, 6.0f, 0.0f));
        CHECK(Near(Place(g, kLeftFoot)[1], Place(before, kLeftFoot)[1]));
        CHECK(Near(Place(g, kRightFoot)[1], 0.3f));
        // under the swing speed the swinging foot is lifted too
        const std::vector<Affine> slow =
            dl::PoseGlobals(model, Solve(model, swung, Floor{0.2f, 0.2f}, 1.0f, 1.0f, 0.0f));
        CHECK(Near(Place(slow, kLeftFoot)[1], Place(before, kLeftFoot)[1] + 0.2f));
    }
    // a landing's dip: the hips go down, the ankles stay on the floor, the knees bend forward
    {
        const std::vector<Affine> g = dl::PoseGlobals(model, Solve(model, rest, Floor{}, 1.0f, 0.0f, 0.1f));
        CHECK(Near(Place(g, kHips)[1], 0.9f));
        CHECK(Near(Place(g, kLeftFoot)[1], 0.1f) && Near(Place(g, kRightFoot)[1], 0.1f));
        CHECK(Place(g, kLeftLower)[2] > 0.1f && Place(g, kRightLower)[2] > 0.1f);
        CheckLengths(g);
    }
}

} // namespace

// A push-off: the heel rises over the ball of the foot while the body drifts from the clip at 0.18 m/s. The ball stays
// where it was put down, though the ankle moves and is soon higher than a standing one.
void TestBallHeld()
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    constexpr int kLeftToes = 4;
    float ballAt = 0.0f;
    float ankleUp = 0.0f;
    for (int f = 0; f <= 20; ++f)
    {
        std::vector<Affine> turns(model.joints.size());
        const float half = 0.5f * 0.03f * static_cast<float>(f); // to 34 degrees
        turns[kLeftFoot] = dl::QuatToAffine(dl::Quat{std::sin(half), 0.0f, 0.0f, std::cos(half)});
        const std::vector<Affine> clip = dl::PoseGlobals(model, turns);
        const float rise = 0.05f - Place(clip, kLeftToes)[1]; // the ball at its height at rest
        turns[kHips].m[3][1] = rise;
        const float feet[3] = {0.0f, 0.0f, 0.12f + 0.003f * static_cast<float>(f) - Place(clip, kLeftToes)[2]};
        ik.Apply(model, turns, rise, 0.0f, 1.0f, 1.0f, feet, 0.0f, ProbeOf(Floor{}), 1.0f / 60.0f);
        const std::vector<Affine> g = dl::PoseGlobals(model, turns);
        ballAt = feet[2] + Place(g, kLeftToes)[2];
        ankleUp = Place(g, kLeftFoot)[1] - 0.1f;
        CHECK(ik.Locked(0));
        CHECK(Near(ballAt, 0.12f, 2.0e-3f));
    }
    CHECK(ankleUp > 0.05f);
}

// The plan of a stair takes the feet, 0.19 m from where they are held, and lets go of them after `frames`, at the leg's
// weight `weight` (under 1 in the frames after a landing): from where the foot was shown both times, never in a jump.
void TestPlanTaken(int frames, float weight)
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    // the tread begins 0.02 m ahead of the balls of the feet: a whole foot stands 0.15 m further on
    const dl::FloorProbe level = [](float, float, float, float, float& y) { y = 0.0f; return true; };
    const dl::FloorProbe treads = [](float, float z, float, float, float& y) { y = 0.0f; return z >= 0.18f; };
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stride.contact = 0.12f;
    in.stride.across = 0.1f;
    in.stride.duty = 0.9f;
    float before = 0.0f;
    float first = 0.0f;
    float most = 0.0f;
    float farthest = 0.0f;
    for (int f = 0; f < 60; ++f)
    {
        // the feet are held where they stood while the body goes on by 4 cm
        const float body = 0.04f * std::min(static_cast<float>(f) / 19.0f, 1.0f);
        const float at[3] = {0.0f, 0.0f, body};
        in.feet[2] = body;
        in.stair = f >= 20 && f < 20 + frames;
        plan.Update(in, treads, level);
        std::vector<Affine> turns(model.joints.size());
        ik.Apply(model, turns, 0.0f, 0.0f, weight, 1.0f, at, 0.0f, level, 1.0f / 60.0f, 0.0f, &plan);
        const float now = body + Place(dl::PoseGlobals(model, turns), kLeftFoot)[2];
        const float moved = std::fabs(now - before);
        first = f == 20 ? moved : first;
        most = f >= 20 ? std::max(most, moved) : most;
        farthest = std::max(farthest, now);
        before = now;
    }
    CHECK(frames < 30 || farthest > 0.1f); // the plan had it
    CHECK(first < 0.004f);
    CHECK(most < 0.05f); // the quickest frame of the way over to the plan
}

// The plan lets go of a foot in the air at a run, where the leg's own weight is 0: the foot goes back to the clip's in its time.
void TestPlanLeftAtARun()
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const dl::FloorProbe level = [](float, float, float, float, float& y) { y = 0.0f; return true; };
    const dl::FloorProbe treads = [](float, float z, float, float, float& y) { y = 0.0f; return z >= 0.18f; };
    const auto about = [](float radians)
    {
        return dl::QuatToAffine(dl::Quat{std::sin(radians / 2), 0.0f, 0.0f, std::cos(radians / 2)});
    };
    std::vector<Affine> clip(model.joints.size());
    clip[kLeftUpper] = about(-0.8f); // the left foot raised under the hip
    clip[kLeftLower] = about(1.6f);
    const float still = Place(dl::PoseGlobals(model, clip), kLeftFoot)[2];
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stride.contact = 0.12f;
    in.stride.across = 0.1f;
    in.stride.duty = 0.9f;
    const float at[3] = {0.0f, 0.0f, 0.04f}; // a whole foot stands within the search
    in.feet[2] = at[2];
    float before = 0.0f;
    float farthest = 0.0f;
    for (int f = 0; f < 90; ++f)
    {
        in.stair = f < 40;
        plan.Update(in, treads, level);
        std::vector<Affine> turns = clip;
        ik.Apply(model, turns, 0.0f, 0.0f, 1.0f, 4.0f, at, 0.0f, level, 1.0f / 60.0f, 0.0f, &plan);
        const float now = Place(dl::PoseGlobals(model, turns), kLeftFoot)[2];
        CHECK(f < 40 || std::fabs(now - before) < 0.07f); // 0.16 m in the 0.1 s of a way back
        farthest = std::max(farthest, now - still);
        before = now;
    }
    CHECK(farthest > 0.1f); // the plan had it
    CHECK(Near(before, still, 1.0e-3f));
}

constexpr float kRiser = 0.17f;
constexpr float kGoing = 0.32f;
constexpr float kDown = -kRiser / kGoing;

/// A flight down along +Z, its ramp, and the treads level with the ramp at their middles.
bool RampDown(float, float z, float top, float bottom, float& y)
{
    y = kDown * z;
    return y <= top && y >= bottom;
}
bool TreadDown(float, float z, float top, float bottom, float& y)
{
    y = -kRiser * (std::floor(z / kGoing) + 0.5f);
    return y <= top && y >= bottom;
}

/// The turns of a leg whose ankle is `ahead` and `under` its hip.
void SetLeg(std::vector<Affine>& turns, int upper, int lower, float ahead, float under)
{
    const auto about = [](float radians)
    {
        return dl::QuatToAffine(dl::Quat{std::sin(radians / 2), 0.0f, 0.0f, std::cos(radians / 2)});
    };
    const float bend = std::acos(std::min(std::hypot(ahead, under) / 0.9f, 0.999f)); // half the knee's: thigh and shin are 0.45 m
    turns[static_cast<std::size_t>(upper)] = about(-std::atan2(ahead, under) - bend);
    turns[static_cast<std::size_t>(lower)] = about(2.0f * bend);
}

/// A plain gait down that ramp: the hips lowered by `rise`, the feet back along the ramp while they stand, raised while they swing.
std::vector<Affine> GaitDown(const dl::SkinModel& model, const dl::StepPlanInput& in, float rise)
{
    std::vector<Affine> turns(model.joints.size());
    turns[kHips] = Move(0.0f, rise, 0.0f);
    for (int k = 0; k < 2; ++k)
    {
        const float phase = in.cycle + 0.5f * static_cast<float>(k);
        const float p = phase - std::floor(phase);
        const dl::Stride& st = in.stride;
        const float u = std::max((p - st.duty) / (1.0f - st.duty), 0.0f);
        const float end = st.contact - st.duty * st.keyed;
        const float ball = p < st.duty ? st.contact - p * st.keyed : end + (st.contact - end) * u * u * (3.0f - 2.0f * u);
        const float ankle = 0.1f + st.grade * ball + 0.2f * std::sin(kPi * u);
        SetLeg(turns, k == 0 ? kLeftUpper : kRightUpper, k == 0 ? kLeftLower : kRightLower, ball - 0.12f, 1.0f + rise - ankle);
    }
    return turns;
}

/// She goes down a flight and turns on it: the hips never drop by a tread at once, and a foot the plan gave up is on its own tread
/// 0.1 s later, by the lower of its heel and its toes. `goings`: how long the stride is; one longer than the flight has treads for is given up now and then, and the
/// hips go up again a little quicker then. Returns how often such a foot was looked at.
int TestHipsDown(float goings, float side, float shift)
{
    int checked = 0;
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stair = true;
    in.stride.loop = in.stride.keyed = goings * kGoing;
    in.stride.contact = 0.25f;
    in.stride.across = 0.1f;
    in.stride.duty = 0.4f;
    const float metres = 2.8f / 60.0f;
    const float rise = -0.1f;
    float phase = shift;
    float before = 0.0f;
    int alone[2] = {0, 0}; // frames since the plan gave the foot up
    for (int f = 0; f < 80; ++f)
    {
        in.yaw = side * 0.15f * std::clamp(static_cast<float>(f) - 40.0f, 0.0f, 6.0f);
        in.way[0] = metres * std::sin(in.yaw);
        in.way[1] = metres * std::cos(in.yaw);
        in.stride.grade = kDown * std::cos(in.yaw);
        in.feet[0] += in.way[0];
        in.feet[2] += in.way[1];
        RampDown(0.0f, in.feet[2], 99.0f, -99.0f, in.feet[1]);
        phase += metres / in.stride.loop;
        in.cycle = phase - std::floor(phase);
        plan.Update(in, TreadDown, RampDown);
        std::vector<Affine> turns = GaitDown(model, in, rise);
        ik.Apply(model, turns, rise, 0.0f, 1.0f, 2.8f, in.feet, in.yaw, TreadDown, 1.0f / 60.0f, in.stride.grade, &plan);
        const std::vector<Affine> g = dl::PoseGlobals(model, turns);
        const float hips = Place(g, kHips)[1];
        CHECK(f < 20 || std::fabs(hips - before) < (goings > 4.5f ? 0.045f : 0.03f)); // over the body, which goes down the ramp evenly
        before = hips;
        for (int k = 0; k < 2; ++k)
        {
            const float p = in.cycle + 0.5f * static_cast<float>(k) - std::floor(in.cycle + 0.5f * static_cast<float>(k));
            float over = 99.0f; // the lowest of heel and toes over its own floor
            const int foot = k == 0 ? kLeftFoot : kRightFoot;
            for (const int j : {foot, foot + 1})
            {
                const float z = in.feet[2] + Place(g, j)[2] * std::cos(in.yaw) - Place(g, j)[0] * std::sin(in.yaw);
                float y = 0.0f;
                TreadDown(0.0f, z, 99.0f, -99.0f, y);
                over = std::min(over, in.feet[1] + Place(g, j)[1] - (j == foot ? 0.1f : 0.05f) - y);
            }
            alone[k] = p < in.stride.duty && !plan.Of(k).planned ? alone[k] + 1 : 0;
            if (f > 20 && alone[k] >= 6)
            {
                ++checked;
CHECK(over > -0.13f && over < 0.1f); // under a riser either way: it is on its own tread, not on the next
            }
        }
    }
    return checked;
}

/// She comes to rest on a flight, heading `yaw`, with the left foot `spread` metres before the right one, as a key let go at any phase of
/// a stride leaves her: 0.6 s later the feet are on one tread or on neighbours, and flat. Returns 1 when the clip's own places are further
/// apart than that. `out`: radians the feet are turned out, each to its own side.
int TestRest(float yaw, float spread, float shift, float out)
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    std::vector<Affine> clip(model.joints.size());
    clip[kHips] = Move(0.0f, -0.1f, 0.0f);
    float at[3] = {0.0f, 0.0f, 3.0f + shift};
    float under[2] = {}; // the treads where the clip has the feet when she has stopped
    for (int k = 0; k < 2; ++k)
    {
        const float ahead = k == 0 ? 0.5f * spread : -0.5f * spread;
        const int upper = k == 0 ? kLeftUpper : kRightUpper;
        SetLeg(clip, upper, k == 0 ? kLeftLower : kRightLower, ahead, 0.8f);
        const float turn = std::atan2(ahead, 0.8f) - std::acos(std::hypot(ahead, 0.8f) / 0.9f); // the sole level
        const float aside = k == 0 ? -out : out;
        clip[static_cast<std::size_t>(upper) + 2] = dl::Compose(dl::QuatToAffine(dl::Quat{0.0f, std::sin(aside / 2), 0.0f, std::cos(aside / 2)}),
                                                                dl::QuatToAffine(dl::Quat{std::sin(turn / 2), 0.0f, 0.0f, std::cos(turn / 2)}));
        const float x = k == 0 ? -0.1f : 0.1f;
        TreadDown(0.0f, at[2] + (0.12f + 1.0f / 3.0f) * std::cos(yaw) + ahead * std::cos(yaw) - x * std::sin(yaw), 99.0f, -99.0f, under[k]);
    }
    float apart = 0.0f;
    float before[2] = {};
    std::vector<Affine> shown;
    for (int f = 0; f < 56; ++f)
    {
        const float speed = f < 20 ? 1.0f : 0.0f;
        at[0] += speed / 60.0f * std::sin(yaw);
        at[2] += f < 20 ? speed / 60.0f * std::cos(yaw) : 0.0f;
        RampDown(0.0f, at[2], 99.0f, -99.0f, at[1]);
        std::vector<Affine> turns = clip;
        ik.Apply(model, turns, -0.1f, 0.0f, 1.0f, speed, at, yaw, TreadDown, 1.0f / 60.0f);
        const std::vector<Affine> g = dl::PoseGlobals(model, turns);
        for (int k = 0; k < 2; ++k)
        {
            const float ankle = Place(g, k == 0 ? kLeftFoot : kRightFoot)[1];
            CHECK(f <= 20 || std::fabs(ankle - before[k]) < 0.06f); // a step of 0.3 s, no jump
            before[k] = ankle;
        }
        shown = g;
        apart = std::fabs(before[0] - before[1]);
    }
    CHECK(apart < kRiser + 0.02f);
    for (int k = 0; k < 2; ++k) // and each on the stone where it is shown
    {
        float floor = -99.0f;
        const int foot = k == 0 ? kLeftFoot : kRightFoot;
        for (const int j : {foot, foot + 1})
        {
            float y = 0.0f;
            TreadDown(0.0f, at[2] + Place(shown, j)[2] * std::cos(yaw) - Place(shown, j)[0] * std::sin(yaw), 99.0f, -99.0f, y);
            floor = std::max(floor, y);
        }
        CHECK(std::fabs(at[1] + before[k] - 0.1f - floor) < 0.03f);
    }
    return std::fabs(under[0] - under[1]) > 1.5f * kRiser ? 1 : 0;
}

/// She stops on a crate, at `x`, `z` from its middle, with a foot beside it: both feet come over it.
void TestRestOnACrate(float x, float z)
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const auto on = [](float px, float pz) { return std::fabs(px) < 0.25f && std::fabs(pz) < 0.3f; };
    const dl::FloorProbe crate = [&on](float px, float pz, float, float, float& y) { y = 0.0f; return on(px, pz); };
    const float at[3] = {x, 0.0f, z};
    std::vector<Affine> g;
    for (int f = 0; f < 40; ++f)
    {
        std::vector<Affine> turns(model.joints.size());
        ik.Apply(model, turns, 0.0f, 0.0f, 1.0f, 0.0f, at, 0.0f, crate, 1.0f / 60.0f);
        g = dl::PoseGlobals(model, turns);
    }
    for (const int toes : {kLeftFoot + 1, kRightFoot + 1})
    {
        CHECK(on(x + Place(g, toes)[0], z + Place(g, toes)[2]));
    }
}

/// She stands at (x, z) on level ground with the left foot, turned out by `out`, over a hole. `beside`: the floor `metres` to the left of
/// her middle, false over the hole. The foot takes one step to that floor and stays there.
void TestRestBeside(float x, float z, float out, bool (*beside)(float metres, float& y))
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const dl::FloorProbe floor = [&](float px, float, float, float, float& y)
    {
        y = 0.0f;
        return px - x > -0.02f || beside(x - px, y);
    };
    const float at[3] = {x, 0.0f, z};
    std::vector<Affine> clip(model.joints.size());
    clip[kHips] = Move(0.0f, -0.1f, 0.0f);
    SetLeg(clip, kLeftUpper, kLeftLower, 0.0f, 0.8f);
    SetLeg(clip, kRightUpper, kRightLower, 0.0f, 0.8f);
    const float level = -std::acos(0.8f / 0.9f);
    const Affine sole = dl::QuatToAffine(dl::Quat{std::sin(level / 2), 0.0f, 0.0f, std::cos(level / 2)});
    clip[kLeftFoot] = dl::Compose(dl::QuatToAffine(dl::Quat{0.0f, -std::sin(out / 2), 0.0f, std::cos(out / 2)}), sole);
    clip[kRightFoot] = sole;
    float before[3] = {};
    for (int f = 0; f < 60; ++f)
    {
        std::vector<Affine> turns = clip;
        ik.Apply(model, turns, -0.1f, 0.0f, 1.0f, 0.0f, at, 0.0f, floor, 1.0f / 60.0f);
        const std::vector<Affine> g = dl::PoseGlobals(model, turns);
        const float* now = Place(g, kLeftFoot + 1);
        CHECK(f < 40 || Distance(now, before) < 1.0e-3f);
        std::copy(now, now + 3, before);
    }
    CHECK(ik.Locked(0)); // the step has come to its end
    float y = 0.0f;
    CHECK(beside(-before[0], y));
}

/// She stands with a foot over a hole and no floor beside it to rest at: she looks for one once, and again when she has turned or gone on.
void TestNoRest()
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    int probes = 0;
    const dl::FloorProbe floor = [&probes](float x, float, float, float, float& y) { ++probes; y = 0.0f; return x > -0.02f; };
    float at[3] = {};
    float yaw = 0.0f;
    for (int f = 0; f < 90; ++f)
    {
        yaw = f < 30 ? 0.0f : 0.2f;
        at[2] = f < 60 ? 0.0f : 0.1f;
        probes = 0;
        std::vector<Affine> turns(model.joints.size());
        ik.Apply(model, turns, 0.0f, 0.0f, 1.0f, 0.0f, at, yaw, floor, 1.0f / 60.0f);
        CHECK(f % 30 == 0 ? probes > 50 : probes < 20);
    }
}

/// A way back or a step set to take no time (ik_lock_return_seconds, ik_step_seconds): the foot is there at once, and every place is a number
/// as a plan ends and as she comes to rest with a foot over a lower floor.
void TestNoTime(float back, float step)
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    dl::FootIkSettings settings;
    settings.lockReturnSeconds = back;
    settings.stepSeconds = step;
    CHECK(ik.Set(model, settings));
    const dl::FloorProbe floor = [](float x, float, float, float, float& y) { y = x < -0.05f && x > -0.2f ? -0.4f : 0.0f; return true; };
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stride.contact = 0.12f;
    in.stride.across = 0.1f;
    in.stride.duty = 0.9f;
    const float at[3] = {};
    for (int f = 0; f < 60; ++f)
    {
        in.stair = f < 10;
        plan.Update(in, floor, floor);
        std::vector<Affine> turns(model.joints.size());
        ik.Apply(model, turns, 0.0f, 0.0f, 1.0f, f < 20 ? 4.0f : 0.0f, at, 0.0f, floor, 1.0f / 60.0f, 0.0f, &plan);
        const std::vector<Affine> g = dl::PoseGlobals(model, turns);
        CHECK(std::isfinite(ik.HipsDrop()) && std::isfinite(ik.Lift(0)) && std::isfinite(ik.Lift(1)));
        CHECK(std::isfinite(Place(g, kLeftFoot)[1]) && std::isfinite(Place(g, kRightFoot)[1]));
    }
    CHECK(Near(ik.Lift(0), 0.0f, 0.02f)); // at rest beside the hole
}

/// She stands and is put somewhere else, `metres` off and `up` higher (a link, a respawn), where the ground is as flat: the feet are the
/// clip's there from the first frame on. Looked for under the old held places, no floor was in reach and both feet stepped aside.
void TestPutElsewhere(float metres, float up)
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const dl::FloorProbe grounds = [metres, up](float x, float, float top, float bottom, float& y)
    {
        y = x < 0.5f * metres ? 0.0f : up;
        return y <= top && y >= bottom;
    };
    const std::vector<Affine> clip(model.joints.size());
    const std::vector<Affine> rest = dl::PoseGlobals(model, clip);
    for (int f = 0; f < 90; ++f)
    {
        const float at[3] = {f < 30 ? 0.0f : metres, f < 30 ? 0.0f : up, 0.0f};
        std::vector<Affine> turns = clip;
        ik.Apply(model, turns, 0.0f, 0.0f, 1.0f, 0.0f, at, 0.0f, grounds, 1.0f / 60.0f);
        const std::vector<Affine> g = dl::PoseGlobals(model, turns);
        CHECK(f != 29 || (ik.Locked(0) && ik.Locked(1)));
        for (const int foot : {kLeftFoot, kRightFoot})
        {
            CHECK(Distance(Place(g, foot), Place(rest, foot)) < 1.0e-3f);
        }
    }
}

// She lands on a stair: the legs have a tenth of their weight and the hips dip as the plan takes the feet. The dip is no way that a foot
// was moved by: over the weight, it put the ankles 0.57 m off their floor.
void TestPlanTakenInALanding()
{
    const dl::SkinModel model = Legs();
    dl::FootIk ik;
    CHECK(ik.Set(model, dl::FootIkSettings{}));
    const dl::FloorProbe level = [](float, float, float, float, float& y) { y = 0.0f; return true; };
    dl::StepPlan plan;
    dl::StepPlanInput in;
    in.stride.contact = 0.12f;
    in.stride.across = 0.1f;
    in.stride.duty = 0.9f;
    const float at[3] = {};
    for (int f = 0; f < 12; ++f)
    {
        in.stair = f >= 3;
        plan.Update(in, level, level);
        std::vector<Affine> turns(model.joints.size());
        const float weight = f < 4 ? 0.1f : 1.0f;
        ik.Apply(model, turns, 0.0f, 0.1f, weight, 1.0f, at, 0.0f, level, 1.0f / 60.0f, 0.0f, &plan);
        CHECK(f < 4 || Near(Place(dl::PoseGlobals(model, turns), kLeftFoot)[1], 0.1f, 0.01f));
    }
}

int main()
{
    TestMatrices();
    TestPlanTakenInALanding();
    int checked = 0;
    for (int i = 0; i < 20; ++i)
    {
        for (const float goings : {4.0f, 4.5f, 5.0f, 5.6f})
        {
            checked += TestHipsDown(goings, 1.0f, 0.05f * static_cast<float>(i));
            checked += TestHipsDown(goings, -1.0f, 0.05f * static_cast<float>(i));
        }
    }
    CHECK(checked > 60); // the strides of 5 and more goings have such feet
    int wide = 0;
    for (int i = 0; i < 8 * 8 * 8; ++i)
    {
        const float spread = -0.6f + 1.2f * static_cast<float>(i / 64) / 7.0f;
        for (const float out : {0.0f, 0.35f, 0.7f})
        {
            wide += TestRest(kPi * 0.25f * static_cast<float>(i % 8), spread, 0.04f * static_cast<float>(i / 8 % 8), out);
        }
    }
    CHECK(wide > 60);
    TestRestOnACrate(0.0f, 0.0f);
    TestRestOnACrate(0.18f, 0.0f);
    TestRestOnACrate(-0.18f, 0.0f);
    for (int i = 0; i < 20; ++i) // the nearest floor as far off as one is looked for
    {
        const float x = 0.37f * static_cast<float>(i);
        TestRestBeside(x, 1.7f * x, 0.0f, [](float metres, float& y) { y = 0.0f; return metres > 0.67f; });
    }
    // a tread 0.1 m up with the next one, 0.17 m higher, on its near side: the heel of a foot turned out hangs over that one
    TestRestBeside(0.0f, 0.0f, 0.6f, [](float metres, float& y) { y = metres > 0.3f ? 0.1f : 0.27f; return metres > 0.2f; });
    TestNoRest();
    TestNoTime(0.1f, 0.3f);
    TestNoTime(0.0f, 0.3f);
    TestNoTime(0.1f, 0.0f);
    TestNoTime(0.0f, 0.0f);
    TestPutElsewhere(10.0f, 3.0f);
    TestPutElsewhere(10.0f, -3.0f);
    TestPutElsewhere(1.0f, 1.0f);
    TestPlanLeftAtARun();
    TestPlanTaken(2, 1.0f);
    TestPlanTaken(4, 1.0f);
    TestPlanTaken(30, 1.0f);
    TestPlanTaken(30, 0.5f);
    TestTwoBone();
    TestLegs();
    TestComingDown();
    TestSunk();
    TestLock();
    TestLockStretch(1.0f);
    TestLockStretch(0.3f);
    TestTurnSteps();
    TestBallHeld();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
