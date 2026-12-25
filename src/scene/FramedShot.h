// FramedShot.h - a shot the camera frames by itself and then hands back (docs/DESIGN.md 3.7): it eases from the
// follow camera to a pose of the scenes' tables (scene/BeatPlaces.h: an eye and a point it looks at), holds it, and eases back. Any turn of the
// mouse hands the view back at once; walking is never taken away. Plain maths, no DirectX, so it is tested without a
// window (tests/test_camera.cpp).
// Space:  left-handed, +Y up; yaw = 0 looks along +Z, a positive pitch looks up (scene/Camera.h).
// UNITS:  metres, radians, seconds.
// Blend:  the weight of the shot goes 0 -> 1 -> 0 along a smoothstep (3w^2 - 2w^3: no jump in speed at either end); the
//         eye is mixed in a straight line, the yaw the short way round, so the camera never spins the long way.
// Threading: none.
#pragma once

#include "scene/Camera.h"

#include <algorithm>
#include <cmath>

namespace dl
{

/// Where a camera is and where it looks.
struct CameraPose
{
    Vec3 eye{};
    float yaw = 0.0f;
    float pitch = 0.0f;
    float reach = 0.0f; ///< UNITS: metres to the point it was made to look at (LookAt); 0: at nothing in particular
};

/// The pose that looks from `eye` at `at`.
inline CameraPose LookAt(const Vec3& eye, const Vec3& at)
{
    const float dx = at.x - eye.x;
    const float dy = at.y - eye.y;
    const float dz = at.z - eye.z;
    return {eye, std::atan2(dx, dz), std::atan2(dy, std::sqrt(dx * dx + dz * dz)), std::sqrt(dx * dx + dy * dy + dz * dz)};
}

/// `a` mixed toward `b` by `w` (0 .. 1); the yaw the short way round.
inline CameraPose Mix(const CameraPose& a, const CameraPose& b, float w)
{
    constexpr float kPi = 3.14159265f;
    float turn = std::fmod(b.yaw - a.yaw, 2.0f * kPi);
    turn = turn > kPi ? turn - 2.0f * kPi : turn < -kPi ? turn + 2.0f * kPi : turn;
    return {{a.eye.x + (b.eye.x - a.eye.x) * w, a.eye.y + (b.eye.y - a.eye.y) * w, a.eye.z + (b.eye.z - a.eye.z) * w},
            a.yaw + turn * w,
            a.pitch + (b.pitch - a.pitch) * w};
}

class FramedShot
{
  public:
    /// Starts the shot toward `pose`: `easeIn` seconds to it, `hold` on it, `easeOut` back.
    void Start(const CameraPose& pose, float easeIn, float hold, float easeOut)
    {
        m_pose = pose;
        m_in = std::max(easeIn, 0.01f);
        m_hold = std::max(hold, 0.0f);
        m_out = std::max(easeOut, 0.01f);
        m_time = 0.0f;
        m_active = true;
    }

    /// The view goes back now, eased as at the end of the shot.
    void LetGo()
    {
        m_time = std::max(m_time, m_in + m_hold);
    }

    /// Hands the view back at once (a turn of the mouse).
    void HandBack()
    {
        m_active = false;
    }

    /// Advances the clock; the shot ends by itself after its three parts.
    void Update(float dt)
    {
        if (!m_active)
        {
            return;
        }
        m_time += dt;
        m_active = m_time < m_in + m_hold + m_out;
    }

    bool Active() const
    {
        return m_active;
    }

    /// 0 .. 1: how much of the view is the shot's now.
    float Weight() const
    {
        if (!m_active)
        {
            return 0.0f;
        }
        const float t = m_time < m_in                  ? m_time / m_in
                        : m_time < m_in + m_hold        ? 1.0f
                                                        : 1.0f - (m_time - m_in - m_hold) / m_out;
        const float w = std::clamp(t, 0.0f, 1.0f);
        return w * w * (3.0f - 2.0f * w);
    }

    /// Metres from the shot's own place to what it looks at; 0: none is known.
    float Reach() const
    {
        return m_pose.reach;
    }

    /// The view of this frame: the follow camera's pose, mixed toward the shot.
    CameraPose View(const CameraPose& follow) const
    {
        return Mix(follow, m_pose, Weight());
    }

  private:
    CameraPose m_pose{};
    float m_in = 1.0f;
    float m_hold = 0.0f;
    float m_out = 1.0f;
    float m_time = 0.0f;
    bool m_active = false;
};

} // namespace dl
