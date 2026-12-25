// test_mtoon.cpp - tests of a character's light (no window, no GPU): the MToon formulas of shaders/character.hlsli (as
// C++ through tests/hlsl_shim.h) and what the game adds to them, render/CharacterLook.h ([character] and [tights] of
// the config, the constants of a material, the outline's width, the tights).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_mtoon.cpp src/core/Config.cpp -o test_mtoon
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only mtoon
// What is checked:
//   1. the ramp between shade and light (MToonShading): its ends, its middle, a cut at toony 1, the shift moves
//      the line
//   2. the rim (MToonRim): none seen squarely, all of its colour seen edge-on, the lift widens it
//   3. the hue of the light (LightHue): kept whole at 1, grey at 0, its brightness kept
//      and a lamp's fade on the far side (LampBackFade): whole toward it and at the side, half 120 degrees from it,
//      none straight away
//   4. the matcap's lookup (MatcapUv): the middle facing the eye, the right edge to the right, the top row upward,
//      and a place on the picture when looking straight down
//   5. the outline: as wide in pixels near and far, the width of [character] outline_px at 1080 lines, none where the
//      mask is 0; which materials the game outlines (DrawsOutline)
//   6. the constants of a material (MakeToonConstants): a missing matcap or normal map counts as none, the face keeps
//      its sphere and the body's share of the light's hue, no outline width where none is drawn; tights only with
//      their mask, with each value of [tights] in its place
//   7. the settings: the defaults, nonsense pulled in, a colour that is not three numbers, each key of [tights] read
//      under its name, the keys of config/default.ini; cbuffer Toon has the twelve float4 of ToonConstants
//   8. the tights: their opacity facing the eye, thinned by the stretch, closed at the edge; the sheen a line down
//      the leg where the normal faces the half vector; the weave around 1 close up, gone at a distance, its average 1;
//      the cover it moves: the opacity times the weave where that fits under 1, its swing shrunk to the room nearer
//      the edge, so it keeps its average and never passes 1; the sun's ramp under them softer by their mask, the
//      skin's own where there is none
// Returns 1 when a check fails.

#include "check.h"
#include "core/Config.h"
#include "render/CharacterLook.h"
#include "render/LegBend.h"

#include <cmath>
#include <fstream>
#include <sstream>
#include <string>

#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"
#include "../shaders/character.hlsli"
#include "../shaders/wet.hlsli"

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

void TestFigureLight()
{
    // the exposure: a dim light kept whole, a strong one under the most, brighter still brighter
    CHECK(Near(FigureExposure(0.5f, 1.0f), 1.0f) && Near(FigureExposure(0.0f, 1.0f), 0.0f));
    CHECK(2.4f * FigureExposure(2.4f, 1.0f) < 1.0f && 2.4f * FigureExposure(2.4f, 1.0f) > 1.2f * FigureExposure(1.2f, 1.0f));
    // the rim: at the outline toward the light all of it, none on the side away, none inside its width
    CHECK(Near(FigureRim(0.0f, 0.5f, 0.35f), 1.0f) && Near(FigureRim(0.0f, -0.5f, 0.35f), 0.0f));
    CHECK(Near(FigureRim(0.7f, 1.0f, 0.35f), 0.0f) && FigureRim(0.25f, 1.0f, 0.35f) > 0.2f);
    // the skin's edge: whole where the ramp is half way, gone in the light and in the shade
    CHECK(Near(SkinEdge(0.0f, 0.0f, 0.9f, 0.25f), 1.0f));
    CHECK(Near(SkinEdge(0.5f, 0.0f, 0.9f, 0.25f), 0.0f) && Near(SkinEdge(-0.5f, 0.0f, 0.9f, 0.25f), 0.0f));
    // the hair's band: whole toward the eye whatever the tilt, none at the side and behind
    const float3 v(0.0f, 0.0f, -1.0f);
    CHECK(Near(HairBand(float3(0.0f, 0.6f, -0.8f), v, 0.45f, 0.2f), 1.0f) && Near(HairBand(float3(1.0f, 0.0f, 0.0f), v, 0.45f, 0.2f), 0.0f));
    CHECK(Near(HairBandLift(float3(1.2f, 1.2f, 1.2f)), 1.0f) && Near(HairBandLift(float3(0.25f, 0.25f, 0.25f)), 2.0f));
    CHECK(Near(HairBandLift(float3(0.0f, 0.0f, 0.0f)), 2.0f)); // no light, no band: it is twice nothing
    CHECK(Near(HairBand(float3(0.0f, 0.0f, 1.0f), v, 0.45f, 0.2f), 0.0f) && Near(HairBand(float3(0.0f, 1.0f, 0.0f), v, 0.45f, 0.2f), 0.0f));
    // the strands' own band: under a high sun it lies nearer the crown than beside a low one, never over 1; none on top
    const auto highest = [&v](float3 l)
    {
        float at = 0.0f;
        float best = -1.0f;
        for (int i = 0; i < 89; ++i)
        {
            const float up = 0.0174533f * static_cast<float>(i);
            const float s = HairStrand(float3(0.0f, std::sin(up), -std::cos(up)), l, v, 0.0f, 18.0f);
            at = s > best ? up : at;
            best = std::max(s, best);
        }
        return best <= 1.0f ? at : -1.0f;
    };
    CHECK(highest(float3(0.0f, 0.95f, -0.31f)) > highest(float3(0.0f, 0.1f, -0.99f)) + 0.3f && highest(float3(0.0f, 0.1f, -0.99f)) >= 0.0f);
    CHECK(Near(HairStrand(float3(0.0f, 1.0f, 0.0f), float3(0.0f, 1.0f, 0.0f), v, 0.0f, 18.0f), 0.0f));
    // the sky's is there still where a lamp's has ended, and half as strong where that is whole
    const float3 aside(0.8f, 0.0f, -0.6f);
    CHECK(HairBand(float3(0.95f, 0.0f, -0.31f), v, 0.1f, 0.9f) > 0.1f && Near(HairBand(float3(0.95f, 0.0f, -0.31f), v, 0.45f, 0.2f), 0.0f));
    CHECK(HairBand(aside, v, 0.1f, 0.9f) < 0.8f && HairBand(aside, v, 0.45f, 0.2f) > 0.8f);
}

