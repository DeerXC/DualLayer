"""slide.py - the stair that fell in the storm night (docs/DESIGN.md 8.10), and the dressed stones of the mason's cart: every stone cut and laid down by itself.

A stone is a convex body, the space behind a set of planes: a dressed block with its worn edges, then the planes along which it broke. A break is made of several planes that differ a little, so it is
rough beside the flat skin, and it is lighter, as the inside of a weathered stone is.
The heap is laid stone after stone on a map of heights: a stone in many turns and places is let down until it touches, and stays only where its middle lies over the ground between the points it touches;
of those places the lowest and closest is taken. So no stone is in another and none hangs.
UNITS: metres; the frame of the portal: a along the stair, up it, b across to the left, h over the floor of the portal (island/parts/lintel.py portal_frame)."""
import functools
import pathlib
import sys

import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.ndimage import maximum_filter, minimum_filter
from scipy.spatial import ConvexHull, HalfspaceIntersection

from shapes import Piece, rings, rod, round_rect, turned

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools" / "map"))
from island import spec  # noqa: E402

S = spec.SLIDE
CELL = 0.025                                   # of the map of heights
LOW, HIGH = np.array([-1.9, -2.2]), np.array([1.9, 2.2])
A, B = np.meshgrid(*(np.arange(LOW[k] + CELL / 2, HIGH[k], CELL) for k in (0, 1)), indexing="ij")


# ---------------------------------------------------------------------------------------------------------------- a stone
class Stone:
    """Planes n.x <= d, each with what it is: the skin of the block, its worn edge, or a break."""

    def __init__(self, size, worn=0.016, hewn=0.0, rng=None):
        half = np.asarray(size, float) / 2
        self.planes, self.kind, self.size, self.parts = [], "block", np.asarray(size, float), []
        for k in range(3):
            for s in (-1, 1):
                n = np.zeros(3)
                n[k] = s
                self.cut(n, half[k], "skin")
        for i, j in ((0, 1), (0, 2), (1, 2)):
            for s in (-1, 1):
                for t in (-1, 1):
                    n = np.zeros(3)
                    n[i], n[j] = s, t
                    self.cut(n, half[i] + half[j] - worn, "edge")
        for k in range(3) if hewn else ():                                  # a face squared by hand: five planes more on it, each leant a hair (`hewn`: how much)
            for s in (-1, 1):
                for _ in range(5):
                    n, at = rng.normal(0, hewn, 3), rng.uniform(-0.6, 0.6, 3) * half
                    n[k], at[k] = s, s * half[k]
                    self.cut(n, n @ at, "skin")

    def cut(self, n, d, what):
        size = np.linalg.norm(n)
        self.planes.append((*(np.asarray(n, float) / size), d / size, what))
        return self

    def broken(self, rng, toward, at, rough=0.16, count=5):
        """A break across `toward` at the point `at`: planes through points near it, each leant a little another way."""
        toward = np.asarray(toward, float) / np.linalg.norm(toward)
        for _ in range(count):
            n = toward + rng.normal(0, rough, 3)
            n /= np.linalg.norm(n)
            side = rng.normal(0, 0.3, 3) * self.size
            side -= toward * (side @ toward)
            self.cut(n, n @ (np.asarray(at, float) + 0.5 * side) + rng.uniform(0.0, 0.02), "break")
        return self

    def chipped(self, rng, corners, deep=(0.03, 0.09)):
        for _ in range(corners):
            n = rng.choice((-1, 1), 3) * rng.uniform(0.35, 1.0, 3)
            n /= np.linalg.norm(n)
            reach = np.abs(n) @ (self.size / 2)
            self.cut(n, reach - rng.uniform(*deep), "break")
        return self

    def moved(self, R, by=(0.0, 0.0, 0.0)):
        """The same stone turned by R, then moved."""
        out = Stone.__new__(Stone)
        out.kind, out.size, out.parts = self.kind, self.size, [q.moved(R, by) for q in self.parts]
        out.planes = [(*n, d + n @ np.asarray(by, float), what) for n, d, what in ((R @ np.array(p[:3]), p[3], p[4]) for p in self.planes)]
        return out

    def middle(self):
        """The centre of its corners' hull, for the balance, and its corners."""
        N, d = np.array([p[:3] for p in self.planes]), np.array([p[3] for p in self.planes])
        inside = inner_point(N, d)
        X = HalfspaceIntersection(np.column_stack([N, -d]), inside).intersections
        hull = ConvexHull(X)
        t = X[hull.simplices] - X.mean(0)
        vol = np.abs(np.linalg.det(t))
        return X.mean(0) + (t.sum(1) / 4 * vol[:, None]).sum(0) / vol.sum(), X[hull.vertices]

    def faces(self):
        """[(the corners of a face in order, its normal, what it is)]"""
        N, d = np.array([p[:3] for p in self.planes]), np.array([p[3] for p in self.planes])
        X = np.unique(np.round(HalfspaceIntersection(np.column_stack([N, -d]), inner_point(N, d)).intersections, 7), axis=0)
        out = []
        for n, off, plane in zip(N, d, self.planes):
            on = X[np.abs(X @ n - off) < 2e-6]
            if len(on) < 3:
                continue
            c = on.mean(0)
            u = np.cross(n, (1, 0, 0) if abs(n[0]) < 0.7 else (0, 1, 0))
            u /= np.linalg.norm(u)
            v = np.cross(n, u)
            on = on[np.argsort(np.arctan2((on - c) @ v, (on - c) @ u))]
            out.append((on, n, plane[4]))
        return out


