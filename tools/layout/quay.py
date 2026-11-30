"""quay.py - the sea front of the harbour, dressed with the kit of architecture.py (docs/DESIGN.md 6.10, S4: the sample "the quay steps").

What the player sees first, and from the whole harbour, is the sea wall: a stone slab 7.5 m high with a gate in it. This module makes it a front of
houses, the way a hill town on the water is: three houses whose fronts are the wall (the lime wash is the material of the wall itself, as it is in the
corridors), a warehouse, the customs house beside the gate, and the two towers of the gate. Everything is made of parts of the kit (architecture.KIT): a window,
a door, a balcony, an awning, a pot, a lamp; and every part has its own look in A and in B (architecture.part, and the table in docs/DESIGN.md 6.10).

The rules that keep the route as it was (tests/test_route.cpp proves it again after the export):
  * the solid of the wall, of the towers and of the customs house is not changed. A wall panel of the front is split into quads of the same plane and
    recoloured (restyle_wall); what is added to the solid is above the top of the wall, out of reach, or is a front 0.45 m deep on the customs house
    (a plane of its own, where its front and the wall used to lie in one plane and fight);
  * everything else is a decal (flat on a wall, 1 to 7.5 cm in front of it) or lies under 1.0 m (a heap, a pot, a counter: nothing to climb);
  * nothing stands on the harbour road, which runs along the quay edge, or on the way from the quay to the sea stair;
  * every point that is added is under the lines of sight from the first frame to the three lamps of the mast (sight_margin).

    python tools/layout/quay.py            list the panels of the sample
"""
import math
import os
import sys
from collections import namedtuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import architecture as ar  # noqa: E402
import city_model as cm  # noqa: E402

GROUND = -6.0        # the ground in front of the wall, from x -36 to 36 (city_model.ground)
PLINTH = 0.8         # the stone foot of a house, over the ground
ATTIC = 1.1          # what a house adds over the top of the wall: its last floor under the cornice
STORY = 3.5          # the first floor of a house is at 3.5 m
Panel = namedtuple("Panel", "i fa fb v n base top y0 length mid")


def wall_panels(first, last):
    """The panels of the sea wall that city_model.build_wall makes for the segments first .. last of cm.WALL (same formulas: the base, the top, the front on the side
    of the sea). A panel is 2 m long, tilted a little against the one before it and 0.1 to 0.2 m in front of or behind it, so a decal is made for each panel and
    never for a run of them. Returns {i: Panel}."""
    W = cm.WALL
    h = cm.ground(W[:, 0], W[:, 1])
    out = {}
    for i in range(first, last + 1):
        a, b = W[i], W[i + 1]
        v = (b - a) / float(np.linalg.norm(b - a))
        n = np.array([-v[1], v[0]])                                              # to the town: the front of the wall (the sea side) is the other side
        near = [float(cm.ground(q[0] + o * n[0], q[1] + o * n[1])) for q in (a, b) for o in (-5.0, -2.5, 2.5, 5.0)]
        base = float(min(h[i], h[i + 1])) - 3.0
        top = float(max([h[i], h[i + 1]] + near)) + 4.5
        fa, fb = a - 0.9 * n, b - 0.9 * n
        mid = 0.5 * (fa + fb)
        out[i] = Panel(i, fa, fb, v, n, base, top, float(cm.ground(mid[0], mid[1] - 0.3)), float(np.linalg.norm(fb - fa)), mid)
    return out


def panel_frame(p):
    """The frame of a panel: the middle of its front, a along it (east), b into the wall, y over the ground in front of it."""
    return ar.Frame(float(p.mid[0]), float(p.mid[1]), p.v, p.n, p.y0)


