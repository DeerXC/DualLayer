// Shove.h - the hands on a thing to push (docs/DESIGN.md 3.6): E at it, before the storm, grips the face of its first box nearest the
// body; then the stick moves it any way on the ground, the body going with it, square to that face; E again
// lets go, and so does the return to the night. The grab and drag of the action adventure games: the body keeps its hold and its facing, the
// thing goes where the stick says, and the way it goes sets how fast: pushed ahead the quickest, sideways or pulled back slower
// (the body walks sideways or backward, leaning on it less). The thing never turns: its faces stay where its goal wants them.
// Weight:    the thing does not jump to the speed of a walk: it gathers speed (kAccel) up to the speed of its way (SpeedToward),
//            and stops at once when let go of the stick. A pull out of a corner always gets it back, so it is never stuck
//            where its goal is out of reach.
// A frame:   the slide of the frame is tried (Things::Slide: level floor under it, nothing solid in its way); when it is
//            refused, half of it, and so on, so that it comes up flush against a wall; then each of its parts along the thing's
//            own sides, so that a slide at a slant against a wall goes on along the wall. Then the body's place after it (its
//            balls clear of the walls and a floor under them, the thing not counted: on a push the body walks into where it was).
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
    static constexpr float kSettleSpeed = 1.0f; ///< UNITS: m/s onto its goal over the last kPushNear: as long as the view needs to go black (FramedShot::kBlink)
    static constexpr float kPushSpeed = 1.3f; ///< UNITS: m/s a heavy thing is pushed ahead at, once under way (a slow walk)
    static constexpr float kSideSpeed = 1.05f; ///< UNITS: m/s it is moved sideways at: the body steps across, leaning on it less
    static constexpr float kPullSpeed = 1.0f; ///< UNITS: m/s it is pulled at: walking backward
    static constexpr float kAccel = 3.5f;     ///< UNITS: m/s^2 it gathers speed at: about a third of a second to get under way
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
        return m_vel.x * m_axis.x + m_vel.z * m_axis.z;
    }

    /// UNITS: m/s. The speed of a thing moved the way `dir` (x and z, length 1) by a body facing `axis`: kPushSpeed straight ahead,
    /// kSideSpeed across, kPullSpeed straight back, and in between in proportion to the cosine.
    static float SpeedToward(const Vec3& dir, const Vec3& axis)
    {
        const float along = dir.x * axis.x + dir.z * axis.z;
        return along >= 0.0f ? kSideSpeed + (kPushSpeed - kSideSpeed) * along : kSideSpeed + (kPullSpeed - kSideSpeed) * -along;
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
        m_axis = {-wx, 0.0f, -wz}; // the way from the body into the thing: the way it faces while it holds
        m_vel = {};
        m_settling = false;
        standAt = at;
        return true;
    }

    /// Lets go (the caller waits while it is Settling).
    void Drop()
    {
        m_thing = -1;
        m_vel = {};
        m_settling = false;
    }

    /// A frame of holding: `wish` is the way the player steers (x and z, length up to 1); the thing goes that way.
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
        const float len = std::sqrt(wish.x * wish.x + wish.z * wish.z);
        if (len < 0.3f)
        {
            m_vel = {}; // let go of the stick: a heavy thing stops at once
            return out;
        }
        const Vec3 dir{wish.x / len, 0.0f, wish.z / len};
        const float speed = SpeedToward(dir, m_axis);
        if (m_vel.x * dir.x + m_vel.z * dir.z < 0.0f)
        {
            m_vel = {}; // turned back: it stops before it goes the other way
        }
        const float tx = dir.x * speed - m_vel.x; // toward the velocity the stick asks for, at most kAccel
        const float tz = dir.z * speed - m_vel.z;
        const float gap = std::sqrt(tx * tx + tz * tz);
        const float gain = std::fmin(1.0f, kAccel * dt / std::fmax(gap, 1.0e-6f));
        m_vel = {m_vel.x + tx * gain, 0.0f, m_vel.z + tz * gain};
        const Vec3 before = things.Offset(i);
        const float farBefore = Far(things, i);
        Vec3 to{};
        if (!TrySlide(i, things, moments, {m_vel.x * dt, 0.0f, m_vel.z * dt}, to) ||
            !Carry(i, things, moments, body, feet, before, to, out.feet))
        {
            m_vel = {}; // against a wall, a tread, an edge; or the body's back to one on a pull
            out.feet = feet;
            return out;
        }
        const float mx = to.x - before.x; // what it really moved: along a wall, only the part along it is kept
        const float mz = to.z - before.z;
        if (dt > 0.0f)
        {
            m_vel = {mx / dt, 0.0f, mz / dt};
        }
        out.opened = things.MoveTo(i, to, moments, traces);
        out.moved = true;
        if (!things.Open(i) && things.NearGoal(i) && Far(things, i) < farBefore)
        {
            m_settling = true; // on the way in, near enough: it is let into its place
            m_vel = {};
        }
        return out;
    }

  private:
    int m_thing = -1;
    Vec3 m_axis{};
    Vec3 m_vel{}; ///< UNITS: m/s on the ground
    bool m_settling = false;

    /// The slide `by` tried (Things::Slide), then halves of it, then each of its parts along the thing's own sides (the larger first): the
    /// first that fits gives `to`. False when none does.
    static bool TrySlide(std::size_t i, Things& things, Moments& moments, const Vec3& by, Vec3& to)
    {
        Vec3 d = by;
        for (int k = 0; k <= kHalvings; ++k, d = {d.x * 0.5f, 0.0f, d.z * 0.5f})
        {
            if (things.Slide(i, d, moments, to))
            {
                return true;
            }
        }
        const ThingBox m = things.Mover(i);
        const float c = std::cos(m.yaw);
        const float s = std::sin(m.yaw);
        const float u = by.x * c + by.z * s; // the slide on the thing's own sides
        const float v = -by.x * s + by.z * c;
        const Vec3 alongU{u * c, 0.0f, u * s};
        const Vec3 alongV{-v * s, 0.0f, v * c};
        const bool uFirst = std::fabs(u) >= std::fabs(v);
        for (const Vec3& part : {uFirst ? alongU : alongV, uFirst ? alongV : alongU})
        {
            Vec3 p = part;
            for (int k = 0; k <= kHalvings; ++k, p = {p.x * 0.5f, 0.0f, p.z * 0.5f})
            {
                if (std::fabs(p.x) + std::fabs(p.z) > 1.0e-5f && things.Slide(i, p, moments, to))
                {
                    return true;
                }
            }
        }
        return false;
    }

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

    /// A frame of sliding onto the goal at kSettleSpeed, tried as any slide (so a goal the plan put in a wall is found by the tests), the body
    /// carried; open when it is there (Things::MoveTo puts it exactly on its goal). A refusal stops it short, still shut.
    Out Settle(float dt, std::size_t i, Things& things, Moments& moments, Traces& traces, const Body& body, const Vec3& feet)
    {
        Out out;
        out.feet = feet;
        const Vec3 o = things.Offset(i);
        const Vec3 g = things.Goal(i);
        const float left = Far(things, i);
        const float step = kSettleSpeed * dt;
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

    /// The floor of the evening under `feet` within half a metre up or down; `y` its height.
    static bool FloorUnder(const Moments& moments, const Vec3& feet, float& y)
    {
        return moments.FloorAt(feet.x, feet.z, feet.y + 0.5f, feet.y - 0.5f, 0, y);
    }

    /// The body's balls, kStepUp over `feet` (what the walking body steps onto is no wall to it), are clear of the solids of the evening (the floor under it the caller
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
