// test_clipstates.cpp - tests of what the traveller shows (src/render/ClipStates.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_clipstates.cpp src/render/ClipStates.cpp src/render/MotionGraph.cpp
//       src/render/SkinClip.cpp src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_clipstates
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only clipstates
// What is checked, with the shipped graph (data/motion/player.graph) and clips built in memory. The ways: a jump goes into
// the air at once and from the foot the gait has behind, a fall only after a moment (a frame off the ground at the lip of a
// step does not); the ground after the air is a landing: in motion the gait's, which ends when its weight has died away, at
// rest a clip of its own, which keys or a jump cut short. From the top of its arc each leap comes down in a clip with the
// foot it lands on; a longer drop goes back to the fall. At a run's speed the landing after it has a clip too, by the
// metres moved, which hands its next foot to the gait and gives way to a stop, a turn back, a jump or a squat; slow or from
// high up it is the gait's. The fades: a change shows one frame on from the pose shown before it (no pop), half way the pose is half way,
// at the end the new node's pose; a change in the middle of a fade starts from what was shown then; the IK's weight and
// the landing's dip fade the same way. A clip played once starts at its sync frame and holds its last. A brake from a run
// shows one of four stops by the gait's quarter, at the frame with as far to go as the body (never back), plays on by time
// once the body is still and gives way at its end or to keys; a slow brake and a brake longer than the clip stay the gait.
// A start comes only from a stand at a running pace, with the leg stood on, goes by the metres moved and hands its landing
// foot to the gait. A turn shows the clip's heading over the drawn one, ends facing back and is cancelled by letting go. A
// still body changes legs when told to. A graph naming a clip that is not there is refused. TurnFigure turns the figure
// round the model's up after the pose; the air's pose goes from the leap to the fall by the vertical speed, with no rise.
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
    p.side = -radians;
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
    in.cycle = 0.3f; // as a figure standing on its left leg
    return in;
}

// the ground under a body that comes down moving
MotionInput Running(float dt)
{
    MotionInput in = Ground(dt);
    in.speed = 2.0f;
    in.wishSpeed = 2.0f;
    return in;
}

MotionInput Off(float dt, bool jumping)
{
    MotionInput in;
    in.grounded = false;
    in.jumping = jumping;
    in.cycle = 0.3f;
    in.dt = dt;
    return in;
}

// a move of `frames` frames at 10 fps going ahead `step` metres a frame up to `most` and turning `turn` a frame
dl::SkinClip Move(const std::string& name, int frames, float step, float most, float turn)
{
    dl::SkinClip clip;
    clip.name = name;
    clip.frames = frames;
    clip.fps = 10.0f;
    for (int f = 0; f < frames; ++f)
    {
        clip.rise.push_back(0.0f);
        clip.side.push_back(0.0f);
        clip.travel.push_back(std::fmin(step * static_cast<float>(f), most));
        clip.heading.push_back(turn * static_cast<float>(f));
    }
    return clip;
}

/// The shipped graph on clips built in memory: a stop goes 0.8 m by frame 8 and is still to frame 10, a start 1 m in 10
/// frames, a landing in the run 1.4 m in 10, a turn half a circle in 10.
struct Figure
{
    dl::ClipGait gait;
    dl::ClipStates states;

