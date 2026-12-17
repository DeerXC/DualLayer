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

/// The turn of joint `j` in `pose` with a turn in model space put before it: F = G0 R G0^T, then F * turn
/// (row vectors; see the header, step 4). `bank` turns round the figure's ahead (+Z), `pitch` round its across (+X).
void TurnInModelSpace(const std::vector<Affine>& rest, ClipPose& pose, int j, float bank, float pitch)
{
    if (j < 0 || static_cast<std::size_t>(j) >= pose.turns.size())
    {
        return;
    }
    static const float ahead[3] = {0.0f, 0.0f, 1.0f};
    static const float across[3] = {1.0f, 0.0f, 0.0f};
    // a turn of +a round +Z takes up toward -X (row vectors, as XMMatrixRotationZ), so a lean to the right is -bank;
    // a turn of +a round +X takes up toward +Z, the front: a lean forward is +pitch
    const Affine r = Compose(RotationAxis(across, pitch), RotationAxis(ahead, -bank));
    const Affine g0 = TurnOnly(rest[static_cast<std::size_t>(j)]);
    const Affine f = Compose(Compose(g0, r), Inverse(g0));
    pose.turns[static_cast<std::size_t>(j)] =
        AffineToQuat(Compose(f, QuatToAffine(pose.turns[static_cast<std::size_t>(j)])));
}

} // namespace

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
    m_s = settings;
    m_spine = FindJoint(model, "spine");
    m_chest = FindJoint(model, "chest");
    m_upperChest = FindJoint(model, "upperChest");
    m_neck = FindJoint(model, "neck");
    m_head = FindJoint(model, "head");
    m_started = false;
    m_bank = LeanSpring{};
    m_pitch = LeanSpring{};
    return Ready();
}

void Lean::Update(float speed, float yaw, float dt, float weight)
{
    if (!m_started || dt <= 0.0f)
    {
        m_started = true;
        m_lastSpeed = speed;
        m_lastYaw = yaw;
        return;
    }
    // 1. the accelerations: across v * w toward the inside of the turn, along the change of speed
    float yawRate = std::remainder(yaw - m_lastYaw, 6.2831853f) / dt;
    if (std::fabs(yawRate) > m_s.yawRateMax)
    {
        yawRate = 0.0f;
    }
    const float across = speed * yawRate;
    const float along = (speed - m_lastSpeed) / dt;
    m_lastSpeed = speed;
    m_lastYaw = yaw;
    // 2. the lean that balances them, as much of it as the gain shows, clamped
    weight = Clamp(weight, 0.0f, 1.0f);
    m_bankTarget = weight * Clamp(m_s.bankGain * std::atan(across / kGravity), -m_s.bankMax, m_s.bankMax);
    m_pitchTarget = weight * Clamp(m_s.pitchGain * std::atan(along / kGravity), -m_s.pitchMax, m_s.pitchMax);
    // 3. the springs follow
    m_bank.Step(m_bankTarget, m_s.frequency, m_s.damping, dt);
    m_pitch.Step(m_pitchTarget, m_s.frequency, m_s.damping, dt);
}

void Lean::Apply(const SkinModel& model, ClipPose& pose) const
{
    if (!Ready() || (m_bank.x == 0.0f && m_pitch.x == 0.0f))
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
}

} // namespace dl
