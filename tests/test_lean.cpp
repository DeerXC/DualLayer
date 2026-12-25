// test_lean.cpp - tests of the lean into turns and changes of speed (src/render/Lean.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_lean.cpp src/render/Lean.cpp src/render/SkinClip.cpp
//       src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_lean
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only lean
// What is checked: the spring comes to its target, swings past it once with a damping under 1 and not with 1, and a
// long frame lands where the spring's own solution is. On a back built in memory (hips, spine, chest, upper chest, neck, head
// straight up): a body standing or running straight does not lean; a steady turn to the right leans the top of the
// back to the right by the gain's share of atan(v w / g), a turn to the left to the left; speeding up leans forward,
// braking back; the clamp holds; a heading set after Restart is not taken for a turn; weight 0 settles upright; the
// head turns back part of the lean, so it leans less than the upper chest; the hips and a model without a spine are
// left as they were. A keyboard turn as the avatar makes it leans from its first frame, the same at 60 and 30 frames
// a second; settings out of range are clamped and the lean stays a number.
// Returns 1 when a check fails.
#include "check.h"
#include "render/Lean.h"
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

// hips 1 m up, then the back straight up: spine, chest, upper chest, neck, head (a VRM 1.0 figure faces +Z)
dl::SkinModel Back()
{
    dl::SkinModel model;
    const auto add = [&model](const char* name, int parent, float y) {
        dl::SkinJoint j;
        j.name = name;
        j.parent = parent;
        j.localBind = Move(0.0f, y, 0.0f);
        model.joints.push_back(j);
    };
    add("hips", -1, 1.0f);
    add("spine", 0, 0.1f);
    add("chest", 1, 0.15f);
    add("upperChest", 2, 0.15f);
    add("neck", 3, 0.15f);
    add("head", 4, 0.1f);
    add("headTop", 5, 0.2f); // a point over the head, to see where the head points
    const std::vector<Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < model.joints.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    return model;
}

constexpr int kHips = 0;
constexpr int kUpperChest = 3;
constexpr int kNeck = 4;
constexpr int kHead = 5;
constexpr int kTop = 6;

/// Every joint in model space for the pose with the lean put on.
std::vector<Affine> Posed(const dl::SkinModel& model, const dl::Lean& lean)
{
    dl::ClipPose pose;
    pose.turns.assign(model.joints.size(), dl::Quat{});
    lean.Apply(model, pose);
    return dl::PoseGlobals(model, dl::PoseTurns(model, pose, kHips));
}

/// The lean from upright of the line from joint a to joint b: x (to the right) and z (forward) over its length.
void Tilt(const std::vector<Affine>& g, int a, int b, float& x, float& z)
{
    const float dx = g[b].m[3][0] - g[a].m[3][0];
    const float dy = g[b].m[3][1] - g[a].m[3][1];
    const float dz = g[b].m[3][2] - g[a].m[3][2];
    const float length = std::sqrt(dx * dx + dy * dy + dz * dz);
    x = dx / length;
    z = dz / length;
}

/// Runs `seconds` of frames of 1/60 s at a speed and a turn rate (rad/s), the speed changing by `accel` m/s^2.
void Run(dl::Lean& lean, float& speed, float& yaw, float turnRate, float accel, float seconds, float weight = 1.0f)
{
    const float dt = 1.0f / 60.0f;
    for (float t = 0.0f; t < seconds; t += dt)
    {
        speed += accel * dt;
        yaw += turnRate * dt;
        lean.Update(speed, yaw, dt, weight);
    }
}

void TestSpring()
{
    dl::LeanSpring s;
    for (int i = 0; i < 300; ++i)
    {
        s.Step(1.0f, 10.0f, 0.55f, 1.0f / 60.0f);
    }
    CHECK(Near(s.x, 1.0f));
    // a damping under 1 swings past the target, 1 does not
    float most = 0.0f;
    dl::LeanSpring under;
    dl::LeanSpring critical;
    float mostCritical = 0.0f;
    for (int i = 0; i < 120; ++i)
    {
        under.Step(1.0f, 10.0f, 0.55f, 1.0f / 60.0f);
        critical.Step(1.0f, 10.0f, 1.0f, 1.0f / 60.0f);
        most = (std::max)(most, under.x);
        mostCritical = (std::max)(mostCritical, critical.x);
    }
    CHECK(most > 1.05f);
    CHECK(mostCritical <= 1.0001f);
    // one long frame of 0.25 s lands where the spring itself is then: x(t) = 1 - e^(-zeta w0 t) (cos(wd t) +
    // zeta / sqrt(1 - zeta^2) sin(wd t)), wd = w0 sqrt(1 - zeta^2), about 0.98. A single Euler step of 0.25 s would
    // put it at 6.25: the frame must be cut into short steps.
    dl::LeanSpring longFrame;
    longFrame.Step(1.0f, 10.0f, 0.55f, 0.25f);
    const float zeta = 0.55f;
    const float wd = 10.0f * std::sqrt(1.0f - zeta * zeta);
    const float exact = 1.0f - std::exp(-zeta * 10.0f * 0.25f) *
                                   (std::cos(wd * 0.25f) + zeta / std::sqrt(1.0f - zeta * zeta) * std::sin(wd * 0.25f));
    CHECK(Near(longFrame.x, exact, 2.0e-2f));
}

