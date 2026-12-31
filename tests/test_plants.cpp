// test_plants.cpp - tests of the plants as instances and of the mips of their leaves (no window, no GPU): src/render/Plants.h, and the plants of the town file as the
// game reads them (scene/Town.h BakePlants).
// What is checked: every plant is in exactly one square and the squares follow each other in the stream; the box of a square holds each of its plants, turned any way; the
// plants of a square keep their order; a level of the leaf picture is half the one above, down to tiles of four texels; every level keeps the share of leaf of each
// tile, where the mean alone loses it; the colour of a clear texel does not enter a leaf's. Of the wind (shaders/wind.hlsli as
// C++): the foot stays, the trunk keeps its length, a plant leans down the wind only and never leaves the box of its square, a gust travels down the wind, no jump
// between frames, nothing without wind. Of data/town.dlt: the cards of a prototype come after its solid part and take
// the picture inside one tile, its normals are unit, the crown stands on its foot, and every plant is of a kind that exists.
// Returns 1 when a check fails.

#include "check.h"
#include "render/Culling.h"
#include "render/Plants.h"
#include "scene/Town.h"
#include "scene/Wind.h"

#include <cmath>
#include <cstdio>
#include <string>
#include <utility>
#include <vector>

// the wind of the shader, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"

#include "../shaders/wind.hlsli"

#include "hlsl_shim_end.h"

