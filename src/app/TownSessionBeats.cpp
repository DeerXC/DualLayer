// TownSessionBeats.cpp - TownSession (app/TownSession.h), the scenes that play by themselves (docs/DESIGN.md 5, 10.6,
// 12.1): the 23:30 on the lighthouse gallery where the night begins and Nagi's line at the first return. The rows are in
// data/beats.tsv, their state on the screen in scene/BeatPlay.h; here are the things, the shots and the drawing.
#include "app/TownRules.h"
#include "app/TownSession.h"

#include "core/Log.h"
#include "render/Subtitle.h"
#include "scene/SheetView.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr char kTinBox[] = "tin box"; // the thing of the map
constexpr float kTinReach = 1.4f;     // UNITS: metres from the feet to the box, on the ground. TUNE: 1 .. 2
constexpr float kCloseBack = 0.55f;   // UNITS: metres: the eye of the close view stands off the box, toward her
constexpr float kCloseUp = 0.75f;     // and above it
constexpr float kSheetLeave = 0.15f;  // UNITS: metres she walks before the view is hers again
constexpr float kChurchOut = 8.0f;    // UNITS: metres: the eye of the view of the church stands off the box, toward the church. TUNE
constexpr float kChurchUp = 1.5f;     // above the box
constexpr float kChurchAt = 4.5f;     // it looks at the front this far above the board at the door

} // namespace

void TownSession::LoadBeats()
{
    std::string error;
    if (!m_beats.Load("data/beats.tsv", m_talks, error))
    {
        DL_LOG_ERROR("Main", "the beats are not read: %s", error.c_str());
    }
    if (!m_places.Load("data/opening.tsv", error))
    {
        DL_LOG_ERROR("Main", "the places of the opening are not read: %s", error.c_str());
    }
    for (const beats::Figure& f : m_places.Figures())
    {
        if (const town::Afloat* boat = m_town.BoatAt(f.feet.x, f.feet.z); boat != nullptr)
        {
            m_aboard[{f.feet.x, f.feet.z}] = boat;
        }
    }
    if (!m_endPlaces.Load("data/ending.tsv", error))
    {
        DL_LOG_ERROR("Main", "the places of the ending are not read: %s", error.c_str());
    }
}

void TownSession::StartGallery()
{
    if (const beats::Sequence* gallery = m_beats.Find("gallery"); gallery != nullptr)
    {
        m_boxShut = true;
        m_beat.Start(*gallery);
        std::vector<const beats::Step*> none; // its first steps stop her and make the picture black; what the game does (a shot, a sound) waits for the next frame in the table
        m_beat.Update(0.0f, {}, {}, none);    // WHY now: after the opening's black the picture would show for one frame
    }
}

void TownSession::GoOnFromSave()
{
    m_things.Set(kTinBox, true, m_moments);
    if (m_scene.Progress().Has("sora"))
    {
        StartEnding("ending"); // the photos are white and no evening is left to go to: what is left to play is the ending
        return;
    }
    // the names on the church's board are what she does first: until they are copied, a game that goes on is shown the way again
    // (PlayScene starts it, after what the night has still to show: the lantern she hung comes before the church)
    m_openingDue = OpeningDue();
    m_churchDue = m_beats.Find("first_return") != nullptr && !m_scene.Progress().Has(pages::kCopied);
}

bool TownSession::ThingAt(const char* name, Vec3& at) const
{
    for (std::size_t i = 0; i < m_town.things.size(); ++i)
    {
        if (m_town.things[i].name == name)
        {
            at = m_things.HandleOf(i);
            return true;
        }
    }
    return false;
}

