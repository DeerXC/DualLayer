// Lean.cpp - the body leans into a turn and with a change of speed (render/Lean.h).
#include "render/Lean.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kGravity = 9.81f;   // UNITS: m/s^2
constexpr float kStepMax = 1.0f / 120.0f; // UNITS: seconds: the longest step of the springs

float Clamp(float x, float lo, float hi)
{
    return (std::min)((std::max)(x, lo), hi);
}

/// The rotation part of `a` (its place row set to 0).
Affine TurnOnly(Affine a)
{
    a.m[3][0] = a.m[3][1] = a.m[3][2] = 0.0f;
    return a;
}

/// `bank` turns round the figure's ahead (+Z), `pitch` round its across (+X).
void TurnInModelSpace(const std::vector<Affine>& rest, ClipPose& pose, int j, float bank, float pitch)
{
    static const float ahead[3] = {0.0f, 0.0f, 1.0f};
    static const float across[3] = {1.0f, 0.0f, 0.0f};
    // a turn of +a round +Z takes up toward -X (row vectors, as XMMatrixRotationZ), so a lean to the right is -bank;
    // a turn of +a round +X takes up toward +Z, the front: a lean forward is +pitch
    TurnJointInModel(rest, pose, j, Compose(RotationAxis(across, pitch), RotationAxis(ahead, -bank)));
}

/// x held to lo .. hi; a value that is not a number is `fallback`. WHY: min and max pass NaN through.
float Held(float x, float lo, float hi, float fallback)
{
    return std::isfinite(x) ? Clamp(x, lo, hi) : fallback;
}

} // namespace

void TurnJointInModel(const std::vector<Affine>& rest, ClipPose& pose, int j, const Affine& r)
{
    if (j < 0 || static_cast<std::size_t>(j) >= pose.turns.size())
    {
        return;
    }
    const Affine g0 = TurnOnly(rest[static_cast<std::size_t>(j)]);
    const Affine f = Compose(Compose(g0, r), Inverse(g0));
    pose.turns[static_cast<std::size_t>(j)] =
        AffineToQuat(Compose(f, QuatToAffine(pose.turns[static_cast<std::size_t>(j)])));
}

LeanSettings Clamped(const LeanSettings& s)
{
    const LeanSettings d{};
    LeanSettings c = s;
    c.bankGain = Held(s.bankGain, 0.0f, 2.0f, d.bankGain);
    c.pitchGain = Held(s.pitchGain, 0.0f, 2.0f, d.pitchGain);
    c.fold = Held(s.fold, 0.0f, 5.0f, d.fold);
    c.open = Held(s.open, 0.0f, 4.0f, d.open);
    c.bankMax = Held(s.bankMax, 0.0f, 0.6f, d.bankMax);
    c.pitchMax = Held(s.pitchMax, 0.0f, 0.6f, d.pitchMax);
    c.frequency = Held(s.frequency, 1.0f, 40.0f, d.frequency);
    c.damping = Held(s.damping, 0.0f, 2.0f, d.damping);
    c.headKeep = Held(s.headKeep, 0.0f, 1.0f, d.headKeep);
    c.aheadGain = Held(s.aheadGain, 0.0f, 1.0f, d.aheadGain);
    c.aheadMax = Held(s.aheadMax, 0.0f, 1.0f, d.aheadMax);
    c.yawRateMax = Held(s.yawRateMax, 1.0f, 60.0f, d.yawRateMax);
    return c;
}

LeanSettings ReadLeanSettings(const Config& config)
{
    LeanSettings s;
    s.bankGain = config.GetFloat("motion", "lean_bank_gain", s.bankGain);
    s.pitchGain = config.GetFloat("motion", "lean_pitch_gain", s.pitchGain);
    s.fold = config.GetFloat("motion", "landing_fold", s.fold);
    s.open = config.GetFloat("motion", "landing_open", s.open);
    s.bankMax = config.GetFloat("motion", "lean_bank_max", s.bankMax);
    s.pitchMax = config.GetFloat("motion", "lean_pitch_max", s.pitchMax);
    s.frequency = config.GetFloat("motion", "lean_frequency", s.frequency);
    s.damping = config.GetFloat("motion", "lean_damping", s.damping);
    s.aheadGain = config.GetFloat("motion", "turn_ahead", s.aheadGain);
    s.headKeep = config.GetFloat("motion", "lean_head_keep", s.headKeep);
    return Clamped(s);
}

void LeanSpring::Step(float target, float w0, float zeta, float dt)
{
    while (dt > 0.0f)
    {
        const float h = (std::min)(dt, kStepMax);
        v += (w0 * w0 * (target - x) - 2.0f * zeta * w0 * v) * h;
        x += v * h;
        dt -= h;
    }
}

bool Lean::Set(const SkinModel& model, const LeanSettings& settings)
{
    m_s = Clamped(settings);
    m_spine = FindJoint(model, "spine");
    m_chest = FindJoint(model, "chest");
    m_upperChest = FindJoint(model, "upperChest");
    m_neck = FindJoint(model, "neck");
    m_head = FindJoint(model, "head");
    m_arms[0] = FindJoint(model, "leftUpperArm");
    m_arms[1] = FindJoint(model, "rightUpperArm");
    Restart();
    return Ready();
}