/// A keyboard turn as the avatar makes it (TownSession): the heading goes toward the stick by 1 - e^(-22 dt) of the
/// error each frame. Returns the most bank over `seconds` at frames of `dt`.
float KeyTurn(float turn, float dt, float seconds)
{
    dl::Lean lean;
    dl::LeanSettings settings;
    lean.SetSettings(settings);
    float yaw = 0.0f;
    float most = 0.0f;
    lean.Update(4.4f, yaw, dt, 1.0f);
    for (float t = 0.0f; t < seconds; t += dt)
    {
        yaw += (turn - yaw) * (1.0f - std::exp(-22.0f * dt));
        lean.Update(4.4f, yaw, dt, 1.0f);
        most = (std::max)(most, lean.Bank());
    }
    return most;
}

void TestKeyTurn()
{
    // a sharp turn leans from its first frame and the same at 60 and 30 frames a second (the turn above the cap is
    // counted at the cap, not dropped)
    const float at60 = KeyTurn(1.57f, 1.0f / 60.0f, 1.0f);
    const float at30 = KeyTurn(1.57f, 1.0f / 30.0f, 1.0f);
    CHECK(at60 > 0.05f);
    CHECK(Near(at60, at30, 0.25f * at60));
    // the first frame of the turn already wishes a lean into it
    dl::Lean lean;
    lean.SetSettings(dl::LeanSettings{});
    lean.Update(4.4f, 0.0f, 1.0f / 60.0f, 1.0f);
    lean.Update(4.4f, 1.57f * (1.0f - std::exp(-22.0f / 60.0f)), 1.0f / 60.0f, 1.0f);
    CHECK(lean.BankTarget() > 0.1f);
}

void TestClamped()
{
    // settings the spring cannot work with are brought into range, and the lean stays a number
    dl::LeanSettings wild;
    wild.damping = -1.0f;
    wild.frequency = 1000.0f;
    wild.bankMax = 5.0f;
    wild.headKeep = 3.0f;
    const dl::LeanSettings c = dl::Clamped(wild);
    CHECK(c.damping >= 0.0f && c.frequency <= 40.0f && c.bankMax <= 0.6f && c.headKeep <= 1.0f);
    dl::Lean lean;
    lean.SetSettings(wild);
    float speed = 4.4f;
    float yaw = 0.0f;
    Run(lean, speed, yaw, 3.0f, 0.0f, 5.0f);
    Run(lean, speed, yaw, -3.0f, -2.0f, 2.0f);
    CHECK(std::isfinite(lean.Bank()) && std::isfinite(lean.Pitch()));
    CHECK(std::fabs(lean.Bank()) < 1.0f && std::fabs(lean.Pitch()) < 1.0f);
    // a value that is not a number (the config reads "nan") takes the default, and the lean stays a number
    dl::LeanSettings nan;
    nan.damping = std::nanf("");
    nan.frequency = std::nanf("");
    nan.bankGain = std::nanf("");
    const dl::LeanSettings n = dl::Clamped(nan);
    CHECK(n.damping == dl::LeanSettings{}.damping && n.frequency == dl::LeanSettings{}.frequency);
    CHECK(n.bankGain == dl::LeanSettings{}.bankGain);
    dl::Lean nanLean;
    nanLean.SetSettings(nan);
    speed = 4.4f;
    Run(nanLean, speed, yaw, 1.0f, 0.0f, 1.0f);
    CHECK(std::isfinite(nanLean.Bank()) && std::isfinite(nanLean.Pitch()));
}