def inner_point(N, d):
    """The middle of the largest ball between the planes."""
    from scipy.optimize import linprog
    r = linprog([0, 0, 0, -1], A_ub=np.column_stack([N, np.ones(len(N))]), b_ub=d, bounds=[(None, None)] * 3 + [(0, None)])
    if not r.success or r.x[3] < 1e-4:
        raise ValueError("nothing is left of a stone")
    return r.x[:3]


# ---------------------------------------------------------------------------------------------------------------- the heap
def ground(clear=True):
    """The heights the heap falls on: the paving, the jambs that still stand, the walls beside the stair, the steps that go on behind."""
    L = spec.STALL
    H = np.full(A.shape, S["floor"])
    for k in range(8):
        H[A > S["steps"][0] + k * S["steps"][1]] = S["floor"] + (k + 1) * S["steps"][2]
    jamb = (np.abs(A) < L["depth"] / 2) & (np.abs(B) > S["wide"] / 2)
    H[jamb] = L["lintel_bottom"]
    H[~jamb & (np.abs(B) > S["wall"])] = 9.0                              # nothing lies on the walls beside the stair
    H[np.abs(B) > S["wide"] / 2 + L["jamb"]] = 9.0
    for a0, a1, b0, b1 in S["clear"] if clear else ():
        H[(A > a0) & (A < a1) & (B > b0) & (B < b1)] = 9.0
    return H


def turn(axis, angle):
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = np.cos(angle), np.sin(angle)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def under_over(stone, X, x, y):
    """The lowest and the highest height of a stone in the cells its corners X span, moved to (x, y); its window of the map. None where it leaves the map."""
    lo = np.floor((X[:, :2].min(0) + (x, y) - LOW) / CELL).astype(int)
    hi = np.ceil((X[:, :2].max(0) + (x, y) - LOW) / CELL).astype(int)
    if (lo < 0).any() or (hi > A.shape).any():
        return None
    win = np.s_[lo[0]:hi[0], lo[1]:hi[1]]
    a, b = A[win] - x, B[win] - y
    P = np.array([p[:4] for p in stone.planes])
    low, high = np.full(a.shape, -9.0), np.full(a.shape, 9.0)
    for nx, ny, nz, d in P:
        if abs(nz) < 1e-6:
            high[nx * a + ny * b > d] = -9.0
        else:
            z = (d - nx * a - ny * b) / nz
            if nz < 0:
                np.maximum(low, z, out=low)
            else:
                np.minimum(high, z, out=high)
    return low, high, low < high, win


def balanced(a, b, margin):
    """Whether the middle (the origin) lies between the points it touches."""
    if len(a) < 3:
        return False
    turns = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    return (np.outer(np.cos(turns), a) + np.outer(np.sin(turns), b)).max(1).min() > margin


def reach_at(h):
    """How far the heap goes toward the square and toward the lane at the height h: steep, as squared stones wedged between two jambs lie."""
    f = np.clip(h / S["crown"], 0, 1)
    return -np.interp(f, *S["front"]), np.interp(f, *S["back"])


