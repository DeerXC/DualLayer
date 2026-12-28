// MapTypes.h - the plain data of the map (render/MapView.h): what it shows now (MapScene), where the paper is on the
// screen (MapFrame), the buttons beside it (MapOption) and the ink kept between frames (MapCacheKey, MapCache). No
// drawing here.
#pragma once

#include "render/OverlayBatch.h"
#include "scene/Camera.h"
#include "scene/MapMarkers.h"
#include "scene/Town.h"

#include <algorithm>
#include <array>
#include <memory>
#include <string>
#include <vector>

namespace dl
{
/// UNITS: pixels: the page of the notebook the map is drawn on.
struct MapPage
{
    float x = 0.0f;
    float y = 0.0f;
    float w = 0.0f; ///< 0: the whole window
    float h = 0.0f;
};

/// The spot of a photo she has entered (DESIGN 10.4: marked only then; finding it is the puzzle).
struct MapSpot
{
    float x = 0.0f; ///< UNITS: metres
    float z = 0.0f;
    std::string id; ///< "N1" .. "E4"
};

/// What the map shows now.
struct MapScene
{
    MapPage page{};
    const town::TownData* town = nullptr;
    const town::MapMarkers* markers = nullptr;
    float zoom = 1.0f;  ///< 1 = the whole island; up to 4 (MapFrame clamps it)
    float panX = 0.0f;  ///< UNITS: metres: the window's centre east of the island's middle
    float panZ = 0.0f;  ///< UNITS: metres: the window's centre north of the island's middle
    int markerType = 0; ///< the shape the next marker will have (shown on its button)
    Vec3 player{};
    float yaw = 0.0f; ///< where the camera looks (0 = north, + toward east)
    std::vector<MapSpot> spots;
    std::vector<MapSpot> names; ///< the names of places, the weightiest first (scene/MapNames.h)
    bool circle = false; ///< help when stuck has named a place (DESIGN 10.9): a pencil circle at circleX, circleZ
    float circleX = 0.0f;
    float circleZ = 0.0f;
    std::array<bool, 64> thingOpen{}; ///< which things of town.things are in their second state (opened, moved)
    std::array<bool, 64> thingGone{}; ///< which things of town.things are not there yet (they come after another)
};

/// Where the paper is on the screen, and which part of the plan it shows.
struct MapFrame
{
    bool valid = false;
    MapPage page{};  ///< the page, or the whole window
    float px = 0.0f; ///< the paper of the plan, in pixels
    float py = 0.0f;
    float size = 0.0f;   ///< its width
    float high = 0.0f;   ///< its height
    float wx0 = 0.0f;    ///< the west edge of the window on the plan, metres
    float wz1 = 0.0f;    ///< the north edge
    float extent = 1.0f; ///< metres across, from west to east

    float Scale() const
    {
        return size / extent;
    }
    /// UNITS: pixels: one unit of the marks (the arrow, the rings, the markers), about 4.4 at 1080 rows.
    float Unit() const
    {
        return std::max(1.0f, high / 195.0f);
    }
    /// Metres from the north edge to the south edge.
    float Down() const
    {
        return high / Scale();
    }
    void ToScreen(float x, float z, float& sx, float& sy) const
    {
        sx = px + (x - wx0) * Scale();
        sy = py + (wz1 - z) * Scale();
    }
    bool Inside(float sx, float sy) const
    {
        return valid && sx >= px && sx <= px + size && sy >= py && sy <= py + high;
    }
    /// The place of the plan under a point of the screen; false when the point is not on the paper.
    bool ToWorld(float sx, float sy, float& x, float& z) const
    {
        if (!Inside(sx, sy))
        {
            return false;
        }
        x = wx0 + (sx - px) / Scale();
        z = wz1 - (sy - py) / Scale();
        return true;
    }
};

/// The buttons beside the paper, top to bottom.
enum MapOption : int
{
    kOptZoomIn = 0,
    kOptZoomOut = 1,
    kOptCentre = 2,
    kOptMarker = 3,
    kOptCount = 4,
};

/// What the cached layer was made from: when any of it changes the layer is made again.
struct MapCacheKey
{
    const void* plan = nullptr;
    float px = 0.0f, py = 0.0f, size = 0.0f, high = 0.0f, wx0 = 0.0f, wz1 = 0.0f, extent = 0.0f;
    bool operator==(const MapCacheKey&) const = default;
};

/// The ink, kept between frames. Hold one for the map; pass it to BuildMap.
struct MapCache
{
    std::unique_ptr<OverlayBatch> layer;
    MapCacheKey key;
    bool valid = false;
    int rebuilds = 0; ///< how many times the layer was made (for the tests)
};
} // namespace dl
