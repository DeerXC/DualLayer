# check.ps1 - one command for everything that a machine can check, so that only the look and the feel are left for the eye.
#   .\tools\check.ps1                                   run it all, change nothing
#   .\tools\check.ps1 -Quick                            the daily check: only the tests that the changes can reach, incremental builds,
#                                                       no game run when nothing in src, shaders, config, data, the map or its art changed
#   .\tools\check.ps1 -Since origin/main               the full check of a branch that left origin/main: the story is not walked when no file that
#                                                       changed since then can reach it (documents, tests, tools, the shown words)
#   .\tools\check.ps1 -Only aerial                     one part of the story alone, with the exe that is there (tools/playthrough.py names them)
#   .\tools\check.ps1 -Fast                             build incrementally instead of a full rebuild (quicker, see below)
#   .\tools\check.ps1 -Commit "feat(stage): ..."        ... and, only if everything passed: git add, git audit, git commit
#   .\tools\check.ps1 -Commit "feat(stage): ..." -Push  ... and git push
#   -Quick and -Commit go together. Use the full check (no -Quick) before a milestone tag and after a change of src/scene; the hosted
#   runner runs every logic test at each push. data/town.dlt is built again (step 1b) whenever the map changed since it was built.
# Run it from any PowerShell in any folder: it finds the project and the Visual Studio build tools by itself.
# Steps:  1 build tools   1b the town file (tools/dlmap.py build, only when the map changed)   1c the sounds
#         1d the checks of the map begin beside the rest (tools/map_checks.py: dlmap check, and the Python tests of tools/map/tests, which find a bake of the art that
#         is older than the plan)   2 logic tests (tests\run_tests.ps1)   3 full rebuild of Debug and Release, and a check that the exes are the ones just built
#         4 the game, played hidden: the Debug build starts on the pier of the harbour in the evening (layer A), walks, switches walking / flying, opens the map, is
#         resized, turns collision off and on, makes every GPU object again (F9), closes, and goes into a photo and back; its reports of the state and a fresh log are
#         read. The Release build walks the whole story once (tools/playthrough.py). Then short runs of one thing each: the ripple, the mouse, two shots,
#         --photo-test, --overlay-test, --sound-test, and --crash-test, which leaves a stack and a minidump
#         4b the result of 1d, the glyphs of the text (tools/font/bake.py --check) and the tests of the tools (tools/tests)
#         5 repository safety   6 commit / push (only on request; every git command has a time limit)
# Step 4 plays the game hidden (--play, src/app/Script.h): no window comes up and no key is pressed, so the computer can be used meanwhile.
# WHY a full rebuild by default: an unzipped file can carry an old time stamp; msbuild then keeps the old exe, and the game
#         run tests the previous version (it happened on 2026-11-21). -Fast skips the rebuild; the exe must still be newer than src.
# Output:  a table at the end and the seconds of each step; the exit code is 0 only when nothing failed.
param(
    [switch]$Quick,
    [switch]$Fast,
    [switch]$SkipBuild,
    [switch]$SkipSmoke,
    [string[]]$Only = @(),        # WHY a list: PowerShell makes one of -Only a,b
    [string]$Since = "",
    [string]$Commit = "",
    [switch]$Push
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$results = New-Object System.Collections.ArrayList
$exe = Join-Path $root "build\x64\Debug\DualLayer.exe"
$releaseExe = Join-Path $root "build\x64\Release\DualLayer.exe"
if ($Only) { & python tools/playthrough.py --only ($Only -join ","); exit $LASTEXITCODE } # one part of the story with the exe that is there
# -Quick: the files that differ from the last commit (staged, unstaged, new and not ignored). When git cannot say, everything counts as
# changed: a doubt never skips a step.
$changedKnown = $false
$changedFiles = @()
if (($Quick -or $Since) -and (Get-Command git -ErrorAction SilentlyContinue) -and (Test-Path (Join-Path $root ".git")))
{
    # -Since: from where this branch left it. An unknown name gives no base, and with it no answer
    $base = if ($Since) { "$(& git merge-base $Since HEAD 2>$null)" } else { "HEAD" }
    $diffNames = @(& git diff --name-only $(if ($base) { $base } else { "no-base" }) -- 2>$null)
    if ($LASTEXITCODE -eq 0)
    {
        $newNames = @(& git ls-files --others --exclude-standard 2>$null)
        $changedFiles = @($diffNames + $newNames | Where-Object { $_ })
        $changedKnown = $true
    }
}
$runtimeFiles = @($changedFiles | Where-Object { $_ -match '^(src|shaders|config|data)/' -or $_ -eq 'DualLayer.vcxproj' })
# the files the town is built from (tools/dlmap.py source_hash): data/town.dlt is not in git, so a change of it shows here only
$mapChanged = (-not $changedKnown) -or (@($changedFiles | Where-Object { $_ -match '^tools/(dlmap\.py|map/)' -or $_ -match '^art/.*\.(glb|png)$' }).Count -gt 0)
$runtimeChanged = (-not $changedKnown) -or ($runtimeFiles.Count -gt 0) -or $mapChanged

# Whether the story must be walked: not when every changed file is one of these. Named are the paths that cannot reach a walk, so a new kind of file
# walks. WHY not all of tools: tools/map and the art make the town. The words of text_ja.tsv are shown and decide nothing.
$noWalk = '^docs/|\.md$|^\.git|^data/text_ja\.tsv$|^src/render/Glyphs12\.h$|^tests/test_(?!route)[^/]*$|^tools/(art|font|film|tests|skin)/|^tools/(blender|perf|harbour|package)\.ps1$|^tools/film\.py$'
$walksNeeded = (-not $changedKnown) -or (@($changedFiles | Where-Object { $_ -notmatch $noWalk }).Count -gt 0)

function Add-Result([string]$name, [string]$status, [string]$detail)
{
    [void]$results.Add([pscustomobject]@{ Step = $name; Status = $status; Detail = $detail })
    $color = "Green"
    if ($status -eq "FAIL") { $color = "Red" }
    if ($status -eq "SKIP" -or $status -eq "WARN") { $color = "Yellow" }
    Write-Host ("[{0}] {1}  {2}" -f $status, $name, $detail) -ForegroundColor $color
}

# The steps and their seconds, for the list at the end: the next slow part is seen there.
$watch = [Diagnostics.Stopwatch]::StartNew()
$steps = New-Object System.Collections.ArrayList
function Begin-Step([string]$name)
{
    if ($steps.Count -gt 0) { $steps[$steps.Count - 1].Seconds = $watch.Elapsed.TotalSeconds - $steps[$steps.Count - 1].From }
    [void]$steps.Add([pscustomobject]@{ Step = $name; From = $watch.Elapsed.TotalSeconds; Seconds = 0.0 })
    Write-Host "== $name" -ForegroundColor Cyan
}

function Verdict([bool]$ok)
{
    if ($ok) { return "OK" }
    return "FAIL"
}

function Failed()
{
    return @($results | Where-Object { $_.Status -eq "FAIL" }).Count -gt 0
}

# Runs git with a time limit; returns its exit code, or -999 when it had to be stopped. WHY: a hook or an alias that waits for
# input would otherwise leave the script silent for ever (it happened at the commit step).
function Invoke-GitLimited([string]$arguments, [int]$seconds)
{
    Write-Host ("   git {0}   (at most {1} s)" -f $arguments, $seconds)
    $p = Start-Process -FilePath "git" -ArgumentList $arguments -NoNewWindow -PassThru
    $null = $p.Handle # WHY: without touching the handle, PowerShell 5.1 can lose the exit code of a process started like this
    if (-not $p.WaitForExit($seconds * 1000))
    {
        try { $p.Kill() } catch { }
        return -999
    }
    return $p.ExitCode
}

# ---- 1. the Visual Studio build tools (cl, msbuild)
Begin-Step "1. build tools"
if (-not (Get-Command cl -ErrorAction SilentlyContinue))
{
    $vs = $null
    $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
    if (Test-Path $vswhere)
    {
        $vs = (& $vswhere -latest -prerelease -products * -property installationPath | Select-Object -First 1)
    }
    if (-not $vs -and (Test-Path "C:\Program Files\Microsoft Visual Studio\18\Community"))
    {
        $vs = "C:\Program Files\Microsoft Visual Studio\18\Community"
    }
    if ($vs)
    {
        $devShell = Join-Path $vs "Common7\Tools\Launch-VsDevShell.ps1"
        if (Test-Path $devShell)
        {
            & $devShell -Arch amd64 -HostArch amd64 -SkipAutomaticLocation | Out-Null
            Set-Location $root
        }
    }
}
$haveCl = [bool](Get-Command cl -ErrorAction SilentlyContinue)
$haveMsbuild = [bool](Get-Command msbuild -ErrorAction SilentlyContinue)
if ($haveCl -and $haveMsbuild) { Add-Result "build tools" "OK" "cl and msbuild found" }
else { Add-Result "build tools" "FAIL" ("cl: {0}, msbuild: {1}. Open a Developer PowerShell for VS and run this again." -f $haveCl, $haveMsbuild) }

# ---- 1b. the town file: data/town.dlt is made by the map tool; when the map changed since it was built, it is built again here (about 5 s),
#      before the tests and the game read it. WHY here and not by hand: a test of an old town passes for the wrong reason.
Begin-Step "1b. town file"
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "town file" "SKIP" "python not found: data/town.dlt is used as it is" }
else
{
    & python tools/dlmap.py build --if-stale 2>&1 | ForEach-Object { Write-Host "   $_" }
    if ($LASTEXITCODE -eq 0) { Add-Result "town file" "OK" "data/town.dlt is built from the map as it is" }
    else { Add-Result "town file" "FAIL" "python tools/dlmap.py build failed (exit code $LASTEXITCODE)" }
}

