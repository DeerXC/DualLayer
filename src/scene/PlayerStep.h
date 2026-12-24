// PlayerStep.h - the walking body at an edge (scene/Player.h Step): the step up onto a riser,
// the riser told from a ramp, and the hold on the lip of the step.
// Part of scene/Player.h, which includes it at its end; the doc comments are on the declarations in the class.
#pragma once

#include "scene/Player.h"

#include <algorithm>
#include <cmath>

namespace dl
{

inline bool Player::StepUp(const Vec3& start, float dx, float dz, int state)
{
    const float along = std::sqrt(dx * dx + dz * dz);
    if (!(m_s.stepHeight > 0.0f) || along < 1.0e-5f || m_town == nullptr)
    {
        return false;
    }
    const float ux = dx / along;
    const float uz = dz / along;
    float lip = 0.0f;
    if (!FindLip(start, ux, uz, along, state, lip) || !ClimbOnto(start, dx, dz, lip, state))
    {
        return false;
    }
    m_lip = true;
    m_lipX = ux;
    m_lipZ = uz;
    m_lipY = lip;
    return true;
}

inline bool Player::FindLip(const Vec3& start, float ux, float uz, float along, int state, float& lip) const
{
    // a step and not a ramp: the ground under the front half of the foot is still at the level of the feet ...
    float under = 0.0f;
    const float nearX = start.x + ux * m_s.radius * kFootPart;
    const float nearZ = start.z + uz * m_s.radius * kFootPart;
    if (m_town->FloorAt(nearX, nearZ, start.y + m_s.stepHeight, start.y - kLookDown, state, under) &&
        under > start.y + kLipFlat)
    {
        return false;
    }
    // ... and past the front of the foot there is a level floor within the step: the nearest one (one step at a
    // time: a tread narrower than the foot is looked for half a tread further on)
    for (int k = 0; k < kLipLooks; ++k)
    {
        const float reach = m_s.radius + along + kLipProbe + kLipSpacing * static_cast<float>(k);
        const float px = start.x + ux * reach;
        const float pz = start.z + uz * reach;
        float ahead = 0.0f;
        if (m_town->FloorAt(px, pz, start.y + m_s.stepHeight, start.y + kLipFlat, state, lip) &&
            !m_town->OnTiles({px, lip + 0.01f, pz}, 0.05f, state, kGroundFacing) &&
            m_town->FloorAt(px + ux * kLipProbe, pz + uz * kLipProbe, lip + kLipLevel, lip - kLipLevel, state, ahead))
        {
            // (a floor that is not level over kLipProbe is a slope too steep to be a step: a roof, a bank)
            return RiserBetween(start, ux, uz, along, lip, state);
        }
    }
    return false;
}

inline bool Player::ClimbOnto(const Vec3& start, float dx, float dz, float lip, int state)
{
    const float along = std::sqrt(dx * dx + dz * dz);
    const float ux = dx / along;
    const float uz = dz / along;
    const Vec3 blocked = m_feet;
    const float made = (blocked.x - start.x) * ux + (blocked.z - start.z) * uz; // what the plain move made of it
    m_feet = {start.x, lip + kStepLift, start.z};
    const float raised = m_feet.y;
    ResolveBody(state, false, true);
    if (m_feet.y < raised - kStepRoom)
    {
        m_feet = blocked; // no room over the step
        return false;
    }
    m_feet.x += dx;
    m_feet.z += dz;
    ResolveBody(state, false, true);
    const float gained = (m_feet.x - start.x) * ux + (m_feet.z - start.z) * uz;
    const float further = made + kStepGain * along;
    const float nearlyAll = kStepNearlyAll * along;
    const float wanted = further < nearlyAll ? further : nearlyAll;
    if (m_feet.y < start.y + 0.01f || gained < wanted)
    {
        m_feet = blocked;
        return false;
    }
    return true;
}

inline bool Player::RiserBetween(const Vec3& start, float ux, float uz, float along, float lip, int state) const
{
    float last = start.y;
    const float farthest = m_s.radius + along + kLipProbe + kLipSpacing * static_cast<float>(kLipLooks - 1);
    for (float d = m_s.radius * kFootPart; d <= farthest + 1.0e-4f; d += kRiserSpacing)
    {
        float y = 0.0f;
        if (!m_town->FloorAt(start.x + ux * d, start.z + uz * d, lip + 0.01f, start.y - kLookDown, state, y))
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

inline bool Player::HoldOnLip(int state)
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
        found = m_town->FloorAt(x, z, m_lipY + kLipLevel, m_lipY - kLipLevel, state, y);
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
        if (ResolveBall(BallCentre(m_feet, i), state).pushed)
        {
            m_feet.y = pushed;
            break;
        }
    }
    m_vy = 0.0f;
    return true;
}

} // namespace dl
