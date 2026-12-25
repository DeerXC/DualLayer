// QualitySettings.h - [render] quality of the config: what a weak computer draws less of (docs/DESIGN.md 11).
//   high   the numbers of [render] as they stand
//   low    the picture at kLowScale of the window's width and height (half of its pixels), at most kLowSamples samples a pixel, at
//          most kLowGrass of the grass, no town mirrored in the wet ground, no depth of field. A number of [render] that is lower already stays.
// The interface is drawn over the enlarged picture at the window's own size, so its text stays sharp.
// Plain C++, no Direct3D: tested without a window (tests/test_quality.cpp).
#pragma once

#include "core/Config.h"

#include <algorithm>
#include <cmath>
#include <string>

namespace dl
{

inline constexpr float kLowScale = 0.7071f; ///< TUNE: 0.5 .. 1; WHY not 0.5: a quarter of the pixels blurs the faces
inline constexpr int kLowSamples = 2;
inline constexpr float kLowGrass = 0.5f;

struct QualitySettings
{
    float scale = 1.0f;    ///< of the window's width and height: the size of the picture before the grade
    int samples = 4;       ///< a pixel ([render] msaa)
    float grass = 1.0f;    ///< 0 .. 1 ([render] grass_quality)
    bool wetMirror = true; ///< the town mirrored in the wet ground (Models::DrawWetGround); its film keeps the sky without it
    bool depthOfField = true; ///< the soft background of close views (Models::SetFocus)
};

/// A `quality` that is neither word counts as high.
inline QualitySettings ReadQuality(const Config& config)
{
    QualitySettings q;
    q.samples = config.GetInt("render", "msaa", q.samples);
    q.grass = config.GetFloat("render", "grass_quality", q.grass);
    if (config.GetString("render", "quality", "high") == "low")
    {
        q.scale = kLowScale;
        q.samples = std::min(q.samples, kLowSamples);
        q.grass = std::min(q.grass, kLowGrass);
        q.wetMirror = false;
        q.depthOfField = false;
    }
    return q;
}

/// The pixels of the picture along a side of the window that is `pixels` long: at least 1.
inline float ScaledPixels(float pixels, float scale)
{
    return std::max(1.0f, std::floor(pixels * scale + 0.5f));
}

} // namespace dl
