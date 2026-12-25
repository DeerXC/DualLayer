// DepthOfField.h - the numbers of the depth of field in close views (docs/DESIGN.md 6.7): what the config [focus] says, how close a
// view is, and the registers its passes read (cbuffer Focus of shaders/post.hlsl).
// Why:       in a talk or a close-up the town behind a face is as sharp as the face. Behind the one in focus the picture softens with
//            the distance, as a lens does it. Nothing nearer is blurred: a shoulder at the edge of the picture would run over the face.
// Lens:      the circle a point far behind the focus spreads to is the largest one times 1 - f / z (the thin lens: f where
//            the picture is sharp, z the depth of the point): 0 at f, half at twice f, near 1 at the horizon.
// UNITS:     depths in metres along the view; the largest circle a share of the picture's height, so that every size looks alike.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_style.cpp, TestDepthOfField).
#pragma once

#include "core/Config.h"

#include <algorithm>
#include <cmath>

namespace dl
{

struct DepthOfFieldSettings
{
    float blur = 0.010f; ///< 0 .. 0.03: the radius of the largest circle, a share of the picture's height (0: none)
    float clear = 0.7f;  ///< 0 .. 5: UNITS: metres behind the focus that stay sharp: a body and its hair
};

inline DepthOfFieldSettings ReadDepthOfField(const Config& c)
{
    const DepthOfFieldSettings d{};
    const auto read = [&c](const char* key, float fallback, float hi)
    {
        const float v = c.GetFloat("focus", key, fallback);
        return std::isfinite(v) ? std::clamp(v, 0.0f, hi) : fallback;
    };
    return {read("blur", d.blur, 0.03f), read("clear", d.clear, 5.0f)};
}

/// What a view is about: the depth it is sharp at, and how much of the depth of field it takes.
struct Focus
{
    float metres = 0.0f;
    float share = 0.0f; ///< 0 (none: play) .. 1
};

/// How much a framed shot of something `metres` away is a close-up: a person fills two fifths of the picture's height at about 3.5 m.
inline float CloseShare(float metres)
{
    constexpr float kAll = 3.0f;
    constexpr float kNone = 4.2f;
    const float t = std::clamp((kNone - metres) / (kNone - kAll), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// cbuffer Focus of shaders/post.hlsl, two registers.
struct FocusConstants
{
    float lens[4];  ///< x: the depth where the blur begins, y: the share, z: the largest radius of the picture's height, w: height over width
    float depth[4]; ///< x, y: from the depth buffer to metres: y / (d - x); z: the picture's height in pixels, w: unused
};
static_assert(sizeof(FocusConstants) == 32, "cbuffer Focus of shaders/post.hlsl is 2 registers of 16 bytes");

/// `m22` and `m32`: the elements of the projection that make the depth, m22 + m32 / z (DirectXMath, left-handed).
inline FocusConstants MakeFocus(const DepthOfFieldSettings& s, const Focus& focus, float m22, float m32, float width, float height)
{
    return {{std::max(focus.metres, 0.0f) + s.clear, std::clamp(focus.share, 0.0f, 1.0f), s.blur, height / std::max(width, 1.0f)},
            {m22, m32, height, 0.0f}};
}

/// The circle at the depth-buffer value `d`, 0 .. 1 of the largest one: the shader's CircleAt, for the test.
inline float CircleAt(const FocusConstants& k, float d)
{
    const float z = k.depth[1] / std::min(d - k.depth[0], -1.0e-6f);
    return k.lens[1] * std::clamp(1.0f - k.lens[0] / std::max(z, 1.0e-3f), 0.0f, 1.0f);
}

} // namespace dl
