// TownSessionSound.cpp - TownSession (app/TownSession.h), the sound of the running game (docs/DESIGN.md 10.8): the
// ambience follows the moment, the point sounds follow her distance to their things (data/sources.tsv), and what
// happens in the frame plays its sound once. A sound without a file is silent unless [sound] test_tones asks for its
// tone. A played run mixes at volume 0, so a check at night is not heard. Without a sound device the game goes on.
#include "app/TownSession.h"

#include "core/Log.h"

#include <cmath>

namespace dl
{

void TownSession::StartSound()
{
    std::string error;
    if (!m_sounds.Load("data/sounds.tsv", error) || !m_sources.Load("data/sources.tsv", m_sounds, error))
    {
        DL_LOG_ERROR("Sound", "the sounds are not read: %s", error.c_str());
        return;
    }
    const bool told = m_sound.NoDevice(); // a try after the first one that found no device: the log has it already
    if (!m_sound.Start(m_sounds, "data/sounds", error, m_config.GetBool("sound", "test_tones", false)))
    {
        if (!told || !m_sound.NoDevice())
        {
            DL_LOG_WARN("Sound", "the game is silent: %s", error.c_str());
        }
        return;
    }
    SetSoundVolumes();
    m_soundMoment = HeardMoment();
    m_sound.JumpToMoment(m_soundMoment);
}

day::Moment TownSession::HeardMoment() const
{
    return m_gpu.models.Target() == scene::kFestivalNight ? day::Moment::Evening : m_scene.Moment();
}

void TownSession::SetSoundVolumes()
{
    sound::Volumes volumes = m_menus ? m_menu.Volumes() : sound::ReadVolumes(m_config);
    if (!m_play.empty() || !m_shotPath.empty())
    {
        volumes.master = 0.0f;
    }
    m_sound.SetVolumes(volumes);
}

void TownSession::PlaySounds(float seconds)
{
    if (!m_sound.Running())
    {
        if (m_sound.RetryDue(seconds)) // a device can be plugged in while the game runs
        {
            StartSound();
        }
        return;
    }
    if (m_sound.Lost())
    {
        DL_LOG_WARN("Sound", "the sound device was lost: started again");
        StartSound();
        return;
    }
    const bool matched = m_scene.Camera().Matched();
    if (matched && !m_wasMatched)
    {
        m_sound.Play("viewfinder_match");
    }
    m_wasMatched = matched;
    if (HeardMoment() != m_soundMoment)
    {
        m_soundMoment = HeardMoment();
        m_sound.ShowMoment(m_soundMoment);
        if (m_opening || !m_ending.empty() || InMenu())
        {
            // the storm comes, or the title shows the festival: no photo is entered or left
        }
        else if (m_soundMoment == day::Moment::Night)
        {
            m_sound.Play("back_to_night");
        }
        else
        {
            m_sound.Play("shutter");
            m_sound.Play("enter_photo");
        }
    }
    const Vec3 ears = m_player.Eye();
    for (const sound::Source& s : m_sources.All())
    {
        Vec3 at;
        const bool heard = !m_opening && !InMenu() && s.Heard(m_scene.Progress()) && ThingAt(s.thing.c_str(), at);
        const float distance = heard ? std::sqrt((ears.x - at.x) * (ears.x - at.x) + (ears.y - at.y) * (ears.y - at.y) +
                                                 (ears.z - at.z) * (ears.z - at.z))
                                     : s.outer;
        m_sound.SetDistance(s.sound, distance, s.inner, s.outer);
    }
    m_sound.Update(seconds, sound::ReadCrossfadeSeconds(m_config));
    std::string heard; // the log tells which point sounds reach her, when that changes
    for (const sound::Source& s : m_sources.All())
    {
        heard += m_sound.Volume(s.sound) > 0.0f ? " " + s.sound : std::string();
    }
    if (heard != m_soundsHeard)
    {
        DL_LOG_INFO("Sound", "from the town:%s", heard.empty() ? " nothing" : heard.c_str());
        m_soundsHeard = heard;
    }
}

} // namespace dl
