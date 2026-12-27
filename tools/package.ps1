# package.ps1 - the game as a folder that starts on another computer without the repository.
#   .\tools\package.ps1                 build Release, make build\package\DualLayer and play it from another folder
#   .\tools\package.ps1 -SkipBuild      with the Release exe as it is
#   .\tools\package.ps1 -Zip            also build\package\DualLayer.zip
#   .\tools\package.ps1 -Name new       build\package\new in its place: the folder before it stays, someone may be playing from it
#   .\tools\package.ps1 -Trial build/skin/student   that figure of the traveller beside the usual one, and play_student.bat that starts with it
# What:  the exe, config, shaders, the tables and pictures of data that the game reads, the town file, the sounds and the cooked character. The
#        last three are made on this computer and are not in git.
# Shaders: compiled by the test below and packed with the game, so that the first start there does not wait about 20 s for them.
#        WHY the compiler's DLL is packed too: its version is part of the key of a compiled shader (src/render/ShaderCache.h), and the
#        one of another Windows would compile them all again. It is the DLL that the Windows SDK gives for this use.
# Needs there: Windows 10 or 11 of 64 bits and a graphics card with Direct3D 11. The C++ runtime is inside the exe (/MT).
# WHY a list of what is left out and not of what goes in: a table added to data is in the next package by itself; the test
#        below plays the package and any file it misses is an error in its log.
# Test:  the packed exe is started with another folder as the current one and plays tests/play_package.txt: the title, a new game, the
#        pause, the finale's chapter up to its photo. The log must hold no error.
param(
    [switch]$SkipBuild,
    [switch]$Zip,
    [string]$Name = "DualLayer",
    [string]$Trial = ""
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $PSScriptRoot "quiet.ps1")
if ($Name -notmatch "^[\w\-]+$") { Write-Host "[FAIL] -Name is the name of a folder"; exit 1 }
$out = Join-Path $root "build\package\$Name"
$exe = Join-Path $root "build\x64\Release\DualLayer.exe"

if (-not $SkipBuild)
{
    $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
    $msbuild = & $vswhere -latest -prerelease -products * -requires Microsoft.Component.MSBuild -find "MSBuild\**\Bin\MSBuild.exe" | Select-Object -First 1
    if (-not $msbuild) { Write-Host "[FAIL] no MSBuild found"; exit 1 }
    & $msbuild (Join-Path $root "DualLayer.vcxproj") /m /nologo /v:q /p:Configuration=Release /p:Platform=x64
    if ($LASTEXITCODE -ne 0) { Write-Host "[FAIL] the build"; exit 1 }
}
foreach ($made in $exe, (Join-Path $root "data\town.dlt"), (Join-Path $root "data\town_ao.dds"), (Join-Path $root "data\doors.tsv"), (Join-Path $root "build\skin\player.dls"), (Join-Path $root "build\skin\player.dla"))
{
    if (-not (Test-Path $made)) { Write-Host "[FAIL] $made is not there: docs/BUILD.md says how it is made"; exit 1 }
}
# the sounds are computed on this computer and are not in git; without one the game only warns, so the package asks for all of them
& python (Join-Path $root "tools\sound\make.py") --if-missing
if ($LASTEXITCODE -ne 0) { Write-Host "[FAIL] the sounds are not made: python tools/sound/make.py"; exit 1 }

# the models that are cooked: the player's, and of the table of the people those of all, or of none (they are drawn as placeholders then)
$cast = @(Get-Content (Join-Path $root "data\cast.tsv") -Encoding UTF8 | Where-Object { $_ -match "^[^#].*\t(build/\w+/\w+)\.dls" } | ForEach-Object { $Matches[1] })
$traveller = (Select-String -Path (Join-Path $root "config\default.ini") -Pattern "^skin = (build/\w+/\w+)\.dls").Matches[0].Groups[1].Value # [player] skin
$own = @(@($traveller, $Trial) | Where-Object { $_ })
$absent = @($own | Where-Object { -not (Test-Path (Join-Path $root "$_.dls")) })
if ($absent.Count -gt 0) { Write-Host "[FAIL] not cooked: $absent"; exit 1 }
# WHY some and not all is a fault: the one left out is a placeholder, or goes in other clothes, and the game played below runs without a word
$others = @($cast | Sort-Object -Unique | Where-Object { $own -notcontains $_ })
$there = @($others | Where-Object { Test-Path (Join-Path $root "$_.dls") })
$short = @($others | ForEach-Object { "$_.dls", "$_.dla" } | Where-Object { -not (Test-Path (Join-Path $root $_)) })
if ($there.Count -gt 0 -and $short.Count -gt 0) { Write-Host "[FAIL] some of the people are cooked and these are not: $short"; exit 1 }
$models = @($own + $cast | Sort-Object -Unique | Where-Object { Test-Path (Join-Path $root "$_.dls") })
# WHY the pictures are read out of a model: it names each one by its path, and the cook chooses the names. A pattern of
# names here leaves the pictures of another cook behind, and the character is drawn without them.
$cooked = @()
foreach ($model in $models)
{
    $text = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes((Join-Path $root "$model.dls")))
    $pictures = @([regex]::Matches($text, "build/[\w\-/]+\.png") | ForEach-Object { $_.Value })
    if ($pictures.Count -eq 0 -and $own -contains $model) { Write-Host "[FAIL] $model.dls names no picture"; exit 1 }
    $cooked += @("$model.dls") + $pictures
    # the pictures without the camera's shade, which the game finds by their names (src/render/SkinModel.h BarePath)
    $cooked += @($pictures | ForEach-Object { $_ -replace "\.png$", "_bare.png" } | Where-Object { Test-Path (Join-Path $root $_) })
    # its clips, and those it has with another one (src/app/Cast.cpp)
    $cooked += @("$model.dla", "$($model)_scenes.dla") | Where-Object { Test-Path (Join-Path $root $_) }
}
$cooked = @($cooked | Sort-Object -Unique)
$lost = @($cooked | Where-Object { -not (Test-Path (Join-Path $root $_)) })
if ($lost.Count -gt 0) { Write-Host "[FAIL] the models name what is not there: $lost"; exit 1 }

