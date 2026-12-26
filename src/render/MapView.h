// MapView.h - the map: the plan of the island on a page of the notebook (render/Book.h, docs/DESIGN.md 10.4). Drawn into an OverlayBatch, so
//            it needs no new pass.
// Shapes:    the plan is a grid of 0.5 m cells, but the map never shows the cells: every ink is drawn as a smooth
//            shape (the grid is averaged over 2 x 2 cells and cut along the half level, so a staircase of cells
//            becomes a straight edge and a corner is cut).
// Ink:       the whole island is inked from the first frame: Nagi grew up there and knows all of it. No ring and no
//            mark of a place to go to.
// Holds:     the spots of the photos she has entered and, when help names a place, a circle there (docs/DESIGN.md 10.9),
//            both in pencil; the player (an arrow that points the way the camera looks), the things that change in the
//            state they are in (not the papers and the marks: they are what the player has to find), the markers the
//            player left (six shapes, scene/MapMarkers.h). Never: a corner minimap, a list,
//            or what to do. No words but the keys and the buttons.
// View:      north is up. Zoom 1 shows the whole plan; the player zooms in (up to 4 x) and moves the window.
// Layers:    the ink (the part that costs) is kept in a MapCache and drawn again only when what it shows changes; the
//            marks over it are made every frame.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_map.cpp).
// UNITS: screen pixels for the frame, metres for the world. Plan: x east, z north.
// Files:     the plain data (MapScene, MapFrame, MapOption, MapCache) in render/MapTypes.h; the inks and FillField in
//            render/MapPaint.h; the ink (BuildTerrain) in render/MapTerrain.h; the markers and the things (DrawMarker,
//            DrawThings) in render/MapMarks.h. This file places the paper (ComputeMapFrame, the buttons) and draws the
//            whole map (BuildMap).
#pragma once

#include "core/Text.h"
#include "render/MapMarks.h"
#include "render/MapPaint.h"
#include "render/MapTerrain.h"
#include "render/MapTypes.h"
#include "render/OverlayBatch.h"
#include "scene/Words.h"

#include <algorithm>
#include <cmath>
#include <memory>
#include <vector>

