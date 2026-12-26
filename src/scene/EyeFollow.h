// EyeFollow.h - the height at which the third-person camera holds its eye over the body (docs/DESIGN.md 3.7).
// Why:      a camera that follows a fall exactly keeps the figure still on the screen and moves the whole world
//           instead, so a fall of 2 m has no height in it and feels floaty. Here the eye lags, so the figure visibly
//           goes down in the picture; on the ground it settles in a moment. Stairs and ramps are followed
//           closely (a small change is eased over 0.03 s), so that walking up the town does not shake the picture.
// Rule:     err = the eye of the body minus the held eye. A change of more than kSnap is a teleport (a return, a
//           respawn) and is followed at once. On the ground: kStairRate for a small error, kGroundRate for a larger
//           one (the settle after a landing). In the air: kFallRate, and the held eye is never more
//           than kMaxLagDown over the body's, so that the figure stays in the picture whatever the fall.
// Level:    GroundFollow is the same thought for the two level axes: what the view turns round trails the body by speed / kRate, so
//           a start, a stop and a turn on the spot reach the picture softened, and at an even pace it moves as fast as she does.
//           Rejected: a spring, because it overshoots at every stop and a view that swings back makes the player unwell.
// Plain maths, no Windows: tested in tests/test_camera.cpp. UNITS: metres, seconds, 1 / seconds.
#pragma once

#include <cmath>

namespace dl::town
{

class EyeFollow
{
  public:
    static constexpr float kStairRate = 30.0f;   ///< a small change of height on the ground
    static constexpr float kStairBand = 0.5f;    ///< UNITS: metres: what counts as small
    static constexpr float kGroundRate = 12.0f;  ///< the settle after a landing
    static constexpr float kFallRate = 11.0f;    ///< in the air
    static constexpr float kMaxLagDown = 0.8f;   ///< UNITS: metres the held eye may stay over the body's
    static constexpr float kSnap = 5.0f;         ///< UNITS: metres: a larger change is followed at once

    void Reset(float y)
    {
        m_y = std::isfinite(y) ? y : 0.0f;
    }

    float Held() const
    {
        return m_y;
    }

    /// `bodyEye`: the height of the eye of the walking body. Returns the held eye.
    float Update(float bodyEye, bool grounded, float dt)
    {
        if (!std::isfinite(bodyEye))
        {
            return m_y;
        }
        const float err = bodyEye - m_y;
        if (!(dt > 0.0f) || !std::isfinite(dt) || std::fabs(err) > kSnap)
        {
            m_y = std::fabs(err) > kSnap ? bodyEye : m_y;
            return m_y;
        }
        const float ground = std::fabs(err) < kStairBand ? kStairRate : kGroundRate;
        const float rate = grounded ? ground : kFallRate;
        m_y += err * (1.0f - std::exp(-rate * dt));
        if (!grounded)
        {
            const float highest = bodyEye + kMaxLagDown;
            m_y = m_y > highest ? highest : m_y;
        }
        return m_y;
    }

  private:
    float m_y = 0.0f;
};

class GroundFollow
{
  public:
    static constexpr float kRate = 14.0f; ///< a jog of 4.4 m/s trails by 0.31 m. TUNE: 10 loose .. 25 stiff
    static constexpr float kMost = 0.40f; ///< UNITS: metres it may trail: a sprint keeps her as near the middle as a jog
    static constexpr float kSnap = 3.0f;  ///< UNITS: metres: a larger change is a teleport and is followed at once

    void Reset(float x, float z)
    {
        m_x = x;
        m_z = z;
    }

    float X() const
    {
        return m_x;
    }

    float Z() const
    {
        return m_z;
    }

    /// `x`, `z`: where the body is.
    void Update(float x, float z, float dt)
    {
        if (!std::isfinite(x) || !std::isfinite(z) || !(dt > 0.0f) || !std::isfinite(dt))
        {
            return;
        }
        const float left = std::exp(-kRate * dt); // the share of the way that is still to go after this frame
        float dx = (m_x - x) * left;
        float dz = (m_z - z) * left;
        const float trail = std::sqrt(dx * dx + dz * dz);
        const float keep = trail > kSnap ? 0.0f : trail > kMost ? kMost / trail : 1.0f;
        m_x = x + dx * keep;
        m_z = z + dz * keep;
    }

  private:
    float m_x = 0.0f;
    float m_z = 0.0f;
};

} // namespace dl::town
