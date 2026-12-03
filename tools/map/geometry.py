"""geometry.py - the faults of the geometry of the town that a player sees or walks into, counted and placed (`dlmap geometry`, and a row of `dlmap check --full`).
Faces that fight in the depth buffer (flicker) are not counted: a plain test of faces in one plane finds over 100,000 cells of the end faces of the wall's segments
and of boxes that overlap, which no eye sees; a test that knows what is buried is not written yet.

Five kinds, each counted in A and in B on the town of the game (the six puzzle scenes in B before their acts), each found as clusters with a place of the plan near them:

    hole        a cell of 0.5 m inside the wall with nothing under it at all, though cells round it have a floor: the sky is seen through the ground
    floater     a solid piece inside the wall that touches nothing: no other piece and no floor within 0.15 m of it (a box in the air)
    sunk        a way of the plan with something solid more than SUNK over its walking height (a wall, a stair or a box through the paving)
    raised      a way built as a slab (over the gorge, outside the ground) whose side stands more than 0.3 m clear of the ground beside it (a plate in the
                air, its underside seen); a way written into the ground has no slab
    lip         along the middle of a way, a rise between two looks 0.25 m apart that is more than the step of the body (0.45 m): a place a body must jump

A count is a number of cells of 0.5 m (holes), of pieces (floaters) or of places along the ways (sunk, raised: one for each 0.5 m; lip: one for each rise). `dlmap check --full` holds each count to
what it was at the last recorded run (geometry_counts.json, beside this file): a change that makes a kind worse fails, and one that makes it better should lower the record
(`dlmap geometry --record`). The aim of every count is 0.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import map_graph as mg  # noqa: E402
import town_export as te  # noqa: E402
import town_view as tv  # noqa: E402

RECORD = os.path.join(HERE, "geometry_counts.json")
KINDS = ("hole", "floater", "sunk", "raised", "lip")
CELL = 0.5            # UNITS: metres of a cell of the grids
STEP = 0.45           # UNITS: metres: Player::Settings::stepHeight
SUNK = 0.3            # UNITS: metres: a solid more than this over the walking height of a way stands through it (less is the ground's own triangulation
                      # of the carved way: the body walks it as a bump)
TOUCH = 0.15          # UNITS: metres: a piece nearer than this to another touches it
MOMENTS = {"A": ("both", "A"), "B": ("both", "B", "B0")}


# ------------------------------------------------------------------------------------------------------------------------------------- the town as arrays
class Moment:
    """The triangles of one moment of the town as arrays: positions (n, 3, 3), materials, normals, and which are solid (what the body meets) and which are floors."""

    def __init__(self, world, moment):
        S = world.S
        worlds = np.asarray(S.worlds)
        keep = np.isin(worlds, MOMENTS[moment])
        for first, end in getattr(S, "picture_only", []):
            keep[first:end] = False
        T = np.asarray(S.tris, np.float64)[keep]
        mats = np.asarray(S.mats).astype(str)[keep]
        n, ln = te.normals(T)
        ok = (ln > 1e-9) & ~np.isin(mats, list(te.SKIP))
        self.T, self.mats, self.n = T[ok], mats[ok], n[ok]
        self.solid = ~np.isin(self.mats, list(te.SOFT | te.WATER)) & ~np.char.startswith(self.mats, "tread_")
        self.floor = self.solid & (np.abs(self.n[:, 1]) > 0.6)       # either winding: the game stands on a face whatever way it was wound
        self.water = np.isin(self.mats, list(te.WATER))


class Heights:
    """A lookup of the highest point of a set of triangles over a point of the ground within a range of heights. The triangles are binned by the cells of a grid that
    their box covers (a triangle larger than BIG cells is kept aside and tried for every point)."""

    BIG = 256

    def __init__(self, T, x0, z0, nx, nz):
        self.x0, self.z0, self.nx, self.nz = x0, z0, nx, nz
        lo, hi = T.min(axis=1), T.max(axis=1)
        over = (hi[:, 0] >= x0) & (lo[:, 0] <= x0 + nx * CELL) & (hi[:, 2] >= z0) & (lo[:, 2] <= z0 + nz * CELL)
        self.T = T[over]
        lo, hi = lo[over], hi[over]
        i0 = np.clip(((lo[:, 0] - x0) // CELL).astype(np.int64), 0, nx - 1)
        i1 = np.clip(((hi[:, 0] - x0) // CELL).astype(np.int64), 0, nx - 1)
        j0 = np.clip(((lo[:, 2] - z0) // CELL).astype(np.int64), 0, nz - 1)
        j1 = np.clip(((hi[:, 2] - z0) // CELL).astype(np.int64), 0, nz - 1)
        wi, wj = i1 - i0 + 1, j1 - j0 + 1
        big = wi * wj > self.BIG
        self.big = np.where(big)[0]
        small = np.where(~big)[0]
        counts = (wi * wj)[small]
        tri = np.repeat(small, counts)
        k = np.arange(len(tri)) - np.repeat(np.cumsum(counts) - counts, counts)
        ci = i0[tri] + k % wi[tri]
        cj = j0[tri] + k // wi[tri]
        cell = cj * nx + ci
        order = np.argsort(cell, kind="stable")
        self.cell_tri = tri[order]
        cell = cell[order]
        self.start = np.searchsorted(cell, np.arange(nx * nz))
        self.end = np.searchsorted(cell, np.arange(nx * nz), side="right")

    def cell(self, x, z):
        return int((x - self.x0) // CELL), int((z - self.z0) // CELL)

    def under(self, x, z, y0, y1):
        """The highest point of a triangle over (x, z) between y0 and y1, or None."""
        i, j = self.cell(x, z)
        if not (0 <= i < self.nx and 0 <= j < self.nz):
            return None
        c = j * self.nx + i
        ts = np.concatenate([self.cell_tri[self.start[c]:self.end[c]], self.big])
        if len(ts) == 0:
            return None
        A, B, C = self.T[ts, 0], self.T[ts, 1], self.T[ts, 2]
        d = (B[:, 2] - C[:, 2]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 2] - C[:, 2])
        ok = np.abs(d) > 1e-12
        d = np.where(ok, d, 1.0)
        u = ((B[:, 2] - C[:, 2]) * (x - C[:, 0]) + (C[:, 0] - B[:, 0]) * (z - C[:, 2])) / d
        v = ((C[:, 2] - A[:, 2]) * (x - C[:, 0]) + (A[:, 0] - C[:, 0]) * (z - C[:, 2])) / d
        y = u * A[:, 1] + v * B[:, 1] + (1.0 - u - v) * C[:, 1]
        hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.0 + 1e-6) & (y >= y0) & (y <= y1)
        return float(y[hit].max()) if hit.any() else None


def covered(T, x0, z0, nx, nz):
    """Which cells of the grid have the middle under (or over) a triangle, seen from above."""
    out = np.zeros(nz * nx, bool)
    n, _ = te.normals(T)
    T = T[np.abs(n[:, 1]) > 1e-4]                                  # a face seen edge-on from above covers nothing
    lo, hi = T.min(axis=1), T.max(axis=1)
    i0 = np.clip(np.ceil((lo[:, 0] - x0) / CELL - 0.5).astype(np.int64), 0, nx)
    i1 = np.clip(np.floor((hi[:, 0] - x0) / CELL - 0.5).astype(np.int64), -1, nx - 1)
    j0 = np.clip(np.ceil((lo[:, 2] - z0) / CELL - 0.5).astype(np.int64), 0, nz)
    j1 = np.clip(np.floor((hi[:, 2] - z0) / CELL - 0.5).astype(np.int64), -1, nz - 1)
    wi, wj = np.maximum(i1 - i0 + 1, 0), np.maximum(j1 - j0 + 1, 0)
    for chunk in np.array_split(np.arange(len(T)), max(1, len(T) // 20000)):
        cnt = (wi * wj)[chunk]
        if cnt.sum() == 0:
            continue
        tri = np.repeat(chunk, cnt)
        k = np.arange(len(tri)) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        ci = i0[tri] + k % wi[tri]
        cj = j0[tri] + k // wi[tri]
        x, z = x0 + (ci + 0.5) * CELL, z0 + (cj + 0.5) * CELL
        A, B, C = T[tri, 0], T[tri, 1], T[tri, 2]
        d = (B[:, 2] - C[:, 2]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B[:, 0]) * (A[:, 2] - C[:, 2])
        d = np.where(np.abs(d) > 1e-12, d, 1e-12)
        u = ((B[:, 2] - C[:, 2]) * (x - C[:, 0]) + (C[:, 0] - B[:, 0]) * (z - C[:, 2])) / d
        v = ((C[:, 2] - A[:, 2]) * (x - C[:, 0]) + (A[:, 0] - C[:, 0]) * (z - C[:, 2])) / d
        hit = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.0 + 1e-6)
        out[cj[hit] * nx + ci[hit]] = True
    return out.reshape(nz, nx)


def inside_town(x, z):
    """Inside the wall and north of the sea wall, for arrays of points."""
    from matplotlib.path import Path
    inside = Path(np.asarray(tv.WALL, float)).contains_points(np.stack([np.ravel(x), np.ravel(z)], axis=1))
    return inside.reshape(np.shape(x)) & (np.asarray(z) > -61.0)


def grid_box():
    xs = [p[0] for p in tv.WALL]
    zs = [p[1] for p in tv.WALL]
    return min(xs) - 2.0, min(zs) - 2.0, max(xs) + 2.0, max(zs) + 2.0


def nearest_place(x, z):
    return min(mg.NODES, key=lambda k: math.hypot(mg.place(k)[0] - x, mg.place(k)[1] - z))


def clusters(points, radius=2.0):
    """The points (x, z, ...) gathered into clusters of points within `radius` of one another: [(count, x, z)], the largest first."""
    out = []
    left = list(points)
    cell = {}
    for k, p in enumerate(left):
        cell.setdefault((int(p[0] // radius), int(p[1] // radius)), []).append(k)
    seen = [False] * len(left)
    for k in range(len(left)):
        if seen[k]:
            continue
        stack, members = [k], []
        seen[k] = True
        while stack:
            m = stack.pop()
            members.append(m)
            ci, cj = int(left[m][0] // radius), int(left[m][1] // radius)
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    for o in cell.get((ci + di, cj + dj), ()):
                        if not seen[o] and math.hypot(left[o][0] - left[m][0], left[o][1] - left[m][1]) <= radius:
                            seen[o] = True
                            stack.append(o)
        xs = [left[m][0] for m in members]
        zs = [left[m][1] for m in members]
        out.append((len(members), float(np.mean(xs)), float(np.mean(zs))))
    return sorted(out, reverse=True)


# ------------------------------------------------------------------------------------------------------------------------------------- the five kinds
def holes(m):
    """Cells inside the wall with no triangle over or under them, that have something in at least three of their four neighbours."""
    x0, z0, x1, z1 = grid_box()
    nx, nz = int((x1 - x0) / CELL) + 1, int((z1 - z0) / CELL) + 1
    have = covered(m.T, x0, z0, nx, nz)
    gx, gz = np.meshgrid(x0 + (np.arange(nx) + 0.5) * CELL, z0 + (np.arange(nz) + 0.5) * CELL)
    inside = inside_town(gx, gz)
    nb = np.zeros(have.shape, int)
    nb[1:, :] += have[:-1, :]
    nb[:-1, :] += have[1:, :]
    nb[:, 1:] += have[:, :-1]
    nb[:, :-1] += have[:, 1:]
    hole = inside & ~have & (nb >= 3)
    return [(float(gx[j, i]), float(gz[j, i])) for j, i in zip(*np.where(hole))]


def pieces(m):
    """The solid triangles of a moment joined into pieces by shared corners (to a centimetre): an array of the piece of each triangle, and the number of pieces."""
    T = m.T[m.solid]
    keys = np.round(T.reshape(-1, 3) * 100.0).astype(np.int64)
    _, vid = np.unique(keys, axis=0, return_inverse=True)
    vid = vid.reshape(-1, 3)
    labels = connected(vid)
    return T, labels


def connected(vid):
    """The piece of each triangle, given the corner ids of each (n, 3): triangles that share a corner are one piece. Found by the smallest corner id reached, by
    repeated relaxation over corners and triangles in numpy (no scipy: the map tool needs numpy and matplotlib only)."""
    nv = int(vid.max()) + 1 if len(vid) else 0
    lab = vid.min(axis=1)                                            # each triangle starts with its smallest corner
    while True:
        corner = np.arange(nv, dtype=np.int64)                         # a corner on no triangle keeps its own id
        for k in range(3):
            np.minimum.at(corner, vid[:, k], lab)                     # each corner: the smallest label of the triangles on it
        corner = corner[corner]                                      # pointer jumping: a label is itself a corner id, so follow it
        new = corner[vid].min(axis=1)
        if np.array_equal(new, lab):
            return np.unique(lab, return_inverse=True)[1].reshape(-1)   # numbered 0..count-1, as the callers index arrays by piece
        lab = new


def point_triangle_distance(p, T):
    """The distance from a point p (3,) to each triangle of T (n, 3, 3)."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    n = np.cross(b - a, c - a)
    ln = np.linalg.norm(n, axis=1)
    n = n / np.maximum(ln, 1e-12)[:, None]
    dist = np.einsum("ij,ij->i", p - a, n)
    q = p - dist[:, None] * n                                       # the point in the plane of each triangle
    inside = np.ones(len(T), bool)
    for u, v in ((a, b), (b, c), (c, a)):
        inside &= np.einsum("ij,ij->i", np.cross(v - u, q - u), n) >= -1e-9
    best = np.where(inside & (ln > 1e-12), np.abs(dist), np.inf)
    for u, v in ((a, b), (b, c), (c, a)):
        e = v - u
        t = np.clip(np.einsum("ij,ij->i", p - u, e) / np.maximum(np.einsum("ij,ij->i", e, e), 1e-12), 0.0, 1.0)
        best = np.minimum(best, np.linalg.norm(p - (u + t[:, None] * e), axis=1))
    return best


