"""house_study.py - a study of how a street of the town can be built so that it reads in flat colour and ink (docs/DESIGN.md 6.12): from volumes with real depth
(reveals, ledges, corbels, eaves, tiles laid in rows), with a silhouette of its own, and with its ruin in B made by taking volumes away and by breaking them, not by
laying a picture of damage on a wall. Three houses (the hero house in the middle, a shop house on its left, a lower house on its right), a street, a quay edge and the
town behind them. Not the game and not the model of the town: it has its own scene, its own coordinates (x right, y up, z away from the street, the fronts face -z) and
its own palette (PAL), and it is read by study_check.py.

The rule of this study: relief of 8 cm or more is geometry, anything under it is paint (plaster loss, cracks, the stain of the sea). Nothing stands out of a wall by
more than 0.3 m between 1.2 m and 3.0 m up (docs/DESIGN.md 7.10: no foothold), and no upward face wider than 0.1 m2 lies there; cloth, leaves and flowers are drawn
and not solid.

    python tools/layout/study/house_study.py                   every view into docs/images/study/ (about 90 s)
    python tools/layout/study/house_study.py street            only this view (street, water)
    python tools/layout/study/house_study.py --out DIR street  into DIR
"""
import math
import os
import sys
import time

import numpy as np

from render3d import Cam, Scene, render, save

S = Scene()
GROUPS = {}            # name of a part of the scene -> (first triangle, one past the last): filled by build()
FRONT_Z = {"main": 0.0, "left": 0.35, "right": -0.3}   # the plane of the front wall of each house (the fronts face -z)


def _flat(k):
    for v in k:
        if isinstance(v, (tuple, list)):
            yield from _flat(v)
        else:
            yield float(v)


def h01(*k):
    k = list(_flat(k))
    x = math.sin(sum((i + 1) * 12.9898 * v for i, v in enumerate(k)) * 78.233) * 43758.5453
    return x - math.floor(x)


RIDGE_Y = 9.95            # the ridge of the main roof: 30 degrees of pitch


PAL = {
    "ground": (0.56, 0.51, 0.52), "kerb": (0.66, 0.60, 0.56), "stone": (0.86, 0.78, 0.66), "stone_dark": (0.58, 0.51, 0.47), "stone_b": (0.80, 0.70, 0.58),
    "plaster_m": (0.93, 0.72, 0.46), "plaster_l": (0.88, 0.54, 0.46), "plaster_r": (0.96, 0.85, 0.60), "plaster_far": (0.84, 0.66, 0.56),
    "roof": (0.78, 0.37, 0.24), "roof2": (0.70, 0.31, 0.22), "roof_far": (0.70, 0.36, 0.28),
    "wood": (0.46, 0.29, 0.19), "wood_old": (0.40, 0.32, 0.26), "door": (0.40, 0.24, 0.17),
    "shutter_blue": (0.27, 0.43, 0.60), "shutter_green": (0.30, 0.47, 0.37), "shutter_red": (0.62, 0.25, 0.22),
    "glass": (0.13, 0.15, 0.22), "glass_lit": (1.00, 0.84, 0.44), "glass_warm": (1.0, 0.80, 0.40),
    "iron": (0.17, 0.16, 0.19), "lantern": (1.00, 0.88, 0.50),
    "cloth_red": (0.76, 0.24, 0.20), "cloth_blue": (0.26, 0.40, 0.62), "cloth_cream": (0.94, 0.86, 0.68), "cloth_ochre": (0.86, 0.60, 0.26),
    "leaf": (0.34, 0.50, 0.26), "leaf_dark": (0.22, 0.36, 0.22), "bloom": (0.90, 0.36, 0.52), "bloom2": (0.96, 0.78, 0.28), "scrub": (0.45, 0.36, 0.24),
    "pot": (0.74, 0.40, 0.26), "debris": (0.55, 0.50, 0.46), "interior": (0.30, 0.24, 0.22), "rope": (0.60, 0.50, 0.38), "puddle": (0.62, 0.70, 0.82),
    "hill": (0.66, 0.52, 0.52), "sea": (0.40, 0.58, 0.70), "far_a": (0.86, 0.68, 0.52), "far_b": (0.80, 0.56, 0.50), "far_c": (0.90, 0.80, 0.62), "far_d": (0.72, 0.60, 0.56),
}
KINDS = {"ground": "cobble", "kerb": "stone", "stone": "stone", "stone_dark": "stone", "stone_b": "stone", "plaster_m": "plaster", "plaster_l": "plaster",
         "plaster_r": "plaster", "plaster_far": "plaster", "far_a": "plaster", "far_b": "plaster", "far_c": "plaster", "far_d": "plaster", "roof": "tile", "roof2": "tile", "roof_far": "tile", "wood": "wood", "wood_old": "wood", "door": "wood",
         "leaf": "leaf", "leaf_dark": "leaf"}
EMISSIVE = ("glass_lit", "glass_warm", "lantern")


# ------------------------------------------------------------------------------------------------------------------------------------- the wall with its openings
def arch_pts(cx, spring, r, a0, a1, n=9):
    return [(cx + r * math.cos(math.radians(a)), spring + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


def wall(x0, x1, ybase, ytop, cols, mat, zf=0.0, t=0.5, world="both"):
    """The front wall of a house: a solid t thick whose front is at zf, cut by the openings of `cols` (each {cx, w, ops: [{kind: rect|arch, y0, y1 | spring, r}]}) so that
    every opening has a real reveal. Piers between the openings, the wall under a sill, over a lintel and the spandrels of an arch are all solids of the wall."""
    z0, z1 = zf, zf + t
    cur = x0
    for c in sorted(cols, key=lambda c: c["cx"]):
        l, r = c["cx"] - c["w"] / 2, c["cx"] + c["w"] / 2
        if l > cur + 1e-6:
            S.box(cur, l, ybase, ytop, z0, z1, mat, world)
        ys = ybase
        for op in sorted(c["ops"], key=lambda o: o["y0"]):
            if op["y0"] > ys + 1e-6:
                S.box(l, r, ys, op["y0"], z0, z1, mat, world)
            if op["kind"] == "rect":
                ys = op["y1"]
            else:
                sp, rad = op["spring"], op["r"]
                top = sp + rad
                cx = c["cx"]
                left = [(l, sp), (l, top), (cx, top)] + arch_pts(cx, sp, rad, 90, 180, 10)[1:-1]
                right = [(r, sp), (cx, top), (r, top)] + [(cx + (cx - p[0]), p[1]) for p in arch_pts(cx, sp, rad, 90, 180, 10)[1:-1]][::-1]
                S.extrude(left, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), z0, z1, mat, world)
                S.extrude(right, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), z0, z1, mat, world)
                ys = top
        if ytop > ys + 1e-6:
            S.box(l, r, ys, ytop, z0, z1, mat, world)
        cur = r
    if x1 > cur + 1e-6:
        S.box(cur, x1, ybase, ytop, z0, z1, mat, world)


# ------------------------------------------------------------------------------------------------------------------------------------- parts
def sill(cx, w, y, zf=0.0, world="both"):
    """A window sill of stone, sloped, 0.16 m out of the wall."""
    S.prism_x([(zf - 0.16, y - 0.10), (zf - 0.16, y - 0.035), (zf + 0.26, y + 0.045), (zf + 0.26, y - 0.10)], cx - w / 2 - 0.08, cx + w / 2 + 0.08, "stone", world)


