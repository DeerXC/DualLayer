// test_rain.cpp - tests of the rain of the storm night (docs/DESIGN.md 6.11; no window, no GPU): shaders/rain.hlsli run as C++ and
// src/render/RainSettings.h. Reads data/town.dlt (python tools/dlmap.py build).
// What is checked:
//   1. the drops that live in the world: their number, place, fall and thickness on the screen, the light of the lamps, the shelter of the moon;
//      the dry circle; the light of a lamp on a drop within a few metres, far rain going into the fog, the rain thinned from the air;
//      the wet look, the sky under cloud, and the look of the storm night in the rain against the numbers of 6.10 (the ground, the shadow,
//      the deepest dark, the horizon)
//   2. the sea and the halos in the rain: no glint of the moon under cloud (the evening is as it was), the halos 30%
//      stronger in the wet
//   3. the splashes on the ground, the keys of [rain] and the registers of the drops pass
// Returns 1 when a check fails.

#include "check.h"
#include "render/LightingSet.h"
#include "render/LightingSettings.h"
#include "render/Planes.h"
#include "render/RainSettings.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>

// the shader maths, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"
#include "../shaders/rain.hlsli"

#include "hlsl_shim_end.h"

#include "style_fixture.h"

namespace
{

// ---- 1. the rain of the storm night (docs/DESIGN.md 6.11) shaders/rain.hlsli run as C++: the drops that live in the world (their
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

// ---- 2. the sea and the halos in the rain (docs/DESIGN.md 6.11) shaders/rain.hlsli as C++: the glint of the moon on the sea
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

// ---- 3. the splashes on the ground (6.11)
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
    // as a photo is entered: falling rain is left as it was, hanging rain is all of it, and between the two the number follows the pace
    dl::RainDropConstants hung = dl::MakeRainDrops(d, 1.0f, false, high);
    const dl::RainDropConstants falls = hung;
    dl::HangRain(hung, dl::RainHang{});
    CHECK(dl::RainDropInstances(hung) == dl::RainDropInstances(falls) && hung.more[2] == falls.more[2] && hung.hang[0] == 1.0f && hung.hang[1] == 0.0f);
    dl::RainHang halfway;
    halfway.pace = 0.5f;
    dl::HangRain(hung, halfway);
    CHECK(dl::RainDropInstances(hung) > dl::RainDropInstances(falls) && dl::RainDropInstances(hung) < static_cast<int>(dl::kRainNear + dl::kRainMiddle + dl::kRainFar));
    dl::RainHang still;
    still.pace = 0.0f;
    hung = falls;
    dl::HangRain(hung, still);
    CHECK(hung.counts[0] == dl::kRainNear && hung.counts[2] == dl::kRainFar && hung.more[2] == 1.0f);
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

int main()
{
    TestRainMaths();
    TestRainWet();
    TestRainWater();
    TestSplashes();
    TestRainSettings();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