void Lean::Restart()
{
    m_started = false;
    m_bankTarget = 0.0f;
    m_pitchTarget = 0.0f;
    m_bank = LeanSpring{};
    m_pitch = LeanSpring{};
    m_open = LeanSpring{};
    m_ahead = LeanSpring{};
    m_aheadChest = LeanSpring{};
}

void Lean::Update(float speed, float yaw, float dt, float weight, float sunk, float left)
{
    if (!m_started || dt <= 0.0f)
    {
        m_started = true;
        m_lastSpeed = speed;
        m_lastYaw = yaw;
        return;
    }
    // 1. the accelerations: across v * w toward the inside of the turn, along the change of speed
    // WHY clamped and not dropped: the avatar turns toward the stick by 22 x the error per second (TownSession), far
    // above any cap at the start of a sharp turn; a turn dropped above the cap began with no lean and then jumped to
    // the most at a frame that hung on the frame rate. A heading set, not turned to, goes through Restart.
    const float yawRate =
        Clamp(std::remainder(yaw - m_lastYaw, 6.2831853f) / dt, -m_s.yawRateMax, m_s.yawRateMax);
    const float across = speed * yawRate;
    const float along = (speed - m_lastSpeed) / dt;
    m_lastSpeed = speed;
    m_lastYaw = yaw;
    // 2. the lean that balances them, as much of it as the gain shows, clamped
    weight = Clamp(weight, 0.0f, 1.0f);
    m_bankTarget = weight * Clamp(m_s.bankGain * std::atan(across / kGravity), -m_s.bankMax, m_s.bankMax);
    m_pitchTarget = weight * Clamp(m_s.pitchGain * std::atan(along / kGravity), -m_s.pitchMax, m_s.pitchMax) + m_s.fold * sunk;
    // 3. the springs follow
    m_bank.Step(m_bankTarget, m_s.frequency, m_s.damping, dt);
    m_pitch.Step(m_pitchTarget, m_s.frequency, m_s.damping, dt);
    const float ahead = weight * Clamp(m_s.aheadGain * left, -m_s.aheadMax, m_s.aheadMax);
    m_ahead.Step(ahead, 3.0f * m_s.frequency, 1.0f, dt);              // the head at once ..
    m_aheadChest.Step(0.65f * ahead, 2.0f * m_s.frequency, 1.0f, dt); // .. the chest after it, less far
    m_open.Step(m_s.open * sunk, 2.0f * m_s.frequency, 1.0f, dt); // sooner than the back: clear of the thighs as they bend
}

void Lean::Apply(const SkinModel& model, ClipPose& pose) const
{
    if (!Ready() || (m_bank.x == 0.0f && m_pitch.x == 0.0f && m_open.x == 0.0f && m_ahead.x == 0.0f && m_aheadChest.x == 0.0f))
    {
        return;
    }
    const std::vector<Affine> rest = RestGlobals(model);
    // 4. shared down the back: the lower joints carry more, as a back bends most low
    const float shares[3] = {0.4f, 0.35f, 0.25f};
    const int back[3] = {m_spine, m_chest, m_upperChest};
    for (int k = 0; k < 3; ++k)
    {
        TurnInModelSpace(rest, pose, back[k], shares[k] * m_bank.x, shares[k] * m_pitch.x);
    }
    const float keep = -0.5f * m_s.headKeep;
    TurnInModelSpace(rest, pose, m_neck, keep * m_bank.x, keep * m_pitch.x);
    TurnInModelSpace(rest, pose, m_head, keep * m_bank.x, keep * m_pitch.x);
    // 6. the turn from above: the chest comes to two thirds of it, the neck and the head share what the chest has not
    static const float up[3] = {0.0f, 1.0f, 0.0f}; // a turn round +Y takes the front (+Z) to the right (+X)
    TurnJointInModel(rest, pose, m_upperChest >= 0 ? m_upperChest : m_chest, RotationAxis(up, m_aheadChest.x));
    TurnJointInModel(rest, pose, m_neck, RotationAxis(up, 0.5f * (m_ahead.x - m_aheadChest.x)));
    TurnJointInModel(rest, pose, m_head, RotationAxis(up, 0.5f * (m_ahead.x - m_aheadChest.x)));
    // 5. the arms, after their own turn, so round the axis ahead of the chest however they hang (as TurnFigure the hips)
    const float ahead[3] = {0.0f, 0.0f, 1.0f};
    for (int side = 0; side < 2; ++side)
    {
        if (m_arms[side] >= 0)
        {
            Quat& turn = pose.turns[static_cast<std::size_t>(m_arms[side])];
            const Affine out = dl::TurnInModelSpace(model, m_arms[side], ahead, side == 0 ? -m_open.x : m_open.x);
            turn = AffineToQuat(Compose(QuatToAffine(turn), out));
        }
    }
}

} // namespace dl
