// Ties.h - a line untied in one place and tied in another (docs/DESIGN.md 3.6, 8.8), a thing carried or changed the same way (8.6),
// and what the storm makes of where each is by the night (3.14).
// Line:     one end is fixed, the other is tied to one of a few places (data/ties.tsv). Untied, it is in her hands; tied,
//           the place goes into the Day with the moment (Day::Move), so noon carries into the evening and the night
//           by the one rule of Day::Where and nothing is kept here but what her hands hold.
// Left:     a line let go of without a new place (she leaves the moment, or walks off farther than the line is long)
//           is tied by the festival people to its first place, the tallest pole: the try that fails in 8.8. In the evening
//           the pole is bent, and nobody ties anything to it: the bunting stays where it fell (Line::fallen), in the Day as
//           `loose`, and she can pick it up there. That night has no flags on the pole (FlagsLeft).
// Bare:     a line whose fixed end is `-` is no rope but a thing by itself (the keg, the candles). Its places are where it can stand:
//           taken up and put down it goes the way of a line, and with both places at one spot E changes the first for the other,
//           once: with no word of it, a second press would undo the first.
//           Nothing holds it back, so it slips out of her hands only when she leaves the moment.
// Aerial:   the wind rises between the moments, so what hangs on the aerial in one moment has bent it by the next: at noon
//           it is straight, in the evening bent by noon's line, at night by noon's or the evening's. Untying it in the
//           evening is therefore too late. A knot on it has a second place for the bent pole.
// Kept:     what a favour saves (Kept, 8.6): the storm asks the table for the thing with the facts of the place its line is at by the
//           night. When the result is the one that saves it (for most: no rule takes it), its favour's flag is set.
// Rules:    Storm() reads the table of the day (scene/Ledger.h) for the aerial and the things kept, and gives their flags. It is worked
//           out anew on each return to the night, so tying the line back undoes the rescue, with no history.
// Plain C++, no Windows: tested without a window (tests/test_ties.cpp). UNITS: metres.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Ledger.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <iterator>
#include <sstream>
#include <string>
#include <vector>

namespace dl::tie
{

inline constexpr float kReach = 1.7f; ///< UNITS: metres on the ground from the feet to a knot, as for a handle (Things.h)
inline constexpr float kRise = 2.6f;  ///< UNITS: metres over the feet up to which a knot is reached with the arms up
/// UNITS: metres from the side of a thing within which it is not put down. Farther off the solid of it moves the body aside, as a wall does.
/// WHY not the whole radius of the body (0.35): walked up to straight, the place was too near just as she stood at it, and E did nothing.
inline constexpr float kAside = 0.10f;
inline constexpr float kSlack = 3.0f; ///< UNITS: metres the line reaches past its farthest place before it slips away

inline constexpr float kFloor = 0.5f; ///< UNITS: metres up or down from the feet at which a rope on the ground is still picked up

inline constexpr const char* kEavesFact = "under the eaves"; ///< the same: a thing of one spot is hung there for good (Act::Hang)
inline constexpr const char* kLoose = "loose"; ///< the row of data/ties.tsv, and in the Day in place of the name of a place: let go of in the evening, it lies on the ground
inline constexpr const char* kAerialFact = "the aerial's line"; ///< tools/map/island/rules.py FACTS

/// What one line saves.
struct Kept
{
    const char* line;   ///< its name in data/ties.tsv
    const char* thing;  ///< tools/map/island/rules.py THINGS: at the first place of the line
    const char* moved;  ///< the same at any other place: another thing where the one was changed for the other
    const char* result; ///< rules.py RESULTS: the one that saves it; "": it is saved when no rule takes it
    const char* flag;   ///< of the Day (scene/Day.h): the storm has left it whole
    const char* shown;  ///< the thing of the town file that shows it: open when it is saved, and for a bare line where it was moved
};
inline constexpr Kept kKept[] = {{"awning_rope", "the awning", "the awning", "", "awning", "awning night"},
                                 {"loft_keg", "the barrel", "the barrel", "", "barrel", "loft keg"},
                                 {"door_candles", "a candle", "a lamp under glass", "lit", "candles", "door candles"},
                                 {"door_lantern", "a candle", "a candle", "lit", "lantern", "door lantern"}};

struct Place
{
    std::string name;
    Vec3 knot{};
    Vec3 bent{}; ///< the knot once the wind has bent the aerial; the same as `knot` on anything else
    std::vector<std::string> facts;
    float post = 0.0f; ///< UNITS: metres: the radius of what it is tied round; 0: the turns are not drawn. Of a bare line: of the ground it takes up

