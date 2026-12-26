// main.cpp - entry point: the log, the config, the window, the town, the GPU objects, and then the session of the town.
// Town:    data/town.dlt, written by tools/dlmap.py build (scene/Town.h), is loaded once and kept for the whole
//          run; the game cannot start without it.
// Session: app/TownSession.h is the frame loop. Everything else of the game lives in src/scene (no Windows, tested
//          without a window), src/render (Direct3D 11) and src/core (log, config, window).
// Args:    --adapter N   choose the N-th adapter listed in the log (overrides [render] adapter)
//          --start X Y Z YAW PITCH   start there instead of the town's start: the feet at X Y Z (metres, the game's axes:
//                        y up), turned YAW and PITCH (radians, as the town file's start); to look at a place of the town
//          --layer A|B|N A the evening (the town's own start), N noon, B the storm night, which ripples in from the evening at
//                        the start: a developer view (the letters are those of tools/check.py and of the title bar)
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
//                        noon, evening, night, clear, calm; A is evening, B night) or two of them, FROM>TO: the ripple from
//                        one to the other held part open, both drawn as in every change (TownSession::HoldSwitch; S is
//                        evening>night); each view
//                        runs on GPU objects of its own for SECONDS of the clock (time runs as in a normal run, each
//                        frame waits for the panel as a shown window does: TownSession::SetMeasure), then one line is
//                        added to OUT: NAME, MOMENT, the GPU memory and the private memory of the process (MB), the
//                        milliseconds of each pass on the GPU and of each part of the frame on the CPU, and the title bar,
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

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <psapi.h>

#include "app/AppConfig.h"
#include "app/Gpu.h"
#include "app/TownSession.h"
#include "core/Config.h"
#include "core/CrashReport.h"
#include "core/Log.h"
#include "core/Window.h"
#include "scene/Camera.h"
#include "scene/Town.h"
#include "render/LightingSet.h"
#include "render/PhotoTargets.h"
#include "sound/Sound.h"

#include <crtdbg.h>

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <optional>
#include <sstream>
#include <string>
#include <vector>

// WHY these two exported variables: on a laptop with two GPUs they ask the NVIDIA / AMD driver to run this program on
// the fast GPU. Device::Init also chooses the adapter itself (the log lists them); this is a second safety. They must
// be real globals with exactly these names.
extern "C"
{
    __declspec(dllexport) DWORD NvOptimusEnablement = 0x00000001;
    __declspec(dllexport) int AmdPowerXpressRequestHighPerformance = 1;
}

