// test_slice.cpp - the second street of the harbour and the market, stood on by the real body (docs/DESIGN.md 7.4, 7.5, 7.7, 14, map v5).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_slice.cpp -o test_slice
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only slice
// Reads data/town.dlt (python tools/dlmap.py build) and data/slice.csv (the table of finds, tools/map/island/finds.py). Checks:
//   1. every find that is a floor (a view, a mark, a way) has a floor under it, in each moment it is in, that the body stands on at that height: a find that is only a scene
//      may stand where a prop is, so it is not stood on;
//   2. the things that the plan says exist in one moment only really are in that moment: the mole is a floor in both, the gangway to it only in A, the ramp of the corner house only in B;
//   3. the heights that make the second street (the crate ladder: 1.5 m, 1.5 m and 1.3 m; the back wall of the corner house over its floor; the orchard terraces) are ledges: more
//      than a step and no more than the clamber, so that the body climbs them and does not walk over them;
//   4. the quay is level to the front of its coping in both moments: a body set down on the coping stays there and does not slide into the harbour.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

namespace
{

using dl::Player;
using dl::Vec3;
namespace town = dl::town;

constexpr float kDt = 1.0f / 60.0f;

struct Row
{
    std::string id;
    std::string kind;
    int moments = 0;
    Vec3 at{};     // x, up, z of the game
    std::string after;
    bool stands = false;
};

std::vector<Row> ReadRows()
{
    std::vector<Row> out;
    std::ifstream in("data/slice.csv");
    std::string line;
    while (std::getline(in, line))
    {
        if (line.empty() || line[0] == '#')
        {
            continue;
        }
        std::vector<std::string> f;
        std::stringstream ss(line);
        std::string cell;
        while (std::getline(ss, cell, ','))
        {
            f.push_back(cell);
        }
        while (f.size() < 9)
        {
            f.emplace_back();
        }
        if (f[0] != "F")
        {
            continue; // an L row is a place where the lantern is set down (tests/test_route.cpp)
        }
        Row r;
        r.id = f[1];
        r.kind = f[2];
        r.moments = std::atoi(f[3].c_str());
        r.at = {static_cast<float>(std::atof(f[4].c_str())), static_cast<float>(std::atof(f[5].c_str())), static_cast<float>(std::atof(f[6].c_str()))};
        r.after = f[7];
        r.stands = f[8] == "1";
        out.push_back(r);
    }
    return out;
}

struct World
{
    town::TriMesh a;
    town::TriMesh b;
    town::Moments moments;
    explicit World(const town::TownData& t) : a(t.BuildMesh(0)), b(t.BuildMesh(1)), moments(&a, &b) {}
    World(const World&) = delete;
    World& operator=(const World&) = delete;

