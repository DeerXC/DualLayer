// TownSessionMap.cpp - TownSession: the notebook and its map page (docs/DESIGN.md 4, 10.4): their keys, opening and closing, the options of the map, and the markers left on it.
#include "app/TownSession.h"

#include "app/Input.h"
#include "core/Log.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kMapPanSpeed = 50.0f; // UNITS: metres per second at zoom 1 (slower when zoomed in)
constexpr float kMapZoomStep = 1.25f; // one press of + or - (or a click on its button)
constexpr float kMarkerGrab = 10.0f;  // UNITS: pixels: a marker this close to the pointer is the one that is taken away

} // namespace

void TownSession::BookKeys(Frame& frame)
{
    // read always: they remember the keys, so one held down as the book opens does nothing in it
    const bool q = input::PressedOnce('Q', m_bookDown, frame.focused);
    const bool m = input::PressedOnce('M', m_mapDown, frame.focused);
    const bool right = input::PressedOnce(VK_RIGHT, m_rightDown, frame.focused) && !m_book.OnMap(); // there the arrows move the map
    const bool left = input::PressedOnce(VK_LEFT, m_leftDown, frame.focused) && !m_book.OnMap();
    const bool on = input::PressedOnce('D', m_pageOnDown, frame.focused) || right;
    const bool back = input::PressedOnce('A', m_pageBackDown, frame.focused) || left;
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    const day::Day& day = m_scene.Progress();
    m_book.SetWindow(width, height);
    if (m_scene.Moment() != day::Moment::Night)
    {
        m_book.Pages().Looked(m_scene.Through());
    }
    // the names of the saved come at once, and nothing but words may play beside them; a clue waits for the end of a scene
    const bool scene = m_book.TellsNames() ? m_beat.HoldsCamera() : m_beat.Playing();
    m_book.Update(frame.dt, day, !m_opening && m_ending.empty() && day.Has(pages::kCopied),
                  m_scene.Returned() && m_scene.Moment() == day::Moment::Night && m_ending.empty(),
                  !LineShown() && m_wordsLeft <= 0.0f && !scene && !AtWork() && !m_gpu.models.Switching() && m_ending.empty() && m_scene.Camera().Reach() <= 0.0f); // no clue beside a scene or her hands at work, over a print or the raised camera, and none once Sora is found
    if (const bool news = m_book.News(); news != m_newsHeard)
    {
        if (news)
        {
            m_sound.Play("pencil"); // the slip in the corner
        }
        m_newsHeard = news;
    }
    if (const int strokes = m_book.Strokes(); strokes != m_strokesHeard)
    {
        if (strokes > m_strokesHeard)
        {
            m_sound.Play("pencil");
        }
        m_strokesHeard = strokes;
    }
    if (m_talk.Running() || m_fan.OnScreen())
    {
        PhotoKeys(frame, q && m_ending.empty(), (on ? 1 : 0) - (back ? 1 : 0));
        return;
    }
    if (!m_book.IsOpen())
    {
        m_offerBookLeft = std::max(0.0f, m_offerBookLeft - frame.dt);
        // not under the raised camera and not in the ripple: both belong to the moment on the screen
        if ((q || m) && !m_beat.Locked() && !m_passage.Busy() && !m_opening && m_ending.empty() && frame.walking && !m_wayBack.Sinking() && m_scene.Camera().Reach() <= 0.0f && !m_gpu.models.Switching())
        {
            m_offerBookLeft = q ? 0.0f : m_offerBookLeft;
            OpenBook(m);
        }
        return;
    }
    if (q || m_window.ConsumeEscape() || frame.backPressed || (m && m_book.OnMap()))
    {
        SpendBack(frame);
        CloseBook();
        return;
    }
    if (m)
    {
        m_sound.Play("page_turn");
        m_book.OpenAt(pages::Page::Map, day);
        return;
    }
    if (on != back)
    {
        m_sound.Play("page_turn");
        m_book.Turn(on ? 1 : -1, day);
        return;
    }
    if (frame.turnOverPressed && m_book.Pages().Current().page == pages::Page::Album)
    {
        m_book.TurnNext();
        m_sound.Play("photo_show");
    }
    int cx = 0;
    int cy = 0;
    bool grabbed = false;
    if (m_window.ConsumeMapClick())
    {
        const pages::Page page = m_book.Pages().Current().page;
        const int turned = m_book.Turned();
        const bool inside = m_window.CursorClient(cx, cy);
        const bool hit = inside && m_book.Click(static_cast<float>(cx), static_cast<float>(cy), day); // a tab or a photo
        if (m_book.Pages().Current().page != page)
        {
            m_sound.Play("page_turn");
        }
        else if (m_book.Turned() != turned)
        {
            m_sound.Play("photo_show");
        }
        if (inside && !hit && m_book.OnMap())
        {
            const MapFrame map = ComputeMapFrame(m_gpu.device->Width(), m_gpu.device->Height(), MakeMapScene(frame));
            const int clicked = MapOptionAt(map, static_cast<float>(cx), static_cast<float>(cy));
            if (clicked >= 0)
            {
                ApplyMapOption(frame, clicked);
            }
            grabbed = clicked < 0 && map.Inside(static_cast<float>(cx), static_cast<float>(cy));
        }
    }
    if (m_book.OnMap())
    {
        MapKeys(frame);
        MoveMapByHand(frame, grabbed, cx, cy);
    }
}