namespace
{

/// One picture of a shot run (--shot, --shots) or one view of a cost run (--perf): where it goes (the view's name for
/// --perf), after how many frames or seconds, and from where.
struct Shot
{
    std::string path;
    int frames = 120;
    double seconds = 0.0;   ///< --perf: how long the view runs before it is measured; 0 for a picture
    std::string moment;     ///< the MOMENT of the list's line, as --perf OUT names it; empty: as --layer or the town says
    dl::scene::Scenery scenery; ///< what it shows (with a moment)
    dl::scene::Scenery target;  ///< what the ripple held part open goes to; the same as `scenery`: no ripple
    bool ownLight = false;  ///< the moment names its light, over --light (the letters A, B and S do not)
    float lightsOut = 0.0f; ///< how far the island's lights are out: `clear=0.5` in a list
    float sailLight = -1.0f; ///< how bright the sail of the stage is: `clear=1+0.6`; negative: it is half hoisted
    int startCount = 0;     ///< how many numbers of `start` were given: 0 (the start of --start or the town), 4 or 5
    float start[5] = {};    ///< feet x y z (metres), yaw, pitch (radians), as --start
};

/// Reads shot.moment into the shot's sceneries (the MOMENT of --perf above); false for anything else.
bool ReadMoment(Shot& shot)
{
    shot.ownLight = shot.moment != "A" && shot.moment != "B" && shot.moment != "S";
    std::string text = shot.moment == "A" ? "evening" : shot.moment == "B" ? "night" : shot.moment == "S" ? "evening>night" : shot.moment;
    // `clear=0.5`: the clear night with the lights of the island half out (render/IslandLights.h)
    const std::string::size_type equals = text.find('=');
    if (equals != std::string::npos)
    {
        shot.lightsOut = static_cast<float>(std::atof(text.c_str() + equals + 1));
        // `clear=1+0.6`: and the sail of the stage up, its lamps at 0.6 (docs/DESIGN.md 8.9)
        const std::string::size_type plus = text.find('+', equals);
        shot.sailLight = plus == std::string::npos ? -1.0f : static_cast<float>(std::atof(text.c_str() + plus + 1));
        text.erase(equals);
    }
    const std::string::size_type to = text.find('>');
    const std::string first = text.substr(0, to);
    const std::string second = to == std::string::npos ? first : text.substr(to + 1);
    return dl::scene::SceneryByName(first, shot.scenery) && dl::scene::SceneryByName(second, shot.target);
}

/// The lines of a --shots or --perf LIST: `FILE MOMENT N [X Y Z YAW [PITCH]]`, N the frames of a shot or the seconds of a
/// measure. A line that cannot be read is said in the log and left out.
void ReadRunList(const char* path, const char* option, bool measure, std::vector<Shot>& shots)
{
    std::ifstream list(path);
    if (!list)
    {
        DL_LOG_ERROR("Main", "%s: %s cannot be read", option, path);
    }
    std::string line;
    while (std::getline(list, line))
    {
        std::istringstream words(line);
        Shot shot;
        double count = 0.0;
        if (!(words >> shot.path) || shot.path[0] == '#')
        {
            continue; // an empty line, or a note
        }
        if (!(words >> shot.moment >> count) || !ReadMoment(shot))
        {
            DL_LOG_ERROR("Main", "%s: not NAME A|B|S|noon|evening|night|clear|calm[>TO][=OUT[+SAIL]] N [X Y Z YAW [PITCH]]: %s",
                         option, line.c_str());
            continue;
        }
        if (measure)
        {
            shot.seconds = count;
        }
        else
        {
            shot.frames = static_cast<int>(count);
        }
        while (shot.startCount < 5 && words >> shot.start[shot.startCount])
        {
            ++shot.startCount;
        }
        if (shot.startCount != 0 && shot.startCount != 4 && shot.startCount != 5)
        {
            DL_LOG_ERROR("Main", "%s: a start takes 4 or 5 numbers: %s", option, line.c_str());
            continue;
        }
        shots.push_back(shot);
    }
}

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
    std::optional<int> startState; ///< --layer, as a prop state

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

/// Every option that ParseOptions knows.
constexpr const char* kOptions[] = {
    "--adapter", "--crash-test", "--done", "--from-eye", "--layer", "--light", "--lights-out", "--log",
    "--material-test", "--no-outline", "--overlay-test", "--perf", "--photo-test", "--play", "--player-skin", "--reset-key",
    "--save", "--shot", "--shots", "--size", "--skin-face", "--skin-file", "--skin-prop", "--skin-test",
    "--sound-test", "--start", "--story", "--title"
};

/// Reads the command line; an option without the values it needs sets none. Nothing is opened here: the
/// lists and the script are read when the run needs them.
/// WHY the loop does not skip the words of a value: no value has the name of an option, so it needs no count
/// of the words that each option takes.
Options ParseOptions(int argc, char** argv, const dl::Config& config)
{
    Options o;
    o.width = config.GetInt("window", "width", 1600);
    o.height = config.GetInt("window", "height", 900);
    for (int i = 1; i < argc; ++i)
    {
        const std::string word = argv[i];
        const int values = argc - 1 - i; // how many words follow
        const auto same = [&word](const char* option) { return word == option; };
        if (word.rfind("--", 0) == 0 && std::none_of(std::begin(kOptions), std::end(kOptions), same))
        {
            DL_LOG_WARN("Main", "%s: no such option (src/main.cpp lists them); it does nothing", word.c_str());
        }
        // ---- a test in place of the game
        if (word == "--sound-test" && o.selfTest == SelfTest::None)
        {
            o.selfTest = SelfTest::Sound;
        }
        if (word == "--crash-test" && o.selfTest == SelfTest::None)
        {
            o.selfTest = SelfTest::Crash;
        }
        if (word == "--photo-test" && o.selfTest == SelfTest::None)
        {
            o.selfTest = SelfTest::Photo;
        }
        if (word == "--overlay-test" && o.selfTest == SelfTest::None)
        {
            o.selfTest = SelfTest::Overlay;
        }
        // ---- the device and the window
        if (word == "--adapter" && values >= 1 && !o.adapter)
        {
            o.adapter = std::atoi(argv[i + 1]);
        }
        if (word == "--size" && values >= 1)
        {
            int w = 0;
            int h = 0;
            if (sscanf_s(argv[i + 1], "%dx%d", &w, &h) == 2 && w > 0 && h > 0)
            {
                o.width = w;
                o.height = h;
            }
            else
            {
                DL_LOG_ERROR("Main", "--size %s: not WxH; the window keeps %d x %d", argv[i + 1], o.width, o.height);
            }
        }
        // ---- hidden runs
        if (word == "--shot" && values >= 1)
        {
            ShotSource shot{"--shot", argv[i + 1]};
            if (values >= 2 && argv[i + 2][0] != '-')
            {
                shot.frames = std::atoi(argv[i + 2]);
            }
            o.shots.push_back(shot);
        }
        if (word == "--shots" || word == "--perf")
        {
            o.list = true;
            if (values >= 1)
            {
                o.shots.push_back({word == "--perf" ? "--perf" : "--shots", argv[i + 1]});
            }
            if (word == "--perf" && values >= 2 && o.perfOut.empty())
            {
                o.perfOut = argv[i + 2];
            }
        }
        if (word == "--play" && values >= 2)
        {
            o.played = true;
            o.playScript = argv[i + 1];
            o.playOut = argv[i + 2];
        }
        // ---- the start
        o.title = o.title || word == "--title";
        o.story = o.story || word == "--story";
        o.view = o.view || word == "--start" || word == "--layer" || word == "--material-test" || word == "--skin-test" ||
                 word == "--skin-file";
        if (word == "--save" && values >= 1 && !o.save)
        {
            o.save = argv[i + 1];
        }
        if (word == "--start" && values >= 4)
        {
            o.startCount = values >= 5 && std::strncmp(argv[i + 5], "--", 2) != 0 ? 5 : 4;
            for (int k = 0; k < o.startCount; ++k)
            {
                o.start[k] = static_cast<float>(std::atof(argv[i + 1 + k]));
            }
        }
        if (word == "--layer" && values >= 1)
        {
            const char letter = argv[i + 1][0];
            o.startState = letter == 'A' || letter == 'a'   ? dl::scene::kStateEvening
                           : letter == 'N' || letter == 'n' ? dl::scene::kStateNoon
                                                            : dl::scene::kStateStorm;
        }
        // ---- what is shown and how
        if (word == "--light" && values >= 1)
        {
            o.light = argv[i + 1];
        }
        if (word == "--lights-out" && values >= 1)
        {
            o.lightsOut = static_cast<float>(std::atof(argv[i + 1]));
        }
        o.fromEye = o.fromEye || word == "--from-eye";
        o.resetKey = o.resetKey || word == "--reset-key";
        o.noOutline = o.noOutline || word == "--no-outline";
        if (word == "--done" && values >= 1)
        {
            o.done.push_back(argv[i + 1]);
        }
        // ---- the materials and the figures
        o.materialTest = o.materialTest || word == "--material-test";
        o.skinTest = o.skinTest || word == "--skin-test";
        if (word == "--skin-file" && values >= 1)
        {
            o.skinFile = argv[i + 1];
            o.skinTest = true;
        }
        if (word == "--skin-face" && values >= 1)
        {
            o.skinFace = argv[i + 1];
        }
        if (word == "--skin-prop" && values >= 1)
        {
            o.skinProp = argv[i + 1];
        }
        if (word == "--player-skin" && values >= 1)
        {
            o.playerSkinFile = argv[i + 1];
        }
    }
    return o;
}

/// The shots and measures of this run in the order of the command line, none in a normal run.
std::vector<Shot> ReadShots(const Options& options)
{
    std::vector<Shot> shots;
    for (const ShotSource& source : options.shots)
    {
        if (std::strcmp(source.option, "--shot") == 0)
        {
            Shot shot;
            shot.path = source.path;
            shot.frames = source.frames;
            shots.push_back(shot);
        }
        else
        {
            ReadRunList(source.path.c_str(), source.option, std::strcmp(source.option, "--perf") == 0, shots);
        }
    }
    return shots;
}

/// The steps of --play's SCRIPT into `steps`, none without the option. False (and the log says why) when it cannot be read.
bool ReadPlay(const Options& options, std::vector<dl::script::Step>& steps)
{
    if (!options.played)
    {
        return true;
    }
    std::string error;
    if (!dl::script::Load(options.playScript, steps, error))
    {
        DL_LOG_ERROR("Main", "--play %s: %s", options.playScript.c_str(), error.c_str());
        return false;
    }
    DL_LOG_INFO("Main", "--play %s: %zu steps, the reports go to %s", options.playScript.c_str(), steps.size(),
                options.playOut.c_str());
    return true;
}

/// The GPU memory of this process in MB: the "Dedicated Usage" of Windows' "GPU Process Memory" counter, summed over
/// its adapters (as Task Manager shows it); -1 when the counter cannot be read. WHY this counter and not DXGI's
/// QueryVideoMemoryInfo: tools/perf.ps1 read this counter from outside before --perf, and DXGI's CurrentUsage of the
/// same adapter is some MB lower, so the old lines of build/perf.log would no longer compare.
double GpuProcessMemoryMb()
{
    PDH_HQUERY query = nullptr;
    if (PdhOpenQueryW(nullptr, 0, &query) != ERROR_SUCCESS)
    {
        return -1.0;
    }
    wchar_t path[96];
    swprintf_s(path, L"\\GPU Process Memory(pid_%lu_*)\\Dedicated Usage", GetCurrentProcessId());
    double bytes = -1.0;
    PDH_HCOUNTER counter = nullptr;
    DWORD size = 0;
    DWORD count = 0;
    if (PdhAddEnglishCounterW(query, path, 0, &counter) == ERROR_SUCCESS &&
        PdhCollectQueryData(query) == ERROR_SUCCESS &&
        PdhGetFormattedCounterArrayW(counter, PDH_FMT_DOUBLE, &size, &count, nullptr) == PDH_MORE_DATA)
    {
        // one item per adapter the process has memory on; the array's size is in bytes (the names follow the items)
        std::vector<unsigned char> buffer(size);
        auto* items = reinterpret_cast<PDH_FMT_COUNTERVALUE_ITEM_W*>(buffer.data());
        if (PdhGetFormattedCounterArrayW(counter, PDH_FMT_DOUBLE, &size, &count, items) == ERROR_SUCCESS)
        {
            bytes = 0.0;
            for (DWORD k = 0; k < count; ++k)
            {
                bytes += items[k].FmtValue.doubleValue;
            }
        }
    }
    PdhCloseQuery(query);
    return bytes < 0.0 ? -1.0 : bytes / (1024.0 * 1024.0);
}

/// One line of --perf OUT for the view just run: name, moment, the GPU memory of the process (GpuProcessMemoryMb),
/// its private memory (MB), the costs (TownSession::CostText) and the title bar (draws, triangles).
void WriteMeasure(const char* outPath, const Shot& shot, const std::string& costs, dl::Window& window)
{
    const double gpuMb = GpuProcessMemoryMb();
    PROCESS_MEMORY_COUNTERS_EX process{};
    process.cb = sizeof(process);
    GetProcessMemoryInfo(GetCurrentProcess(), reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&process), sizeof(process));
    const double privateMb = static_cast<double>(process.PrivateUsage) / (1024.0 * 1024.0);

