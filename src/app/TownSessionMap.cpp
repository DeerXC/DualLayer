// TownSessionMap.cpp - TownSession: the map and the notebook (docs/DESIGN.md 10.4): their keys, opening and closing
// them, the options of the map, and the markers left on it.
#include "app/TownSession.h"

#include "app/Input.h"
#include "core/Log.h"

#include <algorithm>

namespace dl
{

namespace
{

constexpr float kMapPanSpeed = 50.0f; // UNITS: metres per second at zoom 1 (slower when zoomed in)
constexpr float kMapZoomStep = 1.25f; // one press of + or - (or a click on its button)
constexpr float kMarkerGrab = 10.0f;  // UNITS: pixels: a marker this close to the pointer is the one that is taken away

} // namespace

void TownSession::MapKeys(const Frame& frame)
{
    const bool m = input::PressedOnce('M', m_mapDown, frame.focused);
    if (!m_mapOpen)
    {
        if (m && m_sinking < 0.0f)
        {
            OpenMap();
        }
        return;
    }
    const bool escape = m_window.ConsumeEscape();
    const bool tab =
        input::PressedOnce(VK_TAB, m_tabDown, frame.focused); // (SwitchMoment does not run while the map is open)
    if (m || escape)
    {
        CloseMap();
        return;
    }
    if (tab)
    {
        m_mapTop = 1 - m_mapTop; // the other sheet on top
    }
    // the keys that do what the buttons do: T the next shape, + and - (also the number pad and the page keys) zoom, C
    // or R the view back on the body; the arrow keys move the window
    int option = -1;
    if (input::PressedOnce('T', m_markerTypeDown, frame.focused))
    {
        option = kOptMarker;
    }
    const bool zoomIn = input::IsDown(VK_OEM_PLUS) || input::IsDown(VK_ADD) || input::IsDown(VK_PRIOR);
    const bool zoomOut = input::IsDown(VK_OEM_MINUS) || input::IsDown(VK_SUBTRACT) || input::IsDown(VK_NEXT);
    bool zoomInDown = m_zoomInDown;
    bool zoomOutDown = m_zoomOutDown;
    if (frame.focused && zoomIn && !zoomInDown)
    {
        option = kOptZoomIn;
    }
    if (frame.focused && zoomOut && !zoomOutDown)
    {
        option = kOptZoomOut;
    }
    m_zoomInDown = frame.focused && zoomIn;
    m_zoomOutDown = frame.focused && zoomOut;
    if (input::PressedOnce('C', m_centreDown, frame.focused) || frame.resetPressed)
    {
        option = kOptCentre;
    }
    if (m_window.ConsumeMapClick())
    {
        int cx = 0, cy = 0;
        if (m_window.CursorClient(cx, cy))
        {
            const MapScene scene = MakeMapScene(frame);
            const MapFrame map = ComputeMapFrame(m_gpu.device->Width(), m_gpu.device->Height(), scene);
            const int clicked = MapOptionAt(map, static_cast<float>(cx), static_cast<float>(cy));
            if (clicked >= 0)
            {
                option = clicked;
            }
        }
    }
    if (option >= 0)
    {
        ApplyMapOption(frame, option);
    }
    if (frame.focused)
    {
        const float pan = kMapPanSpeed * frame.dt / m_mapZoom;
        const float dx = (input::IsDown(VK_RIGHT) ? 1.0f : 0.0f) - (input::IsDown(VK_LEFT) ? 1.0f : 0.0f);
        const float dz = (input::IsDown(VK_UP) ? 1.0f : 0.0f) - (input::IsDown(VK_DOWN) ? 1.0f : 0.0f);
        m_mapPanX = std::clamp(m_mapPanX + dx * pan, -200.0f, 200.0f);
        m_mapPanZ = std::clamp(m_mapPanZ + dz * pan, -200.0f, 200.0f);
    }
    if (frame.usePressed)
    {
        PlaceMarker(frame);
    }
}

void TownSession::BookKeys(const Frame& frame)
{
    const bool j = input::PressedOnce('J', m_bookDown, frame.focused);
    if (m_mapOpen)
    {
        return;
    }
    if (!m_bookOpen)
    {
        if (j && m_sinking < 0.0f)
        {
            m_bookOpen = true;
            m_notebook.MarkRead(); // looked at: the mark goes
        }
        return;
    }
    if (j || m_window.ConsumeEscape())
    {
        m_bookOpen = false;
    }
}

void TownSession::ApplyMapOption(const Frame& frame, int option)
{
    switch (option)
    {
    case kOptMap:
    case kOptDifference:
        m_mapMode = option == kOptDifference ? 1 : 0;
        break;
    case kOptZoomIn:
        m_mapZoom = std::min(4.0f, m_mapZoom * kMapZoomStep);
        break;
    case kOptZoomOut:
        m_mapZoom = std::max(1.0f, m_mapZoom / kMapZoomStep);
        if (m_mapZoom < 1.02f)
        {
            m_mapZoom = 1.0f;
            m_mapPanX = 0.0f; // the whole town: nothing to move
            m_mapPanZ = 0.0f;
        }
        break;
    case kOptCentre:
    {
        // the window on the body (at zoom 1 the whole town is in it anyway)
        const town::Plan& plan = m_town.plan;
        const Vec3 at = frame.walking ? m_player.Feet() : m_camera.Position();
        m_mapPanX = at.x - (plan.x0 + 0.5f * static_cast<float>(plan.nx) * plan.cell);
        m_mapPanZ = at.z - (plan.z0 + 0.5f * static_cast<float>(plan.nz) * plan.cell);
        if (m_mapZoom <= 1.0f)
        {
            m_mapZoom = 2.0f;
        }
        break;
    }
    case kOptMarker:
        m_markerType = (m_markerType + 1) % town::MapMemory::kMarkerTypes;
        DL_LOG_INFO("Map", "marker shape %d of %d", m_markerType + 1, town::MapMemory::kMarkerTypes);
        break;
    default:
        break;
    }
}

void TownSession::OpenMap()
{
    m_mapOpen = true;
    m_mapOpened = true;
    m_mapTop = m_gpu.models.CollisionLayer(); // the sheet of the moment the player is in is on top
    m_mapZoom = 1.0f;                         // the whole town, under its fog
    m_mapPanX = 0.0f;
    m_mapPanZ = 0.0f;
    m_mapWasCaptured = m_window.MouseCaptured();
    m_window.SetMouseCaptured(false); // the pointer is free: it marks
    m_window.SetCaptureAllowed(false);
    m_window.SetEscapeQuits(false);
    DL_LOG_INFO("Map", "opened: %d cells seen, %d markers", m_memory.SeenCount(), m_memory.MarkerCount());
}

void TownSession::CloseMap()
{
    m_mapOpen = false;
    m_window.SetCaptureAllowed(true);
    m_window.SetEscapeQuits(true);
    if (m_mapWasCaptured)
    {
        m_window.SetMouseCaptured(true);
    }
}

MapScene TownSession::MakeMapScene(const Frame& frame) const
{
    MapScene scene;
    scene.town = &m_town;
    scene.memory = &m_memory;
    scene.top = m_mapTop;
    scene.mode = m_mapMode;
    scene.zoom = m_mapZoom;
    scene.panX = m_mapPanX;
    scene.panZ = m_mapPanZ;
    scene.markerType = m_markerType;
    for (std::size_t k = 0; k < m_town.things.size() && k < scene.thingOpen.size(); ++k)
    {
        scene.thingOpen[k] = m_things.Open(k);
        scene.thingGone[k] = !m_things.Exists(k);
    }
    scene.player = frame.walking ? m_player.Feet() : m_camera.Position();
    scene.yaw = m_camera.Yaw();
    scene.hasLantern = !m_lantern.Carried();
    scene.lantern = m_lantern.At();
    return scene;
}

void TownSession::PlaceMarker(const Frame& frame)
{
    const MapScene scene = MakeMapScene(frame);
    const MapFrame paper = ComputeMapFrame(m_gpu.device->Width(), m_gpu.device->Height(), scene);
    float x = scene.player.x;
    float z = scene.player.z;
    int cx = 0;
    int cy = 0;
    float wx = 0.0f;
    float wz = 0.0f;
    if (m_window.CursorClient(cx, cy) && paper.ToWorld(static_cast<float>(cx), static_cast<float>(cy), wx, wz))
    {
        x = wx; // where the pointer is on the paper (else where the body is)
        z = wz;
    }
    float y = m_town.sea;
    float floorY = 0.0f;
    if (m_moments.FloorAt(x, z, 120.0f, -40.0f, 0, floorY) || m_moments.FloorAt(x, z, 120.0f, -40.0f, 1, floorY))
    {
        y = floorY;
    }
    const float grab = paper.valid ? kMarkerGrab / paper.Scale() : 3.0f;
    const bool placed = m_memory.ToggleMarker({x, y, z, m_markerType, m_mapTop}, grab);
    DL_LOG_INFO("Map", "marker %s (shape %d, sheet %s) at %.0f %.0f (%d of %d)", placed ? "placed" : "taken away",
                m_markerType + 1, m_mapTop == 0 ? "A" : "B", static_cast<double>(x), static_cast<double>(z),
                m_memory.MarkerCount(), town::MapMemory::kMaxMarkers);
}

} // namespace dl
