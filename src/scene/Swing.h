// Swing.h - how a lantern that hangs by its ring lags behind the hand and swings out (docs/DESIGN.md 10.6).
// Method:  a damped pendulum, one small angle along x and one along z: a push of its pivot leans it the other way, its weight brings it
//          back, the grip takes the swing out of it.
// WHY not the whole push of the hand: in a turn on the spot the hand goes 5 m/s, and a free pendulum would fly up level. A hand carries
//          a lantern steadily: kFollows of the push comes through, and of a speed no more than kFastest.
// Slow frames: the frame is cut into steps of kStep, and one longer than kLongest counts as kLongest; so it cannot swing itself up.
// Plain C++, no Windows: tested without a window (tests/test_ties.cpp). UNITS: metres, seconds, radians.
#pragma once

#include "scene/Camera.h"

#include <cmath>

namespace dl
{

class Swing
{
  public:
    static constexpr float kPeriod = 1.1f;   ///< there and back
    static constexpr float kDamping = 0.27f; ///< of the critical one: a tenth of a swing is left after 1.5 s
    static constexpr float kLength = 0.30f;  ///< of a pendulum of that period
    static constexpr float kFollows = 0.25f; ///< TUNE: 0.15 .. 0.4: 5 degrees in a turn, 1 to 2 walking
    static constexpr float kFastest = 0.9f;  ///< UNITS: m/s

    /// It hangs still, and its next pivot is a new one.
    void Rest()
    {
        *this = Swing{};
    }

    /// One frame, at the end of which the ring is at `pivot`.
    void Update(float dt, const Vec3& pivot)
    {
        if (!(dt > 0.0f))
        {
            return; // a pause
        }
        if (!m_hangs)
        {
            m_hangs = true;
            m_pivot = pivot;
        }
        const float vx = (pivot.x - m_pivot.x) / dt;
        const float vz = (pivot.z - m_pivot.z) / dt;
        const float felt = 1.0f / (1.0f + std::hypot(vx, vz) / kFastest); // slow: all of it; fast: toward kFastest
        m_x.speed -= kFollows * (vx * felt - m_vx) / kLength;
        m_z.speed -= kFollows * (vz * felt - m_vz) / kLength;
        m_vx = vx * felt;
        m_vz = vz * felt;
        m_pivot = pivot;
        const float time = std::fmin(dt, kLongest);
        const int steps = static_cast<int>(std::ceil(time / kStep));
        for (int i = 0; i < steps; ++i)
        {
            m_x.Step(time / static_cast<float>(steps));
            m_z.Step(time / static_cast<float>(steps));
        }
    }

    /// How far its foot is off the plumb, along x and z.
    Vec3 Lean() const
    {
        return {m_x.angle, 0.0f, m_z.angle};
    }
    /// Nothing of the swing is left to be seen.
    bool Still() const
    {
        constexpr float kSeen = 0.004f; // a quarter of a degree: 2 mm at its foot
        return std::hypot(m_x.angle, m_z.angle) < kSeen && std::hypot(m_x.speed, m_z.speed) < kSeen * 6.0f;
    }

  private:
    static constexpr float kStep = 1.0f / 120.0f;
    static constexpr float kLongest = 0.1f;

    struct Angle
    {
        float angle = 0.0f;
        float speed = 0.0f;

        /// The speed first and the angle with the new speed (semi-implicit Euler): the other order gains energy with every step.
        void Step(float dt)
        {
            constexpr float kRate = 6.2831853f / kPeriod;
            speed -= (kRate * kRate * angle + 2.0f * kDamping * kRate * speed) * dt;
            angle += speed * dt;
        }
    };
    Angle m_x;
    Angle m_z;
    Vec3 m_pivot{};
    float m_vx = 0.0f; ///< the speed of the pivot it has felt
    float m_vz = 0.0f;
    bool m_hangs = false;
};

} // namespace dl
