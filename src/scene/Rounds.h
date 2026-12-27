// Rounds.h - what the people of the town do all day (docs/DESIGN.md 6.5): each goes a round of a few places, does something at every
//            one and walks on to the next, for ever. data/rounds.tsv, one row a place, read and checked here.
// Method:  a round is a function of its own seconds alone (Round::At): the same second is always the same place, pose and thing in the
//          hands. So nothing can drift or be lost, a photo of the moment shows them where they are met, and the test walks a whole day.
//          The only thing kept is how many seconds each round has run (Rounds::Update).
// Way:     the points of a row, its corners cut by the mean over kCut metres of the way; the body looks along it. At both ends the heading
//          goes over into that of the place within kTurnIn metres. What is over kBends of it is turned on the spot, before the first step
//          and after the last: turned while they went on, the body slid sideways and backwards over its feet. The feet step in the turn
//          (render/FootIk.h, Steps; app/Cast.cpp).
// Hands:   what a row carries goes along the way. At a place the thing changes at half time: what was brought is laid down, what is
//          taken on is there. What is laid down lies there until the round takes it up again (Round::Lies), which the test asks of
//          every row; the loops lift and lay (data/motion/crowd_i.toml) are at their lowest just then.
// Nagi:    a round stands still while she is close before it or talks with its person, and its walker gives way to a walker of an earlier row.
// Shots:   while the story frames a picture (Sight), no walker steps in close before its eye: they wait at the edge until it is over. Who is
//          in it already walks on and out. The places where they work keep away from every knot, whose shot has its eye anywhere round it.
// Rejected: a search for ways and a list of wishes at run time. The ways are few and fixed; a row can be read, moved and tested without
//          the map, as Sora's walk is (scene/Walk.h).
// Plain C++, no Windows: tested without a window (tests/test_rounds.cpp).
// UNITS: metres, seconds; yaw in degrees in the file, radians here, 0 along +z.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <sstream>
#include <string>
#include <vector>

