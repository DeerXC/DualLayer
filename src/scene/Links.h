// Links.h - the ways that are not walked (docs/DESIGN.md 3.7): E at one end of a link, and she is at the other. The links are the
// rows of data/links.tsv, which says what a column holds.
// Offer:    she stands within kReach of an end and looks the way the end asks for, so the prompt comes at the door and turned to it,
//           and is not there again as she arrives: she then looks away from the door she came through.
// Take:     the links hold which of them she has gone there by (the way back does not count), and a row may ask for that: its column
//           `after` names a link that has to be taken before, or, with a !, one that must not be yet. It is not saved and
//           Restart forgets it: in a game that is loaded the first way goes by the room again, which does no harm.
// Passage:  one link being taken; the game gives her no input while it is Busy.
//             fade    black comes (kOut), she is moved while nothing is seen (kDark), the picture comes back (kIn)
//             ladder  she is seen: under the short black of the first view she is put at its foot (kStand), her hands take it (kGrip), she
//                     goes up at kClimb (Height; Feet is where she is), and under a second black (Leaves) she is put on the upper floor.
//                     WHY not to the last rung in sight: over the upper floor the stiles end below her hands, which then hold nothing.
//                     Skip leaves out a part of the middle, whole loops of the motion, so that she goes on in the pose she had.
//                     The way back down a ladder is a fade. WHY: no motion turns her round at the edge and lowers her onto the rungs
// View:     how a ladder is seen: rows `view` of the table, each from its height on.
// Plain C++, no Windows: tested without a window (tests/test_links.cpp); the solver of the ways walks the same table (tests/test_route.cpp).
// UNITS: metres, seconds; degrees in the file (yaw 0 north, 90 east), radians here.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <sstream>
#include <string>
#include <vector>

namespace dl::link
{

inline constexpr float kReach = 1.0f;  ///< UNITS: metres on the ground from the feet to an end, over the rail of the trap too (test_route TestWalkedUpTo). TUNE: 0.7 .. 1.2
inline constexpr float kLevel = 0.5f;  ///< UNITS: metres: an end is on her floor when it is this near to her height
inline constexpr float kFacing = 1.0f; ///< UNITS: radians to each side of the way the end asks for (about 57 degrees)
inline constexpr float kOut = 0.35f;   ///< UNITS: seconds to black. TUNE: 0.25 .. 0.5
inline constexpr float kDark = 0.25f;  ///< UNITS: seconds of black: the camera finds its place behind her
inline constexpr float kIn = 0.45f;    ///< UNITS: seconds back from black. TUNE: 0.3 .. 0.6
inline constexpr float kClimb = 0.22f; ///< UNITS: m/s up a ladder. TUNE: with its motion (its cycle: data/clockwork.tsv `climb`)
inline constexpr float kEase = 0.25f;  ///< UNITS: seconds from a stand to kClimb
inline constexpr float kStand = 0.3f;  ///< UNITS: seconds before she stands at the foot: the picture is black by then (FramedShot::kBlink)
inline constexpr float kGrip = 0.8f;   ///< UNITS: seconds in which hands and feet take the ladder (data/motion/player.toml, move.climb_in)
inline constexpr float kShort = 0.6f;  ///< UNITS: metres under the upper floor that she is taken off the ladder: her hands are at the ends of the stiles
inline constexpr float kCycle = 0.48f; ///< UNITS: metres of a ladder in one loop of the climb's motion (data/clockwork.tsv `climb`)

enum class Kind
{
    Fade,
    Ladder
};

struct End
{
    Vec3 feet{};
    float yaw = 0.0f;
};

/// A link in one of its directions.
struct Way
{
    std::string name;
    Kind kind = Kind::Fade;
    End from;
    End to;
    std::string verb; ///< of its prompt
    std::string after{}; ///< the link that has to be taken before; empty for none
    bool until = false;  ///< `after` must not be taken yet
    bool back = false;   ///< the way back of its row
};

/// A view of her on a ladder.
struct View
{
    std::string link;
    Vec3 eye{};
    Vec3 at{};
    float height = 0.0f; ///< UNITS: metres over the foot of the ladder: it is shown from there on
};

class Links
{
  public:
    /// On a fault: false, `error` names the line, and the links of before are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        Links read;
        bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                               { return read.Add(cells, number, error); });
        for (const View& view : read.m_views)
        {
            if (ok && !Holds(read.m_names, view.link))
            {
                error = "a view: no link is named " + view.link;
                ok = false;
            }
        }
        for (const Way& way : read.m_ways)
        {
            if (ok && !way.after.empty() && !Holds(read.m_names, way.after))
            {
                error = "link " + way.name + ": no link is named " + way.after;
                ok = false;
            }
        }
        if (ok)
        {
            *this = read;
        }
        return ok;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    /// The way that E takes from `feet`, looking along `yaw`: the nearest one of those offered; nullptr for none.
    const Way* Offer(const Vec3& feet, float yaw) const
    {
        const Way* best = nullptr;
        float nearest = kReach;
        for (const Way& way : m_ways)
        {
            const Vec3& at = way.from.feet;
            const float away = std::hypot(feet.x - at.x, feet.z - at.z);
            const float turn = std::fabs(std::remainder(yaw - way.from.yaw, 2.0f * kPi));
            if (Open(way) && away <= nearest && std::fabs(feet.y - at.y) <= kLevel && turn <= kFacing)
            {
                nearest = away;
                best = &way;
            }
        }
        return best;
    }

