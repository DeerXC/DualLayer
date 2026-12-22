// test_attention.cpp - tests of the head's look and the life of a still body (src/render/Attention.h; no window).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_attention.cpp src/render/Attention.cpp src/render/Lean.cpp
//       src/render/SkinClip.cpp src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_attention
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only attention
// What is checked: LookAngles turns right for a point on the right and up for one above, holds the head's reach and
// gives nothing for a point behind; on a back built in memory the head eases toward a point (part of the way after
// one time constant, there after several), its nose then points at it, the neck takes its share, and with no point it
// comes back ahead. The idle fades in only after standing still, the chest rises and falls with a breath, the weight
// goes from foot to foot and glances come within 4 to 8 s of each other, some at the camera, none while moving, and
// the same steps give the same draws.
// Returns 1 when a check fails.
#include "check.h"
#include "render/Attention.h"
#include "render/SkinClip.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Affine;

bool Near(float a, float b, float tolerance = 1.0e-3f)
{
    return std::fabs(a - b) <= tolerance;
}

Affine Move(float x, float y, float z)
{
    Affine a;
    a.m[3][0] = x;
    a.m[3][1] = y;
    a.m[3][2] = z;
    return a;
}

// hips 1 m up, the back straight up to the head, a nose 0.1 m ahead of the head (a VRM figure faces +Z), and two
// thighs hung 0.09 m either side of the hips
dl::SkinModel Body()
{
    dl::SkinModel model;
    const auto add = [&model](const char* name, int parent, float y, float z) {
        dl::SkinJoint j;
        j.name = name;
        j.parent = parent;
        j.localBind = Move(0.0f, y, z);
        model.joints.push_back(j);
    };
    add("hips", -1, 1.0f, 0.0f);
    add("spine", 0, 0.1f, 0.0f);
    add("chest", 1, 0.15f, 0.0f);
    add("upperChest", 2, 0.15f, 0.0f);
    add("neck", 3, 0.15f, 0.0f);
    add("head", 4, 0.1f, 0.0f);
    add("nose", 5, 0.0f, 0.1f);
    add("leftUpperLeg", 0, 0.0f, 0.0f);
    model.joints.back().localBind = Move(-0.09f, -0.05f, 0.0f);
    add("leftLowerLeg", 7, -0.42f, 0.0f);
    add("rightUpperLeg", 0, 0.0f, 0.0f);
    model.joints.back().localBind = Move(0.09f, -0.05f, 0.0f);
    add("rightLowerLeg", 9, -0.42f, 0.0f);
    const std::vector<Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < model.joints.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    return model;
}

constexpr int kHips = 0;
constexpr int kChest = 2;
constexpr int kNeck = 4;
constexpr int kHead = 5;
constexpr int kNose = 6;
constexpr int kLeftUpperLeg = 7;
constexpr int kLeftKnee = 8;
constexpr int kRightUpperLeg = 9;
constexpr int kRightKnee = 10;

std::vector<Affine> Globals(const dl::SkinModel& model, const dl::ClipPose& pose)
{
    return dl::PoseGlobals(model, dl::PoseTurns(model, pose, kHips));
}

dl::ClipPose Rest(const dl::SkinModel& model)
{
    dl::ClipPose pose;
    pose.turns.assign(model.joints.size(), dl::Quat{});
    return pose;
}

/// The way joint a to joint b points: the yaw (> 0 right) and pitch (> 0 up) of the line.
void Pointing(const std::vector<Affine>& g, int a, int b, float& yaw, float& pitch)
{
    const float dx = g[b].m[3][0] - g[a].m[3][0];
    const float dy = g[b].m[3][1] - g[a].m[3][1];
    const float dz = g[b].m[3][2] - g[a].m[3][2];
    yaw = std::atan2(dx, dz);
    pitch = std::atan2(dy, std::sqrt(dx * dx + dz * dz));
}