def floaters(m):
    """Solid pieces inside the wall, smaller than 6 m, that come within TOUCH of no other solid: no corner of the piece, and no point of a grid of 0.2 m over its
    faces, is that near to a face of another piece."""
    T, label = pieces(m)
    lo = np.full((label.max() + 1, 3), np.inf)
    hi = np.full((label.max() + 1, 3), -np.inf)
    np.minimum.at(lo, label, T.min(axis=1))
    np.maximum.at(hi, label, T.max(axis=1))
    size = (hi - lo).max(axis=1)
    cx, cz = (lo[:, 0] + hi[:, 0]) / 2, (lo[:, 2] + hi[:, 2]) / 2
    candidates = np.where((size < 6.0) & inside_town(cx, cz))[0]
    tlo, thi = T.min(axis=1), T.max(axis=1)
    order = np.argsort(label, kind="stable")
    first = np.searchsorted(label[order], np.arange(label.max() + 1))
    last = np.searchsorted(label[order], np.arange(label.max() + 1), side="right")
    out = []
    for p in candidates:
        mine = order[first[p]:last[p]]
        near = np.where((thi[:, 0] >= lo[p, 0] - TOUCH) & (tlo[:, 0] <= hi[p, 0] + TOUCH) & (thi[:, 1] >= lo[p, 1] - TOUCH) & (tlo[:, 1] <= hi[p, 1] + TOUCH) &
                        (thi[:, 2] >= lo[p, 2] - TOUCH) & (tlo[:, 2] <= hi[p, 2] + TOUCH) & (label != p))[0]
        touches = False
        if len(near):
            others = T[near]
            pts = [T[mine].reshape(-1, 3)]
            for t in mine:                                         # a grid over each face of the piece (its corners alone miss a face that lies on a big one)
                A, B, C = T[t]
                k = int(min(12, max(1, max(np.linalg.norm(B - A), np.linalg.norm(C - A)) / 0.2)))
                g = np.array([(i / k, j / k) for i in range(k + 1) for j in range(k + 1 - i)])
                pts.append(A + g[:, :1] * (B - A) + g[:, 1:] * (C - A))
            for q in np.unique(np.round(np.concatenate(pts), 3), axis=0):
                if point_triangle_distance(q, others).min() < TOUCH:
                    touches = True
                    break
        if not touches:
            out.append((float(cx[p]), float(cz[p]), float(lo[p, 1])))
    return out


