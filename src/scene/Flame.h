// Flame.h - the guidance of the lantern: embers that drift toward what the player is looking for (docs/DESIGN.md 10.3).
// Why:      help is an object of the world and not a layer on the screen: the lantern is the compass. A small ember
//           stays over the lantern; a few more come off it and drift away on the side of the goal, and the longer the
//           player goes without progress, the further they reach and the more of them there are. (The flame that leaned
//           over the lantern until 2026-11-30 read as a white blade standing on it, and is gone.)
// Drawn:    six small glowing balls: the one ember that stays and five that rise, drift toward (sin yaw, cos yaw) as
//           far as `tilt` says and go out.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_guidance.cpp).
// UNITS:    metres, radians, seconds. Space: left-handed, +Y up.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/SceneData.h"

#include <cmath>

namespace dl::town
{

inline constexpr float kFlameLength = 0.34f; ///< UNITS: metres: how far above the base the embers rise at most
// UNITS: metres: how far toward the goal they drift at the strongest lean
inline constexpr float kFlameReach = 1.0f;
inline constexpr float kFlameMaxTilt = 0.70f; ///< radians: the lean (scene/Guidance.h) that is the strongest
inline constexpr int kFlameObjects = 6;      ///< the ember that stays and five that drift

struct Flame
{
    bool on = false;     ///< false: nothing is drawn (the guidance is off)
    float yaw = 0.0f;    ///< the bearing it leans toward: (sin yaw, cos yaw) on the ground plane
    float tilt = 0.0f;   ///< radians from upright: how far the embers reach
    float sparks = 0.0f; ///< 0 .. 1: how restless it is (how many embers)
};

/// The direction of the axis of the stream: the way the embers lean, by `tilt` toward `yaw`.
inline Vec3 FlameAxis(const Flame& f)
{
    const float s = std::sin(f.tilt);
    return {s * std::sin(f.yaw), std::cos(f.tilt), s * std::cos(f.yaw)};
}

/// Adds the embers over `base` (the top of the lantern). Returns the new count; nothing for a flame that is off or a
/// table without room for kFlameObjects.
inline int AddFlame(scene::SceneObject* out, int count, int capacity, const Vec3& base, const Flame& f, float seconds)
{
    if (!f.on || out == nullptr || count < 0 || capacity - count < kFlameObjects)
    {
        return count;
    }
    const float lean = std::fmin(1.0f, std::fmax(0.0f, f.tilt / kFlameMaxTilt));
    const float restless = std::fmin(1.0f, std::fmax(0.0f, f.sparks));
    const float sx = std::sin(f.yaw);
    const float sz = std::cos(f.yaw);
    const auto ember = [&](float x, float y, float z, float size, float glow)
    {
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Sphere;
        o.position[0] = x;
        o.position[1] = y;
        o.position[2] = z;
        o.scale[0] = o.scale[2] = size;
        o.scale[1] = size * 1.25f; // a little longer than wide: a drop
        o.colorSrgb[0] = 1.0f;
        o.colorSrgb[1] = 0.74f;
        o.colorSrgb[2] = 0.36f;
        o.glow = glow;
        o.layerMask = scene::kLayerBoth;
        out[count++] = o;
    };
    // the one that stays: it breathes
    ember(base.x, base.y + 0.06f, base.z, 0.055f + 0.008f * std::sin(seconds * 3.1f), 1.6f);
    // the others: each is born at the lantern, rises and drifts toward the goal, and goes out. A calm lantern lets only
    // a few go
    for (int k = 0; k < 5; ++k)
    {
        float phase = seconds * (0.40f + 0.25f * restless) + static_cast<float>(k) / 5.0f;
        phase -= std::floor(phase);
        const bool shown = static_cast<float>(k) < 1.5f + 3.5f * restless;
        const float fade = 1.0f - phase;
        // not shown: too small to see
        const float size = shown ? 0.058f * (0.35f + 0.65f * fade) * (0.60f + 0.40f * lean) : 0.0001f;
        const float ahead = 0.04f + kFlameReach * lean * phase;
        const float wobble = 0.03f * std::sin(seconds * 2.3f + 2.1f * static_cast<float>(k));
        const float rise =
            kFlameLength * (0.30f + 0.70f * std::sin(1.5707963f * phase)) * (1.0f - 0.45f * lean * phase);
        ember(base.x + sx * ahead + sz * wobble, base.y + 0.08f + rise, base.z + sz * ahead - sx * wobble, size, 1.9f);
    }
    return count;
}

} // namespace dl::town
