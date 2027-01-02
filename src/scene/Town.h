// Town.h - the town, loaded as data (docs/DESIGN.md 7.1, 7.10).
// File:      data/town.dlt, written by `python tools/dlmap.py build` (tools/map/dlt.py describes the format and has a
//            reader with the rules of Parse): the materials (an sRGB colour before the storm and one of the storm night,
//            and whether it shines in each), the places of the plan, the streets (its ways), the polygons of the town
//            (their kind and their material), the things that change, the lamps, the plan for the map, and then the sections named below. kVersion (scene/TownTypes.h) goes up with every change of the
//            format, and a file of another version is refused. A change of the town is made in the map tool and built again; nothing
//            here knows how the town was made.
// States:    one island in four prop states (docs/DESIGN.md 12.1, scene/SceneData.h): every polygon, art mesh, box of a
//            thing, lamp and way carries the mask of the states it is in. What is in all four is the base, what is
//            in fewer a prop of each of its states (Bake, BuildMesh). The map tool writes all four on everything but the boxes of the
//            things (drawn one by one, scene/Things.h), the ferry, the whole batch and solid of noon and of the festival night, and what the night
//            of the aerial decides on (scene::IsSwitched): polygons drawn from squares of their own in the base batch, one store
//            for all the states they are in. The batches of the other two states are empty.
// Kinds:     solid (walls, roofs, bridges...), terrain (the ground), overlay (paving, treads, cloth laid
//            on or hung in the town: drawn, not solid), water (a body under its surface is in the
//            water), collider (version 12: the solid of a piece that a mesh made by hand draws, docs/ARCHITECTURE.md, Hand-made art: solid,
//            never drawn).
// Drawn:     Bake gives the static batches, the base and the props of each state: every polygon as a fan of triangles, both
//            sides (the polygons have no fixed winding), the terrain from above only. Colours are
//            the file's own (no stone tint), a shining material glows; each vertex carries the colour and the glow of
//            its material before the storm and in the storm night, and the vertex shader takes those of the state it draws. The stone, the plaster, the tile and the ground
//            (Painted) take the hand-painted look of the style of the light (alpha 1: blotches, tall rain stains, the
//            damp of the foot of the town, a third of the rim); the town's tint is white and its weathering 0, so that
//            nothing else of the stone path of the shader applies. The water is not drawn: the sea round the eye is
//            (scene/TownEffects.h); the water polygons only say where a body is in the water (Submerged).
// Art:       version 13: the meshes of the hand-made town (docs/ARCHITECTURE.md, Hand-made art), each with its own normals and the place of each vertex in
//            the occlusion map (kArtMap, beside the file), drawn in the same batches (Bake), never solid (their colliders are).
// Shots:     version 17: framed shots by name, of which the map tool writes none (scene/BeatPlaces.h has those of the scenes).
// Ground:    version 18: the map of the kinds of ground (docs/DESIGN.md 7.13, render/GroundMap.h).
//            The terrain then takes its colour from it in the shader (Bake marks its vertices kMatGround), not from its material.
// Shore:     version 25: the distance of the sea from the coast (docs/DESIGN.md 6.6, render/ShoreMap.h), for the glow of the shore.
// Rules:     version 24: the table of the rules of the day (docs/DESIGN.md 3.14, scene/Ledger.h), written from
//            tools/map/island/rules.py.
// Plants:    version 26: the prototypes of the plants and the plants as copies of them (docs/DESIGN.md 6.13, render/Plants.h), drawn as instances
//            (BakePlants), never solid.
// Grass:     version 27: the tufts of the grass (docs/DESIGN.md 6.13, render/Grass.h), square by square,
//            as the renderer uploads them.
// Afloat:    version 32: the boats that ride the surge of the opening (docs/DESIGN.md 5.1): their middles
//            and polygons.
// Hangs:     version 36: what moves in the wind (docs/DESIGN.md 6.13, shaders/hanging.hlsli): its triangles in rising order.
// Walked:    version 38: the rooms a body walks in (docs/DESIGN.md 3.7): whether the camera may cut a wall is asked of them (RoomAt); the last section of the file.
// Rooms:     version 34: a lamp that hangs inside the walls of a house says so (docs/DESIGN.md 6.6, scene/Lamps.h).
// Solid:     BuildMesh gives the TriMesh of the island: its solid, terrain and collider polygons.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_town.cpp).
// UNITS: metres. Space: left-handed, +Y up.
// Files:     the types of the file in scene/TownTypes.h; the reading of the file (Load, Parse) in scene/TownFile.h;
//            the solid and the batches (BuildMesh, Bake) in scene/TownBake.h. Both are included at
//            the end of this header, so that every #include "scene/Town.h" sees the whole class (header-only:
//            the tests build it with g++ alone).
#pragma once

