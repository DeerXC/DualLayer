"""moved.py - what moved on the island between two builds of the town (docs/DESIGN.md 7.10, the last rule: a change moves only what it touches).

`python tools/dlmap.py build` keeps a snapshot of the island it built (build/moved/last.json, the one before it build/moved/before.json) and prints one line of what moved
since the build before; `python tools/dlmap.py moved` lists it all. A snapshot holds two kinds of record:

    the things that have a name of their own: the houses (by their tag, else their row and the nearest place), the pines, cypresses, olives and shrubs (by their cell
        or number, Mesh.mark), the finds (by their id) and the props as they were hung or stood in each moment (by the id of their find);
    everything drawn, as cells of CELL metres: a fingerprint of the triangles of each cell in A, in B and of the ground. A cell whose fingerprint differs was drawn
        differently, whatever is in it (a wall, a stair, a lamp, a step of the ground).

Every record is put in the district of the find nearest to it (the table of finds names the district of each find): so the report says at once whether a change to
one district moved anything in another.
"""
import hashlib
import json
import math
import os

import numpy as np
from scipy.spatial import cKDTree

MOVED = 0.01          # UNITS: metres: a thing that moved less than this did not move (the build is exact: this only drops the rounding of the snapshot)
MATCH_R = 3.0         # UNITS: metres: a house with no name of its own is the same house as the nearest one of its row within this, else one went and another came
CELL = 4.0            # UNITS: metres: the side of a cell of what is drawn
LAYERS = ("A", "B", "ground")


# -------------------------------------------------------------------------------------------------------------------------------- the snapshot
def cell_prints(V, *more):
    """{'i j': fingerprint} of the triangles V (n, 3, 3) and their other columns (colours, roles...) by the cell of CELL metres that holds the middle of each. A triangle's
    fingerprint is a sum of its numbers (in mm and hundredths) times fixed odd numbers; a cell's is the hash of the sorted fingerprints of its triangles, so the order in
    which the parts were drawn does not count, only what was drawn."""
    V = np.asarray(V, np.float64).reshape(-1, 3, 3)
    if len(V) == 0:
        return {}
    cols = [np.round(V.reshape(len(V), -1) * 1000)] + [np.round(np.asarray(a, np.float64).reshape(len(V), -1) * 100) for a in more]
    data = np.hstack(cols).astype(np.int64).astype(np.uint64)
    weights = np.random.default_rng(7).integers(1, 2 ** 62, data.shape[1], dtype=np.uint64) | np.uint64(1)
    with np.errstate(over="ignore"):
        tri = (data * weights).sum(axis=1)                                     # modulo 2^64: one number for each triangle
    mid = V.mean(axis=1)
    ci = np.floor(mid[:, 0] / CELL).astype(np.int64)
    cj = np.floor(mid[:, 1] / CELL).astype(np.int64)
    order = np.lexsort((tri, cj, ci))                                         # by cell, and inside a cell by fingerprint
    ci, cj, tri = ci[order], cj[order], tri[order]
    cut = np.flatnonzero((np.diff(ci) != 0) | (np.diff(cj) != 0)) + 1
    return {"%d %d" % (ci[s], cj[s]): hashlib.sha1(tri[s:e].tobytes()).hexdigest()[:12] for s, e in zip(np.r_[0, cut], np.r_[cut, len(tri)])}


def house_look(b):
    return "%s %.2f x %.2f m, pad %.2f, eave %.2f, %s roof" % (b["kind"], b["w"], b["d"], b["pad"], b["eave"], b.get("roof", "?"))


def take(t, blds, sh, objects_a, objects_b, ground_v, source=""):
    """The snapshot of the island (a dict that json writes): `sh` is world.Shared after world.objects of both moments, objects_a and objects_b what they returned,
    ground_v the triangles of the ground."""
    from island import finds
    fs = finds.beside_ways(finds.all_finds(), t)
    things = []                                                               # [kind, key, row, x, y, z, look]
    for b in blds:
        things.append(["house", b.get("tag") or "", b.get("row", ""), b["c"][0], b["c"][1], b["pad"], house_look(b)])
    for f in fs:
        things.append(["find", f.id, "", f.xy[0], f.xy[1], f.z, f.kind])
    for moment in "AB":
        for kind, key, x, y, z in sh.marks[moment]:
            if kind == "prop":
                things.append(["prop " + moment, key, "", x, y, z, ""])
            elif moment == "A":                                               # the plants are the same in both moments
                things.append([kind, key, "", x, y, z, ""])
    things = [[k, key, row, round(float(x), 3), round(float(y), 3), round(float(z), 3), look] for k, key, row, x, y, z, look in things]
    va, ca, _e, _k, _s, ra, xa = objects_a
    vb, cb, _e, _k, _s, rb, xb = objects_b
    cells = {"A": cell_prints(va, ca, ra, xa), "B": cell_prints(vb, cb, rb, xb), "ground": cell_prints(ground_v)}
    return dict(source=source, things=things, districts=[[f.xy[0], f.xy[1], f.district] for f in fs], cells=cells)


