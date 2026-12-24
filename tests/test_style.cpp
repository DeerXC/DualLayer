// test_style.cpp - tests of the style of the light (no window, no GPU): the functions of shaders/lighting.hlsli under
// "the style of the light" (through a stand-in for the vector types of HLSL: tests/hlsl_shim.h) and the numbers that
// feed them (src/render/LightingSettings.h: MakeStyle, the keys of [lighting]; src/render/LightingSet.h: the four sets
// of light of [light.*]).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_style.cpp src/core/Config.cpp -o test_style
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only style
// What is checked:
//   2. the sun: the hard steps (three tones, the ends, only rising, flat inside a tone, the width of an edge), the
//      clouds (the range, the amount, the
//      drift, the share of the sky they cover, the same value along a ray of light), the rim (none on a floor, none
//      seen squarely, more at the edge)
//   3. a surface: the plain sum when the style is 0; the sky light from the sky's zenith (SkyLightOf); the rim of the stone is a
//      third of the rim of the rest; the painted stone (identity at 0, a bounded change, damp darker and cooler); the
//      lean of the sky at the horizon to the hue of the far distance
//   4. the grade: identity when neutral, the contrast keeps the middle grey, the corners, no negative colour, the
//      saturation
//   5. the settings: the defaults, nonsense pulled in, the keys of the config, MakeStyle (plain = zeros, the master,
//      the shafts need the shadows, the evening and the night differ); the four sets of light: every section there and
//      read, every value in its range, noon brighter than the evening and the clear night darker, a colour as "#RRGGBB"
//      or three numbers, nonsense pulled in, the layer's set and the names of --light
//   4b. the tone-mapped resolve of a pixel's samples (KarisWeight): a flat colour unchanged, a lamp over a dark roof nearer the
//      roof than the plain mean
//   4c. the blue of the night (NightBlue): none by day, the brightness kept, bare stone under the moon in the ultramarine of 6.11,
//      stone under a lamp as it was (TestNightBlue)
//   9. a very bright light (a lamp on a pale ground) is pulled toward the grey of its own brightness by
//      StyleGrade, so that it is not one flat orange whatever its brightness
//   6. the look of docs/DESIGN.md 6.1 and 6.2, with the settings and the sets of light that config/default.ini really
//      has: the evening in three tones (sunny wall, ground, shadow) with a cool shadow; the storm night with its open
//      ground not pale, its route readable in the moon alone and its deepest dark not below L* 12; the distance of the
//      evening lavender and pale (the fog in the colour of the sky at the horizon); the horizon of the sky of
//      each is the colour its far land goes toward; the six walls of the plain houses (DESIGN 6.12)
//      apart side by side in every set of light, their hues spread and the mood of each set kept on them (TestHouseWalls);
//      the clear night's moonlit ground in its ultramarine, the walls upright beside it in their own hues (TestMoonlitGround)
//   8. the sky: its horizon leans to the hue that the far land fades to (LeanToHue, StyleSky), none overhead, none in
//      the plain view
//  10. the rain of the storm night (6.11): shaders/rain.hlsli as C++ (the drops that live in the world: their number, place, fall and
//      thickness on the screen, the light of the lamps, the shelter of the moon; the dry circle; the wet look; the sky under
//      cloud; the light of a lamp on a drop within a few metres, far rain going into the fog, the rain thinned from the
//      air), the keys of [rain], the registers of the drops pass and
//      the look of the storm night in the rain against the numbers of 6.10 (the ground, the shadow, the deepest dark, the horizon)
//  11. the sea and the halos in the rain (6.11): no glint of the moon under cloud (the evening is as it was), the halos 30%
//      stronger in the wet
//  12. the sky of the look (6.3, 6.11): shaders/sky.hlsli as C++: the heaps of the day whole inside their cells, smooth from pixel to
//      pixel, low in the sky, each lit on top and in shade below, the outline and the rim cut one pixel wide and the rim a few pixels
//      wide on the sun's side only; a sky with no cloud left as it was, no star under the horizon, the stars a few in a hundred
//      pixels and only a pixel or two wide, the falling star only in its short run, and the keys of [lighting] that feed it
//  13. the reflections in the water (6.6): shaders/reflect.hlsli as C++: its near and far planes those of Planes.h,
//      its depth the inverse of the perspective, a walk that reaches past the fog with fine first steps, a thickness
//      that a step cannot jump over, and no reflection at the edge of the screen; the light on the water: the Beckmann lobe
//      weighing 1, the masking, Fresnel at grazing and steep views (less than whole over a rough sea), the two painted steps, a low
//      sun's path long toward the quay and 1.5 sun widths across, a pool from the lighthouse, and the keys of the sets that feed it
//  14. the glowing sea (6.6): shaders/seaglow.hlsli and render/SeaEnergy.h as C++: the keys sea_glow (the clear night only),
//      sea_glow_colour (the hue of #A7F8FE) and sea_glow_fade; the energy falling by e over the fade whatever the frame rate, the
//      window in whole texels; the stamps' brightness log-normal, the coast flashing as crests break and dark between, the line of
//      breaking moving along the coast, the open sea mostly dark with few faint flashes, the feet in the water; the ramp deep blue,
//      cyan, the white-cyan core only at a high energy, no light without energy, the grain's mean 1, the flash on a post fading by
//      the same fade, the light thrown on a wall
//  15. the waves of the sea (6.6): shaders/seawaves.hlsli as C++: the swell of each set (gentle, the storm night the roughest),
//      the grid's cells in sync, the normal that of the moved surface, the crests arcs along a front and narrow across it, few
//      on the open sea and none far away, the waves of the coast running in; the roughness (the drawn and the left-out slope variance
//      the same sum at every footprint), the ripples round the wind (its gain, the slopes across it a small share, a lamp seen along
//      it narrower) and calmer by the coast, the body (light seen steeply, the bed through shallow water, no seam over the level bed) and
//      the sea's colours of each set (6.6 by day, 6.11's ranges at night)
//  16. the joints of the quay's paving (7.13): shaders/quayjoints.hlsli as C++: the face that of the map tool, a line of the joint's width
//      near the eye, the same mean tone at every footprint, flat from far away (TestQuayJoints)
// Returns 1 when a check fails.

#include "check.h"
#include "render/BloomSettings.h"
#include "render/Grade.h"
#include "render/LightingSet.h"
#include "render/LightingSettings.h"
#include "render/MeshData.h"
#include "render/Planes.h"
#include "render/RainSettings.h"
#include "render/SeaEnergy.h"
#include "render/SkyMap.h"
#include "render/SmaaSettings.h"
#include "scene/Town.h"
#include "scene/TownEffects.h"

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
#include "../shaders/rain.hlsli"
#include "../shaders/sky.hlsli"
#include "../shaders/reflect.hlsli"
#include "../shaders/seawaves.hlsli"
#include "../shaders/surge.hlsli"
#include "../shaders/seaglow.hlsli"
#include "../shaders/quayjoints.hlsli"

#include "hlsl_shim_end.h"

// the two tables of SMAA as the game uploads them (render/Smaa.cpp)
#include "../third_party/smaa/AreaTex.h"
#include "../third_party/smaa/SearchTex.h"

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
    s.farTint = float3(1.0f, 1.0f, 1.0f);
    s.shaftSteps = 8.0f;
    s.toonSteps = kSteps; // the shape of the steps (inert while toon is 0)
    return s;
}

// a x b (the shim of HLSL has no cross)
float3 Cross(const float3& a, const float3& b)
{
    return float3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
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

// The set of light `index` (dl::kLightNoon .. kLightClear) as config/default.ini has it; the plain set of the struct when
// the file is not found (the tests that need it check that it is: TestLook, TestLightingSets).
dl::LightingSet ShippedSet(int index)
{
    dl::Config c;
    return ShippedConfig(c) ? dl::ReadLightingSet(c, index) : dl::LightingSet{};
}

// the style of the set of light `look` with the settings `set`, as the shader reads it for a flat face
StyleParams StyleOf(const dl::LightingSettings& set, const dl::LightingSet& look)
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

// the light `c` after the blue of the night of the set `look` (shaders/surface.hlsli), where no lamp is near: as it is by day
float3 NightOf(const dl::LightingSettings& set, const dl::LightingSet& look, const float3& c)
{
    const dl::StyleConstants s = dl::MakeStyle(set, look, false);
    return NightBlue(c, float3(s.night[0], s.night[1], s.night[2]), set.nightDim, s.night[3]);
}

// a style with every part on (the look of the evening at full strength)
StyleParams Full()
{
    return StyleOf(dl::LightingSettings{}, ShippedSet(dl::kLightEvening));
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
    // the analytic anti-aliasing of a cut (AAStep): given the change of its input over one pixel as the width, the rise takes one
    // pixel, half way at the cut; along a row of pixels whose input grows by that much a pixel, at most one pixel lies between 0 and 1
    // wherever the cut falls; a width of 0 is a hard step
    CHECK(AAStep(0.5f, 0.45f, 0.1f) == 0.0f && Near(AAStep(0.5f, 0.5f, 0.1f), 0.5f, 1.0e-6f) && AAStep(0.5f, 0.55f, 0.1f) == 1.0f);
    CHECK(AAStep(0.5f, 0.4999f, 0.0f) == 0.0f && AAStep(0.5f, 0.5001f, 0.0f) == 1.0f);
    bool onePixel = true;
    for (int shift = 0; shift < 10; ++shift)
    {
        const float perPixel = 0.013f;
        int between = 0;
        for (int i = 0; i < 100; ++i)
        {
            const float v = AAStep(0.5f, 0.0013f * static_cast<float>(shift) + perPixel * static_cast<float>(i), perPixel);
            between += v > 1.0e-4f && v < 1.0f - 1.0e-4f ? 1 : 0;
        }
        onePixel = onePixel && between <= 1;
    }
    CHECK(onePixel);

    // the occlusion of the hand-made town in three flat tones (DESIGN 6.12: 2 to 3 steps on each face, a soft shadow under the
    // eaves): each value is rounded to the nearest of 1, the middle tone and the deep one, the cuts halfway between them
    const dl::LightingSettings occ{};
    const float mid = occ.occlusionMiddle, deep = occ.occlusionDeep, edge = occ.occlusionEdge;
    CHECK(deep > 0.3f && deep + 0.15f < mid && mid + 0.15f < 1.0f && edge > 0.0f && edge < mid - deep); // three tones apart, each wider than the cut beside it
    CHECK(OcclusionSteps(0.97f, mid, deep, edge) == 1.0f && OcclusionSteps(1.0f, mid, deep, edge) == 1.0f);
    CHECK(Near(OcclusionSteps(mid + 0.02f, mid, deep, edge), mid, 1.0e-6f) && Near(OcclusionSteps(mid - 0.02f, mid, deep, edge), mid, 1.0e-6f));
    CHECK(Near(OcclusionSteps(deep - 0.1f, mid, deep, edge), deep, 1.0e-6f) && Near(OcclusionSteps(0.0f, mid, deep, edge), deep, 1.0e-6f));
    bool occRising = true;
    int tones = 0, run = 0;
    float before = OcclusionSteps(0.0f, mid, deep, edge);
    for (int i = 1; i <= 1000; ++i)
    {
        const float v = OcclusionSteps(0.001f * static_cast<float>(i), mid, deep, edge);
        occRising = occRising && v >= before - 1.0e-6f;
        run = std::fabs(v - before) < 1.0e-7f ? run + 1 : 0; // a flat run of 0.02 of the map or more is a tone
        tones += run == 20 ? 1 : 0;
        before = v;
    }
    CHECK(occRising && tones == 3); // only rising, and three flat runs: 2 to 3 steps on a face
    CHECK(OcclusionSteps(0.42f, 0.0f, 0.0f, edge) == 0.42f); // no tones: the map as it is

    // the clouds
    const float3 up(-0.3f, 0.8f, -0.5f); // the moon of the storm night: steep, the light never below 0.3 of vertical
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
    // ... and no step where one cell of their noise meets the next: the corner the two share is one number, though its place, reached as the
    // next corner of one cell and added up in the other order (what the shader compiler makes of it), would give the hash another one
    int torn = 0;
    bool whole = true;
    for (int i = -12; i <= 12; ++i)
    {
        for (int j = -12; j <= 12; ++j)
        {
            const float x = static_cast<float>(i);
            const float z = static_cast<float>(j) + 0.4f;
            whole = whole && Near(CloudNoiseExact(x - 1.0e-4f, z), CloudNoiseExact(x + 1.0e-4f, z), 1.0e-3f) &&
                    Near(CloudNoiseExact(z, x - 1.0e-4f), CloudNoiseExact(z, x + 1.0e-4f), 1.0e-3f);
            const float turn = (x - 1.0f) * 127.1f + (static_cast<float>(j) * 311.7f + 127.1f);
            torn += std::fabs(frac(std::sin(turn) * 43758.5453f) - Hash21Exact(x, static_cast<float>(j))) > 0.05f ? 1 : 0;
        }
    }
    CHECK(whole && torn > 100);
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

    // the contact shadow under the feet (ContactShade): all of the strength at the feet, none past the radius, only
    // falling outward, none on a wall or a wall's height away, and stretched away from the light with its near end kept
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
    CHECK(ContactShade(float3(0.1f, -0.6f, 0), 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f) == 0.0f); // in the air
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

    // the sky light (6.3, 6.10): the shade takes the sky's zenith as it is, times the strength (no fill of its own);
    // the bounce from below keeps its own level
    const float3 shade = StyleShade(albedo, n, toSun, v, sky, none, 0.0f, 0.0f, 0.0f, none, none, 1.0f, Neutral());
    CHECK(Near3(shade, albedo * sky, 1.0e-6f)); // no sun: the sky light alone
    const float zenith[3] = {0.2f, 0.1f, 0.6f}, bounce[3] = {0.03f, 0.02f, 0.04f};
    const dl::SkyLightColours fromSky = dl::SkyLightOf(zenith, bounce, 0.5f, 1.0f, 1.0f);
    CHECK(Near(fromSky.up[2], 0.3f, 1.0e-6f) && Near(fromSky.up[0], 0.1f, 1.0e-6f) && Near(fromSky.down[1], 0.02f, 1.0e-6f));
    // a hue of 0 keeps the zenith's luminance in a grey, a half goes half way to it; the bounce is left as it is
    const dl::SkyLightColours greySky = dl::SkyLightOf(zenith, bounce, 0.5f, 0.0f, 1.0f);
    const float lum = 0.5f * (0.2126f * zenith[0] + 0.7152f * zenith[1] + 0.0722f * zenith[2]);
    CHECK(Near(greySky.up[0], lum, 1.0e-6f) && Near(greySky.up[1], lum, 1.0e-6f) && Near(greySky.up[2], lum, 1.0e-6f));
    const dl::SkyLightColours half = dl::SkyLightOf(zenith, bounce, 0.5f, 0.5f, 1.0f);
    CHECK(Near(half.up[2], 0.5f * (0.3f + lum), 1.0e-6f) && Near(half.down[1], 0.02f, 1.0e-6f));
    // the face that looks straight up has a hue of its own: here the whole zenith while the upright face has none of it
    CHECK(Near(greySky.flat[2], 0.3f, 1.0e-6f) && Near(greySky.flat[0], 0.1f, 1.0e-6f));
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
    for (int i = 0; i < 3000; ++i)
    {
        const float3 p(1.7f * static_cast<float>(i), 0.9f * static_cast<float>(i % 40),
                       2.3f * static_cast<float>(i % 97));
        const float3 a = PaintAlbedo(float3(0.5f, 0.5f, 0.5f), p, (i % 2) != 0 ? float3(0, 1, 0) : wallN, 0.0f, paint);
        minV = std::min(minV, a.y);
        maxV = std::max(maxV, a.y);
    }
    CHECK(minV >= 0.5f * 0.80f - 1.0e-5f && maxV <= 0.5f * 1.14f + 1.0e-5f);
    CHECK(maxV - minV > 0.04f); // the blotches can be seen
    StyleParams damp = Neutral();
    damp.damp = 1.0f;
    const float3 wet = PaintAlbedo(albedo, float3(3, 4, 5), wallN, 1.0f, damp);
    CHECK(wet.x < albedo.x && wet.y < albedo.y && wet.z < albedo.z &&
          wet.z / wet.x > albedo.z / albedo.x);                                             // darker and cooler
    CHECK(Near3(PaintAlbedo(albedo, float3(3, 4, 5), wallN, 0.0f, damp), albedo, 1.0e-6f)); // dry: as it was

    // the lean of the sky
    StyleParams haze = Neutral();
    haze.farTint = float3(0.8f, 0.9f, 1.2f);
    haze.farAmount = 1.0f;
    const float3 base(0.8f, 0.7f, 0.6f);
    const float3 grey(0.2126f, 0.7152f, 0.0722f);
    // the sky (6.10, S3c): the lean of the far distance, strongest at the horizon, none overhead, none when the
    // style is off
    CHECK(Near3(LeanToHue(base, haze.farTint, 0.0f), base, 0.0f));
    const float3 leant = LeanToHue(base, haze.farTint, 1.0f);
    CHECK(Near(dot(leant, grey), dot(base, grey), 1.0e-5f) &&
          Near(leant.z / leant.x, haze.farTint.z / haze.farTint.x, 1.0e-5f));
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
    // at the horizon the sky has the hue of farTint whole, and below it
    CHECK(Near3(StyleSky(base, 0.0f, haze), leant, 1.0e-6f) && Near3(StyleSky(base, -0.5f, haze), leant, 1.0e-6f));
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

    // the full style of the evening on a mid-tone: every number finite and the picture not blown out or black
    const StyleParams full = Full();
    const float3 shaded = StyleGrade(float3(0.4f, 0.3f, 0.2f), full, 0.3f, 0.2f);
    CHECK(std::isfinite(shaded.x) && shaded.x > 0.05f && shaded.x < 2.0f && shaded.z > 0.0f);
}

// ---- 5. the settings

// The last pass (render/Grade.h, shaders/post.hlsl): it carries the same numbers that the grade of each colour used to read
// from cbuffer Frame, for the sets of the two pictures (the evening and the night), and the plain view gives the plain
// grade.
void TestLastPass()
{
    dl::LightingSettings s;
    s.exposure = 1.3f;
    s.knee = 0.7f;
    const dl::LightingSet evening = ShippedSet(dl::kLightEvening);
    const dl::LightingSet night = ShippedSet(dl::kLightNight);
    const dl::GradeConstants g = dl::MakeGrade(s, evening, night, false);
    const dl::LightingSet* sets[2] = {&evening, &night};
    bool same = true;
    for (int i = 0; i < 2; ++i)
    {
        const dl::StyleConstants style = dl::MakeStyle(s, *sets[i], false);
        const float(*m)[4] = &g.moment[i * 2];
        same = same && m[0][0] == 1.3f && m[0][1] == 0.7f && m[0][2] == style.misc[2] && m[0][3] == style.grade2[2];
        same = same && m[1][0] == style.grade2[3] && m[1][1] == style.more[1];
    }
    CHECK(same);
    CHECK(g.moment[0][2] != g.moment[2][2] || g.moment[1][0] != g.moment[3][0]); // the two sets are graded apart
    CHECK(g.screen[0] > 0.0f && g.screen[0] < 1.0f / 255.0f);                     // the dither is under a step

    // the plain view (key L): no style, so the grade is the exposure and the shoulder alone
    const dl::GradeConstants plain = dl::MakeGrade(s, evening, night, true);
    bool flat = true;
    for (int layer = 0; layer < 2; ++layer) // the evening, the storm night
    {
        const float(*m)[4] = &plain.moment[layer * 2];
        flat = flat && m[0][2] == 1.0f && m[0][3] == 1.0f && m[1][0] == 0.0f && m[1][1] == 0.0f;
    }
    CHECK(flat);

    // a value out of range is pulled in, as for the frame
    dl::LightingSettings wild;
    wild.exposure = 50.0f;
    wild.knee = -1.0f;
    const dl::GradeConstants w = dl::MakeGrade(wild, evening, night, false);
    CHECK(w.moment[0][0] == 4.0f && w.moment[2][1] == 0.3f);
}

// The numbers of the bloom (render/BloomSettings.h): read from [bloom], pulled into range, off in the plain view, and a strength
// that does not change with the radius (the levels added up are divided by their weights).
void TestBloom()
{
    dl::Config c;
    c.ParseString("[bloom]\nstrength = 0.6\nknee = 0.4\nradius = 0.8\ntint = 0.3\n");
    const dl::BloomSettings s = dl::ReadBloomSettings(c);
    CHECK(s.strength == 0.6f && s.knee == 0.4f && s.radius == 0.8f && s.tint == 0.3f);

    dl::BloomSettings wild;
    wild.strength = 9.0f;
    wild.knee = -1.0f;
    wild.radius = std::numeric_limits<float>::quiet_NaN();
    const dl::BloomSettings fixed = dl::Sanitize(wild);
    CHECK(fixed.strength == 2.0f && fixed.knee == 0.0f && fixed.radius == dl::BloomSettings{}.radius);

    // the threshold and the hue are each picture's set of light
    dl::LightingSet sun;
    sun.bloomThreshold = 0.9f;
    sun.sunColour[0] = 1.0f;
    sun.sunColour[1] = 0.6f;
    sun.sunColour[2] = 0.4f;
    dl::LightingSet moon;
    moon.bloomThreshold = 0.2f;
    moon.sunColour[0] = 0.5f;
    moon.sunColour[1] = 0.6f;
    moon.sunColour[2] = 0.9f;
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

// The tone-mapped resolve of the samples of a pixel (shaders/post.hlsl PSResolveColour, shaders/lighting.hlsli KarisWeight): the
// samples averaged with the weights 1 / (1 + luminance after the exposure).
float3 ResolveOf(const std::vector<float3>& samples, float exposure)
{
    float3 sum(0.0f, 0.0f, 0.0f);
    float weights = 0.0f;
    for (const float3& c : samples)
    {
        const float w = KarisWeight(c * exposure);
        sum = sum + c * w;
        weights += w;
    }
    return sum * (1.0f / weights);
}

void TestResolve()
{
    // a flat colour is left as it is, at any exposure
    const float3 roof(0.04f, 0.03f, 0.05f);
    CHECK(Near3(ResolveOf({roof, roof, roof, roof}, 1.0f), roof, 1.0e-6f) && Near3(ResolveOf({roof, roof}, 2.5f), roof, 1.0e-6f));
    // a bright lamp on two of four samples over a dark roof: nearer the roof than the plain mean, and still brighter than the roof
    const float3 lamp(8.0f, 6.0f, 3.0f);
    const float3 weighted = ResolveOf({lamp, lamp, roof, roof}, 1.0f);
    const float3 plain = (lamp + lamp + roof + roof) * 0.25f;
    std::printf("resolve: lamp and roof half and half: plain mean %.3f, weighted %.3f (luminance)\n",
                static_cast<double>(dot(plain, float3(0.2126f, 0.7152f, 0.0722f))),
                static_cast<double>(dot(weighted, float3(0.2126f, 0.7152f, 0.0722f))));
    CHECK(weighted.x < plain.x && weighted.y < plain.y && weighted.z < plain.z && weighted.y > roof.y);
    // more of the lamp's samples, more of the lamp (the edge moves smoothly through the pixel)
    CHECK(ResolveOf({lamp, roof, roof, roof}, 1.0f).y < weighted.y && weighted.y < ResolveOf({lamp, lamp, lamp, roof}, 1.0f).y);
    // the weight is taken after the exposure: a brighter exposure leans further to the dark
    CHECK(ResolveOf({lamp, lamp, roof, roof}, 2.0f).y < weighted.y);
    // dark samples alone (all far under the shoulder) are averaged almost plainly
    const float3 dim(0.01f, 0.01f, 0.01f);
    CHECK(Near3(ResolveOf({dim, roof}, 1.0f), (dim + roof) * 0.5f, 1.0e-3f));
}

// SMAA 1x (render/Smaa.h): the key, the tables against the sizes the shader expects, the formats of the targets
void TestSmaa()
{
    // [render] smaa: on unless 0, on when missing; the shipped config turns it on
    dl::Config missing;
    CHECK(dl::ReadSmaaOn(missing));
    dl::Config off;
    off.ParseString("[render]\nsmaa = 0\n");
    CHECK(!dl::ReadSmaaOn(off));
    dl::Config on;
    on.ParseString("[render]\nsmaa = 1\n");
    CHECK(dl::ReadSmaaOn(on));
    dl::Config shipped;
    if (shipped.LoadFile("config/default.ini").errors.empty())
    {
        CHECK(shipped.GetInt("render", "smaa", -1) == 1);
    }
    else
    {
        CHECK(false); // config/default.ini not found from the working directory
    }
    // the tables: as many bytes as their rows, and the sizes SMAA.hlsl reads them at
    CHECK(sizeof(areaTexBytes) == static_cast<std::size_t>(AREATEX_SIZE) && AREATEX_PITCH == AREATEX_WIDTH * 2);
    CHECK(sizeof(searchTexBytes) == static_cast<std::size_t>(SEARCHTEX_SIZE) && SEARCHTEX_PITCH == SEARCHTEX_WIDTH);
    std::ifstream shader("third_party/smaa/SMAA.hlsl");
    std::stringstream text;
    text << shader.rdbuf();
    char area[64];
    char search[64];
    std::snprintf(area, sizeof(area), "(1.0 / float2(%d.0, %d.0))", AREATEX_WIDTH, AREATEX_HEIGHT);
    std::snprintf(search, sizeof(search), "SMAA_SEARCHTEX_PACKED_SIZE float2(%d.0, %d.0)", SEARCHTEX_WIDTH,
                  SEARCHTEX_HEIGHT);
    CHECK(text.str().find(area) != std::string::npos);
    CHECK(text.str().find(search) != std::string::npos);
#ifdef _MSC_VER
    // the edges two channels, the weights four, the tables as their bytes; the picture read two ways
    CHECK(dl::kSmaaEdgesFormat == DXGI_FORMAT_R8G8_UNORM && dl::kSmaaWeightsFormat == DXGI_FORMAT_R8G8B8A8_UNORM);
    CHECK(dl::kSmaaAreaFormat == DXGI_FORMAT_R8G8_UNORM && dl::kSmaaSearchFormat == DXGI_FORMAT_R8_UNORM);
    CHECK(dl::kSmaaPictureFormat == DXGI_FORMAT_R8G8B8A8_TYPELESS &&
          dl::kSmaaPictureGamma == DXGI_FORMAT_R8G8B8A8_UNORM && dl::kSmaaPictureLinear == DXGI_FORMAT_R8G8B8A8_UNORM_SRGB);
#endif
}

void TestSettings()
{
    const dl::LightingSettings d;
    CHECK(d.style == 1.0f && d.shafts && d.shaftSteps >= 4 && d.shaftSteps <= 32 && d.toon > 0.0f);
    CHECK(d.toon == 1.0f && d.toonEdge == 1.5f); // 6.10: hard steps, an edge of a pixel and a half
    CHECK(d.haze == 0.85f); // the sky leans far at the horizon
    CHECK(d.highlight == 1.0f); // the pull of a very bright light to grey is used as the look has it

    dl::LightingSettings bad;
    bad.style = 5.0f;
    bad.toon = -1.0f;
    bad.rim = std::nanf("");
    bad.damp = 9.0f;
    bad.shaftSteps = 1000;
    bad.saturation = -3.0f;
    bad.contrast = 99.0f;
    bad.vignette = 99.0f;
    bad.wash = 4.0f;
    bad.toonEdge = 99.0f;
    const dl::LightingSettings fixed = dl::Sanitize(bad);
    CHECK(fixed.style == 1.0f && fixed.toon == 0.0f && fixed.rim == d.rim && fixed.damp == 1.0f &&
          fixed.shaftSteps == 32);
    CHECK(fixed.saturation == 0.0f && fixed.contrast == 2.0f && fixed.vignette == 2.0f && fixed.wash == 1.0f);
    CHECK(fixed.toonEdge == 6.0f);
    bad.toonEdge = 0.0f;
    CHECK(dl::Sanitize(bad).toonEdge == 0.25f); // never 0: the shader reads 0 as 'not set'
    bad.toonEdge = std::nanf("");
    CHECK(dl::Sanitize(bad).toonEdge == d.toonEdge);
    bad.shaftSteps = -4;
    CHECK(dl::Sanitize(bad).shaftSteps == 4);

    dl::Config c;
    c.ParseString("[lighting]\nstyle = 0.5\ntoon = 0.2\nshafts = false\nshaft_steps = 8\ndamp = 0.1\nwash = 0.3\n"
                  "haze = 0.9\ncontrast = 1.5\nrim = abc\ntoon_edge = 2.5\n");
    const dl::LightingSettings r = dl::ReadLightingSettings(c);
    CHECK(r.style == 0.5f && r.toon == 0.2f && !r.shafts && r.shaftSteps == 8 && r.damp == 0.1f);
    CHECK(r.wash == 0.3f && r.haze == 0.9f && r.contrast == 1.5f && r.rim == d.rim && r.knee == d.knee);
    CHECK(r.toonEdge == 2.5f);
    dl::Config empty;
    const dl::LightingSettings none = dl::ReadLightingSettings(empty);
    CHECK(none.style == d.style && none.toon == d.toon && none.shafts == d.shafts && none.damp == d.damp);

    // MakeStyle, with the evening and the storm night as config/default.ini has them
    const dl::LightingSet evening = ShippedSet(dl::kLightEvening);
    const dl::LightingSet night = ShippedSet(dl::kLightNight);
    const dl::StyleConstants plain = dl::MakeStyle(d, evening, true);
    CHECK(plain.grade2[0] == 0.0f && plain.grade2[1] == 0.0f && plain.grade2[2] == 1.0f && plain.grade2[3] == 0.0f);
    CHECK(plain.light[0] == 0.0f && plain.light[2] == 0.0f && plain.hazeTint[3] == 0.0f && plain.misc[0] == 0.0f &&
          plain.misc[1] == 0.0f && plain.misc[2] == 1.0f);
    CHECK(plain.misc[3] == 0.0f && plain.more[1] == 0.0f);
    dl::LightingSettings off;
    off.style = 0.0f;
    const dl::StyleConstants master0 = dl::MakeStyle(off, night, false);
    CHECK(master0.grade2[2] == 1.0f && master0.misc[2] == 1.0f && master0.light[2] == 0.0f);
    CHECK(master0.misc[3] == 0.0f && master0.more[1] == 0.0f);
    const dl::StyleConstants a = dl::MakeStyle(d, evening, false);
    const dl::StyleConstants b = dl::MakeStyle(d, night, false);
    CHECK(a.grade2[0] == d.toon && a.grade2[1] == d.rim && a.grade2[2] > 1.0f && a.grade2[3] > 0.0f &&
          a.misc[2] > 1.0f);
    CHECK(a.light[0] == evening.clouds && b.light[0] == night.clouds && a.light[2] == evening.shafts &&
          b.light[2] == night.shafts);
    CHECK(b.misc[1] > a.misc[1] && b.grade2[3] > a.grade2[3]); // the night is damper and darker in the corners
    CHECK(a.light[3] == static_cast<float>(d.shaftSteps));
    // a very bright light is pulled to grey by 0.7 in the evening and 0.3 in the night
    CHECK(Near(a.more[1], 0.7f * d.highlight, 1.0e-6f) && Near(b.more[1], 0.3f * d.highlight, 1.0e-6f));
    dl::LightingSettings noShadows;
    noShadows.shadows = false;
    CHECK(dl::MakeStyle(noShadows, evening, false).light[2] == 0.0f); // no shadow map, no shafts
    dl::LightingSettings noShafts;
    noShafts.shafts = false;
    CHECK(dl::MakeStyle(noShafts, night, false).light[2] == 0.0f && dl::MakeStyle(noShafts, night, false).light[0] > 0.0f);
    dl::LightingSettings half;
    half.style = 0.5f;
    const dl::StyleConstants h = dl::MakeStyle(half, evening, false);
    // the edge is in pixels: the master does not scale it
    CHECK(a.misc[3] == d.toonEdge && b.misc[3] == d.toonEdge && h.misc[3] == d.toonEdge);
    CHECK(Near(h.more[1], 0.5f * a.more[1], 1.0e-6f)); // the master scales the pull of a very bright light
    dl::LightingSettings strongPull;
    strongPull.highlight = 2.0f;
    CHECK(dl::MakeStyle(strongPull, evening, false).more[1] == 1.0f); // 0.7 * 2 is 1.4: never more than all of the grey
    CHECK(Near(h.grade2[0], 0.5f * d.toon, 1.0e-6f) && Near(h.misc[2], 1.0f + 0.5f * (a.misc[2] - 1.0f), 1.0e-6f));
    dl::LightingSettings nonsense;
    nonsense.style = std::nanf("");
    nonsense.shaftSteps = 0;
    const dl::StyleConstants s = dl::MakeStyle(nonsense, evening, false);
    CHECK(std::isfinite(s.grade2[0]) && s.light[3] >= 4.0f && s.light[3] <= 32.0f);

    // the look of each set (the colour of a state is its palette and the shade the sky's: of the grade only the blue of the night moves a hue)
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const dl::LightingSet look = ShippedSet(i);
        // a cool hue to lean to (only the hue counts)
        CHECK(look.hazeTint[2] > look.hazeTint[0] && look.hazeTint[0] > 0.0f);
        CHECK(look.fogMost > 0.0f && look.fogMost < 1.0f); // some fog, and the farthest land keeps some of its colour
        CHECK(look.contrast >= 1.0f && look.contrast <= 1.4f && look.saturation >= 1.0f && look.saturation <= 1.4f);
        CHECK(look.vignette >= 0.0f && look.vignette <= 0.5f && look.damp > 0.0f);
    }
}

// ---- 6. the look of docs/DESIGN.md 6.1 and 6.2
// What a flat, unshadowed face looks like on the screen: the path of PSMain for one pixel without the shadow map, the
// clouds, the lamps, the fog and the painted blotches. The light of a state is its set of light as config/default.ini
// has it (render/LightingSet.h: the direction to the light, its colour, the sky's zenith, the bounce) and the albedos
// are the materials of the town file. The sky light is made as the game makes it (SkyLightOn).
// Returns the linear colour.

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

// The sky light on a face of normal `n` in the set `look`, as the game makes it (render/ModelsScene.cpp MakeFrame:
// SkyLightOf of the sky's zenith, then shaders/models.hlsl: blended by the height of the normal).
float3 SkyLightOn(const dl::LightingSet& look, const float3& n)
{
    const dl::SkyLightColours c =
        dl::SkyLightOf(look.skyTop, look.bounce, look.skyLight, look.skyLightHue, look.skyLightHueFlat);
    const float3 above = lerp(float3(c.up[0], c.up[1], c.up[2]), float3(c.flat[0], c.flat[1], c.flat[2]),
                              std::clamp((n.y - 0.9f) * 10.0f, 0.0f, 1.0f));
    return lerp(float3(c.down[0], c.down[1], c.down[2]), above, n.y * 0.5f + 0.5f);
}

// `sun`: what the shadow leaves of the sun (1 lit, 0.15 in a cast shadow, 0 for a face that no sun can reach)
float3 Seen(const dl::LightingSettings& set, const dl::LightingSet& look, const float3& albedoSrgb, const float3& n,
            float sun)
{
    const StyleParams style = StyleOf(set, look);
    const float3 albedo(Linear(albedoSrgb.x), Linear(albedoSrgb.y), Linear(albedoSrgb.z));
    const float3 lightColor(look.sunColour[0] * look.sun, look.sunColour[1] * look.sun, look.sunColour[2] * look.sun);
    const float3 skyLight = SkyLightOn(look, n);
    const float3 l = normalize(float3(look.toLight[0], look.toLight[1], look.toLight[2]));
    const float3 none(0, 0, 0);
    const float3 c = StyleShade(albedo, n, l, n, skyLight, lightColor, sun, 0.0f, 0.0f, none, none, 1.0f, style);
    return SoftShoulder(StyleGrade(NightOf(set, look, c * set.exposure), style, 0.0f, 0.0f), set.knee);
}

// What a lit hillside at the height of the sea looks like at `metres` in a set of light: its fog in the colour of the sky at the horizon
// (without clouds; atmosphere.hlsli FogColour reads the map of the sky), then the grade and the shoulder. The surface is given in linear light.
float3 SeenFar(const dl::LightingSettings& set, const dl::LightingSet& look, float metres, const float3& surface)
{
    const StyleParams style = StyleOf(set, look);
    const float3 horizon(look.horizon[0], look.horizon[1], look.horizon[2]);
    const float3 haze = StyleSky(horizon, 0.0f, style);
    const float fog = FogAmount(0.0f, 0.0f, metres, look.fog, look.fogHeight, look.fogStart, look.fogMost);
    return SoftShoulder(StyleGrade(NightOf(set, look, lerp(surface, haze, fog) * set.exposure), style, 0.0f, 0.0f), set.knee);
}

// how far a colour is from grey: (largest - smallest) / largest of the three
float Chroma(const float3& c)
{
    const float hi = std::max(c.x, std::max(c.y, c.z));
    const float lo = std::min(c.x, std::min(c.y, c.z));
    return hi > 0.0f ? (hi - lo) / hi : 0.0f;
}

// OKLab of a linear colour (Ottosson's matrices): x the lightness L 0 .. 1, y and z the axes a and b; the rules of
// docs/DESIGN.md 6.3 and 6.11 give their numbers in it
float3 OkLab(const float3& c)
{
    const float l = std::cbrt(0.4122214708f * c.x + 0.5363325363f * c.y + 0.0514459929f * c.z);
    const float m = std::cbrt(0.2119034982f * c.x + 0.6806995451f * c.y + 0.1073969566f * c.z);
    const float s = std::cbrt(0.0883024619f * c.x + 0.2817188376f * c.y + 0.6299787005f * c.z);
    return float3(0.2104542553f * l + 0.7936177850f * m - 0.0040720468f * s,
                  1.9779984951f * l - 2.4285922050f * m + 0.4505937099f * s,
                  0.0259040371f * l + 0.7827717662f * m - 0.8086757660f * s);
}

float OkChroma(const float3& c)
{
    const float3 lab = OkLab(c);
    return std::sqrt(lab.y * lab.y + lab.z * lab.z);
}

// the hue in degrees, 0 .. 360
float OkHue(const float3& c)
{
    const float3 lab = OkLab(c);
    const float h = std::atan2(lab.z, lab.y) * 180.0f / 3.14159265f;
    return h < 0.0f ? h + 360.0f : h;
}

// The town file the game loads (data/town.dlt, python tools/dlmap.py build): its materials are the palette of each
// state (tools/map/island/palette.py, docs/DESIGN.md 6.10), so the look is tested with what the game draws, not a copy.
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

// The colour (sRGB) of the material `name` of the town in `layer` (0 the evening, 1 the storm night); magenta when
// there is none (the checks then fail).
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
    const dl::LightingSet evening = ShippedSet(dl::kLightEvening);
    const dl::LightingSet night = ShippedSet(dl::kLightNight);
    // the sun of the evening is low enough that a flat sunlit surface stands in the middle tone of the hard steps
    // (its cosine to the sun is the sun's height: between toon_low and toon_high, 8 to 31 degrees)
    const float3 toSunEvening(evening.toLight[0], evening.toLight[1], evening.toLight[2]);
    const float sunHeight = std::asin(toSunEvening.y / length(toSunEvening)) * 180.0f / 3.14159265f;
    std::printf("  sun of the evening: %.1f degrees over the horizon\n", Show(sunHeight));
    CHECK(sunHeight > 8.0f && sunHeight < 31.0f && toSunEvening.y / length(toSunEvening) > set.toonLow);
    const float3 up(0, 1, 0);
    // materials of the palette (tools/map/town/materials.py THING_COLOURS, fitted to each state): a limestone block and a
    // terracotta pot in the evening; the rubble of the storm night and the same terracotta in it
    const float3 stone = TownColour(*town, "block", 0);
    const float3 roofEvening = TownColour(*town, "pot", 0);
    const float3 paving = TownColour(*town, "rubble", 1);
    const float3 roofNight = TownColour(*town, "pot", 1);
    // the wall that faces the sun, and a wall that the sun does not reach
    const float3 toSun = normalize(toSunEvening);
    const float3 sunWall = normalize(float3(toSun.x, 0.0f, toSun.z));
    const float3 darkWall = normalize(float3(-toSun.z, 0.0f, toSun.x)); // at a right angle to the sun
    // ---- the evening: three tones, and the shadow is cooler than the light
    const float3 wallLit = Seen(set, evening, stone, sunWall, 1.0f);
    const float3 groundLit = Seen(set, evening, stone, up, 1.0f); // a low sun: the middle tone
    const float3 wallShade = Seen(set, evening, stone, darkWall, 0.0f);
    const float3 roofShade = Seen(set, evening, roofEvening, darkWall, 0.0f);
    std::printf("  look evening: sunny wall L* %.1f, ground L* %.1f, shadow wall L* %.1f, roof in shadow L* %.1f\n",
                Show(LStar(wallLit)), Show(LStar(groundLit)), Show(LStar(wallShade)), Show(LStar(roofShade)));
    std::printf("  look evening: blue over red: lit %.2f, shadow %.2f\n", Show(wallLit.z / wallLit.x),
                Show(wallShade.z / wallShade.x));
    // three values, in that order
    CHECK(LStar(wallLit) > LStar(groundLit) + 5.0f && LStar(groundLit) > LStar(wallShade) + 15.0f);
    // the palette of the evening (6.2): the sunny wall warm (red over blue: the gold-orange sun), the shadow violet (blue over
    // red: the violet zenith and the ground under it light it) and not a blue night (under 2.0): about 1.2, held over 1.10
    CHECK(wallLit.x > wallLit.z);
    CHECK(wallShade.z / wallShade.x > 1.10f && wallShade.z / wallShade.x < 2.0f);
    // the values with the light read from the config and made linear as the game does; the strengths of the light
    // are the ones of the picture the author accepted (2026-12-11; 6.3: a sunlit wall
    // about OKLab L 0.8), so only the floors are held
    CHECK(LStar(wallLit) > 44.0f && LStar(groundLit) > 32.0f);
    // and the darks are not black
    CHECK(LStar(wallShade) >= 15.0f && LStar(roofShade) >= 8.0f);
    // the black level (6.2): a place without any light still shows a neutral grey (chroma under 0.015) of OKLab L 0.10 or
    // more in every set, so what has some light is lighter than that; a white stays white
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const float3 black = SoftShoulder(StyleGrade(float3(0.0f, 0.0f, 0.0f), StyleOf(set, ShippedSet(i)), 0.0f, 0.0f), set.knee);
        CHECK(OkLab(black).x >= 0.099f && OkLab(black).x <= 0.25f && OkChroma(black) < 0.015f);
    }
    StyleParams lifted = Neutral();
    lifted.black = 0.003f;
    CHECK(Near3(StyleGrade(float3(1.0f, 1.0f, 1.0f), lifted, 0.0f, 0.0f), float3(1.0f, 1.0f, 1.0f), 1.0e-6f));
    CHECK(Near3(StyleGrade(float3(0.0f, 0.0f, 0.0f), lifted, 0.0f, 0.0f), float3(0.003f, 0.003f, 0.003f), 1.0e-7f));
    // ---- the storm night: the open ground is not pale, the route reads in the moon alone, the deepest dark is not below L* 12
    const float3 groundNight = Seen(set, night, paving, up, 1.0f);
    const float3 groundCast = Seen(set, night, paving, up, 1.0f - set.shadowStrength); // in the shadow of a house
    const float3 roofCast = Seen(set, night, roofNight, up, 1.0f - set.shadowStrength);
    const float3 roofWall = Seen(set, night, roofNight, darkWall, 0.0f);
    std::printf("  look night: ground L* %.1f, ground in a shadow L* %.1f, roof in a shadow L* %.1f, roof wall in the dark "
                "L* %.1f\n",
                Show(LStar(groundNight)), Show(LStar(groundCast)), Show(LStar(roofCast)), Show(LStar(roofWall)));
    // lit by the moon: a mid value of its own, not pale (the key frame's moonlit stone #506294 is L* 41), and blue
    CHECK(LStar(groundNight) >= 28.0f && LStar(groundNight) <= 45.0f && groundNight.z > groundNight.x);
    // a shadow still shows, and is a deep blue, not black (the key frame's darks #1B273A, L* 15)
    CHECK(LStar(groundCast) >= 15.0f && LStar(groundNight) > LStar(groundCast) + 10.0f && groundCast.z > groundCast.x);
    // 6.10: the deepest dark of the storm night
    CHECK(LStar(roofCast) >= 14.0f && LStar(roofWall) >= 11.0f);
    // ---- the distance of the evening: lavender and pale. The horizon and the fog of the evening over a lit hillside; what is
    // seen at 250 m is bluer and paler than the same hillside near
    const float3 hill(0.55f, 0.38f, 0.22f);
    const float3 hillNear = SeenFar(set, evening, 0.0f, hill);
    const float3 hillMiddle = SeenFar(set, evening, 130.0f, hill);
    const float3 hillFar = SeenFar(set, evening, 250.0f, hill);
    std::printf("  far evening: hillside near blue/red %.2f chroma %.2f, at 130 m %.2f %.2f, at 250 m %.2f %.2f (L* %.0f)\n",
                Show(hillNear.z / hillNear.x), Show(Chroma(hillNear)), Show(hillMiddle.z / hillMiddle.x),
                Show(Chroma(hillMiddle)), Show(hillFar.z / hillFar.x), Show(Chroma(hillFar)), Show(LStar(hillFar)));
    CHECK(hillFar.z / hillFar.x > 1.8f * (hillNear.z / hillNear.x));   // bluer
    CHECK(Chroma(hillFar) < 0.6f * Chroma(hillNear));                  // paler
    CHECK(hillMiddle.z / hillMiddle.x > hillNear.z / hillNear.x);      // the middle distance has begun
    CHECK(hillMiddle.z / hillMiddle.x < hillFar.z / hillFar.x);        // and goes on
    CHECK(LStar(hillFar) > LStar(hillNear) && LStar(hillFar) < 95.0f); // lighter, not white
    // ---- the horizon of the sky of the evening (the horizon colour of the set, leant and graded as the picture is) is what
    // the far land goes toward, here at 3 km, where the fog has taken its most
    const StyleParams styleEvening = StyleOf(set, evening);
    const float3 horizonLin(evening.horizon[0], evening.horizon[1], evening.horizon[2]);
    const float3 skyHorizon =
        SoftShoulder(StyleGrade(StyleSky(horizonLin, 0.0f, styleEvening) * set.exposure, styleEvening, 0.0f, 0.0f),
                     set.knee);
    const float3 oldSky = SoftShoulder(StyleGrade(horizonLin * set.exposure, styleEvening, 0.0f, 0.0f), set.knee);
    const float3 hillsLimit = SeenFar(set, evening, 3000.0f, hill);
    std::printf("  sky evening at the horizon blue/red %.2f (it was %.2f), the far land at 3 km %.2f\n",
                Show(skyHorizon.z / skyHorizon.x), Show(oldSky.z / oldSky.x), Show(hillsLimit.z / hillsLimit.x));
    // the farthest land has gone more than half of the way to the sky and keeps a part of its own hue (6.3)
    const auto gone = [](const float3& nearLand, const float3& farLand, const float3& sky)
    { return length(farLand - nearLand) / length(sky - nearLand); };
    CHECK(gone(hillNear, hillsLimit, skyHorizon) > 0.5f && gone(hillNear, hillsLimit, skyHorizon) < 0.9f);
    CHECK(hillsLimit.z / hillsLimit.x < 0.8f * (skyHorizon.z / skyHorizon.x));
    CHECK(skyHorizon.z / skyHorizon.x > 1.5f * (oldSky.z / oldSky.x)); // and it is not the old orange
    // not darker than it was and not blown out. (The lean keeps the brightness before the grade; after it the horizon
    // is brighter, L* 80 to 87, because an orange with a red channel far over the knee lost light to the shoulder and a
    // lavender, whose light is spread over the three, does not.)
    CHECK(LStar(skyHorizon) > LStar(oldSky) - 1.5f && LStar(skyHorizon) < 95.0f);
    // the same for the storm night, which has its own horizon
    const StyleParams styleNight = StyleOf(set, night);
    const float3 horizonNightLin(night.horizon[0], night.horizon[1], night.horizon[2]);
    const float3 skyHorizonNight =
        SoftShoulder(StyleGrade(StyleSky(horizonNightLin, 0.0f, styleNight) * set.exposure, styleNight, 0.0f, 0.0f),
                     set.knee);
    const float3 slate(0.03f, 0.03f, 0.035f);
    CHECK(gone(SeenFar(set, night, 0.0f, slate), SeenFar(set, night, 3000.0f, slate), skyHorizonNight) > 0.5f);
}

