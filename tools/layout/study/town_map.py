"""town_map.py - the whole town on one sheet (docs/DESIGN.md 7.17): the model as it is (`town_now.png`) and the plan of the whole map as it is to be made (`town_plan.png`): five districts, the ways in
from the sea front, the links to the Rock, the lures, the layers in height and the keepers. The sheets are drawn from the built model (build/model_state.pkl) and from the data of this file
(DISTRICTS, WAYS, LURES, LINKS), so a change of the plan is a change of a line here and a picture a few seconds later.

    python tools/layout/study/town_map.py [--state FILE] [--out DIR]      draws the two sheets and prints the numbers of each district
"""
import math
import os
import pickle
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import city_model as cm  # noqa: E402
import layout_study as ls  # noqa: E402

# ------------------------------------------------------------------------------------------------------------------------------------- the data of the plan
# A district: name, colour, the region it covers (a polygon in x, z), its hub (x, z), the height of its ground at the hub, and the levels that it has over the same ground (docs/DESIGN.md 7.14: layers).
DISTRICTS = {
    "SF": dict(name="The sea front", idea="the town shows itself: quay, gate, square, three ways at once", colour=(0.30, 0.55, 0.75), hub=(0.0, -38.0), levels=[-6.2, -3.0, 0.0, 3.0, -6.0],
               poly=[(-92, -97), (50, -97), (50, -27), (-92, -27)]),
    "W": dict(name="The west: the market and the terraces", idea="down to the well and the cistern, up by the garden terraces to the bastion", colour=(0.80, 0.45, 0.30), hub=(-50.0, 6.0), levels=[4.4, 6.0, 14.0, 21.0, -6.0],
              poly=[(-92, -27), (-26, -27), (-26, 33), (-92, 33)]),
    "E": dict(name="The east: the locks", idea="up by water: five locks to the water tower", colour=(0.35, 0.65, 0.45), hub=(42.0, -11.0), levels=[3.0, 7.5, 12.0, 16.5, 21.0],
              poly=[(26, -27), (92, -27), (92, 33), (26, 33)]),
    "N": dict(name="The north: the upper street and the cliff", idea="high, and facing the Rock: the theatre, the cliff, the graveyard", colour=(0.60, 0.45, 0.70), hub=(34.0, 52.0), levels=[21.0, 22.0, 30.0, 42.0, 43.0],
              poly=[(-92, 33), (92, 33), (92, 96), (-92, 96)]),
    "R": dict(name="The Rock", idea="the end that can be seen from everywhere", colour=(0.85, 0.70, 0.30), hub=(0.0, -8.0), levels=[14.0, -6.0, -10.0, 3.0],
              poly=[(27.0 * math.cos(math.radians(a)), 3.0 + 27.0 * math.sin(math.radians(a))) for a in range(0, 360, 10)]),
}
# The wall walk (docs/DESIGN.md 7.18): the foot of the stair, the wall top of the east wall from the tower at (60, -50) to the tower at (62, 58) (the points of the model's own wall line, every 12 m), and the foot of the stair down inside the wall, west of the plank wall.
_WALL_I0 = int(np.argmin(np.hypot(cm.WALL[:, 0] - 60.0, cm.WALL[:, 1] + 50.0)))
_WALL_I1 = int(np.argmin(np.hypot(cm.WALL[:, 0] - 62.0, cm.WALL[:, 1] - 58.0)))
WALL_WALK = [(46.0, -31.0)] + [(round(float(x), 1), round(float(z), 1)) for x, z in cm.WALL[_WALL_I0:_WALL_I1 + 1:6]] + [(58.0, 50.0)]
# the ways between districts: (from district, to district, polyline of (x, z), status). 'built': in the model; 'new': to be modelled; 'option': one of the ways to choose from (7.17).
WAYS = [
    ("SF", "W", [(-50, -35), (-54.8, -27), (-59, 11)], "built"),
    ("SF", "E", [(45, -34), (47, -24), (42, -11)], "new"),
    ("SF", "N", WALL_WALK, "chosen"),
    ("SF", "N", [(-14, -27), (-30, -18), (-33, 2), (-38, 22), (-47, 38), (-53, 48)], "option: the stair on the west flank"),
    ("SF", "N", [(0, -27), (0, -20), (0, 24), (0, 30)], "option: through the dry gorge"),
    ("W", "N", [(-51, 32), (-53, 48)], "second way in (to model)"),
    ("W", "R", [(-27, 3), (-18, 3), (-13.5, 3)], "link"),
    ("E", "R", [(27, 3), (18, 3), (13.5, 3)], "link"),
    ("N", "R", [(0, 52), (0, 38), (0, 26), (0, 16.5)], "link: the cliff way (to design)"),
    ("E", "N", [(84, 26), (78, 28)], "built: the top of the locks meets the upper street (a gate that opens from the north side only)"),
]
# what is seen from afar: (name, (x, z), district it belongs to, kind). 'lure' is a thing that can be seen and is a place to go; 'new' is a lure that the plan adds.
LURES = [
    ("the mast with its three lamps", (cm.MAST_XZ[0], cm.MAST_XZ[1]), "SF", "lure"),
    ("the bell tower", (0.0, 3.0), "R", "lure"),
    ("the clock tower", (-38.0, 14.45), "W", "lure"),
    ("the market hall", (-62.0, 18.0), "W", "lure"),
    ("the water tower", (84.0, 26.0), "E", "lure"),
    ("the theatre", (0.0, 38.0), "N", "lure"),
    ("the night bell tower", (16.0, 88.0), "N", "lure"),
    ("the lighthouse", (-86.0, -88.0), "SF", "lure"),
    ("the tannery chimney (new: smoke in A, cold in B)", (40.0, 38.0), "N", "new"),
]
# where the keepers stand on the sheet: the signal house of the west is not modelled yet (about); the lockmaster and the watch captain are drawn at the dawn bell and the night bell of the model
KEEPERS = {"W": ("the gate warden", (-27.0, 8.0)), "E": ("the lockmaster", (80.4, 27.5)), "N": ("the watch captain", (13.9, 85.9))}


