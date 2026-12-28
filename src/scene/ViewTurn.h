// ViewTurn.h - how the player's own view turns by itself in play (docs/DESIGN.md 3.7): to what a scene names, from where it looks now, and
// never faster than an eye follows. The eye stays the one that follows her; only yaw and pitch change, so she walks on meanwhile.
// Pace:   a speed that is let go of and braked like a lift. Each frame the speed wanted is the greatest from which the rest of the way is
//         still enough to stop (v = sqrt(2 a s)), at most kMost, and the speed goes toward it by kGather. A long turn so takes longer than
//         a short one, both ends are soft, a target that moves (she walks) is followed, and a new target takes over at the speed of now.
//         Rejected: a smoothstep over a fixed time, because a turn of half a round then passes 300 degrees a second.
// Glance: to the target, held, and back to where the player looked if no key and no mouse was touched; else the view stays. A turn of the
//         mouse ends it on the spot: what is left of the speed runs out in a tenth of a second under the hand.
// Way:    a key held while the view turns keeps the way it had on the ground (HeldWay), or she would walk a curve nobody steered.
// Space:  left-handed, +Y up; yaw = 0 looks along +Z, a positive pitch looks up (scene/Camera.h).
// UNITS:  radians, seconds, metres.
// Plain maths, no Windows: tested without a window (tests/test_viewturn.cpp).
#pragma once

#include "scene/Camera.h"

#include <algorithm>
#include <cmath>

namespace dl::view
{

inline constexpr float kRound = 6.2831853f;
inline constexpr float kMost = 1.5f;    ///< UNITS: radians a second (86 degrees): the fastest the view turns by itself. TUNE: 1.0 .. 2.0
inline constexpr float kGather = 2.5f;  ///< UNITS: radians a second, each second: 90 degrees take 1.7 s. TUNE: 1.5 .. 4
inline constexpr float kBrake = 2.0f;   ///< the same as it slows down; under kGather, so that it never comes too late
inline constexpr float kLetGo = 12.0f;  ///< the same once the player has the view: the rest of the speed is gone in 0.12 s

/// UNITS: radians between two views, a little too much where they look steeply up or down.
inline float Between(float yawA, float pitchA, float yawB, float pitchB)
{
    return std::hypot(std::remainder(yawB - yawA, kRound), pitchB - pitchA);
}

/// The speed of a view that turns by itself.
class Pace
{
  public:
    /// One frame toward `toYaw`, `toPitch`, the short way round. True once it is there.
    bool Toward(float& yaw, float& pitch, float toYaw, float toPitch, float dt)
    {
        const float dYaw = std::remainder(toYaw - yaw, kRound);
        const float dPitch = toPitch - pitch;
        const float left = std::hypot(dYaw, dPitch);
        if (left < 1.0e-5f)
        {
            Stop();
            return true;
        }
        const float wanted = std::min(kMost, std::sqrt(2.0f * kBrake * left)) / left;
        Change(dYaw * wanted, dPitch * wanted, kGather * dt);
        if (std::hypot(m_yaw, m_pitch) * dt >= left)
        {
            yaw += dYaw;
            pitch = toPitch;
            Stop();
            return true;
        }
        yaw += m_yaw * dt;
        pitch += m_pitch * dt;
        return false;
    }

    /// One frame of the speed that is left as the player takes the view over. True once it stands.
    bool RunOut(float& yaw, float& pitch, float dt)
    {
        Change(0.0f, 0.0f, kLetGo * dt);
        yaw += m_yaw * dt;
        pitch += m_pitch * dt;
        return m_yaw == 0.0f && m_pitch == 0.0f;
    }

    void Stop()
    {
        m_yaw = m_pitch = 0.0f;
    }

  private:
    float m_yaw = 0.0f; ///< UNITS: radians a second
    float m_pitch = 0.0f;

    /// The speed goes toward (yaw, pitch) by at most `most`.
    void Change(float yaw, float pitch, float most)
    {
        const float dYaw = yaw - m_yaw;
        const float dPitch = pitch - m_pitch;
        const float share = std::min(1.0f, most / std::max(std::hypot(dYaw, dPitch), 1.0e-6f));
        m_yaw = share < 1.0f ? m_yaw + dYaw * share : yaw;
        m_pitch = share < 1.0f ? m_pitch + dPitch * share : pitch;
    }
};

/// A look at one point, in the player's own view.
class Glance
{
  public:
    static constexpr float kRests = 0.15f; ///< UNITS: seconds the hand has to rest before the view begins to turn: a glance never pulls against it

    /// Turns to `at` and stays for `hold` seconds. One that is still on hands over to it, and the way back leads to where the first began.
    /// `atOnce`: a scene that has stopped her does not wait for the hand.
    void Start(const Vec3& at, float hold, bool atOnce = false)
    {
        m_back = m_back && (m_stage == Stage::Goes || m_stage == Stage::Holds);
        m_known = m_back;
        m_back = true;
        m_at = at;
        m_hold = hold;
        m_held = 0.0f;
        m_waited = 0.0f;
        m_stage = m_known || atOnce ? Stage::Goes : Stage::Waits;
    }

