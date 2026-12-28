// Walk.h - Sora's walk at noon (docs/DESIGN.md 3.15): she has just taken the photo Nagi entered by, and walks away along the
// points of its row in data/sora.tsv. She waits at the first point until Nagi is near, walks at one speed, waits again while Nagi
// stands in her way, and stays at the last point, which lies beside the ways Nagi needs.
// A point list and one speed, in place of a search for a way at run time: the ways are few and fixed, and a row can be read,
// moved and tested without the map.
// Plain C++, no Windows: tested without a window (tests/test_sight.cpp).
// UNITS: metres, seconds; yaw in radians, 0 along +z.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <map>
#include <sstream>
#include <string>
#include <vector>

namespace dl::walk
{

inline constexpr float kSpeed = 1.3f;   ///< UNITS: m/s: a child who is going somewhere; Nagi's walk catches up. TUNE: in play
inline constexpr float kNotice = 14.0f; ///< UNITS: metres: she sets off when Nagi is this near
inline constexpr float kInWay = 5.0f;   ///< UNITS: metres: Nagi this near ahead of her: she waits
inline constexpr float kAhead = 0.7f;   ///< the cosine of the angle off her way within which Nagi stands in it: 45 degrees to each side
inline constexpr float kTurn = 6.0f;    ///< UNITS: 1/s: how fast she turns into the next stretch

inline float Apart(const Vec3& a, const Vec3& b)
{
    return std::sqrt((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z));
}

inline constexpr float kRoom = 6.5f;    ///< UNITS: metres: unseen and this near she goes on: well over [sight] stop_distance, so she is off before Nagi comes up. TUNE: 6 .. 8

inline constexpr float kMadeOut = 7.0f; ///< UNITS: metres: her figure as view::InSight takes it, which goes to twice of that. TUNE: 5 .. 10

/// What is looked at of her.
inline Vec3 Breast(const Vec3& feet)
{
    return {feet.x, feet.y + 1.1f, feet.z};
}

/// Before Nagi has said why she keeps away, Sora stands where she can be seen, for the word to have her in the picture. `seen`: Nagi sees her.
/// WHY not without the distance: behind the wall by the hall's only door she stood unseen, Nagi was stopped in the door, and the word never came.
inline bool Stands(bool seen, float distance)
{
    return seen || distance > kRoom;
}

/// The ways of data/sora.tsv by their photo.
class Ways
{
  public:
    /// On a fault: false, `error` names the line, and the ways of before are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        std::map<std::string, std::vector<Vec3>> ways;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return Add(ways, cells, number, error); });
        if (ok)
        {
            m_ways = ways;
        }
        return ok;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    /// nullptr: Sora is not met in this photo.
    const std::vector<Vec3>* Find(const std::string& photo) const
    {
        const auto at = m_ways.find(photo);
        return at == m_ways.end() ? nullptr : &at->second;
    }

  private:
    std::map<std::string, std::vector<Vec3>> m_ways;

    static bool Add(std::map<std::string, std::vector<Vec3>>& ways, const std::vector<std::string>& cells, int number, std::string& error)
    {
        const std::vector<std::string>& photos = day::Photos();
        if (cells.size() != 2 || std::find(photos.begin(), photos.end(), cells[0]) == photos.end() || cells[0][0] != 'N' ||
            ways.count(cells[0]) != 0)
        {
            return tsv::Fail(error, number, "a way has two columns, a photo of the noon, once, and its points");
        }
        std::vector<Vec3> points;
        std::istringstream list(cells[1]);
        std::string point;
        while (std::getline(list, point, ';'))
        {
            std::istringstream in(point);
            Vec3 p{};
            std::string rest;
            if (!(in >> p.x >> p.y >> p.z) || (in >> rest) || (!points.empty() && Apart(points.back(), p) < 0.1f))
            {
                return tsv::Fail(error, number, "a point is x y z, away from the one before it; ; between two points");
            }
            points.push_back(p);
        }
        if (points.size() < 2)
        {
            return tsv::Fail(error, number, "a way has two points or more");
        }
        ways[cells[0]] = points;
        return true;
    }
};

/// Sora on one of the ways.
class Walker
{
  public:
    /// `way` stays alive as long as the walk does; nullptr: she is not there.
    void Start(const std::vector<Vec3>* way)
    {
        m_way = way;
        m_next = 1;
        m_off = false;
        if (way != nullptr)
        {
            m_at = way->front();
            m_yaw = Heading();
        }
    }

    void Update(float dt, const Vec3& nagi)
    {
        if (!There())
        {
            return;
        }
        m_off = m_off || Apart(m_at, nagi) < kNotice;
        if (!m_off || AtEnd())
        {
            return;
        }
        const float heading = Heading();
        m_yaw += std::remainder(heading - m_yaw, 6.2831853f) * (1.0f - std::exp(-kTurn * dt));
        const float ahead = (nagi.x - m_at.x) * std::sin(heading) + (nagi.z - m_at.z) * std::cos(heading);
        // WHY not all that is before her shoulders: Nagi, stopped beside her way, was then waited for, and neither could go on
        if (Apart(m_at, nagi) < kInWay && ahead > kAhead * std::hypot(nagi.x - m_at.x, nagi.z - m_at.z))
        {
            return;
        }
        float left = kSpeed * dt;
        while (left > 0.0f && !AtEnd())
        {
            const Vec3& to = (*m_way)[m_next];
            const float rest = Apart(m_at, to);
            if (rest <= left)
            {
                m_at = to;
                ++m_next;
                left -= rest;
                continue;
            }
            const float part = left / rest;
            m_at = {m_at.x + (to.x - m_at.x) * part, m_at.y + (to.y - m_at.y) * part, m_at.z + (to.z - m_at.z) * part};
            left = 0.0f;
        }
    }

    bool There() const
    {
        return m_way != nullptr;
    }
    bool AtEnd() const
    {
        return m_way == nullptr || m_next >= m_way->size();
    }
    const Vec3& Feet() const
    {
        return m_at;
    }
    float Yaw() const
    {
        return m_yaw;
    }

  private:
    const std::vector<Vec3>* m_way = nullptr;
    std::size_t m_next = 1; ///< the point she walks to
    bool m_off = false;     ///< she has set off
    Vec3 m_at{};
    float m_yaw = 0.0f;

    float Heading() const
    {
        const Vec3& to = (*m_way)[m_next];
        return std::atan2(to.x - m_at.x, to.z - m_at.z);
    }
};

} // namespace dl::walk
