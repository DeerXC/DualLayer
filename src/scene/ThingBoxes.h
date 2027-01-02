// ThingBoxes.h - the maths of one box of a thing (docs/DESIGN.md 3.3, scene/TownTypes.h ThingBox): moved, swung round its hinge, made into
//                 triangles, and asked whether the town has a floor under it and room for it.
// Who asks:       scene/Things.h, for the boxes of the things as they stand in each state.
// Turn:           a box turns like the model's rect: x' = x cos - z sin, z' = x sin + z cos.
// Plain maths, no Windows, no Direct3D: tested without a window (tests/test_things.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

#include "scene/Moments.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <cmath>
#include <vector>

namespace dl::town
{
/// Box `b` moved by `d`.
inline ThingBox Moved(const ThingBox& b, const Vec3& d)
{
    ThingBox m = b;
    m.centre = {b.centre.x + d.x, b.centre.y + d.y, b.centre.z + d.z};
    return m;
}

/// The leaf `share` (0 .. 1) of the way from its box `shut` to its box `open`. Two places of a stiff body on a floor and the turn
/// between them leave one point that did not move: the hinge. It lies on the middle line between the two centres, half their
/// distance times cot(turn / 2) off it, so the town file needs no hinge of its own.
inline ThingBox Swung(const ThingBox& shut, const ThingBox& open, float share)
{
    ThingBox b = open;
    const float turn = std::remainder(open.yaw - shut.yaw, 6.2831853f);
    const float dx = open.centre.x - shut.centre.x;
    const float dz = open.centre.z - shut.centre.z;
    if (std::fabs(turn) < 0.01f) // no turn, no hinge: it slides
    {
        b.centre = {shut.centre.x + share * dx, shut.centre.y + share * (open.centre.y - shut.centre.y), shut.centre.z + share * dz};
        return b;
    }
    const float off = 0.5f / std::tan(0.5f * turn);
    const float hingeX = shut.centre.x + 0.5f * dx - off * dz;
    const float hingeZ = shut.centre.z + 0.5f * dz + off * dx;
    const float c = std::cos(share * turn);
    const float s = std::sin(share * turn);
    const float x = shut.centre.x - hingeX;
    const float z = shut.centre.z - hingeZ;
    b.yaw = shut.yaw + share * turn;
    b.centre = {hingeX + x * c - z * s, shut.centre.y + share * (open.centre.y - shut.centre.y), hingeZ + x * s + z * c};
    return b;
}

/// The 8 corners of a box (bottom 0..3, top 4..7), turned like the model's rect.
inline void Corners(const ThingBox& b, Vec3 out[8])
{
    const float c = std::cos(b.yaw);
    const float s = std::sin(b.yaw);
    const float u[4][2] = {
        {-b.half.x, -b.half.z}, {b.half.x, -b.half.z}, {b.half.x, b.half.z}, {-b.half.x, b.half.z}};
    for (int k = 0; k < 4; ++k)
    {
        const float x = b.centre.x + u[k][0] * c - u[k][1] * s;
        const float z = b.centre.z + u[k][0] * s + u[k][1] * c;
        out[k] = {x, b.centre.y - b.half.y, z};
        out[k + 4] = {x, b.centre.y + b.half.y, z};
    }
}

/// The 12 triangles of box `b` added to `m`.
inline void AddBox(TriMesh& m, const ThingBox& b)
{
    Vec3 p[8];
    Corners(b, p);
    const int quads[6][4] = {{0, 1, 2, 3}, {4, 5, 6, 7}, {0, 1, 5, 4}, {1, 2, 6, 5}, {2, 3, 7, 6}, {3, 0, 4, 7}};
    for (const auto& q : quads)
    {
        m.Add(p[q[0]], p[q[1]], p[q[2]]);
        m.Add(p[q[0]], p[q[2]], p[q[3]]);
    }
}

// The nine places a box is asked about the floor at, by (ku, kv) from -1 to 1: its middle, its corners and the middles of its sides,
// as a part of the way out.
inline constexpr float kFloorPart = 0.85f; ///< for the floor: a little further in, as the ground's grid rounds the edge of a way
inline constexpr float kSidePart = 0.97f;  ///< for what it would run into
inline Vec3 PlaceUnder(const ThingBox& b, int ku, int kv, float part)
{
    const float c = std::cos(b.yaw);
    const float s = std::sin(b.yaw);
    const float u = b.half.x * static_cast<float>(ku);
    const float v = b.half.z * static_cast<float>(kv);
    return {b.centre.x + part * (u * c - v * s), b.centre.y - b.half.y, b.centre.z + part * (u * s + v * c)};
}

/// Box `b` has the floor of `state` under each of its nine places, from `below` under its bottom to `over` over it.
/// `rise`: how far the highest of them is over its bottom (it stands on that one).
inline bool FloorUnderBox(const ThingBox& b, const Moments& moments, int state, float below, float over, float& rise)
{
    const float bottom = b.centre.y - b.half.y;
    float hi = -1.0e9f;
    for (int ku = -1; ku <= 1; ++ku)
    {
        for (int kv = -1; kv <= 1; ++kv)
        {
            const Vec3 at = PlaceUnder(b, ku, kv, kFloorPart);
            float y = 0.0f;
            if (!moments.FloorAt(at.x, at.z, bottom + over, bottom - below, state, y))
            {
                return false;
            }
            hi = std::fmax(hi, y);
        }
    }
    rise = hi - bottom;
    return true;
}

/// No floor of `state` lies inside box `b` more than `over` over its bottom: a tread or a kerb it would run into, which the
/// round balls of IsFree miss at the corners.
inline bool NothingInTheWay(const ThingBox& b, const Moments& moments, int state, float over)
{
    const float bottom = b.centre.y - b.half.y;
    const float top = b.centre.y + b.half.y;
    for (int ku = -1; ku <= 1; ++ku)
    {
        for (int kv = -1; kv <= 1; ++kv)
        {
            const Vec3 at = PlaceUnder(b, ku, kv, kSidePart);
            float y = 0.0f;
            if (moments.FloorAt(at.x, at.z, top, bottom + over, state, y))
            {
                return false;
            }
        }
    }
    return true;
}

/// The centres of the balls of radius `r` along one axis of a box, no more than `r` apart, from its middle: the first and the last end
/// `lowCut` and `highCut` inside its ends at -`half` and `half`. One in the middle when there is no room for two.
inline std::vector<float> BallRow(float half, float r, float lowCut, float highCut)
{
    std::vector<float> out;
    const float a = -half + lowCut + r;
    const float z = half - highCut - r;
    const int n = z > a ? static_cast<int>(std::ceil((z - a) / r)) : 0;
    for (int k = 0; k <= n; ++k)
    {
        out.push_back(n == 0 ? 0.5f * (a + z) : a + (z - a) * static_cast<float>(k) / static_cast<float>(n));
    }
    return out;
}

inline constexpr float kFreeSide = 0.01f;   ///< UNITS: metres: the balls of IsFree stop this short of the sides of the box,
inline constexpr float kFreeTop = 0.03f;    ///< UNITS: metres: of its top
inline constexpr float kFreeBottom = 0.08f; ///< UNITS: metres: and of its bottom, which is on the floor

/// Nothing solid of `state` stands in box `b`: balls that fill it touch nothing.
inline bool IsFree(const ThingBox& b, const Moments& moments, int state)
{
    const float r = std::fmax(0.08f, std::fmin(0.2f, std::fmin(std::fmin(b.half.x, b.half.z), b.half.y) - 0.04f));
    const float c = std::cos(b.yaw);
    const float s = std::sin(b.yaw);
    for (float u : BallRow(b.half.x, r, kFreeSide, kFreeSide))
    {
        for (float v : BallRow(b.half.z, r, kFreeSide, kFreeSide))
        {
            for (float w : BallRow(b.half.y, r, kFreeBottom, kFreeTop))
            {
                Vec3 ball{b.centre.x + u * c - v * s, b.centre.y + w, b.centre.z + u * s + v * c};
                if (moments.PushOut(ball, r, state) > 0.01f)
                {
                    return false;
                }
            }
        }
    }
    return true;
}
} // namespace dl::town
