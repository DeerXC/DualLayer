// test_carry.cpp - tests of the big things (no window, no GPU): src/scene/Carry.h on a small town made here, so that it
// does not depend on the exported town:
//   A and B: a floor from z -10 to 0 and from 4 to 14 at y 0 (a gap of 4 m between).
//   slots: two on the floor (homes), one across the gap in the sun (spans it), one under a roof.
//   big things: a raw plank and a tarred plank, each 5.2 m long, on the two homes.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_carry.cpp -o test_carry
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only carry
// What is checked:
//   1. the start: every big thing on its home, the hands empty
//   2. taking: within reach, in A, standing, with empty hands; not while standing on it
//   3. putting: on a free slot within reach; not where the body is; not on a slot that holds another
//   4. the ledger in B: a tarred plank across the gap stands and is solid; a raw one is gone, not solid, and leaves two
//      stubs at its ends; a raw one under a roof stands
//   5. the solids: the big things are group 1 of the extra solids and do not take away group 0 (the things)
//   6. drawn: in the hands one box in both moments; on a slot one in A and what is left in B
//   7. a restart puts every big thing back on its home
//   8. a seed (P2): a pot in the shade comes to nothing; in the sun it is a tree in B, a trunk, a limb at 1.2 m and a
//      crown at 2.4 m, solid in B only, drawn in the wood and the leaves of the town; back in the shade, no tree
//   9. a thing that comes after a big thing (P3: the diary in his box) is there while that big thing stands in B: not
//      while the raw plank lies in the sun or in the hands, there once it lies under the roof (Tell); a thing after
//      nothing, or after another thing, is not touched
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Carry.h"
#include "scene/Moments.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Vec3;
namespace town = dl::town;
namespace ledger = dl::ledger;

constexpr float kR = 0.35f;              // the radius of the body
constexpr float kPi = 3.14159265f;

void Floor(town::TriMesh& m, float z0, float z1)
{
    m.Add({-6.0f, 0.0f, z0}, {-6.0f, 0.0f, z1}, {6.0f, 0.0f, z1});
    m.Add({-6.0f, 0.0f, z0}, {6.0f, 0.0f, z1}, {6.0f, 0.0f, z0});
}

struct World
{
    town::TriMesh a;
    town::TriMesh b;
    town::Moments moments;
    town::TownData data;

    World() : moments(&a, &b)
    {
        for (town::TriMesh* m : {&a, &b})
        {
            Floor(*m, -10.0f, 0.0f);
            Floor(*m, 4.0f, 14.0f);
            m->Build();
        }
        town::Material raw;
        raw.name = "raw timber";
        raw.a[0] = 0.8f;
        raw.b[0] = 0.5f;
        town::Material tar;
        tar.name = "tarred timber";
        tar.a[0] = 0.1f;
        tar.b[0] = 0.15f;
        data.materials = {raw, tar};
        // the planks lie along x on their homes and along z across the gap (yaw: x' = x cos - z sin, z' = x sin + z cos)
        data.slots = {
            {"home raw", {-2.0f, 0.0f, -4.0f}, 0.0f, ledger::kSun, false},
            {"home tarred", {-2.0f, 0.0f, -6.0f}, 0.0f, ledger::kSun, false},
            {"across the gap", {0.0f, 0.0f, 2.0f}, kPi / 2.0f, ledger::kSun, true},
            {"in the shed", {3.0f, 0.0f, -4.0f}, 0.0f, ledger::kRoof, false},
        };
        town::BigDef plank;
        plank.name = "raw plank";
        plank.stuff = ledger::Stuff::RawTimber;
        plank.material = 0;
        plank.half = {2.6f, 0.05f, 0.15f};
        plank.home = 0;
        town::BigDef tarred = plank;
        tarred.name = "tarred plank";
        tarred.stuff = ledger::Stuff::TarredTimber;
        tarred.material = 1;
        tarred.home = 1;
        data.bigs = {plank, tarred};
    }
    World(const World&) = delete;
    World& operator=(const World&) = delete;
};

/// The three balls of a body standing at `feet`.
void Balls(const Vec3& feet, Vec3 out[3])
{
    out[0] = {feet.x, feet.y + kR, feet.z};
    out[1] = {feet.x, feet.y + 0.9f, feet.z};
    out[2] = {feet.x, feet.y + 1.55f, feet.z};
}

/// True when a ball resting just over (x, 0, z) is held up in `layer` (pushed out of something).
bool Solid(const World& w, float x, float z, int layer)
{
    Vec3 c{x, 0.12f, z};
    return w.moments.PushOut(c, 0.1f, layer) > 0.01f;
}

using R = town::Carry::Result;

