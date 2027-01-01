// test_spring.cpp - tests of the spring bones (render/SpringBones.h; no window, no GPU), on a model built in code: a
// root and a chain of two joints hanging from it, like a strand of hair.
// What is checked:
//   1. a chain at rest with no gravity stays at rest, its turns the identity, however many frames
//   2. gravity pulls a bone that sticks out sideways down, and its length never changes
//   3. stiffness holds it: with both, it settles between its rest and hanging straight down
//   4. a collider pushes the tail out: never inside the sphere (or a capsule across its path) plus the tail's own
//      radius; a tail that starts inside a capsule, where one push out of the ball round its nearest point leaves it
//      inside, is out; so is one that a push out of a ball puts into another that overlaps it
//   5. inertia: when the model moves sideways the tail lags behind it, then comes back under the joint
//   6. a jump of the model sets the tails at rest instead of a long swing; turns of joints without springs untouched
//   7. frames: a turned parent and a model turned and tipped in the world, the bone still hangs straight down under
//      gravity (the world's axes)
//   8. one chain split in two, the lower listed first, swings as the whole chain does (parents first)
//   9. at dt 0 a swinging tail stands still; a frame whose pose is not a number is forgotten the frame after
//  10. a chain swung in its centre's space (the root): jogging, it hangs as it does standing; in the world it trails
//      with a share of the body's way (SkinSpring::carried) a stop throws it ahead and it is at rest again; still air trails it in a jog, a
//      wind leans it down the wind, a turn on the spot leaves it behind; an even breeze is never over its strength
//  11. the fall of a strand is the same at 30, 60 and 240 frames a second (the springs step at 60 Hz); so is the
//      swing of a strand on a swaying body (each step reads the body at its own time within the frame), also on the
//      frames between two steps
// Returns 1 when a check fails.

#include "check.h"
#include "core/Finite.h"
#include "render/Breeze.h"
#include "render/SkinModel.h"
#include "render/SpringBones.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace
{

bool Near(float a, float b, float tolerance = 1.0e-4f)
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

/// A root at the origin; joint 1 at (0, 2, 0) whose bone goes to `tail` (its own space); joint 2 at that tail, whose
/// bone goes on by the same step. One spring over joints 1 and 2.
dl::SkinModel Strand(float tx, float ty, float tz)
{
    dl::SkinModel model;
    model.joints.resize(3);
    model.joints[0].name = "root";
    model.joints[1].name = "strand1";
    model.joints[1].parent = 0;
    model.joints[1].localBind = At(0.0f, 2.0f, 0.0f);
    model.joints[2].name = "strand2";
    model.joints[2].parent = 1;
    model.joints[2].localBind = At(tx, ty, tz);
    std::vector<dl::Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < rest.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    dl::SkinSpring spring;
    spring.name = "hair";
    for (int j = 1; j <= 2; ++j)
    {
        dl::SkinSpringJoint sj;
        sj.joint = j;
        sj.tail[0] = tx;
        sj.tail[1] = ty;
        sj.tail[2] = tz;
        sj.stiffness = 0.0f;
        sj.gravityPower = 0.0f;
        sj.drag = 0.4f;
        sj.hitRadius = 0.02f;
        spring.joints.push_back(sj);
    }
    model.springs.push_back(spring);
    return model;
}

/// Where joint `j`'s bone ends in the world for these turns placed at `world`.
void TailOf(const dl::SkinModel& model, const std::vector<dl::Affine>& turns, const dl::Affine& world, int j,
            float out[3])
{
    const std::vector<dl::Affine> global = dl::PoseGlobals(model, turns);
    dl::TransformPoint(dl::Compose(global[static_cast<std::size_t>(j)], world),
                       model.springs[0].joints[static_cast<std::size_t>(j - 1)].tail, out);
}

void JointOf(const dl::SkinModel& model, const std::vector<dl::Affine>& turns, const dl::Affine& world, int j,
             float out[3])
{
    const std::vector<dl::Affine> global = dl::PoseGlobals(model, turns);
    const float origin[3] = {0, 0, 0};
    dl::TransformPoint(dl::Compose(global[static_cast<std::size_t>(j)], world), origin, out);
}

float Distance(const float a[3], const float b[3])
{
    return std::sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]));
}

constexpr float kDt = 1.0f / 60.0f;

