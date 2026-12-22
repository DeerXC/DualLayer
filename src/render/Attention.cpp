// Attention.cpp - the look of the head and the life of a still body (render/Attention.h).
#include "render/Attention.h"

#include "render/Lean.h" // TurnJointInModel

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

const float kUp[3] = {0.0f, 1.0f, 0.0f};
const float kAhead[3] = {0.0f, 0.0f, 1.0f};
const float kAcross[3] = {1.0f, 0.0f, 0.0f};

float Smoothstep(float u)
{
    u = std::clamp(u, 0.0f, 1.0f);
    return u * u * (3.0f - 2.0f * u);
}

/// A turn round +Y by `yaw` (it takes +Z toward +X: a look to the right) after one round +X by `pitch` (+pitch takes
/// +Z toward -Y, a look down, as XMMatrixRotationX), so a look up is a negative turn round +X.
Affine LookTurn(float yaw, float pitch)
{
    return Compose(RotationAxis(kAcross, -pitch), RotationAxis(kUp, yaw));
}

} // namespace

bool LookAngles(const float eye[3], const float target[3], const LookSettings& s, float& yaw, float& pitch)
{
    yaw = 0.0f;
    pitch = 0.0f;
    const float dx = target[0] - eye[0];
    const float dy = target[1] - eye[1];
    const float dz = target[2] - eye[2];
    const float across = std::sqrt(dx * dx + dz * dz);
    if (across < 1.0e-4f)
    {
        return false;
    }
    const float round = std::atan2(dx, dz);
    if (std::fabs(round) > s.field)
    {
        return false; // behind: the head does not twist round to it
    }
    yaw = std::clamp(round, -s.yawMax, s.yawMax);
    pitch = std::clamp(std::atan2(dy, across), -s.pitchMax, s.pitchMax);
    return true;
}

bool HeadLook::Set(const SkinModel& model, const LookSettings& settings)
{
    m_s = settings;
    m_neck = FindJoint(model, "neck");
    m_head = FindJoint(model, "head");
    m_yaw = m_pitch = 0.0f;
    if (m_head < 0)
    {
        return false;
    }
    const std::vector<Affine> rest = RestGlobals(model);
    const float* head = rest[static_cast<std::size_t>(m_head)].m[3];
    m_eye[0] = head[0];
    m_eye[1] = head[1] + 0.06f; // the eyes stand a little over the head joint and ahead of it
    m_eye[2] = head[2] + 0.06f;
    return true;
}

void HeadLook::Update(const float* target, float rise, float dt)
{
    float yaw = 0.0f;
    float pitch = 0.0f;
    if (target != nullptr)
    {
        const float eye[3] = {m_eye[0], m_eye[1] + rise, m_eye[2]};
        LookAngles(eye, target, m_s, yaw, pitch);
    }
    const float follow = m_s.seconds > 0.0f ? 1.0f - std::exp(-dt / m_s.seconds) : 1.0f;
    m_yaw += (yaw - m_yaw) * follow;
    m_pitch += (pitch - m_pitch) * follow;
}

void HeadLook::Apply(const SkinModel& model, ClipPose& pose) const
{
    if (!Ready() || (m_yaw == 0.0f && m_pitch == 0.0f))
    {
        return;
    }
    const std::vector<Affine> rest = RestGlobals(model);
    const float neck = m_neck >= 0 ? m_s.neckShare : 0.0f;
    TurnJointInModel(rest, pose, m_neck, LookTurn(neck * m_yaw, neck * m_pitch));
    TurnJointInModel(rest, pose, m_head, LookTurn((1.0f - neck) * m_yaw, (1.0f - neck) * m_pitch));
}

bool IdleLife::Set(const SkinModel& model, const IdleSettings& settings)
{
    m_s = settings;
    m_hips = FindJoint(model, "hips");
    m_spine = FindJoint(model, "spine");
    m_chest = FindJoint(model, "chest");
    m_upperChest = FindJoint(model, "upperChest");
    m_upperLegs[0] = FindJoint(model, "leftUpperLeg");
    m_upperLegs[1] = FindJoint(model, "rightUpperLeg");
    m_hipHalf = 0.0f;
    if (m_upperLegs[0] >= 0 && m_upperLegs[1] >= 0)
    {
        const std::vector<Affine> rest = RestGlobals(model);
        m_hipHalf = 0.5f * std::fabs(rest[static_cast<std::size_t>(m_upperLegs[1])].m[3][0] -
                                     rest[static_cast<std::size_t>(m_upperLegs[0])].m[3][0]);
    }
    m_next = m_s.gapMin;
    return m_hips >= 0 && m_spine >= 0;
}