/// The drawn shade of the face: the light's turn round the head, and the ramp's middle at the texel's own turn.
void TestFaceTurn()
{
    CHECK(Near(FaceTurn(1.0f, 0.0f), 0.0f) && Near(FaceTurn(-1.0f, 0.0f), 1.0f, 1.0e-3f));
    CHECK(Near(FaceTurn(0.0f, 0.4f), 0.5f) && Near(FaceTurn(0.0f, -0.4f), 0.5f)); // whichever side, however high the light
    CHECK(Near(FaceTurn(0.3f, 0.3f), 0.25f));
    // the turns at which the edge would run down the middle of the face are passed over, without a jump or a way back
    CHECK(Near(FaceTurnShown(0.3f, 0.3f), 0.25f) && Near(FaceTurnShown(-1.0f, 0.0f), 1.0f, 1.0e-3f));
    CHECK(FaceTurnShown(0.0f, 1.0f) < 0.45f && FaceTurnShown(-0.5f, 0.866f) > 0.79f);
    for (int k = 1; k <= 180; ++k)
    {
        const float a = static_cast<float>(k) * 3.14159265f / 180.0f;
        const float b = a - 3.14159265f / 180.0f;
        const float step = FaceTurnShown(std::cos(a), std::sin(a)) - FaceTurnShown(std::cos(b), std::sin(b));
        CHECK(step >= -1.0e-4f && step < 0.035f);
    }
    CHECK(FaceTurn(0.0f, 0.0f) >= 0.0f && FaceTurn(0.0f, 0.0f) <= 1.0f); // a light straight overhead is a number too
    CHECK(Near(FaceCosine(0.4f, 0.4f), 0.0f) && FaceCosine(0.5f, 0.4f) > 0.0f && FaceCosine(0.3f, 0.4f) < 0.0f);
    CHECK(Near(FaceCosine(1.0f, 0.0f), 1.0f) && Near(FaceCosine(0.0f, 1.0f), -1.0f));
}

void TestLightHue()
{
    const float3 sunset(1.0f, 0.5f, 0.2f);
    const float3 whole = LightHue(sunset, 1.0f);
    CHECK(Near(whole.x, 1.0f) && Near(whole.y, 0.5f) && Near(whole.z, 0.2f));
    const float3 grey = LightHue(sunset, 0.0f);
    CHECK(Near(grey.x, grey.y) && Near(grey.y, grey.z));
    const float3 luma(0.2126f, 0.7152f, 0.0722f);
    CHECK(Near(TintTaken(float3(0.8f, 0.8f, 0.8f)), 1.0f)); // white takes the whole tint, skin a part, blue all
    CHECK(TintTaken(float3(0.8f, 0.6f, 0.5f)) < 0.6f && Near(TintTaken(float3(0.1f, 0.1f, 0.4f)), 1.0f));
    const float3 part = LightHue(sunset, 0.3f);
    CHECK(Near(dot(part, luma), dot(sunset, luma))); // as bright as the light
    CHECK(part.x - part.z < sunset.x - sunset.z);    // less of its hue
}