void TestAngles()
{
    const dl::LookSettings s;
    const float eye[3] = {0.0f, 1.5f, 0.0f};
    float yaw = 0.0f;
    float pitch = 0.0f;
    const float right[3] = {1.0f, 1.5f, 1.0f};
    CHECK(dl::LookAngles(eye, right, s, yaw, pitch) && Near(yaw, 0.7854f) && Near(pitch, 0.0f));
    const float up[3] = {0.0f, 1.8f, 1.0f};
    CHECK(dl::LookAngles(eye, up, s, yaw, pitch) && Near(yaw, 0.0f) && Near(pitch, std::atan(0.3f)));
    const float side[3] = {-3.0f, 1.5f, 0.3f}; // 84 degrees to the left: held to 60
    CHECK(dl::LookAngles(eye, side, s, yaw, pitch) && Near(yaw, -s.yawMax));
    const float high[3] = {0.0f, 9.0f, 1.0f};
    CHECK(dl::LookAngles(eye, high, s, yaw, pitch) && Near(pitch, s.pitchMax));
    const float behind[3] = {0.2f, 1.5f, -2.0f};
    CHECK(!dl::LookAngles(eye, behind, s, yaw, pitch) && yaw == 0.0f && pitch == 0.0f);
    CHECK(!dl::LookAngles(eye, eye, s, yaw, pitch));
}

void TestHead()
{
    const dl::SkinModel model = Body();
    dl::HeadLook look;
    CHECK(look.Set(model, dl::LookSettings{}));
    const float target[3] = {1.0f, 1.71f, 1.06f}; // 45 degrees to the right, level with the eyes (1.71 m up)
    look.Update(target, 0.0f, 0.20f);             // one time constant: 63 % of the way
    CHECK(Near(look.Yaw(), 0.7854f * 0.632f, 0.01f));
    for (int k = 0; k < 120; ++k)
    {
        look.Update(target, 0.0f, 1.0f / 60.0f);
    }
    CHECK(Near(look.Yaw(), 0.7854f, 0.005f) && Near(look.Pitch(), 0.0f, 0.005f));
    dl::ClipPose pose = Rest(model);
    look.Apply(model, pose);
    const std::vector<Affine> g = Globals(model, pose);
    float yaw = 0.0f;
    float pitch = 0.0f;
    Pointing(g, kHead, kNose, yaw, pitch);
    CHECK(Near(yaw, 0.7854f, 0.01f) && Near(pitch, 0.0f, 0.01f)); // the nose points at it
    // the neck takes its share: turned alone, it points the nose 40 % of the way
    dl::ClipPose neckOnly = Rest(model);
    neckOnly.turns[kNeck] = pose.turns[kNeck];
    Pointing(Globals(model, neckOnly), kHead, kNose, yaw, pitch);
    CHECK(Near(yaw, 0.4f * 0.7854f, 0.01f));
    // looking up turns the nose up
    dl::HeadLook up;
    up.Set(model, dl::LookSettings{});
    const float above[3] = {0.0f, 2.5f, 1.5f};
    for (int k = 0; k < 120; ++k)
    {
        up.Update(above, 0.0f, 1.0f / 60.0f);
    }
    dl::ClipPose upPose = Rest(model);
    up.Apply(model, upPose);
    Pointing(Globals(model, upPose), kHead, kNose, yaw, pitch);
    CHECK(pitch > 0.3f && Near(yaw, 0.0f, 0.01f));
    // no point: back ahead
    for (int k = 0; k < 120; ++k)
    {
        look.Update(nullptr, 0.0f, 1.0f / 60.0f);
    }
    CHECK(Near(look.Yaw(), 0.0f, 0.005f));
    // a model with no head: nothing
    dl::SkinModel none;
    dl::HeadLook nothing;
    CHECK(!nothing.Set(none, dl::LookSettings{}));
}

