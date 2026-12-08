// test_things.cpp - tests of the things that change (src/scene/Things.h) and of what the harbour of slice a asks of them
// (docs/DESIGN.md 3.3, 3.6, 8.1, 8.2). Reads data/town.dlt (python tools/dlmap.py build).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_things.cpp -o test_things
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only things
// What is checked:
//   1. the rules on things of their own: E opens in A only and nothing happens in B; an opening into the body is refused;
//      a take puts the paper in the hands (one thing at a time: a second take says the hands are full); a give needs the
//      thing in the hands, takes it and the thing opens in A and in B, and a give without it, or with another, is refused
//      with the line of the person and nothing is lost; a mark is read in the moment it stands in, in A or in B, and
//      nothing changes, and a mark of A is read in B inside the circle of the lantern; the nearest handle in reach wins; in B
//      only a mark is reachable; the text of a give has two parts; a mark that has been read is known as read, and the
//      page of the last one too; a thing that comes after another (`after`) is not in reach, not drawn and not solid
//      before that one is open; a paper and a mark are drawn and never solid
//   2. the data: the game starts in B; the eight things of the harbour with their verbs, items, pages of the notebook
//      and what comes after what (the Alba's log after the sea gate); a file of the version before this one is refused
//   3. T1, the switch: a flood of every place the body can walk to (steps up to 1.2 m, any drop that lands) shows that in B
//      the start is shut off from the sea gate by the heap of wreck, and in A it is not
//   4. T2, the causal rule: the crate pushed in A is a stone of 1.2 m in B that stands where it was pushed to; before it
//      the stone is at the head of the slip
//   5. Q1 with the real body: in A it walks to the gate, is refused without the list, takes the crew list from the desk, gives
//      it, the gate opens in A and in B (the Alba at her berth and her deck in B, the mast outside gone), the deck is walked on
//      and the log read (it is not there before); T2 with the real body: the push, the clamber onto the stone, the jump that catches the grip of the landing, the upper door
//   6. the ledger and the town (scene/Ledger.h, docs/DESIGN.md 3.9): the crate becomes a stone of its height, the gate
//      iron that stays as A left it, the crew list kept under the roof of the office
//   7. the looks (tools/map/island/parts/looks.py): a part turns with its box; the crate, the crew list and the carving
//      are drawn as their parts in A, and the look of the crate, which is solid, lies inside its box
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Lantern.h"
#include "scene/Ledger.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Shove.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <unordered_map>
#include <vector>

