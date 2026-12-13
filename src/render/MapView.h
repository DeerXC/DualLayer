// MapView.h - the map: two sheets of tracing paper (docs/DESIGN.md 10.4). Drawn into an OverlayBatch, so it needs no
//            new pass.
// Sheets:    the plan of the past (A) and of the present (B) are laid one over the other. What stands in both is
//            drawn once, in a neutral ink; what stands in one moment only is warm (A) or cool (B), the colours of the
//            two moments; where both moments have something and it differs, both are drawn and the sheet on top shows
//            over the other. The player turns the other sheet to the top with Tab.
// Shapes:    the plan is a grid of 0.5 m cells, but the map never shows the cells: every ink is drawn as a smooth
//            shape (the grid is averaged over 2 x 2 cells and cut along the half level, so a staircase of cells
//            becomes a straight edge and a corner is cut), and the fog is a smooth cloud with soft layers.
// Fog:       the whole town is under fog from the first frame, and the paper shows all of it. Only the cells the player
//            has seen are inked (scene/MapMemory.h). Nothing shows through the fog: no ring, no mark of a place to go
//            to (the design's rings for the places that a clue speaks of are not built).
// Holds:     the player (an arrow that points the way the camera looks), the lantern, the things that change in the
//            state they are in (not the papers and the marks: they are what the player has to find), the markers the
//            player left (six shapes, in the colour of the moment they were set in). Never: a corner minimap, a list,
//            or what to do. No words but the keys and the buttons.
// View:      north is up. Zoom 1 shows the whole plan; the player zooms in (up to 4 x) and moves the window.
// Layers:    the ink and the fog (the part that costs) are kept in a MapCache and drawn again only when what they show
//            changes; the marks over them are made every frame.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_map.cpp).
// UNITS: screen pixels for the frame, metres for the world. Plan: x east, z north.
// Files:     the plain data (MapScene, MapFrame, MapOption, MapCache) in render/MapTypes.h; the inks, the noise and
//            FillField in render/MapPaint.h; the ink and the fog (BuildTerrain) in render/MapTerrain.h; the markers and
//            the things (DrawMarker, DrawThings) in render/MapMarks.h. This file places the paper (ComputeMapFrame, the
//            buttons) and draws the whole map (BuildMap).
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

