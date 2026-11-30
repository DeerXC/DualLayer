"""layout_study.py - the map study of the first district (docs/DESIGN.md 7.14, 7.16): the sea front, the gate and the lower town laid out three ways as clay models, and each held to
the same numbers. It needs the built model of the town (tools/layout/city_model.py) for what lies round the study (the quay, the gorge, the rock, the hills and the other districts);
inside the box of the study (BOX) the model's own houses, walls and ground are taken out and the plan puts its own in.

A plan (layout_plans.py) is data: terraces, streets, squares, stairs, a few lots placed by hand, the fronts along which the rest of the lots are made, the reserved lines of sight (a
landmark that must be seen from a place) and the graph of the ways. This file makes the lots, builds the clay scene, casts rays and measures.

This file is the library; the commands are in layout_run.py (the numbers and the pictures), layout_check.py (the checks) and map_audit.py (the model as it is). The built model is read
from build/model_state.pkl, which ensure_state() writes the first time (about 5 minutes).
"""
import json
import math
import os
import pickle
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import city_model as cm  # noqa: E402
import town_style  # noqa: E402
from render3d import Cam, Scene, render, save  # noqa: E402

BOX = (-52.0, -66.0, 46.0, -26.0)           # x0, z0, x1, z1 of the study: the lower town between the sea wall and the rim of the gorge
T1Y, T2Y, T3Y = -3.0, 0.0, 3.0              # the three terraces of the lower town (the model: -3, 0 and 3, held by retaining walls)
Z_WALL, Z_T12, Z_T23 = -62.2, -43.0, -29.4  # the inner face of the sea wall, the foot of the wall between terraces 1 and 2, and between 2 and 3
Z_FRONT = -64.0                             # the quay face of the sea front
QUAY = -6.2
STOREY, GROUND_H = 3.1, 3.5


def h01(*k):
    return cm.hash01(*k)


