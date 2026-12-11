// LightingSettings.h - every number of the light of the town that is not in the town file: what the config file
// [lighting] says.
// Why:       the town file (tools/map/dlt.py LIGHT) gives the sun, the moon, the sky and the fog of each moment;
//            the game adds the shadows, the point lights, the exposure and the glow, and these are the knobs of them.
//            F5 reloads them.
// Rules:     a value that makes no sense is pulled into a range that works (Sanitize); a missing key keeps the default.
//            The defaults are the ones the lighting was made with: A, the warm evening, as the model has it; B, the
//            cold present, a little darker so that the lamps and the lantern read in it.
// Style:     since 2026-11-26 the light is stylised (shaders/lighting.hlsli, "the style of the light"): the numbers of
//            it are below, `style` is their master and 0 gives the plain light that was before. MakeStyle turns them
//            into the registers that the model shader reads; the colours of the looks of A and B are in StyleLookOf.
//            Since 2026-11-28 (docs/DESIGN.md 6.10) the sun falls on a face in hard steps: `toon` is 1 and `toon_edge`
//            is the soft edge of a step in pixels.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_lighting.cpp).
// UNITS:     metres; texels for the shadow map; the other numbers are factors (1 = as the model says).
#pragma once

#include "core/Config.h"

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
    float shadowStrength =
        0.85f;                 ///< 0 .. 1: how much of the direct light a shadow takes (the sky light is never taken)
    float shadowBias = 3.0f;   ///< texels: depth bias; more takes acne away and lifts the shadow off its object
    float shadowNormal = 1.5f; ///< texels: a surface is moved this far along its normal before the shadow is looked up
    // ---- the point lights
    bool pointLights = true;
    float lampsA = 0.75f; ///< the street lamps in A: lit at dusk, read against the shade of the low sun
    float lampsB = 1.0f;  ///< the street lamps in B: the only light but the moon
    float lantern = 0.35f; ///< the lantern of the traveller (and the lit lamps of the mast and the bells) on what is near (6.10 step 5)
    float lanternGlass = 2.0f; ///< the light of the lantern's glass (scene/LanternModel.h kLanternGlassGlow)
    // ---- the sun, the sky and the air
    float sunA = 0.7f;        ///< the light of the sun of A
    float sunB = 0.5f;        ///< the light of the moon of B
    // The sky light (docs/DESIGN.md 6.3, 6.10): what lights a surface the sun or the moon does not reach is the sky as it
    // is drawn, the colour and the brightness of its zenith (SkyLightOf), times this part. A brighter or bluer sky gives a
    // brighter or bluer shade; nothing else gives the shade its colour.
    float skyLightA = 0.38f;  ///< 0 .. 16: the part of the sky of A that lights the shade
    float skyLightB = 9.5f;   ///< 0 .. 16: ... of B: more than all of it, a licence so the route reads in the moon (6.3)
    float skyBandA = 0.78f;   ///< 0.05 .. 1: the sine of the height at which the sky of A has turned from horizon to zenith
    float skyBandB = 0.35f;   ///< ... of B (low: the dense navy reaches down to a band over the sea)
    // The mist low over the harbour (6.10 step 5): it lies from the sea up to `mistFrom` metres and thins away over the
    // next `mistDepth` metres, so the low town goes pale toward the colour of the sky and the heights stay clear. Its
    // density is the palette's (tools/map/island/palette.py mist).
    float mistFrom = 2.0f;    ///< UNITS: metres over the sea: 0 .. 20, the height up to which the mist is whole
    float mistDepth = 10.0f;  ///< UNITS: metres: 1 .. 60, the height over which it thins to nothing
    float mistLightA = 0.0f;  ///< 0 .. 1: the part of the sun the mist of A scatters toward the eye (its fog is already the bright horizon)
    float mistLightB = 0.20f; ///< ... of the moon in B: the mist is moonlit, paler than the navy horizon it would take alone
    float skyCloudLightA = 1.0f;  ///< 0 .. 1: how much of the sun the high clouds of A take
    float skyCloudLightB = 0.15f; ///< ... of the moon in B: dark streaks over the town, not pale masses
    float sunScatter = 0.5f;  ///< how much of the light of the sun the fog scatters toward the sun: a haze round it
    float starsB = 1.0f;      ///< 0 .. 2: the stars and the falling stars of the clear night of B (shaders/sky.hlsli)
    float skyCloudsA = 1.0f;  ///< 0 .. 1: the painted clouds of the sky of A, lit by the low sun
    float skyCloudsB = 1.0f;  ///< 0 .. 1: ... and of B, lit by the moon
    float seaA = 1.0f;        ///< 0 .. 2: the waves of the sea of A: the long swell before the storm (6.6)
    float seaB = 0.3f;        ///< 0 .. 2: ... and of B: a calm sea that mirrors the sky
    float glintA = 1.4f;      ///< 0 .. 8: the glints of the sun on the water of A (shaders/reflect.hlsli GlintPath, 6.6)
    float glintB = 1.2f;      ///< 0 .. 8: ... and of the moon on the water of B
    float waterLampsA = 0.3f; ///< 0 .. 8: the streaks of the lamps on the water of A (reflect.hlsli LampStreak)
    float waterLampsB = 1.5f; ///< 0 .. 8: ... and of B
    float waterMoon = 0.15f;  ///< 0 .. 1: the height of the moon for the water of B, a sine; 0: the moon of the sky
    float wetLamps = 0.5f;    ///< 0 .. 8: the short sharp images of the lamps in the wet stone of B (6.10 step 4); A is dry
    float lampPool = 0.45f;   ///< 0.1 .. 1: the part of its range a lamp's pool of light reaches (1: the whole range, the old wide pools)
    float glintSpread = 0.03f; ///< 0.001 .. 0.2: how wide the glitter of the sun or the moon spreads, a slope variance
    // ---- the picture
    float exposure = 1.0f; ///< the light is multiplied by this before the shoulder
    float knee = 0.78f;    ///< 0.3 .. 0.98: what is brighter than this is bent toward 1 instead of cut off
    bool halos = true;     ///< a soft glow round a lit lamp
    float haloA = 0.35f;   ///< its strength in A (the sun hides it) ...
    float haloB = 1.0f;    ///< ... and in B
    float haloCore = 0.1f; ///< UNITS: metres: the bright heart of the glow in the air (shaders/lighting.hlsli HaloScatter)
    // ---- the style of the light (every amount 0 .. 1 unless said; 0 is the plain light)
    float style = 1.0f;     ///< the master of all of it: 0 is the plain light, 1 the style as set below
    float toon = 1.0f;      ///< the sun falls on a face in hard steps (three tones) instead of a smooth slope
    float toonEdge = 1.5f;  ///< 0.25 .. 6: pixels: the soft edge of a step of the sun on a round thing
    float rim = 0.28f;      ///< the rim of an edge that faces the light (the stone of the city has a third of it)
    float cloudsA = 0.38f;  ///< the part of the sun that a cloud takes in A: patches of shadow that drift
    float cloudsB = 0.28f;  ///< ... and in B
    float lampRings = 0.6f; ///< the pool of a lamp in rings, with a whiter core and an amber edge
    bool shafts = true;     ///< rays of light in the air (they need the shadows)
    float shaftsA = 0.55f;  ///< their strength in A ...
    float shaftsB = 0.40f;  ///< ... and in B
    int shaftSteps = 14;    ///< samples along a ray of sight: 4 .. 32 (the cost of the shafts)
    float saturation =
        1.2f; ///< 0 .. 2: how much of the colour push of the look is used (0: none, 1: as set in StyleLookOf)
    float contrast = 1.0f;  ///< 0 .. 2: how much of the contrast of the look is used
    float vignette = 1.0f;  ///< 0 .. 2: how much of the dark corner of the look is used
    float wash = 0.9f;      ///< the painted blotches of the stone (value and hue; tall stains on a wall)
    float damp = 0.5f;      ///< the stone near the water darker and cooler (B has twice as much as A)
    float haze = 0.85f;     ///< the far haze leans toward the hue of StyleLookOf: the distance has its own hue
    float farFog = 1.0f;    ///< 0 .. 4: how much of the extra fog of the far distance of the look is used (0: none)
    float highlight = 1.0f; ///< 0 .. 2: how much of the pull of a very bright light to grey is used
    // ---- the shape of the style (shaders/lighting.hlsli, models.hlsl): not amounts, so the plain view keeps them
    float toonLow = 0.14f;    ///< UNITS: cosine to the sun: below it a face has none of the sun (ToonRampEdge)
    float toonHigh = 0.52f;   ///< UNITS: cosine: from it a face has all of the sun
    float toonMiddle = 0.46f; ///< 0 .. 1: the part of the sun between the two steps
    float rimCity = 0.35f;    ///< 0 .. 1: the part of the rim the stone of the city has (what keeps its colour has all)
    float occlusionSun = 0.35f; ///< 0 .. 1: how much of the occlusion map of the hand-made town also darkens the sun
    float characterRim = 0.35f; ///< 0 .. 2: the rim of a character on its side toward the sun (CharacterRim); an amount
    float characterRimWidth = 0.2f; ///< UNITS: cosine to the eye: how far in from the outline the rim of a character reaches
    float characterSaturation = 0.6f; ///< 0 .. 1: how much of its own colour a character's texture keeps (CharacterAlbedo); an amount
    float characterSkyFill = 0.5f;    ///< 0 .. 1: the sky's own colour added where the sun misses a character (CharacterSkyFill)
    float characterTerminator = 0.12f; ///< UNITS: cosine to the sun: the least width of the edge of a step on a character (0: as the town)
    float contactRadius = 0.35f;   ///< UNITS: metres: the radius of the contact shadow under the traveller's feet (0: none)
    float contactStrength = 0.75f; ///< 0 .. 1: how much of the light it takes at its middle (ContactShade)
    float contactSoftness = 0.6f;  ///< 0.05 .. 1: the part of the radius its edge fades over (1: a gradient from the middle)
    float contactStretch = 0.0f;   ///< 0 .. 3: how much longer it is away from the sun or the moon (0: a round disc)
    float contactFade = 0.6f;      ///< UNITS: metres: the height above or below the feet over which it fades (a jump, a step)
    float lanternEdge[3] = {1.0f, 0.72f, 0.36f}; ///< linear: the warm edge of the circle of the lantern
};

