// TownSessionEnding.cpp - TownSession (app/TownSession.h), the finale at the studio's door and the ending (docs/DESIGN.md 5.2,
// 5.4, 5.5). The steps are the rows `finale` and `ending` of data/beats.tsv, their places, shots and people the rows of
// data/ending.tsv (scene/BeatPlaces.h); here is what each step does to the town.
// Way in:  E at the studio's door in the evening, once the three threads are done (scene/Sight.h FinaleOpen).
// Kept:    the flag `sora` is set as the ending begins and the game is saved there: from then on the save goes on
//          with the ending, from its beginning.
// The last photo is the picture on the screen as the shutter is pressed: written beside the save, then shown as a card whose
// picture comes up from the bare paper. WHY a file: the overlay draws a picture by its path already, and the player keeps it.
#include "app/TownSession.h"

#include "core/Log.h"
#include "render/Image.h"
#include "render/PhotoFan.h"
#include "render/Subtitle.h"
#include "render/ViewfinderPass.h"
#include "scene/TownEffects.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kWhiteEach = 0.45f;   // UNITS: seconds between two photos that turn white
constexpr float kWhiteSeconds = 1.6f; // UNITS: seconds one of them takes
constexpr float kDevelop = 5.0f;      // UNITS: seconds the last photo takes to come up. TUNE: 4 .. 8
constexpr float kPageUp = 1.4f;       // UNITS: seconds the page of the list takes to come up under it. WHY so slow: its last line, Sora, fades as it passes
constexpr float kLayDown = 1.2f;      // ... and the photo to lie down on it
constexpr Vec3 kLampAt{-4.0f, 59.45f, 14.0f}; // UNITS: metres: the lamp of the lighthouse (tools/map/island/spec.py LIGHT)

/// The light of the lens: a band between each two ribs of the drawn one (art/), which is dark and has the shape of a barrel.
struct Band
{
    float height; // UNITS: metres: its middle
    float across; // UNITS: metres
    float glow;
};
constexpr Band kLensBands[] = {{58.76f, 1.05f, 0.6f}, {59.03f, 1.16f, 0.6f}, {59.27f, 1.24f, 1.0f}, {59.50f, 1.24f, 1.0f},
                               {59.77f, 1.24f, 1.0f}, {60.04f, 1.17f, 0.6f}, {60.30f, 1.05f, 0.6f}};

} // namespace

bool TownSession::AtStudio() const
{
    if (!m_story || !m_ending.empty() || m_beat.Playing() || m_talk.Running() || m_scene.Moment() != day::Moment::Evening ||
        m_gpu.models.Switching() || m_scene.Progress().Has("sora") || !sight::FinaleOpen(m_scene.Progress()))
    {
        return false;
    }
    std::vector<std::string> places;
    m_endPlaces.AddPlacesAt(m_player.Feet(), places);
    return std::find(places.begin(), places.end(), "studio_door") != places.end();
}

void TownSession::StartEnding(const char* sequence)
{
    const beats::Sequence* s = m_beats.Find(sequence);
    if (s == nullptr)
    {
        DL_LOG_ERROR("Stage", "data/beats.tsv has no %s", sequence);
        return;
    }
    m_ending = sequence;
    m_boxShut = true; // no photo is entered any more
    m_beat.Start(*s);
    DL_LOG_INFO("Stage", "the %s begins", sequence);
}

bool TownSession::DoEnding(const beats::Step& step)
{
    if (step.act == beats::Act::Shot)
    {
        const beats::Shot* shot = m_endPlaces.FindShot(step.arg);
        if (shot != nullptr)
        {
            m_shot.Start(LookAt(shot->eye, shot->at), shot->in, shot->hold, shot->out);
        }
        return shot != nullptr;
    }
    if (step.act != beats::Act::Props)
    {
        return false;
    }
    const std::size_t equals = step.arg.find('=');
    const std::string thing = step.arg.substr(0, equals);
    const std::string state = step.arg.substr(equals + 1);
    if (thing == "nagi")
    {
        const beats::Standing* at = m_endPlaces.FindStand(state);
        if (at != nullptr)
        {
            PutBody({at->feet, at->yaw, at->pitch});
            m_shot.HandBack(); // the view is with her again; a step after this one may frame it
        }
        return at != nullptr;
    }
    if (thing == "people")
    {
        m_endPeople = state;
        return true;
    }
    if (thing == "scenery")
    {
        scene::Scenery to;
        m_gpu.models.SetLightsOut(state == "calm" ? 1.0f : 0.0f); // the island is dark: the sea glows wider (render/IslandLights.h)
        return scene::SceneryByName(state, to) && m_gpu.models.GoTo(to, 0.0f);
    }
    if (thing == "photos")
    {
        m_whiteFor = state == "white" ? 0.0f : -1.0f; // the row of the tin box turns white, or is off the picture again
        return true;
    }
    if (step.arg == "studio=open")
    {
        // WHY in both sequences: a finished save goes on with the ending, and the doors of the town are not in the save
        return m_things.Set("studio door", true, m_moments);
    }
    if (step.arg == "lighthouse=lit")
    {
        m_lampLit = true;
        return true;
    }
    if (step.arg == "finder=up")
    {
        m_lastFinder = true;
        return true;
    }
    if (step.arg == "last_photo=developing")
    {
        m_lastFinder = false;
        m_takeLast = true;
        return true;
    }
    if (step.arg == "last_photo=page")
    {
        m_book.TakeOutList(m_scene.Progress());
        m_sound.Play("page_turn");
        m_laidFor = 0.0f;
        return true;
    }
    if (step.arg == "scene=ending")
    {
        m_scene.Progress().Set("sora");
        if (!m_scene.Leave()) // the evening is over: the storm is worked out, as a return does
        {
            DL_LOG_ERROR("Stage", "the save could not be written before the ending");
        }
        StartEnding("ending");
        return true;
    }
    if (step.arg == "scene=title")
    {
        m_next = GameStart::Title;
        return true;
    }
    return false;
}

