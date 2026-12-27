// Shades.h - who is seen at the window of a home that was saved (docs/DESIGN.md 3.11): data/shades.tsv, one row a person. A lit window in the storm
//            night says that somebody lives; the shadow behind it says who, and what they do is what their line at the door tells (data/homes.tsv).
// Shape:   flat, dark before the glowing pane, of a body, a head, a forearm and what stands before it (render/ShadeBody.h). The window is lit from inside, so
//          no face and no clothes are seen, and a flat shape does.
// Motion:  the pose is a function of the seconds alone: a sway of the weight, a nod, the forearm of the one who drinks or works.
// Rejected: figures of the cast in a room behind the wall: the houses have no rooms, and at this distance only the outline is read.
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

enum class Does
{
    Stands,
    Drinks,
    Works,
    Laughs
};

struct Shade
{
    std::string home;     ///< of data/homes.tsv
    std::size_t pane = 0; ///< which of its panes in data/doors.tsv
    std::string figure;   ///< of data/shade_parts.tsv
    float x = 0.0f;
    float size = 1.0f;
    Does does = Does::Stands;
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
        const char* const kDoes[] = {"stands", "drinks", "works", "laughs"};
        Shade s;
        std::string does;
        std::string rest;
        std::istringstream place(cells.size() == 5 ? cells[3] : "");
        const auto found = cells.size() == 5 ? std::find(std::begin(kDoes), std::end(kDoes), cells[4]) : std::end(kDoes);
        if (found == std::end(kDoes) || !(std::istringstream(cells[1]) >> s.pane) || cells[2].empty() || !(place >> s.x >> s.size) || place >> rest || s.size <= 0.0f)
        {
            return tsv::Fail(error, number, "a shade is a home, the number of its pane, a figure, its x and size, and stands, drinks, works or laughs");
        }
        s.home = cells[0];
        s.figure = cells[2];
        s.does = static_cast<Does>(found - std::begin(kDoes));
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
    float y = 0.0f;    ///< a laugh shakes
    float lean = 0.0f; ///< of the body
    float nod = 0.0f;  ///< of the head on it, more: the face down
    float arm = 0.0f;  ///< of the forearm at the elbow; more: up to the mouth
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

/// The pose at the second `t`. The rounds of the four are of different lengths, so two at one window never move as one.
inline Pose PoseAt(Does does, float t)
{
    Pose p;
    const float weight = During(t, 11.0f, 1.0f, 6.5f, 1.4f);
    p.x = 0.03f * (weight - 0.5f);
    p.lean = 0.024f * (0.5f - weight);
    p.nod = 0.16f * During(t, 7.3f, 2.0f, 4.4f, 0.6f) - 0.06f;
    if (does == Does::Drinks)
    {
        p.arm = 0.92f * During(t, 7.9f, 0.6f, 5.8f, 1.6f); // from before the chest up to the mouth, clear of the body all the way
        p.nod = -0.20f * During(t, 7.9f, 1.8f, 4.4f, 0.8f);
    }
    if (does == Does::Works)
    {
        const float at = During(t, 8.0f, 0.4f, 5.6f, 0.5f); // strokes, then a look at what is done
        p.arm = at * (0.27f + 0.42f * std::sin(6.2831853f * 1.3f * t));
        p.nod = 0.18f * at - 0.05f;
        p.lean = 0.03f * at;
    }
    if (does == Does::Laughs)
    {
        const float laugh = During(t, 5.3f, 0.8f, 3.0f, 0.5f);
        const float shakes = std::fabs(std::sin(6.2831853f * 1.4f * t)); // nearly three a second
        p.y = 0.022f * laugh * shakes;
        p.nod = (0.06f * shakes - 0.36f) * laugh; // the head goes back
        p.arm = (0.26f + 0.10f * shakes) * laugh; // WHY not up to the mouth: with a hand there she drinks
        p.lean -= 0.05f * laugh;
    }
    return p;
}

} // namespace dl::shades
