// Shove.h - the hands on a thing to push (docs/DESIGN.md 3.6): E at it, in A, grips the face of its first box nearest the
// body; then forward pushes it and back pulls it, one cell of its grid a step (Things.h kPushCell), the body going with it;
// E again, a jump or a switch of the moment lets go. The way of the block puzzles of the action adventure games: the body
// stands square to the face, the stick only says push or pull, a step is a short slide that is never stopped halfway.
// Why a grid and a pull: a pushed thing could be put into a corner it cannot leave, and the puzzle would be lost; a pull out
// of the corner gets it back, and a grid makes every place it can stand a place the plan can name (its goal).
// Steps:     a step is tried (Things::CanStep: the thing's yard, the floor under it, nothing of A in its way) and the body's
//            place after it (its balls clear of A and a floor under them, the thing not counted: on a push the body walks
//            into where it was); then for kStepSeconds the thing is drawn sliding and the body carried (it does not walk:
//            nothing stops it halfway), and at the end the thing stands there (Things::StepTo: on its goal it is open).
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
    static constexpr float kStepSeconds = 0.4f; ///< UNITS: seconds a step of one cell takes
    static constexpr float kGap = 0.05f;        ///< UNITS: metres between the body's balls and the face it grips
    static constexpr float kNudge = 0.08f;      ///< UNITS: metres a ball may be pushed out where the body is carried: a post or a crate's corner nudges it, as walking would
    static constexpr float kStepUp = 0.3f;      ///< UNITS: metres the balls are tried over the feet: the body steps over a kerb or a tread, as it walks

    /// What a frame of holding did.
    struct Out
    {
        Vec3 feet{};          ///< where the body stands now
        bool stepped = false; ///< a step ended: the thing stands in a new place (the solids changed)
        bool opened = false;  ///< ... and that place is its goal (Things::Text has its line)
    };

    bool Holding() const
    {
        return m_thing >= 0;
    }
    bool Stepping() const
    {
        return m_stepping;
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
        int su = 0;
        int sv = 0;
        float out = 0.0f;
        if (std::fabs(lu) / m.half.x >= std::fabs(lv) / m.half.z)
        {
            su = lu >= 0.0f ? 1 : -1;
            out = m.half.x;
        }
        else
        {
            sv = lv >= 0.0f ? 1 : -1;
            out = m.half.z;
        }
        const float wx = static_cast<float>(su) * c - static_cast<float>(sv) * s; // the face's outward normal in the world
        const float wz = static_cast<float>(su) * s + static_cast<float>(sv) * c;
        const float d = out + body.radius + kGap;
        Vec3 at{m.centre.x + wx * d, feet.y, m.centre.z + wz * d};
        if (!FloorUnder(moments, at, at.y) || !Fits(moments, body, at))
        {
            return false;
        }
        m_thing = thing;
        m_du = -su; // a push moves it away from the body
        m_dv = -sv;
        m_axis = {-wx, 0.0f, -wz};
        m_stepping = false;
        standAt = at;
        return true;
    }

    /// Lets go (between steps: a step being shown is finished first by the caller, which waits for Stepping to end).
    void Drop(Things& things)
    {
        if (m_thing >= 0)
        {
            things.SetShown(static_cast<std::size_t>(m_thing), {});
        }
        m_thing = -1;
        m_stepping = false;
    }

    /// A frame of holding: `wish` is the way the player steers (x and z, length up to 1). Along the axis into the thing it pushes,
    /// against it pulls, across it nothing; a step once begun is carried to its end.
    Out Update(float dt, const Vec3& wish, Things& things, Moments& moments, Traces& traces, const Body& body, const Vec3& feet)
    {
        Out out;
        out.feet = feet;
        if (m_thing < 0)
        {
            return out;
        }
        const std::size_t i = static_cast<std::size_t>(m_thing);
        if (!m_stepping)
        {
            const float along = wish.x * m_axis.x + wish.z * m_axis.z;
            if (std::fabs(along) < 0.5f)
            {
                return out;
            }
            const int sign = along > 0.0f ? 1 : -1;
            Vec3 to{};
            if (!things.CanStep(i, sign * m_du, sign * m_dv, moments, to))
            {
                return out; // against a wall, off its yard, over an edge: it does not move
            }
            const Vec3 from = things.Offset(i);
            Vec3 feetTo{feet.x + to.x - from.x, feet.y, feet.z + to.z - from.z};
            things.ApplyTo(moments, m_thing); // on a push the body walks into where the thing stood
            const bool fits = FloorUnder(moments, feetTo, feetTo.y) && Fits(moments, body, feetTo);
            things.ApplyTo(moments);
            if (!fits)
            {
                return out; // a pull with the body's back to a wall or an edge
            }
            m_from = from;
            m_to = to;
            m_feetFrom = feet;
            m_feetTo = feetTo;
            m_t = 0.0f;
            m_stepping = true;
        }
        m_t = std::fmin(1.0f, m_t + dt / kStepSeconds);
        const float k = m_t * m_t * (3.0f - 2.0f * m_t); // eased in and out: a heavy thing starts and stops slowly
        things.SetShown(i, {(m_to.x - m_from.x) * k, (m_to.y - m_from.y) * k, (m_to.z - m_from.z) * k});
        out.feet = {m_feetFrom.x + (m_feetTo.x - m_feetFrom.x) * k, m_feetFrom.y + (m_feetTo.y - m_feetFrom.y) * k,
                    m_feetFrom.z + (m_feetTo.z - m_feetFrom.z) * k};
        if (m_t >= 1.0f)
        {
            out.opened = things.StepTo(i, m_to, moments, traces);
            out.stepped = true;
            out.feet = m_feetTo;
            m_stepping = false;
        }
        return out;
    }

  private:
    int m_thing = -1;
    int m_du = 0; ///< a push in cells along the axes of the thing's first box
    int m_dv = 0;
    Vec3 m_axis{};
    bool m_stepping = false;
    float m_t = 0.0f;
    Vec3 m_from{};
    Vec3 m_to{};
    Vec3 m_feetFrom{};
    Vec3 m_feetTo{};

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
