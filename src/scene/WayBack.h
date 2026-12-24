// WayBack.h - when the body has to be brought back, and where to: the last place that it stood safely on.
// Back:   it sank in water for kSinkSeconds; it fell out of the town; it is wedged between a steep face and a wall, neither standing
//         nor falling, for kWedgedSeconds, so no key gets it out; or the player asked for it.
// Safe:   it has stood for kStoodSeconds out of the water, and the place is one to stand on in every prop state. That last question
//         needs the town, so the caller answers it, and is asked only when the rest holds.
// UNITS:  metres, seconds.
// Plain C++, no Windows: tested without a window (tests/test_wayback.cpp).
#pragma once

#include "scene/Camera.h"
#include "scene/TownEffects.h"

#include <cmath>

namespace dl::town
{

class WayBack
{
  public:
    static constexpr float kWedgedSpeed = 0.2f;   ///< UNITS: metres a second: slower than this in the air is no fall
    static constexpr float kWedgedSeconds = 1.0f;
    static constexpr float kStoodSeconds = 0.5f;

    /// The body in one frame.
    struct Body
    {
        Vec3 feet{};          ///< of the solid body
        bool grounded = false;
        bool inWater = false;
        bool lost = false;    ///< under the sea or out of the town
        bool asked = false;   ///< the player's key
    };

    /// Begins again at `safe`: the old place can be across the island.
    void Begin(const Vec3& safe)
    {
        m_safe = safe;
        m_stood = 0.0f;
        m_wedged = 0.0f;
    }

    /// True in the frame in which the body has to be put to Safe().
    bool Update(const Body& body, float dt)
    {
        if (!Sinking() && body.inWater)
        {
            m_sinking = kSinkSeconds;
        }
        bool back = body.asked || body.lost;
        if (Sinking())
        {
            m_sinking -= dt;
            back = back || m_sinking < 0.0f;
        }
        const float moved = std::hypot(body.feet.x - m_last.x, body.feet.y - m_last.y, body.feet.z - m_last.z);
        m_last = body.feet;
        m_wedged = !body.grounded && moved < kWedgedSpeed * dt ? m_wedged + dt : 0.0f;
        back = back || m_wedged > kWedgedSeconds;
        if (back)
        {
            m_sinking = -1.0f;
            m_wedged = 0.0f;
            m_stood = 0.0f;
            m_falls += body.asked ? 0 : 1;
        }
        return back;
    }

    /// After Update: the body stands at `feet` or not. `safeHere()` is asked once it has stood long enough.
    template <class SafeHere>
    void Stand(const Vec3& feet, bool grounded, float dt, SafeHere safeHere)
    {
        m_stood = grounded && !Sinking() ? m_stood + dt : 0.0f;
        if (m_stood > kStoodSeconds && safeHere())
        {
            m_safe = feet;
        }
    }

    bool Sinking() const
    {
        return m_sinking >= 0.0f;
    }
    const Vec3& Safe() const
    {
        return m_safe;
    }
    /// How often it came back unasked.
    int Falls() const
    {
        return m_falls;
    }

  private:
    Vec3 m_safe{};
    Vec3 m_last{};           ///< where the solid body was a frame ago
    float m_stood = 0.0f;    ///< UNITS: seconds on the ground without a break
    float m_sinking = -1.0f; ///< UNITS: seconds left of sinking; negative: not in the water
    float m_wedged = 0.0f;   ///< UNITS: seconds neither standing nor falling
    int m_falls = 0;
};

} // namespace dl::town