// ---- 6b. the four sets of light (render/LightingSet.h, docs/DESIGN.md 6.4, 12.1): every section of config/default.ini
// there and every key of it read as it is written (so in its range: a value pulled in would differ), the noon brighter
// than the evening and the clear night darker; the colours as "#RRGGBB" or three numbers; nonsense pulled in; the set of
// each game layer and the names of --light.
void TestLightingSets()
{
    dl::Config c;
    const bool read = ShippedConfig(c);
    CHECK(read);
    if (!read)
    {
        return;
    }
    struct Key
    {
        const char* name;
        float dl::LightingSet::*member;
    };
    const Key keys[] = {{"sun", &dl::LightingSet::sun},
                        {"sun_halo", &dl::LightingSet::sunHalo},
                        {"sky_light", &dl::LightingSet::skyLight},
                        {"sky_light_hue", &dl::LightingSet::skyLightHue},
                        {"sky_light_hue_flat", &dl::LightingSet::skyLightHueFlat},
                        {"sky_band", &dl::LightingSet::skyBand},
                        {"sky_clouds", &dl::LightingSet::skyClouds},
                        {"sky_cloud_cover", &dl::LightingSet::skyCloudCover},
                        {"sky_cloud_light", &dl::LightingSet::skyCloudLight},
                        {"sky_cloud_shade", &dl::LightingSet::skyCloudShade},
                        {"stars", &dl::LightingSet::stars},
                        {"fog", &dl::LightingSet::fog},
                        {"fog_height", &dl::LightingSet::fogHeight},
                        {"fog_start", &dl::LightingSet::fogStart},
                        {"fog_most", &dl::LightingSet::fogMost},
                        {"fog_sky", &dl::LightingSet::fogSky},
                        {"clouds", &dl::LightingSet::clouds},
                        {"shafts", &dl::LightingSet::shafts},
                        {"sea", &dl::LightingSet::sea},
                        {"wind", &dl::LightingSet::wind},
                        {"wind_strength", &dl::LightingSet::windStrength},
                        {"sea_crests", &dl::LightingSet::seaCrests},
                        {"sea_foam", &dl::LightingSet::seaFoam},
                        {"glint", &dl::LightingSet::glint},
                        {"water_lamps", &dl::LightingSet::waterLamps},
                        {"lamps", &dl::LightingSet::lamps},
                        {"halo", &dl::LightingSet::halo},
                        {"look_damp", &dl::LightingSet::damp},
                        {"look_saturation", &dl::LightingSet::saturation},
                        {"look_contrast", &dl::LightingSet::contrast},
                        {"look_vignette", &dl::LightingSet::vignette},
                        {"look_highlight", &dl::LightingSet::highlight},
                        {"look_black", &dl::LightingSet::black},
                        {"look_night_blue", &dl::LightingSet::nightBlue},
                        {"bloom_threshold", &dl::LightingSet::bloomThreshold},
                        {"rain", &dl::LightingSet::rain}};
    struct Triple
    {
        const char* name;
        float (dl::LightingSet::*member)[3];
        bool colour; // sRGB in the config, linear in the set
    };
    const Triple triples[] = {{"to_light", &dl::LightingSet::toLight, false},
                              {"sun_colour", &dl::LightingSet::sunColour, true},
                              {"sky_top", &dl::LightingSet::skyTop, true},
                              {"horizon", &dl::LightingSet::horizon, true},
                              {"bounce", &dl::LightingSet::bounce, true},
                              {"sky_cloud_rim", &dl::LightingSet::skyCloudRim, true},
                              {"look_haze", &dl::LightingSet::hazeTint, false}};
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const std::string section = std::string("light.") + dl::kLightingNames[i];
        const dl::LightingSet set = dl::ReadLightingSet(c, i);
        bool asWritten = true;
        for (const Key& k : keys)
        {
            const float v = c.GetFloat(section, k.name, std::nanf(""));
            asWritten = asWritten && v == set.*k.member;
            if (!(v == set.*k.member))
            {
                std::printf("  [%s] %s: %s\n", section.c_str(), k.name,
                            c.Has(section, k.name) ? "pulled into its range" : "missing or not a number");
            }
        }
        for (const Triple& k : triples)
        {
            // the three numbers as written (NaN when missing or malformed) against the set, which Sanitize has pulled in
            float v[3] = {std::nanf(""), std::nanf(""), std::nanf("")};
            if (k.colour)
            {
                dl::lighting_detail::ReadColour(c, section, k.name, v);
            }
            else
            {
                dl::lighting_detail::ReadTriple(c, section, k.name, v);
            }
            const float* held = set.*k.member;
            const bool same = v[0] == held[0] && v[1] == held[1] && v[2] == held[2];
            asWritten = asWritten && same;
            if (!same)
            {
                std::printf("  [%s] %s: %s\n", section.c_str(), k.name,
                            c.Has(section, k.name) ? "pulled into its range or not three numbers" : "missing");
            }
        }
        CHECK(asWritten);
    }
    // the sun where the hour of each moment puts it (DESIGN 6.11) over an island at 33 degrees north, 130 east, on 28 August: the sun's
    // longitude on the ecliptic 155 degrees gives its declination, the hour its angle from the meridian (15 degrees an hour from the
    // apparent noon, 12:21 by the clock of 135 east), and the two the height and bearing; each set's direction within a degree of it
    {
        const float rad = 3.14159265f / 180.0f;
        const float latitude = 33.0f * rad;
        const float declination = std::asin(std::sin(23.44f * rad) * std::sin(155.0f * rad));
        const float apparentNoon = 12.0f + 21.0f / 60.0f;
        // the unit vector toward the sun at `hour` (x east, y up, z north)
        const auto sunAt = [&](float hour)
        {
            const float angle = (hour - apparentNoon) * 15.0f * rad;
            const float height = std::asin(std::sin(latitude) * std::sin(declination) +
                                           std::cos(latitude) * std::cos(declination) * std::cos(angle));
            const float bearing = std::atan2(-std::cos(declination) * std::sin(angle),
                                             std::sin(declination) * std::cos(latitude) -
                                                 std::cos(declination) * std::sin(latitude) * std::cos(angle));
            return float3(std::cos(height) * std::sin(bearing), std::sin(height), std::cos(height) * std::cos(bearing));
        };
        struct Hour
        {
            int set;
            float hour;
        };
        const Hour hours[] = {{dl::kLightNoon, 12.0f}, {dl::kLightEvening, 17.75f}};
        for (const Hour& h : hours)
        {
            const dl::LightingSet set = ShippedSet(h.set);
            const float3 shipped = normalize(float3(set.toLight[0], set.toLight[1], set.toLight[2]));
            const float3 sun = sunAt(h.hour);
            const float off = std::acos(std::min(1.0f, dot(shipped, sun))) / rad;
            std::printf("  %s: the sun at %.2f h, %.1f degrees up toward %.0f; the set %.2f degrees from it\n", dl::kLightingNames[h.set],
                        static_cast<double>(h.hour), Show(std::asin(sun.y) / rad),
                        Show(std::fmod(std::atan2(sun.x, sun.z) / rad + 360.0f, 360.0f)), Show(off));
            CHECK(off < 1.0f);
        }
    }
    // the noon brighter than the evening, the clear night darker: a pale wall that faces the sun or the moon (all of its
    // light, whatever its height) and a wall it does not reach, lit as TestLook lights them
    dl::LightingSettings settings;
    ShippedSettings(settings);
    const float3 pale(0.75f, 0.72f, 0.68f);
    float lit[dl::kLightingCount];
    float shade[dl::kLightingCount];
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const dl::LightingSet set = ShippedSet(i);
        const float3 toward = normalize(float3(set.toLight[0], 0.0f, set.toLight[2]));
        const float3 facing = normalize(float3(set.toLight[0], set.toLight[1], set.toLight[2]));
        lit[i] = LStar(Seen(settings, set, pale, facing, 1.0f));
        shade[i] = LStar(Seen(settings, set, pale, float3(-toward.z, 0.0f, toward.x), 0.0f));
        std::printf("  %s: a pale face toward the light L* %.1f, a wall in the shade L* %.1f\n", dl::kLightingNames[i],
                    Show(lit[i]), Show(shade[i]));
    }
    CHECK(lit[dl::kLightNoon] > lit[dl::kLightEvening] && shade[dl::kLightNoon] > shade[dl::kLightEvening]);
    CHECK(lit[dl::kLightClear] < lit[dl::kLightEvening]);
    // the sky of the clear night brighter than the land (6.11): its zenith over the lit ground
    const dl::LightingSet clear = ShippedSet(dl::kLightClear);
    const float3 clearSky(clear.skyTop[0], clear.skyTop[1], clear.skyTop[2]);
    CHECK(LStar(clearSky) > shade[dl::kLightClear]);

    // ---- the rules of light and sky in OKLab (docs/DESIGN.md 6.3, 6.11), with the sky as drawn: the lean of the far
    // hue, the overcast of the rain, the exposure, the grade and the shoulder (shaders/atmosphere.hlsli AtmosphereColour)
    dl::RainSettings rainSettings;
    {
        dl::Config rc;
        if (ShippedConfig(rc))
        {
            rainSettings = dl::ReadRainSettings(rc);
        }
    }
    // what a linear colour of the sky of a set becomes on the screen: the overcast of its rain, the exposure, the grade, the shoulder
    const auto onScreen = [&](int index, const float3& sky)
    {
        const dl::LightingSet set = ShippedSet(index);
        const StyleParams style = StyleOf(settings, set);
        const float overcast = dl::MakeWet(rainSettings, set.rain, false).overcast;
        return SoftShoulder(StyleGrade(NightOf(settings, set, RainOvercast(sky, overcast) * settings.exposure), style, 0.0f, 0.0f), settings.knee);
    };
    // the bare sky at the sine of the height `altitude` (shaders/atmosphere.hlsli SkyGradient and StyleSky), as seen
    const auto skyAt = [&](int index, float altitude)
    {
        const dl::LightingSet set = ShippedSet(index);
        const float3 top(set.skyTop[0], set.skyTop[1], set.skyTop[2]);
        const float3 horizon(set.horizon[0], set.horizon[1], set.horizon[2]);
        const float3 gradient = lerp(horizon, top, smoothstep(0.0f, set.skyBand, altitude));
        return onScreen(index, StyleSky(gradient, altitude, StyleOf(settings, set)));
    };
    const auto skySeen = [&](int index, bool zenith) { return skyAt(index, zenith ? 1.0f : 0.0f); };
    // a cloud of a set as seen (shaders/atmosphere.hlsli SkyContent, shaders/sky.hlsli SkyHeapPaint): `lit` its step (the side toward the
    // light or the shade), `rim` on its rim
    const auto cloudSeen = [&](int index, bool lit, bool rim)
    {
        const dl::LightingSet set = ShippedSet(index);
        const float3 top(set.skyTop[0], set.skyTop[1], set.skyTop[2]);
        const float3 horizon(set.horizon[0], set.horizon[1], set.horizon[2]);
        const float3 light(set.sunColour[0] * set.sun, set.sunColour[1] * set.sun, set.sunColour[2] * set.sun);
        const float3 shade = lerp(top, horizon, 0.2f) * set.skyCloudShade;
        const float3 sunlit = lerp(shade, light, set.skyCloudLight);
        // the rim in the set's own colour round a low sun, with an exposure of its own (render/ModelsScene.cpp MakeFrame)
        const float3 toLight = normalize(float3(set.toLight[0], set.toLight[1], set.toLight[2]));
        const float low = SkySunLow(toLight);
        const float3 cloudShade = SkyHeapShade(top, horizon, set.skyCloudShade, light, set.skyCloudLight, low);
        const float3 rimLight = float3(set.skyCloudRim[0], set.skyCloudRim[1], set.skyCloudRim[2]) * (1.0f / settings.exposure);
        // two pixels inside the outline (the depth 0.02, changing 0.01 a pixel), within the band of the rim, high over the foot
        const float4 heap(0.02f, lit ? 1.0f : -1.0f, rim ? 1.0f : 0.0f, 5.0f);
        return onScreen(index, SkyHeapPaint(horizon, heap, float4(0.01f, 0.0f, 0.0f, 0.0f), sunlit, cloudShade, rimLight, low, horizon, 0.0f,
                                            set.skyClouds));
    };
    const auto litFace = [&](int index)
    {
        const dl::LightingSet set = ShippedSet(index);
        const float3 facing = normalize(float3(set.toLight[0], set.toLight[1], set.toLight[2]));
        return Seen(settings, set, pale, facing, 1.0f);
    };
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const float3 top = skySeen(i, true);
        const float3 low = skySeen(i, false);
        std::printf("  %s: sky zenith OKLab L %.3f C %.3f h %.0f, horizon L %.3f C %.3f h %.0f; a lit pale face L %.3f\n",
                    dl::kLightingNames[i], Show(OkLab(top).x), Show(OkChroma(top)), Show(OkHue(top)), Show(OkLab(low).x),
                    Show(OkChroma(low)), Show(OkHue(low)), Show(OkLab(litFace(i)).x));
    }
    // noon: a sunlit wall about L 0.8 (an upright wall that faces the sun's side: the sun of 12:00 is 66 degrees high, so such a wall stands in
    // the middle tone of the steps, its cosine 0.40 under toon_high, and the strong sun carries it; the pale stone of the test is lighter than the walls of the town, which come out about
    // 0.1 darker in a shot, so up to 0.95, still under the white of the shoulder), and the sky a middle blue darker than it
    CHECK(OkLab(litFace(dl::kLightNoon)).x > 0.75f && OkLab(litFace(dl::kLightNoon)).x < 0.95f);
    {
        const dl::LightingSet noon = ShippedSet(dl::kLightNoon);
        const float3 wall = normalize(float3(noon.toLight[0], 0.0f, noon.toLight[2]));
        const float wallL = OkLab(Seen(settings, noon, pale, wall, 1.0f)).x;
        std::printf("  noon: a sunlit upright wall OKLab L %.3f\n", Show(wallL));
        CHECK(wallL > 0.75f && wallL < 0.95f);
    }
    CHECK(OkLab(skySeen(dl::kLightNoon, true)).x < OkLab(litFace(dl::kLightNoon)).x - 0.1f);
    {
        // the wall in the sun clearly brighter than the sky behind the town (its middle, 17 degrees up; 0.08 over it: the high sun of
        // 12:00 lights an upright wall in the middle tone of the steps, where the sun of the afternoon gave the full one), which lightens and leans
        // to cyan toward the horizon; the shadow by 6.2: a wall in a cast shadow (what shadow_strength leaves of the sun, with the
        // sky and the light the sunlit ground throws back) at 0.6 to 0.7 of the value of the same wall in the sun
        const dl::LightingSet noon = ShippedSet(dl::kLightNoon);
        const float3 wall = normalize(float3(noon.toLight[0], 0.0f, noon.toLight[2]));
        const float3 sunlit = Seen(settings, noon, pale, wall, 1.0f);
        const float3 shadowed = Seen(settings, noon, pale, wall, 1.0f - settings.shadowStrength);
        const float3 middle = skyAt(dl::kLightNoon, 0.3f);
        const float3 low = skyAt(dl::kLightNoon, 0.08f);
        const float3 top = skyAt(dl::kLightNoon, 1.0f);
        std::printf("  noon: sky L %.3f %.3f %.3f (zenith, middle, low), hue %.0f %.0f %.0f; wall L %.3f in the sun, %.3f in a "
                    "cast shadow\n",
                    Show(OkLab(top).x), Show(OkLab(middle).x), Show(OkLab(low).x), Show(OkHue(top)), Show(OkHue(middle)),
                    Show(OkHue(low)), Show(OkLab(sunlit).x), Show(OkLab(shadowed).x));
        CHECK(OkLab(sunlit).x > OkLab(middle).x + 0.08f);
        CHECK(OkLab(low).x > OkLab(middle).x && OkLab(middle).x > OkLab(top).x && OkHue(low) < OkHue(top) - 15.0f);
        // overhead the saturated blue of 6.3 (#136af3, chroma 0.23) and no more, and a horizon short of white (the haze by the town is not blown out)
        CHECK(OkChroma(top) < 0.24f && OkLab(skyAt(dl::kLightNoon, 0.0f)).x < 0.88f);
        CHECK(OkLab(shadowed).x >= 0.6f * OkLab(sunlit).x && OkLab(shadowed).x <= 0.7f * OkLab(sunlit).x);
        // the clouds in two steps: the shaded side a light grey-blue clearly darker than the lit side and set apart from the sky round
        // it (lighter and greyer: a shade of the sky's own colour reads as a hole in the cloud); the lit side white
        const float3 shadedCloud = cloudSeen(dl::kLightNoon, false, false);
        const float litCloud = OkLab(cloudSeen(dl::kLightNoon, true, false)).x;
        const float shaded = OkLab(shadedCloud).x;
        // no warm rim at noon: the rim of a cloud under a high sun is its lit side
        CHECK(Near3(cloudSeen(dl::kLightNoon, true, true), cloudSeen(dl::kLightNoon, true, false), 1.0e-5f));
        std::printf("  noon: a cloud L %.3f lit, L %.3f C %.3f in its shade, over a sky of C %.3f\n", Show(litCloud), Show(shaded),
                    Show(OkChroma(shadedCloud)), Show(OkChroma(middle)));
        CHECK(litCloud > 0.93f && shaded < litCloud - 0.06f && shaded > OkLab(middle).x + 0.06f);
        CHECK(OkChroma(shadedCloud) < OkChroma(middle) - 0.03f);
    }
    // the evening: the zenith a violet of low chroma (about half of the 0.21 of the saturated purple it was; violet enough that the
    // shadows it lights stay blue-violet, 6.2)
    const float3 eveningTop = skySeen(dl::kLightEvening, true);
    CHECK(OkChroma(eveningTop) > 0.03f && OkChroma(eveningTop) < 0.12f && OkHue(eveningTop) > 285.0f &&
          OkHue(eveningTop) < 330.0f);
    {
        // the clouds of the evening (6.3): a cool grey-violet body darker than the sky round it (the bare sky and the pink of the
        // rings 1.1 radians from the sun, toward the right edge of the view of the harbour from the pier), a coral or gold rim on the sun's side
        const dl::LightingSet evening = ShippedSet(dl::kLightEvening);
        const float3 sun = normalize(float3(evening.toLight[0], evening.toLight[1], evening.toLight[2]));
        const float3 side = normalize(Cross(sun, float3(0.0f, 1.0f, 0.0f)));
        const float3 ray = normalize(sun * std::cos(1.1f) + side * std::sin(1.1f));
        const float3 top(evening.skyTop[0], evening.skyTop[1], evening.skyTop[2]);
        const float3 horizon(evening.horizon[0], evening.horizon[1], evening.horizon[2]);
        const float3 bare = lerp(horizon, top, smoothstep(0.0f, evening.skyBand, ray.y));
        const float3 ringed = onScreen(dl::kLightEvening, SkySunRings(StyleSky(bare, ray.y, StyleOf(settings, evening)), ray, sun));
        const float sky = std::min(OkLab(ringed).x, std::min(OkLab(skyAt(dl::kLightEvening, 0.3f)).x, OkLab(skyAt(dl::kLightEvening, 0.6f)).x));
        const float3 shaded = cloudSeen(dl::kLightEvening, false, false);
        // the side toward the sun inside the cloud, and its rim, 0.8 radians from the sun (in the peach of the rings)
        const float3 litAway = cloudSeen(dl::kLightEvening, true, false);
        const float3 rimRay = normalize(sun * std::cos(0.8f) + side * std::sin(0.8f));
        const float3 rimBare = lerp(horizon, top, smoothstep(0.0f, evening.skyBand, rimRay.y));
        const float3 rimSky =
            onScreen(dl::kLightEvening, SkySunRings(StyleSky(rimBare, rimRay.y, StyleOf(settings, evening)), rimRay, sun));
        const float3 rim = cloudSeen(dl::kLightEvening, true, true);
        std::printf("  evening: sky L %.3f; a cloud L %.3f C %.3f h %.0f in its shade, L %.3f lit on the sun's side; its rim L %.3f C "
                    "%.3f h %.0f over a sky of L %.3f\n",
                    Show(sky), Show(OkLab(shaded).x), Show(OkChroma(shaded)), Show(OkHue(shaded)), Show(OkLab(litAway).x),
                    Show(OkLab(rim).x), Show(OkChroma(rim)), Show(OkHue(rim)), Show(OkLab(rimSky).x));
        CHECK(OkLab(shaded).x < sky - 0.06f && OkLab(litAway).x < sky - 0.04f);
        // the rim set apart from the bright peach sky behind it by its colour (a rim brighter than that sky would pass the knee and go
        // grey: the chroma below is the rule kept), and far over the dark body it edges
        const float3 rimLab = OkLab(rim);
        const float3 skyLab = OkLab(rimSky);
        const float apart = std::sqrt((rimLab.x - skyLab.x) * (rimLab.x - skyLab.x) + (rimLab.y - skyLab.y) * (rimLab.y - skyLab.y) +
                                      (rimLab.z - skyLab.z) * (rimLab.z - skyLab.z));
        std::printf("  evening: the rim %.3f from the sky behind it in OKLab\n", Show(apart));
        CHECK(apart > 0.06f && OkLab(rim).x > OkLab(shaded).x + 0.2f);
        CHECK(OkChroma(shaded) < 0.08f && OkHue(shaded) > 270.0f && OkHue(shaded) < 330.0f);
        // a coral or gold rim of a clear colour (the grey of a light over the knee kept off it: chroma over 0.10)
        CHECK(OkHue(rim) > 20.0f && OkHue(rim) < 85.0f && OkChroma(rim) > 0.10f && OkLab(rim).x > OkLab(shaded).x + 0.1f);
    }
    // the storm night: no stars; a near-grey blue of chroma 0.02 to 0.03 in its middle tones (L 0.32 to 0.36): the zenith keeps
    // that chroma, the paler horizon a little under it, and the two lie a little either side of that lightness
    const dl::LightingSet storm = ShippedSet(dl::kLightNight);
    CHECK(storm.stars == 0.0f);
    for (const bool zenith : {true, false})
    {
        const float3 sky = skySeen(dl::kLightNight, zenith);
        CHECK(OkChroma(sky) > 0.015f && OkChroma(sky) < 0.035f && OkLab(sky).x > 0.28f && OkLab(sky).x < 0.40f);
        CHECK(OkHue(sky) > 220.0f && OkHue(sky) < 280.0f); // still a blue
    }
    const float3 stormTop = skySeen(dl::kLightNight, true);
    CHECK(OkChroma(stormTop) > 0.02f && OkChroma(stormTop) < 0.03f);
    // the clear night: a bright ultramarine (hue 250 to 265) more saturated than the land's 0.06 to 0.12, chroma 0.12 to 0.18, and
    // brighter, the zenith and the band over the horizon alike; the zenith at the saturated end of the range (over 0.15)
    const float3 clearTop = skySeen(dl::kLightClear, true);
    for (const bool zenith : {true, false})
    {
        const float3 sky = skySeen(dl::kLightClear, zenith);
        CHECK(OkHue(sky) > 250.0f && OkHue(sky) < 265.0f && OkChroma(sky) > 0.12f && OkChroma(sky) < 0.18f);
    }
    CHECK(OkChroma(clearTop) > 0.15f);
    CHECK(OkLab(clearTop).x > 0.36f && OkLab(skySeen(dl::kLightClear, false)).x > OkLab(clearTop).x);

    // the windows (6.11): the share lit by the draw of each window (scene::WindowDraw), over the 254 windows of the town: about a
    // quarter on the clear night, and about a quarter of every eight windows in a row (the windows of a front); none on the storm
    // night, where only the glass of the church and of the radio dial glows (a material of its own, tools/map/island/spec.py
    // WINDOWS), and none by day
    const auto litShare = [](float share, int first, int count)
    {
        int lit = 0;
        for (int w = first; w < first + count; ++w)
        {
            lit += WindowLit(dl::scene::WindowDraw(w), share) > 0.5f ? 1 : 0;
        }
        return static_cast<float>(lit) / static_cast<float>(count);
    };
    const float clearShare = ShippedSet(dl::kLightClear).windows;
    std::printf("  windows lit: noon %.3f, evening %.3f, night %.3f, clear %.3f\n", Show(litShare(ShippedSet(dl::kLightNoon).windows, 0, 254)),
                Show(litShare(ShippedSet(dl::kLightEvening).windows, 0, 254)), Show(litShare(ShippedSet(dl::kLightNight).windows, 0, 254)),
                Show(litShare(clearShare, 0, 254)));
    CHECK(litShare(clearShare, 0, 254) > 0.22f && litShare(clearShare, 0, 254) < 0.28f);
    for (int first = 0; first + 8 <= 254; ++first)
    {
        const float row = litShare(clearShare, first, 8);
        CHECK(row >= 1.0f / 8.0f && row <= 3.0f / 8.0f); // one to three of any eight in a row
    }
    CHECK(litShare(ShippedSet(dl::kLightNight).windows, 0, 254) == 0.0f && litShare(ShippedSet(dl::kLightNoon).windows, 0, 254) == 0.0f &&
          litShare(ShippedSet(dl::kLightEvening).windows, 0, 254) == 0.0f);
    // ... amber: a warm hue of OKLab 50 to 80, saturated
    const float3 amber(clear.windowColour[0], clear.windowColour[1], clear.windowColour[2]);
    std::printf("  a lit window: OKLab L %.3f C %.3f h %.0f\n", Show(OkLab(amber).x), Show(OkChroma(amber)), Show(OkHue(amber)));
    CHECK(OkHue(amber) > 50.0f && OkHue(amber) < 80.0f && OkChroma(amber) > 0.10f && clear.windowGlow > 0.5f);
    // by day the glass mirrors the sky in the moment's colour (6.12): a dark glass seen straight on takes the hue of the sky a
    // little over the horizon, and most of its lightness
    for (const int day : {dl::kLightNoon, dl::kLightEvening})
    {
        const dl::LightingSet set = ShippedSet(day);
        const float3 top(set.skyTop[0], set.skyTop[1], set.skyTop[2]);
        const float3 horizon(set.horizon[0], set.horizon[1], set.horizon[2]);
        const float3 sky = lerp(horizon, top, smoothstep(0.0f, set.skyBand, 0.15f));
        const float3 glass = GlassMirror(float3(0.010f, 0.013f, 0.019f), sky, 1.0f);
        const float apart = std::fabs(OkHue(glass) - OkHue(sky));
        std::printf("  %s: the glass h %.0f L %.3f, the sky h %.0f L %.3f\n", dl::kLightingNames[day], Show(OkHue(glass)),
                    Show(OkLab(glass).x), Show(OkHue(sky)), Show(OkLab(sky).x));
        CHECK(std::min(apart, 360.0f - apart) < 12.0f && OkLab(glass).x > 0.75f * OkLab(sky).x);
    }

    // a colour as "#RRGGBB" or as three numbers (sRGB, made linear); a direction as three numbers; nonsense pulled in
    dl::Config t;
    t.ParseString("[light.noon]\nsky_top = #8F69DA   # a note\nhorizon = 1, 0.5 0\nbounce = 0.2 0.2\n"
                  "to_light = 0 0 0\nsun = 99\nfog = abc\nlook_saturation = 0.1\n");
    const dl::LightingSet n = dl::ReadLightingSet(t, dl::kLightNoon);
    const dl::LightingSet d{};
    CHECK(Near(n.skyTop[0], Linear(143.0f / 255.0f), 1.0e-6f) && Near(n.skyTop[2], Linear(218.0f / 255.0f), 1.0e-6f));
    CHECK(n.horizon[0] == 1.0f && Near(n.horizon[1], Linear(0.5f), 1.0e-6f) && n.horizon[2] == 0.0f);
    CHECK(n.bounce[0] == d.bounce[0] && n.bounce[1] == d.bounce[1]); // two numbers: the default
    CHECK(n.toLight[1] == 1.0f && n.toLight[0] == 0.0f);             // no direction: the light from overhead
    CHECK(n.sun == 4.0f && n.fog == d.fog && n.saturation == 0.5f);
    float v[3] = {7.0f, 7.0f, 7.0f};
    CHECK(!dl::lighting_detail::ParseTriple("#12345", v) && !dl::lighting_detail::ParseTriple("1 2 3 4", v) &&
          !dl::lighting_detail::ParseTriple("#12345G", v) && !dl::lighting_detail::ParseTriple("# 12345", v) &&
          !dl::lighting_detail::ParseTriple("#-00001", v) && !dl::lighting_detail::ParseTriple("#+FFFFF", v) &&
          v[0] == 7.0f); // six hex digits and nothing else: no space, no sign
    // --light takes the four names and nothing else
    CHECK(dl::LightingByName("noon") == dl::kLightNoon && dl::LightingByName("clear") == dl::kLightClear &&
          dl::LightingByName("dawn") == -1 && dl::LightingByName("") == -1);
}

