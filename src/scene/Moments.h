// Moments.h - the solid of the town in both moments, with the circle of the lantern (docs/DESIGN.md 3.2;
// scene/Lantern.h).
// Circle:    a sphere in which B is A: what is solid there and what is seen is A.
// PushOut:   a ball is pushed out of a triangle of A when the point of the triangle nearest to it lies inside the
//            circle, and out of a triangle of B when that point lies outside it. So a floor of A ends at the edge of
//            the circle under the centre of the ball, as the picture ends there (shaders/models.hlsl LanternClip). In A
//            the circle changes nothing.
// Extra:     the things that change (scene/Things.h) and the big things (scene/Carry.h) add small solids to a moment
//            (SetExtra, each to its own group): the boxes of their state now. They follow the same rule as the town's
//            own triangles.
// Grips:     the marked ledges of the town (version 14, docs/DESIGN.md 3.7): a line along the top of a ledge, in one
//            moment or both. GripAt says whether a point lies on one; the same rule of the circle holds (in B a grip of
//            A counts inside the circle, a grip of B outside it).
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_lantern.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

#include "scene/Camera.h"  // Vec3
#include "scene/TriMath.h" // ClosestOnTriangle
#include "scene/TriMesh.h"

#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

namespace dl::town
{
struct Circle
{
    Vec3 centre{};
    float radius = 0.0f; ///< 0: no circle

    bool On() const
    {
        return radius > 0.0f;
    }
    bool Contains(const Vec3& p) const
    {
        const float dx = p.x - centre.x;
        const float dy = p.y - centre.y;
        const float dz = p.z - centre.z;
        return On() && dx * dx + dy * dy + dz * dz <= radius * radius;
    }
};

/// The solid of the town in both moments, with the circle of the lantern.
/// A marked ledge (docs/DESIGN.md 3.7): the line from a to b along its top edge (a.y == b.y, the top).
struct Grip
{
    Vec3 a{};
    Vec3 b{};
    std::uint8_t worlds = 0; ///< bit 0: in A, bit 1: in B
};

class Moments
{
  public:
    Moments() = default;
    Moments(const TriMesh* a, const TriMesh* b) : m_mesh{a, b}
    {
    }