    wchar_t title[640] = {};
    GetWindowTextW(window.Handle(), title, 640);
    char titleUtf8[1280] = {};
    WideCharToMultiByte(CP_UTF8, 0, title, -1, titleUtf8, static_cast<int>(sizeof(titleUtf8)), nullptr, nullptr);

    std::ofstream out(outPath, std::ios::app);
    out << shot.path << ' ' << shot.moment << ' ' << gpuMb << ' ' << privateMb << ' ' << costs << " | " << titleUtf8 << '\n';
    if (!out)
    {
        DL_LOG_ERROR("Main", "--perf: %s cannot be written", outPath);
    }
}

/// The start of one shot over the town's (as --start changes it: ApplyStart).
void ApplyShotStart(const Shot& shot, dl::town::TownData& town, float defaultPitch)
{
    if (shot.startCount >= 4)
    {
        town.spawn = {shot.start[0], shot.start[1], shot.start[2]};
        town.spawnYaw = shot.start[3];
        town.spawnPitch = shot.startCount == 5 ? shot.start[4] : defaultPitch;
    }
}

/// --start and --layer: a start of the town's own replaced (to look at a place of the town; the town file is not changed).
/// The pitch is optional: without it the start looks at [camera] pitch, a little down (docs/DESIGN.md 3.7).
void ApplyStart(const Options& options, dl::town::TownData& town, float defaultPitch)
{
    if (options.startCount >= 4)
    {
        town.spawn = {options.start[0], options.start[1], options.start[2]};
        town.spawnYaw = options.start[3];
        town.spawnPitch = options.startCount == 5 ? options.start[4] : defaultPitch;
        DL_LOG_INFO("Main", "start from the command line: %.2f %.2f %.2f, yaw %.2f, pitch %.2f", town.spawn.x,
                    town.spawn.y, town.spawn.z, town.spawnYaw, town.spawnPitch);
    }
    town.startState = options.startState.value_or(town.startState);
}

