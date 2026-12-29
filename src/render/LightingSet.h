// LightingSet.h - the light of one moment of the day (docs/DESIGN.md 6.4, 12.1): the sun or the moon, the sky, the air,
// the water, the lamps, the grade of the moment and its rain. Four sets, one section of the config each: [light.noon],
// [light.evening], [light.night] (the storm night) and [light.clear] (the clear night). F5 reloads them.
// Why:       one world, four lightings: between two moments only the light changes, so every number that differs by
//            moment is here and the renderer looks up the set of a picture (render/ModelsScene.cpp MakeFrame) instead
//            of testing which moment it draws. Rejected: the light in the town file (tools/map/dlt.py), because each
//            change rebuilt the 39 MB file and could not be reloaded live.
// Rules:     a value that makes no sense is pulled into a range that works (Sanitize); a missing key keeps the default
//            of the struct, a plain neutral light (the four sections of config/default.ini give every key).
// Colours:   written in the config as sRGB ("#RRGGBB", or three numbers that may pass 1 for a light brighter than
//            white), kept here LINEAR (docs/CONVENTIONS.md), turned as the town's colours are (batch_detail::SrgbToLinear).
//            `hazeTint` is the exception: three linear numbers of which only the hue counts.
// What is the same in every moment (the shadow map, the exposure, the style's masters) stays in [lighting]
// (render/LightingSettings.h).
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_look.cpp TestLightingSets, TestLook).
#pragma once

#include "core/Config.h"
#include "render/StaticBatch.h" // batch_detail::SrgbToLinear

#include <algorithm>
#include <array>
#include <bit>
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <iterator>
#include <string>
#include <type_traits>

