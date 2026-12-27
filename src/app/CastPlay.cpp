// CastPlay.cpp - what a person plays (app/CastPlay.h).
#include "app/CastPlay.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kLoopSeconds = 0.30f; // UNITS: seconds from one loop to the next. TUNE: 0.2 .. 0.5
constexpr float kLetGo = 0.50f;       // UNITS: seconds from an act back to the loop when Nagi comes. TUNE: 0.3 .. 0.7
constexpr float kBeside = 0.29f;      // of a walk's cycle: the lifted foot passes the one that stands
constexpr float kGreets = 6.0f;       // UNITS: metres: this near she is greeted. WHY over stand::kTurnsNone: the heads turn to her after it. TUNE: 5 .. 7
constexpr float kAway = 14.0f;        // UNITS: metres: farther off she has been away, and is greeted again
constexpr float kIntoGreeting = 0.45f; // UNITS: seconds from the loop into the greeting: she walks on meanwhile
constexpr float kIntoAct = 0.80f;     // UNITS: seconds from the loop into an act: the weight may be on the other leg. TUNE: 0.5 .. 1

/// UNITS: seconds of one round of a loop, whose last frame runs on into its first.
float LoopSeconds(const SkinClip& loop)
{
    return static_cast<float>(std::max(loop.frames, 1)) / loop.fps;
}

const SkinClip* Named(const std::vector<SkinClip>& clips, const std::string& name)
{
    const auto at = std::find_if(clips.begin(), clips.end(), [&](const SkinClip& c) { return c.name == name; });
    return at != clips.end() ? &*at : nullptr;
}

} // namespace

void CastPlay::Playing::MoveOn(float metres, float left, float dt)
{
    if (loop == nullptr)
    {
        return;
    }
    if (act != nullptr)
    {
        actSeconds += dt;
        const float over = actSeconds - static_cast<float>(act->frames - 1) / act->fps;
        if (over >= 0.0f)
        {
            act = nullptr;
            cycle = over / LoopSeconds(*loop); // back in the loop at its start
        }
        return;
    }
    if (loop->loopMetres > 0.0f && left >= 0.0f)
    {
        cycle = kBeside - left / loop->loopMetres; // counted back from the end of the way: every way ends with the feet side by side
    }
    else
    {
        cycle += loop->loopMetres > 0.0f ? metres / loop->loopMetres : dt / LoopSeconds(*loop);
    }
    cycle -= std::floor(cycle);
}

ClipPose CastPlay::Playing::Pose(std::size_t joints) const
{
    if (!held.turns.empty())
    {
        return held;
    }
    return act != nullptr ? SampleClipAt(*act, actSeconds * act->fps, joints) : SampleClip(*loop, cycle, joints);
}

void CastPlay::Start(const std::string& name, std::size_t joints)
{
    *this = CastPlay{};
    m_name = name;
    m_joints = joints;
    m_clock = cast::ActClock(name);
}

void CastPlay::Loop(const SkinClip* loop, bool work)
{
    if (loop == m_plays.now.loop)
    {
        return;
    }
    const bool first = work || (loop != nullptr && loop->loopMetres > 0.0f);
    Change({loop, first ? 0.0f : cast::PhaseOf(m_name)}, kLoopSeconds);
    m_owed.clear();
    m_withCompany = false;
}

void CastPlay::Owe(const std::string& act, float seconds)
{
    m_owed = act;
    m_owedIn = seconds;
    m_withCompany = act[0] == '_';
}

void CastPlay::LetOff()
{
    if (m_withCompany && !m_owed.empty())
    {
        m_owed.clear();
        m_withCompany = false;
    }
}

bool CastPlay::CanAnswer(const std::vector<SkinClip>& clips) const
{
    return Free() && Named(clips, Now()->name + "_answer") != nullptr;
}

