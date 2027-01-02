// test_town.cpp - tests of the town as data (no window, no GPU): src/scene/Town.h, src/scene/TriMesh.h and the walking
// body on them (src/scene/Player.h SetTown). Reads data/town.dlt (python tools/dlmap.py build).
// What is checked:
//   1. the file: a bad magic, another version, a file cut short and bytes after the end are refused
//   2. the data: polygons, materials, stations and streets; every material used exists
//   3. the triangle solid: a ball resting on a floor, pushed out of a wall from either side, a surface found under a
//      point
//   4. drawn: the one batch of the island (the terrain from above; the water is not drawn); the front of every triangle
//      faces along its normal; each vertex carries the colour of the evening and that of the storm night (colorB)
//   5. the start: the body stands on the quay in the evening and the storm night, out of the water; walking north from it for 0.8 s keeps
//      it on the quay (tests/play_pier.txt does that in the game and reads the height of the eye)
//   6. the streets (the ways of the island, tools/map/island/ways.py): each ends at two places of the town; the real
//      body walks along each, there and back, where the plan says it is open, and is stopped on it or under the water
//      where it says closed
//   7. the water: under a water is in the water, over it is not
//   8. the step up of the body (src/scene/PlayerStep.h StepUp): a stair of risers of 0.19 m is walked up and down
//      at the pace of the level, and what is shown rises smoothly (no frame lifts the eye by more than
//      0.1 m); a ledge of 0.40 m is a step, of 0.60 m and more a wall to the walk; no step where a beam leaves no room
//      over it, none onto a bank too steep to stand on; a wall beside a ramp never lifts the body off the ramp
//   9. the squares of the batch (src/render/StaticBatch.h, Culling.h): the town's batch sorted into squares of 16 m
//      keeps every triangle; from the views of tools/perf.ps1 no triangle of a square that is culled can be seen (each
//      lies wholly outside one plane of the camera), and some squares are culled
//  10. the distance of the sea from the coast (render/ShoreMap.h, version 25): there and over the whole island; 0 on the quay,
//      10 m out from the quay's face where the map tool says so (tools/map/island/land.py QUAY_FACE), its far
//      reach off the map, and never shrinking from the quay's face out to sea
//  11. nothing that is drawn in any state stands outside the box at whose side a mirrored ray stops (shaders/water.hlsli LeavesIsland)
// Returns 1 when a check fails.

#include "check.h"
#include "shipped_town.h"
#include "render/Culling.h"
#include "render/StaticBatch.h"
#include "scene/BeatPlaces.h"
#include "scene/Moments.h"
#include "scene/Player.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <utility>
#include <unordered_map>
#include <vector>

// the shader maths, as C++ (the order matters: see tests/hlsl_shim.h)
#include "hlsl_shim.h"

#include "../shaders/lighting.hlsli"
#include "../shaders/reflect.hlsli"

#include "hlsl_shim_end.h"

