#pragma once

// ClipStates.h - the traveller's states of motion over the clips (docs/DESIGN.md 6.7, Motion in layers): on the
//                ground, in the air, landing, clambering, and the moves between paces: a start, a stop, a turn back.
//                Plain data and maths: no Direct3D, tested without a window (tests/test_clipstates.cpp); app/Gpu asks
//                it which pose to show each frame.
// States:  Ground  the speed blend of the gaits (render/SkinClip.h ClipGait).
//          Air     the jump clip while rising, the fall clip while falling, mixed by the vertical speed; without those
//                  clips a pose built in code (AirPose). Entered at once by a jump, by a fall only after `airDelay`, so
//                  the few frames off the ground at the lip of a step do not pull the body into the air pose.
//          Landing the ground's pose with the hips sunk by the body's landing weight (Player::LandWeight); the foot IK
//                  keeps the feet on the floor, so the knees bend. Back to Ground when the weight has died away.
//          Clamber a pose built in code (arms reaching up and forward, a knee raised) while Player::Clambering; the
//                  hands on the edge are step 4's hand IK.
//          Stop    the stop clip, matched by distance: the body brakes in a fixed time (Player::BrakeLeft), so the
//                  metres left are known each frame, and the clip shows the frame that has as far to go to its end
//                  (its travel, tools/skin/clips.py). The feet then stay where the clip plants them. When the body is
//                  still, the clip plays on by time to its end; then the ground (the idle). Only from stopFromSpeed:
//                  a slower brake is the gaits slowing down. Keys again end it.
//          Start   the start clip from a stand, its frame found by the metres moved since the keys went down, then
//                  the gaits. Only for a pace of startToSpeed or more (not the stroll). Keys let go end it.
//          Turn    the turn clip, by time, when the keys point back from turnFromSpeed or more. The clip's own turn
//                  (its heading, taken out of its pose by the cooker) is stretched to half a circle and the figure
//                  is shown at the heading it had at the start plus that turn: ExtraYaw is the difference from the
//                  heading TownSession draws at, which turns at once toward the keys. Keys let go cancel it.
//                  Every move without its clip stays the ground.
// Fades:   every change of state is an inertialization: the new state's pose is shown at once, plus the offset from it
//          to what was shown at the change, and that offset dies out over `fadeSeconds` (a landing over the shorter
//          `landFadeSeconds`, as an impact is quick) along InertialOffset, a curve that starts at the offset with the
//          speed it was changing at and ends at rest. The old pose is no longer sampled: the new one plays from its
//          first frame, and a change in the middle of a fade takes its offset from what was shown, so nothing ever
//          jumps. The foot IK's weight fades in the same time (on in Ground and Landing, off in the air and in a
//          clamber).
#include "render/SkinClip.h"

namespace dl
{

enum class MotionState
{
    Ground,
    Air,
    Landing,
    Clamber,
    Stop,
    Start,
    Turn,
};

/// What the body says this frame (scene/Player.h).
struct MotionInput
{
    bool grounded = true;
    bool jumping = false;     ///< left the ground by a jump (Player::Jumping)
    bool clambering = false;  ///< pulling itself onto a ledge or hanging from a grip (Player::Clambering)
    float landWeight = 0.0f;  ///< 0 .. 1 (Player::LandWeight)
    float dt = 0.0f;          ///< UNITS: seconds
    // the moves (a clip left nullptr: that move is never shown)
    float speed = 0.0f;       ///< UNITS: m/s on the ground (Player::WalkSpeedNow)
    float moved = 0.0f;       ///< UNITS: metres moved on the ground this frame
    float wishSpeed = 0.0f;   ///< UNITS: m/s the keys ask for (Player::WishSpeed; 0: no key held)
    float brakeLeft = 0.0f;   ///< UNITS: metres the brake still takes the body (Player::BrakeLeft; 0: no brake)
    bool turningBack = false; ///< the brake is the keys pointing back (Player::TurningBack)
    float yaw = 0.0f;         ///< UNITS: radians: the heading the figure is drawn at
    const SkinClip* start = nullptr;
    const SkinClip* stop = nullptr;
    const SkinClip* turn = nullptr;
};

struct MotionSettings
{
    float fadeSeconds = 0.15f;      ///< UNITS: seconds of a cross-fade between two states
    float landFadeSeconds = 0.06f;  ///< UNITS: seconds of the fade from the air into a landing
    float airDelay = 0.12f;         ///< UNITS: seconds off the ground, without a jump, before the air pose comes
    float landEnd = 0.05f;          ///< the landing weight under which a landing is over
    float landingDip = 0.12f;       ///< UNITS: metres the hips sink at a landing weight of 1
    float stopFromSpeed = 2.5f;     ///< UNITS: m/s: a brake (keys let go) from this speed or more shows the stop
    float startToSpeed = 2.5f;      ///< UNITS: m/s: keys asking for this pace or more from a stand show the start
    float startStill = 0.8f;        ///< UNITS: m/s: the body stands, for a start, under this speed
    float turnFromSpeed = 3.0f;     ///< UNITS: m/s: keys pointing back from this speed or more show the turn
    float moveCrouch = 0.5f;        ///< share of a move's hips drop under their rest height that is shown (1: all)
    float pushDip = 0.025f;         ///< UNITS: metres the hips sink at most as the body sets off from a stand
    float pushSeconds = 0.2f;       ///< UNITS: seconds of that dip, down and up again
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
    /// The frame of the move shown (Stop, Start, Turn): its clip is sampled there (SampleClipAt).
    float MoveFrame() const { return m_moveFrame; }
    /// UNITS: radians: in a turn, how much further than the drawn heading (MotionInput::yaw) the figure is turned
    /// (TurnFigure); 0 in the other states.
    float ExtraYaw() const { return m_state == MotionState::Turn ? m_extraYaw : 0.0f; }

