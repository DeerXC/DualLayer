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

} // namespace dl
