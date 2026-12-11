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
#include <memory>
#include <string>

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

/// --shot FILE [N]: the file, empty when not given; `frames` is N.
std::string ParseShotArg(int argc, char** argv, int& frames)
{
    frames = 120;
    for (int i = 1; i + 1 < argc; ++i)
    {
        if (std::strcmp(argv[i], "--shot") == 0)
        {
            if (i + 2 < argc && argv[i + 2][0] != '-')
            {
                frames = std::atoi(argv[i + 2]);
            }
            return argv[i + 1];
        }
    }
    return {};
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

int RunApp(HINSTANCE instance, int argc, char** argv)
{
    CreateDirectoryA("logs", nullptr);
    dl::log::OpenFile("logs/dual.log");
    DL_LOG_INFO("Main", "start");

    dl::Config config;
    dl::Camera camera;
    dl::LoadConfig(config, camera);

    dl::Window window;
    if (!window.Create(instance, L"DualLayer", config.GetInt("window", "width", 1600),
                       config.GetInt("window", "height", 900)))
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
        MessageBoxA(window.Handle(), "The town could not be loaded. See logs/dual.log", "DualLayer",
                    MB_OK | MB_ICONERROR);
        return 1;
    }
    DL_LOG_INFO("Main", "town: %zu polygons, %zu materials, %zu places, %zu things", town.polygons.size(),
                town.materials.size(), town.places.size(), town.things.size());
    ApplyStartArgs(argc, argv, town, config.GetFloat("camera", "pitch", -0.15f));
        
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
        MessageBoxA(window.Handle(), "Initialisation failed. See logs/dual.log", "DualLayer", MB_OK | MB_ICONERROR);
        gpu.Shutdown();
        return 1;
    }
    int code = 0;
    {
        const auto session = std::make_unique<dl::TownSession>(window, gpu, config, camera, adapter, town);
        int shotFrames = 0;
        const std::string shot = ParseShotArg(argc, argv, shotFrames);
        if (!shot.empty())
        {
            session->SetShot(shot, shotFrames);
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
    DL_LOG_INFO("Main", "shutdown");
    gpu.Shutdown(); // models, overlay, then the device (which reports whatever is still alive as a leak)
    dl::log::Close();
    return code;
}

} // namespace

int WINAPI WinMain(HINSTANCE instance, HINSTANCE, LPSTR, int)
{
    return RunApp(instance, __argc, __argv);
}
