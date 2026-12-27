// PerfLine.cpp - the line of a measured view (app/PerfLine.h), from the counters of Windows.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <d3d11_1.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <psapi.h>
#include <wrl/client.h>

#include "app/PerfLine.h"

#include "app/CommandLine.h"
#include "core/Log.h"
#include "core/Window.h"

#include <fstream>
#include <map>
#include <utility>
#include <vector>

namespace dl
{

namespace
{

/// The value of each instance of a counter with a wildcard, by its name; empty when it cannot be read.
std::vector<std::pair<std::wstring, double>> ReadInstances(PDH_HCOUNTER counter)
{
    std::vector<std::pair<std::wstring, double>> values;
    DWORD size = 0;
    DWORD count = 0;
    if (PdhGetFormattedCounterArrayW(counter, PDH_FMT_DOUBLE, &size, &count, nullptr) != PDH_MORE_DATA)
    {
        return values;
    }
    std::vector<unsigned char> buffer(size); // the size is in bytes: the names follow the items
    auto* items = reinterpret_cast<PDH_FMT_COUNTERVALUE_ITEM_W*>(buffer.data());
    if (PdhGetFormattedCounterArrayW(counter, PDH_FMT_DOUBLE, &size, &count, items) == ERROR_SUCCESS)
    {
        for (DWORD k = 0; k < count; ++k)
        {
            if (items[k].FmtValue.CStatus == PDH_CSTATUS_VALID_DATA || items[k].FmtValue.CStatus == PDH_CSTATUS_NEW_DATA)
            {
                values.emplace_back(items[k].szName, items[k].FmtValue.doubleValue);
            }
        }
    }
    return values;
}

/// The file name of a running program ("DualLayer.exe"), or its number when it does not tell.
std::string ProgramName(DWORD id)
{
    std::string name = std::to_string(id);
    if (HANDLE process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, id))
    {
        char path[MAX_PATH] = {};
        DWORD length = MAX_PATH;
        if (QueryFullProcessImageNameA(process, 0, path, &length))
        {
            name = path;
            name.erase(0, name.find_last_of('\\') + 1);
        }
        CloseHandle(process);
    }
    return name;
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
    if (PdhAddEnglishCounterW(query, path, 0, &counter) == ERROR_SUCCESS && PdhCollectQueryData(query) == ERROR_SUCCESS)
    {
        for (const auto& [name, value] : ReadInstances(counter)) // one for each adapter the process has memory on
        {
            bytes = (bytes < 0.0 ? 0.0 : bytes) + value;
        }
    }
    PdhCloseQuery(query);
    return bytes < 0.0 ? -1.0 : bytes / (1024.0 * 1024.0);
}

} // namespace

GpuOthers::GpuOthers(ID3D11Device* device)
{
    Microsoft::WRL::ComPtr<IDXGIDevice> dxgi;
    Microsoft::WRL::ComPtr<IDXGIAdapter> adapter;
    DXGI_ADAPTER_DESC desc{};
    if (device == nullptr || FAILED(device->QueryInterface(IID_PPV_ARGS(&dxgi))) || FAILED(dxgi->GetAdapter(&adapter)) ||
        FAILED(adapter->GetDesc(&desc)) || PdhOpenQueryW(nullptr, 0, &m_query) != ERROR_SUCCESS)
    {
        m_query = nullptr;
        return;
    }
    // an instance for each program and engine: "pid_1234_luid_0x00000000_0x0000F0A1_phys_0_eng_0_engtype_3D". WHY one adapter: a laptop has two, and
    // what the other one draws (the desktop, a browser) takes no time from this one
    wchar_t path[128];
    swprintf_s(path, L"\\GPU Engine(*_luid_0x%08lX_0x%08lX_*_engtype_3D)\\Utilization Percentage",
               static_cast<unsigned long>(desc.AdapterLuid.HighPart), desc.AdapterLuid.LowPart);
    if (PdhAddEnglishCounterW(m_query, path, 0, &m_counter) != ERROR_SUCCESS)
    {
        PdhCloseQuery(m_query);
        m_query = nullptr;
        return;
    }
    PdhCollectQueryData(m_query); // a share is a difference: the first reading gives none
}

GpuOthers::~GpuOthers()
{
    if (m_query != nullptr)
    {
        PdhCloseQuery(m_query);
    }
}

void GpuOthers::Sample()
{
    if (m_query == nullptr || PdhCollectQueryData(m_query) != ERROR_SUCCESS)
    {
        return;
    }
    std::map<DWORD, double> shares;
    bool read = false;
    for (const auto& [name, value] : ReadInstances(m_counter))
    {
        read = true;
        DWORD id = 0;
        if (swscanf_s(name.c_str(), L"pid_%lu_", &id) == 1 && id != GetCurrentProcessId())
        {
            shares[id] += value;
        }
    }
    if (!read)
    {
        return;
    }
    double sum = 0.0;
    DWORD most = 0;
    for (const auto& [id, share] : shares)
    {
        sum += share;
        if (most == 0 || share > shares[most])
        {
            most = id;
        }
    }
    if (sum > m_share)
    {
        m_share = sum;
        m_name = sum > 0.0 ? ProgramName(most) : std::string();
    }
}

std::string GpuOthers::Text() const
{
    const std::string share = "others " + std::to_string(static_cast<int>(m_share + (m_share < 0.0 ? 0.0 : 0.5)));
    return m_name.empty() ? share : share + ' ' + m_name;
}

void WritePerfLine(const std::string& outPath, const Shot& view, const std::string& costs, const std::string& others, const Window& window)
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
    out << view.path << ' ' << view.moment << ' ' << gpuMb << ' ' << privateMb << ' ' << costs << " | " << others << " | " << titleUtf8 << '\n';
    if (!out)
    {
        DL_LOG_ERROR("Main", "--perf: %s cannot be written", outPath.c_str());
    }
}

} // namespace dl
