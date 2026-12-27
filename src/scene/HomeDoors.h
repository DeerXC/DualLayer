// HomeDoors.h - where the houses of the people on the list stand (docs/DESIGN.md 3.11): the door of each and the panes of its windows,
// from data/doors.tsv (written with the town by the map tool, tools/map/town/homes_tsv.py), and the panes lit once the household is saved. Who lives there and what they say: scene/Homes.h.
// Rows:   door NAME x y z          where she stands to knock
//         pane NAME x y z  width height yaw    one pane that glows: its middle, its size, and the way it faces (0 along +z)
// WHY a table and no kind of thing in the town file: a house is the same in every moment, and only a flag of the game lights it; the
// town file knows moments and no flags. Rejected: a mask for each household, since the masks hold a few states of the whole town.
// Plain C++, no Windows: tested without a window (tests/test_homes.cpp).
// UNITS:  metres; yaw in degrees in the file, radians here.
#pragma once

#include "scene/Homes.h"
#include "scene/Lamps.h"
#include "scene/SceneData.h"
#include "scene/Tsv.h"

#include <cmath>
#include <string>
#include <vector>

namespace dl::home
{

struct Door
{
    std::string home; ///< the person the house goes by (Home::door)
    Vec3 at{};
};

struct Pane
{
    std::string home;
    Vec3 at{};
    float wide = 0.0f;
    float high = 0.0f;
    float yaw = 0.0f;
};

class Doors
{
  public:
    static constexpr float kReach = 1.3f;   ///< nearer than a person: a door is touched
    static constexpr float kStorey = 1.0f;  ///< and on her own floor
    static constexpr float kThick = 0.03f;  ///< of a glowing pane: it lies over the dark glass of the house
    static constexpr float kGlowReach = 60.0f; ///< farther from the eye a pane has no glow in the air

    /// The table; every name has a home in `homes` with one door. On a fault: false, `error` names the line, and nothing is kept.
    bool Parse(const std::string& table, const Homes& homes, std::string& error)
    {
        Doors read;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return read.Add(cells, number, homes, error); });
        *this = ok ? read : Doors{};
        return ok;
    }

    bool Load(const char* path, const Homes& homes, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, homes, error);
    }

    /// The nearest door she can knock at; nullptr for none.
    const Door* InReach(const Vec3& feet) const
    {
        const Door* found = nullptr;
        float nearest = kReach;
        for (const Door& d : m_doors)
        {
            const float away = std::hypot(d.at.x - feet.x, d.at.z - feet.z);
            if (away <= nearest && std::fabs(d.at.y - feet.y) < kStorey)
            {
                nearest = away;
                found = &d;
            }
        }
        return found;
    }

    /// The lit panes of the saved households at `moment`, each with a glow near the eye. Returns the new count.
    int AddLit(const Homes& homes, day::Moment moment, const day::Day& day, const Vec3& eye, scene::SceneObject* out, int count, int capacity) const
    {
        for (const Pane& p : m_panes)
        {
            const Home* home = homes.Find(p.home);
            if (home == nullptr || !Homes::Lit(*home, moment, day) || count + 4 > capacity)
            {
                continue;
            }
            scene::SceneObject o{};
            o.shape = scene::ShapeKind::Cube;
            o.position[0] = p.at.x;
            o.position[1] = p.at.y;
            o.position[2] = p.at.z;
            o.scale[0] = p.wide;
            o.scale[1] = p.high;
            o.scale[2] = kThick;
            o.yaw = p.yaw;
            o.colorSrgb[0] = 1.0f;
            o.colorSrgb[1] = 0.78f;
            o.colorSrgb[2] = 0.45f;
            o.glow = 0.45f; // TUNE
            o.states = 1u << scene::kStateStorm;
            out[count++] = o;
            scene::SceneObject bar = o; // the cross of the window, dark before the light
            bar.colorSrgb[0] = bar.colorSrgb[1] = bar.colorSrgb[2] = 0.10f;
            bar.glow = 0.0f;
            bar.scale[2] = kThick + 0.04f;
            bar.scale[0] = 0.03f;
            out[count++] = bar;
            bar.scale[0] = p.wide;
            bar.scale[1] = 0.03f;
            out[count++] = bar;
            if (std::hypot(p.at.x - eye.x, p.at.z - eye.z) > kGlowReach)
            {
                continue;
            }
            o.shape = scene::ShapeKind::Sphere;
            o.position[1] += 0.35f * p.high; // over the heads of those at the window (scene/Shades.h)
            o.scale[0] = o.scale[1] = o.scale[2] = 2.6f; // TUNE: the glow in the rain before it
            o.checker = scene::kMatHalo;
            o.glow = 0.7f;
            o.shineStrength = 0.15f;
            o.shininess = kNeverOut;
            out[count++] = o;
        }
        return count;
    }

    const std::vector<Door>& Rows() const
    {
        return m_doors;
    }

    const std::vector<Pane>& Panes() const
    {
        return m_panes;
    }

  private:
    std::vector<Door> m_doors;
    std::vector<Pane> m_panes;

    bool Add(const std::vector<std::string>& cells, int number, const Homes& homes, std::string& error)
    {
        constexpr float kRadians = 0.017453293f;
        float at[3] = {};
        float pane[3] = {};
        if (cells.size() < 3 || !tsv::Numbers(cells[2], 3, at))
        {
            return tsv::Fail(error, number, "a row is door or pane, a name and x y z");
        }
        if (homes.Find(cells[1]) == nullptr)
        {
            return tsv::Fail(error, number, "data/homes.tsv has no home of " + cells[1]);
        }
        const Vec3 place{at[0], at[1], at[2]};
        if (cells[0] == "pane" && cells.size() == 4 && tsv::Numbers(cells[3], 3, pane) && pane[0] > 0.0f && pane[1] > 0.0f)
        {
            m_panes.push_back({cells[1], place, pane[0], pane[1], pane[2] * kRadians});
            return true;
        }
        bool second = false;
        for (const Door& d : m_doors)
        {
            second = second || d.home == cells[1];
        }
        if (cells[0] != "door" || cells.size() != 3 || second)
        {
            return tsv::Fail(error, number, "a home has one door, of three cells; a pane has a fourth: its width, height and yaw");
        }
        m_doors.push_back({cells[1], place});
        return true;
    }
};

} // namespace dl::home
