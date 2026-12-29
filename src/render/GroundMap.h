#pragma once

// GroundMap.h - the map of the kinds of ground and how the terrain's shader draws it (docs/DESIGN.md 7.13).
// Data:    written by the map tool into the town file (version 18, tools/map/dlt.py, tools/map/island/ground.py kinds and
//          brushes), read by scene/Town.h, uploaded by render/ModelsMeshes.cpp SetGround: two bytes a texel, the number
//          of its kind and how far noise may move an edge there (its brush, in centimetres: the smallest of the kinds near
//          it; 128 more in the worn middle of a way, land.GROUND worn), and for each kind a colour before the storm and after it.
// Drawn:   shaders/ground.hlsli GroundAlbedo reads the four texels round a point (Load: a kind is a number, and the mean of
//          two numbers is a third kind, so the texture is never filtered) at a point moved by noise as far as the brush
//          there, weighs each kind as a bilinear filter would, and cuts a crisp line where the two heaviest kinds weigh
//          the same: the colour no longer depends on the mesh.
// Plain data, no Direct3D: tested without a window (tests/test_town.cpp).
// UNITS: metres. Space: the game's, x east, z north; the map's rows run from z0 north, each from x0 east.
#include <cstddef>
#include <cstdint>
#include <vector>

namespace dl
{

inline constexpr int kGroundKinds = 9;    ///< grass, rock, wall, sand, earth, paving, stair, quay, lane (tools/map/island/land.py GROUND)
inline constexpr int kGroundColours = 11; ///< the kinds, then the grass high on the island and the scrub

struct GroundMap
{
    float texel = 0.0f; ///< UNITS: metres, the side of a texel
    float x0 = 0.0f;    ///< the west edge of the map
    float z0 = 0.0f;    ///< the south edge of the map
    int nx = 0;
    int nz = 0;
    float colour[2][kGroundColours][3] = {}; ///< [moment][kind] sRGB
    float greyFrom = 0.0f;                   ///< UNITS: metres of height: the grass begins to grey here ...
    float greyTo = 0.0f;                     ///< ... and is grey here
    float scrubSize = 0.0f;                  ///< UNITS: metres: the size of a patch of scrub on the grass
    float scrubShare = 0.0f;                 ///< how much of the scrub's colour at the middle of a patch
    float brushWave = 0.0f;                  ///< UNITS: metres: the size of the lumps of the brush's noise
    float blend = 0.0f;                      ///< UNITS: metres: the width of the blend across an edge
    std::vector<std::uint8_t> texels;        ///< nx * nz pairs: the kind (under kGroundKinds), the brush (centimetres; + 128: worn)

    /// True when the town has a map of its ground (a town without one draws its terrain in its material's colour).
    bool Valid() const
    {
        return nx > 0 && nz > 0 && texel > 0.0f &&
               texels.size() == 2u * static_cast<std::size_t>(nx) * static_cast<std::size_t>(nz);
    }
};

} // namespace dl
