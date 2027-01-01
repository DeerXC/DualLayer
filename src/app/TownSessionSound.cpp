// TownSessionSound.cpp - TownSession (app/TownSession.h), the sound of the running game (docs/DESIGN.md 10.8): the
// ambience follows the moment and is duller under a roof, the point sounds follow her distance to their things
// (data/sources.tsv), the sea her distance to the coast, the footsteps her feet and the ground, and what happens in the
// frame plays its sound once. A sound without a file is silent unless [sound] test_tones asks for its tone. A run with a
// hidden window (a shot, a measure, a played run) mixes at volume 0, so a check is not heard. Without a sound device the game goes on.
#include "app/TownSession.h"

#include "core/Log.h"

#include <cmath>

namespace dl
{
namespace
{

constexpr float kRoofFrom = 1.9f; ///< UNITS: metres over the feet: higher than her head
constexpr float kRoofTo = 14.0f;  ///< the church's vault
constexpr float kDrumsOut = 0.33f; ///< the festival's sounds have sunk when this share of the island's lights is out: 2 s. TUNE

} // namespace

void TownSession::StartSound()
{
    std::string error;
    if (!m_sounds.Load("data/sounds.tsv", error) || !m_sources.Load("data/sources.tsv", m_sounds, error))
    {
        DL_LOG_ERROR("Sound", "the sounds are not read: %s", error.c_str());
        return;
    }
    SetSoundVolumes(); // before the start: a hidden run is silent from its first block
    const bool told = m_sound.NoDevice(); // a try after the first one that found no device: the log has it already
    if (!m_sound.Start(m_sounds, "data", error, m_config.GetBool("sound", "test_tones", false)))
    {
        if (!told || !m_sound.NoDevice())
        {
            DL_LOG_WARN("Sound", "the game is silent: %s", error.c_str());
        }
        return;
    }
    m_sound.Coast().Build(m_town.shore, m_town.ground, m_town.sea);
    sound::Soles soles;
    if (!soles.Load("data/soles.tsv", error))
    {
        DL_LOG_ERROR("Sound", "every footstep is on stone: %s", error.c_str());
    }
    m_sound.Ground().Build(m_town, soles);
    m_soundMoment = HeardMoment();
    m_sound.JumpToMoment(m_soundMoment);
}

bool TownSession::RoofOver(const Vec3& feet) const
{
    float roof = 0.0f;
    return m_moments.FloorAt(feet.x, feet.z, feet.y + kRoofTo, feet.y + kRoofFrom, m_gpu.models.Target().state, roof);
}

/// By the light and not by the props: the storm of the opening comes over the festival's props, before the stair falls.
bool TownSession::StormHeard() const
{
    return m_gpu.models.Target().light == kLightNight || m_stormNear > 0.5f; // or the opening's, which comes up over the festival's light
}

/// The festival night and the calm of the ending are no moments of the day: both sound as the evening, whose sea,
/// crickets and bunting belong to them, and not as the storm.
day::Moment TownSession::HeardMoment() const
{
    if (StormHeard())
    {
        return day::Moment::Night;
    }
    const scene::Scenery shown = m_gpu.models.Target();
    return shown == scene::kFestivalNight || shown == scene::kCalm ? day::Moment::Evening : m_scene.Moment();
}

void TownSession::SetSoundVolumes()
{
    sound::Volumes volumes = m_menus ? m_menu.Volumes() : sound::ReadVolumes(m_config);
    if (IsWindowVisible(m_window.Handle()) == FALSE) // known before the first sound: told later, each view of a list was heard for a moment
    {
        volumes.master = 0.0f;
    }
    m_sound.SetVolumes(volumes);
}

void TownSession::HearPhoto(float seconds)
{
    const photo::Viewfinder& finder = m_scene.Camera();
    const bool matched = finder.Matched();
    const bool noon = finder.Shown() != nullptr && finder.Shown()->moment == day::Moment::Noon;
    if (matched && !m_wasMatched)
    {
        m_sound.Play("viewfinder_match");
        if (noon && !m_photoBell) // once: the match comes and goes while the hand is not still
        {
            m_sound.Play("photo_bell");
        }
        m_photoBell = m_photoBell || noon;
    }
    m_wasMatched = matched;
    m_photoBell = m_photoBell && finder.Reach() > 0.0f;
    m_noonHeard.Follow(noon ? finder.Clear() : 0.0f, noon && matched, seconds);
    m_eveningHeard.Follow(noon ? 0.0f : finder.Clear(), !noon && matched, seconds);
    struct Part
    {
        const char* name;
        const sound::PhotoHeard& heard;
        float gain; // of the file, at the match
    };
    const Part parts[] = {{"photo_noon", m_noonHeard, 0.94f}, {"photo_drums", m_noonHeard, 0.44f}, {"photo_gulls", m_noonHeard, 0.9f}, {"photo_evening", m_eveningHeard, 0.94f}};
    for (const Part& p : parts)
    {
        m_sound.SetHeard(p.name, p.gain * p.heard.Gain(), p.heard.Cutoff());
    }
    const bool told = m_noonHeard.Gain() + m_eveningHeard.Gain() > 0.0f;
    if (told && !m_photoTold)
    {
        DL_LOG_INFO("Sound", "from the photo: %s", noon ? "noon" : "evening");
    }
    m_photoTold = told;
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
    HearPhoto(seconds);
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
            m_sound.Play("shutter"); // and nothing else, while the night stands still; the step is heard as it is made
        }
    }
    m_sound.SetOpen(m_gpu.models.Heard());
    if (const bool steps = m_gpu.models.StepsThrough(); steps != m_stepHeard)
    {
        m_stepHeard = steps;
        if (steps)
        {
            m_sound.Play("enter_photo");
        }
    }
    const Vec3 ears = m_player.Eye();
    const Vec3 feet = m_player.Feet();
    const scene::Scenery shown = m_gpu.models.Target();
    const sound::SeaReach sea = sound::ReadSeaReach(m_config);
    m_sound.SetRoofed(!InMenu() && RoofOver(feet));
    const Vec3 viewRight = m_camera.Right();
    const sound::Shore::Heard quay = m_sound.Coast().Quay(ears);
    const sound::Shore::Heard rock = m_sound.Coast().Rock(ears);
    m_sound.SetDistance("quay_sea", InMenu() ? sea.outer : quay.distance, sea.inner, sea.outer, sound::BearingOf(quay.toward, viewRight));
    m_sound.SetDistance("rock_sea", InMenu() ? sea.outer : rock.distance, sea.inner, sea.outer, sound::BearingOf(rock.toward, viewRight));
    const bool left = m_gpu.playerSteps.Fell(0); // of the frame before: this one's pose is not made yet
    const bool right = m_gpu.playerSteps.Fell(1);
    if (!InMenu() && !m_book.IsOpen() && m_sound.Feet().Take(left, right))
    {
        const float speed = left && right ? sound::kRunFrom : m_player.WalkSpeedNow(); // a landing is one blow, as a run's step
        const sound::Sole sole = m_sound.Ground().Under(feet, shown.state, m_sound.Roofed());
        m_sound.Step(sound::StepName(sole, StormHeard() && !m_sound.Roofed()), m_sound.Feet().Slot(speed),
                     sound::StepGain(m_player.WalkSpeedNow(), left && right), m_sound.Feet().Pitch());
    }
    int open = 0; // the doors and gates that stand open: one more is heard, whatever opened it
    for (const town::ThingDef& thing : m_town.things)
    {
        const bool door = thing.name.ends_with("door") || thing.name.ends_with("gate"); // and no "door candles"
        open += door && m_things.IsOpen(thing.name) ? 1 : 0;
    }
    m_sound.PlayWhenMore("door", open);
    const bool festival = shown == scene::kFestivalNight && !StormHeard();
    const float sunk = std::fmin(m_lightsOut / kDrumsOut, 1.0f);
    for (const sound::Source& s : m_sources.All())
    {
        const town::Place* place = m_town.PlaceOf(s.thing);
        const beats::Figure* person = m_places.OneOf(s.thing);
        const Vec3* lies = place != nullptr ? &place->at : person != nullptr ? &person->feet : m_gpu.left.At(s.thing, shown.state);
        Vec3 at = lies != nullptr ? *lies : Vec3{};
        const bool heard = !InMenu() && shown != scene::kCalm && s.Heard(m_scene.Progress(), m_opening, festival, m_sound.Playing(s.sound)) &&
                           (lies != nullptr || ThingAt(s.thing.c_str(), at));
        float distance = heard ? std::sqrt((ears.x - at.x) * (ears.x - at.x) + (ears.y - at.y) * (ears.y - at.y) +
                                                 (ears.z - at.z) * (ears.z - at.z))
                                     : s.outer;
        if (s.festival)
        {
            distance += (s.outer - distance) * sunk; // as if they went away: the dark is quiet before the song begins
        }
        m_sound.SetDistance(s.sound, distance, s.inner, s.outer, sound::BearingOf(sound::TowardPoint(ears, at), viewRight));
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
