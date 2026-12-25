#include "core/Log.h"

#include <chrono>
#include <cstdarg>
#include <cstdio>
#if defined(_WIN32)
#include <share.h>
#endif

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#endif

namespace dl::log
{
namespace
{
// WHY: one state object behind a function-local static instead of loose file-level globals (project rule: no file-level
// globals).
struct State
{
    Level minLevel = Level::Info;
    std::FILE* file = nullptr;
    std::chrono::steady_clock::time_point start = std::chrono::steady_clock::now();
};

State& S()
{
    static State state;
    return state;
}

const char* LevelName(Level level)
{
    switch (level)
    {
    case Level::Info:
        return "INFO ";
    case Level::Warn:
        return "WARN ";
    case Level::Error:
        return "ERROR";
    }
    return "?????";
}
} // namespace

void SetMinLevel(Level level)
{
    S().minLevel = level;
}

bool OpenFile(const char* path)
{
    Close();
#if defined(_WIN32)
    // WHY _fsopen and not fopen_s: a file of fopen_s is shared with nobody, so a script (tools/running.py) or an editor
    // could not read the log while the game runs. Others may read it; only the game writes.
    S().file = _fsopen(path, "w", _SH_DENYWR);
#else
    S().file = std::fopen(path, "w");
#endif
    return S().file != nullptr;
}

void Close()
{
    if (S().file != nullptr)
    {
        std::fclose(S().file);
        S().file = nullptr;
    }
}

std::string FormatLine(double seconds, Level level, const char* module, const char* message)
{
    char head[64];
    std::snprintf(head, sizeof(head), "[%8.3f] [%s] [%s] ", seconds, LevelName(level),
                  module != nullptr ? module : "-");
    return std::string(head) + (message != nullptr ? message : "");
}

void Write(Level level, const char* module, const char* fmt, ...)
{
    State& s = S();
    if (level < s.minLevel)
    {
        return;
    }
    char message[1024];
    va_list args;
    va_start(args, fmt);
    std::vsnprintf(message, sizeof(message), fmt, args);
    va_end(args);

    const double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - s.start).count();
    const std::string line = FormatLine(seconds, level, module, message);

    if (s.file != nullptr)
    {
        std::fprintf(s.file, "%s\n", line.c_str());
        std::fflush(s.file); // WHY: a crash must not lose the last lines
    }
#if defined(_WIN32)
    OutputDebugStringA((line + "\n").c_str());
#else
    std::fprintf(stderr, "%s\n", line.c_str());
#endif
}
} // namespace dl::log
