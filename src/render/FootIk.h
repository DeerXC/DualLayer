#pragma once

// FootIk.h - the feet set on the step or slope beneath them, after the clips (docs/DESIGN.md 6.7; ARCHITECTURE, Skinned characters:
//            the first layer over the base). Plain maths: no Direct3D, tested without a window (tests/test_footik.cpp).
// Why:     a clip is made on flat ground. On a stair one foot stands a step higher or lower than the body's feet (the
//          point the body stands on, under its middle), so without a layer it sinks into the step or hangs over it.
// Method:  per frame, after the clip pose:
//          1. where each ankle (and the toes) would be, from the clip; the floor under each, through `probe`; how much
//             higher or lower that floor is than the body's feet (`lift`, eased, clamped to reachUp / reachDown).
//             An ankle or toes lower than they are in a foot that stands are raised by the difference first.
//          2. the hips go down by the lower foot's drop (and by the landing's dip), so the leg that must reach down
//             can; the other leg then bends more. Then further where a leg would still have to be straighter than
//             lockKneeMin of bend (or than the clip has it) to reach its target (hips held over a lower floor).
//             That drop is put on at once and taken away eased (hipsSeconds), so neither a leg pulled straight nor
//             both knees moved in one frame. Over treads it is eased both ways: one is a drop of 17 cm.
//          3. each leg is a chain of two bones, thigh (hip to knee) and shin (knee to ankle), solved so the ankle is
//             at the clip's ankle moved by its foot's lift (SolveTwoBone: the law of cosines). The knee bends the way the
//             clip's thigh faces it (the thigh's front at rest, turned with it); the foot keeps the clip's turn in
//             the model. WHY the thigh's front and not the plane of hip, knee and target: a leg nearly straight (the
//             idle's, 4 degrees) has almost no plane of its own, and with a target a few cm aside the plane turned
//             sideways and the knee bent out to the side (both knees 6.5 cm across in a shift of weight).
//          The weight (ClipStates::IkWeight) fades all of it out in the air. Over `swingSpeed`, only
//          the planted foot is moved, the swinging one is the clip's (the author's choice, 2026-12-10): a fast stride's
//          swing must not be pulled about by the steps it passes over.
// Rest:    she stops wherever the key is let go, and at the edge of a flight one foot of the clip can be over a floor two
//          treads under the other's, or over none: the hips went down 25 cm and she stayed in a lunge. Once she is slower
//          than stepSpeed, the foot whose floor is further from the body's height steps to the nearest place where it stands
//          flat and within restRise of the other. WHY that foot: the hips are at the body's height, so the other leg is the
//          one that carries her. The place is fixed in the world until she goes on or turns, and is the clip's foot for the
//          lock.
// Lock:    a foot that stands in the clip is held by its ball (the toe joint) where it was put down in the world, so it
//          never slides when the clip's stride and the body's speed or turn differ. WHY the ball: a pushing foot
//          stands on it while its heel rises, so its ankle must move; held by the ankle, the toe slid. It stands when it
//          is low (under ballUnder over its height at rest) and still: it moves under `lockSpeed` in the world, its place a frame ago
//          and now both put in the world at the present heading, so the figure's own turn is no motion of the foot.
//          WHY the speed: the catwalk walk swings its foot under 5 cm high at 1.3 to 3.5 m/s, and a heel still runs
//          forward as it strikes; held by height alone, such a foot was pinned while the clip carried it on, and the
//          leg was bent or pulled straight until the lock let go and it sprang back (measured in a played run: the
//          knee 40 degrees from the clip's, back in two frames). A planted foot of the walk moves under 0.3 m/s; the
//          in-place run's stance foot slides at 0.3 to 1.1 m/s, so the run is held only where its foot is still.
//          It lets go when the clip lifts it or moves it on, or when the clip's ankle is more than `lockRelease` from
//          the held place (a turn, a push), and then goes back to the clip's ankle in `lockReturnSeconds` (1 -
//          smootherstep of the time), so it neither drags nor jumps; the way back is shown to its end before the
//          foot is held again.
//          It also lets go before the held place would stretch the leg: when the hip is further from it than from the
//          clip's ankle by `lockStretch`, or further than the reach at which the knee keeps `lockKneeMin` of bend
//          (d = sqrt(a^2 + b^2 + 2 a b cos(bend)), thigh a, shin b), whichever comes first; never where the clip's
//          own leg is straighter than that (the idle, a turn on the spot), which cannot be pulled straight. The way
//          back then starts from the share of the held place the leg reaches (found by halving). WHY: the clip's
//          foot does not slide back at one even speed through a stance, so the held place drifts from it, behind the
//          body by the push-off; the IK then pulled the knee straight (2 degrees where the clip had 20 to 40) and let
//          it spring back in a frame or two at the release, a twitch at every step.
// Steps:   a held foot also lets go once the figure has turned `stepTurn` over it (a turn on the spot); while the clip
//          still plants it, its way back is a step of `stepSeconds`, lifted `stepHeight` at its middle (sin^2 of the
//          time, so it starts and ends at rest). A foot lets go by distance or turn only while the other one is held,
//          so the steps take turns and both are never up. Only under stepSpeed: moving, the clip's own stride
//          carries the foot back. Under stepTurn the feet stay and only the body turns over them (the author's 45
//          degrees, 2026-12-22).
#include "render/SkinModel.h"

