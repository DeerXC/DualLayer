// test_route.cpp - the island played through by a solver (docs/DESIGN.md 3.4, 7.4, 7.10, 8.10, 8.11 and 11): what is open from the
// start, what each act opens, and what no body can get past. Reads data/town.dlt and data/slice.csv (python tools/dlmap.py build).
// The solver: a flood over cells of 0.5 m of one prop state. From a cell the body walks to one of its eight neighbours (a step up of at most
// 0.45 m, any drop that lands, no slope over 53 degrees; it fits there and
// halfway). On a tiled roof it does not stand (docs/DESIGN.md 7.4): it goes across or down from there, and such a cell counts as no place
// reached. There is no jump: a find counts only when a way leads back from it to the start (Returns). The water is not walked. A handle is reached in the evening within its reach.
// The grid is split by state (7.10): the evening and the storm night are flooded each on its own. Noon is the evening's copy today (every
// polygon, way and box of a thing is in noon exactly when it is in the evening, but for the aerial's, bent in one and straight in the
// other, and the day ferry's, which nobody reaches: NoonOutOfReach), so the evening's flood is noon's; the festival night is
// not played. The night is one state: the solver walks the solid and not the ways (the stall stair's way is closed in the night, 7.3), so
// the stair is shut by the fill under its portal, a box of the lintel's thing, which the act takes away. The solver does not move between states (a photo
// is entered only at its spot, 3.1): the evening is flooded from the start on the quay and the night from the lighthouse gallery.
// The links of data/links.tsv (scene/Links.h), E at one end and she is at the other, are moves of the flood too, each in the directions that
// its row gives; they are taken once walking finds nothing new, so a way that can be walked is printed walked. A link is an `e` in a way.
// Ways: test_route [every] x y z [names of the things done] prints the way found to (x, y, z) in the evening;
// test_route night fx fy fz x y z prints the way of the night from (fx, fy, fz), cell by cell (`walk` of a
// --play script takes it);
// test_route probe x y z ... prints the floor and the fit there in the evening and in the night.
// Before the stages: without the links the night does not leave the gallery.
// The stages, each proved with the intended body and with the maximal body (which only ever has more: a step up of 0.6 m, and a run off an
// edge by the rule of reach.h; TestRunOffReach in test_player.cpp holds the rule to the real controller):
//   0. the evening, nothing done: from the start the quay, the sea stair and the plateau, the mule road, the boat sheds by their ballast
//      stones, the west quay by the sea gate, the office, the stall stair, the belfry, the lamp room, the handles of the stair's act and every
//      find of the evening are reached; the radio room of the office is not (its stair is locked by day)
//   1. the night, nothing done, from the gallery: the plateau, the belfry, the finds of no thread, the spots of the photos and the radio room (its log paper) are reached
//   2. the family thread (8.11): from the gallery to its clues of the night, with no act of another thread done
//   3. the stair thread (8.10): from the gallery to its clues of the night; the stall stair is down under its portal; a crate of apples
//      under the lintel changes nothing, the mason's block stands it up
//   4. the ways of the played runs (tests/ways.tsv), jogged by the player's own body
//   5. out of every photo of the noon with Sora in it, entered as the first one: the body jogs from the spot to every other spot of the noon that
//      is reached on foot while Sora walks her way, stands and stops her as in the game (scene/Walk.h, Sight.h); she is never held for good
// Returns 1 when a check fails.

#include "check.h"
#include "shipped_town.h"
#include "app/PlayedRun.h"
#include "reach.h"
#include "scene/HomeDoors.h"
#include "scene/InSight.h"
#include "scene/Links.h"
#include "scene/Moments.h"
#include "scene/PhotoSpots.h"
#include "scene/Player.h"
#include "scene/TalkPlay.h"
#include "scene/Things.h"
#include "scene/Sight.h"
#include "scene/Ties.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"
#include "scene/Walk.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <unordered_map>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <functional>
#include <initializer_list>
#include <sstream>
#include <string>
#include <thread>
#include <unordered_set>
#include <vector>

namespace
{

using dl::Vec3;
namespace town = dl::town;

/// The ways of data/links.tsv; none, with a word, when it does not load.
const std::vector<dl::link::Way>& LinkWays()
{
    static dl::link::Links links;
    static bool loaded = false;
    if (!loaded)
    {
        loaded = true;
        std::string error;
        if (!links.Load("data/links.tsv", error))
        {
            std::printf("  cannot load data/links.tsv: %s\n", error.c_str());
        }
    }
    return links.Ways();
}

constexpr float kCell = 0.5f;
int g_every = 0;               ///< every how many cells Way prints one (1 with the argument "every"; else 8)
// what the body walks up (Player::Settings::stepHeight). main() fails when the controller's is less than this.
constexpr float kStep = 0.45f;
// Maximal: a little more than the step of the controller, on purpose: a way round that the solver does not find is not there for the real body either
constexpr float kStepMax = 0.6f;
// the body of the game: how far it runs off an edge comes from these (reach.h)
const dl::Player::Settings kBody{};
// the prop states the solver floods (scene/SceneData.h)
constexpr int kEvening = dl::scene::kStateEvening;
constexpr int kNight = dl::scene::kStateStorm;

enum class Body
{
    Intended,
    Maximal
};

/// A stair that the real body walks for the solver: where it stands before the first tread and past the last one.
struct SteepStair
{
    Vec3 low, high;
};

/// The rows S of data/slice.csv (tools/map/town/slice_csv.py steep_stairs).
std::vector<SteepStair> SteepStairs()
{
    std::vector<SteepStair> out;
    std::ifstream in("data/slice.csv");
    std::string line;
    while (std::getline(in, line))
    {
        const std::size_t name = line.find(',') + 1;
        if (line.rfind("S,", 0) != 0 || line.find(',', name) == std::string::npos)
        {
            continue;
        }
        std::string six = line.substr(line.find(',', name) + 1);
        std::replace(six.begin(), six.end(), ',', ' ');
        std::istringstream numbers(six);
        SteepStair s;
        if (numbers >> s.low.x >> s.low.y >> s.low.z >> s.high.x >> s.high.y >> s.high.z)
        {
            out.push_back(s);
        }
    }
    return out;
}

/// A place where E does something, as a player walks up to it.
struct Goal
{
    std::string name;
    Vec3 at{};         ///< what she walks at
    Vec3 seen{};       ///< and what she has to see of it
    float low = 0.0f;  ///< UNITS: metres: her feet are from here
    float high = 0.0f; ///< to here
    std::function<float(const Vec3& feet)> beyond; ///< UNITS: metres from her feet to where E is offered; 0 or less: it is
    std::function<bool(float yaw)> side = [](float) { return true; }; ///< from where it is walked up to, by the way she looks as she comes
};

class Solver
{
  public:
    explicit Solver(const town::TownData& t, Body body = Body::Intended)
        : m_t(t), m_island(t.BuildMesh(town::TownData::kBase)),
          m_props(t.BuildProps()), m_moments(&m_island, m_props), m_max(body == Body::Maximal)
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
        // the lattice is anchored to the half-metre lines of the island, not to the least coordinate of the data: the narrow ways (the stairs of the towers are 1.0 m wide, the body is 0.7 m)
        // are passed or not by where the cells fall, and the lattice moved by a hand's breadth whenever a road did (the tower stair was reached, then not, with no change to it)
        m_x0 = std::floor((m_x0 - 20.0f) / kCell) * kCell;
        m_z0 = std::floor((m_z0 - 20.0f) / kCell) * kCell;
        m_nx = static_cast<int>((x1 + 20.0f - m_x0) / kCell) + 1;
        m_nz = static_cast<int>((z1 + 20.0f - m_z0) / kCell) + 1;
    }
    Solver(const Solver&) = delete;
    Solver& operator=(const Solver&) = delete;

