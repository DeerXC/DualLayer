"""check.py - everything that a machine can check, so that only the look and the feel are left for the eye. Started by tools/check.ps1, which names the options.

steps_of() below is the whole check as a list: each step is a program and the marks it must leave. tools/steps.py runs them and says how a step can end.
WHY Python and not PowerShell: steps that run beside each other, and a program ended with all that it started, need threads and calls of Windows that Windows
PowerShell 5.1 reaches only through C# in a string; the story's walk and the checks of the map are Python already; and a runner in Python is tested
without a build (tools/tests/test_check.py). Rejected too: a build tool with steps of its own (CMake, Ninja), one more program to install for 30 steps.

The game is played hidden (--play, src/app/Script.h): no window comes up and no key is pressed, so the computer can be used meanwhile. Not covered: that a key
counts only while the window is in front (GetForegroundWindow, read in TownSession::Run).
WHY two builds: the Debug one holds the debug layer and the asserts, and takes three times as long. It loads the town, the people and a photo, and makes every
GPU object twice; the story is walked by the Release one, once.
Skipped steps count at a milestone too: the same contents give the same answer. What no file of the repository shows, a new compiler or graphics driver, needs
-Again, which skips nothing.
"""
import argparse
import glob
import math
import os
import re
import subprocess
import sys
import time

import playthrough
import running
import steps
from running import QUIET, ROOT
from steps import BAD, FAILED, NOT_RUN, OK, SKIPPED, WARN, Mark, Result, Step, ends, folder_of, has, none, report, written

PYTHON = running.PYTHON
RUN_TESTS = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "tests/run_tests.ps1", "-Quiet"]
MAP_TESTS = "tools/map/tests"

# what a run of the game reads beside its exe; config/local.ini and the cooked people are not in git and count too
GAME_READS = ("shaders/**/*", "config/*", "data/**/*", "third_party/smaa/*", "build/skin/**/*", "build/cast/**/*")
MAP_READS = ("tools/dlmap.py", "tools/shots.py", "tools/map/**/*", "art/**/*", "data/**/*", "config/*", "shaders/**/*")
TEST_READS = ("src/**/*", "tests/**/*", "shaders/**/*", "config/*", "data/**/*", "third_party/**/*", "tools/map/**/*", "build/skin/**/*")
BUILD_READS = ("src/**/*", "tests/**/*", "shaders/**/*", "third_party/**/*")         # (tests/hlsl_shim.h compiles the shaders as C++)
# WHY one thread for the programs that only read the island: NumPy's library of matrices reserves 1.2 GB for its threads on 20 cores, and these programs multiply no
# large matrix. The town file is made with all of them: its last bits depend on their number, and so must the island that test_island.py builds to compare
ONE_THREAD = {"OPENBLAS_NUM_THREADS": "1"}
SKIN_READS = ("tools/skin/**/*", "tools/test_textures.py", "data/character/*", "data/motion/*", "data/stands.tsv")


# ---- what changed (-Quick, -Since)

RUNTIME = re.compile(r"^(src|shaders|config|data)/|^DualLayer\.vcxproj$|^tests/(play_|shots_)")
TOWN = re.compile(r"^tools/(dlmap\.py|map/)|^art/.*\.(glb|png)$")   # data/town.dlt is not in git: a change of it shows in what it is built from
# Whether the story must be walked: not when every changed file is one of these. Named are the paths that cannot reach a walk, so a new kind of
# file walks. WHY not all of tools: tools/map and the art make the town. The words of text_ja.tsv are shown and decide nothing.
NO_WALK = re.compile(r"^docs/|\.md$|^\.git|^data/text_ja\.tsv$|^src/render/Glyphs12\.h$|^tests/test_(?!route)[^/]*$|^tools/(art|font|film|tests|skin)/"
                     r"|^tools/(blender|perf|harbour|package)\.ps1$|^tools/film\.py$")


def git(*words):
    """The lines that git prints, None when it cannot answer."""
    try:
        done = subprocess.run(["git", "-c", "core.quotepath=off", *words], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60, **QUIET)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return [line for line in done.stdout.splitlines() if line] if done.returncode == 0 else None


