"""_apply.py - one in-place edit (dl-update runs it once on the repository and does not copy it in). Idempotent.
tools/check.ps1, step 4, row "Space jumps (Q-17)": the pass range was written for the old jump (1.7 .. 2.3 m, "2.0 by default"). It reads `jump_height` from config/default.ini now
and holds the peak to that value within 0.2 m (1.5 m when the key is not there), so that a change of the jump does not need a change of this script."""
import pathlib
import re
import sys

repo = pathlib.Path(sys.argv[1])
warnings = []


def edit_bytes(name, fn):
    path = repo / name
    if not path.is_file():
        warnings.append("%s is not there" % name)
        return
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw[3:].decode("utf-8") if bom else raw.decode("utf-8")
    new = fn(text)
    if new != text:
        path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + new.encode("utf-8"))
        print("edited %s" % name)


OLD = re.compile(r'(?P<ind>[ \t]*)Add-Result "Space jumps \(Q-17\)" \(Verdict \(\(\$peak -gt 1\.7\) -and \(\$peak -lt 2\.3\)\)\)\s*\("the feet rose \{0:N2\} m \(2\.0 by default\)" -f \$peak\)')


def check_ps1(t):
    if "$jumpWanted" in t:
        return t
    m = OLD.search(t)
    if not m:
        warnings.append("tools/check.ps1: the line of the row `Space jumps (Q-17)` was not found (the old pass range 1.7 .. 2.3 m)")
        return t
    nl = "\r\n" if "\r\n" in t else "\n"
    i = m.group("ind")
    lines = [
        '$jumpWanted = 1.5   # the jump_height of config/default.ini (1.5 m when the key is not found)',
        '$iniFile = Join-Path (Split-Path $PSScriptRoot -Parent) "config\\default.ini"',
        'if (Test-Path $iniFile)',
        '{',
        '    $iniJump = Select-String -Path $iniFile -Pattern \'^\\s*jump_height\\s*=\\s*([0-9.]+)\' | Select-Object -First 1',
        '    if ($iniJump) { $jumpWanted = [double]::Parse($iniJump.Matches[0].Groups[1].Value, [System.Globalization.CultureInfo]::InvariantCulture) }',
        '}',
        'Add-Result "Space jumps (Q-17)" (Verdict (($peak -gt ($jumpWanted - 0.2)) -and ($peak -lt ($jumpWanted + 0.2)))) ("the feet rose {0:N2} m ({1:N2} wanted: jump_height of the config)" -f $peak, $jumpWanted)',
    ]
    return t[:m.start()] + nl.join(i + l for l in lines) + t[m.end():]


FIXED = "- Fixed (check.ps1): the row `Space jumps (Q-17)` held the peak of the jump to 1.7 .. 2.3 m, the old jump; it reads `jump_height` from `config/default.ini` now and takes 0.2 m either way. The first real run measured 1.50 m (the design's jump) on the quay."


def changelog(t):
    if "row `Space jumps (Q-17)`" in t:
        return t
    lines = t.split("\n")
    for k, l in enumerate(lines):
        if l.startswith("- Fixed (the first MSVC run of the new body)"):
            lines.insert(k + 1, FIXED)
            return "\n".join(lines)
    warnings.append("CHANGELOG.md: the line 'Fixed (the first MSVC run of the new body)' was not found (v10 not applied?)")
    return t


edit_bytes("tools/check.ps1", check_ps1)
edit_bytes("CHANGELOG.md", changelog)
for w in warnings:
    print("WARNING:", w)
print("_apply.py: done (%d warning(s))" % len(warnings))
