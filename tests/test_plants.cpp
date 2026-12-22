// test_plants.cpp - tests of the plants as instances and of the mips of their leaves (no window, no GPU): src/render/Plants.h, and the plants of the town file as the
// game reads them (scene/Town.h BakePlants).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_plants.cpp -o test_plants
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only plants
// What is checked: every plant is in exactly one square and the squares follow each other in the stream; the box of a square holds each of its plants, turned any way; the
// plants of a square keep their order; a level of the leaf picture is half the one above, down to tiles of four texels; every level keeps the share of leaf of each
// tile, where the mean alone loses it; the colour of a clear texel does not enter a leaf's. Of data/town.dlt: the cards of a prototype come after its solid part and take
// the picture inside one tile, its normals are unit, the crown stands on its foot, and every plant is of a kind that exists.
// Returns 1 when a check fails.

#include "check.h"
#include "render/Culling.h"
#include "render/Plants.h"
#include "scene/Town.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

namespace
{

dl::PlantInstance At(float x, float z, float size, float mark)
{
    return {{x, 1.0f, z, mark}, {0.0f, 0.0f, 0.0f, size}, {0.0f, 0.0f, 0.0f, 15.0f}};
}

void TestSquares()
{
    dl::PlantShape shape;
    shape.vertices.push_back({{3.0f, 4.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {-1.0f, -1.0f}, 1.0f, 0.0f});
    shape.vertices.push_back({{0.0f, -1.0f, 2.0f}, {0.0f, 1.0f, 0.0f}, {-1.0f, -1.0f}, 1.0f, 0.0f});
    shape.plants = {At(20.0f, 5.0f, 2.0f, 1.0f), At(1.0f, 1.0f, 1.0f, 2.0f), At(-1.0f, 1.0f, 1.0f, 3.0f), At(2.0f, 9.0f, 1.0f, 4.0f), At(3.0f, 40.0f, 1.0f, 5.0f)};
    dl::SortPlants(shape, 16.0f);
    CHECK(shape.cells.size() == 4);
    std::uint32_t next = 0;
    for (const dl::BatchCell& cell : shape.cells)
    {
        CHECK(cell.firstIndex == next && cell.indexCount > 0);
        next += cell.indexCount;
        for (std::uint32_t i = cell.firstIndex; i < next; ++i)
        {
            const dl::PlantInstance& p = shape.plants[i];
            const float r = 3.0f * p.greenA[3]; // the farthest corner of the prototype from its foot
            CHECK(cell.lo[0] <= p.place[0] - r && cell.hi[0] >= p.place[0] + r && cell.lo[2] <= p.place[2] - r && cell.hi[2] >= p.place[2] + r);
            CHECK(cell.lo[1] <= 1.0f - p.greenA[3] && cell.hi[1] >= 1.0f + 4.0f * p.greenA[3]);
        }
    }
    CHECK(next == 5);
    CHECK(shape.plants[0].place[3] == 3.0f && shape.plants[1].place[3] == 2.0f && shape.plants[2].place[3] == 4.0f); // west first; two in one square in their order
    std::vector<std::uint32_t> order;
    dl::VisibleCells(shape.cells, [](const dl::BatchCell&) { return true; }, nullptr, order);
    int calls = 0;
    CHECK(dl::DrawRuns(shape.cells, order, [&](std::uint32_t, std::uint32_t) { ++calls; }) == 5 && calls == 1); // all in sight: one call
    dl::SortPlants(shape, 0.0f);
    CHECK(shape.cells.size() == 1 && shape.cells[0].indexCount == 5);
}

/// A picture of thin broken stripes in the first tile, a disc in the second, nothing in the third and all leaf in the fourth.
dl::LeafLevel Stripes(std::uint32_t side)
{
    dl::LeafLevel p;
    p.side = side;
    p.rgba.resize(static_cast<std::size_t>(side) * side * 4);
    const std::uint32_t tile = side / 2;
    for (std::uint32_t y = 0; y < side; ++y)
    {
        for (std::uint32_t x = 0; x < side; ++x)
        {
            const float dx = static_cast<float>(x % tile) - 0.5f * static_cast<float>(tile);
            const float dy = static_cast<float>(y % tile) - 0.5f * static_cast<float>(tile);
            const bool leaf = y < tile ? (x < tile ? (x * x / 5 + y / 3) % 7 < 2 : dx * dx + dy * dy < 0.1f * static_cast<float>(tile * tile)) : x >= tile;
            std::uint8_t* t = &p.rgba[(static_cast<std::size_t>(y) * side + x) * 4];
            t[0] = t[1] = t[2] = leaf ? 200 : 0;
            t[3] = leaf ? 255 : 0;
        }
    }
    return p;
}

void TestMips()
{
    const dl::LeafLevel picture = Stripes(128);
    const std::vector<dl::LeafLevel> levels = dl::LeafMips(picture);
    CHECK(levels.size() == 5 && levels.back().side == 8); // 128, 64, 32, 16, 8
    dl::LeafLevel mean = picture;
    for (std::size_t i = 1; i < levels.size(); ++i)
    {
        CHECK(levels[i].side * 2 == levels[i - 1].side);
        mean = dl::HalveLeaves(mean);
        for (std::uint32_t t = 0; t < 4; ++t)
        {
            const float wanted = dl::LeafShare(picture, t % 2, t / 2, 1.0f);
            const float kept = dl::LeafShare(levels[i], t % 2, t / 2, 1.0f);
            const float texel = 4.0f / static_cast<float>(levels[i].side * levels[i].side); // the share of one texel of a tile
            CHECK(std::fabs(kept - wanted) <= std::max(0.2f, 2.0f * texel));
        }
    }
    CHECK(dl::LeafShare(mean, 0, 0, 1.0f) == 0.0f && dl::LeafShare(levels.back(), 0, 0, 1.0f) > 0.0f); // the mean alone loses the stripes
    for (std::size_t k = 0; k < levels[1].rgba.size(); k += 4)
    {
        CHECK(levels[1].rgba[k + 3] == 0 || levels[1].rgba[k] >= 199); // a leaf keeps its value beside a clear texel of value 0
    }
}

void TestTown()
{
    dl::town::TownData town;
    std::string error;
    CHECK(town.Load(dl::town::kPath, error));
    const std::vector<dl::PlantShape> shapes = town.BakePlants();
    CHECK(!shapes.empty() && shapes.size() == town.plantModels.size());
    std::size_t plants = 0;
    for (std::size_t s = 0; s < shapes.size(); ++s)
    {
        const dl::PlantShape& shape = shapes[s];
        plants += shape.plants.size();
        CHECK(shape.solidIndices % 3 == 0 && shape.solidIndices > 0 && shape.solidIndices < shape.indices.size());
        const float tileU = std::floor(shape.vertices[shape.indices.back()].picture[0] * 2.0f);
        const float tileV = std::floor(shape.vertices[shape.indices.back()].picture[1] * 2.0f);
        for (std::size_t k = 0; k < shape.indices.size(); ++k)
        {
            const dl::PlantVertex& v = shape.vertices[shape.indices[k]];
            const float length = std::sqrt(v.normal[0] * v.normal[0] + v.normal[1] * v.normal[1] + v.normal[2] * v.normal[2]);
            CHECK(std::fabs(length - 1.0f) < 0.01f && v.sky >= 0.0f && v.sky <= 1.0f && (v.leaf == 0.0f || v.leaf == 1.0f));
            const bool card = k >= shape.solidIndices;
            CHECK(card == (v.picture[0] >= 0.0f));
            CHECK(!card || (v.leaf == 1.0f && std::floor(v.picture[0] * 2.0f) == tileU && std::floor(v.picture[1] * 2.0f) == tileV));
        }
    }
    CHECK(plants == town.plants.size());
    std::printf("  town: %zu plants of %zu prototypes\n", plants, shapes.size());
}

} // namespace

int main()
{
    TestSquares();
    TestMips();
    TestTown();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