def surface(world, st, x, z, y):
    """The height that a body walks at on a way at (x, z): the ground carved to the ways (town_view.Town.way_height) for a way on the ground, the way itself
    for a stair or the walk of the wall."""
    if st.kind in ("stair", "wall") or not hasattr(world, "way_height"):
        return y
    return world.way_height(x, z, y)


def ways(m, world, floors, solids):
    """(sunk, raised): along each way of the plan (every 0.5 m, at its middle and at both edges): something solid more than SUNK over its walking height (sunk), and, at each edge, the
    ground 0.4 m outside more than 0.3 m under the bottom of its side (raised: the side of a slab goes 0.6 m down). Not on a stair or on the walk of the wall,
    which stand high on purpose."""
    sunk, raised = [], []
    for st in world.streets:
        if st.kind in ("roof", "drop", "lift", "link", "arcade"):
            continue
        drop = 0.6
        s = 0.5
        while s < st.length - 0.5:
            (px, pz), (tx, tz), y = st.at(s)
            nx_, nz_ = -tz, tx
            if not inside_town(np.array([px]), np.array([pz]))[0]:
                s += 0.5
                continue
            for side in (-0.9, 0.0, 0.9):
                x, z = px + nx_ * side * st.hw, pz + nz_ * side * st.hw
                yy = surface(world, st, x, z, y)
                top = solids.under(x, z, yy + SUNK, yy + 2.2)
                if top is not None and st.kind != "stair":
                    sunk.append((x, z, top - yy))
                    break
            slab = not (hasattr(world, "carved") and world.carved(px, pz))   # a way written into the ground has no slab to stand clear of it
            if slab and st.kind not in ("stair", "wall"):            # a stair has its cheeks, the walk of the wall its wall: they are high on purpose
                for side in (-1.0, 1.0):
                    x, z = px + nx_ * side * (st.hw + 0.4), pz + nz_ * side * (st.hw + 0.4)
                    yy = surface(world, st, px + nx_ * side * st.hw, pz + nz_ * side * st.hw, y)
                    g = floors.under(x, z, yy - 6.0, yy + 0.3)
                    if g is not None and g < yy + 0.06 - drop - 0.3:
                        raised.append((x, z, yy - g))
                        break
            s += 0.5
    return sunk, raised


