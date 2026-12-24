// TownSessionBeats.cpp - TownSession (app/TownSession.h), the scenes that play by themselves (docs/DESIGN.md 5, 10.6,
// 12.2): the start of the slice on the lighthouse gallery and Nagi's line at the first return. The rows are in
// data/beats.tsv, their state on the screen in scene/BeatPlay.h; here are the things, the shots and the drawing.
#include "app/TownRules.h"
#include "app/TownSession.h"

#include "core/Log.h"
#include "render/Subtitle.h"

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
constexpr float kSheetThick = 0.02f;  // UNITS: metres: half the height of a box that is a sheet lying flat
constexpr float kSheetBack = 0.25f;   // UNITS: metres: the eye that reads it, toward her and above it
constexpr float kSheetUp = 0.55f;
constexpr float kSheetLeave = 0.15f;  // UNITS: metres she walks before the view is hers again
constexpr float kChurchOut = 8.0f;    // UNITS: metres: the eye of the view of the church stands off the box, toward the church. TUNE
constexpr float kChurchUp = 1.5f;     // above the box
constexpr float kChurchAt = 4.5f;     // it looks at the front this far above the board at the door
constexpr Vec3 kPoleEye{-14.5f, 3.8f, -1.2f}; // UNITS: metres from the hand of the aerial's pole: the eye that shows it mended. TUNE
constexpr Vec3 kPoleAt{3.0f, 1.5f, -6.0f};    // and what it looks at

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
        std::vector<const beats::Step*> none; // its first steps stop her and make the picture black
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
    if (const beats::Sequence* lead = m_beats.Find("first_return"); lead != nullptr && !m_scene.Progress().Has(pages::kCopied))
    {
        m_beat.Start(*lead);
        return;
    }
    m_leadLeft = m_book.Help().any ? kLeadSeconds : 0.0f; // whoever comes back has forgotten where the game stood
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
            m_shot.HandBack(); // she walks on: the view goes with her
        }
        m_atSheet = m_shot.Active();
    }
    if (frame.usePressed && AtStudio())
    {
        frame.usePressed = false;
        StartEnding("finale");
    }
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
    const bool asked = !m_beat.Prompt().empty();
    std::vector<const beats::Step*> steps;
    m_beat.Update(frame.dt, places, keys, steps);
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
        else if (s->act == beats::Act::Shot && s->arg == "tin_close" && hasBox)
        {
            const float away = std::max(0.01f, std::hypot(feet.x - box.x, feet.z - box.z));
            const Vec3 eye{box.x + kCloseBack * (feet.x - box.x) / away, box.y + kCloseUp,
                           box.z + kCloseBack * (feet.z - box.z) / away};
            m_shot.Start(LookAt(eye, box), 0.6f, 2.0f, 0.6f);
        }
        else if (Vec3 church; s->act == beats::Act::Shot && s->arg == "church_light" && hasBox && ThingAt("church board", church))
        {
            // from the air before the gallery: its floor and its railing hide the lit window from where she stands. A cut
            // there and back, as the straight way to it leads through the tower.
            const float away = std::max(0.01f, std::hypot(church.x - box.x, church.z - box.z));
            const Vec3 eye{box.x + kChurchOut * (church.x - box.x) / away, box.y + kChurchUp, box.z + kChurchOut * (church.z - box.z) / away};
            m_shot.Start(LookAt(eye, {church.x, church.y + kChurchAt, church.z}), 0.01f, beats::BeatPlay::kLineSeconds, 0.01f);
        }
        else if (Vec3 pole; s->act == beats::Act::Shot && s->arg == "aerial_night" && ThingAt("aerial night", pole))
        {
            // along the quay from the west: the whole pole, and the boats behind it. Cuts, as she may stand anywhere
            const Vec3 eye{pole.x + kPoleEye.x, pole.y + kPoleEye.y, pole.z + kPoleEye.z};
            const Vec3 at{pole.x + kPoleAt.x, pole.y + kPoleAt.y, pole.z + kPoleAt.z};
            m_shot.Start(LookAt(eye, at), 0.01f, beats::BeatPlay::kLineSeconds, 0.01f);
            DL_LOG_INFO("Stage", "the aerial stands: the night is shown");
        }
        else if (s->act == beats::Act::Sound)
        {
            m_sound.Play(s->arg);
        }
        else
        {
            DL_LOG_WARN("Stage", "a beat asks for %s, which the game does not do yet", s->arg.c_str());
        }
    }
    UpdateOpening(frame.dt);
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

void TownSession::LookAtSheet(const std::string& read)
{
    for (const town::ThingDef& thing : m_town.things)
    {
        if (read.empty() || thing.name != read || thing.boxes.empty() || thing.boxes[0].half.y > kSheetThick)
        {
            continue; // a mark on a wall is before her eyes; a sheet on a table is behind her back
        }
        const Vec3 at = thing.boxes[0].centre;
        const Vec3 feet = m_player.Feet();
        const float away = std::max(0.01f, std::hypot(feet.x - at.x, feet.z - at.z));
        const Vec3 eye{at.x + kSheetBack * (feet.x - at.x) / away, at.y + kSheetUp, at.z + kSheetBack * (feet.z - at.z) / away};
        m_shot.Start(LookAt(eye, at), 0.4f, 3.0f, 0.5f);
        m_atSheet = true;
        m_sheetFeet = feet;
        return;
    }
}

void TownSession::DrawBeats()
{
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    if (m_beat.Black() > 0.0f)
    {
        m_hud->AddRect(0.0f, 0.0f, width, height, {0.0f, 0.0f, 0.0f, m_beat.Black()});
    }
    if (const beats::Step* card = m_beat.Card(); card != nullptr)
    {
        const float timeScale = subtitle::DotScale(std::max(1.0f, std::round(height / 180.0f)));
        const float lineScale = subtitle::DotScale(std::max(1.0f, std::round(height / 360.0f)));
        const OverlayColor paper{0.94f, 0.93f, 0.89f, 1.0f};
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
