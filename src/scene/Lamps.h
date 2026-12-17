// Lamps.h - the lights of the town as the renderer wants them (render/Lights.h): the lamps of the harbour that the
// model writes into the town file, and the one that moves with the body: the torch of the traveller.
// Fixed:    TownLamps once; the renderer keeps them (Models::SetStaticLamps) and every frame chooses the nearest ones.
// Moving:   TorchLamp every frame (Models::SetMovingLamps).
// Halos:    AddHalos gives a soft glowing sphere (scene::kMatHalo) for every lamp near the camera, to be drawn over the
//           picture: a lit lamp is a light in the air as well as on the walls (docs/DESIGN.md 6.3).
// Colour:   the model gives sRGB, the renderer works in linear light: a lamp's colour is converted here and multiplied
//           by its strength.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_lighting.cpp).
// UNITS:    metres, seconds.
#pragma once

#include "render/Lights.h"
#include "render/StaticBatch.h"
#include "scene/Camera.h" // Vec3
#include "scene/SceneData.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <vector>

namespace dl::town
{
inline constexpr float kHaloReach = 80.0f; ///< UNITS: metres: a lamp farther than this from the camera has no halo
inline constexpr int kMaxHalos = 36;       ///< lamps that get halos in a frame (each in the moments it shines in)

// UNITS: metres across: the sphere the glow of a lamp of the town is drawn in. With a strength of 1 (the `halo` of a set
// of light, render/LightingSet.h) and a heart of 0.1 m (halo_core) the glow is seen to about 0.9 m from the lamp (a fiftieth of its colour),
// 1.8 m across: 0.1 to 0.15 of the picture's height (DESIGN 6.3) for a lamp 12 to 17 m from the camera, with the lens
// of 55 degrees. To tune by eye in Part C.
inline constexpr float kLampHalo = 2.4f;

// The torch of the traveller (docs/DESIGN.md 3.7): the light of the night, so it shines in B only. It is a point light
// until the small beam is made (the renderer has point lights only).
inline constexpr float kTorchRange = 9.0f;    ///< UNITS: metres the torch lights (its pool: [lighting] lamp_pool of it)
inline constexpr float kTorchStrength = 6.0f; ///< its strength (a lamp at a door is 10: spec.py DOOR_LAMPS)
inline constexpr float kTorchSrgb[3] = {1.0f, 0.92f, 0.80f}; ///< sRGB: a warm white

namespace lamps_detail
{
inline float Linear(float srgb)
{
    return batch_detail::SrgbToLinear(srgb);
}

inline float ToSrgb(float linear)
{
    const float c = std::clamp(linear, 0.0f, 1.0f);
    return c <= 0.0031308f ? c * 12.92f : 1.055f * std::pow(c, 1.0f / 2.4f) - 0.055f;
}
} // namespace lamps_detail

/// The lamps of the town file as point lights, their sRGB colour made linear and multiplied by their strength. A phase
/// of the flicker of its own for each, from where it stands.
inline std::vector<PointLight> TownLamps(const TownData& town)
{
    std::vector<PointLight> out;
    out.reserve(town.lamps.size());
    for (const Lamp& lamp : town.lamps)
    {
        PointLight l;
        l.pos[0] = lamp.at.x;
        l.pos[1] = lamp.at.y;
        l.pos[2] = lamp.at.z;
        l.range = lamp.range;
        for (int i = 0; i < 3; ++i)
        {
            l.color[i] = lamps_detail::Linear(lamp.color[i]) * lamp.intensity;
        }
        l.layers = lamp.worlds;
        l.flicker = lamp.flicker;
        l.phase = 6.2831853f * std::fmod(std::fabs(lamp.at.x * 12.9898f + lamp.at.z * 78.233f), 1.0f);
        l.halo = kLampHalo;
        out.push_back(l);
    }
    return out;
}

/// The lamp that moves, into `out` (cleared first): the torch at `hand`. No flicker; no halo (the bulb is small and near
/// the body).
inline void TorchLamp(const Vec3& hand, std::vector<PointLight>& out)
{
    out.clear();
    PointLight l;
    l.pos[0] = hand.x;
    l.pos[1] = hand.y;
    l.pos[2] = hand.z;
    l.range = kTorchRange;
    for (int i = 0; i < 3; ++i)
    {
        l.color[i] = lamps_detail::Linear(kTorchSrgb[i]) * kTorchStrength;
    }
    l.layers = scene::kLayerB;
    l.halo = 0.0f;
    out.push_back(l);
}

/// Adds a halo (a sphere of kMatHalo, its glow the strength, its shine strength the `core` in metres: shaders/atmosphere.hlsli
/// HaloPS) for each of the nearest lamps within kHaloReach of `eye`, once for every moment it shines in: A with
/// `strengthA`, B with `strengthB` (0 or less: none in that moment). Returns the new count.
inline int AddHalos(const std::vector<PointLight>& lamps, const float eye[3], float strengthA, float strengthB, float core,
                    float seconds, scene::SceneObject* out, int count, int capacity)
{
    if (out == nullptr || count < 0)
    {
        return count;
    }
    struct Pick
    {
        float d2;
        const PointLight* light;
    };
    static thread_local std::vector<Pick> picks;
    picks.clear();
    for (const PointLight& l : lamps)
    {
        const float dx = l.pos[0] - eye[0];
        const float dy = l.pos[1] - eye[1];
        const float dz = l.pos[2] - eye[2];
        const float d2 = dx * dx + dy * dy + dz * dz;
        if (l.halo > 0.0f && d2 < kHaloReach * kHaloReach)
        {
            picks.push_back({d2, &l});
        }
    }
    const std::size_t keep = std::min<std::size_t>(picks.size(), static_cast<std::size_t>(kMaxHalos));
    std::partial_sort(picks.begin(), picks.begin() + static_cast<std::ptrdiff_t>(keep), picks.end(),
                      [](const Pick& a, const Pick& b) { return a.d2 != b.d2 ? a.d2 < b.d2 : a.light < b.light; });
    for (std::size_t i = 0; i < keep; ++i)
    {
        const PointLight& l = *picks[i].light;
        const float peak = std::max({l.color[0], l.color[1], l.color[2], 1.0e-4f});
        for (int layer = 0; layer < 2; ++layer)
        {
            const float strength = layer == 0 ? strengthA : strengthB;
            if ((l.layers & (1u << layer)) == 0u || !(strength > 0.0f) || count >= capacity)
            {
                continue;
            }
            scene::SceneObject o{};
            o.shape = scene::ShapeKind::Sphere;
            o.position[0] = l.pos[0];
            o.position[1] = l.pos[1];
            o.position[2] = l.pos[2];
            o.scale[0] = o.scale[1] = o.scale[2] = l.halo;
            for (int c = 0; c < 3; ++c)
            {
                o.colorSrgb[c] = lamps_detail::ToSrgb(l.color[c] / peak);
            }
            o.checker = scene::kMatHalo;
            o.glow = strength * LampFlicker(l.flicker, l.phase, seconds);
            o.shineStrength = core;
            o.layerMask = layer == 0 ? scene::kLayerA : scene::kLayerB;
            out[count++] = o;
        }
    }
    return count;
}
} // namespace dl::town
