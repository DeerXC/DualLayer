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

/// A ring in pencil round (x, y), a little open like one drawn by hand.
inline void DrawPencilRing(OverlayBatch& b, float x, float y, float r, float width)
{
    constexpr int kSteps = 20;
    constexpr float kTurn = 6.0f; // UNITS: radians: a little less than the whole round
    const auto at = [&](int k, float& px, float& py)
    {
        const float a = 0.6f + kTurn * static_cast<float>(k) / static_cast<float>(kSteps);
        const float hand = r * (1.0f + 0.05f * std::sin(2.0f * a + 0.7f)); // not quite round
        px = x + hand * std::cos(a);
        py = y + hand * std::sin(a);
    };
    for (int k = 0; k < kSteps; ++k)
    {
        float x0 = 0.0f, y0 = 0.0f, x1 = 0.0f, y1 = 0.0f;
        at(k, x0, y0);
        at(k + 1, x1, y1);
        b.AddLine(x0, y0, x1, y1, width, {0.22f, 0.20f, 0.20f, 0.9f});
    }
}

/// The things that change, in the state they are in now: the footprint of every box of that state that stands in the
/// island of the evening. A thing in its second state has a pale outline. A thing that is not there yet, a paper to take and a
/// mark to read are not drawn: the map shows the town, not what there is to find in it.
inline void DrawThings(OverlayBatch& b, const MapScene& s, const MapFrame& f, float u)
{
    if (s.town == nullptr || !s.town->plan.Valid())
    {
        return;
    }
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
            if (box.state != state || (box.states & scene::kEvening) == 0u)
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
            const OverlayColor ink{0.55f, 0.22f, 0.04f, 0.92f};
            b.AddTriangle(sx[0], sy[0], sx[1], sy[1], sx[2], sy[2], ink);
            b.AddTriangle(sx[0], sy[0], sx[2], sy[2], sx[3], sy[3], ink);
            if (state == 1)
            {
                const OverlayColor edge{0.98f, 0.94f, 0.80f, 0.95f};
                const float t = std::max(1.0f, 0.5f * u);
                for (int k = 0; k < 4; ++k)
                {
                    b.AddLine(sx[k], sy[k], sx[(k + 1) % 4], sy[(k + 1) % 4], t, edge);
                }
            }
        }
    }
}
} // namespace dl::map_detail