# The three houses of the sea front, by the panels of the wall that are their front. wash, roof and shutter come from the palette of 6.9 (never the neighbour's);
# ground: what each panel has at its foot; balcony: (the panel, its state); crown: the state of its roof (architecture.crown); attic: what the front goes up over the top of
# the wall; rise: the pitch of the roof; chimney_at: where its chimney stands; the rest is what twelve years did to it in B, each thing with the panel it is on:
# hanging (shutters that hang), breach (a hole torn in the first floor: the window that was there is A only), loss (plaster fallen off: panel, y, w, h), cracks (panel, y,
# length), vines ((first panel, last panel), height), heaps (panel, a, b, radius: fallen stone and tile at the foot), lost_top (panels whose last floor and cornice are
# gone). tide: the height of the line of the sea over the ground (0 m of the model is 6 m over the quay; a first-floor window is 4.1 to 5.55, so the line is at 6.0 and every
# window is under it). Each house is ruined in its own way, so that the front reads at a glance in B: the first has lost half of its roof, its balcony and the shutters of one
# window; the second has no roof and a hole in its wall; the third stands under its old tiles and is overgrown.
# The first house has two panels: the line of sight from the first frame to the lamps of the mast passes over the panels east of it, and a house there would stand in front of
# the lamps (sight_margin). Those panels are the warehouse, which has no roof to show, as a wall of the harbour has none.
HOUSES = [
    dict(name="chandler", panels=(5, 6), wash="plaster1", roof="roof", shutter="shutter2", ground=("door", "shop"), balcony=(0, "fallen"), crown="broken", attic=0.3, rise=1.2,
         chimney_at=0.12, seed=11, tide=6.0, hanging=(1,), breach=(), loss=((1, 5.75, 1.5, 1.8),), cracks=((0, 7.0, 2.6),), vines=(),
         heaps=((0, -0.9, -1.0, 0.8), (1, 0.2, -0.9, 0.7)), lost_top=()),
    dict(name="net-mender", panels=(239, 238, 237), wash="plaster2", roof="roof3", shutter="shutter3", ground=("window", "door", "window"), balcony=(1, "fallen"), crown="gone",
         attic=ATTIC, rise=1.2, chimney_at=0.72, seed=23, tide=6.0, hanging=(2,), breach=((0, 3.7, 1.7, 2.2),), loss=((2, 4.6, 1.4, 1.9),), cracks=((1, 6.0, 2.4),),
         vines=(), heaps=((0, -0.2, -1.1, 0.95), (1, 0.4, -1.5, 0.8)), lost_top=(0, 1)),
    dict(name="rope-maker", panels=(241, 240), wash="plaster6", roof="roof4", shutter="shutter", ground=("window", "door"), balcony=None, crown="whole", attic=ATTIC, rise=1.2,
         chimney_at=0.72, seed=37, tide=6.0, hanging=(0,), breach=(), loss=((1, 5.8, 1.0, 1.3),), cracks=((0, 5.4, 2.2),), vines=((0, 1), 5.4), heaps=((0, -0.9, -0.7, 0.55),),
         lost_top=()),
]
# the warehouse: the wall in stone with two doors, a hoist over each, a slit window and no roof
WAREHOUSE = dict(name="warehouse", panels=(7, 8), wash="stone", seed=53, tide=6.0)
WINDOW_W = 0.85


def restyle_wall(polys, panels, houses):
    """Recolours the front of the sea wall where a house has it. Each front face of a panel (a vertical quad of the solid, stone_dark in both moments) is taken out
    and put back as quads of the same plane: A: the plinth in stone, the rest in the lime wash of the house. B: the plinth, the stone under the line of the sea
    (damp), a band of salt on it, and the lime wash over it. The solid is the same: the faces are in the same plane over the same edges. Returns how many it
    changed. polys: the list of the model (points, material, world, kind)."""
    fronts = {}
    for h in houses:
        for i in h["panels"]:
            fronts[i] = (h, panels[i])
    changed = 0
    out = []
    for pts, mat, world, kind in polys:
        hit = None
        if kind == "solid" and mat == "stone_dark" and world == "both" and len(pts) == 4:
            for i, (h, p) in fronts.items():
                xz = {(round(float(q[0]), 3), round(float(q[2]), 3)) for q in pts}
                want = {(round(float(p.fa[0]), 3), round(float(p.fa[1]), 3)), (round(float(p.fb[0]), 3), round(float(p.fb[1]), 3))}
                ys = sorted(float(q[1]) for q in pts)
                if xz == want and abs(ys[0] - p.base) < 1e-3 and abs(ys[-1] - p.top) < 1e-3:
                    hit = (h, p)
                    break
        if hit is None:
            out.append((pts, mat, world, kind))
            continue
        h, p = hit
        changed += 1
        P = np.asarray(pts, float)

        def band(y0, y1, m, w):
            q = P.copy()
            for k in range(4):
                q[k][1] = y0 if abs(P[k][1] - p.base) < 1e-3 else y1
            return (q, m, w, "solid")
        k = ar.hash01(h["seed"], p.i, 5)
        y_tide = p.y0 + h["tide"] + 0.16 * (k - 0.5)
        y_plinth = p.y0 + PLINTH
        out.append(band(p.base, y_plinth, "stone_dark", "A"))
        out.append(band(y_plinth, p.top, h["wash"], "A"))
        out.append(band(p.base, y_plinth, "stone_dark", "B"))
        out.append(band(y_plinth, y_tide - 0.07, "stone_dark", "B"))
        out.append(band(y_tide - 0.07, y_tide + 0.11, "plaster3", "B"))
        out.append(band(y_tide + 0.11, p.top, h["wash"], "B"))
    polys[:] = out
    return changed