# ---- 1c. the sounds: computed by tools/sound/make.py and not in git; those that are not there are made (about a minute for all)
Begin-Step "1c. sounds"
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "sounds" "SKIP" "python not found: data/sounds is used as it is" }
else
{
    & python tools/sound/make.py --if-missing 2>&1 | ForEach-Object { Write-Host "   $_" }
    if ($LASTEXITCODE -eq 0) { Add-Result "sounds" "OK" "every sound of tools/sound/sounds.toml has its file" }
    else { Add-Result "sounds" "FAIL" "python tools/sound/make.py --if-missing failed (exit code $LASTEXITCODE)" }
}

# ---- 1d. the checks of the map (tools/map_checks.py): begun here, read in step 4b. WHY meanwhile: they take minutes of Python and touch nothing that the
#      builds and the game write; one after the other everything behind them waited. Their class is below normal, so the compiler and the game go first
$mapRun = $null
$mapLog = Join-Path $root "build\check\map_checks.txt"
if ((-not $Quick -or $mapChanged) -and (Get-Command python -ErrorAction SilentlyContinue))
{
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $mapLog) | Out-Null
    $mapRun = Start-Process -FilePath "python" -ArgumentList "tools/map_checks.py" -WorkingDirectory $root -NoNewWindow -PassThru -RedirectStandardOutput $mapLog -RedirectStandardError "$mapLog.err"
    $null = $mapRun.Handle # WHY: a Process from Start-Process forgets its exit code unless its handle was taken while it ran
    try { $mapRun.PriorityClass = "BelowNormal" } catch { } # it may have ended already
}

