// style_fixture.h - what the tests of the picture share (test_style.cpp, test_look.cpp, test_rain.cpp, test_sky.cpp, test_sea.cpp): the light as the game
// is shipped with it (config/default.ini, the materials of data/town.dlt) and the measures of a colour (L*, OKLab).
// Include it after shaders/lighting.hlsli has been read as C++ (tests/hlsl_shim.h .. hlsl_shim_end.h): StyleParams is the shader's own struct.
#pragma once

#include "render/LightingSet.h"
#include "render/LightingSettings.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>

inline bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

inline bool Near3(const float3& a, const float3& b, float eps)
{
    return Near(a.x, b.x, eps) && Near(a.y, b.y, eps) && Near(a.z, b.z, eps);
}

// the steps of the sun as the game passes them (styleToon.xyz from MakeStyle of the default settings)
inline const float3 kSteps(dl::LightingSettings{}.toonLow, dl::LightingSettings{}.toonHigh, dl::LightingSettings{}.toonMiddle);

// a style that changes nothing
inline StyleParams Neutral()
{
    StyleParams s{};
    s.saturation = 1.0f;
    s.contrast = 1.0f;
    s.farTint = float3(1.0f, 1.0f, 1.0f);
    s.shaftSteps = 8.0f;
    s.toonSteps = kSteps; // the shape of the steps (inert while toon is 0)
    return s;
}

// a x b (the shim of HLSL has no cross)
inline float3 Cross(const float3& a, const float3& b)
{
    return float3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
}

// the config the game runs with: config/default.ini, read the way the game reads it
inline bool ShippedConfig(dl::Config& out)
{
    std::ifstream file("config/default.ini", std::ios::binary);
    if (!file)
    {
        return false;
    }
    std::stringstream text;
    text << file.rdbuf();
    out.ParseString(text.str());
    return true;
}

// The set of light `index` (dl::kLightNoon .. kLightClear) as config/default.ini has it; the plain set of the struct when
// the file is not found (the tests that need it check that it is: TestLook, TestLightingSets).
inline dl::LightingSet ShippedSet(int index)
{
    dl::Config c;
    return ShippedConfig(c) ? dl::ReadLightingSet(c, index) : dl::LightingSet{};
}

// the style of the set of light `look` with the settings `set`, as the shader reads it for a flat face
inline StyleParams StyleOf(const dl::LightingSettings& set, const dl::LightingSet& look)
{
    const dl::StyleConstants c = dl::MakeStyle(set, look, false);
    StyleParams s{};
    s.toon = c.grade2[0];
    s.rim = c.grade2[1];
    s.saturation = c.grade2[2];
    s.vignette = c.grade2[3];
    s.contrast = c.misc[2];
    s.cloud = c.light[0];
    s.shaft = c.light[2];
    s.shaftSteps = c.light[3];
    s.wash = c.misc[0];
    s.damp = c.misc[1];
    s.farTint = float3(c.hazeTint[0], c.hazeTint[1], c.hazeTint[2]);
    s.farAmount = c.hazeTint[3];
    s.highlight = c.more[1];
    s.black = look.black * set.style;
    s.toonEdge = 0.0f; // a flat face has no change of the cosine over a pixel: its steps are hard
    s.toonSteps = float3(c.toon[0], c.toon[1], c.toon[2]);
    return s;
}

// a channel of a colour of the screen (sRGB) in linear light
inline float Linear(float s)
{
    return s <= 0.04045f ? s / 12.92f : std::pow((s + 0.055f) / 1.055f, 2.4f);
}

// a float for printf (which takes a double)
inline double Show(float v)
{
    return static_cast<double>(v);
}

inline float LStar(const float3& c)
{
    const float y = 0.2126f * c.x + 0.7152f * c.y + 0.0722f * c.z;
    const float f = y > 0.008856f ? std::cbrt(y) : 7.787f * y + 16.0f / 116.0f;
    return 116.0f * f - 16.0f;
}