#include <functional>

namespace dl
{

/// The new place of the knee of a two-bone chain hip (a) - knee (b) - ankle (c) that puts the ankle at `target`, or as
/// near it as the bones reach, along the same line. The bones keep their lengths: |a b| and |b c|. The knee stays on
/// the side of the line hip-target where it was (the plane of a, b, c); for a straight chain it bends toward `pole`.
/// `ankle` gets where the ankle ends (the target, or the nearest reachable point on the line toward it).
/// `bend` (may be null): the way the knee points (the thigh's front); given, the knee bends to its side of the line,
/// so a leg nearly straight bends the way its knee faces however the target lies (the header's step 3).
void SolveTwoBone(const float a[3], const float b[3], const float c[3], const float target[3], const float pole[3],
                  float knee[3], float ankle[3], const float* bend = nullptr);

/// The turn (row vectors, through the origin) that takes direction `from` to direction `to` the short way round:
/// round their cross product by the angle between them. Identity for parallel directions.
Affine TurnFromTo(const float from[3], const float to[3]);

/// Turns the limb upper - lower - end (thigh, shin, foot; upper arm, forearm, hand) of the pose `turns` so its end is at
/// `target` (model space) or as near as it reaches, by SolveTwoBone; the end gets the turn of `endTurn` in the model.
/// `globals` are the pose's (PoseGlobals), and are kept so.
void SetLimb(const SkinModel& model, std::vector<Affine>& globals, std::vector<Affine>& turns, int upper, int lower, int end,
             const float target[3], const float pole[3], const float* bend, const Affine& endTurn);

struct FootIkSettings
{
    float reachUp = 0.45f;      ///< UNITS: metres a foot is lifted at most (the step height)
    float reachDown = 0.45f;    ///< UNITS: metres a foot is let down at most
    float hipsDropMax = 0.40f;  ///< UNITS: metres the hips go down at most
    float footSeconds = 0.05f;  ///< UNITS: seconds: the time constant a foot's lift follows the floor with
    float hipsSeconds = 0.08f;  ///< UNITS: seconds: the same for the hips
    float swingSpeed = 3.0f;    ///< UNITS: m/s: over this only the planted foot is moved (over 0.5 m/s more, fully)
    float plantedUnder = 0.05f; ///< UNITS: metres: an ankle this little over its height at rest is planted
    float ballUnder = 0.025f;   ///< UNITS: metres: a ball of the foot (toe joint) this little over its height at rest stands
    float swingOver = 0.15f;    ///< UNITS: metres: an ankle this much over it swings
    float lockRelease = 0.10f;  ///< UNITS: metres: a held foot lets go this far from the ball of the clip's foot (across)
    float lockReturnSeconds = 0.10f; ///< UNITS: seconds a foot that let go takes back to the clip's foot
    float lockSpeed = 1.0f;     ///< UNITS: m/s: the ball of the clip's foot moving slower than this in the world is still
    float lockStretch = 0.005f; ///< UNITS: metres a held foot may lengthen the leg past the clip's hip-to-ankle
    float lockKneeMin = 0.1745f; ///< UNITS: radians of knee bend a held foot leaves at least (10 degrees)
    float stepTurn = 0.785f;    ///< UNITS: radians the figure turns over a held foot before it steps (45 degrees)
    float stepHeight = 0.05f;   ///< UNITS: metres a step on the spot lifts the foot at its middle, less for one shorter than lockRelease
    float stepSeconds = 0.3f;   ///< UNITS: seconds a step on the spot takes (a way back along the ground takes
                                ///< lockReturnSeconds)
    float stepSpeed = 0.5f;     ///< UNITS: m/s: a turn makes steps only under this (the clips step when moving)
    float restRise = 0.2f;      ///< UNITS: metres one foot stands over the other at most when she has come to rest: one tread
};

/// The highest floor at (x, z) of the world between yTop and yBottom (metres); false where there is none.
using FloorProbe = std::function<bool(float x, float z, float yTop, float yBottom, float& y)>;

class StepPlan;

class FootIk
{
public:
    /// Finds the legs of a VRM humanoid (upper leg, lower leg, foot, toes of each side) and the hips; false when the
    /// model has no such legs (the IK then does nothing).
    bool Set(const SkinModel& model, const FootIkSettings& settings);
    bool Ready() const { return m_ready; }

