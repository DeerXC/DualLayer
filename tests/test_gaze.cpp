// test_gaze.cpp - tests of a character's eyes turned toward a target (render/CharacterGaze.h; no window, no GPU), on a
// head built in code: a root, a head 1.5 m up, two eyes in front of it.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_gaze.cpp src/render/SkinClip.cpp src/render/SkinModel.cpp src/render/Material.cpp
//       src/core/Config.cpp -o test_gaze
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only gaze
// What is checked:
//   1. the range map: an angle scaled to its output, held at its input's end, the sign kept; an input of 0 all of it
//   2. a target straight ahead: no turn; to the right: the right eye turns outward by its outer map, the left inward
//      by its inner map; above and below by the vertical maps
//   3. the head's frame: a turned head, or a model turned in the world, with the target ahead of it: no turn
//   4. eyes whose own axes are turned at rest (as VRoid's joints are) turn the same way
//   5. no target, no look-at, no eyes: the pose's turns are kept
//   6. a target behind the head: the eyes come back ahead, halfway at 105 degrees; a turn of the eye from the clip is
//      replaced by the look-at's
//   7. eased eyes go to a new target over several frames and arrive; a look that ends is eased as well
// Returns 1 when a check fails.

#include "check.h"
#include "render/CharacterGaze.h"
#include "render/SkinModel.h"

#include <cmath>
#include <cstdio>

