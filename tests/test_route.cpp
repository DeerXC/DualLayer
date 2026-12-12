// test_route.cpp - the harbour of slice a played through by a solver (docs/DESIGN.md 3.4, 7.4, 8.1, 8.2 and 11): what is open from the start,
// what each act opens, and what no body can get past. Reads data/town.dlt (python tools/dlmap.py build).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_route.cpp -o test_route
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only route
// The solver: a flood over cells of 0.5 m of both moments. From a cell the body walks to a neighbour (a step up of at most 0.45 m, or a jump up
// of at most 1.35 m onto a ledge up to 1 m away, any drop that lands, no slope over 53 degrees; it fits there and halfway); it clambers onto a
// ledge whose top is up to 2.0 m over the cell it stands on and at least 0.5 m deep, where the whole body fits (the clamber of Player.h: a jump
// adds nothing to it); it switches where it stands when it fits in the other moment (and falls there when there is no floor); never in the air:
// the game switches only with the feet on the ground (docs/DESIGN.md 3.1). The lantern: a stage may name a spot for it in A. The body starts with it in
// the hand and may switch anywhere; within its reach at the spot, in A, it sets it down, and then switches only with the feet inside its circle
// (Lantern::LetsSwitch), and takes it up again within reach (refused when that would leave the body without its floor). Each cell is
// reached with the lantern carried or set down, as two states. The water of a moment is not walked. A handle is reached in A within its
// reach. Ways: test_route [every] x y z [thing names done, ';'-separated] [L] prints the way found to (x, y, z); test_route probe x y z ...
// prints the floor and the fit there in both moments.
// The stages of the harbour, each proved with the intended body and with the maximal body (which only ever has more: a jump of 1.8 m, and a
// running jump over a gap by the rule of reach.h; TestJumpReach in test_player.cpp holds the rule to the real controller):
//   0. nothing done: from the start in B the quay, the sea stair and the plateau, the mule road, the boat sheds by their ballast stones and the
//      way to the sea gate in A (its winch is reached) and the desk of the office are reached; the upper room of the office, the pier end in B
//      and the deck of the Alba are not
//   1. the crate pushed (T2): the upper room is reached in B by the stone and the clamber; nothing else is new
//   2. the crew list taken and given (Q1): the Alba's deck is reached in B
//   3. the lantern set down at the pier end in A (T3): the pier end is reached in B
//   P1. the planks (docs/DESIGN.md 8.1): the net loft is not reached in either moment until the tarred plank lies across the roofs of the first two sheds;
//      the raw one there is gone in B and leaves the gap open
//   P2. the pot (8.1): in the shade nothing grows; on the sunny step it is an olive in B, and her line in its crown is reached
//   P3. the box (8.1): on his table under the tide line it is gone in B; on the high shelf over it his diary is in it and is read
// Returns 1 when a check fails.

#include "check.h"
#include "reach.h"
#include "scene/Carry.h"
#include "scene/Lantern.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <unordered_map>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <thread>
#include <unordered_set>
#include <vector>

namespace
{

using dl::Vec3;
namespace town = dl::town;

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

constexpr float kCell = 0.5f;
bool g_verbose = false;
int g_every = 0;               ///< every how many cells Way prints one (1 with the argument "every"; else 8)
// a jump onto a ledge: the jump of the body less 0.15 m for the arc (the main path asks 1.2 m, optional routes 1.3 m:
// docs/DESIGN.md 11). main() fails when the jump of the controller is less than this.
constexpr float kClamber = 2.0f;  // the clamber of Player.h (clamberHeight)
constexpr float kGrip = 3.0f;     // a jump that catches a marked ledge (Player.h gripHeight, Grip)
constexpr float kGripReach = 0.75f; // UNITS: metres from the cell of the top to the grip line (half a cell to the face, and the diagonal)
constexpr float kStep = 1.35f;
// Maximal: the whole jump and more (Player::Settings::jumpHeight is 1.5 m; there is no climb). The solver's numbers are
// above the controller's on purpose: a way round that the solver does not find is not there for the real body either
constexpr float kStepMax = 1.75f;
// the body of the game: the running jump of the maximal body comes from these (reach.h)
const dl::Player::Settings kBody{};

enum class Body
{
    Intended,
    Maximal
};

class Solver
{
  public:
    explicit Solver(const town::TownData& t, Body body = Body::Intended)
        : m_t(t), m_a(t.BuildMesh(0)), m_b(t.BuildMesh(1)), m_moments(&m_a, &m_b), m_max(body == Body::Maximal)
    {
        m_moments.SetGrips(&t.grips);
        m_things.Init(t);
        m_things.ApplyTo(m_moments);
        m_carry.Init(t);
        m_carry.ApplyTo(m_moments);
        m_carry.Tell(m_things); // a thing that comes after a big thing (the diary of P3) is there while that stands in B
        RebuildPlates();
        m_radius = dl::Player().GetSettings().radius;
        m_x0 = m_z0 = 1.0e9f;
        float x1 = -1.0e9f, z1 = -1.0e9f;
        for (const town::Street& s : t.streets)
        {
            for (const Vec3& p : s.line)
            {
                m_x0 = std::min(m_x0, p.x);
                m_z0 = std::min(m_z0, p.z);
                x1 = std::max(x1, p.x);
                z1 = std::max(z1, p.z);
            }
        }
        for (const town::Place& p : t.places)
        {
            m_x0 = std::min(m_x0, p.at.x);
            m_z0 = std::min(m_z0, p.at.z);
            x1 = std::max(x1, p.at.x);
            z1 = std::max(z1, p.at.z);
        }
        // the lattice is anchored to the half-metre lines of the island, not to the least coordinate of the data: the narrow ways (the stairs of the towers are 1.0 m wide, the body is 0.7 m)
        // are passed or not by where the cells fall, and the lattice moved by a hand's breadth whenever a road did (the tower stair was reached, then not, with no change to it)
        m_x0 = std::floor((m_x0 - 20.0f) / kCell) * kCell;
        m_z0 = std::floor((m_z0 - 20.0f) / kCell) * kCell;
        m_nx = static_cast<int>((x1 + 20.0f - m_x0) / kCell) + 1;
        m_nz = static_cast<int>((z1 + 20.0f - m_z0) / kCell) + 1;
    }
    Solver(const Solver&) = delete;
    Solver& operator=(const Solver&) = delete;