def let_down(stone, H, rng, tries, wish, lean=0.3, spot=None, yaw=(0.0, 2 * np.pi), top=None, tip=None, proud=2.6, over=0.0, margin=0.012, steep=9.0):
    """Lays the stone in the best of `tries` places: (stone turned, its place) or None. `wish(a, b, h)`: what a place costs beside its height; `yaw`: the turns it may lie in;
    `top(a, b)`: the height it may not pass; `tip`: how far it leans to one end; `proud`: how many times its height it may stand over what is round it, so that no tower grows;
    `over`: how far out of the heap's slope it may stand; `margin`: how far inside those points its middle must lie, less than nothing for a thing that is wedged; `steep`: the slope it would roll off."""
    best = None
    for _ in range(tries):
        x, y = spot(rng) if spot else (rng.uniform(-1.2, 1.4), rng.uniform(-1.45, 1.45))
        i, j = ((np.array([x, y]) - LOW) / CELL).astype(int)
        r = int(max(3, 0.3 * min(stone.size[:2]) / CELL))
        patch = H[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1]
        ga, gb = np.gradient(patch, CELL)
        if np.hypot(np.median(ga), np.median(gb)) > steep:
            continue
        slope = np.clip([np.median(ga), np.median(gb)], -0.6, 0.6) if rng.random() < 0.6 else np.zeros(2)
        up = np.array([-slope[0], -slope[1], 1.0]) + np.append(rng.normal(0, lean * 0.4, 2), 0)
        up /= np.linalg.norm(up)
        axis = np.cross((0, 0, 1), up)
        lay = turn(axis, np.arccos(np.clip(up[2], -1, 1))) if np.linalg.norm(axis) > 1e-6 else np.eye(3)
        if tip:
            lay = turn((1, 0, 0), rng.choice((-1, 1)) * rng.uniform(*tip)) @ turn((0, 1, 0), rng.normal(0, 0.12))
        side = np.eye(3) if tip else turn((1, 0, 0), rng.choice((0, 0, 0, 0.5, 1.0)) * np.pi)
        body = stone.moved(lay @ turn((0, 0, 1), rng.uniform(*yaw)) @ side)
        c, X = body.middle()
        body = body.moved(np.eye(3), -c)                                     # its middle at the origin
        X = X - c
        got = under_over(body, X, x, y)
        if got is None:
            continue
        low, high, on, win = got
        if on.sum() < 6:
            continue
        gap = np.where(on, H[win] - low, -9.0)
        z = gap.max()
        if z > 5:
            continue
        near = on & (z - gap < 0.022)
        if not balanced(A[win][near] - x, B[win][near] - y, margin):
            continue
        k = int(np.ptp(X[:, 0]) / CELL * 0.6)
        wide = H[max(win[0].start - k, 0):win[0].stop + k, max(win[1].start - k, 0):win[1].stop + k]
        if z - np.percentile(wide, 35) > proud * np.ptp(X[:, 2]):
            continue
        fa, fb = reach_at(z)
        if X[:, 0].min() + x < fa - over or X[:, 0].max() + x > fb + over:
            continue
        if top and z + X[:, 2].max() > top(x, y):
            continue
        cost = z + 2.2 * float((z - gap[on]).mean()) + wish(x, y, z)
        if best is None or cost < best[0]:
            best = cost, body, np.array([x, y, z]), win, np.where(on, high + z, -9.0)
    if best is None:
        return None
    _c, body, at, win, top = best
    H[win] = np.maximum(H[win], top)
    return body, at


def shape_of(kind, rng, r=None):
    """A stone of one of the kinds that fell: a tread, a block of the walls, a half of the lintel, rubble."""
    L = spec.STALL
    if kind == "lintel":
        size = (S["lintel"], L["depth"] * 0.62, L["lintel_top"] - L["lintel_bottom"])
        s = Stone(size, 0.03, 0.032, rng).broken(rng, (1, 0, 0.25), (size[0] / 2 - 0.10, 0, 0), 0.3, 10).chipped(rng, 8, (0.04, 0.12))
    elif kind == "tread":
        size = (rng.uniform(0.5, 1.0), rng.uniform(0.36, 0.44), rng.uniform(0.15, 0.19))
        s = Stone(size, 0.02, 0.022, rng).broken(rng, (1, rng.normal(0, 0.35), rng.normal(0, 0.2)), (size[0] / 2 - rng.uniform(0.04, 0.12), 0, 0)).chipped(rng, rng.integers(0, 3))
    elif kind in ("block", "small"):
        size = np.array((rng.uniform(0.34, 0.66), rng.uniform(0.28, 0.42), rng.uniform(0.2, 0.32))) * (1.0 if kind == "block" else rng.uniform(0.5, 0.75))
        s = Stone(size, 0.016, 0.03, rng).broken(rng, (rng.normal(0.8, 0.3), rng.normal(0, 0.5), rng.normal(0, 0.3)), (size[0] / 2 - rng.uniform(0.08, 0.22) * size[0], 0, 0)).chipped(rng, rng.integers(1, 4), (0.02, 0.12 * size[0] + 0.02))
    elif kind == "beam":                                                    # the prop, broken: its ends in splinters
        side = L["prop_side"]
        size = np.array((rng.uniform(0.75, 1.15), side, side))
        s = Stone(size, 0.012)
        for y in (-0.33, 0.0, 0.33):
            for z in (-0.25, 0.25):
                q = Stone((size[0], side * 0.335, side * 0.5), 0.004)
                end = size[0] / 2 - rng.uniform(0.0, 0.30)
                q.cut((1, rng.normal(0, 1.2), rng.normal(0, 1.2)), end, "break").cut((1, rng.normal(0, 2.0), rng.normal(0, 2.0)), end + 0.02, "break")
                q.cut((-1, rng.normal(0, 1.2), rng.normal(0, 1.2)), size[0] / 2 - rng.uniform(0.0, 0.12), "break")
                s.parts.append(q.moved(np.eye(3), (0, y * side, z * side)))
    else:                                                                   # rubble: a corner of a block, broken all round
        r = r or rng.uniform(*S[kind])
        size = r * rng.uniform((1.0, 0.7, 0.5), (1.5, 1.1, 0.8))
        s = Stone(size, 0.1 * r)
        for _ in range(3):
            n = rng.normal(0, 1, 3)
            n /= np.linalg.norm(n)
            s.broken(rng, n, n * (np.abs(n) @ size) * 0.32, 0.25, 2)
    s.kind = kind
    return s


