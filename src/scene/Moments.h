// Moments.h - the solid of the town in both moments: one mesh of the island that both share (the base of the prop
//            states, docs/DESIGN.md 12.1), and the extra solids of each moment.
// PushOut:   a ball is pushed out of the island and the extra solids of its moment.
// Extra:     the solid props of the moment's prop state (scene/TownBake.h BuildMesh), and the things that change
//            (scene/Things.h), which add small solids to a moment (SetExtra): the boxes of their state now. They are
//            solid as the town's own triangles are.
// Grips:     the marked ledges of the town (version 14, docs/DESIGN.md 3.7): a line along the top of a ledge, in one
//            moment or both. GripAt says whether a point lies on one.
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
/// A marked ledge (docs/DESIGN.md 3.7): the line from a to b along its top edge (a.y == b.y, the top).
struct Grip
{
    Vec3 a{};
    Vec3 b{};
    std::uint8_t states = 0; ///< the prop states it is in (scene/SceneData.h)
};

class Moments
{
  public:
    Moments() = default;
    /// `island`: the solid of the town, the same in both moments (null: none); `props`: the solid props of the prop
    /// state of each layer (null: none). They must outlive this.
    explicit Moments(const TriMesh* island, std::array<const TriMesh*, 2> props = {}) : m_island(island), m_props(props)
    {
        SetExtra(0, {});
        SetExtra(1, {});
    }

    /// The solids of the things in `layer` as they are now (scene/Things.h ApplyTo), beside the props of its state.
    /// They must outlive this.
    void SetExtra(int layer, const std::vector<const TriMesh*>& meshes)
    {
        if (layer != 0 && layer != 1)
        {
            return;
        }
        std::vector<const TriMesh*>& extra = m_extra[static_cast<std::size_t>(layer)];
        extra = meshes;
        const TriMesh* props = m_props[static_cast<std::size_t>(layer)];
        if (props != nullptr && props->TriangleCount() > 0)
        {
            extra.push_back(props); // WHY only when it has any: no extra keeps PushOut on its one-mesh path
        }
    }
    /// The grips of the town (TownData::grips). They must outlive this.
    void SetGrips(const std::vector<Grip>* grips)
    {
        m_grips = grips;
    }
    /// True when a grip of `layer` passes within `reach` of (x, z) in plan, with its top within `level` of y; `nearest`
    /// (when given) gets the point of that grip nearest to (x, z), at its top.
    bool GripAt(float x, float y, float z, int layer, float reach, float level = 0.1f, Vec3* nearest = nullptr) const
    {
        if (m_grips == nullptr || (layer != 0 && layer != 1))
        {
            return false;
        }
        for (const Grip& g : *m_grips)
        {
            if (std::fabs(g.a.y - y) > level)
            {
                continue;
            }
            const float ex = g.b.x - g.a.x;
            const float ez = g.b.z - g.a.z;
            const float len2 = ex * ex + ez * ez;
            float t = len2 > 1.0e-8f ? ((x - g.a.x) * ex + (z - g.a.z) * ez) / len2 : 0.0f;
            t = t < 0.0f ? 0.0f : (t > 1.0f ? 1.0f : t);
            const float dx = x - (g.a.x + ex * t);
            const float dz = z - (g.a.z + ez * t);
            if (dx * dx + dz * dz > reach * reach)
            {
                continue;
            }
            if ((g.states & scene::LayerBit(layer)) != 0u)
            {
                if (nearest != nullptr)
                {
                    *nearest = {g.a.x + ex * t, g.a.y, g.a.z + ez * t};
                }
                return true;
            }
        }
        return false;
    }
    /// Moves the centre `c` of a ball of radius `r` out of what is solid in `layer`. Returns how far it moved.
    float PushOut(Vec3& c, float r, int layer) const
    {
        if (layer != 0 && layer != 1)
        {
            return 0.0f;
        }
        const std::vector<const TriMesh*>& extra = m_extra[static_cast<std::size_t>(layer)];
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

    /// The part of the push on a ball that comes from contacts that are not ground: for every triangle of this moment
    /// that the ball overlaps, whose push points up by less than `groundFacing` of its length (a wall, or a slope too
    /// steep to stand on), the push of that contact on the ground plane is added to (wx, wz). Each contact is asked on
    /// its own: the push of a floor that is touched in the same step must not be mixed in, or a wall that is pressed on
    /// while the body rests on a floor would be taken for ground (the sum of a push up and a push back points up when
    /// the floor is the deeper one).
    void WallPush(const Vec3& c, float r, int layer, float groundFacing, float& wx, float& wz) const
    {
        if (layer != 0 && layer != 1)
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
                              [&](const Vec3& a, const Vec3& b, const Vec3& t)
                              {
                                  const Vec3 q = tri::ClosestOnTriangle(c, a, b, t);
                                  const Vec3 d = tri::Sub(c, q);
                                  const float d2 = tri::Dot(d, d);
                                  if (!(d2 < r * r) || !(d2 > 1.0e-12f))
                                  {
                                      return;
                                  }
                                  const float dist = std::sqrt(d2);
                                  if (d.y < groundFacing * dist)
                                  {
                                      wx += d.x / dist * (r - dist);
                                      wz += d.z / dist * (r - dist);
                                  }
                              });
        };
        look(m_island);
        for (const TriMesh* m : m_extra[static_cast<std::size_t>(layer)])
        {
            look(m);
        }
    }

    /// True when a ball of radius `r` resting with its lowest point at `feet` has something under it that faces up (the
    /// floor it stands on), in `layer`.
    bool Supports(const Vec3& feet, float r, int layer) const
    {
        Vec3 c{feet.x, feet.y + r - 0.08f, feet.z};
        const Vec3 before = c;
        if (PushOut(c, r, layer) <= 1.0e-4f)
        {
            return false;
        }
        const float dx = c.x - before.x;
        const float dy = c.y - before.y;
        const float dz = c.z - before.z;
        return dy > 0.6f * std::sqrt(dx * dx + dy * dy + dz * dz);
    }

    /// The highest floor visible and solid in this moment, including changing things.
    bool FloorAt(float x, float z, float y1, float y0, int layer, float& y) const
    {
        if (layer != 0 && layer != 1)
        {
            return false; // a moment that does not exist has no floor (it indexed past the end before)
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
        for (const TriMesh* mesh : m_extra[static_cast<std::size_t>(layer)])
        {
            scan(mesh);
        }
        return found;
    }

  private:
    const TriMesh* m_island = nullptr;
    std::array<const TriMesh*, 2> m_props{};            ///< [layer]: the solid props of its prop state
    std::array<std::vector<const TriMesh*>, 2> m_extra; ///< [layer]: the solids of the things, and the props
    const std::vector<Grip>* m_grips = nullptr;
};
} // namespace dl::town
