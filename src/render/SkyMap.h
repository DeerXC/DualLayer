#pragma once

// SkyMap.h - the size of the map of the sky (docs/DESIGN.md 6.6, shaders/sky.hlsli SkyMapUv, render/ModelsSkyMap.cpp).
// What:    the sky over the horizon, drawn once a picture into a texture of half floats and averaged down into its mip chain;
//          the sea mirrors it, each pixel at the level whose texels are as wide as the rays its waves spread.
// Plain data, no Direct3D: tested without a window (tests/test_style.cpp).

namespace dl
{

inline constexpr int kSkyMapWidth = 1024; ///< texels round the horizon. KEEP IN SYNC: shaders/sky.hlsli SKY_MAP_WIDTH ...
inline constexpr int kSkyMapHeight = 256; ///< texels from the horizon up. KEEP IN SYNC: ... and SKY_MAP_HEIGHT
inline constexpr int kSkyMapLevels = 7;   ///< the whole map down to 16 x 4 texels: a texel of 22 degrees, wider than any sea's spread

} // namespace dl
