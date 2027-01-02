// TownTypes.h - the plain data of the town file (scene/Town.h): the constants of the file and the types that
// TownData holds: materials, places, streets, the things and their boxes, shots,
// lamps, the plan, polygons, art meshes and plants. No functions but the plan's own cell lookups.
#pragma once

#include "render/Grass.h"
#include "render/Plants.h"
#include "scene/SceneData.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

namespace dl::town
{
inline constexpr char kPath[] = "data/town.dlt";
inline constexpr std::uint32_t kVersion = 43;
/// The occlusion map of the art meshes (tools/map/dlt.py ART_MAP), written beside the town file by the map tool.
inline constexpr char kArtMap[] = "data/town_ao.dds";
/// The maps of the sculpted rock (art/rock/bake.py bakes them): its normals in the frame of the texture; its paint and the sky it sees. An art mesh of the
/// role sculpted has its texture coordinates in them, not in kArtMap.
inline constexpr char kRockNormal[] = "data/rock/normal.dds";
inline constexpr char kRockPaint[] = "data/rock/paint.dds";
/// The leaves on the cards of the plants (art/plants/leaves.py draws it; docs/DESIGN.md 6.13).
inline constexpr char kLeafPicture[] = "data/plants/leaves.png";
inline constexpr std::uint8_t kMaxParts = 32; ///< the parts of the look of one box (tools/map/dlt.py MAX_PARTS)

enum class Kind : std::uint8_t
{
    Solid = 0,
    Terrain = 1,
    Overlay = 2,
    Water = 3,
    Collider = 4, ///< solid, never drawn (version 12)
    Footing = 5,  ///< a tread of a stair, where a foot stands: neither drawn nor solid (version 33)
    Shell = 6,    ///< a triangle of a closed thing that is seen from its outer side alone and lit round: a boat; drawn, not solid (version 35)
};

struct Material
{
    std::string name;
    float a[3] = {};
    float b[3] = {};
    bool shinesA = false;
    bool shinesB = false;
};

/// A boat that rides the surge of the opening (version 32; shaders/surge.hlsli SurgeRide): the middle of its waterline
/// and the polygons it is made of, `count` from `first` on; since version 39 also how much of the everyday swell moves it, and the ropes of a
/// boat, each a run of its own.
struct Afloat
{
    float x = 0.0f;
    float z = 0.0f;
    std::uint32_t first = 0;
    std::uint32_t count = 0;
    float share = 0.0f;  ///< 0: still (the stage), 1: all of the swell (shaders/surge.hlsli SwellRide)
    float from[2] = {}; ///< UNITS: metres: a rope's end on the stone (x, z), which stands still ...
    float to[2] = {};   ///< ... and its end on the boat; both the same: a boat

    bool Rope() const { return from[0] != to[0] || from[1] != to[1]; }

    /// The share of the swell at (px, pz): the boat's own, on a rope growing from none on the stone.
    float ShareAt(float px, float pz) const
    {
        const float dx = to[0] - from[0];
        const float dz = to[1] - from[1];
        const float along = Rope() ? ((px - from[0]) * dx + (pz - from[1]) * dz) / (dx * dx + dz * dz) : 1.0f;
        return share * (along < 0.0f ? 0.0f : along > 1.0f ? 1.0f : along);
    }
};

/// A triangle that hangs in the wind (version 36; shaders/hanging.hlsli HangMove): how, the way it faces, and how far its corners are from what holds it.
struct Hanging
{
    std::uint32_t polygon = 0;
    std::uint8_t kind = 0; ///< 1 a cloth, 2 one with something behind it, 3 on a cord, 4 a board, 5 a pennant; 5 more on the boats of the stage
    float way = 0.0f;      ///< radians from +z toward +x, and whole turns: a number of its own
    float free[3] = {};    ///< UNITS: metres
};

/// A room a body walks in (version 38), inside its walls: square to the axes, or the circle in that square. UNITS: metres.
struct Room
{
    std::string name;
    std::uint8_t round = 0; ///< 1: the circle
    float x0 = 0.0f;
    float z0 = 0.0f;
    float x1 = 0.0f;
    float z1 = 0.0f;
    float floor = 0.0f;
    float high = 0.0f; ///< its highest ceiling over the floor

    /// Whether `at` is in it, or in a door of it: `margin` metres into the walls all round.
    bool Holds(const Vec3& at, float margin) const
    {
        if (at.y < floor || at.y > floor + high)
        {
            return false;
        }
        if (round != 0)
        {
            return std::hypot(at.x - 0.5f * (x0 + x1), at.z - 0.5f * (z0 + z1)) < 0.5f * (x1 - x0) + margin;
        }
        return at.x > x0 - margin && at.x < x1 + margin && at.z > z0 - margin && at.z < z1 + margin;
    }