def sight_margin(polys):
    """The rule of city_model.sight_cap, for every point of what was built instead of for a footprint: a point within 3.5 m of the line from the camera of the first frame to
    one of the three lamps of the mast must be 0.8 m under it. Returns (the smallest margin in metres, where it is): a negative number is a point that is in the way. A roof
    with its eaves low and its ridge behind them gets credit for it, which a flat cap of the whole footprint does not give."""
    sx, sy, sz = cm.SPAWN[0] + 2.0, cm.QUAY_Y + 0.2, cm.SPAWN[2] - 3.2
    lamps = [(cm.MAST_XZ[0] + dx, cm.LAMP_Y - 0.6 * cm.LAMP_SIZE - 0.3, cm.LAMP_Z) for dx in (-cm.LAMP_DX, 0.0, cm.LAMP_DX)]
    worst, where = 1e9, None
    for P, mat, world, kind in polys:
        if kind != "solid":
            continue
        for q in np.asarray(P, float):
            if not (-40.0 < q[0] < 40.0 and -70.0 < q[2] < -52.0):
                continue
            for tx, ty, tz in lamps:
                v = np.array([tx - sx, tz - sz])
                length = float(np.linalg.norm(v))
                u = v / length
                rel = np.array([q[0] - sx, q[2] - sz])
                t = float(np.dot(rel, u)) / length
                lateral = abs(float(rel[0] * u[1] - rel[1] * u[0]))
                if 0.0 < t < 1.0 and lateral < 3.5:
                    m = sy + (ty - sy) * t - 0.8 - float(q[1])
                    if m < worst:
                        worst, where = m, (float(q[0]), float(q[1]), float(q[2]))
    return worst, where


WORK_BAYS = ((-10.0, 5.2, 2.5), (15.9, 3.6, 2.15))      # x, width, depth of the two timber work bays of city_model.build_harbour_frontage


def remove_work_bays(polys):
    """Takes the two timber work bays out of the model: city_model.build_harbour_frontage put them in front of the wall as a "human-scale foreground", 2.5 m deep, and
    they stand in front of the doors of the houses that are the foreground now (the door of the third house is behind one). What they were is what the houses are.
    A polygon goes when every point of it is inside the footprint of a bay (with the overhang of its roof) and under 4 m over the ground, which no polygon of the
    wall is (the wall goes down to -9 m). Returns how many went."""
    edge = cm.HARBOUR[3] - 3.0
    z = edge + 7.1
    keep = []
    gone = 0
    for pts, mat, world, kind in polys:
        P = np.asarray(pts, float)
        hit = False
        for x, w, d in WORK_BAYS:
            if (P[:, 0].min() >= x - w / 2 - 0.7 and P[:, 0].max() <= x + w / 2 + 0.7 and P[:, 2].min() >= z - d / 2 - 0.7 and P[:, 2].max() <= z + d / 2 + 0.7
                    and P[:, 1].min() >= GROUND - 0.7 and P[:, 1].max() <= GROUND + 4.0):
                hit = True
                break
        if hit:
            gone += 1
        else:
            keep.append((pts, mat, world, kind))
    polys[:] = keep
    return gone


