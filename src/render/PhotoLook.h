// PhotoLook.h - the numbers of a live photo's grade (docs/DESIGN.md 12.1; shaders/photo.hlsl): the look of an instant
// photo from [photo] of the config, and the registers the grade pass reads.
// Why:   the look is four numbers to tune by eye (shaders/photo.hlsli says what each does), so they live in the config
//        and are read again with F5; the grade of the photo's moment is the one the screen uses (render/Grade.h), so
//        a photo of the evening is graded as the evening is.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_photo.cpp).
#pragma once

#include "core/Config.h"
#include "render/Grade.h"

#include "render/LightingSet.h"

#include <algorithm>

namespace dl
{

/// [photo] of the config (shaders/photo.hlsli, struct PhotoLook).
struct PhotoLookSettings
{
    float lift = 0.02f;       ///< the print's black, linear (0.02 is about 39 of 255 on the screen)
    float saturation = 0.85f; ///< of the colour after the moment's grade
    float warmth = 0.06f;     ///< the light toward amber and the dark toward cyan
    float vignette = 0.3f;    ///< the part of its light a corner loses
};

/// [photo], each number held to its range (shaders/photo.hlsli); a key not written keeps the value above.
inline PhotoLookSettings ReadPhotoLook(const Config& config)
{
    const PhotoLookSettings d;
    const auto read = [&config](const char* key, float fallback, float most)
    { return std::clamp(config.GetFloat("photo", key, fallback), 0.0f, most); };
    return {read("lift", d.lift, 0.2f), read("saturation", d.saturation, 1.0f), read("warmth", d.warmth, 0.3f),
            read("vignette", d.vignette, 1.0f)};
}

/// What the grade of a photo reads (cbuffer Photo of shaders/photo.hlsl, three registers of four floats).
struct PhotoConstants
{
    float grade[2][4]; ///< the photo's moment: (exposure, knee, contrast, saturation), (0, highlight, dither, black level)
    float look[4];     ///< (lift, saturation, warmth, vignette)
};
static_assert(sizeof(PhotoConstants) == 48, "cbuffer Photo of shaders/photo.hlsl is 3 registers of 16 bytes");

/// The registers of a photo graded as the first picture of `grade` (its rows 0 .. 1, render/Grade.h), with `look`.
/// The screen's vignette is left out (0): the photo's own stands in for it.
inline PhotoConstants PhotoConstantsOf(const GradeConstants& grade, const PhotoLookSettings& look)
{
    PhotoConstants c{};
    for (int i = 0; i < 4; ++i)
    {
        c.grade[0][i] = grade.moment[0][i];
    }
    c.grade[1][1] = grade.moment[1][1];
    c.grade[1][2] = grade.screen[0]; // the screen's dither: the photo is eight bits too
    c.grade[1][3] = grade.moment[1][3];
    c.look[0] = look.lift;
    c.look[1] = look.saturation;
    c.look[2] = look.warmth;
    c.look[3] = look.vignette;
    return c;
}

/// The registers of a photo of the moment whose light is `moment` (the set of noon or of the evening, as the photo was
/// taken: DESIGN 3.13), graded as the screen grades that moment. The photo's own moment is given: the screen's two
/// pictures may show other moments (the storm night) while the photo is drawn.
inline PhotoConstants MakePhotoConstants(const LightingSettings& lighting, const LightingSet& moment,
                                         const PhotoLookSettings& look)
{
    return PhotoConstantsOf(MakeGrade(lighting, moment, moment, false), look);
}

} // namespace dl
