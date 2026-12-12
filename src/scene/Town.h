// Town.h - the town, loaded as data (docs/DESIGN.md 7.1, 7.10).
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
// Files:     the types of the file in scene/TownTypes.h; the reading of the file (Load, Parse) in scene/TownFile.h;
//            the solid and the batches (BuildMesh, BakeLayer, BakeWater) in scene/TownBake.h. Both are included at
//            the end of this header, so that every #include "scene/Town.h" sees the whole class (header-only:
//            the tests build it with g++ alone).
#pragma once

#include "render/GroundMap.h"
#include "render/StaticBatch.h"
#include "scene/Ledger.h"
#include "scene/Moments.h"
#include "scene/SceneData.h"
#include "scene/TownTypes.h"
#include "scene/TriMesh.h"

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
    bool Load(const char* path, std::string& error);

    /// Reads the bytes of a file (Load, and the tests).
    bool Parse(const unsigned char* data, std::size_t size, std::string& error);

    /// The slots and the big things (version 9): every slot a name, a place, a turn, its sites and whether it spans a
    /// gap; every big thing a
    /// name, what it is made of (by its name in the ledger), a material, a half size and a home slot that exists, no
    /// two big things on one slot.
    /// The parts of a look (version 10, after a box of a thing; version 11, after a big thing too): a count, then each part.
    template <class Reader>
    static bool ReadParts(Reader& r, std::vector<ThingPart>& parts);

    template <class Reader>
    bool ParseSlots(Reader& r);

    /// The art meshes (version 13): every one in a moment, with known flags, a material that exists, 3 to 2^20 vertices
    /// that are numbers and lie in the occlusion map, and whole triangles whose indices are under its vertex count.
    template <class Reader>
    bool ParseArt(Reader& r);

    /// The grips (version 14): fewer than 256, each a level line of finite numbers, at least 0.2 m long, in one moment or
    /// both.
    template <class Reader>
    bool ParseGrips(Reader& r);

    /// The framed shots (version 17): fewer than 64, each a name, an eye and the point it looks at, finite and at least
    /// 1 m apart.
    template <class Reader>
    bool ParseShots(Reader& r);

    /// The map of the kinds of ground (version 18): kGroundKinds kinds over at most 2048 x 2048 texels, every number finite
    /// and every texel a kind; or none (no kinds, no texels, the numbers read and left).
    template <class Reader>
    bool ParseGround(Reader& r);

    /// The stuff whose ledger name is `name`; false when there is none.
    static bool StuffOf(const std::string& name, ledger::Stuff& out);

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
    TriMesh BuildMesh(int layer) const;

    /// True for the materials that are painted by hand in the style of the light (docs/DESIGN.md 6.9): the stone of the
    /// walls and the streets, the plaster, the clay tile, the ground and the rubble. Wood, cloth, paint, metal, light,
    /// water and the crowns of the trees keep their own colour. Named by prefix, so that a new plaster or a new tile is
    /// painted without a change here.
    static bool Painted(const std::string& name);

    /// The drawn town of `layer`: every polygon of that moment but its water and its colliders, and its art meshes, in
    /// one batch.
    BatchMesh BakeLayer(int layer) const;

    /// The water of `layer` (in the town: A only), drawn in the water pass of the renderer.
    BatchMesh BakeWater(int layer) const;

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

    struct Reader;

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
                 const float params[4], const std::vector<Vec3>* smooth = nullptr) const;

    /// The normal of polygon p that faces the side its fan (0, k, k + 1) shows as front (Newell's method: right for a
    /// polygon that is not quite flat, as a cell of the ground). Zero for a polygon with no area.
    Vec3 FanNormal(const Polygon& p) const;

    /// The normal of each vertex of the ground (a smoothing group with a crease angle: the method of every modelling tool and engine for a surface that is meant to be one surface).
    /// A vertex of a terrain polygon takes the average of the face normals, weighted by area, of all the terrain polygons that meet at its place and whose face is within
    /// `kCreaseDegrees` of its own: so a hill is lit as a round hill and not as a heap of flat triangles (the facets were the look of wax that the author saw), while a cliff, a cutting
    /// and the edge of a terrace (faces more than 55 degrees apart) stay sharp. Found once, when first asked for; the other vertices of the file have a zero normal here and use
    /// the face normal. The polygons of the ground are triangles of a grid, so the places are met by rounding to a millimetre.
    static constexpr float kCreaseDegrees = 55.0f;
    const std::vector<Vec3>& SmoothNormals() const;
    mutable std::vector<Vec3> m_smooth; ///< SmoothNormals

    /// An art mesh into the batch: its own normals (a bevel reads soft) and its place in the occlusion map (none: uv -1,
    /// as a polygon). Its colour and painting are those of a polygon of its material; a sheet adds its back side, the
    /// normals turned and the triangles wound the other way.
    void AddArt(BatchMesh& mesh, const ArtMesh& m, int layer) const;

    void AddPolygon(BatchMesh& mesh, const Polygon& p, int layer, bool water) const;
};
} // namespace dl::town

#include "scene/TownFile.h"
#include "scene/TownBake.h"
