// Culling.h - which squares of the static batch (render/StaticBatch.h BatchCell) and which objects drawn one by one a view can see.
// Frustum:   the planes of what a view-projection matrix keeps, read from the matrix itself (Gribb and Hartmann, 2001):
//            a point is kept when -w <= x <= w, -w <= y <= w and 0 <= z <= w (Direct3D's clip space), and each of those
//            six sums is a plane in world space. It works the same for the perspective of the camera and the orthographic
//            box of the shadow. The shadow raster does not clip depth (ModelsTargets.cpp, shadowRaster: a caster nearer the light
//            than the box is flattened onto its front, so a tall wall behind the box still casts): its frustum keeps only
//            the four sides.
// Casters:   the shadow pass leaves out what stands beside or behind the picture and casts away from it (CasterFrustum): the picture
//            is the same to the pixel, for nothing in it asks the map there.
// Box test:  a box is outside when its corner farthest along a plane's normal is still behind the plane; one such plane
//            is enough. It can keep a box that is outside near a corner of the frustum (each plane alone does not
//            reject it): drawn for nothing, never missing.
// Object:    an object drawn one by one (scene/SceneData.h) is tested as the ball round it: a shape is 1 m big, so half the
//            diagonal of its size reaches every corner, however it is turned. One draw call each, the looks of the things
//            (scene/Things.h) cost most where they are not seen.
// Figure:    a skinned model is a ball as well, in the picture and in each slice of the shadow map. A figure is some 20 draw calls and
//            up to 55 000 vertices moved by their joints, three times a frame; most of the island's people are out of sight.
// Order:     the picture draws its squares nearest first. The depth test then finds most hidden pixels already
//            covered and skips their pixel shader (early depth): drawn far first, every wall behind another is shaded
//            and then painted over. The order of the triangles in the buffer is fixed (row by row), so it is the order
//            of the calls that follows the camera. The town's squares have no pixel shader in the shadow pass (leaves and cutouts have one, for the cut), so it keeps the buffer's order.
// Runs:      squares drawn one after the other that follow each other in the index buffer are one range, one call.
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_batch.cpp).
#pragma once

#include "render/StaticBatch.h"
#include "scene/SceneData.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace dl
{

struct Frustum
{
    float planes[12][4] = {}; ///< a, b, c, d: a point p is inside a plane when a p.x + b p.y + c p.z + d >= 0
    int count = 0;
};

/// The planes of a view-projection matrix `m` (row-major, row vectors: clip = (x, y, z, 1) m, as DirectXMath stores
/// it). `sidesOnly`: left, right, bottom and top, without the near and the far plane.
inline Frustum FrustumOf(const float m[16], bool sidesOnly)
{
    // column c of the matrix is (m[c], m[4 + c], m[8 + c], m[12 + c]): clip coordinate c of a point is its dot with it
    const auto column = [&](int c, float out[4])
    {
        out[0] = m[c];
        out[1] = m[4 + c];
        out[2] = m[8 + c];
        out[3] = m[12 + c];
    };
    float x[4], y[4], z[4], w[4];
    column(0, x);
    column(1, y);
    column(2, z);
    column(3, w);
    Frustum f;
    const auto add = [&](const float a[4], const float b[4], float sign) // the plane a + sign b
    {
        for (int k = 0; k < 4; ++k)
        {
            f.planes[f.count][k] = a[k] + sign * (b != nullptr ? b[k] : 0.0f);
        }
        ++f.count;
    };
    add(w, x, 1.0f);  // left:   x >= -w
    add(w, x, -1.0f); // right:  x <= w
    add(w, y, 1.0f);  // bottom: y >= -w
    add(w, y, -1.0f); // top:    y <= w
    if (!sidesOnly)
    {
        add(z, nullptr, 0.0f); // near: z >= 0
        add(w, z, -1.0f);      // far:  z <= w
    }
    return f;
}

/// UNITS: metres: how far outside the picture a place may lie whose shadow is still asked for: the soft edge, the normal offset, and the leaves of a crown, which ask
/// beside it (shaders/plants.hlsli PlantShade).
constexpr float kCasterMargin = 4.0f;

/// What casts into the picture: the box of the shadow map `box` (its sides), without what lies outside a side of the view `camera` that the light does not cross on its way in.
/// Light goes along -toLight; from outside a plane it comes in only when that way has a part along the plane's normal. The shadow of anything else stays out of the picture.
inline Frustum CasterFrustum(const Frustum& box, const Frustum& camera, const float toLight[3])
{
    Frustum f = box;
    for (int i = 0; i < camera.count && f.count < 12; ++i)
    {
        const float* p = camera.planes[i];
        const float length = std::sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]);
        if (length > 0.0f && p[0] * toLight[0] + p[1] * toLight[1] + p[2] * toLight[2] >= 0.0f)
        {
            float* out = f.planes[f.count++];
            std::copy(p, p + 4, out);
            out[3] += kCasterMargin * length;
        }
    }
    return f;
}

