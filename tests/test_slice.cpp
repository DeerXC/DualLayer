// test_slice.cpp - the second street of the harbour and the market, stood on by the real body (docs/DESIGN.md 7.4, 7.5, 7.7).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_slice.cpp -o test_slice
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only slice
// Reads data/town.dlt (python tools/dlmap.py build) and data/slice.csv (the table of finds, tools/map/island/finds.py). Checks:
//   1. every find that is a floor (a view, a mark, a way) has a floor under it that the body stands on at that height, in each prop state its row names: a
//      find that is only a scene may stand where a prop is, so it is not stood on;
//   2. the island has what the plan puts in the evening: the mole, the gangway to it, the deck of the pier, the roof of the corner house, the
//      roof of the second shed;
//   3. the heights that make the second street (the crate ladder: 1.5 m, 1.5 m and 1.3 m; the orchard terraces) are ledges: more
//      than a step and no more than the clamber, so that the body climbs them and does not walk over them;
//   4. the quay is level to the front of its coping: a body set down on the coping stays there and does not slide into the harbour.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <array>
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
    unsigned states = 0; // its prop states (tools/map/town/slice_csv.py)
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
        Row r;
        r.id = f[1];
        r.kind = f[2];
        r.states = static_cast<unsigned>(std::atoi(f[3].c_str()));
        r.at = {static_cast<float>(std::atof(f[4].c_str())), static_cast<float>(std::atof(f[5].c_str())), static_cast<float>(std::atof(f[6].c_str()))};
        r.after = f[7];
        r.stands = f[8] == "1";
        out.push_back(r);
    }
    return out;
}

struct World
{
    town::TriMesh island;
    std::array<town::TriMesh, dl::scene::kStateCount> props; ///< [state]: its solid props, as app/TownSession.cpp builds them
    /// [state]: the island and the props of that state in layer 0, where the body is stood (the game's Moments holds the two
    /// states of its layers; a find of noon or of the festival is stood on in its own state here)
    std::array<town::Moments, dl::scene::kStateCount> moments;
    explicit World(const town::TownData& t)
        : island(t.BuildMesh(town::TownData::kBase)),
          props{t.BuildMesh(0), t.BuildMesh(1), t.BuildMesh(2), t.BuildMesh(3)},
          moments{town::Moments(&island, {&props[0], nullptr}), town::Moments(&island, {&props[1], nullptr}),
                  town::Moments(&island, {&props[2], nullptr}), town::Moments(&island, {&props[3], nullptr})}
    {
    }
    World(const World&) = delete;
    World& operator=(const World&) = delete;

