// KnotWork.h - from E at a knot to the line changed: the few seconds in which she steps up, turns and works on it
// (docs/DESIGN.md 3.6).
// Steps:    1. E is offered up to 1.6 m away (scene/Ties.h kReach), an arm is shorter: she walks to kStand from the knot and
//              turns to it. A post or a wall in the way stops her earlier, so the walk has a time limit and not only a goal.
//           2. The hands start; the line changes kChange later, when they are at the knot.
//           3. Her feet are free again after kHold; the arms come down on the way.
// WHY no jump to the place, as at a thing to push (scene/Shove.h): the way is a metre long and in full view.
// Plain C++, no Windows: tested without a window (tests/test_ties.cpp). UNITS: metres, seconds.
#pragma once

#include "scene/Camera.h"

#include <cmath>

namespace dl::tie
{

class KnotWork
{
  public:
    static constexpr float kStand = 0.42f;  ///< from the feet to the knot on the ground: where the hands of the clip meet
    static constexpr float kChange = 0.5f;  ///< from the start of the hands to the line changed
    static constexpr float kHold = 0.8f;    ///< from the start of the hands to her feet free
    static constexpr float kFacing = 0.15f; ///< UNITS: radians: turned to the knot well enough to start

    struct Now
    {
        bool starts = false;  ///< the hands start in this frame
        bool changes = false; ///< the line changes in this frame
    };

    /// E was pressed with the feet at `feet`; `speed` is the pace she walks up with.
    void Begin(const Vec3& knot, const Vec3& feet, float speed)
    {
        m_knot = knot;
        m_step = Step::WalkUp;
        m_left = std::fmax(0.0f, Off(feet) - kStand) / std::fmax(speed, 0.1f) + 0.4f; // the start from a stand, and some more
        m_since = 0.0f;
    }

    void Stop()
    {
        m_step = Step::None;
    }

    bool Busy() const
    {
        return m_step != Step::None;
    }

    /// She is to walk toward the knot in this frame.
    bool WalksUp() const
    {
        return m_step == Step::WalkUp;
    }

    /// The heading from `feet` to the knot, as atan2(x, z).
    float Heading(const Vec3& feet) const
    {
        return std::atan2(m_knot.x - feet.x, m_knot.z - feet.z);
    }

    /// One frame, with the feet and the heading as the last frame left them.
    Now Update(float dt, const Vec3& feet, float heading)
    {
        Now now;
        if (m_step == Step::WalkUp)
        {
            m_left -= dt;
            m_step = Off(feet) <= kStand || m_left <= 0.0f ? Step::Turn : Step::WalkUp;
            m_left = m_step == Step::Turn ? kTurnAtMost : m_left;
        }
        else if (m_step == Step::Turn)
        {
            m_left -= dt;
            const float off = std::remainder(Heading(feet) - heading, 6.2831853f);
            if (std::fabs(off) < kFacing || m_left <= 0.0f)
            {
                m_step = Step::Hands;
                now.starts = true;
            }
        }
        else if (m_step == Step::Hands)
        {
            const float before = m_since;
            m_since += dt;
            now.changes = before < kChange && m_since >= kChange;
            m_step = m_since >= kHold ? Step::None : Step::Hands;
        }
        return now;
    }

  private:
    enum class Step
    {
        None,
        WalkUp,
        Turn,
        Hands
    };
    static constexpr float kTurnAtMost = 0.8f;

    Step m_step = Step::None;
    Vec3 m_knot{};
    float m_left = 0.0f;  ///< of the walk or the turn, at most
    float m_since = 0.0f; ///< the start of the hands

    float Off(const Vec3& feet) const
    {
        return std::hypot(m_knot.x - feet.x, m_knot.z - feet.z);
    }
};

} // namespace dl::tie
