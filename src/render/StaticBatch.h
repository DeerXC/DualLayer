// StaticBatch.h - the vertex of the static batch and the squares its triangles are sorted into. The town (scene/Town.h) bakes every polygon
// into one list of vertices, so that the whole fixed town is drawn with one buffer for every prop state instead of one
// call per polygon (render/ModelsTown.cpp puts the list on the GPU).
// Vertex:    the world position and the world normal (already transformed), the linear colour before the storm with the "city" flag
//            in alpha, and the parameters of the model shader (checker, shine strength, shininess, glow before the storm): what the
//            per-object constant buffer would have carried. So the model shader treats a baked polygon exactly as an
//            object drawn alone. Then the colour and the glow after the storm (the vertex shader takes them in that state), and
//            the place in the occlusion map of the hand-made town (scene/TownBake.h AddArt): -1 for everything else,
//            which the shader reads as no occlusion; the middle of the boat for the polygons of one (kRidesFrom), how it hangs for what moves in the wind (kHangsFrom).
// Cells:     the triangles of a batch are sorted by the square of the ground their centre lies in (SortIntoCells), and
//            each square keeps its range of indices and the box round its triangles. The batch is still one vertex and
//            one index buffer; the renderer draws only the ranges whose box the camera (or the shadow box) can see
//            (render/Culling.h), joining neighbours that follow each other into one call.
// Shape:     a pass that writes depth alone (the shadow map, the depth before the picture) needs the place of a vertex and
//            nothing else. ShapeOf keeps the places in a list of their own, each once: a corner where three faces of a house meet is
//            three vertices of the batch, for its three normals, and one of the shape. The triangles are the same in the same order, so
//            the squares fit both.
// Backs:     a polygon of the town is in the batch twice, once for each side (scene/TownBake.h AddPolygon). The camera sees one of the two;
//            the shadow map takes both sides of everything, so it drew every such polygon twice at one depth. BacksLast puts the
//            second of a pair at the end of its square, and the shadow map stops before it.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_batch.cpp).
#pragma once

#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <utility>
#include <vector>