void TownSession::PlayBeats(Frame& frame)
{
    if (m_atSheet)
    {
        const Vec3 now = m_player.Feet();
        if (m_shot.Active() && std::hypot(now.x - m_sheetFeet.x, now.z - m_sheetFeet.z) > kSheetLeave)
        {
            m_shot.Release(); // she walks on: the view goes with her
        }
        m_atSheet = m_shot.Active();
    }
    // who raises the camera wants to look for herself: a view that is shown lets go, as at a turn of the mouse (LookWithMouse)
    if (frame.raiseHeld && !m_raiseWasHeld && m_shot.Active() && !m_beat.Locked() && !m_passage.Climbs())
    {
        m_shot.Release();
    }
    m_raiseWasHeld = frame.raiseHeld;
    if (frame.usePressed && AtStudio())
    {
        frame.usePressed = false;
        StartEnding("finale");
    }
    SayNotYet();
    KeepAim(frame);
    AskWhere(frame);
    SayInPassing(frame);
    if (!m_beat.Playing() && m_beat.Line() == nullptr && !m_beat.Locked())
    {
        return;
    }
    const Vec3 feet = m_player.Feet();
    Vec3 box;
    const bool hasBox = ThingAt(kTinBox, box);
    std::vector<std::string> places;
    if (hasBox && std::hypot(feet.x - box.x, feet.z - box.z) < kTinReach && std::fabs(feet.y - box.y) < 1.5f)
    {
        places.push_back("tin_box");
    }
    // E goes on to the next line where it can mean nothing else: stopped, in a shot, or at the box while the photos are told
    if (frame.usePressed && (m_beat.Locked() || m_shot.Active() || (m_beat.Playing() && !places.empty() && !m_opening)) && m_beat.Hurry())
    {
        frame.usePressed = false;
    }
    if (m_opening)
    {
        m_places.AddPlacesAt(feet, places);
    }
    else if (!m_ending.empty())
    {
        m_endPlaces.AddPlacesAt(feet, places);
    }
    std::vector<std::string> keys;
    if (frame.usePressed)
    {
        keys.push_back("use");
    }
    if (frame.raiseHeld)
    {
        keys.push_back("aim");
    }
    if (frame.shutterPressed)
    {
        keys.push_back("shutter");
    }
    const bool wound = m_clock.Winding();
    m_clock.Update(frame.dt, m_beat.Prompt() == "wound", frame.useHeld);
    if (m_clock.Winding() && !wound)
    {
        m_sound.Play("clockwork");
    }
    if (m_clock.Wound())
    {
        keys.push_back("wound");
    }
    const bool asked = !m_beat.Prompt().empty();
    std::vector<const beats::Step*> steps;
    m_beat.Update(frame.dt, places, keys, steps);
    if (asked && m_beat.Prompt().empty())
    {
        frame.usePressed = false; // the press was the scene's
    }
    for (const beats::Step* s : steps)
    {
        if (s->act == beats::Act::Props && s->arg.rfind("recall=", 0) == 0)
        {
            m_recalled = s->arg.substr(7);
            continue;
        }
        if ((m_opening && DoOpening(*s)) || (!m_ending.empty() && DoEnding(*s)))
        {
            continue;
        }
        if (s->act == beats::Act::Props && s->arg == "tin_box=open")
        {
            m_things.Set(kTinBox, true, m_moments);
            m_boxShut = false;
            DL_LOG_INFO("Stage", "the tin box is open");
        }
        else if (s->act == beats::Act::Props && s->arg == "mast_lamps=on")
        {
            m_mastLamps = 0.0f;
        }
        else if (const beats::Standing* stand = s->arg == "nagi=first_photo" ? m_endPlaces.FindStand("first_photo") : nullptr; stand != nullptr)
        {
            PutBody({stand->feet, stand->yaw, stand->pitch});
        }
        else if (s->act == beats::Act::Shot && s->arg == "tin_close" && hasBox)
        {
            const float away = std::max(0.01f, std::hypot(feet.x - box.x, feet.z - box.z));
            const Vec3 eye{box.x + kCloseBack * (feet.x - box.x) / away, box.y + kCloseUp,
                           box.z + kCloseBack * (feet.z - box.z) / away};
            m_shot.Start(LookAt(eye, box), 0.6f, 2.0f, 0.6f);
        }
        else if (Vec3 church; s->act == beats::Act::Shot && s->arg == "church_light" && hasBox && ThingAt("church board", church))
        {
            // from the air before the gallery: its floor and its railing hide the lit window from where she stands
            const float away = std::max(0.01f, std::hypot(church.x - box.x, church.z - box.z));
            const Vec3 eye{box.x + kChurchOut * (church.x - box.x) / away, box.y + kChurchUp, box.z + kChurchOut * (church.z - box.z) / away};
            LookTo(LookAt(eye, {church.x, church.y + kChurchAt, church.z}), 1.0f, beats::BeatPlay::kLineSeconds, 1.0f);
        }
        else if (const beats::Shot* shot = s->act == beats::Act::Shot ? ShotOf(s->arg) : nullptr; shot != nullptr)
        {
            LookTo(LookAt(shot->eye, shot->at), shot->in, shot->hold, shot->out);
        }
        else if (s->act == beats::Act::Sound)
        {
            m_sound.Play(s->arg);
        }
        else if (s->act == beats::Act::Silence)
        {
            m_sound.Silence(s->arg);
        }
        else
        {
            DL_LOG_WARN("Stage", "a beat asks for %s, which the game does not do yet", s->arg.c_str());
        }
    }
    UpdateOpening(frame.dt);
    TellToWalk();
    UpdateEnding(frame.dt);
    if (m_beat.Locked())
    {
        frame.keys = CameraInput{};
        frame.usePressed = false;
        frame.turnOverPressed = false;
        frame.raiseHeld = false;
        frame.shutterPressed = false;
        frame.returnHeld = false;
    }
    else if (PictureElsewhere())
    {
        frame.keys = CameraInput{}; // the picture is elsewhere: she stands, so that nobody walks her blind; E ends it (Hurry)
    }
}

