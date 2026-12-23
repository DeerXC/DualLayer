// TownSessionTalk.cpp - TownSession: the people in the running town (docs/DESIGN.md 3.11). Who is there and what is said is decided
// by scene/Stands.h, Talk.h and TalkPlay.h, which know no window; here the key and the body are told to them, and they
// are drawn.
#include "app/TownSession.h"

#include "app/Input.h"
#include "core/Log.h"
#include "render/Subtitle.h"
#include "scene/TownEffects.h"

#include <cmath>

namespace dl
{

void TownSession::LoadTalks()
{
    std::string error;
    if (!m_talks.Load("data/people.tsv", "data/talk.tsv", error) || !m_portraits.Load("data/portraits.tsv", m_talks, error) ||
        !m_stands.Load("data/stands.tsv", m_talks, error) || !m_clues.Load("data/clues.tsv", error))
    {
        DL_LOG_ERROR("Main", "the talks are not read: %s", error.c_str());
    }
}

const stand::Stand* TownSession::PersonInReach(bool free) const
{
    if (!free || m_talk.Running() || m_shove.Holding() || !m_things.Held().empty() || m_scene.Ties().Held() != nullptr ||
        m_scene.Camera().Reach() > 0.0f || m_gpu.models.Switching())
    {
        return nullptr;
    }
    const day::Day& day = m_scene.Progress();
    return talk::TalkPlay::Offer(m_talks, m_stands.There(m_scene.Moment(), day), m_player.Feet(), day, m_scene.Moment());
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
    }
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
        if (frame.jumpPressed)
        {
            m_fan.TurnOver();
        }
    }
    m_window.SetEscapeQuits(!m_fan.Raised());
    if (m_fan.Raised() || m_fan.Showing())
    {
        frame.keys.moveForward = 0.0f;
        frame.keys.moveRight = 0.0f;
        frame.jumpPressed = false;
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

int TownSession::AddPeople(scene::SceneObject* table, int count) const
{
    if (m_fromEye)
    {
        return count; // the fixed pictures of the photos (tools/photos.py) show the place: a placeholder would stay in them
    }
    // all three moments, each for its own states: during a ripple two of them are on the screen
    for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
    {
        for (const stand::Stand* s : m_stands.There(moment, m_scene.Progress()))
        {
            const Vec3 body = stand::BodyOf(*s);
            const float head = s->yaw + stand::HeadTurn(body, s->yaw, m_player.Feet());
            const bool low = s->idle == stand::Idle::Sit || s->idle == stand::Idle::Crouch;
            const OverlayColor c = subtitle::PlaceholderColour(s->person, talk::Face::Neutral);
            count = town::AddPerson(body, head, low ? 1.15f : 1.65f, {c.r, c.g, c.b}, 1u << scene::SceneryOf(moment).state, table,
                                    count, kDrawCapacity);
        }
    }
    return count;
}

void TownSession::LearnClues()
{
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
    const talk::Person* speaker = m_talks.FindPerson(who);
    const subtitle::Layout layout = subtitle::Arrange(
        static_cast<float>(m_gpu.device->Width()), static_cast<float>(m_gpu.device->Height()),
        speaker != nullptr ? speaker->shown : std::string(), text, m_portraits.Find(who, face) != nullptr);
    subtitle::Draw(*m_hud, layout, who, face, alpha);
}

} // namespace dl
