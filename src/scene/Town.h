// Town.h - the town, loaded as data (docs/DESIGN.md 7.1 and 12, step 2).
// File:      data/town.dlt, written by `python tools/dlmap.py build` (tools/map/dlt.py describes the format and has a
//            reader with the rules of Parse): the lights of both moments, the materials (an sRGB colour in A and in B,
//            and whether it shines), the places of the plan, the streets (its ways), the polygons of the town (their
//            moment, their kind and their material), the things that change (to push, to take, to give, to read), the
//            overlooks, the lamps, the plan of both moments for the map, and the slots and big things (version 9: what
//            is carried and put down, scene/Carry.h). Version 10: a box of a thing may carry the parts of its look; 11: a big thing too; 12: the collider kind; 13: the art meshes; 14: the grips. A change of the town is made in the map
//            tool and built again; nothing here knows how the town was made.
// Kinds:     solid (walls, roofs, bridges, trees...), terrain (the ground), overlay (paving, treads, leaves, cloth laid
//            on or hung in the town: drawn, not solid), water (in A: drawn as water, a body under its surface is in the
//            water), collider (version 12: the solid of a piece that a mesh made by hand draws, docs/ARCHITECTURE.md, Hand-made art: solid,
//            never drawn).
// Drawn:     BakeLayer gives the static batch of one moment: every polygon of that moment as a fan of triangles, both
//            sides (the polygons have no fixed winding), the terrain and the water from above only. Colours are
//            the file's own (no stone tint), a shining material glows. The stone, the plaster, the tile and the ground
//            (Painted) take the hand-painted look of the style of the light (alpha 1: blotches, tall rain stains, the
//            damp of the foot of the town, a third of the rim); the town's tint is white and its weathering 0, so that
//            nothing else of the stone path of the shader applies. BakeWater gives the water of A.
// Art:       version 13: the meshes of the hand-made town (docs/ARCHITECTURE.md, Hand-made art), each with its own normals and the place of each vertex in
//            the occlusion map (kArtMap, beside the file), drawn in the same batch (BakeLayer), never solid (their colliders are).
// Grips:     version 14: the marked ledges (docs/DESIGN.md 3.7, scene/Moments.h Grip).
// Shots:     version 17: the framed shots (docs/DESIGN.md 3.7, scene/FramedShot.h): an eye and the point it looks at, by name.
// Ground:    version 18: the map of the kinds of ground (docs/DESIGN.md 7.13, render/GroundMap.h), the last section of the file.
//            The terrain then takes its colour from it in the shader (BakeLayer marks its vertices kMatGround), not from its material.
// Solid:     BuildMesh gives the TriMesh of one moment: its solid, terrain and collider polygons.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_town.cpp).
// UNITS: metres. Space: left-handed, +Y up.
#pragma once

#include "render/GroundMap.h"
#include "render/StaticBatch.h"
#include "scene/Ledger.h"
#include "scene/Moments.h"
#include "scene/SceneData.h"
#include "scene/TriMesh.h"

#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <string>
#include <unordered_map>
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

class TownData
{
  public:
    float sea = 0.0f;
    Vec3 spawn{};
    float spawnYaw = 0.0f;
    float spawnPitch = 0.0f; ///< radians, + looks up: the first frame (tests/test_firstminute.cpp)
    int startLayer = 0;      ///< the moment the game starts in (0 A, 1 B)
    Light lights[2] = {};
    std::vector<Material> materials;
    std::vector<Place> places;
    std::vector<Street> streets;
    std::vector<Polygon> polygons;
    std::vector<Vec3> vertices;
    std::vector<std::uint32_t> waters; ///< the polygons of kind water (Submerged looks only at these)
    std::vector<ThingDef> things;      ///< the things that change (scene/Things.h)
    std::vector<Overlook> overlooks;   ///< where the map is revealed far round
    std::vector<Lamp> lamps;           ///< the lamps of the streets and the lights of the harbour
    Plan plan;                         ///< the plan of both moments, for the map
    std::vector<SlotDef> slots;        ///< where big things can be put down (scene/Carry.h)
    std::vector<BigDef> bigs;          ///< the big things, each on its home slot at the start
    std::vector<ArtMesh> art;          ///< the meshes of the hand-made town (version 13)
    std::vector<Grip> grips;           ///< the marked ledges that a jump catches (version 14)
    std::vector<Shot> shots;           ///< the framed shots (version 17)
    GroundMap ground;                  ///< the map of the kinds of ground (version 18; not Valid when the town has none)

    /// The shot of this name, or null.
    const Shot* FindShot(const char* name) const
    {
        for (const Shot& s : shots)
        {
            if (s.name == name)
            {
                return &s;
            }
        }
        return nullptr;
    }

    /// True when an art mesh takes the occlusion map (kArtMap): the game then loads it.
    bool NeedsArtMap() const
    {
        for (const ArtMesh& m : art)
        {
            if ((m.flags & ArtMesh::kMapped) != 0)
            {
                return true;
            }
        }
        return false;
    }

