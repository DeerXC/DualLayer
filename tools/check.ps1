# check.ps1 - one command for everything that a machine can check, so that only the look and the feel are left for the eye.
#   .\tools\check.ps1                                   run it all, change nothing
#   .\tools\check.ps1 -Quick                            the daily check: only the tests that the changes can reach, incremental builds,
#                                                       no game run when nothing in src, shaders, config, data, the map or its art changed
#   .\tools\check.ps1 -Fast                             build incrementally instead of a full rebuild (quicker, see below)
#   .\tools\check.ps1 -Commit "feat(stage): ..."        ... and, only if everything passed: git add, git audit, git commit
#   .\tools\check.ps1 -Commit "feat(stage): ..." -Push  ... and git push
#   -Quick and -Commit go together. Use the full check (no -Quick) before a milestone tag and after a change of src/scene; the hosted
#   runner runs every logic test at each push. data/town.dlt is built again (step 1b) whenever the map changed since it was built.
# Run it from any PowerShell in any folder: it finds the project and the Visual Studio build tools by itself.
# Steps:  1 build tools   1b the town file (tools/dlmap.py build, only when the map changed)   2 logic tests (tests\run_tests.ps1)   3 full rebuild of Debug and Release, and a check that the exe
#         is the one just built   4 the game, played hidden: it starts on the pier of the harbour in the evening (layer A), walks, switches walking /
#         flying, opens the map, is resized, turns collision off and on, makes every GPU object again (F9), closes; its reports of the state and a fresh log are read;
#         then a short run opens in the storm night (layer B) with the ripple from the evening, --photo-test grades two plain photos, --overlay-test draws a page of pictures, --sound-test plays every sound silently, --crash-test leaves a stack and a minidump
#         4b the map tool: dlmap check, the glyphs of the text (tools/font/bake.py --check), and the Python tests of the tools (tools/tests) and of the map (tools/map/tests, about 90 s; left out by -Quick), which find a bake of the art
#         that is older than the plan   5 repository safety   6 commit / push (only on request; every git command has a time limit)
# Step 4 plays the game hidden (--play, src/app/Script.h): no window comes up and no key is pressed, so the computer can be used meanwhile.
# WHY a full rebuild by default: an unzipped file can carry an old time stamp; msbuild then keeps the old exe, and the game
#         run tests the previous version (it happened on 2026-11-21). -Fast skips the rebuild; the exe must still be newer than src.
# Output:  a table at the end; the exit code is 0 only when nothing failed.
param(
    [switch]$Quick,
    [switch]$Fast,
    [switch]$SkipBuild,
    [switch]$SkipSmoke,
    [string]$Commit = "",
    [switch]$Push
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$results = New-Object System.Collections.ArrayList
$exe = Join-Path $root "build\x64\Debug\DualLayer.exe"
# -Quick: the files that differ from the last commit (staged, unstaged, new and not ignored). When git cannot say, everything counts as
# changed: a doubt never skips a step.
$changedKnown = $false
$changedFiles = @()
if ($Quick -and (Get-Command git -ErrorAction SilentlyContinue) -and (Test-Path (Join-Path $root ".git")))
{
    $diffNames = @(& git diff --name-only HEAD 2>$null)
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

function Add-Result([string]$name, [string]$status, [string]$detail)
{
    [void]$results.Add([pscustomobject]@{ Step = $name; Status = $status; Detail = $detail })
    $color = "Green"
    if ($status -eq "FAIL") { $color = "Red" }
    if ($status -eq "SKIP" -or $status -eq "WARN") { $color = "Yellow" }
    Write-Host ("[{0}] {1}  {2}" -f $status, $name, $detail) -ForegroundColor $color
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
Write-Host "== 1. build tools" -ForegroundColor Cyan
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
Write-Host "== 1b. town file" -ForegroundColor Cyan
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "town file" "SKIP" "python not found: data/town.dlt is used as it is" }
else
{
    & python tools/dlmap.py build --if-stale 2>&1 | ForEach-Object { Write-Host "   $_" }
    if ($LASTEXITCODE -eq 0) { Add-Result "town file" "OK" "data/town.dlt is built from the map as it is" }
    else { Add-Result "town file" "FAIL" "python tools/dlmap.py build failed (exit code $LASTEXITCODE)" }
}

# ---- 1c. the sounds: computed by tools/sound/make.py and not in git; those that are not there are made (about a minute for all)
Write-Host "== 1c. sounds" -ForegroundColor Cyan
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "sounds" "SKIP" "python not found: data/sounds is used as it is" }
else
{
    & python tools/sound/make.py --if-missing 2>&1 | ForEach-Object { Write-Host "   $_" }
    if ($LASTEXITCODE -eq 0) { Add-Result "sounds" "OK" "every sound of tools/sound/sounds.toml has its file" }
    else { Add-Result "sounds" "FAIL" "python tools/sound/make.py --if-missing failed (exit code $LASTEXITCODE)" }
}

# ---- 2. the logic tests (and the build-only tools)
Write-Host "== 2. logic tests" -ForegroundColor Cyan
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

Write-Host "== 3. build" -ForegroundColor Cyan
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
elseif (Test-Path $exe)
{
    $exeTime = (Get-Item $exe).LastWriteTime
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
# The town starts on the pier of the harbour: the eye at 1.0 + 0.05 + 1.55 m (tools/map/island/spec.py QUAY_Z, the spawn of
# tools/map/town a hand over the deck, Player eye height). A place of the harbour is in the state: the nearest place of the start is
# the end of the pier. The pier is 2.4 m wide and the sea is on both sides of it: the scripted walk must stay on its axis (W and D).
$standY = 2.60
$quayPlaces = '(quay|pier|harbour office|boat sheds|slipway)'
Write-Host "== 4. the game, played in a hidden window (about 30 s; the computer stays free)" -ForegroundColor Cyan
$logPath = Join-Path $root "logs\dual.log"
$smokeReason = "-SkipSmoke"
if ($Quick -and -not $runtimeChanged)
{
    $SkipSmoke = $true
    $smokeReason = "-Quick: nothing in src, shaders, config, data, the map or its art changed"
}
if ($SkipSmoke) { Add-Result "game" "SKIP" $smokeReason }
elseif (Failed) { Add-Result "game" "SKIP" "an earlier step failed" }
elseif (-not (Test-Path $exe)) { Add-Result "game" "SKIP" "no Debug build found" }
else
{
    # Frames at 60 a second. A report comes at the end of its frame, after the keys of that frame: it is set a few frames before the next key.
    # The waits are those the old run of real keys needed.
    $script = @"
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
    $playDir = Join-Path $root "build\check"
    New-Item -ItemType Directory -Force -Path $playDir | Out-Null
    $scriptPath = Join-Path $playDir "play.txt"
    # A played run ends by itself at a frame of its script, however slow the frames come, so this only ends one that hangs.
    # WHY so long: a limit near the usual time failed runs that were right, when other work kept the computer busy.
    $playLimit = 1800000 # UNITS: ms
    $reportPath = Join-Path $playDir "play_out.txt"
    [IO.File]::WriteAllText($scriptPath, ($script -replace "`r`n", "`n"))
    Remove-Item $logPath, $reportPath -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--reset-key", "--play", "`"$scriptPath`"", "`"$reportPath`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle # WHY: a Process from Start-Process forgets its exit code unless its handle was taken while it ran
    if (-not $proc.WaitForExit($playLimit))
    {
        $proc.Kill(); [void]$proc.WaitForExit(5000) # WHY wait: a killed game still holds the log
        Add-Result "game" "FAIL" "the played run did not end in 120 s; read logs\dual.log"
    }
    else
    {
        # the reports: "FRAME LABEL | state", the state as the title bar says it after "DualLayer | "
        $state = @{}
        if (Test-Path $reportPath)
        {
            foreach ($line in [IO.File]::ReadAllLines($reportPath))
            {
                $m = [regex]::Match($line, '^\d+ ([^|]+?) \| (.*)$')
                if ($m.Success) { $state[$m.Groups[1].Value] = $m.Groups[2].Value }
            }
        }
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
            Add-Result "game starts" "FAIL" ("no report of the start (exit code {0}); read logs\dual.log" -f $proc.ExitCode)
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
            $recovered = [bool](Select-String -Path $logPath -Pattern "\] recovered \(" -Quiet -ErrorAction SilentlyContinue)
            Add-Result "F9 -> device made again" (Verdict ($recovered -and (Says "after F9" "layer"))) "the log says recovered and the game still draws"
        }
        if ($proc.ExitCode -ne 0) { Add-Result "game closes" "FAIL" ("exit code {0}" -f $proc.ExitCode) }
        else { Add-Result "game closes" "OK" "exit code 0" }
    }

    # what the game wrote about itself in this run
    if (Test-Path $logPath)
    {
        $log = @(Get-Content $logPath)
        $errs = @($log | Where-Object { $_ -match "\[ERROR\]" })
        $warns = @($log | Where-Object { $_ -match "\[WARN \]" })
        $falls = @($log | Where-Object { $_ -match "fell: back at" })
        $hasShutdown = @($log | Where-Object { $_ -match "\[Main\] shutdown" }).Count -gt 0
        if ($errs.Count -gt 0)
        {
            $errs | Select-Object -First 5 | ForEach-Object { Write-Host "   $_" }
            Add-Result "log" "FAIL" ("{0} ERROR line(s) in logs\dual.log" -f $errs.Count)
        }
        elseif (-not $hasShutdown) { Add-Result "log" "FAIL" "no 'shutdown' line: the game did not end normally" }
        elseif ($warns.Count -gt 0) { Add-Result "log" "WARN" ("0 errors, {0} warning(s): read them in logs\dual.log" -f $warns.Count) }
        else { Add-Result "log" "OK" "0 errors, 0 warnings" }
        Add-Result "no fall on the pier" (Verdict ($falls.Count -eq 0)) ("{0} fall(s) in the log" -f $falls.Count)
        $shadowMap = @($log | Where-Object { $_ -match "shadow map: \d+ x \d+" })
        $shadowOff = @($log | Where-Object { $_ -match "could not be made .*no shadows" })
        if ($shadowOff.Count -gt 0) { Add-Result "shadow map" "WARN" "the shadow map could not be made: the game ran without shadows (read logs\dual.log)" }
        elseif ($shadowMap.Count -gt 0) { Add-Result "shadow map" "OK" $shadowMap[0].Trim() }
        else { Add-Result "shadow map" "WARN" "no shadow map line in the log: shadows off in [lighting]?" }
    }
    else { Add-Result "log" "FAIL" "logs\dual.log was not written" }

    # The ripple (docs/DESIGN.md 12.1 keeps its composite for entering a photo). Nothing in the run above makes one, so a
    # second short run opens with --layer B, which starts with a ripple from the evening: a composite of the two moments reaches the
    # screen (DrawRipple logs its first one; the pictures alone are made on every run's first frame), the run ends in B
    # and the log has no error. After the run above, which reads the log first.
    $ripplePath = Join-Path $playDir "play_ripple.txt"
    $rippleOut = Join-Path $playDir "play_ripple_out.txt"
    [IO.File]::WriteAllText($ripplePath, "120 report start`n240 close`n")
    Remove-Item $logPath, $rippleOut -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--layer", "B", "--play", "`"$ripplePath`"", "`"$rippleOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit))
    {
        $proc.Kill(); [void]$proc.WaitForExit(5000)
        Add-Result "ripple (--layer B)" "FAIL" "the run did not end in 60 s; read logs\dual.log"
    }
    else
    {
        $inB = (Test-Path $rippleOut) -and [bool](Select-String -Path $rippleOut -Pattern "^\d+ start \| .*layer B" -Quiet)
        $made = (Test-Path $logPath) -and [bool](Select-String -Path $logPath -Pattern "ripple drawn: the first composite" -Quiet)
        $rippleErrs = if (Test-Path $logPath) { @(Select-String -Path $logPath -Pattern "\[ERROR\]").Count } else { 0 }
        $ok = $inB -and $made -and ($rippleErrs -eq 0) -and ($proc.ExitCode -eq 0)
        Add-Result "ripple (--layer B)" (Verdict $ok) ("a ripple composite drawn: {0}, ends in B: {1}, {2} error(s), exit code {3}" -f $made, $inB, $rippleErrs, $proc.ExitCode)
    }

    # The story (docs/DESIGN.md 3.1, 5.1): from a step beside the spot of N1, once the time card is gone, the camera is not
    # raised while the tin box is shut; E opens the box, then the camera is raised, the photo matched and entered,
    # Tab held returns, and the save is written; a second run reads it. The start is set, so that a change of the walk or
    # of the gallery's rail does not move the aim; tests/test_walk.cpp holds the spot and the story's own start.
    $storyScript = Join-Path $playDir "play_story.txt"
    $storySave = Join-Path $playDir "story_save.txt"
    [IO.File]::WriteAllText($storyScript, @"
250 down MOUSERIGHT
275 report shut
280 up MOUSERIGHT
290 tap E
500 down MOUSERIGHT
530 report raised
535 tap MOUSELEFT
545 up MOUSERIGHT
680 report noon
690 down TAB
760 up TAB
910 report night
920 close
"@.Replace("`r`n", "`n"))
    Remove-Item $storySave -ErrorAction SilentlyContinue
    $storySays = @()
    $storyErrs = 0
    $storyCodes = @()
    $storyText = ""
    $boxFirst = $false
    foreach ($run in 1, 2)
    {
        $storyOut = Join-Path $playDir "play_story_out$run.txt"
        Remove-Item $logPath, $storyOut -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
        $proc = Start-Process -FilePath $exe -ArgumentList "--story", "--start", "-2.5", "58.4", "11.3", "2.68", "-0.66", "--save", "`"$storySave`"", "--play", "`"$storyScript`"", "`"$storyOut`"" -WorkingDirectory $root -PassThru
        $null = $proc.Handle
        if (-not $proc.WaitForExit($playLimit)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
        $storyCodes += $proc.ExitCode
        $says = if (Test-Path $storyOut) { [IO.File]::ReadAllText($storyOut) } else { "" }
        $storySays += ($says -match "raised \|.*moment night \| camera raised N1 matched") -and ($says -match "noon \|.*layer A.*moment noon") -and ($says -match "night \|.*layer B.*moment night")
        $logText = if (Test-Path $logPath) { [IO.File]::ReadAllText($logPath) } else { "" }
        if ($run -eq 1) { $boxFirst = ($says -match "shut \|") -and ($says -notmatch "shut \|[^\n]*camera raised") -and ($logText -match "the tin box is open") }
        $storyErrs += [regex]::Matches($logText, "\[ERROR\]").Count
        $storyText += $logText
    }
    $saved = ($storyText -match "story: a new game") -and ($storyText -match "story: goes on from the save")
    $ok = $boxFirst -and $storySays[0] -and $storySays[1] -and $saved -and ($storyErrs -eq 0) -and (($storyCodes | Where-Object { $_ -ne 0 }).Count -eq 0)
    Add-Result "into a photo and back" (Verdict $ok) ("the box first: {4}; raised, matched, noon, night: {0} and {1}; saved and read again: {2}; {3} error(s)" -f $storySays[0], $storySays[1], $saved, $storyErrs, $boxFirst)

    # The aerial's thread from start to end in one game (docs/DESIGN.md 8.8): tests/play_aerial.txt reads the board, the log
    # paper, sees the pole, meets Kochi, ties the line to the lamp pole and comes back. The save holds what came of it.
    $threadSave = Join-Path $playDir "aerial_save.txt"
    $threadOut = Join-Path $playDir "play_aerial_out.txt"
    # her walks, along the ways of the map as it is now. The logic tests of step 2 left the program, but -Quick builds only the tests
    # that the changes reach: it may be missing or older than a commit, so it is built here
    $routeExe = Join-Path $root "build\tests\test_route.exe"
    if ($Quick) { & .\tests\run_tests.ps1 -Quiet -Only route *>&1 | Out-Null }
    $noWay = @()
    # the ways of all the played runs (tests/ways.tsv)
    foreach ($row in Get-Content (Join-Path $root "tests\ways.tsv") | Where-Object { $_ -and -not $_.StartsWith("#") })
    {
        $name, $moment, $ends = $row.Split("`t")
        $way = if (Test-Path $routeExe) { & $routeExe $moment $ends.Split(" ") }
        if (-not $way -or $LASTEXITCODE -ne 0) { $noWay += $name }
        Set-Content (Join-Path $playDir $name) -Value $way -Encoding ascii
    }
    Add-Result "the ways of the played runs" (Verdict ($noWay.Count -eq 0)) $(if ($noWay.Count -eq 0) { "found on the map as it is" } else { "test_route.exe gave none for " + ($noWay -join ", ") })
    Remove-Item $logPath, $threadSave, $threadOut -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--story", "--start", "-2.14", "58.4", "11.34", "2.705", "-0.689", "--save", "`"$threadSave`"", "--play", "`"$(Join-Path $root 'tests\play_aerial.txt')`"", "`"$threadOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
    $threadLog = if (Test-Path $logPath) { [IO.File]::ReadAllText($logPath) } else { "" }
    $threadDay = if (Test-Path $threadSave) { [IO.File]::ReadAllText($threadSave) } else { "" }
    $missing = @()
    foreach ($word in "aerial", "names_copied") { if ($threadDay -notmatch "(?m)^flags = .*\b$word\b") { $missing += $word } }
    foreach ($word in "shelter_radio", "radio_noise", "aerial_bent", "bunting_tied", "aerial_askew", "kochi_noise") { if ($threadDay -notmatch "(?m)^facts = .*\b$word\b") { $missing += $word } }
    if ([regex]::Matches($threadLog, "walked there in").Count -ne 5) { $missing += "a walk to its end" }
    if ([regex]::Matches($threadLog, "the aerial stands: the night is shown").Count -ne 1) { $missing += "the view of the mended aerial, once" }
    if ($threadLog -notmatch "log paper clear: read") { $missing += "the clear log paper" }
    # the photos (DESIGN 12.1): drawn at the start, and again in the night after the line was tied elsewhere at noon
    if ([regex]::Matches($threadLog, "the photos show the world as it is").Count -lt 2) { $missing += "the photos drawn again" }
    $threadErrs = [regex]::Matches($threadLog, "\[ERROR\]").Count
    $ok = ($missing.Count -eq 0) -and ($threadErrs -eq 0) -and ($proc.ExitCode -eq 0)
    $said = if ($missing.Count -eq 0) { "nothing" } else { $missing -join ", " }
    Add-Result "the aerial's thread, start to end" (Verdict $ok) ("missing: {0}; {1} error(s), exit code {2}" -f $said, $threadErrs, $proc.ExitCode)

    # The sea watch from that save (tests/play_sea_watch.txt): the hall, Suzu, the photo that asks her, the church
    $seaSave = Join-Path $playDir "play_sea_watch_save.txt"
    $seaOut = Join-Path $playDir "play_sea_watch_out.txt"
    Remove-Item $logPath, $seaOut -ErrorAction SilentlyContinue
    [IO.File]::WriteAllText($seaSave, $threadDay)
    $proc = Start-Process -FilePath $exe -ArgumentList "--story", "--save", "`"$seaSave`"", "--play", "`"$(Join-Path $root 'tests\play_sea_watch.txt')`"", "`"$seaOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
    $seaLog = if (Test-Path $logPath) { [IO.File]::ReadAllText($logPath) } else { "" }
    $seaDay = if (Test-Path $seaSave) { [IO.File]::ReadAllText($seaSave) } else { "" }
    $missing = @()
    if ($seaDay -notmatch "(?m)^flags = .*\bsea_watch\b") { $missing += "sea_watch" }
    foreach ($word in "suzu_letters", "suzu_practice", "sea_from_square") { if ($seaDay -notmatch "(?m)^facts = .*\b$word\b") { $missing += $word } }
    # E1 is entered after the change: Suzu is off the stage by then, so her dress cannot be seen there (data/clues.tsv)
    if ($seaDay -match "(?m)^facts = .*\bstage_dress\b") { $missing += "an empty stage in E1" }
    if ([regex]::Matches($seaLog, "walked there in").Count -ne 2) { $missing += "a walk to its end" }
    if ($seaLog -notmatch "E1 shown to suzu") { $missing += "E1 shown to Suzu" }
    $seaErrs = [regex]::Matches($seaLog, "\[ERROR\]").Count
    $ok = ($missing.Count -eq 0) -and ($seaErrs -eq 0) -and ($proc.ExitCode -eq 0)
    $said = if ($missing.Count -eq 0) { "nothing" } else { $missing -join ", " }
    Add-Result "the sea watch, start to end" (Verdict $ok) ("missing: {0}; {1} error(s), exit code {2}" -f $said, $seaErrs, $proc.ExitCode)

    # The stair from that save (tests/play_stair.txt): N4, Gou, the block, and the climb in the night
    $stairOut = Join-Path $playDir "play_stair_out.txt"
    Remove-Item $logPath, $stairOut -ErrorAction SilentlyContinue
    $proc = Start-Process -FilePath $exe -ArgumentList "--story", "--save", "`"$seaSave`"", "--play", "`"$(Join-Path $root 'tests\play_stair.txt')`"", "`"$stairOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
    $stairLog = if (Test-Path $logPath) { [IO.File]::ReadAllText($logPath) } else { "" }
    $stairDay = if (Test-Path $seaSave) { [IO.File]::ReadAllText($seaSave) } else { "" }
    $missing = @()
    foreach ($word in "aerial", "sea_watch", "stair") { if ($stairDay -notmatch "(?m)^flags = .*\b$word\b") { $missing += $word } }
    foreach ($word in "lintel_crack", "gou_timber", "handcart_stone") { if ($stairDay -notmatch "(?m)^facts = .*\b$word\b") { $missing += $word } }
    if ([regex]::Matches($stairLog, "walked there in").Count -ne 2) { $missing += "a walk to its end" }
    $stairErrs = [regex]::Matches($stairLog, "\[ERROR\]").Count
    $ok = ($missing.Count -eq 0) -and ($stairErrs -eq 0) -and ($proc.ExitCode -eq 0)
    $said = if ($missing.Count -eq 0) { "nothing" } else { $missing -join ", " }
    Add-Result "the stair, start to end" (Verdict $ok) ("missing: {0}; {1} error(s), exit code {2}" -f $said, $stairErrs, $proc.ExitCode)

    # The family's clues from that save (tests/play_family.txt): Teru in the lower town at night, E3, Teru before the lighthouse
    $familyOut = Join-Path $playDir "play_family_out.txt"
    Remove-Item $logPath, $familyOut -ErrorAction SilentlyContinue
    $proc = Start-Process -FilePath $exe -ArgumentList "--story", "--save", "`"$seaSave`"", "--play", "`"$(Join-Path $root 'tests\play_family.txt')`"", "`"$familyOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
    $familyLog = if (Test-Path $logPath) { [IO.File]::ReadAllText($logPath) } else { "" }
    $familyDay = if (Test-Path $seaSave) { [IO.File]::ReadAllText($seaSave) } else { "" }
    $missing = @()
    foreach ($word in "teru_studio", "spare_key", "chalk_drawings") { if ($familyDay -notmatch "(?m)^facts = .*\b$word\b") { $missing += $word } }
    if ($familyDay -notmatch "(?m)^talked = .*\bteru:evening\b") { $missing += "Teru in the evening" }
    if ($familyDay -notmatch "(?m)^photos = .*\bE3\b") { $missing += "E3" }
    $familyErrs = [regex]::Matches($familyLog, "\[ERROR\]").Count
    $ok = ($missing.Count -eq 0) -and ($familyErrs -eq 0) -and ($proc.ExitCode -eq 0)
    $said = if ($missing.Count -eq 0) { "nothing" } else { $missing -join ", " }
    Add-Result "the family's clues, played" (Verdict $ok) ("missing: {0}; {1} error(s), exit code {2}" -f $said, $familyErrs, $proc.ExitCode)

    # The finale and the ending from that save (tests/play_ending.txt): the studio's door, the scenes, the calm on foot, the last photo
    $endingOut = Join-Path $playDir "play_ending_out.txt"
    $lastPhoto = Join-Path $playDir "last_photo.png"
    Remove-Item $logPath, $endingOut, $lastPhoto -ErrorAction SilentlyContinue
    $proc = Start-Process -FilePath $exe -ArgumentList "--story", "--save", "`"$seaSave`"", "--play", "`"$(Join-Path $root 'tests\play_ending.txt')`"", "`"$endingOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
    $endingSaid = if (Test-Path $endingOut) { [IO.File]::ReadAllText($endingOut) } else { "" }
    $endingLog = if (Test-Path $logPath) { [IO.File]::ReadAllText($logPath) } else { "" }
    $endingDay = if (Test-Path $seaSave) { [IO.File]::ReadAllText($seaSave) } else { "" }
    $missing = @()
    foreach ($want in @("finale", "finale 1"), @("ending", "ending 1"), @("calm", "ending 4"), @("photo", "ending 6"), @("title", "\| title"))
    {
        if ($endingSaid -notmatch "(?m)^\d+ $($want[0]) \|.*$($want[1])") { $missing += $want[0] }
    }
    if ($endingDay -notmatch "(?m)^flags = .*\bsora\b") { $missing += "sora" }
    if ($endingLog -notmatch "walked there in") { $missing += "the walk to the gallery" }
    if (-not (Test-Path $lastPhoto)) { $missing += "the last photo" }
    $endingErrs = [regex]::Matches($endingLog, "\[ERROR\]").Count
    $ok = ($missing.Count -eq 0) -and ($endingErrs -eq 0) -and ($proc.ExitCode -eq 0)
    $said = if ($missing.Count -eq 0) { "nothing" } else { $missing -join ", " }
    Add-Result "the finale and the ending, start to end" (Verdict $ok) ("missing: {0}; {1} error(s), exit code {2}" -f $said, $endingErrs, $proc.ExitCode)

    # The game from its title through the opening to the story (tests/play_opening.txt; docs/DESIGN.md 4, 5.1): a new game, the beats in
    # their order, the hand-over to the gallery, the pause, the title again and two chapters.
    $openingOut = Join-Path $playDir "play_opening_out.txt"
    $openingSave = Join-Path $playDir "opening_save.txt"
    Remove-Item $logPath, $openingOut, $openingSave -ErrorAction SilentlyContinue
    $proc = Start-Process -FilePath $exe -ArgumentList "--title", "--save", "`"$openingSave`"", "--play", "`"$(Join-Path $root 'tests\play_opening.txt')`"", "`"$openingOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
    $openingSaid = if (Test-Path $openingOut) { [IO.File]::ReadAllText($openingOut) } else { "" }
    $openingLog = if (Test-Path $logPath) { [IO.File]::ReadAllText($logPath) } else { "" }
    $wrong = @()
    foreach ($want in @("title", "\| title"), @("quay", "opening 1"), @("stage", "opening 2"), @("lintel", "opening 3"), @("house", "opening 4"), @("carried", "opening 4"), @("surge", "opening 5"), @("fallen", "opening 6"),
        @("paused", "\| pause"), @("title again", "\| title"), @("chapter", "moment night"), @("evening", "moment evening"), @("finale", "finale 1"))
    {
        if ($openingSaid -notmatch "(?m)^\d+ $($want[0]) \|.*$($want[1])") { $wrong += $want[0] }
    }
    foreach ($word in "the opening is over", "the tin box is open", "story: a new game, from the opening", "story: goes on from the save") { if ($openingLog -notmatch $word) { $wrong += $word } }
    if (Test-Path $openingSave) { $wrong += "a save before the first return" }
    $openingErrs = [regex]::Matches($openingLog, "\[ERROR\]").Count
    $ok = ($wrong.Count -eq 0) -and ($openingErrs -eq 0) -and ($proc.ExitCode -eq 0)
    $said = if ($wrong.Count -eq 0) { "nothing" } else { $wrong -join ", " }
    Add-Result "the title and the opening, played" (Verdict $ok) ("missing: {0}; {1} error(s), exit code {2}" -f $said, $openingErrs, $proc.ExitCode)

    # The mouse through the messages of the window (tests/play_mouse.txt): what holds it at each report
    $mouseOut = Join-Path $playDir "play_mouse_out.txt"
    Remove-Item $logPath, $mouseOut -ErrorAction SilentlyContinue
    $proc = Start-Process -FilePath $exe -ArgumentList "--story", "--start", "-36.95", "24.6", "2.85", "4.14", "-0.17", "--play", "`"$(Join-Path $root 'tests\play_mouse.txt')`"", "`"$mouseOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
    $mouseSaid = if (Test-Path $mouseOut) { [IO.File]::ReadAllText($mouseOut) } else { "" }
    $wrong = @()
    foreach ($label in "free", "let go") { if ($mouseSaid -notmatch "(?m)^\d+ $label \|.*click for mouse look") { $wrong += $label } }
    foreach ($label in "held", "closed", "still held") { if ($mouseSaid -notmatch "(?m)^\d+ $label \|" -or $mouseSaid -match "(?m)^\d+ $label \|.*(click for mouse look|\| map|\| notebook)") { $wrong += $label } }
    if ($mouseSaid -notmatch "(?m)^\d+ photos \|.*\| notebook") { $wrong += "photos" }
    if ($mouseSaid -notmatch "(?m)^\d+ map \|.*\| map \|") { $wrong += "map" }
    $ok = ($wrong.Count -eq 0) -and ($proc.ExitCode -eq 0)
    $said = if ($wrong.Count -eq 0) { "none" } else { $wrong -join ", " }
    Add-Result "the mouse, played" (Verdict $ok) ("reports that are wrong: {0}; exit code {1}" -f $said, $proc.ExitCode)

    # Shots of a played run (--shots with --play, main.cpp): every shot plays the script, whose close comes before the
    # shot's frame. The window is shared by the shots, so a close that shut it once left the second picture unwritten
    # (2026-12-17); both pictures must be written and OUT must hold the report of each shot.
    $shotsList = Join-Path $playDir "shots_play.txt"
    $shotsScript = Join-Path $playDir "shots_play_script.txt"
    $shotsOut = Join-Path $playDir "shots_play_out.txt"
    $shotPics = @((Join-Path $playDir "shots_play_1.png"), (Join-Path $playDir "shots_play_2.png"))
    [IO.File]::WriteAllText($shotsList, ("{0} A 60`n{1} A 60`n" -f $shotPics[0], $shotPics[1]))
    [IO.File]::WriteAllText($shotsScript, "30 report seen`n40 close`n")
    Remove-Item ($shotPics + $shotsOut) -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--shots", "`"$shotsList`"", "--play", "`"$shotsScript`"", "`"$shotsOut`"" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit))
    {
        $proc.Kill(); [void]$proc.WaitForExit(5000)
        Add-Result "shots of a played run" "FAIL" "the run did not end in 90 s; read logs\dual.log"
    }
    else
    {
        $written = @($shotPics | Where-Object { Test-Path $_ }).Count
        $reports = if (Test-Path $shotsOut) { @(Select-String -Path $shotsOut -Pattern "^\d+ seen \|").Count } else { 0 }
        # each shot has a device of its own, and each device waits once for its first Present (Device::WaitForFirstPresent)
        $waits = if (Test-Path $logPath) { @(Select-String -Path $logPath -Pattern "first Present done").Count } else { 0 }
        $ok = ($written -eq 2) -and ($reports -eq 2) -and ($waits -eq 2) -and ($proc.ExitCode -eq 0)
        Add-Result "shots of a played run" (Verdict $ok) ("{0} of 2 pictures written, {1} of 2 reports, {2} of 2 first Presents waited for, exit code {3}" -f $written, $reports, $waits, $proc.ExitCode)
    }

    # The live photos on a device of their own (--photo-test, render/PhotoTargets.h): two plain pictures graded and read back,
    # their mips included. It quits with 0 when every check holds and logs each one that fails.
    Remove-Item $logPath -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--photo-test" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit))
    {
        $proc.Kill(); [void]$proc.WaitForExit(5000)
        Add-Result "photo test (--photo-test)" "FAIL" "the run did not end in 60 s; read logs\dual.log"
    }
    else
    {
        $photoLine = if (Test-Path $logPath) { @(Select-String -Path $logPath -Pattern "photo test: black") | Select-Object -Last 1 } else { $null }
        $photoSays = if ($photoLine) { $photoLine.Line -replace '^.*photo test: ', '' } else { "no result in the log" }
        Add-Result "photo test (--photo-test)" (Verdict ($proc.ExitCode -eq 0)) ("{0}; exit code {1}" -f $photoSays, $proc.ExitCode)
    }

    # The pictures of the overlay (--overlay-test, render/Overlay.h): a page read back from two devices one after the other. It
    # quits with 0 when every check holds and logs each one that fails.
    Remove-Item $logPath -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--overlay-test" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit))
    {
        $proc.Kill(); [void]$proc.WaitForExit(5000)
        Add-Result "overlay test (--overlay-test)" "FAIL" "the run did not end in 60 s; read logs\dual.log"
    }
    else
    {
        $overlayLine = if (Test-Path $logPath) { @(Select-String -Path $logPath -Pattern "overlay test: \d+ draw") | Select-Object -Last 1 } else { $null }
        $overlaySays = if ($overlayLine) { $overlayLine.Line -replace '^.*overlay test: ', '' } else { "no result in the log" }
        Add-Result "overlay test (--overlay-test)" (Verdict ($proc.ExitCode -eq 0)) ("{0}; exit code {1}" -f $overlaySays, $proc.ExitCode)
    }

    # The sound (--sound-test, sound/Sound.h): every voice of data/sounds.tsv played in each moment with the master at 0,
    # so nothing is heard. It quits with 0 when every voice played samples at a volume above 0, and logs each one that did not.
    Remove-Item $logPath -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--sound-test" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit))
    {
        $proc.Kill(); [void]$proc.WaitForExit(5000)
        Add-Result "sound test (--sound-test)" "FAIL" "the run did not end in 60 s; read logs\dual.log"
    }
    else
    {
        $soundLine = if (Test-Path $logPath) { @(Select-String -Path $logPath -Pattern "sound test: \d+ of") | Select-Object -Last 1 } else { $null }
        $soundSays = if ($soundLine) { $soundLine.Line -replace '^.*sound test: ', '' } else { "no result in the log" }
        Add-Result "sound test (--sound-test)" (Verdict ($proc.ExitCode -eq 0)) ("{0}; exit code {1}" -f $soundSays, $proc.ExitCode)
    }

    # The report of a crash (--crash-test, core/CrashReport.h): the run writes to address 0 and must end with 0xC0000005, the
    # name of the function in the log's stack and a minidump beside the log.
    Remove-Item $logPath -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--crash-test" -WorkingDirectory $root -PassThru
    $null = $proc.Handle
    if (-not $proc.WaitForExit($playLimit))
    {
        $proc.Kill(); [void]$proc.WaitForExit(5000)
        Add-Result "crash report (--crash-test)" "FAIL" "the run did not end in 60 s; read logs\dual.log"
    }
    else
    {
        $dump = Join-Path $root ("logs\crash_{0}.dmp" -f $proc.Id)
        $dumped = (Test-Path $dump) -and ((Get-Item $dump).Length -gt 0)
        $named = (Test-Path $logPath) -and [bool](Select-String -Path $logPath -Pattern "\[Crash\]   at .*RunApp" -Quiet)
        $ok = $dumped -and $named -and ($proc.ExitCode -eq 0xC0000005 -or $proc.ExitCode -eq -1073741819)
        Add-Result "crash report (--crash-test)" (Verdict $ok) ("minidump written: {0}, the function named in the stack: {1}, exit code {2}" -f $dumped, $named, $proc.ExitCode)
        Remove-Item $dump -ErrorAction SilentlyContinue
    }
}

# ---- 4b. the map tool (tools/dlmap.py check): the island on paper, the harbour, the lint and the town file, about 10 s; -Quick only when the map changed
Write-Host "== 4b. map tool" -ForegroundColor Cyan
if ($Quick -and -not $mapChanged) { Add-Result "map tool" "SKIP" "-Quick: nothing in tools/dlmap.py, tools/map or the baked art changed" }
elseif (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "map tool" "SKIP" "python not found" }
else
{
    $mapOut = & python tools/dlmap.py check 2>&1 | ForEach-Object { "$_" }
    $mapCode = $LASTEXITCODE
    $mapOut | Where-Object { $_ -match '^\[|FAIL' } | ForEach-Object { Write-Host "   $_" }
    if ($mapCode -eq 0) { Add-Result "map tool" "OK" "dlmap check: the island on paper, the harbour, the lint and the town file passed" }
    else { Add-Result "map tool" "FAIL" "dlmap check failed (exit code $mapCode): run python tools/dlmap.py check" }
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

# the Python tests of the map: the art against the plan (tests/test_art.py: the ground that is drawn is the ground that is walked), the palette, the finds
if ($Quick) { Add-Result "map tests" "SKIP" "-Quick: about 90 s, run by the full check and by -Fast" }
elseif (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "map tests" "SKIP" "python not found" }
else
{
    $unitOut = & python -m unittest discover -s tools/map/tests 2>&1 | ForEach-Object { "$_" }
    $unitCode = $LASTEXITCODE
    $unitOut | Where-Object { $_ -match '^(FAIL|ERROR|Ran )|Error: ' } | ForEach-Object { Write-Host "   $_" }
    $ran = @($unitOut | Where-Object { $_ -match '^Ran \d+ test' }) | Select-Object -First 1
    if ($unitCode -eq 0) { Add-Result "map tests" "OK" "$ran, none failed" }
    else { Add-Result "map tests" "FAIL" "python -m unittest discover -s tools/map/tests (exit code $unitCode)" }
}

# ---- 5. repository safety: nothing that must not be uploaded
Write-Host "== 5. repository" -ForegroundColor Cyan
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
    Write-Host "== 6. commit" -ForegroundColor Cyan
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
$failed = @($results | Where-Object { $_.Status -eq "FAIL" }).Count
$warned = @($results | Where-Object { $_.Status -eq "WARN" }).Count
if ($failed -gt 0) { Write-Host ("{0} step(s) FAILED" -f $failed) -ForegroundColor Red; exit 1 }
if ($warned -gt 0) { Write-Host ("passed, with {0} warning(s)" -f $warned) -ForegroundColor Yellow; exit 0 }
Write-Host "all passed" -ForegroundColor Green
exit 0