/// How the game begins: --title on the title, --story past it (the save goes on, else the gallery), a run without an option that
/// looks at something else on the title; None for a developer view.
/// WHY not in every run: the shots, the measures and the played check look at a place of the town in a moment they name.
dl::GameStart StartOf(const Options& options, bool shots)
{
    if (shots)
    {
        return dl::GameStart::None;
    }
    if (options.title)
    {
        return dl::GameStart::Title;
    }
    if (options.story)
    {
        return dl::GameStart::Continue;
    }
    return options.view || options.played ? dl::GameStart::None : dl::GameStart::Title;
}

/// [story] start of the config over the town's own start. False, logged, when it is not five numbers.
bool ApplyStoryStart(const dl::Config& config, dl::town::TownData& town)
{
    std::istringstream numbers(config.GetString("story", "start", ""));
    dl::Vec3 feet{};
    float yaw = 0.0f;
    float pitch = 0.0f;
    if (!(numbers >> feet.x >> feet.y >> feet.z >> yaw >> pitch))
    {
        DL_LOG_ERROR("Main", "[story] start is not X Y Z YAW PITCH: the story starts where the town says");
        return false;
    }
    town.spawn = feet;
    town.spawnYaw = yaw;
    town.spawnPitch = pitch;
    return true;
}