void TestRest()
{
    const dl::SkinModel model = Strand(0.0f, -0.5f, 0.0f);
    dl::SpringBones springs;
    const dl::Affine world;
    std::vector<dl::Affine> turns;
    bool still = true;
    for (int frame = 0; frame < 300; ++frame)
    {
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, world, kDt);
        for (const dl::Affine& t : turns)
        {
            for (int r = 0; r < 4; ++r)
            {
                for (int c = 0; c < 3; ++c)
                {
                    still = still && Near(t.m[r][c], r == c ? 1.0f : 0.0f, 1.0e-5f);
                }
            }
        }
    }
    CHECK(still);
}

void TestGravityAndStiffness()
{
    // a bone sticking out along +X, 0.5 m long
    dl::SkinModel model = Strand(0.5f, 0.0f, 0.0f);
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        sj.gravityPower = 1.0f;
    }
    dl::SpringBones springs;
    const dl::Affine world;
    std::vector<dl::Affine> turns(model.joints.size());
    float tail[3];
    float joint[3];
    bool kept = true;
    for (int frame = 0; frame < 600; ++frame)
    {
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, world, kDt);
        TailOf(model, turns, world, 1, tail);
        JointOf(model, turns, world, 1, joint);
        kept = kept && Near(Distance(tail, joint), 0.5f, 1.0e-3f);
    }
    CHECK(kept);                                                 // the bone's length never changes
    CHECK(tail[1] < 2.0f - 0.45f && Near(tail[0], 0.0f, 0.05f)); // hanging nearly straight down from (0, 2, 0)
    float second[3];
    TailOf(model, turns, world, 2, second);
    CHECK(second[1] < tail[1] - 0.45f); // the second joint hangs under the first

    // with stiffness as well, it settles between sticking out and hanging down
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        sj.stiffness = 1.0f;
    }
    dl::SpringBones stiff;
    for (int frame = 0; frame < 600; ++frame)
    {
        turns.assign(model.joints.size(), dl::Affine{});
        stiff.Update(model, turns, world, kDt);
    }
    TailOf(model, turns, world, 1, tail);
    CHECK(tail[0] > 0.2f && tail[1] < 2.0f - 0.1f && tail[1] > 2.0f - 0.45f);
}

void TestCollider()
{
    // gravity pulls the sideways bone down through a ball under it; then a capsule lying along X across its path, so
    // the nearest point of its axis moves along it as the tail swings
    for (int capsule = 0; capsule <= 1; ++capsule)
    {
        dl::SkinModel model = Strand(0.5f, 0.0f, 0.0f);
        dl::SkinCollider ball;
        ball.joint = 0;
        ball.capsule = capsule == 1;
        ball.offset[0] = capsule == 1 ? 0.1f : 0.3f;
        ball.offset[1] = 1.55f;
        ball.tail[0] = capsule == 1 ? 0.4f : 0.3f;
        ball.tail[1] = 1.55f;
        ball.radius = 0.15f;
        model.colliders.push_back(ball);
        model.springs[0].colliders.push_back(0);
        for (dl::SkinSpringJoint& sj : model.springs[0].joints)
        {
            sj.gravityPower = 2.0f;
        }
        dl::SpringBones springs;
        const dl::Affine world;
        std::vector<dl::Affine> turns;
        float tail[3];
        float joint[3];
        float closest = 10.0f;
        bool kept = true;
        for (int frame = 0; frame < 600; ++frame)
        {
            turns.assign(model.joints.size(), dl::Affine{});
            springs.Update(model, turns, world, kDt);
            TailOf(model, turns, world, 1, tail);
            JointOf(model, turns, world, 1, joint);
            const float centre[3] = {std::clamp(tail[0], ball.offset[0], ball.tail[0]), 1.55f, 0.0f};
            closest = std::min(closest, Distance(tail, centre));
            kept = kept && Near(Distance(tail, joint), 0.5f, 1.0e-3f);
        }
        CHECK(closest >= 0.15f + 0.02f - 1.0e-3f); // never inside the ball plus the tail's radius
        CHECK(kept);
        CHECK(tail[0] > 0.05f); // it rests on the ball instead of hanging straight down
    }
}

