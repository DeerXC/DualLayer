// Grade.h - the registers of the last pass of the picture (shaders/post.hlsl, docs/DESIGN.md 6.10): the grade of A and
// the grade of B, made from [lighting].
// Why:       the scene is drawn into a float picture before the grade, and one pass grades it onto the screen. Which
//            grade a pixel takes is written in its alpha (the circle of the lantern draws A inside B), so the pass
//            carries both.
// Rules:     the same numbers that the model shader used to read from cbuffer Frame for its grade: the exposure and the
//            knee of [lighting], and of the style of each moment (MakeStyle) the contrast, the saturation, the vignette,
//            the grey of a light over the knee and the split tone. The plain view (key L) gives the plain grade.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_style.cpp, TestGrade).
#pragma once

#include "render/LightingSettings.h"

namespace dl
{

/// What the grade pass reads (cbuffer Grade of shaders/post.hlsl, nine registers of four floats).
struct GradeConstants
{
    float moment[8][4]; ///< [0 .. 3] A, [4 .. 7] B: (exposure, knee, contrast, saturation), (vignette, highlight, 0, 0),
                        ///< the grade of the darks (rgb, how much), the grade of the lights (rgb, how much)
    float screen[4];    ///< x: the dither in linear light (the slow gradients of the sky on an eight-bit screen)
};
static_assert(sizeof(GradeConstants) == 144, "cbuffer Grade of shaders/post.hlsl is 9 registers of 16 bytes");

/// The ordered dither of the grade, in linear light: under half a step of eight bits in the darks of B.
constexpr float kGradeDither = 0.002f;

/// The registers for both moments. `plain`: the debug view "plain" of the key L.
inline GradeConstants MakeGrade(const LightingSettings& in, bool plain)
{
    const LightingSettings s = Sanitize(in);
    GradeConstants g{};
    for (int layer = 0; layer < 2; ++layer)
    {
        const StyleConstants style = MakeStyle(s, layer, plain);
        float(*m)[4] = &g.moment[layer * 4];
        m[0][0] = s.exposure;
        m[0][1] = s.knee;
        m[0][2] = style.misc[2];   // the contrast
        m[0][3] = style.grade2[2]; // the saturation
        m[1][0] = style.grade2[3]; // the vignette
        m[1][1] = style.more[1];   // how far a light over the knee goes to grey
        for (int i = 0; i < 4; ++i)
        {
            m[2][i] = style.low[i];
            m[3][i] = style.high[i];
        }
    }
    g.screen[0] = kGradeDither;
    return g;
}

} // namespace dl
