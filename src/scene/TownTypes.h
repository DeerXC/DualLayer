// TownTypes.h - the plain data of the town file (scene/Town.h): the constants of the file and the types that
// TownData holds: lights, materials, places, streets, the things and their boxes, slots, big things, shots,
// overlooks, lamps, the plan, polygons and art meshes. No functions but the plan's own cell lookups.
#pragma once

#include "scene/Ledger.h"
#include "scene/SceneData.h"

#include <cstdint>
#include <string>
#include <vector>

namespace dl::town
{
inline constexpr char kPath[] = "data/town.dlt";
inline constexpr std::uint32_t kVersion = 18;
/// The occlusion map of the art meshes (tools/map/dlt.py ART_MAP), written beside the town file by the map tool.
inline constexpr char kArtMap[] = "data/town_ao.png";
/// The mark whose line is heard at the start, wherever the body is, and written in the notebook: the boatman on the pier
/// (docs/DESIGN.md 10.6; tools/map/island/finds.py; tests/test_firstminute.cpp holds the town file to it).
inline constexpr char kFirstVoice[] = "boatman";
/// The thing whose doing ends the first question, and the framed shot of its ending (docs/DESIGN.md 8.1, 8.2): the lock
/// keeper opens the sea gate; the world turns to B and the camera frames the gate and the Alba at her berth.
inline constexpr char kFirstEnding[] = "sea gate";
inline constexpr char kFirstEndingShot[] = "the gate opened";
inline constexpr std::uint8_t kMaxParts = 32; ///< the parts of the look of one box (tools/map/dlt.py MAX_PARTS)

enum class Kind : std::uint8_t
{
    Solid = 0,
    Terrain = 1,
    Overlay = 2,
    Water = 3,
    Collider = 4, ///< solid, never drawn (version 12)
};

struct Light
{
    float toLight[3];
    float color[3];
    float skyTop[3];
    float horizon[3];
    float bounce[3];     ///< the light the ground throws back up (version 15; the shade has no colour in the file since version 16:
                         ///< the game lights it with the sky's zenith, render/LightingSettings.h SkyLightOf)
    float fog = 0.0f;
    float mist = 0.0f;   ///< the density of the mist low over the sea (version 15)
};

struct Material
{
    std::string name;
    float a[3] = {};
    float b[3] = {};
    bool shinesA = false;
    bool shinesB = false;
};

struct Place
{
    std::string name;
    Vec3 at{};
};

struct Street
{
    std::string name;
    std::uint8_t kind = 0; ///< bits 0-1 the shape (0 street, 1 stair, 2 lane); bits 2-3 the moments it is open in (1 A, 2 B, 3 both)
    float width = 0.0f;
    std::vector<Vec3> line; ///< its middle line, on its surface
};

/// One box of a thing that changes (scene/Things.h): solid and drawn in the moments of `worlds` while the thing is in
/// `state`.
/// One part of the look of a box (tools/map/island/parts/looks.py): a cube, a sphere or a cylinder in the frame of the box.
struct ThingPart
{
    std::uint8_t shape = 0; ///< 0 cube, 1 sphere, 2 cylinder (scene::ShapeKind)
    Vec3 at{};              ///< UNITS: metres, from the centre of the box, along its own x, up and its own z
    Vec3 size{};            ///< UNITS: metres (a sphere: across; a cylinder: across, height, across)
    float yaw = 0.0f;       ///< radians round Y, on top of the yaw of the box
    float tilt = 0.0f;      ///< radians round its own X, before the turn
    float colour[3] = {};   ///< sRGB
    float glow = 0.0f;
};

struct ThingBox
{
    std::uint8_t state = 0;  ///< 0 shut, 1 open
    std::uint8_t worlds = 0; ///< bit 0: in A, bit 1: in B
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
    Read = 4, ///< a mark: its text is read, in the moment its boxes are in; nothing changes
};

inline constexpr int kVerbCount = 5;

/// A thing that changes: E at its handle in A opens it, in A and (by the causal rule) in B.
struct ThingDef
{
    std::string name;
    Verb verb = Verb::Open;
    std::string item; ///< what a Take gives to the hands and a Give asks for; the page of the notebook of a Read
    std::string after; ///< the thing that has to be open before this one is there at all ("" for none)
    /// The line shown when it is used or read, in English (core/Text.h says it). A Give has two, `given|refused`.
    std::string text;
    std::string label; ///< what the prompt calls it, in English (said by core/Text.h): "crate", "chalk drawing"
    Vec3 handle{};
    std::vector<ThingBox> boxes;
};

/// A marked place where a big thing can be put down in A (docs/DESIGN.md 3.10). `at` is the middle of the floor under
/// the thing; the thing is turned by `yaw`. `sites` are the facts of the place that the ledger reads (scene/Ledger.h).
struct SlotDef
{
    std::string name;
    Vec3 at{};
    float yaw = 0.0f;         ///< radians round Y, as a ThingBox
    ledger::Sites sites = 0;  ///< soil, sun, roof, wall, sea
    bool spans = false;       ///< it bridges a gap: only the two ends of what lies on it rest on a floor
};

/// A big thing that is carried in both hands in A and put down on a slot (docs/DESIGN.md 3.6, 3.10): what it is made
/// of decides what twelve years leave of it (scene/Ledger.h Age).
struct BigDef
{
    std::string name;
    ledger::Stuff stuff = ledger::Stuff::Stone;
    std::uint16_t material = 0;
    Vec3 half{};   ///< UNITS: metres: half its size along its own axes
    int home = 0;  ///< the slot it lies on at the start
    std::vector<ThingPart> parts; ///< its look, in the frame of its box (none: the box itself)
};

/// A place from which the town is seen far: standing there reveals the map round it (scene/MapMemory.h).
/// A framed shot (version 17): where the camera stands and the point it looks at.
struct Shot
{
    std::string name;
    Vec3 eye{};
    Vec3 at{};
};

struct Overlook
{
    std::string name;
    Vec3 at{};
    float radius = 0.0f; ///< UNITS: metres
};

/// A light of the town that shines where the town has a lantern: where it is, how far it reaches, its colour (sRGB)
/// and strength, how much it flickers, and the moments it shines in.
struct Lamp
{
    Vec3 at{};
    float range = 10.0f;                 ///< UNITS: metres
    float color[3] = {1.0f, 0.7f, 0.4f}; ///< sRGB
    float intensity = 1.0f;              ///< the strength: 1 lights a wall with the light of the sun
    float flicker = 0.0f;                ///< 0 .. 0.4
    std::uint8_t worlds = 3;             ///< bit 0: in A, bit 1: in B
};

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

/// The plan of both moments for the map: cells of `cell` metres, row by row from the south (z0) up, each row from x0
/// east.
struct Plan
{
    float cell = 2.0f;
    float x0 = 0.0f;
    float z0 = 0.0f;
    int nx = 0;
    int nz = 0;
    std::vector<std::uint8_t> sheet[2]; ///< [0] the past, [1] the present: nx * nz classes each

