"""The audit of clashes: what runs through what in the built town (docs/DESIGN.md 7.10). It reads the town file by the pieces of the audit of sense (sense.Town),
which asks whether a thing is carried; this one asks whether a part of it that is seen runs into something it cannot run into.

    crossing  a loose thing, a cloth or a plant that reaches into a mass (a wall, a rock, a roof, a floor of stone, the ground) deeper than what stands or hangs
              there needs, with a part of it outside.
    hidden    such a thing with nothing of it outside: drawn and never seen.
    covered   a pane of glass with a mass right before it: a window that looks into a rock or another house.

A point lies in a mass when a line from it leaves more faces of the mass than it enters. WHY the sign and no plain count of odd and even: a wall runs through the
next one, and a point in both of them passes two faces, which odd and even call outside. The line up must say so (what has the sky over it lies in nothing) and
three of the four level ones, as some shells are open. A room is hollow though the house round it is drawn from outside alone: ROOMS.
`python tools/dlmap.py clash` prints the findings, the deepest first.
"""
import numpy as np
from scipy.spatial import cKDTree

from . import sense, spec
from .solids.rooms import entered_rooms

# UNITS: metres
RULES = dict(
    mass=('plaster', 'masonry', 'stone', 'rock', 'roof', 'paving'),                      # the roles that nothing reaches into
    loose=sense.RULES['loose'] + ('foliage', 'flower', 'thing', 'net'),
    deep=0.12,                   # deeper in a mass than this is a finding: a nail, a foot in a joint and the lean of a pot are less (the faces are known by points 0.1 apart)
    share=0.08,                  # ... with this share of its points at least
    size=0.12,                   # a thing smaller across than this is a leaf or a crumb
    most=160,                    # points asked of one piece
    reach=14.0,                  # how far a line looks for the faces of a mass
    bin=0.5,                     # the bins of the faces across the line
    pane=dict(before=0.45, start=0.06, share=0.35, step=0.12),       # a mass within `before` of a pane, over this share of it
)
ACROSS = {0: (1, 2), 1: (0, 2), 2: (0, 1)}      # the two axes across each
FAR = 1.5                        # UNITS: metres: the faces of a mass are looked for no farther than this from what lies in it
OFF = np.array([0.0013, 0.0017, 0.0011])        # UNITS: metres: the lines start this far from the points, or one along the edge of two faces meets neither
HIGH = 4.0                       # UNITS: metres: a room is this high at most
# what is meant to reach in: (role, the least x, y, z, the greatest x, y, z, the reason)
MEANT = ()


def in_a_hollow(p):
    """Which points lie in a room of the town, or in the shaft of the lighthouse."""
    x, y, z = p.T
    out = np.hypot(x - spec.LIGHTHOUSE[0], y - spec.LIGHTHOUSE[1]) < spec.LIGHT['r0']
    for r in entered_rooms():
        out |= (x > r.x0 - 0.05) & (x < r.x1 + 0.05) & (y > r.y0 - 0.05) & (y < r.y1 + 0.05) & (z > r.floor - 0.05) & (z < r.floor + HIGH)
    return out