    void Do(int thing)
    {
        const town::ThingDef& d = m_t.things[static_cast<std::size_t>(thing)];
        const Vec3 feet{d.handle.x, d.handle.y - 1.1f, d.handle.z};
        const Vec3 none[1] = {{0.0f, -100.0f, 0.0f}};
        if (d.verb == town::Verb::Push) // pushed to its goal by hand (scene/Shove.h; test_things pushes each one there frame by frame)
        {
            m_things.PutAtGoal(static_cast<std::size_t>(thing), m_moments, m_traces);
        }
        else
        {
            m_things.Use(feet, none, 1, m_radius, 0, m_moments, m_traces);
        }
        RebuildPlates();
        m_fits.clear();
    }
    /// Moves big thing `big` to slot `slot` as the player does in A: taken where it lies, put down from beside the slot (Carry.h decides).
    /// The body stands on a floor of A that the last flood reached, so a slot on a high shelf is used from the floor under it, and never
    /// from behind a wall.
    bool Move(int big, int slot)
    {
        const town::SlotDef& from = m_t.slots[static_cast<std::size_t>(m_carry.SlotOf(static_cast<std::size_t>(big)))];
        const town::SlotDef& to = m_t.slots[static_cast<std::size_t>(slot)];
        // the body stands beside a slot, across its length, on the side where that slot (and not a neighbour) is the one in reach; or
        // beyond one of its ends (a plank across a gap is put down from the roof at one end)
        const float end = m_t.bigs[static_cast<std::size_t>(big)].half.x + 0.5f;
        const float c = 0.8f;
        const float sides[4][2] = {{0.0f, c}, {0.0f, -c}, {end, 0.0f}, {-end, 0.0f}}; // (along, across)
        const auto aside = [this](const town::SlotDef& d, const float* side)
        {
            const float cs = std::cos(d.yaw), sn = std::sin(d.yaw);
            Vec3 p{d.at.x + cs * side[0] - sn * side[1], d.at.y, d.at.z + sn * side[0] + cs * side[1]};
            float y = 0.0f;
            const bool stood = Floor(p.x, p.z, d.at.y + 0.5f, d.at.y - town::kBigReachUp, 0, y) && Reached({p.x, y, p.z}, kCell, 0, 0.3f);
            p.y = stood ? y : -1000.0f; // no floor reached there: out of reach of every slot
            return p;
        };
        const Vec3 none[1] = {{0.0f, -100.0f, 0.0f}};
        bool taken = false;
        bool put = false;
        for (const float* side : sides)
        {
            if (!taken && m_carry.TakeInReach(aside(from, side)) == big)
            {
                taken = m_carry.Take(aside(from, side), true, 0, m_moments) == town::Carry::Result::Taken;
            }
        }
        for (const float* side : sides)
        {
            if (taken && !put && m_carry.SlotInReach(aside(to, side)) == slot)
            {
                put = m_carry.Put(aside(to, side), true, 0, none, 1, m_radius, m_moments) == town::Carry::Result::Put;
            }
        }
        m_carry.Tell(m_things);
        RebuildPlates();
        m_fits.clear();
        return put;
    }
    /// True when thing `i` is there at all (Things.h: it may come after a thing opened or a big thing that stands in B).
    bool Exists(int i) const
    {
        return m_things.Exists(static_cast<std::size_t>(i));
    }
    void SetLantern(const Vec3& foot)
    {
        m_spot = {{foot.x, foot.y + town::kLanternUp, foot.z}, town::kRadius};
        m_spotFoot = foot;
        m_moments.SetCircle(m_spot);
        m_fits.clear();
    }
    void NoLantern()
    {
        m_spot = {};
        m_moments.SetCircle({});
        m_fits.clear();
    }
    int Find(const char* name) const
    {
        for (std::size_t i = 0; i < m_t.things.size(); ++i)
        {
            if (m_t.things[i].name == name)
            {
                return static_cast<int>(i);
            }
        }
        return -1;
    }

    /// Floods from `from` (in the moment `layer`).
    void Flood(const Vec3& from, int layer)
    {
        m_seen.clear();
        m_open.clear();
        m_all.clear();
        m_edges.clear();
        m_current = -1;
        m_how = 'w';
        UseLamp(0); // the lantern in the hand at the start
        float y = 0.0f;
        if (Floor(from.x, from.z, from.y + 0.5f, from.y - 3.0f, layer, y))
        {
            Visit(Ix(from.x), Iz(from.z), y, layer);
        }
        std::size_t head = 0;
        while (true)
        {
            for (; head < m_open.size(); ++head) // breadth first: the ways found are short
            {
                const Node n = m_open[head];
                m_current = n.parent;
                UseLamp(n.lamp);
                Expand(n);
                if (g_verbose && m_all.size() % 20000 == 0)
                {
                    std::printf("    ... %zu\n", m_all.size());
                    std::fflush(stdout);
                }
            }
            if (m_edges.empty())
            {
                break;
            }
            // walking is done: now the running jumps from the edges, to places that walking did not reach (the arc is the costly part: it is tried only for those)
            std::vector<Node> edges;
            edges.swap(m_edges);
            for (const Node& n : edges)
            {
                m_current = n.parent;
                UseLamp(n.lamp);
                LongJumps(n);
            }
        }
        UseLamp(m_spot.On() ? 1 : 0); // after the flood the moments hold the circle of the stage again (probes, Move)
    }
    /// True when the flood came within `r` metres (on the ground plane) and 2 m (up and down) of `p`, in `layer` (-1:
    /// any).
    bool Reached(const Vec3& p, float r = 1.0f, int layer = -1, float dy = 2.0f) const ///< dy: how far in height a cell may be from p (2 m, or less to tell two floors apart)
    {
        for (const Node& n : m_all)
        {
            const float dx = X(n.i) - p.x;
            const float dz = Z(n.j) - p.z;
            if (dx * dx + dz * dz <= r * r && std::fabs(n.y - p.y) < dy && (layer < 0 || n.layer == layer))
            {
                return true;
            }
        }
        return false;
    }
    /// A handle is used standing in A within reach of it.
    bool HandleReached(int thing) const
    {
        const town::ThingDef& d = m_t.things[static_cast<std::size_t>(thing)];
        return Reached({d.handle.x, d.handle.y - 1.1f, d.handle.z}, town::kHandleReach - 0.3f, 0);
    }
    /// Prints the way the flood found to near `p`: its switches and every 8th cell.
    void Way(const Vec3& p) const
    {
        int best = -1;
        float bd = 1.0e9f;
        for (std::size_t k = 0; k < m_all.size(); ++k)
        {
            const Node& n = m_all[k];
            const float d = std::fabs(X(n.i) - p.x) + std::fabs(Z(n.j) - p.z) + std::fabs(n.y - p.y);
            if (d < bd)
            {
                bd = d;
                best = static_cast<int>(k);
            }
        }
        std::vector<int> way;
        for (int k = best; k >= 0; k = m_all[static_cast<std::size_t>(k)].parent)
        {
            way.push_back(k);
        }
        std::reverse(way.begin(), way.end());
        for (std::size_t q = 0; q < way.size(); ++q)
        {
            const Node& n = m_all[static_cast<std::size_t>(way[q])];
            if (n.how != 'w' || q % (g_every > 0 ? g_every : 8) == 0 || q + 1 == way.size())
            {
                std::printf("      %c %c %.1f %.1f %.1f\n", n.how, n.layer == 0 ? 'A' : 'B',
                            static_cast<double>(X(n.i)), static_cast<double>(n.y), static_cast<double>(Z(n.j)));
            }
        }
    }
    /// Prints the cells of the flood within r metres (on the ground plane) and dy (up and down) of p, in `layer` (-1: any), with how each was reached.
    void Near(const Vec3& p, float r, float dy, int layer) const
    {
        for (const Node& n : m_all)
        {
            const float dx = X(n.i) - p.x, dz = Z(n.j) - p.z;
            if (dx * dx + dz * dz <= r * r && std::fabs(n.y - p.y) < dy && (layer < 0 || n.layer == layer))
            {
                std::printf("      cell %c %.2f %.2f %.2f (%c)\n", n.layer == 0 ? 'A' : 'B', static_cast<double>(X(n.i)), static_cast<double>(n.y), static_cast<double>(Z(n.j)), n.how);
            }
        }
    }
    void Probe(float x, float y, float z)
    {
        for (int layer = 0; layer < 2; ++layer)
        {
            float f = 0.0f;
            const bool has = Floor(x, z, y + 0.5f, y - 3.0f, layer, f);
            std::printf("  %c: floor %d %.2f fits %d steep? sub %d\n", layer == 0 ? 'A' : 'B', has ? 1 : 0,
                        static_cast<double>(f), Fits(x, f + 0.05f, z, layer) ? 1 : 0,
                        m_t.Submerged({x, f + 0.05f, z}, layer) ? 1 : 0);
            for (int i = 0; i < 3; ++i)
            {
                Vec3 c{x, f + 0.05f + m_radius + 0.02f + 0.6f * static_cast<float>(i), z};
                const Vec3 c0 = c;
                const float d = m_moments.PushOut(c, m_radius - 0.03f, layer);
                std::printf("     ball %d pushed %.3f to %.2f %.2f %.2f (from %.2f)\n", i, static_cast<double>(d),
                            static_cast<double>(c.x), static_cast<double>(c.y), static_cast<double>(c.z),
                            static_cast<double>(c0.y));
            }
        }
    }
    std::size_t Size() const
    {
        return m_all.size();
    }