float IdleLife::Draw()
{
    m_seed = m_seed * 1664525u + 1013904223u; // a linear congruential sequence: the same draws every run
    return static_cast<float>((m_seed >> 8) & 0xFFFFu) / 65535.0f;
}

void IdleLife::Update(bool still, float dt)
{
    m_breathPhase = std::fmod(m_breathPhase + dt / m_s.breathSeconds, 1.0f);
    m_stillSeconds = still ? m_stillSeconds + dt : 0.0f;
    // in once it has stood a moment, over as long again; out at once when it moves (over 0.2 s)
    m_weight = still ? std::max(m_weight, Smoothstep((m_stillSeconds - m_s.stillAfter) / m_s.stillAfter))
                     : std::max(0.0f, m_weight - dt / 0.2f);
    if (m_weight > 0.5f)
    {
        m_next -= dt;
        if (m_next <= 0.0f)
        {
            if (Draw() < 0.5f)
            {
                m_sideFrom = m_side; // the weight goes over to the other foot
                m_sideTo = -m_sideTo;
                m_sideSeconds = 0.0f;
            }
            else
            {
                m_glance = Draw() < m_s.cameraShare ? Glance::Camera : Glance::Aside;
                m_glanceYaw = (Draw() < 0.5f ? -1.0f : 1.0f) * m_s.glanceYaw;
                m_glanceLeft = m_s.glanceSeconds;
            }
            m_next = m_s.gapMin + (m_s.gapMax - m_s.gapMin) * Draw();
        }
    }
    m_glanceLeft -= dt;
    if (m_glanceLeft <= 0.0f || !still)
    {
        m_glance = Glance::None;
    }
    m_sideSeconds += dt;
    m_side = m_sideFrom + (m_sideTo - m_sideFrom) * Smoothstep(m_sideSeconds / m_s.shiftSeconds);
}

void IdleLife::Apply(const SkinModel& model, ClipPose& pose) const
{
    if (m_hips < 0 || m_weight <= 0.0f)
    {
        return;
    }
    const std::vector<Affine> rest = RestGlobals(model);
    // a breath: the chest turns up a little and down again (0 .. 1 .. 0 over one breath)
    const float in = 0.5f * (1.0f - std::cos(6.2831853f * m_breathPhase));
    const float breath = -m_s.breath * in * m_weight; // up: a negative turn round +X
    TurnJointInModel(rest, pose, m_chest, RotationAxis(kAcross, 0.6f * breath));
    TurnJointInModel(rest, pose, m_upperChest, RotationAxis(kAcross, 0.4f * breath));
    // the weight on one foot (the header's Weight): the pelvis over it, tilted up on that side (+ round +Z lifts +X,
    // the right) round that hip: the tilt round the middle lifts that hip by half the hips' width times sin(tilt),
    // so the hips go down by as much; the thighs turned back keep the legs' angles, the back answers so the
    // shoulders stay level, and the foot IK keeps the feet where they stand
    const float tilt = m_s.shift * m_side * m_weight;
    TurnJointInModel(rest, pose, m_hips, RotationAxis(kAhead, tilt));
    TurnJointInModel(rest, pose, m_upperLegs[0], RotationAxis(kAhead, -tilt));
    TurnJointInModel(rest, pose, m_upperLegs[1], RotationAxis(kAhead, -tilt));
    TurnJointInModel(rest, pose, m_spine, RotationAxis(kAhead, -0.7f * tilt));
    TurnJointInModel(rest, pose, m_chest, RotationAxis(kAhead, -0.3f * tilt));
    pose.rise -= m_hipHalf * std::fabs(std::sin(tilt));
    pose.side += m_s.across * m_side * m_weight;
}

} // namespace dl