class Mass:
    """The faces of the masses of a town, asked for whether points lie inside."""

    def __init__(self, tri, rules=RULES):
        # the island's axes turn the game's order of corners about: seen from outside a face runs counter-clockwise here
        self.tri, self.rules = tri, rules
        self.bins = {}
        for axis, across in ACROSS.items():
            bin_ = rules['bin']
            lo = np.floor(tri[:, :, across].min(1) / bin_).astype(int); hi = np.floor(tri[:, :, across].max(1) / bin_).astype(int)
            n = (hi - lo + 1); total = n.prod(1)
            who = np.repeat(np.arange(len(tri)), total); k = np.arange(len(who)) - np.repeat(np.cumsum(total) - total, total)
            cells = lo[who] + np.stack([k // n[who, 1], k % n[who, 1]], 1)
            code = self.code(cells); order = np.argsort(code, kind='stable')
            self.bins[axis] = code[order], who[order]

    @staticmethod
    def code(cells):
        return (cells[..., 0].astype(np.int64) + 4096) * 8192 + cells[..., 1] + 4096

    def leaves(self, p, axis, chunk=2_000_000):
        """For each point the faces left less the faces entered by the line along `axis`, up and down it: (n, 2)."""
        one, two = ACROSS[axis]
        code, who = self.bins[axis]
        at = self.code(np.floor(p[:, ACROSS[axis]] / self.rules['bin']).astype(int))
        first, last = np.searchsorted(code, at, 'left'), np.searchsorted(code, at, 'right')
        out = np.zeros((len(p), 2), int)
        many = last - first
        edges = np.searchsorted(np.cumsum(many), np.arange(0, many.sum() + chunk, chunk))
        for i, j in zip(edges[:-1], np.append(edges[1:-1], len(p))):
            c = many[i:j]
            if not c.sum():
                continue
            pt = np.repeat(np.arange(i, j), c); f = who[np.repeat(first[i:j], c) + np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c)]
            t = self.tri[f]; q = p[pt]
            u, v = t[:, :, one] - q[:, one, None], t[:, :, two] - q[:, two, None]
            w = np.stack([u[:, 1] * v[:, 2] - u[:, 2] * v[:, 1], u[:, 2] * v[:, 0] - u[:, 0] * v[:, 2], u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]], 1)
            hit = (w > 0).all(1) | (w < 0).all(1)
            pt, t, w, q = pt[hit], t[hit], w[hit], q[hit]
            d = (t[:, :, axis] * w).sum(1) / w.sum(1) - q[:, axis]
            face = np.sign(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, axis])
            near = np.abs(d) < self.rules['reach']
            for k, (side, sign) in enumerate((((d > 0) & near, 1), ((d < 0) & near, -1))):
                np.add.at(out[:, k], pt[side], (sign * face[side]).astype(int))
        return out

    def inside(self, p):
        level = (np.concatenate([self.leaves(p, 0), self.leaves(p, 1)], 1) > 0).sum(1) >= 3
        return level & (self.leaves(p, 2)[:, 0] > 0)


def run_through(tw, rules=RULES):
    """(rule, x, y, z of the deepest point, depth, share of the piece in it, size, role, into what, triangles) of the loose pieces that reach into a mass."""
    drawn = tw.piece > 0
    mass, ground = Mass(tw.tri[drawn & np.isin(tw.role, rules['mass'])], rules), Mass(tw.tri[tw.kind == sense.TERRAIN], rules)
    ask, own = [], []
    for k in np.flatnonzero(np.isin(tw.piece_role, rules['loose'])):
        p = tw.points(k)
        if k and len(p) and np.linalg.norm(p.max(0) - p.min(0)) > rules['size']:
            p = p[np.linspace(0, len(p) - 1, min(len(p), rules['most'])).astype(int)]
            ask.append(p); own.append(np.full(len(p), k))
    if not ask:
        return []
    p, own = np.concatenate(ask).astype(float), np.concatenate(own)
    q = p + OFF
    inside = (mass.inside(q) | (ground.leaves(q, 2)[:, 0] > 0)) & ~in_a_hollow(p)      # the ground is one sheet: what has it overhead lies under it
    face = np.isin(tw.piece_role[tw.pt_piece], rules['mass'])            # the points on the masses, no farther apart than the audit of sense puts them
    soil, _ = sense.samples(tw.tri[tw.kind == sense.TERRAIN], np.zeros((tw.kind == sense.TERRAIN).sum(), int), 0.1) if (tw.kind == sense.TERRAIN).any() else (np.zeros((0, 3)), None)
    pts = np.concatenate([tw.pts[face], soil]); of = np.append(tw.piece_role[tw.pt_piece[face]], np.full(len(soil), 'ground'))
    deep, nearest = np.full(len(p), 0.0), np.zeros(len(p), int)
    deep[inside], nearest[inside] = cKDTree(pts).query(p[inside], distance_upper_bound=FAR)
    deep = np.minimum(deep, FAR)
    out = []
    order = np.flatnonzero(np.r_[True, own[1:] != own[:-1]]); ends = np.append(order[1:], len(own))
    for i, j in zip(order, ends):
        k, q = own[i], p[i:j]
        size = float(np.linalg.norm(q.max(0) - q.min(0))); tris = int(tw.tri_first[k + 1] - tw.tri_first[k])
        s = inside[i:j]
        if s.mean() >= rules['share']:
            d = np.where(s, deep[i:j], 0.0)
            if d.max() > rules['deep']:
                m = d.argmax()
                into = str(of[nearest[i + m]]) if d[m] < FAR else 'far inside'
                out.append(('hidden' if s.mean() > 0.97 else 'crossing', *q[m], float(d[m]), float(s.mean()), size, str(tw.piece_role[k]), into, tris))
    return out


