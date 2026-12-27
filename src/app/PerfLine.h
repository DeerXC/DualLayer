// PerfLine.h - the line that --perf writes for a view (app/CommandLine.h): its memory, its costs and the title bar. tools/perf.ps1 makes the table.
#pragma once

#include <string>

namespace dl
{

class Window;
struct Shot;

/// Adds one line to the file `outPath` for the view just run: its name and moment, the GPU memory and the private memory of the process (MB), the
/// costs (TownSession::CostText) and the title bar (draws, triangles).
void WritePerfLine(const std::string& outPath, const Shot& view, const std::string& costs, const Window& window);

} // namespace dl
