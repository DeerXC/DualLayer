// RainSettings.h - every number of the rain of the storm night (DESIGN 6.11): what
// the config file [rain] says, the registers of the two passes that draw it
// (shaders/rain_drops.hlsl: the drops in the world; shaders/rain.hlsl: the
// rings on the ground) and the numbers of the wet look that the model shader
// reads (shaders/models.hlsl). Why:       the storm night has a fine steady
// rain (6.11); these are the knobs of it. F5 reloads them. Rules:     a value
// that makes no sense is pulled into a range that works (Sanitize); a missing
// key keeps the default.
//            How much of it falls is the `rain` of the set of light drawn
//            (render/LightingSet.h: the storm night 1, the others 0); never in
//            the plain view (the key L ends its round with "plain"):
//            MakeRainDrops, MakeRainRings and MakeWet give nothing then.
// UNITS:     metres; seconds; pixels at the height of the picture.
// Plain data, no Windows, no Direct3D: tested without a window
// (tests/test_style.cpp, TestRain).
#pragma once

#include "core/Config.h"

#include <algorithm>
#include <cmath>

namespace dl
{

struct RainSettings
{
    float amount = 1.0f;     ///< 0 .. 1: the master of all of it (0: no rain, no wet look)
    float density = 0.15f;   ///< 0 .. 2: how many drops (B begins after the rain: a few drops of a passing shower)
    float speed = 1.0f;      ///< 0.3 .. 3: how fast they fall
    float length = 1.0f;     ///< 0.3 .. 1.8: how long a streak is
    float width = 1.0f;      ///< 0.5 .. 3: how thick a drop is
    float alpha = 1.0f;      ///< 0 .. 1: how visible the drops and the rings are
    float slant = 0.5f;      ///< 0 .. 1: 0 falls straight down, 1 falls the way the
                             ///< moonlight travels (a driving rain)
    float shelter = 1.0f;    ///< 0 .. 1: how much the shadow of the moon (a roof, an
                             ///< arch, a wall) keeps the rain off
    float glow = 1.0f;       ///< 0 .. 2: how much the lamps light the drops near them
    float rings = 1.0f;      ///< 0 .. 2: how many rings where drops fall on the ground
                             ///< and the sea
    float ringReach = 22.0f; ///< 5 .. 80: UNITS: metres: how far from the camera
                             ///< the rings on the ground are drawn
    float wet = 1.0f;        ///< 0 .. 1: the wet look of stone (darker, a sheen, the sky
                             ///< reflected)
    float overcast = 0.1f;   ///< 0 .. 1: the sky under cloud, and the moon as a soft glow (the sky of the storm night has cleared)
    float fog = 0.08f;       ///< 0 .. 1: how much thicker the fog is in rain

    // light, distance and height (6.11)
    float glowReach =
        4.5f;            ///< 1 .. 14: UNITS: metres: how far from a lamp a drop is lit (14: as far as the lamp reaches)
    float fade = 0.025f; ///< 0 .. 0.2: UNITS: 1 / metres: how fast far rain goes into the fog (0: it does not)
    float thinFrom = 8.0f;  ///< 0 .. 200: UNITS: metres: a camera this high over the ground starts to thin the rain
    float thinTo = 45.0f;   ///< 1 .. 400: UNITS: metres: from this high it keeps `thinKeep` of it
    float thinKeep = 0.12f; ///< 0 .. 1: the share of the drops kept from high up (1: the rain is not thinned)

