#include "app/TownSession.h"

#include "app/AppConfig.h"
#include "app/Input.h"
#include "core/Log.h"
#include "core/Text.h"
#include "render/GpuDebug.h"
#include "render/Hud.h"
#include "render/Image.h"
#include "render/Projection.h"
#include "scene/FollowCamera.h"
#include "scene/Lamps.h"
#include "scene/Prompts.h"
#include "scene/TownEffects.h"
#include "scene/TownPlayer.h"
#include "scene/Words.h"

#include <DirectXMath.h>
#include <dwmapi.h>

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace dl
{

namespace
{

constexpr double kShotStepSeconds = 1.0 / 60.0; // UNITS: seconds; --shot advances every frame by this (SetShot)
constexpr int kMaxRecoveries = 5;                   // after this many lost devices in one run the program gives up
constexpr float kDefaultMouseSensitivity = 0.0022f; // UNITS: radians per count of the mouse. TUNE: [mouse] sensitivity
constexpr float kDefaultLandDip =
    // UNITS: metres of dip per metre of the fall (the highest point of the flight to the floor). TUNE: [camera]
    // land_dip, 0 = off
    0.035f;
constexpr float kDefaultLandDipMax = 0.15f; // UNITS: metres, the deepest dip. TUNE: [camera] land_dip_max
constexpr float kDefaultBodyRadius =
    0.35f;                              // UNITS: metres, the ball of the camera. TUNE: [collision] radius, 0.05 .. 1
constexpr float kLandDipReturn = 14.0f; // UNITS: 1 / seconds; the eye comes back up in about 0.2 s
constexpr float kWordsSeconds = 7.0f;   // UNITS: seconds a line read or heard stays on the screen (the last second fades)
constexpr float kSwitchOfferSeconds =
    8.0f; // UNITS: seconds of walking before TAB is offered to a player who has not switched
constexpr float kMapOfferSeconds =
    40.0f; // UNITS: seconds of walking before M is offered to a player who has not opened the map
constexpr float kMarkerHeight = 16.0f; // UNITS: metres: a marker stands in the world as a column of light this tall
constexpr float kMapPanSpeed = 50.0f;  // UNITS: metres per second at zoom 1 (slower when zoomed in)
constexpr float kMapZoomStep = 1.25f;  // one press of + or - (or a click on its button)
constexpr float kMarkerGrab = 10.0f; // UNITS: pixels: a marker this close to the pointer is the one that is taken away
constexpr const char* kLightViewNames[Models::kDebugViewCount] = {"full",  "no shadow", "no lamps", "shadow",
                                                                  "lamps", "plain"}; // key L: what the picture shows
static_assert(kFarPlane <= town::kViewDistance,
              "scene/TownEffects.h kViewDistance must reach the far plane: the sea is sized by it");

std::int64_t Counter()
{
    LARGE_INTEGER value{};
    QueryPerformanceCounter(&value);
    return value.QuadPart;
}

std::int64_t CounterFrequency()
{
    LARGE_INTEGER value{};
    QueryPerformanceFrequency(&value);
    return value.QuadPart;
}

/// The follow camera's numbers from [camera] (docs/DESIGN.md 3.7), each kept in a range that still frames the figure.
follow::Settings FollowSettingsFrom(const Config& config)
{
    follow::Settings s;
    s.distance = std::clamp(config.GetFloat("camera", "orbit_distance", s.distance), 2.0f, 6.0f);
    s.fovDeg = std::clamp(config.GetFloat("camera", "fov_deg", s.fovDeg), kMinFovYDegrees, kMaxFovYDegrees);
    s.pivotDrop = std::clamp(config.GetFloat("camera", "pivot_drop", s.pivotDrop), 0.0f, 0.6f);
    s.headBelow = std::clamp(config.GetFloat("camera", "head_below", s.headBelow), -0.2f, 0.2f);
    s.pulledFovDeg =
        std::clamp(config.GetFloat("camera", "pulled_fov_deg", s.pulledFovDeg), kMinFovYDegrees, kMaxFovYDegrees);
    s.pulledRise = std::clamp(config.GetFloat("camera", "pulled_rise", s.pulledRise), 0.0f, 1.2f);
    s.pullEase = std::clamp(config.GetFloat("camera", "pull_ease", s.pullEase), 0.5f, 30.0f);
    s.pitchMin = std::clamp(config.GetFloat("camera", "pitch_min", s.pitchMin), -1.5f, 0.0f);
    s.pitchMax = std::clamp(config.GetFloat("camera", "pitch_max", s.pitchMax), 0.0f, 1.5f);
    return s;
}

/// True when the body fits in `layer` of the town (with the circle of the lantern): none of its three balls overlaps a
/// surface (a hair less than its radius, so that standing on a floor fits) and its feet are not under the water of that
/// layer.
bool FitsInTown(const Player& player, const town::Moments& moments, const town::TownData& town, int layer)
{
    const float r = player.GetSettings().radius;
    for (int i = 0; i < 3; ++i)
    {
        Vec3 c = player.Ball(i);
        if (moments.PushOut(c, r - 0.03f, layer) > 0.005f)
        {
            return false;
        }
    }
    return !town.Submerged(player.Feet(), layer, moments.GetCircle());
}

/// E with a big thing (docs/DESIGN.md 3.10): with one in the hands, it is put on the free slot within reach; with empty
/// hands and a big thing within reach in A, the lantern is set down first (a big thing takes both hands) and the thing is
/// taken. True when E was spent here. After a put or a take the things that come after a big thing (the diary of P3)
/// are told whether it stands in B.
bool HandleCarry(town::Carry& carry, town::Things& things, town::Lantern& lantern, town::Moments& moments,
                 town::Moments& plain, const Player& player, const Camera& camera, int solidLayer, std::string& words,
                 float& wordsLeft)
{
    const auto tell = [&]() {
        carry.Tell(things);
        things.ApplyTo(moments);
        things.ApplyTo(plain);
    };
    using CR = town::Carry::Result;
    const Vec3 feet = player.Feet();
    if (carry.Carrying())
    {
        const Vec3 balls[3] = {player.Ball(0), player.Ball(1), player.Ball(2)};
        const CR r = carry.Put(feet, player.Grounded(), solidLayer, balls, 3, player.GetSettings().radius, moments);
        if (r == CR::Put)
        {
            carry.ApplyTo(plain);
            tell();
            DL_LOG_INFO("Stage", "a big thing put on a slot");
        }
        else if (r == CR::Refused)
        {
            DL_LOG_INFO("Stage", "a big thing not put down: it would be where the body is");
        }
        else
        {
            words = dl::words::kNoPlace;
            wordsLeft = kWordsSeconds;
        }
        return true; // with the hands full, E does nothing else
    }
    if (carry.TakeInReach(feet) < 0 || solidLayer != 0 || !player.Grounded())
    {
        return false;
    }
    if (lantern.Carried())
    {
        const town::Lantern::Result put =
            lantern.Use(feet, player.Grounded(), camera.Forward(), solidLayer, player.GetSettings().radius, moments);
        if (put != town::Lantern::Result::Put)
        {
            DL_LOG_INFO("Stage", "a big thing not taken: no floor to set the lantern on");
            return true;
        }
    }
    if (carry.Take(feet, player.Grounded(), solidLayer, moments) == CR::Taken)
    {
        carry.ApplyTo(plain);
        tell();
        DL_LOG_INFO("Stage", "a big thing taken into both hands; the lantern is set down");
    }
    return true;
}

/// What E does when it is pressed on the ground: a thing of the past within reach first (it opens, is taken or given in A
/// only, the causal rule; its trace comes up in B; a mark is read in either moment), otherwise the lantern (called back
/// from afar, set down ahead in A, or taken up). Every outcome goes to the log; a refusal never changes the state. The line
/// of the thing goes to `words`, and what a mark says is written in the notebook under its question. `recall`: E calls
/// the lantern back from afar (`[lantern] recall`; off by default, so that a lantern left behind is walked back to).
void HandleUse(const town::TownData& town, town::Things& things, town::Traces& traces, town::Lantern& lantern,
               town::Moments& moments, town::Moments& plain, const Player& player, const Camera& camera, int solidLayer,
               town::Notebook& notebook, std::string& words, float& wordsLeft, bool recall, town::Carry& carry)
{
    bool used = false;
    const int which = things.Reachable(player.Feet(), solidLayer, moments.GetCircle());
    // with a big thing in the hands only a mark is read; everything else is the big thing's
    const bool reading = which >= 0 && town.things[static_cast<std::size_t>(which)].verb == town::Verb::Read;
    if (carry.Carrying() && !reading)
    {
        HandleCarry(carry, things, lantern, moments, plain, player, camera, solidLayer, words, wordsLeft);
        return;
    }
    if (which >= 0)
    {
        using TR = town::Things::Result;
        const Vec3 balls[3] = {player.Ball(0), player.Ball(1), player.Ball(2)};
        const town::ThingDef& def = town.things[static_cast<std::size_t>(which)];
        const char* name = def.name.c_str();
        const TR result = things.Use(player.Feet(), balls, 3, player.GetSettings().radius, solidLayer, moments, traces);
        if (!things.Text().empty())
        {
            words = things.Text();
            wordsLeft = kWordsSeconds;
        }
        switch (result)
        {
        case TR::Opened:
            things.ApplyTo(plain);
            used = true;
            DL_LOG_INFO("Stage", "%s: done in the past", name);
            break;
        case TR::Taken:
            things.ApplyTo(plain);
            used = true;
            DL_LOG_INFO("Stage", "%s: taken (%s)", name, things.Held().c_str());
            break;
        case TR::Given:
            things.ApplyTo(plain);
            used = true;
            DL_LOG_INFO("Stage", "%s: given, and it is done in the past", name);
            break;
        case TR::NeedsItem:
            used = true;
            DL_LOG_INFO("Stage", "%s: refused (he wants something else; nothing is lost)", name);
            break;
        case TR::HandsFull:
            used = true;
            DL_LOG_INFO("Stage", "%s: the hands are full", name);
            break;
        case TR::Read:
            used = true;
            DL_LOG_INFO("Stage", "%s: read", name);
            if (notebook.Add(def.item, words))
            {
                DL_LOG_INFO("Stage", "the notebook has a new line under %s", def.item.c_str());
            }
            break;
        case TR::OnlyInPast:
            used = true;
            DL_LOG_INFO("Stage", "%s: nothing done in the present changes it", name);
            break;
        case TR::Refused:
            used = true;
            DL_LOG_INFO("Stage", "%s not opened: it would close on the body", name);
            break;
        case TR::AlreadyOpen:
        case TR::Grip: // a thing to push is gripped by Shoving, before E gets here
        case TR::Nothing:
            break;
        }
    }
    if (used)
    {
        return;
    }
    // a big thing in reach (unless the lantern lies in reach: then E takes the lantern up first)
    if (!(!lantern.Carried() && lantern.InReach(player.Feet())) &&
        HandleCarry(carry, things, lantern, moments, plain, player, camera, solidLayer, words, wordsLeft))
    {
        return;
    }
    // the lantern: E sets it down ahead in A, or takes it up within reach (refused when that would leave the body in
    // something or without its floor)
    if (recall && lantern.Far(player.Feet()))
    {
        const auto r =
            lantern.Recall(player.Feet(), player.Grounded(), solidLayer, player.GetSettings().radius, moments);
        DL_LOG_INFO("Stage", "%s",
                    r == town::Lantern::Result::Taken ? "the lantern called back"
                                                      : "the lantern not called back: the body stands on its circle");
        return;
    }
    using LR = town::Lantern::Result;
    switch (lantern.Use(player.Feet(), player.Grounded(), camera.Forward(), solidLayer, player.GetSettings().radius,
                        moments))
    {
    case LR::Put:
        DL_LOG_INFO("Stage", "lantern set down at %.1f %.1f %.1f: a circle of the past",
                    static_cast<double>(lantern.At().x), static_cast<double>(lantern.At().y),
                    static_cast<double>(lantern.At().z));
        break;
    case LR::Taken:
        DL_LOG_INFO("Stage", "lantern taken up");
        break;
    case LR::OnlyInPast:
        DL_LOG_INFO("Stage", "the lantern is set down in the past only");
        break;
    case LR::NoFloor:
        DL_LOG_INFO("Stage", "no floor of the past to set the lantern on");
        break;
    case LR::RefusedTake:
        DL_LOG_INFO("Stage", "lantern not taken: the body stands on what it keeps");
        break;
    case LR::Nothing:
        break;
    }
}

/// The prompt that says what E does to a thing of the town.
prompt::Kind PromptOfVerb(town::Verb verb)
{
    switch (verb)
    {
    case town::Verb::Open:
        return prompt::Kind::Open;
    case town::Verb::Push:
        return prompt::Kind::Push;
    case town::Verb::Take:
        return prompt::Kind::Take;
    case town::Verb::Give:
        return prompt::Kind::Give;
    case town::Verb::Read:
        return prompt::Kind::Read;
    }
    return prompt::Kind::Count;
}

/// The prompt of the town: the state of the game read into scene/Prompts.h. `active`: the body walks and is not
/// sinking. `layer`: the moment on the screen (0 = A). `offerSwitch`: the player has not used TAB yet. `offerMap`: nor
/// opened the map. `recall`: the reminder to call a far lantern back is offered (`[lantern] recall`).
prompt::Shown ChoosePrompt(const town::TownData& town, const town::Things& things, const town::Lantern& lantern,
                           const Player& player, const town::Moments& moments, int layer, bool active,
                           bool offerSwitch, bool offerMap, bool recall, const town::Carry& carry, bool gripping)
{
    prompt::Input in;
    in.active = active;
    in.layer = layer;
    in.gripping = gripping;
    const int handle = things.Reachable(player.Feet(), layer, moments.GetCircle());
    // a thing to push is gripped again on its goal too: it can be pulled off it
    if (handle >= 0 && (!things.Open(static_cast<std::size_t>(handle)) || things.IsPush(static_cast<std::size_t>(handle))))
    {
        in.thing = PromptOfVerb(town.things[static_cast<std::size_t>(handle)].verb);
    }
    in.lanternFar = recall && lantern.Far(player.Feet());
    in.lanternInReach = lantern.InReach(player.Feet());
    in.lanternCarried = lantern.Carried();
    in.grounded = player.Grounded();
    in.offerSwitch = offerSwitch;
    in.offerMap = offerMap;
    in.carrying = carry.Carrying();
    in.carryInReach = !in.carrying && carry.TakeInReach(player.Feet()) >= 0;
    in.placeInReach = carry.SlotInReach(player.Feet()) >= 0;
    prompt::Shown shown = prompt::Choose(in);
    if (in.thing != prompt::Kind::Count && shown.kind == in.thing)
    {
        shown.label = town.things[static_cast<std::size_t>(handle)].label.c_str(); // the thing is named over its key
    }
    return shown;
}

} // namespace

TownSession::TownSession(Window& window, Gpu& gpu, Config& config, Camera& camera, int adapter,
                         const town::TownData& town)
    : m_window(window), m_gpu(gpu), m_config(config), m_camera(camera), m_adapter(adapter), m_town(town),
      m_meshes{town.BuildMesh(0), town.BuildMesh(1)}, m_moments(&m_meshes[0], &m_meshes[1]),
      m_plain(&m_meshes[0], &m_meshes[1]), m_hud(std::make_unique<OverlayBatch>())
{
    DL_LOG_INFO("Main", "town solid: %d triangles in A, %d in B", m_meshes[0].TriangleCount(),
                m_meshes[1].TriangleCount());
    ApplyPlayerConfig(m_config, m_player);
    // the language of the screen (core/Text.h): Japanese unless [text] language is en; a table that does not load leaves
    // the screen in English, said in the log
    {
        const bool japanese = m_config.GetString("text", "language", "ja") != "en";
        std::string error;
        const bool loaded = japanese && text::Lines().Load("data/text_ja.tsv", error);
        if (japanese && !loaded)
        {
            DL_LOG_WARN("Main", "%s: the screen stays in English", error.c_str());
        }
        text::Lines().Use(loaded);
        OverlayBatch::SetFace(loaded ? Face::Dot12 : Face::Small);
        DL_LOG_INFO("Main", "text: %s (%zu lines of Japanese)", loaded ? "Japanese" : "English", text::Lines().Rows().size());
    }
    m_moments.SetGrips(&m_town.grips); // the marked ledges that a jump catches (scene/Player.h Grip)
    m_plain.SetGrips(&m_town.grips);
    m_things.Init(m_town);
    m_things.ApplyTo(m_moments);
    m_things.ApplyTo(m_plain);
    m_carry.Init(m_town);
    m_carry.ApplyTo(m_moments);
    m_carry.ApplyTo(m_plain);
    m_carry.Tell(m_things); // what stands in B at the start decides which things that come after a big thing are there
    m_things.ApplyTo(m_moments);
    m_things.ApplyTo(m_plain);
    m_guidance.Init(m_town, ReadGuidanceSettings(m_config));
    for (std::size_t k = 0; k < m_town.things.size(); ++k)
    {
        m_endingThing = m_town.things[k].name == town::kFirstEnding ? static_cast<int>(k) : m_endingThing;
    }
    m_townLamps = town::TownLamps(m_town);
    m_memory.Init(m_town.plan, ReadMapRevealRadius(m_config));
    m_notebook.Open("Q1"); // the pictures of the first frame: the wreck of the Alba outside the sea gate, the dark lighthouse
    m_notebook.Open("Q4");
    // the first minute (docs/DESIGN.md 10.6): the boatman's line is heard, and the first page writes itself. Heard, it is
    // read, so the embers never lead to the man who stands beside the body.
    const int heard = m_things.Hear(town::kFirstVoice);
    if (heard >= 0)
    {
        m_words = m_things.Text();
        m_wordsLeft = kWordsSeconds;
        m_notebook.Add(m_town.things[static_cast<std::size_t>(heard)].item, m_words);
    }
    else
    {
        DL_LOG_WARN("Main", "the town file has no %s: the first minute is silent", town::kFirstVoice);
    }
    m_player.SetTown(&m_moments);
    m_player.SetSpawn(m_town.spawn);
    m_player.Respawn();
    m_memory.Update(m_town, m_player.Feet());
    // the first frame: where the town file says (docs/DESIGN.md 10.6)
    const bool third = m_config.GetBool("player", "third_person", true);
    m_camera.SetPose(m_player.Eye(), m_town.spawnYaw, third ? m_town.spawnPitch : 0.0f);
    if (m_town.startLayer == 1)
    {
        m_gpu.models
            .ToggleLayer(); // the game opens in the present (docs/DESIGN.md 1): the first ripple goes from A to B
    }
    m_safe = m_town.spawn;
    m_eyeFollow.Reset(m_player.Eye().y);
    m_avatarYaw = m_town.spawnYaw;
    m_collide = m_config.GetBool("collision", "enabled", true);
    m_walk = m_config.GetBool("player", "walk", true);
    m_wasWalking = m_walk && m_collide;
    m_frequency = CounterFrequency();
    m_last = Counter();
}

int TownSession::Run()
{
    while (m_window.PumpMessages())
    {
        Frame frame;
        frame.focused = GetForegroundWindow() == m_window.Handle();
        const bool resetTest = (m_resetKeyAllowed || m_config.GetBool("debug", "device_reset_key", false)) &&
                               input::PressedOnce(VK_F9, m_deviceResetDown, frame.focused);
        if (m_gpu.device->Lost() || resetTest)
        {
            if (!RecoverDevice(resetTest))
            {
                return 1;
            }
            continue;
        }
        if (m_window.ConsumeReloadKey())
        {
            ReloadConfig();
        }
        if (m_window.ConsumeResized())
        {
            // a failed resize leaves no back buffer to draw into: the GPU objects are made again at the new size
            if (!m_gpu.device->Resize(m_window.Width(), m_window.Height()))
            {
                if (!RecoverDevice(false))
                {
                    return 1;
                }
                continue;
            }
        }
        if (m_window.IsMinimized())
        {
            Sleep(50);
            continue;
        }
        frame.seconds = NextFrameSeconds();
        if (!m_shotPath.empty())
        {
            frame.seconds = kShotStepSeconds; // the same time in every run (SetShot)
        }
        frame.dt = static_cast<float>(frame.seconds);

        if (!m_mapOpen && !m_bookOpen)
        {
            LookWithMouse();
        }
        ReadKeys(frame);
        MapKeys(frame);
        BookKeys(frame);
        if (m_mapOpen || m_bookOpen)
        {
            m_gpu.models.Update(0.0f); // the game stands still behind the paper
            frame.solidLayer = m_gpu.models.CollisionLayer();
        }
        else
        {
            SwitchMoment(frame);
            PlayEnding(frame);
            UpdateCamera(frame);
            m_gpu.models.Update(frame.dt);
            frame.solidLayer = m_guard.Refusing() ? m_guard.HeldLayer() : m_gpu.models.CollisionLayer();
            frame.feetBeforeMove = m_player.Feet();
            if (frame.walking)
            {
                MoveBody(frame);
            }
            else if (m_collide)
            {
                PushFlyingCamera(frame);
            }
            m_respawn.since += frame.dt;
            m_wordsLeft = std::max(0.0f, m_wordsLeft - frame.dt);
            m_traces.Update(frame.dt);
            m_clock += frame.dt;
            UpdateGuidance(frame);
        }
        BuildDrawTable(frame);
        Render(frame);
        UpdateTitle(frame);
        if (!m_shotPath.empty() && m_frameIndex > m_shotFrames)
        {
            return 0; // the shot is written (Render): the session ends
        }
        if (m_measureSeconds > 0.0 && (m_measured += frame.seconds) >= m_measureSeconds)
        {
            return 0; // --perf: the view has settled (main.cpp reads the timer)
        }
    }
    return 0;
}

void TownSession::SetMeasure(double seconds)
{
    m_measureSeconds = std::max(0.5, seconds);
}

void TownSession::SetDone(const std::string& name)
{
    if (m_things.Force(name, m_moments, m_traces) < 0)
    {
        DL_LOG_WARN("Main", "--done: the town has no thing %s to do", name.c_str());
        return;
    }
    m_things.ApplyTo(m_plain);
    DL_LOG_INFO("Main", "--done: %s is done in the past", name.c_str());
}

/// The ending of the first question (docs/DESIGN.md 8.2): a moment after the sea gate is opened (the lock keeper's line
/// is read in A), the world turns to B by itself, the one switch the lantern does not give (as the sweep of the ending of
/// the game, 5.4), and the camera frames the gate open, the Alba at her berth and the lit windows of his hut
/// (town::kFirstEndingShot), then hands the view back. Walking is never taken away; a turn of the mouse ends the shot.
void TownSession::PlayEnding(const Frame& frame)
{
    if (m_ended || m_endingThing < 0)
    {
        return;
    }
    if (m_endingWait < 0.0f)
    {
        if (m_things.Open(static_cast<std::size_t>(m_endingThing)))
        {
            m_endingWait = std::clamp(m_config.GetFloat("camera", "ending_wait", 1.0f), 0.0f, 10.0f);
        }
        return;
    }
    m_endingWait -= frame.dt;
    if (m_endingWait > 0.0f)
    {
        return;
    }
    m_ended = true;
    // still refused into something solid of B: then the world stays in A and only the camera frames the gate
    if (m_gpu.models.CollisionLayer() == 0 && !m_gpu.models.LayerSwitching() &&
        (!frame.walking || FitsInTown(m_player, m_moments, m_town, 1)) &&
        m_guard.OnSwitchRequest(0, false, true) == LayerGuard::Action::Switch)
    {
        m_gpu.models.ToggleLayer();
    }
    const town::Shot* shot = m_town.FindShot(town::kFirstEndingShot);
    if (shot != nullptr && frame.orbit)
    {
        const float ease = std::clamp(m_config.GetFloat("camera", "shot_ease", 1.5f), 0.1f, 5.0f);
        const float hold = std::clamp(m_config.GetFloat("camera", "ending_hold", 5.0f), 0.0f, 30.0f);
        m_shot.Start(LookAt(shot->eye, shot->at), ease, hold, ease);
    }
    DL_LOG_INFO("Stage", "the first question ends: the gate is open (%s)", shot != nullptr ? "framed" : "no shot in the town file");
}

void TownSession::SetShot(const std::string& path, int frames)
{
    m_shotPath = path;
    m_shotFrames = std::max(1, frames);
    m_frameIndex = 0;
}

bool TownSession::RecoverDevice(bool resetTest)
{
    DL_LOG_WARN("Main", "%s",
                resetTest ? "F9: the GPU objects are made again (test)" : "the device is lost: making it again");
    ++m_recoveries;
    if (m_recoveries > kMaxRecoveries || !m_gpu.Recover(m_window, m_config, m_adapter))
    {
        DL_LOG_ERROR("Main", "the device could not be made again (%d tries)", m_recoveries);
        MessageBoxA(m_window.Handle(), "The graphics device was lost and could not be recovered. See logs/dual.log",
                    "DualLayer", MB_OK | MB_ICONERROR);
        return false;
    }
    DL_LOG_INFO("Main", "recovered (%d of at most %d)", m_recoveries, kMaxRecoveries);
    m_last = Counter();
    return true;
}

void TownSession::ReloadConfig()
{
    LoadConfig(m_config, m_camera);
    m_gpu.models.LoadThemes(m_config);
    m_gpu.models.LoadLighting(m_config);
    m_gpu.models.ReloadShaders(); // a shader that does not compile keeps the old ones (the log says why)
    m_gpu.overlay.ReloadShaders(m_gpu.device->GetDevice());
    ApplyTownThemes(m_gpu.models, m_town);
    m_gpu.device->SetVsync(m_config.GetBool("render", "vsync", true));
    ApplyPlayerConfig(m_config, m_player);
    m_guidance.SetSettings(ReadGuidanceSettings(m_config));
    m_memory.SetRevealRadius(ReadMapRevealRadius(m_config));
    m_collide = m_config.GetBool("collision", "enabled", true);
    m_walk = m_config.GetBool("player", "walk", true);
}

double TownSession::NextFrameSeconds()
{
    const std::int64_t now = Counter();
    const double seconds = static_cast<double>(now - m_last) / static_cast<double>(m_frequency);
    m_last = now;
    return seconds;
}

void TownSession::LookWithMouse()
{
    const bool framed = m_shot.Active();
    if (framed) // under a framed shot the mouse turns the player's own view, and any turn hands that view back at once
    {
        m_camera.SetPose(m_followPose.eye, m_followPose.yaw, m_followPose.pitch);
    }
    long mouseDx = 0;
    long mouseDy = 0;
    m_window.ConsumeMouseDelta(mouseDx, mouseDy);
    if (mouseDx == 0 && mouseDy == 0)
    {
        return;
    }
    if (framed)
    {
        m_shot.HandBack();
    }
    const float sensitivity =
        std::clamp(m_config.GetFloat("mouse", "sensitivity", kDefaultMouseSensitivity), 0.0002f, 0.02f);
    const float invert = m_config.GetBool("mouse", "invert_y", false) ? -1.0f : 1.0f;
    m_camera.SetPose(m_camera.Position(), m_camera.Yaw() + static_cast<float>(mouseDx) * sensitivity,
                     m_camera.Pitch() - invert * static_cast<float>(mouseDy) * sensitivity);
}

void TownSession::ReadKeys(Frame& frame)
{
    const bool focused = frame.focused;
    frame.keys = focused ? input::ReadCameraKeys() : CameraInput{};
    if (input::PressedOnce('Z', m_wireDown, focused))
    {
        m_gpu.models.ToggleWireframe();
    }
    if (input::PressedOnce('X', m_detailDown, focused))
    {
        m_gpu.models.CycleDetail();
    }
    if (input::PressedOnce('N', m_collideDown, focused))
    {
        m_collide = !m_collide;
        DL_LOG_INFO("Main", "collision %s", m_collide ? "on" : "off");
    }
    if (input::PressedOnce('F', m_walkDown, focused))
    {
        m_walk = !m_walk;
        DL_LOG_INFO("Main", "movement: %s", m_walk ? "walk" : "fly");
    }
    frame.jumpPressed = input::PressedOnce(VK_SPACE, m_jumpDown, focused);
    if (input::PressedOnce(VK_CONTROL, m_strollDown, focused))
    {
        m_stroll = !m_stroll; // Ctrl: walk or jog, until pressed again (Shift still sprints)
        DL_LOG_INFO("Main", "pace: %s", m_stroll ? "walk" : "jog");
    }
    frame.usePressed =
        input::PressedOnce('E', m_useDown, focused); // walking: the lantern or a thing; in the map: a marker
    frame.resetPressed = input::PressedOnce('R', m_resetDown, focused);
    if (input::PressedOnce('L', m_lightDown, focused))
    {
        // everything, no shadows, no lamps, only the shadow, only the lamps, the plain light (no style)
        m_lightView = (m_lightView + 1) % Models::kDebugViewCount;
        m_gpu.models.SetDebugView(m_lightView);
        DL_LOG_INFO("Main", "light: %s", kLightViewNames[m_lightView]);
    }
    if (input::PressedOnce('H', m_hintDown, focused) && !m_mapOpen)
    {
        m_guidance.Press(); // the lantern raised and a beam over the place; again, and the thing to use
    }
    frame.walking = m_walk && m_collide;
    frame.thirdPerson = m_config.GetBool("player", "third_person", true);
    frame.orbit = frame.walking && frame.thirdPerson;
}

void TownSession::MapKeys(const Frame& frame)
{
    const bool m = input::PressedOnce('M', m_mapDown, frame.focused);
    if (!m_mapOpen)
    {
        if (m && m_sinking < 0.0f)
        {
            OpenMap();
        }
        return;
    }
    const bool escape = m_window.ConsumeEscape();
    const bool tab =
        input::PressedOnce(VK_TAB, m_tabDown, frame.focused); // (SwitchMoment does not run while the map is open)
    if (m || escape)
    {
        CloseMap();
        return;
    }
    if (tab)
    {
        m_mapTop = 1 - m_mapTop; // the other sheet on top
    }
    // the keys that do what the buttons do: T the next shape, + and - (also the number pad and the page keys) zoom, C
    // or R the view back on the body; the arrow keys move the window
    int option = -1;
    if (input::PressedOnce('T', m_markerTypeDown, frame.focused))
    {
        option = kOptMarker;
    }
    const bool zoomIn = input::IsDown(VK_OEM_PLUS) || input::IsDown(VK_ADD) || input::IsDown(VK_PRIOR);
    const bool zoomOut = input::IsDown(VK_OEM_MINUS) || input::IsDown(VK_SUBTRACT) || input::IsDown(VK_NEXT);
    bool zoomInDown = m_zoomInDown;
    bool zoomOutDown = m_zoomOutDown;
    if (frame.focused && zoomIn && !zoomInDown)
    {
        option = kOptZoomIn;
    }
    if (frame.focused && zoomOut && !zoomOutDown)
    {
        option = kOptZoomOut;
    }
    m_zoomInDown = frame.focused && zoomIn;
    m_zoomOutDown = frame.focused && zoomOut;
    if (input::PressedOnce('C', m_centreDown, frame.focused) || frame.resetPressed)
    {
        option = kOptCentre;
    }
    if (m_window.ConsumeMapClick())
    {
        int cx = 0, cy = 0;
        if (m_window.CursorClient(cx, cy))
        {
            const MapScene scene = MakeMapScene(frame);
            const MapFrame map = ComputeMapFrame(m_gpu.device->Width(), m_gpu.device->Height(), scene);
            const int clicked = MapOptionAt(map, static_cast<float>(cx), static_cast<float>(cy));
            if (clicked >= 0)
            {
                option = clicked;
            }
        }
    }
    if (option >= 0)
    {
        ApplyMapOption(frame, option);
    }
    if (frame.focused)
    {
        const float pan = kMapPanSpeed * frame.dt / m_mapZoom;
        const float dx = (input::IsDown(VK_RIGHT) ? 1.0f : 0.0f) - (input::IsDown(VK_LEFT) ? 1.0f : 0.0f);
        const float dz = (input::IsDown(VK_UP) ? 1.0f : 0.0f) - (input::IsDown(VK_DOWN) ? 1.0f : 0.0f);
        m_mapPanX = std::clamp(m_mapPanX + dx * pan, -200.0f, 200.0f);
        m_mapPanZ = std::clamp(m_mapPanZ + dz * pan, -200.0f, 200.0f);
    }
    if (frame.usePressed)
    {
        PlaceMarker(frame);
    }
}

void TownSession::BookKeys(const Frame& frame)
{
    const bool j = input::PressedOnce('J', m_bookDown, frame.focused);
    if (m_mapOpen)
    {
        return;
    }
    if (!m_bookOpen)
    {
        if (j && m_sinking < 0.0f)
        {
            m_bookOpen = true;
            m_notebook.MarkRead(); // looked at: the mark goes
        }
        return;
    }
    if (j || m_window.ConsumeEscape())
    {
        m_bookOpen = false;
    }
}

void TownSession::ApplyMapOption(const Frame& frame, int option)
{
    switch (option)
    {
    case kOptMap:
    case kOptDifference:
        m_mapMode = option == kOptDifference ? 1 : 0;
        break;
    case kOptZoomIn:
        m_mapZoom = std::min(4.0f, m_mapZoom * kMapZoomStep);
        break;
    case kOptZoomOut:
        m_mapZoom = std::max(1.0f, m_mapZoom / kMapZoomStep);
        if (m_mapZoom < 1.02f)
        {
            m_mapZoom = 1.0f;
            m_mapPanX = 0.0f; // the whole town: nothing to move
            m_mapPanZ = 0.0f;
        }
        break;
    case kOptCentre:
    {
        // the window on the body (at zoom 1 the whole town is in it anyway)
        const town::Plan& plan = m_town.plan;
        const Vec3 at = frame.walking ? m_player.Feet() : m_camera.Position();
        m_mapPanX = at.x - (plan.x0 + 0.5f * static_cast<float>(plan.nx) * plan.cell);
        m_mapPanZ = at.z - (plan.z0 + 0.5f * static_cast<float>(plan.nz) * plan.cell);
        if (m_mapZoom <= 1.0f)
        {
            m_mapZoom = 2.0f;
        }
        break;
    }
    case kOptMarker:
        m_markerType = (m_markerType + 1) % town::MapMemory::kMarkerTypes;
        DL_LOG_INFO("Map", "marker shape %d of %d", m_markerType + 1, town::MapMemory::kMarkerTypes);
        break;
    default:
        break;
    }
}

void TownSession::OpenMap()
{
    m_mapOpen = true;
    m_mapOpened = true;
    m_mapTop = m_gpu.models.CollisionLayer(); // the sheet of the moment the player is in is on top
    m_mapZoom = 1.0f;                         // the whole town, under its fog
    m_mapPanX = 0.0f;
    m_mapPanZ = 0.0f;
    m_mapWasCaptured = m_window.MouseCaptured();
    m_window.SetMouseCaptured(false); // the pointer is free: it marks
    m_window.SetCaptureAllowed(false);
    m_window.SetEscapeQuits(false);
    DL_LOG_INFO("Map", "opened: %d cells seen, %d markers", m_memory.SeenCount(), m_memory.MarkerCount());
}

void TownSession::CloseMap()
{
    m_mapOpen = false;
    m_window.SetCaptureAllowed(true);
    m_window.SetEscapeQuits(true);
    if (m_mapWasCaptured)
    {
        m_window.SetMouseCaptured(true);
    }
}

MapScene TownSession::MakeMapScene(const Frame& frame) const
{
    MapScene scene;
    scene.town = &m_town;
    scene.memory = &m_memory;
    scene.top = m_mapTop;
    scene.mode = m_mapMode;
    scene.zoom = m_mapZoom;
    scene.panX = m_mapPanX;
    scene.panZ = m_mapPanZ;
    scene.markerType = m_markerType;
    for (std::size_t k = 0; k < m_town.things.size() && k < scene.thingOpen.size(); ++k)
    {
        scene.thingOpen[k] = m_things.Open(k);
        scene.thingGone[k] = !m_things.Exists(k);
    }
    scene.player = frame.walking ? m_player.Feet() : m_camera.Position();
    scene.yaw = m_camera.Yaw();
    scene.hasLantern = !m_lantern.Carried();
    scene.lantern = m_lantern.At();
    return scene;
}

void TownSession::PlaceMarker(const Frame& frame)
{
    const MapScene scene = MakeMapScene(frame);
    const MapFrame paper = ComputeMapFrame(m_gpu.device->Width(), m_gpu.device->Height(), scene);
    float x = scene.player.x;
    float z = scene.player.z;
    int cx = 0;
    int cy = 0;
    float wx = 0.0f;
    float wz = 0.0f;
    if (m_window.CursorClient(cx, cy) && paper.ToWorld(static_cast<float>(cx), static_cast<float>(cy), wx, wz))
    {
        x = wx; // where the pointer is on the paper (else where the body is)
        z = wz;
    }
    float y = m_town.sea;
    float floorY = 0.0f;
    if (m_moments.FloorAt(x, z, 120.0f, -40.0f, 0, floorY) || m_moments.FloorAt(x, z, 120.0f, -40.0f, 1, floorY))
    {
        y = floorY;
    }
    const float grab = paper.valid ? kMarkerGrab / paper.Scale() : 3.0f;
    const bool placed = m_memory.ToggleMarker({x, y, z, m_markerType, m_mapTop}, grab);
    DL_LOG_INFO("Map", "marker %s (shape %d, sheet %s) at %.0f %.0f (%d of %d)", placed ? "placed" : "taken away",
                m_markerType + 1, m_mapTop == 0 ? "A" : "B", static_cast<double>(x), static_cast<double>(z),
                m_memory.MarkerCount(), town::MapMemory::kMaxMarkers);
}

void TownSession::SwitchMoment(const Frame& frame)
{
    // the switch, through the guard: refused into a wall or into the water of the other moment
    // (while the body pulls itself up a ledge the press waits: PressedOnce sees the key as not down, so a key still held when the
    // clamber ends is a new press then)
    if (input::PressedOnce(VK_TAB, m_tabDown,
                           frame.focused && !input::IsDown(VK_MENU) && m_sinking < 0.0f && !m_player.Clambering()))
    {
        const int solidNow = m_guard.Refusing() ? m_guard.HeldLayer() : m_gpu.models.CollisionLayer();
        const int target = 1 - m_gpu.models.CollisionLayer();
        // the switch belongs to the lantern (docs/DESIGN.md 3.1): walking, it works only with the lantern in the hand or
        // inside its circle; a lantern left behind is refused like a wall, and a line says why
        const bool atHand = !frame.walking || m_lantern.LetsSwitch(m_player.Feet());
        const bool handsFree = !frame.walking || !m_carry.Carrying(); // a big thing is carried in A only (3.6)
        // and only with the feet on the ground: a switch in a jump would carry the body over a gap of the other moment, so that
        // a floor of A beside a place that only B reaches would lead into it (P1, the net loft)
        const bool standing = !frame.walking || m_player.Grounded();
        const bool fits = !frame.walking || FitsInTown(m_player, m_moments, m_town, target);
        const bool allowed = atHand && handsFree && standing;
        const LayerGuard::Action action = m_guard.OnSwitchRequest(solidNow, m_gpu.models.LayerSwitching(), allowed && fits);
        if (action == LayerGuard::Action::Refuse && !allowed)
        {
            m_words = !handsFree ? dl::words::kPutItDown : !standing ? dl::words::kInTheAir : dl::words::kLanternBehind;
            m_wordsLeft = kWordsSeconds;
        }
        switch (action)
        {
        case LayerGuard::Action::Switch:
            ++m_switches;
            m_gpu.models.ToggleLayer();
            break;
        case LayerGuard::Action::Refuse:
            ++m_switches;
            m_gpu.models.ToggleLayer();
            DL_LOG_INFO("Main", "switch refused: %s", !handsFree ? "a big thing is in the hands"
                                                      : !standing ? "the feet are off the ground"
                                                      : !atHand ? "the lantern is not at hand"
                                                      : target == 0 ? "the body would be inside something in layer A"
                                                                    : "the body would be inside something in layer B");
            break;
        case LayerGuard::Action::Ignore:
            break;
        }
    }
    if (m_guard.Update(frame.dt))
    {
        m_gpu.models.ToggleLayer();
    }
}

void TownSession::UpdateCamera(const Frame& frame)
{
    if (frame.walking && !m_wasWalking)
    {
        // Debug fly is not a shortcut through the town in the orbit prototype.
        if (frame.thirdPerson)
        {
            m_boom = 0.0f;
        }
        else
        {
            m_player.Place(m_camera.Position());
        }
    }
    m_wasWalking = frame.walking;
    if (frame.walking)
    {
        CameraInput lookOnly;
        lookOnly.lookRight = frame.keys.lookRight;
        lookOnly.lookUp = frame.keys.lookUp;
        m_camera.Update(lookOnly, frame.dt);
    }
    else
    {
        m_camera.Update(frame.keys, frame.dt);
    }
}

void TownSession::MoveBody(const Frame& frame)
{
    WalkAndUse(frame);
    ReturnFromFall(frame);
    PlaceEye(frame);
}

void TownSession::WalkAndUse(const Frame& frame)
{
    const bool sinking = m_sinking >= 0.0f;
    if (Shoving(frame, sinking))
    {
        return; // the hands are on a thing to push: the body goes with it, it does not walk
    }
    Player::Input move;
    move.moveForward = sinking ? 0.0f : frame.keys.moveForward;
    move.moveRight = sinking ? 0.0f : frame.keys.moveRight;
    move.jumpPressed = frame.jumpPressed && !sinking;
    move.sprint = frame.focused && input::IsDown(VK_SHIFT) && !sinking && m_config.GetBool("player", "sprint", true);
    move.stroll = m_stroll;
    m_player.Update(move, m_camera.Forward(), frame.solidLayer, frame.dt);
    const Vec3 wish = m_player.WishDirection();
    if (wish.x * wish.x + wish.z * wish.z > 0.5f)
    {
        const float targetYaw = std::atan2(wish.x, wish.z);
        const float error = std::remainder(targetYaw - m_avatarYaw, 6.2831853f);
        m_avatarYaw += error * (1.0f - std::exp(-22.0f * frame.dt));
    }
    if (frame.usePressed && !sinking)
    {
        HandleUse(m_town, m_things, m_traces, m_lantern, m_moments, m_plain, m_player, m_camera, frame.solidLayer, m_notebook,
                  m_words, m_wordsLeft, m_config.GetBool("lantern", "recall", false), m_carry);
    }
}

bool TownSession::Shoving(const Frame& frame, bool sinking)
{
    const float eye = m_player.GetSettings().eyeHeight;
    if (!m_shove.Holding())
    {
        // E at a thing to push, in A, with the hands free of a big thing: grip it, the body square in front of the face
        if (!frame.usePressed || sinking || frame.solidLayer != 0 || m_carry.Carrying() || !m_player.Grounded())
        {
            return false;
        }
        const int which = m_things.Reachable(m_player.Feet(), 0, m_moments.GetCircle());
        if (which < 0 || !m_things.IsPush(static_cast<std::size_t>(which)))
        {
            return false;
        }
        Vec3 at{};
        if (!m_shove.Take(which, m_things, m_moments, town::BodyOf(m_player), m_player.SolidFeet(), at))
        {
            DL_LOG_INFO("Stage", "%s: no room to stand at its face", m_town.things[static_cast<std::size_t>(which)].name.c_str());
            return true; // E is spent: no other use of it this frame
        }
        m_player.Place({at.x, at.y + eye, at.z});
        m_avatarYaw = std::atan2(m_shove.Axis().x, m_shove.Axis().z);
        DL_LOG_INFO("Stage", "%s: gripped", m_town.things[static_cast<std::size_t>(which)].name.c_str());
        return true; // the E that gripped is spent: read again below, it would let go in the same frame
    }
    // E, a jump or the other moment lets go (a thing settling onto its goal gets there first)
    const bool letGo = frame.usePressed || frame.jumpPressed || frame.solidLayer != 0 || sinking;
    if (letGo && !m_shove.Settling())
    {
        m_shove.Drop();
        DL_LOG_INFO("Stage", "let go");
        return frame.usePressed; // E is spent; a jump jumps
    }
    // the way the player steers, on the ground, from the camera (as Player::Update reads it)
    const Vec3 f = m_camera.Forward();
    const float len = std::sqrt(f.x * f.x + f.z * f.z);
    const Vec3 fwd = len > 1.0e-4f ? Vec3{f.x / len, 0.0f, f.z / len} : Vec3{0.0f, 0.0f, 1.0f};
    const Vec3 right{fwd.z, 0.0f, -fwd.x};
    const Vec3 wish{fwd.x * frame.keys.moveForward + right.x * frame.keys.moveRight, 0.0f,
                    fwd.z * frame.keys.moveForward + right.z * frame.keys.moveRight};
    const town::Shove::Out out = m_shove.Update(frame.dt, wish, m_things, m_moments, m_traces, town::BodyOf(m_player), m_player.SolidFeet());
    m_player.Place({out.feet.x, out.feet.y + eye, out.feet.z});
    if (out.moved)
    {
        m_things.ApplyTo(m_plain);
    }
    if (out.opened)
    {
        m_words = m_things.Text();
        m_wordsLeft = kWordsSeconds;
        DL_LOG_INFO("Stage", "%s: done in the past", m_town.things[static_cast<std::size_t>(m_shove.Thing())].name.c_str());
    }
    m_avatarYaw = std::atan2(m_shove.Axis().x, m_shove.Axis().z);
    return true;
}

void TownSession::ReturnFromFall(const Frame& frame)
{
    // into the water: it sinks for a moment, then comes back; below the sea or the town: a fall
    if (m_sinking < 0.0f && m_town.Submerged(m_player.Feet(), frame.solidLayer, m_moments.GetCircle()))
    {
        m_sinking = town::kSinkSeconds;
        DL_LOG_INFO("Main", "into the water");
    }
    bool back = frame.resetPressed;
    if (m_sinking >= 0.0f)
    {
        m_sinking -= frame.dt;
        back = back || m_sinking < 0.0f;
    }
    back = back || m_player.Feet().y < m_town.sea - 3.0f || m_player.JustRespawned();
    if (back)
    {
        m_sinking = -1.0f;
        m_player.SetSpawn(m_safe);
        m_player.Respawn();
        m_respawn = Respawn{m_player.Feet(), 0.0f};
        m_landDip = 0.0f;
        m_boom = 0.0f;
        m_eyeFollow.Reset(m_player.Eye().y);
        m_gaitSpeed = 0.0f;
        m_stood = 0.0f;
        if (!frame.resetPressed)
        {
            ++m_falls;
            DL_LOG_INFO("Main", "fell: back at the %s", m_town.NearestPlace(m_safe.x, m_safe.z));
        }
    }
    // the last place it stood still on, out of the water, standing in both moments without the circle: a return there
    // never ends in a wall or in the air, whatever is switched and wherever the lantern is
    m_stood = m_player.Grounded() && m_sinking < 0.0f ? m_stood + frame.dt : 0.0f;
    const float radius = m_player.GetSettings().radius;
    if (m_stood > 0.5f && FitsInTown(m_player, m_plain, m_town, 0) && FitsInTown(m_player, m_plain, m_town, 1) &&
        m_plain.Supports(m_player.Feet(), radius, 0) && m_plain.Supports(m_player.Feet(), radius, 1))
    {
        m_safe = m_player.Feet();
    }
}

void TownSession::PlaceEye(const Frame& frame)
{
    float peak = 0.0f;
    if (m_player.ConsumeLanding(peak))
    {
        DL_LOG_INFO("Player", "jump peak %.2f m", static_cast<double>(peak));
    }
    float impact = 0.0f;
    if (m_player.ConsumeImpact(impact))
    {
        // the dip follows the length of the fall, not the speed: a fall of 4 m or more is the deepest
        const float perMetre = std::clamp(m_config.GetFloat("camera", "land_dip", kDefaultLandDip), 0.0f, 0.1f);
        const float deepest = std::clamp(m_config.GetFloat("camera", "land_dip_max", kDefaultLandDipMax), 0.0f, 0.5f);
        m_landDip = std::max(m_landDip, std::min(m_player.LastDrop() * perMetre, deepest));
    }
    m_landDip *= std::exp(-kLandDipReturn * frame.dt);
    Vec3 eye = m_player.Eye();
    eye.y = m_eyeFollow.Update(eye.y, m_player.Grounded(), frame.dt) - m_landDip;
    const follow::Settings s = FollowSettingsFrom(m_config);
    // the camera holds the pitch it looks at; the player's own pitch is that plus the swing of the last frame, so the
    // mouse keeps turning what the player turned and the swing never piles up
    const float playerPitch = std::clamp(m_camera.Pitch() + m_swing, s.pitchMin, s.pitchMax);
    const float yaw = m_camera.Yaw();
    if (frame.orbit)
    {
        const bool both = m_gpu.models.LayerSwitching();
        const Vec3 pivot{eye.x, eye.y - s.pivotDrop, eye.z};
        // how far the wall pulls the camera in along the player's own view, eased: the swing and the lens follow it
        // (docs/DESIGN.md 3.7). Measured along the player's view and not the swung one, so that swinging up never
        // changes the measure that made it swing.
        const Vec3 level{pivot.x, pivot.y + follow::Lift(s, s.distance, s.fovDeg), pivot.z};
        const float levelClear = town::CameraClearDistance(m_moments, level, follow::Forward(yaw, playerPitch),
                                                           s.distance, frame.solidLayer, both);
        m_pull += (follow::Pull(s, levelClear) - m_pull) * (1.0f - std::exp(-s.pullEase * frame.dt));
        m_fovDeg = follow::FovDeg(s, m_pull);
        const float viewPitch = follow::ViewPitch(s, playerPitch, m_pull);
        m_swing = playerPitch - viewPitch;
        // the orbit centre is lifted over the pivot so the head sits under the centre of the frame (the boom of the
        // last frame: the lift is a few centimetres, a frame late is not seen)
        const Vec3 centre{pivot.x, pivot.y + follow::Lift(s, m_boom, m_fovDeg), pivot.z};
        const Vec3 direction = follow::Forward(yaw, viewPitch);
        const float clear =
            town::CameraClearDistance(m_moments, centre, direction, s.distance, frame.solidLayer, both);
        m_boom = (std::min)(clear, m_boom + 10.0f * frame.dt);
        m_camera.SetPose(town::Along(centre, direction, -m_boom), yaw, viewPitch);
    }
    else
    {
        m_pull = 0.0f;
        m_swing = 0.0f;
        m_fovDeg = s.fovDeg;
        m_camera.SetPose(eye, yaw, playerPitch);
    }
    if (m_shot.Active()) // a framed shot (scene/FramedShot.h): the follow pose is kept under it, the view mixed toward it
    {
        m_shot.Update(frame.dt);
        m_followPose = {m_camera.Position(), m_camera.Yaw(), m_camera.Pitch()};
        const CameraPose view = m_shot.View(m_followPose);
        m_camera.SetPose(view.eye, view.yaw, view.pitch);
    }
}

void TownSession::PushFlyingCamera(const Frame& frame)
{
    // flying with collision: the camera is a ball pushed out of the town
    Vec3 c = m_camera.Position();
    const float radius = std::clamp(m_config.GetFloat("collision", "radius", kDefaultBodyRadius), 0.05f, 1.0f);
    if (m_moments.PushOut(c, radius, frame.solidLayer) > 0.0f)
    {
        m_camera.SetPose(c, m_camera.Yaw(), m_camera.Pitch());
    }
}

void TownSession::UpdateGuidance(const Frame& frame)
{
    const bool active = frame.walking && m_sinking < 0.0f;
    m_walkSeconds += active ? frame.dt : 0.0f;
    m_guidance.Update(frame.dt, m_player.Feet(), m_things, active);
    m_memory.Update(m_town, m_player.Feet());
}

void TownSession::BuildDrawTable(const Frame& frame)
{
    // what is drawn one by one: the town is in the static batch; here the sea, the lantern, the things, the ring of a
    // return, the markers, the guidance and the avatar
    scene::SceneObject* table = m_drawTable.data();
    int drawn = town::AddSea(m_camera.Position(), table, 0, kDrawCapacity, m_town.sea);
    const town::Flame setDownFlame = m_guidance.FlameFrom(m_lantern.At());
    drawn = m_lantern.AddDraw(table, drawn, kDrawCapacity, &setDownFlame, m_clock,
                              m_gpu.models.Lighting().lanternGlass);
    const Vec3 cameraAt = m_camera.Position();
    drawn = m_things.AddDraw(table, drawn, kDrawCapacity, m_traces, &cameraAt); // looks near, boxes far
    drawn = m_carry.AddDraw(table, drawn, kDrawCapacity, m_player.Feet(),
                            Vec3{std::sin(m_avatarYaw), 0.0f, std::cos(m_avatarYaw)}); // the way the figure faces
    const town::Circle circle = m_moments.GetCircle();
    m_gpu.models.SetLantern(DirectX::XMFLOAT3(circle.centre.x, circle.centre.y, circle.centre.z), circle.radius);
    drawn = town::AddRespawnRing(m_respawn.at, m_respawn.since, table, drawn, kDrawCapacity);
    // how high the camera is over the ground below it: the rain is thinned from the air (docs/DESIGN.md 6.11)
    {
        const Vec3 at = m_camera.Position();
        float groundY = 0.0f;
        const bool found = m_moments.FloorAt(at.x, at.z, at.y + 1.0f, -40.0f, m_gpu.models.CollisionLayer(), groundY);
        m_gpu.models.SetCameraClearance(RainClearance(at.y, found, groundY, m_town.sea)); // over the floor, or the sea
    }
    for (int k = 0; k < m_memory.MarkerCount() && drawn < kDrawCapacity; ++k)
    {
        const town::MapMarker& mk = m_memory.Marker(k); // a thin column of light, in both moments
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Cube;
        o.position[0] = mk.x;
        o.position[1] = mk.y + 0.5f * kMarkerHeight;
        o.position[2] = mk.z;
        o.scale[0] = o.scale[2] = 0.18f;
        o.scale[1] = kMarkerHeight;
        o.colorSrgb[0] = 0.62f;
        o.colorSrgb[1] = 0.90f;
        o.colorSrgb[2] = 1.0f;
        o.glow = 1.3f;
        o.layerMask = scene::kLayerBoth;
        table[drawn++] = o;
    }
    // the beam of H starts at a fixed place ahead of the right shoulder
    const float sy = std::sin(m_avatarYaw);
    const float cy = std::cos(m_avatarYaw);
    const Vec3 feet = m_player.Feet();
    Vec3 lanternAt{feet.x, feet.y + 1.2f,
                   feet.z}; // where the light of the lantern is: in the hand, else over the feet (first person)
    const Vec3 hand{feet.x + sy * 0.40f + cy * 0.25f, feet.y + 1.3f, feet.z + cy * 0.40f - sy * 0.25f};
    drawn = m_guidance.AddDraw(table, drawn, kDrawCapacity, m_clock, hand);
    bool skinShown = false; // the cooked traveller is seen (third person)
    if (frame.orbit)
    {
        const float travel = std::hypot(feet.x - frame.feetBeforeMove.x, feet.z - frame.feetBeforeMove.z);
        const float walkSpeed = m_player.GetSettings().walkSpeed;
        // Use actual travel rather than requested velocity, so pushing into a wall does not animate a run.
        const float moved = frame.dt > 0.0f && travel <= 2.0f * walkSpeed * frame.dt ? travel : 0.0f;
        // the speed on the ground that the legs run at, smoothed
        const float speedNow = frame.dt > 0.0f && m_player.Grounded() ? moved / frame.dt : 0.0f;
        m_gaitSpeed += (speedNow - m_gaitSpeed) * (1.0f - std::exp(-14.0f * frame.dt));
        // with clips: the clips move on by the same metres on the ground (none in the air); the speed the
        // gaits are weighed at is held in the air, so a landing comes down in the stride it left with
        if (m_gpu.playerSkinIndex >= 0)
        {
            const Player::Settings& pace = m_player.GetSettings();
            m_skinSpeed = m_player.Grounded() ? m_gaitSpeed : m_skinSpeed;
            Gpu::PlayerMotion motion;
            motion.speed = m_skinSpeed;
            motion.moved = m_player.Grounded() ? moved : 0.0f;
            motion.dt = frame.dt;
            motion.paces = {pace.strollSpeed, pace.walkSpeed, pace.walkSpeed * pace.sprintMultiplier};
            motion.grounded = m_player.Grounded();
            motion.jumping = m_player.Jumping();
            motion.clambering = m_player.Clambering();
            motion.verticalSpeed = m_player.VerticalSpeed();
            motion.landWeight = m_player.LandWeight();
            motion.feet = feet;
            motion.yaw = m_avatarYaw;
            const int layer = m_gpu.models.CollisionLayer();
            motion.floor = [this, layer](float x, float z, float yTop, float yBottom, float& y) {
                return m_moments.FloorAt(x, z, yTop, yBottom, layer, y);
            };
            m_gpu.AnimatePlayerSkin(motion);
        }
        if (m_boom >= 0.85f && m_gpu.playerSkinIndex >= 0)
        {
            // the cooked traveller is drawn by the skinned pass (PlacePlayerSkin below); here only the lantern, hung
            // from its right hand, swaying a little and trailing back the faster the body runs, up to its sprint
            skinShown = true;
            if (m_lantern.Carried())
            {
                const Vec3 hook = m_gpu.PlayerGrip(feet, m_avatarYaw);
                const Player::Settings& pace = m_player.GetSettings();
                const float sprint = pace.walkSpeed * pace.sprintMultiplier;
                const float tilt = 0.10f * std::clamp(m_gaitSpeed / sprint, 0.0f, 1.0f) +
                                   0.03f * std::sin(m_clock * 1.7f);
                Vec3 flameBase{};
                const int before = drawn;
                drawn = town::AddLanternModel(table, drawn, kDrawCapacity, hook, m_avatarYaw, tilt, m_clock,
                                              &flameBase, &lanternAt, m_gpu.models.Lighting().lanternGlass);
                if (drawn != before)
                {
                    drawn = town::AddFlame(table, drawn, kDrawCapacity, flameBase, m_guidance.FlameFrom(feet), m_clock);
                }
            }
        }
    }
    m_gpu.PlacePlayerSkin(feet, m_avatarYaw, skinShown); // the body's place and heading are the model's world matrix
    // the light: the lantern goes to the renderer, and a soft glow is drawn round every lamp near
    town::MovingLamps(m_lantern, lanternAt, m_movingLamps);
    m_gpu.models.SetMovingLamps(m_movingLamps);
    const LightingSettings& light = m_gpu.models.Lighting();
    if (light.halos)
    {
        const Vec3 at = m_camera.Position();
        const float eyeAt[3] = {at.x, at.y, at.z};
        drawn = town::AddHalos(m_townLamps, m_movingLamps, eyeAt, light.haloA, light.haloB, light.haloCore,
                               m_gpu.models.Time(), table,
                               drawn, kDrawCapacity);
    }
    if (drawn >= kDrawCapacity && !m_tableFullTold)
    {
        // what comes last (the figure, the halos) is left out: say so once, not silently
        DL_LOG_WARN("Main", "the draw table is full (%d objects): what is added last is not drawn", kDrawCapacity);
        m_tableFullTold = true;
    }
    m_gpu.models.SetObjects(table, drawn);
    m_gpu.AnimateSkinTest(m_gpu.models.Time()); // --skin-test only: the test figure's pose for this frame
}

void TownSession::Render(const Frame& frame)
{
    const Vec3 pos = m_camera.Position();
    const Vec3 body = frame.walking ? m_player.Eye() : pos;
    const Vec3 dir = m_camera.Forward();
    const DirectX::XMMATRIX view = DirectX::XMMatrixLookToLH(DirectX::XMVectorSet(pos.x, pos.y, pos.z, 1.0f),
                                                             DirectX::XMVectorSet(dir.x, dir.y, dir.z, 0.0f),
                                                             DirectX::XMVectorSet(0.0f, 1.0f, 0.0f, 0.0f));
    float clear[4] = {};
    m_gpu.models.ClearColor(clear);
    ID3D11DeviceContext* context = m_gpu.device->GetContext();
    m_gpu.timer.BeginFrame(context); // the GPU time of the parts of the frame, read some frames later (the title bar)
    {
        GpuEvent frameEvent(m_gpu.device->GetAnnotation(), L"Frame");
        m_gpu.device->BeginFrame(clear);
        const float aspect = static_cast<float>(m_gpu.device->Width()) / static_cast<float>(m_gpu.device->Height());
        {
            GpuEvent pass(m_gpu.device->GetAnnotation(), L"Opaque.Models");
            m_gpu.models.Draw(m_gpu.device->GetContext(), view,
                              MakeProjection(aspect, m_fovDeg),
                              DirectX::XMFLOAT3(pos.x, pos.y, pos.z));
        }
        {
            char status[160];
            std::snprintf(status, sizeof(status), "%s", m_town.NearestPlace(body.x, body.z));
            const bool active = frame.walking && m_sinking < 0.0f && !m_mapOpen && !m_bookOpen;
            const bool offerSwitch = m_switches == 0 && m_walkSeconds >= kSwitchOfferSeconds;
            const bool offerMap = !m_mapOpened && m_walkSeconds >= kMapOfferSeconds;
            const prompt::Shown prompt = ChoosePrompt(m_town, m_things, m_lantern, m_player, m_moments,
                                                      m_gpu.models.CollisionLayer(), active, offerSwitch, offerMap,
                                                      m_config.GetBool("lantern", "recall", false), m_carry, m_shove.Holding());
            const float under = m_sinking >= 0.0f ? 1.0f : 0.0f;
            BuildHud(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(), prompt, status, under,
                     !frame.orbit && !m_mapOpen && !m_bookOpen);
            if (!m_mapOpen)
            {
                AddWords(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(), m_things.Held().c_str(), m_words.c_str(),
                         std::min(1.0f, m_wordsLeft), m_notebook.AnyUnread());
            }
            if (m_bookOpen)
            {
                AddNotebook(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(), m_notebook);
            }
            if (m_mapOpen)
            {
                const MapScene scene = MakeMapScene(frame);
                BuildMap(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(), scene,
                         ComputeMapFrame(m_gpu.device->Width(), m_gpu.device->Height(), scene), &m_mapCache);
            }
            GpuEvent pass(m_gpu.device->GetAnnotation(), L"Overlay");
            const GpuScope hudTime(&m_gpu.timer, context, GpuTimer::kHud);
            m_gpu.overlay.Draw(m_gpu.device->GetContext(), *m_hud, m_gpu.device->Width(), m_gpu.device->Height());
        }
    }
    m_gpu.timer.EndFrame(context);
    if (!m_shotPath.empty() && ++m_frameIndex == m_shotFrames)
    {
        // before Present: a flip-model swap chain does not keep the back buffer after it
        Image shot;
        std::string error;
        if (m_gpu.device->ReadBackBuffer(shot) && WriteImage(m_shotPath.c_str(), shot, error))
        {
            DL_LOG_INFO("Main", "--shot: frame %d written to %s", m_frameIndex, m_shotPath.c_str());
        }
        else
        {
            DL_LOG_ERROR("Main", "--shot: the frame was not written: %s", error.empty() ? "the back buffer could not be read" : error.c_str());
        }
        ++m_frameIndex; // past the count: Run ends the session after this frame
    }
    m_gpu.device->EndFrame();
    if (m_measureSeconds > 0.0)
    {
        DwmFlush(); // --perf: wait for the panel as a shown window does (SetMeasure)
    }
    m_gpu.timer.Collect(context);
}

void TownSession::UpdateTitle(const Frame& frame)
{
    m_fpsTimer += frame.seconds;
    ++m_fpsFrames;
    if (m_fpsTimer < 0.5)
    {
        return;
    }
    // The title bar: adapter, size, speed, where the body is, the mode and the progress. tools/check.ps1 reads it, so
    // the words "layer", "walk", "fly", "noclip" and "quay" are part of the contract.
    const Vec3 body = frame.walking ? m_player.Eye() : m_camera.Position();
    const wchar_t* mode = m_collide ? (m_walk ? L"collide | walk" : L"collide | fly") : L"noclip";
    // the GPU time of the frame and of its parts (render/GpuTimer.h), right after the frame time: a frame time that
    // does not move with the work is a cap, and this says what the GPU spends. None of the words that check.ps1 reads
    // is in it.
    wchar_t gpuText[128];
    if (m_gpu.timer.Valid())
    {
        const GpuTimer& t = m_gpu.timer;
        swprintf_s(gpuText,
                   L" | gpu %.2f ms (shadow %.2f scene %.2f lines %.2f water %.2f rain %.2f post %.2f hud %.2f)",
                   static_cast<double>(t.Ms(GpuTimer::kFrame)), static_cast<double>(t.Ms(GpuTimer::kShadow)),
                   static_cast<double>(t.Ms(GpuTimer::kScene)), static_cast<double>(t.Ms(GpuTimer::kLines)),
                   static_cast<double>(t.Ms(GpuTimer::kWater)), static_cast<double>(t.Ms(GpuTimer::kRain)),
                   static_cast<double>(t.Ms(GpuTimer::kPost)), static_cast<double>(t.Ms(GpuTimer::kHud)));
    }
    else
    {
        swprintf_s(gpuText, L" | gpu n/a");
    }
    wchar_t title[640];
    swprintf_s(title,
               L"DualLayer | %s | %d x %d | %.1f FPS (%.2f ms)%s | body %.1f %.1f %.1f | %s | %s | town: %hs | "
               L"holding %hs | notebook %d page(s) | falls %d | light %hs%s%s%s",
               m_gpu.device->AdapterName().c_str(), m_gpu.device->Width(), m_gpu.device->Height(),
               static_cast<double>(m_fpsFrames) / m_fpsTimer, 1000.0 * m_fpsTimer / static_cast<double>(m_fpsFrames),
               gpuText, static_cast<double>(body.x), static_cast<double>(body.y), static_cast<double>(body.z),
               m_gpu.models.StatusLine().c_str(), mode, m_town.NearestPlace(body.x, body.z),
               m_things.Held().empty() ? "nothing" : m_things.Held().c_str(), m_notebook.OpenPages(), m_falls,
               kLightViewNames[m_lightView], m_mapOpen ? L" | map" : L"", m_bookOpen ? L" | notebook" : L"",
               m_window.MouseCaptured() ? L"" : (m_mapOpen ? L"" : L" | click for mouse look"));
    m_window.SetTitle(title);
    m_fpsTimer = 0.0;
    m_fpsFrames = 0;
}

} // namespace dl
