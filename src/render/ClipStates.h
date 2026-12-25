#pragma once

// ClipStates.h - what the traveller shows each frame: the present node of the motion graph (render/MotionGraph.h), the
//                frame of its clip, and the change from what was shown before (docs/DESIGN.md 6.7; ARCHITECTURE, Skinned characters).
//                Plain data and maths: no Direct3D, tested without a window (tests/test_clipstates.cpp).
// Clocks:  a move's clip is shown at the frame that fits the body, which moves by its own rules (scene/Player.h):
//          Travel  the frame whose travel is the metres moved since the move began (a start);
//          Brake   the body brakes in a fixed time, so the metres left are known each frame and the clip shows the frame
//                  with as far to go to its end; the feet stay where the clip plants them. Once the body stands, the
//                  clip plays on by time;
//          Loop    the fall, by time and round again;
//          Time    a turn back: the clip's heading is added to the one the body had when it began (ExtraYaw is the
//                  difference from the drawn heading, which turns at once toward the keys).
// Feet:    the graph's `foot` is the gait's: the left lands at 0 of the cycle, the right at 1/2; the nearer one picks
//          the move's twin. A move that ends with a foot landing says at which phase (MotionNode::phase), and the gait
//          goes on from there (TakePhase), also when the move is left before its end.
// Changes: every change is an inertialization: the new pose is shown at once, plus the offset from it to what was shown
//          at the change, and that offset dies out over the edge's fade along InertialOffset, a curve that starts at the
//          offset with the speed it was changing at and ends at rest. The old pose is no longer sampled, and a change in
//          the middle of a fade takes its offset from what was shown, so nothing ever snaps. The foot IK's weight fades
//          in the same time.
#include "render/MotionGraph.h"
#include "render/SkinClip.h"

namespace dl
{

/// What the body says this frame (scene/Player.h).
struct MotionInput
{
    bool grounded = true;
    float landWeight = 0.0f;  ///< 0 .. 1 (Player::LandWeight)
    float dt = 0.0f;          ///< UNITS: seconds
    float speed = 0.0f;       ///< UNITS: m/s on the ground (Player::WalkSpeedNow)
    float moved = 0.0f;       ///< UNITS: metres moved on the ground this frame
    float wishSpeed = 0.0f;   ///< UNITS: m/s the keys ask for (Player::WishSpeed; 0: no key held)
    float brakeLeft = 0.0f;   ///< UNITS: metres the brake still takes the body (Player::BrakeLeft; 0: no brake)
    bool turningBack = false; ///< the brake is the keys pointing back (Player::TurningBack)
    float yaw = 0.0f;         ///< UNITS: radians: the heading the figure is drawn at
    float turn = 0.0f;        ///< UNITS: radians from that heading to the way the keys point, to the right above 0 (0: no key)
    float stair = 0.0f;       ///< -1 .. 1: how much of a stair is under the body (ClipGait::SetStair)
    float cycle = 0.0f;       ///< 0 .. 1: the gait's phase (ClipGait::Cycle)
    bool shift = false;       ///< a still body changes the leg it stands on (IdleLife::Shifts)
    int act = 0;              ///< a small thing a still body does this frame (IdleLife::ActNow; 0: none)
    float drive = 0.0f;       ///< loops done of a clip on the clock `drive`, any part of one counted (below 0 too)
    int stance = 0;           ///< the leg stood on (ClipGait::Stance)
};

struct MotionSettings
{
    float landingDip = 0.12f;       ///< UNITS: metres the hips sink at a landing weight of 1
};

class ClipStates
{
public:
    void SetSettings(const MotionSettings& settings) { m_s = settings; }
    const MotionSettings& Settings() const { return m_s; }

    /// The graph and the clips its nodes name; false, with `error`, when a node's clip is not among them. The first node
    /// is where it starts.
    bool Set(MotionGraph graph, const ClipGait& clips, std::string& error);

    /// Decides the node for this frame and moves its clock and the fade on by in.dt; true when the node changed.
    bool Update(const MotionInput& in);

    const MotionNode& Node() const { return m_graph.Nodes()[static_cast<std::size_t>(m_at)]; }
    /// The clip of the present node; nullptr: it has none.
    const SkinClip* Clip() const { return m_clips.empty() ? nullptr : m_clips[static_cast<std::size_t>(m_at)]; }
    /// 0 .. 1: how far the fade into the present node has come (1: over).
    float Fade() const { return m_fade; }
    /// Where the gait goes on after the move left this frame: true once, with the phase its clip ends at and the metres
    /// the clip still had to go (0 when it was shown to its end, below 0 when the body is past it).
    bool TakePhase(float& phase, float& metres);
    /// The frame of the present node's clip (SampleClipAt).
    float MoveFrame() const { return m_moveFrame; }
    /// UNITS: radians: in a clip that turns, how much further than the drawn heading (MotionInput::yaw) the figure is turned
    /// (TurnFigure); 0 in the other states.
    float ExtraYaw() const { return m_extraYaw; }

    /// The pose to show: `target` (the present node's pose) with each joint's offset from the last change, dying out
    /// along InertialOffset. The first call after a change measures the offsets (what was shown against `target`, and
    /// how fast that was changing over the frame before). The first call of all shows `target` as it is.
    ClipPose Blend(const ClipPose& target);