/// The look of one moment beyond its palette: the hue of the far haze and the shape of the grade. No number here moves
/// the hue of a colour of the scene: that is the palette's (tools/map/island/palette.py).
struct StyleLook
{
    float hazeTint[3]; ///< the colour whose hue the haze leans to far away (its brightness is kept)
    float dampScale;   ///< the damp of the stone near the water, as a part of `damp`
    float saturation;  ///< 1 = as it is
    float contrast;    ///< 1 = as it is (above 1: deeper darks and lighter lights)
    float vignette;    ///< 0 .. 1: how much darker the corners are
    float farFog;      ///< 0 .. 1: the extra fog far away, from 100 m to 280 m (at full style): the distance goes pale
    float highlight;   ///< 0 .. 1: how far a light over the knee goes to the grey of its brightness
};

/// A: the warm evening: shadows mauve-violet, the lights gold. B: the present, weathered stone in the light of the
/// moon: shadows blue-violet (the moon's sky), the lights silver with a trace of cyan, the haze a pale grey-blue.
/// (Passes 1 to 5 had saturation 1.25, contrast 1.22 and a teal haze: a night of ice.) 2026-11-28 (6.10): the shadow of
/// A a little lighter, B with less contrast so that its deepest dark is not below L* 12; the numbers are held to the
/// values of 6.10 by tests/test_style.cpp (TestLook). S3: the distance of A is lavender and pale (a haze that leans
/// to a hue, extra fog far away), its contrast a little higher; the distance of B has no far fog and leans to the
/// hue of its horizon. S3 (cooler): the shade of A is bluer (the cool fill 1.50 where it was 1.26, the darks 1.28 and
/// 0.80 of the way where they were 1.18 and 0.70): the blue over red of the shadow of a wall is 1.5 where it was 1.0,
/// and the sunny wall, the ground and the sun are not changed (TestLook). 2026-12-11 (6.10, the palette): the cool fill
/// and the tones are white: the hue of a moment is its palette (tools/map/island/palette.py), the grade moves none.
/// 2026-12-11 (6.10, the sky as the main light): the white fill and tones are gone; the shade takes its hue from the sky
/// (SkyLightOf).
inline StyleLook StyleLookOf(int layer)
{
    if (layer == 0)
    {
        return StyleLook{{0.46f, 0.38f, 0.56f},
                         0.5f,
                         1.12f,
                         1.14f,
                         0.20f,
                         0.50f,
                         0.70f};
    }
    return StyleLook{{0.46f, 0.63f, 0.90f},
                     0.8f,
                     1.06f,
                     1.06f,
                     0.30f,
                     0.0f,
                     0.30f};
}