namespace dl::rounds
{

inline constexpr float kCut = 1.1f;      ///< of the way: a corner is a bend this long. TUNE: 0.7 .. 1.4
inline constexpr float kTurnIn = 1.0f;   ///< the heading of the way goes over into that of the place. TUNE: 0.7 .. 1.3
inline constexpr float kBends = 0.7f;    ///< UNITS: radians: of a turn, what is taken along while they walk (40 degrees). TUNE: 0.5 .. 0.9
inline constexpr float kTurns = 2.0f;    ///< UNITS: radians a second on the spot, the mean of a turn. TUNE: 1.6 .. 2.4
inline constexpr float kAtPlace = 0.15f; ///< UNITS: metres from a place at which its loop is played already, or still
inline constexpr float kGathers = 0.45f; ///< UNITS: seconds from standing to the pace of the way, and back
inline constexpr float kLays = 0.3f;    ///< UNITS: seconds from the hands to the ground, and back: round the half time of the stay
inline constexpr float kMeets = 1.5f;    ///< so near before a walker anybody stops them
inline constexpr float kSees = 0.7f;     ///< UNITS: seconds of their way before a picture of the story at which they stop
inline constexpr float kEases = 5.0f;    ///< UNITS: 1/s: how fast a round stops and goes on

/// The picture the story frames now (scene/FramedShot.h), as a walker heeds it.
struct Sight
{
    bool on = false;
    Vec3 eye{};
    float yaw = 0.0f;
};

/// Whether somebody at `feet` stands large in the picture: up to kClear metres before its eye, seen from above.
inline bool CloseBefore(const Sight& sight, const Vec3& feet)
{
    constexpr float kClear = 4.0f; // UNITS: metres. TUNE: 3 .. 6
    constexpr float kWide = 0.8f;  // UNITS: metres to the side for each metre ahead: the half width of the picture
    constexpr float kBody = 0.6f;  // UNITS: metres: a body and what it carries
    const float x = feet.x - sight.eye.x;
    const float z = feet.z - sight.eye.z;
    const float ahead = x * std::sin(sight.yaw) + z * std::cos(sight.yaw);
    const float aside = std::fabs(x * std::cos(sight.yaw) - z * std::sin(sight.yaw));
    return sight.on && ahead > -kBody && ahead < kClear && aside < kWide * std::max(ahead, 0.0f) + kBody && std::fabs(feet.y + 1.0f - sight.eye.y) < 2.5f;
}

/// One place of a round and the way on from it.
struct Step
{
    Vec3 feet{};
    float yaw = 0.0f;
    std::string does;        ///< the loop they play there (scene/CastList.h Placed::does)
    float seconds = 0.0f;    ///< they stay
    std::string carries;     ///< a thing of data/held.tsv, on the way on; empty: nothing
    float pace = 0.0f;       ///< UNITS: m/s on the way
    std::vector<Vec3> way;   ///< from this place to the next one, both among the points
    std::vector<float> run;  ///< the metres from the first point to each
    float out = 0.0f;        ///< UNITS: radians turned on the spot before the way
    float in = 0.0f;         ///< UNITS: radians turned on the spot after it
    float Metres() const { return run.empty() ? 0.0f : run.back(); }
    /// UNITS: seconds on the way: they turn, gather pace and lose it again, each over kGathers, and turn.
    float Walks() const { return Metres() > 0.0f ? Metres() / pace + kGathers + (std::fabs(out) + std::fabs(in)) / kTurns : 0.0f; }
};

/// Where somebody on a round is.
struct Now
{
    Vec3 feet{};
    float yaw = 0.0f;
    std::string does;        ///< on the way: stand, which is seen when somebody stops them
    std::string carries;
    bool walks = false;
    float left = 0.0f; ///< metres to the next place, while they walk
};

/// What somebody on a round has laid down.
struct Lying
{
    std::string thing;  ///< "": nothing
    Vec3 feet{};        ///< where they stood, and their yaw
    float yaw = 0.0f;
    float share = 0.0f; ///< 0 in the hands .. 1 on the ground
};

/// The metres done `t` seconds after setting off on `metres` at `pace`: the speed rises evenly, holds and falls evenly.
inline float MetresAt(float t, float metres, float pace)
{
    const float whole = metres / pace + kGathers;
    const float done = std::clamp(t, 0.0f, whole);
    const auto rising = [&](float s) { return s < kGathers ? 0.5f * pace * s * s / kGathers : pace * (s - 0.5f * kGathers); };
    return done < 0.5f * whole ? rising(done) : metres - rising(whole - done);
}

/// UNITS: radians of a turn on the spot of `whole` that are done after `t` seconds: slow at both ends.
inline float Turned(float whole, float t)
{
    const float share = whole != 0.0f ? std::clamp(t * kTurns / std::fabs(whole), 0.0f, 1.0f) : 0.0f;
    return whole * share * share * (3.0f - 2.0f * share);
}

/// The point `metres` along the way of `step`.
inline Vec3 PointAt(const Step& step, float metres)
{
    std::size_t i = 1;
    while (i + 1 < step.run.size() && step.run[i] < metres)
    {
        ++i;
    }
    const float part = std::clamp((metres - step.run[i - 1]) / (step.run[i] - step.run[i - 1]), 0.0f, 1.0f);
    const Vec3& a = step.way[i - 1];
    const Vec3& b = step.way[i];
    return {a.x + (b.x - a.x) * part, a.y + (b.y - a.y) * part, a.z + (b.z - a.z) * part};
}

/// The way with its corners cut: the mean of the points round `metres`, over less of it toward the ends, where it is the place itself.
inline Vec3 CutAt(const Step& step, float metres)
{
    constexpr int kPoints = 8;
    const float half = std::min({0.5f * kCut, metres, step.Metres() - metres});
    Vec3 sum{};
    for (int i = 0; i < kPoints; ++i)
    {
        const Vec3 p = PointAt(step, metres + half * (2.0f * (static_cast<float>(i) + 0.5f) / kPoints - 1.0f));
        sum = {sum.x + p.x / kPoints, sum.y + p.y / kPoints, sum.z + p.z / kPoints};
    }
    return sum;
}

struct Round
{
    std::string person;
    day::Moment moment = day::Moment::Noon;
    std::string flag; ///< "": always
    bool negated = false;
    std::vector<Step> steps;

