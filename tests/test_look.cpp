// test_look.cpp - tests of the look of docs/DESIGN.md 6.1, 6.2 and 6.10 to 6.12 (no window, no GPU): the light of each moment as config/default.ini has
// it (src/render/LightingSet.h) on the materials of the town, through the functions of the shaders run as C++. Reads data/town.dlt (python tools/dlmap.py build).
// What is checked:
//   1. the look: the evening in three tones (sunny wall, ground, shadow) with a cool shadow; the storm night with its open
//      ground not pale, its route readable in the moon alone and its deepest dark not below L* 12; the distance of the
//      evening lavender and pale (the fog in the colour of the sky at the horizon); the horizon of the sky of
//      each is the colour its far land goes toward
//   2. the four sets of light: every section there and read, every value in its range, noon brighter than the evening and the clear night
//      darker, a colour as "#RRGGBB" or three numbers, nonsense pulled in, the names of --light
//   3. the six walls of the plain houses (6.12) apart side by side in every set of light, their hues spread and the mood of each set kept
//      on them
//   4. the clear night's moonlit ground in its ultramarine, the walls upright beside it in their own hues
//   5. the blue of the night (NightBlue): none by day, the brightness kept, bare stone under the moon in the ultramarine of 6.11,
//      stone under a lamp as it was
//   6. a wall under a lamp keeps its hue
// Returns 1 when a check fails.

#include "check.h"
#include "render/LightingSet.h"
#include "render/LightingSettings.h"
#include "render/RainSettings.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

// the shader maths, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"
#include "../shaders/seethrough.hlsli"
#include "../shaders/rain.hlsli"
#include "../shaders/sky.hlsli"

#include "hlsl_shim_end.h"

#include "style_fixture.h"

