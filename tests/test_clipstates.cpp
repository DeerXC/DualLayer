// test_clipstates.cpp - tests of the traveller's states of motion (src/render/ClipStates.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_clipstates.cpp src/render/ClipStates.cpp src/render/SkinClip.cpp
//       src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_clipstates
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only clipstates
// What is checked: the transitions: a jump goes into the air at once, a fall only after airDelay (a frame off the
// ground at the lip of a step does not); the ground after the air is a landing, with the shorter fade; a landing ends
// when its weight has died away; a clamber comes from any state and gives way to the ground. The fades: a change
// shows at first exactly the pose shown before it (no pop), half way the pose is half way, at the end the new state's
// pose; a change in the middle of a fade starts from what was shown then; the IK's weight fades the same way; the dip
// of a landing comes in with the landing and goes out with the fade into the ground. A clip played once starts at its
// sync frame (the take-off) and holds its last frame. The poses built in code: the
// thigh bent forward puts the knee in front, the arms turned down bring the hands below the shoulders; the air pose
// without clips draws the knees up while rising and lets them down while falling, with no rise.
// Returns 1 when a check fails.
#include "check.h"
#include "render/ClipStates.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Affine;
using dl::ClipPose;
using dl::MotionInput;
using dl::MotionState;
using dl::Quat;

bool Near(float a, float b, float tolerance = 1.0e-4f)
{
    return std::fabs(a - b) <= tolerance;
}

// a pose of one joint turned round Y by `radians`
ClipPose OneTurn(float radians)
{
    ClipPose p;
    p.turns.push_back(Quat{0.0f, std::sin(radians / 2), 0.0f, std::cos(radians / 2)});
    p.rise = radians;
    return p;
}

float AngleOf(const ClipPose& p)
{
    return 2.0f * std::atan2(p.turns[0].y, p.turns[0].w);
}

MotionInput Ground(float dt)
{
    MotionInput in;
    in.dt = dt;
    return in;
}

MotionInput Off(float dt, bool jumping)
{
    MotionInput in;
    in.grounded = false;
    in.jumping = jumping;
    in.dt = dt;
    return in;
}

void TestTransitions()
{
    dl::ClipStates states;
    const dl::MotionSettings s = states.Settings();
    CHECK(states.State() == MotionState::Ground);
    // a fall: off the ground for less than airDelay stays on the ground, then goes into the air
    CHECK(!states.Update(Off(0.05f, false)));
    CHECK(states.State() == MotionState::Ground);
    CHECK(!states.Update(Ground(0.016f)));
    CHECK(!states.Update(Off(s.airDelay * 0.9f, false)));
    CHECK(states.State() == MotionState::Ground); // the time off the ground started again
    CHECK(states.Update(Off(s.airDelay * 0.2f, false)));
    CHECK(states.State() == MotionState::Air);
    // the ground after the air: a landing, faded in over the shorter time
    CHECK(states.Update(Ground(0.016f)));
    CHECK(states.State() == MotionState::Landing);
    MotionInput landing = Ground(s.landFadeSeconds * 0.5f);
    landing.landWeight = 0.6f;
    states.Update(landing);
    CHECK(Near(states.Fade(), 0.5f));
    // it lasts while the landing weight is there
    states.Update(landing);
    CHECK(states.State() == MotionState::Landing);
    landing.landWeight = s.landEnd * 0.5f;
    CHECK(states.Update(landing));
    CHECK(states.State() == MotionState::Ground);
    // a jump goes into the air at once
    dl::ClipStates jump;
    CHECK(jump.Update(Off(0.016f, true)));
    CHECK(jump.State() == MotionState::Air);
    CHECK(Near(jump.AirSeconds(), 0.016f));
    // a clamber from any state, and the ground after it
    MotionInput climb = Off(0.016f, true);
    climb.clambering = true;
    CHECK(jump.Update(climb));
    CHECK(jump.State() == MotionState::Clamber);
    climb.grounded = true;
    CHECK(!jump.Update(climb));
    CHECK(jump.Update(Ground(0.016f)));
    CHECK(jump.State() == MotionState::Ground);
}

void TestFades()
{
    dl::ClipStates states;
    const dl::MotionSettings s = states.Settings();
    const ClipPose a = OneTurn(0.0f);
    const ClipPose b = OneTurn(1.0f);
    const ClipPose c = OneTurn(-1.0f);
    CHECK(Near(AngleOf(states.Blend(a)), 0.0f)); // the first pose is shown as it is
    CHECK(Near(states.IkWeight(), 1.0f));
    // into the air: at first the pose shown before, exactly
    states.Update(Off(0.016f, true));
    CHECK(Near(AngleOf(states.Blend(b)), 0.0f));
    CHECK(Near(states.IkWeight(), 1.0f));
    // half way through the fade: half way (the fade is eased, and eased half way is half way)
    states.Update(Off(s.fadeSeconds * 0.5f, true));
    const ClipPose half = states.Blend(b);
    CHECK(Near(AngleOf(half), 0.5f, 1.0e-3f));
    CHECK(Near(half.rise, 0.5f, 1.0e-3f));
    CHECK(Near(states.IkWeight(), 0.5f, 1.0e-3f));
    // a landing in the middle: it starts from what was shown, the pose and the IK's weight
    states.Update(Ground(0.016f));
    CHECK(states.State() == MotionState::Landing);
    CHECK(Near(AngleOf(states.Blend(c)), 0.5f, 1.0e-3f));
    CHECK(Near(states.IkWeight(), 0.5f, 1.0e-3f));
    // and ends on the landing's pose with the IK on
    MotionInput landing = Ground(s.landFadeSeconds);
    landing.landWeight = 1.0f;
    states.Update(landing);
    CHECK(Near(AngleOf(states.Blend(c)), -1.0f));
    CHECK(Near(states.IkWeight(), 1.0f));
    // the dip: whole once the landing has faded in, going out with the fade into the ground
    CHECK(Near(states.Dip(1.0f), s.landingDip));
    landing.landWeight = 0.04f;
    landing.dt = 0.016f;
    states.Update(landing);
    CHECK(states.State() == MotionState::Ground);
    CHECK(Near(states.Dip(0.04f), 0.04f * s.landingDip));
    landing.dt = s.fadeSeconds;
    states.Update(landing);
    CHECK(Near(states.Dip(0.04f), 0.0f));
    // in the air the IK is off once the fade is over
    states.Update(Off(0.016f, true));
    states.Update(Off(s.fadeSeconds, true));
    CHECK(Near(states.IkWeight(), 0.0f));
    CHECK(Near(states.Dip(1.0f), 0.0f));
}