/// Takes big thing `i` standing at `from`, walks to `to` and puts it on the slot in reach there.
R Move(World& w, town::Carry& c, const Vec3& from, const Vec3& to)
{
    if (c.Take(from, true, 0, w.moments) != R::Taken)
    {
        return R::Nothing;
    }
    Vec3 balls[3];
    Balls(to, balls);
    return c.Put(to, true, 0, balls, 3, kR, w.moments);
}

void TestStart()
{
    World w;
    town::Carry c;
    c.Init(w.data);
    CHECK(c.Count() == 2 && !c.Carrying() && c.Carried() == -1);
    CHECK(c.SlotOf(0) == 0 && c.SlotOf(1) == 1);
    CHECK(c.StandsInB(1) && !c.StandsInB(0)); // in the sun: tar lasts, raw timber rots
}

void TestTake()
{
    World w;
    town::Carry c;
    c.Init(w.data);
    const Vec3 nearRaw{-2.0f, 0.0f, -3.2f}; // 0.65 m from the raw plank, 2.65 m from the tarred
    CHECK(c.TakeInReach(nearRaw) == 0);
    CHECK(c.TakeInReach({-2.0f, 0.0f, 3.0f}) == -1);  // across the gap: out of reach
    CHECK(c.TakeInReach({-2.0f, 4.0f, -3.2f}) == -1); // high over it: out of reach
    CHECK(c.Take(nearRaw, true, 1, w.moments) == R::OnlyInPast);
    CHECK(c.Take(nearRaw, false, 0, w.moments) == R::NotStanding);
    CHECK(c.Take({-2.0f, 0.1f, -4.0f}, true, 0, w.moments) == R::Refused); // standing on it
    CHECK(c.Take(nearRaw, true, 0, w.moments) == R::Taken && c.Carrying() && c.Carried() == 0 && c.SlotOf(0) == -1);
    CHECK(c.TakeInReach({-2.0f, 0.0f, -5.2f}) == 1);
    CHECK(c.Take({-2.0f, 0.0f, -5.2f}, true, 0, w.moments) == R::HandsFull);
    CHECK(!Solid(w, -1.0f, -4.0f, 0)); // the home of the raw plank is empty now
}

void TestPut()
{
    World w;
    town::Carry c;
    c.Init(w.data);
    CHECK(c.SlotInReach({0.0f, 0.0f, -1.0f}) == -1); // nothing in the hands
    CHECK(c.Take({-2.0f, 0.0f, -3.2f}, true, 0, w.moments) == R::Taken);
    // at the edge of the gap: the slot across it is in reach; the home of the tarred plank holds it and is never offered
    CHECK(c.SlotInReach({0.0f, 0.0f, -1.0f}) == 2);
    CHECK(c.SlotInReach({-2.0f, 0.0f, -6.6f}) == -1);
    Vec3 balls[3];
    Balls({0.0f, 0.0f, -0.4f}, balls); // standing where the plank would lie
    CHECK(c.Put({0.0f, 0.0f, -0.4f}, true, 0, balls, 3, kR, w.moments) == R::Refused && c.Carrying());
    Balls({0.0f, 0.0f, -1.0f}, balls);
    CHECK(c.Put({0.0f, 0.0f, -1.0f}, true, 1, balls, 3, kR, w.moments) == R::OnlyInPast);
    CHECK(c.Put({0.0f, 0.0f, -1.0f}, true, 0, balls, 3, kR, w.moments) == R::Put && !c.Carrying() && c.SlotOf(0) == 2);
    CHECK(c.Put({0.0f, 0.0f, -1.0f}, true, 0, balls, 3, kR, w.moments) == R::Nothing); // nothing left in the hands
}

void TestLedger()
{
    World w;
    town::Carry c;
    c.Init(w.data);
    CHECK(!Solid(w, 0.0f, 2.0f, 0) && !Solid(w, 0.0f, 2.0f, 1)); // the gap, before anything is put across it
    // the raw plank across the gap: a bridge in A, gone in B
    CHECK(Move(w, c, {-2.0f, 0.0f, -3.2f}, {0.0f, 0.0f, -1.0f}) == R::Put);
    CHECK(Solid(w, 0.0f, 2.0f, 0) && !Solid(w, 0.0f, 2.0f, 1));
    CHECK(c.Aged(0).becomes == ledger::Becomes::Gone && !c.StandsInB(0));
    // taken back to the shed, under a roof: it stands in B there
    CHECK(Move(w, c, {0.0f, 0.0f, -1.0f}, {3.0f, 0.0f, -3.2f}) == R::Put && c.SlotOf(0) == 3);
    CHECK(c.StandsInB(0) && Solid(w, 4.0f, -4.0f, 1));
    CHECK(!Solid(w, 0.0f, 2.0f, 0)); // and the gap is open again in A
    // the tarred plank across the gap: a bridge in both moments
    CHECK(Move(w, c, {-2.0f, 0.0f, -5.2f}, {0.0f, 0.0f, -1.0f}) == R::Put && c.SlotOf(1) == 2);
    CHECK(Solid(w, 0.0f, 2.0f, 0) && Solid(w, 0.0f, 2.0f, 1));
    CHECK(c.Aged(1).becomes == ledger::Becomes::Stands);
}

