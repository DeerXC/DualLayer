// Figure.h - the tools that make a figure out of triangles: tubes and ellipsoids that are closed, and sheets of cloth
// that have two faces and an edge (docs/DESIGN.md 6.7, 6.10).
// Why:      the traveller is one mesh of a few thousand triangles and not a heap of boxes and balls: its cape, its hood
//           and its limbs are smooth surfaces and read as one thing, with the silhouette that the ink lines of the look
//           (6.10) are drawn from. The mesh is made on the CPU every frame from a pose (scene/Avatar.h) and given to
//           the renderer as a few batches, one for each material (render/Models.h, SetFigure).
// Rules:    the rules of render/MeshData.h hold for every batch: left-handed, +Y up, a triangle is clockwise seen from
//           outside and every vertex carries the unit normal of the surface, pointing outwards. A closed shape is
//           turned outwards by `Finish` whatever the order of its rings; a sheet is turned by the normals that its
//           maker gives.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_figure.cpp).
// UNITS:    metres. Space: left-handed, +Y up.
#pragma once

#include "scene/Camera.h" // Vec3

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace dl::figure
{

/// The vertex of the renderer (render/MeshData.h, MeshVertex): a place and the unit normal there.
struct Vertex
{
    float p[3];
    float n[3];
};
static_assert(sizeof(Vertex) == 24, "the renderer copies these as MeshVertex (24 bytes)");

/// The triangles of one material.
struct Batch
{
    std::vector<Vertex> v;
    std::vector<std::uint32_t> i;

    void Clear()
    {
        v.clear();
        i.clear();
    }
    std::size_t Triangles() const
    {
        return i.size() / 3;
    }
};

// ---- vectors (named functions: an operator in this namespace would not be found from the code that uses them)
inline Vec3 Add(const Vec3& a, const Vec3& b)
{
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}
inline Vec3 Sub(const Vec3& a, const Vec3& b)
{
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}
inline Vec3 Mul(const Vec3& a, float s)
{
    return {a.x * s, a.y * s, a.z * s};
}
inline float Dot(const Vec3& a, const Vec3& b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z;
}
inline Vec3 Cross(const Vec3& a, const Vec3& b)
{
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline float Length(const Vec3& a)
{
    return std::sqrt(Dot(a, a));
}
inline Vec3 Normalize(const Vec3& a, const Vec3& fallback = {0.0f, 1.0f, 0.0f})
{
    const float l = Length(a);
    return l > 1.0e-9f ? Mul(a, 1.0f / l) : fallback;
}
inline Vec3 Lerp(const Vec3& a, const Vec3& b, float t)
{
    return {a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t};
}
/// `a` turned about the Y axis through the origin by `angle` (+: from +Z toward +X, the way the figure turns right).
inline Vec3 TurnY(const Vec3& a, float angle)
{
    const float s = std::sin(angle);
    const float c = std::cos(angle);
    return {c * a.x + s * a.z, a.y, -s * a.x + c * a.z};
}
/// `a` turned about the Z axis through the origin by `angle` (+: from +Y toward +X: the top goes to the right).
inline Vec3 TurnZ(const Vec3& a, float angle)
{
    const float s = std::sin(angle);
    const float c = std::cos(angle);
    return {c * a.x + s * a.y, -s * a.x + c * a.y, a.z};
}
/// `a` turned about the X axis through the origin by `angle` (+: from +Y toward +Z: the top goes forward).
inline Vec3 TurnX(const Vec3& a, float angle)
{
    const float s = std::sin(angle);
    const float c = std::cos(angle);
    return {a.x, c * a.y - s * a.z, s * a.y + c * a.z};
}

/// Where a primitive begins in a batch.
struct Mark
{
    std::size_t v0 = 0;
    std::size_t i0 = 0;
};
inline Mark Begin(const Batch& b)
{
    return {b.v.size(), b.i.size()};
}

inline void AddTriangle(Batch& b, std::uint32_t x, std::uint32_t y, std::uint32_t z)
{
    b.i.push_back(x);
    b.i.push_back(y);
    b.i.push_back(z);
}

/// How `Finish` knows which way is out.
enum class Inside
{
    Centroid,    ///< a closed shape: out is away from the middle of its vertices
    VerticalAxis ///< a shape round a standing axis through `ref`: out is away from that axis
};

/// Makes the primitive that was added since `m` ready: smooth normals (the faces' normals, weighted by their area,
/// summed at each vertex) and a winding that points them outwards.
inline void Finish(Batch& b, Mark m, Inside mode = Inside::Centroid, const Vec3& ref = {})
{
    const std::size_t n = b.v.size();
    if (n <= m.v0)
    {
        return;
    }
    std::vector<Vec3> sum(n - m.v0);
    Vec3 centre{0.0f, 0.0f, 0.0f};
    for (std::size_t k = m.v0; k < n; ++k)
    {
        centre = Add(centre, {b.v[k].p[0], b.v[k].p[1], b.v[k].p[2]});
    }
    centre = Mul(centre, 1.0f / static_cast<float>(n - m.v0));
    for (std::size_t t = m.i0; t + 2 < b.i.size(); t += 3)
    {
        const Vertex& a = b.v[b.i[t]];
        const Vertex& c = b.v[b.i[t + 1]];
        const Vertex& d = b.v[b.i[t + 2]];
        const Vec3 pa{a.p[0], a.p[1], a.p[2]};
        const Vec3 pc{c.p[0], c.p[1], c.p[2]};
        const Vec3 pd{d.p[0], d.p[1], d.p[2]};
        const Vec3 f = Cross(Sub(pc, pa), Sub(pd, pa));
        for (int k = 0; k < 3; ++k)
        {
            const std::size_t at = b.i[t + static_cast<std::size_t>(k)] - m.v0;
            sum[at] = Add(sum[at], f);
        }
    }
    float outward = 0.0f;
    for (std::size_t k = m.v0; k < n; ++k)
    {
        const Vec3 p{b.v[k].p[0], b.v[k].p[1], b.v[k].p[2]};
        const Vec3 from = mode == Inside::Centroid ? Sub(p, centre) : Vec3{p.x - ref.x, 0.0f, p.z - ref.z};
        outward += Dot(sum[k - m.v0], from);
    }
    const bool flip = outward < 0.0f;
    if (flip)
    {
        for (std::size_t t = m.i0; t + 2 < b.i.size(); t += 3)
        {
            std::swap(b.i[t + 1], b.i[t + 2]);
        }
    }
    for (std::size_t k = m.v0; k < n; ++k)
    {
        Vec3 nv = Normalize(sum[k - m.v0]);
        if (flip)
        {
            nv = Mul(nv, -1.0f);
        }
        b.v[k].n[0] = nv.x;
        b.v[k].n[1] = nv.y;
        b.v[k].n[2] = nv.z;
    }
}

inline std::uint32_t AddVertex(Batch& b, const Vec3& p, const Vec3& n = {0.0f, 1.0f, 0.0f})
{
    b.v.push_back({{p.x, p.y, p.z}, {n.x, n.y, n.z}});
    return static_cast<std::uint32_t>(b.v.size() - 1);
}

/// The most rings that a swept shape may have.
inline constexpr int kMaxRings = 48;

/// One ring of a swept shape: its middle `c`, two unit axes `u` and `w` in its plane and the two radii. A ring of
/// radius 0 is a point (the end of a closed shape).
struct Ring
{
    Vec3 c;
    Vec3 u;
    Vec3 w;
    float a;
    float b;
};

/// A closed shape through `n` rings with `segs` points round each (3 or more): a tube, a capsule, an ellipsoid. The
/// rings must keep their order and their axes' handedness (the frames of `Frame` do).
inline void Sweep(Batch& out, const Ring* rings, int n, int segs)
{
    if (rings == nullptr || n < 2 || n > kMaxRings || segs < 3)
    {
        return;
    }
    const Mark m = Begin(out);
    std::array<std::uint32_t, kMaxRings> first{};
    std::array<bool, kMaxRings> single{};
    for (int k = 0; k < n; ++k)
    {
        const Ring& r = rings[k];
        const std::size_t at = static_cast<std::size_t>(k);
        single[at] = r.a < 1.0e-5f && r.b < 1.0e-5f;
        first[at] = static_cast<std::uint32_t>(out.v.size());
        if (single[at])
        {
            AddVertex(out, r.c);
            continue;
        }
        for (int s = 0; s < segs; ++s)
        {
            const float t = 6.2831853f * static_cast<float>(s) / static_cast<float>(segs);
            AddVertex(out, Add(r.c, Add(Mul(r.u, r.a * std::cos(t)), Mul(r.w, r.b * std::sin(t)))));
        }
    }
    const std::uint32_t sg = static_cast<std::uint32_t>(segs);
    for (int k = 0; k + 1 < n; ++k)
    {
        const std::size_t at = static_cast<std::size_t>(k);
        for (std::uint32_t s = 0; s < sg; ++s)
        {
            const std::uint32_t s1 = (s + 1) % sg;
            if (single[at] && single[at + 1])
            {
                continue;
            }
            if (single[at])
            {
                AddTriangle(out, first[at], first[at + 1] + s, first[at + 1] + s1);
            }
            else if (single[at + 1])
            {
                AddTriangle(out, first[at] + s, first[at + 1], first[at] + s1);
            }
            else
            {
                AddTriangle(out, first[at] + s, first[at + 1] + s, first[at + 1] + s1);
                AddTriangle(out, first[at] + s, first[at + 1] + s1, first[at] + s1);
            }
        }
    }
    Finish(out, m);
}

/// Two unit axes at right angles to `axis` (for a straight shape): u is as near to `hint` as it can be.
inline void Axes(const Vec3& axis, const Vec3& hint, Vec3& u, Vec3& w)
{
    Vec3 h = hint;
    if (std::fabs(Dot(h, axis)) > 0.95f)
    {
        h = std::fabs(axis.x) < 0.9f ? Vec3{1.0f, 0.0f, 0.0f} : Vec3{0.0f, 0.0f, 1.0f};
    }
    u = Normalize(Sub(h, Mul(axis, Dot(h, axis))));
    w = Cross(axis, u);
}

/// An ellipsoid: middle `c`, half-length `half` along `axis`, radii `ra` along `u` and `rb` along `w` (the axes come
/// from `hint` for u). `rings` steps from pole to pole.
inline void Ellipsoid(Batch& out, const Vec3& c, const Vec3& axis, const Vec3& hint, float half, float ra, float rb,
                      int segs = 12, int rings = 8)
{
    const Vec3 ax = Normalize(axis);
    Vec3 u{};
    Vec3 w{};
    Axes(ax, hint, u, w);
    rings = std::clamp(rings, 2, kMaxRings - 1);
    std::array<Ring, kMaxRings> list{};
    for (int k = 0; k <= rings; ++k)
    {
        const float t = 3.14159265f * static_cast<float>(k) / static_cast<float>(rings);
        const float s = std::sin(t);
        list[static_cast<std::size_t>(k)] =
            Ring{Add(c, Mul(ax, -half * std::cos(t))), u, w, k == 0 || k == rings ? 0.0f : ra * s,
                 k == 0 || k == rings ? 0.0f : rb * s};
    }
    Sweep(out, list.data(), rings + 1, segs);
}

/// A capsule (a tube with a round end at each side): from `p0` (radius r0) to `p1` (radius r1). The ends are
/// half-ellipsoids that are `cap` long along the axis (a ball when it is the radius).
inline void Capsule(Batch& out, const Vec3& p0, const Vec3& p1, float r0, float r1, int segs = 10, int capRings = 3,
                    const Vec3& hint = {1.0f, 0.0f, 0.0f})
{
    const Vec3 d = Sub(p1, p0);
    const float length = Length(d);
    if (length < 1.0e-6f)
    {
        return;
    }
    const Vec3 ax = Mul(d, 1.0f / length);
    Vec3 u{};
    Vec3 w{};
    Axes(ax, hint, u, w);
    capRings = std::clamp(capRings, 1, 10);
    std::array<Ring, kMaxRings> list{};
    int count = 0;
    for (int k = 0; k <= capRings; ++k) // the end at p0: from the pole to the equator
    {
        const float t = 1.5707963f * static_cast<float>(k) / static_cast<float>(capRings);
        const float rr = k == 0 ? 0.0f : r0 * std::sin(t);
        list[static_cast<std::size_t>(count++)] = Ring{Add(p0, Mul(ax, -r0 * std::cos(t))), u, w, rr, rr};
    }
    {
        const float rm = 0.5f * (r0 + r1);
        // a middle ring: the taper bends there
        list[static_cast<std::size_t>(count++)] = Ring{Lerp(p0, p1, 0.5f), u, w, rm, rm};
    }
    for (int k = capRings; k >= 0; --k) // the end at p1: from the equator to the pole
    {
        const float t = 1.5707963f * static_cast<float>(k) / static_cast<float>(capRings);
        const float rr = k == 0 ? 0.0f : r1 * std::sin(t);
        list[static_cast<std::size_t>(count++)] = Ring{Add(p1, Mul(ax, r1 * std::cos(t))), u, w, rr, rr};
    }
    Sweep(out, list.data(), count, segs);
}

/// A grid of points (rows x columns) with a normal at each: a piece of cloth. Row r runs along the hang, column c
/// across.
struct Grid
{
    int rows = 0; ///< points down
    int cols = 0; ///< points across
    std::vector<Vec3> p;
    std::vector<Vec3> n; ///< unit normals, outwards (toward the face that is seen from outside)

    void Resize(int r, int c)
    {
        rows = r;
        cols = c;
        p.assign(static_cast<std::size_t>(r) * static_cast<std::size_t>(c), Vec3{});
        n.assign(static_cast<std::size_t>(r) * static_cast<std::size_t>(c), Vec3{0.0f, 1.0f, 0.0f});
    }
    std::size_t At(int r, int c) const
    {
        return static_cast<std::size_t>(r) * static_cast<std::size_t>(cols) + static_cast<std::size_t>(c);
    }
};

/// Normals of a grid from its points (the faces round each point), turned to point away from the standing axis through
/// `axis`: for a cloak or a hood.
inline void GridNormals(Grid& g, const Vec3& axis)
{
    for (int r = 0; r < g.rows; ++r)
    {
        for (int c = 0; c < g.cols; ++c)
        {
            const Vec3& here = g.p[g.At(r, c)];
            const Vec3& down = g.p[g.At(std::min(r + 1, g.rows - 1), c)];
            const Vec3& up = g.p[g.At(std::max(r - 1, 0), c)];
            const Vec3& right = g.p[g.At(r, std::min(c + 1, g.cols - 1))];
            const Vec3& left = g.p[g.At(r, std::max(c - 1, 0))];
            Vec3 nv = Cross(Sub(down, up), Sub(right, left));
            const Vec3 away{here.x - axis.x, 0.0f, here.z - axis.z};
            if (Dot(nv, away) < 0.0f)
            {
                nv = Mul(nv, -1.0f);
            }
            g.n[g.At(r, c)] = Normalize(nv, Normalize(away));
        }
    }
}

/// A sheet of cloth of the thickness `thick`: its outer face into `outer`, its inner face into `inner`, and the rims
/// that are asked for (left column, right column, top row, bottom row) into `edge`. The faces are the grid pushed along
/// its normals by half the thickness each way.
inline void AddSheet(Batch& outer, Batch& inner, Batch& edge, const Grid& g, float thick, bool left, bool right,
                     bool top, bool bottom)
{
    if (g.rows < 2 || g.cols < 2)
    {
        return;
    }
    const float h = 0.5f * thick;
    const std::uint32_t o0 = static_cast<std::uint32_t>(outer.v.size());
    const std::uint32_t i0 = static_cast<std::uint32_t>(inner.v.size());
    for (std::size_t k = 0; k < g.p.size(); ++k)
    {
        AddVertex(outer, Add(g.p[k], Mul(g.n[k], h)), g.n[k]);
        AddVertex(inner, Sub(g.p[k], Mul(g.n[k], h)), Mul(g.n[k], -1.0f));
    }
    // which way is the first quad wound: so that its face normal agrees with the grid's normal
    float agree = 0.0f;
    for (int r = 0; r + 1 < g.rows; ++r)
    {
        for (int c = 0; c + 1 < g.cols; ++c)
        {
            const Vec3& a = g.p[g.At(r, c)];
            const Vec3 f = Cross(Sub(g.p[g.At(r + 1, c)], a), Sub(g.p[g.At(r + 1, c + 1)], a));
            agree += Dot(f, g.n[g.At(r, c)]);
        }
    }
    const bool flip = agree < 0.0f;
    for (int r = 0; r + 1 < g.rows; ++r)
    {
        for (int c = 0; c + 1 < g.cols; ++c)
        {
            const std::uint32_t a = static_cast<std::uint32_t>(g.At(r, c));
            const std::uint32_t b = static_cast<std::uint32_t>(g.At(r + 1, c));
            const std::uint32_t d = static_cast<std::uint32_t>(g.At(r + 1, c + 1));
            const std::uint32_t e = static_cast<std::uint32_t>(g.At(r, c + 1));
            if (!flip)
            {
                AddTriangle(outer, o0 + a, o0 + b, o0 + d);
                AddTriangle(outer, o0 + a, o0 + d, o0 + e);
                AddTriangle(inner, i0 + a, i0 + d, i0 + b);
                AddTriangle(inner, i0 + a, i0 + e, i0 + d);
            }
            else
            {
                AddTriangle(outer, o0 + a, o0 + d, o0 + b);
                AddTriangle(outer, o0 + a, o0 + e, o0 + d);
                AddTriangle(inner, i0 + a, i0 + b, i0 + d);
                AddTriangle(inner, i0 + a, i0 + d, i0 + e);
            }
        }
    }
    // a rim between the two faces along a line of points: a flat strip with its own normal (a hard edge); `away` points
    // out of the sheet, from its middle toward the rim
    const auto rim = [&](const std::vector<std::size_t>& line, const std::vector<std::size_t>& next)
    {
        for (std::size_t k = 0; k + 1 < line.size(); ++k)
        {
            const Vec3 a = Add(g.p[line[k]], Mul(g.n[line[k]], h));
            const Vec3 b = Sub(g.p[line[k]], Mul(g.n[line[k]], h));
            const Vec3 c = Sub(g.p[line[k + 1]], Mul(g.n[line[k + 1]], h));
            const Vec3 d = Add(g.p[line[k + 1]], Mul(g.n[line[k + 1]], h));
            const Vec3 away = Sub(g.p[line[k]], g.p[next[k]]);
            Vec3 f = Cross(Sub(b, a), Sub(c, a));
            const bool turn = Dot(f, away) < 0.0f;
            f = Normalize(turn ? Mul(f, -1.0f) : f);
            const std::uint32_t q0 = AddVertex(edge, a, f);
            const std::uint32_t q1 = AddVertex(edge, b, f);
            const std::uint32_t q2 = AddVertex(edge, c, f);
            const std::uint32_t q3 = AddVertex(edge, d, f);
            if (!turn)
            {
                AddTriangle(edge, q0, q1, q2);
                AddTriangle(edge, q0, q2, q3);
            }
            else
            {
                AddTriangle(edge, q0, q2, q1);
                AddTriangle(edge, q0, q3, q2);
            }
        }
    };
    const auto column = [&](int c, int inward)
    {
        std::vector<std::size_t> line;
        std::vector<std::size_t> next;
        for (int r = 0; r < g.rows; ++r)
        {
            line.push_back(g.At(r, c));
            next.push_back(g.At(r, c + inward));
        }
        rim(line, next);
    };
    const auto row = [&](int r, int inward)
    {
        std::vector<std::size_t> line;
        std::vector<std::size_t> next;
        for (int c = 0; c < g.cols; ++c)
        {
            line.push_back(g.At(r, c));
            next.push_back(g.At(r + inward, c));
        }
        rim(line, next);
    };
    if (left)
    {
        column(0, 1);
    }
    if (right)
    {
        column(g.cols - 1, -1);
    }
    if (top)
    {
        row(0, 1);
    }
    if (bottom)
    {
        row(g.rows - 1, -1);
    }
}

} // namespace dl::figure
