// test_walk.cpp - the real body on the stairs and on the edges of the ways (docs/DESIGN.md 7.4, 7.10; CHANGELOG 2026-12-05).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_walk.cpp src/core/Config.cpp -o test_walk
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only walk
// Reads data/town.dlt (python tools/dlmap.py build). What the other tests do not hold; 1 and 2 the author found in the game:
//   1. every stair of the town is walked from its foot to its head by the real body, in the evening (the sea stair, the keeper's stair and the cliff stair each stopped the
//      body in the first blockout, with the checks of the plan all passing: they hold the logic of the way, not whether a body can climb it);
//   2. a body standing on the ground at the middle of a way, and at its edge, with no key held, stays: the share of the 1.5 s tests in which it slides more than 0.4 m and ends 0.2 m lower
//      is at most kSlideShare (the ground at the edge of a way is not too steep to stand on).
//      And every way is walked in both directions, along its middle and along a line near each edge, as near as a body has room (TestDrift): what stops the body there is stepped round.
//   3. a body put on the spot of a photo (data/photos.tsv) stands there, in the photo's town and in the storm night: it is not in a wall and does not slide or fall.
//   4. a body dropped along the lines where a slot between a bank and a wall, or between two houses, once held it comes to
//      stand and leaves the place on its own (kSlots; found by thousands of random runs, which take minutes and stay out of the tests).
//   5. a pitched roof of tiles is slid off (DESIGN 7.4): a body on it comes to the ground past the eave, also with the keys
//      held up the slope; it stays on plaster of the same slope and on a flat roof. A body dropped on every pitched roof
//      of the town ends on ground, in the water, or wedged, and the game returns it from the last two (TownSession::ReturnFromFall).
// Prints what it found, so that a failure says where. Returns 1 when a check fails.

#include "check.h"
#include "reach.h"
#include "core/Config.h"
#include "scene/Moments.h"
#include "scene/PhotoSpots.h"
#include "scene/Player.h"
#include "scene/Scenery.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdio>
#include <initializer_list>
#include <map>
#include <sstream>
#include <string>
#include <vector>

