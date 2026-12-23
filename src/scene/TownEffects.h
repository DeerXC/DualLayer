// TownEffects.h - what the town loop draws as objects of its own: the sea round the eye, the ring that marks a return
// after a fall, a line of bunting and the placeholder of a person.
// Sea:       one grid before the storm and one after it (render/MeshData.h MakeSeaGrid, finer near its middle), centred under the eye and wider
//            than the far plane; past its square and the far plane the sky's pass draws the sea on to the horizon with the
//            grid's own shading (shaders/seawaves.hlsli SeaGridHolds, water.hlsli SeaShade), so the sea has no edge. The
//            waves move its vertices (shaders/seawaves.hlsli, scene::kMatSea). The waves are a function of the place in the world, so the grid moving under the eye (in
//            steps of kSeaSnap) does not slide them.
// Ring:      a flat torus that spreads on the floor for kRespawnRingSeconds after the body came back to the last place
//            it stood on.
// Bunting:   a line of flags between two ends (scene/Ties.h), built every frame.
// Person:    a cloak, a head and a nose: the placeholder of a person who talks, until the characters are made.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_effects.cpp).
// UNITS: metres, seconds.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/SceneData.h"

#include <algorithm>
#include <cmath>
#include <iterator>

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

/// The placeholder of a person at `feet`, the head turned to `headYaw` (the nose shows where), `height` metres tall, in the prop
/// states `states`. Returns the new count.
inline int AddPerson(const Vec3& feet, float headYaw, float height, const float (&color)[3], unsigned states,
                     scene::SceneObject* out, int count, int capacity)
{
    constexpr float kHead = 0.24f; // UNITS: metres
    if (count + 3 > capacity)
    {
        return count;
    }
    const float body = height - kHead;
    scene::SceneObject cloak{};
    cloak.shape = scene::ShapeKind::Cylinder;
    cloak.position[0] = feet.x;
    cloak.position[1] = feet.y + 0.5f * body;
    cloak.position[2] = feet.z;
    cloak.scale[0] = cloak.scale[2] = 0.42f;
    cloak.scale[1] = body;
    std::copy(std::begin(color), std::end(color), cloak.colorSrgb);
    cloak.states = states;
    scene::SceneObject head = cloak;
    head.shape = scene::ShapeKind::Sphere;
    head.position[1] = feet.y + body + 0.5f * kHead;
    head.scale[0] = head.scale[1] = head.scale[2] = kHead;
    head.colorSrgb[0] = 0.86f;
    head.colorSrgb[1] = 0.70f;
    head.colorSrgb[2] = 0.58f;
    scene::SceneObject nose = head;
    nose.shape = scene::ShapeKind::Cube;
    nose.position[0] += 0.5f * kHead * std::sin(headYaw);
    nose.position[2] += 0.5f * kHead * std::cos(headYaw);
    nose.scale[0] = nose.scale[1] = 0.035f;
    nose.scale[2] = 0.06f;
    nose.yaw = headYaw;
    out[count++] = cloak;
    out[count++] = head;
    out[count++] = nose;
    return count;
}

/// A line of bunting from `from` to `to`: a rope that sags, with a flag every kFlagGap metres that turns a little in the wind at
/// `seconds`; drawn in the prop states `states`. Built every frame from its two ends, as one of them can be in her hand.
/// Returns the new count.
inline int AddBunting(const Vec3& from, const Vec3& to, unsigned states, float seconds, scene::SceneObject* out, int count, int capacity)
{
    constexpr float kFlagGap = 0.45f; // UNITS: metres
    constexpr float kSag = 0.07f;     // the dip in the middle, a part of the length
    constexpr float kFlags[3][3] = {{0.78f, 0.22f, 0.20f}, {0.86f, 0.66f, 0.24f}, {0.30f, 0.46f, 0.68f}}; // art/market/hall.py FLAGS
    const float dx = to.x - from.x;
    const float dy = to.y - from.y;
    const float dz = to.z - from.z;
    const float length = std::sqrt(dx * dx + dy * dy + dz * dz);
    const int pieces = std::clamp(static_cast<int>(length / kFlagGap), 1, 60);
    const auto at = [&](int k) // a parabola: for a small sag the same curve as a hanging rope
    {
        const float t = static_cast<float>(k) / static_cast<float>(pieces);
        return Vec3{from.x + dx * t, from.y + dy * t - 4.0f * kSag * length * t * (1.0f - t), from.z + dz * t};
    };
    for (int k = 0; k < pieces && count + 2 <= capacity; ++k)
    {
        const Vec3 a = at(k);
        const Vec3 b = at(k + 1);
        const float x = b.x - a.x;
        const float y = b.y - a.y;
        const float z = b.z - a.z;
        const float piece = std::max(std::sqrt(x * x + y * y + z * z), 1.0e-4f);
        scene::SceneObject rope{};
        rope.shape = scene::ShapeKind::Cube;
        rope.position[0] = 0.5f * (a.x + b.x);
        rope.position[1] = 0.5f * (a.y + b.y);
        rope.position[2] = 0.5f * (a.z + b.z);
        rope.scale[0] = rope.scale[1] = 0.018f;
        rope.scale[2] = piece;
        rope.tilt = -std::asin(y / piece); // a positive tilt turns +z down
        rope.yaw = std::atan2(x, z);
        rope.colorSrgb[0] = 0.62f;
        rope.colorSrgb[1] = 0.54f;
        rope.colorSrgb[2] = 0.42f;
        rope.states = states;
        out[count++] = rope;

        scene::SceneObject flag = rope;
        flag.position[1] -= 0.14f;
        flag.scale[0] = 0.012f;
        flag.scale[1] = 0.26f;
        flag.scale[2] = 0.22f;
        flag.tilt = 0.0f;
        flag.yaw += 0.35f * std::sin(2.6f * seconds + 1.7f * static_cast<float>(k));
        for (int c = 0; c < 3; ++c)
        {
            flag.colorSrgb[c] = kFlags[k % 3][c];
        }
        out[count++] = flag;
    }
    return count;
}

} // namespace dl::town
