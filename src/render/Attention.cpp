// Attention.cpp - the look of the head and the life of a still body (render/Attention.h).
#include "render/Attention.h"

#include "render/Lean.h" // TurnJointInModel

#include <algorithm>
#include <array>
#include <cmath>
#include <utility>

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
    m_chest = FindJoint(model, "chest");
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
    const float chest = m_chest >= 0 ? m_s.chestShare : 0.0f;
    const float yaw = (1.0f - chest) * m_yaw; // what is left for the neck and the head
    if (chest > 0.0f)
    {
        TurnJointInModel(rest, pose, m_chest, LookTurn(chest * m_yaw, 0.0f));
    }
    TurnJointInModel(rest, pose, m_neck, LookTurn(neck * yaw, neck * m_pitch));
    TurnJointInModel(rest, pose, m_head, LookTurn((1.0f - neck) * yaw, (1.0f - neck) * m_pitch));
}

void IdleLife::Set(const IdleSettings& settings)
{
    m_s = settings;
    m_next = m_s.gapMin;
}

float IdleLife::Draw()
{
    m_seed = m_seed * 1664525u + 1013904223u; // a linear congruential sequence: the same draws every run
    return static_cast<float>((m_seed >> 8) & 0xFFFFu) / 65535.0f;
}

void IdleLife::Update(bool still, bool busy, float dt)
{
    m_now = Act::None;
    m_stillSeconds = still ? m_stillSeconds + dt : 0.0f;
    // in once it has stood a moment, over as long again; out at once when it moves (over 0.2 s)
    m_weight = still ? std::max(m_weight, Smoothstep((m_stillSeconds - m_s.stillAfter) / m_s.stillAfter))
                     : std::max(0.0f, m_weight - dt / 0.2f);
    m_glanceLeft = still && !busy ? m_glanceLeft - dt : 0.0f;
    if (!still)
    {
        m_next = std::max(m_next, m_s.gapMin); // it stands a while first, wherever it was in the waiting
    }
    if (m_weight <= 0.5f)
    {
        return;
    }
    m_next -= dt;
    if (m_next > 0.0f)
    {
        return;
    }
    // each thing by its share; the same as last time gives way to the next in the list
    constexpr std::array<std::pair<Act, float>, 5> kShares = {
        {{Act::Shift, 0.30f}, {Act::Look, 0.30f}, {Act::Strap, 0.16f}, {Act::Camera, 0.12f}, {Act::Glance, 0.12f}}};
    float drawn = Draw();
    std::size_t i = 0;
    while (i + 1 < kShares.size() && drawn >= kShares[i].second)
    {
        drawn -= kShares[i].second;
        ++i;
    }
    if (kShares[i].first == m_last)
    {
        i = (i + 1) % kShares.size();
    }
    m_now = busy ? Act::Shift : kShares[i].first;
    m_last = m_now;
    m_next = m_s.gapMin + (m_s.gapMax - m_s.gapMin) * Draw() + (m_now == Act::Glance ? m_s.glanceSeconds : m_s.actSeconds);
    m_glanceLeft = m_now == Act::Glance ? m_s.glanceSeconds : 0.0f;
}

} // namespace dl