    Figure()
    {
        std::vector<dl::SkinClip> clips;
        for (const std::string side : {"_l", "_r"})
        {
            const float sign = side == "_l" ? -1.0f : 1.0f;
            clips.push_back(Move("idle" + side, 10, 0.0f, 0.0f, 0.0f));
            clips.push_back(Move("start" + side, 11, 0.1f, 1.0f, 0.0f));
            clips.push_back(Move("stop" + side, 11, 0.1f, 0.8f, 0.0f));
            clips.push_back(Move("stop_pass" + side, 11, 0.1f, 0.8f, 0.0f));
            clips.push_back(Move("turn" + side, 11, 0.0f, 0.0f, sign * 0.314159265f));
            clips.push_back(Move("shift" + side, 11, 0.0f, 0.0f, 0.0f));
            clips.push_back(Move("jump" + side, 6, 0.0f, 0.0f, 0.0f));
            clips.push_back(Move("jump_reach" + side, 4, 0.0f, 0.0f, 0.0f));
            clips.push_back(Move("land_run" + side, 11, 0.14f, 1.4f, 0.0f));
        }
        clips.push_back(Move("squat", 5, 0.0f, 0.0f, 0.0f));
        clips.push_back(Move("squat_low", 5, 0.0f, 0.0f, 0.0f));
        clips.push_back(Move("jump_up", 6, 0.0f, 0.0f, 0.0f));
        clips.push_back(Move("jump_down", 4, 0.0f, 0.0f, 0.0f));
        clips.push_back(Move("land", 7, 0.0f, 0.0f, 0.0f));
        clips.push_back(Move("land_deep", 9, 0.0f, 0.0f, 0.0f));
        clips.push_back(Move("walk", 10, 0.0f, 0.0f, 0.0f));
        clips.back().loopMetres = 1.0f;
        clips.push_back(Move("run", 6, 0.0f, 0.0f, 0.0f));
        clips.back().loopMetres = 2.4f;
        std::string error;
        dl::MotionGraph graph;
        CHECK(gait.Set(dl::SkinModel{}, std::move(clips), error));
        CHECK(graph.Read("data/motion/player.graph", error) && states.Set(graph, gait, error));
        if (!error.empty())
        {
            std::printf("  %s\n", error.c_str());
        }
    }
    Figure(const Figure&) = delete; // the states point into the gait's clips
    Figure& operator=(const Figure&) = delete;
    bool Shows(const char* node) const { return states.Node().name == node; }
};

// a frame on the ground at a run's speed: the leap after it is a run's (in the air the speed on the ground reads 0)
void RunOneFrame(Figure& f)
{
    MotionInput in = Ground(0.016f);
    in.speed = 4.0f;
    in.wishSpeed = 2.0f; // (too little for a start)
    CHECK(!f.states.Update(in) && f.Shows("ground"));
}

void TestTransitions()
{
    Figure f;
    dl::ClipStates& states = f.states;
    CHECK(f.Shows("ground"));
    // a fall: off the ground for less than 0.12 s stays on the ground, then goes into the air
    CHECK(!states.Update(Off(0.05f, false)));
    CHECK(!states.Update(Ground(0.016f)));
    CHECK(!states.Update(Off(0.11f, false)));
    CHECK(f.Shows("ground")); // the time off the ground started again
    CHECK(states.Update(Off(0.02f, false)));
    CHECK(f.Shows("jump_l"));
    // the ground after the air: a landing, faded in over the shorter time, the gait at the foot let down
    CHECK(states.Update(Running(0.016f)) && f.Shows("landing"));
    float phase = 0.0f;
    float metres = 1.0f;
    CHECK(states.TakePhase(phase, metres) && Near(phase, 0.5f) && Near(metres, 0.0f));
    CHECK(!states.TakePhase(phase, metres)); // once
    MotionInput landing = Running(0.03f);
    landing.landWeight = 0.6f;
    states.Update(landing);
    CHECK(Near(states.Fade(), 0.5f));
    states.Update(landing);
    CHECK(f.Shows("landing")); // it lasts while the landing weight is there
    landing.landWeight = 0.025f;
    CHECK(states.Update(landing) && f.Shows("ground"));
    // a jump goes into the air at once, from the foot the gait has behind
    Figure leap;
    MotionInput off = Off(0.016f, true);
    off.cycle = 0.7f; // the right foot behind
    RunOneFrame(leap);
    CHECK(leap.states.Update(off) && leap.Shows("jump_r"));
    CHECK(Near(leap.states.AirSeconds(), 0.016f));
    Figure spot; // from standing, both legs push
    CHECK(spot.states.Update(off) && spot.Shows("jump_up"));
    Figure bends; // .. after the knees have bent; without the jump the figure is back in its stand
    MotionInput down = Ground(0.016f);
    down.squatting = true;
    CHECK(bends.states.Update(down) && bends.Shows("squat"));
    CHECK(bends.states.Update(off) && bends.Shows("jump_up"));
    Figure stays;
    CHECK(stays.states.Update(down) && stays.states.Update(Ground(0.016f)) && stays.Shows("ground"));
}

