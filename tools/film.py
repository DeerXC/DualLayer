"""film.py - a film of the game, made by the game itself: the clips of tools/film/cut.txt played, their frames kept, cut together and written as an mp4.

    python tools/film.py                     # every clip, then the film: build/film/film.mp4
    python tools/film.py surge run           # only these clips again; the film is cut from the frames of all
    python tools/film.py --cut               # nothing played: cut and encoded again from the frames that are there
    python tools/film.py --sheet             # and build/film/sheet.jpg, a picture a second, to judge the cut by

A clip is a played run (src/app/Script.h), so the same table gives the same film again after the art, the light or a motion has changed.
Needs the Release exe, the town file and the cooked character, and Blender for the mp4 (tools/film/encode.py): the only H.264 encoder at hand.
WHY half of the frames: the game steps 1/60 s in a played run, and a film of 30 a second is what a page plays everywhere.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from running import QUIET, STILL, text_of, watched, why_stopped

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / "build" / "x64" / "Release" / "DualLayer.exe"
ROUTE = ROOT / "build" / "tests" / "test_route.exe"
OUT = ROOT / "build" / "film"
BLENDER = Path(os.environ.get("BLENDER", r"D:\tools\blender-5.3.0-windows-x64\blender.exe"))
SIZE = (1920, 1080)
STEP = 2        # game frames to a frame of the film
RATE = 60 // STEP
FONT = r"C:\Windows\Fonts\segoeuil.ttf"


def read_cut(path):
    clips = []
    for line in path.read_text(encoding="utf-8").splitlines():
        words = line.split()
        if not words or line.startswith("#"):
            continue
        if words[0] == "clip":
            kept = [int(w) for w in words[3:]]
            clips.append(dict(name=words[1], start=words[2], kept=list(zip(kept[::2], kept[1::2])), dip=0.0, words=(0.0, ""), steps=[]))
        elif words[0] == "dip":
            clips[-1]["dip"] = float(words[1])
        elif words[0] == "words":
            clips[-1]["words"] = (float(words[1]), " ".join(words[2:]))
        elif words[0] == "with":
            played = (ROOT / words[1]).read_text(encoding="utf-8").splitlines()
            clips[-1]["steps"] += [s for s in played if s and not s.startswith("#") and not s.endswith(" close")]
        else:
            clips[-1]["steps"].append(line)
    return clips


def frames_of(clip):
    return [f for a, b in clip["kept"] for f in range(a, b, STEP)]


def write_ways():
    """The ways that the played runs walk (tests/ways.tsv), as tools/playthrough.py writes them."""
    for row in (ROOT / "tests" / "ways.tsv").read_text(encoding="utf-8").splitlines():
        if row and not row.startswith("#"):
            name, moment, ends = row.split("\t")
            way = subprocess.run([str(ROUTE), moment] + ends.split(), cwd=ROOT, capture_output=True, text=True, check=True, **QUIET).stdout
            (ROOT / "build" / "check" / name).write_text(way, encoding="ascii", newline="\n")


def play(clip):
    folder = OUT / clip["name"]
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    frames = frames_of(clip)
    steps = [(1, "resize %d %d" % SIZE), (2, "overlay 0")]
    steps += [(int(s.split(" ", 1)[0]), s.split(" ", 1)[1]) for s in clip["steps"]]
    steps += [(f, "picture build/film/%s/%05d.png" % (clip["name"], f)) for f in frames]
    end = max(frames) + 2
    script, save = folder / "script.txt", folder / "save.txt"
    script.write_text("".join("%d %s\n" % s for s in sorted(steps, key=lambda s: s[0]) if s[0] <= end) + "%d close\n" % end, encoding="ascii", newline="\n")
    if clip["start"] not in ("title", "new"):
        shutil.copy(ROOT / clip["start"], save)
    way_in = "--title" if clip["start"] == "title" else "--story"
    said, log = folder / "out.txt", folder / "log.txt"
    run = watched([str(EXE), way_in, "--save", str(save), "--play", str(script), str(said), "--log", str(log)], folder / "printed.txt", (log, said))
    missing = [f for f in frames if not (folder / ("%05d.png" % f)).is_file()]
    print("film: %-12s %4.1f s, exit code %d%s" % (clip["name"], len(frames) / RATE, run.code, ", %d frame(s) missing" % len(missing) if missing else ""))
    if run.stopped:
        print("film: " + why_stopped(run, STILL, text_of(log)))
    return run.code == 0 and not missing


def assemble(clips):
    """The frames of all the clips in one row, dimmed where a dip asks for it, with the words of a clip over its end."""
    reel = OUT / "reel"
    shutil.rmtree(reel, ignore_errors=True)
    reel.mkdir()
    at = 0
    for k, clip in enumerate(clips):
        frames = frames_of(clip)
        into = clip["dip"] * RATE
        away = (clips[k + 1]["dip"] if k + 1 < len(clips) else 1.5) * RATE
        seconds, words = clip["words"]
        for i, f in enumerate(frames):
            left = len(frames) - 1 - i
            light = min(1.0, (i + 1) / into if into else 1.0, left / away if away else 1.0)
            picture = Image.open(OUT / clip["name"] / ("%05d.png" % f)).convert("RGB")
            shown = min(1.0, max(0.0, seconds * RATE - left) / RATE) if words else 0.0
            if shown > 0.0:
                over = Image.new("RGB", picture.size, "white")
                mask = Image.new("L", picture.size, 0)
                ImageDraw.Draw(mask).text((SIZE[0] // 2, SIZE[1] // 2), words, font=ImageFont.truetype(FONT, 120), fill=round(255 * shown), anchor="mm")
                picture = Image.composite(over, picture, mask)
            if light < 1.0:
                picture = picture.point(lambda v, light=light: round(v * light))
            picture.save(reel / ("%05d.jpg" % at), quality=95, subsampling=0)
            at += 1
    return at


def sheet(count):
    pictures = list(range(RATE // 2, count, RATE))
    page = Image.new("RGB", (6 * 320, (len(pictures) + 5) // 6 * 200))
    draw = ImageDraw.Draw(page)
    for k, f in enumerate(pictures):
        x, y = k % 6 * 320, k // 6 * 200
        page.paste(Image.open(OUT / "reel" / ("%05d.jpg" % f)).resize((318, 179), Image.LANCZOS), (x, y + 18))
        draw.text((x + 4, y + 3), "%d s" % (f // RATE), fill="white")
    page.save(OUT / "sheet.jpg", quality=90)


def main():
    parser = argparse.ArgumentParser(description="a film of the game, made by the game")
    parser.add_argument("clips", nargs="*", help="the clips to play again (default: all)")
    parser.add_argument("--cut", action="store_true", help="play nothing: the frames are there")
    parser.add_argument("--sheet", action="store_true", help="a picture a second on one sheet")
    args = parser.parse_args()
    clips = read_cut(ROOT / "tools" / "film" / "cut.txt")
    unknown = set(args.clips) - {c["name"] for c in clips}
    if unknown:
        raise SystemExit("film: no clip called %s" % ", ".join(sorted(unknown)))
    if not args.cut:
        (ROOT / "build" / "check").mkdir(parents=True, exist_ok=True)
        write_ways()
        if not all([play(c) for c in clips if not args.clips or c["name"] in args.clips]):
            return 1
    count = assemble(clips)
    if args.sheet:
        sheet(count)
    film = OUT / "film.mp4"
    film.unlink(missing_ok=True)
    said = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(ROOT / "tools" / "film" / "encode.py"),
                           "--", str(OUT / "reel"), str(film), str(RATE)], capture_output=True, text=True, timeout=1800, **QUIET)
    if said.returncode or not film.is_file():
        print(said.stdout[-1500:], said.stderr[-1500:])
        film.unlink(missing_ok=True)  # an encoder that is stopped leaves a file that no player opens
        return 1
    print("film: %s, %.1f s, %.0f MB" % (film.relative_to(ROOT), count / RATE, film.stat().st_size / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
