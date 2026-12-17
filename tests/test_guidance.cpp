// test_guidance.cpp - tests of help when stuck (no window, no GPU): src/scene/Guidance.h, on a small town made here: a
// door that opens (z -40) and four marks to read: two of the question Q4 (z 20 and z 60), one of Q2 (z 90) and one of Q2
// that is there only after the door is open (z 30).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_guidance.cpp -o test_guidance
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only guidance
// What is checked: 1. the goal: the nearest mark that exists and has not been read; a mark that is there only after
//   a door is open is not a goal before; after a mark is read the nearest of the same question comes first, even when
//   a mark of another question is nearer; when every mark is read there is no goal; a restart brings the first goal
//   back 2. the time without progress: it grows while the body stands still, progress puts it back to nothing, and it
//   stands still while the body does not walk 3. progress: a body that keeps reaching new ground is never idle; one
//   that stands or goes round in one place is; a new goal starts the count again
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Guidance.h"
#include "scene/Moments.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace
{

using dl::Vec3;
namespace tn = dl::town;

constexpr float kR = 0.35f; // the radius of the body

enum Thing
{
    kDoor = 0,
    kMark20 = 1,
    kMark60 = 2,
    kMark90 = 3,
    kLate = 4,
};

/// A town of a door and four marks (see the header).
struct World
{
    tn::TownData town;
    tn::TriMesh island;
    tn::Moments moments;
    tn::Things things;
    tn::Traces traces;
    tn::Guidance guidance;

    static tn::ThingDef Make(const char* name, tn::Verb verb, float z, const char* item = "", const char* after = "")
    {
        tn::ThingDef d;
        d.name = name;
        d.verb = verb;
        d.item = item;
        d.after = after;
        d.text = "A LINE.";
        d.handle = {0.0f, 1.1f, z};
        d.boxes.push_back({0, 3, 0, {0.0f, 1.0f, z + 3.0f}, {0.1f, 0.1f, 0.1f}, 0.0f});
        d.boxes.push_back({1, 3, 0, {0.0f, 1.0f, z + 3.0f}, {1.0f, 1.0f, 0.2f}, 0.0f});
        return d;
    }

    World() : moments(&island)
    {
        town.materials.push_back(tn::Material{});
        town.things.push_back(Make("door", tn::Verb::Open, -40.0f));
        town.things.push_back(Make("mark20", tn::Verb::Read, 20.0f, "Q4"));
        town.things.push_back(Make("mark60", tn::Verb::Read, 60.0f, "Q4"));
        town.things.push_back(Make("mark90", tn::Verb::Read, 90.0f, "Q2"));
        town.things.push_back(Make("late", tn::Verb::Read, 30.0f, "Q2", "door"));
        island.Build();
        things.Init(town);
        things.ApplyTo(moments);
        guidance.Init(town);
    }
    World(const World&) = delete;
    World& operator=(const World&) = delete;

    /// E at the handle of the thing, standing there in A.
    void Use(int thing)
    {
        const tn::ThingDef& d = town.things[static_cast<std::size_t>(thing)];
        const Vec3 feet{d.handle.x, d.handle.y - 1.1f, d.handle.z};
        const Vec3 balls[1] = {{0.0f, -100.0f, 0.0f}};
        things.Use(feet, balls, 1, kR, 0, moments, traces);
    }

    /// Runs `seconds` in steps of 0.1 s with the body at `feet`.
    void Stand(float seconds, const Vec3& feet, bool walking = true)
    {
        for (int i = 0; i < static_cast<int>(std::lround(seconds * 10.0f)); ++i)
        {
            guidance.Update(0.1f, feet, things, walking);
        }
    }
};

void TestGoal()
{
    World w;
    const Vec3 at{0.0f, 0.0f, 0.0f};
    w.guidance.Update(0.1f, at, w.things, true);
    CHECK(w.guidance.Goal() == kMark20); // the nearest mark; the door is not a mark, the late mark is not there yet
    // reading it: the nearest mark of the same question comes first, even when one of another question is nearer
    w.Use(kMark20);
    CHECK(w.things.IsRead(kMark20) && w.things.LastRead() == "Q4");
    w.guidance.Update(0.1f, {0.0f, 0.0f, 85.0f}, w.things, true);
    CHECK(w.guidance.Goal() == kMark60); // (the mark of Q2 at z 90 is 5 m away; Q4 is the question read last)
    w.Use(kMark60);
    w.guidance.Update(0.1f, at, w.things, true);
    CHECK(w.guidance.Goal() == kMark90); // no mark of Q4 left: any question
    // a mark that comes with a door: not a goal before, a goal (the nearest) after
    w.Use(kDoor);
    w.guidance.Update(0.1f, {0.0f, 0.0f, 25.0f}, w.things, true);
    CHECK(w.guidance.Goal() == kMark90); // the goal stays until it is read
    w.Use(kMark90);
    w.guidance.Update(0.1f, {0.0f, 0.0f, 25.0f}, w.things, true);
    CHECK(w.guidance.Goal() == kLate && w.things.LastRead() == "Q2");
    w.Use(kLate);
    w.guidance.Update(0.1f, at, w.things, true);
    CHECK(w.guidance.Goal() == -1); // every mark read: no goal
    // a restart: nothing is read, the first goal comes back
    w.things.Reset(w.moments, w.traces);
    w.guidance.Update(0.1f, at, w.things, true);
    CHECK(w.guidance.Goal() == kMark20 && w.things.LastRead().empty());
}

void TestIdle()
{
    World w;
    const Vec3 start{0.0f, 0.0f, 0.0f}; // the first mark is 20 m north
    w.guidance.Update(0.1f, start, w.things, true);
    w.Stand(31.0f, start); // standing still is no progress: the time grows
    CHECK(w.guidance.IdleSeconds() > 30.0f && w.guidance.IdleSeconds() < 31.5f);
    // progress puts it back: new ground and a closer approach on the way to the mark
    for (int i = 1; i <= 6; ++i)
    {
        w.Stand(1.0f, {0.0f, 0.0f, 7.0f * static_cast<float>(i) * 0.3f});
    }
    CHECK(w.guidance.IdleSeconds() < 1.5f);
    // time stands still while the body does not walk (the map is open)
    World p;
    p.guidance.Update(0.1f, start, p.things, true);
    p.Stand(100.0f, start, false);
    CHECK(p.guidance.IdleSeconds() < 1.0f);
}

void TestProgress()
{
    {
        World w; // always new ground: never idle
        const Vec3 begin{0.0f, 0.0f, -60.0f};
        w.guidance.Update(0.1f, begin, w.things, true);
        float idle = 0.0f;
        for (int step = 0; step < 40; ++step)
        {
            w.Stand(5.0f, {0.0f, 0.0f, -60.0f + 7.0f * static_cast<float>(step)});
            idle = std::max(idle, w.guidance.IdleSeconds());
        }
        CHECK(idle < 6.0f);
    }
    {
        World w; // going round in one cell is not progress
        const Vec3 begin{0.0f, 0.0f, 0.0f};
        w.guidance.Update(0.1f, begin, w.things, true);
        w.Stand(2.0f, begin);
        for (int i = 0; i < 40; ++i)
        {
            w.Stand(1.0f, {static_cast<float>(i % 2) * 2.0f, 0.0f, static_cast<float>((i / 2) % 2) * 2.0f});
        }
        CHECK(w.guidance.IdleSeconds() > 35.0f);
    }
    {
        World w; // a mark read: the count starts again on the next goal
        const Vec3 at{0.0f, 0.0f, 0.0f};
        w.guidance.Update(0.1f, at, w.things, true);
        w.Stand(40.0f, at);
        CHECK(w.guidance.IdleSeconds() > 30.0f);
        w.Use(kMark20);
        w.Stand(0.2f, at);
        CHECK(w.guidance.Goal() == kMark60 && w.guidance.IdleSeconds() < 1.0f);
    }
}

} // namespace

int main()
{
    TestGoal();
    TestIdle();
    TestProgress();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
