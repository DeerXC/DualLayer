"""data/doors.tsv: the door and the lit panes of each home of data/homes.tsv that stands in the town (docs/DESIGN.md 3.11), read by src/scene/HomeDoors.h.

A row a door, the feet that knock: door, home, x up z. A row a pane: pane, home, x up z of its middle, width height yaw (degrees, the way it faces, 0 along the game's
+z). The door is the plan's (island/directions.py `door`), the panes are windows of the baked art (art/courts_baked), so a house that is drawn anew keeps its light behind
its own glass. A home of the table that has no house in the town has no row.
"""
import math
from pathlib import Path

import numpy as np

from island import mesh as M, spec

from . import ROOT, art

KNOCK = 0.9                      # UNITS: metres: how far before the front the feet stand (the game reaches 1.3 from there, HomeDoors.h kReach)
LIT = 2                          # the most panes of a home: the ones on its front, then those on its ends, the higher first
WIDE, HIGH = (0.5, 1.6), (0.8, 2.2)     # the windows that are taken: no pane over a door, no glazed gallery
FLAT = 0.3                       # a window's glass is no deeper than this (a bay has glass on three sides)
OVER = 0.02                      # how far before the glass the light lies


def homes():
    """The names of the homes: the first column of data/homes.tsv but for the lines all homes share (none.evening)."""
    lines = (ROOT / "data" / "homes.tsv").read_text(encoding="utf-8").splitlines()
    names = [line.split("\t")[0] for line in lines if line.strip() and not line.startswith("#")]
    return [n for n in names if "." not in n]


def panes(b, meshes):
    """((x, y, z), width, height, the way out (x, y)) of the windows of a house `b` that are lit, from the meshes of its piece of art."""
    centre, front, found = np.array(b["c"]), np.array(b["front"]), []
    for m in meshes:
        for w in art.window_meshes(m._replace(role=M.ROLE_ID["glass"]), spec.WINDOWS["join"]) if m.pane else ():
            p = w.positions
            middle = (p.min(axis=0) + p.max(axis=0)) / 2
            for out in (front, -front, np.array([-front[1], front[0]]), np.array([front[1], -front[0]])):          # the four walls of the house
                along = np.array([-out[1], out[0]])
                deep, wide, high = np.ptp(p[:, :2] @ out), np.ptp(p[:, :2] @ along), np.ptp(p[:, 2])
                half = (b["d"] if abs(out @ front) > 0.5 else b["w"]) / 2
                if (middle[:2] - centre) @ out > half - 0.6 and deep < FLAT and WIDE[0] < wide < WIDE[1] and HIGH[0] < high < HIGH[1]:
                    u, v = p[:, :2] @ along, p[:, :2] @ out
                    at = along * (u.min() + u.max()) / 2 + out * (v.max() + OVER)
                    found.append((-round(float(out @ front)), -middle[2], (*at, middle[2]), float(wide), float(high), out))
    found = [f for f in found if f[0] < 1]                                                                  # not the back
    return [f[2:] for f in sorted(found, key=lambda f: (f[0], round(f[1], 1), *f[2]))[:LIT]]


def home_rows(blds, folder=None):
    """The rows of the table, for the buildings of the plan."""
    pieces = {name: meshes for name, meshes, _ao in art.baked(folder or ROOT / spec.ART["courts"]["baked"])}
    named = {b["tag"]: b for b in blds if b.get("look")}
    out = []
    for home in homes():
        if home not in named:
            continue
        b = named[home]
        front = np.array(b["front"])
        x, y = np.array(b["c"]) + front * (b["d"] / 2 + KNOCK) + np.array([-front[1], front[0]]) * b["look"]["door"]
        out.append(("door", home, "%.2f %.2f %.2f" % (x, b["pad"], y)))
        for (px, py, pz), wide, high, way in panes(b, pieces[home]):
            out.append(("pane", home, "%.2f %.2f %.2f" % (px, pz, py), "%.2f %.2f %.1f" % (wide, high, math.degrees(math.atan2(way[0], way[1])))))
    return out


def write_doors(path, table):
    Path(path).write_text("# tools/map/town/homes_tsv.py: door, home, x up z of the feet that knock; pane, home, x up z of its middle, width height yaw\n"
                          + "".join("\t".join(r) + "\n" for r in table), encoding="utf-8", newline="\n")
