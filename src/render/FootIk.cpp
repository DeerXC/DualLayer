// FootIk.cpp - two-bone IK that sets the feet on the floor under them (render/FootIk.h).
#include "render/FootIk.h"

#include "render/StepPlan.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kToPlanSpeed = 1.5f; // UNITS: m/s a foot goes over to the plan of a stair at
constexpr float kHipsRise = 0.1f; // UNITS: metres the hips rise at most with feet that stand higher than the body
constexpr float kRestReach = 0.6f;   // UNITS: metres from the clip's place a foot looks for one to rest at
constexpr float kRestLeave = 0.7f;   // UNITS: metres from it she leaves that place at: over the reach, for the clip sways a little
constexpr float kRestStep = 0.04f;   // UNITS: metres: the grid of that search, and the ways round it looks
constexpr int kRestWays = 16;
constexpr float kRestMoved = 0.02f;  // UNITS: metres the foot or a floor moves, or
constexpr float kRestTurned = 0.05f; // UNITS: radians she turns, before a place is looked for again where there was none
constexpr float kRestAside = 0.05f;  // UNITS: metres a resting foot is on its own side of her at least,
constexpr float kRestAhead = 0.35f;  // and before or behind her at most
constexpr float kRestLevel = 0.06f;  // UNITS: metres its heel and tip are off the height of its ball at most: a slope, no edge
constexpr float kClimbs = 0.8f;      // the share of a step to another floor that it goes up in, or down in at its end
constexpr float kUneven = 0.05f;     // UNITS: metres a floor is over or under the body's feet, to be another tread
constexpr float kJump = 3.0f;        // times lockRelease: a held place this far from the clip's was left by a jump of the body
constexpr float kSoleGives = 0.015f; ///< UNITS: metres a clip may roll a foot under its height at rest before it is raised

