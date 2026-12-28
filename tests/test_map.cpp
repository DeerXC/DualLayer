// test_map.cpp - tests of the map (no window, no GPU): src/scene/MapMarkers.h,
// src/render/MapView.h and the plan of the town file (src/scene/Town.h Plan). Reads data/town.dlt (python
// tools/dlmap.py build) for the plan, and a small plan made here for the colours.
// What is checked:
//   1. the plan of the model: the size, the classes, the sea, the quay and the pier under their streets, the sea
//      beyond the plan blank
//   2. the markers: placed, taken away where they stand, never more than ten (the eleventh takes the oldest place), the
//      six shapes are kept, no bad numbers
//   3. the paper: it is inside every screen; the whole plan is in the window from the first frame (and the player and
//      a far place with it); zoom and pan stay inside the plan; a point of the screen and a place of the plan are turned
//      into each other both ways; the buttons are on the screen and are found by a point
//   4. the ink: each class in its own neutral ink, far from the player as near it; the arrow points where the camera
//      looks; the marker shapes are drawn; nothing leaves the screen and the batch is never full
//   5. the shapes: the edge of an ink is smooth (a round building has the area of a circle, not of a staircase); the
//      whole town is inked from the first frame; nothing to find shows on the map (no ring, no paper to take, no mark
//      to read); the cached layer is made again only when what it shows changes
//   6. help's places: every place of data/help.tsv (src/scene/Help.h) is a place of the town by name, so the map can
//      circle it; the clues with no place are counted as gaps
//   7. the printed names (src/scene/MapNames.h): every row is a place that exists; on the whole island none leaves the plan or touches
//      another, zoomed in the ones left out come; a row of one cell and a place given twice are refused;
//      the number of a photo stands where no word is
// Returns 1 when a check fails.

#include "check.h"
#include "faces.h"
#include "render/MapView.h"
#include "scene/BeatPlaces.h"
#include "scene/Help.h"
#include "scene/MapMarkers.h"
#include "scene/MapNames.h"
#include "scene/Town.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <memory>
#include <string>

