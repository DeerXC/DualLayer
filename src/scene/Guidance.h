// Guidance.h - the help of the game: the lantern as compass (docs/DESIGN.md 10.3).
// Goal:      the nearest mark that has not been read (a Read thing of scene/Things.h that exists and is unread), of the
//            question the player was last reading when there is one left of it, else of any question. It stays the goal
//            until it is read. A place to read, never an act, a person or a thing to give: the help points at a clue.
// Flame:     the embers of the lantern stand upright and calm while the player is going somewhere. After idleSeconds
//            (30 s) without progress they drift toward the goal by leanDegrees, with some sparks; after
//            ghostAfterSeconds (90 s) further (leanIdleDegrees) and restless. Progress puts them out again. They stand
//            upright when the body is at the goal and when there is no goal. A compass, not an answer: it points at the
//            place, never at what to do there.
// Progress:  a new goal, a cell of kCell metres that the body has not stood in since the goal changed, or a new
//            closest approach to the goal by kProgressMetres. A body that walks somewhere new is never helped; one that
//            goes round and round is.
// H:         the player asks for more, in steps that the player escalates by pressing and by time without progress,
//            never by distance to an answer. First press: the lantern is raised and a warm beam sweeps over the place
//            for sweepSeconds. Second press during the sweep, and only after ghostAfterSeconds without progress (so the
//            player has tried first): a faint frame round the mark, joined to the lantern by a thin line, for
//            ghostSeconds. A press while it shows (and before the second step is allowed) puts it away.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_guidance.cpp).
// UNITS: metres, seconds, degrees in the settings, radians inside. Space: left-handed, +Y up.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/Flame.h"
#include "scene/SceneData.h"
#include "scene/Things.h"
#include "scene/Town.h"

#include <cmath>
#include <cstddef>
#include <unordered_set>

namespace dl::town
{
struct GuidanceSettings
{
    bool enabled = true;
    float leanDegrees = 18.0f;       ///< UNITS: degrees the embers lean toward the goal once they show (idleSeconds)
    float leanIdleDegrees = 40.0f;   ///< UNITS: degrees after ghostAfterSeconds without progress
    float idleSeconds = 30.0f;       ///< UNITS: seconds without progress before the embers show the way
    float sweepSeconds = 6.0f;       ///< UNITS: seconds the lantern stays raised after H
    float ghostAfterSeconds = 90.0f; ///< UNITS: seconds without progress before the second press of H shows the thing
    float ghostSeconds = 12.0f;      ///< UNITS: seconds the thing stays shown
};

class Guidance
{
  public:
    enum class Tier
    {
        None,  ///< only the flame
        Sweep, ///< the lantern raised, a beam over the place
        Ghost, ///< a frame round the mark, joined to the lantern
    };

    static constexpr float kCell = 6.0f; ///< UNITS: metres: the side of a cell of ground (progress = a new cell)
    static constexpr float kProgressMetres = 4.0f; ///< UNITS: metres: a new closest approach counts from this much
    static constexpr float kArrived = 2.0f;        ///< UNITS: metres from the goal at which the flame stands upright
    static constexpr int kBeamObjects = 8;
    static constexpr int kGhostObjects = 22;
    static constexpr int kDrawObjects = kGhostObjects + 2; ///< objects that AddDraw adds at most

    /// `town` must outlive this. Values that make no sense are pulled into a range that works.
    void Init(const TownData& town, const GuidanceSettings& settings)
    {
        m_town = &town;
        SetSettings(settings);
        m_goal = -1;
        m_tier = Tier::None;
        m_timer = 0.0f;
        m_raise = 0.0f;
        m_lean = 0.0f;
        m_sparks = 0.0f;
        m_idle = 0.0f;
        m_visited.clear();
        m_best = 1.0e9f;
    }

