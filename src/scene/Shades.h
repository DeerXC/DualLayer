// Shades.h - who is seen at the window of a home that was saved (docs/DESIGN.md 3.11): data/shades.tsv, one row a person. A lit window in the storm
//            night says that somebody lives; the shadow behind it says who, and what they do is what their line at the door tells (data/homes.tsv).
// Shape:   flat, dark before the glowing pane, of a body and a head (render/ShadeBody.h). The window is lit from inside, so
//          no face and no clothes are seen, and a flat shape does.
// Motion:  the pose is a function of the seconds alone: a sway of the weight and a nod.
// Rejected: one who laughs: without a face it was read as waving or arguing, whatever the head and the shoulders did.
//           Figures of the cast in a room behind the wall: the houses have no rooms, and at this distance only the outline is read.
// Plain C++, no Windows: tested without a window (tests/test_homes.cpp).
// UNITS: metres from the middle of the pane's lower edge, x along the pane; seconds; radians.
#pragma once

#include "scene/HomeDoors.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <sstream>
#include <string>
#include <vector>

namespace dl::shades
{

struct Shade
{
    std::string home;     ///< of data/homes.tsv
    std::size_t pane = 0; ///< which of its panes in data/doors.tsv
    std::string figure;   ///< of data/shade_parts.tsv
    float x = 0.0f;
    float size = 1.0f;
};

/// The pane `index` of the home `name`; nullptr for none.
inline const home::Pane* PaneOf(const home::Doors& doors, const std::string& name, std::size_t index)
{
    for (const home::Pane& p : doors.Panes())
    {
        if (p.home == name && index-- == 0)
        {
            return &p;
        }
    }
    return nullptr;
}

/// The rows of data/shades.tsv, each at a pane of `doors`. On a fault: false, `error` names the line, and `out` is empty.
inline bool Parse(const std::string& table, const home::Doors& doors, std::vector<Shade>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        Shade s;
        std::string rest;
        std::istringstream place(cells.size() == 4 ? cells[3] : "");
        if (cells.size() != 4 || !(std::istringstream(cells[1]) >> s.pane) || cells[2].empty() || !(place >> s.x >> s.size) || place >> rest || s.size <= 0.0f)
        {
            return tsv::Fail(error, number, "a shade is a home, the number of its pane, a figure, and its x and size");
        }
        s.home = cells[0];
        s.figure = cells[2];
        if (PaneOf(doors, s.home, s.pane) == nullptr)
        {
            return tsv::Fail(error, number, "data/doors.tsv has no such pane of " + s.home);
        }
        out.push_back(s);
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

struct Pose
{
    float x = 0.0f;    ///< the weight, from one foot to the other
    float lean = 0.0f; ///< of the body
    float nod = 0.0f;  ///< of the head on it, more: the face down
};

/// 0 .. 1 .. 0: up from `from`, whole from `from` + `soft`, down by `to`, as `t` runs through each `round` seconds.
inline float During(float t, float round, float from, float to, float soft)
{
    const float s = std::fmod(t, round);
    const auto ease = [](float k)
    {
        k = std::clamp(k, 0.0f, 1.0f);
        return k * k * (3.0f - 2.0f * k);
    };
    return ease((s - from) / soft) * (1.0f - ease((s - to + soft) / soft));
}

/// The pose at the second `t`: the weight and the nod have rounds of different lengths, so it does not read as a loop.
inline Pose PoseAt(float t)
{
    Pose p;
    const float weight = During(t, 11.0f, 1.0f, 6.5f, 1.4f);
    p.x = 0.03f * (weight - 0.5f);
    p.lean = 0.024f * (0.5f - weight);
    p.nod = 0.16f * During(t, 7.3f, 2.0f, 4.4f, 0.6f) - 0.06f;
    return p;
}

} // namespace dl::shades
