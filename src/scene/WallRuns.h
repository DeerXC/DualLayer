// WallRuns.h - how far along its wall each vertex of a dry-stone wall lies (docs/DESIGN.md 7.13): the place where shaders/masonry.hlsli lays the stones.
// Method:   the vertices of the masonry are a graph. A side of a triangle joins two of them, and so does a common upright: the same place in plan, on faces that turn less
//           than kWallTurn. From one vertex of each wall the length is handed on along those joins, a side adding its level length on the wall. So a course runs round a
//           bend without a break, and a corner begins anew, as a mason's does. A wall that closes on itself has one seam, where the two ways round meet.
//           Round a bend that leans, the upper side of a face is shorter than the lower one, so the lengths do not add up: two ways to one place differ by centimetres, and
//           the joints stepped there. So each vertex is then moved, some sweeps long, toward the mean of what its joins ask of it (Jacobi's way to the least squares): the
//           difference is spread over the faces as a stretch that is not seen.
// Rejected: the place read on the nearest of four level axes. A wall that bends past the middle between two axes changed its axis from one face to the next, and a wedge
//           of other stones stood in it.
// Tests:    tests/test_town.cpp (WallRuns)
#pragma once

#include "render/StaticBatch.h"
#include "scene/SceneData.h"

#include <cmath>
#include <cstdint>
#include <unordered_map>
#include <utility>
#include <vector>

namespace dl::town
{
inline constexpr float kWallTurn = 0.77f;      ///< the cosine of the greatest turn (40 degrees) that stones run round
inline constexpr float kWallUpright = 0.35f;   ///< the least level part of the normal of a face that shows stones
inline constexpr float kWallSeam = 0.5f;       ///< UNITS: metres: a join that is off by more is the seam of a wall that closes on itself, and stays
inline constexpr int kWallSweeps = 20;         ///< after 10 the corners that faces share are within 2 mm of one another (7 cm before)
inline constexpr float kWallStep = 0.6f;       ///< the part of the way to the mean that a sweep goes: below 1, as two neighbours move at once
inline constexpr float kWallHold = 20.0f;      ///< how much more a join of two vertices at one place counts than a side
inline constexpr float kUprightCell = 0.06f;   ///< UNITS: metres: two vertices this near in plan stand on one upright: two pieces of a wall that meet need share no corner

/// Writes the place along the wall, in metres, into params[1] of each vertex of the material kMatMasonry.
inline void GiveWallRuns(BatchMesh& mesh)
{
    struct Join
    {
        std::uint32_t to; ///< a place in `order`
        float length;
        float weight;
    };
    const auto stone = [&mesh](std::uint32_t i) { return mesh.vertices[i].params[0] == scene::kMatMasonry; };
    // the level direction along the wall at a vertex, its normal turned by a quarter; zero on a top
    struct Way
    {
        float x;
        float z;
    };
    const auto wayOf = [&mesh](std::uint32_t i)
    {
        const float* n = mesh.vertices[i].normal;
        const float level = std::sqrt(n[0] * n[0] + n[2] * n[2]);
        return level < kWallUpright ? Way{0.0f, 0.0f} : Way{-n[2] / level, n[0] / level};
    };
    std::vector<std::uint32_t> order;                               // the vertices of the walls, a part of the mesh: what follows is kept for them alone
    std::vector<std::uint32_t> placeOf(mesh.vertices.size(), 0);    // where in `order` a vertex stands
    for (std::uint32_t i = 0; i < mesh.vertices.size(); ++i)
    {
        if (stone(i))
        {
            placeOf[i] = static_cast<std::uint32_t>(order.size());
            order.push_back(i);
        }
    }
    std::vector<std::vector<Join>> joins(order.size());
    const auto join = [&](std::uint32_t a, std::uint32_t b)
    {
        const Way p = wayOf(a);
        const Way q = wayOf(b);
        const float* from = mesh.vertices[a].position;
        const float* to = mesh.vertices[b].position;
        const float length = 0.5f * ((p.x + q.x) * (to[0] - from[0]) + (p.z + q.z) * (to[2] - from[2]));
        const bool onePlace = std::hypot(to[0] - from[0], to[1] - from[1], to[2] - from[2]) < kUprightCell;
        const float weight = onePlace ? kWallHold : 1.0f;
        joins[placeOf[a]].push_back({placeOf[b], length, weight});
        joins[placeOf[b]].push_back({placeOf[a], -length, weight});
    };
    for (std::size_t k = 0; k + 2 < mesh.indices.size(); k += 3)
    {
        const std::uint32_t* t = &mesh.indices[k];
        if (stone(t[0]))
        {
            join(t[0], t[1]);
            join(t[1], t[2]);
        }
    }
    std::unordered_map<std::uint64_t, std::vector<std::uint32_t>> uprights;
    for (const std::uint32_t i : order)
    {
        const Way way = wayOf(i);
        if (way.x == 0.0f && way.z == 0.0f)
        {
            continue;
        }
        const float* p = mesh.vertices[i].position;
        const auto cell = [&p](int axis, int beside)
        { return static_cast<std::uint64_t>(static_cast<std::uint32_t>(static_cast<std::int32_t>(std::floor(p[axis] / kUprightCell)) + beside)); };
        for (int k = 0; k < 9; ++k)
        {
            const auto found = uprights.find((cell(0, k / 3 - 1) << 32) | cell(2, k % 3 - 1));
            if (found == uprights.end())
            {
                continue;
            }
            for (const std::uint32_t other : found->second)
            {
                const Way there = wayOf(other);
                const float* q = mesh.vertices[other].position;
                if (std::hypot(q[0] - p[0], q[2] - p[2]) < kUprightCell && way.x * there.x + way.z * there.z > kWallTurn)
                {
                    join(i, other);
                }
            }
        }
        uprights[(cell(0, 0) << 32) | cell(2, 0)].push_back(i);
    }
    std::vector<float> run(order.size(), 0.0f);
    std::vector<bool> reached(order.size(), false);
    std::vector<std::uint32_t> next;
    for (std::uint32_t start = 0; start < order.size(); ++start)
    {
        if (reached[start])
        {
            continue;
        }
        const Way way = wayOf(order[start]);
        const float* p = mesh.vertices[order[start]].position;
        run[start] = way.x * p[0] + way.z * p[2]; // pieces of one straight wall that do not touch go on in step
        reached[start] = true;
        next.assign(1, start);
        for (std::size_t k = 0; k < next.size(); ++k)
        {
            const std::uint32_t at = next[k];
            for (const Join& j : joins[at])
            {
                if (!reached[j.to])
                {
                    run[j.to] = run[at] + j.length;
                    reached[j.to] = true;
                    next.push_back(j.to);
                }
            }
        }
    }
    std::vector<float> before;
    for (int sweep = 0; sweep < kWallSweeps; ++sweep)
    {
        before = run;
        for (std::size_t i = 0; i < run.size(); ++i)
        {
            float pull = 0.0f;
            float weight = 0.0f;
            for (const Join& j : joins[i])
            {
                const float off = before[j.to] - j.length - before[i];
                if (std::fabs(off) < kWallSeam)
                {
                    pull += j.weight * off;
                    weight += j.weight;
                }
            }
            run[i] += weight > 0.0f ? kWallStep * pull / weight : 0.0f;
        }
    }
    for (std::size_t i = 0; i < order.size(); ++i)
    {
        mesh.vertices[order[i]].params[1] = run[i];
    }
}
} // namespace dl::town
