// test_clockworkparts.cpp - the moving parts of the lighthouse's clockwork (src/scene/ClockworkParts.h), from
// data/clockwork.tsv: the handle on its circle, the weight between its two ends, a rope as long as the gap, the drum.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_clockworkparts.cpp -o test_clockworkparts
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only clockworkparts

#include "check.h"
#include "scene/ClockworkParts.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

using dl::Vec3;
using dl::scene::SceneObject;
using dl::scene::ShapeKind;
using dl::town::ClockworkParts;

constexpr float kPi = 3.14159265f;
constexpr Vec3 kEyes{-5.6f, 59.8f, 14.2f}; // hers, at the crank
constexpr Vec3 kAxle{-5.18f, 59.52f, 14.2f};
constexpr int kRoom = 256;

bool Close(float a, float b)
{
    return std::fabs(a - b) < 1.0e-3f;
}

std::vector<SceneObject> Drawn(const ClockworkParts& parts, float crank, float share)
{
    std::vector<SceneObject> out(kRoom);
    out.resize(static_cast<std::size_t>(parts.AddDraw(crank, share, kEyes, out.data(), 0, kRoom)));
    return out;
}

/// The pieces of the rope that hang: the slim standing cylinders over the weight.
std::vector<SceneObject> Rope(const ClockworkParts& parts, float share)
{
    std::vector<SceneObject> rope;
    const Vec3 tied = parts.WeightAt(share);
    for (const SceneObject& o : Drawn(parts, 0.0f, share))
    {
        if (o.shape == ShapeKind::Cylinder && o.tilt == 0.0f && Close(o.position[0], tied.x) && Close(o.position[2], tied.z) &&
            o.position[1] > tied.y)
        {
            rope.push_back(o);
        }
    }
    return rope;
}

void TestCrank(const ClockworkParts& parts)
{
    for (int k = -3; k <= 36; ++k)
    {
        const float angle = 2.0f * kPi * static_cast<float>(k) / 36.0f;
        const Vec3 at = parts.HandleAt(angle);
        CHECK(Close(at.x, kAxle.x) && Close(at.y, kAxle.y + 0.16f * std::cos(angle)));
        CHECK(Close(at.z, kAxle.z - 0.16f * std::sin(angle))); // she looks east: clockwise goes over her right, the south
    }
    // the worn middle of the grip is drawn where the hand is: 0.08 m from the arm, toward her
    for (const float angle : {-0.45f, 0.0f, 0.5f * kPi, 200.0f * kPi / 180.0f})
    {
        const Vec3 hand = parts.HandleAt(angle);
        int grips = 0;
        for (const SceneObject& o : Drawn(parts, angle, 0.0f))
        {
            grips += Close(o.position[0], hand.x - 0.08f) && Close(o.position[1], hand.y) && Close(o.position[2], hand.z) ? 1 : 0;
        }
        CHECK(grips == 1);
    }
}

void TestWeight(const ClockworkParts& parts)
{
    const Vec3 low = parts.WeightAt(0.0f);
    const Vec3 high = parts.WeightAt(1.0f);
    CHECK(Close(high.y - low.y, 0.85f) && high.y < parts.RopeFrom().y);
    float before = 0.0f;
    for (const float share : {-1.0f, 0.0f, 0.3f, 0.7f, 1.0f, 2.0f})
    {
        const Vec3 at = parts.WeightAt(share);
        CHECK(at.y >= low.y && at.y <= high.y && at.y >= before);
        CHECK(Close(at.x, parts.RopeFrom().x) && Close(at.z, parts.RopeFrom().z)); // it hangs straight down from the drum
        before = at.y;
    }
    CHECK(low.y > 58.4f); // the discs go down through the floor, the eye and the rope stay in sight
}

void TestRope(const ClockworkParts& parts)
{
    std::size_t before = kRoom;
    for (int k = 0; k <= 40; ++k)
    {
        const float share = static_cast<float>(k) / 40.0f;
        const std::vector<SceneObject> rope = Rope(parts, share);
        float length = 0.0f;
        for (std::size_t i = 0; i < rope.size(); ++i)
        {
            length += rope[i].scale[1];
            CHECK(rope[i].scale[1] > 0.0f && rope[i].scale[1] < 0.051f);
            CHECK(i + 1 == rope.size() || Close(rope[i].scale[1], 0.05f)); // none is stretched: the one at the drum is cut
        }
        CHECK(Close(length, parts.RopeFrom().y - parts.WeightAt(share).y));
        CHECK(!rope.empty() && rope.size() <= before);
        before = rope.size();
    }
    // the drum turns by the rope it takes: 0.85 m on a radius of 0.074, less than two turns, and those lie on it
    const auto rest = [&](float share) { return Drawn(parts, 0.0f, share).size() - Rope(parts, share).size(); };
    CHECK(rest(1.0f) == rest(0.0f) + 2);
}

void TestTable(const ClockworkParts& parts)
{
    std::vector<SceneObject> out(kRoom);
    const int all = static_cast<int>(Drawn(parts, 0.0f, 0.0f).size());
    CHECK(all > 40 && all < 120);
    CHECK(parts.AddDraw(0.0f, 0.0f, kEyes, out.data(), kRoom - all, kRoom) == kRoom);
    CHECK(parts.AddDraw(0.0f, 0.0f, kEyes, out.data(), kRoom - all + 1, kRoom) == kRoom - all + 1); // all of them or none
    CHECK(parts.AddDraw(0.0f, 0.0f, {9.0f, 1.0f, -30.0f}, out.data(), 3, kRoom) == 3);              // from the quay
    CHECK(ClockworkParts().AddDraw(0.0f, 0.0f, kEyes, out.data(), 3, kRoom) == 3);                  // not loaded

    ClockworkParts other = parts;
    std::string error;
    CHECK(!other.Parse("move\tcrank\tslide\t0 0 0\t0\t1\n", error) && error.rfind("line 1", 0) == 0);
    CHECK(!other.Parse("part\tcrank\tcone\t0 0 0\t1 1 1\t1 1 1\t1\n", error));
    CHECK(!other.Parse("part\tcrank\tbox\t0 0 0\t1 1 1\t1 1 1\t0\n", error));
    CHECK(!other.Parse("wheel\tcrank\n", error));
    CHECK(!other.Parse("move\tcrank\tturn\t0 0 0\t0\t1\n", error)); // no drum and no weight
    CHECK(Close(other.WeightAt(0.0f).y, parts.WeightAt(0.0f).y));     // what was read before is kept
}

} // namespace

int main()
{
    ClockworkParts parts;
    std::string error;
    if (!parts.Load("data/clockwork.tsv", error))
    {
        std::printf("FAIL: data/clockwork.tsv: %s\n", error.c_str());
        return 1;
    }
    TestCrank(parts);
    TestWeight(parts);
    TestRope(parts);
    TestTable(parts);
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