    /// The shortest of its three sides.
    float Narrowest() const
    {
        return std::min({x1 - x0, z1 - z0, high});
    }
};

struct Place
{
    std::string name;
    Vec3 at{};
};

struct Street
{
    std::string name;
    std::uint8_t kind = 0; ///< bits 0-1 the shape (0 street, 1 stair, 2 lane); bits 2-5 the prop states it is open in (scene/SceneData.h)
    float width = 0.0f;
    std::vector<Vec3> line; ///< its middle line, on its surface
};

/// One part of the look of a box (tools/map/island/parts/looks.py): a cube, a sphere, a cylinder or a mesh of data/close.dlc in the frame of the box.
struct ThingPart
{
    std::uint8_t shape = 0; ///< 0 cube, 1 sphere, 2 cylinder (scene::ShapeKind), from kFirstPiece on a mesh (scene/ThingLooks.h)
    Vec3 at{};              ///< UNITS: metres, from the centre of the box, along its own x, up and its own z
    Vec3 size{};            ///< UNITS: metres (a sphere: across; a cylinder: across, height, across); a mesh is in metres already: 1, 1, 1
    float yaw = 0.0f;       ///< radians round Y, on top of the yaw of the box
    float tilt = 0.0f;      ///< radians round its own X, before the turn
    float colour[3] = {};   ///< sRGB
    float glow = 0.0f;
};

/// One box of a thing that changes (scene/Things.h): solid and drawn in the prop states of `states` while the thing is
/// in `state`.
struct ThingBox
{
    std::uint8_t state = 0;  ///< 0 shut, 1 open
    std::uint8_t states = 0; ///< the prop states it is in (scene/SceneData.h kEvening ..)
    std::uint16_t material = 0;
    Vec3 centre{};
    Vec3 half{};      ///< UNITS: metres: half its size along its own axes
    float yaw = 0.0f; ///< radians round Y (x' = x cos - z sin, z' = x sin + z cos)
    /// What is drawn in place of the box (none: the box itself). Only drawn: what is solid and reached is the box.
    std::vector<ThingPart> parts;
};

/// What E does to a thing (what its prompt says).
enum class Verb : std::uint8_t
{
    Open = 0, ///< a gate, a door: it opens
    Push = 1, ///< a crate: it moves
    Take = 2, ///< picks up the held thing (ThingDef::item); needs empty hands
    Give = 3, ///< hands the held thing over (needs ThingDef::item): the thing opens
    Read = 4, ///< a mark: its text is read, in the prop states its boxes are in; nothing changes
};

inline constexpr int kVerbCount = 5;

/// A thing that changes: E at its handle before the storm opens it, in those states and (by the causal rule) in the storm night.
struct ThingDef
{
    std::string name;
    Verb verb = Verb::Open;
    std::string item; ///< what a Take gives to the hands and a Give asks for; no other verb reads it
    std::string after; ///< the thing that has to be open before this one is there at all ("" for none)
    /// The line shown when it is used or read, in English (core/Text.h says it). A Give has two, `given|refused`.
    std::string text;
    std::string label; ///< what the prompt calls it, in English (said by core/Text.h): "crate", "chalk drawing"
    Vec3 handle{};
    std::vector<ThingBox> boxes;
};

/// A framed shot (version 17): where the camera stands and the point it looks at. The map tool writes none: the shots of
/// the scenes are rows of data/opening.tsv and data/ending.tsv (scene/BeatPlaces.h).
struct Shot
{
    std::string name;
    Vec3 eye{};
    Vec3 at{};
};

/// A light of the town that shines where the town has a lantern: where it is, how far it reaches, its colour (sRGB)
/// and strength, how much it flickers, and the prop states it shines in.
struct Lamp
{
    Vec3 at{};
    float range = 10.0f;                 ///< UNITS: metres
    float color[3] = {1.0f, 0.7f, 0.4f}; ///< sRGB
    float intensity = 1.0f;              ///< the strength: 1 lights a wall with the light of the sun
    float flicker = 0.0f;                ///< 0 .. 0.4
    std::uint8_t states = scene::kAllStates; ///< the prop states it shines in
    std::uint8_t room = 0;               ///< 1: it hangs inside the walls of a house (version 34)
};

/// A window of a room that the sun of noon falls in at (version 42; shaders/lighting.hlsli WindowSun). The room lies on the side (-along.z, along.x).
struct SunWindow
{
    Vec3 at{};          ///< its middle, in the face of the wall toward the room
    float high = 0.0f;  ///< UNITS: metres: half its height
    Vec3 along{};       ///< level, from the middle to its side
    float depth = 0.0f; ///< UNITS: metres into the room over which the sun there is this window's alone
};
inline constexpr int kMaxSunWindows = 8; ///< KEEP IN SYNC: MAX_SUN_WINDOWS of shaders/frame.hlsli and tools/map/dlt.py

/// A thing that stands in the sun of those windows and throws its shadow on the floor (version 43; shaders/lighting.hlsli BoxShade): a box along the axes of the town.
struct SunThing
{
    Vec3 low{};
    Vec3 high{};
};
inline constexpr int kMaxSunThings = 12; ///< KEEP IN SYNC: MAX_SUN_THINGS of shaders/frame.hlsli and tools/map/dlt.py

/// What stands in a cell of the plan.
enum PlanClass : std::uint8_t
{
    kPlanEmpty = 0,
    kPlanWater = 1,
    kPlanCliff = 2,
    kPlanBuilding = 3,
    kPlanStreet = 4,
    kPlanClassCount = 5,
};

/// The plan of the island for the map: cells of `cell` metres, row by row from the south (z0) up, each row from x0
/// east.
struct Plan
{
    float cell = 2.0f;
    float x0 = 0.0f;
    float z0 = 0.0f;
    int nx = 0;
    int nz = 0;
    std::vector<std::uint8_t> sheet; ///< nx * nz classes

