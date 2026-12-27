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
#include <filesystem>

namespace dl
{

namespace
{

constexpr Vec3 kLampAt{-4.0f, 60.1f, 14.0f};  // UNITS: metres: the lens of the lighthouse (tools/map/island/spec.py LAMP)
constexpr float kDoorSeconds = 1.1f;          // UNITS: seconds the studio's door takes to open. TUNE: 0.8 .. 1.6

} // namespace

const char* TownSession::ShutBy() const
{
    const day::Day& day = m_scene.Progress();
    if (!sight::FinaleOpen(day))
    {
        return "studio_shut";
    }
    // the ending works the night out as a return does: a line in her hands, or tied to the aerial since, would undo the rescue of the boats
    if (m_scene.Ties().Held() != nullptr || tie::AerialBent(m_scene.Ties(), day, day::Moment::Night))
    {
        return "studio_line";
    }
    std::set<std::string> shown = m_nightFlags;
    return beats::NextSaved(m_beats, day.Flags(), shown) != nullptr ? "studio_faces" : nullptr;
}

bool TownSession::AtStudio() const
{
    if (!m_story || !m_ending.empty() || m_beat.Playing() || m_talk.Running() || m_scene.Moment() != day::Moment::Evening ||
        m_gpu.models.Switching() || m_scene.Progress().Has("sora"))
    {
        return false;
    }
    if (ShutBy() != nullptr)
    {
        return false;
    }
    std::vector<std::string> places;
    m_endPlaces.AddPlacesAt(m_player.Feet(), places);
    return std::find(places.begin(), places.end(), "studio_door") != places.end();
}

void TownSession::SayNotYet()
{
    const day::Moment moment = m_scene.Moment();
    if (!m_story || m_opening || !m_ending.empty() || moment == day::Moment::Night)
    {
        m_studioTold.clear();
        return;
    }
    if ( m_beat.Playing() || m_talk.Running() || m_shot.Active() || m_gpu.models.Switching() || AtStudio())
    {
        return;
    }
    std::vector<std::string> places;
    m_endPlaces.AddPlacesAt(m_player.Feet(), places);
    // at noon only once it is time: before, the door is one of many
    const char* why = moment == day::Moment::Evening ? ShutBy() : sight::FinaleOpen(m_scene.Progress()) ? "studio_noon" : nullptr;
    const beats::Sequence* line = why != nullptr && m_studioTold != why ? m_beats.Find(why) : nullptr;
    if (line != nullptr && std::find(places.begin(), places.end(), "studio_door") != places.end())
    {
        m_studioTold = why;
        m_beat.Start(*line);
    }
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
    m_clock = town::Clockwork{};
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
            // the scenes cut from picture to picture; the one after which she walks gives the view back as in play
            const CameraPose pose = LookAt(shot->eye, shot->at);
            if (step.arg == "square_calm")
            {
                LookTo(pose, shot->in, shot->hold, shot->out);
            }
            else
            {
                m_shot.Start(pose, shot->in, shot->hold, shot->out);
                m_shot.KeepHer();
            }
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
        m_endPhotos.ShowRow(state == "white"); // the row of the tin box turns white, or is off the picture again
        return true;
    }
    if (step.arg == "studio=open")
    {
        // WHY in both sequences: a finished save goes on with the ending, and the doors of the town are not in the save
        return m_ending == "finale" ? m_things.Swing("studio door", kDoorSeconds, m_moments) : m_things.Set("studio door", true, m_moments);
    }
    if (thing == "face")
    {
        return talk::ParseFace(state, m_endFace);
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
        m_endPhotos.LayOnPage();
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
    m_endPhotos.Update(dt);
    m_things.Update(dt);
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
    const std::filesystem::path file = (m_settingsFile.empty() ? std::filesystem::path("logs") : m_settingsFile.parent_path()) / "last_photo.png";
    const std::u8string name = file.generic_u8string(); // WHY not string(): it converts to the system code page, and the user's name is part of the path
    const std::string path(name.begin(), name.end());
    if (!WriteImage(path.c_str(), square, error))
    {
        DL_LOG_ERROR("Stage", "the last photo was not written: %s", error.c_str());
        return;
    }
    m_gpu.overlay.ForgetPicture(path); // the ending may be seen twice in one run
    m_endPhotos.Take(path);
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
        if (FaceToFace(f))
        {
            at = {f.feet.x, f.feet.y + (f.name == "sora" ? 1.25f : 1.5f), f.feet.z};
            return true;
        }
    }
    return false;
}

void TownSession::DrawEnding()
{
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    if (m_endPhotos.RowShown())
    {
        const std::vector<pages::AlbumPhoto> photos = m_book.Photos(m_scene.Progress());
        for (std::size_t i = 0; i < photos.size(); ++i)
        {
            const int which = static_cast<int>(i);
            photofan::DrawInRow(*m_hud, photos[i], which, static_cast<int>(photos.size()), m_endPhotos.White(which), width, height, m_endPhotos.In(which));
        }
    }
    if (!m_endPhotos.Picture().empty())
    {
        pages::AlbumPhoto last;
        last.picture = m_endPhotos.Picture();
        const subtitle::Box place = m_endPhotos.PageShown()
                                        ? m_book.DrawList(*m_hud, photofan::Ease(m_endPhotos.PageUp()), m_endPhotos.PageSeconds())
                                        : subtitle::Box{};
        photofan::DrawLast(*m_hud, last, photofan::Ease(m_endPhotos.Developed()), width, height, m_endPhotos.PageUp(), m_endPhotos.Laid(), place);
    }
}

} // namespace dl
