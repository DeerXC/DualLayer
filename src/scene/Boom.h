// Boom.h - how far behind her the follow camera is when walls come and go, and what is cut away so that she is always seen
// (docs/DESIGN.md 3.7 "The camera").
// Least:  the camera comes no nearer than kLeast, whatever stands behind her. In a room a turn of the view used to bring it into her head:
//         she was not drawn in one direction of five, and a whole turn moved the camera 2 m in and out.
// Cut:    what lies between the camera and the inner face of that wall is cut away by the near plane of the projection (Cut), as the open
//         side of a doll's house is. So the camera may be behind a wall for a moment, too, and need not jump before it.
// Moves:  a spring without overshoot (critically damped): its speed never jumps, in or out. It goes out only when the way has been free for
//         kWait, or a row of doors and pillars would pump it.
// Rooms:  under a low ceiling it stays at kRoom at most, so that there is less to pull in when she turns.
// Plain maths, no Windows: tested without a window (tests/test_boom.cpp). UNITS: metres, seconds.
#pragma once

#include <algorithm>
#include <cmath>

namespace dl::follow
{

class Boom
{
  public:
    static constexpr float kLeast = 1.2f;   ///< her head and shoulders fill half the picture's height there. TUNE: 1.0 .. 1.5
    static constexpr float kRoom = 2.3f;    ///< TUNE: 1.8 .. 3
    static constexpr float kCeiling = 3.2f; ///< a ceiling lower than this over her head makes a room; a nave is no such room
    static constexpr float kIn = 0.12f;     ///< the time of the spring on the way in. TUNE: 0.08 .. 0.2
    static constexpr float kOut = 0.35f;    ///< and on the way out. TUNE: 0.25 .. 0.6
    static constexpr float kWait = 0.2f;    ///< how long the way has to be free. TUNE: 0.1 .. 0.5
    static constexpr float kFace = 0.31f;   ///< from the end of the free way to the face of the wall: the ball of the camera and one step (scene/TownPlayer.h)
    static constexpr float kBody = 0.30f;   ///< round her axis: what is never cut

    /// Put somewhere else: at `length`, at rest.
    void Reset(float length)
    {
        m_length = length;
        m_speed = 0.0f;
        m_free = kWait;
    }

    /// One frame. `clear`: the way that is free behind her; `most`: how far the player has set the camera, or kRoom.
    float Update(float clear, float most, float dt)
    {
        const float goal = std::clamp(clear, std::min(kLeast, most), most);
        const bool out = goal > m_length;
        m_free = out ? m_free + dt : 0.0f;
        const float to = out && m_free < kWait ? m_length : goal;
        const float rate = 2.0f / (out ? kOut : kIn);
        const float fade = std::exp(-rate * dt);
        const float off = m_length - to;
        const float push = (m_speed + rate * off) * dt; // the exact step of the spring, so that the frame rate changes nothing
        m_speed = (m_speed - rate * push) * fade;
        m_length = std::max(0.0f, to + (off + push) * fade);
        return m_length;
    }

    float Length() const
    {
        return m_length;
    }

    /// How much is cut away before a camera `away` from her with a free way of `clear`: 0 when nothing stands between.
    static float Cut(float away, float clear)
    {
        return std::clamp(away - clear - kFace, 0.0f, std::max(0.0f, away - kBody));
    }

  private:
    float m_length = 0.0f;
    float m_speed = 0.0f;
    float m_free = 0.0f; ///< for how long the goal has been farther out
};

} // namespace dl::follow