void TestCone()
{
    // gravity alone on a sideways bone: it hangs down free, and is held inside a cone of 0.3 radians, past its free part
    for (const float most : {3.15f, 0.3f})
    {
        dl::SkinModel model = Strand(0.5f, 0.0f, 0.0f);
        for (dl::SkinSpringJoint& sj : model.springs[0].joints)
        {
            sj.gravityPower = 2.0f;
            sj.swingMost = most;
        }
        dl::SpringBones springs;
        std::vector<dl::Affine> turns;
        float tail[3];
        float joint[3];
        for (int frame = 0; frame < 600; ++frame)
        {
            turns.assign(model.joints.size(), dl::Affine{});
            springs.Update(model, turns, dl::Affine{}, kDt);
        }
        TailOf(model, turns, dl::Affine{}, 1, tail);
        JointOf(model, turns, dl::Affine{}, 1, joint);
        CHECK(Near(Distance(tail, joint), 0.5f, 1.0e-3f));
        const float down = std::atan2(joint[1] - tail[1], tail[0] - joint[0]);
        CHECK(most < 1.0f ? down > 0.55f * most && down <= most : Near(down, 1.5708f, 0.02f));
    }
}

void TestOverlap()
{
    // a bone of 0.5 m from (0, 2, 0) at rest 30 degrees under the horizontal, its tail inside ball A (centred at 25
    // degrees on the tail's circle, reaching 11.5 degrees either side) past A's centre, and next to ball B (centred at
    // 36 degrees, reaching 5): pushed out of A it lands in B at 36.5; a second round takes it out of B at 41, clear
    // of both. B is listed first, so one round alone would end inside B
    const float degrees = 0.0174532925f;
    dl::SkinModel model = Strand(0.5f * std::cos(30.0f * degrees), -0.5f * std::sin(30.0f * degrees), 0.0f);
    const float angles[2] = {36.0f, 25.0f}; // B, A
    // a ball centred on the circle reaches `half` degrees either side along it at the chord 2 r sin(half / 2)
    const float reaches[2] = {2.0f * 0.5f * std::sin(2.5f * degrees), 2.0f * 0.5f * std::sin(5.75f * degrees)};
    for (int k = 0; k < 2; ++k)
    {
        dl::SkinCollider ball;
        ball.offset[0] = ball.tail[0] = 0.5f * std::cos(angles[k] * degrees);
        ball.offset[1] = ball.tail[1] = 2.0f - 0.5f * std::sin(angles[k] * degrees);
        ball.radius = reaches[k] - 0.02f; // less the tail's own radius
        model.colliders.push_back(ball);
        model.springs[0].colliders.push_back(k);
    }
    dl::SpringBones springs;
    std::vector<dl::Affine> turns(model.joints.size());
    springs.Update(model, turns, dl::Affine{}, kDt);
    float tail[3];
    TailOf(model, turns, dl::Affine{}, 1, tail);
    for (int k = 0; k < 2; ++k)
    {
        CHECK(Distance(tail, model.colliders[static_cast<std::size_t>(k)].offset) >= reaches[k] - 1.0e-3f);
    }
}

void TestCapsuleSlide()
{
    // joint 1 at (-0.2, 0.05, -0.12), its bone of 0.17 m ending at (-0.169, -0.012, 0.035), inside a capsule along X
    // from -0.3 to 0.3 of radius 0.08 (0.1 with the tail's own): pushed out of the ball round its nearest axis point,
    // the tail slides along the axis and stays 6 cm inside
    dl::SkinModel model = Strand(0.031f, -0.062f, 0.155f);
    model.joints[1].localBind = At(-0.2f, 0.05f, -0.12f);
    const std::vector<dl::Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < rest.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    dl::SkinCollider capsule;
    capsule.capsule = true;
    capsule.offset[0] = -0.3f;
    capsule.tail[0] = 0.3f;
    capsule.radius = 0.08f;
    model.colliders.push_back(capsule);
    model.springs[0].colliders.push_back(0);
    dl::SpringBones springs;
    std::vector<dl::Affine> turns(model.joints.size());
    springs.Update(model, turns, dl::Affine{}, kDt);
    float tail[3];
    TailOf(model, turns, dl::Affine{}, 1, tail);
    const float fromAxis = std::sqrt(tail[1] * tail[1] + tail[2] * tail[2]); // the nearest point is inside the segment
    CHECK(fromAxis >= 0.1f - 1.0e-3f && std::fabs(tail[0]) < 0.3f);
}