// ---- 9. a very bright light (6.10, S3d)
// The soft shoulder keeps the hue of a light that it bends, so a lamp on a pale ground, far over the
// knee, came out as one flat orange whatever its brightness: 246 to 253 of 255 for every input from 1.3 to 3.2, with no
// blue. StyleGrade now pulls a light that is far over the knee toward the grey of its own brightness (`highlight`),
// so that it keeps a grade: paler the brighter it is.
void TestHighlight()
{
    StyleParams look = Neutral();
    look.saturation = 1.12f;
    look.contrast = 1.14f;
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
    // the flat orange: lights of 1.3 and 3.2 on the paving of the evening that the shoulder made one colour now differ, with blue
    const float3 paving(0.55f, 0.43f, 0.28f); // the evening, in linear light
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
    std::printf("  pool on the paving of the evening, lamp 1.3 and 3.2: now (%.2f %.2f %.2f) (%.2f %.2f %.2f), before (%.2f %.2f "
                "%.2f) (%.2f %.2f %.2f)\n",
                Show(lo.x), Show(lo.y), Show(lo.z), Show(hi.x), Show(hi.y), Show(hi.z), Show(flatLo.x), Show(flatLo.y),
                Show(flatLo.z), Show(flatHi.x), Show(flatHi.y), Show(flatHi.z));
    CHECK(Near(flatHi.y, flatLo.y, 0.12f) &&
          flatHi.z < flatLo.z + 0.12f);                // before: the light of 1.3 and of 3.2 are one colour
    CHECK(hi.y > lo.y + 0.12f && hi.z > lo.z + 0.25f); // now they are not: the hot centre is paler
    CHECK(hi.z / hi.x > 0.5f && lo.z / lo.x < 0.4f);   // pale amber in the middle, orange at the edge
    CHECK(hi.x <= 1.0f && hi.y <= 1.0f && hi.z <= 1.0f && lo.z > 0.0f); // and nothing is out of range
}

// ---- 10. the rain of the storm night (docs/DESIGN.md 6.11) shaders/rain.hlsli run as C++: the drops that live in the world (their
// number, their place in a box that follows the camera, the fall, the thickness on the screen, the light of the lamps,
// the shelter of the moon), the dry circle, the wet look and the sky under cloud; src/render/RainSettings.h:
// the keys of [rain], the registers of the drops pass and the numbers of the wet look; and the look of the storm night in the rain
// against the numbers of 6.10.

