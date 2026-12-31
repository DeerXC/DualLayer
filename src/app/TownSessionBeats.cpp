// TownSessionBeats.cpp - TownSession (app/TownSession.h), the scenes that play by themselves (docs/DESIGN.md 5, 10.6,
// 12.1): the 23:30 on the lighthouse gallery where the night begins and Nagi's line at the first return. The rows are in
// data/beats.tsv, their state on the screen in scene/BeatPlay.h; here are the things, the shots and the drawing.
#include "app/TownRules.h"
#include "app/TownSession.h"

#include "core/Log.h"
#include "render/Subtitle.h"
#include "scene/InSight.h"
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

constexpr float kLong = 60.0f;        // UNITS: seconds: a turn of a scene stays until its next picture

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
    m_looksDeclined = m_looksDeclined && m_beat.Playing(); // of one scene, no longer
    // a view from close never holds her: with the first step it goes back to hers. A work of her hands ends by itself, and a photo is up
    const bool walks = frame.keys.moveForward != 0.0f || frame.keys.moveRight != 0.0f;
    if (walks && m_shot.Active() && !SceneHoldsView() && !m_handsSeen && !m_fan.OnScreen())
    {
        m_shot.Release(m_followPose);
    }
    // who raises the camera wants to look for herself: a view that is shown lets go, as at a turn of the mouse (LookWithMouse)
    if (frame.raiseHeld && !m_raiseWasHeld && !SceneHoldsView())
    {
        LetViewGo();
    }
    m_raiseWasHeld = frame.raiseHeld;
    if (frame.usePressed && AtStudio())
    {
        frame.usePressed = false;
        StartEnding("finale");
    }
    SayNotYet();
    GiveDue(frame); // what she changed comes before what the way makes her say
    KeepAim();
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
    if (hasBox && std::hypot(feet.x - box.x, feet.z - box.z) < kTinReach && std::fabs(feet.y - box.y) < 1.5f && view::InSight(m_moments, TurnsRound(), box, kTinReach, m_gpu.models.Target().state, 0.3f)) // not through the wall of the lamp room
    {
        places.push_back("tin_box");
    }
    // E goes on to the next line where it can mean nothing else: stopped, in a shot, or at the box while the photos are told
    if ((frame.usePressed || frame.onPressed) && (m_beat.Locked() || m_shot.Holds() || (m_beat.Playing() && !places.empty() && !m_opening)) && m_beat.Hurry())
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
    m_beat.Update(m_beat.Shown() && m_look.OnItsWay() ? 0.0f : frame.dt, places, keys, steps); // seen first, then said: the words wait for the view
    if (asked && m_beat.Prompt().empty())
    {
        frame.usePressed = false; // the press was the scene's
    }
    for (const beats::Step* s : steps)
    {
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
            m_shot.Release({m_camera.Position(), m_camera.Yaw(), m_camera.Pitch()}); // from the box to the view behind her
        }
        else if (s->act == beats::Act::Shot && s->arg == "tin_close" && hasBox)
        {
            const float away = std::max(0.01f, std::hypot(feet.x - box.x, feet.z - box.z));
            const Vec3 eye{box.x + kCloseBack * (feet.x - box.x) / away, box.y + kCloseUp,
                           box.z + kCloseBack * (feet.z - box.z) / away};
            m_shot.Start(LookAt(eye, box), m_beat.Black() > 0.99f ? 0.0f : 0.6f, m_things.IsOpen(kTinBox) ? kLong : 2.0f, 0.6f);
        }
        else if (const beats::Shot* shot = s->act == beats::Act::Shot ? ShotOf(s->arg) : nullptr; shot != nullptr)
        {
            constexpr float kOver = 0.3f; // UNITS: seconds the view stays after the words, for the next of the results to take it over from there
            const float hold = m_beat.Shown() ? std::max(shot->hold, m_beat.SecondsLeft() + kOver) : shot->hold;
            m_beat.Locked() ? ShowShot(*shot) : LookTo(shot->at, LookAt(shot->eye, shot->at).reach, hold);
        }
        else if (const beats::Shot* next = s->act == beats::Act::Turn ? ShotOf(s->arg) : nullptr; next != nullptr)
        {
            m_look.Start(next->at, kLong, true);
        }
        else if (s->act == beats::Act::Sound)
        {
            m_sound.Play(s->arg);
        }
        else if (s->act == beats::Act::Silence)
        {
            m_sound.Silence(s->arg);
        }
        else if (s->act == beats::Act::Learn)
        {
            if (m_scene.Progress().Learn(s->arg))
            {
                DL_LOG_INFO("Stage", "a clue: %s", s->arg.c_str());
            }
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
}

