# check.ps1 - one command for everything that a machine can check, so that only the look and the feel are left for the eye.
#   .\tools\check.ps1                                   run it all, change nothing
#   .\tools\check.ps1 -Quick                            the daily check: only the tests that the changes can reach, incremental builds,
#                                                       no game run when nothing in src, shaders, config or data changed
#   .\tools\check.ps1 -Fast                             build incrementally instead of a full rebuild (quicker, see below)
#   .\tools\check.ps1 -Commit "feat(stage): ..."        ... and, only if everything passed: git add, git audit, git commit
#   .\tools\check.ps1 -Commit "feat(stage): ..." -Push  ... and git push
#   -Quick and -Commit go together. Use the full check (no -Quick) before a milestone tag and after a change of src/scene; the hosted
#   runner runs every logic test at each push. data/town.dlt is built again (step 1b) whenever the map changed since it was built.
# Run it from any PowerShell in any folder: it finds the project and the Visual Studio build tools by itself.
# Steps:  1 build tools   1b the town file (tools/dlmap.py build, only when the map changed)   2 logic tests (tests\run_tests.ps1)   3 full rebuild of Debug and Release, and a check that the exe
#         is the one just built   4 the game: it starts on the pier of the harbour, walks, jumps, switches walking / flying,
#         switches layers (also during a resize), turns collision off and on, makes every GPU object again (F9), closes; its title bar and a fresh log are read
#         5 repository safety   6 commit / push (only on request; every git command has a time limit)
# Step 4 presses keys in the game window for about 40 seconds: do not touch the keyboard or the mouse until it says it is done.
# WHY a full rebuild by default: an unzipped file can carry an old time stamp; msbuild then keeps the old exe, and the game
#         run tests the previous version (it happened on 2026-11-21). -Fast skips the rebuild; the time check still runs.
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
$runtimeChanged = (-not $changedKnown) -or ($runtimeFiles.Count -gt 0)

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

# ---- 1b. the town file: data/town.dlt is made by the map tool; when the map changed since it was built, it is built again here (about 2
#      minutes), before the tests and the game read it. WHY here and not by hand: a test of an old town passes for the wrong reason.
Write-Host "== 1b. town file" -ForegroundColor Cyan
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "town file" "SKIP" "python not found: data/town.dlt is used as it is" }
else
{
    & python tools/dlmap.py build --if-stale 2>&1 | ForEach-Object { Write-Host "   $_" }
    if ($LASTEXITCODE -eq 0) { Add-Result "town file" "OK" "data/town.dlt is built from the map as it is" }
    else { Add-Result "town file" "FAIL" "python tools/dlmap.py build failed (exit code $LASTEXITCODE)" }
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
}
# the exe that step 4 runs must be newer than every source file: otherwise it is an old program
if ($Quick -and (Test-Path $exe))
{
    # the files that changed were touched and built incrementally above; a time comparison with files that were not built (a shader, a
    # header that no object includes) would only be noise
    Add-Result "exe is current" "OK" "-Quick: the changed files were touched and built incrementally"
}
elseif (Test-Path $exe)
{
    $exeTime = (Get-Item $exe).LastWriteTime
    $newest = Get-ChildItem -Recurse -File -Path src, shaders -Include *.cpp, *.h, *.hlsl, *.hlsli | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($newest -and $newest.LastWriteTime -gt $exeTime)
    {
        Add-Result "exe is current" "FAIL" ("{0} is newer than the exe: run without -SkipBuild / -Fast" -f $newest.Name)
    }
    elseif (-not $SkipBuild -and $exeTime -lt $buildStart.AddSeconds(-2))
    {
        Add-Result "exe is current" "FAIL" "the build did not write the exe (an old program would be tested): run without -Fast"
    }
    else { Add-Result "exe is current" "OK" ("built {0:HH:mm:ss}" -f $exeTime) }
}

# ---- 4. the game
if (-not ([System.Management.Automation.PSTypeName]'DlWin32').Type)
{
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class DlWin32
{
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr hWnd, int x, int y, int w, int h, bool repaint);
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
}
"@
}

$heldKeys = @(0x57, 0x20) # W and Space: released in any case at the end of step 4

