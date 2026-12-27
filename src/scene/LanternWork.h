// LanternWork.h - from E at the lantern on its stone to the lantern on its hook (docs/DESIGN.md 10.6).
// Steps:    1. She walks up until the ring is as far from her as the clip take_lamp reaches, and turns until it is in the clip's direction.
//           2. The clip: the fist closes round the ring and lifts it off the stone. From here on the lantern hangs from her hand.
//           3. She carries it straight to her stand before the hook and turns. If the stone is in the way, as for one
//              who took it from behind, she slides round it: its body is thin.
//           4. The clip hang: the ring goes over the hook. The game changes what stands where in that frame; soon after, her feet are free.
//           Whatever keeps her from a place ends the work, and the lantern is on its stone again: nothing is changed half way.
// The hand: she stops a centimetre or two beside the clip's place, so at the hand-over hand and ring are not quite at one point. Ring()
//           goes from the one to the other in a tenth of a second, and nothing jumps.
// WHY not scene/KnotWork.h made general: it has one place and one clip, and what this one is about, the thing between the places, it
// does not have.
// Plain C++, no Windows: tested without a window (tests/test_ties.cpp). UNITS: metres, seconds, radians as atan2(x, z).
#pragma once

#include "scene/Camera.h"

#include <cmath>

namespace dl::tie
{

class LanternWork
{
  public:
    /// Where a clip has the ring from her feet (data/motion/player.toml: take_lamp, hang), and its instants.
    struct Reach
    {
        float right;
        float ahead;
        float Away() const { return std::hypot(right, ahead); }
        float Aside() const { return std::atan2(right, ahead); } ///< how far to the right of her heading
    };
    static constexpr Reach kTake{0.16f, 0.40f};
    static constexpr Reach kHang{0.08f, 0.40f};
    static constexpr float kLifted = 0.42f; ///< of take_lamp: off the stone (the fist is closed at 0.38)
    static constexpr float kArm = 0.65f;    ///< the arm goes over to Holds::Lamp, which is there (0.25 s) as the clip ends
    static constexpr float kTaken = 0.9f;   ///< the clip ends
    static constexpr float kHung = 0.93f;   ///< of hang: the ring lies on the hook
    static constexpr float kFree = 1.45f;   ///< her feet are free: the hands have let go and are on the way down
    static constexpr float kOver = 0.12f;   ///< how long the ring takes from its place to the hand, and from the hand to the hook

    struct Now
    {
        bool takes = false;   ///< the clip take_lamp starts in this frame
        bool hangs = false;   ///< the clip hang starts in this frame
        bool changes = false; ///< the ring is on the hook
    };

    /// E was pressed with the feet at `feet`. `stone`, `hook`: the top of the ring at its two places; `stand`: her feet before the hook;
    /// `speed`: the pace she walks with.
    void Begin(const Vec3& stone, const Vec3& hook, const Vec3& stand, const Vec3& feet, float speed)
    {
        m_stone = stone;
        m_hook = hook;
        m_stand = stand;
        m_speed = std::fmax(speed, 0.1f);
        m_from = feet;
        Walk(Step::ToStone, feet);
    }

    void Stop()
    {
        m_step = Step::None;
    }

    bool Busy() const
    {
        return m_step != Step::None;
    }
    /// Where she stood as E was pressed: the change is asked for from there, as the hook is out of reach of it.
    const Vec3& From() const
    {
        return m_from;
    }

    /// The lantern is in her hand, or between it and one of its places, and is drawn at Ring().
    bool Moves() const
    {
        return (m_step == Step::Take && m_since >= kLifted) || m_step == Step::ToHook || m_step == Step::TurnToHook ||
               (m_step == Step::Hang && m_since < kHung);
    }
    /// Her right arm carries (render/HoldPose.h).
    bool ArmCarries() const
    {
        return (m_step == Step::Take && m_since >= kArm) || m_step == Step::ToHook || m_step == Step::TurnToHook;
    }
    /// The top of the ring, with her fist at `fist`.
    Vec3 Ring(const Vec3& fist) const
    {
        const bool hanging = m_step == Step::Hang;
        const float t = std::fmin(std::fmax((hanging ? kHung - m_since : m_since - kLifted) / kOver, 0.0f), 1.0f);
        const float held = m_step == Step::Take || hanging ? t * t * (3.0f - 2.0f * t) : 1.0f;
        const Vec3& place = hanging ? m_hook : m_stone;
        return {place.x + (fist.x - place.x) * held, place.y + (fist.y - place.y) * held, place.z + (fist.z - place.z) * held};
    }