namespace dl
{

/// The four lightings (DESIGN 6.4), the index of a set.
constexpr int kLightNoon = 0;
constexpr int kLightEvening = 1;
constexpr int kLightNight = 2; ///< the storm night
constexpr int kLightClear = 3; ///< the clear night, the sea glowing
constexpr int kLightingCount = 4;

/// The name of each set: its section is "light." + the name, and `--light NAME` (main.cpp) forces it.
constexpr const char* kLightingNames[kLightingCount] = {"noon", "evening", "night", "clear"};

struct LightingSet
{
    // ---- the sun or the moon
    float toLight[3] = {0.0f, 1.0f, 0.0f};   ///< from a surface toward the light (made unit length when drawn)
    float sunColour[3] = {1.0f, 1.0f, 1.0f}; ///< LINEAR: the colour of the light
    float sun = 1.0f;                        ///< 0 .. 4: its strength (1 = the colour as it is)
    float sunHalo = 1.0f;                    ///< 0 .. 2: the glow of the sky round the sun or the moon (shaders/atmosphere.hlsli)
    // ---- the sky, and the shade it lights
    float skyTop[3] = {0.05f, 0.1f, 0.3f};  ///< LINEAR: the zenith; it lights the shade too (SkyLightOf)
    float horizon[3] = {0.3f, 0.3f, 0.3f};  ///< LINEAR: the band over the horizon, the colour of the fog and the background
    float bounce[3] = {0.04f, 0.04f, 0.04f}; ///< LINEAR: the light the ground throws back up
    float skyLight = 1.0f;      ///< 0 .. 16: the part of the zenith that lights the shade
    float skyLightHue = 1.0f;   ///< 0 .. 1: how much of the zenith's hue that light keeps (0: a grey as bright; SkyLightOf)
    float skyLightHueFlat = 1.0f; ///< 0 .. 1: the same on a face that looks straight up, which sees the whole sky (SkyLightOf)
    float skyLightBounceFlat = 0.0f; ///< 0 .. 1: the share of the bounce that such a face takes too (SkyLightOf)
    float skySide = 0.0f;       ///< 0 .. 0.9: how much more sky light an upright face gets on the side of the sun, and less on the other (shaders/lighting.hlsli SkySide)
    float skyBand = 0.5f;       ///< 0.05 .. 1: the sine of the height at which the sky has turned from horizon to zenith
    float skyClouds = 0.0f;     ///< 0 .. 1: the clouds and the banks of the sky, how strong (shaders/sky.hlsli)
    float skyCloudCover = 0.0f; ///< 0 .. 1: how many of the heaps of cumulus stand in the sky (0: none)
    float skyCloudLight = 1.0f; ///< 0 .. 1: how much of the sun or the moon the clouds take
    float skyCloudShade = 0.85f; ///< 0.2 .. 1.5: the value of the shaded side of a cloud, a part of the sky's own
    float skyCloudRim[3] = {1.0f, 1.0f, 1.0f}; ///< LINEAR: the rim of a cumulus on the sun's side round a low sun (unused under a high one)
    float stars = 0.0f;         ///< 0 .. 2: the stars and the falling stars (shaders/sky.hlsli)
    // ---- the air
    // The fog (6.3): its density at the sea is `fog`, e times less every `fogHeight` metres over it, so the harbour lies in a thin haze and the
    // heights are clear; the first `fogStart` metres before the eye have none (shaders/lighting.hlsli FogAmount).
    float fog = 0.024f;       ///< UNITS: 1 / metres: 0 .. 0.05
    float fogHeight = 12.0f;  ///< UNITS: metres: 1 .. 200
    float fogStart = 55.0f;   ///< UNITS: metres: 0 .. 500
    float fogMost = 0.5f;   ///< 0 .. 1: the most it takes of the light of a far point
    float fogSky = 0.0f;      ///< 0 .. 1: the tangent of the height at which the fog reads the colour of the sky: 0 at the horizon behind the thing seen
    float clouds = 0.0f;    ///< 0 .. 0.9: the part of the sun a drifting cloud takes (patches of shadow)
    float shafts = 0.0f;    ///< 0 .. 3: the rays of light in the air ([lighting] shafts and shadows on)
    // ---- the water (DESIGN 6.6)
    float sea = 1.0f;        ///< 0 .. 2: the ripples on the waves (0 a mirror)
    float swell[3] = {0.08f, 24.0f, 20.0f}; ///< the swell of the sea (shaders/seawaves.hlsli): its height (metres, 0 .. 0.3), its length
                                            ///< (metres, 4 .. 80) and the bearing it runs toward (degrees from north toward east)
    float wind = 20.0f;      ///< the bearing the wind runs toward (degrees from north toward east): the ripples spread round it
                             ///< (shaders/seawaves.hlsli SeaSpread) and the gusts in the plants run with it (shaders/wind.hlsli)
    float windStrength = 0.0f; ///< 0 .. 1: how strongly it moves the plants (shaders/wind.hlsli); 1 = the storm
    float seaCrests = 0.0f;  ///< 0 .. 1: the pale patches of broken water on the open sea (shaders/seawaves.hlsli SeaOpenCrests):
                             ///< the storm night only
    float seaFoam = 1.0f;    ///< 0 .. 1: how bright the foam of the sea is, a part of white in the light of the set (shaders/water.hlsli SeaShade)
    float glint = 1.0f;      ///< 0 .. 8: the image of the sun or the moon on the water (shaders/water.hlsli WaterLights)
    float waterLamps = 1.0f; ///< 0 .. 8: the images of the lamps on the water
    float seaGlow = 0.0f;    ///< 0 .. 4: the glow of the sea from inside (shaders/seaglow.hlsli); 1 = its colour as it is on the screen
    float seaGlowDark = 1.0f; ///< 0 .. 4: what the energy of that glow counts for when the lights of the island are out (render/IslandLights.h)
    float outDim = 1.0f;     ///< 0 .. 1: what is left of the sky, its light and the moon's on the festival night when the lights of the island are out: the sail and the glowing sea carry it
    float seaGlowColour[3] = {0.386f, 0.939f, 0.991f}; ///< LINEAR: the colour of that glow (#A7F8FE)
    float seaGlowFade = 0.6f; ///< UNITS: seconds: the glow's energy falls by e over this (render/SeaEnergy.h SeaEnergyKeep)
    float seaShallow[3] = {0.162f, 0.738f, 0.847f}; ///< LINEAR: the sea's own colour seen steeply, as it is on the screen (#70DFED)
    float seaDeep[3] = {0.056f, 0.407f, 0.738f};    ///< LINEAR: the sea's own colour toward the horizon (#43ABDF; reflect.hlsli SeaBody)
    // ---- the lamps of the streets
    float lamps = 1.0f; ///< 0 .. 8: their strength (0: unlit)
    float halo = 1.0f;  ///< 0 .. 4: the glow of a lit lamp in the air
    // ---- the windows (DESIGN 6.11): the share lit, by the draw of each window (scene/SceneData.h WindowDraw), and their light
    float windows = 0.0f;                          ///< 0 .. 1: the share of the windows lit (0: every glass mirrors the sky)
    float windowColour[3] = {1.0f, 0.6f, 0.25f};   ///< LINEAR: the colour of a lit window
    float windowGlow = 1.0f;                       ///< 0 .. 4: its strength (1 = the colour as it is)
    // ---- the grade of the moment (the look beyond the palette: only nightBlue moves a hue of the scene, that of a dim grey)
    float hazeTint[3] = {1.0f, 1.0f, 1.0f}; ///< linear: the colour whose hue the sky at the horizon leans to (its brightness kept)
    float damp = 0.5f;           ///< 0 .. 2: the damp of the stone near the water, as a part of [lighting] damp
    float saturation = 1.0f;     ///< 0.5 .. 2: 1 = as it is
    float contrast = 1.0f;       ///< 0.5 .. 2: 1 = as it is (above 1: deeper darks and lighter lights)
    float vignette = 0.0f;       ///< 0 .. 1: how much darker the corners are
    float highlight = 0.0f;      ///< 0 .. 1: how far a light over the knee goes to the grey of its brightness
    float black = 0.0f;          ///< LINEAR: 0 .. 0.05: the neutral light the darkest place of the picture keeps (6.2)
    float nightBlue = 0.0f;      ///< 0 .. 1: how much of the night's blue a dim grey takes ([lighting] night_blue; 6.11)
    float bloomThreshold = 1.0f; ///< 0 .. 8: the light after the exposure at which a pixel starts to glow ([bloom])
    // ---- the figures (DESIGN 6.7; render/CharacterLook.h MakeToonConstants)
    float figureLight = 1.0f; ///< 0.05 .. 8: the most light the sun and the sky together give a figure (FigureExposure)
    float figureLamps = 1.0f; ///< 0.05 .. 8: the most light the lamps and the torch together give one; they come on top
    float figureHue = 0.35f;  ///< 0 .. 1: how much of the hue of every light a figure takes (LightHue)
    float figureTint[3] = {1.0f, 1.0f, 1.0f}; ///< linear, 0 .. 4: what the sun and the sky are multiplied by on a figure; only its hue counts (MakeToonConstants)
    float figureRim = 1.0f;   ///< 0 .. 4: the band of light along the outline, as a part of [character] rim
    // ---- the weather
    float rain = 0.0f; ///< 0 .. 1: how much of the rain of [rain] falls (0: dry, no wet look)
};

/// The index of the set called `name` ("noon", "evening", "night", "clear"), -1 for another name.
inline int LightingByName(const std::string& name)
{
    for (int i = 0; i < kLightingCount; ++i)
    {
        if (name == kLightingNames[i])
        {
            return i;
        }
    }
    return -1;
}

namespace lighting_detail
{

inline float Clamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

inline void Clamp3(float v[3], float lo, float hi, const float fallback[3])
{
    for (int i = 0; i < 3; ++i)
    {
        v[i] = Clamp(v[i], lo, hi, fallback[i]);
    }
}

/// Three numbers of the config: "#RRGGBB" (six hex digits, each byte over 255) or three numbers apart by spaces or commas. False (and
/// `out` unchanged) for anything else.
inline bool ParseTriple(const std::string& text, float out[3])
{
    float v[3] = {};
    if (!text.empty() && text[0] == '#')
    {
        if (text.size() != 7)
        {
            return false;
        }
        // six hex digits each checked: strtoul alone would also take "# 12345" or "#-00001" (a space, a sign)
        for (std::size_t i = 1; i < 7; ++i)
        {
            if (std::isxdigit(static_cast<unsigned char>(text[i])) == 0)
            {
                return false;
            }
        }
        const unsigned long rgb = std::strtoul(text.c_str() + 1, nullptr, 16);
        for (int i = 0; i < 3; ++i)
        {
            // as tools/map/town/materials.py hex_colour: the byte over 255 in double precision, then a float
            v[i] = static_cast<float>(static_cast<double>((rgb >> (16 - 8 * i)) & 0xFFu) / 255.0);
        }
    }
    else
    {
        const char* at = text.c_str();
        for (int i = 0; i < 3; ++i)
        {
            while (*at == ' ' || *at == ',')
            {
                ++at;
            }
            char* end = nullptr;
            const double d = std::strtod(at, &end);
            if (end == at)
            {
                return false;
            }
            v[i] = static_cast<float>(d);
            at = end;
        }
        while (*at == ' ')
        {
            ++at;
        }
        if (*at != '\0')
        {
            return false;
        }
    }
    std::copy(v, v + 3, out);
    return true;
}

/// A colour of the config (sRGB) into `out` (linear); `out` keeps its value when the key is missing or malformed.
inline void ReadColour(const Config& c, const std::string& section, const char* key, float out[3])
{
    float srgb[3] = {};
    if (ParseTriple(c.GetString(section, key, ""), srgb))
    {
        for (int i = 0; i < 3; ++i)
        {
            out[i] = batch_detail::SrgbToLinear(srgb[i]);
        }
    }
}

/// Three plain numbers of the config (a direction, a linear tint) into `out`, kept when missing or malformed.
inline void ReadTriple(const Config& c, const std::string& section, const char* key, float out[3])
{
    ParseTriple(c.GetString(section, key, ""), out);
}

} // namespace lighting_detail

inline LightingSet Sanitize(const LightingSet& in)
{
    using lighting_detail::Clamp;
    using lighting_detail::Clamp3;
    const LightingSet d{};
    LightingSet s = in;
    Clamp3(s.toLight, -1.0f, 1.0f, d.toLight);
    if (!(s.toLight[0] * s.toLight[0] + s.toLight[1] * s.toLight[1] + s.toLight[2] * s.toLight[2] > 1.0e-6f))
    {
        std::copy(d.toLight, d.toLight + 3, s.toLight); // no direction: the light from overhead
    }
    Clamp3(s.sunColour, 0.0f, 16.0f, d.sunColour);
    s.sun = Clamp(s.sun, 0.0f, 4.0f, d.sun);
    s.sunHalo = Clamp(s.sunHalo, 0.0f, 2.0f, d.sunHalo);
    Clamp3(s.skyTop, 0.0f, 16.0f, d.skyTop);
    Clamp3(s.horizon, 0.0f, 16.0f, d.horizon);
    Clamp3(s.bounce, 0.0f, 16.0f, d.bounce);
    s.skyLight = Clamp(s.skyLight, 0.0f, 16.0f, d.skyLight);
    s.skyLightHue = Clamp(s.skyLightHue, 0.0f, 1.0f, d.skyLightHue);
    s.skyLightHueFlat = Clamp(s.skyLightHueFlat, 0.0f, 1.0f, d.skyLightHueFlat);
    s.skyLightBounceFlat = Clamp(s.skyLightBounceFlat, 0.0f, 1.0f, d.skyLightBounceFlat);
    s.skySide = Clamp(s.skySide, 0.0f, 0.9f, d.skySide);
    s.skyBand = Clamp(s.skyBand, 0.05f, 1.0f, d.skyBand);
    s.skyClouds = Clamp(s.skyClouds, 0.0f, 1.0f, d.skyClouds);
    s.skyCloudCover = Clamp(s.skyCloudCover, 0.0f, 1.0f, d.skyCloudCover);
    s.skyCloudLight = Clamp(s.skyCloudLight, 0.0f, 1.0f, d.skyCloudLight);
    s.skyCloudShade = Clamp(s.skyCloudShade, 0.2f, 1.5f, d.skyCloudShade);
    Clamp3(s.skyCloudRim, 0.0f, 1.0f, d.skyCloudRim);
    s.stars = Clamp(s.stars, 0.0f, 2.0f, d.stars);
    s.fog = Clamp(s.fog, 0.0f, 0.05f, d.fog);
    s.fogHeight = Clamp(s.fogHeight, 1.0f, 200.0f, d.fogHeight);
    s.fogStart = Clamp(s.fogStart, 0.0f, 500.0f, d.fogStart);
    s.fogMost = Clamp(s.fogMost, 0.0f, 1.0f, d.fogMost);
    s.fogSky = Clamp(s.fogSky, 0.0f, 1.0f, d.fogSky);
    s.clouds = Clamp(s.clouds, 0.0f, 0.9f, d.clouds);
    s.shafts = Clamp(s.shafts, 0.0f, 3.0f, d.shafts);
    s.sea = Clamp(s.sea, 0.0f, 2.0f, d.sea);
    s.swell[0] = Clamp(s.swell[0], 0.0f, 0.3f, d.swell[0]);
    s.swell[1] = Clamp(s.swell[1], 4.0f, 80.0f, d.swell[1]);
    s.swell[2] = Clamp(s.swell[2], -360.0f, 360.0f, d.swell[2]);
    s.wind = Clamp(s.wind, -360.0f, 360.0f, d.wind);
    s.windStrength = Clamp(s.windStrength, 0.0f, 1.0f, d.windStrength);
    s.seaCrests = Clamp(s.seaCrests, 0.0f, 1.0f, d.seaCrests);
    s.seaFoam = Clamp(s.seaFoam, 0.0f, 1.0f, d.seaFoam);
    s.glint = Clamp(s.glint, 0.0f, 8.0f, d.glint);
    s.waterLamps = Clamp(s.waterLamps, 0.0f, 8.0f, d.waterLamps);
    s.seaGlow = Clamp(s.seaGlow, 0.0f, 4.0f, d.seaGlow);
    s.seaGlowDark = Clamp(s.seaGlowDark, 0.0f, 4.0f, d.seaGlowDark);
    s.outDim = Clamp(s.outDim, 0.0f, 1.0f, d.outDim);
    Clamp3(s.seaGlowColour, 0.0f, 1.0f, d.seaGlowColour);
    s.seaGlowFade = Clamp(s.seaGlowFade, 0.1f, 3.0f, d.seaGlowFade);
    Clamp3(s.seaShallow, 0.0f, 1.0f, d.seaShallow);
    Clamp3(s.seaDeep, 0.0f, 1.0f, d.seaDeep);
    s.lamps = Clamp(s.lamps, 0.0f, 8.0f, d.lamps);
    s.halo = Clamp(s.halo, 0.0f, 4.0f, d.halo);
    s.windows = Clamp(s.windows, 0.0f, 1.0f, d.windows);
    Clamp3(s.windowColour, 0.0f, 1.0f, d.windowColour);
    s.windowGlow = Clamp(s.windowGlow, 0.0f, 4.0f, d.windowGlow);
    Clamp3(s.hazeTint, 0.0f, 1.0f, d.hazeTint);
    s.damp = Clamp(s.damp, 0.0f, 2.0f, d.damp);
    s.saturation = Clamp(s.saturation, 0.5f, 2.0f, d.saturation);
    s.contrast = Clamp(s.contrast, 0.5f, 2.0f, d.contrast);
    s.vignette = Clamp(s.vignette, 0.0f, 1.0f, d.vignette);
    s.highlight = Clamp(s.highlight, 0.0f, 1.0f, d.highlight);
    s.black = Clamp(s.black, 0.0f, 0.05f, d.black);
    s.nightBlue = Clamp(s.nightBlue, 0.0f, 1.0f, d.nightBlue);
    s.bloomThreshold = Clamp(s.bloomThreshold, 0.0f, 8.0f, d.bloomThreshold);
    s.figureLight = Clamp(s.figureLight, 0.05f, 8.0f, d.figureLight);
    s.figureLamps = Clamp(s.figureLamps, 0.05f, 8.0f, d.figureLamps);
    s.figureHue = Clamp(s.figureHue, 0.0f, 1.0f, d.figureHue);
    Clamp3(s.figureTint, 0.0f, 4.0f, d.figureTint);
    s.figureRim = Clamp(s.figureRim, 0.0f, 4.0f, d.figureRim);
    s.rain = Clamp(s.rain, 0.0f, 1.0f, d.rain);
    return s;
}

/// Reads the set of section [light.NAME] of lighting `index` (kLightNoon .. kLightClear): every key is optional.
inline LightingSet ReadLightingSet(const Config& c, int index)
{
    using lighting_detail::ReadColour;
    using lighting_detail::ReadTriple;
    const std::string k = std::string("light.") + kLightingNames[std::clamp(index, 0, kLightingCount - 1)];
    const LightingSet d{};
    LightingSet s;
    ReadTriple(c, k, "to_light", s.toLight);
    ReadColour(c, k, "sun_colour", s.sunColour);
    s.sun = c.GetFloat(k, "sun", d.sun);
    s.sunHalo = c.GetFloat(k, "sun_halo", d.sunHalo);
    ReadColour(c, k, "sky_top", s.skyTop);
    ReadColour(c, k, "horizon", s.horizon);
    ReadColour(c, k, "bounce", s.bounce);
    s.skyLight = c.GetFloat(k, "sky_light", d.skyLight);
    s.skyLightHue = c.GetFloat(k, "sky_light_hue", d.skyLightHue);
    s.skyLightHueFlat = c.GetFloat(k, "sky_light_hue_flat", d.skyLightHueFlat);
    s.skyLightBounceFlat = c.GetFloat(k, "sky_light_bounce_flat", d.skyLightBounceFlat);
    s.skySide = c.GetFloat(k, "sky_side", d.skySide);
    s.skyBand = c.GetFloat(k, "sky_band", d.skyBand);
    s.skyClouds = c.GetFloat(k, "sky_clouds", d.skyClouds);
    s.skyCloudCover = c.GetFloat(k, "sky_cloud_cover", d.skyCloudCover);
    s.skyCloudLight = c.GetFloat(k, "sky_cloud_light", d.skyCloudLight);
    s.skyCloudShade = c.GetFloat(k, "sky_cloud_shade", d.skyCloudShade);
    ReadColour(c, k, "sky_cloud_rim", s.skyCloudRim);
    s.stars = c.GetFloat(k, "stars", d.stars);
    s.fog = c.GetFloat(k, "fog", d.fog);
    s.fogHeight = c.GetFloat(k, "fog_height", d.fogHeight);
    s.fogStart = c.GetFloat(k, "fog_start", d.fogStart);
    s.fogMost = c.GetFloat(k, "fog_most", d.fogMost);
    s.fogSky = c.GetFloat(k, "fog_sky", d.fogSky);
    s.clouds = c.GetFloat(k, "clouds", d.clouds);
    s.shafts = c.GetFloat(k, "shafts", d.shafts);
    s.sea = c.GetFloat(k, "sea", d.sea);
    ReadTriple(c, k, "swell", s.swell);
    s.wind = c.GetFloat(k, "wind", d.wind);
    s.windStrength = c.GetFloat(k, "wind_strength", d.windStrength);
    s.seaCrests = c.GetFloat(k, "sea_crests", d.seaCrests);
    s.seaFoam = c.GetFloat(k, "sea_foam", d.seaFoam);
    s.glint = c.GetFloat(k, "glint", d.glint);
    s.waterLamps = c.GetFloat(k, "water_lamps", d.waterLamps);
    s.seaGlow = c.GetFloat(k, "sea_glow", d.seaGlow);
    s.seaGlowDark = c.GetFloat(k, "sea_glow_dark", d.seaGlowDark);
    s.outDim = c.GetFloat(k, "out_dim", d.outDim);
    ReadColour(c, k, "sea_glow_colour", s.seaGlowColour);
    s.seaGlowFade = c.GetFloat(k, "sea_glow_fade", d.seaGlowFade);
    ReadColour(c, k, "sea_shallow", s.seaShallow);
    ReadColour(c, k, "sea_deep", s.seaDeep);
    s.lamps = c.GetFloat(k, "lamps", d.lamps);
    s.halo = c.GetFloat(k, "halo", d.halo);
    s.windows = c.GetFloat(k, "windows", d.windows);
    ReadColour(c, k, "window_colour", s.windowColour);
    s.windowGlow = c.GetFloat(k, "window_glow", d.windowGlow);
    ReadTriple(c, k, "look_haze", s.hazeTint);
    s.damp = c.GetFloat(k, "look_damp", d.damp);
    s.saturation = c.GetFloat(k, "look_saturation", d.saturation);
    s.contrast = c.GetFloat(k, "look_contrast", d.contrast);
    s.vignette = c.GetFloat(k, "look_vignette", d.vignette);
    s.highlight = c.GetFloat(k, "look_highlight", d.highlight);
    s.black = c.GetFloat(k, "look_black", d.black);
    s.nightBlue = c.GetFloat(k, "look_night_blue", d.nightBlue);
    s.bloomThreshold = c.GetFloat(k, "bloom_threshold", d.bloomThreshold);
    s.figureLight = c.GetFloat(k, "figure_light", d.figureLight);
    s.figureLamps = c.GetFloat(k, "figure_lamps", d.figureLamps);
    s.figureHue = c.GetFloat(k, "figure_hue", d.figureHue);
    ReadTriple(c, k, "figure_tint", s.figureTint);
    s.figureRim = c.GetFloat(k, "figure_rim", d.figureRim);
    s.rain = c.GetFloat(k, "rain", d.rain);
    return Sanitize(s);
}

/// `from` on its way to `to` (0 .. 1): a storm that comes up while she walks (DESIGN 5.1 beat 5). Every number of a set moves in a
/// straight line, but for the direction of the light, the swell's length and bearing and the wind's bearing: those stay `from`'s. WHY:
/// they stand inside a wave's phase (a length that slides sends every crest running) or turn all shadows round in seconds.
inline LightingSet MixLightingSets(const LightingSet& from, const LightingSet& to, float amount)
{
    static_assert(std::is_trivially_copyable_v<LightingSet> && sizeof(LightingSet) % sizeof(float) == 0, "a set is floats and nothing else");
    using Numbers = std::array<float, sizeof(LightingSet) / sizeof(float)>;
    Numbers mixed = std::bit_cast<Numbers>(from);
    const Numbers end = std::bit_cast<Numbers>(to);
    for (std::size_t i = 0; i < mixed.size(); ++i)
    {
        mixed[i] += (end[i] - mixed[i]) * amount;
    }
    LightingSet set = std::bit_cast<LightingSet>(mixed);
    std::copy(std::begin(from.toLight), std::end(from.toLight), set.toLight);
    set.swell[1] = from.swell[1];
    set.swell[2] = from.swell[2];
    set.wind = from.wind;
    return set;
}

/// All four sets, in the order of kLightNoon .. kLightClear.
inline std::array<LightingSet, kLightingCount> ReadLightingSets(const Config& c)
{
    std::array<LightingSet, kLightingCount> sets{};
    for (int i = 0; i < kLightingCount; ++i)
    {
        sets[static_cast<std::size_t>(i)] = ReadLightingSet(c, i);
    }
    return sets;
}

} // namespace dl