  private:
    struct Node
    {
        int i, j;
        float y;
        int layer;
        int parent = -1;
        char how = 'w'; ///< w walk, s switch, j running jump (Maximal only), c clamber, l the lantern set down or taken up
        int lamp = 0;   ///< 0 the lantern in the hand, 1 set down at the spot of the stage
    };
    town::Circle m_spot{};  ///< the circle of the lantern set down at the spot of the stage (none: no spot, it stays in the hand)
    Vec3 m_spotFoot{};      ///< ... and the foot of the lantern there
    int m_lamp = 0;         ///< the lantern state of the node being expanded: the moments hold its circle (UseLamp)
    int m_visitLamp = 0;    ///< the lantern state that Visit gives a new node

    /// The lantern state `lamp` for the questions that follow: the circle in the moments, the state of the nodes visited.
    void UseLamp(int lamp)
    {
        m_lamp = lamp;
        m_visitLamp = lamp;
        m_moments.SetCircle(lamp == 1 ? m_spot : town::Circle{});
    }
    int m_current = -1;
    std::vector<Node> m_edges; ///< the nodes at an edge that the maximal body may jump from, waiting for the walking to be done (Flood)
    char m_how = 'w';

    const town::TownData& m_t;
    town::TriMesh m_a;
    town::TriMesh m_b;
    town::Moments m_moments;
    town::Things m_things;
    town::Carry m_carry;
    town::Traces m_traces;
    bool m_max = false;
    float m_radius = 0.35f;
    float m_x0 = 0.0f, m_z0 = 0.0f;
    int m_nx = 0, m_nz = 0;
    std::unordered_set<long long> m_seen;
    std::vector<Node> m_open;
    std::vector<Node> m_all;

    int Ix(float x) const
    {
        return static_cast<int>(std::lround((x - m_x0) / kCell));
    }
    int Iz(float z) const
    {
        return static_cast<int>(std::lround((z - m_z0) / kCell));
    }
    float X(int i) const
    {
        return m_x0 + static_cast<float>(i) * kCell;
    }
    float Z(int j) const
    {
        return m_z0 + static_cast<float>(j) * kCell;
    }

    /// The highest floor between y0 and y1 that the body would stand on in `layer` (with the circle, the floors of A in
    /// it).
    /// The floors of one column of the grid in one moment, highest first, found once (a flood asks the same column about sixty times) with, for each, whether the body slides off it
    /// (Steep, found when first needed: 0 not yet, 1 flat enough, 2 too steep).
    struct Column
    {
        bool built = false;
        std::vector<float> h;
        std::vector<signed char> steep;
    };
    mutable std::vector<Column> m_cols[2];

    /// The column at (x, z) of mesh `which` (0 A, 1 B) when (x, z) is a cell of the grid, else null.
    Column* ColumnAt(float x, float z, int which) const
    {
        const int i = Ix(x), j = Iz(z);
        if (i < 0 || j < 0 || i >= m_nx || j >= m_nz || std::fabs(X(i) - x) > 1.0e-3f || std::fabs(Z(j) - z) > 1.0e-3f)
        {
            return nullptr;
        }
        std::vector<Column>& all = m_cols[which];
        if (all.empty())
        {
            all.resize(static_cast<std::size_t>(m_nx) * static_cast<std::size_t>(m_nz));
        }
        Column& c = all[static_cast<std::size_t>(j) * static_cast<std::size_t>(m_nx) + static_cast<std::size_t>(i)];
        if (!c.built)
        {
            const town::TriMesh& mesh = which == 0 ? m_a : m_b;
            float top = 1.0e4f, h = 0.0f;
            while (mesh.HighestBelow(x, z, top, -300.0f, h))
            {
                c.h.push_back(h);
                top = h - 0.005f;
            }
            c.steep.assign(c.h.size(), 0);
            c.built = true;
        }
        return &c;
    }

    /// The highest floor of mesh `which` in [y0, y1] that `keep` accepts (it is given the height), as a position in the column; -1 for none.
    template <class Keep> static int PickFloor(const Column& c, float y1, float y0, Keep keep)
    {
        for (std::size_t k = 0; k < c.h.size(); ++k)
        {
            if (c.h[k] > y1)
            {
                continue;
            }
            if (c.h[k] < y0)
            {
                break;
            }
            if (keep(c.h[k]))
            {
                return static_cast<int>(k);
            }
        }
        return -1;
    }

    bool SteepAt(Column& c, int k, int which, float x, float z) const
    {
        signed char& s = c.steep[static_cast<std::size_t>(k)];
        if (s == 0)
        {
            s = Steep(which == 0 ? m_a : m_b, x, z, c.h[static_cast<std::size_t>(k)]) ? 2 : 1;
        }
        return s == 2;
    }

    /// The floor of the town itself (not of the things) in [y0, y1]: from the columns when (x, z) is a cell of the grid.
    bool StaticFloor(float x, float z, float y1, float y0, int layer, float& y) const
    {
        bool found = false;
        const town::Circle& c = m_moments.GetCircle();
        Column* ca = ColumnAt(x, z, 0);
        Column* cb = ColumnAt(x, z, 1);
        if (ca == nullptr || cb == nullptr)
        {
            return StaticFloorUncached(x, z, y1, y0, layer, y); // a point that is not a cell of the grid (the start, a probe, a slope test)
        }
        int kFound = -1;
        int meshFound = 0;
        if (layer == 0)
        {
            kFound = PickFloor(*ca, y1, y0, [](float) { return true; }); // in A the circle changes nothing
            meshFound = 0;
        }
        else if (!c.On())
        {
            kFound = PickFloor(*cb, y1, y0, [](float) { return true; });
            meshFound = 1;
        }
        else
        {
            const int kb = PickFloor(*cb, y1, y0, [&](float h) { return !c.Contains({x, h, z}); });
            const int ka = PickFloor(*ca, y1, y0, [&](float h) { return c.Contains({x, h, z}); });
            if (kb >= 0 && (ka < 0 || cb->h[static_cast<std::size_t>(kb)] >= ca->h[static_cast<std::size_t>(ka)]))
            {
                kFound = kb;
                meshFound = 1;
            }
            else if (ka >= 0)
            {
                kFound = ka;
                meshFound = 0;
            }
        }
        if (kFound >= 0)
        {
            Column& col = meshFound == 0 ? *ca : *cb;
            y = col.h[static_cast<std::size_t>(kFound)];
            found = !SteepAt(col, kFound, meshFound, x, z); // a slope the body slides off (Player.h: about 53 degrees)
        }
        return found;
    }

    /// The same without the columns (a point off the grid).
    bool StaticFloorUncached(float x, float z, float y1, float y0, int layer, float& y) const
    {
        bool found = false;
        const town::Circle& c = m_moments.GetCircle();
        const auto take = [&](const town::TriMesh& mesh, bool inCircle)
        {
            float h = 0.0f;
            float top = y1;
            while (mesh.HighestBelow(x, z, top, y0, h))
            {
                const bool inside = c.Contains({x, h, z});
                if (inside == inCircle)
                {
                    if (!found || h > y)
                    {
                        y = h;
                        found = true;
                    }
                    return;
                }
                top = h - 0.01f;
            }
        };
        if (layer == 0)
        {
            found = m_a.HighestBelow(x, z, y1, y0, y); // in A the circle changes nothing
        }
        else if (!c.On())
        {
            found = m_b.HighestBelow(x, z, y1, y0, y);
        }
        else
        {
            take(m_b, false);
            take(m_a, true);
        }
        if (found && Steep(layer == 0 || !c.On() || !c.Contains({x, y, z}) ? (layer == 0 ? m_a : m_b) : m_a, x, z, y))
        {
            found = false; // a slope the body slides off (Player.h: about 53 degrees)
        }
        return found;
    }

