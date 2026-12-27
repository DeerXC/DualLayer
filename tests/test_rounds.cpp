// test_rounds.cpp - the rounds of the people of the town and what they carry (src/scene/Rounds.h, src/render/HeldThings.h; no window, no GPU).
// What is checked:
//   1. the table: each kind of wrong row is refused with its line, and the rounds of before are kept
//   2. a round: no step and no turn jumps, the way is walked at its pace, what is carried changes at half time, and its end is its start
//   3. a walker stops for Nagi before them, stands, and goes on when she is gone; nobody else's stay is held up
//   4. while a picture of the story is on nobody walks in close before its eye; who is in it walks out
//   5. the things: each wrong part is refused; a thing gets a joint of its own and is nothing when it is not carried
//   6. data/rounds.tsv in the town: every thing and every loop is there, nobody is in two places at once, every way has a floor under it and
//      room round it, and in a quarter of an hour of each moment nobody walks through anybody
//   7. in the shots of data/opening.tsv and ending.tsv, started at any time of a round, the rule of 4 holds; no place of work is near a knot of
//      data/ties.tsv, whose shot has its eye anywhere round it
// test_rounds plan <noon|evening|night> x0 z0 x1 z1 y prints the free ground between, a cell of 0.5 m a letter, for the drawing of ways.
// test_rounds where <noon|evening|night> s0 s1 step prints where everybody is and what they do so many seconds after the moment was entered.
// Returns 1 when a check fails.

#include "check.h"
#include "shipped_town.h"
#include "render/HeldThings.h"
#include "scene/BeatPlaces.h"
#include "scene/FramedShot.h"
#include "scene/Moments.h"
#include "scene/Rounds.h"
#include "scene/SceneData.h"
#include "scene/Scenery.h"
#include "scene/Stands.h"
#include "scene/Talk.h"
#include "scene/Things.h"
#include "scene/Ties.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

