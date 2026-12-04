# Run once from the project root BEFORE copying this package over the project:
# these files of the old harbour are replaced by tools/map/island/ and tools/map/town_export.py.
$old = @("tools\map\harbour.py", "tools\map\harbour_check.py", "tools\map\island_paper.py", "tools\map\island_spec.py", "tools\map\render3d.py", "tools\map\checks.py")
foreach ($f in $old) { if (Test-Path $f) { Remove-Item $f; Write-Host "removed $f" } }