/// `f` jumped out of a stand and come down at rest from a drop of the landing weight `weight`.
void LandAtRest(Figure& f, float weight)
{
    CHECK(f.states.Update(Off(0.1f, true)) && f.Shows("jump_up"));
    CHECK(!f.states.Update(Off(0.1f, true)));
    CHECK(f.states.Update(Off(0.1f, true)) && f.Shows("jump_down")); // past the top of the arc
    MotionInput in = Ground(0.016f);
    in.landWeight = weight;
    CHECK(f.states.Update(in));
}

void TestLandingAtRest()
{
    Figure f; // the clip to its end, whatever becomes of the weight, then the stand on the left leg
    LandAtRest(f, 0.63f);
    CHECK(f.Shows("land") && f.states.Node().stance == 0);
    CHECK(Near(f.states.IkWeight(), 0.0f)); // the feet of the air, going over to the ground
    CHECK(Near(f.states.Dip(1.0f), 0.0f));  // the clip bends the knees itself
    CHECK(!f.states.Update(Ground(0.59f)) && f.Shows("land"));
    CHECK(!f.states.Update(Ground(0.02f)) && Near(f.states.IkWeight(), 1.0f));
    CHECK(f.states.Update(Ground(0.016f)) && f.Shows("ground"));
    Figure high;
    LandAtRest(high, 1.0f);
    CHECK(high.Shows("land_deep"));
    Figure go; // keys at a jog: it gives way to a start at once
    LandAtRest(go, 0.63f);
    MotionInput keys = Ground(0.016f);
    keys.wishSpeed = 4.4f;
    CHECK(go.states.Update(keys) && go.Shows("start_l"));
    Figure stroll; // .. at a stroll to the gaits
    LandAtRest(stroll, 0.63f);
    keys.wishSpeed = 0.85f;
    CHECK(stroll.states.Update(keys) && stroll.Shows("ground"));
    Figure held; // keys held as she comes down: no clip at rest
    held.states.Update(Off(0.1f, true));
    CHECK(held.states.Update(keys) && held.Shows("landing"));
    Figure again; // the knees are bent already: they stay so for the next jump
    LandAtRest(again, 0.63f);
    MotionInput down = Ground(0.016f);
    down.squatting = true;
    CHECK(again.states.Update(down) && again.Shows("squat_low"));
    CHECK(again.states.Update(Off(0.016f, true)) && again.Shows("jump_up"));
}

void TestComingDown()
{
    // out of a run the foot in front stays in front: the leap from the right lands on the left, at 0 of the gait
    for (const bool right : {false, true})
    {
        Figure f;
        MotionInput off = Off(0.1f, true);
        off.cycle = right ? 0.7f : 0.3f;
        RunOneFrame(f);
        f.states.Update(off);
        f.states.Update(off);
        CHECK(f.states.Update(off) && f.Shows(right ? "jump_reach_r" : "jump_reach_l"));
        f.states.Update(off);
        CHECK(!f.states.Update(off)); // 0.5 s: still coming down; IK off
        CHECK(Near(f.states.IkWeight(), 0.0f));
        f.states.Update(off);
        CHECK(f.states.Update(Running(0.016f)) && f.Shows("landing"));
        float phase = -1.0f;
        float metres = 1.0f;
        CHECK(f.states.TakePhase(phase, metres) && Near(phase, right ? 0.0f : 0.5f) && Near(metres, 0.0f));
    }
    Figure drop; // a longer way down: the fall again, and no way back from it
    drop.states.Update(Off(0.1f, true));
    drop.states.Update(Off(0.2f, true));
    CHECK(drop.Shows("jump_down"));
    CHECK(drop.states.Update(Off(0.61f, true)) && drop.Shows("jump_up"));
    CHECK(!drop.states.Update(Off(0.1f, true)) && drop.Shows("jump_up"));
}

