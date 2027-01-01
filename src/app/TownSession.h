// TownSession.h - the town, walked: one session from the first frame to the close of the window.
// Frame:    PumpMessages > (lost device: Recover) > (F5: reload the config and the shaders) > (resize) > mouse and keys > the map (M) >
//           the camera > the body (walk, use, water, fall, return) > the objects of the frame > render [GPU event "Frame" > "Opaque.Models" > "Overlay"] >
//           Present > the title bar
// Owns:     the solid of the town (scene/TriMesh.h), the walking body, the things that change,
//           the markers left on the map, and the state of the camera and of the avatar.
// Borrows:  the window, the GPU objects, the config, the camera and the town (they outlive the session).
// Keys:     W A S D move, the mouse turns (click into the window to capture it; Esc opens the pause, in a developer view it gives the mouse back and a second Esc quits),
//           the arrow keys turn as well, Ctrl turns walking on and off (else a jog), Shift sprints, Space turns over the photograph in her hands, E opens a thing within reach,
//           L looks at the light in parts (everything, no shadows, no lamps, only the shadow
//           of the sun, only the lamps, plain: docs/DESIGN.md 6.3), M opens the map (docs/DESIGN.md 10.4), R goes back to the last way the body stood
//           still on, F5 reloads config/default.ini and compiles the shaders again, F walking / flying, N collision on / off, Z wireframe, X the next
//           level of detail, Q / E down / up (flying), F8 a ripple from the evening to the storm night or back, the right button holds
//           the camera to the eye, the left one presses its shutter, Tab held goes back to the night (docs/DESIGN.md 3.1). F9 (only with [debug] device_reset_key = 1) throws the GPU
//           objects away and builds them again: the test of the recovery.
// Notebook: Q opens it over the frozen game, M at its map; the mouse is free; on the map E puts a marker where the pointer
//           is (or takes the one there away), M or Esc closes it. Time stands still while it is open.
// Camera:   third person by default ([player] third_person): the camera orbits behind the body and is pulled in by the
//           walls (town::CameraClearDistance); pulled in, it swings up and widens its lens (scene/FollowCamera.h). The
//           wheel sets its distance (m_viewDistance). It does not follow a fall exactly: the eye lags
//           (scene/EyeFollow.h), so that a fall has height in the picture. A landing lowers the eye for a moment
//           by the length of the fall ([camera] land_dip). The
//           first frame looks where the town file says (spawn yaw and pitch): the quay, the sea gate and the dark
//           lighthouse (tests/test_firstminute.cpp).
// Menus:    Esc opens the pause over the frozen game, the title is a session of its own (scene/Menu.h, TownSessionMenu.cpp);
//           what a menu chooses ends the session, and main.cpp makes the next one (app/GameStart.h).
// Overlay:  drawn last (render/Hud.h, render/MapView.h): a dot, the one prompt of the key that does something now, a
//           status line. Lost device: Present reports it, the loop builds device and models again (Gpu::Recover); the
//           moment, the town and the camera stay as they were. When that fails, or after kMaxRecoveries losses in one session, the session says so and ends.
// Played:   --play (app/Script.h): the window stays hidden, time goes in fixed steps, the keys come from the script and
//           its reports of the state go to a file (tools/check.py).
// Threading: main thread only. The object is not copied or moved: the solids hold pointers into it.
// Files:    TownSession.cpp (the start, the loop, the camera, the body), TownSessionInput.cpp (the keys, the mouse, the played run), TownSessionMap.cpp
//           (the map and the notebook), TownSessionMenu.cpp (the start of a game, the title and the pause), TownSessionScene.cpp (the camera, the photos and the moments), TownSessionDraw.cpp (the draw table, the render, the title bar),
//           TownSessionBeats.cpp (the scenes that play by themselves), TownSessionOpening.cpp, TownSessionEnding.cpp, TownSessionPhotos.cpp (the photos as
//           drawn), TownSessionSight.cpp (Sora's sight), TownSessionSound.cpp, TownSessionTalk.cpp; the free rules of the town in app/TownRules.h.
#pragma once

#include "app/GameStart.h"
#include "app/Gpu.h"
#include "app/PlayedRun.h"
#include "core/Config.h"
#include "core/CostMeter.h"
#include "core/Gamepad.h"
#include "core/Window.h"
#include "render/Book.h"
#include "render/MapView.h"
#include "render/OverlayBatch.h"
#include "render/MenuScreen.h"
#include "render/PhotoFan.h"
#include "render/PromptTag.h"
#include "scene/BeatPlaces.h"
#include "scene/BeatPlay.h"
#include "scene/Boom.h"
#include "sound/Sound.h"
#include "sound/Sources.h"
#include "scene/Clues.h"
#include "scene/Camera.h"
#include "scene/FramedShot.h"
#include "scene/EyeFollow.h"
#include "scene/LastPhoto.h"
#include "scene/Links.h"
#include "scene/MapMarkers.h"
#include "scene/Menu.h"
#include "scene/Moments.h"
#include "scene/PhotoQueue.h"
#include "scene/Player.h"
#include "scene/Portraits.h"
#include "scene/SceneData.h"
#include "scene/ScenePlay.h"
#include "scene/Scenery.h"
#include "scene/KnotWork.h"
#include "scene/LanternWork.h"
#include "scene/Swing.h"
#include "scene/Shove.h"
#include "scene/Sight.h"
#include "scene/Rounds.h"
#include "scene/Stands.h"
#include "scene/TalkPlay.h"
#include "scene/TalkView.h"
#include "scene/ViewTurn.h"
#include "scene/Things.h"
#include "scene/Town.h"
#include "scene/TriMesh.h"
#include "scene/Wind.h"
#include "scene/Walk.h"
#include "scene/Aims.h"
#include "scene/MapNames.h"
#include "scene/Passing.h"
#include "scene/Clockwork.h"
#include "scene/ClockworkParts.h"
#include "scene/HomeDoors.h"
#include "scene/Crowd.h"
#include "scene/StairAhead.h"
#include "scene/WayBack.h"
#include "scene/Where.h"

