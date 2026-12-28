// Viewfinder.h - the mother's camera held to the eye (docs/DESIGN.md 3.1): raised while its key is held, the photo of a
// near spot laid over the picture, the match of the photo with the world, and the shutter.
// Overlay:  a photo shows from `reach` metres and `turnReach` degrees inward, and grows more opaque with both: its
//           strength is the product of two smooth ramps, so it is 0 at the edge of either and never jumps. Of several
//           photos in reach the strongest is shown.
// Match:    within `matchDistance` and `matchTurn` of the spot. The shutter enters only then. Both are wide on
//           purpose: finding the spot is the puzzle, holding still on it is not (DESIGN 2, rule 7).
// Moments:  a photo of the moment she is in is not shown: it would lead to where she already is. Right after a photo
//           is entered she stands on its spot, so without this rule the same photo would match at once.
// Shutter:  an entered photo lowers the camera, and it stays down until the key is let go: a key still held would
//           raise it again in the new moment.
// Plain C++, no Windows: tested without a window (tests/test_viewfinder.cpp).
// UNITS:    metres, seconds, radians; degrees in the settings, as in the config.
#pragma once

#include "core/Config.h"
#include "scene/PhotoSpots.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <string>

namespace dl::photo
{

/// The lens of the viewfinder and of the photos (app/TownSessionPhotos.cpp), vertical. One number and not a setting: a photo
/// lines up with the world only through the lens it was taken with.
inline constexpr float kFinderFovDeg = 55.0f; ///< UNITS: degrees

/// [viewfinder] of the config.
struct ViewfinderSettings
{
    float raiseSeconds = 0.40f;  ///< from her back to the eye
    float reach = 20.0f;         ///< UNITS: metres: a photo shows from here (DESIGN 3.1: about 20 m)
    float turnReach = 40.0f;     ///< UNITS: degrees off the photo's view at which it starts to show
    float matchDistance = 1.2f;  ///< UNITS: metres from the spot
    float matchTurn = 6.0f;      ///< UNITS: degrees off the photo's view
    float opacity = 0.65f;       ///< of the photo at the match: the world still shows through it
};

/// [viewfinder], each number held to a range that can be played.
inline ViewfinderSettings ReadViewfinder(const Config& config)
{
    const ViewfinderSettings d;
    const auto read = [&config](const char* key, float fallback, float least, float most)
    { return std::clamp(config.GetFloat("viewfinder", key, fallback), least, most); };
    ViewfinderSettings s;
    s.raiseSeconds = read("raise_seconds", d.raiseSeconds, 0.0f, 2.0f);
    s.matchDistance = read("match_distance", d.matchDistance, 0.3f, 5.0f);
    s.matchTurn = read("match_turn", d.matchTurn, 1.0f, 30.0f);
    s.reach = read("reach", d.reach, s.matchDistance + 1.0f, 100.0f); // wider than the match: the ramp has a length
    s.turnReach = read("turn_reach", d.turnReach, s.matchTurn + 1.0f, 120.0f);
    s.opacity = read("opacity", d.opacity, 0.1f, 1.0f);
    return s;
}

/// 1 at `full` and nearer, 0 at `none` and farther, a smoothstep between (no kink at either end).
inline float Nearness(float value, float full, float none)
{
    const float t = std::clamp((none - value) / (none - full), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// The angle between two views, UNITS: degrees. From the two directions and not the difference of the yaws: looking
/// steeply down, a large turn of the yaw moves the view little.
inline float TurnBetween(float yawA, float pitchA, float yawB, float pitchB)
{
    const float dot = std::cos(pitchA) * std::cos(pitchB) * std::cos(yawA - yawB) + std::sin(pitchA) * std::sin(pitchB);
    return std::acos(std::clamp(dot, -1.0f, 1.0f)) * 57.29578f;
}

class Viewfinder
{
  public:
    struct Input
    {
        float dt = 0.0f;
        bool raiseHeld = false;
        bool shutterPressed = false; ///< the key went down in this frame
        bool allowed = false;        ///< she can hold the camera now (on her feet, her hands free, no switch running)
        Vec3 feet{};
        float yaw = 0.0f;
        float pitch = 0.0f;
        day::Moment moment = day::Moment::Night; ///< the moment she is in
    };

    void SetSettings(const ViewfinderSettings& settings)
    {
        m_settings = settings;
    }

    /// One frame. Returns the photo the shutter entered; nullptr in every other frame.
    const Spot* Update(const Input& in, const PhotoSpots& spots)
    {
        if (!in.raiseHeld)
        {
            m_spent = false;
        }
        const bool up = in.raiseHeld && in.allowed && !m_spent;
        const float step = m_settings.raiseSeconds > 0.0f ? in.dt / m_settings.raiseSeconds : 1.0f;
        m_raised = std::clamp(m_raised + (up ? step : -step), 0.0f, 1.0f);
        Look(in, spots);
        if (!in.shutterPressed || !up || !m_matched)
        {
            return nullptr;
        }
        const Spot* entered = m_shown;
        m_spent = true;
        m_matched = false;
        return entered;
    }

    static constexpr float kTaken = 0.42f; ///< the share of the act at which the view leaves: her hand has the camera (render/CameraReach.h kHold)

    /// 0: the camera hangs on her back .. 1: at the eye; linear in time: what her arms do.
    float Reach() const
    {
        return m_raised;
    }
    /// 0 .. 1: how far the view is at her eye, eased at both ends. It leaves just after her hand has the camera, so that the
    /// hand that goes back for it is seen.
    float Raised() const
    {
        const float t = std::max(m_raised - kTaken, 0.0f) / (1.0f - kTaken);
        return t * t * (3.0f - 2.0f * t);
    }
    /// The photo laid over the picture; nullptr: only the frame.
    const Spot* Shown() const
    {
        return m_shown;
    }
    /// She stands on its spot, wherever she looks: what is left is to turn.
    bool OnSpot() const
    {
        return m_onSpot;
    }
    /// 0 .. 1: how opaque that photo is.
    float Opacity() const
    {
        return m_opacity;
    }
    /// 0 .. 1: the same without the setting: 1 at the match (what is heard of the photo, sound/Mix.h PhotoHeard).
    float Clear() const
    {
        return m_opacity / m_settings.opacity;
    }
    /// The photo and the world line up: the frame turns warm, and the shutter works.
    bool Matched() const
    {
        return m_matched;
    }

  private:
    void Look(const Input& in, const PhotoSpots& spots)
    {
        m_shown = nullptr;
        m_opacity = 0.0f;
        m_matched = false;
        m_onSpot = false;
        if (m_raised < 1.0f)
        {
            return; // on its way up or down: the picture is not the viewfinder's yet
        }
        for (const Spot& s : spots.All())
        {
            if (!s.placed || s.moment == in.moment)
            {
                continue;
            }
            const float dx = in.feet.x - s.stand.x;
            const float dy = in.feet.y - s.stand.y;
            const float dz = in.feet.z - s.stand.z;
            const float distance = std::sqrt(dx * dx + dy * dy + dz * dz);
            const float turn = TurnBetween(in.yaw, in.pitch, s.yaw, s.pitch);
            const float strength = Nearness(distance, m_settings.matchDistance, m_settings.reach) *
                                   Nearness(turn, m_settings.matchTurn, m_settings.turnReach) * m_settings.opacity;
            if (strength > m_opacity)
            {
                m_shown = &s;
                m_opacity = strength;
                m_onSpot = distance <= m_settings.matchDistance;
                m_matched = m_onSpot && turn <= m_settings.matchTurn;
            }
        }
    }

    ViewfinderSettings m_settings;
    float m_raised = 0.0f; ///< 0 .. 1, linear in time
    bool m_spent = false;  ///< a photo was entered and the key has not been let go since
    const Spot* m_shown = nullptr; ///< BORROWS: a spot of the table given to the last Update
    float m_opacity = 0.0f;
    bool m_onSpot = false;
    bool m_matched = false;
};

} // namespace dl::photo
