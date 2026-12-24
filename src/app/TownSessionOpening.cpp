// TownSessionOpening.cpp - TownSession (app/TownSession.h), the opening's beats 0 to 7 (docs/DESIGN.md 5.1): from the
// ferry at 19:30 to the road under the dark lighthouse at 22:00. The steps are rows of data/beats.tsv (`opening`), their
// places, shots and people rows of data/opening.tsv (scene/BeatPlaces.h); here is what each step does to the town.
// The two evenings: until the stair falls the props are those of the festival night, under the clear sky and then in the
//           light of the storm; the fall is the change to the props of the storm night, which the rest of the game has.
// Hand-over: the last step puts her on the lighthouse gallery at 23:30 and starts `gallery`, the same scene that a game
//           begins with when the opening is skipped, so both ways into the story are one from there on.
#include "app/TownSession.h"

#include "core/Log.h"
#include "render/Subtitle.h"
#include "scene/TownEffects.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kLightsSeconds = 7.0f; // UNITS: seconds from the first light of the island out to the last. TUNE: 4 .. 10
constexpr float kBoatsSeconds = 4.5f;  // UNITS: seconds from the crash until the last boat's light is gone. TUNE: 4 .. 5
constexpr float kWalkTold = 4.0f;      // UNITS: metres walked after which the keys are told no more
constexpr float kBoxLong = 0.34f;      // UNITS: metres: the tin box, as long, deep and high as tools/map/island/spec.py TIN_BOX
constexpr float kBoxDeep = 0.25f;
constexpr float kBoxHigh = 0.12f;

} // namespace

void TownSession::StartOpening()
{
    const beats::Sequence* opening = m_beats.Find("opening");
    if (opening == nullptr || !PutOn("quay"))
    {
        DL_LOG_ERROR("Main", "the opening has no table or no place to start at: the game starts on the gallery");
        m_gpu.models.GoTo(scene::SceneryOf(day::Moment::Night), 0.0f);
        StartGallery();
        return;
    }
    m_opening = true;
    m_boxShut = true;
    m_lampLit = true;               // until 22:00
    m_gone.assign(1, "stair_crowd"); // they come down with the storm
    m_gpu.models.GoTo(scene::kFestivalNight, 0.0f);
    m_beat.Start(*opening);
}

bool TownSession::PutOn(const char* stand)
{
    const beats::Standing* at = m_places.FindStand(stand);
    if (at != nullptr)
    {
        PutBody({at->feet, at->yaw, at->pitch});
    }
    return at != nullptr;
}

bool TownSession::DoOpening(const beats::Step& step)
{
    if (step.act == beats::Act::Shot)
    {
        const beats::Shot* shot = m_places.FindShot(step.arg);
        if (shot != nullptr)
        {
            m_shot.Start(LookAt(shot->eye, shot->at), shot->in, shot->hold, shot->out);
        }
        return shot != nullptr;
    }
    if (step.act != beats::Act::Props)
    {
        return false;
    }
    const std::size_t equals = step.arg.find('=');
    const std::string thing = step.arg.substr(0, equals);
    const std::string state = step.arg.substr(equals + 1);
    if (thing == "nagi")
    {
        return PutOn(state.c_str());
    }
    if (thing == "nagi_to")
    {
        // on her feet, turned to a place: the shot over it hides the turn, and the view comes back the way she has to go
        const beats::Standing* to = m_places.FindStand(state.c_str());
        if (to != nullptr)
        {
            const Vec3 feet = m_player.Feet();
            PutBody({feet, std::atan2(to->feet.x - feet.x, to->feet.z - feet.z), to->pitch});
        }
        return to != nullptr;
    }
    if (thing == "light" && state == "night")
    {
        m_lightsLeave = true; // out for good since 20:00, however soon she left the house (docs/DESIGN.md 6.11: no lamp burns in the storm)
        m_lightsOut = 1.0f;
        return m_gpu.models.GoTo({scene::kStateFestival, kLightNight}, 0.0f);
    }
    if (step.arg == "water=surge")
    {
        m_surgeFor = 0.0f;
        return true;
    }
    if (step.arg == "lighthouse=dark")
    {
        m_lampLit = false;
        return true;
    }
    if (step.arg == "boat_lights=on")
    {
        m_boats = Boats::Home;
        return true;
    }
    if (step.arg == "boat_lights=off")
    {
        m_boats = Boats::Strike;
        return true;
    }
    if (step.arg == "stair=collapsed")
    {
        m_surgeFor = -1.0f; // the storm's props have the water of their own, and what it left
        return m_gpu.models.GoTo(scene::SceneryOf(day::Moment::Night), 0.0f);
    }
    if (step.arg == "island_lights=off")
    {
        m_lightsLeave = true;
        return true;
    }
    if (step.arg == "tin_box=carried")
    {
        m_gone.push_back("tin_box");
        return true;
    }
    if (step.arg == "scene=gallery")
    {
        m_opening = false;
        m_boats = Boats::None;
        PutBody({m_town.spawn, m_town.spawnYaw, m_town.spawnPitch});
        DL_LOG_INFO("Stage", "the opening is over: the gallery at 23:30");
        StartGallery();
        return true;
    }
    for (const beats::Figure& f : m_places.Figures())
    {
        if (f.with == thing && state == "here")
        {
            m_gone.erase(std::remove(m_gone.begin(), m_gone.end(), thing), m_gone.end());
            return true;
        }
        if (f.with == thing)
        {
            m_gone.push_back(thing);
            return true;
        }
    }
    return false;
}

void TownSession::UpdateOpening(float dt)
{
    m_surgeFor = m_surgeFor < 0.0f || !m_opening ? -1.0f : m_surgeFor + dt;
    m_gpu.models.SetSurge(std::max(0.0f, m_surgeFor));
    if (!m_opening)
    {
        return;
    }
    if (m_lightsLeave)
    {
        m_lightsOut = std::min(1.0f, m_lightsOut + dt / kLightsSeconds);
        m_gpu.models.SetLightsOut(m_lightsOut);
    }
    if (m_boats == Boats::Strike)
    {
        m_boatsOut = std::min(1.0f, m_boatsOut + dt / kBoatsSeconds);
    }
    const Vec3 feet = m_player.Feet();
    if (m_beat.Locked())
    {
        m_freedAt = feet; // she is put somewhere, or stopped: the walk is counted from where it can begin
    }
    m_walkTold = m_walkTold || std::hypot(feet.x - m_freedAt.x, feet.z - m_freedAt.z) > kWalkTold;
}

int TownSession::AddOpening(scene::SceneObject* table, int count) const
{
    if (!m_opening)
    {
        return count;
    }
    const bool gone = std::find(m_gone.begin(), m_gone.end(), "tin_box") != m_gone.end();
    if (const beats::Standing* bed = m_places.FindStand("tin_box"); bed != nullptr && !gone && count < kDrawCapacity)
    {
        scene::SceneObject box{};
        box.shape = scene::ShapeKind::Cube;
        box.position[0] = bed->feet.x;
        box.position[1] = bed->feet.y + 0.5f * kBoxHigh;
        box.position[2] = bed->feet.z;
        box.scale[0] = kBoxLong;
        box.scale[1] = kBoxHigh;
        box.scale[2] = kBoxDeep;
        box.yaw = bed->yaw;
        box.colorSrgb[0] = 0.72f;
        box.colorSrgb[1] = 0.30f;
        box.colorSrgb[2] = 0.24f;
        box.states = scene::kFestival;
        table[count++] = box;
    }
    return count;
}

} // namespace dl