    bool Valid() const
    {
        const std::size_t n = static_cast<std::size_t>(nx) * static_cast<std::size_t>(nz);
        return nx > 0 && nz > 0 && cell > 0.0f && sheet[0].size() == n && sheet[1].size() == n;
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
    /// The class of cell (i, j) in `world` (0 A, 1 B); kPlanEmpty outside the plan.
    std::uint8_t At(int world, int i, int j) const
    {
        if (!In(i, j) || (world != 0 && world != 1) || !Valid())
        {
            return kPlanEmpty;
        }
        return sheet[world][static_cast<std::size_t>(j) * static_cast<std::size_t>(nx) + static_cast<std::size_t>(i)];
    }
};

struct Polygon
{
    std::uint8_t worlds = 0; ///< bit 0: in A, bit 1: in B
    Kind kind = Kind::Solid;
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

/// One mesh of the hand-made town (version 13): one material, one moment, triangles clockwise seen from the side their
/// normals face.
struct ArtMesh
{
    static constexpr std::uint8_t kBothSides = 1; ///< a sheet (cloth, an awning): drawn from both sides
    static constexpr std::uint8_t kMapped = 2;    ///< takes the occlusion map (else none of it: leaves, louvres, iron)
    std::uint8_t worlds = 0;                      ///< bit 0: in A, bit 1: in B
    std::uint8_t flags = 0;
    std::uint16_t material = 0;
    std::vector<ArtVertex> vertices;
    std::vector<std::uint32_t> indices;
};
} // namespace dl::town
