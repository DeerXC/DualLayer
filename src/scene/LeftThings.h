// LeftThings.h - the things somebody put down or lost (docs/DESIGN.md 6.5): data/left.tsv, one row a thing at a place. A broom against a wall says
//                who works there; a sandal on the way up says that they ran. render/LeftBody.h makes the things.
// Lean:    a thing stands or lies as its three turns say, so it can lean on a wall and lie flat on a road that climbs.
// Wind:    what is light rocks on the spot in the gusts of the island (scene/Wind.h), so it is seen from afar.
// Firm:    what is as large as a cart is gone round, as people are (scene/Crowd.h): one circle for each of its ends.
// Rejected: a place in the map (tools/map/island), where the things of the story are: every move of a broom would build the town anew.
// Plain C++, no Windows: tested without a window (tests/test_left.cpp).
// UNITS: metres, seconds; angles degrees in the file, radians here.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"
#include "scene/Washing.h"
#include "scene/Wind.h"

#include <array>
#include <cmath>
#include <sstream>
#include <string>
#include <vector>

namespace dl::left
{

struct Left
{
    std::array<bool, 3> moments{}; ///< night, noon, evening: day::Moment
    std::string thing;             ///< one of data/left_things.tsv
    Vec3 at{};
    float yaw = 0.0f;
    float pitch = 0.0f; ///< its top goes to its front
    float roll = 0.0f;  ///< its top goes to its left
    bool light = false; ///< the wind rocks it
    bool firm = false;  ///< nobody walks through it
    bool spins = false; ///< the wind turns it about its own front, as the vane of a paper windmill
};

/// The rows of data/left.tsv. On a fault: false, `error` names the line, and `out` is empty.
inline bool Parse(const std::string& table, std::vector<Left>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        constexpr float kDegree = 3.14159265f / 180.0f;
        Left row;
        bool good = cells.size() == 5 && !cells[1].empty() && (cells[4].empty() || cells[4] == "light" || cells[4] == "firm" || cells[4] == "spins");
        if (good)
        {
            std::istringstream words(cells[0]);
            std::string word;
            while (words >> word)
            {
                good = good && (word == "night" || word == "noon" || word == "evening");
                row.moments[static_cast<std::size_t>(word == "night" ? day::Moment::Night : word == "noon" ? day::Moment::Noon : day::Moment::Evening)] = true;
            }
            row.thing = cells[1];
            row.light = cells[4] == "light";
            row.firm = cells[4] == "firm";
            row.spins = cells[4] == "spins";
            std::istringstream place(cells[2]);
            std::istringstream turns(cells[3]);
            std::string rest;
            good = good && place >> row.at.x >> row.at.y >> row.at.z && !(place >> rest) && turns >> row.yaw >> row.pitch >> row.roll && !(turns >> rest);
            row.yaw *= kDegree;
            row.pitch *= kDegree;
            row.roll *= kDegree;
        }
        if (!good)
        {
            return tsv::Fail(error, number, "a thing left is its moments, its name, x y z, the turns yaw pitch roll in degrees, and light, firm, spins or nothing");
        }
        out.push_back(row);
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

/// The first thing of the name that is there in `moment`, or nullptr.
inline const Left* Find(const std::vector<Left>& rows, const std::string& name, day::Moment moment)
{
    for (const Left& l : rows)
    {
        if (l.thing == name && l.moments[static_cast<std::size_t>(moment)])
        {
            return &l;
        }
    }
    return nullptr;
}

/// Adds to `out` the ends of the firm things of `moment`, each the middle of a circle.
inline void AddFirm(const std::vector<Left>& rows, day::Moment moment, std::vector<Vec3>& out)
{
    constexpr float kEnd = 0.45f; // UNITS: metres from the middle, along its front
    for (const Left& l : rows)
    {
        for (const float end : {-kEnd, kEnd})
        {
            if (l.firm && l.moments[static_cast<std::size_t>(moment)])
            {
                out.push_back({l.at.x + end * std::sin(l.yaw), l.at.y, l.at.z + end * std::cos(l.yaw)});
            }
        }
    }
}

/// How far the wind has turned a light thing about its foot: x the pitch, y the yaw, z the roll, in radians.
inline Vec3 Rocked(const Left& l, const wind::Air& air)
{
    const float t = air.seconds;
    if (l.spins)
    {
        // faster and slower with the gusts, never back; each at its own pace, or a rack of them turns as one wheel
        const float own = 5.3f * l.at.x + 7.9f * l.at.y + 3.1f * l.at.z;
        return {0.0f, 0.0f, washing::Takes(air.strength) * ((7.0f + std::sin(own)) * t + 4.0f * std::sin(0.9f * t + 0.6f * l.at.x)) + own};
    }
    if (!l.light)
    {
        return {};
    }
    const float blows = washing::Takes(air.At(l.at.x, l.at.z));
    return {0.16f * blows * std::sin(2.9f * t), 0.45f * blows * std::sin(1.3f * t + 0.6f * std::sin(0.7f * t)), 0.12f * blows * std::sin(3.7f * t + 1.0f)};
}

} // namespace dl::left
