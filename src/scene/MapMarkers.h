// MapMarkers.h - the markers the player leaves on the map (docs/DESIGN.md 10.4).
// Markers:   up to kMaxMarkers; each is a place of the plan with one of kMarkerTypes shapes. Marking a place that already
//            has a marker takes it away; an eleventh marker takes the oldest one's place. No text.
// Plain data and plain maths, no Windows, no Direct3D: tested without a window (tests/test_map.cpp).
// UNITS: metres. Plan: x east, z north (the island seen from above).
#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <vector>

namespace dl::town
{

struct MapMarker
{
    float x = 0.0f;
    float z = 0.0f;
    int type = 0; ///< the shape: 0 .. kMarkerTypes - 1
};

class MapMarkers
{
  public:
    static constexpr int kMaxMarkers = 10;
    static constexpr int kMarkerTypes = 6;

    int MarkerCount() const
    {
        return static_cast<int>(m_markers.size());
    }

    const MapMarker& Marker(int k) const
    {
        return m_markers[static_cast<std::size_t>(k)];
    }

    /// A marker where there is none within `takeAwayWithin` metres of m; else the nearest one there is taken away. True
    /// when one was placed. An eleventh marker takes the place of the oldest.
    bool ToggleMarker(const MapMarker& m, float takeAwayWithin)
    {
        if (!std::isfinite(m.x) || !std::isfinite(m.z))
        {
            return false;
        }
        int nearest = -1;
        float best = takeAwayWithin * takeAwayWithin;
        for (int k = 0; k < MarkerCount(); ++k)
        {
            const float dx = m_markers[static_cast<std::size_t>(k)].x - m.x;
            const float dz = m_markers[static_cast<std::size_t>(k)].z - m.z;
            if (dx * dx + dz * dz <= best)
            {
                best = dx * dx + dz * dz;
                nearest = k;
            }
        }
        if (nearest >= 0)
        {
            m_markers.erase(m_markers.begin() + nearest);
            return false;
        }
        if (MarkerCount() >= kMaxMarkers)
        {
            m_markers.erase(m_markers.begin());
        }
        MapMarker mark = m;
        mark.type = std::clamp(mark.type, 0, kMarkerTypes - 1);
        m_markers.push_back(mark);
        return true;
    }

    void ClearMarkers()
    {
        m_markers.clear();
    }

  private:
    std::vector<MapMarker> m_markers;
};

} // namespace dl::town
