// PlayerGround.h - the walking body and the solid of the town: pushed out of it, what each push takes from the speed, the ground under the
//                  feet, the tiled roofs (Method, Tiles and Snap in scene/Player.h).
// Part of scene/Player.h, which includes it at its end; the doc comments are on the declarations in the class.
// UNITS: metres, seconds, metres per second. Space: left-handed, +Y up.
#pragma once

#include "scene/Player.h"

#include <cmath>

namespace dl
{
inline void Player::AddWallPush(const Vec3& centre, int state)
{
    if (m_town != nullptr)
    {
        m_town->WallPush(centre, m_s.radius, state, kGroundFacing, m_wallX, m_wallZ);
    }
}

inline void Player::ResolveBody(int state, bool wall, bool upright)
{
    for (int round = 0; round < 8; ++round)
    {
        bool any = false;
        for (int i = 0; i < kBalls; ++i)
        {
            const Vec3 centre = BallCentre(m_feet, i);
            const BallResult r = ResolveBall(centre, state);
            if (r.pushed)
            {
                if (wall)
                {
                    AddWallPush(centre, state);
                }
                const float px = r.position.x - centre.x;
                const float py = r.position.y - centre.y;
                const float pz = r.position.z - centre.z;
                const float depth2 = px * px + py * py + pz * pz;
                if (upright && py > 0.0f && py * py > kGroundFacing * kGroundFacing * depth2 &&
                    !m_town->OnTiles(centre, m_s.radius, state, kGroundFacing))
                {
                    m_feet.y += depth2 / py; // depth / n.y, with n.y = py / depth
                }
                else
                {
                    m_feet.x += px;
                    m_feet.y += py;
                    m_feet.z += pz;
                }
                any = true;
            }
        }
        if (!any)
        {
            break;
        }
    }
}

inline bool Player::OnTiles(int state) const
{
    Vec3 lowered = m_feet;
    lowered.y -= kProbe;
    return m_town != nullptr && m_town->OnTiles(BallCentre(lowered, 0), m_s.radius, state, kGroundFacing);
}

inline void Player::SlideOnTiles(int state)
{
    const bool was = m_onTiles;
    m_onTiles = !m_grounded && OnTiles(state);
    if (m_onTiles)
    {
        const float speed = std::hypot(m_moveX + m_vx, m_moveZ + m_vz);
        const float keep = speed > m_s.airSpeedMax ? m_s.airSpeedMax / speed : 1.0f;
        m_moveX *= keep;
        m_moveZ *= keep;
        m_vx *= keep;
        m_vy *= keep;
        m_vz *= keep;
        m_airPeak = m_feet.y; // the fall that a landing counts begins at the eave
    }
    else if (was && !m_grounded)
    {
        m_moveX += m_vx;
        m_moveZ += m_vz;
        m_vx = 0.0f;
        m_vz = 0.0f;
    }
}

inline bool Player::StandsOnSomething(int state) const
{
    Vec3 lowered = m_feet;
    lowered.y -= kProbe;
    const Vec3 centre = BallCentre(lowered, 0);
    const BallResult r = ResolveBall(centre, state);
    if (!r.pushed)
    {
        return false;
    }
    const float dx = r.position.x - centre.x;
    const float dy = r.position.y - centre.y;
    const float dz = r.position.z - centre.z;
    const float length = std::sqrt(dx * dx + dy * dy + dz * dz);
    return dy > 0.005f && dy > kGroundFacing * length && !OnTiles(state);
}

inline bool Player::SnapToGround(int state)
{
    const Vec3 before = m_feet;
    const float reach = m_s.stepHeight > kSnapDown ? m_s.stepHeight : kSnapDown;
    for (float down = kSnapStep; down <= reach + 1.0e-4f; down += kSnapStep)
    {
        m_feet.y = before.y - down;
        if (StandsOnSomething(state))
        {
            // the height itself between this step and the last: whole steps alone let the body go down a slope
            // in jerks of up to kSnapStep
            float air = down - kSnapStep;
            float ground = down;
            for (int i = 0; i < 5; ++i)
            {
                const float mid = 0.5f * (air + ground);
                m_feet.y = before.y - mid;
                (StandsOnSomething(state) ? ground : air) = mid;
            }
            m_feet.y = before.y - ground;
            ResolveBody(state, false, true); // settle on it: the probe found it a few centimetres below
            if (StandsOnSomething(state) && m_feet.y < before.y)
            {
                return true;
            }
            break;
        }
    }
    m_feet = before;
    return false;
}

inline void Player::TakeContactSpeed(const Vec3& moved)
{
    const float px = m_feet.x - moved.x;
    const float py = m_feet.y - moved.y;
    const float pz = m_feet.z - moved.z;
    const float push = std::sqrt(px * px + py * py + pz * pz);
    if (push > kTouch)
    {
        const float nx = px / push;
        const float ny = py / push;
        const float nz = pz / push;
        const float into = m_vx * nx + m_vy * ny + m_vz * nz;
        if (into < 0.0f)
        {
            m_vx -= into * nx;
            m_vy -= into * ny;
            m_vz -= into * nz;
        }
    }
}

inline bool Player::TakeWallSpeed()
{
    const float wallPush = std::sqrt(m_wallX * m_wallX + m_wallZ * m_wallZ);
    if (!(wallPush > kTouch))
    {
        return false;
    }
    const float hx = m_wallX / wallPush;
    const float hz = m_wallZ / wallPush;
    m_hitX = hx;
    m_hitZ = hz;
    const float walkInto = m_moveX * hx + m_moveZ * hz;
    if (walkInto < 0.0f)
    {
        m_moveX -= walkInto * hx;
        m_moveZ -= walkInto * hz;
    }
    return true;
}

inline void Player::FindGround(bool stood, int state)
{
    const bool stands = m_vy <= kRising && StandsOnSomething(state);
    if (stands)
    {
        m_lip = false;
    }
    m_grounded = stands || (stood && m_vy <= kRising && HoldOnLip(state));
    const float beforeSnap = m_feet.y;
    if (!m_grounded && stood && m_vy <= kRising && SnapToGround(state))
    {
        m_shown += beforeSnap - m_feet.y; // a step down is eased too
        m_grounded = true;
        m_vy = 0.0f; // it walked down: no fall speed is gathered, so there is no landing and no dip
    }
}
} // namespace dl
