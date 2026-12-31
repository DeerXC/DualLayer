// test_sea.cpp - tests of the sea (docs/DESIGN.md 6.6; no window, no GPU): shaders/reflect.hlsli, seaglow.hlsli, seawaves.hlsli, surge.hlsli and
// joints.hlsli run as C++, and src/render/SeaEnergy.h. Reads tools/map/island for the place of the church square.
// What is checked:
//   1. the reflections in the water: the near and far planes those of Planes.h,
//      the depth the inverse of the perspective, a walk that reaches past the fog with fine first steps, a thickness
//      that a step cannot jump over, and no reflection at the edge of the screen; the light on the water: the Beckmann lobe
//      weighing 1, the masking, Fresnel at grazing and steep views (less than whole over a rough sea), the two painted steps, a low
//      sun's path long toward the quay and 1.5 sun widths across, a pool from the lighthouse, and the keys of the sets that feed it
//   2. the glowing sea: the keys sea_glow (the clear night only),
//      sea_glow_colour (the hue of #A7F8FE) and sea_glow_fade; the energy falling by e over the fade whatever the frame rate, the
//      window in whole texels; the stamps' brightness log-normal, the coast flashing as crests break and dark between, the line of
//      breaking moving along the coast, the open sea mostly dark with few faint flashes, the feet in the water; the ramp deep blue,
//      cyan, the white-cyan core only at a high energy, no light without energy, the grain's mean 1, the flash on a post fading by
//      the same fade, the light thrown on a wall
//   3. the waves: the swell of each set (gentle, the storm night the roughest),
//      the grid's cells in sync, the normal that of the moved surface, the crests arcs along a front and narrow across it, few
//      on the open sea and none far away, the waves of the coast running in; the roughness (the drawn and the left-out slope variance
//      the same sum at every footprint), the ripples round the wind (its gain, the slopes across it a small share, a lamp seen along
//      it narrower) and calmer by the coast, the body (light seen steeply, the bed through shallow water, no seam over the level bed) and
//      the sea's colours of each set (6.6 by day, 6.11's ranges at night)
//   4. the far sea past the grid
//   5. the joints of a paving that the shader draws (7.13): a line of the joint's width near the eye, the same
//      mean tone at every footprint, flat from far away
//   6. the paving of the church square (7.13): shaders/squarepaving.hlsli: its place that of the map tool, rings of slabs with a joint
//      between them, the band darker than the rings, the way to the door lighter between darker kerbs, flat from far away, plain outside
//   7. the storm surge of the opening, and the boats that ride it
// Returns 1 when a check fails.

#include "check.h"
#include "render/LightingSet.h"
#include "render/MeshData.h"
#include "render/Planes.h"
#include "render/SeaEnergy.h"
#include "scene/BeatPlaces.h"
#include "scene/Swell.h"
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
#include "../shaders/joints.hlsli"
#include "../shaders/squarepaving.hlsli"

#include "hlsl_shim_end.h"

#include "style_fixture.h"

