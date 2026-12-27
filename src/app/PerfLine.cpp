// PerfLine.cpp - the line of a measured view (app/PerfLine.h), from the counters of Windows.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <psapi.h>

#include "app/PerfLine.h"

#include "app/CommandLine.h"
#include "core/Log.h"
#include "core/Window.h"

#include <fstream>
#include <vector>

namespace dl
{

namespace
{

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

} // namespace

void WritePerfLine(const std::string& outPath, const Shot& view, const std::string& costs, const Window& window)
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
    out << view.path << ' ' << view.moment << ' ' << gpuMb << ' ' << privateMb << ' ' << costs << " | " << titleUtf8 << '\n';
    if (!out)
    {
        DL_LOG_ERROR("Main", "--perf: %s cannot be written", outPath.c_str());
    }
}

} // namespace dl