def lips(m, world, floors):
    """Along the middle of each way (every 0.25 m), the highest floor near the height of the way: a rise of more than STEP between two looks."""
    out = []
    for st in world.streets:
        if st.kind in ("roof", "drop", "lift", "link", "arcade"):
            continue
        last = None
        s = 0.25
        while s < st.length - 0.25:
            (px, pz), _, y = st.at(s)
            y = surface(world, st, px, pz, y)
            g = floors.under(px, pz, y - 1.0, y + 1.0)
            if g is not None and last is not None and g - last > STEP and inside_town(np.array([px]), np.array([pz]))[0]:
                out.append((px, pz, g - last))
            last = g if g is not None else last
            s += 0.25
    return out


def measure(world, say=lambda *a: None):
    """The faults of both moments: {kind: {moment: [(x, z, ...)]}}."""
    out = {k: {} for k in KINDS}
    x0, z0, x1, z1 = grid_box()
    nx, nz = int((x1 - x0) / CELL) + 1, int((z1 - z0) / CELL) + 1
    for moment in MOMENTS:
        m = Moment(world, moment)
        floors = Heights(m.T[m.floor], x0, z0, nx, nz)
        solids = Heights(m.T[m.solid], x0, z0, nx, nz)
        out["hole"][moment] = holes(m)
        say("  %s: holes %d" % (moment, len(out["hole"][moment])))
        out["floater"][moment] = floaters(m)
        say("  %s: floaters %d" % (moment, len(out["floater"][moment])))
        out["sunk"][moment], out["raised"][moment] = ways(m, world, floors, solids)
        out["lip"][moment] = lips(m, world, floors)
        say("  %s: sunk %d, raised %d, lips %d" % (moment, len(out["sunk"][moment]), len(out["raised"][moment]), len(out["lip"][moment])))
    return out