/// What the model shader reads for the style (cbuffer Frame, from gradeParams2 on: shaders/models.hlsl). Four floats
/// each.
struct StyleConstants
{
    float grade2[4];   ///< x: the sun in hard steps, y: the rim, z: saturation, w: vignette
    float light[4];    ///< x: the clouds, y: the rings of a lamp, z: the light shafts, w: their samples
    float hazeTint[4]; ///< rgb: the colour whose hue the haze leans to far away, a: how far
    float misc[4];     ///< x: the painted blotches, y: the damp near the water, z: the contrast, w: the edge (pixels)
    float more[4];     ///< x: the extra fog of the far distance, y: a bright light to grey, zw: reserved
    float toon[4];     ///< x, y: the cosines of the two steps of the sun, z: the part between them, w: the rim of the city
    float art[4];      ///< x: how much of the occlusion map darkens the sun, y: the rim of a character, z: its width, w: unused
    float edge[4];     ///< rgb: the colour of the edge of the circle of the lantern (linear), a: unused
    float character[4]; ///< x: the colour a character's texture keeps, y: the sky in its shade, z: the least edge of a step, w: unused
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
    s.shadowStrength = LightingClamp(in.shadowStrength, 0.0f, 1.0f, d.shadowStrength);
    s.shadowBias = LightingClamp(in.shadowBias, 0.0f, 20.0f, d.shadowBias);
    s.shadowNormal = LightingClamp(in.shadowNormal, 0.0f, 10.0f, d.shadowNormal);
    s.lampsA = LightingClamp(in.lampsA, 0.0f, 8.0f, d.lampsA);
    s.lampsB = LightingClamp(in.lampsB, 0.0f, 8.0f, d.lampsB);
    s.lantern = LightingClamp(in.lantern, 0.0f, 8.0f, d.lantern);
    s.lanternGlass = LightingClamp(in.lanternGlass, 0.0f, 8.0f, d.lanternGlass);
    s.sunA = LightingClamp(in.sunA, 0.0f, 4.0f, d.sunA);
    s.sunB = LightingClamp(in.sunB, 0.0f, 4.0f, d.sunB);
    s.skyLightA = LightingClamp(in.skyLightA, 0.0f, 16.0f, d.skyLightA);
    s.skyLightB = LightingClamp(in.skyLightB, 0.0f, 16.0f, d.skyLightB);
    s.skyBandA = LightingClamp(in.skyBandA, 0.05f, 1.0f, d.skyBandA);
    s.skyBandB = LightingClamp(in.skyBandB, 0.05f, 1.0f, d.skyBandB);
    s.mistFrom = LightingClamp(in.mistFrom, 0.0f, 20.0f, d.mistFrom);
    s.mistDepth = LightingClamp(in.mistDepth, 1.0f, 60.0f, d.mistDepth);
    s.mistLightA = LightingClamp(in.mistLightA, 0.0f, 1.0f, d.mistLightA);
    s.mistLightB = LightingClamp(in.mistLightB, 0.0f, 1.0f, d.mistLightB);
    s.skyCloudLightA = LightingClamp(in.skyCloudLightA, 0.0f, 1.0f, d.skyCloudLightA);
    s.skyCloudLightB = LightingClamp(in.skyCloudLightB, 0.0f, 1.0f, d.skyCloudLightB);
    s.sunScatter = LightingClamp(in.sunScatter, 0.0f, 2.0f, d.sunScatter);
    s.starsB = LightingClamp(in.starsB, 0.0f, 2.0f, d.starsB);
    s.skyCloudsA = LightingClamp(in.skyCloudsA, 0.0f, 1.0f, d.skyCloudsA);
    s.skyCloudsB = LightingClamp(in.skyCloudsB, 0.0f, 1.0f, d.skyCloudsB);
    s.seaA = LightingClamp(in.seaA, 0.0f, 2.0f, d.seaA);
    s.seaB = LightingClamp(in.seaB, 0.0f, 2.0f, d.seaB);
    s.glintA = LightingClamp(in.glintA, 0.0f, 8.0f, d.glintA);
    s.glintB = LightingClamp(in.glintB, 0.0f, 8.0f, d.glintB);
    s.waterLampsA = LightingClamp(in.waterLampsA, 0.0f, 8.0f, d.waterLampsA);
    s.waterLampsB = LightingClamp(in.waterLampsB, 0.0f, 8.0f, d.waterLampsB);
    s.waterMoon = LightingClamp(in.waterMoon, 0.0f, 1.0f, d.waterMoon);
    s.wetLamps = LightingClamp(in.wetLamps, 0.0f, 8.0f, d.wetLamps);
    s.lampPool = LightingClamp(in.lampPool, 0.1f, 1.0f, d.lampPool);
    s.glintSpread = LightingClamp(in.glintSpread, 0.001f, 0.2f, d.glintSpread);
    s.exposure = LightingClamp(in.exposure, 0.1f, 4.0f, d.exposure);
    s.knee = LightingClamp(in.knee, 0.3f, 0.98f, d.knee);
    s.haloA = LightingClamp(in.haloA, 0.0f, 4.0f, d.haloA);
    s.haloB = LightingClamp(in.haloB, 0.0f, 4.0f, d.haloB);
    s.haloCore = LightingClamp(in.haloCore, 0.02f, 1.0f, d.haloCore);
    s.style = LightingClamp(in.style, 0.0f, 1.0f, d.style);
    s.toon = LightingClamp(in.toon, 0.0f, 1.0f, d.toon);
    s.toonEdge = LightingClamp(in.toonEdge, 0.25f, 6.0f, d.toonEdge);
    s.rim = LightingClamp(in.rim, 0.0f, 2.0f, d.rim);
    s.cloudsA = LightingClamp(in.cloudsA, 0.0f, 0.9f, d.cloudsA);
    s.cloudsB = LightingClamp(in.cloudsB, 0.0f, 0.9f, d.cloudsB);
    s.lampRings = LightingClamp(in.lampRings, 0.0f, 1.0f, d.lampRings);
    s.shaftsA = LightingClamp(in.shaftsA, 0.0f, 3.0f, d.shaftsA);
    s.shaftsB = LightingClamp(in.shaftsB, 0.0f, 3.0f, d.shaftsB);
    s.shaftSteps = std::clamp(in.shaftSteps, 4, 32);
    s.saturation = LightingClamp(in.saturation, 0.0f, 2.0f, d.saturation);
    s.contrast = LightingClamp(in.contrast, 0.0f, 2.0f, d.contrast);
    s.vignette = LightingClamp(in.vignette, 0.0f, 2.0f, d.vignette);
    s.wash = LightingClamp(in.wash, 0.0f, 1.0f, d.wash);
    s.damp = LightingClamp(in.damp, 0.0f, 1.0f, d.damp);
    s.haze = LightingClamp(in.haze, 0.0f, 1.0f, d.haze);
    s.farFog = LightingClamp(in.farFog, 0.0f, 4.0f, d.farFog);
    s.highlight = LightingClamp(in.highlight, 0.0f, 2.0f, d.highlight);
    s.toonLow = LightingClamp(in.toonLow, 0.0f, 1.0f, d.toonLow);
    s.toonHigh = LightingClamp(in.toonHigh, s.toonLow, 1.0f, d.toonHigh); // never below the first step
    s.toonMiddle = LightingClamp(in.toonMiddle, 0.0f, 1.0f, d.toonMiddle);
    s.rimCity = LightingClamp(in.rimCity, 0.0f, 1.0f, d.rimCity);
    s.occlusionSun = LightingClamp(in.occlusionSun, 0.0f, 1.0f, d.occlusionSun);
    s.characterRim = LightingClamp(in.characterRim, 0.0f, 2.0f, d.characterRim);
    s.characterRimWidth = LightingClamp(in.characterRimWidth, 0.01f, 1.0f, d.characterRimWidth);
    s.characterSaturation = LightingClamp(in.characterSaturation, 0.0f, 1.0f, d.characterSaturation);
    s.characterSkyFill = LightingClamp(in.characterSkyFill, 0.0f, 1.0f, d.characterSkyFill);
    s.characterTerminator = LightingClamp(in.characterTerminator, 0.0f, 0.5f, d.characterTerminator);
    s.contactRadius = LightingClamp(in.contactRadius, 0.0f, 2.0f, d.contactRadius);
    s.contactStrength = LightingClamp(in.contactStrength, 0.0f, 1.0f, d.contactStrength);
    s.contactSoftness = LightingClamp(in.contactSoftness, 0.05f, 1.0f, d.contactSoftness); // never 0: smoothstep needs an edge
    s.contactStretch = LightingClamp(in.contactStretch, 0.0f, 3.0f, d.contactStretch);
    s.contactFade = LightingClamp(in.contactFade, 0.05f, 3.0f, d.contactFade);
    for (int i = 0; i < 3; ++i)
    {
        s.lanternEdge[i] = LightingClamp(in.lanternEdge[i], 0.0f, 4.0f, d.lanternEdge[i]);
    }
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
    s.shadowStrength = c.GetFloat("lighting", "shadow_strength", d.shadowStrength);
    s.shadowBias = c.GetFloat("lighting", "shadow_bias", d.shadowBias);
    s.shadowNormal = c.GetFloat("lighting", "shadow_normal", d.shadowNormal);
    s.pointLights = c.GetBool("lighting", "point_lights", d.pointLights);
    s.lampsA = c.GetFloat("lighting", "lamps_a", d.lampsA);
    s.lampsB = c.GetFloat("lighting", "lamps_b", d.lampsB);
    s.lantern = c.GetFloat("lighting", "lantern", d.lantern);
    s.lanternGlass = c.GetFloat("lighting", "lantern_glass", d.lanternGlass);
    s.sunA = c.GetFloat("lighting", "sun_a", d.sunA);
    s.sunB = c.GetFloat("lighting", "sun_b", d.sunB);
    s.skyLightA = c.GetFloat("lighting", "sky_light_a", d.skyLightA);
    s.skyLightB = c.GetFloat("lighting", "sky_light_b", d.skyLightB);
    s.skyBandA = c.GetFloat("lighting", "sky_band_a", d.skyBandA);
    s.skyBandB = c.GetFloat("lighting", "sky_band_b", d.skyBandB);
    s.mistFrom = c.GetFloat("lighting", "mist_from", d.mistFrom);
    s.mistDepth = c.GetFloat("lighting", "mist_depth", d.mistDepth);
    s.mistLightA = c.GetFloat("lighting", "mist_light_a", d.mistLightA);
    s.mistLightB = c.GetFloat("lighting", "mist_light_b", d.mistLightB);
    s.skyCloudLightA = c.GetFloat("lighting", "sky_cloud_light_a", d.skyCloudLightA);
    s.skyCloudLightB = c.GetFloat("lighting", "sky_cloud_light_b", d.skyCloudLightB);
    s.sunScatter = c.GetFloat("lighting", "sun_scatter", d.sunScatter);
    s.starsB = c.GetFloat("lighting", "stars_b", d.starsB);
    s.skyCloudsA = c.GetFloat("lighting", "sky_clouds_a", d.skyCloudsA);
    s.skyCloudsB = c.GetFloat("lighting", "sky_clouds_b", d.skyCloudsB);
    s.seaA = c.GetFloat("lighting", "sea_a", d.seaA);
    s.seaB = c.GetFloat("lighting", "sea_b", d.seaB);
    s.glintA = c.GetFloat("lighting", "glint_a", d.glintA);
    s.glintB = c.GetFloat("lighting", "glint_b", d.glintB);
    s.waterLampsA = c.GetFloat("lighting", "water_lamps_a", d.waterLampsA);
    s.waterLampsB = c.GetFloat("lighting", "water_lamps_b", d.waterLampsB);
    s.waterMoon = c.GetFloat("lighting", "water_moon", d.waterMoon);
    s.wetLamps = c.GetFloat("lighting", "wet_lamps", d.wetLamps);
    s.lampPool = c.GetFloat("lighting", "lamp_pool", d.lampPool);
    s.glintSpread = c.GetFloat("lighting", "glint_spread", d.glintSpread);
    s.exposure = c.GetFloat("lighting", "exposure", d.exposure);
    s.knee = c.GetFloat("lighting", "knee", d.knee);
    s.halos = c.GetBool("lighting", "halos", d.halos);
    s.haloA = c.GetFloat("lighting", "halo_a", d.haloA);
    s.haloB = c.GetFloat("lighting", "halo_b", d.haloB);
    s.haloCore = c.GetFloat("lighting", "halo_core", d.haloCore);
    s.style = c.GetFloat("lighting", "style", d.style);
    s.toon = c.GetFloat("lighting", "toon", d.toon);
    s.toonEdge = c.GetFloat("lighting", "toon_edge", d.toonEdge);
    s.rim = c.GetFloat("lighting", "rim", d.rim);
    s.cloudsA = c.GetFloat("lighting", "clouds_a", d.cloudsA);
    s.cloudsB = c.GetFloat("lighting", "clouds_b", d.cloudsB);
    s.lampRings = c.GetFloat("lighting", "lamp_rings", d.lampRings);
    s.shafts = c.GetBool("lighting", "shafts", d.shafts);
    s.shaftsA = c.GetFloat("lighting", "shafts_a", d.shaftsA);
    s.shaftsB = c.GetFloat("lighting", "shafts_b", d.shaftsB);
    s.shaftSteps = c.GetInt("lighting", "shaft_steps", d.shaftSteps);
    s.saturation = c.GetFloat("lighting", "saturation", d.saturation);
    s.contrast = c.GetFloat("lighting", "contrast", d.contrast);
    s.vignette = c.GetFloat("lighting", "vignette", d.vignette);
    s.wash = c.GetFloat("lighting", "wash", d.wash);
    s.damp = c.GetFloat("lighting", "damp", d.damp);
    s.haze = c.GetFloat("lighting", "haze", d.haze);
    s.farFog = c.GetFloat("lighting", "far_fog", d.farFog);
    s.highlight = c.GetFloat("lighting", "highlight", d.highlight);
    s.toonLow = c.GetFloat("lighting", "toon_low", d.toonLow);
    s.toonHigh = c.GetFloat("lighting", "toon_high", d.toonHigh);
    s.toonMiddle = c.GetFloat("lighting", "toon_middle", d.toonMiddle);
    s.rimCity = c.GetFloat("lighting", "rim_city", d.rimCity);
    s.occlusionSun = c.GetFloat("lighting", "occlusion_sun", d.occlusionSun);
    s.characterRim = c.GetFloat("lighting", "character_rim", d.characterRim);
    s.characterRimWidth = c.GetFloat("lighting", "character_rim_width", d.characterRimWidth);
    s.characterSaturation = c.GetFloat("lighting", "character_saturation", d.characterSaturation);
    s.characterSkyFill = c.GetFloat("lighting", "character_sky_fill", d.characterSkyFill);
    s.characterTerminator = c.GetFloat("lighting", "character_terminator", d.characterTerminator);
    s.contactRadius = c.GetFloat("lighting", "character_contact_radius", d.contactRadius);
    s.contactStrength = c.GetFloat("lighting", "character_contact_strength", d.contactStrength);
    s.contactSoftness = c.GetFloat("lighting", "character_contact_softness", d.contactSoftness);
    s.contactStretch = c.GetFloat("lighting", "character_contact_stretch", d.contactStretch);
    s.contactFade = c.GetFloat("lighting", "character_contact_fade", d.contactFade);
    s.lanternEdge[0] = c.GetFloat("lighting", "lantern_edge_r", d.lanternEdge[0]);
    s.lanternEdge[1] = c.GetFloat("lighting", "lantern_edge_g", d.lanternEdge[1]);
    s.lanternEdge[2] = c.GetFloat("lighting", "lantern_edge_b", d.lanternEdge[2]);
    return Sanitize(s);
}