namespace
{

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

// ---- 1. the reflections in the water (6.6)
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
        CHECK(std::abs(SsrLinearDepth(d, n) - z) < z * 1.0e-3f);
        const float cut = 2.0f; // the near plane before a wall that is cut away
        CHECK(z < cut || std::abs(SsrLinearDepth(f / (f - cut) - f * cut / ((f - cut) * z), cut) - z) < z * 1.0e-3f);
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
    // the froth of the storm night: none where there is no foam, never more than FROTH_WHOLE, and even whole foam is open in places and thin foam
    // mostly gone, so no plate is left
    float whole = 0.0f;
    float thin = 0.0f;
    float most = 0.0f;
    float least = 1.0f;
    for (int i = 0; i < 4096; ++i)
    {
        const float x = 0.07f * static_cast<float>(i % 64);
        const float z = 0.07f * static_cast<float>(i / 64);
        const float at = ShoreFroth(1.0f, x, z, 3.0f);
        whole += at / 4096.0f;
        thin += ShoreFroth(0.3f, x, z, 3.0f) / 4096.0f;
        most = std::max(most, at);
        least = std::min(least, at);
    }
    CHECK(ShoreFroth(0.0f, 1.0f, 2.0f, 3.0f) == 0.0f && most <= FROTH_WHOLE && most > 0.7f && least < 0.3f);
    CHECK(whole > 0.4f && thin < 0.35f * whole);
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
        luck.push_back(SeaLuck(static_cast<float>(i) * 1.37f, static_cast<float>(i) * 0.61f, static_cast<float>(i % 97)));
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
    std::vector<float> breakers(energy.size(), 0.0f); // the breakers alone, without the line at the foot of the coast
    int litNear = 0;
    int samples = 0;
    float farthest[40] = {};
    bool farDark = true;
    int litAll = 0;
    int coreAll = 0;
    int whiteAll = 0;
    for (int f = 0; f < 60 * 30; ++f)
    {
        const float t = 100.0f + static_cast<float>(f) * dt;
        for (int i = 0; i < points; ++i)
        {
            for (int j = 0; j < 40; ++j)
            {
                const float x = static_cast<float>(i) * 4.5f; // 180 m: several patches of the plankton
                const float metres = static_cast<float>(j) * 0.25f;
                float& e = energy[static_cast<std::size_t>(i * 40 + j)];
                e = e * keep + SeaStamps(x, metres, metres, t) * dt;
                float& b = breakers[static_cast<std::size_t>(i * 40 + j)];
                b = b * keep + SeaBreakers(x, metres, metres, t) * SeaPatch(x, metres) * dt;
                if (f >= 60 * 3 && b > dark)
                {
                    ++litAll;
                    coreAll += b > SEA_GLOW_CORE ? 1 : 0;
                    whiteAll += b > SEA_GLOW_WHITE ? 1 : 0;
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
    std::printf("  sea glow: of the breakers' lit water %.1f%% turns toward the core, %.1f%% is white\n", 100.0f * coreShare, 100.0f * whiteShare);
    // a clear white-cyan core in the strongest breakers and the wash, but no whole area white
    CHECK(coreShare > 0.15f && coreShare < 0.35f && whiteShare > 0.04f && whiteShare < 0.15f);
    // the line at the foot of the coast (SeaLap, 6.6): it swells to the core and thins to almost nothing, and ends within a metre of the wall
    float lapLeast = 1.0e9f;
    float lapMost = 0.0f;
    bool lapEnds = true;
    for (int k = 0; k < 20000; ++k)
    {
        const float x = 0.37f * static_cast<float>(k % 500);
        const float t = 40.0f + 0.017f * static_cast<float>(k);
        const float held = SeaLap(x, 0.0f, 0.0f, t) * fade; // the energy a steady stamp comes to
        lapLeast = std::min(lapLeast, held);
        lapMost = std::max(lapMost, held);
        lapEnds = lapEnds && SeaLap(x, SEA_LAP_FAR, SEA_LAP_FAR, t) == 0.0f;
    }
    std::printf("  sea glow: the line at the foot of the coast %.2f .. %.2f\n", lapLeast, lapMost);
    CHECK(lapEnds && SEA_LAP_FAR < 1.0f && lapLeast > 0.0f && lapMost > SEA_GLOW_WHITE && lapMost > 10.0f * lapLeast);
    // the strokes of the glow for a low eye: the light of the gaps is gathered in them and none is made (a tenth of the water is in
    // patches: TestSea); a high eye and the line at the coast have none
    CHECK(0.1f * SeaStrokeShare(1.0f, 5.0f, 0.0f) + 0.9f * SeaStrokeShare(0.0f, 5.0f, 0.0f) < 1.0f && SeaStrokeShare(1.0f, 5.0f, 0.0f) > 2.0f);
    CHECK(SeaStrokeShare(0.0f, 0.2f, 0.0f) == 1.0f && SeaStrokeShare(0.0f, 5.0f, 1.0f) == 1.0f && SeaStrokeShare(1.0f, 5.0f, 1.0f) == 1.0f);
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
    CHECK(outLow > 0.5f * out[0] && outLow < 0.85f * out[0]); // a low eye sees about two thirds of it: with half, few dashes lay round the pier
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
    // Nagi: nothing out of the water, a little standing in it, more walking, a burst where the feet go in
    CHECK(dl::SeaStirEnergy(0.2f, 0.0f, 1.0f, dt, false) == 0.0f && dl::SeaStirEnergy(-3.0f, 0.0f, 1.0f, dt, true) == 0.0f);
    CHECK(dl::SeaStirEnergy(-0.2f, 0.0f, 0.0f, dt, true) > 0.0f &&
          dl::SeaStirEnergy(-0.2f, 0.0f, 2.0f, dt, true) > dl::SeaStirEnergy(-0.2f, 0.0f, 0.0f, dt, true));
    CHECK(Near(dl::SeaStirEnergy(-0.2f, 0.0f, 0.0f, dt, false) - dl::SeaStirEnergy(-0.2f, 0.0f, 0.0f, dt, true), dl::kSeaStirPlunge,
               1.0e-5f));
    CHECK(SeaStir(0.0f, 0.0f, 2.0f) == 2.0f && SeaStir(SEA_STIR_RADIUS * 3.0f, 0.0f, 2.0f) < 0.01f);
}

// ---- 2. the glowing sea (docs/DESIGN.md 6.6, shaders/seaglow.hlsli)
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
    CHECK(SeaSpill(1.0f, 0.0f, 0.0f) >= 0.75f && SeaSpill(1.0f, 0.5f, 0.0f) < 0.1f * SeaSpill(1.0f, 0.0f, 0.0f));
}

// ---- 3. the waves of the sea (docs/DESIGN.md 6.6, shaders/seawaves.hlsli)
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
        const float x = 3.7f * static_cast<float>(i);
        const float z = -2.3f * static_cast<float>(i);
        const float t = 0.4f * static_cast<float>(i);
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
    // the patches of the glow (seaglow.hlsli SeaDashes): a part of the water, as many far as near, between two sizes of cells and at
    // every bearing; longer across the view than along it, so that one near the eye is no round blob; and in groups with dark water
    // between: many pieces of 4 m hold almost none
    for (const float metres : {0.05f, 0.18f, 0.8f}) // along the view a pixel
    {
        const float size = std::max(1.0f, metres * SEA_DASH_PIXELS / SEA_DASH_CELL);
        const float stride = 0.1f * SEA_DASH_CELL * size;
        for (const float bearing : {0.0f, 15.0f, 45.0f, 90.0f, 200.0f})
        {
            const float sine = std::sin(bearing * 0.0174533f);
            const float cosine = std::cos(bearing * 0.0174533f);
            const float4 foot(sine, cosine, metres, metres);
            const auto lit = [&](float across, float along)
            {
                return SeaDashes(40.0f + across * cosine + along * sine, 60.0f - across * sine + along * cosine, 1.0f, foot) > 0.5f;
            };
            int in = 0;
            int acrossCuts = 0;
            int alongCuts = 0;
            const int n = 700;
            for (int i = 0; i < n; ++i)
            {
                for (int j = 0; j < n; ++j)
                {
                    // 49 pieces of 100 by 100 places, spread over far more water than one group takes
                    const float a = stride * static_cast<float>(i) + 13.0f * static_cast<float>(i / 100);
                    const float b = stride * static_cast<float>(j) + 13.0f * static_cast<float>(j / 100);
                    const bool here = lit(a, b);
                    in += here ? 1 : 0;
                    acrossCuts += here != lit(a + stride, b) ? 1 : 0;
                    alongCuts += here != lit(a, b + stride) ? 1 : 0;
                }
            }
            int dark = 0;
            for (int k = 0; k < 400; ++k)
            {
                int held = 0;
                for (int i = 0; i < 400; ++i)
                {
                    held += lit(4.0f * static_cast<float>(k % 20) + 0.2f * static_cast<float>(i % 20),
                                4.0f * static_cast<float>(k / 20) + 0.2f * static_cast<float>(i / 20))
                                ? 1
                                : 0;
                }
                dark += held < 16 ? 1 : 0; // under 4 of 100
            }
            const float share = static_cast<float>(in) / static_cast<float>(n * n);
            const float longer = static_cast<float>(alongCuts) / static_cast<float>(acrossCuts);
            std::printf("  sea dashes: %.2f m a pixel, bearing %.0f: %.2f of the water, %.1f times as long across the view, %d of 400 pieces dark\n",
                        Show(metres), Show(bearing), Show(share), Show(longer), dark);
            CHECK(share > 0.03f && share < 0.16f);
            CHECK(longer > 1.6f);
            CHECK(metres > 0.1f || dark > 40);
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
        const float along = 0.05f * static_cast<float>(i); // metres along the front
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
        across += SeaCrestBand(6.2831853f * static_cast<float>(i) / 1400.0f) > 0.5f ? 14.0f / 1400.0f : 0.0f;
    }
    std::printf("  sea waves: %d arcs along 200 m of a front, %.0f%% of it lit, the longest %.1f m; the band %.2f m across a 14 m wave\n", arcs,
                100.0f * static_cast<float>(lit) / static_cast<float>(samples), longest, across);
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
                crests += SeaCrests(static_cast<float>(i) * 0.25f, static_cast<float>(j) * 0.25f, 30.0f, 1.7f * static_cast<float>(t), 0.06f, 14.0f, 0.35f, 0.01f) > 0.5f ? 1 : 0;
                far += SeaCrests(static_cast<float>(i) * 0.25f, static_cast<float>(j) * 0.25f, 30.0f, 1.7f * static_cast<float>(t), 0.06f, 14.0f, 0.35f, 2.0f) > 0.0f ? 1 : 0;
            }
        }
    }
    const float share = static_cast<float>(crests) / (3.0f * 160.0f * 160.0f);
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
                const float x = static_cast<float>(i);
                const float z = static_cast<float>(j);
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
        const float patches = static_cast<float>(on) / (400.0f * 400.0f);
        const float rows = (onBand / static_cast<float>(nBand)) / std::max(offBand / static_cast<float>(nOff), 1.0e-6f);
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
                    return SeaOpenCrests(float2(static_cast<float>(i), static_cast<float>(j)) + toward * way, 0.0f, 1.0f, t, toward, 1.0f);
                };
                const float now = at(2.0f);
                jump = std::max(jump, std::abs(at(2.02f) - now));
                were += now > 0.2f ? 1 : 0;
                stayed += now > 0.2f && at(2.0f + 0.5f * SEA_OPEN_LIFE) > 0.2f ? 1 : 0;
            }
        }
        std::printf("  of the broken places %.2f are still broken half a life later, the most a place changes in 0.02 s is %.3f\n",
                    static_cast<double>(stayed) / were, static_cast<double>(jump));
        CHECK(2 * stayed < were && jump < 0.1f);
        // the broken places run down the wind: a second later the pattern fits best a few metres on, between the way of the crests and that of the squall over them
        int best = 0;
        float most = 0.0f;
        for (int ahead = 0; ahead <= 14; ++ahead)
        {
            float fit = 0.0f;
            for (int i = 0; i < 300; i += 2)
            {
                for (int j = 0; j < 300; j += 2)
                {
                    const float2 place(static_cast<float>(i), static_cast<float>(j));
                    fit += SeaOpenCrests(place, 0.0f, 1.0f, 2.0f, toward, 1.0f) * SeaOpenCrests(place + toward * static_cast<float>(ahead), 0.0f, 1.0f, 3.0f, toward, 1.0f);
                }
            }
            if (fit > most)
            {
                most = fit;
                best = ahead;
            }
        }
        std::printf("  the broken places run %d m in a second\n", best);
        CHECK(static_cast<float>(best) >= SEA_OPEN_DRIFT - 1.0f && static_cast<float>(best) <= SEA_OPEN_SQUALL);
        // the spray of the squalls is a veil: paler than nothing somewhere, never as pale as a crest, gone far out
        float veil = 0.0f;
        for (int i = 0; i < 400; i += 3)
        {
            veil = std::max(veil, SeaOpenSpray(float2(static_cast<float>(i), 90.0f), 0.0f, 0.1f, 2.0f, toward, 1.0f));
        }
        CHECK(veil > 0.02f && veil <= SEA_SPRAY && SeaOpenSpray(float2(3.0f, 4.0f), SEA_SPRAY_FAR, 0.1f, 0.0f, toward, 1.0f) == 0.0f);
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
    // every set; the evening a dusk blue (hue 245 to 285), apart from the warm ground and the violet of the shaded walls; the nights in the ranges of 6.11 (the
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
            CHECK(OkHue(shallow) > 245.0f && OkHue(shallow) < 285.0f && OkHue(deep) > 245.0f && OkHue(deep) < 285.0f);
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