def changed_since(name):
    """The files that differ from where this branch left the commit `name`, new ones too; None when git cannot say: a doubt skips nothing."""
    base = git("merge-base", name, "HEAD")
    changed = git("diff", "--name-only", "--no-renames", base[0], "--") if base else None
    new = git("ls-files", "--others", "--exclude-standard")
    return None if changed is None or new is None else changed + new


# ---- the programs

def find_tool(pattern):
    """The newest file that fits `pattern` in the newest Visual Studio, "" when there is none."""
    vswhere = os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft Visual Studio", "Installer", "vswhere.exe")
    found = []
    if os.path.isfile(vswhere):
        found = subprocess.run([vswhere, "-latest", "-prerelease", "-products", "*", "-find", pattern], capture_output=True, text=True, timeout=60, **QUIET).stdout.splitlines()
    found = found or glob.glob(os.path.join(r"C:\Program Files\Microsoft Visual Studio\18\Community", pattern), recursive=True)
    return max(found) if found else ""


def exe_of(build):
    return "build/x64/%s/DualLayer.exe" % build


# WHY its own marks for the two: an error of the debug layer is a wrong call of Direct3D, any other one is a word of the game
CLEAN = [none("no error in the log", "log", r"\[ERROR\](?! \[D3D11\])"), none("no error of the D3D11 debug layer", "log", r"\[ERROR\] \[D3D11\]")]


def game(name, build, words, marks, script="", **more):
    """A hidden run of the game with a log of its own (--log), so two of them can run beside each other."""
    folder = folder_of(name).relative_to(ROOT).as_posix()
    played = ["--play", script, folder + "/reports.txt"] if script else []
    step = dict(needs=("exe is current", "town file", "sounds"), lane="game", frames=True, memory=2.7, reads=(exe_of(build), *GAME_READS, *([script] if script else [])))
    return Step(name, [str(ROOT / exe_of(build)), *words, *played, "--log", folder + "/log.txt"], marks, **{**step, **more})


# ---- marks that are more than a pattern

STAND_Y = 2.60          # UNITS: m, the eye on the pier: 1.0 + 0.05 + 1.55 (tools/map/island/spec.py QUAY_Z, the spawn of tools/map/town, the eye of the body)
HARBOUR = "quay|pier|harbour office|boat sheds|slipway"     # the nearest place of the start is one of these


def body(left, label):
    """The eye in the report `label`, (x, y, z), or None."""
    found = re.search(r"(?m)^\d+ %s \|.*body (-?\d+\.\d) (-?\d+\.\d) (-?\d+\.\d)" % label, left.said)
    return found and tuple(float(v) for v in found.groups())


def on_the_pier(left):
    eye = body(left, "start")
    return "" if eye and abs(eye[1] - STAND_Y) < 0.25 else "the eye is at %s" % (eye,)


def walked_along(left):
    """W and D together for 0.8 s, about 3.4 m: the pier is 2.4 m wide with the sea on both sides, so the walk must stay on its axis."""
    a, b = body(left, "start"), body(left, "walked")
    if not a or not b:
        return "no place of the body in the reports"
    ahead = math.hypot(b[0] - a[0], b[2] - a[2])
    return "" if ahead > 1.8 and abs(b[1] - STAND_Y) < 0.25 else "%.1f m walked, the eye at %.2f m" % (ahead, b[1])


def dumped(left):
    """The minidump of a crash, looked at and taken away."""
    dump = ROOT / "logs" / ("crash_%d.dmp" % left.run.pid)
    size = running.size_of(dump)
    dump.unlink(missing_ok=True)
    return "" if size > 0 else "no " + dump.name


def built_now(build):
    """WHY: a rebuild that left the old exe once let the game's run test the version before (2026-11-21). UNITS: 2 s, the dates of some file systems."""
    def test(left):
        exe = ROOT / exe_of(build)
        return "" if exe.is_file() and exe.stat().st_mtime > left.run.at - 2 else "the exe is an old one"
    return Mark("writes the exe", test)


# ---- steps without a program

def build_tools(msbuild, cl):
    missing = [name for name, path in (("cl", cl), ("msbuild", msbuild)) if not path]
    return Result(FAILED, "not found: %s (Visual Studio with C++, docs/BUILD.md)" % ", ".join(missing)) if missing else Result(OK, "cl and msbuild found")


