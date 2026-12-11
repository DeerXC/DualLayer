// test_style.cpp - tests of the style of the light (no window, no GPU): the functions of shaders/lighting.hlsli under
// "the style of the light" (through a stand-in for the vector types of HLSL: tests/hlsl_shim.h) and the numbers that
// feed them (src/render/LightingSettings.h: StyleLookOf, MakeStyle, the keys of [lighting]).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_style.cpp src/core/Config.cpp -o test_style
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only style
// What is checked:
//   1. the lamp: the rings (0 at 0, only rising, flat in the middle of a step, the amount 0 leaves the smooth light),
//      the warmth (the core whiter than the edge), and that a style of 0 is exactly the smooth lamp of LampShade
//   2. the sun: the hard steps (three tones, the ends, only rising, flat inside a tone, the width of an edge), the
//      clouds (the range, the amount, the
//      drift, the share of the sky they cover, the same value along a ray of light), the rim (none on a floor, none
//      seen squarely, more at the edge), the rim of a character (its band, its side, its soft edge)
//   3. a surface: the plain sum when the style is 0; the cool fill on the shadow side only; the rim of the stone is a
//      third of the rim of the rest; the painted stone (identity at 0, a bounded change, damp darker and cooler); the
//      haze (nothing near)
//   4. the grade: identity when neutral, the contrast keeps the middle grey, the corners, no negative colour, the
//      saturation
//   5. the settings: the defaults, nonsense pulled in, the keys of the config, MakeStyle (plain = zeros, the master,
//      the shafts need the shadows, A and B differ), and the looks (cool and tones keep the brightness)
//   7. the ink lines of docs/DESIGN.md 6.1 and 6.2 (S2): shaders/lines.hlsli on a depth buffer that the test makes (a house, a
//      crate, a pole, a ramp): no line on a plane or inside a face, the outline on the near side only, an inner edge
//      for a turn of 50 degrees and not for 20, the fade, the width, the colour; and the settings, the registers and
//      the shipped file
//   9. a very bright light (a lamp or the lantern on a pale ground) is pulled toward the grey of its own brightness by
//      StyleGrade, so that it is not one flat orange whatever its brightness
//   6. the look of docs/DESIGN.md 6.1 and 6.2, with the settings that config/default.ini really has: A in three tones (sunny
//      wall, ground, shadow) with a cool shadow; B with its open ground not pale, its route readable in the moon alone
//      and its deepest dark not below L* 12; the distance of A lavender and pale (the haze and the far fog), that of B
//      as it was; the horizon of the sky of A and of B is the colour of their far land (no band of the old horizon)
//   8. the sky: its horizon leans to the hue that the far land fades to (LeanToHue, StyleSky), none overhead, none in
//      the plain view; the sky that the water reflects is the sky of the picture (StyleWaterSky): the sea meets the
//      horizon in its colour
//  10. the rain of B (6.11): shaders/rain.hlsli as C++ (the drops that live in the world: their number, place, fall and
//      thickness on the screen, the light of the lamps, the shelter of the moon; the rings; the dry circle; the wet
//      look; the sky under cloud; the light of a lamp on a drop within a few metres, far rain going into the fog, the
//      rain thinned from the air), the keys of [rain], the registers of the two passes and the look of B in the rain
//      against the numbers of 6.10 (the ground, the shadow, the deepest dark, the horizon)
//  11. the sea, the halos and the water that runs downhill in the rain (6.11, R3): no glint of the moon and fewer white
//      crests far away under cloud (A is as it was), the halos 30% stronger in the wet, and the rills (which slopes
//      carry them, which way they run, the pattern that runs, the key and the register)
//  12. the sky of the look (6.3, 6.11): shaders/sky.hlsli as C++: no cloud and no star under the horizon, the clouds
//      banked low and the sky open overhead, the light of a cloud in its painted steps, a sky with no cloud left as it
//      was, the stars a few in a hundred rays and only a pixel or two wide, the falling star only in its short run, and
//      the keys of [lighting] that feed it
//  13. the reflections in the water (6.6): shaders/reflect.hlsli as C++: its near and far planes those of Planes.h,
//      its depth the inverse of the perspective, a walk that reaches past the fog with fine first steps, a thickness
//      that a step cannot jump over, and no reflection at the edge of the screen; the glow on the water: the glitter widest
//      where the half vector is the normal and wider with a larger spread, its sparks about as many as the path says, a lamp's
//      streak longer up and down than across, the lowered moon on the same bearing, and the keys of [lighting] that feed it
// Returns 1 when a check fails.

#include "check.h"
#include "render/BloomSettings.h"
#include "render/Grade.h"
#include "render/LightingSettings.h"
#include "render/LineSettings.h"
#include "render/Planes.h"
#include "render/RainSettings.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <limits>
#include <sstream>
#include <string>
#include <vector>

// the shader maths, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"
#include "../shaders/lines.hlsli"
#include "../shaders/lines_blend.hlsli"
#include "../shaders/rain.hlsli"
#include "../shaders/sky.hlsli"
#include "../shaders/reflect.hlsli"

#include "hlsl_shim_end.h"

