// Passing.h - what is said as Nagi comes past a place (docs/DESIGN.md 10.1): data/passing.tsv names a sequence of data/beats.tsv, when
// it holds and where. The long ways are walked several times; a line of one's own for before and after a rescue shows that they changed.
// Once:   each is said once in a game that runs. The save keeps no record of it: after a load a line may come a second time, which costs
//         less than one more key in every save.
// Order:  one a frame at most, the first row that holds. The game asks only while nothing else speaks or shows (TownSession::SayInPassing).
// Rejected: places in data/beats.tsv itself, because its steps come in order and these come in any.
// Rows:   name, when (as in data/aims.tsv), x y z, the radius; split by tabs. A name may have several rows: said at the first of them.
// Plain C++, no Windows: tested without a window (tests/test_passing.cpp).
// UNITS: metres.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"

#include <cmath>
#include <set>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace dl::passing
{

inline constexpr float kOneFloor = 1.5f; ///< UNITS: metres up or down within which she is on the floor of the place

struct Passing
{
    std::string name; ///< the sequence of data/beats.tsv
    std::vector<std::string> when;
    Vec3 at{};
    float radius = 0.0f;
};

class Passings
{
  public:
    /// The rows of data/passing.tsv. On a fault: false, `error` names the line, and what was read before stays.
    bool Parse(const std::string& table, std::string& error)
    {
        std::vector<Passing> rows;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return Add(rows, cells, number, error); });
        if (ok)
        {
            m_rows = std::move(rows);
        }
        return ok;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    const std::vector<Passing>& Rows() const
    {
        return m_rows;
    }

    /// The sequence to begin with her feet at `feet`, nullptr for none. It counts as said from here on.
    const std::string* Said(const Vec3& feet, const day::Day& day, day::Moment moment)
    {
        for (const Passing& p : m_rows)
        {
            const bool there = std::hypot(feet.x - p.at.x, feet.z - p.at.z) <= p.radius && std::fabs(feet.y - p.at.y) <= kOneFloor;
            if (there && m_said.count(p.name) == 0 && day::Holds(p.when, day, moment))
            {
                m_said.insert(p.name);
                return &p.name;
            }
        }
        return nullptr;
    }

    /// A new game, or another one goes on.
    void Restart()
    {
        m_said.clear();
    }

  private:
    std::vector<Passing> m_rows;
    std::set<std::string> m_said;

    static bool Add(std::vector<Passing>& rows, const std::vector<std::string>& cells, int number, std::string& error)
    {
        Passing p;
        if (cells.size() != 4 || !day::IsName(cells[0]) || cells[1].empty() || !day::ReadConditions(cells[1], p.when))
        {
            return tsv::Fail(error, number, "a row has four columns split by tabs: name, when, x y z, radius");
        }
        p.name = cells[0];
        std::istringstream at(cells[2]);
        std::istringstream radius(cells[3]);
        std::string rest;
        if (!(at >> p.at.x >> p.at.y >> p.at.z) || at >> rest || !(radius >> p.radius) || radius >> rest || p.radius <= 0.0f)
        {
            return tsv::Fail(error, number, "the place is x y z and the radius is more than 0");
        }
        rows.push_back(p);
        return true;
    }
};

} // namespace dl::passing