void TestInertiaAndJump()
{
    dl::SkinModel model = Strand(0.0f, -0.5f, 0.0f);
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        sj.stiffness = 2.0f;
        sj.gravityPower = 1.0f;
    }
    dl::SpringBones springs;
    std::vector<dl::Affine> turns;
    float x = 0.0f;
    for (int frame = 0; frame < 120; ++frame) // settle
    {
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, At(x, 0.0f, 0.0f), kDt);
    }
    // walk along +X at 1.5 m/s for half a second: the tail trails behind (smaller x than the joint)
    for (int frame = 0; frame < 30; ++frame)
    {
        x += 1.5f * kDt;
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, At(x, 0.0f, 0.0f), kDt);
    }
    float tail[3];
    float joint[3];
    TailOf(model, turns, At(x, 0.0f, 0.0f), 1, tail);
    JointOf(model, turns, At(x, 0.0f, 0.0f), 1, joint);
    CHECK(tail[0] < joint[0] - 0.01f);
    // stop: it comes back under the joint (drag 0.4, as VRoid's, damps it before it swings past)
    for (int frame = 0; frame < 240; ++frame)
    {
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, At(x, 0.0f, 0.0f), kDt);
    }
    TailOf(model, turns, At(x, 0.0f, 0.0f), 1, tail);
    CHECK(Near(tail[0], x, 0.005f));
    // a jump of 10 m: the tails start again at rest, no swing
    x += 10.0f;
    turns.assign(model.joints.size(), dl::Affine{});
    turns[0] = At(0.0f, 0.1f, 0.0f); // the root's own turn is left as it is
    springs.Update(model, turns, At(x, 0.0f, 0.0f), kDt);
    TailOf(model, turns, At(x, 0.0f, 0.0f), 1, tail);
    CHECK(Near(tail[0], x, 1.0e-3f) && Near(tail[1], 2.1f - 0.5f, 1.0e-3f));
    CHECK(Near(turns[0].m[3][1], 0.1f));
}

void TestCentre()
{
    // a strand whose spring names the root as its centre: jogging at 4.4 m/s along +X, it hangs as it does standing
    // (the root's motion gives no inertia); the same strand in the world trails behind
    float trail[2] = {0.0f, 0.0f};
    for (int centred = 0; centred <= 1; ++centred)
    {
        dl::SkinModel model = Strand(0.0f, -0.5f, 0.0f);
        model.springs[0].centre = centred == 1 ? 0 : -1;
        for (dl::SkinSpringJoint& sj : model.springs[0].joints)
        {
            sj.stiffness = 2.0f;
            sj.gravityPower = 1.0f;
        }
        dl::SpringBones springs;
        std::vector<dl::Affine> turns;
        float x = 0.0f;
        for (int frame = 0; frame < 120; ++frame)
        {
            turns.assign(model.joints.size(), dl::Affine{});
            springs.Update(model, turns, At(x, 0.0f, 0.0f), kDt);
        }
        for (int frame = 0; frame < 60; ++frame)
        {
            x += 4.4f * kDt;
            turns.assign(model.joints.size(), dl::Affine{});
            springs.Update(model, turns, At(x, 0.0f, 0.0f), kDt);
        }
        float tail[3];
        TailOf(model, turns, At(x, 0.0f, 0.0f), 1, tail);
        trail[centred] = x - tail[0];
    }
    CHECK(trail[0] > 0.05f);              // in the world: behind
    CHECK(std::fabs(trail[1]) < 1.0e-4f); // in the root's space: straight under the joint
}

