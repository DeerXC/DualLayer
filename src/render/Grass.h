// Grass.h - the grass of the island as tufts (docs/DESIGN.md 6.13): one short row for each tuft; its blades are made by the vertex shader (shaders/grassblade.hlsli,
//           shaders/grass.hlsli) from the row and the number of the corner, so the grass has no vertex buffer.
// Memory:    28 bytes a tuft. Its blades would be 8 x 7 corners of 24 bytes, 1.3 KB.
// Squares:   the map tool writes the tufts square by square of the ground (tools/map/island/parts/grass.py), in a square by their order, a number 0 .. 1 whose every
//            beginning is spread evenly over the square. Far off the first part of a square is drawn (GrassCount), so the CPU sends fewer rows and no hole opens.
// Boxes:     a square is a range of rows with the box round its tufts (GrassCells), for the tests of render/Culling.h. The height of a tuft is added on every side: a blade
//            keeps its length, so however the wind bends it it stays inside.
// Indices:   one buffer describes every tuft: blade k has the corners 7 k to 7 k + 6, and SV_VertexID is the index itself. First the near shape, then the far one, a
//            triangle a blade.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_grass.cpp).
#pragma once

#include "render/StaticBatch.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace dl
{

/// One tuft: a row of the instance stream, and of the town file (scene/TownFile.h).
struct GrassTuft
{
    float foot[3] = {};         ///< UNITS: metres, world space: the middle of the tuft, on the ground
    float height = 0.0f;        ///< UNITS: metres: of its blades
    std::int8_t normal[3] = {}; ///< the ground's, times 127
    std::int8_t tone = 0;       ///< how light its clump is, times 127
    std::uint8_t facing = 0;    ///< the way its clump leans, a turn in 256 parts from +x toward +z
    std::uint8_t lean = 0;      ///< how far, 255 for a radian
    std::uint8_t radius = 0;    ///< how far its roots stand from the foot, 255 for kGrassRadius
    std::uint8_t order = 0;     ///< 255 for 1: far off only the tufts of a small order are drawn
    std::uint32_t seed = 0;     ///< bits 0 .. 23 the turns of its blades; kGrassEars, kGrassBed, kGrassWild
};
static_assert(sizeof(GrassTuft) == 28, "the input layout of the grass (render/ModelsShaders.cpp) and the town file assume 28 bytes a tuft");

constexpr float kGrassRadius = 0.25f;           ///< UNITS: metres
constexpr std::uint32_t kGrassEars = 1u << 24;  ///< the tuft has ears of seed over its blades
constexpr std::uint32_t kGrassBed = 1u << 25;   ///< it stands on the top of a thing: the map of the kinds of ground is not asked there
constexpr std::uint32_t kGrassWild = 1u << 26;  ///< it stands in the storm night only, where no one keeps the place

/// The grass of a town: the tufts square by square, and how many each square has.
struct GrassField
{
    std::vector<GrassTuft> tufts;
    std::vector<std::uint32_t> squares;
};

constexpr std::uint32_t kGrassBlades = 8;   ///< of a tuft. KEEP IN SYNC: nothing in the shader, which reads the blade from the index
constexpr std::uint32_t kGrassCorners = 7;  ///< of a blade. KEEP IN SYNC: GRASS_CORNERS of shaders/grassblade.hlsli, and the numbers below with those of the same names
constexpr float kGrassThinFrom = 9.0f;      ///< UNITS: metres
constexpr float kGrassThinTo = 24.0f;       ///< UNITS: metres
constexpr float kGrassLeast = 0.35f;
constexpr float kGrassSink = 0.25f;
constexpr float kGrassEnd = 32.0f;          ///< UNITS: metres: no grass from here
constexpr float kGrassPlain = 13.0f;        ///< UNITS: metres: a square from here on is drawn with one triangle a blade, whose bend is under a pixel or two there

/// The part of its distances the grass keeps at a quality over 0 (shaders/grassblade.hlsli GrassReach).
inline float GrassReachOf(float quality)
{
    return 0.5f + 0.5f * quality;
}

/// How many of the `count` tufts of a square have a height over 0 at `metres` from the eye (the nearest point of its box): those whose order is under the share of that distance.
inline std::uint32_t GrassCount(const GrassTuft* tufts, std::uint32_t count, float metres, float quality)
{
    metres /= GrassReachOf(quality);
    if (quality <= 0.0f || metres >= kGrassEnd)
    {
        return 0;
    }
    float s = std::clamp((metres - kGrassThinFrom) / (kGrassThinTo - kGrassThinFrom), 0.0f, 1.0f);
    s = s * s * (3.0f - 2.0f * s);
    const float share = quality * (1.0f + (kGrassLeast - 1.0f) * s) * (1.0f + kGrassSink); // shaders/grassblade.hlsli GrassAlive
    const GrassTuft* end = std::lower_bound(tufts, tufts + count, share, [](const GrassTuft& t, float limit) { return static_cast<float>(t.order) / 255.0f < limit; });
    return static_cast<std::uint32_t>(end - tufts);
}

/// The squares of the field as ranges of rows, each with the box round its tufts.
inline std::vector<BatchCell> GrassCells(const GrassField& field)
{
    std::vector<BatchCell> cells;
    std::uint32_t first = 0;
    for (const std::uint32_t count : field.squares)
    {
        if (count == 0)
        {
            continue;
        }
        BatchCell cell;
        cell.firstIndex = first;
        cell.indexCount = count;
        for (std::uint32_t i = first; i < first + count; ++i)
        {
            const GrassTuft& t = field.tufts[i];
            const float reach = 2.0f * ((t.seed & kGrassBed) != 0 ? 1.7f : 1.0f) * t.height + kGrassRadius; // (an ear stands up to twice as high as the blades, GRASS_GROWN)
            for (int a = 0; a < 3; ++a)
            {
                cell.lo[a] = i == first ? t.foot[a] - reach : std::min(cell.lo[a], t.foot[a] - reach);
                cell.hi[a] = i == first ? t.foot[a] + reach : std::max(cell.hi[a], t.foot[a] + reach);
            }
        }
        cells.push_back(cell);
        first += count;
    }
    return cells;
}

/// The indices of a tuft: `nearCount` of the near shape (five triangles a blade), then those of the far shape (one).
inline std::vector<std::uint16_t> GrassIndices(std::uint32_t& nearCount)
{
    static constexpr std::uint16_t kNear[] = {0, 1, 2, 2, 1, 3, 2, 3, 4, 4, 3, 5, 4, 5, 6};
    static constexpr std::uint16_t kFar[] = {0, 1, 6};
    std::vector<std::uint16_t> out;
    const auto blades = [&](const std::uint16_t* corners, std::size_t n)
    {
        for (std::uint32_t blade = 0; blade < kGrassBlades; ++blade)
        {
            for (std::size_t i = 0; i < n; ++i)
            {
                out.push_back(static_cast<std::uint16_t>(blade * kGrassCorners + corners[i]));
            }
        }
    };
    blades(kNear, std::size(kNear));
    nearCount = static_cast<std::uint32_t>(out.size());
    blades(kFar, std::size(kFar));
    return out;
}

} // namespace dl
