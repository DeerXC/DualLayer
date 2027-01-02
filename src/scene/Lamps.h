// Lamps.h - the lights of the town as the renderer wants them (render/Lights.h): the lamps of the harbour that the
// model writes into the town file, and the one that moves with the body: the torch of the traveller.
// Fixed:    TownLamps once; the renderer keeps them (Models::SetStaticLamps) and every frame chooses the nearest ones.
// Moving:   TorchLamp every frame (Models::SetMovingLamps).
// Halos:    AddHalos gives a soft glowing sphere (scene::kMatHalo) for every lamp near the camera, to be drawn over the
//           picture: a lit lamp is a light in the air as well as on the walls (docs/DESIGN.md 6.3).
// Lighthouse: AddPanes the clear glass of its lantern; AddLantern the light in its lens and the glow round it, drawn while the caller says it burns (docs/DESIGN.md 5.1 beat 7, 5.4).
// Boats:    AddBoatLights the lamps of the boats that come home over the storm's sea, until they strike the reef (5.1 beat 7).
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
#include "scene/Scenery.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <iterator>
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
inline constexpr float kCandleHalo = 1.3f;   ///< UNITS: metres across: the glow round the candle of a wayside shrine, no wider than the shrine: a candle, and no street lamp. TUNE
inline constexpr float kHaloStrength = 5.0f; ///< a lamp weaker than this has no halo: the dial of a radio lights its room, not the air

// The torch of the traveller (docs/DESIGN.md 3.7): the light of the night, so it shines in the storm state only. It is a point light
// until the small beam is made (the renderer has point lights only).
inline constexpr float kTorchRange = 12.0f;   ///< UNITS: metres the torch lights (its pool: [lighting] lamp_pool of it)
inline constexpr float kTorchStrength = 6.0f; ///< its strength (a lamp at a door is 10: spec.py DOOR_LAMPS)
inline constexpr float kTorchSrgb[3] = {1.0f, 0.94f, 0.86f}; ///< sRGB: a white a little warm; TUNE: warmer and a stone wall it lights is orange and looks for a lamp (DESIGN 6.11)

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

/// The candle of a wayside shrine (docs/DESIGN.md 6.11): what burns out of doors in the storm.
inline bool IsWaysideCandle(const PointLight& l)
{
    return (l.states & scene::kStorm) != 0u && l.image > 0.0f && l.flicker > 0.0f;
}

/// The lamps of the town file as point lights, their sRGB colour made linear and multiplied by their strength. A phase
/// of the flicker of its own for each, from where it stands. When it goes out on the clear night: never when it burns in a room
/// through the storm (the church, the office's radio), with the island when it stands out of doors and is lit anew in the storm
/// (the wayside shrines), from the start when the map leaves it dark on the festival night, else by its height;
/// a lamp of the festival night alone is one of the stage's, with the light of its sail.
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
        l.image = lamp.room != 0 ? 0.0f : 1.0f; // the walls stand between it and the water, which shows its lit window alone (docs/DESIGN.md 6.6)
        l.flicker = lamp.flicker;
        l.phase = 6.2831853f * std::fmod(std::fabs(lamp.at.x * 12.9898f + lamp.at.z * 78.233f), 1.0f);
        // no glow in the air round the daylight of a room and a weak lamp, round those of the sail, which is their glow, and before a window: every lamp and
        // flame out of doors flickers, so a light there with no flicker is one that falls out of a room, and nothing glows in the air
        const bool bare = IsDaylight(l) || lamp.intensity < kHaloStrength || lamp.states == scene::kFestival || (lamp.flicker == 0.0f && lamp.room == 0);
        l.halo = bare ? 0.0f : IsWaysideCandle(l) ? kCandleHalo : kLampHalo;
        const float draw = scene::WindowDraw(static_cast<int>(out.size()));
        const bool stays = (l.states & scene::kStorm) != 0u && (lamp.room != 0 || (l.states & scene::kFestival) == 0u);
        l.out = stays                                 ? kNeverOut
                : l.states == scene::kFestival        ? kSailMoment
                : (l.states & scene::kFestival) == 0u ? kOutBefore
                                                      : OutMoment(lamp.at.y, draw);
        out.push_back(l);
    }
    return out;
}

inline constexpr float kGlassReach = 8.0f;   ///< UNITS: metres: a shining glass belongs to the nearest lamp within this
inline constexpr float kCandleReach = 0.6f; ///< UNITS: metres: the candle of a wayside shrine has its own glass alone, or every dark lamp near it would burn in the storm
inline constexpr float kChurchReach = 16.0f; ///< UNITS: metres over the plan: from a lamp that stays to the windows of its house, the tower too