@np.errstate(all="ignore")
def heap():
    """[(stone, its middle)] of all that fell."""
    rng = np.random.default_rng(S["seed"])
    H, out = ground(), []

    crown = lambda a, b: S["crown"] - S["fall"] * abs(b - S["top_at"]) - 0.5 * abs(a - 0.1)

    def lay(kind, tries, wish, **how):
        try:
            got = let_down(shape_of(kind, rng), H, rng, tries, wish, **how)
        except ValueError:                                                  # broken away whole: another one
            return False
        if got:
            out.append((*got, kind))
        return bool(got)

    def lintel(side, tip, h):
        """A half of the lintel, its broken end toward the other: `side` it lies on, `tip` how steeply, `h` about how high."""
        across = np.pi / 2 if side < 0 else -np.pi / 2
        for _ in range(6):
            if lay("lintel", 900, lambda a, b, z: 1.5 * abs(b - side * 0.74) + 0.6 * abs(a + 0.2) + 0.8 * abs(z - h), tip=tip, yaw=(across - 0.4, across + 0.4),
                   spot=lambda r: (r.uniform(-0.45, 0.1), side * r.uniform(0.2, 1.0)), proud=9.0, over=0.3, margin=0.03):
                return
        raise SystemExit("slide.py: a half of the lintel finds no place")

    timber = np.zeros(H.shape, bool)

    def prop():
        """The prop in its two ends, thrown against the front of the heap."""
        before = H.copy()
        for side, b0 in ((-1, -0.5), (1, 0.45)):
            for _ in range(12):
                if lay("beam", 400, lambda a, b, h, at=b0: abs(b - at) + abs(h - 0.95) + abs(a + 0.55), tip=(0.45, 1.0), spot=lambda r, at=b0: (r.uniform(-0.75, -0.35), at + r.uniform(-0.3, 0.3)),
                       proud=9.0, over=0.5, margin=-0.16, top=lambda a, b: 2.0, yaw=(0.2, np.pi - 0.2) if side > 0 else (np.pi + 0.2, 2 * np.pi - 0.2)):
                    break
        timber[:] = maximum_filter(H != before, 5)

    def bare(a, b):
        """Whether a place lies on the prop: a pebble that lay on the end of it hung in the air to the eye."""
        return timber[tuple(((np.array([a, b]) - LOW) / CELL).astype(int))]

    # what comes down between the stones, when the heap is so high: the halves of the lintel, which broke at its crack, and the prop; the last stones lie on them
    between = [(S["first"], lambda: lintel(-1, (0.45, 0.85), S["first"])), (S["second"], lambda: (lintel(1, (0.2, 0.55), S["second"] + 0.25), prop()))]
    missed = 0
    while missed < S["missed"]:                                             # large stones while one finds a place under the top of the heap, then smaller ones between them
        kind = rng.choice(("block", "tread"), p=(0.55, 0.45)) if missed < S["missed"] / 2 else "small"
        found = lay(kind, 220, lambda a, b, h: 0.3 * abs(a - 0.05), lean=0.7, top=crown)
        missed = missed + 1 if not found else missed if kind == "small" else 0
        if between and H[(np.abs(A) < 0.4) & (np.abs(B) < 1.2)].mean() > between[0][0]:
            between.pop(0)[1]()
    if between:
        raise SystemExit("slide.py: the heap is too low for the lintel")
    for _ in range(S["upon"]):
        lay(rng.choice(("block", "small")), 80, lambda a, b, h: 0.2 * abs(a), lean=1.0, top=lambda a, b: crown(a, b) + 0.3)
    body = H.copy()
    for kind, count in (("rubble", S["counts"][0]), ("gravel", S["counts"][1])):
        for _ in range(count):
            lay(kind, 40, lambda a, b, h: rng.uniform(0, 1.6), lean=1.2, spot=lambda r: (r.normal(-0.3, 0.6), r.uniform(-1.1, 1.1)), top=lambda a, b: -9.0 if bare(a, b) else crown(a, b) - 0.1, proud=0.8, over=0.3, steep=0.3)
    for _ in range(S["toe"]):                                               # and what ran out over the landing, small enough to be stepped over
        lay("gravel" if rng.random() < 0.6 else "rubble", 40, lambda a, b, h: 2.5 * h + rng.uniform(0, 0.5), lean=1.0, spot=lambda r: (-0.72 - abs(r.normal(0, 0.24)), r.uniform(-1.1, 1.1)), top=lambda a, b: -9.0 if bare(a, b) else 0.45, proud=1.5, over=0.35)
    return out, H, body


# ---------------------------------------------------------------------------------------------------------------- what is drawn
DEEP = 0.03                                    # of the cells of the shade
TOP = 4.2