    /// The highest floor under (x, z) within [y0, y1] in `layer`.
    bool Floor(float x, float z, float y1, float y0, int layer, float& y) const
    {
        return (layer == 0 ? a : b).HighestBelow(x, z, y1, y0, y);
    }
};

const town::TownData& Town()
{
    static town::TownData data;
    static bool loaded = false;
    if (!loaded)
    {
        std::string error;
        loaded = data.Load(town::kPath, error);
        if (!loaded)
        {
            std::printf("  cannot load %s: %s\n", town::kPath, error.c_str());
        }
    }
    return data;
}

/// Stands the real body at (x, z) over `up` + 0.4 m in `layer` and lets it settle: where it ends and whether it is on the ground.
bool Stand(const World& w, float x, float up, float z, int layer, float& feetY)
{
    Player body;
    body.SetTown(&w.moments);
    body.SetSpawn({x, up + 0.4f, z});
    body.Respawn();
    for (int i = 0; i < 40; ++i)
    {
        body.Update({}, {0.0f, 0.0f, 1.0f}, layer, kDt);
    }
    feetY = body.Feet().y;
    return body.Grounded() && std::fabs(body.Feet().x - x) < 0.6f && std::fabs(body.Feet().z - z) < 0.6f;
}

void TestFinds(const World& w)
{
    const std::vector<Row> rows = ReadRows();
    CHECK(rows.size() >= 40);
    int stood = 0;
    int bad = 0;
    for (const Row& r : rows)
    {
        if (!r.stands)
        {
            continue;
        }
        for (int layer = 0; layer < 2; ++layer)
        {
            if ((r.moments & (1 << layer)) == 0)
            {
                continue;
            }
            float y = 0.0f;
            const bool ok = Stand(w, r.at.x, r.at.y, r.at.z, layer, y) && std::fabs(y - r.at.y) < 0.6f;
            ++stood;
            if (!ok)
            {
                ++bad;
                std::printf("  not a floor: %s (%s) in %c at %.1f %.1f %.1f, the body ends at %.2f\n", r.id.c_str(), r.kind.c_str(), layer == 0 ? 'A' : 'B', static_cast<double>(r.at.x),
                            static_cast<double>(r.at.y), static_cast<double>(r.at.z), static_cast<double>(y));
            }
        }
    }
    std::printf("  finds stood on: %d, not a floor: %d\n", stood, bad);
    CHECK(stood > 20 && bad == 0);
}

/// The height of the highest floor at (x, z) in `layer` up to `top`; -1000 when there is none.
float FloorAt(const World& w, float x, float z, float top, int layer)
{
    float y = 0.0f;
    return w.Floor(x, z, top, -6.0f, layer, y) ? y : -1000.0f;
}

void TestMomentsOfTheSecondStreet(const World& w)
{
    const town::TownData& t = Town();
    // the mole is a floor at 1.6 m in both moments (low: the open sea is seen over it)
    CHECK(std::fabs(FloorAt(w, 20.0f, -44.9f, 5.0f, 0) - 1.6f) < 0.1f && std::fabs(FloorAt(w, 20.0f, -44.9f, 5.0f, 1) - 1.6f) < 0.1f);
    // the fair's gangway from the east end of the quay to the mole (spec.GANGWAY): a floor of A half way between the coping (1.05 m) and the mole (1.6 m), nothing in B
    const float gangA = FloorAt(w, 46.15f, -32.3f, 3.0f, 0);
    CHECK(gangA > 1.2f && gangA < 1.45f && FloorAt(w, 46.15f, -32.3f, 3.0f, 1) < 0.0f);
    // the end of the pier: a deck in A (1.0 m), in B the last 4.6 m are gone; and open water from its end in A to the mole, more than a jump
    CHECK(std::fabs(FloorAt(w, 9.2f, -38.2f, 3.0f, 0) - 1.0f) < 0.1f && FloorAt(w, 9.2f, -38.2f, 3.0f, 1) < 0.0f);
    for (const float z : {-39.5f, -41.0f, -42.6f})
    {
        CHECK(FloorAt(w, 9.2f, z, 3.0f, 0) < 0.0f);
    }
    // the corner house: its roof is a floor of A at 7.3 m; in B the first floor is at 4.3 m and the ramp climbs to it from the quay
    CHECK(std::fabs(FloorAt(w, -4.95f, -14.0f, 9.0f, 0) - 7.3f) < 0.1f);
    CHECK(std::fabs(FloorAt(w, -4.95f, -14.0f, 9.0f, 1) - 4.3f) < 0.1f);
    const float rampLow = FloorAt(w, -4.95f, -21.0f, 9.0f, 1);
    const float rampHigh = FloorAt(w, -4.95f, -16.0f, 9.0f, 1);
    CHECK(rampLow > 0.9f && rampLow < 2.0f && rampHigh > 3.2f && rampHigh < 4.4f && rampHigh - rampLow > 1.5f);
    // the crate ladder of A: three ledges (1.5 m, 1.5 m, 1.3 m) from the quay to the roof of the second shed; in B the crates are gone
    const float c1 = FloorAt(w, 29.0f, -21.3f, 7.0f, 0);
    const float c2 = FloorAt(w, 30.9f, -21.3f, 7.0f, 0);
    const float roof = FloorAt(w, 30.9f, -17.5f, 7.0f, 0);
    CHECK(c1 - 1.0f > 0.45f && c1 - 1.0f <= 2.0f && c2 - c1 > 0.45f && c2 - c1 <= 2.0f && roof - c2 > 0.45f && roof - c2 <= 2.0f);
    CHECK(FloorAt(w, 29.0f, -21.3f, 7.0f, 1) < 1.5f);
    // P1 (docs/DESIGN.md 8.1): in A the rack of nets on the first roof is a wall (not climbed); in B the roof of the second shed has fallen to a heap under a clamber
    CHECK(FloorAt(w, 27.9f, -18.0f, 10.0f, 0) - 5.3f > 2.6f && std::fabs(FloorAt(w, 27.9f, -18.0f, 10.0f, 1) - 5.3f) < 0.1f);
    CHECK(std::fabs(FloorAt(w, 30.0f, -18.6f, 7.0f, 0) - 5.3f) < 0.1f && FloorAt(w, 30.0f, -18.6f, 7.0f, 1) < 2.0f);
    // the orchard: three terraces, each a ledge over the one below
    const float o1 = FloorAt(w, 40.0f, -6.4f, 14.0f, 0);
    const float o2 = FloorAt(w, 40.0f, -2.4f, 14.0f, 0);
    const float o3 = FloorAt(w, 40.0f, 1.0f, 14.0f, 0);
    CHECK(o2 - o1 > 0.45f && o2 - o1 <= 2.0f && o3 - o2 > 0.45f && o3 - o2 <= 2.0f);
    CHECK(t.things.size() >= 10);
}

/// B has no gangway: the mole is reached along the shore of the east cove, over a ledge at its root (0.6 m, the clamber).
void TestMoleFromTheCove(const World& w)
{
    Player body;
    body.SetTown(&w.moments);
    body.SetSpawn({52.0f, 1.8f, -26.5f}); // the foot of the mole's root, on the rocks of the east cove
    body.Respawn();
    const Vec3 look{0.9f, 0.0f, -0.4f}; // along the shore and up onto the mole
    for (int i = 0; i < 30; ++i)
    {
        body.Update({}, look, 1, kDt);
    }
    Player::Input in;
    in.moveForward = 1.0f;
    float highest = 0.0f;
    float atX = 0.0f;
    for (int i = 0; i < 60 * 2; ++i) // two seconds: down the rocks, up onto the mole and across it
    {
        body.Update(in, look, 1, kDt);
        if (body.Feet().y > highest)
        {
            highest = body.Feet().y;
            atX = body.Feet().x;
        }
    }
    std::printf("  from the cove to the mole in B: the highest the feet got was %.2f, at x %.2f; at the end %.2f %.2f %.2f\n", static_cast<double>(highest),
                static_cast<double>(atX), static_cast<double>(body.Feet().x), static_cast<double>(body.Feet().y), static_cast<double>(body.Feet().z));
    CHECK(highest > 1.5f && atX > 53.0f); // up on the mole (1.6 m; the rocks of the cove are 1.3 m at most), over its side at its root
}

} // namespace