def exe_is_current(builds, incremental):
    """The exes are those of the sources: else an old program would be tested. The shaders are not compared: the game compiles them when it starts."""
    exes = [ROOT / exe_of(build) for build in ("Debug", "Release")]
    if not all(exe.is_file() for exe in exes):
        return Result(FAILED, "no Debug or no Release build: run without -SkipBuild")
    if all(steps.is_green(step) for step in builds):
        return Result(OK, "built from these sources")
    if incremental:
        return Result(OK, "-Quick: the changed files were touched and built")
    newest = max((p for p in (ROOT / "src").rglob("*") if p.suffix in (".cpp", ".h")), key=lambda p: p.stat().st_mtime)
    if newest.stat().st_mtime > min(exe.stat().st_mtime for exe in exes):
        return Result(FAILED, newest.name + " is newer than the exe: build it (without -SkipBuild / -Fast)")
    return Result(OK, "newer than every source")


FORBIDDEN = re.compile(r"^(build|logs|\.vs|x64|Debug|Release)/|\.(exe|pdb|obj|ilk|zip|dll)$|^config/local\.ini$|^tools/(apply|fix|docs|add)_[^/]*\.ps1$", re.I)


def repository():
    """Nothing that must not be uploaded: the files that `git add -A` would take."""
    if not (ROOT / ".git").exists():
        return Result(SKIPPED, "not a git repository")
    files, changed = git("ls-files", "--cached", "--others", "--exclude-standard"), git("status", "--porcelain")
    if files is None or changed is None:
        return Result(NOT_RUN, "git gives no answer")
    bad = [f for f in files if FORBIDDEN.search(f)]
    big = [f for f in files if running.size_of(ROOT / f) > 50 * 2 ** 20]
    result = Result(OK, "%d files would be uploaded, none of them forbidden or over 50 MB; the hooks are set" % len(files))
    if bad:
        result = Result(FAILED, "%d file(s) that must not be uploaded (build output, logs, private files, local config, one-time scripts): %s" % (len(bad), ", ".join(bad[:8])))
    elif big:
        result = Result(FAILED, "over 50 MB: " + ", ".join(big))
    elif not git("config", "--global", "core.hooksPath"):
        result = Result(WARN, "core.hooksPath is not set: the pre-commit, commit-msg and pre-push checks would not run")
    result.lines = ["%d changed path(s)" % len(changed), *changed[:30]] if changed else []
    return result


# ---- the list

UNITTEST = [ends(), has("runs a test", "out", r"^Ran [1-9]\d* test"), has("says OK", "out", r"^OK")]