namespace
{

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

bool Near3(const float3& a, const float3& b, float eps)
{
    return Near(a.x, b.x, eps) && Near(a.y, b.y, eps) && Near(a.z, b.z, eps);
}

// the steps of the sun as the game passes them (styleToon.xyz from MakeStyle of the default settings)
const float3 kSteps(dl::LightingSettings{}.toonLow, dl::LightingSettings{}.toonHigh, dl::LightingSettings{}.toonMiddle);

// a style that changes nothing
StyleParams Neutral()
{
    StyleParams s{};
    s.saturation = 1.0f;
    s.contrast = 1.0f;
    s.cool = float3(1.0f, 1.0f, 1.0f);
    s.low = float3(1.0f, 1.0f, 1.0f);
    s.high = float3(1.0f, 1.0f, 1.0f);
    s.farTint = float3(1.0f, 1.0f, 1.0f);
    s.shaftSteps = 8.0f;
    s.toonSteps = kSteps; // the shape of the steps (inert while toon is 0)
    return s;
}

// the style of moment `layer` (0 = A, 1 = B) with the settings `set`, as the shader reads it for a flat face
StyleParams StyleOf(const dl::LightingSettings& set, int layer)
{
    const dl::StyleConstants c = dl::MakeStyle(set, layer, false);
    StyleParams s{};
    s.toon = c.grade2[0];
    s.rim = c.grade2[1];
    s.saturation = c.grade2[2];
    s.vignette = c.grade2[3];
    s.contrast = c.misc[2];
    s.cool = float3(c.cool[0], c.cool[1], c.cool[2]);
    s.coolAmount = c.cool[3];
    s.low = float3(c.low[0], c.low[1], c.low[2]);
    s.lowAmount = c.low[3];
    s.high = float3(c.high[0], c.high[1], c.high[2]);
    s.highAmount = c.high[3];
    s.cloud = c.light[0];
    s.lampRings = c.light[1];
    s.shaft = c.light[2];
    s.shaftSteps = c.light[3];
    s.wash = c.misc[0];
    s.damp = c.misc[1];
    s.farTint = float3(c.hazeTint[0], c.hazeTint[1], c.hazeTint[2]);
    s.farAmount = c.hazeTint[3];
    s.farFog = c.more[0];
    s.highlight = c.more[1];
    s.toonEdge = 0.0f; // a flat face has no change of the cosine over a pixel: its steps are hard
    s.toonSteps = float3(c.toon[0], c.toon[1], c.toon[2]);
    return s;
}

// a style with every part on (the looks of A at full strength)
StyleParams Full()
{
    return StyleOf(dl::LightingSettings{}, 0);
}

// ---- 1. the lamp

void TestLamp()
{
    CHECK(LampRings(0.0f, 1.0f) == 0.0f && LampRings(0.0f, 0.0f) == 0.0f);
    bool smoothKept = true;
    bool rising = true;
    bool bounded = true;
    float last = -1.0f;
    for (int i = 0; i <= 2000; ++i)
    {
        const float att = 0.7f * static_cast<float>(i) / 2000.0f;
        smoothKept = smoothKept && LampRings(att, 0.0f) == att; // an amount of 0 is the smooth light, exactly
        const float r = LampRings(att, 1.0f);
        rising = rising && r >= last - 1.0e-6f;
        bounded = bounded && r >= 0.0f && r <= 0.667f + 1.0e-4f;
        last = r;
    }
    CHECK(smoothKept && rising && bounded);
    // flat in the middle of a step: between two samples a hair apart the rings change less than the smooth light, and
    // between steps more (find the largest and the smallest slope over the range)
    float lo = 1.0e9f;
    float hi = 0.0f;
    for (int i = 40; i < 600; ++i)
    {
        const float a0 = 0.001f * static_cast<float>(i);
        const float slope = (LampRings(a0 + 0.0005f, 1.0f) - LampRings(a0, 1.0f)) / 0.0005f;
        lo = std::min(lo, slope);
        hi = std::max(hi, slope);
    }
    CHECK(lo < 0.15f * hi); // the plateaus of the rings and their risers are plain to see
    CHECK(Near(LampRings(0.2f, 0.5f), 0.5f * (0.2f + LampRings(0.2f, 1.0f)), 1.0e-6f)); // the amount is a mix

    const float3 amber(1.0f, 0.7f, 0.4f);
    CHECK(Near3(LampWarmth(amber, 0.1f, 0.0f), amber, 0.0f)); // an amount of 0: the colour as it is
    const float3 core = LampWarmth(amber, 0.5f, 1.0f);
    const float3 edge = LampWarmth(amber, 0.01f, 1.0f);
    CHECK(core.y / core.x > edge.y / edge.x && core.z / core.x > edge.z / edge.x); // the core is whiter than the edge
    CHECK(edge.x > 0.0f && edge.y > 0.0f && edge.z > 0.0f && core.x <= amber.x + 1.0e-6f);

    // a style of 0 is the smooth lamp
    const float3 p(0, 0, 0);
    const float3 n(0, 1, 0);
    const float3 v(0, 1, 0);
    const float3 lp(1.0f, 3.0f, 0.5f);
    const LampLight a = LampShade(p, n, v, lp, 14.0f, amber * 18.0f, 0.5f, 16.0f);
    const LampLight b = LampShadeStyled(p, n, v, lp, 14.0f, amber * 18.0f, 0.5f, 16.0f, 0.0f);
    CHECK(a.diffuse.x == b.diffuse.x && a.diffuse.y == b.diffuse.y && a.specular.z == b.specular.z);
    const LampLight c = LampShadeStyled(p, n, v, lp, 14.0f, amber * 18.0f, 0.5f, 16.0f, 1.0f);
    CHECK(c.diffuse.x > 0.0f && c.diffuse.x < 2.0f * a.diffuse.x && c.diffuse.y < c.diffuse.x);
    const LampLight beyond = LampShadeStyled(p, n, v, float3(0, 20.0f, 0), 14.0f, amber * 18.0f, 0.5f, 16.0f, 1.0f);
    CHECK(beyond.diffuse.x == 0.0f && beyond.specular.x == 0.0f); // still no light beyond the range
}

// ---- 2. the sun

void TestSun()
{
    CHECK(ToonRamp(0.0f, 1.0f, kSteps) == 0.0f && Near(ToonRamp(1.0f, 1.0f, kSteps), 1.0f, 1.0e-6f));
    bool plain = true;
    bool rising = true;
    float last = -1.0f;
    for (int i = 0; i <= 1000; ++i)
    {
        const float x = static_cast<float>(i) / 1000.0f;
        plain = plain && ToonRamp(x, 0.0f, kSteps) == x;
        const float r = ToonRamp(x, 1.0f, kSteps);
        rising = rising && r >= last - 1.0e-6f && r <= 1.0f + 1.0e-6f;
        last = r;
    }
    CHECK(plain && rising);
    // three tones with hard edges (6.10): none of the sun below a cosine of 0.14, 0.46 of it from there, all of it
    // from 0.52
    bool none = true;
    bool part = true;
    bool all = true;
    for (int i = 0; i <= 100; ++i)
    {
        const float x = static_cast<float>(i) / 100.0f;
        none = none && (x > 0.1399f || ToonRamp(x, 1.0f, kSteps) == 0.0f);
        part = part && (x < 0.1401f || x > 0.5199f || Near(ToonRamp(x, 1.0f, kSteps), 0.46f, 1.0e-6f));
        all = all && (x < 0.5201f || Near(ToonRamp(x, 1.0f, kSteps), 1.0f, 1.0e-6f));
    }
    CHECK(none && part && all);
    CHECK(ToonRamp(0.1399f, 1.0f, kSteps) == 0.0f && Near(ToonRamp(0.1401f, 1.0f, kSteps), 0.46f, 1.0e-6f)); // the edge is a step
    CHECK(ToonRamp(0.55f, 1.0f, kSteps) > ToonRamp(0.25f, 1.0f, kSteps) + 0.4f && ToonRamp(0.25f, 1.0f, kSteps) > ToonRamp(0.05f, 1.0f, kSteps) + 0.4f);
    // the width of an edge: `edge` wide, centred on the step, half way at its middle, only rising
    CHECK(ToonRampEdge(0.09f, 1.0f, 0.1f, kSteps) == 0.0f && Near(ToonRampEdge(0.19f, 1.0f, 0.1f, kSteps), 0.46f, 1.0e-6f));
    CHECK(Near(ToonRampEdge(0.14f, 1.0f, 0.1f, kSteps), 0.23f, 1.0e-5f) &&
          Near(ToonRampEdge(0.52f, 1.0f, 0.1f, kSteps), 0.73f, 1.0e-5f));
    bool softRising = true;
    float prev = -1.0f;
    for (int i = 0; i <= 1000; ++i)
    {
        const float r = ToonRampEdge(static_cast<float>(i) / 1000.0f, 1.0f, 0.1f, kSteps);
        softRising = softRising && r >= prev - 1.0e-6f && r <= 1.0f + 1.0e-6f;
        prev = r;
    }
    CHECK(softRising);
    CHECK(ToonRampEdge(0.3f, 0.0f, 0.1f, kSteps) == 0.3f); // an amount of 0 leaves the cosine as it is, whatever the edge
    CHECK(Near(ToonRampEdge(0.3f, 0.5f, 0.0f, kSteps), 0.5f * (0.3f + 0.46f), 1.0e-6f)); // the amount is a mix
    // an edge of 0 is hard
    CHECK(ToonRampEdge(0.1399f, 1.0f, 0.0f, kSteps) == 0.0f && Near(ToonRampEdge(0.1401f, 1.0f, 0.0f, kSteps), 0.46f, 1.0e-6f));

    // the clouds
    const float3 up(-0.3f, 0.8f, -0.5f); // the moon of B: steep, the light never below 0.3 of vertical
    CHECK(CloudShade(float3(3, 4, 5), up, 7.0f, 0.0f) == 1.0f); // an amount of 0: no cloud
    int covered = 0;
    int total = 0;
    bool inRange = true;
    for (int i = 0; i < 80; ++i)
    {
        for (int j = 0; j < 80; ++j)
        {
            const float s =
                CloudShade(float3(5.0f * static_cast<float>(i), 0.0f, 5.0f * static_cast<float>(j)), up, 3.0f, 0.4f);
            inRange = inRange && s >= 0.6f - 1.0e-5f && s <= 1.0f;
            covered += s < 0.8f ? 1 : 0;
            ++total;
        }
    }
    const float share = static_cast<float>(covered) / static_cast<float>(total);
    CHECK(inRange && share > 0.15f && share < 0.65f); // a fair share of the ground is under a cloud, never all or none
    // a cloud has a soft but short edge: two points 10 cm apart never differ by much
    bool soft = true;
    for (int i = 0; i < 4000; ++i)
    {
        const float x = 0.37f * static_cast<float>(i);
        soft = soft && Near(CloudShade(float3(x, 0, 11.0f), up, 3.0f, 0.5f),
                            CloudShade(float3(x + 0.1f, 0, 11.0f), up, 3.0f, 0.5f), 0.12f);
    }
    CHECK(soft);
    // they drift: after a minute a point is not under the same cloud everywhere
    int changed = 0;
    for (int i = 0; i < 200; ++i)
    {
        const float3 p(7.0f * static_cast<float>(i), 0.0f, 13.0f);
        changed += std::fabs(CloudShade(p, up, 0.0f, 0.5f) - CloudShade(p, up, 60.0f, 0.5f)) > 0.1f ? 1 : 0;
    }
    CHECK(changed > 10);
    // the shadow lies along the light: two points on the same ray to the sun are under the same cloud
    bool along = true;
    for (int i = 0; i < 100; ++i)
    {
        const float3 p(9.0f * static_cast<float>(i), 2.0f * static_cast<float>(i % 7),
                       4.0f * static_cast<float>(i % 11));
        const float3 q = p + up * 5.0f;
        along = along && Near(CloudShade(p, up, 5.0f, 0.5f), CloudShade(q, up, 5.0f, 0.5f), 1.0e-3f);
    }
    CHECK(along);
    // a low sun does not stretch the clouds without end: the light is taken as no lower than 0.3 of vertical
    const float3 low(-0.9f, 0.05f, 0.0f);
    const float s1 = CloudShade(float3(100.0f, 30.0f, 0.0f), low, 1.0f, 0.5f);
    CHECK(s1 >= 0.5f - 1.0e-5f && s1 <= 1.0f);

    // the rim
    CHECK(RimTerm(1.0f, 1.0f, 0.0f) == 0.0f);                                       // seen squarely: none
    CHECK(RimTerm(0.0f, 1.0f, 1.0f) == 0.0f && RimTerm(0.0f, 1.0f, -1.0f) == 0.0f); // a floor or a ceiling: none
    CHECK(RimTerm(0.1f, 1.0f, 0.0f) > RimTerm(0.5f, 1.0f, 0.0f) &&
          RimTerm(0.5f, 1.0f, 0.0f) > RimTerm(0.9f, 1.0f, 0.0f));
    CHECK(RimTerm(0.1f, 1.0f, 0.0f) > RimTerm(0.1f, 0.0f, 0.0f) &&
          RimTerm(0.1f, 0.0f, 0.0f) > 0.0f); // more toward the light, some away
    CHECK(RimTerm(0.0f, 1.0f, 0.0f) <= 1.0f);

    // the rim of a character: a band of `width` along the outline, on the side toward the light, also on what looks up
    const float width = 0.3f;
    CHECK(CharacterRim(1.0f, 1.0f, width, 0.0f) == 0.0f);                          // seen squarely: none
    CHECK(CharacterRim(0.0f, 1.0f, width, 0.0f) == 1.0f);                          // at the outline, the light behind it
    CHECK(CharacterRim(0.0f, 0.0f, width, 0.0f) == 0.0f && CharacterRim(0.0f, -0.5f, width, 0.0f) == 0.0f); // away
    CHECK(CharacterRim(0.29f, 1.0f, width, 0.0f) == 1.0f && CharacterRim(0.31f, 1.0f, width, 0.0f) == 0.0f); // its width
    CHECK(Near(CharacterRim(width, 1.0f, width, 0.04f), 0.5f, 1.0e-6f));           // the middle of a soft edge
    CHECK(CharacterRim(0.1f, 0.5f, width, 0.0f) == 0.5f);                          // as strong as the light falls
    bool falling = true;
    for (int i = 1; i <= 100; ++i)
    {
        falling = falling && CharacterRim(0.01f * i, 0.8f, width, 0.05f) <= CharacterRim(0.01f * (i - 1), 0.8f, width, 0.05f);
    }
    CHECK(falling); // never more further in from the outline

    // a character's texture toward its own grey: 1 keeps it, 0 is the grey, the grey itself never moves
    const float3 cobalt(0.05f, 0.15f, 0.7f);
    const float cobaltGrey = 0.2126f * 0.05f + 0.7152f * 0.15f + 0.0722f * 0.7f;
    CHECK(Near3(CharacterAlbedo(cobalt, 1.0f), cobalt, 1.0e-6f));
    CHECK(Near3(CharacterAlbedo(cobalt, 0.0f), float3(cobaltGrey, cobaltGrey, cobaltGrey), 1.0e-6f));
    const float3 half = CharacterAlbedo(cobalt, 0.5f);
    CHECK(Near(0.2126f * half.x + 0.7152f * half.y + 0.0722f * half.z, cobaltGrey, 1.0e-6f)); // the value is kept
    CHECK(half.z < cobalt.z && half.z > cobaltGrey);
    CHECK(Near3(CharacterAlbedo(float3(0.4f, 0.4f, 0.4f), 0.3f), float3(0.4f, 0.4f, 0.4f), 1.0e-6f));

    // the sky in a character's shade: none where the sun falls whole, all of `fill` where it does not, whatever the colour
    const float3 skyShade(0.2f, 0.18f, 0.35f);
    CHECK(Near3(CharacterSkyFill(skyShade, 1.0f, 0.5f), float3(0, 0, 0), 0.0f));
    CHECK(Near3(CharacterSkyFill(skyShade, 0.0f, 0.5f), skyShade * 0.5f, 1.0e-6f));
    CHECK(Near3(CharacterSkyFill(skyShade, 0.0f, 0.0f), float3(0, 0, 0), 0.0f));
    CHECK(Near3(CharacterSkyFill(skyShade, 0.25f, 1.0f), skyShade * 0.75f, 1.0e-6f));

    // the contact shadow under the feet (ContactShade): all of the strength at the feet, none past the radius, only
    // falling outward, none on a wall or a jump's height away, and stretched away from the light with its near end kept
    const float3 none3(0, 0, 0);
    const float3 east(1, 0, 0); // away from the light: +x
    CHECK(ContactShade(none3, 1.0f, none3, 0.0f, 0.6f, 0.7f, 0.0f, 0.6f) == 0.0f);
    CHECK(ContactShade(none3, 1.0f, none3, 0.35f, 0.0f, 0.7f, 0.0f, 0.6f) == 0.0f);
    CHECK(std::fabs(ContactShade(none3, 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f) - 0.6f) < 1.0e-6f);
    CHECK(ContactShade(float3(0.36f, 0, 0), 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f) == 0.0f);
    float contactBefore = 1.0f;
    bool contactFalling = true;
    for (int i = 0; i <= 20; ++i)
    {
        const float c = ContactShade(float3(0.0f, 0.0f, 0.02f * i), 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f);
        contactFalling = contactFalling && c <= contactBefore;
        contactBefore = c;
    }
    CHECK(contactFalling);
    CHECK(ContactShade(float3(0.1f, 0, 0), 0.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f) == 0.0f); // a wall
    CHECK(ContactShade(float3(0.1f, -0.6f, 0), 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f) == 0.0f); // a jump
    CHECK(ContactShade(float3(0.1f, -0.3f, 0), 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f) <
          ContactShade(float3(0.1f, 0.0f, 0), 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f));
    // stretched by 1: it reaches 1.5 radii away from the light, still ends one radius toward it, keeps its width
    CHECK(ContactShade(float3(0.5f, 0, 0), 1.0f, east, 0.35f, 0.6f, 0.7f, 1.0f, 0.6f) > 0.0f);
    CHECK(ContactShade(float3(0.5f, 0, 0), 1.0f, east, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f) == 0.0f);
    CHECK(ContactShade(float3(-0.36f, 0, 0), 1.0f, east, 0.35f, 0.6f, 0.7f, 1.0f, 0.6f) == 0.0f);
    CHECK(ContactShade(float3(0.35f, 0, 0.36f), 1.0f, east, 0.35f, 0.6f, 0.7f, 1.0f, 0.6f) == 0.0f);
    // the light overhead (no direction on the ground): round, whatever the stretch
    CHECK(ContactShade(float3(0.2f, 0, 0), 1.0f, none3, 0.35f, 0.6f, 0.7f, 2.0f, 0.6f) ==
          ContactShade(float3(0.2f, 0, 0), 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f));
}

// ---- 3. a surface

void TestSurface()
{
    const float3 albedo(0.6f, 0.4f, 0.3f);
    const float3 sky(0.2f, 0.18f, 0.3f);
    const float3 sunColour(1.0f, 0.8f, 0.5f);
    const float3 none(0, 0, 0);
    const float3 n(0, 1, 0);
    const float3 v = normalize(float3(0.3f, 0.5f, 0.8f));
    const float3 toSun = normalize(float3(0.2f, 1.0f, 0.1f));
    // style 0: the sum of the plain light
    const float diffuse = saturate(dot(n, toSun));
    const float3 plainSum = albedo * sky + albedo * sunColour * diffuse * 0.8f + sunColour * (0.1f * 0.8f) +
                            albedo * 0.05f + albedo * float3(0.1f, 0.1f, 0.0f) + float3(0.0f, 0.0f, 0.02f);
    const float3 got = StyleShade(albedo, n, toSun, v, sky, sunColour, 0.8f, 0.1f, 0.05f, float3(0.1f, 0.1f, 0.0f),
                                  float3(0.0f, 0.0f, 0.02f), 1.0f, Neutral());
    CHECK(Near3(got, plainSum, 1.0e-5f));

    // the cool fill: only where the sun does not reach
    StyleParams cool = Neutral();
    cool.cool = float3(0.8f, 0.92f, 1.28f);
    cool.coolAmount = 1.0f;
    const float3 lit =
        StyleShade(albedo, n, n, v, sky, none, 1.0f, 0.0f, 0.0f, none, none, 1.0f, cool); // the sun squarely on it
    const float3 litPlain = StyleShade(albedo, n, n, v, sky, none, 1.0f, 0.0f, 0.0f, none, none, 1.0f, Neutral());
    CHECK(Near3(lit, litPlain, 1.0e-6f)); // a face in the sun is untouched
    const float3 shade = StyleShade(albedo, n, toSun, v, sky, none, 0.0f, 0.0f, 0.0f, none, none, 1.0f, cool);
    const float3 shadePlain = StyleShade(albedo, n, toSun, v, sky, none, 0.0f, 0.0f, 0.0f, none, none, 1.0f, Neutral());
    CHECK(shade.z / shade.x > 1.4f * shadePlain.z / shadePlain.x); // the shadow leans blue
    const float3 back =
        StyleShade(albedo, float3(0, -1, 0), toSun, v, sky, none, 1.0f, 0.0f, 0.0f, none, none, 1.0f, cool);
    CHECK(back.z / back.x >
          1.4f * (albedo.z * sky.z) / (albedo.x * sky.x)); // so does a face that looks away from the sun
    // the bands change what a tilted face gets of the sun, not a face squarely in it
    StyleParams bands = Neutral();
    bands.toon = 1.0f;
    const float3 up = StyleShade(albedo, float3(0, 1, 0), float3(0, 1, 0), float3(0, 1, 0), none, sunColour, 1.0f, 0.0f,
                                 0.0f, none, none, 1.0f, bands);
    CHECK(Near3(up, albedo * sunColour, 1.0e-5f));
    // a flat face is a flat fill (6.10): inside a tone its colour does not depend on the cosine to the sun
    const float tilts[] = {0.16f, 0.30f, 0.45f, 0.50f};
    bool flatFill = true;
    float3 firstFill;
    for (int i = 0; i < 4; ++i)
    {
        const float3 tilt(std::sqrt(1.0f - tilts[i] * tilts[i]), tilts[i], 0.0f);
        const float3 fill =
            StyleShade(albedo, tilt, float3(0, 1, 0), tilt, none, sunColour, 1.0f, 0.0f, 0.0f, none, none, 1.0f, bands);
        if (i == 0)
        {
            firstFill = fill;
        }
        flatFill = flatFill && Near3(fill, firstFill, 1.0e-6f);
    }
    CHECK(flatFill && Near3(firstFill, albedo * sunColour * 0.46f, 1.0e-5f)); // the middle tone: 0.46 of the sun
    // a soft edge (a round thing) is only between the tones: the same face with an edge of 0.1 differs only near a step
    StyleParams softEdge = bands;
    softEdge.toonEdge = 0.1f;
    const float3 farFromStep(std::sqrt(1.0f - 0.3f * 0.3f), 0.3f, 0.0f);
    const float3 softFill = StyleShade(albedo, farFromStep, float3(0, 1, 0), farFromStep, none, sunColour, 1.0f, 0.0f,
                                       0.0f, none, none, 1.0f, softEdge);
    CHECK(Near3(softFill, firstFill, 1.0e-6f));
    // the rim: it adds light, never takes it, and the stone has a third of it
    StyleParams rim = Neutral();
    rim.rim = 1.0f;
    const float3 side = normalize(float3(1.0f, 0.0f, 0.2f)); // a wall
    const float3 eye = normalize(float3(0.1f, 0.0f, 1.0f));  // seen almost edge-on
    const float3 noRim =
        StyleShade(albedo, side, side, eye, sky, sunColour, 1.0f, 0.0f, 0.0f, none, none, 1.0f, Neutral());
    const float3 thing = StyleShade(albedo, side, side, eye, sky, sunColour, 1.0f, 0.0f, 0.0f, none, none, 1.0f, rim);
    const float3 stone = StyleShade(albedo, side, side, eye, sky, sunColour, 1.0f, 0.0f, 0.0f, none, none, 0.35f, rim);
    CHECK(thing.x > noRim.x && thing.y > noRim.y && thing.z > noRim.z);
    CHECK(Near((stone.x - noRim.x) / (thing.x - noRim.x), 0.35f, 1.0e-4f));

    // the painted stone
    const float3 wallN(1, 0, 0);
    CHECK(Near3(PaintAlbedo(albedo, float3(3, 4, 5), wallN, 0.7f, Neutral()), albedo,
                1.0e-6f)); // wash 0, damp 0: as it was
    StyleParams paint = Neutral();
    paint.wash = 1.0f;
    float minV = 10.0f;
    float maxV = 0.0f;
    bool deterministic = true;
    for (int i = 0; i < 3000; ++i)
    {
        const float3 p(1.7f * static_cast<float>(i), 0.9f * static_cast<float>(i % 40),
                       2.3f * static_cast<float>(i % 97));
        const float3 a = PaintAlbedo(float3(0.5f, 0.5f, 0.5f), p, (i % 2) != 0 ? float3(0, 1, 0) : wallN, 0.0f, paint);
        const float3 b = PaintAlbedo(float3(0.5f, 0.5f, 0.5f), p, (i % 2) != 0 ? float3(0, 1, 0) : wallN, 0.0f, paint);
        deterministic = deterministic && a.x == b.x && a.y == b.y && a.z == b.z;
        minV = std::min(minV, a.y);
        maxV = std::max(maxV, a.y);
    }
    CHECK(deterministic && minV >= 0.5f * 0.80f - 1.0e-5f && maxV <= 0.5f * 1.14f + 1.0e-5f);
    CHECK(maxV - minV > 0.04f); // the blotches can be seen
    StyleParams damp = Neutral();
    damp.damp = 1.0f;
    const float3 wet = PaintAlbedo(albedo, float3(3, 4, 5), wallN, 1.0f, damp);
    CHECK(wet.x < albedo.x && wet.y < albedo.y && wet.z < albedo.z &&
          wet.z / wet.x > albedo.z / albedo.x);                                             // darker and cooler
    CHECK(Near3(PaintAlbedo(albedo, float3(3, 4, 5), wallN, 0.0f, damp), albedo, 1.0e-6f)); // dry: as it was

    // the haze
    StyleParams haze = Neutral();
    haze.farTint = float3(0.8f, 0.9f, 1.2f);
    haze.farAmount = 1.0f;
    const float3 base(0.8f, 0.7f, 0.6f);
    CHECK(Near3(StyleHaze(base, 10.0f, haze), base, 0.0f) && Near3(StyleHaze(base, 24.0f, haze), base, 1.0e-6f));
    // far away the haze has the hue of farTint and the brightness that it had
    const float3 grey(0.2126f, 0.7152f, 0.0722f);
    const float3 farAway = StyleHaze(base, 300.0f, haze);
    CHECK(Near(farAway.x / farAway.z, haze.farTint.x / haze.farTint.z, 1.0e-5f) &&
          Near(farAway.y / farAway.z, haze.farTint.y / haze.farTint.z, 1.0e-5f));
    CHECK(Near(dot(farAway, grey), dot(base, grey), 1.0e-5f));
    // on the way (to 200 m, where it has all leaned) it leans more and more toward blue; the brightness never changes
    float lastBlue = base.z / base.x;
    bool leaning = true;
    bool bright = true;
    for (float metres = 30.0f; metres <= 180.0f; metres += 30.0f)
    {
        const float3 h = StyleHaze(base, metres, haze);
        leaning = leaning && h.z / h.x > lastBlue;
        bright = bright && Near(dot(h, grey), dot(base, grey), 1.0e-5f);
        lastBlue = h.z / h.x;
    }
    CHECK(leaning && bright);
    CHECK(Near3(StyleHaze(base, 300.0f, Neutral()), base, 0.0f));
    // the far fog: none within 100 m, all of it from 280 m, rising in between; the fog of the model is kept
    StyleParams fog = Neutral();
    fog.farFog = 0.5f;
    CHECK(StyleFarFog(0.0f, fog) == 0.0f && StyleFarFog(100.0f, fog) == 0.0f);
    CHECK(Near(StyleFarFog(280.0f, fog), 0.5f, 1.0e-6f) && Near(StyleFarFog(900.0f, fog), 0.5f, 1.0e-6f));
    bool fogRising = true;
    float lastFog = -1.0f;
    for (int i = 0; i <= 300; ++i)
    {
        const float f = StyleFarFog(static_cast<float>(i), fog);
        fogRising = fogRising && f >= lastFog && f <= 0.5f + 1.0e-6f;
        lastFog = f;
    }
    CHECK(fogRising && StyleFarFog(300.0f, Neutral()) == 0.0f);
    CHECK(Near(StyleFog(0.3f, 50.0f, fog), 0.3f, 1.0e-6f));                // near: the fog of the model alone
    CHECK(Near(StyleFog(0.3f, 300.0f, fog), 1.0f - 0.7f * 0.5f, 1.0e-6f)); // far: both, one over the other
    CHECK(Near(StyleFog(0.0f, 300.0f, fog), 0.5f, 1.0e-6f) && StyleFog(1.0f, 300.0f, fog) == 1.0f);
    CHECK(Near(StyleFog(0.4f, 900.0f, Neutral()), 0.4f, 1.0e-6f)); // no far fog: the fog of the model
    // the sky (6.10, S3c): the lean of the far distance, strongest at the horizon, none overhead, none when the
    // style is off
    CHECK(Near3(LeanToHue(base, haze.farTint, 0.0f), base, 0.0f));
    const float3 leant = LeanToHue(base, haze.farTint, 1.0f);
    CHECK(Near(dot(leant, grey), dot(base, grey), 1.0e-5f) &&
          Near(leant.z / leant.x, haze.farTint.z / haze.farTint.x, 1.0e-5f));
    // the haze is the lean by the distance, whichever way it is written
    const float byDistance = smoothstep(24.0f, 200.0f, 120.0f) * haze.farAmount;
    CHECK(Near3(StyleHaze(base, 120.0f, haze), LeanToHue(base, haze.farTint, byDistance), 1.0e-6f));
    // the weight: all of it at the horizon and below, none from 0.55 up, falling in between and never out of 0 .. 1
    CHECK(SkyHorizonWeight(-1.0f) == 1.0f && SkyHorizonWeight(0.0f) == 1.0f && SkyHorizonWeight(0.08f) == 1.0f);
    CHECK(SkyHorizonWeight(0.55f) == 0.0f && SkyHorizonWeight(1.0f) == 0.0f);
    bool weightFalls = true;
    float lastWeight = 2.0f;
    for (int i = -20; i <= 100; ++i)
    {
        const float w = SkyHorizonWeight(0.01f * static_cast<float>(i));
        weightFalls = weightFalls && w <= lastWeight + 1.0e-6f && w >= 0.0f && w <= 1.0f;
        lastWeight = w;
    }
    CHECK(weightFalls && SkyHorizonWeight(0.3f) > 0.0f && SkyHorizonWeight(0.3f) < 1.0f);
    // the horizon of the sky is the haze of the far land (200 m and more): there is no band between them
    CHECK(Near3(StyleSky(base, 0.0f, haze), StyleHaze(base, 300.0f, haze), 1.0e-6f));
    CHECK(Near3(StyleSky(base, -0.5f, haze), StyleHaze(base, 300.0f, haze), 1.0e-6f)); // and below it
    CHECK(Near3(StyleSky(base, 0.9f, haze), base, 0.0f));                              // overhead: as it was
    // toward the horizon the sky leans more and more to blue, and keeps its brightness all the way
    float skyBlue = base.z / base.x;
    bool skyLeans = true;
    bool skyBright = true;
    for (float altitude = 0.60f; altitude >= -0.01f; altitude -= 0.06f)
    {
        const float3 s = StyleSky(base, altitude, haze);
        skyLeans = skyLeans && s.z / s.x >= skyBlue - 1.0e-6f;
        skyBright = skyBright && Near(dot(s, grey), dot(base, grey), 1.0e-5f);
        skyBlue = s.z / s.x;
    }
    CHECK(skyLeans && skyBright && skyBlue > 1.4f * (base.z / base.x));
    // the plain view (a farAmount of 0) and a neutral style: the sky is as it was
    CHECK(Near3(StyleSky(base, 0.0f, Neutral()), base, 0.0f));
    // the sky in the water (6.10, S3c). The formula that the water had, written out: the plain view must still be it
    const float3 skyUpLight(0.30f, 0.27f, 0.40f);
    StyleParams plainWater = haze;
    plainWater.farAmount = 0.0f;
    bool waterAsBefore = true;
    for (int i = -20; i <= 100; ++i)
    {
        const float altitude = 0.01f * static_cast<float>(i);
        const float3 before = lerp(base, skyUpLight * 1.3f + base * 0.4f, saturate(altitude * 1.5f));
        waterAsBefore = waterAsBefore && Near3(StyleWaterSky(base, skyUpLight, altitude, Neutral()), before, 1.0e-6f) &&
                        Near3(StyleWaterSky(base, skyUpLight, altitude, plainWater), before, 1.0e-6f);
    }
    CHECK(waterAsBefore);
    // at the horizon and below the water reflects the horizon of the sky, whatever is above it
    CHECK(Near3(StyleWaterSky(base, skyUpLight, 0.0f, haze), StyleSky(base, 0.0f, haze), 1.0e-6f));
    CHECK(Near3(StyleWaterSky(base, skyUpLight, -0.4f, haze), StyleSky(base, -0.4f, haze), 1.0e-6f));
    // and it is bluer than before there, with the brightness that it had
    const float3 waterHorizon = StyleWaterSky(base, skyUpLight, 0.0f, haze);
    CHECK(waterHorizon.z / waterHorizon.x > 1.4f * (base.z / base.x) &&
          Near(dot(waterHorizon, grey), dot(base, grey), 1.0e-5f));
    // higher up it is the sky light as it was (its horizon part is the lean of that height) and always finite
    bool waterFinite = true;
    for (int i = -20; i <= 100; ++i)
    {
        const float3 w = StyleWaterSky(base, skyUpLight, 0.01f * static_cast<float>(i), haze);
        waterFinite =
            waterFinite && std::isfinite(w.x) && std::isfinite(w.y) && std::isfinite(w.z) && w.x >= 0.0f && w.z >= 0.0f;
    }
    CHECK(waterFinite);
    CHECK(Near3(StyleWaterSky(base, skyUpLight, 0.9f, haze), skyUpLight * 1.3f + base * 0.4f,
                1.0e-6f)); // overhead: as it was
    StyleParams plainSky = haze;
    plainSky.farAmount = 0.0f;
    CHECK(Near3(StyleSky(base, 0.0f, plainSky), base, 0.0f));
}

// ---- 4. the grade

void TestGrade()
{
    const StyleParams neutral = Neutral();
    const float3 samples[] = {float3(0.0f, 0.0f, 0.0f), float3(0.02f, 0.03f, 0.05f), float3(0.18f, 0.18f, 0.18f),
                              float3(0.9f, 0.5f, 0.1f), float3(2.5f, 2.0f, 1.0f)};
    bool identity = true;
    for (const float3& c : samples)
    {
        const float3 g = StyleGrade(c, neutral, 0.9f, -0.7f);
        identity = identity && Near3(g, c, 1.0e-4f * (1.0f + c.x));
    }
    CHECK(identity);

    StyleParams contrast = Neutral();
    contrast.contrast = 1.25f;
    const float3 mid = StyleGrade(float3(0.18f, 0.18f, 0.18f), contrast, 0.0f, 0.0f);
    CHECK(Near3(mid, float3(0.18f, 0.18f, 0.18f), 1.0e-5f)); // the middle grey stays
    CHECK(StyleGrade(float3(0.05f, 0.05f, 0.05f), contrast, 0, 0).x < 0.05f &&
          StyleGrade(float3(0.5f, 0.5f, 0.5f), contrast, 0, 0).x > 0.5f);
    CHECK(StyleContrast(float3(0, 0, 0), 1.25f).x == 0.0f &&
          StyleContrast(float3(-1.0f, 0.5f, 0.2f), 1.25f).x == 0.0f); // no negative light

    StyleParams vig = Neutral();
    vig.vignette = 0.3f;
    const float3 grey(0.4f, 0.4f, 0.4f);
    CHECK(Near3(StyleGrade(grey, vig, 0.0f, 0.0f), grey, 1.0e-6f)); // none at the centre
    const float3 corner = StyleGrade(grey, vig, 1.2f, 1.2f); // the corner of the screen and beyond: the full dark
    CHECK(Near(corner.x, 0.4f * 0.7f, 1.0e-4f));
    CHECK(StyleGrade(grey, vig, 0.9f, 0.0f).x > StyleGrade(grey, vig, 0.9f, 0.9f).x); // darker toward the corner

    StyleParams sat = Neutral();
    sat.saturation = 0.0f;
    const float3 flat = StyleGrade(float3(0.8f, 0.4f, 0.1f), sat, 0, 0);
    CHECK(Near(flat.x, flat.y, 1.0e-5f) && Near(flat.y, flat.z, 1.0e-5f));
    sat.saturation = 1.6f;
    bool nonNegative = true;
    for (int i = 0; i < 200; ++i)
    {
        const float3 c(0.9f * static_cast<float>(i % 5) / 4.0f, 0.5f * static_cast<float>(i % 3) / 2.0f,
                       0.02f * static_cast<float>(i % 7));
        const float3 g = StyleGrade(c, sat, 0.2f, 0.2f);
        nonNegative = nonNegative && g.x >= 0.0f && g.y >= 0.0f && g.z >= 0.0f;
    }
    CHECK(nonNegative);

    // the tones: the darks lean toward `low`, the lights toward `high`
    StyleParams tones = Neutral();
    tones.low = float3(0.8f, 0.9f, 1.3f);
    tones.lowAmount = 1.0f;
    tones.high = float3(1.2f, 1.0f, 0.7f);
    tones.highAmount = 1.0f;
    const float3 dark = StyleGrade(float3(0.03f, 0.03f, 0.03f), tones, 0, 0);
    const float3 bright = StyleGrade(float3(0.9f, 0.9f, 0.9f), tones, 0, 0);
    CHECK(dark.z > dark.x && bright.x > bright.z);
    const float3 middle = StyleGrade(float3(0.70f, 0.70f, 0.70f), tones, 0, 0);
    CHECK(Near(middle.x / middle.z, (1.0f + 0.5f * 0.2f) / (1.0f - 0.5f * 0.3f),
               0.001f)); // at 0.7 half the lights, none of the darks
    const float3 between = StyleGrade(float3(0.30f, 0.30f, 0.30f), tones, 0, 0);
    CHECK(Near(between.x, between.z, 1.0e-6f)); // at 0.30 the darks have ended and the lights not begun

    CHECK(Near(ShaftPhase(-1.0f), 0.04f, 1.0e-6f) && Near(ShaftPhase(0.0f), 0.04f, 1.0e-6f) &&
          Near(ShaftPhase(1.0f), 1.0f, 1.0e-6f));
    CHECK(ShaftPhase(0.9f) > 5.0f * ShaftPhase(0.3f)); // the shafts are a thing of the view toward the light
    CHECK(ShaftEdge(0.0f) == 0.0f && ShaftEdge(1.0f) == 0.0f &&
          ShaftEdge(0.5f) == 1.0f); // a shaft is seen at the edge of a shadow
    CHECK(Near(ShaftEdge(0.2f), ShaftEdge(0.8f), 1.0e-6f) && ShaftEdge(0.25f) > ShaftEdge(0.1f) &&
          ShaftEdge(-3.0f) == 0.0f && ShaftEdge(7.0f) == 0.0f);
    bool rising = true;
    for (int i = 0; i < 100; ++i)
    {
        rising = rising && ShaftPhase(0.01f * static_cast<float>(i + 1)) >= ShaftPhase(0.01f * static_cast<float>(i));
    }
    CHECK(rising);

    // the full style of A on a mid-tone: every number finite and the picture not blown out or black
    const StyleParams full = Full();
    const float3 shaded = StyleGrade(float3(0.4f, 0.3f, 0.2f), full, 0.3f, 0.2f);
    CHECK(std::isfinite(shaded.x) && shaded.x > 0.05f && shaded.x < 2.0f && shaded.z > 0.0f);
}

// ---- 5. the settings

// The last pass (render/Grade.h, shaders/post.hlsl): it carries the same numbers that the grade of each colour used to read
// from cbuffer Frame, for A and for B, and the plain view gives the plain grade.
void TestLastPass()
{
    dl::LightingSettings s;
    s.exposure = 1.3f;
    s.knee = 0.7f;
    const dl::GradeConstants g = dl::MakeGrade(s, false);
    bool same = true;
    for (int layer = 0; layer < 2; ++layer)
    {
        const dl::StyleConstants style = dl::MakeStyle(s, layer, false);
        const float(*m)[4] = &g.moment[layer * 4];
        same = same && m[0][0] == 1.3f && m[0][1] == 0.7f && m[0][2] == style.misc[2] && m[0][3] == style.grade2[2];
        same = same && m[1][0] == style.grade2[3] && m[1][1] == style.more[1];
        for (int i = 0; i < 4; ++i)
        {
            same = same && m[2][i] == style.low[i] && m[3][i] == style.high[i];
        }
    }
    CHECK(same);
    CHECK(g.moment[0][2] != g.moment[4][2] || g.moment[2][0] != g.moment[6][0]); // A and B are graded apart
    CHECK(g.screen[0] > 0.0f && g.screen[0] < 1.0f / 255.0f);                     // the dither is under a step

    // the plain view (key L): no style, so the grade is the exposure and the shoulder alone
    const dl::GradeConstants plain = dl::MakeGrade(s, true);
    bool flat = true;
    for (int layer = 0; layer < 2; ++layer)
    {
        const float(*m)[4] = &plain.moment[layer * 4];
        flat = flat && m[0][2] == 1.0f && m[0][3] == 1.0f && m[1][0] == 0.0f && m[1][1] == 0.0f && m[2][3] == 0.0f &&
               m[3][3] == 0.0f;
    }
    CHECK(flat);

    // a value out of range is pulled in, as for the frame
    dl::LightingSettings wild;
    wild.exposure = 50.0f;
    wild.knee = -1.0f;
    const dl::GradeConstants w = dl::MakeGrade(wild, false);
    CHECK(w.moment[0][0] == 4.0f && w.moment[4][1] == 0.3f);
}

// The numbers of the bloom (render/BloomSettings.h): read from [bloom], pulled into range, off in the plain view, and a strength
// that does not change with the radius (the levels added up are divided by their weights).
void TestBloom()
{
    dl::Config c;
    c.ParseString("[bloom]\nstrength = 0.6\nthreshold_a = 0.9\nthreshold_b = 0.2\nknee = 0.4\nradius = 0.8\n"
                  "tint = 0.3\n");
    const dl::BloomSettings s = dl::ReadBloomSettings(c);
    CHECK(s.strength == 0.6f && s.thresholdA == 0.9f && s.thresholdB == 0.2f && s.knee == 0.4f && s.radius == 0.8f &&
          s.tint == 0.3f);

    dl::BloomSettings wild;
    wild.strength = 9.0f;
    wild.thresholdA = -1.0f;
    wild.radius = std::numeric_limits<float>::quiet_NaN();
    const dl::BloomSettings fixed = dl::Sanitize(wild);
    CHECK(fixed.strength == 2.0f && fixed.thresholdA == 0.0f && fixed.radius == dl::BloomSettings{}.radius);

    const float sun[3] = {1.0f, 0.6f, 0.4f};
    const float moon[3] = {0.5f, 0.6f, 0.9f};
    const dl::BloomConstants k = dl::MakeBloom(s, false, 1.2f, sun, moon);
    CHECK(k.shape[0] == 0.9f && k.shape[1] == 0.2f && k.shape[2] == 0.8f && k.shape[3] == 1.2f && k.add[1] == 0.3f &&
          k.add[2] == 0.4f);
    const float sum = 1.0f + 0.8f + 0.64f + 0.512f + 0.4096f; // five levels, each added with the weight of the radius
    CHECK(Near(k.add[0] * sum, 0.6f, 1.0e-5f));
    // the hues keep the colour's ratios and a luminance of 1
    CHECK(Near(0.2126f * k.hueA[0] + 0.7152f * k.hueA[1] + 0.0722f * k.hueA[2], 1.0f, 1.0e-5f) &&
          Near(k.hueA[0] / k.hueA[1], 1.0f / 0.6f, 1.0e-4f));
    CHECK(Near(0.2126f * k.hueB[0] + 0.7152f * k.hueB[1] + 0.0722f * k.hueB[2], 1.0f, 1.0e-5f));
    // the plain view (key L): no bloom
    CHECK(dl::MakeBloom(s, true, 1.2f, sun, moon).add[0] == 0.0f);
    // a radius of 0: only the half level, at full strength
    dl::BloomSettings tight = s;
    tight.radius = 0.0f;
    CHECK(Near(dl::MakeBloom(tight, false, 1.0f, sun, moon).add[0], 0.6f, 1.0e-6f));
}

void TestSettings()
{
    const dl::LightingSettings d;
    CHECK(d.style == 1.0f && d.shafts && d.shaftSteps >= 4 && d.shaftSteps <= 32 && d.toon > 0.0f && d.cool > 0.0f);
    CHECK(d.toon == 1.0f && d.toonEdge == 1.5f); // 6.10: hard steps, an edge of a pixel and a half
    CHECK(d.farFog == 1.0f && d.haze == 0.85f);  // S3: the far fog of the look in full, the haze leaning far
    // S3c: the dusk of A: lamps lit and a darker shade (ambient_a is held at 0.8 or more by TestLook)
    CHECK(d.lampsA == 0.75f && d.ambientA == 0.85f && d.ambientA >= 0.8f && d.lampsA < d.lampsB);
    CHECK(d.highlight == 1.0f); // the pull of a very bright light to grey is used as the look has it

    dl::LightingSettings bad;
    bad.style = 5.0f;
    bad.toon = -1.0f;
    bad.rim = std::nanf("");
    bad.cloudsA = 9.0f;
    bad.shaftSteps = 1000;
    bad.saturation = -3.0f;
    bad.contrast = 99.0f;
    bad.vignette = 99.0f;
    bad.wash = 4.0f;
    bad.toonEdge = 99.0f;
    bad.farFog = 9.0f;
    const dl::LightingSettings fixed = dl::Sanitize(bad);
    CHECK(fixed.style == 1.0f && fixed.toon == 0.0f && fixed.rim == d.rim && fixed.cloudsA == 0.9f &&
          fixed.shaftSteps == 32);
    CHECK(fixed.saturation == 0.0f && fixed.contrast == 2.0f && fixed.vignette == 2.0f && fixed.wash == 1.0f);
    CHECK(fixed.toonEdge == 6.0f && fixed.farFog == 4.0f);
    bad.toonEdge = 0.0f;
    CHECK(dl::Sanitize(bad).toonEdge == 0.25f); // never 0: the shader reads 0 as 'not set'
    bad.toonEdge = std::nanf("");
    CHECK(dl::Sanitize(bad).toonEdge == d.toonEdge);
    bad.shaftSteps = -4;
    CHECK(dl::Sanitize(bad).shaftSteps == 4);

    dl::Config c;
    c.ParseString("[lighting]\nstyle = 0.5\ntoon = 0.2\nshafts = false\nshaft_steps = 8\nclouds_b = 0.1\nlamp_rings = "
                  "0\nwash = 0.3\n"
                  "haze = 0.9\ncontrast = 1.5\nrim = abc\ntoon_edge = 2.5\nfar_fog = 0.4\n");
    const dl::LightingSettings r = dl::ReadLightingSettings(c);
    CHECK(r.style == 0.5f && r.toon == 0.2f && !r.shafts && r.shaftSteps == 8 && r.cloudsB == 0.1f &&
          r.lampRings == 0.0f);
    CHECK(r.wash == 0.3f && r.haze == 0.9f && r.contrast == 1.5f && r.rim == d.rim && r.cloudsA == d.cloudsA);
    CHECK(r.toonEdge == 2.5f && r.farFog == 0.4f);
    dl::Config empty;
    const dl::LightingSettings none = dl::ReadLightingSettings(empty);
    CHECK(none.style == d.style && none.toon == d.toon && none.shafts == d.shafts && none.shaftsA == d.shaftsA);

    // MakeStyle
    const dl::StyleConstants plain = dl::MakeStyle(d, 0, true);
    CHECK(plain.grade2[0] == 0.0f && plain.grade2[1] == 0.0f && plain.grade2[2] == 1.0f && plain.grade2[3] == 0.0f);
    CHECK(plain.cool[3] == 0.0f && plain.low[3] == 0.0f && plain.high[3] == 0.0f && plain.light[0] == 0.0f &&
          plain.light[1] == 0.0f);
    CHECK(plain.light[2] == 0.0f && plain.hazeTint[3] == 0.0f && plain.misc[0] == 0.0f && plain.misc[1] == 0.0f &&
          plain.misc[2] == 1.0f);
    CHECK(plain.misc[3] == 0.0f && plain.more[0] == 0.0f && plain.more[1] == 0.0f);
    // a character in the plain view: its texture as it is, no sky fill, the town's edges and shadow
    CHECK(plain.character[0] == 1.0f && plain.character[1] == 0.0f && plain.character[2] == 0.0f);
    dl::LightingSettings off;
    off.style = 0.0f;
    const dl::StyleConstants master0 = dl::MakeStyle(off, 1, false);
    CHECK(master0.grade2[2] == 1.0f && master0.misc[2] == 1.0f && master0.light[2] == 0.0f && master0.cool[3] == 0.0f);
    CHECK(master0.misc[3] == 0.0f && master0.more[0] == 0.0f && master0.more[1] == 0.0f);
    const dl::StyleConstants a = dl::MakeStyle(d, 0, false);
    const dl::StyleConstants b = dl::MakeStyle(d, 1, false);
    CHECK(a.grade2[0] == d.toon && a.grade2[1] == d.rim && a.grade2[2] > 1.0f && a.grade2[3] > 0.0f &&
          a.misc[2] > 1.0f);
    CHECK(a.light[0] == d.cloudsA && b.light[0] == d.cloudsB && a.light[2] == d.shaftsA && b.light[2] == d.shaftsB);
    CHECK(b.misc[1] > a.misc[1] && b.grade2[3] > a.grade2[3]); // B is damper and darker in the corners
    CHECK(a.light[3] == static_cast<float>(d.shaftSteps));
    // the distance of A is paler, that of B is as it was
    CHECK(Near(a.more[0], 0.5f * d.farFog, 1.0e-6f) && b.more[0] == 0.0f);
    // a very bright light is pulled to grey by 0.7 in A and 0.3 in B
    CHECK(Near(a.more[1], 0.7f * d.highlight, 1.0e-6f) && Near(b.more[1], 0.3f * d.highlight, 1.0e-6f));
    dl::LightingSettings noShadows;
    noShadows.shadows = false;
    CHECK(dl::MakeStyle(noShadows, 0, false).light[2] == 0.0f); // no shadow map, no shafts
    dl::LightingSettings noShafts;
    noShafts.shafts = false;
    CHECK(dl::MakeStyle(noShafts, 1, false).light[2] == 0.0f && dl::MakeStyle(noShafts, 1, false).light[0] > 0.0f);
    dl::LightingSettings half;
    half.style = 0.5f;
    const dl::StyleConstants h = dl::MakeStyle(half, 0, false);
    // the edge is in pixels: the master does not scale it
    CHECK(a.misc[3] == d.toonEdge && b.misc[3] == d.toonEdge && h.misc[3] == d.toonEdge);
    CHECK(Near(h.more[0], 0.5f * a.more[0], 1.0e-6f)); // the master scales the far fog
    CHECK(Near(h.more[1], 0.5f * a.more[1], 1.0e-6f)); // and the pull of a very bright light
    dl::LightingSettings strongFog;
    strongFog.farFog = 4.0f;
    CHECK(dl::MakeStyle(strongFog, 0, false).more[0] == 1.0f); // 0.5 * 4 is 2: never more than all of the light
    dl::LightingSettings strongPull;
    strongPull.highlight = 2.0f;
    CHECK(dl::MakeStyle(strongPull, 0, false).more[1] == 1.0f); // 0.7 * 2 is 1.4: never more than all of the grey
    CHECK(Near(h.grade2[0], 0.5f * d.toon, 1.0e-6f) && Near(h.misc[2], 1.0f + 0.5f * (a.misc[2] - 1.0f), 1.0e-6f));
    dl::LightingSettings nonsense;
    nonsense.style = std::nanf("");
    nonsense.shaftSteps = 0;
    const dl::StyleConstants s = dl::MakeStyle(nonsense, 0, false);
    CHECK(std::isfinite(s.grade2[0]) && s.light[3] >= 4.0f && s.light[3] <= 32.0f);

    // the grade moves no hue (6.10, "From the root" step 2): the colour of a moment is its palette, the light and the
    // materials chosen together (tools/map/island/palette.py), so the cool fill and the tones of the darks and the lights
    // are white. (Until 2026-12-11 they leaned the shade blue and the lights gold over local colours that did not agree.)
    for (int layer = 0; layer < 2; ++layer)
    {
        const dl::StyleLook look = dl::StyleLookOf(layer);
        bool white = true;
        for (int i = 0; i < 3; ++i)
        {
            white = white && look.cool[i] == 1.0f && look.low[i] == 1.0f && look.high[i] == 1.0f;
        }
        CHECK(white);
        // a cool hue to lean to (only the hue counts)
        CHECK(look.hazeTint[2] > look.hazeTint[0] && look.hazeTint[0] > 0.0f);
        CHECK(look.farFog >= 0.0f && look.farFog <= 1.0f);
        CHECK(look.contrast >= 1.0f && look.contrast <= 1.4f && look.saturation >= 1.0f && look.saturation <= 1.4f);
        CHECK(look.vignette >= 0.0f && look.vignette <= 0.5f && look.dampScale > 0.0f);
    }
    CHECK(dl::StyleLookOf(7).saturation == dl::StyleLookOf(1).saturation); // a layer that is not 0 is B
}

// ---- 6. the look of docs/DESIGN.md 6.1 and 6.2
// What a flat, unshadowed face looks like on the screen: the path of PSMain for one pixel without the shadow map, the
// clouds, the lamps, the fog and the painted blotches. The light of the moment is the LIGHT of the town file
// (tools/map/dlt.py: the direction to the light, its colour, the shade) and the albedos are those of the old
// palette of the model (B aged by 0.65); KEEP IN SYNC with the light. The ground light under a face is taken
// as 0.55 of the shade (the game takes it from the theme): it only matters for the faces that look sideways.
// Returns the linear colour.
struct Moment
{
    float3 toLight;
    float3 lightColor;
    float3 shade;
};

float Linear(float s)
{
    return s <= 0.04045f ? s / 12.92f : std::pow((s + 0.055f) / 1.055f, 2.4f);
}

// a float for printf (which takes a double)
double Show(float v)
{
    return static_cast<double>(v);
}

float LStar(const float3& c)
{
    const float y = 0.2126f * c.x + 0.7152f * c.y + 0.0722f * c.z;
    const float f = y > 0.008856f ? std::cbrt(y) : 7.787f * y + 16.0f / 116.0f;
    return 116.0f * f - 16.0f;
}

// `sun`: what the shadow leaves of the sun (1 lit, 0.15 in a cast shadow, 0 for a face that no sun can reach)
float3 Seen(const dl::LightingSettings& set, int layer, const Moment& m, const float3& albedoSrgb, const float3& n,
            float sun)
{
    const StyleParams style = StyleOf(set, layer);
    const float3 albedo(Linear(albedoSrgb.x), Linear(albedoSrgb.y), Linear(albedoSrgb.z));
    const float sunScale = layer == 0 ? set.sunA : set.sunB;
    const float ambient = layer == 0 ? set.ambientA : set.ambientB;
    const float3 skyDown = m.shade * 0.55f;
    const float3 skyLight = lerp(skyDown, m.shade, n.y * 0.5f + 0.5f) * ambient;
    const float3 l = normalize(m.toLight);
    const float3 none(0, 0, 0);
    const float3 c =
        StyleShade(albedo, n, l, n, skyLight, m.lightColor * sunScale, sun, 0.0f, 0.0f, none, none, 1.0f, style);
    return SoftShoulder(StyleGrade(c * set.exposure, style, 0.0f, 0.0f), set.knee);
}

// What a lit hillside looks like at `metres` in a moment: the fog of the model (density, colour of the horizon in
// sRGB), the far fog and the haze of the style, then the grade and the shoulder. The surface is given in linear light.
float3 SeenFar(const dl::LightingSettings& set, int layer, const float3& horizonSrgb, float density, float metres,
               const float3& surface)
{
    const StyleParams style = StyleOf(set, layer);
    const float3 horizon(Linear(horizonSrgb.x), Linear(horizonSrgb.y), Linear(horizonSrgb.z));
    const float3 haze = StyleHaze(horizon, metres, style);
    const float fog = StyleFog(1.0f - std::exp(-metres * density), metres, style);
    return SoftShoulder(StyleGrade(lerp(surface, haze, fog) * set.exposure, style, 0.0f, 0.0f), set.knee);
}

// how far a colour is from grey: (largest - smallest) / largest of the three
float Chroma(const float3& c)
{
    const float hi = std::max(c.x, std::max(c.y, c.z));
    const float lo = std::min(c.x, std::min(c.y, c.z));
    return hi > 0.0f ? (hi - lo) / hi : 0.0f;
}

// the config the game runs with: config/default.ini, read the way the game reads it
bool ShippedConfig(dl::Config& out)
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

// The height of the sun of A over the horizon, as tools/map/dlt.py has it (A_SUN_ELEVATION, degrees). The
// copy of the sun in TestLook says KEEP IN SYNC with the town file; this is what keeps it so, and a test that cannot
// find the line fails and does not pass in silence.
// The town file the game loads (data/town.dlt, python tools/dlmap.py build): its lights and its materials are the palette of
// each moment (tools/map/island/palette.py, docs/DESIGN.md 6.10), so the look is tested with what the game draws, not a copy.
const dl::town::TownData* ShippedTown()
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

float3 Srgb3(const float c[3])
{
    return float3(c[0], c[1], c[2]);
}

float3 Linear3(const float c[3])
{
    return float3(Linear(c[0]), Linear(c[1]), Linear(c[2]));
}

// The colour (sRGB) of the material `name` of the town in `layer`; magenta when there is none (the checks then fail).
float3 TownColour(const dl::town::TownData& t, const char* name, int layer)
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

bool ModelSunElevation(float& degrees)
{
    std::ifstream file("tools/map/dlt.py", std::ios::binary);
    std::string line;
    while (std::getline(file, line))
    {
        if (line.rfind("A_SUN_ELEVATION", 0) != 0)
        {
            continue;
        }
        const size_t eq = line.find('=');
        if (eq == std::string::npos)
        {
            return false;
        }
        char* end = nullptr;
        const float v = std::strtof(line.c_str() + eq + 1, &end);
        if (end == line.c_str() + eq + 1)
        {
            return false;
        }
        degrees = v;
        return true;
    }
    return false;
}

bool ShippedSettings(dl::LightingSettings& out)
{
    dl::Config c;
    if (!ShippedConfig(c))
    {
        return false;
    }
    out = dl::ReadLightingSettings(c);
    return true;
}

void TestLook()
{
    dl::LightingSettings set;
    const bool read = ShippedSettings(set);
    CHECK(read); // run from the root of the repository (tests/run_tests.ps1 and tools/run_tests.py do)
    if (!read)
    {
        std::printf("config/default.ini was not found: run this test from the root of the repository\n");
        return;
    }
    CHECK(set.toon == 1.0f && set.style == 1.0f && set.toonEdge >= 0.25f && set.toonEdge <= 3.0f); // hard steps are on
    const dl::town::TownData* town = ShippedTown();
    CHECK(town != nullptr);
    if (town == nullptr)
    {
        return;
    }
    // the light of each moment as the game makes it (app/Gpu.cpp ApplyTownThemes: the file's sRGB to linear)
    const dl::town::Light& la = town->lights[0];
    const dl::town::Light& lb = town->lights[1];
    const Moment a{Srgb3(la.toLight), Linear3(la.color), Linear3(la.shade)};
    const Moment b{Srgb3(lb.toLight), Linear3(lb.color), Linear3(lb.shade)};
    // the sun of A in the file is the sun of the model: 14 degrees over the horizon (6.10, S3b)
    float modelElevation = 0.0f;
    const bool haveModel = ModelSunElevation(modelElevation);
    CHECK(haveModel);
    if (haveModel)
    {
        const float copy = std::asin(a.toLight.y / length(a.toLight)) * 180.0f / 3.14159265f;
        std::printf("  sun of A: the model %.1f degrees, the town file %.1f\n", Show(modelElevation),
                    Show(copy));
        CHECK(Near(copy, modelElevation, 0.1f));
    }
    const float3 up(0, 1, 0);
    // materials of the palette (tools/map/town/materials.py THING_COLOURS, fitted to each moment): a limestone block and a
    // terracotta pot in A; the rubble of the present and the same terracotta in B
    const float3 stone = TownColour(*town, "block", 0);
    const float3 roofA = TownColour(*town, "pot", 0);
    const float3 paving = TownColour(*town, "rubble", 1);
    const float3 roofB = TownColour(*town, "pot", 1);
    // the wall that faces the sun, and a wall that the sun does not reach
    const float3 toSun = normalize(a.toLight);
    const float3 sunWall = normalize(float3(toSun.x, 0.0f, toSun.z));
    const float3 darkWall = normalize(float3(-toSun.z, 0.0f, toSun.x)); // at a right angle to the sun
    // ---- A: three tones, and the shadow is cooler than the light
    const float3 wallLit = Seen(set, 0, a, stone, sunWall, 1.0f);
    const float3 groundLit = Seen(set, 0, a, stone, up, 1.0f); // a low sun: the middle tone
    const float3 wallShade = Seen(set, 0, a, stone, darkWall, 0.0f);
    const float3 roofShade = Seen(set, 0, a, roofA, darkWall, 0.0f);
    std::printf("  look A: sunny wall L* %.1f, ground L* %.1f, shadow wall L* %.1f, roof in shadow L* %.1f\n",
                Show(LStar(wallLit)), Show(LStar(groundLit)), Show(LStar(wallShade)), Show(LStar(roofShade)));
    std::printf("  look A: blue over red: lit %.2f, shadow %.2f\n", Show(wallLit.z / wallLit.x),
                Show(wallShade.z / wallShade.x));
    // three values, in that order
    CHECK(LStar(wallLit) > LStar(groundLit) + 5.0f && LStar(groundLit) > LStar(wallShade) + 15.0f);
    // the palette of A (6.10, key frame of 2026-12-11): the sunny wall pink-magenta (red over blue over green, as
    // #EB88B4), the shadow violet (blue over red, as #794CA1) and not a blue night (under 2.0)
    CHECK(wallLit.x > wallLit.z && wallLit.z > wallLit.y);
    CHECK(wallShade.z / wallShade.x > 1.30f && wallShade.z / wallShade.x < 2.0f);
    // the values of the picture the author accepted (2026-12-11; the light read from the town file and made linear as
    // the game does: before, this test took the file's sRGB numbers for linear light and its L* were not the game's)
    CHECK(LStar(wallLit) > 52.0f && LStar(wallLit) < 66.0f && LStar(groundLit) > 38.0f && LStar(groundLit) < 52.0f);
    // and the darks are not black: the deepest leans to blue-violet
    CHECK(LStar(wallShade) >= 15.0f && LStar(roofShade) >= 8.0f && roofShade.z > roofShade.x);
    // ---- B: the open ground is not pale, the route reads in the moon alone, the deepest dark is not below L* 12
    const float3 groundB = Seen(set, 1, b, paving, up, 1.0f);
    const float3 groundCast = Seen(set, 1, b, paving, up, 1.0f - set.shadowStrength); // in the shadow of a house
    const float3 roofCast = Seen(set, 1, b, roofB, up, 1.0f - set.shadowStrength);
    const float3 roofWall = Seen(set, 1, b, roofB, darkWall, 0.0f);
    std::printf("  look B: ground L* %.1f, ground in a shadow L* %.1f, roof in a shadow L* %.1f, roof wall in the dark "
                "L* %.1f\n",
                Show(LStar(groundB)), Show(LStar(groundCast)), Show(LStar(roofCast)), Show(LStar(roofWall)));
    // lit by the moon: a mid value of its own, not pale (the key frame's moonlit stone #506294 is L* 41), and blue
    CHECK(LStar(groundB) >= 28.0f && LStar(groundB) <= 45.0f && groundB.z > groundB.x);
    // a shadow still shows, and is a deep blue, not black (the key frame's darks #1B273A, L* 15)
    CHECK(LStar(groundCast) >= 15.0f && LStar(groundB) > LStar(groundCast) + 10.0f && groundCast.z > groundCast.x);
    // 6.10: the deepest dark of B
    CHECK(LStar(roofCast) >= 14.0f && LStar(roofWall) >= 11.0f);
    // ---- the distance of A: lavender and pale. The horizon and the fog of the town file over a lit hillside; what is
    // seen at 250 m is bluer and paler than the same hillside near
    const float3 hill(0.55f, 0.38f, 0.22f);
    const float3 horizonA = Srgb3(la.horizon);
    const float3 hillNear = SeenFar(set, 0, horizonA, la.fog, 0.0f, hill);
    const float3 hillMiddle = SeenFar(set, 0, horizonA, la.fog, 130.0f, hill);
    const float3 hillFar = SeenFar(set, 0, horizonA, la.fog, 250.0f, hill);
    std::printf("  far A: hillside near blue/red %.2f chroma %.2f, at 130 m %.2f %.2f, at 250 m %.2f %.2f (L* %.0f)\n",
                Show(hillNear.z / hillNear.x), Show(Chroma(hillNear)), Show(hillMiddle.z / hillMiddle.x),
                Show(Chroma(hillMiddle)), Show(hillFar.z / hillFar.x), Show(Chroma(hillFar)), Show(LStar(hillFar)));
    CHECK(hillFar.z / hillFar.x > 1.8f * (hillNear.z / hillNear.x));   // bluer
    CHECK(Chroma(hillFar) < 0.6f * Chroma(hillNear));                  // paler
    CHECK(hillMiddle.z / hillMiddle.x > hillNear.z / hillNear.x);      // the middle distance has begun
    CHECK(hillMiddle.z / hillMiddle.x < hillFar.z / hillFar.x);        // and goes on
    CHECK(LStar(hillFar) > LStar(hillNear) && LStar(hillFar) < 95.0f); // lighter, not white
    // ---- the horizon of the sky of A is the colour of the far hills: the sky at the horizon (the horizon colour of
    // the model, leant and graded as the picture is) against the far land at 3 km, where the fog has taken all but
    // a thousandth of it
    const StyleParams styleA = StyleOf(set, 0);
    const float3 horizonLin(Linear(horizonA.x), Linear(horizonA.y), Linear(horizonA.z));
    const float3 skyHorizon =
        SoftShoulder(StyleGrade(StyleSky(horizonLin, 0.0f, styleA) * set.exposure, styleA, 0.0f, 0.0f), set.knee);
    const float3 oldSky = SoftShoulder(StyleGrade(horizonLin * set.exposure, styleA, 0.0f, 0.0f), set.knee);
    const float3 hillsLimit = SeenFar(set, 0, horizonA, la.fog, 3000.0f, hill);
    std::printf("  sky A at the horizon blue/red %.2f (it was %.2f), the far land at 3 km %.2f\n",
                Show(skyHorizon.z / skyHorizon.x), Show(oldSky.z / oldSky.x), Show(hillsLimit.z / hillsLimit.x));
    CHECK(Near3(skyHorizon, hillsLimit, 0.01f));                       // no band between the sky and the hills
    CHECK(skyHorizon.z / skyHorizon.x > 1.5f * (oldSky.z / oldSky.x)); // and it is not the old orange
    // not darker than it was and not blown out. (The lean keeps the brightness before the grade; after it the horizon
    // is brighter, L* 80 to 87, because an orange with a red channel far over the knee lost light to the shoulder and a
    // lavender, whose light is spread over the three, does not.)
    CHECK(LStar(skyHorizon) > LStar(oldSky) - 1.5f && LStar(skyHorizon) < 95.0f);
    // the sea near the quay reflects that horizon: the same colour as the sky there (the water is graded as the picture
    // is)
    const float3 skyUpA(0.36f * 0.5f + 0.1f, 0.27f * 0.5f + 0.1f,
                        0.52f * 0.5f + 0.1f); // the sky light of A: any plausible one
    const float3 seaHorizon = SoftShoulder(
        StyleGrade(StyleWaterSky(horizonLin, skyUpA, 0.0f, styleA) * set.exposure, styleA, 0.0f, 0.0f), set.knee);
    const float3 oldSea = SoftShoulder(
        StyleGrade(lerp(horizonLin, skyUpA * 1.3f + horizonLin * 0.4f, 0.0f) * set.exposure, styleA, 0.0f, 0.0f),
        set.knee);
    std::printf("  sea A at the horizon blue/red %.2f (it was %.2f), the sky %.2f\n", Show(seaHorizon.z / seaHorizon.x),
                Show(oldSea.z / oldSea.x), Show(skyHorizon.z / skyHorizon.x));
    CHECK(Near3(seaHorizon, skyHorizon, 1.0e-5f));                     // the sea meets the sky: no band
    CHECK(seaHorizon.z / seaHorizon.x > 1.5f * (oldSea.z / oldSea.x)); // and it is not the old orange
    // the same for B, which has its own horizon and a thicker fog
    const StyleParams styleB = StyleOf(set, 1);
    const float3 horizonB = Srgb3(lb.horizon);
    const float3 horizonBLin(Linear(horizonB.x), Linear(horizonB.y), Linear(horizonB.z));
    const float3 skyHorizonB =
        SoftShoulder(StyleGrade(StyleSky(horizonBLin, 0.0f, styleB) * set.exposure, styleB, 0.0f, 0.0f), set.knee);
    CHECK(Near3(skyHorizonB, SeenFar(set, 1, horizonB, lb.fog, 3000.0f, float3(0.3f, 0.3f, 0.3f)), 0.01f));
    const float3 seaHorizonB =
        SoftShoulder(StyleGrade(StyleWaterSky(horizonBLin, float3(0.2f, 0.22f, 0.3f), 0.0f, styleB) * set.exposure,
                                styleB, 0.0f, 0.0f),
                     set.knee);
    CHECK(Near3(seaHorizonB, skyHorizonB, 1.0e-5f)); // and in B
    // the distance of B has no far fog of its own
    CHECK(StyleFarFog(250.0f, StyleOf(set, 1)) == 0.0f && StyleFarFog(250.0f, StyleOf(set, 0)) > 0.2f);
}

// ---- 9. a very bright light (6.10, S3d)
// The soft shoulder keeps the hue of a light that it bends, so a lamp or the lantern on a pale ground, far over the
// knee, came out as one flat orange whatever its brightness: 246 to 253 of 255 for every input from 1.3 to 3.2, with no
// blue. StyleGrade now pulls a light that is far over the knee toward the grey of its own brightness (`highlight`),
// so that it keeps a grade: paler the brighter it is.
void TestHighlight()
{
    StyleParams look = Neutral();
    look.saturation = 1.12f;
    look.contrast = 1.14f;
    look.high = float3(1.06f, 1.0f, 0.90f);
    look.highAmount = 0.45f;
    StyleParams off = look;
    off.highlight = 0.0f;
    StyleParams on = look;
    on.highlight = 0.7f;
    // nothing for a light that is under 0.9 after the contrast (the contrast raises 0.6 to 0.7), and nothing when the
    // pull is 0 (the plain view)
    const float3 dim[] = {float3(0.1f, 0.05f, 0.02f), float3(0.5f, 0.3f, 0.1f), float3(0.6f, 0.35f, 0.1f)};
    bool dimSame = true;
    for (const float3& c : dim)
    {
        dimSame = dimSame && Near3(StyleGrade(c, on, 0.0f, 0.0f), StyleGrade(c, off, 0.0f, 0.0f), 1.0e-6f);
    }
    CHECK(dimSame);
    const float3 bright(2.0f, 1.2f, 0.4f);
    // a bright light is pulled toward grey: more blue over red; the brightness is kept (it is the grey of the light)
    const float3 plain = StyleGrade(bright, off, 0.0f, 0.0f);
    const float3 pulled = StyleGrade(bright, on, 0.0f, 0.0f);
    const float3 grey(0.2126f, 0.7152f, 0.0722f);
    CHECK(pulled.z / pulled.x > 1.5f * (plain.z / plain.x));
    CHECK(Near(dot(pulled, grey), dot(plain, grey), 1.0e-4f));
    // the amount is a mix: half the pull is half way
    StyleParams half = look;
    half.highlight = 0.35f;
    CHECK(Near3(StyleGrade(bright, half, 0.0f, 0.0f), lerp(plain, pulled, 0.5f), 1.0e-5f));
    // it grows with the brightness and never goes past the grey of the light
    bool growing = true;
    float lastShare = -1.0f;
    for (float k = 0.4f; k <= 3.0f; k += 0.2f)
    {
        const float3 c = bright * k;
        const float3 p = StyleGrade(c, on, 0.0f, 0.0f);
        const float3 q = StyleGrade(c, off, 0.0f, 0.0f);
        const float share =
            (p.z / dot(p, grey)) / std::max(q.z / dot(q, grey), 1.0e-6f); // how much of the blue it has more
        growing = growing && share >= lastShare - 1.0e-5f && p.x >= 0.0f && p.y >= 0.0f && p.z >= 0.0f;
        lastShare = share;
    }
    CHECK(growing);
    // the flat orange: lights of 1.3 and 3.2 on the paving of A that the shoulder made one colour now differ, with blue
    const float3 paving(0.55f, 0.43f, 0.28f); // A, in linear light
    const float3 amber(1.0f, 0.80f, 0.55f);
    auto pool = [&](const StyleParams& s, float intensity)
    {
        const float3 in =
            paving * (float3(0.12f, 0.10f, 0.16f) + float3(0.138f, 0.138f, 0.138f)) + paving * amber * intensity;
        return SoftShoulder(StyleGrade(in, s, 0.0f, 0.0f), 0.78f);
    };
    const float3 lo = pool(on, 1.3f);
    const float3 hi = pool(on, 3.2f);
    const float3 flatLo = pool(off, 1.3f);
    const float3 flatHi = pool(off, 3.2f);
    std::printf("  pool on the paving of A, lamp 1.3 and 3.2: now (%.2f %.2f %.2f) (%.2f %.2f %.2f), before (%.2f %.2f "
                "%.2f) (%.2f %.2f %.2f)\n",
                Show(lo.x), Show(lo.y), Show(lo.z), Show(hi.x), Show(hi.y), Show(hi.z), Show(flatLo.x), Show(flatLo.y),
                Show(flatLo.z), Show(flatHi.x), Show(flatHi.y), Show(flatHi.z));
    CHECK(Near(flatHi.y, flatLo.y, 0.12f) &&
          flatHi.z < flatLo.z + 0.12f);                // before: the light of 1.3 and of 3.2 are one colour
    CHECK(hi.y > lo.y + 0.12f && hi.z > lo.z + 0.25f); // now they are not: the hot centre is paler
    CHECK(hi.z / hi.x > 0.5f && lo.z / lo.x < 0.4f);   // pale amber in the middle, orange at the edge
    CHECK(hi.x <= 1.0f && hi.y <= 1.0f && hi.z <= 1.0f && lo.z > 0.0f); // and nothing is out of range
}

// ---- 10. the rain of B (docs/DESIGN.md 6.3) shaders/rain.hlsli run as C++: the drops that live in the world (their
// number, their place in a box that follows the camera, the fall, the thickness on the screen, the light of the lamps,
// the shelter of the moon), the rings, the dry circle, the wet look and the sky under cloud; src/render/RainSettings.h:
// the keys of [rain], the registers of the two passes and the numbers of the wet look; and the look of B in the rain
// against the numbers of 6.10.

void TestRainMaths()
{
    // the hashes of a cell
    double sum1 = 0.0;
    double sum2 = 0.0;
    int low = 0;
    int close = 0;
    bool range = true;
    bool repeats = true;
    const int cells = 200;
    for (int i = 0; i < cells; ++i)
    {
        for (int j = 0; j < cells; ++j)
        {
            const float a = static_cast<float>(i);
            const float b = static_cast<float>(j);
            const float h1 = RainHash(a, b);
            const float h2 = RainHash2(a, b);
            range = range && h1 >= 0.0f && h1 < 1.0f && h2 >= 0.0f && h2 < 1.0f;
            repeats = repeats && h1 == RainHash(a, b) && h2 == RainHash2(a, b);
            sum1 += static_cast<double>(h1);
            sum2 += static_cast<double>(h2);
            low += h1 < 0.25f ? 1 : 0;
            close += std::fabs(h1 - h2) < 0.05f ? 1 : 0;
        }
    }
    const double total = static_cast<double>(cells) * cells;
    CHECK(range && repeats);
    CHECK(sum1 / total > 0.47 && sum1 / total < 0.53 && sum2 / total > 0.47 && sum2 / total < 0.53); // spread evenly
    CHECK(static_cast<double>(low) / total > 0.22 && static_cast<double>(low) / total < 0.28);
    CHECK(static_cast<double>(close) / total > 0.07 &&
          static_cast<double>(close) / total < 0.13); // the two do not follow each other
    CHECK(RainWrap(0.0f) == 0.0f && RainWrap(1023.0f) == 1023.0f && RainWrap(1024.0f) == 0.0f &&
          RainWrap(-1.0f) == 1023.0f);
    CHECK(Near(RainWrap(5000.0f), 904.0f, 1.0e-3f));

    // ---- the number of a drop: the numbers that it gets are flat, one channel does not follow another, and a box has
    // its own drops
    {
        const int count = 20000;
        bool inRange = true;
        double sum[7] = {};
        int bins[10] = {};
        for (int i = 0; i < count; ++i)
        {
            for (int channel = 0; channel < 7; ++channel)
            {
                const float h = RainIndexHash(static_cast<float>(i), static_cast<float>(channel));
                inRange = inRange && h >= 0.0f && h < 1.0f;
                sum[channel] += static_cast<double>(h);
                if (channel == 0)
                {
                    ++bins[std::min(9, static_cast<int>(h * 10.0f))];
                }
            }
        }
        bool means = true;
        for (int channel = 0; channel < 7; ++channel)
        {
            means = means && std::fabs(sum[channel] / count - 0.5) < 0.01;
        }
        bool flat = true;
        for (int b = 0; b < 10; ++b)
        {
            flat = flat && static_cast<double>(bins[b]) > 0.9 * count / 10.0 &&
                   static_cast<double>(bins[b]) < 1.1 * count / 10.0;
        }
        CHECK(inRange && means && flat);
        double cross = 0.0;
        double varianceA = 0.0;
        double varianceB = 0.0;
        int same = 0;
        for (int i = 0; i < count; ++i)
        {
            const double x = static_cast<double>(RainIndexHash(static_cast<float>(i), 0.0f)) - 0.5;
            const double y = static_cast<double>(RainIndexHash(static_cast<float>(i), 1.0f)) - 0.5;
            cross += x * y;
            varianceA += x * x;
            varianceB += y * y;
            same += (i < 500 &&
                     RainIndexHash(static_cast<float>(i), 0.0f) == RainIndexHash(static_cast<float>(i + 4096), 0.0f))
                        ? 1
                        : 0;
        }
        CHECK(std::fabs(cross / std::sqrt(varianceA * varianceB)) < 0.03); // two channels are two numbers
        CHECK(same < 3); // the near box and the middle box are not the same drops
    }

    // ---- one axis of a drop: in the box, fixed in the world while the camera moves, periodic, and falling with its
    // speed
    {
        const float size = 10.0f;
        const auto nearEdge = [&](float rel) { return std::fabs(std::fabs(rel) - 0.5f * size) < 0.02f; };
        bool inBox = true;
        bool fixedInWorld = true;
        bool periodic = true;
        bool falls = true;
        int quarter[4] = {};
        for (int i = 0; i < 2000; ++i)
        {
            const float base = 37.3f * static_cast<float>(i % 211) + 0.173f * static_cast<float>(i);
            const float eye = -50.0f + 0.61f * static_cast<float>(i % 173);
            const float rel = RainAxis(base, eye, size);
            inBox = inBox && rel >= -0.5f * size - 1.0e-3f && rel < 0.5f * size + 1.0e-3f;
            ++quarter[std::min(3, std::max(0, static_cast<int>((rel / size + 0.5f) * 4.0f)))];
            if (nearEdge(rel))
            {
                continue;
            }
            // the camera moves 0.3 m: the drop, fixed in the world, is 0.3 m the other way (or has come in on the other
            // side)
            float expected = rel - 0.3f;
            expected += expected < -0.5f * size ? size : 0.0f;
            if (!nearEdge(expected))
            {
                fixedInWorld = fixedInWorld && Near(RainAxis(base, eye + 0.3f, size), expected, 3.0e-3f);
            }
            periodic = periodic && Near(RainAxis(base, eye + size, size), rel, 3.0e-3f);
            // the fall carries it 9 m a second: 0.2 m in 0.0222 s (down is the way that rel falls)
            float down = rel - 0.2f;
            down += down < -0.5f * size ? size : 0.0f;
            if (!nearEdge(down))
            {
                falls = falls && Near(RainAxis(base + (-0.2f), eye, size), down, 3.0e-3f);
            }
        }
        CHECK(inBox && fixedInWorld && periodic && falls);
        CHECK(quarter[0] > 425 && quarter[1] > 425 && quarter[2] > 425 && quarter[3] > 425); // spread over the box
    }

    // ---- a box of drops as the vertex shader makes it (KEEP IN SYNC with VSMain of shaders/rain_drops.hlsl)
    {
        const float fall[3] = {0.28f, -0.94f, 0.19f};
        const float halfXZ = 5.0f;
        const float halfY = 4.5f;
        const float speed = 9.0f;
        const auto dropAt = [&](float number, float time, const float eye[3], float out[3])
        {
            const float jitter = 0.85f + 0.30f * RainIndexHash(number, 3.0f);
            out[0] = RainAxis(RainIndexHash(number, 0.0f) * 2.0f * halfXZ + fall[0] * speed * jitter * time, eye[0],
                              2.0f * halfXZ);
            out[1] = RainAxis(RainIndexHash(number, 1.0f) * 2.0f * halfY + fall[1] * speed * jitter * time, eye[1],
                              2.0f * halfY);
            out[2] = RainAxis(RainIndexHash(number, 2.0f) * 2.0f * halfXZ + fall[2] * speed * jitter * time, eye[2],
                              2.0f * halfXZ);
        };
        const float eye[3] = {12.0f, 1.8f, -30.0f};
        int octant[8] = {};
        int inSphere = 0;
        double mean[3] = {};
        int moved = 0;
        int tested = 0;
        const int drops = 1500;
        for (int i = 0; i < drops; ++i)
        {
            float p[3];
            dropAt(static_cast<float>(i), 3.1f, eye, p);
            ++octant[(p[0] > 0.0f ? 1 : 0) + (p[1] > 0.0f ? 2 : 0) + (p[2] > 0.0f ? 4 : 0)];
            inSphere += (p[0] * p[0] + p[1] * p[1] + p[2] * p[2] < 9.0f) ? 1 : 0;
            for (int a = 0; a < 3; ++a)
            {
                mean[a] += static_cast<double>(p[a]) / drops;
            }
            // 0.05 s later the drop has moved along the fall by its speed, unless it has wrapped
            float q[3];
            dropAt(static_cast<float>(i), 3.15f, eye, q);
            const float jitter = 0.85f + 0.30f * RainIndexHash(static_cast<float>(i), 3.0f);
            const float step[3] = {fall[0] * speed * jitter * 0.05f, fall[1] * speed * jitter * 0.05f,
                                   fall[2] * speed * jitter * 0.05f};
            if (std::fabs(p[1] + step[1]) < halfY - 0.1f && std::fabs(p[0] + step[0]) < halfXZ - 0.1f &&
                std::fabs(p[2] + step[2]) < halfXZ - 0.1f)
            {
                ++tested;
                moved += (Near(q[0], p[0] + step[0], 3.0e-3f) && Near(q[1], p[1] + step[1], 3.0e-3f) &&
                          Near(q[2], p[2] + step[2], 3.0e-3f))
                             ? 1
                             : 0;
            }
        }
        bool octantsEven = true;
        for (int o = 0; o < 8; ++o)
        {
            octantsEven = octantsEven && octant[o] > 0.75 * drops / 8.0 && octant[o] < 1.25 * drops / 8.0;
        }
        std::printf(
            "  rain: %d of %d drops of the near box within 3 m of the camera (a sphere of 113 m3 in a box of 900 m3)\n",
            inSphere, drops);
        CHECK(octantsEven);
        CHECK(std::fabs(mean[0]) < 0.3 && std::fabs(mean[1]) < 0.3 && std::fabs(mean[2]) < 0.3);
        CHECK(inSphere > 140 &&
              inSphere < 240); // 1500 * 113 / 900 = 188: the same number of drops in every cubic metre
        CHECK(tested > 1200 && moved == tested); // they fall, all of them, at their own speed
    }

    // ---- the size of a streak on the screen
    {
        const float height = 900.0f;
        const float tanUp = 0.7f;
        CHECK(Near(RainPixelsPerMetre(5.0f, height, tanUp), 128.5714f, 1.0e-3f));
        CHECK(Near(RainPixelsPerMetre(10.0f, height, tanUp), 0.5f * RainPixelsPerMetre(5.0f, height, tanUp), 1.0e-4f));
        CHECK(Near(RainPixelsPerMetre(5.0f, 2.0f * height, tanUp), 2.0f * RainPixelsPerMetre(5.0f, height, tanUp),
                   1.0e-3f));
        CHECK(RainPixelsPerMetre(0.0f, height, tanUp) > 1000.0f &&
              std::isfinite(RainPixelsPerMetre(0.0f, height, tanUp))); // never a division by 0
        bool widthsRight = true;
        bool coverageRight = true;
        float lastCoverage = 2.0f;
        float lastPixels = 1.0e9f;
        for (float d = 0.5f; d <= 80.0f; d += 0.5f)
        {
            const float ppm = RainPixelsPerMetre(d, height, tanUp);
            const float pixels = RainStreakPixels(0.016f, ppm, 2.2f);
            const float coverage = RainStreakCoverage(0.016f, ppm);
            widthsRight = widthsRight && pixels >= 1.0f && pixels <= 2.2f && pixels <= lastPixels + 1.0e-6f;
            coverageRight = coverageRight && coverage > 0.0f && coverage <= 1.0f && coverage <= lastCoverage + 1.0e-6f;
            lastPixels = pixels;
            lastCoverage = coverage;
        }
        CHECK(widthsRight && coverageRight); // the farther, the thinner (to a pixel) and then the fainter
        CHECK(RainStreakCoverage(0.016f, RainPixelsPerMetre(3.0f, height, tanUp)) == 1.0f); // near: full
        CHECK(RainStreakCoverage(0.016f, RainPixelsPerMetre(30.0f, height, tanUp)) < 0.5f); // far: under half
        CHECK(RainStreakCoverage(0.016f, RainPixelsPerMetre(30.0f, height, tanUp)) > 0.2f);
        CHECK(RainStreakPixels(0.016f, RainPixelsPerMetre(30.0f, height, tanUp), 2.2f) == 1.0f); // and one pixel wide
        CHECK(RainStreakPixels(0.016f, RainPixelsPerMetre(1.0f, height, tanUp), 2.2f) ==
              2.2f); // at arm's length: a soft blur, not a bar
    }

    // ---- what makes a drop less: the lens, the sea, the edge of its box
    {
        CHECK(RainNearFade(0.0f) == 0.0f && RainNearFade(0.35f) == 0.0f && RainNearFade(1.4f) == 1.0f &&
              RainNearFade(30.0f) == 1.0f);
        bool nearRising = true;
        float lastNear = -1.0f;
        for (float d = 0.0f; d <= 2.0f; d += 0.01f)
        {
            nearRising = nearRising && RainNearFade(d) >= lastNear;
            lastNear = RainNearFade(d);
        }
        CHECK(nearRising);
        CHECK(RainSeaFade(10.0f, -6.0f) == 1.0f && RainSeaFade(-6.0f + 0.1f, -6.0f) == 1.0f &&
              RainSeaFade(-6.0f - 0.15f, -6.0f) == 0.0f && RainSeaFade(-20.0f, -6.0f) == 0.0f);
        CHECK(Near(RainSeaFade(-6.04f, -6.0f), RainSeaFade(3.96f, 4.0f),
                   1.0e-5f)); // only the level counts, not where it is
        CHECK(Near(RainBoxFade(0.0f, 0.0f, 0.0f, 10.0f, 9.0f, 10.0f), 1.0f, 0.0f));
        CHECK(RainBoxFade(5.0f, 0.0f, 0.0f, 10.0f, 9.0f, 10.0f) == 0.0f &&
              RainBoxFade(0.0f, -4.5f, 0.0f, 10.0f, 9.0f, 10.0f) == 0.0f &&
              RainBoxFade(0.0f, 0.0f, -5.0f, 10.0f, 9.0f, 10.0f) == 0.0f);
        CHECK(RainBoxFade(3.0f, 0.0f, 0.0f, 10.0f, 9.0f, 10.0f) == 1.0f); // the middle 60% is whole
        bool boxFalls = true;
        float lastBox = 2.0f;
        for (float r = 0.0f; r <= 5.0f; r += 0.05f)
        {
            const float f = RainBoxFade(r, 0.0f, 0.0f, 10.0f, 9.0f, 10.0f);
            boxFalls = boxFalls && f <= lastBox && f >= 0.0f &&
                       Near(f, RainBoxFade(-r, 0.0f, 0.0f, 10.0f, 9.0f, 10.0f), 1.0e-6f);
            lastBox = f;
        }
        CHECK(boxFalls);
        CHECK(
            Near(RainBoxFade(4.0f, 3.0f, 0.0f, 10.0f, 9.0f, 10.0f),
                 RainBoxFade(4.0f, 0.0f, 0.0f, 10.0f, 9.0f, 10.0f) * RainBoxFade(0.0f, 3.0f, 0.0f, 10.0f, 9.0f, 10.0f),
                 1.0e-6f));
        // the strength of a drop: nothing if any factor is nothing, never over 1, never less when a factor is more
        CHECK(RainDropAlpha(0.5f, 1.0f, 1.0f, 1.0f, 1.0f, 1.0f) == 0.5f &&
              RainDropAlpha(0.0f, 1.0f, 1.0f, 1.0f, 1.0f, 1.0f) == 0.0f);
        CHECK(RainDropAlpha(0.5f, 0.0f, 1.0f, 1.0f, 1.0f, 1.0f) == 0.0f &&
              RainDropAlpha(0.5f, 1.0f, 0.0f, 1.0f, 1.0f, 1.0f) == 0.0f &&
              RainDropAlpha(0.5f, 1.0f, 1.0f, 0.0f, 1.0f, 1.0f) == 0.0f &&
              RainDropAlpha(0.5f, 1.0f, 1.0f, 1.0f, 0.0f, 1.0f) == 0.0f &&
              RainDropAlpha(0.5f, 1.0f, 1.0f, 1.0f, 1.0f, 0.0f) == 0.0f);
        CHECK(RainDropAlpha(5.0f, 1.0f, 1.0f, 1.0f, 1.0f, 1.0f) == 1.0f &&
              Near(RainDropAlpha(0.8f, 0.5f, 0.5f, 1.0f, 1.0f, 1.0f), 0.2f, 1.0e-6f));
    }

    // ---- the light of a lamp on a drop: a few metres round the lamp, one hue, never a bonfire
    {
        const float reach = 4.5f;
        CHECK(Near(RainLampLight(0.0f, 13.0f, reach), 1.0f, 1.0e-6f));
        // a sphere of `reach` metres: nothing at its edge or beyond, though the lamp itself reaches 13 m
        CHECK(RainLampLight(reach * reach, 13.0f, reach) == 0.0f && RainLampLight(400.0f, 13.0f, reach) == 0.0f);
        CHECK(RainLampLight(25.0f, 13.0f, reach) == 0.0f && RainLampLight(25.0f, 13.0f, 14.0f) > 0.2f);
        CHECK(RainLampLight(9.0f, 3.0f, 14.0f) == 0.0f &&
              RainLampLight(4.0f, 3.0f, 14.0f) > 0.0f); // never wider than the lamp
        bool lightFalls = true;
        float lastLight = 2.0f;
        for (float d = 0.0f; d <= reach; d += 0.02f)
        {
            const float l = RainLampLight(d * d, 13.0f, reach);
            lightFalls = lightFalls && l <= lastLight && l >= 0.0f && l <= 1.0f;
            lastLight = l;
        }
        CHECK(lightFalls);
        CHECK(RainLampLight(1.0f, 13.0f, reach) > 0.5f && RainLampLight(9.0f, 13.0f, reach) > 0.2f); // warm within 3 m
        CHECK(RainLampLight(16.0f, 13.0f, 6.0f) > RainLampLight(16.0f, 13.0f, reach)); // a longer reach lights farther
        CHECK(std::isfinite(RainLampLight(1.0f, 13.0f, 0.0f)) &&
              RainLampLight(1.0f, 13.0f, 0.0f) == 0.0f); // a reach of 0: none
        // the hue is the colour of the lamp, whatever its strength; a lamp of no light has none
        const float3 street(18.0f, 12.6f, 6.3f);
        const float3 weak(4.0f, 2.8f, 1.4f);
        CHECK(Near3(RainLampHue(street), RainLampHue(weak), 1.0e-5f) && Near(RainLampHue(street).x, 1.0f, 1.0e-6f));
        CHECK(Near3(RainLampHue(float3(0.0f, 0.0f, 0.0f)), float3(0.0f, 0.0f, 0.0f), 0.0f));
        // the share of the lamps in the colour of a drop: none with no light, 0.6 at the middle of one lamp, more with
        // more, never 1
        CHECK(RainLampShare(0.0f) == 0.0f && RainLampShare(-2.0f) == 0.0f && Near(RainLampShare(1.0f), 0.6f, 1.0e-6f));
        bool shareRises = true;
        float lastShare = -1.0f;
        for (int n = 0; n <= 80; ++n)
        {
            const float share = RainLampShare(0.25f * static_cast<float>(n));
            shareRises = shareRises && share < 1.0f && (n == 0 || share > lastShare);
            lastShare = share;
        }
        CHECK(shareRises);
        // the hue of the lamps is the mean of their hues weighted by their lights, and none without light
        const float3 hue = RainLampHue(street);
        CHECK(Near3(RainLampMix(float3(0.0f, 0.0f, 0.0f), 0.0f), float3(0.0f, 0.0f, 0.0f), 0.0f));
        CHECK(Near3(RainLampMix(hue * 0.7f, 0.7f), hue, 1.0e-5f));
        CHECK(Near3(RainLampMix(float3(0.5f, 0.0f, 0.5f), 1.0f), float3(0.5f, 0.0f, 0.5f), 1.0e-6f));
        // the drop: turned toward the warm hue by the share (not added to), and left alone where no lamp is
        const float3 rainColour(0.57f, 0.67f, 0.88f);
        const auto lit = [&](float lightSum)
        { return lerp(rainColour, RainLampMix(hue * lightSum, lightSum), saturate(RainLampShare(lightSum) * 1.0f)); };
        CHECK(Near3(lit(0.0f), rainColour, 1.0e-6f));
        CHECK(lit(1.0f).x / lit(1.0f).z > 1.4f * (rainColour.x / rainColour.z)); // near a lamp: warm
        CHECK(lit(1.0f).x <= 1.0f && lit(1.0f).y <= 1.0f && lit(1.0f).z <= 1.0f &&
              lit(3.0f).x <= 1.0f); // never past the lamp
        CHECK(lit(2.0f).x / lit(2.0f).z > lit(1.0f).x / lit(1.0f).z &&
              lit(1.0f).x / lit(1.0f).z > lit(0.3f).x / lit(0.3f).z); // more, warmer
        // the pictures of the play-test: a drop 20 m from the lantern and the lamps is not lit at all, one 2 m from the
        // lantern is
        CHECK(RainLampLight(400.0f, 13.0f, reach) == 0.0f && RainLampLight(4.0f, 13.0f, reach) > 0.3f);
    }

    // ---- far rain goes into the fog: fainter, and the colour of the fog
    {
        CHECK(RainDistanceFade(0.0f, 0.025f) == 1.0f && RainDistanceFade(50.0f, 0.0f) == 1.0f &&
              RainDistanceFade(-3.0f, 0.025f) == 1.0f);
        // near, it is e^(-rate d)
        CHECK(Near(RainDistanceFade(4.0f, 0.025f), std::exp(-0.1f), 1.0e-3f) &&
              Near(RainDistanceFade(10.0f, 0.025f), std::exp(-0.25f), 2.0e-3f));
        bool fadeFalls = true;
        float lastFade = 2.0f;
        for (float d = 0.0f; d <= 200.0f; d += 0.5f)
        {
            const float f = RainDistanceFade(d, 0.025f);
            fadeFalls = fadeFalls && f <= lastFade && f > 0.0f && f <= 1.0f;
            lastFade = f;
        }
        CHECK(fadeFalls);
        CHECK(RainDistanceFade(40.0f, 0.025f) < 0.45f &&
              RainDistanceFade(40.0f, 0.025f) > 0.2f); // the far box is a veil
        CHECK(RainDistanceFade(5.0f, 0.025f) > 0.85f &&
              RainDistanceFade(200.0f, 0.025f) < 0.05f);                         // the near box is whole
        CHECK(RainDistanceFade(20.0f, 0.05f) < RainDistanceFade(20.0f, 0.025f)); // a larger rate: sooner
        const float3 rainColour(0.6f, 0.7f, 0.9f);
        const float3 fogColour(0.17f, 0.20f, 0.27f);
        CHECK(Near3(RainFogMix(rainColour, fogColour, 1.0f), rainColour, 0.0f) &&
              Near3(RainFogMix(rainColour, fogColour, 0.0f), fogColour, 0.0f));
        CHECK(Near3(RainFogMix(rainColour, fogColour, 0.5f), (rainColour + fogColour) * 0.5f, 1.0e-6f));
        CHECK(Near3(RainFogMix(rainColour, fogColour, 5.0f), rainColour, 0.0f) &&
              Near3(RainFogMix(rainColour, fogColour, -1.0f), fogColour, 0.0f));
        // 100 m away a drop is within a tenth of the colour of the fog
        const float3 farDrop = RainFogMix(rainColour, fogColour, RainDistanceFade(100.0f, 0.025f));
        CHECK(Near(farDrop.x, fogColour.x, 0.06f) && Near(farDrop.y, fogColour.y, 0.06f) &&
              Near(farDrop.z, fogColour.z, 0.08f));
    }

    // ---- thinning: which drops are kept when the camera is high
    {
        bool whole = true;
        bool none = true;
        bool rises = true;
        bool soft = true;
        bool bounded = true;
        for (int i = 0; i <= 200; ++i)
        {
            const float h = 0.004999f * static_cast<float>(i); // 0 to 0.9998: every number of a drop
            whole = whole && RainKeep(1.0f, h) == 1.0f && RainKeep(1.5f, h) == 1.0f;
            none = none && RainKeep(0.0f, h) == 0.0f && RainKeep(-0.5f, h) == 0.0f;
            float last = -1.0f;
            for (int k = 0; k <= 200; ++k)
            {
                const float s = 0.005f * static_cast<float>(k);
                const float keep = RainKeep(s, h);
                rises = rises && keep >= last - 1.0e-6f;
                bounded = bounded && keep >= 0.0f && keep <= 1.0f && std::isfinite(keep);
                if (k > 0 && s >= 0.05f && s <= 0.95f)
                {
                    soft = soft &&
                           std::fabs(keep - last) <= 0.15f; // a step of half a percent of the share never pops a drop
                }
                last = keep;
            }
        }
        CHECK(whole && none && rises && bounded && soft);
        // of a flat crowd of drops, the share is kept: the numbers of 20,000 drops (channel 6, as the vertex shader
        // takes them)
        bool shareIsShare = true;
        for (float share : {0.05f, 0.12f, 0.3f, 0.5f, 0.8f, 0.95f})
        {
            double sum = 0.0;
            for (int i = 0; i < 20000; ++i)
            {
                sum += static_cast<double>(RainKeep(share, RainIndexHash(static_cast<float>(i), 6.0f)));
            }
            shareIsShare = shareIsShare && std::fabs(sum / 20000.0 - static_cast<double>(share)) < 0.012;
        }
        CHECK(shareIsShare);
        // the drops that are kept at a share are kept at any larger share too (the same ones every time)
        bool nested = true;
        for (int i = 0; i < 3000; ++i)
        {
            const float h = RainIndexHash(static_cast<float>(i), 6.0f);
            nested = nested && RainKeep(0.3f, h) <= RainKeep(0.5f, h) + 1.0e-6f &&
                     RainKeep(0.5f, h) <= RainKeep(0.8f, h) + 1.0e-6f;
        }
        CHECK(nested);
        // the number of a drop that thins it is not the one that places it
        double cross = 0.0;
        double varianceA = 0.0;
        double varianceB = 0.0;
        for (int i = 0; i < 20000; ++i)
        {
            const double x = static_cast<double>(RainIndexHash(static_cast<float>(i), 6.0f)) - 0.5;
            const double y = static_cast<double>(RainIndexHash(static_cast<float>(i), 1.0f)) -
                             0.5; // the height of a drop in its box
            cross += x * y;
            varianceA += x * x;
            varianceB += y * y;
        }
        CHECK(std::fabs(cross / std::sqrt(varianceA * varianceB)) < 0.03); // it does not thin the high drops first
    }

    // ---- the shape of a streak and of a ring
    {
        CHECK(RainStreakShape(0.0f, 0.9f) > 0.85f && RainStreakShape(1.0f, 0.9f) == 0.0f &&
              RainStreakShape(-1.0f, 0.9f) == 0.0f);
        CHECK(Near(RainStreakShape(0.4f, 0.6f), RainStreakShape(-0.4f, 0.6f), 1.0e-6f)); // the same both sides
        CHECK(RainStreakShape(0.0f, 0.0f) > 0.1f && RainStreakShape(0.0f, 0.0f) < 0.2f); // faint at the tail
        CHECK(RainStreakShape(0.0f, 1.0f) == 0.0f);                                      // ending softly at the head
        bool shapeBounded = true;
        bool tailToHead = true;
        for (float along = 0.0f; along <= 0.88f; along += 0.01f)
        {
            tailToHead = tailToHead && RainStreakShape(0.0f, along + 0.01f) >= RainStreakShape(0.0f, along) - 1.0e-6f;
        }
        for (float across = -1.2f; across <= 1.2f; across += 0.05f)
        {
            for (float along = -0.1f; along <= 1.1f; along += 0.05f)
            {
                const float s = RainStreakShape(across, std::min(1.0f, std::max(0.0f, along)));
                shapeBounded = shapeBounded && s >= 0.0f && s <= 1.0f;
            }
        }
        CHECK(shapeBounded && tailToHead);
        CHECK(RainRingProfile(0.5f, 0.5f, 0.05f) == 1.0f && RainRingProfile(0.45f, 0.5f, 0.05f) == 0.0f &&
              RainRingProfile(0.55f, 0.5f, 0.05f) == 0.0f);
        CHECK(Near(RainRingProfile(0.48f, 0.5f, 0.05f), RainRingProfile(0.52f, 0.5f, 0.05f), 1.0e-5f) &&
              RainRingProfile(0.0f, 0.5f, 0.05f) == 0.0f);
        // the shelter: the moon reaches a point, the rain does; the moon does not, the rain does not
        CHECK(RainShelter(1.0f, 1.0f) == 1.0f && RainShelter(0.0f, 1.0f) == 0.0f &&
              Near(RainShelter(0.25f, 1.0f), 0.25f, 1.0e-6f));
        CHECK(RainShelter(0.0f, 0.0f) == 1.0f &&
              Near(RainShelter(0.0f, 0.5f), 0.5f, 1.0e-6f));                        // a strength of 0 is no shelter
        CHECK(RainShelter(-1.0f, 1.0f) == 0.0f && RainShelter(3.0f, 1.0f) == 1.0f); // out of range is pulled in
    }

    // ---- the dry circle of the lantern
    CHECK(RainDry(5.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f) == 1.0f); // a radius of 0 is no circle
    CHECK(RainDry(0.0f, 1.0f, 0.0f, 0.0f, 1.0f, 0.0f, 3.5f, 1.2f) == 0.0f &&
          RainDry(20.0f, 1.0f, 0.0f, 0.0f, 1.0f, 0.0f, 3.5f, 1.2f) == 1.0f);
    bool dryRising = true;
    float lastDry = -1.0f;
    for (float d = 0.0f; d <= 6.0f; d += 0.05f)
    {
        const float v = RainDry(d, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 3.5f, 1.2f);
        dryRising = dryRising && v >= lastDry;
        lastDry = v;
    }
    CHECK(dryRising && RainDry(3.4f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f, 3.5f, 1.2f) == 0.0f &&
          Near(RainDry(0.0f, 0.0f, 3.5f + 0.6f, 0.0f, 0.0f, 0.0f, 3.5f, 1.2f), 0.5f,
               1.0e-3f)); // the edge is soft and a sphere

    // ---- the rings on the ground
    bool noRing = true;
    bool ringBounded = true;
    for (int i = 0; i < 40; ++i)
    {
        for (int j = 0; j < 40; ++j)
        {
            const float x = 0.31f * static_cast<float>(i);
            const float z = 0.29f * static_cast<float>(j);
            noRing = noRing && RainRing(x, z, 1.7f, 0.0f, 1.2f, 0.32f, 0.02f, 1.4f) == 0.0f;
            const float c = RainRing(x, z, 1.7f, 1.0f, 1.2f, 0.32f, 0.02f, 1.4f);
            ringBounded = ringBounded && c >= 0.0f && c <= 1.0f;
        }
    }
    CHECK(noRing && ringBounded);
    // a ring is a ring. An isolated cell (its hash is the lowest of its nine, and the density lets only it through; the
    // cell is looked up as the shader does: KEEP IN SYNC with RainRing): at the radius that its age gives it has the
    // strength 1 - age, all round the circle, and nowhere else (not at the middle, not outside it)
    int tested = 0;
    bool onCircle = true;
    bool offCircle = true;
    for (int gxi = 4; gxi < 70 && tested < 24; ++gxi)
    {
        for (int gzi = 4; gzi < 70 && tested < 24; ++gzi)
        {
            const float gx = static_cast<float>(gxi);
            const float gz = static_cast<float>(gzi);
            const float h0 = RainHash(gx, gz);
            bool lowest = true;
            for (int dj = -1; dj <= 1; ++dj)
            {
                for (int di = -1; di <= 1; ++di)
                {
                    lowest = lowest && ((di == 0 && dj == 0) ||
                                        RainHash(gx + static_cast<float>(di), gz + static_cast<float>(dj)) > h0);
                }
            }
            const float time = 0.3f + 0.17f * static_cast<float>(tested);
            const float centreX = (gx + RainHash2(gx, gz)) * 1.2f;
            const float centreZ = (gz + RainHash2(gz + 7.0f, gx)) * 1.2f;
            const float phase = frac(time * 1.4f + RainHash(gz + 3.0f, gx + 5.0f));
            const float radius = phase * 0.32f;
            if (!lowest || radius < 0.14f)
            {
                continue;
            }
            const float only = h0 + 1.0e-6f; // the density: this cell and no other of the nine
            for (int k = 0; k < 8; ++k)
            {
                const float angle = 0.7853982f * static_cast<float>(k);
                const float ca = std::cos(angle);
                const float sa = std::sin(angle);
                const float onRing =
                    RainRing(centreX + radius * ca, centreZ + radius * sa, time, only, 1.2f, 0.32f, 0.02f, 1.4f);
                onCircle = onCircle && Near(onRing, 1.0f - phase, 2.0e-3f);
                const float outside = RainRing(centreX + (radius + 0.08f) * ca, centreZ + (radius + 0.08f) * sa, time,
                                               only, 1.2f, 0.32f, 0.02f, 1.4f);
                const float inside = RainRing(centreX + (radius - 0.08f) * ca, centreZ + (radius - 0.08f) * sa, time,
                                              only, 1.2f, 0.32f, 0.02f, 1.4f);
                offCircle = offCircle && outside == 0.0f && inside == 0.0f;
            }
            offCircle = offCircle && RainRing(centreX, centreZ, time, only, 1.2f, 0.32f, 0.02f, 1.4f) == 0.0f;
            ++tested;
        }
    }
    CHECK(tested >= 20 && onCircle && offCircle);
    // the share of the ground that rings cover is small, and it does not change with the time (rings are born and die
    // all the while)
    float lowest = 1.0e9f;
    float highest = 0.0f;
    for (int step = 0; step < 6; ++step)
    {
        int covered = 0;
        int samples = 0;
        for (int i = 0; i < 300; ++i)
        {
            for (int j = 0; j < 300; ++j)
            {
                covered += RainRing(0.02f * static_cast<float>(i), 0.02f * static_cast<float>(j),
                                    0.29f * static_cast<float>(step), 1.0f, 1.2f, 0.32f, 0.02f, 1.4f) > 0.05f
                               ? 1
                               : 0;
                ++samples;
            }
        }
        const float share = static_cast<float>(covered) / static_cast<float>(samples);
        lowest = std::min(lowest, share);
        highest = std::max(highest, share);
    }
    std::printf("  rain: rings cover %.1f to %.1f%% of the ground (a density of 1)\n", Show(100.0f * lowest),
                Show(100.0f * highest));
    CHECK(lowest > 0.004f && highest < 0.08f && highest < 3.0f * lowest);
    bool periodic = true;
    for (int i = 0; i < 200; ++i)
    {
        const float x = 0.37f * static_cast<float>(i % 41);
        const float z = 0.53f * static_cast<float>(i % 29);
        periodic = periodic && Near(RainRing(x, z, 0.4f, 0.5f, 1.2f, 0.32f, 0.02f, 1.4f),
                                    RainRing(x, z, 0.4f + 1.0f / 1.4f, 0.5f, 1.2f, 0.32f, 0.02f, 1.4f), 1.0e-3f);
    }
    CHECK(periodic); // every ring lives 1 / rate seconds and begins again
    // and they move: a little later the pattern is another one
    int moved = 0;
    int either = 0;
    for (int i = 0; i < 300; ++i)
    {
        for (int j = 0; j < 300; ++j)
        {
            const float x = 0.02f * static_cast<float>(i);
            const float z = 0.02f * static_cast<float>(j);
            const bool now = RainRing(x, z, 1.0f, 1.0f, 1.2f, 0.32f, 0.02f, 1.4f) > 0.05f;
            const bool later = RainRing(x, z, 1.15f, 1.0f, 1.2f, 0.32f, 0.02f, 1.4f) > 0.05f;
            moved += now != later ? 1 : 0;
            either += (now || later) ? 1 : 0;
        }
    }
    CHECK(either > 0 && moved > either / 2);
    CHECK(RainGround(1.0f) == 1.0f && RainGround(0.0f) == 0.0f && RainGround(-1.0f) == 0.0f &&
          RainGround(0.8f) > 0.0f && RainGround(0.8f) < 1.0f);
    CHECK(RainRingReach(0.0f, 22.0f) == 1.0f && RainRingReach(0.55f * 22.0f, 22.0f) == 1.0f &&
          RainRingReach(22.0f, 22.0f) == 0.0f && RainRingReach(40.0f, 22.0f) == 0.0f &&
          RainRingReach(16.0f, 22.0f) > 0.0f && RainRingReach(16.0f, 22.0f) < 1.0f);
    CHECK(RainRingWidth(1.0f, 0.001f) == 0.018f &&
          RainRingWidth(30.0f, 0.001f) > RainRingWidth(10.0f, 0.001f)); // never thinner than a pixel
}

void TestRainWet()
{
    // ---- the wet look
    CHECK(RainWetness(1.0f, 1.0f) == 1.0f && Near(RainWetness(0.0f, 1.0f), 0.35f, 1.0e-6f) &&
          Near(RainWetness(-1.0f, 1.0f), 0.35f, 1.0e-6f));
    CHECK(RainWetness(1.0f, 0.0f) == 0.0f && RainWetness(0.5f, 0.5f) > RainWetness(0.0f, 0.5f) &&
          RainWetness(1.0f, 0.5f) == 0.5f);
    const float3 stone(0.40f, 0.30f, 0.20f);
    CHECK(Near3(RainDarken(stone, 0.0f), stone, 0.0f));
    const float3 wet = RainDarken(stone, 1.0f);
    CHECK(Near3(wet, stone * 0.82f, 1.0e-6f) &&
          Near(wet.x / wet.z, stone.x / stone.z, 1.0e-5f)); // darker, the same hue
    CHECK(RainDarken(stone, 0.5f).x < stone.x && RainDarken(stone, 0.5f).x > wet.x &&
          Near3(RainDarken(stone, 2.0f), wet, 0.0f));
    const float3 sky(0.30f, 0.27f, 0.40f);
    CHECK(Near3(RainReflect(sky, 0.0f), float3(0, 0, 0), 0.0f) && Near3(RainReflect(sky, 1.0f), sky * 0.05f, 1.0e-6f) &&
          RainReflect(sky, 0.5f).z < RainReflect(sky, 1.0f).z);
    CHECK(RainSheenStrength(0.0f, 0.0f) == 0.0f && RainSheenStrength(0.7f, 0.0f) == 0.7f &&
          Near(RainSheenStrength(0.0f, 1.0f), 0.45f, 1.0e-6f) &&
          RainSheenStrength(0.9f, 1.0f) == 0.9f); // a face that shone keeps its shine
    CHECK(RainSheenPower(8.0f, 0.0f) == 8.0f && Near(RainSheenPower(8.0f, 1.0f), 28.0f, 1.0e-4f) &&
          RainSheenPower(100.0f, 1.0f) == 100.0f);
    // ---- the sky under cloud
    CHECK(Near3(RainOvercast(sky, 0.0f), sky, 0.0f));
    const float3 night(0.10f, 0.14f, 0.30f);
    const float3 flat = RainOvercast(night, 1.0f);
    const float3 grey(0.2126f, 0.7152f, 0.0722f);
    CHECK(Chroma(flat) < Chroma(night) && dot(flat, grey) > 0.9f * dot(night, grey) &&
          dot(flat, grey) <= dot(night, grey) + 1.0e-6f); // greyer, a little darker
    CHECK(Near3(RainOvercast(night, 5.0f), flat, 0.0f) && RainOvercast(night, 0.5f).z < night.z &&
          RainOvercast(night, 0.5f).z > flat.z);
    CHECK(RainMoonCore(0.0f) == 1.0f && RainMoonCore(1.0f) == 0.0f && RainMoonGlow(0.0f) == 1.0f &&
          Near(RainMoonGlow(1.0f), 1.6f, 1.0e-6f));
    CHECK(RainMoonCore(0.6f) < RainMoonCore(0.3f) &&
          RainMoonGlow(0.6f) > RainMoonGlow(0.3f)); // a soft glow in place of the disc

    // ---- the look of B in the rain, against the numbers of 6.10 (the same flat face as TestLook: the light of the
    // model, the palette)
    dl::LightingSettings set;
    const bool read = ShippedSettings(set);
    CHECK(read);
    if (!read)
    {
        return;
    }
    dl::RainSettings rain;
    const dl::RainSettings shippedRain = [&]
    {
        dl::Config c;
        return ShippedConfig(c) ? dl::ReadRainSettings(c) : dl::RainSettings{};
    }();
    const dl::RainWet w = dl::MakeWet(shippedRain, 1, false);
    const StyleParams style = StyleOf(set, 1);
    const dl::town::TownData* town = ShippedTown();
    CHECK(town != nullptr);
    if (town == nullptr)
    {
        return;
    }
    const dl::town::Light& lb = town->lights[1]; // the moon of B as the game makes it (app/Gpu.cpp)
    const float3 toLight = normalize(Srgb3(lb.toLight));
    const float3 lightColor = Linear3(lb.color) * set.sunB;
    const float3 shade = Linear3(lb.shade);
    const float3 none(0, 0, 0);
    // B with `wetValue` (0: dry): the albedo darkened, the sky reflected, as shaders/models.hlsl PSMain does
    const auto seenB = [&](const float3& albedoSrgb, const float3& n, float sun, float wetValue)
    {
        const float3 albedo0(Linear(albedoSrgb.x), Linear(albedoSrgb.y), Linear(albedoSrgb.z));
        const float wetness = RainWetness(n.y, wetValue);
        const float3 skyDown = shade * 0.55f;
        const float3 skyLight = lerp(skyDown, shade, n.y * 0.5f + 0.5f) * set.ambientB;
        const float3 c = StyleShade(RainDarken(albedo0, wetness), n, toLight, n, skyLight, lightColor, sun, 0.0f, 0.0f,
                                    none, none, 1.0f, style) +
                         RainReflect(skyLight, wetness);
        return SoftShoulder(StyleGrade(c * set.exposure, style, 0.0f, 0.0f), set.knee);
    };
    const float3 paving = TownColour(*town, "rubble", 1); // the materials of TestLook
    const float3 roofB = TownColour(*town, "pot", 1);
    const float3 up(0, 1, 0);
    const float3 side(0, 0, 1);
    const float groundDry = LStar(seenB(paving, up, 1.0f, 0.0f));
    const float groundWet = LStar(seenB(paving, up, 1.0f, w.wet));
    const float castWet = LStar(seenB(paving, up, 1.0f - set.shadowStrength, w.wet));
    const float roofCastWet = LStar(seenB(roofB, up, 1.0f - set.shadowStrength, w.wet));
    const float roofWallWet = LStar(seenB(roofB, side, 0.0f, w.wet));
    std::printf("  rain B: ground L* %.1f (dry %.1f), ground in a shadow %.1f, roof in a shadow %.1f, roof wall in the "
                "dark %.1f\n",
                Show(groundWet), Show(groundDry), Show(castWet), Show(roofCastWet), Show(roofWallWet));
    CHECK(w.wet > 0.9f);
    CHECK(groundWet < groundDry && groundWet >= 28.0f &&
          groundWet <= 45.0f);                           // wet stone is darker, and still not pale or dark (TestLook)
    CHECK(castWet >= 15.0f);                             // a shadow with the rain on is a deep blue, not black
    CHECK(roofCastWet >= 14.0f && roofWallWet >= 11.0f); // and the deepest dark is not below L* 12
    // the horizon of B in the rain: the sky, the far land and the sea are one colour (they all lean to the same
    // overcast)
    const float3 horizonB = Srgb3(lb.horizon);
    const float3 horizonLin(Linear(horizonB.x), Linear(horizonB.y), Linear(horizonB.z));
    const auto graded = [&](const float3& c)
    { return SoftShoulder(StyleGrade(c * set.exposure, style, 0.0f, 0.0f), set.knee); };
    const float3 skyRain = graded(RainOvercast(StyleSky(horizonLin, 0.0f, style), w.overcast));
    const float3 farRain = graded(RainOvercast(StyleHaze(horizonLin, 3000.0f, style), w.overcast));
    const float3 seaRain =
        graded(RainOvercast(StyleWaterSky(horizonLin, float3(0.2f, 0.22f, 0.3f), 0.0f, style), w.overcast));
    CHECK(Near3(skyRain, farRain, 1.0e-5f) && Near3(skyRain, seaRain, 1.0e-5f));
    CHECK(Chroma(skyRain) < Chroma(graded(StyleSky(horizonLin, 0.0f, style)))); // and it is greyer than the clear sky
    // A has no rain: its numbers are the ones of TestLook
    const dl::RainWet wetA = dl::MakeWet(shippedRain, 0, false);
    CHECK(wetA.wet == 0.0f && wetA.overcast == 0.0f && wetA.fogScale == 1.0f);
    (void)rain;
}

// ---- 11. the sea, the halos and the water that runs downhill in the rain (docs/DESIGN.md 6.3, R3) shaders/rain.hlsli
// as C++: the glint of the moon and the white crests of the sea under cloud, the halos of the lamps in wet air, and the
// rills: where a slope carries water, which way it runs, and the pattern that runs.
void TestRainWater()
{
    // ---- the sea under cloud: no glint, and the white patches of the swell are damped far away; A (an overcast of 0)
    // is as it was
    CHECK(RainGlint(0.0f) == 1.0f && RainGlint(0.4f) == 0.0f && RainGlint(5.0f) == 0.0f && RainGlint(-1.0f) == 1.0f);
    bool glintFalls = true;
    float lastGlint = 2.0f;
    for (int i = 0; i <= 100; ++i)
    {
        const float g = RainGlint(0.01f * static_cast<float>(i));
        glintFalls = glintFalls && g <= lastGlint && g >= 0.0f && g <= 1.0f;
        lastGlint = g;
    }
    CHECK(glintFalls);
    // the rain of B: none at all. The first version kept 0.16 of it and a few hundred dashes of it were still on the
    // sea from the air
    CHECK(RainGlint(0.6f) == 0.0f && RainGlint(0.5f) == 0.0f && RainGlint(0.2f) > 0.0f && RainGlint(0.2f) < 1.0f);
    CHECK(RainSeaCrest(0.0f, 0.6f) == 1.0f && RainSeaCrest(12.0f, 0.6f) == 1.0f &&
          RainSeaCrest(900.0f, 0.0f) == 1.0f); // near, and in the clear
    CHECK(Near(RainSeaCrest(70.0f, 0.6f), 0.16f, 1.0e-5f) &&
          Near(RainSeaCrest(3000.0f, 0.6f), 0.16f, 1.0e-5f)); // far: 1 - 1.4 x 0.6
    CHECK(RainSeaCrest(3000.0f, 1.0f) == 0.0f &&
          RainSeaCrest(-5.0f, 0.6f) == 1.0f); // never negative; a distance under 0 is 0
    bool crestFalls = true;
    bool crestMoreWithCloud = true;
    float lastCrest = 2.0f;
    for (int i = 0; i <= 300; ++i)
    {
        const float metres = static_cast<float>(i);
        const float c = RainSeaCrest(metres, 0.6f);
        crestFalls = crestFalls && c <= lastCrest + 1.0e-6f && c >= 0.0f && c <= 1.0f;
        crestMoreWithCloud = crestMoreWithCloud && RainSeaCrest(metres, 0.3f) >= RainSeaCrest(metres, 0.6f) - 1.0e-6f;
        lastCrest = c;
    }
    CHECK(crestFalls && crestMoreWithCloud);
    // the picture: a crest on the sea seen from 80 m up. The white that it adds to the water is what the blobs of the
    // play-test were
    const float3 sea(0.10f, 0.13f, 0.19f);
    const float3 white(0.55f, 0.60f, 0.68f);
    const float3 greyOf(0.2126f, 0.7152f, 0.0722f);
    const auto crestAdds = [&](float metres, float overcast)
    { return dot(lerp(sea, white, saturate(RainSeaCrest(metres, overcast) * 0.7f)) - sea, greyOf); };
    CHECK(crestAdds(80.0f, 0.6f) < 0.25f * crestAdds(5.0f, 0.6f)); // in the rain from the air: a quarter of the white
    CHECK(Near(crestAdds(80.0f, 0.0f), crestAdds(5.0f, 0.0f), 1.0e-6f)); // A: the same at any distance, as it was
    std::printf("  sea in rain: the white of a crest at 5 m %.3f, at 80 m %.3f (A: %.3f)\n",
                Show(crestAdds(5.0f, 0.6f)), Show(crestAdds(80.0f, 0.6f)), Show(crestAdds(80.0f, 0.0f)));
    // ---- the halos of the lamps: 30% stronger in the wet, as they were in A and in the plain view
    CHECK(RainHaloBoost(0.0f) == 1.0f && Near(RainHaloBoost(1.0f), 1.3f, 1.0e-6f) &&
          RainHaloBoost(5.0f) == RainHaloBoost(1.0f) && RainHaloBoost(-1.0f) == 1.0f);
    CHECK(RainHaloBoost(0.5f) > 1.0f && RainHaloBoost(0.5f) < RainHaloBoost(1.0f));
    // ---- how steep a face is, and which slopes carry a rill
    CHECK(RainSlope(0.0f, 0.0f) == 0.0f && Near(RainSlope(0.3f, 0.4f), 0.5f, 1.0e-6f) &&
          Near(RainSlope(-0.6f, 0.8f), 1.0f, 1.0e-6f));
    const float pi = 3.14159265f;
    const auto sine = [&](float degrees) { return std::sin(degrees * pi / 180.0f); };
    CHECK(RainRillSlope(0.0f) == 0.0f && RainRillSlope(0.05f) == 0.0f &&
          RainRillSlope(sine(3.0f)) < 0.02f); // level paving: no stream
    CHECK(RainRillSlope(sine(6.0f)) > 0.9f && RainRillSlope(sine(15.0f)) == 1.0f &&
          RainRillSlope(sine(30.0f)) == 1.0f);                                     // a street, a stair
    CHECK(RainRillSlope(sine(35.0f)) > 0.2f && RainRillSlope(sine(35.0f)) < 0.8f); // a steep bank: some
    CHECK(RainRillSlope(sine(40.0f)) < 0.05f && RainRillSlope(sine(60.0f)) == 0.0f &&
          RainRillSlope(1.0f) == 0.0f); // a wall: none
    bool slopeShape = true;
    for (int i = 0; i <= 100; ++i)
    {
        const float s = 0.01f * static_cast<float>(i);
        const float r = RainRillSlope(s);
        slopeShape = slopeShape && r >= 0.0f && r <= 1.0f;
        if (s < 0.11f)
        {
            slopeShape = slopeShape && r <= RainRillSlope(s + 0.01f) + 1.0e-6f; // rising to the street
        }
        else if (s > 0.5f)
        {
            slopeShape = slopeShape && r >= RainRillSlope(s + 0.01f) - 1.0e-6f; // falling to the wall
        }
    }
    CHECK(slopeShape);
    // ---- which way it runs: downhill, along the horizontal part of the normal
    CHECK(Near(RainFlowX(-0.3f, 0.0f), -1.0f, 1.0e-6f) &&
          Near(RainFlowZ(-0.3f, 0.0f), 0.0f, 1.0e-6f)); // a ramp that rises toward +x runs to -x
    CHECK(Near(RainFlowX(0.1f, 0.1f), 0.70710678f, 1.0e-5f) && Near(RainFlowZ(0.1f, 0.1f), 0.70710678f, 1.0e-5f));
    CHECK(RainFlowX(0.0f, 0.0f) == 0.0f && RainFlowZ(0.0f, 0.0f) == 0.0f &&
          RainFlowX(1.0e-6f, 1.0e-6f) == 0.0f); // level: nowhere, never a division by 0
    bool unit = true;
    for (int i = 0; i < 200; ++i)
    {
        const float nx = 0.37f * std::sin(0.31f * static_cast<float>(i)) + 0.0013f;
        const float nz = 0.29f * std::cos(0.47f * static_cast<float>(i)) - 0.0007f;
        const float fx = RainFlowX(nx, nz);
        const float fz = RainFlowZ(nx, nz);
        unit = unit && Near(fx * fx + fz * fz, 1.0f, 1.0e-5f) &&
               fx * nx + fz * nz > 0.0f; // a unit vector that points the way the normal leans
    }
    CHECK(unit);
    // ---- the normal in the world: through the axes of the camera, and the same as the register of the world up that
    // the rings read
    const float3 right(1.0f, 0.0f, 0.0f);
    const float3 up(0.0f, 1.0f, 0.0f);
    const float3 forward(0.0f, 0.0f, 1.0f);
    CHECK(Near3(RainNormalToWorld(float3(0.2f, 0.9f, 0.1f), right, up, forward), float3(0.2f, 0.9f, 0.1f), 1.0e-6f));
    // turned 90 degrees to the left in a left-handed world: forward +x, right -z; a normal that comes back to the eye
    // is -x
    CHECK(Near3(RainNormalToWorld(float3(0.0f, 0.0f, -1.0f), float3(0.0f, 0.0f, -1.0f), up, float3(1.0f, 0.0f, 0.0f)),
                float3(-1.0f, 0.0f, 0.0f), 1.0e-6f));
    // 45 degrees down: the normal of the ground that comes back to the eye is the world up (0.707 up and 0.707 back),
    // the same y as the register
    const float3 downUp(0.0f, 0.70710678f, 0.70710678f);
    const float3 downForward(0.0f, -0.70710678f, 0.70710678f);
    const float3 facingEye(0.0f, 0.0f, -1.0f);
    const float3 worldGround = RainNormalToWorld(facingEye, right, downUp, downForward);
    const float3 groundRegister(right.y, downUp.y, downForward.y); // what MakeRainRings puts in ground[0..2]
    CHECK(Near3(worldGround, float3(0.0f, 0.70710678f, -0.70710678f), 1.0e-6f) &&
          Near(worldGround.y, dot(facingEye, groundRegister), 1.0e-6f));
    // ---- the rill pattern
    const float speed = 0.8f;
    const float cell = 0.30f;
    const float period = 1.9f;
    const float length = 0.7f;
    const float width = 0.035f;
    const float density = 0.45f;
    bool bounded = true;
    bool none = true;
    for (int i = 0; i < 4000; ++i)
    {
        const float x = 0.037f * static_cast<float>(i % 211) - 3.0f;
        const float z = 0.051f * static_cast<float>(i % 173) - 4.0f;
        const float a = 0.6f * std::sin(0.01f * static_cast<float>(i));
        const float fx = std::cos(a);
        const float fz = std::sin(a);
        const float c = RainRill(x, z, fx, fz, 1.3f, speed, cell, period, length, width, density);
        bounded = bounded && c >= 0.0f && c <= 1.0f && std::isfinite(c);
        none = none && RainRill(x, z, fx, fz, 1.3f, speed, cell, period, length, width, 0.0f) == 0.0f;
    }
    CHECK(bounded && none); // 0 .. 1; a density of 0 has no rill
    // it runs downhill: a little later the pattern is the same moved by speed x dt along the flow, whichever way the
    // flow goes
    bool runs = true;
    bool across = true;
    bool turned = true;
    for (int i = 0; i < 3000; ++i)
    {
        const float col = static_cast<float>(5 + i % 29);
        const float row = static_cast<float>(5 + (i * 7) % 31);
        const float u = (col + 0.15f + 0.7f * frac(0.618f * static_cast<float>(i))) * cell;
        const float v = (row + 0.15f + 0.7f * frac(0.414f * static_cast<float>(i))) * period;
        const float angle = 0.0021f * static_cast<float>(i);
        const float fx = std::cos(angle);
        const float fz = std::sin(angle);
        const float time = 0.37f + 0.011f * static_cast<float>(i % 300);
        const float dt = 0.23f;
        const float x = -fz * u + fx * v; // the point whose coordinates across and along the flow are (u, v)
        const float z = fx * u + fz * v;
        const float now = RainRill(x, z, fx, fz, time, speed, cell, period, length, width, density);
        const float later = RainRill(x + fx * speed * dt, z + fz * speed * dt, fx, fz, time + dt, speed, cell, period,
                                     length, width, density);
        runs = runs && Near(now, later, 2.0e-3f);
        // moved sideways by a lane the pattern is another one: not the same value everywhere across
        const float over = RainRill(x - fz * cell * 1.0f, z + fx * cell * 1.0f, fx, fz, time, speed, cell, period,
                                    length, width, density);
        across = across && std::isfinite(over);
        // the same (u, v) from another direction of flow is the same value: the pattern is made in the frame of the
        // flow
        const float a2 = angle + 1.3f;
        const float fx2 = std::cos(a2);
        const float fz2 = std::sin(a2);
        const float x2 = -fz2 * u + fx2 * v;
        const float z2 = fx2 * u + fz2 * v;
        turned =
            turned && Near(now, RainRill(x2, z2, fx2, fz2, time, speed, cell, period, length, width, density), 2.0e-3f);
    }
    CHECK(runs && across && turned);
    // a rill is thin across and one segment long along: find a lane that has one and measure it (the flow along +x: u
    // is z, v is x)
    {
        float found = 0.0f;
        int colAt = 0;
        int rowAt = 0;
        for (int col = 4; col < 60 && found == 0.0f; ++col)
        {
            for (int row = 4; row < 60 && found == 0.0f; ++row)
            {
                if (RainHash(static_cast<float>(col), static_cast<float>(row)) < density)
                {
                    found = 1.0f;
                    colAt = col;
                    rowAt = row;
                }
            }
        }
        CHECK(found == 1.0f);
        float uLow = 1.0e9f;
        float uHigh = -1.0e9f;
        float vLow = 1.0e9f;
        float vHigh = -1.0e9f;
        float best = 0.0f;
        float vOfBest = 0.0f;
        for (float v = static_cast<float>(rowAt) * period; v < static_cast<float>(rowAt + 1) * period; v += 0.01f)
        {
            for (float u = static_cast<float>(colAt) * cell; u < static_cast<float>(colAt + 1) * cell; u += 0.004f)
            {
                const float c = RainRill(v, u, 1.0f, 0.0f, 0.0f, speed, cell, period, length, width, density);
                if (c > 0.05f)
                {
                    uLow = std::min(uLow, u);
                    uHigh = std::max(uHigh, u);
                    vLow = std::min(vLow, v);
                    vHigh = std::max(vHigh, v);
                }
                if (c > best)
                {
                    best = c;
                    vOfBest = v;
                }
            }
        }
        std::printf("  rill: %.2f m long, %.3f m across (the lane is %.2f m, the period %.2f m), at most %.2f\n",
                    Show(vHigh - vLow), Show(uHigh - uLow), Show(cell), Show(period), Show(best));
        CHECK(best > 0.8f && best <= 1.0f);
        CHECK(uHigh - uLow < 0.1f && uHigh - uLow > 0.04f);          // thin
        CHECK(vHigh - vLow > 0.5f && vHigh - vLow < length + 0.02f); // one segment
        CHECK(vOfBest > vHigh - 0.35f * length); // full at the head, the downhill end (faint at the tail)
    }
    // the share of a slope that is covered: about density x (a segment of the period) x (the thin part of the lane),
    // and more with more density
    const auto covered = [&](float d)
    {
        int count = 0;
        int samples = 0;
        for (int i = 0; i < 500; ++i)
        {
            for (int j = 0; j < 500; ++j)
            {
                count += RainRill(0.02f * static_cast<float>(i), 0.02f * static_cast<float>(j), 0.8f, 0.6f, 2.0f, speed,
                                  cell, period, length, width, d) > 0.05f
                             ? 1
                             : 0;
                ++samples;
            }
        }
        return static_cast<float>(count) / static_cast<float>(samples);
    };
    const float share = covered(density);
    std::printf("  rill: %.1f%% of a slope is under a rill (a density of %.2f); %.1f%% at twice that\n",
                Show(100.0f * share), Show(density), Show(100.0f * covered(0.9f)));
    CHECK(share > 0.015f && share < 0.06f);
    CHECK(covered(0.9f) > 1.5f * share && covered(0.9f) < 2.6f * share);
    // the width: thin near, never under a pixel far away, and less than the lane
    CHECK(RainRillWidth(1.0f, 0.00156f) == 0.03f && RainRillWidth(5.0f, 0.00156f) == 0.03f);
    CHECK(RainRillWidth(30.0f, 0.00156f) > 0.05f && RainRillWidth(30.0f, 0.00156f) > RainRillWidth(10.0f, 0.00156f) &&
          RainRillWidth(22.0f, 0.00156f) < 0.5f * cell);
    // two coverages one over the other
    CHECK(RainOver(0.0f, 0.0f) == 0.0f && Near(RainOver(0.3f, 0.0f), 0.3f, 1.0e-6f) &&
          Near(RainOver(0.3f, 0.5f), 0.65f, 1.0e-6f));
    CHECK(RainOver(2.0f, 0.0f) == 1.0f && Near(RainOver(-1.0f, 0.2f), 0.2f, 1.0e-6f) &&
          Near(RainOver(0.4f, 0.7f), RainOver(0.7f, 0.4f), 1.0e-6f));
}

void TestRainSettings()
{
    const dl::RainSettings d;
    // B begins after the rain (6.11): a few drops, a cleared sky, little more fog; the stone stays wet
    CHECK(d.amount == 1.0f && d.density == 0.15f && d.rings == 1.0f && d.ringReach == 22.0f && d.wet == 1.0f &&
          d.overcast == 0.1f && d.fog == 0.08f);
    CHECK(d.slant == 0.5f && d.shelter == 1.0f && d.glow == 1.0f);
    CHECK(d.glowReach == 4.5f && d.fade == 0.025f && d.thinFrom == 8.0f && d.thinTo == 45.0f && d.thinKeep == 0.12f);
    CHECK(d.rills == 1.0f);
    dl::RainSettings bad3;
    bad3.rills = 9.0f;
    CHECK(dl::Sanitize(bad3).rills == 2.0f);
    bad3.rills = -1.0f;
    CHECK(dl::Sanitize(bad3).rills == 0.0f);
    bad3.rills = std::nanf("");
    CHECK(dl::Sanitize(bad3).rills == d.rills);
    dl::RainSettings bad2;
    bad2.glowReach = 99.0f;
    bad2.fade = -1.0f;
    bad2.thinFrom = 500.0f;
    bad2.thinTo = 2.0f;
    bad2.thinKeep = std::nanf("");
    const dl::RainSettings fixed2 = dl::Sanitize(bad2);
    CHECK(fixed2.glowReach == 14.0f && fixed2.fade == 0.0f && fixed2.thinFrom == 200.0f &&
          fixed2.thinKeep == d.thinKeep);
    CHECK(fixed2.thinTo == 201.0f); // the thinning has a length: never to <= from
    bad2.glowReach = 0.0f;
    bad2.fade = 9.0f;
    bad2.thinKeep = 7.0f;
    bad2.thinFrom = 10.0f;
    bad2.thinTo = 400.0f;
    const dl::RainSettings fixed3 = dl::Sanitize(bad2);
    CHECK(fixed3.glowReach == 1.0f && fixed3.fade == 0.2f && fixed3.thinKeep == 1.0f && fixed3.thinTo == 400.0f);
    dl::RainSettings bad;
    bad.amount = 9.0f;
    bad.density = -1.0f;
    bad.speed = 0.0f;
    bad.length = 50.0f;
    bad.width = std::nanf("");
    bad.alpha = 2.0f;
    bad.slant = -3.0f;
    bad.shelter = 7.0f;
    bad.glow = std::numeric_limits<float>::infinity();
    bad.rings = 99.0f;
    bad.ringReach = 1.0f;
    bad.wet = -3.0f;
    bad.overcast = 7.0f;
    bad.fog = std::numeric_limits<float>::infinity();
    const dl::RainSettings fixed = dl::Sanitize(bad);
    CHECK(fixed.amount == 1.0f && fixed.density == 0.0f && fixed.speed == 0.3f && fixed.length == 1.8f &&
          fixed.width == d.width);
    CHECK(fixed.alpha == 1.0f && fixed.slant == 0.0f && fixed.shelter == 1.0f && fixed.glow == d.glow);
    CHECK(fixed.rings == 2.0f && fixed.ringReach == 5.0f && fixed.wet == 0.0f && fixed.overcast == 1.0f &&
          fixed.fog == d.fog);
    dl::Config c;
    c.ParseString("[rain]\namount = 0.5\ndensity = 1.5\nring_reach = 40\nwet = abc\nfog = 0.1\nrings = 0\nslant = "
                  "0.2\nshelter = 0.5\nglow = 1.5\n");
    const dl::RainSettings r = dl::ReadRainSettings(c);
    CHECK(r.amount == 0.5f && r.density == 1.5f && r.ringReach == 40.0f && r.wet == d.wet && r.fog == 0.1f &&
          r.rings == 0.0f && r.speed == d.speed);
    CHECK(r.slant == 0.2f && r.shelter == 0.5f && r.glow == 1.5f);
    dl::Config c2;
    c2.ParseString("[rain]\nglow_reach = 6\nfade = 0.05\nthin_from = 10\nthin_to = 30\nthin_keep = 0.4\n");
    const dl::RainSettings r2 = dl::ReadRainSettings(c2);
    dl::Config c3;
    c3.ParseString("[rain]\nrills = 0.5\n");
    CHECK(dl::ReadRainSettings(c3).rills == 0.5f && r2.rills == d.rills);
    CHECK(r2.glowReach == 6.0f && r2.fade == 0.05f && r2.thinFrom == 10.0f && r2.thinTo == 30.0f &&
          r2.thinKeep == 0.4f);
    // the thinning of a camera: all up to `from`, `keep` from `to`, smooth between, and none when keep is 1
    CHECK(dl::RainThinShare(0.0f, 8.0f, 45.0f, 0.12f) == 1.0f && dl::RainThinShare(8.0f, 8.0f, 45.0f, 0.12f) == 1.0f);
    CHECK(Near(dl::RainThinShare(45.0f, 8.0f, 45.0f, 0.12f), 0.12f, 1.0e-6f) &&
          Near(dl::RainThinShare(900.0f, 8.0f, 45.0f, 0.12f), 0.12f, 1.0e-6f));
    CHECK(Near(dl::RainThinShare(26.5f, 8.0f, 45.0f, 0.12f), 0.56f, 1.0e-5f)); // half way: half of the way down
    bool thinFalls = true;
    bool thinSmooth = true;
    float lastShare = 2.0f;
    for (int i = 0; i <= 1000; ++i)
    {
        const float share = dl::RainThinShare(0.1f * static_cast<float>(i), 8.0f, 45.0f, 0.12f);
        thinFalls = thinFalls && share <= lastShare + 1.0e-6f && share >= 0.12f - 1.0e-6f && share <= 1.0f;
        thinSmooth =
            thinSmooth && (i == 0 || std::fabs(share - lastShare) < 0.02f); // a tenth of a metre moves it by 2% at most
        lastShare = share;
    }
    CHECK(thinFalls && thinSmooth);
    CHECK(dl::RainThinShare(8.1f, 8.0f, 45.0f, 0.12f) > 0.9999f &&
          dl::RainThinShare(44.9f, 8.0f, 45.0f, 0.12f) < 0.1201f); // no kink at either end
    CHECK(dl::RainThinShare(300.0f, 8.0f, 45.0f, 1.0f) == 1.0f && dl::RainThinShare(300.0f, 8.0f, 45.0f, 0.0f) == 0.0f);
    // the height over what the rain falls on: the floor, or the sea where that is higher or where there is no floor
    const float seaY = -7.0f;
    CHECK(Near(dl::RainClearance(30.0f, true, 10.0f, seaY), 20.0f, 1.0e-6f)); // over land: the floor
    CHECK(Near(dl::RainClearance(30.0f, false, 0.0f, seaY), 37.0f, 1.0e-6f)); // over open sea, no floor found: the sea
    CHECK(Near(dl::RainClearance(30.0f, true, -20.0f, seaY), 37.0f,
               1.0e-6f)); // over the sea with a seabed: the sea, not the bed
    CHECK(Near(dl::RainClearance(30.0f, true, seaY, seaY), 37.0f, 1.0e-6f));     // a floor at the level of the sea
    CHECK(Near(dl::RainClearance(30.0f, true, 10.0f, -1.0e6f), 20.0f, 1.0e-6f)); // no sea given: the floor alone
    CHECK(dl::RainClearance(30.0f, false, 0.0f, -1.0e6f) == 0.0f);               // nothing known: not thinned
    CHECK(dl::RainClearance(5.0f, true, 9.0f, seaY) == 0.0f && dl::RainClearance(-9.0f, false, 0.0f, seaY) == 0.0f);
    CHECK(dl::RainClearance(std::nanf(""), true, 1.0f, seaY) == 0.0f &&
          Near(dl::RainClearance(30.0f, true, std::nanf(""), seaY), 37.0f, 1.0e-6f));
    CHECK(dl::RainClearance(30.0f, true, 10.0f, std::numeric_limits<float>::infinity()) == 20.0f);
    // over the sea the rain is thinned: from 60 m up the camera sees 12% of it, and on the quay (1.8 m up) all of it
    CHECK(Near(dl::RainThinShare(dl::RainClearance(61.0f, false, 0.0f, seaY), 8.0f, 45.0f, 0.12f), 0.12f, 1.0e-6f));
    CHECK(dl::RainThinShare(dl::RainClearance(-5.2f, true, -7.0f, seaY), 8.0f, 45.0f, 0.12f) == 1.0f);
    CHECK(std::isfinite(dl::RainThinShare(20.0f, 30.0f, 30.0f, 0.1f))); // a length of 0 does not divide by 0
    // the shipped file says what the code defaults to
    dl::Config shipped;
    if (ShippedConfig(shipped))
    {
        const dl::RainSettings f = dl::ReadRainSettings(shipped);
        const float e = 1.0e-6f;
        CHECK(Near(f.amount, d.amount, e) && Near(f.density, d.density, e) && Near(f.speed, d.speed, e) &&
              Near(f.length, d.length, e));
        CHECK(Near(f.width, d.width, e) && Near(f.alpha, d.alpha, e) && Near(f.rings, d.rings, e) &&
              Near(f.ringReach, d.ringReach, e));
        CHECK(Near(f.wet, d.wet, e) && Near(f.overcast, d.overcast, e) && Near(f.fog, d.fog, e));
        CHECK(Near(f.slant, d.slant, e) && Near(f.shelter, d.shelter, e) && Near(f.glow, d.glow, e));
        CHECK(Near(f.glowReach, d.glowReach, e) && Near(f.fade, d.fade, e) && Near(f.thinFrom, d.thinFrom, e));
        CHECK(Near(f.thinTo, d.thinTo, e) && Near(f.thinKeep, d.thinKeep, e));
        CHECK(Near(f.rills, d.rills, e));
    }
    // ---- what the model shader gets: A and the plain view are dry, B is wet, the master scales it
    const dl::RainWet a = dl::MakeWet(d, 0, false);
    const dl::RainWet plain = dl::MakeWet(d, 1, true);
    const dl::RainWet b = dl::MakeWet(d, 1, false);
    CHECK(a.wet == 0.0f && a.overcast == 0.0f && a.fogScale == 1.0f && plain.wet == 0.0f && plain.overcast == 0.0f &&
          plain.fogScale == 1.0f);
    CHECK(b.wet == d.wet * d.amount && b.overcast == d.overcast * d.amount &&
          Near(b.fogScale, 1.0f + d.fog * d.amount, 1.0e-6f));
    dl::RainSettings half;
    half.amount = 0.5f;
    CHECK(Near(dl::MakeWet(half, 1, false).wet, 0.5f * d.wet, 1.0e-6f) &&
          Near(dl::MakeWet(half, 1, false).fogScale, 1.0f + 0.5f * d.fog, 1.0e-6f));
    dl::RainSettings none;
    none.amount = 0.0f;
    CHECK(dl::MakeWet(none, 1, false).wet == 0.0f &&
          dl::MakeWet(none, 1, false).fogScale == 1.0f); // no rain: nothing changes
    CHECK(dl::MakeWet(d, 7, false).wet == 0.0f);         // a layer that is not 1 is not B

    // ---- the direction of the fall: straight down, along the light, or in between; a light that does not go down
    // gives straight down
    const float moonLength = std::sqrt(0.30f * 0.30f + 0.80f * 0.80f + 0.52f * 0.52f);
    const float moonlight[3] = {0.30f / moonLength, -0.80f / moonLength,
                                0.52f / moonLength}; // the way the moonlight of B travels
    float fall[3];
    dl::RainFall(moonlight, 0.0f, fall);
    CHECK(Near(fall[0], 0.0f, 1.0e-6f) && Near(fall[1], -1.0f, 1.0e-6f) && Near(fall[2], 0.0f, 1.0e-6f));
    dl::RainFall(moonlight, 1.0f, fall);
    CHECK(Near(fall[0], moonlight[0], 1.0e-5f) && Near(fall[1], moonlight[1], 1.0e-5f) &&
          Near(fall[2], moonlight[2], 1.0e-5f));
    float half3[3];
    dl::RainFall(moonlight, 0.5f, half3);
    CHECK(Near(half3[0] * half3[0] + half3[1] * half3[1] + half3[2] * half3[2], 1.0f, 1.0e-5f)); // a unit vector
    CHECK(half3[1] < fall[1] && half3[1] > -1.0f && half3[0] > 0.0f && half3[0] < fall[0]);      // between the two
    CHECK(Near(half3[0] / half3[2], moonlight[0] / moonlight[2], 1.0e-4f));                      // the same side
    const float flatLight[3] = {0.7f, -0.02f, 0.7f};
    dl::RainFall(flatLight, 1.0f, fall);
    CHECK(fall[0] == 0.0f && fall[1] == -1.0f && fall[2] == 0.0f);
    const float upLight[3] = {0.0f, 1.0f, 0.0f};
    dl::RainFall(upLight, 1.0f, fall);
    CHECK(fall[1] == -1.0f);

    // ---- the registers of the drops pass
    dl::RainView v;
    v.tanAcross = 1.2f;
    v.tanUp = 0.7f;
    v.widthPixels = 1600.0f;
    v.heightPixels = 900.0f;
    v.time = 12.5f;
    v.eye[0] = 3.0f;
    v.eye[1] = 4.0f;
    v.eye[2] = 5.0f;
    v.travel[0] = moonlight[0];
    v.travel[1] = moonlight[1];
    v.travel[2] = moonlight[2];
    v.lantern[0] = 1.0f;
    v.lantern[1] = 2.0f;
    v.lantern[2] = 3.0f;
    v.lantern[3] = 3.5f;
    v.seaLevel = -6.0f;
    dl::RainSettings full; // the counts at a density of 1 (the default is the few drops after the rain)
    full.density = 1.0f;
    const dl::RainDropConstants cd = dl::MakeRainDrops(full, 1, false, v);
    CHECK(cd.view[0] == 1600.0f && cd.view[1] == 900.0f && cd.view[2] == 0.7f && cd.view[3] == -6.0f &&
          cd.fall[3] == 12.5f);
    CHECK(Near(cd.fall[0] * cd.fall[0] + cd.fall[1] * cd.fall[1] + cd.fall[2] * cd.fall[2], 1.0f, 1.0e-5f) &&
          cd.fall[1] < -0.8f && cd.fall[1] > -1.0f);
    CHECK(cd.counts[0] == dl::kRainNear && cd.counts[1] == dl::kRainMiddle && cd.counts[2] == dl::kRainFar &&
          cd.counts[3] == dl::kRainSea);
    CHECK(dl::RainDropInstances(cd) == static_cast<int>(dl::kRainNear + dl::kRainMiddle + dl::kRainFar + dl::kRainSea));
    CHECK(cd.counts[0] < cd.counts[1] && cd.counts[1] < cd.counts[2]); // few near, more and more farther
    CHECK(cd.boxA[0] < cd.boxB[0] && cd.boxB[0] < cd.boxC[0] && cd.boxA[1] < cd.boxB[1] &&
          cd.boxB[1] < cd.boxC[1]); // boxes of 10, 30, 80 m
    CHECK(cd.boxA[2] < cd.boxB[2] && cd.boxB[2] < cd.boxC[2] && cd.boxA[3] < cd.boxB[3] &&
          cd.boxB[3] < cd.boxC[3]); // longer and thicker far
    CHECK(cd.look[0] > cd.look[1] && cd.look[1] > cd.look[2] && cd.look[2] > 0.0f && cd.look[0] < 1.0f); // but fainter
    CHECK(cd.speed[0] > 6.0f && cd.speed[0] < cd.speed[2] && cd.speed[2] < 15.0f); // about 9 m/s: a real drop
    CHECK(cd.tint[2] > cd.tint[0] && cd.tint[3] == 1.0f && cd.sea[3] == 1.0f &&
          cd.sea[0] > 10.0f); // a pale blue, the lamps
    // light, distance and height: the registers of the three, and the way back to what they were
    CHECK(cd.more[0] == d.glowReach && cd.more[1] == d.fade && cd.more[2] == 1.0f); // on the ground: the whole rain
    dl::RainView high = v;
    high.clearance = 100.0f;
    CHECK(Near(dl::MakeRainDrops(d, 1, false, high).more[2], d.thinKeep, 1.0e-6f)); // from the air: `thin_keep` of it
    high.clearance = 0.5f * (d.thinFrom + d.thinTo);
    CHECK(dl::MakeRainDrops(d, 1, false, high).more[2] < 1.0f &&
          dl::MakeRainDrops(d, 1, false, high).more[2] > d.thinKeep);
    dl::RainSettings
        back; // every new thing set to what it was: a lamp lights as far as it reaches, no fade, no thinning
    back.glowReach = 14.0f;
    back.fade = 0.0f;
    back.thinKeep = 1.0f;
    high.clearance = 300.0f;
    const dl::RainDropConstants cback = dl::MakeRainDrops(back, 1, false, high);
    CHECK(cback.more[0] == 14.0f && cback.more[1] == 0.0f && cback.more[2] == 1.0f);
    CHECK(RainDistanceFade(80.0f, cback.more[1]) == 1.0f && RainLampLight(150.0f, 14.0f, cback.more[0]) > 0.0f);
    // A and the plain view: no drop at all
    const dl::RainDropConstants inA = dl::MakeRainDrops(d, 0, false, v);
    const dl::RainDropConstants inPlain = dl::MakeRainDrops(d, 1, true, v);
    CHECK(dl::RainDropInstances(inA) == 0 && dl::RainDropInstances(inPlain) == 0 && inA.look[0] == 0.0f &&
          inPlain.look[1] == 0.0f);
    dl::RainSettings off;
    off.amount = 0.0f;
    CHECK(dl::RainDropInstances(dl::MakeRainDrops(off, 1, false, v)) == 0);
    // density and rings scale the counts; no sea, no rings on it; the master scales the strength
    dl::RainSettings dense;
    dense.density = 2.0f;
    dense.rings = 2.0f;
    const dl::RainDropConstants cdense = dl::MakeRainDrops(dense, 1, false, v);
    CHECK(cdense.counts[0] == 2.0f * cd.counts[0] && cdense.counts[2] == 2.0f * cd.counts[2] &&
          cdense.counts[3] == 2.0f * cd.counts[3]);
    CHECK(dl::RainDropInstances(cdense) < 65535 * 2);
    dl::RainSettings noRings = full;
    noRings.rings = 0.0f;
    CHECK(dl::MakeRainDrops(noRings, 1, false, v).counts[3] == 0.0f &&
          dl::MakeRainDrops(noRings, 1, false, v).counts[0] == cd.counts[0]);
    dl::RainView dry = v;
    dry.seaLevel = -1.0e6f;
    CHECK(dl::MakeRainDrops(full, 1, false, dry).counts[3] == 0.0f &&
          dl::MakeRainDrops(full, 1, false, dry).counts[0] == cd.counts[0]);
    CHECK(Near(dl::MakeRainDrops(half, 1, false, v).look[0], 0.5f * cd.look[0], 1.0e-6f));
    dl::RainSettings faint;
    faint.alpha = 0.5f;
    faint.glow = 2.0f;
    faint.shelter = 0.0f;
    faint.length = 2.0f; // pulled to 1.8
    faint.width = 2.0f;
    faint.speed = 2.0f;
    const dl::RainDropConstants cf = dl::MakeRainDrops(faint, 1, false, v);
    CHECK(Near(cf.look[1], 0.5f * cd.look[1], 1.0e-6f) && Near(cf.tint[3], 2.0f * cd.tint[3], 1.0e-6f) &&
          cf.sea[3] == 0.0f);
    CHECK(Near(cf.boxB[2], 1.8f * cd.boxB[2], 1.0e-5f) && Near(cf.boxA[3], 2.0f * cd.boxA[3], 1.0e-6f) &&
          Near(cf.speed[1], 2.0f * cd.speed[1], 1.0e-5f));
    CHECK(dl::RainClock(0.0f) == 0.0f && Near(dl::RainClock(3599.5f), std::fmod(3599.5f, 300.0f), 1.0e-3f) &&
          dl::RainClock(-4.0f) == 0.0f);
    bool clockSmall = true;
    for (int i = 0; i < 400; ++i)
    {
        const float t = dl::RainClock(9.7f * static_cast<float>(i));
        clockSmall = clockSmall && t >= 0.0f && t < 300.0f;
    }
    CHECK(clockSmall);
    CHECK(Near(dl::MakeRainDrops(d, 1, false, dry).fall[3], 12.5f, 0.0f));

    // ---- the registers of the rings pass
    dl::RainView level = v;
    level.right[0] = 1.0f;
    level.right[1] = 0.0f;
    level.right[2] = 0.0f;
    level.up[0] = 0.0f;
    level.up[1] = 1.0f;
    level.up[2] = 0.0f;
    level.forward[0] = 0.0f;
    level.forward[1] = 0.0f;
    level.forward[2] = 1.0f;
    const dl::RainRingConstants cb = dl::MakeRainRings(d, 1, false, level);
    // the strength of a rill: fainter than a ring, scaled by `rills` and by `alpha`, none with `rills` 0 (and none in A
    // and in the plain view: amount)
    CHECK(Near(cb.look[2], 0.30f, 1.0e-6f) && cb.look[2] > 0.0f && cb.look[2] < cb.look[0]);
    dl::RainSettings noRills;
    noRills.rills = 0.0f;
    CHECK(dl::MakeRainRings(noRills, 1, false, level).look[2] == 0.0f);
    dl::RainSettings moreRills;
    moreRills.rills = 2.0f;
    CHECK(Near(dl::MakeRainRings(moreRills, 1, false, level).look[2], 2.0f * cb.look[2], 1.0e-6f));
    CHECK(Near(dl::MakeRainRings(faint, 1, false, level).look[2], 0.5f * cb.look[2], 1.0e-6f));
    CHECK(cb.clock[1] == d.amount && cb.view[0] == 1.2f && cb.view[1] == 0.7f && cb.clock[0] == 12.5f);
    CHECK(Near(cb.clock[3], 2.0f * 0.7f / 900.0f, 1.0e-9f) && cb.shape[0] == d.ringReach && cb.eye[1] == 4.0f &&
          cb.lantern[3] == 3.5f);
    CHECK(Near(cb.ground[0], 0.0f, 0.0f) && Near(cb.ground[1], 1.0f, 0.0f) &&
          Near(cb.ground[2], 0.0f, 0.0f)); // the world up in a level camera
    CHECK(dl::MakeRainRings(d, 0, false, level).clock[1] == 0.0f &&
          dl::MakeRainRings(d, 1, true, level).clock[1] == 0.0f); // none in A or in plain
    dl::RainView pitched =
        level; // a camera that looks 45 degrees down: the world up is half up and half back in its view space
    pitched.up[1] = 0.70710678f;
    pitched.up[2] = 0.70710678f;
    pitched.forward[1] = -0.70710678f;
    pitched.forward[2] = 0.70710678f;
    const dl::RainRingConstants cp = dl::MakeRainRings(d, 1, false, pitched);
    CHECK(Near(cp.ground[0], 0.0f, 1.0e-6f) && Near(cp.ground[1], 0.70710678f, 1.0e-6f) &&
          Near(cp.ground[2], -0.70710678f, 1.0e-6f));
    CHECK(cb.look[0] > 0.0f && cb.look[0] < 1.0f && cb.tint[2] > cb.tint[0] && cb.shape[2] < 1.2f &&
          cb.shape[1] > cb.shape[2]);
    CHECK(cb.look[1] == d.shelter &&
          dl::MakeRainRings(faint, 1, false, level).look[1] == 0.0f); // the rings are kept off by a roof too
    CHECK(Near(dl::MakeRainRings(dense, 1, false, level).clock[2], 2.0f * cb.clock[2], 1.0e-6f) &&
          Near(dl::MakeRainRings(faint, 1, false, level).look[0], 0.5f * cb.look[0], 1.0e-6f));
    dl::RainView tall = level;
    tall.heightPixels = 1800.0f;
    CHECK(dl::MakeRainRings(d, 1, false, tall).clock[3] < cb.clock[3]); // a pixel is smaller on a taller screen
}

// ---- 7. the ink lines of docs/DESIGN.md 6.1 and 6.2 (S2)
// A scene of boxes, a ground, a ramp and a far wall is cast ray by ray into a depth buffer the way the game's
// projection makes it (D3D depth, near 0.1 m, far 600 m, 60 degrees of height, a camera 1.7 m over the ground looking
// along +z), and the functions of shaders/lines.hlsli run over it as the line pass will: one pixel and its four
// neighbours. What is checked is what the lines must be and not what they happen to be: a plane has no line at any
// distance or slant, a face has none inside, an outline is on the near side only, a turn of 50 degrees or more has an
// inner edge and a turn of 20 degrees has none.
struct LineBox
{
    double x0, x1, y0, y1, z0, z1;
};

struct LineScene
{
    static constexpr int kW = 640;
    static constexpr int kH = 360;
    static constexpr double kNear = 0.1;
    static constexpr double kFar = 600.0;
    static constexpr double kEye = 1.7;
    static constexpr double kPi = 3.14159265358979;
    double tanY = std::tan(30.0 * kPi / 180.0);
    double tanX = tanY * kW / kH;
    std::vector<LineBox> boxes;
    double wallZ = 300.0; ///< a wall across the whole view at this depth (it stands 50 m high)
    double rampZ = -1.0;  ///< the ground is a ramp from this depth on, rising at rampDegrees (< 0: flat)
    double rampDegrees = 0.0;
    std::vector<float> depth;
    std::vector<float3> edge; ///< x: outline, y: inner edge, z: depth of view, as LineEdge returns them

