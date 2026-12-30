// Wind.h - the gusts of the island on the processor (docs/DESIGN.md 6.13, The wind): for what is posed there and not in a vertex shader, the washing (scene/Washing.h) and what
//          lies about and is light (scene/LeftThings.h).
// Field:   the one of shaders/wind.hlsli, line for line: how strong the wind is at a place at a moment. So a shirt lifts with the gust that has just bent the grass before it.
// Same:    the corners of the noise come from whole numbers, which both processors mix alike; tests/test_plants.cpp holds the two copies together. KEEP IN SYNC: WIND_... there.
// Rejected: a gust for each kind of thing, as the washing had: it blew at another time and to another side than the wind in the grass under it.
// Plain C++, no Windows: tested without a window. UNITS: metres, seconds, radians.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace dl::wind
{

inline constexpr float kGustLong = 16.0f; ///< UNITS: metres: a gust along the wind ...
inline constexpr float kGustWide = 26.0f; ///< ... and across it
inline constexpr float kGustSpeed = 7.0f; ///< UNITS: metres a second
inline constexpr float kLull = 0.75f;     ///< the part of the storm that blows between its gusts ...
inline constexpr float kLullLight = 0.25f; ///< ... and of a wind up to kLight
inline constexpr float kLight = 0.45f;
inline constexpr float kCrest = 1.35f; ///< the top of a gust of such a wind, in parts of its strength; the storm's is 1
inline constexpr float kFront = 0.70f; ///< a gust rises in this part of the time it takes to die away

inline float Smooth(float a, float b, float x)
{
    const float t = std::clamp((x - a) / (b - a), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// The number of a corner of the noise, 0 .. 1.
inline float Corner(float x, float z)
{
    std::uint32_t h = static_cast<std::uint32_t>(static_cast<std::int32_t>(x)) * 0x9E3779B1u + static_cast<std::uint32_t>(static_cast<std::int32_t>(z)) * 0x85EBCA77u;
    h = (h ^ (h >> 15u)) * 0x2C1B3C6Du;
    h = (h ^ (h >> 12u)) * 0x297A2D39u;
    return static_cast<float>((h ^ (h >> 15u)) & 0xFFFFu) / 65535.0f;
}

/// The gust at the place (x, z) at the time t, 0 a lull .. 1 its top; `heading`: the bearing it runs toward, from +z toward +x.
inline float Gust(float x, float z, float t, float heading)
{
    const float along = x * std::sin(heading) + z * std::cos(heading);
    const float across = x * std::cos(heading) - z * std::sin(heading);
    const float a = (along - kGustSpeed * t) / kGustLong + 0.22f * std::sin(0.19f * across);
    const float b = across / kGustWide;
    const float ia = std::floor(a);
    const float ib = std::floor(b);
    const float side = Smooth(0.0f, 1.0f, b - ib);
    const float behind = std::lerp(Corner(ia, ib), Corner(ia, ib + 1.0f), side);
    const float ahead = std::lerp(Corner(ia + 1.0f, ib), Corner(ia + 1.0f, ib + 1.0f), side);
    const float gust = std::lerp(behind, ahead, Smooth(behind > ahead ? 1.0f - kFront : 0.0f, 1.0f, a - ia));
    return Smooth(0.35f, 0.75f, gust);
}

/// The wind over the island at a moment, as the set of light has it (render/LightingSet.h wind, windStrength).
struct Air
{
    float strength = 0.0f;
    float heading = 0.0f; ///< UNITS: radians from +z toward +x: where it goes
    float seconds = 0.0f; ///< UNITS: seconds, of the clock of the shaders (Models::Time)

    /// At the place (x, z): between the lull and the top of a gust.
    float At(float x, float z) const
    {
        const float storm = Smooth(kLight, 1.0f, strength);
        return strength * std::lerp(std::lerp(kLullLight, kLull, storm), std::lerp(kCrest, 1.0f, storm), Gust(x, z, seconds, heading));
    }
};

} // namespace dl::wind
