// Shore.h - where the sea is heard from (docs/DESIGN.md 10.8): the nearest point of the coast, once for the quay's walls
// and once for the rocks, since water slaps against the one and breaks on the other. A coast is a line, so a point with
// a radius, as the radio has, would be silent a few steps along it.
// Data:    the map of the shore (render/ShoreMap.h) gives the coast, the map of the ground (render/GroundMap.h) tells quay
//          from rock. Found once, when the game starts; then a frame measures a few hundred points.
// Plain C++, no Windows: tested without a window or a sound device (tests/test_sound.cpp).
// UNITS: metres.
#pragma once

#include "render/GroundMap.h"
#include "render/ShoreMap.h"
#include "scene/Camera.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <vector>

namespace dl::sound
{

class Shore
{
  public:
    static constexpr float kFar = 1.0e6f;

    /// The coast of the two maps: a texel of the land beside one of the water, a quay's when the ground within kLook of
    /// it is a quay. `sea`: the height of the water.
    void Build(const ShoreMap& shore, const GroundMap& ground, float sea)
    {
        m_quay.clear();
        m_rock.clear();
        for (int j = 1; shore.Valid() && ground.Valid() && j + 1 < shore.nz; ++j)
        {
            for (int i = 1; i + 1 < shore.nx; ++i)
            {
                const auto water = [&shore](int a, int b)
                { return shore.distances[static_cast<std::size_t>(b) * static_cast<std::size_t>(shore.nx) + static_cast<std::size_t>(a)] != 0; };
                if (water(i, j) || !(water(i - 1, j) || water(i + 1, j) || water(i, j - 1) || water(i, j + 1)))
                {
                    continue;
                }
                const Vec3 at{shore.x0 + (static_cast<float>(i) + 0.5f) * shore.texel, sea, shore.z0 + (static_cast<float>(j) + 0.5f) * shore.texel};
                (NearQuay(ground, at) ? m_quay : m_rock).push_back(at);
            }
        }
    }

    /// The coast as `ears` hear it: how far its nearest point is (kFar when there is none), and the mean of the ways to all
    /// its points, each by its share of the power: long where the sea lies on one side, short where it is all round.
    /// WHY not the way to the nearest point: that point jumps from one side of a pier to the other at one step.
    struct Heard
    {
        float distance = kFar;
        Vec3 toward{};
    };
    Heard Quay(const Vec3& ears) const { return Hear(m_quay, ears); }
    Heard Rock(const Vec3& ears) const { return Hear(m_rock, ears); }

    std::size_t QuayPoints() const { return m_quay.size(); }
    std::size_t RockPoints() const { return m_rock.size(); }

  private:
    static constexpr float kLook = 2.0f;

    static bool NearQuay(const GroundMap& g, const Vec3& at)
    {
        constexpr int kQuay = 7; // the kinds of render/GroundMap.h kGroundKinds
        const int reach = std::max(1, static_cast<int>(std::ceil(kLook / g.texel)));
        const int ci = static_cast<int>(std::floor((at.x - g.x0) / g.texel));
        const int cj = static_cast<int>(std::floor((at.z - g.z0) / g.texel));
        for (int j = std::max(cj - reach, 0); j <= std::min(cj + reach, g.nz - 1); ++j)
        {
            for (int i = std::max(ci - reach, 0); i <= std::min(ci + reach, g.nx - 1); ++i)
            {
                if (g.texels[2 * (static_cast<std::size_t>(j) * static_cast<std::size_t>(g.nx) + static_cast<std::size_t>(i))] == kQuay)
                {
                    return true;
                }
            }
        }
        return false;
    }

    static Heard Hear(const std::vector<Vec3>& points, const Vec3& ears)
    {
        float least = kFar * kFar;
        float sum = 0.0f;
        Vec3 mean{};
        for (const Vec3& p : points)
        {
            const float dx = p.x - ears.x;
            const float dy = p.y - ears.y;
            const float dz = p.z - ears.z;
            const float squared = dx * dx + dy * dy + dz * dz;
            least = std::min(least, squared);
            const float power = 1.0f / std::max(squared, 1.0f);
            const float flat = std::sqrt(std::max(dx * dx + dz * dz, 1.0f));
            mean.x += power * dx / flat;
            mean.z += power * dz / flat;
            sum += power;
        }
        if (sum <= 0.0f)
        {
            return {};
        }
        return {std::sqrt(least), {mean.x / sum, 0.0f, mean.z / sum}};
    }

    std::vector<Vec3> m_quay;
    std::vector<Vec3> m_rock;
};

} // namespace dl::sound
