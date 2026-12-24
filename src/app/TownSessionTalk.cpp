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

#include <cmath>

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
    // E is one key: a thing to push that is nearer than the person has it (Gou stands beside the block she pushes)
    const int thing = person != nullptr ? m_things.Reachable(feet, m_gpu.models.Target().state) : -1;
    if (thing >= 0 && m_things.IsPush(static_cast<std::size_t>(thing)))
    {
        const Vec3 at = m_things.HandleOf(static_cast<std::size_t>(thing));
        if (std::hypot(at.x - feet.x, at.z - feet.z) < std::hypot(person->feet.x - feet.x, person->feet.z - feet.z))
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
        const std::string& id = day::Photos()[static_cast<std::size_t>(photo)];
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
    const stand::Stand* person = PersonInReach(frame.walking && m_sinking < 0.0f && !m_book.IsOpen());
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
    constexpr float kHeadHigh = 1.4f;   // UNITS: metres over the feet: what must be seen of each, sitting or standing
    constexpr float kLeastRoom = 2.0f;  // UNITS: metres the camera needs behind the middle of the two
    const Vec3 her = m_player.Feet();
    const Vec3 at = m_talk.At();
    const Vec3 middle{0.5f * (her.x + at.x), her.y + kHeadHigh, 0.5f * (her.z + at.z)};
    const float line = std::atan2(at.x - her.x, at.z - her.z);
    const auto sees = [&](float yaw)
    {
        const Vec3 forward = follow::Forward(yaw, m_camera.Pitch());
        const float room = town::CameraClearDistance(m_moments, middle, forward, m_viewDistance, frame.solidState, frame.solidState);
        const Vec3 eye = town::Along(middle, forward, -room);
        bool open = room > kLeastRoom;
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
    // from the least turn to the greatest: beside them on this side, on the other one, then the two behind the other's back
    const float here = follow::BesideYaw(m_camera.Yaw(), line, kBeside);
    const int side = std::remainder(here - line, 6.2831853f) < 0.0f ? -1 : 1;
    const float behind = line + 3.1415927f;
    m_asideYaw = here;
    for (const float yaw : {here, line + side * kBeside, line - side * kBeside, behind - side * kBeside, behind + side * kBeside})
    {
        if (sees(yaw))
        {
            m_asideYaw = yaw;
            break;
        }
    }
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
            m_fan.Raise(static_cast<int>(day::Photos().size()));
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

int TownSession::AddStanding(day::Moment moment, const Vec3& seenFrom, scene::SceneObject* table, int count) const
{
    for (const stand::Stand* s : m_stands.There(moment, m_scene.Progress()))
    {
        const Vec3 body = stand::BodyOf(*s);
        const bool low = s->idle == stand::Idle::Sit || s->idle == stand::Idle::Crouch;
        float yaw = s->yaw;
        if (!low && s->person == m_talk.With() && moment == m_scene.Moment())
        {
            const float toHer = std::atan2(seenFrom.x - body.x, seenFrom.z - body.z);
            yaw += m_between * std::remainder(toHer - yaw, 6.2831853f); // who stands turns to her while they talk
        }
        const float head = yaw + stand::HeadTurn(body, yaw, seenFrom);
        const OverlayColor c = subtitle::PlaceholderColour(s->person, talk::Face::Neutral);
        count = town::AddPerson(body, head, low ? 1.15f : 1.65f, {c.r, c.g, c.b}, 1u << scene::SceneryOf(moment).state, table, count,
                                kDrawCapacity);
    }
    return count;
}

int TownSession::AddPeople(scene::SceneObject* table, int count) const
{
    if (!m_ending.empty() && m_endPeople != kCalmPeople)
    {
        return count; // the scene has people of its own (AddEnding)
    }
    if (m_fromEye)
    {
        return count; // the picture shows the place
    }
    if (m_sora.There())
    {
        const OverlayColor c = subtitle::PlaceholderColour("sora", talk::Face::Neutral);
        count = town::AddPerson(m_sora.Feet(), m_sora.Yaw(), 1.25f, {c.r, c.g, c.b}, 1u << scene::SceneryOf(day::Moment::Noon).state,
                                table, count, kDrawCapacity);
    }
    // all three moments, each for its own states: during a ripple two of them are on the screen
    for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
    {
        count = AddStanding(moment, m_player.Feet(), table, count);
    }
    return count;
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
    m_herFace = who == "nagi" ? face : m_herFace;
    const talk::Person* speaker = m_talks.FindPerson(who);
    const subtitle::Layout layout = subtitle::Arrange(
        static_cast<float>(m_gpu.device->Width()), static_cast<float>(m_gpu.device->Height()),
        speaker != nullptr ? speaker->shown : std::string(), text, m_portraits.Find(who, face) != nullptr);
    subtitle::Draw(*m_hud, layout, who, face, alpha);
}

} // namespace dl
