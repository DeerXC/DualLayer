// OutlineHull.h - which way each vertex of a figure is pushed for its outline (docs/DESIGN.md 6.7).
// Why:       the outline is the figure drawn once more, pushed out along its normals. A lock of hair is a flat closed shell, and at its rim
//            the front and the back have a vertex each at one place, with normals that look apart. Pushed along them the shell tore open
//            along every rim, and the tips of the fringe were a pattern of single pixels of the line and of what lies behind.
// How:       the vertices of a part that share a place share a way: the mean of their normals and, the more these cancel, the way out of the
//            triangles that meet there. Where the normals agree it is the normal.
// Lighting:  the normals of the vertices stay as they are; the way is a stream of its own beside them (Models::AddSkinnedModel).
// Rejected:  the shell drawn further behind the hair, which left the tears, and the line broke where the hair touches the skin.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_skin.cpp).
#pragma once

#include "render/SkinModel.h"

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <map>
#include <utility>
#include <vector>

namespace dl
{

/// UNITS: metres: vertices nearer than this are at one place.
inline constexpr float kHullPlace = 2.0e-5f;

using HullWay = std::array<float, 3>;

inline HullWay UnitWay(const HullWay& v, const HullWay& otherwise)
{
    const float length = std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    return length > 1.0e-6f ? HullWay{v[0] / length, v[1] / length, v[2] / length} : otherwise;
}

/// A unit way for every vertex of `model`, at rest; a vertex that no triangle names keeps its normal.
inline std::vector<HullWay> OutlineWays(const SkinModel& model)
{
    struct Place
    {
        HullWay normals{}; ///< the sum of the unit normals
        HullWay out{};     ///< the sum of the unit ways from the middle of each triangle to its corner here
        float count = 0.0f;
    };
    std::vector<HullWay> ways(model.vertices.size());
    for (std::size_t v = 0; v < ways.size(); ++v)
    {
        const float* n = model.vertices[v].normal;
        ways[v] = {n[0], n[1], n[2]};
    }
    for (const SkinPart& part : model.parts)
    {
        std::map<std::array<std::int32_t, 3>, Place> places;
        std::vector<std::pair<std::uint32_t, const Place*>> corners;
        for (std::uint32_t i = part.firstIndex; i + 2 < part.firstIndex + part.indexCount; i += 3)
        {
            HullWay middle{};
            for (std::uint32_t c = 0; c < 3; ++c)
            {
                for (std::size_t k = 0; k < 3; ++k)
                {
                    middle[k] += model.vertices[model.indices[i + c]].position[k] / 3.0f;
                }
            }
            for (std::uint32_t c = 0; c < 3; ++c)
            {
                const std::uint32_t index = model.indices[i + c];
                const SkinnedVertex& v = model.vertices[index];
                std::array<std::int32_t, 3> key{};
                HullWay out{};
                for (std::size_t k = 0; k < 3; ++k)
                {
                    key[k] = static_cast<std::int32_t>(std::lround(v.position[k] / kHullPlace));
                    out[k] = v.position[k] - middle[k];
                }
                Place& place = places[key]; // a map's nodes stay where they are
                out = UnitWay(out, {});
                const HullWay normal = UnitWay({v.normal[0], v.normal[1], v.normal[2]}, {});
                for (std::size_t k = 0; k < 3; ++k)
                {
                    place.normals[k] += normal[k];
                    place.out[k] += out[k];
                }
                place.count += 1.0f;
                corners.emplace_back(index, &place);
            }
        }
        for (const auto& [index, place] : corners)
        {
            HullWay mean{};
            for (std::size_t k = 0; k < 3; ++k)
            {
                mean[k] = place->normals[k] / place->count;
            }
            const float agree = std::sqrt(mean[0] * mean[0] + mean[1] * mean[1] + mean[2] * mean[2]);
            const HullWay out = UnitWay(place->out, {});
            for (std::size_t k = 0; k < 3; ++k)
            {
                mean[k] += (1.0f - agree) * out[k];
            }
            ways[index] = UnitWay(mean, ways[index]);
        }
    }
    return ways;
}

} // namespace dl