bool TownSession::Quiet(const Frame& frame) const
{
    return Free(frame) && !m_look.Active() && (m_opening || (!m_churchDue && !m_openingDue));
}

bool TownSession::Free(const Frame& frame) const
{
    return frame.walking && m_beat.Line() == nullptr && !m_beat.Locked() && !m_talk.Running() && !m_shot.Active() && (m_opening || (!m_boxShut && !m_beat.Playing())) &&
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
        // WHY not by the distance alone: with Sora out of the picture a first reader did not know whom she keeps away from
        constexpr float kLooks = 1.6f;   // UNITS: seconds the view rests on her
        const Vec3 her = walk::Breast(m_sora.Feet());
        constexpr float kFaded = 0.3f;   // of the photo: that far gone it asks for the word, Sora in the picture or not. TUNE: 0.2 .. 0.5
        const bool seen = SeesSora() && !WalksFrom(her);
        if (seen || m_watch.Fade() > kFaded)
        {
            m_soraWord = SoraWord::Told;
            m_beat.Start(*m_beats.Find("near_sora"));
            DL_LOG_INFO("Stage", "in passing: near_sora%s", seen ? "" : ", unseen");
            if (!seen)
            {
                return;
            }
            // short of her by an angle: the camera turns round Nagi, so what it looks at straight lies behind Nagi's head
            constexpr float kBeside = 0.24f; // UNITS: radians
            const Vec3 eye = TurnsRound();
            const float toward = std::atan2(her.x - eye.x, her.z - eye.z);
            const float beside = toward - std::copysign(kBeside, std::remainder(toward - m_camera.Yaw(), 6.2831853f));
            const float away = std::hypot(her.x - eye.x, her.z - eye.z);
            m_look.Start({eye.x + away * std::sin(beside), her.y, eye.z + away * std::cos(beside)}, kLooks); // she herself is in sight, whatever stands beside her
            return;
        }
    }
    SayHere();
}

bool TownSession::SayHere()
{
    const std::string* said = m_passings.Said(m_player.Feet(), m_scene.Progress(), m_scene.Moment());
    if (const beats::Sequence* s = said != nullptr ? m_beats.Find(*said) : nullptr; s != nullptr)
    {
        m_beat.Start(*s);
        DL_LOG_INFO("Stage", "in passing: %s", said->c_str());
        return true;
    }
    return false;
}

const beats::Shot* TownSession::ShotOf(const std::string& name) const
{
    const beats::Shot* shot = m_endPlaces.FindShot(name);
    return shot != nullptr ? shot : m_places.FindShot(name); // the harbour as the title has it, before the gallery
}

void TownSession::NoteAim()
{
    const aim::Aim* now = m_story && !m_opening && m_ending.empty() ? m_aims.Now(m_scene.Progress(), m_scene.Moment(), m_book.Followed(m_scene.Progress())) : nullptr;
    m_book.SetAim(now != nullptr ? now->line : std::string());
}

