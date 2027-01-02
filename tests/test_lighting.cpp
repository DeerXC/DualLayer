// test_lighting.cpp - tests of the light of the town (no window, no GPU): shaders/lighting.hlsli (through a stand-in
// for the vector types of HLSL: tests/hlsl_shim.h), src/render/Lights.h, src/render/ShadowMath.h,
// src/render/LightingSettings.h, src/scene/Lamps.h and the lamps of the town file (data/town.dlt: python
// tools/dlmap.py build).
// What is checked:
//   1. the maths of the shader: the fall-off of a lamp (1.4 under a street lamp, 0 at its range, only falling), one
//      lamp on a surface (not behind it, not beyond its range, the highlight where the half vector says), the soft
//      shoulder (nothing below the knee, only rising, never 1, the hue kept, no kink), the fade at the edge of the
//      shadow map, the halo and the haze of the sun
//   2. the choice of lamps: the prop state, the cap of kMaxLamps, the nearest and strongest stay, a far lamp fades out,
//      the scales, the flicker; the torch: the storm night only, beside the fixed lamps with a scale of its own, no halo
//   3. the shadow box: what is inside it is inside the map, depth runs from the light, the box moves on the texel grid,
//      a light overhead, nonsense in; and the whole chain on a toy scene (a software depth map drawn through the
//      matrix, looked up with the formulas of ShadowAt and the default bias): no speckle on a plane, also at a grazing
//      angle; a box leaves the shadow that a ray says it should
//   4. the settings: defaults, a nonsense value pulled in, the size a power of two, the config file
//   5. the town: its lamps (prop states, positions), their conversion to point lights, the halos (a strength for the
//      evening and one for the storm night, a cap, a distance)
//   6. the lights of the island going out (render/IslandLights.h): the moments from the summit to the quay, the number of the
//      shader and of C++, the lamps and the glass of the baked town at 0, on the way and at 1; the storm night without street lamps
//   7. a storm that comes up: the clear night's set on its way to the storm's (MixLightingSets)
// Returns 1 when a check fails.

#include "check.h"
#include "shipped_town.h"
#include "render/LightingSettings.h"
#include "render/Lights.h"
#include "render/ShadowMath.h"
#include "scene/Lamps.h"
#include "scene/Town.h"
#include "scene/TownEffects.h" // kViewDistance

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <iterator>
#include <string>
#include <vector>

// the shader maths, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"

#include "hlsl_shim_end.h"