void TestBack()
{
    const dl::SkinModel model = Back();
    dl::LeanSettings settings;
    dl::Lean lean;
    CHECK(lean.Set(model, settings));
    float speed = 0.0f;
    float yaw = 0.0f;
    float x = 0.0f;
    float z = 0.0f;

    // standing, then running straight at a steady speed: no lean
    Run(lean, speed, yaw, 0.0f, 0.0f, 1.0f);
    CHECK(Near(lean.Bank(), 0.0f) && Near(lean.Pitch(), 0.0f));
    speed = 4.4f;
    lean.Update(speed, yaw, 1.0f / 60.0f, 1.0f); // the step to the speed is a start: let it settle
    Run(lean, speed, yaw, 0.0f, 0.0f, 2.0f);
    CHECK(Near(lean.Bank(), 0.0f) && Near(lean.Pitch(), 0.0f, 2.0e-3f));

    // a steady turn to the right at 1 rad/s: atan(4.4 / 9.81) times the gain, toward the right
    Run(lean, speed, yaw, 1.0f, 0.0f, 2.0f);
    const float wished = settings.bankGain * std::atan(4.4f * 1.0f / 9.81f);
    CHECK(Near(lean.BankTarget(), wished));
    CHECK(Near(lean.Bank(), wished, 2.0e-3f));
    std::vector<Affine> g = Posed(model, lean);
    Tilt(g, kHips, kUpperChest + 1, x, z);
    CHECK(x > 0.05f);                 // the top of the back to the right
    CHECK(Near(g[kHips].m[3][0], 0.0f) && Near(g[kHips].m[3][1], 1.0f)); // the hips where they were
    float headX = 0.0f;
    float headZ = 0.0f;
    Tilt(g, kHead, kTop, headX, headZ);
    CHECK(headX > 0.0f && headX < x); // the head leans with it, less
    float neckX = 0.0f;
    Tilt(g, kHips, kNeck, neckX, z);
    CHECK(neckX > 0.0f);

    // a turn to the left: to the left
    Run(lean, speed, yaw, -1.0f, 0.0f, 2.0f);
    CHECK(lean.Bank() < -0.05f);
    g = Posed(model, lean);
    Tilt(g, kHips, kUpperChest + 1, x, z);
    CHECK(x < -0.05f);

    // a sharp turn: clamped
    Run(lean, speed, yaw, 6.0f, 0.0f, 2.0f);
    CHECK(Near(lean.BankTarget(), settings.bankMax));

    // a heading set (a grip, the way back from first person) goes through Restart: no turn and no braking
    Run(lean, speed, yaw, 0.0f, 0.0f, 2.0f);
    lean.Restart();
    yaw += 3.0f;
    lean.Update(0.0f, yaw, 1.0f / 60.0f, 1.0f);
    lean.Update(0.0f, yaw, 1.0f / 60.0f, 1.0f);
    CHECK(Near(lean.BankTarget(), 0.0f) && Near(lean.PitchTarget(), 0.0f));
    CHECK(Near(lean.Bank(), 0.0f) && Near(lean.Pitch(), 0.0f));

    // speeding up leans forward, braking back
    speed = 1.0f;
    Run(lean, speed, yaw, 0.0f, 0.0f, 2.0f);
    Run(lean, speed, yaw, 0.0f, 6.0f, 0.4f);
    CHECK(lean.Pitch() > 0.02f);
    g = Posed(model, lean);
    Tilt(g, kHips, kUpperChest + 1, x, z);
    CHECK(z > 0.02f);
    Run(lean, speed, yaw, 0.0f, 0.0f, 2.0f);
    Run(lean, speed, yaw, 0.0f, -6.0f, 0.4f);
    CHECK(lean.Pitch() < -0.02f);
    g = Posed(model, lean);
    Tilt(g, kHips, kUpperChest + 1, x, z);
    CHECK(z < -0.02f);

    // weight 0 (in the air): it settles upright
    Run(lean, speed, yaw, 1.0f, 0.0f, 2.0f, 0.0f);
    CHECK(Near(lean.Bank(), 0.0f, 2.0e-3f) && Near(lean.Pitch(), 0.0f, 2.0e-3f));

    // a model with no spine: nothing is turned
    dl::SkinModel none = Back();
    none.joints[1].name = "other";
    dl::Lean noLean;
    CHECK(!noLean.Set(none, settings));
    dl::ClipPose pose;
    pose.turns.assign(none.joints.size(), dl::Quat{});
    noLean.Apply(none, pose);
    CHECK(Near(pose.turns[2].w, 1.0f));
}

} // namespace