    /// She goes by `way`.
    void Take(const Way& way)
    {
        if (!way.back && !Holds(m_taken, way.name))
        {
            m_taken.push_back(way.name);
        }
    }

    /// Another game begins, a new one or a saved one: no link is taken yet.
    void Restart()
    {
        m_taken.clear();
    }

    /// Whether what `way` asks for holds with the links taken so far.
    bool Open(const Way& way) const
    {
        return way.after.empty() || Holds(m_taken, way.after) != way.until;
    }

    /// The view of the ladder `link` with her at `height`: the last one that begins at or under it; nullptr for none.
    const View* ViewAt(const std::string& link, float height) const
    {
        const View* seen = nullptr;
        for (const View& view : m_views)
        {
            seen = view.link == link && view.height <= height ? &view : seen;
        }
        return seen;
    }

    /// Every way of the links that have their places, a link that goes both ways twice.
    const std::vector<Way>& Ways() const
    {
        return m_ways;
    }

  private:
    static constexpr float kPi = 3.14159265f;
    std::vector<std::string> m_names; ///< of every row, those without a place too
    std::vector<Way> m_ways;
    std::vector<View> m_views; ///< of one link in the order of their heights
    std::vector<std::string> m_taken; ///< Take

    static bool Holds(const std::vector<std::string>& names, const std::string& name)
    {
        return std::find(names.begin(), names.end(), name) != names.end();
    }

    static bool ParseEnd(const std::string& cell, End& end)
    {
        std::istringstream in(cell);
        std::string rest;
        if (!(in >> end.feet.x >> end.feet.y >> end.feet.z >> end.yaw) || (in >> rest))
        {
            return false;
        }
        end.yaw *= kPi / 180.0f;
        return true;
    }

    bool Add(const std::vector<std::string>& cells, int number, std::string& error)
    {
        if (cells.size() == 5 && cells[1] == "view")
        {
            float eye[3]{};
            float at[3]{};
            float height = 0.0f;
            if (!tsv::Numbers(cells[2], 3, eye) || !tsv::Numbers(cells[3], 3, at) || !tsv::Numbers(cells[4], 1, &height))
            {
                return tsv::Fail(error, number, "a view is link, view, x y z of the eye, x y z it looks at, and the height it begins at");
            }
            m_views.push_back({cells[0], {eye[0], eye[1], eye[2]}, {at[0], at[1], at[2]}, height});
            return true;
        }
        if (cells.size() != 7 || !day::IsName(cells[0]) || Holds(m_names, cells[0]))
        {
            return tsv::Fail(error, number, "a link has seven columns, and its name once");
        }
        if ((cells[1] != "fade" && cells[1] != "ladder") || cells[4].empty() || cells[4] == "-" || cells[5].empty() || cells[6].empty())
        {
            return tsv::Fail(error, number, "a link is a fade or a ladder, with the prompt of the way there, and of the way back and the link before it, or - for none");
        }
        m_names.push_back(cells[0]);
        Way there{cells[0], cells[1] == "fade" ? Kind::Fade : Kind::Ladder, {}, {}, cells[4]};
        if (cells[6] != "-")
        {
            there.until = cells[6][0] == '!'; // no cell is empty here (above)
            there.after = cells[6].substr(there.until ? 1 : 0);
        }
        const bool from = cells[2] == "?" || ParseEnd(cells[2], there.from);
        const bool to = cells[3] == "?" || ParseEnd(cells[3], there.to);
        if (!from || !to)
        {
            return tsv::Fail(error, number, "an end is x y z yaw, or ? while it has no place");
        }
        if (cells[2] == "?" || cells[3] == "?")
        {
            return true;
        }
        m_ways.push_back(there);
        if (cells[5] != "-")
        {
            const auto turned = [](const End& end) { return End{end.feet, end.yaw + kPi}; };
            m_ways.push_back({there.name, Kind::Fade, turned(there.to), turned(there.from), cells[5], there.after, there.until, true});
        }
        return true;
    }
};