def blind_panes(tw, rules=RULES):
    """The panes with a mass right before them, as `run_through` gives them: the depth is how near it stands, taken from `before`."""
    r = rules['pane']
    glass = np.flatnonzero((tw.piece > 0) & (tw.role == 'glass'))
    if not len(glass):
        return []
    in_mass = (tw.piece > 0) & np.isin(tw.role, rules['mass']) | (tw.kind == sense.TERRAIN)
    tri = tw.tri[in_mass]; role = tw.role[in_mass]
    low, high = tri.min(1), tri.max(1)
    out = []
    for k in np.unique(tw.piece[glass]):
        t = tw.tri[tw.tri_order[tw.tri_first[k]:tw.tri_first[k + 1]]]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]).sum(0)
        if np.linalg.norm(n) < 0.04 or abs(n[2]) > 0.5 * np.linalg.norm(n):
            continue                                                  # a pane closed about itself (a lamp), or a skylight
        n = n / np.linalg.norm(n)
        p = tw.points(k).astype(float); far = p + n * r['before']
        near = np.flatnonzero(((low < np.maximum(p, far).max(0)) & (high > np.minimum(p, far).min(0))).all(1))
        if not len(near):
            continue
        a, e1, e2 = tri[near, 0], tri[near, 1] - tri[near, 0], tri[near, 2] - tri[near, 0]
        h = np.cross(n, e2); det = (e1 * h).sum(1)
        with np.errstate(divide='ignore', invalid='ignore'):
            s = p[:, None] - a[None]
            u = (s * h).sum(2) / det; q = np.cross(s, e1[None]); v = (q @ n) / det; d = (q * e2[None]).sum(2) / det
            hit = (u >= 0) & (v >= 0) & (u + v <= 1) & (d > r['start']) & (d < r['before'])
        shut = hit.any(1)
        if shut.mean() > r['share']:
            f = near[np.flatnonzero(hit.any(0))[0]]
            c = p.mean(0)
            out.append(('covered', *c, float(r['before'] - np.where(hit, d, np.inf).min()), float(shut.mean()), float(np.linalg.norm(p.max(0) - p.min(0))), 'glass', str(role[f]), len(t)))
    return out


def meant(row, table=MEANT):
    """The reason why a finding is meant, or None."""
    _rule, x, y, z, *_rest = row
    for role, x0, y0, z0, x1, y1, z1, why in table:
        if role == row[7] and x0 <= x <= x1 and y0 <= y <= y1 and z0 <= z <= z1:
            return why
    return None


def clashes(tw, rules=RULES, table=MEANT):
    """The findings of the town in one moment, the deepest first, without what is meant."""
    return sorted((r for r in run_through(tw, rules) + blind_panes(tw, rules) if meant(r, table) is None), key=lambda r: -r[4])