    // the depth of view of what the ray (sx, sy, 1) meets first, or -1 for the sky
    double Cast(double sx, double sy) const
    {
        double best = 1.0e30;
        const double ramp = std::tan(rampDegrees * kPi / 180.0);
        if (sy < 0.0)
        {
            const double t = -kEye / sy;
            if (rampZ < 0.0 || t <= rampZ)
            {
                best = std::min(best, t);
            }
        }
        if (rampZ > 0.0 && std::fabs(sy - ramp) > 1.0e-12)
        {
            const double t = (-rampZ * ramp - kEye) / (sy - ramp); // the ray meets y = (z - rampZ) * ramp
            if (t > rampZ)
            {
                best = std::min(best, t);
            }
        }
        for (const LineBox& b : boxes)
        {
            const double o[3] = {0.0, kEye, 0.0};
            const double d[3] = {sx, sy, 1.0};
            const double lo[3] = {b.x0, b.y0, b.z0};
            const double hi[3] = {b.x1, b.y1, b.z1};
            double tmin = 0.0;
            double tmax = 1.0e30;
            bool hit = true;
            for (int a = 0; a < 3; ++a)
            {
                if (std::fabs(d[a]) < 1.0e-12)
                {
                    hit = hit && o[a] >= lo[a] && o[a] <= hi[a];
                    continue;
                }
                double t1 = (lo[a] - o[a]) / d[a];
                double t2 = (hi[a] - o[a]) / d[a];
                if (t1 > t2)
                {
                    std::swap(t1, t2);
                }
                tmin = std::max(tmin, t1);
                tmax = std::min(tmax, t2);
            }
            if (hit && tmin <= tmax && tmin > 0.0)
            {
                best = std::min(best, tmin);
            }
        }
        if (kEye + sy * wallZ < 50.0)
        {
            best = std::min(best, wallZ);
        }
        return best >= 1.0e29 ? -1.0 : best;
    }

