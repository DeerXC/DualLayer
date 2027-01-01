# perf.ps1 - the cost of the town on this machine: GPU time per pass, triangles, draw calls and memory at fixed views,
#   in each state of the game, at the size of the budget, each GPU time said within the budget or over it.
#   .\tools\perf.ps1                      every view in each state, with the Release exe as it is
#   .\tools\perf.ps1 -Build               build Release first
#   .\tools\perf.ps1 -Only first,church   some views
#   .\tools\perf.ps1 -Pairs -Only first   the ripple from each state to each other one, held part open, in place of the states
#   .\tools\perf.ps1 -Label "cells"       a name for the run, written with the table to build\perf.log
# WHY fixed views: a change of the renderer is judged by numbers before and after, so the views must not move. They are the
#   first frame, two views over the whole town (the far views are where culling and LOD would show), one of walls that fill the picture, one of the rock close by, one into the grass and one over the market with its people.
# WHY the GPU time and not the FPS: in a window the swap chain (flip model, no tearing) waits for the panel, so the frame
#   rate is the refresh rate (180 on the tested laptop) whatever the GPU spends. The times are read from timestamp
#   queries (render/GpuTimer.h), each the median of the last 240 frames.
# The states: the four lightings (render/LightingSet.h kLightingNames), each with its prop state (src/scene/Scenery.h
#   SceneryByName),
#   and the step into a photo (the switch from the evening to the storm night held part open, both drawn).
# WHY a verdict and no failure: a laptop's GPU times move with its heat and power plan, so a line over the budget is
#   said (and summed up at the end) for the author to judge; the run itself succeeds. A view that is not measured at all
#   (the game crashed, a line is missing) fails the run (exit 1): the verdict counts every view asked for.
# Other programs: a time also holds what another program did on the GPU in between, and beside a second game a pass can show ten times its own cost in
#   every frame (src/app/PerfLine.h GpuOthers). So the game says how busy the others kept the GPU, and a view over the budget beside more than
#   $Alone per cent is said to be disturbed, neither within the budget nor over it: measure it again when the GPU is free.
# Old lines of build/perf.log: the layers A, B and S before 2026-12-17 are the evening, the storm night and the photo
#   step at 1600x900 (the window's size then); before 2026-12-13 a column counted the ink lines.
# How: one run of the game with --perf LIST OUT --size WxH (src/app/CommandLine.h): every view in its state on GPU objects of its
#   own, $Settle seconds each, then the game writes a line per view: the GPU memory ("GPU Process Memory" counter of
#   Windows), the private memory and the title bar. About 9 s a view. The hidden window has the budget's client size;
#   the size the game made is read back from logs/dual.log and written with the table.
# WHY one hidden run: a game started per view showed its window and took the screen and the focus (and the author's keys
#   moved the view) for the whole measure. With --perf the window is never shown. A hidden window's Present does not wait
#   for the panel, so --perf waits for it itself (TownSession::SetMeasure): the GPU is loaded as in a shown window, and
#   its times compare with the lines of build/perf.log written before --perf (the same views; the GPU memory is the same
#   counter, read by the game instead of by this script).
param(
    [switch]$Build,
    [string[]]$Only = @(),
    [switch]$Pairs,
    [string]$Label = "",
    [int]$Settle = 8,
    [int]$Alone = 5
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
. (Join-Path $PSScriptRoot "quiet.ps1")

# The budget, docs/DESIGN.md 11 "Limits": a steady 60 frames a second on the author's laptop while the game is being
#   made; the closing phase sets 6 ms in play and 9 ms in the step into a photo. No other line of this script holds
#   these numbers.
$budget = @{ Width = 1920; Height = 1080; PlayMs = 16.7; PhotoMs = 16.7 }

# state, the MOMENT of its --perf line (src/app/CommandLine.cpp ReadRunList), its budget
$states = @(
    @{ Name = "noon";    Moment = "noon";    Ms = $budget.PlayMs },
    @{ Name = "evening"; Moment = "evening"; Ms = $budget.PlayMs },
    @{ Name = "night";   Moment = "night";   Ms = $budget.PlayMs },  # the storm night
    @{ Name = "clear";   Moment = "clear";   Ms = $budget.PlayMs },  # the clear night
    @{ Name = "photo";   Moment = "evening>night"; Ms = $budget.PhotoMs }  # the step into a photo, held part open
)
if ($Pairs)
{
    $names = "noon", "evening", "night", "clear"
    $states = foreach ($from in $names) { foreach ($to in $names) { if ($from -ne $to) { @{ Name = "$from>$to"; Moment = "$from>$to"; Ms = $budget.PhotoMs } } } }
}

# name, start (feet x y z, yaw, pitch: the game's axes, y up, radians); every view is run in every state
$views = @(
    @{ Name = "first";      Start = "" },                              # the town's own start on the pier
    @{ Name = "lighthouse"; Start = "5 39.3 14 3.18 -0.35" },           # the lighthouse door, down over the whole town
    @{ Name = "church";     Start = "-33 24.8 4 1.79 -0.15" },         # the church square, east across the town
    @{ Name = "house";      Start = "-14.5 1.5 -25 -0.6 0.12" },       # the photo shop on the quay: walls fill the picture, each pixel painted
    @{ Name = "cliff";      Start = "-22 10 -12 -0.2 0.2" },          # the road under the lighthouse: the layered rock close by
    @{ Name = "olive";      Start = "39 12.4 5.6 0.95 0" },            # the top of the olive path: the most grass near the eye, and trees
    @{ Name = "market";     Start = "23.7 8.3 -7.2 -0.2 0" }           # the market square: the stalls with their goods and the people at work at noon
)
$Only = @($Only | ForEach-Object { $_ -split "," } | Where-Object { $_ })
# WHY an unknown name stops here: a run with no view left starts the game as for play, and it waits at its window until killed
$unknown = @($Only | Where-Object { $views.Name -notcontains $_ })
if ($unknown) { Write-Host ("no view {0}: the views are {1}" -f ($unknown -join ", "), ($views.Name -join ", ")) -ForegroundColor Red; exit 1 }
if ($Only.Count -gt 0) { $views = @($views | Where-Object { $Only -contains $_.Name }) }

if ($Build)
{
    if (-not (Get-Command msbuild -ErrorAction SilentlyContinue))
    {
        $vs = "C:\Program Files\Microsoft Visual Studio\18\Community"
        $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
        if (Test-Path $vswhere) { $found = (& $vswhere -latest -prerelease -products * -property installationPath | Select-Object -First 1); if ($found) { $vs = $found } }
        $devShell = Join-Path $vs "Common7\Tools\Launch-VsDevShell.ps1"
        if (Test-Path $devShell) { & $devShell -Arch amd64 -HostArch amd64 -SkipAutomaticLocation *> $null }
        Set-Location $root
    }
    $out = & msbuild DualLayer.vcxproj /m /nologo /v:minimal /t:Build /p:Configuration=Release /p:Platform=x64 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne 0) { $out | Where-Object { $_ -match ": error " } | Select-Object -First 8; exit 1 }
}