/// Where the story is saved: --save, else the player's own folder; empty (nothing is saved) for a played run without it.
std::filesystem::path SavePath(const Options& options)
{
    if (options.save)
    {
        return *options.save;
    }
    wchar_t folder[MAX_PATH] = {}; // WHY the wide call: the folder has the name of the person, in any script
    const DWORD length = options.played ? 0 : GetEnvironmentVariableW(L"LOCALAPPDATA", folder, MAX_PATH);
    if (length == 0 || length >= MAX_PATH)
    {
        if (!options.played)
        {
            DL_LOG_WARN("Main", "LOCALAPPDATA is not set: the story is not saved");
        }
        return {};
    }
    return std::filesystem::path(folder) / "DualLayer" / "save.txt";
}

/// What the options say of the GPU objects, before Gpu::Init reads it.
void ApplyToGpu(const Options& options, dl::Gpu& gpu)
{
    gpu.materialTest = options.materialTest;
    gpu.skinTest = options.skinTest;
    gpu.skinFile = options.skinFile;
    gpu.skinFace = options.skinFace;
    gpu.skinProp = options.skinProp;
    gpu.playerSkinFile = options.playerSkinFile;
    gpu.playerOutlined = !options.noOutline;
    if (options.lightsOut)
    {
        gpu.models.SetLightsOut(*options.lightsOut);
    }
    if (!options.light.empty())
    {
        gpu.light = dl::LightingByName(options.light);
        if (gpu.light < 0)
        {
            DL_LOG_ERROR("Main", "--light %s: not noon, evening, night or clear; each moment keeps its own",
                         options.light.c_str());
        }
    }
}

