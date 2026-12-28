// MapTerrain.h - the ink of the map (render/MapView.h): the plan of the whole island, one ink for each class of cell
// (BuildTerrain). The part that costs: BuildMap keeps it in a MapCache and makes it again only when what it shows
// changes.
#pragma once

#include "render/MapPaint.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace dl::map_detail
{
/// The ink of the plan, a smooth shape for each class of cell.
inline void BuildTerrain(OverlayBatch& out, const MapScene& s, const MapFrame& f)
{
    const town::Plan& plan = s.town->plan;
    if (!plan.Valid())
    {
        return;
    }
    const Painter p{&out, &f, &plan};
    // the ink is cut on a grid of `lod` plan cells a side when the window holds many cells (the whole town: 2 x 2): the
    // shapes are smooth either way, and the polygons are fewer
    const int lod = std::clamp(static_cast<int>(std::ceil(f.extent / plan.cell / 256.0f)), 1, 4);
    const int margin = 2 * lod;
    const int wi0 = plan.CellX(f.wx0) - margin;
    const int wi1 = plan.CellX(f.wx0 + f.extent) + margin;
    const int wj0 = plan.CellZ(f.wz1 - f.Down()) - margin;
    const int wj1 = plan.CellZ(f.wz1) + margin;
    const int W = wi1 - wi0 + 1;
    const int H = wj1 - wj0 + 1;
    if (W <= 0 || H <= 0 || W > 4096 || H > 4096)
    {
        return;
    }
    const std::size_t cells = static_cast<std::size_t>(W) * static_cast<std::size_t>(H);
    const auto floorDiv = [](int a, int b) { return a >= 0 ? a / b : -((-a + b - 1) / b); };
    const int ci0 =
        floorDiv(wi0, lod) * lod; // the coarse grid starts at a multiple of lod, so it does not move with the window
    const int cj0 = floorDiv(wj0, lod) * lod;
    const int CW = (wi1 - ci0) / lod + 1;
    const int CH = (wj1 - cj0) / lod + 1;
    const float share = 1.0f / static_cast<float>(lod * lod);
    std::vector<float> corner;
    std::vector<std::uint8_t> codes(cells);
    std::vector<float> grid(static_cast<std::size_t>(CW) * static_cast<std::size_t>(CH));
    bool present[town::kPlanClassCount] = {};
    for (int y = 0; y < H; ++y)
    {
        for (int x = 0; x < W; ++x)
        {
            const int i = wi0 + x;
            const int j = wj0 + y;
            const std::uint8_t code = plan.In(i, j) ? plan.At(i, j) : static_cast<std::uint8_t>(town::kPlanWater); // the sea goes on past the plan
            codes[static_cast<std::size_t>(y) * W + x] = code;
            present[code] = true;
        }
    }
    for (int cls = 1; cls < town::kPlanClassCount; ++cls)
    {
        if (!present[cls])
        {
            continue;
        }
        std::fill(grid.begin(), grid.end(), 0.0f);
        for (int y = 0; y < H; ++y)
        {
            const std::size_t rowBase = static_cast<std::size_t>(((wj0 + y) - cj0) / lod) * static_cast<std::size_t>(CW);
            for (int x = 0; x < W; ++x)
            {
                if (codes[static_cast<std::size_t>(y) * static_cast<std::size_t>(W) + static_cast<std::size_t>(x)] == cls)
                {
                    grid[rowBase + static_cast<std::size_t>(((wi0 + x) - ci0) / lod)] += share;
                }
            }
        }
        FillField(p, grid.data(), CW, CH, ci0, cj0, lod, 0.0f, cls == town::kPlanCliff ? kCliffLevel : kInkLevel,
                  Neutral(cls), corner);
    }
}
} // namespace dl::map_detail
