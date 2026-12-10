// BloomSettings.h - every number of the bloom (docs/DESIGN.md 6.10): what the config file [bloom] says, and the
// registers that the passes of the bloom and the grade read (cbuffer Bloom of shaders/post.hlsl).
// Why:       a soft glow round what is brighter than a threshold (the lamps, the lantern, lit windows, the low sun, the
//            moon's glints on wet stone) is part of the dreamy, open look of the references. It is found in the float
//            picture before the grade (render/ModelsPost.cpp), so a pale wall in the sun does not glow.
// Rules:     a value that makes no sense is pulled into a range that works (Sanitize); a missing key keeps the default.
//            The plain view (key L) has no bloom. F5 reloads the numbers.
// UNITS:     the threshold is light after the exposure (1 = what the shoulder bends toward white); the rest are
//            amounts 0 .. 1 except the strength.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_style.cpp, TestBloom).
#pragma once

#include "core/Config.h"

#include <algorithm>
#include <cmath>

namespace dl
{

struct BloomSettings
{
    float strength = 0.6f;    ///< 0 .. 2: how much of the glow is added to the picture (0: no bloom)
    float thresholdA = 0.7f;  ///< 0 .. 8: the luminance (after the exposure) at which a pixel of A starts to glow
    float thresholdB = 0.15f; ///< 0 .. 8: the same in B (a dark picture: its lamps are less bright than the sky of A)
    float knee = 0.5f;        ///< 0 .. 1: the soft start below the threshold, as a part of it (0: a hard cut)
    float radius = 0.75f;     ///< 0 .. 1: how much the wide levels of the chain add: how far the glow reaches
    float tint = 0.25f;       ///< 0 .. 1: how far the glow is pulled toward the hue of the moment's light
};

/// The levels of the chain: each half the size of the one before, from half the screen (1/2 .. 1/32).
constexpr int kBloomLevels = 5;

inline float BloomClamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

inline BloomSettings Sanitize(const BloomSettings& in)
{
    const BloomSettings d{};
    BloomSettings s;
    s.strength = BloomClamp(in.strength, 0.0f, 2.0f, d.strength);
    s.thresholdA = BloomClamp(in.thresholdA, 0.0f, 8.0f, d.thresholdA);
    s.thresholdB = BloomClamp(in.thresholdB, 0.0f, 8.0f, d.thresholdB);
    s.knee = BloomClamp(in.knee, 0.0f, 1.0f, d.knee);
    s.radius = BloomClamp(in.radius, 0.0f, 1.0f, d.radius);
    s.tint = BloomClamp(in.tint, 0.0f, 1.0f, d.tint);
    return s;
}

inline BloomSettings ReadBloomSettings(const Config& c)
{
    const BloomSettings d{};
    BloomSettings s;
    s.strength = c.GetFloat("bloom", "strength", d.strength);
    s.thresholdA = c.GetFloat("bloom", "threshold_a", d.thresholdA);
    s.thresholdB = c.GetFloat("bloom", "threshold_b", d.thresholdB);
    s.knee = c.GetFloat("bloom", "knee", d.knee);
    s.radius = c.GetFloat("bloom", "radius", d.radius);
    s.tint = c.GetFloat("bloom", "tint", d.tint);
    return Sanitize(s);
}

/// What the passes of the bloom and the grade read (cbuffer Bloom of shaders/post.hlsl, four registers).
struct BloomConstants
{
    float shape[4]; ///< x: threshold of A, y: of B, z: radius, w: exposure
    float add[4];   ///< x: the strength over the sum of the levels' weights (0: off), y: tint, z: knee, w: unused
    float hueA[4];  ///< rgb: the hue of the light of A with a luminance of 1
    float hueB[4];  ///< rgb: the same for B
};
static_assert(sizeof(BloomConstants) == 64, "cbuffer Bloom of shaders/post.hlsl is 4 registers of 16 bytes");

/// A colour scaled to a luminance of 1 (its hue alone); white for black.
inline void BloomHue(const float rgb[3], float out[4])
{
    const float luminance = 0.2126f * rgb[0] + 0.7152f * rgb[1] + 0.0722f * rgb[2];
    for (int i = 0; i < 3; ++i)
    {
        out[i] = luminance > 1.0e-4f ? rgb[i] / luminance : 1.0f;
    }
    out[3] = 0.0f;
}

/// The registers. `plain`: the debug view "plain" of the key L (no bloom). `exposure`: of [lighting]. `lightA`,
/// `lightB`: the colour of the sun of A and the moon of B (their hue is the moment's).
inline BloomConstants MakeBloom(const BloomSettings& in, bool plain, float exposure, const float lightA[3],
                                const float lightB[3])
{
    const BloomSettings s = Sanitize(in);
    BloomConstants c{};
    c.shape[0] = s.thresholdA;
    c.shape[1] = s.thresholdB;
    c.shape[2] = s.radius;
    c.shape[3] = exposure;
    // the upsampling adds each level to the one above with the weight `radius`: the half level ends as the sum of
    // 1 + r + r^2 + ... of the levels; dividing by it keeps the strength the same whatever the radius
    float sum = 0.0f;
    float weight = 1.0f;
    for (int i = 0; i < kBloomLevels; ++i)
    {
        sum += weight;
        weight *= s.radius;
    }
    c.add[0] = plain ? 0.0f : s.strength / sum;
    c.add[1] = s.tint;
    c.add[2] = s.knee;
    BloomHue(lightA, c.hueA);
    BloomHue(lightB, c.hueB);
    return c;
}

} // namespace dl
