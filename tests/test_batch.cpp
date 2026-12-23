// test_batch.cpp - tests of the vertex of the static batch and the joining of meshes (no window, no GPU):
// src/render/StaticBatch.h, and of the squares of the batch and what a view sees of them: src/render/Culling.h. The
// baking of the town itself is tested in tests/test_town.cpp.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_batch.cpp -o test_batch
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only batch
// What is checked: the vertex is 64 bytes (what the input layout of the renderer assumes); sRGB to linear at the ends
// and in the middle and on both sides of the knee of the curve; joining two meshes moves the indices of the second past
// the vertices of the first and adds the counts; joining nothing changes nothing. Squares: every triangle is in exactly
// one square, the squares follow each other in the index buffer, each box holds its triangles, a size of 0 gives one
// square, the sort keeps the triangles of a square in order. The planes of a perspective and of an orthographic matrix
// keep what is in front and drop what is behind, beyond the far plane or to a side; the shadow's four sides keep what
// is nearer or farther than its box; the visible squares come nearest the eye first, or in the buffer's order without an eye; squares drawn one after the other that follow
// each other in the buffer are one call.
// Returns 1 when a check fails.

#include "check.h"
#include "render/Culling.h"
#include "render/StaticBatch.h"

#include <cmath>
#include <cstdio>
#include <utility>
#include <vector>

