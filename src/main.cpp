// main.cpp - entry point: the log, the config, the window, the town, the GPU objects, and then the session of the town.
// Town:    data/town.dlt, written by tools/dlmap.py build (scene/Town.h), is loaded once and kept for the whole
//          run; the game cannot start without it.
// Session: app/TownSession.h is the frame loop. Everything else of the game lives in src/scene (no Windows, tested
//          without a window), src/render (Direct3D 11) and src/core (log, config, window).
// Args:    --adapter N   choose the N-th adapter listed in the log (overrides [render] adapter)
//          --start X Y Z YAW PITCH   start there instead of the town's start: the feet at X Y Z (metres, the game's axes:
//                        y up), turned YAW and PITCH (radians, as the town file's start); to look at a place of the town
//          --layer A|B   start in that moment (the town starts in B)
//          --shot FILE [N]   time runs in fixed steps of 1/60 s; frame N (default 120) is written to FILE (PNG) and
//                        the game closes: two shots before and after a change of the renderer are compared by
//                        tools/same.py frame
//          --shots LIST  many shots in one run: LIST is a text file of lines `FILE A|B N [X Y Z YAW [PITCH]]` (FILE
//                        without spaces; the numbers of --start, without them the town's start; # starts a note). The town is read once; each shot is
//                        drawn by GPU objects made for it alone, so its picture is that of --shot. With either
//                        option the window is never shown: the shots of tools/shots.py and tools/same.py do not take
//                        the screen or the focus while the author works
//          --done NAME   the thing of that name is done in A at the start (to look at what B makes of it; the sea
//                        gate also plays the ending of the first question)
//          --material-test   a checker cube and a cut-out leaf in front of the start, drawn with the materials of
//                        data/test/materials.ini (render/Material.h); with --start, anywhere in the town
//          --skin-test   the skinned test figure (data/test/figure.dls, tools/skin/figure.py) swaying beside the
//                        start, drawn by the skinning of render/SkinModel.h
//          --skin-file FILE   a cooked character (tools/skin/cook.py) in the place of the test figure, standing still
//                        at rest (no pose yet: a VRoid figure stands in its T-pose); FILE from the project root
//          --player-skin FILE   this cooked character (tools/skin/cook.py) is the traveller in place of [player] skin
//                        of the config (build/skin/player.dls); FILE from the project root. It moves by the clips of
//                        the .dla of the same name beside it (tools/skin/clips.py), else stands in its base pose; a
//                        file that cannot be read gives the test figure (data/test/figure.dls)

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include "app/AppConfig.h"
#include "app/Gpu.h"
#include "app/TownSession.h"
#include "core/Config.h"
#include "core/Log.h"
#include "core/Window.h"
#include "scene/Camera.h"
#include "scene/Town.h"

#include <cstdlib>
#include <cstring>
#include <fstream>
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

/// One picture of a shot run (--shot, --shots): where it goes, after how many frames, and from where.
struct Shot
{
    std::string path;
    int frames = 120;
    int layer = -1;         ///< 0 A, 1 B; -1: as --layer or the town says
    int startCount = 0;     ///< how many numbers of `start` were given: 0 (the start of --start or the town), 4 or 5
    float start[5] = {};    ///< feet x y z (metres), yaw, pitch (radians), as --start
};

/// --shot FILE [N] and --shots LIST: the shots of this run, none in a normal run. A line of LIST that cannot be read
/// is said in the log and left out.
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
            std::ifstream list(argv[i + 1]);
            if (!list)
            {
                DL_LOG_ERROR("Main", "--shots: %s cannot be read", argv[i + 1]);
            }
            std::string line;
            while (std::getline(list, line))
            {
                std::istringstream words(line);
                Shot shot;
                std::string layer;
                if (!(words >> shot.path) || shot.path[0] == '#')
                {
                    continue; // an empty line, or a note
                }
                if (!(words >> layer >> shot.frames) || (layer != "A" && layer != "B"))
                {
                    DL_LOG_ERROR("Main", "--shots: not FILE A|B N [X Y Z YAW [PITCH]]: %s", line.c_str());
                    continue;
                }
                shot.layer = layer == "A" ? 0 : 1;
                while (shot.startCount < 5 && words >> shot.start[shot.startCount])
                {
                    ++shot.startCount;
                }
                if (shot.startCount != 0 && shot.startCount != 4 && shot.startCount != 5)
                {
                    DL_LOG_ERROR("Main", "--shots: a start takes 4 or 5 numbers: %s", line.c_str());
                    continue;
                }
                shots.push_back(shot);
            }
        }
    }
    return shots;
}

