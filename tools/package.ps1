# package.ps1 - the game as a folder that starts on another computer without the repository.
#   .\tools\package.ps1                 build Release, make build\package\DualLayer and play it from another folder
#   .\tools\package.ps1 -SkipBuild      with the Release exe as it is
#   .\tools\package.ps1 -Zip            also build\package\DualLayer.zip
# What:  the exe, config, shaders, the tables and pictures of data that the game reads, the town file and the cooked character. The last
#        two are made on this computer and are not in git.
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
    [switch]$Zip
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$out = Join-Path $root "build\package\DualLayer"
$exe = Join-Path $root "build\x64\Release\DualLayer.exe"

if (-not $SkipBuild)
{
    $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
    $msbuild = & $vswhere -latest -requires Microsoft.Component.MSBuild -find "MSBuild\**\Bin\MSBuild.exe" | Select-Object -First 1
    if (-not $msbuild) { Write-Host "[FAIL] no MSBuild found"; exit 1 }
    & $msbuild (Join-Path $root "DualLayer.vcxproj") /m /nologo /v:q /p:Configuration=Release /p:Platform=x64
    if ($LASTEXITCODE -ne 0) { Write-Host "[FAIL] the build"; exit 1 }
}
foreach ($made in $exe, (Join-Path $root "data\town.dlt"), (Join-Path $root "data\town_ao.png"), (Join-Path $root "build\skin\player.dls"), (Join-Path $root "build\skin\player.dla"))
{
    if (-not (Test-Path $made)) { Write-Host "[FAIL] $made is not there: docs/BUILD.md says how it is made"; exit 1 }
}

# WHY the pictures are read out of the model: it names each one by its path, and the cook chooses the names. A pattern of
# names here leaves the pictures of another cook behind, and the character is drawn without them.
$model = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes((Join-Path $root "build\skin\player.dls")))
$pictures = @([regex]::Matches($model, "build/skin/[\w\-]+\.png") | ForEach-Object { $_.Value } | Sort-Object -Unique)
$lost = @($pictures | Where-Object { -not (Test-Path (Join-Path $root $_)) })
if ($pictures.Count -eq 0 -or $lost.Count -gt 0) { Write-Host "[FAIL] player.dls names $($pictures.Count) picture(s), not there: $lost"; exit 1 }

if (Test-Path $out) { Remove-Item $out -Recurse -Force } # only this script writes there
[void](New-Item -ItemType Directory -Path $out, (Join-Path $out "build\skin") -Force)
Copy-Item $exe $out
Copy-Item (Join-Path $root "shaders") $out -Recurse
Copy-Item (Join-Path $root "data") $out -Recurse
[void](New-Item -ItemType Directory -Path (Join-Path $out "config"), (Join-Path $out "third_party\smaa"), (Join-Path $out "third_party\shinonome") -Force)
Copy-Item (Join-Path $root "third_party\smaa\SMAA.hlsl"), (Join-Path $root "third_party\smaa\LICENSE.txt") (Join-Path $out "third_party\smaa")
Copy-Item (Join-Path $root "third_party\shinonome\LICENSE.txt") (Join-Path $out "third_party\shinonome") # the letters are inside the exe
$compiler = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\Redist\D3D\x64\d3dcompiler_47.dll"
if (Test-Path $compiler) { Copy-Item $compiler $out }
else { Write-Host "[WARN] $compiler is not there: the first start on another computer compiles the shaders again" }
Copy-Item (Join-Path $root "config\default.ini") (Join-Path $out "config") # local.ini is this computer's own
foreach ($file in @("build\skin\player.dls", "build\skin\player.dla") + $pictures) { Copy-Item (Join-Path $root $file) (Join-Path $out "build\skin") }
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
$ok = ($errors.Count -eq 0) -and ($proc.ExitCode -eq 0) -and ($said -match "(?m)^\d+ title \|.*\| title") -and ($said -match "(?m)^\d+ quay \|.*opening 1") -and ($said -match "(?m)^\d+ evening \|.*moment evening")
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
