// TownSession.h - the town, walked: one session from the first frame to the close of the window.
// Frame:    PumpMessages > (lost device: Recover) > (F5: reload the config and the shaders) > (resize) > mouse and keys > the map (M) >
//           the switch through the LayerGuard > the camera > the body (walk, use, water, fall, return) > the guidance
//           and the map memory > the objects of the frame > render [GPU event "Frame" > "Opaque.Models" > "Overlay"] >
//           Present > the title bar
// Owns:     the solid of both moments (scene/TriMesh.h) with and without the circle of the lantern, the walking body,
//           the lantern, the things that change and their traces, the guard of the switch, the guidance, what the
//           player has seen of the map and the markers they left, and the state of the camera and of the avatar.
// Borrows:  the window, the GPU objects, the config, the camera and the town (they outlive the session).
// Keys:     W A S D move, the mouse turns (click into the window to capture it; Esc gives it back, a second Esc quits),
//           the arrow keys turn as well, Ctrl turns walking on and off (else a jog), Shift sprints, Space jumps (one height, and no climb), Tab switches the moment (A, the past <-> B, the present), E opens a thing of the past or
//           sets the lantern down / takes it up, H asks the lantern for more help (docs/DESIGN.md 10.3), L looks at the
//           light in parts (everything, no shadows, no lamps, only the shadow of the sun, only the lamps, plain:
//           docs/DESIGN.md 6.3), M opens the map (docs/DESIGN.md 10.4), R goes back to the last place the body stood
//           still on, F5 reloads config/default.ini and compiles the shaders again, F walking / flying, N collision on / off, Z wireframe, X the next
//           level of detail, Q / E down / up (flying). F9 (only with [debug] device_reset_key = 1) throws the GPU
//           objects away and builds them again: the test of the recovery.
// Map:      M opens two sheets of tracing paper over the frozen game; the mouse is free; Tab turns the other sheet to
//           the top, E puts a marker where the pointer is (or takes the one there away), M or Esc closes it. Time
//           stands still while it is open (the guidance clock too).
// Switch:   a switch that would put the body inside something, or under the water of the other moment, is refused: the
//           ripple opens a little and turns back (scene/LayerGuard.h), and the old moment stays solid meanwhile.
// Camera:   third person by default ([player] third_person): the camera orbits behind the body and is pulled in by the
//           walls (town::CameraClearDistance); pulled in, it swings up and widens its lens (scene/FollowCamera.h). It does not follow a jump exactly: the eye lags while the body rises and
//           falls (scene/EyeFollow.h), so that a jump has height in the picture. A landing lowers the eye for a moment
//           by the length of the fall ([camera] land_dip). The
//           first frame looks where the town file says (spawn yaw and pitch): the heap of the quay, the mast of the
//           wreck and the dark lighthouse (tests/test_firstminute.cpp).
// Overlay:  drawn last (render/Hud.h, render/MapView.h): a dot, the one prompt of the key that does something now, a
//           status line. Lost device: Present reports it, the loop builds device and models again (Gpu::Recover); the
//           moment, the town and the camera stay as they were. After kMaxRecoveries tries the session says so and ends.
// Played:   --play (app/Script.h): the window stays hidden, time goes in fixed steps, the keys come from the script and
//           its reports of the state go to a file (tools/check.ps1 step 4).
// Threading: main thread only. The object is not copied or moved: the solids hold pointers into it.
// Files:    TownSession.cpp (the start, the loop, the keys, the switch, the camera, the body), TownSessionMap.cpp
//           (the map and the notebook), TownSessionDraw.cpp (the draw table, the render, the title bar); the free
//           rules of the town in app/TownRules.h.
#pragma once

#include "app/Gpu.h"
#include "app/Script.h"
#include "core/Config.h"
#include "core/Window.h"
#include "render/MapView.h"
#include "render/OverlayBatch.h"
#include "scene/Camera.h"
#include "scene/FramedShot.h"
#include "scene/Carry.h"
#include "scene/EyeFollow.h"
#include "scene/Guidance.h"
#include "scene/Lantern.h"
#include "scene/LayerGuard.h"
#include "scene/MapMemory.h"
#include "scene/Moments.h"
#include "scene/Notebook.h"
#include "scene/Player.h"
#include "scene/SceneData.h"
#include "scene/Shove.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"

