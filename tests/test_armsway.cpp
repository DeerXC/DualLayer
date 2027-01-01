// test_armsway.cpp - tests of the arms' weight (src/render/ArmSway.h; no window, no GPU).
// What is checked, on two arms built in memory, held 30 degrees out from the sides: a body that stands or goes evenly leaves the
// pose as it is; in a fall both hands come up, alike on both sides, and no further than allowed; a landing throws them down and
// they come back to the pose; a brake swings them ahead and closes the elbows, whatever way the figure faces; 30, 60 and 120
// frames a second end alike; a gain of 0, a figure put elsewhere, a long frame and numbers that are none leave the pose; a model
// without arms is left alone.
// Returns 1 when a check fails.
#include "check.h"
#include "core/Finite.h"
#include "render/ArmSway.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <functional>
#include <limits>
#include <string>

namespace
{

using dl::Affine;
using dl::ClipPose;

const dl::ArmSwaySettings kWhole{1.0f, 1.7f, 0.5f}; // a free rod: more than the game shows, so its way is seen
const float kUp[3] = {0.0f, 1.0f, 0.0f};
const float kAhead[3] = {0.0f, 0.0f, 1.0f};

dl::SkinModel Figure()
{
    dl::SkinModel model;
    const auto add = [&model](const std::string& name, int parent, float x, float y) {
        dl::SkinJoint j;
        j.name = name;
        j.parent = parent;
        j.localBind.m[3][0] = x;
        j.localBind.m[3][1] = y;
        model.joints.push_back(j);
        return static_cast<int>(model.joints.size()) - 1;
    };
    const int hips = add("hips", -1, 0.0f, 0.9f);
    for (const float side : {-1.0f, 1.0f})
    {
        const std::string s = side < 0.0f ? "left" : "right";
        add(s + "Hand", add(s + "LowerArm", add(s + "UpperArm", hips, 0.1f * side, 0.4f), 0.24f * side, 0.0f), 0.22f * side, 0.0f);
    }
    std::vector<Affine> g;
    for (dl::SkinJoint& j : model.joints)
    {
        g.push_back(j.parent < 0 ? j.localBind : dl::Compose(j.localBind, g[static_cast<std::size_t>(j.parent)]));
        j.inverseBind = dl::Inverse(g.back());
    }
    return model;
}

/// Arms modelled straight out, let down to 30 degrees from the sides.
ClipPose Hanging(const dl::SkinModel& model)
{
    ClipPose p;
    p.turns.resize(model.joints.size());
    for (const bool left : {true, false})
    {
        const int j = dl::FindJoint(model, left ? "leftUpperArm" : "rightUpperArm");
        p.turns[static_cast<std::size_t>(j)] = dl::AffineToQuat(dl::RotationAxis(kAhead, left ? 1.047f : -1.047f));
    }
    return p;
}

struct Hand
{
    float x, y, z;
};

Hand Place(const dl::SkinModel& model, const ClipPose& p, const char* joint)
{
    const std::vector<Affine> g = dl::PoseGlobals(model, dl::PoseTurns(model, p, 0));
    const float* m = g[static_cast<std::size_t>(dl::FindJoint(model, joint))].m[3];
    return {m[0], m[1], m[2]};
}

/// The figure moved for `seconds` along `path` (its place at a time), facing `yaw`: the pose of the last frame.
ClipPose Moved(dl::ArmSway& sway, const dl::SkinModel& model, float seconds, int rate, float yaw,
               const std::function<Hand(float)>& path)
{
    ClipPose p;
    const float dt = 1.0f / static_cast<float>(rate);
    const int frames = static_cast<int>(std::lround(seconds * static_cast<float>(rate)));
    for (int f = 0; f <= frames; ++f)
    {
        const Hand at = path(static_cast<float>(f) * dt);
        Affine place = dl::RotationAxis(kUp, yaw);
        place.m[3][0] = at.x, place.m[3][1] = at.y, place.m[3][2] = at.z;
        p = Hanging(model);
        sway.Apply(model, p, 0, place, dt);
    }
    return p;
}

bool Same(const ClipPose& a, const ClipPose& b, float e)
{
    for (std::size_t i = 0; i < a.turns.size(); ++i)
    {
        if (std::fabs(std::fabs(a.turns[i].x * b.turns[i].x + a.turns[i].y * b.turns[i].y + a.turns[i].z * b.turns[i].z +
                                a.turns[i].w * b.turns[i].w) - 1.0f) > e)
        {
            return false;
        }
    }
    return true;
}

} // namespace