    // the depth buffer, then the edge at every pixel but the ones on the border of the picture
    void Run(float silhouetteLevel, float creaseDegrees)
    {
        const std::size_t count = static_cast<std::size_t>(kW) * static_cast<std::size_t>(kH);
        depth.assign(count, 1.0f);
        edge.assign(count, float3());
        for (int y = 0; y < kH; ++y)
        {
            for (int x = 0; x < kW; ++x)
            {
                const double t = Cast(Sx(x), Sy(y));
                if (t > 0.0)
                {
                    // the depth buffer value of a point at depth of view t, as the projection makes it
                    depth[Index(x, y)] = static_cast<float>(kFar * (t - kNear) / ((kFar - kNear) * t));
                }
            }
        }
        const float slope = PixelSlope(static_cast<float>(1.0 / tanY), static_cast<float>(kH));
        const float turnLo = 1.0f - std::cos(creaseDegrees * 3.14159265f / 180.0f);
        const float turnHi = 1.0f - std::cos((creaseDegrees + 15.0f) * 3.14159265f / 180.0f);
        for (int y = 1; y < kH - 1; ++y)
        {
            for (int x = 1; x < kW - 1; ++x)
            {
                edge[Index(x, y)] =
                    LineEdge(static_cast<float>(Sx(x)), static_cast<float>(Sy(y)), slope, W(x, y), W(x - 1, y),
                             W(x + 1, y), W(x, y - 1), W(x, y + 1), silhouetteLevel, turnLo, turnHi, 0.08f);
            }
        }
    }

