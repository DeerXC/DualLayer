// TownBake.h - TownData turned into triangles (scene/Town.h): the solid of the island (BuildMesh) and the drawn
// batches (Bake): the base and the props of each prop state, both sides of each polygon, the smooth normals
// of the ground, the painted materials, the colours before the storm and of the storm night, and the art meshes. Part of scene/Town.h, which
// includes it at its end; the doc comments are on the declarations in the class.
#pragma once

#include "render/IslandLights.h"
#include "scene/Town.h"
#include "scene/WallRuns.h"

#include <algorithm>
#include <cmath>
#include <map>
#include <numeric>
#include <string>
#include <string_view>
#include <unordered_map>
#include <utility>
#include <vector>

namespace dl::town
{

inline std::array<TriMesh, scene::kStateCount> TownData::BuildProps() const
{
    std::array<TriMesh, scene::kStateCount> props;
    for (int state = 0; state < scene::kStateCount; ++state)
    {
        props[static_cast<std::size_t>(state)] = BuildMesh(state);
    }
    return props;
}

inline TriMesh TownData::BuildMesh(int state) const
{
    TriMesh mesh;
    const auto slides = [&](const Polygon& p) // tiles that are pitched: a body slides off them (docs/DESIGN.md 7.4)
    {
        const Vec3 n = FanNormal(p);
        return materials[p.material].name.rfind("roof", 0) == 0 && std::fabs(n.y) < kFlatRoof * std::sqrt(tri::Dot(n, n));
    };
    for (const Polygon& p : polygons)
    {
        if ((p.kind != Kind::Solid && p.kind != Kind::Terrain && p.kind != Kind::Collider) || !InState(state, p.states))
        {
            continue;
        }
        const Vec3& a = vertices[p.first];
        const bool tiles = slides(p);
        for (int k = 1; k + 1 < p.count; ++k)
        {
            mesh.Add(a, vertices[p.first + static_cast<std::uint32_t>(k)],
                     vertices[p.first + static_cast<std::uint32_t>(k + 1)], tiles);
        }
    }
    mesh.Build();
    return mesh;
}

inline TriMesh TownData::BuildFooting(bool laid) const
{
    TriMesh mesh;
    for (const Polygon& p : polygons)
    {
        const bool asked = p.kind == Kind::Footing && (materials[p.material].name.rfind("paving", 0) == 0) == laid;
        for (int k = 1; asked && k + 1 < p.count; ++k)
        {
            mesh.Add(vertices[p.first], vertices[p.first + static_cast<std::uint32_t>(k)],
                     vertices[p.first + static_cast<std::uint32_t>(k + 1)]);
        }
    }
    mesh.Build();
    return mesh;
}

inline bool TownData::Painted(const std::string& name)
{
    static const char* const kPrefixes[] = {"stone", "rock",  "paving", "sand",   "plaster", "roof",
                                            "chimney", "grass", "field", "debris", "ground", "masonry"};
    for (const char* prefix : kPrefixes)
    {
        if (name.rfind(prefix, 0) == 0)
        {
            return true;
        }
    }
    return false;
}

/// Gives the triangles from `firstIndex` on, whose corners are the vertices from `firstVertex` on, one vertex for each set of equal corners. WHY only a
/// boat's: a polygon with a face normal shares no corner, a round hull nearly all of them, and a vertex is 80 bytes.
inline void Weld(BatchMesh& mesh, std::size_t firstVertex, std::size_t firstIndex)
{
    const std::vector<BatchVertex> all(mesh.vertices.begin() + static_cast<std::ptrdiff_t>(firstVertex), mesh.vertices.end());
    mesh.vertices.resize(firstVertex);
    std::unordered_map<std::string_view, std::uint32_t> known; // by the bytes of the vertex, which `all` holds still
    known.reserve(all.size());
    std::vector<std::uint32_t> placeOf(all.size());
    for (std::size_t i = 0; i < all.size(); ++i)
    {
        const auto [at, added] = known.try_emplace({reinterpret_cast<const char*>(&all[i]), sizeof(BatchVertex)}, static_cast<std::uint32_t>(mesh.vertices.size()));
        if (added)
        {
            mesh.vertices.push_back(all[i]);
        }
        placeOf[i] = at->second;
    }
    for (std::size_t k = firstIndex; k < mesh.indices.size(); ++k)
    {
        mesh.indices[k] = placeOf[mesh.indices[k] - firstVertex];
    }
}

inline void TownData::AddPolygons(BatchMesh& mesh, const std::vector<const Polygon*>& list) const
{
    for (std::size_t i = 0; i < list.size();)
    {
        const bool shell = list[i]->kind == Kind::Shell;
        const std::size_t firstVertex = mesh.vertices.size(), firstIndex = mesh.indices.size();
        for (; i < list.size() && (list[i]->kind == Kind::Shell) == shell; ++i)
        {
            AddPolygon(mesh, *list[i]);
        }
        if (shell)
        {
            Weld(mesh, firstVertex, firstIndex);
        }
    }
}

inline BatchMesh TownData::Bake(int state) const
{
    BatchMesh mesh;
    std::vector<const Polygon*> own;
    struct Switched
    {
        std::vector<const Polygon*> polygons;
        std::vector<const ArtMesh*> meshes;
    };
    std::map<std::uint8_t, Switched> switched; // [mask]: what the night decides on, a part each
    for (const Polygon& p : polygons)
    {
        if (p.kind == Kind::Water || p.kind == Kind::Collider || p.kind == Kind::Footing)
        {
            continue;
        }
        if (scene::IsSwitched(p.states))
        {
            switched[p.states].polygons.push_back(&p);
        }
        else if (InState(state, p.states))
        {
            own.push_back(&p);
        }
    }
    AddPolygons(mesh, own);
    int window = 0; // the glass meshes counted in the file's order, every state alike: one draw for each window
    for (const ArtMesh& m : art)
    {
        const bool glass = IsGlass(materials[m.material]);
        if (scene::IsSwitched(m.states))
        {
            switched[m.states].meshes.push_back(&m);
        }
        else if (InState(state, m.states))
        {
            AddArt(mesh, m, window);
        }
        window += glass ? 1 : 0;
    }
    for (const auto& [states, list] : switched)
    {
        if (state == kBase) // once, in the batch that every picture draws
        {
            mesh.parts.push_back({static_cast<std::uint32_t>(mesh.indices.size()), states});
            AddPolygons(mesh, list.polygons);
            for (const ArtMesh* m : list.meshes)
            {
                AddArt(mesh, *m, 0); // no glass among them (TownFile.h ParseArt)
            }
        }
    }
    GiveWallRuns(mesh);
    return mesh;
}

inline std::vector<PlantShape> TownData::BakePlants() const
{
    const auto linear = [](const float srgb[3], float out[3])
    {
        for (int c = 0; c < 3; ++c)
        {
            out[c] = batch_detail::SrgbToLinear(srgb[c]);
        }
    };
    std::vector<PlantShape> shapes;
    for (const PlantModel& m : plantModels)
    {
        PlantShape shape;
        linear(materials[m.wood].a, shape.woodA);
        linear(materials[m.wood].b, shape.woodB);
        shape.tied = m.tied;
        shape.pale = m.pale;
        shape.vertices = m.vertices;
        shape.indices = m.indices;
        shape.solidIndices = m.solidIndices;
        shapes.push_back(std::move(shape));
    }
    for (const Plant& p : plants)
    {
        PlantInstance row{{p.foot.x, p.foot.y, p.foot.z, p.yaw}, {0.0f, 0.0f, 0.0f, p.size}, {0.0f, 0.0f, 0.0f, static_cast<float>(p.states)}, {}, {}};
        linear(materials[p.material].a, row.greenA);
        linear(materials[p.material].b, row.greenB);
        linear(materials[p.petals].a, row.petalA);
        linear(materials[p.petals].b, row.petalB);
        shapes[p.model].plants.push_back(row);
    }
    return shapes;
}

inline bool TownData::IsGlass(const Material& m)
{
    return m.name.rfind("glass", 0) == 0;
}

/// A light of the festival's stage. KEEP IN SYNC: sail_light in tools/map/town/materials.py.
inline bool IsSailLight(const Material& m)
{
    return m.name.rfind("lit sail", 0) == 0;
}

/// What burns by itself, so no lamp of the town takes it along when the power goes: the oil lamps of the closed harbour's signal, the flames of the candles and of the
/// stove (a weak lamp has no halo, and LampOf in scene/Lamps.h would give its glass to another). KEEP IN SYNC: of_the_night in tools/map/town/__init__.py
inline bool BurnsByItself(const Material& m)
{
    return m.name.rfind("lit signal", 0) == 0 || m.name.rfind("lit flame", 0) == 0;
}

inline bool TownData::IsMasonry(const Material& m)
{
    return m.name.rfind("masonry", 0) == 0;
}

inline BatchVertex TownData::LookOf(const Material& m, bool painted, const float params[4])
{
    BatchVertex v{};
    for (int c = 0; c < 3; ++c)
    {
        v.color[c] = batch_detail::SrgbToLinear(m.a[c]);
        v.colorB[c] = batch_detail::SrgbToLinear(m.b[c]);
    }
    v.color[3] = painted ? 1.0f : 0.0f;
    for (int c = 0; c < 4; ++c)
    {
        v.params[c] = params[c];
    }
    if (IsSailLight(m))
    {
        v.params[2] = kSailMoment;
    }
    if (BurnsByItself(m))
    {
        v.params[2] = kNeverOut;
    }
    v.colorB[3] = m.shinesB ? 0.9f : 0.0f;
    return v;
}

inline scene::Paint TownData::PaintOf(const Material& m)
{
    if (m.shinesA || m.shinesB)
    {
        return scene::Paint::None;
    }
    using scene::Paint;
    constexpr std::pair<const char*, Paint> kKinds[] = {{"plaster", Paint::Plaster}, {"limewash", Paint::Limewash}, {"stone", Paint::Stone},    {"paving", Paint::Floor},   {"wood_in", Paint::Boards}, {"wood", Paint::Wood},
                                                        {"roof", Paint::Roof},       {"shutter", Paint::Enamel}, {"trim", Paint::Colour},
                                                        {"iron", Paint::Iron},       {"rock", Paint::Rock},       {"sculpted", Paint::Sculpted}};
    for (const auto& [start, kind] : kKinds)
    {
        if (m.name.rfind(start, 0) == 0)
        {
            // brass and copper are the metals with a colour: red well over blue, and not the near black of cast iron
            constexpr float kLight = 0.45f;
            constexpr float kWarm = 1.6f;
            return kind == Paint::Iron && m.a[0] > kLight && m.a[0] > kWarm * m.a[2] ? Paint::Brass : kind;
        }
    }
    return Paint::None;
}

inline Vec3 TownData::BoardSide(const Vec3& a, const Vec3& b, const Vec3& c)
{
    std::array<Vec3, 3> sides = {Vec3{b.x - a.x, b.y - a.y, b.z - a.z}, Vec3{c.x - b.x, c.y - b.y, c.z - b.z}, Vec3{a.x - c.x, a.y - c.y, a.z - c.z}};
    std::sort(sides.begin(), sides.end(), [](const Vec3& p, const Vec3& q) { return tri::Dot(p, p) < tri::Dot(q, q); });
    return sides[1];
}

/// The number of a place, the same for all within half a millimetre.
inline std::uint64_t PlaceKey(const Vec3& q)
{
    const auto r = [](float v) { return static_cast<std::int64_t>(std::llround(static_cast<double>(v) * 1000.0)); };
    return (static_cast<std::uint64_t>(r(q.x) & 0x1FFFFF) << 42) | (static_cast<std::uint64_t>(r(q.y) & 0x1FFFFF) << 21) | static_cast<std::uint64_t>(r(q.z) & 0x1FFFFF);
}

inline std::vector<Vec3> TownData::Boards(const ArtMesh& m)
{
    // a union-find: each vertex points to another of its board, the root to itself
    std::vector<std::uint32_t> next(m.vertices.size());
    std::iota(next.begin(), next.end(), 0u);
    const auto root = [&next](std::uint32_t i)
    {
        while (next[i] != i)
        {
            next[i] = next[next[i]];
            i = next[i];
        }
        return i;
    };
    std::unordered_map<std::uint64_t, std::uint32_t> at; // [place]: the first vertex there
    for (std::uint32_t i = 0; i < next.size(); ++i)
    {
        next[root(i)] = root(at.emplace(PlaceKey(m.vertices[i].position), i).first->second);
    }
    for (std::size_t k = 0; k + 2 < m.indices.size(); k += 3)
    {
        next[root(m.indices[k + 1])] = root(m.indices[k]);
        next[root(m.indices[k + 2])] = root(m.indices[k]);
    }
    std::vector<Vec3> longest(next.size());
    for (std::size_t k = 0; k + 2 < m.indices.size(); k += 3)
    {
        const Vec3 side = BoardSide(m.vertices[m.indices[k]].position, m.vertices[m.indices[k + 1]].position, m.vertices[m.indices[k + 2]].position);
        Vec3& best = longest[root(m.indices[k])];
        best = tri::Dot(side, side) > tri::Dot(best, best) ? side : best;
    }
    std::vector<Vec3> boards(next.size());
    for (std::uint32_t i = 0; i < next.size(); ++i)
    {
        boards[i] = longest[root(i)];
    }
    return boards;
}

inline scene::Paint TownData::FacePaint(scene::Paint kind, float low, float high)
{
    using scene::Paint;
    constexpr float kFloor = 0.9f; // a stone that looks up by more than this is a floor, flat in its colour and worn smooth
    if ((kind == Paint::Stone || kind == Paint::Floor) && high > kFloor)
    {
        return Paint::Floor;
    }
    // the upright edge of a roof shows the ends of the tiles, the underside nothing
    const bool plain = kind == Paint::Floor || (kind == Paint::Roof && (low <= -0.1f || high >= kFlatRoof));
    return plain ? Paint::None : kind;
}

inline void TownData::GivePaint(BatchVertex& v, scene::Paint kind, const Vec3& board, bool indoors)
{
    using scene::Paint;
    Vec3 grain{0.68f, 0.27f, 0.68f}; // the sweep of a brush, slanting by about 22 degrees on a wall along either axis of the map
    if (kind == Paint::Roof || (kind == Paint::Rock && v.normal[0] * v.normal[0] + v.normal[2] * v.normal[2] > 1.0e-6f))
    {
        grain = {-v.normal[2], 0.0f, v.normal[0]}; // level, at a right angle to the fall
    }
    else if (kind == Paint::Wood || kind == Paint::Boards || kind == Paint::Enamel || kind == Paint::Colour)
    {
        grain = board;
    }
    const float length = std::sqrt(tri::Dot(grain, grain));
    if (kind == Paint::None || !(length > 1.0e-6f))
    {
        return;
    }
    const float turn = grain.y < 0.0f ? -1.0f : 1.0f; // it never falls, so the shader finds its y from the other two
    v.params[0] = scene::PaintCode(kind, indoors);
    v.params[1] = turn * grain.x / length;
    v.params[2] = turn * grain.z / length;
}

inline void TownData::AddSide(BatchMesh& mesh, const Polygon& p, const Vec3& n, bool forward, const BatchVertex& look,
                              const std::vector<Vec3>* smooth) const
{
    const std::uint32_t first = static_cast<std::uint32_t>(mesh.vertices.size());
    for (int k = 0; k < p.count; ++k)
    {
        const Vec3& q = vertices[p.first + static_cast<std::uint32_t>(k)];
        BatchVertex v = look;
        v.position[0] = q.x;
        v.position[1] = q.y;
        v.position[2] = q.z;
        const Vec3 vn = smooth != nullptr ? (*smooth)[p.first + static_cast<std::uint32_t>(k)] : n;
        v.normal[0] = vn.x;
        v.normal[1] = vn.y;
        v.normal[2] = vn.z;
        mesh.vertices.push_back(v);
    }
    for (std::uint32_t k = 1; k + 1 < p.count; ++k)
    {
        mesh.indices.push_back(first);
        mesh.indices.push_back(first + (forward ? k : k + 1u));
        mesh.indices.push_back(first + (forward ? k + 1u : k));
    }
}

inline Vec3 TownData::FanNormal(const Polygon& p) const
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

inline const std::vector<Vec3>& TownData::SmoothNormals() const
{
    if (!m_smooth.empty() || vertices.empty())
    {
        return m_smooth;
    }
    m_smooth.assign(vertices.size(), Vec3{0.0f, 1.0f, 0.0f});
    struct Face
    {
        Vec3 n;       // unit; of the ground, facing up
        float area2;  // twice the area
    };
    std::unordered_map<std::uint64_t, std::vector<Face>> at;
    std::vector<Face> faces(polygons.size());
    for (std::size_t i = 0; i < polygons.size(); ++i)
    {
        const Polygon& p = polygons[i];
        if (p.kind != Kind::Terrain && p.kind != Kind::Shell)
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
        if (n.y < 0.0f && p.kind == Kind::Terrain)
        {
            n = {-n.x, -n.y, -n.z};
        }
        faces[i] = {n, len};
        for (int k = 0; k < p.count; ++k)
        {
            at[PlaceKey(vertices[p.first + static_cast<std::uint32_t>(k)])].push_back(faces[i]);
        }
    }
    const float cosGround = std::cos(kCreaseDegrees * 3.14159265f / 180.0f);
    const float cosShell = std::cos(kShellCrease * 3.14159265f / 180.0f);
    for (std::size_t i = 0; i < polygons.size(); ++i)
    {
        const Polygon& p = polygons[i];
        if (!(faces[i].area2 > 0.0f))
        {
            continue;
        }
        const float cosCrease = p.kind == Kind::Shell ? cosShell : cosGround;
        for (int k = 0; k < p.count; ++k)
        {
            const std::uint32_t vi = p.first + static_cast<std::uint32_t>(k);
            Vec3 sum{0.0f, 0.0f, 0.0f};
            for (const Face& f : at[PlaceKey(vertices[vi])])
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

inline constexpr float kRoomWindowLow = 0.6f;  ///< metres: the glass of a room's window is taller than this ...
inline constexpr float kRoomWindowWide = 0.55f; ///< ... and wider than this

inline void TownData::AddArt(BatchMesh& mesh, const ArtMesh& m, int window) const
{
    const Material& mat = materials[m.material];
    float params[4] = {0.0f, 0.04f, 8.0f, mat.shinesA ? 0.9f : 0.0f};
    if (IsGlass(mat)) // a window (the map tool writes one art mesh a window): the glass code, its draw in the place of the shine
    {
        params[0] = scene::kMatGlass;
        params[1] = scene::WindowDraw(scene::kFirstWindow + window);
    }
    // a window of a house whose rooms are not entered has its curtain drawn (the windows of the others have no glass): its glass knows how high in the
    // window it lies. A pane over a door is lower, a slit of a tower narrower; they have none, nor has the glass that glows of its own in the storm night
    float sill = 0.0f, head = 0.0f, wide = 0.0f;
    if (IsGlass(mat) && !mat.shinesB && !m.vertices.empty())
    {
        Vec3 lo = m.vertices.front().position, hi = lo;
        for (const ArtVertex& a : m.vertices)
        {
            lo = {std::min(lo.x, a.position.x), std::min(lo.y, a.position.y), std::min(lo.z, a.position.z)};
            hi = {std::max(hi.x, a.position.x), std::max(hi.y, a.position.y), std::max(hi.z, a.position.z)};
        }
        sill = lo.y;
        head = hi.y;
        wide = std::max(hi.x - lo.x, hi.z - lo.z);
    }
    const bool room = head - sill > kRoomWindowLow && wide > kRoomWindowWide;
    const BatchVertex look = LookOf(mat, Painted(mat.name), params);
    const bool mapped = (m.flags & ArtMesh::kMapped) != 0;
    const int sides = (m.flags & ArtMesh::kBothSides) != 0 ? 2 : 1;
    const scene::Paint paint = PaintOf(mat);
    const std::vector<Vec3> boards = paint == scene::Paint::Wood || paint == scene::Paint::Boards || paint == scene::Paint::Enamel || paint == scene::Paint::Colour ? Boards(m) : std::vector<Vec3>(m.vertices.size());
    bool pitched = false; // it has a slope that sheds rain: a flower pot of the same clay has none, and so no tiles
    for (std::size_t k = 0; paint == scene::Paint::Roof && k + 2 < m.indices.size(); k += 3)
    {
        pitched = pitched || Pitched(m.vertices[m.indices[k]].normal.y);
    }
    const auto paintOf = [&](std::size_t k, float turn) // of the triangle at index k, seen from the side `turn`
    {
        const Vec3& a = m.vertices[m.indices[k]].normal;
        const Vec3& b = m.vertices[m.indices[k + 1]].normal;
        const Vec3& c = m.vertices[m.indices[k + 2]].normal;
        const bool bent = std::min(tri::Dot(a, b), tri::Dot(a, c)) < 0.999f; // shaded round (the copper dome): it has no eave, so no courses of tiles
        const auto [low, high] = std::minmax({a.y * turn, b.y * turn, c.y * turn});
        return paint == scene::Paint::Roof && (bent || !pitched) ? scene::Paint::None : FacePaint(paint, low, high);
    };
    for (int side = 0; side < sides; ++side)
    {
        const float turn = side == 0 ? 1.0f : -1.0f;
        // the shader blends the three codes of a triangle, so all three are one: a corner that a painted and a plain triangle share is made twice
        constexpr std::uint32_t kNone = 0xFFFFFFFFu;
        std::vector<std::uint32_t> made[4]; // by painted or not, in a room or not
        std::fill(std::begin(made), std::end(made), std::vector<std::uint32_t>(m.vertices.size(), kNone));
        const auto corner = [&](std::uint32_t i, scene::Paint kind, bool indoors)
        {
            std::uint32_t& at = made[(kind == paint ? 1 : 0) + (indoors ? 2 : 0)][i];
            if (at != kNone)
            {
                return at;
            }
            at = static_cast<std::uint32_t>(mesh.vertices.size());
            const ArtVertex& a = m.vertices[i];
            BatchVertex v = look;
            v.position[0] = a.position.x;
            v.position[1] = a.position.y;
            v.position[2] = a.position.z;
            if (room)
            {
                v.params[0] = scene::GlassCode((a.position.y - sill) / (head - sill));
            }
            v.normal[0] = a.normal.x * turn;
            v.normal[1] = a.normal.y * turn;
            v.normal[2] = a.normal.z * turn;
            GivePaint(v, kind, boards[i], indoors);
            if (mapped)
            {
                v.uv[0] = a.uv[0];
                v.uv[1] = a.uv[1];
            }
            mesh.vertices.push_back(v);
            return at;
        };
        for (std::size_t k = 0; k + 2 < m.indices.size(); k += 3)
        {
            const scene::Paint kind = paintOf(k, turn);
            const Vec3& a = m.vertices[m.indices[k]].position;
            const Vec3& b = m.vertices[m.indices[k + 1]].position;
            const Vec3& c = m.vertices[m.indices[k + 2]].position;
            const bool indoors = Indoors({(a.x + b.x + c.x) / 3.0f, (a.y + b.y + c.y) / 3.0f, (a.z + b.z + c.z) / 3.0f});
            const std::uint32_t from = corner(m.indices[k], kind, indoors);
            const std::uint32_t second = corner(m.indices[k + 1], kind, indoors);
            const std::uint32_t third = corner(m.indices[k + 2], kind, indoors);
            mesh.indices.push_back(from);
            mesh.indices.push_back(side == 0 ? second : third);
            mesh.indices.push_back(side == 0 ? third : second);
        }
    }
    ++mesh.objects;
}

inline const Afloat* TownData::BoatAt(float x, float z) const
{
    constexpr float kReach = 7.5f; // UNITS: metres: no point of a boat lies farther from its middle (tests/test_town.cpp)
    for (const Afloat& boat : afloat)
    {
        if (std::hypot(boat.x - x, boat.z - z) > kReach)
        {
            continue;
        }
        for (std::uint32_t i = boat.first; i < boat.first + boat.count; ++i)
        {
            const Polygon& p = polygons[i];
            const Vec3* v = &vertices[p.first];
            // seen from above: inside, when (x, z) lies on one side of every edge
            int left = 0;
            int right = 0;
            for (int k = 0; k < p.count; ++k)
            {
                const Vec3& a = v[k];
                const Vec3& b = v[(k + 1) % p.count];
                const float side = (b.x - a.x) * (z - a.z) - (b.z - a.z) * (x - a.x);
                left += side > 0.0f ? 1 : 0;
                right += side < 0.0f ? 1 : 0;
            }
            if (left + right > 0 && (left == 0 || right == 0))
            {
                return &boat;
            }
        }
    }
    return nullptr;
}

inline void TownData::AddPolygon(BatchMesh& mesh, const Polygon& p) const
{
    const Material& m = materials[p.material];
    // its own colour (a = 0: no stone tint; a = 1: painted by hand, see Painted); a shining material glows
    float params[4] = {0.0f, 0.04f, 8.0f, m.shinesA ? 0.9f : 0.0f};
    if (p.kind == Kind::Terrain && ground.Valid())
    {
        params[0] = scene::kMatGround; // its colour from the map of the kinds of ground (render/GroundMap.h)
    }
    // a pane the plan draws (the lighthouse's lantern, a window not yet made by hand): it mirrors the sky and is never lit (a
    // draw of 1 is over every share)
    if (IsGlass(m))
    {
        params[0] = scene::kMatGlass;
        params[1] = 1.0f;
    }
    if (IsMasonry(m))
    {
        params[0] = scene::kMatMasonry; // params[1]: GiveWallRuns
    }
    BatchVertex look = LookOf(m, Painted(m.name), params);
    scene::Paint paint = p.kind == Kind::Terrain ? scene::Paint::None : PaintOf(m);
    const std::uint32_t at = static_cast<std::uint32_t>(&p - polygons.data());
    const Afloat* rides = nullptr;
    for (const Afloat& a : afloat)
    {
        // a boat: no polygon takes the occlusion map, so its place there says which water lifts it
        if (at >= a.first && at - a.first < a.count)
        {
            rides = &a;
            // the paint stands still in the world: it would slide over a boat that is lifted
            paint = paint == scene::Paint::Wood || paint == scene::Paint::Enamel || paint == scene::Paint::Colour ? scene::Paint::Varnish : scene::Paint::None;
        }
    }
    const auto hung = std::lower_bound(hangs.begin(), hangs.end(), at, [](const Hanging& h, std::uint32_t i) { return h.polygon < i; });
    const bool swings = hung != hangs.end() && hung->polygon == at;
    paint = swings ? scene::Paint::None : paint; // as on a boat
    const std::size_t made = mesh.vertices.size();
    Vec3 n = FanNormal(p);
    const float length = std::sqrt(tri::Dot(n, n));
    if (!(length > 1.0e-9f))
    {
        return;
    }
    n = {n.x / length, n.y / length, n.z / length};
    const Vec3 back{-n.x, -n.y, -n.z};
    if (paint == scene::Paint::Roof && !Pitched(std::fabs(n.y))) // alone, an upright face may be a pot's or a chimney's
    {
        paint = scene::Paint::None;
    }
    Vec3 board{};
    for (std::uint32_t k = 1; k + 1 < p.count; ++k)
    {
        const Vec3 side = BoardSide(vertices[p.first], vertices[p.first + k], vertices[p.first + k + 1]);
        board = tri::Dot(side, side) > tri::Dot(board, board) ? side : board;
    }
    if (p.kind == Kind::Terrain) // the ground is seen from above only: the side that faces up
    {
        if (n.y >= 0.0f)
        {
            AddSide(mesh, p, n, true, look, &SmoothNormals());
        }
        else
        {
            AddSide(mesh, p, back, false, look);
        }
    }
    else if (p.kind == Kind::Shell) // its outer side; no painted grain, which a round thing has no one side for
    {
        AddSide(mesh, p, n, true, look, &SmoothNormals());
    }
    else // both sides: the polygons have no fixed winding
    {
        Vec3 middle{0.0f, 0.0f, 0.0f};
        for (int k = 0; k < p.count; ++k)
        {
            const Vec3& q = vertices[p.first + static_cast<std::uint32_t>(k)];
            middle = {middle.x + q.x / p.count, middle.y + q.y / p.count, middle.z + q.z / p.count};
        }
        const bool indoors = Indoors(middle);
        const auto painted = [&](const Vec3& normal)
        {
            BatchVertex v = look;
            v.normal[0] = normal.x;
            v.normal[1] = normal.y;
            v.normal[2] = normal.z;
            GivePaint(v, FacePaint(paint, normal.y, normal.y), board, indoors);
            return v;
        };
        AddSide(mesh, p, n, true, painted(n));
        AddSide(mesh, p, back, false, painted(back));
    }
    for (std::size_t i = made; rides != nullptr && i < mesh.vertices.size(); ++i)
    {
        BatchVertex& v = mesh.vertices[i];
        v.uv[0] = RideAt(rides->x, rides->ShareAt(v.position[0], v.position[2]));
        v.uv[1] = rides->z;
    }
    for (std::size_t i = made; swings && i < mesh.vertices.size(); ++i) // three corners a side
    {
        mesh.vertices[i].uv[0] = kHangsFrom * static_cast<float>(hung->kind) + hung->free[(i - made) % 3];
        mesh.vertices[i].uv[1] = hung->way;
    }
    ++mesh.objects;
}

} // namespace dl::town
