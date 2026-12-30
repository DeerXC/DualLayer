// Plants.h - the plants of the island as instances (docs/DESIGN.md 6.13): a few prototypes, each one mesh on the GPU, and for every plant one short row that says where
// a copy of a prototype stands, how it is turned and sized and which green it has. The vertex shader (shaders/plants.hlsli VSPlant) moves the copy.
// Memory:    a plant costs 72 bytes in place of the 40 KB of its own triangles in the static batch, and the CPU sends one draw for each run of plants.
// Cells:     the plants of a prototype are sorted by the square of the ground they stand on, as the triangles of the batch are, so a square is a range of instances and
//            the tests of render/Culling.h serve both: here firstIndex and indexCount of a BatchCell count plants.
// Wind:      the vertex shader moves a plant in the wind (shaders/wind.hlsli), so the box of a square is wider than its plants at rest by the most they can be moved
//            (SwayOf): a crown that sways into the picture is never left out.
// Leaves:    the cards of a prototype come after its solid triangles (wood and the core of the crown), so the two parts are two ranges of one index buffer: the solid
//            part is drawn with the plain states, the cards with the leaf picture and alpha-to-coverage.
// Mips:      a leaf is where the picture's alpha is over one half. The mean of four texels moves alpha toward the middle, so thin leaves fall under one half
//            level by level and a crown grows bare with the distance. LeafMips scales the alpha of each level until the same share of every tile is
//            leaf as in the picture itself (Castano 2010, "Computing alpha mipmaps").
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_plants.cpp).
#pragma once

#include "render/StaticBatch.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <utility>
#include <vector>

namespace dl
{

/// One corner of a prototype, at size 1, its foot at the origin. The first 40 bytes are those of the town file (scene/TownFile.h).
struct PlantVertex
{
    float position[3]; ///< UNITS: metres
    float normal[3];   ///< unit; on a card the normal of the mass it covers (art/plants/look.py)
    float picture[2];  ///< the place in the leaf picture, v down; -1 for the wood and the core
    float sky;         ///< 0 .. 1: how much of the sky it sees
    float leaf;        ///< 0: wood, from 1: the crown, which takes the green of the plant, from 2: petals, which take the colour of its flowers; on a card the
                       ///< part after the point is a draw 0 .. 0.9: after the storm the wind has torn off the cards of a low draw (shaders/plants.hlsli)
    float middle[3] = {}; ///< UNITS: metres: of the card it is a corner of, which the storm moves as one stiff piece; its own position where it is of none (GiveCards)
    float face[3] = {};   ///< the normal of that card's plane, unit; 0 where it is of none
};
static_assert(sizeof(PlantVertex) == 64 && offsetof(PlantVertex, middle) == 40, "the input layout of the plants (render/ModelsShaders.cpp) assumes 64 bytes per vertex");

/// One plant: the row of the instance stream.
struct PlantInstance
{
    float place[4];   ///< xyz: its foot (metres, world space); w: its turn about Y (radians)
    float greenA[4];  ///< rgb: the linear colour of its leaves before the storm; w: its size
    float greenB[4];  ///< rgb: after the storm; w: the prop states it is in (a mask, scene/SceneData.h)
    float petalA[3];  ///< the linear colour of its flowers before the storm
    float petalB[3];  ///< after the storm
};
static_assert(sizeof(PlantInstance) == 72, "the input layout of the plants assumes 72 bytes per instance");

/// A prototype and every plant that is a copy of it.
struct PlantShape
{
    float woodA[3] = {}; ///< the linear colour of the wood before the storm
    float woodB[3] = {}; ///< after the storm
    bool tied = false; ///< a climber: a wall holds it, so it does not lean in the wind
    float pale = 0.0f; ///< how pale the undersides of its leaves are (0 .. 1): a gust of the storm turns them up
    std::vector<PlantVertex> vertices;
    std::vector<std::uint32_t> indices;
    std::uint32_t solidIndices = 0;    ///< indices [0, solidIndices): the wood and the core; the rest: the cards
    std::vector<PlantInstance> plants; ///< sorted by square after SortPlants
    std::vector<BatchCell> cells;      ///< the squares: firstIndex and indexCount count `plants`
};

constexpr std::uint32_t kCardIndices = 6; ///< a card is two triangles that follow each other, and shares no corner with another card (art/plants/look.py cards)

/// Writes the middle and the plane of its card into every corner of a prototype. False where the leaves are no whole cards.
inline bool GiveCards(std::vector<PlantVertex>& vertices, const std::vector<std::uint32_t>& indices, std::uint32_t solidIndices)
{
    for (PlantVertex& v : vertices)
    {
        std::copy(v.position, v.position + 3, v.middle);
    }
    if ((indices.size() - solidIndices) % kCardIndices != 0)
    {
        return false;
    }
    for (std::size_t i = solidIndices; i < indices.size(); i += kCardIndices)
    {
        const float* p = vertices[indices[i]].position;
        const float* q = vertices[indices[i + 1]].position;
        const float* r = vertices[indices[i + 2]].position;
        const float u[3] = {q[0] - p[0], q[1] - p[1], q[2] - p[2]};
        const float v[3] = {r[0] - p[0], r[1] - p[1], r[2] - p[2]};
        const float n[3] = {u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]};
        const float size = std::max(std::sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]), 1.0e-12f);
        for (int a = 0; a < 3; ++a)
        {
            float lo = vertices[indices[i]].position[a];
            float hi = lo;
            for (std::size_t k = i; k < i + kCardIndices; ++k)
            {
                lo = std::min(lo, vertices[indices[k]].position[a]);
                hi = std::max(hi, vertices[indices[k]].position[a]);
            }
            for (std::size_t k = i; k < i + kCardIndices; ++k)
            {
                vertices[indices[k]].middle[a] = 0.5f * (lo + hi); // (the box of a square turned any way has the middle of the square)
                vertices[indices[k]].face[a] = n[a] / size;
            }
        }
    }
    return true;
}