    /// Reads the file. False (and `error` says why) when it is missing, of another version, or cut short.
    bool Load(const char* path, std::string& error)
    {
        std::ifstream in(path, std::ios::binary);
        if (!in)
        {
            error = std::string("cannot open ") + path + " (make it with: python tools/dlmap.py build)";
            return false;
        }
        // WHY one read and not an iterator over the stream: the town file is 3 MB, and a Debug build of the standard
        // library checks every step of an iterator (seconds at the start of the game)
        in.seekg(0, std::ios::end);
        const std::streamoff size = in.tellg();
        in.seekg(0, std::ios::beg);
        if (size < 0 || !in)
        {
            error = std::string("cannot read ") + path;
            return false;
        }
        std::vector<unsigned char> bytes(static_cast<std::size_t>(size));
        if (size > 0 && !in.read(reinterpret_cast<char*>(bytes.data()), size))
        {
            error = std::string("cannot read ") + path;
            return false;
        }
        return Parse(bytes.data(), bytes.size(), error);
    }

    /// Reads the bytes of a file (Load, and the tests).
    bool Parse(const unsigned char* data, std::size_t size, std::string& error)
    {
        *this = TownData{};
        Reader r{data, size};
        char magic[8] = {};
        if (!r.Bytes(magic, 8) || std::memcmp(magic, "DLTOWN\0\0", 8) != 0)
        {
            error = "not a town file";
            return false;
        }
        std::uint32_t version = 0;
        if (!r.U32(version) || version != kVersion)
        {
            error = "a town file of another version (export it again)";
            return false;
        }
        std::uint8_t start = 0;
        bool ok = r.F32(sea) && r.F32(spawn.x) && r.F32(spawn.y) && r.F32(spawn.z) && r.F32(spawnYaw) &&
                  r.F32(spawnPitch) && r.U8(start) && start <= 1;
        startLayer = start;
        for (Light& l : lights)
        {
            ok = ok && r.Floats(l.toLight, 3) && r.Floats(l.color, 3) &&
                 r.Floats(l.skyTop, 3) && r.Floats(l.horizon, 3) && r.Floats(l.bounce, 3) && r.F32(l.fog) &&
                 r.F32(l.mist);
        }
        std::uint32_t n = 0;
        ok = ok && r.U32(n) && n < 1024u;
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            Material m;
            std::uint8_t shinesA = 0;
            std::uint8_t shinesB = 0;
            ok = r.Name(m.name) && r.Floats(m.a, 3) && r.Floats(m.b, 3) && r.U8(shinesA) && r.U8(shinesB);
            m.shinesA = shinesA != 0;
            m.shinesB = shinesB != 0;
            materials.push_back(m);
        }
        ok = ok && r.U32(n) && n < 1024u;
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            Place p;
            ok = r.Name(p.name) && r.F32(p.at.x) && r.F32(p.at.y) && r.F32(p.at.z);
            places.push_back(p);
        }
        ok = ok && r.U32(n) && n < 1024u;
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            Street st;
            std::uint16_t points = 0;
            ok = r.Name(st.name) && r.U8(st.kind) && r.F32(st.width) && r.U16(points) && points >= 2;
            for (std::uint16_t k = 0; ok && k < points; ++k)
            {
                Vec3 v{};
                ok = r.F32(v.x) && r.F32(v.y) && r.F32(v.z);
                st.line.push_back(v);
            }
            streets.push_back(st);
        }
        ok = ok && r.U32(n) && n < 4000000u;
        polygons.reserve(ok ? n : 0u);
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            Polygon p;
            std::uint8_t kind = 0;
            ok = r.U8(p.worlds) && r.U8(kind) && r.U16(p.material) && r.U8(p.count) && kind <= 4 && p.worlds >= 1 &&
                 p.worlds <= 3 && p.count >= 3 && p.material < materials.size();
            p.kind = static_cast<Kind>(kind);
            p.first = static_cast<std::uint32_t>(vertices.size());
            for (int k = 0; ok && k < p.count; ++k)
            {
                Vec3 v{};
                ok = r.F32(v.x) && r.F32(v.y) && r.F32(v.z) && std::isfinite(v.x) && std::isfinite(v.y) &&
                     std::isfinite(v.z);
                vertices.push_back(v);
            }
            if (ok && p.kind == Kind::Water)
            {
                waters.push_back(static_cast<std::uint32_t>(polygons.size()));
            }
            polygons.push_back(p);
        }
        ok = ok && r.U32(n) && n < 64u;
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            ThingDef t;
            std::uint16_t boxes = 0;
            std::uint8_t verb = 0;
            ok = r.Name(t.name) && r.U8(verb) && verb < kVerbCount && r.Name(t.item) && r.Name(t.after) &&
                 r.Name(t.text) && r.Name(t.label) && !t.label.empty() && r.F32(t.handle.x) && r.F32(t.handle.y) && r.F32(t.handle.z) && r.U16(boxes) && boxes >= 1 &&
                 (verb != static_cast<std::uint8_t>(Verb::Take) || !t.item.empty()) &&
                 (verb != static_cast<std::uint8_t>(Verb::Give) || !t.item.empty());
            for (std::uint16_t k = 0; ok && k < boxes; ++k)
            {
                ThingBox b;
                ok = r.U8(b.state) && r.U8(b.worlds) && r.U16(b.material) && r.F32(b.centre.x) && r.F32(b.centre.y) &&
                     r.F32(b.centre.z) && r.F32(b.half.x) && r.F32(b.half.y) && r.F32(b.half.z) && r.F32(b.yaw) &&
                     b.state <= 1 && b.worlds >= 1 && b.worlds <= 3 && b.material < materials.size() &&
                     b.half.x > 0.0f && b.half.y > 0.0f && b.half.z > 0.0f && ReadParts(r, b.parts);
                t.boxes.push_back(b);
            }
            t.verb = static_cast<Verb>(verb);
            things.push_back(t);
        }
        ok = ok && r.U32(n) && n < 64u;
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            Overlook o;
            ok =
                r.Name(o.name) && r.F32(o.at.x) && r.F32(o.at.y) && r.F32(o.at.z) && r.F32(o.radius) && o.radius > 0.0f;
            overlooks.push_back(o);
        }
        ok = ok && r.U32(n) && n < 4096u;
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            Lamp lamp;
            ok = r.F32(lamp.at.x) && r.F32(lamp.at.y) && r.F32(lamp.at.z) && r.F32(lamp.range) &&
                 r.Floats(lamp.color, 3) && r.F32(lamp.intensity) && r.F32(lamp.flicker) && r.U8(lamp.worlds) &&
                 lamp.range > 0.0f && lamp.intensity >= 0.0f && lamp.worlds >= 1 && lamp.worlds <= 3 &&
                 std::isfinite(lamp.at.x) && std::isfinite(lamp.at.y) && std::isfinite(lamp.at.z);
            lamps.push_back(lamp);
        }
        std::uint16_t pnx = 0;
        std::uint16_t pnz = 0;
        ok = ok && r.F32(plan.cell) && r.F32(plan.x0) && r.F32(plan.z0) && r.U16(pnx) && r.U16(pnz) &&
             plan.cell > 0.0f && pnx > 0 && pnz > 0 && pnx <= 1024 && pnz <= 1024;
        if (ok)
        {
            plan.nx = pnx;
            plan.nz = pnz;
            const std::size_t cells = static_cast<std::size_t>(pnx) * static_cast<std::size_t>(pnz);
            for (int w = 0; w < 2 && ok; ++w)
            {
                plan.sheet[w].resize(cells);
                ok = r.Bytes(plan.sheet[w].data(), cells);
                for (std::size_t k = 0; ok && k < cells; ++k)
                {
                    ok = plan.sheet[w][k] < kPlanClassCount;
                }
            }
        }
        ok = ok && ParseSlots(r) && ParseArt(r) && ParseGrips(r) && ParseShots(r) && ParseGround(r);
        for (const ThingDef& t : things)
        {
            bool found = t.after.empty();
            for (const ThingDef& u : things)
            {
                found = found || u.name == t.after;
            }
            for (const BigDef& b : bigs)
            {
                found = found || b.name == t.after;
            }
            ok = ok && found; // what a thing comes after is a thing or a big thing of the town (read last: the big things
                              // are at the end of the file)
        }
        if (!ok)
        {
            error = "the town file is cut short or damaged";
            *this = TownData{};
            return false;
        }
        if (r.Left() != 0)
        {
            error = "the town file has bytes after its end";
            *this = TownData{};
            return false;
        }
        return true;
    }

    /// The slots and the big things (version 9): every slot a name, a place, a turn, its sites and whether it spans a
    /// gap; every big thing a
    /// name, what it is made of (by its name in the ledger), a material, a half size and a home slot that exists, no
    /// two big things on one slot.
    /// The parts of a look (version 10, after a box of a thing; version 11, after a big thing too): a count, then each part.
    template <class Reader>
    static bool ReadParts(Reader& r, std::vector<ThingPart>& parts)
    {
        std::uint8_t n = 0;
        bool ok = r.U8(n) && n <= kMaxParts;
        for (std::uint8_t q = 0; ok && q < n; ++q)
        {
            ThingPart p;
            ok = r.U8(p.shape) && r.F32(p.at.x) && r.F32(p.at.y) && r.F32(p.at.z) && r.F32(p.size.x) && r.F32(p.size.y) &&
                 r.F32(p.size.z) && r.F32(p.yaw) && r.F32(p.tilt) && r.Floats(p.colour, 3) && r.F32(p.glow) && p.shape <= 2 &&
                 p.size.x > 0.0f && p.size.y > 0.0f && p.size.z > 0.0f && std::isfinite(p.at.x) && std::isfinite(p.at.y) &&
                 std::isfinite(p.at.z) && std::isfinite(p.yaw) && std::isfinite(p.tilt) && std::isfinite(p.glow);
            parts.push_back(p);
        }
        return ok;
    }

    template <class Reader>
    bool ParseSlots(Reader& r)
    {
        std::uint32_t n = 0;
        bool ok = r.U32(n) && n < 256u;
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            SlotDef s;
            std::uint8_t spans = 0;
            ok = r.Name(s.name) && r.F32(s.at.x) && r.F32(s.at.y) && r.F32(s.at.z) && r.F32(s.yaw) && r.U8(s.sites) &&
                 r.U8(spans) && (s.sites & ~ledger::kAllSites) == 0 && spans <= 1 && std::isfinite(s.at.x) &&
                 std::isfinite(s.at.y) && std::isfinite(s.at.z);
            s.spans = spans != 0;
            slots.push_back(s);
        }
        ok = ok && r.U32(n) && n < 64u;
        std::vector<bool> used(slots.size(), false);
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            BigDef b;
            std::string stuff;
            std::uint16_t home = 0;
            ok = r.Name(b.name) && r.Name(stuff) && r.U16(b.material) && r.F32(b.half.x) && r.F32(b.half.y) &&
                 r.F32(b.half.z) && r.U16(home) && b.material < materials.size() && b.half.x > 0.0f &&
                 b.half.y > 0.0f && b.half.z > 0.0f && home < slots.size() && !used[home] && ReadParts(r, b.parts);
            ok = ok && StuffOf(stuff, b.stuff);
            if (ok)
            {
                used[home] = true;
                b.home = home;
            }
            bigs.push_back(b);
        }
        return ok;
    }

    /// The art meshes (version 13): every one in a moment, with known flags, a material that exists, 3 to 2^20 vertices
    /// that are numbers and lie in the occlusion map, and whole triangles whose indices are under its vertex count.
    template <class Reader>
    bool ParseArt(Reader& r)
    {
        constexpr std::uint32_t kMaxVertices = 1u << 20;
        std::uint32_t n = 0;
        bool ok = r.U32(n) && n < 4096u;
        art.reserve(ok ? n : 0u);
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            ArtMesh m;
            std::uint32_t nv = 0;
            ok = r.U8(m.worlds) && r.U8(m.flags) && r.U16(m.material) && r.U32(nv) && m.worlds >= 1 && m.worlds <= 3 &&
                 (m.flags & ~(ArtMesh::kBothSides | ArtMesh::kMapped)) == 0 && m.material < materials.size() && nv >= 3 &&
                 nv <= kMaxVertices && r.Left() >= static_cast<std::size_t>(nv) * 32u;
            m.vertices.resize(ok ? nv : 0u);
            for (ArtVertex& v : m.vertices)
            {
                ok = ok && r.F32(v.position.x) && r.F32(v.position.y) && r.F32(v.position.z) && r.F32(v.normal.x) &&
                     r.F32(v.normal.y) && r.F32(v.normal.z) && r.Floats(v.uv, 2) && std::isfinite(v.position.x) &&
                     std::isfinite(v.position.y) && std::isfinite(v.position.z) && std::isfinite(v.normal.x) &&
                     std::isfinite(v.normal.y) && std::isfinite(v.normal.z) && v.uv[0] >= 0.0f && v.uv[0] <= 1.0f &&
                     v.uv[1] >= 0.0f && v.uv[1] <= 1.0f;
            }
            std::uint32_t ni = 0;
            ok = ok && r.U32(ni) && ni > 0 && ni % 3 == 0 && ni <= 3u * kMaxVertices &&
                 r.Left() >= static_cast<std::size_t>(ni) * 4u;
            m.indices.resize(ok ? ni : 0u);
            for (std::uint32_t& index : m.indices)
            {
                ok = ok && r.U32(index) && index < nv;
            }
            art.push_back(std::move(m));
        }
        return ok;
    }

    /// The grips (version 14): fewer than 256, each a level line of finite numbers, at least 0.2 m long, in one moment or
    /// both.
    template <class Reader>
    bool ParseGrips(Reader& r)
    {
        std::uint32_t n = 0;
        bool ok = r.U32(n) && n < 256u;
        grips.reserve(ok ? n : 0u);
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            Grip g;
            ok = r.F32(g.a.x) && r.F32(g.a.y) && r.F32(g.a.z) && r.F32(g.b.x) && r.F32(g.b.z) && r.U8(g.worlds) &&
                 g.worlds >= 1 && g.worlds <= 3 && std::isfinite(g.a.x) && std::isfinite(g.a.y) && std::isfinite(g.a.z) &&
                 std::isfinite(g.b.x) && std::isfinite(g.b.z);
            g.b.y = g.a.y;
            const float dx = g.b.x - g.a.x;
            const float dz = g.b.z - g.a.z;
            ok = ok && dx * dx + dz * dz >= 0.04f;
            grips.push_back(g);
        }
        return ok;
    }

    /// The framed shots (version 17): fewer than 64, each a name, an eye and the point it looks at, finite and at least
    /// 1 m apart.
    template <class Reader>
    bool ParseShots(Reader& r)
    {
        std::uint32_t n = 0;
        bool ok = r.U32(n) && n < 64u;
        shots.reserve(ok ? n : 0u);
        for (std::uint32_t i = 0; ok && i < n; ++i)
        {
            Shot s;
            ok = r.Name(s.name) && r.F32(s.eye.x) && r.F32(s.eye.y) && r.F32(s.eye.z) && r.F32(s.at.x) && r.F32(s.at.y) &&
                 r.F32(s.at.z) && std::isfinite(s.eye.x) && std::isfinite(s.eye.y) && std::isfinite(s.eye.z) &&
                 std::isfinite(s.at.x) && std::isfinite(s.at.y) && std::isfinite(s.at.z);
            const float dx = s.at.x - s.eye.x;
            const float dy = s.at.y - s.eye.y;
            const float dz = s.at.z - s.eye.z;
            ok = ok && dx * dx + dy * dy + dz * dz >= 1.0f;
            shots.push_back(s);
        }
        return ok;
    }

    /// The map of the kinds of ground (version 18): kGroundKinds kinds over at most 2048 x 2048 texels, every number finite
    /// and every texel a kind; or none (no kinds, no texels, the numbers read and left).
    template <class Reader>
    bool ParseGround(Reader& r)
    {
        std::uint16_t nx = 0;
        std::uint16_t nz = 0;
        std::uint8_t count = 0;
        bool ok = r.F32(ground.texel) && r.F32(ground.x0) && r.F32(ground.z0) && r.U16(nx) && r.U16(nz) && r.U8(count);
        const bool none = count == 0 && nx == 0 && nz == 0;
        ok = ok && (none || (count == kGroundKinds && nx > 0 && nz > 0 && nx <= 2048 && nz <= 2048 && ground.texel > 0.0f));
        // in the file's order: the colour in A and in B of each kind, then of the grass high and of the scrub; then the six
        // numbers of the slow variation and of the brush
        float numbers[6 * kGroundColours + 6] = {};
        ok = ok && r.Floats(numbers, none ? 18 : 6 * kGroundColours + 6);
        for (float v : numbers)
        {
            ok = ok && std::isfinite(v);
        }
        if (!ok || none)
        {
            ground = GroundMap{};
            return ok;
        }
        const float* at = numbers;
        for (int k = 0; k < kGroundColours; ++k, at += 6)
        {
            std::memcpy(ground.colour[0][k], at, sizeof(float) * 3);
            std::memcpy(ground.colour[1][k], at + 3, sizeof(float) * 3);
        }
        ground.greyFrom = at[0];
        ground.greyTo = at[1];
        ground.scrubSize = at[2];
        ground.scrubShare = at[3];
        ground.brushWave = at[4];
        ground.blend = at[5];
        ground.nx = nx;
        ground.nz = nz;
        ground.texels.resize(2u * static_cast<std::size_t>(nx) * nz);
        ok = r.Bytes(ground.texels.data(), ground.texels.size());
        for (std::size_t i = 0; ok && i < ground.texels.size(); i += 2)
        {
            ok = ground.texels[i] < kGroundKinds; // (the brush, the second byte, may be any number of centimetres)
        }
        return ok;
    }

    /// The stuff whose ledger name is `name`; false when there is none.
    static bool StuffOf(const std::string& name, ledger::Stuff& out)
    {
        for (int k = 0; k < ledger::kStuffCount; ++k)
        {
            if (name == ledger::Name(static_cast<ledger::Stuff>(k)))
            {
                out = static_cast<ledger::Stuff>(k);
                return true;
            }
        }
        return false;
    }

    /// True when polygon p is in `layer` (0 A, 1 B).
    static bool In(const Polygon& p, int layer)
    {
        return (p.worlds & (1u << layer)) != 0u;
    }

    /// The name of the place of the plan nearest to (x, z) on the ground plane, or "" when there is none.
    const char* NearestPlace(float x, float z) const
    {
        const Place* best = nullptr;
        float bestD2 = 0.0f;
        for (const Place& p : places)
        {
            const float d2 = (p.at.x - x) * (p.at.x - x) + (p.at.z - z) * (p.at.z - z);
            if (best == nullptr || d2 < bestD2)
            {
                best = &p;
                bestD2 = d2;
            }
        }
        return best != nullptr ? best->name.c_str() : "";
    }

    /// The solid of `layer`: its solid, terrain and collider polygons, as triangles in a grid.
    TriMesh BuildMesh(int layer) const
    {
        TriMesh mesh;
        for (const Polygon& p : polygons)
        {
            if (!In(p, layer) || (p.kind != Kind::Solid && p.kind != Kind::Terrain && p.kind != Kind::Collider))
            {
                continue;
            }
            const Vec3& a = vertices[p.first];
            for (int k = 1; k + 1 < p.count; ++k)
            {
                mesh.Add(a, vertices[p.first + static_cast<std::uint32_t>(k)],
                         vertices[p.first + static_cast<std::uint32_t>(k + 1)]);
            }
        }
        mesh.Build();
        return mesh;
    }

    /// True for the materials that are painted by hand in the style of the light (docs/DESIGN.md 6.9): the stone of the
    /// walls and the streets, the plaster, the clay tile, the ground and the rubble. Wood, cloth, paint, metal, light,
    /// water and the crowns of the trees keep their own colour. Named by prefix, so that a new plaster or a new tile is
    /// painted without a change here.
    static bool Painted(const std::string& name)
    {
        static const char* const kPrefixes[] = {"stone", "rock",  "paving", "sand",   "plaster", "roof",
                                                "chimney", "grass", "field", "debris", "ground"};
        for (const char* prefix : kPrefixes)
        {
            if (name.rfind(prefix, 0) == 0)
            {
                return true;
            }
        }
        return false;
    }

    /// The drawn town of `layer`: every polygon of that moment but its water and its colliders, and its art meshes, in
    /// one batch.
    BatchMesh BakeLayer(int layer) const
    {
        BatchMesh mesh;
        for (const Polygon& p : polygons)
        {
            if (In(p, layer) && p.kind != Kind::Water && p.kind != Kind::Collider)
            {
                AddPolygon(mesh, p, layer, false);
            }
        }
        for (const ArtMesh& m : art)
        {
            if ((m.worlds & (1u << layer)) != 0u)
            {
                AddArt(mesh, m, layer);
            }
        }
        return mesh;
    }

    /// The water of `layer` (in the town: A only), drawn in the water pass of the renderer.
    BatchMesh BakeWater(int layer) const
    {
        BatchMesh mesh;
        for (const Polygon& p : polygons)
        {
            if (In(p, layer) && p.kind == Kind::Water)
            {
                AddPolygon(mesh, p, layer, true);
            }
        }
        return mesh;
    }

    /// True when a body of `layer` with its feet at `feet` is in the water: under a water polygon (seen from above) by
    /// more than `depth` metres.
    bool Submerged(const Vec3& feet, int layer, float depth = 0.3f) const
    {
        return SubmergedIn(feet, layer, depth);
    }

    /// The same in the town with the circle of the lantern: inside it, in B, the water of A is water (scene/Moments.h).
    bool Submerged(const Vec3& feet, int layer, const Circle& circle, float depth = 0.3f) const
    {
        return SubmergedIn(feet, layer == 1 && circle.Contains(feet) ? 0 : layer, depth);
    }

  private:
    bool SubmergedIn(const Vec3& feet, int layer, float depth) const
    {
        for (const std::uint32_t i : waters)
        {
            const Polygon& p = polygons[i];
            if (!In(p, layer))
            {
                continue;
            }
            float top = 0.0f;
            if (Over(p, feet.x, feet.z, top) && feet.y < top - depth && feet.y > top - 30.0f)
            {
                return true;
            }
        }
        return false;
    }

    struct Reader
    {
        const unsigned char* data;
        std::size_t size;
        std::size_t at = 0;

        bool Bytes(void* out, std::size_t n)
        {
            if (size - at < n)
            {
                return false;
            }
            std::memcpy(out, data + at, n);
            at += n;
            return true;
        }
        bool U8(std::uint8_t& v)
        {
            return Bytes(&v, 1);
        }
        bool U16(std::uint16_t& v)
        {
            unsigned char b[2];
            if (!Bytes(b, 2))
            {
                return false;
            }
            v = static_cast<std::uint16_t>(b[0] | (b[1] << 8));
            return true;
        }
        bool U32(std::uint32_t& v)
        {
            unsigned char b[4];
            if (!Bytes(b, 4))
            {
                return false;
            }
            v = static_cast<std::uint32_t>(b[0]) | (static_cast<std::uint32_t>(b[1]) << 8) |
                (static_cast<std::uint32_t>(b[2]) << 16) | (static_cast<std::uint32_t>(b[3]) << 24);
            return true;
        }
        bool F32(float& v)
        {
            std::uint32_t u = 0;
            if (!U32(u))
            {
                return false;
            }
            std::memcpy(&v, &u, 4); // WHY memcpy: the bits of a little-endian float32, without breaking aliasing
            return true;
        }
        bool Floats(float* v, int n)
        {
            for (int i = 0; i < n; ++i)
            {
                if (!F32(v[i]))
                {
                    return false;
                }
            }
            return true;
        }
        bool Name(std::string& s)
        {
            std::uint8_t n = 0;
            if (!U8(n) || size - at < n)
            {
                return false;
            }
            s.assign(reinterpret_cast<const char*>(data + at), n);
            at += n;
            return true;
        }
        std::size_t Left() const
        {
            return size - at;
        }
    };

    /// True when (x, z) lies inside polygon p seen from above; `top` is its height there (a fan from its first vertex).
    bool Over(const Polygon& p, float x, float z, float& top) const
    {
        const Vec3& a = vertices[p.first];
        for (int k = 1; k + 1 < p.count; ++k)
        {
            const Vec3& b = vertices[p.first + static_cast<std::uint32_t>(k)];
            const Vec3& c = vertices[p.first + static_cast<std::uint32_t>(k + 1)];
            const float d = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z);
            if (std::fabs(d) < 1.0e-9f)
            {
                continue;
            }
            const float u = ((b.z - c.z) * (x - c.x) + (c.x - b.x) * (z - c.z)) / d;
            const float v = ((c.z - a.z) * (x - c.x) + (a.x - c.x) * (z - c.z)) / d;
            if (u >= 0.0f && v >= 0.0f && u + v <= 1.0f)
            {
                top = u * a.y + v * b.y + (1.0f - u - v) * c.y;
                return true;
            }
        }
        return false;
    }

    /// The vertices of one side of polygon p, all with the normal n, and its fan of triangles: (0, k, k + 1) when
    /// `forward`, (0, k + 1, k) for the other side.
    void AddSide(BatchMesh& mesh, const Polygon& p, const Vec3& n, bool forward, const float colour[4],
                 const float params[4], const std::vector<Vec3>* smooth = nullptr) const
    {
        const std::uint32_t first = static_cast<std::uint32_t>(mesh.vertices.size());
        for (int k = 0; k < p.count; ++k)
        {
            const Vec3& q = vertices[p.first + static_cast<std::uint32_t>(k)];
            BatchVertex v{};
            v.position[0] = q.x;
            v.position[1] = q.y;
            v.position[2] = q.z;
            const Vec3 vn = smooth != nullptr ? (*smooth)[p.first + static_cast<std::uint32_t>(k)] : n;
            v.normal[0] = vn.x;
            v.normal[1] = vn.y;
            v.normal[2] = vn.z;
            for (int c = 0; c < 4; ++c)
            {
                v.color[c] = colour[c];
                v.params[c] = params[c];
            }
            mesh.vertices.push_back(v);
        }
        for (std::uint32_t k = 1; k + 1 < p.count; ++k)
        {
            mesh.indices.push_back(first);
            mesh.indices.push_back(first + (forward ? k : k + 1u));
            mesh.indices.push_back(first + (forward ? k + 1u : k));
        }
    }

    /// The normal of polygon p that faces the side its fan (0, k, k + 1) shows as front (Newell's method: right for a
    /// polygon that is not quite flat, as a cell of the ground). Zero for a polygon with no area.
    Vec3 FanNormal(const Polygon& p) const
    {
        Vec3 n{0.0f, 0.0f, 0.0f};
        for (int k = 0; k < p.count; ++k)
        {
            const Vec3& a = vertices[p.first + static_cast<std::uint32_t>(k)];
            const Vec3& b = vertices[p.first + static_cast<std::uint32_t>((k + 1) % p.count)];
            n.x += (a.y - b.y) * (a.z + b.z);
            n.y += (a.z - b.z) * (a.x + b.x);
            n.z += (a.x - b.x) * (a.y + b.y);
        }
        return n; // along (b - a) x (c - a) of its fan triangles, the side their order shows as front
                  // (tests/test_town.cpp)
    }

    /// The normal of each vertex of the ground (a smoothing group with a crease angle: the method of every modelling tool and engine for a surface that is meant to be one surface).
    /// A vertex of a terrain polygon takes the average of the face normals, weighted by area, of all the terrain polygons that meet at its place and whose face is within
    /// `kCreaseDegrees` of its own: so a hill is lit as a round hill and not as a heap of flat triangles (the facets were the look of wax that the author saw), while a cliff, a cutting
    /// and the edge of a terrace (faces more than 55 degrees apart) stay sharp. Found once, when first asked for; the other vertices of the file have a zero normal here and use
    /// the face normal. The polygons of the ground are triangles of a grid, so the places are met by rounding to a millimetre.
    static constexpr float kCreaseDegrees = 55.0f;
    const std::vector<Vec3>& SmoothNormals() const
    {
        if (!m_smooth.empty() || vertices.empty())
        {
            return m_smooth;
        }
        m_smooth.assign(vertices.size(), Vec3{0.0f, 1.0f, 0.0f});
        const auto key = [](const Vec3& q)
        {
            const auto r = [](float v) { return static_cast<std::int64_t>(std::llround(static_cast<double>(v) * 1000.0)); };
            return (static_cast<std::uint64_t>(r(q.x) & 0x1FFFFF) << 42) | (static_cast<std::uint64_t>(r(q.y) & 0x1FFFFF) << 21) | static_cast<std::uint64_t>(r(q.z) & 0x1FFFFF);
        };
        struct Face
        {
            Vec3 n;       // unit, facing up
            float area2;  // twice the area
        };
        std::unordered_map<std::uint64_t, std::vector<Face>> at;
        std::vector<Face> faces(polygons.size());
        for (std::size_t i = 0; i < polygons.size(); ++i)
        {
            const Polygon& p = polygons[i];
            if (p.kind != Kind::Terrain)
            {
                continue;
            }
            Vec3 n = FanNormal(p);
            const float len = std::sqrt(tri::Dot(n, n));
            if (!(len > 1.0e-9f))
            {
                continue;
            }
            n = {n.x / len, n.y / len, n.z / len};
            if (n.y < 0.0f)
            {
                n = {-n.x, -n.y, -n.z};
            }
            faces[i] = {n, len};
            for (int k = 0; k < p.count; ++k)
            {
                at[key(vertices[p.first + static_cast<std::uint32_t>(k)])].push_back(faces[i]);
            }
        }
        const float cosCrease = std::cos(kCreaseDegrees * 3.14159265f / 180.0f);
        for (std::size_t i = 0; i < polygons.size(); ++i)
        {
            const Polygon& p = polygons[i];
            if (p.kind != Kind::Terrain || !(faces[i].area2 > 0.0f))
            {
                continue;
            }
            for (int k = 0; k < p.count; ++k)
            {
                const std::uint32_t vi = p.first + static_cast<std::uint32_t>(k);
                Vec3 sum{0.0f, 0.0f, 0.0f};
                for (const Face& f : at[key(vertices[vi])])
                {
                    if (tri::Dot(f.n, faces[i].n) >= cosCrease)
                    {
                        sum = {sum.x + f.n.x * f.area2, sum.y + f.n.y * f.area2, sum.z + f.n.z * f.area2};
                    }
                }
                const float len = std::sqrt(tri::Dot(sum, sum));
                m_smooth[vi] = len > 1.0e-9f ? Vec3{sum.x / len, sum.y / len, sum.z / len} : faces[i].n;
            }
        }
        return m_smooth;
    }
    mutable std::vector<Vec3> m_smooth; ///< SmoothNormals

    /// An art mesh into the batch: its own normals (a bevel reads soft) and its place in the occlusion map (none: uv -1,
    /// as a polygon). Its colour and painting are those of a polygon of its material; a sheet adds its back side, the
    /// normals turned and the triangles wound the other way.
    void AddArt(BatchMesh& mesh, const ArtMesh& m, int layer) const
    {
        const Material& mat = materials[m.material];
        const float* srgb = layer == 0 ? mat.a : mat.b;
        const bool shines = layer == 0 ? mat.shinesA : mat.shinesB;
        const float colour[4] = {batch_detail::SrgbToLinear(srgb[0]), batch_detail::SrgbToLinear(srgb[1]),
                                 batch_detail::SrgbToLinear(srgb[2]), Painted(mat.name) ? 1.0f : 0.0f};
        const float params[4] = {0.0f, 0.04f, 8.0f, shines ? 0.9f : 0.0f};
        const bool mapped = (m.flags & ArtMesh::kMapped) != 0;
        const int sides = (m.flags & ArtMesh::kBothSides) != 0 ? 2 : 1;
        for (int side = 0; side < sides; ++side)
        {
            const float turn = side == 0 ? 1.0f : -1.0f;
            const std::uint32_t first = static_cast<std::uint32_t>(mesh.vertices.size());
            for (const ArtVertex& a : m.vertices)
            {
                BatchVertex v{};
                v.position[0] = a.position.x;
                v.position[1] = a.position.y;
                v.position[2] = a.position.z;
                v.normal[0] = a.normal.x * turn;
                v.normal[1] = a.normal.y * turn;
                v.normal[2] = a.normal.z * turn;
                for (int c = 0; c < 4; ++c)
                {
                    v.color[c] = colour[c];
                    v.params[c] = params[c];
                }
                if (mapped)
                {
                    v.uv[0] = a.uv[0];
                    v.uv[1] = a.uv[1];
                }
                mesh.vertices.push_back(v);
            }
            for (std::size_t k = 0; k + 2 < m.indices.size(); k += 3)
            {
                mesh.indices.push_back(first + m.indices[k]);
                mesh.indices.push_back(first + m.indices[side == 0 ? k + 1 : k + 2]);
                mesh.indices.push_back(first + m.indices[side == 0 ? k + 2 : k + 1]);
            }
        }
        ++mesh.objects;
    }

    void AddPolygon(BatchMesh& mesh, const Polygon& p, int layer, bool water) const
    {
        const Material& m = materials[p.material];
        const float* srgb = layer == 0 ? m.a : m.b;
        const bool shines = layer == 0 ? m.shinesA : m.shinesB;
        // its own colour (a = 0: no stone tint; a = 1: painted by hand, see Painted); a shining material glows; water
        // is drawn as water
        const float colour[4] = {batch_detail::SrgbToLinear(srgb[0]), batch_detail::SrgbToLinear(srgb[1]),
                                 batch_detail::SrgbToLinear(srgb[2]), (!water && Painted(m.name)) ? 1.0f : 0.0f};
        float params[4] = {0.0f, 0.04f, 8.0f, shines ? 0.9f : 0.0f};
        if (p.kind == Kind::Terrain && ground.Valid())
        {
            params[0] = scene::kMatGround; // its colour from the map of the kinds of ground (render/GroundMap.h)
        }
        if (water)
        {
            params[0] = scene::kMatWater;
            params[1] = 0.9f;
            params[2] = 90.0f;
            params[3] = 0.85f; // (water: how opaque)
        }
        Vec3 n = FanNormal(p);
        const float length = std::sqrt(tri::Dot(n, n));
        if (!(length > 1.0e-9f))
        {
            return;
        }
        n = {n.x / length, n.y / length, n.z / length};
        const Vec3 back{-n.x, -n.y, -n.z};
        if ((water && std::fabs(n.y) > 0.3f) ||
            p.kind == Kind::Terrain) // a surface seen from above only: the side that faces up
        {
            if (n.y >= 0.0f)
            {
                AddSide(mesh, p, n, true, colour, params, p.kind == Kind::Terrain ? &SmoothNormals() : nullptr);
            }
            else
            {
                AddSide(mesh, p, back, false, colour, params);
            }
        }
        else // both sides: the polygons have no fixed winding (and a fall of water is seen from both)
        {
            AddSide(mesh, p, n, true, colour, params);
            AddSide(mesh, p, back, false, colour, params);
        }
        ++mesh.objects;
    }
};
} // namespace dl::town