    /// New settings (F5); what has happened so far is kept.
    void SetSettings(const GuidanceSettings& settings)
    {
        m_settings = settings;
        m_settings.leanDegrees = Clamp(settings.leanDegrees, 0.0f, 60.0f);
        m_settings.leanIdleDegrees = Clamp(settings.leanIdleDegrees, m_settings.leanDegrees, 75.0f);
        m_settings.idleSeconds = Clamp(settings.idleSeconds, 5.0f, 600.0f);
        m_settings.sweepSeconds = Clamp(settings.sweepSeconds, 1.0f, 60.0f);
        m_settings.ghostAfterSeconds = Clamp(settings.ghostAfterSeconds, m_settings.idleSeconds, 900.0f);
        m_settings.ghostSeconds = Clamp(settings.ghostSeconds, 1.0f, 120.0f);
    }

    /// H.
    void Press()
    {
        if (m_town == nullptr || !m_settings.enabled || m_goal < 0)
        {
            return;
        }
        switch (m_tier)
        {
        case Tier::None:
            m_tier = Tier::Sweep;
            m_timer = m_settings.sweepSeconds;
            break;
        case Tier::Sweep:
            if (m_idle >= m_settings.ghostAfterSeconds)
            {
                m_tier = Tier::Ghost;
                m_timer = m_settings.ghostSeconds;
            }
            else
            {
                m_tier = Tier::None; // put away: the player has not been stuck long enough to be shown the thing
                m_timer = 0.0f;
            }
            break;
        case Tier::Ghost:
            m_tier = Tier::None;
            m_timer = 0.0f;
            break;
        }
    }

    /// Once per frame. `walking`: the body walks and is not sinking (time stands still otherwise).
    void Update(float dt, const Vec3& feet, const Things& things, bool walking)
    {
        if (m_town == nullptr || !m_settings.enabled)
        {
            m_goal = -1;
            m_tier = Tier::None;
            return;
        }
        if (m_goal < 0 || things.IsRead(static_cast<std::size_t>(m_goal)) || !things.Exists(static_cast<std::size_t>(m_goal)))
        {
            m_goal = PickGoal(things, feet);
        }
        if (m_goal != m_lastGoal)
        {
            m_lastGoal = m_goal; // a mark was read, or one came to be: what was shown is over, the progress starts again
            m_tier = Tier::None;
            m_timer = 0.0f;
            m_idle = 0.0f;
            m_visited.clear();
            Vec3 at;
            m_best = Target(at) ? Distance(feet, at) : 1.0e9f;
        }
        if (!walking || !(dt > 0.0f) || !std::isfinite(dt))
        {
            return;
        }
        if (m_goal >= 0)
        {
            bool progress = m_visited.insert(CellOf(feet)).second;
            const float d = Distance(feet, m_town->things[static_cast<std::size_t>(m_goal)].handle);
            if (d < m_best - kProgressMetres)
            {
                m_best = d;
                progress = true;
            }
            m_idle = progress ? 0.0f : m_idle + dt;
            if (m_tier != Tier::None)
            {
                m_timer -= dt;
                if (m_timer <= 0.0f)
                {
                    m_tier = Tier::None;
                    m_timer = 0.0f;
                }
            }
        }
        const bool shown = m_goal >= 0 && m_idle >= m_settings.idleSeconds;
        const bool grown = m_goal >= 0 && m_idle >= m_settings.ghostAfterSeconds;
        const float leanTarget = shown ? Radians(grown ? m_settings.leanIdleDegrees : m_settings.leanDegrees) : 0.0f;
        const float ease = 1.0f - std::exp(-3.0f * dt);
        m_lean += (leanTarget - m_lean) * ease;
        m_sparks += ((grown ? 1.0f : (shown ? 0.5f : 0.0f)) - m_sparks) * ease;
        m_raise += ((m_tier != Tier::None ? 1.0f : 0.0f) - m_raise) * (1.0f - std::exp(-8.0f * dt));
    }

