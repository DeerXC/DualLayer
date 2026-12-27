// TownSessionSight.cpp - TownSession: Sora's sight in the running town (docs/DESIGN.md 3.15). scene/Sight.h decides how far
// the photos fade and where Nagi stops; here it is told where the two are, and the stop, the line and the photo are shown.
#include "app/TownSession.h"

#include "core/Log.h"

#include <algorithm>
#include <cmath>
#include <string_view>

namespace dl
{

bool TownSession::SoraNear() const
{
    return sight::Meets(m_sora.There(), m_scene.Moment(), m_sora.Feet().y, m_player.Feet().y);
}

void TownSession::KeepFromSora(const Vec3& before)
{
    if (m_watch.HoldsBack(SoraNear(), m_sora.Feet(), before, m_player.SolidFeet(), m_sightSettings))
    {
        // no step nearer. Back to where the frame began, which was free: a point pushed out to the circle may be inside a wall
        if (m_player.Grounded())
        {
            m_player.Carry(before); // still on the ground: held in the air for a second she would be taken for wedged (scene/WayBack.h)
        }
        else
        {
            m_player.Place({before.x, before.y + m_player.GetSettings().eyeHeight, before.z});
        }
    }
}

void TownSession::LookOfSora(float dt)
{
    if (m_soraIn != m_scene.Through())
    {
        m_soraIn = m_scene.Through();
        m_sora.Start(m_soraWays.Find(m_soraIn));
        m_watch.NewVisit();
    }
    m_sora.Update(dt, m_player.Feet());
    const Vec3 facing{std::sin(m_sora.Yaw()), 0.0f, std::cos(m_sora.Yaw())};
    const sight::Seen seen = sight::Look(m_sora.Feet(), facing, m_player.Feet(), m_sightSettings);
    if (m_watch.Update(SoraNear(), seen, m_sightSettings, dt))
    {
        DL_LOG_INFO("Stage", "Nagi stops before Sora, %.1f m from her", static_cast<double>(seen.distance));
    }
    if (m_soraWord == SoraWord::Open && SoraNear() && seen.distance < m_sightSettings.distance && !sight::FinaleOpen(m_scene.Progress()))
    {
        m_soraWord = SoraWord::Due;
    }
    m_leadLeft = m_wordsLeft > 0.0f ? m_leadLeft : std::max(0.0f, m_leadLeft - dt); // her words wait while something is read
    constexpr float kRecallRise = 0.35f; // UNITS: seconds the photo she thinks of takes to come up or to go
    const bool said = m_beat.Line() != nullptr || m_leadLeft > 0.0f;
    const bool up = said && !m_recalled.empty() && m_scene.Camera().Reach() <= 0.0f; // at her eye the photo lies on the view itself
    m_recallUp = std::clamp(m_recallUp + (up ? dt : -dt) / kRecallRise, 0.0f, 1.0f);
    if (!said && m_recallUp <= 0.0f)
    {
        m_recalled.clear();
    }
}

void TownSession::DrawSight()
{
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    for (const pages::AlbumPhoto& photo : m_recallUp > 0.0f ? m_book.Photos(m_scene.Progress()) : std::vector<pages::AlbumPhoto>())
    {
        if (photo.id == m_recalled)
        {
            photofan::DrawRecalled(*m_hud, photo, m_recallUp, width, height);
        }
    }
    if (m_watch.Fade() > 0.01f)
    {
        for (const pages::AlbumPhoto& photo : m_book.Photos(m_scene.Progress()))
        {
            if (photo.id == m_scene.Through())
            {
                photofan::DrawFading(*m_hud, photo, m_watch.Fade(), width, height);
            }
        }
    }
    if (m_watch.LineLeft() > 0.0f)
    {
        const std::string_view said = m_scene.Progress().Knows(where::kPlace) ? sight::kDoorEntry : sight::kStopEntry;
        for (const talk::Entry& entry : m_talks.Entries())
        {
            if (entry.id == said && !entry.lines.empty())
            {
                const talk::Line& line = entry.lines.front();
                DrawLine(line.speaker, line.face, line.text, std::min(1.0f, 4.0f * m_watch.LineLeft()));
            }
        }
    }
    else if (m_leadLeft > 0.0f && m_beat.Line() == nullptr && !m_talk.Running() && !m_book.IsOpen() && m_wordsLeft <= 0.0f)
    {
        DrawLine("nagi", talk::Face::Neutral, m_leadLine, std::min(1.0f, 4.0f * m_leadLeft));
    }
}

} // namespace dl