/// How far a prototype goes from its foot, turned any way (metres at size 1).
struct PlantExtent
{
    float reach = 0.0f; ///< from the axis
    float low = 0.0f;
    float high = 0.0f;
    float crown = 0.0f; ///< where its leaves begin
};

inline PlantExtent ExtentOf(const PlantShape& shape)
{
    PlantExtent e;
    e.crown = 1.0e9f;
    for (const PlantVertex& v : shape.vertices)
    {
        e.reach = std::max(e.reach, std::sqrt(v.position[0] * v.position[0] + v.position[2] * v.position[2]));
        e.low = std::min(e.low, v.position[1]);
        e.high = std::max(e.high, v.position[1]);
        e.crown = v.leaf >= 1.0f ? std::min(e.crown, v.position[1]) : e.crown;
    }
    return e;
}

constexpr float kPlantWhole = 3.6f; ///< UNITS: metres: nearer to the eye a plant fades, its core first. KEEP IN SYNC: FOLLOW_CORE_WHOLE of shaders/plants.hlsli

// The most the wind does to a plant, in a wind of 1. KEEP IN SYNC: WIND_LEAN, WIND_STORM_LEAN, WIND_LEE, WIND_SWING and WIND_FLUTTER of shaders/wind.hlsli (tests/test_plants.cpp moves plants
// with the shader's own functions and checks that none leaves its box).
constexpr float kWindLean = (0.30f + 0.26f) * 1.031f; ///< UNITS: radians: the turn of the top along the wind and a quarter of it across
constexpr float kWindLee = 0.55f;           ///< the lee half of a crown is drawn out by this part
constexpr float kWindSwing = 0.100f + 0.15f; ///< UNITS: metres: of the crown and of a bough in the storm
constexpr float kWindFlutter = 0.030f;      ///< UNITS: metres

/// How far the wind moves a corner of a plant at most, `reach` from its axis and `height` over its foot: sideways, and up or down (metres).
struct PlantSway
{
    float side = 0.0f;
    float rise = 0.0f;
};

inline PlantSway SwayOf(float reach, float height)
{
    reach *= 1.0f + kWindLee;
    const float turn = kWindLean; // the top of the arc moves turn * height / 2 to the side
    return {0.5f * turn * height + reach * kWindLee / (1.0f + kWindLee) + 0.5f * reach * turn * turn + kWindSwing + kWindFlutter, reach * turn + 0.5f * turn * turn * height + 0.5f * kWindSwing + kWindFlutter};
}

/// Sorts the plants of `shape` into squares of the ground of `size` metres (0 or less: one square), row by row, and gives each square the box round its plants.
inline void SortPlants(PlantShape& shape, float size)
{
    shape.cells.clear();
    if (shape.plants.empty())
    {
        return;
    }
    const PlantExtent extent = ExtentOf(shape);
    const auto square = [size](const PlantInstance& p)
    {
        const auto along = [size](float x) { return size > 0.0f ? static_cast<int>(std::floor(x / size)) : 0; };
        return std::pair<int, int>{along(p.place[2]), along(p.place[0])}; // z first: neighbours in x follow each other
    };
    std::stable_sort(shape.plants.begin(), shape.plants.end(),
                     [&](const PlantInstance& a, const PlantInstance& b) { return square(a) < square(b); });
    for (std::uint32_t i = 0; i < shape.plants.size(); ++i)
    {
        const PlantInstance& p = shape.plants[i];
        const float scale = p.greenA[3];
        const PlantSway sway = SwayOf(extent.reach * scale, extent.high * scale);
        const float round = extent.reach * scale + sway.side;
        const float lo[3] = {p.place[0] - round, p.place[1] + extent.low * scale - sway.rise, p.place[2] - round};
        const float hi[3] = {p.place[0] + round, p.place[1] + extent.high * scale + sway.rise, p.place[2] + round};
        if (i == 0 || square(p) != square(shape.plants[i - 1]))
        {
            BatchCell cell;
            cell.firstIndex = i;
            std::copy(lo, lo + 3, cell.lo);
            std::copy(hi, hi + 3, cell.hi);
            shape.cells.push_back(cell);
        }
        BatchCell& cell = shape.cells.back();
        ++cell.indexCount;
        for (int a = 0; a < 3; ++a)
        {
            cell.lo[a] = std::min(cell.lo[a], lo[a]);
            cell.hi[a] = std::max(cell.hi[a], hi[a]);
        }
    }
}