# ---- 2. the logic tests (and the build-only tools)
Begin-Step "2. logic tests"
if ($haveCl)
{
    # WHY *>&1: run_tests.ps1 writes with Write-Host (the information stream); 2>&1 alone would collect none of its lines
    $testArgs = @{ Quiet = $true } # one line for each test that passes; the whole output of one that fails
    if ($Quick) { $testArgs["Changed"] = $true } # WHY a hashtable: an array would pass "-Changed" as text, not as the switch
    $testOut = & .\tests\run_tests.ps1 @testArgs *>&1 | ForEach-Object { "$_" }
    $testExit = $LASTEXITCODE
    $summary = @($testOut | Where-Object { $_ -match "^== |checks passed|FAIL|error C|warning C|test\(s\) passed|-Changed" })
    $summary | ForEach-Object { Write-Host "   $_" }
    $testWarnings = @($testOut | Where-Object { $_ -match "warning C\d+" })
    # WHY both: the exit code of a script can be lost on the way; the last line is the script's own word that all passed
    $allPassed = @($testOut | Where-Object { $_ -match "^all \d+ test\(s\) passed" }).Count -gt 0
    $failLines = @($testOut | Where-Object { $_ -match "the build failed|: FAILED|missing source|FAIL line" })
    if ($testExit -ne 0 -or -not $allPassed -or $failLines.Count -gt 0) { Add-Result "logic tests" "FAIL" ("run_tests.ps1 exit code {0}, {1} failure line(s); read the lines above" -f $testExit, $failLines.Count) }
    elseif ($testWarnings.Count -gt 0) { Add-Result "logic tests" "WARN" ("all passed, but {0} compiler warning(s): fix them, then /WX can be turned on for that test" -f $testWarnings.Count) }
    elseif ($Quick)
    {
        $count = "0"
        $line = @($testOut | Where-Object { $_ -match "^all (\d+) test\(s\) passed" }) | Select-Object -First 1
        if ($line -match "^all (\d+) test") { $count = $Matches[1] }
        Add-Result "logic tests" "OK" ("-Quick: {0} test(s) that the changes can reach passed, 0 compiler warnings; the others cannot see the changes" -f $count)
    }
    else { Add-Result "logic tests" "OK" "every test passed, 0 compiler warnings" }
}
else
{
    Add-Result "logic tests" "SKIP" "no build tools"
}

# ---- 3. the two builds
function Build-Config([string]$config, [string]$target)
{
    $out = & msbuild DualLayer.vcxproj /m /nologo /v:minimal "/t:$target" "/p:Configuration=$config" /p:Platform=x64 2>&1 | ForEach-Object { "$_" }
    $code = $LASTEXITCODE
    $errors = @($out | Where-Object { $_ -match ": error " })
    $warnings = @($out | Where-Object { $_ -match ": warning " })
    if ($code -ne 0)
    {
        $errors | Select-Object -First 8 | ForEach-Object { Write-Host "   $_" }
        Add-Result "build $config" "FAIL" ("msbuild exit code {0}, {1} error(s), {2} warning(s)" -f $code, $errors.Count, $warnings.Count)
    }
    elseif ($warnings.Count -gt 0)
    {
        $warnings | Select-Object -First 8 | ForEach-Object { Write-Host "   $_" }
        Add-Result "build $config" "WARN" ("builds, but {0} warning(s): fix them (Release treats them as errors)" -f $warnings.Count)
    }
    else
    {
        Add-Result "build $config" "OK" ("0 errors, 0 warnings ({0})" -f $target)
    }
}

Begin-Step "3. build"
$buildStart = Get-Date
$built = $false
if ($SkipBuild) { Add-Result "build" "SKIP" "-SkipBuild" }
elseif (-not $haveMsbuild) { Add-Result "build" "SKIP" "no build tools" }
else
{
    $target = "Rebuild"
    if ($Fast -or $Quick) { $target = "Build" }
    if ($Quick -and $changedKnown)
    {
        # WHY touch: an unzipped file can carry an old time stamp, and an incremental build would keep the old object. The files that
        # differ from the last commit get the time of now, so that msbuild sees exactly them as changed (git does not look at times).
        $now = Get-Date
        foreach ($f in $runtimeFiles)
        {
            $p = Join-Path $root $f
            if (Test-Path $p -PathType Leaf) { (Get-Item $p).LastWriteTime = $now }
        }
    }
    Build-Config "Debug" $target
    Build-Config "Release" $target
    $built = $true
}
# the exe that step 4 runs must be newer than every C++ source: otherwise it is an old program. The shaders are not compared: the game
# compiles them when it starts (render/ShaderCompiler.cpp), from the project folder, so a shader newer than the exe is the one that runs
if ($Quick -and $built -and (Test-Path $exe))
{
    # the files that changed were touched and built incrementally above; a time comparison with files that were not built (a shader, a
    # header that no object includes) would only be noise
    Add-Result "exe is current" "OK" "-Quick: the changed files were touched and built incrementally"
}
elseif ((Test-Path $exe) -and (Test-Path $releaseExe))
{
    $exeTime = ($exe, $releaseExe | ForEach-Object { (Get-Item $_).LastWriteTime } | Sort-Object | Select-Object -First 1) # the older of the two
    $newest = Get-ChildItem -Recurse -File -Path src -Include *.cpp, *.h | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($newest -and $newest.LastWriteTime -gt $exeTime)
    {
        Add-Result "exe is current" "FAIL" ("{0} is newer than the exe: build it (without -SkipBuild / -Fast)" -f $newest.Name)
    }
    elseif ($built -and -not $Fast -and $exeTime -lt $buildStart.AddSeconds(-2))
    {
        Add-Result "exe is current" "FAIL" "the rebuild did not write the exe: an old program would be tested"
    }
    else { Add-Result "exe is current" "OK" ("built {0:HH:mm:ss}" -f $exeTime) }
}

