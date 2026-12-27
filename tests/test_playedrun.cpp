// test_playedrun.cpp - tests of a played run as it goes on (no window, no GPU): src/app/PlayedRun.h.
// What is checked: an input step comes once, in its frame or the first after it, and in the script's order; a report comes apart from
// the input; a picture belongs to its own frame alone; a run taken up later leaves out what stands before, except whether the
// words are drawn; a walk passes its points, comes back to its way, ends at the last one, and gives up after 3 s without one; a film's eye starts at the view of
// the game, ends at its own, and keeps the game's view under it, a second one too.
// Returns 1 when a check fails.

#include "check.h"
#include "app/PlayedRun.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

using namespace dl;
using Kind = script::Step::Kind;

script::PlayedRun RunOf(const std::string& text)
{
    std::vector<script::Step> steps;
    std::string error;
    CHECK(script::Parse(text, steps, error));
    script::PlayedRun run;
    run.Set(std::move(steps));
    return run;
}

void TestSteps()
{
    CHECK(!script::PlayedRun{}.Active() && script::PlayedRun{}.Overlay());
    script::PlayedRun run = RunOf("1 down W\n1 report first\n1 picture a.png\n1 overlay 0\n3 up W\n9 close\n");
    CHECK(run.Active() && run.NextInput() == nullptr && run.NextReport() == nullptr && run.Pictures().empty()); // frame 0
    run.NextFrame();
    std::string order;
    while (const script::Step* step = run.NextInput())
    {
        order += step->kind == Kind::Down ? 'd' : step->kind == Kind::Report ? 'r' : step->kind == Kind::Picture ? 'p' : 'o';
    }
    CHECK(order == "drpo" && !run.Overlay());
    const script::Step* report = run.NextReport();
    CHECK(report != nullptr && report->label == "first" && run.NextReport() == nullptr);
    CHECK(run.Pictures().size() == 1 && run.Pictures()[0]->label == "a.png");
    run.NextFrame();
    CHECK(run.NextInput() == nullptr && run.Pictures().empty());
}

/// The script's clock stands in a wait: the steps after it, the reports and the pictures come once she is free, and at last without it.
void TestWait()
{
    script::PlayedRun run = RunOf("1 wait\n2 report free\n2 picture a.png\n2 down W\n3 wait\n9 close\n");
    run.NextFrame();
    const script::Step* step = run.NextInput();
    CHECK(step != nullptr && step->kind == Kind::Wait && run.NextInput() == nullptr);
    CHECK(!run.NextFrame() && run.Look(false) && run.NextInput() == nullptr && run.NextReport() == nullptr && run.Pictures().empty() && run.Frame() == 1);
    CHECK(run.Look(true) && run.NextInput() == nullptr && run.NextFrame() && run.Frame() == 2);
    CHECK(run.NextReport() != nullptr && run.Pictures().size() == 1);
    CHECK(run.NextInput()->kind == Kind::Report && run.NextInput()->kind == Kind::Picture && run.NextInput()->kind == Kind::Down);
    run.NextFrame();
    CHECK(run.NextInput()->kind == Kind::Wait);
    for (int i = 0; i < script::PlayedRun::kWaitFrames; ++i)
    {
        CHECK(run.Look(false) && !run.NextFrame());
    }
    CHECK(!run.Look(false) && run.Look(false) && run.NextFrame() && run.Frame() == 4); // told once, and the script goes on
}

void TestSkip()
{
    script::PlayedRun run = RunOf("1 down W\n2 overlay 0\n4 report old\n5 report new\n5 up W\n9 close\n");
    run.SkipTo(5);
    const script::Step* step = run.NextInput();
    CHECK(run.Frame() == 5 && !run.Overlay() && step != nullptr && step->kind == Kind::Report && step->label == "new");
    const script::Step* report = run.NextReport();
    CHECK(report != nullptr && report->label == "new");
}