def lintel(cx, w, y, zf=0.0, world="both"):
    S.box(cx - w / 2 - 0.12, cx + w / 2 + 0.12, y, y + 0.17, zf - 0.07, zf + 0.20, "stone", world)
    S.box(cx - 0.12, cx + 0.12, y - 0.04, y + 0.21, zf - 0.10, zf + 0.20, "stone", world)       # the keystone, a little proud


def voussoirs(cx, spring, r, zf=0.0, world="both", n=9, band=0.15):
    """The ring of stone blocks round an arch: n blocks, each a trapezoid carried 0.07 m out of the wall."""
    for i in range(n):
        a0, a1 = 180.0 - 180.0 * i / n, 180.0 - 180.0 * (i + 1) / n
        q = [(cx + r * math.cos(math.radians(a0)), spring + r * math.sin(math.radians(a0))), (cx + (r + band) * math.cos(math.radians(a0)), spring + (r + band) * math.sin(math.radians(a0))),
             (cx + (r + band) * math.cos(math.radians(a1)), spring + (r + band) * math.sin(math.radians(a1))), (cx + r * math.cos(math.radians(a1)), spring + r * math.sin(math.radians(a1)))]
        S.extrude(q, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), zf - 0.07, zf + 0.20, "stone" if i % 2 else "stone_b", world)


def frame_rect(cx, y0, y1, w, zf, lit):
    """The sashes and the glass of a rectangular window, set 0.30 m back in its reveal."""
    zb = zf + 0.30
    f = 0.05
    for (a0, a1, b0, b1) in ((cx - w / 2, cx + w / 2, y0, y0 + f), (cx - w / 2, cx + w / 2, y1 - f, y1), (cx - w / 2, cx - w / 2 + f, y0, y1), (cx + w / 2 - f, cx + w / 2, y0, y1)):
        S.box(a0, a1, b0, b1, zb, zb + 0.07, "wood")
    S.box(cx - 0.025, cx + 0.025, y0, y1, zb, zb + 0.07, "wood")
    ym = y0 + (y1 - y0) * 0.62
    S.box(cx - w / 2, cx + w / 2, ym - 0.025, ym + 0.025, zb, zb + 0.07, "wood")
    if lit:
        S.quad((cx - w / 2, y0, zb + 0.05), (cx + w / 2, y0, zb + 0.05), (cx + w / 2, y1, zb + 0.05), (cx - w / 2, y1, zb + 0.05), "glass_lit", "A")
        S.quad((cx - w / 2, y0, zb + 0.05), (cx + w / 2, y0, zb + 0.05), (cx + w / 2, y1, zb + 0.05), (cx - w / 2, y1, zb + 0.05), "glass", "B")
    else:
        S.quad((cx - w / 2, y0, zb + 0.05), (cx + w / 2, y0, zb + 0.05), (cx + w / 2, y1, zb + 0.05), (cx - w / 2, y1, zb + 0.05), "glass")


def frame_arch(cx, y0, spring, r, zf, lit):
    zb = zf + 0.30
    f = 0.05
    S.box(cx - r, cx + r, y0, y0 + f, zb, zb + 0.07, "wood")
    S.box(cx - r, cx - r + f, y0, spring, zb, zb + 0.07, "wood")
    S.box(cx + r - f, cx + r, y0, spring, zb, zb + 0.07, "wood")
    S.box(cx - 0.025, cx + 0.025, y0, spring + r - 0.03, zb, zb + 0.07, "wood")
    ym = y0 + (spring - y0) * 0.55
    S.box(cx - r, cx + r, ym - 0.025, ym + 0.025, zb, zb + 0.07, "wood")
    pts = arch_pts(cx, spring, r, 0, 180, 12)
    for i in range(len(pts) - 1):
        S.extrude([(pts[i][0], pts[i][1]), (pts[i + 1][0], pts[i + 1][1]), (pts[i + 1][0], pts[i + 1][1] - f), (pts[i][0], pts[i][1] - f)], (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), zb, zb + 0.07, "wood")
    outline = [(cx - r, y0), (cx + r, y0), (cx + r, spring)] + pts[1:-1][::-1] + [(cx - r, spring)]
    pane = [(p[0], p[1]) for p in outline]
    if lit:
        S.flat(pane, (0, 0, zb + 0.05), (1, 0, 0), (0, 1, 0), "glass_lit", "A")
        S.flat(pane, (0, 0, zb + 0.05), (1, 0, 0), (0, 1, 0), "glass", "B")
    else:
        S.flat(pane, (0, 0, zb + 0.05), (1, 0, 0), (0, 1, 0), "glass")


def shutter_leaf(xh, y0, y1, wleaf, side, zf, mat, world="both", slats=4):
    """One leaf of a shutter lying flat on the wall beside a window, hinged at xh, wleaf wide (side = +1 to the right, -1 to the left): a slab and its battens."""
    xa, xb = (xh, xh + side * wleaf) if side > 0 else (xh - wleaf, xh)
    S.box(xa, xb, y0, y1, zf - 0.075, zf - 0.035, mat, world)
    for k in range(slats):
        yk = y0 + (y1 - y0) * (k + 0.5) / slats
        S.box(xa + 0.03, xb - 0.03, yk - 0.016, yk + 0.016, zf - 0.092, zf - 0.075, mat, world)
    S.box(xa + 0.04, xa + 0.09 if side > 0 else xb - 0.09, y0, y1, zf - 0.092, zf - 0.075, mat, world)


def balcony_rail(cx, hw, y, depth, zf, world="both"):
    """A wrought rail round a balcony of half-width hw: posts, a top rail, bars."""
    ztop = zf - depth
    for x in np.arange(cx - hw + 0.08, cx + hw - 0.05, 0.19):
        S.box(x - 0.012, x + 0.012, y, y + 0.92, ztop + 0.04, ztop + 0.066, "iron", world)
    S.box(cx - hw, cx + hw, y + 0.92, y + 0.96, ztop + 0.03, ztop + 0.08, "iron", world)
    S.box(cx - hw, cx + hw, y, y + 0.03, ztop + 0.03, ztop + 0.08, "iron", world)
    for sg in (-1, 1):
        for zz in np.arange(ztop + 0.12, zf - 0.1, 0.2):
            S.box(cx + sg * (hw - 0.04) - 0.012, cx + sg * (hw - 0.04) + 0.012, y, y + 0.92, zz - 0.012, zz + 0.012, "iron", world)
        S.box(cx + sg * (hw - 0.05), cx + sg * (hw - 0.03), y + 0.92, y + 0.96, ztop + 0.03, zf, "iron", world)


def pot_plant(x, z, y=0.0, r=0.22, h=0.46, bloom=True):
    S.cyl(x, z, r * 0.78, y, y + h, 8, "pot", r1=r)
    S.cyl(x, z, r, y + h, y + h + 0.03, 8, "pot")
    if bloom:
        S.cyl(x, z, r * 0.9, y + h + 0.03, y + h + 0.36, 7, "leaf", "A", r1=r * 0.35)
        for k in range(4):
            a = 2 * math.pi * k / 4 + 0.6
            S.cyl(x + 0.1 * math.cos(a), z + 0.1 * math.sin(a), 0.07, y + h + 0.28, y + h + 0.42, 5, "bloom" if k % 2 else "bloom2", "A", r1=0.01)
        S.cyl(x, z, r * 0.5, y + h + 0.03, y + h + 0.30, 6, "scrub", "B", r1=0.03)       # B: a dry scrub
        for k in range(3):
            a = 2 * math.pi * k / 3
            S.box(x + 0.06 * math.cos(a) - 0.008, x + 0.06 * math.cos(a) + 0.008, y + h + 0.03, y + h + 0.34, z + 0.06 * math.sin(a) - 0.008, z + 0.06 * math.sin(a) + 0.008, "wood_old", "B")