# ---- 4. the game, played (src/app/Script.h)
# WHY played and hidden: this step used to show the game, bring it to the front and press real keys (keybd_event); a key typed meanwhile
# went into the test, and the test's keys into whatever had the focus. Now the game runs hidden with --play: its keys come from the
# script below, time goes in fixed steps of 1/60 s (two runs walk the same metres), and each `report` writes the state (the text of the
# title bar) to a file, which is read here. The computer stays free while it runs. Not covered: that a key counts only while the
# window is in front (that is Windows' GetForegroundWindow, read in TownSession::Run).
# WHY two builds: the Debug one holds the debug layer and the asserts, and takes three times as long. It loads the town, the people and a photo,
# and makes every GPU object twice; the story is walked by the Release one, once (tools/playthrough.py).
# The town starts on the pier of the harbour: the eye at 1.0 + 0.05 + 1.55 m (tools/map/island/spec.py QUAY_Z, the spawn of
# tools/map/town a hand over the deck, Player eye height). A place of the harbour is in the state: the nearest place of the start is
# the end of the pier. The pier is 2.4 m wide and the sea is on both sides of it: the scripted walk must stay on its axis (W and D).
$standY = 2.60
$quayPlaces = '(quay|pier|harbour office|boat sheds|slipway)'
$logPath = Join-Path $root "logs\dual.log"
$playDir = Join-Path $root "build\check"
# A played run ends by itself at a frame of its script, however slow the frames come, so this only ends one that hangs.
# WHY so long: a limit near the usual time failed runs that were right, when other work kept the computer busy.
$playLimit = 1800000 # UNITS: ms

