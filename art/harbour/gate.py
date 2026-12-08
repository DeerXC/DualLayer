"""The sea gate (DESIGN 8.1, Q1; island/solids/gate.py): two square piers of dressed stone standing in the harbour mouth, a lamp on each cap, and between
the caps an iron truss carrying two pulleys, so that the player on the quay sees how the gate is lifted: the portcullis hangs on two chains from the
pulleys, and a counterweight hangs on each pier's harbour face from a sheave at its cap. The portcullis, the weights and the chains move when the lock
keeper opens the gate: they are the boxes of the thing `sea gate` and the game draws them (island/parts/looks.py); this piece draws what stands.

In A the iron is black and painted, both lamps are lit. In B twelve winters of salt: the iron is rust, rust has run down the stone under the truss, one
brace of the truss hangs from a single rivet, the sea-side lamp is broken, and the weed of the batter stands higher.

The piers, the caps and the chords stand on the blocks of island/solids/gate.py, the same blocks the generator keeps as the colliders.
"""
import random

from mathutils import Matrix

from island import spec
from island.solids import gate as GS

import kit

G = spec.SEA_GATE
X = spec.SEA_GATE_X
Y0, Y1 = spec.GATE_Y
MID = 0.5 * (Y0 + Y1)
RUST = (0.36, 0.20, 0.12)
WEED = (0.22, 0.26, 0.17)
STONE_DARK = (0.50, 0.46, 0.40)
COURSE = 0.45                                                    # the height of a course of the piers' dressed stone


def materials(M):
    """The stone and iron of the gate over the harbour's: the weed of the batter, rust for B, rust run down the stone."""
    return dict(M, stone_dark=kit.flat("stone_dark", STONE_DARK, 0.12, 5.0), stone_weed=kit.flat("stone_weed", WEED, 0.2, 6.0),
                iron_rust=kit.flat("iron_rust", RUST, 0.2, 8.0), stone_rust=kit.flat("stone_rust", (0.48, 0.36, 0.28), 0.15, 4.0))


def ashlar(b, mat, blk, rng, proud=0.025):
    """The four faces of a pier block dressed in courses: each stone a box a little proud of the block, its joints half way along the course under it,
    each a little in or out so that the courses read in the low sun."""
    z, k = blk.z0, 0
    while z < blk.z1 - 1e-3:
        top = min(z + COURSE, blk.z1)
        for side in range(4):
            if side < 2:                                         # the faces across x (west, east): stones run along y
                a0, a1, at = blk.y0, blk.y1, (blk.x0, blk.x1)[side]
            else:
                a0, a1, at = blk.x0, blk.x1, (blk.y0, blk.y1)[side - 2]
            n = 3
            edges = [a0] + [a0 + (a1 - a0) * (i + (0.5 if k % 2 else 0.0)) / n for i in range(1, n + (k % 2))] + [a1]
            edges = sorted(e for e in edges if a0 <= e <= a1)
            out = 1 if side in (1, 3) else -1
            for e0, e1 in zip(edges, edges[1:]):
                d = proud * rng.uniform(0.4, 1.0)
                lo, hi = (at, at + out * d) if out > 0 else (at + out * d, at)
                if side < 2:
                    b.box(mat, lo, hi, e0 + 0.012, e1 - 0.012, z + 0.012, top - 0.012)
                else:
                    b.box(mat, e0 + 0.012, e1 - 0.012, lo, hi, z + 0.012, top - 0.012)
        z, k = top, k + 1


