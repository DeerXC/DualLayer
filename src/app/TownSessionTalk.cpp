// TownSessionTalk.cpp - TownSession: the people in the running town (docs/DESIGN.md 3.11). Who is there and what is said is decided
// by scene/Stands.h, Talk.h and TalkPlay.h, which know no window; here the key and the body are told to them, and they
// are drawn.
#include "app/TownSession.h"

#include "app/Input.h"
#include "core/Log.h"
#include "render/Subtitle.h"
#include "scene/FollowCamera.h"
#include "scene/TownEffects.h"
#include "scene/TownPlayer.h"

#include <algorithm>
#include <cmath>
#include <utility>
#include <vector>

namespace dl
{

void TownSession::LoadTalks()
{
    std::string error;
    m_sora.Start(nullptr); // she holds a pointer into the ways, which are read again; LookOfSora starts her anew
    m_soraIn.clear();
    if (!m_talks.Load("data/people.tsv", "data/talk.tsv", error) || !m_portraits.Load("data/portraits.tsv", m_talks, error) ||
        !m_stands.Load("data/stands.tsv", m_talks, error) || !m_clues.Load("data/clues.tsv", error) ||
        !m_soraWays.Load("data/sora.tsv", error))
    {
        DL_LOG_ERROR("Main", "the talks are not read: %s", error.c_str());
    }
}

const stand::Stand* TownSession::PersonInReach(bool free) const
{
    if (!free || m_opening || (!m_ending.empty() && m_endPeople != kCalmPeople) || m_talk.Running() || m_shove.Holding() || !m_things.Held().empty() || m_scene.Ties().Held() != nullptr ||
        m_scene.Camera().Reach() > 0.0f || m_gpu.models.Switching())
    {
        return nullptr;
    }
    const day::Day& day = m_scene.Progress();
    const Vec3 feet = m_player.Feet();
    // who is out of the picture is not offered. One who stands behind her in it is: walked up to straight, everyone does,
    // and the view steps aside as the talk begins (StepAside)
    std::vector<const stand::Stand*> there = m_stands.There(m_scene.Moment(), day);
    std::erase_if(there, [this](const stand::Stand* s) { return !m_picture.Holds({s->feet.x, s->feet.y + 1.2f, s->feet.z}); });
    const stand::Stand* person = talk::TalkPlay::Offer(m_talks, there, feet, day, m_scene.Moment());
    // E is one key: of a person and a thing to push, both in reach, the one nearer to the middle of the picture has it (Gou
    // stands beside the block she pushes). WHY not the nearer one: a crate at her side took the key while she faced him
    const int thing = person != nullptr ? m_things.Reachable(feet, m_gpu.models.Target().state) : -1;
    if (thing >= 0 && m_things.IsPush(static_cast<std::size_t>(thing)))
    {
        if (m_picture.OffMiddle(m_things.HandleOf(static_cast<std::size_t>(thing))) < m_picture.OffMiddle(person->feet))
        {
            return nullptr;
        }
    }
    return person;
}

void TownSession::TalkToPeople(Frame& frame)
{
    if (m_talk.Update(frame.dt, m_player.Feet(), m_scene.Moment()))
    {
        DL_LOG_INFO("Stage", "walked off: the talk with %s is over", m_talk.With().c_str());
        m_fan.Drop();
    }
    if (const int photo = m_fan.Update(frame.dt); photo >= 0)
    {
        // the index is of the cards she holds: a photo without a picture is not among them, so the list of all ten would be off by one
        const std::string id = m_book.Photos(m_scene.Progress())[static_cast<std::size_t>(photo)].id;
        const bool said = m_talk.Show(m_talks, m_scene.Progress(), id);
        DL_LOG_INFO("Stage", "%s shown to %s%s", id.c_str(), m_talk.With().c_str(), said ? "" : ": nothing is said to it");
    }
    if (!frame.usePressed)
    {
        return;
    }
    if (m_fan.Raised() || m_fan.Showing())
    {
        if (m_fan.Raised())
        {
            ShowPhoto();
        }
        frame.usePressed = false;
        return;
    }
    if (m_talk.Running())
    {
        m_talk.Next(m_talks, m_scene.Progress());
        frame.usePressed = false;
        if (!m_talk.Running())
        {
            DL_LOG_INFO("Stage", "talked with %s to the end", m_talk.With().c_str());
        }
        return;
    }
    const stand::Stand* person = PersonInReach(frame.walking && !m_wayBack.Sinking() && !m_book.IsOpen());
    if (person != nullptr && m_talk.Start(m_talks, *person, m_scene.Progress(), m_scene.Moment()))
    {
        DL_LOG_INFO("Stage", "talks with %s", person->person.c_str());
        frame.usePressed = false;
        StepAside(frame);
    }
}

void TownSession::StepAside(const Frame& frame)
{
    constexpr float kBeside = 0.70f;    // UNITS: radians (40 degrees) off the line between the two. TUNE: under 0.45 she hides the other
    constexpr float kTurns[] = {0.0f, 0.30f, 0.60f, 0.87f}; // UNITS: radians past kBeside, to 90 degrees: the two from the side
    constexpr float kHeadHigh = 1.4f;   // UNITS: metres over the feet: what must be seen of each, sitting or standing
    constexpr float kRooms[] = {2.0f, 1.4f}; // UNITS: metres the camera needs behind the middle of the two; the second one, tight, before a back
    const Vec3 her = m_player.Feet();
    const Vec3 at = m_talk.At();
    const Vec3 middle{0.5f * (her.x + at.x), her.y + kHeadHigh, 0.5f * (her.z + at.z)};
    const float line = std::atan2(at.x - her.x, at.z - her.z);
    const auto sees = [&](float yaw, float least)
    {
        const Vec3 forward = follow::Forward(yaw, m_camera.Pitch());
        const float room = town::CameraClearDistance(m_moments, middle, forward, m_viewDistance, frame.solidState, frame.solidState);
        const Vec3 eye = town::Along(middle, forward, -room);
        bool open = room > least;
        for (const Vec3& feet : {her, at})
        {
            const Vec3 way{feet.x - eye.x, feet.y + kHeadHigh - eye.y, feet.z - eye.z};
            const float length = std::sqrt(way.x * way.x + way.y * way.y + way.z * way.z);
            for (float d = 0.2f; d < length - 0.4f && open; d += 0.15f)
            {
                Vec3 ball{eye.x + way.x * d / length, eye.y + way.y * d / length, eye.z + way.z * d / length};
                open = m_moments.PushOut(ball, 0.08f, frame.solidState) <= 0.0f;
            }
        }
        return open;
    };
    const float here = follow::BesideYaw(m_camera.Yaw(), line, kBeside);
    const int side = std::remainder(here - line, 6.2831853f) < 0.0f ? -1 : 1;
    // From the least turn to the greatest, on this side and on the other. Behind the other's back, who then speaks unseen, comes last.
    std::vector<std::pair<float, float>> views{{here, kRooms[0]}}; // the yaw and the room it needs; first the view as it is
    for (const float room : kRooms)
    {
        for (const float turn : kTurns)
        {
            views.push_back({line + side * (kBeside + turn), room});
            views.push_back({line - side * (kBeside + turn), room});
        }
    }
    const float behind = line + 3.1415927f;
    views.push_back({behind - side * kBeside, kRooms[0]});
    views.push_back({behind + side * kBeside, kRooms[0]});
    const auto found = std::find_if(views.begin(), views.end(), [&](const std::pair<float, float>& v) { return sees(v.first, v.second); });
    m_asideYaw = found != views.end() ? found->first : here;
    m_aside = true;
}

void TownSession::PhotoKeys(Frame& frame, bool q, int step)
{
    const bool escape = input::PressedOnce(VK_ESCAPE, m_escDown, frame.focused);
    m_window.ConsumeEscape(); // remembered while Esc does not quit: the key itself is read here, as the mouse is not free
    if (!m_fan.Raised())
    {
        if (q && m_talk.Running() && !m_fan.OnScreen())
        {
            m_sound.Play("photo_hand");
            m_fan.Raise(static_cast<int>(m_book.Photos(m_scene.Progress()).size()));
            m_photosRaised = true;
        }
    }
    else if (q || escape)
    {
        m_fan.PutAway();
    }
    else
    {
        const int by = step != 0 ? step : frame.notches;
        if (by != 0)
        {
            m_fan.Choose(by);
        }
        if (frame.turnOverPressed)
        {
            m_fan.TurnOver();
        }
    }
    m_window.SetEscapeQuits(!m_menus && !m_fan.Raised());
    if (m_fan.Raised() || m_fan.Showing())
    {
        frame.keys.moveForward = 0.0f;
        frame.keys.moveRight = 0.0f;
        frame.turnOverPressed = false;
    }
}

void TownSession::ShowPhoto()
{
    if (!m_fan.Show())
    {
        return;
    }
    m_sound.Play("photo_show");
    m_photoShown = true;
    const Vec3 her = m_player.Feet();
    const Vec3 at = m_talk.At();
    const float dx = at.x - her.x;
    const float dz = at.z - her.z;
    const float apart = std::hypot(dx, dz);
    if (apart < 0.1f)
    {
        return;
    }
    m_avatarYaw = std::atan2(dx, dz); // she faces the other one; the cut hides the turn on the spot
    // the two from beside them: the side of the view of now first, then the other, the first that sees both past the walls
    constexpr float kAway = 2.3f; // UNITS: metres
    const Vec3 middle{0.5f * (her.x + at.x), 0.5f * (her.y + at.y) + 1.25f, 0.5f * (her.z + at.z)};
    const float nx = -dz / apart;
    const float nz = dx / apart;
    const Vec3 eye = m_camera.Position();
    const float nearSide = (eye.x - middle.x) * nx + (eye.z - middle.z) * nz >= 0.0f ? 1.0f : -1.0f;
    for (const float side : {nearSide, -nearSide})
    {
        bool open = true;
        for (float d = 0.5f; d <= kAway && open; d += 0.2f)
        {
            Vec3 ball{middle.x + side * nx * d, middle.y + 0.1f * d, middle.z + side * nz * d};
            open = m_moments.PushOut(ball, 0.15f, m_gpu.models.Target().state) <= 0.0f;
        }
        if (open)
        {
            const Vec3 from{middle.x + side * nx * kAway, middle.y + 0.1f * kAway, middle.z + side * nz * kAway};
            m_shot.Start(LookAt(from, middle), 0.01f, photofan::kFlight + photofan::kHold + 1.8f, 0.5f);
            return;
        }
    }
}

void TownSession::LearnClues()
{
    if (m_opening || !m_ending.empty())
    {
        return; // the clues are of the night after
    }
    const Vec3 feet = m_player.Feet();
    const auto close = [&](const std::string& name)
    {
        for (std::size_t i = 0; i < m_town.things.size(); ++i)
        {
            if (m_town.things[i].name == name && !m_things.Open(i) && m_things.HasBoxIn(i, m_gpu.models.Target().state))
            {
                const Vec3 at = m_things.HandleOf(i);
                return std::hypot(feet.x - at.x, feet.z - at.z) < clue::kCloseMetres && std::fabs(feet.y + 1.0f - at.y) < 3.0f;
            }
        }
        return false;
    };
    for (const std::string& fact : m_clues.Learn(m_scene.Progress(), m_readNow, close))
    {
        DL_LOG_INFO("Stage", "a clue: %s", fact.c_str());
    }
    m_readNow.clear();
}

void TownSession::DrawTalk()
{
    const talk::Line* line = m_talk.Shown();
    DrawLine(line->speaker, line->face, line->text, m_talk.Alpha());
}

void TownSession::DrawLine(const std::string& who, talk::Face face, const std::string& text, float alpha)
{
    if (who == "nagi")
    {
        m_herFace = face;
    }
    m_gpu.cast.Say(who, face);
    const talk::Person* speaker = m_talks.FindPerson(who);
    const portraits::PortraitInfo* card = m_portraits.Find(who, face);
    const subtitle::Layout layout = subtitle::Arrange(
        static_cast<float>(m_gpu.device->Width()), static_cast<float>(m_gpu.device->Height()),
        speaker != nullptr ? speaker->shown : std::string(), text, card != nullptr);
    subtitle::Draw(*m_hud, layout, who, face, alpha, card != nullptr && !card->file.empty() ? "data/portraits/" + card->file : std::string());
}

} // namespace dl
