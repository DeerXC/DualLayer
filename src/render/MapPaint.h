// MapPaint.h - the tools the drawing of the map (render/MapView.h) is made with: the sizes of the window and the levels
// of the ink and the fog, the inks of the two moments, a smooth noise, and FillField, which fills a field of cells as
// a smooth shape (corners averaged, the edge cut along a level: no staircase of cells). Used by render/MapTerrain.h
// and render/MapMarks.h.
#pragma once

#include "render/MapTypes.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace dl::map_detail
{
inline constexpr float kMinExtent = 90.0f;     ///< UNITS: metres: an unzoomed window is never smaller than this
inline constexpr float kMinZoomExtent = 24.0f; ///< UNITS: metres: the closest zoom
inline constexpr float kPlanMargin = 2.0f;     ///< UNITS: metres of paper round the plan
inline constexpr float kMargin = 14.0f;        ///< UNITS: metres round what is seen (a town without a plan)
inline constexpr float kMaxZoom = 4.0f;
inline constexpr float kFeatherMetres = 2.5f; ///< UNITS: metres: the soft edge of the fog
inline constexpr float kVisibleBelow = 0.55f; ///< ink is drawn where the fog field is below this
inline constexpr float kInkLevel = 0.46f;     ///< the ink is cut where the averaged coverage is at least this
inline constexpr float kCliffLevel =
    0.64f; ///< the cliff is cut higher: the thin streaks of steep ground the plan holds vanish

inline OverlayColor Warm(float a)
{
    return {0.86f, 0.38f, 0.10f, a};
}
inline OverlayColor Cool(float a)
{
    return {0.10f, 0.40f, 0.74f, a};
}

/// The ink of a class of the plan, in the neutral colour (the same in both moments).
inline OverlayColor Neutral(int cls)
{
    switch (cls)
    {
    case town::kPlanWater:
        return {0.38f, 0.52f, 0.62f, 0.62f};
    case town::kPlanCliff:
        return {0.52f, 0.44f, 0.34f, 0.50f};
    case town::kPlanBuilding:
        return {0.25f, 0.22f, 0.20f, 0.88f};
    case town::kPlanStreet:
        return {0.60f, 0.48f, 0.30f, 0.72f};
    default:
        return {0.0f, 0.0f, 0.0f, 0.0f};
    }
}

/// The ink of a class that stands in one moment only: its weight in the neutral ink, in the colour of its moment.
inline OverlayColor OfMoment(int cls, int world, float alpha)
{
    const OverlayColor n = Neutral(cls);
    OverlayColor c = world == 0 ? Warm(1.0f) : Cool(1.0f);
    // a building is the darkest, a street the lightest: the same weights as the neutral ink, in the colour of the
    // moment
    const float dark = cls == town::kPlanBuilding ? 0.62f : (cls == town::kPlanStreet ? 1.0f : 0.85f);
    c.r *= dark;
    c.g *= dark;
    c.b *= dark;
    c.a = n.a * alpha;
    return c;
}

/// The colour of the shapes of a moment's markers: A warm, B cool.
inline OverlayColor MarkerInk(int layer, float alpha)
{
    return layer == 1 ? OverlayColor{0.08f, 0.56f, 0.88f, alpha} : OverlayColor{0.92f, 0.46f, 0.08f, alpha};
}

inline float Hash01(int x, int y, unsigned seed)
{
    unsigned h = static_cast<unsigned>(x) * 73856093u ^ static_cast<unsigned>(y) * 19349663u ^ seed * 83492791u;
    h ^= h >> 13;
    h *= 0x5bd1e995u;
    h ^= h >> 15;
    return static_cast<float>(h & 0xFFFFu) / 65535.0f;
}

/// Smooth noise 0 .. 1 (bilinear between hashed lattice points, eased).
inline float ValueNoise(float x, float y, unsigned seed)
{
    const float fx = std::floor(x);
    const float fy = std::floor(y);
    const int ix = static_cast<int>(fx);
    const int iy = static_cast<int>(fy);
    float tx = x - fx;
    float ty = y - fy;
    tx = tx * tx * (3.0f - 2.0f * tx);
    ty = ty * ty * (3.0f - 2.0f * ty);
    const float a = Hash01(ix, iy, seed);
    const float b = Hash01(ix + 1, iy, seed);
    const float c = Hash01(ix, iy + 1, seed);
    const float d = Hash01(ix + 1, iy + 1, seed);
    return (a + (b - a) * tx) + ((c + (d - c) * tx) - (a + (b - a) * tx)) * ty;
}

/// Cell coordinates to screen pixels, kept on the paper.
struct Painter
{
    OverlayBatch* b = nullptr;
    const MapFrame* f = nullptr;
    const town::Plan* plan = nullptr;
    float X(float ci) const
    {
        const float x = f->px + (plan->x0 + ci * plan->cell - f->wx0) * f->Scale();
        return std::clamp(x, f->px, f->px + f->size);
    }
    float Y(float cj) const
    {
        const float y = f->py + (f->wz1 - (plan->z0 + cj * plan->cell)) * f->Scale();
        return std::clamp(y, f->py, f->py + f->size);
    }
};

/// Fills where a field of cells is at least `thr`. `cells` is W x H values (row by row from the south); cell (x, y)
/// covers the plan cells from (ci0 + x * step, cj0 + y * step) on, `step` of them on a side; `outside` is the value
/// beyond the field. The value at a corner is the mean of the 4 cells that meet there, and the edge is cut along `thr`
/// between corners: a straight edge of cells stays where it is, a staircase becomes a slope and a corner is cut. Whole
/// cells are joined into rectangles (along a row, and then up the rows that have the same run), the cut ones are small
/// polygons. Every shared edge is computed from the same numbers, so there are no cracks.
inline void FillField(const Painter& p, const float* cells, int W, int H, int ci0, int cj0, int step, float outside,
                      float thr, const OverlayColor& colour, std::vector<float>& corner)
{
    if (W <= 0 || H <= 0 || step <= 0)
    {
        return;
    }
    const int VW = W + 1;
    const float fs = static_cast<float>(step);
    const auto cell = [&](int x, int y) -> float
    {
        return (x < 0 || y < 0 || x >= W || y >= H)
                   ? outside
                   : cells[static_cast<std::size_t>(y) * static_cast<std::size_t>(W) + static_cast<std::size_t>(x)];
    };
    corner.resize(static_cast<std::size_t>(VW) * static_cast<std::size_t>(H + 1));
    for (int b = 0; b <= H; ++b)
    {
        for (int a = 0; a <= W; ++a)
        {
            corner[static_cast<std::size_t>(b) * static_cast<std::size_t>(VW) + static_cast<std::size_t>(a)] =
                0.25f * (cell(a - 1, b - 1) + cell(a, b - 1) + cell(a - 1, b) + cell(a, b));
        }
    }
    const auto vert = [&](int a, int b)
    { return corner[static_cast<std::size_t>(b) * static_cast<std::size_t>(VW) + static_cast<std::size_t>(a)]; };
    struct Run
    {
        int a0;
        int a1;
        int b0;
    };
    std::vector<Run> open;
    std::vector<Run> runs;
    std::vector<Run> next;
    const auto emitRect = [&](const Run& r, int b1)
    {
        const float xa = p.X(static_cast<float>(ci0) + static_cast<float>(r.a0) * fs);
        const float xb = p.X(static_cast<float>(ci0) + static_cast<float>(r.a1) * fs);
        const float yt = p.Y(static_cast<float>(cj0) + static_cast<float>(b1) * fs);
        const float yb = p.Y(static_cast<float>(cj0) + static_cast<float>(r.b0) * fs);
        p.b->AddRect(xa, yt, xb - xa, yb - yt, colour);
    };
    for (int b = 0; b < H; ++b)
    {
        runs.clear();
        int runStart = -1;
        for (int a = 0; a < W; ++a)
        {
            const float v[4] = {vert(a, b), vert(a + 1, b), vert(a + 1, b + 1), vert(a, b + 1)}; // sw se ne nw
            const bool in[4] = {v[0] >= thr, v[1] >= thr, v[2] >= thr, v[3] >= thr};
            const int count = (in[0] ? 1 : 0) + (in[1] ? 1 : 0) + (in[2] ? 1 : 0) + (in[3] ? 1 : 0);
            if (count == 4)
            {
                if (runStart < 0)
                {
                    runStart = a;
                }
                continue;
            }
            if (runStart >= 0)
            {
                runs.push_back({runStart, a, b});
                runStart = -1;
            }
            if (count == 0)
            {
                continue;
            }
            // the polygon of the corners at or above thr, and the places where its edge crosses the cell's edges
            static constexpr float cx[4] = {0.0f, 1.0f, 1.0f, 0.0f};
            static constexpr float cy[4] = {0.0f, 0.0f, 1.0f, 1.0f};
            float qx[8];
            float qy[8];
            int n = 0;
            for (int k = 0; k < 4; ++k)
            {
                const int k2 = (k + 1) % 4;
                if (in[k])
                {
                    qx[n] = cx[k];
                    qy[n] = cy[k];
                    ++n;
                }
                if (in[k] != in[k2])
                {
                    // always from the lower corner of the edge to the higher, so the cell next door finds the same
                    // place
                    const bool forward = (k == 0 || k == 1);
                    const int lo = forward ? k : k2;
                    const int hi = forward ? k2 : k;
                    const float t = (thr - v[lo]) / (v[hi] - v[lo]);
                    qx[n] = cx[lo] + (cx[hi] - cx[lo]) * t;
                    qy[n] = cy[lo] + (cy[hi] - cy[lo]) * t;
                    ++n;
                }
            }
            for (int k = 0; k < n; ++k)
            {
                qx[k] = p.X(static_cast<float>(ci0) + (static_cast<float>(a) + qx[k]) * fs);
                qy[k] = p.Y(static_cast<float>(cj0) + (static_cast<float>(b) + qy[k]) * fs);
            }
            for (int k = 1; k + 1 < n; ++k)
            {
                p.b->AddTriangle(qx[0], qy[0], qx[k], qy[k], qx[k + 1], qy[k + 1], colour);
            }
        }
        if (runStart >= 0)
        {
            runs.push_back({runStart, W, b});
        }
        // a run that is the same as one of the row below goes on up; the others are drawn now
        next.clear();
        std::size_t oi = 0;
        for (Run& r : runs)
        {
            while (oi < open.size() && (open[oi].a0 < r.a0 || (open[oi].a0 == r.a0 && open[oi].a1 < r.a1)))
            {
                emitRect(open[oi], b);
                ++oi;
            }
            if (oi < open.size() && open[oi].a0 == r.a0 && open[oi].a1 == r.a1)
            {
                r.b0 = open[oi].b0;
                ++oi;
            }
            next.push_back(r);
        }
        for (; oi < open.size(); ++oi)
        {
            emitRect(open[oi], b);
        }
        open.swap(next);
    }
    for (const Run& r : open)
    {
        emitRect(r, H);
    }
}
} // namespace dl::map_detail