    // running water (6.11)
    float rills = 1.0f; ///< 0 .. 2: how much of the water that runs downhill on a slope is drawn (0: none)
};

inline float RainClamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

inline RainSettings Sanitize(const RainSettings& in)
{
    const RainSettings d{};
    RainSettings s;
    s.amount = RainClamp(in.amount, 0.0f, 1.0f, d.amount);
    s.density = RainClamp(in.density, 0.0f, 2.0f, d.density);
    s.speed = RainClamp(in.speed, 0.3f, 3.0f, d.speed);
    s.length = RainClamp(in.length, 0.3f, 1.8f, d.length);
    s.width = RainClamp(in.width, 0.5f, 3.0f, d.width);
    s.alpha = RainClamp(in.alpha, 0.0f, 1.0f, d.alpha);
    s.slant = RainClamp(in.slant, 0.0f, 1.0f, d.slant);
    s.shelter = RainClamp(in.shelter, 0.0f, 1.0f, d.shelter);
    s.glow = RainClamp(in.glow, 0.0f, 2.0f, d.glow);
    s.glowReach = RainClamp(in.glowReach, 1.0f, 14.0f, d.glowReach);
    s.fade = RainClamp(in.fade, 0.0f, 0.2f, d.fade);
    s.thinFrom = RainClamp(in.thinFrom, 0.0f, 200.0f, d.thinFrom);
    s.thinTo = std::max(RainClamp(in.thinTo, 1.0f, 400.0f, d.thinTo), s.thinFrom + 1.0f); // the thinning has a length
    s.thinKeep = RainClamp(in.thinKeep, 0.0f, 1.0f, d.thinKeep);
    s.rills = RainClamp(in.rills, 0.0f, 2.0f, d.rills);
    s.rings = RainClamp(in.rings, 0.0f, 2.0f, d.rings);
    s.ringReach = RainClamp(in.ringReach, 5.0f, 80.0f, d.ringReach);
    s.wet = RainClamp(in.wet, 0.0f, 1.0f, d.wet);
    s.overcast = RainClamp(in.overcast, 0.0f, 1.0f, d.overcast);
    s.fog = RainClamp(in.fog, 0.0f, 1.0f, d.fog);
    return s;
}

inline RainSettings ReadRainSettings(const Config& c)
{
    const RainSettings d{};
    RainSettings s;
    s.amount = c.GetFloat("rain", "amount", d.amount);
    s.density = c.GetFloat("rain", "density", d.density);
    s.speed = c.GetFloat("rain", "speed", d.speed);
    s.length = c.GetFloat("rain", "length", d.length);
    s.width = c.GetFloat("rain", "width", d.width);
    s.alpha = c.GetFloat("rain", "alpha", d.alpha);
    s.slant = c.GetFloat("rain", "slant", d.slant);
    s.shelter = c.GetFloat("rain", "shelter", d.shelter);
    s.glow = c.GetFloat("rain", "glow", d.glow);
    s.glowReach = c.GetFloat("rain", "glow_reach", d.glowReach);
    s.fade = c.GetFloat("rain", "fade", d.fade);
    s.thinFrom = c.GetFloat("rain", "thin_from", d.thinFrom);
    s.thinTo = c.GetFloat("rain", "thin_to", d.thinTo);
    s.thinKeep = c.GetFloat("rain", "thin_keep", d.thinKeep);
    s.rills = c.GetFloat("rain", "rills", d.rills);
    s.rings = c.GetFloat("rain", "rings", d.rings);
    s.ringReach = c.GetFloat("rain", "ring_reach", d.ringReach);
    s.wet = c.GetFloat("rain", "wet", d.wet);
    s.overcast = c.GetFloat("rain", "overcast", d.overcast);
    s.fog = c.GetFloat("rain", "fog", d.fog);
    return Sanitize(s);
}

/// What the camera and the world give the rain of one picture. All the vectors
/// are unit length, in the world.
struct RainView
{
    float tanAcross = 1.0f; ///< tan of half the field of view across (1 / projection[0][0])
    float tanUp = 1.0f;     ///< tan of half the field of view up (1 / projection[1][1])
    float nearZ = 0.1f;     ///< UNITS: metres
    float farZ = 300.0f;    ///< UNITS: metres
    float widthPixels = 1920.0f;
    float heightPixels = 1080.0f;
    float time = 0.0f; ///< UNITS: seconds on the clock of the water
    float right[3] = {1.0f, 0.0f, 0.0f};
    float up[3] = {0.0f, 1.0f, 0.0f};
    float forward[3] = {0.0f, 0.0f, 1.0f};
    float eye[3] = {0.0f, 0.0f, 0.0f};
    float travel[3] = {0.0f, -1.0f, 0.0f}; ///< the direction that the moonlight travels in
    float seaLevel = -1.0e6f;              ///< UNITS: metres: the level of the sea (far below everything: no sea)

