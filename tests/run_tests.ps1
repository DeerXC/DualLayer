# run_tests.ps1 - builds and runs the logic tests with MSVC.
# Run it from a "Developer PowerShell for VS" in the repository folder (tools\check.ps1 runs it too):
#   .\tests\run_tests.ps1               every test
#   .\tests\run_tests.ps1 -Only route   one test (the name in the table below); -Only route,town,things for several
#   .\tests\run_tests.ps1 -Quiet        one line for each test that passes (its verdict); the whole output only of one that fails
#   .\tests\run_tests.ps1 -Changed      only the tests that the uncommitted changes can reach (tools/affected_tests.py: what
#                                       git says changed, and what each test includes); if that cannot be told, every test runs
#   .\tests\run_tests.ps1 -BuildOnly    build and do not run: -Only route -BuildOnly makes the program that finds the ways of the played runs
#   .\tests\run_tests.ps1 -Built        run what -BuildOnly has built, and build nothing: tools\check.py builds first, while the town is still made
# The tests are header-only except where Sources lists a .cpp of the game. /WX (warnings are errors) is on for the tests that
# have compiled clean on both machines; for the others a warning is printed and tools\check.ps1 reports it as WARN.
# A plain PowerShell works too: when cl is not on the path, the Visual Studio developer environment is entered here.
# A build or a test that stands still is ended, and one that takes too long is TOO SLOW: two answers, as nothing is known of the second.
# Every selected test runs, also after one fails. Exit code: 0 when every test built and passed, 75 when those that did not were all too slow
# (TOO_SLOW in tools\running.py), otherwise the exit code of the first failure.
param([string[]]$Only = @(), [switch]$Changed, [switch]$Quiet, [switch]$BuildOnly, [switch]$Built)
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "..\tools\quiet.ps1")
New-Item -ItemType Directory -Force -Path build\tests | Out-Null
$Only = @($Only | ForEach-Object { $_ -split "," } | Where-Object { $_ })

if (-not (Get-Command cl -ErrorAction SilentlyContinue))
{
    $here = Get-Location
    $vs = $null
    $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
    if (Test-Path $vswhere) { $vs = (& $vswhere -latest -prerelease -products * -property installationPath | Select-Object -First 1) }
    if (-not $vs -and (Test-Path "C:\Program Files\Microsoft Visual Studio\18\Community")) { $vs = "C:\Program Files\Microsoft Visual Studio\18\Community" }
    $devShell = if ($vs) { Join-Path $vs "Common7\Tools\Launch-VsDevShell.ps1" } else { "" }
    if ($devShell -and (Test-Path $devShell)) { & $devShell -Arch amd64 -HostArch amd64 -SkipAutomaticLocation *> $null }
    Set-Location $here
    if (-not (Get-Command cl -ErrorAction SilentlyContinue)) { Write-Host "cl not found: run this from a Developer PowerShell for VS" -ForegroundColor Red; exit 2 }
}
# the line of a test's output that says how it went (tools/run_tests.py VERDICT)
$verdict = "checks? passed|\d+ passed, \d+ failed"

# -Changed: ask tools/affected_tests.py which tests the changes can reach. A doubt never skips a test: when Python or git or the
# table cannot answer, every test runs. $selected stays $null for "every test"; an empty array means "none is affected".
$selected = $null
if ($Changed -and $Only.Count -eq 0)
{
    $helperOk = $false
    $answer = @()
    try
    {
        $answer = @(& python (Join-Path $PSScriptRoot "..\tools\affected_tests.py"))
        $helperOk = ($LASTEXITCODE -eq 0)
    }
    catch
    {
        $helperOk = $false
    }
    if ($helperOk)
    {
        foreach ($line in $answer)
        {
            if ($line -like "# *") { Write-Host ("   -Changed: " + $line.Substring(2)) }
        }
        $selected = @($answer | Where-Object { $_ -and ($_ -notlike "# *") })
    }
    else
    {
        Write-Host "   -Changed: the helper could not tell (Python, git or the table): every test runs" -ForegroundColor Yellow
    }
}

