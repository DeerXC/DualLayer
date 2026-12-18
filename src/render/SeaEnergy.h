#pragma once

// SeaEnergy.h - the light of the glowing sea as an energy that lives on the water (docs/DESIGN.md 6.6, shaders/seaenergy.hlsl).
// What:    a texture of kSeaEnergyTexels^2 half floats over kSeaEnergyMetres of the sea round the eye holds how much light each
//          piece of water gives. Every frame one full-screen pass reads the last frame's texture and writes the other (two
//          textures take turns: ping-pong, as a pass cannot read the target it writes): the old energy fades by SeaEnergyKeep,
//          drifts a little with the swell and spreads to its neighbours, and the stamps of this frame are added (the waves that
//          break on the coast, rare crests on the open sea, the traveller in the water: shaders/seaglow.hlsli). The water reads
//          the texture and turns the energy into colour; nothing glows where nothing stirred the water.
// Window:  the texture follows the eye in whole texels (SnapSeaWindow), so a texel keeps its piece of water and the pass reads the
//          old energy back by a whole shift: a move of half a texel would blur it a little more every frame.
// Why:     a glow that is a function of the place and the time only (C8) lit calm water and had no history; a stamp that fades
//          leaves a trail behind its cause and dies within about a second, as the light of the plankton does.
// Plain data, no Direct3D: tested without a window (tests/test_style.cpp).
// UNITS: metres, seconds. Space: the game's, x east, z north; the texture's rows run from the window's south edge.
#include <algorithm>
#include <cmath>

namespace dl
{

inline constexpr int kSeaEnergyTexels = 512;      ///< the texture's side in texels
inline constexpr float kSeaEnergyMetres = 120.0f; ///< UNITS: metres: the side of the sea it covers (a texel is 0.234375 m)

/// The south-west corner of the window (metres).
struct SeaWindow
{
    float x0 = 0.0f;
    float z0 = 0.0f;
};

/// The window round the eye at (x, z): centred on it, its corner on the grid of texels (a texel's side is a binary fraction of a
/// metre, so the corner is exact).
inline SeaWindow SnapSeaWindow(float x, float z)
{
    const float texel = kSeaEnergyMetres / static_cast<float>(kSeaEnergyTexels);
    const float half = kSeaEnergyMetres * 0.5f;
    return {std::floor(x / texel) * texel - half, std::floor(z / texel) * texel - half};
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
