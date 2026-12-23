#pragma once

// ShoreMap.h - the distance of the sea from the coast, for the glow of the shore on the clear night (docs/DESIGN.md 6.6).
// Data:    written by the map tool into the town file (version 25, tools/map/dlt.py, tools/map/town shore_of: the
//          terrain's distance to the coast polygon or the mole in steps of island/land.py SHORE), read by scene/Town.h, uploaded by
//          render/ModelsMeshes.cpp SetShore as an R8_UNORM texture that the water reads filtered (a distance between two
//          texels is the mean of theirs).
// Why:     the glow of the shore is a band of the sea near the outline of the island and its mole. Measured from the depth of the picture
//          behind the water, the band widened at a grazing view and ringed every post and pile of the quay; the outline
//          drawn once does neither (posts are not in it) and holds still when the camera moves.
// Plain data, no Direct3D: tested without a window (tests/test_town.cpp).
// UNITS: metres. Space: the game's, x east, z north; the map's rows run from z0 north, each from x0 east.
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

} // namespace dl