void TestLampFade()
{
    // all of a lamp on the side toward it and at the side itself (90 degrees from the lamp), half 30 degrees past the
    // side (N.L = -0.5, 120 degrees from the lamp), none straight away
    CHECK(Near(LampBackFade(1.0f), 1.0f) && Near(LampBackFade(0.0f), 1.0f));
    CHECK(Near(LampBackFade(-0.5f), 0.5f) && Near(LampBackFade(-1.0f), 0.0f));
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
    dl::LightingSet light; // each figure_ value apart from its default and from the others
    light.figureHue = 0.7f;
    light.figureLight = 0.45f;
    light.figureLamps = 0.55f;
    light.figureTint[0] = 0.5f; // a blue
    light.figureRim = 1.5f;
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
    dl::ToonConstants k = dl::MakeToonConstants(toon, dl::Shading::Character, look, light, 0.003f);
    CHECK(Near(k.shade[0], 0.9f) && Near(k.shade[3], -0.05f) && Near(k.step[0], 0.95f));
    CHECK(Near(k.matcap[1], 0.0f) && Near(k.step[2], 0.0f));
    CHECK(Near(k.moment[0], 0.45f) && Near(k.moment[1], 0.55f) && Near(k.moment[2], 0.7f)); // the moment's
    CHECK(Near(0.2126f * k.tint[0] + 0.7152f * k.tint[1] + 0.0722f * k.tint[2], 1.0f)); // the hue alone
    CHECK(Near(k.tint[0], 0.5f * k.tint[2]) && k.tint[2] > 1.0f);
    CHECK(Near(k.rim[3], 4.0f) && Near(k.outline[0], 0.1f));
    CHECK(Near(k.outline[1], 0.003f) && Near(k.outline[2], look.outlineShade));
    // with them
    toon.matcapTexture = "m.png";
    toon.normalTexture = "n.png";
    k = dl::MakeToonConstants(toon, dl::Shading::Character, look, light, 0.003f);
    CHECK(Near(k.matcap[1], 0.6f) && Near(k.step[2], 0.8f));
    // the face: no normal map (its sphere), the same share of the light's hue as the body (no seam at the jaw), and
    // no line without a width mask
    k = dl::MakeToonConstants(toon, dl::Shading::Face, look, light, 0.003f);
    CHECK(Near(k.step[2], 0.0f) && Near(k.moment[2], 0.7f) && Near(k.outline[1], 0.0f));
    // tights: none without their mask; with it, each value of [tights] in its own place (every one set apart from
    // its default and from the others, so a value in the wrong place shows)
    CHECK(k.tights[3] == 0.0f);
    toon.maskTexture = "build/skin/player_19.png";
    look.tights.colour[0] = 0.11f;
    look.tights.colour[1] = 0.12f;
    look.tights.colour[2] = 0.13f;
    look.tights.shade = 0.21f;
    look.tights.facing = 0.4f;
    look.tights.edge = 0.93f;
    look.tights.stretch = 0.31f;
    look.tights.sheen = 0.7f;
    look.tights.sheenPower = 50.0f;
    look.tights.weave = 0.22f;
    look.tights.weaveScale = 900.0f;
    look.tights.toony = 0.35f;
    k = dl::MakeToonConstants(toon, dl::Shading::Character, look, light, 0.003f);
    CHECK(k.tights[3] == 1.0f && Near(k.tights[0], 0.11f) && Near(k.tights[1], 0.12f) && Near(k.tights[2], 0.13f));
    CHECK(Near(k.tightsShape[0], 0.4f) && Near(k.tightsShape[1], 0.93f) && Near(k.tightsShape[2], 0.31f) &&
          Near(k.tightsShape[3], 0.21f));
    CHECK(Near(k.tightsFibre[0], 0.7f) && Near(k.tightsFibre[1], 50.0f) && Near(k.tightsFibre[2], 0.22f) &&
          Near(k.tightsFibre[3], 900.0f));
    CHECK(Near(k.figure[0], look.rim * 1.5f) && Near(k.figure[1], look.rimWidth) && Near(k.figure[2], look.skinEdge));
    CHECK(k.figure[3] == 0.0f); // no emission: no hair
    CHECK(dl::MakeToonConstants(toon, dl::Shading::Face, look, light, 0.003f).figure[0] == 0.0f);
    CHECK(Near(k.emissive[3], 0.35f)); // the toony under the tights, in toonEmissive's spare w
}

