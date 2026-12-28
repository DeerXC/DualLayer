// FramedShot.h - a shot the camera frames by itself and then hands back (docs/DESIGN.md 3.7): the scenes of chapter 5, and in play what is
// looked at from close: a sheet she reads, the work of her hands, the photo she shows. The eye goes from the picture of now to a pose
// (scene/BeatPlaces.h: an eye and a point it looks at), holds it, and goes back to the follow camera. What is only turned to is scene/ViewTurn.h.
// Time:   a way takes the time asked for, and longer where the view would turn faster than view::kMost or the eye go faster than kFastest.
//         A way of 0 s is a cut: for the scenes, and under black.
// Back:   the player breaks it off (Release) and the eye goes to hers; the caller has turned her view to that of the shot, so the
//         picture does not swing back. Plain maths, no DirectX, so it is tested without a window (tests/test_camera.cpp).
// Space:  left-handed, +Y up; yaw = 0 looks along +Z, a positive pitch looks up (scene/Camera.h).
// UNITS:  metres, radians, seconds.
// Blend:  the weight of the shot goes 0 -> 1 -> 0 along a smoothstep (3w^2 - 2w^3: no jump in speed at either end); the
//         eye is mixed in a straight line, the yaw the short way round, so the camera never spins the long way.
// Threading: none.
#pragma once

#include "scene/Camera.h"
#include "scene/ViewTurn.h"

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

/// Whether a body standing at `feet` is between the pose's eye and what it looks at: nearer than `radius` to that line, seen from above.
inline bool StandsBefore(const CameraPose& pose, const Vec3& feet, float radius)
{
    const float sin = std::sin(pose.yaw);
    const float cos = std::cos(pose.yaw);
    const float dx = feet.x - pose.eye.x;
    const float dz = feet.z - pose.eye.z;
    const float along = std::clamp(dx * sin + dz * cos, 0.0f, pose.reach * std::cos(pose.pitch)); // the nearest point of the line
    const float offX = dx - along * sin;
    const float offZ = dz - along * cos;
    return offX * offX + offZ * offZ < radius * radius;
}

class FramedShot
{
  public:
    static constexpr float kRelease = 0.4f;  ///< UNITS: seconds, at least, of the way back for a player who breaks the shot off. TUNE: 0.2 .. 0.6
    static constexpr float kFastest = 8.0f;  ///< UNITS: metres a second: the fastest the eye goes. TUNE: 5 .. 12
    static constexpr float kPeak = 1.5f;     ///< the greatest speed of a smoothstep over its mean one

    /// UNITS: seconds that the way between two poses needs at least.
    static float Least(const CameraPose& a, const CameraPose& b)
    {
        const float way = std::hypot(b.eye.x - a.eye.x, b.eye.y - a.eye.y, b.eye.z - a.eye.z);
        return kPeak * std::max(view::Between(a.yaw, a.pitch, b.yaw, b.pitch) / view::kMost, way / kFastest);
    }

    /// Starts the shot toward `pose`: `easeIn` seconds to it, `hold` on it, `easeOut` back. A shot that is still on hands over from its view of now.
    void Start(const CameraPose& pose, float easeIn, float hold, float easeOut)
    {
        m_chained = m_active;
        m_from = m_last;
        m_pose = pose;
        m_in = easeIn > 0.0f ? easeIn : kCut;
        m_hold = std::max(hold, 0.0f);
        m_outAsked = easeOut > 0.0f ? easeOut : kCut;
        m_out = m_outAsked;
        m_time = 0.0f;
        m_keepsHer = false;
        m_fresh = true;
        m_active = true;
    }

    /// Hands the view back at once: a scene that puts her somewhere else.
    void HandBack()
    {
        m_active = false;
    }

    /// The player breaks the shot off: the eye goes back from where it stands, to `follow`.
    void Release(const CameraPose& follow)
    {
        if (!m_active || GoesBack())
        {
            return; // on its way back already
        }
        const float reach = m_pose.reach;
        m_pose = m_last;
        m_pose.reach = reach;
        m_in = kCut;
        m_time = m_in;
        m_hold = 0.0f;
        m_outAsked = kRelease;
        m_out = std::max(kRelease, Least(m_last, follow));
        m_chained = false;
        m_fresh = false;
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

    /// Called after Start for the picture of a scene that was framed with her in it: she is drawn, however she stands before the eye.
    void KeepHer()
    {
        m_keepsHer = true;
    }

    bool KeepsHer() const
    {
        return m_active && m_keepsHer;
    }

    /// Whether her body has to go from the picture: the eye has moved beside her for a look from close, and she stands in its view.
    bool HidesHer(const Vec3& feet) const
    {
        constexpr float kBody = 0.55f; // UNITS: metres: her body with an arm. TUNE: 0.4 .. 0.7
        return !m_keepsHer && m_pose.reach > 0.0f && Weight() > 0.2f && StandsBefore(m_pose, feet, kBody);
    }

    bool Active() const
    {
        return m_active;
    }

    /// On its way back to the follow camera: the way can be long, and what she does with E is hers again from its first moment.
    bool GoesBack() const
    {
        return m_active && m_time >= m_in + m_hold;
    }

    /// It has the picture, or is about to: E goes on with what is shown and does nothing else.
    bool Holds() const
    {
        return m_active && !GoesBack();
    }

    /// 0 .. 1: how much of the view is the shot's now.
    float Weight() const
    {
        if (!m_active)
        {
            return 0.0f;
        }
        const float left = m_time - m_in - m_hold; // of the way back
        const float w = std::clamp(left >= 0.0f ? 1.0f - left / m_out : m_time / m_in, 0.0f, 1.0f);
        return w * w * (3.0f - 2.0f * w);
    }

    /// Metres from the shot's own place to what it looks at; 0: none is known.
    float Reach() const
    {
        return m_pose.reach;
    }

    /// Begun over a shot that was still on, and not there yet: the picture is that shot's, or on its way from it, while Weight is still small.
    bool Coming() const
    {
        return m_active && m_chained && m_time < m_in;
    }

    /// The view given last.
    const CameraPose& Last() const
    {
        return m_last;
    }

    /// The view of this frame: the follow camera's pose, mixed toward the shot.
    CameraPose View(const CameraPose& follow)
    {
        if (m_fresh)
        {
            m_fresh = false;
            m_from = m_chained ? m_from : follow;
            m_in = m_in > kCut ? std::max(m_in, Least(m_from, m_pose)) : m_in;
        }
        if (m_time < m_in + m_hold && m_outAsked > kCut) // she walks meanwhile: the way back is measured until it begins
        {
            m_out = std::max(m_outAsked, Least(m_pose, follow));
        }
        const bool coming = Coming(); // from one shot to the next, the view of her does not come between
        m_last = Mix(coming ? m_from : follow, m_pose, Weight());
        return m_last;
    }

  private:
    static constexpr float kCut = 0.01f; ///< UNITS: seconds of a way that is none

    CameraPose m_pose{};
    CameraPose m_from{};     ///< the view as the shot began
    CameraPose m_last{};     ///< the view given last
    float m_in = 1.0f;
    float m_hold = 0.0f;
    float m_out = 1.0f;
    float m_outAsked = 1.0f;
    float m_time = 0.0f;
    bool m_chained = false;  ///< begun while another was on
    bool m_fresh = false;    ///< no picture of it yet
    bool m_active = false;
    bool m_keepsHer = false;
};

} // namespace dl
