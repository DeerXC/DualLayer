// LegBend.h - how far each knee of a figure is bent, for the cloth of the tights over it (docs/DESIGN.md 6.7).
// Why:   the cloth over a knee is drawn tight when it bends and slack when the leg is straight; painted once in the mask, its
//        sheen lay in the same place in every step.
// Rules: read from the skinning matrices as they are drawn, after every layer of the motion; at rest both legs are straight.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_mtoon.cpp).
#pragma once

#include "render/SkinModel.h"

#include <algorithm>
#include <cmath>

namespace dl
{

inline constexpr float kKneeFull = 1.2f; ///< UNITS: radians: the cloth is as tight as it gets. A walk bends the knee by about 1, a run by more

/// 0 .. 1: the turn between the skinning matrices of a thigh and its shin. Both are the identity at rest, so what is left between them
/// is the knee's own turn; its angle comes from the trace of the matrix (1 + 2 cos).
inline float KneeBend(const Affine& thigh, const Affine& shin)
{
    float trace = 0.0f;
    for (int r = 0; r < 3; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            trace += thigh.m[r][c] * shin.m[r][c];
        }
    }
    const float angle = std::acos(std::clamp(0.5f * (trace - 1.0f), -1.0f, 1.0f));
    return std::min(angle / kKneeFull, 1.0f);
}

} // namespace dl
