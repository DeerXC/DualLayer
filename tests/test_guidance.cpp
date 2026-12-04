// test_guidance.cpp - tests of the help of the game, the lantern as compass (no window, no GPU): src/scene/Guidance.h
// and src/scene/Flame.h, on a small town made here: a door that opens (z -40) and four marks to read: two of the
// question Q1 (z 20 and z 60), one of Q2 (z 90) and one of Q2 that is there only after the door is open (z 30).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_guidance.cpp -o test_guidance
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only guidance
// What is checked: 1. the goal: the nearest mark that exists and has not been read; a mark that is there only after
//   a door is open is not a goal before; after a mark is read the nearest of the same question comes first, even when
//   a mark of another question is nearer; when every mark is read there is no goal, the flame stands upright and H
//   does nothing; none when the guidance is off 2. the flame: upright and calm at the start and while the player
//   goes somewhere new; after idleSeconds without progress leaning toward the goal (its bearing) by leanDegrees with
//   some sparks, after ghostAfterSeconds further and restless; calm again after progress; upright at the goal; the
//   same for the lantern set down 3. progress: a body that keeps reaching new ground is
//   never idle; one that stands or goes round in one place is; a new goal starts the count again 4. H: the first
//   press raises the lantern and sweeps a beam for sweepSeconds; a second press puts it away unless the player has
//   been stuck for ghostAfterSeconds, when it shows a frame round the mark and a line to it for ghostSeconds; a mark
//   read puts everything away; nothing without a goal or without room in the table 5. the flame as objects (embers):
//   the one that stays, and five that drift toward the bearing, further when the lean is more, and only some of them
//   unless it is restless; the avatar and the set-down lantern carry it
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Guidance.h"
#include "scene/Lantern.h"
#include "scene/Moments.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TownPlayer.h"
#include "scene/TriMesh.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Vec3;
using namespace dl::scene;
namespace tn = dl::town;

constexpr float kR = 0.35f; // the radius of the body

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

float Degrees(float radians)
{
    return radians * 57.29578f;
}

enum Thing
{
    kDoor = 0,
    kMark20 = 1,
    kMark60 = 2,
    kMark90 = 3,
    kLate = 4,
};

/// A town of a door and four marks (see the header). The platform of the lantern is a floor of A.
struct World
{
    tn::TownData town;
    tn::TriMesh a;
    tn::TriMesh b;
    tn::Moments moments;
    tn::Things things;
    tn::Traces traces;
    tn::Lantern lantern;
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