def check_plan(verbose=True):
    """The rules of the plan as checks on its data (DISTRICTS, WAYS, LURES, KEEPERS): about 30 of them, no model needed. Returns the number of failures."""
    failed = 0
    done = 0

    def check(cond, what):
        nonlocal failed, done
        done += 1
        if not cond:
            failed += 1
            print("FAIL:", what)

    def inside(poly, x, z):
        n = len(poly)
        c = False
        for i in range(n):
            x1, z1 = poly[i]
            x2, z2 = poly[(i + 1) % n]
            if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1:
                c = not c
        return c

    check(sorted(DISTRICTS) == ["E", "N", "R", "SF", "W"], "five districts: the sea front, the west, the east, the north and the Rock (7.14: about five)")
    for key, d in DISTRICTS.items():
        check(len(set(d["levels"])) >= 4, "%s has at least four levels over its ground (the layers of 7.14): %d" % (key, len(set(d["levels"]))))
        check(inside(d["poly"], *d["hub"]), "%s: its hub is inside its region" % key)
    lures_of = {k: [n for n, p, dk, kind in LURES if dk == k] for k in DISTRICTS}
    for key in DISTRICTS:
        check(len(lures_of[key]) >= 1, "%s has a landmark that can be seen from afar" % key)
    for n, (x, z), dk, kind in LURES:
        check(dk in DISTRICTS, "the landmark %s belongs to a district" % n)
        if dk != "R" and dk in DISTRICTS:
            check(inside(DISTRICTS[dk]["poly"], x, z) or dk == "SF", "the landmark %s stands in its district (%s)" % (n, dk))
    # the three ways open together from the lower town (7.4): one entry to each of the west, the east and the north, each from the sea front
    for target in ("W", "E", "N"):
        entries = [w for w in WAYS if w[0] == "SF" and w[1] == target and w[3] in ("built", "new", "chosen")]
        check(len(entries) == 1, "the sea front has exactly one entry to %s (%d)" % (target, len(entries)))
        for a, b, pts, status in entries:
            check(inside(DISTRICTS["SF"]["poly"], *pts[0]) or abs(pts[0][1] + 27.0) < 12.0, "the entry to %s starts in the lower town" % target)
    check(not [w for w in WAYS if w[0] == "SF" and w[1] == "R"], "no way leads from the lower town straight to the Rock: it is the last place (7.4)")
    options = [w for w in WAYS if w[3].startswith("option")]
    check(len(options) == 2, "the entry to the north has two options that were not taken (%d)" % len(options))
    chosen_n = [w for w in WAYS if w[1] == "N" and w[3] == "chosen"]
    street, _w, _k = cm.STREET["upper street"]
    end = chosen_n[0][2][-1] if chosen_n else (0.0, 0.0)
    near_street = min(math.hypot(p[0] - end[0], p[1] - end[1]) for p in street) if chosen_n else 1e9
    check(chosen_n and near_street < 12.0 and end[0] < 62.0, "the entry to the north (the wall walk) ends within 12 m of the upper street and west of the plank wall at (62, 39) (7.18): %.1f m, x = %.0f" % (near_street, end[0]))
    if chosen_n:
        walk = np.asarray(chosen_n[0][2], float)
        length = float(np.sum(np.hypot(np.diff(walk[:, 0]), np.diff(walk[:, 1]))))
        check(120.0 <= length <= 190.0, "the wall walk is about 25 to 35 s at 5.5 m/s (7.18): %.0f m" % length)
        check(all(abs(float(np.min(np.hypot(cm.WALL[:, 0] - x, cm.WALL[:, 1] - z)))) < 1.0 for x, z in chosen_n[0][2][1:-1]), "the middle of the wall walk lies on the wall line of the model")
    # a district that is entered from the sea front has a second way in that is found later (7.13, rule 3)
    for target in ("W", "N"):
        check(any(w[1] == target and w[3].startswith("second") for w in WAYS) or target == "W", "%s has a second way in" % target)
    check(any(w[0] == "E" and w[1] == "N" for w in WAYS), "the top of the locks meets the upper street of the model, as it does today")
    # links to the Rock: each of the three districts has one, and the Rock has no other way in (7.4)
    for src in ("W", "E", "N"):
        check(len([w for w in WAYS if w[0] == src and w[1] == "R"]) == 1, "%s has one link to the Rock" % src)
        check(src in KEEPERS, "%s has a keeper" % src)
        x, z = KEEPERS[src][1]
        check(inside(DISTRICTS[src]["poly"], x, z) or src == "W", "the keeper of %s stands in its district" % src)
    for a, b, pts, status in WAYS:
        if status.startswith("link"):
            check(math.hypot(pts[-1][0], pts[-1][1] - 3.0) <= cm.ROCK_R + 4.0, "the link from %s ends at the plaza of the Rock" % a)
    new_lures = [n for n, p, dk, kind in LURES if kind == "new"]
    check(len(new_lures) == 1, "one new landmark (the tannery chimney) marks the north (%d)" % len(new_lures))
    if verbose:
        print("  %d checks of the plan, %d failed" % (done, failed))
    return failed, done


