// test_mtoon.cpp - tests of a character's light (no window, no GPU): the MToon formulas of shaders/character.hlsli (as C++
// through tests/hlsl_shim.h) and what the game adds to them, render/CharacterLook.h ([character] of the config, the
// constants of a material, the outline's width).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_mtoon.cpp src/core/Config.cpp -o test_mtoon
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only mtoon
// What is checked:
//   1. the ramp between shade and light (MToonShading): its ends, its middle, a cut at toony 1, the shift moves the line
//   2. the rim (MToonRim): none seen squarely, all of its colour seen edge-on, the lift widens it
//   3. the hue of the light (LightHue): kept whole at 1, grey at 0, its brightness kept
//   4. the matcap's lookup (MatcapUv): the middle facing the eye, the right edge to the right, the top row upward, and a
//      place on the picture when looking straight down
//   5. the outline: as wide in pixels near and far, the width of [character] outline_px at 1080 lines, none where the
//      mask is 0; which materials the game outlines (DrawsOutline)
//   6. the constants of a material (MakeToonConstants): a missing matcap or normal map counts as none, the face keeps
//      its sphere and less of the light's hue, no outline width where none is drawn
//   7. the settings: the defaults, nonsense pulled in, the keys of config/default.ini; cbuffer Toon has the six float4
//      of ToonConstants
// Returns 1 when a check fails.

#include "check.h"
#include "core/Config.h"
#include "render/CharacterLook.h"

#include <cmath>
#include <fstream>
#include <sstream>
#include <string>

#include "hlsl_shim.h"

#include "../shaders/character.hlsli"

#include "hlsl_shim_end.h"

