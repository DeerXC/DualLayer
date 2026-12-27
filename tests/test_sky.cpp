// test_sky.cpp - tests of the sky of the look (docs/DESIGN.md 6.3, 6.11; no window, no GPU): shaders/sky.hlsli run as C++ and src/render/SkyMap.h.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_sky.cpp src/core/Config.cpp -o test_sky
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only sky
// What is checked:
//   1. the heaps of the day whole inside their cells, smooth from pixel to
//      pixel, low in the sky, each lit on top and in shade below, the outline and the rim cut one pixel wide and the rim a few pixels
//      wide on the sun's side only; a sky with no cloud left as it was, no star under the horizon, the stars a few in a hundred
//      pixels and only a pixel or two wide, the falling star only in its short run, and the keys of [lighting] that feed it
//   2. the map of the sky that the sea mirrors
//   3. the sky light of the evening brighter on the sun's side
// Returns 1 when a check fails.

#include "check.h"
#include "render/LightingSet.h"
#include "render/SkyMap.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>

// the shader maths, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"
#include "../shaders/rain.hlsli"
#include "../shaders/sky.hlsli"

#include "hlsl_shim_end.h"

#include "style_fixture.h"

namespace
{

// ---- 1. the sky of the look (docs/DESIGN.md 6.3, 6.11), shaders/sky.hlsli as C++
/// The sky light is brighter on the sun's side (shaders/lighting.hlsli SkySide): walls in the shade part by it, the level ground does not change.
void TestSkySide()
{
    const dl::LightingSet look = ShippedSet(dl::kLightEvening);
    const float3 l(look.toLight[0], look.toLight[1], look.toLight[2]);
    const float3 even(0.3f, 0.3f, 0.3f);
    const auto on = [&](const float3& n, float side) { return SkySide(even, n, l, Triple3(look.horizon), Triple3(look.skyTop), side); };
    const float3 west(-1.0f, 0.0f, 0.0f), east(1.0f, 0.0f, 0.0f), up(0.0f, 1.0f, 0.0f);
    const auto grey = [](const float3& c) { return 0.2126f * c.x + 0.7152f * c.y + 0.0722f * c.z; };
    CHECK(look.skySide > 0.3f);
    CHECK(Near3(on(west, 0.0f), even, 1.0e-6f) && Near3(on(up, look.skySide), even, 1.0e-6f)); // no side, and a level face: as it was
    const float3 near = on(west, look.skySide), far = on(east, look.skySide);
    std::printf("  sky side: a wall toward the sun %.2f of the even light, one away %.2f\n", grey(near) / grey(even), grey(far) / grey(even));
    CHECK(grey(near) > 1.8f * grey(far) && grey(far) > 0.55f * grey(even)); // two planes at a glance, and the dark one is no hole
    CHECK(near.x / near.z > 1.1f * far.x / far.z);                          // the near one warmer
    for (const int set : {dl::kLightNoon, dl::kLightNight, dl::kLightClear})
    {
        CHECK(ShippedSet(set).skySide == 0.0f);
    }
}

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
        const float3 upward = normalize(cross(centre, across));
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
        const float3 side = normalize(cross(lowSun, float3(0.0f, 1.0f, 0.0f)));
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
                ++inLayer[closed.z > 0.0f ? 0 : closed.y > 0.0f ? 1 : closed.x > -0.5f * SKY_STORM_WIDE ? 2 : 3];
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
    // the layers in their order, the open sky the lightest and lighter near the moon; the outline is that of the rounded field, and the open sky comes out of the tone of the far heaps
    {
        const float3 r = ray(0.5f, 1.0f);
        const float3 outside(-1.0f, -1.0f, -1.0f);
        const auto tone = [&](const float3& closed, const float3& moon) { return SkyStormClouds(bare, r, moon, closed, none, none).x; };
        const float open = tone(outside, noMoon);
        const float far = tone(float3(0.5f, -1.0f, -1.0f), noMoon);
        const float middle = tone(float3(0.5f, 0.5f, -1.0f), noMoon);
        const float near = tone(float3(0.5f, 0.5f, 0.5f), noMoon);
        CHECK(near < middle && middle < far && far < open);
        const float edge = tone(float3(-0.5f * SKY_STORM_WIDE, -1.0f, -1.0f), noMoon);
        CHECK(edge > far && edge < open && Near(tone(float3(0.0f, -1.0f, -1.0f), noMoon), far, 1.0e-6f));
        CHECK(tone(outside, r) > open && tone(outside, r * -1.0f) == open);
    }
    // the keys of the sets of light (the stars, the clouds, the sea of each set), a value too large pulled in
    dl::Config c;
    c.ParseString("[light.night]\nstars = 0.4\nsky_clouds = 7\nsea = -1\n[light.evening]\nsky_clouds = 0.5\nsea = 1.5\n");
    const dl::LightingSet night = dl::ReadLightingSet(c, dl::kLightNight);
    const dl::LightingSet evening = dl::ReadLightingSet(c, dl::kLightEvening);
    CHECK(night.stars == 0.4f && evening.skyClouds == 0.5f && night.skyClouds == 1.0f); // 7 is pulled in to 1
    CHECK(evening.sea == 1.5f && night.sea == 0.0f);                                     // -1 is pulled in to 0
}

// ---- 2. the map of the sky that the sea mirrors (docs/DESIGN.md 6.6, shaders/sky.hlsli SkyMapUv, render/SkyMap.h)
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

} // namespace

int main()
{
    TestSkySide();
    TestSky();
    TestSkyMap();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
