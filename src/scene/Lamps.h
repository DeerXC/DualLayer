// Lamps.h - the lights of the town as the renderer wants them (render/Lights.h): the lamps of the harbour that the
// model writes into the town file, and the one that moves while the game is played: the lantern of the traveller (in
// the hand or set down).
// Fixed:    TownLamps once; the renderer keeps them (Models::SetStaticLamps) and every frame chooses the nearest ones.
// Moving:   MovingLamps every frame (Models::SetMovingLamps).
// Halos:    AddHalos gives a soft glowing sphere (scene::kMatHalo) for every lamp near the camera, to be drawn over the
//           picture: a lit lamp is a light in the air as well as on the walls. A halo is weaker in A (the sun hides a
//           lamp) than in B.
// Colour:   the model gives sRGB, the renderer works in linear light: a lamp's colour is converted here and multiplied
//           by its strength.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_lighting.cpp).
// UNITS:    metres, seconds.
#pragma once

#include "render/Lights.h"
#include "render/StaticBatch.h"
#include "scene/Camera.h" // Vec3
#include "scene/Lantern.h"
#include "scene/SceneData.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <vector>

namespace dl::town
{
inline constexpr float kLanternLightRange = 13.0f; ///< UNITS: metres the lantern of the traveller lights
inline constexpr float kLanternLightStrength =
    10.0f; ///< its strength (a lamp of the harbour is 18, but 3.4 m up: the lantern is 1.2 m)
inline constexpr float kLanternHalo =
    1.0f; ///< UNITS: metres across: the glow round the glass (smaller than a street lamp's: it is near the body)
inline constexpr float kHaloReach = 80.0f; ///< UNITS: metres: a lamp farther than this from the camera has no halo
inline constexpr int kMaxHalos = 36;       ///< lamps that get halos in a frame (each in the moments it shines in)

inline constexpr float kLampHalo = 2.4f; ///< UNITS: metres across: the glow round a lamp of the town (the lantern's is smaller)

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

/// A light of the colour `srgb` (3 values) and the strength `strength`.
inline PointLight Make(const Vec3& at, float range, const float srgb[3], float strength, float flicker, float phase,
                       unsigned layers, float halo)
{
    PointLight l;
    l.pos[0] = at.x;
    l.pos[1] = at.y;
    l.pos[2] = at.z;
    l.range = range;
    for (int i = 0; i < 3; ++i)
    {
        l.color[i] = Linear(srgb[i]) * strength;
    }
    l.layers = layers;
    l.flicker = flicker;
    l.phase = phase;
    l.halo = halo;
    return l;
}
} // namespace lamps_detail

/// The lamps of the town file as point lights. A phase of the flicker of its own for each, from where it stands.
inline std::vector<PointLight> TownLamps(const TownData& town)
{
    std::vector<PointLight> out;
    out.reserve(town.lamps.size());
    for (const Lamp& lamp : town.lamps)
    {
        const float phase = 6.2831853f * std::fmod(std::fabs(lamp.at.x * 12.9898f + lamp.at.z * 78.233f), 1.0f);
        out.push_back(lamps_detail::Make(lamp.at, lamp.range, lamp.color, lamp.intensity, lamp.flicker, phase,
                                         lamp.worlds, kLampHalo));
    }
    return out;
}

/// The lamp that moves, into `out` (cleared first): the lantern (in the hand at `hand` when it is carried, else where it
/// stands).
inline void MovingLamps(const Lantern& lantern, const Vec3& hand, std::vector<PointLight>& out)
{
    out.clear();
    const Vec3 at =
        lantern.Carried() ? hand : Vec3{lantern.At().x, lantern.At().y + kLanternUp + 0.04f, lantern.At().z};
    const float flame[3] = {1.0f, 0.76f, 0.44f}; // the flame of a lantern is a deep amber
    PointLight l = lamps_detail::Make(at, kLanternLightRange, flame, kLanternLightStrength, kLanternFlicker,
                                      kLanternFlickerPhase, 3u, kLanternHalo);
    l.rate = kLanternFlickerRate; // it breathes with its glass (scene/LanternModel.h): the same flicker
    out.push_back(l);
}

/// Adds a halo (a sphere of kMatHalo, its glow the strength, its shine strength the `core` in metres: shaders/atmosphere.hlsli
/// HaloPS) for each of the nearest lamps within kHaloReach of `eye`, once for every moment it shines in: A with
/// `strengthA`, B with `strengthB` (0 or less: none in that moment). Returns the new count.
inline int AddHalos(const std::vector<PointLight>& fixed, const std::vector<PointLight>& moving, const float eye[3],
                    float strengthA, float strengthB, float core, float seconds, scene::SceneObject* out, int count,
                    int capacity)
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
    for (const std::vector<PointLight>* list : {&fixed, &moving})
    {
        for (const PointLight& l : *list)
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
            o.glow = strength * LampFlicker(l.flicker, l.phase, seconds * l.rate);
            o.shineStrength = core;
            o.layerMask = layer == 0 ? scene::kLayerA : scene::kLayerB;
            out[count++] = o;
        }
    }
    return count;
}
} // namespace dl::town