    /// Moves the legs of the pose `turns` (from PoseTurns; the hips' place row holds the clip's `rise`). The model
    /// stands with its feet at `feet` (world) turned by `yaw` round Y. `weight` 0 .. 1 (0: the turns are left as they
    /// are, save the dip); `speed` the body's speed on the ground (m/s); `dip` metres the hips sink besides (a landing).
    /// `grade`: metres up a metre ahead of the ramp the clip was keyed on; `plan`: where the feet of a stair go (null: none).
    void Apply(const SkinModel& model, std::vector<Affine>& turns, float rise, float dip, float weight, float speed,
               const float feet[3], float yaw, const FloorProbe& probe, float dt, float grade = 0.0f,
               const StepPlan* plan = nullptr);

    /// True while the foot `side` (0 left, 1 right) is held at its place in the world.
    bool Locked(int side) const { return m_locked[side]; }
    /// UNITS: metres: the lift of each foot (0 left, 1 right) and the drop of the hips (<= 0) after the last Apply.
    float Lift(int side) const { return m_lift[side]; }
    float HipsDrop() const { return m_drop; }

private:
    struct Leg
    {
        int upper = -1;
        int lower = -1;
        int foot = -1;
        int toes = -1;
        float restAnkle = 0.0f; ///< UNITS: metres: the ankle's height at rest (model space, the soles at 0)
        float restToes = 0.0f;  ///< UNITS: metres: the toe joint's
        Affine restUpper;       ///< the thigh's turn at rest (model space), for the way its knee faces
    };
    struct Frame;    ///< where the body is in this frame (FootIk.cpp)
    struct LegFrame; ///< what one leg carries from step to step within a frame (FootIk.cpp)

    // The steps of Apply, in its order; `k` is the side (0 left, 1 right), `g` the pose's PoseGlobals.
    LegFrame ReadClip(const std::vector<Affine>& g, int k, const Frame& frame, float grade, const StepPlan* plan) const;
    void FollowFloor(const std::vector<Affine>& g, int k, const Frame& frame, const FloorProbe& probe, const LegFrame& foot);
    void Settle(const std::vector<Affine>& g, const Frame& frame, const FloorProbe& probe, LegFrame feet[2]);
    void RaiseSunkFoot(int k, LegFrame& foot) const;
    void WeighFoot(int k, const Frame& frame, LegFrame& foot) const;
    void UpdateLock(const std::vector<Affine>& g, int k, const Frame& frame, const LegFrame& foot);
    void MoveAcross(int k, const Frame& frame, LegFrame& foot);
    void LowerHips(const SkinModel& model, const Frame& frame, const LegFrame feet[2], float rise, float dip,
                   std::vector<Affine>& g, std::vector<Affine>& turns);
    void SolveLeg(const SkinModel& model, int k, const LegFrame& foot, std::vector<Affine>& g, std::vector<Affine>& turns) const;
    void RememberFrame(const std::vector<Affine>& g, const Frame& frame, const LegFrame feet[2]);