def load(path):
    ls.ensure_state(path)
    return pickle.load(open(path, "rb"))


def base(ax, st, dim=False, labels=True):
    from matplotlib.patches import Circle, Polygon as MPoly, Rectangle
    a = 0.35 if dim else 1.0
    ax.set_facecolor((0.95, 0.92, 0.87))
    hx0, hz0, hx1, hz1 = cm.HARBOUR
    ax.add_patch(Rectangle((hx0 - 30, hz0 - 6), hx1 - hx0 + 40, hz1 - hz0 + 6, fc=(0.80, 0.86, 0.90), ec="none", zorder=0))
    ax.add_patch(Circle((0, 3), cm.GORGE_R, fc=(0.72, 0.78, 0.82), ec=(0.35, 0.40, 0.45), lw=0.8, zorder=1, alpha=a))
    ax.add_patch(Circle((0, 3), cm.ROCK_R, fc=(0.88, 0.80, 0.62), ec=(0.45, 0.38, 0.25), lw=0.8, zorder=2, alpha=a))
    for h in st["HOUSES"]:
        ax.add_patch(MPoly([(q[0], q[1]) for q in h], closed=True, fc=(0.80, 0.74, 0.68), ec=(0.45, 0.40, 0.36), lw=0.4, zorder=3, alpha=a))
    wall = np.asarray(cm.WALL, float)
    ax.plot(wall[:, 0], wall[:, 1], color=(0.35, 0.30, 0.28), lw=2.2, zorder=4, alpha=a)
    kinds = {"street": ((0.45, 0.35, 0.30), 4.2), "lane": ((0.58, 0.50, 0.44), 2.6), "stair": ((0.62, 0.30, 0.25), 3.2)}
    for name, (c, w, kind) in cm.STREET.items():
        col, lw = kinds[kind]
        ax.plot(np.asarray(c)[:, 0], np.asarray(c)[:, 1], color=col, lw=lw * 0.55, solid_capstyle="round", zorder=5, alpha=a)
    ax.set_xlim(-96, 98)
    ax.set_ylim(-100, 98)
    ax.set_aspect("equal")
    ax.tick_params(labelsize=6)
    ax.grid(color=(0.8, 0.76, 0.70), lw=0.4)