    float Seconds() const
    {
        float all = 0.0f;
        for (const Step& s : steps)
        {
            all += s.seconds + s.Walks();
        }
        return all;
    }

    /// UNITS: seconds from the start of the round to the half time of its place `i`, where the thing in the hands changes.
    float Changes(std::size_t i) const
    {
        float at = 0.5f * steps[i].seconds;
        for (std::size_t k = 0; k < i; ++k)
        {
            at += steps[k].seconds + steps[k].Walks();
        }
        return at;
    }

    /// The place at which the thing laid down at place `i` is taken up again; `i` itself: nothing is laid down there, or it stays.
    std::size_t TakenUp(std::size_t i) const
    {
        const std::string& thing = steps[(i + steps.size() - 1) % steps.size()].carries;
        for (std::size_t n = 1; n < steps.size() && !thing.empty() && steps[i].carries != thing; ++n)
        {
            const std::size_t k = (i + n) % steps.size();
            if (steps[k].carries == thing)
            {
                return k;
            }
        }
        return i;
    }

    /// What lies on the ground `t` seconds into the round. One thing at a time, as the hands hold one.
    Lying Lies(float t) const
    {
        const float whole = Seconds();
        for (std::size_t i = 0; i < steps.size(); ++i)
        {
            const std::size_t up = TakenUp(i);
            if (up == i)
            {
                continue;
            }
            const auto since = [&](float from) { return std::fmod(from + 2.0f * whole, whole); };
            const float first = Changes(i) - 0.5f * kLays;
            const float lies = since(Changes(up) + 0.5f * kLays - first);
            const float now = since(std::fmod(t, whole) - first);
            if (now < lies)
            {
                const float share = std::clamp(std::min(now, lies - now) / kLays, 0.0f, 1.0f);
                return {steps[(i + steps.size() - 1) % steps.size()].carries, steps[i].feet, steps[i].yaw, share * share * (3.0f - 2.0f * share)};
            }
        }
        return {};
    }

    /// Everything about them `t` seconds into the round, which goes on from its start when it is over.
    Now At(float t) const
    {
        t = std::fmod(t, Seconds());
        std::size_t i = 0;
        while (i + 1 < steps.size() && t >= steps[i].seconds + steps[i].Walks())
        {
            t -= steps[i].seconds + steps[i].Walks();
            ++i;
        }
        const Step& here = steps[i];
        const Step& before = steps[(i + steps.size() - 1) % steps.size()];
        if (t < here.seconds || here.Metres() <= 0.0f)
        {
            return {here.feet, here.yaw, here.does, t < 0.5f * here.seconds ? before.carries : here.carries, false, 0.0f};
        }
        const float gone = t - here.seconds;
        const float metres = MetresAt(gone - std::fabs(here.out) / kTurns, here.Metres(), here.pace);
        const float left = here.Metres() - metres;
        const Vec3 behind = CutAt(here, std::max(0.0f, metres - 0.1f));
        const Vec3 ahead = CutAt(here, std::min(here.Metres(), metres + 0.1f));
        const float along = std::atan2(ahead.x - behind.x, ahead.z - behind.z);
        // at an end the heading of the place, kTurnIn metres on that of the way
        const float placed = metres < left ? here.yaw + Turned(here.out, gone) : steps[(i + 1) % steps.size()].yaw - Turned(here.in, here.Walks() - gone);
        const float share = std::clamp(std::min(metres, left) / kTurnIn, 0.0f, 1.0f);
        const float yaw = placed + std::remainder(along - placed, 6.2831853f) * share * share * (3.0f - 2.0f * share);
        // a loop that takes up or lays down goes by the seconds of the stay, so it neither begins before it nor outlasts it
        const Step& next = steps[(i + 1) % steps.size()];
        const bool leaves = metres < kAtPlace && here.out == 0.0f && before.carries == here.carries;
        const bool comes = left < kAtPlace && here.in == 0.0f && next.carries == here.carries;
        const std::string does = leaves ? here.does : comes ? next.does : "stand";
        return {CutAt(here, metres), yaw, does, here.carries, true, left};
    }
};

class Rounds
{
  public:
    /// The rows of data/rounds.tsv; the rows of one person and moment under each other are one round, whose last place leads back
    /// to the first. On a fault: false, `error` names the line, and the rounds of before are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        std::vector<Round> rounds;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number) { return Add(rounds, cells, number, error); });
        if (!ok)
        {
            return false;
        }
        for (Round& r : rounds)
        {
            for (std::size_t i = 0; i < r.steps.size(); ++i)
            {
                Close(r.steps[i], r.steps[(i + 1) % r.steps.size()]);
            }
            if (!(r.Seconds() > 0.0f))
            {
                error = r.person + ": a round takes some time";
                return false;
            }
        }
        m_all.clear();
        for (const Round& r : rounds)
        {
            m_all.push_back({r});
        }
        Restart();
        return true;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    /// Every round where it is met when a moment is entered: each somewhere else in its day, by the name.
    void Restart()
    {
        for (Running& r : m_all)
        {
            r.seconds = r.round.Seconds() * Phase(r.round.person);
            r.goes = 1.0f;
        }
    }

