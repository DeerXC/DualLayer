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

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <utility>
#include <vector>

namespace dl
{

void TownSession::LoadTalks()
{
    std::string error;
    m_sora.Start(nullptr); // she holds a pointer into the ways, which are read again; LookOfSora starts her anew
    m_soraIn.clear();
    if (!m_talks.Load("data/people.tsv", "data/talk.tsv", error) || !m_portraits.Load("data/portraits.tsv", m_talks, error) ||
        !m_stands.Load("data/stands.tsv", m_talks, error) || !m_rounds.Load("data/rounds.tsv", error) ||
        !m_clues.Load("data/clues.tsv", error) ||
        !m_soraWays.Load("data/sora.tsv", error))
    {
        DL_LOG_ERROR("Main", "the talks are not read: %s", error.c_str());
    }
}

bool TownSession::MayTalk(bool free) const
{
    return free && !m_talk.Running() && !m_shove.Holding() && m_things.Held().empty() && m_scene.Ties().Held() == nullptr &&
           m_scene.Camera().Reach() <= 0.0f && !m_gpu.models.Switching();
}

const stand::Stand* TownSession::PersonInReach(bool free) const
{
    if (m_opening || (!m_ending.empty() && m_endPeople != kCalmPeople) || !MayTalk(free))
    {
        return nullptr;
    }
    const day::Day& day = m_scene.Progress();
    const Vec3 feet = m_player.Feet();
    // who is out of the picture is not offered. One who stands behind her in it is: walked up to straight, everyone does,
    // and the view steps aside as the talk begins (StepAside)
    std::vector<const stand::Stand*> there = m_stands.There(m_scene.Moment(), day);
    for (const stand::Stand& s : m_met)
    {
        there.push_back(&s);
    }
    std::erase_if(there, [this](const stand::Stand* s) { return !m_picture.Holds({s->feet.x, s->feet.y + 1.2f, s->feet.z}); });
    const stand::Stand* person = talk::TalkPlay::Offer(m_talks, there, feet, day, m_scene.Moment());
    // E is one key: of a person and a thing not read yet, both in reach, the one nearer to the middle of the picture has it (Gou
    // stands beside the block she pushes, Kochi sits beside the paper of the radio). WHY not the nearer one: a crate at her side took
    // the key while she faced him
    const int thing = person != nullptr ? m_things.Reachable(feet, m_gpu.models.Target().state) : -1;
    if (thing >= 0 && !m_things.IsRead(static_cast<std::size_t>(thing)))
    {
        if (m_picture.OffMiddle(m_things.HandleOf(static_cast<std::size_t>(thing))) < m_picture.OffMiddle(person->feet))
        {
            return nullptr;
        }
    }
    // a knot is as near to him as that paper (Kochi beside the aerial in the evening), and stands on the same rule
    Vec3 knot{};
    float post = 0.0f;
    if (person != nullptr && m_scene.Ties().KnotAt(feet, m_scene.Moment(), day, knot, post) && m_picture.OffMiddle(knot) < m_picture.OffMiddle(person->feet))
    {
        return nullptr;
    }
    return person;
}

void TownSession::TalkToPeople(Frame& frame)
{
    m_talk.SetSpeed(m_run.Active() && !m_playedSpeech ? 0.0f : m_lettersPerSecond);
    if (m_talk.Update(frame.dt, m_player.Feet(), m_scene.Moment()))
    {
        DL_LOG_INFO("Stage", "walked off: the talk with %s is over", m_talk.With().c_str());
        m_fan.Drop();
    }
    if (const int photo = m_fan.Update(frame.dt); photo >= 0)
    {
        // the index is of the cards she holds: a photo without a picture is not among them, so the list of all ten would be off by one
        const std::string id = m_book.Photos(m_scene.Progress())[static_cast<std::size_t>(photo)].id;
        const bool said = m_talk.Show(m_talks, m_scene.Progress(), id);
        DL_LOG_INFO("Stage", "%s shown to %s%s", id.c_str(), m_talk.With().c_str(), said ? "" : ": nothing is said to it");
        m_where = m_where == where::Step::InHand ? where::Step::Answered : m_where;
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
    if (m_where == where::Step::Asked) // E on the question is for its answers, sooner
    {
        RaiseWhere();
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
    const bool free = frame.walking && !m_wayBack.Sinking() && !m_book.IsOpen();
    if (const beats::Figure* f = FestivalPersonInReach(free && !m_beat.Locked()); f != nullptr)
    {
        DL_LOG_INFO("Stage", "talks with %s", f->name.c_str());
        m_talk.Say(*m_talks.Named(talk::kOpening + f->name), f->feet, m_scene.Moment());
        frame.usePressed = false;
        StepAside(frame);
        return;
    }
    const stand::Stand* person = PersonInReach(free);
    if (person != nullptr && m_talk.Start(m_talks, *person, m_scene.Progress(), m_scene.Moment()))
    {
        DL_LOG_INFO("Stage", "talks with %s", person->person.c_str());
        frame.usePressed = false;
        StepAside(frame);
    }
    else if (const home::Door* door = DoorInReach(free); door != nullptr)
    {
        m_sound.Play("knock");
        const home::Answer said = m_homes.Knock(*m_homes.Find(door->home), m_scene.Moment(), m_scene.Progress());
        talk::Entry answer;
        answer.id = talk::kThroughDoor + door->home;
        answer.person = door->home;
        answer.lines.push_back({said.who, talk::Face::Neutral, said.line});
        m_talk.Say(answer, door->at, m_scene.Moment());
        frame.usePressed = false;
        DL_LOG_INFO("Stage", "knocks at the door of %s", door->home.c_str());
    }
}

const home::Door* TownSession::DoorInReach(bool free) const
{
    const Vec3 feet = m_player.Feet();
    if (m_opening || !m_ending.empty() || !MayTalk(free) || m_things.Reachable(feet, m_gpu.models.Target().state) >= 0 ||
        m_scene.Ties().Offer(feet, m_scene.Moment(), m_scene.Progress()) != tie::Act::None)
    {
        return nullptr;
    }
    return m_doors.InReach(feet);
}

void TownSession::StepAside(const Frame& frame)
{
    constexpr float kHeadHigh = 1.4f;   // UNITS: metres over the feet: what must be seen of each, sitting or standing
    const Vec3 her = m_player.Feet();
    const Vec3 at = m_talk.At();
    const Vec3 middle{0.5f * (her.x + at.x), her.y + kHeadHigh, 0.5f * (her.z + at.z)};
    const auto sees = [&](float yaw, float least)
    {
        const Vec3 forward = follow::Forward(yaw, follow::OrbitPitch(m_camera.Pitch()));
        const float room = town::CameraClearDistance(m_moments, middle, forward, m_viewDistance, frame.solidState, frame.solidState);
        const Vec3 eye = town::Along(middle, forward, -room);
        bool open = room > least;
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
    m_talkView.Begin(her, at, m_camera.Yaw(), sees);
}

void TownSession::RaiseWhere()
{
    m_sound.Play("photo_hand");
    m_fan.Raise(static_cast<int>(m_book.Photos(m_scene.Progress()).size()));
    m_where = where::Step::InHand;
}

void TownSession::AskWhere(const Frame& frame)
{
    using where::Step;
    const day::Day& day = m_scene.Progress();
    const bool night = m_scene.Moment() == day::Moment::Night;
    if (m_where == Step::Left && (!night || day.Facts().size() != m_whereKnown))
    {
        m_where = Step::Open;
    }
    if ((m_where == Step::Asked || m_where == Step::InHand || m_where == Step::Answered) && !m_talk.Running())
    {
        m_whereKnown = day.Facts().size();
        m_where = m_where == Step::Answered ? Step::Open : Step::Left; // a wrong photo: the question comes again
    }
    if (m_where == Step::Asked && m_talk.LineRead())
    {
        RaiseWhere();
    }
    const talk::Entry* ask = m_talks.Named(where::kAsk);
    if (m_where != Step::Open || ask == nullptr || !m_story || m_opening || !m_ending.empty() || m_book.TellsNames() || !Quiet(frame) ||
        !where::MayAsk(day, m_scene.Moment(), m_whereClues))
    {
        return;
    }
    DL_LOG_INFO("Stage", "where is Sora: the photos are asked");
    m_talk.Say(*ask, m_player.Feet(), m_scene.Moment()); // with herself, where she stands: walking off ends it as it does any talk
    m_where = Step::Asked;
}

void TownSession::PhotoKeys(Frame& frame, bool q, int step)
{
    const bool escape = input::PressedOnce(VK_ESCAPE, m_escDown, frame.focused);
    m_window.ConsumeEscape(); // remembered while Esc does not quit: the key itself is read here, as the mouse is not free
    if (!m_fan.Raised())
    {
        if (q && m_talk.Running() && !m_fan.OnScreen() && !m_boxShut) // no photos before the tin box is open
        {
            m_sound.Play("photo_hand");
            m_fan.Raise(static_cast<int>(m_book.Photos(m_scene.Progress()).size()));
            m_photosRaised = true;
        }
    }
    else if (q || escape || frame.backPressed)
    {
        m_fan.PutAway();
        SpendBack(frame);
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
    const Vec3 her = m_player.Feet();
    const Vec3 at = m_talk.At();
    const float dx = at.x - her.x;
    const float dz = at.z - her.z;
    const float apart = std::hypot(dx, dz);
    if (apart < 0.1f)
    {
        return;
    }
    m_avatarYaw = std::atan2(dx, dz); // she faces the other one, as she has since the talk began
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
            m_shot.Start(LookAt(from, middle), 0.45f, photofan::kFlight + photofan::kHold + 1.8f, 0.5f);
            return;
        }
    }
}

void TownSession::LearnClues(float dt)
{
    if (m_opening || !m_ending.empty())
    {
        return; // the clues are of the night after
    }
    const Vec3 feet = m_player.Feet();
    const Vec3 eye = m_camera.Position();
    const Vec3 view = m_camera.Forward();
    const auto looked = [&](const std::string& name)
    {
        for (std::size_t i = 0; i < m_town.things.size(); ++i)
        {
            if (m_town.things[i].name == name && !m_things.Open(i) && m_things.HasBoxIn(i, m_gpu.models.Target().state))
            {
                const Vec3 at = m_things.HandleOf(i);
                const bool close = std::hypot(feet.x - at.x, feet.z - at.z) < clue::kCloseMetres && std::fabs(feet.y + 1.0f - at.y) < 3.0f;
                const Vec3 to{at.x - eye.x, 0.0f, at.z - eye.z}; // on the ground: a mast is seen whether she looks at its foot or its top
                const float away = std::hypot(to.x, to.z) * std::hypot(view.x, view.z);
                return m_looks.Held(name, close && to.x * view.x + to.z * view.z > std::cos(clue::kLookTurn) * away, dt);
            }
        }
        return m_looks.Held(name, false, dt);
    };
    for (const std::string& fact : m_clues.Learn(m_scene.Progress(), m_scene.Moment(), m_readNow, looked))
    {
        DL_LOG_INFO("Stage", "a clue: %s", fact.c_str());
    }
    m_readNow.clear();
}

void TownSession::DrawTalk(const Frame& frame)
{
    constexpr float kNextFrom = 0.3f; // UNITS: seconds the whole line stands before the cap of E: until then E shows the rest of it. TUNE
    constexpr float kNextIn = 0.25f;  // UNITS: seconds. TUNE
    const talk::Line* line = m_talk.Shown();
    const std::size_t spoken = m_talk.Spoken(m_talks);
    m_wholeFor = spoken < text::Letters(line->text) ? 0.0f : m_wholeFor + frame.dt;
    const float next = std::clamp((m_wholeFor - kNextFrom) / kNextIn, 0.0f, 1.0f);
    DrawLine(line->speaker, line->face, line->text, m_talk.Alpha(), spoken, next, frame.useHeld);
}

void TownSession::DrawLine(const std::string& who, talk::Face face, const std::string& text, float alpha, std::size_t spoken, float next, bool nextDown)
{
    if (text != m_lineLogged)
    {
        m_lineLogged = text;
        DL_LOG_INFO("Stage", "said at %.1f by %s: %s", m_gpu.models.Time(), who.c_str(), text.c_str());
    }
    if (who == "nagi")
    {
        m_herFace = face;
    }
    m_gpu.cast.Say(who, face);
    const talk::Person* speaker = m_talks.FindPerson(who);
    const portraits::PortraitInfo* card = m_portraits.Find(who, face);
    subtitle::Layout layout = subtitle::Arrange(
        static_cast<float>(m_gpu.device->Width()), static_cast<float>(m_gpu.device->Height()),
        speaker != nullptr ? speaker->shown : std::string(), text, card != nullptr, m_menu.Chosen().largeLines);
    subtitle::CutTo(layout, spoken);
    // the portrait comes in after the words, softly, as someone begins to speak; while the same one goes on it stays
    constexpr float kCardIn = 0.45f; // UNITS: seconds. TUNE: 0.3 .. 0.7
    const float now = m_gpu.models.Time();
    if (who != m_cardOf || now < m_cardLast || now - m_cardLast > 0.25f)
    {
        m_cardOf = who;
        m_cardSince = now;
    }
    m_cardLast = now;
    std::string picture = card != nullptr && !card->file.empty() ? "data/portraits/" + card->file : std::string();
    if (!picture.empty())
    {
        // another figure of the traveller than the default one ([player] skin), and other clothes than those of the row of the
        // person's name (data/outfits.tsv), have portraits of their own in the folder of the figure's name
        const std::string figure = who == "nagi" ? std::filesystem::path(m_gpu.travellerWanted).stem().string() : m_gpu.cast.WornBy(who);
        const std::string own = "data/portraits/" + figure + "/" + card->file;
        picture = std::filesystem::exists(own) ? own : picture;
    }
    subtitle::Draw(*m_hud, layout, who, face, alpha, picture,
                   photofan::Ease(std::min((now - m_cardSince) / kCardIn, 1.0f)),
                   subtitle::PortraitLight(m_gpu.models.Target().light, m_endPeople == "darkroom"));
    subtitle::DrawNext(*m_hud, layout, pad::Say("E"), next * alpha, nextDown ? 1.0f : 0.0f);
}

} // namespace dl