void TestBodysWay()
{
    dl::SkinModel model = Strand(0.0f, -0.1f, 0.0f);
    model.springs[0].centre = 0;
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        sj.stiffness = 0.45f;
        sj.drag = 0.3f;
    }
    dl::SpringBones springs;
    std::vector<dl::Affine> turns;
    float x = 0.0f;
    float yaw = 0.0f;
    const float up[3] = {0.0f, 1.0f, 0.0f};
    // how far the end of the strand is ahead (+x) of its joint
    const auto step = [&](float speed, float spin)
    {
        x += speed * kDt;
        yaw += spin * kDt;
        dl::Affine world = dl::RotationAxis(up, yaw);
        world.m[3][0] = x;
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, world, kDt);
        float tail[3];
        float head[3];
        TailOf(model, turns, world, 2, tail);
        JointOf(model, turns, world, 1, head);
        return tail[0] - head[0];
    };
    const auto most = [&](int frames, float speed, float spin)
    {
        float far = 0.0f;
        for (int i = 0; i < frames; ++i)
        {
            const float now = step(speed, spin);
            far = std::fabs(now) > std::fabs(far) ? now : far;
        }
        return far;
    };
    const auto afterJog = [&](float carried, float air)
    {
        model.springs[0].carried = carried;
        model.springs[0].air = air;
        springs.Reset();
        most(60, 0.0f, 0.0f);
        most(120, 4.4f, 0.0f);
        const float trail = step(4.4f, 0.0f);
        return std::pair{trail, most(20, 0.0f, 0.0f)};
    };
    const auto [none, still] = afterJog(0.0f, 0.0f);
    CHECK(std::fabs(none) < 1.0e-4f && std::fabs(still) < 1.0e-4f); // as VRM has it
    const auto [even, thrown] = afterJog(1.0f, 0.0f);
    CHECK(std::fabs(even) < 1.0e-3f && thrown > 0.03f); // an even jog is no push, its end throws the strand ahead
    most(60, 0.0f, 0.0f);
    CHECK(std::fabs(step(0.0f, 0.0f)) < 1.0e-3f);
    const auto [trail, back] = afterJog(0.0f, 0.018f);
    CHECK(trail < -0.01f && trail > -0.08f && std::fabs(back) <= std::fabs(trail) + 1.0e-3f);
    springs.wind[0] = 5.0f;
    CHECK(most(120, 0.0f, 0.0f) > 0.01f);
    springs.wind[0] = 0.0f;
    for (float t = 0.0f; t < 60.0f; t += 0.1f)
    {
        const dl::Vec3 storm = dl::OnClothes(dl::Breeze(1.0f, 90.0f, t));
        CHECK(std::hypot(storm.x, storm.z) < 8.001f); // a storm is let through no harder than this
        const dl::Vec3 air = dl::Breeze(0.5f, 90.0f, t);
        CHECK(air.x > 0.0f && std::hypot(air.x, air.z) < 1.25f * 0.5f * dl::kFullWind);
    }
}

void TestTurnBack()
{
    // the drawn heading spins half round in a quarter of a second while the hips are held back against it, as in a turn back: the
    // figure is seen to stand still, so its strand does too once the springs know; without that it is thrown
    dl::SkinModel strand = Strand(0.0f, 0.0f, -0.5f);
    dl::SkinModel model = strand;
    model.joints.insert(model.joints.begin(), dl::SkinJoint{}); // the root over the hips
    for (std::size_t j = 1; j < model.joints.size(); ++j)
    {
        model.joints[j].parent = static_cast<int>(j) - 1;
    }
    model.springs[0].centre = 0;
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        ++sj.joint;
        sj.stiffness = 2.0f;
    }
    const float up[3] = {0.0f, 1.0f, 0.0f};
    float thrown[2] = {0.0f, 0.0f};
    for (int told = 0; told <= 1; ++told)
    {
        dl::SpringBones springs;
        std::vector<dl::Affine> turns;
        for (int frame = 0; frame < 60; ++frame)
        {
            const float yaw = std::clamp(static_cast<float>(frame - 20) / 15.0f, 0.0f, 1.0f) * 3.14159265f;
            turns.assign(model.joints.size(), dl::Affine{});
            turns[1] = dl::RotationAxis(up, -yaw);
            const dl::Affine world = dl::RotationAxis(up, yaw);
            springs.Update(model, turns, world, kDt, told == 1 ? -yaw : 0.0f);
            const std::vector<dl::Affine> global = dl::PoseGlobals(model, turns);
            float tail[3];
            dl::TransformPoint(dl::Compose(global[2], world), model.springs[0].joints[0].tail, tail);
            const float rest[3] = {0.0f, 2.0f, -0.5f};
            thrown[told] = std::max(thrown[told], Distance(tail, rest));
        }
    }
    CHECK(thrown[0] > 0.05f);
    CHECK(thrown[1] < 1.0e-3f);
}

/// Where the first bone's tail is after a sideways strand has fallen under gravity for half a second, at `hz` frames
/// a second.
void FallAt(int hz, float out[3])
{
    dl::SkinModel model = Strand(0.5f, 0.0f, 0.0f);
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        sj.gravityPower = 2.0f;
    }
    dl::SpringBones springs;
    std::vector<dl::Affine> turns;
    for (int frame = 0; frame < hz / 2; ++frame)
    {
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, dl::Affine{}, 1.0f / static_cast<float>(hz));
    }
    TailOf(model, turns, dl::Affine{}, 1, out);
}

