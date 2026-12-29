// Moments.h - the solid of the town in its four prop states: one mesh of the island that all share (the base,
//            docs/DESIGN.md 12.1), and the extra solids of each state.
// State:     every question names the prop state it is asked in (scene/SceneData.h kStateEvening ..). In a number that is
//            no state nothing is solid.
// PushOut:   a ball is pushed out of the island and the extra solids of the state.
// Extra:     the solid props of the state (scene/TownBake.h BuildProps), and the things that change (scene/Things.h),
//            which add small solids to a state (SetExtra): their boxes as they are now. They are solid as the town's own
//            triangles are.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_player.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

#include "scene/Camera.h"  // Vec3
#include "scene/SceneData.h"
#include "scene/TriMath.h" // ClosestOnTriangle
#include "scene/TriMesh.h"

#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

namespace dl::town
{
class Moments
{
  public:
    Moments() = default;
    /// `island`: the solid of the town, the same in all states (null: none). It must outlive this.
    explicit Moments(const TriMesh* island) : m_island(island)
    {
    }
    /// The same with the solid props of each state (TownData::BuildProps). They must outlive this.
    Moments(const TriMesh* island, const std::array<TriMesh, scene::kStateCount>& props) : m_island(island)
    {
        for (int state = 0; state < scene::kStateCount; ++state)
        {
            m_props[static_cast<std::size_t>(state)] = &props[static_cast<std::size_t>(state)];
            SetExtra(state, {});
        }
    }

    /// The solids of the things in `state` as they are now (scene/Things.h ApplyTo), beside the props of the state. They
    /// must outlive this.
    void SetExtra(int state, const std::vector<const TriMesh*>& meshes)
    {
        if (!IsState(state))
        {
            return;
        }
        std::vector<const TriMesh*>& extra = m_extra[static_cast<std::size_t>(state)];
        extra = meshes;
        const TriMesh* props = m_props[static_cast<std::size_t>(state)];
        if (props != nullptr && props->TriangleCount() > 0)
        {
            extra.push_back(props); // WHY only when it has any: no extra keeps PushOut on its one-mesh path
        }
    }
    /// Moves the centre `c` of a ball of radius `r` out of what is solid in `state`. Returns how far it moved.
    float PushOut(Vec3& c, float r, int state) const
    {
        if (!IsState(state))
        {
            return 0.0f;
        }
        const std::vector<const TriMesh*>& extra = m_extra[static_cast<std::size_t>(state)];
        if (extra.empty())
        {
            return m_island != nullptr ? m_island->PushOut(c, r) : 0.0f;
        }
        // the town and the things one after the other, twice: a ball in a corner between them is out of both
        const Vec3 start = c;
        for (int round = 0; round < 2; ++round)
        {
            const Vec3 before = c;
            if (m_island != nullptr)
            {
                m_island->PushOut(c, r);
            }
            for (const TriMesh* m : extra)
            {
                m->PushOut(c, r);
            }
            if (c.x == before.x && c.y == before.y && c.z == before.z)
            {
                break; // WHY: nothing touched the ball; a second round would ask the same meshes the same question
            }
        }
        const Vec3 moved = tri::Sub(c, start);
        return std::sqrt(tri::Dot(moved, moved));
    }

    /// The part of the push on a ball that comes from contacts that are not ground: for every triangle of the state
    /// that the ball overlaps, whose push points up by less than `groundFacing` of its length (a wall, or a slope too
    /// steep to stand on) or that is a tiled roof, the push of that contact on the ground plane is added to
    /// (wx, wz). Each contact is asked on its own: the push of a floor that is touched in the same step must not be mixed in, or a wall that is pressed on
    /// while the body rests on a floor would be taken for ground (the sum of a push up and a push back points up when
    /// the floor is the deeper one).
    /// A triangle that is itself ground is no wall to a ball over it, though the push off its edge points back: on a slope
    /// of many triangles a ball a little deep in one touches the edge of the next, and took it for a riser. The run up a
    /// stair stopped dead at such a seam every two metres. A real riser has a face of its own, which pushes.
    void WallPush(const Vec3& c, float r, int state, float groundFacing, float& wx, float& wz) const
    {
        if (!IsState(state))
        {
            return;
        }
        const float limit = r * r; // a triangle farther than this from the ball pushes nothing
        const auto look = [&](const TriMesh* mesh)
        {
            if (mesh == nullptr)
            {
                return;
            }
            mesh->ForEachNearBall(c, r, limit,
                              [&](const Vec3& a, const Vec3& b, const Vec3& t, bool slides)
                              {
                                  const Vec3 q = tri::ClosestOnTriangle(c, a, b, t);
                                  const Vec3 d = tri::Sub(c, q);
                                  const float d2 = tri::Dot(d, d);
                                  if (!(d2 < r * r) || !(d2 > 1.0e-12f))
                                  {
                                      return;
                                  }
                                  const float dist = std::sqrt(d2);
                                  if (slides || (d.y < groundFacing * dist && !IsGroundUnder(c, a, b, t, groundFacing)))
                                  {
                                      wx += d.x / dist * (r - dist);
                                      wz += d.z / dist * (r - dist);
                                  }
                              });
        };
        look(m_island);
        for (const TriMesh* m : m_extra[static_cast<std::size_t>(state)])
        {
            look(m);
        }
    }