    bool Floor(float x, float z, float y1, float y0, int layer, float& y) const
    {
        bool found = StaticFloor(x, z, y1, y0, layer, y);
        const town::Circle& c = m_moments.GetCircle();
        // the things are floors too (their boxes are in the moments' extra solids): a ray down through PushOut is
        // costly, so the boxes are looked at directly
        for (const Plate& p : m_plates[layer])
        {
            const float dx = x - p.cx, dz = z - p.cz;
            const float lu = dx * p.cs + dz * p.sn;
            const float lx = -dx * p.sn + dz * p.cs;
            if (std::fabs(lu) <= p.hu && std::fabs(lx) <= p.hz && p.top <= y1 && p.top >= y0 && (!found || p.top > y))
            {
                if (layer == 1 && c.On() && c.Contains({x, p.top, z}) && !p.ofA)
                {
                    continue; // a box of B only, inside the circle: not there
                }
                y = p.top;
                found = true;
            }
        }
        return found;
    }

    /// The top of a box of a thing that a body can stand on, as it is now (the state of the thing, whether it is there, whether it is solid at
    /// all): made again whenever a thing is done, so that `Floor` does not look at every box of the town for each cell.
    struct Plate
    {
        float cx, cz, cs, sn, hu, hz, top;
        bool ofA; ///< the box is in A too (a box of B only is not there inside the circle of the lantern)
    };
    std::vector<Plate> m_plates[2];

    void RebuildPlates()
    {
        for (int layer = 0; layer < 2; ++layer)
        {
            m_plates[layer].clear();
            for (std::size_t k = 0; k < m_t.things.size(); ++k)
            {
                if (!m_things.Exists(k) || !town::Things::IsSolid(m_t.things[k].verb))
                {
                    continue;
                }
                const std::uint8_t state = m_things.Open(k) ? 1 : 0;
                for (const town::ThingBox& b : m_t.things[k].boxes)
                {
                    if (b.state == state && (b.worlds & (1u << layer)) != 0u)
                    {
                        m_plates[layer].push_back({b.centre.x, b.centre.z, std::cos(b.yaw), std::sin(b.yaw), b.half.x, b.half.z,
                                                   b.centre.y + b.half.y, (b.worlds & 1u) != 0u});
                    }
                }
            }
            for (std::size_t k = 0; k < m_carry.Count(); ++k) // the big things on their slots: in A always, in B as the ledger says (a seed that grew: its tree)
            {
                const int slot = m_carry.SlotOf(k);
                town::ThingBox boxes[town::kTreeBoxes];
                int n = layer == 1 ? m_carry.TreeBoxes(k, boxes) : 0;
                const bool ofA = n == 0;                     // a tree is of B only: inside the circle of the lantern it is not there
                if (n == 0 && slot >= 0 && (layer == 0 || m_carry.StandsInB(k)))
                {
                    boxes[n++] = m_carry.BoxOn(k, slot);
                }
                for (int j = 0; j < n; ++j)
                {
                    const town::ThingBox& b = boxes[j];
                    m_plates[layer].push_back({b.centre.x, b.centre.z, std::cos(b.yaw), std::sin(b.yaw), b.half.x, b.half.z, b.centre.y + b.half.y, ofA});
                }
            }
        }
    }

    static bool Steep(const town::TriMesh& mesh, float x, float z, float y)
    {
        constexpr float d = 0.15f;
        float g = 0.0f;
        const float off[4][2] = {{d, 0.0f}, {-d, 0.0f}, {0.0f, d}, {0.0f, -d}};
        for (const auto& o : off)
        {
            float h = 0.0f;
            if (mesh.HighestBelow(x + o[0], z + o[1], y + 0.4f, y - 0.4f, h))
            {
                g = std::max(g, std::fabs(h - y) / d);
            }
        }
        return g > 1.33f;
    }

    /// Whether the whole body fits with its feet at (x, y, z) in `layer`: found once for each such place until a thing is done or the lantern is moved (a flood asks about the same
    /// place from every side of it: the middle of two cells is one place for both).
    bool Fits(float x, float y, float z, int layer) const
    {
        const float qx = (x - m_x0) * 4.0f, qz = (z - m_z0) * 4.0f; // quarters of a cell: the cells and the middles between them
        const long long ix = std::llround(qx), iz = std::llround(qz);
        const bool onGrid = std::fabs(qx - static_cast<float>(ix)) < 2.0e-3f && std::fabs(qz - static_cast<float>(iz)) < 2.0e-3f && ix >= 0 && iz >= 0 && ix < 8192 && iz < 8192;
        std::uint64_t key = 0;
        if (onGrid)
        {
            std::uint32_t bits = 0;
            std::memcpy(&bits, &y, sizeof(bits));
            key = ((((static_cast<std::uint64_t>(ix) * 8192u + static_cast<std::uint64_t>(iz)) * 2u + static_cast<std::uint64_t>(layer)) * 2u +
                    static_cast<std::uint64_t>(m_lamp)) << 32) | bits; // the circle of the lantern changes what fits
            const auto hit = m_fits.find(key);
            if (hit != m_fits.end())
            {
                return hit->second;
            }
        }
        const bool ok = FitsNow(x, y, z, layer);
        if (onGrid)
        {
            m_fits.emplace(key, ok);
        }
        return ok;
    }
    mutable std::unordered_map<std::uint64_t, bool> m_fits;

    bool FitsNow(float x, float y, float z, int layer) const
    {
        for (int i = 0; i < 3; ++i)
        {
            Vec3 c{x, y + m_radius + 0.06f + 0.6f * static_cast<float>(i), z}; // 0.06: clear of a stair of 32 degrees
            if (m_moments.PushOut(c, m_radius - 0.03f, layer) > 0.005f)
            {
                return false;
            }
        }
        return !m_t.Submerged({x, y, z}, layer, m_moments.GetCircle());
    }

    static long long Key(int i, int j, float y, int layer, int lamp)
    {
        return (((static_cast<long long>(i) * 4096 + j) * 2 + layer) * 2 + lamp) * 2048 +
               static_cast<long long>(std::lround((y + 100.0f) * 2.0f));
    }
    /// Heights within 0.5 m are one node.
    bool Seen(long long key) const
    {
        return m_seen.count(key) != 0 || m_seen.count(key - 1) != 0 || m_seen.count(key + 1) != 0;
    }

    void Visit(int i, int j, float y, int layer)
    {
        if (i < 0 || j < 0 || i >= m_nx || j >= m_nz || y < m_t.sea - 3.0f)
        {
            return;
        }
        const long long key = Key(i, j, y, layer, m_visitLamp);
        if (Seen(key))
        {
            return;
        }
        if (!Fits(X(i), y + 0.05f, Z(j), layer))
        {
            return;
        }
        m_seen.insert(key);
        const Node node{i, j, y, layer, m_current, m_how, m_visitLamp};
        m_open.push_back(node);
        m_all.push_back(node);
        m_open.back().parent = static_cast<int>(m_all.size()) - 1; // (in the open list: its own index)
    }

    /// True when the body stands at an edge: a near cell has no floor within a step of its own height (a gap, a drop, a
    /// wall).
    bool AtEdge(const Node& n) const
    {
        const float x = X(n.i), z = Z(n.j);
        const float off[4][2] = {{kCell, 0.0f}, {-kCell, 0.0f}, {0.0f, kCell}, {0.0f, -kCell}};
        for (const auto& o : off)
        {
            float y = 0.0f;
            if (!Floor(x + o[0], z + o[1], n.y + 0.5f, n.y - 0.6f, n.layer, y))
            {
                return true;
            }
        }
        return false;
    }