namespace
{
using dl::Player;
using dl::Vec3;
namespace town = dl::town;

constexpr float kDt = 1.0f / 60.0f;
constexpr double kSlideShare = 0.03; ///< the share of the standing tests that may slide (the steep corners of the cliff paths; measured 2% when this was written)

struct World
{
    town::TriMesh island;
    std::array<town::TriMesh, dl::scene::kStateCount> props; ///< [state]: its solid props, as app/TownSession.cpp builds them
    town::Moments moments;
    town::Things things;
    explicit World(const town::TownData& t)
        : island(t.BuildMesh(town::TownData::kBase)),
          props(t.BuildProps()), moments(&island, props)
    {
        things.Init(t);
        things.ApplyTo(moments);
    }
    World(const World&) = delete;
    World& operator=(const World&) = delete;
};

/// A body put on every placed spot of a photo and left alone for a second, in the state of the photo's moment and in the
/// night she comes back to: how many moved more than 5 cm.
int MovedOffSpots(const World& w, const std::vector<dl::photo::Spot>& spots)
{
    int moved = 0;
    for (const dl::photo::Spot& s : spots)
    {
        for (const dl::day::Moment moment : {s.moment, dl::day::Moment::Night})
        {
            if (!s.placed)
            {
                break;
            }
            const int state = dl::scene::SceneryOf(moment).state;
            Player body;
            body.SetTown(&w.moments);
            body.Place({s.stand.x, s.stand.y + body.GetSettings().eyeHeight, s.stand.z});
            for (int i = 0; i < 60; ++i)
            {
                body.Update({}, {0.0f, 0.0f, 1.0f}, state, kDt);
            }
            const Vec3 at = body.Feet();
            const float off = std::sqrt((at.x - s.stand.x) * (at.x - s.stand.x) + (at.y - s.stand.y) * (at.y - s.stand.y) +
                                        (at.z - s.stand.z) * (at.z - s.stand.z));
            if (off > 0.05f || !body.Grounded())
            {
                std::printf("photo %s, state %d: the body moved %.2f m, to %.2f %.2f %.2f\n", s.id.c_str(), state,
                            static_cast<double>(off), static_cast<double>(at.x), static_cast<double>(at.y), static_cast<double>(at.z));
                ++moved;
            }
        }
    }
    return moved;
}

/// Walks the body along the points of a street; returns the index of the point it could not reach (or the count when it walked all).
/// `stoppedAt` is where its feet are at the end.
std::size_t WalkAlong(const World& w, const std::vector<Vec3>& pts, Vec3& stoppedAt)
{
    Player body;
    body.SetTown(&w.moments);
    body.SetSpawn({pts[0].x, pts[0].y + 0.1f, pts[0].z});
    body.Respawn();
    for (int i = 0; i < 40; ++i)
    {
        body.Update({}, {0.0f, 0.0f, 1.0f}, 0, kDt);
    }
    for (std::size_t k = 1; k < pts.size(); ++k)
    {
        float best = 1.0e9f;
        float since = 0.0f;
        bool ok = false;
        for (int i = 0; i < 60 * 6; ++i)
        {
            const float dx = pts[k].x - body.Feet().x;
            const float dz = pts[k].z - body.Feet().z;
            const float d = std::sqrt(dx * dx + dz * dz);
            if (d < 0.35f)
            {
                ok = true;
                break;
            }
            Player::Input in;
            in.moveForward = 1.0f;
            body.Update(in, {dx / d, 0.0f, dz / d}, 0, kDt);
            if (d < best - 0.02f)
            {
                best = d;
                since = 0.0f;
            }
            else
            {
                since += kDt;
            }
            if (since > 1.2f)
            {
                break;
            }
        }
        if (!ok)
        {
            stoppedAt = body.Feet();
            return k;
        }
    }
    stoppedAt = body.Feet();
    return pts.size();
}

void TestStairs(const World& w, const town::TownData& t)
{
    int walked = 0;
    for (const town::Street& s : t.streets)
    {
        // the shape bits: 1 a stair; bits 2-5 its prop states: open in the evening
        if ((s.kind & 3u) != 1u || ((s.kind >> 2) & dl::scene::kEvening) == 0u || s.line.size() < 2)
        {
            continue;
        }
        Vec3 at{};
        const std::size_t k = WalkAlong(w, s.line, at);
        ++walked;
        if (k < s.line.size())
        {
            std::printf("  stair not walked: %s, stopped before point %zu of %zu at %.2f %.2f %.2f\n", s.name.c_str(), k, s.line.size(), static_cast<double>(at.x),
                        static_cast<double>(at.y), static_cast<double>(at.z));
        }
        CHECK(k == s.line.size());
    }
    std::printf("  stairs walked from foot to head: %d\n", walked);
    CHECK(walked >= 12);
}

void TestEdges(const World& w, const town::TownData& t)
{
    int total = 0;
    int slid = 0;
    std::map<std::string, int> per;
    {
        for (const town::Street& s : t.streets)
        {
            if (((s.kind >> 2) & dl::scene::kEvening) == 0u) // open in the evening
            {
                continue;
            }
            const float width = s.width > 0.0f ? s.width : 2.6f;
            for (std::size_t k = 0; k + 1 < s.line.size(); k += 2)
            {
                const Vec3 p = s.line[k];
                const Vec3 q = s.line[k + 1];
                float dx = q.x - p.x;
                float dz = q.z - p.z;
                const float len = std::sqrt(dx * dx + dz * dz);
                if (len < 0.05f)
                {
                    continue;
                }
                dx /= len;
                dz /= len;
                for (int side = -1; side <= 1; side += 2)
                {
                    for (int where = 0; where < 2; ++where)
                    {
                        const float off = where == 0 ? 0.0f : 0.5f * width + 0.2f;
                        const float sx = p.x - dz * static_cast<float>(side) * off;
                        const float sz = p.z + dx * static_cast<float>(side) * off;
                        float gy = 0.0f;
                        if (!w.moments.FloorAt(sx, sz, p.y + 1.0f, p.y - 1.0f, 0, gy))
                        {
                            continue;
                        }
                        Player body;
                        body.SetTown(&w.moments);
                        body.SetSpawn({sx, gy + 0.1f, sz});
                        body.Respawn();
                        for (int i = 0; i < 20; ++i)
                        {
                            body.Update({}, {0.0f, 0.0f, 1.0f}, 0, kDt);
                        }
                        if (!body.Grounded())
                        {
                            continue;
                        }
                        const float y0 = body.Feet().y;
                        const float x0 = body.Feet().x;
                        const float z0 = body.Feet().z;
                        for (int i = 0; i < 90; ++i)
                        {
                            body.Update({}, {0.0f, 0.0f, 1.0f}, 0, kDt);
                        }
                        ++total;
                        if (std::hypot(body.Feet().x - x0, body.Feet().z - z0) > 0.4f && body.Feet().y < y0 - 0.2f)
                        {
                            ++slid;
                            ++per[s.name + (where ? " (edge)" : " (middle)")];
                        }
                    }
                }
            }
        }
    }
    const double share = total > 0 ? static_cast<double>(slid) / static_cast<double>(total) : 1.0;
    std::printf("  standing tests on the ways: %d, slid: %d (%.1f%%, at most %.0f%%)\n", total, slid, 100.0 * share, 100.0 * kSlideShare);
    for (const auto& [name, n] : per)
    {
        std::printf("     slid %d: %s\n", n, name.c_str());
    }
    CHECK(total > 750);
    CHECK(share <= kSlideShare);
}

/// Whether a body has room to stand at `p`, a point of a way: let down there from a little over it and left alone it is not pushed
/// aside and stands near the height of the way. `p` is then the place of its feet on the ground there.
bool StandsFree(const World& w, Vec3& p)
{
    constexpr float kPushed = 0.05f; // UNITS: metres aside, as for the spot of a photo
    constexpr float kHeight = 0.5f;  // UNITS: metres over or under the middle of the way
    Player body;
    body.SetTown(&w.moments);
    body.SetSpawn({p.x, p.y + kHeight + 0.1f, p.z}); // WHY from over it: put at the height of the way it came under the ground of a bank
    body.Respawn();
    for (int i = 0; i < 40; ++i)
    {
        body.Update({}, {0.0f, 0.0f, 1.0f}, 0, kDt);
    }
    const Vec3 at = body.Feet();
    if (!body.Grounded() || std::hypot(at.x - p.x, at.z - p.z) >= kPushed || std::fabs(at.y - p.y) >= kHeight)
    {
        return false;
    }
    p.y = at.y;
    return true;
}

/// The points of a line along a way, about a metre apart: on its middle (`side` 0) or `half` m to one side of it (-1, 1). Where something
/// stands at the edge (a wall, a stall) a player keeps along it, so the point is the last one out from the middle with room for a body
/// (past a wall there may be room again, inside a house or a crate, where no player is). Where that half of the way has no room, as at the
/// foot of a stair, the point is the nearest on the other half; where the way has none from edge to edge it stays on the line, and the
/// walk is caught there.
std::vector<Vec3> LineBeside(const World& w, const std::vector<Vec3>& line, float half, float side)
{
    constexpr float kApart = 0.1f; // UNITS: metres between two places tried
    constexpr float kEvery = 1.0f; // UNITS: metres
    std::vector<Vec3> walk;
    for (std::size_t k = 0; k + 1 < line.size(); ++k)
    {
        const float dx = line[k + 1].x - line[k].x;
        const float dz = line[k + 1].z - line[k].z;
        const float length = std::hypot(dx, dz);
        if (length < 0.05f)
        {
            continue;
        }
        const int n = (std::max)(1, static_cast<int>(length / kEvery));
        for (int i = 0; i < n; ++i)
        {
            const float u = static_cast<float>(i) / static_cast<float>(n);
            const auto beside = [&](float o)
            { return Vec3{line[k].x + dx * u - dz / length * o, line[k].y + (line[k + 1].y - line[k].y) * u, line[k].z + dz * u + dx / length * o}; };
            const float toward = side != 0.0f ? side : 1.0f;
            const int tries = (std::max)(1, static_cast<int>(std::ceil(half / kApart)));
            const auto offset = [&](int out) { return toward * half * static_cast<float>(out) / static_cast<float>(tries); };
            Vec3 at = beside(side * half);
            bool room = false;
            for (int out = 0; out <= (side != 0.0f ? tries : 0); ++out)
            {
                Vec3 farther = beside(offset(out));
                if (StandsFree(w, farther))
                {
                    at = farther;
                    room = true;
                }
                else if (room)
                {
                    break;
                }
            }
            for (int out = 1; out <= tries && !room; ++out)
            {
                for (const int across : {-out, out})
                {
                    Vec3 other = beside(offset(across));
                    if (!room && StandsFree(w, other))
                    {
                        at = other;
                        room = true;
                    }
                }
            }
            if (walk.empty() || std::hypot(at.x - walk.back().x, at.z - walk.back().z) > 0.6f * kEvery)
            {
                walk.push_back(at);
            }
        }
    }
    return walk;
}

/// Whether the body at `at`, stopped before `rest[next]`, gets round what stops it as a player does: over to `other`, another line along
/// the way, past the thing there and back to one of the next points. `next` is then the point it came to and `at` where it stands there.
bool StepsRound(const World& w, Vec3& at, const std::vector<Vec3>& rest, const std::vector<Vec3>& other, std::size_t& next)
{
    constexpr std::size_t kAhead = 6; // points past the one that was not reached
    const auto nearest = [&](const Vec3& p)
    {
        std::size_t best = 0;
        for (std::size_t i = 1; i < other.size(); ++i)
        {
            if (std::hypot(other[i].x - p.x, other[i].z - p.z) < std::hypot(other[best].x - p.x, other[best].z - p.z))
            {
                best = i;
            }
        }
        return best;
    };
    const std::size_t from = nearest(at);
    for (std::size_t to = next; to < rest.size() && to <= next + kAhead; ++to)
    {
        // back a little too, where the thing stands between the body and the nearest point of the other line
        for (std::size_t back = 0; back <= 2 && back <= from; ++back)
        {
            std::vector<Vec3> round{at};
            for (std::size_t i = from - back; i <= nearest(rest[to]); ++i)
            {
                round.push_back(other[i]);
            }
            round.push_back(rest[to]);
            Vec3 end{};
            if (WalkAlong(w, round, end) == round.size())
            {
                next = to;
                at = end;
                return true;
            }
        }
    }
    return false;
}

/// Walks the body along every way in both directions, on its middle and near each of its edges (LineBeside). A body that
/// comes no nearer to the next point for a second steps round what stops it, a crate or a pillar. Where it cannot, it is caught:
/// the place is printed and the walk goes on from that next point.
void TestDrift(const World& w, const town::TownData& t)
{
    constexpr float kFromEdge = 0.45f; // UNITS: metres: the body's radius and a little
    int caught = 0;
    int round = 0;
    int points = 0;
    for (const town::Street& s : t.streets)
    {
        if (((s.kind >> 2) & dl::scene::kEvening) == 0u || s.line.size() < 2)
        {
            continue;
        }
        const float half = (std::max)(0.0f, 0.5f * (s.width > 0.0f ? s.width : 2.6f) - kFromEdge);
        std::array<std::vector<Vec3>, 3> lines; // near one edge, in the middle, near the other
        for (std::size_t side = 0; side < lines.size(); ++side)
        {
            lines[side] = LineBeside(w, s.line, half, static_cast<float>(side) - 1.0f);
        }
        for (std::size_t pass = 0; pass < 6; ++pass)
        {
            if (pass > 0) // each line there and back
            {
                for (std::vector<Vec3>& line : lines)
                {
                    std::reverse(line.begin(), line.end());
                }
            }
            const std::size_t mine = pass / 2;
            std::vector<Vec3> walk = lines[mine];
            for (std::size_t k = 0; k + 1 < walk.size(); ++k)
            {
                Vec3 at{};
                const std::vector<Vec3> rest(walk.begin() + static_cast<std::ptrdiff_t>(k), walk.end());
                const std::size_t reached = WalkAlong(w, rest, at);
                points += static_cast<int>(reached);
                if (reached >= rest.size())
                {
                    break;
                }
                std::size_t next = reached;
                if (StepsRound(w, at, rest, lines[(mine + 1) % 3], next) || StepsRound(w, at, rest, lines[(mine + 2) % 3], next))
                {
                    ++round;
                    walk[k + next] = at; // it goes on from where it stands, which may be a deck over the way
                    k += next - 1;
                    continue;
                }
                ++caught;
                std::printf("  caught on %s, pass %zu, at %.2f %.2f %.2f before %.2f %.2f\n", s.name.c_str(), pass, static_cast<double>(at.x),
                            static_cast<double>(at.y), static_cast<double>(at.z), static_cast<double>(rest[reached].x), static_cast<double>(rest[reached].z));
                k += reached;
            }
        }
    }
    std::printf("  ways walked with a drift: %d points, stepped round %d things, caught %d times\n", points, round, caught);
    CHECK(points > 2500);
    CHECK(caught == 0);
}

/// A line of the town over which bodies are dropped.
struct Slot
{
    const char* name;
    Vec3 from, to; ///< the feet at the start of the fall, at the line's two ends
};
constexpr Slot kSlots[] = {
    {"between the corner house and the office", {-3.7f, 8.5f, -12.5f}, {-3.2f, 8.5f, -17.0f}},
    {"behind the west house of the quay", {-22.2f, 12.0f, -14.1f}, {-17.0f, 10.5f, -13.0f}},
    {"behind the sheds, east of the nets", {29.2f, 7.5f, -13.1f}, {33.5f, 7.5f, -13.7f}},
    {"behind the market hall", {8.5f, 17.0f, 3.2f}, {21.5f, 18.0f, 3.2f}},
    {"beside the market hall's east wall", {22.35f, 17.5f, 3.3f}, {22.35f, 13.0f, -1.0f}},
};

/// Sprints with the body for `seconds` in `direction`.
void Run(Player& body, Vec3 direction, float seconds, int state)
{
    Player::Input in;
    in.moveForward = 1.0f;
    in.sprint = true;
    for (int f = 1; static_cast<float>(f) * kDt <= seconds; ++f)
    {
        body.Update(in, direction, state, kDt);
    }
}

/// True when the body, left alone for two seconds, stands, and a run in one of 16 directions takes it 3 m away.
bool Leaves(Player body, int state)
{
    for (int f = 0; f < 120; ++f)
    {
        body.Update({}, {0.0f, 0.0f, 1.0f}, state, kDt);
    }
    const Vec3 at = body.SolidFeet();
    for (int k = 0; k < 16 && body.Grounded(); ++k)
    {
        const float a = static_cast<float>(k) * 6.2831853f / 16.0f;
        Player run = body;
        Run(run, {std::sin(a), 0.0f, std::cos(a)}, 3.0f, state);
        if (std::hypot(run.SolidFeet().x - at.x, run.SolidFeet().z - at.z) > 3.0f)
        {
            return true;
        }
    }
    return false;
}

void TestSlots(const World& w)
{
    for (const int state : {dl::scene::kStateEvening, dl::scene::kStateStorm})
    {
        Player body;
        body.SetTown(&w.moments);
        for (const Slot& slot : kSlots)
        {
            int held = 0;
            for (int k = 0; k <= 40; ++k)
            {
                const float f = static_cast<float>(k) / 40.0f;
                body.SetSpawn({slot.from.x + (slot.to.x - slot.from.x) * f, slot.from.y + (slot.to.y - slot.from.y) * f,
                               slot.from.z + (slot.to.z - slot.from.z) * f});
                body.Respawn();
                const bool leaves = Leaves(body, state);
                held += leaves ? 0 : 1;
                if (!leaves)
                {
                    std::printf("  held at %.2f %.2f %.2f\n", static_cast<double>(body.Feet().x), static_cast<double>(body.Feet().y), static_cast<double>(body.Feet().z));
                }
            }
            if (held > 0)
            {
                std::printf("  state %d: %d of 41 bodies dropped %s are held there\n", state, held, slot.name);
            }
            CHECK(held == 0);
        }
    }
}

/// A town of one floor at 0 and one sheet of `material` over it, 6 m wide, from its eave at z = 0, 3 m up, rising by
/// `degrees` along +z for 4 m.
town::TownData OneRoof(const char* material, float degrees)
{
    town::TownData t;
    const auto add = [&](const char* name, std::initializer_list<Vec3> corners)
    {
        town::Polygon p;
        p.states = dl::scene::kAllStates;
        p.kind = town::Kind::Collider;
        p.material = static_cast<std::uint16_t>(t.materials.size());
        p.first = static_cast<std::uint32_t>(t.vertices.size());
        p.count = static_cast<std::uint8_t>(corners.size());
        town::Material m;
        m.name = name;
        t.materials.push_back(m);
        t.vertices.insert(t.vertices.end(), corners);
        t.polygons.push_back(p);
    };
    const float top = 3.0f + 4.0f * std::tan(degrees * 3.14159265f / 180.0f);
    add("paving 1", {{-20.0f, 0.0f, -20.0f}, {-20.0f, 0.0f, 20.0f}, {20.0f, 0.0f, 20.0f}, {20.0f, 0.0f, -20.0f}});
    add(material, {{-3.0f, 3.0f, 0.0f}, {-3.0f, top, 4.0f}, {3.0f, top, 4.0f}, {3.0f, 3.0f, 0.0f}});
    return t;
}

/// Puts a body on the middle of the sheet of OneRoof with `forward` held along +z (up the slope) for three seconds.
/// `highest`: the highest feet after it came down on the sheet; `landed`: the z at which it first stood.
Player OnRoof(const char* material, float degrees, float forward, float& highest, float& landed)
{
    const town::TownData t = OneRoof(material, degrees);
    const town::TriMesh island = t.BuildMesh(town::TownData::kBase);
    const town::Moments moments(&island);
    Player body;
    body.SetTown(&moments);
    body.SetSpawn({0.0f, 3.1f + 2.0f * std::tan(degrees * 3.14159265f / 180.0f), 2.0f});
    body.Respawn();
    Player::Input in;
    in.moveForward = forward;
    highest = 0.0f;
    bool stood = false;
    for (int i = 0; i < 180; ++i)
    {
        body.Update(in, {0.0f, 0.0f, 1.0f}, 0, kDt);
        highest = i > 10 ? std::fmax(highest, body.SolidFeet().y) : 0.0f;
        landed = stood ? landed : body.SolidFeet().z;
        stood = stood || body.Grounded();
    }
    body.SetTown(nullptr); // the mesh ends here
    return body;
}

void TestOneRoof()
{
    for (const float degrees : {20.0f, 30.0f, 42.0f})
    {
        const float middle = 3.0f + 2.0f * std::tan(degrees * 3.14159265f / 180.0f);
        for (const float forward : {0.0f, 1.0f, -1.0f})
        {
            float highest = 0.0f, landed = 0.0f;
            const Player body = OnRoof("roof 1", degrees, forward, highest, landed);
            std::printf("  tiles of %.0f degrees, keys %+.0f: ends at y %.2f, z %.2f, landed at z %.2f\n", static_cast<double>(degrees),
                        static_cast<double>(forward), static_cast<double>(body.SolidFeet().y), static_cast<double>(body.SolidFeet().z), static_cast<double>(landed));
            CHECK(body.Grounded() && std::fabs(body.SolidFeet().y) < 0.05f); // on the floor under the eave
            CHECK(highest < middle + 0.1f);                                   // never up the slope
            CHECK(-landed <= dl::reach::RunOffReach(body.GetSettings(), -3.0f)); // no farther from the eave than from any edge
        }
        float highest = 0.0f, landed = 0.0f;
        const Player plaster = OnRoof("plaster 1", degrees, 0.0f, highest, landed);
        CHECK(plaster.Grounded() && std::fabs(plaster.SolidFeet().z - 2.0f) < 0.1f);
    }
    float highest = 0.0f, landed = 0.0f;
    const Player flat = OnRoof("roof 1", 0.0f, 0.0f, highest, landed);
    CHECK(flat.Grounded() && std::fabs(flat.SolidFeet().y - 3.0f) < 0.05f && std::fabs(flat.SolidFeet().z - 2.0f) < 0.05f);
}

/// A wall over the whole eave: the body comes to lie in the trough between the tiles and the wall, does not stand there,
/// and the keys along the trough take it out at its end.
void TestTrough()
{
    const town::TownData t = OneRoof("roof 1", 40.0f);
    town::TriMesh island = t.BuildMesh(town::TownData::kBase);
    island.Add({-3.0f, 0.0f, 0.0f}, {-3.0f, 8.0f, 0.0f}, {3.0f, 8.0f, 0.0f});
    island.Add({-3.0f, 0.0f, 0.0f}, {3.0f, 8.0f, 0.0f}, {3.0f, 0.0f, 0.0f});
    island.Build();
    const town::Moments moments(&island);
    Player body;
    body.SetTown(&moments);
    body.SetSpawn({0.0f, 4.8f, 2.0f});
    body.Respawn();
    for (int i = 0; i < 180; ++i)
    {
        body.Update({}, {1.0f, 0.0f, 0.0f}, 0, kDt);
    }
    CHECK(!body.Grounded() && body.SolidFeet().y > 3.0f && std::fabs(body.SolidFeet().x) < 0.1f);
    Run(body, {1.0f, 0.0f, 0.0f}, 3.0f, 0);
    CHECK(body.Grounded() && body.SolidFeet().x > 3.0f && std::fabs(body.SolidFeet().y) < 0.05f);
}

/// Drops a body on the middle of every triangle of the pitched roofs of the town that lies open to the sky, with no key
/// held and with the keys up the slope for two seconds, and gives it ten seconds to come to an end.
void TestTownRoofs(const World& w, const town::TownData& t)
{
    int dropped = 0, ground = 0, water = 0, wedged = 0, lost = 0, climbed = 0;
    for (const town::Polygon& p : t.polygons)
    {
        if (t.materials[p.material].name.rfind("roof", 0) != 0 || (p.kind != town::Kind::Solid && p.kind != town::Kind::Collider) ||
            (p.states & dl::scene::kEvening) == 0u)
        {
            continue;
        }
        for (int k = 1; k + 1 < p.count; ++k)
        {
            const Vec3& a = t.vertices[p.first];
            const Vec3& b = t.vertices[p.first + static_cast<std::uint32_t>(k)];
            const Vec3& c = t.vertices[p.first + static_cast<std::uint32_t>(k + 1)];
            const Vec3 n = dl::tri::Cross(dl::tri::Sub(b, a), dl::tri::Sub(c, a));
            const float up = std::fabs(n.y) / std::sqrt(dl::tri::Dot(n, n));
            const Vec3 at{(a.x + b.x + c.x) / 3.0f, (a.y + b.y + c.y) / 3.0f, (a.z + b.z + c.z) / 3.0f};
            float top = 0.0f;
            if (up > town::TownData::kFlatRoof || up < 0.1f || !w.moments.FloorAt(at.x, at.z, at.y + 20.0f, at.y - 0.1f, 0, top) || top > at.y + 0.05f)
            {
                continue;
            }
            const float rise = n.y > 0.0f ? -1.0f : 1.0f; // from the normal to the way up the slope
            for (const float forward : {0.0f, 1.0f})
            {
                Player body;
                body.SetTown(&w.moments);
                body.SetSpawn({at.x, at.y + 0.5f, at.z});
                body.Respawn();
                float still = 0.0f; // as TownSession::ReturnFromFall counts it
                float highest = -1.0e9f;
                bool sank = false;
                for (int i = 0; i < 600 && !body.Grounded() && !sank && still <= 1.0f; ++i)
                {
                    Player::Input in;
                    in.moveForward = i < 120 ? forward : 0.0f;
                    const Vec3 before = body.SolidFeet();
                    body.Update(in, {rise * n.x, 0.0f, rise * n.z}, 0, kDt);
                    const Vec3 now = body.SolidFeet();
                    still = std::hypot(now.x - before.x, now.y - before.y, now.z - before.z) < 0.2f * kDt ? still + kDt : 0.0f;
                    highest = i > 20 ? std::fmax(highest, now.y) : highest;
                    sank = t.Submerged(now) || body.JustRespawned();
                }
                ++dropped;
                if (highest > at.y + 0.3f)
                {
                    ++climbed;
                    std::printf("     from %.1f %.1f %.1f, keys %.0f: climbed to %.2f\n", static_cast<double>(at.x), static_cast<double>(at.y), static_cast<double>(at.z),
                                static_cast<double>(forward), static_cast<double>(highest));
                }
                const Vec3 end = body.SolidFeet();
                Vec3 foot = body.Ball(0);
                foot.y -= 0.03f;
                const bool stands = body.Grounded() && !w.moments.OnTiles(foot, body.GetSettings().radius, 0, Player::kGroundFacing);
                ground += stands ? 1 : 0;
                water += sank ? 1 : 0;
                wedged += still > 1.0f ? 1 : 0;
                if (!stands && !sank)
                {
                    std::printf("     from %.1f %.1f %.1f, keys %.0f: %s at %.2f %.2f %.2f\n", static_cast<double>(at.x), static_cast<double>(at.y), static_cast<double>(at.z),
                                static_cast<double>(forward), still > 1.0f ? "wedged" : "no end", static_cast<double>(end.x), static_cast<double>(end.y), static_cast<double>(end.z));
                    lost += still > 1.0f ? 0 : 1;
                }
            }
        }
    }
    std::printf("  dropped on tiled roofs: %d, on ground %d, in the water %d, wedged %d, no end %d, climbed %d\n", dropped, ground, water, wedged, lost, climbed);
    CHECK(dropped > 100);
    CHECK(lost == 0 && climbed == 0);
}

} // namespace

int main()
{
    town::TownData t;
    std::string error;
    if (!t.Load(town::kPath, error))
    {
        std::printf("  cannot load %s: %s\n", town::kPath, error.c_str());
        return 1;
    }
    World w(t);
    TestStairs(w, t);
    TestEdges(w, t);
    TestDrift(w, t);
    TestSlots(w);
    TestOneRoof();
    TestTrough();
    TestTownRoofs(w, t);
    dl::photo::PhotoSpots spots;
    CHECK(spots.Load("data/photos.tsv", error));
    CHECK(MovedOffSpots(w, spots.All()) == 0);
    {
        // the start of the story, a place to stand in the night like a photo's spot
        dl::Config config;
        config.LoadFile("config/default.ini");
        std::istringstream numbers(config.GetString("story", "start", ""));
        dl::photo::Spot start;
        start.id = "[story] start";
        start.moment = dl::day::Moment::Night;
        start.placed = static_cast<bool>(numbers >> start.stand.x >> start.stand.y >> start.stand.z >> start.yaw >> start.pitch);
        CHECK(start.placed);
        CHECK(MovedOffSpots(w, {start}) == 0);
    }
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