    explicit World(const tn::GuidanceSettings& settings = {}) : moments(&a, &b)
    {
        town.materials.push_back(tn::Material{});
        town.things.push_back(Make("door", tn::Verb::Open, -40.0f));
        town.things.push_back(Make("mark20", tn::Verb::Read, 20.0f, "Q1"));
        town.things.push_back(Make("mark60", tn::Verb::Read, 60.0f, "Q1"));
        town.things.push_back(Make("mark90", tn::Verb::Read, 90.0f, "Q2"));
        town.things.push_back(Make("late", tn::Verb::Read, 30.0f, "Q2", "door"));
        a.Add({-15.0f, 3.0f, 35.0f}, {-15.0f, 3.0f, 45.0f}, {15.0f, 3.0f, 45.0f}); // the platform of the lantern, in A
        a.Add({-15.0f, 3.0f, 35.0f}, {15.0f, 3.0f, 45.0f}, {15.0f, 3.0f, 35.0f});
        a.Build();
        b.Build();
        things.Init(town);
        things.ApplyTo(moments);
        guidance.Init(town, settings);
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
    CHECK(w.things.IsRead(kMark20) && w.things.LastRead() == "Q1");
    w.guidance.Update(0.1f, {0.0f, 0.0f, 85.0f}, w.things, true);
    CHECK(w.guidance.Goal() == kMark60); // (the mark of Q2 at z 90 is 5 m away; Q1 is the question read last)
    w.Use(kMark60);
    w.guidance.Update(0.1f, at, w.things, true);
    CHECK(w.guidance.Goal() == kMark90); // no mark of Q1 left: any question
    // a mark that comes with a door: not a goal before, a goal (the nearest) after
    w.Use(kDoor);
    w.guidance.Update(0.1f, {0.0f, 0.0f, 25.0f}, w.things, true);
    CHECK(w.guidance.Goal() == kMark90); // the goal stays until it is read
    w.Use(kMark90);
    w.guidance.Update(0.1f, {0.0f, 0.0f, 25.0f}, w.things, true);
    CHECK(w.guidance.Goal() == kLate && w.things.LastRead() == "Q2");
    w.Use(kLate);
    w.guidance.Update(0.1f, at, w.things, true);
    CHECK(w.guidance.Goal() == -1);
    // every mark read: no target, the flame stands upright and calm, and H does nothing
    Vec3 target;
    CHECK(!w.guidance.Target(target));
    const tn::Flame f = w.guidance.FlameFrom(at);
    CHECK(f.on && f.tilt == 0.0f && f.sparks == 0.0f);
    w.guidance.Press();
    CHECK(w.guidance.GetTier() == tn::Guidance::Tier::None);
    tn::GuidanceSettings off;
    off.enabled = false;
    World o(off);
    o.guidance.Update(0.1f, at, o.things, true);
    CHECK(o.guidance.Goal() == -1 && !o.guidance.FlameFrom(at).on);
    o.guidance.Press();
    CHECK(o.guidance.GetTier() == tn::Guidance::Tier::None);
    // a restart: nothing is read, the first goal comes back
    w.things.Reset(w.moments, w.traces);
    w.guidance.Update(0.1f, at, w.things, true);
    CHECK(w.guidance.Goal() == kMark20 && w.things.LastRead().empty());
}

void TestFlame()
{
    World w;
    const Vec3 start{0.0f, 0.0f, 0.0f}; // the first mark is 20 m north
    w.guidance.Update(0.1f, start, w.things, true);
    // on, but upright and calm: the first minutes are the player's own
    w.Stand(4.0f, start);
    tn::Flame f = w.guidance.FlameFrom(start);
    CHECK(f.on && f.tilt < 0.02f && f.sparks < 0.02f);
    w.Stand(31.0f, start); // 30 s without progress: it shows the way, gently
    CHECK(w.guidance.IdleSeconds() > 30.0f);
    f = w.guidance.FlameFrom(start);
    CHECK(f.on && Near(f.yaw, 0.0f, 1e-4f));
    CHECK(Near(Degrees(f.tilt), 18.0f, 1.0f) && f.sparks > 0.3f && f.sparks < 0.7f);
    // the bearing follows where the body is: the goal at (0, 20) seen from the east is to the north-west
    f = w.guidance.FlameFrom({20.0f, 0.0f, 20.0f});
    CHECK(Near(f.yaw, -1.5707963f, 1e-3f));
    f = w.guidance.FlameFrom({0.0f, 0.0f, 40.0f});
    CHECK(Near(std::fabs(f.yaw), 3.1415927f, 1e-3f)); // the goal is behind
    // at the goal the flame stands upright; two metres off it leans again
    f = w.guidance.FlameFrom({0.0f, 1.1f, 19.5f});
    CHECK(f.tilt < 0.02f && f.sparks < 0.02f);
    f = w.guidance.FlameFrom({0.0f, 0.0f, 14.0f});
    CHECK(Near(Degrees(f.tilt), 18.0f, 1.0f));
    // restless after 90 s without progress: further, and with more sparks
    w.Stand(62.0f, start);
    CHECK(w.guidance.IdleSeconds() > 90.0f);
    f = w.guidance.FlameFrom(start);
    CHECK(Near(Degrees(f.tilt), 40.0f, 1.5f) && f.sparks > 0.9f);
    // progress calms it: new ground, and it stands upright again
    for (int i = 1; i <= 6; ++i)
    {
        w.Stand(1.0f, {0.0f, 0.0f, 7.0f * static_cast<float>(i) * 0.3f});
    }
    w.Stand(6.0f, {0.0f, 0.0f, 6.0f});
    f = w.guidance.FlameFrom(start);
    CHECK(f.tilt < 0.05f && f.sparks < 0.05f);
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
        World w; // a mark read: the count starts again, and what was shown is put away
        const Vec3 at{0.0f, 0.0f, 0.0f};
        w.guidance.Update(0.1f, at, w.things, true);
        w.Stand(40.0f, at);
        w.guidance.Press();
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::Sweep && w.guidance.IdleSeconds() > 30.0f);
        w.Use(kMark20);
        w.Stand(0.2f, at);
        CHECK(w.guidance.Goal() == kMark60 && w.guidance.GetTier() == tn::Guidance::Tier::None &&
              w.guidance.IdleSeconds() < 1.0f);
    }
}