if (Test-Path $out) { Remove-Item $out -Recurse -Force } # only this script writes there
[void](New-Item -ItemType Directory -Path $out, (Join-Path $out "build\skin") -Force)
Copy-Item $exe $out
Copy-Item (Join-Path $root "shaders") $out -Recurse
Copy-Item (Join-Path $root "data") $out -Recurse
[void](New-Item -ItemType Directory -Path (Join-Path $out "config"), (Join-Path $out "third_party\smaa"), (Join-Path $out "third_party\shinonome") -Force)
Copy-Item (Join-Path $root "third_party\smaa\SMAA.hlsl"), (Join-Path $root "third_party\smaa\LICENSE.txt") (Join-Path $out "third_party\smaa")
Copy-Item (Join-Path $root "third_party\shinonome\LICENSE.txt") (Join-Path $out "third_party\shinonome") # the letters are inside the exe
if (Test-Path (Join-Path $root "data\font.png")) # the smooth letters are of another font, whose licence asks to go with them
{
    [void](New-Item -ItemType Directory -Path (Join-Path $out "third_party\zenmarugothic") -Force)
    Copy-Item (Join-Path $root "third_party\zenmarugothic\OFL.txt") (Join-Path $out "third_party\zenmarugothic") -ErrorAction Stop
}
$compiler = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\Redist\D3D\x64\d3dcompiler_47.dll"
if (Test-Path $compiler) { Copy-Item $compiler $out }
else { Write-Host "[WARN] $compiler is not there: the first start on another computer compiles the shaders again" }
Copy-Item (Join-Path $root "config\default.ini") (Join-Path $out "config") # local.ini is this computer's own
if ($Trial)
{
    $starts = Join-Path $out "play_$(Split-Path -Leaf $Trial).bat"
    [IO.File]::WriteAllText($starts, "@start `"`" `"%~dp0DualLayer.exe`" --player-skin $Trial.dls`r`n", [Text.Encoding]::ASCII)
}
foreach ($file in $cooked)
{
    [void](New-Item -ItemType Directory -Path (Split-Path -Parent (Join-Path $out $file)) -Force)
    Copy-Item (Join-Path $root $file) (Join-Path $out $file)
}
# for the tools and the tests alone
foreach ($left in "data\test", "data\character", "data\motion\player.toml", "data\slice.csv", "data\town.source")
{
    $path = Join-Path $out $left
    if (Test-Path $path) { Remove-Item $path -Recurse -Force }
}

$saves = Join-Path $root "build\package\test"
if (Test-Path $saves) { Remove-Item $saves -Recurse -Force }
[void](New-Item -ItemType Directory -Path $saves -Force)
$report = Join-Path $saves "out.txt"
$proc = Start-Process -FilePath (Join-Path $out "DualLayer.exe") -WorkingDirectory $env:SystemRoot -PassThru -ArgumentList "--title", "--save", "`"$saves\save.txt`"", "--play", "`"$(Join-Path $root 'tests\play_package.txt')`"", "`"$report`""
$null = $proc.Handle
if (-not $proc.WaitForExit(180000)) { $proc.Kill(); [void]$proc.WaitForExit(5000) }
$log = Join-Path $out "logs\dual.log"
$logText = if (Test-Path $log) { [IO.File]::ReadAllText($log) } else { "[ERROR] no log: the game did not start" }
$said = if (Test-Path $report) { [IO.File]::ReadAllText($report) } else { "" }
$errors = [regex]::Matches($logText, "(?m)^.*\[ERROR\].*$")
$errors | Select-Object -First 5 | ForEach-Object { Write-Host $_.Value }
$ok = ($errors.Count -eq 0) -and ($proc.ExitCode -eq 0) -and ($said -match "(?m)^\d+ title \|.*\| title") -and ($said -match "(?m)^\d+ gallery \|.*moment night") -and ($said -match "(?m)^\d+ evening \|.*moment evening")
Remove-Item (Join-Path $out "logs") -Recurse -Force -ErrorAction SilentlyContinue
$files = Get-ChildItem $out -Recurse -File
Write-Host ("{0}  {1}: {2} files, {3:N0} MB" -f $(if ($ok) { "[OK]" } else { "[FAIL]" }), $out, $files.Count, (($files | Measure-Object Length -Sum).Sum / 1MB))
if (-not $ok) { exit 1 }
if ($Zip)
{
    $archive = "$out.zip"
    if (Test-Path $archive) { Remove-Item $archive }
    for ($try = 1; ; ++$try)
    {
        try { Compress-Archive -Path $out -DestinationPath $archive -Force; break }
        catch
        {
            if ($try -eq 5) { Write-Host "[FAIL] the archive: $_"; exit 1 }
            Start-Sleep -Seconds 3 # WHY: the exe that just ran is still held for a moment, by Windows or a virus scanner
        }
    }
    Write-Host ("[OK]  {0}: {1:N0} MB" -f $archive, ((Get-Item $archive).Length / 1MB))
}
