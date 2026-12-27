// Stands.h - where the people stand in each moment (docs/DESIGN.md 3.11): data/stands.tsv read and checked, and who is there
// as a Day stands. The moments stand still (3.12), so a person has one place in a moment and a row is a place, no walk.
// Condition: one flag of a thread or a favour. The night is the only moment whose people change by what she did; more than
//          one flag a row was rejected, as the order of the rows already says which one wins.
// Gaps:    a row whose place is ? is kept and nobody stands there.
// Plain C++, no Windows: tested without a window (tests/test_talkplay.cpp).
// UNITS: metres; degrees in the file, radians here.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Talk.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <iterator>
#include <sstream>
#include <string>
#include <vector>

namespace dl::stand
{

enum class Idle
{
    Stand,
    Talk,
    Sit,
    Crouch,
    Watch, ///< stands and watches Suzu sing, glad (scene/CastList.h WatchStage)
    Listen, ///< the same with a calm face, and Nagi does not draw their eyes: the church in the ending
};

struct Stand
{
    std::string person;
    day::Moment moment = day::Moment::Noon;
    bool placed = false;
    Vec3 feet{};
    float yaw = 0.0f; ///< UNITS: radians
    Idle idle = Idle::Stand;
    std::string does; ///< a loop of their own in place of that of the idle; "": none
    std::string flag; ///< "": always
    bool negated = false;
};

/// What a person does, as the tables write it: an idle, and after a colon a loop of their own (sit:hear).
inline bool ReadIdle(const std::string& text, Idle& idle, std::string& does)
{
    const char* idles[] = {"stand", "talk", "sit", "crouch", "watch", "listen"};
    const std::size_t colon = text.find(':');
    const auto* found = std::find(std::begin(idles), std::end(idles), text.substr(0, colon));
    if (found == std::end(idles) || colon + 1 == text.size())
    {
        return false;
    }
    idle = static_cast<Idle>(found - std::begin(idles));
    does = colon == std::string::npos ? "" : text.substr(colon + 1);
    return true;
}

/// Where the body is over the feet: of one who sits, kSeat behind them, on the seat.
inline Vec3 BodyOf(const Stand& s)
{
    constexpr float kSeat = 0.45f; // UNITS: metres
    const float back = s.idle == Idle::Sit ? kSeat : 0.0f;
    return {s.feet.x - back * std::sin(s.yaw), s.feet.y, s.feet.z - back * std::cos(s.yaw)};
}

/// UNITS: metres over the ground: a head turns to Nagi from kTurnsNone on, and all the way from kTurnsAll.
inline constexpr float kTurnsAll = 2.5f;
inline constexpr float kTurnsNone = 4.5f;

/// How far the head of someone at `feet`, whose body faces `yaw`, turns toward Nagi at `her` (DESIGN 3.11): at most 45 degrees to
/// a side, all of it within 2.5 m and none beyond 4.5 m. Let go again when she is behind, where the nearer side changes from
/// one to the other. No memory: it moves smoothly because she does. UNITS: radians, positive to the right.
inline float HeadTurn(const Vec3& feet, float yaw, const Vec3& her)
{
    constexpr float kMost = 0.7854f; // at 60 the long neck of the figures looks wrung
    constexpr float kPi = 3.14159265f;
    const float dx = her.x - feet.x;
    const float dz = her.z - feet.z;
    const float turn = std::remainder(std::atan2(dx, dz) - yaw, 2.0f * kPi);
    const float close = std::clamp((kTurnsNone - std::hypot(dx, dz)) / (kTurnsNone - kTurnsAll), 0.0f, 1.0f);
    const float ahead = std::clamp((kPi - std::fabs(turn)) / (kPi - 2.0f * kMost), 0.0f, 1.0f); // 1 up to 90 degrees
    return std::clamp(turn, -kMost, kMost) * close * close * (3.0f - 2.0f * close) * ahead;
}

class Stands
{
  public:
    /// The rows, from the text of data/stands.tsv, every name checked against `people`. On a fault: false, `error` names
    /// the line, and the rows of before are kept.
    bool Parse(const std::string& table, const talk::Talks& people, std::string& error)
    {
        std::vector<Stand> rows;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return Add(rows, cells, number, people, error); });
        if (ok)
        {
            m_rows = rows;
        }
        return ok;
    }

    bool Load(const char* path, const talk::Talks& people, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, people, error);
    }

    const std::vector<Stand>& All() const
    {
        return m_rows;
    }

    /// The people there in `moment` as `day` stands: for each the first row whose condition holds, if it has a place.
    std::vector<const Stand*> There(day::Moment moment, const day::Day& day) const
    {
        std::vector<const Stand*> out;
        std::vector<std::string> done;
        for (const Stand& s : m_rows)
        {
            const bool holds = s.flag.empty() || day.Has(s.flag) != s.negated;
            if (s.moment != moment || !holds || std::find(done.begin(), done.end(), s.person) != done.end())
            {
                continue;
            }
            done.push_back(s.person);
            if (s.placed)
            {
                out.push_back(&s);
            }
        }
        return out;
    }

  private:
    std::vector<Stand> m_rows;

    static bool Add(std::vector<Stand>& rows, const std::vector<std::string>& cells, int number, const talk::Talks& people,
                    std::string& error)
    {
        if (cells.size() != 6)
        {
            return tsv::Fail(error, number, "a stand has six columns: person, moment, stand, yaw, idle, when");
        }
        Stand s;
        s.person = cells[0];
        if (people.FindPerson(s.person) == nullptr || s.person == talk::kPlayer)
        {
            return tsv::Fail(error, number, "no person " + s.person + " to meet in data/people.tsv");
        }
        if (!day::MomentOf(cells[1], s.moment))
        {
            return tsv::Fail(error, number, "a moment is night, noon or evening");
        }
        if (cells[2] != "?" || cells[3] != "?")
        {
            std::istringstream place(cells[2] + " " + cells[3]);
            std::string rest;
            if (!(place >> s.feet.x >> s.feet.y >> s.feet.z >> s.yaw) || (place >> rest) ||
                !std::isfinite(s.feet.x + s.feet.y + s.feet.z + s.yaw))
            {
                return tsv::Fail(error, number, "a place is x y z and a yaw, or ? and ?");
            }
            s.yaw *= 0.017453293f;
            s.placed = true;
        }
        if (!ReadIdle(cells[4], s.idle, s.does))
        {
            return tsv::Fail(error, number, "an idle is stand, talk, sit, crouch, watch or listen, and after a colon a loop of their own");
        }
        s.negated = !cells[5].empty() && cells[5][0] == '!';
        s.flag = cells[5].substr(s.negated ? 1 : 0);
        const std::vector<std::string>& flags = day::Threads();
        if ((s.negated || !s.flag.empty()) && std::find(flags.begin(), flags.end(), s.flag) == flags.end())
        {
            return tsv::Fail(error, number, "no flag of a thread or a favour is called " + s.flag);
        }
        for (const Stand& other : rows)
        {
            if (other.person == s.person && other.moment == s.moment && (other.flag.empty() || (other.flag == s.flag && other.negated == s.negated)))
            {
                return tsv::Fail(error, number, "a row before it is always used first");
            }
        }
        rows.push_back(s);
        return true;
    }
};

} // namespace dl::stand