namespace
{

using dl::MapFrame;
using dl::MapScene;
using dl::OverlayBatch;
using dl::Vec3;
namespace tn = dl::town;

bool Near(float a, float b, float eps)
{
    return std::fabs(a - b) <= eps;
}

const tn::TownData& Town()
{
    static tn::TownData data;
    static bool loaded = false;
    if (!loaded)
    {
        std::string error;
        loaded = data.Load(tn::kPath, error);
        if (!loaded)
        {
            std::printf("  cannot load %s: %s\n", tn::kPath, error.c_str());
        }
    }
    return data;
}

int ClassAt(const tn::Plan& plan, float x, float z)
{
    return plan.At(plan.CellX(x), plan.CellZ(z));
}

void TestPlan()
{
    const tn::TownData& t = Town();
    const tn::Plan& plan = t.plan;
    CHECK(plan.Valid() && Near(plan.cell, 1.0f, 1e-6f));
    bool covered = true;
    for (const tn::Place& p : t.places)
    {
        covered = covered && plan.CellX(p.at.x) >= 0 && plan.CellX(p.at.x) < plan.nx && plan.CellZ(p.at.z) >= 0 &&
                  plan.CellZ(p.at.z) < plan.nz;
    }
    CHECK(covered); // every place of the town is on the plan
    int counts[tn::kPlanClassCount] = {};
    for (int j = 0; j < plan.nz; ++j)
    {
        for (int i = 0; i < plan.nx; ++i)
        {
            counts[plan.At(i, j)]++;
        }
    }
    std::printf("  plan: water %d cliff %d building %d street %d\n", counts[1], counts[2], counts[3], counts[4]);
    const int cells = plan.nx * plan.nz;
    CHECK(counts[tn::kPlanWater] > cells / 20 && counts[tn::kPlanBuilding] > cells / 100 &&
          counts[tn::kPlanStreet] > cells / 100 && counts[tn::kPlanCliff] > cells / 200);
    // the sea outside the quay is water
    CHECK(ClassAt(plan, 4.0f, -36.0f) == tn::kPlanWater);
    // the quay is a street (a floor to walk), the start with it, and the pier (tools/map/island/spec.py PIER_X, 15 m)
    CHECK(ClassAt(plan, 0.0f, -23.2f) == tn::kPlanStreet);
    CHECK(ClassAt(plan, t.spawn.x, t.spawn.z + 2.0f) == tn::kPlanStreet);
    CHECK(ClassAt(plan, 9.2f, -40.0f) == tn::kPlanStreet);
    // the sea beyond the plan, where nothing is drawn, is blank
    CHECK(ClassAt(plan, 0.0f, 90.0f) == tn::kPlanEmpty);
}

void TestMarkers()
{
    constexpr int kMax = tn::MapMarkers::kMaxMarkers;
    CHECK(kMax == 10 && tn::MapMarkers::kMarkerTypes == 6);
    tn::MapMarkers m;
    CHECK(m.ToggleMarker({10.0f, 10.0f}, 3.0f) && m.MarkerCount() == 1);
    CHECK(!m.ToggleMarker({11.0f, 10.5f}, 3.0f) && m.MarkerCount() == 0); // where one stands: taken away
    for (int k = 0; k < kMax; ++k)
    {
        CHECK(m.ToggleMarker({20.0f * static_cast<float>(k), 0.0f, k % 6}, 3.0f));
    }
    CHECK(m.MarkerCount() == kMax);
    // the shape is kept
    CHECK(m.Marker(0).type == 0 && m.Marker(3).type == 3 && m.Marker(5).type == 5);
    CHECK(m.ToggleMarker({-50.0f, 3.0f, 2}, 3.0f) && m.MarkerCount() == kMax); // the eleventh takes the oldest place
    CHECK(Near(m.Marker(0).x, 20.0f, 1e-6f) && Near(m.Marker(kMax - 1).x, -50.0f, 1e-6f) &&
          Near(m.Marker(kMax - 1).z, 3.0f, 1e-6f) && m.Marker(kMax - 1).type == 2);
    CHECK(!m.ToggleMarker({std::nanf(""), 0.0f}, 3.0f) && m.MarkerCount() == kMax);
    CHECK(!m.ToggleMarker({-50.0f, 3.5f}, 3.0f) && m.MarkerCount() == kMax - 1); // the nearest is the one taken away
    // a shape out of range is pulled into range
    CHECK(m.ToggleMarker({-90.0f, 90.0f, 99}, 3.0f) && m.Marker(m.MarkerCount() - 1).type == 5);
    CHECK(m.ToggleMarker({-95.0f, 95.0f, -4}, 3.0f) && m.Marker(m.MarkerCount() - 1).type == 0);
    m.ClearMarkers();
    CHECK(m.MarkerCount() == 0);
}

void TestFrame()
{
    const tn::TownData& t = Town();
    MapScene s;
    s.town = &t;
    s.player = t.spawn;
    const Vec3 farPlace = t.places.back().at; // a place of the plan far from the start
    for (const auto& [w, h] : {std::pair<int, int>{1600, 900}, {1280, 720}, {1024, 768}, {800, 800}, {2560, 1600}})
    {
        const MapFrame f = dl::ComputeMapFrame(w, h, s);
        CHECK(f.valid && f.px >= 0.0f && f.py >= 0.0f && f.px + f.size <= static_cast<float>(w) &&
              f.py + f.high <= static_cast<float>(h) && f.high >= 0.7f * static_cast<float>(std::min(w, h)) && f.size >= 0.6f * static_cast<float>(w));
        CHECK(f.extent >= dl::map_detail::kMinExtent - 1e-3f);
        // the player and a far place of the plan are on the paper
        float sx = 0.0f;
        float sy = 0.0f;
        f.ToScreen(s.player.x, s.player.z, sx, sy);
        CHECK(f.Inside(sx, sy));
        f.ToScreen(farPlace.x, farPlace.z, sx, sy);
        CHECK(f.Inside(sx, sy));
        // north is up: a place further north is higher on the screen; east is to the right
        float ax = 0.0f, ay = 0.0f, bx = 0.0f, by = 0.0f;
        f.ToScreen(0.0f, 0.0f, ax, ay);
        f.ToScreen(10.0f, 10.0f, bx, by);
        CHECK(by < ay && bx > ax);
        // a point of the paper and a place of the plan are each other's
        float wx = 0.0f;
        float wz = 0.0f;
        CHECK(f.ToWorld(f.px + 0.5f * f.size, f.py + 0.25f * f.high, wx, wz));
        f.ToScreen(wx, wz, sx, sy);
        CHECK(Near(sx, f.px + 0.5f * f.size, 1e-2f) && Near(sy, f.py + 0.25f * f.high, 1e-2f));
        CHECK(!f.ToWorld(f.px - 5.0f, f.py, wx, wz) && !f.ToWorld(f.px, f.py + f.high + 5.0f, wx, wz));
    }
    CHECK(!dl::ComputeMapFrame(0, 900, s).valid && !dl::ComputeMapFrame(1600, 900, MapScene{}).valid);
    // the whole island is in the window from the first frame and fills it from side to side or from top to bottom; it does not move with the body
    const dl::MapLand land = dl::LandOf(t.plan);
    const MapFrame whole = dl::ComputeMapFrame(1600, 900, s);
    CHECK(whole.wx0 <= land.west && whole.wx0 + whole.extent >= land.east && whole.wz1 >= land.north &&
          whole.wz1 - whole.Down() <= land.south);
    CHECK((land.east - land.west) / whole.extent > 0.85f || (land.north - land.south) / whole.Down() > 0.85f);
    s.player = {-30.0f, 0.0f, 0.0f};
    const MapFrame after = dl::ComputeMapFrame(1600, 900, s);
    CHECK(Near(after.extent, whole.extent, 1e-3f) && Near(after.wx0, whole.wx0, 1e-3f) &&
          Near(after.wz1, whole.wz1, 1e-3f));
    s.player = t.spawn;
    // zoom: smaller window, never below the closest, never beyond the plan; a bad number is no zoom
    float lastExtent = whole.extent;
    for (const float z : {1.5f, 2.0f, 3.0f, 4.0f, 9.0f})
    {
        s.zoom = z;
        const MapFrame zoomed = dl::ComputeMapFrame(1600, 900, s);
        CHECK(zoomed.extent < lastExtent + 1e-3f && zoomed.extent >= dl::map_detail::kMinZoomExtent - 1e-3f);
        CHECK(Near(zoomed.extent, whole.extent / std::min(z, 4.0f), 1.0f));
        lastExtent = zoomed.extent;
        // pans far to every side keep the window inside that of the whole island
        for (const auto& [px, pz] :
             {std::pair<float, float>{500.0f, 0.0f}, {-500.0f, 0.0f}, {0.0f, 500.0f}, {0.0f, -500.0f}})
        {
            s.panX = px;
            s.panZ = pz;
            const MapFrame moved = dl::ComputeMapFrame(1600, 900, s);
            CHECK(moved.wx0 >= whole.wx0 - 0.1f && moved.wx0 + moved.extent <= whole.wx0 + whole.extent + 0.1f && moved.wz1 <= whole.wz1 + 0.1f &&
                  moved.wz1 - moved.Down() >= whole.wz1 - whole.Down() - 0.1f);
        }
        s.panX = 0.0f;
        s.panZ = 0.0f;
    }
    s.zoom = std::nanf("");
    CHECK(Near(dl::ComputeMapFrame(1600, 900, s).extent, whole.extent, 1e-3f));
    s.zoom = 0.2f;
    CHECK(Near(dl::ComputeMapFrame(1600, 900, s).extent, whole.extent, 1e-3f));
    s.zoom = 1.0f;
    // the buttons are on the screen, apart from each other, and are found by a point
    for (const auto& [w, h] : {std::pair<int, int>{1600, 900}, {1280, 720}, {1024, 768}, {800, 800}, {2560, 1600}})
    {
        const MapFrame f = dl::ComputeMapFrame(w, h, s);
        for (int k = 0; k < dl::kOptCount; ++k)
        {
            float x = 0.0f, y = 0.0f, bw = 0.0f, bh = 0.0f;
            dl::MapOptionRect(f, k, x, y, bw, bh);
            CHECK(x >= 0.0f && y >= 0.0f && x + bw <= static_cast<float>(w) && y + bh <= static_cast<float>(h));
            CHECK(dl::MapOptionAt(f, x + 0.5f * bw, y + 0.5f * bh) == k);
            if (k > 0)
            {
                float x0 = 0.0f, y0 = 0.0f, w0 = 0.0f, h0 = 0.0f;
                dl::MapOptionRect(f, k - 1, x0, y0, w0, h0);
                CHECK(y >= y0 + h0);
            }
        }
        CHECK(dl::MapOptionAt(f, 2.0f, 2.0f) == -1);
    }
}

/// The colour that shows at a point of the screen: the last triangle of the batch that covers it. A point on the edge
/// two triangles share (the middle of a turned square is on its diagonal) is covered by one of them, but which one
/// depends on the last bit of the arithmetic: a machine that fuses a multiply and an add (g++ on ARM, or with
/// -march=native) can put it a hair outside both. So a hair beyond the edge counts as inside here (1e-4 of a triangle,
/// a thousandth of a pixel).
bool ColourAt(const OverlayBatch& b, float x, float y, dl::OverlayColor& out)
{
    bool found = false;
    const dl::OverlayVertex* v = b.Data();
    for (int i = 0; i + 2 < b.Count(); i += 3)
    {
        const float d =
            (v[i + 1].y - v[i + 2].y) * (v[i].x - v[i + 2].x) + (v[i + 2].x - v[i + 1].x) * (v[i].y - v[i + 2].y);
        if (std::fabs(d) < 1.0e-6f)
        {
            continue;
        }
        const float a =
            ((v[i + 1].y - v[i + 2].y) * (x - v[i + 2].x) + (v[i + 2].x - v[i + 1].x) * (y - v[i + 2].y)) / d;
        const float c = ((v[i + 2].y - v[i].y) * (x - v[i + 2].x) + (v[i].x - v[i + 2].x) * (y - v[i + 2].y)) / d;
        constexpr float kHair = 1.0e-4f;
        if (a >= -kHair && c >= -kHair && a + c <= 1.0f + kHair)
        {
            out = {v[i].r, v[i].g, v[i].b, v[i].a};
            found = true;
        }
    }
    return found;
}

/// A town with a plan of 80 x 80 cells of 1 m, made of blocks of 10 x 10 cells (the block (i, j) is the cells 10 i + 1
/// .. 10 i + 8 of 10 j + 1 .. 10 j + 8), for the colours.
struct Little
{
    tn::TownData town;
    tn::MapMarkers markers;
    static constexpr int kN = 80;
    static float BlockX(int i)
    {
        return 10.0f * static_cast<float>(i) + 5.0f;
    }
    Little()
    {
        town.plan.cell = 1.0f;
        town.plan.x0 = 0.0f;
        town.plan.z0 = 0.0f;
        town.plan.nx = kN;
        town.plan.nz = kN;
        town.plan.sheet.assign(static_cast<std::size_t>(kN * kN), 0);
        Set(1, 1, tn::kPlanBuilding); // a building
        Set(2, 1, tn::kPlanStreet);   // a street
        Set(5, 1, tn::kPlanWater);    // water
        Set(6, 6, tn::kPlanBuilding); // a building far from the player
    }
    void Set(int bi, int bj, int cls)
    {
        for (int j = 10 * bj + 1; j <= 10 * bj + 8; ++j)
        {
            for (int i = 10 * bi + 1; i <= 10 * bi + 8; ++i)
            {
                town.plan.sheet[static_cast<std::size_t>(j * kN + i)] = static_cast<std::uint8_t>(cls);
            }
        }
    }
};

void TestInk()
{
    static Little little;
    static OverlayBatch batch;
    MapScene s;
    s.town = &little.town;
    s.markers = &little.markers;
    s.player = {20.0f, 0.0f, 20.0f};
    s.yaw = 0.0f;
    const int w = 1600;
    const int h = 900;
    const auto cellAt = [&](const MapFrame& f, int i, int j, float& x, float& y)
    { f.ToScreen(Little::BlockX(i), Little::BlockX(j), x, y); };
    {
        const MapFrame f = dl::ComputeMapFrame(w, h, s);
        batch.Clear();
        dl::BuildMap(batch, s, f);
        CHECK(!batch.Full() && batch.Count() > 30 && batch.Count() < OverlayBatch::kMaxVertices);
        bool inside = true;
        for (int i = 0; i < batch.Count(); ++i)
        {
            inside = inside && batch.Data()[i].x >= -1.0f && batch.Data()[i].x <= static_cast<float>(w) + 1.0f &&
                     batch.Data()[i].y >= -1.0f && batch.Data()[i].y <= static_cast<float>(h) + 1.0f;
        }
        CHECK(inside);
        float x = 0.0f;
        float y = 0.0f;
        dl::OverlayColor c;
        cellAt(f, 1, 1, x, y); // a building: the dark neutral ink
        CHECK(ColourAt(batch, x, y, c) && std::fabs(c.r - c.b) < 0.12f && c.r < 0.5f);
        cellAt(f, 2, 1, x, y); // a street: the light brown ink
        CHECK(ColourAt(batch, x, y, c) && Near(c.r, 0.60f, 0.01f) && Near(c.b, 0.30f, 0.01f));
        cellAt(f, 5, 1, x, y); // water: blue
        CHECK(ColourAt(batch, x, y, c) && c.b > c.r + 0.1f);
        cellAt(f, 6, 6, x, y); // a building far from the player: the same ink
        CHECK(ColourAt(batch, x, y, c) && std::fabs(c.r - c.b) < 0.12f && c.r < 0.5f);
        cellAt(f, 0, 0, x, y); // empty: blank paper
        CHECK(ColourAt(batch, x, y, c) && Near(c.g, 0.90f, 0.01f));
        // the frame is of pencil
        CHECK(ColourAt(batch, f.px + 0.5f, f.py + 0.5f * f.high, c) && c.r < 0.5f);
    }
    // the arrow points where the camera looks: north (yaw 0) is up, east (yaw pi/2) is to the right
    const MapFrame f = dl::ComputeMapFrame(w, h, s);
    float px = 0.0f;
    float py = 0.0f;
    f.ToScreen(s.player.x, s.player.z, px, py);
    const auto arrowReach = [&](float yaw, float& dx, float& dy)
    {
        s.yaw = yaw;
        batch.Clear();
        dl::BuildMap(batch, s, f);
        float far = 0.0f;
        dx = dy = 0.0f;
        const dl::OverlayVertex* v = batch.Data();
        for (int i = 0; i < batch.Count(); ++i)
        {
            if (Near(v[i].r, 0.60f, 0.001f) && Near(v[i].g, 0.10f, 0.001f) && Near(v[i].b, 0.08f, 0.001f))
            {
                const float ex = v[i].x - px;
                const float ey = v[i].y - py;
                if (ex * ex + ey * ey > far)
                {
                    far = ex * ex + ey * ey;
                    dx = ex;
                    dy = ey;
                }
            }
        }
        return far > 0.0f;
    };
    float dx = 0.0f;
    float dy = 0.0f;
    CHECK(arrowReach(0.0f, dx, dy) && dy < -10.0f && std::fabs(dx) < 2.0f);
    CHECK(arrowReach(1.5707963f, dx, dy) && dx > 10.0f && std::fabs(dy) < 2.0f);
    CHECK(arrowReach(3.1415927f, dx, dy) && dy > 10.0f);
    // a marker is drawn: a flag adds one triangle of the ink of the markers (the button of the shape has that ink too)
    const auto markerInk = [&]()
    {
        batch.Clear();
        dl::BuildMap(batch, s, f);
        int n = 0;
        for (int i = 0; i < batch.Count(); ++i)
        {
            const dl::OverlayVertex& vtx = batch.Data()[i];
            n += (Near(vtx.r, 0.92f, 0.001f) && Near(vtx.g, 0.46f, 0.001f) && Near(vtx.b, 0.08f, 0.001f)) ? 1 : 0;
        }
        return n;
    };
    const int before = markerInk();
    little.markers.ToggleMarker({30.0f, 30.0f, 0}, 3.0f); // a flag
    CHECK(markerInk() - before == 3);
    // the six shapes are all drawn, in the ink of the markers
    little.markers.ClearMarkers();
    for (int type = 0; type < tn::MapMarkers::kMarkerTypes; ++type)
    {
        little.markers.ToggleMarker({8.0f + 10.0f * static_cast<float>(type), 30.0f, type}, 3.0f);
    }
    batch.Clear();
    dl::BuildMap(batch, s, f);
    for (int type = 0; type < tn::MapMarkers::kMarkerTypes; ++type)
    {
        float mx = 0.0f;
        float my = 0.0f;
        f.ToScreen(8.0f + 10.0f * static_cast<float>(type), 30.0f, mx, my);
        dl::OverlayColor c;
        const float un = f.Unit();
        CHECK(type == 0 ? ColourAt(batch, mx + 1.5f * un, my - 6.8f * un, c)
                        : ColourAt(batch, mx, my, c)); // a flag's cloth is above the point
        CHECK(Near(c.r, 0.92f, 0.001f) && Near(c.g, 0.46f, 0.001f));
    }
    little.markers.ClearMarkers();
    // without a plan or a town: nothing breaks, nothing is drawn
    batch.Clear();
    dl::BuildMap(batch, MapScene{}, f);
    CHECK(batch.Count() == 0);
}

void TestRealMap()
{
    const tn::TownData& t = Town();
    static OverlayBatch batch;
    // the whole town inked at once: the largest batch the map can make
    MapScene s;
    s.town = &t;
    s.player = {0.0f, 14.0f, -8.0f};
    int most = 0;
    for (const auto& [w, h] : {std::pair<int, int>{1600, 900}, {2560, 1600}, {1024, 768}})
    {
        batch.Clear();
        const MapFrame f = dl::ComputeMapFrame(w, h, s);
        dl::BuildMap(batch, s, f);
        most = std::max(most, batch.Count());
        CHECK(!batch.Full());
    }
    std::printf("  the whole town on the map: %d of %d vertices\n", most, OverlayBatch::kMaxVertices);
    CHECK(most < OverlayBatch::kMaxVertices * 2 / 3);
}

/// How many vertices have this colour (`a` < 0: whatever the alpha).
int CountColour(const OverlayBatch& b, float r, float g, float bl, float a = -1.0f, float eps = 0.002f)
{
    int n = 0;
    for (int i = 0; i < b.Count(); ++i)
    {
        const dl::OverlayVertex& v = b.Data()[i];
        n += (Near(v.r, r, eps) && Near(v.g, g, eps) && Near(v.b, bl, eps) && (a < 0.0f || Near(v.a, a, eps))) ? 1 : 0;
    }
    return n;
}

/// The area, in square metres of the plan, of the triangles whose three corners all have this colour (r, g, b, a).
double InkArea(const OverlayBatch& b, const MapFrame& f, const dl::OverlayColor& c)
{
    double area = 0.0;
    const dl::OverlayVertex* v = b.Data();
    const auto same = [&](const dl::OverlayVertex& x)
    { return Near(x.r, c.r, 1e-4f) && Near(x.g, c.g, 1e-4f) && Near(x.b, c.b, 1e-4f) && Near(x.a, c.a, 1e-4f); };
    for (int i = 0; i + 2 < b.Count(); i += 3)
    {
        if (same(v[i]) && same(v[i + 1]) && same(v[i + 2]))
        {
            area +=
                0.5 * std::fabs(static_cast<double>(v[i + 1].x - v[i].x) * static_cast<double>(v[i + 2].y - v[i].y) -
                                static_cast<double>(v[i + 2].x - v[i].x) * static_cast<double>(v[i + 1].y - v[i].y));
        }
    }
    const double scale = static_cast<double>(f.Scale());
    return area / (scale * scale);
}

/// A town whose plan is `cells` x `cells` cells of 0.5 m with a round building (radius `radius` metres) in every
/// state.
struct RoundTown
{
    tn::TownData town;
    RoundTown(int cells, float radius)
    {
        town.plan.cell = 0.5f;
        town.plan.x0 = 0.0f;
        town.plan.z0 = 0.0f;
        town.plan.nx = cells;
        town.plan.nz = cells;
        town.plan.sheet.assign(static_cast<std::size_t>(cells) * static_cast<std::size_t>(cells), 0);
        const float mid = 0.25f * static_cast<float>(cells);
        for (int j = 0; j < cells; ++j)
        {
            for (int i = 0; i < cells; ++i)
            {
                const float dx = town.plan.CentreX(i) - mid;
                const float dz = town.plan.CentreZ(j) - mid;
                if (dx * dx + dz * dz <= radius * radius)
                {
                    town.plan.sheet[static_cast<std::size_t>(j * cells + i)] = tn::kPlanBuilding;
                }
            }
        }
    }
};

void TestSmooth()
{
    static OverlayBatch batch;
    const dl::OverlayColor building = dl::map_detail::Neutral(tn::kPlanBuilding);
    // a round building has the area of its circle, and its edge is made of slopes, not of steps of cells; the same with
    // many cells in the window (the ink is then cut on a coarser grid)
    for (const auto& [cells, radius] : {std::pair<int, float>{120, 20.0f}, {600, 60.0f}})
    {
        RoundTown rt(cells, radius);
        MapScene s;
        s.town = &rt.town;
        s.player = {1.0f, 0.0f, 1.0f};
        const MapFrame f = dl::ComputeMapFrame(1600, 900, s);
        batch.Clear();
        dl::BuildMap(batch, s, f);
        const double truth = 3.14159265358979 * static_cast<double>(radius) * static_cast<double>(radius);
        const double area = InkArea(batch, f, building);
        CHECK(std::fabs(area - truth) < 0.03 * truth);
        int slanted = 0;
        int triangles = 0;
        const dl::OverlayVertex* v = batch.Data();
        for (int i = 0; i + 2 < batch.Count(); i += 3)
        {
            if (!(Near(v[i].r, building.r, 1e-4f) && Near(v[i].a, building.a, 1e-4f)))
            {
                continue;
            }
            ++triangles;
            bool slope = false;
            for (int e = 0; e < 3; ++e)
            {
                const float dx = v[i + (e + 1) % 3].x - v[i + e].x;
                const float dy = v[i + (e + 1) % 3].y - v[i + e].y;
                slope = slope || (std::fabs(dx) > 0.3f && std::fabs(dy) > 0.3f);
            }
            slanted += slope ? 1 : 0;
        }
        CHECK(triangles > 40 && slanted >= 40);
        CHECK(!batch.Full());
    }
}

void TestWholeIsland()
{
    // the whole island is inked from the first frame (docs/DESIGN.md 10.4: Nagi grew up there): with the player at the
    // start and no marker, every class of the plan has its ink on the paper
    const tn::TownData& t = Town();
    static OverlayBatch batch;
    MapScene s;
    s.town = &t;
    s.player = t.spawn;
    const MapFrame f = dl::ComputeMapFrame(1600, 900, s);
    batch.Clear();
    dl::BuildMap(batch, s, f);
    for (int cls = 1; cls < tn::kPlanClassCount; ++cls)
    {
        const dl::OverlayColor ink = dl::map_detail::Neutral(cls);
        CHECK(CountColour(batch, ink.r, ink.g, ink.b, ink.a) > 0);
    }
}

void TestNothingToFind()
{
    // the map shows no ring and no mark of a place to go to: the paper holds no ink of the rings, and the marks and
    // papers of the town are not drawn on it
    const tn::TownData& t = Town();
    static OverlayBatch batch;
    MapScene s;
    s.town = &t;
    s.player = t.spawn;
    const MapFrame f = dl::ComputeMapFrame(1600, 900, s);
    batch.Clear();
    dl::BuildMap(batch, s, f);
    CHECK(CountColour(batch, 0.98f, 0.66f, 0.16f) == 0 && CountColour(batch, 0.42f, 0.80f, 1.0f) == 0); // the halo colours of a ring
    // no mark of a paper to take or of a mark to read, whatever the things are doing
    int boxes = 0;
    for (const tn::ThingDef& d : t.things)
    {
        boxes += (d.verb == tn::Verb::Take || d.verb == tn::Verb::Read) ? static_cast<int>(d.boxes.size()) : 0;
    }
    CHECK(boxes > 0);
    tn::TownData bare = t; // the same town with those things taken out: the map must be the same
    std::vector<tn::ThingDef> kept;
    for (const tn::ThingDef& d : t.things)
    {
        if (d.verb != tn::Verb::Take && d.verb != tn::Verb::Read)
        {
            kept.push_back(d);
        }
    }
    bare.things = kept;
    static OverlayBatch other;
    MapScene s2 = s;
    s2.town = &bare;
    batch.Clear();
    other.Clear();
    dl::BuildMap(batch, s, f);
    dl::BuildMap(other, s2, f);
    CHECK(batch.Count() == other.Count());
}

void TestThings()
{
    static Little little;
    static OverlayBatch batch;
    constexpr unsigned kEvening = dl::scene::kEvening; // the prop states of a box (scene/SceneData.h)
    constexpr unsigned kNight = dl::scene::kStorm;
    constexpr unsigned kBoth = kEvening | kNight;
    const auto box = [](int state, unsigned states, float x, float z, float hx, float hz, float yaw)
    {
        tn::ThingBox b;
        b.state = static_cast<std::uint8_t>(state);
        b.states = static_cast<std::uint8_t>(states);
        b.centre = {x, 1.0f, z};
        b.half = {hx, 1.0f, hz};
        b.yaw = yaw;
        return b;
    };
    const auto thing = [](const char* name, tn::Verb verb)
    {
        tn::ThingDef t;
        t.name = name;
        t.verb = verb;
        return t;
    };
    tn::ThingDef gate = thing("gate", tn::Verb::Open); // in the evening and the storm night: wide when shut, narrow when open
    gate.boxes = {box(0, kBoth, 15.0f, 45.0f, 4.0f, 1.0f, 0.0f), box(1, kBoth, 15.0f, 45.0f, 1.0f, 1.0f, 0.0f)};
    tn::ThingDef crate = thing("crate", tn::Verb::Push); // in the evening only: moves from x 30 to x 40
    crate.boxes = {box(0, kEvening, 30.0f, 45.0f, 1.5f, 1.5f, 0.6f), box(1, kEvening, 40.0f, 45.0f, 1.5f, 1.5f, 0.6f)};
    tn::ThingDef bell = thing("note", tn::Verb::Take); // a paper to take: not drawn, the map shows the town and not what there is to find in it
    bell.boxes = {box(0, kBoth, 50.0f, 45.0f, 1.5f, 1.5f, 0.0f)};
    tn::ThingDef mast = thing("mast", tn::Verb::Open); // in the storm night only: not in the island the map draws
    mast.boxes = {box(0, kNight, 60.0f, 45.0f, 1.5f, 1.5f, 0.0f)};
    little.town.things = {gate, crate, bell, mast};
    MapScene s;
    s.town = &little.town;
    s.player = {20.0f, 0.0f, 20.0f};
    const MapFrame f = dl::ComputeMapFrame(1600, 900, s);
    const auto warm = [&](float x, float z, float& alpha)
    {
        float sx = 0.0f, sy = 0.0f;
        f.ToScreen(x, z, sx, sy);
        dl::OverlayColor c;
        alpha = 0.0f;
        const bool found = ColourAt(batch, sx, sy, c) && Near(c.r, 0.55f, 0.002f) && Near(c.g, 0.22f, 0.002f);
        alpha = c.a;
        return found;
    };
    const auto build = [&]()
    {
        batch.Clear();
        dl::BuildMap(batch, s, f);
    };
    float alpha = 0.0f;
    // everything shut: the wide gate and the crate where it stands, strong
    build();
    CHECK(warm(15.0f, 45.0f, alpha) && alpha > 0.9f && warm(18.0f, 45.0f, alpha)); // 3 m from the middle: the wide box
    CHECK(warm(30.0f, 45.0f, alpha) && alpha > 0.9f && !warm(40.0f, 45.0f, alpha));
    CHECK(CountColour(batch, 0.98f, 0.94f, 0.80f, 0.95f) == 0); // nothing is in its second state: no outline
    CHECK(!warm(50.0f, 45.0f, alpha));                          // the paper is not drawn
    CHECK(!warm(60.0f, 45.0f, alpha));                          // a box of the storm night only is not drawn
    // the gate opened and the crate pushed: the gate is narrow, the crate is where it was pushed to, both have an
    // outline
    s.thingOpen[0] = true;
    s.thingOpen[1] = true;
    build();
    CHECK(warm(15.0f, 45.0f, alpha) && !warm(18.0f, 45.0f, alpha));
    CHECK(!warm(30.0f, 45.0f, alpha) && warm(40.0f, 45.0f, alpha));
    CHECK(CountColour(batch, 0.98f, 0.94f, 0.80f, 0.95f) >=
          2 * 4 * 6); // two things, each seen in the evening: four edges of a quad
    // a thing that is not there yet (it comes after another) is not drawn, and is when it is there
    s.thingOpen.fill(false);
    s.thingGone[0] = true;
    build();
    CHECK(!warm(15.0f, 45.0f, alpha) && warm(30.0f, 45.0f, alpha));
    s.thingGone.fill(false);
    // a thing that is small is still a few pixels wide, and every corner stays on the paper
    little.town.things[0].boxes[0].half = {0.05f, 0.05f, 0.0f};
    build();
    CHECK(warm(15.0f, 45.0f, alpha));
    bool inside = true;
    for (int i = 0; i < batch.Count(); ++i)
    {
        inside = inside && batch.Data()[i].x >= -1.0f && batch.Data()[i].x <= 1601.0f && batch.Data()[i].y >= -1.0f &&
                 batch.Data()[i].y <= 901.0f;
    }
    CHECK(inside);
    little.town.things.clear();
}

void TestCache()
{
    const tn::TownData& t = Town();
    static OverlayBatch plain;
    static OverlayBatch cached;
    tn::MapMarkers m;
    MapScene s;
    s.town = &t;
    s.markers = &m;
    s.player = t.spawn;
    dl::MapCache cache;
    const MapFrame f = dl::ComputeMapFrame(1600, 900, s);
    plain.Clear();
    dl::BuildMap(plain, s, f);
    cached.Clear();
    dl::BuildMap(cached, s, f, &cache);
    CHECK(cache.rebuilds == 1 && plain.Count() == cached.Count());
    bool same = plain.Count() == cached.Count();
    for (int i = 0; same && i < plain.Count(); ++i)
    {
        same = plain.Data()[i].x == cached.Data()[i].x && plain.Data()[i].y == cached.Data()[i].y &&
               plain.Data()[i].r == cached.Data()[i].r && plain.Data()[i].a == cached.Data()[i].a;
    }
    CHECK(same);
    // the same again, a marker, the pointer, the player moving a little: the layer is kept
    m.ToggleMarker({10.0f, 10.0f, 2}, 3.0f);
    s.player.x += 0.3f;
    s.yaw = 1.0f;
    cached.Clear();
    dl::BuildMap(cached, s, f, &cache);
    CHECK(cache.rebuilds == 1);
    // what it shows changes: the window moves, the screen changes
    s.zoom = 2.0f;
    const MapFrame zoomed = dl::ComputeMapFrame(1600, 900, s);
    cached.Clear();
    dl::BuildMap(cached, s, zoomed, &cache);
    CHECK(cache.rebuilds == 2);
    const MapFrame small = dl::ComputeMapFrame(1024, 768, s);
    cached.Clear();
    dl::BuildMap(cached, s, small, &cache);
    CHECK(cache.rebuilds == 3);
    cached.Clear();
    dl::BuildMap(cached, s, small, &cache);
    CHECK(cache.rebuilds == 3);
}

/// Every place of data/help.tsv is a place of the town file by its name: the map finds the circle's place by it.
void TestHelpPlaces()
{
    const tn::TownData& t = Town();
    dl::help::Clues clues;
    std::string error;
    const bool loaded = clues.Load("data/help.tsv", error);
    CHECK(loaded && !clues.Rows().empty());
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
        return;
    }
    int gaps = 0;
    for (const dl::help::Clue& c : clues.Rows())
    {
        if (c.place.empty())
        {
            ++gaps;
            continue;
        }
        bool found = false;
        for (const tn::Place& p : t.places)
        {
            found = found || p.name == c.place;
        }
        if (!found)
        {
            std::printf("  help: the place of %s, \"%s\", is no place of the town\n", c.fact.c_str(), c.place.c_str());
        }
        CHECK(found);
    }
    std::printf("  help: %d of %zu clues have no place in the town (gaps)\n", gaps, clues.Rows().size());
}