def steps_of(a, changed, msbuild, cl):
    """The whole check with the options `a`; `changed` are the changed files of -Quick and -Since, None when every file counts as changed.
    The order is that of the table, and who comes first begins first."""
    def touched(pattern):
        return changed is None or any(pattern.search(f) for f in changed)

    no_build = "-SkipBuild" if a.skip_build else ""
    no_game = "-SkipSmoke" if a.skip_smoke else ""
    no_map = ""
    if a.quick and not touched(TOWN):
        no_map = "-Quick: nothing in tools/dlmap.py, tools/map or the baked art changed"
        if not touched(RUNTIME):
            no_game = no_game or "-Quick: nothing in src, shaders, config, data, the map, its art or the played runs changed"
    no_story = no_game
    if not no_game and changed is not None and all(NO_WALK.search(f) for f in changed):
        no_story = "no changed file reaches the story: documents, tests, tools or the shown words alone"

    def build(name):
        # WHY a rebuild: an unzipped file can carry an old date; msbuild then keeps the old object, and the runs test the version before. For the same reason only
        # a rebuild is ever skipped as unchanged. The files beside the exe are copied by the step after it: a build that copies them would have to wait for the town
        target = "Build" if a.fast or a.quick else "Rebuild"
        whole = target == "Rebuild"
        return Step("build " + name, [msbuild or "msbuild", "DualLayer.vcxproj", "/m", "/nr:false", "/nologo", "/v:minimal", "/t:" + target, "/p:Configuration=" + name, "/p:Platform=x64", "/p:PostBuildEventUseInBuild=false"],
                    [ends(), none("no error", "out", ": error "), none("no warning", "out", ": warning ", warns=True)] + [built_now(name)] * whole,
                    needs=("build tools",), memory=4.0 if name == "Debug" else 5.0, skip=no_build, always=not whole, strict=True,
                    reads=("src/**/*", "third_party/**/*", "DualLayer.vcxproj"), makes=(exe_of(name),))

    def beside(name):
        """The shaders, the config and the data copied beside the exe, for a start from the Explorer; no run of this check looks there."""
        return Step("beside the exe, " + name, [msbuild or "msbuild", "DualLayer.vcxproj", "/nr:false", "/nologo", "/v:minimal", "/t:PostBuildEvent", "/p:Configuration=" + name, "/p:Platform=x64"],
                    [ends()], needs=("build " + name, "town file", "sounds"), skip=no_build)

    builds = [build("Debug"), build("Release")]
    # WHY every file by its name on the disk: the build is skipped as unchanged only while all of them are there as it made them
    test_exes = tuple("build/tests/%s.exe" % p.stem for p in sorted((ROOT / "tests").glob("test_*.cpp")))
    photo = ["--story", "--start", "-2.5", "58.4", "11.3", "2.68", "-0.66", "--save"]
    in_photo = [report("raised", r"moment night \| camera raised N1 matched"), report("noon", "props noon.*moment noon"), report("night", "props night.*moment night")]
    photo_save = (folder_of("photo, Debug") / "save.txt").relative_to(ROOT).as_posix()

    def island(name, words, marks, memory=1.0, env=ONE_THREAD):
        """A check of the map. WHY each one a step: one after the other they take over 5 minutes. They need the town file for the island that is kept with it
        (tools/map/kept.py), too: without it each would build its own. UNITS: 600 s of standing still, on a computer busy with compilers."""
        # needs the sounds only as they lie in data, which it reads
        return Step(name, [PYTHON, "-W", "ignore::ResourceWarning", *words], marks, needs=("town file", "sounds"), memory=memory, env=env, still=600, skip=no_map, reads=MAP_READS)

    def paper(name, tables, **more):
        return island("map check: " + name, ["tools/dlmap.py", "check", name],
                      [ends(), none("no row fails", "out", r"^\[FAIL\]|FAIL \("), has("tells its tables", "out", r"^\[OK +\] (%s) " % "|".join(tables), len(tables))], **more)

    whole_check = [
        Step("build tools", do=lambda: build_tools(msbuild, cl)),
        # made again when the map changed. WHY before all others: a test of an old town passes for the wrong reason
        Step("town file", [PYTHON, "tools/dlmap.py", "build", "--if-stale"], [ends()], memory=2.5, first=True),
        Step("sounds", [PYTHON, "tools/sound/make.py", "--if-missing"], [ends()], memory=1.6),      # computed, not in git; four minutes for all of them, in a new copy and after a change of the recipes
        *builds,
        # WHY built in a step of its own: the compiler needs no town, and the story's walk needs only the program of the route test, so neither waits
        Step("logic tests, built", RUN_TESTS + ["-BuildOnly"] + ["-Changed"] * a.quick,
             [ends(), has("says that all are built", "out", r"^all \d+ test\(s\) (built|passed)"), none("no build fails", "out", "the build failed|: FAILED|: TOO SLOW|missing source|no row in the table"),
              none("no compiler warning", "out", r"warning C\d+", warns=True)],
             needs=("build tools",), memory=3.0, always=a.quick, reads=BUILD_READS, makes=test_exes),
        # run_tests.ps1 ends a test that hangs or finds no end
        Step("logic tests", RUN_TESTS + ["-Built"] + ["-Changed"] * a.quick,
             [ends(), has("says that all passed", "out", r"^all \d+ test\(s\) passed"), none("no test fails", "out", "not built|: FAILED|: TOO SLOW|missing source|no row in the table|FAIL line")],
             needs=("logic tests, built", "town file", "sounds"), memory=1.5, always=a.quick, reads=TEST_READS + test_exes),
        *[beside(name) for name in ("Debug", "Release")],
        Step("exe is current", do=lambda: exe_is_current(builds, a.quick and not a.skip_build), needs=("build Debug", "build Release")),
        # her walks go along the ways of the map as it is now, found by the program of the route test. -Quick builds only the tests that the changes reach
        Step("way finder", RUN_TESTS + ["-Only", "route", "-BuildOnly"], [ends(), has("says that it is built", "out", r"^all 1 test\(s\) built")], needs=("logic tests, built",),
             skip=no_story if a.quick else "the logic tests are built with it"),

        # playthrough.py watches its own runs and tells each part. WHY the count: a script that ends early must not pass by saying little. WHY three times
        # the usual time to stand still: it stops a run after one, and must be there to say how far the run came. WHY the log of the game: where the Python
        # is that of the Microsoft Store, the game runs outside the job of this step, so its processor time is not seen, and a slow right run looked like a hang
        Step("the story, walked", [PYTHON, "tools/playthrough.py"],
             [ends(), none("no part fails", "out", r"^\[FAIL\]|TOO SLOW"), has("every part is told", "out", r"^\[OK\]", len(playthrough.PARTS) + 1 + len(playthrough.SIDE))],
             needs=("exe is current", "logic tests, built", "way finder", "town file", "sounds"), memory=5.5, still=3 * running.STILL, limit=3 * running.LIMIT, skip=no_story,
             grows=("build/check/playthrough/log.txt",),
             reads=(exe_of("Release"), *GAME_READS, "tools/playthrough.py", "tests/play_*", "tests/way*", "tests/test_route.cpp", "tests/*.h")),

        game("start on the pier", "Debug", ["--reset-key"], [
            ends(), *CLEAN,
            report("start", "NVIDIA", "the NVIDIA adapter", warns=True),
            report("start", "props evening", "begins in the evening", warns=True),
            Mark("stands on the pier", on_the_pier),
            report("start", HARBOUR, "the harbour is the place"),
            report("start", r"\| walk", "walking is the default"),
            report("start", "holding nothing", "empty hands"),
            report("start", "knows 0", "an empty notebook"),
            report("start", "light full", "shadows, lamps and shoulder are drawn"),
            Mark("W+D walks along the pier", walked_along),
            report("fly", r"\| fly", "F -> fly"),
            report("walk", r"\| walk", "F -> walk"),
            report("map open", r"\| map", "M -> map opens"),
            report("map closed", r"^(?!.*\| map)", "M -> map closes"),
            report("resized", "1000 x 700", "resize"),
            report("noclip", "noclip", "N -> noclip"),
            report("collide", "collide", "N -> collide"),
            has("F9 -> device made again", "log", r"\] recovered \("),
            report("after F9", "props", "draws after F9"),
            has("ends normally", "log", r"\[Main\] shutdown"),
            none("no fall on the pier", "log", "fell: back at"),
            none("no warning in the log", "log", r"\[WARN \]", warns=True),
            has("the debug layer is on", "log", "debug layer ON", warns=True),
            has("the shadow map is made", "log", r"shadow maps: \d+ of \d+ x \d+ x \d+", warns=True),
            none("no run without shadows", "log", "could not be made .*no shadows", warns=True)], "tests/play_pier.txt", lane="the longest game"),
        # WHY a set start: a change of the walk or of the gallery's rail does not move the aim; tests/test_walk.cpp holds the spot and the story's own start
        game("photo, Debug", "Debug", [*photo, photo_save], [
            ends(), *CLEAN,
            report("shut", "^(?!.*camera raised)", "no camera before the box is open"),
            has("E opens the tin box", "log", "the tin box is open"),
            has("begins a new game", "log", "story: a new game"),
            *in_photo, written("save.txt")], "tests/play_photo.txt", makes=(photo_save,)),
        # the Release build goes on from the save of a game that has the evening behind it: the one the Debug build wrote would play it again, from its beginning
        game("photo, Release", "Release", [*photo, (folder_of("photo, Release") / "save.txt").relative_to(ROOT).as_posix()], [
            ends(), *CLEAN, has("goes on from the save", "log", "story: goes on from the save"), *in_photo], "tests/play_photo.txt", brings="data/chapters/first_thread.txt"),
        # a composite of the two moments reaches the screen (DrawRipple logs its first one)
        game("ripple (--moment night)", "Release", ["--moment", "night"], [
            ends(), *CLEAN, report("start", "props night", "ends in the storm night"), has("a composite is drawn", "log", "ripple drawn: the first composite")], "tests/play_ripple.txt"),
        # through the messages of the window: what holds the mouse at each report
        game("mouse", "Release", ["--story", "--start", "-36.95", "24.6", "2.85", "4.14", "-0.17"], [
            ends(), *CLEAN,
            *[report(label, "click for mouse look") for label in ("free", "let go")],
            *[report(label, r"^(?!.*(click for mouse look|\| map|\| notebook))") for label in ("held", "closed", "still held")],
            report("photos", r"\| notebook"), report("map", r"\| map \|")], "tests/play_mouse.txt"),
        # WHY two: the shots share the window, and a close that shut it once left the second picture unwritten (2026-12-17). Each shot has a device of its
        # own, and each device waits once for its first Present (Device::WaitForFirstPresent)
        game("shots of a played run", "Release", ["--shots", "tests/shots_two.txt"], [
            ends(), *CLEAN, written("1.png"), written("2.png"),
            has("a report of each", "said", r"^\d+ seen \|", 2, 2), has("each waits for its first Present", "log", "first Present done", 2, 2)], "tests/play_shots.txt"),
        # three tests that the game holds itself (render/PhotoTargets.h, render/Overlay.h, sound/Sound.h): exit code 0 when every check holds
        game("photo test", "Debug", ["--photo-test"], [ends(), *CLEAN, has("tells what it read", "log", "photo test: black")]),
        # it asks for one picture that is not there, on purpose
        game("overlay test", "Debug", ["--overlay-test"], [
            ends(), none("no error in the log", "log", r"\[ERROR\](?!.*no_such_picture)"), has("tells what it drew", "log", r"overlay test: \d+ draw")]),
        game("sound test", "Debug", ["--sound-test"], [ends(), *CLEAN, has("tells what it played", "log", r"sound test: \d+ of")]),
        # writes to address 0 (core/CrashReport.h); not CLEAN, as its log must hold the errors of the crash
        game("crash report", "Debug", ["--crash-test"], [
            ends(0xC0000005), has("names the function in the stack", "log", r"\[Crash\]   at .*RunApp"), Mark("writes a minidump", dumped)]),

        paper("sense", ["sense"], memory=2.0),
        paper("island", ["island"]),
        paper("plan", ["slice plan"]),
        paper("files", ["lint", "town file"]),
        # WHY every file by its name on the disk: a list kept here would miss the next one
        *[island("map test: " + p.stem[len("test_"):], ["-m", "unittest", "discover", "-s", MAP_TESTS, "-p", p.name], UNITTEST,
                 **(dict(memory=2.0, env={}) if p.stem == "test_island" else {})) for p in sorted((ROOT / MAP_TESTS).glob("test_*.py"))],
        Step("glyphs", [PYTHON, "tools/font/bake.py", "--check"], [ends()]),            # the baked letters against the words they are baked from
        Step("tool tests", [PYTHON, "-m", "unittest", "discover", "-s", "tools/tests"], UNITTEST, memory=1.0),
        Step("skin tests", [PYTHON, "-m", "unittest", "discover", "-s", "tools/skin/tests"], UNITTEST, memory=1.0, env=ONE_THREAD, still=600, reads=SKIN_READS),
        Step("repository", do=repository),
    ]
    for step in whole_check:
        step.skip = step.skip or (no_game if step.frames else "")
    return whole_check


