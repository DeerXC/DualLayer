#pragma once

// SeaEnergy.h - the light of the glowing sea as an energy that lives on the water (docs/DESIGN.md 6.6, shaders/seaenergy.hlsl).
// What:    a texture of half floats over the map of the shore (render/ShoreMap.h), kSeaEnergyPerShoreTexel texels to each of
//          the map's, holds how much light each piece of water gives. Every frame one full-screen pass reads the last frame's
//          texture and writes the other (two textures take turns: ping-pong, as a pass cannot read the target it writes): the old
//          energy fades by SeaEnergyKeep, drifts a little with the swell and spreads to its neighbours, and the stamps of this
//          frame are added (the waves that break on the coast, the traveller in the water: shaders/seaglow.hlsli). The water reads
//          the texture and turns the energy into colour; nothing glows where nothing stirred the water.
// Place:   the texture lies still over the island: the coast, where every stamp falls, is inside the map with open sea round it,
//          so the energy has no edge that could be seen, wherever the eye is. The rare crests breaking on the open sea need no
//          history and are drawn by the water itself (seaglow.hlsli SeaRollers, SeaCaps), out to the horizon.
// Why:     a glow that is a function of the place and the time only (C8) lit calm water and had no history; a stamp that fades
//          leaves a trail behind its cause and dies within about a second, as the light of the plankton does.
// Plain data, no Direct3D: tested without a window (tests/test_style.cpp).
// UNITS: metres, seconds. Space: the game's, x east, z north; the texture's rows run from the map's south edge, as the map's.
#include "render/ShoreMap.h"

#include <algorithm>
#include <cmath>

namespace dl
{

inline constexpr int kSeaEnergyPerShoreTexel = 2; ///< texels of the energy along a texel of the map of the shore (0.25 m to its 0.5 m)

/// The grid of the energy over the map of the shore `shore`: as many texels as the map's times kSeaEnergyPerShoreTexel each way,
/// over the same ground.
struct SeaEnergyGrid
{
    int nx = 0;
    int nz = 0;
    float texel = 0.0f; ///< UNITS: metres: a texel's side
};

inline SeaEnergyGrid SeaEnergyGridOf(const ShoreMap& shore)
{
    return {shore.nx * kSeaEnergyPerShoreTexel, shore.nz * kSeaEnergyPerShoreTexel,
            shore.texel / static_cast<float>(kSeaEnergyPerShoreTexel)};
}

/// The part of the energy left after `dt` seconds when it fades by e over `fadeSeconds`: exp(-dt / fade). Multiplied once a frame,
/// the parts of the frames of one second make exp(-1 / fade) whatever the frame rate.
inline float SeaEnergyKeep(float dt, float fadeSeconds)
{
    return std::exp(-std::max(dt, 0.0f) / std::max(fadeSeconds, 0.01f));
}

inline constexpr float kSeaStirWade = 1.2f;   ///< energy a second at the feet while the traveller stands in the water ...
inline constexpr float kSeaStirStride = 1.6f; ///< ... and more for each metre a second of walking there
inline constexpr float kSeaStirPlunge = 1.5f; ///< energy at once where the feet go into the water
inline constexpr float kSeaStirDeep = 1.5f;   ///< UNITS: metres: feet deeper than this under the surface stir no light at the top

/// True when feet at the height `feetY` are in the sea whose surface is at `seaLevel` (and not so deep that the light is lost).
inline bool SeaStirIn(float feetY, float seaLevel)
{
    return feetY < seaLevel && feetY > seaLevel - kSeaStirDeep;
}

/// The energy the traveller adds at the feet this frame (shaders/seaglow.hlsli SeaStir): standing in the water a little, walking more
/// (`speed` metres a second over the ground), and a burst where the feet go in (`wasIn`: they were in the frame before). Nothing out
/// of the water.
inline float SeaStirEnergy(float feetY, float seaLevel, float speed, float dt, bool wasIn)
{
    if (!SeaStirIn(feetY, seaLevel))
    {
        return 0.0f;
    }
    return (kSeaStirWade + kSeaStirStride * std::max(speed, 0.0f)) * std::max(dt, 0.0f) + (wasIn ? 0.0f : kSeaStirPlunge);
}

} // namespace dl