#include "render/Grass.h"
#include "render/GroundMap.h"
#include "render/Plants.h"
#include "render/ShoreMap.h"
#include "render/StaticBatch.h"
#include "scene/Ledger.h"
#include "scene/SceneData.h"
#include "scene/TownTypes.h"
#include "scene/TriMesh.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

namespace dl::town
{
class TownData
{
  public:
    float sea = 0.0f;
    Vec3 spawn{};
    float spawnYaw = 0.0f;
    float spawnPitch = 0.0f; ///< radians, + looks up: the first frame (tests/test_firstminute.cpp)
    int startState = 0;      ///< the prop state the game starts in (scene/SceneData.h)
    std::vector<Material> materials;
    std::vector<Place> places;
    std::vector<Street> streets;
    std::vector<Polygon> polygons;
    std::vector<Vec3> vertices;
    std::vector<std::uint32_t> waters; ///< the polygons of kind water (Submerged looks only at these)
    std::vector<ThingDef> things;      ///< the things that change (scene/Things.h)
    std::vector<Lamp> lamps;           ///< the lamps of the streets and the lights of the harbour
    std::vector<SunWindow> sunWindows; ///< the windows the sun of noon falls in at
    std::vector<SunThing> sunThings;   ///< the furniture that stands in that sun
    Plan plan;                         ///< the plan of the island, for the map
    std::vector<ArtMesh> art;          ///< the meshes of the hand-made town (version 13)
    std::vector<Shot> shots;           ///< the framed shots (version 17)
    GroundMap ground;                  ///< the map of the kinds of ground (version 18; not Valid when the town has none)
    ShoreMap shore;                    ///< the distance of the sea from the coast (version 25; not Valid when the town has none)
    ledger::Table rules;               ///< the rules of the day (version 24)
    std::vector<PlantModel> plantModels; ///< the prototypes of the plants (version 26)
    std::vector<Plant> plants;           ///< the plants (version 26)
    GrassField grass;                    ///< the grass (version 27)
    std::vector<Afloat> afloat;          ///< the boats that ride the surge (version 32)
    std::vector<Room> rooms;             ///< the rooms a body walks in (version 38)
    std::vector<Hanging> hangs;          ///< what moves in the wind, by rising polygon (version 36)

    /// The boat that has a polygon over or under (x, z), nullptr: none. Who stands there rides with it (app/TownSessionPeople.cpp).
    const Afloat* BoatAt(float x, float z) const;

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
    bool Load(const char* path, std::string& error);

    /// Reads the bytes of a file (Load, and the tests).
    bool Parse(const unsigned char* data, std::size_t size, std::string& error);

    /// The parts of a look (version 10, after a box of a thing): a count, then each part.
    template <class Reader>
    static bool ReadParts(Reader& r, std::vector<ThingPart>& parts);

    /// The art meshes (version 13): every one with a mask of a polygon (scene::IsPolygonMask; version 37, before it 1 .. 15), which for a window
    /// is one of whole states, since a window's number is counted in the base batch; known flags, a material that exists, 3 to 2^20 vertices
    /// that are numbers and lie in the occlusion map, and whole triangles whose indices are under its vertex count.
    template <class Reader>
    bool ParseArt(Reader& r);

    /// The framed shots (version 17): fewer than 64, each a name, an eye and the point it looks at, finite and at least
    /// 1 m apart.
    template <class Reader>
    bool ParseShots(Reader& r);