namespace dl
{
inline constexpr float kButtonGap = 0.02f;  ///< between the plan and its buttons, a part of the plan's size
inline constexpr float kButtonPart = 0.25f; ///< a button's width, a part of the plan's size
inline constexpr float kButtonsTop = 22.0f; ///< UNITS: pixels from the plan's top to the first button
inline constexpr float kButtonSpace = 8.0f; ///< UNITS: pixels between two buttons

/// Where the paper goes and what part of the plan it shows. `valid` is false without a town or a screen. With a plan
/// the window shows the whole plan (zoom 1), or a part of it (zoom up to 4), never beyond the plan's edge and its
/// margin.
inline MapFrame ComputeMapFrame(int width, int height, const MapScene& s)
{
    namespace md = map_detail;
    MapFrame f;
    if (s.town == nullptr || width <= 0 || height <= 0)
    {
        return f;
    }
    const town::Plan& plan = s.town->plan;
    const float zoom = std::isfinite(s.zoom) ? std::clamp(s.zoom, 1.0f, md::kMaxZoom) : 1.0f;
    if (plan.Valid())
    {
        const float west = plan.x0 - md::kPlanMargin;
        const float east = plan.x0 + static_cast<float>(plan.nx) * plan.cell + md::kPlanMargin;
        const float south = plan.z0 - md::kPlanMargin;
        const float north = plan.z0 + static_cast<float>(plan.nz) * plan.cell + md::kPlanMargin;
        const float whole = std::max(east - west, north - south);
        f.extent = zoom <= 1.0f ? std::max(whole, md::kMinExtent) : std::max(whole / zoom, md::kMinZoomExtent);
        f.extent = std::min(f.extent, std::max(whole, md::kMinExtent));
        const float panX = std::isfinite(s.panX) ? s.panX : 0.0f;
        const float panZ = std::isfinite(s.panZ) ? s.panZ : 0.0f;
        float cx = 0.5f * (west + east) + panX;
        float cz = 0.5f * (south + north) + panZ;
        if (f.extent <= east - west)
        {
            cx = std::clamp(cx, west + 0.5f * f.extent, east - 0.5f * f.extent);
        }
        else
        {
            cx = 0.5f * (west + east);
        }
        if (f.extent <= north - south)
        {
            cz = std::clamp(cz, south + 0.5f * f.extent, north - 0.5f * f.extent);
        }
        else
        {
            cz = 0.5f * (south + north);
        }
        f.wx0 = cx - 0.5f * f.extent;
        f.wz1 = cz + 0.5f * f.extent;
    }
    else
    {
        // a town without a plan: the window holds the player and the markers
        float x0 = 1.0e9f;
        float x1 = -1.0e9f;
        float z0 = 1.0e9f;
        float z1 = -1.0e9f;
        const auto add = [&](float x, float z)
        {
            x0 = std::min(x0, x);
            x1 = std::max(x1, x);
            z0 = std::min(z0, z);
            z1 = std::max(z1, z);
        };
        add(s.player.x, s.player.z);
        if (s.markers != nullptr)
        {
            for (int k = 0; k < s.markers->MarkerCount(); ++k)
            {
                add(s.markers->Marker(k).x, s.markers->Marker(k).z);
            }
        }
        x0 -= md::kMargin;
        x1 += md::kMargin;
        z0 -= md::kMargin;
        z1 += md::kMargin;
        f.extent = std::max({x1 - x0, z1 - z0, md::kMinExtent});
        f.wx0 = 0.5f * (x0 + x1) - 0.5f * f.extent;
        f.wz1 = 0.5f * (z0 + z1) + 0.5f * f.extent;
    }
    f.page = s.page.w > 0.0f ? s.page : MapPage{0.0f, 0.0f, static_cast<float>(width), static_cast<float>(height)};
    // the plan and the column of buttons side by side in the page, the keys under them
    const float column = kButtonGap + kButtonPart + 0.10f; // and a margin on both sides
    f.size = std::floor(std::min(0.86f * f.page.h, f.page.w / (1.0f + column)));
    f.px = std::floor(f.page.x + 0.5f * (f.page.w - f.size * (1.0f + kButtonGap + kButtonPart)));
    f.py = std::floor(f.page.y + 0.048f * f.page.h);
    f.valid = f.size > 8.0f;
    return f;
}

/// Where button `k` is: x, y, width, height in pixels.
inline void MapOptionRect(const MapFrame& f, int k, float& x, float& y, float& w, float& h)
{
    w = f.size * kButtonPart;
    h = std::max(20.0f, f.size * 0.052f);
    x = f.px + f.size * (1.0f + kButtonGap);
    y = f.py + kButtonsTop + static_cast<float>(k) * (h + kButtonSpace);
}

/// The button under a point of the screen (a MapOption), or -1.
inline int MapOptionAt(const MapFrame& f, float sx, float sy)
{
    if (!f.valid)
    {
        return -1;
    }
    for (int k = 0; k < kOptCount; ++k)
    {
        float x = 0.0f, y = 0.0f, w = 0.0f, h = 0.0f;
        MapOptionRect(f, k, x, y, w, h);
        if (sx >= x && sx <= x + w && sy >= y && sy <= y + h)
        {
            return k;
        }
    }
    return -1;
}

namespace map_detail
{
inline constexpr float kLabelInset = 8.0f; ///< UNITS: pixels from a button's edge to its label
inline constexpr float kLabelRows = 11.0f; ///< a button's height in dots of its label: the letter and the room round it

/// Whether a point of the screen is on the paper, or no more than `m` pixels beside it (below 0: that far inside).
inline bool OnPaper(const MapFrame& f, float x, float y, float m)
{
    return x >= f.px - m && x <= f.px + f.size + m && y >= f.py - m && y <= f.py + f.size + m;
}

/// The ink of the plan. With a `cache` it is made again only when what it shows has changed.
inline void DrawInk(OverlayBatch& b, const MapScene& s, const MapFrame& f, MapCache* cache)
{
    if (cache != nullptr)
    {
        MapCacheKey key;
        key.plan = &s.town->plan;
        key.px = f.px;
        key.py = f.py;
        key.size = f.size;
        key.wx0 = f.wx0;
        key.wz1 = f.wz1;
        key.extent = f.extent;
        if (!cache->layer)
        {
            cache->layer = std::make_unique<OverlayBatch>();
            cache->valid = false;
        }
        if (!cache->valid || !(cache->key == key))
        {
            cache->layer->Clear();
            BuildTerrain(*cache->layer, s, f);
            cache->key = key;
            cache->valid = true;
            ++cache->rebuilds;
        }
        b.Append(*cache->layer);
    }
    else
    {
        BuildTerrain(b, s, f);
    }
}

/// North: a small arrow with its letter, top right.
inline void DrawNorth(OverlayBatch& b, const MapFrame& f, float u)
{
    const float cx = f.px + f.size - 12.0f * u;
    const float cy = f.py + 14.0f * u;
    b.AddTriangle(cx, cy - 7.0f * u, cx + 3.5f * u, cy + 3.0f * u, cx, cy + 1.0f * u, {0.20f, 0.17f, 0.16f, 0.95f});
    b.AddTriangle(cx, cy - 7.0f * u, cx - 3.5f * u, cy + 3.0f * u, cx, cy + 1.0f * u, {0.45f, 0.40f, 0.36f, 0.95f});
    const float text = std::max(2.0f, std::floor(u * 0.8f));
    b.AddText(cx - 0.5f * OverlayBatch::TextWidth("N", text), cy + 5.0f * u, text, "N",
              {0.20f, 0.17f, 0.16f, 0.95f});
}

/// The little papers of the words on the plan, UNITS: pixels. A word that would leave the plan or touch an earlier one is left out; zoomed
/// in, the places are farther apart and it comes.
struct MapLabels
{
    struct Box
    {
        float x0, y0, x1, y1;
    };
    std::vector<Box> taken;