    /// Maximal body: a running jump from an edge over a gap, as far as JumpReach says for the height of the landing,
    /// with the body clear of the solid every 0.25 m along the arc.
    void LongJumps(const Node& n)
    {
        const float x = X(n.i), z = Z(n.j);
        const int span = static_cast<int>(dl::reach::kLongJumpCap / kCell);
        for (int dj = -span; dj <= span; ++dj)
        {
            for (int di = -span; di <= span; ++di)
            {
                const float dist = std::sqrt(static_cast<float>(di * di + dj * dj)) * kCell;
                if (dist <= 1.0f || dist > dl::reach::kLongJumpCap)
                {
                    continue; // up to 1 m is the walk and the jump up of Expand
                }
                const float nx = x + static_cast<float>(di) * kCell;
                const float nz = z + static_cast<float>(dj) * kCell;
                float y = 0.0f;
                if (!Floor(nx, nz, n.y + kBody.jumpHeight, n.y - 30.0f, n.layer, y) ||
                    dist > dl::reach::JumpReach(kBody, y - n.y))
                {
                    continue;
                }
                if (Seen(Key(n.i + di, n.j + dj, y, n.layer, n.lamp)))
                {
                    continue; // a place that the flood has already is not worth the arc
                }
                if (!Fits(nx, y + 0.05f, nz, n.layer))
                {
                    continue; // a landing under the water or in a wall (Visit would refuse it after the arc): the arc is not worth it either
                }
                // the arc: the straight line up to the landing and a bump of the rest of the jump over it (a high
                // estimate of the arc, which only ever lets the body through more), the body checked every 0.25 m
                // along it, the middle first
                const float rise = y - n.y;
                const float bump = std::max(0.0f, kBody.jumpHeight - std::max(0.0f, rise));
                const int samples = std::max(2, static_cast<int>(std::ceil(dist / 0.25f)));
                bool clear = true;
                for (int q = 0; q < samples && clear; ++q)
                {
                    // from the middle outwards
                    const int k = (q % 2 == 0) ? samples / 2 + q / 2 : samples / 2 - (q + 1) / 2;
                    if (k <= 0 || k >= samples)
                    {
                        continue;
                    }
                    const float t = static_cast<float>(k) / static_cast<float>(samples);
                    const float height = n.y + rise * t + bump * 4.0f * t * (1.0f - t);
                    clear = Fits(x + (nx - x) * t, height, z + (nz - z) * t, n.layer);
                }
                if (clear)
                {
                    m_how = 'j';
                    Visit(n.i + di, n.j + dj, y, n.layer);
                }
            }
        }
    }

    void Expand(const Node& n)
    {
        const float x = X(n.i), z = Z(n.j);
        const float step = m_max ? kStepMax : kStep;
        // a walk to a neighbour; a jump up onto a ledge reaches 1 m (two cells), over a gap at the height of the ledge
        for (int dj = -2; dj <= 2; ++dj)
        {
            for (int di = -2; di <= 2; ++di)
            {
                const bool near = std::abs(di) + std::abs(dj) == 1;
                if (!near && (di == 0 && dj == 0))
                {
                    continue;
                }
                const float nx = x + static_cast<float>(di) * kCell;
                const float nz = z + static_cast<float>(dj) * kCell;
                float y = 0.0f;
                if (!Floor(nx, nz, n.y + step, n.y - 30.0f, n.layer, y))
                {
                    continue;
                }
                if (!near && y < n.y + 0.3f)
                {
                    continue; // the far cells only for a jump up
                }
                const float top = std::max(n.y, y) + 0.05f;
                if (!Fits((x + nx) * 0.5f, top, (z + nz) * 0.5f, n.layer) ||
                    (!near && !Fits(x, n.y + step, z, n.layer)))
                {
                    continue;
                }
                m_how = 'w';
                Visit(n.i + di, n.j + dj, y, n.layer);
            }
        }
        // the clamber: a ledge whose top is more than a step and at most 2.0 m over the cell, at least 0.5 m deep, where the whole body fits;
        // up to 3.0 m when the top lies on a grip (the jump that catches it)
        for (int dir = 0; dir < 4; ++dir)
        {
            const float ux = static_cast<float>(dir == 0) - static_cast<float>(dir == 1);
            const float uz = static_cast<float>(dir == 2) - static_cast<float>(dir == 3);
            float y = 0.0f;
            const float nx = x + ux * kCell;
            const float nz = z + uz * kCell;
            const bool clamber = Floor(nx, nz, n.y + kClamber, n.y + kStep + 0.05f, n.layer, y) && y > n.y + 0.45f + 0.04f;
            if (!clamber && !(Floor(nx, nz, n.y + kGrip, n.y + kClamber, n.layer, y) && m_moments.GripAt(nx, y, nz, n.layer, kGripReach)))
            {
                continue;
            }
            float deep = 0.0f;
            if (!Floor(nx + ux * kCell, nz + uz * kCell, y + 0.05f, y - 0.05f, n.layer, deep) ||
                !Fits(nx, y + 0.05f, nz, n.layer) || !Fits(nx + ux * kCell, y + 0.05f, nz + uz * kCell, n.layer))
            {
                continue;
            }
            m_how = 'c';
            Visit(n.i + (dir == 0) - (dir == 1), n.j + (dir == 2) - (dir == 3), y, n.layer);
        }
        if (m_max && AtEdge(n))
        {
            m_edges.push_back(n); // the arcs are tried when the walking has found all it can (Flood): a landing that is walked to needs no arc
        }
        // the switch where it stands (and a fall in the other moment when nothing is under the feet there): with the lantern in the hand
        // anywhere, with it set down only with the feet inside its circle (Lantern::LetsSwitch)
        const int other = 1 - n.layer;
        const bool lets = n.lamp == 0 || m_spot.Contains({x, n.y + town::kFeetUp, z});
        if (lets && Fits(x, n.y + 0.05f, z, other))
        {
            float y = 0.0f;
            if (Floor(x, z, n.y + 0.3f, n.y - 30.0f, other, y))
            {
                m_how = 's';
                Visit(n.i, n.j, y, other);
            }
        }
        // the lantern within reach of its spot (Lantern::InReach): set down there in A, or taken up (in B too: within reach is inside the circle).
        // The body stays where it is, on the floor it has with the lantern in its new state; a take that leaves it no floor there is refused
        const float sx = x - m_spotFoot.x, sz = z - m_spotFoot.z;
        if (m_spot.On() && sx * sx + sz * sz <= town::kReach * town::kReach && std::fabs(n.y - m_spotFoot.y) <= 1.5f &&
            (n.lamp == 1 || n.layer == 0))
        {
            const int from = n.lamp;
            UseLamp(1 - from);
            float y = 0.0f;
            if (Floor(x, z, n.y + 0.3f, n.y - 0.3f, n.layer, y))
            {
                m_how = 'l';
                Visit(n.i, n.j, y, n.layer);
            }
            UseLamp(from);
        }
    }
};

/// What the test of one body found: its checks and what it printed. Each body runs on a thread of its own (a flood is seconds of work), so
/// the CHECK of check.h, which counts in two globals, is not used inside: `Tally` holds the counts and the lines until they are put together.
struct Tally
{
    int passed = 0;
    int failed = 0;
    std::string log;
    void Add(bool ok, int line, const char* what)
    {
        passed += ok ? 1 : 0;
        failed += ok ? 0 : 1;
        if (!ok)
        {
            log += "FAIL line " + std::to_string(line) + ": " + what + "\n";
        }
    }
};
#define TALLY(cond) tally.Add(static_cast<bool>(cond), __LINE__, #cond)

/// A thing that is known not to hold yet (CHANGELOG, KI-NN): printed when it is so, not counted as a failure; when it holds no more the line says that the KI can be closed.
void KnownIssue(bool stillSo, const char* what, Tally& tally)
{
    tally.log += std::string("  known issue ") + (stillSo ? "still so: " : "NO MORE (close it): ") + what + "\n";
}

void Report(const Solver& s, const char* stage, Tally& tally)
{
    char line[160];
    std::snprintf(line, sizeof(line), "  %-34s %7zu cells;", stage, s.Size());
    tally.log += line;
    int places = 0, reached = 0;
    std::string missing;
    for (const town::Place& p : Town().places)
    {
        ++places;
        if (s.Reached(p.at, 2.5f))
        {
            ++reached;
        }
        else
        {
            missing += " [" + p.name + "]";
        }
    }
    tally.log += " places " + std::to_string(reached) + " of " + std::to_string(places) + (missing.empty() ? "" : "; not reached:" + missing);
    tally.log += "\n";
}

/// Where the lantern is set down: the pier end of the plan, on the pier of A (its circle holds the last 4.6 m that B has lost, T3).
Vec3 LanternSpot()
{
    for (const town::Place& p : Town().places)
    {
        if (p.name.find("pier end") != std::string::npos)
        {
            return p.at;
        }
    }
    return {};
}

Vec3 PlaceOf(const char* contains)
{
    for (const town::Place& p : Town().places)
    {
        if (p.name.find(contains) != std::string::npos)
        {
            return p.at;
        }
    }
    return {};
}

/// The table of finds (data/slice.csv, tools/map/island/finds.py): each is reached, in each moment it is in, once what it needs is done (map v5: nothing of the second street
/// is a place that the plan has and the body cannot get to).
struct Find
{
    std::string id;
    int moments = 0;
    Vec3 at{};
    std::string after;
};

std::vector<Find> ReadFinds()
{
    std::vector<Find> out;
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
        if (f.size() < 8 || f[0] != "F")
        {
            continue;
        }
        Find r;
        r.id = f[1];
        r.moments = std::atoi(f[3].c_str());
        r.at = {static_cast<float>(std::atof(f[4].c_str())), static_cast<float>(std::atof(f[5].c_str())), static_cast<float>(std::atof(f[6].c_str()))};
        r.after = f[7];
        out.push_back(r);
    }
    return out;
}