def kind_of(role, Fp, L, h, j, seed):
    """The ground floor of one panel: a window, a door, a shop front or a warehouse door."""
    sh = h.get("shutter")
    if role == "door":
        ar.door(Fp, 0.0, 1.15, 2.25, (seed + j) % 2 == 0, "door", "both", True, 0.0, lamp=False)
    elif role == "warehouse":                                                                               # a wide arched door, shut, and a hoist over it
        ar.opening_pane(Fp, 0.0, 0.98, -0.05, 2.6, 0.82, -0.02, "stone", "both")
        ar.opening_pane(Fp, 0.0, 0.84, 0.0, 2.6, 0.72, -0.045, "door", "both")
        ar.fpanel(Fp, -0.04, 0.04, -0.065, 0.0, 3.3, "stone_dark", "both")                                   # the line between the leaves
        ar.hoist(Fp, 0.0, 6.0, 1.5)
    elif role == "shop":
        ar.opening_pane(Fp, 0.0, 0.86, -0.05, 2.15, 0.6, -0.02, "stone", "both")
        ar.opening_pane(Fp, 0.0, 0.76, 0.0, 2.15, 0.52, -0.045, "stone_dark", "both")
        ar.fbox(Fp, -0.74, 0.74, -0.5, -0.1, 0.0, 0.9, "wood", "both", sides=(1, 1, 0, 1))                 # the counter: under 1 m, nothing to climb
        ar.awning_part(Fp, 0.0, 2.6, L - 0.1, 1.3, "cloth" if j % 2 else "cloth3")
        ar.fpanel(Fp, -0.6, 0.6, -0.06, 3.0, 3.35, "cloth2", "A")                                           # a sign board over it, in the colour of mustard, never gold
    else:
        ar.window(Fp, 0.0, 1.15, 0.8, 1.15, False, sh if (seed + j) % 3 else None, "window" if ar.hash01(seed, j, 20) < 0.4 else "stone_dark", "both", True)


def dress_house(h, panels):
    """One house of the front: its parts, panel by panel, then its crown. Returns (x0, x1, top over the ground) of the house, for the checks."""
    seed = h["seed"]
    ps = [panels[i] for i in h["panels"]]
    attic = h.get("attic", ATTIC)
    top_rel = max(p.top - p.y0 for p in ps) + attic                                                         # one level for the whole front: the attic fills each panel up to it
    breached = {j for (j, _, _, _) in h["breach"]}
    for j, p in enumerate(ps):
        Fp = panel_frame(p)
        L = p.length
        top = p.top - p.y0
        kind_of(h["ground"][j], Fp, L, h, j, seed)
        ar.band(Fp, -L / 2, L / 2, 3.43, 3.65, "stone")                                                      # the string course
        balc = h["balcony"]
        has_balcony = balc is not None and balc[0] == j
        if has_balcony:
            ar.window(Fp, 0.0, STORY + 0.15, 0.95, 1.9, True, h["shutter"], "window", "both", False)        # a French window on the balcony
            ar.balcony_part(Fp, 0.0, STORY, 2.0, 0.95, "stone", balc[1], True, seed)
        elif j in breached:                                                                                    # the window of A is the hole of B
            ar.window(Fp, 0.0, 4.1, WINDOW_W, 1.45, j % 2 == 0, h["shutter"], "window", "A", True)
        elif j in h["hanging"]:
            ar.window(Fp, 0.0, 4.1, WINDOW_W, 1.45, j % 2 == 0, None, "stone_dark", "both", True)
            ar.shutters(Fp, 0.0, 4.1, WINDOW_W, 1.45, h["shutter"], "hanging")
        else:
            ar.window(Fp, 0.0, 4.1, WINDOW_W, 1.45, j % 2 == 0, h["shutter"], "window" if ar.hash01(seed, j, 21) < 0.4 else "stone_dark", "both", True)
        # the attic: the wall goes on up to the level of the house, in the lime wash (a solid over the reach of anything), and a cornice at its top; where the top is lost it is A only
        w_top = "A" if j in h["lost_top"] else "both"
        ar.fbox(Fp, -L / 2, L / 2, 0.0, 1.8, top, top_rel, h["wash"], w_top, top=False, sides=(1, 0, 0, 0))
        ar.fbox(Fp, -L / 2 - 0.04, L / 2 + 0.04, -0.34, 0.0, top_rel - 0.35, top_rel, "stone", w_top)
    for j, role in enumerate(h["ground"]):                                                                    # a pot at a door: in B it holds scrub
        if role in ("door", "shop"):
            ar.pot(panel_frame(ps[j]), -0.95 if role == "door" else 0.95, -0.45, seed + j)
    for (j, y, w, hh) in h["breach"]:
        ar.breach(panel_frame(ps[j]), 0.0, y, w, hh, seed + j)
    for (j, y, w, hh) in h["loss"]:
        ar.plaster_loss(panel_frame(ps[j]), 0.0, y, w, hh, seed + j)
    for (j, y, length) in h["cracks"]:
        ar.crack(panel_frame(ps[j]), 0.2 * (j % 2), y, length, seed + j)
    for (j, ba, bb, r) in h["heaps"]:
        ar.heap(panel_frame(ps[j]), ba, bb, r, 0.85, seed + j, h["roof"] if h["crown"] != "whole" else None)
    if h["vines"]:
        (j0, j1), vh = h["vines"]
        for j in range(j0, j1 + 1):
            L = ps[j].length
            ar.vine(panel_frame(ps[j]), -L / 2, L / 2, vh, seed + j)
    # the crown: one straight frame through the fronts of the panels (a roof is straight, the wall is a polyline)
    x0, x1 = ps[0].fa, ps[-1].fb
    v = (x1 - x0) / float(np.linalg.norm(x1 - x0))
    mid = 0.5 * (x0 + x1)
    F = ar.Frame(float(mid[0]), float(mid[1]), v, np.array([-v[1], v[0]]), ps[0].y0)
    W = float(np.linalg.norm(x1 - x0))
    ar.crown(F, -W / 2, W / 2, top_rel, 2.6, h["rise"], h["roof"], h["wash"], h["crown"], seed, h["chimney_at"])
    return float(x0[0]), float(x1[0]), top_rel + h["rise"]


