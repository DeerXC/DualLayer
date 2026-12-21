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
// without clips draws the knees up while rising and lets them down while falling, with no rise. The moves: a brake
// from a run shows the stop at the frame with as far to go as the body (never back), plays on by time once the body is
// still and gives way to the ground at its end or to keys; a slow brake, a sprint's longer one and a missing clip stay
// the ground; a start comes only from a stand at a running pace and goes by the metres moved; a turn comes from keys
// pointing back at speed, shows the clip's turn stretched to half a circle as the extra heading over the drawn one,
// ends facing back and is cancelled by letting go; TurnFigure turns the figure round the model's up after the pose.
// The push: keys going down from a stand dip the hips by pushDip at the middle of pushSeconds and not at all at its
// ends, adding to the landing's dip; keys held or pressed again while moving, or a step into the air, give none.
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
    // half way through the fade: half way (an offset at rest dies out as 1 - smootherstep, half of it at half time)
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

// a move of `frames` frames at 10 fps going ahead `step` metres a frame up to `most` and turning `turn` a frame
dl::SkinClip Move(int frames, float step, float most, float turn)
{
    dl::SkinClip clip;
    clip.frames = frames;
    clip.fps = 10.0f;
    for (int f = 0; f < frames; ++f)
    {
        clip.rise.push_back(0.0f);
        clip.travel.push_back(std::fmin(step * static_cast<float>(f), most));
        clip.heading.push_back(turn * static_cast<float>(f));
    }
    return clip;
}

MotionInput Moving(float speed, float dt)
{
    MotionInput in;
    in.dt = dt;
    in.speed = speed;
    return in;
}

void TestStop()
{
    const dl::SkinClip stop = Move(11, 0.1f, 0.8f, 0.0f); // 0.8 m by frame 8, then still to frame 10
    dl::ClipStates states;
    MotionInput in = Moving(4.4f, 0.1f);
    in.stop = &stop;
    in.wishSpeed = 4.4f;
    CHECK(!states.Update(in) && states.State() == MotionState::Ground); // running on
    in.wishSpeed = 0.0f;
    in.brakeLeft = 0.6f;
    CHECK(states.Update(in) && states.State() == MotionState::Stop);
    CHECK(Near(states.MoveFrame(), 2.0f, 1e-3f)); // 0.2 m of the clip's 0.8 gone: 0.6 to go, as the body
    CHECK(Near(states.IkWeight(), 1.0f));
    in.brakeLeft = 0.3f;
    states.Update(in);
    CHECK(Near(states.MoveFrame(), 5.0f, 1e-3f));
    in.brakeLeft = 0.35f; // a frame's rounding: the clip does not go back
    states.Update(in);
    CHECK(Near(states.MoveFrame(), 5.0f, 1e-3f));
    in.brakeLeft = 0.0f; // still: on by time (10 fps, 0.1 s a frame)
    in.speed = 0.0f;
    states.Update(in);
    CHECK(Near(states.MoveFrame(), 6.0f, 1e-3f) && states.State() == MotionState::Stop);
    for (int k = 0; k < 4; ++k) // to frame 10, the last
    {
        states.Update(in);
    }
    CHECK(states.State() == MotionState::Stop);
    CHECK(states.Update(in) && states.State() == MotionState::Ground); // the last frame shown: the idle

    const auto staysGround = [&stop](float speed, float left, bool withClip)
    {
        dl::ClipStates other;
        MotionInput b = Moving(speed, 0.016f);
        b.stop = withClip ? &stop : nullptr;
        b.brakeLeft = left;
        other.Update(b);
        return other.State() == MotionState::Ground;
    };
    CHECK(staysGround(2.0f, 0.3f, true));  // a slow brake: the gaits slow down
    CHECK(staysGround(6.0f, 0.96f, true)); // a sprint: more to go than the clip has, not yet
    CHECK(!staysGround(5.0f, 0.79f, true)); // .. until the brake is within it
    CHECK(staysGround(4.4f, 0.6f, false)); // no clip

    dl::ClipStates again; // keys again in the stop: the ground (the body still runs)
    in = Moving(4.0f, 0.016f);
    in.stop = &stop;
    in.brakeLeft = 0.5f;
    again.Update(in);
    in.wishSpeed = 4.4f;
    in.brakeLeft = 0.0f;
    CHECK(again.Update(in) && again.State() == MotionState::Ground);
}