    double Sx(int x) const
    {
        return (2.0 * (x + 0.5) / kW - 1.0) * tanX;
    }
    double Sy(int y) const
    {
        return (1.0 - 2.0 * (y + 0.5) / kH) * tanY;
    }
    static std::size_t Index(int x, int y)
    {
        return static_cast<std::size_t>(y) * static_cast<std::size_t>(kW) + static_cast<std::size_t>(x);
    }
    float W(int x, int y) const
    {
        return InverseViewDepth(depth[Index(x, y)], static_cast<float>(kNear), static_cast<float>(kFar));
    }
    const float3& At(int x, int y) const
    {
        return edge[Index(x, y)];
    }
    // the pixel column and row of the point (X, Y) of the wall of boxes at depth Z
    int Col(double X, double Z) const
    {
        return static_cast<int>((X / Z / tanX + 1.0) * 0.5 * kW);
    }
    int Row(double Y, double Z) const
    {
        return static_cast<int>((1.0 - (Y - kEye) / Z / tanY) * 0.5 * kH);
    }
    // the largest outline and inner edge over a block of pixels (inclusive)
    void Largest(int x0, int y0, int x1, int y1, float& outline, float& crease) const
    {
        outline = 0.0f;
        crease = 0.0f;
        for (int y = y0; y <= y1; ++y)
        {
            for (int x = x0; x <= x1; ++x)
            {
                outline = std::max(outline, At(x, y).x);
                crease = std::max(crease, At(x, y).y);
            }
        }
    }
};

float LuminanceOf(const float3& c)
{
    return 0.2126f * c.x + 0.7152f * c.y + 0.0722f * c.z;
}

// The pass of shaders/lines.hlsl for one pixel, written again in C++: the registers that MakeLines gives, the depth of
// a scene, the square of pixels round the pixel and the largest coverage in it. KEEP IN SYNC with the pixel shader.
float PassCoverage(const LineScene& scene, const dl::LineConstants& c, int px, int py)
{
    const float widest = std::max(c.width[0], c.width[1]);
    const int reach = static_cast<int>(std::min(std::max(std::ceil(0.5f * widest + 0.5f) - 1.0f, 1.0f), 4.0f));
    const auto inverseDepth = [&](int x, int y)
    {
        const int cx = std::clamp(x, 0, LineScene::kW - 1);
        const int cy = std::clamp(y, 0, LineScene::kH - 1);
        return InverseViewDepth(scene.depth[LineScene::Index(cx, cy)], c.depth[0], c.depth[1]);
    };
    float coverage = 0.0f;
    for (int j = -reach; j <= reach; ++j)
    {
        for (int i = -reach; i <= reach; ++i)
        {
            const int x = px + i;
            const int y = py + j;
            if (x < 1 || y < 1 || x > LineScene::kW - 2 || y > LineScene::kH - 2)
            {
                continue; // no line on the outermost row and column
            }
            const float sx =
                ((static_cast<float>(x) + 0.5f) / static_cast<float>(LineScene::kW) * 2.0f - 1.0f) * c.width[2];
            const float sy =
                (1.0f - (static_cast<float>(y) + 0.5f) / static_cast<float>(LineScene::kH) * 2.0f) * c.width[3];
            const float3 e = LineEdge(sx, sy, c.depth[2], inverseDepth(x, y), inverseDepth(x - 1, y),
                                      inverseDepth(x + 1, y), inverseDepth(x, y - 1), inverseDepth(x, y + 1),
                                      c.levels[0], c.levels[1], c.levels[2], c.depth[3]);
            if (e.x > 0.0f || e.y > 0.0f)
            {
                const float dist = std::sqrt(static_cast<float>(i * i + j * j));
                coverage =
                    std::max(coverage, LineCoverage(e, dist, c.width[0], c.width[1], c.fade[0], c.fade[1], c.fade[2]));
            }
        }
    }
    return coverage;
}

void TestLines()
{
    // ---- the depth and the pixel
    const float nearZ = 0.1f;
    const float farZ = 600.0f;
    CHECK(Near(InverseViewDepth(0.0f, nearZ, farZ), 10.0f, 1.0e-4f) &&
          Near(InverseViewDepth(1.0f, nearZ, farZ), 1.0f / 600.0f, 1.0e-6f));
    bool matches = true;
    bool falling = true;
    float last = 1.0e9f;
    for (int z = 1; z <= 400; z += 3)
    {
        const double zd = static_cast<double>(z);
        const float d = static_cast<float>(600.0 * (zd - 0.1) / (599.9 * zd)); // the projection of a point at depth z
        const float w = InverseViewDepth(d, nearZ, farZ);
        matches = matches && std::fabs(w * static_cast<float>(zd) - 1.0f) < 2.0e-3f;
        falling = falling && w < last;
        last = w;
    }
    CHECK(matches && falling); // 1 / z from the depth buffer, to 0.2%, up to 400 m; it falls with the distance
    CHECK(Near(PixelSlope(2.0f, 1000.0f), 0.001f, 1.0e-9f));

    // ---- a scene of boxes: a house, a crate, a pole, a far wall
    static LineScene a;
    a.boxes = {{-2, 2, 0, 3, 18, 22}, {4, 6, 0, 1.2, 10, 12}, {-6, -5.9, 0, 4, 14, 14.1}};
    a.Run(6.0f, 30.0f);
    float outline = 0.0f;
    float crease = 0.0f;
    // a plane has no line, at any distance or slant: the ground from 3 m to the far wall, on the left of the view
    a.Largest(1, 182, 120, 358, outline, crease);
    CHECK(outline < 0.01f && crease < 0.01f);
    // the face of the house and of the crate have none inside
    a.Largest(a.Col(-1.5, 18), a.Row(2.6, 18), a.Col(1.5, 18), a.Row(0.4, 18), outline, crease);
    CHECK(outline < 0.01f && crease < 0.01f);
    a.Largest(a.Col(4.2, 10), a.Row(1.1, 10) + 1, a.Col(5.8, 10), a.Row(0.1, 10) - 1, outline, crease);
    CHECK(outline < 0.01f && crease < 0.01f);
    // the outline of the house against the far wall: on the pixel of the house, never on the one of the wall beside it
    bool leftNear = true;
    bool leftOnce = true;
    bool rightNear = true;
    bool rightOnce = true;
    const int xl = a.Col(-2.0, 18);
    const int xr = a.Col(2.0, 18);
    for (int y = a.Row(2.8, 18); y <= a.Row(0.4, 18); ++y)
    {
        leftNear = leftNear && a.At(xl, y).x > 0.99f && a.At(xl, y).z < 20.0f;
        leftOnce = leftOnce && a.At(xl - 1, y).x < 0.01f && a.At(xl + 1, y).x < 0.01f && a.At(xl - 1, y).y < 0.01f;
        rightNear = rightNear && a.At(xr, y).x > 0.99f && a.At(xr, y).z < 20.0f;
        rightOnce = rightOnce && a.At(xr - 1, y).x < 0.01f && a.At(xr + 1, y).x < 0.01f && a.At(xr + 1, y).y < 0.01f;
    }
    CHECK(leftNear && leftOnce && rightNear && rightOnce);
    const int xm = a.Col(0.0, 18);
    const int yTop = a.Row(3.0, 18);
    // the roof line, one pixel
    CHECK(a.At(xm, yTop).x > 0.99f && a.At(xm, yTop - 1).x < 0.01f && a.At(xm, yTop + 1).x < 0.01f);
    // the foot of the house, where the wall meets the ground (a turn of 90 degrees), has an inner edge within a pixel
    const int yFoot = a.Row(0.0, 18);
    float footEdge = 0.0f;
    for (int y = yFoot - 1; y <= yFoot + 1; ++y)
    {
        footEdge = std::max(footEdge, a.At(xm, y).y);
    }
    CHECK(footEdge > 0.99f);
    // the crate seen from above at a slant: the edge of its top and the foot of its face, and nothing on its face
    const int xc = a.Col(5.0, 10);
    float topEdge = 0.0f;
    float crateFoot = 0.0f;
    for (int y = a.Row(1.2, 10) - 4; y <= a.Row(1.2, 10) + 4; ++y)
    {
        topEdge = std::max(topEdge, std::max(a.At(xc, y).x, a.At(xc, y).y));
    }
    for (int y = a.Row(0.0, 10) - 1; y <= a.Row(0.0, 10) + 1; ++y)
    {
        crateFoot = std::max(crateFoot, a.At(xc, y).y);
    }
    CHECK(topEdge > 0.99f && crateFoot > 0.99f);
    // a pole of 10 cm at 14 m is two pixels wide: both of its sides are outlines
    const int yp = a.Row(2.5, 14);
    const int xp = a.Col(-5.95, 14);
    float pole = 0.0f;
    for (int x = xp - 4; x <= xp + 4; ++x)
    {
        pole = std::max(pole, a.At(x, yp).x);
    }
    CHECK(pole > 0.99f);
    // the depth to which the lines are made: the pixel of the outline knows its depth of view (for the fade)
    CHECK(Near(a.At(xl, a.Row(1.5, 18)).z, 18.0f, 0.5f));

    // ---- a change of slope in the ground: 12 and 20 degrees (the facets of the terrain) draw nothing, 50 and more do
    const double turns[] = {12.0, 20.0, 50.0, 60.0, 80.0};
    const bool wanted[] = {false, false, true, true, true};
    bool turnsRight = true;
    float half = 0.0f;
    for (int i = 0; i < 5; ++i)
    {
        static LineScene r;
        r.boxes.clear();
        r.wallZ = 1.0e6;
        r.rampZ = 25.0;
        r.rampDegrees = turns[i];
        r.Run(6.0f, 30.0f);
        const int join = r.Row(0.0, 25.0);
        float atJoin = 0.0f;
        for (int y = join - 3; y <= join + 3; ++y)
        {
            for (int x = 300; x < 340; ++x)
            {
                atJoin = std::max(atJoin, r.At(x, y).y);
            }
        }
        float onRamp = 0.0f;
        float unused = 0.0f;
        r.Largest(300, std::max(1, join - 40), 339, join - 6, unused, onRamp); // the ramp itself is a plane
        turnsRight = turnsRight && onRamp < 0.01f && (wanted[i] ? atJoin > 0.85f : atJoin < 0.01f);
        if (i == 2)
        {
            half = atJoin;
        }
    }
    CHECK(turnsRight);
    // 50 degrees is (nearly) full: the start of 30 degrees is for a turn that is seen across two pixels
    CHECK(half > 0.85f && half <= 1.0f);

    // ---- the distance: the inner edges fade out, the outlines thin
    CHECK(LineCreaseFade(10.0f, 40.0f, 80.0f) == 1.0f && LineCreaseFade(80.0f, 40.0f, 80.0f) == 0.0f);
    CHECK(LineCreaseFade(60.0f, 40.0f, 80.0f) > 0.0f && LineCreaseFade(60.0f, 40.0f, 80.0f) < 1.0f);
    CHECK(LineSilhouetteFade(50.0f, 80.0f, 0.5f) == 1.0f &&
          Near(LineSilhouetteFade(400.0f, 80.0f, 0.5f), 0.5f, 1.0e-6f));
    // never thinner than far_alpha
    CHECK(LineSilhouetteFade(1000.0f, 80.0f, 0.5f) == LineSilhouetteFade(400.0f, 80.0f, 0.5f));

    // ---- the width of a line: a pixel in the middle of a line is full, the ones beside it have what its width leaves
    CHECK(InkReach(0.0f, 1.0f) == 1.0f && InkReach(1.0f, 1.0f) == 0.0f && Near(InkReach(1.0f, 2.0f), 0.5f, 1.0e-6f));
    CHECK(InkReach(1.0f, 3.0f) == 1.0f && InkReach(2.0f, 3.0f) == 0.0f); // a width of 3: the pixel and one on each side
    const float3 anOutline(1.0f, 0.0f, 18.0f);
    const float3 anInner(0.0f, 1.0f, 18.0f);
    // the outline is wider than the inner edge
    CHECK(Near(LineCoverage(anOutline, 1.0f, 2.0f, 1.2f, 40.0f, 80.0f, 0.5f), 0.5f, 1.0e-6f));
    CHECK(Near(LineCoverage(anInner, 1.0f, 2.0f, 1.2f, 40.0f, 80.0f, 0.5f), 0.1f, 1.0e-6f));
    CHECK(LineCoverage(float3(0.0f, 0.0f, 18.0f), 0.0f, 2.0f, 1.2f, 40.0f, 80.0f, 0.5f) == 0.0f);
    // far away the outline is thin and the inner edge is gone
    CHECK(Near(LineCoverage(float3(1.0f, 0.0f, 3000.0f), 0.0f, 2.0f, 1.2f, 40.0f, 80.0f, 0.5f), 0.5f, 1.0e-6f));
    CHECK(LineCoverage(float3(0.0f, 1.0f, 3000.0f), 0.0f, 2.0f, 1.2f, 40.0f, 80.0f, 0.5f) == 0.0f);

    // ---- the colour: the line is a dark of the local colour and not black
    const float3 warmLine(0.027f, 0.016f, 0.011f); // A, linear
    const float3 sunnyWall(0.90f, 0.60f, 0.30f);
    const float3 ink = InkColor(warmLine, sunnyWall, 0.35f);
    CHECK(LuminanceOf(ink) < 0.5f * LuminanceOf(sunnyWall) && ink.x > ink.z);
    CHECK(LuminanceOf(ink) > LuminanceOf(warmLine)); // a dark of the local colour, not the colour of the line itself
    CHECK(Near3(InkColor(warmLine, sunnyWall, 0.0f), warmLine, 1.0e-6f));
    CHECK(Near3(LineComposite(sunnyWall, 0.0f, warmLine, 0.35f, 1.0f), sunnyWall, 1.0e-6f));
    CHECK(Near3(LineComposite(sunnyWall, 1.0f, warmLine, 0.35f, 1.0f), ink, 1.0e-6f));
    CHECK(Near3(LineComposite(sunnyWall, 1.0f, warmLine, 0.35f, 0.0f), sunnyWall, 1.0e-6f)); // amount 0: no line
    const float3 half50 = LineComposite(sunnyWall, 0.5f, warmLine, 0.35f, 1.0f);
    CHECK(Near3(half50, lerp(sunnyWall, ink, 0.5f), 1.0e-6f));
    // the blend of the pass (source.rgb + picture * (1 - source.a)) is the same line, for any picture, coverage, master
    const float3 pictures[] = {float3(0.9f, 0.6f, 0.3f), float3(0.05f, 0.08f, 0.2f), float3(0.0f, 0.0f, 0.0f),
                               float3(1.0f, 1.0f, 1.0f)};
    const float coverages[] = {0.0f, 0.1f, 0.5f, 1.0f};
    const float masters[] = {0.0f, 0.6f, 1.0f};
    bool blendIsLine = true;
    bool blendBounded = true;
    for (const float3& picture : pictures)
    {
        for (const float cover : coverages)
        {
            for (const float master : masters)
            {
                const float3 got = LineBlendColor(cover, warmLine, 0.35f, master) +
                                   picture * (1.0f - LineBlendAlpha(cover, 0.35f, master));
                const float3 want = LineComposite(picture, cover, warmLine, 0.35f, master);
                blendIsLine = blendIsLine && Near3(got, want, 1.0e-6f);
                const float alpha = LineBlendAlpha(cover, 0.35f, master);
                const float3 drawn = LineBlendColor(cover, warmLine, 0.35f, master);
                blendBounded = blendBounded && alpha >= 0.0f && alpha <= 1.0f && drawn.x >= 0.0f;
            }
        }
    }
    CHECK(blendIsLine && blendBounded);
    // no line: no change
    CHECK(LineBlendAlpha(0.0f, 0.35f, 1.0f) == 0.0f && LineBlendColor(0.0f, warmLine, 0.35f, 1.0f).x == 0.0f);

    // ---- the settings
    const dl::LineSettings d{};
    // off by default since 2026-12-10 (docs/DESIGN.md 6.10: the town has no outline); the pass and its maths are kept
    CHECK(d.amount == 0.0f && d.width == 2.0f && d.creaseWidth == 0.8f && d.silhouette == 10.0f && d.crease == 55.0f);
    CHECK(d.fadeNear == 18.0f && d.fadeFar == 45.0f && d.farAlpha == 0.3f && d.local == 0.55f);
    dl::LineSettings bad;
    bad.amount = 7.0f;
    bad.width = 0.0f;
    bad.creaseWidth = std::nanf("");
    bad.silhouette = -3.0f;
    bad.crease = 500.0f;
    bad.fadeNear = 300.0f;
    bad.fadeFar = 100.0f;
    bad.farAlpha = -1.0f;
    bad.local = 2.0f;
    const dl::LineSettings fixed = dl::Sanitize(bad);
    CHECK(fixed.amount == 1.0f && fixed.width == 0.5f && fixed.creaseWidth == d.creaseWidth);
    CHECK(fixed.silhouette == 2.0f);
    CHECK(fixed.crease == 80.0f && fixed.fadeNear == 300.0f && fixed.fadeFar >= fixed.fadeNear + 5.0f);
    CHECK(fixed.farAlpha == 0.0f && fixed.local == 1.0f);
    dl::Config c;
    c.ParseString("[lines]\nwidth = 3\ncrease = 42\nfade_far = 120\nlocal = abc\n");
    const dl::LineSettings r = dl::ReadLineSettings(c);
    CHECK(r.width == 3.0f && r.crease == 42.0f && r.fadeFar == 120.0f && r.local == d.local && r.amount == d.amount);
    // the shipped file says what the code defaults to: a number changed in one and not in the other would be a surprise
    dl::Config shipped;
    if (ShippedConfig(shipped))
    {
        const dl::LineSettings f = dl::ReadLineSettings(shipped);
        const float e = 1.0e-6f;
        CHECK(Near(f.amount, d.amount, e) && Near(f.width, d.width, e) && Near(f.creaseWidth, d.creaseWidth, e));
        CHECK(Near(f.silhouette, d.silhouette, e) && Near(f.crease, d.crease, e) && Near(f.fadeNear, d.fadeNear, e));
        CHECK(Near(f.fadeFar, d.fadeFar, e) && Near(f.farAlpha, d.farAlpha, e) && Near(f.local, d.local, e));
    }
    // the registers
    const dl::LineConstants a1 = dl::MakeLines(d, 0, 1.0f, 1.0f / static_cast<float>(a.tanY), 1080.0f, 0.1f, 600.0f);
    const dl::LineConstants b1 = dl::MakeLines(d, 1, 1.0f, 1.0f / static_cast<float>(a.tanY), 1080.0f, 0.1f, 600.0f);
    CHECK(a1.ink[0] > a1.ink[2] && b1.ink[2] > b1.ink[0]);              // A warm brown-black, B indigo-black
    CHECK(a1.ink[0] < 0.05f && a1.ink[1] < 0.05f && b1.ink[2] < 0.05f); // and dark, in linear light
    CHECK(Near(a1.depth[2], 2.0f * static_cast<float>(a.tanY) / 1080.0f, 1.0e-9f));
    CHECK(a1.depth[0] == 0.1f && a1.depth[1] == 600.0f);
    // the view ray of a pixel: tan of half the field of view up (from the projection) and across (wider on a wide one)
    CHECK(Near(a1.width[3], static_cast<float>(a.tanY), 1.0e-6f) && Near(a1.width[2], a1.width[3], 1.0e-6f));
    const float p11 = 1.0f / static_cast<float>(a.tanY);
    const dl::LineConstants wide = dl::MakeLines(d, 0, 1.0f, p11, 900.0f, 0.1f, 300.0f, p11 * 900.0f / 1600.0f);
    CHECK(Near(wide.width[2], static_cast<float>(a.tanY) * 1600.0f / 900.0f, 1.0e-5f) && wide.depth[1] == 300.0f);
    CHECK(Near(wide.width[3], static_cast<float>(a.tanY), 1.0e-6f)); // up is the same on any screen
    CHECK(Near(a1.levels[1], 1.0f - std::cos(55.0f * 3.14159265f / 180.0f), 1.0e-6f) && a1.levels[2] > a1.levels[1]);
    CHECK(a1.levels[0] == 10.0f && a1.levels[3] == d.amount && a1.width[0] == 2.0f && Near(a1.width[1], 0.8f, 1.0e-6f));
    // the plain view (style master 0): no line
    CHECK(dl::MakeLines(d, 0, 0.0f, 1.0f, 1080.0f, 0.1f, 600.0f).levels[3] == 0.0f);
    const dl::LineConstants tall = dl::MakeLines(d, 0, 1.0f, 1.0f, 2160.0f, 0.1f, 600.0f);
    const dl::LineConstants small = dl::MakeLines(d, 0, 1.0f, 1.0f, 540.0f, 0.1f, 600.0f);
    // pixels scale with the height of the picture, and never go below the setting
    CHECK(Near(tall.width[0], 4.0f, 1.0e-6f) && Near(small.width[0], 2.0f, 1.0e-6f));
    const dl::LineConstants shy = dl::MakeLines(d, 0, 1.0f, 1.0f, 1600.0f, 0.1f, 600.0f);
    CHECK(Near(shy.width[0], 2.0f * 1600.0f / 1080.0f, 1.0e-5f)); // 2560 x 1600 of the laptop
    // ---- the pass, with the registers of MakeLines, on the scene of the house: the line is on the pixel of the edge
    // and one pixel to each side of it (a width of 2), nowhere else, and nothing on a face or on the ground
    const float tanX = static_cast<float>(a.tanX);
    const dl::LineConstants pass =
        dl::MakeLines(d, 0, 1.0f, p11, static_cast<float>(LineScene::kH), static_cast<float>(LineScene::kNear),
                      static_cast<float>(LineScene::kFar), 1.0f / tanX);
    const int yMid = a.Row(1.5, 18);
    CHECK(Near(PassCoverage(a, pass, xl, yMid), 1.0f, 1.0e-6f));
    CHECK(Near(PassCoverage(a, pass, xl - 1, yMid), 0.5f, 1.0e-6f) &&
          Near(PassCoverage(a, pass, xl + 1, yMid), 0.5f, 1.0e-6f));
    CHECK(PassCoverage(a, pass, xl - 2, yMid) == 0.0f && PassCoverage(a, pass, xl + 2, yMid) == 0.0f);
    CHECK(PassCoverage(a, pass, a.Col(0.0, 18), yMid) == 0.0f); // the face of the house
    CHECK(PassCoverage(a, pass, 40, 300) == 0.0f);              // the ground
    // a screen of another height and shape gives the same lines, in its own pixels
    const dl::LineConstants other = dl::MakeLines(d, 0, 1.0f, p11, 1440.0f, 0.1f, 600.0f, 1.0f / tanX);
    CHECK(Near(other.depth[2], 2.0f / (p11 * 1440.0f), 1.0e-9f));
    CHECK(Near(other.width[0], 2.0f * 1440.0f / 1080.0f, 1.0e-5f));
}

} // namespace