namespace
{

dl::PlantInstance At(float x, float z, float size, float mark)
{
    return {{x, 1.0f, z, mark}, {0.0f, 0.0f, 0.0f, size}, {0.0f, 0.0f, 0.0f, 15.0f}, {}, {}};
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

constexpr float kTall = 9.0f; ///< UNITS: metres: the height of the plant of TestWind

/// Where the shader puts a corner `rest` (from the foot) of the card round `middle`, on the plant `tall` metres high at (x, z), at the time t (shaders/plants.hlsli VSPlant);
/// `normal` of the card is unit.
float3 BlownCard(const float3& rest, const float3& middle, const float3& face, const float3& look, float tall, float x, float z, float t, float heading, float strength, const float3& normal)
{
    const float wind = WindAt(x, z, t, heading, strength);
    const float phase = WindPhase(x, z);
    const float there = WindAt(x + middle.x, z + middle.z, t, heading, strength);
    const float whole = WindWhole(there);
    const float2 curve = WindCurve(wind, t, phase, tall, 0.0f);
    float3 p = WindArc(WindPress(rest, heading, there), heading, curve) + WindSwing(rest, heading, wind, t, phase) + WindBranch(rest, heading, there, t, phase);
    p = p + normal * WindFlutter(rest, wind, t, phase, 3.0f);
    return lerp(p, WindCard(middle, rest - middle, face, look, heading, wind, there, curve, 0.0f, t, phase), whole);
}

/// The same for a corner that is of no card.
float3 Blown(const float3& rest, float x, float z, float t, float heading, float strength, const float3& normal)
{
    return BlownCard(rest, rest, float3(0.0f, 0.0f, 0.0f), float3(3.0f, 0.0f, 0.0f), kTall, x, z, t, heading, strength, normal);
}

/// The streaks of a gust on grass: within the gust, without a step from place to place, and several on a meadow that one gust covers.
void TestStreaks()
{
    const float heading = 1.9f;
    int over = 0;
    int steps = 0;
    int bright = 0;
    int dark = 0;
    for (float x = -60.0f; x < 60.0f; x += 1.7f)
    {
        for (float t = 0.0f; t < 40.0f; t += 0.5f)
        {
            const float gust = WindGust(x, 11.0f, t, heading);
            const float streak = WindStreaks(x, 11.0f, t, heading);
            over += streak > gust || streak < 0.0f ? 1 : 0;
            steps += std::abs(WindStreaks(x + 0.01f, 11.0f, t, heading) - streak) > 0.05f ? 1 : 0;
            bright += gust > 0.9f && streak > 0.7f ? 1 : 0;
            dark += gust > 0.9f && streak < 0.45f ? 1 : 0;
        }
    }
    CHECK(over == 0 && steps == 0);
    CHECK(bright > 50 && dark > 50);
}

void TestWind()
{
    const float heading = 1.1f;
    const float3 up(0.0f, 1.0f, 0.0f);
    float most = 0.0f;
    float lean = 0.0f;
    float jump = 0.0f;
    int outside = 0;
    int stretched = 0;
    int moved = 0;
    dl::PlantShape shape; // a tall plant and its box
    shape.vertices.push_back({{0.0f, 0.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {-1.0f, -1.0f}, 1.0f, 0.0f});
    shape.vertices.push_back({{1.2f, 9.0f, 0.0f}, {0.0f, 1.0f, 0.0f}, {-1.0f, -1.0f}, 1.0f, 0.0f});
    shape.plants = {At(20.0f, 5.0f, 1.0f, 0.0f)};
    dl::SortPlants(shape, 0.0f);
    const dl::BatchCell& box = shape.cells[0];
    for (int i = 0; i < 6000; ++i)
    {
        const float t = 0.05f * static_cast<float>(i);
        const float a = 0.7f * static_cast<float>(i);
        const float3 corner(1.2f * std::cos(a), 9.0f, 1.2f * std::sin(a));
        const float3 normal = normalize(float3(std::cos(a), 0.4f, std::sin(a)));
        const float3 p = Blown(corner, 20.0f, 5.0f, t, heading, 1.0f, normal);
        const float at[3] = {p.x + 20.0f, p.y + 1.0f, p.z + 5.0f};
        for (int k = 0; k < 3; ++k)
        {
            outside += at[k] < box.lo[k] || at[k] > box.hi[k] ? 1 : 0;
        }
        // the foot and what is under it stay
        const float3 foot = Blown(float3(0.1f, 0.0f, 0.1f), 20.0f, 5.0f, t, heading, 1.0f, up);
        const float3 root = Blown(float3(0.1f, -0.3f, 0.0f), 20.0f, 5.0f, t, heading, 1.0f, up);
        moved += length(foot - float3(0.1f, 0.0f, 0.1f)) > 1.0e-5f || length(root - float3(0.1f, -0.3f, 0.0f)) > 1.0e-5f ? 1 : 0;
        // the trunk keeps its length: the steps along its axis add up to its height
        const float2 curve = WindCurve(WindAt(20.0f, 5.0f, t, heading, 1.0f), t, WindPhase(20.0f, 5.0f), kTall, 0.0f);
        float along = 0.0f;
        float3 before(0.0f, 0.0f, 0.0f);
        for (int k = 1; k <= 30; ++k)
        {
            const float3 next = WindArc(float3(0.0f, 0.3f * static_cast<float>(k), 0.0f), heading, curve);
            along += length(next - before);
            before = next;
        }
        stretched += std::fabs(along - 9.0f) > 0.002f ? 1 : 0;
        const float down = before.x * std::sin(heading) + before.z * std::cos(heading); // the way the wind runs
        lean = std::max(lean, -down);
        most = std::max(most, down);
        jump = std::max(jump, length(Blown(corner, 20.0f, 5.0f, t + 1.0f / 60.0f, heading, 1.0f, normal) - p));
    }
    std::printf("  wind: a trunk of 9 m leans %.2f m at most, a leaf moves %.3f m a frame at most\n", static_cast<double>(most), static_cast<double>(jump));
    CHECK(outside == 0);
    CHECK(moved == 0);
    CHECK(stretched == 0);
    CHECK(lean < 1.0e-4f);             // it leans down the wind, never against it
    CHECK(most > 2.0f && most < 2.6f); // the top of a tall cypress in the storm
    CHECK(jump < 0.08f);               // a gust comes at once, a whip would be faster
    // a street tree of 5.6 m with 1.8 m of stiff trunk: that much stands still, the wood over it leaves it upright, and the top leans by the same angle as before
    {
        const float2 curve = WindCurve(1.0f, 0.0f, 0.0f, 5.6f, 1.8f);
        const auto blown = [&](float y) { return length(WindTrunk(float3(0.0f, y, 0.0f), heading, curve, 1.8f) - float3(0.0f, y, 0.0f)); };
        CHECK(blown(0.5f) < 1.0e-5f && blown(1.8f) < 1.0e-5f && blown(2.0f) < 0.01f && blown(5.6f) > 0.5f);
        const float2 whole = WindCurve(1.0f, 0.0f, 0.0f, 5.6f, 0.0f);
        CHECK(std::fabs(length(float3(curve.x, 0.0f, curve.y)) * 3.8f - length(float3(whole.x, 0.0f, whole.y)) * 5.6f) < 1.0e-4f);
    }
    // only the storm presses a crown and bends it the more: at noon, in the evening and in the clear night nothing of it is there
    for (const float calm : {0.12f * WIND_CREST, 0.36f * WIND_CREST, 0.35f * WIND_CREST}) // the tops of their gusts
    {
        const float3 corner(1.2f, 5.0f, 0.4f);
        CHECK(WindStorm(calm) == 0.0f && length(WindPress(corner, heading, calm) - corner) == 0.0f);
        CHECK(std::fabs(WindCurve(calm, 2.0f, 0.0f, kTall, 0.0f).x) * kTall <= WIND_LEAN * calm * calm + 1.0e-6f);
    }
    const float3 wayOfWind(std::sin(heading), 0.0f, std::cos(heading));
    const float3 lee = WindPress(up * 3.0f + wayOfWind, heading, 1.0f) - up * 3.0f;
    const float3 face = WindPress(up * 3.0f - wayOfWind, heading, 1.0f) - up * 3.0f;
    CHECK(std::fabs(length(lee) - 1.55f) < 1.0e-4f && std::fabs(length(face) - 0.55f) < 1.0e-4f); // drawn out to the lee, flat to the wind
    CHECK(length(WindPress(up * 3.0f, heading, 1.0f) - up * 3.0f) < 1.0e-6f);                     // the trunk stays
    // no wind: nothing moves; far off no leaf trembles
    CHECK(length(Blown(float3(1.0f, 5.0f, 0.0f), 3.0f, 4.0f, 7.0f, heading, 0.0f, up) - float3(1.0f, 5.0f, 0.0f)) < 1.0e-5f);
    CHECK(WindFlutter(float3(1.0f, 3.0f, 0.0f), 1.0f, 2.0f, 0.0f, WIND_FAR) == 0.0f);
    // the copy of the field in C++ (src/scene/Wind.h) is the same one
    for (int i = 0; i < 4000; ++i)
    {
        const float k = static_cast<float>(i);
        const float x = 61.0f * std::sin(1.7f * k);
        const float z = 58.0f * std::cos(2.3f * k);
        const float strength = std::fmod(0.137f * k, 1.0f);
        CHECK(std::fabs(WindAt(x, z, 0.9f * k, 0.001f * k, strength) - dl::wind::Air{strength, 0.001f * k, 0.9f * k}.At(x, z)) < 1.0e-4f);
    }
    // in a light wind there are lulls and gusts, each for a good part of the time; the storm has no lull
    for (const auto& [strength, low, top] : {std::array{0.35f, 0.25f, 1.35f}, std::array{1.0f, 0.75f, 1.0f}})
    {
        int lull = 0;
        int gust = 0;
        float sum = 0.0f;
        for (int i = 0; i < 6000; ++i)
        {
            const float wind = WindAt(20.0f, 5.0f, 0.1f * static_cast<float>(i), heading, strength) / strength;
            CHECK(wind > low - 1.0e-3f && wind < top + 1.0e-3f);
            sum += wind;
            lull += wind < low + 0.2f * (top - low) ? 1 : 0;
            gust += wind > top - 0.2f * (top - low) ? 1 : 0;
        }
        std::printf("  a wind of %.2f: %.0f %% of the time a lull, %.0f %% a gust, the mean %.2f of it\n", static_cast<double>(strength), lull / 60.0, gust / 60.0, static_cast<double>(sum) / 6000.0);
        CHECK(lull > 1200 && gust > 600);
        CHECK(sum > 0.65f * 6000.0f); // the strength of the set is near what blows
    }
    // a gust reaches a plant 14 m down the wind later, by the way over its speed
    for (int i = 0; i < 50; ++i)
    {
        const float t = 0.31f * static_cast<float>(i);
        const float there = WindAt(3.0f + 14.0f * std::sin(heading), 4.0f + 14.0f * std::cos(heading), t + 14.0f / WIND_GUST_SPEED, heading, 1.0f);
        CHECK(std::fabs(WindAt(3.0f, 4.0f, t, heading, 1.0f) - there) < 0.01f);
    }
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
    CHECK(levels.size() == 4 && levels.back().side == 16); // 128, 64, 32, 16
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

/// The cards of the real plants in the storm: each keeps its shape, and no corner leaves the box of the square its plant stands on.
void TestCards(std::vector<dl::PlantShape> shapes)
{
    const float heading = 1.22f; // the storm's (config/default.ini)
    const float3 eye(-4.0f, 1.6f, 1.0f); // from the foot
    float least = 1.0f;
    float most = 1.0f;
    float bent = 0.0f;
    int outside = 0;
    for (dl::PlantShape& shape : shapes)
    {
        if (shape.tied || shape.plants.empty())
        {
            continue;
        }
        shape.plants.resize(1);
        dl::SortPlants(shape, 0.0f);
        const dl::BatchCell& box = shape.cells[0];
        const dl::PlantInstance& plant = shape.plants[0];
        const float size = plant.greenA[3];
        const float tall = dl::ExtentOf(shape).high * size;
        const float c = std::cos(plant.place[3]);
        const float s = std::sin(plant.place[3]);
        const auto turned = [&](const float* p) { return float3(p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c); };
        for (std::size_t i = shape.solidIndices; i < shape.indices.size(); i += dl::kCardIndices)
        {
            for (int f = 0; f < 60; ++f)
            {
                float3 rest[3];
                float3 now[3];
                for (std::size_t k = 0; k < 3; ++k)
                {
                    const dl::PlantVertex& v = shape.vertices[shape.indices[i + k]];
                    rest[k] = turned(v.position) * size;
                    now[k] = BlownCard(rest[k], turned(v.middle) * size, turned(v.face), turned(v.middle) * size - eye, tall, plant.place[0], plant.place[2], 0.37f * static_cast<float>(f), heading, 1.0f, turned(v.normal));
                    const float at[3] = {now[k].x, now[k].y, now[k].z};
                    for (int a = 0; a < 3; ++a)
                    {
                        outside += at[a] + plant.place[a] < box.lo[a] || at[a] + plant.place[a] > box.hi[a] ? 1 : 0;
                    }
                }
                const float one = length(now[1] - now[0]) / length(rest[1] - rest[0]);
                const float other = length(now[2] - now[1]) / length(rest[2] - rest[1]);
                least = std::min(least, std::min(one, other));
                most = std::max(most, std::max(one, other));
                bent = std::max(bent, std::fabs(one - other));
            }
        }
    }
    std::printf("  storm: the edges of a card are %.2f to %.2f of their length, two edges of one card at most %.4f apart\n", static_cast<double>(least), static_cast<double>(most),
                static_cast<double>(bent));
    CHECK(outside == 0);
    CHECK(least > 0.999f && most < 1.001f && bent < 0.001f);
    // the turn toward the eye goes with the cosine without a step, also where the card stands edge on
    const float3 look(0.0f, 0.0f, 1.0f);
    for (int i = -200; i < 200; ++i)
    {
        const float a = 0.005f * static_cast<float>(i);
        const float b = a + 0.005f;
        const float3 one = WindShown(float3(0.0f, -std::sin(a), std::cos(a)), float3(0.0f, std::cos(a), std::sin(a)), look);
        const float3 next = WindShown(float3(0.0f, -std::sin(b), std::cos(b)), float3(0.0f, std::cos(b), std::sin(b)), look);
        CHECK(std::fabs(one.y) + 1.0e-3f >= std::fabs(std::sin(a)) && std::fabs(one.y - next.y) < 0.16f);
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
        const float tiles = static_cast<float>(dl::kLeafTiles);
        for (std::size_t k = 0; k < shape.indices.size(); ++k)
        {
            const dl::PlantVertex& v = shape.vertices[shape.indices[k]];
            const float length = std::sqrt(v.normal[0] * v.normal[0] + v.normal[1] * v.normal[1] + v.normal[2] * v.normal[2]);
            CHECK(std::fabs(length - 1.0f) < 0.01f && v.sky >= 0.0f && v.sky <= 1.0f && (v.leaf == 0.0f || (v.leaf >= 1.0f && v.leaf < 3.0f)));
            const bool card = k >= shape.solidIndices;
            CHECK(card == (v.picture[0] >= 0.0f));
            const dl::PlantVertex& first = shape.vertices[shape.indices[k - k % 3]]; // of its triangle: a card lies in one tile and has one draw for the storm
            CHECK(!card || (v.leaf >= 1.0f && v.leaf == first.leaf && std::floor(v.picture[0] * tiles) == std::floor(first.picture[0] * tiles) &&
                            std::floor(v.picture[1] * tiles) == std::floor(first.picture[1] * tiles)));
        }
    }
    CHECK(plants == town.plants.size());
    TestCards(shapes);
    std::printf("  town: %zu plants of %zu prototypes\n", plants, shapes.size());
}

} // namespace

int main()
{
    TestSquares();
    TestStreaks();
    TestWind();
    TestMips();
    TestTown();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