float Dot(const float a[3], const float b[3])
{
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

float Length(const float a[3])
{
    return std::sqrt(Dot(a, a));
}

void Sub(const float a[3], const float b[3], float out[3])
{
    for (int k = 0; k < 3; ++k)
    {
        out[k] = a[k] - b[k];
    }
}

float Distance(const float a[3], const float b[3])
{
    float d[3];
    Sub(a, b, d);
    return Length(d);
}

void Cross(const float a[3], const float b[3], float out[3])
{
    out[0] = a[1] * b[2] - a[2] * b[1];
    out[1] = a[2] * b[0] - a[0] * b[2];
    out[2] = a[0] * b[1] - a[1] * b[0];
}

// `v` without its part along the unit `u`, made unit; false when nothing is left
bool Perpendicular(const float v[3], const float u[3], float out[3])
{
    const float along = Dot(v, u);
    for (int k = 0; k < 3; ++k)
    {
        out[k] = v[k] - along * u[k];
    }
    const float length = Length(out);
    if (length < 1.0e-5f)
    {
        return false;
    }
    for (int k = 0; k < 3; ++k)
    {
        out[k] /= length;
    }
    return true;
}

// The turn `r` (through the origin) made to turn round the point `p` instead: p' = (p - c) r + c
Affine AboutPoint(const Affine& r, const float p[3])
{
    Affine out = r;
    for (int c = 0; c < 3; ++c)
    {
        out.m[3][c] = p[c] - (p[0] * r.m[0][c] + p[1] * r.m[1][c] + p[2] * r.m[2][c]);
    }
    return out;
}

// The turn of joint j (in its own axes, as the pose holds it) that gives it `global` in model space:
// global = turn * localBind * global(parent)  =>  turn = global * (localBind * global(parent))^-1
void SetGlobal(const SkinModel& model, const std::vector<Affine>& globals, int j, const Affine& global,
               std::vector<Affine>& turns)
{
    const SkinJoint& joint = model.joints[static_cast<std::size_t>(j)];
    const Affine above = joint.parent < 0 ? joint.localBind
                                          : Compose(joint.localBind, globals[static_cast<std::size_t>(joint.parent)]);
    turns[static_cast<std::size_t>(j)] = Compose(global, Inverse(above));
}

float Ease(float t)
{
    t = std::clamp(t, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

// The share of a gap that is closed in `dt` when it is followed with the time constant `seconds`
float EaseShare(float dt, float seconds)
{
    return dt > 0.0f && seconds > 0.0f ? 1.0f - std::exp(-dt / seconds) : 1.0f;
}

// What is left of a way at the share `u` (0 .. 1) of its time: 1 - smootherstep, with no speed or push at either end
float WayLeft(float u)
{
    return 1.0f - u * u * u * (u * (u * 6.0f - 15.0f) + 10.0f);
}

// Hip to ankle with `bend` radians of knee bend: the law of cosines over the knee's inner angle, pi - bend
float ReachAtBend(float thigh, float shin, float bend)
{
    return std::sqrt(thigh * thigh + shin * shin + 2.0f * thigh * shin * std::cos(bend));
}

const float* PlaceOf(const std::vector<Affine>& globals, int j)
{
    return globals[static_cast<std::size_t>(j)].m[3];
}

// The hips' place row is the height up and the pose's side across (PoseTurns), in the axes of the joint at rest: model up
// is there row 1 of the inverse bind. The side (a still body's weight over one foot) is kept, only the height is set.
void SetHipsHeight(const SkinModel& model, int hips, const float side[3], float height, std::vector<Affine>& turns)
{
    const Affine& toHips = model.joints[static_cast<std::size_t>(hips)].inverseBind;
    for (int col = 0; col < 3; ++col)
    {
        turns[static_cast<std::size_t>(hips)].m[3][col] = side[col] + height * toHips.m[1][col];
    }
}

// The way the knee faces (model space): the model's front at rest carried by the thigh's turn since (row vectors:
// front * rest^T * now, the turning rows only)
void KneeFaces(const Affine& restUpper, const Affine& upper, float faces[3])
{
    for (int j = 0; j < 3; ++j)
    {
        faces[j] = 0.0f;
        for (int i = 0; i < 3; ++i)
        {
            faces[j] += restUpper.m[i][2] * upper.m[i][j]; // front (0, 0, 1) * rest^T is rest's column 2
        }
    }
}

} // namespace

// Where the body is in this frame: the arguments of Apply that most steps read
struct FootIk::Frame
{
    const float* feet; ///< UNITS: metres: the body's feet (world)
    float yaw;         ///< UNITS: radians
    float s;           ///< sin(yaw)
    float c;           ///< cos(yaw)
    float weight;      ///< 0 .. 1
    float speed;       ///< UNITS: m/s
    float dt;          ///< UNITS: seconds

    /// Model space to the world's (x, z), for a body with its feet at `at`. The turn is XMMatrixRotationY's, as Models
    /// places a skinned model: the model's +Z goes to (sin, 0, cos).
    void ToWorld(const float at[3], const float p[3], float out[2]) const
    {
        out[0] = at[0] + c * p[0] + s * p[2];
        out[1] = at[2] - s * p[0] + c * p[2];
    }
    /// A way (dx, dz) in the world to the model's (x, z): the same turn the other way round, no place added.
    void ToModel(float dx, float dz, float out[2]) const
    {
        out[0] = c * dx - s * dz;
        out[1] = s * dx + c * dz;
    }
};

// What one leg carries from step to step within a frame. Heights are over the model's soles (y = 0).
struct FootIk::LegFrame
{
    const StepPlan::Foot* step = nullptr; ///< where the plan of a stair puts the foot; null: the lock has it
    float ankle[3] = {};   ///< UNITS: metres: the clip's ankle (model), moved by the steps; m_lift is not in it
    float clip[3] = {};    ///< UNITS: metres: the clip's ankle (model), as the clip has it
    float hung[3] = {};    ///< UNITS: metres: the same as the lowered hips put it
    float ball[3] = {};    ///< UNITS: metres: the clip's ball of the foot (model), as the clip has it
    float ballAt[2] = {};  ///< UNITS: metres: the same in the world (x, z), moved by `rest`
    float clipAt[2] = {};  ///< UNITS: metres: the same as the clip has it
    float rest[2] = {};    ///< UNITS: metres of the world (x, z) from the clip's place to the one she rests at
    float clipLeg = 0.0f;  ///< UNITS: metres: the clip's own hip to ankle
    float slope = 0.0f;    ///< UNITS: metres: the height of the clip's own ramp under the foot
    float toes = 0.0f;     ///< UNITS: metres: the toe joint over that ramp
    float planted = 0.0f;  ///< 1 for an ankle near its height at rest, 0 for one that swings
    float weight = 0.0f;   ///< 0 .. 1: how much of the correction this leg gets
};

void SolveTwoBone(const float a[3], const float b[3], const float c[3], const float target[3], const float pole[3],
                  float knee[3], float ankle[3], const float* bend)
{
    float ab[3];
    float bc[3];
    float at[3];
    Sub(b, a, ab);
    Sub(c, b, bc);
    Sub(target, a, at);
    const float thigh = Length(ab);
    const float shin = Length(bc);
    // the line from the hip toward the target (toward the ankle as it is, for a target on the hip itself)
    float u[3];
    float dist = Length(at);
    if (dist < 1.0e-6f)
    {
        Sub(c, a, at);
        dist = Length(at);
    }
    if (dist < 1.0e-6f || thigh < 1.0e-6f || shin < 1.0e-6f)
    {
        for (int k = 0; k < 3; ++k)
        {
            knee[k] = b[k];
            ankle[k] = c[k];
        }
        return;
    }
    for (int k = 0; k < 3; ++k)
    {
        u[k] = at[k] / dist;
    }
    // the bones reach from |thigh - shin| (folded) to thigh + shin (straight); a target out of reach is taken at the
    // nearest reach on the same line (a hair inside it, so the knee keeps a side to bend to)
    const float reach = std::clamp(dist, std::fabs(thigh - shin) + 1.0e-4f, thigh + shin - 1.0e-4f);
    // the law of cosines in the triangle hip - knee - ankle, with sides thigh, shin and reach: the angle at the hip
    // between the line to the ankle and the thigh is  cos A = (thigh^2 + reach^2 - shin^2) / (2 thigh reach)
    const float cosA = std::clamp((thigh * thigh + reach * reach - shin * shin) / (2.0f * thigh * reach), -1.0f, 1.0f);
    const float sinA = std::sqrt(1.0f - cosA * cosA);
    // the side the knee goes to: the way it faces (bend), else where it was off the line (the clip's bend), else the
    // pole
    float v[3];
    if (!(bend != nullptr && Perpendicular(bend, u, v)) && !Perpendicular(ab, u, v) && !Perpendicular(pole, u, v))
    {
        const float x[3] = {1.0f, 0.0f, 0.0f};
        const float y[3] = {0.0f, 1.0f, 0.0f};
        Perpendicular(std::fabs(u[0]) < 0.9f ? x : y, u, v);
    }
    for (int k = 0; k < 3; ++k)
    {
        knee[k] = a[k] + thigh * (cosA * u[k] + sinA * v[k]);
        ankle[k] = a[k] + reach * u[k];
    }
}

Affine TurnFromTo(const float from[3], const float to[3])
{
    float axis[3];
    Cross(from, to, axis);
    const float sinLength = Length(axis); // |from| |to| sin(angle)
    const float cosLength = Dot(from, to); // |from| |to| cos(angle)
    if (sinLength < 1.0e-8f)
    {
        if (cosLength >= 0.0f)
        {
            return Affine{}; // the same direction
        }
        // opposite: half a turn round any axis across them
        const float x[3] = {1.0f, 0.0f, 0.0f};
        const float y[3] = {0.0f, 1.0f, 0.0f};
        float n[3];
        const float fromLength = std::max(Length(from), 1.0e-8f);
        const float f[3] = {from[0] / fromLength, from[1] / fromLength, from[2] / fromLength};
        Perpendicular(std::fabs(f[0]) < 0.9f ? x : y, f, n);
        return RotationAxis(n, 3.14159265f);
    }
    for (float& k : axis)
    {
        k /= sinLength;
    }
    // RotationAxis turns x toward y round z = x cross y for a positive angle: so round from x to, from goes toward to
    return RotationAxis(axis, std::atan2(sinLength, cosLength));
}

void SetLimb(const SkinModel& model, std::vector<Affine>& globals, std::vector<Affine>& turns, int upper, int lower, int end,
             const float target[3], const float pole[3], const float* bend, const Affine& endTurn)
{
    const auto at = [&globals](int j) { return globals[static_cast<std::size_t>(j)].m[3]; };
    const float root[3] = {at(upper)[0], at(upper)[1], at(upper)[2]};
    float joint[3];
    float tip[3];
    SolveTwoBone(root, at(lower), at(end), target, pole, joint, tip, bend);
    // each bone turns round its own joint so it points at the next one's new place: the upper first
    const auto point = [&](int bone, int next, const float to[3])
    {
        const float pivot[3] = {at(bone)[0], at(bone)[1], at(bone)[2]};
        float now[3];
        float then[3];
        Sub(at(next), pivot, now);
        Sub(to, pivot, then);
        SetGlobal(model, globals, bone,
                  Compose(globals[static_cast<std::size_t>(bone)], AboutPoint(TurnFromTo(now, then), pivot)), turns);
        globals = PoseGlobals(model, turns);
    };
    point(upper, lower, joint);
    point(lower, end, tip);
    Affine last = endTurn;
    for (int i = 0; i < 3; ++i)
    {
        last.m[3][i] = at(end)[i];
    }
    SetGlobal(model, globals, end, last, turns);
    globals = PoseGlobals(model, turns);
}

bool FootIk::Set(const SkinModel& model, const FootIkSettings& settings)
{
    m_s = settings;
    m_ready = false;
    m_first = true;
    m_lift[0] = m_lift[1] = 0.0f;
    m_drop = 0.0f;
    m_locked[0] = m_locked[1] = false;
    m_backSeconds[0] = m_backSeconds[1] = 1.0e3f;
    m_rests[0] = m_rests[1] = m_climbs[0] = m_climbs[1] = false;
    m_sought[0].none = m_sought[1].none = false;
    m_clipBefore = false;
    for (int k = 0; k < 2; ++k)
    {
        m_onPlan[k] = m_fromPlan[k] = false;
        m_shown[k][0] = m_shown[k][1] = m_shown[k][2] = 0.0f;
    }
    m_hips = FindJoint(model, "hips");
    const std::vector<Affine> rest = RestGlobals(model);
    const char* sides[2] = {"left", "right"};
    for (int k = 0; k < 2; ++k)
    {
        const std::string s = sides[k];
        Leg& leg = m_legs[k];
        leg.upper = FindJoint(model, (s + "UpperLeg").c_str());
        leg.lower = FindJoint(model, (s + "LowerLeg").c_str());
        leg.foot = FindJoint(model, (s + "Foot").c_str());
        leg.toes = FindJoint(model, (s + "Toes").c_str()); // -1: the floor is looked for under the ankle alone
        if (leg.upper < 0 || leg.lower < 0 || leg.foot < 0)
        {
            return false;
        }
        leg.restAnkle = rest[static_cast<std::size_t>(leg.foot)].m[3][1];
        leg.restToes = leg.toes >= 0 ? rest[static_cast<std::size_t>(leg.toes)].m[3][1] : 0.0f;
        leg.restUpper = rest[static_cast<std::size_t>(leg.upper)];
    }
    m_ready = m_hips >= 0;
    return m_ready;
}

float FootIk::BackSeconds(int side) const
{
    return m_step[side] ? m_s.stepSeconds : m_s.lockReturnSeconds;
}

float FootIk::BackShare(int side) const
{
    const float back = BackSeconds(side);
    return back > 0.0f ? std::min(m_backSeconds[side] / back, 1.0f) : 1.0f; // set to take no time: 0 / 0 without this
}

bool FootIk::Overreached(const std::vector<Affine>& g, const Leg& leg, const float clipAnkle[3], float acrossX,
                         float acrossZ) const
{
    const float* hip = g[static_cast<std::size_t>(leg.upper)].m[3];
    const float* knee = g[static_cast<std::size_t>(leg.lower)].m[3];
    const float* ankle = g[static_cast<std::size_t>(leg.foot)].m[3];
    const float held[3] = {clipAnkle[0] + acrossX, clipAnkle[1], clipAnkle[2] + acrossZ};
    const float thigh = Distance(hip, knee);
    const float shin = Distance(knee, ankle);
    const float toClip = Distance(hip, clipAnkle);
    const float toHeld = Distance(hip, held);
    const float reach = ReachAtBend(thigh, shin, m_s.lockKneeMin);
    // WHY nothing for a leg the clip holds straighter than that: it cannot be pulled straight, as it is; a place out
    // of its reach leaves the ankle short of it on the same line (SolveTwoBone), and the stance and the turn on the
    // spot hold their feet so
    if (toClip >= reach)
    {
        return false;
    }
    return toHeld > std::min(toClip + m_s.lockStretch, reach);
}

void FootIk::Apply(const SkinModel& model, std::vector<Affine>& turns, float rise, float dip, float weight, float speed,
                   const float feet[3], float yaw, const FloorProbe& probe, float dt, float grade, const StepPlan* plan)
{
    if (!m_ready || turns.size() < model.joints.size())
    {
        return;
    }
    const Frame frame = {feet, yaw, std::sin(yaw), std::cos(yaw), std::clamp(weight, 0.0f, 1.0f), speed, dt};
    std::vector<Affine> g = PoseGlobals(model, turns);
    LegFrame legs[2];
    for (int k = 0; k < 2; ++k)
    {
        legs[k] = ReadClip(g, k, frame, grade, plan);
    }
    Settle(g, frame, probe, legs);
    // one leg through all of these before the other: the right foot's lock asks whether the left one is held now
    for (int k = 0; k < 2; ++k)
    {
        FollowFloor(g, k, frame, probe, legs[k]);
        RaiseSunkFoot(k, legs[k]);
        WeighFoot(k, frame, legs[k]);
        UpdateLock(g, k, frame, legs[k]);
        MoveAcross(k, frame, legs[k]);
    }
    LowerHips(model, frame, legs, rise, dip, g, turns);
    for (int k = 0; k < 2; ++k)
    {
        const float* hung = PlaceOf(g, m_legs[k].foot);
        std::copy(hung, hung + 3, legs[k].hung);
        SolveLeg(model, k, legs[k], g, turns);
    }
    RememberFrame(g, frame, legs);
}

// 1. Where the clip has the ankle and the ball of the foot, and whether the plan of a stair has the foot
FootIk::LegFrame FootIk::ReadClip(const std::vector<Affine>& g, int k, const Frame& frame, float grade,
                                  const StepPlan* plan) const
{
    const Leg& leg = m_legs[k];
    const float* ankle = PlaceOf(g, leg.foot);
    const float* ball = PlaceOf(g, leg.toes >= 0 ? leg.toes : leg.foot);
    LegFrame foot;
    for (int i = 0; i < 3; ++i)
    {
        foot.ankle[i] = foot.clip[i] = ankle[i];
        foot.ball[i] = ball[i];
    }
    frame.ToWorld(frame.feet, ball, foot.clipAt);
    std::copy(foot.clipAt, foot.clipAt + 2, foot.ballAt);
    foot.clipLeg = Distance(PlaceOf(g, leg.upper), ankle);
    foot.slope = grade * ball[2]; // the model's +Z is ahead: a ramp that goes up ahead is higher under a foot in front
    foot.toes = leg.toes >= 0 ? ball[1] - foot.slope : leg.restToes;
    foot.step = plan != nullptr && plan->Of(k).planned ? &plan->Of(k) : nullptr;
    return foot;
}

// Where the foot is shown: at the held place, some centimetres off the clip's, it stood a tread too high at the edge of one
bool FootIk::FloorUnder(const std::vector<Affine>& g, int k, const Frame& frame, const FloorProbe& probe, const LegFrame& foot,
                        float& over) const
{
    const float held[2] = {m_lockAt[k][0] - foot.clipAt[0], m_lockAt[k][1] - foot.clipAt[1]};
    return FloorAt(g, k, frame, probe, foot, m_locked[k] ? held : foot.rest, over);
}

bool FootIk::FloorAt(const std::vector<Affine>& g, int k, const Frame& frame, const FloorProbe& probe, const LegFrame& foot,
                     const float off[2], float& over) const
{
    // the higher of the floor under the ankle and under the toes, so neither the heel nor the ball of the foot goes
    // into a step
    const float* feet = frame.feet;
    bool found = false;
    float floor = 0.0f;
    const int points[2] = {m_legs[k].foot, m_legs[k].toes};
    for (int point : points)
    {
        if (point < 0 || !probe)
        {
            continue;
        }
        float at[2];
        frame.ToWorld(feet, PlaceOf(g, point), at);
        float y = 0.0f;
        if (probe(at[0] + off[0], at[1] + off[1], feet[1] + m_s.reachUp + 0.05f, feet[1] - m_s.reachDown - 0.05f, y) &&
            (!found || y > floor))
        {
            floor = y;
            found = true;
        }
    }
    // none in the air (weight 0): followed there, the floor coming up from below was still in the lift at the
    // landing and pressed the feet into the ground
    over = found && frame.weight > 0.0f ? std::clamp(floor - feet[1] - foot.slope, -m_s.reachDown, m_s.reachUp) : 0.0f;
    return found;
}

// Rest. A foot two treads over or under the other steps to a floor near it, once she has stopped
void FootIk::Settle(const std::vector<Affine>& g, const Frame& frame, const FloorProbe& probe, LegFrame feet[2])
{
    const bool stopped =
        probe && frame.weight >= 0.5f && frame.speed < m_s.stepSpeed && feet[0].step == nullptr && feet[1].step == nullptr;
    float floor[2] = {};
    bool known[2] = {};
    for (int k = 0; k < 2; ++k)
    {
        LegFrame& foot = feet[k];
        const float dx = m_restAt[k][0] - foot.ballAt[0];
        const float dz = m_restAt[k][1] - foot.ballAt[1];
        const bool turned = std::fabs(std::remainder(frame.yaw - m_restYaw[k], 6.2831853f)) > m_s.stepTurn;
        if (m_rests[k] && (!stopped || turned || dx * dx + dz * dz > kRestLeave * kRestLeave))
        {
            m_rests[k] = false;
            StepOver(k, frame, foot);
        }
        if (m_rests[k])
        {
            foot.rest[0] = dx;
            foot.rest[1] = dz;
        }
        LeaveBehind(k, foot);
        known[k] = FloorUnder(g, k, frame, probe, foot, floor[k]);
    }
    // first the one further from the body's height or over no floor at all, then the other if that one found no place near it
    const auto off = [&](int k) { return known[k] ? std::fabs(floor[k]) : m_s.reachDown + m_s.reachUp; };
    const int first = off(0) > off(1) ? 0 : 1;
    for (const int k : {first, 1 - first})
    {
        const float other = known[1 - k] ? floor[1 - k] : 0.0f;
        float place[2];
        if (!stopped || (known[k] && std::fabs(floor[k] - other) <= m_s.restRise) || !FindRest(g, k, frame, probe, feet[k], other, place))
        {
            continue;
        }
        m_rests[k] = true;
        m_restYaw[k] = frame.yaw;
        for (int i = 0; i < 2; ++i)
        {
            m_restAt[k][i] = place[i];
            feet[k].rest[i] = place[i] - feet[k].ballAt[i];
        }
        StepOver(k, frame, feet[k]);
        known[k] = FloorUnder(g, k, frame, probe, feet[k], floor[k]);
    }
    for (int k = 0; k < 2; ++k)
    {
        LegFrame& foot = feet[k];
        if (m_rests[k])
        {
            float across[2];
            frame.ToModel(foot.rest[0], foot.rest[1], across);
            foot.ankle[0] += across[0];
            foot.ankle[2] += across[1];
            foot.ballAt[0] += foot.rest[0];
            foot.ballAt[1] += foot.rest[1];
        }
    }
}

// A jump of the body (a respawn, a link) is no slide: the foot is the clip's at once. Before the floor is looked for: under the place
// left behind there was none in reach, and she looked for one to rest at
void FootIk::LeaveBehind(int k, const LegFrame& foot)
{
    const float dx = m_lockAt[k][0] - foot.clipAt[0] - foot.rest[0];
    const float dz = m_lockAt[k][1] - foot.clipAt[1] - foot.rest[1];
    if (m_locked[k] && dx * dx + dz * dz > kJump * kJump * m_s.lockRelease * m_s.lockRelease)
    {
        m_locked[k] = m_step[k] = false;
        m_back[k][0] = m_back[k][1] = 0.0f;
        m_backSeconds[k] = BackSeconds(k); // after m_step, which BackSeconds reads
    }
}

bool FootIk::FindRest(const std::vector<Affine>& g, int k, const Frame& frame, const FloorProbe& probe, const LegFrame& foot,
                      float other, float place[2])
{
    Sought& last = m_sought[k];
    if (last.none && std::hypot(foot.clipAt[0] - last.ball[0], foot.clipAt[1] - last.ball[1]) < kRestMoved &&
        std::fabs(frame.feet[1] - last.height) < kRestMoved && std::fabs(other - last.other) < kRestMoved &&
        std::fabs(std::remainder(frame.yaw - last.yaw, 6.2831853f)) < kRestTurned)
    {
        return false;
    }
    last = Sought{false, {foot.clipAt[0], foot.clipAt[1]}, frame.feet[1], other, frame.yaw};
    const StepPlanSettings shoe; // its heel and tip, along the foot: one turned out has its heel to the side of the ball
    float ahead[2] = {foot.ball[0] - foot.clip[0], foot.ball[2] - foot.clip[2]};
    const float length = std::hypot(ahead[0], ahead[1]);
    ahead[0] = length > 0.01f ? ahead[0] / length : 0.0f;
    ahead[1] = length > 0.01f ? ahead[1] / length : 1.0f;
    const float side = k == 0 ? -1.0f : 1.0f;
    for (float far = kRestStep; far < kRestReach; far += kRestStep)
    {
        for (int i = 0; i < kRestWays; ++i)
        {
            const float way = 6.2831853f * static_cast<float>(i) / static_cast<float>(kRestWays);
            const float ball[3] = {foot.ball[0] + far * std::sin(way), 0.0f, foot.ball[2] + far * std::cos(way)};
            if (side * ball[0] < kRestAside || std::fabs(ball[2]) > kRestAhead)
            {
                continue; // over to the other foot's side, or too long a stride to stand in
            }
            bool flat = true;
            float under[3] = {};
            const float along[3] = {0.0f, -shoe.heel, shoe.tip};
            for (int j = 0; j < 3 && flat; ++j)
            {
                const float at[3] = {ball[0] + along[j] * ahead[0], 0.0f, ball[2] + along[j] * ahead[1]};
                float world[2];
                frame.ToWorld(frame.feet, at, world);
                flat = probe(world[0], world[1], frame.feet[1] + m_s.reachUp, frame.feet[1] - m_s.reachDown, under[j]) &&
                       std::fabs(under[j] - under[0]) < kRestLevel;
            }
            frame.ToWorld(frame.feet, ball, place);
            const float off[2] = {place[0] - foot.clipAt[0], place[1] - foot.clipAt[1]};
            float over = 0.0f; // measured as Settle will in the next frame: by another rule the step to it could begin without end
            if (flat && FloorAt(g, k, frame, probe, foot, off, over) && std::fabs(over - other) <= m_s.restRise)
            {
                return true;
            }
        }
    }
    last.none = true;
    return false;
}

void FootIk::StepOver(int k, const Frame& frame, const LegFrame& foot)
{
    float rest[2];
    frame.ToModel(foot.rest[0], foot.rest[1], rest);
    m_locked[k] = false;
    m_step[k] = m_climbs[k] = true;
    m_climbFrom[k] = m_lift[k];
    m_backSeconds[k] = 0.0f;
    m_back[k][0] = m_shown[k][0] - rest[0];
    m_back[k][1] = m_shown[k][2] - rest[1];
}

// 1. The lift: how much higher (> 0) or lower the floor under the foot is than the body's feet, eased
void FootIk::FollowFloor(const std::vector<Affine>& g, int k, const Frame& frame, const FloorProbe& probe, const LegFrame& foot)
{
    float want = 0.0f;
    FloorUnder(g, k, frame, probe, foot, want);
    const float ease = EaseShare(frame.dt, m_s.footSeconds);
    m_lift[k] = foot.step != nullptr ? foot.step->lift : m_first ? want : m_lift[k] + (want - m_lift[k]) * ease;
    m_climbs[k] = m_climbs[k] && foot.step == nullptr && m_step[k] && m_backSeconds[k] <= m_s.stepSeconds;
    if (m_climbs[k]) // to another floor: up first and then over, or over first and then down
    {
        const float u = BackShare(k);
        const float share = want > m_climbFrom[k] ? u / kClimbs : (u - 1.0f + kClimbs) / kClimbs;
        m_lift[k] = m_climbFrom[k] + (want - m_climbFrom[k]) * (1.0f - WayLeft(std::clamp(share, 0.0f, 1.0f)));
    }
}

// 1. No lower than a foot that stands: half way through a fade out of a crouch the hips of one pose and the legs of the
//    other put it into the ground
void FootIk::RaiseSunkFoot(int k, LegFrame& foot) const
{
    const Leg& leg = m_legs[k];
    // > 0: metres under the height at rest, of the ankle or of the toes, whichever is deeper
    const float sunk = std::max(leg.restAnkle - (foot.ankle[1] - foot.slope), leg.restToes - foot.toes) - kSoleGives;
    foot.ankle[1] += std::max(sunk, 0.0f);
}

// 1. The leg's weight: over swingSpeed a swinging foot is left to the clip. After RaiseSunkFoot: the raised ankle counts.
void FootIk::WeighFoot(int k, const Frame& frame, LegFrame& foot) const
{
    // the change is spread over half a metre a second
    const float swing = std::clamp((frame.speed - m_s.swingSpeed) / 0.5f, 0.0f, 1.0f);
    const float over = foot.ankle[1] - foot.slope - m_legs[k].restAnkle;
    foot.planted = 1.0f - Ease((over - m_s.plantedUnder) / (m_s.swingOver - m_s.plantedUnder));
    const float own = 1.0f - swing + swing * foot.planted;
    // a foot on the plan of a stair has the whole of it, and gives it back as it goes back to the clip's: at a run off the
    // end of a flight the weight fell in one frame, and the foot went 60 cm in it
    const float plan = foot.step != nullptr ? 1.0f : m_fromPlan[k] ? WayLeft(BackShare(k)) : 0.0f;
    foot.weight = frame.weight * (own + (1.0f - own) * plan);
}

bool FootIk::Stands(int k, const Frame& frame, const LegFrame& foot) const
{
    const Leg& leg = m_legs[k];
    // the ball's speed in the world: where it was a frame ago, put in the world at the present heading
    bool still = true;
    if (m_clipBefore && frame.dt > 0.0f)
    {
        float before[2];
        frame.ToWorld(m_feetBefore, m_clipBallBefore[k], before);
        const float dx = foot.clipAt[0] - before[0];
        const float dz = foot.clipAt[1] - before[1];
        still = dx * dx + dz * dz < m_s.lockSpeed * m_s.lockSpeed * frame.dt * frame.dt;
    }
    const bool low = leg.toes >= 0 ? foot.toes - leg.restToes < m_s.ballUnder : foot.planted >= 1.0f;
    return low && still && frame.weight >= 0.5f;
}

// Lock. Holds a foot that stands, or lets it go. The held place is the ball's in the world.
void FootIk::UpdateLock(const std::vector<Affine>& g, int k, const Frame& frame, const LegFrame& foot)
{
    const bool down = Stands(k, frame, foot);
    if (foot.step != nullptr) // a stair: the plan holds the foot, and what it is off by goes back when the plan ends
    {
        m_locked[k] = false;
        m_step[k] = false;
        frame.ToModel(foot.step->x, foot.step->z, m_back[k]);
        m_backSeconds[k] = 0.0f;
    }
    else if (m_locked[k])
    {
        // from the clip's ball to the held place, in the world; the ankle is moved by the same way
        const float dx = m_lockAt[k][0] - foot.ballAt[0];
        const float dz = m_lockAt[k][1] - foot.ballAt[1];
        const bool off = dx * dx + dz * dz > m_s.lockRelease * m_s.lockRelease;
        const bool turned =
            frame.speed < m_s.stepSpeed && std::fabs(std::remainder(frame.yaw - m_lockYaw[k], 6.2831853f)) > m_s.stepTurn;
        // a step waits for the other foot to be held again, so the two take turns
        const bool steps = (off || turned) && m_locked[1 - k];
        float held[2];
        frame.ToModel(dx, dz, held);
        if (!down || steps || Overreached(g, m_legs[k], foot.ankle, held[0], held[1]))
        {
            LetGo(g, k, frame, foot, dx, dz, down);
        }
    }
    else if (down && m_backSeconds[k] > BackSeconds(k)) // the way back shown to its end
    {
        m_locked[k] = true;
        m_lockAt[k][0] = foot.ballAt[0];
        m_lockAt[k][1] = foot.ballAt[1];
        m_lockYaw[k] = frame.yaw;
    }
}

void FootIk::LetGo(const std::vector<Affine>& g, int k, const Frame& frame, const LegFrame& foot, float dx, float dz, bool down)
{
    m_locked[k] = false;
    // what it was off by goes back across the model, from a place the leg reaches
    frame.ToModel(dx, dz, m_back[k]);
    const float share = ShareInReach(g, k, foot);
    m_back[k][0] *= share;
    m_back[k][1] *= share;
    // a step (lifted on its way back) only on the spot: moving, the clip's own stride carries the foot
    m_step[k] = down && frame.speed < m_s.stepSpeed;
    m_backSeconds[k] = 0.0f;
}

float FootIk::ShareInReach(const std::vector<Affine>& g, int k, const LegFrame& foot) const
{
    const Leg& leg = m_legs[k];
    if (!Overreached(g, leg, foot.ankle, m_back[k][0], m_back[k][1]))
    {
        return 1.0f;
    }
    // halved 12 times: `lo` is always in reach, `hi` never
    float lo = 0.0f;
    float hi = 1.0f;
    for (int i = 0; i < 12; ++i)
    {
        const float mid = 0.5f * (lo + hi);
        if (Overreached(g, leg, foot.ankle, mid * m_back[k][0], mid * m_back[k][1]))
        {
            hi = mid;
        }
        else
        {
            lo = mid;
        }
    }
    return lo;
}

// Lock, Steps. Moves the ankle to the plan's place, the held place, or along the way back to the clip's
void FootIk::MoveAcross(int k, const Frame& frame, LegFrame& foot)
{
    float across[2] = {0.0f, 0.0f}; // the place to show less the clip's (model x, z)
    if (foot.step != nullptr)
    {
        GoToPlan(k, frame.dt, across);
    }
    else if (m_locked[k])
    {
        frame.ToModel(m_lockAt[k][0] - foot.ballAt[0], m_lockAt[k][1] - foot.ballAt[1], across);
    }
    else if (m_backSeconds[k] <= BackSeconds(k))
    {
        GoBack(k, frame.dt, across, foot);
    }
    m_onPlan[k] = foot.step != nullptr;
    m_fromPlan[k] = m_onPlan[k] || (m_fromPlan[k] && m_backSeconds[k] <= BackSeconds(k));
    foot.ankle[0] += across[0];
    foot.ankle[2] += across[1];
}

void FootIk::GoToPlan(int k, float dt, float across[2])
{
    across[0] = m_back[k][0]; // UpdateLock has put the plan's offset there
    across[1] = m_back[k][1];
    // from where the foot was shown over to the plan: a start on a stair took a held foot to its tread in one frame
    if (!m_onPlan[k])
    {
        m_planSeconds[k] = 0.0f;
        m_toPlan[k][0] = m_shown[k][0] - across[0];
        m_toPlan[k][1] = m_shown[k][1] - m_lift[k];
        m_toPlan[k][2] = m_shown[k][2] - across[1];
    }
    m_planSeconds[k] += dt;
    // at kToPlanSpeed, in the time of a step at most: longer for a few centimetres, a foot was under its tread meanwhile
    const float far = Length(m_toPlan[k]);
    const float whole = std::min(std::max(far / kToPlanSpeed, m_s.lockReturnSeconds), m_s.stepSeconds);
    const float left = WayLeft(whole > 0.0f ? std::min(m_planSeconds[k] / whole, 1.0f) : 1.0f);
    across[0] += m_toPlan[k][0] * left;
    across[1] += m_toPlan[k][2] * left;
    m_lift[k] += m_toPlan[k][1] * left;
    // a plan that ends before the foot is over: the way back begins where the foot is, short of the plan's place
    m_back[k][0] = across[0];
    m_back[k][1] = across[1];
}

void FootIk::GoBack(int k, float dt, float across[2], LegFrame& foot)
{
    const float back = BackSeconds(k);
    const float u = BackShare(k);
    const float left = WayLeft(u);
    across[0] = m_back[k][0] * left;
    across[1] = m_back[k][1] * left;
    if (m_step[k])
    {
        // sin^2: up and down with no speed at either end (a sine starts at full speed: 2.5 cm in its
        // first frame)
        const float lifted = std::sin(3.14159265f * u);
        // as high as the step is long: a foot 2 cm off its place that was lifted in full read as a stamp
        const float length = std::sqrt(m_back[k][0] * m_back[k][0] + m_back[k][1] * m_back[k][1]);
        foot.ankle[1] += m_s.stepHeight * std::min(length / std::max(m_s.lockRelease, 1.0e-3f), 1.0f) * lifted * lifted;
    }
    // WHY the end shown once: a way back cut off at its last whole frame left the foot short of the clip's
    // ankle (and a step still lifted), and the lock that came next put it there in one frame
    m_backSeconds[k] = m_backSeconds[k] < back ? std::min(back, m_backSeconds[k] + dt) : back + 1.0f;
}

// 2. The hips go down by the lower foot's drop, so that leg can reach its floor, and by the landing's dip; then further
//    where a leg would still be pulled straight. m_drop is a height (< 0: down), dip and m_reachDrop are depths (> 0: down).
void FootIk::LowerHips(const SkinModel& model, const Frame& frame, const LegFrame feet[2], float rise, float dip,
                       std::vector<Affine>& g, std::vector<Affine>& turns)
{
    const float ease = EaseShare(frame.dt, m_s.hipsSeconds);
    // With both feet higher than the body (it stands over the back of a tread) they rise: the knees stayed bent.
    // On a stair the clip is keyed on the ramp and each tread is as often over it as under: the hips go by the mean.
    const bool stair = feet[0].step != nullptr && feet[1].step != nullptr;
    // a stair, or the edge of one: a foot has a floor of its own
    const bool uneven = m_fromPlan[0] || m_fromPlan[1] || std::fabs(m_lift[0]) > kUneven || std::fabs(m_lift[1]) > kUneven;
    const float left = feet[0].weight * m_lift[0];
    const float right = feet[1].weight * m_lift[1];
    const float dropWant = stair ? 0.5f * (left + right) : std::clamp(std::min(left, right), -m_s.hipsDropMax, kHipsRise);
    m_drop = m_first ? dropWant : m_drop + (dropWant - m_drop) * ease;
    // what is not the clip's rise in the hips' place row is the pose's side; read once, before the row is written
    const Affine& toHips = model.joints[static_cast<std::size_t>(m_hips)].inverseBind;
    float side[3];
    for (int col = 0; col < 3; ++col)
    {
        side[col] = turns[static_cast<std::size_t>(m_hips)].m[3][col] - rise * toHips.m[1][col];
    }
    const float height = rise + m_drop - dip;
    SetHipsHeight(model, m_hips, side, height, turns);
    g = PoseGlobals(model, turns);
    // down at once (eased down, a leg was pulled straight for some frames first), back up eased like the drop
    // (taken away at once, it moved both knees in the frame a held foot was let go). Over treads eased both ways: a foot
    // going down to its next tread asked for 20 cm in one frame, and a leg straight for a moment shows less than that
    const float reachDrop = ReachDrop(g, feet); // from the hips as just lowered
    m_reachDrop = m_first || (reachDrop > m_reachDrop && !uneven) ? reachDrop : m_reachDrop + (reachDrop - m_reachDrop) * ease;
    if (m_reachDrop > 0.0f)
    {
        SetHipsHeight(model, m_hips, side, height - m_reachDrop, turns);
        g = PoseGlobals(model, turns);
    }
}

// So no leg must reach further than it can with lockKneeMin of bend (or than the clip reaches, if that is further): the
// hips held over a lower floor pulled a leg straight where the clip had bent it, and it snapped back when the target
// came in reach again. For a leg at weight w its target t, hip p: the hips go down by d where
// (p.y - d - t.y)^2 + h^2 = most^2, h the level distance of p and t.
float FootIk::ReachDrop(const std::vector<Affine>& g, const LegFrame feet[2]) const
{
    float reachDrop = 0.0f;
    for (int k = 0; k < 2; ++k)
    {
        const Leg& leg = m_legs[k];
        const LegFrame& foot = feet[k];
        const float* hip = PlaceOf(g, leg.upper);
        const float* knee = PlaceOf(g, leg.lower);
        const float thigh = Distance(hip, knee);
        const float shin = Distance(knee, PlaceOf(g, leg.foot));
        const float most = std::max(ReachAtBend(thigh, shin, m_s.lockKneeMin), foot.clipLeg);
        const float t[3] = {foot.ankle[0], foot.ankle[1] + m_lift[k], foot.ankle[2]};
        const float h2 = (hip[0] - t[0]) * (hip[0] - t[0]) + (hip[2] - t[2]) * (hip[2] - t[2]);
        const float up = hip[1] - t[1];
        // a foot on its way back from a stair's plan is in the air: the hips do not go down for it
        const bool back = foot.step == nullptr && m_fromPlan[k];
        if (foot.weight > 0.0f && !back && h2 < most * most && up * up + h2 > most * most)
        {
            reachDrop = std::max(reachDrop, foot.weight * (up - std::sqrt(most * most - h2)));
        }
    }
    return std::min(reachDrop, std::max(0.0f, m_s.hipsDropMax + m_drop));
}

// 3. The ankle from where the lowered hips put it toward the clip's ankle on its own floor, by its weight
void FootIk::SolveLeg(const SkinModel& model, int k, const LegFrame& foot, std::vector<Affine>& g,
                      std::vector<Affine>& turns) const
{
    const Leg& leg = m_legs[k];
    const float* now = PlaceOf(g, leg.foot);
    float target[3];
    for (int i = 0; i < 3; ++i)
    {
        const float full = foot.ankle[i] + (i == 1 ? m_lift[k] : 0.0f);
        target[i] = now[i] + (full - now[i]) * foot.weight;
    }
    float gap[3];
    Sub(target, now, gap);
    if (Length(gap) < 1.0e-5f)
    {
        return; // already there (no weight, flat ground)
    }
    const float pole[3] = {0.0f, 0.0f, 1.0f}; // a straight leg bends its knee forward, the model's front
    float faces[3];
    KneeFaces(leg.restUpper, g[static_cast<std::size_t>(leg.upper)], faces);
    // the foot keeps the turn the clip gave it in the model (the sole as the clip set it), at the new ankle; a copy,
    // for SetLimb writes `g`
    const Affine footTurn = g[static_cast<std::size_t>(leg.foot)];
    SetLimb(model, g, turns, leg.upper, leg.lower, leg.foot, target, pole, faces, footTurn);
}

// What the next frame measures the ball's speed from, and where the feet are shown. Last, for the steps above still ask for m_first
void FootIk::RememberFrame(const std::vector<Affine>& g, const Frame& frame, const LegFrame feet[2])
{
    for (int k = 0; k < 2; ++k)
    {
        // a leg goes `weight` of the way from where the lowered hips had its foot (SolveLeg): the whole of that way is kept, for the
        // weight of the next frame is another one
        const float* ankle = PlaceOf(g, m_legs[k].foot);
        const float whole = feet[k].weight > 0.01f ? 1.0f / feet[k].weight : 0.0f;
        for (int i = 0; i < 3; ++i)
        {
            m_shown[k][i] = whole > 0.0f ? feet[k].hung[i] + whole * (ankle[i] - feet[k].hung[i]) - feet[k].clip[i] : 0.0f;
        }
    }
    for (int i = 0; i < 3; ++i)
    {
        m_feetBefore[i] = frame.feet[i];
        m_clipBallBefore[0][i] = feet[0].ball[i];
        m_clipBallBefore[1][i] = feet[1].ball[i];
    }
    m_clipBefore = true;
    m_first = false;
}

} // namespace dl
