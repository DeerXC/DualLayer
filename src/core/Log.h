// Log.h - leveled, module-tagged logging to a file and to the debugger.
// Owns:      the open log file.
// Threading: main thread only. Revisit when a worker thread logs.
// Format:    "[  12.345] [INFO ] [Device] message"  (seconds since the first log call)
#pragma once

#include <string>

namespace dl::log
{
enum class Level
{
    Info,
    Warn,
    Error
};

void SetMinLevel(Level level);

/// Opens (truncates) the log file. Returns false if it cannot be opened; logging then continues without a file.
bool OpenFile(const char* path);
void Close();

#if defined(__GNUC__)
void Write(Level level, const char* module, const char* fmt, ...) __attribute__((format(printf, 3, 4)));
#else
void Write(Level level, const char* module, const char* fmt, ...);
#endif

/// Pure function, exposed for tests.
std::string FormatLine(double seconds, Level level, const char* module, const char* message);
} // namespace dl::log

#define DL_LOG_INFO(module, ...) ::dl::log::Write(::dl::log::Level::Info, module, __VA_ARGS__)
#define DL_LOG_WARN(module, ...) ::dl::log::Write(::dl::log::Level::Warn, module, __VA_ARGS__)
#define DL_LOG_ERROR(module, ...) ::dl::log::Write(::dl::log::Level::Error, module, __VA_ARGS__)