/// test_slice probe x z: every floor under (x, z) in both moments, from the top (for a place that the test does not like).
void Probe(const World& w, float x, float z)
{
    for (int layer = 0; layer < 2; ++layer)
    {
        std::printf("  %c at %.2f %.2f:", layer == 0 ? 'A' : 'B', static_cast<double>(x), static_cast<double>(z));
        float top = 60.0f;
        float y = 0.0f;
        while (top > -6.0f && w.Floor(x, z, top, -6.0f, layer, y))
        {
            std::printf(" %.2f", static_cast<double>(y));
            top = y - 0.05f;
        }
        std::printf("\n");
    }
}

/// The quay's edge (tools/map/island/parts/harbour.py quay_stone): the coping is a solid lip, so the floor is level out to its front and a body left on it stays put.
void TestQuayEdge(const World& w)
{
    for (const float x : {-18.0f, -2.0f, 5.0f, 20.0f, 30.0f, 36.0f})
    {
        const float face = -26.0f - 0.0035f * (x - 11.0f) * (x - 11.0f); // terrain.quay_face
        for (int layer = 0; layer < 2; ++layer)
        {
            for (const float in : {0.1f, 0.5f, 0.95f})
            {
                CHECK(std::fabs(FloorAt(w, x, face - in, 3.0f, layer) - 1.05f) < 0.08f);
            }
            Player body;
            body.SetTown(&w.moments);
            body.SetSpawn({x, 1.2f, face - 0.9f});
            body.Respawn();
            for (int i = 0; i < 90; ++i)
            {
                body.Update({}, {0.0f, 0.0f, -1.0f}, layer, kDt);
            }
            const Vec3 f = body.Feet();
            CHECK(std::fabs(f.z - (face - 0.9f)) < 0.05f && std::fabs(f.y - 1.05f) < 0.08f);
        }
    }
}

int main(int argc, char** argv)
{
    const town::TownData& t = Town();
    if (t.polygons.empty())
    {
        return 1;
    }
    World w(t);
    if (argc >= 4 && std::string(argv[1]) == "probe")
    {
        Probe(w, static_cast<float>(std::atof(argv[2])), static_cast<float>(std::atof(argv[3])));
        return 0;
    }
    TestFinds(w);
    TestMomentsOfTheSecondStreet(w);
    TestMoleFromTheCove(w);
    TestQuayEdge(w);
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
