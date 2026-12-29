// MapView.h - the map: the plan of the island on a page of the notebook (render/Book.h, docs/DESIGN.md 10.4). Drawn into an OverlayBatch, so
//            it needs no new pass.
// Shapes:    the plan is a grid of 0.5 m cells, but the map never shows the cells: every ink is drawn as a smooth
//            shape (the grid is averaged over 2 x 2 cells and cut along the half level, so a staircase of cells
//            becomes a straight edge and a corner is cut).
// Ink:       the whole island is inked from the first frame: Nagi grew up there and knows all of it. No ring and no
//            mark of a place to go to.
// Holds:     the spots of the photos she has entered and, when help names a place, a circle there (docs/DESIGN.md 10.9),
//            both in pencil; the player (an arrow that points the way the camera looks), the markers the
//            player left (six shapes, scene/MapMarkers.h). Never: a corner minimap, a list, what can be changed (docs/DESIGN.md 10.4),
//            or what to do. No words but the names of places and the buttons.
// View:      north is up. Zoom 1 shows the whole island, whatever sea the plan has round it; the player zooms in (up to 4 x) and moves the window.
// Layers:    the ink (the part that costs) is kept in a MapCache and drawn again only when what it shows changes; the
//            marks over it are made every frame.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_map.cpp).
// UNITS: screen pixels for the frame, metres for the world. Plan: x east, z north.
// Files:     the plain data (MapScene, MapFrame, MapOption, MapCache) in render/MapTypes.h; the inks and FillField in
//            render/MapPaint.h; the ink (BuildTerrain) in render/MapTerrain.h; the markers (DrawMarker) in
//            render/MapMarks.h. This file places the paper (ComputeMapFrame, the buttons) and draws the
//            whole map (BuildMap).
#pragma once

#include "core/Gamepad.h"
#include "core/Text.h"
#include "render/Hud.h"
#include "render/MapMarks.h"
#include "render/MapPaint.h"
#include "render/MapTerrain.h"
#include "render/MapTypes.h"
#include "render/OverlayBatch.h"
#include "render/PaperInk.h"
#include "scene/Words.h"

#include <algorithm>
#include <cmath>
#include <memory>
#include <vector>

