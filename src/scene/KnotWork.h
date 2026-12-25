// KnotWork.h - from E at a knot to the line changed: the few seconds in which she steps up, turns and works on it
// (docs/DESIGN.md 3.6).
// Steps:    1. E is offered up to 1.6 m away (scene/Ties.h kReach), an arm is shorter: she walks to kArm from the post and
//              turns to it. A thing in the way stops her earlier: the walk is over as soon as she comes no nearer.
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
    static constexpr float kArm = 0.36f;    ///< from the feet to the near side of the post on the ground: where the hands of the clip meet
    static constexpr float kChange = 1.14f; ///< from the start of the hands to the line changed: the pull at the end of the clips tie_l and tie_r begins
    static constexpr float kHold = 1.4f;    ///< from the start of the hands to her feet free
    static constexpr float kRound = 0.52f;   ///< in the clips the right hand begins to go round the post here ..
    static constexpr float kRounded = 1.12f; ///< .. and has gone round it here
    static constexpr float kFacing = 0.15f; ///< UNITS: radians: turned to the knot well enough to start

    struct Now
    {
        bool starts = false;  ///< the hands start in this frame
        bool changes = false; ///< the line changes in this frame
    };

    /// E was pressed with the feet at `feet`; `post` is the radius of what the line is tied round, `speed` the pace she walks up with.
    void Begin(const Vec3& knot, float post, const Vec3& feet, float speed)
    {
        m_knot = knot;
        m_post = post;
        m_step = Step::WalkUp;
        // WHY twice the straight way: round the corner of a table she is slower, and out of time she stood short of the knot with
        // her hands beside it; what stops her for good is told by m_held
        m_left = 2.0f * std::fmax(0.0f, Off(feet) - kArm - post) / std::fmax(speed, 0.1f) + 0.4f; // and the start from a stand
        m_since = 0.0f;
        m_nearest = Off(feet);
        m_held = 0.0f;
    }

    void Stop()
    {
        m_step = Step::None;
    }

    bool Busy() const
    {
        return m_step != Step::None;
    }

    /// The hands are on the knot at `knot`, and the line has not changed yet.
    bool WorksOn(const Vec3& knot) const
    {
        return m_step == Step::Hands && m_since < kChange && std::hypot(knot.x - m_knot.x, knot.y - m_knot.y, knot.z - m_knot.z) < 0.01f;
    }
    const Vec3& Knot() const
    {
        return m_knot;
    }
    float Post() const
    {
        return m_post;
    }
    /// 0 .. 1: how far the right hand has gone round the post, twice in all.
    float Wound() const
    {
        return std::fmin(std::fmax((m_since - kRound) / (kRounded - kRound), 0.0f), 1.0f);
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
            const float off = Off(feet);
            m_held = off > m_nearest - 0.1f * dt ? m_held + dt : 0.0f; // nearer by less than 0.1 m/s
            m_nearest = std::fmin(m_nearest, off);
            m_step = off <= kArm + m_post || m_held > kHeldAtMost || m_left <= 0.0f ? Step::Turn : Step::WalkUp;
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
    static constexpr float kHeldAtMost = 0.2f; ///< longer than the start from a stand takes to move her

    Step m_step = Step::None;
    Vec3 m_knot{};
    float m_post = 0.0f;
    float m_left = 0.0f;  ///< of the walk or the turn, at most
    float m_since = 0.0f; ///< the start of the hands
    float m_nearest = 0.0f; ///< UNITS: metres to the knot, the least of this walk
    float m_held = 0.0f;    ///< for how long something has stopped her

    float Off(const Vec3& feet) const
    {
        return std::hypot(m_knot.x - feet.x, m_knot.z - feet.z);
    }
};

} // namespace dl::tie