namespace
{

using dl::Player;
using dl::Vec3;
namespace town = dl::town;

constexpr float kDt = 1.0f / 60.0f;

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

void TestFile()
{
    town::TownData d;
    std::string error;
    const unsigned char junk[16] = {'N', 'O', 'T', 'A', 'T', 'O', 'W', 'N', 1, 0, 0, 0, 0, 0, 0, 0};
    CHECK(!d.Parse(junk, sizeof(junk), error) && !error.empty());
    unsigned char head[12] = {'D', 'L', 'T', 'O', 'W', 'N', 0, 0, 99, 0, 0, 0};
    CHECK(!d.Parse(head, sizeof(head), error) && error.find("version") != std::string::npos);
    std::ifstream in(town::kPath,
                     std::ios::binary); // WHY not fopen: MSVC warns C4996 on it; this is the same in both compilers
    CHECK(in.good());
    if (!in.good())
    {
        return;
    }
    std::vector<unsigned char> bytes((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    CHECK(d.Parse(bytes.data(), bytes.size(), error));
    CHECK(!d.Parse(bytes.data(), bytes.size() - 7, error) &&
          d.polygons.empty()); // cut short: nothing half-read is kept
    const std::vector<unsigned char> sea(bytes.begin() + 12, bytes.begin() + 16); // the first float of the file
    for (const std::uint32_t bits : {0x7FC00000u, 0x7F800000u, 0x7149F2CAu})      // not a number, infinity, 10^30
    {
        std::memcpy(bytes.data() + 12, &bits, 4);
        CHECK(!d.Parse(bytes.data(), bytes.size(), error));
    }
    std::copy(sea.begin(), sea.end(), bytes.begin() + 12);
    bytes.push_back(0);
    CHECK(!d.Parse(bytes.data(), bytes.size(), error));
}

void TestData()
{
    const town::TownData& t = Town();
    std::printf("  town: %zu polygons, %zu vertices, %zu materials, %zu places, %zu streets\n", t.polygons.size(),
                t.vertices.size(), t.materials.size(), t.places.size(), t.streets.size());
    CHECK(t.polygons.size() > 3000 && t.materials.size() >= 20 && t.places.size() >= 10 && t.streets.size() >= 8);
    int water = 0;
    bool ok = true;
    for (const town::Polygon& p : t.polygons)
    {
        ok = ok && p.material < t.materials.size() && p.first + p.count <= t.vertices.size();
        water += p.kind == town::Kind::Water ? 1 : 0;
    }
    CHECK(ok && water >= 3 && static_cast<std::size_t>(water) == t.waters.size());
    const town::Place* quay = nullptr;
    for (const town::Place& p : t.places)
    {
        quay = p.name == "the quay (start)" ? &p : quay;
    }
    CHECK(quay != nullptr && std::hypot(quay->at.x - t.spawn.x, quay->at.z - t.spawn.z) < 20.0f);
    // nothing is "the next thing to do": the island is open and knowledge is the only key (docs/DESIGN.md 3.4); the game starts in the
    // evening at the quay, facing the sea gate and the lighthouse
    CHECK(t.startState == dl::scene::kStateEvening);
    CHECK(t.spawnPitch > 0.0f && t.spawnPitch < 0.4f && t.plan.Valid());
    CHECK(Near(t.sea, -0.2f, 1e-4f)); // the game's sea lies under the water of the harbour
}

void TestTriMesh()
{
    town::TriMesh m;
    // a floor of 10 x 10 m at y 0 and a wall at x 2 from z -5 to 5, 3 m high
    m.Add({-5, 0, -5}, {-5, 0, 5}, {5, 0, 5});
    m.Add({-5, 0, -5}, {5, 0, 5}, {5, 0, -5});
    m.Add({2, 0, -5}, {2, 3, -5}, {2, 3, 5});
    m.Add({2, 0, -5}, {2, 3, 5}, {2, 0, 5});
    m.Add({0, 0, 0}, {1, 0, 0}, {2, 0, 0}); // no area: left out
    m.Build();
    CHECK(m.TriangleCount() == 4);
    Vec3 c{0.0f, 0.2f, 0.0f};
    CHECK(m.PushOut(c, 0.35f) > 0.1f && Near(c.y, 0.35f, 1e-4f)); // resting on the floor
    Vec3 w{1.8f, 1.0f, 0.0f};
    m.PushOut(w, 0.35f);
    CHECK(Near(w.x, 1.65f, 1e-4f)); // out of the wall to the side it came from
    Vec3 e{2.2f, 1.0f, 0.0f};
    m.PushOut(e, 0.35f);
    CHECK(Near(e.x, 2.35f, 1e-4f)); // and from the other side
    float y = 0.0f;
    CHECK(m.HighestBelow(-1.0f, -1.0f, 1.0f, -1.0f, y) && Near(y, 0.0f, 1e-5f) &&
          !m.HighestBelow(20.0f, 0.0f, 1.0f, -1.0f, y));
    Vec3 far{50.0f, 0.0f, 50.0f};
    CHECK(m.PushOut(far, 0.35f) == 0.0f);
}

void TestPainted()
{
    using town::TownData;
    // the materials that are painted by hand, by prefix (a new plaster or tile is painted without a change of the game)
    CHECK(TownData::Painted("stone") && TownData::Painted("stone_dark") && TownData::Painted("rock") &&
          TownData::Painted("paving"));
    CHECK(TownData::Painted("plaster0") && TownData::Painted("plaster7") && TownData::Painted("chimney"));
    CHECK(TownData::Painted("roof") && TownData::Painted("roof4") && TownData::Painted("grass") &&
          TownData::Painted("field") && TownData::Painted("sand") && TownData::Painted("debris"));
    CHECK(!TownData::Painted("wood") && !TownData::Painted("door") && !TownData::Painted("iron") &&
          !TownData::Painted("gold") && !TownData::Painted("copper") && !TownData::Painted("window") &&
          !TownData::Painted("lantern"));
    CHECK(!TownData::Painted("shutter") && !TownData::Painted("shutter3") && !TownData::Painted("cloth") &&
          !TownData::Painted("bloom") && !TownData::Painted("water") && !TownData::Painted("tree") &&
          !TownData::Painted("cypress") && !TownData::Painted("moss"));
    CHECK(!TownData::Painted(""));
}

/// The paint of the surfaces (docs/DESIGN.md 6.2): the kind by the name of the material, the grain by the board, the eave or the sweep.
void TestPaint()
{
    namespace scene = dl::scene;
    using scene::Paint;
    using town::TownData;
    const auto kindOf = [](const char* name)
    {
        town::Material m;
        m.name = name;
        return TownData::PaintOf(m);
    };
    CHECK(kindOf("plaster7") == Paint::Plaster && kindOf("stone_dark") == Paint::Stone && kindOf("wood3") == Paint::Wood);
    CHECK(kindOf("roof4") == Paint::Roof && kindOf("shutter") == Paint::Enamel && kindOf("trim12") == Paint::Colour && kindOf("iron") == Paint::Iron && kindOf("rock") == Paint::Rock);
    CHECK(kindOf("paving") == Paint::Floor && kindOf("wood_in 3") == Paint::Boards);
    for (const char* plain : {"ground", "grass", "masonry", "glass", "cloth2", "foliage", "flower", "lit", ""})
    {
        CHECK(kindOf(plain) == Paint::None);
    }
    town::Material lamp;
    lamp.name = "iron";
    lamp.shinesB = true;
    CHECK(TownData::PaintOf(lamp) == Paint::None); // what glows is a lamp's

    const auto vertex = [](Paint kind, const Vec3& normal, const Vec3& board)
    {
        dl::BatchVertex v{};
        v.normal[0] = normal.x;
        v.normal[1] = normal.y;
        v.normal[2] = normal.z;
        TownData::GivePaint(v, TownData::FacePaint(kind, normal.y, normal.y), board);
        return v;
    };
    const Vec3 up{0.0f, 1.0f, 0.0f};
    const Vec3 wall{0.0f, 0.0f, 1.0f};
    const Vec3 slope{0.6f, 0.8f, 0.0f};
    CHECK(vertex(Paint::Stone, wall, {}).params[0] == scene::PaintCode(Paint::Stone) && vertex(Paint::Stone, up, {}).params[0] == scene::PaintCode(Paint::Floor)); // a floor is worn smooth
    CHECK(vertex(Paint::Roof, up, {}).params[0] == 0.0f && vertex(Paint::Roof, {0.6f, -0.8f, 0.0f}, {}).params[0] == 0.0f);
    const dl::BatchVertex tiles = vertex(Paint::Roof, slope, {});
    CHECK(tiles.params[0] == scene::PaintCode(Paint::Roof) && Near(tiles.params[1], 0.0f, 1e-6f) && Near(tiles.params[2], 1.0f, 1e-6f)); // along the eave
    const dl::BatchVertex falling = vertex(Paint::Wood, wall, {3.0f, -4.0f, 0.0f});
    CHECK(Near(falling.params[1], -0.6f, 1e-6f) && falling.params[2] == 0.0f); // turned round: the grain never falls
    CHECK(vertex(Paint::Wood, wall, {}).params[0] == 0.0f);

    // two boards in one mesh, one standing, one lying: each has the grain of its own length, and no diagonal is taken for it
    town::ArtMesh m;
    const auto add = [&m](float x, float wide, float high)
    {
        const std::uint32_t first = static_cast<std::uint32_t>(m.vertices.size());
        for (const Vec3& p : {Vec3{x, 0.0f, 0.0f}, Vec3{x, high, 0.0f}, Vec3{x + wide, high, 0.0f}, Vec3{x + wide, 0.0f, 0.0f}})
        {
            m.vertices.push_back({p, {0.0f, 0.0f, -1.0f}, {}});
        }
        for (const std::uint32_t k : {0u, 1u, 2u, 0u, 2u, 3u})
        {
            m.indices.push_back(first + k);
        }
    };
    add(0.0f, 0.2f, 2.0f);
    add(1.0f, 3.0f, 0.2f);
    town::TownData t;
    town::Material wood;
    wood.name = "wood";
    t.materials.push_back(wood);
    t.art.push_back(m);
    const dl::BatchMesh baked = t.Bake(TownData::kBase);
    for (std::size_t i = 0; i < 8; ++i)
    {
        CHECK(baked.vertices[i].params[0] == scene::PaintCode(Paint::Wood) && Near(std::fabs(baked.vertices[i].params[1]), i < 4 ? 0.0f : 1.0f, 1e-6f));
    }

    // the edge of a roof has tiles, a pot of the same clay has none
    const auto edgeOf = [](bool sloped)
    {
        town::TownData r;
        town::Material clay;
        clay.name = "roof";
        r.materials.push_back(clay);
        town::ArtMesh mesh;
        mesh.vertices = {{{0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {}}, {{0.0f, 1.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {}}, {{1.0f, 1.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {}}};
        mesh.indices = {0, 1, 2};
        if (sloped)
        {
            const Vec3 n{0.0f, 0.8f, -0.6f};
            mesh.vertices.insert(mesh.vertices.end(), {{{0.0f, 1.0f, 0.0f}, n, {}}, {{0.0f, 1.6f, 0.8f}, n, {}}, {{1.0f, 1.6f, 0.8f}, n, {}}});
            mesh.indices.insert(mesh.indices.end(), {3, 4, 5});
        }
        r.art.push_back(mesh);
        return r.Bake(TownData::kBase).vertices[0].params[0];
    };
    CHECK(edgeOf(true) == scene::PaintCode(Paint::Roof) && edgeOf(false) == 0.0f);

    // a wall and a rounded step that share two corners: the step is plain as a whole, and the wall keeps its paint up to the edge
    {
        town::TownData r;
        town::Material stone;
        stone.name = "stone";
        r.materials.push_back(stone);
        town::ArtMesh mesh;
        mesh.vertices = {{{0.0f, 0.0f, 0.0f}, wall, {}}, {{0.0f, 1.0f, 0.0f}, wall, {}}, {{1.0f, 1.0f, 0.0f}, wall, {}}, {{0.0f, 1.0f, -1.0f}, up, {}}};
        mesh.indices = {0, 1, 2, 1, 3, 2};
        r.art.push_back(mesh);
        const dl::BatchMesh step = r.Bake(TownData::kBase);
        CHECK(step.vertices.size() == 6 && step.indices.size() == 6);
        for (std::size_t k = 0; k < step.indices.size(); ++k)
        {
            CHECK(step.vertices[step.indices[k]].params[0] == scene::PaintCode(k < 3 ? Paint::Stone : Paint::Floor));
        }
    }

    // the town: every kind is there, each grain is a direction, what has a code of its own keeps it, and no triangle carries two kinds
    const dl::BatchMesh all = Town().Bake(TownData::kBase);
    std::size_t mixed = 0;
    for (std::size_t k = 0; k + 2 < all.indices.size(); k += 3)
    {
        const float code = all.vertices[all.indices[k]].params[0];
        const bool same = all.vertices[all.indices[k + 1]].params[0] == code && all.vertices[all.indices[k + 2]].params[0] == code;
        mixed += code < 0.5f && !same ? 1u : 0u; // the code of a window's glass goes with the height (GlassCode)
    }
    CHECK(mixed == 0);
    std::array<std::size_t, 15> count{};
    bool sound = true;
    std::size_t indoors = 0;
    for (const dl::BatchVertex& v : all.vertices)
    {
        const float code = std::round(v.params[0] * scene::kPaintCodes);
        if (code > 0.0f && v.params[0] < 0.5f)
        {
            const float over = v.params[0] * scene::kPaintCodes - code; // 0, or what a surface in a room has more
            indoors += over > 0.125f ? 1u : 0u;
            sound = sound && (std::abs(over) < 1.0e-4f || std::abs(over - scene::kPaintIndoors) < 1.0e-4f) && code <= 14.0f && v.params[1] * v.params[1] + v.params[2] * v.params[2] <= 1.0001f && v.params[3] == 0.0f;
            ++count[static_cast<std::size_t>(code)];
        }
    }
    CHECK(sound && std::count(count.begin() + 1, count.end(), 0u) == 0);
    CHECK(indoors > 1000 && indoors < all.vertices.size() / 4); // the rooms are a small part of the town
}

void TestDrawn()
{
    const town::TownData& t = Town();
    {
        const dl::BatchMesh drawn = t.Bake(town::TownData::kBase);
        std::printf("  drawn: %zu triangles, %zu vertices\n", drawn.indices.size() / 3, drawn.vertices.size());
        CHECK(drawn.indices.size() > 5000 * 3 && drawn.indices.size() % 3 == 0);
        // the front of every triangle faces along its normal (the static batch culls back faces). The art meshes come
        // last (TownBake.h Bake; after them only what one night decides on) with their own smooth normals: there the three normals together are the measure, and a
        // few slivers of the booleans may lean the other way
        std::size_t artIndices = 0;
        for (const town::ArtMesh& m : t.art)
        {
            artIndices += m.indices.size() * ((m.flags & town::ArtMesh::kBothSides) != 0 ? 2u : 1u);
        }
        const std::size_t artTo = drawn.parts.empty() ? drawn.indices.size() : drawn.parts.front().firstIndex;
        const std::size_t artFrom = artTo - artIndices;
        int wrong = 0;
        int artWrong = 0;
        for (std::size_t i = 0; i + 2 < drawn.indices.size(); i += 3)
        {
            const dl::BatchVertex& a = drawn.vertices[drawn.indices[i]];
            const dl::BatchVertex& b = drawn.vertices[drawn.indices[i + 1]];
            const dl::BatchVertex& c = drawn.vertices[drawn.indices[i + 2]];
            const Vec3 n = dl::tri::Cross(
                Vec3{b.position[0] - a.position[0], b.position[1] - a.position[1], b.position[2] - a.position[2]},
                Vec3{c.position[0] - a.position[0], c.position[1] - a.position[1], c.position[2] - a.position[2]});
            if (i < artFrom || i >= artTo)
            {
                const float along = n.x * a.normal[0] + n.y * a.normal[1] + n.z * a.normal[2];
                wrong += along < -1.0e-6f ? 1 : 0;
            }
            else
            {
                const float along = n.x * (a.normal[0] + b.normal[0] + c.normal[0]) + n.y * (a.normal[1] + b.normal[1] + c.normal[1]) +
                                    n.z * (a.normal[2] + b.normal[2] + c.normal[2]);
                artWrong += along < 0.0f ? 1 : 0;
            }
        }
        std::printf("  art triangles facing away from their normals: %d of %zu\n", artWrong, artIndices / 3);
        CHECK(wrong == 0);
        CHECK(static_cast<std::size_t>(artWrong) * 100u <= artIndices / 3u);
        // the town's water is not in the drawn batch (the sea round the eye is the water seen): no vertex is drawn as water
        bool noWater = true;
        for (const dl::BatchVertex& v : drawn.vertices)
        {
            noWater = noWater && v.params[0] != dl::scene::kMatSea;
        }
        CHECK(noWater);
        // the alpha is 1 for what is painted by hand (stone, plaster, tile, ground) and 0 for what keeps its own
        // colour: a share of each, nothing in between. Each vertex carries the colour of the storm night beside that of
        // the evening (the one batch drawn in the night's light): the palettes of the two states part (tools/map/town/materials.py fit)
        bool binary = true;
        std::size_t painted = 0;
        std::size_t counted = 0;
        std::size_t apart = 0;
        for (std::size_t i = 0; i < drawn.vertices.size(); i += 97)
        {
            const dl::BatchVertex& v = drawn.vertices[i];
            binary = binary && (v.color[3] == 0.0f || v.color[3] == 1.0f);
            painted += v.color[3] == 1.0f ? 1 : 0;
            apart += std::fabs(v.color[0] - v.colorB[0]) + std::fabs(v.color[1] - v.colorB[1]) +
                             std::fabs(v.color[2] - v.colorB[2]) > 1.0e-3f
                         ? 1
                         : 0;
            ++counted;
        }
        CHECK(binary && painted * 4 > counted && painted * 20 < counted * 19);
        CHECK(apart * 2 > counted);
        std::printf("  painted: %.0f%% of the drawn vertices; another colour in the storm night: %.0f%%\n",
                    100.0 * static_cast<double>(painted) / static_cast<double>(counted),
                    100.0 * static_cast<double>(apart) / static_cast<double>(counted));
    }
}

struct Walker
{
    town::TriMesh island;
    std::array<town::TriMesh, dl::scene::kStateCount> props; ///< [state]: its solid props, as app/TownSession.cpp builds them
    town::Moments moments;
    town::Things things; ///< the things of the town in their first state: a fill in a portal (the stall stair in the storm night) and the gate are solids too
    Player body;
    int state = 0; ///< the prop state its body meets (scene/SceneData.h)

    explicit Walker(const town::TownData& t)
        : island(t.BuildMesh(town::TownData::kBase)),
          props(t.BuildProps()), moments(&island, props)
    {
        things.Init(t);
        things.ApplyTo(moments);
        body.SetTown(&moments);
    }
    Walker(const Walker&) = delete;
    Walker& operator=(const Walker&) = delete;

    void PlaceAt(const Vec3& feet)
    {
        body.SetSpawn(feet);
        body.Respawn();
        for (int i = 0; i < 30; ++i)
        {
            body.Update({}, {0.0f, 0.0f, 1.0f}, state, kDt);
        }
    }

    /// Walks to (x, z), steering round what the straight way meets. False when no steering makes headway, or when it
    /// falls far.
    bool WalkTo(float x, float z)
    {
        // A player steers: when the way straight at the target makes no headway for 0.4 s, the walker bends away from
        // it by an angle (to one side for 0.5 s, then to the other, with wider and then smaller angles) and tries
        // again. Only a way that no steering opens (a puzzle, a wall, a gap) ends the walk, 1.5 s after the last try.
        constexpr int kTries = 6;
        constexpr float kBends[kTries] = {0.5f, -0.5f, 1.0f, -1.0f, 1.6f, -1.6f};
        float bestD = 1.0e9f;
        float sinceBetter = 0.0f;
        float bend = 0.0f;
        float bendLeft = 0.0f;
        int tries = 0;
        for (int i = 0; i < 60 * 40; ++i)
        {
            const float dx = x - body.Feet().x;
            const float dz = z - body.Feet().z;
            const float d = std::sqrt(dx * dx + dz * dz);
            if (d < 0.6f)
            {
                return true;
            }
            if (d < bestD - 0.05f)
            {
                bestD = d;
                sinceBetter = 0.0f;
            }
            else if (bendLeft <= 0.0f && (sinceBetter += kDt) > (tries < kTries ? 0.4f : 1.5f))
            {
                if (tries >= kTries)
                {
                    return false;
                }
                bend = kBends[tries++];
                bendLeft = 0.5f;
                sinceBetter = 0.0f;
            }
            if (bendLeft > 0.0f)
            {
                bendLeft -= kDt;
                if (bendLeft <= 0.0f)
                {
                    bend = 0.0f;
                    sinceBetter = 0.0f;
                }
            }
            const float cb = std::cos(bend);
            const float sb = std::sin(bend);
            Player::Input in;
            in.moveForward = 1.0f;
            body.Update(in, {(cb * dx - sb * dz) / d, 0.0f, (sb * dx + cb * dz) / d}, state, kDt);
        }
        return false;
    }

    /// Walks a way `width` metres wide from the first point of its middle line to the last. Where a stair leaves the way or a trough stands in it a
    /// player keeps to one side, so each point is walked to on five places across the way, from each of those that the point before was reached on, and
    /// the way is walked when one of them gets to its end at its height. Returns the point that none reached; the count of points when all were.
    std::size_t WalkWay(const std::vector<Vec3>& line, float width)
    {
        PlaceAt({line.front().x, line.front().y + 0.1f, line.front().z});
        std::vector<Player> on;
        if (body.Grounded())
        {
            on.push_back(body);
        }
        const float side = width * 0.5f - body.GetSettings().radius;
        for (std::size_t k = 1; k < line.size(); ++k)
        {
            const Vec3 at = line[k];
            const Vec3 before = line[k - 1];
            const float length = std::max(std::hypot(at.x - before.x, at.z - before.z), 1.0e-3f);
            std::vector<Player> next;
            for (const float part : {0.0f, 0.5f, -0.5f, 1.0f, -1.0f})
            {
                const float off = side * part / length;
                for (const Player& from : on)
                {
                    body = from;
                    if (WalkTo(at.x - (at.z - before.z) * off, at.z + (at.x - before.x) * off) && Near(body.Feet().y, at.y, 0.8f))
                    {
                        next.push_back(body);
                        break;
                    }
                }
            }
            if (next.empty())
            {
                return k;
            }
            on = next;
        }
        return on.empty() ? 0 : line.size();
    }
};

void TestStart()
{
    const town::TownData& t = Town();
    for (int state = 0; state < dl::scene::kStateCount; ++state)
    {
        Walker w(t);
        w.state = state;
        w.PlaceAt(t.spawn);
        CHECK(w.body.Grounded() && Near(w.body.Feet().y, t.spawn.y, 0.1f) && !t.Submerged(w.body.Feet()));
        CHECK(w.moments.Supports(w.body.Feet(), w.body.GetSettings().radius, state)); // a safe place in every state
        Player::Input in;
        in.moveForward = 1.0f;
        for (int i = 0; i < 48; ++i)
        {
            w.body.Update(in, {0.0f, 0.0f, 1.0f}, state, kDt);
        }
        for (int i = 0; i < 40; ++i)
        {
            w.body.Update({}, {0.0f, 0.0f, 1.0f}, state, kDt);
        }
        CHECK(w.body.Feet().z - t.spawn.z > 1.8f && Near(w.body.Feet().y, t.spawn.y, 0.2f));
    }
}

/// The ways of the island, walked by the real body from end to end in the evening, the island the things stand in. A way that
/// the evening's bit of its prop states (bits 2-5 of its kind) says is open is walked end to end; one that it says is closed is stopped on it, or
/// lies under the water. A way that does not match is listed.

void TestStreets()
{
    const town::TownData& t = Town();
    bool joined = true;
    for (const town::Street& s : t.streets)
    {
        int ends = 0;
        for (const town::Place& p : t.places)
        {
            ends += (std::hypot(p.at.x - s.line.front().x, p.at.z - s.line.front().z) < 1.0f ||
                     std::hypot(p.at.x - s.line.back().x, p.at.z - s.line.back().z) < 1.0f)
                        ? 1
                        : 0;
        }
        joined = joined && s.line.size() >= 2 && ends >= 2;
    }
    CHECK(joined);
    // OnStreet, where R gives the body back to: on every way, off it at its side, over it and in a garden under a wall
    bool on = true;
    for (const town::Street& s : t.streets)
    {
        on = on && t.OnStreet(s.line.front()) && t.OnStreet(s.line.back()) &&
             !t.OnStreet({s.line.front().x, s.line.front().y + 30.0f, s.line.front().z});
    }
    CHECK(on && !t.OnStreet({-24.5f, 17.0f, 20.0f}));
    {
        int walked = 0;
        std::string wrong;
        for (const town::Street& s : t.streets)
        {
            Walker w(t);
            std::size_t at = 0; // the point of the line that it was walking to when it stopped
            bool ok = true;
            for (const bool back : {false, true}) // there and back: nobody is left at the far end of a way
            {
                std::vector<Vec3> line = s.line;
                if (back)
                {
                    std::reverse(line.begin(), line.end());
                }
                const std::size_t k = ok ? w.WalkWay(line, s.width) : line.size();
                if (k < line.size())
                {
                    ok = false;
                    at = back ? line.size() - 1 - k : k;
                }
            }
            walked += ok ? 1 : 0;
            const bool open = ((s.kind >> 2) & dl::scene::kEvening) != 0; // open in the evening
            if (ok != open)
            {
                char where[200];
                std::snprintf(where, sizeof(where), "%s%s: %s (%s at %.1f %.1f %.1f, going to point %zu of %zu: %.1f %.1f %.1f)",
                              wrong.empty() ? "" : "; ", s.name.c_str(), open ? "open and not walked" : "closed and walked",
                              ok ? "ended" : "stopped", static_cast<double>(w.body.Feet().x),
                              static_cast<double>(w.body.Feet().y), static_cast<double>(w.body.Feet().z), at, s.line.size(),
                              static_cast<double>(s.line[at].x), static_cast<double>(s.line[at].y),
                              static_cast<double>(s.line[at].z));
                wrong += where;
            }
        }
        std::printf("  ways walked: %d of %zu\n", walked, t.streets.size());
        std::printf("  not as the plan says: %s\n", wrong.empty() ? "none" : wrong.c_str());
        CHECK(wrong.empty());
    }
}

void TestWater()
{
    const town::TownData& t = Town();
    // the sea of the harbour: a point under the surface of a water is in the water, and a point over it is not
    bool found = false;
    for (const std::uint32_t i : t.waters)
    {
        const town::Polygon& p = t.polygons[i];
        const Vec3& v = t.vertices[p.first];
        const Vec3& u = t.vertices[p.first + 2u];
        const Vec3 mid{(v.x + u.x) * 0.5f, v.y - 1.0f, (v.z + u.z) * 0.5f};
        if (t.Submerged(mid) && !t.Submerged({mid.x, v.y + 0.5f, mid.z}))
        {
            found = true;
            break;
        }
    }
    CHECK(found);
}

/// A box of triangles (the closed faces of x0..x1, y0..y1, z0..z1).
void AddBlock(town::TriMesh& m, float x0, float x1, float y0, float y1, float z0, float z1)
{
    const Vec3 v[8] = {{x0, y0, z0}, {x1, y0, z0}, {x1, y0, z1}, {x0, y0, z1},
                       {x0, y1, z0}, {x1, y1, z0}, {x1, y1, z1}, {x0, y1, z1}};
    const int q[6][4] = {{0, 1, 2, 3}, {4, 5, 6, 7}, {0, 1, 5, 4}, {1, 2, 6, 5}, {2, 3, 7, 6}, {3, 0, 4, 7}};
    for (const auto& f : q)
    {
        m.Add(v[f[0]], v[f[1]], v[f[2]]);
        m.Add(v[f[0]], v[f[2]], v[f[3]]);
    }
}

/// Walks the body along +z for `seconds`; returns the highest the feet were and the frames it was off the ground.
struct StepWalk
{
    float top = -1.0e9f;
    float endZ = 0.0f;
    int airFrames = 0;
    float eyeStep = 0.0f; ///< UNITS: metres: the largest change of the shown eye in one frame
    float offRamp = 0.0f; ///< UNITS: metres: the most the solid feet were over `ramp` (when it is given)
};

StepWalk WalkUp(const town::TriMesh& mesh, float seconds, float forward = 1.0f, Vec3 from = {0.0f, 0.0f, -2.0f},
                Vec3 look = {0.0f, 0.0f, 1.0f}, float (*ramp)(float) = nullptr)
{
    town::Moments moments(&mesh);
    Player body;
    body.SetTown(&moments);
    body.SetSpawn(from);
    body.Respawn();
    for (int i = 0; i < 30; ++i)
    {
        body.Update({}, {0.0f, 0.0f, 1.0f}, 0, kDt);
    }
    StepWalk w;
    Player::Input in;
    in.moveForward = forward;
    float eye = body.Eye().y;
    for (int i = 0; i < static_cast<int>(seconds / kDt); ++i)
    {
        body.Update(in, look, 0, kDt);
        w.eyeStep = std::max(w.eyeStep, std::fabs(body.Eye().y - eye));
        eye = body.Eye().y;
        if (ramp != nullptr)
        {
            w.offRamp = std::max(w.offRamp, body.SolidFeet().y - ramp(body.SolidFeet().z));
        }
        w.top = std::max(w.top, body.Feet().y);
        w.airFrames += body.Grounded() ? 0 : 1;
    }
    w.endZ = body.Feet().z;
    return w;
}

void TestStepUp()
{
    // a stair of ten risers of 0.19 m and treads of 0.28 m (as the stairs of the town, drawn as steps): walked up
    // with the feet on the ground nearly all the way, and walked down again
    town::TriMesh stair;
    AddBlock(stair, -20.0f, 20.0f, -1.0f, 0.0f, -20.0f, 20.0f);
    for (int k = 0; k < 10; ++k)
    {
        AddBlock(stair, -2.0f, 2.0f, 0.0f, 0.19f * static_cast<float>(k + 1), 0.28f * static_cast<float>(k),
                 14.0f);
    }
    stair.Build();
    const StepWalk up = WalkUp(stair, 3.0f);
    std::printf("  step up: a stair of 10 x 0.19 m: the feet reach %.2f m, %d frames in the air; the eye moves "
                "%.3f m in a frame at most\n",
                static_cast<double>(up.top), up.airFrames,
                static_cast<double>(up.eyeStep));
    CHECK(up.top > 1.85f && up.airFrames < 20 && up.endZ > 4.0f);
    CHECK(up.eyeStep < 0.1f); // shown smoothly: a riser of 0.19 m does not jerk the camera
    const StepWalk down = WalkUp(stair, 3.0f, -1.0f, {0.0f, 1.9f, 6.0f});
    CHECK(down.endZ < -2.0f && down.airFrames < 30);
    // single ledges: 0.40 m is a step; from 0.60 m on a ledge stops the walk
    for (const auto& [height, climbs] : {std::pair<float, bool>{0.40f, true}, {0.60f, false}, {1.2f, false}, {3.0f, false}})
    {
        town::TriMesh ledge;
        AddBlock(ledge, -20.0f, 20.0f, -1.0f, 0.0f, -20.0f, 20.0f);
        AddBlock(ledge, -3.0f, 3.0f, 0.0f, height, 0.0f, 6.0f);
        ledge.Build();
        const StepWalk w = WalkUp(ledge, 2.6f);
        CHECK((w.top > height - 0.05f) == climbs);
        CHECK(climbs ? w.endZ > 3.0f : w.endZ < 0.0f);
    }
    // a ledge of 0.40 m under a beam that leaves no room for the body over it: refused
    town::TriMesh low;
    AddBlock(low, -20.0f, 20.0f, -1.0f, 0.0f, -20.0f, 20.0f);
    AddBlock(low, -3.0f, 3.0f, 0.0f, 0.40f, 0.0f, 6.0f);
    AddBlock(low, -3.0f, 3.0f, 1.6f, 2.5f, -0.6f, 6.0f);
    low.Build();
    const StepWalk under = WalkUp(low, 2.0f);
    CHECK(under.top < 0.05f && under.endZ < 0.0f);
    // the walk up the stair keeps the pace of the walk on the level (no stall at each riser)
    town::TriMesh flat;
    AddBlock(flat, -20.0f, 20.0f, -1.0f, 0.0f, -20.0f, 20.0f);
    flat.Build();
    const StepWalk level = WalkUp(flat, 1.5f);
    const StepWalk climb = WalkUp(stair, 1.5f);
    std::printf("  step up: in 1.5 s the body walks %.2f m on the level and %.2f m up the stair\n",
                static_cast<double>(level.endZ + 2.0f), static_cast<double>(climb.endZ + 2.0f));
    CHECK(climb.endZ + 2.0f > 0.85f * (level.endZ + 2.0f));
    // a bank of 60 degrees, 3 m high: no level floor within the step, so it is none (a low bank whose top is within
    // the step is stepped onto, as a kerb is)
    town::TriMesh bank;
    AddBlock(bank, -20.0f, 20.0f, -1.0f, 0.0f, -20.0f, 20.0f);
    const Vec3 b0{-3.0f, 0.0f, 0.0f}, b1{3.0f, 0.0f, 0.0f}, b2{3.0f, 3.0f, 1.732f}, b3{-3.0f, 3.0f, 1.732f};
    bank.Add(b0, b1, b2);
    bank.Add(b0, b2, b3);
    const Vec3 t2{3.0f, 3.0f, 6.0f}, t3{-3.0f, 3.0f, 6.0f};
    bank.Add(b3, b2, t2);
    bank.Add(b3, t2, t3);
    bank.Build();
    const StepWalk steep = WalkUp(bank, 2.0f);
    std::printf("  step up: a bank of 60 degrees: the feet reach %.2f m\n", static_cast<double>(steep.top));
    CHECK(steep.top < 0.3f);
    // a ramp of 32 degrees (a stair of the town is stood on as one) with a wall along its side: walked up along the
    // wall, the body stays on the ramp (a wall beside a ramp is not a step)
    town::TriMesh ramp;
    AddBlock(ramp, -20.0f, 20.0f, -1.0f, 0.0f, -20.0f, 0.0f);
    const float rise = 8.0f * std::tan(32.0f * 3.14159265f / 180.0f);
    ramp.Add({-1.6f, 0.0f, 0.0f}, {1.6f, 0.0f, 0.0f}, {1.6f, rise, 8.0f});
    ramp.Add({-1.6f, 0.0f, 0.0f}, {1.6f, rise, 8.0f}, {-1.6f, rise, 8.0f});
    AddBlock(ramp, -2.05f, -1.6f, -1.0f, rise + 0.85f, 0.0f, 8.0f);
    ramp.Build();
    const StepWalk along = WalkUp(ramp, 1.6f, 1.0f, {-1.0f, 0.0f, -1.5f}, {-0.25f, 0.0f, 0.97f},
                                  [](float z) { return std::clamp(z, 0.0f, 8.0f) * 0.6249f; });
    std::printf("  step up: along the wall of a ramp the feet are at most %.2f m over it, %.1f m up it in 1.6 s\n",
                static_cast<double>(along.offRamp), static_cast<double>(along.endZ));
    CHECK(along.offRamp < 0.1f && along.endZ > 3.0f);
    // the step can be turned off
    Player off;
    Player::Settings s = off.GetSettings();
    s.stepHeight = -1.0f;
    off.SetSettings(s);
    CHECK(off.GetSettings().stepHeight == 0.0f);
}

} // namespace

/// The ground is lit as a surface and not as a heap of triangles (TownBake.h SmoothNormals: a smoothing group with a crease angle of 55 degrees). Looked at through Bake, the batch of the
/// game: (1) every normal is of unit length; (2) where the ground is gentle the normals of the vertices of neighbouring triangles that meet at one place are the same (a hill is
/// one surface: before, 29% of the faces of the island were more than 15 degrees from their neighbour and each was lit alone); (3) where two faces are more than 55 degrees apart
/// (a cliff, a cutting, the edge of a terrace) the two normals at that place are not the same (the crease stays sharp).
void TestSmoothGround()
{
    const town::TownData& t = Town();
    const dl::BatchMesh mesh = t.Bake(town::TownData::kBase);
    CHECK(!mesh.vertices.empty());
    // vertices of the ground by place (a centimetre): the normals that were given there
    std::unordered_map<long long, std::vector<Vec3>> at;
    const auto key = [](const float* p)
    {
        const auto r = [](float v) { return static_cast<long long>(std::llround(static_cast<double>(v) * 100.0)); };
        return ((r(p[0]) & 0xFFFFF) << 40) | ((r(p[1]) & 0xFFFFF) << 20) | (r(p[2]) & 0xFFFFF);
    };
    int bad = 0;
    for (const dl::BatchVertex& v : mesh.vertices)
    {
        const float len = std::sqrt(v.normal[0] * v.normal[0] + v.normal[1] * v.normal[1] + v.normal[2] * v.normal[2]);
        bad += std::fabs(len - 1.0f) > 1.0e-3f ? 1 : 0;
        if (v.params[0] == dl::scene::kMatGround) // the ground alone: the rocks and the houses have flat faces
        {
            at[key(v.position)].push_back({v.normal[0], v.normal[1], v.normal[2]});
        }
    }
    CHECK(bad == 0);
    int places = 0, gentleSame = 0, gentle = 0, sharp = 0, sharpApart = 0;
    for (const auto& [k, ns] : at)
    {
        if (ns.size() < 3)
        {
            continue;
        }
        ++places;
        float lo = 2.0f, hi = -2.0f;
        for (const Vec3& n : ns)
        {
            lo = std::fmin(lo, n.y);
            hi = std::fmax(hi, n.y);
        }
        const float spread = std::acos(std::fmax(-1.0f, std::fmin(1.0f, lo))) - std::acos(std::fmax(-1.0f, std::fmin(1.0f, hi))); // the angle from straight up, the most and the least
        if (spread < 0.45f && hi > 0.85f)  // a gentle place: all the faces within 26 degrees of each other and of the flat
        {
            ++gentle;
            float worst = 0.0f;
            for (const Vec3& n : ns)
            {
                worst = std::fmax(worst, std::fabs(n.x - ns[0].x) + std::fabs(n.y - ns[0].y) + std::fabs(n.z - ns[0].z));
            }
            gentleSame += worst < 0.12f ? 1 : 0;
        }
        else if (spread > 1.1f) // a cliff edge: faces more than 63 degrees apart
        {
            ++sharp;
            float worst = 0.0f;
            for (const Vec3& n : ns)
            {
                worst = std::fmax(worst, std::fabs(n.x - ns[0].x) + std::fabs(n.y - ns[0].y) + std::fabs(n.z - ns[0].z));
            }
            sharpApart += worst > 0.2f ? 1 : 0;
        }
    }
    std::printf("  ground normals: %d places with 3 or more faces; gentle %d (one normal at %d), sharp %d (kept apart at %d)\n", places, gentle, gentleSame, sharp, sharpApart);
    CHECK(gentle > 500 && gentleSame * 100 >= gentle * 90); // a gentle hill is one surface at 90% of its places or more
    CHECK(sharp > 20 && sharpApart * 100 >= sharp * 80);    // a cliff stays a cliff at 80% of its edges or more
}

void TestCollider()
{
    // version 12: a collider is solid (in the mesh the body walks on) and never drawn (not in the batch); a solid is both
    town::TownData t;
    t.materials.push_back(town::Material{});
    const Vec3 floor[4] = {{-5.0f, 0.0f, -5.0f}, {-5.0f, 0.0f, 5.0f}, {5.0f, 0.0f, 5.0f}, {5.0f, 0.0f, -5.0f}};
    t.vertices.assign(floor, floor + 4);
    town::Polygon p;
    p.kind = town::Kind::Collider;
    p.first = 0;
    p.count = 4;
    t.polygons.push_back(p);
    float y = -1.0f;
    CHECK(t.BuildMesh(town::TownData::kBase).HighestBelow(0.0f, 0.0f, 1.0f, -1.0f, y) && Near(y, 0.0f, 1e-5f));
    CHECK(t.Bake(town::TownData::kBase).objects == 0 && t.Bake(town::TownData::kBase).indices.empty());
    t.polygons[0].kind = town::Kind::Solid;
    CHECK(t.Bake(town::TownData::kBase).objects == 1 && !t.Bake(town::TownData::kBase).indices.empty());
    // the prop states (docs/DESIGN.md 12.1): a polygon of all four is the base, one of fewer is a prop of each of its
    // states, in no other batch
    CHECK(t.Bake(dl::scene::kStateEvening).objects == 0 && t.Bake(dl::scene::kStateStorm).objects == 0);
    t.polygons[0].states = dl::scene::kStorm;
    CHECK(t.Bake(town::TownData::kBase).objects == 0 && t.Bake(dl::scene::kStateStorm).objects == 1 &&
          t.Bake(dl::scene::kStateEvening).objects == 0);
    // and solid only in the storm night: in BuildMesh of its state, so in the night's collision and not the evening's
    // when Moments is built as the game builds it (app/TownSession.cpp)
    CHECK(t.BuildMesh(town::TownData::kBase).TriangleCount() == 0 &&
          t.BuildMesh(dl::scene::kStateStorm).TriangleCount() > 0 &&
          t.BuildMesh(dl::scene::kStateEvening).TriangleCount() == 0);
    {
        const town::TriMesh island = t.BuildMesh(town::TownData::kBase);
        const std::array<town::TriMesh, dl::scene::kStateCount> props = t.BuildProps();
        const town::Moments moments(&island, props);
        for (int state = 0; state < dl::scene::kStateCount; ++state)
        {
            Vec3 ball{0.0f, 0.2f, 0.0f};
            CHECK((moments.PushOut(ball, 0.35f, state) > 0.0f) == (state == dl::scene::kStateStorm));
        }
    }
    // version 35: a shell is drawn from one side alone, never solid, and two triangles in one plane share the corners of their edge; the same two as an
    // overlay have three corners of their own for each side
    {
        town::TownData hull = t;
        hull.vertices = {floor[0], floor[1], floor[2], floor[0], floor[2], floor[3]};
        town::Polygon tri;
        tri.states = dl::scene::kAllStates;
        tri.kind = town::Kind::Shell;
        tri.count = 3;
        hull.polygons = {tri, tri};
        hull.polygons[1].first = 3;
        const dl::BatchMesh drawn = hull.Bake(town::TownData::kBase);
        CHECK(drawn.vertices.size() == 4 && drawn.indices.size() == 6);
        CHECK(hull.BuildMesh(town::TownData::kBase).TriangleCount() == 0);
        town::TownData plain = t;
        plain.vertices = hull.vertices;
        plain.polygons = hull.polygons;
        for (town::Polygon& face : plain.polygons)
        {
            face.kind = town::Kind::Overlay;
        }
        CHECK(plain.Bake(town::TownData::kBase).vertices.size() == 12 && plain.Bake(town::TownData::kBase).indices.size() == 12);
    }
    // version 32: a footing carries a foot and nothing else; the ramp through its back does not count, a stone on it does
    {
        town::TownData stair = t;
        stair.polygons[0].states = dl::scene::kAllStates;
        stair.polygons[0].kind = town::Kind::Footing;
        CHECK(stair.BuildMesh(town::TownData::kBase).TriangleCount() == 0 && stair.Bake(town::TownData::kBase).objects == 0);
        const town::TriMesh treads = stair.BuildFooting();
        CHECK(treads.TriangleCount() == 2);
        for (const float over : {0.08f, 0.30f})
        {
            town::TriMesh ramp;
            ramp.Add({-1.0f, over, -1.0f}, {-1.0f, over, 1.0f}, {1.0f, over, 1.0f});
            ramp.Add({-1.0f, over, -1.0f}, {1.0f, over, 1.0f}, {1.0f, over, -1.0f});
            ramp.Build();
            town::Moments moments(&ramp);
            float at = -1.0f;
            CHECK(!moments.TreadAt(0.0f, 0.0f, 1.0f, -1.0f, at));
            moments.SetFooting(&treads);
            CHECK(moments.FootFloorAt(0.0f, 0.0f, 1.0f, -1.0f, dl::scene::kStateEvening, at));
            CHECK(Near(at, over < 0.12f ? 0.0f : over, 1e-5f));
        }
    }
    // a stone laid 1.4 cm over the level floor carries the foot and is no tread; one 8 cm over it is none of its floor
    {
        town::TownData paved = t;
        paved.polygons[0].states = dl::scene::kAllStates;
        paved.polygons[0].kind = town::Kind::Footing;
        paved.materials[paved.polygons[0].material].name = "paving trodden";
        CHECK(paved.BuildFooting().TriangleCount() == 0);
        const town::TriMesh laid = paved.BuildFooting(true);
        CHECK(laid.TriangleCount() == 2);
        for (const float under : {0.014f, 0.08f})
        {
            town::TriMesh ground;
            ground.Add({-1.0f, -under, -1.0f}, {-1.0f, -under, 1.0f}, {1.0f, -under, 1.0f});
            ground.Add({-1.0f, -under, -1.0f}, {1.0f, -under, 1.0f}, {1.0f, -under, -1.0f});
            ground.Build();
            town::Moments moments(&ground);
            moments.SetFooting(nullptr, &laid);
            float at = -1.0f;
            CHECK(!moments.TreadAt(0.0f, 0.0f, 1.0f, -1.0f, at));
            CHECK(moments.FootFloorAt(0.0f, 0.0f, 1.0f, -1.0f, dl::scene::kStateEvening, at));
            CHECK(Near(at, under < 0.05f ? 0.0f : -under, 1e-5f));
        }
    }
    t.polygons[0].states = dl::scene::kIntact;
    {
        const std::array<town::TriMesh, dl::scene::kStateCount> props = t.BuildProps();
        const town::Moments moments(nullptr, props); // solid in the three states before the storm
        for (int state = 0; state < dl::scene::kStateCount; ++state)
        {
            Vec3 ball{0.0f, 0.2f, 0.0f};
            CHECK((moments.PushOut(ball, 0.35f, state) > 0.0f) == dl::scene::IsIntact(state));
        }
    }
    CHECK(t.Bake(dl::scene::kStateNoon).objects == 1 && t.Bake(dl::scene::kStateEvening).objects == 1 &&
          t.Bake(dl::scene::kStateFestival).objects == 1 && t.Bake(dl::scene::kStateStorm).objects == 0);
}

void TestNights()
{
    // the two nights (docs/DESIGN.md 8.8): what the aerial decides on is a part of the base batch with its mask, in no batch
    // of a state, and solid in its night only
    namespace scene = dl::scene;
    const unsigned mended = scene::StateBit(scene::kNightMended);
    const unsigned broken = scene::StateBit(scene::kNightBroken);
    CHECK(scene::IsPolygonMask(scene::kIntact | mended) && scene::IsPolygonMask(broken) && scene::IsPolygonMask(scene::kAllStates));
    CHECK(!scene::IsPolygonMask(0u) && !scene::IsPolygonMask(scene::kStorm | mended) && !scene::IsPolygonMask(mended | broken) && !scene::IsPolygonMask(64u));
    // the sail of the stage: a mask with a look is shown in its states while the sail stands so; the noon has it down, the evening never up
    const unsigned up = scene::kFestival | 2u << scene::kSailShift;
    const unsigned half = scene::kEvening | scene::kFestival | 1u << scene::kSailShift;
    const unsigned down = scene::kIntact | 3u << scene::kSailShift;
    CHECK(scene::IsPolygonMask(up) && scene::IsPolygonMask(half) && scene::IsPolygonMask(down) && !scene::IsPolygonMask(up | scene::kStorm));
    for (int state = 0; state < scene::kStateCount; ++state)
    {
        for (const scene::Sail sail : {scene::Sail::Half, scene::Sail::Up, scene::Sail::Down})
        {
            const unsigned bits = scene::StateBits(state, false, sail);
            const int shown = (scene::IsShown(up, bits) ? 1 : 0) + (scene::IsShown(half, bits) ? 1 : 0) + (scene::IsShown(down, bits) ? 1 : 0);
            CHECK(shown == (scene::IsIntact(state) ? 1 : 0)); // one look in each picture before the storm, none after it
            CHECK(scene::IsShown(scene::kIntact, bits) == scene::IsIntact(state) && scene::IsShown(~0u, bits));
        }
    }
    town::TownData t;
    t.materials.push_back(town::Material{});
    const Vec3 floor[4] = {{-5.0f, 0.0f, -5.0f}, {-5.0f, 0.0f, 5.0f}, {5.0f, 0.0f, 5.0f}, {5.0f, 0.0f, -5.0f}};
    for (const unsigned states : {scene::kIntact | mended, broken, scene::kAllStates})
    {
        town::Polygon p;
        p.kind = town::Kind::Solid;
        p.states = static_cast<std::uint8_t>(states);
        p.first = static_cast<std::uint32_t>(t.vertices.size());
        p.count = 4;
        t.vertices.insert(t.vertices.end(), floor, floor + 4);
        t.polygons.push_back(p);
    }
    const dl::BatchMesh base = t.Bake(town::TownData::kBase);
    CHECK(base.objects == 3 && base.parts.size() == 2);
    for (const dl::BatchPart& part : base.parts)
    {
        for (int state = 0; state < scene::kStateCount; ++state)
        {
            for (const bool night : {false, true})
            {
                const bool boats = part.states != broken;
                const bool seen = state == scene::kStateStorm ? boats == night : boats;
                CHECK(((part.states & scene::StateBits(state, night)) != 0u) == seen);
            }
        }
    }
    for (int state = 0; state < scene::kStateCount; ++state)
    {
        CHECK(t.Bake(state).indices.empty());
        CHECK((t.BuildMesh(state).TriangleCount() > 0) == scene::IsIntact(state));
    }
    CHECK(t.BuildMesh(scene::kNightMended).TriangleCount() == 2 && t.BuildMesh(scene::kNightBroken).TriangleCount() == 2);
    // version 37: an art mesh of one night lies in the part of its mask, behind the polygons of it, and in no batch of a state
    town::ArtMesh leaf;
    leaf.states = static_cast<std::uint8_t>(mended);
    leaf.vertices.assign(3, town::ArtVertex{{0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {0.0f, 0.0f}});
    leaf.vertices[1].position.y = leaf.vertices[2].position.x = 1.0f;
    leaf.indices = {0, 1, 2};
    t.art.push_back(leaf);
    leaf.states = static_cast<std::uint8_t>(broken);
    t.art.push_back(leaf);
    const dl::BatchMesh both = t.Bake(town::TownData::kBase);
    CHECK(both.parts.size() == 3 && both.indices.size() == base.indices.size() + 6 && t.Bake(scene::kStateStorm).indices.empty());
}

/// True when the front of every triangle of the baked mesh faces the way of its normals: (b - a) x (c - a) along them (the clockwise front of
/// the game, as every polygon).
bool FrontsFaceTheNormals(const dl::BatchMesh& mesh)
{
    for (std::size_t i = 0; i + 2 < mesh.indices.size(); i += 3)
    {
        const dl::BatchVertex& a = mesh.vertices[mesh.indices[i]];
        const dl::BatchVertex& b = mesh.vertices[mesh.indices[i + 1]];
        const dl::BatchVertex& c = mesh.vertices[mesh.indices[i + 2]];
        const Vec3 e1{b.position[0] - a.position[0], b.position[1] - a.position[1], b.position[2] - a.position[2]};
        const Vec3 e2{c.position[0] - a.position[0], c.position[1] - a.position[1], c.position[2] - a.position[2]};
        const Vec3 n = dl::tri::Cross(e1, e2);
        if (!(dl::tri::Dot(n, {a.normal[0], a.normal[1], a.normal[2]}) > 0.0f))
        {
            return false;
        }
    }
    return !mesh.indices.empty();
}

void TestArt()
{
    // version 13: an art mesh is drawn (with its own normals and its place in the occlusion map), never solid; a sheet is
    // drawn from both sides; a polygon carries no place in the map (uv -1). Its vertices carry the colour and the glow of
    // its material in the evening and in the storm night
    town::TownData t;
    town::Material lamp;
    lamp.a[0] = 1.0f;
    lamp.b[2] = 1.0f;
    lamp.shinesB = true; // lit in the storm night only
    t.materials.push_back(lamp);
    town::ArtMesh m;
    m.flags = town::ArtMesh::kMapped;
    const town::ArtVertex quad[4] = {{{0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {0.0f, 1.0f}},
                                     {{0.0f, 1.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {0.0f, 0.0f}},
                                     {{1.0f, 1.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {1.0f, 0.0f}},
                                     {{1.0f, 0.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {1.0f, 1.0f}}};
    m.vertices.assign(quad, quad + 4);
    m.indices = {0, 1, 2, 0, 2, 3};
    t.art.push_back(m);
    const dl::BatchMesh a = t.Bake(town::TownData::kBase);
    CHECK(a.objects == 1 && a.vertices.size() == 4 && a.indices.size() == 6);
    CHECK(a.vertices[0].color[0] == 1.0f && a.vertices[0].color[2] == 0.0f && a.vertices[0].params[3] == 0.0f);
    CHECK(a.vertices[0].colorB[0] == 0.0f && a.vertices[0].colorB[2] == 1.0f && a.vertices[0].colorB[3] > 0.5f);
    CHECK(Near(a.vertices[2].uv[0], 1.0f, 1e-6f) && Near(a.vertices[2].normal[2], -1.0f, 1e-6f));
    CHECK(FrontsFaceTheNormals(a));
    CHECK(t.BuildMesh(town::TownData::kBase).TriangleCount() == 0);                                  // never solid
    CHECK(t.NeedsArtMap());
    t.art[0].flags = town::ArtMesh::kBothSides;                                  // a sheet without the map
    const dl::BatchMesh both = t.Bake(town::TownData::kBase);
    CHECK(both.vertices.size() == 8 && both.indices.size() == 12 && !t.NeedsArtMap());
    CHECK(Near(both.vertices[4].normal[2], 1.0f, 1e-6f) && both.vertices[0].uv[0] < 0.0f);
    CHECK(FrontsFaceTheNormals(both));
    CHECK(both.indices[7] == 4u + 2u && both.indices[8] == 4u + 1u);            // the back side wound the other way
    // the real town: every art mesh in range (Parse checked it), and some of it takes the map
    const town::TownData& real = Town();
    std::size_t tris = 0;
    for (const town::ArtMesh& r : real.art)
    {
        tris += r.indices.size() / 3;
    }
    std::printf("  art: %zu meshes, %zu triangles\n", real.art.size(), tris);
    CHECK(!real.art.empty() && real.NeedsArtMap());
}

// The view-projection of the game's camera at `eye`, turned yaw and pitch (scene/Camera.cpp Forward), with the lens of
// render/Projection.h (70 degrees vertical, the lens of a camera pulled in by a wall, 16:9, near 0.1, far 300), row-major for row vectors as DirectXMath stores
// it. Written out here so that the test needs no DirectXMath.
void CameraMatrix(const Vec3& eye, float yaw, float pitch, float out[16])
{
    const float f[3] = {std::sin(yaw) * std::cos(pitch), std::sin(pitch), std::cos(yaw) * std::cos(pitch)};
    float r[3] = {f[2], 0.0f, -f[0]}; // up x forward, then made unit
    const float rl = std::sqrt(r[0] * r[0] + r[2] * r[2]);
    r[0] /= rl;
    r[2] /= rl;
    const float u[3] = {f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0]};
    const float e[3] = {eye.x, eye.y, eye.z};
    const auto dot = [](const float* a, const float* b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; };
    const float view[16] = {r[0], u[0], f[0], 0.0f, r[1], u[1], f[1], 0.0f, r[2], u[2], f[2], 0.0f,
                            -dot(r, e), -dot(u, e), -dot(f, e), 1.0f};
    const float n = 0.1f;
    const float far = 300.0f;
    const float ys = 1.0f / std::tan(70.0f * 3.14159265f / 360.0f);
    const float proj[16] = {ys / (16.0f / 9.0f), 0, 0, 0, 0, ys, 0, 0, 0, 0, far / (far - n), 1, 0, 0, -n * far / (far - n), 0};
    for (int i = 0; i < 4; ++i)
    {
        for (int j = 0; j < 4; ++j)
        {
            out[i * 4 + j] = 0.0f;
            for (int k = 0; k < 4; ++k)
            {
                out[i * 4 + j] += view[i * 4 + k] * proj[k * 4 + j];
            }
        }
    }
}

void TestCulling()
{
    const town::TownData& data = Town();
    struct View
    {
        Vec3 eye;
        float yaw, pitch;
    };
    const View views[3] = {{{data.spawn.x, data.spawn.y + 1.6f, data.spawn.z}, data.spawnYaw, data.spawnPitch},
                           {{1.4f, 37.3f + 1.6f, 14.0f}, 3.18f, -0.35f},
                           {{-33.0f, 24.8f + 1.6f, 4.0f}, 1.79f, -0.15f}};
    {
        dl::BatchMesh batch = data.Bake(town::TownData::kBase);
        const std::size_t indices = batch.indices.size();
        dl::SortIntoCells(batch, 16.0f);
        CHECK(batch.indices.size() == indices && batch.cells.size() > 20);
        std::size_t culledCells = 0;
        int seen = 0;
        for (const View& v : views)
        {
            float m[16];
            CameraMatrix(v.eye, v.yaw, v.pitch, m);
            const dl::Frustum frustum = dl::FrustumOf(m, false);
            for (const dl::BatchCell& cell : batch.cells)
            {
                if (!dl::BoxOutside(frustum, cell.lo, cell.hi))
                {
                    continue;
                }
                ++culledCells;
                for (std::uint32_t t = cell.firstIndex; t < cell.firstIndex + cell.indexCount; t += 3)
                {
                    bool outside = false; // all three corners behind one plane
                    for (int p = 0; p < frustum.count && !outside; ++p)
                    {
                        const float* pl = frustum.planes[p];
                        bool all = true;
                        for (int k = 0; k < 3 && all; ++k)
                        {
                            const float* q = batch.vertices[batch.indices[t + static_cast<std::uint32_t>(k)]].position;
                            all = pl[0] * q[0] + pl[1] * q[1] + pl[2] * q[2] + pl[3] < 0.0f;
                        }
                        outside = all;
                    }
                    seen += outside ? 0 : 1;
                }
            }
        }
        CHECK(seen == 0);
        CHECK(culledCells > 0);
        std::printf("  the batch: %zu cells, %zu culled over the three views\n", batch.cells.size(), culledCells);
    }
}

void TestShore()
{
    const town::TownData& t = Town();
    const dl::ShoreMap& s = t.shore;
    const float east = s.x0 + s.texel * static_cast<float>(s.nx);
    const float north = s.z0 + s.texel * static_cast<float>(s.nz);
    CHECK(s.Valid() && s.x0 < -80.0f && s.z0 < -65.0f && east > 75.0f && north > 65.0f);
    // the middle of the quay's face is at z -26 for x 11: 3 m behind it is land, 5 m in front of it is 5 m out
    CHECK(s.MetresAt(11.0f, -23.0f) == 0.0f);
    std::printf("  shore: %d x %d texels of %.2f m; 5 m off the quay %.2f m\n", s.nx, s.nz, static_cast<double>(s.texel),
                static_cast<double>(s.MetresAt(11.0f, -31.0f)));
    CHECK(std::fabs(s.MetresAt(11.0f, -31.0f) - 5.0f) < 0.5f && s.MetresAt(-500.0f, 0.0f) == 255.0f * s.step);
    // the mole is coast too (the sea breaks on its stone), and past it the distance grows out to the open sea
    CHECK(s.MetresAt(11.0f, -45.0f) == 0.0f && std::fabs(s.MetresAt(11.0f, -41.0f) - 2.0f) < 0.7f);
    bool rising = true;
    float last = 0.0f;
    for (float z = -47.5f; z > -69.0f; z -= 0.5f)
    {
        const float d = s.MetresAt(11.0f, z);
        rising = rising && d >= last;
        last = d;
    }
    CHECK(rising && last > 20.0f);
    // the island without its mole (IslandDistances): the quay as the map has it, the mole's place water, 19 m from the quay
    dl::ShoreMap island = s;
    island.distances = dl::IslandDistances(s);
    std::printf("  shore: the mole's middle is %.1f m from the island\n", static_cast<double>(island.MetresAt(11.0f, -45.0f)));
    CHECK(island.MetresAt(11.0f, -23.0f) == 0.0f && island.MetresAt(11.0f, -31.0f) == s.MetresAt(11.0f, -31.0f));
    CHECK(std::fabs(island.MetresAt(11.0f, -45.0f) - 19.0f) < 1.0f);
    bool nearer = false; // taking land away brings no place nearer to it, and no land of the island turns to water
    for (std::size_t i = 0; i < s.distances.size(); ++i)
    {
        nearer = nearer || island.distances[i] < s.distances[i];
    }
    CHECK(!nearer && island.MetresAt(0.0f, 0.0f) == 0.0f);
    // CellsToMarked on a grid of 5 by 4 with one mark at (1, 2): straight and across
    std::vector<bool> marked(20, false);
    marked[2 * 5 + 1] = true;
    const std::vector<float> cells = dl::CellsToMarked(marked, 5, 4);
    CHECK(cells[2 * 5 + 1] == 0.0f && cells[2 * 5 + 4] == 3.0f && cells[0] == std::sqrt(5.0f));
    // the glowing sea's energy lies over this map (render/SeaEnergy.h): its edge is open sea, far past the farthest line where a wave
    // breaks (shaders/seaglow.hlsli: twice SEA_BREAK_AT and SEA_BREAK_EDGE, 5.4 m), so no light is cut off at the edge
    float edgeNearest = 255.0f * s.step;
    for (int i = 0; i < s.nx; ++i)
    {
        edgeNearest = std::min({edgeNearest, s.MetresAt(s.x0 + (static_cast<float>(i) + 0.5f) * s.texel, s.z0 + 0.5f * s.texel),
                                s.MetresAt(s.x0 + (static_cast<float>(i) + 0.5f) * s.texel, north - 0.5f * s.texel)});
    }
    for (int j = 0; j < s.nz; ++j)
    {
        edgeNearest = std::min({edgeNearest, s.MetresAt(s.x0 + 0.5f * s.texel, s.z0 + (static_cast<float>(j) + 0.5f) * s.texel),
                                s.MetresAt(east - 0.5f * s.texel, s.z0 + (static_cast<float>(j) + 0.5f) * s.texel)});
    }
    std::printf("  shore: the map's edge at least %.1f m from the coast\n", static_cast<double>(edgeNearest));
    CHECK(edgeNearest > 6.0f);
}

void TestMirrored()
{
    const town::TownData& t = Town();
    const dl::ShoreMap& s = t.shore;
    float top = 0.0f;
    float off = 0.0f; // the farthest from the ground of the map
    for (int state = town::TownData::kBase; state < dl::scene::kStateCount; ++state)
    {
        for (const dl::BatchVertex& v : t.Bake(state).vertices)
        {
            const float x = v.position[0];
            const float z = v.position[2];
            top = std::max(top, v.position[1]);
            off = std::max({off, s.x0 - x, x - (s.x0 + s.texel * static_cast<float>(s.nx)), s.z0 - z,
                            z - (s.z0 + s.texel * static_cast<float>(s.nz))});
        }
    }
    std::printf("  mirrored: the town is %.1f m high and reaches %.1f m past the map of the shore\n", static_cast<double>(top),
                static_cast<double>(off));
    CHECK(top > 40.0f && top < REFLECT_TOP && off < REFLECT_ROUND);
}

// The boats that ride the surge (version 32, docs/DESIGN.md 5.1): the vertices of a boat and no others carry its
// middle, a cell of the batch holds them lifted, and every hull floats free of the quay at rest: the surge lifts and
// leans it and moves it nowhere, so none comes onto the stone.
void TestAfloat()
{
    const town::TownData& t = Town();
    // the harbour's boats and those called back in the storm night, their ropes, the wreck and its sail, what is adrift in that night, the stage and the boats of its public
    CHECK(t.afloat.size() == 12 + 4 + 4 + 8 + 2 + 9 + 1 + 2);
    int ropes = 0;
    int still = 0;
    const town::Afloat* stage = nullptr;
    std::size_t sides = 0; // the corners of the triangles of the boats: a shell's from one side, any other's from both
    std::size_t shells = 0;
    float nearest = 1.0e9f;
    float farthest = 0.0f;
    for (const town::Afloat& a : t.afloat)
    {
        ropes += a.Rope() ? 1 : 0;
        still += a.share == 0.0f ? 1 : 0;
        stage = stage == nullptr && a.share == 0.0f ? &a : stage;
        CHECK(a.count >= 6);
        CHECK(!a.Rope() || (a.ShareAt(a.from[0], a.from[1]) == 0.0f && a.ShareAt(a.to[0], a.to[1]) == a.share && a.share > 0.0f)); // held by the stone, going with the boat
        CHECK(a.Rope() || a.ShareAt(a.x + 3.0f, a.z) == a.share);
        for (std::uint32_t i = a.first; i < a.first + a.count; ++i)
        {
            const town::Polygon& p = t.polygons[i];
            CHECK(p.states != dl::scene::kAllStates);
            const bool shell = p.kind == town::Kind::Shell;
            CHECK(shell || p.kind == town::Kind::Overlay || p.kind == town::Kind::Collider); // (the wreck stops a foot, which its stir does not reach)
            sides += (shell ? 3u : 6u) * (p.count - 2u);
            shells += shell ? 1u : 0u;
            for (int k = 0; k < p.count; ++k)
            {
                const Vec3& v = t.vertices[p.first + static_cast<std::uint32_t>(k)];
                farthest = std::max(farthest, std::hypot(v.x - a.x, v.z - a.z));
                nearest = a.Rope() || a.share < 0.5f ? nearest : std::min(nearest, t.shore.MetresAt(v.x, v.z)); // a rope comes ashore, and a wreck lies against the mole
            }
        }
    }
    std::printf("  afloat: %zu boats, points up to %.2f m from the middle, %.2f m of water to the coast at least\n",
                t.afloat.size(), static_cast<double>(farthest),
                static_cast<double>(nearest));
    CHECK(farthest < 7.5f && nearest > 0.1f); // the stage reaches farthest and lies nearest the stone
    CHECK(shells > 16u * 3000u);
    CHECK(ropes == 12 && still == 3 && stage != nullptr);
    std::size_t riding = 0;
    for (const int state : {town::TownData::kBase, dl::scene::kStateFestival})
    {
        dl::BatchMesh batch = t.Bake(state);
        dl::SortIntoCells(batch, 16.0f);
        for (const std::uint32_t i : batch.indices)
        {
            riding += dl::Rides(batch.vertices[i]) ? 1u : 0u;
        }
        for (const dl::BatchCell& cell : batch.cells)
        {
            for (std::uint32_t i = cell.firstIndex; i < cell.firstIndex + cell.indexCount; ++i)
            {
                const dl::BatchVertex& v = batch.vertices[batch.indices[i]];
                CHECK(!dl::Rides(v) || v.position[1] + dl::kRideHigh <= cell.hi[1]);
            }
        }
    }
    CHECK(riding > 0 && riding <= sides && riding > sides * 9 / 10); // (a triangle of no area is not drawn)
    // who is on a boat rides with it: the singer and the drum on the stage and the three in the boats of the public, nobody on the quay
    dl::beats::BeatPlaces places;
    std::string error;
    CHECK(places.Load("data/opening.tsv", error));
    int aboard = 0;
    for (const dl::beats::Figure& f : places.Figures())
    {
        const town::Afloat* boat = t.BoatAt(f.feet.x, f.feet.z);
        CHECK((boat != nullptr) == (f.with == "afloat" || f.with == "stage" || f.with == "player"));
        CHECK(boat == nullptr || (boat == stage) == (f.with == "stage" || f.with == "player"));
        aboard += boat != nullptr ? 1 : 0;
    }
    CHECK(aboard == 5);
}

// ---- how far along its wall a vertex lies (scene/WallRuns.h; DESIGN 7.13)
void TestWallRuns()
{
    // a wall in a half circle of 30 faces, its face leaning back, then a corner of 90 degrees and 4 m straight on
    town::TownData t;
    town::Material stone;
    stone.name = "masonry";
    t.materials.push_back(stone);
    const auto face = [&t](float ax, float az, float bx, float bz, float leanAx, float leanAz, float leanBx, float leanBz)
    {
        town::Polygon p{};
        p.kind = town::Kind::Solid;
        p.first = static_cast<std::uint32_t>(t.vertices.size());
        p.count = 4;
        p.states = 0xff;
        for (const Vec3& v : {Vec3{ax, 0.0f, az}, Vec3{bx, 0.0f, bz}, Vec3{bx + leanBx, 2.0f, bz + leanBz}, Vec3{ax + leanAx, 2.0f, az + leanAz}})
        {
            t.vertices.push_back(v);
        }
        t.polygons.push_back(p);
    };
    const int faces = 30;
    for (int i = 0; i < faces; ++i)
    {
        const float a = 3.14159265f * static_cast<float>(i) / faces;
        const float b = 3.14159265f * static_cast<float>(i + 1) / faces;
        face(10.0f * std::cos(a), 10.0f * std::sin(a), 10.0f * std::cos(b), 10.0f * std::sin(b), -0.1f * std::cos(a), -0.1f * std::sin(a), -0.1f * std::cos(b), -0.1f * std::sin(b));
    }
    face(-10.0f, 0.0f, -6.0f, 0.0f, 0.0f, 0.0f, 0.0f, 0.0f);
    const dl::BatchMesh baked = t.Bake(town::TownData::kBase);
    CHECK(baked.vertices.size() == 8u * (faces + 1));
    const auto run = [&baked](int f, int side, int corner) { return baked.vertices[static_cast<std::size_t>(8 * f + 4 * side + corner)].params[1]; };
    bool runsOn = true;
    for (int f = 0; f + 1 < faces; ++f)
    {
        for (int side = 0; side < 2; ++side)
        {
            runsOn = runsOn && Near(run(f, side, 1), run(f + 1, side, 0), 1e-3f) && Near(run(f, side, 2), run(f + 1, side, 3), 0.02f);
        }
    }
    CHECK(runsOn);
    const float chord = 2.0f * 10.0f * std::sin(0.5f * 3.14159265f / faces);
    CHECK(Near(std::fabs(run(faces - 1, 0, 1) - run(0, 0, 0)), chord * faces, 0.02f));
    CHECK(Near(std::fabs(run(faces, 0, 1) - run(faces, 0, 0)), 4.0f, 1e-3f));
    CHECK(!Near(run(faces - 1, 0, 1), run(faces, 0, 0), 0.05f)); // begun anew at the corner

    // a quarter circle that leans out, 1 m in 5 rows: its top is longer than its foot, and still two faces have one place for a corner they share
    t.vertices.clear();
    t.polygons.clear();
    const int sides = 24;
    const int rows = 5;
    const auto corner = [](int side, int row)
    {
        const float a = 0.5f * 3.14159265f * static_cast<float>(side) / sides;
        const float r = 5.0f + 0.2f * static_cast<float>(row);
        return Vec3{r * std::cos(a), static_cast<float>(row), r * std::sin(a)};
    };
    for (int row = 0; row < rows; ++row)
    {
        for (int side = 0; side < sides; ++side)
        {
            town::Polygon p{};
            p.kind = town::Kind::Solid;
            p.first = static_cast<std::uint32_t>(t.vertices.size());
            p.count = 4;
            p.states = 0xff;
            for (const Vec3& v : {corner(side, row), corner(side + 1, row), corner(side + 1, row + 1), corner(side, row + 1)})
            {
                t.vertices.push_back(v);
            }
            t.polygons.push_back(p);
        }
    }
    const dl::BatchMesh leaning = t.Bake(town::TownData::kBase);
    float apart = 0.0f;
    for (std::size_t i = 0; i < leaning.vertices.size(); ++i)
    {
        for (std::size_t k = 0; k < i; ++k)
        {
            const dl::BatchVertex& a = leaning.vertices[i];
            const dl::BatchVertex& b = leaning.vertices[k];
            const bool oneSide = a.normal[0] * b.normal[0] + a.normal[1] * b.normal[1] + a.normal[2] * b.normal[2] > 0.5f;
            if (oneSide && std::hypot(a.position[0] - b.position[0], a.position[1] - b.position[1], a.position[2] - b.position[2]) < 1e-3f)
            {
                apart = std::max(apart, std::fabs(a.params[1] - b.params[1]));
            }
        }
    }
    std::printf("the corners of a leaning bend: %.4f m apart at most\n", static_cast<double>(apart));
    CHECK(apart < 0.005f);
}

int main()
{
    TestFile();
    TestData();
    TestTriMesh();
    TestCollider();
    TestNights();
    TestArt();
    TestPainted();
    TestPaint();
    TestDrawn();
    TestStart();
    TestStreets();
    TestWater();
    TestStepUp();
    TestSmoothGround();
    TestCulling();
    TestShore();
    TestMirrored();
    TestAfloat();
    TestWallRuns();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