    bool Valid() const
    {
        const std::size_t n = static_cast<std::size_t>(nx) * static_cast<std::size_t>(nz);
        return nx > 0 && nz > 0 && cell > 0.0f && sheet.size() == n;
    }
    int CellX(float x) const
    {
        return static_cast<int>(std::floor((x - x0) / cell));
    }
    int CellZ(float z) const
    {
        return static_cast<int>(std::floor((z - z0) / cell));
    }
    bool In(int i, int j) const
    {
        return i >= 0 && j >= 0 && i < nx && j < nz;
    }
    float CentreX(int i) const
    {
        return x0 + (static_cast<float>(i) + 0.5f) * cell;
    }
    float CentreZ(int j) const
    {
        return z0 + (static_cast<float>(j) + 0.5f) * cell;
    }
    /// The class of cell (i, j); kPlanEmpty outside the plan.
    std::uint8_t At(int i, int j) const
    {
        if (!In(i, j) || !Valid())
        {
            return kPlanEmpty;
        }
        return sheet[static_cast<std::size_t>(j) * static_cast<std::size_t>(nx) + static_cast<std::size_t>(i)];
    }
};

struct Polygon
{
    Kind kind = Kind::Solid;
    std::uint8_t states = scene::kAllStates; ///< the prop states it is in: all four, the base; fewer, a prop (Bake); or one night of the two (scene::IsPolygonMask)
    std::uint16_t material = 0;
    std::uint32_t first = 0; ///< its vertices: vertices[first .. first + count)
    std::uint8_t count = 0;
};

/// One vertex of an art mesh, in the game's axes.
struct ArtVertex
{
    Vec3 position{}; ///< UNITS: metres
    Vec3 normal{};   ///< unit
    float uv[2] = {}; ///< the place in the occlusion map, 0 .. 1, v down
};

/// One mesh of the hand-made town (version 13): one material, triangles clockwise seen from the side their normals
/// face.
struct ArtMesh
{
    static constexpr std::uint8_t kBothSides = 1; ///< a sheet (cloth, an awning): drawn from both sides
    static constexpr std::uint8_t kMapped = 2;    ///< takes the occlusion map (else none of it: leaves, louvres, iron)
    std::uint8_t flags = 0;
    std::uint8_t states = scene::kAllStates; ///< the prop states it is in, as a polygon's
    std::uint16_t material = 0;
    std::vector<ArtVertex> vertices;
    std::vector<std::uint32_t> indices;
};

/// A prototype of the plants (version 26, docs/DESIGN.md 6.13): its triangles, the solid ones first, at size 1 with its foot at the origin.
struct PlantModel
{
    std::string name;
    std::uint16_t wood = 0; ///< the material of its wood
    bool tied = false;      ///< a climber, held by a wall
    float pale = 0.0f;      ///< how pale the undersides of its leaves are (0 .. 1)
    std::uint32_t solidIndices = 0;
    std::vector<PlantVertex> vertices;
    std::vector<std::uint32_t> indices;
};

/// One plant: a copy of a prototype.
struct Plant
{
    std::uint8_t model = 0;
    std::uint8_t states = scene::kAllStates; ///< the prop states it is in, as a polygon's
    std::uint16_t material = 0;              ///< the green of its leaves
    std::uint16_t petals = 0;                ///< the colour of its flowers; that of the leaves where it has none
    Vec3 foot{};                             ///< UNITS: metres
    float yaw = 0.0f;                        ///< UNITS: radians
    float size = 1.0f;
};
} // namespace dl::town