    bool Has(const char* fact) const
    {
        return std::find(facts.begin(), facts.end(), fact) != facts.end();
    }
};

struct Line
{
    std::string name;
    bool placed = false; ///< every knot has its numbers: the line is in the game
    Vec3 end{};          ///< the fixed end
    std::vector<Place> places;
    bool bare = false; ///< no rope: a thing by itself
    std::vector<Vec3> fallen; ///< its way over the ground once it was let go of in the evening, the loose end last; empty: somebody ties it again

    /// What it saves; nullptr: nothing, it is a bunting with flags on it.
    const tie::Kept* Saves() const
    {
        const auto* k = std::find_if(std::begin(kKept), std::end(kKept), [this](const tie::Kept& one) { return name == one.line; });
        return k != std::end(kKept) ? k : nullptr;
    }

    /// The storm has left what it saves whole (Storm).
    bool Kept(const day::Day& day) const
    {
        return Saves() != nullptr && day.Has(Saves()->flag);
    }

    /// Its places are one spot: E changes what stands there.
    bool Changes() const
    {
        return bare && places[0].knot.x == places[1].knot.x && places[0].knot.z == places[1].knot.z;
    }

    const Place* Find(const std::string& place) const
    {
        for (const Place& p : places)
        {
            if (p.name == place)
            {
                return &p;
            }
        }
        return nullptr;
    }
    /// It lies on the ground in `moment`.
    bool Lies(const day::Day& day, day::Moment moment) const
    {
        return !fallen.empty() && day.Where(name, moment) == kLoose;
    }