void TestRainMaths()
{
    // the hash of a cell
    double sum1 = 0.0;
    int low = 0;
    bool range = true;
    const int cells = 200;
    for (int i = 0; i < cells; ++i)
    {
        for (int j = 0; j < cells; ++j)
        {
            const float a = static_cast<float>(i);
            const float b = static_cast<float>(j);
            const float h1 = RainHash(a, b);
            range = range && h1 >= 0.0f && h1 < 1.0f;
            sum1 += static_cast<double>(h1);
            low += h1 < 0.25f ? 1 : 0;
        }
    }
    const double total = static_cast<double>(cells) * cells;
    CHECK(range);
    CHECK(sum1 / total > 0.47 && sum1 / total < 0.53); // spread evenly
    CHECK(static_cast<double>(low) / total > 0.22 && static_cast<double>(low) / total < 0.28);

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
        CHECK(RainDropAlpha(0.5f, 1.0f, 1.0f, 1.0f, 1.0f) == 0.5f && RainDropAlpha(0.0f, 1.0f, 1.0f, 1.0f, 1.0f) == 0.0f);
        CHECK(RainDropAlpha(0.5f, 0.0f, 1.0f, 1.0f, 1.0f) == 0.0f && RainDropAlpha(0.5f, 1.0f, 0.0f, 1.0f, 1.0f) == 0.0f &&
              RainDropAlpha(0.5f, 1.0f, 1.0f, 0.0f, 1.0f) == 0.0f && RainDropAlpha(0.5f, 1.0f, 1.0f, 1.0f, 0.0f) == 0.0f);
        CHECK(RainDropAlpha(5.0f, 1.0f, 1.0f, 1.0f, 1.0f) == 1.0f &&
              Near(RainDropAlpha(0.8f, 0.5f, 0.5f, 1.0f, 1.0f), 0.2f, 1.0e-6f));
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
        // the pictures of the play-test: a drop 20 m from the lamps is not lit at all, one 2 m from a lamp is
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

    // ---- the shape of a streak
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
        // the shelter: the moon reaches a point, the rain does; the moon does not, the rain does not
        CHECK(RainShelter(1.0f, 1.0f) == 1.0f && RainShelter(0.0f, 1.0f) == 0.0f &&
              Near(RainShelter(0.25f, 1.0f), 0.25f, 1.0e-6f));
        CHECK(RainShelter(0.0f, 0.0f) == 1.0f &&
              Near(RainShelter(0.0f, 0.5f), 0.5f, 1.0e-6f));                        // a strength of 0 is no shelter
        CHECK(RainShelter(-1.0f, 1.0f) == 0.0f && RainShelter(3.0f, 1.0f) == 1.0f); // out of range is pulled in
    }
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
    CHECK(Near3(RainReflect(sky, 0.0f), float3(0, 0, 0), 0.0f) && Near3(RainReflect(sky, 1.0f), sky * 0.3f, 1.0e-6f) &&
          RainReflect(sky, 0.5f).z < RainReflect(sky, 1.0f).z);
    CHECK(RainSheenStrength(0.0f, 0.0f) == 0.0f && RainSheenStrength(0.7f, 0.0f) == 0.7f &&
          Near(RainSheenStrength(0.0f, 1.0f), 0.45f, 1.0e-6f) &&
          RainSheenStrength(0.9f, 1.0f) == 0.9f); // a face that shone keeps its shine
    CHECK(RainSheenPower(8.0f, 0.0f) == 8.0f && Near(RainSheenPower(8.0f, 1.0f), 28.0f, 1.0e-4f) &&
          RainSheenPower(100.0f, 1.0f) == 100.0f);
    // the peak of the sheen is bent on a wet face: the same under the knee and on a dry face, only rising, never past the limit
    bool rising = true;
    for (float s = 0.0f; s < 1.0f; s += 0.01f)
    {
        rising = rising && RainSheenLimit(s + 0.01f, 1.0f) > RainSheenLimit(s, 1.0f);
    }
    CHECK(rising && RainSheenLimit(RAIN_SHEEN_KNEE, 1.0f) == RAIN_SHEEN_KNEE && RainSheenLimit(0.45f, 0.0f) == 0.45f &&
          RainSheenLimit(0.45f, 1.0f) < RAIN_SHEEN_KNEE + RAIN_SHEEN_OVER);
    // the grain of the wet stone keeps the light of a lamp's streak as it fades with the footprint of a pixel: the average that is
    // left where it is gone is that of the grain in full
    double grain = 0.0;
    for (int i = 0; i < 90000; ++i)
    {
        grain += RainFilmGrain(0.0137f * static_cast<float>(i % 300), 0.0137f * static_cast<float>(i / 300), 0.0f);
    }
    CHECK(Near(static_cast<float>(grain / 90000.0), RAIN_GRAIN_MEAN, 0.02f) &&
          Near(RainFilmGrain(1.23f, 4.56f, 0.1f), RAIN_GRAIN_MEAN, 1.0e-6f));
    // ---- the sky under cloud
    CHECK(Near3(RainOvercast(sky, 0.0f), sky, 0.0f));
    const float3 night(0.10f, 0.14f, 0.30f);
    const float3 flat = RainOvercast(night, 1.0f);
    const float3 grey(0.2126f, 0.7152f, 0.0722f);
    CHECK(Chroma(flat) < Chroma(night) && dot(flat, grey) > 0.9f * dot(night, grey) &&
          dot(flat, grey) <= dot(night, grey) + 1.0e-6f); // greyer, a little darker
    CHECK(Near3(RainOvercast(night, 5.0f), flat, 0.0f) && RainOvercast(night, 0.5f).z < night.z &&
          RainOvercast(night, 0.5f).z > flat.z);
    // the film of water on the level stone (6.11): none in the dry and none on a slope or a wall, everywhere on level ground in the rain
    // and never the same everywhere; a low eye sees more of what it mirrors
    float thin = 1.0f;
    float thick = 0.0f;
    for (int i = 0; i < 400; ++i)
    {
        const float f = RainFilm(1.7f * static_cast<float>(i % 20), 1.7f * static_cast<float>(i / 20), 1.0f, 1.0f);
        thin = std::min(thin, f);
        thick = std::max(thick, f);
    }
    CHECK(thin >= RAIN_FILM_LEAST - 1.0e-4f && thick > 0.9f && thick <= 1.0f);
    CHECK(RainFilm(3.0f, 4.0f, 1.0f, 0.0f) == 0.0f && RainFilm(3.0f, 4.0f, 0.9f, 1.0f) == 0.0f && RainFilm(3.0f, 4.0f, 0.0f, 1.0f) == 0.0f);
    CHECK(RainFilmMirror(0.15f) > 2.0f * RainFilmMirror(0.6f) && RainFilmMirror(0.0f) < 0.75f);
    // the map of the cover: the depth of a height, 0 at the near plane and 1 at the far one, the lower the deeper
    CHECK(COVER_TOP == dl::kCoverTop && COVER_DEEP == dl::kCoverDeep);
    CHECK(CoverDepth(COVER_TOP) == 0.0f && CoverDepth(COVER_TOP - COVER_DEEP) == 1.0f && CoverDepth(1.0f) > CoverDepth(5.0f));
    // the town in the wet ground: puddles and stone both stand on a square of 40 m, and the noise has no step from one cell to the next
    int puddles = 0;
    int stones = 0;
    for (int i = 0; i < 1600; ++i)
    {
        const float puddle = WetPuddle(static_cast<float>(i % 40), static_cast<float>(i / 40) - 20.0f);
        puddles += puddle > 0.9f ? 1 : 0;
        stones += puddle < 0.1f ? 1 : 0;
    }
    CHECK(puddles > 160 && stones > 160);
    for (int i = -60; i < 60; ++i)
    {
        const float line = static_cast<float>(i);
        CHECK(Near(WetNoise(line - 1.0e-3f, 0.3f), WetNoise(line + 1.0e-3f, 0.3f), 1.0e-3f) &&
              Near(WetNoise(0.3f, line - 1.0e-3f), WetNoise(0.3f, line + 1.0e-3f), 1.0e-3f));
    }
    // ... an image on level ground and on none that is steep; a pattern is drawn while a pixel is small beside it
    CHECK(WetLevel(1.0f) == 1.0f && WetLevel(0.93f) == 0.0f && WetDetail(0.01f, 0.2f) == 1.0f && WetDetail(0.2f, 0.2f) == 0.0f);
    // ... sharp at the foot of what it mirrors, longer the farther that stands behind the ground, and never past the lobe of the wet grain
    CHECK(WetSpread(5.0f, 0.0f, 0.5f) == 0.0f && WetSpread(5.0f, 1.0f, 0.5f) < WetSpread(5.0f, 10.0f, 0.5f) &&
          WetSpread(5.0f, 1000.0f, 0.5f) < WET_STREAK);
    // a lamp's image on the film: a faint one as it is, a strong one near a limit it never passes, its hue kept
    const float3 image(0.9f, 0.6f, 0.3f);
    CHECK(Near3(RainFilmLimit(image * 0.001f), image * 0.001f, 1.0e-5f));
    CHECK(dot(RainFilmLimit(image * 100.0f), float3(0.2126f, 0.7152f, 0.0722f)) < RAIN_FILM_MOST);
    CHECK(Near(RainFilmLimit(image).x / RainFilmLimit(image).z, 3.0f, 1.0e-4f));
    CHECK(RainMoonCore(0.0f) == 1.0f && RainMoonCore(1.0f) == 0.0f && RainMoonGlow(0.0f) == 1.0f && RainMoonGlow(1.0f) == 0.0f);
    CHECK(RainMoonCore(0.6f) < RainMoonCore(0.3f) &&
          RainMoonGlow(0.6f) == 0.0f); // no round light behind the clouds, only their brighter edges

    // ---- the look of the storm night in the rain, against the numbers of 6.10 (the same flat face as TestLook: the light of the
    // model, the palette)
    dl::LightingSettings set;
    const bool read = ShippedSettings(set);
    CHECK(read);
    if (!read)
    {
        return;
    }
    const dl::RainSettings shippedRain = [&]
    {
        dl::Config c;
        return ShippedConfig(c) ? dl::ReadRainSettings(c) : dl::RainSettings{};
    }();
    const dl::LightingSet storm = ShippedSet(dl::kLightNight); // the storm night: the set with rain
    const dl::RainWet w = dl::MakeWet(shippedRain, storm.rain, false);
    const StyleParams style = StyleOf(set, storm);
    const dl::town::TownData* town = ShippedTown();
    CHECK(town != nullptr);
    if (town == nullptr)
    {
        return;
    }
    // the moon of the night as the game makes it (render/ModelsScene.cpp MakeFrame)
    const float3 toLight = normalize(float3(storm.toLight[0], storm.toLight[1], storm.toLight[2]));
    const float3 lightColor =
        float3(storm.sunColour[0], storm.sunColour[1], storm.sunColour[2]) * storm.sun;
    const float3 zenith(storm.skyTop[0], storm.skyTop[1], storm.skyTop[2]);
    const float3 none(0, 0, 0);
    // the storm night with `wetValue` (0: dry): the albedo darkened, the sky reflected, as shaders/models.hlsl PSMain does
    const auto seenNight = [&](const float3& albedoSrgb, const float3& n, float sun, float wetValue)
    {
        const float3 albedo0(Linear(albedoSrgb.x), Linear(albedoSrgb.y), Linear(albedoSrgb.z));
        const float wetness = RainWetness(n.y, wetValue);
        const float3 skyLight = SkyLightOn(storm, n);
        const float3 c = StyleShade(RainDarken(albedo0, wetness), n, toLight, n, skyLight, lightColor, sun, 0.0f, 0.0f,
                                    none, none, 1.0f, style) +
                         RainReflect(zenith, wetness);
        return SoftShoulder(StyleGrade(c * set.exposure, style, 0.0f, 0.0f), set.knee);
    };
    const float3 paving = TownColour(*town, "rubble", 1); // the materials of TestLook
    const float3 roofNight = TownColour(*town, "pot", 1);
    const float3 up(0, 1, 0);
    const float3 side(0, 0, 1);
    const float groundDry = LStar(seenNight(paving, up, 1.0f, 0.0f));
    const float groundWet = LStar(seenNight(paving, up, 1.0f, w.wet));
    const float castWet = LStar(seenNight(paving, up, 1.0f - set.shadowStrength, w.wet));
    const float roofCastWet = LStar(seenNight(roofNight, up, 1.0f - set.shadowStrength, w.wet));
    const float roofWallWet = LStar(seenNight(roofNight, side, 0.0f, w.wet));
    std::printf("  rain night: ground L* %.1f (dry %.1f), ground in a shadow %.1f, roof in a shadow %.1f, roof wall in the "
                "dark %.1f\n",
                Show(groundWet), Show(groundDry), Show(castWet), Show(roofCastWet), Show(roofWallWet));
    CHECK(w.wet > 0.9f);
    CHECK(groundWet < groundDry && groundWet >= 28.0f &&
          groundWet <= 45.0f);                           // wet stone is darker, and still not pale or dark (TestLook)
    CHECK(castWet >= 15.0f);                             // a shadow with the rain on is a deep blue, not black
    CHECK(roofCastWet >= 14.0f && roofWallWet >= 11.0f); // and the deepest dark is not below L* 12
    // the horizon of the storm night in the rain
    const float3 horizonLin(storm.horizon[0], storm.horizon[1], storm.horizon[2]);
    const auto graded = [&](const float3& c)
    { return SoftShoulder(StyleGrade(c * set.exposure, style, 0.0f, 0.0f), set.knee); };
    const float3 skyRain = graded(RainOvercast(StyleSky(horizonLin, 0.0f, style), w.overcast));
    CHECK(Chroma(skyRain) < Chroma(graded(StyleSky(horizonLin, 0.0f, style)))); // and it is greyer than the clear sky
    // the evening has no rain: its numbers are the ones of TestLook
    const dl::RainWet wetEvening = dl::MakeWet(shippedRain, ShippedSet(dl::kLightEvening).rain, false);
    CHECK(wetEvening.wet == 0.0f && wetEvening.overcast == 0.0f && wetEvening.fogScale == 1.0f);
}

// ---- 11. the sea and the halos in the rain (docs/DESIGN.md 6.11) shaders/rain.hlsli as C++: the glint of the moon on the sea
// under cloud and the halos of the lamps in wet air.
void TestRainWater()
{
    // ---- the sea under cloud: no glint; the evening (an overcast of 0) is as it was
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
    // the rain of the storm night: none at all. The first version kept 0.16 of it and a few hundred dashes of it were still on the
    // sea from the air
    CHECK(RainGlint(0.6f) == 0.0f && RainGlint(0.5f) == 0.0f && RainGlint(0.2f) > 0.0f && RainGlint(0.2f) < 1.0f);
    // ---- the halos of the lamps: 30% stronger in the wet, as they were in the evening and in the plain view
    CHECK(RainHaloBoost(0.0f) == 1.0f && Near(RainHaloBoost(1.0f), 1.3f, 1.0e-6f) &&
          RainHaloBoost(5.0f) == RainHaloBoost(1.0f) && RainHaloBoost(-1.0f) == 1.0f);
    CHECK(RainHaloBoost(0.5f) > 1.0f && RainHaloBoost(0.5f) < RainHaloBoost(1.0f));
}

// ---- the splashes on the ground (6.11)
void TestSplashes()
{
    // the clock of the rain comes back to 0 on a whole number of falls: no splash is cut off there
    CHECK(Near(300.0f / SPLASH_EVERY, std::round(300.0f / SPLASH_EVERY), 1.0e-3f) && SPLASH_LIFE < SPLASH_EVERY);
    // whole as the drop falls, gone at the end of its life, never stronger with age; the tick leaves the ground and its tail never passes its head
    CHECK(SplashAge(0.0f, 0.0f) == 0.0f && Near(SplashAge(SPLASH_LIFE, 0.0f), 1.0f, 1.0e-5f) && SplashLeft(0.0f) == 1.0f && SplashLeft(1.0f) == 0.0f &&
          SplashLeft(3.0f) == 0.0f);
    CHECK(SplashHead(0.0f) == 0.0f && SplashTail(0.0f) == 0.0f && Near(SplashHead(1.0f), 1.0f, 1.0e-6f) && SplashTail(1.0f) > 0.5f);
    bool ordered = true;
    for (float age = 0.0f; age < 1.0f; age += 0.02f)
    {
        ordered = ordered && SplashTail(age) <= SplashHead(age) && SplashLeft(age + 0.02f) <= SplashLeft(age);
    }
    CHECK(ordered);
    // the number of the fall changes only between two splashes, so none jumps while it is seen
    bool steady = true;
    for (int i = 0; i < 3000; ++i)
    {
        const float t = 0.01f * static_cast<float>(i);
        const bool seen = SplashAge(t, 0.37f) < 1.0f && SplashAge(t + 0.01f, 0.37f) < 1.0f;
        const bool older = SplashAge(t + 0.01f, 0.37f) > SplashAge(t, 0.37f);
        steady = steady && (!seen || !older || SplashRound(t, 0.37f) == SplashRound(t + 0.01f, 0.37f));
    }
    CHECK(steady);
    // on the line of a tick the distance is 0, beside it as far as the step beside it
    CHECK(Near(SplashTickDistance(0.0f, 0.4f * SPLASH_TALL, 0.0f, SPLASH_TALL, 0.4f), 0.0f, 1.0e-6f) &&
          Near(SplashTickDistance(0.01f, 0.4f * SPLASH_TALL, 0.0f, SPLASH_TALL, 0.4f), 0.01f, 1.0e-6f));
    // an old tick has sunk: the height its head had half way through its life is empty at the end
    CHECK(SplashTickDistance(0.0f, 0.55f * SPLASH_TALL, 0.0f, SPLASH_TALL, 0.5f) < 1.0e-6f && SplashTickDistance(0.0f, 0.55f * SPLASH_TALL, 0.0f, SPLASH_TALL, 1.0f) > 0.1f * SPLASH_TALL);
    // on level things over the sea only; the map of the cover gives the height of the roof over a room, never that of the floor under it
    CHECK(SplashLands(1.0f, 1.0f, 0.0f) && !SplashLands(1.0f, 1.0f + SPLASH_LEVEL, 0.0f) && !SplashLands(0.1f, 0.1f, 0.0f));
    CHECK(Near(CoverHeight(CoverDepth(24.6f)), 24.6f, 1.0e-4f));
    // none far away and none where the crown is a dot
    CHECK(SplashFade(4.0f, 270.0f) == 1.0f && SplashFade(SPLASH_FAR, 270.0f) == 0.0f && SplashFade(4.0f, 8.0f / SPLASH_TALL) == 0.0f);
    // the registers: a strength in the storm, none in a dry set, in the plain view and with the key at 0
    dl::RainSettings s;
    const dl::RainView v;
    CHECK(dl::MakeRainDrops(s, 1.0f, false, v).look[3] > 0.0f && dl::MakeRainDrops(s, 0.0f, false, v).look[3] == 0.0f &&
          dl::MakeRainDrops(s, 1.0f, true, v).look[3] == 0.0f);
    s.splash = 0.0f;
    CHECK(dl::MakeRainDrops(s, 1.0f, false, v).look[3] == 0.0f);
}

void TestRainSettings()
{
    const dl::RainSettings d;
    // the storm night begins after the rain (6.11): a few drops, a cleared sky, little more fog; the stone stays wet
    CHECK(d.amount == 1.0f && d.density == 0.08f && d.wet == 1.0f && d.overcast == 1.0f && d.fog == 0.08f);
    CHECK(d.slant == 0.5f && d.shelter == 1.0f && d.glow == 1.0f);
    CHECK(d.glowReach == 4.5f && d.fade == 0.025f && d.thinFrom == 8.0f && d.thinTo == 45.0f && d.thinKeep == 0.12f);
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
    bad.wet = -3.0f;
    bad.overcast = 7.0f;
    bad.fog = std::numeric_limits<float>::infinity();
    const dl::RainSettings fixed = dl::Sanitize(bad);
    CHECK(fixed.amount == 1.0f && fixed.density == 0.0f && fixed.speed == 0.3f && fixed.length == 1.8f &&
          fixed.width == d.width);
    CHECK(fixed.alpha == 1.0f && fixed.slant == 0.0f && fixed.shelter == 1.0f && fixed.glow == d.glow);
    CHECK(fixed.wet == 0.0f && fixed.overcast == 1.0f && fixed.fog == d.fog);
    dl::Config c;
    c.ParseString("[rain]\namount = 0.5\ndensity = 1.1\nwet = abc\nfog = 0.1\nslant = 0.2\nshelter = 0.5\n"
                  "glow = 1.5\n");
    const dl::RainSettings r = dl::ReadRainSettings(c);
    CHECK(r.amount == 0.5f && r.density == 1.1f && r.wet == d.wet && r.fog == 0.1f && r.speed == d.speed);
    CHECK(r.slant == 0.2f && r.shelter == 0.5f && r.glow == 1.5f);
    dl::Config c2;
    c2.ParseString("[rain]\nglow_reach = 6\nfade = 0.05\nthin_from = 10\nthin_to = 30\nthin_keep = 0.4\n");
    const dl::RainSettings r2 = dl::ReadRainSettings(c2);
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
        CHECK(Near(f.width, d.width, e) && Near(f.alpha, d.alpha, e));
        CHECK(Near(f.wet, d.wet, e) && Near(f.overcast, d.overcast, e) && Near(f.fog, d.fog, e));
        CHECK(Near(f.slant, d.slant, e) && Near(f.shelter, d.shelter, e) && Near(f.glow, d.glow, e));
        CHECK(Near(f.glowReach, d.glowReach, e) && Near(f.fade, d.fade, e) && Near(f.thinFrom, d.thinFrom, e));
        CHECK(Near(f.thinTo, d.thinTo, e) && Near(f.thinKeep, d.thinKeep, e));
    }
    // ---- what the model shader gets: a dry set and the plain view are dry, a set with rain is wet, the master scales it
    const dl::RainWet a = dl::MakeWet(d, 0.0f, false);
    const dl::RainWet plain = dl::MakeWet(d, 1.0f, true);
    const dl::RainWet b = dl::MakeWet(d, 1.0f, false);
    CHECK(a.wet == 0.0f && a.overcast == 0.0f && a.fogScale == 1.0f && plain.wet == 0.0f && plain.overcast == 0.0f &&
          plain.fogScale == 1.0f);
    CHECK(b.wet == d.wet * d.amount && b.overcast == d.overcast * d.amount &&
          Near(b.fogScale, 1.0f + d.fog * d.amount, 1.0e-6f));
    dl::RainSettings half;
    half.amount = 0.5f;
    CHECK(Near(dl::MakeWet(half, 1.0f, false).wet, 0.5f * d.wet, 1.0e-6f) &&
          Near(dl::MakeWet(half, 1.0f, false).fogScale, 1.0f + 0.5f * d.fog, 1.0e-6f));
    dl::RainSettings none;
    none.amount = 0.0f;
    CHECK(dl::MakeWet(none, 1.0f, false).wet == 0.0f &&
          dl::MakeWet(none, 1.0f, false).fogScale == 1.0f); // no rain: nothing changes
    CHECK(Near(dl::MakeWet(d, 0.5f, false).wet, 0.5f * d.wet, 1.0e-6f)); // a set with half the rain: half the wet
    CHECK(dl::MakeWet(d, 7.0f, false).wet == b.wet);                     // more than all of it is all of it

    // ---- the direction of the fall: straight down, along the light, or in between; a light that does not go down
    // gives straight down
    const float moonLength = std::sqrt(0.30f * 0.30f + 0.80f * 0.80f + 0.52f * 0.52f);
    const float moonlight[3] = {0.30f / moonLength, -0.80f / moonLength,
                                0.52f / moonLength}; // the way the moonlight of the storm night travels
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
    v.tanUp = 0.7f;
    v.widthPixels = 1600.0f;
    v.heightPixels = 900.0f;
    v.time = 12.5f;
    v.travel[0] = moonlight[0];
    v.travel[1] = moonlight[1];
    v.travel[2] = moonlight[2];
    v.seaLevel = -6.0f;
    dl::RainSettings full; // the counts at a density of 1 (the default is the few drops after the rain)
    full.density = 1.0f;
    const dl::RainDropConstants cd = dl::MakeRainDrops(full, 1.0f, false, v);
    CHECK(cd.view[0] == 1600.0f && cd.view[1] == 900.0f && cd.view[2] == 0.7f && cd.view[3] == -6.0f &&
          cd.fall[3] == 12.5f);
    CHECK(Near(cd.fall[0] * cd.fall[0] + cd.fall[1] * cd.fall[1] + cd.fall[2] * cd.fall[2], 1.0f, 1.0e-5f) &&
          cd.fall[1] < -0.8f && cd.fall[1] > -1.0f);
    CHECK(cd.counts[0] == dl::kRainNear && cd.counts[1] == dl::kRainMiddle && cd.counts[2] == dl::kRainFar &&
          cd.counts[3] == dl::kSplashSide);
    CHECK(dl::RainDropInstances(cd) == static_cast<int>(dl::kRainNear + dl::kRainMiddle + dl::kRainFar));
    CHECK(cd.counts[0] < cd.counts[1] && cd.counts[1] < cd.counts[2]); // few near, more and more farther
    CHECK(cd.boxA[0] < cd.boxB[0] && cd.boxB[0] < cd.boxC[0] && cd.boxA[1] < cd.boxB[1] &&
          cd.boxB[1] < cd.boxC[1]); // boxes of 10, 30, 80 m
    CHECK(cd.boxA[2] < cd.boxB[2] && cd.boxB[2] < cd.boxC[2] && cd.boxA[3] < cd.boxB[3] &&
          cd.boxB[3] < cd.boxC[3]); // longer and thicker far
    CHECK(cd.look[0] > cd.look[1] && cd.look[1] > cd.look[2] && cd.look[2] > 0.0f && cd.look[0] < 1.0f); // but fainter
    CHECK(cd.speed[0] > 6.0f && cd.speed[0] < cd.speed[2] && cd.speed[2] < 15.0f); // about 9 m/s: a real drop
    CHECK(cd.tint[2] > cd.tint[0] && cd.tint[3] == 1.0f && cd.more[3] == 1.0f); // a pale blue, the lamps, the shelter
    // light, distance and height: the registers of the three, and the way back to what they were
    CHECK(cd.more[0] == d.glowReach && cd.more[1] == d.fade && cd.more[2] == 1.0f); // on the ground: the whole rain
    dl::RainView high = v;
    high.clearance = 100.0f;
    CHECK(Near(dl::MakeRainDrops(d, 1.0f, false, high).more[2], d.thinKeep, 1.0e-6f)); // from the air: `thin_keep` of it
    high.clearance = 0.5f * (d.thinFrom + d.thinTo);
    CHECK(dl::MakeRainDrops(d, 1.0f, false, high).more[2] < 1.0f &&
          dl::MakeRainDrops(d, 1.0f, false, high).more[2] > d.thinKeep);
    dl::RainSettings
        back; // every new thing set to what it was: a lamp lights as far as it reaches, no fade, no thinning
    back.glowReach = 14.0f;
    back.fade = 0.0f;
    back.thinKeep = 1.0f;
    high.clearance = 300.0f;
    const dl::RainDropConstants cback = dl::MakeRainDrops(back, 1.0f, false, high);
    CHECK(cback.more[0] == 14.0f && cback.more[1] == 0.0f && cback.more[2] == 1.0f);
    CHECK(RainDistanceFade(80.0f, cback.more[1]) == 1.0f && RainLampLight(150.0f, 14.0f, cback.more[0]) > 0.0f);
    // the evening and the plain view: no drop at all
    const dl::RainDropConstants inEvening = dl::MakeRainDrops(d, 0.0f, false, v);
    const dl::RainDropConstants inPlain = dl::MakeRainDrops(d, 1.0f, true, v);
    CHECK(dl::RainDropInstances(inEvening) == 0 && dl::RainDropInstances(inPlain) == 0 && inEvening.look[0] == 0.0f &&
          inPlain.look[1] == 0.0f);
    dl::RainSettings off;
    off.amount = 0.0f;
    CHECK(dl::RainDropInstances(dl::MakeRainDrops(off, 1.0f, false, v)) == 0);
    // density scales the counts, a picture without the sea has as many; the master scales the strength
    dl::RainSettings dense;
    dense.density = 2.0f; // pulled to the greatest: more would give two boxes the same numbers, and so the same pattern
    const dl::RainDropConstants cdense = dl::MakeRainDrops(dense, 1.0f, false, v);
    CHECK(cdense.counts[0] == std::floor(dl::kRainDensest * cd.counts[0]) &&
          cdense.counts[2] == std::floor(dl::kRainDensest * cd.counts[2]));
    CHECK(cdense.counts[0] <= dl::kRainNumbers && cdense.counts[1] <= dl::kRainNumbers);
    CHECK(dl::RainDropInstances(cdense) < 65535 * 2);
    dl::RainView dry = v;
    dry.seaLevel = -1.0e6f;
    CHECK(dl::MakeRainDrops(full, 1.0f, false, dry).counts[0] == cd.counts[0]);
    CHECK(Near(dl::MakeRainDrops(half, 1.0f, false, v).look[0], 0.5f * cd.look[0], 1.0e-6f));
    dl::RainSettings faint;
    faint.alpha = 0.5f;
    faint.glow = 2.0f;
    faint.shelter = 0.0f;
    faint.length = 2.0f; // pulled to 1.8
    faint.width = 2.0f;
    faint.speed = 2.0f;
    const dl::RainDropConstants cf = dl::MakeRainDrops(faint, 1.0f, false, v);
    CHECK(Near(cf.look[1], 0.5f * cd.look[1], 1.0e-6f) && Near(cf.tint[3], 2.0f * cd.tint[3], 1.0e-6f) &&
          cf.more[3] == 0.0f);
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
    CHECK(Near(dl::MakeRainDrops(d, 1.0f, false, dry).fall[3], 12.5f, 0.0f));
}

} // namespace

