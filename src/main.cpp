// main.cpp - entry point: the log, the config, the window, the town, the GPU objects, and then the session of the town.
// Town:    data/town.dlt, written by tools/dlmap.py build (scene/Town.h), is loaded once and kept for the whole
//          run; the game cannot start without it.
// Session: app/TownSession.h is the frame loop. Everything else of the game lives in src/scene (no Windows, tested
//          without a window), src/render (Direct3D 11) and src/core (log, config, window).
// Args:    --adapter N   choose the N-th adapter listed in the log (overrides [render] adapter)
//          --start X Y Z YAW PITCH   start there instead of the town's start: the feet at X Y Z (metres, the game's axes:
//                        y up), turned YAW and PITCH (radians, as the town file's start); to look at a place of the town
//          --layer A|B|N A the evening, N noon, B the storm night, which ripples in from A at the start: a developer view (the town
//                        starts in A)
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
//                        added to OUT: NAME, MOMENT, the GPU memory and the private memory of the process (MB) and the
//                        title bar, which holds the GPU time per pass, the draws and the triangles. The window is never
//                        shown, as with --shots
//          --title       the game from its title (docs/DESIGN.md 4). A run with no option that places the start is one; a
//                        played run is one only with this option or the next
//          --story       past the title: the save goes on, or a new game starts at night on the lighthouse gallery ([story]
//                        start); with --start it begins there instead
//          --save FILE   the save of the story in place of %LOCALAPPDATA%\DualLayer\save.txt; a played run saves only with it
//          --from-eye    with --shot or --shots: from her eye through the viewfinder's lens, no figure and no overlay
//          --done NAME   the thing of that name is done in A at the start (to look at what B makes of it)
//          --reset-key   F9 makes every GPU object again, as after a lost device (tools/check.ps1 presses it)
//          --play SCRIPT OUT   a played run (app/Script.h): the window is never shown, time runs in fixed steps of
//                        1/60 s, the keys are the script's (the keyboard is not read) and its reports of the state go to
//                        OUT, one line each; the script's last step closes the game. tools/check.ps1 plays the game so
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

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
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

/// The N of `--adapter N`, or -2 when it was not given.
int ParseAdapterArg(int argc, char** argv)
{
    for (int i = 1; i + 1 < argc; ++i)
    {
        if (std::strcmp(argv[i], "--adapter") == 0)
        {
            return std::atoi(argv[i + 1]);
        }
    }
    return -2;
}