/// A place of the lantern, from the L rows of data/slice.csv.
Vec3 LanternSpotOf(const char* name)
{
    std::ifstream in("data/slice.csv");
    std::string line;
    while (std::getline(in, line))
    {
        if (line.size() > 2 && line[0] == 'L' && line.find(name) != std::string::npos)
        {
            std::vector<std::string> f;
            std::stringstream ss(line);
            std::string cell;
            while (std::getline(ss, cell, ','))
            {
                f.push_back(cell);
            }
            return {static_cast<float>(std::atof(f[4].c_str())), static_cast<float>(std::atof(f[5].c_str())), static_cast<float>(std::atof(f[6].c_str()))};
        }
    }
    return {};
}

/// Every find whose `after` is among `done` is within 2.5 m of a cell that the flood reached, in each moment the find is in; the ones that are not are listed.
bool FindsReached(const Solver& s, const std::vector<Find>& finds, const std::vector<std::string>& done, Tally& tally, const char* stage)
{
    std::string missed;
    int n = 0;
    for (const Find& f : finds)
    {
        bool ready = f.after.empty();
        for (const std::string& d : done)
        {
            ready = ready || f.after == d;
        }
        if (!ready)
        {
            continue;
        }
        for (int layer = 0; layer < 2; ++layer)
        {
            if ((f.moments & (1 << layer)) != 0)
            {
                ++n;
                if (!s.Reached(f.at, 2.5f, layer))
                {
                    missed += (missed.empty() ? "" : "; ") + f.id + (layer == 0 ? " (A)" : " (B)");
                }
            }
        }
    }
    tally.log += std::string("  finds reached, ") + stage + ": " + std::to_string(n - static_cast<int>(std::count(missed.begin(), missed.end(), ';')) - (missed.empty() ? 0 : 1)) + " of " + std::to_string(n) + (missed.empty() ? "" : "; not reached: " + missed) + "\n";
    return missed.empty();
}

/// A mark is read where its handle is reached, in the moment it is read in.
bool MarkReached(const Solver& s, int thing, int layer)
{
    const town::ThingDef& d = Town().things[static_cast<std::size_t>(thing)];
    return s.Exists(thing) && s.Reached({d.handle.x, d.handle.y - 1.1f, d.handle.z}, town::kHandleReach - 0.3f, layer);
}