void TestSky()
{
    // a sweep of rays round the sky at one altitude
    const auto ray = [](float altitude, float around)
    {
        const float flat = std::sqrt(std::max(0.0f, 1.0f - altitude * altitude));
        return float3(flat * std::cos(around), altitude, flat * std::sin(around));
    };
    // a low sun of the test, 14 degrees up toward 230 (the shipped sun of the evening is checked by TestLook)
    const float3 sun = normalize(float3(-0.7471f, 0.2419f, -0.6191f));
    const float3 sky(0.2f, 0.3f, 0.5f);
    // the heaps of the day (SkyHeap), under a high sun and under one low on the right
    {
        const SkyHeapRow rows[3] = {SkyHeapFar(), SkyHeapMiddle(), SkyHeapNear()};
        const float2 ways[2] = {float2(0.0f, 1.0f), float2(0.9752f, 0.2213f)};
        const float pixel = 0.001f; // radians: about a pixel of a picture of 1080 lines
        for (int k = 0; k < 3; ++k)
        {
            const SkyHeapRow& row = rows[k];
            const float turn = pixel / 6.2831853f;
            int heaps = 0;
            bool whole = true;       // no heap reaches the side of its cell: nothing is cut there in a straight line
            bool toned = true;       // every heap has a lit part over a shaded one (those of the far row, a few billows high, may be all lit)
            float most = 0.0f;       // the most the depth or the light changes over a pixel near a cut
            for (int id = 0; id < static_cast<int>(row.count); ++id)
            {
                for (const float2& way : ways)
                {
                    int lit = 0;
                    int shaded = 0;
                    float litHeight = 0.0f;
                    float shadedHeight = 0.0f;
                    for (float y = row.base - 0.05f; y < row.base + 1.4f * row.high; y += 4.0f * pixel)
                    {
                        whole = whole && SkyHeap(float2((static_cast<float>(id) + 0.001f) / row.count, y), row, way, 1.0f).x < 0.0f &&
                                SkyHeap(float2((static_cast<float>(id) + 0.999f) / row.count, y), row, way, 1.0f).x < 0.0f;
                        for (float x = static_cast<float>(id) / row.count; x < static_cast<float>(id + 1) / row.count; x += 4.0f * turn)
                        {
                            const float4 here = SkyHeap(float2(x, y), row, way, 1.0f);
                            const float4 next = SkyHeap(float2(x + turn, y), row, way, 1.0f);
                            if (std::max(here.x, next.x) > -0.4f)
                            {
                                most = std::max(most, std::abs(next.x - here.x));
                            }
                            if (here.x > 0.0f && std::max(here.y, next.y) > -0.2f)
                            {
                                most = std::max(most, std::abs(next.y - here.y));
                            }
                            if (here.x > 0.0f)
                            {
                                (here.y > 0.0f ? lit : shaded) += 1;
                                (here.y > 0.0f ? litHeight : shadedHeight) += y;
                            }
                        }
                    }
                    if (lit + shaded > 0)
                    {
                        ++heaps;
                        const float part = static_cast<float>(lit) / static_cast<float>(lit + shaded);
                        toned = toned && (k == 0 || (part > 0.25f && part < 0.95f && litHeight / static_cast<float>(lit) > shadedHeight / static_cast<float>(shaded)));
                    }
                }
            }
            std::printf("sky: %d heaps in a row of %.0f cells, the depth and the light change by %.3f at most over a pixel\n", heaps / 2,
                        Show(row.count), Show(most));
            CHECK(whole && toned && heaps >= 6 && most < 4.0f * row.count * row.billows * turn);
        }
        // they stand low in the sky with open sky between and over them (6.3): most of the sky from 35 degrees up is empty, and none with no cover
        int low = 0;
        int high = 0;
        bool bare = true;
        for (int i = 0; i < 720; ++i)
        {
            const auto deep = [&](float altitude, float cover)
            {
                const float2 at = SkyHeapPlace(ray(altitude, 0.00873f * static_cast<float>(i)), 40.0f);
                return std::max({SkyHeap(at, rows[0], ways[0], cover).x, SkyHeap(at, rows[1], ways[0], cover).x, SkyHeap(at, rows[2], ways[0], cover).x});
            };
            low += deep(0.13f, 1.0f) > 0.0f ? 1 : 0;
            high += deep(0.6f, 1.0f) > 0.0f ? 1 : 0;
            bare = bare && deep(0.13f, 0.0f) < 0.0f;
        }
        std::printf("sky: heaps over %.2f of the rays at 7 degrees, %.2f at 37\n", Show(low / 720.0f), Show(high / 720.0f));
        CHECK(bare && low > 180 && low < 560 && high == 0);
        // the map keeps the shape of a small thing at any height (Mercator's): a step up the sky and one of the same angle across it are as long
        const float up = SkyHeapPlace(ray(std::sin(0.601f), 1.0f), 0.0f).y - SkyHeapPlace(ray(std::sin(0.6f), 1.0f), 0.0f).y;
        const float across = std::abs(SkyHeapPlace(ray(std::sin(0.6f), 1.0f + 0.001f / std::cos(0.6f)), 0.0f).x - SkyHeapPlace(ray(std::sin(0.6f), 1.0f), 0.0f).x);
        CHECK(Near(up, 6.2831853f * across, 2.0e-5f));
    }
    // a heap laid on the sky (SkyHeapPaint), along a row of pixels whose depth grows by 0.01 a pixel: the sky as it was outside, one pixel of the
    // outline between, then the rim in a band of SKY_HEAP_RIM pixels where the billow faces a low sun, then the body; none without that sun
    {
        const float3 lit(1.0f, 1.0f, 1.0f);
        const float3 shade(0.5f, 0.5f, 0.6f);
        const float3 rimColour(1.0f, 0.6f, 0.4f);
        const float4 width(0.01f, 0.01f, 0.0f, 0.0f);
        const auto paint = [&](float deep, float light, float facing, float rimAmount)
        { return SkyHeapPaint(sky, float4(deep, light, facing, 5.0f), width, lit, shade, rimColour, rimAmount, sky, 0.0f, 1.0f); };
        int between = 0;
        int rimmed = 0;
        bool outsideBare = true;
        bool insideWhole = true;
        for (int i = -10; i <= 20; ++i)
        {
            const float deep = 0.01f * static_cast<float>(i) + 0.003f;
            const float3 plain = paint(deep, 1.0f, 1.0f, 0.0f);
            outsideBare = outsideBare && (i >= -1 || Near3(plain, sky, 0.0f));
            insideWhole = insideWhole && (i < 1 || Near3(plain, lit, 1.0e-6f)) && (i < 5 || Near3(paint(deep, 1.0f, 1.0f, 1.0f), lit, 1.0e-6f));
            between += !Near3(plain, sky, 1.0e-6f) && !Near3(plain, lit, 1.0e-6f) ? 1 : 0;
            rimmed += Near3(paint(deep, 1.0f, 1.0f, 1.0f), rimColour, 1.0e-6f) ? 1 : 0;
        }
        CHECK(outsideBare && insideWhole && between == 1 && rimmed >= 2 && rimmed <= 3);
        CHECK(Near3(paint(0.02f, 1.0f, -0.5f, 1.0f), lit, 1.0e-6f)); // the side away from the sun has none
        // two tones and nothing between but the pixel of the cut
        CHECK(Near3(paint(0.5f, -0.006f, 0.0f, 0.0f), shade, 1.0e-6f) && Near3(paint(0.5f, 0.006f, 0.0f, 0.0f), lit, 1.0e-6f));
    }
    // the stars as 6.11 counts them on a picture of 1080 lines (a pixel of 0.00096 radians, the middle of a view of 55 degrees):
    // about 6 to 10 in 100 by 100 pixels, 2 to 5 pixels across (nine in ten of them, most small and a tenth of them 5), mostly white with a few magenta or cyan; none under the
    // horizon or at it. A patch of 600 by 600 pixels high in the sky, a star the pixels of one blob over a faint threshold.
    const float pixel = 0.00096f;
    CHECK(length(SkyStars(float3(0.0f, -0.3f, 0.95f), pixel, 1.0f)) == 0.0f &&
          length(SkyStars(ray(0.01f, 0.5f), pixel, 1.0f)) == 0.0f);
    {
        const int size = 600;
        const float3 centre = ray(0.6f, 0.4f);
        const float3 across = normalize(float3(-centre.z, 0.0f, centre.x));
        const float3 upward = normalize(Cross(centre, across));
        std::vector<float3> light(static_cast<size_t>(size) * size);
        for (int y = 0; y < size; ++y)
        {
            for (int x = 0; x < size; ++x)
            {
                const float3 r = normalize(centre + across * (pixel * static_cast<float>(x - size / 2)) +
                                           upward * (pixel * static_cast<float>(y - size / 2)));
                light[static_cast<size_t>(y) * size + x] = SkyStars(r, pixel, 1.0f);
            }
        }
        std::vector<int> seen(light.size(), 0);
        std::vector<int> squares(36, 0); // the stars in each hundred by hundred pixels of the patch
        int stars = 0;
        int tinted = 0;
        std::vector<int> widths;
        for (int start = 0; start < size * size; ++start)
        {
            if (seen[static_cast<size_t>(start)] != 0 || length(light[static_cast<size_t>(start)]) < 0.15f)
            {
                continue;
            }
            // one star: the blob of pixels over the threshold that holds this one
            std::vector<int> stack{start};
            seen[static_cast<size_t>(start)] = 1;
            int left = size;
            int right = 0;
            float3 colour(0.0f, 0.0f, 0.0f);
            while (!stack.empty())
            {
                const int at = stack.back();
                stack.pop_back();
                colour = colour + light[static_cast<size_t>(at)];
                left = std::min(left, at % size);
                right = std::max(right, at % size);
                const int next[4] = {at - 1, at + 1, at - size, at + size};
                for (const int n : next)
                {
                    if (n >= 0 && n < size * size && std::abs(n % size - at % size) <= 1 && seen[static_cast<size_t>(n)] == 0 &&
                        length(light[static_cast<size_t>(n)]) >= 0.15f)
                    {
                        seen[static_cast<size_t>(n)] = 1;
                        stack.push_back(n);
                    }
                }
            }
            ++stars;
            ++squares[static_cast<size_t>(start / size / 100 * 6 + start % size / 100)];
            widths.push_back(right - left + 1);
            tinted += Chroma(colour) > 0.2f ? 1 : 0;
        }
        const float per100 = static_cast<float>(stars) / 36.0f;
        std::sort(widths.begin(), widths.end());
        // the sizes without the tenth at either end: a star cut by the grid of pixels, two that touch
        const int smallest = widths.empty() ? 0 : widths[widths.size() / 10];
        const int largest = widths.empty() ? 0 : widths[widths.size() * 9 / 10];
        const int middle = widths.empty() ? 0 : widths[widths.size() / 2];
        std::printf("sky: %.1f stars in 100 by 100 pixels, %d to %d pixels across (half of them %d or less), %d of %d tinted\n",
                    Show(per100), smallest, largest, middle, tinted, stars);
        CHECK(per100 >= 6.0f && per100 <= 10.0f);
        CHECK(smallest == 2 && largest == 5 && middle <= 3); // mixed: mostly small, a tenth or more large
        CHECK(tinted > 0 && tinted * 4 < stars);
        // in groups with gaps between them (6.11): the hundred by hundred squares of the patch hold from a few to many
        const auto most = std::max_element(squares.begin(), squares.end());
        const auto fewest = std::min_element(squares.begin(), squares.end());
        std::printf("sky: %d to %d stars in the squares of 100 by 100 pixels\n", *fewest, *most);
        CHECK(*fewest <= 4 && *most >= 12);
    }
    // every star is seen whole: the ray is asked for the star of its own cell only, so no light may reach a side of a cell
    {
        float cut = 0.0f;
        for (int row = 1; row < 60; ++row)
        {
            const float side = static_cast<float>(row) * SKY_STAR_CELL;
            for (int i = 0; i < 4000; ++i)
            {
                const float turn = 0.001571f * static_cast<float>(i);
                for (const float height : {side - 1.0e-5f, side + 1.0e-5f}) // on both sides of the line between two rows
                {
                    cut = std::max(cut, length(SkyStars(float3(std::cos(height) * std::sin(turn), std::sin(height), std::cos(height) * std::cos(turn)), pixel, 1.0f)));
                }
            }
            const float middle = side - 0.5f * SKY_STAR_CELL;
            const float columns = std::max(std::floor(6.2831853f * std::cos(middle) / SKY_STAR_CELL), 1.0f);
            for (int k = 0; k < static_cast<int>(columns); ++k)
            {
                const float turn = (static_cast<float>(k) / columns - 0.5f) * 6.2831853f; // ... and between two cells of a row
                for (int j = 1; j < 20; ++j)
                {
                    const float height = side - SKY_STAR_CELL * 0.05f * static_cast<float>(j);
                    cut = std::max(cut, length(SkyStars(float3(std::cos(height) * std::sin(turn), std::sin(height), std::cos(height) * std::cos(turn)), pixel, 1.0f)));
                }
            }
        }
        std::printf("sky: the most light of a star on a side of its cell %.4f\n", Show(cut));
        CHECK(cut < 0.002f);
    }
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
    // the rim of a bank: on the sun's side only (6.3: a warm rim is the edge of a sunset cloud toward the sun); the
    // half of the ring away from the sun has none
    float rimToward = 0.0f;
    float rimAway = 0.0f;
    for (int i = 0; i < 720; ++i)
    {
        for (int a = 0; a < 12; ++a)
        {
            const float3 r = ray(0.01f + 0.02f * static_cast<float>(a), 0.00873f * static_cast<float>(i));
            const float rim = SkyBank(r, sun, 4.5f, 0.24f, 17.0f).z;
            (r.x * sun.x + r.z * sun.z > 0.0f ? rimToward : rimAway) += rim;
        }
    }
    std::printf("sky: the rims of the banks toward the sun %.2f, away from it %.2f\n", static_cast<double>(rimToward),
                static_cast<double>(rimAway));
    CHECK(rimToward > 1.0f && rimAway < 1.0e-3f);
    // the rings round the sun of the evening (6.3): white at the sun, then cream, peach and pink as they recede, the sun's
    // side the brightest, and the sky as it was far from the sun and round a high sun or the moon. The view of the harbour
    // from the pier looks about 33 degrees to the right of the evening sun (its right edge is 1.3 radians from it), so cream,
    // peach and pink must lie between 0.5 and 1.2 radians to be seen
    const float3 lowSun = sun;
    const float3 plainSky(0.3f, 0.25f, 0.45f);
    const auto awayFrom = [&](float radians)
    {
        // a ray `radians` from the low sun, along the horizon
        const float3 side = normalize(Cross(lowSun, float3(0.0f, 1.0f, 0.0f)));
        return normalize(lowSun * std::cos(radians) + side * std::sin(radians));
    };
    const float3 atSun = SkySunRings(plainSky, awayFrom(0.0f), lowSun);
    const float3 cream = SkySunRings(plainSky, awayFrom(0.5f), lowSun);
    const float3 peach = SkySunRings(plainSky, awayFrom(0.78f), lowSun);
    const float3 pink = SkySunRings(plainSky, awayFrom(1.12f), lowSun);
    const float3 distant = SkySunRings(plainSky, awayFrom(1.6f), lowSun);
    std::printf("sky: rings of the evening: L %.2f %.2f %.2f %.2f, hue %.0f %.0f %.0f %.0f, chroma at the sun %.3f\n",
                Show(OkLab(atSun).x), Show(OkLab(cream).x), Show(OkLab(peach).x), Show(OkLab(pink).x), Show(OkHue(atSun)),
                Show(OkHue(cream)), Show(OkHue(peach)), Show(OkHue(pink)), Show(OkChroma(atSun)));
    CHECK(OkLab(atSun).x > OkLab(cream).x && OkLab(cream).x > OkLab(peach).x && OkLab(peach).x > OkLab(pink).x);
    CHECK(OkChroma(atSun) < 0.06f && OkChroma(cream) > OkChroma(atSun)); // white, then a colour
    CHECK(OkHue(cream) > 60.0f && OkHue(cream) < 90.0f);                  // cream: a yellow-orange
    // the white ring narrow: cream from 0.3 radians (17 degrees) out, so the near-white sky round the sun stays a small field
    // (in the views toward the evening sun about 4 to 7 % of the picture, 8 to 11 % with the white ring to 0.42)
    CHECK(OkChroma(SkySunRings(plainSky, awayFrom(0.3f), lowSun)) > OkChroma(atSun) + 0.02f);
    CHECK(OkHue(peach) > 35.0f && OkHue(peach) < OkHue(cream));            // peach: redder
    CHECK(OkHue(pink) > 340.0f || OkHue(pink) < 20.0f);                    // pink
    CHECK(Near3(distant, plainSky, 1.0e-6f));                                // far from the sun the sky as it was
    const float3 highSun = normalize(float3(-0.25f, 0.9f, -0.35f));
    CHECK(Near3(SkySunRings(plainSky, highSun, highSun), plainSky, 1.0e-6f)); // none round a high sun or the moon
    // the clouds of the storm night (6.11): over the whole sky the three layers of heaps and the open sky each show on a twentieth of it or
    // more, and their steps are told apart by the eye (OKLab L at least 0.04 from step to step) and close (none twice the next)
    const float3 bare(0.05f, 0.06f, 0.08f);
    const float3 noMoon(0.0f, -1.0f, 0.0f); // under the horizon: only the steps are seen
    const float3 none(0.0f, 0.0f, 0.0f);
    {
        int inLayer[4] = {};
        int all = 0;
        float most = 0.0f;
        bool ordered = true; // a nearer layer's corners are closed in the layers behind it too
        for (int i = 0; i < 3600; ++i)
        {
            for (const float altitude : {0.05f, 0.15f, 0.36f, 0.55f, 0.75f})
            {
                const float bearing = 0.001745f * static_cast<float>(i);
                const SkyStormFields fields = SkyStormHeaps(SkyStormPlace(ray(altitude, bearing), 40.0f));
                const float3 heaps = fields.heaps;
                const float3 closed = fields.closed;
                const float3 next = SkyStormHeaps(SkyStormPlace(ray(altitude, bearing + 0.0005f), 40.0f)).heaps;
                ++inLayer[heaps.z > 0.0f ? 0 : heaps.y > 0.0f ? 1 : heaps.x > 0.0f ? 2 : 3];
                ++all;
                // smooth where an outline or the rim along it is cut: no step from one pixel (0.0005 radians) to the next
                // (a layer hidden behind a nearer one is not worked out)
                const bool shown[3] = {std::max({heaps.y, heaps.z, next.y, next.z}) < SKY_STORM_SOLID,
                                      std::max(heaps.z, next.z) < SKY_STORM_SOLID, true};
                const float here[3] = {heaps.x, heaps.y, heaps.z};
                const float there[3] = {next.x, next.y, next.z};
                for (int k = 0; k < 3; ++k)
                {
                    most = shown[k] && here[k] > -0.4f ? std::max(most, std::abs(there[k] - here[k])) : most;
                }
                ordered = ordered && closed.x >= closed.y && closed.y >= closed.z;
            }
        }
        for (int k = 0; k < 4; ++k)
        {
            const float part = static_cast<float>(inLayer[k]) / static_cast<float>(all);
            std::printf("sky: layer %d of the storm's clouds on %.2f of the sky\n", k, Show(part));
            CHECK(part > 0.05f);
        }
        std::printf("sky: the heaps change by %.3f at most over a pixel\n", Show(most));
        CHECK(most < 0.03f && ordered);
        const auto lightness = [&](float step) { return OkLab(bare * (SKY_STORM_DARK * std::pow(SKY_STORM_RATIO, step))).x; };
        CHECK(lightness(1.0f) - lightness(0.0f) > 0.04f && SKY_STORM_RATIO < 2.0f);
    }
    const auto planeLength = [](const float2& place) { return std::sqrt(place.x * place.x + place.y * place.y); };
    // the place on the plane: the middle straight up, farther out where the ray is lower, by a bounded way at the horizon
    CHECK(planeLength(SkyStormPlace(float3(0.0f, 1.0f, 0.0f), 0.0f)) < 1.0e-6f);
    float outward = 10.0f;
    bool runsOut = true;
    for (int i = 0; i <= 100; ++i)
    {
        const float place = planeLength(SkyStormPlace(ray(0.0099f * static_cast<float>(i), 1.0f), 0.0f));
        runsOut = runsOut && place < outward;
        outward = place;
    }
    CHECK(runsOut && Near(planeLength(SkyStormPlace(ray(0.0f, 1.0f), 0.0f)), 1.0f / SKY_STORM_BEND, 1.0e-3f));
    // the layers in their order, the open sky the lightest, the sharp corner between two billows dark, and the gaps lighter near the moon
    {
        const float3 r = ray(0.5f, 1.0f);
        const float3 outside(-1.0f, -1.0f, -1.0f);
        const auto tone = [&](const float3& heaps, const float3& closed, const float3& moon) {
            return SkyStormClouds(bare, r, moon, heaps, closed, none, none).x;
        };
        const float open = tone(outside, outside, noMoon);
        const float far = tone(float3(0.5f, -1.0f, -1.0f), outside, noMoon);
        const float middle = tone(float3(0.5f, 0.5f, -1.0f), outside, noMoon);
        const float near = tone(float3(0.5f, 0.5f, 0.5f), outside, noMoon);
        CHECK(near < middle && middle < far && far < open);
        CHECK(Near(tone(outside, float3(0.2f, -1.0f, -1.0f), noMoon), far, 1.0e-6f));
        CHECK(tone(outside, outside, r) > open && tone(outside, outside, r * -1.0f) == open);
    }
    // the keys of the sets of light (the stars, the clouds, the sea of each set), a value too large pulled in
    dl::Config c;
    c.ParseString("[light.night]\nstars = 0.4\nsky_clouds = 7\nsea = -1\n[light.evening]\nsky_clouds = 0.5\nsea = 1.5\n");
    const dl::LightingSet night = dl::ReadLightingSet(c, dl::kLightNight);
    const dl::LightingSet evening = dl::ReadLightingSet(c, dl::kLightEvening);
    CHECK(night.stars == 0.4f && evening.skyClouds == 0.5f && night.skyClouds == 1.0f); // 7 is pulled in to 1
    CHECK(evening.sea == 1.5f && night.sea == 0.0f);                                     // -1 is pulled in to 0
}

// The bearing of a set's sun or moon (degrees from north, +z, toward east, +x).
float Bearing(const dl::LightingSet& set)
{
    return std::atan2(set.toLight[0], set.toLight[2]) * 57.29578f;
}

// Whether the file `path` has the text `code`.
bool FileHas(const char* path, const std::string& code)
{
    std::ifstream file(path, std::ios::binary);
    std::stringstream text;
    text << file.rdbuf();
    return text.str().find(code) != std::string::npos;
}

// 13. the reflections in the water (6.6)
void TestReflect()
{
    // WHY from the text: the walk that is drawn (MarchHit) reads the screen, so it does not run here. SsrStep below has the lengths of its
    // steps only while its loop starts and grows like this
    CHECK(FileHas("shaders/water.hlsli", "float stepLength = SSR_FIRST;") && FileHas("shaders/water.hlsli", "q += r * stepLength;") &&
          FileHas("shaders/water.hlsli", "stepLength *= grow;"));
    CHECK(FileHas("shaders/water.hlsli", "SSR_STEPS, SSR_GROW)") && FileHas("shaders/wetground.hlsli", "WET_STEPS, WET_GROW)"));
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
    bool narrow = true;
    bool fine = true;
    for (int i = 0; i < SSR_STEPS; ++i)
    {
        reach += SsrStep(i, SSR_GROW);
        thickEnough = thickEnough && SsrThickness(SsrStep(i, SSR_GROW)) >= SsrStep(i, SSR_GROW);
        // what the halvings found is asked more narrowly than a step is, and never under the length of the last of them
        narrow = narrow && SsrInside(SsrStep(i, SSR_GROW)) < SsrThickness(SsrStep(i, SSR_GROW)) && SsrInside(SsrStep(i, SSR_GROW)) > SsrStep(i, SSR_GROW) / 32.0f;
        // up to 20 m, where the lanterns over the quay's water are, a step is no longer than 2.5 m
        fine = fine && (reach > 20.0f || SsrStep(i, SSR_GROW) < 2.5f);
    }
    std::printf("reflect: %d steps from %.2f m reach %.0f m, the last %.1f m long\n", SSR_STEPS,
                static_cast<double>(SsrStep(0, SSR_GROW)), static_cast<double>(reach), static_cast<double>(SsrStep(SSR_STEPS - 1, SSR_GROW)));
    CHECK(SsrStep(0, SSR_GROW) <= 0.2f && reach > 0.5f * dl::kFarPlane && thickEnough && narrow && fine);
    // the walk from the wet ground: fewer steps, past the whole of the ground that has an image (wetground.hlsli WET_FAR, 90 m)
    float wetReach = 0.0f;
    for (int i = 0; i < WET_STEPS; ++i)
    {
        wetReach += SsrStep(i, WET_GROW);
    }
    CHECK(WET_STEPS < SSR_STEPS && wetReach > 90.0f && wetReach < reach);
    // the edge of the screen: nothing there, all of it inside
    CHECK(SsrEdgeFade(0.0f, 0.5f) == 0.0f && SsrEdgeFade(0.5f, 1.0f) == 0.0f && SsrEdgeFade(0.5f, 0.5f) == 1.0f);
    CHECK(SsrEdgeFade(0.05f, 0.5f) > 0.0f && SsrEdgeFade(0.05f, 0.5f) < 1.0f);
    // the shore: foam at the edge of the water, none past its reach, none where the copy shows nothing behind the water, and
    // never more than whole
    CHECK(ShoreFoam(0.02f, 0.5f, 0.0f, 0.0f) > 0.5f && ShoreFoam(SHORE_REACH, 0.5f, 0.0f, 0.0f) == 0.0f &&
          ShoreFoam(-1.0f, 0.5f, 0.0f, 0.0f) == 0.0f);
    CHECK(ShoreFoam(0.02f, 0.1f, 0.0f, 0.0f) < 0.3f * ShoreFoam(0.02f, 0.6f, 0.0f, 0.0f)); // the line at a wall comes and goes
    bool bounded = true;
    for (int i = 0; i < 64; ++i)
    {
        const float foam = ShoreFoam(0.01f * static_cast<float>(i), 0.37f * static_cast<float>(i % 3), 0.1f * static_cast<float>(i), 0.002f);
        bounded = bounded && foam >= 0.0f && foam <= 1.0f;
    }
    CHECK(bounded);
    // ---- the light the water mirrors (WaterSpecular): the facets' normals of the two-axis Beckmann lobe weigh 1 over the hemisphere,
    // alike on both axes and long along the view, whatever the view
    const float3 up(0.0f, 1.0f, 0.0f);
    const float3 lowView = normalize(float3(0.3f, 0.2f, -0.9f));
    for (const float2 variance : {float2(0.0015f, 0.0015f), float2(0.005f, 0.005f), float2(0.02f, 0.002f), float2(0.003f, 0.03f)})
    {
        double sum = 0.0;
        const int rings = 1200;
        const int spokes = 360;
        const double ring = 1.5707963 / rings;
        const double spoke = 6.2831853 / spokes;
        for (int i = 0; i < rings; ++i)
        {
            const double theta = (i + 0.5) * ring;
            for (int j = 0; j < spokes; ++j)
            {
                const double phi = (j + 0.5) * spoke;
                const float3 h(static_cast<float>(std::sin(theta) * std::cos(phi)), static_cast<float>(std::cos(theta)),
                               static_cast<float>(std::sin(theta) * std::sin(phi)));
                const float nh = h.y;
                sum += WaterBeckmann(WaterLobeOf(up, lowView, h, variance), nh, variance) * nh * std::sin(theta) * ring * spoke;
            }
        }
        CHECK(std::fabs(sum - 1.0) < 0.01);
    }
    // the lobe's first axis is the way along the water away from the eye, and with both axes alike it is the Beckmann lobe of m2 =
    // their sum
    CHECK(Near3(WaterAlong(up, lowView), normalize(float3(-0.3f, 0.0f, 0.9f)), 1.0e-5f));
    const float3 tilted = normalize(float3(0.1f, 1.0f, 0.05f));
    CHECK(Near(WaterLobeOf(up, lowView, tilted, float2(0.004f, 0.004f)), std::exp(-(0.01f + 0.0025f) / 0.008f), 1.0e-5f));
    // the masking: all seen from above, none at the horizon, falling between
    CHECK(WaterMasking(1.0f, 0.01f) == 1.0f && WaterMasking(0.0f, 0.01f) == 0.0f && WaterMasking(0.05f, 0.01f) < WaterMasking(0.2f, 0.01f));
    // Fresnel: 2% straight down, whole at a grazing view of a mirror, less than whole over a rough sea, the same looking down
    CHECK(Near(WaterFresnel(1.0f), WATER_F0, 1.0e-6f) && Near(WaterFresnel(0.0f), 1.0f, 1.0e-6f));
    CHECK(Near(WaterFresnelRough(0.0f, 0.0f), 1.0f, 1.0e-6f) && Near(WaterFresnelRough(1.0f, 0.01f), WATER_F0, 1.0e-6f));
    CHECK(WaterFresnelRough(0.0f, 0.01f) < 0.75f && WaterFresnelRough(0.0f, 0.01f) > 0.6f);
    CHECK(WaterFresnelRough(0.1f, 0.01f) > WaterFresnelRough(0.5f, 0.01f));
    // the painted image: none outside the lobe's lower step, the lower step, the upper in its middle; fainter where the mirrored light
    // at the lobe's middle is under GLINT_FULL (the pool seen from above)
    const float sharp = GlintSoft(0.0f);
    CHECK(GlintSteps(0.01f, GLINT_FULL, sharp) == 0.0f && Near(GlintSteps(0.25f, GLINT_FULL, sharp), GLINT_LOW, 1.0e-6f) &&
          Near(GlintSteps(1.0f, GLINT_FULL, sharp), GLINT_HIGH, 1.0e-6f));
    CHECK(Near(GlintSteps(1.0f, 0.5f * GLINT_FULL, sharp), 0.5f * GLINT_HIGH, 1.0e-6f) && GlintSteps(1.0f, 100.0f, sharp) == GLINT_HIGH);
    // the steps' soft edge: as narrow as before on the near water (a footprint of a few centimetres, the quay's water out to about
    // 30 m), wider in proportion to the footprint past it, so the far image grades from step to step; never so wide that the lower
    // step lights the lobe's outside, nor that the steps lose their middles
    CHECK(GlintSoft(0.0f) == GLINT_SOFT && GlintSoft(0.01f) == GLINT_SOFT && GlintSoft(GLINT_SOFT_FOOT) == GLINT_SOFT);
    CHECK(GlintSoft(0.5f) > GlintSoft(0.2f) && GlintSoft(0.2f) > GlintSoft(GLINT_SOFT_FOOT));
    CHECK(Near(GlintSoft(0.3f), 10.0f * GLINT_SOFT, 1.0e-6f));
    const float far = GlintSoft(0.3f);
    CHECK(GlintSteps(1.0e-4f, GLINT_FULL, GlintSoft(100.0f)) < 1.0e-3f);           // the outside unlit at any footprint
    CHECK(Near(GlintSteps(GLINT_LOW_AT, GLINT_FULL, far), 0.5f * GLINT_LOW, 1.0e-6f)); // each edge centred on its step
    CHECK(GlintSteps(GLINT_LOW_AT + 0.9f * GLINT_SOFT, GLINT_FULL, far) < 0.75f * GLINT_LOW &&
          GlintSteps(GLINT_LOW_AT + 0.9f * GLINT_SOFT, GLINT_FULL, sharp) > 0.95f * GLINT_LOW); // graded far, a hard cut near
    CHECK(Near(GlintSteps(0.3f, GLINT_FULL, far), GLINT_LOW, 1.0e-3f) && Near(GlintSteps(1.0f, GLINT_FULL, far), GLINT_HIGH, 1.0e-6f));
    // the shape of a light's image on the sea, from one lobe: the pixels lit at its lower step at least, seen from an eye `height`
    // metres up looking toward the light, on a sea of the set `set`, averaged over the phases of the waves. The drawn waves move the
    // lobe from pixel to pixel; on average the image is the lobe of all their slopes (the sum the footprint keeps), so the flat sea
    // of a footprint that leaves every wave out. The light is the sun `sunY` (sine) high, or with `lamp` a lamp `lampY` metres over the
    // water `lampZ` metres ahead; the eye looks toward the light along the bearing `bearing` (degrees), which turns the wind and the
    // swell against the view.
    const float kAllLeftOut = 100.0f; // UNITS: metres: a pixel's footprint larger than any wave
    struct Image
    {
        float alongAngle, acrossAngle, alongMetres, acrossMetres;
    };
    const auto image = [&](const dl::LightingSet& set, float height, float sunY, bool lamp, float lampY, float lampZ, float bearing)
    {
        const float wind = (set.wind - bearing) * 0.017453293f;
        const float heading = (set.swell[2] - bearing) * 0.017453293f;
        const float3 sun(0.0f, sunY, std::sqrt(std::max(1.0f - sunY * sunY, 0.0f)));
        const auto at = [&](float pitch, float yaw)
        {
            // the eye at (0, height, 0); a ray `pitch` under the horizon, `yaw` aside from the light's bearing, meets the water
            const float3 ray(std::cos(pitch) * std::sin(yaw), -std::sin(pitch), std::cos(pitch) * std::cos(yaw));
            const float metres = height / std::sin(pitch);
            const float3 water = float3(0.0f, height, 0.0f) + ray * metres;
            const float3 v(-ray.x, -ray.y, -ray.z);
            float2 variance =
                SeaSlopeVariance(set.sea, wind, set.swell[0], set.swell[1], heading, SeaFootprint(v, kAllLeftOut));
            float3 l = sun;
            float spread = 0.5f * WATER_SUN_SPREAD;
            if (lamp)
            {
                const float3 toLamp = float3(0.0f, lampY, lampZ) - water;
                const float glass = WATER_LAMP_GLASS / length(toLamp);
                spread = 0.125f * glass * glass;
                l = normalize(toLamp);
            }
            variance.x += spread;
            variance.y += spread;
            return WaterLobe(up, v, l, variance);
        };
        float peak = 0.0f;
        float peakPitch = 0.0f;
        for (int i = 1; i < 8900; ++i)
        {
            const float pitch = 0.0001745f * static_cast<float>(i); // a hundredth of a degree
            if (at(pitch, 0.0f) > peak)
            {
                peak = at(pitch, 0.0f);
                peakPitch = pitch;
            }
        }
        float low = 2.0f;
        float high = 0.0f;
        for (int i = 1; i < 8900; ++i)
        {
            const float pitch = 0.0001745f * static_cast<float>(i);
            if (at(pitch, 0.0f) >= GLINT_LOW_AT)
            {
                low = std::min(low, pitch);
                high = std::max(high, pitch);
            }
        }
        float yaw = 0.0f;
        while (at(peakPitch, yaw) >= GLINT_LOW_AT && yaw < 1.5f)
        {
            yaw += 0.0001f;
        }
        Image out;
        out.alongAngle = high - low;
        out.acrossAngle = 2.0f * std::asin(std::cos(peakPitch) * std::sin(yaw)); // the angle across the view at that pitch
        out.alongMetres = height / std::tan(low) - height / std::tan(high);
        out.acrossMetres = 2.0f * height / std::tan(peakPitch) * std::tan(yaw);
        return out;
    };
    const dl::LightingSet evening = ShippedSet(dl::kLightEvening);
    const dl::LightingSet noon = ShippedSet(dl::kLightNoon);
    const dl::LightingSet storm = ShippedSet(dl::kLightNight);
    const float eveningSunY =
        evening.toLight[1] / length(float3(evening.toLight[0], evening.toLight[1], evening.toLight[2])); // the sine of the sun's height
    const Image path = image(evening, 2.6f, eveningSunY, false, 0.0f, 0.0f, Bearing(evening));
    std::printf("  the evening sun from the quay: a path %.3f rad long, %.3f rad wide (%.1f times)\n", static_cast<double>(path.alongAngle),
                static_cast<double>(path.acrossAngle), static_cast<double>(path.alongAngle / path.acrossAngle));
    CHECK(path.alongAngle > 3.0f * path.acrossAngle);
    // across, about 1.5 times the sun's width (DESIGN 6.6): the sun's width the core of the sky's halo (SKY_SUN_CORE) where it has
    // SKY_SUN_DISC of its light
    const float sunWidth = 2.0f * std::acos(std::pow(SKY_SUN_DISC, 1.0f / SKY_SUN_CORE));
    std::printf("  the evening sun's path %.2f of the sun's width across\n", static_cast<double>(path.acrossAngle / sunWidth));
    CHECK(path.acrossAngle > 1.2f * sunWidth && path.acrossAngle < 2.0f * sunWidth);
    // from the gallery the noon sun's pool on the water: under twice as long as wide (the view 55 degrees down still foreshortens it)
    const float noonSunY = noon.toLight[1] / length(float3(noon.toLight[0], noon.toLight[1], noon.toLight[2]));
    const Image pool = image(noon, 58.0f, noonSunY, false, 0.0f, 0.0f, Bearing(noon));
    std::printf("  the noon sun from the gallery: a pool %.1f m long, %.1f m wide on the water\n", static_cast<double>(pool.alongMetres),
                static_cast<double>(pool.acrossMetres));
    CHECK(pool.alongMetres < 2.0f * pool.acrossMetres && pool.alongMetres > pool.acrossMetres / 2.0f);
    // a lamp 4 m over the water 25 m along the quay: from the quay its image is far longer toward the eye than across, on the screen;
    // seen from high over it (the lighthouse looking down at a lamp 6 m off its foot) a pool about as long as wide on the water
    const float kQuayLook = 69.0f; // degrees: the way the quay looks along the harbour to its lamps (the shots' view from the quay)
    const Image quayLamp = image(storm, 2.6f, 0.0f, true, 4.0f, 25.0f, kQuayLook);
    std::printf("  a lamp from the quay: an image %.3f rad long, %.3f rad wide (%.1f times)\n", static_cast<double>(quayLamp.alongAngle),
                static_cast<double>(quayLamp.acrossAngle), static_cast<double>(quayLamp.alongAngle / quayLamp.acrossAngle));
    CHECK(quayLamp.alongAngle > 3.5f * quayLamp.acrossAngle);
    // the ripples gather round the wind (SeaSpread): a lamp seen along the wind is a narrower column than one seen across it
    dl::LightingSet alongWind = storm;
    alongWind.wind = 0.0f; // toward +z, the way the eye looks
    dl::LightingSet acrossWind = storm;
    acrossWind.wind = 90.0f;
    const Image lampAlong = image(alongWind, 2.6f, 0.0f, true, 4.0f, 25.0f, 0.0f);
    const Image lampAcross = image(acrossWind, 2.6f, 0.0f, true, 4.0f, 25.0f, 0.0f);
    std::printf("  a lamp from the quay: %.4f rad wide seen along the wind, %.4f across it\n", static_cast<double>(lampAlong.acrossAngle),
                static_cast<double>(lampAcross.acrossAngle));
    CHECK(lampAlong.acrossAngle < 0.7f * lampAcross.acrossAngle);
    const Image highLamp = image(storm, 58.0f, 0.0f, true, 4.0f, 6.0f, 180.0f);
    std::printf("  a lamp from the gallery: an image %.2f m long, %.2f m wide\n", static_cast<double>(highLamp.alongMetres),
                static_cast<double>(highLamp.acrossMetres));
    CHECK(highLamp.alongMetres < 1.6f * highLamp.acrossMetres && highLamp.alongMetres > highLamp.acrossMetres / 1.6f);
    // the keys of the sets that feed it, a value too large pulled in
    dl::Config c;
    c.ParseString("[light.evening]\nglint = 2\n"
                  "[light.night]\nglint = 9\nwater_lamps = 1.5\n");
    CHECK(dl::ReadLightingSet(c, dl::kLightEvening).glint == 2.0f && dl::ReadLightingSet(c, dl::kLightNight).glint == 8.0f &&
          dl::ReadLightingSet(c, dl::kLightNight).waterLamps == 1.5f);
}

