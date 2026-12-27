// test_commandline.cpp - the options of a run and the lists of shots (src/app/CommandLine.h), read without a window.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_commandline.cpp src/app/CommandLine.cpp src/core/Config.cpp src/core/Log.cpp -o test_commandline
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only commandline
// What is checked: a run without an option is the plain game at the size of the config; each kind of option lands in its field; an option without its
// value, or with a wrong one, changes nothing; the first --adapter and the first test count; --start with and without the pitch; --shot with and
// without a frame; the lines of a list: a moment, a ripple, the lights and the sail, notes, and lines that cannot be read; --log.
#include "check.h"

#include "app/CommandLine.h"
#include "scene/SceneData.h"

#include <cstdio>
#include <fstream>
#include <string>
#include <vector>

namespace
{

dl::Options Parsed(std::vector<const char*> words)
{
    words.insert(words.begin(), "DualLayer.exe");
    return dl::ParseOptions(static_cast<int>(words.size()), words.data(), dl::Config{});
}

void TestOptions()
{
    const dl::Options none = Parsed({});
    CHECK(none.width == 1600 && none.height == 900);
    CHECK(!none.played && !none.list && !none.title && !none.story && !none.view && none.shots.empty());
    CHECK(!none.adapter && !none.save && !none.startState && none.selfTest == dl::SelfTest::None);

    CHECK(Parsed({"--adapter", "1", "--adapter", "2"}).adapter == 1);
    CHECK(!Parsed({"--adapter"}).adapter);
    CHECK(Parsed({"--sound-test", "--photo-test"}).selfTest == dl::SelfTest::Sound);

    const dl::Options size = Parsed({"--size", "1920x1080"});
    CHECK(size.width == 1920 && size.height == 1080);
    CHECK(Parsed({"--size", "wide"}).width == 1600 && Parsed({"--size", "0x5"}).height == 900);

    const dl::Options level = Parsed({"--start", "1", "2.5", "-3", "0.5", "--title"});
    CHECK(level.startCount == 4 && level.start[2] == -3.0f && level.title && level.view);
    const dl::Options tilted = Parsed({"--start", "1", "2.5", "-3", "0.5", "-0.2"});
    CHECK(tilted.startCount == 5 && tilted.start[4] == -0.2f);
    CHECK(Parsed({"--start", "1", "2"}).startCount == 0);

    CHECK(Parsed({"--moment", "night"}).startState == dl::scene::kStateStorm);
    CHECK(Parsed({"--moment", "noon"}).startState == dl::scene::kStateNoon);
    CHECK(Parsed({"--moment", "dawn"}).startState == dl::scene::kStateEvening);

    const dl::Options play = Parsed({"--play", "keys.txt", "out.txt", "--save", "s.txt"});
    CHECK(play.played && play.playScript == "keys.txt" && play.playOut == "out.txt" && play.save == "s.txt");
    CHECK(!Parsed({"--play", "keys.txt"}).played);
    CHECK(Parsed({"--done", "crate", "--done", "bell"}).done.size() == 2);
    CHECK(Parsed({"--skin-file", "a.dls"}).skinTest);
}

void TestShots()
{
    const std::vector<dl::Shot> one = dl::ReadShots(Parsed({"--shot", "a.png", "30", "--shot", "b.png", "--title"}));
    CHECK(one.size() == 2 && one[0].path == "a.png" && one[0].frames == 30 && one[1].frames == 120 && one[1].moment.empty());

    const char* const path = "build/tests/commandline_list.txt";
    {
        std::ofstream list(path);
        list << "# a note\n\n"
                "p0 noon 120\n"
                "p1 evening>night 60 1 2 3 0.5\n"
                "p2 clear=0.5 60 1 2 3 0.5 -0.1\n"
                "p3 clear=1+0.6 60\n"
                "p4 A 60\n"      // no moment of that name
                "p5 noon\n"      // no count
                "p6 noon 60 1 2\n"; // half a start
    }
    const dl::Options options = Parsed({"--shots", path});
    CHECK(options.list);
    const std::vector<dl::Shot> shots = dl::ReadShots(options);
    CHECK(shots.size() == 4);
    if (shots.size() == 4)
    {
        CHECK(shots[0].scenery == shots[0].target && shots[0].scenery.state == dl::scene::kStateNoon && shots[0].startCount == 0);
        CHECK(shots[1].scenery.state == dl::scene::kStateEvening && shots[1].target.state == dl::scene::kStateStorm && shots[1].startCount == 4);
        CHECK(shots[2].lightsOut == 0.5f && shots[2].sailLight < 0.0f && shots[2].startCount == 5 && shots[2].start[4] == -0.1f);
        CHECK(shots[3].lightsOut == 1.0f && shots[3].sailLight == 0.6f);
        CHECK(shots[0].frames == 120 && shots[0].seconds == 0.0);
    }
    const std::vector<dl::Shot> views = dl::ReadShots(Parsed({"--perf", path, "out.txt"}));
    CHECK(views.size() == 4 && views[0].seconds == 120.0);
    std::remove(path);
    CHECK(dl::ReadShots(options).empty()); // a list that is not there
}

void TestLog()
{
    const char* const with[] = {"DualLayer.exe", "--title", "--log", "logs/two.log"};
    CHECK(std::string(dl::LogPath(4, with)) == "logs/two.log");
    CHECK(std::string(dl::LogPath(3, with)) == "logs/dual.log"); // --log without a file
}

} // namespace

int main()
{
    TestOptions();
    TestShots();
    TestLog();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