    /// True when a tiled roof carries the ball: it touches one from above, and no ground (a contact that is no roof and
    /// points up by at least `groundFacing`) holds it as well.
    bool OnTiles(const Vec3& c, float r, int state, float groundFacing) const
    {
        if (!IsState(state))
        {
            return false;
        }
        bool tiles = false;
        bool ground = false;
        const float limit = r * r;
        const auto look = [&](const TriMesh* mesh, bool forTiles)
        {
            if (mesh == nullptr)
            {
                return;
            }
            mesh->ForEachNearBall(c, r, limit,
                              [&](const Vec3& a, const Vec3& b, const Vec3& t, bool slides)
                              {
                                  if (slides != forTiles)
                                  {
                                      return;
                                  }
                                  const Vec3 d = tri::Sub(c, tri::ClosestOnTriangle(c, a, b, t));
                                  const float d2 = tri::Dot(d, d);
                                  const float up = slides ? 0.0f : groundFacing;
                                  if (d2 < limit && d.y > up * std::sqrt(d2))
                                  {
                                      (slides ? tiles : ground) = true;
                                  }
                              });
        };
        const std::vector<const TriMesh*>& extra = m_extra[static_cast<std::size_t>(state)];
        look(m_island, true);
        for (const TriMesh* m : extra)
        {
            look(m, true);
        }
        if (!tiles)
        {
            return false; // WHY first: away from the roofs, nearly always, this costs the tests of a few boxes only
        }
        look(m_island, false);
        for (const TriMesh* m : extra)
        {
            look(m, false);
        }
        return !ground;
    }

    /// True when the triangle faces up enough to be ground and the point is over its plane.
    static bool IsGroundUnder(const Vec3& c, const Vec3& a, const Vec3& b, const Vec3& t, float groundFacing)
    {
        Vec3 n = tri::Cross(tri::Sub(b, a), tri::Sub(t, a));
        const float up = n.y < 0.0f ? -1.0f : 1.0f;
        const float length = std::sqrt(tri::Dot(n, n));
        return up * n.y >= groundFacing * length && up * tri::Dot(n, tri::Sub(c, a)) > 0.0f;
    }

    /// True when a ball of radius `r` resting with its lowest point at `feet` has something under it that faces up (the
    /// floor it stands on), in `state`.
    bool Supports(const Vec3& feet, float r, int state) const
    {
        Vec3 c{feet.x, feet.y + r - 0.08f, feet.z};
        const Vec3 before = c;
        if (PushOut(c, r, state) <= 1.0e-4f)
        {
            return false;
        }
        const float dx = c.x - before.x;
        const float dy = c.y - before.y;
        const float dz = c.z - before.z;
        return dy > 0.6f * std::sqrt(dx * dx + dy * dy + dz * dz);
    }

    /// The highest floor visible and solid in the state, including changing things.
    bool FloorAt(float x, float z, float y1, float y0, int state, float& y) const
    {
        if (!IsState(state))
        {
            return false;
        }
        bool found = false;
        const auto scan = [&](const TriMesh* mesh)
        {
            float h = 0.0f;
            if (mesh != nullptr && mesh->HighestBelow(x, z, y1, y0, h) && (!found || h > y))
            {
                y = h;
                found = true;
            }
        };
        scan(m_island);
        for (const TriMesh* mesh : m_extra[static_cast<std::size_t>(state)])
        {
            scan(mesh);
        }
        return found;
    }

    /// The treads of the stairs, and the stones laid on a level floor (TownData::BuildFooting; null: none). They must outlive this.
    void SetFooting(const TriMesh* treads, const TriMesh* laid = nullptr)
    {
        m_footing = treads;
        m_laid = laid;
    }
    /// The tread at (x, z) between y1 and y0; false where there is no stair.
    bool TreadAt(float x, float z, float y1, float y0, float& y) const
    {
        return m_footing != nullptr && m_footing->HighestBelow(x, z, y1, y0, y);
    }
    /// The floor for a foot: the tread where there is one, else FloorAt. The ramp that the body walks comes up through
    /// the back of each tread by less than kOverTread and is not stood on; what lies higher (a stone on the stair) is.
    /// On the level a laid stone up to kLaidOver above the floor carries the foot. It is no tread: she walks it as the flat.
    bool FootFloorAt(float x, float z, float y1, float y0, int state, float& y) const
    {
        float tread = 0.0f;
        if (!TreadAt(x, z, y1, y0, tread))
        {
            if (!FloorAt(x, z, y1, y0, state, y))
            {
                return false;
            }
            float stone = 0.0f;
            if (m_laid != nullptr && m_laid->HighestBelow(x, z, y + kLaidOver, y, stone))
            {
                y = stone;
            }
            return true;
        }
        if (!FloorAt(x, z, y1, y0, state, y) || y < tread + kOverTread)
        {
            y = tread;
        }
        return true;
    }

  private:
    static constexpr float kOverTread = 0.12f; ///< UNITS: metres: more than half a riser
    static constexpr float kLaidOver = 0.05f;  ///< UNITS: metres: the highest paving over its floor, and room
    static bool IsState(int state)
    {
        return state >= 0 && state < scene::kStateCount;
    }

    const TriMesh* m_island = nullptr;
    const TriMesh* m_footing = nullptr;
    const TriMesh* m_laid = nullptr;
    std::array<const TriMesh*, scene::kStateCount> m_props{};            ///< [state]: its solid props
    std::array<std::vector<const TriMesh*>, scene::kStateCount> m_extra; ///< [state]: the solids of the things, and the props
};
} // namespace dl::town
