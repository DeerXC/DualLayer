// test_castplay.cpp - what a person plays (src/app/CastPlay.h).
// Checks:
//   1. an act begins after the rest, is played once to its end, and the loop goes on from its first pose; no pose jumps
//   2. two together: every second act is one for two, and it is said so; the answer begins when it is owed
//   3. who listens begins an act of the listeners, where they have one, and none of their own
//   4. Nagi near, or a line: nothing begins, an act on its way is let go, and what was owed is forgotten
//   5. a change that begins within another one starts from the pose that is shown
//   6. a walk begins no act; a person without clips plays nothing
//   7. Nagi is greeted once as she comes near before them, to the end though she comes nearer, and again only when she has been away
// Build and run (from the repository root):
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_castplay.cpp src/app/CastPlay.cpp src/render/SkinClip.cpp src/render/SkinModel.cpp src/render/Material.cpp src/core/Config.cpp -o test_castplay
#include "app/CastPlay.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

int g_checks = 0;
int g_failed = 0;

#define CHECK(condition)                                         \
    do                                                           \
    {                                                            \
        ++g_checks;                                              \
        if (!(condition))                                        \
        {                                                        \
            ++g_failed;                                          \
            std::printf("FAIL line %d: %s\n", __LINE__, #condition); \
        }                                                        \
    } while (false)

constexpr float kFrame = 1.0f / 60.0f;
using Begun = dl::CastPlay::Begun;

/// A clip of `seconds` that shows itself by how far the hips rise: from 0 up to `high` in the middle and back.
dl::SkinClip Clip(const char* name, float seconds, float high, float metres = 0.0f)
{
    dl::SkinClip c;
    c.name = name;
    c.fps = 30.0f;
    c.frames = static_cast<int>(seconds * c.fps) + 1;
    c.loopMetres = metres;
    c.joints = {0};
    for (int f = 0; f < c.frames; ++f)
    {
        c.rise.push_back(high * std::sin(3.1415927f * static_cast<float>(f) / static_cast<float>(c.frames - 1)));
        c.side.push_back(0.0f);
        c.travel.push_back(0.0f);
        c.heading.push_back(0.0f);
        c.turns.push_back({});
    }
    return c;
}

const std::vector<dl::SkinClip> kClips = {Clip("stand", 4.0f, 0.01f), Clip("stand_1", 2.0f, 0.1f),       Clip("stand_2", 2.0f, 0.1f),
                                          Clip("stand_ask", 2.0f, 0.1f), Clip("stand_answer", 2.0f, 0.1f), Clip("listen_1", 2.0f, 0.1f),
                                          Clip("walk", 1.0f, 0.01f, 1.0f), Clip("talk", 4.0f, 0.01f)};
const dl::cast::Rest kRest{1.0f, 2.0f};

dl::CastPlay Standing(const char* name = "teru")
{
    dl::CastPlay play;
    play.Start(name, 1);
    play.Loop(&kClips[0]);
    return play;
}

/// Goes on until an act is on; what has begun.
Begun UntilActs(dl::CastPlay& play, const dl::CastPlay::Around& around)
{
    for (int f = 0; f < 600; ++f)
    {
        const Begun begun = play.MoveOn(kClips, around, 0.0f, kFrame);
        if (play.Acts())
        {
            return begun;
        }
    }
    CHECK(false);
    return Begun::Nothing;
}

void TestAlone()
{
    dl::CastPlay play = Standing();
    float before = play.Pose().rise;
    float most = 0.0f;
    int acts = 0;
    bool acted = false;
    for (int f = 0; f < 3600; ++f)
    {
        CHECK(play.MoveOn(kClips, {false, false, false, kRest}, 0.0f, kFrame) == Begun::Nothing);
        const float rise = play.Pose().rise;
        most = std::max(most, std::fabs(rise - before));
        before = rise;
        acts += play.Acts() && !acted ? 1 : 0;
        acted = play.Acts();
        CHECK(!play.WithCompany());
    }
    CHECK(most < 0.006f);            // the act itself goes 0.0026 in a frame, and the change into it adds to that
    CHECK(acts >= 15 && acts <= 20); // a minute of acts of 2 s, 1 to 2 s apart
}

void TestTwo()
{
    dl::CastPlay one = Standing("crowd_b");
    int asks = 0;
    for (int act = 0; act < 6; ++act)
    {
        const bool asked = UntilActs(one, {false, false, true, kRest}) == Begun::Ask;
        CHECK(asked == one.WithCompany());
        asks += asked ? 1 : 0;
        while (one.Acts())
        {
            one.MoveOn(kClips, {false, false, true, kRest}, 0.0f, kFrame);
        }
    }
    CHECK(asks == 3);
    dl::CastPlay other = Standing("crowd_c");
    CHECK(other.Free());
    other.Owe("_answer", 1.0f);
    CHECK(!other.Free() && other.WithCompany()); // the head turns before the answer comes
    int frames = 0;
    while (!other.Acts() && frames < 200)
    {
        other.MoveOn(kClips, {false, false, true, kRest}, 0.0f, kFrame);
        ++frames;
    }
    CHECK(frames >= 59 && frames <= 61);
    while (other.Acts())
    {
        other.MoveOn(kClips, {false, false, true, {50.0f, 60.0f}}, 0.0f, kFrame);
    }
    other.MoveOn(kClips, {false, false, true, {50.0f, 60.0f}}, 0.0f, kFrame);
    CHECK(!other.WithCompany());
    // the one who asked lets go before the answer: it is not given; an answer that has begun is played to its end
    CHECK(UntilActs(one, {false, false, true, kRest}) == Begun::Ask && one.MoveOn(kClips, {true, false, true, kRest}, 0.0f, kFrame) == Begun::LetGo);
    other.Owe("_answer", 1.0f);
    other.LetOff();
    CHECK(other.Free() && !other.WithCompany());
    other.Owe("listen_1", 0.2f);
    other.LetOff();
    CHECK(!other.Free()); // that is owed to nobody
    // whom one asks has a clip to answer with
    const std::vector<dl::SkinClip> mute(kClips.begin(), kClips.begin() + 4);
    CHECK(Standing().CanAnswer(kClips) && !Standing().CanAnswer(mute));
}

void TestListen()
{
    dl::CastPlay play = Standing();
    CHECK(UntilActs(play, {false, true, false, kRest}) == Begun::Listen);
    dl::CastPlay deaf = Standing();
    const std::vector<dl::SkinClip> without(kClips.begin(), kClips.begin() + 3);
    for (int f = 0; f < 600; ++f)
    {
        CHECK(deaf.MoveOn(without, {false, true, true, kRest}, 0.0f, kFrame) == Begun::Nothing); // no clip to ask or to listen with
        CHECK(!deaf.Acts()); // and no act of the working day while she sings
    }
}

void TestNagi()
{
    const dl::CastPlay::Around near{true, false, true, kRest};
    for (const int into : {5, 90}) // within the change into the act, and past it
    {
        dl::CastPlay play = Standing();
        UntilActs(play, {false, false, true, kRest});
        for (int f = 0; f < into; ++f)
        {
            play.MoveOn(kClips, {false, false, true, kRest}, 0.0f, kFrame);
        }
        float before = play.Pose().rise;
        float most = 0.0f;
        for (int f = 0; f < 600; ++f)
        {
            const Begun begun = play.MoveOn(kClips, near, 0.0f, kFrame);
            CHECK((begun == Begun::Nothing || (f == 0 && begun == Begun::LetGo)) && !play.Acts() && !play.WithCompany());
            const float rise = play.Pose().rise;
            most = std::max(most, std::fabs(rise - before));
            before = rise;
        }
        CHECK(most < 0.008f); // let go in half a second
    }
    dl::CastPlay play = Standing();
    play.Owe("_answer", 1.0f);
    play.MoveOn(kClips, near, 0.0f, kFrame);
    CHECK(play.Free() && !play.WithCompany());
}

void TestGreeting()
{
    std::vector<dl::SkinClip> clips = kClips;
    clips.push_back(Clip("stand_greet", 2.0f, 0.1f));
    const auto at = [](float metres, bool faces) { return dl::CastPlay::Around{metres < 3.5f, false, false, {500.0f, 900.0f}, -1.0f, metres, faces}; };
    dl::CastPlay play = Standing();
    const auto greetings = [&](float metres, bool faces, int frames)
    {
        int begun = 0;
        for (int f = 0; f < frames; ++f)
        {
            const bool before = play.Greets();
            play.MoveOn(clips, at(metres, faces), 0.0f, kFrame);
            begun += play.Greets() && !before ? 1 : 0;
        }
        return begun;
    };
    CHECK(greetings(9.0f, true, 60) == 0);  // too far
    CHECK(greetings(5.0f, false, 60) == 0); // behind them
    CHECK(greetings(5.0f, true, 30) == 1);
    CHECK(play.Greets() && greetings(2.0f, true, 60) == 0 && play.Greets()); // she comes nearer: it goes on
    CHECK(greetings(2.0f, true, 60) == 0 && !play.Greets());                 // over
    CHECK(greetings(9.0f, true, 60) == 0 && greetings(5.0f, true, 60) == 0); // she was not away
    CHECK(greetings(20.0f, true, 10) == 0 && greetings(5.0f, true, 10) == 1);
}

/// A line begins some frames after an act was let go, or into the act: two changes, the second within the first.
void TestCutIn()
{
    for (const int into : {10, 90})
    {
        for (const int later : {0, 4, 15})
        {
            dl::CastPlay play = Standing();
            UntilActs(play, {false, false, true, kRest});
            float before = play.Pose().rise;
            float most = 0.0f;
            for (int f = 0; f < 200; ++f)
            {
                const bool near = f >= into;
                if (f >= into + later)
                {
                    play.Loop(&kClips[7]);
                }
                play.MoveOn(kClips, {near, false, true, kRest}, 0.0f, kFrame);
                const float rise = play.Pose().rise;
                most = std::max(most, std::fabs(rise - before));
                before = rise;
            }
            CHECK(most < 0.011f); // 0.1 m in 0.3 s is 0.0083 in a frame at the most; the oldest pose dropped at once was up to 0.1
        }
    }
}

void TestWalk()
{
    dl::CastPlay play;
    play.Start("sora", 1);
    CHECK(play.MoveOn(kClips, {false, false, false, kRest}, 0.0f, kFrame) == Begun::Nothing && play.Now() == nullptr && !play.Free());
    play.Loop(&kClips[6]);
    for (int f = 0; f < 1200; ++f)
    {
        play.MoveOn(kClips, {false, false, false, kRest}, 0.02f, kFrame);
        CHECK(!play.Acts());
    }
}

} // namespace

int main()
{
    TestAlone();
    TestTwo();
    TestListen();
    TestNagi();
    TestGreeting();
    TestCutIn();
    TestWalk();
    std::printf("castplay: %d checks passed, %d failed\n", g_checks - g_failed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
