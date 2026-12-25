"""playthrough.py - the whole game played once, from the title to the title again, in one run of the Release exe (docs/BUILD.md, by hand before a milestone).

    python tools/playthrough.py                  # the run and what it reached
    python tools/playthrough.py --pictures 180   # and a picture every 180 frames and before each key, laid out as sheets

The steps are those of the played runs of tools/check.ps1 (PARTS), put one after another on one clock. The check starts each part from a save, and may
write into it what a part before did not teach: only a run through all of them, on a save of its own, shows whether the game can be finished.
The run is hidden and takes about 2.5 minutes, 4 with pictures. Everything is written to build/check/playthrough/.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / "build" / "x64" / "Release" / "DualLayer.exe"
ROUTE = ROOT / "build" / "tests" / "test_route.exe"
WAYS = ROOT / "build" / "check"             # where the scripts look for the ways of tests/ways.tsv
OUT = WAYS / "playthrough"

GALLERY = "-2.14 58.4 11.34 2.705 -0.3"     # where a game that goes on from a save starts: feet, yaw, pitch
# script of tests/, its first and last frame that belong to the story, None: up to its close (after 11070 the opening's tries the menus; the aerial's
# opens the tin box again before 500, as it starts without the opening), and where she is put first, None: where the part before left her
PARTS = [("play_opening", 60, 11070, None), ("play_aerial", 500, None, None), ("play_sea_watch", 300, None, GALLERY), ("play_stair", 290, None, None),
         ("play_family", 290, None, None), ("play_ending", 290, None, None)]
FLAGS = ["aerial", "sea_watch", "stair", "sora"]                     # the threads the save must hold at the end (src/scene/Day.h)
REPORTS = [("finale", "finale 1"), ("ending", "ending 1"), ("calm", "ending 4"), ("photo", "ending 6")]
GAP = 120                                   # frames between two parts: a put settles
BEFORE_KEY = 3                              # frames before a key: the picture of what the player sees when it is pressed


def rows(path):
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]


def chained(every):
    """[(frame, step)] of all the parts on one clock, with a picture every `every` frames (0: none)."""
    steps, at = [], 0
    for name, first, last, start in PARTS:
        if start:
            steps.append((at + 10, "put " + start))
        shift = at + GAP - first
        for line in rows(ROOT / "tests" / (name + ".txt")):
            frame, step = line.split(" ", 1)
            if step != "close" and first <= int(frame) and (last is None or int(frame) <= last):
                steps.append((int(frame) + shift, step))
        at = steps[-1][0]
    end = at + GAP
    if every:
        frames = set(range(every, end, every)) | {f - BEFORE_KEY for f, step in steps if step.startswith("tap")}
        steps += [(f, "picture build/check/playthrough/%05d.png" % f) for f in frames]
    steps.append((end, "close"))
    return sorted(steps, key=lambda s: s[0])


def sheets(steps):
    """Six pictures a sheet, each under its frame, its time and the key that is pressed next."""
    keys = {f - BEFORE_KEY: step[4:] for f, step in steps if step.startswith("tap")}
    pictures = sorted(OUT.glob("[0-9]*.png"))
    for i in range(0, len(pictures), 6):
        page = Image.new("RGB", (1600, 3 * 470))
        draw = ImageDraw.Draw(page)
        for k, path in enumerate(pictures[i:i + 6]):
            frame, x, y = int(path.stem), (k % 2) * 800, (k // 2) * 470
            key = "   next key: " + keys[frame] if frame in keys else ""
            draw.text((x + 4, y + 4), "%d   %d:%02d%s" % (frame, frame // 3600, frame // 60 % 60, key), fill="white")
            page.paste(Image.open(path).convert("RGB").resize((796, 448), Image.LANCZOS), (x, y + 20))
        page.save(OUT / ("sheet_%02d.jpg" % (i // 6)), quality=90)
    return (len(pictures) + 5) // 6


def missing(log, said, save):
    """What the run did not reach."""
    flags = re.search(r"(?m)^flags =(.*)$", save)
    held = flags.group(1).split() if flags else []
    out = ["the flag " + f for f in FLAGS if f not in held]
    out += ["the report " + label for label, state in REPORTS if not re.search(r"(?m)^\d+ %s \|.*%s" % (label, state), said)]
    # WHY the last report alone: the opening's first one says `title` too
    if not said.strip().splitlines()[-1:] or "| title" not in said.strip().splitlines()[-1]:
        out.append("the title at the end")
    return out + ["no error: " + line for line in log.splitlines() if "[ERROR]" in line]


def main():
    parser = argparse.ArgumentParser(description="the whole game played once")
    parser.add_argument("--pictures", type=int, default=0, metavar="EVERY", help="a picture every so many frames (60 a second) and before each key")
    args = parser.parse_args()
    for exe in (EXE, ROUTE):
        if not exe.is_file():
            raise SystemExit("playthrough: no %s (tools/check.ps1 builds it)" % exe.relative_to(ROOT))
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    for row in rows(ROOT / "tests" / "ways.tsv"):
        name, moment, ends = row.split("\t")
        way = subprocess.run([str(ROUTE), moment] + ends.split(), cwd=ROOT, capture_output=True, text=True, check=True).stdout
        (WAYS / name).write_text(way, encoding="ascii", newline="\n")

    steps = chained(args.pictures)
    script, said, save, log = OUT / "script.txt", OUT / "reports.txt", OUT / "save.txt", ROOT / "logs" / "dual.log"
    script.write_text("".join("%d %s\n" % s for s in steps), encoding="ascii", newline="\n")
    log.unlink(missing_ok=True)
    run = subprocess.run([str(EXE), "--title", "--save", str(save), "--play", str(script), str(said)], cwd=ROOT, timeout=900)

    read = [p.read_text(encoding="utf-8", errors="replace") if p.is_file() else "" for p in (log, said, save)]
    wrong = missing(*read) + (["exit code %d" % run.returncode] if run.returncode else [])
    if args.pictures:
        print("playthrough: %d sheets in %s" % (sheets(steps), OUT.relative_to(ROOT)))
    print("playthrough: %d frames, %s" % (steps[-1][0], "from the title to the title" if not wrong else "missing: " + "; ".join(wrong)))
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