namespace dl
{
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
    f.screenW = width;
    f.screenH = height;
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
        // a town without a plan: the window holds the player, the lantern and the markers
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
        if (s.hasLantern)
        {
            add(s.lantern.x, s.lantern.z);
        }
        if (s.memory != nullptr)
        {
            for (int k = 0; k < s.memory->MarkerCount(); ++k)
            {
                add(s.memory->Marker(k).x, s.memory->Marker(k).z);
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
    f.size = std::floor(0.80f * static_cast<float>(std::min(width, height)));
    f.px = std::floor(0.5f * (static_cast<float>(width) - f.size));
    f.py = std::floor(0.5f * (static_cast<float>(height) - f.size) - 0.03f * static_cast<float>(height));
    f.valid = f.size > 8.0f;
    return f;
}

/// Where button `k` is: x, y, width, height in pixels.
inline void MapOptionRect(const MapFrame& f, int k, float& x, float& y, float& w, float& h)
{
    w = std::max(120.0f, f.size * 0.27f);
    h = std::max(26.0f, f.size * 0.052f);
    x = f.px + f.size + 14.0f;
    if (f.screenW > 0 && x + w > static_cast<float>(f.screenW) - 6.0f)
    {
        x = std::max(0.0f, static_cast<float>(f.screenW) - 6.0f - w);
    }
    // the two views, then a gap, then the controls of the window
    y = f.py + 22.0f + static_cast<float>(k) * (h + 8.0f) + (k >= kOptZoomIn ? 10.0f : 0.0f);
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

/// Draws the map over the picture: the dimmed screen, the paper with the two sheets under the fog, the marks, the
/// buttons and the keys at its foot. With a `cache` the ink and the fog are made again only when they change.
inline void BuildMap(OverlayBatch& b, int width, int height, const MapScene& s, const MapFrame& f,
                     MapCache* cache = nullptr)
{
    namespace md = map_detail;
    if (!f.valid || s.town == nullptr)
    {
        return;
    }
    const float u = std::max(1.0f, f.size / 180.0f); // one unit of the marks: about 3.5 px on a 640 px paper
    const town::Plan& plan = s.town->plan;
    const int top = s.top == 1 ? 1 : 0;
    const int bottom = 1 - top;
    const auto onPaper = [&](float x, float y, float m)
    { return x >= f.px - m && x <= f.px + f.size + m && y >= f.py - m && y <= f.py + f.size + m; };
    // the room is dimmed, the paper has a shadow and a cream ground
    b.AddRect(0.0f, 0.0f, static_cast<float>(width), static_cast<float>(height), {0.0f, 0.0f, 0.0f, 0.55f});
    b.AddRect(f.px + 6.0f, f.py + 6.0f, f.size, f.size, {0.0f, 0.0f, 0.0f, 0.35f});
    b.AddRect(f.px, f.py, f.size, f.size, {0.94f, 0.90f, 0.80f, 0.97f});
    // the ink and the fog
    if (plan.Valid())
    {
        if (cache != nullptr)
        {
            MapCacheKey key;
            key.plan = &plan;
            key.memory = s.memory;
            key.seen = s.memory != nullptr ? s.memory->SeenCount() : -1;
            key.top = top;
            key.mode = s.mode;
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
                md::BuildTerrain(*cache->layer, s, f);
                cache->key = key;
                cache->valid = true;
                ++cache->rebuilds;
            }
            b.Append(*cache->layer);
        }
        else
        {
            md::BuildTerrain(b, s, f);
        }
    }
    // the things that change, as they are now
    md::DrawThings(b, s, f, u, top);
    // the frame: in the colour of the sheet on top
    const OverlayColor topTint = top == 0 ? md::Warm(1.0f) : md::Cool(1.0f);
    b.AddFrame(f.px - 3.0f, f.py - 3.0f, f.size + 6.0f, f.size + 6.0f, 3.0f, topTint);
    b.AddFrame(f.px, f.py, f.size, f.size, 1.0f, {0.25f, 0.22f, 0.20f, 0.8f});
    // the two sheets, as two chips in the corner: the one on top is in front, named beside them
    {
        const float cx = f.px + 10.0f * u;
        const float cy = f.py + 10.0f * u;
        const OverlayColor colour[2] = {md::Warm(0.95f), md::Cool(0.95f)};
        b.AddRect(cx + 4.0f * u, cy + 4.0f * u, 9.0f * u, 9.0f * u, colour[bottom]);
        b.AddRect(cx, cy, 9.0f * u, 9.0f * u, colour[top]);
        b.AddFrame(cx, cy, 9.0f * u, 9.0f * u, std::max(1.0f, 0.6f * u), {0.15f, 0.13f, 0.12f, 0.9f});
        const float text = std::max(2.0f, std::floor(u * 0.8f));
        const char* name = text::Say(top == 0 ? words::kSheetPast : words::kSheetNow);
        const float tx = cx + 16.0f * u;
        const float ty = cy + 0.5f * (9.0f * u - OverlayBatch::TextHeight(text));
        b.AddRect(tx - 3.0f, ty - 3.0f, OverlayBatch::TextWidth(name, text) + 6.0f,
                  OverlayBatch::TextHeight(text) + 6.0f, {0.0f, 0.0f, 0.0f, 0.45f});
        b.AddText(tx, ty, text, name, {1.0f, 1.0f, 1.0f, 1.0f});
    }
    // north: a small arrow with its letter, top right
    {
        const float cx = f.px + f.size - 12.0f * u;
        const float cy = f.py + 14.0f * u;
        b.AddTriangle(cx, cy - 7.0f * u, cx + 3.5f * u, cy + 3.0f * u, cx, cy + 1.0f * u, {0.20f, 0.17f, 0.16f, 0.95f});
        b.AddTriangle(cx, cy - 7.0f * u, cx - 3.5f * u, cy + 3.0f * u, cx, cy + 1.0f * u, {0.45f, 0.40f, 0.36f, 0.95f});
        const float text = std::max(2.0f, std::floor(u * 0.8f));
        b.AddText(cx - 0.5f * OverlayBatch::TextWidth("N", text), cy + 5.0f * u, text, "N",
                  {0.20f, 0.17f, 0.16f, 0.95f});
    }
    // the lantern, set down
    if (s.hasLantern)
    {
        float lx = 0.0f;
        float ly = 0.0f;
        f.ToScreen(s.lantern.x, s.lantern.z, lx, ly);
        if (onPaper(lx, ly, 0.0f))
        {
            const auto diamond = [&](float r, const OverlayColor& c)
            {
                b.AddTriangle(lx, ly - r, lx + r, ly, lx, ly + r, c);
                b.AddTriangle(lx, ly - r, lx - r, ly, lx, ly + r, c);
            };
            diamond(4.6f * u, {0.15f, 0.13f, 0.12f, 1.0f});
            diamond(3.4f * u, {1.0f, 0.78f, 0.38f, 1.0f});
        }
    }
    // the markers: the shape the player chose, in the colour of the moment it was set in (paler on the other sheet)
    if (s.memory != nullptr)
    {
        for (int k = 0; k < s.memory->MarkerCount(); ++k)
        {
            const town::MapMarker& m = s.memory->Marker(k);
            float mx = 0.0f;
            float my = 0.0f;
            f.ToScreen(m.x, m.z, mx, my);
            if (onPaper(mx, my, 0.0f))
            {
                md::DrawMarker(b, m.type, mx, my, u, md::MarkerInk(m.layer, m.layer == top ? 1.0f : 0.55f));
            }
        }
    }
    // the player: an arrow that points where the camera looks
    {
        float ax = 0.0f;
        float ay = 0.0f;
        f.ToScreen(s.player.x, s.player.z, ax, ay);
        if (onPaper(ax, ay, 0.0f))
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
    // the buttons beside the paper: clickable, so the mouse does all of it
    {
        const char* labels[kOptCount] = {text::Say(words::kOptMap),    text::Say(words::kOptDifference), text::Say(words::kOptZoomIn),
                                         text::Say(words::kOptZoomOut), text::Say(words::kOptCenter),     text::Say(words::kOptMark)};
        for (int k = 0; k < kOptCount; ++k)
        {
            float bx = 0.0f, by = 0.0f, bw = 0.0f, bh = 0.0f;
            MapOptionRect(f, k, bx, by, bw, bh);
            const bool active = (k == kOptMap && s.mode == 0) || (k == kOptDifference && s.mode == 1);
            const OverlayColor fill =
                active ? (top == 0 ? md::Warm(0.90f) : md::Cool(0.90f)) : OverlayColor{0.10f, 0.12f, 0.14f, 0.78f};
            b.AddRect(bx, by, bw, bh, fill);
            b.AddFrame(bx, by, bw, bh, 1.0f, {0.94f, 0.90f, 0.80f, 0.95f});
            const float fit = std::floor((bw - 16.0f) / (static_cast<float>(10 * font::kAdvance - 1)));
            const float text = std::max(1.0f, std::min(std::floor(bh / 11.0f), fit));
            b.AddText(bx + 8.0f, by + 0.5f * (bh - OverlayBatch::TextHeight(text)), text, labels[k], {1, 1, 1, 1});
            if (k == kOptMarker)
            {
                // the shape the next marker will have, at the right end of the button (a flag stands on its point)
                md::DrawMarker(b, s.markerType, bx + bw - 1.1f * bh, by + (s.markerType <= 0 ? 0.92f : 0.5f) * bh,
                               std::max(0.5f, 0.075f * bh), md::MarkerInk(top, 1.0f));
            }
        }
    }

    // the keys at the foot of the paper
    {
        float unit = std::max(2.0f, std::floor(static_cast<float>(height) / 320.0f));
        struct Hint
        {
            const char* key;
            const char* verb;
        };
        const Hint hints[5] = {{"TAB", text::Say(words::kHintTurn)}, {"E", text::Say(words::kOptMark)}, {"T", text::Say(words::kHintType)},
                               {"+ -", text::Say(words::kHintZoom)},  {"M", text::Say(words::kHintClose)}};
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
        while (unit > 1.0f && measure(unit) > 0.96f * static_cast<float>(width))
        {
            unit -= 1.0f;
        }
        const float pad = 2.0f * unit;
        const float total = measure(unit);
        float x = std::floor(0.5f * (static_cast<float>(width) - total));
        const float y = f.py + f.size + 3.0f + 5.0f * unit;
        const float row = OverlayBatch::TextHeight(unit) + 2.0f * pad;
        b.AddRect(x - 3.0f * unit, y - pad - unit, total + 6.0f * unit, row + 2.0f * unit, {0.0f, 0.0f, 0.0f, 0.55f});
        for (const Hint& h : hints)
        {
            const float keyWidth = OverlayBatch::TextWidth(h.key, unit) + 2.0f * pad;
            b.AddFrame(x, y - pad, keyWidth, row, std::max(1.0f, std::floor(unit * 0.5f)), {1.0f, 0.86f, 0.45f, 1.0f});
            b.AddText(x + pad, y, unit, h.key, {1.0f, 0.86f, 0.45f, 1.0f});
            b.AddText(x + keyWidth + 3.0f * unit, y, unit, h.verb, {1.0f, 1.0f, 1.0f, 1.0f});
            x += keyWidth + 3.0f * unit + OverlayBatch::TextWidth(h.verb, unit) + 8.0f * unit;
        }
    }
}
} // namespace dl
