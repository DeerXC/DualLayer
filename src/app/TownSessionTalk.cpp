// TownSessionTalk.cpp - TownSession: the people in the running town (docs/DESIGN.md 3.11). Who is there and what is said is decided
// by scene/Stands.h, Talk.h and TalkPlay.h, which know no window; here the key and the body are told to them, and they
// are drawn.
#include "app/TownSession.h"

#include "core/Log.h"
#include "render/Subtitle.h"
#include "scene/TownEffects.h"

namespace dl
{

void TownSession::LoadTalks()
{
    std::string error;
    if (!m_talks.Load("data/people.tsv", "data/talk.tsv", error) || !m_portraits.Load("data/portraits.tsv", m_talks, error) ||
        !m_stands.Load("data/stands.tsv", m_talks, error))
    {
        DL_LOG_ERROR("Main", "the talks are not read: %s", error.c_str());
    }
}

const stand::Stand* TownSession::PersonInReach(bool free) const
{
    if (!free || m_talk.Running() || m_shove.Holding() || !m_things.Held().empty() || m_scene.Ties().Held() != nullptr ||
        m_scene.Camera().Raised() > 0.0f || m_gpu.models.Switching())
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
    }
    if (!frame.usePressed)
    {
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

int TownSession::AddPeople(scene::SceneObject* table, int count) const
{
    // all three moments, each for its own states: during a ripple two of them are on the screen
    for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
    {
        for (const stand::Stand* s : m_stands.There(moment, m_scene.Progress()))
        {
            const float head = s->yaw + stand::HeadTurn(s->feet, s->yaw, m_player.Feet());
            const bool low = s->idle == stand::Idle::Sit || s->idle == stand::Idle::Crouch;
            const OverlayColor c = subtitle::PlaceholderColour(s->person, talk::Face::Neutral);
            count = town::AddPerson(s->feet, head, low ? 1.15f : 1.65f, {c.r, c.g, c.b}, 1u << scene::SceneryOf(moment).state, table,
                                    count, kDrawCapacity);
        }
    }
    return count;
}

void TownSession::DrawTalk()
{
    const talk::Line* line = m_talk.Shown();
    const talk::Person* speaker = m_talks.FindPerson(line->speaker);
    const subtitle::Layout layout = subtitle::Arrange(
        static_cast<float>(m_gpu.device->Width()), static_cast<float>(m_gpu.device->Height()),
        speaker != nullptr ? speaker->shown : std::string(), line->text, m_portraits.Find(line->speaker, line->face) != nullptr);
    subtitle::Draw(*m_hud, layout, line->speaker, line->face, m_talk.Alpha());
}

} // namespace dl
