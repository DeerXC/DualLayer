// Boom.h - how far behind her the follow camera is when walls come and go, and what is cut away so that she is always seen
// (docs/DESIGN.md 3.7 "The camera").
// Least:  in a room the camera comes no nearer than kLeast, whatever stands behind her. In a room a turn of the view used to bring it into her head:
//         she was not drawn in one direction of five, and a whole turn moved the camera 2 m in and out.
// Cut:    what lies between the camera and the inner face of that wall is cut away by the near plane of the projection (Cut), as the open
//         side of a doll's house is. So the camera may be behind a wall for a moment, too, and need not jump before it.
// Outside: under the open sky nothing is kept behind a wall, because the hollow inside of the hill lies there: the camera comes in as near as the free way, faster, and
//         the view swings up to find room (scene/TownPlayer.h RiseFor). Where she stands with her back to a wall there is none, however far it swings:
//         the eye then goes up the face of the wall (Over), on a circle about her head, and she stays whole in the lower half of the picture.
// Moves:  a spring without overshoot (critically damped): its speed never jumps, in or out. It goes out only when the way has been free for
//         kWait, or a row of doors and pillars would pump it.
// Rooms:  what is a room the plan says (scene/Town.h RoomAt), one answer for all of it. In one that is low or narrow it stays at kRoom at most, so that there is
//         less to pull in when she turns.
// Things: what stands or hangs before the wall is cut with it (kThings): cut at the wall's face, a coat on its hook or a cupboard stood in halves before her.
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
    static constexpr float kCover = 3.2f;   ///< outdoors, what hangs lower than this over her head stops the view on its way up: a wall is cut there as in a room
    static constexpr float kNarrow = 5.0f;  ///< a room with a side or a ceiling shorter than this is low or narrow; the nave is not
    static constexpr float kIn = 0.12f;     ///< the time of the spring on the way in. TUNE: 0.08 .. 0.2
    static constexpr float kInOpen = 0.05f; ///< the same outside, where nothing may be cut for long. TUNE: 0.03 .. 0.08
    static constexpr float kOut = 0.35f;    ///< and on the way out. TUNE: 0.25 .. 0.6
    static constexpr float kWait = 0.2f;    ///< how long the way has to be free. TUNE: 0.1 .. 0.5
    static constexpr float kFace = 0.31f;   ///< from the end of the free way to the face of the wall: the ball of the camera and one step (scene/TownPlayer.h)
    static constexpr float kThings = 0.5f;  ///< as far before the wall as furniture and what hangs there reach. TUNE: 0.3 .. 0.7
    static constexpr float kFromHead = 1.2f;   ///< outside the eye keeps this far from her head, over it if not behind it, as kLeast in a room. TUNE: 0.9 .. 1.3
    static constexpr float kInPicture = 0.50f; ///< UNITS: radians: her head is no further than this under the middle of the picture; half the lens is 0.6 there
    static constexpr float kRises = 6.0f;      ///< UNITS: metres a second: what the eye rises or sinks at most. TUNE: 3 .. 8
    static constexpr float kBody = 0.30f;   ///< round her axis: what is never cut

    /// Put somewhere else: at `length`, at rest.
    void Reset(float length)
    {
        m_length = length;
        m_speed = 0.0f;
        m_free = kWait;
    }

    /// One frame. `clear`: the way that is free behind her; `most`: how far the player has set the camera, or kRoom.
    /// `room`: the walls may be cut, as in a room.
    float Update(float clear, float most, bool room, float dt)
    {
        const float goal = std::clamp(clear, room ? std::min(kLeast, most) : 0.0f, most);
        const bool out = goal > m_length;
        m_free = out ? m_free + dt : 0.0f;
        const float to = out && m_free < kWait ? m_length : goal;
        const float rate = 2.0f / (out ? kOut : room ? kIn : kInOpen);
        const float fade = std::exp(-rate * dt);
        const float off = m_length - to;
        const float push = (m_speed + rate * off) * dt; // the exact step of the spring, so that the frame rate changes nothing
        m_speed = (m_speed - rate * push) * fade;
        m_length = std::max(0.0f, to + (off + push) * fade);
        return m_length;
    }

    /// How far over the end of the way the eye goes, for a way of `length` behind her head and a view `down` radians under the level: to kFromHead
    /// from her head, and no higher than where she is still in the picture. 0 for a way that is long enough.
    static float Over(float length, float down)
    {
        const float back = length * std::cos(down);
        const float over = length * std::sin(down); // the view that looks down has the eye over her already
        const float circle = std::sqrt(std::max(0.0f, kFromHead * kFromHead - back * back));
        const float lowest = down + kInPicture; // the steepest line to her head that the picture holds
        const float seen = lowest < 1.55f ? back * std::tan(lowest) : circle;
        return std::max(0.0f, std::min(circle, seen) - over);
    }

    float Length() const
    {
        return m_length;
    }

    /// How much is cut away before a camera `away` from her with a free way of `clear`: 0 when nothing stands between. The part before the wall grows
    /// with the depth in it, so that nothing goes from the picture in one frame. `nearer`: how much nearer to the camera her body is than the point it
    /// turns round, which trails her: stepping back toward the camera she would lose her face.
    static float Cut(float away, float clear, float nearer = 0.0f)
    {
        const float inWall = std::max(0.0f, away - clear - kFace);
        return std::min(inWall + std::min(inWall, kThings), std::max(0.0f, away - std::max(0.0f, nearer) - kBody));
    }

  private:
    float m_length = 0.0f;
    float m_speed = 0.0f;
    float m_free = 0.0f; ///< for how long the goal has been farther out
};

} // namespace dl::follow