    // Parts of the steps.
    /// `over`, UNITS: metres: how much higher (> 0) or lower the floor under the foot (at the place it rests at) is than the body's
    /// feet; false and 0 where there is none within reach.
    bool FloorUnder(const std::vector<Affine>& g, int k, const Frame& frame, const FloorProbe& probe, const LegFrame& foot,
                    float& over) const;
    /// The same with the foot `off`, UNITS: metres of the world (x, z), from the clip's place.
    bool FloorAt(const std::vector<Affine>& g, int k, const Frame& frame, const FloorProbe& probe, const LegFrame& foot,
                 const float off[2], float& over) const;
    /// True when the clip has the foot low and still in the world (the header's Lock).
    bool Stands(int k, const Frame& frame, const LegFrame& foot) const;
    /// The nearest place for the foot k where it stands flat and within restRise of the other foot, whose floor is `other` over the
    /// body's feet. Where there was none, it is not looked for again until the foot, a floor or the heading is another.
    bool FindRest(const std::vector<Affine>& g, int k, const Frame& frame, const FloorProbe& probe, const LegFrame& foot,
                  float other, float place[2]);
    /// Ends the hold of a foot whose held place a jump of the body has left behind.
    void LeaveBehind(int k, const LegFrame& foot);
    /// Begins a step of the foot k from where it was shown to where it goes now.
    void StepOver(int k, const Frame& frame, const LegFrame& foot);
    /// Ends the hold of a foot that is (dx, dz) metres of the world off its held place and begins its way back.
    void LetGo(const std::vector<Affine>& g, int k, const Frame& frame, const LegFrame& foot, float dx, float dz, bool down);
    /// The share (0 .. 1) of m_back the leg reaches without being stretched.
    float ShareInReach(const std::vector<Affine>& g, int k, const LegFrame& foot) const;
    /// The way to the plan's place, and the way back to the clip's: `across` in the model (x, z).
    void GoToPlan(int k, float dt, float across[2]);
    void GoBack(int k, float dt, float across[2], LegFrame& foot);
    /// UNITS: metres the hips must go down besides, for no leg to be pulled straight.
    float ReachDrop(const std::vector<Affine>& g, const LegFrame feet[2]) const;
    /// UNITS: seconds the way back of a foot that let go takes: a step's, else lockReturnSeconds.
    float BackSeconds(int side) const;
    /// The share (0 .. 1) of that time that is over.
    float BackShare(int side) const;
    /// True when the held place (the clip's ankle moved by acrossX, acrossZ in the model) would stretch the leg (the
    /// header's Lock): further from the hip than the clip's ankle by lockStretch, or than the reach at lockKneeMin.
    bool Overreached(const std::vector<Affine>& g, const Leg& leg, const float clipAnkle[3], float acrossX,
                     float acrossZ) const;

    FootIkSettings m_s;
    Leg m_legs[2];
    int m_hips = -1;
    bool m_ready = false;
    bool m_first = true;      ///< the first Apply takes the floor as it is (no easing from 0)
    float m_lift[2] = {0.0f, 0.0f};
    float m_drop = 0.0f;
    float m_reachDrop = 0.0f;
    bool m_locked[2] = {false, false};
    float m_lockAt[2][2] = {};    ///< UNITS: metres: the world x, z a held foot was put down at
    float m_lockYaw[2] = {};      ///< UNITS: radians: the figure's heading when it was put down
    bool m_step[2] = {false, false}; ///< the way back is a step (lifted): the clip still plants the foot
    float m_back[2][2] = {};      ///< UNITS: metres: across the model, the held place less the clip's ankle at the release
    float m_backSeconds[2] = {1.0e3f, 1.0e3f}; ///< since the release
    float m_shown[2][3] = {};     ///< UNITS: metres: the way of the ankles from the clip's in the last frame, at a whole weight (model)
    bool m_onPlan[2] = {false, false}; ///< the plan of a stair has the foot
    bool m_fromPlan[2] = {false, false}; ///< it has the foot, or let go of it and the way back is not over
    float m_toPlan[2][3] = {};    ///< UNITS: metres: at the frame it took the foot: the shown move less the plan's
    float m_planSeconds[2] = {};  ///< since then
    bool m_rests[2] = {false, false}; ///< the foot stands at m_restAt, off the clip's, near the height of the other
    float m_restAt[2][2] = {};    ///< UNITS: metres: the world x, z of its ball there
    float m_restYaw[2] = {};      ///< UNITS: radians: the figure's heading as it was chosen
    struct Sought               ///< the last search for such a place
    {
        bool none = false;      ///< it found none
        float ball[2] = {};     ///< UNITS: metres: the world x, z of the clip's ball then
        float height = 0.0f;    ///< UNITS: metres: of the body's feet
        float other = 0.0f;     ///< UNITS: metres: the other foot's floor over them
        float yaw = 0.0f;       ///< UNITS: radians
    };
    Sought m_sought[2];
    bool m_climbs[2] = {false, false}; ///< the step goes to another floor: the lift takes the time of the step
    float m_climbFrom[2] = {};    ///< UNITS: metres: the lift as it began
    bool m_clipBefore = false;    ///< the clip's ankles of the frame before are known
    float m_clipBallBefore[2][3] = {}; ///< UNITS: metres: the clip's balls of the feet a frame ago (model)
    float m_feetBefore[3] = {};   ///< UNITS: metres: the body's feet a frame ago (world)
};

} // namespace dl