    float clearance = 0.0f; ///< UNITS: metres: the camera over the ground below it (0: on it: the rain is not thinned)
};

/// The clock of the rain: the time of the water, brought back every 300 s so
/// that the numbers of the pattern stay small (the hash of a big number loses
/// its bits). The rain jumps to another pattern once in five minutes, which
/// nobody sees.
inline float RainClock(float seconds)
{
    return std::fmod(std::max(seconds, 0.0f), 300.0f);
}

/// The direction that the rain falls in, from the way the moonlight travels
/// (`travel`, going down) and `slant`: 0 is straight down, 1 is along the light
/// (so that what the shadow map of the moon covers is under cover of the rain),
/// in between the horizontal part of the light is that much of it. A light that
/// is not going down gives straight down.
inline void RainFall(const float travel[3], float slant, float out[3])
{
    if (!(travel[1] < -0.05f))
    {
        out[0] = 0.0f;
        out[1] = -1.0f;
        out[2] = 0.0f;
        return;
    }
    const float horizontal = std::clamp(slant, 0.0f, 1.0f) / -travel[1]; // the sideways part for one unit of fall
    const float x = travel[0] * horizontal;
    const float z = travel[2] * horizontal;
    const float length = std::sqrt(x * x + 1.0f + z * z);
    out[0] = x / length;
    out[1] = -1.0f / length;
    out[2] = z / length;
}

inline float RainLinear(float s)
{
    return s <= 0.04045f ? s / 12.92f : std::pow((s + 0.055f) / 1.055f, 2.4f);
}

/// The share of the drops that is kept when the camera is `clearance` metres over the ground (6.11): all of them up to
/// `from`, `keep` of them from `to` up, and a smooth fall between (a smoothstep, so that the rain does not change by a
/// step as the camera rises). `keep` 1: no thinning.
inline float RainThinShare(float clearance, float from, float to, float keep)
{
    const float t = std::clamp((clearance - from) / std::max(to - from, 1.0e-3f), 0.0f, 1.0f);
    const float s = t * t * (3.0f - 2.0f * t);
    return 1.0f + (keep - 1.0f) * s;
}

/// How high the camera is over what the rain falls on (6.11): the floor below it, or the sea where that is
/// higher or where there is no floor (open sea, or a floor deeper than the search reaches). Moments::FloorAt
/// gives a floor only when there is one between its limits, and a seabed under the camera is not what the rain
/// lands on. 0 when it cannot be known (no floor and no sea given: the rain is not thinned) and never negative.
inline float RainClearance(float cameraY, bool haveFloor, float floorY, float seaY)
{
    if (!std::isfinite(cameraY))
    {
        return 0.0f;
    }
    const bool haveSea = std::isfinite(seaY) && seaY > -1.0e5f;
    const bool floorOk = haveFloor && std::isfinite(floorY);
    if (!floorOk && !haveSea)
    {
        return 0.0f;
    }
    const float surface = floorOk ? (haveSea ? std::max(floorY, seaY) : floorY) : seaY;
    return std::max(cameraY - surface, 0.0f);
}

/// How many drops there are in the three boxes and on the sea: `density` and
/// `rings` scale them (never more than twice).
constexpr float kRainNear = 1500.0f;
constexpr float kRainMiddle = 3500.0f;
constexpr float kRainFar = 4500.0f;
constexpr float kRainSea = 1800.0f;

/// What the drops pass reads (the shader's constant buffer, eleven registers of
/// four floats; shaders/rain_drops.hlsl says what each holds).
struct RainDropConstants
{
    float view[4];
    float fall[4];
    float counts[4];
    float boxA[4];
    float boxB[4];
    float boxC[4];
    float speed[4];
    float look[4];
    float tint[4];
    float sea[4];
    float more[4]; ///< x: lamp reach (m), y: fade rate (1/m), z: the share kept
};
static_assert(sizeof(RainDropConstants) == 176,
              "cbuffer RainDrops of shaders/rain_drops.hlsl is 11 registers of 16 bytes");

/// The instances that the drops pass draws: every streak of the three boxes and
/// every ring on the sea.
inline int RainDropInstances(const RainDropConstants& c)
{
    return static_cast<int>(c.counts[0] + c.counts[1] + c.counts[2] + c.counts[3]);
}

/// How much rain falls in a picture: [rain] amount times the `rain` of its set of light (0 .. 1); none in the plain view.
inline float RainAmount(const RainSettings& s, float rain, bool plain)
{
    return plain ? 0.0f : s.amount * RainClamp(rain, 0.0f, 1.0f, 0.0f);
}

/// The registers of the drops pass for a picture whose set of light has `rain`
/// (0 .. 1, LightingSet::rain). A dry set gives nothing (no drops), and so does
/// the plain view: the pass is
/// not drawn then. Near drops are few, short and thick, far drops many, long
/// and thin and faint: the boxes round the camera are 10, 30 and 80 m wide.
inline RainDropConstants MakeRainDrops(const RainSettings& in, float rain, bool plain, const RainView& v)
{
    const RainSettings s = Sanitize(in);
    const float amount = RainAmount(s, rain, plain);
    const bool on = amount > 0.0f;
    const bool sea = v.seaLevel > -1.0e5f;
    RainDropConstants c{};
    c.view[0] = v.widthPixels;
    c.view[1] = v.heightPixels;
    c.view[2] = v.tanUp;
    c.view[3] = v.seaLevel;
    float fall[3];
    RainFall(v.travel, s.slant, fall);
    c.fall[0] = fall[0];
    c.fall[1] = fall[1];
    c.fall[2] = fall[2];
    c.fall[3] = RainClock(v.time);
    c.counts[0] = on ? std::floor(kRainNear * s.density) : 0.0f;
    c.counts[1] = on ? std::floor(kRainMiddle * s.density) : 0.0f;
    c.counts[2] = on ? std::floor(kRainFar * s.density) : 0.0f;
    c.counts[3] = on && sea ? std::floor(kRainSea * s.rings) : 0.0f;
    // the boxes: half the width (m), half the height, the length of a streak (m),
    // the thickness of a drop (m)
    c.boxA[0] = 5.0f;
    c.boxA[1] = 4.5f;
    c.boxA[2] = 0.30f * s.length;
    c.boxA[3] = 0.008f * s.width;
    c.boxB[0] = 15.0f;
    c.boxB[1] = 8.0f;
    c.boxB[2] = 0.70f * s.length;
    c.boxB[3] = 0.016f * s.width;
    c.boxC[0] = 40.0f;
    c.boxC[1] = 14.0f;
    c.boxC[2] = 1.6f * s.length;
    c.boxC[3] = 0.050f * s.width;
    c.speed[0] = 9.0f * s.speed;
    c.speed[1] = 9.5f * s.speed;
    c.speed[2] = 10.0f * s.speed;
    c.look[0] = 0.45f * s.alpha * amount;
    c.look[1] = 0.32f * s.alpha * amount;
    c.look[2] = 0.18f * s.alpha * amount;
    c.look[3] = 0.50f * s.alpha * amount;
    c.tint[0] = RainLinear(0.78f); // a pale grey-blue
    c.tint[1] = RainLinear(0.84f);
    c.tint[2] = RainLinear(0.94f);
    c.tint[3] = 1.0f * s.glow; // how much of the light of the lamps a drop takes
    c.sea[0] = 26.0f;          // half the width of the box of the rings on the sea (m)
    c.sea[1] = 0.45f;          // the radius of a ring (m)
    c.sea[2] = 1.1f;           // its rate (cycles a second)
    c.sea[3] = s.shelter;
    c.more[0] = s.glowReach;
    c.more[1] = s.fade;
    c.more[2] = RainThinShare(v.clearance, s.thinFrom, s.thinTo, s.thinKeep);
    return c;
}

/// What the rings pass reads (the shader's constant buffer, ten registers of
/// four floats; shaders/rain.hlsl says what each holds).
struct RainRingConstants
{
    float view[4];
    float clock[4];
    float shape[4];
    float look[4];
    float tint[4];
    float eye[4];
    float right[4];
    float up[4];
    float forward[4];
    float ground[4];
};
static_assert(sizeof(RainRingConstants) == 160, "cbuffer RainRings of shaders/rain.hlsl is 10 registers of 16 bytes");

/// The registers of the rings pass: for a set with rain only, and not in the plain view.
/// `rings` 0 or `amount` 0 means the pass is not drawn.
inline RainRingConstants MakeRainRings(const RainSettings& in, float rain, bool plain, const RainView& v)
{
    const RainSettings s = Sanitize(in);
    const float amount = RainAmount(s, rain, plain);
    RainRingConstants c{};
    c.view[0] = v.tanAcross;
    c.view[1] = v.tanUp;
    c.view[2] = v.nearZ;
    c.view[3] = v.farZ;
    c.clock[0] = RainClock(v.time);
    c.clock[1] = amount;
    c.clock[2] = std::min(0.26f * s.rings, 1.0f);
    c.clock[3] = 2.0f * v.tanUp / std::max(v.heightPixels, 1.0f);
    c.shape[0] = s.ringReach;
    c.shape[1] = 1.2f;  // the cell of the pattern (m)
    c.shape[2] = 0.32f; // the radius of a ring (m)
    c.shape[3] = 1.4f;  // its rate (cycles a second)
    c.look[0] = 0.55f * s.alpha;
    c.look[1] = s.shelter;
    c.look[2] = 0.30f * s.alpha * s.rills; // a rill is fainter than a ring
    c.tint[0] = RainLinear(0.78f);
    c.tint[1] = RainLinear(0.84f);
    c.tint[2] = RainLinear(0.94f);
    for (int i = 0; i < 3; ++i)
    {
        c.eye[i] = v.eye[i];
        c.right[i] = v.right[i];
        c.up[i] = v.up[i];
        c.forward[i] = v.forward[i];
    }
    // the world up in the view space of the camera: its components on the right,
    // the up and the forward of the camera
    c.ground[0] = v.right[1];
    c.ground[1] = v.up[1];
    c.ground[2] = v.forward[1];
    return c;
}

/// What the model shader reads of the rain of the moment that it draws (cbuffer
/// Frame, styleMore.z and .w), and how much thicker its fog is.
struct RainWet
{
    float wet = 0.0f;      ///< 0 .. 1: the wet look of stone
    float overcast = 0.0f; ///< 0 .. 1: the sky under cloud
    float fogScale = 1.0f; ///< the fog of the moment is multiplied by this (1 or more)
};

/// A dry set gives nothing and neither does the plain view.
inline RainWet MakeWet(const RainSettings& in, float rain, bool plain)
{
    const RainSettings s = Sanitize(in);
    const float amount = RainAmount(s, rain, plain);
    RainWet w;
    if (amount > 0.0f)
    {
        w.wet = s.wet * amount;
        w.overcast = s.overcast * amount;
        w.fogScale = 1.0f + s.fog * amount;
    }
    return w;
}

} // namespace dl