/// `f` jumped out of a run off the leg `right`, over the top of the arc and down to the frame before the ground.
void LeapAndReach(Figure& f, bool right)
{
    MotionInput off = Off(0.1f, true);
    off.cycle = right ? 0.7f : 0.3f;
    RunOneFrame(f);
    for (int k = 0; k < 6; ++k)
    {
        f.states.Update(off);
    }
    CHECK(f.Shows(right ? "jump_reach_r" : "jump_reach_l"));
}

void TestLandingInTheRun()
{
    MotionInput down = Ground(0.016f); // the first frame on the ground, the keys held
    down.speed = 4.4f;
    down.wishSpeed = 4.4f;
    down.moved = 0.07f;
    down.landWeight = 0.63f;
    for (const bool right : {false, true})
    {
        Figure f;
        LeapAndReach(f, right);
        CHECK(f.states.Update(down) && f.Shows(right ? "land_run_r" : "land_run_l"));
        CHECK(Near(f.states.MoveFrame(), 0.5f, 1e-3f)); // by the metres moved
        CHECK(Near(f.states.Dip(1.0f), 0.0f));          // the clip bends the knee itself
        float phase = -1.0f;
        float metres = 1.0f;
        CHECK(f.states.TakePhase(phase, metres) && Near(phase, right ? 0.0f : 0.5f)); // the foot that lands
        MotionInput on = down;
        on.moved = 0.63f;
        CHECK(!f.states.Update(on) && Near(f.states.MoveFrame(), 5.0f, 1e-3f));
        CHECK(Near(f.states.IkWeight(), 1.0f, 0.5f));
        on.moved = 0.8f; // 0.1 m past the end: the gait goes on with the other foot, as far on
        CHECK(f.states.Update(on) && f.Shows("ground"));
        CHECK(f.states.TakePhase(phase, metres) && Near(phase, right ? 0.5f : 0.0f) && Near(metres, -0.1f, 1e-3f));
    }
    // slow, from high up or with no key held: the gait's landing
    const auto lands = [](MotionInput in)
    {
        Figure f;
        LeapAndReach(f, false);
        f.states.Update(in);
        return f.states.Node().name;
    };
    MotionInput other = down;
    other.speed = 2.0f;
    CHECK(lands(other) == "landing");
    other = down;
    other.landWeight = 1.0f;
    CHECK(lands(other) == "landing");
    other = down;
    other.wishSpeed = 0.0f;
    CHECK(lands(other) == "landing");
    // half way through it, whatever comes cuts it short at once
    const auto then = [&down](MotionInput in)
    {
        Figure f;
        LeapAndReach(f, false);
        f.states.Update(down);
        f.states.Update(in);
        return f.states.Node().name;
    };
    CHECK(then(down) == "land_run_l");
    other = down; // the keys let go: a stop when its brake fits a clip, else the gaits slow down
    other.wishSpeed = 0.0f;
    other.brakeLeft = 0.6f;
    other.cycle = 0.5f;
    CHECK(then(other) == "stop_r");
    other.brakeLeft = 0.0f;
    CHECK(then(other) == "ground");
    other = down; // the keys point back
    other.turningBack = true;
    other.cycle = 0.6f;
    CHECK(then(other) == "turn_r");
    other = Off(0.016f, true); // a jump, from the foot behind
    CHECK(then(other) == "jump_l");
    other = down;
    other.squatting = true;
    CHECK(then(other) == "squat");
    other = down; // against a wall no metres move the clip on
    other.speed = 0.5f;
    CHECK(then(other) == "ground");
}