#include <array>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace dl
{

class GpuOthers;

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
    /// run. Paced to the panel (180 a second there) the GPU times match those of the shown window. `others` (BORROWS, may be null)
    /// is read once a second.
    void SetMeasure(double seconds, GpuOthers* others);
    /// The milliseconds of the last frames, a word and a number for each part: those of the GPU (GpuTimer::kNames), then of the
    /// CPU (CostMeter::kNames).
    std::string CostText() const;
    /// --perf and --shots, the moment FROM>TO (main.cpp): the ripple to `target` stands still part open for the whole run,
    /// both sceneries on the screen.
    void HoldSwitch(const scene::Scenery& target);
    /// The game (main.cpp): begins as `start` says, with the menus; the progress goes to `save` (scene/ScenePlay.h; an
    /// empty path: nothing is read or written).
    void StartGame(GameStart start, const std::filesystem::path& save);
    /// What the menu chose, for the session after this one; None: the program ends.
    GameStart Next() const { return m_next; }
    /// --play over several sessions: this one goes on with the script at `frame`, the frames the one before ran.
    void SkipPlay(int frame);
    int PlayedFrames() const { return m_run.Frame(); }
    /// --from-eye: the picture alone from her eye through the viewfinder's lens, no figure, no people and no overlay: a place
    /// judged as a photo of it would show it.
    void SetFromEye() { m_fromEye = true; }
    /// --done NAME: that thing is done from the start, as by her hand before the storm (scene/Things.h Force).
    void SetDone(const std::string& name);
    /// --play SCRIPT OUT (main.cpp): time goes in fixed steps of 1/60 s, as for a shot; the keys are the script's
    /// (input::SetPlayed), each step happens at its frame, and each report writes the frame, its label and the state
    /// (StateText) as one line of `outPath`. The script's last step closes the window, except under a shot or a
    /// measure, which ends the session by itself and leaves the window to the next shot. `append`: the reports go
    /// after those of the shots before (--shots); otherwise OUT is written anew. False if OUT cannot be written.
    bool SetPlay(std::vector<script::Step> steps, const std::string& outPath, bool append);
    /// --reset-key: F9 makes every GPU object again, as [debug] device_reset_key = 1 does (tools/check.py tests it).
    void AllowResetKey() { m_resetKeyAllowed = true; }

  private:
    /// What one frame knows: the time, the keys, and what they mean for the body.
    struct Frame
    {
        bool focused = false;      ///< the window is in front: only then do keys count
        float dt = 0.0f;           ///< UNITS: seconds since the last frame
        double seconds = 0.0;      ///< the same as a double (the frame rate)
        CameraInput keys;          ///< the movement keys
        bool turnOverPressed = false; ///< Space went down in this frame
        bool usePressed = false;   ///< E went down
        bool resetPressed = false; ///< R went down
        bool raiseHeld = false;    ///< the right button is down, the mouse in the game's hands
        bool shutterPressed = false; ///< the left button went down (the click that captures the mouse is none)
        bool returnHeld = false;   ///< Tab is down
        bool useHeld = false;      ///< E is down
        bool backPressed = false;  ///< the right button went down: a way back where the game stands still
        bool onPressed = false;    ///< the left button or Space, the camera down: a line that waits goes on
        float wheel = 0.0f;        ///< UNITS: notches of the wheel, for the menus and the map
        int notches = 0;           ///< the wheel: -1, 0 or +1 for a photo of the hand
        bool walking = false;      ///< the body walks (not flying, not without collision)
        bool thirdPerson = false;  ///< [player] third_person
        bool orbit = false;        ///< walking in third person: the camera orbits the body
        int solidState = 0;        ///< the prop state whose solid the body meets now (Models::Target)
        bool still = false;        ///< behind the notebook or a menu: nothing of the game moves on, the figure neither
        Vec3 feetBeforeMove{};     ///< where the feet were before the body moved (the gait of the avatar)
    };

    // ---- the steps of a frame, in order
    bool RecoverDevice(bool resetTest);
    void ReloadConfig();
    double NextFrameSeconds();
    /// The mouse turns the view; `notches` of the wheel (follow::WheelTaken) move the orbit's distance.
    void LookWithMouse(float notches, float dt);
    /// Walking with collision in third person: the camera orbits the body (Frame::orbit).
    bool Orbiting() const;
    void ReadPad(const Frame& frame); ///< the controller, before the keys and the turn of the view (TownSessionPad.cpp)
    void ReadKeys(Frame& frame);
    void MapKeys(const Frame& frame);
    /// Q: the notebook opens over the view at the page last read, M: at the map; the game stands still behind it. A or D turns,
    /// the pointer picks a tab or a photo.
    void BookKeys(Frame& frame);
    /// The right button closed something: it raises no camera until it has come up.
    void SpendBack(Frame& frame);
    /// The left button and Space do what E does where a line or a photo in the hand waits for the player.
    void GoOnByClick(Frame& frame);
    /// The map under the hand: the wheel and a held left button.
    void MoveMapByHand(const Frame& frame, bool grabbed, int x, int y);
    /// The keys of a talk: Q raises the photos (docs/DESIGN.md 3.11); while they are up A, D or the wheel choose, Space turns one
    /// over, E shows it, Q or Esc put them away, and she stands still.
    void PhotoKeys(Frame& frame, bool q, int step);
    /// The chosen photo goes to the other person: the camera cuts to the two of them.
    void ShowPhoto();
    void AskWhere(const Frame& frame); ///< where Sora is, picked from the photos (scene/Where.h)
    void RaiseWhere();
    void ApplyMapOption(const Frame& frame, int option);
    /// The book open (at the map or at the page last read) or shut: the mouse is free while it is open.
    void OpenBook(bool map);
    /// The names on the board at the church door are in the notebook now: it opens at the list, and Q is told after it.
    void CopyNames();
    void CloseBook();
    void PlaceMarker(const Frame& frame);
    // the title and the pause (TownSessionMenu.cpp)
    /// The keys and the pointer of an open menu, and Esc, which opens the pause. An open menu has every key of the frame.
    void MenuKeys(Frame& frame);
    /// The pointer on the rows of a menu: over them, a click, a bar held and the wheel.
    menu::Action MenuPointer(const Frame& frame, menu::Menu& before);
    void OpenPause();
    void DoMenu(menu::Action action);
    /// The window as the settings have it: full or framed.
    void ShowFullScreen();
    /// What is chosen in the settings into settings.ini.
    void KeepSettings();
    /// F11 and Alt + Enter: the same choice as the row of the settings, kept like it.
    void FullScreenKey();
    /// The session ends for `next` once the picture is black; in a played run at once, because its scripts count the frames.
    void LeaveTo(GameStart next);
    /// The menu open or shut: the pointer is free while it is open.
    void HoldForMenu(bool open);
    void DrawMenu();
    bool InMenu() const { return m_menu.Shown() != menu::Screen::None; }
    MapScene MakeMapScene(const Frame& frame) const;
    void UpdateCamera(const Frame& frame);
    /// The viewfinder, the shutter and the way back (scene/ScenePlay.h), and what they ask for: the moment on the screen
    /// and the place of the body.
    void PlayScene(Frame& frame);
    const link::Way* WayHere(const Frame& frame) const; ///< the link that E takes now; nullptr for none
    /// E at the end of a link (scene/Links.h): the fade, and she is put at the other end; no input meanwhile. A ladder is climbed in sight.
    bool StaysUp();
    void TakeLink(Frame& frame);
    void ClimbOn(bool up, bool skip); ///< `skip`: E was pressed, the rest of the ladder is left out under a black
    void KeepWords(const Frame& frame);
    /// What the lines did to the poles, and which of the two nights that makes it (scene/Things.h Mended): the solid of the night
    /// and the renderer's boats and wreck. Before the place of a return is tested, and once a frame.
    void FollowStorm();
    /// E at a line that is tied, or with one in the hands (scene/Ties.h): the press is spent on it. She steps up to the knot first,
    /// and the line changes as her hands are at it (scene/KnotWork.h).
    void TieLines(Frame& frame);
    void SayOfLine(const char* what); ///< a thought of hers about the line or the thing in her hands, a key of data/text_ja.tsv
    /// Where the line she carries ends: in the hand on the side it comes from, so that it does not cross her; from the first turn of
    /// a knot on at its post.
    Vec3 LineHand(const Vec3& feet, float dt);
    void ChangeLine(const Vec3& feet); ///< unties or ties the line in reach of `feet`
    bool m_knotShot = false;  ///< the shot that is on is that of the work at a knot: let go of as the hands are done
    bool m_handsSeen = false; ///< the shot that is on is one of ShowHands, on its way back too: who stands before the eye is drawn in part
    float m_knotYaw = 0.0f;  ///< UNITS: radians: its heading, kept by the view behind her once the line is tied
    void ShowKnot(const Vec3& knot, const Vec3& feet);
    /// The view of what she does with her hands `at` a place, from beside her: `out` metres off and `up` over it, for `hold` seconds at the most.
    /// false: no place for the eye there. The keys go on by the view beneath it.
    bool ShowHands(const Vec3& at, const Vec3& feet, float out, float up, float hold, const Vec3* toward = nullptr);
    void ShowShove(float dt); ///< the block or the crate from beside her while she holds it
    bool m_shoveSettles = false; ///< it slides onto its place: the view is on its way back
    float m_shoveShown = 0.0f; ///< UNITS: seconds left in which nothing else is offered; over 0 all the while she holds it
    /// E at the lantern of the lighthouse door: she takes it off its stone and hangs it on its hook (scene/LanternWork.h).
    void BeginLantern(const Vec3& feet);
    /// The lantern from her fist, on its way there, or swinging out on its hook (Things::Carry); `seen`: she is in the picture.
    void CarryLantern(const Vec3& feet, bool seen, float dt);
    /// Its light, where it is now: in the evenings at both places, in the storm night under the hood only.
    void LightDoorLantern();
    /// Her feet and her hands are at a knot or at the lantern, not the player's.
    /// She cannot walk now, and the picture is the scene's: a key or the mouse does not end it.
    bool SceneHoldsView() const { return m_beat.Locked() || m_passage.Climbs() || m_things.Closing(); }
    bool AtWork() const { return m_knotWork.Busy() || m_lanternWork.Busy(); }
    /// The wind over the island now, for what is posed on the processor: of the set of light that is coming, so during a ripple a cloth has one pose for both moments.
    wind::Air AirNow() const;
    /// The seconds of this frame for all but Nagi: none behind a paper, and fewer while a photo is entered or left (LayerRipple::TargetPace).
    float WorldDt(const Frame& frame) const { return frame.still ? 0.0f : m_gpu.models.Pace() * frame.dt; }
    /// The lines as they hang at noon and in the evening, the
    /// line in her hands from `hand`; nullptr: every line where it is tied (a photo). The new count of `table`.
    int AddLines(scene::SceneObject* table, int count, const Vec3* hand) const;
    /// The people, what they say and where they stand, read anew (the start and F5). A fault goes to the log and what was read
    /// before stays.
    void LoadTalks();
    /// The person E would talk to, nullptr: none, or her hands are not free (`free`: she walks and no book is open).
    const stand::Stand* PersonInReach(bool free) const;
    /// The door she can knock at while E would do nothing else; nullptr for none.
    const home::Door* DoorInReach(bool free) const;
    /// The same in the opening, whose people stand by its own table: one who has an entry talk::kOpening + name.
    const beats::Figure* FestivalPersonInReach(bool free) const;
    bool MayTalk(bool free) const; ///< no talk runs and her hands and her eyes are free for one
    void StepRoundPeople(const Vec3& before, const Frame& frame); ///< her step from `before` ends beside whoever stands in its way (scene/Crowd.h)
    /// E beside a person, or the next line of a talk: the press is spent on it. Walking off ends the talk.
    void TalkToPeople(Frame& frame);
    /// As a talk begins: the yaw that shows both, the nearest from which nothing stands before their heads.
    void StepAside(const Frame& frame);
    /// The people of the three moments, placeholders until the characters are made, their heads to her. The new count.
    /// Everybody but Nagi as they stand in this frame, in every moment: the people of the stands and Sora at noon, those of the opening, those of the ending.
    std::vector<cast::Placed> PeopleNow() const;
    /// The placeholders of those of `people` who have no model (app/Cast.h).
    int AddPlaceholders(const std::vector<cast::Placed>& people, scene::SceneObject* table, int count) const;
    /// Those of them who stand in `moment`, their heads to `seenFrom` (feet). The new count.
    void AddStanding(day::Moment moment, const Vec3& seenFrom, std::vector<cast::Placed>& people) const;
    /// Fills m_met.
    void MeetRounds();
    void Watching(std::vector<cast::Placed>& people, std::size_t from) const; ///< those of the people from `from` on who watch Suzu (cast::WatchStage)
    // ---- the photos drawn from the world (TownSessionPhotos.cpp)
    void StartPhotos();     ///< every photo waits to be drawn, and the overlay knows their pictures
    void DrawPhotos();      ///< the one whose turn it is, before the frame is drawn
    bool DrawPhoto(int index, const photo::Spot& spot, bool goesOn); ///< false: somebody in it does not stand still yet (Cast::PlaceInPhoto)
    int ShownPhoto() const; ///< the number of the photo in the viewfinder, -1 for none
    float m_wholeFor = 0.0f; ///< UNITS: seconds the line of the talk has been there to its end
    std::string m_lineLogged; ///< the last line written to the log, for the times of a played run
    float m_untold = 0.0f;    ///< UNITS: seconds a scene has waited for a key that is not on the screen
    /// The line said now, as a film's subtitle.
    void DrawTalk(const Frame& frame);
    void LearnClues(float dt); ///< from what she has read, entered and looked at from near
    bool SeesSora() const;                    ///< she is there and nothing solid lies between, near enough to be made out
    bool SoraNear() const;                    ///< she is there, on Nagi's level (3.15)
    void KeepFromSora(const Vec3& before);    ///< Nagi stops by herself; `before`: her feet before this frame's step
    void LookOfSora(float dt);
    void DrawSight();                         ///< the photo that fades, and the line of the stop
    void DrawLine(const std::string& who, talk::Face face, const std::string& text, float alpha, std::size_t spoken = static_cast<std::size_t>(-1),
                  float next = 0.0f, bool nextDown = false);
    town::Clockwork m_clock; ///< of the lighthouse, wound in the ending
    town::ClockworkParts m_clockParts; ///< data/clockwork.tsv: how it is drawn
    talk::Face m_endFace = talk::Face::Neutral; ///< of everybody on the picture, by a step of the ending (`face=smile`)
    talk::Face m_herFace = talk::Face::Neutral; ///< of the line Nagi said in the last frame drawn: her body shows it in the next
    /// The scenes that play by themselves (TownSessionBeats.cpp): data/beats.tsv read, a frame of a scene, its picture.
    void LoadBeats();
    void ShowTitle();
    void MoveFilmCamera(float dt); ///< the view of the step `eye` (app/Script.h), over the one of the game
    void GoOnFromSave(); ///< what the scenes of the start leave behind, for a game that has had them
    // the opening's beats 0 to 7, the evening she remembers after the first photo (TownSessionOpening.cpp)
    bool OpeningDue() const;
    void StartOpening();
    void EndOpening();                    ///< back in the night where she stood; from the last beat, or skipped from the pause
    void TellToWalk();                    ///< whether the keys to walk are still told
    void StartFestival(); ///< the opening's 19:30: no storm, everyone there, every light on
    /// What a step of the opening asks of the things, the body and the view; false: the game does not do it yet.
    bool DoOpening(const beats::Step& step);
    void UpdateOpening(float dt);  ///< the island's lights on their way out, the surge, the boats
    bool PutOn(const char* stand); ///< the body at a stand of data/opening.tsv
    int AddOpening(scene::SceneObject* table, int count) const; ///< the tin box on the bed
    // the finale at the studio's door and the ending (TownSessionEnding.cpp)
    bool AtStudio() const;
    /// At the studio before that: one line, once an evening, or the right door would seem to be a wrong one.
    const char* ShutBy() const; ///< the sequence of data/beats.tsv that says why the studio's door stays shut; none: it opens
    void SayNotYet(); ///< E there begins the finale: the evening, the three threads done
    /// The scene of what she tried with a line in vain, as she goes back to the night with `held` in her hands (nullptr: nothing); "" for none.
    std::string VainTry(const tie::Line* held, day::Moment left) const;
    /// Back in the night: what was changed since it was last seen is shown once, by the sequence FLAG_saved of data/beats.tsv.
    void ShowSaved();
    void StartEnding(const char* sequence);
    bool DoEnding(const beats::Step& step); ///< as DoOpening, for the rows `finale` and `ending`
    void UpdateEnding(float dt);
    void TakeLastPhoto(); ///< the picture on the screen kept as a file, before the overlay is drawn over it
    bool FaceToFace(const beats::Figure& f) const; ///< `f` is on the picture of the ending and stands before her
    bool EndingFacing(Vec3& at) const; ///< the eyes of the one who stands before her in the finale or the ending
    PointLight LighthouseLamp() const;
    void DrawEnding(); ///< the photos that turn white, and the last one that comes up
    void StartGallery(); ///< beat 8 of the opening: the lighthouse gallery at 23:30, the tin box shut
    void PlayBeats(Frame& frame);
    void DrawBeats();
    /// What she is about, over the notebook's list (scene/Aims.h).
    void KeepAim();
    const beats::Shot* ShotOf(const std::string& name) const; ///< by name from the tables of the ending and of the opening
    void NoteAim(); ///< the aim of now, written over the list
    void SayInPassing(const Frame& frame); ///< a line of data/passing.tsv where she comes past, while it is quiet
    bool SayHere(); ///< starts what is said at this place (data/passing.tsv), if something is
    bool LineShown() const;                ///< somebody speaks, or she thinks aloud: the words are on the screen
    bool Free(const Frame& frame) const;   ///< she is free to walk, and nothing else is said or shown
    bool Quiet(const Frame& frame) const;  ///< and neither the memory nor the church's light is still to come
    /// Whether the eye can go from one place to the other in sight: a few metres, nothing solid on the way, and not through her.
    bool GlidesTo(const Vec3& from, const Vec3& to) const;
    Vec3 TurnsRound() const;                        ///< what the view behind her turns round: at the height of her eye
    bool InSight(const Vec3& at, float away) const; ///< seen from where she stands, and near enough for a thing framed from `away` metres
    /// She walks on and has `at` behind her: no look turns her view that way, or she would run toward the player.
    bool WalksFrom(const Vec3& at) const;
    /// Her view turns to `at` for `hold` seconds, if it is in sight (scene/ViewTurn.h); else that is due when she comes to where it is.
    void LookTo(const Vec3& at, float away, float hold);
    bool InView(const Vec3& at) const;                 ///< near the middle of the picture: seen without a turn
    void ShowInNight(const beats::Sequence& scene);    ///< a result: what waits for no picture at once, the rest due
    struct Due;
    std::vector<Due>::iterator DueHere(); ///< the first of m_due that can be seen from where she stands
    void GiveDue(const Frame& frame);     ///< that one, while nothing else goes on
    void EndLook(bool byHand);            ///< the look is let go of; what it had not reached is due again. `byHand`: and is not turned to a second time
    void ForgetLooks();                 ///< another moment, or a scene of chapter 5
    void ShowShot(const beats::Shot& shot); ///< a picture of a scene that has stopped her; under black it is a cut
    void LetViewGo();                   ///< the view is the player's from here, looking the way it looks now
    void WatchTurn(const Frame& frame); ///< a played run reports a view that turned by itself faster than view::kMost
    void LookAtSheet(const std::string& read); ///< a sheet or a mark is shown from close as it is read (scene/SheetView.h)
    /// The sound of the running game (TownSessionSound.cpp).
    void StartSound();
    void SetSoundVolumes();
    day::Moment HeardMoment() const; ///< whose ambience plays: the festival night before the storm sounds as the evening
    bool RoofOver(const Vec3& feet) const; ///< something covers a body there in the moment that is coming or on the screen
    /// The rain on her and on the people (render/Wet.h), after they are placed.
    void SoakFigures(const Vec3& feet, float dt);
    bool StormHeard() const;         ///< it rains: the night's ambience, wet steps, the festival silent
    void HearPhoto(float seconds);   ///< the moment behind the photo in the viewfinder (3.1)
    void PlaySounds(float seconds);
    bool ThingAt(const char* name, Vec3& at) const; ///< where the thing of the map stands; false when the town has none
    bool FathersLamp(Vec3& foot) const; ///< where it stands beside him in the night, once he was asked to take it (teru_light)
    /// UNITS: metres: the hand that holds the torch: a fixed place ahead of the right shoulder.
    Vec3 Hand() const;
    /// The body put at `at` in one frame, looking along it: what remembers the frames before starts again.
    void PutBody(const ScenePlay::Place& at);
    /// 0 .. 1: how far the view is at her eye: the raised camera, or the view kept there after the shutter.
    float AtEye() const;
    /// What this frame is about for the depth of field: the two of a talk, or what a close shot shows,
    /// with the `people` who stand near behind it.
    Focus FocusNow(const std::vector<cast::Placed>& people) const;
    void MoveBody(const Frame& frame);
    void WalkAndUse(const Frame& frame);
    /// Moves m_stair on, with the treads and the floor of the town along her heading.
    void LookForStair(const Frame& frame);
    /// The share of pace `gait` (0 walk, 1 jog, 2 sprint) that the stair under her leaves: the pace of its gait there.
    float StairShare(int gait) const;
    bool Shoving(const Frame& frame, bool sinking);
    void ReturnFromFall(const Frame& frame);
    void PlaceEye(const Frame& frame);
    void PushFlyingCamera(const Frame& frame);
    void BuildDrawTable(const Frame& frame);
    void MoveFigure(const Frame& frame, const Vec3& feet);
    prompt::Shown KeyPrompt(const Frame& frame, bool lineShown) const; ///< the one of this frame: the state of the game read into prompt::OnScreen
    /// Where in the town the thing of a prompt is, for the tag beside it; false: it is for no one place.
    bool PromptPoint(prompt::Kind kind, const Frame& frame, Vec3& at) const;
    /// Whether nothing solid stands between the camera and `at`.
    bool OpenToCamera(const Vec3& at, const Frame& frame) const;
    void DrawPrompt(const Frame& frame, bool lineShown);
    void Render(const Frame& frame);
    void UpdateTitle(const Frame& frame);
    /// The state as the title bar says it after "DualLayer | ": adapter, size, `speed`, `gpuText`, the body, the
    /// prop state, the mode, the place, what is held, the notebook, the falls, the light. tools/check.py reads it.
    std::wstring StateText(const Frame& frame, const wchar_t* speed, const wchar_t* gpuText) const;
    /// --play: the steps of the frame that come before the keys are read (keys, resize, close).
    void PlayInput();
    void StartWalk(const std::string& file); ///< --play: she walks along the points of `file` from this frame on
    void PlayWalk();                         ///< --play: turns her to the next point of the walk, ends it
    /// --play: the reports of the frame, after it is drawn.
    void PlayReports(const Frame& frame);
    /// The picture just drawn, read back before it is presented (a flip-model swap chain does not keep it after),
    /// into `path` (PNG); what went wrong goes to the log.
    void WritePicture(const std::string& path, const char* option, int frame);

    Window& m_window;
    Gpu& m_gpu;
    Config& m_config;
    Camera& m_camera;
    int m_adapter;
    const town::TownData& m_town;

    // ---- the world
    town::TriMesh m_island;  ///< the solid of the town, the same in all prop states (their base)
    std::array<town::TriMesh, scene::kStateCount> m_props; ///< [state]: its solid props (docs/DESIGN.md 12.1)
    town::TriMesh m_footing; ///< the treads of the stairs, for the feet of the figure alone (Moments::FootFloorAt)
    town::TriMesh m_laid;    ///< the paving over the level floors, likewise
    town::Moments m_moments; ///< the four states: the island and the props, with the things as they are now
    Player m_player;
    town::Things m_things;   ///< the things that change: opened before the storm, as the storm night shows them after it (scene/Things.h)
    bool m_moveTold = false; ///< a thing has been moved by hand: the keys for it need no telling
    town::Shove m_shove;     ///< the hands on a thing to push: gripped, pushed and pulled a cell at a time (scene/Shove.h)
    town::MapMarkers m_markers;
    photo::PhotoQueue m_photoQueue;
    std::vector<std::uint64_t> m_photoKeys; ///< what each photo shows (Day::Seen), as of the last night
    std::pair<int, std::uint64_t> m_photoPosed{-1, 0}; ///< the photo whose people come to stand still, and what it shows
    PhotoLookSettings m_photoLook;
    notepage::Book m_book; ///< Nagi's notebook: the list, the album, what she knows, the map (render/Book.h)
    std::vector<PointLight>
        m_townLamps; ///< the lamps of the town file (for the halos: the renderer keeps its own copy)
    std::vector<PointLight> m_movingLamps; ///< the torch of this frame (kept: no allocation in the frame)

    // ---- what is drawn
    static constexpr int kDrawCapacity = 1024;
    std::array<scene::SceneObject, kDrawCapacity> m_drawTable{};
    bool m_tableFullTold = false; ///< the warning of a full draw table is given once
    std::unique_ptr<OverlayBatch> m_hud; ///< WHY on the heap: 8.6 MB, too large for the stack

    // ---- the scene side (docs/DESIGN.md 3.1, 4)
    std::string m_vain;                  ///< the scene of a try that did not help (data/beats.tsv *_loose, *_late, *_lee), shown once the night is back; "": none
    bool m_openingDue = false;           ///< the names are copied: the evening that she remembers comes as she looks up from them
    ScenePlay::Place m_openingFrom;      ///< where she stood as it began, and stands again after it
    bool m_churchDue = false;            ///< the first return has still to show the light in the church (first_return)
    std::set<std::string> m_nightFlags; ///< the flags whose scene the night has shown (ShowSaved), and those of the save
    ScenePlay m_scene;         ///< the progress, the moment, the camera at the eye
    talk::Talks m_talks;           ///< the people and all they can say
    clue::Clues m_clues;           ///< what a thing read, a photo or a sight teaches (data/clues.tsv)
    clue::Looks m_looks;           ///< at the things that are clues
    std::string m_readNow;         ///< the thing read since the last look at the clues
    stand::Stands m_stands;        ///< where they stand in each moment
    rounds::Rounds m_rounds;       ///< and who goes about
    std::vector<stand::Stand> m_met; ///< of these, who stands now and can be talked to (MeetRounds)
    walk::Ways m_soraWays;         ///< data/sora.tsv
    walk::Walker m_sora;           ///< Sora at noon
    std::string m_soraIn;          ///< the photo m_sora was started for
    sight::SightSettings m_sightSettings;
    sight::Watch m_watch;          ///< the step taken back, the photo's fade and the line of the stop (scene/Sight.h)
    home::Homes m_homes;           ///< the houses of the people on the list (scene/Homes.h)
    home::Doors m_doors;           ///< and where they stand
    aim::Aims m_aims;              ///< what she is about (scene/Aims.h)
    std::vector<mapnames::Name> m_mapNames; ///< data/mapnames.tsv, printed on the map page
    passing::Passings m_passings;  ///< what is said as she comes past a place (scene/Passing.h)
    /// near_sora of data/beats.tsv, said once in a game that runs, as they are. Due: she has been within reach of Sora's sight, and it waits for quiet and until
    /// she can be seen, and the view turns to her
    enum class SoraWord { Open, Due, Told };
    SoraWord m_soraWord = SoraWord::Open;
    std::string m_leadLine;        ///< her word of it as it changes,
    float m_mouseStill = 0.0f;     ///< UNITS: seconds since the mouse last moved (LookWithMouse)
    bool m_backSpent = false;    ///< the right button is still down from a way back
    bool m_wasFocused = false;   ///< the window was in front in the frame before
    bool m_mapHeld = false;      ///< the left button holds the map
    int m_mapHeldX = 0;          ///< UNITS: pixels
    int m_mapHeldY = 0;
    bool m_leftDown = false;     ///< the arrows that turn a page
    bool m_rightDown = false;
    bool m_raiseWasHeld = false; ///< the button of the camera, a frame ago
    std::string m_studioTold;      ///< what she has said last at the studio, in this moment, of why it is not yet time
    float m_airSeconds = 0.0f;     ///< UNITS: seconds of the breeze round her (render/Breeze.h)
    float m_leadLeft = 0.0f;       ///< UNITS: and the seconds it still stays
    portraits::Portraits m_portraits;
    beats::BeatPlaces m_places;   ///< data/opening.tsv: where the opening happens
    beats::Beats m_beats;         ///< data/beats.tsv, read once: m_beat points into it
    beats::BeatPlay m_beat;       ///< the scene that plays by itself, if any
    bool m_opening = false;       ///< beats 0 to 7 play: no moment of the Day is on the screen, no book, no camera
    beats::BeatPlaces m_endPlaces; ///< data/ending.tsv
    std::string m_ending;         ///< the sequence that plays, "finale" or "ending"; empty: neither
    static constexpr const char* kCalmPeople = "calm"; ///< the group with which the people of data/stands.tsv stand and talk again (5.5)
    std::string m_endPeople;      ///< the group of data/ending.tsv that is seen
    LastPhoto m_endPhotos;        ///< the photos that turn white, and the last one (scene/LastPhoto.h)
    bool m_lampLit = false;       ///< the title or a beat has the lamp of the lighthouse lit; whether it burns: town::LanternBurns
    enum class Boats
    {
        None,
        Home,  ///< their lights are on the sea, on the way home
        Strike ///< one after the other goes out
    };
    Boats m_boats = Boats::None;  ///< the boats of beat 7
    float m_mastLamps = -1.0f;   ///< UNITS: seconds since the boats called back lit their lamps (town::MastLamp); under 0: they have not
    float m_boatsOut = 0.0f;      ///< 0 .. 1: how far their lights are out (town::AddBoatLights)
    float m_stormNear = 0.0f;     ///< 0 .. 1: how far the storm has come up (Models::SetStormNear)
    bool m_stormRises = false;    ///< it comes up to 1 by itself
    float m_surgeFor = -1.0f;     ///< UNITS: seconds since the surge began (Models::SetSurge); negative: none
    bool m_lastFinder = false;    ///< the viewfinder stands over the last shot
    bool m_takeLast = false;      ///< the shutter was pressed: this frame's picture is the last photo
    std::map<std::string, float> m_startled; ///< UNITS: seconds of m_surgeFor: when a group of the opening's figures saw the surge (props GROUP=brace)
    std::map<std::pair<float, float>, const town::Afloat*> m_aboard; ///< by where they stand (x, z): the figures of the opening on a boat, and the boat
    std::vector<std::string> m_gone; ///< the props of the opening that the storm has taken
    bool m_lightsLeave = false;   ///< the island puts its lights out
    float m_lightsOut = 0.0f;     ///< 0 .. 1: how far (Models::SetLightsOut)
    scene::Sail m_sail = scene::Sail::Half; ///< how the sail of the stage stands in the opening (Models::SetSail)
    Vec3 m_freedAt{};             ///< where she was first free to walk
    bool m_walkTold = false;      ///< she has walked from there: the prompt of the keys goes
    bool m_boxShut = false;       ///< the camera is still in the tin box: it cannot be raised
    sound::SoundList m_sounds;    ///< data/sounds.tsv
    sound::Sources m_sources;     ///< which thing each point sound comes from
    sound::Sound m_sound;
    day::Moment m_soundMoment = day::Moment::Night; ///< the moment whose ambience plays
    std::string m_soundsHeard;    ///< the point sounds that reached her in the frame before
    bool m_wasMatched = false;    ///< the viewfinder lined up in the frame before
    bool m_photoBell = false;     ///< the bell of the photo has rung since the camera was raised
    bool m_photoTold = false;     ///< the log has it that the photo is heard
    sound::PhotoHeard m_noonHeard;    ///< of the photo in the viewfinder, by its moment
    sound::PhotoHeard m_eveningHeard;
    talk::TalkPlay m_talk;         ///< the talk that runs, if any
    crowd::Bodies m_bodies;        ///< the people she does not walk through (scene/Crowd.h)
    std::string m_cardOf;          ///< whose portrait is beside the line
    float m_cardSince = 0.0f;      ///< UNITS: seconds of Models::Time: since when,
    float m_cardLast = -1.0f;      ///< and when it was drawn last
    talk::TalkView m_talkView;     ///< the view beside the two who talk (scene/TalkView.h)
    photofan::Fan m_fan;           ///< the photos in her hand during a talk
    link::Links m_links;           ///< data/links.tsv
    link::Passage m_passage;       ///< the link being taken
    tie::KnotWork m_knotWork;      ///< from E at a knot to the line changed (scene/KnotWork.h)
    tie::LanternWork m_lanternWork; ///< from E at the lantern to the lantern on its hook (scene/LanternWork.h)
    Swing m_lanternSwing;
    Vec3 m_lanternAt{}; ///< its middle, while CarryLantern draws it
    float m_lineRight = 1.0f;      ///< 0 .. 1: the line she carries is in her right hand, 0 in the left
    bool m_lineToRight = true;     ///< the hand it is to be in
    bool m_lineTrails = false;     ///< its end is behind her: the hand hangs at her side and draws it along
    float m_lineWaits = 0.0f;      ///< UNITS: seconds since the other hand began to come for it
    float m_lineAtPost = 1.0f;     ///< 0 .. 1: its end is at the post she works at, 0 in her hand
    float m_lettersPerSecond = 16.0f; ///< [talk]: how fast a line of a talk comes
    bool m_playedSpeech = false;      ///< of a played script (app/Script.h, speech)
    Deed m_playedDeed = Deed::None; ///< of a played script (app/Script.h, deed), for its films
    float m_playedLoops = 0.0f;    ///< UNITS: loops a second of it
    float m_playedDrive = 0.0f;    ///< loops done
    Deed m_handsBegin = Deed::None; ///< for the one frame in which a clip of her hands begins
    bool m_justTied = false;       ///< a knot she has just made or undone: to work on it again is not told before she has stepped away
    where::Step m_where = where::Step::Open;
    std::size_t m_whereKnown = 0;  ///< the known facts as the question was put away
    int m_whereClues = 2;          ///< [finale] clues
    bool m_photosRaised = false;   ///< she has raised them once: the prompt of Q goes
    bool m_escDown = false;
    bool m_story = false;      ///< a game of the story: the lessons are given
    bool m_menus = false;      ///< the game, not a developer view: Esc opens the pause
    menu::Menu m_menu{{}, {}, {}};
    std::filesystem::path m_settingsFile; ///< the volumes and the camera's distance; empty: not kept
    GameStart m_next = GameStart::None;
    GameStart m_leaving = GameStart::None; ///< chosen, while the picture goes to black: then it is m_next
    float m_leaveSeconds = 0.0f;           ///< UNITS: seconds since the choice
    float m_enterSeconds = menuscreen::kEnterSeconds; ///< UNITS: seconds since the game began out of black; at kEnterSeconds it is clear
    std::array<bool, 13> m_menuKeyDown{}; ///< the memory of the menu's keys (TownSessionMenu.cpp kMenuKeys)
    float m_menuSeconds = 0.0f; ///< UNITS: seconds since the title or the pause was opened: what of it is there (render/MenuScreen.h)
    std::array<menu::Repeat, 13> m_menuRepeat{};
    int m_menuHeld = -1;       ///< the row whose bar the left button holds; -1: none
    int m_menuX = -1;          ///< UNITS: pixels: the pointer in the frame before; a still one leaves the cursor to the keys
    int m_menuY = -1;
    bool m_fromEye = false;    ///< --from-eye
    bool m_stepHeard = false;  ///< the sound of the step into a photo has begun
    float m_finderWarm = 0.0f; ///< 0 .. 1: at a match the finder's frame turns warm and the view settles onto the photo's, eased
    std::string m_printCaption; ///< on the print through which the last photo was entered
    float m_eyeHeld = 0.0f;    ///< 0 .. 1: the view kept at her eye while the moment of a photo opens, then let go
    bool m_firstStep = false; ///< the photo entered last was the first of the game: the step takes longer
    CameraPose m_finderPose{}; ///< the photo's own view: the eye on its spot, looking along it
    CameraPose m_aimPose{};    ///< the player's own aim of the last frame, under that settling

    // ---- the state of the body
    town::WayBack m_wayBack; ///< whether the body has to come back, and the last safe place: a fall and R end there (scene/WayBack.h)
    float m_landDip = 0.0f; ///< UNITS: metres the eye is lowered by a hard landing
    town::GroundFollow m_groundFollow; ///< where the view turns round her: it trails a start, a stop and a turn (scene/EyeFollow.h)
    town::EyeFollow m_eyeFollow; ///< the height of the eye as the camera shows it: it lags a fall (scene/EyeFollow.h)
    float m_avatarYaw = 0.0f; ///< the heading the traveller is drawn at (it turns towards the body's)
    float m_avatarLeft = 0.0f;  ///< UNITS: radians it still has to turn to the way of the keys
    bool m_turnsFromStand = false; ///< that turn began standing
    float m_avatarTurn = 0.0f;  ///< UNITS: radians a second: how fast it turns now (TurnHeading)
    town::StairAhead m_stair; ///< the stair under her or a step ahead (scene/StairAhead.h)
    float m_gaitSpeed = 0.0f; ///< UNITS: m/s, the speed on the ground that the traveller runs at (smoothed)
    float m_skinSpeed = 0.0f; ///< UNITS: m/s, the speed the cooked traveller's gaits are weighed at: m_gaitSpeed, held in the air
    float m_viewDistance = 3.0f; ///< UNITS: metres, the follow camera's distance the wheel has set ([camera] view_distance)
    float m_viewEased = 3.0f;    ///< UNITS: metres, m_viewDistance eased: the distance of this frame (zoom_ease)
    float m_wet = 0.0f;                     ///< 0 .. 1: hers (render/Wet.h)
    float m_wetBefore = 0.0f;               ///< hers in the moment before this one
    scene::Scenery m_wetIn{-1, -1};         ///< the moment it fell in
    float m_bodySeen = 0.0f; ///< 0 .. 1: the share of her that is drawn, as the camera leaves her eye or comes to it
    bool m_shotHides = false; ///< a look from close has taken her out of its view, or the next shot comes from such a one
    float m_boom = 0.0f; ///< UNITS: metres, how far the camera is behind the body now
    follow::Boom m_way;          ///< and how it changes
    float m_over = 0.0f;         ///< UNITS: metres, how far over the end of its way the camera is (Boom::Over)
    float m_away = 0.0f;         ///< UNITS: metres from the camera to the middle of her head
    float m_ringGone = 0.0f;    ///< 0 .. 1: how much of the lantern's ring is left out, for the camera looks out from behind it (town::RingGone)
    float m_ringNear = 0.0f;    ///< UNITS: metres: and how near to the camera that part is (town::RingNear)
    float m_cut = 0.0f;          ///< UNITS: metres before the camera that are cut away: a wall between it and her
    float m_pull = 0.0f;   ///< 0 .. 1: how far a wall pulls the camera in, eased (scene/FollowCamera.h)
    float m_rise = 0.0f;   ///< UNITS: radians the eye is swung up round her for the pull
    float m_swing = 0.0f;  ///< UNITS: radians the camera looks further down than the player for the pull
    prompttag::Showing m_tag; ///< the prompt on the screen (render/PromptTag.h)
    scene::Picture m_picture; ///< what the last frame's camera shows (scene/Picture.h): who is outside it is not offered a talk
    float m_fovDeg = 55.0f; ///< UNITS: degrees, the vertical lens of this frame ([camera] fov_deg, wider when pulled in)

    // ---- the clocks
    int m_lightView = 0; ///< what the picture shows of the light: 0 everything .. 4 only the lamps, 5 plain (key L)
    float m_walkSeconds = 0.0f; ///< UNITS: seconds the body has walked (the prompt of M is offered after a while)

    // ---- the words
    std::string m_words;      ///< the last line read or heard (a mark, a person, a thing taken or given)
    float m_wordsLeft = 0.0f; ///< UNITS: seconds the line still stays on the screen
    Vec3 m_wordsAt{};         ///< where she stood as it came: it goes when she walks away from there
    int m_wordsState = 0;     ///< the prop state the line was read in: it goes with it

    // ---- the map page
    static constexpr float kBookOfferSeconds = 10.0f; ///< TUNE: 10 .. 40: a prompt that never goes is not read any more
    float m_offerBookLeft = 0.0f;     ///< UNITS: seconds the prompt of Q still stays after the names were copied; 0 once the notebook was opened
    bool m_newsHeard = false;         ///< the slip of a new line was in the corner in the frame before: the pencil is heard as it comes
    int m_strokesHeard = 0; ///< of the pencil through the names of the saved
    bool m_mapOpened = false;         ///< the player has opened it at least once (the prompt of M goes)
    bool m_wasCaptured = false;       ///< the mouse was captured when the notebook opened: it is again when it closes
    int m_markerType = 0;             ///< the shape of the next marker (0 .. MapMarkers::kMarkerTypes - 1)
    float m_mapZoom = 1.0f;           ///< 1 = the whole town
    float m_mapPanX = 0.0f;           ///< UNITS: metres: the window's centre east of the plan's centre
    float m_mapPanZ = 0.0f;           ///< UNITS: metres: the window's centre north of the plan's centre
    MapCache m_mapCache;              ///< the ink of the map, made again only when it changes

    // ---- the loop
    bool m_collide = true;
    bool m_walk = true;
    bool m_wasWalking = true;
    int m_recoveries = 0;
    std::int64_t m_frequency = 1;
    std::int64_t m_last = 0;
    double m_fpsTimer = 0.0;
    std::string m_shotPath; ///< --shot: where the picture goes; empty in a normal run
    FramedShot m_shot;          ///< a shot the camera frames by itself (scene/FramedShot.h): for the `shot` of a beat (scene/Beats.h)
    CameraPose m_followPose{};  ///< the follow camera's own pose of the last frame, under the shot
    view::Glance m_look;        ///< the player's own view turns to something (scene/ViewTurn.h)
    view::HeldWay m_heldWay;    ///< the way of the keys on the ground meanwhile
    /// What is still to be seen, and could not be from where she stood.
    struct Due
    {
        Vec3 at{};
        float away = 0.0f;                       ///< UNITS: metres it was framed from
        const beats::Sequence* scene = nullptr;  ///< the result that shows it, null for a look without words
        std::size_t step = 0;                    ///< the first step of its part (beats::SeenParts)
        bool ownLook = false;                    ///< the player took the view back on the way there: given once she looks that way herself
    };
    std::vector<Due> m_due; ///< of this moment
    Due m_given;            ///< the one that plays now
    bool m_looksDeclined = false;    ///< the mouse ended a look of the scene that plays: its others are left out
    CameraPose m_viewLast{};         ///< WatchTurn: the view of the last frame
    bool m_walkTurns = false;        ///< the walk of a script turned the view in this frame, as a hand would
    bool m_viewPut = true;           ///< she was put elsewhere in this frame, or it is the first
    int m_shotFrames = 0;   ///< --shot: frames to run before the picture
    int m_frameIndex = 0;   ///< frames drawn so far (only --shot counts them)
    int m_fpsFrames = 0;
    CostMeter m_costs;             ///< what the parts of a frame cost on the CPU (CostText)
    double m_measureSeconds = 0.0; ///< --perf: the session ends after this much time; 0 in a normal run
    double m_measured = 0.0;       ///< UNITS: seconds run so far (only --perf counts them)
    GpuOthers* m_others = nullptr; ///< --perf: BORROWS, what other programs take of the GPU (app/PerfLine.h)
    script::PlayedRun m_run;          ///< --play: the steps of the script and the frame it is at; not active in a normal run
    script::GuidedWalk m_guided;      ///< --play, step `walk`
    script::FilmEye m_film;           ///< --play, step `eye`
    std::FILE* m_playOut = nullptr;   ///< --play: the file of the reports (closed in the destructor)
    std::FILE* m_traceOut = nullptr;  ///< --play: the file of the joints of every frame (step `trace`; closed in the destructor)

    // ---- the memory of the keys (a press is the edge of a key that is down)
    bool m_wireDown = false;
    bool m_detailDown = false;
    bool m_collideDown = false;
    bool m_stormDown = false;
    bool m_walkDown = false;
    bool m_turnOverDown = false;
    bool m_strollDown = false;
    bool m_stroll = false; ///< Ctrl turned the walk on: the body walks at strollSpeed instead of jogging
    bool m_resetDown = false;
    bool m_useDown = false;
    bool m_shutterDown = false;
    pad::Reader m_pad;
    pad::State m_playedPad;    ///< what the script of a played run holds
    int m_padPlace = -1;       ///< the place of the controller at Windows (0 .. 3), -1: none is found
    float m_padSearch = 0.0f;  ///< UNITS: seconds until the empty places are asked again
    bool m_mouseReady = false; ///< the mouse was captured already a frame ago: its buttons are the game's
    bool m_lightDown = false;
    bool m_mapDown = false;
    bool m_bookDown = false;
    bool m_pageOnDown = false;
    bool m_pageBackDown = false;
    bool m_markerTypeDown = false;
    bool m_zoomInDown = false;
    bool m_zoomOutDown = false;
    bool m_centreDown = false;
    bool m_deviceResetDown = false;
    bool m_resetKeyAllowed = false; // --reset-key
};

} // namespace dl