/// True when the box lo .. hi is surely outside the frustum.
inline bool BoxOutside(const Frustum& f, const float lo[3], const float hi[3])
{
    for (int i = 0; i < f.count; ++i)
    {
        const float* p = f.planes[i];
        // the corner farthest along the normal of the plane
        const float x = p[0] >= 0.0f ? hi[0] : lo[0];
        const float y = p[1] >= 0.0f ? hi[1] : lo[1];
        const float z = p[2] >= 0.0f ? hi[2] : lo[2];
        if (p[0] * x + p[1] * y + p[2] * z + p[3] < 0.0f)
        {
            return true;
        }
    }
    return false;
}

/// True when the ball is surely outside the frustum: it lies wholly behind one of the planes (whose normals are not of
/// length 1, so the radius is measured in them).
inline bool BallOutside(const Frustum& f, const float centre[3], float r)
{
    for (int i = 0; i < f.count; ++i)
    {
        const float* p = f.planes[i];
        const float d = p[0] * centre[0] + p[1] * centre[1] + p[2] * centre[2] + p[3];
        if (d < -r * std::sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]))
        {
            return true;
        }
    }
    return false;
}

/// True when the object is surely outside the frustum: the ball round it is.
inline bool ObjectOutside(const Frustum& f, const scene::SceneObject& o)
{
    return BallOutside(f, o.position, 0.5f * std::sqrt(o.scale[0] * o.scale[0] + o.scale[1] * o.scale[1] + o.scale[2] * o.scale[2]));
}

// The ball a figure is in. WHY wider than a body: a clip of a scene moves its figure away from where it was placed by up to a metre,
// and an arm reaches out of it.
inline constexpr float kFigureMiddle = 0.9f; ///< UNITS: metres over the feet
inline constexpr float kFigureRadius = 2.2f; ///< UNITS: metres

/// True when the figure whose feet are at (x, y, z) is surely outside the frustum.
inline bool FigureOutside(const Frustum& f, float x, float y, float z)
{
    const float centre[3] = {x, y + kFigureMiddle, z};
    return BallOutside(f, centre, kFigureRadius);
}

/// The distance from the eye to the nearest point of a square's box, 0 inside it (metres).
inline float BoxDistance(const BatchCell& cell, const float eye[3])
{
    float d2 = 0.0f;
    for (int a = 0; a < 3; ++a)
    {
        const float d = std::max({cell.lo[a] - eye[a], eye[a] - cell.hi[a], 0.0f});
        d2 += d * d;
    }
    return std::sqrt(d2);
}

/// The squares that `visible(cell)` keeps, as indices into `cells`, into `out`. With an `eye`, the nearest first (by the
/// distance from the eye to the nearest point of each box; a square the eye is in comes first); without one, in the
/// order of the index buffer.
template <class Visible>
void VisibleCells(const std::vector<BatchCell>& cells, Visible visible, const float* eye, std::vector<std::uint32_t>& out)
{
    out.clear();
    for (std::uint32_t i = 0; i < cells.size(); ++i)
    {
        if (visible(cells[i]))
        {
            out.push_back(i);
        }
    }
    if (eye == nullptr)
    {
        return;
    }
    std::stable_sort(out.begin(), out.end(), [&](std::uint32_t x, std::uint32_t y) { return BoxDistance(cells[x], eye) < BoxDistance(cells[y], eye); });
}

/// Calls draw(firstIndex, indexCount) for the squares `order` names, in that order, joining a square to the one before
/// it when it follows it in the index buffer (one call for the run). Returns the number of indices drawn.
template <class Draw>
std::uint32_t DrawRuns(const std::vector<BatchCell>& cells, const std::vector<std::uint32_t>& order, Draw draw)
{
    std::uint32_t drawn = 0;
    std::uint32_t first = 0;
    std::uint32_t count = 0;
    for (const std::uint32_t i : order)
    {
        const BatchCell& cell = cells[i];
        if (count > 0 && first + count == cell.firstIndex) // follows the run: grow it
        {
            count += cell.indexCount;
            continue;
        }
        if (count > 0)
        {
            draw(first, count);
            drawn += count;
        }
        first = cell.firstIndex;
        count = cell.indexCount;
    }
    if (count > 0)
    {
        draw(first, count);
        drawn += count;
    }
    return drawn;
}

} // namespace dl
