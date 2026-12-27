// TownSessionOpening.cpp - TownSession (app/TownSession.h), the opening's beats 0 to 7 (docs/DESIGN.md 5.1): the evening of the festival
// from the ferry at 19:30 to the boats on the reef, as Nagi remembers it after the first return from a photo. The steps are rows of
// data/beats.tsv (`opening`), their places, shots and people rows of data/opening.tsv (scene/BeatPlaces.h); here is what each step does to
// the town.
// Memory:   the Day stands still in the night meanwhile, and nothing is found or changed. She is put back where she stood, before the lantern
//           she hung (EndOpening). The flag kRemembered keeps it from coming again; a save whose names are copied is past it without the flag.
// The two evenings: until the stair falls the props are those of the festival night, under the clear sky and then in the
//           light of the storm; the fall is the change to the props of the storm night, which the rest of the game has.
#include "app/TownSession.h"

#include "core/Log.h"
#include "render/Subtitle.h"
#include "scene/NotebookPages.h"
#include "scene/TownEffects.h"

#include <algorithm>
#include <cmath>
#include <iterator>

namespace dl
{

namespace
{

constexpr char kRemembered[] = "remembered"; // a flag of the Day: the memory was seen
constexpr float kLightsSeconds = 6.0f; // UNITS: seconds from the first light of the island out to the last. TUNE: 4 .. 10
constexpr float kStormSeconds = 9.0f;  // UNITS: seconds from the first wind to the full storm. TUNE: 6 .. 15
constexpr float kBoatsSeconds = 4.5f;  // UNITS: seconds from the crash until the last boat's light is gone. TUNE: 4 .. 5
constexpr float kWalkTold = 4.0f;      // UNITS: metres walked after which the keys are told no more

/// One layer of the shut tin on the bed, all round its middle.
struct TinPart
{
    float middle;    // UNITS: metres over the bed
    float size[3];   // UNITS: metres: long, high, deep
    float colour[3]; // sRGB
};
// as the shut tin of the gallery (tools/map/island/parts/lighthouse.py tin_looks, lid; its size: spec.py TIN_BOX), from the bed up
constexpr TinPart kTin[] = {
    {0.0500f, {0.340f, 0.100f, 0.250f}, {0.62f, 0.25f, 0.21f}}, // the tin
    {0.0480f, {0.344f, 0.030f, 0.254f}, {0.88f, 0.82f, 0.68f}}, // its cream band
    {0.0940f, {0.358f, 0.008f, 0.268f}, {0.78f, 0.62f, 0.34f}}, // the brass rim under the lid
    {0.1060f, {0.352f, 0.028f, 0.262f}, {0.62f, 0.25f, 0.21f}}, // the lid
    {0.1210f, {0.290f, 0.004f, 0.200f}, {0.88f, 0.82f, 0.68f}}, // a cream line on it: this, and the red field on this
    {0.1225f, {0.274f, 0.004f, 0.184f}, {0.68f, 0.28f, 0.23f}},
    {0.1250f, {0.170f, 0.003f, 0.070f}, {0.90f, 0.88f, 0.80f}}, // the paper slip
};

} // namespace

bool TownSession::OpeningDue() const
{
    const day::Day& day = m_scene.Progress();
    return m_beats.Find("opening") != nullptr && !day.Has(kRemembered) && !day.Has(pages::kCopied);
}

void TownSession::StartOpening()
{
    m_rememberedAt = {m_player.Feet(), m_camera.Yaw(), m_camera.Pitch()};
    m_opening = true;
    m_boxShut = true; // that evening she had no camera
    m_gone.clear();
    for (const beats::Figure& f : m_places.Figures())
    {
        m_gone.push_back(f.with); // nobody is out in the night that beat 0 looks at
    }
    m_beat.Start(*m_beats.Find("opening"));
    DL_LOG_INFO("Stage", "the opening: the evening she remembers");
}

void TownSession::EndOpening()
{
    m_opening = false;
    m_boxShut = false;
    m_lampLit = false;
    m_boats = Boats::None;
    m_boatsOut = 0.0f;
    m_surgeFor = -1.0f;
    m_stormNear = 0.0f;
    m_stormRises = false;
    m_lightsLeave = false;
    m_lightsOut = 0.0f;
    m_gpu.models.SetLightsOut(0.0f);
    m_gpu.models.SetStormNear(0.0f);
    m_gpu.models.SetSurge(0.0f);
    m_gpu.models.SetSailLight(0.0f);
    m_sail = scene::Sail::Half;
    m_sound.Silence("song_quay");
    m_gpu.models.GoTo(scene::SceneryOf(day::Moment::Night), 0.0f);
    m_shot.HandBack();
    PutBody(m_rememberedAt);
    m_scene.Progress().Set(kRemembered);
    m_nightFlags.insert(kRemembered);
    if (const beats::Sequence* back = m_beats.Find(m_things.IsOpen("door lantern") ? "remembered_lit" : "remembered_dark"); back != nullptr)
    {
        m_beat.Start(*back);
    }
    DL_LOG_INFO("Stage", "the opening is over: the night goes on");
}

void TownSession::StartFestival()
{
    m_gpu.models.GoTo(scene::kFestivalNight, 0.0f);
    m_lampLit = true;                // until beat 6
    m_wetIn = {-1, -1};              // nobody is wet from the night before
    m_gone.assign({"afloat", "audience", "stair_crowd"}); // they come with the sail, and down with the storm
    m_stormNear = 0.0f;
    m_stormRises = false;
    m_lightsLeave = false;
    m_lightsOut = 0.0f;
    m_gpu.models.SetLightsOut(0.0f);
    m_sail = scene::Sail::Half;
    m_gpu.models.SetSailLight(0.0f);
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
            LookTo(LookAt(shot->eye, shot->at), shot->in, shot->hold, shot->out);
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
    if (step.arg == "light=festival")
    {
        StartFestival();
        return true;
    }
    if (step.arg == "light=storm_comes")
    {
        m_stormRises = true;
        return true;
    }
    if (thing == "light" && state == "night")
    {
        m_lightsLeave = true; // out for good, however fast she came down (docs/DESIGN.md 6.11: no lamp burns in the storm)
        m_lightsOut = 1.0f;
        m_stormNear = 0.0f; // the storm's own light from here on
        m_stormRises = false;
        return m_gpu.models.GoTo({scene::kStateFestival, kLightNight}, 0.0f);
    }
    if (thing == "sail") // the stage of the quay (docs/DESIGN.md 8.9)
    {
        m_sail = state == "up" ? scene::Sail::Up : state == "down" ? scene::Sail::Down : scene::Sail::Half;
        constexpr float kSailShare = 0.6f; // TUNE: 0.4 .. 1: warm and low, so the glowing sea stays the brightest once the island is dark; at 1 the singer bleaches before the cloth
        m_gpu.models.SetSailLight(m_sail == scene::Sail::Up ? kSailShare : 0.0f); // lit as it goes up, dark as the wave takes it
        return state == "up" || state == "half" || state == "down";
    }
    if (step.arg == "water=surge")
    {
        m_surgeFor = 0.0f;
        m_startled.clear();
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
    if (step.arg == "scene=night")
    {
        EndOpening();
        return true;
    }
    for (const beats::Figure& f : m_places.Figures())
    {
        if (f.with == thing && state == "here")
        {
            m_gone.erase(std::remove(m_gone.begin(), m_gone.end(), thing), m_gone.end());
            return true;
        }
        if (f.with == thing && state == "brace")
        {
            m_startled[thing] = m_surgeFor;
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
    // WHY slower until it breaks over the stage: at its own pace it was there and gone before it was understood (three reviews of the whole game)
    constexpr float kHeld = 0.55f; // TUNE: 0.4 .. 1
    const bool held = std::find(m_gone.begin(), m_gone.end(), "audience") == m_gone.end();
    m_surgeFor = m_surgeFor < 0.0f || !m_opening ? -1.0f : m_surgeFor + (held ? kHeld : 1.0f) * dt;
    m_gpu.models.SetSurge(std::max(0.0f, m_surgeFor));
    m_gpu.models.SetStormNear(m_stormNear);
    if (!m_opening)
    {
        return;
    }
    if (m_lightsLeave)
    {
        m_lightsOut = std::min(1.0f, m_lightsOut + dt / kLightsSeconds);
        m_gpu.models.SetLightsOut(m_lightsOut);
    }
    if (m_stormRises)
    {
        m_stormNear = std::min(1.0f, m_stormNear + dt / kStormSeconds);
    }
    if (m_boats == Boats::Strike)
    {
        m_boatsOut = std::min(1.0f, m_boatsOut + dt / kBoatsSeconds);
    }
}

void TownSession::TellToWalk()
{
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
    if (const beats::Standing* bed = m_places.FindStand("tin_box"); bed != nullptr && !gone && count + static_cast<int>(std::size(kTin)) <= kDrawCapacity)
    {
        for (const TinPart& part : kTin)
        {
            scene::SceneObject box{};
            box.shape = scene::ShapeKind::Cube;
            box.position[0] = bed->feet.x;
            box.position[1] = bed->feet.y + part.middle;
            box.position[2] = bed->feet.z;
            box.scale[0] = part.size[0];
            box.scale[1] = part.size[1];
            box.scale[2] = part.size[2];
            box.yaw = bed->yaw;
            std::copy(std::begin(part.colour), std::end(part.colour), box.colorSrgb);
            box.states = scene::kFestival;
            table[count++] = box;
        }
    }
    return count;
}

} // namespace dl