#include <array>
#include <cstdint>
#include <cstdio>
#include <memory>
#include <string>
#include <vector>

namespace dl
{

constexpr const char* kLightViewNames[Models::kDebugViewCount] = {"full",  "no shadow", "no lamps", "shadow",
                                                                  "lamps", "plain"}; // key L: what the picture shows

class TownSession
{
  public:
    TownSession(Window& window, Gpu& gpu, Config& config, Camera& camera, int adapter, const town::TownData& town);
    ~TownSession();
    TownSession(const TownSession&) = delete;
    TownSession& operator=(const TownSession&) = delete;

    /// Runs until the window closes. Returns the exit code: 0, or 1 when the device was lost and could not be made
    /// again.
    int Run();

    /// --shot (main.cpp): every frame advances by exactly 1/60 s instead of the clock, and after `frames` frames the
    /// picture is written to `path` (PNG) and the session ends. WHY the fixed step: the water, the rain and the lamps
    /// move with time, so two runs give the same picture only when time is the same; a refactor of the renderer is
    /// then checked by comparing two shots pixel by pixel (tools/same.py frame).
    void SetShot(const std::string& path, int frames);
    /// --perf (main.cpp): the session ends after `seconds` of the clock (the time runs as in a normal run), so that the
    /// GPU timer and the title bar have settled on the view; main.cpp then reads them. Every frame waits for the next
    /// composition of the desktop (DwmFlush). WHY: the window of --perf is never shown, and the Present of a hidden
    /// window does not wait for the panel, so the frames run as fast as the GPU can (420 to 690 a second on the tested
    /// laptop) and the GPU, never idle, times its passes some per cent slower than in the shown window of a normal
    /// run. Paced to the panel (180 a second there) the GPU times match those of the shown window.
    void SetMeasure(double seconds);
    /// --perf and --shots, the moment S (main.cpp): the switch from A to B stands still part open for the whole run,
    /// both moments on the screen as in every switch.
    void HoldSwitch();
    /// --done NAME: that thing is done in A at the start (scene/Things.h Force).
    void SetDone(const std::string& name);
    /// --play SCRIPT OUT (main.cpp): time goes in fixed steps of 1/60 s, as for a shot; the keys are the script's
    /// (input::SetPlayed), each step happens at its frame, and each report writes the frame, its label and the state
    /// (StateText) as one line of `outPath`. The script's last step closes the window. False if OUT cannot be written.
    bool SetPlay(std::vector<script::Step> steps, const std::string& outPath);
    /// --reset-key: F9 makes every GPU object again, as [debug] device_reset_key = 1 does (tools/check.ps1 tests it).
    void AllowResetKey() { m_resetKeyAllowed = true; }

  private:
    /// What one frame knows: the time, the keys, and what they mean for the body.
    struct Frame
    {
        bool focused = false;      ///< the window is in front: only then do keys count
        float dt = 0.0f;           ///< UNITS: seconds since the last frame
        double seconds = 0.0;      ///< the same as a double (the frame rate)
        CameraInput keys;          ///< the movement keys
        bool jumpPressed = false;  ///< Space went down in this frame
        bool usePressed = false;   ///< E went down
        bool resetPressed = false; ///< R went down
        bool walking = false;      ///< the body walks (not flying, not without collision)
        bool thirdPerson = false;  ///< [player] third_person
        bool orbit = false;        ///< walking in third person: the camera orbits the body
        int solidLayer = 0;        ///< the moment whose solid the body meets now
        Vec3 feetBeforeMove{};     ///< where the feet were before the body moved (the gait of the avatar)
    };

    /// Where and when the body came back to the last place it stood still on (the ring on the floor).
    struct Respawn
    {
        Vec3 at{};
        float since = -1.0f; ///< UNITS: seconds since the last respawn; negative before the first
    };