void TestSky()
{
    // a sweep of rays round the sky at one altitude: the share of them that meets a cloud, or a star
    const auto ray = [](float altitude, float around)
    {
        const float flat = std::sqrt(std::max(0.0f, 1.0f - altitude * altitude));
        return float3(flat * std::cos(around), altitude, flat * std::sin(around));
    };
    const auto cloudShare = [&](float altitude)
    {
        float sum = 0.0f;
        for (int i = 0; i < 720; ++i)
        {
            sum += SkyCloudCover(ray(altitude, 0.00873f * static_cast<float>(i)), 40.0f);
        }
        return sum / 720.0f;
    };
    // nothing under the horizon, more cloud low than overhead (banks of cloud, an open sky above), and some of both
    CHECK(SkyCloudCover(float3(0.6f, -0.2f, 0.77f), 3.0f) == 0.0f);
    const float low = cloudShare(0.12f);
    const float high = cloudShare(0.85f);
    std::printf("sky: cloud over the horizon %.2f, overhead %.2f\n", static_cast<double>(low), static_cast<double>(high));
    CHECK(low > high && low > 0.15f && low < 0.9f && high < 0.4f);
    // the light of a cloud is in its steps (0.35 shade .. 1 lit), and a sky with no cloud is left as it was
    float darkest = 1.0f;
    float brightest = 0.0f;
    const float3 sun = normalize(float3(-0.77f, 0.25f, -0.64f));
    for (int i = 0; i < 720; ++i)
    {
        const float lit = SkyCloudLight(ray(0.2f, 0.00873f * static_cast<float>(i)), sun, 40.0f);
        darkest = std::min(darkest, lit);
        brightest = std::max(brightest, lit);
    }
    CHECK(darkest >= 0.35f - 1.0e-5f && brightest <= 1.0f + 1.0e-5f && brightest - darkest > 0.3f);
    const float3 sky(0.2f, 0.3f, 0.5f);
    const float3 same = SkyCloudPaint(sky, ray(0.3f, 1.0f), 0.0f, 1.0f, float3(1.0f, 0.9f, 0.7f), float3(0.3f, 0.3f, 0.4f),
                                      float3(0.6f, 0.5f, 0.5f), 1.0f, 1.0f);
    CHECK(same.x == sky.x && same.y == sky.y && same.z == sky.z);
    // the stars: none under the horizon or at it, a few in a hundred rays above, each a pixel or two (a ray half a
    // degree from a lit one is dark)
    const float pixel = 0.0015f;
    CHECK(SkyStars(float3(0.0f, -0.3f, 0.95f), pixel, 1.0f) == 0.0f && SkyStars(ray(0.01f, 0.5f), pixel, 1.0f) == 0.0f);
    int lit = 0;
    int samples = 0;
    int wide = 0;
    for (int a = 0; a < 60; ++a)
    {
        for (int i = 0; i < 400; ++i)
        {
            const float altitude = 0.35f + 0.01f * static_cast<float>(a);
            const float around = 0.0157f * static_cast<float>(i);
            ++samples;
            if (SkyStars(ray(altitude, around), pixel, 1.0f) > 0.0f)
            {
                ++lit;
                wide += SkyStars(ray(altitude + 0.009f, around), pixel, 1.0f) > 0.0f ? 1 : 0;
            }
        }
    }
    const float share = static_cast<float>(lit) / static_cast<float>(samples);
    std::printf("sky: stars on %.3f of the rays\n", static_cast<double>(share));
    CHECK(share > 0.0005f && share < 0.05f && wide * 4 < lit + 4);
    // a falling star only in the first 0.8 s of a period of 6 s, and in some period somewhere in the sky
    bool seen = false;
    bool late = false;
    for (int period = 0; period < 30 && !seen; ++period)
    {
        for (int i = 0; i < 4000 && !seen; ++i)
        {
            const float3 r = ray(0.3f + 0.6f * static_cast<float>(i % 40) / 40.0f, 0.0628f * static_cast<float>(i / 40));
            seen = SkyFallingStar(r, 0.02f, 6.0f * static_cast<float>(period) + 0.4f) > 0.0f;
            late = late || SkyFallingStar(r, 0.02f, 6.0f * static_cast<float>(period) + 3.0f) > 0.0f;
        }
    }
    CHECK(seen && !late);
    // the banks over the horizon (noise, no balls): none under it, nearly all of the ring covered just over it, none over their
    // highest top; their light soft from shade to lit, with both ends seen
    CHECK(SkyBank(float3(0.5f, -0.1f, 0.86f), sun, 4.5f, 0.24f, 17.0f).x == 0.0f);
    float foot = 0.0f;
    float over = 0.0f;
    float bankDark = 1.0f;
    float bankBright = 0.0f;
    for (int i = 0; i < 720; ++i)
    {
        const float around = 0.00873f * static_cast<float>(i);
        foot += SkyBank(ray(0.01f, around), sun, 4.5f, 0.24f, 17.0f).x / 720.0f;
        over += SkyBank(ray(0.3f, around), sun, 4.5f, 0.24f, 17.0f).x / 720.0f;
        for (int a = 0; a < 12; ++a)
        {
            const float3 b = SkyBank(ray(0.01f + 0.02f * static_cast<float>(a), around), sun, 4.5f, 0.24f, 17.0f);
            if (b.x > 0.5f)
            {
                bankDark = std::min(bankDark, b.y);
                bankBright = std::max(bankBright, b.y);
            }
        }
    }
    std::printf("sky: banks cover %.2f of the foot of the sky, %.2f at 17 degrees; light %.2f .. %.2f\n", static_cast<double>(foot),
                static_cast<double>(over), static_cast<double>(bankDark), static_cast<double>(bankBright));
    CHECK(foot > 0.8f && over == 0.0f);
    CHECK(bankDark >= 0.0f && bankBright <= 1.0f && bankBright - bankDark > 0.4f);
    // the Milky Way: none under the horizon, brighter on its band than at its pole
    CHECK(length(SkyMilkyWay(float3(0.3f, -0.2f, 0.93f), pixel, 1.0f)) == 0.0f);
    const float3 galaxy = normalize(float3(0.42f, 0.38f, -0.82f));
    const float3 onBand = normalize(float3(0.0f, 1.0f, 0.0f) - galaxy * galaxy.y); // the highest point of its great circle
    const float3 offBand = galaxy;                                                    // its pole, 90 degrees from the band
    const float3 bandLight = SkyMilkyWay(onBand, 0.01f, 1.0f);
    const float3 awayLight = SkyMilkyWay(offBand, 0.01f, 1.0f);
    CHECK(std::abs(dot(onBand, galaxy)) < 1.0e-4f && onBand.y > 0.3f && offBand.y > 0.3f);
    CHECK(bandLight.x + bandLight.y + bandLight.z > 2.0f * (awayLight.x + awayLight.y + awayLight.z) + 0.02f);
    // the keys of [lighting] (the stars of B, the clouds of each moment), a value too large pulled in
    dl::Config c;
    c.ParseString("[lighting]\nstars_b = 0.4\nsky_clouds_a = 0.5\nsky_clouds_b = 7\nsea_a = 1.5\nsea_b = -1\n");
    const dl::LightingSettings read = dl::ReadLightingSettings(c);
    CHECK(read.starsB == 0.4f && read.skyCloudsA == 0.5f && read.skyCloudsB == 1.0f); // 7 is pulled in to 1
    CHECK(read.seaA == 1.5f && read.seaB == 0.0f);                                     // -1 is pulled in to 0
    CHECK(dl::LightingSettings{}.seaA > dl::LightingSettings{}.seaB); // the long swell of A, the calm of B (6.6)
}

