// ArmSway.cpp - the arms have weight (render/ArmSway.h).
#include "render/ArmSway.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kStepMax = 1.0f / 240.0f; // UNITS: seconds
constexpr float kArm = 2.7f;     // UNITS: 1 / metres: d / k^2 of a whole arm (a rod of 0.55 m)
constexpr float kForearm = 4.5f; // .. of a forearm with its hand
constexpr float kElbowQuicker = 1.3f; // the shorter rod is held by the quicker spring
constexpr float kAcross = 2.0f;  // UNITS: metres in a frame that are no motion

void Cross(const float a[3], const float b[3], float out[3])
{
    out[0] = a[1] * b[2] - a[2] * b[1];
    out[1] = a[2] * b[0] - a[0] * b[2];
    out[2] = a[0] * b[1] - a[1] * b[0];
}

float Length(const float v[3])
{
    return std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
}

/// The direction `v` of the space that `frame` leads to, in the axes of the one it comes from.
void InAxesOf(const Affine& frame, const float v[3], float out[3])
{
    for (int i = 0; i < 3; ++i)
    {
        out[i] = v[0] * frame.m[i][0] + v[1] * frame.m[i][1] + v[2] * frame.m[i][2];
    }
}

Quat Turned(const Quat& q, const float axis[3], float angle)
{
    return angle == 0.0f ? q : AffineToQuat(Compose(QuatToAffine(q), RotationAxis(axis, angle)));
}

} // namespace

void ArmSway::SetSettings(const ArmSwaySettings& settings)
{
    const ArmSwaySettings d;
    const auto held = [](float v, float lo, float hi, float other) { return std::isfinite(v) ? std::clamp(v, lo, hi) : other; };
    m_s.gain = held(settings.gain, 0.0f, 3.0f, d.gain);
    m_s.swings = held(settings.swings, 0.5f, 6.0f, d.swings);
    m_s.damping = held(settings.damping, 0.1f, 2.0f, d.damping);
}

bool ArmSway::Set(const SkinModel& model, const ArmSwaySettings& settings)
{
    SetSettings(settings);
    m_frames = 0;
    bool whole = true;
    for (int side = 0; side < 2; ++side)
    {
        Arm& a = m_arms[side];
        a = Arm{};
        a.upper = FindJoint(model, side == 0 ? "leftUpperArm" : "rightUpperArm");
        a.lower = FindJoint(model, side == 0 ? "leftLowerArm" : "rightLowerArm");
        a.hand = FindJoint(model, side == 0 ? "leftHand" : "rightHand");
        if (a.upper < 0 || a.lower < 0 || a.hand < 0)
        {
            whole = false;
            continue;
        }
        // the figure is modelled with its arms out: the elbow closes ahead, about the upright axis (tools/skin/rig.py)
        const float up[3] = {0.0f, side == 0 ? 1.0f : -1.0f, 0.0f};
        InAxesOf(Inverse(model.joints[static_cast<std::size_t>(a.lower)].inverseBind), up, a.hinge);
        const float length = Length(a.hinge);
        for (float& x : a.hinge)
        {
            x = length > 0.0f ? x / length : 0.0f;
        }
    }
    if (!whole)
    {
        m_arms[0].upper = -1;
    }
    return whole;
}

float ArmSway::Away(int side) const
{
    return Length(m_arms[side].turn);
}