    void SetCircle(const Circle& c)
    {
        m_circle = c;
    }
    const Circle& GetCircle() const
    {
        return m_circle;
    }
    /// The solids of the things in `layer` as they are now (scene/Things.h ApplyTo). They must outlive this.
    /// The extra solids of `layer` from one source: group 0 the things that change (scene/Things.h), group 1 the big
    /// things (scene/Carry.h). A source sets only its own group, so neither takes away the other's.
    void SetExtra(int layer, const std::vector<const TriMesh*>& meshes, int group = 0)
    {
        if ((layer != 0 && layer != 1) || (group != 0 && group != 1))
        {
            return;
        }
        const std::size_t l = static_cast<std::size_t>(layer);
        m_group[static_cast<std::size_t>(group)][l] = meshes;
        m_extra[l] = m_group[0][l];
        m_extra[l].insert(m_extra[l].end(), m_group[1][l].begin(), m_group[1][l].end());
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
            const bool inA = (g.worlds & 1u) != 0;
            const bool inB = (g.worlds & 2u) != 0;
            if (layer == 0 ? inA : (m_circle.Contains({x, y, z}) ? inA : inB))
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
        const TriMesh* own = m_mesh[static_cast<std::size_t>(layer)];
        const std::vector<const TriMesh*>& extra = m_extra[static_cast<std::size_t>(layer)];
        if (layer == 0 || !m_circle.On())
        {
            if (extra.empty())
            {
                return own != nullptr ? own->PushOut(c, r) : 0.0f;
            }
            // the town and the things one after the other, twice: a ball in a corner between them is out of both
            const Vec3 start = c;
            for (int round = 0; round < 2; ++round)
            {
                const Vec3 before = c;
                if (own != nullptr)
                {
                    own->PushOut(c, r);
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
        // B with the circle: the triangles of A whose nearest point is inside it, those of B whose nearest point is
        // outside
        const Vec3 start = c;
        for (int round = 0; round < 4; ++round)
        {
            Vec3 best = c;
            float bestD2 = r * r;
            bool hit = false;
            const auto look = [&](const TriMesh* mesh, bool inside)
            {
                if (mesh == nullptr)
                {
                    return;
                }
                mesh->ForEachNearBall(c, r, bestD2,
                                  [&](const Vec3& a, const Vec3& b, const Vec3& t)
                                  {
                                      const Vec3 q = tri::ClosestOnTriangle(c, a, b, t);
                                      if (m_circle.Contains(q) != inside)
                                      {
                                          return;
                                      }
                                      const Vec3 d = tri::Sub(c, q);
                                      const float d2 = tri::Dot(d, d);
                                      if (d2 < bestD2)
                                      {
                                          bestD2 = d2;
                                          best = q;
                                          hit = true;
                                      }
                                  });
            };
            look(m_mesh[0], true);
            look(m_mesh[1], false);
            for (const TriMesh* m : m_extra[0])
            {
                look(m, true);
            }
            for (const TriMesh* m : m_extra[1])
            {
                look(m, false);
            }
            if (!hit)
            {
                break;
            }
            const float dist = std::sqrt(bestD2);
            if (dist > 1.0e-6f)
            {
                const Vec3 d = tri::Sub(c, best);
                c = {best.x + d.x * (r / dist), best.y + d.y * (r / dist), best.z + d.z * (r / dist)};
            }
            else
            {
                c = {best.x, best.y + r, best.z}; // exactly on a surface: out upward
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
        const bool circle = layer == 1 && m_circle.On(); // in the present with the circle of the lantern
        const float limit = r * r;                       // a triangle farther than this from the ball pushes nothing
        enum Filter
        {
            kAny,
            kInside,
            kOutside
        };
        const auto look = [&](const TriMesh* mesh, Filter filter)
        {
            if (mesh == nullptr)
            {
                return;
            }
            mesh->ForEachNearBall(c, r, limit,
                              [&](const Vec3& a, const Vec3& b, const Vec3& t)
                              {
                                  const Vec3 q = tri::ClosestOnTriangle(c, a, b, t);
                                  if (filter != kAny && m_circle.Contains(q) != (filter == kInside))
                                  {
                                      return;
                                  }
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
        if (!circle)
        {
            look(m_mesh[static_cast<std::size_t>(layer)], kAny);
            for (const TriMesh* m : m_extra[static_cast<std::size_t>(layer)])
            {
                look(m, kAny);
            }
            return;
        }
        // the triangles of A inside the circle, those of B outside it (the same rule as PushOut)
        look(m_mesh[0], kInside);
        look(m_mesh[1], kOutside);
        for (const TriMesh* m : m_extra[0])
        {
            look(m, kInside);
        }
        for (const TriMesh* m : m_extra[1])
        {
            look(m, kOutside);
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
        const auto scan = [&](const TriMesh* mesh, int source)
        {
            float top = y1;
            float h = 0.0f;
            while (mesh != nullptr && top >= y0 && mesh->HighestBelow(x, z, top, y0, h))
            {
                if (layer == 0 || !m_circle.On() || (source == 0) == m_circle.Contains({x, h, z}))
                {
                    if (!found || h > y)
                    {
                        y = h;
                        found = true;
                    }
                    break;
                }
                top = h - 0.001f;
            }
        };
        const auto scanLayer = [&](int source)
        {
            scan(m_mesh[static_cast<std::size_t>(source)], source);
            for (const TriMesh* mesh : m_extra[static_cast<std::size_t>(source)])
            {
                scan(mesh, source);
            }
        };
        scanLayer(layer);
        if (layer == 1 && m_circle.On())
        {
            scanLayer(0);
        }
        return found;
    }

    bool FloorOfA(float x, float z, float y1, float y0, float& y) const
    {
        return FloorAt(x, z, y1, y0, 0, y);
    }

  private:
    std::array<const TriMesh*, 2> m_mesh{nullptr, nullptr};
    std::array<std::vector<const TriMesh*>, 2> m_extra; ///< [layer]: every group together
    std::array<std::array<std::vector<const TriMesh*>, 2>, 2> m_group; ///< [group][layer]
    Circle m_circle;
    const std::vector<Grip>* m_grips = nullptr;
};
} // namespace dl::town
