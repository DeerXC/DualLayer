// CommandLine.cpp - the options and the lists read (app/CommandLine.h).
#include "app/CommandLine.h"

#include "core/Log.h"
#include "scene/Day.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>
#include <sstream>

namespace dl
{

namespace
{

/// Reads shot.moment into the shot's sceneries (the MOMENT of --perf above); false for anything else.
bool ReadMoment(Shot& shot)
{
    std::string text = shot.moment;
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
    return scene::SceneryByName(first, shot.scenery) && scene::SceneryByName(second, shot.target);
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
            DL_LOG_ERROR("Main", "%s: not NAME noon|evening|night|clear|calm[>TO][=OUT[+SAIL]] N [X Y Z YAW [PITCH]]: %s",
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

/// Every option that ParseOptions knows.
constexpr const char* kOptions[] = {
    "--adapter", "--crash-test", "--done", "--from-eye", "--light", "--lights-out", "--log", "--moment",
    "--material-test", "--no-outline", "--overlay-test", "--perf", "--photo-test", "--play", "--player-skin", "--reset-key",
    "--save", "--shot", "--shots", "--size", "--skin-face", "--skin-file", "--skin-prop", "--skin-test",
    "--sound-test", "--start", "--story", "--title"
};

} // namespace

// WHY the loop does not skip the words of a value: no value has the name of an option, so it needs no count
// of the words that each option takes.
Options ParseOptions(int argc, const char* const* argv, const Config& config)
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
            DL_LOG_WARN("Main", "%s: no such option (src/app/CommandLine.h lists them); it does nothing", word.c_str());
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
            char* end = nullptr; // strtol and not sscanf_s, which only MSVC has: the tests are built with g++ too
            const long w = std::strtol(argv[i + 1], &end, 10);
            const long h = *end == 'x' ? std::strtol(end + 1, nullptr, 10) : 0;
            if (w > 0 && h > 0)
            {
                o.width = static_cast<int>(w);
                o.height = static_cast<int>(h);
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
        o.view = o.view || word == "--start" || word == "--moment" || word == "--material-test" || word == "--skin-test" ||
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
        if (word == "--moment" && values >= 1)
        {
            day::Moment moment = day::Moment::Evening;
            if (!day::MomentOf(argv[i + 1], moment))
            {
                DL_LOG_ERROR("Main", "--moment %s: not evening, noon or night; the evening is shown", argv[i + 1]);
            }
            o.startState = scene::SceneryOf(moment).state;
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

bool ReadPlay(const Options& options, std::vector<script::Step>& steps)
{
    if (!options.played)
    {
        return true;
    }
    std::string error;
    if (!script::Load(options.playScript, steps, error))
    {
        DL_LOG_ERROR("Main", "--play %s: %s", options.playScript.c_str(), error.c_str());
        return false;
    }
    DL_LOG_INFO("Main", "--play %s: %zu steps, the reports go to %s", options.playScript.c_str(), steps.size(),
                options.playOut.c_str());
    return true;
}

const char* LogPath(int argc, const char* const* argv)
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

} // namespace dl