void TestFades()
{
    Figure f;
    dl::ClipStates& states = f.states;
    const float fade = 0.08f;     // the shipped edges': into a jump
    const float landFade = 0.06f; // .. and into a landing
    const float dip = states.Settings().landingDip;
    const ClipPose a = OneTurn(0.0f);
    const ClipPose b = OneTurn(1.0f);
    const ClipPose c = OneTurn(-1.0f);
    RunOneFrame(f);
    CHECK(Near(AngleOf(states.Blend(a)), 0.0f)); // the first pose is shown as it is
    CHECK(Near(states.IkWeight(), 1.0f));
    // into the air: the first frame is already one frame on along the offset's curve, so nothing stands still for it
    const float dt = 0.008f;
    states.Update(Off(dt, true));
    const float first = AngleOf(states.Blend(b));
    CHECK(Near(first, 1.0f - dl::InertialOffset(1.0f, 0.0f, fade, dt), 1.0e-3f));
    CHECK(first > 0.001f && first < 0.1f); // a small step, no jump
    CHECK(Near(states.IkWeight(), 1.0f));
    // half way along the curve: half way (an offset at rest dies out as 1 - smootherstep, half of it at half time)
    states.Update(Off(fade * 0.5f - dt, true));
    const ClipPose half = states.Blend(b);
    CHECK(Near(AngleOf(half), 0.5f, 1.0e-3f));
    CHECK(Near(half.rise, 0.5f, 1.0e-3f) && Near(half.side, -0.5f, 1.0e-3f));
    const float ik = states.IkWeight();
    CHECK(ik > 0.5f && ik < 0.75f); // the weight's own fade is one frame behind
    // a landing in the middle: it starts from what was shown, the pose (one frame on) and the IK's weight
    states.Update(Running(dt));
    CHECK(f.Shows("landing"));
    CHECK(Near(AngleOf(states.Blend(c)), -1.0f + dl::InertialOffset(1.5f, 0.0f, landFade, dt), 1.0e-3f));
    CHECK(Near(states.IkWeight(), ik, 1.0e-3f));
    // and ends on the landing's pose with the IK on
    MotionInput landing = Running(landFade);
    landing.landWeight = 1.0f;
    states.Update(landing);
    CHECK(Near(AngleOf(states.Blend(c)), -1.0f));
    CHECK(Near(states.IkWeight(), 1.0f));
    // the dip: whole once the landing has faded in, going out with the fade into the ground
    CHECK(Near(states.Dip(1.0f), dip));
    landing.landWeight = 0.04f;
    landing.dt = 0.016f;
    states.Update(landing);
    CHECK(f.Shows("ground"));
    CHECK(Near(states.Dip(0.04f), 0.04f * dip));
    landing.dt = 0.15f;
    states.Update(landing);
    CHECK(Near(states.Dip(0.04f), 0.0f));
    // in the air the IK is off once the fade is over
    states.Update(Off(0.016f, true));
    states.Update(Off(fade, true));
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

MotionInput Moving(float speed, float dt)
{
    MotionInput in;
    in.dt = dt;
    in.speed = speed;
    return in;
}

MotionInput Braking(float speed, float left, float cycle)
{
    MotionInput in = Moving(speed, 0.1f);
    in.brakeLeft = left;
    in.cycle = cycle;
    return in;
}

void TestStop()
{
    Figure f;
    dl::ClipStates& states = f.states;
    MotionInput in = Moving(4.4f, 0.1f);
    states.Update(in);
    in.wishSpeed = 4.4f;
    CHECK(!states.Update(in) && f.Shows("ground")); // running on
    in = Braking(4.4f, 0.6f, 0.95f);                 // the left foot about to land
    CHECK(states.Update(in) && f.Shows("stop_l") && states.Node().stance == 0);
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
    CHECK(Near(states.MoveFrame(), 6.0f, 1e-3f) && f.Shows("stop_l"));
    in.dt = 0.41f; // to frame 10, the last
    states.Update(in);
    CHECK(f.Shows("stop_l"));
    CHECK(states.Update(in) && f.Shows("ground")); // the last frame shown: the idle

    // the stop by the gait's key pose nearest: a foot landing or a foot passing
    const auto shown = [](MotionInput b)
    {
        Figure other;
        other.states.Update(b);
        return other.states.Node().name;
    };
    CHECK(shown(Braking(4.4f, 0.6f, 0.05f)) == "stop_l" && shown(Braking(4.4f, 0.6f, 0.25f)) == "stop_pass_l");
    CHECK(shown(Braking(4.4f, 0.6f, 0.45f)) == "stop_r" && shown(Braking(4.4f, 0.6f, 0.80f)) == "stop_pass_r");
    CHECK(shown(Braking(2.0f, 0.3f, 0.0f)) == "ground");  // a slow brake: the gaits slow down
    CHECK(shown(Braking(6.0f, 0.96f, 0.0f)) == "ground"); // a sprint: more to go than the clip has, not yet
    CHECK(shown(Braking(5.0f, 0.79f, 0.0f)) == "stop_l"); // .. until the brake is within it

    Figure again; // keys again in the stop: the ground (the body still runs)
    again.states.Update(Braking(4.0f, 0.5f, 0.0f));
    in = Moving(4.0f, 0.016f);
    in.wishSpeed = 4.4f;
    CHECK(again.states.Update(in) && again.Shows("ground"));
}

void TestStart()
{
    Figure stroll;
    MotionInput in = Moving(0.0f, 0.016f);
    stroll.states.Update(in); // standing
    in.wishSpeed = 0.85f;     // the stroll: no start
    in.speed = 0.3f;
    CHECK(!stroll.states.Update(in) && stroll.Shows("ground"));
    Figure run;
    in = Moving(0.0f, 0.1f);
    run.states.Update(in);
    in.wishSpeed = 4.4f; // keys at a jog from a stand on the right leg
    in.speed = 0.6f;
    in.moved = 0.01f;
    in.stance = 1;
    CHECK(run.states.Update(in) && run.Shows("start_r"));
    CHECK(Near(run.states.MoveFrame(), 0.1f, 1e-3f));
    in.speed = 4.4f;
    in.moved = 0.3f;
    run.states.Update(in);
    CHECK(Near(run.states.MoveFrame(), 3.1f, 1e-3f)); // by the metres moved: 0.31 m
    in.moved = 0.8f;
    // 0.11 m past the clip's end: the gaits at once, as far on from the foot it ends on, and no frame held in between
    CHECK(run.states.Update(in) && run.Shows("ground"));
    float phase = 1.0f;
    float metres = 1.0f;
    CHECK(run.states.TakePhase(phase, metres) && Near(phase, 0.0f) && Near(metres, -0.11f, 1e-3f));
    Figure cut; // let go of half way: the gait goes on as far before that foot as the clip had to go
    in = Moving(0.0f, 0.1f);
    cut.states.Update(in);
    in.wishSpeed = 4.4f;
    in.moved = 0.6f;
    cut.states.Update(in);
    CHECK(cut.Shows("start_l"));
    in.wishSpeed = 0.0f;
    in.speed = 2.0f;
    in.moved = 0.2f; // (0.8 m of the clip's 1: not over yet)
    CHECK(cut.states.Update(in) && cut.states.TakePhase(phase, metres));
    CHECK(Near(phase, 0.5f) && Near(metres, 0.8f, 1e-3f)); // 4 frames of 0.1 s at 2 m/s
    Figure moving; // keys while still moving fast (a stop let go of): no start
    in = Moving(3.0f, 0.016f);
    moving.states.Update(in);
    in.wishSpeed = 4.4f;
    CHECK(!moving.states.Update(in) && moving.Shows("ground"));
}

void TestShift()
{
    Figure f;
    MotionInput in = Moving(0.0f, 0.1f);
    in.stance = 1;
    CHECK(!f.states.Update(in));
    in.shift = true;
    CHECK(f.states.Update(in) && f.Shows("shift_r") && f.states.Node().stance == 0); // onto the left
    in.shift = false;
    in.stance = 0;
    in.dt = 0.9f;
    CHECK(!f.states.Update(in));
    in.dt = 0.2f;
    f.states.Update(in);
    CHECK(f.states.Update(in) && f.Shows("ground"));
}

void TestTurn()
{
    Figure f;
    dl::ClipStates& states = f.states;
    MotionInput in = Moving(4.4f, 0.1f);
    in.wishSpeed = 4.4f;
    in.turningBack = true;
    in.yaw = 0.5f;
    CHECK(states.Update(in) && f.Shows("turn_l"));
    CHECK(Near(states.ExtraYaw(), 0.0f, 1e-5f)); // at first as drawn
    in.yaw = 0.5f + 3.0f; // the drawn heading has turned toward the keys at once
    in.dt = 0.4f;         // 4 frames on
    states.Update(in);
    CHECK(Near(states.MoveFrame(), 4.0f, 1e-3f));
    CHECK(Near(states.ExtraYaw(), std::remainder(0.5f - 1.25663706f - in.yaw, 6.2831853f), 1e-4f));
    in.yaw = 0.5f + 3.14159265f;
    in.dt = 0.61f;
    states.Update(in);
    CHECK(f.Shows("turn_l") && Near(states.ExtraYaw(), 0.0f, 1e-4f)); // ends facing back
    in.dt = 0.1f;
    CHECK(states.Update(in) && f.Shows("ground") && states.ExtraYaw() == 0.0f);

    Figure cancel; // letting go cancels it
    in = Moving(4.4f, 0.016f);
    in.wishSpeed = 4.4f;
    in.turningBack = true;
    in.cycle = 0.5f;
    CHECK(cancel.states.Update(in) && cancel.Shows("turn_r"));
    in.wishSpeed = 0.0f;
    in.turningBack = false;
    CHECK(cancel.states.Update(in) && cancel.Shows("ground"));
    Figure slow; // a turn back at a walk: the gaits
    in = Moving(2.0f, 0.016f);
    slow.states.Update(in);
    in.wishSpeed = 4.4f;
    in.turningBack = true;
    CHECK(!slow.states.Update(in) && slow.Shows("ground"));
}

void TestSet()
{
    dl::MotionGraph graph;
    std::string error;
    CHECK(graph.Parse("node ground clip=- clock=gait\nnode wave clip=wave clock=time\n", error));
    Figure f;
    CHECK(!f.states.Set(graph, f.gait, error) && error.find("wave") != std::string::npos);
    RunOneFrame(f);
    CHECK(f.states.Update(Off(0.016f, true)) && f.Shows("jump_l")); // the old one still there
    dl::ClipStates none; // no graph: nothing is shown and nothing breaks
    CHECK(!none.Update(Ground(0.016f)) && none.Clip() == nullptr && Near(none.IkWeight(), 1.0f));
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
    Figure f;
    f.states.Blend(OneTurn(0.0f));
    f.states.Update(Off(0.008f, true));
    CHECK(AngleOf(f.states.Blend(OneTurn(1.0f))) < 0.1f); // no jump at the change
    f.states.Update(Off(0.08f, true));
    CHECK(Near(AngleOf(f.states.Blend(OneTurn(1.0f))), 1.0f));
}

void TestAir()
{
    // the leap holds its last frame, the fall goes round; between them by the vertical speed; no rise
    dl::SkinClip leap = Move("jump_l", 2, 0.0f, 0.0f, 0.0f);
    dl::SkinClip fall = Move("fall", 2, 0.0f, 0.0f, 0.0f);
    leap.rise = {0.5f, 0.5f};
    leap.joints = fall.joints = {0};
    leap.turns = {OneTurn(0.4f).turns[0], OneTurn(0.4f).turns[0]};
    fall.turns = {OneTurn(-0.2f).turns[0], OneTurn(-0.2f).turns[0]};
    CHECK(Near(AngleOf(dl::AirPose(leap, fall, 1, 3.0f, 5.0f)), 0.4f));
    CHECK(Near(AngleOf(dl::AirPose(leap, fall, 1, 3.0f, -5.0f)), -0.2f));
    CHECK(Near(AngleOf(dl::AirPose(leap, fall, 1, 3.0f, -0.5f)), 0.1f));
    CHECK(Near(dl::AirPose(leap, fall, 1, 3.0f, 5.0f).rise, 0.0f));
}

} // namespace

int main()
{
    TestTransitions();
    TestLandingAtRest();
    TestComingDown();
    TestLandingInTheRun();
    TestFades();
    TestOnce();
    TestAir();
    TestSet();
    TestShift();
    TestStop();
    TestStart();
    TestTurn();
    TestTurnFigure();
    TestInertial();
    TestHeading();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