    /// The map of the kinds of ground (version 18): kGroundKinds kinds over at most 2048 x 2048 texels, every number finite
    /// and every texel a kind; or none (no kinds, no texels, the numbers read and left).
    template <class Reader>
    bool ParseGround(Reader& r);

    /// The distance of the sea from the coast (version 25): at most 2048 x 2048 texels, every number finite and the
    /// texel and the step over 0; or none (no texels, the numbers read and left).
    template <class Reader>
    bool ParseShore(Reader& r);

    /// The rules of the day (version 24): fewer than 64 things and results and at most kMaxFacts facts, each a name;
    /// fewer than 256 rows, each naming a thing, facts and a result the table has.
    template <class Reader>
    bool ParseRules(Reader& r);

    /// The plants (version 26): fewer than 64 prototypes, each of numbers and whole triangles with its solid ones inside its count, and fewer than
    /// 65536 plants, each a copy of one of them in at least one state, of a size over 0, its materials in the table.
    template <class Reader>
    bool ParsePlants(Reader& r);

    /// The grass (version 27): fewer than 65536 tufts in fewer than 4096 squares, every number finite, a height over 0 and up to a metre, and the tufts of a square
    /// in the order they are thinned by.
    template <class Reader>
    bool ParseGrass(Reader& r);

    /// The boats that ride the surge (version 32): fewer than 64, each with a finite middle and polygons the town has.
    template <class Reader>
    bool ParseAfloat(Reader& r);
    template <class Reader>
    bool ParseHangs(Reader& r);

    /// The rooms a body walks in (version 38): fewer than 64, each a name and an extent.
    template <class Reader>
    bool ParseRooms(Reader& r);

    /// The room `at` is in, a point of the body over its feet, or null: outdoors, and under an arch or the eaves. A doorway counts to its room.
    const Room* RoomAt(const Vec3& at) const
    {
        constexpr float kDoor = 0.4f; // UNITS: metres: the walls are 0.4 to 0.6 thick
        for (const Room& room : rooms)
        {
            if (room.Holds(at, kDoor))
            {
                return &room;
            }
        }
        return nullptr;
    }