// The stamps of the glowing sea (seaglow.hlsli SeaStamps, render/SeaEnergy.h): each frame the energy of a texel is kept by
// SeaEnergyKeep and the stamps of the frame are added, as shaders/seaenergy.hlsl does (without the drift and the spread).
void TestSeaStamps()
{
    const float fade = ShippedSet(dl::kLightClear).seaGlowFade;
    const dl::LightingSet clear = ShippedSet(dl::kLightClear);
    const float height = clear.swell[0];
    const float length = clear.swell[1];
    const float heading = clear.swell[2] * 0.017453293f;
    const float dt = 1.0f / 60.0f;
    const float keep = dl::SeaEnergyKeep(dt, fade);
    const float dark = 0.05f; // under this the water reads as unlit
    // the brightness of a stamp: log-normal, never 0, most about 1, a few several times brighter (a long tail: the mean over the median)
    std::vector<float> luck;
    for (int i = 0; i < 4000; ++i)
    {
        luck.push_back(SeaLuck(i * 1.37f, i * 0.61f, static_cast<float>(i % 97)));
    }
    std::sort(luck.begin(), luck.end());
    float mean = 0.0f;
    for (const float b : luck)
    {
        mean += b / static_cast<float>(luck.size());
    }
    const float median = luck[luck.size() / 2];
    const float high = luck[luck.size() * 95 / 100];
    std::printf("  sea glow: stamp brightness median %.2f, mean %.2f, 95th %.2f, least %.3f\n", median, mean, high, luck.front());
    CHECK(luck.front() > 0.0f && median > 0.5f && median < 2.0f && mean > 1.1f * median && high > 2.5f * median);
    // the coast (a straight coast along x, the distance its z): the water there flashes as the crests break and goes dark between
    // them; nothing glows past the farthest line of breaking; the line moves along the coast
    const int points = 40;
    std::vector<float> energy(static_cast<std::size_t>(points) * 40, 0.0f); // 40 points along the coast, 40 distances 0.25 m apart
    int litNear = 0;
    int samples = 0;
    float farthest[40] = {};
    bool farDark = true;
    int litAll = 0;
    int coreAll = 0;
    int whiteAll = 0;
    for (int f = 0; f < 60 * 30; ++f)
    {
        const float t = 100.0f + f * dt;
        for (int i = 0; i < points; ++i)
        {
            for (int j = 0; j < 40; ++j)
            {
                const float x = i * 4.5f; // 180 m: several patches of the plankton
                const float metres = j * 0.25f;
                float& e = energy[static_cast<std::size_t>(i * 40 + j)];
                e = e * keep + SeaStamps(x, metres, metres, t) * dt;
                if (f >= 60 * 3 && e > dark)
                {
                    ++litAll;
                    coreAll += e > SEA_GLOW_CORE ? 1 : 0;
                    whiteAll += e > SEA_GLOW_WHITE ? 1 : 0;
                }
                if (f >= 60 * 3 && j == 4)
                {
                    litNear += e > dark ? 1 : 0;
                    ++samples;
                }
                if (e > dark)
                {
                    farthest[i] = std::max(farthest[i], metres);
                }
                farDark = farDark && (metres < SEA_BREAK_AT * 2.0f + SEA_BREAK_EDGE || e == 0.0f);
            }
        }
    }
    const float nearShare = static_cast<float>(litNear) / static_cast<float>(samples);
    const float reachLow = *std::min_element(farthest, farthest + points);
    const float reachHigh = *std::max_element(farthest, farthest + points);
    std::printf("  sea glow: 1 m from the coast lit %.0f%% of the time; the breakers reach %.2f .. %.2f m out\n", 100.0f * nearShare,
                reachLow, reachHigh);
    CHECK(nearShare > 0.1f && nearShare < 0.75f && farDark && reachHigh - reachLow > 1.0f);
    const float coreShare = static_cast<float>(coreAll) / static_cast<float>(std::max(litAll, 1));
    const float whiteShare = static_cast<float>(whiteAll) / static_cast<float>(std::max(litAll, 1));
    std::printf("  sea glow: of the coast's lit water %.1f%% turns toward the core, %.1f%% is white\n", 100.0f * coreShare, 100.0f * whiteShare);
    // a clear white-cyan core in the strongest breakers and the wash, but no whole area white
    CHECK(coreShare > 0.15f && coreShare < 0.35f && whiteShare > 0.04f && whiteShare < 0.15f);
    // the crests that run in to the coast (SeaRollers): most light near it, less farther out, none past SEA_ROLL_TO nor on the land
    float out[3] = {};
    float outLow = 0.0f; // the nearest band again, for a low eye
    for (int k = 0; k < 60000; ++k)
    {
        const float x = 0.37f * static_cast<float>(k % 600);
        const float metres = 8.0f * (static_cast<float>(k % 1000) + 0.5f) / 1000.0f;
        const float t = 50.0f + 0.013f * static_cast<float>(k);
        for (int band = 0; band < 3; ++band)
        {
            const float m = metres + 8.0f * static_cast<float>(band);
            out[band] += SeaRollers(x, m, m, t, fade, 0.05f, 1.0f) / 60000.0f;
        }
        outLow += SeaRollers(x, metres, metres, t, fade, 0.05f, 0.0f) / 60000.0f;
    }
    std::printf("  sea glow: the crests running in, mean energy %.3f within 8 m, %.3f to 16 m, %.3f to 24 m\n", out[0], out[1], out[2]);
    CHECK(out[0] > 2.0f * out[1] && out[1] > 4.0f * out[2] && out[2] > 0.0f);
    std::printf("  sea glow: a low eye sees %.0f%% of the crests running in\n", 100.0f * outLow / out[0]);
    CHECK(outLow > 0.4f * out[0] && outLow < 0.6f * out[0]); // a low eye sees about half of it
    CHECK(SeaRollers(3.0f, 4.0f, 0.0f, 7.0f, fade, 0.05f, 1.0f) == 0.0f && SeaRollers(3.0f, 4.0f, SEA_ROLL_TO, 7.0f, fade, 0.05f, 1.0f) == 0.0f);
    // the open sea (no coast near): mostly dark, a few faint crests spilling, drawn without history (SeaCaps); the same share lit where
    // a pixel covers a third of a metre far away as near, so the far sea has its bands too
    const auto openSea = [&](float footprint, float& brightest) {
        int darkCount = 0;
        int counted = 0;
        for (int f = 0; f < 40; ++f)
        {
            const float t = 300.0f + 0.5f * static_cast<float>(f);
            for (int k = 0; k < 80 * 80; ++k)
            {
                const float x = 200.0f + static_cast<float>(k % 80) * 2.0f; // 160 m: some gusts of the wind
                const float z = -150.0f + static_cast<float>(k / 80) * 2.0f;
                const float e = SeaCaps(x, z, 25.5f, t, height, length, heading, fade, footprint);
                darkCount += e < dark ? 1 : 0;
                ++counted;
                brightest = std::max(brightest, e);
            }
        }
        return static_cast<float>(darkCount) / static_cast<float>(counted);
    };
    float brightest = 0.0f;
    float brightestFar = 0.0f;
    const float darkShare = openSea(0.005f, brightest);
    const float darkShareFar = openSea(0.3f, brightestFar);
    std::printf("  sea glow: the open sea dark on %.1f%% of a sample near, %.1f%% far; its brightest %.2f\n", 100.0f * darkShare,
                100.0f * darkShareFar, brightest);
    CHECK(darkShare > 0.85f && darkShare < 0.999f && brightest < 2.0f);
    CHECK((1.0f - darkShareFar) > 0.6f * (1.0f - darkShare) && (1.0f - darkShareFar) < 1.4f * (1.0f - darkShare));
    CHECK(SeaCaps(3.0f, 4.0f, 2.0f, 7.0f, height, length, heading, fade, 0.01f) == 0.0f); // the coast's own waves near it
    // a crest's light is continuous in time: a frame later it has moved by little (no flash appears whole)
    float jump = 0.0f;
    for (int k = 0; k < 40000; ++k)
    {
        const float x = 200.0f + static_cast<float>(k % 200) * 0.7f;
        const float z = -150.0f + static_cast<float>(k / 200) * 0.7f;
        const float t = 301.0f + static_cast<float>(k % 7) * 1.3f;
        jump = std::max(jump, std::fabs(SeaCaps(x, z, 25.5f, t + dt, height, length, heading, fade, 0.01f) -
                                        SeaCaps(x, z, 25.5f, t, height, length, heading, fade, 0.01f)));
    }
    std::printf("  sea glow: the open sea's largest change in a frame %.3f\n", jump);
    CHECK(jump > 0.0f && jump < 0.25f);
    // no row of even dots: along one crest the light keeps its level over metres (an arc is long), and ends softly
    float step = 0.0f;
    for (int k = 0; k < 20000; ++k)
    {
        const float x = 200.0f + static_cast<float>(k % 200) * 0.7f;
        const float z = -150.0f + static_cast<float>(k / 200) * 0.7f;
        const float ax = std::cos(heading); // a metre along the fronts of the swell
        const float az = -std::sin(heading);
        step = std::max(step, std::fabs(SeaCaps(x + ax, z + az, 25.5f, 301.0f, height, length, heading, fade, 0.01f) -
                                        SeaCaps(x, z, 25.5f, 301.0f, height, length, heading, fade, 0.01f)));
    }
    std::printf("  sea glow: the open sea's largest change over a metre of a crest %.3f\n", step);
    CHECK(step < 0.3f);
    // the noise under the bands: neighbouring cells agree on the corner they share, far from the origin too; spread over 0 .. 1
    float seam = 0.0f;
    float least = 1.0f;
    float most = 0.0f;
    for (int k = -400; k < 400; ++k)
    {
        const float x = static_cast<float>(k);
        const float z = 0.37f * static_cast<float>(k);
        seam = std::max(seam, std::fabs(SeaNoise(x - 0.001f, z) - SeaNoise(x + 0.001f, z)));
        least = std::min(least, SeaNoise(x, z));
        most = std::max(most, SeaNoise(x, z));
    }
    CHECK(seam < 0.01f && least >= 0.0f && least < 0.1f && most > 0.9f && most <= 1.0f);
    // the high eye: sees the far glow better than the low one
    CHECK(SeaFromAbove(2.0f) == 0.0f && SeaFromAbove(58.0f) == 1.0f && SeaGlowAway(120.0f, 1.0f) > 1.5f * SeaGlowAway(120.0f, 0.0f));
    // the traveller: nothing out of the water, a little standing in it, more walking, a burst where the feet go in
    CHECK(dl::SeaStirEnergy(0.2f, 0.0f, 1.0f, dt, false) == 0.0f && dl::SeaStirEnergy(-3.0f, 0.0f, 1.0f, dt, true) == 0.0f);
    CHECK(dl::SeaStirEnergy(-0.2f, 0.0f, 0.0f, dt, true) > 0.0f &&
          dl::SeaStirEnergy(-0.2f, 0.0f, 2.0f, dt, true) > dl::SeaStirEnergy(-0.2f, 0.0f, 0.0f, dt, true));
    CHECK(Near(dl::SeaStirEnergy(-0.2f, 0.0f, 0.0f, dt, false) - dl::SeaStirEnergy(-0.2f, 0.0f, 0.0f, dt, true), dl::kSeaStirPlunge,
               1.0e-5f));
    CHECK(SeaStir(0.0f, 0.0f, 2.0f) == 2.0f && SeaStir(SEA_STIR_RADIUS * 3.0f, 0.0f, 2.0f) < 0.01f);
}

// 14. the glowing sea (docs/DESIGN.md 6.6, shaders/seaglow.hlsli)
void TestSeaGlow()
{
    // the keys: only the clear night glows, its core in the colour of the rule (#A7F8FE: OKLab hue about 200, a white cyan)
    const float3 rule(0.386f, 0.939f, 0.991f);
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const dl::LightingSet set = ShippedSet(i);
        const float3 colour(set.seaGlowColour[0], set.seaGlowColour[1], set.seaGlowColour[2]);
        CHECK(i == dl::kLightClear ? set.seaGlow > 0.5f : set.seaGlow == 0.0f);
        CHECK(std::fabs(OkHue(colour) - OkHue(rule)) < 2.0f && OkChroma(colour) > 0.07f);
    }
    CHECK(dl::LightingSet{}.seaGlow == 0.0f && OkHue(rule) > 190.0f && OkHue(rule) < 215.0f);
    // the energy fades by e over sea_glow_fade (about 0.6 s: a glow dies within about a second), the same over a second whatever the
    // frame rate
    const float fade = ShippedSet(dl::kLightClear).seaGlowFade;
    CHECK(fade >= 0.4f && fade <= 0.9f);
    for (const int frames : {30, 60, 144})
    {
        float energy = 1.0f;
        for (int f = 0; f < frames; ++f)
        {
            energy *= dl::SeaEnergyKeep(1.0f / static_cast<float>(frames), fade);
        }
        CHECK(Near(energy, std::exp(-1.0f / fade), 1.0e-4f) && energy < 0.25f);
    }
    CHECK(dl::SeaEnergyKeep(0.0f, fade) == 1.0f && dl::SeaEnergyKeep(-1.0f, fade) == 1.0f);
    // the energy lies over the map of the shore: the same ground, texels of at most a quarter metre
    dl::ShoreMap shore;
    shore.texel = 0.5f;
    shore.nx = 331;
    shore.nz = 281;
    const dl::SeaEnergyGrid grid = dl::SeaEnergyGridOf(shore);
    CHECK(grid.texel <= 0.25f && Near(grid.texel * static_cast<float>(grid.nx), shore.texel * static_cast<float>(shore.nx), 1.0e-4f) &&
          Near(grid.texel * static_cast<float>(grid.nz), shore.texel * static_cast<float>(shore.nz), 1.0e-4f));
    // the lit water drifts slowly and spreads a little each frame
    CHECK(Near(length(float3(SeaDrift(0.3f).x, 0.0f, SeaDrift(0.3f).y)), SEA_DRIFT, 1.0e-5f) && SEA_DRIFT < 0.5f);
    CHECK(SeaSpreadPart(1.0f / 60.0f) > 0.0f && SeaSpreadPart(1.0f / 60.0f) < 0.2f && SeaSpreadPart(1.0f) == 1.0f);
    TestSeaStamps();
    // the light of the energy: none without energy whatever the grain and the layer under it; a deep blue at a low energy, cyan in the
    // body, the white-cyan core of the set only from SEA_GLOW_CORE; more energy, more light
    const float3 core = rule;
    CHECK(Near3(SeaGlowLight(0.0f, 3.0f, 0.0f, core), float3(0.0f, 0.0f, 0.0f), 0.0f) &&
          Near3(SeaGlowColour(SEA_GLOW_FROM, core), float3(0.0f, 0.0f, 0.0f), 0.0f));
    const float3 low = SeaGlowColour(0.1f, core);
    const float3 body = SeaGlowColour(0.7f, core);
    const float3 hot = SeaGlowColour(3.0f, core);
    std::printf("  sea glow: the ramp's hue %.0f at a low energy, %.0f in the body, %.0f at the core (the core's own %.0f)\n", OkHue(low),
                OkHue(body), OkHue(hot), OkHue(core));
    CHECK(OkHue(low) > 250.0f && OkHue(low) < 262.0f && OkChroma(low / std::max(low.z, 1.0e-6f)) > 0.18f); // ultramarine, no violet
    CHECK(OkHue(body) > 215.0f && OkHue(body) < 250.0f && Near(OkHue(hot), OkHue(core), 1.0f));
    const auto whiteness = [](const float3& c) { return std::min(c.x, std::min(c.y, c.z)) / std::max(c.x, std::max(c.y, c.z)); };
    bool coreOnlyHigh = true;
    float last = 0.0f;
    bool rising = true;
    for (int i = 1; i <= 60; ++i)
    {
        const float e = 0.05f * static_cast<float>(i);
        const float3 c = SeaGlowColour(e, core);
        coreOnlyHigh = coreOnlyHigh && (e >= SEA_GLOW_CORE || whiteness(c) < 0.1f);
        rising = rising && length(c) > last;
        last = length(c);
    }
    CHECK(coreOnlyHigh && rising && whiteness(hot) > 0.35f);
    // however strong the breaker, its light stays under SEA_GLOW_MOST of the core, so it keeps its colours and its shape
    CHECK(SeaGlowLimit(50.0f) < SEA_GLOW_MOST && SeaGlowLimit(0.2f) > 0.8f * (0.2f - SEA_GLOW_FROM));
    // the grain keeps the mean of the light (it moves light, never makes it) near and far; far away its sparkles are larger (a few
    // pixels across) and gentler, so the far glow keeps a grain and is not a flat fill
    const auto grainOf = [](float footprint, float& spread) {
        double sum = 0.0;
        double square = 0.0;
        const int n = 200000;
        for (int i = 0; i < n; ++i)
        {
            const float g = SeaGrain(3.0f + 0.00731f * static_cast<float>(i) * (1.0f + footprint * 40.0f),
                                     -7.0f + 0.00413f * static_cast<float>(i % 977) * (1.0f + footprint * 40.0f),
                                     0.37f * static_cast<float>(i % 13), footprint);
            sum += g;
            square += static_cast<double>(g) * g;
        }
        const double mean = sum / n;
        spread = static_cast<float>(std::sqrt(std::max(square / n - mean * mean, 0.0)));
        return static_cast<float>(mean);
    };
    float spreadNear = 0.0f;
    float spreadMid = 0.0f;
    float spreadFar = 0.0f;
    const float meanNear = grainOf(0.002f, spreadNear);
    const float meanMid = grainOf(0.03f, spreadMid);
    const float meanFar = grainOf(0.2f, spreadFar);
    std::printf("  sea glow: the grain's mean %.3f near, %.3f at 0.03 m a pixel, %.3f at 0.2 m; its spread %.2f, %.2f, %.2f\n", meanNear,
                meanMid, meanFar, spreadNear, spreadMid, spreadFar);
    CHECK(Near(meanNear, 1.0f, 0.1f) && Near(meanMid, 1.0f, 0.1f) && Near(meanFar, 1.0f, 0.1f));
    CHECK(spreadNear > 2.0f && spreadMid < spreadNear && spreadFar < spreadMid && spreadFar > 0.3f);
    CHECK(SeaGrainLevel(0.002f) == 0.0f && SeaGrainLevel(0.2f) > SeaGrainLevel(0.03f));
    // the glow is whole near the eye and fainter far away, into the haze of the night
    CHECK(SeaGlowAway(5.0f, 0.0f) == 1.0f && SeaGlowAway(SEA_GLOW_NEAR, 0.0f) == 1.0f && SeaGlowAway(100.0f, 0.0f) < SeaGlowAway(50.0f, 0.0f) &&
          SeaGlowAway(300.0f, 0.0f) < 0.25f && SeaGlowAway(300.0f, 0.0f) > 0.1f);
    // a faint glow is mostly sparkles, a core almost even: the same energy and grain give less spread at the core
    const float3 faintSpot = SeaGlowLight(0.2f, 4.0f, 0.0f, core);
    const float3 faintGap = SeaGlowLight(0.2f, 0.0f, 0.0f, core);
    const float3 coreSpot = SeaGlowLight(2.0f, 4.0f, 0.0f, core);
    const float3 coreGap = SeaGlowLight(2.0f, 0.0f, 0.0f, core);
    CHECK(length(faintGap) / length(faintSpot) < length(coreGap) / length(coreSpot));
    // the flash on a post: whole where the crest has just passed and the water is shallow over what stands in it, half gone after
    // fade ln 2, none in open water
    CHECK(Near(SeaHit(0.0f, 0.0f, 1.0f, fade), SEA_HIT, 1.0e-5f) && SeaHit(SEA_HIT_REACH, 0.0f, 1.0f, fade) == 0.0f);
    CHECK(Near(SeaHit(0.0f, fade * 0.6931472f, 1.0f, fade), SEA_HIT * 0.5f, 1.0e-4f));
    // the light thrown on a wall: from lit water only, less higher up and on a face that looks up
    CHECK(SeaSpill(0.0f, 0.2f, 0.0f) == 0.0f && SeaSpill(1.0f, 0.2f, 0.0f) > SeaSpill(1.0f, 1.0f, 0.0f) &&
          SeaSpill(1.0f, 0.2f, 1.0f) < SeaSpill(1.0f, 0.2f, 0.0f) && SeaSpill(1.0f, -0.5f, 0.0f) == 0.0f);
    // ... at the foot of the wall, a tenth of it or less half a metre up
    CHECK(SeaSpill(1.0f, 0.0f, 0.0f) >= 1.0f && SeaSpill(1.0f, 0.5f, 0.0f) < 0.1f * SeaSpill(1.0f, 0.0f, 0.0f));
}