namespace
{

using dl::Vec3;
using dl::day::Day;
using dl::day::Moment;
using dl::rounds::CloseBefore;
using dl::rounds::Now;
using dl::rounds::Round;
using dl::rounds::Rounds;

constexpr float kFrame = 1.0f / 60.0f;
constexpr float kDegree = 0.017453293f;

const char* const kTwo = "anna\tnoon\t\t0 0 0\t90\tstoop\t4\tcrate\t1.2\t0 0 6; 5 0 6\n"
                         "anna\tnoon\t\t5 0 10\t90\tstand\t6\t\t1.2\t5 0 6; 0 0 6\n";

float Apart(const Vec3& a, const Vec3& b)
{
    return std::hypot(a.x - b.x, a.z - b.z);
}

void TestTable()
{
    Rounds r;
    std::string error;
    CHECK(r.Parse(kTwo, error) && r.All().size() == 1 && r.All()[0].steps.size() == 2);
    const std::string good = "anna\tnoon\t\t0 0 0\t0\tstand\t4\t\t1\t\n";
    for (const char* fault : {"bert\tnoon\t\t0 0 0\t0\tstand\t4\t\t1\n", "bert\tdawn\t\t0 0 0\t0\tstand\t4\t\t1\t\n", "bert\tnoon\tno_flag\t0 0 0\t0\tstand\t4\t\t1\t\n",
                              "bert\tnoon\t\t0 0\t0\tstand\t4\t\t1\t\n", "bert\tnoon\t\t0 0 0\tx\tstand\t4\t\t1\t\n", "bert\tnoon\t\t0 0 0\t0\t\t4\t\t1\t\n",
                              "bert\tnoon\t\t0 0 0\t0\tstand\t-1\t\t1\t\n", "bert\tnoon\t\t0 0 0\t0\tstand\t4\t\t0\t\n", "bert\tnoon\t\t0 0 0\t0\tstand\t4\t\t1\t1 2\n"})
    {
        CHECK(!r.Parse(good + fault, error) && error.find("line 2:") == 0 && r.All()[0].steps.size() == 2);
    }
    CHECK(!r.Parse(good + "bert\tnoon\t\t0 0 0\t0\tstand\t4\t\t1\t\n" + good, error)); // the places of anna stand apart
    CHECK(!r.Parse("anna\tnoon\t\t0 0 0\t0\tstand\t0\t\t1\t\n", error));                // it takes no time
}

/// The fastest step and the fastest turn of a round, UNITS: m/s and degrees a second; where the turn is.
Vec3 Fastest(const Round& round, float& pace, float& turn)
{
    pace = turn = 0.0f;
    Vec3 at{};
    const float whole = round.Seconds();
    Now before = round.At(0.0f);
    for (float t = kFrame; t < whole + 1.0f; t += kFrame)
    {
        const Now now = round.At(t);
        pace = std::max(pace, Apart(now.feet, before.feet) / kFrame);
        const float turned = std::fabs(std::remainder(now.yaw - before.yaw, 360.0f * kDegree)) / kDegree / kFrame;
        at = turned > turn ? now.feet : at;
        turn = std::max(turn, turned);
        before = now;
    }
    return at;
}

/// UNITS: radians a round turns on the spot.
float OnTheSpot(const Round& round)
{
    float all = 0.0f;
    for (const dl::rounds::Step& s : round.steps)
    {
        all += std::fabs(s.out) + std::fabs(s.in);
    }
    return all;
}

void TestRound()
{
    Rounds rounds;
    std::string error;
    CHECK(rounds.Parse(kTwo, error));
    const Round round = rounds.All()[0];
    float pace = 0.0f;
    float turn = 0.0f;
    Fastest(round, pace, turn);
    CHECK(pace > 1.0f && pace < 1.25f);
    CHECK(turn < 240.0f);
    CHECK(std::fabs(round.Seconds() - (4.0f + 6.0f + 2.0f * (15.0f / 1.2f + dl::rounds::kGathers) + OnTheSpot(round) / dl::rounds::kTurns)) < 0.01f);
    // facing 90, the way going off to 0: what is over kBends is turned before the first step, the body where it was
    const float spot = 1.5707963f - dl::rounds::kBends;
    CHECK(std::fabs(round.steps[0].out + spot) < 0.001f);
    const Now turned = round.At(4.0f + spot / dl::rounds::kTurns);
    CHECK(Apart(turned.feet, round.At(0.0f).feet) < 0.001f && std::fabs(turned.yaw - dl::rounds::kBends) < 0.01f && turned.walks);
    CHECK(round.At(1.0f).carries.empty() && round.At(3.0f).carries == "crate" && round.At(8.0f).carries == "crate");
    const float there = 4.0f + round.steps[0].Walks();
    CHECK(!round.At(there + 0.1f).walks && round.At(there + 0.1f).carries == "crate" && round.At(there + 5.0f).carries.empty());
    CHECK(round.At(1.0f).does == "stoop" && round.At(10.0f).does == "stand" && round.At(10.0f).walks);
    CHECK(Apart(round.At(round.Seconds() - 0.001f).feet, round.At(0.0f).feet) < 0.01f);
    CHECK(round.At(there - 0.01f).left < 0.01f);
}

/// What is laid down stays where it is until it is taken up again, also over the end of the round.
void TestLying()
{
    const std::string rows = "a\tnoon\t\t0 0 0\t0\tstoop\t2\tcrate\t1\t\n"
                             "a\tnoon\t\t10 0 0\t90\tstoop\t2\t\t1\t\n"
                             "a\tnoon\t\t10 0 0\t90\tstoop\t2\tcrate\t1\t\n"
                             "a\tnoon\t\t0 0 0\t0\tstoop\t2\t\t1\t\n";
    Rounds rounds;
    std::string error;
    CHECK(rounds.Parse(rows, error));
    const Round round = rounds.All()[0];
    const float there = round.Changes(1);
    CHECK(round.Lies(5.0f).thing.empty() && round.Lies(there - 0.2f).thing.empty());
    CHECK(std::fabs(round.Lies(there).share - 0.5f) < 0.01f && round.Lies(there + 1.0f).share == 1.0f);
    CHECK(Apart(round.Lies(there + 1.0f).feet, {10.0f, 0.0f, 0.0f}) < 0.01f && round.Lies(round.Changes(2) + 0.2f).thing.empty());
    CHECK(round.Lies(round.Seconds() - 0.01f).share == 1.0f && round.Lies(0.1f).share == 1.0f && round.Lies(1.2f).thing.empty());
}

void TestMeeting()
{
    Rounds rounds;
    std::string error;
    CHECK(rounds.Parse(kTwo, error));
    Day day;
    const Vec3 away{100.0f, 0.0f, 100.0f};
    rounds.Update(0.0f, Moment::Noon, day, away);
    CHECK(rounds.There(Moment::Noon, day).size() == 1 && rounds.There(Moment::Evening, day).empty());
    while (!rounds.There(Moment::Noon, day)[0].now.walks || rounds.There(Moment::Noon, day)[0].now.left > 10.0f || rounds.There(Moment::Noon, day)[0].now.left < 8.0f)
    {
        rounds.Update(kFrame, Moment::Noon, day, away);
    }
    const Now met = rounds.There(Moment::Noon, day)[0].now;
    const Vec3 her{met.feet.x + std::sin(met.yaw), 0.0f, met.feet.z + std::cos(met.yaw)};
    for (int f = 0; f < 120; ++f)
    {
        rounds.Update(kFrame, Moment::Noon, day, her);
    }
    const Now stopped = rounds.There(Moment::Noon, day)[0].now;
    CHECK(Apart(stopped.feet, met.feet) < 0.4f && Apart(stopped.feet, her) > 0.5f && stopped.does == "stand");
    for (int f = 0; f < 120; ++f)
    {
        rounds.Update(kFrame, Moment::Noon, day, away);
    }
    CHECK(Apart(rounds.There(Moment::Noon, day)[0].now.feet, stopped.feet) > 1.5f);
    // who is talked to waits, wherever they are
    CHECK(rounds.There(Moment::Noon, day)[0].stays == !rounds.There(Moment::Noon, day)[0].now.walks);
    for (int f = 0; f < 60; ++f)
    {
        rounds.Update(kFrame, Moment::Noon, day, away, "anna");
    }
    const Vec3 talks = rounds.There(Moment::Noon, day)[0].now.feet;
    rounds.Update(1.0f, Moment::Noon, day, away, "anna");
    CHECK(rounds.There(Moment::Noon, day)[0].stays && Apart(rounds.There(Moment::Noon, day)[0].now.feet, talks) < 0.05f);
}

void TestSight()
{
    Rounds rounds;
    std::string error;
    CHECK(rounds.Parse(kTwo, error));
    const Day day;
    const Vec3 away{100.0f, 0.0f, 100.0f};
    const auto feet = [&] { return rounds.There(Moment::Noon, day)[0].now.feet; };
    const auto run = [&](float seconds, const dl::rounds::Sight& sight)
    {
        for (float t = 0.0f; t < seconds; t += kFrame)
        {
            rounds.Update(kFrame, Moment::Noon, day, away, "", sight);
        }
    };
    const dl::rounds::Sight sight{true, {-2.0f, 1.5f, 3.0f}, 90.0f * kDegree}; // across the first stretch of the way there
    CHECK(CloseBefore(sight, {0.0f, 0.0f, 3.0f}) && !CloseBefore(sight, {2.5f, 0.0f, 3.0f}) && !CloseBefore(sight, {-3.0f, 0.0f, 3.0f}));
    CHECK(!CloseBefore(sight, {0.0f, 0.0f, 6.0f}) && !CloseBefore(sight, {0.0f, -5.0f, 3.0f}) && !CloseBefore({false, sight.eye, sight.yaw}, {0.0f, 0.0f, 3.0f}));
    rounds.Update(0.0f, Moment::Noon, day, away);
    while (Apart(feet(), {0.0f, 0.0f, 0.0f}) > 0.01f) // at the first place, before the picture
    {
        rounds.Update(kFrame, Moment::Noon, day, away);
    }
    run(12.0f, sight);
    CHECK(!CloseBefore(sight, feet()) && feet().z < 1.0f);
    run(3.0f, {});
    CHECK(CloseBefore(sight, feet())); // it is over: they go on
    run(5.0f, sight);
    CHECK(!CloseBefore(sight, feet()) && Apart(feet(), {0.0f, 0.0f, 0.0f}) > 4.0f); // they were in the next one: they went out of it
}

void TestThings()
{
    using dl::held::Thing;
    std::vector<Thing> things;
    std::string error;
    const std::string good = "broom\trightHand\tright\trod\t8a6a42\t0 0 -0.8 0 0 0.5 0.012 0.012\nbroom\trightHand\tright\tbox\tc0a060\t0 0 -0.9 0.3 0.05 0.2\n";
    CHECK(dl::held::Parse(good, things, error) && things.size() == 1 && things[0].parts.size() == 2);
    for (const char* fault : {"x\trightHand\tright\trod\t8a6a42\t0 0 0 1 1 1\n", "x\trightHand\tleft\tbox\t8a6a42\t0 0 0 1 1 1\n", "x\trightHand\tright\tcone\t8a6a42\t0 0 0 1 1 1\n",
                              "x\trightHand\tright\tcord\t8a6a42\t0 0 0 1 1 1\n", "x\trightHand\tright\tbox\t8a6a\t0 0 0 1 1 1\n", "x\trightHand\tright\tbox\t8a6a42\n"})
    {
        CHECK(!dl::held::Parse(good + fault, things, error) && error.find("line 3:") == 0 && things.empty());
    }
    CHECK(dl::held::Parse("stick\tleftHand\tdrum+brace 0 1\trod\t8a6a42\t0 0 0 0 0 0.3 0.01 0.01\n", things, error) && things[0].loops == std::vector<std::string>({"drum", "brace"}));
    CHECK(dl::held::Parse(good, things, error) && things[0].loops.empty());
    dl::SkinModel model;
    dl::SkinJoint hand;
    hand.name = "rightHand";
    hand.parent = -1;
    hand.localBind.m[3][1] = 1.2f; // the place of the file is counted from the ground, wherever the hand is
    hand.inverseBind.m[3][1] = -1.2f;
    model.joints.push_back(hand);
    CHECK(dl::held::Attach(model, things[0], error) && model.joints.size() == 2 && !model.vertices.empty());
    // every corner lies on its rod or box, its normal is of length one
    for (const dl::SkinnedVertex& v : model.vertices)
    {
        CHECK(std::fabs(std::hypot(v.normal[0], v.normal[1], v.normal[2]) - 1.0f) < 1e-3f);
        CHECK(v.position[2] > -1.01f && v.position[2] < 0.51f && std::fabs(v.position[0]) < 0.16f && std::fabs(v.position[1]) < 0.03f);
    }
    std::vector<dl::Affine> skin(2);
    dl::held::Show(model, {"broom"}, skin);
    CHECK(skin[1].m[0][0] == 1.0f);
    dl::held::Show(model, {"", "broom"}, skin);
    CHECK(skin[1].m[0][0] == 1.0f);
    dl::held::Show(model, {""}, skin);
    CHECK(skin[1].m[0][0] == 0.0f && skin[1].m[3][0] == 0.0f && skin[0].m[0][0] == 1.0f);
}

/// The town of one moment, as somebody walks in it.
struct Ground
{
    dl::town::TriMesh island;
    std::array<dl::town::TriMesh, dl::scene::kStateCount> props;
    dl::town::Moments moments;
    dl::town::Things things;