def filled(laid):
    """The heap as cells, full or empty: for the shade between the stones."""
    F = np.zeros((*A.shape, int(TOP / DEEP)), bool)
    mids = (np.arange(F.shape[2]) + 0.5) * DEEP - 0.3
    F |= mids[None, None] < np.minimum(ground(clear=False), 3.0)[..., None]
    for s, at, _kind in laid:
        _c, X = s.middle()
        low, high, on, win = under_over(s, X, *at[:2])
        F[win] |= on[..., None] & (mids > low[..., None] + at[2]) & (mids < high[..., None] + at[2])
    return F


def open_sky(F, p, n, rng, rays=64):
    """The share of the light that reaches a place p of a face with the normal n: rays through the cells, those from above count for more."""
    d = rng.normal(0, 1, (rays, 3))
    d /= np.linalg.norm(d, axis=1)[:, None]
    d[d @ n < 0] *= -1
    free, far = np.ones(rays, bool), np.arange(0.045, 0.9, 0.03)
    for t in far:
        q = p + n * 0.02 + d * t
        i = np.column_stack([(q[:, :2] - LOW) / CELL, (q[:, 2] + 0.3) / DEEP]).astype(int)
        ok = ((i >= 0) & (i < F.shape)).all(1)
        free[ok] &= ~F[tuple(i[ok].T)]
    w = (d @ n) * (1.0 + 0.6 * d[:, 2])
    return float((w * free).sum() / w.sum())


STEP = 4                                       # cells of the map to one of the dirt


def earth(body, rng):
    """The dirt and dust between the stones, heights on a coarse map: a mound a little under them, so that no light comes through the heap."""
    E = minimum_filter(body, 5)[::STEP, ::STEP] - 0.12
    return np.where(np.abs(B[::STEP, ::STEP]) > S["wide"] / 2 - 0.06, -0.2, np.minimum(E, np.interp(A[::STEP, ::STEP], *S["mound"]))) + rng.uniform(-0.03, 0.03, E.shape)


def slopes(E):
    """The triangles of the dirt over the paving."""
    V = np.stack([A[::STEP, ::STEP], B[::STEP, ::STEP], E], -1)
    for i in range(E.shape[0] - 1):
        for j in range(E.shape[1] - 1):
            for t in ((V[i, j], V[i + 1, j], V[i + 1, j + 1]), (V[i, j], V[i + 1, j + 1], V[i, j + 1])):
                if max(q[2] for q in t) > S["floor"]:
                    yield np.array(t)


def bedded(E, F, rng):
    """[(stone, its middle, kind)] of the broken stones that stick in the dirt, by about half of each: the heap is steep, and its dirt alone is a bare wall between the large stones.
    The large ones first, then smaller ones in the places left; none where a fallen stone lies."""
    t = np.array(list(slopes(E)))
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    n /= 2 * area[:, None]
    at, wide, out = np.zeros((0, 3)), np.zeros(0), []
    for (r0, r1), tries in S["bedded"]:
        for k in rng.choice(len(t), tries, p=area / area.sum()):
            u = np.sort(rng.random(2))
            r = rng.uniform(r0, r1)
            p = np.array([u[0], u[1] - u[0], 1 - u[1]]) @ t[k] + n[k] * 0.1 * r
            if len(at) and (np.linalg.norm(at - p, axis=1) < 0.42 * (wide + r)).any():
                continue
            q = p + n[k] * 0.25 * r + 0.3 * r * rng.normal(0, 1, (12, 3))
            i = np.column_stack([(q[:, :2] - LOW) / CELL, (q[:, 2] + 0.3) / DEEP]).astype(int)
            i = np.clip(i, 0, np.array(F.shape) - 1)
            if F[tuple(i.T)].mean() > 0.2:
                continue
            try:
                stone = shape_of("rubble", rng, r).moved(turn(rng.normal(0, 1, 3), rng.uniform(0, 2 * np.pi)))
                c, X = stone.middle()
            except ValueError:
                continue
            if np.abs(X[:, 1] - c[1] + p[1]).max() > (S["wide"] / 2 if abs(p[0]) < 0.5 * spec.STALL["depth"] else S["wall"]) - 0.01 or (X[:, 2] - c[2] + p[2]).max() < S["floor"]:
                continue
            at, wide = np.vstack([at, p]), np.append(wide, r)
            out.append((stone.moved(np.eye(3), -c), p, "rubble"))
    return out