bool TownSession::PictureElsewhere() const
{
    return m_shot.Active() && m_shot.Weight() > 0.0f && !m_shot.KeepsHer();
}

bool TownSession::Quiet(const Frame& frame) const
{
    return frame.walking && m_beat.Line() == nullptr && !m_beat.Locked() && !m_talk.Running() && !m_shot.Active() && (m_opening || (!m_boxShut && !m_beat.Playing() && !m_churchDue && !m_openingDue)) &&
           !m_book.IsOpen() && !m_fan.OnScreen() && !m_gpu.models.Switching() && !m_wayBack.Sinking() && m_leadLeft <= 0.0f && m_wordsLeft <= 0.0f &&
           m_scene.Camera().Reach() <= 0.0f;
}

void TownSession::SayInPassing(const Frame& frame)
{
    if (!m_story || m_opening || !m_ending.empty() || !Quiet(frame))
    {
        return;
    }
    if (m_soraWord == SoraWord::Due && m_scene.Moment() == day::Moment::Noon && m_beats.Find("near_sora") != nullptr)
    {
        m_soraWord = SoraWord::Told;
        m_beat.Start(*m_beats.Find("near_sora"));
        return;
    }
    const std::string* said = m_passings.Said(m_player.Feet(), m_scene.Progress(), m_scene.Moment());
    if (const beats::Sequence* s = said != nullptr ? m_beats.Find(*said) : nullptr; s != nullptr)
    {
        m_beat.Start(*s);
        DL_LOG_INFO("Stage", "in passing: %s", said->c_str());
    }
}

const beats::Shot* TownSession::ShotOf(const std::string& name) const
{
    const beats::Shot* shot = m_endPlaces.FindShot(name);
    return shot != nullptr ? shot : m_places.FindShot(name); // the harbour as the title has it, before the gallery
}

const aim::Aim* TownSession::NoteAim()
{
    const aim::Aim* now = m_story && !m_opening && m_ending.empty() ? m_aims.Now(m_scene.Progress(), m_scene.Moment(), m_book.Followed(m_scene.Progress())) : nullptr;
    m_book.SetAim(now != nullptr ? now->line : std::string());
    return now;
}

