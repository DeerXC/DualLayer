// Swell.h - where the everyday swell carries a point of a boat, on the CPU: what the shader does to the vertices of the boat
// (shaders/surge.hlsli SwellRide, shaders/models.hlsl RideSurge), for the lamp that burns on its mast (docs/DESIGN.md 6.13).
// KEEP IN SYNC with shaders/seawaves.hlsli kSeaWaves and SeaMove and with SURGE_HULL and SURGE_ROLLS: tests/test_sea.cpp runs both and compares.
#pragma once

#include "scene/TownTypes.h"

#include <cmath>
#include <vector>

namespace dl::town
{
/// The swell of a set of light: LightingSet::swell.
struct Swell
{
    float height = 0.0f;  ///< UNITS: metres
    float length = 24.0f; ///< UNITS: metres
    float heading = 0.0f; ///< UNITS: radians from +z toward +x
};

/// How high the sea stands at (x, z) at the time t (seconds): four waves, the swell and three shorter ones as parts of it.
inline float SwellHeight(float x, float z, float t, const Swell& sea)
{
    struct Wave
    {
        float length;
        float turn;
        float height;
    };
    constexpr Wave kWaves[] = {{1.0f, 0.0f, 1.0f}, {0.61f, 0.49f, 0.45f}, {0.37f, -0.58f, 0.25f}, {0.23f, 0.21f, 0.12f}};
    float height = 0.0f;
    for (const Wave& w : kWaves)
    {
        const float a = sea.heading + w.turn;
        const float k = 6.2831853f / std::fmax(sea.length * w.length, 0.1f);
        height += sea.height * w.height * std::sin(k * (std::sin(a) * x + std::cos(a) * z) - t * std::sqrt(9.81f * k));
    }
    return height;
}

/// The boat that takes all of the swell whose middle lies nearest to (x, z), nullptr: none. WHY not TownData::BoatAt: at the quay a boat of the day and one
/// that was called back in the storm night have their polygons over the same water.
inline const Afloat* MooredNear(const std::vector<Afloat>& boats, float x, float z)
{
    const Afloat* nearest = nullptr;
    for (const Afloat& boat : boats)
    {
        if (!boat.Rope() && boat.share == 1.0f && (nearest == nullptr || std::hypot(boat.x - x, boat.z - z) < std::hypot(nearest->x - x, nearest->z - z)))
        {
            nearest = &boat;
        }
    }
    return nearest;
}

/// `p`, a point of `boat` at rest, where the swell has it at the time t: the boat turns about the middle of its waterline until its up stands on the
/// slope of the water, then it is lifted.
inline Vec3 OnTheSwell(const Vec3& p, const Afloat& boat, float t, const Swell& sea)
{
    constexpr float kHull = 1.6f;  // UNITS: metres: SURGE_HULL
    constexpr float kRolls = 2.1f; // SURGE_ROLLS
    const float share = boat.ShareAt(p.x, p.z);
    const float east = SwellHeight(boat.x + kHull, boat.z, t, sea);
    const float west = SwellHeight(boat.x - kHull, boat.z, t, sea);
    const float north = SwellHeight(boat.x, boat.z + kHull, t, sea);
    const float south = SwellHeight(boat.x, boat.z - kHull, t, sea);
    const float lift = share * 0.25f * (east + west + north + south);
    const float sx = share * kRolls * (east - west) / (2.0f * kHull);
    const float sz = share * kRolls * (north - south) / (2.0f * kHull);
    const float steep = std::sqrt(sx * sx + 1.0f + sz * sz);
    const Vec3 up{-sx / steep, 1.0f / steep, -sz / steep};
    const Vec3 axis{up.z, 0.0f, -up.x};
    const Vec3 from{p.x - boat.x, p.y, p.z - boat.z};
    const auto cross = [](const Vec3& a, const Vec3& b) { return Vec3{a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; };
    const Vec3 once = cross(axis, from);
    const Vec3 twice = cross(axis, once);
    const float part = 1.0f / (1.0f + up.y);
    return {p.x + once.x + part * twice.x, p.y + once.y + part * twice.y + lift, p.z + once.z + part * twice.z};
}
} // namespace dl::town
