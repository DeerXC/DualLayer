#pragma once

// FootIk.h - the feet set on the step or slope beneath them, after the clips (docs/DESIGN.md 6.7, Motion in layers:
//            the first layer over the base). Plain maths: no Direct3D, tested without a window (tests/test_footik.cpp).
// Why:     a clip is made on flat ground. On a stair one foot stands a step higher or lower than the body's feet (the
//          point the body stands on, under its middle), so without a layer it sinks into the step or hangs over it.
// Method:  per frame, after the clip pose:
//          1. where each ankle (and the toes) would be, from the clip; the floor under each, through `probe`; how much
//             higher or lower that floor is than the body's feet (`lift`, eased, clamped to reachUp / reachDown).
//          2. the hips go down by the lower foot's drop (and by the landing's dip), so the leg that must reach down
//             can; the other leg then bends more.
//          3. each leg is a chain of two bones, thigh (hip to knee) and shin (knee to ankle), solved so the ankle is
//             at the clip's ankle moved by its lift (SolveTwoBone: the law of cosines). The knee stays in the plane
//             the clip bent it in; the foot keeps the clip's turn in the model.
//          The weight (ClipStates::IkWeight) fades all of it out in the air and in a clamber. Over `swingSpeed`, only
//          the planted foot is moved, the swinging one is the clip's (the author's choice, 2026-12-10): a fast stride's
//          swing must not be pulled about by the steps it passes over.
// Lock:    a foot that is fully planted in the clip is held where it was put down in the world, so it never slides
//          when the clip's stride and the body's speed or turn differ. It lets go when the clip lifts it, or when the
//          clip's ankle is more than `lockRelease` from the held place (a turn, a push), and then goes back to the
//          clip's ankle in `lockReturnSeconds` (1 - smootherstep of the time), so it neither drags nor jumps.
// Steps:   a held foot also lets go once the figure has turned `stepTurn` over it (a turn on the spot); while the clip
//          still plants it, its way back is a step, lifted `stepHeight` at its middle (sin of the time). A foot lets go
//          by distance or turn only while the other one is held, so the steps take turns and both are never up.
//          Only under stepSpeed. Under stepTurn the feet stay and only the body turns over them (the author's 45 degrees, 2026-12-22).
#include "render/SkinModel.h"

#include <functional>

namespace dl
{

/// The new place of the knee of a two-bone chain hip (a) - knee (b) - ankle (c) that puts the ankle at `target`, or as
/// near it as the bones reach, along the same line. The bones keep their lengths: |a b| and |b c|. The knee stays on
/// the side of the line hip-target where it was (the plane of a, b, c); for a straight chain it bends toward `pole`.
/// `ankle` gets where the ankle ends (the target, or the nearest reachable point on the line toward it).
void SolveTwoBone(const float a[3], const float b[3], const float c[3], const float target[3], const float pole[3],
                  float knee[3], float ankle[3]);

/// The turn (row vectors, through the origin) that takes direction `from` to direction `to` the short way round:
/// round their cross product by the angle between them. Identity for parallel directions.
Affine TurnFromTo(const float from[3], const float to[3]);

struct FootIkSettings
{
    float reachUp = 0.45f;      ///< UNITS: metres a foot is lifted at most (the step height)
    float reachDown = 0.45f;    ///< UNITS: metres a foot is let down at most
    float hipsDropMax = 0.40f;  ///< UNITS: metres the hips go down at most
    float footSeconds = 0.05f;  ///< UNITS: seconds: the time constant a foot's lift follows the floor with
    float hipsSeconds = 0.08f;  ///< UNITS: seconds: the same for the hips
    float swingSpeed = 3.0f;    ///< UNITS: m/s: over this only the planted foot is moved (over 0.5 m/s more, fully)
    float plantedUnder = 0.05f; ///< UNITS: metres: an ankle this little over its height at rest is planted
    float swingOver = 0.15f;    ///< UNITS: metres: an ankle this much over it swings
    float lockRelease = 0.10f;  ///< UNITS: metres: a held foot lets go this far from the clip's ankle (across)
    float lockReturnSeconds = 0.10f; ///< UNITS: seconds a foot that let go takes back to the clip's ankle
    float stepTurn = 0.785f;    ///< UNITS: radians the figure turns over a held foot before it steps (45 degrees)
    float stepHeight = 0.05f;   ///< UNITS: metres a step on the spot lifts the foot at its middle
    float stepSpeed = 0.5f;     ///< UNITS: m/s: a turn makes steps only under this (the clips step when moving)
};

/// The highest floor at (x, z) of the world between yTop and yBottom (metres); false where there is none.
using FloorProbe = std::function<bool(float x, float z, float yTop, float yBottom, float& y)>;

class FootIk
{
public:
    /// Finds the legs of a VRM humanoid (upper leg, lower leg, foot, toes of each side) and the hips; false when the
    /// model has no such legs (the IK then does nothing).
    bool Set(const SkinModel& model, const FootIkSettings& settings);
    bool Ready() const { return m_ready; }
    void SetSettings(const FootIkSettings& settings) { m_s = settings; }

    /// Moves the legs of the pose `turns` (from PoseTurns; the hips' place row holds the clip's `rise`). The model
    /// stands with its feet at `feet` (world) turned by `yaw` round Y. `weight` 0 .. 1 (0: the turns are left as they
    /// are, save the dip); `speed` the body's speed on the ground (m/s); `dip` metres the hips sink besides (a landing).
    /// `lift` (ClipPose::lift): metres `rise` holds over the clip's own; the ankles are aimed that much lower, at the
    /// places the clip gave them, so a crouch made shallower straightens the legs instead of lifting the feet.
    void Apply(const SkinModel& model, std::vector<Affine>& turns, float rise, float dip, float weight, float speed,
               const float feet[3], float yaw, const FloorProbe& probe, float dt, float lift = 0.0f);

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
    };
    FootIkSettings m_s;
    Leg m_legs[2];
    int m_hips = -1;
    bool m_ready = false;
    bool m_first = true;      ///< the first Apply takes the floor as it is (no easing from 0)
    float m_lift[2] = {0.0f, 0.0f};
    float m_drop = 0.0f;
    bool m_locked[2] = {false, false};
    float m_lockAt[2][2] = {};    ///< UNITS: metres: the world x, z a held foot was put down at
    float m_lockYaw[2] = {};      ///< UNITS: radians: the figure's heading when it was put down
    bool m_step[2] = {false, false}; ///< the way back is a step (lifted): the clip still plants the foot
    float m_back[2][2] = {};      ///< UNITS: metres: across the model, the held place less the clip's ankle at the release
    float m_backSeconds[2] = {1.0e3f, 1.0e3f}; ///< since the release
};

} // namespace dl