void TownSession::KeepAim(const Frame& frame)
{
    const day::Day& day = m_scene.Progress();
    const day::Moment moment = m_scene.Moment();
    if (m_story && m_ending.empty() && (moment == day::Moment::Night) != m_scene.Returned())
    {
        return; // before the first photo there is no aim yet; later one changes in the night, where the change is seen, and not at the deed
    }
    const aim::Aim* now = NoteAim();
    if (now == nullptr || !Quiet(frame) || m_book.TellsNames()) // a new aim comes with a return, a scene or a talk, after the names of the saved
    {
        return;
    }
    if (std::string line = m_aims.Update(frame.dt, day, moment, m_book.Followed(day)); !line.empty())
    {
        const bool hint = line == now->stuck;
        if (const beats::Shot* there = hint ? m_endPlaces.FindShot(now->shot) : nullptr; there != nullptr)
        {
            LookTo(LookAt(there->eye, there->at), there->in, there->hold, there->out); // the place that she names
        }
        m_leadLine = std::move(line);
        m_leadLeft = std::max(kLeadSeconds, text::ReadSeconds(m_leadLine));
        m_recalled = hint ? now->photo : std::string();
    }
}

bool TownSession::GlidesTo(const Vec3& from, const Vec3& to) const
{
    constexpr float kFar = 7.0f;   // UNITS: metres: the longest way that the eye goes in sight. TUNE: 5 .. 9
    constexpr float kRoom = 0.25f; // UNITS: metres round the eye that have to be free
    constexpr float kHers = 0.7f;  // UNITS: metres from the middle of her body: the eye does not go through her
    const Vec3 way{to.x - from.x, to.y - from.y, to.z - from.z};
    const float length = std::sqrt(way.x * way.x + way.y * way.y + way.z * way.z);
    if (length > kFar)
    {
        return false;
    }
    const Vec3 feet = m_player.Feet();
    for (float d = 0.2f; d < length; d += 0.2f)
    {
        const Vec3 at{from.x + way.x * d / length, from.y + way.y * d / length, from.z + way.z * d / length};
        Vec3 ball = at;
        const bool hers = at.y < feet.y + 2.0f && std::hypot(at.x - feet.x, at.z - feet.z) < kHers;
        if (hers || m_moments.PushOut(ball, kRoom, m_gpu.models.Target().state) > 0.0f)
        {
            return false;
        }
    }
    return true;
}

void TownSession::LookTo(const CameraPose& pose, float in, float hold, float out)
{
    constexpr float kClose = 3.0f;  // UNITS: metres: looked at from nearer than this the eye moves there, a step or two from her
    constexpr float kEase = 1.0f;   // UNITS: seconds, at least, of a turn there and of one back. TUNE: 0.7 .. 1.5
    constexpr float kSpares = 2.5f; // UNITS: metres before the point that may be solid: it lies in a wall, or on what is shown
    constexpr float kFarther = 2.0f; // times the shot's own distance: from farther away it is too small to be made out. TUNE: 1.5 .. 3
    constexpr float kNearer = 0.6f;  // and from nearer she stands before it, or it fills the picture
    constexpr float kBeside = 6.0f; // UNITS: metres from the eye of now: farther off, the way there would lead through the town
    constexpr float kTall = 1.6f;   // UNITS: metres: her height
    constexpr float kBody = 0.3f;   // UNITS: metres from her middle
    using Way = FramedShot::Way;
    m_mouseStill = 0.0f;
    const Vec3 eye = m_shot.Weight() > 0.0f ? m_shot.Last().eye : m_camera.Position();
    const Vec3 there{pose.eye.x - eye.x, pose.eye.y - eye.y, pose.eye.z - eye.z};
    if (pose.reach < kClose && there.x * there.x + there.y * there.y + there.z * there.z < kBeside * kBeside)
    {
        m_shot.Start(pose, std::max(in, 0.5f), hold, std::max(out, 0.5f));
        return;
    }
    if (m_beat.Black() > 0.99f) // it is there as the picture comes
    {
        m_shot.Start(pose, 0.01f, hold, FramedShot::kBlink, Way::Blink);
        return;
    }
    if (GlidesTo(eye, pose.eye)) // near enough to go there in sight: neither a black nor a look from afar
    {
        m_shot.Start(pose, std::max(in, kEase), hold, std::max(out, kEase));
        m_shot.KeepHer();
        return;
    }
    const Vec3 forward{std::sin(pose.yaw) * std::cos(pose.pitch), std::sin(pose.pitch), std::cos(pose.yaw) * std::cos(pose.pitch)};
    const Vec3 way{pose.eye.x + forward.x * pose.reach - eye.x, pose.eye.y + forward.y * pose.reach - eye.y, pose.eye.z + forward.z * pose.reach - eye.z};
    const float length = std::sqrt(way.x * way.x + way.y * way.y + way.z * way.z);
    const Vec3 feet = m_player.Feet();
    bool seen = length > kNearer * pose.reach && length < kFarther * pose.reach;
    for (float d = 0.3f; d < length - 0.3f && seen; d += 0.2f)
    {
        Vec3 ball{eye.x + way.x * d / length, eye.y + way.y * d / length, eye.z + way.z * d / length};
        const bool hers = ball.y > feet.y && ball.y < feet.y + kTall && std::hypot(ball.x - feet.x, ball.z - feet.z) < kBody; // she hides it herself
        seen = !hers && (d >= length - kSpares || m_moments.PushOut(ball, 0.12f, m_gpu.models.Target().state) <= 0.0f);
    }
    if (seen)
    {
        m_shot.Start(pose, std::max(in, kEase), hold, std::max(out, kEase), Way::Turn);
        return;
    }
    m_shot.Start(pose, FramedShot::kBlink, hold, FramedShot::kBlink, Way::Blink);
}

