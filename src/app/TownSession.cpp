// TownSession.cpp - TownSession (app/TownSession.h): the start, the frame loop, the keys, the camera and the body.
// app/TownSession.h says what the other files hold.
#include "app/TownSession.h"

#include "app/AppConfig.h"
#include "app/Input.h"
#include "app/TownRules.h"
#include "core/Log.h"
#include "core/Text.h"
#include "render/ClipStates.h" // TurnHeading
#include "render/Projection.h"
#include "render/ShaderCompiler.h"
#include "scene/FollowCamera.h"
#include "scene/Lamps.h"
#include "scene/TownEffects.h"
#include "scene/TownPlayer.h"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <share.h>

namespace dl
{

namespace
{

constexpr double kShotStepSeconds = 1.0 / 60.0; // UNITS: seconds; --shot advances every frame by this (SetShot)
constexpr double kLongestFrame = 0.1;           // UNITS: seconds; a frame that took longer counts as this (NextFrameSeconds)
constexpr int kMaxRecoveries = 5;                   // after this many lost devices in one session the program gives up
constexpr char kChurchBoard[] = "church board";         // the thing of the map whose names she copies (DESIGN 10.6)
constexpr float kDefaultMouseSensitivity = 0.0022f; // UNITS: radians per count of the mouse. TUNE: [mouse] sensitivity
constexpr float kDefaultLandDip =
    // UNITS: metres of dip per metre of the fall (the highest point of the flight to the floor). TUNE: [camera]
    // land_dip, 0 = off
    0.035f;
constexpr float kDefaultLandDipMax = 0.15f; // UNITS: metres, the deepest dip. TUNE: [camera] land_dip_max
constexpr float kLandDipReturn = 14.0f; // UNITS: 1 / seconds; the eye comes back up in about 0.2 s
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

} // namespace

TownSession::TownSession(Window& window, Gpu& gpu, Config& config, Camera& camera, int adapter,
                         const town::TownData& town)
    : m_window(window), m_gpu(gpu), m_config(config), m_camera(camera), m_adapter(adapter), m_town(town),
      m_island(town.BuildMesh(town::TownData::kBase)),
      m_props(town.BuildProps()), m_footing(town.BuildFooting()), m_moments(&m_island, m_props),
      m_hud(std::make_unique<OverlayBatch>())
{
    DL_LOG_INFO("Main", "town solid: %d triangles; props %d in the evening, %d after the storm, %d at noon, %d in the festival night",
                m_island.TriangleCount(), m_props[scene::kStateEvening].TriangleCount(), m_props[scene::kStateStorm].TriangleCount(),
                m_props[scene::kStateNoon].TriangleCount(), m_props[scene::kStateFestival].TriangleCount());
    m_moments.SetFooting(&m_footing);
    ApplyPlayerConfig(m_config, m_player);
    m_viewDistance = FollowSettingsFrom(m_config).distance; // the wheel's distance starts at [camera] view_distance
    m_viewEased = m_viewDistance;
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
    m_scene.SetSettings(photo::ReadViewfinder(m_config));
    m_sightSettings = sight::ReadSightSettings(m_config);
    if (std::string error; !m_scene.Spots().Load("data/photos.tsv", error))
    {
        DL_LOG_ERROR("Main", "no photo can be entered: %s", error.c_str());
    }
    if (std::string error; !m_book.Load(m_scene.Spots(), error))
    {
        DL_LOG_ERROR("Main", "the notebook is empty: %s", error.c_str());
    }
    if (std::string error; !m_aims.Load("data/aims.tsv", error))
    {
        DL_LOG_ERROR("Main", "Nagi has no word of where she goes: %s", error.c_str());
    }
    if (std::string error; !mapnames::Load("data/mapnames.tsv", m_mapNames, error))
    {
        DL_LOG_ERROR("Main", "the map has no names: %s", error.c_str());
    }
    if (std::string error; !m_passings.Load("data/passing.tsv", error))
    {
        DL_LOG_ERROR("Main", "nothing is said on the ways: %s", error.c_str());
    }
    if (std::string error; !m_homes.Load("data/homes.tsv", m_book.LostRows(), error) || !m_doors.Load("data/doors.tsv", m_homes, error))
    {
        DL_LOG_ERROR("Main", "nobody is at home: %s", error.c_str());
    }
    StartPhotos();
    m_book.SetSettings(notepage::ReadNotebookSettings(m_config), help::ReadHelpSettings(m_config));
    if (std::string error; !m_scene.Ties().Load("data/ties.tsv", error))
    {
        DL_LOG_ERROR("Main", "no line can be untied: %s", error.c_str());
    }
    if (std::string error; !m_links.Load("data/links.tsv", error))
    {
        DL_LOG_ERROR("Main", "the lighthouse has no way up: %s", error.c_str());
    }
    if (std::string error; !m_clockParts.Load("data/clockwork.tsv", error))
    {
        DL_LOG_ERROR("Main", "the clockwork of the lighthouse is not drawn: %s", error.c_str());
    }
    LoadTalks();
    StartSound();
    m_scene.SetRules(&m_town.rules);
    m_things.Init(m_town);
    m_things.ApplyTo(m_moments);
    m_townLamps = town::TownLamps(m_town);
    m_player.SetTown(&m_moments);
    m_player.SetSpawn(m_town.spawn);
    m_player.Respawn();
    // the first frame: where the town file says (docs/DESIGN.md 10.6)
    m_camera.SetPose(m_player.Eye(), m_town.spawnYaw, m_town.spawnPitch);
    m_wayBack.Begin(m_town.spawn);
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
        if (m_run.Active())
        {
            PlayInput(); // before any key is read: the script's keys of this frame
        }
        // a played run has no focus to ask for (its window is hidden): its keys are the script's alone
        frame.focused = m_run.Active() || GetForegroundWindow() == m_window.Handle();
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
        if (!m_shotPath.empty() || m_run.Active())
        {
            frame.seconds = kShotStepSeconds; // the same time in every run (SetShot, SetPlay)
        }
        frame.dt = static_cast<float>(frame.seconds);

        // the wheel is read every frame, so notches turned behind the paper or away from the orbit are dropped
        const float notches = follow::WheelTaken(m_window.ConsumeWheel(), Orbiting(), m_book.IsOpen());
        if (!m_book.IsOpen() && !InMenu())
        {
            LookWithMouse(m_fan.Raised() ? 0.0f : notches, frame.dt); // the wheel is the photos' while they are up
        }
        ReadKeys(frame);
        frame.notches = notches > 0.0f ? -1 : notches < 0.0f ? 1 : 0; // toward her: the next one
        MenuKeys(frame);
        if (!InMenu())
        {
            BookKeys(frame);
        }
        PlaySounds(frame.dt);
        m_enterSeconds += InMenu() ? 0.0f : frame.dt;
        if (m_book.IsOpen() || InMenu())
        {
            // the game stands still behind the paper and the pause; behind the title the sea moves
            MoveFilmCamera(frame.dt);
            m_gpu.models.Update(m_menus && !m_story ? frame.dt : 0.0f);
            frame.solidState = m_gpu.models.Target().state;
            frame.feetBeforeMove = m_player.Feet();
            frame.still = true;
        }
        else
        {
            UpdateCamera(frame);
            PlayScene(frame); // before the picture and the body: both are of the new moment in the frame of the shutter
            m_gpu.models.Update(frame.dt);
            frame.solidState = m_gpu.models.Target().state;
            frame.feetBeforeMove = m_player.Feet();
            if (frame.walking)
            {
                MoveBody(frame);
            }
            else if (m_collide)
            {
                PushFlyingCamera(frame);
            }
            KeepWords(frame);
            LookOfSora(frame.dt);
            m_traces.Update(frame.dt);
            m_walkSeconds += frame.walking && !m_wayBack.Sinking() && !m_opening ? frame.dt : 0.0f;
        }
        BuildDrawTable(frame);
        Render(frame);
        UpdateTitle(frame);
        if (m_run.Active())
        {
            PlayReports(frame);
            m_run.NextFrame();
            if (m_run.Frame() % 60 == 0) // UNITS: frames, the sign of life that tools/running.py waits for: 30 s apart on a computer that draws two a second
            {
                DL_LOG_INFO("Main", "--play: frame %d", m_run.Frame());
            }
        }
        if (m_next != GameStart::None)
        {
            return 0; // the menu chose: main.cpp makes the session of the choice
        }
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

TownSession::~TownSession()
{
    if (m_story && !m_scene.Leave(m_ending.empty() ? &m_nightFlags : nullptr))
    {
        DL_LOG_ERROR("Main", "the save could not be written as the game was closed");
    }
    if (m_playOut != nullptr)
    {
        std::fclose(m_playOut);
    }
    if (m_traceOut != nullptr)
    {
        std::fclose(m_traceOut);
    }
}

bool TownSession::SetPlay(std::vector<script::Step> steps, const std::string& outPath, bool append)
{
    m_playOut = _fsopen(outPath.c_str(), append ? "ab" : "wb", _SH_DENYWR); // as the log (core/Log.cpp): others read it while the game runs
    if (m_playOut == nullptr)
    {
        return false;
    }
    m_run.Set(std::move(steps));
    m_enterSeconds = menuscreen::kEnterSeconds; // its pictures are of the game from the first frame
    input::SetPlayed();
    SetSoundVolumes(); // silent from here on
    return true;
}

void TownSession::SkipPlay(int frame)
{
    m_run.SkipTo(frame);
}

void TownSession::PlayInput()
{
    while (const script::Step* due = m_run.NextInput())
    {
        const script::Step& step = *due;
        switch (step.kind)
        {
        case script::Step::Kind::Down:
        case script::Step::Kind::Up:
            input::SetPlayedKey(step.key, step.kind == script::Step::Kind::Down);
            if (step.key == VK_ESCAPE && step.kind == script::Step::Kind::Down)
            {
                m_window.PlayEscape(); // the window has a part of its own in it (the mouse, the close)
            }
            break;
        case script::Step::Kind::Look:
            m_window.PlayMove(step.width, step.height);
            break;
        case script::Step::Kind::Wheel:
            m_window.PlayWheel(step.width);
            break;
        case script::Step::Kind::Click:
            m_window.PlayClick(step.width, step.height);
            break;
        case script::Step::Kind::Resize:
            m_window.ResizeClient(step.width, step.height); // WM_SIZE now: the resize of this frame (ConsumeResized)
            break;
        case script::Step::Kind::Put:
            PutBody({{step.place[0], step.place[1], step.place[2]}, step.place[3], step.place[4]});
            break;
        case script::Step::Kind::Walk:
            StartWalk(step.label);
            break;
        case script::Step::Kind::Deed:
        {
            const Deed asked = static_cast<Deed>(static_cast<int>(step.place[0]));
            if (asked != Deed::None && asked != m_playedDeed) // the same goes on from where it is, and what is let go stands there
            {
                m_playedDrive = 0.0f;
            }
            m_playedDeed = asked;
            m_playedLoops = step.place[1];
            break;
        }
        case script::Step::Kind::Eye:
            m_film.Start({m_camera.Position(), m_camera.Yaw(), m_camera.Pitch()},
                         LookAt({step.place[0], step.place[1], step.place[2]}, {step.place[3], step.place[4], step.place[5]}), step.place[6]);
            break;
        case script::Step::Kind::Trace:
            if (m_traceOut == nullptr && (fopen_s(&m_traceOut, step.label.c_str(), "wb") != 0 || m_traceOut == nullptr))
            {
                m_traceOut = nullptr;
                DL_LOG_ERROR("Main", "--play: %s could not be written", step.label.c_str());
            }
            break;
        case script::Step::Kind::Close:
            // WHY not under a shot or a measure: the window is shared by every shot of --shots, and a closed one ends
            // the run before the next shot is written; the shot's own frame ends this session (Run)
            if (m_shotPath.empty() && m_measureSeconds <= 0.0)
            {
                m_window.Close(); // the next PumpMessages ends the loop, as the close button does
            }
            break;
        case script::Step::Kind::Overlay: // a state of the run (PlayedRun::Overlay)
        case script::Step::Kind::Report:
        case script::Step::Kind::Picture: // both once the frame is drawn (PlayReports, Render)
            break;
        }
    }
    PlayWalk();
}

void TownSession::StartWalk(const std::string& file)
{
    std::vector<Vec3> way;
    std::ifstream in(file);
    Vec3 p{};
    std::string how; // each line as `test_route night` prints it: how the cell was reached, then where it is
    while (in >> how >> p.x >> p.y >> p.z)
    {
        way.push_back(p);
    }
    if (!m_guided.Start(std::move(way), m_run.Frame()))
    {
        DL_LOG_ERROR("Main", "--play: no points to walk in %s", file.c_str());
        return;
    }
    DL_LOG_INFO("Main", "--play: walks %s", file.c_str()); // tools/playthrough.py names the way on which she is held up
    input::SetPlayedKey('W', true);
}

void TownSession::PlayWalk()
{
    using State = script::GuidedWalk::State;
    const Vec3 feet = m_player.Feet();
    const std::size_t points = m_guided.Points();
    const script::GuidedWalk::Step step = m_guided.Update(feet, m_run.Frame());
    switch (step.state)
    {
    case State::None:
        return;
    case State::On:
        m_camera.SetPose(m_camera.Position(), step.yaw, m_camera.Pitch());
        m_followPose.yaw = step.yaw; // under a framed shot the keys follow the view beneath it (LookWithMouse)
        return;
    case State::There:
        DL_LOG_INFO("Main", "--play: walked there in %d frames", step.frames);
        break;
    case State::Held:
        DL_LOG_WARN("Main", "--play: she stands still at %.2f %.2f %.2f, before point %zu of %zu", feet.x, feet.y, feet.z, step.point, points);
        break;
    }
    input::SetPlayedKey('W', false);
}

void TownSession::PlayReports(const Frame& frame)
{
    while (const script::Step* step = m_run.NextReport())
    {
        const std::wstring state = StateText(frame, L"fixed step", L"");
        std::string utf8(static_cast<std::size_t>(WideCharToMultiByte(CP_UTF8, 0, state.c_str(), -1, nullptr, 0, nullptr, nullptr)), '\0');
        WideCharToMultiByte(CP_UTF8, 0, state.c_str(), -1, utf8.data(), static_cast<int>(utf8.size()), nullptr, nullptr);
        std::fprintf(m_playOut, "%d %s | %s\n", m_run.Frame(), step->label.c_str(), utf8.c_str());
        std::fflush(m_playOut); // a run that crashes later still leaves what it saw
        DL_LOG_INFO("Main", "--play: report %s", step->label.c_str()); // tools/playthrough.py cuts the log of a long run by it
    }
}

void TownSession::SetMeasure(double seconds)
{
    m_measureSeconds = std::max(0.5, seconds);
}

void TownSession::HoldSwitch(const scene::Scenery& target)
{
    // WHY 0.2: the circle then covers about a third of the screen: both sceneries are in sight, neither one nearly all
    m_gpu.models.HoldRipple(target, 0.2f);
}

void TownSession::SetDone(const std::string& name)
{
    if (m_things.Force(name, m_moments, m_traces) < 0)
    {
        DL_LOG_WARN("Main", "--done: the town has no thing %s to do", name.c_str());
        return;
    }
    DL_LOG_INFO("Main", "--done: %s is done", name.c_str());
}

void TownSession::SetShot(const std::string& path, int frames)
{
    m_shotPath = path;
    m_shotFrames = std::max(1, frames);
    m_frameIndex = 0;
    SetSoundVolumes(); // silent from here on
}

bool TownSession::RecoverDevice(bool resetTest)
{
    if (resetTest)
    {
        DL_LOG_INFO("Main", "F9: the GPU objects are made again (test)"); // asked for: not a warning (tools/check.py counts those)
    }
    else
    {
        DL_LOG_WARN("Main", "the device is lost: making it again");
    }
    ++m_recoveries;
    if (m_recoveries > kMaxRecoveries || !m_gpu.Recover(m_window, m_config, m_adapter))
    {
        DL_LOG_ERROR("Main", "the device could not be made again (loss %d of this session)", m_recoveries);
        if (IsWindowVisible(m_window.Handle()) != FALSE) // a shot or a played run has nobody at the screen to press OK
        {
            MessageBoxA(m_window.Handle(), "The graphics device was lost and could not be recovered. See logs/dual.log",
                        "DualLayer", MB_OK | MB_ICONERROR);
        }
        return false;
    }
    StartPhotos();
    DL_LOG_INFO("Main", "recovered (%d of at most %d)", m_recoveries, kMaxRecoveries);
    m_last = Counter();
    return true;
}

void TownSession::ReloadConfig()
{
    LoadConfig(m_config, m_camera);
    m_gpu.models.LoadRipple(m_config);
    m_gpu.models.LoadLighting(m_config);
    m_gpu.models.ReloadShaders(); // a shader that does not compile keeps the old ones (the log says why)
    m_gpu.overlay.ReloadShaders(m_gpu.device->GetDevice());
    m_gpu.finder.ReloadShaders(m_gpu.device->GetDevice());
    StartPhotos(); // in the new light
    m_scene.SetSettings(photo::ReadViewfinder(m_config));
    m_sightSettings = sight::ReadSightSettings(m_config);
    m_book.SetSettings(notepage::ReadNotebookSettings(m_config), help::ReadHelpSettings(m_config));
    LoadTalks();
    m_menu.SetVolumes(menu::LoadSettingsFile(m_settingsFile, sound::ReadVolumes(m_config)));
    SetSoundVolumes();
    LogShaderCache();
    m_gpu.device->SetVsync(m_config.GetBool("render", "vsync", true));
    ApplyPlayerConfig(m_config, m_player);
    m_collide = m_config.GetBool("collision", "enabled", true);
    m_walk = m_config.GetBool("player", "walk", true);
}

// WHY a longest frame: after a hitch or a minimised window the whole pause would be one step, and what moves by speed times time (a pushed block, Sora on
// her way) would be past a wall or at its end. The game stands still for the rest of the pause instead.
double TownSession::NextFrameSeconds()
{
    const std::int64_t now = Counter();
    const double seconds = static_cast<double>(now - m_last) / static_cast<double>(m_frequency);
    m_last = now;
    return std::min(seconds, kLongestFrame);
}

bool TownSession::Orbiting() const
{
    return m_walk && m_collide && !m_fromEye && m_config.GetBool("player", "third_person", true);
}

void TownSession::LookWithMouse(float notches, float dt)
{
    constexpr float kMouseStill = 0.15f; // UNITS: seconds the hand has rested since a shot began, before a turn breaks the shot off
    if (m_film.Active()) // the player's own view goes on under the film's, so she walks and raises the camera as she would without it
    {
        const CameraPose& own = m_film.Under();
        m_camera.SetPose(own.eye, own.yaw, own.pitch);
    }
    if (m_finderWarm > 0.0f) // the player turns the own aim, not the settled view: turning away leaves the match
    {
        m_camera.SetPose(m_aimPose.eye, m_aimPose.yaw, m_aimPose.pitch);
    }
    const bool framed = m_shot.Active();
    if (framed) // under a framed shot the mouse turns the player's own view, and any turn hands that view back at once
    {
        m_camera.SetPose(m_followPose.eye, m_followPose.yaw, m_followPose.pitch);
    }
    // the wheel moves the follow camera nearer or farther (scene/FollowCamera.h Zoom); it is not a turn, so a framed
    // shot keeps going
    if (notches != 0.0f)
    {
        m_viewDistance = follow::Zoom(FollowSettingsFrom(m_config), m_viewDistance, notches);
    }
    long mouseDx = 0;
    long mouseDy = 0;
    m_window.ConsumeMouseDelta(mouseDx, mouseDy);
    if (mouseDx == 0 && mouseDy == 0)
    {
        m_mouseStill += dt;
        return;
    }
    if (framed && (m_beat.Locked() || m_passage.Climbs()))
    {
        return; // she cannot walk: the scene has the view too, and a hand resting on the mouse does not end it
    }
    if (framed)
    {
        if (m_mouseStill < kMouseStill)
        {
            m_mouseStill = 0.0f;
            return; // the hand was turning as the shot began: it has not seen it yet
        }
        m_shot.Release();
    }
    m_talkView.HandBack(); // the view is the player's from the first turn on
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
    // WHY not in the story: F lies beside E, and one slip took walking, talks and E away with no word on the screen
    const bool workshop = focused && !m_story;
    if (input::PressedOnce('Z', m_wireDown, workshop))
    {
        m_gpu.models.ToggleWireframe();
    }
    if (input::PressedOnce('X', m_detailDown, workshop))
    {
        m_gpu.models.CycleDetail();
    }
    if (input::PressedOnce(VK_F8, m_layerDown, workshop))
    {
        m_gpu.models.ToggleLayer();
    }
    if (input::PressedOnce('N', m_collideDown, workshop))
    {
        m_collide = !m_collide;
        DL_LOG_INFO("Main", "collision %s", m_collide ? "on" : "off");
    }
    if (input::PressedOnce('F', m_walkDown, workshop))
    {
        m_walk = !m_walk;
        DL_LOG_INFO("Main", "movement: %s", m_walk ? "walk" : "fly");
    }
    frame.turnOverPressed = input::PressedOnce(VK_SPACE, m_turnOverDown, focused);
    if (input::PressedOnce(VK_CONTROL, m_strollDown, focused))
    {
        m_stroll = !m_stroll; // Ctrl: walk or jog, until pressed again (Shift still sprints)
        DL_LOG_INFO("Main", "pace: %s", m_stroll ? "walk" : "jog");
    }
    frame.usePressed = input::PressedOnce('E', m_useDown, focused); // walking: a thing; in the map: a marker
    frame.resetPressed = input::PressedOnce('R', m_resetDown, focused);
    if (input::PressedOnce('L', m_lightDown, workshop))
    {
        // everything, no shadows, no lamps, only the shadow, only the lamps, the plain light (no style)
        m_lightView = (m_lightView + 1) % Models::kDebugViewCount;
        m_gpu.models.SetDebugView(m_lightView);
        DL_LOG_INFO("Main", "light: %s", kLightViewNames[m_lightView]);
    }
    // the buttons of the mouse count while the game has the mouse; the click that hands it over is not a shutter
    const bool mouse = m_run.Active() || m_mouseReady;
    const bool shutter = input::PressedOnce(VK_LBUTTON, m_shutterDown, focused); // read always: it remembers the button
    frame.raiseHeld = focused && mouse && input::IsDown(VK_RBUTTON);
    frame.shutterPressed = shutter && mouse;
    frame.returnHeld = focused && input::IsDown(VK_TAB);
    frame.useHeld = focused && input::IsDown('E');
    m_mouseReady = m_window.MouseCaptured();
    frame.walking = m_walk && m_collide;
    frame.thirdPerson = !m_fromEye && m_config.GetBool("player", "third_person", true);
    frame.orbit = Orbiting();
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

/// The line read goes after its time, with the moment it was read in, as the camera comes to the eye, and as she walks on.
void TownSession::KeepWords(const Frame& frame)
{
    const bool stays = frame.solidState == m_wordsState && AtEye() < 0.5f && !WalkedOff(m_wordsAt, m_player.Feet());
    m_wordsLeft = stays ? std::max(0.0f, m_wordsLeft - frame.dt) : 0.0f;
    m_wordsState = frame.solidState;
}

void TownSession::MoveBody(const Frame& frame)
{
    const Vec3 before = m_player.SolidFeet();
    WalkAndUse(frame);
    StepRoundPeople(before, frame);
    KeepFromSora(before);
    ReturnFromFall(frame);
    PlaceEye(frame);
}

void TownSession::LookForStair(const Frame& frame)
{
    constexpr float kLook = 0.6f; // UNITS: metres over and under her feet
    const Vec3 feet = m_player.Feet();
    const float dx = std::sin(m_avatarYaw);
    const float dz = std::cos(m_avatarYaw);
    const auto tread = [&](float along)
    {
        float y = 0.0f;
        return m_moments.TreadAt(feet.x + dx * along, feet.z + dz * along, feet.y + kLook, feet.y - kLook, y);
    };
    const auto ramp = [&](float along, float& y)
    {
        constexpr float kRamp = kLook + town::StairAhead::kAhead;
        return m_moments.FloorAt(feet.x + dx * along, feet.z + dz * along, feet.y + kRamp, feet.y - kRamp, frame.solidState, y);
    };
    m_stair.Update(m_player.Grounded(), m_gaitSpeed, frame.dt, tread, ramp);
}

float TownSession::StairShare(int gait) const
{
    const Player::Settings& pace = m_player.GetSettings();
    const float level = gait == 0 ? pace.strollSpeed : pace.walkSpeed * (gait == 2 ? pace.sprintMultiplier : 1.0f);
    return m_stair.Pace(level, m_gpu.PlayerStairSpeed(gait, m_stair.Share(), m_stair.Going()));
}

void TownSession::WalkAndUse(const Frame& frame)
{
    if (m_passage.Carries())
    {
        m_player.Carry(m_passage.Feet()); // on a ladder
        m_avatarYaw = m_passage.Taken().from.yaw;
        return;
    }
    const bool sinking = m_wayBack.Sinking();
    if (Shoving(frame, sinking))
    {
        return; // the hands are on a thing to push: the body goes with it, it does not walk
    }
    Player::Input move;
    const bool atWork = AtWork(); // her feet are not the player's: up to the knot or the lantern, then still
    const float up = m_lanternWork.Busy() ? m_lanternWork.Pace(m_player.Feet()) : m_knotWork.WalksUp() ? 1.0f : 0.0f;
    move.moveForward = atWork ? up : sinking ? 0.0f : frame.keys.moveForward;
    move.moveRight = sinking || atWork ? 0.0f : frame.keys.moveRight;
    const bool aiming = m_scene.Camera().Reach() > 0.0f; // the camera in her hands: small steps, nothing opened
    move.sprint = frame.focused && input::IsDown(VK_SHIFT) && !sinking && !aiming && !atWork && m_config.GetBool("player", "sprint", true);
    move.stroll = m_stroll || aiming || atWork;
    move.heading = m_avatarYaw;
    LookForStair(frame);
    m_player.SetPace(StairShare(move.sprint ? 2 : move.stroll ? 0 : 1));
    const float toWork = m_lanternWork.Busy() ? m_lanternWork.Heading(m_player.Feet()) : atWork ? m_knotWork.Heading(m_player.Feet()) : 0.0f;
    const Vec3 ahead = atWork ? Vec3{std::sin(toWork), 0.0f, std::cos(toWork)} : m_camera.Forward();
    m_player.Update(move, ahead, frame.solidState, frame.dt);
    const Vec3 wish = m_player.Facing();
    // from a stand she turns quickly; moving, her heading and her way (Player::Settings::turnRate) bend together
    m_turnsFromStand = m_turnsFromStand || m_player.WalkSpeedNow() < 0.5f;
    const float quick = m_config.GetFloat("motion", "turn_rate_max", 720.0f) * 0.017453293f; // render/ClipStates.h
    const float most = m_turnsFromStand ? quick : std::min(quick, m_player.GetSettings().turnRate);
    const float rise = m_config.GetFloat("motion", "turn_rise_seconds", 0.05f);
    if (wish.x * wish.x + wish.z * wish.z > 0.5f)
    {
        const float targetYaw = std::atan2(wish.x, wish.z);
        m_avatarYaw = TurnHeading(m_avatarYaw, targetYaw, frame.dt, 22.0f, most, rise, m_avatarTurn);
        m_avatarLeft = std::remainder(targetYaw - m_avatarYaw, 6.2831853f);
        m_turnsFromStand = m_turnsFromStand && std::fabs(m_avatarLeft) > 0.15f;
    }
    else if (atWork)
    {
        m_avatarYaw = TurnHeading(m_avatarYaw, toWork, frame.dt, 14.0f, most, rise, m_avatarTurn);
    }
    else if (m_talk.Running())
    {
        // she stands and talks: to the other one, whichever way she came from
        const Vec3 feet = m_player.Feet();
        m_avatarYaw = TurnHeading(m_avatarYaw, std::atan2(m_talk.At().x - feet.x, m_talk.At().z - feet.z), frame.dt, 6.0f, most, rise, m_avatarTurn);
    }
    else
    {
        m_avatarTurn = 0.0f;
        m_avatarLeft = 0.0f;
    }
    if (frame.usePressed && !sinking && !aiming)
    {
        m_wordsAt = m_player.Feet();
        const std::string read =
            HandleUse(m_town, m_things, m_traces, m_moments, m_player, frame.solidState, m_words, m_wordsLeft);
        if (read == kChurchBoard && m_scene.Progress().Set(pages::kCopied))
        {
            CopyNames();
        }
        m_readNow = read;
        LookAtSheet(read);
    }
}

bool TownSession::Shoving(const Frame& frame, bool sinking)
{
    if (!m_shove.Holding())
    {
        // E at a thing to push, before the storm: grip it, the body square in front of the face
        if (!frame.usePressed || sinking || m_scene.Camera().Reach() > 0.0f || !scene::IsIntact(frame.solidState) || !m_player.Grounded())
        {
            return false;
        }
        const int which = m_things.Reachable(m_player.Feet(), frame.solidState);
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
        m_player.Carry(at);
        m_avatarYaw = std::atan2(m_shove.Axis().x, m_shove.Axis().z);
        m_gpu.playerLean.Restart(); // put at the face and turned to it, not walked there (render/Lean.h)
        DL_LOG_INFO("Stage", "%s: gripped", m_town.things[static_cast<std::size_t>(which)].name.c_str());
        return true; // the E that gripped is spent: read again below, it would let go in the same frame
    }
    // E or the night after the storm lets go (a thing settling onto its goal gets there first)
    const bool letGo = frame.usePressed || !scene::IsIntact(frame.solidState) || sinking;
    if (letGo && !m_shove.Settling())
    {
        m_shove.Drop();
        DL_LOG_INFO("Stage", "let go");
        return frame.usePressed; // E is spent
    }
    // the way the player steers, on the ground, from the camera (as Player::Update reads it)
    const Vec3 f = m_camera.Forward();
    const float len = std::sqrt(f.x * f.x + f.z * f.z);
    const Vec3 fwd = len > 1.0e-4f ? Vec3{f.x / len, 0.0f, f.z / len} : Vec3{0.0f, 0.0f, 1.0f};
    const Vec3 right{fwd.z, 0.0f, -fwd.x};
    const Vec3 wish{fwd.x * frame.keys.moveForward + right.x * frame.keys.moveRight, 0.0f,
                    fwd.z * frame.keys.moveForward + right.z * frame.keys.moveRight};
    const town::Shove::Out out = m_shove.Update(frame.dt, wish, m_things, m_moments, m_traces, town::BodyOf(m_player), m_player.SolidFeet());
    m_player.Carry(out.feet);
    m_moveTold = m_moveTold || out.moved;
    if (out.opened)
    {
        m_words = m_things.Text();
        m_wordsAt = m_player.Feet();
        m_wordsLeft = WordsSeconds(m_words);
        DL_LOG_INFO("Stage", "%s: done", m_town.things[static_cast<std::size_t>(m_shove.Thing())].name.c_str());
        m_shove.Drop(); // it stands for good: her hands are free
        return true;
    }
    m_avatarYaw = std::atan2(m_shove.Axis().x, m_shove.Axis().z);
    return true;
}

void TownSession::ReturnFromFall(const Frame& frame)
{
    town::WayBack::Body body;
    body.feet = m_player.SolidFeet();
    body.grounded = m_player.Grounded();
    body.inWater = m_town.Submerged(m_player.Feet());
    body.lost = m_player.Feet().y < m_town.sea - 3.0f || m_player.JustRespawned();
    body.asked = frame.resetPressed;
    const bool wasSinking = m_wayBack.Sinking();
    const bool back = m_wayBack.Update(body, frame.dt);
    if (!wasSinking && m_wayBack.Sinking())
    {
        DL_LOG_INFO("Main", "into the water");
    }
    if (back)
    {
        const Vec3 safe = m_wayBack.Safe();
        m_shove.Drop();
        m_knotWork.Stop(); // R sets her back in one frame, with no sinking before it: what her hands were at is not done
        m_lanternWork.Stop();
        m_player.SetSpawn(safe);
        m_player.Respawn();
        m_landDip = 0.0f;
        m_boom = 0.0f;
        m_eyeFollow.Reset(m_player.Eye().y);
        m_gaitSpeed = 0.0f;
        m_gpu.playerLean.Restart(); // the speed drops to 0 in one frame: a braking the body never did
        if (!frame.resetPressed)
        {
            DL_LOG_INFO("Main", "fell: back at the %s", m_town.NearestPlace(safe.x, safe.z));
        }
    }
    // the last place on a way that it stood still on, out of the water, standing in all four prop states: a return there
    // never ends in a wall or in the air, whichever the screen shows by then, and never below a wall that it cannot climb
    const auto safeHere = [this]
    {
        bool safe = m_town.OnStreet(m_player.SolidFeet());
        for (int state = 0; state < scene::kStateCount && safe; ++state)
        {
            safe = FitsInTown(m_player, m_moments, m_town, state) &&
                   m_moments.Supports(m_player.Feet(), m_player.GetSettings().radius, state);
        }
        return safe;
    };
    m_wayBack.Stand(m_player.Feet(), m_player.Grounded(), frame.dt, safeHere);
}

void TownSession::PlaceEye(const Frame& frame)
{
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
    follow::Settings s = FollowSettingsFrom(m_config);
    // the wheel's distance, held to the range of the config (it may have changed under F5) and eased, is this frame's
    m_viewDistance = follow::Zoom(s, m_viewDistance, 0.0f);
    m_viewEased += (m_viewDistance - m_viewEased) * (1.0f - std::exp(-s.zoomEase * frame.dt));
    s.distance = m_viewEased;
    // the camera holds the pitch it looks at; the player's own pitch is that plus the swing of the last frame, so the
    // mouse keeps turning what the player turned and the swing never piles up
    const float playerPitch = std::clamp(m_camera.Pitch() + m_swing, s.pitchMin, s.pitchMax);
    const float yaw = m_talkView.Yaw(m_camera.Yaw(), m_talk.Running() && frame.orbit, frame.dt);
    if (frame.orbit)
    {
        const int left = m_gpu.models.OnScreen().state; // during a ripple the state that is left; else the solid one
        Vec3 pivot = m_talkView.Middle(eye, m_talk.Running(), m_talk.At(), frame.dt);
        pivot.y -= s.pivotDrop;
        // how far the wall pulls the camera in along the player's own view, eased: the swing and the lens follow it
        // (docs/DESIGN.md 3.7). Measured along the player's view and not the swung one, so that swinging up never
        // changes the measure that made it swing.
        const Vec3 level{pivot.x, pivot.y + follow::Lift(s, s.distance, follow::RestFovDeg(s)), pivot.z};
        const float levelClear = town::CameraClearDistance(m_moments, level, follow::Forward(yaw, playerPitch),
                                                           s.distance, frame.solidState, left);
        m_pull += (follow::Pull(s, levelClear) - m_pull) * (1.0f - std::exp(-s.pullEase * frame.dt));
        m_fovDeg = follow::FovDeg(s, m_pull);
        const float viewPitch = follow::ViewPitch(s, playerPitch, m_pull);
        m_swing = playerPitch - viewPitch;
        // the orbit centre is lifted over the pivot so the head sits under the centre of the frame (the boom of the
        // last frame: the lift is a few centimetres, a frame late is not seen)
        const Vec3 centre{pivot.x, pivot.y + follow::Lift(s, m_boom, m_fovDeg), pivot.z};
        const Vec3 direction = follow::Forward(yaw, viewPitch);
        const float clear =
            town::CameraClearDistance(m_moments, centre, direction, s.distance, frame.solidState, left);
        m_boom = (std::min)(clear, m_boom + 10.0f * frame.dt);
        m_camera.SetPose(town::Along(centre, direction, -m_boom), yaw, viewPitch);
    }
    else
    {
        m_pull = 0.0f;
        m_swing = 0.0f;
        m_fovDeg = m_fromEye ? photo::kFinderFovDeg : follow::FreeFovDeg(s); // the wheel's lens belongs to the orbit; returning, it is as it was
        m_camera.SetPose(eye, yaw, playerPitch);
    }
    if (const float raised = AtEye(); raised > 0.0f)
    {
        // the camera goes to her eye: from the orbit in a straight line, turned back to where the player looks
        const Vec3 from = m_camera.Position();
        m_swing *= 1.0f - raised;
        m_fovDeg += (photo::kFinderFovDeg - m_fovDeg) * raised;
        m_camera.SetPose({from.x + (eye.x - from.x) * raised, from.y + (eye.y - from.y) * raised, from.z + (eye.z - from.z) * raised},
                         yaw, playerPitch - m_swing);
        if (raised >= 1.0f)
        {
            m_avatarYaw = yaw; // not seen now; lowered, she faces what she looked at
        }
        // At a match the view settles onto the photo's spot. WHY: the match allows 1.2 m, and at that distance the railing
        // in front of her is far off its place in the photo while the harbour lines up; settled, both do, and the shutter
        // changes the moment without a jump of the picture. The body stays where it stands.
        m_aimPose = {m_camera.Position(), m_camera.Yaw(), m_camera.Pitch()};
        if (m_finderWarm > 0.0f)
        {
            const CameraPose view = Mix(m_aimPose, m_finderPose, m_finderWarm * raised);
            m_camera.SetPose(view.eye, view.yaw, view.pitch);
        }
    }
    if (m_shot.Active()) // a framed shot (scene/FramedShot.h): the follow pose is kept under it, the view mixed toward it
    {
        m_shot.Update(frame.dt);
        m_followPose = {m_camera.Position(), m_camera.Yaw(), m_camera.Pitch()};
        const CameraPose view = m_shot.View(m_followPose);
        m_camera.SetPose(view.eye, view.yaw, view.pitch);
    }
    MoveFilmCamera(frame.dt);
    // what E may be offered: only what this picture shows (scene/Picture.h)
    m_picture = {m_camera.Position(), m_camera.Yaw(), m_camera.Pitch(), m_fovDeg,
                 static_cast<float>(m_gpu.device->Width()) / static_cast<float>(m_gpu.device->Height())};
    m_things.SeenFrom(m_picture);
}

void TownSession::MoveFilmCamera(float dt)
{
    if (!m_film.Active())
    {
        return;
    }
    const CameraPose view = m_film.View({m_camera.Position(), m_camera.Yaw(), m_camera.Pitch()}, dt);
    m_camera.SetPose(view.eye, view.yaw, view.pitch);
}

void TownSession::PushFlyingCamera(const Frame& frame)
{
    // flying with collision: the camera is a ball pushed out of the town
    Vec3 c = m_camera.Position();
    // the same ball as the walking body: [collision] radius, its default in scene/Player.h
    const float radius = std::clamp(m_config.GetFloat("collision", "radius", Player::Settings{}.radius), 0.05f, 1.0f);
    if (m_moments.PushOut(c, radius, frame.solidState) > 0.0f)
    {
        m_camera.SetPose(c, m_camera.Yaw(), m_camera.Pitch());
    }
}

} // namespace dl
