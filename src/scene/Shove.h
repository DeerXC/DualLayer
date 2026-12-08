// Shove.h - the hands on a thing to push (docs/DESIGN.md 3.6): E at it, in A, grips the face of its first box nearest the
// body; then forward pushes it and back pulls it, straight out from that face, the body going with it; E again, a jump or a
// switch of the moment lets go. The way of the action adventure games: the body stands square to the face and the stick only
// says push or pull; to move it another way the player lets go and grips another face.
// Weight:    the thing does not jump to the speed of a walk: it gathers speed (kAccel) up to kPushSpeed, or the slower
//            kPullSpeed, and stops at once when let go of the stick. A pull out of a corner always gets it back, so it is
//            never stuck where the puzzle is lost.
// A frame:   the slide of the frame is tried (Things::Slide: level floor under it, nothing of A in its way); when it is
//            refused, half of it, and so on, so that it comes up flush against a wall. Then the body's place after it (its
//            balls clear of A and a floor under them, the thing not counted: on a push the body walks into where it was).
// Settling:  pushed to within kPushNear of its goal (Things.h), it is let into its place: it slides onto the goal on its own
//            and is open there (Things::MoveTo). Only on the way in: pulled away, it is shut and stays where it is pulled.
// Plain logic, no Windows, no Direct3D: tested without a window (tests/test_things.cpp).
// UNITS: metres and seconds. Space: left-handed, +Y up.
#pragma once

#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Things.h"

#include <cmath>

namespace dl::town
{
/// The balls of the walking body (Player.h) from its feet, and their radius: what must fit where the body is carried.
struct Body
{
    Vec3 balls[3]{};
    int count = 0;
    float radius = 0.0f;
};

/// The body of `player` as the shove carries it: its three balls from its solid feet.
inline Body BodyOf(const Player& player)
{
    Body b;
    const Vec3 f = player.SolidFeet();
    for (int k = 0; k < 3; ++k)
    {
        const Vec3 c = player.Ball(k);
        b.balls[k] = {c.x - f.x, c.y - f.y, c.z - f.z};
    }
    b.count = 3;
    b.radius = player.GetSettings().radius;
    return b;
}

class Shove
{
  public:
    static constexpr float kPushSpeed = 0.9f; ///< UNITS: m/s a heavy thing is pushed at, once under way (a slow walk)
    static constexpr float kPullSpeed = 0.7f; ///< UNITS: m/s it is pulled at: walking backward, the body leans on it less
    static constexpr float kAccel = 2.5f;     ///< UNITS: m/s^2 it gathers speed at: about a third of a second to get under way
    static constexpr float kGap = 0.05f;      ///< UNITS: metres between the body's balls and the face it grips
    static constexpr float kNudge = 0.08f;    ///< UNITS: metres a ball may be pushed out where the body is carried: a post or a crate's corner nudges it, as walking would
    static constexpr float kStepUp = 0.3f;    ///< UNITS: metres the balls are tried over the feet: the body steps over a kerb or a tread, as it walks
    static constexpr int kHalvings = 4;       ///< a refused slide is tried at a half, a quarter ...: it ends within 1/16 of a frame's slide of a wall

    /// What a frame of holding did.
    struct Out
    {
        Vec3 feet{};          ///< where the body stands now
        bool moved = false;   ///< the thing stands in a new place (the solids changed)
        bool opened = false;  ///< ... and that place is its goal (Things::Text has its line)
    };

    bool Holding() const
    {
        return m_thing >= 0;
    }
    /// It is sliding onto its goal on its own: the hands stay on it until it is there.
    bool Settling() const
    {
        return m_settling;
    }
    int Thing() const
    {
        return m_thing;
    }
    /// The way from the body into the thing (x and z, length 1): the way the figure faces.
    Vec3 Axis() const
    {
        return m_axis;
    }
    /// UNITS: m/s along Axis (less than 0: a pull).
    float Speed() const
    {
        return m_speed;
    }

    /// Grips thing `thing` from `feet`: the face of its first box that the body is most in front of. True with `standAt`, the
    /// feet square in front of that face, when the body fits there; false (nothing held) when it does not.
    bool Take(int thing, Things& things, Moments& moments, const Body& body, const Vec3& feet, Vec3& standAt)
    {
        const std::size_t i = static_cast<std::size_t>(thing);
        if (!things.IsPush(i))
        {
            return false;
        }
        const ThingBox m = things.Mover(i);
        const float c = std::cos(m.yaw);
        const float s = std::sin(m.yaw);
        const float dx = feet.x - m.centre.x;
        const float dz = feet.z - m.centre.z;
        const float lu = dx * c + dz * s; // the feet on the box's own axes
        const float lv = -dx * s + dz * c;
        float su = 0.0f;
        float sv = 0.0f;
        float out = 0.0f;
        if (std::fabs(lu) / m.half.x >= std::fabs(lv) / m.half.z)
        {
            su = lu >= 0.0f ? 1.0f : -1.0f;
            out = m.half.x;
        }
        else
        {
            sv = lv >= 0.0f ? 1.0f : -1.0f;
            out = m.half.z;
        }
        const float wx = su * c - sv * s; // the face's outward normal in the world
        const float wz = su * s + sv * c;
        const float d = out + body.radius + kGap;
        Vec3 at{m.centre.x + wx * d, feet.y, m.centre.z + wz * d};
        if (!FloorUnder(moments, at, at.y) || !Fits(moments, body, at))
        {
            return false;
        }
        m_thing = thing;
        m_axis = {-wx, 0.0f, -wz}; // a push moves it away from the body
        m_speed = 0.0f;
        m_settling = false;
        standAt = at;
        return true;
    }