// The sky light on a face of normal `n` in the set `look`, as the game makes it (render/ModelsScene.cpp MakeFrame:
// SkyLightOf of the sky's zenith, then shaders/models.hlsl: blended by the height of the normal).
inline float3 SkyLightOn(const dl::LightingSet& look, const float3& n)
{
    const dl::SkyLightColours c =
        dl::SkyLightOf(look.skyTop, look.bounce, look.skyLight, look.skyLightHue, look.skyLightHueFlat);
    const float3 above = lerp(float3(c.up[0], c.up[1], c.up[2]), float3(c.flat[0], c.flat[1], c.flat[2]),
                              std::clamp((n.y - 0.9f) * 10.0f, 0.0f, 1.0f));
    return lerp(float3(c.down[0], c.down[1], c.down[2]), above, n.y * 0.5f + 0.5f);
}

// how far a colour is from grey: (largest - smallest) / largest of the three
inline float Chroma(const float3& c)
{
    const float hi = std::max(c.x, std::max(c.y, c.z));
    const float lo = std::min(c.x, std::min(c.y, c.z));
    return hi > 0.0f ? (hi - lo) / hi : 0.0f;
}

// OKLab of a linear colour (Ottosson's matrices): x the lightness L 0 .. 1, y and z the axes a and b; the rules of
// docs/DESIGN.md 6.3 and 6.11 give their numbers in it
inline float3 OkLab(const float3& c)
{
    const float l = std::cbrt(0.4122214708f * c.x + 0.5363325363f * c.y + 0.0514459929f * c.z);
    const float m = std::cbrt(0.2119034982f * c.x + 0.6806995451f * c.y + 0.1073969566f * c.z);
    const float s = std::cbrt(0.0883024619f * c.x + 0.2817188376f * c.y + 0.6299787005f * c.z);
    return float3(0.2104542553f * l + 0.7936177850f * m - 0.0040720468f * s,
                  1.9779984951f * l - 2.4285922050f * m + 0.4505937099f * s,
                  0.0259040371f * l + 0.7827717662f * m - 0.8086757660f * s);
}

inline float OkChroma(const float3& c)
{
    const float3 lab = OkLab(c);
    return std::sqrt(lab.y * lab.y + lab.z * lab.z);
}

// the hue in degrees, 0 .. 360
inline float OkHue(const float3& c)
{
    const float3 lab = OkLab(c);
    const float h = std::atan2(lab.z, lab.y) * 180.0f / 3.14159265f;
    return h < 0.0f ? h + 360.0f : h;
}

// The town file the game loads (data/town.dlt, python tools/dlmap.py build): its materials are the palette of each
// state (tools/map/island/palette.py, docs/DESIGN.md 6.10), so the look is tested with what the game draws, not a copy.
inline const dl::town::TownData* ShippedTown()
{
    static dl::town::TownData data;
    static bool loaded = false;
    static bool tried = false;
    if (!tried)
    {
        tried = true;
        std::string error;
        loaded = data.Load(dl::town::kPath, error);
        if (!loaded)
        {
            std::printf("  cannot load %s: %s\n", dl::town::kPath, error.c_str());
        }
    }
    return loaded ? &data : nullptr;
}

inline float3 Srgb3(const float c[3])
{
    return float3(c[0], c[1], c[2]);
}

// The colour (sRGB) of the material `name` of the town in `layer` (0 the evening, 1 the storm night); magenta when
// there is none (the checks then fail).
inline float3 TownColour(const dl::town::TownData& t, const char* name, int layer)
{
    for (const dl::town::Material& m : t.materials)
    {
        if (m.name == name)
        {
            return Srgb3(layer == 0 ? m.a : m.b);
        }
    }
    std::printf("  no material %s in the town\n", name);
    return float3(1.0f, 0.0f, 1.0f);
}

inline bool ShippedSettings(dl::LightingSettings& out)
{
    dl::Config c;
    if (!ShippedConfig(c))
    {
        return false;
    }
    out = dl::ReadLightingSettings(c);
    return true;
}
