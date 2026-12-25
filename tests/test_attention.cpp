// test_attention.cpp - tests of the head's look and the life of a still body (src/render/Attention.h; no window).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_attention.cpp src/render/Attention.cpp src/render/Lean.cpp
//       src/render/SkinClip.cpp src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_attention
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only attention
// What is checked: LookAngles turns right for a point on the right and up for one above, holds the head's reach and
// gives nothing for a point behind; on a back built in memory the head eases toward a point (part of the way after
// one time constant, there after several), its nose then points at it, the neck takes its share, and with no point it
// comes back ahead. The life of a still body begins only after standing still; changes of the leg stood on (for one
// frame each) and glances come within 4 to 8 s of each other, some at the camera, none while moving, and the same steps
// give the same draws.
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
    // the chest has a share too, before them: the nose points where it did
    dl::HeadLook whole;
    whole.Set(model, dl::LookSettings{.seconds = 0.0f, .chestShare = 0.2f});
    whole.Update(target, 0.0f, 1.0f / 60.0f);
    dl::ClipPose turned = Rest(model);
    whole.Apply(model, turned);
    Pointing(Globals(model, turned), kHead, kNose, yaw, pitch);
    CHECK(Near(yaw, 0.7854f, 0.01f));
    dl::ClipPose chestOnly = Rest(model);
    chestOnly.turns[kChest] = turned.turns[kChest];
    Pointing(Globals(model, chestOnly), kHead, kNose, yaw, pitch);
    CHECK(Near(yaw, 0.2f * 0.7854f, 0.01f));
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
    const dl::IdleSettings s;
    dl::IdleLife idle;
    idle.Set(s);
    const float dt = 1.0f / 60.0f;
    idle.Update(true, false, s.stillAfter * 0.9f);
    CHECK(Near(idle.Weight(), 0.0f)); // not yet
    for (int k = 0; k < 60; ++k)
    {
        idle.Update(true, false, dt);
    }
    CHECK(Near(idle.Weight(), 1.0f));
    using Act = dl::IdleLife::Act;
    int counts[6] = {};
    Act last = Act::None;
    bool glanced = false;
    bool twice = false;
    float since = s.actSeconds;
    float shortest = 1000.0f;
    float longest = 0.0f;
    for (int k = 0; k < 60 * 600; ++k) // ten minutes
    {
        idle.Update(true, false, dt);
        since += dt;
        const bool glances = idle.Glances() && !glanced;
        glanced = idle.Glances();
        const Act now = idle.Shifts() ? Act::Shift : glances ? Act::Glance : idle.ActNow();
        if (now != Act::None)
        {
            const float gap = since - (last == Act::Glance ? s.glanceSeconds : s.actSeconds);
            shortest = std::min(shortest, last == Act::None ? shortest : gap);
            longest = std::max(longest, gap);
            twice = twice || now == last;
            since = 0.0f;
            ++counts[static_cast<int>(now)];
            last = now;
        }
    }
    CHECK(shortest > s.gapMin - 0.1f && longest < s.gapMax + 0.1f);
    CHECK(!twice);
    CHECK(counts[1] >= 5 && counts[2] >= 2 && counts[3] >= 2 && counts[4] >= 5 && counts[5] >= 2);
    std::printf("  idle for 10 minutes: %d looks, %d strap, %d camera, %d shifts, %d glances, %.1f to %.1f s apart\n", counts[1],
                counts[2], counts[3], counts[4], counts[5], shortest, longest);
    bool only = true; // something to attend to: the weight alone changes
    for (int k = 0; k < 60 * 60; ++k)
    {
        idle.Update(true, true, dt);
        only = only && idle.ActNow() == Act::None && !idle.Glances();
    }
    CHECK(only);
    // moving: nothing, and it fades out
    idle.Update(false, false, 0.25f);
    CHECK(!idle.Shifts() && idle.ActNow() == Act::None && !idle.Glances() && Near(idle.Weight(), 0.0f));
    // the same steps give the same draws
    dl::IdleLife a;
    dl::IdleLife b;
    a.Set(s);
    b.Set(s);
    bool same = true;
    for (int k = 0; k < 60 * 60; ++k)
    {
        a.Update(true, false, dt);
        b.Update(true, false, dt);
        same = same && a.Shifts() == b.Shifts() && a.ActNow() == b.ActNow() && a.Glances() == b.Glances();
    }
    CHECK(same);
}

} // namespace

int main()
{
    TestAngles();
    TestHead();
    TestIdle();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
