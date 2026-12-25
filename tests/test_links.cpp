// test_links.cpp - tests of the ways that are not walked (no window, no GPU): src/scene/Links.h.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_links.cpp -o test_links
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only links
// What is checked:
//   1. the table: a link both ways and one way, one without a place, and the faults that are refused with their line
//   2. the offer: near the end, on its floor and turned to it; not on arriving
//   3. a fade: she is moved once, while the picture is black, in short frames and in one long one; a ladder: its progress and her height on it, up and down, and no black
//   4. data/links.tsv loads, each of its verbs is a prompt, and the tower goes up and down
// tests/test_route.cpp holds the ends of the links to the floors of the town.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Links.h"
#include "scene/Prompts.h"

#include <cmath>
#include <cstdio>
#include <string>

namespace
{

using dl::link::Kind;
using dl::link::Links;
using dl::link::Passage;
using dl::link::Way;

constexpr float kStep = 1.0f / 60.0f;
constexpr float kEast = 1.5707963f;
constexpr float kWest = -kEast;
// a door in the west at x 0, its other side 10 m up, looking out to the north
constexpr const char* kDoor = "door\tfade\t0 1 0 270\t5 11 5 0\tGO UP\tGO DOWN\t-\n";
constexpr const char* kLadder = "rungs\tladder\t0 1 0 0\t0 4.6 0 0\tGO UP\tGO DOWN\t-\n";

void TestTable()
{
    Links links;
    std::string error;
    CHECK(links.Parse(std::string("# a comment\n") + kDoor + kLadder, error) && links.Ways().size() == 4);
    const Way& back = links.Ways()[1];
    CHECK(back.name == "door" && back.verb == "GO DOWN" && back.from.feet.y == 11.0f && back.to.feet.y == 1.0f);
    CHECK(std::fabs(std::remainder(back.to.yaw - kEast, 2.0f * 3.14159265f)) < 1.0e-3f); // out of the door she looks away from it
    CHECK(links.Ways()[2].kind == Kind::Ladder);

    Links other;
    CHECK(other.Parse("slide\tfade\t0 1 0 270\t5 11 5 0\tGO DOWN\t-\t-\n", error) && other.Ways().size() == 1); // one way
    CHECK(other.Parse("later\tladder\t?\t0 1 0 0\tGO UP\tGO DOWN\t-\n", error) && other.Ways().empty());        // no place yet

    const char* const faults[] = {"door\tfade\t0 1 0 270\t5 11 5 0\tGO UP\n",        // five columns
                                  "door\tjump\t0 1 0 270\t5 11 5 0\tGO UP\t-\t-\n",     // no such kind
                                  "door\tfade\t0 1 0\t5 11 5 0\tGO UP\t-\t-\n",         // no yaw
                                  "door\tfade\t0 1 0 270 1\t5 11 5 0\tGO UP\t-\t-\n",   // a number too many
                                  "door\tfade\t0 1 0 270\t5 11 5 0\t\t-\t-\n"};         // no prompt
    for (const char* fault : faults)
    {
        CHECK(!links.Parse(std::string("# a comment\n") + fault, error) && error.rfind("line 2", 0) == 0 && links.Ways().size() == 4);
    }
    CHECK(!links.Parse(std::string(kDoor) + kDoor, error) && error.rfind("line 2", 0) == 0); // given twice
}

void TestOffer()
{
    Links links;
    std::string error;
    CHECK(links.Parse(kDoor, error));
    const auto verb = [&links](const dl::Vec3& feet, float yaw)
    {
        const Way* way = links.Offer(feet, yaw);
        return way != nullptr ? way->verb : std::string();
    };
    CHECK(verb({0.5f, 1.0f, 0.3f}, kWest) == "GO UP");
    CHECK(verb({0.5f, 1.0f, 0.3f}, kWest + 4.0f * kEast + 0.8f) == "GO UP"); // the yaw of the camera counts on over a turn
    CHECK(verb({0.5f, 1.0f, 0.3f}, kWest + 1.2f).empty());                   // turned away
    CHECK(verb({1.0f, 1.0f, 0.0f}, kWest).empty());                          // too far
    CHECK(verb({0.0f, 2.0f, 0.0f}, kWest).empty());                          // on a stair over it
    for (const Way& way : links.Ways())
    {
        CHECK(links.Offer(way.from.feet, way.from.yaw) == &way);
        CHECK(links.Offer(way.to.feet, way.to.yaw) == nullptr); // a second E as she arrives does not take her back
    }
}

/// A row that asks for another link: closed or open by what she has gone there by.
void TestAfter()
{
    const std::string table = std::string(kLadder) + "first\tfade\t9 1 0 0\t9 5 0 90\tGO UP\t-\t!rungs\n" + "later\tfade\t9 1 0 0\t9 9 0 90\tGO UP\t-\trungs\n";
    Links links;
    std::string error;
    CHECK(links.Parse(table, error) && links.Ways().size() == 4);
    const auto way = [&links]
    {
        const Way* offered = links.Offer({9.0f, 1.0f, 0.0f}, 0.0f);
        return offered != nullptr ? offered->name : std::string();
    };
    CHECK(way() == "first");
    links.Take(links.Ways()[1]); // down the ladder only
    CHECK(way() == "first");
    links.Take(links.Ways()[0]); // up it
    CHECK(way() == "later");
    links.Take(links.Ways()[0]);
    CHECK(way() == "later");
    links.Restart(); // another game
    CHECK(way() == "first" && links.Ways().size() == 4);
    CHECK(!links.Parse("lost\tfade\t9 1 0 0\t9 5 0 90\tGO UP\t-\t!nothing\n", error) && links.Ways().size() == 4); // no such link
}

void TestFade()
{
    Links links;
    std::string error;
    CHECK(links.Parse(std::string(kDoor) + kLadder, error));
    Passage passage;
    CHECK(!passage.Busy() && passage.Black() == 0.0f && !passage.Update(kStep));
    passage.Begin(links.Ways()[0]);
    int moves = 0;
    int frames = 0;
    float before = 0.0f;
    float most = 0.0f; // the largest change of the black in a frame: it never jumps
    while (passage.Busy() && frames < 600)
    {
        passage.Begin(links.Ways()[1]); // pressed again: nothing
        if (passage.Update(kStep))
        {
            ++moves;
            CHECK(passage.Black() == 1.0f);
        }
        most = std::max(most, std::fabs(passage.Black() - before));
        before = passage.Black();
        ++frames;
    }
    CHECK(moves == 1 && passage.Taken().verb == "GO UP" && passage.Black() == 0.0f && passage.Progress() == 1.0f);
    CHECK(frames > 55 && frames < 72 && most < 0.1f); // 1.05 s

    passage.Begin(links.Ways()[0]);
    CHECK(passage.Update(5.0f) && passage.Busy() && passage.Black() == 1.0f); // a frame of 5 s: still moved in the black
}

void TestLadder()
{
    Links links;
    std::string error;
    CHECK(links.Parse(kLadder, error));
    Passage passage;
    passage.Begin(links.Ways()[0]);
    float progress = 0.0f;
    int frames = 0;
    bool moved = false;
    while (!moved && frames < 6000)
    {
        moved = passage.Update(kStep);
        CHECK(passage.Progress() >= progress && passage.Black() == 0.0f);
        progress = passage.Progress();
        ++frames;
    }
    CHECK(moved && !passage.Busy() && progress == 1.0f && std::abs(frames - static_cast<int>(3.6f / dl::link::kClimb / kStep)) < 5); // 3.6 m
    CHECK(std::fabs(passage.Height() - 3.6f) < 1.0e-4f);

    passage.Begin(links.Ways()[1]); // down again: the height falls evenly from the top to the foot
    CHECK(std::fabs(passage.Height() - 3.6f) < 1.0e-4f);
    float height = passage.Height();
    while (passage.Busy())
    {
        passage.Update(kStep);
        CHECK(passage.Height() <= height && std::fabs(passage.Height() - 3.6f * (1.0f - passage.Progress())) < 1.0e-4f);
        height = passage.Height();
    }
    CHECK(std::fabs(height) < 1.0e-4f);
}

void TestData()
{
    Links links;
    std::string error;
    const bool loaded = links.Load("data/links.tsv", error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
    }
    bool up = false;
    bool down = false;
    // the ladder and the trap under it lead down whether she has been up the ladder or not; the way from the gallery comes with it
    const auto offered = [&links](const char* name)
    {
        for (const Way& way : links.Ways())
        {
            if (way.name == name && way.verb == "GO DOWN")
            {
                return links.Offer(way.from.feet, way.from.yaw) == &way;
            }
        }
        return false;
    };
    CHECK(offered("lamp_ladder") && offered("tower_down") && !offered("gallery_down"));
    links.Take(links.Ways()[0]);
    CHECK(offered("lamp_ladder") && offered("tower_down") && !offered("gallery_down"));
    for (const Way& way : links.Ways())
    {
        if (way.name == "lamp_ladder")
        {
            links.Take(way);
        }
    }
    CHECK(offered("lamp_ladder") && offered("tower_down") && offered("gallery_down"));
    for (const Way& way : links.Ways())
    {
        CHECK(dl::prompt::KindOf(way.verb, dl::prompt::Kind::Count) != dl::prompt::Kind::Count);
        CHECK(links.Offer(way.to.feet, way.to.yaw) == nullptr); // arriving, she is not offered the way back at once
        up = up || (way.name == "tower_up" && way.verb == "GO UP" && way.to.feet.y > way.from.feet.y);
        down = down || (way.name == "tower_down" && way.verb == "GO DOWN" && way.to.feet.y < way.from.feet.y);
    }
    CHECK(up && down);
}

} // namespace

int main()
{
    TestTable();
    TestOffer();
    TestAfter();
    TestFade();
    TestLadder();
    TestData();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