void TownSession::MoveMapByHand(const Frame& frame, bool grabbed, int x, int y)
{
    const int width = m_gpu.device->Width();
    const int height = m_gpu.device->Height();
    if (grabbed)
    {
        m_mapHeld = true;
        m_mapHeldX = x;
        m_mapHeldY = y;
    }
    m_mapHeld = m_mapHeld && frame.focused && input::IsDown(VK_LBUTTON);
    const bool pointer = !m_run.Active() && m_window.CursorClient(x, y);
    if (m_mapHeld && pointer)
    {
        const MapFrame map = ComputeMapFrame(width, height, MakeMapScene(frame));
        m_mapPanX -= static_cast<float>(x - m_mapHeldX) / map.Scale(); // the paper goes with the hand
        m_mapPanZ += static_cast<float>(y - m_mapHeldY) / map.Scale();
        m_mapHeldX = x;
        m_mapHeldY = y;
    }
    MapWindow window{m_mapZoom, m_mapPanX, m_mapPanZ};
    if (frame.wheel != 0.0f)
    {
        const float zoom = std::clamp(m_mapZoom * std::pow(kMapZoomStep, frame.wheel), 1.0f, 4.0f);
        window = ZoomedAt(width, height, MakeMapScene(frame), zoom, pointer ? static_cast<float>(x) : -1.0f, static_cast<float>(y));
    }
    window = Held(width, height, MakeMapScene(frame), window);
    m_mapZoom = window.zoom;
    m_mapPanX = window.panX;
    m_mapPanZ = window.panZ;
}

void TownSession::MapKeys(const Frame& frame)
{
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

void TownSession::ApplyMapOption(const Frame& frame, int option)
{
    switch (option)
    {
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
        // the window on the body (at zoom 1 the whole island is in it anyway)
        MapScene scene = MakeMapScene(frame);
        scene.zoom = 1.0f;
        const MapFrame whole = ComputeMapFrame(m_gpu.device->Width(), m_gpu.device->Height(), scene);
        const Vec3 at = frame.walking ? m_player.Feet() : m_camera.Position();
        m_mapPanX = at.x - (whole.wx0 + 0.5f * whole.extent);
        m_mapPanZ = at.z - (whole.wz1 - 0.5f * whole.Down());
        if (m_mapZoom <= 1.0f)
        {
            m_mapZoom = 2.0f;
        }
        break;
    }
    case kOptMarker:
        m_markerType = (m_markerType + 1) % town::MapMarkers::kMarkerTypes;
        DL_LOG_INFO("Map", "marker shape %d of %d", m_markerType + 1, town::MapMarkers::kMarkerTypes);
        break;
    default:
        break;
    }
}