namespace dl
{
inline constexpr float kPageEdge = 0.035f;  ///< of the page's height: round the plan and its buttons
inline constexpr float kButtonsWide = 0.29f; ///< of the page's height: a button's width, but no more than kButtonsMost of the page's width
inline constexpr float kButtonsMost = 0.24f;
inline constexpr float kButtonHigh = 0.066f; ///< of the page's height
inline constexpr float kLandMargin = 5.0f;   ///< UNITS: metres of sea round the land with the whole island in the window

/// The part of the plan that holds land: all that is not water, UNITS: metres.
struct MapLand
{
    float west = 0.0f, east = 0.0f, south = 0.0f, north = 0.0f;
};

/// The land of `plan`, or the whole plan where it is all water. A pass over some 20000 bytes: made anew each frame of the open map.
inline MapLand LandOf(const town::Plan& plan)
{
    int i0 = plan.nx, i1 = -1, j0 = plan.nz, j1 = -1;
    for (int j = 0; j < plan.nz; ++j)
    {
        for (int i = 0; i < plan.nx; ++i)
        {
            if (plan.sheet[static_cast<std::size_t>(j) * static_cast<std::size_t>(plan.nx) + static_cast<std::size_t>(i)] != town::kPlanWater)
            {
                i0 = std::min(i0, i);
                i1 = std::max(i1, i);
                j0 = std::min(j0, j);
                j1 = std::max(j1, j);
            }
        }
    }
    if (i1 < 0)
    {
        i0 = 0;
        i1 = plan.nx - 1;
        j0 = 0;
        j1 = plan.nz - 1;
    }
    return {plan.x0 + static_cast<float>(i0) * plan.cell, plan.x0 + static_cast<float>(i1 + 1) * plan.cell,
            plan.z0 + static_cast<float>(j0) * plan.cell, plan.z0 + static_cast<float>(j1 + 1) * plan.cell};
}

/// Where the paper goes and what part of the plan it shows. `valid` is false without a town or a screen. With a plan
/// the window shows the whole island (zoom 1), or a part of it (zoom up to 4), and never leaves the window of zoom 1.
/// WHY the land and not the plan: the plan goes on over the sea, and the island was a third of the page.
inline MapFrame ComputeMapFrame(int width, int height, const MapScene& s)
{
    namespace md = map_detail;
    MapFrame f;
    if (s.town == nullptr || width <= 0 || height <= 0)
    {
        return f;
    }
    // the plan and the column of buttons side by side on the page
    f.page = s.page.w > 0.0f ? s.page : MapPage{0.0f, 0.0f, static_cast<float>(width), static_cast<float>(height)};
    const float edge = std::round(kPageEdge * f.page.h);
    const float column = std::min(kButtonsWide * f.page.h, kButtonsMost * f.page.w);
    f.px = f.page.x + edge;
    f.py = f.page.y + edge;
    f.size = std::floor(f.page.w - 3.0f * edge - column);
    f.high = std::floor(f.page.h - 2.0f * edge);
    f.valid = f.size > 8.0f && f.high > 8.0f;
    if (!f.valid)
    {
        return f;
    }
    const float across = f.size / f.high; // metres across for one metre down
    const town::Plan& plan = s.town->plan;
    if (plan.Valid())
    {
        const MapLand land = LandOf(plan);
        const float whole = std::max({land.east - land.west + 2.0f * kLandMargin, (land.north - land.south + 2.0f * kLandMargin) * across, md::kMinExtent});
        const float zoom = std::isfinite(s.zoom) ? std::clamp(s.zoom, 1.0f, md::kMaxZoom) : 1.0f;
        f.extent = std::min(whole, std::max(whole / zoom, md::kMinZoomExtent));
        const float roomX = 0.5f * (whole - f.extent); // how far the window can go to each side
        const float roomZ = roomX / across;
        const float cx = 0.5f * (land.west + land.east) + (std::isfinite(s.panX) ? std::clamp(s.panX, -roomX, roomX) : 0.0f);
        const float cz = 0.5f * (land.south + land.north) + (std::isfinite(s.panZ) ? std::clamp(s.panZ, -roomZ, roomZ) : 0.0f);
        f.wx0 = cx - 0.5f * f.extent;
        f.wz1 = cz + 0.5f * f.extent / across;
        return f;
    }
    // a town without a plan: the window holds the player and the markers
    float x0 = s.player.x;
    float x1 = s.player.x;
    float z0 = s.player.z;
    float z1 = s.player.z;
    for (int k = 0; s.markers != nullptr && k < s.markers->MarkerCount(); ++k)
    {
        x0 = std::min(x0, s.markers->Marker(k).x);
        x1 = std::max(x1, s.markers->Marker(k).x);
        z0 = std::min(z0, s.markers->Marker(k).z);
        z1 = std::max(z1, s.markers->Marker(k).z);
    }
    f.extent = std::max({x1 - x0 + 2.0f * md::kMargin, (z1 - z0 + 2.0f * md::kMargin) * across, md::kMinExtent});
    f.wx0 = 0.5f * (x0 + x1) - 0.5f * f.extent;
    f.wz1 = 0.5f * (z0 + z1) + 0.5f * f.extent / across;
    return f;
}

/// The part of the island that the paper shows.
struct MapWindow
{
    float zoom = 1.0f;
    float panX = 0.0f; ///< UNITS: metres
    float panZ = 0.0f;
};

/// `w` with its pan held to where the paper can go. WHY: a pan kept beyond the edge has to come all the way back before the map moves.
inline MapWindow Held(int width, int height, MapScene s, MapWindow w)
{
    s.zoom = w.zoom;
    s.panX = w.panX;
    s.panZ = w.panZ;
    const MapFrame f = ComputeMapFrame(width, height, s);
    s.zoom = 1.0f;
    const MapFrame whole = ComputeMapFrame(width, height, s);
    if (!f.valid || !whole.valid)
    {
        return w;
    }
    w.panX = f.wx0 + 0.5f * f.extent - (whole.wx0 + 0.5f * whole.extent);
    w.panZ = f.wz1 - 0.5f * f.Down() - (whole.wz1 - 0.5f * whole.Down());
    return w;
}

/// The window of `s` at `zoom`, with the place under the pointer (x, y) left under it as far as the edge of the island allows; off the
/// paper its middle stays.
inline MapWindow ZoomedAt(int width, int height, MapScene s, float zoom, float x, float y)
{
    const MapFrame before = ComputeMapFrame(width, height, s);
    const MapWindow now = Held(width, height, s, {s.zoom, s.panX, s.panZ});
    if (!before.valid || !before.Inside(x, y))
    {
        return Held(width, height, s, {zoom, now.panX, now.panZ});
    }
    s.zoom = zoom;
    const float shrink = ComputeMapFrame(width, height, s).extent / before.extent;
    const float fromX = (x - (before.px + 0.5f * before.size)) / before.Scale(); // metres from the middle to the place, before
    const float fromZ = -(y - (before.py + 0.5f * before.high)) / before.Scale();
    return Held(width, height, s, {zoom, now.panX + fromX * (1.0f - shrink), now.panZ + fromZ * (1.0f - shrink)});
}

/// Where button `k` is: x, y, width, height in pixels.
inline void MapOptionRect(const MapFrame& f, int k, float& x, float& y, float& w, float& h)
{
    const float edge = std::round(kPageEdge * f.page.h);
    w = std::floor(std::min(kButtonsWide * f.page.h, kButtonsMost * f.page.w));
    h = std::max(20.0f, std::round(kButtonHigh * f.page.h));
    x = f.px + f.size + edge;
    y = f.py + static_cast<float>(k) * std::round(1.25f * h);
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
inline constexpr float kPhotoHalf = 5.0f;  ///< half the width of the little photo on a spot, in units of the marks
inline constexpr float kArrowHalf = 7.0f;  ///< the room of the arrow, half of it: no word stands on it

/// Whether a point of the screen is on the paper, or no more than `m` pixels beside it (below 0: that far inside).
inline bool OnPaper(const MapFrame& f, float x, float y, float m)
{
    return x >= f.px - m && x <= f.px + f.size + m && y >= f.py - m && y <= f.py + f.high + m;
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
        key.high = f.high;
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
    b.AddRect(cx - 7.0f * u, cy - 9.0f * u, 14.0f * u, 24.0f * u, {0.94f, 0.90f, 0.80f, 0.9f}); // its own paper: zoomed in, a house can lie under it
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
        const bool leaves = box.x0 < f.px || box.x1 > f.px + f.size || box.y0 < f.py || box.y1 > f.py + f.high;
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

/// The names of places, printed: each on its place, on a little paper of its own, or under or over it where a photo, the arrow or another name has the
/// place. Returns how many are there.
inline int DrawNames(OverlayBatch& b, const MapScene& s, const MapFrame& f, float u, MapLabels& labels)
{
    const float text = std::max(1.0f, std::floor(u));
    const float high = OverlayBatch::TextHeight(text);
    int shown = 0;
    for (const MapSpot& name : s.names)
    {
        float x = 0.0f;
        float y = 0.0f;
        f.ToScreen(name.x, name.z, x, y);
        const float half = 0.5f * OverlayBatch::TextWidth(name.id.c_str(), text) + text;
        const auto at = [&](float down) { return MapLabels::Box{x - half, y + down - 0.5f * high - text, x + half, y + down + 0.5f * high + text}; };
        MapLabels::Box box = at(0.0f);
        const float beside = (kPhotoHalf + 2.5f) * u + 0.5f * high + text;
        bool placed = labels.Take(f, box);
        for (const float down : {beside, -beside})
        {
            if (!placed)
            {
                box = at(down);
                placed = labels.Take(f, box);
            }
        }
        if (!placed)
        {
            continue;
        }
        ++shown;
        b.AddRect(box.x0, box.y0, box.x1 - box.x0, box.y1 - box.y0, {0.94f, 0.90f, 0.80f, 0.75f});
        b.AddText(std::floor(box.x0 + text), std::floor(box.y0 + text), text, name.id.c_str(), {0.20f, 0.17f, 0.16f, 1.0f});
    }
    return shown;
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

/// Her pencil: the photos entered and the place of help when stuck. The number of a photo stands to the right of it, to the left where
/// that is taken, and is left out where both are; the photo always stays.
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
            // a little instant photo. Rejected: a ring, which was read as a place to go to
            const float half = std::round(kPhotoHalf * u);
            const float line = std::max(1.0f, std::round(pencil));
            const float in = std::round(0.22f * half);
            b.AddRect(x - half - line, y - half - line, 2.0f * (half + line), 2.4f * half + 2.0f * line, ink::Pencil(0.9f));
            b.AddRect(x - half, y - half, 2.0f * half, 2.4f * half, ink::White(1.0f));
            b.AddRect(x - half + in, y - half + in, 2.0f * (half - in), 2.0f * (half - in), {0.45f, 0.62f, 0.70f, 1.0f});
            const float w = OverlayBatch::TextWidth(spot.id.c_str(), text);
            const float h = OverlayBatch::TextHeight(text);
            for (const float left : {x + kPhotoHalf * u + 2.0f * text, x - kPhotoHalf * u - 2.0f * text - w})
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

/// The buttons beside the plan, slips of paper with the cap of the key that does the same: one row of them tells the keys and takes the mouse.
inline void DrawButtons(OverlayBatch& b, const MapScene& s, const MapFrame& f)
{
    const char* const keys[kOptCount] = {"+", "-", "C", "T"};
    const char* const does[kOptCount] = {words::kOptZoomIn, words::kOptZoomOut, words::kOptCenter, words::kHintType};
    for (int k = 0; k < kOptCount; ++k)
    {
        float x = 0.0f, y = 0.0f, w = 0.0f, h = 0.0f;
        MapOptionRect(f, k, x, y, w, h);
        const char* const word = text::Say(does[k]);
        float scale = PlacePrompt(static_cast<int>(f.page.h / 0.86f), false).unit;
        const auto cap = [&] { return ink::KeycapWidth(pad::Say(keys[k]), scale) + 0.5f * OverlayBatch::TextHeight(scale); };
        if (0.4f * h + cap() + OverlayBatch::TextWidth(word, scale) + (k == kOptMarker ? 0.9f : 0.0f) * h > w || OverlayBatch::TextHeight(scale) > 0.6f * h)
        {
            scale = ScaleFor(1.0f);
        }
        ink::AddSheet(b, x, y, w, h, std::max(1.0f, std::round(0.05f * h)), ink::White(1.0f));
        const float top = std::round(y + 0.5f * (h - OverlayBatch::TextHeight(scale)));
        ink::AddKeycap(b, std::round(x + 0.3f * h), top, scale, pad::Say(keys[k]), 1.0f);
        b.AddText(std::round(x + 0.3f * h + cap()), top, scale, word, ink::Pencil(1.0f));
        if (k == kOptMarker)
        {
            // the shape the next marker will have, at the right end of the button (a flag stands on its point)
            DrawMarker(b, s.markerType, x + w - 0.6f * h, y + (s.markerType <= 0 ? 0.92f : 0.5f) * h, std::max(0.5f, 0.075f * h), MarkerInk(1.0f));
        }
    }
}
} // namespace map_detail

/// Draws the map on its page: the ground with the ink of the plan, the marks and the buttons. With a `cache` the ink is made again only when it changes.
inline void BuildMap(OverlayBatch& b, const MapScene& s, const MapFrame& f, MapCache* cache = nullptr)
{
    namespace md = map_detail;
    if (!f.valid || s.town == nullptr)
    {
        return;
    }
    const float u = f.Unit();
    // the plan's own ground, a little darker than the page (render/NotebookPage.h draws the page)
    b.AddRect(f.px, f.py, f.size, f.high, {0.94f, 0.90f, 0.80f, 0.97f});
    if (s.town->plan.Valid())
    {
        md::DrawInk(b, s, f, cache);
    }
    // the frame
    b.AddFrame(f.px, f.py, f.size, f.high, std::max(1.0f, std::round(f.page.h / 500.0f)), ink::Pencil(0.8f));
    md::DrawNorth(b, f, u);
    md::MapLabels labels;
    // the photos and the arrow first: a name under one was not read
    const auto keep = [&](float wx, float wz, float half)
    {
        float x = 0.0f;
        float y = 0.0f;
        f.ToScreen(wx, wz, x, y);
        labels.taken.push_back({x - half * u, y - half * u, x + half * u, y + half * u});
    };
    for (const MapSpot& spot : s.spots)
    {
        keep(spot.x, spot.z, md::kPhotoHalf);
    }
    keep(s.player.x, s.player.z, md::kArrowHalf);
    md::DrawNames(b, s, f, u, labels);
    md::DrawMarkers(b, s, f, u);
    md::DrawPlayerArrow(b, s, f, u);
    md::DrawPencil(b, s, f, u, labels); // over the arrow: she stands on a photo's spot as she comes back from it
    md::DrawButtons(b, s, f);
}
} // namespace dl
