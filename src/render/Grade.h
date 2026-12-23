// Grade.h - the registers of the last pass of the picture (shaders/post.hlsl, docs/DESIGN.md 6.10): the grades of the
// two pictures a switch shows, made from [lighting] and the set of light of each (render/LightingSet.h).
// Why:       the scene is drawn into a float picture before the grade, and one pass grades it onto the screen. Which
//            grade a pixel takes is written in its alpha (the switch shows both moments at once), so the pass
//            carries both.
// Rules:     the same numbers that the model shader used to read from cbuffer Frame for its grade: the exposure and the
//            knee of [lighting], and of the style of each set (MakeStyle) the contrast, the saturation, the vignette,
//            the grey of a light over the knee. The plain view (key L) gives the plain grade.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_style.cpp, TestGrade).
#pragma once

#include "render/LightingSettings.h"

namespace dl
{

/// What the grade pass reads (cbuffer Grade of shaders/post.hlsl, seven registers of four floats).
struct GradeConstants
{
    float moment[4][4]; ///< [0 .. 1] the picture of alpha 0, [2 .. 3] of alpha 1: (exposure, knee, contrast,
                        ///< saturation), (vignette, highlight, 0, black level)
    float night[2][4];  ///< the blue of the night of the two pictures (6.11): rgb the blue at a luminance of 1, a: how much
    float screen[4];    ///< x: the dither in linear light (the slow gradients of the sky on an eight-bit screen), y: the
                        ///< brightness at which half of a grey turns to the night's blue
};
static_assert(sizeof(GradeConstants) == 112, "cbuffer Grade of shaders/post.hlsl is 7 registers of 16 bytes");

/// The ordered dither of the grade, in linear light: under half a step of eight bits in the darks of the night.
constexpr float kGradeDither = 0.002f;

/// The registers for the two pictures: `first` the set of the picture whose alpha is 0 (the game's layer 0), `second` of
/// the one whose alpha is 1. `plain`: the debug view "plain" of the key L.
inline GradeConstants MakeGrade(const LightingSettings& in, const LightingSet& first, const LightingSet& second,
                                bool plain)
{
    const LightingSettings s = Sanitize(in);
    GradeConstants g{};
    const LightingSet* sets[2] = {&first, &second};
    const float luminance = 0.2126f * s.nightBlue[0] + 0.7152f * s.nightBlue[1] + 0.0722f * s.nightBlue[2] + 1.0e-4f;
    for (int i = 0; i < 2; ++i)
    {
        const StyleConstants style = MakeStyle(s, *sets[i], plain);
        float(*m)[4] = &g.moment[i * 2];
        m[0][0] = s.exposure;
        m[0][1] = s.knee;
        m[0][2] = style.misc[2];   // the contrast
        m[0][3] = style.grade2[2]; // the saturation
        m[1][0] = style.grade2[3]; // the vignette
        m[1][1] = style.more[1];   // how far a light over the knee goes to grey
        m[1][3] = plain ? 0.0f : sets[i]->black * s.style; // the black level
        for (int j = 0; j < 3; ++j)
        {
            g.night[i][j] = s.nightBlue[j] / luminance;
        }
        g.night[i][3] = plain ? 0.0f : sets[i]->nightBlue * s.style;
    }
    g.screen[0] = kGradeDither;
    g.screen[1] = s.nightDim;
    return g;
}

} // namespace dl