    /// The index in town.things of the mark that is the goal, or -1 (every mark read, or no guidance).
    int Goal() const
    {
        return m_goal;
    }

    /// Seconds without progress on the goal.
    float IdleSeconds() const
    {
        return m_idle;
    }

    Tier GetTier() const
    {
        return m_tier;
    }

    /// 0 .. 1: how high the lantern is held (the avatar raises its arm).
    float Raise() const
    {
        return m_raise;
    }

    /// The point the flame leans toward: the handle of the mark that is the goal; false when there is none.
    bool Target(Vec3& at) const
    {
        if (m_town == nullptr || m_goal < 0)
        {
            return false;
        }
        at = m_town->things[static_cast<std::size_t>(m_goal)].handle;
        return true;
    }

    /// The flame of a lantern at `from`: it leans toward the goal; upright when `from` is at it. Off when the guidance
    /// is off.
    Flame FlameFrom(const Vec3& from) const
    {
        Flame f;
        f.on = m_town != nullptr && m_settings.enabled;
        Vec3 at;
        if (!f.on || !Target(at))
        {
            return f;
        }
        const float dx = at.x - from.x;
        const float dz = at.z - from.z;
        const float d = std::sqrt(dx * dx + dz * dz);
        f.yaw = d > 1.0e-3f ? std::atan2(dx, dz) : 0.0f;
        const float away = Smooth(kArrived, kArrived + 2.0f, d);
        f.tilt = m_lean * away;
        f.sparks = m_sparks * away;
        return f;
    }

    /// The beam of the first step and the frame of the second, from the raised lantern at `hand`. Returns the new
    /// count; nothing when only the flame shows or the table has no room for kDrawObjects.
    int AddDraw(scene::SceneObject* out, int count, int capacity, float seconds, const Vec3& hand) const
    {
        Vec3 at;
        if (m_tier == Tier::None || m_goal < 0 || out == nullptr || count < 0 || capacity - count < kDrawObjects ||
            !Target(at))
        {
            return count;
        }
        if (m_tier == Tier::Sweep)
        {
            // a beam that turns toward the place: it swings wide and settles on the bearing of the goal
            const float elapsed = m_settings.sweepSeconds - m_timer;
            const float bearing = std::atan2(at.x - hand.x, at.z - hand.z);
            const float settle = 1.0f - Clamp(elapsed / (0.8f * m_settings.sweepSeconds), 0.0f, 1.0f);
            const float yaw = bearing + 0.75f * settle * std::sin(elapsed * 4.2f);
            const float sx = std::sin(yaw);
            const float sz = std::cos(yaw);
            for (int i = 0; i < kBeamObjects; ++i)
            {
                const float run =
                    1.2f + 1.9f * static_cast<float>(i) + 0.6f * std::sin(seconds * 3.0f + static_cast<float>(i));
                scene::SceneObject o{};
                o.shape = scene::ShapeKind::Cube;
                o.position[0] = hand.x + sx * run;
                o.position[1] = hand.y + 0.12f + 0.05f * static_cast<float>(i);
                o.position[2] = hand.z + sz * run;
                const float size = 0.14f + 0.035f * static_cast<float>(i);
                o.scale[0] = o.scale[1] = o.scale[2] = size;
                Warm(o, 1.4f - 0.1f * static_cast<float>(i));
                out[count++] = o;
            }
            return count;
        }
        // Ghost: a frame of thin edges round the thing, and a thin line of motes from the lantern to it
        const Vec3 c{at.x, at.y - 0.4f, at.z}; // the handle is a metre over the floor: the frame stands round the mark
        constexpr float h = 0.9f;
        constexpr float w = 0.05f;
        const auto edge = [&](float x, float y, float z, float sx, float sy, float sz)
        {
            scene::SceneObject o{};
            o.shape = scene::ShapeKind::Cube;
            o.position[0] = c.x + x;
            o.position[1] = c.y + y;
            o.position[2] = c.z + z;
            o.scale[0] = sx;
            o.scale[1] = sy;
            o.scale[2] = sz;
            Warm(o, 0.7f);
            out[count++] = o;
        };
        for (const float a : {-h, h})
        {
            for (const float b : {-h, h})
            {
                edge(0.0f, a, b, 2.0f * h, w, w); // along x
                edge(a, 0.0f, b, w, 2.0f * h, w); // along y
                edge(a, b, 0.0f, w, w, 2.0f * h); // along z
            }
        }
        for (int i = 1; i <= 10; ++i)
        {
            const float f = static_cast<float>(i) / 11.0f;
            scene::SceneObject o{};
            o.shape = scene::ShapeKind::Cube;
            o.position[0] = hand.x + (c.x - hand.x) * f;
            o.position[1] = hand.y + (c.y - hand.y) * f;
            o.position[2] = hand.z + (c.z - hand.z) * f;
            o.scale[0] = o.scale[1] = o.scale[2] = 0.07f;
            Warm(o, 0.9f);
            out[count++] = o;
        }
        return count;
    }

