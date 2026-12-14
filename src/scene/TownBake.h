// TownBake.h - TownData turned into triangles (scene/Town.h): the solid of a moment (BuildMesh) and the drawn
// batches (BakeLayer, BakeWater): both sides of each polygon, the smooth normals of the ground, the painted
// materials and the art meshes. Part of scene/Town.h, which includes it at its end; the doc comments are on the
// declarations in the class.
#pragma once

#include "scene/Town.h"

#include <cmath>
#include <string>
#include <unordered_map>
#include <vector>

namespace dl::town
{

inline TriMesh TownData::BuildMesh(int layer) const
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

inline bool TownData::Painted(const std::string& name)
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

inline BatchMesh TownData::BakeLayer(int layer) const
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

inline BatchMesh TownData::BakeWater(int layer) const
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

inline void TownData::AddSide(BatchMesh& mesh, const Polygon& p, const Vec3& n, bool forward, const float colour[4],
                              const float params[4], const std::vector<Vec3>* smooth) const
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

inline void TownData::AddArt(BatchMesh& mesh, const ArtMesh& m, int layer) const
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

inline void TownData::AddPolygon(BatchMesh& mesh, const Polygon& p, int layer, bool water) const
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
    else if (m.name.rfind("rock", 0) == 0)
    {
        params[0] = scene::kMatRock; // the beds of the cliffs: drawn as rock (shaders/ground.hlsli RockAlbedo)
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

} // namespace dl::town
