// test_batch.cpp - tests of the vertex of the static batch (no window, no GPU): src/render/StaticBatch.h, and of the
// squares of the batch and what a view sees of them: src/render/Culling.h. The baking of the town itself is tested in
// tests/test_town.cpp.
// What is checked: the vertex is 80 bytes (what the input layout of the renderer assumes); sRGB to linear at the ends
// and in the middle and on both sides of the knee of the curve. Squares: every triangle is in exactly
// one square, the squares follow each other in the index buffer, each box holds its triangles, a size of 0 gives one
// square, the sort keeps the triangles of a square in order. The shape holds the same triangles in the same order with each place once, and a
// boat keeps its middle. The planes of a perspective and of an orthographic matrix
// keep what is in front and drop what is behind, beyond the far plane or to a side; the shadow's four sides keep what
// is nearer or farther than its box; the visible squares come nearest the eye first, or in the buffer's order without an eye; squares drawn one after the other that follow
// each other in the buffer are one call.
// Returns 1 when a check fails.

#include "check.h"
#include "render/Culling.h"
#include "render/SlimThings.h"
#include "render/StaticBatch.h"

#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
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
    CHECK(sizeof(dl::BatchVertex) == 80);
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

// two triangles that share an edge, each with corners of its own as the faces of a box have, and a boat over them at the same places
void TestShape()
{
    dl::BatchMesh m;
    AddTriangle(m, 0.0f, 0.0f);
    AddTriangle(m, 0.0f, 0.0f);
    m.vertices[3].position[2] = -4.0f;                    // the second one goes the other way from the edge ...
    m.vertices[4].normal[0] = 1.0f;                       // ... with a normal of its own, which its shape does not keep
    m.vertices[4].uv[0] = 0.25f;                          // a place in the occlusion map: no boat
    AddTriangle(m, 0.0f, 0.0f);
    for (std::size_t i = 6; i < 9; ++i)
    {
        m.vertices[i].uv[0] = dl::RideAt(2.0f, 0.0f);
        m.vertices[i].uv[1] = 3.0f;
    }
    AddTriangle(m, 0.0f, 0.0f);
    for (std::size_t i = 9; i < 12; ++i) // a flag held by its first corner
    {
        m.vertices[i].uv[0] = dl::kHangsFrom + 0.25f * static_cast<float>(i - 9);
        m.vertices[i].uv[1] = 7.0f;
    }
    CHECK(!dl::Rides(m.vertices[9]) && dl::Hangs(m.vertices[9]) && !dl::Hangs(m.vertices[6]) && !dl::Hangs(m.vertices[4]));
    const dl::BatchShape shape = dl::ShapeOf(m);
    CHECK(shape.vertices.size() == 3 + 1 + 3 + 3); // a boat and a flag move, so their corners are their own
    CHECK(shape.indices.size() == m.indices.size());
    for (std::size_t i = 0; i < m.indices.size(); ++i)
    {
        const dl::BatchVertex& from = m.vertices[m.indices[i]];
        const dl::ShapeVertex& to = shape.vertices[shape.indices[i]];
        CHECK(to.position[0] == from.position[0] && to.position[1] == from.position[1] && to.position[2] == from.position[2]);
        CHECK(to.ride[0] == (i < 6 ? 0.0f : from.uv[0]) && to.ride[1] == (i < 6 ? 0.0f : from.uv[1]));
    }
    CHECK(dl::ShapeOf(dl::BatchMesh{}).indices.empty());
}

// a polygon with both its sides beside one with a single side: the back goes to the end of its square and is not cast, in the batch and the shape alike
void TestBacksLast()
{
    dl::BatchMesh m;
    AddTriangle(m, 3.0f, 3.0f);
    AddTriangle(m, 3.0f, 3.0f); // its back: corners of its own at the same places, wound the other way
    std::swap(m.indices[4], m.indices[5]);
    AddTriangle(m, 5.0f, 8.0f);
    AddTriangle(m, 20.0f, 3.0f); // another square
    dl::SortIntoCells(m, 16.0f);
    dl::BatchShape shape = dl::ShapeOf(m);
    const std::vector<dl::BatchCell> once = dl::BacksLast(m, shape);
    CHECK(m.cells.size() == 2 && m.cells[0].indexCount == 9); // the camera is given all of them
    CHECK(once.size() == 2 && once[0].firstIndex == 0 && once[0].indexCount == 6 && once[1].firstIndex == 9 && once[1].indexCount == 3);
    CHECK((m.indices == std::vector<std::uint32_t>{0, 1, 2, 6, 7, 8, 3, 5, 4, 9, 10, 11}));
    for (std::size_t i = 0; i < m.indices.size(); ++i)
    {
        CHECK(std::memcmp(shape.vertices[shape.indices[i]].position, m.vertices[m.indices[i]].position, 3 * sizeof(float)) == 0);
    }
}

