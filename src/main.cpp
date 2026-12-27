// main.cpp - entry point: the log, the config, the window, the town, the GPU objects, and then the session of the town.
// Town:    data/town.dlt, written by tools/dlmap.py build (scene/Town.h), is loaded once and kept for the whole
//          run; the game cannot start without it.
// Session: app/TownSession.h is the frame loop. Everything else of the game lives in src/scene (no Windows, tested
//          without a window), src/render (Direct3D 11) and src/core (log, config, window).
// Options: app/CommandLine.h, which lists them.

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include "app/AppConfig.h"
#include "app/CommandLine.h"
#include "app/Gpu.h"
#include "app/PerfLine.h"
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

#include <filesystem>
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

/// The start of one shot over the town's (as --start changes it: ApplyStart).
void ApplyShotStart(const dl::Shot& shot, dl::town::TownData& town, float defaultPitch)
{
    if (shot.startCount >= 4)
    {
        town.spawn = {shot.start[0], shot.start[1], shot.start[2]};
        town.spawnYaw = shot.start[3];
        town.spawnPitch = shot.startCount == 5 ? shot.start[4] : defaultPitch;
    }
}

/// --start and --moment: a start of the town's own replaced (to look at a place of the town; the town file is not changed).
/// The pitch is optional: without it the start looks at [camera] pitch, a little down (docs/DESIGN.md 3.7).
void ApplyStart(const dl::Options& options, dl::town::TownData& town, float defaultPitch)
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
dl::GameStart StartOf(const dl::Options& options, bool shots)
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
std::filesystem::path SavePath(const dl::Options& options)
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
void ApplyToGpu(const dl::Options& options, dl::Gpu& gpu)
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
            const dl::Options& options, const dl::Shot* shot, const std::vector<dl::script::Step>* play, bool playAppend)
{
    dl::Gpu gpu(town);
    ApplyToGpu(options, gpu);
    if (shot != nullptr && !shot->moment.empty())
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
    std::unique_ptr<dl::GpuOthers> others; // --perf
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
            gpu.models.ToggleStorm(); // --moment night: the ripple from the evening at the start
        }
        if (shot != nullptr && shot->seconds > 0.0)
        {
            others = std::make_unique<dl::GpuOthers>(gpu.device->GetDevice());
            session->SetMeasure(shot->seconds, others.get());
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
            dl::WritePerfLine(options.perfOut, *shot, session->CostText(), others->Text(), window); // before Shutdown: the view's GPU objects are still alive
        }
        start = session->Next();
    } while (code == 0 && start != dl::GameStart::None); // each choice of the menu is a session of its own (app/GameStart.h)
    gpu.Shutdown(); // models, overlay, then the device (which reports whatever is still alive as a leak)
    return code;
}

int RunApp(HINSTANCE instance, int argc, char** argv)
{
    CreateDirectoryA("logs", nullptr);
    dl::log::OpenFile(dl::LogPath(argc, argv));
    dl::crash::Install();
    DL_LOG_INFO("Main", "start");

    dl::Config config;
    dl::Camera camera;
    dl::LoadConfig(config, camera);
    const dl::Options options = dl::ParseOptions(argc, argv, config);
    if (options.selfTest != dl::SelfTest::None || options.played || options.list)
    {
        // nobody is at the screen: a crash or an assert ends the run with its exit code, and brings up no box that waits for OK
        SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
        _set_error_mode(_OUT_TO_STDERR);
        _CrtSetReportMode(_CRT_ASSERT, _CRTDBG_MODE_FILE); // the checks of the Debug library, as an index past the end of a vector
        _CrtSetReportFile(_CRT_ASSERT, _CRTDBG_FILE_STDERR);
    }
    if (options.selfTest == dl::SelfTest::Crash)
    {
        volatile int* nowhere = nullptr; // volatile: the compiler must keep the write
        *nowhere = 1;
    }
    if (options.selfTest != dl::SelfTest::None)
    {
        const int failed = options.selfTest == dl::SelfTest::Sound   ? dl::sound::RunSoundTest(config)
                           : options.selfTest == dl::SelfTest::Photo ? dl::RunPhotoTest()
                                                                 : dl::RunOverlayTest();
        dl::log::Close();
        return failed;
    }
    const std::vector<dl::Shot> shots = dl::ReadShots(options);
    std::vector<dl::script::Step> steps;
    if (!dl::ReadPlay(options, steps))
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
    // every shot from the same start as a run of its own: the town's start (after --start and --moment), the config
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
