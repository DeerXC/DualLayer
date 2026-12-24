// SlimThings.h - the posts, beams, rails and masts of the static batch, found from its triangles, and how much of each is left out of the
// picture while it stands between the camera and the traveller (docs/DESIGN.md 3.7, shaders/seethrough.hlsli).
// WHY whole things: the round hole cut in a wide beam reads as meant; cut in a post it leaves strips beside it and stumps over and under it.
// How:   triangles that share a place belong to one thing (union-find over the vertices). A thing is a line and a radius round it; one that is
//        thin and long enough is slim. Each frame the few of them near the line from the eye to her go to the shader with their share.
// Cost:  once per town at load, linear in the vertices; then a box test per slim thing and frame.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_batch.cpp).
#pragma once

#include "render/StaticBatch.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <unordered_map>
#include <vector>

namespace dl
{

/// UNITS: metres, world space.
struct SlimThing
{
    float a[3] = {};      ///< one end of its line
    float b[3] = {};      ///< the other end
    float radius = 0.0f;  ///< no vertex is farther from the line
};

inline constexpr float kSlimRadius = 0.25f; ///< at most: a post 0.35 m square
inline constexpr float kSlimLength = 0.8f;  ///< at least: shorter things (a lantern, a loaf) get the round hole
inline constexpr float kSlimLongest = 8.0f; ///< at most: a longer one is a kerb or a rope across a square
inline constexpr std::size_t kSlimShown = 8; ///< KEEP IN SYNC: SEE_SLIM in shaders/seethrough.hlsli

namespace slim_detail
{

inline float Distance(const float* p, const float* q)
{
    const float x = p[0] - q[0];
    const float y = p[1] - q[1];
    const float z = p[2] - q[2];
    return std::sqrt(x * x + y * y + z * z);
}

/// How far `p` is from the line from a to b (its ends included).
inline float FromLine(const float* p, const float* a, const float* b)
{
    const float ab[3] = {b[0] - a[0], b[1] - a[1], b[2] - a[2]};
    const float ap[3] = {p[0] - a[0], p[1] - a[1], p[2] - a[2]};
    const float along = ab[0] * ap[0] + ab[1] * ap[1] + ab[2] * ap[2];
    const float t = std::clamp(along / std::max(ab[0] * ab[0] + ab[1] * ab[1] + ab[2] * ab[2], 1.0e-8f), 0.0f, 1.0f);
    const float on[3] = {a[0] + ab[0] * t, a[1] + ab[1] * t, a[2] + ab[2] * t};
    return Distance(p, on);
}

inline std::uint32_t Root(std::vector<std::uint32_t>& parent, std::uint32_t i)
{
    while (parent[i] != i)
    {
        parent[i] = parent[parent[i]];
        i = parent[i];
    }
    return i;
}

} // namespace slim_detail

/// The slim things of `mesh`. A boat's mast is none: the surge moves it, and the lines are fixed.
inline std::vector<SlimThing> FindSlim(const BatchMesh& mesh)
{
    using namespace slim_detail;
    const std::size_t count = mesh.vertices.size();
    std::vector<std::uint32_t> parent(count);
    for (std::size_t i = 0; i < count; ++i)
    {
        parent[i] = static_cast<std::uint32_t>(i);
    }
    // the corners of a box have a vertex for each face: those in one place (a millimetre) are one
    std::unordered_map<std::uint64_t, std::uint32_t> places;
    places.reserve(count);
    for (std::size_t i = 0; i < count; ++i)
    {
        std::uint64_t key = 0;
        for (const float c : mesh.vertices[i].position) // 21 bits an axis: 2 km in millimetres
        {
            key = (key << 21) | (static_cast<std::uint64_t>(std::llround(c * 1000.0f) + (1 << 20)) & 0x1FFFFFu);
        }
        const auto found = places.try_emplace(key, static_cast<std::uint32_t>(i));
        parent[i] = found.first->second;
    }
    for (std::size_t t = 0; t + 2 < mesh.indices.size(); t += 3)
    {
        const std::uint32_t root = Root(parent, mesh.indices[t]);
        parent[Root(parent, mesh.indices[t + 1])] = root;
        parent[Root(parent, mesh.indices[t + 2])] = root;
    }
    // each thing's vertices one after another
    std::vector<std::uint32_t> order;
    order.reserve(count);
    std::vector<std::uint32_t> start(count + 1, 0);
    for (std::size_t i = 0; i < count; ++i)
    {
        ++start[Root(parent, static_cast<std::uint32_t>(i)) + 1];
    }
    for (std::size_t i = 0; i < count; ++i)
    {
        start[i + 1] += start[i];
    }
    order.resize(count);
    std::vector<std::uint32_t> next(start.begin(), start.end() - 1);
    for (std::size_t i = 0; i < count; ++i)
    {
        order[next[Root(parent, static_cast<std::uint32_t>(i))]++] = static_cast<std::uint32_t>(i);
    }

    std::vector<SlimThing> out;
    for (std::size_t r = 0; r < count; ++r)
    {
        if (start[r + 1] - start[r] < 4 || Rides(mesh.vertices[order[start[r]]]))
        {
            continue;
        }
        const auto at = [&](std::uint32_t i) { return mesh.vertices[order[i]].position; };
        float middle[3] = {};
        for (std::uint32_t i = start[r]; i < start[r + 1]; ++i)
        {
            for (int k = 0; k < 3; ++k)
            {
                middle[k] += at(i)[k] / static_cast<float>(start[r + 1] - start[r]);
            }
        }
        // its line: from the vertex farthest from the middle to the one farthest from that; the ends moved to the middle of their caps
        const auto farthest = [&](const float* from)
        {
            std::uint32_t best = start[r];
            for (std::uint32_t i = start[r]; i < start[r + 1]; ++i)
            {
                best = Distance(at(i), from) > Distance(at(best), from) ? i : best;
            }
            return best;
        };
        const float* end = at(farthest(middle));
        const float* other = at(farthest(end));
        const float length = Distance(end, other);
        if (length < kSlimLength || length > kSlimLongest)
        {
            continue;
        }
        SlimThing thing;
        const auto cap = [&](const float* tip, float* to)
        {
            int in = 0;
            for (std::uint32_t i = start[r]; i < start[r + 1]; ++i)
            {
                if (Distance(at(i), tip) < 2.0f * kSlimRadius)
                {
                    ++in;
                    for (int k = 0; k < 3; ++k)
                    {
                        to[k] += at(i)[k];
                    }
                }
            }
            for (int k = 0; k < 3; ++k)
            {
                to[k] /= static_cast<float>(std::max(in, 1));
            }
        };
        cap(end, thing.a);
        cap(other, thing.b);
        for (std::uint32_t i = start[r]; i < start[r + 1] && thing.radius <= kSlimRadius; ++i)
        {
            thing.radius = std::max(thing.radius, FromLine(at(i), thing.a, thing.b));
        }
        if (thing.radius <= kSlimRadius)
        {
            out.push_back(thing);
        }
    }
    return out;
}

/// How much `thing` stands before a figure (feet at `feet`) seen from `eye`, 0 .. 1: 1 where it crosses the cone from the eye to her body
/// from the waist to over the head, falling to 0 beside it, so that it comes and goes softly as she runs past.
inline float SlimBefore(const SlimThing& thing, const float eye[3], const float feet[3])
{
    constexpr float kLow = 1.10f;   // KEEP IN SYNC: SEE_LOW, SEE_HIGH in shaders/seethrough.hlsli
    constexpr float kHigh = 1.55f;
    constexpr float kWhole = 0.25f; // UNITS: metres at her place, from her axis to the near side of the thing: left out whole ...
    constexpr float kEdge = 0.50f;  // ... and not at all
    constexpr float kHer = 0.6f;    // metres before her: what she stands beside or leans on stays
    constexpr int kSteps = 24;
    for (int k = 0; k < 3; ++k) // far from the line: most of them
    {
        const float lo = std::min(thing.a[k], thing.b[k]) - 1.0f;
        const float hi = std::max(thing.a[k], thing.b[k]) + 1.0f;
        if (std::max(eye[k], feet[k] + (k == 1 ? kHigh : 0.0f)) < lo || std::min(eye[k], feet[k]) > hi)
        {
            return 0.0f;
        }
    }
    float nearest = 1.0e9f;
    for (const float height : {kLow, 0.5f * (kLow + kHigh), kHigh})
    {
        const float to[3] = {feet[0], feet[1] + height, feet[2]};
        const float whole = slim_detail::Distance(eye, to);
        for (int s = 1; s <= kSteps; ++s)
        {
            const float t = static_cast<float>(s) / static_cast<float>(kSteps);
            if ((1.0f - t) * whole < kHer)
            {
                break;
            }
            const float p[3] = {eye[0] + (to[0] - eye[0]) * t, eye[1] + (to[1] - eye[1]) * t, eye[2] + (to[2] - eye[2]) * t};
            const float miss = std::max(slim_detail::FromLine(p, thing.a, thing.b) - thing.radius, 0.0f);
            nearest = std::min(nearest, miss / std::max(t, 0.15f)); // carried to her place, as large as it is on the screen
        }
    }
    const float x = std::clamp((kEdge - nearest) / (kEdge - kWhole), 0.0f, 1.0f);
    return x * x * (3.0f - 2.0f * x);
}

} // namespace dl