// the storm surge of the opening (docs/DESIGN.md 5.1 beat 5, shaders/surge.hlsli)
void TestSurge()
{
    // none before it began; the open sea, the far sides and the market's terrace never rise
    CHECK(SurgeHeight(6.0f, -40.0f, 0.0f) == 0.0f && SurgeFoam(6.0f, -40.0f, 0.0f) == 0.0f);
    bool bounded = true;
    float highest = 0.0f;
    float steepest = 0.0f;
    for (int k = 0; k <= 60; ++k)
    {
        const float t = 0.25f * static_cast<float>(k);
        for (int i = -30; i <= 30; ++i)
        {
            const float at = 4.0f * static_cast<float>(i);
            bounded = bounded && SurgeHeight(at, -101.0f, t) == 0.0f && SurgeHeight(at, -7.9f, t) == 0.0f && SurgeHeight(87.0f, at, t) == 0.0f &&
                      SurgeHeight(-75.0f, at, t) == 0.0f;
            highest = std::max(highest, SurgeHeight(6.0f, at, t));
            const float foam = SurgeFoam(6.0f, at, t);
            bounded = bounded && foam >= 0.0f && foam < 0.8f; // the wave is seen through its foam
            steepest = std::max(steepest, std::fabs(SurgeSlope(6.0f, at, t).y));
        }
    }
    CHECK(bounded);
    CHECK(highest > SURGE_RISE && highest < SURGE_RISE + SURGE_CREST + 0.3f); // under the market's floor by far
    CHECK(steepest < 3.0f);
    // it travels: the mole is under water before the quay's edge, and that before the houses; then it stays, lower
    CHECK(SurgeHeight(6.0f, -47.0f, 2.2f) > 1.2f && SurgeHeight(6.0f, -26.0f, 2.2f) == 0.0f);
    CHECK(SurgeHeight(6.0f, -26.0f, 4.6f) > 1.2f && SurgeHeight(6.0f, -20.0f, 2.8f) == 0.0f);
    const float left = SurgeHeight(6.0f, -30.0f, 30.0f);
    CHECK(left > 1.2f && left < SURGE_RISE); // the sea lies 1.2 m under the quay's floor
}

// 15. the waves of the sea (docs/DESIGN.md 6.6, shaders/seawaves.hlsli)
void TestSeaWaves()
{
    // the keys: a swell in every set, low enough that nothing standing in the water is drowned or bared (0.3 m), the storm night the
    // roughest (the highest swell, the most ripples), and every wave far from looping over itself (the sum of k A under 1)
    float stormHeight = 0.0f;
    float otherHeight = 0.0f;
    bool gentle = true;
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const dl::LightingSet set = ShippedSet(i);
        float steep = 0.0f;
        for (int w = 0; w < SEA_WAVES; ++w)
        {
            const float4 wave = SeaWaveOf(w, set.swell[0], set.swell[1], set.swell[2] * 0.017453293f);
            steep += wave.z * wave.w;
            gentle = gentle && Near(wave.x * wave.x + wave.y * wave.y, 1.0f, 1.0e-5f);
        }
        std::printf("  sea waves: %-7s swell %.2f m, %.0f m long, toward %.0f degrees, sum of k A %.3f, ripples %.2f\n", dl::kLightingNames[i],
                    set.swell[0], set.swell[1], set.swell[2], steep, set.sea);
        gentle = gentle && set.swell[0] > 0.0f && set.swell[0] <= 0.3f && steep < 0.5f;
        if (i == dl::kLightNight)
        {
            stormHeight = set.swell[0];
        }
        else
        {
            otherHeight = std::max(otherHeight, set.swell[0]);
            CHECK(set.sea < ShippedSet(dl::kLightNight).sea);
        }
    }
    CHECK(gentle && stormHeight > otherHeight);
    // the grid's cells as the shader takes them (KEEP IN SYNC)
    CHECK(SEA_GRID_FIRST == dl::kSeaGridFirst && SEA_GRID_GROWTH == dl::kSeaGridGrowth && SeaGridCell(10.0f) > SeaGridCell(0.0f));
    // the normal is that of the moved surface: the cross product of the moved points a centimetre apart along x and z
    bool normalOk = true;
    for (int i = 0; i < 40; ++i)
    {
        const float x = 3.7f * i;
        const float z = -2.3f * i;
        const float t = 0.4f * i;
        const float3 o = SeaMove(x, z, t, 0.2f, 20.0f, 0.5f, 0.01f);
        const float3 ax = float3(0.01f, 0.0f, 0.0f) + SeaMove(x + 0.01f, z, t, 0.2f, 20.0f, 0.5f, 0.01f) - o;
        const float3 az = float3(0.0f, 0.0f, 0.01f) + SeaMove(x, z + 0.01f, t, 0.2f, 20.0f, 0.5f, 0.01f) - o;
        const float3 numeric = normalize(cross(az, ax));
        const float3 analytic = normalize(SeaSwellNormal(x, z, t, 0.2f, 20.0f, 0.5f, SeaFootprint(float3(0.0f, 1.0f, 0.0f), 0.01f)));
        normalOk = normalOk && dot(numeric, analytic) > 0.9999f;
    }
    CHECK(normalOk);
    // a wave shorter than four cells of the grid is gone, one of eight or more is whole
    CHECK(SeaSeen(4.0f, 1.0f) == 0.0f && SeaSeen(8.0f, 1.0f) == 1.0f);
    // the pixel lets a wave go before the Nyquist limit of two footprints: none under three, all from six
    CHECK(SeaShown(3.0f, 1.0f) == 0.0f && SeaShown(6.0f, 1.0f) == 1.0f && SeaShown(4.0f, 1.0f) > 0.0f);
    // the strokes of a light in the water (SeaStrokes): about a quarter of the water, drawn whole or not at all but for their edges, long
    // across the view whichever way the eye looks, as many of them near as far, for they are sized by the pixel
    for (const float metres : {0.004f, 0.03f, 0.2f}) // along the view a pixel
    {
        for (int way = 0; way < 2; ++way)
        {
            const float4 foot(way == 0 ? 0.0f : 1.0f, way == 0 ? 1.0f : 0.0f, 0.3f * metres, metres); // looking along z, along x
            int in = 0;
            int edge = 0;
            int acrossCuts = 0;
            int alongCuts = 0;
            const int side = 300;
            const auto at = [&](int i, int j)
            {
                const float a = 40.0f + metres * static_cast<float>(i); // across the view
                const float b = 60.0f + metres * static_cast<float>(j); // along it
                return way == 0 ? SeaStrokes(a, b, 1.0f, foot) : SeaStrokes(b, a, 1.0f, foot);
            };
            for (int i = 0; i < side; ++i)
            {
                for (int j = 0; j < side; ++j)
                {
                    const float s = at(i, j);
                    in += s > 0.5f ? 1 : 0;
                    edge += s > 0.05f && s < 0.95f ? 1 : 0;
                    acrossCuts += (s > 0.5f) != (at(i + 1, j) > 0.5f) ? 1 : 0;
                    alongCuts += (s > 0.5f) != (at(i, j + 1) > 0.5f) ? 1 : 0;
                }
            }
            const float all = static_cast<float>(side * side);
            const float bar = 2.0f * static_cast<float>(in) / static_cast<float>(std::max(alongCuts, 1)); // the mean run along the view, in pixels
            std::printf("  sea strokes: %.3f m a pixel, view along %s: %.2f of the water, %.2f edges, %.1f pixels high, %.1f times as long\n",
                        Show(metres), way == 0 ? "z" : "x", Show(static_cast<float>(in) / all), Show(static_cast<float>(edge) / all), Show(bar),
                        Show(static_cast<float>(alongCuts) / static_cast<float>(std::max(acrossCuts, 1))));
            CHECK(static_cast<float>(in) > 0.15f * all && static_cast<float>(in) < 0.5f * all);
            CHECK(bar > 2.0f && bar < 10.0f && alongCuts > 3 * acrossCuts);
        }
    }
    // the crests of the swell along one front (the line of the phase of the band's middle): arcs a few metres long with gaps between,
    // never one line across the sea; across the front the band is narrow
    const float4 swell = SeaWaveOf(0, 0.06f, 14.0f, 0.35f);
    const float middle = 1.5707963f + SEA_CREST_PAST;
    int arcs = 0;
    int lit = 0;
    float longest = 0.0f;
    float run = 0.0f;
    bool was = false;
    const int samples = 4000;
    for (int i = 0; i < samples; ++i)
    {
        const float along = 0.05f * i; // metres along the front
        const float x = swell.y * along + swell.x * middle / swell.z;
        const float z = -swell.x * along + swell.y * middle / swell.z;
        const float phase = SeaPhase(swell, x, z, 0.0f);
        const bool on = SeaCrestBand(phase) * SeaArc(swell.y * x - swell.x * z, 0.0f, SeaCrestIndex(phase)) > 0.5f;
        arcs += on && !was ? 1 : 0;
        lit += on ? 1 : 0;
        run = on ? run + 0.05f : 0.0f;
        longest = std::max(longest, run);
        was = on;
    }
    float across = 0.0f;
    for (int i = 0; i < 1400; ++i)
    {
        across += SeaCrestBand(6.2831853f * i / 1400.0f) > 0.5f ? 14.0f / 1400.0f : 0.0f;
    }
    std::printf("  sea waves: %d arcs along 200 m of a front, %.0f%% of it lit, the longest %.1f m; the band %.2f m across a 14 m wave\n", arcs,
                100.0f * lit / samples, longest, across);
    CHECK(arcs >= 10 && lit > samples / 5 && lit < samples * 4 / 5 && longest < 25.0f && across < 0.15f * 14.0f && across > 0.3f);
    // over the open sea at three moments the crests (over half) are on a few hundredths of it; far away (two metres a pixel) none
    int crests = 0;
    int far = 0;
    for (int t = 0; t < 3; ++t)
    {
        for (int i = 0; i < 160; ++i)
        {
            for (int j = 0; j < 160; ++j)
            {
                crests += SeaCrests(i * 0.25f, j * 0.25f, 30.0f, 1.7f * t, 0.06f, 14.0f, 0.35f, 0.01f) > 0.5f ? 1 : 0;
                far += SeaCrests(i * 0.25f, j * 0.25f, 30.0f, 1.7f * t, 0.06f, 14.0f, 0.35f, 2.0f) > 0.0f ? 1 : 0;
            }
        }
    }
    const float share = crests / (3.0f * 160.0f * 160.0f);
    std::printf("  sea waves: crests on %.1f%% of the open sea\n", 100.0f * share);
    CHECK(share > 0.01f && share < 0.15f && far == 0);
    // the broken water of the storm night's open sea (SeaOpenCrests, DESIGN 6.6): over a square of 400 m at sea_crests 1, sparse (broken
    // water on a few hundredths of the sea), as pale on the swell's crest bands as off them (no rows along its fronts), of more than one
    // brightness, and gone into the haze and where a pixel is longer than the largest crest
    {
        const float bearing = 35.0f * 3.14159265f / 180.0f; // the shipped swell
        const float4 storm = SeaWaveOf(0, 0.15f, 32.0f, bearing);
        const float2 toward(std::sin(bearing), std::cos(bearing));
        int on = 0;
        float onBand = 0.0f;
        float offBand = 0.0f;
        int nBand = 0;
        int nOff = 0;
        float faint = 1.0f;
        float brightest = 0.0f;
        for (int i = 0; i < 400; ++i)
        {
            for (int j = 0; j < 400; ++j)
            {
                const float x = i * 1.0f;
                const float z = j * 1.0f;
                const float pale = SeaOpenCrests(float2(x, z), 0.0f, 1.0f, 2.0f, toward, 1.0f);
                on += pale > 0.05f ? 1 : 0;
                if (pale > 0.05f)
                {
                    faint = std::min(faint, pale);
                    brightest = std::max(brightest, pale);
                }
                const bool band = SeaCrestBand(SeaPhase(storm, x, z, 2.0f)) > 0.0f;
                (band ? onBand : offBand) += pale;
                (band ? nBand : nOff) += 1;
            }
        }
        const float patches = on / (400.0f * 400.0f);
        const float rows = (onBand / nBand) / std::max(offBand / nOff, 1.0e-6f);
        std::printf("  the open sea's broken water on %.1f%% of it, %.2f times as pale on the swell's crests as off them\n",
                    100.0f * patches, static_cast<double>(rows));
        CHECK(patches > 0.01f && patches < 0.12f && rows > 0.8f && rows < 1.25f && brightest > 2.0f * faint);
        // the crests grow and die: half a life later most of the broken places are others, and over a fiftieth of a second none jumps
        int stayed = 0;
        int were = 0;
        float jump = 0.0f;
        for (int i = 0; i < 300; ++i)
        {
            for (int j = 0; j < 300; ++j)
            {
                const auto at = [&](float t) { // the place carried along with the crests, so that only their own change is seen
                    const float way = SEA_OPEN_DRIFT * t;
                    return SeaOpenCrests(float2(i * 1.0f, j * 1.0f) + toward * way, 0.0f, 1.0f, t, toward, 1.0f);
                };
                const float now = at(2.0f);
                jump = std::max(jump, std::abs(at(2.02f) - now));
                were += now > 0.2f ? 1 : 0;
                stayed += now > 0.2f && at(2.0f + 0.5f * SEA_OPEN_LIFE) > 0.2f ? 1 : 0;
            }
        }
        std::printf("  of the broken places %.2f are still broken half a life later, the most a place changes in 0.02 s is %.3f\n",
                    static_cast<double>(stayed) / were, static_cast<double>(jump));
        CHECK(stayed < 0.5f * were && jump < 0.1f);
        CHECK(SeaOpenCrests(float2(3.0f, 4.0f), SEA_OPEN_FAR, 0.1f, 0.0f, toward, 1.0f) == 0.0f &&
              SeaOpenCrests(float2(3.0f, 4.0f), 0.0f, 8.0f * SEA_OPEN_WIDE, 0.0f, toward, 1.0f) == 0.0f);
    }
    // the waves of the coast: whole at it, none past their reach, and their fronts run in (a phase lies nearer the coast later)
    CHECK(SeaCoastShare(0.0f) == 1.0f && SeaCoastShare(SEA_COAST_REACH) == 0.0f && SeaCoastSlope(SEA_COAST_REACH + 1.0f, 3.0f, 0.2f) == 0.0f);
    const float before = SeaCoastPhase(6.0f, 0.0f);
    CHECK(SeaCoastPhase(6.0f - 0.5f, 0.5f) > before - 1.0e-3f && SeaCoastPhase(6.0f, 0.5f) > before);
    // the footprint: as wide as given across the view, 1 / sin longer along it for a low eye, the same both ways looking down
    const float3 low = normalize(float3(0.0f, 0.1f, -1.0f)); // the eye looks toward +z, a little down
    const float4 lowFoot = SeaFootprint(low, 0.1f);
    CHECK(Near(lowFoot.x, 0.0f, 1.0e-6f) && Near(lowFoot.y, 1.0f, 1.0e-6f) && Near(lowFoot.z, 0.1f, 1.0e-6f) &&
          Near(lowFoot.w, 0.1f / low.y, 1.0e-4f));
    CHECK(Near(SeaFootAlong(lowFoot, 1.0f, 0.0f), 0.1f, 1.0e-6f) && Near(SeaFootAlong(lowFoot, 0.0f, 1.0f), lowFoot.w, 1.0e-6f));
    const float4 downFoot = SeaFootprint(float3(0.0f, 1.0f, 0.0f), 0.1f);
    CHECK(Near(SeaFootAlong(downFoot, 0.6f, 0.8f), 0.1f, 1.0e-6f));
    // the roughness: what a pixel leaves out of the ripples is its slope variance on each axis, so the drawn and the left-out variance
    // add up to the same at every footprint along the view and across it (measured: the mean square of the drawn slopes over many
    // places), and it grows with the footprint
    float2 last(0.0f, 0.0f);
    float2 total(-1.0f, -1.0f);
    bool kept = true;
    for (const float footprint : {0.0001f, 0.01f, 0.02f, 0.05f, 0.1f, 0.4f, 2.0f})
    {
        const float4 foot = SeaFootprint(low, footprint);
        double squareAlong = 0.0;
        double squareAcross = 0.0;
        const int count = 40000;
        for (int k = 0; k < count; ++k)
        {
            const float x = 0.731f * static_cast<float>(k % 211) + 0.11f * static_cast<float>(k / 211);
            const float z = 0.517f * static_cast<float>(k / 211) - 0.093f * static_cast<float>(k % 211);
            const float2 slope = SeaRipples(x, z, 0.37f * static_cast<float>(k % 7), 0.7f, 0.0f, foot);
            squareAlong += slope.y * slope.y; // along the view: +z
            squareAcross += slope.x * slope.x;
        }
        const float2 left = SeaSlopeVariance(0.7f, 0.0f, 0.0f, 20.0f, 0.0f, foot);
        const float sumAlong = static_cast<float>(squareAlong / count) + left.x;
        const float sumAcross = static_cast<float>(squareAcross / count) + left.y;
        kept = kept && left.x >= last.x && left.y >= last.y &&
               (total.x < 0.0f || (std::fabs(sumAlong - total.x) < 0.05f * total.x && std::fabs(sumAcross - total.y) < 0.05f * total.y));
        if (total.x < 0.0f)
        {
            total = float2(sumAlong, sumAcross);
        }
        last = left;
    }
    // no comb: where a pixel draws few of the ripples (0.35 m of water: the four longest), none of them is one even sine over a wide water. The
    // share of the drawn variance that one sine of a ripple's own length and way holds over 96 m by 96 m is under a sixth (one of four even
    // sines would hold a quarter or more)
    {
        const float4 foot = SeaFootprint(float3(0.0f, 1.0f, 0.0f), 0.35f);
        float most = 0.0f;
        for (int i = 0; i < 4; ++i)
        {
            const float4 r = SeaRippleOf(i, 0.0f);
            const float k = 6.2831853f / r.z;
            double even = 0.0;
            double odd = 0.0;
            double square = 0.0;
            const int side = 160;
            for (int a = 0; a < side * side; ++a)
            {
                const float x = 0.6f * static_cast<float>(a % side);
                const float z = 0.6f * static_cast<float>(a / side);
                const float2 slope = SeaRipples(x, z, 3.0f, 0.7f, 0.0f, foot);
                const float along = slope.x * r.x + slope.y * r.y;
                even += along * std::cos(k * (r.x * x + r.y * z));
                odd += along * std::sin(k * (r.x * x + r.y * z));
                square += along * along;
            }
            most = std::max(most, static_cast<float>(2.0 * (even * even + odd * odd) / (square * side * side)));
        }
        std::printf("  sea ripples: one even sine holds at most %.2f of the slopes a coarse pixel draws\n", Show(most));
        CHECK(most < 0.16f);
    }
    std::printf("  sea roughness: slope variance %.4f along, %.4f across in all; %.4f, %.4f left out far away\n",
                static_cast<double>(total.x), static_cast<double>(total.y), static_cast<double>(last.x), static_cast<double>(last.y));
    const float2 nearLeft = SeaSlopeVariance(0.7f, 0.0f, 0.0f, 20.0f, 0.0f, SeaFootprint(low, 0.0001f));
    CHECK(kept && Near(nearLeft.x + nearLeft.y, SEA_CAPILLARY * SeaChop(0.7f), 1.0e-6f));
    // seen low the waves running toward the eye leave the normal first: at a middle footprint more is left out along the view
    const float2 midway = SeaSlopeVariance(0.7f, 0.0f, 0.0f, 20.0f, 0.0f, SeaFootprint(low, 0.04f));
    const float2 middleLeft(midway.x - nearLeft.x, midway.y - nearLeft.y);
    std::printf("  sea roughness seen low at 4 cm a pixel: the ripples leave out %.4f along the view, %.4f across\n",
                static_cast<double>(middleLeft.x), static_cast<double>(middleLeft.y));
    CHECK(middleLeft.x > 2.0f * middleLeft.y);
    // the rough sea mirrors the sky over the horizon, by two slope deviations along the view
    CHECK(SeaMirrorLift(0.0f) > 0.0f && SeaMirrorLift(0.01f) > SeaMirrorLift(0.001f) && Near(SeaMirrorLift(0.005f), 0.2f, 1.0e-5f));
    // what spreads the mirrored sky across the view is the ripples a pixel leaves out: none near (the clouds' cuts stay in the mirror),
    // the more the farther, a tenth of a radian far away: many texels of the map of the sky
    const auto ripplesLeft = [&](float footprint)
    {
        const float4 foot = SeaFootprint(low, footprint);
        return SeaSlopeVariance(0.7f, 0.0f, 0.0f, 20.0f, 0.0f, foot).y - SeaCapillaryVariance(0.7f, 0.0f, foot).y;
    };
    CHECK(Near(ripplesLeft(0.0001f), 0.0f, 1.0e-7f) && ripplesLeft(0.05f) > ripplesLeft(0.01f) && ripplesLeft(2.0f) > ripplesLeft(0.05f));
    std::printf("  sea mirror: level %.1f of the map of the sky at 1 cm a pixel, %.1f at 5 cm, %.1f at 2 m\n",
                static_cast<double>(SkyMapLevel(SeaMirrorSpread(ripplesLeft(0.01f)))),
                static_cast<double>(SkyMapLevel(SeaMirrorSpread(ripplesLeft(0.05f)))),
                static_cast<double>(SkyMapLevel(SeaMirrorSpread(ripplesLeft(2.0f)))));
    CHECK(SkyMapLevel(SeaMirrorSpread(ripplesLeft(2.0f))) > 3.0f);
    // the wind's spread (SeaSpread): the gain keeps the ripples' whole slope variance, and far away (every ripple left out) the slopes
    // across the wind are a small share of those along it
    double table = 0.0;
    double spread = 0.0;
    for (int i = 0; i < SEA_RIPPLES; ++i)
    {
        table += kSeaRipples[i].z * kSeaRipples[i].z;
        const double c = std::cos(kSeaRipples[i].x);
        spread += kSeaRipples[i].z * kSeaRipples[i].z * c * c * c * c;
    }
    CHECK(Near(static_cast<float>(std::sqrt(table / spread)), SEA_SPREAD_GAIN, 0.002f));
    const float2 windLeft = SeaSlopeVariance(0.7f, 0.0f, 0.0f, 20.0f, 0.0f, SeaFootprint(low, 100.0f));
    std::printf("  sea roughness with the wind along the view: %.4f along, %.4f across (%.2f)\n", static_cast<double>(windLeft.x),
                static_cast<double>(windLeft.y), static_cast<double>(windLeft.y / windLeft.x));
    CHECK(windLeft.y < 0.25f * windLeft.x);
    // the shelter of the coast: the ripples a part at the coast, whole from SEA_SHELTER out, rising on the way
    CHECK(Near(SeaShelter(0.0f), SEA_SHELTER_LEAST, 1.0e-6f) && SeaShelter(SEA_SHELTER) == 1.0f && SeaShelter(8.0f) > SeaShelter(4.0f));
    // the swell's waves too: far away the whole swell is roughness
    const float4 farFoot = SeaFootprint(low, 100.0f);
    const float2 calm = SeaSlopeVariance(0.7f, 0.0f, 0.0f, 20.0f, 0.0f, farFoot);
    const float2 swollen = SeaSlopeVariance(0.7f, 0.0f, 0.2f, 20.0f, 0.0f, farFoot);
    CHECK(swollen.x + swollen.y > calm.x + calm.y);
    // the body (DESIGN 6.6): light seen steeply, deep toward the horizon
    const float3 light(0.8f, 0.6f, 0.4f);
    const float3 deepColour(0.1f, 0.2f, 0.3f);
    CHECK(Near(SeaBody(light, deepColour, 1.0f).x, light.x, 1.0e-6f) && Near(SeaBody(light, deepColour, 0.0f).x, deepColour.x, 1.0e-6f));
    CHECK(SeaSteep(0.1f) < SeaSteep(0.3f) && SeaSteep(SEA_STEEP) == 1.0f);
    // the bed through shallow water, the red taken first; nothing of a bed of light 1 under the level bed's 3.8 m (tools/map/island/land.py
    // SEA floor -4 m) at any view, so the sea over the bed and over nothing past it (the depth copy's far plane) is one colour
    const float3 shallowThrough = SeaThrough(SeaPath(0.2f, 0.7f));
    CHECK(shallowThrough.z > 0.5f && shallowThrough.x < shallowThrough.z);
    bool seamless = true;
    for (int k = 1; k <= 50; ++k)
    {
        const float down = 0.02f * static_cast<float>(k);
        const float3 body = SeaBody(light, deepColour, down);
        const float3 overBed = SeaUp(body, float3(1.0f, 1.0f, 1.0f), 3.8f, down);
        const float3 overNothing = SeaUp(body, float3(0.0f, 0.0f, 0.0f), 300.0f, down);
        seamless = seamless && std::fabs(overBed.x - overNothing.x) < 1.0f / 255.0f && std::fabs(overBed.y - overNothing.y) < 1.0f / 255.0f &&
                   std::fabs(overBed.z - overNothing.z) < 1.0f / 255.0f;
    }
    CHECK(seamless);
    // the light at the edge of the water: the bed whole at no depth, a steady change from there
    CHECK(Near(SeaUp(deepColour, light, 0.0f, 0.5f).x, light.x, 1.0e-6f));
    CHECK(std::fabs(SeaUp(deepColour, light, 0.01f, 0.5f).x - light.x) < 0.05f);
    // the sea's colours of each set: by day #70DFED seen steeply to #43ABDF toward the horizon (DESIGN 6.6), the steep one lighter in
    // every set; the evening a rose grey-violet (hue 320 to 360, a violet warmed toward rose); the nights in the ranges of 6.11 (the
    // storm a near-grey blue, chroma at most 0.03 and a little over for rounding; the clear night an ultramarine, hue 250 to 265, chroma
    // 0.06 to 0.12, toward #0B1A4A far away)
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const dl::LightingSet set = ShippedSet(i);
        const float3 shallow(set.seaShallow[0], set.seaShallow[1], set.seaShallow[2]);
        const float3 deep(set.seaDeep[0], set.seaDeep[1], set.seaDeep[2]);
        std::printf("  sea colours of set %d: steep L %.2f C %.3f h %.0f, horizon L %.2f C %.3f h %.0f\n", i, static_cast<double>(OkLab(shallow).x),
                    static_cast<double>(OkChroma(shallow)), static_cast<double>(OkHue(shallow)), static_cast<double>(OkLab(deep).x),
                    static_cast<double>(OkChroma(deep)), static_cast<double>(OkHue(deep)));
        CHECK(OkLab(shallow).x > OkLab(deep).x);
        if (i == dl::kLightNoon)
        {
            CHECK(Near(shallow.x, 0.162f, 0.003f) && Near(shallow.y, 0.738f, 0.003f) && Near(shallow.z, 0.847f, 0.003f));
            CHECK(Near(deep.x, 0.056f, 0.003f) && Near(deep.y, 0.407f, 0.003f) && Near(deep.z, 0.738f, 0.003f));
        }
        else if (i == dl::kLightEvening)
        {
            CHECK(OkHue(shallow) > 320.0f && OkHue(shallow) < 360.0f && OkHue(deep) > 320.0f && OkHue(deep) < 360.0f);
            CHECK(OkChroma(shallow) < 0.08f && OkChroma(deep) < 0.08f);
        }
        else if (i == dl::kLightNight)
        {
            CHECK(OkChroma(shallow) <= 0.035f && OkChroma(deep) <= 0.035f && OkLab(shallow).x < 0.45f);
        }
        else
        {
            CHECK(OkHue(deep) > 250.0f && OkHue(deep) < 265.0f && OkChroma(deep) > 0.06f && OkChroma(deep) < 0.12f && OkLab(deep).x < 0.37f);
            CHECK(OkHue(shallow) > 250.0f && OkHue(shallow) < 265.0f && OkChroma(shallow) > 0.06f && OkChroma(shallow) < 0.12f);
        }
    }
}

