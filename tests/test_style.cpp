// test_style.cpp - tests of the style of the light (no window, no GPU): the functions of shaders/lighting.hlsli under
// "the style of the light" (through a stand-in for the vector types of HLSL: tests/hlsl_shim.h) and the numbers that
// feed them and the last passes (src/render/LightingSettings.h: MakeStyle, the keys of [lighting]; Grade.h, BloomSettings.h, SmaaSettings.h).
// The look they make with the light of each moment is in test_look.cpp, the rain, the sky and the sea in test_rain.cpp, test_sky.cpp and test_sea.cpp.
// What is checked:
//   1. the sun: the hard steps (three tones, the ends, only rising, flat inside a tone, the width of an edge), the occlusion in three tones, the
//      clouds (the range, the amount, the drift, the share of the sky they cover, the same value along a ray of light), the rim (none on a floor,
//      none seen squarely, more at the edge), the contact shadow under the feet
//   2. a surface: the plain sum when the style is 0; the sky light from the sky's zenith (SkyLightOf); the rim of the stone is a
//      third of the rim of the rest; the painted stone (identity at 0, a bounded change, damp darker and cooler); the
//      lean of the sky at the horizon to the hue of the far distance (LeanToHue, StyleSky), none overhead, none in the plain view
//   3. the grade: identity when neutral, the contrast keeps the middle grey, the corners, no negative colour, the
//      saturation
//   4. a very bright light (a lamp on a pale ground) is pulled toward the grey of its own brightness by
//      StyleGrade, so that it is not one flat orange whatever its brightness
//   5. the last pass (Grade.h), the bloom, the tone-mapped resolve of a pixel's samples (KarisWeight: a flat colour unchanged, a lamp over a dark
//      roof nearer the roof than the plain mean), the tables of SMAA, and the settings: the defaults, nonsense pulled in, the keys of the config,
//      MakeStyle (plain = zeros, the master, the shafts need the shadows, the evening and the night differ)
//   6. the dry stone (7.13): shaders/masonry.hlsli as C++: the same mean tone at every footprint, flat from far away, no upright joint
//      through three courses (TestMasonry)
//   7. the paint of the surfaces (6.2): shaders/paintwork.hlsli as C++: each kind keeps the mean of its colour at every footprint, goes out
//      with the distance, runs along the grain it is given, and its tiles lie in courses (TestPaintwork)
// Returns 1 when a check fails.

#include "check.h"
#include "render/BloomSettings.h"
#include "render/DepthOfField.h"
#include "render/Grade.h"
#include "render/LightingSettings.h"
#include "render/SmaaSettings.h"
#include "scene/SceneData.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <limits>
#include <sstream>
#include <string>
#include <vector>

// the shader maths, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"
#include "../shaders/paintwork.hlsli"
#include "../shaders/masonry.hlsli"
#include "../shaders/rockface.hlsli"
#include "../shaders/groundmarks.hlsli"

#include "hlsl_shim_end.h"

#include "style_fixture.h"

// the two tables of SMAA as the game uploads them (render/Smaa.cpp)
#include "../third_party/smaa/AreaTex.h"
#include "../third_party/smaa/SearchTex.h"