void TestNames()
{
    const tn::TownData& t = Town();
    std::vector<dl::mapnames::Name> rows;
    std::string error;
    CHECK(dl::mapnames::Load("data/mapnames.tsv", rows, error) && !rows.empty());
    dl::beats::BeatPlaces ending;
    CHECK(ending.Load("data/ending.tsv", error));
    MapScene s;
    s.town = &t;
    for (const dl::mapnames::Name& row : rows)
    {
        const auto at = std::find_if(t.places.begin(), t.places.end(), [&row](const tn::Place& p) { return p.name == row.place; });
        const dl::beats::Place* end = ending.FindPlace(row.place);
        CHECK(at != t.places.end() || end != nullptr);
        if (at != t.places.end())
        {
            s.names.push_back({at->at.x, at->at.z, row.shown});
        }
        else if (end != nullptr)
        {
            s.names.push_back({end->at.x, end->at.z, row.shown});
        }
    }
    const auto drawn = [&s]
    {
        const MapFrame f = dl::ComputeMapFrame(1600, 900, s);
        auto batch = std::make_unique<OverlayBatch>();
        dl::map_detail::MapLabels labels;
        return dl::map_detail::DrawNames(*batch, s, f, f.Unit(), labels);
    };
    const int whole = drawn();
    std::printf("  names: %d of %zu on the whole island\n", whole, rows.size());
    CHECK(whole >= 5); // the lighthouse, the church, the market, the office and the studio at least
    MapScene two;
    two.town = &t;
    two.names = {{s.names[0].x, s.names[0].z, "first"}, {s.names[0].x + 4.0f, s.names[0].z, "second"}};
    s = two;
    CHECK(drawn() == 2); // the second goes under it
    s.names.push_back({two.names[0].x + 2.0f, two.names[0].z, "third"});
    s.names.push_back({two.names[0].x + 2.0f, two.names[0].z, "fourth"});
    CHECK(drawn() <= 3); // over it, under it, and no more: the first weigh more
    // the numbers of the photos: right of the ring, left of it where a word is, and none where both sides are taken
    const float px = two.names[0].x;
    const float pz = two.names[0].z;
    const auto numbers = [&](std::vector<dl::MapSpot> spots)
    {
        dl::MapScene photos = s;
        photos.zoom = 1.0f;
        photos.spots = std::move(spots);
        const dl::MapFrame f = dl::ComputeMapFrame(640, 360, photos);
        auto batch = std::make_unique<dl::OverlayBatch>();
        dl::map_detail::MapLabels labels;
        dl::map_detail::DrawPencil(*batch, photos, f, f.Unit(), labels);
        return labels.taken;
    };
    const auto pair = numbers({{px, pz, "N1"}, {px, pz, "N2"}, {px, pz, "N3"}});
    CHECK(pair.size() == 2 && pair[1].x1 < pair[0].x0);
    CHECK(numbers({{px, pz, "N1"}, {px, pz > 0.0f ? pz - 40.0f : pz + 40.0f, "N2"}}).size() == 2);
    std::vector<dl::mapnames::Name> kept = rows;
    CHECK(!dl::mapnames::Parse("alone\n", kept, error) && !dl::mapnames::Parse("a\tb\na\tc\n", kept, error) && kept.size() == rows.size());
}

