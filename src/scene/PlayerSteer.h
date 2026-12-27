// PlayerSteer.h - how the keys change the speed of the walking body: the start, the turn and the brake on the ground, the keys in the air (Feel in
//                 scene/Player.h).
// Part of scene/Player.h, which includes it at its end; the doc comments are on the declarations in the class.
// UNITS: metres, seconds, metres per second. Space: left-handed, +Y up.
#pragma once

#include "scene/Player.h"

#include <algorithm>
#include <cmath>

namespace dl
{
inline void Player::Steer(float targetX, float targetZ, float h)
{
    float accel = m_s.airAccel;
    const bool steers = m_grounded ? SteerGround(targetX, targetZ, h, accel) : SteerAir(targetX, targetZ, h);
    if (steers)
    {
        MoveToward(targetX, targetZ, accel, h);
    }
}

inline bool Player::SteerGround(float targetX, float targetZ, float h, float& accel)
{
    const bool wantsToMove = targetX * targetX + targetZ * targetZ > 1.0e-6f;
    const bool goesOn = targetX * m_moveX + targetZ * m_moveZ >= 0.0f;
    if (wantsToMove && goesOn)
    {
        accel = m_s.groundAccel;
        m_brake = 0.0f;
        if (m_hold > 0.0f && WalkSpeedNow() < kStoodStill) // the brake has taken the run away: stand
        {
            m_hold -= h;
            m_moveX = 0.0f;
            m_moveZ = 0.0f;
            return false;
        }
        m_hold = 0.0f; // turned aside: it never stood
        return true;
    }
    // a brake: set once, from the speed it begins with, so it ends after stopSeconds whatever the speed
    if (!(m_brake > 0.0f))
    {
        m_brake = (std::max)(WalkSpeedNow() / m_s.stopSeconds, kMinBrake);
        m_hold = 0.0f;
    }
    if (wantsToMove && m_brake * m_s.stopSeconds >= kTurnHoldFrom) // (the speed the brake began with)
    {
        m_hold = m_s.turnHoldSeconds;
    }
    accel = m_brake;
    return true;
}

inline bool Player::SteerAir(float& targetX, float& targetZ, float h)
{
    m_brake = 0.0f; // a brake begins again on the ground
    // a sprint gives its speed back to the limit of the air, at once but not in one step
    float cur = std::sqrt(m_moveX * m_moveX + m_moveZ * m_moveZ);
    if (cur > m_s.airSpeedMax)
    {
        const float to = (std::max)(m_s.airSpeedMax, cur - kAirOverspeedBrake * h);
        m_moveX *= to / cur;
        m_moveZ *= to / cur;
        cur = to;
    }
    const float tgt = std::sqrt(targetX * targetX + targetZ * targetZ);
    if (tgt < 1.0e-3f)
    {
        if (cur > 1.0e-4f)
        {
            const float to = (std::max)(0.0f, cur - kAirDrag * h);
            m_moveX *= to / cur;
            m_moveZ *= to / cur;
        }
        return false;
    }
    // the keys give the direction; the speed that the body has is kept (or raised to the wish)
    const float keep = cur > tgt ? cur : tgt;
    targetX = targetX / tgt * keep;
    targetZ = targetZ / tgt * keep;
    return true;
}

inline void Player::MoveToward(float targetX, float targetZ, float accel, float h)
{
    const float before = WalkSpeedNow();
    const float wish = std::sqrt(targetX * targetX + targetZ * targetZ);
    if (m_grounded && before > kArcFrom && wish > kArcFrom && targetX * m_moveX + targetZ * m_moveZ >= 0.0f) // at speed the way bends to the keys and keeps its pace
    {
        const float off = std::atan2(m_moveZ * targetX - m_moveX * targetZ, m_moveX * targetX + m_moveZ * targetZ);
        const float turn = Clamp(off, -m_s.turnRate * h, m_s.turnRate * h);
        const float c = std::cos(turn);
        const float s = std::sin(turn);
        const float x = m_moveX;
        m_moveX = c * x + s * m_moveZ;
        m_moveZ = c * m_moveZ - s * x;
        targetX = m_moveX / before * wish;
        targetZ = m_moveZ / before * wish;
    }
    const float dx = targetX - m_moveX;
    const float dz = targetZ - m_moveZ;
    const float gap = std::sqrt(dx * dx + dz * dz);
    const float most = accel * h;
    if (gap <= most || gap < 1.0e-6f)
    {
        m_moveX = targetX;
        m_moveZ = targetZ;
    }
    else
    {
        m_moveX += dx * (most / gap);
        m_moveZ += dz * (most / gap);
    }
    Drive(before, wish, h);
}

inline void Player::Drive(float before, float wish, float h)
{
    const float now = WalkSpeedNow();
    const float most = (std::max)(before, m_startShare * wish) + m_s.driveAccel * h;
    if (m_grounded && now > most)
    {
        m_moveX *= most / now;
        m_moveZ *= most / now;
    }
}
} // namespace dl
