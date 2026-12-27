// CommandLine.h - what a run of the game is asked for: its options read once into one struct (Options), and the lists of shots and the script that they name.
// No Windows and no Direct3D: tests/test_commandline.cpp reads every kind of line.
// Args:    --adapter N   choose the N-th adapter listed in the log (overrides [render] adapter)
//          --start X Y Z YAW PITCH   start there instead of the town's start: the feet at X Y Z (metres, the game's axes:
//                        y up), turned YAW and PITCH (radians, as the town file's start); to look at a place of the town
//          --moment evening|noon|night   a developer view of that moment: the evening is the town's own start, the night ripples in from
//                        it at the start
//          --light noon|evening|night|clear   every picture is drawn in that set of light (render/LightingSet.h,
//                        [light.NAME] of the config), whatever the moment; a developer view of the four lightings
//          --size WxH    the window's client size in place of [window] width and height (tools/perf.ps1 measures at
//                        the size of the budget, docs/DESIGN.md 11)
//          --shot FILE [N]   time runs in fixed steps of 1/60 s; frame N (default 120) is written to FILE (PNG) and
//                        the game closes: two shots before and after a change of the renderer are compared by
//                        tools/same.py frame
//          --lights-out N   how far the lights of the island are out on the clear night, 0 .. 1 (render/IslandLights.h)
//          --shots LIST  many shots in one run: LIST is a text file of lines `FILE MOMENT N [X Y Z YAW [PITCH]]`
//                        (FILE without spaces; MOMENT as for --perf, `clear=0.5` the clear night with --lights-out 0.5; the numbers of --start, without them the town's
//                        start; # starts a note). The town is read once; each shot is drawn by GPU objects made for it
//                        alone, so its picture is that of --shot. With either option the window is never shown: the
//                        shots of tools/shots.py and tools/same.py do not take the screen or the focus while the author
//                        works
//          --perf LIST OUT   the cost of views in one hidden run (tools/perf.ps1): LIST is a text file of lines
//                        `NAME MOMENT SECONDS [X Y Z YAW [PITCH]]`, MOMENT the name of a scenery (scene/Scenery.h SceneryByName:
//                        noon, evening, night, clear, calm) or two of them, FROM>TO: the ripple from one to the other held part
//                        open, both drawn as in every change (TownSession::HoldSwitch); each view runs on GPU objects of its own for SECONDS of the clock (time runs as in a normal run, each
//                        frame waits for the panel as a shown window does: TownSession::SetMeasure), then one line is
//                        added to OUT: NAME, MOMENT, the GPU memory and the private memory of the process (MB), the
//                        milliseconds of each pass on the GPU and of each part of the frame on the CPU, what other programs took of
//                        the GPU meanwhile (app/PerfLine.h GpuOthers), and the title bar,
//                        which holds the draws and the triangles. The window is never
//                        shown, as with --shots
//          --title       the game from its title (docs/DESIGN.md 4). A run with no option that places the start is one; a
//                        played run is one only with this option or the next
//          --story       past the title: the save goes on, or a new game starts at night on the lighthouse gallery ([story]
//                        start); with --start it begins there instead
//          --save FILE   the save of the story in place of %LOCALAPPDATA%\DualLayer\save.txt; a played run saves only with it
//          --from-eye    with --shot or --shots: from her eye through the viewfinder's lens, no figure and no overlay
//          --done NAME   the thing of that name is done from the start, as by her hand before the storm (to look
//                        at the trace it leaves)
//          --log FILE    the log goes there in place of logs/dual.log, so two runs from one folder do not write over each other's
//                        (tools/check.py); a crash still leaves its minidump in logs/
//          --reset-key   F9 makes every GPU object again, as after a lost device (tools/check.py presses it)
//          --play SCRIPT OUT   a played run (app/Script.h): the window is never shown, time runs in fixed steps of
//                        1/60 s, the keys are the script's (the keyboard is not read) and its reports of the state go to
//                        OUT, one line each; the script's last step closes the game. tools/check.py plays the game so
//                        while the author works. With --shot or --shots every shot plays the script from its first
//                        frame: a picture of the traveller in motion (a jog, a sprint) at the shot's frame; the shot's
//                        frame ends it (the script's close is left out) and OUT holds the reports of every shot
//          --material-test   a checker cube and a cut-out leaf in front of the start, drawn with the materials of
//                        data/test/materials.ini (render/Material.h); with --start, anywhere in the town
//          --photo-test  the live photos' targets and grade alone, on a device of their own (no window): two plain
//                        pictures graded and read back, 0 when they look as shaders/photo.hlsli says
//                        (render/PhotoTargets.h)
//          --overlay-test   a page of the overlay with pictures, on devices of its own (no window), read back: 0 when the
//                        colours, the order and the missing card are right; the page is logs/overlay_test.png
//                        (render/Overlay.h)
//          --sound-test  the sound alone, silent (the master at 0): a voice for every sound of data/sounds.tsv runs
//                        for 1.5 s (half a second in each moment), and the game closes with 0 when every one played
//                        and the engine was not lost (sound/Sound.h); no window
//          --crash-test  writes to address 0: the report of a crash must follow (core/CrashReport.h); no window
//          --skin-test   the skinned test figure (data/test/figure.dls, tools/skin/figure.py) swaying beside the
//                        start, drawn by the skinning of render/SkinModel.h
//          --skin-file FILE   a cooked character (tools/skin/cook.py) in the place of the test figure, standing still
//                        at rest (no pose yet: a VRoid figure stands in its T-pose); FILE from the project root
//          --skin-face NAME   with --skin-test: the figure shows the expression NAME ("blink", "happy", VRoid's own)
//          --skin-prop JOINT   with --skin-test: the figure holds a test box at the joint JOINT ("rightHand")
//          --player-skin FILE   this cooked character (tools/skin/cook.py) is the traveller in place of [player] skin
//                        of the config (build/skin/player.dls); FILE from the project root. It moves by the clips of
//                        the .dla of the same name beside it (tools/skin/keyed.py), else stands in its base pose; a
//                        file that cannot be read gives the test figure (data/test/figure.dls)
//          --no-outline   that character is somebody else than Nagi: no outline (DESIGN 6.7; tools/skin/portraits.py)
#pragma once