// 13. the reflections in the water (6.6)
void TestReflect()
{
    CHECK(SSR_NEAR == dl::kNearPlane && SSR_FAR == dl::kFarPlane);
    // the depth of the depth buffer back to metres: the perspective of Projection.h, undone, at the near plane, 7 m and
    // the far plane
    const float n = dl::kNearPlane;
    const float f = dl::kFarPlane;
    const float distances[3] = {n, 7.0f, f};
    for (const float z : distances)
    {
        const float d = f / (f - n) - f * n / ((f - n) * z);
        CHECK(std::abs(SsrLinearDepth(d) - z) < z * 1.0e-3f);
    }
    // the walk: its first step a hand's breadth, its reach past the far half of the view (where the fog is thick), and
    // no step longer than what SsrThickness takes a thing to be
    float reach = 0.0f;
    bool thickEnough = true;
    for (int i = 0; i < SSR_STEPS; ++i)
    {
        reach += SsrStep(i);
        thickEnough = thickEnough && SsrThickness(SsrStep(i)) >= SsrStep(i);
    }
    std::printf("reflect: %d steps from %.2f m reach %.0f m, the last %.1f m long\n", SSR_STEPS,
                static_cast<double>(SsrStep(0)), static_cast<double>(reach), static_cast<double>(SsrStep(SSR_STEPS - 1)));
    CHECK(SsrStep(0) <= 0.2f && reach > 0.5f * dl::kFarPlane && thickEnough);
    // the edge of the screen: nothing there, all of it inside
    CHECK(SsrEdgeFade(0.0f, 0.5f) == 0.0f && SsrEdgeFade(0.5f, 1.0f) == 0.0f && SsrEdgeFade(0.5f, 0.5f) == 1.0f);
    CHECK(SsrEdgeFade(0.05f, 0.5f) > 0.0f && SsrEdgeFade(0.05f, 0.5f) < 1.0f);
    // the shore: foam at the edge of the water, none past its reach, none where the copy shows nothing behind the water, and
    // never more than whole
    CHECK(ShoreFoam(0.02f, 0.5f, 0.0f) > 0.5f && ShoreFoam(SHORE_REACH, 0.5f, 0.0f) == 0.0f && ShoreFoam(-1.0f, 0.5f, 0.0f) == 0.0f);
    bool bounded = true;
    for (int i = 0; i < 64; ++i)
    {
        const float foam = ShoreFoam(0.01f * static_cast<float>(i), 0.37f * static_cast<float>(i % 3), 0.1f * static_cast<float>(i));
        bounded = bounded && foam >= 0.0f && foam <= 1.0f;
    }
    CHECK(bounded);

    // the glitter of the sun on the water (DESIGN 6.6, 6.10): 1 where the facet is the mirror of the light, falling as it tilts,
    // wider with a larger spread, nothing from a light under the horizon
    const float3 up(0.0f, 1.0f, 0.0f);
    const float3 sun = normalize(float3(0.0f, 0.25f, 1.0f));
    const float3 mirrorEye = normalize(float3(0.0f, 0.25f, -1.0f)); // the eye where the flat water mirrors the sun
    const float3 sideEye = normalize(float3(0.6f, 0.25f, -1.0f));
    CHECK(std::abs(GlintPath(up, sun, mirrorEye, 0.02f) - 1.0f) < 1.0e-4f);
    CHECK(GlintPath(up, sun, sideEye, 0.02f) < GlintPath(up, sun, mirrorEye, 0.02f));
    CHECK(GlintPath(up, sun, sideEye, 0.06f) > GlintPath(up, sun, sideEye, 0.01f));
    CHECK(GlintPath(up, float3(0.0f, -0.2f, 0.98f), mirrorEye, 0.02f) == 0.0f);
    // its sparks: about as many cells flash as the path says (here a path of 0.3 in a full breath)
    int lit = 0;
    for (int i = 0; i < 1000; ++i)
    {
        lit += GlintSpark(0.3f, (static_cast<float>(i) + 0.5f) / 1000.0f, 1.0f) > 0.5f ? 1 : 0;
    }
    CHECK(lit > 220 && lit < 300);
    CHECK(GlintSpark(0.0f, 0.0f, 1.0f) == 0.0f && GlintSpark(1.0f, 0.5f, 1.0f) == 1.0f);
    // a lamp's streak: 1 on the reflected ray, longer up and down than across, none behind or under the water
    const float3 ray = normalize(float3(0.0f, 0.2f, 1.0f));
    const float3 higher = normalize(float3(0.0f, 0.26f, 1.0f));
    const float3 aside = normalize(float3(0.06f, 0.2f, 1.0f));
    CHECK(std::abs(LampStreak(ray, ray, STREAK_ACROSS, STREAK_ALONG) - 1.0f) < 1.0e-4f);
    CHECK(LampStreak(ray, higher, STREAK_ACROSS, STREAK_ALONG) > LampStreak(ray, aside, STREAK_ACROSS, STREAK_ALONG));
    CHECK(LampStreak(ray, float3(0.0f, 0.2f, -0.98f), STREAK_ACROSS, STREAK_ALONG) == 0.0f);
    CHECK(LampStreak(ray, float3(0.0f, -0.2f, 0.98f), STREAK_ACROSS, STREAK_ALONG) == 0.0f);
    // the moon lowered for the water keeps its bearing and takes the height asked; 0 leaves it as it is
    const float3 moon(-0.30f, 0.80f, -0.52f);
    const float3 low = WaterLightDirection(moon, 0.3f);
    CHECK(std::abs(low.y - 0.3f) < 1.0e-5f && std::abs(length(low) - 1.0f) < 1.0e-4f);
    CHECK(std::abs(low.x / low.z - moon.x / moon.z) < 1.0e-4f && low.x < 0.0f);
    CHECK(WaterLightDirection(moon, 0.0f).y == moon.y);
    // the keys of [lighting] that feed it, a value too large pulled in
    dl::Config c;
    c.ParseString("[lighting]\nglint_a = 2\nglint_b = 9\nwater_lamps_b = 1.5\nwater_moon = 3\nglint_spread = 0.04\n");
    const dl::LightingSettings read = dl::ReadLightingSettings(c);
    CHECK(read.glintA == 2.0f && read.glintB == 8.0f && read.waterLampsB == 1.5f);
    CHECK(read.waterMoon == 1.0f && read.glintSpread == 0.04f);
}

int main()
{
    TestLamp();
    TestSun();
    TestSurface();
    TestGrade();
    TestLastPass();
    TestBloom();
    TestSettings();
    TestLook();
    TestHighlight();
    TestRainMaths();
    TestRainWet();
    TestRainWater();
    TestRainSettings();
    TestLines();
    TestSky();
    TestReflect();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