void TestIdle()
{
    const dl::SkinModel model = Body();
    const dl::IdleSettings s;
    dl::IdleLife idle;
    CHECK(idle.Set(model, s));
    const float dt = 1.0f / 60.0f;
    idle.Update(true, s.stillAfter * 0.9f);
    CHECK(Near(idle.Weight(), 0.0f)); // not yet
    for (int k = 0; k < 60; ++k)
    {
        idle.Update(true, dt);
    }
    CHECK(Near(idle.Weight(), 1.0f));
    // the breath: the chest turns up and back over one breath
    float lowest = 1.0f;
    float highest = -1.0f;
    float sides = 0.0f;
    int shifts = 0;
    int glances = 0;
    int cameras = 0;
    float lastSide = idle.Side();
    dl::IdleLife::Glance last = dl::IdleLife::Glance::None;
    float sinceEvent = 0.0f;
    float longestGap = 0.0f;
    for (int k = 0; k < 60 * 120; ++k) // two minutes
    {
        idle.Update(true, dt);
        sinceEvent += dt;
        dl::ClipPose pose = Rest(model);
        idle.Apply(model, pose);
        const std::vector<Affine> g = Globals(model, pose);
        const float forward = g[kNeck].m[3][2] - g[kChest].m[3][2];
        lowest = std::min(lowest, forward);
        highest = std::max(highest, forward);
        sides = std::max(sides, std::fabs(g[kNeck].m[3][0] - g[kHips].m[3][0]));
        const bool shifted = (lastSide < 0.0f) != (idle.Side() < 0.0f);
        const dl::IdleLife::Glance now = idle.GlanceNow();
        const bool glanced = now != dl::IdleLife::Glance::None && last == dl::IdleLife::Glance::None;
        if (shifted || glanced)
        {
            longestGap = std::max(longestGap, sinceEvent);
            sinceEvent = 0.0f;
        }
        shifts += shifted ? 1 : 0;
        glances += glanced ? 1 : 0;
        cameras += glanced && now == dl::IdleLife::Glance::Camera ? 1 : 0;
        lastSide = idle.Side();
        last = now;
    }
    CHECK(lowest < -0.001f && highest <= 1.0e-4f); // the top of the back goes back with a breath, never forward
    CHECK(sides < 0.03f);                           // the back answers the hips: the shoulders over the pelvis
    CHECK(shifts >= 4 && glances >= 4 && cameras >= 1 && cameras < glances);
    CHECK(longestGap < 2.0f * s.gapMax + 1.0f);
    std::printf("  idle for 2 minutes: %d shifts, %d glances (%d at the camera)\n", shifts, glances, cameras);
    // moving: no glance, and the idle fades out
    idle.Update(false, 0.25f);
    CHECK(idle.GlanceNow() == dl::IdleLife::Glance::None && Near(idle.Weight(), 0.0f));
    // the same steps give the same draws
    dl::IdleLife a;
    dl::IdleLife b;
    a.Set(model, s);
    b.Set(model, s);
    for (int k = 0; k < 60 * 30; ++k)
    {
        a.Update(true, dt);
        b.Update(true, dt);
    }
    CHECK(a.Side() == b.Side() && a.GlanceNow() == b.GlanceNow());
}

// the weight on one foot (Attention.h, Weight): the pelvis over that foot, its hip up and the other down, the thighs
// pointing as before (the legs swing with the pelvis, not round it)
void TestWeight()
{
    const dl::SkinModel model = Body();
    const dl::IdleSettings s;
    dl::IdleLife idle;
    CHECK(idle.Set(model, s));
    for (int k = 0; k < 120; ++k)
    {
        idle.Update(true, 1.0f / 60.0f); // faded in, the weight on the right (the first side)
    }
    CHECK(Near(idle.Weight(), 1.0f) && idle.Side() > 0.99f);
    dl::ClipPose pose = Rest(model);
    idle.Apply(model, pose);
    CHECK(Near(pose.side, s.across));
    const std::vector<Affine> rest = Globals(model, Rest(model));
    const std::vector<Affine> g = Globals(model, pose);
    CHECK(Near(g[kHips].m[3][0], s.across)); // the pelvis moved over the right foot
    CHECK(Near(g[kRightUpperLeg].m[3][1], rest[kRightUpperLeg].m[3][1], 2.0e-4f)); // that hip stays as high
    CHECK(g[kLeftUpperLeg].m[3][1] < rest[kLeftUpperLeg].m[3][1] - 0.005f);         // the other one drops
    for (int side = 0; side < 2; ++side)
    {
        const int hip = side == 0 ? kLeftUpperLeg : kRightUpperLeg;
        const int knee = side == 0 ? kLeftKnee : kRightKnee;
        // the knee straight under its hip as at rest: the thigh turned back by the pelvis's tilt
        CHECK(Near(g[knee].m[3][0] - g[hip].m[3][0], rest[knee].m[3][0] - rest[hip].m[3][0], 1.0e-3f));
    }
}

} // namespace

int main()
{
    TestAngles();
    TestHead();
    TestIdle();
    TestWeight();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