namespace
{

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

// ---- 1. the maths of the shader

void TestAttenuation()
{
    CHECK(Near(LampAttenuation(3.4f, 14.0f) * 18.0f, 1.36f, 0.05f)); // a street lamp (18), 3.4 m over the ground
    CHECK(LampAttenuation(14.0f, 14.0f) == 0.0f && LampAttenuation(20.0f, 14.0f) == 0.0f);
    CHECK(LampAttenuation(13.9f, 14.0f) < 1.0e-4f); // no hard edge to the circle of light
    float last = 1.0e9f;
    bool falling = true;
    for (float d = 0.0f; d <= 14.0f; d += 0.1f)
    {
        const float a = LampAttenuation(d, 14.0f);
        falling = falling && a <= last + 1.0e-7f && a >= 0.0f;
        last = a;
    }
    CHECK(falling);
    CHECK(LampAttenuation(0.0f, 14.0f) > 0.0f && LampAttenuation(0.0f, 14.0f) < 1.0f); // softened, never infinite
    CHECK(LampAttenuation(2.0f, 0.0f) == 0.0f);                                        // a range of 0 is no light
    // a wall a metre from a lantern has at most 2.6 times the light of the ground 3.4 m below it: a soft pool, no burnt patch (LAMP_SOFT)
    CHECK(LampAttenuation(1.0f, 14.0f) < 2.6f * LampAttenuation(3.4f, 14.0f));
}

void TestLampShade()
{
    const float3 up(0.0f, 1.0f, 0.0f);
    const float3 eye(0.0f, 1.0f, 0.0f);
    const float3 lamp(0.0f, 3.4f, 0.0f);
    const float3 colour(1.0f, 0.5f, 0.25f);
    // straight under the lamp: the diffuse is the colour times the fall-off
    LampLight l = LampShade(float3(0.0f, 0.0f, 0.0f), up, eye, lamp, 14.0f, colour, 0.0f, 16.0f);
    const float a = LampAttenuation(3.4f, 14.0f);
    CHECK(Near(l.diffuse.x, a, 1.0e-6f) && Near(l.diffuse.y, 0.5f * a, 1.0e-6f) &&
          Near(l.diffuse.z, 0.25f * a, 1.0e-6f));
    CHECK(l.specular.x == 0.0f && l.specular.y == 0.0f); // a shine of 0: no highlight
    // the lamp behind the surface: nothing
    l = LampShade(float3(0.0f, 0.0f, 0.0f), float3(0.0f, -1.0f, 0.0f), eye, lamp, 14.0f, colour, 1.0f, 16.0f);
    CHECK(l.diffuse.x == 0.0f && l.specular.x == 0.0f);
    // beyond its range: nothing
    l = LampShade(float3(0.0f, -20.0f, 0.0f), up, eye, lamp, 14.0f, colour, 1.0f, 16.0f);
    CHECK(l.diffuse.x == 0.0f && l.specular.z == 0.0f);
    // at a slant the diffuse is the cosine of the angle (and the fall-off of the longer way)
    l = LampShade(float3(3.4f, 0.0f, 0.0f), up, eye, lamp, 14.0f, colour, 0.0f, 16.0f);
    const float dist = std::sqrt(3.4f * 3.4f * 2.0f);
    CHECK(Near(l.diffuse.x, LampAttenuation(dist, 14.0f) * std::sqrt(0.5f), 1.0e-5f));
    // the highlight: the eye in the mirror direction sees it, an eye far off does not
    const float3 surface(0.0f, 0.0f, 0.0f);
    const float3 lampAt(1.0f, 1.0f, 0.0f); // 45 degrees up on the right
    l = LampShade(surface, up, normalize(float3(-1.0f, 1.0f, 0.0f)), lampAt, 14.0f, colour, 1.0f,
                  32.0f); // the eye on the mirror side
    const LampLight off = LampShade(surface, up, normalize(float3(1.0f, 1.0f, 0.0f)), lampAt, 14.0f, colour, 1.0f,
                                    32.0f); // the eye beside the lamp
    CHECK(l.specular.x > 100.0f * off.specular.x && l.specular.x > 0.0f);
    CHECK(Near(l.specular.x, l.diffuse.x / std::sqrt(0.5f),
               1.0e-5f)); // half vector = normal: the whole lit colour, the diffuse without the cosine
    // twice the colour, twice the light
    const LampLight twice = LampShade(float3(0.0f, 0.0f, 0.0f), up, eye, lamp, 14.0f, colour * 2.0f, 0.0f, 16.0f);
    CHECK(Near(twice.diffuse.x, 2.0f * a, 1.0e-6f));
}

void TestShoulder()
{
    const float knee = 0.78f;
    // below the knee: as it is
    const float3 low = SoftShoulder(float3(0.7f, 0.4f, 0.1f), knee);
    CHECK(low.x == 0.7f && low.y == 0.4f && low.z == 0.1f);
    // continuous at the knee, and no kink: the slope above is 1
    const float3 at = SoftShoulder(float3(knee, 0.2f, 0.1f), knee);
    const float3 just = SoftShoulder(float3(knee + 0.001f, 0.2f, 0.1f), knee);
    CHECK(Near(at.x, knee, 1.0e-6f) && Near((just.x - at.x) / 0.001f, 1.0f, 0.01f));
    // only rising, never 1
    float last = 0.0f;
    bool rising = true;
    bool bounded = true;
    for (float v = 0.0f; v <= 50.0f; v += 0.05f)
    {
        const float s = SoftShoulder(float3(v, 0.0f, 0.0f), knee).x;
        rising = rising && s >= last - 1.0e-7f;
        bounded = bounded && s < 1.0f;
        last = s;
    }
    CHECK(rising && bounded);
    CHECK(SoftShoulder(float3(3.0f, 0.0f, 0.0f), knee).x > 0.97f); // a very bright light is nearly white, not cut
    // the three colours are scaled together: the hue stays
    const float3 hot = SoftShoulder(float3(3.0f, 1.5f, 0.6f), knee);
    CHECK(Near(hot.y / hot.x, 0.5f, 1.0e-5f) && Near(hot.z / hot.x, 0.2f, 1.0e-5f));
    // the highest colour decides (a blue light too)
    const float3 blue = SoftShoulder(float3(0.1f, 0.2f, 2.0f), knee);
    CHECK(blue.z < 1.0f && blue.z > 0.9f && Near(blue.x / blue.z, 0.05f, 1.0e-5f));
}

void TestSmallThings()
{
    CHECK(ShadowEdgeFade(0.5f, 0.5f) == 1.0f && ShadowEdgeFade(0.0f, 0.5f) == 0.0f &&
          ShadowEdgeFade(0.5f, 1.0f) == 0.0f);
    CHECK(Near(ShadowEdgeFade(0.05f, 0.5f), 0.5f, 1.0e-6f) && ShadowEdgeFade(0.2f, 0.2f) == 1.0f);
    CHECK(ShadowEdgeFade(-0.2f, 0.5f) == 0.0f && ShadowEdgeFade(0.5f, 1.4f) == 0.0f); // outside the map
    // the glow of a lamp in the air: 1 on a ray through the lamp with nothing behind it; it falls off the ray; a surface in
    // front of the lamp ends it early (nothing drawn over what stands before the lamp); nothing behind the eye
    CHECK(Near(HaloScatter(10.0f, 0.0f, 1.0e6f, 0.1f), 1.0f, 0.01f));
    CHECK(HaloScatter(10.0f, 0.25f, 1.0e6f, 0.1f) < 0.25f && HaloScatter(10.0f, 0.25f, 1.0e6f, 0.1f) > 0.15f); // about core / distance
    CHECK(HaloScatter(10.0f, 0.04f, 1.0e6f, 0.1f) > HaloScatter(10.0f, 0.25f, 1.0e6f, 0.1f));
    CHECK(HaloScatter(10.0f, 0.0f, 9.0f, 0.1f) < 0.05f);                                  // a body 1 m before the lamp
    CHECK(Near(HaloScatter(10.0f, 0.0f, 10.0f, 0.1f), 0.5f, 0.01f));                      // a wall through the lamp: half
    CHECK(HaloScatter(-5.0f, 0.0f, 1.0e6f, 0.1f) < 0.01f && HaloScatter(10.0f, 0.0f, 0.0f, 0.1f) == 0.0f);
}

// ---- the fog (docs/DESIGN.md 6.3): the closed form of the air on a ray against a sum over 20000 short pieces of it, for rays up,
// down, level and nearly level; then what the fog is to do: nothing near, more with the distance, never more than its most, a
// thin haze over the harbour seen from the lighthouse, less between two heights than along the sea.
void TestFog()
{
    const float height = 12.0f;
    const auto summed = [&](float from, float to, float metres)
    {
        const int steps = 20000;
        double sum = 0.0;
        for (int i = 0; i < steps; ++i)
        {
            const double y = from + (to - from) * (i + 0.5) / steps;
            sum += std::exp(-y / height);
        }
        return static_cast<float>(sum * metres / steps);
    };
    const float rays[][3] = {{61.0f, 0.0f, 80.0f}, {0.0f, 61.0f, 80.0f},    {3.0f, 3.0f, 150.0f},   {3.0f, 3.005f, 150.0f},
                             {3.0f, 3.02f, 150.0f}, {28.0f, 22.0f, 120.0f}, {2.0f, -4.0f, 30.0f},   {61.0f, 0.0f, 4000.0f}};
    bool closed = true;
    for (const auto& r : rays)
    {
        const float exact = summed(r[0], r[1], r[2]);
        closed = closed && Near(FogAir(r[0], r[1], r[2], height), exact, 1.0e-3f * exact);
    }
    CHECK(closed);
    CHECK(Near(FogAir(0.0f, 0.0f, 100.0f, height), 100.0f, 1.0e-4f)); // level at the sea: the way itself
    // the numbers of config/default.ini in the evening
    const auto fog = [&](float from, float to, float metres) { return FogAmount(from, to, metres, 0.024f, height, 55.0f, 0.58f); };
    CHECK(fog(3.0f, 3.0f, 0.0f) == 0.0f && fog(3.0f, 3.0f, 55.0f) == 0.0f && fog(3.0f, 3.0f, 56.0f) < 0.02f); // clear near, no step
    float last = 0.0f;
    bool rising = true;
    for (int metres = 60; metres <= 3000; metres += 20)
    {
        const float f = fog(3.0f, 5.0f, static_cast<float>(metres));
        rising = rising && f >= last && f <= 0.58f;
        last = f;
    }
    CHECK(rising && last > 0.57f);
    CHECK(fog(61.0f, 0.0f, 80.0f) > 0.08f && fog(61.0f, 0.0f, 80.0f) < 0.2f); // the harbour from the lighthouse
    CHECK(fog(28.0f, 22.0f, 110.0f) < 0.12f && fog(28.0f, 22.0f, 110.0f) < 0.4f * fog(3.0f, 3.0f, 110.0f)); // the heights
    // the blue air of the clear night: whole toward the tower and level, less toward a roof below, none 30 degrees down
    CHECK(FogUnderSky(0.4f) == 1.0f && FogUnderSky(0.0f) == 1.0f && FogUnderSky(-0.5f) == 0.0f && FogUnderSky(-0.9f) == 0.0f);
    CHECK(FogUnderSky(-0.1f) < 1.0f && FogUnderSky(-0.1f) > FogUnderSky(-0.3f) && FogUnderSky(-0.3f) > 0.0f);
}

// ---- 2. the choice of lamps

dl::PointLight Lamp(float x, float z, float strength = 10.0f, unsigned states = dl::scene::kAllStates, float range = 14.0f)
{
    dl::PointLight l;
    l.pos[0] = x;
    l.pos[1] = 3.4f;
    l.pos[2] = z;
    l.range = range;
    l.color[0] = l.color[1] = l.color[2] = strength;
    l.states = states;
    return l;
}

void TestLampFadeAndFlicker()
{
    CHECK(dl::LampFade(0.0f, 14.0f) == 1.0f && dl::LampFade(47.0f, 14.0f) == 1.0f &&
          dl::LampFade(72.0f, 14.0f) == 0.0f);
    float last = 1.0f;
    bool falling = true;
    for (float d = 0.0f; d < 100.0f; d += 1.0f)
    {
        const float f = dl::LampFade(d, 14.0f);
        falling = falling && f <= last + 1.0e-6f && f >= 0.0f && f <= 1.0f;
        last = f;
    }
    CHECK(falling);
    CHECK(dl::LampFade(59.0f, 38.0f) == 1.0f &&
          dl::LampFade(70.0f, 38.0f) > dl::LampFade(70.0f, 14.0f)); // a lighthouse is seen from farther
    // a flame is never still, never beyond its amount, and no two lamps flicker together
    float lo = 10.0f, hi = -10.0f;
    for (float t = 0.0f; t < 60.0f; t += 0.05f)
    {
        const float f = dl::LampFlicker(0.1f, 1.0f, t);
        lo = std::min(lo, f);
        hi = std::max(hi, f);
    }
    CHECK(lo >= 0.9f - 1.0e-5f && hi <= 1.1f + 1.0e-5f && hi - lo > 0.12f);
    CHECK(dl::LampFlicker(0.0f, 2.0f, 5.0f) == 1.0f &&
          std::fabs(dl::LampFlicker(0.1f, 0.0f, 3.0f) - dl::LampFlicker(0.1f, 2.0f, 3.0f)) > 1.0e-3f);
    CHECK(dl::LampFlicker(5.0f, 0.0f, 1.0f) <= 1.4f + 1.0e-6f); // the amount is limited
}

void TestSelect()
{
    const float eye[3] = {0.0f, 1.7f, 0.0f};
    dl::LampBatch out;
    const std::vector<dl::PointLight> none;
    // the prop state: a lamp of the states before the storm only is not in the storm night
    std::vector<dl::PointLight> fixed = {Lamp(2.0f, 0.0f, 10.0f, dl::scene::kIntact),
                                         Lamp(4.0f, 0.0f, 10.0f, dl::scene::kStorm),
                                         Lamp(6.0f, 0.0f, 10.0f, dl::scene::kAllStates)};
    dl::SelectLamps(fixed, none, 0, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 2 && out.pos[0][3] == 14.0f);
    dl::SelectLamps(fixed, none, 1, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 2);
    // the scale of the fixed lamps: 0 turns them off, 2 doubles them
    dl::SelectLamps(fixed, none, 1, eye, 0.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 0);
    // but the daylight of a room is no lamp: it is there at noon whatever the scale, and at no other time
    const std::vector<dl::PointLight> day = {Lamp(2.0f, 0.0f, 5.0f, dl::scene::kNoon)};
    dl::SelectLamps(day, none, dl::scene::kStateNoon, eye, 0.0f, 1.0f, 0.0f, out, dl::kLightsDay); // as the game asks at noon, when every lamp is put out
    CHECK(out.count == 1 && Near(out.color[0][0], 5.0f, 1.0e-3f));
    dl::SelectLamps(day, none, dl::scene::kStateEvening, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 0);
    dl::SelectLamps(fixed, none, 1, eye, 2.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 2 && Near(out.color[0][0], 20.0f, 1.0e-3f) && Near(out.color[1][0], 20.0f, 1.0e-3f));
    // a far lamp is gone, a near one stays
    fixed = {Lamp(300.0f, 0.0f), Lamp(3.0f, 0.0f)};
    dl::SelectLamps(fixed, none, 0, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 1 && out.pos[0][0] == 3.0f);
    // too many: the cap, and the ones kept are the nearest of equal ones
    fixed.clear();
    for (int i = 0; i < 100; ++i)
    {
        fixed.push_back(Lamp(1.0f + static_cast<float>(i), 0.0f));
    }
    dl::SelectLamps(fixed, none, 0, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == dl::kMaxLamps);
    float farthest = 0.0f;
    for (int i = 0; i < out.count; ++i)
    {
        farthest = std::max(farthest, out.pos[i][0]);
    }
    CHECK(farthest <= static_cast<float>(dl::kMaxLamps) + 1.0f); // the nearest of 100 in a row (x 1 .. 100)
    // the same twice gives the same (no blinking from a tie)
    dl::LampBatch again;
    dl::SelectLamps(fixed, none, 0, eye, 1.0f, 1.0f, 0.0f, again);
    bool same = again.count == out.count;
    for (int i = 0; i < out.count && same; ++i)
    {
        same = same && again.pos[i][0] == out.pos[i][0] && again.color[i][0] == out.color[i][0];
    }
    CHECK(same);
    // a strong lamp a little farther beats a weak one nearer
    fixed = {Lamp(2.0f, 0.0f, 1.0f)};
    for (int i = 0; i < dl::kMaxLamps + 8; ++i)
    {
        fixed.push_back(Lamp(2.0f + 0.01f * static_cast<float>(i), 1.0f, 1.0f));
    }
    fixed.push_back(Lamp(8.0f, 0.0f, 50.0f));
    dl::SelectLamps(fixed, none, 0, eye, 1.0f, 1.0f, 0.0f, out);
    bool kept = false;
    for (int i = 0; i < out.count; ++i)
    {
        kept = kept || out.pos[i][0] == 8.0f;
    }
    CHECK(kept && out.count == dl::kMaxLamps);
    // a flicker is a factor of its amount, a bad phase does not matter
    dl::PointLight flame = Lamp(2.0f, 0.0f, 10.0f);
    flame.flicker = 0.2f;
    flame.phase = 1.3f;
    const std::vector<dl::PointLight> one = {flame};
    float lo = 100.0f, hi = 0.0f;
    for (float t = 0.0f; t < 30.0f; t += 0.1f)
    {
        dl::SelectLamps(one, none, 0, eye, 1.0f, 1.0f, t, out);
        lo = std::min(lo, out.color[0][0]);
        hi = std::max(hi, out.color[0][0]);
    }
    CHECK(lo >= 8.0f - 1.0e-3f && hi <= 12.0f + 1.0e-3f && hi - lo > 2.0f);
    // nothing to choose from; a lamp with no range
    dl::SelectLamps({}, none, 0, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 0);
    const std::vector<dl::PointLight> dead = {Lamp(1.0f, 0.0f, 10.0f, dl::scene::kAllStates, 0.0f)};
    dl::SelectLamps(dead, none, 0, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 0);
}

void TestTorch()
{
    // the torch (scene/Lamps.h): one lamp at the hand, of the storm night only, no flicker, no halo; the list is cleared first
    std::vector<dl::PointLight> torch(3);
    dl::town::TorchLamp(dl::Vec3{1.0f, 1.3f, 0.0f}, torch);
    CHECK(torch.size() == 1 && torch[0].pos[0] == 1.0f && torch[0].pos[1] == 1.3f &&
          torch[0].states == dl::scene::kStorm && torch[0].flicker == 0.0f && torch[0].halo == 0.0f);
    // chosen beside the fixed lamps, each group with its own scale; a moving scale of 0 turns it off; none in the evening
    const float eye[3] = {0.0f, 1.7f, 0.0f};
    const std::vector<dl::PointLight> fixed = {Lamp(4.0f, 0.0f, 10.0f, dl::scene::kAllStates)};
    dl::LampBatch out;
    dl::SelectLamps(fixed, torch, 1, eye, 2.0f, 0.5f, 0.0f, out);
    bool scaled = out.count == 2;
    for (int i = 0; i < out.count; ++i)
    {
        const float wanted = out.pos[i][0] == 4.0f ? 20.0f : 0.5f * torch[0].color[0];
        scaled = scaled && Near(out.color[i][0], wanted, 1.0e-4f);
    }
    CHECK(scaled);
    CHECK(out.moving == 1 && out.pos[0][1] == torch[0].pos[1]); // the first of them, as the shader takes it (scenelight.hlsli LampsAt)
    dl::SelectLamps(fixed, torch, 1, eye, 2.0f, 0.0f, 0.0f, out);
    CHECK(out.count == 1 && out.pos[0][0] == 4.0f);
    dl::SelectLamps(fixed, torch, 0, eye, 2.0f, 0.5f, 0.0f, out);
    CHECK(out.count == 1 && out.pos[0][0] == 4.0f);
    // more street lamps round the traveller than there are places, each stronger and as near: the torch keeps its place
    const std::vector<dl::PointLight> many(static_cast<std::size_t>(dl::kMaxLamps) + 8u, Lamp(1.0f, 0.0f, 50.0f));
    dl::SelectLamps(many, torch, 1, eye, 1.0f, 1.0f, 0.0f, out);
    int torches = 0;
    for (int i = 0; i < out.count; ++i)
    {
        torches += out.pos[i][1] == torch[0].pos[1] && out.pos[i][3] == torch[0].range ? 1 : 0;
    }
    CHECK(out.count == dl::kMaxLamps && torches == 1);
    // no halo is drawn round it
    dl::scene::SceneObject table[2] = {};
    CHECK(dl::town::AddHalos(torch, eye, 0.1f, 0.0f, table, 0, 2) == 0);

    // the lantern at the lighthouse door, stronger and as near: the torch stays the first; one light and one glow, both in its states only
    dl::town::DoorLantern(dl::Vec3{0.0f, 1.3f, 0.0f}, dl::scene::kEvening | dl::scene::kStorm, torch);
    dl::SelectLamps(fixed, torch, dl::scene::kStateStorm, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 3 && out.torch && out.pos[0][3] == torch[0].range);
    dl::SelectLamps(fixed, torch, dl::scene::kStateEvening, eye, 1.0f, 1.0f, 0.0f, out);
    CHECK(out.count == 2 && !out.torch); // its pool is a lamp's, not the torch's
    CHECK(dl::town::AddHalos(torch, eye, 0.1f, 0.0f, table, 0, 2) == 1 && table[0].states == (dl::scene::kEvening | dl::scene::kStorm));

    // the father's lamp is the light of that lantern without its glow: whatever a lantern adds, one lamp comes and the others stay
    const std::vector<dl::PointLight> before = torch;
    dl::town::GroundLampLight(dl::Vec3{4.0f, 1.0f, 2.0f}, torch);
    CHECK(torch.size() == before.size() + 1);
    CHECK(torch.back().range > 0.0f && torch.back().halo == 0.0f && torch.back().states == dl::scene::kStorm);
    CHECK(torch.back().pos[0] == 4.0f && torch.back().pos[1] > 1.0f && torch.back().pos[2] == 2.0f);
    CHECK(torch[before.size() - 1].range == before.back().range && torch[before.size() - 1].halo == before.back().halo);
}

// ---- 3. the shadow box

void TestShadowFit()
{
    const float lightLength = std::sqrt(0.6f * 0.6f + 0.45f * 0.45f + 0.65f * 0.65f);
    const float toLight[3] = {-0.6f / lightLength, 0.45f / lightLength, -0.65f / lightLength};
    const float centre[3] = {10.0f, 2.0f, -30.0f};
    const dl::ShadowFit fit = dl::FitSunShadow(toLight, centre, 60.0f, 160.0f, 2048);
    CHECK(Near(fit.texelWorld, 120.0f / 2048.0f, 1.0e-6f) && Near(fit.depthRange, 320.0f, 1.0e-4f));
    // the centre of the box (moved to the grid by less than a texel) is in the middle of the map, half way along the
    // light
    float c[3];
    dl::ShadowClip(fit, fit.centre, c);
    CHECK(Near(c[0], 0.0f, 1.0e-4f) && Near(c[1], 0.0f, 1.0e-4f) && Near(c[2], 0.5f, 1.0e-4f));
    CHECK(std::fabs(fit.centre[0] - centre[0]) < 0.07f && std::fabs(fit.centre[2] - centre[2]) < 0.07f);
    // points inside the box are inside the map; a point toward the light is nearer to it (smaller depth)
    const float inside[3] = {centre[0] + 20.0f, centre[1] + 5.0f, centre[2] - 25.0f};
    float p[3];
    dl::ShadowClip(fit, inside, p);
    CHECK(std::fabs(p[0]) < 1.0f && std::fabs(p[1]) < 1.0f && p[2] > 0.0f && p[2] < 1.0f);
    const float towards[3] = {inside[0] + toLight[0] * 10.0f, inside[1] + toLight[1] * 10.0f,
                              inside[2] + toLight[2] * 10.0f};
    float q[3];
    dl::ShadowClip(fit, towards, q);
    CHECK(q[2] < p[2] && Near(p[2] - q[2], 10.0f / 320.0f, 1.0e-4f) && Near(q[0], p[0], 1.0e-4f) &&
          Near(q[1], p[1], 1.0e-4f));
    // the radius across the light is the edge of the map (the first column of the matrix is the right of the light over
    // the radius)
    const float rightEdge[3] = {
        fit.centre[0] + fit.viewProj[0] * 3600.0f, fit.centre[1] + fit.viewProj[4] * 3600.0f,
        fit.centre[2] + fit.viewProj[8] * 3600.0f}; // 3600 = 60 * 60: right = column * radius, then 60 m of it
    float e[3];
    dl::ShadowClip(fit, rightEdge, e);
    CHECK(Near(e[0], 1.0f, 1.0e-3f) && Near(e[1], 0.0f, 1.0e-3f));
    // the box moves on the texel grid: a walk of any length moves the map by whole texels (no crawling)
    bool onGrid = true;
    for (int i = 0; i < 40; ++i)
    {
        const float moved[3] = {centre[0] + 0.137f * static_cast<float>(i), centre[1],
                                centre[2] - 0.211f * static_cast<float>(i)};
        const dl::ShadowFit f = dl::FitSunShadow(toLight, moved, 60.0f, 160.0f, 2048);
        float a[3], b[3];
        dl::ShadowClip(f, centre, a);
        dl::ShadowClip(fit, centre, b);
        const float dx = (a[0] - b[0]) * 1024.0f; // texels (the map is 2048 across 2 clip units)
        const float dy = (a[1] - b[1]) * 1024.0f;
        onGrid = onGrid && Near(dx, std::round(dx), 0.02f) && Near(dy, std::round(dy), 0.02f);
    }
    CHECK(onGrid);
    // a light straight overhead, from straight below, with no direction or a bad one: a box that still holds the centre
    const float overhead[3] = {0.0f, 1.0f, 0.0f};
    const float zero[3] = {0.0f, 0.0f, 0.0f};
    const float nan[3] = {std::nanf(""), 1.0f, 0.0f};
    for (const float* dir : {overhead, zero, nan})
    {
        const dl::ShadowFit f = dl::FitSunShadow(dir, centre, 60.0f, 160.0f, 2048);
        float k[3];
        dl::ShadowClip(f, f.centre, k);
        bool finite = true;
        for (const float v : f.viewProj)
        {
            finite = finite && std::isfinite(v);
        }
        CHECK(finite && Near(k[0], 0.0f, 1.0e-4f) && Near(k[2], 0.5f, 1.0e-4f));
    }
    // the near box in the wide one: a point goes to the same place by its own matrix and by the wide one with the offset and the scale
    const dl::ShadowFit close = dl::FitSunShadow(toLight, centre, 16.0f, 160.0f, 2048);
    const dl::ShadowNear in = dl::NearInWide(close, fit);
    for (const float step : {-9.0f, 0.0f, 4.0f, 11.0f})
    {
        const float point[3] = {centre[0] + step, centre[1] + 0.3f * step, centre[2] - 0.7f * step};
        float own[3], wide[3];
        dl::ShadowClip(close, point, own);
        dl::ShadowClip(fit, point, wide);
        CHECK(Near(wide[0] * in.scale + in.offset[0], own[0], 1.0e-4f) && Near(wide[1] * in.scale + in.offset[1], own[1], 1.0e-4f) &&
              Near(wide[2] + in.offset[2], own[2], 1.0e-5f));
    }
    CHECK(Near(in.scale, 60.0f / 16.0f, 1.0e-4f));
    const dl::ShadowFit silly = dl::FitSunShadow(toLight, centre, -5.0f, 0.0f, 3);
    CHECK(silly.texelWorld > 0.0f && std::isfinite(silly.depthRange) && silly.depthRange >= 2.0f);
}

// ---- 3b. the shadow chain on a toy scene: the matrix, a depth map drawn by a small software rasteriser, the lookup of
// shaders/scenelight.hlsli ShadowAt

struct Tri
{
    float a[3], b[3], c[3];
};

void AddQuad(std::vector<Tri>& tris, const float p0[3], const float p1[3], const float p2[3], const float p3[3])
{
    tris.push_back({{p0[0], p0[1], p0[2]}, {p1[0], p1[1], p1[2]}, {p2[0], p2[1], p2[2]}});
    tris.push_back({{p0[0], p0[1], p0[2]}, {p2[0], p2[1], p2[2]}, {p3[0], p3[1], p3[2]}});
}

void AddBox(std::vector<Tri>& tris, float x0, float x1, float y0, float y1, float z0, float z1)
{
    const float v[8][3] = {{x0, y0, z0}, {x1, y0, z0}, {x1, y0, z1}, {x0, y0, z1},
                           {x0, y1, z0}, {x1, y1, z0}, {x1, y1, z1}, {x0, y1, z1}};
    const int q[6][4] = {{0, 1, 2, 3}, {4, 5, 6, 7}, {0, 1, 5, 4}, {1, 2, 6, 5}, {2, 3, 7, 6}, {3, 0, 4, 7}};
    for (const auto& f : q)
    {
        AddQuad(tris, v[f[0]], v[f[1]], v[f[2]], v[f[3]]);
    }
}

/// The depth map of `tris` seen through `fit`: what the shadow pass makes (one depth per texel, nearest to the light
/// wins).
std::vector<float> DrawDepth(const dl::ShadowFit& fit, const std::vector<Tri>& tris, int size)
{
    std::vector<float> depth(static_cast<std::size_t>(size) * static_cast<std::size_t>(size), 1.0f);
    for (const Tri& t : tris)
    {
        float c[3][3];
        dl::ShadowClip(fit, t.a, c[0]);
        dl::ShadowClip(fit, t.b, c[1]);
        dl::ShadowClip(fit, t.c, c[2]);
        float px[3], py[3];
        for (int k = 0; k < 3; ++k)
        {
            px[k] = (c[k][0] * 0.5f + 0.5f) *
                    static_cast<float>(size); // the same map of the clip to the texture as ShadowAt
            py[k] = (-c[k][1] * 0.5f + 0.5f) * static_cast<float>(size);
        }
        const float area = (px[1] - px[0]) * (py[2] - py[0]) - (px[2] - px[0]) * (py[1] - py[0]);
        if (std::fabs(area) < 1.0e-9f)
        {
            continue;
        }
        const int x0 = std::max(0, static_cast<int>(std::floor(std::min({px[0], px[1], px[2]}))));
        const int x1 = std::min(size - 1, static_cast<int>(std::ceil(std::max({px[0], px[1], px[2]}))));
        const int y0 = std::max(0, static_cast<int>(std::floor(std::min({py[0], py[1], py[2]}))));
        const int y1 = std::min(size - 1, static_cast<int>(std::ceil(std::max({py[0], py[1], py[2]}))));
        for (int y = y0; y <= y1; ++y)
        {
            for (int x = x0; x <= x1; ++x)
            {
                const float fx = static_cast<float>(x) + 0.5f;
                const float fy = static_cast<float>(y) + 0.5f;
                const float w1 = ((fx - px[0]) * (py[2] - py[0]) - (px[2] - px[0]) * (fy - py[0])) / area;
                const float w2 = ((px[1] - px[0]) * (fy - py[0]) - (fx - px[0]) * (py[1] - py[0])) / area;
                const float w0 = 1.0f - w1 - w2;
                if (w0 < 0.0f || w1 < 0.0f || w2 < 0.0f)
                {
                    continue;
                }
                const float z = w0 * c[0][2] + w1 * c[1][2] + w2 * c[2][2];
                float& d =
                    depth[static_cast<std::size_t>(y) * static_cast<std::size_t>(size) + static_cast<std::size_t>(x)];
                d = std::min(d, std::max(z, 0.0f)); // a caster in front of the near plane is clamped to 0, as the pass
                                                    // does (no depth clip)
            }
        }
    }
    return depth;
}

/// shaders/scenelight.hlsli ShadowAt for a surface at `pos` with the unit normal `n` and the unit direction to the light
/// `l`: 1 lit, 0 in the shadow (strength 1; 3 x 3 taps of the nearest texel instead of the bilinear comparison: a
/// little harder than the GPU).
float ShadowLookup(const dl::ShadowFit& fit, const std::vector<float>& depth, int size, const dl::LightingSettings& set,
                   const float pos[3], const float n[3], const float l[3])
{
    const float ndl = std::max(0.0f, n[0] * l[0] + n[1] * l[1] + n[2] * l[2]);
    const float offset = set.shadowNormal * fit.texelWorld * (1.5f - ndl);
    const float p[3] = {pos[0] + n[0] * offset, pos[1] + n[1] * offset, pos[2] + n[2] * offset};
    float c[3];
    dl::ShadowClip(fit, p, c);
    const float u = c[0] * 0.5f + 0.5f;
    const float v = -c[1] * 0.5f + 0.5f;
    if (c[2] >= 1.0f || c[2] <= 0.0f || ShadowEdgeFade(u, v) <= 0.0f)
    {
        return 1.0f;
    }
    const float z = c[2] - set.shadowBias * fit.texelWorld / fit.depthRange;
    float sum = 0.0f;
    for (int j = -1; j <= 1; ++j)
    {
        for (int i = -1; i <= 1; ++i)
        {
            const int tx = static_cast<int>(std::floor(u * static_cast<float>(size))) + i;
            const int ty = static_cast<int>(std::floor(v * static_cast<float>(size))) + j;
            const float stored = (tx < 0 || ty < 0 || tx >= size || ty >= size)
                                     ? 1.0f
                                     : depth[static_cast<std::size_t>(ty) * static_cast<std::size_t>(size) +
                                             static_cast<std::size_t>(tx)];
            sum += z <= stored ? 1.0f : 0.0f;
        }
    }
    return sum / 9.0f;
}

/// True when the ray from `p` toward the light `l` meets the box (a slab test).
bool RayHitsBox(const float p[3], const float l[3], const float lo[3], const float hi[3])
{
    float t0 = 0.0f;
    float t1 = 1.0e9f;
    for (int k = 0; k < 3; ++k)
    {
        if (std::fabs(l[k]) < 1.0e-9f)
        {
            if (p[k] < lo[k] || p[k] > hi[k])
            {
                return false;
            }
            continue;
        }
        float a = (lo[k] - p[k]) / l[k];
        float b = (hi[k] - p[k]) / l[k];
        if (a > b)
        {
            std::swap(a, b);
        }
        t0 = std::max(t0, a);
        t1 = std::min(t1, b);
    }
    return t0 < t1 - 1.0e-4f;
}

void TestShadowChain()
{
    const int size = 1024;
    const dl::LightingSettings set; // the defaults: what the game uses
    const float len = std::sqrt(0.6f * 0.6f + 0.45f * 0.45f + 0.65f * 0.65f);
    const float l[3] = {-0.6f / len, 0.45f / len, -0.65f / len}; // a sun 27 degrees up in the south-west
    const float centre[3] = {0.0f, 0.0f, 0.0f};
    const dl::ShadowFit fit = dl::FitSunShadow(l, centre, 30.0f, 160.0f, size);
    // ground and a box of 4 m
    std::vector<Tri> scene;
    const float g0[3] = {-45.0f, 0.0f, -45.0f}, g1[3] = {45.0f, 0.0f, -45.0f}, g2[3] = {45.0f, 0.0f, 45.0f},
                g3[3] = {-45.0f, 0.0f, 45.0f};
    AddQuad(scene, g0, g1, g2, g3);
    AddBox(scene, -2.0f, 2.0f, 0.0f, 4.0f, -2.0f, 2.0f);
    const std::vector<float> depth = DrawDepth(fit, scene, size);
    const float lo[3] = {-2.0f, 0.0f, -2.0f};
    const float hi[3] = {2.0f, 4.0f, 2.0f};
    const float up[3] = {0.0f, 1.0f, 0.0f};
    int checked = 0, wrongLit = 0, wrongShadow = 0, shadowed = 0;
    for (float x = -22.0f; x <= 22.0f; x += 0.37f)
    {
        for (float z = -22.0f; z <= 22.0f; z += 0.37f)
        {
            const float p[3] = {x, 0.0f, z};
            // only where a small step in any direction does not change the answer (the edge of a shadow is soft)
            bool agree = true;
            const bool hit = RayHitsBox(p, l, lo, hi);
            for (const float d : {0.35f, -0.35f})
            {
                const float a[3] = {x + d, 0.0f, z};
                const float b[3] = {x, 0.0f, z + d};
                agree = agree && RayHitsBox(a, l, lo, hi) == hit && RayHitsBox(b, l, lo, hi) == hit;
            }
            const bool onBox =
                std::fabs(x) < 2.4f && std::fabs(z) < 2.4f; // under or beside the box: its own contact edge
            if (!agree || onBox)
            {
                continue;
            }
            ++checked;
            const float lit = ShadowLookup(fit, depth, size, set, p, up, l);
            shadowed += hit ? 1 : 0;
            wrongLit += (!hit && lit < 0.99f) ? 1 : 0;  // acne: a lit point that reads shadowed
            wrongShadow += (hit && lit > 0.2f) ? 1 : 0; // a shadow that is missing, or eaten by the bias
        }
    }
    std::printf("  shadow chain: %d ground points checked, %d in the shadow of the box; speckled %d, missing %d\n",
                checked, shadowed, wrongLit, wrongShadow);
    CHECK(checked > 1000 && shadowed > 40 && wrongLit == 0 && wrongShadow == 0);
    // the top of the box is lit (it faces the light), and a wall of it that faces away is in its own shadow
    const float top[3] = {0.5f, 4.0f, 0.3f};
    CHECK(ShadowLookup(fit, depth, size, set, top, up, l) > 0.99f);
    const float away[3] = {2.0f, 2.0f, 0.5f}; // the east face: the sun is in the west
    const float east[3] = {1.0f, 0.0f, 0.0f};
    const float faceLit = ShadowLookup(fit, depth, size, set, away, east, l);
    CHECK(faceLit < 0.01f);
}

/// The tent of a shadow's edge (TentPlace, TentWeight): the weights are 12 along an axis wherever the point lies, and the middle of their weight is the
/// point itself, so an edge moves evenly over the texels and leaves no stair.
void TestShadowTent()
{
    for (float s = 0.0f; s < 1.0f; s += 0.09f)
    {
        const float3 place = TentPlace(s);
        const float3 weight = TentWeight(s);
        CHECK(Near(weight.x + weight.y + weight.z, 12.0f, 1.0e-5f));
        CHECK(Near((place.x * weight.x + place.y * weight.y + place.z * weight.z) / 12.0f, s, 1.0e-5f));
    }
}

void TestShadowGrazing()
{
    // a plane that the light grazes (the cosine 0.25) with nothing above it: the whole plane must be lit, no speckle at
    // any place
    const int size = 1024;
    const dl::LightingSettings set;
    const float len = std::sqrt(0.6f * 0.6f + 0.45f * 0.45f + 0.65f * 0.65f);
    const float l[3] = {-0.6f / len, 0.45f / len, -0.65f / len};
    float w[3] = {l[2] * 1.0f, 0.0f, -l[0]}; // perpendicular to l and horizontal
    const float wl = std::sqrt(w[0] * w[0] + w[2] * w[2]);
    w[0] /= wl;
    w[2] /= wl;
    const float k = std::sqrt(1.0f - 0.25f * 0.25f);
    const float n[3] = {l[0] * 0.25f + w[0] * k, l[1] * 0.25f + w[1] * k, l[2] * 0.25f + w[2] * k};
    const float s[3] = {n[1] * w[2] - n[2] * w[1], n[2] * w[0] - n[0] * w[2],
                        n[0] * w[1] - n[1] * w[0]}; // n x w: the other direction in the plane
    const float centre[3] = {0.0f, 0.0f, 0.0f};
    const dl::ShadowFit fit = dl::FitSunShadow(l, centre, 30.0f, 160.0f, size);
    std::vector<Tri> scene;
    const float big = 60.0f;
    const float p0[3] = {-big * w[0] - big * s[0], -big * w[1] - big * s[1], -big * w[2] - big * s[2]};
    const float p1[3] = {big * w[0] - big * s[0], big * w[1] - big * s[1], big * w[2] - big * s[2]};
    const float p2[3] = {big * w[0] + big * s[0], big * w[1] + big * s[1], big * w[2] + big * s[2]};
    const float p3[3] = {-big * w[0] + big * s[0], -big * w[1] + big * s[1], -big * w[2] + big * s[2]};
    AddQuad(scene, p0, p1, p2, p3);
    const std::vector<float> depth = DrawDepth(fit, scene, size);
    int bad = 0, count = 0;
    for (float a = -18.0f; a <= 18.0f; a += 0.41f)
    {
        for (float b = -18.0f; b <= 18.0f; b += 0.41f)
        {
            const float p[3] = {a * w[0] + b * s[0], a * w[1] + b * s[1], a * w[2] + b * s[2]};
            ++count;
            bad += ShadowLookup(fit, depth, size, set, p, n, l) < 0.99f ? 1 : 0;
        }
    }
    std::printf("  shadow at a grazing angle (cosine 0.25): %d of %d points speckled\n", bad, count);
    CHECK(count > 1000 && bad == 0);
}

// ---- 4. the settings

void TestSettings()
{
    const dl::LightingSettings d;
    CHECK(d.shadows && d.shadowSize == 2048 && d.pointLights && d.halos && d.torch > 0.0f);
    dl::LightingSettings bad;
    bad.shadowSize = 3000;
    bad.shadowRadius = std::nanf("");
    bad.shadowStrength = 7.0f;
    bad.exposure = -3.0f;
    bad.knee = 1.5f;
    bad.torch = 1.0e9f;
    bad.torchPool = 0.0f;
    bad.haloCore = -2.0f;
    const dl::LightingSettings fixed = dl::Sanitize(bad);
    CHECK(fixed.shadowSize == 2048 && fixed.shadowRadius == d.shadowRadius && fixed.shadowStrength == 1.0f &&
          fixed.exposure == 0.1f);
    CHECK(fixed.knee == 0.98f && fixed.torch == 8.0f && fixed.torchPool == 1.0f && fixed.haloCore == 0.02f);
    CHECK(dl::LightingShadowSize(0) == 2048 && dl::LightingShadowSize(-5) == 2048 &&
          dl::LightingShadowSize(100) == 512 && dl::LightingShadowSize(512) == 512 &&
          dl::LightingShadowSize(1500) == 1024 && dl::LightingShadowSize(4096) == 4096 &&
          dl::LightingShadowSize(99999) == 4096);
    dl::Config c;
    c.ParseString("[lighting]\nshadows = false\nshadow_size = 1024\ntorch = 2.5   # a brighter pool\nexposure = "
                  "1.2\nhalos = off\nknee = abc\n");
    const dl::LightingSettings r = dl::ReadLightingSettings(c);
    CHECK(!r.shadows && r.shadowSize == 1024 && r.torch == 2.5f && r.exposure == 1.2f && !r.halos &&
          r.knee == d.knee && r.haloCore == d.haloCore && r.pointLights);
    dl::Config empty;
    const dl::LightingSettings none = dl::ReadLightingSettings(empty);
    CHECK(none.shadows == d.shadows && none.exposure == d.exposure && none.shadowSize == d.shadowSize);
}

// ---- 5. the town

void TestTownLamps()
{
    namespace tn = dl::town;
    const tn::TownData& t = Town();
    int inEvening = 0, inNight = 0, both = 0;
    bool sane = true;
    for (const tn::Lamp& l : t.lamps)
    {
        inEvening += (l.states & dl::scene::kEvening) != 0 ? 1 : 0;
        inNight += (l.states & dl::scene::kStorm) != 0 ? 1 : 0;
        both += l.states == dl::scene::kAllStates ? 1 : 0;
        sane = sane && l.range >= 5.0f && l.range <= 60.0f && l.intensity > 0.0f && l.flicker >= 0.0f &&
               l.flicker <= 0.4f && l.at.y > -10.0f && l.at.y < 80.0f && l.color[0] >= 0.0f && l.color[0] <= 1.0f;
    }
    std::printf("  lamps: %zu; in the evening %d, in the storm night %d, in all four states %d\n", t.lamps.size(), inEvening, inNight, both);
    CHECK(t.lamps.size() > 10 && sane);
    // to point lights: colour linear times strength, the prop states, a halo, a phase of its own
    const std::vector<dl::PointLight> lights = tn::TownLamps(t);
    int windows = 0;
    CHECK(lights.size() == t.lamps.size());
    bool same = true;
    bool phases = false;
    for (std::size_t i = 0; i < lights.size(); ++i)
    {
        const tn::Lamp& l = t.lamps[i];
        const float lin = dl::batch_detail::SrgbToLinear(l.color[1]) * l.intensity;
        const bool day = l.states == dl::scene::kNoon; // the daylight of a room is no lamp: no glow in the air, none of the counts below
        const bool window = !day && l.flicker == 0.0f && l.room == 0; // (the red lamp of the darkroom does not flicker either, and hangs in a room)
        same = same && Near(lights[i].color[1], lin, 1.0e-3f * (1.0f + lin)) && lights[i].states == l.states &&
               lights[i].range == l.range && lights[i].image == (l.room != 0 ? 0.0f : 1.0f) && lights[i].pos[1] == l.at.y && lights[i].halo == (day || l.intensity < tn::kHaloStrength || l.states == dl::scene::kFestival || window ? 0.0f : tn::IsWaysideCandle(lights[i]) ? tn::kCandleHalo : tn::kLampHalo);
        windows += window ? 1 : 0;
        phases = phases || (i > 0 && lights[i].phase != lights[i - 1].phase);
    }
    CHECK(same && phases && windows == 1); // the light that falls out of the radio's window: no flicker, so no glow in the air
    // what the map says of a room: the three lamps of the harbour office, the fire in its stove and all that burns through the storm but the light of that window hang in one, the street lamps of the quay do not
    int office = 0, open = 0, candles = 0;
    bool roomed = true;
    for (const tn::Lamp& l : t.lamps)
    {
        if (l.states == dl::scene::kNoon)
        {
            continue;
        }
        const bool inOffice = l.at.x > -3.0f && l.at.x < 6.2f && l.at.z > -19.6f && l.at.z < -11.1f;
        office += inOffice ? 1 : 0;
        open += l.room == 0 ? 1 : 0;
        const bool wayside = l.room == 0 && (l.states & dl::scene::kStorm) != 0 && l.flicker > 0.0f; // the candle of a shrine (docs/DESIGN.md 6.11)
        candles += wayside ? 1 : 0;
        roomed = roomed && (l.room != 0 || wayside || (!inOffice && ((l.states & dl::scene::kStorm) == 0 || l.flicker == 0.0f)));
        roomed = roomed && (l.room == 0 || l.at.z > -20.0f || l.at.x < -24.0f); // on the quay only the lock keeper's hut has a room (the shops lie behind its fronts)
    }
    CHECK(office == 4 && open > 10 && roomed && candles == 14);
    // what a lamp does on the ground under it, through the shader maths: a warm pool that the shoulder keeps under 1
    const tn::Lamp* street = t.lamps.empty() ? nullptr : &t.lamps.front();
    CHECK(street != nullptr);
    if (street != nullptr)
    {
        const dl::PointLight pl = tn::TownLamps(t)[static_cast<std::size_t>(street - t.lamps.data())];
        const float3 under(street->at.x, street->at.y - 3.4f, street->at.z);
        const LampLight l = LampShade(under, float3(0.0f, 1.0f, 0.0f), float3(0.0f, 1.0f, 0.0f),
                                      float3(street->at.x, street->at.y, street->at.z), pl.range,
                                      float3(pl.color[0], pl.color[1], pl.color[2]), 0.0f, 16.0f);
        const float3 stone(0.3f, 0.3f, 0.3f);
        const float3 shown =
            SoftShoulder(float3(stone.x * l.diffuse.x, stone.y * l.diffuse.y, stone.z * l.diffuse.z), 0.78f);
        CHECK(l.diffuse.x > 1.0f && l.diffuse.x < 2.0f && l.diffuse.x > l.diffuse.y &&
              l.diffuse.y > l.diffuse.z); // warm: red over green over blue
        CHECK(shown.x < 1.0f && shown.x > 0.2f);
    }
}

/// The darkroom of the photo studio, whose red lamp burns in the storm's state (docs/DESIGN.md 5.2).
bool InDarkroom(const float p[3])
{
    return p[0] > -20.5f && p[0] < -15.0f && p[1] > 1.0f && p[1] < 3.6f && p[2] > -19.0f && p[2] < -14.0f;
}

/// The stove on the ground floor of the harbour office and the light before its door.
bool InStove(const float p[3])
{
    return p[0] > 3.8f && p[0] < 4.6f && p[1] > 1.0f && p[1] < 2.0f && p[2] > -14.0f && p[2] < -13.0f;
}

/// What stays lit in the storm: the inside of the church, the darkroom that nobody sees then, the upper room of the harbour office with the dial of its radio, and the fire in the stove under it.
bool StaysLit(const float p[3])
{
    const bool church = p[0] < -34.0f && p[1] > 24.0f;
    const bool radio = p[0] > -3.0f && p[0] < 6.2f && p[1] > 5.0f && p[1] < 9.6f && p[2] > -21.5f && p[2] < -11.1f; // the room, and the light before its window
    return church || radio || InStove(p) || InDarkroom(p);
}

void TestLightsGoOut()
{
    namespace tn = dl::town;
    // the moments: down the island from the summit to the quay, in 0.1 .. 1, one height spread by the draws
    CHECK(Near(dl::OutMoment(60.0f, 0.0f), dl::kOutFirst, 1.0e-6f) && Near(dl::OutMoment(0.0f, 1.0f), 1.0f, 1.0e-6f));
    CHECK(dl::OutMoment(42.0f, 1.0f) < dl::OutMoment(3.0f, 0.0f)); // the last of the summit before the first of the quay
    CHECK(dl::OutMoment(27.0f, 0.5f) < dl::OutMoment(14.0f, 0.5f) && dl::OutMoment(3.0f, 0.2f) < dl::OutMoment(3.0f, 0.8f));
    // what is left of a light: the same number in the shader and in C++, only falling; a set whose lights stay keeps them all
    for (float moment : {dl::kOutBefore, 0.1f, 0.5f, 1.0f, dl::kNeverOut})
    {
        float last = 1.0f;
        for (int i = 0; i <= 100; ++i)
        {
            const float gone = static_cast<float>(i) / 100.0f;
            const float left = dl::LightLeft(moment, gone);
            CHECK(Near(left, ::LightLeft(moment, gone), 1.0e-5f) && left <= last);
            last = left;
        }
        CHECK(dl::LightLeft(moment, dl::kLightsOn) == 1.0f && (last == 0.0f) == (moment <= 1.0f));
    }
    for (const float moment : {dl::kOutBefore, dl::kOutFirst, 1.0f, dl::kNeverOut}) // by day none burns, not even those that stay
    {
        CHECK(dl::LightLeft(moment, dl::kLightsDay) == 0.0f && ::LightLeft(moment, dl::kLightsDay) == 0.0f);
    }
    CHECK(dl::LightLeft(dl::kOutFirst, 0.0f) == 1.0f && dl::LightLeft(dl::kOutBefore, 0.0f) == 0.0f);

    // a light of the festival's stage has its own share, out of the island's way
    for (const float gone : {dl::kLightsOn, 0.0f, 1.0f})
    {
        CHECK(dl::LampLeft(dl::kSailMoment, gone, 0.6f) == 0.6f && ::LampLeft(dl::kSailMoment, gone, 0.6f) == 0.6f);
        CHECK(dl::LampLeft(0.5f, gone, 0.6f) == dl::LightLeft(0.5f, gone) && ::LampLeft(0.5f, gone, 0.6f) == ::LightLeft(0.5f, gone));
    }

    // the lamps of the town: dark from the start are those the map leaves dark on the festival night; at 1 only those that burn
    // through the storm are left: the two of the church and the radio's; the church's candles and the fire in the office's stove burn in the storm alone
    const tn::TownData& t = Town();
    const std::vector<dl::PointLight> lamps = tn::TownLamps(t);
    int dark = 0, stay = 0, storm = 0, candles = 0, sail = 0, shrines = 0, lanes = 0;
    bool right = true;
    for (const dl::PointLight& l : lamps)
    {
        if (l.out == dl::kSailMoment)
        {
            ++sail; // the lamp behind the sail, that of its lanterns and that of the boats of the public
            continue;
        }
        if (dl::IsDaylight(l))
        {
            continue;
        }
        const bool inStorm = (l.states & dl::scene::kStorm) != 0u;
        dark += dl::LightLeft(l.out, 0.0f) == 0.0f ? 1 : 0;
        stay += dl::LightLeft(l.out, 1.0f) > 0.0f ? 1 : 0;
        storm += inStorm ? 1 : 0;
        const bool candle = l.states == dl::scene::kStorm;
        candles += candle ? 1 : 0;
        right = right && (candle || (dl::LightLeft(l.out, 0.0f) == 1.0f) == ((l.states & dl::scene::kFestival) != 0u));
        // the wayside shrines (docs/DESIGN.md 6.11): four burn in every state, go out with the island at eight and are lit anew in the storm, ten are lit in the storm alone
        const bool shrine = tn::IsWaysideCandle(l);
        const bool anew = shrine && !candle;
        shrines += shrine ? 1 : 0;
        lanes += anew ? 1 : 0;
        right = right && (l.out == dl::kNeverOut) == (inStorm && !anew) && (!inStorm || shrine || StaysLit(l.pos));
        right = right && (!shrine || l.halo > 0.0f) && (!anew || (l.out >= dl::kOutFirst && l.out <= 1.0f));
    }
    std::printf("  lights out: %d lamps dark from the start, %d stay, %d burn in the storm, %d of them in it alone, %d shrines\n", dark, stay, storm, candles, shrines);
    CHECK(shrines == 14 && lanes == 4);
    // the red lamp of the darkroom (docs/DESIGN.md 5.2): the one that keeps its hue; it burns in the storm's state alone, so it takes no place in the evening, and it is
    // still there when the island's lights are out, which is how the finale draws the room
    int red = 0;
    for (const dl::PointLight& l : lamps)
    {
        if (LampIsRed(float3(l.color[0], l.color[1], l.color[2])))
        {
            ++red;
            CHECK(l.states == dl::scene::kStorm && dl::LightLeft(l.out, 1.0f) == 1.0f);
            // the two who stand in the room (data/ending.tsv) are wholly in its light, and who stands on the quay before the studio is not at all
            const auto in = [&l](float x, float y, float z) {
                return InRedRoom(std::hypot(x - l.pos[0], y - l.pos[1], z - l.pos[2]), l.range);
            };
            CHECK(in(-18.561f, 1.05f, -16.644f) == 1.0f && in(-18.561f, 2.6f, -16.644f) == 1.0f && in(-19.267f, 1.05f, -16.174f) == 1.0f);
            CHECK(in(-18.5f, 1.0f, -23.2f) == 0.0f && in(-18.5f, 2.5f, -23.2f) == 0.0f);
        }
    }
    CHECK(red == 1 && sail == 3);
    // dark from the start: three lamps of the quay, the mason's lantern, the one Suzu practises by and those of the five shops
    CHECK(right && dark <= 10 && stay == storm - lanes && storm == 3 + lanes + candles && candles > shrines - lanes);
    // the choice of a frame and the halos follow it
    if (lamps.size() < 2)
    {
        return; // no town: the checks above have failed
    }
    const dl::PointLight& quay = lamps[1];
    const float eye[3] = {quay.pos[0], quay.pos[1], quay.pos[2]};
    dl::LampBatch all, less, none;
    dl::SelectLamps(lamps, {}, 0, eye, 1.0f, 1.0f, 0.0f, all);
    dl::SelectLamps(lamps, {}, 0, eye, 1.0f, 1.0f, 0.0f, less, 0.85f);
    dl::SelectLamps(lamps, {}, 0, eye, 1.0f, 1.0f, 0.0f, none, 1.0f);
    // what is left of a lamp stands beside its colour, for its image in the water; no torch among the lamps of the town
    CHECK(all.color[0][3] == 1.0f && all.moving == 0 && none.count > 0);
    CHECK(all.count > less.count && less.count > none.count);
    for (int i = 0; i < none.count; ++i)
    {
        CHECK(StaysLit(none.pos[i]));
    }
    // the image on the water: none of a lamp in a room, which would shine through its walls once the lights before it are out
    for (int i = 0; i < none.count; ++i)
    {
        CHECK(!StaysLit(none.pos[i]) || none.color[i][3] == 0.0f);
    }
    std::vector<dl::PointLight> torch;
    tn::TorchLamp({quay.pos[0], quay.pos[1], quay.pos[2]}, torch);
    dl::LampBatch carried;
    dl::SelectLamps({}, torch, dl::scene::kStateStorm, eye, 1.0f, 1.0f, 0.0f, carried);
    CHECK(carried.count == 1 && carried.color[0][3] == 1.0f); // the torch is in the open and keeps its image
    // a figure's own lamps: every lamp that reaches a point of its ball is there, in the order of the picture, and far ones are not
    dl::SelectLamps(lamps, torch, dl::scene::kStateEvening, eye, 1.0f, 1.0f, 0.0f, all);
    const dl::LampBatch own = dl::LampsNear(all, eye, 2.2f, 0.45f, 0.0f);
    CHECK(own.count > 0 && own.count < all.count && own.torch == all.torch && own.moving <= all.moving);
    int next = 0;
    for (int i = 0; i < all.count; ++i)
    {
        const float* pos = all.pos[i];
        const bool taken = next < own.count && std::equal(pos, pos + 4, own.pos[next]) && std::equal(all.color[i], all.color[i] + 4, own.color[next]);
        const float away = std::hypot(pos[0] - eye[0], pos[1] - eye[1], pos[2] - eye[2]);
        CHECK(taken == (away - 2.2f < 0.45f * pos[3]));
        next += taken ? 1 : 0;
    }
    CHECK(next == own.count);
    CHECK(dl::LampsNear(all, eye, 1000.0f, 1.0f, 0.0f).count == all.count);
    static dl::scene::SceneObject table[200];
    const float off[3] = {quay.pos[0], quay.pos[1] + quay.halo, quay.pos[2]}; // (an eye in the lamp sees no halo of it)
    CHECK(tn::AddHalos({quay}, off, 0.1f, 0.0f, table, 0, 200) == 1);
    CHECK(dl::HaloGlow(table[0], 1.0f, 0.0f) > 0.0f && dl::HaloGlow(table[0], 1.0f, 1.0f) == 0.0f); // its glow leaves with it
    CHECK(dl::HaloGlow(table[0], 1.0f, dl::kLightsOn) > 0.0f);

    // the baked town: the glass of a lamp shines in the storm only when it never goes out; the church's windows and the one over the radio never go
    // out, the others all do; nothing that shines is left without a moment
    dl::BatchMesh mesh = t.Bake(tn::TownData::kBase);
    tn::TimeLights(mesh, lamps);
    int glass = 0, church = 0, windows = 0, signal = 0, wrong = 0, candleGlass = 0;
    for (const dl::BatchVertex& v : mesh.vertices)
    {
        const bool never = v.params[2] == dl::kNeverOut;
        if (v.params[0] == dl::scene::kMatLamp)
        {
            ++glass;
            const auto own = std::find_if(lamps.begin(), lamps.end(), [&](const dl::PointLight& l) {
                return tn::IsWaysideCandle(l) && std::hypot(l.pos[0] - v.position[0], l.pos[1] - v.position[1], l.pos[2] - v.position[2]) < tn::kCandleReach;
            });
            if (own != lamps.end()) // the glass of a shrine's candle: lit in the storm, and before it where the candle is
            {
                ++candleGlass;
                wrong += v.colorB[3] <= 0.0f || (own->states == dl::scene::kStorm) != (v.params[3] == 0.0f) ? 1 : 0;
                continue;
            }
            wrong += v.colorB[3] > 0.0f && !never ? 1 : 0;
            const bool ofSignal = v.position[0] < -26.0f && v.position[0] > -28.0f && v.position[1] > 10.0f && v.position[2] < -28.0f; // red over the sea gate (DESIGN 7.13)
            signal += ofSignal && never && v.colorB[3] > 0.0f && v.colorB[0] > 10.0f * v.colorB[1] ? 1 : 0;
            wrong += never && !(v.position[0] < -34.0f || InDarkroom(v.position) || ofSignal) ? 1 : 0; // the church and the red lamp: no lantern of the office keeps its light
        }
        else if (dl::scene::IsGlassCode(v.params[0]))
        {
            ++windows;
            church += never ? 1 : 0;
            wrong += never && !(StaysLit(v.position) && v.params[1] == 0.0f) ? 1 : 0;
            wrong += !never && v.params[2] > 1.0f ? 1 : 0;
        }
        else
        {
            wrong += v.params[3] > 0.0f || v.colorB[3] > 0.0f ? 1 : 0;
        }
    }
    std::printf("  lights out: %d vertices of the glass of lamps, %d of windows, %d of them stay\n", glass, windows, church);
    CHECK(signal > 0 && candleGlass >= 14 * 12);
    // the fire in the stove of the office stands in the batch of the storm alone, and burns while the lamp over the desk beside it is out
    dl::BatchMesh stormMesh = t.Bake(dl::scene::kStateStorm);
    tn::TimeLights(stormMesh, lamps);
    int fire = 0, fireOut = 0;
    for (const dl::BatchVertex& v : stormMesh.vertices)
    {
        const bool lit = v.params[0] == dl::scene::kMatLamp && InStove(v.position);
        fire += lit ? 1 : 0;
        fireOut += lit && !(v.params[2] == dl::kNeverOut && v.colorB[3] > 0.0f) ? 1 : 0;
    }
    CHECK(fire > 0 && fireOut == 0);
    CHECK(wrong == 0 && glass > 100 && church > 100 && windows > 4 * church);
}

/// The lights of the boats at sea (AddBoatLights): all burn at 0 and none at 1, where the dark hulls are left; they only ever go out, and each lies over the sea, before the
/// harbour's mole and inside the far plane from the heights of the town.
void TestBoatLights()
{
    namespace tn = dl::town;
    static dl::scene::SceneObject table[64];
    const float eye[3] = {-22.0f, 34.0f, -26.0f};
    const int each = tn::kBoatParts;
    const int all = static_cast<int>(std::size(tn::kBoatLights)) * each;
    CHECK(tn::AddBoatLights(0.0f, 1.0f, eye, table, 2, 64) == 2 + all);
    const int dark = static_cast<int>(std::size(tn::kBoatLights)) * tn::kBoatWood;
    CHECK(tn::AddBoatLights(1.0f, 1.0f, eye, table, 2, 64) == 2 + dark);
    CHECK(tn::AddBoatLights(0.0f, 1.0f, eye, table, 2, 2 + all - 1) == 2 + all - each); // a full table: the last boat is left out whole
    int before = all;
    bool falling = true;
    for (int k = 0; k <= 50; ++k)
    {
        const int now = tn::AddBoatLights(0.02f * static_cast<float>(k), 1.0f, eye, table, 0, 64);
        falling = falling && now <= before && before - now <= each - tn::kBoatWood; // one after the other
        before = now;
    }
    CHECK(falling);
    bool placed = true;
    for (const tn::BoatLight& boat : tn::kBoatLights)
    {
        placed = placed && boat.at.y > 2.0f && boat.at.z < -120.0f && std::hypot(boat.at.x - eye[0], boat.at.z - eye[2]) < tn::kViewDistance - 20.0f;
    }
    CHECK(placed);
}

/// The lantern of the lighthouse (AddLantern): dark adds nothing; lit, its rings of light lie on the glass the town draws there; the panes and the halo are for an eye outside; a full table is left as it is.
void TestLantern()
{
    namespace tn = dl::town;
    static dl::scene::SceneObject table[32];
    const float quay[3] = {5.0f, 3.0f, -30.0f};
    const float gallery[3] = {tn::kLanternAt.x - 3.2f, tn::kLanternAt.y, tn::kLanternAt.z};
    // lit by a beat, and in the evening by its keeper; dark at noon and in the night that is explored
    CHECK(tn::LanternBurns(true, dl::scene::kFestivalNight) && !tn::LanternBurns(false, dl::scene::kFestivalNight));
    CHECK(tn::LanternBurns(false, dl::scene::SceneryOf(dl::day::Moment::Evening)));
    CHECK(!tn::LanternBurns(false, dl::scene::SceneryOf(dl::day::Moment::Noon)) && !tn::LanternBurns(false, dl::scene::SceneryOf(dl::day::Moment::Night)));
    CHECK(tn::AddLantern(false, quay, table, 3, 32) == 3);
    CHECK(tn::AddGroundLamp({14.0f, 8.3f, -7.0f}, table, 3, 11) == 11 && tn::AddGroundLamp({}, table, 4, 11) == 4); // all of the father's lamp or nothing
    CHECK(table[3].position[1] - 0.5f * table[3].scale[1] == 8.3f && table[4].glow > 0.0f);                      // it stands on the ground, and its glass glows
    constexpr int kLens = tn::kLensRings;
    // near and far the same lights; on the gallery the glow in the air is small and weak, from the quay it is wide
    CHECK(tn::AddLantern(true, gallery, table, 3, 32) == 5 + kLens);
    const dl::scene::SceneObject beside = table[4 + kLens];
    CHECK(tn::AddLantern(true, quay, table, 3, 32) == 5 + kLens);
    CHECK(beside.scale[0] < 0.6f * table[4 + kLens].scale[0] && beside.glow < 0.5f * table[4 + kLens].glow);
    CHECK(table[6].glow > table[5].glow && table[5].glow > table[4].glow && table[4].glow > table[3].glow && table[6].glow > table[7].glow); // the lens is brightest in its middle
    CHECK(table[3 + kLens + 1].checker == dl::scene::kMatHaloOver);
    CHECK(tn::AddLantern(true, quay, table, 3, 4 + kLens) == 3);
    // in the storm of the ending: layers, each wider and weaker than the one before, and nothing that covers the sky
    CHECK(tn::AddLantern(true, quay, table, 3, 32, true) == 4 + kLens + tn::kStormGlows);
    CHECK(tn::AddLantern(true, quay, table, 3, 5 + kLens, true) == 3);
    for (int k = 4 + kLens; k < 4 + kLens + tn::kStormGlows; ++k)
    {
        CHECK(table[k].checker == dl::scene::kMatHalo);
    }

    // the panes: there with the lamp dark or lit, from the low wall to a head over the doors, round the lens; a full table is left as it is
    CHECK(tn::AddPanes(true, gallery, table, 3, 32) == 4 && table[3].glow == 1.0f); // clear beside the lens
    CHECK(tn::AddPanes(true, quay, table, 3, 32) == 4 && table[3].glow == 2.0f);    // full of light from the town
    CHECK(tn::AddPanes(false, quay, table, 3, 32) == 4 && table[3].glow == 1.0f && tn::AddPanes(true, quay, table, 3, 3) == 3);
    CHECK(table[3].checker == dl::scene::kMatPane && dl::scene::IsHalo(table[3].checker));
    CHECK(tn::kPaneFoot + tn::kPaneDoor < tn::kPaneHead);

    // the drawn lens: the glass of the art round the axis of the tower at the height of each ring, inside the light and close under it
    const tn::TownData& t = Town();
    int found = 0;
    for (const tn::LensRing& ring : tn::kLens)
    {
        float widest = 0.0f;
        for (const tn::ArtMesh& m : t.art)
        {
            const std::string& name = t.materials[m.material].name; // the belt is glass, the prisms are trim; the brass between them is iron
            if (name.find("glass") == std::string::npos && name.find("trim") == std::string::npos)
            {
                continue;
            }
            for (const tn::ArtVertex& v : m.vertices)
            {
                const float r = std::hypot(v.position.x - tn::kLanternAt.x, v.position.z - tn::kLanternAt.z);
                if (v.position.y > ring.foot && v.position.y < ring.head && r < 1.0f)
                {
                    widest = std::max(widest, r);
                }
            }
        }
        found += widest > 0.0f && ring.radius >= widest && ring.radius - widest < 0.05f ? 1 : 0;
    }
    std::printf("  lantern: %d of %d rings of light lie on the drawn lens\n", found, tn::kLensRings);
    CHECK(found == tn::kLensRings);
}

void TestHalos()
{
    namespace tn = dl::town;
    const tn::TownData& t = Town();
    const std::vector<dl::PointLight> lamps = tn::TownLamps(t);
    CHECK(!lamps.empty());
    if (lamps.empty())
    {
        return;
    }
    dl::scene::SceneObject table[200] = {};
    // the lamps of the town, all of them drawn together round the traveller, and the torch: the torch is among the chosen,
    // and while the town has fewer lamps than there are places nothing is left out
    {
        std::vector<dl::PointLight> close = lamps;
        for (dl::PointLight& l : close)
        {
            l.pos[0] = 1.0f;
            l.pos[1] = 2.0f;
            l.pos[2] = 0.0f;
            l.states = dl::scene::kAllStates;
        }
        std::vector<dl::PointLight> torch;
        tn::TorchLamp(dl::Vec3{0.3f, 1.3f, 0.2f}, torch);
        const float at[3] = {0.0f, 1.7f, 0.0f};
        dl::LampBatch chosen;
        dl::SelectLamps(close, torch, 1, at, 1.0f, 1.0f, 0.0f, chosen);
        bool lit = false;
        for (int i = 0; i < chosen.count; ++i)
        {
            lit = lit || chosen.pos[i][1] == torch[0].pos[1];
        }
        CHECK(lit && chosen.count == std::min(static_cast<int>(close.size()) + 1, dl::kMaxLamps));
        // the lamps that shine together in a state (at noon the daylight of the rooms alone), the torch in the storm: one over the cap and one is left out
        for (unsigned int bit = 1u; bit <= dl::scene::kAllStates; bit <<= 1)
        {
            int together = (torch[0].states & bit) != 0u ? 1 : 0;
            for (const dl::PointLight& l : lamps)
            {
                together += (l.states & bit) != 0u && (bit != dl::scene::kNoon || dl::IsDaylight(l)) ? 1 : 0;
            }
            CHECK(together <= dl::kMaxLamps);
        }
    }
    // near the first lamp of the quay: one halo for each lamp within reach, in the states the lamp shines in
    const dl::PointLight& first = lamps.front();
    const float eye[3] = {first.pos[0], first.pos[1] + first.halo, first.pos[2]};
    const int n = tn::AddHalos(lamps, eye, 0.1f, 0.0f, table, 0, 200);
    CHECK(n > 4 && n <= tn::kMaxHalos);
    bool right = true;
    for (int i = 0; i < n; ++i)
    {
        const dl::scene::SceneObject& o = table[i];
        right = right && o.shape == dl::scene::ShapeKind::Sphere && dl::scene::IsHalo(o.checker) &&
                !dl::scene::IsSea(o.checker) && o.glow >= 0.0f && o.scale[0] > 1.0f &&
                o.shineStrength == 0.1f && // the core of the glow, read by the shader
                o.states != 0u && o.colorSrgb[0] <= 1.0f && o.colorSrgb[0] >= 0.0f;
    }
    CHECK(right);
    CHECK(table[0].states == first.states && table[0].shininess == first.out);
    // an eye that comes to the lamp loses its halo before it stands in it, and loses it without a jump
    CHECK(tn::HaloNear(2.4f, 2.4f) == 1.0f && tn::HaloNear(80.0f, 2.4f) == 1.0f && tn::HaloNear(1.2f, 2.4f) == 0.0f && tn::HaloNear(0.0f, 2.4f) == 0.0f);
    CHECK(Near(tn::HaloNear(1.8f, 2.4f), 0.5f, 1.0e-5f) && tn::HaloNear(1.0f, 0.0f) == 0.0f);
    dl::scene::SceneObject inside[1] = {};
    CHECK(tn::AddHalos({first}, first.pos, 0.1f, 0.0f, inside, 0, 1) == 1 && inside[0].glow == 0.0f);
    // the strength is that of the picture's set of light (HaloGlow): twice the halo, twice the glow; 0 or less: not drawn
    const float glow = dl::HaloGlow(table[0], 1.0f, dl::kLightsOn);
    CHECK(glow > 0.0f && Near(dl::HaloGlow(table[0], 2.0f, dl::kLightsOn), 2.0f * glow, 1.0e-5f));
    CHECK(dl::HaloGlow(table[0], 0.0f, dl::kLightsOn) == 0.0f && dl::HaloGlow(table[0], -1.0f, dl::kLightsOn) == 0.0f);
    CHECK(std::fabs(table[0].position[0] - first.pos[0]) < 1.0f); // the nearest first
    // a full table keeps what it has; far away: none
    CHECK(tn::AddHalos(lamps, eye, 0.1f, 0.0f, table, 0, 3) == 3);
    CHECK(tn::AddHalos(lamps, eye, 0.1f, 0.0f, table, 5, 5) == 5 && tn::AddHalos(lamps, eye, 0.1f, 0.0f, nullptr, 0, 5) == 0);
    const float far[3] = {1000.0f, 0.0f, 1000.0f};
    CHECK(tn::AddHalos(lamps, far, 0.1f, 0.0f, table, 0, 200) == 0);
    // the halo of a lamp that flickers follows it
    dl::PointLight flame = lamps.front();
    flame.flicker = 0.2f;
    flame.states = dl::scene::kAllStates;
    const std::vector<dl::PointLight> one = {flame};
    float lo = 100.0f, hi = 0.0f;
    for (float s = 0.0f; s < 20.0f; s += 0.1f)
    {
        tn::AddHalos(one, eye, 0.1f, s, table, 0, 200);
        lo = std::min(lo, table[0].glow);
        hi = std::max(hi, table[0].glow);
    }
    CHECK(hi - lo > 0.1f);
}

/// A storm on its way (MixLightingSets): the ends, the middle, and what must not slide.
// The sun of noon through the windows of the rooms (shaders/lighting.hlsli WindowSun): on the floor behind each there is a patch of light with the shadow of its
// bars, none under the sill, on the next floor or in the street, and the edge is softer deep in the room.
void TestWindowSun()
{
    namespace tn = dl::town;
    const tn::TownData& t = Town();
    CHECK(t.sunWindows.size() == 8);
    int lit = 0;
    for (const tn::SunWindow& w : t.sunWindows)
    {
        const float4 at(w.at.x, w.at.y, w.at.z, w.high);
        const float4 along(w.along.x, w.along.y, w.along.z, w.depth);
        const auto sun = [&](float across, float deep, float up) { return WindowSun(float3(w.at.x + across, w.at.y + up, w.at.z + deep), at, along); }; // (all of them look south)
        const float floor = -w.high - 0.9f;
        float most = 0.0f, least = 1.0f;
        for (float deep = 0.0f; deep < w.depth; deep += 0.02f)
        {
            const float here = sun(WINDOW_SUN_ASKEW * deep + 0.5f * w.along.x, deep, floor).x;
            most = std::max(most, here);
            if (-floor > WINDOW_SUN_STEEP * deep - 0.5f * w.high && -floor < WINDOW_SUN_STEEP * deep + 0.5f * w.high)
            {
                least = std::min(least, here); // across the middle of the patch, where the bars lie
            }
        }
        lit += most > 0.99f && least < 0.8f ? 1 : 0;
        CHECK(sun(0.0f, 0.2f, floor).x == 0.0f && sun(0.0f, 0.2f, floor).y == 1.0f && sun(0.0f, -0.1f, 0.0f).y == 0.0f && sun(0.0f, 1.0f, -w.high - 3.0f).y == 0.0f);
    }
    std::printf("  the sun in the rooms: %d of %zu windows throw a patch with the shadow of their bars\n", lit, t.sunWindows.size());
    CHECK(lit == static_cast<int>(t.sunWindows.size()));
}

// What stands in the sun of those windows throws its shadow (BoxShade), and a person one before a lamp (BodyShade).
void TestThingsInTheLight()
{
    CHECK(Town().sunThings.size() == 9);
    const float3 toward(-WINDOW_SUN_ASKEW, WINDOW_SUN_STEEP, -1.0f); // from the floor back to a window in the south
    const float3 low(-0.7f, 0.6f, -0.4f);
    const float3 high(0.7f, 0.74f, 0.4f); // the top of a table
    const float away = 0.67f / WINDOW_SUN_STEEP;
    CHECK(BoxShade(float3(WINDOW_SUN_ASKEW * away, 0.0f, away), toward, low, high) == 0.0f); // its shadow lies behind it, aslant
    CHECK(BoxShade(float3(0.0f, 0.0f, 0.0f), toward, low, high) == 1.0f);                    // and the sun comes in under it
    CHECK(BoxShade(float3(0.0f, 0.75f, 0.0f), toward, low, high) == 1.0f);                   // on the top itself
    CHECK(BoxShade(float3(0.0f, 0.0f, -2.0f), toward, low, high) == 1.0f);                   // before it

    const float3 lamp(0.0f, 3.0f, 0.0f);
    const float3 feet(3.0f, 0.0f, 0.0f);
    const float behind = BodyShade(float3(3.6f, 0.0f, 0.0f), lamp, feet);
    CHECK(behind < 0.45f && behind >= 1.0f - BODY_SHADE);
    CHECK(BodyShade(float3(2.4f, 0.0f, 0.0f), lamp, feet) == 1.0f && BodyShade(float3(3.6f, 0.0f, 1.2f), lamp, feet) == 1.0f); // toward the lamp and aside of her
    CHECK(BodyShade(float3(11.0f, 0.0f, 0.0f), lamp, feet) == 1.0f); // the ray passes over her head: the shadow ends
    CHECK(BodyShade(float3(3.6f, -3.0f, 0.0f), float3(0.0f, -1.0f, 0.0f), feet) == 1.0f); // a lamp on the quay under the terrace she stands on
    CHECK(LampCap(-1.0f) == 1.0f && LampCap(0.0f) == 1.0f && LampCap(1.0f) == LAMP_CAP);
    for (const float moment : {0.0f, 1.0f})
    {
        for (const float gloss : {0.0f, 0.3f, 0.6f})
        {
            const float alpha = GlossAlpha(moment, gloss);
            CHECK(std::fabs(GlossOfAlpha(alpha) - gloss) < 1.0e-6f && saturate(alpha) == moment);
        }
    }
}

void TestStormComes()
{
    dl::LightingSet clear;
    dl::LightingSet storm;
    clear.swell[1] = 14.0f;
    storm.swell[1] = 32.0f;
    clear.wind = 70.0f;
    storm.wind = 90.0f;
    storm.toLight[0] = 1.0f;
    storm.rain = 1.0f;
    storm.windows = 0.0f;
    clear.windows = 0.25f;
    const dl::LightingSet half = dl::MixLightingSets(clear, storm, 0.5f);
    CHECK(half.rain == 0.5f && half.windows == 0.125f);
    CHECK(dl::MixLightingSets(clear, storm, 0.0f).rain == 0.0f && dl::MixLightingSets(clear, storm, 1.0f).rain == 1.0f);
    CHECK(half.swell[1] == 14.0f && half.wind == 70.0f && half.toLight[0] == 0.0f);
}

} // namespace

int main()
{
    TestAttenuation();
    TestLampShade();
    TestShoulder();
    TestSmallThings();
    TestFog();
    TestLampFadeAndFlicker();
    TestSelect();
    TestTorch();
    TestShadowFit();
    TestShadowTent();
    TestShadowChain();
    TestShadowGrazing();
    TestSettings();
    TestTownLamps();
    TestLightsGoOut();
    TestHalos();
    TestWindowSun();
    TestThingsInTheLight();
    TestLantern();
    TestStormComes();
    TestBoatLights();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
