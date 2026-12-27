"""walk.py - a walk of every way of the island in the game's own picture, to judge what could not exist or be used (DESIGN 7.10).

    python tools/walk.py before            # a shot every 15 m of every way, evening and storm night, into build/art/refit/walk_before/
    python tools/walk.py after --every 15

A station is a place on the middle line of a way the island walks (not a closed one), shot in the light of each moment, the body turned along
the way. The game's camera follows up to [camera] far_distance behind it (the wheel's far end): where that place or the body lies in a house, the body is
turned the other way; a station where both lie in one is left out. The stations are named by their way and the metres along it, so a later walk shoots the same places; the pictures are laid out
as sheets of twelve and listed in stations.tsv (name, moment, way, x, y, z, yaw).
"""
import argparse
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Point
from shapely.ops import unary_union

import shots

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "map"))
from island import world  # noqa: E402


def camera_arm(ini):
    """UNITS: metres: the follow camera's longest arm, [camera] far_distance of the config's text `ini`. WHY the far end: a
    station is turned when the arm is in a wall at the farthest the wheel takes it, so every distance the player can set
    is clear."""
    section = re.search(r"^\[camera\]\s*$(.*?)(?=^\[|\Z)", ini, re.M | re.S)
    value = section and re.search(r"^far_distance\s*=\s*([0-9.]+)", section.group(1), re.M)
    if not value:
        raise SystemExit("walk: [camera] far_distance is not in config/default.ini")
    return float(value.group(1))


BEHIND = camera_arm((ROOT / "config" / "default.ini").read_text(encoding="utf-8"))
TILE = (640, 360)            # a picture on a sheet
PER_SHEET = 12


def stations(t, blds, every):
    """[(name, moment, way, x, y, z, yaw)]: the places of the walk."""
    foot = unary_union([b["poly"] for b in blds])
    out = []
    for w in t["ways"]:
        if w.get("closed"):
            continue
        p, z = w["p"], w["z"]
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        n = max(1, int(round(d[-1] / every)))
        for s in (np.arange(n) + 0.5) * d[-1] / n:
            i = int(np.clip(np.searchsorted(d, s), 1, len(p) - 1))
            u = (p[i] - p[i - 1]) / max(np.hypot(*(p[i] - p[i - 1])), 1e-9)
            x, y = np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])
            if foot.contains(Point(x, y)):
                continue
            for turn in (1.0, -1.0):
                if not foot.contains(Point(x - turn * u[0] * BEHIND, y - turn * u[1] * BEHIND)):
                    break
            else:
                continue                # the arm is in a house both ways: no picture of a wall
            for moment in shots.MOMENTS:
                out.append(("%s_%03d" % (w["id"], round(s)), moment, w["id"], float(x), float(y), float(np.interp(s, d, z)) + 0.05,
                            math.atan2(turn * u[0], turn * u[1])))
    return out


def sheets(rows, folder):
    """The pictures as sheets of PER_SHEET, each under its name; returns the sheets' paths."""
    out = []
    for k in range(0, len(rows), PER_SHEET):
        part = rows[k:k + PER_SHEET]
        cols = 4
        page = Image.new("RGB", (cols * TILE[0], -(-len(part) // cols) * (TILE[1] + 22)), "white")
        draw = ImageDraw.Draw(page)
        for i, (name, path) in enumerate(part):
            x, y = (i % cols) * TILE[0], (i // cols) * (TILE[1] + 22)
            draw.text((x + 4, y + 5), name, fill="black")
            page.paste(Image.open(path).convert("RGB").resize(TILE), (x, y + 22))
        out.append(folder / ("sheet_%02d.jpg" % (k // PER_SHEET)))
        page.save(out[-1], quality=86)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("name", help="the walk's name: its folder is build/art/refit/walk_NAME")
    ap.add_argument("--every", type=float, default=15.0, help="metres between two stations of a way")
    a = ap.parse_args()
    if not shots.EXE.is_file():
        raise SystemExit("walk: no Release exe (%s): build Release first" % shots.EXE)
    t, blds = world.build_world()
    folder = ROOT / "build" / "art" / "refit" / ("walk_" + a.name)
    folder.mkdir(parents=True, exist_ok=True)
    places = stations(t, blds, a.every)
    jobs = [(folder / ("%s_%s.png" % (name, moment)), moment, (x, z, y, yaw)) for name, moment, _w, x, y, z, yaw in places]
    missing = []
    for k in range(0, len(jobs), 40):                                   # in runs of forty: one run's time limit grows with its list
        missing += shots.game_shots(jobs[k:k + 40], folder / "shots.txt")
    (folder / "stations.tsv").write_text("".join("%s\t%s\t%s\t%.2f\t%.2f\t%.2f\t%.3f\n" % row for row in places), encoding="utf-8")
    done = [("%s %s" % (name, moment), path) for (name, moment, *_), (path, _m, _s) in zip(places, jobs) if path.is_file()]
    made = sheets(sorted(done, key=lambda r: (shots.MOMENTS.index(r[0].split()[-1]), r[0])), folder)
    print("walk: %d stations, %d pictures, %d not written, %d sheets in %s" % (len(places), len(done), len(missing), len(made), folder.relative_to(ROOT).as_posix()))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
