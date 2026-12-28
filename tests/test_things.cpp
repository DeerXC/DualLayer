// test_things.cpp - tests of the things that change (src/scene/Things.h) and of what the harbour of slice a asks of them
// (docs/DESIGN.md 3.3, 3.6, 8.8). Reads data/town.dlt (python tools/dlmap.py build).
// What is checked:
//   1. the rules on things of their own: E opens in the evening only and nothing happens in the storm night; an opening
//      into the body is refused; a take puts the paper in the hands (one thing at a time: a second take says the hands
//      are full); a give needs the thing in the hands, takes it and the thing opens in the evening and in the storm night,
//      and a give without it, or with another, is refused with the line of the person and nothing is lost; a mark is read
//      in the state it stands in, the evening or the storm night, and nothing changes; the nearest handle in reach wins;
//      in the storm night only a mark is reachable; the text of a give has two parts; a mark that has been read is known as read; a thing that comes after another (`after`) is not in reach, not drawn and not solid
//      before that one is open; a paper and a mark are drawn and never solid
//   2. the data: the game starts in the evening; the things of the town with their verbs, items, pages of the notebook
//      and what comes after what; a file of the version before this one is refused
//   3. the quay: a flood of every place the body can walk to (steps up to 1.2 m, any drop that lands) shows that the
//      start reaches the sea gate in the evening
//   4. the things to push of the town (the mason's block, the crate of apples) reach their goals by hand
//   5. the looks (tools/map/island/parts/looks.py): a part turns with its box; the marks are drawn as their parts, and
//      the look of the crate of apples, which is solid, lies inside its box
//      a leaf that opens turns round the hinge its two places give
//   6. what the picture does not show is not in reach: every thing to read is offered when its sheet is looked at, and not with the back to it
//   7. a sheet is read from above, a mark on a wall from before it, whole (scene/SheetView.h)
//   6. the two nights: the night's pole says which of them it is, and what is solid in one of them only
//   7. the mended stair in the storm night: no glow, new stones paler than the old, no stub of a prop
// Returns 1 when a check fails.

#include "check.h"
#include "render/ClosePieces.h"
#include "shipped_town.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Shove.h"
#include "scene/SheetView.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <array>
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

// ---- 1. the rules, on things of their own