# ---- commit and push, only on request and only when everything passed

SUBJECT = re.compile(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._-]+\))?: \S.*[^.]$")


def git_step(seconds, words):
    """git with a time limit. WHY: a hook or an alias that waits for input once left the script silent for ever."""
    out = steps.CHECK / "git.txt"
    print("   git %s   (at most %d s)" % (" ".join(words), seconds), flush=True)
    run = running.watched(["git", *words], out, still=seconds, limit=seconds)
    print(running.text_of(out).rstrip(), flush=True)
    if run.stopped:
        return Result(FAILED, "no answer in %d s: it was stopped; 'git %s' by hand shows what it waits for" % (seconds, words[0]), run.seconds)
    return Result(FAILED, "exit code %d: read the lines above" % run.code, run.seconds) if run.code else Result(OK, "passed", run.seconds)


def may_commit(rows):
    """Whether every step passed on the files as they are now."""
    return not any(result.state in BAD or result.saved for result in rows.values())


def commit(message, push):
    """The rows of the commit, by name."""
    if not SUBJECT.match(message) or len(message) > 72:
        return {"commit message": Result(FAILED, "not 'type(scope): subject' within 72 characters, without a final period: " + message)}
    rows = {}
    for seconds, words in [(60, ["add", "-A"]), (90, ["audit"]), (120, ["commit", "-m", message])] + [(180, ["push"])] * push:
        rows["git " + words[0]] = git_step(seconds, words)
        if rows["git " + words[0]].state != OK:
            break
    return rows


