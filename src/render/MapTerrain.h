// MapTerrain.h - the ink and the fog of the map (render/MapView.h): the sheets of the plan of both moments where the
// player has seen the cells, then the clouds of fog over the rest (BuildTerrain). The part that costs: BuildMap keeps
// it in a MapCache and makes it again only when what it shows changes.
#pragma once

#include "render/MapPaint.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace dl::map_detail
{
/// The ink and the fog, in order: the sheets of the plan where the cells are seen, then the clouds over the rest.
inline void BuildTerrain(OverlayBatch& out, const MapScene& s, const MapFrame& f)
{
    const town::Plan& plan = s.town->plan;
    if (!plan.Valid())
    {
        return;
    }
    const Painter p{&out, &f, &plan};
    const int top = s.top == 1 ? 1 : 0;
    const int bottom = 1 - top;
    // the ink is cut on a grid of `lod` plan cells a side when the window holds many cells (the whole town: 2 x 2): the
    // shapes are smooth either way, and the polygons are fewer
    const int lod = std::clamp(static_cast<int>(std::ceil(f.extent / plan.cell / 256.0f)), 1, 4);
    const int margin = 2 * lod;
    const int wi0 = plan.CellX(f.wx0) - margin;
    const int wi1 = plan.CellX(f.wx0 + f.extent) + margin;
    const int wj0 = plan.CellZ(f.wz1 - f.extent) - margin;
    const int wj1 = plan.CellZ(f.wz1) + margin;
    const int W = wi1 - wi0 + 1;
    const int H = wj1 - wj0 + 1;
    if (W <= 0 || H <= 0 || W > 4096 || H > 4096)
    {
        return;
    }
    const std::size_t cells = static_cast<std::size_t>(W) * static_cast<std::size_t>(H);

    // ---- the fog field: 1 where nothing is seen, 0 where it is, a soft edge between; the edge is made uneven by
    // noise, and only the edge (so that the middle of what is seen stays clear)
    const int R = std::clamp(static_cast<int>(std::lround(kFeatherMetres / plan.cell)), 0, 8);
    const int PW = W + 2 * R;
    const int PH = H + 2 * R;
    const auto unseen = [&](int i, int j) -> double
    {
        // beyond the plan the edge cell counts: the fog (or the clear) goes on to the edge of the paper
        i = std::clamp(i, 0, plan.nx - 1);
        j = std::clamp(j, 0, plan.nz - 1);
        return (s.memory != nullptr && s.memory->Seen(i, j)) ? 0.0 : 1.0;
    };
    std::vector<float> fog(cells);
    if (R == 0)
    {
        for (int y = 0; y < H; ++y)
        {
            for (int x = 0; x < W; ++x)
            {
                fog[static_cast<std::size_t>(y) * W + x] = static_cast<float>(unseen(wi0 + x, wj0 + y));
            }
        }
    }
    else
    {
        std::vector<double> sat(static_cast<std::size_t>(PW + 1) * static_cast<std::size_t>(PH + 1), 0.0);
        for (int b = 0; b < PH; ++b)
        {
            double row = 0.0;
            for (int a = 0; a < PW; ++a)
            {
                row += unseen(wi0 - R + a, wj0 - R + b);
                sat[static_cast<std::size_t>(b + 1) * (PW + 1) + (a + 1)] =
                    sat[static_cast<std::size_t>(b) * (PW + 1) + (a + 1)] + row;
            }
        }
        const double norm = 1.0 / static_cast<double>((2 * R + 1) * (2 * R + 1));
        const auto S = [&](int a, int b) { return sat[static_cast<std::size_t>(b) * (PW + 1) + a]; };
        for (int y = 0; y < H; ++y)
        {
            for (int x = 0; x < W; ++x)
            {
                const double sum =
                    S(x + 2 * R + 1, y + 2 * R + 1) - S(x, y + 2 * R + 1) - S(x + 2 * R + 1, y) + S(x, y);
                fog[static_cast<std::size_t>(y) * W + x] = static_cast<float>(sum * norm);
            }
        }
    }
    std::vector<float> wisp(cells, 0.0f);
    for (int y = 0; y < H; ++y)
    {
        for (int x = 0; x < W; ++x)
        {
            const int i = wi0 + x;
            const int j = wj0 + y;
            const float c = static_cast<float>(plan.cell);
            const float wx =
                static_cast<float>(i) * c; // noise in metres from the plan's corner: the same at every zoom
            const float wz = static_cast<float>(j) * c;
            const float n = 0.6f * ValueNoise(wx / 5.0f, wz / 5.0f, 1u) + 0.4f * ValueNoise(wx / 2.2f, wz / 2.2f, 2u);
            float& v = fog[static_cast<std::size_t>(y) * W + x];
            v += 0.25f * n * std::min(1.0f, v * 6.0f);
            wisp[static_cast<std::size_t>(y) * W + x] =
                v >= 0.92f
                    ? (0.7f * ValueNoise(wx / 30.0f, wz / 30.0f, 5u) + 0.3f * ValueNoise(wx / 12.0f, wz / 12.0f, 6u))
                    : 0.0f;
        }
    }

    // ---- the ink of the two sheets, only where the cells are seen
    const auto floorDiv = [](int a, int b) { return a >= 0 ? a / b : -((-a + b - 1) / b); };
    const int ci0 =
        floorDiv(wi0, lod) * lod; // the coarse grid starts at a multiple of lod, so it does not move with the window
    const int cj0 = floorDiv(wj0, lod) * lod;
    const int CW = (wi1 - ci0) / lod + 1;
    const int CH = (wj1 - cj0) / lod + 1;
    const float share = 1.0f / static_cast<float>(lod * lod);
    std::vector<float> corner;
    std::vector<std::int16_t> codes(cells);
    std::vector<float> grid(static_cast<std::size_t>(CW) * static_cast<std::size_t>(CH));
    for (int pass = 0; pass < 2; ++pass)
    {
        int present[2][5] = {};
        for (int y = 0; y < H; ++y)
        {
            for (int x = 0; x < W; ++x)
            {
                const int i = wi0 + x;
                const int j = wj0 + y;
                int code = 0;
                if (plan.In(i, j) && fog[static_cast<std::size_t>(y) * W + x] < kVisibleBelow)
                {
                    const int a = plan.At(0, i, j);
                    const int c = plan.At(1, i, j);
                    if (s.mode == 1 && a == c)
                    {
                        code = 0;
                    }
                    else if (a == c)
                    {
                        code = pass == 0 ? a : 0; // in both moments, the same: one neutral ink
                    }
                    else
                    {
                        const int world = pass == 0 ? bottom : top;
                        const int cls = world == 0 ? a : c;
                        code = cls != 0 ? (0x100 | (world << 4) | cls) : 0;
                    }
                }
                codes[static_cast<std::size_t>(y) * W + x] = static_cast<std::int16_t>(code);
                if (code > 0 && code < 0x100)
                {
                    present[0][code & 7] = 1;
                }
                else if (code >= 0x100)
                {
                    present[1][code & 7] = 1;
                }
            }
        }
        for (int kind = 0; kind < 2; ++kind)
        {
            for (int cls = 1; cls < town::kPlanClassCount; ++cls)
            {
                if (present[kind][cls] == 0)
                {
                    continue;
                }
                const int world = pass == 0 ? bottom : top;
                const int want = kind == 0 ? cls : (0x100 | (world << 4) | cls);
                std::fill(grid.begin(), grid.end(), 0.0f);
                for (int y = 0; y < H; ++y)
                {
                    const std::size_t rowBase =
                        static_cast<std::size_t>(((wj0 + y) - cj0) / lod) * static_cast<std::size_t>(CW);
                    for (int x = 0; x < W; ++x)
                    {
                        if (codes[static_cast<std::size_t>(y) * static_cast<std::size_t>(W) +
                                  static_cast<std::size_t>(x)] == want)
                        {
                            grid[rowBase + static_cast<std::size_t>(((wi0 + x) - ci0) / lod)] += share;
                        }
                    }
                }
                const OverlayColor ink = kind == 0 ? Neutral(cls) : OfMoment(cls, world, pass == 0 ? 0.70f : 1.0f);
                FillField(p, grid.data(), CW, CH, ci0, cj0, lod, 0.0f,
                          cls == town::kPlanCliff ? kCliffLevel : kInkLevel, ink, corner);
            }
        }
    }

    // ---- the fog: soft layers, thin at the edge and thick inside, then lighter and darker wisps on the thick part
    const OverlayColor base =
        top == 0 ? OverlayColor{0.62f, 0.54f, 0.68f, 1.0f} : OverlayColor{0.38f, 0.52f, 0.62f, 1.0f};
    const OverlayColor pale =
        top == 0 ? OverlayColor{0.86f, 0.80f, 0.90f, 1.0f} : OverlayColor{0.72f, 0.86f, 0.94f, 1.0f};
    const OverlayColor deep =
        top == 0 ? OverlayColor{0.40f, 0.32f, 0.50f, 1.0f} : OverlayColor{0.18f, 0.30f, 0.42f, 1.0f};
    const float thr[4] = {0.12f, 0.32f, 0.55f, 0.80f};
    const float alpha[4] = {0.20f, 0.26f, 0.40f, 0.88f};
    for (int k = 0; k < 4; ++k)
    {
        OverlayColor c = base;
        c.a = alpha[k];
        FillField(p, fog.data(), W, H, wi0, wj0, 1, 0.0f, thr[k], c, corner);
    }
    std::vector<float> mist(cells);
    for (std::size_t k = 0; k < cells; ++k)
    {
        mist[k] = wisp[k] > 0.0f ? wisp[k] : 0.0f;
    }
    OverlayColor c = pale;
    c.a = 0.10f;
    FillField(p, mist.data(), W, H, wi0, wj0, 1, 0.0f, 0.64f, c, corner);
    for (std::size_t k = 0; k < cells; ++k)
    {
        mist[k] = wisp[k] > 0.0f ? 1.0f - wisp[k] : 0.0f;
    }
    c = deep;
    c.a = 0.07f;
    FillField(p, mist.data(), W, H, wi0, wj0, 1, 0.0f, 0.66f, c, corner);
}
} // namespace dl::map_detail