// `states`: the prop states of a box (scene/SceneData.h): the evening, the storm night or both. Things and
// Moments take the number of a state: 0 the evening (kStateEvening), 1 the storm night (kStateStorm).
constexpr std::uint8_t kEvening = dl::scene::kEvening;
constexpr std::uint8_t kNight = dl::scene::kStorm;
constexpr std::uint8_t kBoth = kEvening | kNight;
town::ThingBox Box(std::uint8_t state, std::uint8_t states, Vec3 centre, Vec3 half)
{
    town::ThingBox b;
    b.state = state;
    b.states = states;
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
    // a door: shut, a wall across z = 3 in the evening and the storm night; open, in the evening a slab over the head, in
    // the storm night a slab at the feet (a refusal)
    town::ThingDef door = Def("door", town::Verb::Open, {0.0f, 1.0f, 0.0f}, "", "THE DOOR OPENS.");
    door.boxes.push_back(Box(0, kBoth, {0.0f, 1.5f, 3.0f}, {2.0f, 1.5f, 0.1f}));
    door.boxes.push_back(Box(1, kEvening, {0.0f, 4.0f, 3.0f}, {2.0f, 0.5f, 0.1f}));
    door.boxes.push_back(Box(1, kNight, {0.0f, 0.2f, 3.0f}, {2.0f, 0.2f, 0.1f}));
    t.things.push_back(door);
    // two papers to take, a person to give to (his line has two parts), a mark of the storm night and a mark of the evening
    town::ThingDef paper = Def("paper", town::Verb::Take, {10.0f, 1.0f, 0.0f}, "paper", "A PAPER.");
    paper.boxes.push_back(Box(0, kEvening, {10.0f, 1.0f, 0.0f}, {0.2f, 0.05f, 0.2f}));
    town::ThingDef knife = Def("knife", town::Verb::Take, {10.0f, 1.0f, 1.2f}, "knife", "A KNIFE.");
    knife.boxes.push_back(Box(0, kEvening, {10.0f, 1.0f, 1.2f}, {0.2f, 0.05f, 0.2f}));
    town::ThingDef keeper = Def("keeper", town::Verb::Give, {20.0f, 1.0f, 0.0f}, "paper", "HE TAKES IT.|HE WAVES YOU OFF.");
    keeper.boxes.push_back(Box(0, kEvening, {20.0f, 1.0f, 0.0f}, {0.3f, 0.9f, 0.3f}));
    keeper.boxes.push_back(Box(1, kEvening, {22.0f, 1.0f, 0.0f}, {0.3f, 0.9f, 0.3f}));
    keeper.boxes.push_back(Box(1, kNight, {23.0f, 1.0f, 0.0f}, {0.3f, 0.9f, 0.3f}));
    town::ThingDef markNight = Def("night mark", town::Verb::Read, {30.0f, 1.0f, 0.0f}, "Q2", "A MARK OF THE NIGHT.");
    markNight.boxes.push_back(Box(0, kNight, {30.0f, 1.0f, 0.0f}, {0.1f, 0.1f, 0.1f}));
    town::ThingDef markEvening = Def("evening mark", town::Verb::Read, {32.0f, 1.0f, 0.0f}, "Q2", "A MARK OF THE EVENING.");
    markEvening.boxes.push_back(Box(0, kEvening, {32.0f, 1.0f, 0.0f}, {0.1f, 0.1f, 0.1f}));
    t.things.push_back(paper);
    t.things.push_back(knife);
    t.things.push_back(keeper);
    t.things.push_back(markNight);
    t.things.push_back(markEvening);
    town::Things things;
    things.Init(t);
    town::Moments moments;
    things.ApplyTo(moments);
    const Vec3 balls[3] = {{0.5f, 0.35f, 0.5f}, {0.5f, 0.95f, 0.5f}, {0.5f, 1.55f, 0.5f}};
    const auto use = [&](Vec3 feet, int state) { return things.Use(feet, balls, 3, 0.35f, state, moments); };
    const auto blocked = [&](int state)
    {
        Vec3 c{0.0f, 1.0f, 2.8f};
        return moments.PushOut(c, 0.35f, state) > 0.01f;
    };
    const Vec3 feet{0.5f, 0.0f, 0.5f};
    CHECK(blocked(0) && blocked(1));
    CHECK(things.Reachable(feet, 0) == 0 && things.Reachable({5.0f, 0.0f, 0.0f}, 0) == -1);
    CHECK(use(feet, 1) == TR::Nothing); // in the storm night a door's handle is not reachable at all: nothing is used there
    CHECK(use({5.0f, 0.0f, 0.0f}, 0) == TR::Nothing);
    CHECK(use(feet, 0) == TR::Opened && things.Open(0) && things.Text() == "THE DOOR OPENS.");
    CHECK(!blocked(0) && !blocked(1)); // open in both states; in the storm night its slab lies at the feet
    Vec3 low{0.0f, 0.3f, 2.8f};
    CHECK(moments.PushOut(low, 0.35f, 1) > 0.01f);
    CHECK(use(feet, 0) == TR::AlreadyOpen);
    dl::scene::SceneObject drawn[64] = {};
    int n = things.AddDraw(drawn, 0, 64);
    int marked = 0;
    for (int i = 0; i < n; ++i)
    {
        marked += drawn[i].states == dl::scene::kStorm && drawn[i].glow > 0.0f ? 1 : 0;
    }
    CHECK(marked == 0); // the box of the storm night of the open door has no glow of its own (docs/DESIGN.md 10.5)
    things.Reset(moments);
    CHECK(!things.Open(0) && blocked(0) && things.Held().empty());
    // an opening that would put a box of the evening in the body is refused
    town::TownData t2 = t;
    t2.things[0].boxes[1].centre = {0.5f, 1.0f, 0.5f};
    town::Things things2;
    things2.Init(t2);
    things2.ApplyTo(moments);
    CHECK(things2.Use(feet, balls, 3, 0.35f, 0, moments) == TR::Refused && !things2.Open(0));
    things2.ApplyTo(moments);
    things.ApplyTo(moments);

    // the nearest handle in reach wins (two papers 1.2 m apart)
    const Vec3 atPaper{10.0f, 0.0f, 0.3f};
    CHECK(things.Reachable(atPaper, 0) == 1);
    CHECK(things.Reachable({10.0f, 0.0f, 0.9f}, 0) == 2);
    // a take: the paper to the hands, in the evening; the box of the paper is gone (state 1 has none of it)
    CHECK(use(atPaper, 1) == TR::Nothing); // not in the storm night
    CHECK(use(atPaper, 0) == TR::Taken && things.Held() == "paper" && things.Open(1) && things.Text() == "A PAPER.");
    CHECK(use({10.0f, 0.0f, 0.9f}, 0) == TR::HandsFull && things.Held() == "paper" && !things.Open(2) && things.Text() == "HANDS FULL");
    // a give without the thing, or with another, is refused and costs nothing; with the thing it opens in both states
    things.Reset(moments);
    const Vec3 atKeeper{20.0f, 0.0f, 0.5f};
    CHECK(use(atKeeper, 0) == TR::NeedsItem && !things.Open(3) && things.Text() == "HE WAVES YOU OFF.");
    CHECK(use({10.0f, 0.0f, 0.9f}, 0) == TR::Taken && things.Held() == "knife");
    CHECK(use(atKeeper, 0) == TR::NeedsItem && things.Held() == "knife" && !things.Open(3)); // the wrong thing: refused, kept
    things.Reset(moments);
    CHECK(use(atPaper, 0) == TR::Taken && things.Held() == "paper");
    CHECK(use(atKeeper, 1) == TR::Nothing && !things.Open(3)); // nothing done in the storm night
    CHECK(use(atKeeper, 0) == TR::Given && things.Open(3) && things.Held().empty() && things.Text() == "HE TAKES IT.");
    CHECK(use(atKeeper, 0) == TR::AlreadyOpen);
    Vec3 inEvening{22.0f, 1.0f, 0.0f};
    Vec3 inNight{23.0f, 1.0f, 0.0f};
    CHECK(moments.PushOut(inEvening, 0.35f, 0) > 0.01f && moments.PushOut(inNight, 0.35f, 1) > 0.01f); // he stands in his new place in both states
    // a mark: read in the state it stands in, in either; the other state's mark is not there; nothing changes
    CHECK(use({30.0f, 0.0f, 0.5f}, 1) == TR::Read && things.Text() == "A MARK OF THE NIGHT.");
    CHECK(use({30.0f, 0.0f, 0.5f}, 0) == TR::Nothing);
    CHECK(use({32.0f, 0.0f, 0.5f}, 0) == TR::Read && things.Text() == "A MARK OF THE EVENING.");
    CHECK(use({32.0f, 0.0f, 0.5f}, 1) == TR::Nothing);
    CHECK(use({30.0f, 0.0f, 0.5f}, 1) == TR::Nothing && !things.Open(4) && things.IsRead(4) && things.IsRead(5)); // read: it claims E no more
    CHECK(things.Reachable({30.0f, 0.0f, 0.5f}, 1) == -1 && things.Reachable({30.0f, 0.0f, 0.5f}, 0) == -1);
    CHECK(things.Reachable(atKeeper, 1) == -1 && things.Reachable(atKeeper, 0) == 3); // the storm night: only a mark is within reach
    // the states before the storm are used alike: a door of all four states opens at noon, for every state at once; the festival
    // night finds it open, the storm night uses nothing; its box is drawn once for the states before the storm and once after
    {
        town::TownData ta;
        ta.materials.push_back(town::Material{});
        town::ThingDef gate = Def("gate", town::Verb::Open, {40.0f, 1.0f, 0.0f}, "", "OPEN.");
        gate.boxes.push_back(Box(0, dl::scene::kAllStates, {40.0f, 1.0f, 3.0f}, {1.0f, 1.0f, 0.1f}));
        gate.boxes.push_back(Box(1, dl::scene::kNoon, {40.0f, 3.0f, 3.0f}, {1.0f, 0.2f, 0.1f}));
        ta.things.push_back(gate);
        town::Things t6;
        t6.Init(ta);
        town::Moments m6;
        t6.ApplyTo(m6);
        const auto solid = [&](int state, float y)
        {
            Vec3 c{40.0f, y, 2.7f};
            return m6.PushOut(c, 0.3f, state) > 0.01f;
        };
        dl::scene::SceneObject o6[8] = {};
        CHECK(t6.AddDraw(o6, 0, 8) == 2 && o6[0].states == dl::scene::kIntact && o6[1].states == dl::scene::kStorm);
        CHECK(t6.AddDraw(o6, 0, 8, nullptr, dl::scene::kStorm) == 1 && o6[0].states == dl::scene::kStorm); // only what is shown
        for (int state = 0; state < dl::scene::kStateCount; ++state)
        {
            CHECK(solid(state, 1.0f));
        }
        CHECK(!solid(-1, 1.0f) && !solid(dl::scene::kStateCount, 1.0f)); // no state: nothing is solid
        const Vec3 atGate{40.0f, 0.0f, 0.5f};
        const Vec3 b6[1] = {{40.0f, 1.0f, 0.5f}};
        CHECK(t6.Use(atGate, b6, 1, 0.35f, dl::scene::kStateStorm, m6) == TR::Nothing);
        CHECK(t6.Use(atGate, b6, 1, 0.35f, dl::scene::kStateNoon, m6) == TR::Opened);
        CHECK(t6.Use(atGate, b6, 1, 0.35f, dl::scene::kStateFestival, m6) == TR::AlreadyOpen);
        for (int state = 0; state < dl::scene::kStateCount; ++state)
        {
            CHECK(!solid(state, 1.0f) && solid(state, 3.0f) == (state == dl::scene::kStateNoon)); // its lintel is of noon only
        }
    }
    // a thing that comes after another is not there before it is open: not in reach, not drawn, not solid; then it is
    {
        town::TownData tl;
        tl.materials.push_back(town::Material{});
        town::ThingDef gate = Def("gate", town::Verb::Open, {50.0f, 1.0f, 0.0f}, "", "OPEN.");
        gate.boxes.push_back(Box(0, kBoth, {50.0f, 1.0f, 3.0f}, {1.0f, 1.0f, 0.1f}));
        gate.boxes.push_back(Box(1, kEvening, {50.0f, 3.0f, 3.0f}, {1.0f, 0.2f, 0.1f}));
        town::ThingDef late = Def("late", town::Verb::Read, {60.0f, 1.0f, 0.0f}, "Q2", "LATE.");
        late.after = "gate";
        late.boxes.push_back(Box(0, kBoth, {60.0f, 1.0f, 0.0f}, {0.1f, 0.1f, 0.1f}));
        town::ThingDef block = Def("block", town::Verb::Open, {70.0f, 1.0f, 0.0f}, "", "OPEN.");
        block.after = "gate";
        block.boxes.push_back(Box(0, kBoth, {70.0f, 1.0f, 3.0f}, {1.0f, 1.0f, 0.5f}));
        tl.things.push_back(gate);
        tl.things.push_back(late);
        tl.things.push_back(block);
        town::ThingDef early = Def("early", town::Verb::Read, {60.0f, 1.0f, 0.0f}, "", "EARLY.");
        early.after = "!gate"; // there while the gate is shut, in the place of the late one
        early.boxes.push_back(Box(0, kNight, {60.0f, 1.0f, 0.0f}, {0.1f, 0.1f, 0.1f}));
        tl.things.push_back(early);
        town::Things t4;
        t4.Init(tl);
        town::Moments m4;
        const Vec3 atLate{60.0f, 0.0f, 0.5f};
        const Vec3 b4[3] = {{60.0f, 0.35f, 0.5f}, {60.0f, 0.95f, 0.5f}, {60.0f, 1.55f, 0.5f}};
        CHECK(!t4.Exists(1) && !t4.Exists(2) && t4.Exists(0) && t4.Reachable(atLate, 0) == -1);
        CHECK(t4.Exists(3) && t4.Reachable(atLate, 1) == 3);
        CHECK(t4.Use(atLate, b4, 3, 0.35f, 0, m4) == TR::Nothing && !t4.IsRead(1));
        dl::scene::SceneObject o4[16] = {};
        CHECK(t4.AddDraw(o4, 0, 16) == 3); // the gate (one box in both states) and the early thing: not the late one
        t4.ApplyTo(m4);
        Vec3 c{70.0f, 1.0f, 3.7f}; // 0.2 m from the face of the block
        CHECK(m4.PushOut(c, 0.3f, 0) == 0.0f); // the block of the late thing is not solid yet
        const Vec3 atGate{50.0f, 0.0f, 0.5f};
        CHECK(t4.Use(atGate, b4, 3, 0.35f, 0, m4) == TR::Opened && t4.Exists(1) && t4.Exists(2));
        CHECK(!t4.Exists(3) && t4.Reachable(atLate, 1) == 1);
        CHECK(t4.Reachable(atLate, 0) == 1 && t4.Use(atLate, b4, 3, 0.35f, 0, m4) == TR::Read);
        CHECK(t4.IsRead(1) && !t4.IsRead(0) && t4.Text() == "LATE.");
        c = {70.0f, 1.0f, 3.7f};
        CHECK(m4.PushOut(c, 0.3f, 0) > 0.0f); // now it is solid
        t4.Reset(m4);
        CHECK(!t4.Exists(1) && !t4.IsRead(1)); // a restart: not read, not there
    }
    // a thing with no line of text is set by the day (the aerial, docs/DESIGN.md 8.8): no hand reaches it, Set turns it both ways, in one
    // prop state only, with no trace; asked again for the state it is in, it leaves the solids alone
    {
        town::TownData td;
        td.materials.push_back(town::Material{});
        town::ThingDef pole = Def("pole", town::Verb::Open, {90.0f, 1.0f, 0.0f}, "", "");
        pole.boxes.push_back(Box(0, kNight, {90.0f, 1.0f, 0.0f}, {0.2f, 1.0f, 0.2f}));
        pole.boxes.push_back(Box(1, kNight, {92.0f, 1.0f, 0.0f}, {0.2f, 1.0f, 0.2f}));
        td.things.push_back(pole);
        town::Things t7;
        t7.Init(td);
        town::Moments m7;
        t7.ApplyTo(m7);
        const auto stands = [&](float x, int state)
        {
            Vec3 c{x, 1.0f, 0.4f};
            return m7.PushOut(c, 0.3f, state) > 0.01f;
        };
        CHECK(t7.Reachable({90.0f, 0.0f, 0.5f}, 0) == -1);
        CHECK(stands(90.0f, 1) && !stands(92.0f, 1) && !stands(90.0f, 0));
        CHECK(t7.Set("pole", true, m7) && t7.Open(0) && !stands(90.0f, 1) && stands(92.0f, 1));
        CHECK(t7.Set("pole", false, m7) && !t7.Open(0) && stands(90.0f, 1) && !stands(92.0f, 1));
        m7.SetExtra(1, {});
        CHECK(t7.Set("pole", false, m7) && !stands(90.0f, 1)); // so already: nothing is built again
        CHECK(!t7.Set("mast", true, m7));
        CHECK(t7.Force("pole", m7) == 0 && t7.Open(0));
    }
    // a paper and a mark are seen, never solid: the body walks through where the boxes are
    {
        town::TownData tp;
        tp.materials.push_back(town::Material{});
        town::ThingDef note = Def("note", town::Verb::Take, {80.0f, 1.0f, 0.0f}, "note", "A NOTE.");
        note.boxes.push_back(Box(0, kBoth, {80.0f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));
        town::ThingDef sign = Def("sign", town::Verb::Read, {85.0f, 1.0f, 0.0f}, "Q2", "A SIGN.");
        sign.boxes.push_back(Box(0, kBoth, {85.0f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));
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
        CHECK(t5.AddDraw(o5, 0, 8) >= 4); // but they are drawn
    }
}

// ---- the town with its things

bool g_showWay = false; ///< test_things way: print the way that Reaches found (to see where a closed place is open)

struct World
{
    town::TriMesh island;
    std::array<town::TriMesh, dl::scene::kStateCount> props; ///< [state]: its solid props, as app/TownSession.cpp builds them
    town::Moments moments;
    town::Things things;
    float radius = 0.35f;

    explicit World(const town::TownData& t)
        : island(t.BuildMesh(town::TownData::kBase)),
          props(t.BuildProps()), moments(&island, props)
    {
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
    /// E at the handle of the thing, standing there in `state` (0 the evening, 1 the storm night).
    TR UseAt(const char* name, int state = 0)
    {
        const town::ThingDef& d = Town().things[static_cast<std::size_t>(Find(name))];
        const Vec3 feet{d.handle.x, d.handle.y - 1.0f, d.handle.z};
        const Vec3 none[1] = {{0.0f, -100.0f, 0.0f}};
        return things.Use(feet, none, 1, radius, state, moments);
    }

    bool Fits(const Vec3& feet, int state) const
    {
        for (int i = 0; i < 3; ++i)
        {
            Vec3 c{feet.x, feet.y + radius + 0.02f + 0.6f * static_cast<float>(i), feet.z};
            if (moments.PushOut(c, radius - 0.03f, state) > 0.005f)
            {
                return false;
            }
        }
        return !Town().Submerged(feet);
    }

    /// Every place the body walks to from `from` in `state` inside the box [x0, x1] x [z0, z1]: a step up of at
    /// most 0.45 m, any drop that lands; cells of 0.5 m. True when it comes within 1 m of
    /// `to`.
    bool Reaches(const Vec3& from, const Vec3& to, int state, float x0, float x1, float z0, float z1) const
    {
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
        if (!moments.FloorAt(from.x, from.z, from.y + 0.5f, from.y - 2.0f, state, y0))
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
                if (!moments.FloorAt(nx2, nz2, n.y + 0.45f, n.y - 12.0f, state, y) || y < Town().sea - 3.0f)
                {
                    continue;
                }
                // the way between: the body fits halfway at the higher of the two floors, and where it lands
                const Vec3 mid{(x + nx2) * 0.5f, std::max(n.y, y) + 0.05f, (z + nz2) * 0.5f};
                if (!Fits(mid, state) || !Fits({nx2, y + 0.05f, nz2}, state))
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
    CHECK(t.startState == dl::scene::kStateEvening); // the game starts in the evening
    CHECK(t.things.size() == 29); // the marks of the table of finds (tools/map/island/finds.py), the stair's two, the log of the lamp room, the aerial's two,
                                  // the way to the radio room and what is in it, the notice at the office's door (tools/map/island/parts/radio_room.py), the church board, the tin box, the door of the studio and what the storm left there (studio.py)
                                  // the sea watch's two (tools/map/island/parts/sea_watch.py) and the two at home (home.py), the awning (fish_shop.py), the candles and the lantern at the lighthouse door (favours.py)
    struct Want
    {
        const char* name;
        town::Verb verb;
        const char* item;
        const char* after;
    };
    const Want want[] = {{"prop stub", town::Verb::Read, "Q2", "!lintel block"},
                         {"hall arch", town::Verb::Read, "Q2", ""},
                         {"mason wall", town::Verb::Read, "Q2", ""},
                         {"lintel block", town::Verb::Push, "", ""},
                         {"apple crate", town::Verb::Push, "", ""},
                         {"keeper's log", town::Verb::Read, "Q4", ""},
                         {"log paper noise", town::Verb::Read, "", "!aerial night"},
                         {"log paper clear", town::Verb::Read, "", "aerial night"},
                         {"harbour notice", town::Verb::Read, "", "aerial night"},
                         {"church board", town::Verb::Read, "", ""},
                         {"key hook", town::Verb::Read, "", ""},
                         {"chalk drawings", town::Verb::Read, "", ""}};
    for (const Want& w : want)
    {
        const town::ThingDef* d = nullptr;
        for (const town::ThingDef& u : t.things)
        {
            d = u.name == w.name ? &u : d;
        }
        CHECK(d != nullptr && d->verb == w.verb && d->item == w.item && d->after == w.after && !d->text.empty());
    }
    // the aerial (docs/DESIGN.md 8.8): no hand uses it; bent until the day sets it straight, at noon straight either way
    for (const char* name : {"aerial evening", "aerial night"})
    {
        const town::ThingDef* d = nullptr;
        for (const town::ThingDef& u : t.things)
        {
            d = u.name == name ? &u : d;
        }
        CHECK(d != nullptr && d->verb == town::Verb::Open && d->text.empty());
        unsigned states[2] = {};
        float aside[2][dl::scene::kStateCount] = {}; // how far the box over the head stands from the foot, by state of the thing and prop state
        for (const town::ThingBox& b : d != nullptr ? d->boxes : std::vector<town::ThingBox>{})
        {
            states[b.state] |= b.states;
            for (int s = 0; s < dl::scene::kStateCount; ++s)
            {
                if (dl::scene::HasState(b.states, s) && b.centre.y > 5.0f)
                {
                    aside[b.state][s] = std::hypot(b.centre.x - d->handle.x, b.centre.z - d->handle.z);
                }
            }
        }
        const bool night = std::string(name) == "aerial night";
        CHECK(states[0] == states[1] && states[0] == (night ? dl::scene::kStorm : dl::scene::kIntact));
        const int bent = night ? dl::scene::kStateStorm : dl::scene::kStateEvening;
        CHECK(aside[0][bent] > 1.0f && aside[1][bent] < 0.01f);
        CHECK(night || (aside[0][dl::scene::kStateNoon] < 0.01f && aside[1][dl::scene::kStateNoon] < 0.01f));
    }
    // the torn bunting of the bent pole (8.8): in the storm night only, and nothing is there once it is set open; the pole beside it stays as it is
    {
        const auto flags = std::find_if(t.things.begin(), t.things.end(), [](const town::ThingDef& d) { return d.name == "aerial flags"; });
        CHECK(flags != t.things.end() && flags->text.empty() && flags->boxes.size() == 4);
        for (const town::ThingBox& b : flags != t.things.end() ? flags->boxes : std::vector<town::ThingBox>{})
        {
            CHECK(b.state == 0 && b.states == dl::scene::kStorm);
        }
        town::Things things;
        things.Init(t);
        town::TriMesh none;
        std::array<town::TriMesh, dl::scene::kStateCount> props;
        town::Moments moments(&none, props);
        CHECK(!things.IsOpen("aerial flags") && things.Set("aerial flags", true, moments) && things.IsOpen("aerial flags") && !things.IsOpen("aerial night"));
    }
    // the tin box (docs/DESIGN.md 5.1, beat 8): in the storm night only, shut until the beats open it; no hand reaches it, and it stops no foot
    {
        town::Things things;
        things.Init(t);
        std::size_t box = 0;
        while (box < t.things.size() && t.things[box].name != "tin box")
        {
            ++box;
        }
        CHECK(box < t.things.size());
        const town::ThingDef& d = t.things[box < t.things.size() ? box : 0];
        CHECK(d.verb == town::Verb::Read && d.text.empty() && d.boxes.size() == 3 && d.boxes[0].state == 0 && d.boxes[1].state == 1);
        for (const town::ThingBox& b : d.boxes)
        {
            CHECK(b.states == dl::scene::kStorm);
        }
        CHECK(things.Reachable({d.handle.x, d.handle.y, d.handle.z}, dl::scene::kStateStorm) != static_cast<int>(box));
        town::TriMesh none;
        std::array<town::TriMesh, dl::scene::kStateCount> props;
        town::Moments moments(&none, props);
        CHECK(!things.Open(box) && things.Set("tin box", true, moments) && things.Open(box));
    }
    // the door of the photo studio (docs/DESIGN.md 5.2, 8.11): no hand uses it; shut before the storm, wide once the finale sets it open, a gap in the storm night
    {
        town::Things things;
        things.Init(t);
        std::size_t door = 0;
        while (door < t.things.size() && t.things[door].name != "studio door")
        {
            ++door;
        }
        CHECK(door < t.things.size());
        const town::ThingDef& d = t.things[door < t.things.size() ? door : 0];
        CHECK(d.verb == town::Verb::Open && d.text.empty() && d.boxes.size() == 8);
        unsigned states[2] = {};
        for (const town::ThingBox& b : d.boxes)
        {
            states[b.state] |= b.states;
        }
        CHECK(states[0] == dl::scene::kAllStates && states[1] == dl::scene::kAllStates);
        CHECK(things.Reachable({d.handle.x, 1.0f, d.handle.z}, dl::scene::kStateEvening) != static_cast<int>(door));
        town::TriMesh none;
        std::array<town::TriMesh, dl::scene::kStateCount> props;
        town::Moments moments(&none, props);
        CHECK(!things.Open(door) && things.Set("studio door", true, moments) && things.Open(door));
        // what the sea left there (the mud, the shoe): in the storm night, while the door has not been opened from inside
        std::size_t left = 0;
        while (left < t.things.size() && t.things[left].name != "studio storm")
        {
            ++left;
        }
        CHECK(left < t.things.size() && !things.Exists(left) && things.Set("studio door", false, moments) && things.Exists(left));
        CHECK(std::all_of(t.things[left].boxes.begin(), t.things[left].boxes.end(), [](const town::ThingBox& b) { return b.states == dl::scene::kStorm; }));
    }
    unsigned char head[12] = {'D', 'L', 'T', 'O', 'W', 'N', 0, 0, 7, 0, 0, 0}; // the version before this one
    town::TownData old;
    std::string error;
    CHECK(!old.Parse(head, sizeof(head), error) && error.find("version") != std::string::npos);
}

Vec3 OnFloor(const World& w, Vec3 p)
{
    float y = 0.0f;
    w.moments.FloorAt(p.x, p.z, p.y + 3.0f, p.y - 4.0f, 0, y); // in the evening, where the checks below walk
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

void TestNights()
{
    // the two nights (docs/DESIGN.md 8.8): the night's pole says which one it is, and what of the town is solid in the night of
    // a broken aerial only stops the body in that one, beside the things as they are
    namespace scene = dl::scene;
    town::TownData t;
    t.materials.push_back(town::Material{});
    const Vec3 wall[4] = {{-5.0f, 0.0f, 0.0f}, {-5.0f, 2.0f, 0.0f}, {5.0f, 2.0f, 0.0f}, {5.0f, 0.0f, 0.0f}};
    t.vertices.assign(wall, wall + 4);
    town::Polygon wreck;
    wreck.kind = town::Kind::Collider;
    wreck.states = static_cast<std::uint8_t>(scene::StateBit(scene::kNightBroken));
    wreck.count = 4;
    t.polygons.push_back(wreck);
    town::ThingDef pole;
    pole.name = town::Things::kNightPole;
    pole.boxes.push_back(Box(0, scene::kStorm, {20.0f, 1.0f, 0.0f}, {0.1f, 1.0f, 0.1f}));
    pole.boxes.push_back(Box(1, scene::kStorm, {20.0f, 1.0f, 0.0f}, {0.1f, 1.0f, 0.1f}));
    t.things.push_back(pole);
    const town::TriMesh island = t.BuildMesh(town::TownData::kBase);
    const std::array<town::TriMesh, scene::kStateCount> props = t.BuildProps();
    town::Moments moments(&island, props);
    town::Things things;
    things.Init(t);
    things.ApplyTo(moments);
    const auto stopped = [&moments](int state)
    {
        Vec3 ball{0.0f, 1.0f, 0.2f};
        return moments.PushOut(ball, 0.35f, state) > 0.0f;
    };
    CHECK(!things.Mended() && stopped(scene::kStateStorm) && !stopped(scene::kStateNoon) && !stopped(scene::kStateEvening));
    CHECK(things.Set(town::Things::kNightPole, true, moments) && things.Mended() && !stopped(scene::kStateStorm));
    CHECK(things.Set(town::Things::kNightPole, false, moments) && !things.Mended() && stopped(scene::kStateStorm));

    // the boats of the harbour (tools/map/town/__init__.py of_the_night): there before the storm and in the night of a mended aerial
    int boats = 0;
    for (const town::Polygon& p : Town().polygons)
    {
        boats += p.states == (scene::kIntact | scene::StateBit(scene::kNightMended)) ? 1 : 0;
    }
    CHECK(boats > 1000);
}

void TestQuay()
{
    const town::TownData& t = Town();
    World w(t);
    const Vec3 start = OnFloor(w, t.spawn);
    const Vec3 gate = OnFloor(w, PlaceOf("the sea gate"));
    const float x0 = -30.0f, x1 = 50.0f, z0 = -37.0f, z1 = -9.0f; // the pier, the quay, the strip by the gate and the lane over it
    CHECK(w.Reaches(start, gate, 0, x0, x1, z0, z1));
    CHECK(w.Reaches(start, OnFloor(w, {-3.0f, 1.0f, QuayMid(-3.0f)}), 0, x0, x1, z0, z1));
}

/// Pushes thing `i` by hand to its goal: on the axis of its first box with the most still to go the body grips the face behind it (set down
/// there, as the player walks round) and pushes, a frame at a time, until that axis is done or it settles onto its goal; then the other axis.
/// True when it is open at the end; `seconds` is how long the pushing took.
bool ShoveToGoal(World& w, std::size_t i, float* seconds = nullptr)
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
            const town::Shove::Out r = shove.Update(kDt, shove.Axis(), w.things, w.moments, body, f);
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

/// The rules of a thing to push, on a floor of its own: gripped in the evening only; the stone of the storm night goes with the crate of the evening; it gathers speed; pushed
/// near its goal it settles onto it and is open, slid off it shut; it stops flush at a wall, before a tread and at an edge; pulled out of a
/// corner it was pushed into, but not with the body's back to a wall.
void TestShoveRules()
{
    town::TownData t;
    town::Material mat;
    t.materials.push_back(mat);
    town::ThingDef crate = Def("crate", town::Verb::Push, {0.0f, 1.0f, 0.0f}, "", "IT IS THERE.");
    crate.boxes.push_back(Box(0, kEvening, {0.0f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));        // the crate of the evening ...
    crate.boxes.push_back(Box(0, kNight, {0.0f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));        // ... the stone of the storm night under it
    crate.boxes.push_back(Box(1, kEvening, {1.5f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));        // its goal, 1.5 m east
    crate.boxes.push_back(Box(1, kNight, {1.5f, 0.5f, 0.0f}, {0.5f, 0.5f, 0.5f}));
    t.things.push_back(crate);
    town::TriMesh island;
    island.Add({-3.0f, 0.0f, -20.0f}, {-3.0f, 0.0f, 20.0f}, {20.0f, 0.0f, 20.0f}); // a floor, facing up, its edge at x -3
    island.Add({-3.0f, 0.0f, -20.0f}, {20.0f, 0.0f, 20.0f}, {20.0f, 0.0f, -20.0f});
    town::AddBox(island, Box(0, kBoth, {3.1f, 1.0f, 0.0f}, {0.3f, 1.0f, 3.0f})); // a wall east of the goal: its face at x 2.8
    town::AddBox(island, Box(0, kBoth, {0.0f, 0.1f, 2.0f}, {0.5f, 0.1f, 0.5f})); // a tread, 0.2 m, north of the start
    island.Build();
    town::Moments moments(&island);
    town::Things things;
    things.Init(t);
    things.ApplyTo(moments);
    const Vec3 none[1] = {{0.0f, -100.0f, 0.0f}};
    CHECK(things.Use({0.0f, 0.0f, -1.0f}, none, 1, 0.35f, 0, moments) == TR::Grip); // E grips, it does not move it
    CHECK(things.Use({0.0f, 0.0f, -1.0f}, none, 1, 0.35f, 1, moments) == TR::Nothing); // in the storm night there is no handle to it
    Vec3 to{};
    CHECK(things.Slide(0, {0.5f, 0.0f, 0.0f}, moments, to) && std::fabs(to.x - 0.5f) < 1.0e-4f && std::fabs(to.y) < 0.01f);
    CHECK(!things.MoveTo(0, to, moments) && !things.Open(0));
    const auto solidAt = [&](float x, float z, int state) // a ball just over the top of a crate at (x, z)
    {
        Vec3 c{x, 1.1f, z};
        return moments.PushOut(c, 0.2f, state) > 0.05f;
    };
    CHECK(solidAt(0.5f, 0.0f, 0) && solidAt(0.5f, 0.0f, 1) && !solidAt(-0.3f, 0.0f, 1)); // the stone of the storm night went with it
    CHECK(!things.Slide(0, {0.0f, 0.0f, 1.2f}, moments, to));  // into the tread: refused
    CHECK(!things.Slide(0, {-3.2f, 0.0f, 0.0f}, moments, to)); // over the edge: refused
    // the hands: grip from the west and push: it gathers speed, settles onto its goal and is open
    things.Reset(moments);
    town::Shove shove;
    const town::Body body = town::BodyOf(Player());
    Vec3 at{};
    CHECK(shove.Take(0, things, moments, body, {-1.2f, 0.0f, 0.1f}, at) && std::fabs(at.z) < 1.0e-4f && at.x < -0.5f);
    CHECK(std::fabs(shove.Axis().x - 1.0f) < 1.0e-4f);
    Vec3 f = at;
    f = shove.Update(kDt, {1.0f, 0.0f, 0.0f}, things, moments, body, f).feet;
    CHECK(shove.Speed() > 0.0f && shove.Speed() < town::Shove::kPushSpeed * 0.2f); // a heavy thing starts slowly
    bool opened = false;
    for (int frame = 0; frame < 300 && !things.Open(0); ++frame)
    {
        const town::Shove::Out r = shove.Update(kDt, {1.0f, 0.0f, 0.0f}, things, moments, body, f);
        f = r.feet;
        opened = opened || r.opened;
    }
    CHECK(opened && things.Open(0) && std::fabs(things.Offset(0).x - 1.5f) < 1.0e-4f);
    CHECK(std::fabs(f.x - (at.x + 1.5f)) < 0.02f); // the body went with it (the thing's last centimetre onto its goal is a snap)
    // on past it to the wall: shut, flush against the wall, and no further
    for (int frame = 0; frame < 300; ++frame)
    {
        f = shove.Update(kDt, {1.0f, 0.0f, 0.0f}, things, moments, body, f).feet;
    }
    CHECK(!things.Open(0) && things.Offset(0).x > 2.25f && things.Offset(0).x <= 2.32f);
    // a pull out of the corner: on the way in it settles onto its goal again; pulled on, it is shut and goes where it is pulled
    for (int frame = 0; frame < 120 && !things.Open(0); ++frame)
    {
        f = shove.Update(kDt, {-1.0f, 0.0f, 0.0f}, things, moments, body, f).feet;
    }
    CHECK(things.Open(0));
    // ... at 240 frames a second too, where a frame's step is less than the last centimetre onto the goal; the body stays at its face
    const float apart = f.x - things.Offset(0).x;
    for (int frame = 0; frame < 240; ++frame)
    {
        f = shove.Update(1.0f / 240.0f, {-1.0f, 0.0f, 0.0f}, things, moments, body, f).feet;
    }
    CHECK(!things.Open(0) && things.Offset(0).x < 1.2f && std::fabs(f.x - things.Offset(0).x - apart) < 1.0e-3f);
    shove.Drop();
    // set by the day (a save in which the push is done): it stands on its goal, solid there and not at its start, and no hand grips it
    things.Reset(moments);
    CHECK(things.Set("crate", true, moments) && things.Open(0) && std::fabs(things.Offset(0).x - 1.5f) < 1.0e-4f);
    CHECK(solidAt(1.5f, 0.0f, 0) && !solidAt(0.0f, 0.0f, 0) && things.Reachable({1.5f, 0.0f, -1.0f}, 0) == -1);
    // north into the tread: it stops before it, on its own floor
    things.Reset(moments);
    CHECK(shove.Take(0, things, moments, body, {0.0f, 0.0f, -1.2f}, at) && std::fabs(shove.Axis().z - 1.0f) < 1.0e-4f);
    f = at;
    for (int frame = 0; frame < 300; ++frame)
    {
        f = shove.Update(kDt, {0.0f, 0.0f, 1.0f}, things, moments, body, f).feet;
    }
    CHECK(things.Offset(0).z > 0.9f && things.Offset(0).z <= 1.02f && std::fabs(things.Offset(0).y) < 0.01f);
    shove.Drop();
    // west to the edge: it stops with its corners still on the floor
    things.Reset(moments);
    CHECK(shove.Take(0, things, moments, body, {1.2f, 0.0f, 0.0f}, at) && std::fabs(shove.Axis().x + 1.0f) < 1.0e-4f); // from the east
    f = at;
    for (int frame = 0; frame < 600; ++frame)
    {
        f = shove.Update(kDt, {-1.0f, 0.0f, 0.0f}, things, moments, body, f).feet;
    }
    CHECK(things.Offset(0).x > -2.6f && things.Offset(0).x < -2.4f);
    shove.Drop();
    // any way: sideways it goes at the side's speed, the body with it, still facing the thing
    things.Reset(moments);
    CHECK(shove.Take(0, things, moments, body, {-1.2f, 0.0f, 0.0f}, at));
    f = at;
    for (int frame = 0; frame < 60; ++frame)
    {
        f = shove.Update(kDt, {0.0f, 0.0f, 1.0f}, things, moments, body, f).feet;
    }
    CHECK(things.Offset(0).z > 0.7f && things.Offset(0).z < town::Shove::kSideSpeed + 0.01f && std::fabs(things.Offset(0).x) < 1.0e-3f);
    CHECK(std::fabs(f.z - things.Offset(0).z) < 1.0e-3f && std::fabs(shove.Axis().x - 1.0f) < 1.0e-4f);
    CHECK(town::Shove::SpeedToward({1.0f, 0.0f, 0.0f}, {1.0f, 0.0f, 0.0f}) > town::Shove::SpeedToward({-1.0f, 0.0f, 0.0f}, {1.0f, 0.0f, 0.0f}));
    shove.Drop();
    // at a slant into the wall: it comes up against it and goes on along it
    things.Reset(moments);
    CHECK(shove.Take(0, things, moments, body, {-1.2f, 0.0f, 0.0f}, at));
    f = at;
    for (int frame = 0; frame < 240; ++frame)
    {
        f = shove.Update(kDt, {0.7071f, 0.0f, 0.7071f}, things, moments, body, f).feet;
    }
    CHECK(things.Offset(0).x > 2.25f && things.Offset(0).x <= 2.32f && things.Offset(0).z > 2.4f);
    shove.Drop();
    // a pull with the body's back to a wall is refused
    things.Reset(moments);
    CHECK(shove.Take(0, things, moments, body, {1.2f, 0.0f, 0.0f}, at));
    town::TriMesh wa;
    wa.Add({-20.0f, 0.0f, -20.0f}, {-20.0f, 0.0f, 20.0f}, {20.0f, 0.0f, 20.0f});
    wa.Add({-20.0f, 0.0f, -20.0f}, {20.0f, 0.0f, 20.0f}, {20.0f, 0.0f, -20.0f});
    town::AddBox(wa, Box(0, kBoth, {at.x + body.radius + 0.16f, 1.0f, 0.0f}, {0.15f, 1.0f, 2.0f})); // a wall at the body's back, 1 cm off it
    wa.Build();
    town::Moments walled(&wa);
    things.ApplyTo(walled);
    f = at;
    for (int frame = 0; frame < 60; ++frame)
    {
        f = shove.Update(kDt, {1.0f, 0.0f, 0.0f}, things, walled, body, f).feet; // east is away from the crate: a pull
    }
    CHECK(std::fabs(things.Offset(0).x) < 0.13f && std::fabs(f.x - at.x) < 0.13f); // the body's balls may be nudged kNudge into the wall, no more
}

/// The things to push of the town reach their goals by hand: the mason's block and the crate of apples from the square up the stall
/// stair under the lintel (Q2), each in its own world.
void TestPushedHome()
{
    for (const char* name : {"lintel block", "apple crate"})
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

// The stair held up at noon, seen in the storm night: nothing of it glows, the mason's new stones are paler than each of
// the old ones, and the broken stub of the prop is gone, which is there while the stair is down (docs/DESIGN.md 8.10, 10.5).
void TestMendedStair()
{
    const town::TownData& data = Town();
    town::Things things;
    things.Init(data);
    int cart = -1;
    int stub = -1;
    for (std::size_t i = 0; i < data.things.size(); ++i)
    {
        cart = data.things[i].name == "lintel block" ? static_cast<int>(i) : cart;
        stub = data.things[i].name == "prop stub" ? static_cast<int>(i) : stub;
    }
    CHECK(cart >= 0 && stub >= 0);
    if (cart < 0 || stub < 0)
    {
        return;
    }
    const Vec3 atStub = data.things[static_cast<std::size_t>(stub)].handle;
    CHECK(things.Exists(static_cast<std::size_t>(stub)) && things.Reachable(atStub, dl::scene::kStateStorm) == stub);
    town::Moments moments;
    CHECK(things.Force("lintel block", moments) == cart && things.Open(static_cast<std::size_t>(cart)));
    CHECK(!things.Exists(static_cast<std::size_t>(stub)) && things.Reachable(atStub, dl::scene::kStateStorm) != stub);
    static dl::scene::SceneObject table[2048];
    const Vec3 eye = things.HandleOf(static_cast<std::size_t>(cart));
    const int n = things.AddDraw(table, 0, 2048, &eye);
    int glowing = 0;
    int near = 0;
    for (int k = 0; k < n; ++k)
    {
        const float dx = table[k].position[0] - eye.x;
        const float dz = table[k].position[2] - eye.z;
        if (dx * dx + dz * dz < 9.0f && dl::scene::HasState(table[k].states, dl::scene::kStateStorm))
        {
            ++near;
            glowing += table[k].glow > 0.0f ? 1 : 0;
        }
    }
    CHECK(near > 10 && glowing == 0);
    // the stones of the cart: the look that stands shut has the old ones alone; what the open look has more of stone is new
    const auto palest = [&](std::uint8_t state)
    {
        float light = 0.0f;
        for (const town::ThingBox& b : data.things[static_cast<std::size_t>(cart)].boxes)
        {
            for (const town::ThingPart& p : b.parts)
            {
                light = b.state == state && b.centre.y > eye.y - 1.0f ? std::fmax(light, p.colour[2]) : light; // the wood and the iron are lower in blue
            }
        }
        return light;
    };
    CHECK(palest(1) > palest(0) + 0.05f);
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
    const dl::scene::SceneObject o = town::LookPart(box, part, dl::scene::kStorm);
    CHECK(std::fabs(o.position[0] - 10.0f) < 1e-4f && std::fabs(o.position[1] - 2.5f) < 1e-4f && std::fabs(o.position[2] - 21.0f) < 1e-4f);
    CHECK(o.shape == dl::scene::ShapeKind::Cylinder && std::fabs(o.yaw + 2.0707963f) < 1e-4f && o.states == dl::scene::kStorm);
    // a rod that hangs 0.4 m under its pivot leans by 0.1 radians along x: its middle goes that way, and its top stays at the pivot
    dl::scene::SceneObject rod{};
    rod.position[1] = -0.2f;
    town::Lean(rod, {0.0f, 0.0f, 0.0f}, {0.1f, 0.0f, 0.0f});
    CHECK(std::fabs(rod.position[0] - 0.02f) < 1e-4f && std::fabs(rod.position[2]) < 1e-4f);
    const float upX = std::sin(rod.tilt) * std::sin(rod.yaw); // its axis, turned as the renderer turns it: the tilt round X, then the yaw round Y
    CHECK(std::fabs(rod.position[0] + 0.2f * upX) < 1e-3f && std::fabs(rod.position[1] + 0.2f * std::cos(rod.tilt)) < 2e-3f);
    const town::TownData& t = Town();
    // the marks and the cart: each has its look (island/parts/looks.py MOUNTS)
    for (const char* name : {"hall arch", "prop stub", "lintel block"})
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
    // the meshes of what is seen from close by: the file is whole, a normal has the length 1, and the town asks for none that it lacks
    std::vector<dl::MeshData> pieces;
    std::string error;
    CHECK(dl::ReadClosePieces("data/close.dlc", pieces, error));
    int bent = 0;
    for (const dl::MeshData& piece : pieces)
    {
        for (const dl::MeshVertex& v : piece.vertices)
        {
            bent += std::fabs(std::hypot(v.normal[0], v.normal[1], v.normal[2]) - 1.0f) < 0.01f ? 0 : 1;
        }
    }
    CHECK(bent == 0);
    int beyond = 0;
    for (const char* name : {"home note", "home supper", "tin box", "log paper noise", "log paper clear", "harbour notice", "hall arch", "suzu bag"})
    {
        bool written = false;
        for (const town::ThingDef& d : t.things)
        {
            for (const town::ThingBox& b : d.boxes)
            {
                for (const town::ThingPart& p : b.parts)
                {
                    const dl::scene::SceneObject drawn = town::LookPart(b, p, b.states);
                    written = written || (d.name == name && drawn.piece >= 0);
                    beyond += drawn.piece >= static_cast<int>(pieces.size()) ? 1 : 0;
                }
            }
        }
        CHECK(written);
    }
    CHECK(beyond == 0);
    // the crate of apples is solid and pushed: what is seen of its mesh stays inside what stops the body (5 mm for the nails), but for the
    // apples, which are heaped a little over its rim
    int outside = 0, seen = 0;
    for (const town::ThingDef& d : t.things)
    {
        if (d.name != "apple crate")
        {
            continue;
        }
        for (const town::ThingBox& b : d.boxes)
        {
            for (const town::ThingPart& p : b.parts)
            {
                if (p.shape < town::kFirstPiece)
                {
                    continue; // the slats that lie about after the storm are only drawn
                }
                CHECK(p.yaw == 0.0f && p.tilt == 0.0f);
                for (const dl::MeshVertex& v : pieces[p.shape - town::kFirstPiece].vertices)
                {
                    ++seen;
                    outside += (std::fabs(p.at.x + v.position[0]) > b.half.x + 0.005f || std::fabs(p.at.z + v.position[2]) > b.half.z + 0.005f ||
                                p.at.y + v.position[1] < -b.half.y - 1e-3f || p.at.y + v.position[1] > b.half.y + 0.06f) ? 1 : 0;
                }
            }
        }
    }
    CHECK(seen > 0);
    CHECK(outside == 0);
    CHECK(!dl::ReadClosePieces("data/animals.tsv", pieces, error) && pieces.empty() && !error.empty()); // another file is refused
    // what the things put in the table of what is drawn one by one, from beside any of them: looks only near the eye,
    // so the things keep to half the table (app/TownSession.h kDrawCapacity, 1024) and the figure, the sea and the
    // halos after them always find room (played: the looks of the whole island filled it at the pier end); in each night, and
    // before the storm, as the table holds only what the picture shows (AddDraw `shown`)
    {
        town::Things all;
        all.Init(t);
        static dl::scene::SceneObject table[2048];
        const int everything = all.AddDraw(table, 0, 2048);
        int worst = 0;
        std::string where;
        for (const bool mended : {false, true}) // what is there in the one night and in the other
        {
            town::Moments moments;
            all.Set(town::Things::kNightPole, mended, moments);
            for (const town::ThingDef& d : t.things)
            {
                const Vec3 eye{d.handle.x, d.handle.y + 1.5f, d.handle.z};
                for (const unsigned shown : {dl::scene::kIntact, dl::scene::kStorm})
                {
                    const int n = all.AddDraw(table, 0, 2048, &eye, shown);
                    if (n > worst)
                    {
                        worst = n;
                        where = d.name + (mended ? ", mended" : "");
                    }
                }
            }
        }
        const Vec3 start{t.spawn.x, t.spawn.y + 1.5f, t.spawn.z};
        const int atStart = all.AddDraw(table, 0, 2048, &start);
        std::printf("drawn by the things: %d with every look, %d at the start, at most %d (beside %s)\n", everything,
                    atStart, worst, where.c_str());
        CHECK(worst <= 512 && atStart <= 512);
    }
}

// What the picture does not show is not in reach. Each thing to read of the town, from the place of its handle: looked at where its sheet or
// mark is, it is offered; with the back to it, never.
/// A leaf turns round its hinge, which no file names: it is found from the two places (ThingBoxes.h Swung).
void TestSwing()
{
    town::ThingBox shut; // a leaf of 2 m on the hinge (10, 20), along +x, then a quarter on: along +z
    shut.centre = {11.0f, 1.0f, 20.0f};
    town::ThingBox open = shut;
    open.centre = {10.0f, 1.0f, 21.0f};
    open.yaw = 1.5707963f;
    const town::ThingBox half = town::Swung(shut, open, 0.5f);
    CHECK(std::fabs(half.centre.x - 10.7071f) < 1e-3f && std::fabs(half.centre.z - 20.7071f) < 1e-3f && std::fabs(half.yaw - 0.7854f) < 1e-3f);
    open.yaw = 0.0f; // no turn: it slides
    CHECK(std::fabs(town::Swung(shut, open, 0.5f).centre.x - 10.5f) < 1e-4f);

    const town::TownData& t = Town();
    town::Things things;
    things.Init(t);
    town::Moments moments;
    const auto drawn = [&] // where the parts of the studio's leaf stand before the storm: the first of them
    {
        std::vector<dl::scene::SceneObject> out(4096);
        const auto leaf = std::find_if(t.things.begin(), t.things.end(), [](const town::ThingDef& d) { return d.name == "studio door"; });
        const Vec3 eye = leaf->boxes[0].centre;
        out.resize(static_cast<std::size_t>(things.AddDraw(out.data(), 0, static_cast<int>(out.size()), &eye)));
        const dl::scene::SceneObject* best = nullptr;
        float nearest = 1.6f;
        for (const dl::scene::SceneObject& o : out)
        {
            const float off = std::hypot(o.position[0] - eye.x, o.position[2] - eye.z);
            if (best == nullptr && off < nearest && (o.states & dl::scene::kIntact) != 0u)
            {
                best = &o;
            }
        }
        CHECK(best != nullptr);
        return best != nullptr ? best->yaw : 0.0f;
    };
    const float before = drawn();
    CHECK(things.Swing("studio door", 1.0f, moments) && !things.Swing("no such door", 1.0f, moments));
    CHECK(std::fabs(drawn() - before) < 1e-3f); // open for the body, and still shut to the eye
    things.Update(0.5f);
    const float middle = std::fabs(std::remainder(drawn() - before, 6.2831853f));
    things.Update(0.6f);
    const float after = std::fabs(std::remainder(drawn() - before, 6.2831853f));
    CHECK(std::fabs(after - 88.0f * 0.0174533f) < 0.01f && std::fabs(middle - 0.5f * after) < 0.01f);
}

void TestSeen()
{
    const town::TownData& data = Town();
    town::Things things;
    things.Init(data);
    int marks = 0;
    int wrong = 0;
    for (std::size_t i = 0; i < data.things.size(); ++i)
    {
        const town::ThingDef& t = data.things[i];
        if (t.verb != town::Verb::Read || t.boxes.empty() || t.text.empty() || !things.Exists(i))
        {
            continue;
        }
        const Vec3 feet{t.handle.x, t.handle.y - 1.0f, t.handle.z};
        int state = 0;
        while (state < 4 && !things.HasBoxIn(i, state))
        {
            ++state;
        }
        const Vec3 at = things.SeenAt(i);
        const float yaw = std::atan2(at.x - feet.x, at.z - feet.z);
        ++marks;
        for (const bool toIt : {true, false})
        {
            dl::scene::Picture picture;
            picture.yaw = yaw;
            picture.fovDeg = 55.0f;
            picture.aspect = 16.0f / 9.0f;
            const float back = toIt ? -1.0f : 1.5f; // a metre behind her, or past the sheet
            picture.eye = {at.x + back * std::sin(yaw), at.y, at.z + back * std::cos(yaw)};
            things.SeenFrom(picture);
            const bool offered = things.Reachable(feet, state) == static_cast<int>(i);
            if (offered != toIt)
            {
                std::printf("  %s: %s\n", t.name.c_str(), toIt ? "looked at and not offered" : "offered with the back to it");
                ++wrong;
            }
        }
    }
    CHECK(marks > 0 && wrong == 0);
}

// The view that reads a mark: a flat sheet from above, a mark on a wall from straight before it on the reader's side, whole in the picture.
void TestSheetView()
{
    const float half = std::tan(0.5f * 55.0f * 0.017453292f);
    town::ThingBox box;
    box.centre = {3.0f, 36.0f, 8.0f};
    box.half = {0.15f, 0.004f, 0.2f};
    Vec3 eye{};
    Vec3 at{};
    // where a point is in the picture, up from its middle, in halves of its height
    const auto up = [&](const Vec3& p)
    {
        const Vec3 f{at.x - eye.x, at.y - eye.y, at.z - eye.z};
        const float flat = std::hypot(f.x, f.z);
        const Vec3 d{p.x - eye.x, p.y - eye.y, p.z - eye.z};
        const float level = (d.x * f.x + d.z * f.z) / flat;
        return (d.y * flat - level * f.y) / (level * flat + d.y * f.y) / half;
    };
    constexpr float kWords = -0.42f; // the words begin here, 0.71 of the height down
    CHECK(town::SheetEye(box, {5.0f, 35.0f, 8.0f}, 55.0f, 1.78f, eye, at) && eye.y > box.centre.y + 0.5f && eye.x > box.centre.x);
    CHECK(up({3.15f, 36.0f, 8.0f}) > kWords && up({2.85f, 36.0f, 8.0f}) < 1.0f); // the near edge over the words, the far one in the picture
    box.half = {0.75f, 0.5f, 0.002f};
    box.yaw = -1.5707963f; // its thin side along x
    CHECK(town::SheetEye(box, {5.0f, 35.0f, 8.3f}, 55.0f, 1.78f, eye, at));
    const float d = eye.x - box.centre.x;
    CHECK(d > 0.0f && std::fabs(eye.z - box.centre.z) < 0.001f && std::fabs(eye.y - at.y) < 0.001f); // straight before it: no trapezium
    CHECK(up({3.0f, 35.5f, 8.0f}) > kWords && up({3.0f, 36.5f, 8.0f}) < 1.0f && 0.75f <= 0.81f * d * half * 1.78f);
    CHECK(town::SheetEye(box, {1.0f, 35.0f, 8.3f}, 55.0f, 1.78f, eye, at) && eye.x < box.centre.x);
    box.half = {0.3f, 0.5f, 0.2f};
    CHECK(!town::SheetEye(box, {5.0f, 35.0f, 8.0f}, 55.0f, 1.78f, eye, at)); // a stand or a crate: no sheet
}

/// The mason lays more on his stack at its goal, and the view is held for it; nobody lays anything on the crate.
void TestLaid()
{
    town::Things things;
    things.Init(Town());
    int laid = 0;
    for (std::size_t i = 0; i < Town().things.size(); ++i)
    {
        laid += things.LaysMore(i) ? 1 : 0;
        CHECK(!things.LaysMore(i) || Town().things[i].name == "lintel block" || !things.IsPush(i));
        CHECK(Town().things[i].name != "lintel block" || things.LaysMore(i));
    }
    CHECK(laid > 0 && !things.Closing());
}

int main(int argc, char** argv)
{
    g_showWay = argc > 1 && std::string(argv[1]) == "way"; // test_things way: print the way found to a place that the test says is closed
    TestRules();
    TestData();
    TestNights();
    TestQuay();
    TestShoveRules();
    TestPushedHome();
    TestLooks();
    TestSwing();
    TestMendedStair();
    TestSeen();
    TestSheetView();
    TestLaid();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
