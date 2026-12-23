// TownEffects.h - the two effects of the town loop that are drawn as objects: the sea round the eye and the ring that
// marks a return after a fall.
// Sea:       one grid before the storm and one after it (render/MeshData.h MakeSeaGrid, finer near its middle), centred under the eye and wider
//            than the far plane; past its square and the far plane the sky's pass draws the sea on to the horizon with the
//            grid's own shading (shaders/seawaves.hlsli SeaGridHolds, water.hlsli SeaShade), so the sea has no edge. The
//            waves move its vertices (shaders/seawaves.hlsli, scene::kMatSea). The waves are a function of the place in the world, so the grid moving under the eye (in
//            steps of kSeaSnap) does not slide them.
// Ring:      a flat torus that spreads on the floor for kRespawnRingSeconds after the body came back to the last place
//            it stood on.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_effects.cpp).
// UNITS: metres, seconds.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/SceneData.h"

#include <cmath>

namespace dl::town
{

inline constexpr float kViewDistance =
    300.0f; ///< UNITS: metres: the far plane (render/Projection.h) must not be beyond it
/// UNITS: metres: half the side of the sea plane. KEEP IN SYNC: shaders/seawaves.hlsli SEA_HALF (tests/test_style.cpp)
inline constexpr float kSeaHalf = kViewDistance + 60.0f;
/// UNITS: metres: the plane moves in steps of this. KEEP IN SYNC: shaders/seawaves.hlsli SEA_SNAP
inline constexpr float kSeaSnap = 20.0f;
inline constexpr float kSinkSeconds = 0.55f;             ///< UNITS: seconds a body sinks in water before it comes back
inline constexpr float kRespawnRingSeconds = 0.8f;       ///< UNITS: seconds the ring of a return lasts

/// Adds the sea at `level` (metres), as far as the eye can see on every side (the island has sea all round), to
/// out[count ..). Returns the new count. Its colours are the set of light's (shaders/reflect.hlsli SeaBody).
inline int AddSea(const Vec3& eye, scene::SceneObject* out, int count, int capacity, float level)
{
    const float cx = kSeaSnap * std::floor(eye.x / kSeaSnap + 0.5f);
    const float cz = kSeaSnap * std::floor(eye.z / kSeaSnap + 0.5f);
    const unsigned masks[2] = {scene::kIntact, scene::kStorm};
    for (int k = 0; k < 2 && out != nullptr && count >= 0 && count < capacity; ++k)
    {
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::SeaGrid; // in metres: the world matrix only moves it
        o.position[0] = cx;
        o.position[1] = level;
        o.position[2] = cz;
        o.scale[0] = 1.0f;
        o.scale[1] = 1.0f;
        o.scale[2] = 1.0f;
        o.shineStrength = 0.6f;
        o.shininess = 60.0f;
        o.checker = scene::kMatSea; // drawn as the sea: swells, the sky in it
        o.glow = 1.0f;              // (water: how opaque)
        o.states = masks[k];
        out[count++] = o;
    }
    return count;
}

/// Adds, for kRespawnRingSeconds after a return (`since` >= 0), a ring that spreads on the floor from `at`.
inline int AddRespawnRing(const Vec3& at, float since, scene::SceneObject* out, int count, int capacity)
{
    if (out == nullptr || count < 0 || count >= capacity || since < 0.0f || since >= kRespawnRingSeconds)
    {
        return count;
    }
    const float t = since / kRespawnRingSeconds;
    scene::SceneObject o{};
    o.shape = scene::ShapeKind::Torus;
    o.position[0] = at.x;
    o.position[1] = at.y + 0.1f;
    o.position[2] = at.z;
    o.scale[0] = 0.6f + 4.0f * t;
    o.scale[1] = 0.15f;
    o.scale[2] = 0.6f + 4.0f * t;
    o.colorSrgb[0] = 0.85f;
    o.colorSrgb[1] = 0.80f;
    o.colorSrgb[2] = 1.00f;
    o.glow = 1.2f * (1.0f - t);
    o.states = scene::kAllStates;
    out[count++] = o;
    return count;
}

} // namespace dl::town