    /// Does the act of the thing at `thing`, a position that Find gave (not its -1).
    void Do(int thing)
    {
        const town::ThingDef& d = m_t.things[static_cast<std::size_t>(thing)];
        const Vec3 feet{d.handle.x, d.handle.y - 1.1f, d.handle.z};
        const Vec3 none[1] = {{0.0f, -100.0f, 0.0f}};
        if (d.verb == town::Verb::Push) // pushed to its goal by hand (scene/Shove.h; test_things pushes each one there frame by frame)
        {
            m_things.PutAtGoal(static_cast<std::size_t>(thing), m_moments);
        }
        else
        {
            m_things.Use(feet, none, 1, m_radius, kEvening, m_moments); // an act of the evening (8.10: at noon or in the evening)
        }
        RebuildPlates();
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

    /// Floods from `from` in the prop state `state` (kEvening, kNight).
    void Flood(const Vec3& from, int state)
    {
        m_seen.clear();
        m_from.clear();
        m_open.clear();
        m_all.clear();
        m_edges.clear();
        m_current = -1;
        m_how = 'w';
        m_state = state;
        m_taken.assign(LinkWays().size(), 0);
        float y = 0.0f;
        if (Floor(from.x, from.z, from.y + 0.5f, from.y - 3.0f, state, y))
        {
            Visit(Ix(from.x), Iz(from.z), y);
        }
        std::size_t head = 0;
        while (true)
        {
            for (; head < m_open.size(); ++head) // breadth first: the ways found are short
            {
                const Node n = m_open[head];
                m_current = n.parent;
                Expand(n);
            }
            if (m_edges.empty() && !WalkStairs() && !TakeLinks())
            {
                break;
            }
            // walking is done: now the runs off the edges, to places that walking did not reach (the arc is the costly part: it is tried only for those)
            std::vector<Node> edges;
            edges.swap(m_edges);
            for (const Node& n : edges)
            {
                m_current = n.parent;
                RunsOff(n);
            }
        }
        FindReturns();
    }
    /// A stair of the table (SteepStairs) is too steep for the lattice, whose body fits on 32 degrees (the harbour office's rises 40): where the flood has come to one
    /// end of it, the real controller (scene/Player.h) walks it in the state of the flood, and where it arrives the flood goes on. True when it does for one of them; false
    /// too when the body does not fit in the cell at the end, or Flood, which asks until nothing is new, would never end.
    bool WalkStairs()
    {
        bool any = false;
        for (const SteepStair& stair : m_stairs)
        {
            any = WalkStair(stair) || any;
        }
        return any;
    }
    bool WalkStair(const SteepStair& stair)
    {
        const bool up = Reached(stair.low, 0.6f);
        const Vec3 foot = up ? stair.low : stair.high, head = up ? stair.high : stair.low; // from the end the flood came to, to the other
        if (up == Reached(stair.high, 0.6f))
        {
            return false;
        }
        dl::Player body;
        body.SetTown(&m_moments);
        body.SetSpawn({foot.x, foot.y + 0.1f, foot.z});
        body.Respawn();
        const auto left = [&] { return std::hypot(head.x - body.Feet().x, head.z - body.Feet().z); }; // the way still to go, on the ground plane
        for (int i = 0; i < 60 * 6 && left() > 0.2f; ++i)
        {
            dl::Player::Input in;
            in.moveForward = i < 30 ? 0.0f : 1.0f; // it comes to stand first
            body.Update(in, {(head.x - body.Feet().x) / left(), 0.0f, (head.z - body.Feet().z) / left()}, m_state, 1.0f / 60.0f);
        }
        if (left() > 0.2f || std::fabs(body.Feet().y - head.y) > 0.2f)
        {
            return false;
        }
        // the head comes after the cell nearest the foot, so that Way leads over the stair
        float nearest = 1.0e9f;
        for (std::size_t k = 0; k < m_all.size(); ++k)
        {
            const float d = std::fabs(X(m_all[k].i) - foot.x) + std::fabs(Z(m_all[k].j) - foot.z) + std::fabs(m_all[k].y - foot.y);
            if (d < nearest)
            {
                nearest = d;
                m_current = static_cast<int>(k);
            }
        }
        Visit(Ix(head.x), Iz(head.z), head.y);
        const int top = SeenAt(Ix(head.x), Iz(head.z), head.y);
        if (top < 0)
        {
            return false;
        }
        m_from[static_cast<std::size_t>(m_current)].push_back(top); // the stair is walked both ways
        return true;
    }
    /// The links whose near end the flood has come to since the last call: from the cell there to the one at the far end, as E does. True when there
    /// was one. A far end without a floor takes nobody (TestRoute asks for the floors).
    bool TakeLinks()
    {
        bool any = false;
        const std::vector<dl::link::Way>& ways = LinkWays();
        for (std::size_t w = 0; w < ways.size() && m_links; ++w)
        {
            const int from = m_taken[w] || !LinkOpen(ways[w]) ? -1 : CellAt(ways[w].from.feet);
            if (from < 0)
            {
                continue;
            }
            m_taken[w] = 1;
            any = true;
            const Vec3& to = ways[w].to.feet;
            const int i = Ix(to.x), j = Iz(to.z);
            float y = 0.0f;
            if (Floor(X(i), Z(j), to.y + dl::link::kLevel, to.y - dl::link::kLevel, m_state, y))
            {
                m_current = from;
                m_how = 'e';
                Visit(i, j, y);
            }
        }
        return any;
    }
    /// Whether the flood has gone by the link that `way` asks for. One that asks for a link not taken yet is open: she took it before that one.
    bool LinkOpen(const dl::link::Way& way) const
    {
        const std::vector<dl::link::Way>& ways = LinkWays();
        bool open = way.after.empty() || way.until;
        for (std::size_t w = 0; w < ways.size(); ++w)
        {
            open = open || (m_taken[w] && !ways[w].back && ways[w].name == way.after);
        }
        return open;
    }
    /// The cell of the flood at `p`, within a cell and on its floor; -1 for none.
    int CellAt(const Vec3& p) const
    {
        for (std::size_t k = 0; k < m_all.size(); ++k)
        {
            const Node& n = m_all[k];
            if (n.i == Ix(p.x) && n.j == Iz(p.z) && std::fabs(n.y - p.y) <= dl::link::kLevel)
            {
                return static_cast<int>(k);
            }
        }
        return -1;
    }
    /// Whether the floods take the links; at first they do.
    void UseLinks(bool use)
    {
        m_links = use;
    }
    void OnFoot()
    {
        m_onFoot = true;
    }
    /// True when a cell to stand on within `r` metres (on the ground plane) and 2 m (up and down) of `p` leads back to the start on the quay (FindReturns, which every flood ends with).
    bool Returns(const Vec3& p, float r) const
    {
        for (std::size_t k = 0; k < m_all.size(); ++k)
        {
            const float dx = X(m_all[k].i) - p.x, dz = Z(m_all[k].j) - p.z;
            if (m_back[k] && !m_all[k].tiles && dx * dx + dz * dz <= r * r && std::fabs(m_all[k].y - p.y) < 2.0f)
            {
                return true;
            }
        }
        return false;
    }
    /// The prop state of the last flood (kEvening, kNight).
    int State() const
    {
        return m_state;
    }
    /// True when the flood came to stand within `r` metres (on the ground plane) and 2 m (up and down) of `p`: a tiled roof is slid over, not stood on.
    bool Reached(const Vec3& p, float r = 1.0f) const
    {
        for (const Node& n : m_all)
        {
            const float dx = X(n.i) - p.x;
            const float dz = Z(n.j) - p.z;
            if (!n.tiles && dx * dx + dz * dz <= r * r && std::fabs(n.y - p.y) < 2.0f)
            {
                return true;
            }
        }
        return false;
    }
    /// A handle is used standing within reach of it, in the evening (a flood of kEvening); a mark is read in the night too.
    /// False for -1, a name that Find did not find.
    bool HandleReached(int thing) const
    {
        if (thing < 0)
        {
            return false;
        }
        const town::ThingDef& d = m_t.things[static_cast<std::size_t>(thing)];
        return (m_state == kEvening || d.verb == town::Verb::Read) && Reached({d.handle.x, d.handle.y - 1.1f, d.handle.z}, town::kHandleReach - 0.3f);
    }
    /// The cells of the way the flood found to near `p`, from its start.
    std::vector<int> WayTo(const Vec3& p) const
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
        return way;
    }
    /// The player's own body jogs that way with W held, as in a played run: true when it gets to the end. `at` is where it stands then.
    bool Jogs(const Vec3& p, Vec3& at) const
    {
        std::vector<Vec3> points;
        for (const int k : WayTo(p))
        {
            const Node& n = m_all[static_cast<std::size_t>(k)];
            points.push_back({X(n.i), n.y, Z(n.j)});
        }
        dl::Player body;
        body.SetTown(&m_moments);
        body.Place({points.front().x, points.front().y + kBody.eyeHeight, points.front().z});
        dl::script::GuidedWalk walk;
        walk.Start(points, 0);
        for (int frame = 0;; ++frame)
        {
            at = body.Feet();
            const dl::script::GuidedWalk::Step step = walk.Update(at, frame);
            if (step.state != dl::script::GuidedWalk::State::On)
            {
                return step.state == dl::script::GuidedWalk::State::There;
            }
            dl::Player::Input keys;
            keys.moveForward = 1.0f;
            keys.heading = step.yaw;
            body.Update(keys, {std::sin(step.yaw), 0.0f, std::cos(step.yaw)}, m_state, 1.0f / 60.0f);
        }
    }
    /// Jogs with Sora on `hers`, the word not said yet, as TownSession::LookOfSora and KeepFromSora have it. The seconds it takes, -1 when she is
    /// held for good; `held`: the longest she stood before Sora; `at`: where she stands at the end.
    float JogsPastSora(const Vec3& p, const std::vector<Vec3>& hers, float& held, Vec3& at) const
    {
        constexpr float kDt = 1.0f / 60.0f;
        constexpr int kMost = 180 * 60;     // frames
        constexpr float kWord = 6.0f;       // UNITS: seconds from the first sight of her until the word is over and the view has left her
        std::vector<Vec3> points;
        for (const int k : WayTo(p))
        {
            const Node& n = m_all[static_cast<std::size_t>(k)];
            points.push_back({X(n.i), n.y, Z(n.j)});
        }
        dl::Player body;
        body.SetTown(&m_moments);
        body.Place({points.front().x, points.front().y + kBody.eyeHeight, points.front().z});
        dl::script::GuidedWalk walk;
        walk.Start(points, 0);
        dl::walk::Walker sora;
        sora.Start(&hers);
        dl::sight::Watch watch;
        const dl::sight::SightSettings settings;
        float word = kWord;
        float stood = 0.0f;
        held = 0.0f;
        std::size_t passed = 0; // points before the walk was taken up again
        for (int frame = 0; frame < kMost; ++frame)
        {
            at = body.Feet();
            dl::script::GuidedWalk::Step step = walk.Update(at, frame);
            if (step.state == dl::script::GuidedWalk::State::There)
            {
                return static_cast<float>(frame) * kDt;
            }
            if (step.state == dl::script::GuidedWalk::State::Held) // the player keeps the key down
            {
                passed += step.point - 1;
                walk.Start({points.begin() + static_cast<std::ptrdiff_t>(std::min(passed, points.size() - 1)), points.end()}, frame);
                continue;
            }
            dl::Player::Input keys;
            keys.moveForward = 1.0f;
            keys.heading = step.yaw;
            body.Update(keys, {std::sin(step.yaw), 0.0f, std::cos(step.yaw)}, m_state, kDt);
            const bool meets = dl::sight::Meets(true, dl::day::Moment::Noon, sora.Feet().y, body.Feet().y);
            const bool stops = watch.HoldsBack(meets, sora.Feet(), at, body.SolidFeet(), settings);
            if (stops && body.Grounded())
            {
                body.Carry(at);
            }
            else if (stops)
            {
                body.Place({at.x, at.y + kBody.eyeHeight, at.z});
            }
            stood = stops ? stood + kDt : 0.0f;
            held = std::max(held, stood);
            const Vec3 feet = body.Feet();
            const bool seen = meets && dl::view::InSight(m_moments, {feet.x, feet.y + kBody.eyeHeight, feet.z}, dl::walk::Breast(sora.Feet()), dl::walk::kMadeOut, m_state);
            word -= seen || word < kWord ? kDt : 0.0f;
            if (word <= 0.0f || !dl::walk::Stands(seen || word < kWord, dl::walk::Apart(sora.Feet(), feet)))
            {
                sora.Update(kDt, feet);
            }
        }
        return -1.0f;
    }
    /// The real body walks at `goal` from up to 16 sides, each from a cell of the flood that sees it, until something stops her. Counted are the
    /// walks and those that ended a hand's breadth (kHand) too far away for E. Farther than that something lies between, and she goes round it.
    void WalkUp(const Goal& goal, int& walks, int& missed) const
    {
        constexpr int kSides = 16;
        constexpr float kFrom = 2.0f;  // UNITS: metres she sets off at, about
        constexpr float kHand = 0.25f; // UNITS: metres
        std::array<const Node*, kSides> starts{};
        const auto off = [&goal](const Vec3& p) { return std::hypot(goal.at.x - p.x, goal.at.z - p.z); };
        const auto cell = [this](const Node& n) { return Vec3{X(n.i), n.y, Z(n.j)}; };
        const auto level = [&goal](const Vec3& p) { return p.y >= goal.low && p.y <= goal.high; };
        for (const Node& n : m_all)
        {
            const Vec3 p = cell(n);
            if (n.tiles || std::fabs(off(p) - kFrom) > 1.0f || !level(p) || !goal.side(std::atan2(goal.at.x - p.x, goal.at.z - p.z)) || !Sees(p, goal.seen))
            {
                continue;
            }
            const float turn = std::atan2(p.x - goal.at.x, p.z - goal.at.z) / 6.2831853f + 1.0f;
            const Node*& start = starts[static_cast<std::size_t>(turn * kSides + 0.5f) % kSides];
            if (start == nullptr || std::fabs(off(p) - kFrom) < std::fabs(off(cell(*start)) - kFrom))
            {
                start = &n;
            }
        }
        for (const Node* start : starts)
        {
            if (start == nullptr)
            {
                continue;
            }
            dl::Player body;
            body.SetTown(&m_moments);
            body.Place({X(start->i), start->y + kBody.eyeHeight, Z(start->j)});
            Vec3 feet = body.Feet();
            int still = 0;
            for (int frame = 0; frame < 180 && still < 12 && off(feet) > 0.1f; ++frame)
            {
                const float yaw = std::atan2(goal.at.x - feet.x, goal.at.z - feet.z);
                dl::Player::Input keys;
                keys.moveForward = 1.0f;
                keys.heading = yaw;
                body.Update(keys, {std::sin(yaw), 0.0f, std::cos(yaw)}, m_state, 1.0f / 60.0f);
                const Vec3 now = body.Feet();
                still = std::hypot(now.x - feet.x, now.z - feet.z) < 0.003f && frame > 12 ? still + 1 : 0;
                feet = now;
            }
            ++walks;
            if (goal.beyond(feet) > 0.0f && goal.beyond(feet) < kHand && level(feet) && Sees(feet, goal.seen))
            {
                ++missed;
                std::printf("    %s: stopped at %.2f %.2f %.2f, %.2f m out of reach\n", goal.name.c_str(), static_cast<double>(feet.x), static_cast<double>(feet.y),
                            static_cast<double>(feet.z), static_cast<double>(goal.beyond(feet)));
            }
        }
    }
    /// Nothing solid lies between her eyes at `feet` and `at`, but for the last 0.3 m, where the thing itself may stand.
    bool Sees(const Vec3& feet, const Vec3& at) const
    {
        const Vec3 eye{feet.x, feet.y + kBody.eyeHeight, feet.z};
        const float length = std::hypot(at.x - eye.x, at.y - eye.y, at.z - eye.z);
        for (float t = 0.0f; t < length - 0.3f; t += 0.04f)
        {
            const float k = t / length;
            Vec3 ball{eye.x + (at.x - eye.x) * k, eye.y + (at.y - eye.y) * k, eye.z + (at.z - eye.z) * k};
            if (m_moments.PushOut(ball, 0.03f, m_state) > 0.0f)
            {
                return false;
            }
        }
        return true;
    }
    /// Prints the way the flood found to near `p`: its runs off an edge and every 8th cell.
    void Way(const Vec3& p) const
    {
        const std::vector<int> way = WayTo(p);
        for (std::size_t q = 0; q < way.size(); ++q)
        {
            const Node& n = m_all[static_cast<std::size_t>(way[q])];
            if (n.how != 'w' || q % (g_every > 0 ? g_every : 8) == 0 || q + 1 == way.size())
            {
                std::printf("      %c %.1f %.1f %.1f\n", n.how, static_cast<double>(X(n.i)), static_cast<double>(n.y),
                            static_cast<double>(Z(n.j)));
            }
        }
    }
    /// Prints the cells of the flood within r metres (on the ground plane) and dy (up and down) of p, with how each was reached.
    void Near(const Vec3& p, float r, float dy) const
    {
        for (const Node& n : m_all)
        {
            const float dx = X(n.i) - p.x, dz = Z(n.j) - p.z;
            if (dx * dx + dz * dz <= r * r && std::fabs(n.y - p.y) < dy)
            {
                std::printf("      cell %.2f %.2f %.2f (%c)\n", static_cast<double>(X(n.i)), static_cast<double>(n.y), static_cast<double>(Z(n.j)), n.how);
            }
        }
    }
    void Probe(float x, float y, float z)
    {
        for (const int state : {kEvening, kNight})
        {
            float f = 0.0f;
            const bool has = Floor(x, z, y + 0.5f, y - 3.0f, state, f);
            std::printf("  %s: floor %d %.2f fits %d steep? sub %d\n", state == kEvening ? "evening" : "night", has ? 1 : 0,
                        static_cast<double>(f), Fits(x, f + 0.05f, z, state) ? 1 : 0,
                        m_t.Submerged({x, f + 0.05f, z}) ? 1 : 0);
            for (int i = 0; i < 3; ++i)
            {
                Vec3 c{x, f + 0.05f + m_radius + 0.02f + 0.6f * static_cast<float>(i), z};
                const Vec3 c0 = c;
                const float d = m_moments.PushOut(c, m_radius - 0.03f, state);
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
    /// Marks the cells of the last flood from which the ways lead to the start on the quay (Returns). The body cannot jump: into a garden under a
    /// wall it may fall and not climb out, and there the key R gives it back to the last way it stood on (app/TownSession.cpp ReturnFromFall).
    void FindReturns()
    {
        m_back.assign(m_all.size(), 0);
        std::vector<int> open;
        for (std::size_t k = 0; k < m_all.size(); ++k)
        {
            if (std::fabs(X(m_all[k].i) - m_t.spawn.x) + std::fabs(Z(m_all[k].j) - m_t.spawn.z) < kCell && std::fabs(m_all[k].y - m_t.spawn.y) < 0.5f)
            {
                m_back[k] = 1;
                open.push_back(static_cast<int>(k));
            }
        }
        while (!open.empty()) // against the ways
        {
            const std::vector<int>& from = m_from[static_cast<std::size_t>(open.back())];
            open.pop_back();
            for (const int f : from)
            {
                if (!m_back[static_cast<std::size_t>(f)])
                {
                    m_back[static_cast<std::size_t>(f)] = 1;
                    open.push_back(f);
                }
            }
        }
    }
    struct Node
    {
        int i, j;
        float y;
        int parent = -1;
        char how = 'w'; ///< w walk, r a run off an edge (Maximal only), e a link
        bool tiles = false; ///< on a tiled roof (Tiles): passed over on the way down, no place to stand
    };
    int m_state = kEvening; ///< the state of the flood (Flood)
    int m_current = -1;
    std::vector<Node> m_edges; ///< the nodes at an edge that the maximal body may run off, waiting for the walking to be done (Flood)
    char m_how = 'w';
    std::vector<char> m_taken;  ///< [way of LinkWays]: the flood has gone by it
    bool m_links = true;        ///< UseLinks
    bool m_onFoot = false; ///< no drop: the way a player takes who follows the stairs (OnFoot)

    const town::TownData& m_t;
    const std::vector<SteepStair> m_stairs = SteepStairs();
    town::TriMesh m_island;
    std::array<town::TriMesh, dl::scene::kStateCount> m_props; ///< [state]: its solid props, as app/TownSession.cpp builds them
    town::Moments m_moments;
    town::Things m_things;
    bool m_max = false;
    float m_radius = 0.35f;
    float m_x0 = 0.0f, m_z0 = 0.0f;
    int m_nx = 0, m_nz = 0;
    std::unordered_map<long long, int> m_seen;  ///< the cell of each key in m_all
    std::vector<char> m_back;                   ///< [cell]: the ways lead from it to the start (FindReturns)
    std::vector<std::vector<int>> m_from;       ///< [cell]: the cells from which the body gets to it in one move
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

    /// The floors of one column of the grid in the base (the same in every state), highest first, found once (a flood asks the same column about sixty times) with, for each, whether the body slides off it
    /// (Steep, found when first needed: 0 not yet, 1 flat enough, 2 too steep).
    struct Column
    {
        bool built = false;
        std::vector<float> h;
        std::vector<signed char> steep;
    };
    mutable std::vector<Column> m_cols;

    /// The column at (x, z) of the island when (x, z) is a cell of the grid, else null.
    Column* ColumnAt(float x, float z) const
    {
        const int i = Ix(x), j = Iz(z);
        if (i < 0 || j < 0 || i >= m_nx || j >= m_nz || std::fabs(X(i) - x) > 1.0e-3f || std::fabs(Z(j) - z) > 1.0e-3f)
        {
            return nullptr;
        }
        std::vector<Column>& all = m_cols;
        if (all.empty())
        {
            all.resize(static_cast<std::size_t>(m_nx) * static_cast<std::size_t>(m_nz));
        }
        Column& c = all[static_cast<std::size_t>(j) * static_cast<std::size_t>(m_nx) + static_cast<std::size_t>(i)];
        if (!c.built)
        {
            const town::TriMesh& mesh = m_island;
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

    /// The highest floor of a column in [y0, y1], as a position in the column; -1 for none.
    static int PickFloor(const Column& c, float y1, float y0)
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
            return static_cast<int>(k);
        }
        return -1;
    }

    bool SteepAt(Column& c, int k, float x, float z) const
    {
        signed char& s = c.steep[static_cast<std::size_t>(k)];
        if (s == 0)
        {
            s = Steep(m_island, x, z, c.h[static_cast<std::size_t>(k)]) ? 2 : 1;
        }
        return s == 2;
    }

    /// The floor of the town itself (not of the things) in [y0, y1]: from the columns when (x, z) is a cell of the grid.
    bool StaticFloor(float x, float z, float y1, float y0, float& y) const
    {
        Column* col = ColumnAt(x, z);
        if (col == nullptr)
        {
            return StaticFloorUncached(x, z, y1, y0, y); // a point that is not a cell of the grid (the start, a probe, a slope test)
        }
        const int k = PickFloor(*col, y1, y0);
        if (k < 0)
        {
            return false;
        }
        y = col->h[static_cast<std::size_t>(k)];
        return !SteepAt(*col, k, x, z); // a slope the body slides off (Player.h: about 53 degrees)
    }

    /// The same without the columns (a point off the grid).
    bool StaticFloorUncached(float x, float z, float y1, float y0, float& y) const
    {
        const town::TriMesh& mesh = m_island;
        return mesh.HighestBelow(x, z, y1, y0, y) && !Steep(mesh, x, z, y); // a slope the body slides off (Player.h: about 53 degrees)
    }

    /// The highest floor between y0 and y1 that the body would stand on in `state`: the town's own, the props of the state (as
    /// Moments::FloorAt scans them) or the top of a box of a thing.
    bool Floor(float x, float z, float y1, float y0, int state, float& y) const
    {
        bool found = StaticFloor(x, z, y1, y0, y);
        const town::TriMesh& props = m_props[static_cast<std::size_t>(state)];
        float h = 0.0f;
        if (props.HighestBelow(x, z, y1, y0, h) && !Steep(props, x, z, h) && (!found || h > y))
        {
            y = h;
            found = true;
        }
        // the things are floors too (their boxes are in the moments' extra solids): a ray down through PushOut is
        // costly, so the boxes are looked at directly
        for (const Plate& p : m_plates[state])
        {
            const float dx = x - p.cx, dz = z - p.cz;
            const float lu = dx * p.cs + dz * p.sn;
            const float lx = -dx * p.sn + dz * p.cs;
            if (std::fabs(lu) <= p.hu && std::fabs(lx) <= p.hz && p.top <= y1 && p.top >= y0 && (!found || p.top > y))
            {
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
    };
    std::vector<Plate> m_plates[dl::scene::kStateCount]; ///< [state]

    void RebuildPlates()
    {
        for (int state = 0; state < dl::scene::kStateCount; ++state)
        {
            m_plates[state].clear();
            for (std::size_t k = 0; k < m_t.things.size(); ++k)
            {
                if (!m_things.Exists(k) || !town::Things::IsSolid(m_t.things[k].verb))
                {
                    continue;
                }
                const std::uint8_t open = m_things.Open(k) ? 1 : 0;
                for (const town::ThingBox& b : m_t.things[k].boxes)
                {
                    if (b.state == open && dl::scene::HasState(b.states, state))
                    {
                        m_plates[state].push_back({b.centre.x, b.centre.z, std::cos(b.yaw), std::sin(b.yaw), b.half.x, b.half.z,
                                                   b.centre.y + b.half.y});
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

    /// Whether the whole body fits with its feet at (x, y, z) in `state`: found once for each such place until a thing is done (a flood asks about the same
    /// place from every side of it: the middle of two cells is one place for both).
    bool Fits(float x, float y, float z, int state) const
    {
        const float qx = (x - m_x0) * 4.0f, qz = (z - m_z0) * 4.0f; // quarters of a cell: the cells and the middles between them
        const long long ix = std::llround(qx), iz = std::llround(qz);
        const bool onGrid = std::fabs(qx - static_cast<float>(ix)) < 2.0e-3f && std::fabs(qz - static_cast<float>(iz)) < 2.0e-3f && ix >= 0 && iz >= 0 && ix < 8192 && iz < 8192;
        std::uint64_t key = 0;
        if (onGrid)
        {
            std::uint32_t bits = 0;
            std::memcpy(&bits, &y, sizeof(bits));
            key = (((static_cast<std::uint64_t>(ix) * 8192u + static_cast<std::uint64_t>(iz)) * static_cast<std::uint64_t>(dl::scene::kStateCount) + static_cast<std::uint64_t>(state)) << 32) | bits;
            const auto hit = m_fits.find(key);
            if (hit != m_fits.end())
            {
                return hit->second;
            }
        }
        const bool ok = FitsNow(x, y, z, state);
        if (onGrid)
        {
            m_fits.emplace(key, ok);
        }
        return ok;
    }
    mutable std::unordered_map<std::uint64_t, bool> m_fits;

    bool FitsNow(float x, float y, float z, int state) const
    {
        for (int i = 0; i < 3; ++i)
        {
            Vec3 c{x, y + m_radius + 0.06f + 0.6f * static_cast<float>(i), z}; // 0.06: clear of a stair of 32 degrees
            if (m_moments.PushOut(c, m_radius - 0.03f, state) > 0.005f)
            {
                return false;
            }
        }
        return !m_t.Submerged({x, y, z});
    }

    /// Whether a body with its feet at (x, y, z) is carried by a tiled roof alone, on which it slides (docs/DESIGN.md 7.4): the question the controller asks (Player::OnTiles).
    bool Tiles(float x, float y, float z) const
    {
        constexpr float kProbe = 0.03f; // UNITS: metres under the feet, as the controller looks
        return m_moments.OnTiles({x, y - kProbe + m_radius, z}, m_radius, m_state, dl::Player::kGroundFacing);
    }

    static long long Key(int i, int j, float y)
    {
        return (static_cast<long long>(i) * 4096 + j) * 2048 + static_cast<long long>(std::lround((y + 100.0f) * 2.0f));
    }
    /// The cell of the flood in column (i, j) nearest to the height y and within 0.5 m of it, as a position in m_all; -1 for none. A key holds half a
    /// metre of heights, so what lies within 0.5 m is under the same key or the one beside it, and so is a floor up to 1 m away: the heights themselves decide.
    int SeenAt(int i, int j, float y) const
    {
        const long long key = Key(i, j, y);
        int best = -1;
        float nearest = 0.5f;
        for (const long long k : {key, key - 1, key + 1})
        {
            const auto had = m_seen.find(k);
            const float off = had != m_seen.end() ? std::fabs(m_all[static_cast<std::size_t>(had->second)].y - y) : 1.0e9f;
            if (off <= nearest)
            {
                nearest = off;
                best = had->second;
            }
        }
        return best;
    }

    void Visit(int i, int j, float y)
    {
        if (i < 0 || j < 0 || i >= m_nx || j >= m_nz || y < m_t.sea - 3.0f)
        {
            return;
        }
        const int had = SeenAt(i, j, y);
        if (had >= 0)
        {
            if (m_current >= 0)
            {
                m_from[static_cast<std::size_t>(had)].push_back(m_current);
            }
            return;
        }
        if (!Fits(X(i), y + 0.05f, Z(j), m_state))
        {
            return;
        }
        const int index = static_cast<int>(m_all.size());
        m_seen.emplace(Key(i, j, y), index);
        const Node node{i, j, y, m_current, m_how, Tiles(X(i), y, Z(j))};
        m_open.push_back(node);
        m_all.push_back(node);
        m_from.emplace_back();
        if (m_current >= 0)
        {
            m_from.back().push_back(m_current);
        }
        m_open.back().parent = index; // (in the open list: its own index)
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
            if (!Floor(x + o[0], z + o[1], n.y + 0.5f, n.y - 0.6f, m_state, y))
            {
                return true;
            }
        }
        return false;
    }

    /// Maximal body: a run off an edge over a gap, as far as RunOffReach says for the depth of the landing, with the body
    /// clear of the solid every 0.25 m along the arc.
    void RunsOff(const Node& n)
    {
        const float x = X(n.i), z = Z(n.j);
        const int span = static_cast<int>(dl::reach::kRunOffCap / kCell);
        for (int dj = -span; dj <= span; ++dj)
        {
            for (int di = -span; di <= span; ++di)
            {
                const float dist = std::sqrt(static_cast<float>(di * di + dj * dj)) * kCell;
                if (dist <= 1.0f || dist > dl::reach::kRunOffCap)
                {
                    continue; // up to 1 m is the walk of Expand
                }
                const float nx = x + static_cast<float>(di) * kCell;
                const float nz = z + static_cast<float>(dj) * kCell;
                float y = 0.0f;
                if (!Floor(nx, nz, n.y, n.y - 30.0f, m_state, y) ||
                    dist > dl::reach::RunOffReach(kBody, y - n.y))
                {
                    continue;
                }
                if (SeenAt(n.i + di, n.j + dj, y) >= 0)
                {
                    continue; // a place that the flood has already is not worth the arc
                }
                if (!Fits(nx, y + 0.05f, nz, m_state))
                {
                    continue; // a landing under the water or in a wall (Visit would refuse it after the arc): the arc is not worth it either
                }
                // the arc: it falls with the square of the way, so it is over the straight line down to the landing; the body is
                // checked every 0.25 m along it, the middle first
                const float fall = n.y - y;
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
                    const float height = n.y - fall * t * t;
                    clear = Fits(x + (nx - x) * t, height, z + (nz - z) * t, m_state);
                }
                if (clear)
                {
                    m_how = 'r';
                    Visit(n.i + di, n.j + dj, y);
                }
            }
        }
    }

    void Expand(const Node& n)
    {
        const float x = X(n.i), z = Z(n.j);
        // on tiles the keys take the body across or down, never up; kLevel is for the rounding of a height along the ridge
        constexpr float kLevel = 0.02f;
        const float step = n.tiles ? kLevel : m_onFoot ? 0.45f : m_max ? kStepMax : kStep;
        const float drop = m_onFoot ? 1.0f : 30.0f;
        const int way[8][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}};
        for (const auto& w : way)
        {
            const float nx = x + static_cast<float>(w[0]) * kCell;
            const float nz = z + static_cast<float>(w[1]) * kCell;
            // up in two halves: a stair of 32 degrees rises two risers in a cell, more than a step, and a wall rises at one of the halves
            float half = 0.0f;
            float y = 0.0f;
            const bool level = Floor((x + nx) * 0.5f, (z + nz) * 0.5f, n.y + step, n.y - drop, m_state, half);
            const bool rises = level && !n.tiles && half > n.y && !Tiles((x + nx) * 0.5f, half, (z + nz) * 0.5f);
            const float from = rises ? half : n.y;
            if (!Floor(nx, nz, from + step, n.y - drop, m_state, y) || !Fits((x + nx) * 0.5f, std::max(n.y, y) + 0.05f, (z + nz) * 0.5f, m_state))
            {
                continue;
            }
            if (y > n.y + kLevel && Tiles(nx, y, nz))
            {
                continue; // no step goes up onto tiles
            }
            m_how = 'w';
            Visit(n.i + w[0], n.j + w[1], y);
        }
        if (m_max && AtEdge(n))
        {
            m_edges.push_back(n); // the arcs are tried when the walking has found all it can (Flood): a landing that is walked to needs no arc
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

/// The table of finds (data/slice.csv, tools/map/island/finds.py): each is reached in each state it is in (nothing of the island is a place that the plan
/// has and the body cannot get to).
struct Find
{
    std::string id;
    unsigned states = 0; // its prop states (tools/map/town/slice_csv.py)
    Vec3 at{};
    std::string thread; // the thread of its question, a clue, person or prop of it (finds.THREAD: "stair", "family"; "" for none)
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
        r.states = static_cast<unsigned>(std::atoi(f[3].c_str()));
        r.at = {static_cast<float>(std::atof(f[4].c_str())), static_cast<float>(std::atof(f[5].c_str())), static_cast<float>(std::atof(f[6].c_str()))};
        r.thread = f.size() > 9 ? f[9] : "";
        out.push_back(r);
    }
    return out;
}

/// Every find of `thread` ("" the finds of no thread) that is in the state of the last flood, is within
/// 2.5 m of a cell that the flood reached; the ones that are not are listed. False too when there is no such find: a check of nothing.
bool FindsReached(const Solver& s, const std::vector<Find>& finds, const std::string& thread, Tally& tally, const char* stage)
{
    std::string missed;
    int n = 0;
    int reached = 0;
    for (const Find& f : finds)
    {
        if (f.thread != thread || !dl::scene::HasState(f.states, s.State()))
        {
            continue;
        }
        ++n;
        if (s.Returns(f.at, 2.5f))
        {
            ++reached;
        }
        else
        {
            missed += (missed.empty() ? "" : "; ") + f.id;
        }
    }
    tally.log += std::string("  finds reached, ") + stage + ": " + std::to_string(reached) + " of " + std::to_string(n) + (missed.empty() ? "" : "; not reached: " + missed) + "\n";
    return n > 0 && missed.empty();
}

/// The start of every thread (docs/DESIGN.md 7.10): the lighthouse gallery, where the find `gallery view` stands, into `at`. False when the table has none.
bool Gallery(const std::vector<Find>& finds, Vec3& at)
{
    for (const Find& f : finds)
    {
        if (f.id == "gallery view")
        {
            at = f.at;
            return true;
        }
    }
    return false;
}

/// A polygon of what moves of the sea gate (docs/DESIGN.md 7.13): its leaf over the water between the two piers, and the counterweights on their faces.
/// KEEP IN SYNC: SEA_GATE_X, GATE_Y and SEA_GATE in tools/map/island/spec.py.
bool OfTheGate(const town::TownData& t, const town::Polygon& p)
{
    bool inside = p.kind == town::Kind::Collider && p.states != dl::scene::kAllStates;
    for (int k = 0; k < p.count; ++k)
    {
        const Vec3& v = t.vertices[p.first + static_cast<std::uint32_t>(k)];
        inside = inside && v.x > -27.3f && v.x < -25.2f && v.z > -39.75f && v.z < -30.45f;
    }
    return inside;
}

/// A polygon of the day ferry (docs/DESIGN.md 5.1): of noon alone, as but the sea gate's are.
bool OfTheDayFerry(const town::TownData& t, const town::Polygon& p)
{
    return p.states == dl::scene::kNoon && !OfTheGate(t, p);
}

/// True when no body gets onto the day ferry: from every other solid of noon that rises over the water it is farther than the
/// furthest run off an edge and the 0.5 m of a closed gap (docs/DESIGN.md 11), measured between the boxes of the polygons on the plan, which is
/// never more than between the polygons.
bool NoonOutOfReach(const town::TownData& t)
{
    struct Box
    {
        float x0 = 1.0e9f;
        float x1 = -1.0e9f;
        float z0 = 1.0e9f;
        float z1 = -1.0e9f;
        float top = -1.0e9f;
    };
    const auto box = [&t](const town::Polygon& p)
    {
        Box b;
        for (int k = 0; k < p.count; ++k)
        {
            const Vec3& v = t.vertices[p.first + static_cast<std::uint32_t>(k)];
            b.x0 = std::min(b.x0, v.x);
            b.x1 = std::max(b.x1, v.x);
            b.z0 = std::min(b.z0, v.z);
            b.z1 = std::max(b.z1, v.z);
            b.top = std::max(b.top, v.y);
        }
        return b;
    };
    std::vector<Box> ship;
    std::vector<Box> base;
    for (const town::Polygon& p : t.polygons)
    {
        const bool solid = p.kind == town::Kind::Solid || p.kind == town::Kind::Terrain || p.kind == town::Kind::Collider;
        if (solid && (p.states & dl::scene::kNoon) != 0u) // the same ship lies at the mole in the festival night
        {
            (OfTheDayFerry(t, p) ? ship : base).push_back(box(p));
        }
    }
    constexpr float kDrop = 0.5f; // UNITS: metres: the parapet of the mole, the highest take-off there, is 0.4 m over the ferry's bulwark
    const float closed = dl::reach::RunOffReach(dl::Player::Settings{}, -kDrop) + 0.5f;
    for (const Box& b : base)
    {
        for (const Box& s : ship)
        {
            const float dx = std::max({0.0f, b.x0 - s.x1, s.x0 - b.x1});
            const float dz = std::max({0.0f, b.z0 - s.z1, s.z0 - b.z1});
            if (b.top > 0.0f && dx * dx + dz * dz < closed * closed)
            {
                return false;
            }
        }
    }
    return !ship.empty();
}

/// True when noon is the evening's copy: every polygon, way and box of a thing is in noon exactly when it is in the evening. The flood of the evening
/// is then noon's too. The day ferry is left out (NoonOutOfReach: it changes no way), and so is
/// what moves of the sea gate: the leaf is over water in both, and at noon a weight hangs before its pier at the closed end of the mole. The aerial is left out: it is straight at noon and bent in the evening (docs/DESIGN.md 8.8), and its foot, all that a
/// body meets on the 6 m of the quay, stands in the same place.
bool NoonIsEvening(const town::TownData& t)
{
    const auto same = [](unsigned states) { return ((states & dl::scene::kNoon) != 0u) == ((states & dl::scene::kEvening) != 0u); };
    bool ok = true;
    for (const town::Polygon& p : t.polygons)
    {
        const bool look = p.kind == town::Kind::Overlay; // drawn, and stops no body: a look of the sail, a lamp of a shop that is lit in the evening
        ok = ok && (OfTheDayFerry(t, p) || OfTheGate(t, p) || look || same(p.states));
    }
    for (const town::Street& w : t.streets)
    {
        ok = ok && same(static_cast<unsigned>(w.kind) >> 2); // bits 2-5 of a street: the states it is open in
    }
    for (const town::ThingDef& d : t.things)
    {
        for (const town::ThingBox& b : d.boxes)
        {
            // a box of one of the two alone has its twin in the other: a candle burns in the evening and stands in the same place
            const auto twin = [&](const town::ThingBox& o)
            {
                constexpr unsigned both = dl::scene::kNoon | dl::scene::kEvening;
                return o.state == b.state && ((o.states ^ b.states) & both) == both && o.centre.x == b.centre.x && o.centre.y == b.centre.y &&
                       o.centre.z == b.centre.z && o.half.x == b.half.x && o.half.y == b.half.y && o.half.z == b.half.z && o.yaw == b.yaw;
            };
            ok = ok && (d.name == "aerial evening" || same(b.states) || std::any_of(d.boxes.begin(), d.boxes.end(), twin));
        }
    }
    return ok;
}

/// A floor and a ledge 2 m over it, 4 m away, with a sheet of `material` from one up to the other: whether the ledge is reached from the floor, and the
/// floor from the ledge.
void Sheet(const char* material, Body body, bool& up, bool& down)
{
    town::TownData t;
    const auto add = [&t](const char* name, std::initializer_list<Vec3> corners)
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
    add("paving 1", {{-6.0f, 0.0f, -6.0f}, {-6.0f, 0.0f, 0.0f}, {6.0f, 0.0f, 0.0f}, {6.0f, 0.0f, -6.0f}});
    add(material, {{-6.0f, 0.0f, 0.0f}, {-6.0f, 2.0f, 4.0f}, {6.0f, 2.0f, 4.0f}, {6.0f, 0.0f, 0.0f}});
    add("paving 2", {{-6.0f, 2.0f, 4.0f}, {-6.0f, 2.0f, 8.0f}, {6.0f, 2.0f, 8.0f}, {6.0f, 2.0f, 4.0f}});
    t.places.push_back({"floor", {0.0f, 0.0f, -3.0f}});
    t.places.push_back({"ledge", {0.0f, 2.0f, 6.0f}});
    Solver s(t, body);
    s.Flood(t.places[0].at, kEvening);
    up = s.Reached(t.places[1].at, 0.4f);
    s.Flood(t.places[1].at, kEvening);
    down = s.Reached(t.places[0].at, 0.4f);
}

/// A sheet of plaster is a ramp both ways; one of tiles is slid down and not climbed.
void TestTiles()
{
    for (const Body body : {Body::Intended, Body::Maximal})
    {
        bool up = false, down = false;
        Sheet("plaster 1", body, up, down);
        CHECK(up && down);
        Sheet("roof 1", body, up, down);
        CHECK(!up && down);
    }
}

/// `firstStageCells` receives the cells that the body reaches in the evening with nothing done (main compares the two bodies).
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
    const Vec3 plateau = PlaceOf("head of the sea stair");
    const Vec3 mule = PlaceOf("the mule road");
    const Vec3 shed = PlaceOf("tops of the boat sheds");
    const Vec3 office = PlaceOf("harbour office");
    const Vec3 slip = PlaceOf("slipway");
    const Vec3 lane = PlaceOf("warehouse lane");
    const Vec3 gate = PlaceOf("the sea gate");                 // the west quay, by the gate
    const Vec3 upper = PlaceOf("the upper room of the office");
    const Vec3 belfry{-37.9f, 37.65f, 9.4f};   // the belfry floor of the bell tower (tools/map/island/spec.py TOWER, 7.6): the best view of the game
    const Vec3 lampRoom{-1.32f, 58.4f, 14.0f}; // the lamp room of the lighthouse, at the door to the gallery (tools/map/island/spec.py LIGHT)
    // the stall stair (tools/map/island/spec.py STALLSTAIR, STALL): the portal is 5.7 m up it on its landing (3.3 to 6.5 m, 10.17 m high), and the fill of the
    // night closes 5.1 to 6.3 m (a body is 0.7 m wide: the points are looked at within 0.4 m, so that the open stair on each side of the fill is not taken for it)
    const auto onStair = [](float metres) -> Vec3
    {
        const float f = metres / 13.385f;                                                      // a straight line in plan, 13.385 m long
        const float climb = std::fmin(metres, 3.3f) + std::fmax(metres - 6.5f, 0.0f);          // the landing is level: the stair rises 5.9 m over the rest (10.185 m)
        return {27.4f + 2.6f * f, 8.3f + 5.9f * climb / 10.185f + 0.05f, -8.93f + 13.13f * f};
    };
    const Vec3 below = onStair(1.0f);      // the foot of the stair, before the portal
    const Vec3 inPortal = onStair(5.75f);  // the middle of the portal
    const Vec3 beyond = onStair(7.4f);     // the stair behind it, which the hall lane reaches from above
    const int apples = id("apple crate");
    const int block = id("lintel block");
    const std::vector<Find> finds = ReadFinds();
    TALLY(finds.size() >= 40);
    Vec3 gallery{};
    const bool hasGallery = Gallery(finds, gallery);
    TALLY(hasGallery && "data/slice.csv has no find 'gallery view', the start of the night");
    TALLY(gallery.y > 50.0f);
    if (apples < 0 || block < 0 || !hasGallery)
    {
        return;
    }

    // the way between the foot of the lighthouse and its gallery is the ladder and the link: without them the night ends in the lamp room
    s.UseLinks(false);
    s.Flood(gallery, kNight);
    TALLY(s.Reached(lampRoom, 1.2f) && !s.Reached(plateau, 1.5f) && !s.Returns(gallery, 1.2f));
    s.UseLinks(true);

    // stage 0: the evening, nothing done, from the start on the quay (the game starts in the evening)
    TALLY(t.startState == dl::scene::kStateEvening);
    s.Flood(t.spawn, kEvening);
    Report(s, "the evening, nothing done", tally);
    firstStageCells = s.Size();
    TALLY(FindsReached(s, finds, "", tally, "the evening, of no thread"));
    TALLY(FindsReached(s, finds, "stair", tally, "the evening, the stair thread"));
    TALLY(s.Reached(office, 1.5f) && s.Reached(slip, 1.5f) && s.Reached(lane, 1.5f));
    TALLY(s.Reached(plateau, 1.5f) && s.Reached(mule, 1.5f)); // the sea stair and the mule road lead up to the plateau
    TALLY(s.Reached(shed, 1.5f));                             // the sheds by their ballast stones
    TALLY(s.Reached(gate, 1.5f));                             // the west quay by the gate
    TALLY(!s.Reached(upper, 1.2f));                           // the radio room: the gate of its stair is locked by day (tools/map/island/parts/radio_room.py)
    TALLY(s.Reached(below, 0.4f) && s.Reached(inPortal, 0.4f) && s.Reached(beyond, 0.4f)); // the stall stair stands, open under its portal
    TALLY(s.Reached(belfry, 1.2f) && s.Reached(lampRoom, 1.2f));
    TALLY(!LinkWays().empty());
    for (const dl::link::Way& way : LinkWays())
    {
        TALLY(s.CellAt(way.from.feet) >= 0 && s.CellAt(way.to.feet) >= 0); // both ends stand on a floor that is reached
    }
    TALLY(s.HandleReached(apples) && s.HandleReached(block)); // the stair's act is done in the evening (8.10: at noon or in the evening)

    // stage 1: the night, nothing done, from the gallery
    s.Flood(gallery, kNight);
    Report(s, "the night, nothing done", tally);
    TALLY(FindsReached(s, finds, "", tally, "the night, of no thread"));
    TALLY(s.Reached(plateau, 1.5f) && s.Reached(mule, 1.5f) && s.Reached(belfry, 1.2f));
    TALLY(s.Returns(gallery, 1.2f) && s.Returns(lampRoom, 1.2f)); // down the ladder and by the link, and up again
    TALLY(s.Reached(upper, 1.2f) && s.HandleReached(id("log paper noise"))); // the storm has blown the gate and the upper door open

    // every spot of a photo is walked to in the night, where its camera is raised (docs/DESIGN.md 7.10; test_walk stands the body on each)
    dl::photo::PhotoSpots spots;
    std::string error;
    TALLY(spots.Load("data/photos.tsv", error));
    int placed = 0;
    for (const dl::photo::Spot& spot : spots.All())
    {
        const bool reached = spot.placed && s.Reached(spot.stand, 0.8f);
        placed += spot.placed ? 1 : 0;
        if (spot.placed && !reached)
        {
            tally.log += "  the spot of photo " + spot.id + " is not reached\n";
        }
        TALLY(reached || !spot.placed);
    }
    TALLY(placed > 0);

    // stage 2, the family thread (docs/DESIGN.md 8.11): from the gallery to its clues of the night, with no act of another thread done
    TALLY(FindsReached(s, finds, "family", tally, "the night, the family thread"));

    // stage 3, the stair thread (docs/DESIGN.md 8.10): from the gallery to its clues of the night and to the stall stair, down under its portal; a crate of
    // apples under the lintel changes nothing (the crate is crushed), the block of the mason stands it up
    TALLY(FindsReached(s, finds, "stair", tally, "the night, the stair thread"));
    TALLY(s.Reached(below, 0.4f) && s.Reached(beyond, 0.4f)); // the foot of the stair, and the stair behind the fill from above
    TALLY(!s.Reached(inPortal, 0.4f));                       // the portal: filled to its vault
    s.Do(apples);
    s.Flood(gallery, kNight);
    TALLY(!s.Reached(inPortal, 0.4f));
    s.Do(block);
    s.Flood(gallery, kNight);
    Report(s, "the night, the lintel propped", tally);
    TALLY(s.Reached(inPortal, 0.4f)); // the block stands under the lintel: the stair is open in the night
}

/// The ways of the played runs (tests/ways.tsv), jogged by the real body: an arc too wide for a stair stops her there.
void TestWaysJogged()
{
    std::ifstream in("tests/ways.tsv");
    std::string row;
    int ways = 0;
    Solver s(Town(), Body::Intended);
    s.OnFoot();
    while (std::getline(in, row))
    {
        std::istringstream words(row);
        std::string file, moment;
        Vec3 from{}, to{}, at{};
        if (row.empty() || row[0] == '#' || !(words >> file >> moment >> from.x >> from.y >> from.z >> to.x >> to.y >> to.z))
        {
            continue;
        }
        ++ways;
        s.Flood(from, moment == "night" ? kNight : kEvening);
        const bool there = s.Reached(to, 0.8f) && s.Jogs(to, at);
        if (!there)
        {
            std::printf("  %s: she is held at %.2f %.2f %.2f\n", file.c_str(), static_cast<double>(at.x), static_cast<double>(at.y), static_cast<double>(at.z));
        }
        CHECK(there);
    }
    CHECK(ways > 0);
}

/// Sora never shuts the way out: every photo of the noon that she is in, as the first one of a game, to every other spot of the noon.
void TestPastSora()
{
    dl::walk::Ways ways;
    dl::photo::PhotoSpots spots;
    std::string error;
    CHECK(ways.Load("data/sora.tsv", error) && spots.Load("data/photos.tsv", error));
    Solver s(Town(), Body::Intended);
    s.OnFoot();
    int with = 0;
    for (const dl::photo::Spot& from : spots.All())
    {
        const std::vector<Vec3>* hers = ways.Find(from.id);
        if (hers == nullptr || !from.placed)
        {
            continue;
        }
        ++with;
        const Vec3 foot{-1.9f, 40.0f, 14.0f}; // of the tower, whose ladder is taken with E; Sora is out of reach until there
        s.Flood(from.id == "N1" ? foot : from.stand, kEvening); // noon is its copy (NoonIsEvening)
        int goals = 0;
        for (const dl::photo::Spot& to : spots.All())
        {
            if (!to.placed || to.id[0] != 'N' || to.id == from.id || !s.Reached(to.stand, 0.8f))
            {
                continue;
            }
            ++goals;
            float held = 0.0f;
            Vec3 at{};
            const float seconds = s.JogsPastSora(to.stand, *hers, held, at);
            std::printf("  %s to %s with Sora: %.0f s, stopped %.1f s at most, at %.1f %.1f %.1f\n", from.id.c_str(), to.id.c_str(), static_cast<double>(seconds),
                        static_cast<double>(held), static_cast<double>(at.x), static_cast<double>(at.y), static_cast<double>(at.z));
            CHECK(seconds > 0.0f);
        }
        CHECK(goals > 0);
    }
    CHECK(with == 4);
}

/// Every place of the tables where E does something: the ends of the links, the handles and marks, the knots, the doors of the homes, the people.
std::vector<Goal> Goals(int state)
{
    std::vector<Goal> goals;
    const auto flat = [](const Vec3& a, const Vec3& b) { return std::hypot(a.x - b.x, a.z - b.z); };
    for (const dl::link::Way& way : LinkWays())
    {
        const dl::link::End from = way.from;
        const auto turned = [from](float yaw) { return std::fabs(std::remainder(yaw - from.yaw, 6.2831853f)) <= dl::link::kFacing; };
        const auto beyond = [from, flat](const Vec3& feet) { return flat(feet, from.feet) - dl::link::kReach; };
        const Vec3 ahead{from.feet.x + 0.8f * std::sin(from.yaw), from.feet.y, from.feet.z + 0.8f * std::cos(from.yaw)}; // what the link is about: a door, a trap, a ladder
        goals.push_back({"link " + way.name, ahead, {from.feet.x, from.feet.y + 1.0f, from.feet.z}, from.feet.y - 0.5f, from.feet.y + 0.5f, beyond, turned});
    }
    for (const town::ThingDef& d : Town().things)
    {
        const Vec3 at = d.handle;
        const bool here = !d.text.empty() && (state == kEvening || d.verb == town::Verb::Read);
        const auto beyond = [at, flat](const Vec3& feet) { return flat(feet, at) - town::kHandleReach; };
        if (here)
        {
            goals.push_back({"thing " + d.name, at, at, at.y - 2.5f, at.y + 0.5f, beyond});
        }
    }
    std::string error;
    dl::tie::Ties ties;
    dl::talk::Talks talks;
    dl::stand::Stands stands;
    dl::day::Day day;
    CHECK(ties.Load("data/ties.tsv", error));
    CHECK(talks.Load("data/people.tsv", "data/talk.tsv", error) && stands.Load("data/stands.tsv", talks, error));
    for (const dl::tie::Line& line : ties.All())
    {
        for (const dl::tie::Place& place : line.places)
        {
            const Vec3 at = place.knot;
            const float side = line.bare ? place.post : 0.0f;
            if (state == kEvening && line.placed)
            {
                goals.push_back({"knot " + line.name + " " + place.name, at, at, at.y - dl::tie::kRise, at.y,
                                 [at, side, flat](const Vec3& feet) { return flat(feet, at) - side - dl::tie::kReach; }});
            }
        }
    }
    for (const dl::tie::Line& line : ties.All())
    {
        if (state == kEvening && !line.fallen.empty()) // where it lies once it was let go of
        {
            const Vec3 at = line.fallen.back();
            goals.push_back({"loose " + line.name, at, {at.x, at.y + 0.1f, at.z}, at.y - dl::tie::kFloor, at.y + dl::tie::kFloor, [at, flat](const Vec3& feet) { return flat(feet, at) - dl::tie::kReach; }});
        }
    }
    std::ifstream doors("data/doors.tsv"); // read here for the places alone: the class asks for the table of the homes too
    for (std::string row; std::getline(doors, row);)
    {
        std::istringstream words(row);
        std::string kind, home;
        Vec3 at{};
        if (words >> kind >> home >> at.x >> at.y >> at.z && kind == "door")
        {
            goals.push_back({"door " + home, at, {at.x, at.y + 1.2f, at.z}, at.y - 0.6f, at.y + 0.6f, [at, flat](const Vec3& feet) { return flat(feet, at) - dl::home::Doors::kReach; }});
        }
    }
    for (const dl::stand::Stand& one : stands.All())
    {
        const Vec3 at = one.feet;
        if (one.placed && (one.moment == dl::day::Moment::Night) == (state == kNight))
        {
            goals.push_back({"person " + one.person, at, {at.x, at.y + 1.2f, at.z}, at.y - 0.6f, at.y + 0.6f, [at, flat](const Vec3& feet) { return flat(feet, at) - dl::talk::kReach; }});
        }
    }
    return goals;
}

/// Walked up to until something stops her, a thing is in the reach of E: no rail and no counter holds her a hand's breadth too far away.
void TestWalkedUpTo()
{
    Solver s(Town(), Body::Intended);
    int all = 0;
    for (const int state : {kEvening, kNight})
    {
        s.Flood(state == kEvening ? Town().spawn : Vec3{-2.14f, 58.4f, 11.34f}, state); // the night begins on the gallery
        for (const Goal& goal : Goals(state))
        {
            int walks = 0;
            int missed = 0;
            s.WalkUp(goal, walks, missed);
            all += walks;
            CHECK(missed == 0);
        }
    }
    std::printf("  walked up to what E does something at: %d times\n", all);
    CHECK(all > 1000);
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
            const int thing = s.Find(words[k]);
            if (thing < 0)
            {
                std::printf("FAIL: the town has no thing '%s'\n", words[k]);
                std::exit(1); // the answer would be for an island where nothing was done
            }
            s.Do(thing);
        }
    };
    // the floods of the tools: the evening from the start on the quay, the night from the gallery (as the stages)
    const auto flood = [](Solver& s, int state)
    {
        Vec3 from = Town().spawn;
        if (state != kEvening && !Gallery(ReadFinds(), from))
        {
            std::printf("FAIL: data/slice.csv has no find 'gallery view', the start of the night\n");
            std::exit(1); // a flood from anywhere else would answer for a night that was not walked
        }
        s.Flood(from, state);
    };
    if (argc >= 4 && std::string(argv[1]) == "along")
    {
        // test_route along FILE RADIUS [thing ...]: a flood of each state, then each point of FILE (x y z per row, the game's axes): reached in the evening
        // and in the night within RADIUS
        Solver s(Town(), body);
        const float radius = static_cast<float>(std::atof(argv[3]));
        apply(s, 4, argv);
        std::vector<Vec3> points;
        std::ifstream in(argv[2]);
        float x, y, z;
        while (in >> x >> y >> z)
        {
            points.push_back({x, y, z});
        }
        std::vector<int> evening;
        flood(s, kEvening);
        for (const Vec3& p : points)
        {
            evening.push_back(s.Reached(p, radius) ? 1 : 0);
        }
        flood(s, kNight);
        for (std::size_t k = 0; k < points.size(); ++k)
        {
            const Vec3& p = points[k];
            std::printf("  %7.2f %6.2f %7.2f: evening %d  night %d\n", static_cast<double>(p.x), static_cast<double>(p.y), static_cast<double>(p.z), evening[k],
                        s.Reached(p, radius) ? 1 : 0);
        }
        return 0;
    }
    if (argc >= 6 && std::string(argv[1]) == "at")
    {
        // test_route at x y z radius [thing ...]: a flood of each state with those things done, then whether the point is reached (and at a tight radius),
        // and the cells of the night round it
        Solver s(Town(), body);
        const Vec3 p{static_cast<float>(std::atof(argv[2])), static_cast<float>(std::atof(argv[3])), static_cast<float>(std::atof(argv[4]))};
        const float radius = static_cast<float>(std::atof(argv[5]));
        apply(s, 6, argv);
        for (const int state : {kEvening, kNight})
        {
            flood(s, state);
            for (const float r : {radius, 0.55f, 0.3f})
            {
                std::printf("  %s, radius %.2f: %d\n", state == kEvening ? "evening" : "night", static_cast<double>(r), s.Reached(p, r) ? 1 : 0);
            }
        }
        s.Near(p, radius, 2.0f);
        return 0;
    }
    if (argc >= 2 && std::string(argv[1]) == "finds")
    {
        // test_route finds [thing ...]: a flood of each state with those things done and the finds that it does not reach, by thread (for the check of a
        // stage without the whole test: it takes minutes)
        Solver s(Town(), body);
        apply(s, 2, argv);
        const std::vector<Find> finds = ReadFinds();
        Tally t;
        for (const int state : {kEvening, kNight})
        {
            flood(s, state);
            for (const char* thread : {"", "stair", "family"})
            {
                FindsReached(s, finds, thread, t, state == kEvening ? "the evening" : "the night");
            }
        }
        std::printf("%s", t.log.c_str());
        return 0;
    }
    if (argc >= 2 && std::string(argv[1]) == "sora")
    {
        TestPastSora(); // the stage alone: the whole test takes minutes
        std::printf("sora: %d checks passed, %d failed\n", g_passed, g_failed);
        return g_failed == 0 ? 0 : 1;
    }
    if (argc >= 5 && std::string(argv[1]) == "probe")
    {
        Solver s(Town(), body);
        apply(s, 5, argv);
        s.Probe(static_cast<float>(std::atof(argv[2])), static_cast<float>(std::atof(argv[3])), static_cast<float>(std::atof(argv[4])));
        return 0;
    }
    if (argc >= 8 && (std::string(argv[1]) == "night" || std::string(argv[1]) == "evening"))
    {
        // test_route night|evening FX FY FZ x y z [thing ...]: the way of that state from one place to another, cell by cell
        Solver s(Town(), body);
        apply(s, 8, argv);
        const auto place = [&](int k)
        { return Vec3{static_cast<float>(std::atof(argv[k])), static_cast<float>(std::atof(argv[k + 1])), static_cast<float>(std::atof(argv[k + 2]))}; };
        s.OnFoot();
        s.Flood(place(2), std::string(argv[1]) == "night" ? kNight : kEvening);
        if (!s.Reached(place(5), 0.8f))
        {
            std::printf("not reached on foot\n");
            return 1;
        }
        g_every = 1;
        s.Way(place(5));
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
        // a way: test_route [every] x y z [names of the things done, in order], in the evening
        Solver s(Town(), body);
        apply(s, 4, argv);
        flood(s, kEvening);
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
    CHECK(kStep <= kBody.stepHeight + 1.0e-4f); // the solver never steps up what the real body cannot
    Town(); // loaded here, once: the threads below only read it
    LinkWays();
    CHECK(NoonIsEvening(Town())); // noon is walked as the evening's copy (the flood of the evening is noon's)
    CHECK(NoonOutOfReach(Town()));
    CHECK(!SteepStairs().empty()); // the way up to the radio room of the office
    TestTiles();
    TestWaysJogged();
    TestPastSora();
    TestWalkedUpTo();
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
