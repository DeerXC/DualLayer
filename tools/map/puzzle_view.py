"""puzzle_view.py - the moments of understanding of the map drawn (docs/DESIGN.md 8.0, 8.4): for a puzzle of tools/map/puzzle_cards.py the same place from the same camera in three
states, so that the author can judge whether the "of course!" is there before anything is modelled:

    A     the past, with the act done (the lantern set down, the seed planted, the crates in the lock) and the circle of the lantern where there is one;
    B0    the present as it is now, before the act: the ruin shows a thing with no cause;
    B1    the present after the act: what twelve years made of it.

It is a study: the town is the one of town_view.py (a `Town` built the same way), the things of a puzzle are added to it here from the data of the cards (the stage of N3 reads its ladder
and its catwalk from puzzle_cards.CARDS, so a number is written once), and the three states are three filters of one scene: a triangle of the world "B0" is drawn in B before the act and a
triangle of "B1" in B after it.

    python tools/dlmap.py view t2 t4 ...        the scenes (t2, t4, t5, w3, e3, n3) into docs/images/map/puzzle_*.png
    python tools/dlmap.py check --full           builds the things of every scene and holds them to the cards
"""
import copy
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import house_study as hs  # noqa: E402
import map_graph as mg  # noqa: E402
import puzzle_cards as pc  # noqa: E402
import render3d  # noqa: E402
import town_view as tv  # noqa: E402
from render3d import Cam, Scene, render, save  # noqa: E402

h01 = hs.h01
PAL, KINDS = tv.PAL, tv.KINDS
PAL.update({"skin": (0.86, 0.68, 0.54), "hair_grey": (0.84, 0.84, 0.82), "brass": (0.80, 0.64, 0.26), "olive_leaf": (0.50, 0.56, 0.40), "cloak": (0.36, 0.42, 0.55),
            "amber": (0.78, 0.52, 0.22), "ring": (1.00, 0.80, 0.38), "silt_bank": (0.82, 0.70, 0.46), "robe_green": (0.34, 0.48, 0.34), "robe_ochre": (0.80, 0.58, 0.28),
            "robe_grey": (0.52, 0.52, 0.54), "bed": (0.32, 0.24, 0.18), "bag": (0.78, 0.66, 0.42), "emblem": (0.64, 0.60, 0.54)})
KINDS.update({"olive_leaf": "leaf", "silt_bank": "stone", "bed": "plaster"})
EMISSIVE = tuple(hs.EMISSIVE) + ("ring",)
render3d.KEEP_COLOUR.update(("ring", "lantern"))            # the circle and the lantern are warm in B too (the one warm thing: docs/DESIGN.md 6.10)
QUAY_Y = tv.QUAY_Y


# ------------------------------------------------------------------------------------------------------------------------------------- parts
def yaw_x_to(dx, dz):
    """The turn about y (degrees, for Scene.rot) that takes the local +x onto the direction (dx, dz) of the plan."""
    return math.degrees(math.atan2(-dz, dx))


def yaw_z_to(dx, dz):
    """The turn about y (degrees, for Scene.rot) that takes the local +z onto the direction (dx, dz) of the plan."""
    return math.degrees(math.atan2(dx, dz))


def picture_only(fn):
    """What a picture shows and the game makes itself (the traveller, the lantern set down and its circle): the triangles that `fn` adds are listed in
    `S.picture_only` as (first, end), and town_export.py leaves them out of the town file."""
    def wrapped(S, *args, **kwargs):
        first = S.mark()
        out = fn(S, *args, **kwargs)
        S.__dict__.setdefault("picture_only", []).append((first, S.mark()))
        return out
    wrapped.__doc__ = fn.__doc__
    return wrapped


