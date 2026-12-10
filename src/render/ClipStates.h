#pragma once

// ClipStates.h - the traveller's states of motion over the clips (docs/DESIGN.md 6.7, Motion in layers): on the
//                ground, in the air, landing, clambering. Plain data and maths: no Direct3D, tested without a window
//                (tests/test_clipstates.cpp); app/Gpu asks it which pose to show each frame.
// States:  Ground  the speed blend of the gaits (render/SkinClip.h ClipGait).
//          Air     the jump clip while rising, the fall clip while falling, mixed by the vertical speed; without those
//                  clips a pose built in code (AirPose). Entered at once by a jump, by a fall only after `airDelay`, so
//                  the few frames off the ground at the lip of a step do not pull the body into the air pose.
//          Landing the ground's pose with the hips sunk by the body's landing weight (Player::LandWeight); the foot IK
//                  keeps the feet on the floor, so the knees bend. Back to Ground when the weight has died away.
//          Clamber a pose built in code (arms reaching up and forward, a knee raised) while Player::Clambering; the
//                  hands on the edge are step 4's hand IK.
// Fades:   every change of state is a cross-fade: the pose shown at the change is frozen and the new state's pose is
//          slerped in over `fadeSeconds` (a landing over the shorter `landFadeSeconds`, as an impact is quick). A change
//          in the middle of a fade freezes what was shown, so nothing ever jumps. The foot IK's weight fades the same
//          way (on in Ground and Landing, off in the air and in a clamber).
#include "render/SkinClip.h"

namespace dl
{

enum class MotionState
{
    Ground,
    Air,
    Landing,
    Clamber,
};

/// What the body says this frame (scene/Player.h).
struct MotionInput
{
    bool grounded = true;
    bool jumping = false;     ///< left the ground by a jump (Player::Jumping)
    bool clambering = false;  ///< pulling itself onto a ledge or hanging from a grip (Player::Clambering)
    float landWeight = 0.0f;  ///< 0 .. 1 (Player::LandWeight)
    float dt = 0.0f;          ///< UNITS: seconds
};

struct MotionSettings
{
    float fadeSeconds = 0.15f;      ///< UNITS: seconds of a cross-fade between two states
    float landFadeSeconds = 0.06f;  ///< UNITS: seconds of the fade from the air into a landing
    float airDelay = 0.12f;         ///< UNITS: seconds off the ground, without a jump, before the air pose comes
    float landEnd = 0.05f;          ///< the landing weight under which a landing is over
    float landingDip = 0.12f;       ///< UNITS: metres the hips sink at a landing weight of 1
};

class ClipStates
{
public:
    void SetSettings(const MotionSettings& settings) { m_s = settings; }
    const MotionSettings& Settings() const { return m_s; }

    /// Decides the state for this frame and moves the fade on by in.dt; true when the state changed (a new fade).
    bool Update(const MotionInput& in);

    MotionState State() const { return m_state; }
    /// 0 .. 1: how far the fade into the present state has come (1: over).
    float Fade() const { return m_fade; }
    /// UNITS: seconds since the feet left the ground (0 on the ground).
    float AirSeconds() const { return m_airSeconds; }

    /// The pose to show: the frozen pose of the last change slerped toward `target` (the present state's pose) by the
    /// fade. Remembers what it gave, the pose a later change freezes. The first call shows `target` as it is.
    ClipPose Blend(const ClipPose& target);

    /// 0 .. 1: the weight of the foot IK, faded with the states (1 on the ground and landing, 0 in the air and in a
    /// clamber).
    float IkWeight() const;

    /// UNITS: metres the hips sink this frame: the landing weight times landingDip, in a landing only, faded in with it.
    float Dip(float landWeight) const;

private:
    void Enter(MotionState next);

    MotionSettings m_s;
    MotionState m_state = MotionState::Ground;
    MotionState m_previous = MotionState::Ground; ///< the state before the last change
    float m_fade = 1.0f;
    float m_fadeSeconds = 0.15f;  ///< the length of the present fade
    float m_airSeconds = 0.0f;
    ClipPose m_from;              ///< frozen at the last change
    ClipPose m_shown;             ///< what Blend gave last
    bool m_shownSet = false;
    float m_ikFrom = 1.0f;        ///< the IK's weight frozen at the last change
};

/// How a pose built in code bends the limbs from the T-pose (radians). Each bone is turned from its line at rest
/// toward a direction in model space, so the side and the joints' own axes need not be known (as RelaxedPose).
struct Bend
{
    float armTurn = 1.22f;                  ///< the upper arm from its T-pose line toward armToward
    float armToward[3] = {0.0f, -1.0f, 0.0f};
    float elbow = 0.21f;                    ///< the forearm toward the front (+Z)
    float hipLeft = 0.0f;                   ///< the left thigh toward the front
    float hipRight = 0.0f;
    float kneeLeft = 0.0f;                  ///< the left shin toward the back (-Z)
    float kneeRight = 0.0f;
};

/// A pose built in code (no clip): arms and legs bent as `bend` says, the rest at rest, no rise.
ClipPose BentPose(const SkinModel& model, const Bend& bend);

/// The pose of the air: the gait's jump clip (from the take-off, `airSeconds`) while rising and its fall clip (a loop)
/// while falling, mixed by the vertical speed `vy` (m/s: all jump above +1, all fall under -2); a clip that is missing
/// is a pose built in code (knees drawn up while rising, legs reaching down while falling). No rise: the body's own
/// arc carries the height.
ClipPose AirPose(const ClipGait& gait, const SkinModel& model, float airSeconds, float vy);

/// The pose of a clamber, built in code: both arms up and forward, the left knee raised to step over the edge.
ClipPose ClamberPose(const SkinModel& model);

} // namespace dl