    bool Take(const MapFrame& f, const Box& box)
    {
        const bool leaves = box.x0 < f.px || box.x1 > f.px + f.size || box.y0 < f.py || box.y1 > f.py + f.size;
        const bool touches = std::any_of(taken.begin(), taken.end(), [&box](const Box& t)
                                         { return box.x0 < t.x1 && box.x1 > t.x0 && box.y0 < t.y1 && box.y1 > t.y0; });
        if (leaves || touches)
        {
            return false;
        }
        taken.push_back(box);
        return true;
    }
};

/// The names of places, printed: each centred on its place, on a little paper of its own. Returns how many are there.
inline int DrawNames(OverlayBatch& b, const MapScene& s, const MapFrame& f, float u, MapLabels& labels)
{
    const float text = std::max(1.0f, std::floor(0.8f * u));
    const float high = OverlayBatch::TextHeight(text);
    for (const MapSpot& name : s.names)
    {
        float x = 0.0f;
        float y = 0.0f;
        f.ToScreen(name.x, name.z, x, y);
        const float half = 0.5f * OverlayBatch::TextWidth(name.id.c_str(), text) + text;
        const MapLabels::Box box{x - half, y - 0.5f * high - text, x + half, y + 0.5f * high + text};
        if (!labels.Take(f, box))
        {
            continue;
        }
        b.AddRect(box.x0, box.y0, box.x1 - box.x0, box.y1 - box.y0, {0.94f, 0.90f, 0.80f, 0.75f});
        b.AddText(std::floor(box.x0 + text), std::floor(box.y0 + text), text, name.id.c_str(), {0.20f, 0.17f, 0.16f, 1.0f});
    }
    return static_cast<int>(labels.taken.size());
}

/// The markers, each in the shape the player chose.
inline void DrawMarkers(OverlayBatch& b, const MapScene& s, const MapFrame& f, float u)
{
    if (s.markers == nullptr)
    {
        return;
    }
    for (int k = 0; k < s.markers->MarkerCount(); ++k)
    {
        const town::MapMarker& m = s.markers->Marker(k);
        float mx = 0.0f;
        float my = 0.0f;
        f.ToScreen(m.x, m.z, mx, my);
        if (OnPaper(f, mx, my, 0.0f))
        {
            DrawMarker(b, m.type, mx, my, u, MarkerInk(1.0f));
        }
    }
}

/// The player: an arrow that points where the camera looks.
inline void DrawPlayerArrow(OverlayBatch& b, const MapScene& s, const MapFrame& f, float u)
{
    float ax = 0.0f;
    float ay = 0.0f;
    f.ToScreen(s.player.x, s.player.z, ax, ay);
    if (OnPaper(f, ax, ay, 0.0f))
    {
        const float dx = std::sin(s.yaw);
        const float dy = -std::cos(s.yaw);
        const float nx = -dy;
        const float ny = dx;
        const auto arrow = [&](float k, const OverlayColor& c)
        {
            b.AddTriangle(ax + dx * 8.0f * u * k, ay + dy * 8.0f * u * k,
                          ax - dx * 5.0f * u * k + nx * 5.0f * u * k, ay - dy * 5.0f * u * k + ny * 5.0f * u * k,
                          ax - dx * 2.0f * u * k, ay - dy * 2.0f * u * k, c);
            b.AddTriangle(ax + dx * 8.0f * u * k, ay + dy * 8.0f * u * k,
                          ax - dx * 5.0f * u * k - nx * 5.0f * u * k, ay - dy * 5.0f * u * k - ny * 5.0f * u * k,
                          ax - dx * 2.0f * u * k, ay - dy * 2.0f * u * k, c);
        };
        arrow(1.35f, {0.96f, 0.94f, 0.88f, 1.0f});
        arrow(1.0f, {0.60f, 0.10f, 0.08f, 1.0f});
    }
}

/// Her pencil: the photos entered and the place of help when stuck. The number of a photo stands to the right of its ring, to the left where
/// that is taken, and is left out where both are; the ring always stays.
inline void DrawPencil(OverlayBatch& b, const MapScene& s, const MapFrame& f, float u, MapLabels& labels)
{
    const float pencil = std::max(1.0f, 0.5f * u);
    const float text = std::max(1.0f, std::floor(0.8f * u));
    for (const MapSpot& spot : s.spots)
    {
        float x = 0.0f;
        float y = 0.0f;
        f.ToScreen(spot.x, spot.z, x, y);
        if (OnPaper(f, x, y, -12.0f * u))
        {
            constexpr float kRing = 12.0f; // wider than the arrow (10.8)
            DrawPencilRing(b, x, y, kRing * u, 2.0f * pencil);
            const float w = OverlayBatch::TextWidth(spot.id.c_str(), text);
            const float h = OverlayBatch::TextHeight(text);
            for (const float left : {x + (kRing + 1.0f) * u, x - (kRing + 1.0f) * u - w})
            {
                if (labels.Take(f, {left - text, y - 0.5f * h - text, left + w + text, y + 0.5f * h + text}))
                {
                    b.AddRect(left - text, y - 0.5f * h - text, w + 2.0f * text, h + 2.0f * text, {0.94f, 0.90f, 0.80f, 0.9f});
                    b.AddText(left, y - 0.5f * h, text, spot.id.c_str(), {0.22f, 0.20f, 0.20f, 1.0f});
                    break;
                }
            }
        }
    }
    float x = 0.0f;
    float y = 0.0f;
    f.ToScreen(s.circleX, s.circleZ, x, y);
    if (s.circle && OnPaper(f, x, y, -16.0f * u))
    {
        DrawPencilRing(b, x, y, 16.0f * u, 2.0f * pencil);
    }
}

/// The buttons beside the paper: clickable, so the mouse does all of it.
inline void DrawButtons(OverlayBatch& b, const MapScene& s, const MapFrame& f)
{
    const char* labels[kOptCount] = {text::Say(words::kOptZoomIn), text::Say(words::kOptZoomOut),
                                     text::Say(words::kOptCenter), text::Say(words::kOptMark)};
    for (int k = 0; k < kOptCount; ++k)
    {
        float bx = 0.0f, by = 0.0f, bw = 0.0f, bh = 0.0f;
        MapOptionRect(f, k, bx, by, bw, bh);
        b.AddRect(bx, by, bw, bh, {0.10f, 0.12f, 0.14f, 0.78f});
        b.AddFrame(bx, by, bw, bh, 1.0f, {0.94f, 0.90f, 0.80f, 0.95f});
        const float fit = std::floor((bw - 2.0f * kLabelInset) / (static_cast<float>(10 * font::kAdvance - 1)));
        const float text = std::max(1.0f, std::min(std::floor(bh / kLabelRows), fit));
        b.AddText(bx + kLabelInset, by + 0.5f * (bh - OverlayBatch::TextHeight(text)), text, labels[k], {1, 1, 1, 1});
        if (k == kOptMarker)
        {
            // the shape the next marker will have, at the right end of the button (a flag stands on its point)
            DrawMarker(b, s.markerType, bx + bw - 1.1f * bh, by + (s.markerType <= 0 ? 0.92f : 0.5f) * bh,
                       std::max(0.5f, 0.075f * bh), MarkerInk(1.0f));
        }
    }
}

/// The keys at the foot of the paper.
inline void DrawKeyHints(OverlayBatch& b, const MapFrame& f)
{
    float unit = std::max(2.0f, std::floor(f.page.h / 320.0f));
    struct Hint
    {
        const char* key;
        const char* verb;
    };
    const Hint hints[4] = {{"E", text::Say(words::kOptMark)}, {"T", text::Say(words::kHintType)},
                           {"+ -", text::Say(words::kHintZoom)}, {"M", text::Say(words::kHintClose)}};
    const auto measure = [&](float un)
    {
        const float pad = 2.0f * un;
        float total = 0.0f;
        for (const Hint& h : hints)
        {
            total += OverlayBatch::TextWidth(h.key, un) + 2.0f * pad + 3.0f * un +
                     OverlayBatch::TextWidth(h.verb, un) + 8.0f * un;
        }
        return total - 8.0f * un;
    };
    while (unit > 1.0f && measure(unit) > 0.96f * f.page.w)
    {
        unit -= 1.0f;
    }
    const float pad = 2.0f * unit;
    const float total = measure(unit);
    float x = std::floor(f.page.x + 0.5f * (f.page.w - total));
    const float y = f.py + f.size + 3.0f + 5.0f * unit;
    const float row = OverlayBatch::TextHeight(unit) + 2.0f * pad;
    b.AddRect(x - 3.0f * unit, y - pad - unit, total + 6.0f * unit, row + 2.0f * unit, {0.10f, 0.12f, 0.14f, 0.78f}); // the ground of the buttons
    for (const Hint& h : hints)
    {
        const float keyWidth = OverlayBatch::TextWidth(h.key, unit) + 2.0f * pad;
        b.AddFrame(x, y - pad, keyWidth, row, std::max(1.0f, std::floor(unit * 0.5f)), {1.0f, 0.86f, 0.45f, 1.0f});
        b.AddText(x + pad, y, unit, h.key, {1.0f, 0.86f, 0.45f, 1.0f});
        b.AddText(x + keyWidth + 3.0f * unit, y, unit, h.verb, {1.0f, 1.0f, 1.0f, 1.0f});
        x += keyWidth + 3.0f * unit + OverlayBatch::TextWidth(h.verb, unit) + 8.0f * unit;
    }
}
} // namespace map_detail

/// Draws the map on its page: the ground with the ink of the plan, the marks, the buttons and the keys at its foot. With a `cache` the ink is made again only when it changes.
inline void BuildMap(OverlayBatch& b, const MapScene& s, const MapFrame& f, MapCache* cache = nullptr)
{
    namespace md = map_detail;
    if (!f.valid || s.town == nullptr)
    {
        return;
    }
    const float u = std::max(1.0f, f.size / 180.0f); // one unit of the marks: about 3.5 px on a 640 px paper
    // the plan's own ground, a little darker than the page (render/NotebookPage.h draws the page)
    b.AddRect(f.px, f.py, f.size, f.size, {0.94f, 0.90f, 0.80f, 0.97f});
    if (s.town->plan.Valid())
    {
        md::DrawInk(b, s, f, cache);
    }
    // the things that change, as they are now
    md::DrawThings(b, s, f, u);
    // the frame
    b.AddFrame(f.px - 3.0f, f.py - 3.0f, f.size + 6.0f, f.size + 6.0f, 3.0f, md::Warm(1.0f));
    b.AddFrame(f.px, f.py, f.size, f.size, 1.0f, {0.25f, 0.22f, 0.20f, 0.8f});
    md::DrawNorth(b, f, u);
    md::MapLabels labels;
    md::DrawNames(b, s, f, u, labels);
    md::DrawMarkers(b, s, f, u);
    md::DrawPlayerArrow(b, s, f, u);
    md::DrawPencil(b, s, f, u, labels); // over the arrow: she stands on a photo's spot as she comes back from it
    md::DrawButtons(b, s, f);
    md::DrawKeyHints(b, f);
}
} // namespace dl
