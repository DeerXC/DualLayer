// test_crowd.cpp - the people as bodies (src/scene/Crowd.h), without a window.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_crowd.cpp -o test_crowd
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only crowd
// What is checked: she stops at a person and slides past one she meets off the middle; one on another floor is none; between two who
// stand close she is held, never put into one; whoever appears around her lets her go every way but nearer; in an alley without room
// he gives way after kYield and is a body again once she is past; in the open he never does.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Crowd.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Vec3;
using dl::crowd::Bodies;
using dl::crowd::kApart;

constexpr float kDt = 1.0f / 60.0f;
constexpr float kPace = 3.0f * kDt;

bool Anywhere(const Vec3&)
{
    return true;
}

float Off(const Vec3& a, const Vec3& b)
{
    return std::hypot(a.x - b.x, a.z - b.z);
}

void TestStops()
{
    Bodies b;
    Vec3 at{0, 0, -2};
    for (int i = 0; i < 300; ++i)
    {
        at = b.Step({{0, 0, 0}}, at, {at.x, at.y, at.z + kPace}, kDt, Anywhere);
    }
    CHECK(at.z > 1.0f); // walked at head on she steps aside by herself
    const auto wall = [](const Vec3& where) { return where.x < 0.2f; };
    at = {0, 0, -2};
    for (int i = 0; i < 300; ++i)
    {
        const Vec3 next = b.Step({{0, 0, 0}}, at, {at.x, at.y, at.z + kPace}, kDt, wall);
        CHECK(next.x < 0.2f && (Off(next, {0, 0, 0}) > kApart - 0.01f));
        at = next;
    }
    CHECK(at.z > 1.0f && at.x < 0.0f); // to the side where there is room

    Vec3 past{0.2f, 0, -2};
    float least = 9.0f;
    for (int i = 0; i < 300; ++i)
    {
        past = b.Step({{0, 0, 0}}, past, {past.x, past.y, past.z + kPace}, kDt, Anywhere);
        least = std::min(least, Off(past, {0, 0, 0}));
    }
    CHECK(past.z > 1.0f && least > kApart - 0.01f); // off the middle she slides round

    CHECK(b.Step({{0, 3, 0}}, {0, 0, -0.5f}, {0, 0, -0.4f}, kDt, Anywhere).z == -0.4f); // on another floor
}

void TestBetweenTwo()
{
    Bodies b;
    const std::vector<Vec3> two{{-0.4f, 0, 0}, {0.4f, 0, 0}};
    Vec3 at{0, 0, -1};
    for (int i = 0; i < 300; ++i)
    {
        at = b.Step(two, at, {at.x, at.y, at.z + kPace}, kDt, Anywhere);
        CHECK(Off(at, two[0]) > kApart - 0.01f && Off(at, two[1]) > kApart - 0.01f);
    }
}

void TestAppears()
{
    // he stands 0.2 m from her as the picture changes: away and aside are free, nearer is not
    Bodies b;
    const Vec3 her{0.2f, 0, 0};
    CHECK(b.Step({{0, 0, 0}}, her, {0.25f, 0, 0}, kDt, Anywhere).x == 0.25f);
    CHECK(Off(b.Step({{0, 0, 0}}, her, {0.2f, 0, 0.05f}, kDt, Anywhere), {0.2f, 0, 0.05f}) < 1.0e-5f);
    CHECK(Off(b.Step({{0, 0, 0}}, her, {0.15f, 0, 0}, kDt, Anywhere), {0, 0, 0}) > 0.199f);
    // on the very same spot too
    CHECK(b.Step({{0, 0, 0}}, {0, 0, 0}, {0.05f, 0, 0}, kDt, Anywhere).x == 0.05f);
}

void TestAlley()
{
    Bodies b;
    const auto alley = [](const Vec3& at) { return std::fabs(at.x) < 0.3f; };
    Vec3 at{0, 0, -1};
    float stood = 0.0f;
    for (int i = 0; i < 180; ++i)
    {
        const Vec3 next = b.Step({{0, 0, 0}}, at, {at.x, at.y, at.z + kPace}, kDt, alley);
        stood += Off(next, at) < 1.0e-3f ? kDt : 0.0f;
        at = next;
    }
    CHECK(at.z > 1.0f);
    CHECK(stood > dl::crowd::kYield - 0.1f && stood < dl::crowd::kYield + 0.2f);
    // past him he is a body again
    const Vec3 back = b.Step({{0, 0, 0}}, {0, 0, kApart + 0.01f}, {0, 0, kApart - 0.04f}, kDt, alley);
    CHECK(back.z > kApart - 0.001f);
}

} // namespace

int main()
{
    TestStops();
    TestBetweenTwo();
    TestAppears();
    TestAlley();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