    /// 0 .. 1 of her pace: 0 with her feet still. Slower over the last steps, so that she stops at the place and not after it.
    float Pace(const Vec3& feet) const
    {
        return !Walks() ? 0.0f : std::fmin(std::fmax(Left(feet) / 0.3f, 0.25f), 1.0f);
    }

    /// Her heading: the way she is to go, or, with her feet still, the one that has the ring where the clip has it.
    float Heading(const Vec3& feet) const
    {
        if (m_step == Step::ToHook)
        {
            return std::atan2(m_stand.x - feet.x, m_stand.z - feet.z);
        }
        const bool atHook = m_step == Step::TurnToHook || m_step == Step::Hang;
        const Vec3& ring = atHook ? m_hook : m_stone;
        const float to = std::atan2(ring.x - feet.x, ring.z - feet.z);
        return Walks() ? to : to - (atHook ? kHang : kTake).Aside();
    }

    /// One frame, with the feet and the heading as the last frame left them.
    Now Update(float dt, const Vec3& feet, float heading)
    {
        Now now;
        const float before = m_since;
        m_since += dt;
        if (Walks())
        {
            const float left = Left(feet);
            m_held = std::hypot(feet.x - m_last.x, feet.z - m_last.z) < 0.1f * dt ? m_held + dt : 0.0f; // slower than 0.1 m/s
            m_last = feet;
            const bool there = left <= kThere;
            if (there || m_held > kHeldAtMost || m_since > m_walkAtMost)
            {
                const Step turn = m_step == Step::ToStone ? Step::TurnToStone : Step::TurnToHook;
                Go(there || left <= kNearEnough ? turn : Step::None); // too far off for her hands: the lantern stays
            }
        }
        else if (m_step == Step::TurnToStone || m_step == Step::TurnToHook)
        {
            if (std::fabs(std::remainder(Heading(feet) - heading, 6.2831853f)) < kFacing || m_since > kTurnAtMost)
            {
                now.takes = m_step == Step::TurnToStone;
                now.hangs = !now.takes;
                Go(now.takes ? Step::Take : Step::Hang);
            }
        }
        else if (m_step == Step::Take && m_since >= kTaken)
        {
            Walk(Step::ToHook, feet);
        }
        else if (m_step == Step::Hang)
        {
            now.changes = before < kHung && m_since >= kHung;
            m_step = m_since >= kFree ? Step::None : Step::Hang;
        }
        return now;
    }

  private:
    enum class Step
    {
        None,
        ToStone,
        TurnToStone,
        Take,
        ToHook,
        TurnToHook,
        Hang
    };
    static constexpr float kThere = 0.01f;
    static constexpr float kNearEnough = 0.05f; ///< stopped by something this near, she still reaches: Ring() makes up for it
    static constexpr float kFacing = 0.05f;     ///< UNITS: radians
    static constexpr float kTurnAtMost = 0.8f;
    static constexpr float kHeldAtMost = 0.3f; ///< longer than a start from a stand takes to move her

    Step m_step = Step::None;
    Vec3 m_stone{};
    Vec3 m_hook{};
    Vec3 m_stand{};
    Vec3 m_from{};
    float m_speed = 1.0f;
    float m_since = 0.0f; ///< the start of the step
    float m_walkAtMost = 0.0f;
    Vec3 m_last{};          ///< her feet in the frame before
    float m_held = 0.0f;    ///< for how long something has stopped her

    bool Walks() const
    {
        return m_step == Step::ToStone || m_step == Step::ToHook;
    }
    void Go(Step step)
    {
        m_step = step;
        m_since = 0.0f;
    }
    void Walk(Step step, const Vec3& feet)
    {
        Go(step);
        m_last = feet;
        m_held = 0.0f;
        m_walkAtMost = 2.0f * Left(feet) / m_speed + 2.0f; // and the slow end
    }
    /// UNITS: metres she still has to go.
    float Left(const Vec3& feet) const
    {
        return m_step == Step::ToStone ? std::fmax(std::hypot(m_stone.x - feet.x, m_stone.z - feet.z) - kTake.Away(), 0.0f)
                                       : std::hypot(m_stand.x - feet.x, m_stand.z - feet.z);
    }
};

} // namespace dl::tie
