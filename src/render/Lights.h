// Lights.h - the point lights of the town (the street lamps, the torch at the traveller's hand) and the choice of the
// ones a frame sends to the GPU.
// Why:       the shader lights every pixel with the sun or moon of the moment and with at most kMaxLamps point lights
//            (a loop over a constant buffer, no light culling pass). A town has far more lamps than that, so every
//            frame the nearest and strongest ones of the moment on the screen are chosen here (SelectLamps) and the
//            rest are left out.
// Pop:       a lamp that is chosen or left out must not blink on and off as the camera walks: its light fades out
//            between LampFade's two distances, and the ones left out are the least important by the same measure.
// Flicker:   a flame is never still: a lamp with `flicker` > 0 changes its strength by up to that part, two slow sines
//            with a phase of its own, so that two lamps never flicker together.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_lighting.cpp).
// UNITS:     metres, seconds. Colours are LINEAR (the intensity is folded in: 1 is the light of the sun on a lit wall).
#pragma once

#include "render/IslandLights.h"
#include "scene/SceneData.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <vector>

namespace dl
{

inline constexpr int kMaxLamps =
    64; ///< KEEP IN SYNC: MAX_LAMPS in shaders/frame.hlsli and LampConstants in render/ModelsInternal.h

/// One point light. `states`: the prop states it shines in (scene/SceneData.h).
struct PointLight
{
    float pos[3] = {0.0f, 0.0f, 0.0f};
    float range = 10.0f; ///< UNITS: metres; the light is zero from this distance on
    float color[3] = {1.0f, 1.0f, 1.0f};
    unsigned states = scene::kAllStates;
    float flicker = 0.0f; ///< 0 .. 0.4: the part of its strength that it loses and gains
    float phase = 0.0f;   ///< radians: where its flicker is at time 0
    float halo =
        0.0f; ///< UNITS: metres: the diameter of the soft glow drawn round it (0: none; scene/Lamps.h AddHalos)
    float out = kNeverOut; ///< the moment it goes out (render/IslandLights.h)
    bool torch = false;    ///< the traveller's torch: the first of the lamps chosen, and the shader widens its pool (scenelight.hlsli LampsAt)
    float image = 1.0f;    ///< the part of its image the water shows (shaders/water.hlsli WaterLights): 0 for a lamp in a room, whose walls the water cannot see through
};

/// What goes to the GPU for one moment: the lamps as (x, y, z, range) and (r, g, b, its image on the water: what is left of it while it
/// goes out, times `image`), `count` of them, the `moving` ones (the torch) first.
struct LampBatch
{
    int count = 0;
    int moving = 0;
    bool torch = false; ///< the first of them is the torch
    float pos[kMaxLamps][4] = {};
    float color[kMaxLamps][4] = {};
};

/// A light of noon alone is no lamp but the day in a room, handed on by the floor at a window (DESIGN 6.12): it goes neither by the strength that a
/// set gives its lamps, which is 0 at noon, nor by the moment the lights go out, which puts every lamp out by day (kLightsDay).
inline bool IsDaylight(const PointLight& l)
{
    return l.states == scene::kNoon;
}

namespace lamp_detail
{

inline float Smooth(float e0, float e1, float v)
{
    const float t = std::clamp((v - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

} // namespace lamp_detail

/// 1 near the camera, 0 far away: a lamp is at full strength within 40 m + half its range of the camera and gone 25 m
/// further.
inline float LampFade(float distance, float range)
{
    const float start = 40.0f + 0.5f * std::max(range, 0.0f);
    return 1.0f - lamp_detail::Smooth(start, start + 25.0f, distance);
}

/// The factor of a flame at `seconds`: between 1 - amount and 1 + amount, never still (a slow breath, a quicker
/// waver and a fine tremble).
inline float LampFlicker(float amount, float phase, float seconds)
{
    const float a = std::clamp(amount, 0.0f, 0.4f);
    return 1.0f +
           a * (0.5f * std::sin(seconds * 7.3f + phase) + 0.3f * std::sin(seconds * 12.1f + phase * 1.7f + 1.3f) +
                0.2f * std::sin(seconds * 23.9f + phase * 2.3f + 0.7f));
}

/// The strength of a halo (scene/Lamps.h AddHalos) in one picture: its flame, times the `strength` of the picture's set of
/// light (its `halo`), times what is left of the lamp at `lightsOut` and `sailLight` (LampLeft; the halo's shininess holds its moment). 0:
/// not drawn. WHY per picture: the two pictures of a ripple may show one prop state in two lights.
inline float HaloGlow(const scene::SceneObject& halo, float strength, float lightsOut, float sailLight = 0.0f)
{
    return halo.glow * std::max(strength, 0.0f) * LampLeft(halo.shininess, lightsOut, sailLight);
}

/// Chooses at most kMaxLamps lamps of the prop state `state` (scene/SceneData.h) from the fixed lamps of the town and the moving
/// ones (the torch), by how much each lights the surroundings of the camera at `eye`; their colour is multiplied by the
/// fade, the flicker, `fixedScale` / `movingScale` and what is left of them at `lightsOut` and `sailLight` (LampLeft). A scale of 0 or
/// less turns that group off, but for the daylight of the rooms (IsDaylight). The moving ones take
/// their places first: the torch is the traveller's own light, and street lamps beside it must not put it out.
inline void SelectLamps(const std::vector<PointLight>& fixed, const std::vector<PointLight>& moving, int state,
                        const float eye[3], float fixedScale, float movingScale, float seconds, LampBatch& out,
                        float lightsOut = kLightsOn, float sailLight = 0.0f)
{
    struct Pick
    {
        bool moving;
        float score;
        std::size_t order; // the place in `picks`: breaks a tie the same way in every frame
        float fade;
        float scale;
        const PointLight* light;
    };
    static thread_local std::vector<Pick> picks; // WHY kept: no allocation in the frame
    picks.clear();
    out = LampBatch{};
    const unsigned bit = scene::StateBit(state);
    const auto take = [&](const std::vector<PointLight>& list, float scale, bool isMoving)
    {
        for (const PointLight& l : list)
        {
            const float left = IsDaylight(l) ? 1.0f : scale * LampLeft(l.out, lightsOut, sailLight);
            if (!(left > 0.0f) || (l.states & bit) == 0u || !(l.range > 0.0f))
            {
                continue;
            }
            const float dx = l.pos[0] - eye[0];
            const float dy = l.pos[1] - eye[1];
            const float dz = l.pos[2] - eye[2];
            const float d2 = dx * dx + dy * dy + dz * dz;
            const float fade = LampFade(std::sqrt(d2), l.range);
            if (!(fade > 0.0f))
            {
                continue;
            }
            const float strength = std::max({l.color[0], l.color[1], l.color[2]}) * left;
            const float score = strength * fade * l.range * l.range / (d2 + l.range * l.range);
            picks.push_back({isMoving, score, picks.size(), fade, left, &l});
        }
    };
    take(fixed, fixedScale, false);
    take(moving, movingScale, true);
    const std::size_t keep = std::min<std::size_t>(picks.size(), static_cast<std::size_t>(kMaxLamps));
    std::partial_sort(picks.begin(), picks.begin() + static_cast<std::ptrdiff_t>(keep), picks.end(),
                      [](const Pick& a, const Pick& b)
                      {
                          if (a.light->torch != b.light->torch) // a stronger lamp near the camera must not get the torch's wide pool
                          {
                              return a.light->torch;
                          }
                          if (a.moving != b.moving)
                          {
                              return a.moving;
                          }
                          return a.score != b.score ? a.score > b.score : a.order < b.order;
                      });
    for (std::size_t i = 0; i < keep; ++i)
    {
        const Pick& p = picks[i];
        const float k = p.fade * p.scale * LampFlicker(p.light->flicker, p.light->phase, seconds);
        float* pos = out.pos[i];
        float* col = out.color[i];
        pos[0] = p.light->pos[0];
        pos[1] = p.light->pos[1];
        pos[2] = p.light->pos[2];
        pos[3] = p.light->range;
        col[0] = p.light->color[0] * k;
        col[1] = p.light->color[1] * k;
        col[2] = p.light->color[2] * k;
        col[3] = p.light->image * LampLeft(p.light->out, lightsOut, sailLight);
        out.moving += p.moving ? 1 : 0;
        out.torch = out.torch || p.light->torch;
    }
    out.count = static_cast<int>(keep);
}

inline constexpr float kTorchLift = 2.0f; ///< UNITS: metres: how much further than its range a lamp is asked. KEEP IN SYNC: TORCH_LIFT in shaders/scenelight.hlsli

/// The lamps of `all` that `keep(place, range)` holds for, in their order. WHY: the shader asks every lamp of its list at every pixel, and most
/// of the 64 are out of reach. A lamp left out for that gave 0 there, so the picture stays the same.
template <typename Keep> LampBatch LampsWhere(const LampBatch& all, Keep keep)
{
    LampBatch out;
    for (int i = 0; i < all.count; ++i)
    {
        const float* pos = all.pos[i];
        if (!keep(pos, pos[3]))
        {
            continue;
        }
        std::copy(pos, pos + 4, out.pos[out.count]);
        std::copy(all.color[i], all.color[i] + 4, out.color[out.count]);
        ++out.count;
        out.moving += i < all.moving ? 1 : 0;
        out.torch = out.torch || (i == 0 && all.torch); // the first one stays the first
    }
    return out;
}

/// Those that can light a thing inside the ball of `radius` round `middle`: a lamp reaches `share` of its range and `more` metres.
inline LampBatch LampsNear(const LampBatch& all, const float middle[3], float radius, float share, float more)
{
    return LampsWhere(all, [&](const float* at, float range)
                      {
                          const float reach = range * share + more + radius;
                          const float d[3] = {at[0] - middle[0], at[1] - middle[1], at[2] - middle[2]};
                          return d[0] * d[0] + d[1] * d[1] + d[2] * d[2] < reach * reach;
                      });
}

} // namespace dl
