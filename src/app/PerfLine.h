// PerfLine.h - the line that --perf writes for a view (app/CommandLine.h): its memory, its costs, what other programs took of the GPU meanwhile, and the
// title bar. tools/perf.ps1 makes the table.
#pragma once

#include <string>

struct ID3D11Device;

namespace dl
{

class Window;
struct Shot;

/// How busy other programs keep the GPU while a view is measured. WHY: a timestamp query tells the time between two places of the frame, and the work of
/// another program that the GPU puts in between counts as well. Two games that both wait for the panel meet at the same place of every frame, so the
/// median does not drop it: the people of one view took 0.24 ms alone and 2.4 ms beside a second game.
class GpuOthers
{
  public:
    /// Watches the 3D engine of the adapter that `device` runs on, by the counter "GPU Engine" of Windows (as Task Manager shows it).
    explicit GpuOthers(ID3D11Device* device);
    ~GpuOthers();
    GpuOthers(const GpuOthers&) = delete;
    GpuOthers& operator=(const GpuOthers&) = delete;

    /// Reads the time since the last call; called about once a second.
    void Sample();
    /// "others 56 NAME.exe": the greatest share of the engine (per cent) that the other programs took between two calls, and the one
    /// that took most of it; "others 0" when none did, "others -1" when the counter cannot be read.
    std::string Text() const;

  private:
    void* m_query = nullptr;   ///< PDH_HQUERY; null when the counter cannot be read
    void* m_counter = nullptr; ///< PDH_HCOUNTER, of m_query
    double m_share = -1.0;     ///< UNITS: per cent; -1 until two readings are there
    std::string m_name;
};

/// Adds one line to the file `outPath` for the view just run: its name and moment, the GPU memory and the private memory of the process (MB), the
/// costs (TownSession::CostText), the other programs (GpuOthers::Text) and the title bar (draws, triangles).
void WritePerfLine(const std::string& outPath, const Shot& view, const std::string& costs, const std::string& others, const Window& window);

} // namespace dl