namespace
{

using dl::Player;
using dl::Vec3;
namespace town = dl::town;
using TR = town::Things::Result;

constexpr float kDt = 1.0f / 60.0f;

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

// ---- 1. the rules, on things of their own

town::ThingBox Box(std::uint8_t state, std::uint8_t worlds, Vec3 centre, Vec3 half)
{
    town::ThingBox b;
    b.state = state;
    b.worlds = worlds;
    b.centre = centre;
    b.half = half;
    return b;
}

town::ThingDef Def(const char* name, town::Verb verb, Vec3 handle, const char* item, const char* text)
{
    town::ThingDef d;
    d.name = name;
    d.verb = verb;
    d.handle = handle;
    d.item = item;
    d.text = text;
    return d;
}

void TestRules()
{
    town::TownData t;
    town::Material m;
    m.name = "iron";
    t.materials.push_back(m);
    // a door: shut, a wall across z = 3 in A and in B; open, in A a slab over the head, in B a slab at the feet (a refusal)
    town::ThingDef door = Def("door", town::Verb::Open, {0.0f, 1.0f, 0.0f}, "", "THE DOOR OPENS.");
    door.boxes.push_back(Box(0, 3, {0.0f, 1.5f, 3.0f}, {2.0f, 1.5f, 0.1f}));
    door.boxes.push_back(Box(1, 1, {0.0f, 4.0f, 3.0f}, {2.0f, 0.5f, 0.1f}));
    door.boxes.push_back(Box(1, 2, {0.0f, 0.2f, 3.0f}, {2.0f, 0.2f, 0.1f}));
    t.things.push_back(door);
    // two papers to take, a person to give to (his line has two parts), a mark of B and a mark of A
    town::ThingDef paper = Def("paper", town::Verb::Take, {10.0f, 1.0f, 0.0f}, "paper", "A PAPER.");
    paper.boxes.push_back(Box(0, 1, {10.0f, 1.0f, 0.0f}, {0.2f, 0.05f, 0.2f}));
    town::ThingDef knife = Def("knife", town::Verb::Take, {10.0f, 1.0f, 1.2f}, "knife", "A KNIFE.");
    knife.boxes.push_back(Box(0, 1, {10.0f, 1.0f, 1.2f}, {0.2f, 0.05f, 0.2f}));
    town::ThingDef keeper = Def("keeper", town::Verb::Give, {20.0f, 1.0f, 0.0f}, "paper", "HE TAKES IT.|HE WAVES YOU OFF.");
    keeper.boxes.push_back(Box(0, 1, {20.0f, 1.0f, 0.0f}, {0.3f, 0.9f, 0.3f}));
    keeper.boxes.push_back(Box(1, 1, {22.0f, 1.0f, 0.0f}, {0.3f, 0.9f, 0.3f}));
    keeper.boxes.push_back(Box(1, 2, {23.0f, 1.0f, 0.0f}, {0.3f, 0.9f, 0.3f}));
    town::ThingDef markB = Def("mark of B", town::Verb::Read, {30.0f, 1.0f, 0.0f}, "Q1", "A MARK OF THE PRESENT.");
    markB.boxes.push_back(Box(0, 2, {30.0f, 1.0f, 0.0f}, {0.1f, 0.1f, 0.1f}));
    town::ThingDef markA = Def("mark of A", town::Verb::Read, {32.0f, 1.0f, 0.0f}, "Q1", "A MARK OF THE EVENING.");
    markA.boxes.push_back(Box(0, 1, {32.0f, 1.0f, 0.0f}, {0.1f, 0.1f, 0.1f}));
    t.things.push_back(paper);
    t.things.push_back(knife);
    t.things.push_back(keeper);
    t.things.push_back(markB);
    t.things.push_back(markA);
    town::Things things;
    things.Init(t);
    town::Moments moments;
    town::Traces traces;
    things.ApplyTo(moments);
    const Vec3 balls[3] = {{0.5f, 0.35f, 0.5f}, {0.5f, 0.95f, 0.5f}, {0.5f, 1.55f, 0.5f}};
    const auto use = [&](Vec3 feet, int layer) { return things.Use(feet, balls, 3, 0.35f, layer, moments, traces); };
    const auto blocked = [&](int layer)
    {
        Vec3 c{0.0f, 1.0f, 2.8f};
        return moments.PushOut(c, 0.35f, layer) > 0.01f;
    };
    const Vec3 feet{0.5f, 0.0f, 0.5f};
    CHECK(blocked(0) && blocked(1));
    CHECK(things.InReach(feet) == 0 && things.InReach({5.0f, 0.0f, 0.0f}) == -1);
    CHECK(use(feet, 1) == TR::Nothing); // in B a door's handle is not reachable at all: nothing is used there
    CHECK(use({5.0f, 0.0f, 0.0f}, 0) == TR::Nothing);
    CHECK(use(feet, 0) == TR::Opened && things.Open(0) && things.Text() == "THE DOOR OPENS.");
    CHECK(!blocked(0) && !blocked(1)); // open in both moments; in B its slab lies at the feet
    Vec3 low{0.0f, 0.3f, 2.8f};
    CHECK(moments.PushOut(low, 0.35f, 1) > 0.01f);
    CHECK(use(feet, 0) == TR::AlreadyOpen);
    CHECK(traces.Amount(0) == 0.0f);
    traces.Update(town::kTraceRise);
    CHECK(traces.Amount(0) == 1.0f);
    dl::scene::SceneObject drawn[64] = {};
    int n = things.AddDraw(drawn, 0, 64, traces);
    int marked = 0;
    for (int i = 0; i < n; ++i)
    {
        marked += drawn[i].layerMask == dl::scene::kLayerB && drawn[i].glow > 0.0f ? 1 : 0;
    }
    CHECK(marked == 1); // the box of B of the open door carries the trace
    things.Reset(moments, traces);
    CHECK(!things.Open(0) && blocked(0) && traces.Amount(0) == 0.0f && things.Held().empty());
    // an opening that would put a box of A in the body is refused
    town::TownData t2 = t;
    t2.things[0].boxes[1].centre = {0.5f, 1.0f, 0.5f};
    town::Things things2;
    things2.Init(t2);
    things2.ApplyTo(moments);
    CHECK(things2.Use(feet, balls, 3, 0.35f, 0, moments, traces) == TR::Refused && !things2.Open(0));
    things2.ApplyTo(moments);
    things.ApplyTo(moments);

    // the nearest handle in reach wins (two papers 1.2 m apart)
    const Vec3 atPaper{10.0f, 0.0f, 0.3f};
    CHECK(things.InReach(atPaper) == 1);
    CHECK(things.InReach({10.0f, 0.0f, 0.9f}) == 2);
    // a take: the paper to the hands, in A; the box of the paper is gone (state 1 has none of it)
    CHECK(use(atPaper, 1) == TR::Nothing); // not in B
    CHECK(use(atPaper, 0) == TR::Taken && things.Held() == "paper" && things.Open(1) && things.Text() == "A PAPER.");
    CHECK(use({10.0f, 0.0f, 0.9f}, 0) == TR::HandsFull && things.Held() == "paper" && !things.Open(2) && things.Text() == "HANDS FULL");
    // a give without the thing, or with another, is refused and costs nothing; with the thing it opens in A and in B
    things.Reset(moments, traces);
    const Vec3 atKeeper{20.0f, 0.0f, 0.5f};
    CHECK(use(atKeeper, 0) == TR::NeedsItem && !things.Open(3) && things.Text() == "HE WAVES YOU OFF.");
    CHECK(use({10.0f, 0.0f, 0.9f}, 0) == TR::Taken && things.Held() == "knife");
    CHECK(use(atKeeper, 0) == TR::NeedsItem && things.Held() == "knife" && !things.Open(3)); // the wrong thing: refused, kept
    things.Reset(moments, traces);
    CHECK(use(atPaper, 0) == TR::Taken && things.Held() == "paper");
    CHECK(use(atKeeper, 1) == TR::Nothing && !things.Open(3)); // nothing done in B
    CHECK(use(atKeeper, 0) == TR::Given && things.Open(3) && things.Held().empty() && things.Text() == "HE TAKES IT.");
    CHECK(use(atKeeper, 0) == TR::AlreadyOpen);
    Vec3 inA{22.0f, 1.0f, 0.0f};
    Vec3 inB{23.0f, 1.0f, 0.0f};
    CHECK(moments.PushOut(inA, 0.35f, 0) > 0.01f && moments.PushOut(inB, 0.35f, 1) > 0.01f); // he stands in his new place in A and in B
    // a mark: read in the moment it stands in, in either; the other moment's mark is not there; nothing changes
    CHECK(use({30.0f, 0.0f, 0.5f}, 1) == TR::Read && things.Text() == "A MARK OF THE PRESENT.");
    CHECK(use({30.0f, 0.0f, 0.5f}, 0) == TR::Nothing);
    CHECK(use({32.0f, 0.0f, 0.5f}, 0) == TR::Read && things.Text() == "A MARK OF THE EVENING.");
    CHECK(use({32.0f, 0.0f, 0.5f}, 1) == TR::Nothing);
    CHECK(use({30.0f, 0.0f, 0.5f}, 1) == TR::Nothing && !things.Open(4) && things.IsRead(4) && things.IsRead(5)); // read: it claims E no more
    CHECK(things.Reachable({30.0f, 0.0f, 0.5f}, 1) == -1 && things.Reachable({30.0f, 0.0f, 0.5f}, 0) == -1);
    CHECK(things.Reachable(atKeeper, 1) == -1 && things.Reachable(atKeeper, 0) == 3); // B: only a mark is within reach
    // a mark of A is read in B inside the circle of the lantern (it holds A round it), and not outside it
    {
        town::TownData tc;
        town::ThingDef bollard = Def("bollard", town::Verb::Read, {40.0f, 1.0f, 0.0f}, "Q1", "CARVED.");
        bollard.boxes.push_back(Box(0, 1, {40.0f, 1.0f, 0.0f}, {0.1f, 0.1f, 0.1f})); // a mark of A only
        tc.things.push_back(bollard);
        town::Things t3;
        t3.Init(tc);
        const Vec3 at{40.0f, 0.0f, 0.5f};
        const Vec3 b3[3] = {{40.0f, 0.35f, 0.5f}, {40.0f, 0.95f, 0.5f}, {40.0f, 1.55f, 0.5f}};
        town::Moments m3;
        CHECK(t3.Use(at, b3, 3, 0.35f, 1, m3, traces) == TR::Nothing); // B without the lantern: not there
        m3.SetCircle({{40.0f, 1.2f, 0.0f}, 3.5f});
        CHECK(t3.Use(at, b3, 3, 0.35f, 1, m3, traces) == TR::Read && t3.Text() == "CARVED.");
        m3.SetCircle({{50.0f, 1.2f, 0.0f}, 3.5f});
        CHECK(t3.Use(at, b3, 3, 0.35f, 1, m3, traces) == TR::Nothing); // a circle that does not hold it
    }
    // a thing that comes after another is not there before it is open: not in reach, not drawn, not solid; then it is
    {
        town::TownData tl;
        tl.materials.push_back(town::Material{});
        town::ThingDef gate = Def("gate", town::Verb::Open, {50.0f, 1.0f, 0.0f}, "", "OPEN.");
        gate.boxes.push_back(Box(0, 3, {50.0f, 1.0f, 3.0f}, {1.0f, 1.0f, 0.1f}));
        gate.boxes.push_back(Box(1, 1, {50.0f, 3.0f, 3.0f}, {1.0f, 0.2f, 0.1f}));
        town::ThingDef late = Def("late", town::Verb::Read, {60.0f, 1.0f, 0.0f}, "Q2", "LATE.");
        late.after = "gate";
        late.boxes.push_back(Box(0, 3, {60.0f, 1.0f, 0.0f}, {0.1f, 0.1f, 0.1f}));
        town::ThingDef block = Def("block", town::Verb::Open, {70.0f, 1.0f, 0.0f}, "", "OPEN.");
        block.after = "gate";
        block.boxes.push_back(Box(0, 3, {70.0f, 1.0f, 3.0f}, {1.0f, 1.0f, 0.5f}));
        tl.things.push_back(gate);
        tl.things.push_back(late);
        tl.things.push_back(block);
        town::Things t4;
        t4.Init(tl);
        town::Moments m4;
        town::Traces tr4;
        const Vec3 atLate{60.0f, 0.0f, 0.5f};
        const Vec3 b4[3] = {{60.0f, 0.35f, 0.5f}, {60.0f, 0.95f, 0.5f}, {60.0f, 1.55f, 0.5f}};
        CHECK(!t4.Exists(1) && !t4.Exists(2) && t4.Exists(0) && t4.Reachable(atLate, 0) == -1);
        CHECK(t4.Use(atLate, b4, 3, 0.35f, 0, m4, tr4) == TR::Nothing && !t4.IsRead(1));
        dl::scene::SceneObject o4[16] = {};
        CHECK(t4.AddDraw(o4, 0, 16, tr4) == 3); // the gate (one box in two moments) and its handle: not the late thing
        t4.ApplyTo(m4);
        Vec3 c{70.0f, 1.0f, 3.7f}; // 0.2 m from the face of the block
        CHECK(m4.PushOut(c, 0.3f, 0) == 0.0f); // the block of the late thing is not solid yet
        const Vec3 atGate{50.0f, 0.0f, 0.5f};
        CHECK(t4.Use(atGate, b4, 3, 0.35f, 0, m4, tr4) == TR::Opened && t4.Exists(1) && t4.Exists(2));
        CHECK(t4.Reachable(atLate, 0) == 1 && t4.Use(atLate, b4, 3, 0.35f, 0, m4, tr4) == TR::Read);
        CHECK(t4.IsRead(1) && !t4.IsRead(0) && t4.LastRead() == "Q2" && t4.Text() == "LATE.");
        c = {70.0f, 1.0f, 3.7f};
        CHECK(m4.PushOut(c, 0.3f, 0) > 0.0f); // now it is solid
        t4.Reset(m4, tr4);
        CHECK(!t4.Exists(1) && !t4.IsRead(1) && t4.LastRead().empty()); // a restart: not read, not there
    }
    // a paper and a mark are seen, never solid: the body walks through where the boxes are
    {
        town::TownData tp;
        tp.materials.push_back(town::Material{});
        town::ThingDef note = Def("note", town::Verb::Take, {80.0f, 1.0f, 0.0f}, "note", "A NOTE.");
        note.boxes.push_back(Box(0, 3, {80.0f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));
        town::ThingDef sign = Def("sign", town::Verb::Read, {85.0f, 1.0f, 0.0f}, "Q1", "A SIGN.");
        sign.boxes.push_back(Box(0, 3, {85.0f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));
        tp.things.push_back(note);
        tp.things.push_back(sign);
        town::Things t5;
        t5.Init(tp);
        town::Moments m5;
        t5.ApplyTo(m5);
        Vec3 c{80.0f, 0.5f, 0.7f}; // 0.2 m from the face of the box of the note
        Vec3 d{85.0f, 0.5f, 0.7f};
        CHECK(m5.PushOut(c, 0.3f, 0) == 0.0f && m5.PushOut(d, 0.3f, 1) == 0.0f);
        dl::scene::SceneObject o5[8] = {};
        CHECK(t5.AddDraw(o5, 0, 8, traces) >= 4); // but they are drawn
    }
    // a mark has no gold handle; a person who still wants his paper has none either
    things.Reset(moments, traces);
    n = things.AddDraw(drawn, 0, 64, traces);
    int gold = 0;
    for (int i = 0; i < n; ++i)
    {
        gold += drawn[i].layerMask == dl::scene::kLayerA && drawn[i].glow >= 1.0f ? 1 : 0;
    }
    CHECK(gold == 3); // the door, the paper and the knife
    use(atPaper, 0);
    n = things.AddDraw(drawn, 0, 64, traces);
    gold = 0;
    for (int i = 0; i < n; ++i)
    {
        gold += drawn[i].layerMask == dl::scene::kLayerA && drawn[i].glow >= 1.0f ? 1 : 0;
    }
    CHECK(gold == 3); // the door and the knife, and now the keeper: he has what he wants given
}

// ---- the town with its things

bool g_showWay = false; ///< test_things way: print the way that Reaches found (to see where a closed place is open)

struct World
{
    town::TriMesh a;
    town::TriMesh b;
    town::Moments moments;
    town::Things things;
    town::Traces traces;
    float radius = 0.35f;

    explicit World(const town::TownData& t) : a(t.BuildMesh(0)), b(t.BuildMesh(1)), moments(&a, &b)
    {
        moments.SetGrips(&t.grips);
        things.Init(t);
        things.ApplyTo(moments);
        radius = Player().GetSettings().radius;
    }
    World(const World&) = delete;
    World& operator=(const World&) = delete;

    int Find(const char* name) const
    {
        const town::TownData& t = Town();
        for (std::size_t i = 0; i < t.things.size(); ++i)
        {
            if (t.things[i].name == name)
            {
                return static_cast<int>(i);
            }
        }
        return -1;
    }
    /// E at the handle of the thing, standing there in A.
    TR UseAt(const char* name, int layer = 0)
    {
        const town::ThingDef& d = Town().things[static_cast<std::size_t>(Find(name))];
        const Vec3 feet{d.handle.x, d.handle.y - 1.0f, d.handle.z};
        const Vec3 none[1] = {{0.0f, -100.0f, 0.0f}};
        return things.Use(feet, none, 1, radius, layer, moments, traces);
    }

    bool Fits(const Vec3& feet, int layer) const
    {
        for (int i = 0; i < 3; ++i)
        {
            Vec3 c{feet.x, feet.y + radius + 0.02f + 0.6f * static_cast<float>(i), feet.z};
            if (moments.PushOut(c, radius - 0.03f, layer) > 0.005f)
            {
                return false;
            }
        }
        return !Town().Submerged(feet, layer);
    }

    /// Every place the body walks to from `from` in `layer` inside the box [x0, x1] x [z0, z1]: a step up of at
    /// most 1.2 m (the jump of the main path), any drop that lands; cells of 0.5 m. True when it comes within 1 m of
    /// `to`.
    bool Reaches(const Vec3& from, const Vec3& to, int layer, float x0, float x1, float z0, float z1) const
    {
        const town::TriMesh& mesh = layer == 0 ? a : b;
        const float cell = 0.5f;
        const int nx = static_cast<int>((x1 - x0) / cell) + 1;
        const int nz = static_cast<int>((z1 - z0) / cell) + 1;
        struct Node
        {
            int i, j;
            float y;
            int parent; ///< the index in `all` of the cell it was reached from (-1 for the start), for the report of a way found where none should be
        };
        std::unordered_map<long long, std::vector<float>> seen;
        std::vector<Node> open;
        std::vector<Node> all;
        int current = -1;
        const auto visit = [&](int i, int j, float y)
        {
            if (i < 0 || j < 0 || i >= nx || j >= nz)
            {
                return;
            }
            std::vector<float>& ys = seen[static_cast<long long>(i) * 100000 + j];
            for (float s : ys)
            {
                if (std::fabs(s - y) < 0.4f)
                {
                    return;
                }
            }
            ys.push_back(y);
            all.push_back({i, j, y, current});
            open.push_back({i, j, y, static_cast<int>(all.size()) - 1});
        };
        float y0 = 0.0f;
        if (!mesh.HighestBelow(from.x, from.z, from.y + 0.5f, from.y - 2.0f, y0))
        {
            return false;
        }
        visit(static_cast<int>((from.x - x0) / cell), static_cast<int>((from.z - z0) / cell), y0);
        while (!open.empty())
        {
            const Node n = open.back();
            open.pop_back();
            current = n.parent;
            const float x = x0 + static_cast<float>(n.i) * cell;
            const float z = z0 + static_cast<float>(n.j) * cell;
            if (std::fabs(x - to.x) < 1.0f && std::fabs(z - to.z) < 1.0f && std::fabs(n.y - to.y) < 2.0f)
            {
                if (g_showWay)
                {
                    std::vector<Node> way;
                    for (int k = n.parent; k >= 0; k = all[static_cast<std::size_t>(k)].parent)
                    {
                        way.push_back(all[static_cast<std::size_t>(k)]);
                    }
                    std::reverse(way.begin(), way.end());
                    for (std::size_t q = 0; q < way.size(); q += 8)
                    {
                        std::printf("      way %.1f %.1f %.1f\n", static_cast<double>(x0 + static_cast<float>(way[q].i) * cell), static_cast<double>(way[q].y), static_cast<double>(z0 + static_cast<float>(way[q].j) * cell));
                    }
                }
                return true;
            }
            const int di[4] = {1, -1, 0, 0};
            const int dj[4] = {0, 0, 1, -1};
            for (int k = 0; k < 4; ++k)
            {
                const float nx2 = x + static_cast<float>(di[k]) * cell;
                const float nz2 = z + static_cast<float>(dj[k]) * cell;
                float y = 0.0f;
                if (!mesh.HighestBelow(nx2, nz2, n.y + 1.2f, n.y - 12.0f, y) || y < Town().sea - 3.0f)
                {
                    continue;
                }
                // the way between: the body fits halfway at the higher of the two floors, and where it lands
                const Vec3 mid{(x + nx2) * 0.5f, std::max(n.y, y) + 0.05f, (z + nz2) * 0.5f};
                if (!Fits(mid, layer) || !Fits({nx2, y + 0.05f, nz2}, layer))
                {
                    continue;
                }
                visit(n.i + di[k], n.j + dj[k], y);
            }
        }
        return false;
    }
};


void TestData()
{
    const town::TownData& t = Town();
    CHECK(t.startLayer == 1); // the present
    CHECK(t.things.size() == 40); // the boatman of the first minute, the eight of the first question, the marks and the lines of the table of finds (tools/map/island/finds.py), the second question, the third question and the fourth
    struct Want
    {
        const char* name;
        town::Verb verb;
        const char* item;
        const char* after;
    };
    const Want want[] = {{"crate", town::Verb::Push, "", ""},
                         {"crew list", town::Verb::Take, "crew list", ""},
                         {"sea gate", town::Verb::Give, "crew list", ""},
                         {"lock keeper's diary", town::Verb::Read, "Q1", "papers box"}, // there while his box stands in B (P3)
                         {"office copy", town::Verb::Read, "Q1", ""},
                         {"carving", town::Verb::Read, "Q1", ""},
                         {"mira letter", town::Verb::Read, "Q1", ""},
                         {"alba's log", town::Verb::Read, "Q4", "sea gate"}, // the log is there after the gate is opened
                         {"name board", town::Verb::Read, "Q1", ""},
                         {"order book", town::Verb::Read, "Q1", ""},
                         {"chalk 1", town::Verb::Read, "Q4", ""},
                         {"prop stub", town::Verb::Read, "Q2", ""},
                         {"hall arch", town::Verb::Read, "Q2", ""},
                         {"chalk 2", town::Verb::Read, "Q4", ""},
                         {"mason wall", town::Verb::Read, "Q2", ""},
                         {"mason", town::Verb::Read, "Q2", ""},
                         {"lintel block", town::Verb::Push, "", ""},
                         {"apple crate", town::Verb::Push, "", ""},
                         {"olive words", town::Verb::Read, "Q1", "olive pot"}, // there while her olive stands (P2)
                         {"bell rope", town::Verb::Take, "bell rope", ""},
                         {"bell wheel", town::Verb::Give, "bell rope", ""},
                         {"steps note", town::Verb::Read, "Q3", ""},
                         {"tarred rope", town::Verb::Read, "Q3", ""},
                         {"ringer", town::Verb::Read, "Q3", ""},
                         {"crypt names", town::Verb::Read, "Q3", ""},
                         {"child's lantern", town::Verb::Read, "Q4", ""},
                         {"keeper's log", town::Verb::Read, "Q4", ""},
                         {"chalk map", town::Verb::Read, "Q4", ""},
                         {"crawl space", town::Verb::Read, "Q4", ""},
                         {"chalk 3", town::Verb::Read, "Q4", ""},
                         {"chalk 4", town::Verb::Read, "Q4", ""},
                         {"chalk 5", town::Verb::Read, "Q4", ""}};
    for (const Want& w : want)
    {
        const town::ThingDef* d = nullptr;
        for (const town::ThingDef& u : t.things)
        {
            d = u.name == w.name ? &u : d;
        }
        CHECK(d != nullptr && d->verb == w.verb && d->item == w.item && d->after == w.after && !d->text.empty());
    }
    World w(t);
    const int g = w.Find("sea gate");
    CHECK(g >= 0);
    int kinds = 0;
    for (const town::ThingBox& b : t.things[static_cast<std::size_t>(g)].boxes)
    {
        for (int layer = 0; layer < 2; ++layer)
        {
            kinds |= (b.worlds & (1u << layer)) != 0u ? 1 << (b.state * 2 + layer) : 0;
        }
    }
    CHECK(kinds == 15); // shut and open, in A and in B
    unsigned char head[12] = {'D', 'L', 'T', 'O', 'W', 'N', 0, 0, 7, 0, 0, 0}; // the version before this one
    town::TownData old;
    std::string error;
    CHECK(!old.Parse(head, sizeof(head), error) && error.find("version") != std::string::npos);
}

Vec3 OnFloor(const World& w, Vec3 p, int layer)
{
    float y = 0.0f;
    (layer == 0 ? w.a : w.b).HighestBelow(p.x, p.z, p.y + 3.0f, p.y - 4.0f, y);
    p.y = y;
    return p;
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

/// The curve of the quay (tools/map/island/terrain.py quay_face): the y of its front edge at x, and a line 3.3 m behind it, the middle of the quay.
float QuayFace(float x)
{
    return -26.0f - 0.0035f * (x - 11.0f) * (x - 11.0f);
}
float QuayMid(float x)
{
    return QuayFace(x) + 3.3f;
}

void TestHeap()
{
    const town::TownData& t = Town();
    World w(t);
    const Vec3 start = OnFloor(w, t.spawn, 1);
    const Vec3 gate = OnFloor(w, PlaceOf("the sea gate"), 0);
    const float x0 = -30.0f, x1 = 50.0f, z0 = -37.0f, z1 = -9.0f; // the pier, the quay, the strip by the gate and the lane over it
    // T1: the heap shuts the quay in B and not in A
    CHECK(!w.Reaches(start, gate, 1, x0, x1, z0, z1));
    CHECK(w.Reaches(start, gate, 0, x0, x1, z0, z1));
    // the quay east of the heap is the same in both moments
    CHECK(w.Reaches(start, OnFloor(w, {-3.0f, 1.0f, QuayMid(-3.0f)}, 1), 1, x0, x1, z0, z1));
}

bool ShoveToGoal(World& w, std::size_t i, float* seconds = nullptr);

void TestCrate()
{
    const town::TownData& t = Town();
    World w(t);
    const int c = w.Find("crate");
    CHECK(c >= 0);
    const town::ThingDef& d = t.things[static_cast<std::size_t>(c)];
    const town::ThingBox* a0 = nullptr;
    const town::ThingBox* a1 = nullptr;
    const town::ThingBox* b0 = nullptr;
    const town::ThingBox* b1 = nullptr;
    for (const town::ThingBox& b : d.boxes)
    {
        a0 = b.state == 0 && (b.worlds & 1u) != 0u ? &b : a0;
        a1 = b.state == 1 && (b.worlds & 1u) != 0u ? &b : a1;
        b0 = b.state == 0 && (b.worlds & 2u) != 0u ? &b : b0;
        b1 = b.state == 1 && (b.worlds & 2u) != 0u ? &b : b1;
    }
    CHECK(a0 != nullptr && a1 != nullptr && b0 != nullptr && b1 != nullptr);
    if (a0 == nullptr || a1 == nullptr || b0 == nullptr || b1 == nullptr)
    {
        return;
    }
    // the stone of B is 1.2 m high at the head of the cradle and, once the crate is pushed, where the crate was pushed to (in A and in B alike)
    CHECK(std::fabs(b1->half.y * 2.0f - 1.2f) < 0.01f && std::fabs(b0->half.y * 2.0f - 1.2f) < 0.01f);
    CHECK(b1->centre.x < b0->centre.x - 1.0f && std::fabs(a1->centre.x - b1->centre.x) < 0.01f && std::fabs(a0->centre.x - b0->centre.x) < 0.01f);
    const auto solid = [&](const town::ThingBox& b, int layer) // a ball just over the top of the box
    {
        Vec3 c2{b.centre.x, b.centre.y + b.half.y + 0.1f, b.centre.z};
        return w.moments.PushOut(c2, 0.2f, layer) > 0.05f;
    };
    CHECK(solid(*b0, 1) && !solid(*b1, 1)); // B before the push: the stone at the head, not at the foot of the door
    CHECK(w.UseAt("crate") == TR::Grip);    // E grips it; it is pushed by hand along the quay to the stop
    CHECK(ShoveToGoal(w, static_cast<std::size_t>(c)));
    CHECK(!solid(*b0, 1) && solid(*b1, 1) && !solid(*a0, 0) && solid(*a1, 0)); // after: the crate and the stone have moved
}

/// Pushes thing `i` by hand to its goal: on the axis of its first box with the most still to go the body grips the face behind it (set down
/// there, as the player walks round) and pushes, a frame at a time, until that axis is done or it settles onto its goal; then the other axis.
/// True when it is open at the end; `seconds` is how long the pushing took.
bool ShoveToGoal(World& w, std::size_t i, float* seconds)
{
    const town::Body body = town::BodyOf(Player());
    town::Shove shove;
    int frames = 0;
    for (int leg = 0; leg < 4 && !w.things.Open(i); ++leg)
    {
        const town::ThingBox m = w.things.Mover(i);
        const float c = std::cos(m.yaw);
        const float s = std::sin(m.yaw);
        const Vec3 g = w.things.Goal(i);
        const Vec3 o = w.things.Offset(i);
        const float gu = (g.x - o.x) * c + (g.z - o.z) * s; // still to go, on the box's axes
        const float gv = -(g.x - o.x) * s + (g.z - o.z) * c;
        const int axis = std::fabs(gu) >= std::fabs(gv) ? 0 : 1;
        const float go = axis == 0 ? gu : gv;
        const float su = axis == 0 ? (go > 0.0f ? -1.0f : 1.0f) : 0.0f; // the face behind it, away from the goal
        const float sv = axis == 1 ? (go > 0.0f ? -1.0f : 1.0f) : 0.0f;
        const float out = (su != 0.0f ? m.half.x : m.half.z) + 0.6f;
        const Vec3 feet{m.centre.x + out * (su * c - sv * s), m.centre.y - m.half.y, m.centre.z + out * (su * s + sv * c)};
        Vec3 at{};
        if (!shove.Take(static_cast<int>(i), w.things, w.moments, body, feet, at))
        {
            std::printf("  %s: no room at the face behind it (leg %d)\n", Town().things[i].name.c_str(), leg);
            return false;
        }
        Vec3 f = at;
        int stuck = 0;
        for (int frame = 0; frame < 3000 && !w.things.Open(i); ++frame, ++frames)
        {
            const town::Shove::Out r = shove.Update(kDt, shove.Axis(), w.things, w.moments, w.traces, body, f);
            f = r.feet;
            const Vec3 o2 = w.things.Offset(i);
            const float left = axis == 0 ? (g.x - o2.x) * c + (g.z - o2.z) * s : -(g.x - o2.x) * s + (g.z - o2.z) * c;
            if (!shove.Settling() && left * go <= 0.0f)
            {
                break; // this axis is done
            }
            stuck = r.moved ? 0 : stuck + 1;
            if (stuck > 5)
            {
                std::printf("  %s: stopped %.2f m short (leg %d): offset %.2f %.2f %.2f, body at %.2f %.2f %.2f\n", Town().things[i].name.c_str(),
                            std::fabs(left), leg, o2.x, o2.y, o2.z, f.x, f.y, f.z);
                return false;
            }
        }
        shove.Drop();
    }
    if (seconds != nullptr)
    {
        *seconds = static_cast<float>(frames) * kDt;
    }
    return w.things.Open(i);
}

/// The rules of a thing to push, on a floor of its own: gripped in A only; the stone of B goes with the crate of A; it gathers speed; pushed
/// near its goal it settles onto it and is open, slid off it shut; it stops flush at a wall, before a tread and at an edge; pulled out of a
/// corner it was pushed into, but not with the body's back to a wall.
void TestShoveRules()
{
    town::TownData t;
    town::Material mat;
    t.materials.push_back(mat);
    town::ThingDef crate = Def("crate", town::Verb::Push, {0.0f, 1.0f, 0.0f}, "", "IT IS THERE.");
    crate.boxes.push_back(Box(0, 1, {0.0f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));        // the crate of A ...
    crate.boxes.push_back(Box(0, 2, {0.0f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));        // ... the stone of B under it
    crate.boxes.push_back(Box(1, 1, {1.5f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));        // its goal, 1.5 m east
    crate.boxes.push_back(Box(1, 2, {1.5f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));
    t.things.push_back(crate);
    town::TriMesh a;
    town::TriMesh b;
    for (town::TriMesh* m : {&a, &b})
    {
        m->Add({-3.0f, 0.0f, -20.0f}, {-3.0f, 0.0f, 20.0f}, {20.0f, 0.0f, 20.0f}); // a floor, facing up, its edge at x -3
        m->Add({-3.0f, 0.0f, -20.0f}, {20.0f, 0.0f, 20.0f}, {20.0f, 0.0f, -20.0f});
        town::Things::AddBoxTo(*m, Box(0, 3, {3.1f, 1.0f, 0.0f}, {0.3f, 1.0f, 3.0f}));    // a wall east of the goal: its face at x 2.8
        town::Things::AddBoxTo(*m, Box(0, 3, {0.0f, 0.1f, 2.0f}, {0.5f, 0.1f, 0.5f}));    // a tread, 0.2 m, north of the start
        m->Build();
    }
    town::Moments moments(&a, &b);
    town::Things things;
    town::Traces traces;
    things.Init(t);
    things.ApplyTo(moments);
    const Vec3 none[1] = {{0.0f, -100.0f, 0.0f}};
    CHECK(things.Use({0.0f, 0.0f, -1.0f}, none, 1, 0.35f, 0, moments, traces) == TR::Grip); // E grips, it does not move it
    CHECK(things.Use({0.0f, 0.0f, -1.0f}, none, 1, 0.35f, 1, moments, traces) == TR::Nothing); // in B there is no handle to it
    Vec3 to{};
    CHECK(things.Slide(0, {0.5f, 0.0f, 0.0f}, moments, to) && std::fabs(to.x - 0.5f) < 1.0e-4f && std::fabs(to.y) < 0.01f);
    CHECK(!things.MoveTo(0, to, moments, traces) && !things.Open(0));
    const auto solidAt = [&](float x, float z, int layer) // a ball just over the top of a crate at (x, z)
    {
        Vec3 c{x, 1.1f, z};
        return moments.PushOut(c, 0.2f, layer) > 0.05f;
    };
    CHECK(solidAt(0.5f, 0.0f, 0) && solidAt(0.5f, 0.0f, 1) && !solidAt(-0.3f, 0.0f, 1)); // the stone of B went with it
    CHECK(!things.Slide(0, {0.0f, 0.0f, 1.2f}, moments, to));  // into the tread: refused
    CHECK(!things.Slide(0, {-3.2f, 0.0f, 0.0f}, moments, to)); // over the edge: refused
    // the hands: grip from the west and push: it gathers speed, settles onto its goal and is open
    things.Reset(moments, traces);
    town::Shove shove;
    const town::Body body = town::BodyOf(Player());
    Vec3 at{};
    CHECK(shove.Take(0, things, moments, body, {-1.2f, 0.0f, 0.1f}, at) && std::fabs(at.z) < 1.0e-4f && at.x < -0.5f);
    CHECK(std::fabs(shove.Axis().x - 1.0f) < 1.0e-4f);
    Vec3 f = at;
    f = shove.Update(kDt, {1.0f, 0.0f, 0.0f}, things, moments, traces, body, f).feet;
    CHECK(shove.Speed() > 0.0f && shove.Speed() < town::Shove::kPushSpeed * 0.2f); // a heavy thing starts slowly
    bool opened = false;
    for (int frame = 0; frame < 300 && !things.Open(0); ++frame)
    {
        const town::Shove::Out r = shove.Update(kDt, {1.0f, 0.0f, 0.0f}, things, moments, traces, body, f);
        f = r.feet;
        opened = opened || r.opened;
    }
    CHECK(opened && things.Open(0) && std::fabs(things.Offset(0).x - 1.5f) < 1.0e-4f);
    CHECK(std::fabs(f.x - (at.x + 1.5f)) < 0.02f); // the body went with it (the thing's last centimetre onto its goal is a snap)
    // on past it to the wall: shut, flush against the wall, and no further
    for (int frame = 0; frame < 300; ++frame)
    {
        f = shove.Update(kDt, {1.0f, 0.0f, 0.0f}, things, moments, traces, body, f).feet;
    }
    CHECK(!things.Open(0) && things.Offset(0).x > 2.25f && things.Offset(0).x <= 2.32f);
    // a pull out of the corner: on the way in it settles onto its goal again; pulled on, it is shut and goes where it is pulled
    for (int frame = 0; frame < 120 && !things.Open(0); ++frame)
    {
        f = shove.Update(kDt, {-1.0f, 0.0f, 0.0f}, things, moments, traces, body, f).feet;
    }
    CHECK(things.Open(0));
    for (int frame = 0; frame < 60; ++frame)
    {
        f = shove.Update(kDt, {-1.0f, 0.0f, 0.0f}, things, moments, traces, body, f).feet;
    }
    CHECK(!things.Open(0) && things.Offset(0).x < 1.2f);
    shove.Drop();
    // north into the tread: it stops before it, on its own floor
    things.Reset(moments, traces);
    CHECK(shove.Take(0, things, moments, body, {0.0f, 0.0f, -1.2f}, at) && std::fabs(shove.Axis().z - 1.0f) < 1.0e-4f);
    f = at;
    for (int frame = 0; frame < 300; ++frame)
    {
        f = shove.Update(kDt, {0.0f, 0.0f, 1.0f}, things, moments, traces, body, f).feet;
    }
    CHECK(things.Offset(0).z > 0.9f && things.Offset(0).z <= 1.02f && std::fabs(things.Offset(0).y) < 0.01f);
    shove.Drop();
    // west to the edge: it stops with its corners still on the floor
    things.Reset(moments, traces);
    CHECK(shove.Take(0, things, moments, body, {1.2f, 0.0f, 0.0f}, at) && std::fabs(shove.Axis().x + 1.0f) < 1.0e-4f); // from the east
    f = at;
    for (int frame = 0; frame < 600; ++frame)
    {
        f = shove.Update(kDt, {-1.0f, 0.0f, 0.0f}, things, moments, traces, body, f).feet;
    }
    CHECK(things.Offset(0).x > -2.6f && things.Offset(0).x < -2.4f);
    shove.Drop();
    // any way: sideways it goes at the side's speed, the body with it, still facing the thing
    things.Reset(moments, traces);
    CHECK(shove.Take(0, things, moments, body, {-1.2f, 0.0f, 0.0f}, at));
    f = at;
    for (int frame = 0; frame < 60; ++frame)
    {
        f = shove.Update(kDt, {0.0f, 0.0f, 1.0f}, things, moments, traces, body, f).feet;
    }
    CHECK(things.Offset(0).z > 0.7f && things.Offset(0).z < town::Shove::kSideSpeed + 0.01f && std::fabs(things.Offset(0).x) < 1.0e-3f);
    CHECK(std::fabs(f.z - things.Offset(0).z) < 1.0e-3f && std::fabs(shove.Axis().x - 1.0f) < 1.0e-4f);
    CHECK(town::Shove::SpeedToward({1.0f, 0.0f, 0.0f}, {1.0f, 0.0f, 0.0f}) > town::Shove::SpeedToward({-1.0f, 0.0f, 0.0f}, {1.0f, 0.0f, 0.0f}));
    shove.Drop();
    // at a slant into the wall: it comes up against it and goes on along it
    things.Reset(moments, traces);
    CHECK(shove.Take(0, things, moments, body, {-1.2f, 0.0f, 0.0f}, at));
    f = at;
    for (int frame = 0; frame < 240; ++frame)
    {
        f = shove.Update(kDt, {0.7071f, 0.0f, 0.7071f}, things, moments, traces, body, f).feet;
    }
    CHECK(things.Offset(0).x > 2.25f && things.Offset(0).x <= 2.32f && things.Offset(0).z > 2.4f);
    shove.Drop();
    // a pull with the body's back to a wall is refused
    things.Reset(moments, traces);
    CHECK(shove.Take(0, things, moments, body, {1.2f, 0.0f, 0.0f}, at));
    town::TriMesh wa;
    wa.Add({-20.0f, 0.0f, -20.0f}, {-20.0f, 0.0f, 20.0f}, {20.0f, 0.0f, 20.0f});
    wa.Add({-20.0f, 0.0f, -20.0f}, {20.0f, 0.0f, 20.0f}, {20.0f, 0.0f, -20.0f});
    town::Things::AddBoxTo(wa, Box(0, 3, {at.x + body.radius + 0.16f, 1.0f, 0.0f}, {0.15f, 1.0f, 2.0f})); // a wall at the body's back, 1 cm off it
    wa.Build();
    town::Moments walled(&wa, &b);
    things.ApplyTo(walled);
    f = at;
    for (int frame = 0; frame < 60; ++frame)
    {
        f = shove.Update(kDt, {1.0f, 0.0f, 0.0f}, things, walled, traces, body, f).feet; // east is away from the crate: a pull
    }
    CHECK(std::fabs(things.Offset(0).x) < 0.13f && std::fabs(f.x - at.x) < 0.13f); // the body's balls may be nudged kNudge into the wall, no more
}

/// The things to push of the town reach their goals by hand: the crate of T2 along the quay, the mason's block and the crate of apples
/// from the square up the stall stair under the lintel (Q2), each in its own world.
void TestPushedHome()
{
    for (const char* name : {"crate", "lintel block", "apple crate"})
    {
        World w(Town());
        const int i = w.Find(name);
        CHECK(i >= 0);
        float seconds = 0.0f;
        const bool home = i >= 0 && ShoveToGoal(w, static_cast<std::size_t>(i), &seconds);
        CHECK(home);
        std::printf("%s pushed home in %.1f s\n", name, seconds);
    }
}

struct Run
{
    World world;
    Player body;
    int layer = 0;

    explicit Run(const town::TownData& t) : world(t)
    {
        body.SetTown(&world.moments);
    }
    void PlaceAt(const Vec3& feet)
    {
        body.SetSpawn(feet);
        body.Respawn();
        for (int i = 0; i < 30; ++i)
        {
            body.Update({}, {0.0f, 0.0f, 1.0f}, layer, kDt);
        }
    }
    /// Walks toward (x, z) the way a player steers: when the way straight at the target makes no headway for 0.4 s, the walker bends away
    /// from it by an angle (to one side for 0.5 s, then to the other, with wider and then smaller angles) and tries again. True when it gets there.
    bool WalkTo(float x, float z, float within = 0.5f)
    {
        constexpr float kBends[6] = {0.5f, -0.5f, 1.0f, -1.0f, 1.6f, -1.6f};
        float bestD = 1.0e9f;
        float sinceBetter = 0.0f;
        float bend = 0.0f;
        float bendLeft = 0.0f;
        int tries = 0;
        for (int i = 0; i < 60 * 40; ++i)
        {
            const float dx = x - body.Feet().x;
            const float dz = z - body.Feet().z;
            const float d = std::sqrt(dx * dx + dz * dz);
            if (d < within)
            {
                return true;
            }
            if (d < bestD - 0.05f)
            {
                bestD = d;
                sinceBetter = 0.0f;
            }
            else if (bendLeft <= 0.0f && (sinceBetter += kDt) > (tries < 6 ? 0.4f : 1.5f))
            {
                if (tries >= 6)
                {
                    return false;
                }
                bend = kBends[tries++];
                bendLeft = 0.5f;
                sinceBetter = 0.0f;
            }
            if (bendLeft > 0.0f)
            {
                bendLeft -= kDt;
                if (bendLeft <= 0.0f)
                {
                    bend = 0.0f;
                    sinceBetter = 0.0f;
                }
            }
            const float cb = std::cos(bend);
            const float sb = std::sin(bend);
            Player::Input in;
            in.moveForward = 1.0f;
            body.Update(in, {(cb * dx - sb * dz) / d, 0.0f, (sb * dx + cb * dz) / d}, layer, kDt);
        }
        return false;
    }
    /// Walks into the wall beyond (x, z) for `seconds` (a clamber happens by itself; `jump`: the jump is pressed in the first frame, which a grip
    /// needs); returns the height of the solid feet at the end.
    float PushOn(float x, float z, float seconds, bool jump = false)
    {
        for (int i = 0; i < static_cast<int>(seconds / kDt); ++i)
        {
            const float dx = x - body.Feet().x;
            const float dz = z - body.Feet().z;
            const float d = std::max(0.01f, std::sqrt(dx * dx + dz * dz));
            Player::Input in;
            in.moveForward = 1.0f;
            in.jumpPressed = jump && i == 0;
            body.Update(in, {dx / d, 0.0f, dz / d}, layer, kDt);
        }
        return body.SolidFeet().y;
    }
    TR Use()
    {
        const Vec3 balls[3] = {body.Ball(0), body.Ball(1), body.Ball(2)};
        return world.things.Use(body.Feet(), balls, 3, world.radius, layer, world.moments, world.traces);
    }
    bool Fits(int other) const
    {
        for (int i = 0; i < 3; ++i)
        {
            Vec3 c = body.Ball(i);
            if (world.moments.PushOut(c, world.radius - 0.03f, other) > 0.005f)
            {
                return false;
            }
        }
        return true;
    }
};

const town::ThingBox* BoxOf(const town::ThingDef& d, int state, int layer)
{
    for (const town::ThingBox& b : d.boxes)
    {
        if (b.state == state && (b.worlds & (1u << layer)) != 0u)
        {
            return &b;
        }
    }
    return nullptr;
}

/// The harbour office (tools/map/island/spec.py OFFICE): its south wall is on the back edge of the quay at z -19.6; the door of the ground floor is at x -2.4 to -1.0 and the
/// upper door at x 4.4 to 5.6, on a landing 1.3 m deep whose top (the sill, the floor of the upper room) is 4.0 m over the quay; the desk stands inside, near x 0.4.
constexpr float kOfficeZ = -19.6f;
constexpr float kDoorX = -1.7f;
constexpr float kUpperX = 5.0f;
constexpr float kUpperY = 5.0f; // the floor of the upper room and of the landing (the quay is 1.0)

/// The body walks along the quay to x (from the pier or from where it stands on the quay).
bool AlongQuay(Run& r, float x)
{
    return r.WalkTo(9.2f, -26.0f) && r.WalkTo(9.0f, QuayMid(9.0f)) && r.WalkTo(x, QuayMid(x));
}

/// The body walks to the foot of the desk of the harbour office through its door, in A.
bool ToDesk(Run& r)
{
    return AlongQuay(r, kDoorX) && r.WalkTo(kDoorX, kOfficeZ - 1.2f) && r.WalkTo(kDoorX, kOfficeZ + 0.8f) && r.WalkTo(0.4f, kOfficeZ + 1.0f, 0.3f);
}

/// ... and along the quay to the lock keeper at the gate, on the west end of the quay (`fromOffice`: out of the door first).
bool ToKeeper(Run& r, bool fromOffice)
{
    return (!fromOffice || (r.WalkTo(kDoorX, kOfficeZ + 0.8f) && r.WalkTo(kDoorX, kOfficeZ - 1.2f))) && AlongQuay(r, 0.0f) && r.WalkTo(-10.0f, QuayMid(-10.0f)) &&
           r.WalkTo(-18.0f, QuayMid(-18.0f)) && r.WalkTo(-21.6f, -25.6f, 0.3f);
}

void TestQ1()
{
    const town::TownData& t = Town();
    Run r(t);
    r.layer = 0;
    r.PlaceAt(t.spawn);
    const town::ThingDef& gate = t.things[static_cast<std::size_t>(r.world.Find("sea gate"))];
    const town::ThingBox* mastBox = nullptr;
    const town::ThingBox* hullBox = nullptr;
    for (const town::ThingBox& b : gate.boxes)
    {
        mastBox = b.state == 0 && b.worlds == 2u && b.half.y > 3.0f ? &b : mastBox;
        hullBox = b.state == 1 && b.worlds == 2u && b.half.x > 3.0f ? &b : hullBox;
    }
    CHECK(mastBox != nullptr && hullBox != nullptr);
    if (mastBox == nullptr || hullBox == nullptr)
    {
        return;
    }
    const Vec3 mast{mastBox->centre.x + mastBox->half.x + 0.1f, 3.0f, mastBox->centre.z};                                  // beside the mast
    const Vec3 deck{hullBox->centre.x - 3.0f, hullBox->centre.y + hullBox->half.y + 0.1f, hullBox->centre.z};              // over the deck
    const auto solidAt = [&](Vec3 p, int layer) // a ball of 0.2 m at the point: pushed when there is a surface under or beside it
    {
        Vec3 c = p;
        return r.world.moments.PushOut(c, 0.2f, layer) > 0.01f;
    };
    CHECK(solidAt(mast, 1) && !solidAt(mast, 0) && !solidAt(deck, 1)); // B before: the mast of the Alba outside the gate, no deck
    const std::size_t log = static_cast<std::size_t>(r.world.Find("alba's log"));
    CHECK(!r.world.things.Exists(log)); // the log of the Alba is not there before her deck is
    // at the winch with empty hands: the lock keeper stops the body with his hand
    CHECK(ToKeeper(r, false));
    CHECK(r.Use() == TR::NeedsItem && !r.world.things.Open(static_cast<std::size_t>(r.world.Find("sea gate"))));
    CHECK(r.world.things.Text().find("ORDERS FROM ABOVE") != std::string::npos);
    // the crew list from the desk of the office (a take)
    CHECK(ToDesk(r)); // back along the quay and into the office
    CHECK(r.Use() == TR::Taken && r.world.things.Held() == "crew list");
    CHECK(ToKeeper(r, true));
    CHECK(r.Use() == TR::Given && r.world.things.Held().empty());
    CHECK(r.world.things.Open(static_cast<std::size_t>(r.world.Find("sea gate"))));
    // the gate is open in A and in B (rusted open), the Alba lies at her berth in B and the mast outside is gone
    CHECK(!solidAt(mast, 1) && solidAt(deck, 1) && !solidAt(deck, 0));
    const town::ThingBox& leaf = gate.boxes[0];
    Vec3 down{leaf.centre.x + leaf.half.x + 0.1f, 1.5f, leaf.centre.z}; // beside the place of the portcullis
    CHECK(!solidAt(down, 0) && !solidAt(down, 1));                      // the portcullis is raised over the arch in both
    CHECK(r.Fits(1));                                                   // the body stands where it was: it fits in B
    // the Alba's deck is a floor of B that the body walks onto from the quay, and her log is read there
    r.layer = 1;
    CHECK(r.WalkTo(hullBox->centre.x + 0.5f, QuayMid(hullBox->centre.x) - 3.0f) && r.WalkTo(hullBox->centre.x + 3.0f, hullBox->centre.z, 0.4f));
    CHECK(std::fabs(r.body.SolidFeet().y - 1.2f) < 0.1f);
    CHECK(r.world.things.Exists(log) && r.Use() == TR::Read && r.world.things.Text().find("ALBAS LOG") != std::string::npos);
    CHECK(r.world.things.IsRead(log) && r.world.things.LastRead() == "Q4");
}

void TestT2()
{
    const town::TownData& t = Town();
    const town::ThingDef& crate = t.things[0].name == "crate" ? t.things[0] : t.things[static_cast<std::size_t>(Run(t).world.Find("crate"))];
    const town::ThingBox* head = BoxOf(crate, 0, 1);
    const town::ThingBox* stop = BoxOf(crate, 1, 1);
    CHECK(head != nullptr && stop != nullptr);
    if (head == nullptr || stop == nullptr)
    {
        return;
    }
    const float hx = head->centre.x;
    const float sx = stop->centre.x;
    {
        Run r(t);
        r.layer = 0;
        r.PlaceAt(t.spawn);
        // in A: along the quay to the crate at the head of the cradle, in front of the office, and push it along the rails
        CHECK(AlongQuay(r, hx) && r.WalkTo(hx, head->centre.z - 1.0f, 0.3f));
        CHECK(r.Use() == TR::Grip && ShoveToGoal(r.world, static_cast<std::size_t>(r.world.Find("crate"))));
        // in A the crate stands in front of the landing, but the rail of A stands over its edge (and the grip is B's): a jump from the crate gets nowhere
        CHECK(r.WalkTo(sx, head->centre.z - 3.0f, 0.3f));
        CHECK(std::fabs(r.PushOn(sx, head->centre.z, 0.95f) - 2.2f) < 0.1f);
        CHECK(r.PushOn(sx, kOfficeZ + 2.0f, 2.0f, true) < 2.4f);
        // in B: the stone stands in front of the landing; from the quay the body clambers onto it, jumps, catches the marked edge of the landing,
        // and walks in at the upper door
        r.layer = 1;
        CHECK(r.Fits(1));
        CHECK(r.WalkTo(sx, head->centre.z - 3.0f, 0.3f)); // a run at the stone: the clamber needs the speed of a walk into the ledge
        const float onStone = r.PushOn(sx, head->centre.z, 0.95f); // onto the stone and no further
        CHECK(std::fabs(onStone - 2.2f) < 0.1f); // on the stone, 1.2 m up, with no jump
        const float inRoom = r.PushOn(kUpperX, kOfficeZ + 2.0f, 2.5f, true);
        CHECK(std::fabs(inRoom - kUpperY) < 0.1f && r.body.SolidFeet().z > kOfficeZ + 0.2f); // over the edge, through the door, in the upper room
        // the copy of the crew list in the upper room is read in B
        const town::ThingDef& copy = t.things[static_cast<std::size_t>(r.world.Find("office copy"))];
        CHECK(r.WalkTo(copy.handle.x - 0.2f, copy.handle.z - 0.6f, 0.4f));
        CHECK(r.Use() == TR::Read && r.world.things.Text().find("OFFICE COPY") != std::string::npos);
    }
    {
        // without the push, in B: the stone is at the head of the cradle, and from it, or from the quay, nothing gets the body up to the door
        Run r(t);
        r.layer = 1;
        r.PlaceAt(t.spawn);
        CHECK(AlongQuay(r, hx) && r.WalkTo(hx, kOfficeZ - 3.0f, 0.3f));
        r.PushOn(hx, kOfficeZ + 1.0f, 1.6f);
        const float high = r.PushOn(sx, kOfficeZ + 0.5f, 2.5f);
        CHECK(high < 2.6f); // on the stone at most
        Run quay(t);
        quay.layer = 1;
        quay.PlaceAt(t.spawn);
        CHECK(AlongQuay(quay, kUpperX) && quay.WalkTo(kUpperX, kOfficeZ - 2.0f, 0.4f));
        CHECK(quay.PushOn(kUpperX, kOfficeZ + 1.0f, 2.5f, true) < 1.5f); // the edge of the landing is 4.0 m over the quay: past the reach of a grip
    }
}

void TestLedgerAgrees()
{
    namespace lg = dl::ledger;
    const town::TownData& t = Town();
    World w(t);
    // the crate of A: its box rots and its stone stays, as high as the crate was (the stone is the box of B)
    const town::ThingDef& crate = t.things[static_cast<std::size_t>(w.Find("crate"))];
    const lg::Outcome heap = lg::Age(lg::DefaultTable(), lg::Subject{lg::Stuff::BallastCrate, 1.2f}, 0);
    const town::ThingBox* stone = BoxOf(crate, 1, 1);
    CHECK(heap.becomes == lg::Becomes::Heap && stone != nullptr && std::fabs(stone->half.y * 2.0f - heap.height) < 0.01f);
    // an iron gate shut in A is shut in B, one opened in A is open in B (rust)
    const town::ThingDef& gate = t.things[static_cast<std::size_t>(w.Find("sea gate"))];
    CHECK(lg::Age(lg::DefaultTable(), lg::Subject{lg::Stuff::IronShut, 0.0f}, 0).becomes == lg::Becomes::StuckShut && BoxOf(gate, 0, 1) != nullptr);
    CHECK(lg::Age(lg::DefaultTable(), lg::Subject{lg::Stuff::IronOpen, 0.0f}, 0).becomes == lg::Becomes::StuckOpen && BoxOf(gate, 1, 1) != nullptr);
    // the crew list left on a desk under a roof is kept: the office copy is read in B; in the open it would be gone
    CHECK(lg::Age(lg::DefaultTable(), lg::Subject{lg::Stuff::Paper, 0.0f}, lg::kRoof).becomes == lg::Becomes::Stands);
    CHECK(lg::Age(lg::DefaultTable(), lg::Subject{lg::Stuff::Paper, 0.0f}, lg::kSun).becomes == lg::Becomes::Gone);
    const town::ThingDef& copy = t.things[static_cast<std::size_t>(w.Find("office copy"))];
    CHECK(copy.boxes.size() == 1 && (copy.boxes[0].worlds & 2u) != 0u);
}

} // namespace

void TestLooks()
{
    // a part 1 m along the box's x, the box turned a quarter: it lands 1 m along +z (the turn of the model), and its own turn adds
    town::ThingBox box;
    box.centre = {10.0f, 2.0f, 20.0f};
    box.half = {1.0f, 1.0f, 1.0f};
    box.yaw = 1.5707963f;
    town::ThingPart part;
    part.shape = 2;
    part.at = {1.0f, 0.5f, 0.0f};
    part.size = {0.2f, 0.3f, 0.2f};
    part.yaw = 0.5f;
    const dl::scene::SceneObject o = town::Things::Part(box, part, 1);
    CHECK(std::fabs(o.position[0] - 10.0f) < 1e-4f && std::fabs(o.position[1] - 2.5f) < 1e-4f && std::fabs(o.position[2] - 21.0f) < 1e-4f);
    CHECK(o.shape == dl::scene::ShapeKind::Cylinder && std::fabs(o.yaw + 2.0707963f) < 1e-4f && o.layerMask == dl::scene::kLayerB);
    // the looks of the first question, in A
    const town::TownData& t = Town();
    for (const char* name : {"crate", "crew list", "carving"})
    {
        bool looked = false;
        for (const town::ThingDef& d : t.things)
        {
            for (const town::ThingBox& b : d.boxes)
            {
                looked = looked || (d.name == name && (b.worlds & 1u) != 0u && b.parts.size() >= 3);
            }
        }
        CHECK(looked);
    }
    // the marks drawn on a wall and the big things carried: each has its look (island/parts/looks.py MOUNTS, BIG_LOOKS)
    for (const char* name : {"chalk 1", "chalk map", "crypt names", "hall arch", "lintel block", "bell wheel"})
    {
        bool looked = false;
        for (const town::ThingDef& d : t.things)
        {
            for (const town::ThingBox& b : d.boxes)
            {
                looked = looked || (d.name == name && !b.parts.empty());
            }
        }
        CHECK(looked);
    }
    CHECK(!t.bigs.empty());
    for (const town::BigDef& big : t.bigs)
    {
        CHECK(big.parts.size() >= 2);
    }
    // the crate is solid and pushed: what is seen of it is what stops the body (a part tilted round x reaches out by its
    // turned height and depth)
    int outside = 0;
    for (const town::ThingDef& d : t.things)
    {
        if (d.name != "crate")
        {
            continue;
        }
        for (const town::ThingBox& b : d.boxes)
        {
            for (const town::ThingPart& p : b.parts)
            {
                const float c = std::fabs(std::cos(p.tilt));
                const float s = std::fabs(std::sin(p.tilt));
                const float ex = 0.5f * p.size.x;
                const float ey = 0.5f * (c * p.size.y + s * p.size.z);
                const float ez = 0.5f * (s * p.size.y + c * p.size.z);
                outside += (std::fabs(p.at.x) + ex > b.half.x + 1e-3f || std::fabs(p.at.y) + ey > b.half.y + 1e-3f ||
                            std::fabs(p.at.z) + ez > b.half.z + 1e-3f) ? 1 : 0;
            }
        }
    }
    CHECK(outside == 0);
    // what the things put in the table of what is drawn one by one, from beside any of them: looks only near the eye,
    // so the things keep to half the table (app/TownSession.h kDrawCapacity, 1024) and the figure, the lantern, the
    // sea and the halos after them always find room (played: the looks of the whole island filled it at the pier end)
    {
        town::Things all;
        all.Init(t);
        town::Traces traces;
        static dl::scene::SceneObject table[2048];
        const int everything = all.AddDraw(table, 0, 2048, traces);
        int worst = 0;
        std::string where;
        for (const town::ThingDef& d : t.things)
        {
            const Vec3 eye{d.handle.x, d.handle.y + 1.5f, d.handle.z};
            const int n = all.AddDraw(table, 0, 2048, traces, &eye);
            if (n > worst)
            {
                worst = n;
                where = d.name;
            }
        }
        const Vec3 start{t.spawn.x, t.spawn.y + 1.5f, t.spawn.z};
        const int atStart = all.AddDraw(table, 0, 2048, traces, &start);
        std::printf("drawn by the things: %d with every look, %d at the start, at most %d (beside %s)\n", everything,
                    atStart, worst, where.c_str());
        CHECK(worst <= 512 && atStart <= 512);
    }
}

int main(int argc, char** argv)
{
    g_showWay = argc > 1 && std::string(argv[1]) == "way"; // test_things way: print the way found to a place that the test says is closed
    TestRules();
    TestData();
    TestHeap();
    TestCrate();
    TestShoveRules();
    TestPushedHome();
    TestQ1();
    TestT2();
    TestLedgerAgrees();
    TestLooks();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
