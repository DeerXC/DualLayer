#pragma once

// Breeze.h - the air round Nagi, for what of her swings (render/SpringBones.h SkinSpring::air; docs/DESIGN.md 6.7).
// Method: the wind of the moment ([light ...] wind and wind_strength, the same two numbers the plants and the sea have) as a speed,
//         with slow gusts and a quick ripple across it. Sines whose periods share no short multiple, so no beat repeats within a scene.
// Rejected: the field of gusts of the plants (shaders/wind.hlsli WindAt) read on the CPU: one figure in one place shows no travelling gust.
// UNITS: metres a second, seconds; the bearing in degrees from north (+z) toward east (+x), as in the config.
#include "scene/Camera.h"

#include <cmath>

namespace dl
{

inline constexpr float kFullWind = 14.0f; ///< UNITS: m/s of a wind of strength 1, the storm; the noon's 0.35 is then a sea breeze of 5. TUNE: 8 .. 18

inline Vec3 Breeze(float strength, float bearing, float seconds)
{
    const float gust = 0.60f + 0.25f * std::sin(0.83f * seconds) + 0.15f * std::sin(2.17f * seconds + 1.3f);
    const float ripple = 0.22f * std::sin(6.10f * seconds) * (0.6f + 0.4f * std::sin(1.31f * seconds));
    const float way = bearing * 0.01745329f;
    const float along = kFullWind * strength * (gust + 0.5f * ripple);
    const float across = kFullWind * strength * ripple;
    return {along * std::sin(way) + across * std::cos(way), 0.0f, along * std::cos(way) - across * std::sin(way)};
}

/// The same as it comes to somebody in wide clothes: no stronger than kOnClothes. WHY: the whole storm laid a sleeve over her hands, and
/// she stood there without them.
inline Vec3 OnClothes(const Vec3& wind)
{
    constexpr float kOnClothes = 8.0f; // UNITS: m/s. TUNE: 6 .. 9; at 13 a hand of three was covered
    const float speed = std::hypot(wind.x, wind.z);
    const float share = speed > kOnClothes ? kOnClothes / speed : 1.0f;
    return {wind.x * share, 0.0f, wind.z * share};
}

} // namespace dl