// a box of 24 vertices, turned by `turn` about the vertical
void AddBox(dl::BatchMesh& m, float x, float y, float z, float hx, float hy, float hz, float turn)
{
    for (int axis = 0; axis < 3; ++axis)
    {
        for (const float side : {-1.0f, 1.0f})
        {
            const auto first = static_cast<std::uint32_t>(m.vertices.size());
            for (int c = 0; c < 4; ++c)
            {
                float p[3] = {};
                p[axis] = side;
                p[(axis + 1) % 3] = c == 0 || c == 3 ? -1.0f : 1.0f;
                p[(axis + 2) % 3] = c < 2 ? -1.0f : 1.0f;
                const float px = p[0] * hx;
                const float pz = p[2] * hz;
                dl::BatchVertex v{};
                v.position[0] = x + px * std::cos(turn) - pz * std::sin(turn);
                v.position[1] = y + p[1] * hy;
                v.position[2] = z + px * std::sin(turn) + pz * std::cos(turn);
                v.uv[0] = v.uv[1] = -1.0f;
                m.vertices.push_back(v);
            }
            for (const std::uint32_t i : {0u, 1u, 2u, 0u, 2u, 3u})
            {
                m.indices.push_back(first + i);
            }
        }
    }
}

/// A lamp: a post, an arm across it, a head on it and the head's roof. With a wall behind the head it keeps its round hole.
void TestCrown()
{
    for (const bool wall : {false, true})
    {
        dl::BatchMesh m;
        AddBox(m, 1.0f, 1.3f, 2.0f, 0.05f, 1.3f, 0.05f, 0.0f);   // the post, 2.6 m high
        AddBox(m, 1.0f, 2.2f, 2.0f, 0.3f, 0.02f, 0.02f, 0.0f);   // the arm
        AddBox(m, 1.0f, 2.8f, 2.0f, 0.15f, 0.2f, 0.15f, 0.0f);   // the head, on the post
        AddBox(m, 1.0f, 3.05f, 2.0f, 0.2f, 0.05f, 0.2f, 0.0f);   // its roof, on the head alone
        AddBox(m, 1.3f, 0.2f, 2.0f, 0.2f, 0.2f, 0.2f, 0.0f);     // a crate at the foot
        if (wall)
        {
            AddBox(m, 1.0f, 2.0f, 2.35f, 3.0f, 2.0f, 0.1f, 0.0f);
        }
        const std::vector<dl::SlimThing> slim = dl::FindSlim(m);
        CHECK(slim.size() == (wall ? 1u : 2u));
        if (wall || slim.size() != 2)
        {
            CHECK(!slim.empty() && slim[0].crown == -1);
            continue;
        }
        const dl::SlimThing& crown = slim[1];
        CHECK(slim[0].crown == 1 && !slim[0].hangs && crown.hangs && crown.crown == -1);
        CHECK(std::fabs(crown.a[1] - 2.18f) < 1.0e-3f && std::fabs(crown.b[1] - 3.1f) < 1.0e-3f); // from the arm to the roof
        CHECK(crown.radius >= 0.3f && crown.radius < 0.4f && crown.a[0] == crown.b[0] && std::fabs(crown.a[0] - 1.0f) < 1.0e-3f);
    }
}

