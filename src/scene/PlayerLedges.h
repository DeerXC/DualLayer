// PlayerLedges.h - the walking body at an edge (scene/Player.h Step, Clamber, Grip): the step up onto a riser,
// the riser told from a ramp, the hold on the lip of the step, the clamber onto a ledge and the grip climb.
// Part of scene/Player.h, which includes it at its end; the doc comments are on the declarations in the class.
#pragma once

#include "scene/Player.h"

#include <algorithm>
#include <cmath>

namespace dl
{

inline bool Player::StepUp(const Vec3& start, float dx, float dz, int layer)
{
    const float along = std::sqrt(dx * dx + dz * dz);
    if (!(m_s.stepHeight > 0.0f) || along < 1.0e-5f || m_town == nullptr)
    {
        return false;
    }
    const float ux = dx / along;
    const float uz = dz / along;
    const Vec3 blocked = m_feet;
    const float made = (blocked.x - start.x) * ux + (blocked.z - start.z) * uz; // what the plain move made of it
    // a step and not a ramp: the ground under the front half of the foot is still at the level of the feet ...
    float under = 0.0f;
    const float nearX = start.x + ux * m_s.radius * 0.6f;
    const float nearZ = start.z + uz * m_s.radius * 0.6f;
    if (m_town->FloorAt(nearX, nearZ, start.y + m_s.stepHeight, start.y - 0.3f, layer, under) &&
        under > start.y + kLipFlat)
    {
        return false;
    }
    // ... and past the front of the foot there is a level floor within the step: the nearest one (one step at a
    // time: a tread narrower than the foot is looked for half a tread further on)
    float lip = -1.0e9f;
    for (int k = 0; k < kLipLooks && lip < -1.0e8f; ++k)
    {
        const float reach = m_s.radius + along + kLipProbe + kLipSpacing * static_cast<float>(k);
        const float px = start.x + ux * reach;
        const float pz = start.z + uz * reach;
        float y = 0.0f;
        float ahead = 0.0f;
        if (m_town->FloorAt(px, pz, start.y + m_s.stepHeight, start.y + kLipFlat, layer, y) &&
            m_town->FloorAt(px + ux * kLipProbe, pz + uz * kLipProbe, y + kLipLevel, y - kLipLevel, layer, ahead))
        {
            lip = y; // (a floor that is not level over kLipProbe is a slope too steep to be a step: a roof, a bank)
        }
    }
    if (lip < -1.0e8f || !RiserBetween(start, ux, uz, along, lip, layer))
    {
        return false;
    }
    m_feet = {start.x, lip + 0.002f, start.z};
    const float raised = m_feet.y;
    ResolveBody(layer, false, true);
    if (m_feet.y < raised - 0.01f)
    {
        m_feet = blocked; // no room over the step
        return false;
    }
    m_feet.x += dx;
    m_feet.z += dz;
    ResolveBody(layer, false, true);
    const float gained = (m_feet.x - start.x) * ux + (m_feet.z - start.z) * uz;
    const float wanted = made + 0.25f * along < 0.95f * along ? made + 0.25f * along : 0.95f * along;
    if (m_feet.y < start.y + 0.01f || gained < wanted) // further than the plain move, or nearly all the way
    {
        m_feet = blocked;
        return false;
    }
    m_lip = true;
    m_lipX = ux;
    m_lipZ = uz;
    m_lipY = lip;
    return true;
}

inline bool Player::RiserBetween(const Vec3& start, float ux, float uz, float along, float lip, int layer) const
{
    float last = start.y;
    const float farthest = m_s.radius + along + kLipProbe + kLipSpacing * static_cast<float>(kLipLooks - 1);
    for (float d = m_s.radius * 0.6f; d <= farthest + 1.0e-4f; d += kRiserSpacing)
    {
        float y = 0.0f;
        if (!m_town->FloorAt(start.x + ux * d, start.z + uz * d, lip + 0.01f, start.y - 0.3f, layer, y))
        {
            continue;
        }
        if (y - last > kRiserRise)
        {
            return true;
        }
        last = y;
    }
    return false;
}

inline bool Player::HoldOnLip(int layer)
{
    if (!m_lip || m_town == nullptr)
    {
        return false;
    }
    bool found = false;
    for (int k = 0; k < kLipLooks + 2 && !found; ++k)
    {
        const float d = k < 2 ? m_s.radius * 0.5f * static_cast<float>(k + 1)
                              : m_s.radius + kLipProbe + kLipSpacing * static_cast<float>(k - 2);
        float y = 0.0f;
        const float x = m_feet.x + m_lipX * d;
        const float z = m_feet.z + m_lipZ * d;
        found = m_town->FloorAt(x, z, m_lipY + kLipLevel, m_lipY - kLipLevel, layer, y);
    }
    if (!found || m_feet.y > m_lipY + kLipLevel)
    {
        m_lip = false; // the floor of the step is behind it, or it is above it: it stands or falls by itself
        return false;
    }
    // held at the height of the step it went up, never higher (a hold cannot climb a ramp); where a solid beside the
    // lip has just pushed the body up off that height (the edge of a ramp), it stays where the push left it
    const float pushed = m_feet.y;
    m_feet.y = m_lipY;
    for (int i = 0; i < kBalls; ++i)
    {
        if (ResolveBall(BallCentre(m_feet, i), layer).pushed)
        {
            m_feet.y = pushed;
            break;
        }
    }
    m_vy = 0.0f;
    return true;
}

inline bool Player::TryClamber(const Vec3& start, float ux, float uz, int layer, bool grip)
{
    const float most = grip ? m_s.gripHeight : m_s.clamberHeight;
    if (!(most > m_s.stepHeight + 0.05f) || m_town == nullptr)
    {
        return false;
    }
    const float low = start.y + m_s.stepHeight + 0.04f;
    const float high = start.y + most + 0.01f;
    float top = 0.0f;
    float at = 0.0f;
    bool found = false;
    for (float d = m_s.radius + 0.05f; d <= m_s.radius + kClamberReach && !found; d += kClamberLook)
    {
        float y = 0.0f;
        float ahead = 0.0f;
        const float px = start.x + ux * d;
        const float pz = start.z + uz * d;
        if (m_town->FloorAt(px, pz, high, low, layer, y) &&
            m_town->FloorAt(px + ux * kClamberLevelOver, pz + uz * kClamberLevelOver, y + kClamberLevel, y - kClamberLevel,
                            layer, ahead))
        {
            top = y; // (a floor that is not level over kClamberLevelOver is a slope: a roof is no ledge)
            at = d;
            found = true;
        }
    }
    Vec3 edge{};
    if (!found || (grip && !m_town->GripAt(start.x + ux * at, top, start.z + uz * at, layer, kGripReach, 0.1f, &edge) &&
                   !m_town->GripAt(start.x, top, start.z, layer, kGripReach + m_s.radius, 0.1f, &edge)))
    {
        return false;
    }
    // the top is deep enough to stand on, and level
    float deep = 0.0f;
    if (!m_town->FloorAt(start.x + ux * (at + kClamberDepth), start.z + uz * (at + kClamberDepth), top + kLipLevel,
                         top - kLipLevel, layer, deep))
    {
        return false;
    }
    // The whole body goes over the edge: along the way from the face to where it ends up, none of its three balls is pushed by more than
    // a hair. A ceiling too low, and a wall that stands over the top (even a thin one: a ball inside a wall of half a metre is pushed
    // only a little, but on the way into it the ball meets its face) refuse the clamber.
    const Vec3 saved = m_feet;
    const float endAt = at + m_s.radius * 0.6f;
    for (float d = at - m_s.radius; d <= endAt + 1.0e-4f; d += kClamberLook * 0.5f)
    {
        const Vec3 feet{start.x + ux * d, top + 0.002f, start.z + uz * d};
        for (int i = 0; i < kBalls; ++i)
        {
            Vec3 c = BallCentre(feet, i);
            if (m_town->PushOut(c, m_s.radius - 0.03f, layer) > kClamberFit)
            {
                return false;
            }
        }
    }
    m_feet = {start.x + ux * endAt, top + 0.002f, start.z + uz * endAt};
    ResolveBody(layer, false, false);
    const Vec3 target = m_feet;
    m_feet = saved;
    m_clFrom = m_feet;
    m_clTo = target;
    m_clGrip = grip;
    m_clHang = {edge.x - ux * (m_s.radius + 0.05f), (std::max)(m_feet.y, top - kHangDrop), edge.z - uz * (m_s.radius + 0.05f)};
    // the edge itself, between the last look that saw no top and the first that did (halved to 3 mm)
    float before = at - kClamberLook;
    for (float after = at; after - before > 0.003f;)
    {
        const float middle = 0.5f * (before + after);
        float y = 0.0f;
        const bool on = m_town->FloorAt(start.x + ux * middle, start.z + uz * middle, top + kLipLevel, top - kLipLevel, layer, y);
        (on ? after : before) = middle;
    }
    m_clNow.edge = {start.x + ux * before, top, start.z + uz * before};
    m_clNow.aheadX = ux;
    m_clNow.aheadZ = uz;
    m_clNow.height = top - (grip ? m_clHang.y : m_feet.y);
    m_clamberTotal = grip ? m_s.gripSeconds : m_s.clamberSeconds * (kClamberBase + kClamberPerMetre * m_clNow.height);
    m_clamber = m_clamberTotal;
    m_moveX = m_moveZ = m_vx = m_vz = m_vy = 0.0f;
    m_grounded = true;
    m_jumping = false;
    m_lip = false;
    return true;
}

inline void Player::StepClamber(float h)
{
    m_clamber = m_clamber > h ? m_clamber - h : 0.0f;
    const float t = 1.0f - m_clamber / m_clamberTotal;
    const float way = ClimbPart(t);
    const float up = Smooth(Clamp(way / kUpUntil, 0.0f, 1.0f));
    const float over = Smooth(Clamp((way - kOverFrom) / (1.0f - kOverFrom), 0.0f, 1.0f));
    // a grip climb first rises to hang just outside the edge, and hangs; then up the face and over the edge
    const float rise = m_clGrip ? Smooth(Clamp(t / kHangFrom, 0.0f, 1.0f)) : 0.0f;
    const Vec3 from = m_clGrip ? Vec3{m_clFrom.x + (m_clHang.x - m_clFrom.x) * rise, m_clFrom.y + (m_clHang.y - m_clFrom.y) * rise,
                                      m_clFrom.z + (m_clHang.z - m_clFrom.z) * rise}
                               : m_clFrom;
    m_feet.y = from.y + (m_clTo.y - from.y) * up;
    m_feet.x = from.x + (m_clTo.x - from.x) * over;
    m_feet.z = from.z + (m_clTo.z - from.z) * over;
    if (m_clamber <= 0.0f)
    {
        m_feet = m_clTo;
        m_vy = 0.0f;
        m_grounded = true;
        m_airPeak = m_feet.y;
        m_coyote = kCoyoteSeconds;
    }
}

} // namespace dl
