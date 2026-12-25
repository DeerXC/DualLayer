#pragma once

// Lean.h - the body leans into a turn and with a change of speed, over the clips (docs/DESIGN.md 6.7, Motion in
//          layers: a layer on the base, before the feet). Plain maths: no Direct3D, tested without a window
//          (tests/test_lean.cpp).
// Why:     a clip runs straight on at one speed. A body that stays upright through a sharp turn, a start or a stop
//          looks pushed about by the stick instead of moving by itself.
// Method:  every frame, from the body's speed and heading:
//          1. the accelerations. Across: a body on a curve at speed v, its heading turning at w rad/s, is pulled
//             toward the inside by v * w. Along: the change of speed over the frame.
//          2. the lean that balances them: a body leaning by theta from upright stands still against an acceleration
//             a when tan(theta) = a / g, so the wished lean is atan(a / g), times a gain (a figure is read well at
//             less than physics asks), clamped. A body speeding up leans forward, one braking leans back.
//          3. a spring with damping follows each wished lean: x'' = w0^2 (target - x) - 2 zeta w0 x', stepped by
//             semi-implicit Euler (the speed first, then the place with the new speed) in steps of at most 1/120 s,
//             so a long frame cannot make it blow up. A damping under 1 lets it swing a little past and back: the
//             sway of a body that stops.
//          4. the lean is shared over the spine, the chest and the upper chest, each turned round an axis of the
//             figure at rest: F = G0 R G0^T before the joint's turn (G0 the
//             joint at rest in model space, R the turn in model space). The neck and head turn part of it back, so
//             the eyes stay nearer level, as a runner's do.
//          5. over a landing the arms open to the sides with the fold of the back, as a body takes its balance; hanging
//             they went into the skirt over the bent thighs.
//          6. a turn goes through the body from above: the head looks the new way first, the chest follows it and the hips come
//             last, by a share of what is left to turn. Turned as one block a run looked like a figure on a disc.
//          The legs and the hips are left alone, so the foot IK that comes after keeps the feet where they were.
#include "core/Config.h"
#include "render/SkinClip.h"

namespace dl
{

struct LeanSettings
{
    float bankGain = 0.5f;     ///< share of the balancing lean shown in a turn (0: none, 1: as physics asks)
    float pitchGain = 0.3f;    ///< the same for a change of speed
    float bankMax = 0.24f;     ///< UNITS: radians, the most lean into a turn (about 14 degrees)
    float fold = 2.5f;         ///< UNITS: radians the back folds ahead for each metre a landing sinks the hips
    float open = 1.4f;         ///< UNITS: radians the arms open to the sides for each metre of that
    float pitchMax = 0.14f;    ///< UNITS: radians, the most lean forward or back (about 8 degrees)
    float frequency = 10.0f;   ///< UNITS: rad/s, how quickly the lean follows (w0 of the spring)
    float damping = 0.55f;     ///< zeta: 1 comes to rest without swinging past, less sways
    float headKeep = 0.6f;     ///< share of the lean the neck and head turn back
    float aheadGain = 0.35f;   ///< share of what is left of a turn that the head is ahead of the hips by
    float aheadMax = 0.40f;    ///< UNITS: radians, the most of it (about 23 degrees)
    float yawRateMax = 8.0f;   ///< UNITS: rad/s: the fastest turn the lean counts; a faster one counts as this
};

/// `s` with every value in a range the lean works in: gains 0 .. 2, the most lean 0 .. 0.6 rad, the frequency
/// 1 .. 40 rad/s, the damping 0 .. 2, the head's share 0 .. 1, the turn's cap 1 .. 60 rad/s; a value that is not a
/// number takes the default. WHY: the keys come from
/// the config, and a negative damping, or a frequency near 2 / (1/120 s) = 240 rad/s, makes the spring's steps grow
/// without end and puts inf or NaN into the spine; at 40 rad/s and a damping of 2 a step of 1/120 s stays stable.
LeanSettings Clamped(const LeanSettings& s);

/// The lean_* keys of [motion] in `config` over the defaults, held by Clamped (app/Gpu.cpp reads the traveller's so).
LeanSettings ReadLeanSettings(const Config& config);

/// One spring with damping that follows a target (step 3 of the header).
struct LeanSpring
{
    float x = 0.0f;  ///< where it is
    float v = 0.0f;  ///< UNITS: per second, how fast it moves

    /// Moves it on by dt seconds toward `target`: x'' = w0^2 (target - x) - 2 zeta w0 x', semi-implicit Euler.
    void Step(float target, float w0, float zeta, float dt);
};

/// The turn of joint `j` in `pose` with `r`, a turn in model space, put before it: F = G0 R G0^T, then F * turn (row
/// vectors; G0 the joint's turn at rest, so R acts in the figure's own axes as it stands at rest). Also the look layer's.
void TurnJointInModel(const std::vector<Affine>& rest, ClipPose& pose, int j, const Affine& r);

class Lean
{
public:
    /// Finds the spine, chest, upper chest, neck and head of a VRM humanoid; false when it has no spine (Apply then
    /// does nothing).
    bool Set(const SkinModel& model, const LeanSettings& settings);
    bool Ready() const { return m_spine >= 0; }
    void SetSettings(const LeanSettings& settings) { m_s = Clamped(settings); }
    /// The body was put somewhere or given a heading (a grip, a respawn, the way back from first person or flight),
    /// not moved there: the lean starts again upright and the next Update only takes the speed and heading.
    void Restart();

    /// Moves the lean on by `dt` seconds for a body at `speed` (m/s) facing `yaw` (radians, as PlacePlayerSkin: a
    /// larger yaw turns toward the figure's right). `weight` 0 .. 1 fades the wished lean (0 in the air: it settles
    /// upright). `sunk`: metres the hips are down by a landing; the back folds over them a little later, as the
    /// spring follows, and comes up past upright: the weight goes through the body from below.
    /// `left`: radians the figure still has to turn, to the right above 0: the head and the chest are ahead of the hips by a share of it.
    void Update(float speed, float yaw, float dt, float weight, float sunk = 0.0f, float left = 0.0f);

    /// Turns the spine, chest and upper chest of `pose` by the present lean, the neck and head back by part of it.
    void Apply(const SkinModel& model, ClipPose& pose) const;

    /// UNITS: radians: the present lean into a turn (positive: the top of the body toward the figure's right) and
    /// forward (positive: the head ahead of the hips).
    float Bank() const { return m_bank.x; }
    float Pitch() const { return m_pitch.x; }

    /// UNITS: radians: how far the head is turned ahead of the hips (positive: to the right).
    float Ahead() const { return m_ahead.x; }

    /// The wished leans this frame (step 2), before the springs.
    float BankTarget() const { return m_bankTarget; }
    float PitchTarget() const { return m_pitchTarget; }

private:
    LeanSettings m_s;
    int m_spine = -1;
    int m_chest = -1;
    int m_upperChest = -1;
    int m_neck = -1;
    int m_head = -1;
    int m_arms[2] = {-1, -1}; ///< the upper arms, left and right
    bool m_started = false;
    float m_lastSpeed = 0.0f;
    float m_lastYaw = 0.0f;
    float m_bankTarget = 0.0f;
    float m_pitchTarget = 0.0f;
    LeanSpring m_bank;
    LeanSpring m_pitch;
    LeanSpring m_ahead;       ///< UNITS: radians: how far the head is ahead of the hips in a turn
    LeanSpring m_aheadChest;  ///< the same of the chest: slower, two thirds of it
    LeanSpring m_open;        ///< UNITS: radians: how far the arms are opened by a landing
};

} // namespace dl