    /// Lets go (the caller waits while it is Settling).
    void Drop()
    {
        m_thing = -1;
        m_speed = 0.0f;
        m_settling = false;
    }

    /// A frame of holding: `wish` is the way the player steers (x and z, length up to 1). Along the axis into the thing it pushes,
    /// against it pulls, across it nothing.
    Out Update(float dt, const Vec3& wish, Things& things, Moments& moments, Traces& traces, const Body& body, const Vec3& feet)
    {
        Out out;
        out.feet = feet;
        if (m_thing < 0)
        {
            return out;
        }
        const std::size_t i = static_cast<std::size_t>(m_thing);
        if (m_settling)
        {
            return Settle(dt, i, things, moments, traces, body, feet);
        }
        const float along = wish.x * m_axis.x + wish.z * m_axis.z;
        const float target = along > 0.3f ? kPushSpeed : (along < -0.3f ? -kPullSpeed : 0.0f);
        if (target == 0.0f || target * m_speed < 0.0f)
        {
            m_speed = 0.0f; // let go of the stick, or turned: a heavy thing stops at once
        }
        const float gain = kAccel * dt;
        m_speed = target > m_speed ? std::fmin(target, m_speed + gain) : std::fmax(target, m_speed - gain);
        if (m_speed == 0.0f)
        {
            return out;
        }
        const Vec3 before = things.Offset(i);
        const float farBefore = Far(things, i);
        float d = m_speed * dt;
        Vec3 to{};
        bool ok = false;
        for (int k = 0; k <= kHalvings && !ok; ++k, d *= 0.5f)
        {
            ok = things.Slide(i, {m_axis.x * d, 0.0f, m_axis.z * d}, moments, to);
        }
        if (!ok || !Carry(i, things, moments, body, feet, before, to, out.feet))
        {
            m_speed = 0.0f; // against a wall, a tread, an edge; or the body's back to one on a pull
            out.feet = feet;
            return out;
        }
        out.opened = things.MoveTo(i, to, moments, traces);
        out.moved = true;
        if (!things.Open(i) && things.NearGoal(i) && Far(things, i) < farBefore)
        {
            m_settling = true; // on the way in, near enough: it is let into its place
            m_speed = 0.0f;
        }
        return out;
    }

  private:
    int m_thing = -1;
    Vec3 m_axis{};
    float m_speed = 0.0f;
    bool m_settling = false;

    /// UNITS: metres from the thing to its goal, on the ground.
    static float Far(const Things& things, std::size_t i)
    {
        const Vec3 o = things.Offset(i);
        const Vec3 g = things.Goal(i);
        return std::sqrt((o.x - g.x) * (o.x - g.x) + (o.z - g.z) * (o.z - g.z));
    }

    /// The body's feet after the thing has gone from offset `from` to `to`: moved with it, on the floor there. False when the body does
    /// not fit there.
    static bool Carry(std::size_t i, Things& things, Moments& moments, const Body& body, const Vec3& feet, const Vec3& from, const Vec3& to,
                      Vec3& feetTo)
    {
        feetTo = {feet.x + to.x - from.x, feet.y, feet.z + to.z - from.z};
        things.ApplyTo(moments, static_cast<int>(i)); // on a push the body walks into where the thing stood
        const bool fits = FloorUnder(moments, feetTo, feetTo.y) && Fits(moments, body, feetTo);
        things.ApplyTo(moments);
        return fits;
    }

    /// A frame of sliding onto the goal at kPushSpeed, tried as any slide (so a goal the plan put in a wall is found by the tests), the body
    /// carried; open when it is there (Things::MoveTo puts it exactly on its goal). A refusal stops it short, still shut.
    Out Settle(float dt, std::size_t i, Things& things, Moments& moments, Traces& traces, const Body& body, const Vec3& feet)
    {
        Out out;
        out.feet = feet;
        const Vec3 o = things.Offset(i);
        const Vec3 g = things.Goal(i);
        const float left = Far(things, i);
        const float step = kPushSpeed * dt;
        const float k = left <= step ? 1.0f : step / left;
        Vec3 to{};
        if (!things.Slide(i, {(g.x - o.x) * k, 0.0f, (g.z - o.z) * k}, moments, to) || !Carry(i, things, moments, body, feet, o, to, out.feet))
        {
            m_settling = false;
            out.feet = feet;
            return out;
        }
        out.opened = things.MoveTo(i, to, moments, traces);
        out.moved = true;
        m_settling = !things.Open(i);
        return out;
    }

    /// The floor of A under `feet` within half a metre up or down; `y` its height.
    static bool FloorUnder(const Moments& moments, const Vec3& feet, float& y)
    {
        return moments.FloorAt(feet.x, feet.z, feet.y + 0.5f, feet.y - 0.5f, 0, y);
    }

    /// The body's balls, kStepUp over `feet` (what the walking body steps onto is no wall to it), are clear of A (the floor under it the caller
    /// has found: FloorUnder).
    static bool Fits(const Moments& moments, const Body& body, const Vec3& feet)
    {
        for (int k = 0; k < body.count; ++k)
        {
            Vec3 c{feet.x + body.balls[k].x, feet.y + kStepUp + body.balls[k].y, feet.z + body.balls[k].z};
            if (moments.PushOut(c, body.radius - 0.03f, 0) > kNudge)
            {
                return false;
            }
        }
        return true;
    }
};
} // namespace dl::town