// ---- the leaf picture

/// One level of the leaf picture: RGBA, `side` x `side` texels.
struct LeafLevel
{
    std::uint32_t side = 0;
    std::vector<std::uint8_t> rgba;
};

constexpr std::uint32_t kLeafTiles = 4; ///< the picture holds 4 x 4 tiles, one for each kind of leaf and of flower (art/plants/leaves.py)

/// The share of the tile (tx, ty) of `level` whose alpha times `scale` is over one half: how much of it is leaf.
inline float LeafShare(const LeafLevel& level, std::uint32_t tx, std::uint32_t ty, float scale)
{
    const std::uint32_t tile = level.side / kLeafTiles;
    std::uint32_t leaf = 0;
    for (std::uint32_t y = ty * tile; y < (ty + 1) * tile; ++y)
    {
        for (std::uint32_t x = tx * tile; x < (tx + 1) * tile; ++x)
        {
            const float alpha = static_cast<float>(level.rgba[(static_cast<std::size_t>(y) * level.side + x) * 4 + 3]);
            leaf += alpha * scale > 127.5f ? 1u : 0u;
        }
    }
    return static_cast<float>(leaf) / static_cast<float>(tile * tile);
}

/// The level under `above`, half its side: each texel the mean of four, a colour weighed by its alpha (the colour of a clear texel is nobody's).
inline LeafLevel HalveLeaves(const LeafLevel& above)
{
    LeafLevel out;
    out.side = above.side / 2;
    out.rgba.resize(static_cast<std::size_t>(out.side) * out.side * 4);
    for (std::uint32_t y = 0; y < out.side; ++y)
    {
        for (std::uint32_t x = 0; x < out.side; ++x)
        {
            float colour[3] = {};
            float alpha = 0.0f;
            for (std::uint32_t k = 0; k < 4; ++k)
            {
                const std::size_t at = (static_cast<std::size_t>(y * 2 + k / 2) * above.side + x * 2 + k % 2) * 4;
                const float a = static_cast<float>(above.rgba[at + 3]) + 0.01f; // (the sum is never 0)
                for (std::size_t c = 0; c < 3; ++c)
                {
                    colour[c] += a * static_cast<float>(above.rgba[at + c]);
                }
                alpha += a;
            }
            const std::size_t to = (static_cast<std::size_t>(y) * out.side + x) * 4;
            for (std::size_t c = 0; c < 3; ++c)
            {
                out.rgba[to + c] = static_cast<std::uint8_t>(colour[c] / alpha + 0.5f);
            }
            out.rgba[to + 3] = static_cast<std::uint8_t>(std::min(alpha * 0.25f + 0.5f, 255.0f));
        }
    }
    return out;
}

/// The mip chain of the leaf picture, `picture` first, down to tiles of 4 texels (a smaller level would mix the kinds). In every level each tile is leaf over the same
/// share of its area as in the picture.
inline std::vector<LeafLevel> LeafMips(LeafLevel picture)
{
    float share[kLeafTiles][kLeafTiles] = {};
    for (std::uint32_t ty = 0; ty < kLeafTiles; ++ty)
    {
        for (std::uint32_t tx = 0; tx < kLeafTiles; ++tx)
        {
            share[ty][tx] = LeafShare(picture, tx, ty, 1.0f);
        }
    }
    std::vector<LeafLevel> plain; // the means alone: each level is made from the one above before its alpha is scaled
    plain.push_back(std::move(picture));
    while (plain.back().side > kLeafTiles * 4)
    {
        plain.push_back(HalveLeaves(plain.back()));
    }
    for (std::size_t i = 1; i < plain.size(); ++i)
    {
        LeafLevel& level = plain[i];
        const std::uint32_t tile = level.side / kLeafTiles;
        for (std::uint32_t ty = 0; ty < kLeafTiles; ++ty)
        {
            for (std::uint32_t tx = 0; tx < kLeafTiles; ++tx)
            {
                float lo = 0.0f; // a larger scale makes more leaf: halve the interval round the share that is wanted
                float hi = 16.0f;
                for (int step = 0; step < 12; ++step)
                {
                    const float middle = 0.5f * (lo + hi);
                    (LeafShare(level, tx, ty, middle) < share[ty][tx] ? lo : hi) = middle;
                }
                for (std::uint32_t y = ty * tile; y < (ty + 1) * tile; ++y)
                {
                    for (std::uint32_t x = tx * tile; x < (tx + 1) * tile; ++x)
                    {
                        std::uint8_t& alpha = level.rgba[(static_cast<std::size_t>(y) * level.side + x) * 4 + 3];
                        alpha = static_cast<std::uint8_t>(std::min(static_cast<float>(alpha) * hi + 0.5f, 255.0f));
                    }
                }
            }
        }
    }
    return plain;
}

} // namespace dl