    /// A key or the mouse was used: the view does not go back by itself.
    void Touch()
    {
        m_back = false;
        m_stage = m_stage == Stage::Returns ? Stage::RunsOut : m_stage;
    }

    /// The player takes the view over where it is.
    void LetGo()
    {
        Touch();
        m_stage = m_stage == Stage::Off || m_stage == Stage::Waits ? Stage::Off : Stage::RunsOut;
    }

    /// At once: the picture is another one.
    void Stop()
    {
        m_stage = Stage::Off;
        m_pace.Stop();
    }

    /// One frame. `eye`: what the view turns round; `rests`: seconds since the mouse last moved; the pitch is held to `least` .. `most`.
    void Update(float& yaw, float& pitch, const Vec3& eye, float rests, float least, float most, float dt)
    {
        if (m_stage == Stage::Off)
        {
            return;
        }
        if (!m_known)
        {
            m_fromYaw = yaw;
            m_fromPitch = pitch;
            m_known = m_stage == Stage::Goes;
        }
        const float dx = m_at.x - eye.x;
        const float dz = m_at.z - eye.z;
        const float toYaw = std::atan2(dx, dz);
        const float toPitch = std::clamp(std::atan2(m_at.y - eye.y, std::hypot(dx, dz)), least, most);
        switch (m_stage)
        {
        case Stage::Waits:
            m_waited += dt;
            m_stage = rests >= kRests ? Stage::Goes : m_waited > m_hold ? Stage::Off : Stage::Waits;
            break;
        case Stage::Goes:
            m_stage = m_pace.Toward(yaw, pitch, toYaw, toPitch, dt) ? Stage::Holds : Stage::Goes;
            break;
        case Stage::Holds:
            m_pace.Toward(yaw, pitch, toYaw, toPitch, dt);
            m_hold -= dt;
            m_held += dt;
            m_stage = m_hold > 0.0f ? Stage::Holds : m_back ? Stage::Returns : Stage::RunsOut;
            break;
        case Stage::Returns:
            m_stage = m_pace.Toward(yaw, pitch, m_fromYaw, m_fromPitch, dt) ? Stage::Off : Stage::Returns;
            break;
        case Stage::RunsOut:
            m_stage = m_pace.RunOut(yaw, pitch, dt) ? Stage::Off : Stage::RunsOut;
            break;
        case Stage::Off:
            break;
        }
    }

    bool Active() const
    {
        return m_stage != Stage::Off;
    }

    /// Whether it has shown its target for `seconds`.
    bool HasShown(float seconds) const
    {
        return m_stage == Stage::Holds && m_held >= seconds;
    }

    /// Whether it is still on its way to what it shows.
    bool OnItsWay() const
    {
        return m_stage == Stage::Waits || m_stage == Stage::Goes;
    }

    /// Whether the picture is the glance's: on its way there, or there.
    bool Looks() const
    {
        return m_stage == Stage::Goes || m_stage == Stage::Holds;
    }

    const Vec3& At() const
    {
        return m_at;
    }

  private:
    enum class Stage
    {
        Off,
        Waits,   ///< for the hand on the mouse to rest
        Goes,
        Holds,
        Returns,
        RunsOut  ///< the player has the view
    };
    Pace m_pace;
    Stage m_stage = Stage::Off;
    Vec3 m_at{};
    float m_hold = 0.0f;   ///< UNITS: seconds left on the target
    float m_held = 0.0f; ///< and how long it has
    float m_waited = 0.0f;
    float m_fromYaw = 0.0f;
    float m_fromPitch = 0.0f;
    bool m_known = false;  ///< m_fromYaw is where the player looked
    bool m_back = false;   ///< nothing was touched since
};

/// The way of a held key on the ground while the view turns by itself.
class HeldWay
{
  public:
    /// The view turned by `by` on its own; `held`: a key of walking is down. Let go of, the keys go by the picture again.
    void Turned(float by, bool held)
    {
        m_off = held ? std::remainder(m_off + by, kRound) : 0.0f;
    }

    /// The hand turned it by `by`: toward the way she goes, the two come together first, and only then she turns too.
    void ByHand(float by)
    {
        if (m_off * by < 0.0f)
        {
            m_off = std::fabs(by) >= std::fabs(m_off) ? 0.0f : m_off + by;
        }
    }

    /// The keys go along `way` in a view along `yaw`: a walk of a script.
    void Point(float yaw, float way)
    {
        m_off = std::remainder(yaw - way, kRound);
    }

    /// The yaw that the keys go by in a view along `yaw`.
    float Yaw(float yaw) const
    {
        return yaw - m_off;
    }

  private:
    float m_off = 0.0f; ///< UNITS: radians the view has turned away from the way she goes
};

} // namespace dl::view
