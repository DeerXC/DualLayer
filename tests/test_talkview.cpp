// test_talkview.cpp - tests of the view of a talk (no window, no GPU): src/scene/TalkView.h.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_talkview.cpp -o test_talkview
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only talkview
// What is checked: in the open the view that sees both already stays, and one along the line between them turns 40 degrees off it, to
// the nearer side; with a wall on that side it goes to the other; in a narrow place it takes the tight room before the view from
// behind the other one; with nothing open it still ends beside the two. The turn is eased, ends with the mouse and with the talk;
// the middle of the two is reached and left again without a jump.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/TalkView.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Vec3;
using dl::talk::TalkView;

constexpr float kStep = 1.0f / 60.0f;
constexpr Vec3 kHer{0.0f, 0.0f, 0.0f};
constexpr Vec3 kAt{0.0f, 0.0f, 1.4f}; // straight north of her: the line between the two is yaw 0

bool Near(float a, float b)
{
    return std::fabs(std::remainder(a - b, 6.2831853f)) < 1.0e-3f;
}

/// Where the view of a talk ends that begins with `yaw`.
template <class Sees>
float Ends(float yaw, Sees sees)
{
    TalkView view;
    view.Begin(kHer, kAt, yaw, sees);
    for (int i = 0; i < 300; ++i)
    {
        yaw = view.Yaw(yaw, true, kStep);
    }
    return yaw;
}

void TestChoice()
{
    const auto open = [](float, float) { return true; };
    CHECK(Near(Ends(1.0f, open), 1.0f));
    CHECK(Near(Ends(0.1f, open), TalkView::kBeside) && Near(Ends(-0.1f, open), -TalkView::kBeside));
    const auto wallEast = [](float yaw, float) { return std::remainder(yaw, 6.2831853f) < 0.0f; };
    CHECK(Near(Ends(0.1f, wallEast), -TalkView::kBeside));
    const auto sideOnly = [](float yaw, float) { return std::fabs(std::sin(yaw)) > 0.95f; };
    CHECK(std::fabs(std::sin(Ends(0.1f, sideOnly))) > 0.95f);
    const auto narrow = [](float yaw, float room) { return room < 1.5f || std::cos(yaw) < 0.0f; }; // roomy only behind the other one
    CHECK(Near(Ends(0.1f, narrow), TalkView::kBeside));
    const auto behind = [](float yaw, float) { return std::cos(yaw) < -0.5f; };
    CHECK(std::cos(Ends(0.1f, behind)) < -0.5f);
    CHECK(Near(Ends(0.1f, [](float, float) { return false; }), TalkView::kBeside));
}

void TestEase()
{
    const auto open = [](float, float) { return true; };
    TalkView view;
    CHECK(view.Yaw(0.3f, true, kStep) == 0.3f); // no talk has begun
    view.Begin(kHer, kAt, 0.0f, open);
    const float first = view.Yaw(0.0f, true, kStep);
    CHECK(first > 0.0f && first < 0.2f);
    view.HandBack();
    CHECK(view.Yaw(first, true, kStep) == first);
    view.Begin(kHer, kAt, 0.0f, open);
    CHECK(view.Yaw(0.1f, false, kStep) == 0.1f && view.Yaw(0.1f, true, kStep) == 0.1f); // over: it does not go on

    Vec3 last{};
    float greatest = 0.0f;
    for (int i = 0; i < 240; ++i)
    {
        const Vec3 now = view.Middle({0.0f, 1.5f, 0.0f}, i < 120, kAt, kStep);
        greatest = std::max(greatest, std::fabs(now.z - last.z));
        last = now;
        CHECK(now.y == 1.5f && (i != 119 || (std::fabs(now.z - 0.7f) < 0.01f && view.Between() > 0.99f)));
    }
    CHECK(greatest < 0.07f && last.z < 0.01f && view.Between() < 0.01f);
}

} // namespace

int main()
{
    TestChoice();
    TestEase();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