namespace
{

// ---- 1. the sun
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
        const float c = ContactShade(float3(0.0f, 0.0f, 0.02f * static_cast<float>(i)), 1.0f, none3, 0.35f, 0.6f, 0.7f, 0.0f, 0.6f);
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

// ---- 2. a surface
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
    // ... and takes its share of the bounce, which an upright face has from its tilt
    const dl::SkyLightColours lifted = dl::SkyLightOf(zenith, bounce, 0.5f, 0.0f, 1.0f, 0.5f);
    CHECK(Near(lifted.flat[1], greySky.flat[1] + 0.01f, 1.0e-6f) && lifted.up[1] == greySky.up[1] && lifted.down[1] == greySky.down[1]);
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
    // the sky (6.3): the lean of the far distance, strongest at the horizon, none overhead, none when the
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

// a style with every part on (the look of the evening at full strength)
StyleParams Full()
{
    return StyleOf(dl::LightingSettings{}, ShippedSet(dl::kLightEvening));
}

// ---- 3. the grade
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

// ---- 4. a very bright light (6.10)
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

// ---- 5. the last pass and the settings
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
    for (int state = 0; state < 2; ++state) // the evening, the storm night
    {
        const float(*m)[4] = &plain.moment[state * 2];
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

// The depth of field (render/DepthOfField.h): sharp up to the one in focus and a little behind, softer with the distance, off in play.
void TestDepthOfField()
{
    dl::Config c;
    c.ParseString("[focus]\nblur = 9\nclear = 0.5\n");
    const dl::DepthOfFieldSettings s = dl::ReadDepthOfField(c);
    CHECK(s.blur == 0.03f && s.clear == 0.5f && dl::ReadDepthOfField(dl::Config{}).blur == dl::DepthOfFieldSettings{}.blur);

    constexpr float kNear = 0.1f;
    constexpr float kFar = 500.0f;
    const float m22 = kFar / (kFar - kNear);
    const float m32 = -kNear * m22;
    const auto circle = [&](float share, float metres)
    {
        return dl::CircleAt(dl::MakeFocus(s, {2.5f, share}, m22, m32, 1920.0f, 1080.0f), m22 + m32 / metres);
    };
    CHECK(circle(1.0f, 0.5f) == 0.0f && circle(1.0f, 2.5f) == 0.0f && circle(1.0f, 2.99f) == 0.0f);
    CHECK(Near(circle(1.0f, 6.0f), 0.5f, 1.0e-3f) && circle(1.0f, 400.0f) > 0.98f && circle(1.0f, 12.0f) > circle(1.0f, 6.0f));
    CHECK(circle(0.0f, 400.0f) == 0.0f && Near(circle(0.5f, 6.0f), 0.25f, 1.0e-3f));

    CHECK(dl::CloseShare(1.0f) == 1.0f && dl::CloseShare(3.0f) == 1.0f && dl::CloseShare(4.2f) == 0.0f && dl::CloseShare(20.0f) == 0.0f);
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

// ---- the stones of a dry-stone wall (shaders/masonry.hlsli; DESIGN 7.13)
void TestMasonry()
{
    // the wall's tone has one mean at every footprint: near, where the joints are lines, and far, where the wall is flat
    for (const float pixel : {0.004f, 0.03f, 0.08f, 0.3f})
    {
        double sum = 0.0;
        bool held = true; // between the darkest joint and the lightest stone
        const int n = 300;
        for (int i = 0; i < n * n; ++i)
        {
            const float along = (static_cast<float>(i % n) + 0.5f) / n * 40.0f;
            const float up = (static_cast<float>(i / n) + 0.5f) / n * 12.0f;
            const float tone = MasonryAt(along, up, 0.0f, pixel).tone;
            held = held && tone >= (MASONRY_TONE_LOW - 0.5f * MASONRY_PATCH - MASONRY_EDGE_TONE) * MASONRY_JOINT_TONE - 1.0e-4f &&
                   tone <= MASONRY_TONE_HIGH + 0.5f * MASONRY_PATCH + MASONRY_EDGE_TONE + 1.0e-4f;
            sum += tone;
        }
        CHECK(held && Near(static_cast<float>(sum / (n * n)), MASONRY_TONE_MEAN, 0.02f));
    }
    CHECK(MasonryAt(1.0f, 2.0f, 0.0f, 1.0f).tone == MASONRY_TONE_MEAN);
    // no stone is a splinter: each is at least 0.12 m high and 0.18 m long; and the wall has stones of both sizes
    float lowest = 9.0f;
    float shortest = 9.0f;
    float tallest = 0.0f;
    for (int i = 0; i < 40000; ++i)
    {
        const Stone s = MasonryStone(0.13f * static_cast<float>(i % 200), 0.07f * static_cast<float>(i / 200));
        lowest = std::min(lowest, s.bed + s.top);
        shortest = std::min(shortest, s.left + s.right);
        tallest = std::max(tallest, s.bed + s.top);
    }
    CHECK(lowest > 0.12f && shortest > 0.18f && tallest > 0.45f);
    // no joint runs up through three rows
    int through = 0;
    int joints = 0;
    for (int i = 0; i < 8000; ++i)
    {
        const float x = 0.005f * static_cast<float>(i);
        const auto joint = [x](float y)
        {
            const Stone s = MasonryStone(x, y);
            return std::min(s.left, s.right) < 0.5f * MASONRY_JOINT;
        };
        if (joint(2.5f * MASONRY_ROW))
        {
            ++joints;
            through += joint(3.5f * MASONRY_ROW) && joint(4.5f * MASONRY_ROW) ? 1 : 0;
        }
    }
    CHECK(joints > 100 && through * 20 < joints);
}

// ---- the marks of the bare earth (shaders/groundmarks.hlsli; DESIGN 7.13)
void TestGroundMarks()
{
    for (const float pixel : {0.004f, 0.02f, 0.05f, 0.3f})
    {
        double sum = 0.0;
        int stones = 0;
        const int n = 600;
        for (int i = 0; i < n * n; ++i)
        {
            const GroundMark mark = EarthMarks(0.0313f * static_cast<float>(i % n) - 9.0f, 0.0291f * static_cast<float>(i / n) - 9.0f, 1.0f, pixel);
            sum += mark.tone;
            stones += mark.grey > 0.0f ? 1 : 0;
        }
        const float mean = static_cast<float>(sum / (n * n));
        CHECK(Near(mean, 1.0f, 0.02f));                                  // a way keeps its colour, near and far
        CHECK(pixel < 0.03f ? stones > 0 && stones * 12 < n * n : pixel < 0.1f || stones == 0); // stones lie here and there, and none is drawn under a pixel
    }
    // the rim beside the grass is darker, and only there
    CHECK(EarthMarks(1.0f, 2.0f, 0.0f, 0.3f).tone < EarthMarks(1.0f, 2.0f, 0.5f, 0.3f).tone - 0.1f);
}

// ---- the face of the natural rock (shaders/rockface.hlsli; DESIGN 7.13)
void TestRockface()
{
    // on a wall, on a slope and on a level top the rock keeps the mean of its colour, whatever a pixel covers
    for (const float ny : {0.09f, 0.6f, 1.0f})
    {
        for (const float pixel : {0.004f, 0.02f, 0.06f, 0.4f})
        {
            double sum = 0.0;
            float least = 2.0f;
            float most = 0.0f;
            const int n = 400;
            for (int i = 0; i < n * n; ++i)
            {
                const float a = 0.117f * static_cast<float>(i % n);
                const float b = 0.083f * static_cast<float>(i / n);
                const float tone = (ny < 0.8f ? RockfaceAt(a, b, 7.0f, ny, 1.0f, 0.0f, pixel, 1.0f) : RockfaceAt(a, 0.05f * a + 0.03f * b, b, ny, 1.0f, 0.0f, pixel, 1.0f)).tone;
                sum += tone;
                least = std::min(least, tone);
                most = std::max(most, tone);
            }
            const float mean = static_cast<float>(sum / (n * n));
            if (!Near(mean, 1.0f, 0.02f))
            {
                std::printf("  rock: mean %.3f at ny %.2f, pixel %.3f (%.2f .. %.2f)\n", mean, ny, pixel, least, most);
            }
            CHECK(Near(mean, 1.0f, 0.02f) && least > 0.35f && most < 1.35f);
        }
    }
    // on the side turned from the light the steps from tone to tone are wider and the whole lighter; a face in the light or grazed by it is as painted
    Paint dark = RockfaceAt(0.0f, 0.0f, 7.0f, 0.0f, 1.0f, 0.0f, 0.004f, 1.0f);
    Paint pale = dark;
    dark.tone = 0.8f;
    pale.tone = 1.2f;
    CHECK(RockShade(dark, 0.0f).tone == 0.8f && RockShade(pale, 1.0f).tone == 1.2f && RockShade(pale, 0.0f).warm == pale.warm);
    Paint plain = dark;
    plain.tone = 1.0f;
    CHECK(RockShade(plain, -1.0f).tone > 1.2f && RockShade(pale, -1.0f).tone / RockShade(dark, -1.0f).tone > 2.0f && RockShade(dark, -1.0f).warm > dark.warm);
    // a crack is as dark as it is wide where a pixel is wider than it
    CHECK(RockCrack(0.0f, 0.02f, 0.004f) == 1.0f && Near(RockCrack(0.0f, 0.02f, 0.04f), 0.5f, 1e-5f) && RockCrack(0.05f, 0.02f, 0.004f) == 0.0f);
}

// ---- the paint of the surfaces (shaders/paintwork.hlsli; DESIGN 6.2)
void TestPaintwork()
{
    using dl::scene::Paint;
    CHECK(PAINT_CODES == dl::scene::kPaintCodes && PAINT_ROOF == static_cast<int>(Paint::Roof) && PAINT_PLASTER == static_cast<int>(Paint::Plaster) &&
          PAINT_ROCK == static_cast<int>(Paint::Rock) && PAINT_SCULPTED == static_cast<int>(Paint::Sculpted) &&
          PAINT_LIMEWASH == static_cast<int>(Paint::Limewash) && PAINT_FLOOR == static_cast<int>(Paint::Floor) &&
          PAINT_BOARDS == static_cast<int>(Paint::Boards) && PAINT_BRASS == static_cast<int>(Paint::Brass));
    for (int kind = 0; kind <= static_cast<int>(Paint::Varnish); ++kind)
    {
        CHECK(PaintKindOf(dl::scene::PaintCode(static_cast<Paint>(kind))) == kind && !PaintIndoors(dl::scene::PaintCode(static_cast<Paint>(kind))));
        CHECK(PaintKindOf(dl::scene::PaintCode(static_cast<Paint>(kind), true)) == kind && PaintIndoors(dl::scene::PaintCode(static_cast<Paint>(kind), true)));
    }
    for (const float other : {dl::scene::kMatGround, dl::scene::GlassCode(0.0f), dl::scene::kMatGlass, dl::scene::kMatLamp, dl::scene::kMatMasonry})
    {
        CHECK(PaintKindOf(other) == 0);
    }
    CHECK(sizeof(PAINT_KINDS) / sizeof(PAINT_KINDS[0]) == static_cast<std::size_t>(Paint::Varnish) + 1u);
    // what has no smooth surface mirrors nothing; brass mirrors the most, and no dry thing as much as water
    const auto gloss = [](Paint kind) { return PAINT_KINDS[static_cast<int>(kind)].gloss; };
    for (const Paint rough : {Paint::None, Paint::Plaster, Paint::Stone, Paint::Rock, Paint::Sculpted, Paint::Limewash, Paint::Colour})
    {
        CHECK(gloss(rough) == 0.0f);
    }
    CHECK(gloss(Paint::Wood) < gloss(Paint::Roof) && gloss(Paint::Roof) < gloss(Paint::Varnish) && gloss(Paint::Floor) < gloss(Paint::Boards) &&
          gloss(Paint::Boards) < gloss(Paint::Brass) && gloss(Paint::Brass) < 1.0f);
    const float slope = 0.766f; // a roof of 40 degrees; its eave runs along x
    for (int kind = static_cast<int>(Paint::Plaster); kind <= static_cast<int>(Paint::Iron); ++kind)
    {
        const bool roof = kind == PAINT_ROOF;
        const float wide = std::max(1.0f, 4.0f * PAINT_KINDS[kind].broad); // the larger its patches are, the more wall it takes for their mean
        for (const float pixel : {0.004f, 0.02f, 0.05f})
        {
            double sum = 0.0;
            float least = 2.0f;
            float most = 0.0f;
            const int n = 300;
            for (int i = 0; i < n * n; ++i)
            {
                const float x = 0.0531f * wide * static_cast<float>(i % n);
                const float y = 0.0473f * wide * static_cast<float>(i / n);
                const float tone = PaintworkAt(kind, x, y, -25.3f, roof ? slope : 0.0f, roof ? 1.0f : 0.68f, roof ? 0.0f : 0.68f, float2(0.0f, 0.0f), pixel).tone;
                sum += tone;
                least = std::min(least, tone);
                most = std::max(most, tone);
            }
            CHECK(Near(static_cast<float>(sum / (n * n)), 1.0f, 0.015f)); // the surface stays its own colour
            CHECK(least > 0.3f && most < 1.3f && (pixel > 0.01f || most - least > 0.1f));
            // marks smaller than two pixels are gone: what is left of the spread is the marks that are larger
            const PaintKind& k = PAINT_KINDS[kind];
            const float left = (k.broad > 2.0f * pixel ? 2.0f * k.broadTone : 0.0f) + (k.fine > 2.0f * pixel ? 2.0f * k.fineTone : 0.0f);
            CHECK(most - least <= left + 1.0e-6f);
        }
        const auto far = PaintworkAt(kind, 1.0f, 2.0f, 3.0f, roof ? slope : 0.0f, 1.0f, 0.0f, float2(1.0f, 0.0f), PAINT_FAR);
        CHECK(far.tone == 1.0f && far.warm == 0.0f);
    }
    // the grain of a board: along it the tone changes far less than across it, whether the board stands or lies
    const auto change = [](bool lies, bool along)
    {
        double sum = 0.0;
        for (int i = 0; i < 4000; ++i)
        {
            const float x = 0.037f * static_cast<float>(i % 80);
            const float y = 0.041f * static_cast<float>(i / 80);
            const float dx = lies == along ? 0.01f : 0.0f;
            const float gx = lies ? 1.0f : 0.0f;
            const int wood = static_cast<int>(Paint::Wood);
            sum += std::fabs(PaintworkAt(wood, x + dx, y + 0.01f - dx, 5.0f, 0.0f, gx, 0.0f, float2(0.0f, 0.0f), 0.002f).tone - PaintworkAt(wood, x, y, 5.0f, 0.0f, gx, 0.0f, float2(0.0f, 0.0f), 0.002f).tone);
        }
        return sum;
    };
    CHECK(change(true, true) * 4.0 < change(true, false) && change(false, true) * 4.0 < change(false, false));
    // plaster: most of a wall keeps its own colour, and what is not flat is the edge of a patch
    int own = 0;
    int between = 0;
    for (int i = 0; i < 40000; ++i)
    {
        const float x = 0.11f * static_cast<float>(i % 200);
        const float y = 0.13f * static_cast<float>(i / 200);
        const float off = std::fabs(PaintworkAt(PAINT_PLASTER, x, y, 5.0f, 0.0f, 0.68f, 0.68f, float2(0.0f, 0.0f), 0.004f).tone - 1.0f);
        own += off < 0.001f ? 1 : 0;
        between += off >= 0.001f && off < PAINT_KINDS[PAINT_PLASTER].broadTone - 0.001f ? 1 : 0;
    }
    CHECK(own > 20000 && own < 34000 && between < 6000);
    // its weather: a shade under a ledge alone, a band at a foot alone, nothing on an open wall or in an even shade
    const float2 ledge = PaintSide(0.6f, 0.9f);
    const float2 foot = PaintSide(0.9f, 0.6f);
    const float2 even = PaintSide(0.7f, 0.71f);
    CHECK(ledge.x == 1.0f && ledge.y == 0.0f && foot.x == 0.0f && foot.y == 1.0f && even.x == 0.0f && even.y == 0.0f);
    int shaded = 0;
    int band = 0;
    bool clean = true;
    for (int i = 0; i < 10000; ++i)
    {
        const float x = 0.053f * static_cast<float>(i % 100);
        const float y = 0.047f * static_cast<float>(i / 100);
        const float2 none = PaintWeather(x, y, 5.0f, even, 0.004f);
        const float2 low = PaintWeather(x, y, 5.0f, foot, 0.004f);
        const float2 high = PaintWeather(x, y, 5.0f, ledge, 0.004f);
        clean = clean && none.x < 0.01f && none.y < 0.01f && low.x < 0.01f && high.y < 0.01f;
        shaded += high.x > 0.5f ? 1 : 0;
        band += low.y > 0.9f ? 1 : 0;
    }
    CHECK(clean && shaded > 9000 && band > 9000);
    int part = 0; // half way out of the band its edge is ragged: here inside it, there outside
    for (int i = 0; i < 1000; ++i)
    {
        part += PaintWeather(0.053f * static_cast<float>(i), 1.0f, 5.0f, float2(0.0f, 0.5f), 0.004f).y > 0.5f ? 1 : 0;
    }
    CHECK(part > 200 && part < 800);
    // the tiles: the same tone one place along in a tile, and the lip of the course above dark at every PAINT_TILE_HIGH up the slope
    const float rise = PAINT_TILE_HIGH * std::sqrt(1.0f - slope * slope);
    for (int row = 0; row < 20; ++row)
    {
        const float course = rise * static_cast<float>(row);
        CHECK(PaintTiles(3.1f, course + 0.99f * rise, slope) < PaintTiles(3.1f, course + 0.5f * rise, slope) - 0.2f);
    }
}

} // namespace

int main()
{
    TestSun();
    TestSurface();
    TestGrade();
    TestHighlight();
    TestLastPass();
    TestBloom();
    TestDepthOfField();
    TestResolve();
    TestSmaa();
    TestSettings();
    TestMasonry();
    TestPaintwork();
    TestRockface();
    TestGroundMarks();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