/// The light of the sky on a surface in shade (docs/DESIGN.md 6.3, 6.10), two colours in linear light that the shader
/// blends by the height of the normal (shaders/models.hlsl: skyDown on a face that looks down, skyUp on one that looks
/// up): above, the zenith of the sky as the sky shader draws it, times `strength`, so the shade has the sky's hue and
/// brightness; below, the light the ground throws back (`bounce`, a level of its own in the palette). Why the zenith and
/// not the horizon: the shade of the key frame is the violet of the upper sky; with a quarter of A's pink horizon in it a
/// wall in shade lost its violet (blue over red 0.8 where the key frame has 1.3 and more).
struct SkyLightColours
{
    float up[3];
    float down[3];
};

inline SkyLightColours SkyLightOf(const float zenith[3], const float bounce[3], float strength)
{
    SkyLightColours c{};
    for (int i = 0; i < 3; ++i)
    {
        c.up[i] = zenith[i] * strength;
        c.down[i] = bounce[i];
    }
    return c;
}

/// The style of moment `layer` (0 = A, 1 = B) as the registers of the model shader. `plain` (the debug view "plain" of
/// the key L) and a master `style` of 0 give all zeros and a saturation of 1: the plain light. The shafts need the
/// shadows (`shadows` false: none).
inline StyleConstants MakeStyle(const LightingSettings& in, int layer, bool plain)
{
    const LightingSettings s = Sanitize(in);
    const float k = plain ? 0.0f : s.style;
    const StyleLook look = StyleLookOf(layer == 0 ? 0 : 1);
    StyleConstants c{};
    c.grade2[0] = s.toon * k;
    c.grade2[1] = s.rim * k;
    c.grade2[2] = 1.0f + (look.saturation - 1.0f) * s.saturation * k;
    c.grade2[3] = look.vignette * s.vignette * k;
    c.light[0] = (layer == 0 ? s.cloudsA : s.cloudsB) * k;
    c.light[1] = s.lampRings * k;
    c.light[2] = (s.shafts && s.shadows) ? (layer == 0 ? s.shaftsA : s.shaftsB) * k : 0.0f;
    c.light[3] = static_cast<float>(s.shaftSteps);
    for (int i = 0; i < 3; ++i)
    {
        c.hazeTint[i] = look.hazeTint[i];
    }
    c.hazeTint[3] = s.haze * k;
    c.misc[0] = s.wash * k;
    c.misc[1] = s.damp * look.dampScale * k;
    c.misc[2] = 1.0f + (look.contrast - 1.0f) * s.contrast * k;
    // the soft edge of a step of the sun, in pixels (the shader reads 0 as 1.5)
    c.misc[3] = k > 0.0f ? s.toonEdge : 0.0f;
    c.more[0] = std::min(look.farFog * s.farFog * k, 1.0f); // a part of the light, never more than all of it
    c.more[1] = std::min(look.highlight * s.highlight * k, 1.0f);
    // the shape of the steps and the parts are not amounts: the plain view (which turns the steps and the rim off) keeps
    // them as they are
    c.toon[0] = s.toonLow;
    c.toon[1] = s.toonHigh;
    c.toon[2] = s.toonMiddle;
    c.toon[3] = s.rimCity;
    c.art[0] = s.occlusionSun;
    c.art[1] = s.characterRim * k; // an amount: the plain view has none, as it has no rim of the town
    c.art[2] = s.characterRimWidth;
    for (int i = 0; i < 3; ++i)
    {
        c.edge[i] = s.lanternEdge[i];
    }
    // amounts: the plain view shows a character's texture as it is, with no sky fill and the town's edges
    c.character[0] = 1.0f + (s.characterSaturation - 1.0f) * k;
    c.character[1] = s.characterSkyFill * k;
    c.character[2] = s.characterTerminator * k;
    // a shadow, not an amount of the style: the plain view keeps it, as it keeps the shadow of the sun
    c.contact[0] = s.contactStrength;
    c.contact[1] = s.contactSoftness;
    c.contact[2] = s.contactStretch;
    c.contact[3] = s.contactFade;
    return c;
}

} // namespace dl
