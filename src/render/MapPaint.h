// MapPaint.h - the tools the drawing of the map (render/MapView.h) is made with: the sizes of the window and the levels
// of the ink, the inks, and FillField, which fills a field of cells as a smooth shape (corners averaged, the edge cut
// along a level: no staircase of cells). Used by render/MapTerrain.h and render/MapMarks.h.
#pragma once

#include "render/MapTypes.h"

#include <algorithm>
#include <cstdint>
#include <vector>

namespace dl::map_detail
{
inline constexpr float kMinExtent = 90.0f;     ///< UNITS: metres: an unzoomed window is never smaller than this
inline constexpr float kMinZoomExtent = 24.0f; ///< UNITS: metres: the closest zoom
inline constexpr float kPlanMargin = 2.0f;     ///< UNITS: metres of paper round the plan
inline constexpr float kMargin = 14.0f;        ///< UNITS: metres round the player and the markers (no plan)
inline constexpr float kMaxZoom = 4.0f;
inline constexpr float kInkLevel = 0.46f; ///< the ink is cut where the averaged coverage is at least this
inline constexpr float kCliffLevel =
    0.64f; ///< the cliff is cut higher: the thin streaks of steep ground the plan holds vanish

/// The warm colour of the frame of the paper.
inline OverlayColor Warm(float a)
{
    return {0.86f, 0.38f, 0.10f, a};
}

/// The ink of a class of the plan.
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

/// The colour of the shapes of the markers.
inline OverlayColor MarkerInk(float alpha)
{
    return {0.92f, 0.46f, 0.08f, alpha};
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

/// The values at the corners of W x H cells into `corner`, (W + 1) x (H + 1) of them: each the mean of the 4 cells that
/// meet there, `outside` beyond the field.
inline void CornerMeans(const float* cells, int W, int H, float outside, std::vector<float>& corner)
{
    const int VW = W + 1;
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
}

/// Where a field lies: its corner (a, b) in cells of the plan, then on the screen.
struct FieldPlace
{
    const Painter* p = nullptr;
    int ci0 = 0;
    int cj0 = 0;
    float step = 1.0f; ///< cells of the plan on a side of a cell of the field
    float X(float a) const
    {
        return p->X(static_cast<float>(ci0) + a * step);
    }
    float Y(float b) const
    {
        return p->Y(static_cast<float>(cj0) + b * step);
    }
};

/// The corners of a cell, round it, so that two neighbours in the list share an edge.
enum CellCorner
{
    kSouthWest,
    kSouthEast,
    kNorthEast,
    kNorthWest,
    kCellCorners
};

/// The part of cell (a, b) that is at or above `thr`, as a fan of triangles: `v` holds its corners (CellCorner), some of
/// them below `thr`.
inline void CutCell(const FieldPlace& place, int a, int b, const float (&v)[kCellCorners], float thr, const OverlayColor& colour)
{
    // the polygon of the corners at or above thr, and the places where its edge crosses the cell's edges
    static constexpr float cx[kCellCorners] = {0.0f, 1.0f, 1.0f, 0.0f};
    static constexpr float cy[kCellCorners] = {0.0f, 0.0f, 1.0f, 1.0f};
    float qx[8];
    float qy[8];
    int n = 0;
    for (int k = 0; k < kCellCorners; ++k)
    {
        const int k2 = (k + 1) % kCellCorners;
        const bool in = v[k] >= thr;
        if (in)
        {
            qx[n] = cx[k];
            qy[n] = cy[k];
            ++n;
        }
        if (in != (v[k2] >= thr))
        {
            // always from the lower corner of the edge to the higher, so the cell next door finds the same
            // place
            const bool forward = (k == kSouthWest || k == kSouthEast);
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
        qx[k] = place.X(static_cast<float>(a) + qx[k]);
        qy[k] = place.Y(static_cast<float>(b) + qy[k]);
    }
    for (int k = 1; k + 1 < n; ++k)
    {
        place.p->b->AddTriangle(qx[0], qy[0], qx[k], qy[k], qx[k + 1], qy[k + 1], colour);
    }
}

/// Whole cells joined into rectangles: a run along a row goes on up while the next row has the same run, and is drawn
/// when it ends. WHY: a rectangle for each cell would be most of the vertices of the map.
class RunMerger
{
  public:
    RunMerger(const FieldPlace& place, const OverlayColor& colour) : m_place(place), m_colour(colour)
    {
    }

    /// The cells a0 .. a1 - 1 of row `b` are whole. From west to east within a row.
    void Add(int a0, int a1, int b)
    {
        m_row.push_back({a0, a1, b});
    }

    /// Row `b` is complete: a run that is the same as one of the row below goes on up; the others are drawn now.
    void EndRow(int b)
    {
        m_next.clear();
        std::size_t oi = 0;
        for (Run& r : m_row)
        {
            while (oi < m_open.size() && (m_open[oi].a0 < r.a0 || (m_open[oi].a0 == r.a0 && m_open[oi].a1 < r.a1)))
            {
                Draw(m_open[oi], b);
                ++oi;
            }
            if (oi < m_open.size() && m_open[oi].a0 == r.a0 && m_open[oi].a1 == r.a1)
            {
                r.b0 = m_open[oi].b0;
                ++oi;
            }
            m_next.push_back(r);
        }
        for (; oi < m_open.size(); ++oi)
        {
            Draw(m_open[oi], b);
        }
        m_open.swap(m_next);
        m_row.clear();
    }

    /// After the last of `H` rows: what is still open ends at the edge of the field.
    void Finish(int H)
    {
        for (const Run& r : m_open)
        {
            Draw(r, H);
        }
        m_open.clear();
    }

  private:
    struct Run ///< the cells a0 .. a1 - 1, from row b0 up
    {
        int a0;
        int a1;
        int b0;
    };

    void Draw(const Run& r, int b1) const
    {
        const float xa = m_place.X(static_cast<float>(r.a0));
        const float xb = m_place.X(static_cast<float>(r.a1));
        const float yt = m_place.Y(static_cast<float>(b1));
        const float yb = m_place.Y(static_cast<float>(r.b0));
        m_place.p->b->AddRect(xa, yt, xb - xa, yb - yt, m_colour);
    }

    FieldPlace m_place;
    OverlayColor m_colour;
    std::vector<Run> m_open; ///< of the rows below, not drawn yet
    std::vector<Run> m_row;  ///< of this row
    std::vector<Run> m_next;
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
    CornerMeans(cells, W, H, outside, corner);
    const auto vert = [&](int a, int b)
    { return corner[static_cast<std::size_t>(b) * static_cast<std::size_t>(W + 1) + static_cast<std::size_t>(a)]; };
    const FieldPlace place{&p, ci0, cj0, static_cast<float>(step)};
    RunMerger merger(place, colour);
    for (int b = 0; b < H; ++b)
    {
        int runStart = -1;
        for (int a = 0; a < W; ++a)
        {
            const float v[kCellCorners] = {vert(a, b), vert(a + 1, b), vert(a + 1, b + 1), vert(a, b + 1)};
            int count = 0; // the corners at or above thr
            for (const float value : v)
            {
                count += value >= thr ? 1 : 0;
            }
            if (count == kCellCorners)
            {
                if (runStart < 0)
                {
                    runStart = a;
                }
                continue;
            }
            if (runStart >= 0)
            {
                merger.Add(runStart, a, b);
                runStart = -1;
            }
            if (count > 0)
            {
                CutCell(place, a, b, v, thr, colour);
            }
        }
        if (runStart >= 0)
        {
            merger.Add(runStart, W, b);
        }
        merger.EndRow(b);
    }
    merger.Finish(H);
}
} // namespace dl::map_detail