#include "app/Script.h"
#include "core/Config.h"
#include "scene/Scenery.h"

#include <optional>
#include <string>
#include <vector>

namespace dl
{

/// One picture of a shot run (--shot, --shots) or one view of a cost run (--perf): where it goes (the view's name for
/// --perf), after how many frames or seconds, and from where.
struct Shot
{
    std::string path;
    int frames = 120;
    double seconds = 0.0;   ///< --perf: how long the view runs before it is measured; 0 for a picture
    std::string moment;     ///< the MOMENT of the list's line, as --perf OUT names it; empty: as --moment or the town says
    scene::Scenery scenery; ///< what it shows (with a moment)
    scene::Scenery target;  ///< what the ripple held part open goes to; the same as `scenery`: no ripple
    float lightsOut = 0.0f; ///< how far the island's lights are out: `clear=0.5` in a list
    float sailLight = -1.0f; ///< how bright the sail of the stage is: `clear=1+0.6`; negative: it is half hoisted
    int startCount = 0;     ///< how many numbers of `start` were given: 0 (the start of --start or the town), 4 or 5
    float start[5] = {};    ///< feet x y z (metres), yaw, pitch (radians), as --start
};

/// A check of one part that opens no window and ends the program.
enum class SelfTest
{
    None,
    Sound,
    Crash,
    Photo,
    Overlay
};

/// Where shots come from: --shot FILE [N], or the LIST of --shots or --perf.
struct ShotSource
{
    const char* option = "";
    std::string path;
    int frames = 120; ///< --shot only
};

/// The command line, read once (the options are described at the top of this file).
struct Options
{
    SelfTest selfTest = SelfTest::None; ///< the first one given
    std::optional<int> adapter;         ///< the first one given
    int width = 0;                      ///< UNITS: pixels: [window] width and height, or --size
    int height = 0;

    std::vector<ShotSource> shots; ///< in the order given
    bool list = false;             ///< --shots or --perf is there, so a run without a shot is a mistake
    std::string perfOut;

    bool played = false;
    std::string playScript;
    std::string playOut;

    bool title = false;
    bool story = false;
    bool view = false; ///< an option that looks at something else than the story
    std::optional<std::string> save;
    int startCount = 0; ///< how many numbers of `start` were given: 0, 4 or 5 (as Shot)
    float start[5] = {};
    std::optional<int> startState; ///< --moment, as a prop state

    std::string light;
    std::optional<float> lightsOut;
    bool fromEye = false;
    bool resetKey = false;
    std::vector<std::string> done;

    bool materialTest = false;
    bool skinTest = false;
    std::string skinFile;
    std::string skinFace;
    std::string skinProp;
    std::string playerSkinFile;
    bool noOutline = false;
};

/// Reads the command line; an option without the values it needs sets none. Nothing is opened here: the lists and the script are read when the
/// run needs them.
Options ParseOptions(int argc, const char* const* argv, const Config& config);

/// The file of --log, else logs/dual.log. Read before the other options, which write into it.
const char* LogPath(int argc, const char* const* argv);

/// The shots and measures of this run in the order of the command line, none in a normal run. A line of a list that cannot be read is said in the
/// log and left out.
std::vector<Shot> ReadShots(const Options& options);

/// The steps of --play's SCRIPT into `steps`, none without the option. False (and the log says why) when it cannot be read.
bool ReadPlay(const Options& options, std::vector<script::Step>& steps);

} // namespace dl
