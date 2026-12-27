// Crowd.h - the people as bodies that Nagi does not walk through (docs/DESIGN.md 3.11). Seen from above each is a circle, and a step
// that ends in one is moved out to its edge along the way from its middle, so she slides past whoever she walks at.
// Head on:  at the very middle of a person no side is nearer, and she would stand. She steps to the side where there is room.
// Shut in:  two rules see to it that nobody ever holds her fast.
//           A circle is never larger than her distance as the step began: whoever appears where she stands (a photo, a return) stops
//           only the steps that come nearer, and every way out is free.
//           Where no way leads round a person, neither left nor right, he gives way: pressed at for kYield seconds, he is no body
//           until she is past.
// Rejected: the people as solids of the town (Moments::SetExtra): the solver would throw her out of one who appears around her, perhaps
//           into a wall, and the camera would jump at everybody it passes.
// Plain C++, no Windows: tested without a window (tests/test_crowd.cpp). UNITS: metres, seconds.
#pragma once

#include "scene/Camera.h"

#include <algorithm>
#include <cmath>
#include <functional>
#include <vector>

namespace dl::crowd
{

inline constexpr float kApart = 0.55f; ///< between the middles of the two. TUNE: 0.45 .. 0.7
inline constexpr float kTall = 1.6f;   ///< more between the feet than this: one stands on another floor
inline constexpr float kYield = 0.6f;  ///< TUNE: 0.4 .. 1

class Bodies
{
  public:
    /// Where the step from `before` to `now` ends among `people` (their feet). `stands(at)`: whether her body has room at `at`.
    Vec3 Step(const std::vector<Vec3>& people, const Vec3& before, const Vec3& now, float dt, const std::function<bool(const Vec3&)>& stands)
    {
        const bool close = std::any_of(people.begin(), people.end(), [&](const Vec3& p) { return Beside(p, now) && Off(p, now) < kApart + 0.05f; });
        m_gives = m_gives && close;
        if (!close || m_gives)
        {
            m_pressed = close ? m_pressed : 0.0f;
            return now;
        }
        Vec3 at = now;
        for (int pass = 0; pass < 2; ++pass) // the second for one pushed out of the first into another
        {
            for (const Vec3& p : people)
            {
                at = PushedOut(p, before, at);
            }
        }
        const bool held = std::any_of(people.begin(), people.end(), [&](const Vec3& p) { return Inside(p, before, at); });
        if (held || (Off(at, now) > 0.0f && !stands(at)))
        {
            at = before;
        }
        const float asked = Off(before, now);
        const bool stopped = asked > 1.0e-5f && Off(before, at) < 0.3f * asked;
        const float side = stopped ? WayRound(people, before, now, stands) : 1.0f;
        m_pressed = side == 0.0f ? m_pressed + dt : 0.0f;
        m_gives = m_pressed >= kYield;
        if (stopped && side != 0.0f)
        {
            const Vec3 aside{before.x + side * (now.z - before.z), now.y, before.z - side * (now.x - before.x)};
            if (stands(aside) && std::none_of(people.begin(), people.end(), [&](const Vec3& p) { return Inside(p, before, aside); }))
            {
                return aside;
            }
        }
        return at;
    }

  private:
    float m_pressed = 0.0f; ///< how long she has pressed at one whom no way leads round
    bool m_gives = false;

    static float Off(const Vec3& a, const Vec3& b)
    {
        return std::hypot(a.x - b.x, a.z - b.z);
    }

    static bool Beside(const Vec3& p, const Vec3& at)
    {
        return std::fabs(p.y - at.y) < kTall;
    }

    /// The circle of `p` for a step that begins at `before`.
    static float Radius(const Vec3& p, const Vec3& before)
    {
        return std::min(kApart, Off(p, before));
    }

    static bool Inside(const Vec3& p, const Vec3& before, const Vec3& at)
    {
        return Beside(p, at) && Off(p, at) < Radius(p, before) - 1.0e-3f;
    }

    static Vec3 PushedOut(const Vec3& p, const Vec3& before, const Vec3& at)
    {
        const float off = Off(p, at);
        const float radius = Radius(p, before);
        if (!Beside(p, at) || off >= radius || off < 1.0e-4f)
        {
            return at;
        }
        return {p.x + (at.x - p.x) * radius / off, at.y, p.z + (at.z - p.z) * radius / off};
    }

    /// The side with room beside the one she walks at: 1 to her right, -1 to her left, 0 none.
    static float WayRound(const std::vector<Vec3>& people, const Vec3& before, const Vec3& now, const std::function<bool(const Vec3&)>& stands)
    {
        const float length = Off(before, now);
        float side = 1.0f;
        const float rightX = (now.z - before.z) / length;
        const float rightZ = -(now.x - before.x) / length;
        for (const Vec3& p : people)
        {
            if (!Beside(p, now) || Off(p, now) >= kApart)
            {
                continue;
            }
            const auto open = [&](float toward)
            {
                const Vec3 at{p.x + toward * rightX * (kApart + 0.05f), now.y, p.z + toward * rightZ * (kApart + 0.05f)};
                return stands(at) && std::none_of(people.begin(), people.end(), [&](const Vec3& other) { return Beside(other, at) && Off(other, at) < kApart; });
            };
            if (!open(1.0f) && !open(-1.0f))
            {
                return 0.0f;
            }
            // the side she is on already, so that she does not cross before him
            const float own = (now.x - p.x) * rightX + (now.z - p.z) * rightZ < -1.0e-3f ? -1.0f : 1.0f;
            side = open(own) ? own : -own;
        }
        return side;
    }
};

} // namespace dl::crowd
