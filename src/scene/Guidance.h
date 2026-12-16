// Guidance.h - help when stuck (docs/DESIGN.md 10.9): the place to read that the help points at, and how long the player
// has gone without progress toward it. Nothing is drawn here.
// Goal:      the nearest mark that has not been read (a Read thing of scene/Things.h that exists and is unread), of the
//            question the player was last reading when there is one left of it, else of any question. It stays the goal
//            until it is read. A place to read, never an act, a person or a thing to give: the help points at a clue.
// Progress:  a new goal, a cell of kCell metres that the body has not stood in since the goal changed, or a new
//            closest approach to the goal by kProgressMetres. A body that walks somewhere new is never helped; one that
//            goes round and round is.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_guidance.cpp).
// UNITS: metres, seconds. Space: left-handed, +Y up.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/Things.h"
#include "scene/Town.h"

#include <cmath>
#include <cstddef>
#include <unordered_set>

namespace dl::town
{
class Guidance
{
  public:
    static constexpr float kCell = 6.0f; ///< UNITS: metres: the side of a cell of ground (progress = a new cell)
    static constexpr float kProgressMetres = 4.0f; ///< UNITS: metres: a new closest approach counts from this much

    /// `town` must outlive this.
    void Init(const TownData& town)
    {
        m_town = &town;
        m_goal = -1;
        m_idle = 0.0f;
        m_visited.clear();
        m_best = 1.0e9f;
    }

    /// Once per frame. `walking`: the body walks and is not sinking (time stands still otherwise).
    void Update(float dt, const Vec3& feet, const Things& things, bool walking)
    {
        if (m_town == nullptr)
        {
            return;
        }
        if (m_goal < 0 || things.IsRead(static_cast<std::size_t>(m_goal)) ||
            !things.Exists(static_cast<std::size_t>(m_goal)))
        {
            m_goal = PickGoal(things, feet);
        }
        if (m_goal != m_lastGoal)
        {
            m_lastGoal = m_goal; // a mark was read, or one came to be: the progress starts again
            m_idle = 0.0f;
            m_visited.clear();
            m_best = m_goal >= 0 ? Distance(feet, m_town->things[static_cast<std::size_t>(m_goal)].handle) : 1.0e9f;
        }
        if (!walking || m_goal < 0 || !(dt > 0.0f) || !std::isfinite(dt))
        {
            return;
        }
        bool progress = m_visited.insert(CellOf(feet)).second;
        const float d = Distance(feet, m_town->things[static_cast<std::size_t>(m_goal)].handle);
        if (d < m_best - kProgressMetres)
        {
            m_best = d;
            progress = true;
        }
        m_idle = progress ? 0.0f : m_idle + dt;
    }

    /// The index in town.things of the mark that is the goal, or -1 (every mark read).
    int Goal() const
    {
        return m_goal;
    }

    /// Seconds without progress on the goal.
    float IdleSeconds() const
    {
        return m_idle;
    }

  private:
    const TownData* m_town = nullptr;
    int m_goal = -1;
    int m_lastGoal = -1;   ///< the goal of the last frame: a change starts the progress again
    float m_idle = 0.0f;   ///< seconds without progress
    float m_best = 1.0e9f; ///< the closest the body has been to the goal
    std::unordered_set<long long> m_visited;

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
