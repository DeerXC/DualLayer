// test_walk.cpp - the real body on the stairs and on the edges of the ways (docs/DESIGN.md 7.4, 7.10; CHANGELOG 2026-12-05).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_walk.cpp src/core/Config.cpp -o test_walk
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only walk
// Reads data/town.dlt (python tools/dlmap.py build). What the other tests do not hold; 1 and 2 the author found in the game:
//   1. every stair of the town is walked from its foot to its head by the real body, in the evening (the sea stair, the keeper's stair and the cliff stair each stopped the
//      body in the first blockout, with the checks of the plan all passing: they hold the logic of the way, not whether a body can climb it);
//   2. a body standing on the ground at the middle of a way, and at its edge, with no key held, stays: the share of the 1.5 s tests in which it slides more than 0.4 m and ends 0.2 m lower
//      is at most kSlideShare (the ground at the edge of a way is not too steep to stand on).
//   3. a body put on the spot of a photo (data/photos.tsv) stands there, in the photo's town and in the storm night: it is not in a wall and does not slide or fall.
//   4. a body dropped along the lines where a slot between a bank and a wall, or between two houses, once held it, and one jumping under the belfry's floor, comes to
//      stand and leaves the place on its own (kSlots; found by thousands of random runs, which take minutes and stay out of the tests).
// Prints what it found, so that a failure says where. Returns 1 when a check fails.

#include "check.h"
#include "core/Config.h"
#include "scene/Moments.h"
#include "scene/PhotoSpots.h"
#include "scene/Player.h"
#include "scene/Scenery.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <cmath>
#include <cstdio>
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

/// Sprints with the body for `seconds` in `direction`, with a jump every `jumpEvery` frames (0: none).
void Run(Player& body, Vec3 direction, float seconds, int jumpEvery, int state)
{
    Player::Input in;
    in.moveForward = 1.0f;
    in.sprint = true;
    for (int f = 1; static_cast<float>(f) * kDt <= seconds; ++f)
    {
        in.jumpPressed = jumpEvery > 0 && f % jumpEvery == 0;
        body.Update(in, direction, state, kDt);
    }
}

/// True when the body, left alone for two seconds, stands, and a run with jumps in one of 16 directions takes it 3 m away.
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
        Run(run, {std::sin(a), 0.0f, std::cos(a)}, 3.0f, 30, state);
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
                held += Leaves(body, state) ? 0 : 1;
            }
            if (held > 0)
            {
                std::printf("  state %d: %d of 41 bodies dropped %s are held there\n", state, held, slot.name);
            }
            CHECK(held == 0);
        }
        // the flight under the edge of the belfry's floor: a sprint to the wall and jumps back up toward the floor, whose slab is thinner than the
        // space between two of the body's balls
        int held = 0;
        for (const int jumpEvery : {15, 20, 25, 35})
        {
            for (const float a : {0.3927f, 0.7854f})
            {
                body.SetSpawn({-35.5f, 35.05f, 8.5f});
                body.Respawn();
                for (int f = 0; f < 20; ++f)
                {
                    body.Update({}, {0.0f, 0.0f, 1.0f}, state, kDt);
                }
                Run(body, {-1.0f, 0.0f, 0.0f}, 0.101f, 0, state);
                Run(body, {std::sin(a), 0.0f, std::cos(a)}, 0.834f, jumpEvery, state);
                held += Leaves(body, state) ? 0 : 1;
            }
        }
        if (held > 0)
        {
            std::printf("  state %d: %d of 8 bodies that jumped under the belfry's floor are held there\n", state, held);
        }
        CHECK(held == 0);
    }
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
    TestSlots(w);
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
