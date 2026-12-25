<#
blender.ps1 - runs Blender in the background for the art: the export of an area's pieces (tools/art/export.py) or any script, after clearing the
background Blenders that an earlier run of this copy of the repository left hanging (one of them made every later start hang), and with a time limit, so a hang is an error, not a wait.

    .\tools\blender.ps1 -Only office            # bake the office: art/harbour_baked/office.glb and office_ao.png
    .\tools\blender.ps1 -Only office -Preview   # its meshes without occlusion, in seconds, into build/art/preview (for looking, never committed)
    .\tools\blender.ps1                         # bake every piece of the area
    .\tools\blender.ps1 -Script path\to\script.py -ScriptArgs a,b   # any script, as blender -b --python script -- a b

Blender is $env:BLENDER or D:\tools\blender-5.3.0-windows-x64\blender.exe. A Blender with a window (one the author has open) is never stopped, nor one
of another copy of the repository (a worktree): only those started with -b whose command line names this folder, as every start below does. The export needs the area's blockout (python tools/dlmap.py export-area, docs/BUILD.md step 4) unless -Preview; a new area's first bake goes without it, since the blockout is made from a town that has the area's pieces.
#>
param(
    [string]$Area = "harbour",
    [string[]]$Only = @(),
    [switch]$Preview,
    [string]$Out = "",
    [string]$Script = "",
    [string[]]$ScriptArgs = @(),
    [int]$Minutes = 20
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot "quiet.ps1")
$blender = if ($env:BLENDER) { $env:BLENDER } else { "D:\tools\blender-5.3.0-windows-x64\blender.exe" }
if (-not (Test-Path $blender)) { throw "blender.ps1: no Blender at $blender (set BLENDER)" }

# the background Blenders left by an earlier run of this copy: -b, and a path under its root. A worktree can lie inside the root of the
# main copy: git names them, and a Blender of one of them is not of this copy
$here = ($root -replace '\\', '/').ToLowerInvariant() + '/'
$inside = @(git -C $root worktree list --porcelain | Where-Object { $_ -like 'worktree *' } |
    ForEach-Object { $_.Substring('worktree '.Length).ToLowerInvariant() + '/' } | Where-Object { $_ -ne $here -and $_.StartsWith($here) })
function Test-OwnCopy([string]$commandLine) {
    $line = ($commandLine -replace '\\', '/').ToLowerInvariant()
    return $line.Contains($here) -and @($inside | Where-Object { $line.Contains($_) }).Count -eq 0
}
$stale = Get-CimInstance Win32_Process -Filter "Name = 'blender.exe'" | Where-Object { $_.CommandLine -match '\s-b(\s|$)' -and (Test-OwnCopy $_.CommandLine) }
foreach ($p in $stale) {
    Write-Host ("blender.ps1: stopping a background Blender left running (pid {0})" -f $p.ProcessId)
    Stop-Process -Id $p.ProcessId -Force
}

if ($Script) {
    $file = if ([IO.Path]::IsPathRooted($Script)) { $Script } else { Join-Path $root $Script } # whole, so that a later run knows it as its own
    $argv = @("-b", "--python-exit-code", "1", "--python", "`"$file`"", "--") + $ScriptArgs
} else {
    $dir = if ($Out) { $Out } elseif ($Preview) { "build/art/preview" } else { "art/${Area}_baked" }
    $argv = @("-b", "--python-exit-code", "1", "--python", "`"$(Join-Path $root 'tools/art/export.py')`"", "--", "art/$Area/look.py", $dir)
    if (Test-Path (Join-Path $root "build/art/${Area}_blockout.glb")) { $argv += "build/art/${Area}_blockout.glb" }
    elseif (-not $Preview) { Write-Host "blender.ps1: no blockout of $Area yet: baked without the town (a new area's first bake; the town's blockout needs it)" }
    if ($Only.Count) { $argv += @("--only", (($Only | ForEach-Object { $_ -split ',' }) -join ',')) }
    if ($Preview) { $argv += "--preview" }
}

# Blender's own log (every glTF primitive) goes to a file; only the lines of the scripts (export:, contact:, ...), warnings and errors are shown
$log = Join-Path $root "build/art/blender.log"
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
$watch = [Diagnostics.Stopwatch]::StartNew()
$proc = Start-Process -FilePath $blender -ArgumentList $argv -WorkingDirectory $root -NoNewWindow -PassThru `
    -RedirectStandardOutput $log -RedirectStandardError "$log.err"
$null = $proc.Handle                                   # kept, so that ExitCode is known after the process ends
if (-not $proc.WaitForExit($Minutes * 60 * 1000)) {
    Stop-Process -Id $proc.Id -Force
    throw ("blender.ps1: no end after {0} min; stopped (pid {1}); log in {2}" -f $Minutes, $proc.Id, $log)
}
$lines = @(Get-Content $log) + @(Get-Content "$log.err")
$lines | Where-Object { $_ -match '^\w+: |Error|Traceback|^\s+File "|Warning' -and $_ -notmatch '^\d\d:\d\d:\d\d \| INFO|^Info: |^Warning: No mesh data to join|^Warning: edge \d+ - \d+ appears twice' } | ForEach-Object { Write-Host $_ }
Write-Host ("blender.ps1: exit {0} after {1:N0} s (full log: build/art/blender.log)" -f $proc.ExitCode, $watch.Elapsed.TotalSeconds)
exit $proc.ExitCode