def dress_warehouse(w, panels):
    """The two panels east of the first house: the wall of a harbour warehouse in the limestone of the town (the lime wash of the others is stone here), two wide doors with
    a hoist over each, a string course, a slit window, and a band for a cornice at the top of the wall, which is not raised and has nothing that stands out of it: the line of
    sight to the lamps of the mast passes over it. In B the hoists are stumps, the plaster is gone in a patch, there is a crack and a heap at the foot of a door."""
    ps = [panels[i] for i in w["panels"]]
    top = 0.0
    for j, p in enumerate(ps):
        Fp = panel_frame(p)
        L = p.length
        top = p.top - p.y0
        kind_of("warehouse", Fp, L, w, j, w["seed"])
        ar.band(Fp, -L / 2, L / 2, 3.93, 4.13, "stone_dark")
        ar.window(Fp, 0.0, 4.9, 0.34, 1.1, True, None, "stone_dark", "both", False)
        ar.band(Fp, -L / 2, L / 2, top - 0.4, top - 0.06, "stone")                                           # the cornice is a band: a solid in front of the wall would stand in the line of sight
    ar.plaster_loss(panel_frame(ps[0]), 0.0, 4.6, 1.3, 2.0, w["seed"])
    ar.crack(panel_frame(ps[1]), 0.1, top - 0.6, 3.0, w["seed"])
    ar.heap(panel_frame(ps[1]), -0.3, -1.0, 0.8, 0.8, w["seed"], None)


def dress_gate(panels):
    """The two towers of the sea gate (4 x 4.4 m, 12.5 m over the ground, stone, in both moments; city_model.build_wall): courses, slits, a ring of corbels
    under the top, and over the gate in A the arms of the town. In B the top of each tower is broken."""
    wx, wz = cm.WALL_POINTS[0]
    for sgn in (-1, 1):
        cx = wx + sgn * 4.5
        F = ar.Frame(cx, wz - 2.2, (1.0, 0.0), (0.0, 1.0), GROUND)
        top = 12.5
        for y in (2.9, 5.4, 7.9, 10.4):
            ar.band(F, -2.0, 2.0, y - 0.07, y + 0.07, "stone_dark")
        for y, dy in ((3.6, 1.2), (8.4, 1.2)):
            ar.window(F, 0.0, y, 0.34, dy, True, None, "stone_dark", "both", False)
        ar.fbox(F, -2.25, 2.25, -0.3, 4.7, top - 0.9, top - 0.45, "stone", "both")                          # the corbels: a ring under the top, over the reach of everything
        for k in range(5):                                                                                  # B: the broken top
            a = -1.7 + 0.85 * k
            hh = 0.5 + 1.3 * ar.hash01(sgn, k, 3)
            ar.fbox(F, a - 0.34, a + 0.34, -0.1, 0.5, top, top + hh, "stone", "B")
        ar.fbox(F, -1.9, -0.9, 3.6, 4.4, top, top + 1.1, "stone", "B")
        Fs = ar.Frame(cx - sgn * 2.0, wz, (0.0, -1.0 * -sgn), (-sgn * 1.0, 0.0), GROUND)                   # the side facing the gate: courses
        for y in (2.9, 5.4, 7.9):
            ar.band(Fs, -2.0, 2.0, y - 0.07, y + 0.07, "stone_dark")
    F = ar.Frame(wx, wz - 2.2, (1.0, 0.0), (0.0, 1.0), GROUND)
    ar.fdisc(F, 0.0, 9.6, 0.95, -0.03, "stone", "A")                                                       # the arms of the town over the gate, in A
    ar.fdisc(F, 0.0, 9.6, 0.7, -0.05, "cloth3", "A")
    ar.fdisc(F, 0.0, 9.6, 0.32, -0.07, "stone", "A")