void TestGroups()
{
    World w;
    town::Carry c;
    c.Init(w.data);
    town::TriMesh wall; // a thing of group 0: a low box at x 5, z 8 (as thin as a plank, so the test ball touches its top)
    town::ThingBox box;
    box.centre = {5.0f, 0.05f, 8.0f};
    box.half = {0.5f, 0.05f, 0.5f};
    town::Things::AddBoxTo(wall, box);
    wall.Build();
    w.moments.SetExtra(0, {&wall}, 0);
    c.ApplyTo(w.moments);
    CHECK(Solid(w, 5.0f, 8.0f, 0));  // the thing is still there
    CHECK(Solid(w, -2.0f, -4.0f, 0)); // and so is the raw plank on its home
    w.moments.SetExtra(0, {}, 0);
    CHECK(!Solid(w, 5.0f, 8.0f, 0) && Solid(w, -2.0f, -4.0f, 0)); // group 0 cleared alone
}

void TestDraw()
{
    World w;
    town::Carry c;
    c.Init(w.data);
    dl::scene::SceneObject table[16] = {};
    const Vec3 feet{0.0f, 0.0f, -1.0f};
    const Vec3 north{0.0f, 0.0f, 1.0f};
    CHECK(c.AddDraw(table, 0, 16, feet, north) == 4); // raw: A and a stain in B; tarred: A and B
    CHECK(c.AddDraw(nullptr, 0, 16, feet, north) == 0);
    CHECK(c.AddDraw(table, 0, 2, feet, north) == 2); // no more than there is room for
    // in the hands: one box in both moments, before the chest, its long side along the way the body faces
    CHECK(c.Take({-2.0f, 0.0f, -3.2f}, true, 0, w.moments) == R::Taken);
    const int n = c.AddDraw(table, 0, 16, feet, north);
    CHECK(n == 3);
    bool held = false;
    for (int k = 0; k < n; ++k)
    {
        if (table[k].layerMask == dl::scene::kLayerBoth)
        {
            held = std::fabs(table[k].position[1] - 1.0f) < 0.01f && table[k].position[2] > feet.z;
            // the box is 5.2 m along its own x; turned to face north its x goes along z
            held = held && std::fabs(std::cos(table[k].yaw)) < 0.01f;
        }
    }
    CHECK(held);
    // across the gap and rotted: two stubs at the ends, not a stain over the gap
    Vec3 balls[3];
    Balls(feet, balls);
    CHECK(c.Put(feet, true, 0, balls, 3, kR, w.moments) == R::Put);
    const int m = c.AddDraw(table, 0, 16, feet, north);
    int stubs = 0;
    for (int k = 0; k < m; ++k)
    {
        const bool b = table[k].layerMask == dl::scene::kLayerB && table[k].scale[1] < 0.05f;
        if (b)
        {
            ++stubs;
            const float z = table[k].position[2];
            CHECK(z < 0.0f || z > 4.0f); // over a floor, not over the gap
        }
    }
    CHECK(stubs == 2);
}

void TestReset()
{
    World w;
    town::Carry c;
    c.Init(w.data);
    CHECK(Move(w, c, {-2.0f, 0.0f, -3.2f}, {0.0f, 0.0f, -1.0f}) == R::Put);
    CHECK(c.Take({-2.0f, 0.0f, -5.2f}, true, 0, w.moments) == R::Taken);
    c.Reset(w.moments);
    CHECK(!c.Carrying() && c.SlotOf(0) == 0 && c.SlotOf(1) == 1 && !Solid(w, 0.0f, 2.0f, 0));
}

} // namespace

/// A pot with an olive seed, on a slot of soil in the shade, and a slot of soil in the sun (far from the planks).
void AddPot(World& w)
{
    town::Material pot;
    pot.name = "pot";
    town::Material wood;
    wood.name = "olive";
    town::Material leaves;
    leaves.name = "leaves";
    w.data.materials.push_back(pot);
    w.data.materials.push_back(wood);
    w.data.materials.push_back(leaves);
    w.data.slots.push_back({"shade", {-4.0f, 0.0f, -9.0f}, 0.0f, ledger::kSoil, false});
    w.data.slots.push_back({"sun", {3.0f, 0.0f, -9.0f}, 0.0f, ledger::kSoil | ledger::kSun, false});
    town::BigDef b;
    b.name = "olive pot";
    b.stuff = ledger::Stuff::OliveSeed;
    b.material = 2;
    b.half = {0.28f, 0.3f, 0.28f};
    b.home = 4;
    w.data.bigs.push_back(b);
}