void TestStart()
{
    const dl::SkinClip start = Move(11, 0.1f, 1.0f, 0.0f);
    dl::ClipStates states;
    MotionInput in = Moving(0.0f, 0.016f);
    in.start = &start;
    states.Update(in); // standing
    in.wishSpeed = 0.85f; // the stroll: no start
    in.speed = 0.3f;
    CHECK(!states.Update(in) && states.State() == MotionState::Ground);
    dl::ClipStates run;
    in.wishSpeed = 0.0f;
    in.speed = 0.0f;
    run.Update(in);
    in.wishSpeed = 4.4f; // keys at a jog from a stand
    in.speed = 0.6f;
    in.moved = 0.01f;
    CHECK(run.Update(in) && run.State() == MotionState::Start);
    CHECK(Near(run.MoveFrame(), 0.1f, 1e-3f));
    in.speed = 4.4f;
    in.moved = 0.3f;
    run.Update(in);
    CHECK(Near(run.MoveFrame(), 3.1f, 1e-3f)); // by the metres moved: 0.31 m
    in.moved = 0.8f;
    run.Update(in);
    CHECK(run.State() == MotionState::Start && run.MoveFrame() >= 10.0f);
    CHECK(run.Update(in) && run.State() == MotionState::Ground); // the clip's end: the gaits
    dl::ClipStates moving; // keys while still moving fast (a stop let go of): no start
    in = Moving(3.0f, 0.016f);
    in.start = &start;
    moving.Update(in);
    in.wishSpeed = 4.4f;
    CHECK(!moving.Update(in) && moving.State() == MotionState::Ground);
}

void TestPush()
{
    dl::ClipStates states;
    MotionInput in = Moving(0.0f, 0.02f);
    states.Update(in); // standing, no keys
    CHECK(Near(states.PushDip(), 0.0f));
    in.wishSpeed = 1.4f; // keys down: the push starts at 0
    states.Update(in);
    CHECK(Near(states.PushDip(), 0.0f));
    in.speed = 1.0f;
    for (int i = 0; i < 5; ++i)
    {
        states.Update(in); // 0.1 s: the middle of 0.2
    }
    CHECK(Near(states.PushDip(), 0.025f, 1e-4f) && Near(states.Dip(0.0f), 0.025f, 1e-4f));
    for (int i = 0; i < 5; ++i)
    {
        states.Update(in);
    }
    CHECK(Near(states.PushDip(), 0.0f)); // over
    in.wishSpeed = 0.0f; // let go while still moving, then keys again: no push
    states.Update(in);
    in.wishSpeed = 1.4f;
    states.Update(in);
    states.Update(in);
    CHECK(Near(states.PushDip(), 0.0f));
    dl::ClipStates hop; // a push cut short by leaving the ground
    in = Moving(0.0f, 0.02f);
    hop.Update(in);
    in.wishSpeed = 1.4f;
    hop.Update(in);
    hop.Update(in);
    CHECK(hop.PushDip() > 0.0f);
    in.grounded = false;
    hop.Update(in);
    CHECK(Near(hop.PushDip(), 0.0f));
}