// ---- 4. the far sea past the grid (shaders/seawaves.hlsli SeaFarDistance, SeaGridHolds; docs/DESIGN.md 6.6)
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

// ---- 5. the joints of a drawn paving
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

void TestJoints()
{
    // a pixel much finer than a joint is wholly in it or wholly out of it, on either side of 0
    const float fine = 0.001f;
    const float slab = 1.13f; // UNITS: metres: any period much longer than a joint
    CHECK(Near(JointShare(0.5f * PAVING_JOINT, slab, fine), 1.0f, 1.0e-3f) && JointShare(0.5f * slab, slab, fine) == 0.0f &&
          Near(JointShare(-slab + 0.5f * PAVING_JOINT, slab, fine), 1.0f, 1.0e-3f));
    // the mean over fifty slabs is the same at every footprint, and at three slabs' width little of the pattern is left
    for (const float pixel : {0.01f, 0.05f, 0.3f, 1.0f, 3.4f})
    {
        double sum = 0.0;
        float least = 1.0f;
        float most = 0.0f;
        const int n = 10007; // a prime: the places fall on every part of a slab alike
        for (int i = 0; i < n; ++i)
        {
            const float share = JointShare((static_cast<float>(i) + 0.5f) / n * 50.0f * slab, slab, pixel);
            sum += share;
            least = std::min(least, share);
            most = std::max(most, share);
        }
        CHECK(Near(static_cast<float>(sum / n), PAVING_JOINT / slab, 0.002f));
        CHECK(least >= 0.0f && most <= 1.0f);
        CHECK(pixel < 3.0f || most - least < 0.03f);
    }
}

