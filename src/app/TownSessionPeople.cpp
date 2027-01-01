// TownSessionPeople.cpp - TownSession (app/TownSession.h): everybody but Nagi, as they stand in a frame. Where they stand is data
// (scene/Stands.h, the figures of scene/BeatPlaces.h) and what has happened; here it becomes one list, which the models (app/Cast.h)
// and the placeholders are drawn from.
#include "app/TownSession.h"

#include "render/Subtitle.h"
#include "scene/TownEffects.h"

#include <algorithm>
#include <cmath>

namespace dl
{

void TownSession::Watching(std::vector<cast::Placed>& people, std::size_t from) const
{
    const auto singer = std::find_if(people.begin() + static_cast<std::ptrdiff_t>(from), people.end(), [](const cast::Placed& p) { return p.name == "suzu"; });
    if (singer == people.end())
    {
        return;
    }
    const Vec3 at = singer->feet;
    for (std::size_t i = from; i < people.size(); ++i)
    {
        cast::WatchStage(people[i], at);
    }
}

bool TownSession::FathersLamp(Vec3& foot) const
{
    const day::Day& day = m_scene.Progress();
    if (!m_story || m_opening || m_scene.Moment() != day::Moment::Night || !day.Has("teru_light") || day.Has("sora"))
    {
        return false;
    }
    for (const stand::Stand* s : m_stands.There(day::Moment::Night, day))
    {
        if (s->person == "teru")
        {
            constexpr float kAhead = 0.35f; // UNITS: metres, before his feet and to his right
            constexpr float kAside = 0.45f;
            const float sine = std::sin(s->yaw);
            const float cosine = std::cos(s->yaw);
            foot = {s->feet.x + kAhead * sine + kAside * cosine, s->feet.y, s->feet.z + kAhead * cosine - kAside * sine};
            return true;
        }
    }
    return false;
}

void TownSession::AddStanding(day::Moment moment, const Vec3& seenFrom, std::vector<cast::Placed>& people) const
{
    const std::size_t from = people.size();
    for (const stand::Stand* s : m_stands.There(moment, m_scene.Progress()))
    {
        cast::Placed p{s->person, stand::BodyOf(*s), s->yaw, 0.0f, true, 1u << scene::SceneryOf(moment).state, s->idle};
        const bool low = s->idle == stand::Idle::Sit || s->idle == stand::Idle::Crouch;
        const bool talks = s->person == m_talk.With() && moment == m_scene.Moment();
        const bool turned = talks && (m_talk.Running() || m_talkView.Between() >= 0.01f); // the talk names them until the next one
        const bool keeps = low || m_gpu.cast.Uses(s->person, s->does); // a seat, or something in the hands, which would be gone at the first word
        p.does = keeps || !turned ? s->does : std::string{};           // who stands lets go of it for a word with her
        if (!low && talks)
        {
            const float toHer = std::atan2(seenFrom.x - p.feet.x, seenFrom.z - p.feet.z);
            p.yaw += m_talkView.Between() * std::remainder(toHer - p.yaw, 6.2831853f); // who stands turns to her while they talk
        }
        p.reads = m_fan.Showing() && talks;
        p.headTurn = stand::HeadTurn(p.feet, p.yaw, seenFrom);
        p.greets = moment != day::Moment::Night;
        m_gpu.cast.Clothe(p, day::MomentWord(moment), (s->negated ? "!" : "") + s->flag);
        people.push_back(p);
    }
    for (const auto& [round, now, lies, stays] : m_rounds.There(moment, m_scene.Progress()))
    {
        cast::Placed p{round->person, now.feet, now.yaw, 0.0f, true, 1u << scene::SceneryOf(moment).state};
        p.does = now.does;
        p.carries = now.carries;
        p.lies = lies.thing;
        p.lain = lies.feet;
        p.lainYaw = lies.yaw;
        p.laid = lies.share;
        p.left = now.walks ? now.left : -1.0f;
        p.headTurn = stand::HeadTurn(p.feet, p.yaw, seenFrom);
        p.greets = moment != day::Moment::Night;
        people.push_back(p);
    }
    Watching(people, from);
}

void TownSession::MeetRounds()
{
    m_met.clear();
    for (const auto& [round, now, lies, stays] : m_rounds.There(m_scene.Moment(), m_scene.Progress()))
    {
        if (stays)
        {
            m_met.push_back({round->person, round->moment, true, now.feet, now.yaw, stand::Idle::Stand, "", round->flag, round->negated});
        }
    }
}

std::vector<cast::Placed> TownSession::PeopleNow() const
{
    std::vector<cast::Placed> people;
    // a scene of the ending has people of its own, and in the picture from her eye there is nobody: it shows the place
    if ((m_ending.empty() || m_endPeople == kCalmPeople) && !m_fromEye)
    {
        if (m_sora.There())
        {
            people.push_back({"sora", m_sora.Feet(), m_sora.Yaw(), 0.0f, false, 1u << scene::SceneryOf(day::Moment::Noon).state, stand::Idle::Stand});
        }
        // the moments on the screen, each for its own states: during a ripple there are two. WHY not all three: the figures of one
        // model share a few seats (app/Cast.h kWorldSeats), and one of another moment would take the seat of one who is seen
        for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
        {
            const int state = scene::SceneryOf(moment).state;
            if (state == m_gpu.models.OnScreen().state || state == m_gpu.models.Target().state)
            {
                AddStanding(moment, m_player.Feet(), people);
            }
        }
    }
    const std::size_t opening = people.size(); // the figures of its group `audience` watch
    for (const beats::Figure& f : m_places.Figures())
    {
        if (m_opening && std::find(m_gone.begin(), m_gone.end(), f.with) == m_gone.end())
        {
            people.push_back({f.name, f.feet, f.yaw, stand::HeadTurn(f.feet, f.yaw, m_player.Feet()), true, scene::kFestival,
                              f.with == "audience" ? stand::Idle::Watch : f.with == "afloat" ? stand::Idle::Sit : f.idle});
            m_gpu.cast.Clothe(people.back(), "opening", f.with);
            people.back().does = f.with == "afloat" ? "boat" : f.does; // in the boats of the public: on the thwart, to the tune
            constexpr float kOneAfterAnother = 0.6f; // UNITS: seconds from the first who sees the surge to the last. TUNE: 0.3 .. 0.9
            const auto saw = m_startled.find(f.with);
            if (saw != m_startled.end() && m_surgeFor >= saw->second + kOneAfterAnother * cast::PhaseOf(f.name))
            {
                people.back().does = "brace";
                people.back().startled = true;
                people.back().looks = false;
            }
        }
    }
    for (std::size_t i = opening; i < people.size(); ++i) // on the stage and in the boats of the public the surge lifts them too
    {
        const auto boat = m_aboard.find({people[i].feet.x, people[i].feet.z});
        if (boat != m_aboard.end())
        {
            people[i].rides = true;
            people[i].boatX = boat->second->x;
            people[i].boatZ = boat->second->z;
        }
    }
    Watching(people, opening);
    for (cast::Placed& p : people)
    {
        p.glad = p.glad || p.does == "boat";
    }
    const std::size_t ending = people.size(); // what those do who listen to the song is in their row
    for (const beats::Figure& f : m_endPlaces.Figures())
    {
        if (!m_ending.empty() && f.with == m_endPeople)
        {
            // who stands before Nagi looks at her, as she does at them; on the gallery the two stand side by side and look into the lens
            const bool looks = FaceToFace(f);
            const float turn = looks ? stand::HeadTurn(f.feet, f.yaw, m_player.Feet()) : 0.0f;
            stand::Stand at;
            at.feet = f.feet;
            at.yaw = f.yaw;
            at.idle = f.idle;
            people.push_back({f.name, stand::BodyOf(at), f.yaw, turn, looks, ~0u, f.idle, false, f.with});
            people.back().does = f.does;
            m_gpu.cast.Clothe(people.back(), "ending", f.with);
        }
    }
    Watching(people, ending);
    return people;
}

void TownSession::StepRoundPeople(const Vec3& before, const Frame& frame)
{
    if (m_shove.Holding() || AtWork() || m_wayBack.Sinking() || m_gpu.models.Switching())
    {
        return; // her feet are not the player's
    }
    std::vector<Vec3> feet;
    for (const cast::Placed& p : PeopleNow())
    {
        if (p.name != "nagi" && (p.states & (1u << frame.solidState)) != 0)
        {
            feet.push_back(p.feet);
        }
    }
    m_gpu.left.AddFirm(frame.solidState, feet); // she goes round a cart as round a person
    const auto stands = [&](const Vec3& at)
    {
        constexpr float kBall = 0.3f; // UNITS: metres: a little less than her body, as she stands touching a wall
        float floor = 0.0f;
        bool open = m_moments.FloorAt(at.x, at.z, at.y + 0.5f, at.y - 0.5f, frame.solidState, floor);
        for (const float high : {0.8f, 1.4f}) // over what she steps up
        {
            Vec3 ball{at.x, at.y + high, at.z};
            open = open && m_moments.PushOut(ball, kBall, frame.solidState) <= 0.01f;
        }
        return open;
    };
    const Vec3 now = m_player.SolidFeet();
    const Vec3 at = m_bodies.Step(feet, before, now, frame.dt, stands);
    m_player.PushAside(at.x - now.x, at.z - now.z);
}

const beats::Figure* TownSession::FestivalPersonInReach(bool free) const
{
    if (!m_opening || !MayTalk(free))
    {
        return nullptr;
    }
    const Vec3 her = m_player.Feet();
    for (const beats::Figure& f : m_places.Figures())
    {
        const bool gone = std::find(m_gone.begin(), m_gone.end(), f.with) != m_gone.end();
        if (!gone && talk::InReach(f.feet, her) && m_picture.Holds({f.feet.x, f.feet.y + 1.2f, f.feet.z}) &&
            m_talks.Named(talk::kOpening + f.name) != nullptr)
        {
            return &f;
        }
    }
    return nullptr;
}

bool TownSession::FaceToFace(const beats::Figure& f) const
{
    const float x = f.feet.x - m_player.Feet().x;
    const float z = f.feet.z - m_player.Feet().z;
    const float away = std::sqrt(x * x + z * z);
    return !m_ending.empty() && f.with == m_endPeople && away > 0.0f && away < 2.5f &&
           x * std::sin(m_avatarYaw) + z * std::cos(m_avatarYaw) > 0.5f * away;
}

int TownSession::AddPlaceholders(const std::vector<cast::Placed>& people, scene::SceneObject* table, int count) const
{
    for (const cast::Placed& p : people)
    {
        if (!m_gpu.cast.Has(p.name))
        {
            const OverlayColor c = subtitle::PlaceholderColour(p.name, talk::Face::Neutral);
            count = town::AddPerson(p.feet, p.yaw + p.headTurn, cast::PlaceholderHeight(p), {c.r, c.g, c.b}, p.states, table, count,
                                    kDrawCapacity);
        }
    }
    return count;
}

} // namespace dl
