# perf.ps1 - the cost of the town on this machine: GPU time per pass, triangles, draw calls and memory at fixed views.
#   .\tools\perf.ps1                      every view in both moments, with the Release exe as it is
#   .\tools\perf.ps1 -Build               build Release first
#   .\tools\perf.ps1 -Only first,church   some views
#   .\tools\perf.ps1 -Label "cells"       a name for the run, written with the table to build\perf.log
# WHY fixed views: a change of the renderer is judged by numbers before and after, so the views must not move. They are the
#   first frame and two views over the whole town (the far views are where culling and LOD would show).
# WHY the GPU time and not the FPS: in a window the swap chain (flip model, no tearing) waits for the panel, so the frame
#   rate is the refresh rate (180 on the tested laptop) whatever the GPU spends. The title bar's "gpu" is read from
#   timestamp queries (render/GpuTimer.h).
# How: each view starts the game with --start and --layer (src/main.cpp), waits for the timer to settle, reads the title
#   bar three times and keeps the last, reads the GPU memory of the process (the "GPU Process Memory" counter of Windows),
#   then closes the game. Do not touch the keyboard or the mouse while it runs (about 15 s a view).
param(
    [switch]$Build,
    [string[]]$Only = @(),
    [string]$Label = "",
    [int]$Settle = 8
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

# name, start (feet x y z, yaw, pitch: the game's axes, y up, radians); every view is run in A and in B
$views = @(
    @{ Name = "first";      Start = "" },                              # the town's own start on the pier
    @{ Name = "lighthouse"; Start = "1.4 37.3 14 3.18 -0.35" },        # the lighthouse door, down over the whole town
    @{ Name = "church";     Start = "-33 24.8 4 1.79 -0.15" }          # the church square, east across the town
)
$Only = @($Only | ForEach-Object { $_ -split "," } | Where-Object { $_ })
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

function Measure-View([string]$start, [string]$layer)
{
    $gameArgs = @("--layer", $layer)
    if ($start) { $gameArgs += "--start"; $gameArgs += ($start -split ' ') }
    $before = @(Get-Process DualLayer -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
    Start-Process -FilePath $exe -ArgumentList $gameArgs -WorkingDirectory $root | Out-Null
    Start-Sleep -Seconds $Settle
    $proc = Get-Process DualLayer -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id } | Select-Object -First 1
    if (-not $proc) { return $null }
    $title = ""
    for ($i = 0; $i -lt 3; $i++) { $proc.Refresh(); $title = $proc.MainWindowTitle; Start-Sleep -Milliseconds 600 }
    $gpuMb = $null
    try
    {
        $c = Get-Counter "\GPU Process Memory(pid_$($proc.Id)*)\Dedicated Usage" -ErrorAction Stop
        $gpuMb = (($c.CounterSamples | Measure-Object CookedValue -Sum).Sum) / 1MB
    }
    catch {}
    $proc.Refresh()
    $privateMb = $proc.PrivateMemorySize64 / 1MB
    $proc.CloseMainWindow() | Out-Null
    if (-not $proc.WaitForExit(5000)) { $proc.Kill() }
    $inv = [System.Globalization.CultureInfo]::InvariantCulture
    $num = { param($pattern) $m = [regex]::Match($title, $pattern); if ($m.Success) { [double]::Parse($m.Groups[1].Value, $inv) } else { $null } }
    return [pscustomobject]@{
        Gpu = & $num 'gpu (\d+\.\d+) ms'
        Shadow = & $num 'shadow (\d+\.\d+)'
        Scene = & $num 'scene (\d+\.\d+)'
        Lines = & $num 'lines (\d+\.\d+)'
        Water = & $num 'water (\d+\.\d+)'
        Post = & $num 'post (\d+\.\d+)'
        Draws = & $num '(\d+) draws'
        Triangles = & $num '(\d+) triangles'
        GpuMB = $gpuMb
        PrivateMB = $privateMb
    }
}

$rows = @()
foreach ($view in $views)
{
    foreach ($layer in "A", "B")
    {
        Write-Host ("  {0} {1} ..." -f $view.Name, $layer)
        $r = Measure-View $view.Start $layer
        if (-not $r) { Write-Host "    the game did not start (logs\dual.log)" -ForegroundColor Red; continue }
        $rows += [pscustomobject]@{
            View = $view.Name; Layer = $layer
            "GPU ms" = $r.Gpu; Shadow = $r.Shadow; Lines = $r.Lines; Water = $r.Water; Post = $r.Post
            Draws = $r.Draws; Triangles = $r.Triangles
            "GPU MB" = if ($null -ne $r.GpuMB) { [math]::Round($r.GpuMB) } else { "n/a" }
            "Private MB" = [math]::Round($r.PrivateMB)
        }
    }
}

# the batch sizes from the log of the last run (src/render/ModelsMeshes.cpp UploadBatch)
$batch = @(Select-String -Path (Join-Path $root "logs\dual.log") -Pattern "static batch" -ErrorAction SilentlyContinue |
    Select-Object -Last 2 | ForEach-Object { ($_.Line -split '\[Models\] ')[-1] })

$table = ($rows | Format-Table -AutoSize | Out-String).TrimEnd()
$commit = (& git rev-parse --short HEAD 2>$null)
$head = "== perf {0} {1} at {2}{3}" -f (Get-Date -Format "yyyy-MM-dd HH:mm"), $env:COMPUTERNAME, $commit, $(if ($Label) { " ($Label)" } else { "" })
$report = @($head, $table) + $batch
$report | ForEach-Object { Write-Host $_ }
New-Item -ItemType Directory -Force -Path (Join-Path $root "build") | Out-Null
Add-Content -Path (Join-Path $root "build\perf.log") -Value ($report + "")