/// One link being taken.
class Passage
{
  public:
    /// Does nothing while another one is being taken.
    void Begin(const Way& way)
    {
        if (m_busy)
        {
            return;
        }
        m_way = way;
        m_busy = true;
        m_moved = false;
        m_time = 0.0f;
        m_moveAt = way.kind == Kind::Fade ? kOut : kStand + kGrip + (Rise() - kShort) / kClimb + 0.5f * kEase;
        m_end = way.kind == Kind::Fade ? kOut + kDark + kIn : m_moveAt;
    }

    /// True in the one frame in which she is to be put at Taken().to.
    bool Update(float dt)
    {
        if (!m_busy)
        {
            return false;
        }
        m_time += dt;
        const bool moves = !m_moved && m_time >= m_moveAt;
        if (moves)
        {
            m_moved = true;
            m_time = m_moveAt; // WHY: a long frame would pass over the black, and the move would be seen
        }
        m_busy = m_time < m_end;
        return moves;
    }

    bool Busy() const
    {
        return m_busy;
    }
    /// The link taken last.
    const Way& Taken() const
    {
        return m_way;
    }
    /// How black the picture is, 0 to 1.
    float Black() const
    {
        if (!m_busy || m_way.kind != Kind::Fade)
        {
            return 0.0f;
        }
        return std::clamp(std::min(m_time / kOut, (m_end - m_time) / kIn), 0.0f, 1.0f);
    }

    /// On a ladder, from the press of E until she stands on the floor over it.
    bool Climbs() const
    {
        return m_busy && m_way.kind == Kind::Ladder;
    }
    /// The passage has her body: she is at Feet, turned to the ladder.
    bool Carries() const
    {
        return Climbs() && m_time >= kStand;
    }
    /// Her hands and feet are on the ladder: the motion of the climb, by Height.
    bool Holds() const
    {
        return Carries();
    }

    /// UNITS: metres over the foot of the ladder. It alone moves her and her motion, so a hand never slides on its rung.
    float Height() const
    {
        const float t = std::max(0.0f, m_time - kStand - kGrip);
        return t < kEase ? 0.5f * kClimb * t * t / kEase : kClimb * (t - 0.5f * kEase);
    }

    /// The picture has to be black when the passage ends: from now on it goes there.
    bool Leaves() const
    {
        return Climbs() && m_time >= m_moveAt - kStand;
    }

    /// `loops` of the motion are left out; to be called while nothing is seen.
    void Skip(int loops)
    {
        m_time = std::min(m_time + static_cast<float>(loops) * kCycle / kClimb, m_moveAt - kStand);
    }

    /// The rest is left out: the next Update puts her at the end. To be called while the picture is black.
    void Arrive()
    {
        m_time = m_moveAt;
    }

    /// Her feet on a ladder: over its foot.
    Vec3 Feet() const
    {
        const Vec3& foot = m_way.from.feet;
        return {foot.x, foot.y + Height(), foot.z};
    }

  private:
    Way m_way;
    bool m_busy = false;
    bool m_moved = false;
    float m_time = 0.0f;
    float m_moveAt = 0.0f;
    float m_end = 0.0f;

    float Rise() const
    {
        return m_way.to.feet.y - m_way.from.feet.y;
    }
};

} // namespace dl::link