void TestFrameRate()
{
    // the springs step at 60 Hz whatever the frame rate: the fall is the same at 30, 60 and 240 frames a second
    float at60[3];
    float at30[3];
    float at240[3];
    FallAt(60, at60);
    FallAt(30, at30);
    FallAt(240, at240);
    CHECK(at60[1] < 2.0f - 0.1f); // it fell
    CHECK(Distance(at60, at30) < 1.0e-4f && Distance(at60, at240) < 1.0e-4f);
}

/// The widest swing of a hanging strand, in degrees from straight down, while the model sways 5 cm along X at 1.5 Hz,
/// at `hz` frames a second; read every 1/30 s, a time at which every rate has just drawn a frame and made a step, or
/// with `everyFrame` on every frame.
float SwayAt(int hz, bool everyFrame = false)
{
    dl::SkinModel model = Strand(0.0f, -0.5f, 0.0f);
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        sj.stiffness = 1.0f;
        sj.gravityPower = 1.0f;
    }
    dl::SpringBones springs;
    std::vector<dl::Affine> turns;
    float widest = 0.0f;
    for (int frame = 1; frame <= hz * 3; ++frame)
    {
        const float seconds = static_cast<float>(frame) / static_cast<float>(hz);
        const float x = 0.05f * std::sin(2.0f * 3.14159265f * 1.5f * seconds);
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, At(x, 0.0f, 0.0f), 1.0f / static_cast<float>(hz));
        if (frame > hz && (everyFrame || frame % (hz / 30) == 0)) // after the first second
        {
            float tail[3];
            float joint[3];
            TailOf(model, turns, At(x, 0.0f, 0.0f), 1, tail);
            JointOf(model, turns, At(x, 0.0f, 0.0f), 1, joint);
            widest = std::max(widest, std::atan2(std::fabs(tail[0] - joint[0]), joint[1] - tail[1]) * 57.29578f);
        }
    }
    return widest;
}

void TestSwayFrameRate()
{
    // a moving body swings the strand as far at 30, 60 and 240 frames a second: each fixed step reads the body where
    // it was at that step's time within the frame
    const float at60 = SwayAt(60);
    const float at30 = SwayAt(30);
    const float at240 = SwayAt(240);
    CHECK(at60 > 1.0f); // it swung
    CHECK(Near(at30, at60, 0.05f) && Near(at240, at60, 0.05f));
    // and on the frames between the steps at 240: each draws the tail on its way to the next step
    CHECK(Near(SwayAt(240, true), at60, 0.05f));
}

dl::Affine TurnY(float degrees)
{
    const float up[3] = {0.0f, 1.0f, 0.0f};
    return dl::RotationAxis(up, degrees * 0.0174532925f);
}

void TestFrames()
{
    // joint 1 turned 45 degrees round Z at rest, so its bone along its own +X points up and out; its parent, the root,
    // turned 30 degrees round X by the pose; the model turned 90 degrees round Y, tipped 40 degrees round X (a fall,
    // a slope) and moved: gravity, in the world's axes, still hangs the bone straight down under the joint, its length
    // kept. Gravity read in the model's axes would hang it along the model's tipped down, a pose read without the
    // parent's turn would swing it from where the joint would be at rest
    dl::SkinModel model = Strand(0.5f, 0.0f, 0.0f);
    const float z[3] = {0.0f, 0.0f, 1.0f};
    model.joints[1].localBind = dl::RotationAxis(z, 0.7853982f);
    model.joints[1].localBind.m[3][1] = 2.0f;
    const std::vector<dl::Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < rest.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        sj.gravityPower = 1.0f;
    }
    const float x[3] = {1.0f, 0.0f, 0.0f};
    dl::Affine world = dl::Compose(TurnY(90.0f), dl::RotationAxis(x, 0.6981317f));
    world.m[3][0] = 5.0f;
    world.m[3][2] = 3.0f;
    dl::SpringBones springs;
    std::vector<dl::Affine> turns;
    for (int frame = 0; frame < 600; ++frame)
    {
        turns.assign(model.joints.size(), dl::Affine{});
        turns[0] = dl::RotationAxis(x, 0.5235988f);
        springs.Update(model, turns, world, kDt);
    }
    float tail[3];
    float joint[3];
    TailOf(model, turns, world, 1, tail);
    JointOf(model, turns, world, 1, joint);
    CHECK(Near(Distance(tail, joint), 0.5f, 1.0e-3f));
    CHECK(Near(tail[0], joint[0], 0.05f) && Near(tail[2], joint[2], 0.05f) && tail[1] < joint[1] - 0.45f);
}