/// The start of one shot over the town's (as --start and --layer change it: ApplyStartArgs).
void ApplyShotStart(const Shot& shot, dl::town::TownData& town, float defaultPitch)
{
    if (shot.startCount >= 4)
    {
        town.spawn = {shot.start[0], shot.start[1], shot.start[2]};
        town.spawnYaw = shot.start[3];
        town.spawnPitch = shot.startCount == 5 ? shot.start[4] : defaultPitch;
    }
    if (shot.layer >= 0)
    {
        town.startLayer = shot.layer;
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
            town.startLayer = (argv[i + 1][0] == 'A' || argv[i + 1][0] == 'a') ? 0 : 1;
        }
    }
}

/// The town on GPU objects of its own: the game until its window closes, or one shot (`shot` not null). Returns the
/// exit code. WHY new GPU objects for every shot: the renderer and the traveller's clips remember time, the ripple of
/// the layer and the last pose; made again, a shot of a batch starts from the same nothing as a run of its own.
int RunTown(dl::Window& window, dl::Config& config, dl::Camera& camera, int adapter, const dl::town::TownData& town,
            int argc, char** argv, const Shot* shot)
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
        if (std::strcmp(argv[i], "--player-skin") == 0 && i + 1 < argc)
        {
            gpu.playerSkinFile = argv[++i];
        }
    }
    if (!gpu.Init(window, config, adapter))
    {
        if (shot == nullptr) // a shot run has nobody at the screen to press OK: the log alone says it
        {
            MessageBoxA(window.Handle(), "Initialisation failed. See logs/dual.log", "DualLayer", MB_OK | MB_ICONERROR);
        }
        gpu.Shutdown();
        return 1;
    }
    int code = 0;
    {
        const auto session = std::make_unique<dl::TownSession>(window, gpu, config, camera, adapter, town);
        if (shot != nullptr)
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
        code = session->Run();
    }
    gpu.Shutdown(); // models, overlay, then the device (which reports whatever is still alive as a leak)
    return code;
}

int RunApp(HINSTANCE instance, int argc, char** argv)
{
    CreateDirectoryA("logs", nullptr);
    dl::log::OpenFile("logs/dual.log");
    DL_LOG_INFO("Main", "start");

    dl::Config config;
    dl::Camera camera;
    dl::LoadConfig(config, camera);
    const std::vector<Shot> shots = ParseShotArgs(argc, argv);

    dl::Window window;
    if (!window.Create(instance, L"DualLayer", config.GetInt("window", "width", 1600),
                       config.GetInt("window", "height", 900), shots.empty()))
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
        if (shots.empty())
        {
            MessageBoxA(window.Handle(), "The town could not be loaded. See logs/dual.log", "DualLayer",
                        MB_OK | MB_ICONERROR);
        }
        return 1;
    }
    DL_LOG_INFO("Main", "town: %zu polygons, %zu materials, %zu places, %zu things", town.polygons.size(),
                town.materials.size(), town.places.size(), town.things.size());
    const float defaultPitch = config.GetFloat("camera", "pitch", -0.15f);
    ApplyStartArgs(argc, argv, town, defaultPitch);

    int code = 0;
    if (shots.empty())
    {
        code = RunTown(window, config, camera, adapter, town, argc, argv, nullptr);
    }
    // every shot from the same start as a run of its own: the town's start (after --start and --layer), the config
    // and the camera as read, the shot's own start over them
    const dl::Vec3 spawn = town.spawn;
    const float spawnYaw = town.spawnYaw;
    const float spawnPitch = town.spawnPitch;
    const int startLayer = town.startLayer;
    for (std::size_t k = 0; k < shots.size() && code == 0; ++k)
    {
        town.spawn = spawn;
        town.spawnYaw = spawnYaw;
        town.spawnPitch = spawnPitch;
        town.startLayer = startLayer;
        ApplyShotStart(shots[k], town, defaultPitch);
        dl::Config shotConfig = config;
        dl::Camera shotCamera = camera;
        DL_LOG_INFO("Main", "shot %zu of %zu: %s", k + 1, shots.size(), shots[k].path.c_str());
        code = RunTown(window, shotConfig, shotCamera, adapter, town, argc, argv, &shots[k]);
    }
    DL_LOG_INFO("Main", "shutdown");
    dl::log::Close();
    return code;
}

} // namespace

int WINAPI WinMain(HINSTANCE instance, HINSTANCE, LPSTR, int)
{
    return RunApp(instance, __argc, __argv);
}