void TestWalk()
{
    using State = script::GuidedWalk::State;
    script::GuidedWalk walk;
    CHECK(!walk.Start({}, 0) && walk.Update({}, 1).state == State::None);
    CHECK(walk.Start({{0.0f, 0.0f, 0.1f}, {2.0f, 0.0f, 0.0f}, {2.0f, 5.0f, 2.0f}}, 10));
    script::GuidedWalk::Step step = walk.Update({0.0f, 0.0f, 0.0f}, 11); // the first point is passed where she stands
    CHECK(step.state == State::On && step.point == 2 && std::fabs(step.yaw - 1.5708f) < 0.06f);
    step = walk.Update({2.0f, 0.0f, 0.0f}, 60);
    CHECK(step.state == State::On && step.point == 3 && std::fabs(step.yaw) < 0.001f); // the height of a point does not count
    step = walk.Update({2.0f, 0.0f, 1.9f}, 90);
    CHECK(step.state == State::There && step.frames == 80 && walk.Update({}, 91).state == State::None);
    CHECK(walk.Start({{0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, 9.0f}}, 95)); // a long leg, and she has come off it by a metre
    CHECK(walk.Update({0.0f, 0.0f, 0.0f}, 96).state == State::On);
    CHECK(std::fabs(walk.Update({1.0f, 0.0f, 2.0f}, 97).yaw + 0.7854f) < 0.001f); // back to the way a metre ahead, not to its far end
    CHECK(walk.Start({{9.0f, 0.0f, 0.0f}}, 100));
    CHECK(walk.Update({}, 100 + script::GuidedWalk::kStillFrames).state == State::On);
    CHECK(walk.Update({}, 101 + script::GuidedWalk::kStillFrames).state == State::Held);
    CHECK(walk.Start({{9.0f, 0.0f, 0.0f}}, 100)); // held by the game for 300 frames: the three seconds count from the last of them
    walk.Waits(400);
    CHECK(walk.Update({}, 400 + script::GuidedWalk::kStillFrames).state == State::On);
    CHECK(walk.Update({}, 401 + script::GuidedWalk::kStillFrames).state == State::Held);

    // somebody stands on the middle one of three points: she comes no nearer than 0.55 m to it, and goes round
    walk.Start({{0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, 0.5f}, {0.0f, 0.0f, 1.0f}, {0.0f, 0.0f, 1.5f}, {0.0f, 0.0f, 2.0f}}, 0);
    Vec3 her{0.0f, 0.0f, 0.0f};
    State state = State::On;
    for (int frame = 1; frame < 400 && state == State::On; ++frame)
    {
        step = walk.Update(her, frame);
        state = step.state;
        her.x += 0.05f * std::sin(step.yaw);
        her.z += 0.05f * std::cos(step.yaw);
        const float dx = her.x;
        const float dz = her.z - 1.0f;
        const float off = std::hypot(dx, dz);
        if (off < 0.55f)
        {
            her = {off > 0.0f && std::fabs(dx) > 0.01f ? dx * 0.55f / off : 0.06f, 0.0f, 1.0f + (off > 0.0f ? dz * 0.55f / off : -0.55f)};
        }
    }
    CHECK(state == State::There);
}

void TestFilm()
{
    script::FilmEye film;
    CHECK(!film.Active());
    const CameraPose game{{1.0f, 2.0f, 3.0f}, 0.5f, 0.0f};
    film.Start(game, {{5.0f, 2.0f, 3.0f}, 0.5f, 0.0f}, 2.0f);
    CHECK(film.Active() && film.Under().eye.x == 1.0f);
    CHECK(film.View(game, 0.0f).eye.x == 1.0f && std::fabs(film.View(game, 1.0f).eye.x - 3.0f) < 0.001f);
    const CameraPose walked{{1.5f, 2.0f, 3.0f}, 0.5f, 0.0f};
    CHECK(std::fabs(film.View(walked, 9.0f).eye.x - 5.0f) < 0.001f && film.Under().eye.x == 1.5f);
    film.Start({{5.0f, 2.0f, 3.0f}, 0.5f, 0.0f}, {{7.0f, 0.0f, 0.0f}, 0.0f, 0.0f}, 0.0f); // a cut: the game's view is still the one under it
    CHECK(film.Under().eye.x == 1.5f && film.View(walked, 0.0f).eye.x == 7.0f);
}

} // namespace

int main()
{
    TestSteps();
    TestWait();
    TestSkip();
    TestWalk();
    TestFilm();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