void TestSlim()
{
    dl::BatchMesh m;
    AddBox(m, 0.1f, 1.5f, -1.5f, 0.1f, 1.5f, 0.1f, 0.0f); // a post
    AddBox(m, 9.0f, 2.0f, 4.0f, 2.0f, 0.1f, 0.1f, 0.8f);  // a beam across the axes
    AddBox(m, 3.0f, 0.5f, 0.0f, 0.5f, 0.5f, 0.5f, 0.0f);  // a crate
    AddBox(m, 5.0f, 0.1f, 0.0f, 0.1f, 0.1f, 0.1f, 0.0f);  // a loaf
    AddBox(m, 0.0f, 1.5f, 9.0f, 4.0f, 1.5f, 0.1f, 0.0f);  // a wall
    const std::vector<dl::SlimThing> slim = dl::FindSlim(m);
    CHECK(slim.size() == 2);
    if (slim.size() != 2)
    {
        return;
    }
    const dl::SlimThing& post = slim[0];
    CHECK(std::fabs(post.a[0] - 0.1f) < 1.0e-3f && std::fabs(post.b[2] + 1.5f) < 1.0e-3f && post.radius < 0.15f);
    CHECK(std::fabs(std::fabs(post.a[1] - post.b[1]) - 3.0f) < 1.0e-3f);
    const float feet[3] = {0.0f, 0.0f, 0.0f};
    const float eye[3] = {0.0f, 1.9f, -3.0f};
    CHECK(dl::SlimBefore(post, eye, feet) == 1.0f && dl::SlimBefore(slim[1], eye, feet) == 0.0f);
    const float behind[3] = {0.0f, 1.9f, 3.0f};
    CHECK(dl::SlimBefore(post, behind, feet) == 0.0f); // it stands on her other side
    // she runs past it: it goes and comes back in small steps
    float last = 0.0f;
    float most = 0.0f;
    for (int k = -150; k <= 150; ++k)
    {
        const float x = 0.01f * static_cast<float>(k);
        const float e[3] = {x, 1.9f, -3.0f};
        const float f[3] = {x, 0.0f, 0.0f};
        const float now = dl::SlimBefore(post, e, f);
        CHECK(std::fabs(now - last) < 0.2f);
        last = now;
        most = std::max(most, now);
    }
    CHECK(most == 1.0f && last == 0.0f);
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

/// What casts into the picture: a box is left out only when no way of the light from it, followed step by step, comes into the view.
void TestCasterFrustum()
{
    float m[16];
    Perspective(m);
    const dl::Frustum view = dl::FrustumOf(m, false); // the eye at the origin, along +z, 45 degrees to each side
    const dl::Frustum everywhere;                     // no box of a map: the view alone decides
    int kept = 0;
    int left = 0;
    bool right = true;
    for (const auto& toLight : {std::array{0.8f, 0.3f, 0.5f}, std::array{-0.6f, 0.2f, -0.7f}, std::array{0.0f, 1.0f, 0.0f}, std::array{0.1f, 0.2f, 0.9f}})
    {
        const dl::Frustum casters = dl::CasterFrustum(everywhere, view, toLight.data());
        for (int i = 0; i < 9 * 5 * 9; ++i)
        {
            const float at[3] = {static_cast<float>(i % 9 - 4) * 12.0f, static_cast<float>(i / 9 % 5 - 2) * 12.0f, static_cast<float>(i / 45 - 4) * 12.0f};
            bool lands = false;
            for (int step = 0; step <= 400 && !lands; ++step)
            {
                const float t = 0.25f * static_cast<float>(step);
                lands = !Outside(view, at[0] - t * toLight[0], at[1] - t * toLight[1], at[2] - t * toLight[2], 0.0f);
            }
            const bool out = Outside(casters, at[0], at[1], at[2], 0.0f);
            right = right && !(lands && out);
            (out ? left : kept) += 1;
        }
    }
    CHECK(right);
    CHECK(kept > 0 && left > 400); // and it leaves out a good part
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

/// A figure is kept while any of it can be seen, and a metre round it: behind the camera and far to a side it is left out.
void TestFigureOutside()
{
    float m[16];
    Perspective(m);
    const dl::Frustum f = dl::FrustumOf(m, false);
    CHECK(!dl::FigureOutside(f, 0.0f, 0.0f, 10.0f) && !dl::FigureOutside(f, 0.0f, 0.0f, 0.5f));
    CHECK(dl::FigureOutside(f, 0.0f, 0.0f, -10.0f) && dl::FigureOutside(f, -30.0f, 0.0f, 10.0f));
    CHECK(!dl::FigureOutside(f, -12.0f, 0.0f, 10.0f)); // the left plane is x = -z: 1.4 m behind it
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
    TestCells();
    TestShape();
    TestBacksLast();
    TestSlim();
    TestCrown();
    TestFrustum();
    TestCasterFrustum();
    TestObjectOutside();
    TestFigureOutside();
    TestRuns();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