def counts(found):
    return {k: {mo: len(v) for mo, v in found[k].items()} for k in KINDS}


def report(found, top=6):
    """The lines of a report: for each kind, the count in A and B and the largest clusters with the place of the plan nearest each."""
    lines = []
    for k in KINDS:
        a, b = len(found[k].get("A", ())), len(found[k].get("B", ()))
        lines.append("%-8s A %5d   B %5d" % (k, a, b))
        for n, x, z in clusters(found[k].get("A", []) + found[k].get("B", []))[:top]:
            key = nearest_place(x, z)
            lines.append("           %4d at (%6.1f, %6.1f)  near %-4s %s" % (n, x, z, key, mg.NODES[key][0]))
    return lines


def recorded():
    if not os.path.isfile(RECORD):
        return None
    with open(RECORD, encoding="utf-8") as f:
        return json.load(f)


def record(c):
    with open(RECORD, "w", encoding="utf-8", newline="\n") as f:
        json.dump(c, f, indent=1, sort_keys=True)
        f.write("\n")


def worse(c, rec):
    """What got worse than the record: ["kind moment: now n, recorded r"]."""
    out = []
    for k in KINDS:
        for mo in MOMENTS:
            now, was = c.get(k, {}).get(mo, 0), (rec or {}).get(k, {}).get(mo)
            if was is not None and now > was:
                out.append("%s %s: %d, recorded %d" % (k, mo, now, was))
    return out