/// The W and H of `--size WxH` into `width` and `height`, which keep their values when the option is missing or
/// malformed (the log says so).
void ParseSizeArg(int argc, char** argv, int& width, int& height)
{
    for (int i = 1; i + 1 < argc; ++i)
    {
        if (std::strcmp(argv[i], "--size") == 0)
        {
            int w = 0;
            int h = 0;
            if (sscanf_s(argv[i + 1], "%dx%d", &w, &h) == 2 && w > 0 && h > 0)
            {
                width = w;
                height = h;
            }
            else
            {
                DL_LOG_ERROR("Main", "--size %s: not WxH; the window keeps %d x %d", argv[i + 1], width, height);
            }
        }
    }
}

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
    bool ownLight = false;  ///< the moment names its light, over --light (A, B and S do not)
    float lightsOut = 0.0f; ///< how far the island's lights are out: `clear=0.5` in a list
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
            DL_LOG_ERROR("Main", "%s: not NAME A|B|S|noon|evening|night|clear|calm[>TO][=OUT] N [X Y Z YAW [PITCH]]: %s",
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

/// --shot FILE [N], --shots LIST and --perf LIST OUT: the shots and measures of this run, none in a normal run.
std::vector<Shot> ParseShotArgs(int argc, char** argv)
{
    std::vector<Shot> shots;
    for (int i = 1; i + 1 < argc; ++i)
    {
        if (std::strcmp(argv[i], "--shot") == 0)
        {
            Shot shot;
            shot.path = argv[i + 1];
            if (i + 2 < argc && argv[i + 2][0] != '-')
            {
                shot.frames = std::atoi(argv[i + 2]);
            }
            shots.push_back(shot);
        }
        if (std::strcmp(argv[i], "--shots") == 0)
        {
            ReadRunList(argv[i + 1], "--shots", false, shots);
        }
        if (std::strcmp(argv[i], "--perf") == 0)
        {
            ReadRunList(argv[i + 1], "--perf", true, shots);
        }
    }
    return shots;
}

/// The OUT of `--perf LIST OUT`, or null.
const char* ParsePerfOut(int argc, char** argv)
{
    for (int i = 1; i + 2 < argc; ++i)
    {
        if (std::strcmp(argv[i], "--perf") == 0)
        {
            return argv[i + 2];
        }
    }
    return nullptr;
}

/// `--play SCRIPT OUT`: the steps of SCRIPT into `steps` and OUT into `out`. False (and the log says why) when SCRIPT
/// cannot be read; true with `out` null when the option is not given.
bool ParsePlayArgs(int argc, char** argv, std::vector<dl::script::Step>& steps, const char*& out)
{
    out = nullptr;
    for (int i = 1; i + 2 < argc; ++i)
    {
        if (std::strcmp(argv[i], "--play") == 0)
        {
            std::string error;
            if (!dl::script::Load(argv[i + 1], steps, error))
            {
                DL_LOG_ERROR("Main", "--play %s: %s", argv[i + 1], error.c_str());
                return false;
            }
            out = argv[i + 2];
            DL_LOG_INFO("Main", "--play %s: %zu steps, the reports go to %s", argv[i + 1], steps.size(), out);
        }
    }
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
/// its private memory (MB) and the title bar (GPU time per pass, draws, triangles).
void WriteMeasure(const char* outPath, const Shot& shot, dl::Window& window)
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
    out << shot.path << ' ' << shot.moment << ' ' << gpuMb << ' ' << privateMb << ' ' << titleUtf8
        << '\n';
    if (!out)
    {
        DL_LOG_ERROR("Main", "--perf: %s cannot be written", outPath);
    }
}

/// The start of one shot over the town's (as --start changes it: ApplyStartArgs).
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
void ApplyStartArgs(int argc, char** argv, dl::town::TownData& town, float defaultPitch)
{
    for (int i = 1; i < argc; ++i)
    {
        if (std::strcmp(argv[i], "--start") == 0 && i + 4 < argc)
        {
            town.spawn = {static_cast<float>(std::atof(argv[i + 1])), static_cast<float>(std::atof(argv[i + 2])),
                          static_cast<float>(std::atof(argv[i + 3]))};
            town.spawnYaw = static_cast<float>(std::atof(argv[i + 4]));
            const bool pitchGiven = i + 5 < argc && std::strncmp(argv[i + 5], "--", 2) != 0;
            town.spawnPitch = pitchGiven ? static_cast<float>(std::atof(argv[i + 5])) : defaultPitch;
            DL_LOG_INFO("Main", "start from the command line: %.2f %.2f %.2f, yaw %.2f, pitch %.2f", town.spawn.x,
                        town.spawn.y, town.spawn.z, town.spawnYaw, town.spawnPitch);
        }
        if (std::strcmp(argv[i], "--layer") == 0 && i + 1 < argc)
        {
            const char word = argv[i + 1][0];
            town.startState = word == 'A' || word == 'a'   ? dl::scene::kStateEvening
                              : word == 'N' || word == 'n' ? dl::scene::kStateNoon
                                                           : dl::scene::kStateStorm;
        }
    }
}

bool HasArg(int argc, char** argv, const char* option)
{
    for (int i = 1; i < argc; ++i)
    {
        if (std::strcmp(argv[i], option) == 0)
        {
            return true;
        }
    }
    return false;
}

/// How the game begins: --title on the title, --story past it (the save goes on, else the gallery), a run without an option that
/// looks at something else on the title; None for a developer view.
/// WHY not in every run: the shots, the measures and the played check look at a place of the town in a moment they name.
dl::GameStart StartOf(int argc, char** argv, bool shots, bool played)
{
    if (shots)
    {
        return dl::GameStart::None;
    }
    if (HasArg(argc, argv, "--title"))
    {
        return dl::GameStart::Title;
    }
    if (HasArg(argc, argv, "--story"))
    {
        return dl::GameStart::Continue;
    }
    for (const char* other : {"--start", "--layer", "--material-test", "--skin-test", "--skin-file"})
    {
        if (HasArg(argc, argv, other))
        {
            return dl::GameStart::None;
        }
    }
    return played ? dl::GameStart::None : dl::GameStart::Title;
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
std::filesystem::path SavePath(int argc, char** argv, bool played)
{
    for (int i = 1; i + 1 < argc; ++i)
    {
        if (std::strcmp(argv[i], "--save") == 0)
        {
            return argv[i + 1];
        }
    }
    wchar_t folder[MAX_PATH] = {}; // WHY the wide call: the folder has the name of the person, in any script
    const DWORD length = played ? 0 : GetEnvironmentVariableW(L"LOCALAPPDATA", folder, MAX_PATH);
    if (length == 0 || length >= MAX_PATH)
    {
        if (!played)
        {
            DL_LOG_WARN("Main", "LOCALAPPDATA is not set: the story is not saved");
        }
        return {};
    }
    return std::filesystem::path(folder) / "DualLayer" / "save.txt";
}

/// The town on GPU objects of its own: the game until its window closes, or one shot (`shot` not null). Returns the
/// exit code. WHY new GPU objects for every shot: the renderer and the traveller's clips remember time, the scenery,
/// its ripple and the last pose; made again, a shot of a batch starts from the same nothing as a run of its own.
int RunTown(dl::Window& window, dl::Config& config, dl::Camera& camera, int adapter, const dl::town::TownData& town,
            int argc, char** argv, const Shot* shot, const char* perfOut, const std::vector<dl::script::Step>* play,
            const char* playOut, bool playAppend)
{
    dl::Gpu gpu(town);
    for (int i = 1; i < argc; ++i)
    {
        gpu.materialTest = gpu.materialTest || std::strcmp(argv[i], "--material-test") == 0;
        gpu.skinTest = gpu.skinTest || std::strcmp(argv[i], "--skin-test") == 0;
        if (std::strcmp(argv[i], "--skin-file") == 0 && i + 1 < argc)
        {
            gpu.skinFile = argv[++i];
            gpu.skinTest = true;
        }
        if (std::strcmp(argv[i], "--skin-face") == 0 && i + 1 < argc)
        {
            gpu.skinFace = argv[++i];
        }
        if (std::strcmp(argv[i], "--skin-prop") == 0 && i + 1 < argc)
        {
            gpu.skinProp = argv[++i];
        }
        if (std::strcmp(argv[i], "--player-skin") == 0 && i + 1 < argc)
        {
            gpu.playerSkinFile = argv[++i];
        }
        if (std::strcmp(argv[i], "--lights-out") == 0 && i + 1 < argc)
        {
            gpu.models.SetLightsOut(static_cast<float>(std::atof(argv[++i])));
        }
        if (std::strcmp(argv[i], "--light") == 0 && i + 1 < argc)
        {
            gpu.light = dl::LightingByName(argv[++i]);
            if (gpu.light < 0)
            {
                DL_LOG_ERROR("Main", "--light %s: not noon, evening, night or clear; each moment keeps its own", argv[i]);
            }
        }
    }
    if (shot != nullptr && shot->ownLight)
    {
        gpu.light = -1; // the light of the scenery named by the list's line, over --light
        gpu.models.SetLightsOut(shot->lightsOut);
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
    dl::GameStart start = StartOf(argc, argv, shot != nullptr, play != nullptr);
    int frames = 0; // --play: the frames of the sessions before
    do
    {
        const auto session = std::make_unique<dl::TownSession>(window, gpu, config, camera, adapter, town);
        if (HasArg(argc, argv, "--from-eye"))
        {
            session->SetFromEye();
        }
        if (start != dl::GameStart::None)
        {
            session->StartGame(start, SavePath(argc, argv, play != nullptr));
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
        for (int i = 1; i + 1 < argc; ++i)
        {
            if (std::strcmp(argv[i], "--done") == 0)
            {
                session->SetDone(argv[i + 1]);
            }
        }
        for (int i = 1; i < argc; ++i)
        {
            if (std::strcmp(argv[i], "--reset-key") == 0)
            {
                session->AllowResetKey();
            }
        }
        if (play != nullptr && !session->SetPlay(*play, playOut, playAppend || frames > 0))
        {
            DL_LOG_ERROR("Main", "--play: %s cannot be written", playOut);
            code = 1;
        }
        if (code == 0)
        {
            session->SkipPlay(frames);
            code = session->Run();
            frames = session->PlayedFrames();
        }
        if (code == 0 && shot != nullptr && shot->seconds > 0.0 && perfOut != nullptr)
        {
            WriteMeasure(perfOut, *shot, window); // before Shutdown: the view's GPU objects are still alive
        }
        start = session->Next();
    } while (code == 0 && start != dl::GameStart::None); // each choice of the menu is a session of its own (app/GameStart.h)
    gpu.Shutdown(); // models, overlay, then the device (which reports whatever is still alive as a leak)
    return code;
}

int RunApp(HINSTANCE instance, int argc, char** argv)
{
    CreateDirectoryA("logs", nullptr);
    dl::log::OpenFile("logs/dual.log");
    dl::crash::Install();
    DL_LOG_INFO("Main", "start");

    dl::Config config;
    dl::Camera camera;
    dl::LoadConfig(config, camera);
    for (int i = 1; i < argc; ++i)
    {
        if (std::strcmp(argv[i], "--sound-test") == 0)
        {
            const int sound = dl::sound::RunSoundTest(config);
            dl::log::Close();
            return sound;
        }
        if (std::strcmp(argv[i], "--crash-test") == 0)
        {
            volatile int* nowhere = nullptr; // volatile: the compiler must keep the write
            *nowhere = 1;
        }
        if (std::strcmp(argv[i], "--photo-test") == 0)
        {
            const int photo = dl::RunPhotoTest();
            dl::log::Close();
            return photo;
        }
        if (std::strcmp(argv[i], "--overlay-test") == 0)
        {
            const int overlay = dl::RunOverlayTest();
            dl::log::Close();
            return overlay;
        }
    }
    const std::vector<Shot> shots = ParseShotArgs(argc, argv);
    const char* perfOut = ParsePerfOut(argc, argv);
    std::vector<dl::script::Step> play;
    const char* playOut = nullptr;
    if (!ParsePlayArgs(argc, argv, play, playOut))
    {
        dl::log::Close();
        return 2;
    }
    if (shots.empty() && (HasArg(argc, argv, "--shots") || HasArg(argc, argv, "--perf")))
    {
        DL_LOG_ERROR("Main", "the list of --shots or --perf holds no line that can be run"); // not the game in a window that no script waits for
        dl::log::Close();
        return 2;
    }

    int width = config.GetInt("window", "width", 1600);
    int height = config.GetInt("window", "height", 900);
    ParseSizeArg(argc, argv, width, height);
    dl::Window window;
    if (!window.Create(instance, L"DualLayer", width, height, shots.empty() && playOut == nullptr))
    {
        return 1;
    }

    int adapter = config.GetInt("render", "adapter", -1);
    const int adapterArg = ParseAdapterArg(argc, argv);
    if (adapterArg != -2)
    {
        adapter = adapterArg;
    }

    static dl::town::TownData town; // WHY static: a few MB, kept for the whole run
    std::string error;
    if (!town.Load(dl::town::kPath, error))
    {
        DL_LOG_ERROR("Main", "the town could not be loaded: %s", error.c_str());
        if (shots.empty() && playOut == nullptr)
        {
            MessageBoxA(window.Handle(), "The town could not be loaded. See logs/dual.log", "DualLayer",
                        MB_OK | MB_ICONERROR);
        }
        return 1;
    }
    DL_LOG_INFO("Main", "town: %zu polygons, %zu materials, %zu places, %zu things", town.polygons.size(),
                town.materials.size(), town.places.size(), town.things.size());
    const float defaultPitch = config.GetFloat("camera", "pitch", -0.15f);
    if (StartOf(argc, argv, !shots.empty(), playOut != nullptr) != dl::GameStart::None)
    {
        ApplyStoryStart(config, town);
    }
    ApplyStartArgs(argc, argv, town, defaultPitch); // over the story's

    int code = 0;
    if (shots.empty())
    {
        code = RunTown(window, config, camera, adapter, town, argc, argv, nullptr, nullptr, playOut ? &play : nullptr,
                       playOut, false);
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
        code = RunTown(window, shotConfig, shotCamera, adapter, town, argc, argv, &shots[k], perfOut,
                       playOut ? &play : nullptr, playOut, k > 0);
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