    /// The place of the plan called `name`, or null.
    const Place* PlaceOf(const std::string& name) const
    {
        for (const Place& p : places)
        {
            if (p.name == name)
            {
                return &p;
            }
        }
        return nullptr;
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

    /// True when `feet` stand on one of the ways: within half its width of its middle line, on the ground, and within
    /// `up` metres of its surface. Every way leads back to the quay on foot (tests/test_town.cpp walks each of them
    /// there and back), which a garden under a terrace wall need not.
    bool OnStreet(const Vec3& feet, float up = 0.6f) const
    {
        for (const Street& s : streets)
        {
            for (std::size_t i = 1; i < s.line.size(); ++i)
            {
                const Vec3& a = s.line[i - 1];
                const Vec3 ab{s.line[i].x - a.x, s.line[i].y - a.y, s.line[i].z - a.z};
                const float length2 = ab.x * ab.x + ab.z * ab.z;
                const float along = (feet.x - a.x) * ab.x + (feet.z - a.z) * ab.z;
                const float t = length2 > 0.0f ? std::clamp(along / length2, 0.0f, 1.0f) : 0.0f;
                const float dx = feet.x - (a.x + ab.x * t);
                const float dz = feet.z - (a.z + ab.z * t);
                if (dx * dx + dz * dz <= 0.25f * s.width * s.width && std::fabs(feet.y - (a.y + ab.y * t)) <= up)
                {
                    return true;
                }
            }
        }
        return false;
    }

    /// `Bake(kBase)`, `BuildMesh(kBase)`: what is in all four prop states.
    static constexpr int kBase = -1;

    /// The solid of the island: its solid, terrain and collider polygons, as triangles in a grid. `state` as Bake's:
    /// kBase the base, a state its solid props; scene::kNightMended or kNightBroken what is solid in that night only
    /// (scene/Things.h adds it). A pitched polygon of the material "roof ..." is one that a body slides off (TriMesh::Add).
    TriMesh BuildMesh(int state) const;
    static constexpr float kFlatRoof = 0.97f; ///< a roof whose normal points up by more than this (within 14 degrees) is flat
    /// What only the feet of a figure stand on, its body walking the floor under it (BuildMesh): the treads of the stairs, or, `laid`, the stones
    /// and planks that lie a finger's breadth over a level floor (footings of the material "paving ...").
    TriMesh BuildFooting(bool laid = false) const;
    /// [state]: the solid props of each prop state (scene/Moments.h).
    std::array<TriMesh, scene::kStateCount> BuildProps() const;

    /// True for the materials that are painted by hand in the style of the light (docs/DESIGN.md 6.9): the stone of the
    /// walls and the streets, the plaster, the clay tile, the ground and the rubble. Wood, cloth, paint, metal, light,
    /// water and the crowns of the trees keep their own colour. Named by prefix, so that a new plaster or a new tile is
    /// painted without a change here.
    static bool Painted(const std::string& name);

    /// What a material is made of, by the start of its name (its role in tools/map/island/mesh.py); None for one that glows and for every role
    /// that keeps its look: the ground, cloth, glass, plants.
    static scene::Paint PaintOf(const Material& m);

    /// The paint of a face made of `kind` whose corners' normals rise by `low` to `high`: None for a stone floor, a flat roof and a roof's underside.
    /// It is asked for a whole face, because the shader would blend two codes in one triangle into a third kind.
    static scene::Paint FacePaint(scene::Paint kind, float low, float high);

    /// Writes the code of the paint and the direction of its grain into the vertex, by its normal: along the `board` for wood and enamel, along the
    /// eave for a roof, a slanting sweep for the rest. A surface without a kind stays plain.
    static void GivePaint(BatchVertex& v, scene::Paint kind, const Vec3& board, bool indoors = false);

    /// Whether `at`, the middle of a face, lies in a room a body walks in: there it mirrors the lamps, and no sky.
    bool Indoors(const Vec3& at) const
    {
        constexpr float kJamb = 0.05f; // metres: what is fixed on a wall of the room, not the wall's outer face
        return std::any_of(rooms.begin(), rooms.end(), [&](const Room& room) { return room.Holds(at, kJamb); });
    }

    /// Whether a face whose normal rises by `up` is the slope of a roof.
    static bool Pitched(float up)
    {
        return up > 0.2f && up < kFlatRoof;
    }

    /// The drawn town: the polygons but the water and the colliders, and the art meshes, in one batch. `state` kBase:
    /// the base, what is in all four prop states, and as its parts what the night of the aerial decides on
    /// (scene::IsSwitched); a state (scene::kStateEvening ..): its other props, what is in it and not in all four.
    BatchMesh Bake(int state) const;

    /// The plants for the renderer (render/Plants.h): each prototype with its copies, the colours of the materials linear.
    std::vector<PlantShape> BakePlants() const;

    /// True when a body with its feet at `feet` is in the water: under a water polygon (seen from above) by more than
    /// `depth` metres.
    bool Submerged(const Vec3& feet, float depth = 0.3f) const
    {
        for (const std::uint32_t i : waters)
        {
            const Polygon& p = polygons[i];
            float top = 0.0f;
            if (Over(p, feet.x, feet.z, top) && feet.y < top - depth && feet.y > top - 30.0f)
            {
                return true;
            }
        }
        return false;
    }

  private:
    struct Reader;

    // The sections of the file that Parse reads first, in this order; each gives false for a count, an index or a mask
    // that no town has.
    bool ParseMaterials(Reader& r);
    bool ParsePlaces(Reader& r);
    bool ParseStreets(Reader& r);
    bool ParsePolygons(Reader& r); ///< with their vertices, and which of them are water
    bool ParseThings(Reader& r);
    bool ParseLamps(Reader& r);
    bool ParsePlan(Reader& r);

    /// What a thing comes after (ThingDef::after) is a thing of the town.
    bool NamesResolve() const;

    /// True when a mask of prop states `states` belongs to the batch or the solid of `state`: kBase takes a mask of all
    /// four, a state a mask that holds it and is not all four (its props).
    static bool InState(int state, std::uint8_t states)
    {
        return state == kBase ? states == scene::kAllStates
                              : states != scene::kAllStates && (states & scene::StateBit(state)) != 0u;
    }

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

    /// A vertex of material m with everything but its place and normal: the linear colours before the storm and of the storm night, the city flag
    /// (`painted`), the parameters of the shader (`params`: material code, shine strength, shininess, glow before the storm) and the
    /// glow of the storm night.
    static BatchVertex LookOf(const Material& m, bool painted, const float params[4]);

    /// A material whose name starts with "glass" is a window (DESIGN 6.11): drawn with the code scene::kMatGlass and, in
    /// the place of the shine strength, its draw (scene::WindowDraw). The map tool writes one art mesh a window
    /// (tools/map/town/art.py window_meshes).
    static bool IsGlass(const Material& m);

    /// Whether a material is a dry-stone wall (tools/map/island/mesh.py role "masonry"), whose stones the shader draws.
    static bool IsMasonry(const Material& m);

    /// The side of the triangle that runs along the board it is part of: its second longest, since the longest is the diagonal of a rectangle.
    static Vec3 BoardSide(const Vec3& a, const Vec3& b, const Vec3& c);

    /// For each vertex of an art mesh the longest BoardSide of its board: the triangles joined by corners in one place.
    static std::vector<Vec3> Boards(const ArtMesh& m);

    /// The vertices of one side of polygon p, all with the normal n and the look of `look`, and its fan of triangles:
    /// (0, k, k + 1) when `forward`, (0, k + 1, k) for the other side.
    void AddSide(BatchMesh& mesh, const Polygon& p, const Vec3& n, bool forward, const BatchVertex& look,
                 const std::vector<Vec3>* smooth = nullptr) const;

    /// The normal of polygon p that faces the side its fan (0, k, k + 1) shows as front (Newell's method: right for a
    /// polygon that is not quite flat, as a cell of the ground). Zero for a polygon with no area.
    Vec3 FanNormal(const Polygon& p) const;

    /// The normal of each vertex of the ground (a smoothing group with a crease angle: the method of every modelling tool and engine for a surface that is meant to be one surface).
    /// A vertex of a terrain polygon takes the average of the face normals, weighted by area, of all the terrain polygons that meet at its place and whose face is within
    /// `kCreaseDegrees` of its own: so a hill is lit as a round hill and not as a heap of flat triangles (the facets were the look of wax that the author saw), while a cliff, a cutting
    /// and the edge of a terrace (faces more than 55 degrees apart) stay sharp. Found once, when first asked for; the other vertices of the file have a zero normal here and use
    /// the face normal. The polygons of the ground are triangles of a grid, so the places are met by rounding to a millimetre.
    /// The triangles of a shell the same, by the side they are wound to and with `kShellCrease`: a hull is lit as one round, its lapped planks and rails stay sharp.
    static constexpr float kCreaseDegrees = 55.0f;
    static constexpr float kShellCrease = 47.0f; ///< over the 45 degrees of an edge that is cut, under the 60 of a rod with six sides
    const std::vector<Vec3>& SmoothNormals() const;
    mutable std::vector<Vec3> m_smooth; ///< SmoothNormals

    /// An art mesh into the batch: its own normals (a bevel reads soft) and its place in the occlusion map (none: uv -1,
    /// as a polygon). Its colour and painting are those of a polygon of its material; a sheet adds its back side, the
    /// normals turned and the triangles wound the other way. `window`: its number among the glass meshes (WindowDraw).
    void AddArt(BatchMesh& mesh, const ArtMesh& m, int window) const;

    /// Polygon p, both sides of it; one of a boat that rides the surge carries the boat's middle in its vertices
    /// (kRidesFrom).
    void AddPolygon(BatchMesh& mesh, const Polygon& p) const;
    /// AddPolygon for each of the list; a run of shell triangles stores a corner that they share once (Weld).
    void AddPolygons(BatchMesh& mesh, const std::vector<const Polygon*>& list) const;
};
} // namespace dl::town

#include "scene/TownFile.h"
#include "scene/TownBake.h"