/// `firstStageCells` receives the cells that the body reaches with nothing done (main compares the two bodies).
void TestRoute(Body body, Tally& tally, std::size_t& firstStageCells)
{
    const bool maximal = body == Body::Maximal;
    tally.log += maximal ? "  -- maximal body\n" : "  -- intended body\n";
    const town::TownData& t = Town();
    Solver s(t, body);
    const auto id = [&](const char* name)
    {
        const int i = s.Find(name);
        TALLY(i >= 0);
        return i;
    };
    const int crate = id("crate");
    const int paper = id("crew list");
    const int gate = id("sea gate");
    const int diary = id("lock keeper's diary");
    const int copy = id("office copy");
    const int carving = id("carving");
    const int letter = id("mira letter");
    const int words = id("olive words");
    const int log = id("alba's log");
    if (crate < 0 || paper < 0 || gate < 0 || diary < 0 || copy < 0 || carving < 0 || letter < 0 || words < 0 || log < 0)
    {
        return;
    }
    const Vec3 plateau = PlaceOf("head of the sea stair");
    const Vec3 mule = PlaceOf("the mule road");
    const Vec3 shed = PlaceOf("tops of the boat sheds");
    const Vec3 office = PlaceOf("harbour office");
    const Vec3 slip = PlaceOf("slipway");
    const Vec3 lane = PlaceOf("warehouse lane");
    const Vec3 berth = PlaceOf("Alba's berth"); // the middle of her deck, 1.9 m beyond the coping: the quay itself is not her berth
    const Vec3 pierEnd = LanternSpot();

    const std::vector<Find> finds = ReadFinds();
    TALLY(finds.size() >= 40);

    // stage 0: nothing done
    s.Flood(t.spawn, t.startLayer);
    Report(s, "nothing done", tally);
    firstStageCells = s.Size();
    TALLY(FindsReached(s, finds, {}, tally, "nothing done"));
    TALLY(s.Reached(office, 1.5f, 0) && s.Reached(slip, 1.5f, 0) && s.Reached(lane, 1.5f));
    TALLY(s.Reached(plateau, 1.5f) && s.Reached(mule, 1.5f)); // the sea stair and the mule road lead up to the plateau in both moments
    TALLY(s.Reached(plateau, 1.5f, 0) && s.Reached(plateau, 1.5f, 1));
    TALLY(s.Reached(shed, 1.5f, 0));                           // the sheds by their ballast stones: a clamber of 1.6 m, then 1.4 m more
    TALLY(s.HandleReached(gate));                              // the lock keeper at his winch, in A: the first lesson of the switch (T1)
    TALLY(s.HandleReached(paper));                             // the crew list on the desk, in A
    TALLY(s.HandleReached(crate));                             // the ballast crate at the head of the slip, in A
    TALLY(!MarkReached(s, diary, 1));                          // his box on his table, under the tide line: nothing of it in B (P3)
    TALLY(!MarkReached(s, letter, 0) && !MarkReached(s, letter, 1)); // the net loft: the rack of nets in A, the gap of the fallen roof in B
    TALLY(!MarkReached(s, words, 1));                                // the crown of her olive: no tree yet
    TALLY(!MarkReached(s, copy, 1));                           // the upper room: a wall of 2.8 m, and no stone yet
    TALLY(!s.Reached(pierEnd, 1.5f, 1) && !MarkReached(s, carving, 1)); // the pier end in B: the last 4.6 m are gone
    TALLY(!s.Reached(berth, 1.2f, 1) && !MarkReached(s, log, 1));       // the Alba is not there before Q1

    // stage 1: the crate pushed (T2)
    s.Do(crate);
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the crate pushed", tally);
    TALLY(MarkReached(s, copy, 1));                            // the upper room, by the stone and the clamber
    TALLY(FindsReached(s, finds, {"crate"}, tally, "the crate pushed"));
    TALLY(!s.Reached(pierEnd, 1.5f, 1) && !s.Reached(berth, 1.2f, 1));

    // stage 2: the crew list taken and given (Q1)
    s.Do(paper);
    s.Do(gate);
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the gate opened", tally);
    TALLY(s.Reached(berth, 1.2f, 1) && MarkReached(s, log, 1)); // the Alba's deck, in B, and her log
    TALLY(FindsReached(s, finds, {"crate", "gate"}, tally, "the gate opened"));
    TALLY(!s.Reached(pierEnd, 1.5f, 1));

    // stage 3: the lantern set down at the pier end in A (T3)
    s.SetLantern(pierEnd);
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the lantern set down", tally);
    TALLY(s.Reached(pierEnd, 1.5f, 1) && MarkReached(s, carving, 1)); // the last bollard, in B, in the circle

    // stage 4 (Q2, docs/DESIGN.md 8.3): the stall stair is open in A under its portal and filled in B; a crate of apples under the lintel changes nothing; the block of the mason does
    const int apples = id("apple crate");
    const int block = id("lintel block");
    if (apples < 0 || block < 0)
    {
        return;
    }
    // the stall stair (tools/map/island/spec.py STALLSTAIR, STALL): the portal is 5.7 m up it on its landing (3.3 to 6.5 m, 10.17 m high), and the fill of B closes 5.1 to 6.3 m
    // (a body is 0.7 m wide: the points are looked at within 0.4 m, so that the open stair on each side of the fill is not taken for the fill)
    const auto onStair = [](float metres) -> Vec3
    {
        const float f = metres / 13.385f;                                                      // a straight line in plan, 13.385 m long
        const float climb = std::fmin(metres, 3.3f) + std::fmax(metres - 6.5f, 0.0f);          // the landing is level: the stair rises 5.9 m over the rest (10.185 m)
        return {27.4f + 2.6f * f, 8.3f + 5.9f * climb / 10.185f + 0.05f, -8.93f + 13.13f * f};
    };
    const Vec3 below = onStair(1.0f);      // the foot of the stair, before the portal
    const Vec3 inPortal = onStair(5.75f);  // the middle of the portal
    const Vec3 beyond = onStair(7.4f);     // the stair behind it, which the hall lane reaches from above
    s.SetLantern(pierEnd);
    s.Flood(t.spawn, t.startLayer);
    TALLY(s.Reached(below, 0.4f, 0) && s.Reached(below, 0.4f, 1));         // the foot of the stair is open in both moments
    TALLY(s.Reached(inPortal, 0.4f, 0));                                    // the portal: open in A ...
    KnownIssue(s.Reached(inPortal, 0.4f, 1), "KI-49: in A at the portal, Tab puts the body inside the fill of B (it is no wall to a ball whose middle is deep in it)", tally); // ... and filled to its vault in B
    TALLY(s.Reached(beyond, 0.4f, 0) && s.Reached(beyond, 0.4f, 1));       // the stair behind the fill is open from above in both moments
    s.Do(apples);
    s.Flood(t.spawn, t.startLayer);
    TALLY(s.Reached(inPortal, 0.4f, 0));                                    // the first plan: the crate is rotted slats in B and the lintel has fallen all the same (B: KI-49 above)
    s.Do(block);
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the lintel propped", tally);
    TALLY(s.Reached(inPortal, 0.4f, 0) && s.Reached(inPortal, 0.4f, 1));   // the block stands under the lintel: the stair is open in B
    TALLY(FindsReached(s, finds, {"crate", "gate", "lintel"}, tally, "the lintel propped"));

    // stage 5 (Q3, docs/DESIGN.md 8.4): the rope of the bell is on the cleat of the porch roof, reached in A by the fair's steps and in no way in B; the gold wheel is in the tower;
    // the rope given to the wheel is in both moments, and what the church kept in B is lit
    const int rope = id("bell rope");
    const int wheel = id("bell wheel");
    if (rope < 0 || wheel < 0)
    {
        return;
    }
    TALLY(s.HandleReached(rope) && s.HandleReached(wheel)); // the cleat on the porch roof (in A: the steps are timber, a ledge each) and the wheel inside the tower door
    const Vec3 belfry{-37.9f, 37.65f, 9.4f};                // the belfry floor of the tower (tools/map/island/spec.py TOWER): the best view of the game, in both moments
    TALLY(s.Reached(belfry, 1.2f, 0) && s.Reached(belfry, 1.2f, 1));
    const Vec3 crypt{-44.0f, 15.05f, 8.7f};  // the crypt (tools/map/island/parts/underground.py): the cliff stair, the cave, the stair through the rock, the names of that night
    const Vec3 mouth{-64.0f, 1.95f, -9.7f};  // the landing before the mouth of the cave, where the high tide of A stands 1.4 m deep
    TALLY(s.Reached(mouth, 0.5f, 1) && !s.Reached(mouth, 0.5f, 0));  // the way in is B's: the mouth is under the water in A
    TALLY(s.Reached(crypt, 0.5f, 1));                                 // and the crypt is reached in B (inside the rock the body may switch to A: the tunnel is in both moments)
    s.Do(rope);
    s.Do(wheel);
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the bell roped", tally);
    TALLY(s.Reached(belfry, 1.2f, 0) && s.Reached(belfry, 1.2f, 1));
    TALLY(FindsReached(s, finds, {"crate", "gate", "lintel", "bell wheel"}, tally, "the bell roped"));

    // stage 6 (Q4, docs/DESIGN.md 8.5, 5.2): the lighthouse is walked to its lamp room and gallery in both moments (nothing of it needs an act); the cellar under the bell stair is behind the
    // crates in A and a pit under a floor of A in B: the lantern set down on the landing holds that floor in B, and the body gets in
    const Vec3 lampRoom{-1.32f, 58.4f, 14.0f}; // the lamp room, at the door to the gallery (tools/map/island/spec.py LIGHT)
    TALLY(s.Reached(lampRoom, 1.2f, 0) && s.Reached(lampRoom, 1.2f, 1));
    const Vec3 spot = LanternSpotOf("lantern at the cellar");        // on the floor of the cellar, a step from the crates at its back
    const Vec3 landing{spot.x, spot.y, spot.z - 3.3f};              // the landing at the foot of the bell stair, outside the door
    TALLY(s.Reached(landing, 1.2f, 0) && s.Reached(landing, 1.2f, 1));
    TALLY(s.Reached(spot, 1.0f, 0, 0.3f) && !s.Reached(spot, 1.0f, 1, 0.3f));  // the cellar floor: in A (the crates are at its back); in B there is none, and the body that goes in falls
    s.SetLantern(spot);
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the lantern in the cellar", tally);
    TALLY(s.Reached(spot, 1.0f, 1, 0.3f));                          // the floor of A, held by the circle: in B the body walks in as far as the crates
    TALLY(FindsReached(s, finds, {"crate", "gate", "lintel", "bell wheel", "lantern at the cellar"}, tally, "the lantern in the cellar"));
    s.SetLantern(pierEnd);
    s.Flood(t.spawn, t.startLayer);
    TALLY(!s.Reached(spot, 1.0f, 1, 0.3f));                          // without it the floor is not there in B

    // stage P1 (docs/DESIGN.md 8.1, 3.10): a plank across the roofs of the first two sheds. The raw one is gone in B; the tarred one spans the gap to the net loft
    TALLY(t.slots.size() == 7 && t.bigs.size() == 4);
    if (t.slots.size() != 7 || t.bigs.size() != 4)
    {
        return;
    }
    const town::SlotDef& across = t.slots[2];
    TALLY(s.Move(0, 2));
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the raw plank across", tally);
    TALLY(!MarkReached(s, letter, 1));                               // rotted in B: two stubs and the gap
    TALLY(s.Reached(across.at, 1.0f, 0, 0.3f) && !MarkReached(s, letter, 0)); // in A it lies on the whole roof of the second shed, and the rack still stands
    TALLY(s.Move(0, 0) && s.Move(1, 2));
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the tarred plank across", tally);
    TALLY(MarkReached(s, letter, 1));                                // in B over the plank (and from there in A too, by a switch in the loft)
    TALLY(FindsReached(s, finds, {"crate", "gate", "lintel", "bell wheel", "lantern at the cellar", "plank"}, tally, "the tarred plank across"));

    // stage P2 (docs/DESIGN.md 8.1): the woman's pot on the sunny step by her door is an old olive in B, its crown a step and a ledge over the quay
    TALLY(!MarkReached(s, words, 1));                                // on the step in the shade it came to nothing
    TALLY(s.Move(2, 4));
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the pot in the sun", tally);
    TALLY(MarkReached(s, words, 1));
    TALLY(FindsReached(s, finds, {"crate", "gate", "lintel", "bell wheel", "lantern at the cellar", "plank", "olive"}, tally, "the pot in the sun"));

    // stage P3 (docs/DESIGN.md 8.1): his box of papers, from his table (under the tide line) to the high shelf (over it): in B his diary is in it
    TALLY(!MarkReached(s, diary, 1));                                // on the table the sea took it
    TALLY(s.Move(3, 6));                                             // put from the floor of the hut: the shelf is 1.4 m over it
    s.Flood(t.spawn, t.startLayer);
    Report(s, "the box on the high shelf", tally);
    TALLY(MarkReached(s, diary, 1));
    TALLY(FindsReached(s, finds, {"crate", "gate", "lintel", "bell wheel", "lantern at the cellar", "plank", "olive"}, tally, "the box on the high shelf"));
}

} // namespace