    /// Moves the rounds of `moment` on by a frame; Nagi's feet are at `her`, and she talks with `with`. A moment that is entered starts all of them anew, and so
    /// does one that is left: its photo shows the people as they will be met.
    void Update(float dt, day::Moment moment, const day::Day& day, const Vec3& her, const std::string& with = "", const Sight& sight = {})
    {
        if (moment != m_moment)
        {
            m_moment = moment;
            Restart();
        }
        std::vector<Vec3> earlier{her};
        for (Running& r : m_all)
        {
            if (r.round.moment != moment || !Holds(r.round, day))
            {
                continue;
            }
            const Now now = r.round.At(r.seconds);
            const bool enters = !CloseBefore(sight, now.feet) && (CloseBefore(sight, r.round.At(r.seconds + 0.5f * kSees).feet) || CloseBefore(sight, r.round.At(r.seconds + kSees).feet));
            const bool stopped = r.round.person == with || enters || (now.walks && std::any_of(earlier.begin(), earlier.end(), [&](const Vec3& who) { return InTheWay(now, who); }));
            r.stays = !now.walks || stopped;
            r.goes += ((stopped ? 0.0f : 1.0f) - r.goes) * (1.0f - std::exp(-kEases * dt));
            r.seconds = std::fmod(r.seconds + dt * r.goes, r.round.Seconds());
            earlier.push_back(now.feet);
        }
    }

    /// One round where it is.
    struct Going
    {
        const Round* round = nullptr;
        Now now;
        Lying lies;
        bool stays = true; ///< at a place, or stopped on the way: they can be talked to
    };

    /// Those on their rounds in `moment`.
    std::vector<Going> There(day::Moment moment, const day::Day& day) const
    {
        std::vector<Going> out;
        for (const Running& r : m_all)
        {
            if (r.round.moment == moment && Holds(r.round, day))
            {
                out.push_back({&r.round, r.round.At(r.seconds), r.round.Lies(r.seconds), r.stays});
            }
        }
        return out;
    }

    std::vector<Round> All() const
    {
        std::vector<Round> out;
        for (const Running& r : m_all)
        {
            out.push_back(r.round);
        }
        return out;
    }

  private:
    struct Running
    {
        Round round;
        float seconds = 0.0f;
        float goes = 1.0f; ///< 0 .. 1: how fast its seconds run
        bool stays = true; ///< at a place, or stopped on the way
    };
    std::vector<Running> m_all;
    day::Moment m_moment = day::Moment::Night; ///< of the last Update

    static bool Holds(const Round& r, const day::Day& day)
    {
        return r.flag.empty() || day.Has(r.flag) != r.negated;
    }

    /// 0 .. 1 from a name (FNV-1a).
    static float Phase(const std::string& name)
    {
        std::uint32_t h = 2166136261u;
        for (const char c : name)
        {
            h = (h ^ static_cast<unsigned char>(c)) * 16777619u;
        }
        return static_cast<float>(h % 997u) / 997.0f;
    }