/// The town on GPU objects of its own: the game until its window closes, or one shot (`shot` not null). `play`: the steps of
/// --play, or null. Returns the exit code. WHY new GPU objects for every shot: the renderer and the traveller's clips
/// remember time, the scenery, its ripple and the last pose; made again, a shot of a batch starts from the same nothing as a
/// run of its own.
int RunTown(dl::Window& window, dl::Config& config, dl::Camera& camera, int adapter, const dl::town::TownData& town,
            const Options& options, const Shot* shot, const std::vector<dl::script::Step>* play, bool playAppend)
{
    dl::Gpu gpu(town);
    ApplyToGpu(options, gpu);
    if (shot != nullptr && shot->ownLight)
    {
        gpu.light = -1; // the light of the scenery named by the list's line, over --light
        gpu.models.SetLightsOut(shot->lightsOut);
        if (shot->sailLight >= 0.0f)
        {
            gpu.models.SetSail(dl::scene::Sail::Up);
            gpu.models.SetSailLight(shot->sailLight);
        }
    }
    if (!gpu.Init(window, config, adapter))
    {
        if (shot == nullptr && play == nullptr) // a shot or a played run has nobody at the screen to press OK: the log alone says it
        {
            MessageBoxA(window.Handle(), "Initialisation failed. See logs/dual.log", "DualLayer", MB_OK | MB_ICONERROR);
        }
        gpu.Shutdown();
        return 1;
    }
    int code = 0;
    dl::GameStart start = StartOf(options, shot != nullptr);
    int frames = 0; // --play: the frames of the sessions before
    do
    {
        const auto session = std::make_unique<dl::TownSession>(window, gpu, config, camera, adapter, town);
        if (options.fromEye)
        {
            session->SetFromEye();
        }
        if (start != dl::GameStart::None)
        {
            session->StartGame(start, SavePath(options));
        }
        else if (shot != nullptr && !shot->moment.empty())
        {
            gpu.models.GoTo(shot->scenery, 0.0f);
            if (!(shot->target == shot->scenery))
            {
                session->HoldSwitch(shot->target);
            }
        }
        else if (town.startState == dl::scene::kStateNoon)
        {
            gpu.models.GoTo(dl::scene::SceneryOf(dl::day::Moment::Noon), 0.0f);
        }
        else if (town.startState == dl::scene::kStateStorm)
        {
            gpu.models.ToggleLayer(); // --layer B: the ripple from the evening at the start
        }
        if (shot != nullptr && shot->seconds > 0.0)
        {
            session->SetMeasure(shot->seconds);
        }
        else if (shot != nullptr)
        {
            session->SetShot(shot->path, shot->frames);
        }
        for (const std::string& name : options.done)
        {
            session->SetDone(name);
        }
        if (options.resetKey)
        {
            session->AllowResetKey();
        }
        if (play != nullptr && !session->SetPlay(*play, options.playOut, playAppend || frames > 0))
        {
            DL_LOG_ERROR("Main", "--play: %s cannot be written", options.playOut.c_str());
            code = 1;
        }
        if (code == 0)
        {
            session->SkipPlay(frames);
            code = session->Run();
            frames = session->PlayedFrames();
        }
        if (code == 0 && shot != nullptr && shot->seconds > 0.0 && !options.perfOut.empty())
        {
            WriteMeasure(options.perfOut.c_str(), *shot, session->CostText(), window); // before Shutdown: the view's GPU objects are still alive
        }
        start = session->Next();
    } while (code == 0 && start != dl::GameStart::None); // each choice of the menu is a session of its own (app/GameStart.h)
    gpu.Shutdown(); // models, overlay, then the device (which reports whatever is still alive as a leak)
    return code;
}

/// The file of --log, else logs/dual.log. Read before the other options, which write into it.
const char* LogPath(int argc, char** argv)
{
    for (int i = 1; i + 1 < argc; ++i)
    {
        if (std::strcmp(argv[i], "--log") == 0)
        {
            return argv[i + 1];
        }
    }
    return "logs/dual.log";
}