# Name, sources, extra flags. /O2 for the tests that search or simulate a lot (they take seconds without it).
$tests = @(
    @{ Name = "core";      Sources = @("tests\test_core.cpp", "src\core\Config.cpp", "src\core\Log.cpp", "src\core\Assert.cpp"); Flags = @("/WX") },
    @{ Name = "camera";    Sources = @("tests\test_camera.cpp", "src\scene\Camera.cpp");                                      Flags = @("/WX") },
    @{ Name = "gamepad";   Sources = @("tests\test_gamepad.cpp");                                                    Flags = @("/WX") },
    @{ Name = "mesh";      Sources = @("tests\test_mesh.cpp", "src\render\MeshData.cpp");                                     Flags = @() },
    @{ Name = "blocks";    Sources = @("tests\test_blocks.cpp", "src\render\BlockColour.cpp");    Flags = @("/WX") },
    @{ Name = "material";  Sources = @("tests\test_material.cpp", "src\render\Material.cpp", "src\core\Config.cpp");    Flags = @("/WX") },
    @{ Name = "skin";      Sources = @("tests\test_skin.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "clip";      Sources = @("tests\test_clip.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "clipstates"; Sources = @("tests\test_clipstates.cpp", "src\render\ClipStates.cpp", "src\render\MotionGraph.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "mtoon";     Sources = @("tests\test_mtoon.cpp", "src\core\Config.cpp");                                    Flags = @("/WX") },
    @{ Name = "face";      Sources = @("tests\test_face.cpp");                                                       Flags = @("/WX") },
    @{ Name = "spring";    Sources = @("tests\test_spring.cpp", "src\render\SpringBones.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "skirt";     Sources = @("tests\test_skirt.cpp", "src\render\Skirt.cpp", "src\render\HandRoom.cpp", "src\render\LimbSolve.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "sleeve";    Sources = @("tests\test_sleeve.cpp", "src\render\Sleeve.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "gaze";      Sources = @("tests\test_gaze.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "prop";      Sources = @("tests\test_prop.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "motiongraph"; Sources = @("tests\test_motiongraph.cpp", "src\render\MotionGraph.cpp"); Flags = @("/WX") },
    @{ Name = "footik";    Sources = @("tests\test_footik.cpp", "src\render\FootIk.cpp", "src\render\LimbSolve.cpp", "src\render\StepPlan.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "lean";      Sources = @("tests\test_lean.cpp", "src\render\Lean.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "armfollow"; Sources = @("tests\test_armfollow.cpp", "src\render\ArmFollow.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "holdpose";  Sources = @("tests\test_holdpose.cpp", "src\render\HoldPose.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "stepplan";  Sources = @("tests\test_stepplan.cpp", "src\render\StepPlan.cpp"); Flags = @("/WX") },
    @{ Name = "footfalls"; Sources = @("tests\test_footfalls.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "armsway";   Sources = @("tests\test_armsway.cpp", "src\render\ArmSway.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "reach";     Sources = @("tests\test_reach.cpp", "src\render\CameraReach.cpp", "src\render\LimbSolve.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "attention"; Sources = @("tests\test_attention.cpp", "src\render\Attention.cpp", "src\render\Lean.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "trimesh";   Sources = @("tests\test_trimesh.cpp");                                                           Flags = @("/O2") },
    @{ Name = "ledger";    Sources = @("tests\test_ledger.cpp", "src\core\Config.cpp");                                       Flags = @("/O2") },
    @{ Name = "batch";     Sources = @("tests\test_batch.cpp");                                                              Flags = @("/O2") },
    @{ Name = "plants";    Sources = @("tests\test_plants.cpp");                                                             Flags = @("/O2") },
    @{ Name = "hanging";   Sources = @("tests\test_hanging.cpp");                                                            Flags = @("/O2") },
    @{ Name = "grass";     Sources = @("tests\test_grass.cpp");                                                              Flags = @("/O2") },
    @{ Name = "trimath";   Sources = @("tests\test_trimath.cpp");                                                            Flags = @("/O2") },
    @{ Name = "ripple";    Sources = @("tests\test_ripple.cpp");                                                              Flags = @() },
    @{ Name = "player";    Sources = @("tests\test_player.cpp");                                                              Flags = @("/O2") },
    @{ Name = "effects";   Sources = @("tests\test_effects.cpp");                                                            Flags = @() },
    @{ Name = "firstminute"; Sources = @("tests\test_firstminute.cpp");                                                      Flags = @("/O2") },
    @{ Name = "map";       Sources = @("tests\test_map.cpp", "src\core\Config.cpp");                                                         Flags = @("/O2") },
    @{ Name = "lighting"; Sources = @("tests\test_lighting.cpp", "src\core\Config.cpp");                                    Flags = @("/O2") },
    @{ Name = "style";    Sources = @("tests\test_style.cpp", "src\core\Config.cpp");                                       Flags = @("/O2") },
    @{ Name = "look";     Sources = @("tests\test_look.cpp", "src\core\Config.cpp");                                        Flags = @("/O2") },
    @{ Name = "rain";     Sources = @("tests\test_rain.cpp", "src\core\Config.cpp");                                        Flags = @("/O2") },
    @{ Name = "sky";      Sources = @("tests\test_sky.cpp", "src\core\Config.cpp");                                         Flags = @("/O2") },
    @{ Name = "sea";      Sources = @("tests\test_sea.cpp", "src\core\Config.cpp");                                         Flags = @("/O2") },
    @{ Name = "town_player"; Sources = @("tests\test_town_player.cpp");                                                        Flags = @("/O2") },
    @{ Name = "overlay";   Sources = @("tests\test_overlay.cpp");                                                             Flags = @() },
    @{ Name = "town";      Sources = @("tests\test_town.cpp");                                                               Flags = @("/O2") },
    @{ Name = "things";    Sources = @("tests\test_things.cpp");                                                             Flags = @("/O2") },
    @{ Name = "slice";     Sources = @("tests\test_slice.cpp");                                                              Flags = @("/O2") },
    @{ Name = "walk";      Sources = @("tests\test_walk.cpp", "src\core\Config.cpp"); Flags = @("/O2") },
    @{ Name = "rooms";     Sources = @("tests\test_rooms.cpp");                                                              Flags = @("/O2") },
    @{ Name = "route";     Sources = @("tests\test_route.cpp");                                                              Flags = @("/O2"); Slow = $true },
    @{ Name = "book";      Sources = @("tests\test_book.cpp", "src\core\Config.cpp");                                        Flags = @("/WX", "/O2") },
    @{ Name = "words";     Sources = @("tests\test_words.cpp");                                                              Flags = @("/O2") },
    @{ Name = "text";      Sources = @("tests\test_text.cpp", "src\core\Config.cpp");                                                               Flags = @("/WX") },
    @{ Name = "day";       Sources = @("tests\test_day.cpp", "src\core\Config.cpp");                                         Flags = @("/WX") },
    @{ Name = "talk";      Sources = @("tests\test_talk.cpp", "src\core\Config.cpp");                                        Flags = @("/WX") },
    @{ Name = "talkplay";  Sources = @("tests\test_talkplay.cpp", "src\core\Config.cpp");                                    Flags = @("/WX") },
    @{ Name = "clues";     Sources = @("tests\test_clues.cpp");                                                                 Flags = @("/WX") },
    @{ Name = "sources";   Sources = @("tests\test_sources.cpp", "src\core\Config.cpp");                                                                Flags = @("/WX") },
    @{ Name = "beats";     Sources = @("tests\test_beats.cpp", "src\core\Config.cpp");                                       Flags = @("/WX") },
    @{ Name = "beatplaces";  Sources = @("tests\test_beatplaces.cpp", "src\core\Config.cpp");                                     Flags = @("/WX") },
    @{ Name = "beatplay";    Sources = @("tests\test_beatplay.cpp", "src\core\Config.cpp");                                       Flags = @("/WX") },
    @{ Name = "seen";        Sources = @("tests\test_seen.cpp", "src\scene\Camera.cpp");                                       Flags = @("/WX", "/O2") },
    @{ Name = "sound";     Sources = @("tests\test_sound.cpp", "src\core\Config.cpp");                                       Flags = @("/WX") },
    @{ Name = "photo";     Sources = @("tests\test_photo.cpp", "src\core\Config.cpp");                                       Flags = @("/WX") },
    @{ Name = "viewfinder"; Sources = @("tests\test_viewfinder.cpp", "src\core\Config.cpp");                              Flags = @("/WX") },
    @{ Name = "ties";      Sources = @("tests\test_ties.cpp", "src\core\Config.cpp");                                        Flags = @("/WX") },
    @{ Name = "lastphoto"; Sources = @("tests\test_lastphoto.cpp");                                                         Flags = @("/WX") },
    @{ Name = "quality"; Sources = @("tests\test_quality.cpp", "src\core\Config.cpp");                                        Flags = @("/WX") },
    @{ Name = "cast";      Sources = @("tests\test_cast.cpp");                                                              Flags = @("/WX") },
    @{ Name = "animals";   Sources = @("tests\test_animals.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX", "/O2") },
    @{ Name = "left";      Sources = @("tests\test_left.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX", "/O2") },
    @{ Name = "smoke";     Sources = @("tests\test_smoke.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX", "/O2") },
    @{ Name = "washing";   Sources = @("tests\test_washing.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX", "/O2") },
    @{ Name = "rounds";    Sources = @("tests\test_rounds.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX", "/O2") },
    @{ Name = "castplay";  Sources = @("tests\test_castplay.cpp", "src\app\CastPlay.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "subtitle";  Sources = @("tests\test_subtitle.cpp", "src\core\Config.cpp");                                    Flags = @("/WX") },
    @{ Name = "photofan";  Sources = @("tests\test_photofan.cpp", "src\core\Config.cpp");                                    Flags = @("/WX") },
    @{ Name = "pages";     Sources = @("tests\test_pages.cpp", "src\core\Config.cpp");                                       Flags = @("/WX") },
    @{ Name = "help";      Sources = @("tests\test_help.cpp", "src\core\Config.cpp");                                        Flags = @("/WX") },
    @{ Name = "menu";      Sources = @("tests\test_menu.cpp", "src\core\Config.cpp");                                        Flags = @("/WX") },
    @{ Name = "shadercache"; Sources = @("tests\test_shadercache.cpp", "src\render\ShaderCache.cpp");                     Flags = @("/WX") },
    @{ Name = "sight";     Sources = @("tests\test_sight.cpp", "src\core\Config.cpp");                                        Flags = @("/WX") },
    @{ Name = "boom";      Sources = @("tests\test_boom.cpp");                                                               Flags = @("/WX") },
    @{ Name = "viewturn";  Sources = @("tests\test_viewturn.cpp");                                                           Flags = @("/WX") }
    @{ Name = "talkview";  Sources = @("tests\test_talkview.cpp");                                                           Flags = @("/WX") }
    @{ Name = "clockwork"; Sources = @("tests\test_clockwork.cpp");                                                          Flags = @("/WX") }
    @{ Name = "homes";     Sources = @("tests\test_homes.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") }
    @{ Name = "aims";      Sources = @("tests\test_aims.cpp");                                                               Flags = @("/WX") }
    @{ Name = "passing";   Sources = @("tests\test_passing.cpp");                                                            Flags = @("/WX") }
    @{ Name = "crowd";     Sources = @("tests\test_crowd.cpp");                                                              Flags = @("/WX") }
    @{ Name = "stairahead"; Sources = @("tests\test_stairahead.cpp");                                                        Flags = @("/WX") }
    @{ Name = "wayback";   Sources = @("tests\test_wayback.cpp");                                                            Flags = @("/WX") }
    @{ Name = "clockworkparts"; Sources = @("tests\test_clockworkparts.cpp");                                                    Flags = @("/WX") }
    @{ Name = "links";     Sources = @("tests\test_links.cpp");                                                              Flags = @("/WX") }
    @{ Name = "playedrun"; Sources = @("tests\test_playedrun.cpp");                                                          Flags = @("/WX") }
    @{ Name = "artmap";    Sources = @("tests\test_artmap.cpp");                                                             Flags = @("/WX") }
    @{ Name = "script";    Sources = @("tests\test_script.cpp");                                                             Flags = @("/WX") }
    @{ Name = "commandline"; Sources = @("tests\test_commandline.cpp", "src\app\CommandLine.cpp", "src\core\Config.cpp", "src\core\Log.cpp"); Flags = @("/WX") }
)

# WHY: a test file without a row was never built here, and the run said that all had passed (tools/run_tests.py finds the files itself)
$listed = @($tests | ForEach-Object { $_.Sources } | ForEach-Object { Split-Path $_ -Leaf })
$missing = @(Get-ChildItem tests\test_*.cpp | Where-Object { $listed -notcontains $_.Name } | ForEach-Object { $_.Name })
if ($missing.Count -gt 0)
{
    Write-Host ("no row in the table of tests for: {0}" -f ($missing -join ", ")) -ForegroundColor Red
    exit 2
}

# WHY every name: `-Only route,typo` ran route alone and said that all had passed
$unknown = @($Only | Where-Object { $tests.Name -notcontains $_ })
if ($unknown.Count -gt 0)
{
    Write-Host ("no test is called '{0}' (known: {1})" -f ($unknown -join ","), ($tests.Name -join ", ")) -ForegroundColor Red
    exit 2
}

# ---- the tests, built and run side by side
# WHY in parallel: one after the other the tests (33 of them then) took about 290 s, nearly all of it the compiler on one core. Each test is
# its own program that reads files (data/town.dlt, the shaders) and writes at most into a folder of its own, so they cannot disturb each other; each is
# compiled into its own folder of objects (build\tests\NAME\), because two tests compile the same .cpp (Config.cpp) and one
# folder would let them overwrite each other's object. A test is two steps, build then run; at most one step a logical core
# runs at a time. The output of each step goes to a file of the test's folder and is printed in the order of the table
# once all are done, so the report reads the same as before.
$picked = @($tests | Where-Object {
        ($Only.Count -eq 0 -or $Only -contains $_.Name) -and ($null -eq $selected -or $selected -contains $_.Name) })
# a test marked Slow (route: about 150 s, half of all the others together) is started first, or the rest would wait for it
$order = @($picked | Where-Object { $_.Slow }) + @($picked | Where-Object { -not $_.Slow })
$cl = (Get-Command cl).Source
$slots = [Math]::Max(1, [Environment]::ProcessorCount)
# WHY a limit on the memory of one build: up to $slots compilers run side by side, and the page file has room for only
# a few that take gigabytes. Six builds of about 4.5 GB (a 240000-vertex array initialised with {} in
# render/OverlayBatch.h) once filled it, and a test that ran beside them could not allocate and ended in abort() (exit
# code -1073740791, 0xC0000409). The largest build takes about 0.3 GB; one above the limit fails its test.
$buildMemoryLimit = 1GB
# WHY the processor time: a test prints only at its end, so a hang (a lock, a box that waits) shows in nothing else. UNITS: seconds
$stillLimit = 60
$stepLimit = 900 # route, the slowest, takes about 150 s, more beside a build
$here_ = (Get-Location).Path
$state = @{}       # name -> @{ Step = "wait" | "build" | "run" | "done"; Proc; BuildCode; RunCode; Stopped: why it was ended }
foreach ($t in $picked)
{
    foreach ($s in $t.Sources)
    {
        if (-not (Test-Path $s)) { Write-Host "missing source: $s" -ForegroundColor Red; exit 2 }
    }
    $dir = "build\tests\" + $t.Name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $state[$t.Name] = @{ Step = "wait"; Proc = $null; BuildCode = $null; RunCode = $null; Dir = $dir; BuildPeak = 0; Began = $null; Moved = $null; Seen = $null; Cpu = 0.0; Stopped = ""; Slow = $false }
}
if ($Built)
{
    foreach ($t in $picked)
    {
        if (-not (Test-Path ("build\tests\test_" + $t.Name + ".exe"))) { Write-Host ("test " + $t.Name + ": not built") -ForegroundColor Red; exit 2 }
        $state[$t.Name].Step = "built"
        $state[$t.Name].BuildCode = 0
    }
}
function Start-Step($t, [string]$step)
{
    $st = $state[$t.Name]
    $exe = "build\tests\test_" + $t.Name + ".exe"
    if ($step -eq "build")
    {
        $args_ = @("/nologo", "/std:c++20", "/EHsc", "/W4") + @($t.Flags) + @("/I", "src", ("/Fo:" + $st.Dir + "\"), ("/Fe:" + $exe)) + @($t.Sources)
        $st.Proc = Start-Process -FilePath $cl -ArgumentList $args_ -NoNewWindow -PassThru -WorkingDirectory $here_ `
            -RedirectStandardOutput ($st.Dir + "\build.txt") -RedirectStandardError ($st.Dir + "\build_err.txt")
    }
    else
    {
        $st.Proc = Start-Process -FilePath (Resolve-Path $exe).Path -NoNewWindow -PassThru -WorkingDirectory $here_ `
            -RedirectStandardOutput ($st.Dir + "\run.txt") -RedirectStandardError ($st.Dir + "\run_err.txt")
    }
    $null = $st.Proc.Handle   # WHY: a Process from Start-Process forgets its exit code unless its handle was taken while it ran
    $st.Step = $step
    $st.Began = $st.Moved = $st.Seen = Get-Date
    $st.Cpu = 0.0
}
# Ends a step that has stood still or has no end. A program that has ended meanwhile is left to the loop below.
function Stop-Hung($st)
{
    $now = Get-Date
    $gap = $now - $st.Seen
    $st.Seen = $now
    if ($gap.TotalSeconds -gt 10) { $st.Began += $gap; $st.Moved += $gap }   # UNITS: s; the computer was asleep, and that counts for no limit
    try { $cpu = $st.Proc.TotalProcessorTime.TotalSeconds } catch { return }
    if ($cpu -gt $st.Cpu) { $st.Cpu = $cpu; $st.Moved = $now }
    $still = ($now - $st.Moved).TotalSeconds -gt $stillLimit
    if (-not $still -and ($now - $st.Began).TotalSeconds -le $stepLimit) { return }
    try { $st.Proc.Kill() } catch { return }
    $st.Slow = -not $still
    $st.Stopped = if ($still) { "FAILED: its $($st.Step) stood still for $stillLimit s and was stopped" } else { "TOO SLOW: its $($st.Step) was still at work after $stepLimit s and was stopped" }
}
while (@($state.Values | Where-Object { $_.Step -ne "done" }).Count -gt 0)
{
    foreach ($t in $picked)                                         # a step that ended: record it, and run the test that built
    {
        $st = $state[$t.Name]
        if (($st.Step -eq "build" -or $st.Step -eq "run") -and -not $st.Proc.HasExited)
        {
            $st.Proc.Refresh() # WHY: the numbers below are kept from the first look otherwise
            Stop-Hung $st
        }
        if ($st.Step -eq "build" -and -not $st.Proc.HasExited)    # the most memory the compiler has held so far
        {
            try
            {
                $st.BuildPeak = [Math]::Max($st.BuildPeak, $st.Proc.PrivateMemorySize64)
            }
            catch
            {
                # it ended between the two calls: its last sample stands
            }
        }
        if (($st.Step -eq "build" -or $st.Step -eq "run") -and $st.Proc.HasExited)
        {
            $st.Proc.WaitForExit()
            $code = [int]$st.Proc.ExitCode
            if ($st.Step -eq "build")
            {
                $st.BuildCode = $code
                $st.Step = if ($code -ne 0 -or $BuildOnly) { "done" } else { "built" }
                if ($BuildOnly) { $st.RunCode = 0 }
            }
            else
            {
                $st.RunCode = $code
                $st.Step = "done"
            }
        }
    }
    $busy = @($state.Values | Where-Object { $_.Step -eq "build" -or $_.Step -eq "run" }).Count
    foreach ($t in $order)                                          # free slots: a built test runs before a new one is built
    {
        if ($busy -ge $slots) { break }
        if ($state[$t.Name].Step -eq "built") { Start-Step $t "run"; $busy++ }
    }
    foreach ($t in $order)
    {
        if ($busy -ge $slots) { break }
        if ($state[$t.Name].Step -eq "wait") { Start-Step $t "build"; $busy++ }
    }
    Start-Sleep -Milliseconds 100
}

$ran = 0
$failed = @()
$firstCode = 0
foreach ($t in $picked)
{
    $st = $state[$t.Name]
    $ran++
    if (-not $Quiet) { Write-Host ("== test " + $t.Name) -ForegroundColor Cyan }
    $said = @(if (-not $Built) { Get-Content ($st.Dir + "\build.txt"), ($st.Dir + "\build_err.txt") -Encoding UTF8 -ErrorAction SilentlyContinue })   # cl writes UTF-8 into a file
    # quiet: a clean build says nothing (cl prints the names of its sources); a warning or an error is shown
    $shown = if ($Quiet -and $st.BuildCode -eq 0) { @($said | Where-Object { "$_" -match "warning|error" }) } else { $said }
    $shown | ForEach-Object { Write-Host "$_" }
    if ($st.Stopped)
    {
        Write-Host ("test " + $t.Name + ": " + $st.Stopped) -ForegroundColor Red
        $failed += $t.Name
        if ($firstCode -eq 0 -and -not $st.Slow) { $firstCode = 1 }
        continue
    }
    if ($st.BuildCode -ne 0)
    {
        Write-Host ("test " + $t.Name + ": the build failed") -ForegroundColor Red
        $failed += $t.Name
        if ($firstCode -eq 0) { $firstCode = $st.BuildCode }
        continue
    }
    if ($st.BuildPeak -gt $buildMemoryLimit)
    {
        Write-Host ("test {0}: its build took {1:N1} GB of memory, above the limit of {2:N1} GB" -f `
                $t.Name, ($st.BuildPeak / 1GB), ($buildMemoryLimit / 1GB)) -ForegroundColor Red
        $failed += $t.Name
        if ($firstCode -eq 0) { $firstCode = 1 }
    }
    if ($BuildOnly) { continue }
    $out = @(Get-Content ($st.Dir + "\run.txt"), ($st.Dir + "\run_err.txt") -Encoding UTF8 -ErrorAction SilentlyContinue)   # cl writes UTF-8 into a file
    $code = $st.RunCode
    if ($Quiet -and $code -eq 0 -and $failed -notcontains $t.Name)
    {
        $line = @($out | Where-Object { "$_" -match $verdict } | Select-Object -Last 1)
        Write-Host ("ok   {0,-12} {1}" -f $t.Name, $(if ($line.Count) { "$($line[0])".Trim() } else { "" }))
        continue
    }
    if ($Quiet) { Write-Host ("== test " + $t.Name) -ForegroundColor Cyan }
    $out | ForEach-Object { Write-Host "$_" }
    if ($code -ne 0)
    {
        Write-Host ("test " + $t.Name + ": FAILED") -ForegroundColor Red
        if ($failed -notcontains $t.Name) { $failed += $t.Name }
        if ($firstCode -eq 0) { $firstCode = $code }
    }
}
if ($ran -eq 0) # only with -Changed: a name of -Only that is no test ended the script above
{
    Write-Host "all 0 test(s) passed (the changes reach none of them)" -ForegroundColor Green
    exit 0
}
if ($failed.Count -gt 0)
{
    Write-Host ("{0} of {1} test(s) failed: {2}" -f $failed.Count, $ran, ($failed -join ", ")) -ForegroundColor Red
    exit $(if ($firstCode -eq 0) { 75 } else { $firstCode })
}
Write-Host ("all {0} test(s) {1}" -f $ran, $(if ($BuildOnly) { "built" } else { "passed" })) -ForegroundColor Green
exit 0