void TownSession::UpdateEnding(float dt)
{
    m_whiteFor = m_whiteFor < 0.0f ? m_whiteFor : m_whiteFor + dt;
    m_developed = m_lastPhoto.empty() ? 0.0f : m_developed + dt;
    m_laidFor = m_laidFor < 0.0f ? m_laidFor : m_laidFor + dt;
}

void TownSession::TakeLastPhoto()
{
    if (!m_takeLast)
    {
        return;
    }
    m_takeLast = false;
    Image screen;
    std::string error;
    if (!m_gpu.device->ReadBackBuffer(screen) || screen.Empty())
    {
        DL_LOG_ERROR("Stage", "the last photo: the back buffer could not be read");
        return;
    }
    Image square; // what the finder framed
    const float side = kFinderShare * static_cast<float>(screen.height);
    square.width = square.height = std::min(screen.width, static_cast<std::uint32_t>(side));
    const std::size_t left = (screen.width - square.width) / 2;
    const std::size_t top = (screen.height - square.height) / 2;
    for (std::size_t y = 0; y < square.height; ++y)
    {
        const auto row = screen.rgba.begin() + static_cast<std::ptrdiff_t>(((top + y) * screen.width + left) * 4);
        square.rgba.insert(square.rgba.end(), row, row + static_cast<std::ptrdiff_t>(square.width) * 4);
    }
    const std::string path = (m_settingsFile.empty() ? std::filesystem::path("logs") : m_settingsFile.parent_path()).string() + "/last_photo.png";
    if (!WriteImage(path.c_str(), square, error))
    {
        DL_LOG_ERROR("Stage", "the last photo was not written: %s", error.c_str());
        return;
    }
    m_lastPhoto = path;
    DL_LOG_INFO("Stage", "the last photo is in %s", path.c_str());
}

PointLight TownSession::LighthouseLamp() const
{
    PointLight lamp;
    lamp.pos[0] = kLampAt.x;
    lamp.pos[1] = kLampAt.y;
    lamp.pos[2] = kLampAt.z;
    lamp.range = 9.0f; // TUNE: the room and the gallery
    lamp.color[0] = 6.0f;
    lamp.color[1] = 4.6f;
    lamp.color[2] = 2.8f;
    return lamp;
}

bool TownSession::EndingFacing(Vec3& at) const
{
    for (const beats::Figure& f : m_endPlaces.Figures())
    {
        const float x = f.feet.x - m_player.Feet().x;
        const float z = f.feet.z - m_player.Feet().z;
        const float away = std::sqrt(x * x + z * z);
        // WHY the angle: on the gallery Sora stands at her side, and both look into the lens
        if (!m_ending.empty() && f.with == m_endPeople && away > 0.0f && away < 2.5f &&
            x * std::sin(m_avatarYaw) + z * std::cos(m_avatarYaw) > 0.5f * away)
        {
            at = {f.feet.x, f.feet.y + (f.name == "sora" ? 1.3f : 1.5f), f.feet.z};
            return true;
        }
    }
    return false;
}

int TownSession::AddEnding(scene::SceneObject* table, int count) const
{
    for (const beats::Figure& f : m_endPlaces.Figures())
    {
        if (!m_ending.empty() && f.with == m_endPeople)
        {
            const OverlayColor c = subtitle::PlaceholderColour(f.name, talk::Face::Neutral);
            count = town::AddPerson(f.feet, f.yaw, f.name == "sora" ? 1.25f : 1.65f, {c.r, c.g, c.b}, ~0u, table, count, kDrawCapacity);
        }
    }
    for (const Band& band : kLensBands)
    {
        if (!m_lampLit || count >= kDrawCapacity)
        {
            break;
        }
        scene::SceneObject light{};
        light.shape = scene::ShapeKind::Cylinder;
        light.position[0] = kLampAt.x;
        light.position[1] = band.height;
        light.position[2] = kLampAt.z;
        light.scale[0] = light.scale[2] = band.across;
        light.scale[1] = 0.20f;
        light.colorSrgb[0] = 1.0f;
        light.colorSrgb[1] = 0.86f;
        light.colorSrgb[2] = 0.60f;
        light.states = scene::kAllStates;
        light.glow = band.glow;
        table[count++] = light;
    }
    return count;
}

void TownSession::DrawEnding()
{
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    if (m_whiteFor >= 0.0f)
    {
        const std::vector<pages::AlbumPhoto> photos = m_book.Photos(m_scene.Progress());
        for (std::size_t i = 0; i < photos.size(); ++i)
        {
            const float white = (m_whiteFor - 0.8f - kWhiteEach * static_cast<float>(i)) / kWhiteSeconds;
            photofan::DrawInRow(*m_hud, photos[i], static_cast<int>(i), static_cast<int>(photos.size()), std::clamp(white, 0.0f, 1.0f), width, height);
        }
    }
    if (!m_lastPhoto.empty())
    {
        pages::AlbumPhoto last;
        last.picture = m_lastPhoto;
        subtitle::Box lines{};
        if (m_laidFor >= 0.0f)
        {
            lines = m_book.DrawList(*m_hud, photofan::Ease(m_laidFor / kPageUp), m_laidFor);
        }
        const float laid = std::clamp((m_laidFor - kPageUp) / kLayDown, 0.0f, 1.0f); // the page first, then the photo onto it
        photofan::DrawLast(*m_hud, last, photofan::Ease(m_developed / kDevelop), width, height, laid, lines);
    }
}

} // namespace dl