int RunApp(HINSTANCE instance, int argc, char** argv)
{
    CreateDirectoryA("logs", nullptr);
    dl::log::OpenFile(LogPath(argc, argv));
    dl::crash::Install();
    DL_LOG_INFO("Main", "start");

    dl::Config config;
    dl::Camera camera;
    dl::LoadConfig(config, camera);
    const Options options = ParseOptions(argc, argv, config);
    if (options.selfTest != SelfTest::None || options.played || options.list)
    {
        // nobody is at the screen: a crash or an assert ends the run with its exit code, and brings up no box that waits for OK
        SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
        _set_error_mode(_OUT_TO_STDERR);
        _CrtSetReportMode(_CRT_ASSERT, _CRTDBG_MODE_FILE); // the checks of the Debug library, as an index past the end of a vector
        _CrtSetReportFile(_CRT_ASSERT, _CRTDBG_FILE_STDERR);
    }
    if (options.selfTest == SelfTest::Crash)
    {
        volatile int* nowhere = nullptr; // volatile: the compiler must keep the write
        *nowhere = 1;
    }
    if (options.selfTest != SelfTest::None)
    {
        const int failed = options.selfTest == SelfTest::Sound   ? dl::sound::RunSoundTest(config)
                           : options.selfTest == SelfTest::Photo ? dl::RunPhotoTest()
                                                                 : dl::RunOverlayTest();
        dl::log::Close();
        return failed;
    }
    const std::vector<Shot> shots = ReadShots(options);
    std::vector<dl::script::Step> steps;
    if (!ReadPlay(options, steps))
    {
        dl::log::Close();
        return 2;
    }
    if (shots.empty() && options.list)
    {
        DL_LOG_ERROR("Main", "the list of --shots or --perf holds no line that can be run"); // not the game in a window that no script waits for
        dl::log::Close();
        return 2;
    }
    const std::vector<dl::script::Step>* play = options.played ? &steps : nullptr;
    const bool shown = shots.empty() && !options.played; // else nobody is at the screen: no window, no box to press OK in

    dl::Window window;
    if (!window.Create(instance, L"DualLayer", options.width, options.height, shown))
    {
        return 1;
    }

    const int adapter = options.adapter.value_or(config.GetInt("render", "adapter", -1));

    static dl::town::TownData town; // WHY static: a few MB, kept for the whole run
    std::string error;
    if (!town.Load(dl::town::kPath, error))
    {
        DL_LOG_ERROR("Main", "the town could not be loaded: %s", error.c_str());
        if (shown)
        {
            MessageBoxA(window.Handle(), "The town could not be loaded. See logs/dual.log", "DualLayer",
                        MB_OK | MB_ICONERROR);
        }
        return 1;
    }
    DL_LOG_INFO("Main", "town: %zu polygons, %zu materials, %zu places, %zu things", town.polygons.size(),
                town.materials.size(), town.places.size(), town.things.size());
    const float defaultPitch = config.GetFloat("camera", "pitch", -0.15f);
    if (StartOf(options, !shots.empty()) != dl::GameStart::None)
    {
        ApplyStoryStart(config, town);
    }
    ApplyStart(options, town, defaultPitch); // over the story's

    int code = 0;
    if (shots.empty())
    {
        code = RunTown(window, config, camera, adapter, town, options, nullptr, play, false);
    }
    // every shot from the same start as a run of its own: the town's start (after --start and --layer), the config
    // and the camera as read, the shot's own start over them
    const dl::Vec3 spawn = town.spawn;
    const float spawnYaw = town.spawnYaw;
    const float spawnPitch = town.spawnPitch;
    for (std::size_t k = 0; k < shots.size() && code == 0; ++k)
    {
        town.spawn = spawn;
        town.spawnYaw = spawnYaw;
        town.spawnPitch = spawnPitch;
        ApplyShotStart(shots[k], town, defaultPitch);
        dl::Config shotConfig = config;
        dl::Camera shotCamera = camera;
        DL_LOG_INFO("Main", "shot %zu of %zu: %s", k + 1, shots.size(), shots[k].path.c_str());
        // WHY append after the first shot: OUT then holds the reports of every shot, in order
        code = RunTown(window, shotConfig, shotCamera, adapter, town, options, &shots[k], play, k > 0);
    }
    DL_LOG_INFO("Main", "shutdown");
    dl::log::Close();
    return code;
}

/// The game reads its files from the folder it is started in: the repository, or the folder of tools/package.ps1. Started from
/// elsewhere (a shortcut, a command line), it goes to its own folder when the files are there.
void FindFiles()
{
    std::error_code failed;
    wchar_t exe[1024] = {}; // UNITS: characters; a longer path is cut, and then no file is found there
    const DWORD length = GetModuleFileNameW(nullptr, exe, static_cast<DWORD>(std::size(exe)));
    if (std::filesystem::exists(dl::kConfigPath, failed) || length == 0 || length >= std::size(exe))
    {
        return;
    }
    const std::filesystem::path folder = std::filesystem::path(exe).parent_path();
    if (std::filesystem::exists(folder / dl::kConfigPath, failed))
    {
        std::filesystem::current_path(folder, failed);
    }
}

} // namespace

int WINAPI WinMain(HINSTANCE instance, HINSTANCE, LPSTR, int)
{
    FindFiles();
    return RunApp(instance, __argc, __argv);
}