    Ground() : island(Town().BuildMesh(dl::town::TownData::kBase)), props(Town().BuildProps()), moments(&island, props)
    {
        things.Init(Town());
        things.ApplyTo(moments);
    }
    bool Floor(const Vec3& at, int state, float& y) const { return moments.FloorAt(at.x, at.z, at.y + 0.5f, at.y - 0.5f, state, y); }
    /// Whether a body as wide as `radius` stands free at `at`, from the knee to the shoulder.
    bool Free(const Vec3& at, float radius, int state) const
    {
        for (const float high : {0.55f, 0.95f, 1.35f})
        {
            Vec3 c{at.x, at.y + high, at.z};
            moments.PushOut(c, radius, state);
            if (Apart(c, at) > 0.02f)
            {
                return false;
            }
        }
        return true;
    }
};

int StateOf(Moment moment)
{
    return dl::scene::SceneryOf(moment).state;
}

/// Whether the keys of `person` have the loop.
bool Knows(const std::string& person, const std::string& loop)
{
    std::string keys;
    std::string error;
    return dl::tsv::ReadFile(("data/motion/" + person + ".toml").c_str(), keys, error) && keys.find("[loop." + loop + "]") != std::string::npos;
}

void TestShipped()
{
    Rounds rounds;
    std::vector<dl::held::Thing> things;
    std::string rows;
    std::string error;
    CHECK(rounds.Load("data/rounds.tsv", error));
    CHECK(dl::tsv::ReadFile("data/held.tsv", rows, error) && dl::held::Parse(rows, things, error));
    dl::talk::Talks people;
    dl::stand::Stands stands;
    CHECK(people.Load("data/people.tsv", "data/talk.tsv", error) && stands.Load("data/stands.tsv", people, error));
    static const Ground ground;
    for (const Round& r : rounds.All())
    {
        const int state = StateOf(r.moment);
        const auto say = [&](const char* what, const Vec3& at) { std::printf("  %s: %s at %.2f %.2f %.2f\n", r.person.c_str(), what, at.x, at.y, at.z); };
        float pace = 0.0f;
        float turn = 0.0f;
        const Vec3 fastest = Fastest(r, pace, turn);
        CHECK(turn < 240.0f);
        if (turn >= 240.0f)
        {
            std::printf("  %.0f degrees a second:", turn);
            say("turns", fastest);
        }
        for (const dl::rounds::Step& s : r.steps)
        {
            const bool known = Knows(r.person, s.does);
            const bool held = s.carries.empty() || std::any_of(things.begin(), things.end(), [&](const dl::held::Thing& t) { return t.name == s.carries; });
            CHECK(known && held);
            if (!known || !held)
            {
                say(known ? s.carries.c_str() : s.does.c_str(), s.feet);
            }
            // what is laid down is taken up again, from where it lies, and nothing comes out of the air
            const std::size_t i = static_cast<std::size_t>(&s - r.steps.data());
            const dl::rounds::Step& before = r.steps[(i + r.steps.size() - 1) % r.steps.size()];
            const std::size_t up = r.TakenUp(i);
            const bool lays = !before.carries.empty() && before.carries != s.carries;
            const bool lies = !lays || (up != i && Apart(r.steps[up].feet, s.feet) < 0.01f && std::fabs(r.steps[up].yaw - s.yaw) < 0.01f);
            const bool found = s.carries.empty() || s.carries == before.carries || std::any_of(r.steps.begin(), r.steps.end(), [&](const dl::rounds::Step& o) { return r.TakenUp(static_cast<std::size_t>(&o - r.steps.data())) == i && &o != &s; });
            CHECK(lies && found);
            // only what both hands carry can lie: the rest has no place on the ground
            CHECK(!lays || std::any_of(things.begin(), things.end(), [&](const dl::held::Thing& t) { return t.name == before.carries && t.joint == dl::held::kHands; }));
            if (!lies || !found)
            {
                say(lies ? "takes up what is not there" : "leaves a thing for good", s.feet);
            }
            CHECK(s.Metres() < 0.01f || s.Metres() > 1.0f); // a way too short to gather pace in
            for (float m = 0.0f; m < s.Metres(); m += 0.2f)
            {
                const Vec3 at = CutAt(s, m);
                float y = 0.0f;
                const bool floor = ground.Floor(at, state, y) && std::fabs(y - at.y) < 0.06f;
                const bool fits = m < 0.5f || s.Metres() - m < 0.5f || ground.Free(at, 0.24f, state); // at a place they may touch what they work at
                CHECK(floor && fits);
                if (!floor)
                {
                    say("no floor", {at.x, y, at.z});
                }
                if (!fits)
                {
                    say("no room", at);
                }
            }
        }
    }
    const Vec3 away{0.0f, -100.0f, 0.0f};
    for (const Moment moment : {Moment::Noon, Moment::Evening, Moment::Night})
    {
        std::vector<std::string> flags = dl::day::Threads();
        flags.push_back("");
        for (const std::string& flag : flags)
        {
            Day day;
            if (!flag.empty())
            {
                day.Set(flag);
            }
            const auto standing = stands.There(moment, day);
            rounds.Update(0.0f, moment, day, away);
            for (const auto& [round, now, lies, stays] : rounds.There(moment, day))
            {
                for (const dl::stand::Stand* const stand : standing)
                {
                    CHECK(stand->person != round->person);
                    if (stand->person == round->person)
                    {
                        std::printf("  %s stands and goes about (%s)\n", stand->person.c_str(), flag.c_str());
                    }
                }
            }
            float least = 9.0f;
            for (int f = 0; f < 15 * 60 * 10; ++f)
            {
                rounds.Update(0.1f, moment, day, away);
                const auto there = rounds.There(moment, day);
                for (std::size_t a = 0; a < there.size(); ++a)
                {
                    const auto near = [&](const std::string& who, const Vec3& feet)
                    {
                        const float d = std::fabs(feet.y - there[a].now.feet.y) < 1.5f ? Apart(feet, there[a].now.feet) : 9.0f;
                        if (d < 0.5f && d < least)
                        {
                            std::printf("  %s and %s %.2f m apart at %.1f %.1f (%s)\n", there[a].round->person.c_str(), who.c_str(), d, feet.x, feet.z, flag.c_str());
                        }
                        least = std::min(least, d);
                    };
                    for (std::size_t b = 0; b < a; ++b)
                    {
                        near(there[b].round->person, there[b].now.feet);
                    }
                    for (const dl::stand::Stand* const stand : standing)
                    {
                        near(stand->person, stand->feet);
                    }
                }
            }
            CHECK(least > 0.5f);
        }
    }
}

/// The pictures of the story against the ways of the town.
void TestShots()
{
    Rounds rounds;
    std::string error;
    CHECK(rounds.Load("data/rounds.tsv", error));
    dl::tie::Ties ties;
    dl::beats::BeatPlaces opening;
    dl::beats::BeatPlaces ending;
    CHECK(ties.Load("data/ties.tsv", error) && opening.Load("data/opening.tsv", error) && ending.Load("data/ending.tsv", error));
    constexpr float kFromKnot = 2.6f; // UNITS: metres: the eye of its shot is at 2.3 (TownSession::ShowKnot)
    float nearest = 99.0f;
    for (const Round& r : rounds.All())
    {
        for (const dl::rounds::Step& s : r.steps)
        {
            for (const dl::tie::Line& line : ties.All())
            {
                for (const dl::tie::Place& p : line.places)
                {
                    if (line.bare)
                    {
                        break; // no rope: it is set down without a picture
                    }
                    const float away = std::fabs(p.knot.y - s.feet.y) < 3.0f ? Apart(p.knot, s.feet) : 99.0f;
                    nearest = std::min(nearest, away);
                    CHECK(away > kFromKnot);
                    if (away <= kFromKnot)
                    {
                        std::printf("  %s works %.2f m from the knot %s\n", r.person.c_str(), static_cast<double>(away), p.name.c_str());
                    }
                }
            }
        }
    }
    std::vector<dl::beats::Shot> shots = opening.Shots();
    shots.insert(shots.end(), ending.Shots().begin(), ending.Shots().end());
    CHECK(shots.size() > 30);
    float closest = 99.0f;
    const Day day;
    for (const Moment moment : {Moment::Noon, Moment::Evening})
    {
        for (const dl::beats::Shot& shot : shots)
        {
            const dl::rounds::Sight sight{true, shot.eye, dl::LookAt(shot.eye, shot.at).yaw};
            rounds.Update(0.0f, Moment::Night, day, {}); // the moment is entered anew
            for (int start = 0; start < 40; ++start)
            {
                for (int f = 0; f < 30; ++f) // three seconds between two pictures
                {
                    rounds.Update(0.1f, moment, day, {0.0f, -100.0f, 0.0f});
                }
                std::vector<char> inside;
                for (int f = 0; f < 80; ++f)
                {
                    const auto there = rounds.There(moment, day);
                    inside.resize(there.size(), 1); // of the first frame: who is in it already is let out
                    for (std::size_t i = 0; i < there.size(); ++i)
                    {
                        const bool close = CloseBefore(sight, there[i].now.feet);
                        const bool entered = close && inside[i] == 0 && f > 10; // WHY not the first second: who is at the edge as it begins needs a step to stop
                        CHECK(!entered);
                        if (entered)
                        {
                            std::printf("  %s walks into %s\n", there[i].round->person.c_str(), shot.name.c_str());
                        }
                        inside[i] = close;
                        if (!close && std::fabs(there[i].now.feet.y + 1.0f - shot.eye.y) < 2.5f)
                        {
                            const Vec3& w = there[i].now.feet;
                            const float ahead = (w.x - shot.eye.x) * std::sin(sight.yaw) + (w.z - shot.eye.z) * std::cos(sight.yaw);
                            closest = ahead > 0.0f && std::fabs((w.x - shot.eye.x) * std::cos(sight.yaw) - (w.z - shot.eye.z) * std::sin(sight.yaw)) < 0.8f * ahead ? std::min(closest, ahead) : closest;
                        }
                    }
                    rounds.Update(0.1f, moment, day, {0.0f, -100.0f, 0.0f}, "", sight);
                }
            }
        }
    }
    std::printf("the nearest place of work to a knot %.2f m, the closest walker before a picture %.2f m\n", static_cast<double>(nearest), static_cast<double>(closest));
}

int Where(char** args)
{
    Moment moment = Moment::Noon;
    Rounds rounds;
    std::string error;
    if (!dl::day::MomentOf(args[0], moment) || !rounds.Load("data/rounds.tsv", error))
    {
        std::printf("%s\n", error.c_str());
        return 1;
    }
    const float first = static_cast<float>(std::atof(args[1]));
    const float last = static_cast<float>(std::atof(args[2]));
    const float step = std::max(kFrame, static_cast<float>(std::atof(args[3])));
    const Vec3 away{0.0f, -100.0f, 0.0f};
    rounds.Update(0.0f, moment, Day{}, away);
    float next = first;
    for (int f = 0; static_cast<float>(f) * kFrame <= last; ++f)
    {
        if (static_cast<float>(f) * kFrame >= next)
        {
            next += step;
            for (const auto& [round, now, lies, stays] : rounds.There(moment, Day{}))
            {
                std::printf("%.2f %s %.2f %.2f %.2f %.0f %s %s %s %s\n", static_cast<double>(static_cast<float>(f) * kFrame), round->person.c_str(), now.feet.x, now.feet.y, now.feet.z,
                            now.yaw / kDegree, now.walks ? "walks" : now.does.c_str(), now.carries.empty() ? "-" : now.carries.c_str(), now.walks ? "way" : "place", lies.thing.empty() ? "-" : lies.thing.c_str());
            }
        }
        rounds.Update(kFrame, moment, Day{}, away);
    }
    return 0;
}

int Plan(char** args)
{
    Moment moment = Moment::Noon;
    if (!dl::day::MomentOf(args[0], moment))
    {
        return 1;
    }
    float n[5];
    for (int k = 0; k < 5; ++k)
    {
        n[k] = static_cast<float>(std::atof(args[1 + k]));
    }
    const Ground ground;
    for (float z = n[3]; z >= n[1]; z -= 0.5f)
    {
        std::printf("%7.1f ", z);
        for (float x = n[0]; x <= n[2]; x += 0.5f)
        {
            float y = 0.0f;
            const Vec3 at{x, n[4], z};
            const bool floor = ground.Floor(at, StateOf(moment), y);
            std::printf("%c", !floor ? ' ' : !ground.Free({x, y, z}, 0.24f, StateOf(moment)) ? '#' : std::fabs(y - n[4]) < 0.05f ? '.' : y > n[4] ? '+' : '-');
        }
        std::printf("\n");
    }
    return 0;
}

} // namespace

int main(int argc, char** argv)
{
    if (argc == 8 && std::strcmp(argv[1], "plan") == 0)
    {
        return Plan(argv + 2);
    }
    if (argc == 6 && std::strcmp(argv[1], "where") == 0)
    {
        return Where(argv + 2);
    }
    TestTable();
    TestRound();
    TestLying();
    TestMeeting();
    TestSight();
    TestThings();
    TestShipped();
    TestShots();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