def ss(e0, e1, v):
    t = np.clip((np.asarray(v, float) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def terrace_y(x, z):
    """The height of the ground of the study at (x, z): three terraces."""
    return T1Y if z < Z_T12 else T2Y if z < Z_T23 else T3Y


def zone_of(z):
    return "T1" if z < Z_T12 else "T2" if z < Z_T23 else "T3"


ZONES = {"T1": (Z_WALL + 0.1, Z_T12 - 0.6), "T2": (Z_T12 + 0.8, Z_T23 - 0.6), "T3": (Z_T23 + 0.5, BOX[3])}


# ------------------------------------------------------------------------------------------------------------------------------------- lots
def make_lot(cx, cz, w, d, ang, floor_y, floors, roof="gable", rise=2.2, y0=None, tag="", cls="standard", eaves=None):
    e = floor_y + GROUND_H + STOREY * (floors - 1) if eaves is None else eaves
    return dict(cx=float(cx), cz=float(cz), w=float(w), d=float(d), ang=float(ang), floor=float(floor_y), floors=int(floors), eaves=float(e), roof=roof, rise=float(rise),
                y0=float(floor_y - 3.6 if y0 is None else y0), tag=tag, cls=cls, out=cm.rect(cx, cz, w, d, ang))


def lot_top(lot):
    return lot["eaves"] + (lot["rise"] if lot["roof"] in ("gable", "hip") else 0.0)


def fit_to_caps(lot, caps):
    """Lowers a lot until it stands under every reserved line of sight (a list of functions of the footprint that give the highest point that the footprint may have, or None).
    Returns the lot, or None when even one storey with a flat roof is too tall. `lowered` is the number of storeys taken away."""
    cap = None
    for fn in caps:
        c = fn(lot["out"])
        if c is not None:
            cap = c if cap is None else min(cap, c)
    lot["lowered"] = 0
    if cap is None or lot_top(lot) <= cap:
        return lot
    f0 = lot["floors"]
    while lot_top(lot) > cap and lot["floors"] > 1:
        lot["floors"] -= 1
        lot["eaves"] = lot["floor"] + GROUND_H + STOREY * (lot["floors"] - 1)
    if lot_top(lot) > cap:
        lot["roof"] = "flat"
        lot["rise"] = 0.0
    if lot_top(lot) > cap or lot["eaves"] - lot["floor"] < 3.0:
        return None
    lot["lowered"] = f0 - lot["floors"] + (1 if lot["roof"] == "flat" and lot["floors"] == 1 else 0)
    return lot


def line_cap(eye, target, lateral=3.5, margin=0.8):
    """The cap of a reserved line of sight from eye to target (x, y, z each) for a footprint: the same rule as city_model.sight_cap, for any line."""
    e = np.asarray(eye, float)
    t = np.asarray(target, float)
    v = np.array([t[0] - e[0], t[2] - e[2]])
    length = float(np.linalg.norm(v))
    u = v / length

    def cap(out):
        cx = sum(q[0] for q in out) / len(out)
        cz = sum(q[1] for q in out) / len(out)
        best = None
        for px, pz in list(out) + [(cx, cz)]:
            rel = np.array([px - e[0], pz - e[2]])
            tt = float(np.dot(rel, u)) / length
            lat = abs(float(rel[0] * u[1] - rel[1] * u[0]))
            if 0.0 < tt < 1.0 and lat < lateral:
                y = e[1] + (t[1] - e[1]) * tt - margin
                best = y if best is None else min(best, y)
        return best
    return cap


def fill_front(plan, front, lots, blockers, caps):
    """Makes the lots along one front: a polyline, the side of it, how far the face of a lot stands from the middle line, the zone (the terrace) and a seed."""
    c = np.asarray(front["line"], float)
    L = cm.lengths(c)[-1]
    s = front.get("start", 1.0)
    end = front.get("end", L - 1.0)
    k = int(front.get("seed", 1)) * 1000
    side = front.get("side", 1)
    zlo, zhi = ZONES[front["zone"]]
    skips = front.get("skip", ())
    while s < end - 3.5:
        k += 1
        wlo, whi = front.get("w", (5.4, 7.6))
        dlo, dhi = front.get("d", (7.0, 9.0))
        org = front.get("organic")
        w = wlo + (whi - wlo) * (h01(k, 1) ** (1.35 if org else 1.0))
        d = dlo + (dhi - dlo) * h01(k, 2)
        if org and h01(k, 8) < org.get("wide", 0.0):
            w *= 1.55                                                              # two plots bought together
        placed = False
        for fw, fd in ((1.0, 1.0), (0.85, 1.0), (1.0, 0.9), (0.8, 0.9)):
            ww, dd = w * fw, d * fd
            if ww < 4.4 or dd < 4.2 or s + ww > end:
                continue
            if any(a <= s + ww / 2 <= b for a, b in skips):
                break
            p, v = cm.at(c, (s + ww / 2) / L)
            n = np.array([-v[1], v[0]]) * side
            ang = math.atan2(v[1], v[0]) + (0.0 if side > 0 else math.pi)
            jo = org["setback"] * h01(k, 5) if org else 0.0                         # a house stands back from its neighbours
            if org:
                ang += math.radians(org["skew"]) * (2.0 * h01(k, 6) - 1.0)           # and is a little turned
            ctr = p + n * (front["off"] + jo + dd / 2)
            out = cm.rect(float(ctr[0]), float(ctr[1]), ww, dd, ang)
            if any(not (BOX[0] <= q[0] <= BOX[2] and zlo <= q[1] <= zhi) for q in out):
                continue
            if any(cm.overlaps(out, b) for b in blockers) or any(cm.overlaps(out, l["out"]) for l in lots):
                continue
            ok = True
            xs = np.array([q[0] for q in out] + [ctr[0]])
            zs = np.array([q[1] for q in out] + [ctr[1]])
            for name, (line, hw) in plan["street_lines"].items():
                margin = 0.12 if name == front.get("street") else 0.35        # a lot on the front of a street stands at its edge; any other street keeps 0.35 m clear
                if float(cm.distance_to(line, xs, zs)[0].min()) < hw + margin:
                    ok = False
                    break
            if not ok:
                continue
            floors = front.get("floors", (2, 3))
            nfl = floors[0] + (1 if (floors[1] > floors[0] and h01(k, 3) < front.get("tall", 0.4)) else 0)
            roof = "gable"
            if org and h01(k, 9) < org.get("hip", 0.0) and ww < 6.4:
                roof = "hip"
            lot = make_lot(ctr[0], ctr[1], ww, dd, ang, terrace_y(*ctr), nfl, roof, 1.8 + 0.8 * h01(k, 4), tag=front.get("tag", ""), cls=front.get("cls", "standard"))
            if org and roof == "gable" and h01(k, 10) < org.get("gable_end", 0.0):
                lot["ridge"] = "across"
            lot = fit_to_caps(lot, caps)
            if lot is None:
                plan["dropped"] = plan.get("dropped", 0) + 1
                s += 1.0
                placed = True
                break
            lots.append(lot)
            s += ww + front.get("gap", 0.4 if org else 0.15) + (org["yard"] * (1.0 + 3.0 * h01(k, 7)) if org and h01(k, 11) < org.get("yard_p", 0.0) else 0.0)
            placed = True
            break
        if not placed:
            s += 1.2
    return lots


def infill(plan, lots, blockers, caps, seed=7):
    """The yards between the rows: low sheds (one storey, a flat roof, 3 m) on the free ground of the first two terraces, so that a plan has what the town has between its houses (the model has
    sheds, woodpiles and arbours in every yard, docs/DESIGN.md 7.8). They stand under the same reserved lines of sight as the houses, keep 0.8 m from every street and are the same in every plan."""
    for ix, x in enumerate(np.arange(-49.0, 44.0, 3.4)):
        for iz, (za, zb) in enumerate(((-60.5, -44.0), (-41.6, -30.4))):
            for z in np.arange(za + 1.6, zb - 1.6, 3.3):
                if h01(seed, ix, int(z * 3)) > 0.40:
                    continue
                w, d = 3.0 + 1.4 * h01(seed, ix, iz, 1), 3.0 + 1.0 * h01(seed, ix, iz, 2)
                cx, cz = x + 2.0 * (h01(seed, ix, iz, 3) - 0.5), z + 1.6 * (h01(seed, ix, iz, 4) - 0.5)
                out = cm.rect(cx, cz, w, d, 0.0)
                zone = zone_of(cz)
                zlo, zhi = ZONES[zone]
                if any(not (BOX[0] <= q[0] <= BOX[2] and zlo <= q[1] <= zhi) for q in out):
                    continue
                if any(cm.overlaps(out, b) for b in blockers) or any(cm.overlaps(out, l["out"]) for l in lots):
                    continue
                xs = np.array([q[0] for q in out] + [cx])
                zs = np.array([q[1] for q in out] + [cz])
                if any(float(cm.distance_to(line, xs, zs)[0].min()) < hw + 0.8 for line, hw in plan["street_lines"].values()):
                    continue
                lot = make_lot(cx, cz, w, d, 0.0, terrace_y(cx, cz), 1, "flat", 0.0, tag="shed", cls="infill", eaves=terrace_y(cx, cz) + 3.0)
                lot = fit_to_caps(lot, caps)
                if lot is not None:
                    lots.append(lot)
    return lots


# ------------------------------------------------------------------------------------------------------------------------------------- the clay scene
CLAY = {
    "ground": (0.70, 0.64, 0.58), "street": (0.58, 0.53, 0.50), "square": (0.62, 0.57, 0.54), "terrace": (0.72, 0.66, 0.60), "stairs": (0.66, 0.60, 0.55),
    "wall1": (0.84, 0.77, 0.68), "wall2": (0.80, 0.72, 0.64), "wall3": (0.76, 0.68, 0.60), "roof": (0.60, 0.45, 0.40), "hero": (0.90, 0.78, 0.60), "hero_roof": (0.72, 0.52, 0.44),
    "tower": (0.82, 0.74, 0.64), "tree": (0.66, 0.70, 0.55), "parapet": (0.78, 0.72, 0.66), "water": (0.52, 0.64, 0.72), "sea": (0.40, 0.58, 0.70),
    "c_wall": (0.80, 0.74, 0.68), "c_roof": (0.62, 0.50, 0.46), "c_ground": (0.68, 0.63, 0.58), "c_dark": (0.55, 0.50, 0.48),
}
KINDS = {"street": "cobble", "square": "cobble", "stairs": "stone", "ground": "stone", "c_ground": None}
DECAL = ("street", "square")
_CLASS_TO_CLAY = {"stone": "c_wall", "plaster": "c_wall", "tile": "c_roof", "paint": "c_dark", "wood": "c_dark", "iron": "c_dark", "metal": "c_roof", "water": "sea", "gold": "c_roof", "light": "c_dark"}


def add_lot(S, lot):
    w, d = lot["w"], lot["d"]
    m = S.mark()
    hero = lot["cls"] == "hero"
    wall = "hero" if hero else ("wall1", "wall2", "wall3")[min(lot["floors"], 3) - 1]
    S.box(-w / 2, w / 2, lot["y0"], lot["eaves"], -d / 2, d / 2, wall)
    rmat = "hero_roof" if hero else "roof"
    if lot["roof"] == "gable" and lot.get("ridge") == "across":                     # the gable end faces the street
        S.prism_z([(-w / 2 - 0.45, lot["eaves"]), (0.0, lot["eaves"] + lot["rise"]), (w / 2 + 0.45, lot["eaves"])], -d / 2 - 0.25, d / 2 + 0.25, rmat)
    elif lot["roof"] == "gable":
        S.prism_x([(-d / 2 - 0.45, lot["eaves"]), (0.0, lot["eaves"] + lot["rise"]), (d / 2 + 0.45, lot["eaves"])], -w / 2 - 0.25, w / 2 + 0.25, rmat)
    elif lot["roof"] == "hip":                                                       # a tent roof: four faces to one point
        e, a, b, apex = lot["eaves"], w / 2 + 0.3, d / 2 + 0.3, (0.0, lot["eaves"] + lot["rise"], 0.0)
        cs = [(-a, e, -b), (a, e, -b), (a, e, b), (-a, e, b)]
        for i in range(4):
            S.tri(cs[i], cs[(i + 1) % 4], apex, rmat)
    else:
        S.box(-w / 2 - 0.15, w / 2 + 0.15, lot["eaves"], lot["eaves"] + 0.35, -d / 2 - 0.15, d / 2 + 0.15, "parapet")
    S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(lot["ang"]))
    S.shift(m, (lot["cx"], 0.0, lot["cz"]))


def ribbon(S, pts, w, mat, y_fn=terrace_y, lift=0.04):
    c = np.asarray(pts, float)
    for i in range(len(c) - 1):
        a, b = c[i], c[i + 1]
        v = (b - a) / max(float(np.linalg.norm(b - a)), 1e-9)
        n = np.array([-v[1], v[0]]) * w / 2
        ya = y_fn(a[0], a[1]) + lift
        yb = y_fn(b[0], b[1]) + lift
        S.quad((a[0] + n[0], ya, a[1] + n[1]), (b[0] + n[0], yb, b[1] + n[1]), (b[0] - n[0], yb, b[1] - n[1]), (a[0] - n[0], ya, a[1] - n[1]), mat)


def flat_poly(S, poly, y, mat):
    S.flat([(p[0], p[1]) for p in poly], (0.0, y + 0.05, 0.0), (1, 0, 0), (0, 0, 1), mat)


def add_stair(S, a, b, w, y0, y1):
    """A stair from a (low, y0) to b (high, y1), w wide: one box for each tread, from the low ground to the top of the tread."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    v = b - a
    L = float(np.linalg.norm(v))
    n = max(2, int(round((y1 - y0) / 0.19)))
    ang = math.atan2(v[1], v[0])
    for i in range(n):
        ctr = a + v * (i + 0.5) / n
        top = y0 + (y1 - y0) * (i + 1) / n
        m = S.mark()
        S.box(-L / n / 2, L / n / 2, y0 - 0.2, top, -w / 2, w / 2, "stairs")
        S.rot(m, (0, 0, 0), (0, 1, 0), -math.degrees(ang))
        S.shift(m, (ctr[0], 0.0, ctr[1]))


def stair_rect(a, b, w):
    a, b = np.asarray(a, float), np.asarray(b, float)
    v = b - a
    L = float(np.linalg.norm(v))
    ctr = (a + b) / 2
    return cm.rect(float(ctr[0]), float(ctr[1]), L, w, math.atan2(v[1], v[0]))


def build_scene(plan, context=None):
    S = Scene()
    x0, z0, x1, z1 = BOX
    # the terraces: three slabs with retaining walls (the model's ground is a mesh of 2.5 m cells that cannot make a clean wall)
    S.box(x0, x1, -10.0, T1Y, Z_WALL, Z_T12, "terrace")
    S.box(x0, x1, -10.0, T2Y, Z_T12, Z_T23, "terrace")
    S.box(x0, x1, -10.0, T3Y, Z_T23, z1, "terrace")
    for st in plan["squares"]:
        flat_poly(S, st["poly"], st["y"], "square")
    for name, st in plan["streets"].items():
        ribbon(S, st["pts"], st["w"], "street")
    for stair in plan["stairs"]:
        add_stair(S, stair["a"], stair["b"], stair["w"], stair["y0"], stair["y1"])
    for e in plan.get("boxes", ()):
        S.box(e["x0"], e["x1"], e["y0"], e["y1"], e["z0"], e["z1"], e["mat"])
    for lot in plan["lots"]:
        add_lot(S, lot)
    for (tx, tz, r, h) in plan.get("trees", ()):
        S.cyl(tx, tz, r, terrace_y(tx, tz), terrace_y(tx, tz) + h, 7, "tree", r1=0.15)
    return S


def add_sea_and_quay(S):
    S.box(-300.0, 300.0, -9.2, -8.0, -400.0, -73.0, "sea")


def add_context(S, ctx, centre, radius=150.0, lookdir=None):
    """The rest of the town, in clay, within `radius` of a point (and in front of the camera when lookdir is given)."""
    cx, cz = centre
    n = 0
    for pts, mat in ctx:
        c = pts.mean(axis=0)
        if math.hypot(c[0] - cx, c[2] - cz) > radius:
            continue
        if lookdir is not None and ((c[0] - cx) * lookdir[0] + (c[2] - cz) * lookdir[1]) < -12.0:
            continue
        for i in range(1, len(pts) - 1):
            S.tri(pts[0], pts[i], pts[i + 1], mat)
            n += 1
    return n


# ------------------------------------------------------------------------------------------------------------------------------------- the model round the study
def ensure_state(path):
    """The built model in a pickle (the polygons of the town, its houses, things and rooms): written once, about 5 minutes, and read by every run of the study after it."""
    if os.path.exists(path):
        return
    t = time.time()
    print("building the model of the town once (about 5 minutes) into %s" % path, flush=True)
    cm.build_all()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    pickle.dump(dict(POLYS=cm.POLYS, HOUSES=cm.HOUSES, THINGS=cm.THINGS, ROOMS=[{k: v for k, v in r.items() if k in ("name", "front", "floor", "door")} for r in cm.ROOMS], OVERLOOKS=cm.OVERLOOKS),
                open(path, "wb"))
    print("built %d polygons in %.0f s" % (len(cm.POLYS), time.time() - t), flush=True)


def load_context(state_path, world):
    """The polygons of the model (kind solid or terrain, in this moment) that lie outside the box of the study: (points, clay material)."""
    st = pickle.load(open(state_path, "rb"))
    x0, z0, x1, z1 = BOX
    out = []
    for pts, mat, w, kind in st["POLYS"]:
        if kind not in ("solid", "terrain") or w not in (world, "both") or len(pts) < 3 or mat not in town_style.PALETTE:
            continue
        c = np.mean(pts, axis=0)
        if x0 <= c[0] <= x1 and z0 <= c[2] <= z1:
            continue
        if c[2] < -73.5 and c[1] < -7.5:
            continue                                   # the foot of the harbour wall under the sea
        cls = town_style.PALETTE[mat][1]
        m = "c_ground" if (kind == "terrain" or mat in ("paving", "grass", "field", "sand", "rock", "water")) else _CLASS_TO_CLAY.get(cls, "c_wall")
        if mat.startswith("roof"):
            m = "c_roof"
        out.append((np.asarray(pts, float), m))
    return out


class TriSet:
    """Triangles for rays, each with its box, so that a ray only meets the few whose boxes it crosses."""

    def __init__(self, tris, mats, decal=DECAL):
        keep = [i for i, m in enumerate(mats) if m not in decal and m != "sea"]
        T = np.asarray([tris[i] for i in keep], float)
        self.a, self.b, self.c = T[:, 0], T[:, 1], T[:, 2]
        self.lo = T.min(axis=1)
        self.hi = T.max(axis=1)

    def first_hit(self, o, t, stop=0.6):
        o = np.asarray(o, float)
        t = np.asarray(t, float)
        d = t - o
        length = float(np.linalg.norm(d))
        d = d / length
        rlo, rhi = np.minimum(o, t) - 0.01, np.maximum(o, t) + 0.01
        m = ((self.hi >= rlo) & (self.lo <= rhi)).all(1)
        if not m.any():
            return None
        a, b, c = self.a[m], self.b[m], self.c[m]
        e1, e2 = b - a, c - a
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = o - a
        u = inv * (s * h).sum(1)
        q = np.cross(s, e1)
        v = inv * (q * d).sum(1)
        tt = inv * (e2 * q).sum(1)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.05) & (tt < length - stop)
        return float(tt[hit].min()) if hit.any() else None


LM_STOP = {"mast lamps": 0.6, "bell tower": 4.0, "clock tower": 3.8, "market hall": 6.0, "water tower": 4.2, "theatre": 1.8, "night bell tower": 3.2, "lighthouse": 3.0}   # a ray may stop this far short of the point: the radius of the thing


def landmarks():
    """The eight landmarks of the audit and the points that are looked at (the same as map_audit.py)."""
    def gy(x, z):
        return float(cm.ground(x, z))
    L = {}
    mx, mz = cm.MAST_XZ
    L["mast lamps"] = [(mx + dx, cm.LAMP_Y - 0.6 * cm.LAMP_SIZE - 0.3, cm.LAMP_Z) for dx in (-cm.LAMP_DX, 0.0, cm.LAMP_DX)]
    tx, tz = cm.TOWER
    L["bell tower"] = [(tx, cm.ROCK_Y + 24.0, tz + 5.5)]
    L["clock tower"] = [(-38.0, gy(-38.0, 14.45) + 15.0, 14.45), (-38.0, gy(-38.0, 14.45) + 27.0, 14.45)]
    L["market hall"] = [(-62.0, gy(-62.0, 18.0) + 11.0, 18.0), (-62.0, gy(-62.0, 18.0) + 15.5, 18.0)]
    L["water tower"] = [(84.0, gy(84.0, 26.0) + 12.0, 26.0), (84.0, gy(84.0, 26.0) + 20.0, 26.0)]
    L["theatre"] = [(0.0, cm.THEATRE_Y + 8.0, cm.THEATRE[1] - 9.0), (0.0, cm.THEATRE_Y + 8.5, cm.THEATRE[1] + 14.0)]
    L["night bell tower"] = [(16.0, cm.GRAVE_Y + 12.0, cm.GRAVE_Z0 + 10.0), (16.0, cm.GRAVE_Y + 17.0, cm.GRAVE_Z0 + 10.0)]
    L["lighthouse"] = [(-86.0, gy(-86.0, -88.0) + 18.0, -88.0), (-86.0, gy(-86.0, -88.0) + 22.0, -88.0)]
    return L


def visible(ts, station, eye_h=1.7):
    """The landmarks that can be seen from a place (x, y of the ground, z) through the triangles of ts."""
    x, y, z = station
    seen = []
    for name, pts in landmarks().items():
        if any(ts.first_hit((x, y + eye_h, z), p, LM_STOP[name]) is None for p in pts):
            seen.append(name)
    return seen