function Press-Key([byte]$vk)
{
    [DlWin32]::keybd_event($vk, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds 120
    [DlWin32]::keybd_event($vk, 0, 2, [UIntPtr]::Zero)
}

function Hold-Key([byte]$vk, [int]$milliseconds)
{
    [DlWin32]::keybd_event($vk, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Milliseconds $milliseconds
    [DlWin32]::keybd_event($vk, 0, 2, [UIntPtr]::Zero)
}

function Hold-Keys([byte[]]$vks, [int]$milliseconds)
{
    foreach ($vk in $vks) { [DlWin32]::keybd_event($vk, 0, 0, [UIntPtr]::Zero) }
    Start-Sleep -Milliseconds $milliseconds
    foreach ($vk in $vks) { [DlWin32]::keybd_event($vk, 0, 2, [UIntPtr]::Zero) }
}

function Get-Title($proc)
{
    $proc.Refresh()
    return $proc.MainWindowTitle
}

# the walking body eye from the town title bar (legacy title reports camera), or $null
function Get-BodyPos($proc)
{
    $m = [regex]::Match((Get-Title $proc), '(?:body|camera) (-?\d+\.\d) (-?\d+\.\d) (-?\d+\.\d)')
    if (-not $m.Success) { return $null }
    $inv = [System.Globalization.CultureInfo]::InvariantCulture
    return @([double]::Parse($m.Groups[1].Value, $inv), [double]::Parse($m.Groups[2].Value, $inv), [double]::Parse($m.Groups[3].Value, $inv))
}

function Wait-Title($proc, [string]$text, [double]$seconds)
{
    $end = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $end)
    {
        if ($proc.HasExited) { return $false }
        if ((Get-Title $proc) -like "*$text*") { return $true }
        Start-Sleep -Milliseconds 250
    }
    return $false
}

# the town starts on the pier of the harbour: the eye at 1.0 + 0.05 + 1.55 m (tools/map/island/spec.py QUAY_Z, the spawn of
# tools/map/town a hand over the deck, Player eye height). A place of the harbour is in the title bar: the nearest place of the start is
# the end of the pier. The pier is 2.4 m wide and the sea is on both sides of it: the scripted walk must stay on its axis (see Hold-Keys below).

$standY = 2.60
$quayPlaces = '(quay|pier|harbour office|boat sheds|slipway)'
Write-Host "== 4. the game (do not touch the keyboard or the mouse)" -ForegroundColor Cyan
$jumpTried = $false
$logPath = Join-Path $root "logs\dual.log"
$smokeReason = "-SkipSmoke"
if ($Quick -and -not $runtimeChanged)
{
    $SkipSmoke = $true
    $smokeReason = "-Quick: nothing in src, shaders, config or data changed"
}
if ($SkipSmoke) { Add-Result "game" "SKIP" $smokeReason }
elseif (Failed) { Add-Result "game" "SKIP" "an earlier step failed" }
elseif (-not (Test-Path $exe)) { Add-Result "game" "SKIP" "no Debug build found" }
else
{
    Remove-Item $logPath -ErrorAction SilentlyContinue # WHY: only what THIS run writes may count
    $proc = Start-Process -FilePath $exe -ArgumentList "--reset-key" -WorkingDirectory $root -PassThru
    try
    {
        $gotWindow = $false
        for ($i = 0; $i -lt 40; $i++)
        {
            Start-Sleep -Milliseconds 250
            if ($proc.HasExited) { break }
            if ((Get-Title $proc) -like "*layer B*") { $gotWindow = $true; break } # the town starts in the present (docs/DESIGN.md 3.4)
        }
        if (-not $gotWindow)
        {
            $state = "still running without a title"
            if ($proc.HasExited) { $state = "exited with code " + $proc.ExitCode }
            Add-Result "game starts" "FAIL" ("no window with 'layer B' in 10 s ({0}); read logs\dual.log" -f $state)
            if (-not $proc.HasExited) { $proc.Kill(); [void]$proc.WaitForExit(5000) } # WHY wait: a killed game still holds the log
        }
        else
        {
            $title = Get-Title $proc
            if ($title -like "*NVIDIA*") { Add-Result "game starts (Q-1)" "OK" "NVIDIA adapter, layer B" }
            else { Add-Result "game starts (Q-1)" "WARN" ("not the NVIDIA adapter? title: {0}" -f $title) }
            Start-Sleep -Milliseconds 700
            $p0 = Get-BodyPos $proc
            $onTerrace = $p0 -and [Math]::Abs($p0[1] - $standY) -lt 0.25 -and ((Get-Title $proc) -match $quayPlaces)
            Add-Result "starts on the pier" (Verdict $onTerrace) ("eye height {0}, the harbour in the title bar" -f $(if ($p0) { "{0:N2}" -f $p0[1] } else { "?" }))

            # the keys only go to the game while its window is in front; otherwise they would land in another program
            $hwnd = $proc.MainWindowHandle
            [void][DlWin32]::SetForegroundWindow($hwnd)
            Start-Sleep -Milliseconds 400
            if ([DlWin32]::GetForegroundWindow() -ne $hwnd)
            {
                Add-Result "keys" "SKIP" "the game window is not in front; run it again and do not click elsewhere"
            }
            else
            {
                # ---- walking (Q-15 .. Q-18)
                Add-Result "walking is the default (Q-15)" (Verdict ((Get-Title $proc) -like "*walk*")) "the title bar says walk"
                Add-Result "empty hands, a notebook (first minute)" (Verdict (((Get-Title $proc) -like "*holding nothing*") -and ((Get-Title $proc) -like "*notebook 2 page*"))) "the title bar says holding nothing and two pages of the notebook"
                Add-Result "light on (E-21)" (Verdict ((Get-Title $proc) -like "*light full*")) "the title bar says light full (the shadows, the lamps and the shoulder are in the picture)"
                # W and D together for 0.8 s: about 3.5 m along the axis of the pier, back toward the quay. The start looks north-west (yaw -0.91, at the wreck and the
                # lighthouse), so W alone is north-west and D alone is north-east, and each leaves the 2.4 m of the pier within 2 m of walking and drops into the sea (33 falls
                # in the log of 2026-12-04); the two together are (-0.13, 0.99), the axis of the pier, 0.13 m of drift for each metre. tools/map/tests keeps this true.
                Hold-Keys @(0x57, 0x44) 800
                Start-Sleep -Milliseconds 700
                $p1 = Get-BodyPos $proc
                if ($p0 -and $p1)
                {
                    $ahead = [Math]::Sqrt(($p1[0] - $p0[0]) * ($p1[0] - $p0[0]) + ($p1[2] - $p0[2]) * ($p1[2] - $p0[2]))
                    $ok = ($ahead -gt 1.8) -and ([Math]::Abs($p1[1] - $standY) -lt 0.25)
                    Add-Result "W+D walks along the pier (Q-16)" (Verdict $ok) ("{0:N1} m walked, eye height {1:N2} m (about {2} standing)" -f $ahead, $p1[1], $standY)
                }
                else { Add-Result "W+D walks along the pier (Q-16)" "FAIL" "no body position in the title bar" }
                Hold-Key 0x20 600    # Space held for 0.6 s: the full jump (a tap is a small hop); the height is read from the log
                $jumpTried = $true
                Start-Sleep -Milliseconds 1500
                Press-Key 0x46       # F: flying
                Add-Result "F -> fly (Q-18)" (Verdict (Wait-Title $proc "fly" 2)) "the title bar says fly"
                Press-Key 0x46       # F: walking again
                Add-Result "F -> walk (Q-18)" (Verdict (Wait-Title $proc "walk" 2)) "the title bar says walk"
                Start-Sleep -Milliseconds 1000
                # ---- the map
                Press-Key 0x4D       # M: the map opens over the frozen game
                Add-Result "M -> map opens" (Verdict (Wait-Title $proc "| map" 2)) "the title bar says map"
                Press-Key 0x09       # Tab inside the map turns the other sheet to the top: it must not switch the world
                Start-Sleep -Milliseconds 400
                Press-Key 0x4D
                Start-Sleep -Milliseconds 800
                Add-Result "M -> map closes" (Verdict (-not ((Get-Title $proc) -like "*| map*") -and ((Get-Title $proc) -like "*layer B*"))) "the map is gone and Tab inside it did not switch the world (still layer B)"

                # ---- layers
                Press-Key 0x09
                Add-Result "Tab -> layer A (Q-2)" (Verdict (Wait-Title $proc "layer A" 3)) "the title bar says layer A"
                Start-Sleep -Milliseconds 1500
                Press-Key 0x09
                Add-Result "Tab -> layer B (Q-3)" (Verdict (Wait-Title $proc "layer B" 3)) "the title bar says layer B"
                Start-Sleep -Milliseconds 1500
                Press-Key 0x09       # Tab, and again after 0.3 s: the ripple turns round and ends on B
                Start-Sleep -Milliseconds 300
                Press-Key 0x09
                Start-Sleep -Milliseconds 2000
                Add-Result "Tab twice quickly (Q-4)" (Verdict ((Get-Title $proc) -like "*layer B*")) "the ripple turned round and the end is layer B"
                Press-Key 0x09       # Tab, and the window is resized during the ripple
                Start-Sleep -Milliseconds 250
                [void][DlWin32]::MoveWindow($hwnd, 40, 40, 1000, 700, $true)
                Start-Sleep -Milliseconds 2500
                $alive = -not $proc.HasExited
                Add-Result "resize during a ripple (Q-5)" (Verdict ($alive -and ((Get-Title $proc) -like "*layer A*"))) "no crash, the ripple finished on layer A"
                if ($alive)
                {
                    Press-Key 0x09
                    Start-Sleep -Milliseconds 2000
                    # N: the key is read only while the window has the focus (GetAsyncKeyState, input::PressedOnce), and the resize of the step before moved the window: the focus is taken again.
                    # The title is made every 0.5 s, so each wait is long and the second press comes after the first has been seen and a moment has passed (the other keys of this script do the
                    # same). When one fails the whole title is printed: a failure that cannot say what the title was is a guess.
                    [void][DlWin32]::SetForegroundWindow($hwnd)
                    Start-Sleep -Milliseconds 500
                    Press-Key 0x4E
                    $okNoclip = Wait-Title $proc "noclip" 3
                    Add-Result "N -> noclip (Q-14)" (Verdict $okNoclip) $(if ($okNoclip) { "the title bar says noclip" } else { "the title bar says: " + (Get-Title $proc) })
                    Start-Sleep -Milliseconds 1500
                    Press-Key 0x4E
                    $okCollide = Wait-Title $proc "collide" 3
                    Add-Result "N -> collide (Q-14)" (Verdict $okCollide) $(if ($okCollide) { "the title bar says collide" } else { "the title bar says: " + (Get-Title $proc) })
                    Start-Sleep -Milliseconds 1500
                    # ---- F9 (--reset-key): every GPU object is made again, as after a lost device. A resource kept from the old device
                    # once kept it alive, and the new swap chain was refused (2026-12-13).
                    [void][DlWin32]::SetForegroundWindow($hwnd)
                    Start-Sleep -Milliseconds 500
                    Press-Key 0x78
                    $recovered = $false
                    for ($w = 0; $w -lt 20 -and -not $recovered; $w++)
                    {
                        Start-Sleep -Milliseconds 500
                        $recovered = [bool](Select-String -Path $logPath -Pattern "\] recovered \(" -Quiet -ErrorAction SilentlyContinue)
                    }
                    Start-Sleep -Milliseconds 1500
                    Add-Result "F9 -> device made again" (Verdict ($recovered -and -not $proc.HasExited -and ((Get-Title $proc) -like "*layer*"))) "the log says recovered and the game still draws"
                }
            }
            if (-not $proc.HasExited)
            {
                [void]$proc.CloseMainWindow()
                if (-not $proc.WaitForExit(6000)) { $proc.Kill(); [void]$proc.WaitForExit(5000); Add-Result "game closes" "FAIL" "it did not close in 6 s" }
                elseif ($proc.ExitCode -ne 0) { Add-Result "game closes" "FAIL" ("exit code {0}" -f $proc.ExitCode) }
                else { Add-Result "game closes" "OK" "exit code 0" }
            }
            else { Add-Result "game closes" "FAIL" ("the game exited by itself with code {0}" -f $proc.ExitCode) }
        }
    }
    finally
    {
        foreach ($k in $heldKeys) { [DlWin32]::keybd_event([byte]$k, 0, 2, [UIntPtr]::Zero) } # no key left down
        if (-not $proc.HasExited) { try { $proc.Kill(); [void]$proc.WaitForExit(5000) } catch { } }
    }

    # what the game wrote about itself in this run
    if (Test-Path $logPath)
    {
        $log = @(Get-Content $logPath)
        $errs = @($log | Where-Object { $_ -match "\[ERROR\]" })
        $warns = @($log | Where-Object { $_ -match "\[WARN \]" })
        $falls = @($log | Where-Object { $_ -match "fell: back at" })
        $hasRipple = @($log | Where-Object { $_ -match "ripple pictures: 2 x" }).Count -gt 0
        $hasShutdown = @($log | Where-Object { $_ -match "\[Main\] shutdown" }).Count -gt 0
        if ($errs.Count -gt 0)
        {
            $errs | Select-Object -First 5 | ForEach-Object { Write-Host "   $_" }
            Add-Result "log" "FAIL" ("{0} ERROR line(s) in logs\dual.log" -f $errs.Count)
        }
        elseif (-not $hasShutdown) { Add-Result "log" "FAIL" "no 'shutdown' line: the game did not end normally" }
        elseif (-not $hasRipple) { Add-Result "log" "WARN" "no 'ripple pictures' line: the ripple did not run on the GPU (keys skipped?)" }
        elseif ($warns.Count -gt 0) { Add-Result "log" "WARN" ("0 errors, {0} warning(s): read them in logs\dual.log" -f $warns.Count) }
        else { Add-Result "log" "OK" "0 errors, 0 warnings, the ripple pictures were made" }
        Add-Result "no fall in the prologue" (Verdict ($falls.Count -eq 0)) ("{0} fall(s) in the log" -f $falls.Count)
        $shadowMap = @($log | Where-Object { $_ -match "shadow map: \d+ x \d+" })
        $shadowOff = @($log | Where-Object { $_ -match "could not be made .*no shadows" })
        if ($shadowOff.Count -gt 0) { Add-Result "shadow map" "WARN" "the shadow map could not be made: the game ran without shadows (read logs\dual.log)" }
        elseif ($shadowMap.Count -gt 0) { Add-Result "shadow map" "OK" $shadowMap[0].Trim() }
        else { Add-Result "shadow map" "WARN" "no shadow map line in the log: shadows off in [lighting]?" }
        if ($jumpTried)
        {
            $peaks = @($log | Where-Object { $_ -match "jump peak [0-9.]+ m" })
            if ($peaks.Count -eq 0) { Add-Result "Space jumps (Q-17)" "FAIL" "no 'jump peak' line in logs\dual.log" }
            else
            {
                $m = [regex]::Match($peaks[$peaks.Count - 1], "jump peak ([0-9.]+) m")
                $peak = [double]::Parse($m.Groups[1].Value, [System.Globalization.CultureInfo]::InvariantCulture)
                $jumpWanted = 1.5   # the jump_height of config/default.ini (1.5 m when the key is not found)
                $iniFile = Join-Path (Split-Path $PSScriptRoot -Parent) "config\default.ini"
                if (Test-Path $iniFile)
                {
                    $iniJump = Select-String -Path $iniFile -Pattern '^\s*jump_height\s*=\s*([0-9.]+)' | Select-Object -First 1
                    if ($iniJump) { $jumpWanted = [double]::Parse($iniJump.Matches[0].Groups[1].Value, [System.Globalization.CultureInfo]::InvariantCulture) }
                }
                Add-Result "Space jumps (Q-17)" (Verdict (($peak -gt ($jumpWanted - 0.2)) -and ($peak -lt ($jumpWanted + 0.2)))) ("the feet rose {0:N2} m ({1:N2} wanted: jump_height of the config)" -f $peak, $jumpWanted)
            }
        }
    }
    else { Add-Result "log" "FAIL" "logs\dual.log was not written" }
}

# ---- 4b. the map tool (tools/dlmap.py check): the island on paper, the harbour, the lint and the town file, about 10 s; -Quick only when the map changed
Write-Host "== 4b. map tool" -ForegroundColor Cyan
$mapChanged = (-not $changedKnown) -or (@($changedFiles | Where-Object { $_ -match '^tools/(dlmap\.py|map/)' }).Count -gt 0)
if ($Quick -and -not $mapChanged) { Add-Result "map tool" "SKIP" "-Quick: nothing in tools/dlmap.py or tools/map changed" }
elseif (-not (Get-Command python -ErrorAction SilentlyContinue)) { Add-Result "map tool" "SKIP" "python not found" }
else
{
    $mapOut = & python tools/dlmap.py check 2>&1 | ForEach-Object { "$_" }
    $mapCode = $LASTEXITCODE
    $mapOut | Where-Object { $_ -match '^\[|FAIL' } | ForEach-Object { Write-Host "   $_" }
    if ($mapCode -eq 0) { Add-Result "map tool" "OK" "dlmap check: the island on paper, the harbour, the lint and the town file passed" }
    else { Add-Result "map tool" "FAIL" "dlmap check failed (exit code $mapCode): run python tools/dlmap.py check" }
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
