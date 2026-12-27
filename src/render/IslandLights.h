// IslandLights.h - the lights of the island going out (docs/DESIGN.md 5.1 beat 4, 6.11): one number says how far, and each
// light has a moment on it.
// The number: 0 every light of the clear night is on, 1 they are out; the caller moves it (Models::SetLightsOut), nothing here
//             runs by itself. It counts for the props of the festival too in the light of the storm; at noon kLightsDay, elsewhere kLightsOn.
// The moment: from the height of a light (OutMoment): the summit first, the quay last, so the dark runs down the island
//             quarter by quarter; within a quarter each light has a draw of its own, so they leave one by one.
// The sail:   the lights of the festival's stage are none of the island's: they have a number of their own (Models::SetSailLight), and burn
//             on over the dark quay until the surge.
// Who reads:  the lamps and their halos (render/Lights.h SelectLamps, scene/Lamps.h), and the shader for the glass of the
//             lamps and the windows (shaders/lighting.hlsli LightLeft, the moment in the vertices: scene/Lamps.h TimeLights).
// Plain maths, no Windows, no Direct3D: tested without a window (tests/test_lighting.cpp).
#pragma once

#include <algorithm>

namespace dl
{
inline constexpr float kLightsOn = -1.0f; ///< the number of a set of light whose lamps do not go out
inline constexpr float kNeverOut = 2.0f;  ///< the moment of a light that stays (the church, the office's radio)
inline constexpr float kLightsDay = 3.0f; ///< the number at noon: no light burns, not even those that stay. WHY: the lamps gave no light by day, but their glass shone
inline constexpr float kSailMoment = 4.0f; ///< in the place of a moment: a light of the festival's stage (LampLeft). KEEP IN SYNC: SAIL_MOMENT, shaders/lighting.hlsli
inline constexpr float kOutBefore = 0.0f; ///< the moment of a lamp that is out on the clear night from the start
inline constexpr float kOutFirst = 0.1f;  ///< the moment of the summit's first light; the quay's last is 1. TUNE
inline constexpr float kOutSpread = 0.3f; ///< the part of the way over which the lights of one height leave. TUNE
inline constexpr float kOutFade = 0.06f;  ///< the part of the way a light takes to go out. KEEP IN SYNC: OUT_FADE, shaders/lighting.hlsli
inline constexpr float kOutTop = 45.0f;   ///< UNITS: metres over the sea: lights from here up leave first (the summit's houses)

/// The moment of the light at `height` metres over the sea whose draw is `draw` (0 .. 1): kOutFirst .. 1.
inline float OutMoment(float height, float draw)
{
    const float down = 1.0f - std::clamp(height / kOutTop, 0.0f, 1.0f);
    return kOutFirst + (1.0f - kOutFirst) * ((1.0f - kOutSpread) * down + kOutSpread * std::clamp(draw, 0.0f, 1.0f));
}

/// The part of its light a light of the moment `moment` has when the number is `out`: 1 before it, 0 from it on.
/// KEEP IN SYNC: LightLeft in shaders/lighting.hlsli.
inline float LightLeft(float moment, float out)
{
    const float t = std::clamp((out - moment + kOutFade) / kOutFade, 0.0f, 1.0f);
    return 1.0f - t * t * (3.0f - 2.0f * t);
}

/// The same for a lamp or its glass: a light of the festival's stage has the share `sail` (0 .. 1), whatever the island does.
/// KEEP IN SYNC: LampLeft in shaders/lighting.hlsli.
inline float LampLeft(float moment, float out, float sail)
{
    return moment < kSailMoment - 1.0f ? LightLeft(moment, out) : sail;
}
} // namespace dl