void TownSession::OpenBook(bool map)
{
    m_sound.Play("page_turn");
    if (map)
    {
        m_book.OpenAt(pages::Page::Map, m_scene.Progress());
    }
    else
    {
        m_book.Open(m_scene.Progress());
    }
    m_mapOpened = m_mapOpened || map;
    m_mapZoom = 1.0f; // the whole town
    m_mapPanX = 0.0f;
    m_mapPanZ = 0.0f;
    m_mapHeld = false;
    m_wasCaptured = m_window.MouseCaptured();
    m_window.SetMouseCaptured(false); // the pointer is free: it picks and marks
    m_window.SetCaptureAllowed(false);
    m_window.SetEscapeQuits(false);
    m_window.ConsumeMapClick(); // a click from before the book was open
    DL_LOG_INFO("Book", "opened at %s", pages::TabWord(m_book.Pages().Current().page));
}

void TownSession::CopyNames()
{
    m_wordsLeft = 0.0f; // the list says it, in place of the board's own line
    OpenBook(false);
    NoteAim(); // the names are what she is about now
    m_book.OpenAt(pages::Page::List, m_scene.Progress());
    m_offerBookLeft = kBookOfferSeconds;
    m_openingDue = m_story && OpeningDue();
    m_churchDue = false; // she has found it
    std::erase_if(m_due, [](const Due& d) { return d.scene != nullptr && d.scene->name == "first_return"; });
}

void TownSession::CloseBook()
{
    m_sound.Play("page_turn");
    m_book.Close();
    m_window.SetCaptureAllowed(true);
    m_window.SetEscapeQuits(!m_menus);
    if (m_wasCaptured)
    {
        m_window.SetMouseCaptured(true);
    }
}

MapScene TownSession::MakeMapScene(const Frame& frame) const
{
    MapScene scene;
    const notepage::Box& page = m_book.Place().content; // the whole paper of the map page
    scene.page = {page.x, page.y, page.w, page.h};
    scene.town = &m_town;
    scene.markers = &m_markers;
    scene.zoom = m_mapZoom;
    scene.panX = m_mapPanX;
    scene.panZ = m_mapPanZ;
    scene.markerType = m_markerType;
    for (const photo::Spot& spot : m_scene.Spots().All())
    {
        if (spot.placed && m_scene.Progress().Entered(spot.id))
        {
            scene.spots.push_back({spot.stand.x, spot.stand.z, pages::HourWord(spot.id)});
        }
    }
    for (const mapnames::Name& name : m_mapNames)
    {
        const auto at = std::find_if(m_town.places.begin(), m_town.places.end(), [&name](const town::Place& p) { return p.name == name.place; });
        if (at != m_town.places.end())
        {
            scene.names.push_back({at->at.x, at->at.z, name.shown});
        }
        else if (const beats::Place* end = m_endPlaces.FindPlace(name.place); end != nullptr)
        {
            scene.names.push_back({end->at.x, end->at.z, name.shown});
        }
    }
    for (const town::Place& place : m_town.places)
    {
        if (m_book.Help().circle && place.name == m_book.Help().place)
        {
            scene.circle = true;
            scene.circleX = place.at.x;
            scene.circleZ = place.at.z;
        }
    }
    scene.player = frame.walking ? m_player.Feet() : m_camera.Position();
    scene.yaw = m_camera.Yaw();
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
    if (!pad::Named() && m_window.CursorClient(cx, cy) && paper.ToWorld(static_cast<float>(cx), static_cast<float>(cy), wx, wz))
    {
        x = wx; // where the pointer is on the paper (else where the body is)
        z = wz;
    }
    const float grab = paper.valid ? kMarkerGrab / paper.Scale() : 3.0f;
    const bool placed = m_markers.ToggleMarker({x, z, m_markerType}, grab);
    DL_LOG_INFO("Map", "marker %s (shape %d) at %.0f %.0f (%d of %d)", placed ? "placed" : "taken away",
                m_markerType + 1, static_cast<double>(x), static_cast<double>(z), m_markers.MarkerCount(),
                town::MapMarkers::kMaxMarkers);
}

} // namespace dl