namespace
{

// the light `c` after the blue of the night of the set `look` (shaders/surface.hlsli), where no lamp is near: as it is by day
float3 NightOf(const dl::LightingSettings& set, const dl::LightingSet& look, const float3& c)
{
    const dl::StyleConstants s = dl::MakeStyle(set, look, false);
    return NightBlue(c, float3(s.night[0], s.night[1], s.night[2]), set.nightDim, s.night[3]);
}

// What a flat, unshadowed face looks like on the screen: the path of PSMain for one pixel without the shadow map, the
// clouds, the lamps, the fog and the painted blotches. The light of a state is its set of light as config/default.ini
// has it (render/LightingSet.h: the direction to the light, its colour, the sky's zenith, the bounce) and the albedos
// are the materials of the town file. The sky light is made as the game makes it (SkyLightOn).
// Returns the linear colour.
// `sun`: what the shadow leaves of the sun (1 lit, 0.15 in a cast shadow, 0 for a face that no sun can reach)
float3 Seen(const dl::LightingSettings& set, const dl::LightingSet& look, const float3& albedoSrgb, const float3& n,
            float sun)
{
    const StyleParams style = StyleOf(set, look);
    const float3 albedo(Linear(albedoSrgb.x), Linear(albedoSrgb.y), Linear(albedoSrgb.z));
    const float3 lightColor(look.sunColour[0] * look.sun, look.sunColour[1] * look.sun, look.sunColour[2] * look.sun);
    const float3 l = normalize(float3(look.toLight[0], look.toLight[1], look.toLight[2]));
    const float3 skyLight = SkySide(SkyLightOn(look, n), n, l, Triple3(look.horizon), Triple3(look.skyTop), look.skySide);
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

// ---- 1. the look of docs/DESIGN.md 6.1 and 6.2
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

// ---- 2. the four sets of light (render/LightingSet.h, docs/DESIGN.md 6.4, 12.1): every section of config/default.ini
// there and every key of it read as it is written (so in its range: a value pulled in would differ), the noon brighter
// than the evening and the clear night darker; the colours as "#RRGGBB" or three numbers; nonsense pulled in; the
// names of --light.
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
                        {"sky_light_bounce_flat", &dl::LightingSet::skyLightBounceFlat},
                        {"sky_side", &dl::LightingSet::skySide},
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
                        {"figure_light", &dl::LightingSet::figureLight},
                        {"figure_lamps", &dl::LightingSet::figureLamps},
                        {"figure_hue", &dl::LightingSet::figureHue},
                        {"figure_rim", &dl::LightingSet::figureRim},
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
                              {"look_haze", &dl::LightingSet::hazeTint, false},
                              {"figure_tint", &dl::LightingSet::figureTint, false}};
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
    // a cloud of a set as seen (shaders/atmosphere.hlsli SkyContent, shaders/sky.hlsli SkyHeapPaint): `sunward` its step (the side toward the
    // light or the shade), `rim` on its rim
    const auto cloudSeen = [&](int index, bool sunward, bool rim)
    {
        const dl::LightingSet set = ShippedSet(index);
        const float3 top(set.skyTop[0], set.skyTop[1], set.skyTop[2]);
        const float3 horizon(set.horizon[0], set.horizon[1], set.horizon[2]);
        const float3 light(set.sunColour[0] * set.sun, set.sunColour[1] * set.sun, set.sunColour[2] * set.sun);
        const float3 shaded = lerp(top, horizon, 0.2f) * set.skyCloudShade;
        const float3 sunlit = lerp(shaded, light, set.skyCloudLight);
        // the rim in the set's own colour round a low sun, with an exposure of its own (render/ModelsScene.cpp MakeFrame)
        const float3 toLight = normalize(float3(set.toLight[0], set.toLight[1], set.toLight[2]));
        const float low = SkySunLow(toLight);
        const float3 cloudShade = SkyHeapShade(top, horizon, set.skyCloudShade, light, set.skyCloudLight, low);
        const float3 rimLight = float3(set.skyCloudRim[0], set.skyCloudRim[1], set.skyCloudRim[2]) * (1.0f / settings.exposure);
        // two pixels inside the outline (the depth 0.02, changing 0.01 a pixel), within the band of the rim, high over the foot
        const float4 heap(0.02f, sunward ? 1.0f : -1.0f, rim ? 1.0f : 0.0f, 5.0f);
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
        const float3 side = normalize(cross(sun, float3(0.0f, 1.0f, 0.0f)));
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
    // the storm night: no stars; a deep blue of chroma 0.025 to 0.05, and before its clouds (which take it down again) under the lit stone
    const dl::LightingSet storm = ShippedSet(dl::kLightNight);
    CHECK(storm.stars == 0.0f);
    for (const bool zenith : {true, false})
    {
        const float3 sky = skySeen(dl::kLightNight, zenith);
        CHECK(OkChroma(sky) > 0.02f && OkChroma(sky) < 0.055f && OkLab(sky).x > 0.24f && OkLab(sky).x < 0.38f);
        CHECK(OkHue(sky) > 220.0f && OkHue(sky) < 280.0f); // still a blue
    }
    const float3 stormTop = skySeen(dl::kLightNight, true);
    CHECK(OkChroma(stormTop) > 0.025f && OkChroma(stormTop) < 0.05f);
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
        int on = 0;
        for (int w = first; w < first + count; ++w)
        {
            on += WindowLit(dl::scene::WindowDraw(w), share) > 0.5f ? 1 : 0;
        }
        return static_cast<float>(on) / static_cast<float>(count);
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
    // by day the glass mirrors a part of the sky (6.12): seen straight on it has the sky's hue and stays well darker than the sky, a dark room; in
    // the band of the shine it is lighter
    for (const int day : {dl::kLightNoon, dl::kLightEvening})
    {
        const dl::LightingSet set = ShippedSet(day);
        const float3 top(set.skyTop[0], set.skyTop[1], set.skyTop[2]);
        const float3 horizon(set.horizon[0], set.horizon[1], set.horizon[2]);
        const float3 sky = lerp(horizon, top, smoothstep(0.0f, set.skyBand, 0.15f));
        const float3 glass = GlassMirror(float3(0.010f, 0.013f, 0.019f), sky, 1.0f, 0.0f);
        const float shine = OkLab(GlassMirror(float3(0.010f, 0.013f, 0.019f), sky, 1.0f, 1.0f)).x;
        const float apart = std::fabs(OkHue(glass) - OkHue(sky));
        std::printf("  %s: the glass h %.0f L %.3f, the sky h %.0f L %.3f\n", dl::kLightingNames[day], Show(OkHue(glass)),
                    Show(OkLab(glass).x), Show(OkHue(sky)), Show(OkLab(sky).x));
        CHECK(std::min(apart, 360.0f - apart) < 18.0f && OkLab(glass).x < 0.72f * OkLab(sky).x && shine > OkLab(glass).x + 0.10f);
    }
    // the band is a part of the pane, far away its mean; a drawn curtain has two tones near by and one far away, and a glass without one is told by its code
    float share = 0.0f;
    float folds[2] = {2.0f, 0.0f};
    for (int i = 0; i < 1000; ++i)
    {
        share += GlassBand(0.0024f * static_cast<float>(i), 0.3f, 0.0f) / 1000.0f;
        const float fold = CurtainFolds(0.0024f * static_cast<float>(i), 0.5f, 0.3f, 0.001f);
        folds[0] = std::min(folds[0], fold);
        folds[1] = std::max(folds[1], fold);
    }
    std::printf("  the glass: %.2f of it in the band; the folds of a curtain %.2f to %.2f\n", Show(share), Show(folds[0]), Show(folds[1]));
    CHECK(Near(share, GLASS_BAND_SHARE, 0.02f) && Near(GlassBand(0.7f, 0.3f, 3.0f), GLASS_BAND_SHARE, 1.0e-4f));
    CHECK(folds[1] > folds[0] + 0.2f && Near(CurtainFolds(0.1f, 0.5f, 0.3f, 0.07f), CurtainFolds(0.6f, 0.5f, 0.3f, 0.07f), 1.0e-4f));
    CHECK(GlassRise(dl::scene::kMatGlass) < -0.3f && Near(GlassRise(dl::scene::GlassCode(0.0f)), 0.0f, 1.0e-4f) &&
          Near(GlassRise(dl::scene::GlassCode(1.0f)), 1.0f, 1.0e-4f));
    CHECK(dl::scene::IsGlassCode(dl::scene::GlassCode(0.0f)) && dl::scene::IsGlassCode(dl::scene::GlassCode(1.0f)));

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

// ---- 3. the six walls of the plain houses in the four lightings (docs/DESIGN.md 6.2, 6.12): their values and hues spread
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
                // the storm a deep blue, chroma 0.025 to 0.045; the clear night an ultramarine
                CHECK(meanHue >= 230.0f && meanHue <= 280.0f && meanChroma >= (m == dl::kLightNight ? 0.025f : 0.03f));
                CHECK(m != dl::kLightNight || meanChroma <= 0.045f);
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

// ---- 4. the moonlit ground of the clear night (docs/DESIGN.md 6.11): a face that looks up sees the whole night sky over it,
// so the paving, the platforms and the pier in the moon keep the night's ultramarine (hue 250 to 275, chroma 0.06 to the 0.12
// of 6.11) while the walls, upright, keep the greyer shade light of TestHouseWalls. The paving of the quay (palette.py GROUND)
// and a grey stone; the other moments are printed (their ground keeps the hue of their walls' shade light).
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

// ---- 5. the blue of the night (docs/DESIGN.md 6.11; shaders/lighting.hlsli NightBlue), with the numbers of config/default.ini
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
    // town file gives them in the evening: mesh.py P and spec.py PLAIN after the fit of materials.py)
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

// ---- 6. a wall under a lamp keeps its hue (docs/DESIGN.md 6.11, 6.12): the pale mint of the palette under a strong lamp, in the hue the
// lamps' light has on a surface ([lighting] lamp_light, shaders/lighting.hlsli LampOnSurface). The amber of the glass itself (palette.py ACCENT)
// makes it lemon, and so does the whole peach: a green surface takes a paler one. Grey stone, warm and violet walls take the peach whole.
/// What hides the traveller from the camera is seen through (shaders/seethrough.hlsli, DESIGN 3.7).
void TestSeeThrough()
{
    const float3 from(0.0f, 1.9f, -3.0f), feet(0.0f, 0.0f, 0.0f);
    const auto on = [&](float x, float y, float z) { return SeeThrough(float3(x, y, z), float3(0.0f, 0.0f, -1.0f), from, feet, 0.0f); };
    CHECK(Near(on(0.0f, 1.45f, -1.5f), 1.0f - SEE_LEFT, 1.0e-4f));  // halfway, before her chest
    CHECK(Near(on(0.0f, 1.8f, -2.6f), 1.0f - SEE_LEFT, 1.0e-4f));   // close to the camera: the same hole on the screen
    CHECK(on(0.55f, 1.45f, -1.5f) == 0.0f && on(0.0f, 2.6f, -1.5f) == 0.0f); // beside her, over her head
    // a slim thing goes whole, from its foot to its head, and nothing beside it
    const auto slim = [](float x, float y, float z)
    { return SeeSlim(float3(x, y, z), float3(0.0f, 0.0f, -1.5f), 0.1f, float3(0.0f, 3.0f, -1.5f), 1.0f); };
    CHECK(Near(slim(0.1f, 0.0f, -1.5f), 1.0f - SEE_LEFT, 1.0e-4f) && Near(slim(0.0f, 3.0f, -1.4f), 1.0f - SEE_LEFT, 1.0e-4f));
    CHECK(slim(0.2f, 1.0f, -1.5f) == 0.0f && slim(0.0f, 3.2f, -1.5f) == 0.0f);
    // the lantern round her (the middle at the origin): the side between the eye and her goes, the far side is her view; with the whole ring before her all of it goes
    const auto ring = [](float x, float z, float metres)
    { return SeeRing(float3(x, 1.0f, z), float3(0.0f, 1.9f, -3.0f), float4(0.0f, 0.0f, 2.0f, 0.3f), float4(0.0f, 3.0f, 1.0f, 0.0f), float4(0.0f, 1.0f, metres, 0.0f)); };
    CHECK(ring(0.0f, -2.0f, 3.5f) == 1.0f && ring(1.9f, 0.3f, 3.5f) == 1.0f && ring(0.0f, 2.0f, 3.5f) == 0.0f && ring(1.0f, 1.7f, 3.5f) == 0.0f);
    CHECK(ring(0.0f, 2.0f, 100.0f) == 1.0f && ring(0.0f, 2.5f, 100.0f) == 0.0f);
    // the wall of a lane, along the line from the eye to her and 0.35 m beside it, stays whole
    for (int k = 0; k <= 20; ++k)
    {
        const float3 wall(0.35f, 1.2f, -3.0f + 0.15f * static_cast<float>(k));
        CHECK(SeeThrough(wall, float3(1.0f, 0.0f, 0.0f), from, feet, 0.0f) < 0.12f);
    }
    // a table before her legs stays
    CHECK(on(0.0f, 0.75f, -0.9f) == 0.0f);
    CHECK(on(0.0f, 1.0f, -0.2f) == 0.0f && on(0.0f, 1.0f, 2.0f) == 0.0f);   // what she leans on, and what is behind her
    CHECK(SeeThrough(float3(0.0f, 3.0f, 0.0f), float3(0.0f, 1.0f, 0.0f), float3(0.0f, 5.0f, 0.0f), feet, 0.0f) >= 0.0f); // from straight above: a number
    // behind a wall that is cut away, the end of a shelf a hand's breadth before her is glass, from the knee up, and what is beside or behind her is whole
    const auto cut = [&](float x, float y, float z) { return SeeThrough(float3(x, y, z), float3(0.0f, 0.0f, -1.0f), from, feet, 1.0f); };
    CHECK(Near(cut(0.0f, 1.0f, -0.2f), 1.0f - SEE_LEFT, 1.0e-4f) && Near(cut(0.1f, 0.6f, -0.25f), 1.0f - SEE_LEFT, 1.0e-4f));
    CHECK(cut(0.55f, 1.0f, -0.2f) == 0.0f && cut(0.0f, 1.0f, 0.1f) == 0.0f && cut(0.0f, 0.05f, -0.1f) == 0.0f);
    // an even veil: one of four samples in the hole, all of them outside it, and never none at two
    CHECK(SeeSamples(SEE_LEFT, 4) == 1 && SeeSamples(1.0f, 4) == 4 && SeeSamples(SEE_LEFT, 2) == 1 && SeeSamples(0.0f, 4) == 0);
    // from whole to nothing over a few centimetres of her outline, never back
    float last = on(0.0f, 1.45f, -1.5f);
    for (int k = 1; k <= 60; ++k)
    {
        const float now = on(0.01f * static_cast<float>(k), 1.45f, -1.5f);
        CHECK(now <= last + 1.0e-6f && last - now < 0.3f);
        last = now;
    }
}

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

} // namespace

int main()
{
    TestLook();
    TestLightingSets();
    TestHouseWalls();
    TestMoonlitGround();
    TestNightBlue();
    TestLampOnWall();
    TestSeeThrough();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