    static bool InTheWay(const Now& now, const Vec3& who)
    {
        const float x = who.x - now.feet.x;
        const float z = who.z - now.feet.z;
        const float away = std::hypot(x, z);
        return away < kMeets && std::fabs(who.y - now.feet.y) < 1.5f && x * std::sin(now.yaw) + z * std::cos(now.yaw) > 0.4f * away;
    }

    /// UNITS: radians: of the turn between the heading of a place and that of the way from `a` to `b`, what is over kBends.
    static float OnTheSpot(const Vec3& a, const Vec3& b, float placed, float leaves)
    {
        const float turn = leaves * std::remainder(std::atan2(b.x - a.x, b.z - a.z) - placed, 6.2831853f);
        return std::copysign(std::max(0.0f, std::fabs(turn) - kBends), turn);
    }

    /// The way of `step`, whose points lie between it and `next`, as a line from one to the other.
    static void Close(Step& step, const Step& next)
    {
        step.way.insert(step.way.begin(), step.feet);
        step.way.push_back(next.feet);
        float metres = 0.0f;
        step.run = {0.0f};
        for (std::size_t i = 1; i < step.way.size(); ++i)
        {
            const Vec3& a = step.way[i - 1];
            const Vec3& b = step.way[i];
            metres += std::hypot(b.x - a.x, b.z - a.z);
            step.run.push_back(metres);
        }
        if (metres > 0.0f)
        {
            step.out = OnTheSpot(step.way[0], step.way[1], step.yaw, 1.0f);
            step.in = OnTheSpot(step.way[step.way.size() - 2], step.way.back(), next.yaw, -1.0f);
        }
    }

    static bool Points(const std::string& cell, std::vector<Vec3>& out)
    {
        std::istringstream list(cell);
        std::string point;
        while (std::getline(list, point, ';'))
        {
            std::istringstream in(point);
            Vec3 p{};
            std::string rest;
            if (!(in >> p.x >> p.y >> p.z) || (in >> rest))
            {
                return false;
            }
            out.push_back(p);
        }
        return true;
    }

    static bool Add(std::vector<Round>& rounds, const std::vector<std::string>& cells, int number, std::string& error)
    {
        if (cells.size() != 10)
        {
            return tsv::Fail(error, number, "a place of a round has ten columns: person, moment, when, feet, yaw, does, seconds, carries, pace, way");
        }
        Round r;
        r.person = cells[0];
        r.negated = !cells[2].empty() && cells[2][0] == '!';
        r.flag = cells[2].substr(r.negated ? 1 : 0);
        const std::vector<std::string>& flags = day::Threads();
        if (r.person.empty() || !day::MomentOf(cells[1], r.moment) || (!cells[2].empty() && std::find(flags.begin(), flags.end(), r.flag) == flags.end()))
        {
            return tsv::Fail(error, number, "a round is a person's, in night, noon or evening, and its flag is one of a thread or a favour");
        }
        Step s;
        std::vector<Vec3> feet;
        if (!Points(cells[3], feet) || feet.size() != 1 || !tsv::Numbers(cells[4], 1, &s.yaw) || cells[5].empty() || !tsv::Numbers(cells[6], 1, &s.seconds) ||
            s.seconds < 0.0f || !tsv::Numbers(cells[8], 1, &s.pace) || !(s.pace > 0.0f) || !Points(cells[9], s.way))
        {
            return tsv::Fail(error, number, "a place is x y z, a yaw, a loop, the seconds they stay, a thing or nothing, a pace over 0, and points x y z with ; between two");
        }
        s.feet = feet.front();
        s.yaw *= 0.017453293f;
        s.does = cells[5];
        s.carries = cells[7];
        const auto same = [&](const Round& o) { return o.person == r.person && o.moment == r.moment && o.flag == r.flag && o.negated == r.negated; };
        if (!rounds.empty() && same(rounds.back()))
        {
            rounds.back().steps.push_back(s);
            return true;
        }
        if (std::any_of(rounds.begin(), rounds.end(), same))
        {
            return tsv::Fail(error, number, r.person + ": the places of a round stand under each other");
        }
        r.steps.push_back(s);
        rounds.push_back(r);
        return true;
    }
};

} // namespace dl::rounds