int main()
{
    const dl::SkinModel model = Figure();
    const ClipPose pose = Hanging(model);
    const Hand rest = Place(model, pose, "rightHand");
    dl::ArmSway sway;
    CHECK(!sway.Set(dl::SkinModel{}, {}));
    ClipPose none;
    sway.Apply(dl::SkinModel{}, none, 0, Affine{}, 0.016f);
    CHECK(rest.y < 1.0f);

    // even motion is none
    CHECK(sway.Set(model, kWhole));
    CHECK(Same(Moved(sway, model, 0.5f, 60, 0.0f, [](float) { return Hand{0, 0, 0}; }), pose, 1.0e-6f));
    sway.Set(model, kWhole);
    CHECK(Same(Moved(sway, model, 0.5f, 60, 0.7f, [](float t) { return Hand{3.0f * t, 1.0f * t, 2.0f * t}; }), pose, 1.0e-4f));

    // a fall lifts both hands
    const auto fall = [](float t) { return Hand{0.0f, -13.0f * t * t, 0.0f}; };
    float ends[3];
    int n = 0;
    for (const int rate : {30, 60, 120})
    {
        sway.Set(model, kWhole);
        const ClipPose p = Moved(sway, model, 0.3f, rate, 0.0f, fall);
        const Hand left = Place(model, p, "leftHand");
        const Hand right = Place(model, p, "rightHand");
        CHECK(right.y > rest.y + 0.06f && right.x > rest.x);
        CHECK(std::fabs(left.y - right.y) < 1.0e-3f && std::fabs(left.x + right.x) < 1.0e-3f);
        CHECK(sway.Away(0) <= dl::ArmSway::kFar + 1.0e-4f);
        ends[n++] = right.y;
    }
    CHECK(std::fabs(ends[0] - ends[2]) < 0.05f && std::fabs(ends[1] - ends[2]) < 0.025f);

    // the ground throws them down again, and they come to rest in the pose
    const auto land = [&](float t) { return fall(std::min(t, 0.3f)); };
    sway.Set(model, kWhole);
    const float up = Place(model, Moved(sway, model, 0.3f, 60, 0.0f, land), "rightHand").y;
    sway.Set(model, kWhole);
    CHECK(Place(model, Moved(sway, model, 0.4f, 60, 0.0f, land), "rightHand").y < up - 0.05f);
    sway.Set(model, kWhole);
    CHECK(Same(Moved(sway, model, 2.5f, 60, 0.0f, land), pose, 1.0e-4f));

    // a brake from 4 m/s, facing any way: the hands go on ahead and the elbows close
    for (const float yaw : {0.0f, 1.2f, -2.5f})
    {
        const float sx = std::sin(yaw);
        const float cz = std::cos(yaw);
        const auto brake = [&](float t)
        {
            const float b = std::max(0.0f, std::min(t, 0.4f) - 0.2f);
            const float ahead = 4.0f * std::min(t, 0.4f) - 10.0f * b * b;
            return Hand{sx * ahead, 0.0f, cz * ahead};
        };
        sway.Set(model, kWhole);
        const ClipPose p = Moved(sway, model, 0.4f, 60, yaw, brake);
        CHECK(Place(model, p, "rightHand").z > 0.06f && Place(model, p, "leftHand").z > 0.06f);
        CHECK(sway.Closed(0) > 0.02f && sway.Closed(1) > 0.02f && sway.Closed(1) <= dl::ArmSway::kCloses);
    }

    // what must not move them
    sway.Set(model, {0.0f, 1.7f, 0.5f});
    CHECK(Same(Moved(sway, model, 0.3f, 60, 0.0f, fall), pose, 1.0e-6f));
    sway.Set(model, kWhole);
    Moved(sway, model, 0.3f, 60, 0.0f, fall);
    Affine far;
    far.m[3][0] = 50.0f;
    ClipPose p = pose;
    sway.Apply(model, p, 0, far, 1.0f / 60.0f);
    CHECK(Same(p, pose, 1.0e-6f));
    Moved(sway, model, 0.3f, 60, 0.0f, fall);
    p = pose;
    sway.Apply(model, p, 0, Affine{}, 1.0f);
    CHECK(Same(p, pose, 1.0e-6f));
    far.m[3][0] = std::numeric_limits<float>::quiet_NaN();
    for (int f = 0; f < 4; ++f)
    {
        p = pose;
        sway.Apply(model, p, 0, f < 2 ? far : Affine{}, 1.0f / 60.0f);
        CHECK(Same(p, pose, 1.0e-4f));
    }
    // the time of the world stands still at the shutter and comes back from next to nothing (render/LayerRipple.h TargetPace)
    for (const float step : {1.0e-12f, 1.0e-8f, 1.0e-5f, 1.0e-3f})
    {
        sway.Set(model, kWhole);
        float at = 0.0f;
        for (const float dt : {0.016f, 0.016f, step, step, 0.016f, 0.0f, step, 0.016f, 0.016f})
        {
            at += 0.1f;
            p = pose;
            Affine there;
            there.m[3][0] = at;
            sway.Apply(model, p, 0, there, dt);
            const std::vector<Affine> turns = dl::PoseTurns(model, p, 0);
            CHECK(dl::FitToDraw(&turns.front().m[0][0], 12 * turns.size()));
        }
    }
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