@functools.lru_cache(maxsize=None)
def fallen():
    """The heap as two pieces, its stones toward the square and those toward the lane, each face in one of a few colours."""
    laid, _H, body = heap()
    rng = np.random.default_rng(S["seed"] + 1)
    E = earth(body, rng)
    laid = laid + bedded(E, filled(laid), rng)
    F, tris, colours, side, wood = filled(laid), [], [], [], []
    F |= ((np.arange(F.shape[2]) + 0.5) * DEEP - 0.3)[None, None] < (np.kron(E, np.ones((STEP, STEP)))[:A.shape[0], :A.shape[1]] - 0.05)[..., None]
    for s, at, kind in laid:
        base = np.array(S["colours"][kind][rng.integers(len(S["colours"][kind]))]) * rng.uniform(0.88, 1.06)
        for q in s.parts or [s]:
            for on, n, what in q.faces():
                on = on + at
                sky = open_sky(F, on.mean(0), n, rng)
                if sky < 0.02:
                    continue                                                # nobody can see it
                tone = {"skin": 1.0, "edge": 1.07}.get(what) or rng.uniform(*S["fresh"])
                c = np.minimum(base * tone, 0.95) * (S["dark"] + (1 - S["dark"]) * min(1.0, sky * 1.25))
                for i in range(1, len(on) - 1):
                    tris.append((on[0], on[i], on[i + 1]))
                    colours.append(c)
                    side.append(at[0] < 0)
                    wood.append(kind == "beam")
    for t in slopes(E):
        tris.append(t)
        colours.append(np.array(S["earth"]) * rng.uniform(0.8, 1.2))
        side.append(t[:, 0].mean() < 0)
        wood.append(False)
    tris, colours, side, wood = (np.array(q) for q in (tris, colours, side, wood))
    seen = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) > 1e-7       # a sliver without width has no normal
    tris, colours, side, wood = tris[seen], colours[seen], side[seen], wood[seen]
    out = []
    for half, middle in ((side, -0.5), (~side, 0.5)):
        shift, p = np.array([middle * S["half"][0], 0.0, S["middle"]]), Piece()
        for what, shades in ((half & ~wood, S["shades"][0]), (half & wood, S["shades"][1])):           # the wood apart, or its brown is lost among the stones
            if what.sum() < shades:
                continue
            few, which = kmeans2(colours[what], shades, minit="++", seed=3)
            for k in np.unique(which):
                t = tris[what][which == k] - shift
                p.add((t.reshape(-1, 3), np.arange(3 * len(t)).reshape(-1, 3)), tuple(few[k]), crease=1.0)
        out.append(p)
    rng = np.random.default_rng(3)
    for a, b in S["rolled"]:                                                # apples that rolled out over the paving
        out[0].put(apple(rng, 0.039), np.array([a, b, S["floor"] + 0.036]) - (-0.5 * S["half"][0], 0, S["middle"]), yaw=rng.uniform(0, 360), tilt=rng.uniform(-60, 60))
    return out


# ---------------------------------------------------------------------------------------------------------------- the mason's cart
def dressed(k, thrown=False):
    """Stone `k` of the cart (spec.CART stones), or the one the mason lays last: squared, its edges worn, a corner or two knocked off. Its middle is the origin.
    `thrown`: as it lies in the storm night, broken by its fall and dark with rain; its foot stays, on which it stands."""
    C = spec.CART
    if k < len(C["stones"]):
        long, broad, high, _turn, light = C["stones"][k]
    else:
        (long, broad, _turn), light = C["last"], C["new"]
        high = C["last_high"]
    rng = np.random.default_rng(40 + k)
    s = Stone((long, broad, high - C["joint"]), 0.014, 0.010, rng).chipped(rng, 3, (0.02, 0.05))
    if thrown:
        n, at, light = *S["thrown"][k], 0.8 * light
        s.broken(rng, n, at, 0.2, 6)
    base, p = np.array(S["colours"]["block"][0]) * light, Piece()
    for on, _n, what in s.faces():
        c = np.minimum(base * {"skin": 1.0, "edge": 1.06, "break": 1.13}[what], 0.95)
        p.add((on, [(0, i, i + 1) for i in range(1, len(on) - 1)]), tuple(c))
    return p