    // ---- the steps of a frame, in order
    bool RecoverDevice(bool resetTest);
    void ReloadConfig();
    double NextFrameSeconds();
    void LookWithMouse();
    void ReadKeys(Frame& frame);
    void MapKeys(const Frame& frame);
    void BookKeys(const Frame& frame); ///< J: the notebook opens as a page over the view, the game stands still behind it
    void ApplyMapOption(const Frame& frame, int option);
    void OpenMap();
    void CloseMap();
    void PlaceMarker(const Frame& frame);
    MapScene MakeMapScene(const Frame& frame) const;
    void SwitchMoment(const Frame& frame);
    void UpdateCamera(const Frame& frame);
    void MoveBody(const Frame& frame);
    void WalkAndUse(const Frame& frame);
    bool Shoving(const Frame& frame, bool sinking);
    void ReturnFromFall(const Frame& frame);
    void PlaceEye(const Frame& frame);
    void PushFlyingCamera(const Frame& frame);
    void UpdateGuidance(const Frame& frame);
    void BuildDrawTable(const Frame& frame);
    void Render(const Frame& frame);
    void UpdateTitle(const Frame& frame);
    /// The state as the title bar says it after "DualLayer | ": adapter, size, `speed`, `gpuText`, the body, the
    /// layer, the mode, the place, what is held, the notebook, the falls, the light. tools/check.ps1 reads it.
    std::wstring StateText(const Frame& frame, const wchar_t* speed, const wchar_t* gpuText) const;
    /// --play: the steps of the frame `m_playFrame` that come before the keys are read (keys, resize, close).
    void PlayInput();
    /// --play: the reports of the frame `m_playFrame`, after it is drawn.
    void PlayReports(const Frame& frame);
    void PlayEnding(const Frame& frame);

    Window& m_window;
    Gpu& m_gpu;
    Config& m_config;
    Camera& m_camera;
    int m_adapter;
    const town::TownData& m_town;

    // ---- the world
    std::array<town::TriMesh, 2> m_meshes; ///< the solid of the town in A and in B
    town::Moments m_moments;               ///< both moments with the circle of the lantern
    town::Moments m_plain;                 ///< the same without it: where a fall may come back to
    Player m_player;
    town::Lantern m_lantern; ///< carried, or set down in A (scene/Lantern.h)
    town::Things m_things;   ///< the things that change: opened in A, the trace in B (scene/Things.h)
    town::Carry m_carry;     ///< the big things: carried in A, put on slots, aged by the ledger in B (scene/Carry.h)
    town::Shove m_shove;     ///< the hands on a thing to push: gripped, pushed and pulled a cell at a time (scene/Shove.h)
    town::Traces m_traces;
    town::Guidance m_guidance;
    town::MapMemory m_memory;
    town::Notebook m_notebook; ///< what has been found, under the question it belongs to (scene/Notebook.h)
    std::vector<PointLight>
        m_townLamps; ///< the lamps of the town file (for the halos: the renderer keeps its own copy)
    std::vector<PointLight> m_movingLamps; ///< the lantern and the lit lamps of this frame
    LayerGuard m_guard;

    // ---- what is drawn
    static constexpr int kDrawCapacity = 1024;
    std::array<scene::SceneObject, kDrawCapacity> m_drawTable{};
    bool m_tableFullTold = false; ///< the warning of a full draw table is given once
    std::unique_ptr<OverlayBatch> m_hud; ///< WHY on the heap: 5.8 MB, too large for the stack
    Respawn m_respawn;

    // ---- the state of the body
    Vec3 m_safe{};           ///< the last place the body stood still on: where a fall comes back to
    float m_stood = 0.0f;    ///< UNITS: seconds the body has stood on the ground without a break
    float m_sinking = -1.0f; ///< UNITS: seconds left of sinking in water before it comes back; negative: not sinking
    int m_falls = 0;
    float m_landDip = 0.0f; ///< UNITS: metres the eye is lowered by a hard landing
    town::EyeFollow m_eyeFollow; ///< the height of the eye as the camera shows it: it lags a jump (scene/EyeFollow.h)
    float m_avatarYaw = 0.0f; ///< the heading the traveller is drawn at (it turns towards the body's)
    float m_gaitSpeed = 0.0f; ///< UNITS: m/s, the speed on the ground that the traveller runs at (smoothed)
    float m_skinSpeed = 0.0f; ///< UNITS: m/s, the speed the cooked traveller's gaits are weighed at: m_gaitSpeed, held in the air
    float m_boom = 0.0f; ///< UNITS: metres, how far the camera is behind the body now
    float m_pull = 0.0f;   ///< 0 .. 1: how far a wall pulls the camera in, eased (scene/FollowCamera.h)
    float m_swing = 0.0f;  ///< UNITS: radians the camera looks further down than the player for the pull
    float m_fovDeg = 55.0f; ///< UNITS: degrees, the vertical lens of this frame ([camera] fov_deg, wider when pulled in)

