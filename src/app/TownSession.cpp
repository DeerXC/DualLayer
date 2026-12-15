// TownSession.cpp - TownSession (app/TownSession.h): the start, the frame loop, the keys, the switch, the camera and
// the body. The map and the notebook are in TownSessionMap.cpp, the picture and the title bar in TownSessionDraw.cpp,
// the free rules of the town in TownRules.cpp.
#include "app/TownSession.h"

#include "app/AppConfig.h"
#include "app/Input.h"
#include "app/TownRules.h"
#include "core/Log.h"
#include "core/Text.h"
#include "render/Projection.h"
#include "scene/FollowCamera.h"
#include "scene/Lamps.h"
#include "scene/TownEffects.h"
#include "scene/TownPlayer.h"
#include "scene/Words.h"

#include <algorithm>
#include <cmath>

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
        if (!m_play.empty())
        {
            PlayInput(); // before any key is read: the script's keys of this frame
        }
        // a played run has no focus to ask for (its window is hidden): its keys are the script's alone
        frame.focused = !m_play.empty() || GetForegroundWindow() == m_window.Handle();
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
        if (!m_shotPath.empty() || !m_play.empty())
        {
            frame.seconds = kShotStepSeconds; // the same time in every run (SetShot, SetPlay)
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
        if (!m_play.empty())
        {
            PlayReports(frame);
            ++m_playFrame;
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
    if (m_playOut != nullptr)
    {
        std::fclose(m_playOut);
    }
}

bool TownSession::SetPlay(std::vector<script::Step> steps, const std::string& outPath)
{
    if (fopen_s(&m_playOut, outPath.c_str(), "wb") != 0 || m_playOut == nullptr)
    {
        m_playOut = nullptr;
        return false;
    }
    m_play = std::move(steps);
    input::SetPlayed();
    return true;
}

void TownSession::PlayInput()
{
    for (; m_playInput < m_play.size() && m_play[m_playInput].frame <= m_playFrame; ++m_playInput)
    {
        const script::Step& step = m_play[m_playInput];
        switch (step.kind)
        {
        case script::Step::Kind::Down:
        case script::Step::Kind::Up:
            input::SetPlayedKey(step.key, step.kind == script::Step::Kind::Down);
            break;
        case script::Step::Kind::Resize:
            m_window.ResizeClient(step.width, step.height); // WM_SIZE now: the resize of this frame (ConsumeResized)
            break;
        case script::Step::Kind::Close:
            m_window.Close(); // the next PumpMessages ends the loop, as the close button does
            break;
        case script::Step::Kind::Report:
            break; // after the frame is drawn (PlayReports)
        }
    }
}

void TownSession::PlayReports(const Frame& frame)
{
    for (; m_playReport < m_play.size() && m_play[m_playReport].frame <= m_playFrame; ++m_playReport)
    {
        const script::Step& step = m_play[m_playReport];
        if (step.kind != script::Step::Kind::Report)
        {
            continue;
        }
        const std::wstring state = StateText(frame, L"fixed step", L"");
        std::string utf8(static_cast<std::size_t>(WideCharToMultiByte(CP_UTF8, 0, state.c_str(), -1, nullptr, 0, nullptr, nullptr)), '\0');
        WideCharToMultiByte(CP_UTF8, 0, state.c_str(), -1, utf8.data(), static_cast<int>(utf8.size()), nullptr, nullptr);
        std::fprintf(m_playOut, "%d %s | %s\n", m_playFrame, step.label.c_str(), utf8.c_str());
        std::fflush(m_playOut); // a run that crashes later still leaves what it saw
    }
}

void TownSession::SetMeasure(double seconds)
{
    m_measureSeconds = std::max(0.5, seconds);
}

void TownSession::HoldSwitch()
{
    // WHY 0.2: the circle then covers about a third of the screen: both moments are in sight, neither one nearly all
    m_gpu.models.HoldRipple(0.2f);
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
    if (resetTest)
    {
        DL_LOG_INFO("Main", "F9: the GPU objects are made again (test)"); // asked for: not a warning (tools/check.ps1 counts those)
    }
    else
    {
        DL_LOG_WARN("Main", "the device is lost: making it again");
    }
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
    m_gpu.models.LoadRipple(m_config);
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
    // the same ball as the walking body: [collision] radius, its default in scene/Player.h
    const float radius = std::clamp(m_config.GetFloat("collision", "radius", Player::Settings{}.radius), 0.05f, 1.0f);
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

} // namespace dl