def seat(which):
    """The top of a jamb after the fall, 0 to the right of the way up, 1 to the left: the corner that carried the lintel is gone, and the end of the lintel is still on what is left. The origin is the middle
    of its box (lintel.seat_boxes). Every stone is cut by the same planes, so one break runs through the courses."""
    from island.parts import lintel
    L, Q, side = spec.STALL, S["seat"], (-1, 1)[which]
    (_c, half), foot, rng, p = lintel.seat_boxes((np.zeros(2), np.array([1.0, 0.0]), np.array([0.0, 1.0]), 0.0, S["wide"]))[which], lintel.seat_foot(), np.random.default_rng(60 + which), Piece()
    zero, edge = foot + half[2], -L["jamb"] / 2                             # the edge of the opening, on the axis that goes from it into the wall

    def breaks(low, high, twist, rough):
        """The planes through two places (from the opening's edge, over the floor), what lies toward the opening cut away."""
        (b0, h0), (b1, h1) = low, high
        toward = np.array([twist * (h1 - h0), h0 - h1, b1 - b0]) / np.hypot(b1 - b0, h1 - h0)
        middle, out = np.array([0.0, edge + 0.5 * (b0 + b1), 0.5 * (h0 + h1) - zero]), []
        for _ in range(7):
            n = toward + rng.normal(0, rough, 3)
            n /= np.linalg.norm(n)
            out.append((n, n @ (middle + (rng.uniform(-0.5, 0.5) * L["depth"], *rng.normal(0, 0.05, 2)))))
        return out

    def stone(size, at, cuts, colour, worn=0.012):
        s = Stone(size, worn).moved(np.eye(3), at)
        for n, d in cuts:
            s.cut(n, d, "break")
        try:
            faces = s.moved(np.diag((1.0, side, 1.0))).faces()
        except ValueError:                                                  # it went with the corner
            return
        for on, n, what in faces:
            c = np.minimum(np.array(lintel.at_night(colour)) * ({"skin": 1.0, "edge": 1.05}.get(what) or rng.uniform(*Q["fresh"])), 0.95)
            p.add((on, [(0, i, i + 1) for i in range(1, len(on) - 1)]), tuple(c))

    out, down, twist = Q["corner"][which]
    corner = breaks((0.0, L["lintel_bottom"] - down), (out, L["lintel_bottom"]), twist, 0.10)
    for middle, size, colour in lintel.jamb_courses()[-Q["courses"]:]:
        stone(size, (0, 0, middle - zero), corner, colour)
    stone((L["depth"], L["jamb"] - 0.01, L["lintel_bottom"] - foot), (0, 0, 0.5 * (foot + L["lintel_bottom"]) - zero), [(n, d - 0.012) for n, d in corner], lintel.STONE)
    low, high = Q["stub"][which]
    end = breaks((low, L["lintel_bottom"]), (high, L["lintel_top"]), 0.0, 0.13)
    thick, band = L["lintel_top"] - L["lintel_bottom"], L["band"]
    stone((L["depth"], L["jamb"], thick), (0, 0, L["lintel_bottom"] + 0.5 * thick - zero), end, np.array(lintel.LINTEL) * 0.96)
    for h in (L["lintel_bottom"] + 0.5 * band, L["lintel_top"] - 0.5 * band):  # the bands along its face, as on the whole one
        stone((0.03, L["jamb"], band), (-half[0] - 0.008, 0, h - zero), [(n, d - 0.01) for n, d in end], np.array(lintel.LINTEL) * 1.09, 0.004)
    return p


def prop_stub():
    """What still stands of the prop, wet: its foot, broken off in splinters, and crumbs of its wood. The floor is at 0."""
    rng, p, wet = np.random.default_rng(12), Piece(), np.array((0.30, 0.22, 0.15))
    side, high = 0.18, 0.56
    for x in (-0.33, 0.0, 0.33):
        for y in (-0.33, 0.0, 0.33):
            q = Stone((side * 0.35, side * 0.35, high), 0.004)
            end = high / 2 - rng.uniform(0.0, 0.26)
            for _ in range(3):
                q.cut((*rng.normal(0, 1.5, 2), 1), end * 0.4, "break")
            solid(p, q.moved(np.eye(3), (x * side, y * side, high / 2)), tuple(wet * rng.choice((0.85, 1.0, 1.2))))
    for a, b in ((0.2, 0.1), (-0.18, 0.15), (0.12, -0.2), (-0.22, -0.12), (0.26, -0.05)):
        q = Stone(rng.uniform((0.05, 0.02, 0.015), (0.12, 0.035, 0.025)), 0.004).moved(turn((0, 0, 1), rng.uniform(0, 3.1)), (a, b, 0.012))
        solid(p, q, tuple(wet * 1.2))
    return p


def cart_rope():
    """The rope round the topmost stone of the cart, its middle the origin: two turns of a round rope drawn tight round the four corners, a knot at the back and its two ends."""
    long, broad, _high, _turn, _light = spec.CART["stones"][-1]
    p, thick, colour = Piece(), 0.013, (0.56, 0.45, 0.29)
    outline = np.array(round_rect(long + 2 * thick, broad + 2 * thick, 0.03, 4))
    for k in range(2):
        z = (2 * k - 1) * 1.05 * thick + 0.006 * np.sin(np.arange(len(outline)) * 0.9 + k)
        loop = np.column_stack([outline, z])
        p.add(rod(np.vstack([loop, loop[:2]]), thick, 8, caps=False), colour)
    back = -long / 2 - 2 * thick
    p.add(turned([(0.004, -0.032), (0.028, -0.018), (0.034, 0.0), (0.028, 0.018), (0.004, 0.032)], 10, (back, 0.03, 0.0)), colour)
    for side, down in ((-1, 0.20), (1, 0.15)):
        p.add(rod([(back - 0.012, 0.03 + 0.015 * side, 0.0), (back - 0.03, 0.03 + 0.035 * side, -0.05), (back - 0.022, 0.03 + 0.045 * side, -down)], (thick, thick, 1.15 * thick), 8), colour)
    return p