    /// Where the line is tied in `moment`: where the Day says, else the first place. Loose in the evening (kLoose), it is where noon left it:
    /// a line tied to the lamp at noon after that still saves the pole.
    const Place& Tied(const day::Day& day, day::Moment moment) const
    {
        const std::string at = day.Where(name, moment);
        const Place* p = Find(at == kLoose ? day.Where(name, day::Moment::Noon) : at);
        return p != nullptr ? *p : places.front();
    }
};

enum class Act
{
    None,
    Untie,
    Tie,
    TakeUp,  ///< a bare line: the thing goes into her hands; a rope: from the ground, where it lies loose
    PutDown, ///< and out of them
    Change,  ///< a bare line of one spot: the one thing for the other
    Hang     ///< the same, from the open to under the eaves. WHY no way back: a second press of E would undo the first result of the game
};

/// The scene of data/beats.tsv for a try with `line` that did not help. `inHand`: she left the moment `left` with it untied, tied nowhere.
/// WHY the evening is late even then: the wind has bent the pole by that hour, so another place for the line would not have helped either. One
/// reason is told, the one that has to change first (DESIGN 8.8).
inline std::string VainScene(const std::string& line, bool inHand, day::Moment left)
{
    return line + (inHand && left != day::Moment::Evening ? "_loose" : "_late");
}

class Ties;
inline bool AerialBent(const Ties& ties, const day::Day& day, day::Moment moment);

class Ties
{
  public:
    /// The lines, from the text of data/ties.tsv. On a fault: false, `error` names the line of the file, and the lines of
    /// before are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        std::vector<Line> lines;
        std::vector<int> unplaced; // by line: how many knots have no numbers yet
        const bool ok = tsv::EachRow(
            table,
            [&](const std::vector<std::string>& cells, int number)
            {
                if (cells.size() != 5)
                {
                    return tsv::Fail(error, number, "a row has five columns: line, place, knot, facts, post");
                }
                if (!day::IsName(cells[0]) || !day::IsName(cells[1]))
                {
                    return tsv::Fail(error, number, "a line and a place are named with letters, digits and _");
                }
                Vec3 knot{};
                const bool bare = cells[1] == "end" && cells[2] == "-";
                const bool placed = cells[2] != "?";
                if (cells[1] == kLoose)
                {
                    return Fallen(lines, cells, number, error);
                }
                const std::size_t cut = cells[2].find('/');
                if (placed && !bare && !Numbers(cells[2].substr(0, cut), knot))
                {
                    return tsv::Fail(error, number, "a knot is x y z, or ? (an end: or -)");
                }
                Vec3 bent = knot;
                if (cut != std::string::npos &&
                    (!Numbers(cells[2].substr(cut + 1), bent) || cells[3].find(kAerialFact) == std::string::npos))
                {
                    return tsv::Fail(error, number, "a second knot is x y z, for a place on the aerial");
                }
                if (lines.empty() || lines.back().name != cells[0])
                {
                    if (cells[1] != "end")
                    {
                        return tsv::Fail(error, number, "a line starts with its row `end`");
                    }
                    for (const Line& l : lines)
                    {
                        if (l.name == cells[0])
                        {
                            return tsv::Fail(error, number, "the rows of a line stand together");
                        }
                    }
                    lines.push_back({cells[0], false, knot, {}, bare});
                    unplaced.push_back(placed ? 0 : 1);
                    return (cells[3].empty() && cells[4].empty()) || tsv::Fail(error, number, "the fixed end has no facts and no post");
                }
                if (cells[1] == "end" || lines.back().Find(cells[1]) != nullptr)
                {
                    return tsv::Fail(error, number, "a place is named once in a line");
                }
                float post = 0.0f;
                std::istringstream radius(cells[4]);
                if (!cells[4].empty() && (!(radius >> post) || !radius.eof() || !(post > 0.0f && post < 2.0f)))
                {
                    return tsv::Fail(error, number, "a post is its radius in metres, or empty");
                }
                lines.back().places.push_back({cells[1], knot, bent, Facts(cells[3]), post});
                unplaced.back() += placed ? 0 : 1;
                return true;
            });
        if (!ok)
        {
            return false;
        }
        for (std::size_t i = 0; i < lines.size(); ++i)
        {
            if (lines[i].places.size() < 2)
            {
                error = lines[i].name + ": a line can be tied to two places at least";
                return false;
            }
            if (lines[i].bare && lines[i].Saves() == nullptr)
            {
                error = lines[i].name + ": a line without a rope is a thing of the town, named in kKept";
                return false;
            }
            lines[i].placed = unplaced[i] == 0;
        }
        m_lines = lines;
        m_held = -1;
        return true;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    const std::vector<Line>& All() const
    {
        return m_lines;
    }

    /// Where a line tied to `place` ends in `moment`.
    Vec3 KnotIn(const Place& place, const day::Day& day, day::Moment moment) const
    {
        return AerialBent(*this, day, moment) ? place.bent : place.knot;
    }

    /// The line in her hands; nullptr: none.
    const Line* Held() const
    {
        return m_held < 0 ? nullptr : &m_lines[static_cast<std::size_t>(m_held)];
    }

    /// The knot that E would work on and the radius of its post; false when it would do nothing.
    bool KnotAt(const Vec3& feet, day::Moment moment, const day::Day& day, Vec3& knot, float& post) const
    {
        int line = -1;
        const Place* place = nullptr;
        if (Nearest(feet, moment, day, line, place) == Act::None)
        {
            return false;
        }
        const Line& l = m_lines[static_cast<std::size_t>(line)];
        const bool lies = m_held < 0 && l.Lies(day, moment);
        knot = lies ? l.fallen.back() : KnotIn(*place, day, moment);
        post = lies ? 0.0f : place->post;
        return true;
    }

