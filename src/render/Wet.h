// Wet.h - how wet a figure is (docs/DESIGN.md 6.7): one number 0 .. 1 for each figure, taken up in the rain and given back
// under a roof, and what the wet does to each kind of surface ([wet] of the config).
// Why:   the rain of the storm night fell on the ground and the walls and left the people dry.
// Rules: the wet belongs to the moment it fell in. A switch to another moment shows a figure as she would be if she had stood
//        there all along (Settled): nothing is carried from one moment into another.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_mtoon.cpp).
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace dl
{

/// What a material is made of, for the rain: the cooker reads it from the material's name (tools/skin/cook.py finish_of).
enum class Finish : std::uint8_t
{
    Cloth,
    Skin,
    Hair,
    Leather ///< the shoes, the camera and its strap
};
inline constexpr int kFinishes = 4;

/// One kind of surface when it is wet through; all of it is blended in by the wet.
struct WetFinish
{
    float dark;  ///< 0 .. 1: its colour times this
    float gloss; ///< 0 ..: the strength of the highlight of the film on it
    float power; ///< how thin that highlight is
};

/// [wet] of the config. WHY so little darkening: a figure that turns dark in the rain leaves the picture; the drops say it.
struct WetLook
{
    float amount = 1.0f;       ///< 0 .. 1: the master of it: 0, everybody stays dry
    float soakSeconds = 10.0f; ///< UNITS: seconds in the full rain until the wet is there (63 % of it)
    float drySeconds = 45.0f;  ///< UNITS: seconds under a roof until it is gone (63 % of it)
    WetFinish finish[kFinishes] = {{0.88f, 0.05f, 14.0f}, {1.0f, 0.10f, 40.0f}, {0.92f, 0.12f, 28.0f}, {0.95f, 0.55f, 90.0f}};
    bool beads = true; ///< the drops themselves, near by; not at low quality (render/QualitySettings.h)
};

/// Where the wet of a figure ends up in `rain` (0 .. 1, LightingSet rain): that much of it, none under a roof.
inline float SettledWet(float rain, bool roofed)
{
    return roofed ? 0.0f : std::clamp(rain, 0.0f, 1.0f);
}

/// The wet after `dt` seconds more: it goes toward SettledWet, faster up than down.
inline float SoakedWet(float wet, float rain, bool roofed, float dt, const WetLook& look)
{
    const float to = SettledWet(rain, roofed);
    const float seconds = std::max(to > wet ? look.soakSeconds : look.drySeconds, 0.01f);
    const float now = to + (wet - to) * std::exp(-std::max(dt, 0.0f) / seconds);
    return std::abs(now - to) < 0.004f ? to : now; // dry is 0: the shader skips the wet then
}

} // namespace dl