def cart_wheel():
    """A wheel of the cart, its axle along z: three planks in a ring of iron, a nave with the end of the axle in it."""
    across, wide, _along = spec.CART["wheel"]
    r, p, rng = across / 2, Piece(), np.random.default_rng(7)
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    ring = np.column_stack([np.cos(t), np.sin(t)])
    rows = [np.column_stack([ring * q, np.full(32, z)]) for q, z in ((r - 0.022, -0.5 * wide), (r, -0.5 * wide), (r, 0.5 * wide), (r - 0.022, 0.5 * wide))]
    p.add(rings(rows + rows[:1]), (0.24, 0.22, 0.22))
    third = (2 * r - 0.04) / 3
    for k in range(3):                                                      # the planks, cut round
        s = Stone((2 * r, third - 0.006, 0.72 * wide), 0.006).moved(np.eye(3), (0, (k - 1) * third, 0))
        for a in t:
            s.cut((np.cos(a), np.sin(a), 0), r - 0.018, "skin")
        c = tuple(np.array((0.50, 0.39, 0.29)) * rng.uniform(0.85, 1.1))
        for on, _n, _what in s.faces():
            p.add((on, [(0, i, i + 1) for i in range(1, len(on) - 1)]), c)
    for z in (-1, 1):
        rows = [np.column_stack([ring * q, np.full(32, z * h * wide)]) for q, h in ((0.055, 0.3), (0.055, 0.62), (0.045, 0.7), (0.0005, 0.7))]
        p.add(rings(rows if z < 0 else rows[::-1]), (0.30, 0.27, 0.25))
    return p


def solid(p, stone, colour):
    for on, _n, _what in stone.faces():
        p.add((on, [(0, i, i + 1) for i in range(1, len(on) - 1)]), colour)


REDS = ((0.52, 0.12, 0.10), (0.58, 0.20, 0.12), (0.47, 0.09, 0.10), (0.56, 0.39, 0.15))


def apple(rng, r):
    p = Piece()
    outline = ((0.0, -0.80), (0.38, -0.92), (0.72, -0.72), (0.97, -0.2), (1.0, 0.18), (0.86, 0.62), (0.52, 0.86), (0.22, 0.80), (0.0, 0.62))
    p.add(turned([(q * r, h * r) for q, h in outline], 12), REDS[rng.choice(4, p=(0.45, 0.25, 0.2, 0.1))])
    p.add(rod([(0, 0, 0.6 * r), (0.004, 0, 1.05 * r)], 0.0022, 5), (0.27, 0.19, 0.12))
    return p


def apple_crate():
    """The fair's crate of apples: slats with gaps on four posts, a hand hole in each end, apples heaped in it. The origin is the middle of its foot."""
    side, high = S["crate"]
    p, rng, half = Piece(), np.random.default_rng(5), side / 2
    # WHY the wood of the broken prop, never lighter: a lighter crate draws the eye from the fallen stair; the apples alone say that it is there
    woods = [tuple(np.array(S["colours"]["beam"][0]) * t) for t in (0.84, 0.92, 1.0)]
    for a in (-1, 1):
        for b in (-1, 1):
            solid(p, Stone((0.035, 0.035, high - 0.015), 0.004).moved(np.eye(3), (a * (half - 0.032), b * (half - 0.032), high / 2)), woods[0])
    slat = (high - 0.02) / 4
    for k in range(4):
        z = 0.01 + slat * (k + 0.5)
        for s in (-1, 1):
            for end in (False, True):
                parts = [(side - (0.0 if end else 0.028), 0.0)]
                if end and k == 3:                                       # the top board of an end has the hand hole
                    parts = [(side * 0.33, -side * 0.335), (side * 0.33, side * 0.335)]
                for long, off in parts:
                    size = (0.014, long, slat - 0.016) if end else (long, 0.014, slat - 0.016)
                    at = (s * (half - 0.007), off, z) if end else (off, s * (half - 0.007), z)
                    solid(p, Stone(size, 0.003).moved(turn((0, 0, 1), rng.normal(0, 0.006)), at), woods[rng.integers(3)])
        for s in (-1, 1) if k == 3 else ():
            solid(p, Stone((0.014, side * 0.36, 0.024), 0.003).moved(np.eye(3), (s * (half - 0.007), 0, high - 0.018)), woods[1])
    solid(p, Stone((side - 0.03, side - 0.03, 0.012), 0.002).moved(np.eye(3), (0, 0, 0.02)), woods[0])
    for layer, (n, z) in enumerate(((5, high - 0.055), (4, high + 0.005))):
        for i in range(n):
            for j in range(n):
                x, y = (((np.array((i, j)) + 0.5) / n - 0.5) * (side - 0.05 - 0.09 * layer)) + rng.normal(0, 0.004, 2)
                p.put(apple(rng, rng.uniform(0.037, 0.043)), (x, y, z), yaw=rng.uniform(0, 360), tilt=rng.uniform(-35, 35), roll=rng.uniform(-35, 35))
    return p