// ---- 6b. the map of the sky that the sea mirrors (docs/DESIGN.md 6.6, shaders/sky.hlsli SkyMapUv, render/SkyMap.h)
void TestSkyMap()
{
    CHECK(SKY_MAP_WIDTH == dl::kSkyMapWidth && SKY_MAP_HEIGHT == dl::kSkyMapHeight);
    CHECK(Near(SKY_MAP_TEXEL, 6.2831853f / static_cast<float>(SKY_MAP_WIDTH), 1.0e-6f));
    // the levels asked for exist: each half the one before, whole texels to the last
    CHECK((dl::kSkyMapWidth >> (dl::kSkyMapLevels - 1)) >= 1 && (dl::kSkyMapHeight >> (dl::kSkyMapLevels - 1)) >= 1);
    // a ray goes to its place in the map and back, all round and from the horizon nearly to straight up; the place is inside the map
    float worst = 0.0f;
    bool inside = true;
    for (int a = 0; a < 72; ++a)
    {
        for (int h = 0; h <= 40; ++h)
        {
            const float bearing = 0.0872665f * static_cast<float>(a) - 3.1f;
            const float height = 0.0389f * static_cast<float>(h); // 0 .. 89 degrees
            const float3 ray(std::sin(bearing) * std::cos(height), std::sin(height), std::cos(bearing) * std::cos(height));
            const float2 uv = SkyMapUv(ray);
            inside = inside && uv.x >= 0.0f && uv.x <= 1.0f && uv.y >= 0.0f && uv.y <= 1.0f;
            worst = std::max(worst, length(SkyMapRay(uv) - ray));
        }
    }
    CHECK(inside && worst < 0.1f * SKY_MAP_TEXEL);
    // ... and straight up, where every bearing meets, is a number at the last row
    const float2 up = SkyMapUv(float3(0.0f, 1.0f, 0.0f));
    CHECK(up.x >= 0.0f && up.x <= 1.0f && Near(up.y, 1.0f, 1.0e-6f) && Near(SkyMapRay(up).y, 1.0f, 1.0e-6f));
    // no seam: the two ends of the map are one bearing (the sampler wraps), just either side of it the rays are neighbours
    CHECK(length(SkyMapRay(float2(0.0f, 0.3f)) - SkyMapRay(float2(1.0f, 0.3f))) < 1.0e-5f);
    CHECK(SkyMapUv(normalize(float3(-0.001f, 0.1f, -1.0f))).x < 0.001f && SkyMapUv(normalize(float3(0.001f, 0.1f, -1.0f))).x > 0.999f);
    // the rows lie closest at the horizon: a row over it is a small part of a texel's width, one at 45 degrees about a texel
    const float row = 1.0f / static_cast<float>(SKY_MAP_HEIGHT);
    const auto rowAngle = [&](float v) { return std::acos(std::min(dot(SkyMapRay(float2(0.5f, v)), SkyMapRay(float2(0.5f, v + row))), 1.0f)); };
    CHECK(rowAngle(0.16f) < 0.5f * SKY_MAP_TEXEL && rowAngle(0.70f) < 2.0f * SKY_MAP_TEXEL);
    // the level: the whole map where nothing spreads the rays, one level more for twice the spread, a texel of the level the spread
    CHECK(SkyMapLevel(0.0f) == 0.0f && SkyMapLevel(0.5f * SKY_MAP_TEXEL) == 0.0f);
    CHECK(Near(SkyMapLevel(2.0f * SKY_MAP_TEXEL), 1.0f, 1.0e-4f) && Near(SkyMapLevel(0.08f) - SkyMapLevel(0.04f), 1.0f, 1.0e-4f));
    CHECK(Near(SKY_MAP_TEXEL * std::exp2(SkyMapLevel(0.05f)), 0.05f, 1.0e-4f));
}

// ---- 6c. the six walls of the plain houses in the four lightings (docs/DESIGN.md 6.2, 6.12): their values and hues spread
// apart in the data (tools/map/island/spec.py PLAIN walls) must stay apart in the final colour of each moment, or the town
// reads as one mass at evening and night. Read from the data, so the test follows a change of it.
std::vector<float3> PlainWalls()
{
    std::vector<float3> walls;
    std::ifstream file("tools/map/island/spec.py", std::ios::binary);
    std::stringstream text;
    text << file.rdbuf();
    const std::string s = text.str();
    const std::size_t plain = s.find("PLAIN = dict(");
    const std::size_t at = plain == std::string::npos ? plain : s.find("walls=(", plain);
    if (at == std::string::npos)
    {
        return walls;
    }
    std::size_t i = at + 7;
    std::vector<float> numbers;
    while (numbers.size() < 18 && i < s.size())
    {
        if ((s[i] >= '0' && s[i] <= '9') || s[i] == '.')
        {
            char* end = nullptr;
            numbers.push_back(std::strtof(s.c_str() + i, &end));
            i = static_cast<std::size_t>(end - s.c_str());
        }
        else
        {
            ++i;
        }
    }
    for (std::size_t k = 0; k + 2 < numbers.size(); k += 3)
    {
        walls.push_back(float3(numbers[k], numbers[k + 1], numbers[k + 2]));
    }
    return walls;
}

void TestHouseWalls()
{
    dl::LightingSettings set;
    CHECK(ShippedSettings(set));
    const std::vector<float3> walls = PlainWalls();
    CHECK(walls.size() == 6);
    if (walls.size() != 6)
    {
        return;
    }
    const char* names[dl::kLightingCount] = {"noon", "evening", "storm night", "clear night"};
    for (int m = 0; m < dl::kLightingCount; ++m)
    {
        const dl::LightingSet look = ShippedSet(m);
        const float3 toLight = normalize(float3(look.toLight[0], look.toLight[1], look.toLight[2]));
        const float3 lit = normalize(float3(toLight.x, 0.0f, toLight.z));          // a wall that faces the sun or the moon
        const float3 shade = normalize(float3(-toLight.z, 0.0f, toLight.x));       // a wall at a right angle to it: the sky alone
        const float3 grey = Seen(set, look, float3(0.6f, 0.6f, 0.6f), lit, 1.0f);
        std::printf("  walls %s: a neutral grey in the light chroma %.3f hue %.0f\n", names[m], Show(OkChroma(grey)),
                    Show(OkHue(grey)));
        float litL = 1.0f; // the six walls' mean lightness on the face in the light
        for (int face = 0; face < 2; ++face)
        {
            std::vector<float3> lab; // OKLab of each wall as the screen shows it
            std::vector<float3> lch; // and its lightness, chroma, hue
            float3 mean(0.0f, 0.0f, 0.0f);
            for (const float3& w : walls)
            {
                const float3 c = Seen(set, look, w, face == 0 ? lit : shade, face == 0 ? 1.0f : 0.0f);
                lab.push_back(OkLab(c));
                lch.push_back(float3(OkLab(c).x, OkChroma(c), OkHue(c)));
                mean = mean + OkLab(c) * (1.0f / 6.0f);
            }
            // the houses take the walls in turn (art/houses/look.py), so each wall and the next stand side by side. Their OKLab
            // distance (value, hue and chroma at once: under a blue light a pale yellow turns grey, and a grey beside a blue is
            // still two colours) is taken over their mean lightness, since a difference is seen against the brightness of the face
            // (a face in shade is darker as a whole, its steps smaller in the same proportion). The data has 0.147 at the least
            // (cream beside mint); the screen keeps two thirds of it, 0.10. The same for the range of values: the data's darkest
            // wall is 0.32 under its lightest, the screen keeps 0.25.
            float nearest = 1.0f;
            float least = 1.0f;
            float most = 0.0f;
            for (std::size_t i = 0; i < 6; ++i)
            {
                const float3 d = lab[i] - lab[(i + 1) % 6];
                nearest = std::min(nearest, length(d) / (0.5f * (lab[i].x + lab[(i + 1) % 6].x)));
                least = std::min(least, lch[i].x);
                most = std::max(most, lch[i].x);
            }
            // the hues of the walls that keep a colour (chroma 0.015 or more) span an arc of the wheel: 360 less the widest gap
            // between two of them side by side on it
            std::vector<float> hues;
            for (const float3& c : lch)
            {
                if (c.y >= 0.015f)
                {
                    hues.push_back(c.z);
                }
            }
            std::sort(hues.begin(), hues.end());
            float span = 0.0f;
            if (hues.size() >= 2)
            {
                float gap = 360.0f - hues.back() + hues.front();
                for (std::size_t i = 0; i + 1 < hues.size(); ++i)
                {
                    gap = std::max(gap, hues[i + 1] - hues[i]);
                }
                span = 360.0f - gap;
            }
            const float meanChroma = std::sqrt(mean.y * mean.y + mean.z * mean.z);
            float meanHue = std::atan2(mean.z, mean.y) * 180.0f / 3.14159265f;
            meanHue = meanHue < 0.0f ? meanHue + 360.0f : meanHue;
            std::printf("  walls %s %s: L", names[m], face == 0 ? "lit" : "shade");
            for (const float3& c : lch)
            {
                std::printf(" %.2f", Show(c.x));
            }
            std::printf(", chroma");
            for (const float3& c : lch)
            {
                std::printf(" %.3f", Show(c.y));
            }
            std::printf(", hue");
            for (const float3& c : lch)
            {
                std::printf(" %.0f", Show(c.z));
            }
            std::printf("; neighbours %.3f apart, L spread %.2f of the lightest, hues over %.0f degrees, mean hue %.0f chroma %.3f\n",
                        Show(nearest), Show((most - least) / most), Show(span), Show(meanHue), Show(meanChroma));
            // noon's sunlit face is printed and not held: the sun of noon lifts the cream and the mint over the shoulder's knee,
            // where they meet (0.06); a lower sun there breaks the sky and the clouds of 6.3, so it is left open
            const bool held = !(m == dl::kLightNoon && face == 0);
            CHECK(!held || nearest >= 0.10f);             // every pair side by side reads as two colours
            CHECK(!held || most - least >= 0.25f * most); // and the six span a range of values
            CHECK(span >= 45.0f); // and of hues: not six values of the light's one colour (12 to 31 degrees read as one mass)
            // the mood of the moment is kept on them (6.2, 6.11): the evening's sun warm and its shade violet, both nights blue
            if (m == dl::kLightEvening)
            {
                CHECK(face == 0 ? (meanHue >= 20.0f && meanHue <= 100.0f) : (meanHue >= 250.0f && meanHue <= 340.0f));
            }
            if (m == dl::kLightNight || m == dl::kLightClear)
            {
                // the storm a near-grey blue, chroma 0.02 to 0.03; the clear night an ultramarine
                CHECK(meanHue >= 230.0f && meanHue <= 280.0f && meanChroma >= (m == dl::kLightNight ? 0.018f : 0.03f));
                CHECK(m != dl::kLightNight || meanChroma <= 0.03f);
            }
            // a wall in the shade of a day keeps its colour (6.2: lightness 0.6 to 0.7 of the lit side): the light the sunlit
            // ground throws back (bounce) lights it as the sky does. The evening's low sun lights the ground little, and its three
            // tones (TestLook: the ground 15 L* over the shaded wall) hold its shade at 0.55 or more; the nights have no lit side
            // to keep to
            if (face == 0)
            {
                litL = mean.x;
            }
            else
            {
                std::printf("  walls %s: the shade %.2f of the lit side\n", names[m], Show(mean.x / litL));
                if (m == dl::kLightNoon || m == dl::kLightEvening)
                {
                    CHECK(mean.x >= (m == dl::kLightNoon ? 0.6f : 0.55f) * litL && mean.x <= 0.7f * litL);
                }
            }
        }
    }
}

// ---- 6d. the moonlit ground of the clear night (docs/DESIGN.md 6.11): a face that looks up sees the whole night sky over it,
// so the paving, the platforms and the pier in the moon keep the night's ultramarine (hue 250 to 275, chroma 0.06 to the 0.12
// of 6.11) while the walls, upright, keep the greyer shade light of TestHouseWalls. The paving of the quay (palette.py GROUND)
// and a grey stone; the other moments are printed (their ground keeps the hue of their walls' shade light).
// ---- 4c. the blue of the night (docs/DESIGN.md 6.11; shaders/lighting.hlsli NightBlue), with the numbers of config/default.ini
void TestNightBlue()
{
    dl::LightingSettings set;
    CHECK(ShippedSettings(set));
    for (int m = 0; m < dl::kLightingCount; ++m)
    {
        const dl::LightingSet look = ShippedSet(m);
        CHECK((look.nightBlue > 0.0f) == (m == dl::kLightClear)); // the night's own: none by day
        const float3 warm(0.2f, 0.15f, 0.1f);
        CHECK(m == dl::kLightClear || Near3(NightOf(set, look, warm), warm, 0.0f)); // none of it: the light as it is
    }
    const dl::LightingSet clear = ShippedSet(dl::kLightClear);
    const dl::StyleConstants s = dl::MakeStyle(set, clear, false);
    const float3 weights(0.2126f, 0.7152f, 0.0722f);
    CHECK(Near(dot(float3(s.night[0], s.night[1], s.night[2]), weights), 1.0f, 1.0e-2f)); // the blue has a luminance of 1
    CHECK(dl::MakeStyle(set, clear, true).night[3] == 0.0f);                              // the plain view has none
    // near a lamp the eye is used to its light and the stone keeps its own colour; from the end of the lamp's range on it is all blue
    CHECK(LampUsed(0.0f, 14.0f) == 1.0f && LampUsed(2.0f, 14.0f) == 1.0f && LampUsed(14.0f, 14.0f) == 0.0f);
    CHECK(LampUsed(8.0f, 14.0f) > LampUsed(11.0f, 14.0f) && LampUsed(11.0f, 14.0f) > 0.0f);
    const auto screen = [&](const float3& c)
    { return SoftShoulder(StyleGrade(NightOf(set, clear, c), StyleOf(set, clear), 0.0f, 0.0f), set.knee); };
    float last = 1.0f; // a brighter grey turns less
    for (int i = 0; i < 8; ++i)
    {
        const float v = 0.03f * std::pow(1.6f, static_cast<float>(i));
        const float3 blue = NightOf(set, clear, float3(v, v, v));
        CHECK(Near(dot(blue, weights), v, 0.02f * v)); // the brightness stays: only the hue and the chroma move
        CHECK(OkChroma(blue) / OkLab(blue).x <= last + 1.0e-4f);
        last = OkChroma(blue) / OkLab(blue).x;
    }
    // the bare stone of the quay under the moon, OKLab L 0.3 to 0.6: the ultramarine of 6.11
    for (const float v : {0.027f, 0.064f, 0.125f, 0.216f})
    {
        const float3 seen = screen(float3(v, v, v));
        std::printf("  night blue: a grey of %.3f is L %.2f chroma %.3f hue %.0f\n", Show(v), Show(OkLab(seen).x),
                    Show(OkChroma(seen)), Show(OkHue(seen)));
        CHECK(OkChroma(seen) >= (v < 0.05f ? 0.04f : 0.055f) && OkChroma(seen) <= 0.12f && OkHue(seen) >= 250.0f && OkHue(seen) <= 268.0f);
    }
    // brown wood has a colour of its own, under the night's blue sky too; stone, rock and an ochre wall have none (the linear colours the
    // town file gives them in A: mesh.py P and spec.py PLAIN after the fit of materials.py)
    CHECK(OwnColour(float3(Linear(0.47f), Linear(0.36f), Linear(0.28f))) > 0.8f);
    CHECK(OwnColour(float3(Linear(0.62f), Linear(0.52f), Linear(0.44f))) == 0.0f);
    CHECK(OwnColour(float3(Linear(0.61f), Linear(0.52f), Linear(0.41f))) == 0.0f && OwnColour(float3(0.0f, 0.0f, 0.0f)) == 0.0f);
    // the same stone under a lamp keeps the lamp's peach, bright or at the edge of the pool
    const float3 lamp(set.lampLight[0], set.lampLight[1], set.lampLight[2]);
    for (const float v : {0.1f, 0.3f, 0.8f})
    {
        const float3 pool = lamp * v;
        CHECK(Near3(NightOf(set, clear, pool), pool, 1.0e-6f));
    }
}

// ---- 6c2. a wall under a lamp keeps its hue (docs/DESIGN.md 6.11, 6.12): the pale mint of the palette under a strong lamp, in the hue the
// lamps' light has on a surface ([lighting] lamp_light, shaders/lighting.hlsli LampOnSurface). The amber of the glass itself (palette.py ACCENT)
// makes it lemon, and so does the whole peach: a green surface takes a paler one. Grey stone, warm and violet walls take the peach whole.
void TestLampOnWall()
{
    dl::LightingSettings set;
    CHECK(ShippedSettings(set));
    const StyleParams style = StyleOf(set, ShippedSet(dl::kLightClear));
    const float3 mint(Linear(0.67f), Linear(0.79f), Linear(0.71f));
    const float3 amber(Linear(0xFD / 255.0f), Linear(0xCE / 255.0f), Linear(0x7A / 255.0f));
    const float3 peach(set.lampLight[0], set.lampLight[1], set.lampLight[2]);
    const float3 light = LampOnSurface(amber * 1.5f, peach, mint);
    const float3 whole = LeanToHue(amber * 1.5f, peach, 1.0f);
    CHECK(Near3(LampOnSurface(amber * 1.5f, peach, float3(0.4f, 0.4f, 0.4f)), whole, 1.0e-5f));   // grey stone
    CHECK(Near3(LampOnSurface(amber * 1.5f, peach, float3(0.33f, 0.23f, 0.14f)), whole, 1.0e-5f)); // an ochre wall
    CHECK(Near3(LampOnSurface(amber * 1.5f, peach, float3(0.45f, 0.39f, 0.60f)), whole, 1.0e-5f)); // a violet wall
    const float3 grey(0.2126f, 0.7152f, 0.0722f);
    CHECK(Near(dot(light, grey), dot(amber * 1.5f, grey), 1.0e-4f)); // the hue alone moves
    const auto seen = [&](const float3& lamp) { return SoftShoulder(StyleGrade(mint * lamp, style, 0.0f, 0.0f), set.knee); };
    const float3 now = seen(light);
    const float3 bare = seen(amber * 1.5f);
    std::printf("  a mint wall under a lamp: L %.2f chroma %.3f hue %.0f; in the amber of the glass chroma %.3f hue %.0f\n", Show(OkLab(now).x),
                Show(OkChroma(now)), Show(OkHue(now)), Show(OkChroma(bare)), Show(OkHue(bare)));
    // it stays a green (the peach whole: hue 98, a lemon) and warmer than by day; the light itself is still a peach
    CHECK(OkChroma(now) < 0.8f * OkChroma(bare) && OkHue(now) > 108.0f && OkHue(now) < 150.0f);
    CHECK(OkHue(light) > 50.0f && OkHue(light) < 80.0f);
}

void TestMoonlitGround()
{
    dl::LightingSettings set;
    CHECK(ShippedSettings(set));
    const char* names[dl::kLightingCount] = {"noon", "evening", "storm night", "clear night"};
    const float3 paving(0xC2 / 255.0f, 0xA8 / 255.0f, 0x85 / 255.0f);
    const float3 stone(0.6f, 0.6f, 0.6f); // a grey stone: a platform, the pier's boards
    for (int m = 0; m < dl::kLightingCount; ++m)
    {
        const dl::LightingSet look = ShippedSet(m);
        for (int kind = 0; kind < 2; ++kind)
        {
            const float3 albedo = kind == 0 ? paving : stone;
            const float3 lit = Seen(set, look, albedo, float3(0.0f, 1.0f, 0.0f), 1.0f);
            const float3 shade = Seen(set, look, albedo, float3(0.0f, 1.0f, 0.0f), 0.15f);
            std::printf("  ground %s %s: lit L %.2f chroma %.3f hue %.0f, in a cast shadow L %.2f chroma %.3f hue %.0f\n",
                        names[m], kind == 0 ? "paving" : "grey stone", Show(OkLab(lit).x), Show(OkChroma(lit)),
                        Show(OkHue(lit)), Show(OkLab(shade).x), Show(OkChroma(shade)), Show(OkHue(shade)));
            if (m == dl::kLightClear)
            {
                const float least = kind == 0 ? 0.03f : 0.06f; // the warm paving keeps less of the blue than a grey
                CHECK(OkHue(lit) >= 250.0f && OkHue(lit) <= 275.0f && OkChroma(lit) >= least && OkChroma(lit) <= 0.12f);
                // in a cast shadow the moon's own warmth is gone and the sky's blue leans a little to cyan
                CHECK(OkHue(shade) >= 240.0f && OkHue(shade) <= 275.0f && OkChroma(shade) >= least &&
                      OkChroma(shade) <= 0.12f);
            }
        }
        // a pitched roof (the plain houses' 38 to 42 degrees, spec.py PLAIN; the harbour's from 30) keeps the light of the
        // walls: its own colour from above
        dl::LightingSet upright = look;
        upright.skyLightHueFlat = look.skyLightHue;
        const float3 roof(std::sin(0.524f), std::cos(0.524f), 0.0f);
        CHECK(Near3(SkyLightOn(look, roof), SkyLightOn(upright, roof), 1.0e-6f));
    }
}

// ---- 16. the joints between the slabs of the quay
// the number after `name` in the line of a file of the map tool that starts with `line`; NaN when it is not there
float NumberOfMap(const char* path, const std::string& line, const std::string& name)
{
    std::ifstream file(path);
    for (std::string text; std::getline(file, text);)
    {
        const std::size_t at = text.find(name);
        if (text.rfind(line, 0) == 0 && at != std::string::npos)
        {
            return std::strtof(text.c_str() + at + name.size(), nullptr);
        }
    }
    return std::numeric_limits<float>::quiet_NaN();
}

void TestQuayJoints()
{
    // the face the courses follow is the one the ground is made from
    const char* land = "tools/map/island/land.py";
    CHECK(NumberOfMap(land, "QUAY_FACE", "y=") == QUAY_FACE_Z && NumberOfMap(land, "QUAY_FACE", "bow=") == QUAY_FACE_BOW &&
          NumberOfMap(land, "QUAY_FACE", "at=") == QUAY_FACE_AT);
    CHECK(NumberOfMap("tools/map/island/spec.py", "QUAY_Z", " = ") == QUAY_HEIGHT);
    // on the level only: whole on the paving, gone on what rises from it
    CHECK(QuayLevel(QUAY_HEIGHT) == 1.0f && QuayLevel(QUAY_HEIGHT + QUAY_RISE) == 0.0f && QuayLevel(QUAY_HEIGHT - QUAY_RISE) == 0.0f);
    // a pixel much finer than a joint is wholly in it or wholly out of it, whichever side of 0 the course lies on
    const float fine = 0.001f;
    CHECK(Near(JointShare(0.5f * QUAY_JOINT, QUAY_SLAB_DEEP, fine), 1.0f, 1.0e-3f) && JointShare(0.5f * QUAY_SLAB_DEEP, QUAY_SLAB_DEEP, fine) == 0.0f &&
          Near(JointShare(-QUAY_SLAB_DEEP + 0.5f * QUAY_JOINT, QUAY_SLAB_DEEP, fine), 1.0f, 1.0e-3f));
    // the courses are staggered: the short joint of one course has stone behind it in the next
    CHECK(Near(QuayJoints(0.5f * QUAY_JOINT, 0.5f * QUAY_SLAB_DEEP, fine, fine), 1.0f, 1.0e-3f) &&
          QuayJoints(0.5f * QUAY_JOINT, 1.5f * QUAY_SLAB_DEEP, fine, fine) == 0.0f);
    // the mean over a field of ten courses by fifty slabs is the same at every footprint, and what is left of the
    // pattern at the footprint of the lighthouse's gallery (a pixel wider than a slab) is under a hundredth
    const float stone = (1.0f - QUAY_JOINT / QUAY_SLAB_DEEP) * (1.0f - QUAY_JOINT / QUAY_SLAB_LONG);
    for (const float pixel : {0.01f, 0.05f, 0.3f, 1.0f, 3.0f})
    {
        double sum = 0.0;
        float least = 1.0f;
        float most = 0.0f;
        const int n = 1009; // a prime: the places fall on every part of a slab alike
        for (int i = 0; i < n * n; ++i)
        {
            const float along = (static_cast<float>(i % n) + 0.5f) / n * 50.0f * QUAY_SLAB_LONG;
            const float across = (static_cast<float>(i / n) + 0.5f) / n * 10.0f * QUAY_SLAB_DEEP;
            const float share = QuayJoints(along, across, pixel, pixel);
            sum += share;
            least = std::min(least, share);
            most = std::max(most, share);
        }
        CHECK(Near(static_cast<float>(sum / (n * n)), 1.0f - stone, 0.002f));
        CHECK(least >= 0.0f && most <= 1.0f);
        CHECK(pixel < 3.0f || most - least < 0.03f);
    }
}

// ---- the far sea past the grid (shaders/seawaves.hlsli SeaFarDistance, SeaGridHolds; DESIGN 6.6)
void TestSeaFar()
{
    // the grid's square and its steps as scene/TownEffects.h places it
    CHECK(SEA_HALF == dl::town::kSeaHalf && SEA_SNAP == dl::town::kSeaSnap);
    // a ray from the lighthouse gallery (about 60 m over the sea) meets the sea's plane where its height runs out; a level or upward
    // ray, or an eye under the water, never meets it
    const float3 down = normalize(float3(0.0f, -0.1f, 1.0f));
    const float t = SeaFarDistance(60.0f, down);
    CHECK(Near(60.0f + down.y * t, 0.0f, 1.0e-3f) && t > 500.0f);
    CHECK(SeaFarDistance(60.0f, float3(0.0f, 0.0f, 1.0f)) == 0.0f && SeaFarDistance(60.0f, float3(0.0f, 0.2f, 1.0f)) == 0.0f);
    CHECK(SeaFarDistance(-0.5f, down) == 0.0f);
    // the grid holds what is near and inside its square; the far sea takes what lies past the far plane or the square's edge, each
    // with the margin, and the square moves in its steps with the eye
    const float2 eye(-4.0f, 10.6f);
    CHECK(SeaGridHolds(eye, float2(96.0f, 10.6f), 100.0f, dl::kFarPlane));
    CHECK(!SeaGridHolds(eye, float2(286.0f, 10.6f), 290.0f, dl::kFarPlane));
    CHECK(!SeaGridHolds(eye, float2(-4.0f, 360.0f), 200.0f, dl::kFarPlane));
    CHECK(SeaGridHolds(float2(9.9f, 0.0f), float2(-329.0f, 0.0f), 100.0f, dl::kFarPlane) &&
          !SeaGridHolds(float2(10.1f, 0.0f), float2(-329.0f, 0.0f), 100.0f, dl::kFarPlane));
    // the margin covers what the swell moves the grid by in every set, so no pixel falls between the grid and the far sea
    float most = 0.0f;
    for (int i = 0; i < dl::kLightingCount; ++i)
    {
        const dl::LightingSet set = ShippedSet(i);
        for (int k = 0; k < 64; ++k)
        {
            const float x = 37.0f * static_cast<float>(k);
            const float3 move = SeaMove(x, 0.61f * x, 0.37f * static_cast<float>(k), set.swell[0], set.swell[1],
                                        set.swell[2] * 0.017453293f, SEA_GRID_FIRST);
            most = std::max(most, length(move));
        }
    }
    std::printf("  far sea: the grid moves at most %.2f m, the margin is %.0f m\n", most, SEA_FAR_MARGIN);
    CHECK(most > 0.0f && most < SEA_FAR_MARGIN);
}

int main()
{
    TestSun();
    TestSurface();
    TestGrade();
    TestLastPass();
    TestBloom();
    TestResolve();
    TestSmaa();
    TestSettings();
    TestLook();
    TestLightingSets();
    TestHouseWalls();
    TestMoonlitGround();
    TestHighlight();
    TestRainMaths();
    TestRainWet();
    TestNightBlue();
    TestLampOnWall();
    TestRainWater();
    TestSplashes();
    TestRainSettings();
    TestSky();
    TestSkyMap();
    TestReflect();
    TestSeaGlow();
    TestSeaWaves();
    TestSeaFar();
    TestQuayJoints();
    TestSurge();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