# One hidden run of the game: how it ended, what it wrote to $out, its log and the errors in it.
function Invoke-Game([string]$config, [string[]]$arguments, [string]$out = "")
{
    Remove-Item $logPath -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    if ($out) { Remove-Item $out -ErrorAction SilentlyContinue }
    $quoted = @($arguments | ForEach-Object { if ($_ -match '\s') { "`"$_`"" } else { $_ } })
    $proc = Start-Process -FilePath (Join-Path $root "build\x64\$config\DualLayer.exe") -ArgumentList $quoted -WorkingDirectory $root -PassThru
    $null = $proc.Handle # WHY: a Process from Start-Process forgets its exit code unless its handle was taken while it ran
    if (-not $proc.WaitForExit($playLimit))
    {
        $proc.Kill(); [void]$proc.WaitForExit(5000) # WHY wait: a killed game still holds the log
    }
    $log = if (Test-Path $logPath) { [IO.File]::ReadAllText($logPath) } else { "" }
    $said = if ($out -and (Test-Path $out)) { [IO.File]::ReadAllText($out) } else { "" }
    return [pscustomobject]@{ Code = $proc.ExitCode; Id = $proc.Id; Log = $log; Said = $said; Errors = [regex]::Matches($log, "\[ERROR\]").Count }
}

function Write-Script([string]$name, [string]$text)
{
    $path = Join-Path $playDir $name
    [IO.File]::WriteAllText($path, $text.Replace("`r`n", "`n"))
    return $path
}

Begin-Step "4. the game, played in a hidden window (the computer stays free)"
$smokeReason = "-SkipSmoke"
if ($Quick -and -not $runtimeChanged)
{
    $SkipSmoke = $true
    $smokeReason = "-Quick: nothing in src, shaders, config, data, the map or its art changed"
}
if ($SkipSmoke) { Add-Result "game" "SKIP" $smokeReason }
elseif (Failed) { Add-Result "game" "SKIP" "an earlier step failed" }
elseif (-not (Test-Path $exe) -or -not (Test-Path $releaseExe)) { Add-Result "game" "SKIP" "no Debug or no Release build found" }
else
{
    New-Item -ItemType Directory -Force -Path $playDir | Out-Null
    # Frames at 60 a second. A report comes at the end of its frame, after the keys of that frame: it is set a few frames before the next key.
    # The waits are those the old run of real keys needed.
    $scriptPath = Write-Script "play.txt" @"
# tools/check.ps1 step 4 (written by it; src/app/Script.h)
120 report start
# W and D together for 0.8 s: about 3.4 m along the axis of the pier, back toward the quay. The start looks north-west (yaw -0.94, at the
# sea gate and the lighthouse), so W alone is north-west and D alone is north-east, and each leaves the 2.4 m of the pier within 2 m of walking
# and drops into the sea (33 falls in the log of 2026-12-04); the two together are (-0.13, 0.99), the axis of the pier. tools/map/tests keeps this true.
120 down W
120 down D
168 up W
168 up D
210 report walked
336 tap F
366 report fly
396 tap F
426 report walk
# the map opens over the frozen game
486 tap M
516 report map open
546 tap M
594 report map closed
1305 resize 1000 700
1460 report resized
1650 tap N
1680 report noclip
1770 tap N
1800 report collide
# F9 (--reset-key): every GPU object is made again, as after a lost device. A resource kept from the old device once kept it alive,
# and the new swap chain was refused (2026-12-13).
1860 tap F9
1980 report after F9
2000 close
"@
    $reportPath = Join-Path $playDir "play_out.txt"
    $run = Invoke-Game "Debug" @("--reset-key", "--play", $scriptPath, $reportPath) $reportPath
    # the reports: "FRAME LABEL | state", the state as the title bar says it after "DualLayer | "
    $state = @{}
    foreach ($m in [regex]::Matches($run.Said, '(?m)^\d+ ([^|]+?) \| (.*)$')) { $state[$m.Groups[1].Value] = $m.Groups[2].Value }
    function Get-State([string]$label) { if ($state.ContainsKey($label)) { return $state[$label] } else { return "" } }
    function Get-Body([string]$label)
    {
        $m = [regex]::Match((Get-State $label), 'body (-?\d+\.\d) (-?\d+\.\d) (-?\d+\.\d)')
        if (-not $m.Success) { return $null }
        $inv = [System.Globalization.CultureInfo]::InvariantCulture
        return @([double]::Parse($m.Groups[1].Value, $inv), [double]::Parse($m.Groups[2].Value, $inv), [double]::Parse($m.Groups[3].Value, $inv))
    }
    function Says([string]$label, [string]$text) { return (Get-State $label) -like "*$text*" }

    if (-not $state.ContainsKey("start"))
    {
        Add-Result "game starts" "FAIL" ("no report of the start (exit code {0}); read logs\dual.log" -f $run.Code)
    }
    else
    {
        if ((Says "start" "NVIDIA") -and (Says "start" "layer A")) { Add-Result "game starts" "OK" "NVIDIA adapter, layer A" }
        else { Add-Result "game starts" "WARN" ("not the NVIDIA adapter, or not in A? {0}" -f (Get-State "start")) }
        $p0 = Get-Body "start"
        $onPier = $p0 -and [Math]::Abs($p0[1] - $standY) -lt 0.25 -and ((Get-State "start") -match $quayPlaces)
        Add-Result "starts on the pier" (Verdict $onPier) ("eye height {0}, the harbour in the state" -f $(if ($p0) { "{0:N2}" -f $p0[1] } else { "?" }))
        Add-Result "walking is the default" (Verdict (Says "start" "| walk")) "the state says walk"
        Add-Result "empty hands, a notebook (first minute)" (Verdict ((Says "start" "holding nothing") -and (Says "start" "knows 0"))) "the state says holding nothing, and no fact is known yet"
        Add-Result "light on" (Verdict (Says "start" "light full")) "the state says light full (the shadows, the lamps and the shoulder are in the picture)"
        $p1 = Get-Body "walked"
        if ($p0 -and $p1)
        {
            $ahead = [Math]::Sqrt(($p1[0] - $p0[0]) * ($p1[0] - $p0[0]) + ($p1[2] - $p0[2]) * ($p1[2] - $p0[2]))
            $ok = ($ahead -gt 1.8) -and ([Math]::Abs($p1[1] - $standY) -lt 0.25)
            Add-Result "W+D walks along the pier" (Verdict $ok) ("{0:N1} m walked, eye height {1:N2} m (about {2} standing)" -f $ahead, $p1[1], $standY)
        }
        else { Add-Result "W+D walks along the pier" "FAIL" "no body position in the reports" }
        Add-Result "F -> fly" (Verdict (Says "fly" "| fly")) "the state says fly"
        Add-Result "F -> walk" (Verdict (Says "walk" "| walk")) "the state says walk"
        Add-Result "M -> map opens" (Verdict (Says "map open" "| map")) "the state says map"
        Add-Result "M -> map closes" (Verdict (-not (Says "map closed" "| map"))) "the map is gone"
        Add-Result "resize" (Verdict (Says "resized" "1000 x 700")) "no crash, 1000 x 700"
        $noclip = Says "noclip" "noclip"
        Add-Result "N -> noclip" (Verdict $noclip) $(if ($noclip) { "the state says noclip" } else { "the state says: " + (Get-State "noclip") })
        $collide = Says "collide" "collide"
        Add-Result "N -> collide" (Verdict $collide) $(if ($collide) { "the state says collide" } else { "the state says: " + (Get-State "collide") })
        $recovered = $run.Log -match "\] recovered \("
        Add-Result "F9 -> device made again" (Verdict ($recovered -and (Says "after F9" "layer"))) "the log says recovered and the game still draws"
    }
    if ($run.Code -ne 0) { Add-Result "game closes" "FAIL" ("exit code {0}; read logs\dual.log" -f $run.Code) }
    else { Add-Result "game closes" "OK" "exit code 0" }

    # what the game wrote about itself in this run
    $log = @($run.Log -split "`r?`n")
    $warns = @($log | Where-Object { $_ -match "\[WARN \]" })
    $falls = @($log | Where-Object { $_ -match "fell: back at" })
    if ($run.Errors -gt 0)
    {
        $log | Where-Object { $_ -match "\[ERROR\]" } | Select-Object -First 5 | ForEach-Object { Write-Host "   $_" }
        Add-Result "log" "FAIL" ("{0} ERROR line(s) in logs\dual.log" -f $run.Errors)
    }
    elseif ($run.Log -notmatch "\[Main\] shutdown") { Add-Result "log" "FAIL" "no 'shutdown' line: the game did not end normally, or wrote no log" }
    elseif ($warns.Count -gt 0) { Add-Result "log" "WARN" ("0 errors, {0} warning(s): read them in logs\dual.log" -f $warns.Count) }
    else { Add-Result "log" "OK" "0 errors, 0 warnings" }
    Add-Result "no fall on the pier" (Verdict ($falls.Count -eq 0)) ("{0} fall(s) in the log" -f $falls.Count)
    $shadowMap = @($log | Where-Object { $_ -match "shadow map: \d+ x \d+" })
    $shadowOff = @($log | Where-Object { $_ -match "could not be made .*no shadows" })
    if ($shadowOff.Count -gt 0) { Add-Result "shadow map" "WARN" "the shadow map could not be made: the game ran without shadows (read logs\dual.log)" }
    elseif ($shadowMap.Count -gt 0) { Add-Result "shadow map" "OK" $shadowMap[0].Trim() }
    else { Add-Result "shadow map" "WARN" "no shadow map line in the log: shadows off in [lighting]?" }

    # The story (docs/DESIGN.md 3.1, 5.1): from a step beside the spot of N1, once the time card is gone, the camera is not
    # raised while the tin box is shut; E opens the box, and once its words are over and she is turned back, the camera is raised, the photo matched and entered,
    # Tab held returns, and the save is written; a second run, of the Release build, reads it. The start is set, so that a change of the walk or
    # of the gallery's rail does not move the aim; tests/test_walk.cpp holds the spot and the story's own start.
    Begin-Step "4. into a photo and back (Debug, then Release)"
    $storySave = Join-Path $playDir "story_save.txt"
    $storyScript = Write-Script "play_story.txt" @"
250 down MOUSERIGHT
275 report shut
280 up MOUSERIGHT
290 tap E
700 put -2.5 58.4 11.3 2.68 -0.66
740 down MOUSERIGHT
770 report raised
775 tap MOUSELEFT
785 up MOUSERIGHT
920 report noon
930 down TAB
1000 up TAB
1150 report night
1160 close
"@
    Remove-Item $storySave -ErrorAction SilentlyContinue
    $storyOut = Join-Path $playDir "play_story_out.txt"
    $runs = @("Debug", "Release" | ForEach-Object { Invoke-Game $_ @("--story", "--start", "-2.5", "58.4", "11.3", "2.68", "-0.66", "--save", $storySave, "--play", $storyScript, $storyOut) $storyOut })
    $says = @($runs | ForEach-Object { ($_.Said -match "raised \|.*moment night \| camera raised N1 matched") -and ($_.Said -match "noon \|.*layer A.*moment noon") -and ($_.Said -match "night \|.*layer B.*moment night") })
    $boxFirst = ($runs[0].Said -match "shut \|") -and ($runs[0].Said -notmatch "shut \|[^\n]*camera raised") -and ($runs[0].Log -match "the tin box is open")
    $saved = ($runs[0].Log -match "story: a new game") -and ($runs[1].Log -match "story: goes on from the save")
    $storyErrs = $runs[0].Errors + $runs[1].Errors
    $ok = $boxFirst -and $says[0] -and $says[1] -and $saved -and ($storyErrs -eq 0) -and ($runs[0].Code -eq 0) -and ($runs[1].Code -eq 0)
    Add-Result "into a photo and back" (Verdict $ok) ("the box first: {4}; raised, matched, noon, night: {0} and {1}; saved and read again: {2}; {3} error(s)" -f $says[0], $says[1], $saved, $storyErrs, $boxFirst)

    # The whole story, walked once by the Release build (tools/playthrough.py): each part of it is a row, with what it must leave behind.
    Begin-Step "4. the story from the title to the title (Release)"
    if (-not $walksNeeded) { Add-Result "the story, walked" "SKIP" "no changed file reaches the story: documents, tests, tools or the shown words alone" }
    else
    {
        # her walks go along the ways of the map as it is now. The logic tests of step 2 left the program that finds them, but -Quick builds only the
        # tests that the changes reach: it may be missing or older than a commit, so it is built here
        if ($Quick) { & .\tests\run_tests.ps1 -Quiet -Only route *>&1 | Out-Null }
        $parts = 0
        & python tools/playthrough.py 2>&1 | ForEach-Object {
            if ("$_" -match '^\[(OK|FAIL)\] (.+?)  (.*)$') { $parts++; Add-Result $Matches[2] $Matches[1] $Matches[3] } else { Write-Host "$_" }
        }
        # WHY the count: a script that ends early must not pass by saying little
        Add-Result "the story, walked" (Verdict ($LASTEXITCODE -eq 0 -and $parts -ge 8)) ("tools/playthrough.py: {0} rows, exit code {1}" -f $parts, $LASTEXITCODE)
    }

    # The ripple (docs/DESIGN.md 12.1 keeps its composite for entering a photo): a run with --layer B starts with one from the evening. A
    # composite of the two moments reaches the screen (DrawRipple logs its first one), the run ends in B and the log has no error.
    Begin-Step "4. the short runs of one thing each"
    $rippleOut = Join-Path $playDir "play_ripple_out.txt"
    $run = Invoke-Game "Release" @("--layer", "B", "--play", (Write-Script "play_ripple.txt" "120 report start`n240 close`n"), $rippleOut) $rippleOut
    $inB = $run.Said -match "(?m)^\d+ start \| .*layer B"
    $made = $run.Log -match "ripple drawn: the first composite"
    Add-Result "ripple (--layer B)" (Verdict ($inB -and $made -and ($run.Errors -eq 0) -and ($run.Code -eq 0))) ("a ripple composite drawn: {0}, ends in B: {1}, {2} error(s), exit code {3}" -f $made, $inB, $run.Errors, $run.Code)

    # The mouse through the messages of the window (tests/play_mouse.txt): what holds it at each report
    $mouseOut = Join-Path $playDir "play_mouse_out.txt"
    $run = Invoke-Game "Release" @("--story", "--start", "-36.95", "24.6", "2.85", "4.14", "-0.17", "--play", (Join-Path $root "tests\play_mouse.txt"), $mouseOut) $mouseOut
    $wrong = @()
    foreach ($label in "free", "let go") { if ($run.Said -notmatch "(?m)^\d+ $label \|.*click for mouse look") { $wrong += $label } }
    foreach ($label in "held", "closed", "still held") { if ($run.Said -notmatch "(?m)^\d+ $label \|" -or $run.Said -match "(?m)^\d+ $label \|.*(click for mouse look|\| map|\| notebook)") { $wrong += $label } }
    if ($run.Said -notmatch "(?m)^\d+ photos \|.*\| notebook") { $wrong += "photos" }
    if ($run.Said -notmatch "(?m)^\d+ map \|.*\| map \|") { $wrong += "map" }
    $said = if ($wrong.Count -eq 0) { "none" } else { $wrong -join ", " }
    Add-Result "the mouse, played" (Verdict (($wrong.Count -eq 0) -and ($run.Code -eq 0))) ("reports that are wrong: {0}; exit code {1}" -f $said, $run.Code)

    # Shots of a played run (--shots with --play, main.cpp): every shot plays the script, whose close comes before the
    # shot's frame. The window is shared by the shots, so a close that shut it once left the second picture unwritten
    # (2026-12-17); both pictures must be written and OUT must hold the report of each shot.
    $shotsOut = Join-Path $playDir "shots_play_out.txt"
    $shotPics = @((Join-Path $playDir "shots_play_1.png"), (Join-Path $playDir "shots_play_2.png"))
    Remove-Item $shotPics -ErrorAction SilentlyContinue
    $shotsList = Write-Script "shots_play.txt" ("{0} A 60`n{1} A 60`n" -f $shotPics[0], $shotPics[1])
    $run = Invoke-Game "Release" @("--shots", $shotsList, "--play", (Write-Script "shots_play_script.txt" "30 report seen`n40 close`n"), $shotsOut) $shotsOut
    $written = @($shotPics | Where-Object { Test-Path $_ }).Count
    $reports = [regex]::Matches($run.Said, "(?m)^\d+ seen \|").Count
    # each shot has a device of its own, and each device waits once for its first Present (Device::WaitForFirstPresent)
    $waits = [regex]::Matches($run.Log, "first Present done").Count
    $ok = ($written -eq 2) -and ($reports -eq 2) -and ($waits -eq 2) -and ($run.Code -eq 0)
    Add-Result "shots of a played run" (Verdict $ok) ("{0} of 2 pictures written, {1} of 2 reports, {2} of 2 first Presents waited for, exit code {3}" -f $written, $reports, $waits, $run.Code)

    # Three tests that the game holds itself; each quits with 0 when every check holds and logs each one that fails.
    #   --photo-test    the live photos on a device of their own (render/PhotoTargets.h): two plain pictures graded and read back, their mips included
    #   --overlay-test  the pictures of the overlay (render/Overlay.h): a page read back from two devices one after the other
    #   --sound-test    every voice of data/sounds.tsv played in each moment with the master at 0 (sound/Sound.h): samples at a volume above 0
    foreach ($test in @("photo", "photo test: black"), @("overlay", "overlay test: \d+ draw"), @("sound", "sound test: \d+ of"))
    {
        $run = Invoke-Game "Debug" @("--$($test[0])-test")
        $line = [regex]::Matches($run.Log, "(?m)^.*$($test[1]).*$") | Select-Object -Last 1
        $says = if ($line) { $line.Value.Trim() -replace "^.*$($test[0]) test: ", "" } else { "no result in the log" }
        Add-Result "$($test[0]) test (--$($test[0])-test)" (Verdict ($run.Code -eq 0)) ("{0}; exit code {1}" -f $says, $run.Code)
    }

    # The report of a crash (--crash-test, core/CrashReport.h): the run writes to address 0 and must end with 0xC0000005, the
    # name of the function in the log's stack and a minidump beside the log.
    $run = Invoke-Game "Debug" @("--crash-test")
    $dump = Join-Path $root ("logs\crash_{0}.dmp" -f $run.Id)
    $dumped = (Test-Path $dump) -and ((Get-Item $dump).Length -gt 0)
    $named = $run.Log -match "\[Crash\]   at .*RunApp"
    $ok = $dumped -and $named -and ($run.Code -eq 0xC0000005 -or $run.Code -eq -1073741819)
    Add-Result "crash report (--crash-test)" (Verdict $ok) ("minidump written: {0}, the function named in the stack: {1}, exit code {2}" -f $dumped, $named, $run.Code)
    Remove-Item $dump -ErrorAction SilentlyContinue
}

# ---- 4b. the checks of the map, begun in step 1d
Begin-Step "4b. the rest of the map checks, and the tools"
if ($Quick -and -not $mapChanged) { Add-Result "map checks" "SKIP" "-Quick: nothing in tools/dlmap.py, tools/map or the baked art changed" }
elseif (-not $mapRun) { Add-Result "map checks" "SKIP" "python not found" }
else
{
    $mapRun.WaitForExit()
    $mapOut = @(Get-Content $mapLog -Encoding UTF8)
    $mapOut | Where-Object { $_ -match '^\[|^(FAIL|ERROR|Ran )|FAIL|Error: |^map checks' } | ForEach-Object { Write-Host "   $_" }
    if ($mapRun.ExitCode -eq 0 -and $mapOut[-1] -match "^map checks") { Add-Result "map checks" "OK" ($mapOut[-1] + ": the island on paper, the harbour, the lint, the town file, and the tests of tools/map/tests") }
    else { Add-Result "map checks" "FAIL" ("exit code {0}: read {1}, or run python tools/map_checks.py" -f $mapRun.ExitCode, $mapLog) }
}

# the tools beside the map: the baked glyphs against the text they are baked from, and the tests of tools/tests
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "glyphs and tool tests" "SKIP" "python not found" }
else
{
    & python tools/font/bake.py --check 2>&1 | ForEach-Object { Write-Host "   $_" }
    Add-Result "glyphs" (Verdict ($LASTEXITCODE -eq 0)) "python tools/font/bake.py --check"
    $toolOut = & python -m unittest discover -s tools/tests 2>&1 | ForEach-Object { "$_" }
    $toolCode = $LASTEXITCODE
    if ($toolCode -ne 0) { $toolOut | ForEach-Object { Write-Host "   $_" } }
    Add-Result "tool tests" (Verdict ($toolCode -eq 0)) "python -m unittest discover -s tools/tests"
}

# ---- 5. repository safety: nothing that must not be uploaded
Begin-Step "5. repository"
$git = Get-Command git -ErrorAction SilentlyContinue
if (-not $git) { Add-Result "repository" "SKIP" "git not found" }
elseif (-not (Test-Path (Join-Path $root ".git"))) { Add-Result "repository" "SKIP" "not a git repository" }
else
{
    # tracked files and untracked files that are not ignored: exactly what 'git add -A' would take
    $files = @(& git ls-files --cached --others --exclude-standard 2>$null)
    $bad = @($files | Where-Object {
            $_ -match '^(build|logs|\.vs|x64|Debug|Release)/' -or
            $_ -match '\.(exe|pdb|obj|ilk|zip|dll)$' -or
            $_ -match '^docs/understanding/' -or
            $_ -match '^config/local\.ini$' -or
            $_ -match '^tools/(apply|fix|docs|add)_[^/]*\.ps1$'
        })
    $big = @()
    foreach ($f in $files)
    {
        $p = Join-Path $root $f
        if ((Test-Path $p -PathType Leaf) -and ((Get-Item $p).Length -gt 50MB)) { $big += $f }
    }
    if ($bad.Count -gt 0)
    {
        $bad | Select-Object -First 8 | ForEach-Object { Write-Host "   $_" }
        Add-Result "nothing forbidden" "FAIL" ("{0} file(s) that must not be uploaded (build output, logs, private files, local config, one-time scripts: delete them)" -f $bad.Count)
    }
    elseif ($big.Count -gt 0) { Add-Result "nothing forbidden" "FAIL" ("{0} file(s) over 50 MB: {1}" -f $big.Count, ($big -join ", ")) }
    else { Add-Result "nothing forbidden" "OK" ("{0} files would be uploaded; none is build output, a log, a private file, a one-time script or over 50 MB" -f $files.Count) }
    $hooks = (& git config --global core.hooksPath 2>$null)
    if ($hooks) { Add-Result "hooks" "OK" ("core.hooksPath = {0}" -f $hooks) }
    else { Add-Result "hooks" "WARN" "core.hooksPath is not set: the pre-commit, commit-msg and pre-push checks would not run" }
    $porcelain = @(& git status --porcelain 2>$null)
    Write-Host ("   {0} changed path(s):" -f $porcelain.Count)
    $porcelain | Select-Object -First 30 | ForEach-Object { Write-Host "   $_" }
}

# ---- 6. commit and push, only on request and only when everything passed
if ($Commit -ne "")
{
    Begin-Step "6. commit"
    if (Failed) { Add-Result "commit" "SKIP" "a step failed: nothing was committed" }
    else
    {
        $okMessage = ($Commit -match '^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._-]+\))?: \S.*[^.]$') -and
                     ($Commit.Length -le 72) -and -not $Commit.Contains('"')
        if (-not $okMessage)
        {
            Add-Result "commit message" "FAIL" ("not 'type(scope): subject' within 72 characters, without a final period or a double quote: {0}" -f $Commit)
        }
        else
        {
            & git add -A
            $code = Invoke-GitLimited "audit" 90
            if ($code -eq -999) { Add-Result "git audit" "FAIL" "no answer in 90 s: it was stopped; run 'git audit' by hand to see what it waits for" }
            elseif ($code -ne 0) { Add-Result "git audit" "FAIL" ("exit code {0}: nothing was committed" -f $code) }
            else
            {
                Add-Result "git audit" "OK" "passed"
                $code = Invoke-GitLimited ('commit -m "' + $Commit + '"') 120
                if ($code -ne 0) { Add-Result "git commit" "FAIL" ("exit code {0}: read the hook message above" -f $code) }
                else
                {
                    Add-Result "git commit" "OK" $Commit
                    if ($Push)
                    {
                        $code = Invoke-GitLimited "push" 180
                        if ($code -ne 0) { Add-Result "git push" "FAIL" ("exit code {0}: read the message above" -f $code) }
                        else { Add-Result "git push" "OK" "pushed" }
                    }
                }
            }
        }
    }
}

# ---- the table
Write-Host ""
Write-Host "== result" -ForegroundColor Cyan
$results | Format-Table -AutoSize -Wrap | Out-String | Write-Host
$steps[$steps.Count - 1].Seconds = $watch.Elapsed.TotalSeconds - $steps[$steps.Count - 1].From
$steps | ForEach-Object { Write-Host ("{0,6:N0} s  {1}" -f $_.Seconds, $_.Step) }
Write-Host ("{0,6:N0} s  in all ({1:N1} min)" -f $watch.Elapsed.TotalSeconds, $watch.Elapsed.TotalMinutes)
$failed = @($results | Where-Object { $_.Status -eq "FAIL" }).Count
$warned = @($results | Where-Object { $_.Status -eq "WARN" }).Count
if ($failed -gt 0) { Write-Host ("{0} step(s) FAILED" -f $failed) -ForegroundColor Red; exit 1 }
if ($warned -gt 0) { Write-Host ("passed, with {0} warning(s)" -f $warned) -ForegroundColor Yellow; exit 0 }
Write-Host "all passed" -ForegroundColor Green
exit 0
