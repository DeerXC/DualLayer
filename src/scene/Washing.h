// Washing.h - the washing on the lines across the stairs and lanes (docs/DESIGN.md 6.5): data/washing.tsv, one row a line, and how a piece of
//             cloth hangs in the wind. render/WashingBody.h makes the cloths.
// Method:  a cloth is three stiff strips below one another, each hinged to the one above it. The wind leans the first; the turns of the others
//          come after it, so a bend runs down the cloth to its hem. The left and the right side swing apart in time, so it twists. A pose is a function of the seconds, as an animal's is (scene/Animals.h).
// Wind:    gusts are a smooth noise over the time, and they pass along the line, so the cloths lift one after another.
// Rejected: a cloth of springs, as Nagi's skirt is (render/Skirt.h): nobody touches this one, and three hinges show the same from 3 m away. One
//          swing for the whole width was tried: from the front it is a card that grows shorter and longer.
// Plain C++, no Windows: tested without a window (tests/test_washing.cpp).
// UNITS: metres, seconds; angles in radians.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <sstream>
#include <string>
#include <vector>

namespace dl::washing
{

inline constexpr int kStrips = 3;
inline constexpr int kSides = 2;           ///< the left and the right side of a cloth, each with its strips
inline constexpr float kHalf = 0.45f;      ///< UNITS: metres: so far from the middle a side has its corners alone
inline constexpr float kLean = 0.75f;      ///< UNITS: radians: the lean of the first strip in a wind of 1. TUNE: 0.5 .. 0.9
inline constexpr float kPasses = 5.0f;     ///< UNITS: m/s: how fast a gust goes along a line
inline constexpr float kHeading = 0.6f;    ///< UNITS: radians: where the wind goes, 0 along +z

struct Cloth
{
    std::string kind;        ///< one of render/WashingBody.h
    float colour[3] = {1, 1, 1}; ///< linear
};

/// One line from wall to wall.
struct Line
{
    std::array<bool, 3> moments{}; ///< night, noon, evening: day::Moment
    Vec3 from{};
    Vec3 to{};
    float sag = 0.0f; ///< UNITS: metres, in the middle
    std::vector<Cloth> cloths;

    Vec3 At(float share) const
    {
        const float low = 4.0f * sag * share * (1.0f - share);
        return {from.x + (to.x - from.x) * share, from.y + (to.y - from.y) * share - low, from.z + (to.z - from.z) * share};
    }
    /// Of cloth `i`, the middle of its place on the line.
    float ShareOf(std::size_t i) const { return (static_cast<float>(i) + 0.75f) / (static_cast<float>(cloths.size()) + 0.5f); }
    float Long() const { return std::hypot(to.x - from.x, to.z - from.z); }
    /// The heading of a cloth: its width lies along the line.
    float Yaw() const { return std::atan2(-(to.z - from.z), to.x - from.x); }
};

/// The rows of data/washing.tsv. On a fault: false, `error` names the line, and `out` is empty.
inline bool Parse(const std::string& table, std::vector<Line>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        Line line;
        const auto place = [](const std::string& cell, Vec3& at)
        {
            std::istringstream in(cell);
            std::string rest;
            return in >> at.x >> at.y >> at.z && !(in >> rest);
        };
        bool good = cells.size() == 5 && place(cells[1], line.from) && place(cells[2], line.to) && line.Long() > 1.0f;
        if (good)
        {
            std::istringstream words(cells[0]);
            std::string word;
            while (words >> word)
            {
                good = good && (word == "night" || word == "noon" || word == "evening");
                line.moments[static_cast<std::size_t>(word == "night" ? day::Moment::Night : word == "noon" ? day::Moment::Noon : day::Moment::Evening)] = true;
            }
            line.sag = std::strtof(cells[3].c_str(), nullptr);
            std::istringstream cloths(cells[4]);
            Cloth cloth;
            std::string colour;
            while (cloths >> cloth.kind >> colour)
            {
                good = good && colour.size() == 6;
                const long rgb = std::strtol(colour.c_str(), nullptr, 16);
                for (int k = 0; k < 3; ++k)
                {
                    cloth.colour[k] = std::pow(static_cast<float>((rgb >> (16 - 8 * k)) & 255) / 255.0f, 2.2f);
                }
                line.cloths.push_back(cloth);
            }
        }
        if (!good || line.cloths.empty() || line.sag <= 0.0f)
        {
            return tsv::Fail(error, number, "a line is its moments, x y z of both ends, the sag, and pairs of a cloth and a colour rrggbb");
        }
        out.push_back(line);
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

/// How strong the wind is in a moment, 0 .. 1.
inline float WindOf(day::Moment moment)
{
    return moment == day::Moment::Night ? 1.0f : moment == day::Moment::Noon ? 0.42f : 0.55f;
}

/// The gusts, 0 .. 1: three slow waves that never meet the same way twice.
inline float Gust(float t)
{
    return std::clamp(0.5f + 0.27f * std::sin(0.61f * t) + 0.2f * std::sin(1.07f * t + 1.9f) + 0.13f * std::sin(2.3f * t + 0.4f), 0.0f, 1.0f);
}

/// The turns of the strips over the line, from the top, of a cloth `along` metres down the line whose front looks to `yaw`; positive: the hem goes back.
inline std::array<float, kStrips> Hanging(float t, float along, float yaw, float wind)
{
    const float gust = Gust(t - along / kPasses);
    const float push = -std::cos(kHeading - yaw); // the wind along the front: the hem goes with it
    const float side = push < 0.0f ? -1.0f : 1.0f;
    const float blows = wind * (0.25f + 0.75f * gust);
    std::array<float, kStrips> turns{};
    // the lean goes with the push; the flutter with the wind alone, and it runs down the cloth
    const float beat = 3.4f + 2.6f * wind;
    for (int k = 0; k < kStrips; ++k)
    {
        const float late = 0.95f * static_cast<float>(k);
        const float flutter = std::sin(beat * t + 2.6f * along - late) + 0.4f * std::sin(1.63f * beat * t - 1.9f * along - 1.4f * late);
        const float part = k == 0 ? 1.0f : -0.22f; // the lower strips hang back toward the plumb line
        turns[static_cast<std::size_t>(k)] = side * kLean * blows * blows * std::max(0.35f, std::fabs(push)) * part + blows * (0.6f + 0.8f * wind) * (0.07f + 0.13f * static_cast<float>(k)) * flutter;
    }
    return turns;
}

} // namespace dl::washing
