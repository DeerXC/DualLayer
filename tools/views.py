"""views.py - pictures of the game from any places in any light, all from one run of the Release exe (docs/BUILD.md): a round of twelve pictures
starts the game once and reads the town once, where a run of --shot for each starts it twelve times.

    python tools/views.py "olive noon,evening 39 12.4 5.6 0.95 0" "pier clear"       # NAME LIGHTS [X Y Z YAW [PITCH]] for each view
    python tools/views.py "@build/art/round.txt" --out build/art/round --size 1920x1080  # the views from a file, one a line; # starts a note

LIGHTS are names of sceneries (src/scene/Scenery.h SceneryByName: noon, evening, night, clear, calm; clear=0.5: the lights of the island half out; clear=1+0.6: and the sail of the stage up, lit by 0.6), or
FROM>TO, the ripple between two of them held part open (S: evening>night), with commas between; the numbers are those of --start (feet x, height,
island y, yaw, pitch), left out for the town's own start. A picture goes to OUT/NAME_LIGHT.png (FROM-TO for a ripple).
Each has GPU objects of its own and time in fixed steps (src/main.cpp, --shots).
"""
import argparse
import re
import sys
import time

from shots import EXE, ROOT, game_shots

MOMENTS = ("noon", "evening", "night", "clear", "calm", "A", "B", "S")   # src/main.cpp ReadMoment


def jobs_of(lines, folder):
    """[(out, moment, start)] of the views, one job for each light of a line."""
    jobs = []
    for line in lines:
        words = line.split("#")[0].split()
        if not words:
            continue
        lights = words[1].split(",") if len(words) > 1 else []
        start = words[2:]
        if not lights or not {name for light in lights for name in re.sub(r"=[\d.+]+$", "", light).split(">")} <= set(MOMENTS) or len(start) not in (0, 4, 5):
            raise SystemExit("views: not NAME LIGHTS [X Y Z YAW [PITCH]]: %s" % line)
        jobs += [(folder / ("%s_%s.png" % (words[0], light.replace(">", "-"))), light, start) for light in lights]
    names = [out for out, _, _ in jobs]
    if len(set(names)) != len(names):
        raise SystemExit("views: two views of one name and light would write one file")
    return jobs


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0], fromfile_prefix_chars="@")
    p.add_argument("views", nargs="+", metavar="VIEW", help='"NAME LIGHTS [X Y Z YAW [PITCH]]", or @FILE of such lines')
    p.add_argument("--out", default="build/art/views", help="the folder of the pictures, from the project root")
    p.add_argument("--size", default="1920x1080", help="WxH of every picture")
    a = p.parse_args()
    if not EXE.is_file():
        raise SystemExit("views: no Release exe (%s): build Release first" % EXE)
    folder = (ROOT / a.out).resolve()
    if " " in str(folder):
        raise SystemExit("views: --shots takes no path with a space: %s" % folder)
    jobs = jobs_of(a.views, folder)
    folder.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    missing = game_shots(jobs, folder / "views.txt", a.size)
    for out in missing:
        print("views: %s was not written (logs/dual.log says why)" % out.name)
    print("views: %d of %d pictures in %s, %.0f s" % (len(jobs) - len(missing), len(jobs), a.out, time.monotonic() - start))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
