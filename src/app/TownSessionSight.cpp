// TownSessionSight.cpp - TownSession: Sora's sight in the running town (docs/DESIGN.md 3.15). scene/Sight.h decides how far
// the photos fade and where Nagi stops; here it is told where the two are, and the stop, the line and the photo are shown.
#include "app/TownSession.h"

#include "core/Log.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kLevel = 2.5f;       // UNITS: metres: the street above or below Sora is out of her sight
constexpr float kFadeEase = 5.0f;    // UNITS: 1/s: how fast the photo follows the fade
constexpr float kLineSeconds = 3.0f; // UNITS: seconds the stop's line stays

} // namespace

bool TownSession::SoraNear() const
{
    return m_sora.There() && m_scene.Moment() == day::Moment::Noon && std::fabs(m_sora.Feet().y - m_player.Feet().y) < kLevel;
}

void TownSession::KeepFromSora(const Vec3& before)
{
    m_heldBack = false;
    if (!SoraNear() || sight::FinaleOpen(m_scene.Progress()))
    {
        return;
    }
    const Vec3 feet = m_player.SolidFeet();
    const Vec3& sora = m_sora.Feet();
    const float now = std::hypot(feet.x - sora.x, feet.z - sora.z);
    if (now < m_sightSettings.stopDistance && now < std::hypot(before.x - sora.x, before.z - sora.z))
    {
        // no step nearer. Back to where the frame began, which was free: a point pushed out to the circle may be inside a wall
        m_heldBack = true;
        m_player.Place({before.x, before.y + m_player.GetSettings().eyeHeight, before.z});
    }
}

void TownSession::LookOfSora(float dt)
{
    if (m_soraIn != m_scene.Through())
    {
        m_soraIn = m_scene.Through();
        m_sora.Start(m_soraWays.Find(m_soraIn));
        m_stopLine.Reset();
    }
    m_sora.Update(dt, m_player.Feet());
    sight::Seen seen;
    if (SoraNear())
    {
        seen = sight::Look(m_sora.Feet(), {std::sin(m_sora.Yaw()), 0.0f, std::cos(m_sora.Yaw())}, m_player.Feet(), m_scene.Progress(),
                           m_sightSettings);
        seen.stopped = seen.stopped || m_heldBack; // held a step outside the circle: she never comes onto it
        if (m_stopLine.Update(seen, m_sightSettings))
        {
            m_stopLeft = kLineSeconds;
            DL_LOG_INFO("Stage", "Nagi stops before Sora, %.1f m from her", static_cast<double>(seen.distance));
        }
    }
    m_stopLeft = std::max(0.0f, m_stopLeft - dt);
    m_leadLeft = std::max(0.0f, m_leadLeft - dt);
    m_sightFade += (seen.fade - m_sightFade) * (1.0f - std::exp(-kFadeEase * dt));
}

void TownSession::DrawSight()
{
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    if (m_sightFade > 0.01f)
    {
        for (const pages::AlbumPhoto& photo : m_book.Photos(m_scene.Progress()))
        {
            if (photo.id == m_scene.Through())
            {
                photofan::DrawFading(*m_hud, photo, m_sightFade, width, height);
            }
        }
    }
    if (m_stopLeft > 0.0f)
    {
        for (const talk::Entry& entry : m_talks.Entries())
        {
            if (entry.id == sight::kStopEntry && !entry.lines.empty())
            {
                const talk::Line& line = entry.lines.front();
                DrawLine(line.speaker, line.face, line.text, std::min(1.0f, 4.0f * m_stopLeft));
            }
        }
    }
    else if (m_leadLeft > 0.0f && m_beat.Line() == nullptr)
    {
        DrawLine("nagi", talk::Face::Neutral, m_book.Help().line, std::min(1.0f, 4.0f * m_leadLeft));
    }
}

} // namespace dl
