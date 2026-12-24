<#
harbour.ps1 - one command for a change to a hand-made piece of the harbour (docs/BUILD.md, "Making a piece of the harbour"): the blockout when the
plan is newer than it, the piece in Blender, then the town file and the checks that hold the play of the harbour.

    .\tools\harbour.ps1 -Only office -Preview   # the blockout if stale, the piece without occlusion into build/art/preview (seconds: does the script run)
    .\tools\harbour.ps1 -Only office            # bake: the piece into art/harbour_baked, the town file, dlmap check and the harbour's tests
    .\tools\harbour.ps1 -Only office -Shots     # the bake, then the piece as the game shows it in the evening and in the storm night (tools/shots.py: build/art/office/shots.jpg)
    .\tools\harbour.ps1 -Checks                 # no Blender: the town file, dlmap check and the harbour's tests (after a change of the plan)
    .\tools\harbour.ps1 -Area market -Only stall_w -Shots   # a piece of another area of spec.ART: art/AREA/look.py into art/AREA_baked

Each step prints one line; the first failure stops the rest and sets the exit code. The steps are the same commands a person would type, so a failed
one can be run again on its own. A piece is judged in the game's picture, never in Blender (DESIGN 6.9): the game draws only baked pieces, so -Shots bakes.
#>
param(
    [string]$Area = "harbour",
    [string[]]$Only = @(),
    [switch]$Preview,
    [switch]$Checks,
    [switch]$Shots,
    [string[]]$Tests = @("route", "town", "things", "slice", "firstminute")
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$watch = [Diagnostics.Stopwatch]::StartNew()

function Step([string]$name, [scriptblock]$run)
{
    $t = [Diagnostics.Stopwatch]::StartNew()
    # WHY Continue here: under Stop, Windows PowerShell ends the script at the first line a program writes to a redirected stderr (a
    # warning of Python); a step has failed when its exit code says so
    $ErrorActionPreference = "Continue"
    & $run
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        Write-Host ("harbour: {0} FAILED (exit {1})" -f $name, $code) -ForegroundColor Red
        exit $code
    }
    Write-Host ("harbour: {0} OK ({1:N0} s)" -f $name, $t.Elapsed.TotalSeconds) -ForegroundColor Green
}

if (-not $Checks) {
    if ($Only.Count -eq 0) { throw "harbour.ps1: name the piece (-Only office), or run -Checks" }
    # the blockout is what the piece is modelled over: export it again when any file of the plan is newer than it
    $blockout = Join-Path $root "build/art/${Area}_blockout.glb"
    $newest = Get-ChildItem tools/map -Recurse -Filter *.py | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not (Test-Path $blockout) -or (Get-Item $blockout).LastWriteTime -lt $newest.LastWriteTime) {
        Step "blockout (the plan changed: $($newest.Name))" { python tools/dlmap.py export-area $Area }
    }
    $blenderArgs = @{ Area = $Area; Only = $Only }
    if ($Preview) { $blenderArgs.Preview = $true }
    Step ("Blender " + ($(if ($Preview) { "preview" } else { "bake" })) + " of " + ($Only -join ",")) { & "$PSScriptRoot\blender.ps1" @blenderArgs }
    if ($Preview) {
        Write-Host "harbour: preview in build/art/preview (the game draws only baked pieces: -Shots bakes and shows it)" -ForegroundColor Cyan
        exit 0
    }
}

Step "town file" { python tools/dlmap.py build }
Step "dlmap check" { python tools/dlmap.py check *> build/harbour_check.log; if ($LASTEXITCODE -ne 0) { Get-Content build/harbour_check.log | Select-Object -Last 30 } }
Step ("tests " + ($Tests -join ",")) { & "$root\tests\run_tests.ps1" -Quiet -Only ($Tests -join ",") }
if ($Shots) {
    foreach ($piece in ($Only | ForEach-Object { $_ -split ',' })) {
        Step "game shots of $piece" { python tools/shots.py $piece }
    }
}
Write-Host ("harbour: all OK after {0:N0} s; commit the piece's .glb and map with its source" -f $watch.Elapsed.TotalSeconds) -ForegroundColor Green