namespace
{

constexpr float kDegreesPerRadian = 57.2957795f;

bool Near(float a, float b, float tolerance = 1.0e-3f)
{
    return std::fabs(a - b) <= tolerance;
}

dl::Affine At(float x, float y, float z)
{
    dl::Affine a;
    a.m[3][0] = x;
    a.m[3][1] = y;
    a.m[3][2] = z;
    return a;
}

dl::Affine TurnY(float degrees)
{
    const float up[3] = {0.0f, 1.0f, 0.0f};
    return dl::RotationAxis(up, degrees / kDegreesPerRadian);
}

/// A root, a head at (0, 1.5, 0), the left eye at (-0.03, 0.06, 0.08) and the right at (0.03, 0.06, 0.08) in it; with
/// `rolled`, each eye's own axes are turned 90 degrees round Z at rest. The maps of player.vrm: inner 8, outer 12,
/// down and up 10, all over 90 degrees.
dl::SkinModel Head(bool rolled)
{
    dl::SkinModel model;
    model.joints.resize(4);
    const char* names[4] = {"root", "head", "leftEye", "rightEye"};
    for (int j = 0; j < 4; ++j)
    {
        model.joints[static_cast<std::size_t>(j)].name = names[j];
    }
    model.joints[1].parent = 0;
    model.joints[1].localBind = At(0.0f, 1.5f, 0.0f);
    const float z[3] = {0.0f, 0.0f, 1.0f};
    for (int side = 0; side < 2; ++side)
    {
        dl::SkinJoint& eye = model.joints[static_cast<std::size_t>(2 + side)];
        eye.parent = 1;
        eye.localBind = rolled ? dl::RotationAxis(z, 1.5707963f) : dl::Affine{};
        eye.localBind.m[3][0] = side == 0 ? -0.03f : 0.03f;
        eye.localBind.m[3][1] = 0.06f;
        eye.localBind.m[3][2] = 0.08f;
    }
    const std::vector<dl::Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < rest.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    model.lookAt.type = dl::LookAtType::Bone;
    model.lookAt.offset[1] = 0.06f;
    model.lookAt.horizontalInner = {90.0f, 8.0f};
    model.lookAt.horizontalOuter = {90.0f, 12.0f};
    model.lookAt.verticalDown = {90.0f, 10.0f};
    model.lookAt.verticalUp = {90.0f, 10.0f};
    return model;
}

/// Where eye `joint` looks, as a yaw and a pitch in degrees of the model at rest: +Z of the eye's rest frame carried
/// by how the eye has turned since rest (rest^-1 * now).
dl::GazeAngles EyeLooks(const dl::SkinModel& model, const std::vector<dl::Affine>& turns, int joint)
{
    const dl::Affine now = dl::PoseGlobals(model, turns)[static_cast<std::size_t>(joint)];
    const dl::Affine rest = dl::RestGlobals(model)[static_cast<std::size_t>(joint)];
    const dl::Affine turned = dl::Compose(dl::Inverse(rest), now);
    const float d[3] = {turned.m[2][0], turned.m[2][1], turned.m[2][2]}; // (0, 0, 1) times the turn
    dl::GazeAngles a;
    a.yaw = std::atan2(d[0], d[2]) * kDegreesPerRadian;
    a.pitch = std::atan2(d[1], std::sqrt(d[0] * d[0] + d[2] * d[2])) * kDegreesPerRadian;
    return a;
}

/// A target `distance` ahead of the eyes' origin (0, 1.56, 0) of the model at rest, `yaw` right and `pitch` up.
void Target(float yaw, float pitch, float out[3])
{
    const float distance = 5.0f;
    out[0] = distance * std::cos(pitch / kDegreesPerRadian) * std::sin(yaw / kDegreesPerRadian);
    out[1] = 1.56f + distance * std::sin(pitch / kDegreesPerRadian);
    out[2] = distance * std::cos(pitch / kDegreesPerRadian) * std::cos(yaw / kDegreesPerRadian);
}

void TestRangeMap()
{
    const dl::SkinRangeMap map{90.0f, 10.0f};
    CHECK(Near(dl::RangeMapped(45.0f, map), 5.0f) && Near(dl::RangeMapped(-45.0f, map), -5.0f));
    CHECK(Near(dl::RangeMapped(135.0f, map), 10.0f) && Near(dl::RangeMapped(-200.0f, map), -10.0f));
    // an input of 0: all of the output for any angle but 0, as the spec's max(0.001, inputMax) gives
    CHECK(Near(dl::RangeMapped(30.0f, dl::SkinRangeMap{0.0f, 10.0f}), 10.0f));
    CHECK(Near(dl::RangeMapped(-30.0f, dl::SkinRangeMap{0.0f, 10.0f}), -10.0f));
    CHECK(dl::RangeMapped(0.0f, dl::SkinRangeMap{0.0f, 10.0f}) == 0.0f);
}

void TestTurns(bool rolled)
{
    const dl::SkinModel model = Head(rolled);
    dl::CharacterGaze gaze(model);
    CHECK(gaze.Ready());
    const dl::Affine world;
    float target[3];
    // ahead
    std::vector<dl::Affine> turns(model.joints.size());
    Target(0.0f, 0.0f, target);
    gaze.Apply(model, turns, world, target);
    CHECK(Near(gaze.Angles().yaw, 0.0f) && Near(gaze.Angles().pitch, 0.0f));
    CHECK(Near(EyeLooks(model, turns, 2).yaw, 0.0f) && Near(EyeLooks(model, turns, 3).yaw, 0.0f));
    // 45 degrees right: the right eye outward 45 / 90 * 12, the left inward 45 / 90 * 8, both to the right
    turns.assign(model.joints.size(), dl::Affine{});
    Target(45.0f, 0.0f, target);
    gaze.Apply(model, turns, world, target);
    CHECK(Near(gaze.Angles().yaw, 45.0f, 0.01f));
    CHECK(Near(EyeLooks(model, turns, 3).yaw, 6.0f, 0.01f) && Near(EyeLooks(model, turns, 2).yaw, 4.0f, 0.01f));
    // 45 degrees left: the left eye outward, the right inward
    turns.assign(model.joints.size(), dl::Affine{});
    Target(-45.0f, 0.0f, target);
    gaze.Apply(model, turns, world, target);
    CHECK(Near(EyeLooks(model, turns, 2).yaw, -6.0f, 0.01f) && Near(EyeLooks(model, turns, 3).yaw, -4.0f, 0.01f));
    // 30 degrees up and down: 30 / 90 * 10 each way, no yaw
    turns.assign(model.joints.size(), dl::Affine{});
    Target(0.0f, 30.0f, target);
    gaze.Apply(model, turns, world, target);
    CHECK(Near(EyeLooks(model, turns, 2).pitch, 10.0f / 3.0f, 0.01f) && Near(EyeLooks(model, turns, 2).yaw, 0.0f));
    turns.assign(model.joints.size(), dl::Affine{});
    Target(0.0f, -30.0f, target);
    gaze.Apply(model, turns, world, target);
    CHECK(Near(EyeLooks(model, turns, 3).pitch, -10.0f / 3.0f, 0.01f));
}

void TestHeadFrame()
{
    const dl::SkinModel model = Head(false);
    dl::CharacterGaze gaze(model);
    float target[3];
    // the head turned 30 degrees right, the target 30 degrees right: ahead of the head, no turn of the eyes
    std::vector<dl::Affine> turns(model.joints.size());
    turns[1] = TurnY(30.0f);
    Target(30.0f, 0.0f, target);
    gaze.Apply(model, turns, dl::Affine{}, target);
    CHECK(Near(gaze.Angles().yaw, 0.0f, 0.05f));
    // the model turned 90 degrees in the world and moved, the target ahead of it there
    dl::Affine world = TurnY(90.0f);
    world.m[3][0] = 10.0f;
    world.m[3][2] = -4.0f;
    turns.assign(model.joints.size(), dl::Affine{});
    const float ahead[3] = {10.0f + 5.0f, 1.56f, -4.0f}; // +Z turned 90 degrees round Y is +X
    gaze.Apply(model, turns, world, ahead);
    CHECK(Near(gaze.Angles().yaw, 0.0f, 0.05f) && Near(gaze.Angles().pitch, 0.0f, 0.05f));
}

void TestNothing()
{
    dl::SkinModel model = Head(false);
    dl::CharacterGaze gaze(model);
    std::vector<dl::Affine> turns(model.joints.size());
    turns[2] = At(0.0f, 0.0f, 0.001f); // a turn of the pose, to see it kept
    gaze.Apply(model, turns, dl::Affine{}, nullptr);
    CHECK(turns[2].m[3][2] == 0.001f && turns[2].m[0][0] == 1.0f);
    model.lookAt.type = dl::LookAtType::None;
    CHECK(!dl::CharacterGaze(model).Ready());
    dl::SkinModel blind = Head(false);
    blind.joints[2].name = "leftEyeLid";
    blind.joints[3].name = "rightEyeLid";
    CHECK(!dl::CharacterGaze(blind).Ready());
}

void TestBehindAndClip()
{
    const dl::SkinModel model = Head(false);
    dl::CharacterGaze gaze(model);
    float target[3];
    std::vector<dl::Affine> turns(model.joints.size());
    Target(180.0f, 0.0f, target);
    gaze.Apply(model, turns, dl::Affine{}, target);
    CHECK(Near(EyeLooks(model, turns, 2).yaw, 0.0f) && Near(EyeLooks(model, turns, 3).yaw, 0.0f));
    // 105 degrees right: past the map's 90 (the right eye at its full 12 outward), and halfway back
    turns.assign(model.joints.size(), dl::Affine{});
    Target(105.0f, 0.0f, target);
    gaze.Apply(model, turns, dl::Affine{}, target);
    CHECK(Near(EyeLooks(model, turns, 3).yaw, 6.0f, 0.01f));
    // the clip turned the right eye 20 degrees left; the look-at, ahead, sets it ahead
    turns.assign(model.joints.size(), dl::Affine{});
    turns[3] = TurnY(-20.0f);
    Target(0.0f, 0.0f, target);
    gaze.Apply(model, turns, dl::Affine{}, target);
    CHECK(Near(EyeLooks(model, turns, 3).yaw, 0.0f));
}

/// The eyes of one who looks from a neighbour to somebody else: over some frames, there after half a second, and back the same way.
void TestEase()
{
    const dl::SkinModel model = Head(true);
    dl::CharacterGaze gaze(model);
    float target[3];
    Target(80.0f, 0.0f, target);
    float before = 0.0f;
    float most = 0.0f;
    for (int f = 0; f < 60; ++f)
    {
        std::vector<dl::Affine> turns(model.joints.size());
        gaze.Apply(model, turns, dl::Affine{}, f < 30 ? target : nullptr);
        gaze.Ease(turns, 1.0f / 60.0f, 0.08f);
        const float now = EyeLooks(model, turns, 3).yaw;
        most = std::fmax(most, std::fabs(now - before));
        before = now;
        CHECK(f != 29 || Near(now, 80.0f / 90.0f * 12.0f, 0.1f));
    }
    CHECK(most > 1.0f && most < 2.2f && Near(before, 0.0f, 0.1f)); // of the 10.7 degrees a fifth in the first frame
    std::vector<dl::Affine> turns(model.joints.size());
    gaze.Apply(model, turns, dl::Affine{}, target);
    gaze.Ease(turns, 10.0f, 0.08f); // who has just come looks at once
    CHECK(Near(EyeLooks(model, turns, 3).yaw, 80.0f / 90.0f * 12.0f, 0.01f));
}

} // namespace

int main()
{
    TestRangeMap();
    TestTurns(false);
    TestTurns(true);
    TestHeadFrame();
    TestNothing();
    TestBehindAndClip();
    TestEase();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