    // ---- the first lesson and the clocks
    int m_lightView = 0; ///< what the picture shows of the light: 0 everything .. 4 only the lamps, 5 plain (key L)
    int m_switches = 0;  ///< how many times the player asked for a switch
    float m_walkSeconds =
        0.0f;             ///< UNITS: seconds the body has walked (the prompts of TAB and M are offered after a while)
    float m_clock = 0.0f; ///< UNITS: seconds since the start, without the time the map was open

    // ---- the words and the notebook
    std::string m_words;      ///< the last line read or heard (a mark, a person, a thing taken or given)
    float m_wordsLeft = 0.0f; ///< UNITS: seconds the line still stays on the screen
    bool m_bookOpen = false;  ///< the notebook is open

    // ---- the map
    bool m_mapOpen = false;
    bool m_mapOpened = false;         ///< the player has opened it at least once (the prompt of M goes)
    bool m_mapWasCaptured = false;    ///< the mouse was captured when the map opened: it is again when it closes
    int m_mapTop = 0;                 ///< the sheet on top: 0 = A, 1 = B
    int m_mapMode = 0;                ///< 0 = map, 1 = differences only
    int m_markerType = 0;             ///< the shape of the next marker (0 .. MapMemory::kMarkerTypes - 1)
    float m_mapZoom = 1.0f;           ///< 1 = the whole town
    float m_mapPanX = 0.0f;           ///< UNITS: metres: the window's centre east of the plan's centre
    float m_mapPanZ = 0.0f;           ///< UNITS: metres: the window's centre north of the plan's centre
    MapCache m_mapCache;              ///< the ink and the fog of the map, made again only when they change

    // ---- the loop
    bool m_collide = true;
    bool m_walk = true;
    bool m_wasWalking = true;
    int m_recoveries = 0;
    std::int64_t m_frequency = 1;
    std::int64_t m_last = 0;
    double m_fpsTimer = 0.0;
    std::string m_shotPath; ///< --shot: where the picture goes; empty in a normal run
    // the ending of the first question (docs/DESIGN.md 8.2): the gate opened, the world turns to B by itself and the camera
    // frames the gate and the Alba
    int m_endingThing = -1;     ///< the thing whose doing ends it (town::kFirstEnding), -1 when the town has none
    float m_endingWait = -1.0f; ///< UNITS: seconds until the turn to B; negative: not waiting
    bool m_ended = false;       ///< it has played (once a run)
    FramedShot m_shot;          ///< a shot the camera frames by itself (scene/FramedShot.h)
    CameraPose m_followPose{};  ///< the follow camera's own pose of the last frame, under the shot
    int m_shotFrames = 0;   ///< --shot: frames to run before the picture
    int m_frameIndex = 0;   ///< frames drawn so far (only --shot counts them)
    int m_fpsFrames = 0;
    double m_measureSeconds = 0.0; ///< --perf: the session ends after this much time; 0 in a normal run
    double m_measured = 0.0;       ///< UNITS: seconds run so far (only --perf counts them)
    std::vector<script::Step> m_play; ///< --play: the steps of the script, by frame; empty in a normal run
    std::size_t m_playInput = 0;      ///< --play: the next step of PlayInput
    std::size_t m_playReport = 0;     ///< --play: the next step of PlayReports
    int m_playFrame = 0;              ///< --play: frames run so far
    std::FILE* m_playOut = nullptr;   ///< --play: the file of the reports (closed in the destructor)

    // ---- the memory of the keys (a press is the edge of a key that is down)
    bool m_wireDown = false;
    bool m_detailDown = false;
    bool m_collideDown = false;
    bool m_walkDown = false;
    bool m_jumpDown = false;
    bool m_strollDown = false;
    bool m_stroll = false; ///< Ctrl turned the walk on: the body walks at strollSpeed instead of jogging
    bool m_tabDown = false;
    bool m_resetDown = false;
    bool m_useDown = false;
    bool m_hintDown = false;
    bool m_lightDown = false;
    bool m_mapDown = false;
    bool m_bookDown = false;
    bool m_markerTypeDown = false;
    bool m_zoomInDown = false;
    bool m_zoomOutDown = false;
    bool m_centreDown = false;
    bool m_deviceResetDown = false;
    bool m_resetKeyAllowed = false; // --reset-key
};

} // namespace dl