void TestLanding()
{
    // hips sunk 15 cm and let up over 0.3 s: the back folds after them, and swings past upright once
    dl::Lean lean;
    lean.Set(Back(), dl::LeanSettings{});
    lean.Update(0.0f, 0.0f, 1.0f / 60.0f, 1.0f);
    float most = 0.0f, least = 0.0f;
    int when = 0;
    for (int f = 0; f < 90; ++f)
    {
        lean.Update(0.0f, 0.0f, 1.0f / 60.0f, 1.0f, std::fmax(0.0f, 0.15f * (1.0f - static_cast<float>(f) / 18.0f)));
        when = lean.Pitch() > most ? f : when;
        most = std::fmax(most, lean.Pitch());
        least = std::fmin(least, lean.Pitch());
    }
    CHECK(most > 0.08f && most < 0.27f);
    CHECK(when >= 5 && when <= 15);
    CHECK(least < 0.0f && least > -0.5f * most);

    // the arms, which stand out to the sides at rest and are turned down by the pose, open again: each hand goes out
    dl::SkinModel model = Back();
    for (int side = 0; side < 2; ++side)
    {
        const float out = side == 0 ? -1.0f : 1.0f; // the figure's left is -X
        dl::SkinJoint arm;
        arm.name = side == 0 ? "leftUpperArm" : "rightUpperArm";
        arm.parent = 3;
        arm.localBind = Move(0.1f * out, 0.1f, 0.0f);
        model.joints.push_back(arm);
        arm.name = side == 0 ? "leftHand" : "rightHand";
        arm.parent = static_cast<int>(model.joints.size()) - 1;
        arm.localBind = Move(0.5f * out, 0.0f, 0.0f);
        model.joints.push_back(arm);
    }
    const std::vector<Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < model.joints.size(); ++j)
    {
        model.joints[j].inverseBind = Move(-rest[j].m[3][0], -rest[j].m[3][1], -rest[j].m[3][2]);
    }
    dl::Lean lands;
    lands.Set(model, dl::LeanSettings{});
    lands.Update(0.0f, 0.0f, 1.0f / 60.0f, 1.0f);
    for (int f = 0; f < 20; ++f)
    {
        lands.Update(0.0f, 0.0f, 1.0f / 60.0f, 1.0f, 0.2f);
    }
    const float half = std::sqrt(0.5f);
    dl::ClipPose hanging;
    hanging.turns.assign(model.joints.size(), dl::Quat{});
    hanging.turns[7] = {0.0f, 0.0f, half, half};
    hanging.turns[9] = {0.0f, 0.0f, -half, half};
    const auto hand = [&model](const dl::ClipPose& pose, std::size_t j) {
        return dl::PoseGlobals(model, dl::PoseTurns(model, pose, 0))[j].m[3][0];
    };
    CHECK(Near(hand(hanging, 8), -0.1f) && Near(hand(hanging, 10), 0.1f)); // straight down
    lands.Apply(model, hanging);
    CHECK(hand(hanging, 8) < -0.15f && hand(hanging, 10) > 0.15f);
}

void TestRead()
{
    // the keys as app/Gpu.cpp reads them: each one taken, held to its range, "nan" the default
    dl::Config config;
    config.ParseString("[motion]\nlean_bank_gain = 0.8\nlean_damping = nan\nlean_frequency = 900\n");
    const dl::LeanSettings s = dl::ReadLeanSettings(config);
    CHECK(Near(s.bankGain, 0.8f) && s.damping == dl::LeanSettings{}.damping && s.frequency == 40.0f);
    // the shipped config writes every key, at the defaults of LeanSettings
    dl::Config shipped;
    if (shipped.LoadFile("config/default.ini").errors.empty())
    {
        const char* keys[] = {"lean_bank_gain", "lean_pitch_gain", "lean_bank_max", "lean_pitch_max",
                              "lean_frequency", "lean_damping", "lean_head_keep"};
        for (const char* key : keys)
        {
            CHECK(shipped.Has("motion", key));
        }
        const dl::LeanSettings r = dl::ReadLeanSettings(shipped);
        const dl::LeanSettings d;
        CHECK(Near(r.bankGain, d.bankGain) && Near(r.damping, d.damping) && Near(r.frequency, d.frequency));
    }
    else
    {
        CHECK(false); // run from the project root
    }
}

/// A turn that is left puts the head ahead of the hips to its side; with none left it comes back.
void TestAhead()
{
    const dl::SkinModel model = Back();
    dl::Lean lean;
    CHECK(lean.Set(model, dl::LeanSettings{}));
    const auto turned = [&]()
    {
        const std::vector<Affine> g = Posed(model, lean);
        return std::atan2(g[kHead].m[2][0], g[kHead].m[2][2]);
    };
    const float straight = turned();
    for (int i = 0; i < 30; ++i)
    {
        lean.Update(4.0f, 0.0f, 1.0f / 60.0f, 1.0f, 0.0f, 0.8f);
    }
    CHECK(std::fabs(lean.Ahead() - 0.28f) < 0.01f && std::fabs(turned() - straight - 0.28f) < 0.02f);
    for (int i = 0; i < 60; ++i)
    {
        lean.Update(4.0f, 0.0f, 1.0f / 60.0f, 1.0f);
    }
    CHECK(std::fabs(lean.Ahead()) < 0.01f);
}

int main()
{
    TestAhead();
    TestLanding();
    TestRead();
    TestSpring();
    TestBack();
    TestKeyTurn();
    TestClamped();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