$exe = Join-Path $root "build\x64\Release\DualLayer.exe"
if (-not (Test-Path $exe)) { Write-Host "no Release exe: run with -Build" -ForegroundColor Red; exit 1 }

# WHY CreateProcess with STARTF_FORCEOFFFEEDBACK (as tools/shots.py): Windows shows the busy pointer while a started
#   program has not yet shown a window, and this one shows none. Start-Process cannot set the flag.
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class PerfLaunch
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct StartupInfo
    {
        public int cb; public string reserved, desktop, title;
        public int x, y, xSize, ySize, xChars, yChars, fill, flags;
        public short show, reserved2; public IntPtr reserved3, stdIn, stdOut, stdErr;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct ProcessInfo { public IntPtr process, thread; public int processId, threadId; }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateProcessW(string app, string commandLine, IntPtr pa, IntPtr ta, bool inherit, int flags,
        IntPtr env, string dir, ref StartupInfo si, out ProcessInfo pi);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    /// Starts the program without the busy pointer; returns its process id, 0 when it could not start.
    public static int Start(string exe, string commandLine, string dir)
    {
        var si = new StartupInfo(); si.cb = Marshal.SizeOf(si); si.flags = 0x80; // STARTF_FORCEOFFFEEDBACK
        ProcessInfo pi;
        if (!CreateProcessW(exe, commandLine, IntPtr.Zero, IntPtr.Zero, false, 0, IntPtr.Zero, dir, ref si, out pi)) return 0;
        CloseHandle(pi.thread); CloseHandle(pi.process);
        return pi.processId;
    }
}
"@

