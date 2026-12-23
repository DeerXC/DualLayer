// ArmFollow.cpp - the arms follow the body a little late (render/ArmFollow.h).
#include "render/ArmFollow.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kZeta = 0.55f;            // the springs' damping: they swing past by an eighth of the way
constexpr float kStepMax = 1.0f / 240.0f; // UNITS: seconds: the longest step
constexpr float kLeast = 0.01f;           // UNITS: seconds: sooner than this is not late (and the steps would be too long for it)

/// The rotation part of `a`.
Affine TurnOnly(Affine a)
{
    a.m[3][0] = a.m[3][1] = a.m[3][2] = 0.0f;
    return a;
}

/// The turn `a` as its axis times its angle (the short way round).
void ToVector(const Affine& a, float out[3])
{
    const Quat q = AffineToQuat(a); // w >= 0
    const float s = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z);
    const float k = s > 1.0e-6f ? 2.0f * std::atan2(s, q.w) / s : 2.0f;
    out[0] = q.x * k, out[1] = q.y * k, out[2] = q.z * k;
}

Affine FromVector(const float v[3])
{
    const float angle = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    if (angle < 1.0e-6f)
    {
        return Affine{};
    }
    const float axis[3] = {v[0] / angle, v[1] / angle, v[2] / angle};
    return RotationAxis(axis, angle);
}

} // namespace

bool ArmFollow::Set(const SkinModel& model, const ArmFollowSettings& settings)
{
    m_s = settings;
    m_started = false;
    static const char* const kNames[2][3] = {{"leftUpperArm", "leftLowerArm", "leftHand"},
                                             {"rightUpperArm", "rightLowerArm", "rightHand"}};
    bool whole = true;
    for (int side = 0; side < 2; ++side)
    {
        for (int k = 0; k < 3; ++k)
        {
            m_joints[side][k] = FindJoint(model, kNames[side][k]);
            whole = whole && m_joints[side][k] >= 0;
        }
    }
    if (!whole)
    {
        m_joints[0][0] = -1;
    }
    return whole;
}

void ArmFollow::Follow(Follower& f, const Affine& target, float late, float dt) const
{
    if (!m_started || !(late >= kLeast))
    {
        f = Follower{};
        f.at = f.target = AffineToQuat(target);
        return;
    }
    const float w0 = 2.0f * kZeta / late;
    Affine at = QuatToAffine(f.at);
    float left[3];
    // the pose moves on through the frame, not at its start: else the arm is less late the longer the frame
    const int steps = (std::max)(1, static_cast<int>(std::ceil(dt / kStepMax)));
    const float h = dt / static_cast<float>(steps);
    const Quat to = AffineToQuat(target);
    for (int n = 1; n <= steps; ++n)
    {
        const Affine now = QuatToAffine(Slerp(f.target, to, static_cast<float>(n) / static_cast<float>(steps)));
        ToVector(Compose(Inverse(at), now), left); // row vectors: at * left = now
        float step[3];
        for (int k = 0; k < 3; ++k)
        {
            f.speed[k] += (w0 * w0 * left[k] - 2.0f * kZeta * w0 * f.speed[k]) * h;
            step[k] = f.speed[k] * h;
        }
        at = Compose(at, FromVector(step));
    }
    f.target = to;
    ToVector(Compose(Inverse(target), at), left);
    const float far = std::sqrt(left[0] * left[0] + left[1] * left[1] + left[2] * left[2]);
    if (far > kFar)
    {
        for (float& x : left)
        {
            x *= kFar / far;
        }
        at = Compose(target, FromVector(left));
    }
    f.at = AffineToQuat(at);
}

void ArmFollow::Apply(const SkinModel& model, ClipPose& pose, float dt)
{
    if (m_joints[0][0] < 0)
    {
        return;
    }
    // a long frame (a load, a window dragged) is no motion to come late to
    m_started = m_started && dt < 0.25f;
    for (int side = 0; side < 2; ++side)
    {
        const auto turn = [&](int k) -> Quat& { return pose.turns[static_cast<std::size_t>(m_joints[side][k])]; };
        const auto rest = [&](int k) {
            return TurnOnly(model.joints[static_cast<std::size_t>(m_joints[side][k])].localBind);
        };
        // the hand against the shoulder, as the pose has it (global = turn * localBind * the parent's)
        const Affine upper = QuatToAffine(turn(0));
        const Affine hand = Compose(
            Compose(QuatToAffine(turn(2)), rest(2)),
            Compose(Compose(QuatToAffine(turn(1)), rest(1)), upper));
        Follow(m_followers[side][0], upper, 0.5f * m_s.arm, dt);
        turn(0) = m_followers[side][0].at;
        Follow(m_followers[side][1], QuatToAffine(turn(1)), m_s.arm, dt);
        turn(1) = m_followers[side][1].at;
        Follow(m_followers[side][2], hand, m_s.hand, dt);
        const Affine arm = Compose(Compose(QuatToAffine(turn(1)), rest(1)), QuatToAffine(turn(0)));
        turn(2) = AffineToQuat(Compose(QuatToAffine(m_followers[side][2].at), Inverse(Compose(rest(2), arm))));
    }
    m_started = true;
}

} // namespace dl