# ---- the whole

def say(name, result):
    """One row, as soon as it is known."""
    mark = "[%s]" % result.state
    if sys.stdout.isatty():
        mark = "\033[%dm%s\033[0m" % (31 if result.state in BAD else 32 if result.state == OK else 33, mark)
    print("%s %s  %s" % (mark, name, result.detail), flush=True)
    for line in result.lines:
        print("     " + line, flush=True)


def table(rows, began):
    """Every row with its seconds, when it ran and the memory that it held, and the sum; the exit code of the check."""
    seconds = time.monotonic() - began
    print("\n== result")
    for name, result in rows.items():
        ran = "%4.0f to %4.0f s %4.1f GB" % (result.began - began, result.began - began + result.seconds, result.memory) if result.began else ""
        print("%-8s %5.0f s  %-24s %-24s %s" % (result.state, result.seconds, ran, name, result.detail))
    print("%14.0f s  of work in %.0f s by the clock (%.1f min)" % (sum(r.seconds for r in rows.values()), seconds, seconds / 60))
    bad = [name for name, result in rows.items() if result.state in BAD]
    warned = sum(result.state == WARN for result in rows.values())
    print("%d step(s) did not pass: %s" % (len(bad), ", ".join(bad)) if bad else "passed, with %d warning(s)" % warned if warned else "all passed")
    return 1 if bad else 0