Affine Move(float x, float y, float z)
{
    Affine a;
    a.m[3][0] = x;
    a.m[3][1] = y;
    a.m[3][2] = z;
    return a;
}

// hips, legs and arms of a VRM humanoid in a T-pose (left at -X, facing +Z)
dl::SkinModel Body()
{
    dl::SkinModel model;
    const auto add = [&model](const char* name, int parent, float x, float y, float z) {
        dl::SkinJoint j;
        j.name = name;
        j.parent = parent;
        j.localBind = Move(x, y, z);
        model.joints.push_back(j);
    };
    add("hips", -1, 0.0f, 1.0f, 0.0f);                // 0
    add("leftUpperLeg", 0, -0.1f, 0.0f, 0.0f);       // 1
    add("leftLowerLeg", 1, 0.0f, -0.45f, 0.0f);      // 2
    add("leftFoot", 2, 0.0f, -0.45f, 0.0f);          // 3
    add("rightUpperLeg", 0, 0.1f, 0.0f, 0.0f);       // 4
    add("rightLowerLeg", 4, 0.0f, -0.45f, 0.0f);     // 5
    add("rightFoot", 5, 0.0f, -0.45f, 0.0f);         // 6
    add("leftUpperArm", 0, -0.2f, 0.45f, 0.0f);      // 7
    add("leftLowerArm", 7, -0.28f, 0.0f, 0.0f);      // 8
    add("leftHand", 8, -0.25f, 0.0f, 0.0f);          // 9
    const std::vector<Affine> rest = dl::RestGlobals(model);
    for (std::size_t j = 0; j < model.joints.size(); ++j)
    {
        model.joints[j].inverseBind = dl::Inverse(rest[j]);
    }
    return model;
}

void TestOnce()
{
    // a clip of one joint turned 0, 0.1, 0.2, 0.3 round Y, starting at frame 1 (the take-off)
    dl::SkinClip clip;
    clip.frames = 4;
    clip.fps = 10.0f;
    clip.syncFrame = 1.0f;
    clip.joints = {0};
    clip.rise = {0.0f, 0.0f, 0.0f, 0.0f};
    for (int f = 0; f < 4; ++f)
    {
        clip.turns.push_back(OneTurn(0.1f * static_cast<float>(f)).turns[0]);
    }
    CHECK(Near(AngleOf(dl::SampleClipOnce(clip, 0.0f, 1)), 0.1f));   // from the take-off
    CHECK(Near(AngleOf(dl::SampleClipOnce(clip, 0.15f, 1)), 0.25f)); // slerped between frames 2 and 3
    CHECK(Near(AngleOf(dl::SampleClipOnce(clip, 9.0f, 1)), 0.3f));   // held on the last frame, not looped
}

void TestPoses()
{
    const dl::SkinModel model = Body();
    dl::Bend bend;
    bend.hipLeft = 0.8f;
    bend.kneeLeft = 1.2f;
    const std::vector<Affine> g = dl::PoseGlobals(model, dl::PoseTurns(model, dl::BentPose(model, bend), 0));
    CHECK(g[2].m[3][2] > 0.2f);              // the left knee in front
    CHECK(g[3].m[3][2] < g[2].m[3][2]);      // the shin goes back down from it
    CHECK(Near(g[5].m[3][2], 0.0f));         // the right leg straight
    CHECK(g[9].m[3][1] < g[7].m[3][1] - 0.3f); // the hand below the shoulder
    // the air without clips: the knees up while rising, let down while falling, no rise
    dl::ClipGait none; // no clips: AirPose builds the poses in code
    const ClipPose up = dl::AirPose(none, model, 0.1f, 5.0f);
    const ClipPose down = dl::AirPose(none, model, 0.5f, -5.0f);
    const std::vector<Affine> gu = dl::PoseGlobals(model, dl::PoseTurns(model, up, 0));
    const std::vector<Affine> gd = dl::PoseGlobals(model, dl::PoseTurns(model, down, 0));
    CHECK(gu[3].m[3][1] > gd[3].m[3][1] + 0.1f); // the left ankle higher while rising
    CHECK(Near(up.rise, 0.0f) && Near(down.rise, 0.0f));
    // the clamber: the arm up and forward
    const std::vector<Affine> gc = dl::PoseGlobals(model, dl::PoseTurns(model, dl::ClamberPose(model), 0));
    CHECK(gc[9].m[3][1] > gc[7].m[3][1] + 0.2f && gc[9].m[3][2] > 0.2f);
}

} // namespace

int main()
{
    TestTransitions();
    TestFades();
    TestOnce();
    TestPoses();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