void TestPress()
{
    const Vec3 at{0.0f, 0.0f, 0.0f};
    SceneObject table[64] = {};
    {
        World w; // first press: the lantern is raised, a beam sweeps, and it ends by itself after 6 s
        w.guidance.Update(0.1f, at, w.things, true);
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::None && w.guidance.AddDraw(table, 0, 64, 0.0f, at) == 0);
        w.guidance.Press();
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::Sweep);
        w.Stand(1.0f, at);
        CHECK(w.guidance.Raise() > 0.9f);
        const int n = w.guidance.AddDraw(table, 0, 64, 1.0f, {0.0f, 1.3f, 0.0f});
        CHECK(n == tn::Guidance::kBeamObjects);
        // the beam settles on the bearing of the goal (here north): its far end is nearer the goal than its start
        w.Stand(4.5f, at);
        const int late = w.guidance.AddDraw(table, 0, 64, 5.5f, {0.0f, 1.3f, 0.0f});
        CHECK(late == tn::Guidance::kBeamObjects && std::fabs(table[late - 1].position[0]) < 2.0f &&
              table[late - 1].position[2] > 10.0f);
        w.Stand(1.5f, at);
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::None && w.guidance.Raise() < 0.5f);
        w.Stand(2.0f, at);
        CHECK(w.guidance.Raise() < 0.05f);
        // a second press during the sweep, before the player has been stuck long enough: put away, not the frame
        w.guidance.Press();
        w.Stand(0.5f, at);
        w.guidance.Press();
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::None);
        w.guidance.Press(); // and a press again starts the sweep again
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::Sweep);
    }
    {
        World w; // stuck for 90 s: the second press shows the mark, a frame round the handle and a line to it
        w.guidance.Update(0.1f, at, w.things, true);
        w.Stand(95.0f, at);
        w.guidance.Press();
        w.guidance.Press();
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::Ghost);
        const Vec3 hand{0.0f, 1.3f, 0.0f};
        const int n = w.guidance.AddDraw(table, 0, 64, 0.0f, hand);
        CHECK(n == tn::Guidance::kGhostObjects);
        // the frame: 12 thin edges within a metre of the handle (0, 0.7, 20); the line: motes between the hand and it
        int edges = 0;
        int motes = 0;
        for (int i = 0; i < n; ++i)
        {
            const bool thin = table[i].scale[0] < 0.1f || table[i].scale[1] < 0.1f || table[i].scale[2] < 0.1f;
            const float dz = std::fabs(table[i].position[2] - 20.0f);
            if (thin && dz <= 1.0f && table[i].scale[0] + table[i].scale[1] + table[i].scale[2] > 1.0f)
            {
                ++edges;
            }
            else if (table[i].scale[0] < 0.1f && table[i].position[2] > 0.0f && table[i].position[2] < 20.0f)
            {
                ++motes;
            }
        }
        CHECK(edges == 12 && motes == 10);
        w.Stand(13.0f, at);
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::None);
        w.guidance.Press();
        w.guidance.Press();
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::Ghost); // still stuck: it can be shown again
        w.guidance.Press();
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::None); // a press while it shows puts it away
    }
    {
        World w; // nothing without room, nothing without a goal
        w.guidance.Update(0.1f, at, w.things, true);
        w.guidance.Press();
        CHECK(w.guidance.AddDraw(table, 60, 64, 0.0f, at) == 60 && w.guidance.AddDraw(nullptr, 0, 64, 0.0f, at) == 0);
        w.Use(kMark20);
        w.Use(kMark60);
        w.Use(kMark90);
        w.guidance.Update(0.1f, at, w.things, true);
        CHECK(w.guidance.Goal() == -1);
        w.guidance.Press();
        CHECK(w.guidance.GetTier() == tn::Guidance::Tier::None);
    }
}