void TestSettings()
{
    dl::Config config;
    const dl::CharacterLook d{};
    dl::CharacterLook s = dl::ReadCharacterLook(config); // nothing in the file: the defaults
    CHECK(Near(s.outlinePixels, d.outlinePixels) && Near(s.outlineShade, d.outlineShade));
    config.ParseString("[character]\noutline_px = 40\noutline_shade = -1\nrim = nan\n");
    s = dl::ReadCharacterLook(config);
    CHECK(Near(s.outlinePixels, 8.0f) && Near(s.outlineShade, 0.0f));
    CHECK(Near(s.rim, d.rim)); // not a number: the default
    config.ParseString("[character]\nrim = 0.6\n");
    s = dl::ReadCharacterLook(config);
    CHECK(Near(s.rim, 0.6f)); // in range: read as it is
    // [tights]: the defaults, nonsense pulled in, a colour of two numbers ignored, one of three read
    CHECK(Near(s.tights.facing, d.tights.facing) && Near(s.tights.colour[2], d.tights.colour[2]));
    config.ParseString("[tights]\ncolour = 0.2 0.1\nfacing = 3\nsheen_power = 0\nweave_scale = -5\n");
    s = dl::ReadCharacterLook(config);
    CHECK(Near(s.tights.colour[0], d.tights.colour[0]) && Near(s.tights.facing, d.tights.edge)); // 1, then edge
    CHECK(Near(s.tights.sheenPower, 1.0f) && Near(s.tights.weaveScale, 1.0f));
    config.ParseString("[tights]\ncolour = 0.2 0.1 0.05   # a brown\n");
    s = dl::ReadCharacterLook(config);
    CHECK(Near(s.tights.colour[0], 0.2f) && Near(s.tights.colour[2], 0.05f));
    // each key read under its own name: every one set in its range, apart from its default
    config.ParseString("[tights]\nshade = 0.3\nfacing = 0.7\nedge = 0.9\nstretch = 0.4\nsheen = 0.5\n"
                       "sheen_power = 60\nweave = 0.25\nweave_scale = 300\ntoony = 0.4\n");
    s = dl::ReadCharacterLook(config);
    CHECK(Near(s.tights.shade, 0.3f) && Near(s.tights.facing, 0.7f) && Near(s.tights.edge, 0.9f));
    CHECK(Near(s.tights.stretch, 0.4f) && Near(s.tights.sheen, 0.5f) && Near(s.tights.sheenPower, 60.0f));
    CHECK(Near(s.tights.weave, 0.25f) && Near(s.tights.weaveScale, 300.0f) && Near(s.tights.toony, 0.4f));
    config.ParseString("[tights]\ntoony = 2\n");
    CHECK(Near(dl::ReadCharacterLook(config).tights.toony, 1.0f)); // pulled into 0 .. 1
    // facing above edge: lowered to edge, with a warning; at or under edge: kept, no warning
    std::string warning;
    config.ParseString("[tights]\nfacing = 0.95\nedge = 0.9\n");
    s = dl::ReadCharacterLook(config, &warning);
    CHECK(Near(s.tights.facing, 0.9f) && Near(s.tights.edge, 0.9f) && warning.find("facing") != std::string::npos);
    config.ParseString("[tights]\nfacing = 0.9\nedge = 0.9\n");
    s = dl::ReadCharacterLook(config, &warning);
    CHECK(Near(s.tights.facing, 0.9f) && warning.empty());
    float three[3] = {7.0f, 7.0f, 7.0f};
    CHECK(!dl::CharacterThree("1 2 3 4", three) && !dl::CharacterThree("1 x 3", three) && three[0] == 7.0f);

    // the keys of the config the game ships with
    dl::Config shipped;
    CHECK(shipped.LoadFile("config/default.ini").errors.empty());
    for (const char* key : {"outline_px", "outline_shade", "rim"})
    {
        CHECK(shipped.Has("character", key));
    }
    for (const char* key :
         {"colour", "shade", "facing", "edge", "stretch", "sheen", "sheen_power", "weave", "weave_scale", "toony"})
    {
        CHECK(shipped.Has("tights", key));
    }
    // the material of the tights is fixed: the shipped numbers, and the defaults, are these
    const dl::TightsLook made;
    const dl::TightsLook ship = dl::ReadCharacterLook(shipped).tights;
    for (const dl::TightsLook& t : {made, ship})
    {
        CHECK(Near(t.colour[0], 0.024f) && Near(t.colour[1], 0.021f) && Near(t.colour[2], 0.023f) && Near(t.shade, 0.65f));
        CHECK(Near(t.absorb[0], 0.97f) && Near(t.absorb[1], 1.04f) && Near(t.absorb[2], 1.0f) && Near(t.hue, 0.6f));
        CHECK(Near(t.facing, 0.78f) && Near(t.edge, 0.95f) && Near(t.stretch, 0.5f) && Near(t.toony, 0.5f));
        CHECK(Near(t.sheen, 0.22f) && Near(t.sheenPower, 20.0f) && Near(t.weave, 0.12f) && Near(t.weaveScale, 600.0f));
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

void TestTights()
{
    // the opacity: `facing` where the leg faces the eye, thinned by the stretch, closing toward the edge up to `edge`
    CHECK(Near(TightsOpacity(1.0f, 0.0f, 0.55f, 0.6f, 0.95f), 0.55f));
    CHECK(Near(TightsOpacity(1.0f, 0.0f, 0.65f, 0.6f, 0.95f), 0.65f)); // the shipped facing: kept by the knee
    CHECK(Near(TightsOpacity(0.5f, 0.0f, 0.55f, 0.6f, 0.95f), 1.0f - 0.45f * 0.45f)); // twice the path: 0.45 of 0.45
    CHECK(Near(TightsOpacity(1.0f, 1.0f, 0.55f, 0.6f, 0.95f), 0.55f * 0.4f));         // the stretch: 0.6 of it taken
    // grazing: the knee at 2 * edge - 1, the gap edge - knee left to within e^-2 of it, whatever `edge` is
    CHECK(Near(TightsOpacity(0.0f, 0.0f, 0.55f, 0.6f, 0.95f), 0.95f - 0.05f * std::exp(-2.0f)));
    CHECK(Near(TightsOpacity(0.0f, 0.0f, 0.55f, 0.6f, 0.8f), 0.8f - 0.2f * std::exp(-2.0f)));
    CHECK(Near(TightsOpacity(0.0f, 1.0f, 0.55f, 0.6f, 0.95f), 0.95f - 0.05f * std::exp(-2.0f))); // even stretched
    // edge below the sheer opacity: no room to bend, the whole leg held at edge, facing the eye too
    CHECK(Near(TightsOpacity(1.0f, 0.0f, 0.55f, 0.6f, 0.4f), 0.4f));
    CHECK(Near(TightsOpacity(0.5f, 0.0f, 0.55f, 0.6f, 0.4f), 0.4f));
    CHECK(Near(TightsOpacity(1.0f, 1.0f, 0.55f, 0.2f, 0.4f), 0.4f)); // 0.44 thinned, still above edge
    // the knee: the slant path reaches 0.9 where N.V = ln(1 - sheer) / ln(1 - 0.9); there the opacity is 0.9 and its
    // slope the same on both sides (continuous, no corner)
    const float h = 1.0e-3f;
    const float atKnee = std::log(1.0f - 0.55f) / std::log(1.0f - 0.9f);
    const float knee = TightsOpacity(atKnee, 0.0f, 0.55f, 0.6f, 0.95f);
    CHECK(Near(knee, 0.9f, 1.0e-4f));
    CHECK(Near((TightsOpacity(atKnee + h, 0.0f, 0.55f, 0.6f, 0.95f) - knee) / h,
               (knee - TightsOpacity(atKnee - h, 0.0f, 0.55f, 0.6f, 0.95f)) / h, 0.02f));
    // where the slant path reaches edge (N.V = ln(1 - sheer) / ln(1 - edge)) a cap stopped with a corner, a line down
    // each side of the leg: the slope is the same on both sides there too, and the opacity under edge
    const float atEdge = std::log(1.0f - 0.55f) / std::log(1.0f - 0.95f);
    const float reach = TightsOpacity(atEdge, 0.0f, 0.55f, 0.6f, 0.95f);
    CHECK(reach < 0.95f - 1.0e-3f);
    CHECK(Near((TightsOpacity(atEdge + h, 0.0f, 0.55f, 0.6f, 0.95f) - reach) / h,
               (reach - TightsOpacity(atEdge - h, 0.0f, 0.55f, 0.6f, 0.95f)) / h, 0.02f));
    // no crease where the leg faces the eye: the slope toward N.V = 1 settles to a finite value, (1 - f) ln(1 - f),
    // the same over a step ten times shorter (a corner, as a power of 1 - N.V under 1 makes, grows without end there)
    const float facingEye = TightsOpacity(1.0f, 0.0f, 0.55f, 0.6f, 0.95f);
    const float slopeNear = (facingEye - TightsOpacity(1.0f - h, 0.0f, 0.55f, 0.6f, 0.95f)) / h;
    const float slopeNearer = (facingEye - TightsOpacity(1.0f - 0.1f * h, 0.0f, 0.55f, 0.6f, 0.95f)) / (0.1f * h);
    CHECK(Near(slopeNear, 0.45f * std::log(0.45f), 0.01f) && Near(slopeNearer, slopeNear, 0.02f));
    // rising from facing toward grazing over every N.V, and under edge everywhere, the silhouette included
    bool rising = true;
    bool underEdge = true;
    float previous = TightsOpacity(1.0f, 0.0f, 0.65f, 0.6f, 0.95f);
    for (int i = 99; i >= 0; --i)
    {
        const float opacity = TightsOpacity(static_cast<float>(i) * 0.01f, 0.0f, 0.65f, 0.6f, 0.95f);
        rising = rising && opacity >= previous;
        underEdge = underEdge && opacity < 0.95f;
        previous = opacity;
    }
    CHECK(rising && underEdge);
    // the skin's light through them: all with no cover, none under a full one, grey with even powers; with the shipped ones
    // red comes through best and the deeper layer is the rosier
    {
        const float3 even(1.0f, 1.0f, 1.0f);
        const float3 rosy(0.97f, 1.04f, 1.0f);
        CHECK(Near(TightsThrough(0.0f, rosy).y, 1.0f) && Near(TightsThrough(1.0f, rosy).x, 0.0f));
        CHECK(Near(TightsThrough(0.6f, even).x, 0.4f) && Near(TightsThrough(0.6f, even).y, 0.4f));
        const float3 thin = TightsThrough(0.3f, rosy);
        const float3 deep = TightsThrough(0.8f, rosy);
        CHECK(thin.x > thin.z && thin.z > thin.y && deep.x / deep.y > thin.x / thin.y);
    }
    // the sheen: threads along +Y, light and eye in front (-Z): all of it where the normal faces them
    const float3 along(0.0f, 1.0f, 0.0f);
    const float3 front(0.0f, 0.0f, -1.0f);
    CHECK(Near(TightsSheen(front, along, front, front, 40.0f), 1.0f));
    // a normal turned 30 degrees round the leg: cos(30)^40 of it, so a thin line down the leg; thinner by the power
    const float3 turned(0.5f, 0.0f, -0.8660254f);
    CHECK(Near(TightsSheen(turned, along, front, front, 40.0f), std::pow(0.8660254f, 40.0f), 1.0e-4f));
    CHECK(TightsSheen(turned, along, front, front, 40.0f) < TightsSheen(turned, along, front, front, 10.0f));
    // the half vector along the threads: none; tilted 30 degrees toward them: the line stays where the normal faces
    // its part across them (-Z), as strong as that part is long (cos 30)
    CHECK(Near(TightsSheen(front, along, along, along, 40.0f), 0.0f));
    const float3 tilted(0.0f, 0.5f, -0.8660254f);
    CHECK(Near(TightsSheen(front, along, tilted, tilted, 40.0f), 0.8660254f, 1.0e-4f));
    // the back of the leg, away from the half vector: none
    CHECK(Near(TightsSheen(float3(0.0f, 0.0f, 1.0f), along, front, front, 40.0f), 0.0f));
    // the sheens together: added as they are up to half of the most, bent under it above, the hue kept, no step at the knee
    const float3 dim = SheenTogether(float3(0.03f, 0.03f, 0.03f), 0.1f);
    CHECK(Near(dim.x, 0.03f) && Near(dim.z, 0.03f));
    const float3 one = SheenTogether(float3(0.1f, 0.1f, 0.1f), 0.1f);
    CHECK(Near(one.y, 0.1f - 0.05f * std::exp(-1.0f), 1.0e-5f));
    const float3 ten = SheenTogether(float3(1.0f, 0.5f, 0.25f), 0.1f);
    CHECK(0.2126f * ten.x + 0.7152f * ten.y + 0.0722f * ten.z <= 0.1f + 1.0e-6f);
    CHECK(Near(ten.x, 2.0f * ten.y, 1.0e-5f) && Near(ten.y, 2.0f * ten.z, 1.0e-5f));
    CHECK(Near(SheenTogether(float3(0.0501f, 0.0501f, 0.0501f), 0.1f).y, 0.0501f, 1.0e-5f));
    CHECK(Near(SheenTogether(float3(0.0f, 0.0f, 0.0f), 0.0f).y, 0.0f) && Near(SheenTogether(float3(1.0f, 1.0f, 1.0f), 0.0f).y, 0.0f));
    // the drops: over the place at rest at most 1, on the smaller part of a surface, the same at each look
    // (the piece lies aslant through the cubes, as cloth does: a level one between two layers of them would hold no bead)
    bool inside = true;
    int beads = 0;
    float highest = 0.0f;
    for (int i = 0; i < 200; ++i)
    {
        for (int j = 0; j < 200; ++j)
        {
            const float bead = WetBead(float3(0.0005f * static_cast<float>(i), 0.5f + 0.0005f * static_cast<float>(j), 0.031f + 0.00025f * static_cast<float>(i + j)), WET_BEAD_SHARE);
            inside = inside && bead >= 0.0f && bead <= 1.0f;
            beads += bead > 0.0f ? 1 : 0;
            highest = std::max(highest, bead);
        }
    }
    CHECK(inside);
    CHECK(beads > 200 && beads < 6000 && highest > 0.5f); // 0.5 % .. 15 % of a piece of 10 cm
    // the cloth over the knee: slack on a straight leg, tight on a bent one, as painted a hand's length away; its sheen narrower where tight
    CHECK(TightsDrawn(0.6f, 0.0f, 0.0f) < 0.4f && TightsDrawn(0.6f, 0.0f, 1.0f) > 0.9f && Near(TightsDrawn(0.6f, 0.4f, 1.0f), 0.6f, 1.0e-3f));
    CHECK(Near(TightsDrawn(0.0f, 0.0f, 1.0f), 0.0f) && TightsNarrow(1.0f) > 2.0f * TightsNarrow(0.0f));
    {
        // the dye: paler drawn than slack, and a grey whatever the thread
        const float3 navy(0.02f, 0.03f, 0.06f);
        const float3 slack = TightsDye(navy, 0.0f);
        const float3 taut = TightsDye(navy, 1.0f);
        CHECK(slack.z < navy.z && taut.x > navy.x && taut.x > slack.x && taut.z / taut.x < 1.25f);
    }
    // the knee's turn: none at rest, half a radian read back, never over 1, and a turn of the whole leg is none
    {
        const auto kneeAt = [](float a)
        {
            dl::Affine r;
            r.m[1][1] = r.m[2][2] = std::cos(a);
            r.m[1][2] = std::sin(a);
            r.m[2][1] = -std::sin(a);
            return r;
        };
        CHECK(Near(dl::KneeBend(dl::Affine{}, dl::Affine{}), 0.0f, 1.0e-3f));
        CHECK(Near(dl::KneeBend(kneeAt(0.3f), kneeAt(0.8f)), 0.5f / dl::kKneeFull, 1.0e-3f));
        CHECK(Near(dl::KneeBend(kneeAt(0.7f), kneeAt(0.7f)), 0.0f, 1.0e-3f) && Near(dl::KneeBend(kneeAt(0.0f), kneeAt(2.0f)), 1.0f));
    }
    // the wet tights: dry nothing changes, wet through they are even; between, the ankle is before the thigh and the darkening
    // before the film; no sheen past twice and a little, so [tights] still sets it
    const float3 ankle(0.05f, 0.12f, 0.02f);
    const float3 thigh(0.05f, 0.75f, 0.02f);
    CHECK(Near(TightsWetAt(ankle, 0.0f), 0.0f) && Near(TightsWetAt(thigh, 0.0f), 0.0f));
    CHECK(Near(TightsWetAt(ankle, 1.0f), 1.0f) && Near(TightsWetAt(thigh, 1.0f), 1.0f));
    float low = 0.0f;
    float high = 0.0f;
    for (int i = 0; i < 40; ++i)
    {
        low += TightsWetAt(float3(0.01f * static_cast<float>(i), 0.12f, 0.02f), 0.4f);
        high += TightsWetAt(float3(0.01f * static_cast<float>(i), 0.75f, 0.02f), 0.4f);
    }
    CHECK(low > high + 4.0f);
    CHECK(Near(TightsWet(0.0f).x, 1.0f) && Near(TightsWet(0.0f).y, 1.0f) && Near(TightsWet(0.0f).z, 1.0f));
    CHECK(TightsWet(0.4f).x < 0.65f && TightsWet(0.4f).y < 1.0f && Near(TightsWet(0.4f).z, 1.0f));
    CHECK(Near(TightsWet(1.0f).x, 0.5f) && Near(TightsWet(1.0f).y, 1.7f) && Near(TightsWet(1.0f).z, 3.0f));
    // the weave's finest stripes: a thread of 4 pixels across and down gives diagonal stripes of 4 / sqrt(2) pixels;
    // the texture's two axes running the same way on the screen (0.3 threads a pixel each) stripes of 1 / 0.6
    // pixels, gone, though each axis alone counts only 0.3; one axis alone, its threads
    CHECK(Near(TightsFootprint(float2(0.25f, 0.0f), float2(0.0f, 0.25f)), 0.3535534f, 1.0e-4f));
    CHECK(Near(TightsFootprint(float2(0.3f, 0.3f), float2(0.0f, 0.0f)), 0.6f, 1.0e-4f));
    CHECK(Near(TightsFootprint(float2(0.0f, 0.0f), float2(0.0f, 0.25f)), 0.25f, 1.0e-4f));
    CHECK(Near(TightsWeave(float2(0.25f / 600.0f, 0.25f / 600.0f), 600.0f, 0.15f,
                           TightsFootprint(float2(0.3f, 0.3f), float2(0.0f, 0.0f))),
               1.0f));
    // the weave: 1 + amount in a light cell, 1 - amount in a dark one, close up; exactly 1 at 2 pixels a stripe
    // and beyond
    CHECK(Near(TightsWeave(float2(0.25f / 600.0f, 0.25f / 600.0f), 600.0f, 0.15f, 0.0f), 1.15f, 1.0e-3f));
    CHECK(Near(TightsWeave(float2(0.75f / 600.0f, 0.25f / 600.0f), 600.0f, 0.15f, 0.0f), 0.85f, 1.0e-3f));
    CHECK(Near(TightsWeave(float2(0.25f / 600.0f, 0.25f / 600.0f), 600.0f, 0.15f, 0.5f), 1.0f));
    CHECK(Near(TightsWeave(float2(0.25f / 600.0f, 0.25f / 600.0f), 600.0f, 0.15f, 0.375f), 1.075f, 1.0e-3f));
    float sum = 0.0f;
    for (int i = 0; i < 32; ++i)
    {
        for (int j = 0; j < 32; ++j)
        {
            sum += TightsWeave(float2((i + 0.5f) / 32.0f / 600.0f, (j + 0.5f) / 32.0f / 600.0f), 600.0f, 0.15f, 0.0f);
        }
    }
    CHECK(Near(sum / 1024.0f, 1.0f, 1.0e-3f)); // as much cover on average as without the weave
    // the cover: near the edge (0.95, where 0.95 * 1.15 passes 1) the swing is the room, 0.05, so the average cover is
    // still 0.95 and none is over 1; the edge itself (1) stays 1
    float cover = 0.0f;
    float most = 0.0f;
    for (int i = 0; i < 32; ++i)
    {
        for (int j = 0; j < 32; ++j)
        {
            const float w = TightsWeave(float2((i + 0.5f) / 32.0f / 600.0f, (j + 0.5f) / 32.0f / 600.0f), 600.0f,
                                        0.15f, 0.0f);
            cover += TightsCover(0.95f, w, 0.15f);
            most = std::max(most, TightsCover(0.95f, w, 0.15f));
        }
    }
    CHECK(Near(cover / 1024.0f, 0.95f, 1.0e-3f) && most <= 1.0f);
    CHECK(Near(TightsCover(0.95f, 1.15f, 0.15f), 1.0f) && Near(TightsCover(0.95f, 0.85f, 0.15f), 0.9f));
    CHECK(Near(TightsCover(1.0f, 1.15f, 0.15f), 1.0f) && Near(TightsCover(0.8f, 1.0f, 0.15f), 0.8f));
    // where it fits (0.8 * 1.15 = 0.92) the weave keeps its whole strength, the opacity times the weave
    CHECK(Near(TightsCover(0.8f, 1.15f, 0.15f), 0.92f) && Near(TightsCover(0.8f, 0.85f, 0.15f), 0.68f));
    CHECK(Near(TightsCover(0.9f, 1.0f, 0.0f), 0.9f)); // no weave
    // the sun's ramp under them: the skin's toony 0.9 (a ramp 0.2 wide in cosine) with no mask, at most `soft` 0.5
    // under the full mask (1.0 wide), halfway along its border; a toony already under `soft` is kept
    CHECK(Near(TightsToony(0.9f, 0.5f, 0.0f), 0.9f) && Near(TightsToony(0.9f, 0.5f, 1.0f), 0.5f));
    CHECK(Near(TightsToony(0.9f, 0.5f, 0.5f), 0.7f) && Near(TightsToony(0.3f, 0.5f, 1.0f), 0.3f));
    // the shading 0.15 in cosine past the line: lit through and through with the skin's cut, partly under the tights
    CHECK(Near(MToonShading(0.15f, 0.0f, TightsToony(0.9f, 0.5f, 0.0f)), 1.0f));
    CHECK(Near(MToonShading(0.15f, 0.0f, TightsToony(0.9f, 0.5f, 1.0f)), 0.65f));
}

} // namespace

// 9. the wet (render/Wet.h, [wet]): soaked in the open, dry under a roof, never past where it ends up
void TestWet()
{
    const dl::WetLook w;
    CHECK(Near(dl::SettledWet(1.0f, false), 1.0f) && Near(dl::SettledWet(1.0f, true), 0.0f) && Near(dl::SettledWet(0.0f, false), 0.0f));
    CHECK(Near(dl::SoakedWet(0.0f, 1.0f, false, w.soakSeconds, w), 1.0f - std::exp(-1.0f), 1.0e-4f));
    CHECK(Near(dl::SoakedWet(1.0f, 1.0f, true, w.drySeconds, w), std::exp(-1.0f), 1.0e-4f));
    CHECK(dl::SoakedWet(1.0f, 1.0f, true, 1.0e6f, w) == 0.0f && dl::SoakedWet(0.5f, 1.0f, false, 0.0f, w) == 0.5f);
    float wet = 0.0f; // 60 frames of a second are one step of a second
    for (int i = 0; i < 60; ++i)
    {
        wet = dl::SoakedWet(wet, 1.0f, false, 1.0f / 60.0f, w);
    }
    CHECK(Near(wet, dl::SoakedWet(0.0f, 1.0f, false, 1.0f, w), 1.0e-4f));

    dl::Config config;
    config.ParseString("[wet]\nsoak_seconds = 5\nleather = 0.9 0.4 60\ncloth = 2 0.1\nhair = 7 0.2 0\n");
    const dl::WetLook read = dl::ReadCharacterLook(config).wet;
    CHECK(Near(read.soakSeconds, 5.0f) && Near(read.drySeconds, w.drySeconds) && read.beads);
    CHECK(Near(read.finish[3].dark, 0.9f) && Near(read.finish[3].gloss, 0.4f) && Near(read.finish[3].power, 60.0f));
    CHECK(Near(read.finish[0].dark, w.finish[0].dark));                                    // two numbers are none
    CHECK(Near(read.finish[2].dark, 1.0f) && Near(read.finish[2].power, 1.0f));            // pulled into range
    config.ParseString("[render]\nquality = low\n");
    CHECK(!dl::ReadCharacterLook(config).wet.beads);

    const dl::ToonConstants k = dl::MakeToonConstants(dl::SkinToon{}, dl::Shading::Character, dl::CharacterLook{}, dl::LightingSet{}, 0.0f, dl::Finish::Leather);
    CHECK(Near(k.step[3], w.finish[3].dark) && Near(k.moment[3], w.finish[3].gloss) && Near(k.tint[3], w.finish[3].power));
}

int main()
{
    TestShading();
    TestRim();
    TestFigureLight();
    TestFaceTurn();
    TestLightHue();
    TestLampFade();
    TestMatcap();
    TestOutline();
    TestConstants();
    TestSettings();
    TestTights();
    TestWet();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
