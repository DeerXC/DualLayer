// TownSessionInput.cpp - TownSession: what the player asks for in a frame (the keys, the mouse), and the played run that asks in their place
// (app/Script.h). A key held as she moves is read where she is moved (WalkAndUse); the keys of the map, the menus and a talk are read by theirs.
#include "app/TownSession.h"

#include "app/Input.h"
#include "app/TownRules.h"
#include "core/Log.h"
#include "scene/FollowCamera.h"

#include <algorithm>
#include <fstream>
#include <share.h>

namespace dl
{

namespace
{

} // namespace

void TownSession::ReadKeys(Frame& frame)
{
    const bool focused = frame.focused;
    frame.keys = focused ? input::ReadCameraKeys() : CameraInput{};
    if (const pad::Stick walk = m_pad.Walk(); pad::Length(walk) > 0.0f)
    {
        frame.keys.moveForward = walk.y;
        frame.keys.moveRight = walk.x;
    }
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
    if (input::PressedOnce(VK_F8, m_stormDown, workshop))
    {
        m_gpu.models.ToggleStorm();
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
    const bool mouse = m_run.Active() || m_mouseReady || pad::Named(); // the triggers of a controller need no mouse
    const bool shutter = input::PressedOnce(VK_LBUTTON, m_shutterDown, focused); // read always: it remembers the button
    const bool right = input::IsDown(VK_RBUTTON);
    m_backSpent = m_backSpent && right;
    frame.backPressed = m_window.ConsumeBackClick() && focused;
    frame.raiseHeld = focused && mouse && right && !m_backSpent;
    frame.shutterPressed = shutter && mouse;
    frame.returnHeld = focused && input::IsDown(VK_TAB);
    frame.useHeld = focused && input::IsDown('E');
    m_mouseReady = m_window.MouseCaptured();
    frame.walking = m_walk && m_collide;
    frame.thirdPerson = !m_fromEye && m_config.GetBool("player", "third_person", true);
    frame.orbit = Orbiting();
}

void TownSession::SpendBack(Frame& frame)
{
    m_backSpent = true;
    frame.backPressed = false;
    frame.raiseHeld = false;
}

void TownSession::GoOnByClick(Frame& frame)
{
    if (InMenu() || m_book.IsOpen() || frame.raiseHeld || m_scene.Camera().Reach() > 0.0f || (!m_beat.Prompt().empty() && m_beat.Prompt() != "use"))
    {
        return; // the button is the pointer's, or the shutter's
    }
    const bool photos = m_fan.Raised(); // Space turns the photo over
    frame.onPressed = frame.shutterPressed || (frame.turnOverPressed && !photos);
    // WHY only where E can mean nothing else: in play a click that opened doors and untied lines would be spent by accident
    const bool waits = photos || m_talk.Running();
    if (waits || (m_beat.Locked() && m_beat.Prompt() == "use"))
    {
        frame.usePressed = frame.usePressed || frame.onPressed;
        frame.shutterPressed = frame.shutterPressed && !frame.onPressed;
        frame.turnOverPressed = frame.turnOverPressed && !frame.onPressed;
    }
    frame.useHeld = frame.useHeld || (waits && frame.focused && input::IsDown(VK_LBUTTON)); // the cap of E is filled for either
}

void TownSession::LookWithMouse(float notches, float dt)
{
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
    const pad::Stick stick = pad::Turn(m_pad.Look(), dt, m_scene.Camera().Reach() > 0.0f);
    if (mouseDx == 0 && mouseDy == 0 && pad::Length(stick) == 0.0f)
    {
        m_mouseStill += dt;
        return;
    }
    if ((framed || m_look.Active()) && SceneHoldsView())
    {
        return; // she cannot walk: the scene has the view too, and a hand resting on the mouse does not end it
    }
    const bool rested = m_mouseStill >= view::Glance::kRests;
    m_mouseStill = 0.0f;
    if (m_look.Looks() || (framed && rested)) // a hand that was turning as a shot began has not seen it yet: it turns the view beneath
    {
        m_looksDeclined = m_look.Looks() && m_beat.Playing();
        LetViewGo();
    }
    m_talkView.HandBack(); // the view is the player's from the first turn on
    const menu::Choices chosen = m_menus ? m_menu.Chosen() : menu::ReadChoices(m_config);
    const float sensitivity = chosen.mouseSpeed;
    const float invert = chosen.invertY ? -1.0f : 1.0f;
    const float turn = static_cast<float>(mouseDx) * sensitivity + stick.x;
    m_heldWay.ByHand(turn);
    m_camera.SetPose(m_camera.Position(), m_camera.Yaw() + turn,
                     m_camera.Pitch() + invert * (stick.y - static_cast<float>(mouseDy) * sensitivity));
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
    const bool free = !m_beat.Locked() && !m_gpu.models.Switching() && !m_wayBack.Sinking();
    if (!m_run.Look(free))
    {
        DL_LOG_ERROR("Main", "--play: she was not let go in the wait at frame %d", m_run.Frame());
    }
    while (const script::Step* due = m_run.NextInput())
    {
        const script::Step& step = *due;
        switch (step.kind)
        {
        case script::Step::Kind::Down:
        case script::Step::Kind::Up:
            input::SetPlayedKey(step.key, step.kind == script::Step::Kind::Down);
            if (step.key == VK_RBUTTON && step.kind == script::Step::Kind::Down)
            {
                m_window.PlayBackClick();
            }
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
        case script::Step::Kind::Pad:
            m_playedPad = {static_cast<std::uint32_t>(step.width), {step.place[0], step.place[1]}, {step.place[2], step.place[3]}};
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
        case script::Step::Kind::Speech:
            m_playedSpeech = step.width == 1;
            break;
        case script::Step::Kind::Wait:    // the run's own (PlayedRun::Look)
        case script::Step::Kind::Overlay: // a state of the run (PlayedRun::Overlay)
        case script::Step::Kind::Report:
        case script::Step::Kind::Costs:
        case script::Step::Kind::Picture: // all once the frame is drawn (PlayReports, Render)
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
        if (!m_look.Active()) // else the view is turned to something, and she walks on her way under it
        {
            m_camera.SetPose(m_camera.Position(), step.yaw, m_camera.Pitch());
            m_walkTurns = true;
        }
        m_heldWay.Point(m_camera.Yaw(), step.yaw);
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
        if (step->kind == script::Step::Kind::Costs)
        {
            std::fprintf(m_playOut, "%d %s costs | %s\n", m_run.Frame(), step->label.c_str(), CostText().c_str());
            std::fflush(m_playOut);
            continue;
        }
        const std::wstring state = StateText(frame, L"fixed step", L"");
        std::string utf8(static_cast<std::size_t>(WideCharToMultiByte(CP_UTF8, 0, state.c_str(), -1, nullptr, 0, nullptr, nullptr)), '\0');
        WideCharToMultiByte(CP_UTF8, 0, state.c_str(), -1, utf8.data(), static_cast<int>(utf8.size()), nullptr, nullptr);
        std::fprintf(m_playOut, "%d %s | %s\n", m_run.Frame(), step->label.c_str(), utf8.c_str());
        std::fflush(m_playOut); // a run that crashes later still leaves what it saw
        DL_LOG_INFO("Main", "--play: report %s", step->label.c_str()); // tools/playthrough.py cuts the log of a long run by it
    }
}

} // namespace dl
