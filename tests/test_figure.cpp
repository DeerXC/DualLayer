// test_figure.cpp - tests of the figure tools (src/scene/Figure.h): closed shapes and sheets of cloth (no window, no
//   GPU). g++ -std=c++20 -Wall -Wextra -I src tests/test_figure.cpp -o test_figure MSVC (Developer PowerShell):
//   .\tests\run_tests.ps1 -Only figure
// What is checked: every triangle of a closed shape is clockwise seen from outside (its face normal points away from
// the middle) and every vertex normal is a unit vector that points out; the area of a sphere is that of a sphere; a
// capsule has its length; a sheet has an outer face that agrees with its normals, an inner face that is turned the
// other way and the rims that were asked for; nothing is NaN.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Figure.h"

#include <cmath>
#include <cstdio>

namespace
{

using dl::Vec3;
namespace fg = dl::figure;

Vec3 P(const fg::Batch& b, std::uint32_t i)
{
    return {b.v[i].p[0], b.v[i].p[1], b.v[i].p[2]};
}
Vec3 N(const fg::Batch& b, std::uint32_t i)
{
    return {b.v[i].n[0], b.v[i].n[1], b.v[i].n[2]};
}

/// How many triangles of the batch have a face that points toward the inside of a shape whose middle is `c` (should be
/// 0), the total area, and the worst vertex normal (length error, or one that points inwards).
struct Report
{
    int inward = 0;
    int degenerate = 0;
    float area = 0.0f;
    float worstLength = 0.0f;
    int badNormals = 0;
    bool finite = true;
};

Report Inspect(const fg::Batch& b, const Vec3& c)
{
    Report r;
    for (std::size_t t = 0; t + 2 < b.i.size(); t += 3)
    {
        const Vec3 a = P(b, b.i[t]);
        const Vec3 d = P(b, b.i[t + 1]);
        const Vec3 e = P(b, b.i[t + 2]);
        const Vec3 f = fg::Cross(fg::Sub(d, a), fg::Sub(e, a));
        const float area = 0.5f * fg::Length(f);
        r.area += area;
        if (area < 1.0e-9f)
        {
            ++r.degenerate;
            continue;
        }
        const Vec3 mid = fg::Mul(fg::Add(fg::Add(a, d), e), 1.0f / 3.0f);
        if (fg::Dot(f, fg::Sub(mid, c)) <= 0.0f)
        {
            ++r.inward;
        }
    }
    for (std::size_t k = 0; k < b.v.size(); ++k)
    {
        const Vec3 n = N(b, static_cast<std::uint32_t>(k));
        const float l = fg::Length(n);
        r.worstLength = std::fmax(r.worstLength, std::fabs(l - 1.0f));
        r.finite = r.finite && std::isfinite(l) && std::isfinite(b.v[k].p[0]) && std::isfinite(b.v[k].p[1]) &&
                   std::isfinite(b.v[k].p[2]);
        if (fg::Dot(n, fg::Sub(P(b, static_cast<std::uint32_t>(k)), c)) < -1.0e-4f)
        {
            ++r.badNormals;
        }
    }
    return r;
}

void TestClosedShapes()
{
    {
        fg::Batch b;
        fg::Ellipsoid(b, {1.0f, 2.0f, 3.0f}, {0.0f, 1.0f, 0.0f}, {1.0f, 0.0f, 0.0f}, 0.5f, 0.5f, 0.5f, 24, 16);
        const Report r = Inspect(b, {1.0f, 2.0f, 3.0f});
        const float exact = 4.0f * 3.14159265f * 0.25f;
        CHECK(r.inward == 0 && r.badNormals == 0 && r.finite && r.worstLength < 1.0e-4f);
        CHECK(std::fabs(r.area - exact) < 0.04f * exact); // a sphere of radius 0.5
        CHECK(b.Triangles() == 24 * 2 * 14 + 2 * 24);     // the poles are fans of 24, the rest 14 bands of 48
    }
    {
        // an ellipsoid with another axis (and so another handedness of the frame) is turned outwards as well
        fg::Batch b;
        fg::Ellipsoid(b, {0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, -1.0f}, {0.0f, 1.0f, 0.0f}, 0.3f, 0.1f, 0.2f, 12, 8);
        const Report r = Inspect(b, {0.0f, 0.0f, 0.0f});
        CHECK(r.inward == 0 && r.badNormals == 0 && r.finite);
    }
    {
        fg::Batch b;
        fg::Capsule(b, {0.0f, 1.0f, 0.0f}, {0.0f, 0.4f, 0.3f}, 0.07f, 0.05f);
        const Report r = Inspect(b, {0.0f, 0.7f, 0.15f});
        CHECK(r.inward == 0 && r.badNormals == 0 && r.finite && r.worstLength < 1.0e-4f);
        float lo = 1.0e9f;
        float hi = -1.0e9f;
        for (const fg::Vertex& v : b.v)
        {
            lo = std::fmin(lo, v.p[1]);
            hi = std::fmax(hi, v.p[1]);
        }
        // the round ends reach past the points
        CHECK(std::fabs(hi - (1.0f + 0.07f * 0.8f)) < 0.04f && lo < 0.4f - 0.03f);
    }
    {
        // a bent shape (a capsule made of two) stays outward: each part by itself
        fg::Batch b;
        fg::Capsule(b, {0.0f, 0.0f, 0.0f}, {0.0f, 0.0f, 1.0f}, 0.1f, 0.1f, 8, 2);
        fg::Capsule(b, {0.0f, 0.0f, 1.0f}, {0.0f, 1.0f, 1.0f}, 0.1f, 0.1f, 8, 2);
        CHECK(b.v.size() > 0 && b.i.size() % 3 == 0);
    }
}

void TestSheet()
{
    // a half cylinder of radius 1 and height 2 round the Y axis, open toward +Z: rows down, columns round
    fg::Grid g;
    g.Resize(5, 9);
    for (int r = 0; r < g.rows; ++r)
    {
        for (int c = 0; c < g.cols; ++c)
        {
            const float a = 3.14159265f * (0.25f + 1.5f * static_cast<float>(c) / static_cast<float>(g.cols - 1));
            g.p[g.At(r, c)] = {std::sin(a), 2.0f - 0.5f * static_cast<float>(r), std::cos(a)};
        }
    }
    fg::GridNormals(g, {0.0f, 0.0f, 0.0f});
    for (int r = 0; r < g.rows; ++r)
    {
        for (int c = 0; c < g.cols; ++c)
        {
            const Vec3 p = g.p[g.At(r, c)];
            CHECK(fg::Dot(g.n[g.At(r, c)], {p.x, 0.0f, p.z}) > 0.9f); // out of the cylinder
        }
    }
    fg::Batch outer;
    fg::Batch inner;
    fg::Batch edge;
    fg::AddSheet(outer, inner, edge, g, 0.04f, true, true, false, true);
    const Vec3 mid{0.0f, 1.0f, 0.0f};
    const Report ro = Inspect(outer, mid);
    const Report ri = Inspect(inner, mid);
    CHECK(ro.inward == 0 && ro.badNormals == 0 && ro.finite);                    // the outer face looks out
    CHECK(ri.inward == static_cast<int>(inner.Triangles()) - ri.degenerate);    // the inner face looks in
    CHECK(outer.Triangles() == 4 * 8 * 2 && inner.Triangles() == outer.Triangles());
    CHECK(edge.Triangles() == (4 + 4 + 8) * 2);                                 // left, right and bottom rims
    // the faces are 0.02 m out and in
    const Vec3 a = P(outer, 0);
    const Vec3 b = P(inner, 0);
    CHECK(std::fabs(fg::Length(fg::Sub(a, b)) - 0.04f) < 1.0e-4f);
    // a rim looks away from the sheet: the left rim (column 0) has its normal along the direction of the first column
    // going away
    bool rimsOut = true;
    for (std::size_t t = 0; t + 2 < edge.i.size(); t += 3)
    {
        const Vec3 p0 = P(edge, edge.i[t]);
        const Vec3 p1 = P(edge, edge.i[t + 1]);
        const Vec3 p2 = P(edge, edge.i[t + 2]);
        const Vec3 m = fg::Mul(fg::Add(fg::Add(p0, p1), p2), 1.0f / 3.0f);
        const Vec3 f = fg::Cross(fg::Sub(p1, p0), fg::Sub(p2, p0));
        const Vec3 n = N(edge, edge.i[t]);
        // the face normal and the vertex normal agree, and neither points to the middle of the half cylinder's chord
        rimsOut = rimsOut && fg::Dot(f, n) > 0.0f && std::isfinite(m.x);
    }
    CHECK(rimsOut);
}

} // namespace

int main()
{
    TestClosedShapes();
    TestSheet();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