    /// What E would do for a body with its feet at `feet`: nothing in the night, where no act changes anything (DESIGN 3.3).
    Act Offer(const Vec3& feet, day::Moment moment, const day::Day& day) const
    {
        int line = -1;
        const Place* place = nullptr;
        return Nearest(feet, moment, day, line, place);
    }

    /// E: does what Offer says; the act done.
    Act Use(const Vec3& feet, day::Moment moment, day::Day& day)
    {
        int line = -1;
        const Place* place = nullptr;
        const Act act = Nearest(feet, moment, day, line, place);
        if (act == Act::Untie || act == Act::TakeUp)
        {
            m_held = line;
        }
        else if (act == Act::Tie || act == Act::PutDown)
        {
            TieTo(*place, moment, day);
        }
        else if (act == Act::Change || act == Act::Hang)
        {
            m_held = line;
            TieTo(Held()->places[1], moment, day);
        }
        return act;
    }

    /// The nearest knot to `feet` where the rope in her hands, or the one that E would untie, could go other than where it was; nullptr: no such rope.
    const Vec3* NextKnot(const Vec3& feet, day::Moment moment, const day::Day& day) const
    {
        int line = m_held;
        const Place* place = nullptr;
        if (line < 0 && Nearest(feet, moment, day, line, place) != Act::Untie)
        {
            return nullptr;
        }
        const Line* held = &m_lines[static_cast<std::size_t>(line)];
        const Vec3* next = nullptr;
        for (std::size_t i = 0; !held->bare && i < held->places.size(); ++i)
        {
            const Place& p = held->places[i];
            if (&p != &held->Tied(day, moment) && (next == nullptr || Ground(p.knot, feet) < Ground(*next, feet)))
            {
                next = &p.knot;
            }
        }
        return next;
    }

    /// Once a frame: a line held by a body that walked off too far slips out of her hands (LetGo). True when it did.
    bool Update(const Vec3& feet, day::Moment moment, day::Day& day)
    {
        const Line* held = Held();
        if (held == nullptr || held->bare)
        {
            return false;
        }
        float longest = 0.0f;
        for (const Place& p : held->places)
        {
            longest = std::max(longest, Ground(held->end, p.knot));
        }
        return Ground(held->end, feet) > longest + kSlack && LetGo(moment, day);
    }

    /// The hands are emptied without a knot of hers: the festival people tie the line where it was as this moment began
    /// (at its first place, or where noon left it for the evening); the bunting in the evening stays on the ground. True when there
    /// was a line in them.
    bool LetGo(day::Moment moment, day::Day& day)
    {
        const Line* held = Held();
        if (held == nullptr)
        {
            return false;
        }
        day.Unmove(held->name, moment);
        if (moment == day::Moment::Evening && !held->fallen.empty())
        {
            day.Move(held->name, moment, kLoose);
        }
        m_held = -1;
        return true;
    }

  private:
    std::vector<Line> m_lines;
    int m_held = -1; ///< an index into m_lines; -1: the hands are empty

    static float Ground(const Vec3& a, const Vec3& b)
    {
        return std::hypot(a.x - b.x, a.z - b.z);
    }