def dress_customs():
    """The customs house (10 x 7 m, plaster3, 7 m in A and 3.5 m in B; city_model.build_harbour). Its front was one plane with the wall behind it, so the two faces
    fought; it gets a front of its own 0.45 m deep, and the front is dressed: in A two floors, with blind arches, pedimented windows, a cornice and the arms; in B
    what is left of the ground floor, stained and broken."""
    cx, cz = 22.0, -64.5
    F = ar.Frame(cx, cz, (1.0, 0.0), (0.0, 1.0), GROUND)
    for k in range(4):                                                                                       # in four pieces of 2.5 m: one solid, a front that sorts well
        a0, a1 = -5.0 + 2.5 * k, -2.5 + 2.5 * k
        sides = (1, 1 if k == 3 else 0, 0, 1 if k == 0 else 0)
        ar.fbox(F, a0, a1, -0.45, 0.0, 0.0, 7.0, "plaster3", "A", top=False, sides=sides)
        ar.fbox(F, a0, a1, -0.45, 0.0, 0.0, 3.5, "plaster3", "B", top=True, sides=sides)
    Fd = F.at(0.0, -0.45)                                                                                   # the new plane
    ar.band(Fd, -5.0, 5.0, -0.1, 0.9, "stone_dark")
    for a in (-3.4, -1.1, 1.1, 3.4):                                                                         # ground floor: four blind arches, a door in the middle two
        if a in (-1.1, 1.1):
            ar.door(Fd, a, 1.5, 2.6, True, "door", "both", False, 0.0)
        else:
            ar.opening_pane(Fd, a, 0.85, 0.9, 2.2, 0.8, -0.02, "stone", "both")
            ar.opening_pane(Fd, a, 0.7, 0.9, 2.2, 0.66, -0.045, "stone_dark", "both")
    ar.band(Fd, -5.0, 5.0, 3.43, 3.65, "stone", "A")
    for a in (-3.4, -1.1, 1.1, 3.4):                                                                         # first floor: four windows with a pediment, in A
        ar.window(Fd, a, 4.2, 0.9, 1.75, True, "shutter2", "window", "A", True)
        ar.fpoly(Fd, [(a - 0.85, -0.04, 6.15), (a + 0.85, -0.04, 6.15), (a, -0.04, 6.75)], "stone", "A")
    ar.band(Fd, -5.0, 5.0, 6.62, 6.98, "stone", "A")                                                         # the cornice, a band: the skin is 0.45 m nearer the lamps of the line of sight
    ar.fdisc(Fd, 0.0, 5.55, 0.45, -0.03, "stone", "A")
    ar.fdisc(Fd, 0.0, 5.55, 0.3, -0.05, "cloth", "A")
    ar.tide_line(Fd, -5.0, 5.0, 3.0, 0.9, 41)                                                               # B: it is all under the line of the sea
    for k in range(6):                                                                                       # B: the broken top of what is left
        a = -4.4 + 1.75 * k
        ar.fbox(Fd, a - 0.4, a + 0.4, -0.1, 0.45, 3.5, 3.5 + 0.35 + 0.9 * ar.hash01(5, k), "plaster3", "B")