void TestFlameObjects()
{
    SceneObject table[40] = {};
    tn::Flame f;
    f.on = true;
    f.yaw = 0.5f;
    f.tilt = 0.4f;
    f.sparks = 0.0f;
    const Vec3 base{10.0f, 2.0f, 5.0f};
    CHECK(tn::AddFlame(table, 0, 40, base, tn::Flame{}, 0.0f) == 0); // off: nothing
    CHECK(tn::AddFlame(table, 38, 40, base, f, 0.0f) == 38 && tn::AddFlame(nullptr, 0, 40, base, f, 0.0f) == 0);
    const int n = tn::AddFlame(table, 0, 40, base, f, 0.0f);
    CHECK(n == tn::kFlameObjects && tn::kFlameObjects == 6);
    // the ember that stays is over the base, small and lit; the others rise and drift toward the bearing (sin yaw, cos
    // yaw)
    CHECK(Near(table[0].position[0], base.x, 1e-4f) && Near(table[0].position[2], base.z, 1e-4f) &&
          table[0].position[1] > base.y + 0.02f && table[0].scale[0] > 0.02f && table[0].glow > 1.0f);
    int hidden = 0;
    for (int k = 1; k < tn::kFlameObjects; ++k)
    {
        hidden += table[k].scale[0] < 0.001f ? 1 : 0; // an ember that is not shown is too small to be seen
        CHECK(table[k].glow > 1.0f && table[k].shape == ShapeKind::Sphere && table[k].position[1] > base.y);
    }
    CHECK(hidden == 3); // a calm lantern lets two embers go
    f.sparks = 1.0f;
    tn::AddFlame(table, 0, 40, base, f, 0.3f);
    hidden = 0;
    for (int k = 1; k < tn::kFlameObjects; ++k)
    {
        hidden += table[k].scale[0] < 0.001f ? 1 : 0;
    }
    CHECK(hidden == 0); // a restless one lets all five
    // the stream goes toward the bearing, and further when the lean is more: the mean of the way ahead over a whole
    // cycle of the embers
    const auto ahead = [&](float tilt)
    {
        tn::Flame g = f;
        g.tilt = tilt;
        float total = 0.0f;
        int count = 0;
        for (int step = 0; step < 40; ++step)
        {
            tn::AddFlame(table, 0, 40, base, g, 0.1f * static_cast<float>(step));
            for (int k = 1; k < tn::kFlameObjects; ++k)
            {
                const float dx = table[k].position[0] - base.x;
                const float dz = table[k].position[2] - base.z;
                total += dx * std::sin(0.5f) + dz * std::cos(0.5f);
                ++count;
            }
        }
        return total / static_cast<float>(count);
    };
    const float calm = ahead(0.0f);
    const float leaning = ahead(0.4f);
    const float most = ahead(tn::kFlameMaxTilt);
    CHECK(calm < 0.1f && leaning > calm + 0.15f && most > leaning + 0.10f && most < tn::kFlameReach);
    // the set-down lantern carries it
    World w;
    w.lantern.Use({10.0f, 3.0f, 38.5f}, true, {0.0f, 0.0f, 1.0f}, 0, kR, w.moments);
    SceneObject lamp[40] = {};
    CHECK(w.lantern.AddDraw(lamp, 0, 40) == tn::kLanternPlacedObjects);
    CHECK(w.lantern.AddDraw(lamp, 0, 40, &f, 0.0f) == tn::kLanternPlacedObjects + tn::kFlameObjects);
    CHECK(w.lantern.AddDraw(lamp, 0, tn::kLanternPlacedObjects, &f, 0.0f) ==
          tn::kLanternPlacedObjects); // no room for the flame: the lantern alone
    // the avatar carries it, and the arm goes up with the lantern
    dl::Player player;
    SceneObject avatar[128] = {};
    dl::Vec3 lampLow{};
    dl::Vec3 lampHigh{};
    tn::TravellerMesh mesh;
    // (a body that was never put on a floor is in the air: the figure is told that it stands)
    tn::AvatarMotion onTheGround;
    onTheGround.air = 0.0f;
    const int plain = tn::AddTownAvatar(avatar, 0, 128, player, 0.0f, 0.0f, 0.0f, true, nullptr, 0.0f, 0.0f, &lampLow,
                                        &onTheGround, &mesh);
    CHECK(plain == tn::kFigureSlots + tn::kLanternModelObjects);
    const int with =
        tn::AddTownAvatar(avatar, 0, 128, player, 0.0f, 0.0f, 0.0f, true, &f, 1.0f, 0.0f, &lampHigh, &onTheGround,
                          &mesh);
    CHECK(with == plain + tn::kFlameObjects && lampHigh.y > lampLow.y + 0.3f);
    CHECK(tn::AddTownAvatar(avatar, 0, 128, player, 0.0f, 0.0f, 0.0f, false, &f, 1.0f, 0.0f, nullptr,
                            &onTheGround, &mesh) == tn::kFigureSlots); // nothing in the hand: no flame
}

} // namespace

int main()
{
    TestGoal();
    TestFlame();
    TestProgress();
    TestPress();
    TestFlameObjects();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