def truss(b, Mm, iron, moment):
    """The truss: its chords on the solid's blocks, posts and diagonal braces between them on each side, ties across the top; the frames that hold the
    two pulleys' axles over the top chords. In B one brace has lost a rivet and hangs down."""
    t = G["truss"]
    h = G["pier"]["half"]
    za, zb = t["z"]
    y0, y1 = Y0 + h, Y1 - h
    n = 8
    for c in GS.truss():
        b.box(iron, c.x0, c.x1, c.y0, c.y1, c.z0, c.z1)
    for dx in (-t["x"], t["x"]):
        x = X + dx
        for k in range(n + 1):
            y = y0 + (y1 - y0) * k / n
            b.tube(iron, (x, y, za), (x, y, zb), 0.035, n=5)
            if k < n:
                yn = y0 + (y1 - y0) * (k + 1) / n
                if moment == "B" and dx > 0 and k == 5:          # the brace that hangs from one rivet
                    b.tube(iron, (x, y, zb), (x + 0.1, y + 0.25, zb - 1.3), 0.025, n=4)
                else:
                    b.tube(iron, (x, y, za if k % 2 else zb), (x, yn, zb if k % 2 else za), 0.025, n=4)
    for k in range(0, n + 1, 2):
        y = y0 + (y1 - y0) * k / n
        b.tube(iron, (X - t["x"], y, zb), (X + t["x"], y, zb), 0.03, n=4)
    p = G["pulley"]
    for s in (-1, 1):
        y = MID + s * p["y"]
        b.tube(iron, (X - t["x"], y, zb), (X - 0.12, y, p["z"]), 0.04, n=5)                                         # the A frame over the chords
        b.tube(iron, (X + t["x"], y, zb), (X + 0.12, y, p["z"]), 0.04, n=5)
        b.tube(iron, (X - 0.2, y, p["z"]), (X + 0.2, y, p["z"]), 0.05, n=6)                                         # the axle
        b.tube(Mm["iron_grey"] if moment == "A" else iron, (X - 0.06, y, p["z"]), (X + 0.06, y, p["z"]), p["r"], n=16)   # the pulley
        b.tube(iron, (X - 0.08, y, p["z"]), (X + 0.08, y, p["z"]), 0.12, n=8)                                       # its hub


def sheaves(b, iron):
    """The sheave on each pier's cap at its harbour edge, over which the counterweight's chain runs down the face, on a forked bracket."""
    h, c = G["pier"]["half"], G["cap"]
    top = G["pier"]["top"] + c["t"]
    for blk in GS.weights(False):
        x, y = 0.5 * (blk.x0 + blk.x1), 0.5 * (blk.y0 + blk.y1)
        for s in (-1, 1):
            b.box(iron, X + h - 0.1, x + 0.05, y + s * 0.09 - 0.02, y + s * 0.09 + 0.02, top, top + 0.42)
        b.tube(iron, (x, y - 0.12, top + 0.32), (x, y + 0.12, top + 0.32), 0.2, n=12)


def build(M):
    """The gate: the two piers in dressed courses on their batter, the caps with a lamp each, the truss, its pulleys and the sheaves of the weights; once
    for A and once for B (the iron rusted, the stone streaked, a brace down, the sea-side lamp broken)."""
    Mm = materials(M)
    rng = random.Random(61)
    p = G["pier"]
    for moment in ("A", "B"):
        b = kit.Builder(Matrix.Identity(4))
        iron = Mm["iron"] if moment == "A" else Mm["iron_rust"]
        for blk in GS.piers():
            if blk.what == "pier":
                b.box(Mm["stone"], blk.x0, blk.x1, blk.y0, blk.y1, blk.z0, blk.z1)                                  # the core, the solid's own
                ashlar(b, Mm["stone"], blk._replace(z0=p["base"] + p["batter"]), random.Random(rng.random()))
            elif blk.what == "batter":
                weed = p["base"] + p["batter"] + (0.15 if moment == "A" else 0.45)
                b.box(Mm["stone_dark"], blk.x0, blk.x1, blk.y0, blk.y1, blk.z0, blk.z1)
                b.box(Mm["stone_weed"], blk.x0 - 0.01, blk.x1 + 0.01, blk.y0 - 0.01, blk.y1 + 0.01, blk.z0, min(weed, blk.z1 + 0.3))
            else:                                                                                                   # the cap and a moulding under it
                b.box(Mm["stone"], blk.x0, blk.x1, blk.y0, blk.y1, blk.z0, blk.z1)
                b.box(Mm["stone_dark"], blk.x0 + 0.12, blk.x1 - 0.12, blk.y0 + 0.12, blk.y1 - 0.12, blk.z0 - 0.15, blk.z0)
        cap = p["top"] + G["cap"]["t"]
        for y in (Y0, Y1):                                                                                          # a lamp on each cap, on its harbour half
            kit.quay_lamp(b, Mm, X + 0.5, y, cap, 1.1, broken=(moment == "B" and y == Y0))
            if moment == "B":                                                                                       # rust run down the stone from the truss
                for k, dy in enumerate((-0.6, -0.1, 0.5)):
                    for side in (-1, 1):
                        face = y + side * (p["half"] + 0.03)
                        if (side > 0) == (y == Y0):                                                                 # only the faces toward the opening
                            b.box(Mm["stone_rust"], X + dy - 0.06, X + dy + 0.06, min(face, face - side * 0.01), max(face, face - side * 0.01),
                                  p["top"] - 1.6 - 0.5 * k, p["top"])
        truss(b, Mm, iron, moment)
        sheaves(b, iron)
        b.objects("gate_" + moment, moment=moment)