void TestChainOrder()
{
    // the same strand twice: one chain over joints 1 and 2, and two chains, joint 2's listed before joint 1's
    dl::SkinModel whole = Strand(0.5f, 0.0f, 0.0f);
    for (dl::SkinSpringJoint& sj : whole.springs[0].joints)
    {
        sj.gravityPower = 1.0f;
    }
    dl::SkinModel split = whole;
    split.springs.assign(2, whole.springs[0]);
    split.springs[0].joints.erase(split.springs[0].joints.begin()); // joint 2 only
    split.springs[1].joints.pop_back();                             // joint 1 only
    dl::SpringBones one;
    dl::SpringBones two;
    std::vector<dl::Affine> turnsOne;
    std::vector<dl::Affine> turnsTwo;
    float worst = 0.0f;
    for (int frame = 0; frame < 120; ++frame)
    {
        turnsOne.assign(whole.joints.size(), dl::Affine{});
        turnsTwo.assign(split.joints.size(), dl::Affine{});
        one.Update(whole, turnsOne, dl::Affine{}, kDt);
        two.Update(split, turnsTwo, dl::Affine{}, kDt);
        float a[3];
        float b[3];
        TailOf(whole, turnsOne, dl::Affine{}, 2, a);
        TailOf(split, turnsTwo, dl::Affine{}, 2, b);
        worst = std::max(worst, Distance(a, b));
    }
    CHECK(worst < 1.0e-4f);
}

void TestStillAndBroken()
{
    dl::SkinModel model = Strand(0.5f, 0.0f, 0.0f);
    for (dl::SkinSpringJoint& sj : model.springs[0].joints)
    {
        sj.gravityPower = 1.0f;
        sj.drag = 0.0f; // no loss: a tail in motion would go on moving as long as there are frames
    }
    dl::SpringBones springs;
    std::vector<dl::Affine> turns;
    for (int frame = 0; frame < 10; ++frame) // falling
    {
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, dl::Affine{}, kDt);
    }
    float before[3];
    float after[3];
    TailOf(model, turns, dl::Affine{}, 1, before);
    for (int frame = 0; frame < 10; ++frame) // time stands still
    {
        turns.assign(model.joints.size(), dl::Affine{});
        springs.Update(model, turns, dl::Affine{}, 0.0f);
    }
    TailOf(model, turns, dl::Affine{}, 1, after);
    CHECK(Distance(before, after) < 1.0e-5f);
    // a pose not a number for one frame, then whole again: the tails start again at rest
    turns.assign(model.joints.size(), dl::Affine{});
    turns[0].m[3][1] = std::nanf("");
    springs.Update(model, turns, dl::Affine{}, kDt);
    turns.assign(model.joints.size(), dl::Affine{});
    springs.Update(model, turns, dl::Affine{}, kDt);
    TailOf(model, turns, dl::Affine{}, 1, after);
    // back at rest, out along +X, but for one step of gravity (it had fallen most of its length before)
    CHECK(std::isfinite(after[0]) && Near(after[0], 0.5f, 0.03f) && Near(after[1], 2.0f, 0.03f));
}

void TestStoppedTime()
{
    const dl::SkinModel model = Strand(0.5f, 0.0f, 0.0f);
    for (const float step : {0.0f, 1.0e-12f, 1.0e-8f, 1.0e-5f, 1.0e-3f})
    {
        dl::SpringBones springs;
        const float times[] = {kDt, kDt, step, step, kDt, 0.0f, step, kDt, kDt};
        float at = 0.0f;
        for (const float dt : times)
        {
            at += 0.1f; // the body goes on, whatever the time does
            std::vector<dl::Affine> turns(model.joints.size());
            springs.Update(model, turns, At(0.3f * at, 0.0f, at), dt);
            CHECK(dl::FitToDraw(&turns.front().m[0][0], 12 * turns.size()));
        }
    }
}

} // namespace

int main()
{
    TestRest();
    TestGravityAndStiffness();
    TestCollider();
    TestCone();
    TestOverlap();
    TestCapsuleSlide();
    TestInertiaAndJump();
    TestCentre();
    TestBodysWay();
    TestTurnBack();
    TestFrameRate();
    TestSwayFrameRate();
    TestFrames();
    TestChainOrder();
    TestStillAndBroken();
    TestStoppedTime();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