namespace
{

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

void TestSrgb()
{
    using dl::batch_detail::SrgbToLinear;
    CHECK(SrgbToLinear(0.0f) == 0.0f && Near(SrgbToLinear(1.0f), 1.0f, 1e-6f));
    CHECK(Near(SrgbToLinear(0.5f), 0.21404f, 1e-4f));        // the middle of the curve
    CHECK(Near(SrgbToLinear(0.04f), 0.04f / 12.92f, 1e-7f)); // below the knee: a straight line
    CHECK(Near(SrgbToLinear(0.05f), std::pow((0.05f + 0.055f) / 1.055f, 2.4f), 1e-7f)); // above it: the power curve
    CHECK(SrgbToLinear(0.2f) < SrgbToLinear(0.3f));                                     // and it only grows
}

dl::BatchMesh Quad(float x)
{
    dl::BatchMesh m;
    for (int i = 0; i < 4; ++i)
    {
        dl::BatchVertex v{};
        v.position[0] = x + static_cast<float>(i);
        m.vertices.push_back(v);
    }
    for (const std::uint32_t i : {0u, 1u, 2u, 0u, 2u, 3u})
    {
        m.indices.push_back(i);
    }
    m.objects = 1;
    return m;
}

void TestAppend()
{
    dl::BatchMesh joined = Quad(0.0f);
    dl::AppendMesh(joined, Quad(10.0f));
    CHECK(joined.vertices.size() == 8 && joined.indices.size() == 12 && joined.objects == 2);
    CHECK(joined.indices[5] == 3 && joined.indices[6] == 4 &&
          joined.indices[11] == 7); // the second one moved past the first
    CHECK(joined.vertices[4].position[0] == 10.0f);
    dl::AppendMesh(joined, dl::BatchMesh{});
    CHECK(joined.vertices.size() == 8 && joined.indices.size() == 12 && joined.objects == 2);
    dl::BatchMesh empty;
    dl::AppendMesh(empty, Quad(0.0f)); // into nothing: a copy
    CHECK(empty.vertices.size() == 4 && empty.indices[0] == 0 && empty.indices[5] == 3);
    CHECK(sizeof(dl::BatchVertex) == 80);
}

// a triangle with its centre at (x, z), 1 m across, on the ground
void AddTriangle(dl::BatchMesh& m, float x, float z)
{
    const std::uint32_t first = static_cast<std::uint32_t>(m.vertices.size());
    const float corners[3][2] = {{-0.5f, -0.5f}, {0.5f, -0.5f}, {0.0f, 1.0f}};
    for (const auto& c : corners)
    {
        dl::BatchVertex v{};
        v.position[0] = x + c[0];
        v.position[1] = 1.0f;
        v.position[2] = z + c[1]; // the centre of the three is (x, z)
        m.vertices.push_back(v);
    }
    for (std::uint32_t k = 0; k < 3; ++k)
    {
        m.indices.push_back(first + k);
    }
}

void TestCells()
{
    dl::BatchMesh m;
    AddTriangle(m, 20.0f, 3.0f);  // square (1, 0)
    AddTriangle(m, 3.0f, 3.0f);   // square (0, 0)
    AddTriangle(m, -3.0f, -20.0f); // square (-1, -2)
    AddTriangle(m, 5.0f, 8.0f);   // square (0, 0) again, after the first of it
    dl::SortIntoCells(m, 16.0f);
    CHECK(m.cells.size() == 3);
    CHECK(m.indices.size() == 12);
    std::uint32_t next = 0;
    for (const dl::BatchCell& c : m.cells) // they follow each other and cover every index once
    {
        CHECK(c.firstIndex == next && c.indexCount % 3 == 0 && c.indexCount > 0);
        next += c.indexCount;
        for (std::uint32_t i = c.firstIndex; i < c.firstIndex + c.indexCount; ++i)
        {
            const float* p = m.vertices[m.indices[i]].position;
            for (int a = 0; a < 3; ++a)
            {
                CHECK(p[a] >= c.lo[a] && p[a] <= c.hi[a]);
            }
        }
    }
    CHECK(next == 12);
    // row by row: z first, so (-1, -2) comes first; then (0, 0) before (1, 0)
    CHECK(m.vertices[m.indices[0]].position[0] < 0.0f);
    CHECK(m.cells[1].indexCount == 6);
    CHECK(m.indices[3] == 3 && m.indices[6] == 9); // in square (0, 0), the triangle that came first stays first
    CHECK(m.vertices[m.indices[9]].position[0] > 16.0f);
    CHECK(m.vertices.size() == 12); // the vertices are not moved

    dl::BatchMesh one = m;
    dl::SortIntoCells(one, 0.0f);
    CHECK(one.cells.size() == 1 && one.cells[0].indexCount == 12 && one.cells[0].lo[0] < -3.0f &&
          one.cells[0].hi[0] > 20.0f);
    dl::AppendMesh(one, Quad(0.0f));
    CHECK(one.cells.empty()); // joined: to be sorted again

    // what only some prop states draw: squares of its own after the others, with its mask, also where a square of the rest is
    dl::BatchMesh night;
    AddTriangle(night, 20.0f, 3.0f);
    AddTriangle(night, 3.0f, 3.0f);
    night.parts.push_back({6, 29u});
    AddTriangle(night, 5.0f, 8.0f);
    AddTriangle(night, -3.0f, -20.0f);
    night.parts.push_back({12, 32u});
    AddTriangle(night, 3.0f, 3.0f);
    dl::SortIntoCells(night, 16.0f);
    const unsigned masks[] = {~0u, ~0u, 29u, 29u, 32u};
    CHECK(night.cells.size() == 5 && night.indices.size() == 15);
    for (std::size_t i = 0; i < night.cells.size(); ++i)
    {
        CHECK(night.cells[i].states == masks[i] && night.cells[i].firstIndex == i * 3);
    }
    dl::SortIntoCells(night, 0.0f);
    CHECK(night.cells.size() == 3); // one of everything, one for each part

    dl::BatchMesh none;
    dl::SortIntoCells(none, 16.0f);
    CHECK(none.cells.empty());
}

// a perspective of Direct3D (left-handed, depth 0 .. 1) looking along +z from the origin: 90 degrees, near 0.1, far 300
void Perspective(float m[16])
{
    const float n = 0.1f;
    const float f = 300.0f;
    for (int i = 0; i < 16; ++i)
    {
        m[i] = 0.0f;
    }
    m[0] = 1.0f;
    m[5] = 1.0f;
    m[10] = f / (f - n);
    m[11] = 1.0f;
    m[14] = -n * f / (f - n);
}

bool Outside(const dl::Frustum& f, float x, float y, float z, float half)
{
    const float lo[3] = {x - half, y - half, z - half};
    const float hi[3] = {x + half, y + half, z + half};
    return dl::BoxOutside(f, lo, hi);
}

void TestFrustum()
{
    float m[16];
    Perspective(m);
    const dl::Frustum f = dl::FrustumOf(m, false);
    CHECK(f.count == 6);
    CHECK(!Outside(f, 0.0f, 0.0f, 10.0f, 1.0f));  // ahead
    CHECK(Outside(f, 0.0f, 0.0f, -10.0f, 1.0f));  // behind
    CHECK(Outside(f, 0.0f, 0.0f, 400.0f, 1.0f));  // beyond the far plane
    CHECK(Outside(f, -30.0f, 0.0f, 10.0f, 1.0f)); // left of 45 degrees
    CHECK(Outside(f, 0.0f, 30.0f, 10.0f, 1.0f));  // above
    CHECK(!Outside(f, -10.5f, 0.0f, 10.0f, 1.0f)); // across the left plane: kept
    CHECK(!Outside(f, 0.0f, 0.0f, 0.0f, 1.0f));   // round the eye: kept

    // an orthographic box 20 m wide and 10 m deep, looking along +z: the shadow keeps only its four sides
    float o[16] = {};
    o[0] = 0.1f;
    o[5] = 0.1f;
    o[10] = 0.1f;
    o[15] = 1.0f;
    const dl::Frustum all = dl::FrustumOf(o, false);
    const dl::Frustum sides = dl::FrustumOf(o, true);
    CHECK(sides.count == 4);
    CHECK(!Outside(all, 0.0f, 0.0f, 5.0f, 1.0f) && !Outside(sides, 0.0f, 0.0f, 5.0f, 1.0f));
    CHECK(Outside(all, 0.0f, 0.0f, -30.0f, 1.0f) && !Outside(sides, 0.0f, 0.0f, -30.0f, 1.0f)); // nearer the light
    CHECK(Outside(sides, 15.0f, 0.0f, 5.0f, 1.0f));                                              // beside the box
}

/// An object drawn one by one: kept while any corner of it, however it is turned, can be seen.
void TestObjectOutside()
{
    float m[16];
    Perspective(m);
    const dl::Frustum f = dl::FrustumOf(m, false);
    dl::scene::SceneObject o{};
    const auto outside = [&](float x, float y, float z, float sx, float sy, float sz)
    {
        const float at[3] = {x, y, z};
        const float size[3] = {sx, sy, sz};
        for (int k = 0; k < 3; ++k)
        {
            o.position[k] = at[k];
            o.scale[k] = size[k];
        }
        return dl::ObjectOutside(f, o);
    };
    CHECK(!outside(0.0f, 0.0f, 10.0f, 1.0f, 1.0f, 1.0f) && outside(0.0f, 0.0f, -10.0f, 1.0f, 1.0f, 1.0f));
    CHECK(outside(-30.0f, 0.0f, 10.0f, 1.0f, 1.0f, 1.0f) && !outside(-30.0f, 0.0f, 10.0f, 60.0f, 0.1f, 0.1f)); // long enough to reach in
    // the left plane is x = -z: a middle 1 m behind it is kept by a radius over 1 m and not by one under it
    const float d = std::sqrt(2.0f);
    CHECK(!outside(-10.0f - d, 0.0f, 10.0f, 2.1f, 0.0f, 0.0f) && outside(-10.0f - d, 0.0f, 10.0f, 1.9f, 0.0f, 0.0f));
}

void TestRuns()
{
    std::vector<dl::BatchCell> cells(5);
    for (std::uint32_t i = 0; i < 5; ++i)
    {
        cells[i].firstIndex = i * 6;
        cells[i].indexCount = 6;
        cells[i].lo[0] = static_cast<float>(i) * 16.0f; // a row of squares along x
        cells[i].hi[0] = cells[i].lo[0] + 16.0f;
        cells[i].hi[1] = 10.0f;
        cells[i].hi[2] = 16.0f;
    }
    const bool keep[5] = {true, true, false, true, true};
    const auto visible = [&](const dl::BatchCell& c) { return keep[c.firstIndex / 6]; };
    std::vector<std::uint32_t> order;
    std::vector<std::pair<std::uint32_t, std::uint32_t>> calls;
    const auto record = [&](std::uint32_t first, std::uint32_t count) { calls.emplace_back(first, count); };

    dl::VisibleCells(cells, visible, nullptr, order); // the buffer's order: runs joined
    CHECK(order == (std::vector<std::uint32_t>{0, 1, 3, 4}));
    CHECK(dl::DrawRuns(cells, order, record) == 24);
    CHECK(calls.size() == 2 && calls[0] == std::make_pair(0u, 12u) && calls[1] == std::make_pair(18u, 12u));

    const float eye[3] = {75.0f, 2.0f, 8.0f}; // in the last square: nearest first, the far end last
    dl::VisibleCells(cells, visible, eye, order);
    CHECK(order == (std::vector<std::uint32_t>{4, 3, 1, 0}));
    calls.clear();
    CHECK(dl::DrawRuns(cells, order, record) == 24);
    CHECK(calls.size() == 4 && calls[0] == std::make_pair(24u, 6u)); // backwards: nothing follows, a call each

    const float near0[3] = {-5.0f, 2.0f, 8.0f}; // before the first square: in the buffer's order again, runs joined
    dl::VisibleCells(cells, visible, near0, order);
    calls.clear();
    dl::DrawRuns(cells, order, record);
    CHECK(calls.size() == 2);

    dl::VisibleCells(cells, [](const dl::BatchCell&) { return false; }, eye, order);
    calls.clear();
    CHECK(order.empty() && dl::DrawRuns(cells, order, record) == 0 && calls.empty());
}

} // namespace

int main()
{
    TestSrgb();
    TestAppend();
    TestCells();
    TestFrustum();
    TestObjectOutside();
    TestRuns();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