def beam(S, a, b, t, mat, world="both", up=(0.0, 1.0, 0.0)):
    """A square beam of side t from the point a to the point b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    if L < 1e-6:
        return
    d = d / L
    u = np.cross(d, np.asarray(up, float))
    if np.linalg.norm(u) < 1e-6:
        u = np.cross(d, np.array([1.0, 0.0, 0.0]))
    u = u / np.linalg.norm(u) * t / 2.0
    v = np.cross(d, u)
    v = v / np.linalg.norm(v) * t / 2.0
    c = [a + sx * u + sy * v for sx in (-1, 1) for sy in (-1, 1)]
    e = [b + sx * u + sy * v for sx in (-1, 1) for sy in (-1, 1)]
    pts = c + e
    for i, j, k, l in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        S.quad(pts[i], pts[j], pts[k], pts[l], mat, world)


def person(S, x, y, z, yaw, robe, world="both", scale=1.0, old=False, hood=None, lantern=False, cloak=None):
    """A person: a robe, shoulders, arms, a head and a hat or a hood, with the feet at (x, y, z) facing yaw degrees from +z toward +x. Old: stooped, with a stick and grey hair."""
    m = S.mark()
    h = 1.7 * scale
    S.cyl(0.0, 0.0, 0.30 * scale, 0.0, 0.78 * h, 10, cloak or robe, world, r1=0.21 * scale)
    S.cyl(0.0, 0.0, 0.21 * scale, 0.78 * h, 0.86 * h, 10, robe, world, r1=0.23 * scale)
    S.box(-0.27 * scale, 0.27 * scale, 0.82 * h, 0.90 * h, -0.14 * scale, 0.14 * scale, robe, world)
    for sx in (-1, 1):
        S.box(sx * 0.27 * scale - 0.05 * scale, sx * 0.27 * scale + 0.05 * scale, 0.50 * h, 0.88 * h, -0.05 * scale, 0.07 * scale, robe, world)
        S.box(sx * 0.27 * scale - 0.04 * scale, sx * 0.27 * scale + 0.04 * scale, 0.45 * h, 0.52 * h, 0.0, 0.10 * scale, "skin", world)
    S.cyl(0.0, 0.03 * scale, 0.13 * scale, 0.90 * h, 1.03 * h, 8, "skin", world, r1=0.11 * scale)
    if hood:
        S.cyl(0.0, -0.01 * scale, 0.19 * scale, 0.90 * h, 1.04 * h, 8, hood, world, r1=0.15 * scale)
        S.cyl(0.0, -0.02 * scale, 0.15 * scale, 1.04 * h, 1.12 * h, 8, hood, world, r1=0.04 * scale)
    elif old:
        S.cyl(0.0, 0.03 * scale, 0.14 * scale, 1.00 * h, 1.04 * h, 8, "hair_grey", world, r1=0.12 * scale)
    else:
        S.cyl(0.0, 0.03 * scale, 0.15 * scale, 1.00 * h, 1.05 * h, 8, "wood", world, r1=0.13 * scale)
    if old:
        S.box(0.34 * scale, 0.38 * scale, 0.0, 0.92 * h, 0.18 * scale, 0.22 * scale, "wood", world)
        S.rot(m, (0, 0.5 * h, 0), (1, 0, 0), 12.0)
    if lantern:
        S.box(-0.31 * scale, -0.27 * scale, 0.28 * h, 0.52 * h, 0.14 * scale, 0.18 * scale, "iron", world)
        S.cyl(-0.29 * scale, 0.16 * scale, 0.09 * scale, 0.18 * h, 0.30 * h, 6, "lantern", world, r1=0.07 * scale)
    S.rot(m, (0, 0, 0), (0, 1, 0), yaw)
    S.shift(m, (x, y, z))


@picture_only
def traveller(S, x, y, z, yaw, world="both"):
    """The traveller: a long blue-grey cloak with an amber lining, a hood, a lantern in the right hand (docs/DESIGN.md 6.7)."""
    person(S, x, y, z, yaw, "cloak", world, hood="cloak", lantern=True)
    m = S.mark()
    S.cyl(0.0, -0.05, 0.31, 0.0, 0.07, 10, "amber", world)
    S.rot(m, (0, 0, 0), (0, 1, 0), yaw)
    S.shift(m, (x, y, z))


def olive(S, x, y, z, world, seed=1, scale=1.0):
    """A stout olive of 2.4 m: a thick twisting trunk of three limbs and a crown of grey-green clusters."""
    s = scale
    S.cyl(x, z, 0.30 * s, y, y + 0.9 * s, 8, "wood_old", world, r1=0.24 * s)
    for k, (dx, dz) in enumerate(((0.34, 0.10), (-0.30, -0.14), (0.04, 0.34))):
        beam(S, (x, y + 0.8 * s, z), (x + dx * 1.6 * s, y + 1.75 * s, z + dz * 1.6 * s), 0.17 * s, "wood_old", world)
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.4 * h01(seed, k)
        r = (0.55 + 0.6 * h01(seed, k, 2)) * s
        cy = y + (1.75 + 0.5 * h01(seed, k, 3)) * s
        S.cyl(x + 0.6 * s * math.cos(a), z + 0.6 * s * math.sin(a), r, cy, cy + 0.55 * s, 8, "olive_leaf", world, r1=0.55 * r)
    S.cyl(x, z, 0.95 * s, y + 2.0 * s, y + 2.55 * s, 9, "olive_leaf", world, r1=0.5 * s)


def pot(S, x, y, z, world, r=0.55):
    S.cyl(x, z, r * 0.8, y, y + 0.72, 10, "pot", world, r1=r)
    S.cyl(x, z, r, y + 0.72, y + 0.78, 10, "pot", world)
    S.cyl(x, z, r * 0.9, y + 0.78, y + 0.80, 10, "bed", world)


def seed_bag(S, x, y, z, world):
    S.cyl(x, z, 0.20, y, y + 0.34, 7, "bag", world, r1=0.14)
    S.box(x - 0.09, x + 0.09, y + 0.34, y + 0.40, z - 0.03, z + 0.03, "rope", world)
    S.cyl(x, z - 0.2, 0.05, y + 0.12, y + 0.24, 6, "olive_leaf", world, r1=0.02)


@picture_only
def lantern_stand(S, x, y, z, world="both"):
    """The lantern set down: a small iron post and the lantern on it (the glass is 0.9 m over the floor)."""
    S.cyl(x, z, 0.05, y, y + 0.66, 6, "iron", world)
    S.cyl(x, z, 0.18, y, y + 0.08, 8, "iron", world, r1=0.08)
    S.cyl(x, z, 0.17, y + 0.66, y + 1.02, 8, "lantern", world, r1=0.12)
    S.cyl(x, z, 0.20, y + 1.02, y + 1.08, 8, "iron", world, r1=0.10)


@picture_only
def circle_of_light(S, cx, cy, cz, floor_y, world, r=pc.CIRCLE, motes=True):
    """The circle of the lantern (a sphere of 3.5 m): the ring where it meets the floor under it, a thin ring in the air at its rim, and motes on its surface."""
    dy = cy - floor_y
    rf = math.sqrt(max(r * r - dy * dy, 0.04))
    n = 72
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n

        def p(rr, a):
            return (cx + rr * math.cos(a), floor_y + 0.05, cz + rr * math.sin(a))
        S.quad(p(rf - 0.16, a0), p(rf + 0.16, a0), p(rf + 0.16, a1), p(rf - 0.16, a1), "ring", world)
    for k in range(48):                                           # the rim of the sphere seen from the side: three rings, one over the other
        a = 2 * math.pi * k / 48
        for (t, w) in ((0.0, 0.05), (0.45, 0.035), (-0.45, 0.035)):
            rr = r * math.sqrt(max(1 - t * t, 0.0))
            x, z = cx + rr * math.cos(a), cz + rr * math.sin(a)
            S.box(x - w, x + w, cy + r * t - w, cy + r * t + w, z - w, z + w, "ring", world)
    if motes:
        for k in range(90):
            u, v = h01(k, 1), h01(k, 2)
            th, ph = 2 * math.pi * u, math.acos(2 * v - 1)
            x, y, z = cx + r * math.sin(ph) * math.cos(th), cy + r * math.cos(ph), cz + r * math.sin(ph) * math.sin(th)
            if y < floor_y + 0.1:
                continue
            s = 0.04 + 0.03 * h01(k, 3)
            S.box(x - s, x + s, y - s, y + s, z - s, z + s, "ring", world)


def stub(S, x, y, z, h, w, world="B0", seed=1):
    """A broken post: the lower part of a timber that rotted, with a ragged top."""
    S.box(x - w / 2, x + w / 2, y, y + h, z - w / 2, z + w / 2, "wood_old", world)
    S.box(x - w / 2, x, y + h, y + h + 0.16 * h01(seed, 1), z - w / 2, z, "wood_old", world)


def vine_up(S, base, up, side, height, world, seed=3, step=1.2):
    """A vine up a wall: a thick stem with a foothold every `step` m, and leaves. `base` the foot (x, y, z), `side` the unit vector out of the wall, `up` the vector along it."""
    bx, by, bz = base
    sx, sz = side
    ax, az = up
    for k in range(int(height / 0.4)):
        t = k * 0.4
        off = 0.10 + 0.04 * math.sin(k * 0.9)
        off1 = 0.10 + 0.04 * math.sin((k + 1) * 0.9)
        p0 = (bx + sx * off + ax * 0.12 * math.sin(k * 1.3), by + t, bz + sz * off + az * 0.12 * math.sin(k * 1.3))
        p1 = (bx + sx * off1 + ax * 0.12 * math.sin((k + 1) * 1.3), by + t + 0.4, bz + sz * off1 + az * 0.12 * math.sin((k + 1) * 1.3))
        beam(S, p0, p1, 0.11, "wood_old", world)
    for j in range(1, int(height / step) + 1):                    # a foothold: a thick branch that stands out of the stem, every 1.2 m
        y = by + j * step
        beam(S, (bx + sx * 0.12, y, bz + sz * 0.12), (bx + sx * 0.55 + ax * 0.25, y + 0.04, bz + sz * 0.55 + az * 0.25), 0.13, "wood_old", world)
        beam(S, (bx + sx * 0.12, y, bz + sz * 0.12), (bx + sx * 0.55 - ax * 0.25, y + 0.04, bz + sz * 0.55 - az * 0.25), 0.13, "wood_old", world)
    for k in range(int(height / 0.22)):
        y = by + 0.15 + k * 0.22
        for sgn in (-1, 1):
            o = 0.22 + 0.25 * h01(seed, k, sgn)
            cx, cz = bx + sx * (0.14 + 0.1 * h01(seed, k, 5)) + ax * o * sgn, bz + sz * (0.14 + 0.1 * h01(seed, k, 5)) + az * o * sgn
            r = 0.10 + 0.10 * h01(seed, k, 7 + sgn)
            S.cyl(cx, cz, r, y, y + 0.07, 6, "leaf" if h01(seed, k, sgn) < 0.65 else "leaf_dark", world, r1=0.5 * r)


# ------------------------------------------------------------------------------------------------------------------------------------- the scenes
class PuzzleTown(tv.Town):
    """The town of town_view.py with the things of the puzzles added."""

    def prepare(self):
        """The first half of Town.build: the lots, the ground and the chambers (enough to place a scene and to find its camera)."""
        self.make_lots()
        self.compute_land()
        for _ in range(3):
            if self.prune_lots() == 0:
                break
            self.compute_land()

    def chamber_of(self, lock):
        """The chamber of a lock of the plan (the first lock has none: its place is the hub of the way): the one that is nearest to it, within a metre of its height."""
        x, z, y = mg.place(lock)
        best = min(self.chambers, key=lambda ch: math.hypot(ch["c"][0] - x, ch["c"][1] - z), default=None)
        return best if best is not None and abs(best["y"] - y) < 1.0 else None

    def build_puzzles(self, which):
        for key in which:
            getattr(self, "scene_" + key)()

    # ---- T4: the end of the pier. The deck of the last 4.6 m is of A and of B1 (town_view.py leaves it out of B); here the lantern, the circle, the sailmaker's boy and the traveller
    def scene_t4(self):
        S = self.S
        c = pc.card("T4")
        px, pz, _ = c["put"]
        deck = QUAY_Y - 0.65
        lantern_stand(S, px, deck, pz, "A")
        lantern_stand(S, px, deck, pz, "B1")
        circle_of_light(S, px, deck + 0.9, pz, deck, "A")
        circle_of_light(S, px, deck + 0.9, pz, deck, "B1")
        for sx in (-1.4, 1.4):                                       # rotten ends of the planks, left hanging at the edge of the gap (B)
            for zz in (self.pier_gap[0], self.pier_gap[1]):
                S.box(px + sx - 0.12, px + sx + 0.12, deck - 0.55, deck - 0.05, zz - 0.05 - (0.6 if zz == self.pier_gap[1] else 0.0), zz + 0.05, "wood_old", "B0")
        person(S, px + 0.2, deck, -105.0, 180.0, "robe_ochre", "both", scale=0.75)       # the sailmaker's boy at the end of the pier
        for w in ("A", "B0", "B1"):
            traveller(S, px - 0.2, deck, -97.4, 180.0, w)

    # ---- T2: the woman of the lit window, her pot and her olive
    def scene_t2(self):
        S, g = self.S, self.ground_y
        x0, z0 = -14.0, -27.5
        y = g(x0, z0) + 0.0
        S.box(x0 - 3.4, x0 + 3.4, y - 0.05, y + 0.12, z0 - 2.6, z0 + 2.6, "stone")                         # a small court of paving at the rim lookout
        for sx in (-1, 1):
            S.box(x0 + sx * 3.4 - 0.2, x0 + sx * 3.4 + 0.2, y, y + 0.9, z0 - 2.6, z0 + 2.6, "stone_wall")
        S.box(x0 - 3.6, x0 + 3.6, y, y + 0.9, z0 + 2.4, z0 + 2.8, "stone_wall")
        hx, hz = x0 + 0.0, z0 + 5.3                                                                          # her house: a cottage with a lit window above the reach of the sea
        S.box(hx - 3.0, hx + 3.0, y - 3.0, y + 3.6, hz - 2.5, hz + 2.5, "plaster_sand")
        S.prism_x([(hz - 2.9, y + 3.6), (hz, y + 5.6), (hz + 2.9, y + 3.6)], hx - 3.3, hx + 3.3, "roof")
        S.box(hx + 1.1, hx + 2.1, y + 0.0, y + 2.1, hz - 2.54, hz - 2.46, "door")
        S.box(hx - 2.0, hx - 0.8, y + 1.2, y + 2.3, hz - 2.54, hz - 2.46, "glass_lit", "A")
        S.box(hx - 2.0, hx - 0.8, y + 1.2, y + 2.3, hz - 2.54, hz - 2.46, "glass_warm", "B")
        S.box(hx + 1.7, hx + 2.7, y + 3.6, y + 6.2, hz + 0.6, hz + 1.4, "stone")
        px, pz = x0 - 0.7, z0 - 0.5                                                                          # the pot of bare earth, the bag of seeds on the wall, the woman
        pot(S, px, y + 0.12, pz, "both")
        seed_bag(S, x0 + 2.4, y + 0.9, z0 + 2.6, "A")
        seed_bag(S, x0 + 2.4, y + 0.9, z0 + 2.6, "B0")
        person(S, px + 1.5, y + 0.12, pz + 0.2, 262.0, "robe_green", "A", scale=0.95)                       # she is as old as the evening, at the pot
        person(S, hx + 1.6, y + 0.0, hz - 3.2, 180.0, "robe_green", "B0", scale=0.88, old=True)            # in B the same woman, twelve years older, at the door of the lit window
        person(S, hx + 1.6, y + 0.0, hz - 3.2, 180.0, "robe_green", "B1", scale=0.88, old=True)
        olive(S, px, y + 0.8, pz, "B1", seed=7, scale=1.0)                                                  # the olive that grew out of the pot (a stout tree: a step)
        S.cyl(px, pz, 0.9, y + 0.12, y + 0.8, 10, "stone", "B1")
        S.box(x0 - 3.2, x0 - 1.2, y + 0.12, y + 2.4, z0 + 1.0, z0 + 2.6, "stone_wall", "both")            # the ledge of 2.4 m with the shortcut on it: an olive of 2.4 m is a step to it
        S.box(x0 - 3.3, x0 - 1.1, y + 2.4, y + 2.55, z0 + 0.9, z0 + 2.7, "stone", "both")
        S.box(x0 - 2.6, x0 - 1.8, y + 2.55, y + 4.4, z0 + 1.0, z0 + 1.06, "door", "both")
        S.box(x0 - 3.2, x0 - 1.2, y + 2.55, y + 3.3, z0 + 0.95, z0 + 1.0, "stone_wall", "both")
        for w in ("A", "B0", "B1"):
            traveller(S, x0 + 1.6, y + 0.12, z0 - 1.6, 260.0, w)

    # ---- T5: the lower town opens: three ways, each with its emblem (a sphere for the west, a column for the north, a box for the east)
    def scene_t5(self):
        S, g = self.S, self.ground_y

        def emblem(x, z, kind):
            y = g(x, z)
            S.box(x - 0.7, x + 0.7, y, y + 0.7, z - 0.7, z + 0.7, "stone_dark")
            S.box(x - 0.45, x + 0.45, y + 0.7, y + 3.2, z - 0.45, z + 0.45, "stone_b")
            S.box(x - 0.62, x + 0.62, y + 3.2, y + 3.4, z - 0.62, z + 0.62, "stone")
            cy = y + 4.3
            if kind == "sphere":
                n = 10
                for k in range(n):
                    a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
                    S.cyl(x, z, 0.95 * math.sin(a0) + 0.02, cy - 0.95 * math.cos(a0), cy - 0.95 * math.cos(a1), 12, "emblem", "both", r1=0.95 * math.sin(a1) + 0.02)
            elif kind == "column":
                S.cyl(x, z, 0.42, y + 3.4, y + 5.4, 12, "emblem", "both")
                S.cyl(x, z, 0.62, y + 5.4, y + 5.65, 12, "emblem", "both")
                S.cyl(x, z, 0.62, y + 3.4, y + 3.65, 12, "emblem", "both")
            else:
                S.box(x - 0.85, x + 0.85, y + 3.5, y + 5.2, z - 0.85, z + 0.85, "emblem", "both")
            for sx in (-1, 1):                                                        # a lamp on each side of the post
                self.lamp(x + sx * 1.5, y, z)

        emblem(-6.2, -40.0, "sphere")          # the west
        emblem(3.4, -40.0, "column")           # the north (the wall walk)
        emblem(8.0, -40.0, "box")              # the east (the flank lane)
        traveller(S, -1.2, g(-1.2, -45.0), -45.0, 12.0, "both")

    # ---- W3: the garden behind the market hall: the gardener, his bed at the foot of the side wall of the hall, and the vine that is a ladder to the top of the wall
    def scene_w3(self):
        S, g = self.S, self.ground_y
        hall = next(l for l in self.lots if l.get("lm") == "market_hall")
        F, fwd, w, d = hall["F"], hall["fwd"], hall["w"], hall["d"]
        rx, rz = fwd[1], -fwd[0]
        cx0, cz0 = F[0] + fwd[0] * d * 0.5 + rx * (w / 2.0), F[1] + fwd[1] * d * 0.5 + rz * (w / 2.0)     # the right side wall of the hall: its outer face
        side = (rx, rz)                      # out of the wall
        along = (fwd[0], fwd[1])             # along the wall
        # the garden stands on the highest terrace that its footprint touches (the terraces of the study town step by 1.75 m, and a floor under them would be buried)
        y0 = max(g(cx0 + side[0] * b + along[0] * a, cz0 + side[1] * b + along[1] * a) for a in (-4.0, 0.0, 4.0) for b in (0.5, 2.5, 4.5, 7.0, 9.0)) + 0.05
        gx, gz = cx0 + side[0] * 4.5, cz0 + side[1] * 4.5
        ang0 = yaw_x_to(side[0], side[1])
        m = S.mark()                                                                                          # a paved floor of 10 x 9 m on a footing down to the ground, a low wall round it
        S.box(-5.0, 5.0, y0 - 4.0, y0, -4.5, 4.5, "stone_wall")
        S.box(-5.0, 5.0, y0 - 0.02, y0 + 0.02, -4.5, 4.5, "stone")
        for z in (-4.35, 4.35):
            S.box(-5.0, 5.0, y0, y0 + 0.7, z - 0.15, z + 0.15, "stone_wall")
        S.box(4.85, 5.15, y0, y0 + 0.7, -4.5, 4.5, "stone_wall")
        S.rot(m, (0, 0, 0), (0, 1, 0), ang0)
        S.shift(m, (gx, 0.0, gz))
        m = S.mark()
        S.box(-0.5, 0.5, y0, y0 + 0.25, -3.0, 3.0, "bed")                                                    # the bed at the foot of the wall: dark loose earth with a gold ring
        for z in np.linspace(-2.6, 2.6, 7):
            S.box(-0.52, -0.46, y0 + 0.25, y0 + 0.28, z - 0.07, z + 0.07, "brass")
        S.rot(m, (0, 0, 0), (0, 1, 0), ang0)
        S.shift(m, (cx0 + side[0] * 0.5, 0.0, cz0 + side[1] * 0.5))
        person(S, gx - side[0] * 0.2 + along[0] * 1.6, y0, gz + along[1] * 1.6, 90.0, "robe_green", "A", scale=1.0)       # the gardener at his bed (A); older in B
        person(S, gx + side[0] * 1.2 - along[0] * 3.0, y0, gz + side[1] * 1.2 - along[1] * 3.0, 220.0, "robe_green", "B0", scale=0.9, old=True)
        person(S, gx + side[0] * 1.2 - along[0] * 3.0, y0, gz + side[1] * 1.2 - along[1] * 3.0, 220.0, "robe_green", "B1", scale=0.9, old=True)
        seed_bag(S, gx - 1.0, y0 + 0.9, gz, "A")
        top = y0 + 5.9                                                                                        # the ledge at the top of the wall (5.8 m): a stone corbel and a door, reached by the vine in B1
        m = S.mark()
        S.box(-1.6, 1.6, top - 0.2, top, -0.9, 0.05, "stone")
        S.box(-1.7, 1.7, top - 0.5, top - 0.2, -0.9, 0.05, "stone_wall")
        S.box(-0.6, 0.6, top, top + 1.9, -0.03, 0.04, "door")
        for xk in np.arange(-1.55, 1.6, 0.4):
            S.box(xk - 0.02, xk + 0.02, top, top + 0.9, -0.88, -0.84, "iron")
        S.box(-1.6, 1.6, top + 0.9, top + 0.95, -0.9, -0.82, "iron")
        S.rot(m, (0, 0, 0), (0, 1, 0), ang0)
        S.shift(m, (cx0 + side[0] * 0.05, 0.0, cz0 + side[1] * 0.05))
        vine_up(S, (cx0 + side[0] * 0.3, y0, cz0 + side[1] * 0.3), (along[0], along[1]), side, 5.7, "B1", seed=9)   # the vine: a ladder in B1
        traveller(S, gx + side[0] * 2.2 - along[0] * 0.6, y0, gz + side[1] * 2.2 - along[1] * 0.6, 270.0, "both")
        self.w3_frame = dict(F=F, fwd=fwd, side=side, along=along, c=(cx0, cz0), y0=y0, g=(gx, gz))

    # ---- E3: the third lock: ballast crates across the chamber in A (a dam of stone that holds the water at its own height), the bank of silt that they leave behind it in B1 (a terrace as high as
    # the dam, up to the head of the chamber: the step to the broken gate), and a dry bed in B0 with the gate 1.4 m over it
    def scene_e3(self):
        S = self.S
        ch = self.chamber_of("l3")
        (cx, cz), (ax, az), hl, hw, ly = ch["c"], ch["ax"], ch["hl"], ch["hw"], ch["y"]
        pxn, pzn = az, -ax                                                       # across the chamber
        bottom = ly - 1.7                                                        # the top of the dry bed of B
        floor = ly - 2.4                                                         # the floor of the chamber under it
        dam_u = -1.0                                                             # the dam stands a little behind the middle; behind it (toward the head) the water is held

        def at(u, v, y):
            return (cx + ax * u + pxn * v, y, cz + az * u + pzn * v)

        def local(T):
            c = T.mean(axis=0)
            return (c[0] - cx) * ax + (c[2] - cz) * az, (c[0] - cx) * pxn + (c[2] - cz) * pzn, c[1]
        for k, (T, mat, w) in enumerate(zip(S.tris, S.mats, S.worlds)):      # the water of the chamber in A is taken out and put back as what the dam holds
            if mat == "water" and w == "A":
                u, v, y = local(T)
                if abs(u) < hl + 0.7 and abs(v) < hw + 0.7 and floor - 0.1 < y < ly - 0.3:
                    S.worlds[k] = "gone"
        m = S.mark()
        S.box(-hw, hw, floor, floor + 1.2 - 0.12, dam_u, hl - 0.2, "water", "A")        # the water that the dam holds: as high as the dam (a little under its top)
        S.rot(m, (0, 0, 0), (0, 1, 0), yaw_z_to(ax, az))
        S.shift(m, (cx, 0.0, cz))
        n = 7                                                                    # the dam: a row of ballast crates across the chamber at dam_u (A)
        size = 2.0 * hw / n
        for k in range(n):
            v = -hw + (k + 0.5) * size
            m = S.mark()
            hs.crate(0.0, 0.0, 1.2, y=floor, world="A")
            S.rot(m, (0, 0, 0), (0, 1, 0), yaw_x_to(ax, az))
            x, y, z = at(dam_u, v, 0.0)
            S.shift(m, (x, 0.0, z))
        for sgn in (-1, 1):                                                      # the sluice at the head: iron paddles, shut (stays as left)
            x, _, z = at(hl - 0.5, sgn * (hw * 0.55), ly)
            S.box(x - 0.1, x + 0.1, ly - 2.0, ly + 0.9, z - 0.1, z + 0.1, "iron")
        m = S.mark()                                                             # B1: the silt that the water left behind the dam is a terrace as high as the dam (1.2 m), from the dam to the gate
        prof = [(dam_u - 1.8, bottom), (dam_u, bottom + 1.2), (hl - 0.4, bottom + 1.2), (hl - 0.4, bottom)]
        S.prism_x(prof, -hw, hw, "silt_bank", "B1")
        S.rot(m, (0, 0, 0), (0, 1, 0), yaw_z_to(ax, az))
        S.shift(m, (cx, 0.0, cz))
        for k in range(16):                                                      # the stones of the crates, a ridge along the dam
            v = (h01(k, 2) - 0.5) * (2 * hw - 0.6)
            x, y, z = at(dam_u + 0.5 * (h01(k, 1) - 0.5), v, 0.0)
            s_ = 0.20 + 0.16 * h01(k, 3)
            mm = S.mark()
            S.box(-s_, s_, 0.0, s_ * 0.8, -s_ * 0.8, s_ * 0.8, "stone", "B1")
            S.rot(mm, (0, 0, 0), (0, 1, 0), 360 * h01(k, 4))
            S.shift(mm, (x, bottom + 1.2, z))
        for k in range(10):                                                      # B0: a few stones in the dry bed, nothing to climb
            u = -hl + 1.0 + (hl + 3.0) * h01(k, 11)
            v = (h01(k, 12) - 0.5) * (2 * hw - 1.0)
            x, y, z = at(u, v, 0.0)
            s_ = 0.12 + 0.12 * h01(k, 13)
            S.box(x - s_, x + s_, bottom, bottom + s_, z - s_, z + s_, "stone", "B0")
        for sgn in (-1, 1):                                                      # the broken gate at the head: two stumps 1.4 m over the dry bed (its top is the way on)
            xx, _, zz = at(hl - 0.25, sgn * (hw * 0.7), 0.0)
            S.box(xx - 0.2, xx + 0.2, ly - 0.3, ly + 0.6, zz - 0.2, zz + 0.2, "wood_old", "B")
        self.e3_frame = dict(c=(cx, cz), ax=(ax, az), hl=hl, hw=hw, ly=ly)
        trav = at(hl - 2.2, hw + 0.2, 0.0)
        traveller(S, trav[0], ly + 0.58, trav[2], yaw_z_to(ax, az), "both")

    # ---- N3: the stage house of the theatre. The ladder and the catwalk of the fly gallery are of raw timber under no roof: whole in A, stubs in B; the circle of the lantern holds both
    def scene_n3(self):
        S = self.S
        c = pc.card("N3")
        px, pz, py = c["put"]
        (_, lad), (_, cat) = c["items"]
        floor = pc.STAGE_Y
        for world in ("A", "B1"):                                                # the ladder and the catwalk (A and B1); stubs and a few boards in B0
            for xp in (cat[0] + 0.05, cat[1] - 0.05):
                S.box(xp - 0.12, xp + 0.12, floor, cat[5] - 0.1, cat[2] + 0.1, cat[2] + 0.34, "wood", world)
                S.box(xp - 0.12, xp + 0.12, floor, cat[5] - 0.1, cat[3] - 0.34, cat[3] - 0.1, "wood", world)
            S.box(cat[0], cat[1], cat[4], cat[5], cat[2], cat[3], "wood", world)                          # the deck
            for z in (cat[2] + 0.04, cat[3] - 0.04):
                S.box(cat[0], cat[1], cat[5], cat[5] + 1.0, z - 0.03, z + 0.03, "wood", world)            # the rail
            S.box(cat[0], cat[1], cat[5] + 0.98, cat[5] + 1.06, cat[2], cat[3], "wood", world)
            for sz in (lad[2] + 0.06, lad[3] - 0.06):
                S.box(lad[0] + 0.02, lad[0] + 0.1, lad[4], lad[5], sz - 0.04, sz + 0.04, "wood", world)
            for yy in np.arange(lad[4] + 0.3, lad[5], 0.3):
                S.box(lad[0] + 0.02, lad[0] + 0.1, yy - 0.025, yy + 0.025, lad[2] + 0.06, lad[3] - 0.06, "wood", world)
        for xp, zp in ((cat[0] + 0.05, cat[2] + 0.2), (cat[1] - 0.05, cat[3] - 0.2)):
            stub(S, xp, floor, zp, 0.55 + 0.3 * h01(xp, 1), 0.24, "B0", seed=int(xp))
        stub(S, lad[0] + 0.06, floor, lad[2] + 0.06, 0.35, 0.09, "B0", seed=4)
        for k in range(6):                                                                                  # rotten boards on the stage, a few nails
            S.box(cat[0] + 0.6 * k, cat[0] + 0.6 * k + 0.5, floor, floor + 0.05, cat[2] + 0.3 * h01(k, 1), cat[2] + 0.3 * h01(k, 1) + 0.12, "wood_old", "B0")
        lantern_stand(S, px, floor, pz, "A")
        lantern_stand(S, px, floor, pz, "B1")
        circle_of_light(S, px, py, pz, floor, "A")
        circle_of_light(S, px, py, pz, floor, "B1")
        traveller(S, px + 1.2, floor, pz + 0.6, 200.0, "both")


# ------------------------------------------------------------------------------------------------------------------------------------- views
SIZE = [1280, 720]


def vw(eye, target, fov):
    return Cam(eye, target, fov, SIZE[0], SIZE[1])


def lookat(town, key):
    """The view of a scene: (camera, shadow box, fog)."""
    if key == "t4":
        return vw((-24.2, -1.6, -87.0), (-24.0, -7.3, -103.8), 56), ((-60, -12, -125), (20, 14, -70)), 0.003
    if key == "t2":
        return vw((-7.3, 6.3, -27.6), (-14.2, 3.7, -27.2), 64), ((-40, -4, -60), (14, 22, 8)), 0.004
    if key == "t5":
        return vw((0.2, 2.2, -51.0), (0.8, 8.5, -30.0), 80), ((-55, -6, -70), (55, 45, 10)), 0.003
    if key == "w3":
        f = town.w3_frame
        cx, cz = f["c"]
        sx, sz = f["side"]
        return vw((cx + sx * 11.4, f["y0"] + 3.8, cz + sz * 11.4), (cx + sx * 0.3, f["y0"] + 3.9, cz + sz * 0.3), 70), ((cx - 22, f["y0"] - 6, cz - 22), (cx + 22, f["y0"] + 20, cz + 22)), 0.004
    if key == "e3":
        f = town.e3_frame
        cx, cz = f["c"]
        ax, az = f["ax"]
        px, pz = az, -ax                                           # across the chamber: the view from the side, high, with the head of the lock on the right
        return vw((cx + px * 9.6, f["ly"] + 8.0, cz + pz * 9.6), (cx + ax * 1.0, f["ly"] - 1.3, cz + az * 1.0), 52), ((cx - 26, f["ly"] - 6, cz - 26), (cx + 26, f["ly"] + 16, cz + 26)), 0.004
    if key == "n3":
        c = pc.card("N3")
        px, pz, _ = c["put"]
        return vw((px - 9.0, pc.STAGE_Y + 3.9, pz + 4.4), (px + 0.5, pc.STAGE_Y + 1.5, pz - 0.5), 56), ((px - 24, pc.STAGE_Y - 4, pz - 14), (px + 24, pc.STAGE_Y + 16, pz + 26)), 0.0035
    raise SystemExit("no such scene: %s" % key)


SCENES = ("t2", "t4", "t5", "w3", "e3", "n3")
STATES = {"t2": ("A", "B0", "B1"), "t4": ("A", "B0", "B1"), "t5": ("A", "B"), "w3": ("A", "B0", "B1"), "e3": ("A", "B0", "B1"), "n3": ("A", "B0", "B1")}


def filtered(S, state):
    """One state of a scene as a scene of the renderer: A (what is of 'both' and 'A'), B0 (what is of 'both', 'B' and 'B0') or B1 (what is of 'both', 'B' and 'B1')."""
    keep = {"A": ("both", "A"), "B": ("both", "B"), "B0": ("both", "B", "B0"), "B1": ("both", "B", "B1")}[state]
    out = Scene()
    for T, m, w in zip(S.tris, S.mats, S.worlds):
        if w in keep:
            out.tris.append(T)
            out.mats.append(m)
            out.worlds.append("both")
    return out


def draw(town, key, state, out, ss=1, shadow_res=3072):
    cam, box, fog = lookat(town, key)
    sc = filtered(town.S, state)
    world = "A" if state == "A" else "B"
    t = time.time()
    im = render(sc, world, cam, PAL, KINDS, EMISSIVE, ss=ss, shadow_res=shadow_res, shadow_box=box, fog=fog, ink_fade=(70.0, 360.0))
    save(im, out)
    print("  %s %s drawn in %.0f s" % (key, state, time.time() - t), flush=True)


def check_scenes(town):
    """What the pictures must agree with the cards on: the gap of the pier, the stage items inside the circle, the lock of the plan."""
    bad = []
    c = pc.card("T4")
    gap = town.pier_gap[0] - town.pier_gap[1]
    if abs(gap - c["gap"]) > 0.01 or not (town.pier_gap[1] < c["put"][1] < town.pier_gap[0]):
        bad.append("the gap of the pier is %.2f m and the lantern stands at z %.1f; the card says %.1f m" % (gap, c["put"][1], c["gap"]))
    c = pc.card("N3")
    for name, bx in c["items"]:
        if pc.far_corner(c["put"], bx) > pc.CIRCLE - pc.MARGIN:
            bad.append("%s is not inside the circle of the lantern" % name)
    if not (17.0 <= c["put"][0] <= 27.0 and 36.0 <= c["put"][1] <= 40.6):
        bad.append("the lantern of N3 does not stand on the stage (x 17 to 27, z 36 to 40.6)")
    if town.chamber_of("l3") is None:
        bad.append("the third lock of the plan has no chamber in the study town")
    return bad


def base_world():
    """The study town without the things of the puzzles, every house far (a box with a roof and rows of windows). It takes about a minute; `dlmap` keeps it between runs."""
    town = PuzzleTown(cam_eye=None, near=-1.0)
    town.build()
    return town


def scene_world(key, base=None, detail=False):
    """The town with the things of the scene `key`. `base` is a town of `base_world()` (it is copied, so that it can be used again); `detail` builds the houses near the camera of the scene
    whole instead (a minute more for each scene)."""
    if detail:
        prep = PuzzleTown(cam_eye=None, near=-1.0)
        prep.prepare()
        prep.build_puzzles([key])
        town = PuzzleTown(cam_eye=lookat(prep, key)[0].eye, near=70.0)
        town.build()
    else:
        town = copy.deepcopy(base) if base is not None else base_world()
    town.build_puzzles([key])
    return town


def all_scenes_world(base=None):
    """The town with the things of every scene (a copy of `base`, or a new town): what `dlmap export` writes for the game."""
    town = copy.deepcopy(base) if base is not None else base_world()
    town.build_puzzles(list(SCENES))
    return town


def run_scenes(keys=None, out=None, ss=1, size=(1280, 720), base=None, detail=False):
    """Draws the states of each scene into `out` as puzzle_<scene>_<state>.png (the entry of `dlmap view`). Returns 0."""
    out = out or os.path.join(HERE, "..", "..", "docs", "images", "map")
    keys = list(keys or SCENES)
    for k in keys:
        if k not in SCENES:
            raise SystemExit("no such scene: %s (one of %s)" % (k, ", ".join(SCENES)))
    SIZE[0], SIZE[1] = size
    os.makedirs(out, exist_ok=True)
    for key in keys:
        t = time.time()
        town = scene_world(key, base, detail)
        print("%s: %d triangles, ready in %.0f s" % (key, len(town.S.tris), time.time() - t), flush=True)
        for state in STATES[key]:
            draw(town, key, state, os.path.join(out, "puzzle_%s_%s.png" % (key, state)), ss=ss)
    return 0


def run_check():
    """Builds the things of every scene and holds the pier, the stage and the lock to the cards (the entry of `dlmap check --full`). Returns 1 when one does not agree."""
    probe = PuzzleTown(cam_eye=None, near=-1.0)
    probe.prepare()
    bad = check_scenes(probe)
    for k in SCENES:
        probe.build_puzzles([k])
    print("the scenes agree with the cards" if not bad else "%d things of the scenes do not agree with the cards:" % len(bad))
    for b in bad:
        print("  FAIL:", b)
    return 1 if bad else 0
