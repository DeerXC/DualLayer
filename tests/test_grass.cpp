// test_grass.cpp - tests of the grass (no window, no GPU): src/render/Grass.h, the shape of a blade (shaders/grassblade.hlsli as C++) and the tufts of data/town.dlt.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_grass.cpp -o test_grass
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only grass
// What is checked: the squares follow each other in the stream and hold their tufts, bent any way; the indices of a tuft use every corner of every blade; the count of a
// square drawn at a distance is every tuft that has a height there; the constants of the header are those of the shader. Of a blade: the root stays, the length is kept
// however it is bent, the bend is held, thinning keeps the ground covered, a blade is never under its pixels, no tuft jumps when the eye moves, the wind bends it down
// the wind and nothing moves without wind, the legs press only what is near them. Of the town: every tuft is a tuft the game can draw and the grass is under its budget.
// Returns 1 when a check fails.

#include "check.h"
#include "render/Grass.h"
#include "scene/Town.h"

#include <cmath>
#include <cstdio>
#include <set>
#include <string>
#include <vector>

// the shader, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

using uint = unsigned int;

#include "../shaders/lighting.hlsli"

#include "../shaders/wind.hlsli"

#include "../shaders/grassblade.hlsli"

#include "hlsl_shim_end.h"

namespace
{

dl::GrassTuft At(float x, float z, float height, int order)
{
    dl::GrassTuft t;
    t.foot[0] = x;
    t.foot[2] = z;
    t.height = height;
    t.order = static_cast<std::uint8_t>(order);
    return t;
}

void TestSquares()
{
    dl::GrassField field;
    field.tufts = {At(1.0f, 1.0f, 0.3f, 10), At(5.0f, 2.0f, 0.5f, 200), At(12.0f, 3.0f, 0.2f, 0)};
    field.squares = {2, 0, 1};
    const std::vector<dl::BatchCell> cells = dl::GrassCells(field);
    CHECK(cells.size() == 2 && cells[0].firstIndex == 0 && cells[0].indexCount == 2 && cells[1].firstIndex == 2 && cells[1].indexCount == 1);
    CHECK(cells[0].lo[0] < 1.0f - 0.3f && cells[0].hi[0] > 5.0f + 0.5f && cells[0].hi[1] > 1.0f);
    CHECK(dl::GrassCells(dl::GrassField{}).empty());
}

void TestIndices()
{
    std::uint32_t nearCount = 0;
    const std::vector<std::uint16_t> indices = dl::GrassIndices(nearCount);
    CHECK(nearCount == dl::kGrassBlades * 15 && indices.size() == nearCount + dl::kGrassBlades * 3);
    const std::set<std::uint16_t> used(indices.begin(), indices.begin() + nearCount);
    CHECK(used.size() == dl::kGrassBlades * dl::kGrassCorners && *used.rbegin() == dl::kGrassBlades * dl::kGrassCorners - 1);
    bool one = true; // the corners of a triangle are of one blade
    for (std::size_t i = 0; i < indices.size(); i += 3)
    {
        one = one && indices[i] / 7 == indices[i + 1] / 7 && indices[i] / 7 == indices[i + 2] / 7;
    }
    CHECK(one);
}

void TestConstants()
{
    CHECK(dl::kGrassCorners == GRASS_CORNERS && dl::kGrassThinFrom == GRASS_THIN_FROM && dl::kGrassThinTo == GRASS_THIN_TO && dl::kGrassLeast == GRASS_LEAST &&
          dl::kGrassSink == GRASS_SINK && dl::kGrassEnd == GRASS_END);
}

// The CPU sends the first tufts of a square: every tuft it leaves out must have no height at that distance or farther.
void TestCount()
{
    std::vector<dl::GrassTuft> tufts;
    for (int i = 0; i < 256; ++i)
    {
        tufts.push_back(At(0.0f, 0.0f, 0.3f, i));
    }
    for (const float quality : {1.0f, 0.5f})
    {
        std::uint32_t last = 256;
        for (float metres = 0.0f; metres < 60.0f; metres += 0.25f)
        {
            const std::uint32_t count = dl::GrassCount(tufts.data(), 256, metres, quality);
            CHECK(count <= last); // farther, never more
            last = count;
            for (std::uint32_t i = count; i < 256; ++i)
            {
                CHECK(GrassAlive(static_cast<float>(i) / 255.0f, metres, quality) == 0.0f);
            }
        }
    }
    CHECK(dl::GrassCount(tufts.data(), 256, 0.0f, 1.0f) == 256 && dl::GrassCount(tufts.data(), 256, 60.0f, 1.0f) == 0);
    CHECK(dl::GrassCount(tufts.data(), 256, 0.0f, 0.5f) < 170 && dl::GrassCount(tufts.data(), 256, 24.5f, 0.5f) == 0 && dl::GrassCount(tufts.data(), 256, 0.0f, 0.0f) == 0); // the low quality
}

void TestDistance()
{
    const float pixel = 0.00107f; // of a picture of 1080 lines at 60 degrees
    for (float metres = 1.5f; metres < GRASS_END_FROM; metres += 0.25f)
    {
        float covered = 0.0f; // the widths of the tufts drawn, over those of all of them near the eye
        float jump = 0.0f;    // the most a tuft's height changes over 5 cm
        for (int i = 0; i < 256; ++i)
        {
            const float order = (static_cast<float>(i) + 0.5f) / 256.0f;
            covered += GrassAlive(order, metres, 1.0f) * GrassWidth(metres, pixel, 1.0f) / GRASS_WIDTH / 256.0f;
            jump = std::max(jump, std::fabs(GrassAlive(order, metres + 0.05f, 1.0f) - GrassAlive(order, metres, 1.0f)));
        }
        CHECK(covered > 0.8f && covered < 1.45f);
        CHECK(jump * 0.4f / (pixel * metres) < 1.0f); // a blade of 0.4 m grows or sinks by under a pixel
        CHECK(GrassWidth(metres, pixel, 1.0f) >= GRASS_PIXELS * pixel * metres);
    }
    CHECK(GrassAlive(0.0f, GRASS_END, 1.0f) == 0.0f && GrassAlive(0.0f, GRASS_EYE, 1.0f) == 0.0f && GrassAlive(1.0f, 4.0f, 1.0f) == 1.0f);
}

void TestBlade()
{
    for (const float bend : {0.0f, 0.4f, 1.0f, 3.0f})
    {
        const float x = 0.6f * bend;
        const float z = -0.8f * bend;
        const float3 root = GrassCorner(0.0f, float2(0.02f, 0.0f), 0.3f, x, z);
        CHECK(std::fabs(root.x - 0.02f) < 1.0e-5f && std::fabs(root.y) < 1.0e-5f && std::fabs(root.z) < 1.0e-5f);
        float length = 0.0f;
        float3 last = GrassCorner(0.0f, float2(0.0f, 0.0f), 0.3f, x, z);
        for (int i = 1; i <= 64; ++i)
        {
            const float3 p = GrassCorner(static_cast<float>(i) / 64.0f, float2(0.0f, 0.0f), 0.3f, x, z);
            length += std::sqrt((p.x - last.x) * (p.x - last.x) + (p.y - last.y) * (p.y - last.y) + (p.z - last.z) * (p.z - last.z));
            last = p;
        }
        CHECK(std::fabs(length - 0.3f) < 0.003f);
        CHECK(last.y > 0.0f); // held: the tip never goes under the root
        CHECK(bend == 0.0f || (last.x > 0.0f && last.z < 0.0f));
    }
    CHECK(GrassAcross(6u, false) == 0.0f && GrassAcross(0u, false) == -GrassAcross(1u, false) && GrassAlong(6u, true) == 1.0f && GrassAlong(1u, true) == 0.0f);
}

void TestBends()
{
    CHECK(GrassWind(0.0f, 3.0f, 1.0f, 2.0f) == 0.0f);
    for (float t = 0.0f; t < 20.0f; t += 0.1f)
    {
        CHECK(GrassWind(1.0f, t, 1.0f, 3.0f) > 0.5f && GrassWind(1.0f, t, 1.0f, 3.0f) < GRASS_BEND_MOST);
        CHECK(std::fabs(GrassWind(1.0f, t + 1.0f / 60.0f, 1.0f, 3.0f) - GrassWind(1.0f, t, 1.0f, 3.0f)) < 0.03f);
    }
    CHECK(GrassPush(0.0f, 0.0f) == GRASS_PUSH && GrassPush(GRASS_PUSH_REACH, 0.0f) == 0.0f && GrassPush(0.1f, 1.0f) == 0.0f);
    CHECK(GrassPush(0.2f, 0.0f) > GrassPush(0.3f, 0.0f));
}

void TestTown()
{
    dl::town::TownData town;
    std::string error;
    CHECK(town.Load("data/town.dlt", error));
    CHECK(town.grass.tufts.size() > 4000 && town.grass.tufts.size() < 20000); // the budget of DESIGN 6.13
    std::size_t wild = 0;
    for (const dl::GrassTuft& t : town.grass.tufts)
    {
        const float n = std::sqrt(static_cast<float>(t.normal[0] * t.normal[0] + t.normal[1] * t.normal[1] + t.normal[2] * t.normal[2])) / 127.0f;
        CHECK(std::fabs(n - 1.0f) < 0.02f && t.normal[1] > 0 && t.foot[1] > 1.0f && t.radius > 0);
        wild += (t.seed & dl::kGrassWild) != 0;
    }
    CHECK(wild > 40 && wild < 400);
    for (const dl::BatchCell& cell : dl::GrassCells(town.grass))
    {
        CHECK(cell.hi[0] - cell.lo[0] < 12.0f && cell.hi[2] - cell.lo[2] < 12.0f); // the squares of 8 m and what leans out of them
    }
}

} // namespace

int main()
{
    TestSquares();
    TestIndices();
    TestConstants();
    TestCount();
    TestDistance();
    TestBlade();
    TestBends();
    TestTown();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