/// Glass that shines in some state and is no window: that of a lamp (scene/TownBake.h writes the glow before the storm into params[3] and
/// that of the storm night into colorB[3]).
inline bool IsLampGlass(const BatchVertex& v)
{
    return v.params[0] == 0.0f && (v.params[3] > 0.0f || v.colorB[3] > 0.0f);
}

/// The lamp a glass goes dark with, or null: for a lamp's glass the nearest lamp with a halo within kGlassReach (a light without one,
/// the dial of the radio, has no glass: the lanterns on the wall outside are nearer to it than to a lamp of the street); for a
/// `window` the nearest lamp that never goes out within kChurchReach over the plan.
inline const PointLight* LampOf(const BatchVertex& v, bool window, const std::vector<PointLight>& lamps)
{
    const PointLight* nearest = nullptr;
    float best = window ? kChurchReach * kChurchReach : kGlassReach * kGlassReach;
    for (const PointLight& l : lamps)
    {
        const float dx = l.pos[0] - v.position[0];
        const float dy = window ? 0.0f : l.pos[1] - v.position[1];
        const float dz = l.pos[2] - v.position[2];
        const float d2 = dx * dx + dy * dy + dz * dz;
        const bool owns = window ? l.out == kNeverOut && !IsWaysideCandle(l) : l.halo > 0.0f && (!IsWaysideCandle(l) || d2 < kCandleReach * kCandleReach);
        if (d2 < best && owns)
        {
            best = d2;
            nearest = &l;
        }
    }
    return nearest;
}

/// A window goes out at the moment of its height and its draw; but one that glows in the storm round a lamp that stays (the church, the
/// radio room) is lit first (a draw of 0) and never goes out.
inline void TimeWindow(BatchVertex& v, const PointLight* lamp)
{
    const bool church = lamp != nullptr && v.colorB[3] > 0.0f;
    v.params[2] = church ? kNeverOut : OutMoment(v.position[1], v.params[1]);
    v.params[1] = church ? 0.0f : v.params[1];
}

/// The glass of a lamp becomes scene::kMatLamp with the moment of its lamp, dark in the storm when the lamp is; that of the stage and that of the harbour's signal bring their own (scene/TownBake.h LookOf).
inline void TimeLampGlass(BatchVertex& v, const PointLight* lamp)
{
    v.params[0] = scene::kMatLamp;
    if (v.params[2] == kSailMoment)
    {
        v.colorB[3] = 0.0f;
        return;
    }
    if (v.params[2] == kNeverOut)
    {
        return;
    }
    // a lantern of the public's boats is the island's, though the nearest lamp is the one behind the sail
    v.params[2] = lamp != nullptr && lamp->out != kSailMoment ? lamp->out : OutMoment(v.position[1], 0.5f);
    if (lamp == nullptr || (lamp->states & scene::kStorm) == 0u)
    {
        v.colorB[3] = 0.0f;
    }
    else if (lamp->states == scene::kStorm)
    {
        v.params[3] = 0.0f; // lit for that night alone
    }
}

