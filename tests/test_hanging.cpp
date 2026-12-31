// test_hanging.cpp - tests of what hangs in the open and moves in the wind (no window, no GPU): shaders/hanging.hlsli as C++, and the flags, awnings and lanterns of the town
// file (scene/Town.h Hanging) as the batch carries them.
// What is checked: what holds a thing never moves; no point goes farther than the box of its square leaves it (render/StaticBatch.h HangReach); nothing moves without wind; a cloth
// lifts down the wind and keeps its length; one with a counter behind it does not go through that; a pennant lies down the wind however it was drawn; a lantern swings by a few
// degrees in a light wind and more in the storm; no jump between frames; two flags in one line of the wind lift one after the other. Of data/town.dlt: each kind is there, each
// thing is held by a point of it, both sides of a polygon carry the same, and so does the shape of the shadow map.
// Returns 1 when a check fails.

#include "check.h"
#include "render/StaticBatch.h"
#include "scene/Town.h"
#include "shipped_town.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <string>

// the wind of the shader, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/wind.hlsli"

#include "../shaders/hanging.hlsli"

#include "hlsl_shim_end.h"

namespace
{

float Long(const float3& v)
{
    return std::sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
}

float2 Marked(float kind, float under, float way)
{
    return {dl::kHangsFrom * kind + under, way};
}

void TestMoves()
{
    for (const float kind : {HANG_CLOTH, HANG_BACKED, HANG_LANTERN, HANG_BOARD, HANG_PENNANT, HANG_WASHING, HANG_LOAD, HANG_SAIL + HANG_KINDS, HANG_PENNANT + 2.0f * HANG_KINDS})
    {
        float most = 0.0f;
        float jump = 0.0f;
        for (const float strength : {0.12f, 0.35f, 1.0f})
        {
            for (int i = 0; i < 4000; ++i)
            {
                const float t = 0.037f * static_cast<float>(i);
                const float way = 0.4f * static_cast<float>(i % 230);
                CHECK(Long(HangMove(Marked(kind, 0.0f, way), 3.0f, -7.0f, t, 1.9f, strength)) < 1.0e-5f); // what holds it
                const float under = 0.1f + 0.1f * static_cast<float>(i % 10);
                dl::BatchVertex v{};
                const float2 hang = Marked(kind, under, way);
                v.uv[0] = hang.x;
                v.uv[1] = hang.y;
                CHECK(dl::Hangs(v) && Hangs(hang) && dl::HangsAboard(v) == (HangsAboard(hang) > 0.5f) && dl::Rides(v) == dl::HangsAboard(v));
                const float3 a = HangMove(hang, 3.0f, -7.0f, t, 1.9f, strength);
                const float3 b = HangMove(hang, 3.0f, -7.0f, t + 1.0f / 60.0f, 1.9f, strength);
                CHECK(Long(a) < dl::HangReach(v));
                most = std::max(most, Long(a) / under);
                jump = std::max(jump, std::sqrt((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z)) / under);
            }
        }
        std::printf("  kind %.0f: a point 1 m from what holds it moves %.2f m at most, %.3f m a frame\n", static_cast<double>(kind), static_cast<double>(most), static_cast<double>(jump));
        CHECK(jump < 0.12f);
        CHECK(std::fmod(kind, HANG_KINDS) == HANG_PENNANT || Long(HangMove(Marked(kind, 1.0f, 0.3f), 3.0f, -7.0f, 5.0f, 1.9f, 0.0f)) < 1.0e-5f);
    }
}

void TestCloth()
{
    const float heading = 1.9f;
    float least = 9.0f;
    for (int i = 0; i < 3000; ++i)
    {
        const float t = 0.05f * static_cast<float>(i);
        // it blows on the back of a flag that faces down the wind: the hem goes with it, and stays as far from the line
        const float3 a = HangMove(Marked(HANG_CLOTH, 0.5f, heading), 3.0f, -7.0f, t, heading, 1.0f);
        const float down = a.x * std::sin(heading) + a.z * std::cos(heading);
        least = std::min(least, down);
        CHECK(std::fabs(std::hypot(down, 0.5f - a.y) - 0.5f) < 1.0e-4f);
        // a cloth before a counter that the wind presses against it: a hand's breadth of a metre of it at most
        const float3 b = HangMove(Marked(HANG_BACKED, 0.2f, heading + 3.14159265f), 3.0f, -7.0f, t, heading, 1.0f);
        const float in = b.x * std::sin(heading) + b.z * std::cos(heading);
        CHECK(in < 0.2f * HANG_PRESSED + 1.0e-4f);
        // a pennant 1 m along lies down the wind of the storm, whichever way it was drawn
        const float way = 0.7f * static_cast<float>(i % 9);
        const float3 c = HangMove(Marked(HANG_PENNANT, 1.0f, way), 3.0f, -7.0f, t, heading, 1.0f);
        const float x = std::sin(way) + c.x;
        const float z = std::cos(way) + c.z;
        CHECK(x * std::sin(heading) + z * std::cos(heading) > 0.95f && c.y > -0.05f);
    }
    CHECK(least > 0.1f); // the storm never lets it hang
    // a lantern of the noon swings by a few degrees, of the storm by more
    for (const auto& [strength, low, high] : {std::array<float, 3>{0.35f, 0.02f, 0.15f}, {1.0f, 0.15f, 0.40f}})
    {
        float most = 0.0f;
        for (float t = 0.0f; t < 90.0f; t += 0.05f)
        {
            most = std::max(most, Long(HangMove(Marked(HANG_LANTERN, 1.0f, 0.0f), 3.0f, -7.0f, t, heading, strength)));
        }
        CHECK(most > low && most < high);
    }
    // washing before a wall: it stirs at noon and flies in the storm
    std::array<float, 2> swing{};
    for (std::size_t k = 0; k < swing.size(); ++k)
    {
        for (float t = 0.0f; t < 90.0f; t += 0.05f)
        {
            swing[k] = std::max(swing[k], Long(HangMove(Marked(HANG_WASHING, 1.0f, heading), 3.0f, -7.0f, t, heading, k == 0 ? 0.35f : 1.0f)));
        }
    }
    // the hook of the crane: at rest at noon, a slow swing of a few degrees in the storm
    std::array<float, 2> hook{};
    for (std::size_t k = 0; k < hook.size(); ++k)
    {
        for (float t = 0.0f; t < 90.0f; t += 0.05f)
        {
            hook[k] = std::max(hook[k], Long(HangMove(Marked(HANG_LOAD, 1.0f, 0.0f), 3.0f, -7.0f, t, heading, k == 0 ? 0.35f : 1.0f)));
        }
    }
    CHECK(hook[0] < 0.004f && hook[1] > 0.08f && hook[1] < 0.15f);
    std::printf("  washing swings %.2f of its length at noon, %.2f in the storm\n", static_cast<double>(swing[0]), static_cast<double>(swing[1]));
    CHECK(swing[0] > 0.1f && swing[1] > 2.5f * swing[0]);
}

/// The sail of the stage: slack in the lull of the evening, a belly in its gust, on the one side it is cut to.
void TestSail()
{
    const float strength = 0.36f;
    CHECK(HangFull(strength * WIND_LULL_LIGHT) < 0.03f && HangFull(strength * WIND_CREST) > 0.95f && HangFull(1.0f) == 1.0f);
    const float way = 0.4f;
    float slack = 9.0f;
    float full = 0.0f;
    for (int i = 0; i < 4000; ++i)
    {
        const float3 at = HangMove(Marked(HANG_SAIL, 1.5f, way), 3.0f, -7.0f, 0.05f * static_cast<float>(i), 1.1f, strength);
        const float out = at.x * std::sin(way) + at.z * std::cos(way);
        slack = std::min(slack, out);
        full = std::max(full, out);
    }
    std::printf("  sail: its middle goes from %.2f to %.2f m in the evening\n", static_cast<double>(slack), static_cast<double>(full));
    CHECK(slack > -0.35f && slack < 0.2f && full > 1.0f);
    // its folds are pulled smooth, on both faces; a cloth keeps its light
    const float3 fold = normalize(float3(1.0f, 0.0f, 0.2f));
    const float3 pulled = HangNormal(fold, Marked(HANG_SAIL, 1.0f, 0.0f), 3.0f, -7.0f, 5.0f, 1.1f, 1.0f);
    CHECK(pulled.z > 0.8f && HangNormal(fold * -1.0f, Marked(HANG_SAIL, 1.0f, 0.0f), 3.0f, -7.0f, 5.0f, 1.1f, 1.0f).z < -0.8f);
    CHECK(length(HangNormal(fold, Marked(HANG_CLOTH, 1.0f, 0.0f), 3.0f, -7.0f, 5.0f, 1.1f, 1.0f) - fold) < 1.0e-6f);
}

void TestShipped()
{
    const dl::town::TownData& town = Town();
    std::array<int, 25> count{};
    for (std::size_t i = 0; i < town.hangs.size(); ++i)
    {
        const dl::town::Hanging& h = town.hangs[i];
        ++count[h.kind];
        // what rides on the stage is there before the storm alone, what rides on the lost boat in the storm alone
        const unsigned states = town.polygons[h.polygon].states;
        CHECK(h.kind <= 8 || (h.kind <= 16 ? dl::scene::SailOf(states) != 0u : states == dl::scene::kStorm));
        const dl::town::Kind kind = town.polygons[h.polygon].kind;
        CHECK(kind == dl::town::Kind::Overlay);                                           // nothing solid moves under a hand
        CHECK(std::max({h.free[0], h.free[1], h.free[2]}) < 2.7f);
    }
    std::printf("  town: %zu triangles hang; cloths %d, backed %d, lanterns %d, boards %d, pennants %d, washing %d, on the stage %d and %d, rags %d, the crane %d\n", town.hangs.size(), count[1], count[2], count[3], count[4],
                count[5], count[7], count[14], count[11], count[21], count[8]);
    CHECK(count[1] > 50 && count[2] > 1000 && count[3] > 500 && count[4] > 0 && count[5] > 0 && count[7] > 100 && count[14] > 1000 && count[11] > 100 && count[21] > 100 && count[8] > 50);
    CHECK(town.hangs.size() < 60000);
    for (const int state : {dl::town::TownData::kBase, dl::scene::kStateEvening})
    {
        dl::BatchMesh batch = town.Bake(state);
        std::size_t hung = 0;
        for (std::size_t t = 0; t + 2 < batch.indices.size(); t += 3)
        {
            const dl::BatchVertex& a = batch.vertices[batch.indices[t]];
            for (int k = 1; k < 3; ++k)
            {
                const dl::BatchVertex& b = batch.vertices[batch.indices[t + static_cast<std::size_t>(k)]];
                CHECK(dl::Hangs(a) == dl::Hangs(b) && (!dl::Hangs(a) || (a.uv[1] == b.uv[1] && std::floor(a.uv[0] / 1000.0f) == std::floor(b.uv[0] / 1000.0f))));
            }
            hung += dl::Hangs(a) ? 1 : 0;
        }
        CHECK(hung > 0 || state != dl::town::TownData::kBase);
        const dl::BatchShape shape = dl::ShapeOf(batch);
        std::size_t wrong = 0;
        for (std::size_t i = 0; i < batch.indices.size(); ++i)
        {
            const dl::BatchVertex& v = batch.vertices[batch.indices[i]];
            const dl::ShapeVertex& s = shape.vertices[shape.indices[i]];
            wrong += dl::Hangs(v) && (s.ride[0] != v.uv[0] || s.ride[1] != v.uv[1]) ? 1 : 0;
        }
        CHECK(wrong == 0); // the shadow moves with the picture
    }
}

} // namespace

int main()
{
    TestMoves();
    TestCloth();
    TestSail();
    TestShipped();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