def save(snap, folder):
    """Keeps the snapshot as folder/last.json, the last one becoming folder/before.json. Returns the one before (None for the first)."""
    os.makedirs(folder, exist_ok=True)
    last, before = os.path.join(folder, "last.json"), os.path.join(folder, "before.json")
    old = None
    if os.path.isfile(last):
        os.replace(last, before)
        old = load(before)
    with open(last, "w", encoding="utf-8", newline="\n") as f:
        json.dump(snap, f, separators=(",", ":"))
    return old


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# -------------------------------------------------------------------------------------------------------------------------------- the comparison
def pair(old, new):
    """Pairs the things of two snapshots: by kind, row and key where a thing has a key, else (a house with no tag) the nearest of its kind and row within MATCH_R,
    the nearest pairs first. Returns (pairs, gone, came): pairs of (old, new), the old things with no new one, the new things with no old one."""
    pairs, gone, came = [], [], []
    keyed_old = {(r[0], r[2], r[1]): r for r in old if r[1]}
    keyed_new = {(r[0], r[2], r[1]): r for r in new if r[1]}
    for k, r in keyed_old.items():
        if k in keyed_new:
            pairs.append((r, keyed_new[k]))
        else:
            gone.append(r)
    came += [r for k, r in keyed_new.items() if k not in keyed_old]
    pools = {}
    for side, rows in ((0, old), (1, new)):
        for r in rows:
            if not r[1]:
                pools.setdefault((r[0], r[2]), ([], []))[side].append(r)
    for olds, news in pools.values():
        near = sorted((math.hypot(a[3] - b[3], a[4] - b[4]), i, j) for i, a in enumerate(olds) for j, b in enumerate(news))
        used_o, used_n = set(), set()
        for d, i, j in near:
            if d <= MATCH_R and i not in used_o and j not in used_n:
                used_o.add(i); used_n.add(j)
                pairs.append((olds[i], news[j]))
        gone += [a for i, a in enumerate(olds) if i not in used_o]
        came += [b for j, b in enumerate(news) if j not in used_n]
    return pairs, gone, came


def name(r):
    kind, key, row = r[0], r[1], r[2]
    if kind == "house":
        return "house %s" % (key or "of the row %s" % row)
    return "%s %s" % (kind, key)


def compare(old, new):
    """What moved from the snapshot `old` to `new`: {district: [lines]} and {district: {layer: cells}}, the districts as the finds of `new` name them."""
    places = new["districts"] or old["districts"]
    tree = cKDTree([(x, y) for x, y, _d in places])

    def district(x, y):
        return places[int(tree.query([x, y])[1])][2]
    lines = {}
    pairs, gone, came = pair(old["things"], new["things"])
    for a, b in pairs:
        d = math.dist(a[3:6], b[3:6])
        moved, changed = d >= MOVED, a[6] != b[6]
        if not (moved or changed):
            continue
        text = "%-8s %s" % ("moved" if moved else "changed", name(b))
        if moved:
            text += " %.2f m, (%.1f, %.1f, %.1f) to (%.1f, %.1f, %.1f)" % (d, *a[3:6], *b[3:6])
        if changed:
            text += "; was %s, is %s" % (a[6], b[6])
        lines.setdefault(district(b[3], b[4]), []).append(text)
    for r in gone:
        lines.setdefault(district(r[3], r[4]), []).append("%-8s %s at (%.1f, %.1f, %.1f)" % ("removed", name(r), *r[3:6]))
    for r in came:
        lines.setdefault(district(r[3], r[4]), []).append("%-8s %s at (%.1f, %.1f, %.1f)" % ("added", name(r), *r[3:6]))
    cells = {}
    for layer in LAYERS:
        a, b = old["cells"].get(layer, {}), new["cells"].get(layer, {})
        for key in set(a) | set(b):
            if a.get(key) != b.get(key):
                i, j = map(int, key.split())
                x, y = (i + 0.5) * CELL, (j + 0.5) * CELL
                cells.setdefault(district(x, y), {}).setdefault(layer, []).append((x, y))
    return lines, cells


def districts_in_order(new):
    seen = []
    for _x, _y, d in new["districts"]:
        if d not in seen:
            seen.append(d)
    return seen


def summary(old, new):
    """One line: how many things moved and cells changed in each district, or that nothing moved."""
    lines, cells = compare(old, new)
    parts = []
    for d in districts_in_order(new):
        n, c = len(lines.get(d, [])), sum(len(v) for v in cells.get(d, {}).values())
        if n or c:
            parts.append("%s %d thing(s), %d cell(s)" % (d, n, c))
    if not parts:
        return "moved since the last build: nothing"
    return "moved since the last build: %s (python tools/dlmap.py moved lists them)" % "; ".join(parts)


def listing(old, new):
    """Every thing that moved and every cell that was drawn differently, by district."""
    lines, cells = compare(old, new)
    out = []
    for d in districts_in_order(new):
        if d not in lines and d not in cells:
            out.append("%s: nothing moved" % d)
            continue
        out.append("%s:" % d)
        out += ["  " + s for s in sorted(lines.get(d, []))]
        for layer in LAYERS:
            xy = cells.get(d, {}).get(layer)
            if xy:
                xs, ys = [p[0] for p in xy], [p[1] for p in xy]
                out.append("  %d cell(s) of %g m drawn differently in %s, x %.0f to %.0f, y %.0f to %.0f" % (
                    len(xy), CELL, layer, min(xs) - CELL / 2, max(xs) + CELL / 2, min(ys) - CELL / 2, max(ys) + CELL / 2))
    return out