  private:
    const TownData* m_town = nullptr;
    GuidanceSettings m_settings;
    int m_goal = -1;
    int m_lastGoal = -1; ///< the goal of the last frame: a change starts the progress again
    Tier m_tier = Tier::None;
    float m_timer = 0.0f; ///< seconds the sweep or the frame has left
    float m_raise = 0.0f;
    float m_lean = 0.0f;   ///< radians, eased
    float m_sparks = 0.0f; ///< 0 .. 1, eased
    float m_idle = 0.0f;   ///< seconds without progress
    float m_best = 1.0e9f; ///< the closest the body has been to the goal
    std::unordered_set<long long> m_visited;

    static float Clamp(float v, float lo, float hi)
    {
        return !(v >= lo) ? lo : (v > hi ? hi : v);
    }

    static float Radians(float degrees)
    {
        return degrees * 0.017453292f;
    }

    static float Smooth(float e0, float e1, float v)
    {
        const float t = Clamp((v - e0) / (e1 - e0), 0.0f, 1.0f);
        return t * t * (3.0f - 2.0f * t);
    }

    static float Distance(const Vec3& a, const Vec3& b)
    {
        const float dx = a.x - b.x;
        const float dy = a.y - b.y;
        const float dz = a.z - b.z;
        return std::sqrt(dx * dx + dy * dy + dz * dz);
    }

    static long long CellOf(const Vec3& p)
    {
        const auto i = static_cast<long long>(std::floor(p.x / kCell));
        const auto j = static_cast<long long>(std::floor(p.z / kCell));
        return i * 100003LL + j;
    }

    static void Warm(scene::SceneObject& o, float glow)
    {
        o.colorSrgb[0] = 1.0f;
        o.colorSrgb[1] = 0.82f;
        o.colorSrgb[2] = 0.48f;
        o.shineStrength = 0.0f;
        o.shininess = 1.0f;
        o.glow = glow;
        o.layerMask = scene::kLayerBoth;
    }

    /// The nearest mark that exists and has not been read, of the page read last when one is left of it, else of any page; -1 when
    /// there is none.
    int PickGoal(const Things& things, const Vec3& feet) const
    {
        int best = -1;
        float bestD = 0.0f;
        bool bestOnPage = false;
        for (std::size_t i = 0; i < m_town->things.size(); ++i)
        {
            const ThingDef& t = m_town->things[i];
            if (t.verb != Verb::Read || things.IsRead(i) || !things.Exists(i))
            {
                continue;
            }
            const bool onPage = !things.LastRead().empty() && t.item == things.LastRead();
            const float d = Distance(feet, t.handle);
            if (best < 0 || (onPage && !bestOnPage) || (onPage == bestOnPage && d < bestD))
            {
                best = static_cast<int>(i);
                bestD = d;
                bestOnPage = onPage;
            }
        }
        return best;
    }
};
} // namespace dl::town