int main(int argc, char** argv)
{
    Body body = Body::Intended;
    if (argc >= 2 && std::string(argv[1]) == "max") // test_route max ...: the same commands with the maximal body
    {
        body = Body::Maximal;
        --argc;
        ++argv;
    }
    const auto apply = [&](Solver& s, int from, char** words)
    {
        for (int k = from; k < argc; ++k)
        {
            if (words[k][0] == 'L' && words[k][1] == 'C')
            {
                s.SetLantern(LanternSpotOf("lantern at the cellar")); // test_route x y z LC: the lantern set down at the cellar of the bell stair
            }
            else if (words[k][0] == 'L')
            {
                s.SetLantern(LanternSpot());
            }
            else
            {
                s.Do(s.Find(words[k]));
            }
        }
    };
    if (argc >= 4 && std::string(argv[1]) == "along")
    {
        // test_route along FILE RADIUS [thing ...] [L | LC]: one flood, then each point of FILE (x y z per row, the game's axes): reached in A and in B within RADIUS
        Solver s(Town(), body);
        const float radius = static_cast<float>(std::atof(argv[3]));
        for (int k = 4; k < argc; ++k)
        {
            const std::string w = argv[k];
            if (w == "LC")
            {
                s.SetLantern(LanternSpotOf("lantern at the cellar"));
            }
            else if (w == "L")
            {
                s.SetLantern(LanternSpot());
            }
            else
            {
                s.Do(s.Find(w.c_str()));
            }
        }
        s.Flood(Town().spawn, Town().startLayer);
        std::ifstream in(argv[2]);
        float x, y, z;
        while (in >> x >> y >> z)
        {
            std::printf("  %7.2f %6.2f %7.2f: A %d  B %d\n", static_cast<double>(x), static_cast<double>(y), static_cast<double>(z), s.Reached({x, y, z}, radius, 0) ? 1 : 0,
                        s.Reached({x, y, z}, radius, 1) ? 1 : 0);
        }
        return 0;
    }
    if (argc >= 6 && std::string(argv[1]) == "at")
    {
        // test_route at x y z radius [thing ...] [L | LC]: one flood with those things done, then whether the point is reached in A and in B (and at a tight radius)
        Solver s(Town(), body);
        const Vec3 p{static_cast<float>(std::atof(argv[2])), static_cast<float>(std::atof(argv[3])), static_cast<float>(std::atof(argv[4]))};
        const float radius = static_cast<float>(std::atof(argv[5]));
        for (int k = 6; k < argc; ++k)
        {
            const std::string w = argv[k];
            if (w == "LC")
            {
                s.SetLantern(LanternSpotOf("lantern at the cellar"));
            }
            else if (w == "L")
            {
                s.SetLantern(LanternSpot());
            }
            else
            {
                s.Do(s.Find(w.c_str()));
            }
        }
        s.Flood(Town().spawn, Town().startLayer);
        for (const float r : {radius, 0.55f, 0.3f})
        {
            std::printf("  radius %.2f: A %d  B %d\n", static_cast<double>(r), s.Reached(p, r, 0) ? 1 : 0, s.Reached(p, r, 1) ? 1 : 0);
        }
        s.Near(p, radius, 2.0f, 1);
        return 0;
    }
    if (argc >= 2 && std::string(argv[1]) == "finds")
    {
        // test_route finds [thing ...] [+done ...] [L | LC]: one flood with those things done (+name: that name counts as done for the finds that wait for it) and the finds
        // that it does not reach; the cellar of the bell stair is reported too (for the check of a stage without the whole test: it takes minutes)
        Solver s(Town(), body);
        std::vector<std::string> done;
        for (int k = 2; k < argc; ++k)
        {
            const std::string w = argv[k];
            if (w == "LC")
            {
                s.SetLantern(LanternSpotOf("lantern at the cellar"));
            }
            else if (w == "L")
            {
                s.SetLantern(LanternSpot());
            }
            else if (w[0] == '+')
            {
                done.push_back(w.substr(1));
            }
            else
            {
                s.Do(s.Find(w.c_str()));
            }
        }
        s.Flood(Town().spawn, Town().startLayer);
        Tally t;
        FindsReached(s, ReadFinds(), done, t, "this flood");
        std::printf("%s", t.log.c_str());
        const Vec3 spot = LanternSpotOf("lantern at the cellar");
        const Vec3 landing{spot.x, spot.y, spot.z - 3.3f};
        std::printf("  the cellar floor: in A %d, in B %d; the landing: in A %d, in B %d\n", s.Reached(spot, 1.0f, 0, 0.3f) ? 1 : 0, s.Reached(spot, 1.0f, 1, 0.3f) ? 1 : 0,
                    s.Reached(landing, 1.2f, 0) ? 1 : 0, s.Reached(landing, 1.2f, 1) ? 1 : 0);
        return 0;
    }
    if (argc >= 5 && std::string(argv[1]) == "probe")
    {
        Solver s(Town(), body);
        apply(s, 5, argv);
        s.Probe(static_cast<float>(std::atof(argv[2])), static_cast<float>(std::atof(argv[3])), static_cast<float>(std::atof(argv[4])));
        return 0;
    }
    if (argc >= 5 && std::string(argv[1]) == "every")
    {
        g_every = 1; // test_route every x y z ...: the way cell by cell
        --argc;
        ++argv;
    }
    if (argc >= 4)
    {
        // a way: test_route [every] x y z [names of the things done, in order] [L: the lantern at its spot]
        Solver s(Town(), body);
        apply(s, 4, argv);
        s.Flood(Town().spawn, Town().startLayer);
        Tally found;
        Report(s, "way", found);
        std::printf("%s", found.log.c_str());
        for (std::size_t k = 0; k < Town().things.size(); ++k)
        {
            std::printf("  handle %s: %d\n", Town().things[k].name.c_str(), s.HandleReached(static_cast<int>(k)) ? 1 : 0);
        }
        s.Way({static_cast<float>(std::atof(argv[1])), static_cast<float>(std::atof(argv[2])), static_cast<float>(std::atof(argv[3]))});
        return 0;
    }
    CHECK(kStep + 0.15f <= kBody.jumpHeight + 1.0e-4f); // the solver never jumps what the real body cannot
    CHECK(kClamber <= kBody.clamberHeight + 1.0e-4f);   // nor clambers what the real body cannot
    CHECK(kGrip <= kBody.gripHeight + 1.0e-4f);         // nor catches a grip higher than it can
    Town(); // loaded here, once: the threads below only read it
    Tally intended;
    Tally maximal;
    std::size_t intendedCells = 0;
    std::size_t maximalCells = 0;
    std::thread other([&] { TestRoute(Body::Maximal, maximal, maximalCells); });
    TestRoute(Body::Intended, intended, intendedCells);
    other.join();
    CHECK(maximalCells >= intendedCells && intendedCells > 0); // the maximal body has all that the intended one has
    for (const Tally* each : {&intended, &maximal})
    {
        std::printf("%s", each->log.c_str());
        g_passed += each->passed;
        g_failed += each->failed;
    }
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