void ArmSway::Apply(const SkinModel& model, ClipPose& pose, int hips, const Affine& place, float dt, bool loose)
{
    if (m_arms[0].upper < 0 || !(dt > 0.0f))
    {
        return;
    }
    const std::vector<Affine> g = PoseGlobals(model, PoseTurns(model, pose, hips));
    bool anew = dt > 0.25f;
    float now[2][3];
    for (int side = 0; side < 2; ++side)
    {
        TransformPoint(place, g[static_cast<std::size_t>(m_arms[side].upper)].m[3], now[side]);
        const float way[3] = {now[side][0] - m_arms[side].last[0], now[side][1] - m_arms[side].last[1], now[side][2] - m_arms[side].last[2]};
        anew = anew || !(m_frames == 0 || Length(way) < kAcross);
    }
    m_frames = anew ? 0 : m_frames;
    const int steps = std::max(1, static_cast<int>(std::ceil(dt / kStepMax)));
    const float h = dt / static_cast<float>(steps);
    const float w0 = 6.2831853f * m_s.swings;
    for (int side = 0; side < 2; ++side)
    {
        Arm& a = m_arms[side];
        float push[3] = {0.0f, 0.0f, 0.0f}; // e, in the world
        for (int i = 0; i < 3; ++i)
        {
            const float speed = m_frames > 0 ? (now[side][i] - a.last[i]) / dt : 0.0f;
            push[i] = m_frames > 1 ? a.went[i] - speed : 0.0f;
            a.last[i] = now[side][i];
            a.went[i] = speed;
        }
        if (m_frames == 0)
        {
            std::fill(a.turn, a.turn + 3, 0.0f);
            std::fill(a.speed, a.speed + 3, 0.0f);
            a.bend = a.bendSpeed = 0.0f;
        }
        const float kick = Length(push);
        const float share = loose && std::isfinite(kick) ? m_s.gain / dt * (kick > kMostKick ? kMostKick / kick : 1.0f) : 0.0f;
        for (float& e : push)
        {
            e = share > 0.0f ? e * share : 0.0f;
        }
        float e[3]; // in the figure
        InAxesOf(place, push, e);
        const auto rod = [&](int from, int to, float per, float out[3])
        {
            const float* p = g[static_cast<std::size_t>(from)].m[3];
            const float* q = g[static_cast<std::size_t>(to)].m[3];
            float u[3] = {q[0] - p[0], q[1] - p[1], q[2] - p[2]};
            const float k = per / std::max(Length(u), 1.0e-4f);
            for (float& x : u)
            {
                x *= k;
            }
            float turn[3];
            Cross(u, e, turn);
            // the axes the joint is turned in: its rest carried by its parent as posed
            const SkinJoint& j = model.joints[static_cast<std::size_t>(from)];
            InAxesOf(j.parent >= 0 ? Compose(j.localBind, g[static_cast<std::size_t>(j.parent)]) : j.localBind, turn, out);
        };
        float whole[3];
        float fore[3];
        rod(a.upper, a.hand, kArm, whole);
        rod(a.lower, a.hand, kForearm, fore);
        const float close = fore[0] * a.hinge[0] + fore[1] * a.hinge[1] + fore[2] * a.hinge[2];
        const float w1 = w0 * kElbowQuicker;
        for (int n = 0; n < steps; ++n)
        {
            for (int i = 0; i < 3; ++i)
            {
                a.speed[i] += (whole[i] - w0 * w0 * a.turn[i] - 2.0f * m_s.damping * w0 * a.speed[i]) * h;
                a.turn[i] += a.speed[i] * h;
            }
            a.bendSpeed += (close - w1 * w1 * a.bend - 2.0f * m_s.damping * w1 * a.bendSpeed) * h;
            a.bend += a.bendSpeed * h;
        }
        const float far = Length(a.turn);
        if (far > kFar)
        {
            for (int i = 0; i < 3; ++i)
            {
                a.turn[i] *= kFar / far;
                a.speed[i] *= 0.5f; // the end of the joint takes it
            }
        }
        const float bend = std::clamp(a.bend, -kOpens, kCloses);
        a.bendSpeed = bend != a.bend ? 0.0f : a.bendSpeed;
        a.bend = bend;
        const float angle = Length(a.turn);
        if (angle > 1.0e-6f)
        {
            const float axis[3] = {a.turn[0] / angle, a.turn[1] / angle, a.turn[2] / angle};
            Quat& q = pose.turns[static_cast<std::size_t>(a.upper)];
            q = Turned(q, axis, angle);
        }
        Quat& q = pose.turns[static_cast<std::size_t>(a.lower)];
        q = Turned(q, a.hinge, a.bend);
    }
    m_frames = std::min(m_frames + 1, 2);
}

} // namespace dl