/// Writes into the baked town when each of its lights goes out (render/IslandLights.h), in the place of the shininess.
inline void TimeLights(BatchMesh& mesh, const std::vector<PointLight>& lamps)
{
    for (BatchVertex& v : mesh.vertices)
    {
        if (scene::IsGlassCode(v.params[0]))
        {
            TimeWindow(v, LampOf(v, true, lamps));
        }
        else if (IsLampGlass(v))
        {
            TimeLampGlass(v, LampOf(v, false, lamps));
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
    l.torch = true;
    l.halo = 0.0f;
    out.push_back(l);
}

inline constexpr float kMastLampApart = 0.7f; ///< UNITS: seconds from one boat's lamp to the next one's. TUNE: 0.4 .. 1
inline constexpr float kMastLampGrows = 0.8f; ///< UNITS: seconds a lamp takes to its full light

/// 0 .. 1: how far the lamp of boat `i` burns `seconds` after the first was lit.
inline float MastLampShare(int i, float seconds)
{
    const float t = std::clamp((seconds - kMastLampApart * static_cast<float>(i)) / kMastLampGrows, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// The lamp on the mast of a boat that came home (DESIGN 8.8), `share` of its light, in the storm night only. WHY: the night after a rescue was as
/// grey as the one before; a warm light on the water and the quay is seen from the lighthouse down, and it stays.
inline void MastLamp(const Vec3& at, float share, std::vector<PointLight>& out)
{
    if (share <= 0.0f)
    {
        return;
    }
    PointLight l;
    l.pos[0] = at.x;
    l.pos[1] = at.y;
    l.pos[2] = at.z;
    l.range = 18.0f; // TUNE: 12 .. 22
    const float srgb[3] = {1.0f, 0.74f, 0.38f};
    for (int i = 0; i < 3; ++i)
    {
        l.color[i] = lamps_detail::Linear(srgb[i]) * 30.0f * share; // TUNE: 15 .. 40
    }
    l.halo = 4.0f * share; // larger than a street lamp's: seen from the lighthouse
    l.flicker = 0.08f;
    l.states = scene::kStorm;
    out.push_back(l);
}

/// The lantern at the lighthouse door (DESIGN 10.6), burning with its flame at `flame` in the prop states `states`, added to `out`: the light
/// on the wall and the ground and, at the flame itself, its glow in the air. WHY a moving lamp: where it hangs is the player's, and the
/// lamps of the town file stand in it.
inline void DoorLantern(const Vec3& flame, unsigned states, std::vector<PointLight>& out)
{
    PointLight l;
    // farther from the wall than the flame: a lamp has no shadow, so from the flame the wall behind it would be the brightest place
    l.pos[0] = flame.x + 0.6f;
    l.pos[1] = flame.y + 0.15f;
    l.pos[2] = flame.z;
    l.range = 6.0f; // TUNE: 5 .. 14: its pool reaches 0.45 of it ([lighting] lamp_pool)
    const float srgb[3] = {1.0f, 0.78f, 0.44f};
    for (int i = 0; i < 3; ++i)
    {
        l.color[i] = lamps_detail::Linear(srgb[i]) * 15.0f; // TUNE: 12 .. 40; the moving lamps are drawn at [lighting] torch of it
    }
    l.flicker = 0.12f;
    l.states = states;
    out.push_back(l);
    l.pos[0] = flame.x;
    l.pos[1] = flame.y;
    l.range = 0.0f; // lights nothing: only its glow is drawn
    l.halo = 1.6f;  // TUNE: 1 .. 2.4: smaller than that of a street lamp (kLampHalo)
    out.push_back(l);
}

/// The lamp the father has taken along into the night (DESIGN 8.11), on the ground at `foot`: base, glass, lid, four bars before the glass
/// and a handle into the draw table. Returns the new count; without room for all of them nothing is added.
inline constexpr int kGroundLampParts = 8;
inline int AddGroundLamp(const Vec3& foot, scene::SceneObject* out, int count, int capacity)
{
    if (out == nullptr || count < 0 || count + kGroundLampParts > capacity)
    {
        return count;
    }
    constexpr float kIron[3] = {0.16f, 0.17f, 0.20f};
    constexpr float kGlass[3] = {1.0f, 0.74f, 0.38f};
    const auto part = [&](float x, float up, float z, float across, float high, const float (&color)[3], float glow)
    {
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Cylinder;
        o.position[0] = foot.x + x;
        o.position[1] = foot.y + up;
        o.position[2] = foot.z + z;
        o.scale[0] = o.scale[2] = across;
        o.scale[1] = high;
        std::copy(std::begin(color), std::end(color), o.colorSrgb);
        o.glow = glow;
        o.states = scene::kStorm; // in a ripple the evening's half has none
        out[count++] = o;
    };
    part(0.0f, 0.03f, 0.0f, 0.20f, 0.06f, kIron, 0.0f);
    part(0.0f, 0.16f, 0.0f, 0.12f, 0.20f, kGlass, 0.8f);
    part(0.0f, 0.285f, 0.0f, 0.17f, 0.05f, kIron, 0.0f);
    part(0.0f, 0.34f, 0.0f, 0.05f, 0.06f, kIron, 0.0f);
    constexpr float kOut = 0.075f; // UNITS: metres from the middle to a bar
    part(kOut, 0.16f, 0.0f, 0.014f, 0.20f, kIron, 0.0f);
    part(-kOut, 0.16f, 0.0f, 0.014f, 0.20f, kIron, 0.0f);
    part(0.0f, 0.16f, kOut, 0.014f, 0.20f, kIron, 0.0f);
    part(0.0f, 0.16f, -kOut, 0.014f, 0.20f, kIron, 0.0f);
    return count;
}

/// Its light, added to `out`: a pool of about 4 m round it. Lower and shorter than the lantern at the door, so the steps under the square stay dark.
inline void GroundLampLight(const Vec3& foot, std::vector<PointLight>& out)
{
    DoorLantern({foot.x, foot.y + 0.45f, foot.z}, scene::kStorm, out);
    out.pop_back(); // its glow is drawn by AddGroundLamp
    PointLight& l = out.back();
    l.pos[0] = foot.x; // no wall stands behind it
    l.pos[1] = foot.y + 0.45f;
    l.range = 6.5f; // TUNE: 5 .. 9
}

/// One paper lantern of the stage, still burning, that comes up on the flood once the crests are past and drifts there (DESIGN 5.1 beat 5), `surge` seconds
/// after the surge began. WHY: the picture after the wave had nothing left in it of the people it took. Its place is clear of the boats that ride the flood.
inline bool Adrift(float surge, Vec3& at)
{
    constexpr float kComesUp = 6.7f; // UNITS: seconds: behind the third crest (shaders/surge.hlsli SURGE_CRESTS). TUNE
    const float t = surge - kComesUp;
    if (t <= 0.0f)
    {
        return false;
    }
    const float level = 2.6f - 0.52f * std::clamp((surge - 6.0f) / 5.0f, 0.0f, 1.0f); // SURGE_RISE, and SURGE_STAYS of it from 11 s on
    const float up = 1.0f - std::exp(-3.0f * t);
    at = {15.6f - 0.22f * t, level - 0.7f + 0.95f * up + 0.10f * std::sin(2.1f * t), -34.6f + 0.18f * t};
    return true;
}

/// It and its light in the prop states `states`. Returns the new count.
inline int AddAdrift(const Vec3& at, float surge, unsigned states, scene::SceneObject* out, int count, int capacity, std::vector<PointLight>& lights)
{
    if (out == nullptr || count < 0 || count + 3 > capacity)
    {
        return count;
    }
    const float lean = 0.35f * std::sin(1.7f * surge);
    const auto part = [&](float up, float across, float high, scene::ShapeKind shape, const float (&color)[3], float glow)
    {
        scene::SceneObject o{};
        o.shape = shape;
        o.position[0] = at.x;
        o.position[1] = at.y + up * std::cos(lean);
        o.position[2] = at.z + up * std::sin(lean);
        o.scale[0] = o.scale[2] = across;
        o.scale[1] = high;
        o.tilt = lean;
        std::copy(std::begin(color), std::end(color), o.colorSrgb);
        o.glow = glow;
        o.states = states;
        out[count++] = o;
    };
    constexpr float kPaper[3] = {1.0f, 0.80f, 0.42f};
    constexpr float kRim[3] = {0.12f, 0.10f, 0.10f};
    part(0.0f, 0.42f, 0.52f, scene::ShapeKind::Sphere, kPaper, 0.9f);
    part(0.25f, 0.20f, 0.05f, scene::ShapeKind::Cylinder, kRim, 0.0f);
    part(-0.25f, 0.20f, 0.05f, scene::ShapeKind::Cylinder, kRim, 0.0f);
    DoorLantern({at.x, at.y + 0.3f, at.z}, states, lights);
    lights.back().halo = 2.0f;
    return count;
}

/// How much of a halo `across` metres wide is left for an eye `away` metres from its lamp: 0 inside its sphere, all of it from twice the radius on.
/// Inside the sphere every line of sight runs through the bright heart of the glow, and the whole picture is a yellow fog.
inline float HaloNear(float away, float across)
{
    const float radius = 0.5f * across;
    return radius <= 0.0f ? 0.0f : std::clamp((away - radius) / radius, 0.0f, 1.0f);
}

/// Adds a halo (a sphere of kMatHalo, its glow the strength, its shine strength the `core` in metres: shaders/atmosphere.hlsli
/// HaloPS) for each of the nearest lamps within kHaloReach of `eye`, in the prop states the lamp shines in. Returns the new
/// count. The strength of the picture's set of light and the lights of the island going out come in when it is drawn
/// (render/Lights.h HaloGlow): its shininess holds the moment its lamp goes out.
inline int AddHalos(const std::vector<PointLight>& lamps, const float eye[3], float core, float seconds,
                    scene::SceneObject* out, int count, int capacity)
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
    for (std::size_t i = 0; i < keep && count < capacity; ++i)
    {
        const PointLight& l = *picks[i].light;
        const float peak = std::max({l.color[0], l.color[1], l.color[2], 1.0e-4f});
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
        o.glow = LampFlicker(l.flicker, l.phase, seconds) * HaloNear(std::sqrt(picks[i].d2), l.halo);
        o.shineStrength = core;
        o.shininess = l.out;
        o.states = l.states;
        out[count++] = o;
    }
    return count;
}

/// The middle of the lens of the lighthouse as it is drawn (art/summit/lighthouse.py great_lamp): a beehive of ten rings of glass between rings of brass.
/// KEEP IN SYNC: spec.LIGHTHOUSE, LIGHT_TOP and LAMP (rings) of tools/map/island/spec.py; tests/test_lighting.cpp looks for the glass there.
inline constexpr Vec3 kLanternAt{-4.0f, 60.15f, 14.0f}; // UNITS: metres
inline constexpr float kLanternNear = 6.0f;            ///< UNITS: metres: an eye nearer than this is in the lamp room or at its door: no glow of the ending's rain round it
inline constexpr float kLanternFar[2] = {9.0f, 30.0f}; ///< UNITS: metres: up to the first the lens itself is seen; from the second on the light in the panes and the wide glow stand for it. TUNE
inline constexpr float kLanternHalo[2] = {7.0f, 14.0f}; ///< UNITS: metres across, near and far: seen from the quay, 75 m away. TUNE: at 20 the clear night's blue turned lilac round it
inline constexpr float kLanternCore[2] = {0.25f, 0.7f};  ///< UNITS: metres: its bright heart, far so large that the posts of the lamp room do not cut it. TUNE
inline constexpr float kLanternGlow[2] = {1.6f, 4.0f}; ///< TUNE

/// The light in one ring of the lens: the lamp burns behind the middle one, and the prisms over and under it are deeper in colour and weaker.
struct LensRing
{
    float foot, head, radius; // UNITS: metres: heights of the island, the wider end of the drawn ring
    float green, blue, glow;  // sRGB, sRGB, strength: TUNE
};
// KEEP IN SYNC: spec.LAMP rings (tools/map/tests/test_parts.py compares them)
inline constexpr LensRing kLens[] = {
    {59.64f, 59.74f, 0.45f, 0.79f, 0.41f, 0.80f},
    {59.74f, 59.86f, 0.52f, 0.82f, 0.46f, 1.00f},
    {59.86f, 60.02f, 0.57f, 0.88f, 0.60f, 1.60f},
    {60.02f, 60.28f, 0.58f, 0.93f, 0.74f, 2.60f},
    {60.28f, 60.48f, 0.57f, 0.88f, 0.60f, 1.60f},
    {60.48f, 60.64f, 0.52f, 0.82f, 0.46f, 1.10f},
    {60.64f, 60.81f, 0.46f, 0.80f, 0.42f, 0.95f},
    {60.81f, 60.97f, 0.41f, 0.79f, 0.40f, 0.84f},
    {60.97f, 61.12f, 0.34f, 0.77f, 0.38f, 0.73f},
    {61.12f, 61.27f, 0.27f, 0.76f, 0.36f, 0.62f},
};
inline constexpr int kLensRings = static_cast<int>(std::size(kLens));

// The clear panes of the lantern (scene::kMatPane). KEEP IN SYNC: spec.LANTERN r, sill, door, head (tools/map/tests/test_parts.py compares them)
inline constexpr float kPaneAcross = 4.49f;  ///< UNITS: metres: the ring of the glass, and a hundredth more: its drawn sides are flat
inline constexpr float kPaneFoot = 59.56f;   ///< UNITS: metres: the head of the low wall
inline constexpr float kPaneHead = 62.65f;   ///< UNITS: metres: the foot of the frieze

/// Whether a ball of `radius` at `at` meets nothing but the clear panes of the lantern: they stop a body, and the follow camera goes through them
/// (docs/DESIGN.md 3.7). Over the low wall and under the frieze nothing else stands on their ring.
inline bool InPanes(const Vec3& at, float radius)
{
    constexpr float kFlat = 0.05f; // UNITS: metres: the panes that stop a body are 18 flat sides within the ring
    const float out = std::hypot(at.x - kLanternAt.x, at.z - kLanternAt.z) - 0.5f * kPaneAcross;
    return at.y > kPaneFoot + radius && at.y < kPaneHead - radius && out < radius && out > -radius - kFlat;
}

/// How much of the ring of the lantern (the glass, its bars and the low wall) is left out of the picture, 0 .. 1, for a follow camera at `eye` and a
/// figure round `pivot`: all of it when the eye looks out at her from behind the glass, for then every part of it in the picture stands before
/// the eye. With her in the lamp room the eye looks in from over the gallery, and the near side of the ring goes (RingNear). 0 with both on one side (docs/DESIGN.md 3.7).
inline float RingGone(const Vec3& pivot, const Vec3& eye)
{
    constexpr float kOver = 0.35f; // UNITS: metres: from the glass inward it goes over this way
    const auto out = [](const Vec3& p) { return std::hypot(p.x - kLanternAt.x, p.z - kLanternAt.z) - 0.5f * kPaneAcross; };
    const float side = out(pivot) < 0.0f ? -1.0f : 1.0f;
    if (std::min(eye.y, pivot.y) < kPaneFoot - 1.2f || std::max(eye.y, pivot.y) > kPaneHead)
    {
        return 0.0f;
    }
    const float from = side < 0.0f ? -kOver : 0.0f; // out of the lamp room it is over as the eye comes to the glass: the near pane half gone was a grey sheet across the picture
    const float x = std::clamp((-side * out(eye) - from) / kOver, 0.0f, 1.0f);
    return x * x * (3.0f - 2.0f * x);
}

inline constexpr float kRingAll = 100.0f;    ///< UNITS: metres: farther than any part of the ring is from the eye
/// How near to the eye what goes of the ring is, level metres toward her: on the gallery all of it, with her in the lamp room what stands before her.
inline float RingNear(const Vec3& pivot, const Vec3& eye)
{
    const bool within = std::hypot(pivot.x - kLanternAt.x, pivot.z - kLanternAt.z) < 0.5f * kPaneAcross;
    return within ? std::hypot(pivot.x - eye.x, pivot.z - eye.z) : kRingAll;
}
inline constexpr float kPaneDoor = 1.14f;    ///< UNITS: metres: from the foot of the glass to the head of the two doors

/// How far the light of the lantern has gone over from the lens to the panes and the air, for an eye there: 0 near, 1 from the town.
inline float LanternFar(const float eye[3])
{
    const float away = std::hypot(eye[0] - kLanternAt.x, eye[1] - kLanternAt.y, eye[2] - kLanternAt.z);
    const float t = std::clamp((away - kLanternFar[0]) / (kLanternFar[1] - kLanternFar[0]), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// The glass of the lantern, in every moment; its glow over 1 is how full of the lamp's light it is while the lamp is `lit`, for the `eye`: from the town, far
/// below, the low wall hides the lens, and a lit lamp is a lantern full of light; near it the lens is seen through clear glass
/// (WHY none of the light there: a tenth of it was a yellow fog over the stars). Returns the new count.
inline int AddPanes(bool lit, const float eye[3], scene::SceneObject* out, int count, int capacity)
{
    if (out == nullptr || count < 0 || count >= capacity)
    {
        return count;
    }
    scene::SceneObject o{};
    o.shape = scene::ShapeKind::Cylinder;
    o.checker = scene::kMatPane;
    o.position[0] = kLanternAt.x;
    o.position[1] = 0.5f * (kPaneFoot + kPaneHead);
    o.position[2] = kLanternAt.z;
    o.scale[0] = o.scale[2] = kPaneAcross;
    o.scale[1] = kPaneHead - kPaneFoot;
    o.shineStrength = kPaneDoor;
    o.shininess = kNeverOut;
    o.colorSrgb[0] = 1.0f;
    o.colorSrgb[1] = 0.86f;
    o.colorSrgb[2] = 0.60f;
    o.glow = 1.0f + (lit ? LanternFar(eye) : 0.0f);
    out[count++] = o;
    return count;
}

/// The lamp of the lighthouse burns: a beat or the title says so (`told`), or the picture is the evening's, whose keeper has just lit it
/// (docs/DESIGN.md 6.2, photo E3). At noon and in the night that is explored it is dark.
inline bool LanternBurns(bool told, const scene::Scenery& shown)
{
    return told || shown.state == scene::kStateEvening;
}

/// The glow of the lantern in the rain of the ending, seen from the air near it: a white heart, a warm yellow round it and a dark orange far out, each wider and
/// weaker, so that it has no rim. WHY not the one ball of the other moments (AddLantern): it is made for an eye 75 m
/// away on the quay and covers the sky behind it; from 30 m it was a flat orange disc. `out` has room for kStormGlows. Returns the new count.
inline constexpr int kStormGlows = 3;
inline int StormGlow(scene::SceneObject* out, int count)
{
    struct Layer
    {
        float across, core, green, blue, glow; // UNITS: metres, metres, sRGB, sRGB, strength
    };
    constexpr Layer kLayers[] = {{4.0f, 0.5f, 0.96f, 0.86f, 1.5f}, {11.0f, 0.7f, 0.80f, 0.42f, 0.9f}, {34.0f, 1.0f, 0.70f, 0.38f, 0.34f}}; // TUNE
    scene::SceneObject o{};
    o.shape = scene::ShapeKind::Sphere;
    o.checker = scene::kMatHalo;
    o.shininess = kNeverOut;
    o.colorSrgb[0] = 1.0f;
    o.position[0] = kLanternAt.x;
    o.position[1] = kLanternAt.y;
    o.position[2] = kLanternAt.z;
    for (const Layer& layer : kLayers)
    {
        o.scale[0] = o.scale[1] = o.scale[2] = layer.across;
        o.colorSrgb[1] = layer.green;
        o.colorSrgb[2] = layer.blue;
        o.shineStrength = layer.core;
        o.glow = layer.glow;
        out[count++] = o;
    }
    return count;
}

/// The lantern of the lighthouse, lit or dark: while `lit`, a band of light round each ring of the lens, in every prop state, a small hot heart in
/// it and the glow in the air; else nothing is added, and the drawn lens is dark glass. The glow is small and weak for an `eye` beside the lamp and wide
/// from the town (LanternFar). The caller says it every frame. Returns the new count.
/// WHY objects and no lamp of the shader: in the storm no lamp of the town burns
/// (docs/DESIGN.md 6.11); what is seen from the town is the light itself. WHY no mask of the town file: the lamp goes out in the
/// middle of the storm state (DESIGN 5.1 beat 6).
/// `storm`: in the rain of the ending the glow in the air is that of StormGlow in place of the one ball.
inline int AddLantern(bool lit, const float eye[3], scene::SceneObject* out, int count, int capacity, bool storm = false)
{
    if (!lit || out == nullptr || count < 0 || count + kLensRings + 1 + (storm ? kStormGlows : 1) > capacity)
    {
        return count;
    }
    scene::SceneObject o{};
    o.position[0] = kLanternAt.x;
    o.position[2] = kLanternAt.z;
    o.colorSrgb[0] = 1.0f;
    o.shape = scene::ShapeKind::Cylinder;
    for (const LensRing& ring : kLens)
    {
        o.position[1] = 0.5f * (ring.foot + ring.head);
        o.scale[0] = o.scale[2] = 2.0f * ring.radius + 0.01f; // a finger wider than its glass
        o.scale[1] = ring.head - ring.foot - 0.03f;           // the brass between two rings stays dark
        o.colorSrgb[1] = ring.green;
        o.colorSrgb[2] = ring.blue;
        o.glow = ring.glow;
        out[count++] = o;
    }
    o.shape = scene::ShapeKind::Sphere;
    o.position[1] = kLanternAt.y;
    o.shininess = kNeverOut; // no light of the island that leaves with the others at 20:00
    o.checker = scene::kMatHalo;
    o.scale[0] = o.scale[1] = o.scale[2] = 1.5f;
    o.colorSrgb[1] = 0.88f;
    o.colorSrgb[2] = 0.62f;
    o.shineStrength = 0.45f; // as far as the glass stands before the flame
    o.glow = 0.45f;          // TUNE
    out[count++] = o;
    if (storm)
    {
        const float away = std::hypot(eye[0] - kLanternAt.x, eye[1] - kLanternAt.y, eye[2] - kLanternAt.z);
        return away < kLanternNear ? count : StormGlow(out, count);
    }
    const float share = LanternFar(eye);
    const auto between = [share](const float (&pair)[2]) { return pair[0] + (pair[1] - pair[0]) * share; };
    o.scale[0] = o.scale[1] = o.scale[2] = between(kLanternHalo);
    o.colorSrgb[1] = 0.76f; // deeper than the glass: a paler glow added to the clear night's blue turned lilac
    o.colorSrgb[2] = 0.30f;
    o.checker = scene::kMatHaloOver; // on the blue of the sky
    const float away = std::hypot(eye[0] - kLanternAt.x, eye[1] - kLanternAt.y, eye[2] - kLanternAt.z);
    o.glow = between(kLanternGlow) * std::clamp((away - 4.0f) / 3.0f, 0.0f, 1.0f); // in the room itself the air stays clear: it was a grey veil over who stands there
    o.shineStrength = between(kLanternCore);
    out[count++] = o;
    return count;
}

/// The lamp at the mast of a boat that comes home over the storm's sea.
struct BoatLight
{
    Vec3 at;    // UNITS: metres: before the harbour, far out and nearer than the far plane
    float ball; // UNITS: metres across: the bright glass, some pixels from the town
    float halo; // UNITS: metres across: its glow in the wet air
    float gone; // at what `out` (0 .. 1) it is dark
};

// The boats of docs/DESIGN.md 5.1 beat 7, in no row and with no order from side to side. TUNE
inline constexpr BoatLight kBoatLights[] = {{{-66.0f, 3.4f, -190.0f}, 0.9f, 10.0f, 0.5f},
                                            {{-8.0f, 3.0f, -245.0f}, 0.8f, 7.0f, 1.0f},
                                            {{22.0f, 3.7f, -205.0f}, 0.9f, 12.0f, 0.2f},
                                            {{58.0f, 3.1f, -262.0f}, 0.8f, 8.0f, 0.65f}};
inline constexpr float kBoatFade = 0.05f; ///< the part of `out` over which a light goes dark
inline constexpr float kBoatGleam[] = {3.0f, 6.0f, 11.0f, 17.0f}; ///< UNITS: metres from the boat toward the eye: the pieces of its image on the water
inline constexpr int kBoatGleams = static_cast<int>(std::size(kBoatGleam));
/// A piece of a hull, half under the sea: the body with a straight deck, and a block turned by 45 degrees at its end, whose corner is the
/// stem. It is as wide from corner to corner as the body (1.56 * sqrt(2) = 2.2), so the sides run on into the bow, and its deck is higher.
struct BoatPiece
{
    float ahead; ///< UNITS: metres from the mast to its middle, toward the bow
    float up;    ///< UNITS: metres over the sea, of its middle
    float turn;  ///< radians round Y
    float size[3];
};
inline constexpr BoatPiece kBoatHull[] = {{-0.6f, 0.0f, 0.0f, {2.2f, 2.2f, 5.8f}}, {2.3f, 0.2f, 0.7854f, {1.56f, 2.6f, 1.56f}}};
inline constexpr float kBoatCabin = 1.6f; ///< UNITS: metres: so far behind the mast
inline constexpr int kBoatWood = 2 + static_cast<int>(std::size(kBoatHull)); ///< of one boat: hull, cabin and mast
inline constexpr int kBoatParts = kBoatWood + 2 + kBoatGleams;               ///< and with its light: the light, its halo and the pieces on the water
inline constexpr float kBoatSea = 0.1f;   ///< UNITS: metres (y): on the backs of the swell; the crests cut the pieces

/// The lights of the boats on the sea, rocking with the time `seconds`: the hulls, and for each that still burns at `out` (0 all .. 1 none) a bright
/// ball, the glow round it and its broken image on the water toward `eye`. A dark boat stays: solid wood gone from one picture to the next is seen. The caller says it every frame and moves `out` as the boats strike the
/// reef. Returns the new count.
/// WHY objects and no lamps of the shader: as for AddLantern, and the light of a boat falls on nothing else that is drawn.
inline int AddBoatLights(float out, float seconds, const float eye[3], scene::SceneObject* table, int count, int capacity)
{
    float phase = 0.9f * seconds;
    for (const BoatLight& boat : kBoatLights)
    {
        phase += 1.7f; // each rocks by itself
        const float left = std::clamp((boat.gone - out) / kBoatFade, 0.0f, 1.0f);
        if (table == nullptr || count < 0 || count + (left > 0.0f ? kBoatParts : kBoatWood) > capacity)
        {
            continue;
        }
        const float x = boat.at.x + 1.1f * std::sin(0.7f * phase); // the mast sways, the hull lifts
        const float lift = 0.5f * std::sin(phase);
        scene::SceneObject wood{};
        wood.shape = scene::ShapeKind::Cube;
        wood.colorSrgb[0] = 0.085f; // little darker than the sea of the night
        wood.colorSrgb[1] = 0.10f;
        wood.colorSrgb[2] = 0.13f;
        const float rock = 0.04f * std::sin(phase + 0.8f); // over the swell, bow up and down
        const float heading = 1.0f + 0.25f * std::sin(boat.at.x); // across the picture on the way home: end-on a hull is a spot
        wood.tilt = rock;
        const auto put = [&](float ahead, float up) {
            wood.position[0] = x + ahead * std::sin(heading);
            wood.position[1] = up + lift - ahead * std::sin(rock);
            wood.position[2] = boat.at.z + ahead * std::cos(heading);
            table[count++] = wood;
        };
        for (const BoatPiece& piece : kBoatHull)
        {
            wood.yaw = heading + piece.turn;
            std::copy(std::begin(piece.size), std::end(piece.size), wood.scale);
            put(piece.ahead, piece.up);
        }
        wood.yaw = heading;
        wood.scale[0] = 0.9f; // the cabin
        wood.scale[1] = 1.3f;
        wood.scale[2] = 1.4f;
        put(-kBoatCabin, 1.6f);
        wood.scale[0] = wood.scale[2] = 0.18f; // the mast
        wood.scale[1] = boat.at.y;
        put(0.0f, 0.5f * boat.at.y);
        if (left <= 0.0f)
        {
            continue;
        }
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Sphere;
        o.colorSrgb[0] = 1.0f;
        o.colorSrgb[1] = 0.84f;
        o.colorSrgb[2] = 0.56f;
        const float dx = eye[0] - x;
        const float dz = eye[2] - boat.at.z;
        const float away = std::max(std::hypot(dx, dz), 1.0f);
        for (int k = 0; k < kBoatGleams; ++k)
        {
            const float toward = kBoatGleam[k];
            const float aside = 0.5f * std::sin(2.1f * phase + 2.4f * static_cast<float>(k));
            o.position[0] = x + dx / away * toward + aside;
            o.position[1] = kBoatSea;
            o.position[2] = boat.at.z + dz / away * toward;
            o.scale[0] = 1.9f - 0.3f * static_cast<float>(k);
            o.scale[1] = 0.1f;
            o.scale[2] = 2.4f;
            o.glow = left * (0.3f - 0.06f * static_cast<float>(k));
            table[count++] = o;
        }
        o.position[0] = x;
        o.position[1] = boat.at.y + lift;
        o.position[2] = boat.at.z;
        o.scale[0] = o.scale[1] = o.scale[2] = boat.ball;
        o.glow = left;
        table[count++] = o;
        o.scale[0] = o.scale[1] = o.scale[2] = boat.halo;
        o.checker = scene::kMatHalo;
        o.shineStrength = 0.5f; // the heart of the glow, metres (HaloPS)
        o.shininess = kNeverOut;
        table[count++] = o;
    }
    return count;
}
} // namespace dl::town
