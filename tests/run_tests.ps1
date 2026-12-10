# run_tests.ps1 - builds and runs the logic tests with MSVC (and builds the tools that are not part of the game, if any).
# Run it from a "Developer PowerShell for VS" in the repository folder (tools\check.ps1 runs it too, and finds that environment
# by itself):
#   .\tests\run_tests.ps1               every test
#   .\tests\run_tests.ps1 -Only stage   one test (the name in the table below); -Only route,town,things for several
#   .\tests\run_tests.ps1 -Quiet        one line for each test that passes (its verdict); the whole output only of one that fails
#   .\tests\run_tests.ps1 -Changed      only the tests that the uncommitted changes can reach (tools/affected_tests.py: what
#                                       git says changed, and what each test includes); if that cannot be told, every test runs
# The tests are header-only except where Sources lists a .cpp of the game. /WX (warnings are errors) is on for the tests that
# have compiled clean on both machines; for the others a warning is printed and tools\check.ps1 reports it as WARN.
# A plain PowerShell works too: when cl is not on the path, the Visual Studio developer environment is entered here (as check.ps1 does).
# Every selected test runs, also after one fails. Exit code: 0 when every test built and passed, otherwise the exit code of the first failure.
param([string[]]$Only = @(), [switch]$Changed, [switch]$Quiet)
$ErrorActionPreference = "Stop"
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
    @{ Name = "mesh";      Sources = @("tests\test_mesh.cpp", "src\render\MeshData.cpp");                                     Flags = @() },
    @{ Name = "material";  Sources = @("tests\test_material.cpp", "src\render\Material.cpp", "src\core\Config.cpp");    Flags = @("/WX") },
    @{ Name = "skin";      Sources = @("tests\test_skin.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "clip";      Sources = @("tests\test_clip.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "clipstates"; Sources = @("tests\test_clipstates.cpp", "src\render\ClipStates.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "footik";    Sources = @("tests\test_footik.cpp", "src\render\FootIk.cpp", "src\render\SkinClip.cpp", "src\render\SkinModel.cpp", "src\render\Material.cpp", "src\core\Config.cpp"); Flags = @("/WX") },
    @{ Name = "trimesh";   Sources = @("tests\test_trimesh.cpp");                                                           Flags = @("/O2") },
    @{ Name = "ledger";    Sources = @("tests\test_ledger.cpp");                                                            Flags = @("/O2") },
    @{ Name = "batch";     Sources = @("tests\test_batch.cpp");                                                              Flags = @("/O2") },
    @{ Name = "trimath";   Sources = @("tests\test_trimath.cpp");                                                            Flags = @("/O2") },
    @{ Name = "ripple";    Sources = @("tests\test_ripple.cpp");                                                              Flags = @() },
    @{ Name = "player";    Sources = @("tests\test_player.cpp");                                                              Flags = @("/O2") },
    @{ Name = "layer_guard"; Sources = @("tests\test_layer_guard.cpp");                                                      Flags = @() },
    @{ Name = "effects";   Sources = @("tests\test_effects.cpp");                                                            Flags = @() },
    @{ Name = "guidance";  Sources = @("tests\test_guidance.cpp");                                                           Flags = @("/O2") },
    @{ Name = "firstminute"; Sources = @("tests\test_firstminute.cpp");                                                      Flags = @("/O2") },
    @{ Name = "map";       Sources = @("tests\test_map.cpp");                                                                Flags = @("/O2") },
    @{ Name = "lighting"; Sources = @("tests\test_lighting.cpp", "src\core\Config.cpp");                                    Flags = @("/O2") },
    @{ Name = "style";    Sources = @("tests\test_style.cpp", "src\core\Config.cpp");                                       Flags = @("/O2") },
    @{ Name = "town_player"; Sources = @("tests\test_town_player.cpp");                                                        Flags = @("/O2") },
    @{ Name = "figure";     Sources = @("tests\test_figure.cpp");                                                            Flags = @("/WX") },
    @{ Name = "overlay";   Sources = @("tests\test_overlay.cpp");                                                             Flags = @() },
    @{ Name = "town";      Sources = @("tests\test_town.cpp");                                                               Flags = @("/O2") },
    @{ Name = "lantern";   Sources = @("tests\test_lantern.cpp");                                                            Flags = @("/O2") },
    @{ Name = "carry";     Sources = @("tests\test_carry.cpp");                                                              Flags = @("/O2") },
    @{ Name = "things";    Sources = @("tests\test_things.cpp");                                                             Flags = @("/O2") },
    @{ Name = "slice";     Sources = @("tests\test_slice.cpp");                                                              Flags = @("/O2") },
    @{ Name = "walk";      Sources = @("tests\test_walk.cpp");                                                               Flags = @("/O2") },
    @{ Name = "route";     Sources = @("tests\test_route.cpp");                                                              Flags = @("/O2") },
    @{ Name = "clamber";   Sources = @("tests\test_clamber.cpp");                                                            Flags = @("/O2") },
    @{ Name = "notebook";  Sources = @("tests\test_notebook.cpp");                                                           Flags = @("/O2") },
    @{ Name = "text";      Sources = @("tests\test_text.cpp");                                                               Flags = @("/WX") }
)

# Tools that are kept in the repository but are not part of the game: they are only BUILT, so that they cannot rot unseen.
# None at the moment.
$tools = @()

function Build-One($entry, [string]$exe)
{
    foreach ($s in $entry.Sources)
    {
        if (-not (Test-Path $s)) { Write-Host "missing source: $s" -ForegroundColor Red; exit 2 }
    }
    $flags = @($entry.Flags)
    # WHY captured and written with Write-Host: whatever a PowerShell function lets through becomes part of its return value
    # (the compiler output and the exit code came back as one array, which never equals 0). Write-Host goes to the
    # information stream, which tools\check.ps1 collects with *>&1, so it can still read every line.
    $out = & cl /nologo /std:c++20 /EHsc /W4 @flags /I src /Fo:build\tests\ "/Fe:$exe" @($entry.Sources) 2>&1
    $code = [int]$LASTEXITCODE
    # quiet: a clean build says nothing (cl prints the names of its sources); a warning or an error is shown
    $shown = if ($Quiet -and $code -eq 0) { @($out | Where-Object { "$_" -match "warning|error" }) } else { $out }
    $shown | ForEach-Object { Write-Host "$_" }
    return $code
}

$ran = 0
$failed = @()
$firstCode = 0
foreach ($t in $tests)
{
    if ($Only.Count -gt 0 -and $Only -notcontains $t.Name) { continue }
    if ($null -ne $selected -and $selected -notcontains $t.Name) { continue }
    $exe = "build\tests\test_" + $t.Name + ".exe"
    if (-not $Quiet) { Write-Host ("== test " + $t.Name) -ForegroundColor Cyan }
    $ran++
    $code = Build-One $t $exe
    if ($code -ne 0)
    {
        Write-Host ("test " + $t.Name + ": the build failed") -ForegroundColor Red
        $failed += $t.Name
        if ($firstCode -eq 0) { $firstCode = $code }
        continue
    }
    $out = & ".\$exe" 2>&1
    $code = [int]$LASTEXITCODE
    if ($Quiet -and $code -eq 0)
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
        $failed += $t.Name
        if ($firstCode -eq 0) { $firstCode = $code }
    }
}
if ($Only.Count -eq 0 -and $null -eq $selected)
{
    foreach ($t in $tools)
    {
        Write-Host ("== build-only " + $t.Name) -ForegroundColor Cyan
        $code = Build-One $t ("build\tests\" + $t.Name + ".exe")
        if ($code -ne 0) { Write-Host ("tool " + $t.Name + ": the build failed") -ForegroundColor Red; exit $code }
    }
}
if ($ran -eq 0)
{
    if ($null -ne $selected)
    {
        Write-Host "all 0 test(s) passed (the changes reach none of them)" -ForegroundColor Green
        exit 0
    }
    Write-Host ("no test is called '{0}'" -f ($Only -join ",")) -ForegroundColor Red
    exit 2
}
if ($failed.Count -gt 0)
{
    Write-Host ("{0} of {1} test(s) failed: {2}" -f $failed.Count, $ran, ($failed -join ", ")) -ForegroundColor Red
    exit $firstCode
}
Write-Host ("all {0} test(s) passed" -f $ran) -ForegroundColor Green
exit 0