void TownSession::LookAtSheet(const std::string& read)
{
    for (const town::ThingDef& thing : m_town.things)
    {
        const Vec3 feet = m_player.Feet();
        Vec3 eye{};
        Vec3 looksAt{};
        if (read.empty() || thing.name != read || thing.boxes.empty() || m_book.IsOpen() ||
            !town::SheetEye(thing.boxes[0], feet, m_fovDeg, m_picture.aspect, eye, looksAt))
        {
            continue;
        }
        m_shot.Start(LookAt(eye, looksAt), 0.4f, 3.0f, 0.5f);
        m_atSheet = true;
        m_sheetFeet = feet;
        return;
    }
}

void TownSession::DrawBeats()
{
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    const float enter = 1.0f - photofan::Ease(m_enterSeconds / menuscreen::kEnterSeconds); // a scene with a black of its own hides it
    if (const float black = std::max({m_beat.Black(), m_shot.Black(), m_passage.Black(), enter}); black > 0.0f)
    {
        m_hud->AddRect(0.0f, 0.0f, width, height, {0.0f, 0.0f, 0.0f, black});
    }
    if (const beats::Step* card = m_beat.Card(); card != nullptr)
    {
        const float timeScale = subtitle::DotScale(std::max(1.0f, std::round(height / 180.0f)));
        const float lineScale = subtitle::DotScale(std::max(1.0f, std::round(height / 360.0f)));
        const OverlayColor paper{0.94f, 0.93f, 0.89f, 1.0f};
        if (card->act == beats::Act::Caption) // the picture gives way a little, so that the words are read on a window as well as on the sky
        {
            m_hud->AddRect(0.0f, 0.0f, width, height, {0.0f, 0.0f, 0.0f, 0.3f});
        }
        m_hud->AddText(0.5f * (width - OverlayBatch::TextWidth(card->arg.c_str(), timeScale)), 0.44f * height, timeScale,
                       card->arg.c_str(), paper);
        m_hud->AddText(0.5f * (width - OverlayBatch::TextWidth(card->line.c_str(), lineScale)), 0.56f * height, lineScale,
                       card->line.c_str(), paper);
    }
    if (const beats::Step* line = m_beat.Line(); line != nullptr && m_talk.Shown() == nullptr && !m_book.IsOpen())
    {
        DrawLine(line->who, line->face, line->line, m_beat.LineAlpha());
    }
}

} // namespace dl