    /// The highest floor under (x, z) within [y0, y1] in the evening: the island and the evening's props, as the game stands on them.
    bool Floor(float x, float z, float y1, float y0, float& y) const
    {
        return moments[dl::scene::kStateEvening].FloorAt(x, z, y1, y0, 0, y);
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

/// Stands the real body at (x, z) over `up` + 0.4 m in prop state `state` and lets it settle: where it ends and whether it is on the ground.
bool Stand(const World& w, int state, float x, float up, float z, float& feetY)
{
    Player body;
    body.SetTown(&w.moments[static_cast<std::size_t>(state)]);
    body.SetSpawn({x, up + 0.4f, z});
    body.Respawn();
    for (int i = 0; i < 40; ++i)
    {
        body.Update({}, {0.0f, 0.0f, 1.0f}, 0, kDt);
    }
    feetY = body.Feet().y;
    return body.Grounded() && std::fabs(body.Feet().x - x) < 0.6f && std::fabs(body.Feet().z - z) < 0.6f;
}

/// The finds known not to be a floor in the night: their rubble (a ramp, a climb to the first floor) is no prop of the storm state in the town file,
/// which holds the one island in every state. Each is printed and must still fail, so that a fix is seen and the line removed.
const char* const kNightOpen[] = {"corner ruin", "east shed"};

void TestFinds(const World& w)
{
    const std::vector<Row> rows = ReadRows();
    CHECK(rows.size() >= 40);
    int stood = 0;
    int bad = 0;
    int open = 0;
    for (const Row& r : rows)
    {
        for (int state = 0; state < dl::scene::kStateCount; ++state)
        {
            if (!r.stands || (r.states & dl::scene::StateBit(state)) == 0u)
            {
                continue;
            }
            float y = 0.0f;
            const bool ok = Stand(w, state, r.at.x, r.at.y, r.at.z, y) && std::fabs(y - r.at.y) < 0.6f;
            ++stood;
            bool known = false;
            for (const char* id : kNightOpen)
            {
                known = known || (state == dl::scene::kStateStorm && r.id == id);
            }
            if (known)
            {
                ++open;
                CHECK(!ok);
            }
            if (!ok)
            {
                bad += known ? 0 : 1;
                std::printf("  not a floor in state %d%s: %s (%s) at %.1f %.1f %.1f, the body ends at %.2f\n", state, known ? " (known open)" : "",
                            r.id.c_str(), r.kind.c_str(), static_cast<double>(r.at.x), static_cast<double>(r.at.y), static_cast<double>(r.at.z),
                            static_cast<double>(y));
            }
        }
    }
    std::printf("  finds stood on: %d, not a floor: %d, known open: %d\n", stood, bad, open);
    CHECK(stood > 20 && bad == 0 && open == static_cast<int>(std::size(kNightOpen)));
}

/// The height of the highest floor at (x, z) up to `top`; -1000 when there is none.
float FloorAt(const World& w, float x, float z, float top)
{
    float y = 0.0f;
    return w.Floor(x, z, top, -6.0f, y) ? y : -1000.0f;
}

void TestSecondStreet(const World& w)
{
    const town::TownData& t = Town();
    // the mole is a floor at 1.6 m (low: the open sea is seen over it)
    CHECK(std::fabs(FloorAt(w, 20.0f, -44.9f, 5.0f) - 1.6f) < 0.1f);
    // the fair's gangway from the east end of the quay to the mole (spec.GANGWAY): a floor half way between the coping (1.05 m) and the mole (1.6 m)
    const float gang = FloorAt(w, 46.15f, -32.3f, 3.0f);
    CHECK(gang > 1.2f && gang < 1.45f);
    // the end of the pier: a deck (1.0 m); and open water from its end to the mole, more than a jump
    CHECK(std::fabs(FloorAt(w, 9.2f, -38.2f, 3.0f) - 1.0f) < 0.1f);
    for (const float z : {-39.5f, -41.0f, -42.6f})
    {
        CHECK(FloorAt(w, 9.2f, z, 3.0f) < 0.0f);
    }
    // the corner house: its roof is a floor at 7.3 m
    CHECK(std::fabs(FloorAt(w, -4.95f, -14.0f, 9.0f) - 7.3f) < 0.1f);
    // the crate ladder: three ledges (1.5 m, 1.5 m, 1.3 m) from the quay to the roof of the second shed
    const float c1 = FloorAt(w, 29.0f, -21.3f, 7.0f);
    const float c2 = FloorAt(w, 30.9f, -21.3f, 7.0f);
    const float roof = FloorAt(w, 30.9f, -17.5f, 7.0f);
    CHECK(c1 - 1.0f > 0.45f && c1 - 1.0f <= 2.0f && c2 - c1 > 0.45f && c2 - c1 <= 2.0f && roof - c2 > 0.45f && roof - c2 <= 2.0f);
    // the roof of the second shed is a floor at 5.3 m
    CHECK(std::fabs(FloorAt(w, 30.0f, -18.6f, 7.0f) - 5.3f) < 0.1f);
    // the orchard: three terraces, each a ledge over the one below
    const float o1 = FloorAt(w, 40.0f, -6.4f, 14.0f);
    const float o2 = FloorAt(w, 40.0f, -2.4f, 14.0f);
    const float o3 = FloorAt(w, 40.0f, 1.0f, 14.0f);
    CHECK(o2 - o1 > 0.45f && o2 - o1 <= 2.0f && o3 - o2 > 0.45f && o3 - o2 <= 2.0f);
    CHECK(t.things.size() >= 10);
}

} // namespace

/// test_slice probe x z: every floor under (x, z), from the top (for a place that the test does not like).
void Probe(const World& w, float x, float z)
{
    std::printf("  at %.2f %.2f:", static_cast<double>(x), static_cast<double>(z));
    float top = 60.0f;
    float y = 0.0f;
    while (top > -6.0f && w.Floor(x, z, top, -6.0f, y))
    {
        std::printf(" %.2f", static_cast<double>(y));
        top = y - 0.05f;
    }
    std::printf("\n");
}

/// The quay's edge (tools/map/island/parts/harbour.py quay_stone): the coping is a solid lip, so the floor is level out to its front and a body left on it stays put.
void TestQuayEdge(const World& w)
{
    for (const float x : {-18.0f, -2.0f, 5.0f, 20.0f, 30.0f, 36.0f})
    {
        const float face = -26.0f - 0.0035f * (x - 11.0f) * (x - 11.0f); // terrain.quay_face
        for (const float in : {0.1f, 0.5f, 0.95f})
        {
            CHECK(std::fabs(FloorAt(w, x, face - in, 3.0f) - 1.05f) < 0.08f);
        }
        Player body;
        body.SetTown(&w.moments[dl::scene::kStateEvening]);
        body.SetSpawn({x, 1.2f, face - 0.9f});
        body.Respawn();
        for (int i = 0; i < 90; ++i)
        {
            body.Update({}, {0.0f, 0.0f, -1.0f}, 0, kDt);
        }
        const Vec3 f = body.Feet();
        CHECK(std::fabs(f.z - (face - 0.9f)) < 0.05f && std::fabs(f.y - 1.05f) < 0.08f);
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
    TestSecondStreet(w);
    TestQuayEdge(w);
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
