// MapTypes.h - the plain data of the map (render/MapView.h): what it shows now (MapScene), where the paper is on the
// screen (MapFrame), the buttons beside it (MapOption) and the ink and the fog kept between frames (MapCacheKey,
// MapCache). No drawing here.
#pragma once

#include "render/OverlayBatch.h"
#include "scene/Camera.h"
#include "scene/MapMemory.h"
#include "scene/Town.h"

#include <array>
#include <memory>

namespace dl
{
/// What the map shows now.
struct MapScene
{
    const town::TownData* town = nullptr;
    const town::MapMemory* memory = nullptr;
    int top = 0;        ///< the sheet on top: 0 = A, 1 = B
    int mode = 0;       ///< 0 normal, 1 differences only
    float zoom = 1.0f;  ///< 1 = the whole plan; up to 4 (MapFrame clamps it)
    float panX = 0.0f;  ///< UNITS: metres: the window's centre east of the plan's centre
    float panZ = 0.0f;  ///< UNITS: metres: the window's centre north of the plan's centre
    int markerType = 0; ///< the shape the next marker will have (shown on its button)
    Vec3 player{};
    float yaw = 0.0f;        ///< where the camera looks (0 = north, + toward east)
    bool hasLantern = false; ///< the lantern is set down
    Vec3 lantern{};
    std::array<bool, 64> thingOpen{}; ///< which things of town.things are in their second state (opened, moved)
    std::array<bool, 64> thingGone{}; ///< which things of town.things are not there yet (they come after another)
};

/// Where the paper is on the screen, and which part of the plan it shows.
struct MapFrame
{
    bool valid = false;
    int screenW = 0;
    int screenH = 0;
    float px = 0.0f; ///< the paper, in pixels
    float py = 0.0f;
    float size = 0.0f;
    float wx0 = 0.0f;    ///< the west edge of the window on the plan, metres
    float wz1 = 0.0f;    ///< the north edge
    float extent = 1.0f; ///< metres across (the window is square)

    float Scale() const
    {
        return size / extent;
    }
    void ToScreen(float x, float z, float& sx, float& sy) const
    {
        sx = px + (x - wx0) * Scale();
        sy = py + (wz1 - z) * Scale();
    }
    bool Inside(float sx, float sy) const
    {
        return valid && sx >= px && sx <= px + size && sy >= py && sy <= py + size;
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
    kOptMap = 0,
    kOptDifference = 1,
    kOptZoomIn = 2,
    kOptZoomOut = 3,
    kOptCentre = 4,
    kOptMarker = 5,
    kOptCount = 6,
};

/// What the cached layer was made from: when any of it changes the layer is made again.
struct MapCacheKey
{
    const void* plan = nullptr;
    const void* memory = nullptr;
    int seen = -1;
    int top = -1;
    int mode = -1;
    float px = 0.0f, py = 0.0f, size = 0.0f, wx0 = 0.0f, wz1 = 0.0f, extent = 0.0f;
    bool operator==(const MapCacheKey&) const = default;
};

/// The ink and the fog, kept between frames. Hold one for the map; pass it to BuildMap.
struct MapCache
{
    std::unique_ptr<OverlayBatch> layer;
    MapCacheKey key;
    bool valid = false;
    int rebuilds = 0; ///< how many times the layer was made (for the tests)
    void Invalidate()
    {
        valid = false;
    }
};
} // namespace dl