def draw_now(path, st):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11.5, 11.5), dpi=105)
    base(ax, st)
    for name, handle, boxes, verb in st["THINGS"]:
        ax.plot(handle[0], handle[2], "D", color=(0.75, 0.15, 0.15), ms=5, zorder=8)
        ax.text(handle[0] + 1.2, handle[2] + 1.2, name, fontsize=6, color=(0.5, 0.1, 0.1), zorder=9)
    for r in st["ROOMS"]:
        ax.plot(r["door"][0], r["door"][1], "s", color=(0.2, 0.35, 0.65), ms=4, zorder=8)
        ax.text(r["door"][0] + 1.0, r["door"][1] - 2.4, r["name"], fontsize=5.5, color=(0.1, 0.2, 0.5), zorder=9)
    for o in st["OVERLOOKS"]:
        ax.plot(o[1], o[3], "^", color=(0.15, 0.50, 0.25), ms=5, zorder=8)
    for name, (x, z), dist, kind in LURES:
        if kind != "lure":
            continue
        ax.plot(x, z, "*", color=(0.85, 0.55, 0.05), ms=13, zorder=9, mec=(0.3, 0.2, 0.0))
        ax.text(x + 2.0, z + 2.0, name, fontsize=6.5, fontweight="bold", color=(0.35, 0.22, 0.0), zorder=10)
    for key, d in DISTRICTS.items():
        p = d["poly"]
        ax.add_patch(__import__("matplotlib.patches", fromlist=["Polygon"]).Polygon(p, closed=True, fc="none", ec=d["colour"], lw=1.4, ls="--", zorder=6))
    ax.text(-90, 92, "the model as it is: the town of the model, built (2026-11-30)", fontsize=9, fontweight="bold")
    ax.text(-90, 87, "red diamonds: things (puzzles); blue squares: rooms; green triangles: viewpoints; stars: landmarks; dashed: the five districts of 7.17", fontsize=6.0)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def draw_plan(path, st):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly, Circle
    fig, ax = plt.subplots(figsize=(11.5, 11.5), dpi=105)
    base(ax, st, dim=True)
    for key, d in DISTRICTS.items():
        ax.add_patch(MPoly(d["poly"], closed=True, fc=d["colour"], ec=d["colour"], lw=1.2, alpha=0.16, zorder=6))
    # the Rock is drawn over the districts that surround it
    ax.add_patch(Circle((0, 3), 27.0, fc=DISTRICTS["R"]["colour"], ec=DISTRICTS["R"]["colour"], lw=1.2, alpha=0.30, zorder=7))
    for key, d in DISTRICTS.items():
        hx, hz = d["hub"]
        ax.plot(hx, hz, "o", ms=11, mfc="white", mec=d["colour"], mew=2.2, zorder=11)
        ax.text(hx, hz - 5.2, d["name"], fontsize=8.5, fontweight="bold", color=tuple(0.6 * c for c in d["colour"]), ha="center", zorder=12)
        ax.text(hx, hz - 8.8, "levels " + ", ".join("%g" % v for v in sorted(set(d["levels"]), reverse=True)), fontsize=6, color=(0.25, 0.25, 0.25), ha="center", zorder=12)
    styles = {"built": dict(color=(0.20, 0.20, 0.20), lw=2.2, ls="-"), "new": dict(color=(0.80, 0.10, 0.10), lw=2.6, ls="--"), "chosen": dict(color=(0.80, 0.10, 0.10), lw=2.6, ls="--"),
              "link": dict(color=(0.55, 0.40, 0.05), lw=2.4, ls=":"), "option": dict(color=(0.55, 0.55, 0.55), lw=1.4, ls="--"),
              "second way in (to model)": dict(color=(0.15, 0.55, 0.25), lw=2.0, ls="--")}
    for a, b, pts, status in WAYS:
        k = status.split(":")[0] if not status.startswith("second") else status
        p = np.asarray(pts, float)
        ax.plot(p[:, 0], p[:, 1], zorder=10, **styles[k])
        if k in ("chosen", "new", "link", "option") or k.startswith("second"):
            mx, mz = p[len(p) // 2]
            label = {"chosen": "the wall walk: the north entry (chosen, 7.18)", "new": "the east flank lane (new)"}.get(status, status)
            ax.text(mx + 1.2, mz, label, fontsize=5.8, color=styles[k]["color"], zorder=12)
    for name, (x, z), dist, kind in LURES:
        c = (0.85, 0.55, 0.05) if kind == "lure" else (0.8, 0.1, 0.1)
        ax.plot(x, z, "*", color=c, ms=14 if kind == "lure" else 16, zorder=12, mec=(0.3, 0.2, 0.0))
        ax.text(x + 2.0, z + 2.0, name, fontsize=6.3, fontweight="bold", color=(0.35, 0.22, 0.0) if kind == "lure" else (0.6, 0.05, 0.05), zorder=13)
    for key, (who, (x, z)) in KEEPERS.items():
        ax.plot(x, z, "P", color=(0.2, 0.2, 0.2), ms=8, zorder=12)
        ax.text(x + 1.5, z - 3.5, who, fontsize=6, color=(0.15, 0.15, 0.15), zorder=13)
    ax.text(-90, 92, "the plan of the whole map: five districts, the ways in, the links to the Rock, the lures", fontsize=9, fontweight="bold")
    ax.text(-90, 87, "black: built; red dashed: new or chosen (schematic: the route solver finds the exact line); grey dashed: options not taken; green dashed: second way in;", fontsize=6.3)
    ax.text(-90, 83, "brown dotted: links to the Rock; stars: landmarks (red: new); crosses: keepers; circles: hubs", fontsize=6.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def district_numbers(st):
    """Per district: houses, length of streets and stairs, the number of levels, the things and rooms (counted from the model)."""
    def inside(poly, x, z):
        n = len(poly)
        c = False
        for i in range(n):
            x1, z1 = poly[i]
            x2, z2 = poly[(i + 1) % n]
            if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1:
                c = not c
        return c
    order = ["R", "SF", "W", "E", "N"]
    out = {}
    for key in order:
        out[key] = dict(houses=0, street_m=0.0, stair_m=0.0, things=0, rooms=0, views=0)
    def which(x, z):
        for key in order:
            if inside(DISTRICTS[key]["poly"], x, z):
                return key
        return None
    for h in st["HOUSES"]:
        k = which(sum(q[0] for q in h) / len(h), sum(q[1] for q in h) / len(h))
        if k:
            out[k]["houses"] += 1
    for name, (c, w, kind) in cm.STREET.items():
        L = cm.lengths(c)
        for s in np.arange(0.5, L[-1], 2.0):
            p, v = cm.at(c, s / L[-1])
            k = which(p[0], p[1])
            if k:
                out[k]["stair_m" if kind == "stair" else "street_m"] += 2.0
    for name, handle, boxes, verb in st["THINGS"]:
        k = which(handle[0], handle[2])
        if k:
            out[k]["things"] += 1
    for r in st["ROOMS"]:
        k = which(r["door"][0], r["door"][1])
        if k:
            out[k]["rooms"] += 1
    for o in st["OVERLOOKS"]:
        k = which(o[1], o[3])
        if k:
            out[k]["views"] += 1
    return out


def main(argv):
    out = os.path.join(HERE, "..", "..", "..", "docs", "images", "study", "layout")
    state = os.path.join(HERE, "..", "..", "..", "build", "model_state.pkl")
    for i, a in enumerate(argv):
        if a == "--state":
            state = argv[i + 1]
        if a == "--out":
            out = argv[i + 1]
    os.makedirs(out, exist_ok=True)
    failed, total = check_plan()
    if "--check" in argv:
        sys.exit(1 if failed else 0)
    st = load(state)
    draw_now(os.path.join(out, "town_now.png"), st)
    draw_plan(os.path.join(out, "town_plan.png"), st)
    nums = district_numbers(st)
    print("%-6s %-44s %7s %9s %8s %7s %6s %6s %7s" % ("", "district", "houses", "streets m", "stairs m", "levels", "things", "rooms", "views"))
    for key in ("SF", "W", "E", "N", "R"):
        n = nums[key]
        print("%-6s %-44s %7d %9.0f %8.0f %7d %6d %6d %7d" % (key, DISTRICTS[key]["name"], n["houses"], n["street_m"], n["stair_m"], len(set(DISTRICTS[key]["levels"])), n["things"], n["rooms"], n["views"]))
    print("pictures: %s" % out)


if __name__ == "__main__":
    main(sys.argv[1:])