    Act Nearest(const Vec3& feet, day::Moment moment, const day::Day& day, int& line, const Place*& place) const
    {
        Act act = Act::None;
        float best = 2.0f * kReach;
        for (std::size_t i = 0; i < m_lines.size() && moment != day::Moment::Night; ++i)
        {
            const Line& l = m_lines[i];
            const bool inHand = m_held == static_cast<int>(i);
            if (!l.placed || (m_held >= 0 && !inHand))
            {
                continue; // the hands are full of another line
            }
            if (!inHand && l.Lies(day, moment))
            {
                const float off = Ground(l.fallen.back(), feet);
                if (off <= kReach && off < best && std::fabs(l.fallen.back().y - feet.y) < kFloor)
                {
                    best = off;
                    act = Act::TakeUp;
                    line = static_cast<int>(i);
                    place = &l.Tied(day, moment);
                }
                continue;
            }
            for (const Place& p : l.places)
            {
                const bool hangs = l.Changes() && l.places[1].Has(kEavesFact);
                if (l.Changes() && l.Tied(day, moment).name == l.places[1].name)
                {
                    break; // changed for good
                }
                const Vec3 knot = KnotIn(p, day, moment);
                const float up = knot.y - feet.y;
                const float middle = Ground(knot, feet);
                const float off = l.bare ? std::max(0.0f, middle - p.post) : middle; // a thing is reached from its side
                if (inHand && l.bare && middle < p.post + kAside)
                {
                    continue; // she stands where it would be
                }
                // in her hands, the place it came from comes last: with both in reach, E moves it on (the ring is two metres from the pole)
                const float rank = inHand && &p == &l.Tied(day, moment) ? off + kReach : off;
                if (off > kReach || rank > best || up < 0.0f || up > kRise || (!inHand && &p != &l.Tied(day, moment)))
                {
                    continue;
                }
                best = rank;
                act = hangs ? Act::Hang : l.Changes() ? Act::Change : l.bare ? (inHand ? Act::PutDown : Act::TakeUp) : inHand ? Act::Tie : Act::Untie;
                line = static_cast<int>(i);
                place = &p;
            }
        }
        return act;
    }

    void TieTo(const Place& place, day::Moment moment, day::Day& day)
    {
        const Line& l = *Held();
        day.Unmove(l.name, moment);
        if (l.Tied(day, moment).name != place.name) // else back where the hours before left it: no act, and noon carries into this moment again
        {
            day.Move(l.name, moment, place.name);
        }
        m_held = -1;
    }

    /// The row `loose` of the last line.
    static bool Fallen(std::vector<Line>& lines, const std::vector<std::string>& cells, int number, std::string& error)
    {
        if (lines.empty() || lines.back().name != cells[0] || lines.back().bare || !lines.back().fallen.empty() || !cells[3].empty() || !cells[4].empty())
        {
            return tsv::Fail(error, number, "loose is once in the rows of a rope, with no facts and no post");
        }
        std::istringstream way(cells[2]);
        std::string point;
        Vec3 at{};
        while (std::getline(way, point, '/'))
        {
            if (!Numbers(point, at))
            {
                return tsv::Fail(error, number, "a rope on the ground is x y z / x y z ..");
            }
            lines.back().fallen.push_back(at);
        }
        return lines.back().fallen.size() >= 2 || tsv::Fail(error, number, "a rope on the ground has two points at least");
    }

    static bool Numbers(const std::string& text, Vec3& out)
    {
        std::istringstream in(text);
        std::string rest;
        return static_cast<bool>(in >> out.x >> out.y >> out.z) && !(in >> rest) && std::isfinite(out.x) && std::isfinite(out.y) &&
               std::isfinite(out.z);
    }

