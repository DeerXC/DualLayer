// Lamps.h - the lights of the town as the renderer wants them (render/Lights.h): the lamps of the harbour that the
// model writes into the town file, and the one that moves with the body: the torch of the traveller.
// Fixed:    TownLamps once; the renderer keeps them (Models::SetStaticLamps) and every frame chooses the nearest ones.
// Moving:   TorchLamp every frame (Models::SetMovingLamps).
// Halos:    AddHalos gives a soft glowing sphere (scene::kMatHalo) for every lamp near the camera, to be drawn over the
//           picture: a lit lamp is a light in the air as well as on the walls (docs/DESIGN.md 6.3).
// Going out: OutMoment of render/IslandLights.h for each lamp (TownLamps), and in the vertices of the baked town for the
//           glass of the lamps and the windows (TimeLights): the glass goes dark with its lamp.
// Colour:   the model gives sRGB, the renderer works in linear light: a lamp's colour is converted here and multiplied
//           by its strength.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_lighting.cpp).
// UNITS:    metres, seconds.
#pragma once

#include "render/IslandLights.h"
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
// of 55 degrees.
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
/// of the flicker of its own for each, from where it stands. When it goes out on the clear night: never when it burns through
/// the storm (the church), from the start when the map leaves it dark on the festival night, else by its height.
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
        l.states = lamp.states;
        l.flicker = lamp.flicker;
        l.phase = 6.2831853f * std::fmod(std::fabs(lamp.at.x * 12.9898f + lamp.at.z * 78.233f), 1.0f);
        l.halo = kLampHalo;
        const float draw = scene::WindowDraw(static_cast<int>(out.size()));
        l.out = (l.states & scene::kStorm) != 0u      ? kNeverOut
                : (l.states & scene::kFestival) == 0u ? kOutBefore
                                                      : OutMoment(lamp.at.y, draw);
        out.push_back(l);
    }
    return out;
}

inline constexpr float kGlassReach = 8.0f;   ///< UNITS: metres: a shining glass belongs to the nearest lamp within this
inline constexpr float kChurchReach = 16.0f; ///< UNITS: metres over the plan: from a lamp that stays to the windows of its house, the tower too

/// Writes into the baked town when each of its lights goes out (render/IslandLights.h), in the place of the shininess: the glass
/// of a lamp (what shines and is no window) becomes scene::kMatLamp with the moment of its lamp, dark in the storm when the lamp
/// is; a window has the moment of its height and its draw, but those of the church (the windows that glow in the storm round a
/// lamp that stays) are lit first (a draw of 0) and never go out.
inline void TimeLights(BatchMesh& mesh, const std::vector<PointLight>& lamps)
{
    for (BatchVertex& v : mesh.vertices)
    {
        const bool window = v.params[0] == scene::kMatGlass;
        if (!window && !(v.params[0] == 0.0f && v.params[3] > 0.0f) && !(v.params[0] == 0.0f && v.colorB[3] > 0.0f))
        {
            continue;
        }
        const PointLight* nearest = nullptr;
        float best = window ? kChurchReach * kChurchReach : kGlassReach * kGlassReach;
        for (const PointLight& l : lamps)
        {
            const float dx = l.pos[0] - v.position[0];
            const float dy = window ? 0.0f : l.pos[1] - v.position[1];
            const float dz = l.pos[2] - v.position[2];
            const float d2 = dx * dx + dy * dy + dz * dz;
            if (d2 < best && (!window || l.out == kNeverOut))
            {
                best = d2;
                nearest = &l;
            }
        }
        if (window)
        {
            const bool church = nearest != nullptr && v.colorB[3] > 0.0f;
            v.params[2] = church ? kNeverOut : OutMoment(v.position[1], v.params[1]);
            v.params[1] = church ? 0.0f : v.params[1];
            continue;
        }
        v.params[0] = scene::kMatLamp;
        v.params[2] = nearest != nullptr ? nearest->out : OutMoment(v.position[1], 0.5f);
        if (nearest == nullptr || (nearest->states & scene::kStorm) == 0u)
        {
            v.colorB[3] = 0.0f;
        }
    }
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
    l.states = scene::kStorm;
    l.halo = 0.0f;
    out.push_back(l);
}

/// Adds a halo (a sphere of kMatHalo, its glow the strength, its shine strength the `core` in metres: shaders/atmosphere.hlsli
/// HaloPS) for each of the nearest lamps within kHaloReach of `eye`, once for every moment it shines in: A with
/// `strengthA`, B with `strengthB` (0 or less: none in that moment). Returns the new count.
/// `outA`, `outB`: how far the island's lights are out in each (render/IslandLights.h).
inline int AddHalos(const std::vector<PointLight>& lamps, const float eye[3], float strengthA, float strengthB, float core,
                    float seconds, scene::SceneObject* out, int count, int capacity,
                    float outA = kLightsOn, float outB = kLightsOn)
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
            const float strength =
                (layer == 0 ? strengthA : strengthB) * LightLeft(l.out, layer == 0 ? outA : outB);
            if ((l.states & scene::LayerBit(layer)) == 0u || !(strength > 0.0f) || count >= capacity)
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
            o.states = scene::LayerBit(layer);
            out[count++] = o;
        }
    }
    return count;
}
} // namespace dl::town
