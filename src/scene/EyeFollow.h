// EyeFollow.h - the height at which the third-person camera holds its eye over the body (docs/DESIGN.md 3.7).
// Why:      a camera that follows a jump exactly keeps the figure still on the screen and moves the whole world
//           instead, so a jump of 2 m has no height in it and feels floaty. Here the eye lags: while the body rises
//           the eye follows slowly, so the figure visibly goes up in the picture; while it falls the eye follows
//           faster, so the landing is seen; on the ground it settles in a moment. Stairs and ramps are followed
//           closely (a small change is eased over 0.03 s), so that walking up the town does not shake the picture.
// Rule:     err = the eye of the body minus the held eye. A change of more than kSnap is a teleport (a return, a
//           respawn) and is followed at once. On the ground: kStairRate for a small error, kGroundRate for a larger
//           one (the settle after a landing). In the air or in a pull-up: kRiseRate while the body is above the held
//           eye, kFallRate while it is below it, kPullRate in a pull-up; and the lag is never more than kMaxLagUp
//           above or kMaxLagDown below, so that the figure stays in the picture whatever the fall.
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
    static constexpr float kRiseRate = 5.0f;     ///< in the air, the body above the held eye
    static constexpr float kFallRate = 9.0f;     ///< in the air, the body below the held eye
    static constexpr float kPullRate = 9.0f;     ///< in a pull-up
    static constexpr float kMaxLagUp = 0.8f;     ///< UNITS: metres the held eye may stay under the body's
    static constexpr float kMaxLagDown = 1.4f;   ///< UNITS: metres the held eye may stay over the body's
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
    float Update(float bodyEye, bool grounded, bool pulling, float dt)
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
        float rate = 0.0f;
        if (pulling)
        {
            rate = kPullRate;
        }
        else if (grounded)
        {
            rate = std::fabs(err) < kStairBand ? kStairRate : kGroundRate;
        }
        else
        {
            rate = err > 0.0f ? kRiseRate : kFallRate;
        }
        m_y += err * (1.0f - std::exp(-rate * dt));
        if (!grounded || pulling)
        {
            const float lowest = bodyEye - kMaxLagUp;
            const float highest = bodyEye + kMaxLagDown;
            m_y = m_y < lowest ? lowest : (m_y > highest ? highest : m_y);
        }
        return m_y;
    }

  private:
    float m_y = 0.0f;
};

} // namespace dl::town
