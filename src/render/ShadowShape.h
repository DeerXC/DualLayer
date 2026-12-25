// ShadowShape.h - the coarser triangles a figure throws its shadow with.
// Why:       a figure has 20 000 to 55 000 vertices, for its face, its fingers and its hair seen from close by, and the shadow map drew all of
//            them twice, once for each slice. A texel of the map is 2 cm wide in the near slice and 6 cm in the wide one.
// How:       vertex clustering (Rossignac and Borrel, 1993). Space at rest is cut into cubes; all corners of a part in one cube become the
//            first of them, and a triangle with two corners in one cube has become a line or a point and is left out.
// Vertices:  the result is indices into the model's own vertices, so the joints, the cloth and the face move the shadow as they move the figure,
//            and a vertex that no triangle names costs nothing.
// Cutouts:   a cut-out part is cut by its texture in the shadow too. Its corners become one only when their texture places are near as well, or
//            a triangle across a seam would show the wrong piece of the texture.
// Rejected:  a coarser model from the cooker: a second file for each person to cook, send and keep in step with the first.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_skin.cpp).
#pragma once

#include "render/SkinModel.h"

#include <array>
#include <cmath>
#include <cstdint>
#include <map>
#include <vector>

namespace dl
{

struct ShadowShape
{
    std::vector<std::uint32_t> indices; ///< into the vertices of the model
    std::vector<SkinPart> parts;        ///< one for each part of the model, in its order; indexCount 0 when nothing of it is left
};

constexpr float kShadowCube = 0.025f;      ///< UNITS: metres: the side of a cube, about a texel of the near slice
constexpr float kShadowUvSquare = 1.0f / 16; ///< of the texture's width: how near the places of a cut-out part's corners must be

inline ShadowShape MakeShadowShape(const SkinModel& model)
{
    ShadowShape shape;
    for (const SkinPart& part : model.parts)
    {
        const bool cutout = model.materials[static_cast<std::size_t>(part.material)].alphaMode == AlphaMode::Cutout;
        std::map<std::array<int, 5>, std::uint32_t> first; // the cube (and the square of the texture) -> its first vertex
        const auto corner = [&](std::uint32_t index)
        {
            const SkinnedVertex& v = model.vertices[index];
            const auto step = [](float value, float size) { return static_cast<int>(std::floor(value / size)); };
            const std::array<int, 5> cube = {step(v.position[0], kShadowCube), step(v.position[1], kShadowCube), step(v.position[2], kShadowCube),
                                             cutout ? step(v.uv[0], kShadowUvSquare) : 0, cutout ? step(v.uv[1], kShadowUvSquare) : 0};
            return first.emplace(cube, index).first->second; // the vertex already there, or this one
        };
        SkinPart coarse = part;
        coarse.firstIndex = static_cast<std::uint32_t>(shape.indices.size());
        for (std::uint32_t i = part.firstIndex; i + 2 < part.firstIndex + part.indexCount; i += 3)
        {
            const std::uint32_t a = corner(model.indices[i]);
            const std::uint32_t b = corner(model.indices[i + 1]);
            const std::uint32_t c = corner(model.indices[i + 2]);
            if (a != b && b != c && c != a)
            {
                shape.indices.insert(shape.indices.end(), {a, b, c});
            }
        }
        coarse.indexCount = static_cast<std::uint32_t>(shape.indices.size()) - coarse.firstIndex;
        shape.parts.push_back(coarse);
    }
    return shape;
}

} // namespace dl