def leaf_cluster(x, y, z, s, nz, seed, mat="leaf"):
    """A leaf of a vine: a flattened bipyramid whose flat side lies on the wall; nz is the way the wall faces (-1: toward the camera)."""
    a = 2 * math.pi * h01(seed, 1)
    rx, ry = s * (0.8 + 0.4 * h01(seed, 2)), s * (0.8 + 0.4 * h01(seed, 3))
    th = 0.05 + 0.04 * h01(seed, 4)
    ring = [(x + rx * math.cos(a + 2 * math.pi * k / 6), y + ry * math.sin(a + 2 * math.pi * k / 6)) for k in range(6)]
    tip = (x, y, z + nz * th)
    for k in range(6):
        p, q = ring[k], ring[(k + 1) % 6]
        S.tri((p[0], p[1], z), (q[0], q[1], z), tip, mat, "B")


def vine(path, zf, seed, thick=0.05, leaves=1.0):
    """A vine on a wall that faces -z: a stem of boxes along `path` ((x, y) points) with branches and leaves. B only."""
    for i in range(len(path) - 1):
        (x0, y0), (x1, y1) = path[i], path[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1e-6:
            continue
        ang = math.degrees(math.atan2(x1 - x0, y1 - y0))
        m = S.mark()
        S.box(-thick / 2, thick / 2, 0, L, zf - 0.05 - thick, zf - 0.05, "wood_old", "B")
        S.rot(m, (0, 0, zf), (0, 0, 1), -ang)
        S.shift(m, (x0, y0, 0))
        n = max(2, int(L / 0.28 * leaves))
        for j in range(n):
            t = (j + 0.4 * h01(seed, i, j)) / n
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            side = 1 if (i + j) % 2 else -1
            s = 0.13 + 0.12 * h01(seed, i, j, 7)
            leaf_cluster(px + side * (0.12 + 0.18 * h01(seed, i, j, 8)), py + 0.1 * h01(seed, j), zf - 0.03 - 0.05 * h01(seed, j, 2), s, -1, (seed, i, j), "leaf" if h01(seed, i, j, 5) < 0.62 else "leaf_dark")
            if h01(seed, i, j, 9) < 0.35:
                S.box(px, px + side * 0.2, py + 0.06, py + 0.085, zf - 0.075, zf - 0.05, "wood_old", "B")


def barrel(x, z, world="both"):
    S.cyl(x, z, 0.30, 0.0, 0.18, 10, "wood", world, r1=0.38)
    S.cyl(x, z, 0.38, 0.18, 0.62, 10, "wood", world, r1=0.38)
    S.cyl(x, z, 0.38, 0.62, 0.80, 10, "wood", world, r1=0.30)
    for y in (0.2, 0.6):
        S.cyl(x, z, 0.385, y - 0.02, y + 0.02, 10, "iron", world)
    S.cyl(x, z, 0.30, 0.80, 0.81, 10, "wood_old", world)


def crate(x, z, s=0.5, y=0.0, world="both", rot=0.0):
    m = S.mark()
    S.box(x - s / 2, x + s / 2, y, y + s, z - s / 2, z + s / 2, "wood", world)
    for a in (-1, 1):
        S.box(x - s / 2 - 0.01, x + s / 2 + 0.01, y + s / 2 + a * s * 0.38 - 0.02, y + s / 2 + a * s * 0.38 + 0.02, z - s / 2 - 0.01, z + s / 2 + 0.01, "wood_old", world)
    if rot:
        S.rot(m, (x, y, z), (0, 1, 0), rot)


# ------------------------------------------------------------------------------------------------------------------------------------- roofs
def roof_gable(x0, x1, zeave, yeave, zridge, yridge, mat, thick=0.13, world="both", rows=True, gap=None):
    """A roof over the street side: a slab with the tiles laid in rows (each row a ridge of its own, in three pieces of varying colour), an eave that stands out and shows
    the ends of the rafters under it. gap = (xa, xb): a part where the roof has fallen in (B)."""
    Ls = math.hypot(zridge - zeave, yridge - yeave)
    pieces = [(x0, x1)] if gap is None else [(x0, gap[0]), (gap[1], x1)]
    for (xa, xb) in pieces:
        if xb - xa < 0.05:
            continue
        S.prism_x([(zeave, yeave), (zridge, yridge), (zridge, yridge - thick), (zeave, yeave - thick)], xa, xb, mat, world)
        if rows:
            nr = int(Ls / 0.24)
            for i in range(nr):
                s0 = (i + 0.5) / nr
                zz, yy = zeave + (zridge - zeave) * s0, yeave + (yridge - yeave) * s0
                seg = 3
                for k in range(seg):
                    xs = xa + (xb - xa) * k / seg
                    xe = xa + (xb - xa) * (k + 1) / seg - 0.012
                    m2 = "roof" if (mat == "roof" and h01(i, k, 3) < 0.7) or (mat != "roof" and h01(i, k, 3) < 0.4) else ("roof2" if mat == "roof" else "roof")
                    S.prism_x([(zz - 0.10, yy - 0.025), (zz, yy + 0.035), (zz + 0.10, yy - 0.025)], xs, xe, m2, world)
    for x in np.arange(x0 + 0.25, x1 - 0.1, 0.55):                                      # the ends of the rafters under the eave
        if gap and gap[0] - 0.1 < x < gap[1] + 0.1:
            continue
        S.box(x - 0.045, x + 0.045, yeave - 0.17, yeave - 0.07, zeave - 0.10, zeave + 0.55, "wood", world)
    S.box(x0, x1, yeave - 0.16, yeave + 0.02, zeave - 0.12, zeave - 0.07, "wood", world)       # the fascia


def chimney(x, z, y0, y1, w=0.62, world="both"):
    S.box(x - w / 2, x + w / 2, y0, y1, z - w / 2, z + w / 2, "plaster_m", world)
    S.box(x - w / 2 - 0.07, x + w / 2 + 0.07, y1, y1 + 0.12, z - w / 2 - 0.07, z + w / 2 + 0.07, "stone", world)
    S.box(x - w / 2 - 0.04, x + w / 2 + 0.04, y1 - 0.18, y1, z - w / 2 - 0.04, z + w / 2 + 0.04, "stone", world)
    S.cyl(x - 0.1, z, 0.12, y1 + 0.12, y1 + 0.45, 6, "pot", world, r1=0.10)
    S.cyl(x + 0.14, z, 0.10, y1 + 0.12, y1 + 0.35, 6, "pot", world, r1=0.09)


# ------------------------------------------------------------------------------------------------------------------------------------- the three houses
def window_set(cx, ysill, ytop, w, zf, shutter_mat, lit=False, kind="rect", spring=None, r=None, shut=None):
    """Everything round and in an opening that has been cut in the wall: the sill, the lintel or the ring of blocks, the sashes and the shutters.
    shut: 'open' (both leaves lie on the wall), 'closed', or None (the shutters are made by the caller)."""
    if kind == "rect":
        sill(cx, w, ysill, zf)
        lintel(cx, w, ytop, zf)
        frame_rect(cx, ysill, ytop, w, zf, lit)
    else:
        sill(cx, w, ysill, zf)
        voussoirs(cx, spring, r, zf)
        frame_arch(cx, ysill, spring, r, zf, lit)
    if shut == "open":
        shutter_leaf(cx - w / 2, ysill, (ytop if kind == "rect" else spring), w / 2, -1, zf, shutter_mat)
        shutter_leaf(cx + w / 2, ysill, (ytop if kind == "rect" else spring), w / 2, 1, zf, shutter_mat)
    elif shut == "closed":
        hh = (ytop if kind == "rect" else spring) - ysill
        for sg in (-1, 1):
            S.box(cx if sg > 0 else cx - w / 2, cx + w / 2 if sg > 0 else cx, ysill, ytop if kind == "rect" else spring, zf - 0.06, zf - 0.025, shutter_mat)
        S.box(cx - w / 2, cx + w / 2, ysill + hh * 0.2, ysill + hh * 0.2 + 0.05, zf - 0.08, zf - 0.06, shutter_mat)
        S.box(cx - w / 2, cx + w / 2, ysill + hh * 0.75, ysill + hh * 0.75 + 0.05, zf - 0.08, zf - 0.06, shutter_mat)
    elif shut == "hang":
        yt = ytop if kind == "rect" else spring
        # the left leaf swung out and hanging from its top hinge, tilted; the right leaf is gone (its two hinges are left)
        m = S.mark()
        S.box(cx - w / 2 - w / 2, cx - w / 2, ysill, yt, zf - 0.075, zf - 0.035, shutter_mat, "B")
        for k in range(4):
            yk = ysill + (yt - ysill) * (k + 0.5) / 4
            S.box(cx - w / 2 - w / 2 + 0.03, cx - w / 2 - 0.03, yk - 0.016, yk + 0.016, zf - 0.092, zf - 0.075, shutter_mat, "B")
        S.rot(m, (cx - w / 2, yt, zf - 0.05), (0, 0, 1), -16)
        m2 = S.mark()
        S.rot(m, (cx - w / 2, yt, zf - 0.05), (1, 0, 0), 30)
        for yy in (ysill + 0.12, yt - 0.15):
            S.box(cx + w / 2, cx + w / 2 + 0.09, yy, yy + 0.04, zf - 0.07, zf - 0.03, "iron", "B")
        # and in A both leaves are shut flat
        for sg in (-1, 1):
            S.box(cx if sg > 0 else cx - w / 2, cx + w / 2 if sg > 0 else cx, ysill, yt, zf - 0.06, zf - 0.025, shutter_mat, "A")


def house_main():
    """The hero house: two floors, a door, a balcony, an arched pair of windows, a gable roof with a chimney. x -3.4 .. 3.4, the front at z = 0."""
    x0, x1 = -3.4, 3.4
    assert FRONT_Z["main"] == 0.0             # the walls of this house are written for the front at z = 0
    cols = [
        {"cx": -2.3, "w": 0.9, "ops": [{"kind": "rect", "y0": 1.05, "y1": 2.55}, {"kind": "arch", "y0": 4.05, "spring": 5.15, "r": 0.45}]},
        {"cx": 0.0, "w": 1.2, "ops": [{"kind": "arch", "y0": 0.0, "spring": 2.0, "r": 0.6}, {"kind": "rect", "y0": 3.72, "y1": 5.95}]},
        {"cx": 2.3, "w": 0.9, "ops": [{"kind": "rect", "y0": 1.05, "y1": 2.55}, {"kind": "arch", "y0": 4.05, "spring": 5.15, "r": 0.45}]},
    ]
    # the wall: the lower part is whole in both moments; the top band (6.0 .. 7.0) is ragged in B where the roof has fallen
    wall(x0, x1, 0.0, 6.0, cols, "plaster_m")
    S.box(-1.7, 0.4, 6.0, 7.0, 0.0, 0.5, "plaster_m")
    S.box(x0, -1.7, 6.0, 7.0, 0.0, 0.5, "plaster_m", "A")
    ragl = [(x0, 6.0), (-1.7, 6.0), (-1.7, 6.9), (-2.1, 6.3), (-2.5, 6.75), (-2.9, 6.2), (-3.4, 6.55)]
    S.extrude(ragl, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.0, 0.5, "plaster_m", "B")
    S.box(0.4, x1, 6.0, 7.0, 0.0, 0.5, "plaster_m", "A")
    rag = [(0.4, 6.0), (x1, 6.0), (x1, 6.7), (3.0, 6.15), (2.55, 6.55), (2.1, 6.1), (1.6, 6.42), (1.2, 6.2), (0.8, 6.6), (0.4, 6.95)]
    S.extrude(rag, (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.0, 0.5, "plaster_m", "B")
    # the side walls and the gable ends (the right one shows over the neighbour)
    for xs0, xs1 in ((x0, x0 + 0.5), (x1 - 0.5, x1)):
        S.prism_x([(0, 0), (8.0, 0), (8.0, 7.2), (4.0, RIDGE_Y - 0.06), (0, 7.5)], xs0, xs1, "plaster_m")
    # the plinth and the corner stones
    S.box(x0 - 0.04, x1 + 0.04, 0.0, 0.34, -0.10, 0.5, "stone_dark")
    for sg, xe in ((-1, x0), (1, x1)):
        y = 0.34
        k = 0
        while y < 6.9:
            hq = 0.34 + 0.04 * h01(k, sg)
            lq = 0.62 if k % 2 == 0 else 0.40
            xa, xb = (xe, xe + lq) if sg < 0 else (xe - lq, xe)
            S.box(xa - (0.03 if sg < 0 else 0), xb + (0.03 if sg > 0 else 0), y, min(y + hq, 7.0), -0.07, 0.5, "stone_b" if k % 3 == 0 else "stone")
            y += hq + 0.02
            k += 1
    # the string course between the floors
    S.prism_x([(-0.17, 3.48), (-0.17, 3.60), (-0.10, 3.70), (0.0, 3.72), (0.0, 3.48)], x0, x1, "stone")
    # windows
    window_set(-2.3, 1.05, 2.55, 0.9, 0.0, "shutter_blue", lit=False, shut="open")
    window_set(2.3, 1.05, 2.55, 0.9, 0.0, "shutter_blue", lit=False, shut="open")
    window_set(-2.3, 4.05, 5.6, 0.9, 0.0, "shutter_green", lit=True, kind="arch", spring=5.15, r=0.45, shut=None)
    shutter_leaf(-2.3 - 0.45, 4.05, 5.15, 0.45, -1, 0.0, "shutter_green", "A")
    shutter_leaf(-2.3 + 0.45, 4.05, 5.15, 0.45, 1, 0.0, "shutter_green", "A")
    window_set(2.3, 4.05, 5.6, 0.9, 0.0, "shutter_green", lit=False, kind="arch", spring=5.15, r=0.45, shut="closed")
    # B: the left arched window's shutters hang crooked, the right one's are gone
    yt = 5.15
    sh_m = S.mark()
    S.box(-3.2 - 0.45, -2.75, 4.05, yt, -0.075, -0.035, "shutter_green", "B")
    for k in range(4):
        yk = 4.05 + (yt - 4.05) * (k + 0.5) / 4
        S.box(-3.2 - 0.45 + 0.03, -2.78, yk - 0.016, yk + 0.016, -0.092, -0.075, "shutter_green", "B")
    S.rot(sh_m, (-2.75, yt, -0.05), (0, 0, 1), -18)
    S.rot(sh_m, (-2.75, yt, -0.05), (1, 0, 0), 24)
    for yy in (4.2, 5.0):
        S.box(-2.75 + 0.0, -2.66, yy, yy + 0.04, -0.07, -0.03, "iron", "B")
    # the door: an arch, a leaf of planks set back, a step, a lantern
    voussoirs(0.0, 2.0, 0.6, 0.0, n=11, band=0.17)
    for i in range(10):
        xa = -0.6 + 1.2 * i / 10
        gone = i in (6, 7, 8)
        S.box(xa + 0.004, xa + 0.116, 0.0, 2.0 + 0.0, 0.26, 0.34, "door", "A" if gone else "both")
    S.box(-0.6, 0.6, 1.0, 1.04, 0.22, 0.38, "iron")
    S.box(-0.6, 0.6, 1.7, 1.74, 0.22, 0.38, "iron")
    S.flat(arch_pts(0.0, 2.0, 0.6, 0, 180, 12) + [(-0.6, 2.0)], (0, 0, 0.30), (1, 0, 0), (0, 1, 0), "door")
    S.box(-0.62, 0.62, 0.0, 0.17, -0.55, 0.0, "stone", "both")
    S.box(-0.74, 0.74, 0.0, 0.09, -0.95, -0.55, "stone", "both")
    # a bracket over the door and a lantern: lit in A, bent and empty in B
    S.box(0.78, 0.82, 2.15, 2.9, -0.05, -0.02, "iron")
    S.box(0.78, 1.06, 2.86, 2.9, -0.28, -0.02, "iron")
    S.cyl(1.06, -0.28, 0.1, 2.34, 2.86, 6, "lantern", "A", r1=0.08)
    S.cyl(1.06, -0.28, 0.12, 2.86, 2.9, 6, "iron", "A")
    S.cyl(1.06, -0.28, 0.01, 2.40, 2.86, 5, "iron", "B", r1=0.01)
    # the balcony: a slab on two corbels, a rail, boxes of flowers (A); in B the right half has fallen
    for sg in (-1, 1):
        cxc = sg * 0.85
        S.prism_x([(0.0, 3.0), (0.0, 3.52), (-0.84, 3.52), (-0.84, 3.44), (-0.58, 3.44), (-0.58, 3.30), (-0.30, 3.30), (-0.30, 3.12)], cxc - 0.11, cxc + 0.11, "stone", "A" if sg > 0 else "both")
    S.box(-1.15, 1.15, 3.52, 3.68, -0.92, 0.0, "stone", "A")
    S.box(-1.15, 0.05, 3.52, 3.68, -0.92, 0.0, "stone", "B")
    balcony_rail(0.0, 1.15, 3.68, 0.92, 0.0, "A")
    for x in (-0.75, -0.25, 0.25, 0.75):
        S.box(x - 0.18, x + 0.18, 3.68, 3.90, -0.86, -0.70, "wood", "A")
        S.cyl(x, -0.78, 0.17, 3.90, 4.22, 6, "leaf", "A", r1=0.06)
        S.cyl(x + 0.07, -0.78, 0.07, 4.05, 4.30, 5, "bloom" if x < 0 else "bloom2", "A", r1=0.01)
    # B: the left half of the slab and its rail hang from the left corbel and have dropped at the free end; stones lie below
    mB = S.mark()
    S.box(-1.15, 0.05, 3.52, 3.68, -0.92, 0.0, "stone", "B")
    for x in np.arange(-1.05, -0.05, 0.19):
        S.box(x - 0.012, x + 0.012, 3.68, 4.60, -0.88, -0.854, "iron", "B")
    S.box(-1.15, -0.1, 4.58, 4.62, -0.9, -0.85, "iron", "B")
    S.box(-1.15 - 0.0, -1.12, 3.68, 4.62, -0.9, 0.0, "iron", "B")
    S.rot(mB, (-1.15, 3.6, -0.46), (0, 0, 1), -19)
    for (x, z, s) in ((0.2, -1.5, 0.4), (-0.3, -1.7, 0.3), (0.6, -1.3, 0.25), (-0.9, -1.4, 0.3)):
        S.box(x - s, x + s, 0.0, s * 0.7, z - s * 0.8, z + s * 0.8, "stone", "B")
    # the french door
    S.box(-0.6, 0.6, 3.72, 5.95, 0.32, 0.42, "wood")
    S.quad((-0.55, 3.8, 0.38), (-0.05, 3.8, 0.38), (-0.05, 5.2, 0.38), (-0.55, 5.2, 0.38), "glass_lit", "A")
    S.quad((0.05, 3.8, 0.38), (0.55, 3.8, 0.38), (0.55, 5.2, 0.38), (0.05, 5.2, 0.38), "glass", "A")
    S.quad((-0.55, 3.8, 0.38), (-0.05, 3.8, 0.38), (-0.05, 5.2, 0.38), (-0.55, 5.2, 0.38), "glass", "B")
    S.quad((0.05, 3.8, 0.38), (0.55, 3.8, 0.38), (0.55, 5.2, 0.38), (0.05, 5.2, 0.38), "glass", "B")
    S.box(-0.03, 0.03, 3.72, 5.95, 0.30, 0.44, "wood")
    S.box(-0.6, 0.6, 5.2, 5.25, 0.30, 0.44, "wood")
    S.box(-0.72, 0.72, 5.95, 6.12, -0.07, 0.20, "stone")
    # the cornice: dentils and a stepped board, then the eave
    for x in np.arange(x0 + 0.1, x1 - 0.1, 0.24):
        S.box(x, x + 0.13, 6.82, 6.97, -0.13, 0.0, "stone", "A" if (x > 0.35 or x < -1.75) else "both")
    S.prism_x([(-0.44, 6.98), (-0.44, 7.10), (-0.30, 7.22), (0.1, 7.28), (0.1, 6.98)], -1.7, 0.4, "stone")
    S.prism_x([(-0.44, 6.98), (-0.44, 7.10), (-0.30, 7.22), (0.1, 7.28), (0.1, 6.98)], x0, -1.7, "stone", "A")
    S.prism_x([(-0.44, 6.98), (-0.44, 7.10), (-0.30, 7.22), (0.1, 7.28), (0.1, 6.98)], 0.4, x1, "stone", "A")
    # the roof: whole in A, and in B the right half has fallen in
    roof_gable(x0 - 0.3, x1 + 0.3, -0.62, 7.24, 4.0, RIDGE_Y, "roof", rows=True, world="A")
    roof_gable(x0 - 0.3, x1 + 0.3, -0.62, 7.24, 4.0, RIDGE_Y, "roof", rows=True, world="B", gap=(0.35, x1 + 0.4))
    # B: what is left of the frame over the part that fell: rafters, some broken short, and a sagging ridge beam
    for i, x in enumerate(np.arange(0.62, x1 + 0.2, 0.55)):
        cut = 0.35 + 0.65 * h01(i, 3)
        zz0, yy0 = -0.62, 7.24
        L = math.hypot(4.62, RIDGE_Y - 7.24)
        m = S.mark()
        S.box(x - 0.055, x + 0.055, 0.0, 0.14, 0.0, L * cut, "wood", "B")
        S.rot(m, (0, 0, 0), (1, 0, 0), 90 - math.degrees(math.atan2(RIDGE_Y - 7.24, 4.62)))
        S.shift(m, (0, yy0 - 0.12, zz0 + 0.0))
    ridge = S.mark()
    S.box(0.5, x1 + 0.3, RIDGE_Y - 0.16, RIDGE_Y, 3.9, 4.1, "wood", "B")
    S.rot(ridge, (0.5, RIDGE_Y - 0.1, 4.0), (0, 0, 1), -7)
    # the chimney
    chimney(-1.9, 2.8, 8.4, 10.4, world="A")
    chimney(-1.9, 2.8, 8.4, 9.5, world="B")
    # B: heaps at the foot, a puddle
    for k in range(34):
        a = 2 * math.pi * h01(k, 1)
        d = 0.9 * math.sqrt(h01(k, 2))
        x, z = 1.6 + d * math.cos(a) * 1.3, -0.9 + d * math.sin(a) * 0.9
        s = 0.1 + 0.16 * h01(k, 3)
        yb = 0.55 * (1 - d / 0.9) ** 1.2
        m = S.mark()
        S.box(x - s, x + s, yb, yb + s * 0.55, z - s * 0.7, z + s * 0.7, "roof" if k % 2 == 0 else "debris", "B")
        S.rot(m, (x, yb, z), (0, 1, 0), 360 * h01(k, 5))
        S.rot(m, (x, yb, z), (1, 0, 0), 40 * (h01(k, 6) - 0.5))
    for k in range(10):
        x, z = -1.0 - 0.7 * h01(k, 1), -1.0 - 0.6 * h01(k, 2)
        s = 0.12 + 0.12 * h01(k, 3)
        S.box(x - s, x + s, 0.0, s * 0.8, z - s, z + s, "stone", "B")
    # B: plaster that has fallen off in patches, cracks (paint: under 8 cm)
    for (cx, cy, w, h, sd) in ((-1.25, 3.12, 1.0, 0.55, 1), (1.15, 3.14, 0.9, 0.5, 2), (-1.4, 6.38, 1.0, 0.5, 3), (1.15, 6.38, 0.7, 0.45, 4), (0.15, 6.5, 0.6, 0.36, 5),
                                (-1.15, 1.45, 0.55, 0.9, 6), (1.05, 1.5, 0.45, 0.8, 7)):
        n = 13
        pts = [(cx + w / 2 * (0.75 + 0.5 * h01(sd, k)) * math.cos(2 * math.pi * k / n), cy + h / 2 * (0.75 + 0.5 * h01(sd, k, 2)) * math.sin(2 * math.pi * k / n)) for k in range(n)]
        S.flat(pts, (0, 0, -0.012), (1, 0, 0), (0, 1, 0), "stone_b", "B")
    x, y = -1.95, 5.5
    for k in range(7):
        x2, y2 = x + 0.05 + 0.22 * (h01(k, 8) - 0.5), y - 0.26
        S.flat([(x - 0.02, y), (x + 0.02, y), (x2 + 0.02, y2), (x2 - 0.02, y2)], (0, 0, -0.02), (1, 0, 0), (0, 1, 0), "iron", "B")
        x, y = x2, y2
    # B: a vine up the left side, round the window and over the string course
    vine([(-3.05, 0.2), (-3.0, 1.2), (-3.12, 2.4), (-3.0, 3.6), (-3.1, 4.6), (-2.9, 5.7)], 0.0, 11, 0.06, 1.1)
    vine([(-3.0, 3.5), (-2.6, 3.9), (-2.1, 3.85)], 0.0, 12, 0.04, 1.0)
    vine([(-3.1, 2.4), (-3.5, 3.0)], 0.0, 13, 0.04, 0.8)
    # washing across the street, from the balcony to the next house (A)
    ropes = S.mark()
    S.box(0.9, 5.0, 4.95, 4.975, -1.0, -0.975, "rope", "A")
    S.rot(ropes, (0.9, 4.96, -1.0), (0, 0, 1), -1.3)
    for i, (xx, mm) in enumerate(((1.7, "cloth_red"), (2.5, "cloth_cream"), (3.3, "cloth_blue"), (4.1, "cloth_ochre"))):
        yy = 4.92 - 0.018 * (xx - 0.9) * 1.0
        S.box(xx - 0.3, xx + 0.3, yy - 0.82 + 0.1 * h01(i, 1), yy, -1.0, -0.98, mm, "A")
    # pots at the door and under the windows
    pot_plant(-1.05, -0.45)
    pot_plant(1.05, -0.45)
    pot_plant(-2.3, -0.30, y=0.0, r=0.2, h=0.4)
    # the roof-edge: fallen tiles in the street (B) are above


def house_left():
    """The house on the left: taller, set back a little, with a shop front under an awning in A, and an altana on its roof."""
    x0, x1, zf = -10.4, -3.4, FRONT_Z["left"]
    cols = [
        {"cx": -9.0, "w": 0.9, "ops": [{"kind": "rect", "y0": 1.05, "y1": 2.55}, {"kind": "rect", "y0": 4.05, "y1": 5.75}, {"kind": "rect", "y0": 6.55, "y1": 7.8}]},
        {"cx": -7.4, "w": 2.0, "ops": [{"kind": "arch", "y0": 0.0, "spring": 1.75, "r": 1.0}, {"kind": "rect", "y0": 4.05, "y1": 5.75}]},
        {"cx": -5.8, "w": 0.9, "ops": [{"kind": "rect", "y0": 1.05, "y1": 2.55}, {"kind": "rect", "y0": 4.05, "y1": 5.75}, {"kind": "rect", "y0": 6.55, "y1": 7.8}]},
        {"cx": -4.4, "w": 0.9, "ops": [{"kind": "rect", "y0": 1.05, "y1": 2.55}, {"kind": "rect", "y0": 4.05, "y1": 5.75}]},
    ]
    wall(x0, x1, 0.0, 8.5, cols, "plaster_l", zf=zf)
    S.box(x0 - 0.04, x1, 0.0, 0.34, zf - 0.08, zf + 0.5, "stone_dark")
    S.prism_x([(zf - 0.17, 3.48), (zf - 0.17, 3.60), (zf - 0.10, 3.70), (zf, 3.72), (zf, 3.48)], x0, x1, "stone")
    S.prism_x([(zf - 0.17, 6.28), (zf - 0.17, 6.40), (zf - 0.10, 6.50), (zf, 6.52), (zf, 6.28)], x0, x1, "stone")
    lits = {(-9.0, 4.05): True, (-5.8, 6.55): True}
    for cx in (-9.0, -5.8, -4.4):
        window_set(cx, 1.05, 2.55, 0.9, zf, "shutter_red", lit=False, shut="open" if cx != -4.4 else "closed")
    for cx in (-9.0, -5.8, -4.4, -7.4):
        window_set(cx, 4.05, 5.75, 0.9 if cx != -7.4 else 2.0, zf, "shutter_blue", lit=lits.get((cx, 4.05), False), shut="open" if cx != -7.4 else None)
    for cx in (-9.0, -5.8):
        window_set(cx, 6.55, 7.8, 0.9, zf, "shutter_green", lit=lits.get((cx, 6.55), False), shut="open")
    # the shop: a wide arch, a counter, an awning of cloth (A) on two posts
    voussoirs(-7.4, 1.75, 1.0, zf, n=13, band=0.2)
    S.box(-8.35, -6.45, 0.0, 0.95, zf + 0.06, zf + 0.34, "wood")
    S.box(-8.45, -6.35, 0.95, 1.02, zf + 0.04, zf + 0.38, "stone")
    S.box(-8.6, -6.2, 0.0, 2.7, zf + 0.46, zf + 0.5, "interior")
    for dx in (-1, 1):
        S.box(-7.4 + dx * 1.45 - 0.05, -7.4 + dx * 1.45 + 0.05, 0.0, 2.5, zf - 1.35, zf - 1.25, "wood")
    aw = S.mark()
    S.box(-8.95, -5.85, 2.45, 2.52, zf - 1.35, zf + 0.0, "cloth_red", "A")
    S.rot(aw, (-7.4, 2.5, zf), (1, 0, 0), 18)
    for k in range(14):
        xx = -8.95 + 3.1 * k / 14
        S.tri((xx, 2.42, zf - 1.32), (xx + 3.1 / 14, 2.42, zf - 1.32), (xx + 1.55 / 14, 2.14, zf - 1.30), "cloth_red" if k % 2 else "cloth_cream", "A")
    # the cornice, the roof edge and the altana
    S.prism_x([(zf - 0.40, 8.46), (zf - 0.40, 8.58), (zf - 0.26, 8.70), (zf + 0.1, 8.74), (zf + 0.1, 8.46)], x0, x1, "stone")
    S.box(x0, x1, 8.74, 9.1, zf, zf + 0.3, "plaster_l")
    S.box(x0 - 0.05, x1 + 0.05, 9.1, 9.2, zf - 0.08, zf + 0.38, "stone")
    S.box(x0, x1, 8.74, 8.94, zf + 0.5, zf + 6.0, "roof_far")
    for px in (-9.6, -8.2, -6.8):
        S.box(px - 0.06, px + 0.06, 9.2, 11.4, 1.6, 1.72, "wood")
        S.box(px - 0.06, px + 0.06, 9.2, 11.4, 3.2, 3.32, "wood")
    for zz in (1.6, 3.2):
        S.box(-9.7, -6.7, 11.4, 11.55, zz, zz + 0.14, "wood")
    for k in range(7):
        S.box(-9.7 + 0.5 * k, -9.7 + 0.5 * k + 0.1, 11.55, 11.68, 1.6, 3.32, "wood")
    for k in range(5):
        S.cyl(-9.4 + 0.65 * k, 2.4, 0.3, 11.68, 11.78, 6, "leaf", "A", r1=0.22)
    S.box(-9.7, -6.7, 11.68, 11.7, 1.6, 3.32, "roof2", "B")
    # B: the shop front stripped, the awning cloth gone (the posts stay), a rusted rail; a vine on the top of the wall
    S.box(-8.35, -6.45, 0.95, 1.2, zf + 0.06, zf + 0.34, "debris", "B")
    vine([(-9.8, 4.0), (-9.7, 5.5), (-9.4, 7.0), (-9.6, 8.4)], zf, 21, 0.05, 1.2)
    # the chimney
    chimney(-6.0, 3.6, 8.94, 10.2, 0.6, "both")
    barrel(-9.2, -0.5, "A")
    crate(-9.6, -0.9, 0.55, 0.0, "A")
    crate(-9.2, -0.95, 0.45, 0.55, "A")
    barrel(-8.8, -0.7, "B")
    crate(-9.5, -1.1, 0.55, 0.0, "B", rot=30)


def house_right():
    """The house on the right: lower, set forward, a roof sloping to the side, a lit window in B (the only one)."""
    x0, x1, zf = 3.4, 9.6, FRONT_Z["right"]
    cols = [
        {"cx": 4.6, "w": 0.9, "ops": [{"kind": "rect", "y0": 1.05, "y1": 2.55}, {"kind": "rect", "y0": 3.9, "y1": 5.4}]},
        {"cx": 6.3, "w": 1.2, "ops": [{"kind": "rect", "y0": 0.0, "y1": 2.35}, {"kind": "rect", "y0": 3.9, "y1": 5.4}]},
        {"cx": 8.0, "w": 0.9, "ops": [{"kind": "rect", "y0": 1.05, "y1": 2.55}, {"kind": "rect", "y0": 3.9, "y1": 5.4}]},
    ]
    wall(x0, x1, 0.0, 6.3, cols, "plaster_r", zf=zf)
    S.box(x0, x1 + 0.05, 0.0, 0.34, zf - 0.08, zf + 0.5, "stone_dark")
    S.prism_x([(zf - 0.15, 3.28), (zf - 0.15, 3.38), (zf - 0.09, 3.46), (zf, 3.48), (zf, 3.28)], x0, x1, "stone")
    for cx in (4.6, 8.0):
        window_set(cx, 1.05, 2.55, 0.9, zf, "shutter_green", lit=False, shut="open")
    window_set(4.6, 3.9, 5.4, 0.9, zf, "shutter_blue", lit=False, shut="closed")
    window_set(8.0, 3.9, 5.4, 0.9, zf, "shutter_blue", lit=False, shut="open")
    window_set(6.3, 3.9, 5.4, 1.2, zf, "shutter_blue", lit=False, shut="open")
    # a warm window in B: the only one lit (the one the player sees from the quay)
    S.quad((5.78, 3.97, zf + 0.335), (6.82, 3.97, zf + 0.335), (6.82, 5.33, zf + 0.335), (5.78, 5.33, zf + 0.335), "glass_warm", "B")
    S.quad((5.78, 3.97, zf + 0.335), (6.82, 3.97, zf + 0.335), (6.82, 5.33, zf + 0.335), (5.78, 5.33, zf + 0.335), "glass_lit", "A")
    # the door of the ground floor, a step, a bench
    S.box(5.62, 6.98, 0.0, 0.16, zf - 0.5, zf, "stone")
    S.box(6.0, 6.6, 0.0, 2.3, zf + 0.30, zf + 0.38, "door")
    lintel(6.3, 1.2, 2.35, zf)
    S.box(4.1, 5.1, 0.0, 0.45, zf - 0.55, zf - 0.2, "wood")
    # the cornice and a roof that slopes to the side
    S.prism_x([(zf - 0.36, 6.26), (zf - 0.36, 6.38), (zf - 0.24, 6.50), (zf + 0.1, 6.54), (zf + 0.1, 6.26)], x0, x1, "stone")
    S.prism_z([(x0, 6.5), (x1 + 0.2, 6.5), (x1 + 0.2, 7.0), (x0, 8.1)], zf, zf + 6.0, "plaster_r")
    S.prism_z([(x0 - 0.05, 6.54), (x0 - 0.05, 8.2), (x1 + 0.3, 7.12), (x1 + 0.3, 6.54)], zf - 0.5, zf + 6.5, "roof2", "A")
    S.prism_z([(x0 - 0.05, 6.54), (x0 - 0.05, 8.2), (x1 + 0.3, 7.12), (x1 + 0.3, 6.54)], zf - 0.5, zf + 6.5, "roof2", "B")
    # a lamp post in the street (A lit, B the bare cage), a bollard
    S.cyl(5.6, -3.6, 0.07, 0.0, 3.4, 6, "iron")
    S.cyl(5.6, -3.6, 0.20, 0.0, 0.5, 6, "iron", r1=0.08)
    S.cyl(5.6, -3.6, 0.28, 3.4, 4.15, 6, "lantern", "A", r1=0.28)
    S.cyl(5.6, -3.6, 0.36, 4.15, 4.3, 6, "iron", "A", r1=0.1)
    for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        S.box(5.6 + sa * 0.26 - 0.02, 5.6 + sa * 0.26 + 0.02, 3.4, 4.15, -3.6 + sb * 0.26 - 0.02, -3.6 + sb * 0.26 + 0.02, "iron", "B")
    S.cyl(5.6, -3.6, 0.36, 4.15, 4.3, 6, "iron", "B", r1=0.1)
    S.cyl(2.1, -2.6, 0.2, 0.0, 0.55, 8, "stone_dark")
    S.cyl(2.1, -2.6, 0.26, 0.55, 0.62, 8, "iron")
    # B: the lit-window house has a vine too, and a cracked step
    vine([(8.4, 0.2), (8.5, 1.5), (8.35, 3.0), (8.55, 4.4)], zf, 31, 0.05, 1.0)
    for k in range(5):
        S.box(7.4 + 0.2 * k, 7.6 + 0.2 * k, 0.0, 0.05 + 0.04 * h01(k), zf - 0.3, zf - 0.1, "stone", "B")


def far_town():
    """What stands behind: a hill of roofs, a bell tower, the sea (nothing: sky) - enough for a skyline."""
    for k, (x, z, w, d, h, m) in enumerate(((-16, 22, 8, 7, 11.0, "plaster_far"), (-6, 28, 7, 6, 14.5, "plaster_far"), (4, 26, 9, 6, 12.0, "plaster_far"), (14, 24, 8, 8, 9.6, "plaster_far"),
                                              (-24, 18, 8, 8, 9.0, "plaster_far"), (22, 20, 9, 8, 8.4, "plaster_far"), (-11, 40, 10, 8, 19.0, "plaster_far"), (9, 44, 12, 8, 17.0, "plaster_far"))):
        m = ("far_a", "far_b", "far_c", "far_d")[k % 4]
        S.box(x - w / 2, x + w / 2, 0.0, h, z - d / 2, z + d / 2, m)
        S.box(x - w / 2 - 0.06, x + w / 2 + 0.06, h - 0.5, h - 0.3, z - d / 2 - 0.12, z + d / 2 + 0.06, "stone")
        for wx in np.arange(x - w / 2 + 1.2, x + w / 2 - 0.8, 1.9):
            for wy in np.arange(2.2, h - 1.5, 3.2):
                lit = h01(k, wx, wy) < 0.18
                zw = z - d / 2 - 0.02
                glass = ((wx - 0.45, wy, zw), (wx + 0.45, wy, zw), (wx + 0.45, wy + 1.3, zw), (wx - 0.45, wy + 1.3, zw))
                S.quad(*glass, "glass_lit" if lit else "glass", "A" if lit else "both")
                if lit:                                                       # a lit window of A is dark in B
                    S.quad(*glass, "glass", "B")
        S.prism_x([(z - d / 2 - 0.4, h), (z, h + 1.6 + 0.2 * (k % 3)), (z + d / 2 + 0.4, h)], x - w / 2 - 0.3, x + w / 2 + 0.3, "roof_far")
    S.box(-1.2, 1.2, 0.0, 17.0, 32.0, 34.4, "stone")
    S.box(-1.4, 1.4, 17.0, 17.6, 31.8, 34.6, "stone_dark")
    S.prism_x([(31.8, 17.6), (33.2, 21.0), (34.6, 17.6)], -1.4, 1.4, "roof_far")
    for (cx, w) in ((-16, 11), (3, 14), (-30, 9)):
        S.prism_z([(cx - w, 0.0), (cx, 6.0), (cx + w, 0.0)], 50.0, 60.0, "hill")


def street():
    S.box(-40, 40, -0.3, 0.0, -14.0, 40.0, "ground")
    S.box(-40, 40, -2.6, 0.0, -14.5, -14.0, "stone_dark")                      # the quay edge
    S.box(-120, 120, -2.62, -2.58, -120.0, -14.4, "sea", "both")
    S.box(-40, 40, 0.0, 0.12, -1.55, -1.25, "kerb")
    S.box(-40, 40, 0.0, 0.12, -1.25, -0.9, "kerb")
    # B: a puddle where the heap is, weeds in the cobbles
    S.flat([(0.8 + 0.7 * math.cos(2 * math.pi * k / 10), -2.2 + 0.4 * math.sin(2 * math.pi * k / 10) * (1 + 0.3 * h01(k))) for k in range(10)], (0, 0.012, 0), (1, 0, 0), (0, 0, 1), "puddle", "B")
    for k in range(46):
        x = -9.8 + 19.6 * h01(k, 1)
        z = -1.0 - 0.45 * h01(k, 2) if k % 3 else -0.45 - 0.3 * h01(k, 2)
        for j in range(4):
            a2 = 2 * math.pi * h01(k, j, 3)
            hh = 0.14 + 0.20 * h01(k, j, 4)
            m = S.mark()
            S.tri((x - 0.02, 0.0, z), (x + 0.02, 0.0, z), (x + 0.0, hh, z), "leaf" if h01(k, j, 6) < 0.6 else "leaf_dark", "B")
            S.rot(m, (x, 0.0, z), (0, 1, 0), math.degrees(a2))
            S.rot(m, (x, 0.0, z), (1, 0, 0), 18 * (h01(k, j, 5) - 0.5))


def reset():
    S.tris.clear()
    S.mats.clear()
    S.worlds.clear()
    GROUPS.clear()


def build():
    """Builds the whole scene again from nothing; GROUPS then says which triangles belong to which part."""
    reset()
    for name, part in (("street", street), ("far_town", far_town), ("main", house_main), ("left", house_left), ("right", house_right)):
        first = S.mark()
        part()
        GROUPS[name] = (first, S.mark())


VIEWS = {
    "street": (Cam((0.9, 1.75, -11.5), (0.3, 3.7, 0.0), 62, 1400, 800)),
    "water": (Cam((9.0, 7.5, -36.0), (-0.5, 6.3, 3.0), 36, 1400, 800)),
}


def main(argv):
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "docs", "images", "study")
    if "--out" in argv:
        i = argv.index("--out")
        out = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    keys = argv or list(VIEWS)
    for key in keys:
        if key not in VIEWS:
            raise SystemExit("no such view: %s (one of %s)" % (key, ", ".join(VIEWS)))
    t = time.time()
    build()
    print("scene: %d triangles in %.1f s" % (len(S.tris), time.time() - t), flush=True)
    os.makedirs(out, exist_ok=True)
    for key in keys:
        for w in "AB":
            t = time.time()
            im = render(S, w, VIEWS[key], PAL, KINDS, EMISSIVE, ss=2, shadow_res=3072, shadow_box=((-14, -3, -12), (14, 16, 10)))
            save(im, os.path.join(out, "study_%s_%s.png" % (key, w)))
            print(key, w, "drawn in %.1f s" % (time.time() - t), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
