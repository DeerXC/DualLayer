// SmaaSettings.h - what SMAA 1x (render/Smaa.h, docs/DESIGN.md 12.1) reads from the config and the formats of its
// targets and tables.
// Rules:     [render] smaa is read at start (1 on, the default; 0 off): its targets are made with the GPU objects.
// Plain data: the formats only with MSVC (MinGW's <dxgiformat.h> brings in <windows.h>, whose near and far macros
//            break the shader headers the tests include); tested without a window (tests/test_style.cpp, TestSmaa).
#pragma once

#include "core/Config.h"

#ifdef _MSC_VER
#include <dxgiformat.h>
#endif

namespace dl
{

/// [render] smaa: any number but 0 turns it on; a missing key keeps it on.
inline bool ReadSmaaOn(const Config& config)
{
    return config.GetInt("render", "smaa", 1) != 0;
}

#ifdef _MSC_VER
/// The graded picture: bytes written through an sRGB view (as the back buffer), read as gamma bytes for the edges and
/// through an sRGB view for the blend, so the texture itself has no type.
constexpr DXGI_FORMAT kSmaaPictureFormat = DXGI_FORMAT_R8G8B8A8_TYPELESS;
constexpr DXGI_FORMAT kSmaaPictureGamma = DXGI_FORMAT_R8G8B8A8_UNORM;
constexpr DXGI_FORMAT kSmaaPictureLinear = DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;
/// The edges: r an edge on the left of a pixel, g on its top.
constexpr DXGI_FORMAT kSmaaEdgesFormat = DXGI_FORMAT_R8G8_UNORM;
/// The four blend weights of a pixel.
constexpr DXGI_FORMAT kSmaaWeightsFormat = DXGI_FORMAT_R8G8B8A8_UNORM;
/// The area table (third_party/smaa/AreaTex.h): two bytes a texel.
constexpr DXGI_FORMAT kSmaaAreaFormat = DXGI_FORMAT_R8G8_UNORM;
/// The search table (third_party/smaa/SearchTex.h): one byte a texel.
constexpr DXGI_FORMAT kSmaaSearchFormat = DXGI_FORMAT_R8_UNORM;
#endif

} // namespace dl