void TestSquarePaving()
{
    const char* land = "tools/map/island/land.py";
    CHECK(NumberOfMap(land, "PAVED", "church=((") == SQUARE_X && NumberOfMap("tools/map/island/spec.py", "CHURCH_Z", " = ") == SQUARE_HEIGHT);
    CHECK(SQUARE_BAND < SQUARE_REACH && Near(SQUARE_ROSE + 4.0f * SQUARE_COURSE, SQUARE_RINGS, 1.0e-3f)); // whole rings between the rose and the band
    const float fine = 0.001f;
    float joint = 0.0f;
    const auto at = [&joint](float r, float turn, float pixel)
    {
        const float2 paving = SquarePaving(SQUARE_X + r * std::cos(turn), SQUARE_HEIGHT, SQUARE_Z + r * std::sin(turn), pixel, pixel);
        joint = paving.y;
        return paving.x;
    };
    // a joint between two rings, off the way to the door (south of the middle), is dark and holds the rain; the slab behind it is one flat tone near 1
    const float south = -1.2f;
    CHECK(at(SQUARE_ROSE + SQUARE_COURSE + 0.5f * PAVING_JOINT, south, fine) < 0.75f && Near(joint, 1.0f, 1.0e-3f));
    // the mean over a ring and over the band: the band the darker by a step, both the same at every footprint that does not reach over an edge
    const auto mean = [&at, &joint](float r0, float r1, float pixel, float turn0, float turn1)
    {
        double sum = 0.0;
        double joints = 0.0;
        const int n = 397;
        for (int i = 0; i < n * n; ++i)
        {
            const float r = r0 + (r1 - r0) * (static_cast<float>(i / n) + 0.5f) / n;
            sum += at(r, turn0 + (turn1 - turn0) * (static_cast<float>(i % n) + 0.5f) / n, pixel);
            joints += joint;
        }
        return std::pair<float, float>{static_cast<float>(sum / (n * n)), static_cast<float>(joints / (n * n))};
    };
    const float ringEnd = SQUARE_ROSE + 3.0f * SQUARE_COURSE;
    const auto rings = mean(SQUARE_ROSE + SQUARE_COURSE, ringEnd, 0.01f, -2.3f, -0.9f);
    const auto band = mean(SQUARE_RINGS + 0.05f, SQUARE_BAND - 0.05f, 0.01f, -2.3f, -0.9f);
    std::printf("  the church square: rings %.3f of the paving (joints %.3f), band %.3f\n", static_cast<double>(rings.first),
                static_cast<double>(rings.second), static_cast<double>(band.first));
    CHECK(rings.first > 0.86f && rings.first < 0.96f && rings.second > 0.03f && rings.second < 0.08f);
    CHECK(band.first < rings.first - 0.2f);
    for (const float pixel : {0.05f, 0.3f})
    {
        CHECK(Near(mean(SQUARE_ROSE + SQUARE_COURSE, ringEnd, pixel, -2.3f, -0.9f).first, rings.first, 0.02f));
    }
    // the way to the door, on both sides of the rose: a clear step lighter than the rings, between two kerbs a clear step darker, at a near and at a far pixel
    for (const float pixel : {0.01f, 0.15f})
    {
        for (const float side : {-1.0f, 1.0f})
        {
            float slabs = 0.0f;
            float kerb = 0.0f;
            const int n = 400;
            for (int i = 0; i < n; ++i)
            {
                const float x = SQUARE_X + side * (SQUARE_ROSE + 0.6f + 3.6f * (static_cast<float>(i) + 0.5f) / n);
                slabs += SquarePaving(x, SQUARE_HEIGHT, SQUARE_Z + 0.3f, pixel, pixel).x / n;
                kerb += SquarePaving(x, SQUARE_HEIGHT, SQUARE_Z - SQUARE_WAY - 0.5f * SQUARE_KERB, pixel, pixel).x / n;
            }
            CHECK(slabs > rings.first + 0.12f && kerb < rings.first - 0.2f);
        }
    }
    // flat from the lighthouse (a pixel wider than a slab), and nothing outside the band or off the level
    float least = 2.0f;
    float most = 0.0f;
    for (int i = 0; i < 4000; ++i)
    {
        const float tone = at(SQUARE_ROSE + SQUARE_COURSE + 1.1f * static_cast<float>(i % 63) / 63.0f, -2.3f + 1.4f * static_cast<float>(i) / 4000.0f, 2.0f);
        least = std::min(least, tone);
        most = std::max(most, tone);
    }
    CHECK(most - least < 0.03f);
    CHECK(at(SQUARE_REACH + 0.3f, south, fine) == 1.0f && joint == 0.0f);
    CHECK(SquarePaving(SQUARE_X + 1.0f, SQUARE_HEIGHT + 0.3f, SQUARE_Z - 3.0f, fine, fine).x == 1.0f);
    // the limestone lies on the rings and the band, at their level, and ends with them
    CHECK(SquareStone(SQUARE_X + 1.0f, SQUARE_HEIGHT, SQUARE_Z - 3.0f, fine) == 1.0f);
    CHECK(SquareStone(SQUARE_X + SQUARE_BAND + 0.1f, SQUARE_HEIGHT, SQUARE_Z, fine) == 0.0f);
    CHECK(SquareStone(SQUARE_X + 1.0f, SQUARE_HEIGHT + 0.3f, SQUARE_Z - 3.0f, fine) == 0.0f);
}