def foreground(houses, panels):
    """The tier-3 things at the foot of the front: a lamp, the bunting of the fair on poles, the washing, crates and barrels. Over the quay, in front of the wall,
    never on the road (z -73 .. -71) and never within 2 m of the stair to the gate."""
    F = ar.Frame(0.0, -64.0, (1.0, 0.0), (0.0, 1.0), GROUND)
    ar.lamp(F, 11.4, -1.5)                                                                                    # the lamp of the sample, in front of the door of the first house
    for x in (9.3, 15.8):                                                                                      # two poles, and the bunting of the fair between them and the lamp
        ar.fdrum(F, x, -1.5, 0.06, 0.0, 4.4, "wood", "both", 6, "wood")
    ar.bunting(F, 9.3, 11.4, 4.2, 3.75, -1.5, 1)
    ar.bunting(F, 11.4, 15.8, 3.75, 4.2, -1.5, 2)
    ar.crate(F, 14.6, -1.15, 0.7)
    ar.crate(F, 15.4, -1.0, 0.55)
    ar.barrel(F, 13.7, -0.95)
    ar.washing(F, -17.8, -10.4, 5.9, -0.35, 3)                                                               # across two houses, 5.9 m up
    ar.bollard(F, 7.3, -0.6)                                                                                  # a stone at the corner of a house, against the wheels of a cart
    ar.bollard(F, -7.4, -0.7)


def build(emit_polys):
    """Dresses the sea front into the list `emit_polys` (the model's POLYS, or a list for a check): restyles the wall, takes the work bays out, then makes the parts.
    Call it after the model has built the wall, the harbour and the houses. Returns a dict: restyled (how many faces of the wall), bays (how many polygons of the work
    bays went), first (the index of the first polygon that the sample added), spans (x0, x1 and the top over the ground of each house), panels, and parts: {house name,
    "warehouse", "gate", "customs", "foreground": the records of its parts}."""
    panels = wall_panels(5, 8)
    panels.update(wall_panels(237, 241))
    ar.PART_LOG.clear()
    n = restyle_wall(emit_polys, panels, HOUSES + [WAREHOUSE])
    bays = remove_work_bays(emit_polys)
    first = len(emit_polys)
    ar.set_emitter(lambda pts, mat, world="both", kind="solid": emit_polys.append((np.asarray(pts, float), mat, world, kind)))
    spans, parts = [], {}
    for h in HOUSES:
        mark = len(ar.PART_LOG)
        spans.append(dress_house(h, panels))
        parts[h["name"]] = list(ar.PART_LOG[mark:])
    for name, fn in (("warehouse", lambda: dress_warehouse(WAREHOUSE, panels)), ("gate", lambda: dress_gate(panels)), ("customs", dress_customs),
                     ("foreground", lambda: foreground(HOUSES, panels))):
        mark = len(ar.PART_LOG)
        fn()
        parts[name] = list(ar.PART_LOG[mark:])
    return dict(restyled=n, bays=bays, first=first, spans=spans, panels=panels, parts=parts)


WEAR = ("plaster_loss", "breach", "crack", "vine", "shutters", "heap", "balcony", "crown")           # the parts that are damage
WEAR_SURFACE = ("plaster_loss", "breach", "crack", "vine", "shutters")                                 # of them, the ones that mark the surface of a front


def wear(house, records, panels):
    """How much of the surface of the front of a house is worn in B: the area of what only B has in the parts that mark a surface (a patch of bare stone, a hole, a crack, a
    vine, a shutter that hangs) over the area of the front (its panels by their height). Returns (area, front). The parts that are not a surface (a roof, a balcony, a heap)
    are counted as kinds of wear, not as area."""
    front = sum(panels[i].length * (panels[i].top - panels[i].y0) for i in house["panels"])
    return sum(r["area_B"] for r in records if r["name"] in WEAR_SURFACE), front


if __name__ == "__main__":
    ps = wall_panels(5, 8)
    ps.update(wall_panels(237, 241))
    for i, p in sorted(ps.items()):
        print("panel %3d: front from (%.2f, %.2f) to (%.2f, %.2f), %.2f m long, top %.2f (%.2f m over the ground)" % (i, p.fa[0], p.fa[1], p.fb[0], p.fb[1], p.length, p.top, p.top - p.y0))