# WHY FROM>TO for the photo step: a switch draws both moments for about a second (render/ModelsRipple.cpp); such a line holds it part open.
# the list of --perf: NAME MOMENT SECONDS [X Y Z YAW PITCH], one line per view and state
$list = Join-Path $root "build\perf_list.txt"
$outFile = Join-Path $root "build\perf_out.txt"
New-Item -ItemType Directory -Force -Path (Join-Path $root "build") | Out-Null
$lines = foreach ($view in $views) { foreach ($state in $states) { ("{0} {1} {2} {3}" -f $view.Name, $state.Moment, $Settle, $view.Start).TrimEnd() } }
Set-Content -Path $list -Value $lines -Encoding ascii
Remove-Item $outFile -ErrorAction SilentlyContinue
$size = "{0}x{1}" -f $budget.Width, $budget.Height
Write-Host ("  {0} views, {1} s each, at {2}, the window hidden ..." -f $lines.Count, $Settle, $size)
$gameId = [PerfLaunch]::Start($exe, ('"{0}" --perf "{1}" "{2}" --size {3}' -f $exe, $list, $outFile, $size), $root)
$game = if ($gameId) { Get-Process -Id $gameId -ErrorAction SilentlyContinue }
if ($game -and -not $game.WaitForExit(1000 * (60 + 4 * $Settle * $lines.Count))) { $game.Kill(); Write-Host "    the game did not finish: killed" -ForegroundColor Red }

# a line of OUT: NAME MOMENT GPU_MB PRIVATE_MB COSTS | others SHARE [PROGRAM] | TITLE (GPU_MB -1: the counter could not be read; COSTS a word and its
#   milliseconds for each part, src/app/TownSession.h CostText: those of the GPU, then "cpu" and the parts of the CPU's frame)
$inv = [System.Globalization.CultureInfo]::InvariantCulture
$measured = @{}
foreach ($line in @(Get-Content $outFile -ErrorAction SilentlyContinue))
{
    $f = $line -split ' ', 5
    if ($f.Count -eq 5) { $measured["$($f[0]) $($f[1])"] = $f }
}

