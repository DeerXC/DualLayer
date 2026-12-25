# check.ps1 - one command for everything that a machine can check, so that only the look and the feel are left for the eye.
#   .\tools\check.ps1                                   the whole check, changes nothing
#   .\tools\check.ps1 -Quick                            the daily check: only the tests that the changes can reach, incremental builds,
#                                                       no game run when nothing in src, shaders, config, data, the map or its art changed
#   .\tools\check.ps1 -Since origin/main                the whole check of a branch that left origin/main: the story is not walked when no file that
#                                                       changed since then can reach it (documents, tests, tools, the shown words)
#   .\tools\check.ps1 -Only aerial                      one part of the story alone, with the exe that is there (tools/playthrough.py names them)
#   .\tools\check.ps1 -Only "map,glyphs"                the steps whose names begin so, whatever else they need
#   .\tools\check.ps1 -Again                            skip nothing: a step whose files have not changed since it passed is skipped otherwise.
#                                                       Needed after an update of Visual Studio or of the graphics driver
#   .\tools\check.ps1 -Fast                             build incrementally instead of a full rebuild
#   .\tools\check.ps1 -SkipBuild, -SkipSmoke            no build; no run of the game
#   .\tools\check.ps1 -Commit "feat(stage): ..."        ... and, only if everything passed: git add, git audit, git commit
#   .\tools\check.ps1 -Commit "feat(stage): ..." -Push  ... and git push
# -Quick and -Commit go together, -Only and -Commit do not. The whole check (no -Quick) comes before a milestone tag and after a change of src/scene; the hosted runner
# runs every logic test at each push. No window comes up: the computer can be used meanwhile.
# The steps are the list in tools/check.py, which says why it is Python; this file only hands the options over. Run it from any PowerShell in any folder.
# Output:  a line as each step ends, then a table with the seconds of each and their sum; the exit code is 0 only when nothing failed.
param(
    [switch]$Quick,
    [switch]$Fast,
    [switch]$SkipBuild,
    [switch]$SkipSmoke,
    [switch]$Again,
    [string[]]$Only = @(),        # WHY a list: PowerShell makes one of -Only a,b
    [string]$Since = "",
    [string]$Commit = "",
    [switch]$Push
)

if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Write-Host "python not found: the check and the map tool need it (docs/BUILD.md, Requirements)" -ForegroundColor Red; exit 1 }
# WHY here: Windows PowerShell 5.1 loses a double quote on its way to a program
if ($Commit.Contains('"')) { Write-Host "-Commit: no double quote in the message" -ForegroundColor Red; exit 1 }

$words = @()
if ($Quick) { $words += "--quick" }
if ($Fast) { $words += "--fast" }
if ($SkipBuild) { $words += "--skip-build" }
if ($SkipSmoke) { $words += "--skip-smoke" }
if ($Again) { $words += "--again" }
if ($Push) { $words += "--push" }
if ($Only) { $words += "--only=$($Only -join ",")" }
if ($Since) { $words += "--since=$Since" }
if ($Commit) { $words += "--commit=$Commit" }
& python (Join-Path $PSScriptRoot "check.py") $words
exit $LASTEXITCODE