    /// 0 .. 1: the weight of the foot IK (MotionNode::ik), faded with the changes.
    float IkWeight() const;


    /// UNITS: metres the hips sink this frame: the landing weight times landingDip, in a node with a dip, faded in and
    /// out with it.
    float Dip(float landWeight) const;

private:
    /// One offset of the last change: a turn as a vector (its axis, as long as its angle in radians), or metres in
    /// the first number for the rise and the side; x0 at the change, changing at v0 a second. w0: how fast the new
    /// node's pose moves by itself, known a frame later: only the difference of the two speeds has to die out.
    struct Offset
    {
        float x0[3] = {};
        float v0[3] = {};
        float w0[3] = {};
        float At(int i, float fade, float t, float first) const;
    };
    void Enter(const MotionEdge& edge, const MotionInput& in);
    /// True when the present clip is over: shown to its last frame; by the metres, when this frame's go past its end.
    bool Ended(const MotionInput& in) const;
    /// The numbers of the graph's conditions, as `edge` sees them.
    GraphValues Values(const MotionInput& in, const MotionEdge& edge) const;
    void MeasureOffsets(const ClipPose& target);
    void MeasureTargetSpeed(const ClipPose& target);
    /// Moves the present clip's frame on; `entered`: its node began this frame.
    void MoveOn(const MotionInput& in, bool entered);

    MotionSettings m_s;
    MotionGraph m_graph;
    std::vector<const SkinClip*> m_clips; ///< one a node; nullptr: none (they belong to the ClipGait given to Set)
    int m_at = 0;                 ///< the present node
    float m_dipFrom = 0.0f;       ///< the share of the landing's dip at the last change
    float m_fade = 1.0f;
    float m_fadeSeconds = 0.15f;  ///< the length of the present fade
    float m_airSeconds = 0.0f;    ///< UNITS: seconds since the feet left the ground (0 on the ground)
    ClipPose m_shown;             ///< what Blend gave last
    ClipPose m_shownBefore;       ///< what Blend gave the frame before (the speed of the offsets)
    bool m_shownSet = false;
    bool m_offsetsDue = false;    ///< a change happened: the next Blend measures the offsets
    bool m_speedDue = false;      ///< .. and the one after it the speed of the new node's own pose
    ClipPose m_firstTarget;       ///< the new node's pose in the frame of the change
    int m_hips = -1;
    float m_lastDt = 0.0f;
    float m_shownDt = 0.0f; ///< UNITS: seconds from m_shownBefore to m_shown: the speed at a change is over these
    float m_firstDt = 0.0f; ///< UNITS: seconds of the frame of the change: the offsets are one frame on from the start
    std::vector<Offset> m_offsets; ///< one a joint
    Offset m_riseOffset;
    Offset m_sideOffset;
    float m_ikFrom = 1.0f;        ///< the IK's weight frozen at the last change
    float m_lastSpeed = 0.0f;     ///< UNITS: m/s: MotionInput::speed of the frame before (a start is from a stand)
    float m_moveFrame = 0.0f;     ///< the frame of the present move
    float m_moveTravel = 0.0f;    ///< UNITS: metres moved since the start began
    float m_turnYaw = 0.0f;       ///< UNITS: radians: the drawn heading when the present node began
    float m_turnWhole = 0.0f;     ///< UNITS: radians: the whole turn of a start: its clip's is scaled to it
    float m_extraYaw = 0.0f;
    float m_phase = -1.0f;        ///< TakePhase's phase, below 0: none due
    float m_phaseMetres = 0.0f;
};

/// Turns the whole figure of `pose` round the model's up through its hips by `yaw` radians (+ turns ahead, +Z, toward
/// +X, as the drawn heading): the hips' turn followed by the same turn said in their own axes at rest, so every
/// joint under them goes along. Nothing for a joint out of range.
void TurnFigure(const SkinModel& model, ClipPose& pose, int hips, float yaw);

/// UNITS: radians: the drawn heading `yaw` turned toward `target` over `dt` seconds: the error closes as
/// 1 - exp(-rate dt) (quick and soft at its end), but never faster than `maxRate` radians a second, so a key pressed
/// at a right angle or behind turns the figure over a few frames instead of in one. The shorter way round. `speed`
/// (radians a second, signed; 0 at rest) is kept by the caller: it grows from 0 to maxRate over `rise` seconds, since
/// a figure that turned at the full rate in its first frame swung a foot half a metre behind it 10 cm aside at once.
float TurnHeading(float yaw, float target, float dt, float rate, float maxRate, float rise, float& speed);

/// The inertialization curve (after D. Bollo, 2018): the offset, `t` seconds after a change, of one that was `x0` and
/// changing at `v0` a second, gone in `t1` seconds: the polynomial of the fifth degree with that value and speed and no
/// acceleration at 0, and value, speed and acceleration 0 at t1. With u = t / t1:
///   x0 (1 - 10 u^3 + 15 u^4 - 6 u^5) + v0 t1 u (1 - u)^3 (1 + 3 u)
/// Rejected: Bollo's own, which takes a speed away from 0 as none, so the offset never grows: a leg that swung ahead
/// when the keys were let go stopped within one frame. Here it swings on, by v0 t1 / 5 at the most.
float InertialOffset(float x0, float v0, float t1, float t);

} // namespace dl