$gpuRows = @()
$cpuRows = @()
$within = 0
$missing = 0
$worst = $null
$disturbed = @()
foreach ($view in $views)
{
    foreach ($state in $states)
    {
        $f = $measured["$($view.Name) $($state.Moment)"]
        $costs, $others, $title = if ($f) { $f[4] -split ' \| ', 3 }
        if (-not $f -or $costs -notmatch '^gpu ') { Write-Host ("  {0} {1}: not measured (logs\dual.log)" -f $view.Name, $state.Name) -ForegroundColor Red; $missing++; continue }
        $gpuRow = [ordered]@{ View = $view.Name; State = $state.Name }
        $cpuRow = [ordered]@{ View = $view.Name; State = $state.Name }
        $row = $gpuRow
        $words = $costs -split ' '
        for ($k = 0; $k + 1 -lt $words.Count; $k += 2)
        {
            if ($words[$k] -eq "cpu") { $row = $cpuRow }
            $row[$words[$k]] = [math]::Round([double]::Parse($words[$k + 1], $inv), 2)
        }
        $gpu = $gpuRow["gpu"]
        $ok = $gpu -le $state.Ms
        $null, $busy, $program = "$others" -split ' ', 3
        $gpuRow["others %"] = if ([int]$busy -ge 0) { [int]$busy } else { "n/a" }
        $beside = [int]$busy -gt $Alone
        if ($beside) { $disturbed += "{0} {1} beside {2} ({3} %)" -f $view.Name, $state.Name, $program, $busy }
        if ($ok) { $within++ }
        $share = $gpu / $state.Ms
        if (-not $beside -and (-not $worst -or $share -gt $worst.Share)) { $worst = @{ Share = $share; Text = "{0} {1} {2:0.00} ms of {3}" -f $view.Name, $state.Name, $gpu, $state.Ms } }
        $gpuRow["budget"] = "{0} {1}" -f $(if ($ok) { "within" } elseif ($beside) { "disturbed" } else { "OVER" }), $state.Ms
        $cpuRow["draws"] = if ($title -match '(\d+) draws') { [int]$Matches[1] }
        $cpuRow["triangles"] = if ($title -match '(\d+) triangles') { [int]$Matches[1] }
        $gpuMb = [double]::Parse($f[2], $inv)
        $cpuRow["GPU MB"] = if ($gpuMb -ge 0) { [math]::Round($gpuMb) } else { "n/a" }
        $cpuRow["private MB"] = [math]::Round([double]::Parse($f[3], $inv))
        $gpuRows += [pscustomobject]$gpuRow
        $cpuRows += [pscustomobject]$cpuRow
    }
}

# from the log of the last run: the client size the game made (src/core/Window.cpp Create) and the size of the static
#   batch (src/render/ModelsTown.cpp SetStaticTown)
$gameLog = Join-Path $root "logs\dual.log"
$made = Select-String -Path $gameLog -Pattern "created: client (\d+) x (\d+)" -ErrorAction SilentlyContinue | Select-Object -Last 1
$madeSize = if ($made) { "{0}x{1}" -f $made.Matches[0].Groups[1].Value, $made.Matches[0].Groups[2].Value } else { "an unknown size" }
if ($madeSize -ne $size) { Write-Host ("  the window was {0}; the budget's size is {1}" -f $madeSize, $size) -ForegroundColor Red }
$batch = @(Select-String -Path $gameLog -Pattern "static batch" -ErrorAction SilentlyContinue |
    Select-Object -Last 1 | ForEach-Object { ($_.Line -split '\[Models\] ')[-1] })

# the verdict: within the budget or over it, said and summed up; the run does not fail on it (the header says why)
$summary = "budget: {0} of {1} within ({2} ms in play, {3} ms in the photo step, at {4})" -f $within, $lines.Count, $budget.PlayMs, $budget.PhotoMs, $madeSize
if ($missing) { $summary += "; {0} not measured" -f $missing }
if ($worst) { $summary += "; nearest the limit: {0}" -f $worst.Text }
if ($disturbed) { $summary += "`nNOT ALONE on the GPU, the times hold the other program's work too: {0}" -f ($disturbed -join "; ") }

# -Property *: Format-Table shows only the first 10 properties without it; the width: no column cut in a narrow console
$table = ($gpuRows | Format-Table -Property * -AutoSize | Out-String -Width 240).TrimEnd()
$table += "`n" + ($cpuRows | Format-Table -Property * -AutoSize | Out-String -Width 240).TrimEnd()
$commit = (& git rev-parse --short HEAD 2>$null)
$head = "== perf {0} {1} at {2}, {3}{4}" -f (Get-Date -Format "yyyy-MM-dd HH:mm"), $env:COMPUTERNAME, $commit, $madeSize, $(if ($Label) { " ($Label)" } else { "" })
$report = @($head, $table) + $batch + $summary
$report | ForEach-Object { Write-Host $_ }
Add-Content -Path (Join-Path $root "build\perf.log") -Value ($report + "")
if ($missing) { exit 1 } # a view not measured: the game crashed or wrote no line for it (the header says why it fails)