// ---- 6. the storm surge of the opening (docs/DESIGN.md 5.1 beat 5, shaders/surge.hlsli)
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
    // the stones are not seen through it: half a metre of it lets under a tenth of the light through, and where none
    // stands the water is the sea's
    const float3 through = SeaThrough(SeaPath(SurgeMurk(0.5f, 1.0f), 1.0f));
    CHECK(std::max(through.x, std::max(through.y, through.z)) < 0.1f && SurgeMurk(0.5f, 0.0f) == 0.5f);
    // where it is said to hide a thing (SurgeHides: the town leaves the light out there) under one step of eight bits is seen of it, with the
    // surge just high enough and the swell 0.35 m down; without a surge it hides nothing, not even the bed
    const float3 hidden = SeaThrough(SeaPath(SurgeMurk(SURGE_COVERS - 0.35f, SURGE_COVERS), 1.0f));
    CHECK(std::max(hidden.x, std::max(hidden.y, hidden.z)) < 1.0f / 255.0f);
    CHECK(SurgeHides(float3(6.0f, 1.0f, -30.0f), 0.0f, 6.0f) && !SurgeHides(float3(6.0f, left, -30.0f), 0.0f, 30.0f));
    CHECK(!SurgeHides(float3(6.0f, -4.0f, -30.0f), 0.0f, 0.0f) && !SurgeHides(float3(6.0f, -4.0f, -7.0f), 0.0f, 6.0f));
    // a mirror before the surge and long after it, hardly one right behind its front
    CHECK(SurgeMirror(6.0f, -30.0f, 0.0f, SurgeSlope(6.0f, -30.0f, 0.0f)) == 1.0f && SurgeMirror(6.0f, -30.0f, 30.0f, SurgeSlope(6.0f, -30.0f, 30.0f)) > 0.9f);
    float clearest = 0.0f;
    for (int i = 0; i < 40; ++i)
    {
        const float z = -30.0f - 0.25f * static_cast<float>(i);
        clearest = SurgeBehind(6.0f, z, 3.4f) > SURGE_FACE && SurgeBehind(6.0f, z, 3.4f) < SURGE_CALM ? std::max(clearest, SurgeMirror(6.0f, z, 3.4f, SurgeSlope(6.0f, z, 3.4f))) : clearest;
    }
    CHECK(clearest > 0.0f && clearest < 0.15f);
    float moved = 0.0f; // the front is never moved farther than the bound that the mirror's shortcut takes
    for (int i = 0; i < 20000; ++i)
    {
        const float x = -70.0f + 0.0078f * static_cast<float>(i);
        const float t = 0.0007f * static_cast<float>(i);
        moved = std::max(moved, std::fabs(SurgeBehind(x, 0.0f, t) - (SURGE_FROM + SURGE_SPEED * t)));
    }
    CHECK(moved > 1.0f && moved <= SURGE_BENT);
    // what a boat of the basin does with it: nothing before, then it is up with the water and stays up, never higher
    // than its box in the batch allows (kRideHigh), leaning by SURGE_LEAN at most and in no frame thrown (under 0.35 m
    // from one frame of 1/60 s to the next)
    CHECK(SURGE_RIDES_FROM == dl::kRidesFrom && SurgeRide(-14.0f, -33.0f, 0.0f).x == 0.0f);
    // the outer boat of the stage as the storm left her is where the shader thinks her, so the rags of her sail go with her yard
    const std::vector<dl::town::Afloat>& boats = ShippedTown()->afloat;
    CHECK(std::any_of(boats.begin(), boats.end(), [](const dl::town::Afloat& boat) {
        return std::fabs(boat.x - SURGE_LOST_X) < 1.0e-3f && std::fabs(boat.z - SURGE_LOST_Z) < 1.0e-3f && std::fabs(boat.share - SURGE_LOST_SHARE) < 1.0e-3f;
    }));
    float lifted = 0.0f;
    float leaned = 0.0f;
    float thrown = 0.0f;
    for (const dl::town::Afloat& boat : ShippedTown()->afloat)
    {
        float last = 0.0f;
        for (int k = 1; k <= 20 * 60; ++k)
        {
            const float3 ride = SurgeRide(boat.x, boat.z, static_cast<float>(k) / 60.0f);
            lifted = std::max(lifted, ride.x);
            leaned = std::max(leaned, std::hypot(ride.y, ride.z));
            thrown = std::max(thrown, std::fabs(ride.x - last));
            last = ride.x;
        }
        CHECK(last > 1.2f);
    }
    std::printf("  the surge lifts a boat by %.2f m at most, %.2f m in a frame, and leans it by a slope of %.2f\n",
                static_cast<double>(lifted), static_cast<double>(thrown), static_cast<double>(leaned));
    CHECK(lifted > SURGE_RISE && lifted < dl::kRideHigh - 0.3f && thrown < 0.35f);
    CHECK(leaned > 0.2f && leaned <= SURGE_LEAN + 1.0e-4f);
    // the share of it in uv.x of a vertex, beside the middle of the boat
    for (const float share : {0.0f, 0.5f, 1.0f})
    {
        const float2 held = RideShare(dl::RideAt(-16.4f, share));
        CHECK(Near(held.x, -16.4f, 0.01f) && held.y == share);
    }
    // the everyday swell: the boats at their moorings heave and roll a little, under 9 degrees also in the storm; the three of the stage
    // and its public (tools/map/island/spec.py STAGE, STAGE_PUBLIC), on which people stand and sit, never move; the two at the pier take half
    int still = 0;
    int tied = 0;
    float rolls = 1.0f;
    float most = 0.0f;
    for (const dl::town::Afloat& boat : ShippedTown()->afloat)
    {
        if (boat.Rope())
        {
            continue;
        }
        float own = 0.0f;
        float storm = 0.0f;
        for (int k = 0; k < 600; ++k)
        {
            const float t = 0.1f * static_cast<float>(k);
            const float3 calm = boat.share * SwellRide(boat.x, boat.z, t, float3(0.05f, 24.0f, 0.35f));
            const float3 rough = boat.share * SwellRide(boat.x, boat.z, t, float3(0.15f, 32.0f, 0.61f));
            own = std::max(own, std::hypot(calm.y, calm.z));
            storm = std::max(storm, std::hypot(rough.y, rough.z));
        }
        still += own == 0.0f ? 1 : 0;
        tied += boat.share == 0.5f && (ShippedTown()->polygons[boat.first].states & dl::scene::kFestival) != 0 ? 1 : 0; // those of the day
        rolls = boat.share < 1.0f ? rolls : std::min(rolls, own);
        most = std::max(most, storm);
    }
    std::printf("  the swell leans a boat by a slope of %.3f at least, %.3f at most in the storm\n", static_cast<double>(rolls), static_cast<double>(most));
    // the lamps of the boats called back: each on a boat of the storm night, and carried by the CPU as the shader carries its mast
    dl::beats::BeatPlaces places;
    std::string error;
    CHECK(places.Load("data/ending.tsv", error));
    float apart = 0.0f;
    float swings = 0.0f;
    for (int i = 1; i <= 4; ++i)
    {
        const dl::beats::Standing* lamp = places.FindStand("boat_lamp_" + std::to_string(i));
        const dl::town::Afloat* boat = lamp != nullptr ? dl::town::MooredNear(ShippedTown()->afloat, lamp->feet.x, lamp->feet.z) : nullptr;
        CHECK(boat != nullptr);
        if (boat == nullptr)
        {
            continue;
        }
        CHECK(ShippedTown()->polygons[boat->first].states == dl::scene::StateBit(dl::scene::kNightMended));
        for (int k = 0; k < 200; ++k)
        {
            const float t = 17.0f * static_cast<float>(k); // to the end of the hour of the clock
            const dl::Vec3 p = lamp->feet;
            const float3 rise = SwellRide(boat->x, boat->z, t, float3(0.15f, 32.0f, 0.61f));
            const float3 up = normalize(float3(-rise.y, 1.0f, -rise.z));
            const float3 axis(up.z, 0.0f, -up.x);
            const float3 once = cross(axis, float3(p.x - boat->x, p.y, p.z - boat->z));
            const float3 at = float3(p.x, p.y + rise.x, p.z) + once + cross(axis, once) * (1.0f / (1.0f + up.y));
            const dl::Vec3 q = dl::town::OnTheSwell(p, *boat, t, {0.15f, 32.0f, 0.61f});
            apart = std::max(apart, length(at - float3(q.x, q.y, q.z)));
            swings = std::max(swings, std::hypot(q.x - p.x, q.y - p.y, q.z - p.z));
        }
    }
    std::printf("  a lamp on a mast moves by %.2f m at most, %.4f m from where the shader has the mast\n", static_cast<double>(swings), static_cast<double>(apart));
    CHECK(apart < 0.002f && swings > 0.2f && swings < 0.8f);
    CHECK(still == 3 && tied == 2 && rolls > 0.03f && most < 0.16f);
}

} // namespace

int main()
{
    TestReflect();
    TestSeaGlow();
    TestSeaWaves();
    TestSeaFar();
    TestJoints();
    TestSquarePaving();
    TestSurge();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
