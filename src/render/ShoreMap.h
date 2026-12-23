#pragma once

// ShoreMap.h - the distance of the sea from the coast, for the glow of the shore on the clear night (docs/DESIGN.md 6.6).
// Data:    written by the map tool into the town file (version 25, tools/map/dlt.py, tools/map/town shore_of: the
//          terrain's distance to the coast polygon or the mole in steps of island/land.py SHORE), read by scene/Town.h, uploaded by
//          render/ModelsMeshes.cpp SetShore as an R8G8_UNORM texture that the water reads filtered (a distance between two
//          texels is the mean of theirs): red the distance as written, green the distance from the island alone.
// Island:  the glowing sea breaks on the mole as on the coast, but the white foam of the other lights has no place for a
//          second coast in the basin: its lines ran together into a hard wedge at the mole's foot. IslandDistances takes the
//          mole out at load: the mole is a strip, so land that is not at least kMoleReach from the water is not the island's.
// Why:     the glow of the shore is a band of the sea near the outline of the island and its mole. Measured from the depth of the picture
//          behind the water, the band widened at a grazing view and ringed every post and pile of the quay; the outline
//          drawn once does neither (posts are not in it) and holds still when the camera moves.
// Plain data, no Direct3D: tested without a window (tests/test_town.cpp).
// UNITS: metres. Space: the game's, x east, z north; the map's rows run from z0 north, each from x0 east.
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace dl
{

struct ShoreMap
{
    float texel = 0.0f; ///< UNITS: metres, the side of a texel
    float x0 = 0.0f;    ///< the west edge of the map
    float z0 = 0.0f;    ///< the south edge of the map
    float step = 0.0f;  ///< UNITS: metres: one step of a texel's distance
    int nx = 0;
    int nz = 0;
    std::vector<std::uint8_t> distances; ///< nx * nz: the distance of the texel's middle from the coast in steps (0 on land)

    /// True when the town has the map (a town without one has no glow at its shore).
    bool Valid() const
    {
        return nx > 0 && nz > 0 && texel > 0.0f && step > 0.0f &&
               distances.size() == static_cast<std::size_t>(nx) * static_cast<std::size_t>(nz);
    }

    /// The distance from the coast at (x, z) in metres, from the nearest texel; 255 steps off the map.
    float MetresAt(float x, float z) const
    {
        const float fx = (x - x0) / texel;
        const float fz = (z - z0) / texel;
        if (!Valid() || fx < 0.0f || fz < 0.0f || fx >= static_cast<float>(nx) || fz >= static_cast<float>(nz))
        {
            return 255.0f * step;
        }
        const std::size_t i = static_cast<std::size_t>(fz) * static_cast<std::size_t>(nx) + static_cast<std::size_t>(fx);
        return static_cast<float>(distances[i]) * step;
    }
};

/// UNITS: metres: more than half the width of the mole (3.6 m) and of the corners the grid leaves on it.
inline constexpr float kMoleReach = 2.5f;
/// UNITS: metres: how much farther than the map says the island must be before its own distance is used. A right corner of
/// the island is found 1.04 m too far (IslandDistances), so it stays under this and keeps the map's number.
inline constexpr float kMoleSure = 1.5f;

/// For each cell of a grid of `nx` by `nz`, how many cells away the nearest cell of `marked` is, middle to middle: first
/// down each column (one pass from each side), then along each row, the shortest of the ways round that corner. Exact.
inline std::vector<float> CellsToMarked(const std::vector<bool>& marked, int nx, int nz)
{
    const float most = static_cast<float>(nx + nz); // farther than any two cells are
    const auto at = [nx](int i, int j) { return static_cast<std::size_t>(j) * static_cast<std::size_t>(nx) + static_cast<std::size_t>(i); };
    std::vector<float> column(marked.size(), most);
    for (int i = 0; i < nx; ++i)
    {
        float cells = most;
        for (int j = 0; j < nz; ++j)
        {
            cells = marked[at(i, j)] ? 0.0f : cells + 1.0f;
            column[at(i, j)] = cells;
        }
        cells = most;
        for (int j = nz - 1; j >= 0; --j)
        {
            cells = marked[at(i, j)] ? 0.0f : cells + 1.0f;
            column[at(i, j)] = std::min(column[at(i, j)], cells);
        }
    }
    std::vector<float> out(marked.size(), most);
    for (int j = 0; j < nz; ++j)
    {
        for (int i = 0; i < nx; ++i)
        {
            float least = most * most;
            for (int k = 0; k < nx; ++k)
            {
                const float across = static_cast<float>(k - i);
                const float down = column[at(k, j)];
                least = std::min(least, across * across + down * down);
            }
            out[at(i, j)] = std::sqrt(least);
        }
    }
    return out;
}

/// The distances of `shore` without its mole, in the same steps: the core of the island is the land at least kMoleReach from
/// the water, and the island lies kMoleReach round that core. Where that is clearly farther than the map says, the map's
/// coast is the mole and the island's distance takes its place; everywhere else the map's own number is kept.
inline std::vector<std::uint8_t> IslandDistances(const ShoreMap& shore)
{
    std::vector<std::uint8_t> island = shore.distances;
    if (!shore.Valid())
    {
        return island;
    }
    std::vector<bool> marked(island.size());
    for (std::size_t i = 0; i < island.size(); ++i)
    {
        marked[i] = island[i] != 0; // the water
    }
    const std::vector<float> toWater = CellsToMarked(marked, shore.nx, shore.nz);
    for (std::size_t i = 0; i < island.size(); ++i)
    {
        marked[i] = toWater[i] * shore.texel > kMoleReach; // the core
    }
    const std::vector<float> toCore = CellsToMarked(marked, shore.nx, shore.nz);
    for (std::size_t i = 0; i < island.size(); ++i)
    {
        const float metres = toCore[i] * shore.texel - kMoleReach;
        if (metres > static_cast<float>(island[i]) * shore.step + kMoleSure)
        {
            island[i] = static_cast<std::uint8_t>(std::min(std::round(metres / shore.step), 255.0f));
        }
    }
    return island;
}

} // namespace dl
