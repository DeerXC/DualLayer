// Washing.h - the washing and the pennants on the lines across the stairs and lanes (docs/DESIGN.md 6.5): data/washing.tsv, one row a line, and how a piece of
//             cloth hangs in the wind. render/WashingBody.h makes the cloths.
// Method:  a cloth is four stiff strips below one another, each hinged to the one above it. The wind leans the first; the turns of the others
//          come after it, so a bend runs down the cloth to its hem. Four such columns stand side by side, each a little later than its
//          neighbour, so the hem goes in waves too. A pose is a function of the seconds, as an animal's is (scene/Animals.h).
// Wind:    gusts are a smooth noise over the time, and they pass along the line, so the cloths lift one after another.
// Rejected: a cloth of springs, as Nagi's skirt is (render/Skirt.h): nobody touches this one, and four hinges show the same from 3 m away. One
//          swing for the whole width was tried, and two: from the front it is a card that grows shorter and longer.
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

inline constexpr int kStrips = 4;
inline constexpr int kColumns = 4;         ///< side by side across a cloth, each with its strips
inline constexpr float kApart = 0.3f;      ///< UNITS: metres: from a column to the next
inline constexpr float kLean = 1.0f;       ///< UNITS: radians: the lean of the first strip in a wind of 1. TUNE: 0.7 .. 1.1
inline constexpr float kMost = 1.4f;       ///< UNITS: radians: no strip is farther from the plumb line
inline constexpr float kGives = 0.13f;     ///< UNITS: metres: how far the middle of a line is pushed in a wind of 1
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

/// The wind at a place `along` metres down a line, 0 .. 1, gusts and lulls.
inline float BlowsAt(float t, float along, float wind) { return wind * (0.3f + 0.7f * Gust(t - along / kPasses)); }

/// The wind along the front of a cloth that looks to `yaw`: -1 it blows on the front and the hem goes back, 1 the other way; never nothing.
inline float PushOn(float yaw)
{
    const float push = -std::cos(kHeading - yaw);
    return push < 0.0f ? std::min(push, -0.4f) : std::max(push, 0.4f);
}

/// How far the middle of a line is pushed out of the plumb, in metres along the front: the pull of the cloths, with a tremble.
inline float Gives(float t, float yaw, float wind)
{
    const float blows = BlowsAt(t, 0.0f, wind);
    return -kGives * PushOn(yaw) * blows * (1.0f + 0.35f * std::sin(7.1f * t) + 0.2f * std::sin(11.7f * t + 1.0f));
}

/// Where a column hangs, in metres from the middle of its cloth.
inline float ColumnAt(int column) { return kApart * (static_cast<float>(column) - 0.5f * static_cast<float>(kColumns - 1)); }

/// The turn of each strip in the plane of the cloth: the wind along the line drags the hem sideways.
inline float Drags(float t, float along, float yaw, float wind)
{
    const float blows = BlowsAt(t, along, wind);
    return blows * (0.12f * std::sin(kHeading - yaw) + 0.07f * std::sin(2.1f * t + 1.3f * along) + 0.05f * std::sin((3.0f + 2.0f * wind) * t + 2.0f * along));
}

/// The turns of the strips over the line, from the top, of a cloth `along` metres down the line whose front looks to `yaw`; positive: the hem goes back.
inline std::array<float, kStrips> Hanging(float t, float along, float yaw, float wind)
{
    const float blows = BlowsAt(t, along, wind);
    // the lean goes with the push; the wave with the wind alone. It runs down the cloth, and its beat is hurried and slowed, so no two are alike
    const float beat = 3.2f + 2.6f * wind;
    const float s = t + 0.45f * std::sin(0.83f * t + 0.7f * along);
    std::array<float, kStrips> turns{};
    float sum = 0.0f;
    float above = 0.0f;
    for (int k = 0; k < kStrips; ++k)
    {
        const float late = 0.8f * static_cast<float>(k);
        const float wave = std::sin(beat * s + 4.4f * along - late) + 0.45f * std::sin(1.63f * beat * s - 3.1f * along - 1.5f * late);
        const float part = k == 0 ? 1.0f : -0.12f; // the lower strips hang back toward the plumb line
        sum += kLean * PushOn(yaw) * blows * part + blows * (0.16f + 0.09f * static_cast<float>(k)) * wave;
        const float held = kMost * std::tanh(sum / kMost); // from the plumb line, and never up over the line
        turns[static_cast<std::size_t>(k)] = held - above;
        above = held;
    }
    return turns;
}

} // namespace dl::washing