void TownSession::KeepAim()
{
    if (m_story && m_ending.empty() && (m_scene.Moment() == day::Moment::Night) != m_scene.Returned())
    {
        return; // before the first photo there is no aim yet; later one changes in the night, where the change is seen, and not at the deed
    }
    NoteAim();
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

Vec3 TownSession::TurnsRound() const
{
    return {m_groundFollow.X(), m_player.Eye().y, m_groundFollow.Z()};
}

bool TownSession::InSight(const Vec3& at, float away) const
{
    return view::InSight(m_moments, TurnsRound(), at, away, m_gpu.models.Target().state);
}

bool TownSession::InView(const Vec3& at) const
{
    constexpr float kInView = 0.35f; // UNITS: radians from the middle of the picture. TUNE: 0.25 .. 0.5
    const CameraPose there = LookAt(TurnsRound(), at);
    return view::Between(m_camera.Yaw(), m_camera.Pitch(), there.yaw, there.pitch) < kInView;
}

bool TownSession::WalksFrom(const Vec3& at) const
{
    constexpr float kWalks = 0.5f;  // UNITS: m/s
    constexpr float kBehind = 1.7f; // UNITS: radians off her way: just behind her shoulder. TUNE: 1.4 .. 2
    const Vec3 eye = TurnsRound();
    return m_gaitSpeed > kWalks && view::Between(std::atan2(at.x - eye.x, at.z - eye.z), 0.0f, m_avatarYaw, 0.0f) > kBehind;
}

void TownSession::LookTo(const Vec3& at, float away, float hold)
{
    if (m_looksDeclined)
    {
        return; // the player has taken the view back in this scene
    }
    if (AtEye() > 0.0f || WalksFrom(at) || !InSight(at, away))
    {
        m_due.push_back({at, away});
    }
    else if (!InView(at))
    {
        m_look.Start(at, hold);
    }
}

void TownSession::ShowInNight(const beats::Sequence& scene)
{
    if (!scene.steps.empty() && scene.steps.front().wait != beats::Wait::Seen)
    {
        m_beat.Start(scene); // what waits for no picture
    }
    for (const std::size_t step : beats::SeenParts(scene))
    {
        if (const beats::Shot* shot = ShotOf(scene.steps[step].arg); shot != nullptr)
        {
            m_due.push_back({shot->at, LookAt(shot->eye, shot->at).reach, &scene, step});
        }
    }
}

std::vector<TownSession::Due>::iterator TownSession::DueHere()
{
    return std::find_if(m_due.begin(), m_due.end(), [this](const Due& d) { return !WalksFrom(d.at) && (!d.ownLook || InView(d.at)) && InSight(d.at, d.away); });
}

void TownSession::GiveDue(const Frame& frame)
{
    constexpr float kHeld = 1.6f; // UNITS: seconds a look without words stays, and a picture before the next one. TUNE: 1 .. 3
    if (m_due.empty() || m_opening || m_book.TellsNames() || m_shove.Holding() || m_passage.Busy() || AtWork() || !Free(frame) ||
        (m_look.Active() && !m_look.HasShown(kHeld))) // from one result the view goes on to the next, without the way back between
    {
        return;
    }
    const auto due = DueHere();
    if (due == m_due.end() || (m_mouseStill < view::Glance::kRests && !InView(due->at))) // it never pulls against a hand that turns the view
    {
        return;
    }
    m_given = *due;
    m_due.erase(due);
    if (m_given.scene != nullptr)
    {
        m_beat.Start(*m_given.scene, m_given.step); // its shot turns the view, its line comes after (PlayBeats)
        DL_LOG_INFO("Stage", "seen now: %s, %s", m_given.scene->name.c_str(), m_given.scene->steps[m_given.step].arg.c_str());
    }
    else if (!InView(m_given.at))
    {
        m_look.Start(m_given.at, kHeld);
    }
}

void TownSession::EndLook(bool byHand)
{
    if (m_beat.Shown() && m_look.OnItsWay()) // not seen yet, so nothing is said of it: it stays due
    {
        m_given.ownLook = m_given.ownLook || byHand;
        m_due.push_back(m_given);
        m_beat = {};
    }
    m_look.LetGo();
}

void TownSession::ForgetLooks()
{
    m_look.Stop();
    m_due.clear();
    m_looksDeclined = false;
}

void TownSession::ShowShot(const beats::Shot& shot)
{
    constexpr float kClose = 3.0f; // UNITS: metres: looked at from nearer than this she would stand in the picture
    const CameraPose pose = LookAt(shot.eye, shot.at);
    m_look.Stop();
    m_shot.Start(pose, m_beat.Black() > 0.99f ? 0.0f : shot.in, shot.hold, shot.out);
    if (pose.reach >= kClose)
    {
        m_shot.KeepHer();
    }
}

void TownSession::LetViewGo()
{
    EndLook(true);
    if (m_shot.Holds())
    {
        const follow::Settings s = FollowSettingsFrom(m_config);
        m_followPose.yaw = m_shot.Last().yaw; // from what is on the screen: only the eye goes back to her
        m_followPose.pitch = std::clamp(m_shot.Last().pitch, s.pitchMin, follow::OrbitPitch(s.pitchMax));
        m_camera.SetPose(m_followPose.eye, m_followPose.yaw, m_followPose.pitch);
        m_shot.Release(m_followPose);
    }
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
        return;
    }
}

void TownSession::DrawBeats()
{
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    const float enter = 1.0f - photofan::Ease(m_enterSeconds / menuscreen::kEnterSeconds); // a scene with a black of its own hides it
    if (const float black = std::max({m_beat.Black(), m_passage.Black(), enter}); black > 0.0f)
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
