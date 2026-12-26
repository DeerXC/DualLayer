// Smoke.h - the smoke over the chimneys (docs/DESIGN.md 6.5): data/smoke.tsv, one row a chimney, and where its puffs are. render/SmokeBody.h
//           makes the puffs.
// Method:  the puffs of a chimney follow one another through one life: out of the chimney, up and away with the wind, larger, then smaller
//          until they are gone. A puff is a function of the seconds and of its number, so none is ever made or thrown away.
// Rejected: soft pictures that fade, as smoke is mostly drawn: they need a pass of their own that mixes, and the clouds here have hard edges.
// Plain C++, no Windows: tested without a window (tests/test_smoke.cpp).
// UNITS: metres, seconds.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"

#include <array>
#include <cmath>
#include <cstdlib>
#include <sstream>
#include <string>
#include <vector>

namespace dl::smoke
{

inline constexpr int kPuffs = 12;
inline constexpr float kLife = 11.0f;    ///< UNITS: seconds: from the chimney until it is gone. TUNE: 8 .. 14
inline constexpr float kRises = 3.4f;    ///< UNITS: metres: in its life
inline constexpr float kDrifts = 3.0f;   ///< UNITS: metres: with the wind, in its life
inline constexpr float kHeading = 0.6f;  ///< UNITS: radians: where the wind goes, 0 along +z, as washing::kHeading
inline constexpr float kLargest = 1.05f; ///< UNITS: metres across

struct Chimney
{
    std::array<bool, 3> moments{}; ///< night, noon, evening: day::Moment
    Vec3 at{};
    float size = 1.0f;
};

struct Puff
{
    Vec3 from{};        ///< from the top of the chimney
    float wide = 0.0f;  ///< UNITS: metres across; 0: it is not there
    float turn = 0.0f;  ///< UNITS: radians
};

/// The rows of data/smoke.tsv. On a fault: false, `error` names the line, and `out` is empty.
inline bool Parse(const std::string& table, std::vector<Chimney>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        Chimney c;
        bool good = cells.size() == 3;
        if (good)
        {
            std::istringstream words(cells[0]);
            std::string word;
            while (words >> word)
            {
                good = good && (word == "night" || word == "noon" || word == "evening");
                c.moments[static_cast<std::size_t>(word == "night" ? day::Moment::Night : word == "noon" ? day::Moment::Noon : day::Moment::Evening)] = true;
            }
            std::istringstream place(cells[1]);
            std::string rest;
            good = good && place >> c.at.x >> c.at.y >> c.at.z && !(place >> rest);
            c.size = std::strtof(cells[2].c_str(), nullptr);
        }
        if (!good || c.size <= 0.0f)
        {
            return tsv::Fail(error, number, "a chimney is its moments, x y z of its top and the size of the smoke");
        }
        out.push_back(c);
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

/// The puff `i` of a chimney at the second `t`.
inline Puff PuffAt(float t, int i)
{
    // the spacing is uneven, and the first puff is never far from the rim
    const float lives = t / kLife + (static_cast<float>(i) + 0.3f * std::sin(7.7f * static_cast<float>(i))) / kPuffs;
    const float age = lives - std::floor(lives);
    const float draw = std::sin(12.9f * static_cast<float>(i) + 4.1f * std::floor(lives)); // -1 .. 1, another one in each life
    Puff puff;
    const float away = kDrifts * std::pow(age, 1.6f); // the fire lifts it first, then the wind has it
    const float aside = 0.35f * age * std::sin(5.0f * age + 1.3f * draw);
    puff.from = {away * std::sin(kHeading) + aside * std::cos(kHeading), kRises * (1.0f + 0.1f * draw) * std::pow(age, 0.8f), away * std::cos(kHeading) - aside * std::sin(kHeading)};
    const float grown = 0.36f + 0.64f * std::sqrt(age);
    const float gone = age < 0.5f ? 1.0f : 1.0f - (age - 0.5f) / 0.5f;
    puff.wide = kLargest * grown * std::sqrt(gone) * std::fmin(1.0f, age / 0.04f) * (1.0f + 0.25f * draw);
    puff.turn = 1.2f * age + 3.0f * draw;
    return puff;
}

} // namespace dl::smoke
