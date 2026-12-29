// LightingSettings.h - every number of the light of the town that is the same in every moment: what the config file
// [lighting] says.
// Why:       the sets of render/LightingSet.h give what differs by moment (the sun or the moon, the sky, the fog, the
//            grade of the moment); the game adds the shadows, the point lights, the exposure and the glow, and these are
//            the knobs of them. F5 reloads them.
// Rules:     a value that makes no sense is pulled into a range that works (Sanitize); a missing key keeps the default.
// Style:     since 2026-11-26 the light is stylised (shaders/lighting.hlsli, "the style of the light"): the numbers of
//            it are below, `style` is their master and 0 gives the plain light that was before. MakeStyle turns them,
//            with the look of the set drawn, into the registers that the model shader reads.
//            Since 2026-11-28 (docs/DESIGN.md 6.3) the sun falls on a face in hard steps: `toon` is 1 and `toon_edge`
//            is the soft edge of a step in pixels.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_lighting.cpp).
// UNITS:     metres; texels for the shadow map; the other numbers are factors (1 = as the model says).
#pragma once

#include "core/Config.h"
#include "render/LightingSet.h"

#include <algorithm>
#include <cmath>

namespace dl
{

struct LightingSettings
{
    // ---- the shadow of the sun and the moon
    bool shadows = true;        ///< a shadow map of the sun or the moon (a lamp casts none)
    int shadowSize = 2048;      ///< texels along a side: 512 .. 4096, a power of two
    float shadowRadius = 60.0f; ///< UNITS: metres: the map covers this far round the camera (half its width)
    float shadowNear = 20.0f;   ///< UNITS: metres: the second map, as many texels round the camera's near ground, where an edge is seen from close by
    float shadowStrength =
        0.85f;                 ///< 0 .. 1: how much of the direct light a shadow takes (the sky light is never taken)
    float shadowBias = 3.0f;   ///< texels: depth bias; more takes acne away and lifts the shadow off its object
    float shadowNormal = 1.5f; ///< texels: a surface is moved this far along its normal before the shadow is looked up
    // ---- the point lights
    bool pointLights = true;
    float torch = 0.35f;  ///< the torch at the traveller's hand (scene/Lamps.h TorchLamp) on what is near: a small pool
    float torchPool = 5.5f; ///< 1 .. 16: how many times brighter it lights the town than the figure that holds it
    // ---- the sky and the air (what differs by moment is in the sets of render/LightingSet.h)
    float dampFrom = 2.0f;    ///< UNITS: metres over the sea: 0 .. 20, the height up to which the stone is damp
    float dampDepth = 10.0f;  ///< UNITS: metres: 1 .. 60, the height over which the damp ends
    float lampPool = 0.45f;   ///< 0.1 .. 1: the part of its range a lamp's pool of light reaches (1: the whole range, the old wide pools)
    float lampLight[3] = {1.0f, 0.591f, 0.296f}; ///< LINEAR: the hue of the lamps' light on walls and ground (#FFCA94), their strength kept (LeanToHue)
    // ---- the picture
    float exposure = 1.0f; ///< the light is multiplied by this before the shoulder
    float knee = 0.78f;    ///< 0.3 .. 0.98: what is brighter than this is bent toward 1 instead of cut off
    float nightBlue[3] = {0.05f, 0.12f, 0.38f}; ///< LINEAR: the blue a dim grey turns to at night (NightBlue); only its hue and chroma count
    float nightDim = 0.3f; ///< LINEAR: 0.01 .. 4: the brightness at which half of a grey is that blue
    // The glow of a lit lamp in the air (DESIGN 6.3), in the lamp's own colour; its size: scene/Lamps.h kLampHalo
    bool halos = true;     ///< a soft glow round a lit lamp
    float haloCore = 0.1f; ///< UNITS: metres: the bright heart of the glow in the air (shaders/lighting.hlsli HaloScatter)
    // ---- the style of the light (every amount 0 .. 1 unless said; 0 is the plain light)
    float style = 1.0f;     ///< the master of all of it: 0 is the plain light, 1 the style as set below
    float toon = 1.0f;      ///< the sun falls on a face in hard steps (three tones) instead of a smooth slope
    float toonEdge = 1.5f;  ///< 0.25 .. 6: pixels: the soft edge of a step of the sun on a round thing
    float rim = 0.28f;      ///< the rim of an edge that faces the light (the stone of the city has a third of it)
    bool shafts = true;     ///< rays of light in the air (they need the shadows)
    int shaftSteps = 14;    ///< samples along a ray of sight: 4 .. 32 (the cost of the shafts)
    float saturation =
        1.2f; ///< 0 .. 2: how much of the colour push of the look is used (0: none, 1: as the set says, LightingSet::saturation)
    float contrast = 1.0f;  ///< 0 .. 2: how much of the contrast of the look is used
    float vignette = 1.0f;  ///< 0 .. 2: how much of the dark corner of the look is used
    float wash = 0.9f;      ///< the painted blotches of the stone (value and hue; tall stains on a wall)
    float damp = 0.5f;      ///< the stone near the water darker and cooler (each set takes a part of it: LightingSet::damp)
    float haze = 0.85f;     ///< the sky at the horizon, and so the fog, leans toward the hue of the set (LightingSet::hazeTint)
    float highlight = 1.0f; ///< 0 .. 2: how much of the pull of a very bright light to grey is used
    // ---- the shape of the style (shaders/lighting.hlsli, models.hlsl): not amounts, so the plain view keeps them
    float toonLow = 0.14f;    ///< UNITS: cosine to the sun: below it a face has none of the sun (ToonRampEdge)
    float toonHigh = 0.52f;   ///< UNITS: cosine: from it a face has all of the sun
    float toonMiddle = 0.46f; ///< 0 .. 1: the part of the sun between the two steps
    float rimCity = 0.35f;    ///< 0 .. 1: the part of the rim the stone of the city has (what keeps its colour has all)
    float occlusionSun = 0.35f; ///< 0 .. 1: how much of the occlusion map of the hand-made town also darkens the sun
    float occlusionMiddle = 0.72f; ///< 0 .. 1: the middle of the three tones of the occlusion map (OcclusionSteps; 0: the map as it is)
    float occlusionDeep = 0.50f;   ///< 0 .. 1: its deep tone, under the middle one
    float occlusionEdge = 0.16f;   ///< 0 .. 0.2: the width of a cut between two tones, in the map's units
    float contactRadius = 0.35f;   ///< UNITS: metres: the radius of the contact shadow under the traveller's feet (0: none)
    float contactStrength = 0.75f; ///< 0 .. 1: how much of the light it takes at its middle (ContactShade)
    float contactSoftness = 0.6f;  ///< 0.05 .. 1: the part of the radius its edge fades over (1: a gradient from the middle)
    float contactStretch = 0.0f;   ///< 0 .. 3: how much longer it is away from the sun or the moon (0: a round disc)
    float contactFade = 0.6f;      ///< UNITS: metres: the height above or below the feet over which it fades (a fall, a step)
};

/// What the model shader reads for the style (cbuffer Frame, from gradeParams2 on: shaders/frame.hlsli). Four floats
/// each.
struct StyleConstants
{
    float grade2[4];   ///< x: the sun in hard steps, y: the rim, z: saturation, w: vignette
    float night[4];    ///< the blue of the night (6.11): rgb the blue at a luminance of 1, a: how much of it
    float light[4];    ///< x: the clouds, y: unused, z: the light shafts, w: their samples
    float hazeTint[4]; ///< rgb: the colour whose hue the sky leans to at the horizon, a: how far
    float misc[4];     ///< x: the painted blotches, y: the damp near the water, z: the contrast, w: the edge (pixels)
    float more[4];     ///< y: a bright light to grey; x, z, w: the fog and the rain, set by MakeFrame (render/ModelsScene.cpp)
    float toon[4];     ///< x, y: the cosines of the two steps of the sun, z: the part between them, w: the rim of the city
    float art[4];      ///< x: how much of the occlusion map darkens the sun; y, z: its middle and deep tones, w: the cuts' width
    float contact[4];   ///< x: the strength of the contact shadow, y: its soft edge, z: its stretch, w: the height it fades over
};

inline float LightingClamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

/// A size that is a power of two between 512 and 4096 (the nearest below), 2048 when it is nonsense.
inline int LightingShadowSize(int size)
{
    if (size < 512)
    {
        return size <= 0 ? 2048 : 512;
    }
    int s = 512;
    while (s * 2 <= size && s < 4096)
    {
        s *= 2;
    }
    return s;
}

/// Pulls every value into the range that works.
inline LightingSettings Sanitize(const LightingSettings& in)
{
    const LightingSettings d{};
    LightingSettings s = in;
    s.shadowSize = LightingShadowSize(in.shadowSize);
    s.shadowRadius = LightingClamp(in.shadowRadius, 15.0f, 200.0f, d.shadowRadius);
    s.shadowNear = LightingClamp(in.shadowNear, 4.0f, s.shadowRadius, d.shadowNear);
    s.shadowStrength = LightingClamp(in.shadowStrength, 0.0f, 1.0f, d.shadowStrength);
    s.shadowBias = LightingClamp(in.shadowBias, 0.0f, 20.0f, d.shadowBias);
    s.shadowNormal = LightingClamp(in.shadowNormal, 0.0f, 10.0f, d.shadowNormal);
    s.torch = LightingClamp(in.torch, 0.0f, 8.0f, d.torch);
    s.torchPool = LightingClamp(in.torchPool, 1.0f, 16.0f, d.torchPool);
    s.dampFrom = LightingClamp(in.dampFrom, 0.0f, 20.0f, d.dampFrom);
    s.dampDepth = LightingClamp(in.dampDepth, 1.0f, 60.0f, d.dampDepth);
    s.lampPool = LightingClamp(in.lampPool, 0.1f, 1.0f, d.lampPool);
    lighting_detail::Clamp3(s.lampLight, 0.0f, 1.0f, d.lampLight);
    lighting_detail::Clamp3(s.nightBlue, 0.0f, 1.0f, d.nightBlue);
    s.nightDim = LightingClamp(in.nightDim, 0.01f, 4.0f, d.nightDim);
    s.exposure = LightingClamp(in.exposure, 0.1f, 4.0f, d.exposure);
    s.knee = LightingClamp(in.knee, 0.3f, 0.98f, d.knee);
    s.haloCore = LightingClamp(in.haloCore, 0.02f, 1.0f, d.haloCore);
    s.style = LightingClamp(in.style, 0.0f, 1.0f, d.style);
    s.toon = LightingClamp(in.toon, 0.0f, 1.0f, d.toon);
    s.toonEdge = LightingClamp(in.toonEdge, 0.25f, 6.0f, d.toonEdge);
    s.rim = LightingClamp(in.rim, 0.0f, 2.0f, d.rim);
    s.shaftSteps = std::clamp(in.shaftSteps, 4, 32);
    s.saturation = LightingClamp(in.saturation, 0.0f, 2.0f, d.saturation);
    s.contrast = LightingClamp(in.contrast, 0.0f, 2.0f, d.contrast);
    s.vignette = LightingClamp(in.vignette, 0.0f, 2.0f, d.vignette);
    s.wash = LightingClamp(in.wash, 0.0f, 1.0f, d.wash);
    s.damp = LightingClamp(in.damp, 0.0f, 1.0f, d.damp);
    s.haze = LightingClamp(in.haze, 0.0f, 1.0f, d.haze);
    s.highlight = LightingClamp(in.highlight, 0.0f, 2.0f, d.highlight);
    s.toonLow = LightingClamp(in.toonLow, 0.0f, 1.0f, d.toonLow);
    s.toonHigh = LightingClamp(in.toonHigh, s.toonLow, 1.0f, d.toonHigh); // never below the first step
    s.toonMiddle = LightingClamp(in.toonMiddle, 0.0f, 1.0f, d.toonMiddle);
    s.rimCity = LightingClamp(in.rimCity, 0.0f, 1.0f, d.rimCity);
    s.occlusionSun = LightingClamp(in.occlusionSun, 0.0f, 1.0f, d.occlusionSun);
    s.occlusionMiddle = LightingClamp(in.occlusionMiddle, 0.0f, 1.0f, d.occlusionMiddle);
    s.occlusionDeep = LightingClamp(in.occlusionDeep, 0.0f, s.occlusionMiddle, d.occlusionDeep);
    s.occlusionEdge = LightingClamp(in.occlusionEdge, 0.0f, 0.2f, d.occlusionEdge);
    s.contactRadius = LightingClamp(in.contactRadius, 0.0f, 2.0f, d.contactRadius);
    s.contactStrength = LightingClamp(in.contactStrength, 0.0f, 1.0f, d.contactStrength);
    s.contactSoftness = LightingClamp(in.contactSoftness, 0.05f, 1.0f, d.contactSoftness); // never 0: smoothstep needs an edge
    s.contactStretch = LightingClamp(in.contactStretch, 0.0f, 3.0f, d.contactStretch);
    s.contactFade = LightingClamp(in.contactFade, 0.05f, 3.0f, d.contactFade);
    return s;
}

/// Reads [lighting] from the config: every key is optional.
inline LightingSettings ReadLightingSettings(const Config& c)
{
    const LightingSettings d{};
    LightingSettings s;
    s.shadows = c.GetBool("lighting", "shadows", d.shadows);
    s.shadowSize = c.GetInt("lighting", "shadow_size", d.shadowSize);
    s.shadowRadius = c.GetFloat("lighting", "shadow_radius", d.shadowRadius);
    s.shadowNear = c.GetFloat("lighting", "shadow_near", d.shadowNear);
    s.shadowStrength = c.GetFloat("lighting", "shadow_strength", d.shadowStrength);
    s.shadowBias = c.GetFloat("lighting", "shadow_bias", d.shadowBias);
    s.shadowNormal = c.GetFloat("lighting", "shadow_normal", d.shadowNormal);
    s.pointLights = c.GetBool("lighting", "point_lights", d.pointLights);
    s.torch = c.GetFloat("lighting", "torch", d.torch);
    s.torchPool = c.GetFloat("lighting", "torch_pool", d.torchPool);
    s.dampFrom = c.GetFloat("lighting", "damp_from", d.dampFrom);
    s.dampDepth = c.GetFloat("lighting", "damp_depth", d.dampDepth);
    s.lampPool = c.GetFloat("lighting", "lamp_pool", d.lampPool);
    lighting_detail::ReadColour(c, "lighting", "lamp_light", s.lampLight);
    lighting_detail::ReadColour(c, "lighting", "night_blue", s.nightBlue);
    s.nightDim = c.GetFloat("lighting", "night_dim", d.nightDim);
    s.exposure = c.GetFloat("lighting", "exposure", d.exposure);
    s.knee = c.GetFloat("lighting", "knee", d.knee);
    s.halos = c.GetBool("lighting", "halos", d.halos);
    s.haloCore = c.GetFloat("lighting", "halo_core", d.haloCore);
    s.style = c.GetFloat("lighting", "style", d.style);
    s.toon = c.GetFloat("lighting", "toon", d.toon);
    s.toonEdge = c.GetFloat("lighting", "toon_edge", d.toonEdge);
    s.rim = c.GetFloat("lighting", "rim", d.rim);
    s.shafts = c.GetBool("lighting", "shafts", d.shafts);
    s.shaftSteps = c.GetInt("lighting", "shaft_steps", d.shaftSteps);
    s.saturation = c.GetFloat("lighting", "saturation", d.saturation);
    s.contrast = c.GetFloat("lighting", "contrast", d.contrast);
    s.vignette = c.GetFloat("lighting", "vignette", d.vignette);
    s.wash = c.GetFloat("lighting", "wash", d.wash);
    s.damp = c.GetFloat("lighting", "damp", d.damp);
    s.haze = c.GetFloat("lighting", "haze", d.haze);
    s.highlight = c.GetFloat("lighting", "highlight", d.highlight);
    s.toonLow = c.GetFloat("lighting", "toon_low", d.toonLow);
    s.toonHigh = c.GetFloat("lighting", "toon_high", d.toonHigh);
    s.toonMiddle = c.GetFloat("lighting", "toon_middle", d.toonMiddle);
    s.rimCity = c.GetFloat("lighting", "rim_city", d.rimCity);
    s.occlusionSun = c.GetFloat("lighting", "occlusion_sun", d.occlusionSun);
    s.occlusionMiddle = c.GetFloat("lighting", "occlusion_middle", d.occlusionMiddle);
    s.occlusionDeep = c.GetFloat("lighting", "occlusion_deep", d.occlusionDeep);
    s.occlusionEdge = c.GetFloat("lighting", "occlusion_edge", d.occlusionEdge);
    s.contactRadius = c.GetFloat("lighting", "character_contact_radius", d.contactRadius);
    s.contactStrength = c.GetFloat("lighting", "character_contact_strength", d.contactStrength);
    s.contactSoftness = c.GetFloat("lighting", "character_contact_softness", d.contactSoftness);
    s.contactStretch = c.GetFloat("lighting", "character_contact_stretch", d.contactStretch);
    s.contactFade = c.GetFloat("lighting", "character_contact_fade", d.contactFade);
    return Sanitize(s);
}

/// The light of the sky on a surface in shade (docs/DESIGN.md 6.2, 6.3), three colours in linear light that the shader
/// blends by the height of the normal (shaders/models.hlsl): `down` on a face that looks down, `up` on an upright one's
/// upper half, `flat` on a face that looks straight up. Above, the zenith of the sky as the sky shader draws it, times
/// `strength`, so the shade has the sky's hue and brightness; below, the light the ground throws back (`bounce` of the
/// set, a level of its own). Why the zenith and not the horizon: the shade of the key frame is the violet of the upper
/// sky; with a quarter of the evening's pink horizon in it a wall in shade lost its violet (blue over red 0.8 where the
/// key frame has 1.3 and more).
/// `hue` (the set's sky_light_hue, 0 .. 1) is how much of the zenith's colour the light above keeps; the rest is the grey
/// of the same luminance (Rec. 709 weights). Why: the light multiplies the albedo channel by channel, so a strongly
/// coloured light gives every pale wall nearly the hue of the light itself and the six walls of 6.12 read as one; a
/// greyer light keeps the walls' own hues while the sky above stays as it is drawn.
/// `hueFlat` (sky_light_hue_flat) is the same for a face that looks straight up: the ground, a platform, a pier sees the
/// whole sky over it, and the clear night's ultramarine of 6.11 lives on it, while an upright wall and a pitched roof
/// keep `hue` (the shader takes `flat` in from a tilt of 26 degrees to flat).
/// `bounceFlat` (sky_light_bounce_flat) is the share of the bounce that such a face takes too: the light that sunlit walls and paving hand on to the ground
/// in their shade. Without it a wall in the shade had half of the bounce and the ground at its foot none, so at noon a lane in the shade was nearly black.
struct SkyLightColours
{
    float up[3];
    float flat[3];
    float down[3];
};

inline SkyLightColours SkyLightOf(const float zenith[3], const float bounce[3], float strength, float hue, float hueFlat, float bounceFlat = 0.0f)
{
    SkyLightColours c{};
    const float grey = 0.2126f * zenith[0] + 0.7152f * zenith[1] + 0.0722f * zenith[2];
    for (int i = 0; i < 3; ++i)
    {
        c.up[i] = (grey + (zenith[i] - grey) * hue) * strength;
        c.flat[i] = (grey + (zenith[i] - grey) * hueFlat) * strength + bounceFlat * bounce[i];
        c.down[i] = bounce[i];
    }
    return c;
}

/// The style of the set `look` as the registers of the model shader: the amounts of [lighting] times the look of the
/// moment. `plain` (the debug view "plain" of the key L) and a master `style` of 0 give all zeros and a saturation of 1:
/// the plain light. The shafts need the shadows (`shadows` false: none).
inline StyleConstants MakeStyle(const LightingSettings& in, const LightingSet& look, bool plain)
{
    const LightingSettings s = Sanitize(in);
    const float k = plain ? 0.0f : s.style;
    StyleConstants c{};
    c.grade2[0] = s.toon * k;
    c.grade2[1] = s.rim * k;
    c.grade2[2] = 1.0f + (look.saturation - 1.0f) * s.saturation * k;
    c.grade2[3] = look.vignette * s.vignette * k;
    const float blue = 0.2126f * s.nightBlue[0] + 0.7152f * s.nightBlue[1] + 0.0722f * s.nightBlue[2] + 1.0e-4f;
    for (int i = 0; i < 3; ++i)
    {
        c.night[i] = s.nightBlue[i] / blue;
    }
    c.night[3] = look.nightBlue * k;
    c.light[0] = look.clouds * k;
    c.light[2] = (s.shafts && s.shadows) ? look.shafts * k : 0.0f;
    c.light[3] = static_cast<float>(s.shaftSteps);
    for (int i = 0; i < 3; ++i)
    {
        c.hazeTint[i] = look.hazeTint[i];
    }
    c.hazeTint[3] = s.haze * k;
    c.misc[0] = s.wash * k;
    c.misc[1] = s.damp * look.damp * k;
    c.misc[2] = 1.0f + (look.contrast - 1.0f) * s.contrast * k;
    // the soft edge of a step of the sun, in pixels (the shader reads 0 as 1.5)
    c.misc[3] = k > 0.0f ? s.toonEdge : 0.0f;
    c.more[1] = std::min(look.highlight * s.highlight * k, 1.0f);
    // the shape of the steps and the parts are not amounts: the plain view (which turns the steps and the rim off) keeps
    // them as they are
    c.toon[0] = s.toonLow;
    c.toon[1] = s.toonHigh;
    c.toon[2] = s.toonMiddle;
    c.toon[3] = s.rimCity;
    c.art[0] = s.occlusionSun;
    c.art[1] = s.occlusionMiddle;
    c.art[2] = s.occlusionDeep;
    c.art[3] = s.occlusionEdge;
    // a shadow, not an amount of the style: the plain view keeps it, as it keeps the shadow of the sun
    c.contact[0] = s.contactStrength;
    c.contact[1] = s.contactSoftness;
    c.contact[2] = s.contactStretch;
    c.contact[3] = s.contactFade;
    return c;
}

} // namespace dl