void TestTurn()
{
    const dl::SkinClip turn = Move(15, 0.06f, 0.9f, -0.1f); // turns 1.4 radians to the left over its frames
    dl::ClipStates states;
    MotionInput in = Moving(4.4f, 0.1f);
    in.turn = &turn;
    in.wishSpeed = 4.4f;
    in.turningBack = true;
    in.yaw = 0.5f;
    CHECK(states.Update(in) && states.State() == MotionState::Turn);
    CHECK(Near(states.ExtraYaw(), 0.0f, 1e-5f)); // at first as drawn
    in.yaw = 0.5f + 3.0f; // the drawn heading has turned toward the keys at once
    in.dt = 0.7f;         // 7 frames on
    states.Update(in);
    const float stretch = 3.14159265f / 1.4f;
    const float shown = 0.5f - 0.7f * stretch;
    CHECK(Near(states.MoveFrame(), 7.0f, 1e-3f));
    CHECK(Near(states.ExtraYaw(), std::remainder(shown - in.yaw, 6.2831853f), 1e-4f));
    in.yaw = 0.5f + 3.14159265f;
    in.dt = 0.7f;
    states.Update(in);
    CHECK(states.State() == MotionState::Turn && Near(states.ExtraYaw(), 0.0f, 1e-4f)); // ends facing back
    in.dt = 0.1f;
    CHECK(states.Update(in) && states.State() == MotionState::Ground && states.ExtraYaw() == 0.0f);

    dl::ClipStates cancel; // letting go cancels it
    in = Moving(4.4f, 0.016f);
    in.turn = &turn;
    in.wishSpeed = 4.4f;
    in.turningBack = true;
    cancel.Update(in);
    in.wishSpeed = 0.0f;
    in.turningBack = false;
    CHECK(cancel.Update(in) && cancel.State() == MotionState::Ground);
    dl::ClipStates slow; // a turn back at a walk: the gaits
    in = Moving(2.0f, 0.016f);
    in.turn = &turn;
    in.wishSpeed = 4.4f;
    in.turningBack = true;
    CHECK(!slow.Update(in) && slow.State() == MotionState::Ground);
}

void TestTurnFigure()
{
    const dl::SkinModel model = Body();
    // the hips tilted 0.5 round X by the pose, then the figure turned a quarter round up: the left shoulder is
    // where the tilt put it, turned after (row vectors: v * tilt * yaw)
    const float across[3] = {1.0f, 0.0f, 0.0f};
    const float up[3] = {0.0f, 1.0f, 0.0f};
    ClipPose pose;
    pose.turns.assign(model.joints.size(), Quat{});
    pose.turns[0] = dl::AffineToQuat(dl::RotationAxis(across, 0.5f));
    dl::TurnFigure(model, pose, 0, 1.5707963f);
    const std::vector<Affine> g = dl::PoseGlobals(model, dl::PoseTurns(model, pose, 0));
    const Affine both = dl::Compose(dl::RotationAxis(across, 0.5f), dl::RotationAxis(up, 1.5707963f));
    const float v[3] = {-0.2f, 0.45f, 0.0f};
    for (int c = 0; c < 3; ++c)
    {
        const float expected = v[0] * both.m[0][c] + v[1] * both.m[1][c] + v[2] * both.m[2][c] + (c == 1 ? 1.0f : 0.0f);
        CHECK(Near(g[7].m[3][c], expected, 1e-4f));
    }
    // + turns ahead toward +X: the left hip (-X at rest) comes ahead (+Z)
    ClipPose rest;
    rest.turns.assign(model.joints.size(), Quat{});
    dl::TurnFigure(model, rest, 0, 1.5707963f);
    const std::vector<Affine> gr = dl::PoseGlobals(model, dl::PoseTurns(model, rest, 0));
    CHECK(Near(gr[1].m[3][2], 0.1f, 1e-4f) && Near(gr[1].m[3][0], 0.0f, 1e-4f));
}

