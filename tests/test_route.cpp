// test_route.cpp - the harbour of slice a played through by a solver (docs/DESIGN.md 3.4, 7.4, 8.1, 8.2 and 11): what is open from the start,
// what each act opens, and what no body can get past. Reads data/town.dlt (python tools/dlmap.py build).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_route.cpp -o test_route
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only route
// The solver: a flood over cells of 0.5 m of both moments. From a cell the body walks to a neighbour (a step up of at most 0.45 m, or a jump up
// of at most 1.35 m onto a ledge up to 1 m away, any drop that lands, no slope over 53 degrees; it fits there and halfway); it clambers onto a
// ledge whose top is up to 2.0 m over the cell it stands on and at least 0.5 m deep, where the whole body fits (the clamber of Player.h: a jump
// adds nothing to it); it switches where it stands when it fits in the other moment (and falls there when there is no floor); it switches in the
// air: a jump of at most 1.35 m up with the moment changed at its top, onto a floor of the other moment within 1 m that the moment it jumped in
// does not have. The lantern is a circle set down on the pier in A. The water of a moment is not walked. A handle is reached in A within its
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
// Returns 1 when a check fails.

#include "check.h"
#include "reach.h"
#include "scene/Lantern.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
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
constexpr float kStep = 1.35f;
constexpr float kAirUp = 1.35f;
// Maximal: the whole jump and more (Player::Settings::jumpHeight is 1.5 m; there is no climb). The solver's numbers are
// above the controller's on purpose: a way round that the solver does not find is not there for the real body either
constexpr float kStepMax = 1.75f;
constexpr float kAirUpMax = 1.8f;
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
        m_things.Init(t);
        m_things.ApplyTo(m_moments);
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
        m_x0 -= 20.0f;
        m_z0 -= 20.0f;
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
        m_things.Use(feet, none, 1, m_radius, 0, m_moments, m_traces);
        RebuildPlates();
    }
    void SetLantern(const Vec3& foot)
    {
        m_moments.SetCircle({{foot.x, foot.y + town::kLanternUp, foot.z}, town::kRadius});
    }
    void NoLantern()
    {
        m_moments.SetCircle({});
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
        m_current = -1;
        m_how = 'w';
        float y = 0.0f;
        if (Floor(from.x, from.z, from.y + 0.5f, from.y - 3.0f, layer, y))
        {
            Visit(Ix(from.x), Iz(from.z), y, layer);
        }
        for (std::size_t head = 0; head < m_open.size(); ++head) // breadth first: the ways found are short
        {
            const Node n = m_open[head];
            m_current = n.parent;
            Expand(n);
            if (g_verbose && m_all.size() % 20000 == 0)
            {
                std::printf("    ... %zu\n", m_all.size());
                std::fflush(stdout);
            }
        }
    }

    /// True when the flood came within `r` metres (on the ground plane) and 2 m (up and down) of `p`, in `layer` (-1:
    /// any).
    bool Reached(const Vec3& p, float r = 1.0f, int layer = -1) const
    {
        for (const Node& n : m_all)
        {
            const float dx = X(n.i) - p.x;
            const float dz = Z(n.j) - p.z;
            if (dx * dx + dz * dz <= r * r && std::fabs(n.y - p.y) < 2.0f && (layer < 0 || n.layer == layer))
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
        char how = 'w'; ///< w walk, s switch, a switch in the air, j running jump (Maximal only)
    };
    int m_current = -1;
    char m_how = 'w';

    const town::TownData& m_t;
    town::TriMesh m_a;
    town::TriMesh m_b;
    town::Moments m_moments;
    town::Things m_things;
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
    bool Floor(float x, float z, float y1, float y0, int layer, float& y) const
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

    bool Fits(float x, float y, float z, int layer) const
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

    static long long Key(int i, int j, float y, int layer)
    {
        return ((static_cast<long long>(i) * 4096 + j) * 2 + layer) * 2048 +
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
        const long long key = Key(i, j, y, layer);
        if (Seen(key))
        {
            return;
        }
        if (!Fits(X(i), y + 0.05f, Z(j), layer))
        {
            return;
        }
        m_seen.insert(key);
        const Node node{i, j, y, layer, m_current, m_how};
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
                if (Seen(Key(n.i + di, n.j + dj, y, n.layer)))
                {
                    continue; // a place that the flood has already is not worth the arc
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
        const float airUp = m_max ? kAirUpMax : kAirUp;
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
        // the clamber: a ledge whose top is more than a step and at most 2.0 m over the cell, at least 0.5 m deep, where the whole body fits
        for (int dir = 0; dir < 4; ++dir)
        {
            const float ux = static_cast<float>(dir == 0) - static_cast<float>(dir == 1);
            const float uz = static_cast<float>(dir == 2) - static_cast<float>(dir == 3);
            float y = 0.0f;
            const float nx = x + ux * kCell;
            const float nz = z + uz * kCell;
            if (!Floor(nx, nz, n.y + kClamber, n.y + kStep + 0.05f, n.layer, y) || y <= n.y + 0.45f + 0.04f)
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
            LongJumps(n);
        }
        // the switch where it stands (and a fall in the other moment when nothing is under the feet there)
        const int other = 1 - n.layer;
        if (Fits(x, n.y + 0.05f, z, other))
        {
            float y = 0.0f;
            if (Floor(x, z, n.y + 0.3f, n.y - 30.0f, other, y))
            {
                m_how = 's';
                Visit(n.i, n.j, y, other);
            }
        }
        // the switch in the air: up to airUp over the floor, the moment changed at the top, onto a floor within 1 m
        if (Fits(x, n.y + airUp, z, n.layer) && Fits(x, n.y + airUp, z, other))
        {
            for (int dj2 = -2; dj2 <= 2; ++dj2)
            {
                for (int di2 = -2; di2 <= 2; ++di2)
                {
                    const float nx = x + static_cast<float>(di2) * kCell;
                    const float nz = z + static_cast<float>(dj2) * kCell;
                    float y = 0.0f;
                    if (!Floor(nx, nz, n.y + airUp, n.y - 0.5f, other, y))
                    {
                        continue;
                    }
                    // only where the moment jumped in has no floor like it (else walking and a switch get there)
                    float own = 0.0f;
                    if (Floor(nx, nz, y + 0.3f, y - 0.3f, n.layer, own))
                    {
                        continue;
                    }
                    if (Fits((x + nx) * 0.5f, n.y + airUp, (z + nz) * 0.5f, other))
                    {
                        m_how = 'a';
                        Visit(n.i + di2, n.j + dj2, y, other);
                    }
                }
            }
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

void Report(const Solver& s, const char* stage, Tally& tally)
{
    char line[160];
    std::snprintf(line, sizeof(line), "  %-34s %7zu cells;", stage, s.Size());
    tally.log += line;
    for (const town::Place& p : Town().places)
    {
        if (s.Reached(p.at, 2.5f))
        {
            tally.log += " [" + p.name + "]";
        }
    }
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
        if (f.size() < 8)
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
    return s.Reached({d.handle.x, d.handle.y - 1.1f, d.handle.z}, town::kHandleReach - 0.3f, layer);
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
    const int hook = id("net hook");
    const int log = id("alba's log");
    if (crate < 0 || paper < 0 || gate < 0 || diary < 0 || copy < 0 || carving < 0 || hook < 0 || log < 0)
    {
        return;
    }
    const Vec3 plateau = PlaceOf("head of the sea stair");
    const Vec3 mule = PlaceOf("the mule road");
    const Vec3 shed = PlaceOf("tops of the boat sheds");
    const Vec3 office = PlaceOf("harbour office");
    const Vec3 slip = PlaceOf("slipway");
    const Vec3 lane = PlaceOf("warehouse lane");
    const Vec3 berth = PlaceOf("Alba's berth"); // the middle of her deck, 1.9 m from the quay: the quay itself is not her berth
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
    TALLY(MarkReached(s, diary, 1) && MarkReached(s, hook, 0)); // the diary in B and the net hook in A: clues that need nothing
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
            if (words[k][0] == 'L')
            {
                s.SetLantern(LanternSpot());
            }
            else
            {
                s.Do(s.Find(words[k]));
            }
        }
    };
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