void TestEveryView()
{
    // every zoom, every corner, small and large screens, two marker shapes: nothing leaves the screen, nothing
    // overflows
    const tn::TownData& t = Town();
    static OverlayBatch batch;
    tn::MapMarkers m;
    for (int k = 0; k < 10; ++k)
    {
        m.ToggleMarker({-80.0f + 16.0f * static_cast<float>(k), -70.0f + 14.0f * static_cast<float>(k), k % 6}, 2.0f);
    }
    MapScene s;
    s.town = &t;
    s.markers = &m;
    s.player = t.spawn;
    int most = 0;
    for (const auto& [w, h] : {std::pair<int, int>{1600, 900}, {800, 800}, {2560, 1600}})
    {
        for (const float zoom : {1.0f, 2.0f, 4.0f})
        {
            for (const auto& [px, pz] : {std::pair<float, float>{0.0f, 0.0f}, {-500.0f, -500.0f}, {500.0f, 500.0f}})
            {
                for (int shape = 0; shape < 2; ++shape)
                {
                    s.zoom = zoom;
                    s.panX = px;
                    s.panZ = pz;
                    s.markerType = shape * 3;
                    const MapFrame f = dl::ComputeMapFrame(w, h, s);
                    batch.Clear();
                    dl::BuildMap(batch, s, f);
                    CHECK(!batch.Full());
                    bool inside = true;
                    for (int i = 0; i < batch.Count(); ++i)
                    {
                        const dl::OverlayVertex& v = batch.Data()[i];
                        inside = inside && std::isfinite(v.x) && std::isfinite(v.y) && v.x >= -1.0f &&
                                 v.x <= static_cast<float>(w) + 1.0f && v.y >= -1.0f &&
                                 v.y <= static_cast<float>(h) + 1.0f;
                    }
                    if (!inside)
                    {
                        std::printf("  %d x %d, zoom %.0f, pan %.0f\n", w, h, zoom, px);
                    }
                    CHECK(inside);
                    most = std::max(most, batch.Count());
                }
            }
        }
    }
    std::printf("  the largest map of all views: %d of %d vertices\n", most, OverlayBatch::kMaxVertices);
}

} // namespace

int main()
{
    TestPlan();
    TestMarkers();
    TestFrame();
    InBothFaces([&] { TestFrame(); });
    TestInk();
    TestRealMap();
    TestSmooth();
    TestWholeIsland();
    TestNothingToFind();
    TestThings();
    TestCache();
    TestEveryView();
    InBothFaces([&] { TestEveryView(); });
    TestHelpPlaces();
    TestNames();
    InBothFaces([&] { TestHelpPlaces(); });
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}