    static std::vector<std::string> Facts(const std::string& text)
    {
        std::vector<std::string> out;
        std::istringstream in(text);
        std::string fact;
        while (std::getline(in, fact, ','))
        {
            const std::size_t from = fact.find_first_not_of(' ');
            if (from != std::string::npos)
            {
                out.push_back(fact.substr(from, fact.find_last_not_of(' ') - from + 1));
            }
        }
        return out;
    }
};

/// Something has hung on the aerial in a moment before `moment`, and the wind has bent it.
inline bool AerialBent(const Ties& ties, const day::Day& day, day::Moment moment)
{
    for (const Line& l : ties.All())
    {
        const bool noon = l.Tied(day, day::Moment::Noon).Has(kAerialFact);
        const bool evening = l.Tied(day, day::Moment::Evening).Has(kAerialFact);
        if ((moment != day::Moment::Noon && noon) || (moment == day::Moment::Night && evening))
        {
            return true;
        }
    }
    return false;
}

/// The storm has left torn bunting on the aerial: a line was on it as the night came, not taken off in the evening.
inline bool FlagsLeft(const Ties& ties, const day::Day& day)
{
    const auto on = [&day](const Line& l) { return l.Tied(day, day::Moment::Night).Has(kAerialFact) && day.Where(l.name, day::Moment::Night) != kLoose; };
    return std::any_of(ties.All().begin(), ties.All().end(), on);
}

/// The facts of a place as the bits of the table; a fact the table does not name has none.
inline ledger::Facts BitsOf(const Place& place, const ledger::Table& rules)
{
    unsigned bits = 0;
    for (std::size_t i = 0; i < rules.facts.size() && i < ledger::kMaxFacts; ++i)
    {
        bits |= place.Has(rules.facts[i].c_str()) ? 1u << i : 0u;
    }
    return static_cast<ledger::Facts>(bits);
}

/// The night after the storm, worked out from the Day by the table of the day (DESIGN 3.14): the flag `aerial` of the thread
/// is set when the radio is received and cleared when it is noise; the flag of a favour is set when what it saves is whole (Kept).
/// False, with `error`, when the table does not name what is asked of it; the Day is then as it was.
inline bool Storm(const Ties& ties, const ledger::Table& rules, day::Day& day, std::string& error)
{
    const auto index = [&error](const std::vector<std::string>& names, const char* name)
    {
        const std::size_t i = static_cast<std::size_t>(std::find(names.begin(), names.end(), name) - names.begin());
        if (i == names.size())
        {
            error = std::string("the rules of the day do not name ") + name;
        }
        return i;
    };
    const std::size_t aerial = index(rules.things, "the aerial");
    const std::size_t line = index(rules.facts, kAerialFact);
    const std::size_t received = index(rules.results, "received");
    if (aerial >= rules.things.size() || line >= rules.facts.size() || line >= ledger::kMaxFacts || received >= rules.results.size())
    {
        return false;
    }
    const Line* held[std::size(kKept)] = {}; // the line of each favour; nullptr: it is not in the game
    std::size_t things[std::size(kKept)] = {};
    std::size_t saved[std::size(kKept)] = {}; // the result that saves it
    for (std::size_t i = 0; i < std::size(kKept); ++i)
    {
        for (const Line& l : ties.All())
        {
            held[i] = l.placed && l.name == kKept[i].line ? &l : held[i];
        }
        if (held[i] == nullptr)
        {
            continue;
        }
        const bool first = held[i]->Tied(day, day::Moment::Night).name == held[i]->places.front().name;
        things[i] = index(rules.things, first ? kKept[i].thing : kKept[i].moved);
        saved[i] = *kKept[i].result != '\0' ? index(rules.results, kKept[i].result) : 0;
        if (things[i] >= rules.things.size() || saved[i] >= rules.results.size())
        {
            return false;
        }
    }
    const ledger::Facts facts =
        AerialBent(ties, day, day::Moment::Night) ? static_cast<ledger::Facts>(1u << line) : ledger::Facts{0};
    const auto result = ledger::Apply(rules, aerial, facts);
    if (result && *result == received)
    {
        day.Set("aerial");
    }
    else
    {
        day.Clear("aerial");
    }
    for (std::size_t i = 0; i < std::size(kKept); ++i)
    {
        const auto end = held[i] != nullptr ? ledger::Apply(rules, things[i], BitsOf(held[i]->Tied(day, day::Moment::Night), rules)) : result;
        if (held[i] != nullptr && (*kKept[i].result != '\0' ? end && *end == saved[i] : !end))
        {
            day.Set(kKept[i].flag);
        }
        else
        {
            day.Clear(kKept[i].flag);
        }
    }
    return true;
}

} // namespace dl::tie