    /// The pose to show: `target` (the present state's pose) with each joint's offset from the last change, dying out
    /// along InertialOffset. The first call after a change measures the offsets (what was shown against `target`, and
    /// how fast that was changing over the frame before). The first call of all shows `target` as it is.
    ClipPose Blend(const ClipPose& target);

    /// 0 .. 1: the weight of the foot IK, faded with the states (1 on the ground and landing, 0 in the air and in a
    /// clamber).
    float IkWeight() const;

    /// UNITS: metres the hips sink this frame: the landing weight times landingDip, in a landing only, faded in with it,
    /// plus the push's.
    float Dip(float landWeight) const;
    /// UNITS: metres the hips sink this frame for the push: keys going down while the body stands on the ground start
    /// pushDip sin^2(pi t / pushSeconds), t the seconds since; 0 at its start and end, with no speed there either.
    /// WHY a dip with the move and not before it: an anticipation drawn before the action would hold the body back
    /// after the keys, and the body moves at once (scene/Player.h); the knees bend into the push-off instead, the
    /// weight going down as the step starts, which the eye reads as the same wind-up.
    float PushDip() const;

private:
    /// One offset of the last change: a turn of `x0` radians about `axis` (or metres, for the rise and the lift),
    /// changing at `v0` per second.
    struct Offset
    {
        float axis[3] = {1.0f, 0.0f, 0.0f};
        float x0 = 0.0f;
        float v0 = 0.0f;
    };
    void Enter(MotionState next);
    void MeasureOffsets(const ClipPose& target);
    /// The next state on the ground (the moves), from the present one.
    MotionState OnGround(const MotionInput& in) const;
    /// Moves the frame of the present move on; `entered`: the move began this frame.
    void MoveOn(const MotionInput& in, bool entered);

    MotionSettings m_s;
    MotionState m_state = MotionState::Ground;
    MotionState m_previous = MotionState::Ground; ///< the state before the last change
    float m_fade = 1.0f;
    float m_fadeSeconds = 0.15f;  ///< the length of the present fade
    float m_airSeconds = 0.0f;
    ClipPose m_shown;             ///< what Blend gave last
    ClipPose m_shownBefore;       ///< what Blend gave the frame before (the speed of the offsets)
    bool m_shownSet = false;
    bool m_offsetsDue = false;    ///< a change happened: the next Blend measures the offsets
    float m_lastDt = 0.0f;
    std::vector<Offset> m_offsets; ///< one a joint
    Offset m_riseOffset;
    Offset m_liftOffset;
    float m_ikFrom = 1.0f;        ///< the IK's weight frozen at the last change
    float m_lastSpeed = 0.0f;     ///< UNITS: m/s: MotionInput::speed of the frame before (a start is from a stand)
    float m_lastWish = 0.0f;      ///< UNITS: m/s: MotionInput::wishSpeed of the frame before (keys going down)
    float m_pushSeconds = -1.0f;  ///< UNITS: seconds since the push began; below 0: none
    float m_moveFrame = 0.0f;     ///< the frame of the present move
    float m_moveTravel = 0.0f;    ///< UNITS: metres moved since the start began
    float m_turnYaw = 0.0f;       ///< UNITS: radians: the drawn heading when the turn began
    float m_extraYaw = 0.0f;
};

/// Turns the whole figure of `pose` round the model's up through its hips by `yaw` radians (+ turns ahead, +Z, toward
/// +X, as the drawn heading): the hips' turn followed by the same turn said in their own axes at rest, so every
/// joint under them goes along. Nothing for a joint out of range.
void TurnFigure(const SkinModel& model, ClipPose& pose, int hips, float yaw);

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

/// UNITS: radians: the drawn heading `yaw` turned toward `target` over `dt` seconds: the error closes as
/// 1 - exp(-rate dt) (quick and soft at its end), but never faster than `maxRate` radians a second, so a key pressed
/// at a right angle or behind turns the figure over a few frames instead of in one. The shorter way round.
float TurnHeading(float yaw, float target, float dt, float rate, float maxRate);

/// The inertialization curve (D. Bollo, 2018): the offset, `t` seconds after a change, of one that was `x0` and changing
/// at `v0` a second, gone in `t1` seconds. A polynomial of the fifth degree x(t) = A t^5 + B t^4 + C t^3 + a0 t^2 / 2 +
/// v0 t + x0, with its value, speed and acceleration 0 at t1 (three conditions for A, B, C). A speed away from 0 is
/// taken as none (the offset never grows), a fast one toward 0 ends it sooner (t1 <= -5 x0 / v0, so it does not
/// overshoot), and a0 = (-8 v0 t1 - 20 x0) / t1^2, at least 0, starts it with no jerk. Any sign of x0.
float InertialOffset(float x0, float v0, float t1, float t);

/// A move's crouch made shallower: a hips drop under their rest height (rise < 0) is shown times `crouch`, and the
/// metres the hips were raised go into pose.lift, so the foot IK keeps the feet where the clip put them and the legs
/// straighten instead (render/FootIk.h). The moves come from athletic clips whose hips sink up to 0.25 m.
void ShallowCrouch(ClipPose& pose, float crouch);

/// The pose of a clamber, built in code: both arms up and forward, the left knee raised to step over the edge.
ClipPose ClamberPose(const SkinModel& model);

} // namespace dl