namespace
{

bool Near(float a, float b, float tolerance = 1.0e-4f)
{
    return std::fabs(a - b) <= tolerance;
}

void TestShading()
{
    // toony 0.9: the ramp runs over the cosines -0.1 .. 0.1
    CHECK(Near(MToonShading(1.0f, 0.0f, 0.9f), 1.0f));
    CHECK(Near(MToonShading(-1.0f, 0.0f, 0.9f), 0.0f));
    CHECK(Near(MToonShading(0.0f, 0.0f, 0.9f), 0.5f));
    CHECK(Near(MToonShading(0.05f, 0.0f, 0.9f), 0.75f));
    // toony 1: a cut at the cosine 0
    CHECK(Near(MToonShading(0.01f, 0.0f, 1.0f), 1.0f) && Near(MToonShading(-0.01f, 0.0f, 1.0f), 0.0f));
    // toony 0: the whole sphere is the ramp
    CHECK(Near(MToonShading(0.0f, 0.0f, 0.0f), 0.5f) && Near(MToonShading(0.5f, 0.0f, 0.0f), 0.75f));
    // the shift moves the line: +0.2 lights a cosine of -0.2 as much as 0 was lit
    CHECK(Near(MToonShading(-0.2f, 0.2f, 0.9f), 0.5f));
    // only rising with the cosine
    float last = -1.0f;
    bool rising = true;
    for (int k = 0; k <= 200; ++k)
    {
        const float s = MToonShading(-1.0f + 0.01f * static_cast<float>(k), 0.1f, 0.8f);
        rising = rising && s >= last && s >= 0.0f && s <= 1.0f;
        last = s;
    }
    CHECK(rising);
}

void TestRim()
{
    const float3 colour(0.5f, 0.25f, 1.0f);
    CHECK(Near(MToonRim(1.0f, colour, 5.0f, 0.0f).x, 0.0f));                            // seen squarely: none
    CHECK(Near(MToonRim(0.0f, colour, 5.0f, 0.0f).z, 1.0f));                            // edge-on: all of it
    CHECK(MToonRim(0.5f, colour, 5.0f, 0.2f).z > MToonRim(0.5f, colour, 5.0f, 0.0f).z); // the lift widens the band
    CHECK(MToonRim(0.5f, colour, 2.0f, 0.0f).z > MToonRim(0.5f, colour, 8.0f, 0.0f).z); // a higher power narrows it
}

void TestLightHue()
{
    const float3 sunset(1.0f, 0.5f, 0.2f);
    const float3 whole = LightHue(sunset, 1.0f);
    CHECK(Near(whole.x, 1.0f) && Near(whole.y, 0.5f) && Near(whole.z, 0.2f));
    const float3 grey = LightHue(sunset, 0.0f);
    CHECK(Near(grey.x, grey.y) && Near(grey.y, grey.z));
    const float3 luma(0.2126f, 0.7152f, 0.0722f);
    const float3 part = LightHue(sunset, 0.3f);
    CHECK(Near(dot(part, luma), dot(sunset, luma))); // as bright as the light
    CHECK(part.x - part.z < sunset.x - sunset.z);    // less of its hue
}

void TestMatcap()
{
    // the eye behind the point on -Z, looking along +Z: the screen's right is +X, its up +Y
    const float3 v(0.0f, 0.0f, -1.0f);
    const float2 middle = MatcapUv(v, v);
    CHECK(Near(middle.x, 0.5f) && Near(middle.y, 0.5f));
    const float2 right = MatcapUv(float3(1.0f, 0.0f, 0.0f), v);
    CHECK(right.x > 0.99f && Near(right.y, 0.5f));
    const float2 up = MatcapUv(float3(0.0f, 1.0f, 0.0f), v);
    CHECK(up.y < 0.01f && Near(up.x, 0.5f)); // the top row of the picture
    // the eye turned a quarter round (behind the point on +X): the screen's right is now +Z
    const float2 turned = MatcapUv(float3(0.0f, 0.0f, 1.0f), float3(1.0f, 0.0f, 0.0f));
    CHECK(turned.x > 0.99f);
    // looking straight down there is no right: the middle, not a NaN
    const float2 down = MatcapUv(float3(1.0f, 0.0f, 0.0f), float3(0.0f, 1.0f, 0.0f));
    CHECK(std::isfinite(down.x) && std::isfinite(down.y) && down.x >= 0.0f && down.x <= 1.0f);
}

void TestOutline()
{
    const dl::CharacterLook look;                              // 1.75 pixels at 1080 lines
    const float projectionY = 1.0f / std::tan(0.5f * 1.0472f); // a field of view of 60 degrees
    const float perMetre = dl::OutlinePerMetre(look.outlinePixels, projectionY);
    for (float depth : {1.0f, 5.0f, 40.0f})
    {
        // one pixel of a picture of 1080 lines is 2 d / (projectionY 1080) metres at depth d
        const float pixel = 2.0f * depth / (projectionY * 1080.0f);
        CHECK(Near(OutlineWidth(depth, perMetre, 1.0f) / pixel, look.outlinePixels, 1.0e-3f));
    }
    CHECK(Near(OutlineWidth(10.0f, perMetre, 0.0f), 0.0f)); // the mask's black: no line
    CHECK(Near(OutlineWidth(10.0f, perMetre, 0.5f), 0.5f * OutlineWidth(10.0f, perMetre, 1.0f)));
    CHECK(Near(dl::OutlinePerMetre(1.75f, 0.0f), 0.0f)); // no projection: no line

    dl::SkinToon body;
    body.mtoon = true;
    CHECK(dl::DrawsOutline(body, dl::Shading::Character));
    dl::SkinToon eye = body;
    eye.blend = true;
    CHECK(!dl::DrawsOutline(eye, dl::Shading::Face));  // the eyes, brows and lashes blend: no line
    CHECK(!dl::DrawsOutline(body, dl::Shading::Face)); // the mouth, the white of the eye: no width mask, no line
    dl::SkinToon face = body;
    face.outlineWidthTexture = "build/skin/face_outline.png";
    CHECK(dl::DrawsOutline(face, dl::Shading::Face)); // the face's mask keeps the line to the jaw
    dl::SkinToon plain;                               // not MToon: drawn in the town's light, no line
    CHECK(!dl::DrawsOutline(plain, dl::Shading::Character));
}

void TestConstants()
{
    dl::CharacterLook look;
    look.lightHue = 0.7f;
    look.faceLightHue = 0.2f;
    dl::SkinToon toon;
    toon.mtoon = true;
    toon.shadeColour[0] = 0.9f;
    toon.shadingShift = -0.05f;
    toon.shadingToony = 0.95f;
    toon.normalScale = 0.8f;
    toon.matcap[1] = 0.6f;
    toon.rimFresnelPower = 4.0f;
    toon.rimLift = 0.1f;
    // no textures: no matcap, no normal map
    dl::ToonConstants k = dl::MakeToonConstants(toon, dl::Shading::Character, look, 0.003f);
    CHECK(Near(k.shade[0], 0.9f) && Near(k.shade[3], -0.05f) && Near(k.step[0], 0.95f));
    CHECK(Near(k.matcap[1], 0.0f) && Near(k.step[2], 0.0f));
    CHECK(Near(k.step[3], 0.7f) && Near(k.rim[3], 4.0f) && Near(k.outline[0], 0.1f));
    CHECK(Near(k.outline[1], 0.003f) && Near(k.outline[2], look.outlineShade));
    // with them
    toon.matcapTexture = "m.png";
    toon.normalTexture = "n.png";
    k = dl::MakeToonConstants(toon, dl::Shading::Character, look, 0.003f);
    CHECK(Near(k.matcap[1], 0.6f) && Near(k.step[2], 0.8f));
    // the face: no normal map (its sphere), less of the light's hue, and no line without a width mask
    k = dl::MakeToonConstants(toon, dl::Shading::Face, look, 0.003f);
    CHECK(Near(k.step[2], 0.0f) && Near(k.step[3], 0.2f) && Near(k.outline[1], 0.0f));
}

void TestSettings()
{
    dl::Config config;
    const dl::CharacterLook d{};
    dl::CharacterLook s = dl::ReadCharacterLook(config); // nothing in the file: the defaults
    CHECK(Near(s.outlinePixels, d.outlinePixels) && Near(s.outlineShade, d.outlineShade) &&
          Near(s.lightHue, d.lightHue) && Near(s.faceLightHue, d.faceLightHue));
    config.ParseString("[character]\noutline_px = 40\noutline_shade = -1\nlight_hue = 0.25\nface_light_hue = nan\n");
    s = dl::ReadCharacterLook(config);
    CHECK(Near(s.outlinePixels, 8.0f) && Near(s.outlineShade, 0.0f) && Near(s.lightHue, 0.25f));
    CHECK(Near(s.faceLightHue, d.faceLightHue)); // not a number: the default

    // the keys of the config the game ships with
    dl::Config shipped;
    CHECK(shipped.LoadFile("config/default.ini").errors.empty());
    for (const char* key : {"outline_px", "outline_shade", "light_hue", "face_light_hue"})
    {
        CHECK(shipped.Has("character", key));
    }

    // cbuffer Toon: as many float4 as ToonConstants has
    std::ifstream file("shaders/character_pass.hlsli");
    std::stringstream text;
    text << file.rdbuf();
    const std::string hlsl = text.str();
    const std::size_t start = hlsl.find("cbuffer Toon : register");
    const std::size_t end = hlsl.find("};", start);
    int fields = 0;
    for (std::size_t at = hlsl.find("float4 ", start); at < end; at = hlsl.find("float4 ", at + 1))
    {
        ++fields;
    }
    CHECK(start != std::string::npos && fields * 16 == static_cast<int>(sizeof(dl::ToonConstants)));
}

} // namespace

int main()
{
    TestShading();
    TestRim();
    TestLightHue();
    TestMatcap();
    TestOutline();
    TestConstants();
    TestSettings();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