def touch(files):
    """WHY: an unzipped file can carry an old date, and an incremental build would keep the old object. Git does not look at dates."""
    for path in [ROOT / f for f in files or () if RUNTIME.search(f)]:
        if path.is_file():
            os.utime(path)


def main():
    p = argparse.ArgumentParser(description="everything that a machine can check (tools/check.ps1)")
    for flag in ("--quick", "--fast", "--skip-build", "--skip-smoke", "--again", "--push"):
        p.add_argument(flag, action="store_true")
    for word in ("--only", "--since", "--commit"):
        p.add_argument(word, default="")
    a = p.parse_args()
    if a.only and a.commit:
        raise SystemExit("check: -Commit takes the whole check or -Quick, never the few steps of -Only")
    began = time.monotonic()
    sys.stdout.reconfigure(errors="replace")        # a console that cannot show a letter of a name must not end the check
    only = [word.strip().lower() for word in a.only.split(",") if word.strip()]
    parts = [part.name for part in playthrough.PARTS + playthrough.SIDE]
    if only and all(word in parts for word in only):
        return subprocess.run([PYTHON, "tools/playthrough.py", "--only", ",".join(only)], cwd=ROOT).returncode

    msbuild, cl = find_tool(r"MSBuild\**\Bin\MSBuild.exe"), find_tool(r"VC\Tools\MSVC\**\bin\Hostx64\x64\cl.exe")
    changed = changed_since(a.since or "HEAD") if a.quick or a.since else None
    todo = steps_of(a, changed, msbuild, cl)
    if only:
        todo = [step for step in todo if any(step.name.lower().startswith(word) for word in only)]
        if not todo:
            raise SystemExit("check: -Only takes parts of the story (%s) or how the names of steps begin" % ", ".join(parts))
    if a.quick and not a.skip_build:
        touch(changed)
    steps.CHECK.mkdir(parents=True, exist_ok=True)
    rows = steps.run_all(todo, a.again or bool(only), lambda step, result: say(step.name, result))
    if a.commit:
        for name, result in (commit(a.commit, a.push) if may_commit(rows) else {"commit": Result(NOT_RUN, "a step did not pass, or a file was saved meanwhile")}).items():
            rows[name] = result
            say(name, result)
    return table(rows, began)


if __name__ == "__main__":
    sys.exit(main())
