// BeatPlaces.h - where the scenes of data/beats.tsv happen on the island (docs/DESIGN.md 5.1, 5.4): data/opening.tsv and
// data/ending.tsv read and checked. Beats.h knows names alone (place:stage, shot quay_glow); here each name gets its metres.
// WHY a table of its own: the beats are the story and stay as they are when a wall moves; these numbers move with the map.
// Rows:    kind, name and three cells, split by tabs:
//            place   where she stands when it counts: x y z, the radius, empty. A name may have several rows: she is in the
//                    place in any of them. WHY: the steps come in order, so a place that a player can walk past would hold
//                    the scene for ever; the rows of a place close every way round it.
//            stand   where she is put, on the black of a time card: x y z, yaw pitch, empty
//            shot    a pose of the camera: the eye x y z, the point looked at x y z, seconds to it, on it and back
//            figure  a person of the scene, a placeholder until the characters are made: x y z of the feet, the yaw, the props
//                    whose change takes the person away (crowd); in data/ending.tsv the group that people=GROUP brings on
//                    after a colon what they do, as in data/stands.tsv (song:sit:hear)
//          A line that starts with # is a comment. A fault is refused with its line, and nothing is kept.
// Plain C++, no Windows: tested without a window (tests/test_beatplaces.cpp).
// UNITS: metres, seconds; degrees in the file (yaw 0 north, 90 east), radians here.
#pragma once

#include "scene/Day.h"
#include "scene/FramedShot.h"
#include "scene/Stands.h"
#include "scene/Tsv.h"

#include <cmath>
#include <sstream>
#include <string>
#include <vector>

namespace dl::beats
{

struct Place
{
    std::string name;
    Vec3 at{};
    float radius = 1.0f;
};

struct Standing
{
    std::string name;
    Vec3 feet{};
    float yaw = 0.0f;
    float pitch = 0.0f;
};

struct Shot
{
    std::string name;
    Vec3 eye{};
    Vec3 at{};
    float in = 0.0f;
    float hold = 0.0f;
    float out = 0.0f;
};

struct Figure
{
    std::string name;
    Vec3 feet{};
    float yaw = 0.0f;
    std::string with; ///< the props that take the person away
    stand::Idle idle = stand::Idle::Stand;
    std::string does = {}; ///< a loop of their own; "": that of the idle
};

class BeatPlaces
{
  public:
    static constexpr float kTall = 2.0f; ///< UNITS: metres: she is in a place only this near to its height (a floor is 3 m)

    bool Parse(const std::string& table, std::string& error)
    {
        BeatPlaces read;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return read.Add(cells, number, error); });
        *this = ok ? read : BeatPlaces{};
        return ok;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    /// The names of the places that `feet` stands in, added to `out`.
    void AddPlacesAt(const Vec3& feet, std::vector<std::string>& out) const
    {
        for (const Place& p : m_places)
        {
            if (std::hypot(feet.x - p.at.x, feet.z - p.at.z) < p.radius && std::fabs(feet.y - p.at.y) < kTall)
            {
                out.push_back(p.name);
            }
        }
    }

    const Place* FindPlace(const std::string& name) const { return Find(m_places, name); }
    const Standing* FindStand(const std::string& name) const { return Find(m_stands, name); }
    const std::vector<Shot>& Shots() const { return m_shots; }
    const Shot* FindShot(const std::string& name) const { return Find(m_shots, name); }
    const std::vector<Figure>& Figures() const { return m_figures; }
    /// The one person of a group of one (a sound comes from them: data/sources.tsv); null when the group has nobody or several.
    const Figure* OneOf(const std::string& group) const
    {
        const Figure* one = nullptr;
        for (const Figure& f : m_figures)
        {
            if (f.with == group)
            {
                if (one != nullptr)
                {
                    return nullptr;
                }
                one = &f;
            }
        }
        return one;
    }

  private:
    template <typename T> static const T* Find(const std::vector<T>& rows, const std::string& name)
    {
        for (const T& row : rows)
        {
            if (row.name == name)
            {
                return &row;
            }
        }
        return nullptr;
    }

    bool Add(const std::vector<std::string>& cells, int number, std::string& error)
    {
        constexpr float kRadians = 0.017453293f;
        if (cells.size() != 5 || !day::IsName(cells[1]))
        {
            return tsv::Fail(error, number, "a row is its kind, a name and three cells");
        }
        const std::string& kind = cells[0];
        const std::string& name = cells[1];
        float a[3] = {};
        float b[3] = {};
        float c[3] = {};
        if (!tsv::Numbers(cells[2], 3, a))
        {
            return tsv::Fail(error, number, "the third cell is x y z");
        }
        const Vec3 at{a[0], a[1], a[2]};
        if (kind == "place" && tsv::Numbers(cells[3], 1, b) && b[0] > 0.0f && cells[4].empty())
        {
            m_places.push_back({name, at, b[0]});
            return true;
        }
        if (kind == "stand" && tsv::Numbers(cells[3], 2, b) && cells[4].empty() && FindStand(name) == nullptr)
        {
            m_stands.push_back({name, at, b[0] * kRadians, b[1] * kRadians});
            return true;
        }
        if (kind == "shot" && tsv::Numbers(cells[3], 3, b) && tsv::Numbers(cells[4], 3, c) && c[0] >= 0.0f && c[1] > 0.0f && c[2] >= 0.0f &&
            FindShot(name) == nullptr)
        {
            m_shots.push_back({name, at, {b[0], b[1], b[2]}, c[0], c[1], c[2]});
            return true;
        }
        const std::size_t colon = cells[4].find(':');
        Figure figure{name, at, 0.0f, cells[4].substr(0, colon)};
        if (kind == "figure" && tsv::Numbers(cells[3], 1, b) && (cells[4].empty() || day::IsName(figure.with)) &&
            (colon == std::string::npos || stand::ReadIdle(cells[4].substr(colon + 1), figure.idle, figure.does)))
        {
            figure.yaw = b[0] * kRadians;
            m_figures.push_back(figure);
            return true;
        }
        return tsv::Fail(error, number, "a place has a radius, a stand yaw and pitch, a shot a point and three times, a figure a yaw; "
                                        "a stand or a shot is named once");
    }

    std::vector<Place> m_places;
    std::vector<Standing> m_stands;
    std::vector<Shot> m_shots;
    std::vector<Figure> m_figures;
};

} // namespace dl::beats