void CastPlay::Change(const Playing& next, float seconds)
{
    if (m_plays.Mixes() && Now() != nullptr)
    {
        m_plays.now.held = Pose();
    }
    m_plays.Start(next);
    m_seconds = seconds;
}

void CastPlay::Begin(const SkinClip& act)
{
    Change({Now(), 0.0f, &act}, kIntoAct);
}

const SkinClip* CastPlay::OwnAct(const std::vector<SkinClip>& clips, const std::string& of)
{
    int acts = 0;
    while (Named(clips, of + "_" + std::to_string(acts + 1)) != nullptr)
    {
        ++acts;
    }
    return acts > 0 ? Named(clips, of + "_" + std::to_string(m_clock.Next(acts))) : nullptr;
}

bool CastPlay::Greets() const
{
    return Acts() && m_plays.now.act->name.ends_with("_greet");
}

bool CastPlay::Meets(const Around& around)
{
    m_met = m_met && around.nagi < kAway;
    if (m_met || !around.faces || around.nagi > kGreets)
    {
        return false;
    }
    m_met = true;
    return true;
}

CastPlay::Begun CastPlay::LetGo()
{
    const bool between = m_withCompany;
    m_owed.clear();
    m_withCompany = false;
    if (Acts())
    {
        Change({Now(), m_plays.Mixes() ? m_plays.before.cycle : 0.0f}, kLetGo); // one that had only begun: to where the loop was
    }
    return between ? Begun::LetGo : Begun::Nothing;
}

void CastPlay::Pay(const std::vector<SkinClip>& clips, float dt)
{
    m_owedIn -= dt;
    if (m_owedIn > 0.0f || Acts() || m_plays.Mixes())
    {
        return;
    }
    const SkinClip* const act = Named(clips, m_owed[0] == '_' ? Now()->name + m_owed : m_owed);
    m_owed.clear();
    if (act != nullptr)
    {
        Begin(*act);
    }
}

CastPlay::Begun CastPlay::MoveOn(const std::vector<SkinClip>& clips, const Around& around, float metres, float dt)
{
    if (Now() == nullptr)
    {
        return Begun::Nothing;
    }
    m_plays.now.MoveOn(metres, around.left, dt);
    if (m_plays.Mixes())
    {
        m_plays.before.MoveOn(metres, -1.0f, dt);
        m_plays.MoveOn(dt, m_seconds);
    }
    if (Greets())
    {
        return Begun::Nothing; // it is for her
    }
    const SkinClip* const greeting = Named(clips, Now()->name + "_greet");
    if (greeting != nullptr && Meets(around))
    {
        const Begun over = LetGo();
        Change({Now(), 0.0f, greeting}, kIntoGreeting);
        return over;
    }
    if (around.busy)
    {
        return LetGo();
    }
    if (!m_owed.empty())
    {
        Pay(clips, dt);
        return Begun::Nothing;
    }
    if (Acts() || m_plays.Mixes())
    {
        return Begun::Nothing;
    }
    m_withCompany = false;
    if (Now()->loopMetres > 0.0f || !m_clock.Due(dt, around.rest))
    {
        return Begun::Nothing;
    }
    m_askNext = !m_askNext;
    const SkinClip* const ask = around.company ? Named(clips, Now()->name + "_ask") : nullptr;
    if (m_askNext && ask != nullptr)
    {
        Begin(*ask);
        m_withCompany = true;
        return Begun::Ask;
    }
    const SkinClip* const act = OwnAct(clips, around.listens ? "listen" : Now()->name);
    if (act == nullptr)
    {
        return Begun::Nothing;
    }
    Begin(*act);
    return around.listens ? Begun::Listen : Begun::Nothing;
}

ClipPose CastPlay::Pose() const
{
    const ClipPose pose = m_plays.now.Pose(m_joints);
    return m_plays.Mixes() ? BlendPoses(m_plays.before.Pose(m_joints), pose, m_plays.Share()) : pose;
}

} // namespace dl
