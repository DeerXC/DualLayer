// test_footfalls.cpp - tests of the moments a foot comes down (src/render/Footfalls.h; no window, no GPU).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_footfalls.cpp src/render/SkinModel.cpp src/render/Material.cpp
//       src/core/Config.cpp -o test_footfalls
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only footfalls
// What is checked: feet that go up and down in turn fall once a cycle each, in turn, on the frame they are down, with the
// speed of their way down; at any number of frames a second; a foot that rests, or slides out a centimetre up, is silent;
// off the ground nothing falls, and coming down from there both feet do, once; a figure without feet has no footfalls.
// Returns 1 when a check fails.
#include "check.h"
#include "render/Footfalls.h"

#include <cmath>
#include <cstdio>
#include <string>

namespace
{

/// UNITS: metres: a foot of a walk at `phase` of its own stride: down for the first 0.6, then up to 0.12 and back.
float Height(float phase)
{
    phase -= std::floor(phase);
    return phase < 0.6f ? 0.0f : 0.12f * std::sin((phase - 0.6f) / 0.4f * 3.14159265f);
}

} // namespace

int main()
{
    for (const float fps : {30.0f, 60.0f, 144.0f})
    {
        dl::Footfalls falls;
        std::string order;
        float slowest = 100.0f;
        const int frames = static_cast<int>(fps * 5.0f); // five strides of a second, begun in the middle of one
        for (int f = 0; f < frames; ++f)
        {
            const float t = 0.3f + static_cast<float>(f) / fps;
            falls.Update(Height(t), Height(t + 0.5f), true, 1.0f / fps);
            for (int side = 0; side < 2; ++side)
            {
                if (falls.Fell(side))
                {
                    order += side == 0 ? 'l' : 'r';
                    slowest = std::fmin(slowest, falls.Speed(side));
                    CHECK(Height(t + 0.5f * static_cast<float>(side)) < dl::Footfalls::kDown);
                }
                else
                {
                    CHECK(falls.Speed(side) == 0.0f);
                }
            }
        }
        CHECK(order == "rlrlrlrlrl");
        CHECK(slowest > 0.6f && slowest < 1.0f); // 0.94 m/s where the curve meets the ground
    }

    dl::Footfalls falls;
    int fell = 0;
    const auto run = [&](float left, float right, bool grounded, int frames)
    {
        for (int f = 0; f < frames; ++f)
        {
            falls.Update(left, right, grounded, 1.0f / 60.0f);
            fell += (falls.Fell(0) ? 1 : 0) + (falls.Fell(1) ? 1 : 0);
        }
    };
    run(0.0f, 0.0f, true, 30);
    run(0.01f, 0.0f, true, 5); // a small slide to another place
    run(0.0f, 0.0f, true, 30);
    CHECK(fell == 0);
    run(0.0f, 0.05f, false, 20); // off an edge
    CHECK(fell == 0);
    run(0.0f, 0.05f, true, 1);
    CHECK(falls.Fell(0) && !falls.Fell(1));
    run(0.0f, 0.0f, true, 30);
    CHECK(fell == 2);

    dl::SkinModel none;
    CHECK(!falls.Set(none));
    falls.Update(none, {}, true, 1.0f / 60.0f);
    CHECK(!falls.Fell(0) && !falls.Fell(1));
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
