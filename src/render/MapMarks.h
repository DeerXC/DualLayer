// MapMarks.h - the marks drawn over the ink of the map every frame (render/MapView.h): the shapes of the markers the
// player sets (MarkerShape, DrawMarker) and the things that change, in the state they are in now (DrawThings).
#pragma once

#include "render/MapPaint.h"

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace dl::map_detail
{
/// A shape of a marker as points round (0, 0), radius r.
struct ShapePoints
{
    float x[12];
    float y[12];
    int n = 0;
};

inline ShapePoints MarkerShape(int type, float r)
{
    ShapePoints s{};
    const auto add = [&](float x, float y)
    {
        s.x[s.n] = x;
        s.y[s.n] = y;
        ++s.n;
    };
    switch (type)
    {
    case 1: // diamond
        add(0.0f, -1.25f * r);
        add(r, 0.0f);
        add(0.0f, 1.25f * r);
        add(-r, 0.0f);
        break;
    case 2: // round
        for (int k = 0; k < 12; ++k)
        {
            const float a = 6.2831853f * static_cast<float>(k) / 12.0f;
            add(std::sin(a) * r, -std::cos(a) * r);
        }
        break;
    case 3: // triangle
        add(0.0f, -1.2f * r);
        add(1.1f * r, 0.8f * r);
        add(-1.1f * r, 0.8f * r);
        break;
    case 4: // square
        add(-0.95f * r, -0.95f * r);
        add(0.95f * r, -0.95f * r);
        add(0.95f * r, 0.95f * r);
        add(-0.95f * r, 0.95f * r);
        break;
    default: // star (type 5)
        for (int k = 0; k < 10; ++k)
        {
            const float a = 6.2831853f * static_cast<float>(k) / 10.0f;
            const float rr = (k % 2 == 0 ? 1.3f : 0.55f) * r;
            add(std::sin(a) * rr, -std::cos(a) * rr);
        }
        break;
    }
    return s;
}

/// One marker at (mx, my): type 0 is a flag on a stem, the others a shape with a dark edge.
inline void DrawMarker(OverlayBatch& b, int type, float mx, float my, float u, const OverlayColor& ink)
{
    const OverlayColor edge{0.10f, 0.09f, 0.09f, ink.a};
    if (type <= 0)
    {
        b.AddLine(mx, my, mx, my - 9.0f * u, std::max(1.0f, 0.8f * u), {0.12f, 0.12f, 0.14f, ink.a});
        b.AddTriangle(mx, my - 9.0f * u, mx + 6.5f * u, my - 6.8f * u, mx, my - 4.6f * u, ink);
        return;
    }
    const auto fan = [&](float r, const OverlayColor& c)
    {
        const ShapePoints sp = MarkerShape(type, r);
        for (int k = 0; k < sp.n; ++k)
        {
            const int k2 = (k + 1) % sp.n;
            b.AddTriangle(mx, my, mx + sp.x[k], my + sp.y[k], mx + sp.x[k2], my + sp.y[k2], c);
        }
    };
    fan(5.0f * u, edge);
    fan(3.7f * u, ink);
}

/// The things that change, in the state they are in now: the footprint of every box of that state, in the moment the
/// box belongs to (the sheet on top is drawn strongly, the other one faintly), only where the player has seen the
/// place. A thing in its second state has a pale outline. A thing that is not there yet, a paper to take and a mark to
/// read are not drawn: the map shows the town, not what there is to find in it.
inline void DrawThings(OverlayBatch& b, const MapScene& s, const MapFrame& f, float u, int top)
{
    if (s.town == nullptr || s.memory == nullptr || !s.town->plan.Valid())
    {
        return;
    }
    const town::Plan& plan = s.town->plan;
    const std::size_t n = std::min(s.town->things.size(), s.thingOpen.size());
    const auto clampX = [&](float x) { return std::clamp(x, f.px, f.px + f.size); };
    const auto clampY = [&](float y) { return std::clamp(y, f.py, f.py + f.size); };
    for (std::size_t i = 0; i < n; ++i)
    {
        const town::ThingDef& thing = s.town->things[i];
        if (s.thingGone[i] || thing.verb == town::Verb::Take || thing.verb == town::Verb::Read)
        {
            continue;
        }
        const std::uint8_t state = s.thingOpen[i] ? 1 : 0;
        for (const town::ThingBox& box : thing.boxes)
        {
            if (box.state != state || !s.memory->Seen(plan.CellX(box.centre.x), plan.CellZ(box.centre.z)))
            {
                continue;
            }
            const float c = std::cos(box.yaw);
            const float sn = std::sin(box.yaw);
            // never smaller than a few pixels: a crate of 1.2 m would be a dot
            const float minHalf = 1.6f * u / f.Scale();
            const float hx = std::max(box.half.x, minHalf);
            const float hz = std::max(box.half.z, minHalf);
            float sx[4];
            float sy[4];
            const float lx[4] = {-hx, hx, hx, -hx};
            const float lz[4] = {-hz, -hz, hz, hz};
            for (int k = 0; k < 4; ++k)
            {
                f.ToScreen(box.centre.x + lx[k] * c - lz[k] * sn, box.centre.z + lx[k] * sn + lz[k] * c, sx[k], sy[k]);
                sx[k] = clampX(sx[k]);
                sy[k] = clampY(sy[k]);
            }
            for (int pass = 0; pass < 2; ++pass)
            {
                const int world = pass == 0 ? 1 - top : top; // the sheet underneath first, the one on top over it
                if ((box.worlds & (1u << world)) == 0u)
                {
                    continue;
                }
                const bool onTop = world == top;
                OverlayColor ink =
                    world == 0 ? OverlayColor{0.55f, 0.22f, 0.04f, 1.0f} : OverlayColor{0.04f, 0.22f, 0.50f, 1.0f};
                ink.a = onTop ? 0.92f : 0.30f;
                b.AddTriangle(sx[0], sy[0], sx[1], sy[1], sx[2], sy[2], ink);
                b.AddTriangle(sx[0], sy[0], sx[2], sy[2], sx[3], sy[3], ink);
                if (state == 1)
                {
                    const OverlayColor edge{0.98f, 0.94f, 0.80f, onTop ? 0.95f : 0.35f};
                    const float t = std::max(1.0f, 0.5f * u);
                    for (int k = 0; k < 4; ++k)
                    {
                        b.AddLine(sx[k], sy[k], sx[(k + 1) % 4], sy[(k + 1) % 4], t, edge);
                    }
                }
            }
        }
    }
}
} // namespace dl::map_detail
