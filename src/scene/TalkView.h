// TalkView.h - the view of a talk (docs/DESIGN.md 3.11): it steps aside so that both are seen, and turns round the middle of the two
// in place of her alone.
// Aside:   as a talk begins one yaw is chosen (Begin), and the view turns there at the pace of scene/ViewTurn.h. A turn of the mouse ends it:
//          the view is then the player's for the rest of the talk.
// Choice:  the view as it is, if both are seen in it; else the least turn that shows them, on this side of the line between the two and
//          on the other; the same again with less room for the camera, and last from behind the other one, whose face is then unseen.
//          What a wall hides is asked of the caller, who has the town.
// Middle:  eased in and out, so that neither the beginning nor the end of a talk moves the picture in one frame.
// UNITS:   metres, radians, seconds.
// Plain C++, no Windows: tested without a window (tests/test_talkview.cpp).
#pragma once

#include "scene/Camera.h"
#include "scene/FollowCamera.h"
#include "scene/ViewTurn.h"

#include <algorithm>
#include <cmath>
#include <utility>
#include <vector>

namespace dl::talk
{

class TalkView
{
  public:
    static constexpr float kBeside = 0.70f;                         ///< UNITS: radians (40 degrees) off the line between the two. TUNE: under 0.45 she hides the other
    static constexpr float kTurns[] = {0.0f, 0.30f, 0.60f, 0.87f};  ///< UNITS: radians past kBeside, to 90 degrees: the two from the side
    static constexpr float kRooms[] = {2.0f, 1.4f};                 ///< UNITS: metres the camera needs behind the middle of the two; the second one, tight, before a back
    static constexpr float kEase = 5.0f;                            ///< UNITS: 1 / seconds: at the middle of the two in about half a second. TUNE

    /// A talk begins between `her` and the one at `at`, the view looking along `yaw`. `sees(yaw, room)`: with the camera at least `room`
    /// behind the middle of the two, nothing stands before either.
    template <class Sees>
    void Begin(const Vec3& her, const Vec3& at, float yaw, Sees sees)
    {
        const float line = std::atan2(at.x - her.x, at.z - her.z);
        const float here = follow::BesideYaw(yaw, line, kBeside);
        const float side = std::remainder(here - line, kRound) < 0.0f ? -1.0f : 1.0f;
        std::vector<std::pair<float, float>> views{{here, kRooms[0]}}; // the yaw and the room it needs
        for (const float room : kRooms)
        {
            for (const float turn : kTurns)
            {
                views.push_back({line + side * (kBeside + turn), room});
                views.push_back({line - side * (kBeside + turn), room});
            }
        }
        const float behind = line + 0.5f * kRound;
        views.push_back({behind - side * kBeside, kRooms[0]});
        views.push_back({behind + side * kBeside, kRooms[0]});
        const auto found = std::find_if(views.begin(), views.end(), [&](const std::pair<float, float>& v) { return sees(v.first, v.second); });
        m_yaw = found != views.end() ? found->first : here;
        m_aside = true;
    }

    /// The player has turned the view.
    void HandBack()
    {
        m_aside = false;
    }

    /// The yaw of this frame for a view that looks along `yaw`. `on`: the talk still runs, seen from the camera behind her.
    float Yaw(float yaw, bool on, float dt)
    {
        m_aside = m_aside && on;
        float level = 0.0f; // the pitch stays the player's
        if (m_aside)
        {
            m_pace.Toward(yaw, level, m_yaw, level, dt);
        }
        else
        {
            m_pace.RunOut(yaw, level, dt);
        }
        return yaw;
    }

    /// What the view turns round, level with `eye`: her eye, and in a talk the middle between it and the one at `at`.
    Vec3 Middle(const Vec3& eye, bool talks, const Vec3& at, float dt)
    {
        if (talks)
        {
            m_by = {0.5f * (at.x - eye.x), 0.0f, 0.5f * (at.z - eye.z)};
        }
        m_between += ((talks ? 1.0f : 0.0f) - m_between) * Eased(dt);
        return {eye.x + m_between * m_by.x, eye.y, eye.z + m_between * m_by.z};
    }

    /// 0 .. 1, eased: how far the view has gone to the middle, and the other one has turned to her.
    float Between() const
    {
        return m_between;
    }

    /// UNITS: metres, level: the way from her to the middle, so half the way to the other one.
    const Vec3& By() const
    {
        return m_by;
    }

  private:
    static constexpr float kRound = 6.2831853f;

    view::Pace m_pace;      ///< of the turn to m_yaw
    bool m_aside = false;   ///< the view still turns to m_yaw
    float m_yaw = 0.0f;     ///< UNITS: radians
    float m_between = 0.0f;
    Vec3 m_by{};            ///< UNITS: metres from her to the middle, level: kept as the talk ends, while the view goes back

    static float Eased(float dt)
    {
        return 1.0f - std::exp(-kEase * dt);
    }
};

} // namespace dl::talk
