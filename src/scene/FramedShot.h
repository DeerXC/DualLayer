// FramedShot.h - a shot the camera frames by itself and then hands back (docs/DESIGN.md 3.7): it eases from the
// follow camera to a pose of the scenes' tables (scene/BeatPlaces.h: an eye and a point it looks at), holds it, and eases back. A turn of the
// mouse breaks it off, and the view eases back from where it stands; walking is never taken away.
// Ways:   in play the picture never jumps. What can be seen from here is turned to, the eye in its place; what cannot is shown between two
//         short blacks; only what is looked at from close moves the eye. Which one it is: app/TownSessionBeats.cpp LookTo. Plain maths, no DirectX, so it is tested without a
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
    enum class Way
    {
        Fly,  ///< the eye moves to the pose and back: for what is looked at from close, a step or two away
        Turn, ///< the eye stays where it is and turns to what the pose looks at
        Blink ///< to the pose and back under a short black: for what cannot be seen from here
    };
    static constexpr float kBlink = 0.3f;   ///< UNITS: seconds from the picture to black, and from black to the picture. TUNE: 0.2 .. 0.5
    static constexpr float kStay = 0.3f; ///< UNITS: seconds that a view stays after the last frame that asked for it (Stay)
    static constexpr float kRelease = 0.4f; ///< UNITS: seconds of the way back for a player who breaks the shot off. TUNE: 0.2 .. 0.6

    /// Starts the shot toward `pose`: `easeIn` seconds to it, `hold` on it, `easeOut` back. A shot that is still on hands over from its view of now.
    void Start(const CameraPose& pose, float easeIn, float hold, float easeOut, Way way = Way::Fly)
    {
        m_chained = Weight() > 0.0f;
        m_from = m_last;
        m_pose = pose;
        m_way = way;
        m_in = std::max(easeIn, 0.01f);
        m_keepsHer = false;
        m_letGo = false;
        m_hold = std::max(hold, 0.0f);
        m_out = std::max(easeOut, 0.01f);
        m_most = 1.0f;
        m_time = 0.0f;
        m_fresh = true;
        m_active = true;
    }

    /// It stands on its pose for this frame too, however long it was to hold: what is told over it is not over. Nothing once it goes back.
    void Stay()
    {
        if (m_active && !m_letGo && m_time >= m_in && m_time <= m_in + m_hold)
        {
            m_hold = std::max(m_hold, m_time - m_in + kStay);
        }
    }

    /// The view goes back now, eased as at the end of the shot.
    void LetGo()
    {
        m_letGo = true;
        m_time = std::max(m_time, m_in + m_hold);
    }

    /// Hands the view back at once: a scene that puts her somewhere else.
    void HandBack()
    {
        m_active = false;
    }

    /// The player breaks the shot off: it goes back from where it stands, in kRelease.
    void Release()
    {
        const float end = m_in + m_hold;
        if (!m_active || m_time >= end)
        {
            return; // on its way back already
        }
        m_letGo = true;
        if (m_way == Way::Blink)
        {
            const bool cut = m_time >= m_in;
            const float black = Black();
            m_out = kBlink;
            if (cut) // the pose is on the screen: to black first
            {
                m_hold = m_time - m_in + kBlink * (1.0f - black);
            }
            else if (m_chained) // the view of the shot before is still on the screen: to black, and open on hers
            {
                m_hold = 0.0f;
            }
            else // not there yet: the black only opens again
            {
                m_in = m_hold = 0.0f;
                m_time = kBlink * (1.0f - black);
            }
            return;
        }
        m_most = std::min(m_time / m_in, 1.0f);
        if (m_chained && m_time < m_in) // it came from the shot before: what is on the screen is all of the way back
        {
            m_pose = m_last;
            m_most = 1.0f;
        }
        m_in = m_hold = m_time = 0.0f;
        m_out = kRelease;
    }

    /// From the view of now, `now` where no shot is on, to hers under a black that is whole after kBlink: what changes then is not seen to jump.
    void BlinkBack(const CameraPose& now)
    {
        const bool shown = Weight() > 0.0f;
        const float reach = shown ? m_pose.reach : 0.0f;
        m_keepsHer = shown && m_keepsHer;
        m_pose = shown ? m_last : now;
        m_pose.reach = reach;
        m_way = Way::Blink;
        m_in = 0.01f;
        m_time = m_in + kBlink; // the picture is open
        m_hold = 2.0f * kBlink; // and black again at the end of this
        m_out = kBlink;
        m_most = 1.0f;
        m_chained = false;
        m_fresh = false;
        m_letGo = false;
        m_active = true;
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
        return m_way == Way::Fly && !m_keepsHer && m_pose.reach > 0.0f && Weight() > 0.2f && StandsBefore(m_pose, feet, kBody);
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
        const float left = m_time - m_in - m_hold; // of the way back
        if (m_way == Way::Blink)
        {
            return m_time >= m_in && left < 0.0f ? 1.0f : 0.0f;
        }
        const float t = left >= 0.0f ? m_most * (1.0f - left / m_out) : m_time < m_in ? m_time / m_in : 1.0f;
        const float w = std::clamp(t, 0.0f, 1.0f);
        return w * w * (3.0f - 2.0f * w);
    }

    /// 0 .. 1: the black of a Blink over the picture.
    float Black() const
    {
        if (!m_active || m_way != Way::Blink)
        {
            return 0.0f;
        }
        const float end = m_in + m_hold;
        const float in = m_time < m_in ? m_time / m_in : 1.0f - (m_time - m_in) / kBlink; // to the cut, and open again
        const float out = m_time < end ? 1.0f - (end - m_time) / kBlink : 1.0f - (m_time - end) / m_out;
        return std::clamp(std::max(m_time < end ? in : 0.0f, out), 0.0f, 1.0f);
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

    /// Whether the eye is still the one that follows her, only turned: who stands close before it then hides the picture as in play.
    bool Turns() const
    {
        return m_active && m_way == Way::Turn;
    }

    /// The point the shot looks at.
    Vec3 At() const
    {
        const float level = std::cos(m_pose.pitch) * m_pose.reach;
        return {m_pose.eye.x + std::sin(m_pose.yaw) * level, m_pose.eye.y + std::sin(m_pose.pitch) * m_pose.reach,
                m_pose.eye.z + std::cos(m_pose.yaw) * level};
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
            if (m_way == Way::Turn)
            {
                // from the place of now: her steps meanwhile do not carry the eye along, or the shot would swing with her heading
                m_pose = LookAt(m_from.eye, At());
            }
        }
        const bool coming = Coming(); // from one shot to the next, the view of her does not come between
        m_last = Mix(coming ? m_from : follow, m_pose, Weight());
        return m_last;
    }

  private:
    CameraPose m_pose{};
    CameraPose m_from{};    ///< the view as the shot began
    CameraPose m_last{};    ///< the view given last
    Way m_way = Way::Fly;
    float m_in = 1.0f;
    float m_hold = 0.0f;
    float m_out = 1.0f;
    float m_most = 1.0f;    ///< the share the way back begins with
    float m_time = 0.0f;
    bool m_chained = false; ///< begun while another was on
    bool m_letGo = false;   ///< by the player or by a scene: Stay holds it no more
    bool m_fresh = false;   ///< no picture of it yet
    bool m_active = false;
    bool m_keepsHer = false;
};

} // namespace dl