namespace dl
{

struct BatchVertex
{
    float position[3]; ///< UNITS: metres, world space
    float normal[3];   ///< world space, unit length
    float color[4];  ///< linear rgb before the storm; a: 1 = part of the city (the tint and the weathering), 0 = its own colour
    float params[4]; ///< x: the material code (scene/SceneData.h), y: shine strength, z: shininess, w: glow before the storm
    float colorB[4]; ///< linear rgb after the storm; a: the glow after it
    /// In the occlusion map (0 .. 1); -1: none of it; a boat's: kRidesFrom + x and z of its middle; what hangs: kHangsFrom for each kind + metres to what holds it, and the way it faces.
    float uv[2] = {-1.0f, -1.0f};
};
static_assert(sizeof(BatchVertex) == 80, "the batched input layout (render/ModelsShaders.cpp) assumes 80 bytes per vertex");

// A boat rides the surge of the opening (shaders/surge.hlsli SurgeRide): its vertices carry the middle of the boat in
// the place of `uv`, which a polygon has no other use for, x moved by kRidesFrom so that it is told from a place in the
// map and from "none". KEEP IN SYNC: SURGE_RIDES_FROM there.
inline constexpr float kRidesFrom = -1000.0f;
inline constexpr float kRideSteps = 32.0f; ///< the swell takes a vertex in so many steps, each kRidesFrom more. KEEP IN SYNC: SURGE_STEPS there

/// uv.x of a vertex of the boat whose middle has this x, which takes `share` (0 .. 1) of the swell.
inline float RideAt(float x, float share)
{
    return kRidesFrom * (1.0f + std::floor(share * kRideSteps + 0.5f)) + x;
}

inline constexpr float kRideHigh = 4.5f;  ///< UNITS: metres: a boat rises less than this (test_style.cpp TestSurge) ...
inline constexpr float kRideAside = 4.0f; ///< ... and no point of it, the head of the stage's mast last, moves farther to a side

// What hangs in the wind (shaders/hanging.hlsli HangMove) carries in the same place its kind, 1 to 14, and how far it is from what holds it.
// KEEP IN SYNC: HANG_FROM there.
inline constexpr float kHangsFrom = 1000.0f;

/// Whether the shader moves the vertex with the wind.
inline bool Hangs(const BatchVertex& v)
{
    return v.uv[0] > 0.5f * kHangsFrom;
}

/// How far the wind may take the vertex: twice its way to what holds it, as a pennant drawn against the wind goes round to the other side of its mast.
inline float HangReach(const BatchVertex& v)
{
    return Hangs(v) ? 2.0f * std::fmod(v.uv[0], kHangsFrom) + 0.1f : 0.0f;
}

/// Whether what hangs is on the boats of the stage, and rides with them (HANG_ON_STAGE there).
inline bool HangsOnStage(const BatchVertex& v)
{
    return v.uv[0] > 7.5f * kHangsFrom;
}

/// Whether the shader may lift the vertex with the surge.
inline bool Rides(const BatchVertex& v)
{
    return v.uv[0] < 0.5f * kRidesFrom || HangsOnStage(v);
}

/// One square of the ground in a batch: its triangles are indices [firstIndex, firstIndex + indexCount), and every one
/// of their vertices lies in the box lo .. hi (a triangle belongs to the square of its centre, so the box may reach
/// past the square).
struct BatchCell
{
    std::uint32_t firstIndex = 0;
    std::uint32_t indexCount = 0;
    float lo[3] = {}; ///< UNITS: metres, world space
    float hi[3] = {};
    unsigned states = ~0u; ///< the prop states it is drawn in, a mask (BatchPart); every bit: in all of them
};

/// Triangles of a batch that are drawn in some prop states only: from `firstIndex` to the next part or the end.
struct BatchPart
{
    std::uint32_t firstIndex = 0;
    unsigned states = ~0u;
};

struct BatchMesh
{
    std::vector<BatchVertex> vertices;
    std::vector<std::uint32_t> indices;
    int objects = 0;                ///< how many polygons were baked into it
    std::vector<BatchPart> parts;   ///< at the end of the indices, what only some prop states draw; before them, what all draw
    std::vector<BatchCell> cells;   ///< the squares, in the order of the indices (SortIntoCells); empty: not sorted
};

/// A vertex as the passes of depth alone read it.
struct ShapeVertex
{
    float position[3]; ///< UNITS: metres, world space
    float ride[2];     ///< the uv of the vertex of a boat or of what hangs (kRidesFrom, kHangsFrom); 0 for all others
};
static_assert(sizeof(ShapeVertex) == 20, "the input layout of the shape (render/ModelsShaders.cpp) assumes 20 bytes per vertex");

struct BatchShape
{
    std::vector<ShapeVertex> vertices;
    std::vector<std::uint32_t> indices; ///< the triangles of the batch, in its order
};

namespace batch_detail
{

/// A mix of the bits of a vertex (the multiplier and the shifts of a 64-bit FNV-like hash): equal vertices give equal numbers.
inline std::size_t HashOf(const ShapeVertex& v)
{
    std::uint64_t hash = 0;
    for (const float f : {v.position[0], v.position[1], v.position[2], v.ride[0], v.ride[1]})
    {
        hash = (hash ^ std::bit_cast<std::uint32_t>(f)) * 0x9E3779B97F4A7C15ull;
        hash ^= hash >> 32;
    }
    return static_cast<std::size_t>(hash);
}

inline float SrgbToLinear(float c)
{
    return c <= 0.04045f ? c / 12.92f : std::pow((c + 0.055f) / 1.055f, 2.4f);
}

} // namespace batch_detail

/// The shape of `mesh`: its vertices by place alone, each once. Two places are one when their bits are equal, so a triangle covers the very
/// pixels at the very depth that it covers in the batch.
inline BatchShape ShapeOf(const BatchMesh& mesh)
{
    constexpr std::uint32_t kFree = ~0u;
    BatchShape shape;
    shape.indices.reserve(mesh.indices.size());
    // an open table of the shape's vertices, at most half full: a taken place sends the search to the next one. WHY not
    // std::unordered_map: it makes an allocation for each of the two million vertices
    std::vector<std::uint32_t> table(std::bit_ceil(2 * mesh.vertices.size() + 1), kFree);
    std::vector<std::uint32_t> placeOf(mesh.vertices.size());
    for (std::size_t i = 0; i < mesh.vertices.size(); ++i)
    {
        const BatchVertex& from = mesh.vertices[i];
        const bool moves = Rides(from) || Hangs(from);
        const ShapeVertex v{{from.position[0], from.position[1], from.position[2]}, {moves ? from.uv[0] : 0.0f, moves ? from.uv[1] : 0.0f}};
        std::size_t at = batch_detail::HashOf(v) & (table.size() - 1);
        while (table[at] != kFree && std::memcmp(&shape.vertices[table[at]], &v, sizeof(v)) != 0)
        {
            at = (at + 1) & (table.size() - 1);
        }
        if (table[at] == kFree)
        {
            table[at] = static_cast<std::uint32_t>(shape.vertices.size());
            shape.vertices.push_back(v);
        }
        placeOf[i] = table[at];
    }
    for (const std::uint32_t index : mesh.indices)
    {
        shape.indices.push_back(placeOf[index]);
    }
    return shape;
}

/// Sorts the triangles of `mesh` into squares of the ground (x, z) of `size` metres, row by row (z, then x), and fills
/// `mesh.cells`. The vertices are not moved, only the order of the triangles; a stable sort keeps the order of the
/// triangles inside a square, so the same town gives the same batch. A size of 0 or less makes one cell of everything.
/// Each of the parts has squares of its own after the others, so that a pass can leave them out by their mask.
inline void SortIntoCells(BatchMesh& mesh, float size)
{
    mesh.cells.clear();
    const std::size_t triangles = mesh.indices.size() / 3;
    if (triangles == 0)
    {
        return;
    }
    // the square of each triangle as one number that sorts row by row: z first, then x (offset to stay positive, so
    // that neighbours in x follow each other and can be drawn in one call)
    std::vector<std::pair<std::int64_t, std::uint32_t>> order(triangles); // (square, triangle)
    constexpr std::int64_t kPart = std::int64_t{1} << 56; // past every square: the parts follow each other
    std::size_t part = 0;                                 // how many parts have begun: 0, what every state draws
    for (std::size_t t = 0; t < triangles; ++t)
    {
        std::int64_t key = 0;
        if (size > 0.0f)
        {
            float cx = 0.0f;
            float cz = 0.0f;
            for (int k = 0; k < 3; ++k)
            {
                const BatchVertex& v = mesh.vertices[mesh.indices[t * 3 + static_cast<std::size_t>(k)]];
                cx += v.position[0] / 3.0f;
                cz += v.position[2] / 3.0f;
            }
            const std::int64_t ix = static_cast<std::int64_t>(std::floor(cx / size));
            const std::int64_t iz = static_cast<std::int64_t>(std::floor(cz / size));
            key = iz * (std::int64_t{1} << 32) + (ix + (std::int64_t{1} << 30));
        }
        while (part < mesh.parts.size() && t * 3 >= mesh.parts[part].firstIndex)
        {
            ++part;
        }
        order[t] = {key + static_cast<std::int64_t>(part) * kPart, static_cast<std::uint32_t>(t)};
    }
    std::stable_sort(order.begin(), order.end(),
                     [](const auto& a, const auto& b) { return a.first < b.first; });

    std::vector<std::uint32_t> sorted;
    sorted.reserve(mesh.indices.size());
    for (std::size_t i = 0; i < triangles; ++i)
    {
        if (i == 0 || order[i].first != order[i - 1].first) // a new square begins
        {
            BatchCell cell;
            cell.firstIndex = static_cast<std::uint32_t>(sorted.size());
            for (int a = 0; a < 3; ++a)
            {
                cell.lo[a] = 1.0e30f;
                cell.hi[a] = -1.0e30f;
            }
            for (const BatchPart& p : mesh.parts) // the last part that begins at or before this triangle
            {
                cell.states = order[i].second * 3u >= p.firstIndex ? p.states : cell.states;
            }
            mesh.cells.push_back(cell);
        }
        BatchCell& cell = mesh.cells.back();
        for (int k = 0; k < 3; ++k)
        {
            const std::uint32_t index = mesh.indices[order[i].second * 3u + static_cast<std::uint32_t>(k)];
            sorted.push_back(index);
            const float* p = mesh.vertices[index].position;
            const bool rides = Rides(mesh.vertices[index]); // the box holds what the surge and the wind can make of it
            const float swings = HangReach(mesh.vertices[index]);
            for (int a = 0; a < 3; ++a)
            {
                cell.lo[a] = std::min(cell.lo[a], p[a] - swings - (rides ? kRideAside : 0.0f));
                cell.hi[a] = std::max(cell.hi[a], p[a] + swings + (rides ? (a == 1 ? kRideHigh : kRideAside) : 0.0f));
            }
        }
        cell.indexCount += 3;
    }
    mesh.indices = std::move(sorted); // the parts stay where they were: a part is sorted within itself
}

/// Moves each triangle that has the three places of an earlier one of its square to the end of the square, in the batch and in its `shape`
/// alike; the others keep their order. Returns the squares without what was moved: every face once, for a pass that draws both sides.
inline std::vector<BatchCell> BacksLast(BatchMesh& mesh, BatchShape& shape)
{
    using Triangle = std::array<std::uint32_t, 3>;
    std::vector<BatchCell> once = mesh.cells;
    std::vector<std::pair<Triangle, std::uint32_t>> faces; // the places of a triangle in rising order, and which one of the square it is
    std::vector<Triangle> batchOf;
    std::vector<Triangle> shapeOf;
    for (BatchCell& cell : once)
    {
        const std::uint32_t triangles = cell.indexCount / 3;
        faces.clear();
        batchOf.resize(triangles);
        shapeOf.resize(triangles);
        std::memcpy(batchOf.data(), &mesh.indices[cell.firstIndex], cell.indexCount * sizeof(std::uint32_t));
        std::memcpy(shapeOf.data(), &shape.indices[cell.firstIndex], cell.indexCount * sizeof(std::uint32_t));
        for (std::uint32_t t = 0; t < triangles; ++t)
        {
            Triangle places = shapeOf[t];
            std::sort(places.begin(), places.end());
            faces.push_back({places, t});
        }
        std::sort(faces.begin(), faces.end()); // equal faces are neighbours now, the earliest first
        std::vector<char> again(triangles, 0);
        for (std::uint32_t i = 1; i < triangles; ++i)
        {
            again[faces[i].second] = faces[i].first == faces[i - 1].first ? 1 : 0;
        }
        std::uint32_t at = cell.firstIndex;
        for (const bool moved : {false, true})
        {
            for (std::uint32_t t = 0; t < triangles; ++t)
            {
                if ((again[t] != 0) == moved)
                {
                    std::copy(batchOf[t].begin(), batchOf[t].end(), mesh.indices.begin() + at);
                    std::copy(shapeOf[t].begin(), shapeOf[t].end(), shape.indices.begin() + at);
                    at += 3;
                }
            }
            cell.indexCount = moved ? cell.indexCount : at - cell.firstIndex;
        }
    }
    return once;
}

} // namespace dl