/// True when a small ball just over (x, y, z) is held up in `layer`.
bool SolidAt(const World& w, float x, float y, float z, int layer)
{
    Vec3 c{x, y + 0.05f, z};
    return w.moments.PushOut(c, 0.1f, layer) > 0.01f;
}

void TestTree()
{
    World w;
    AddPot(w);
    town::Carry c;
    c.Init(w.data);
    c.ApplyTo(w.moments);
    town::ThingBox tree[town::kTreeBoxes];
    CHECK(c.Aged(2).becomes == ledger::Becomes::Nothing && c.TreeBoxes(2, tree) == 0); // in the shade: nothing grows
    CHECK(!SolidAt(w, 3.0f, 2.4f, -9.0f, 1));
    CHECK(Move(w, c, {-4.0f, 0.0f, -9.7f}, {3.0f, 0.0f, -9.8f}) == R::Put && c.SlotOf(2) == 5);
    CHECK(c.Aged(2).becomes == ledger::Becomes::Tree && c.TreeBoxes(2, tree) == 3);
    CHECK(std::fabs(tree[2].centre.y + tree[2].half.y - 2.4f) < 1.0e-4f);           // the crown, last, at 2.4 m
    CHECK(std::fabs(tree[1].centre.y + tree[1].half.y - 1.2f) < 1.0e-4f);           // the limb at 1.2 m
    CHECK(std::fabs(tree[1].centre.x - 3.0f) >= town::kCrownHalf + town::kLimbHalf - 1.0e-4f); // beside the crown, not under it
    CHECK(SolidAt(w, 3.0f, 2.4f, -9.0f, 1) && !SolidAt(w, 3.0f, 2.4f, -9.0f, 0));   // the crown: B only
    CHECK(SolidAt(w, tree[1].centre.x, 1.2f, -9.0f, 1));                            // the limb, a step under it
    dl::scene::SceneObject drawn[16];
    const int n = c.AddDraw(drawn, 0, 16, {0.0f, 0.0f, 0.0f}, {1.0f, 0.0f, 0.0f});
    int treeParts = 0;
    for (int k = 0; k < n; ++k)
    {
        treeParts += drawn[k].layerMask == dl::scene::kLayerB && drawn[k].position[0] > 2.0f && drawn[k].position[2] < -8.0f ? 1 : 0;
    }
    CHECK(treeParts == 3);
    CHECK(Move(w, c, {3.0f, 0.0f, -9.7f}, {-4.0f, 0.0f, -9.8f}) == R::Put && c.TreeBoxes(2, tree) == 0);
    CHECK(!SolidAt(w, 3.0f, 2.4f, -9.0f, 1));
}

void TestAfterBig()
{
    World w;
    const auto mark = [](const char* name, const char* after)
    {
        town::ThingDef d;
        d.name = name;
        d.verb = town::Verb::Read;
        d.item = "Q1";
        d.after = after;
        d.text = "A LINE";
        town::ThingBox b;
        b.worlds = 2u; // in B
        b.centre = {8.0f, 0.5f, 8.0f};
        b.half = {0.1f, 0.1f, 0.1f};
        d.boxes = {b};
        return d;
    };
    w.data.things = {mark("diary", "raw plank"), mark("note", ""), mark("tarred note", "tarred plank")};
    town::Things things;
    things.Init(w.data);
    town::Carry c;
    c.Init(w.data);
    CHECK(!things.Exists(0) && things.Exists(1) && !things.Exists(2)); // before Tell nothing is known to stand
    c.Tell(things);
    CHECK(!things.Exists(0) && things.Exists(1) && things.Exists(2)); // the raw plank in the sun rots; the tarred stands
    CHECK(c.Take({-2.0f, 0.0f, -3.2f}, true, 0, w.moments) == R::Taken);
    c.Tell(things);
    CHECK(!things.Exists(0)); // in the hands: not on a slot, so nothing of it is in B
    Vec3 balls[3];
    Balls({3.0f, 0.0f, -3.2f}, balls);
    CHECK(c.Put({3.0f, 0.0f, -3.2f}, true, 0, balls, 3, kR, w.moments) == R::Put && c.SlotOf(0) == 3);
    c.Tell(things);
    CHECK(things.Exists(0) && things.Exists(1)); // under the roof it stands in B: the thing after it is there
    c.Reset(w.moments);
    c.Tell(things);
    CHECK(!things.Exists(0));
}

int main()
{
    TestStart();
    TestTake();
    TestPut();
    TestLedger();
    TestGroups();
    TestDraw();
    TestReset();
    TestTree();
    TestAfterBig();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