void TestHeading()
{
    const float rate = 22.0f;
    const float most = 12.566f; // 720 degrees a second
    // a small error closes as the exponential (no cap)
    CHECK(Near(dl::TurnHeading(0.0f, 0.1f, 0.016f, rate, most), 0.1f * (1.0f - std::exp(-rate * 0.016f))));
    // a right angle: at most 720 degrees a second, so 0.2 rad in a frame, and within 0.1 rad of it in about 0.15 s
    CHECK(Near(dl::TurnHeading(0.0f, 1.5708f, 0.016f, rate, most), most * 0.016f));
    float yaw = 0.0f;
    int frames = 0;
    while (std::fabs(yaw - 1.5708f) > 0.1f && frames < 100)
    {
        yaw = dl::TurnHeading(yaw, 1.5708f, 1.0f / 60.0f, rate, most);
        ++frames;
    }
    CHECK(frames >= 8 && frames <= 11);
    // the shorter way round, across half a circle
    CHECK(dl::TurnHeading(3.0f, -3.0f, 0.016f, rate, most) > 3.0f);
}

void TestInertial()
{
    const float t1 = 0.15f;
    // at rest: from x0 to 0 in t1, never past 0, and at half time half (1 - smootherstep)
    CHECK(Near(dl::InertialOffset(0.8f, 0.0f, t1, 0.0f), 0.8f));
    CHECK(Near(dl::InertialOffset(0.8f, 0.0f, t1, 0.5f * t1), 0.4f));
    CHECK(Near(dl::InertialOffset(0.8f, 0.0f, t1, t1), 0.0f));
    CHECK(Near(dl::InertialOffset(-0.8f, 0.0f, t1, 0.5f * t1), -0.4f)); // either sign
    float last = 0.8f;
    bool down = true;
    for (int k = 1; k <= 30; ++k)
    {
        const float x = dl::InertialOffset(0.8f, -2.0f, t1, t1 * static_cast<float>(k) / 30.0f);
        down = down && x <= last + 1.0e-6f && x >= -1.0e-6f;
        last = x;
    }
    CHECK(down); // moving toward 0 already: down all the way, no overshoot
    // it starts at the speed the offset had
    const float h = 1.0e-3f;
    CHECK(Near((dl::InertialOffset(0.8f, -2.0f, t1, h) - 0.8f) / h, -2.0f, 0.05f));
    // a speed away from 0 is taken as none; a fast one toward 0 ends it sooner (by -5 x0 / v0)
    CHECK(Near(dl::InertialOffset(0.8f, 3.0f, t1, 0.5f * t1), 0.4f));
    CHECK(Near(dl::InertialOffset(0.1f, -10.0f, t1, 0.05f), 0.0f));
    // the pose: the new state is shown at once with the offset; the joint is where it was, then on the new pose
    dl::ClipStates states;
    states.Blend(OneTurn(0.0f));
    states.Update(Off(0.016f, true));
    CHECK(Near(AngleOf(states.Blend(OneTurn(1.0f))), 0.0f)); // no jump at the change
    states.Update(Off(states.Settings().fadeSeconds, true));
    CHECK(Near(AngleOf(states.Blend(OneTurn(1.0f))), 1.0f));
}

void TestCrouch()
{
    dl::ClipPose pose;
    pose.rise = -0.24f;
    dl::ShallowCrouch(pose, 0.5f);
    CHECK(Near(pose.rise, -0.12f) && Near(pose.lift, 0.12f));
    dl::ClipPose up; // over the rest height: as it was
    up.rise = 0.03f;
    dl::ShallowCrouch(up, 0.5f);
    CHECK(Near(up.rise, 0.03f) && Near(up.lift, 0.0f));
    dl::ClipPose all;
    all.rise = -0.2f;
    dl::ShallowCrouch(all, 1.0f);
    CHECK(Near(all.rise, -0.2f) && Near(all.lift, 0.0f));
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
    TestStop();
    TestStart();
    TestPush();
    TestTurn();
    TestTurnFigure();
    TestCrouch();
    TestInertial();
    TestHeading();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
