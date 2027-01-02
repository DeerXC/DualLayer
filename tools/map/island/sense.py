"""The audit of sense: what in the built town could not exist or be used (docs/DESIGN.md 7.10).

It reads the town file as the game draws it in each moment that is played (the generator's polygons and the art's meshes of that moment's prop state,
tools/map/dlt.py) with the plan of the island, and holds every drawn piece to eight rules:
    stands   what is drawn is carried, through what it touches, down to the ground or the water. A collider is never drawn, so it carries nothing: a hook on a
             wall that only the collider has hangs in the air for the eye. Two pieces that hold only each other are both in the air (a rule that asks each
             piece for one neighbour lets a line and its flags pass together). And a loose thing of wood, cloth or leaves does not stand on the roof of a house, but on one the plan names as a floor (a terrace, a walked roof).
    borne    what is heavy does not reach out over nothing: its underside lies on something, spans between two feet, or ends close to one (island/borne.py).
    footed   a post or a buttress has something under its foot, also one that is laid round a wall (island/borne.py unfooted).
    seen     a loose thing does not lie wholly inside the wall of a house.
    hangs    a line (a rope, a wire, a row of flags) is held at both ends, and clears the heads on a way under it.
    steps    the risers of a flight are equal and its goings within what a foot takes; on a curve its treads meet edge to edge and keep a foot's hold at
             their narrow side; their sides are lines (a flight narrows to pass a house, it does not zigzag) and they lie in no house.
    floors   the floor of a room lies open: nothing of the building or of the ground is drawn over it, higher than a flag and lower than a step.
    led      in the storm night a light lies ahead wherever two ways meet (sight.unlit_junctions).
`python tools/dlmap.py sense` prints the findings by rule; `python tools/dlmap.py check` fails on a finding of a rule of GATE.
"""
import hashlib
import math

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shapely.geometry import Point, Polygon
from shapely import contains_xy

import dlt

from . import borne, drawn, sight, spec, terrain as T
from .checks import MOMENTS
from .geo import frame
from .solids.rooms import entered_rooms

# UNITS: metres and degrees
RULES = dict(
    reach=0.15,                  # nearer than this is touching
    sample=0.1,                  # the points on a triangle that stand for it are this far apart
    cell=0.2,                    # the grid that finds which pieces may touch
    line=dict(long=2.5, thin=5.0, end=1.0, head=1.8),      # a line: longer than `long`, `thin` times longer than wide; an end is its last `end` (a rail may run that far past its last post); it clears `head` over a way
                                                           # (a head, not a door's height; what is no line keeps `view`)
    loose=('wood', 'cloth', 'foliage', 'flower', 'debris', 'paper', 'crate', 'rope', 'plank', 'box', 'pot', 'slats'),   # the roles of what is put down, not built
    light=('cloth', 'iron', 'rope', 'lit', 'net'),          # the roles a line is made of
    view=(1.0, 2.6),             # what hangs over a way between these heights stands between the eye that follows a body and the body: the eye's ray is stopped by colliders, not by what is only drawn
    small=4.0,                   # a loose thing is no larger than this across
    buried=0.05,                 # in a wall: behind the line of the wall by this much
    roof=0.3,                    # on a roof: this far under the eave of the house it stands over, or higher
    riser=(0.15, 0.19), going=(0.20, 0.65),                # what a foot takes (out of doors a long tread is a pace and a step, a mule path's; a short one is cut in a cliff)
    landing=0.8, inner=0.15, waist=2,     # a tread longer than `landing` is one; on a curve a tread keeps `inner` at its narrow side; a flight's width turns from narrowing to widening `waist` times at most
    floor=dict(built=('stone', 'rock', 'ground', 'plaster'), over=(0.05, 0.4), share=0.05, step=0.1),      # over a floor: at these heights, on this share of it, asked every `step`
    even=0.01,                   # risers and goings of one flight differ by no more than this
)
SOLID, TERRAIN, OVERLAY, WATER, COLLIDER, FOOTING, SHELL, ART = 0, 1, 2, 3, 4, 5, 6, 7      # the kinds of the town file's polygons, and the art's meshes
GATE = ('air', 'borne', 'foot', 'roof', 'wall', 'line', 'steps', 'floor', 'light')                                               # the kinds of finding that fail the check (the others are open work: build/art/refit)


def town_triangles(town, state):
    """(tri (n, 3, 3) on the island's axes, role (n) as words, kind (n)) of what the town file has in prop state `state` (a bit of tools/map/dlt.py), with
    the boxes of the things in it: the base drawn in every state and the props of that one state, as the game draws that moment."""
    role_of = [name.split()[0] for name in town['materials']]
    tris, roles, kinds = [], [], []
    for m, kind, mat, verts in town['soup']:
        if kind not in (WATER, FOOTING) and m & state:
            tris.append(verts[None]); roles.append(role_of[mat]); kinds.append(OVERLAY if kind == SHELL else kind)
    parts, roles, kinds = [np.concatenate(tris)], [np.array(roles)], [np.array(kinds, np.uint8)]      # WHY lists, joined once at the end: joined at every mesh, all before it is copied again

    def add(tris, role, kind):
        parts.append(tris); roles.append(np.full(len(tris), role)); kinds.append(np.full(len(tris), kind, np.uint8))

    for m, mat, pos, idx in town['art_meshes']:
        if m & state:
            add(pos[idx], role_of[mat], ART)
    for m, tris in plant_triangles(town):               # (the wood and the core of each plant: its cards touch the core by the way they are made)
        if m & state:
            add(tris, 'foliage', OVERLAY)
    corner = np.array([(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], float)
    faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    for m, c, half, yaw in town['box_list']:                            # the boxes of the things (a crate): they carry what stands on them
        if m & state:
            p = corner * half
            p = np.stack([p[:, 0] * math.cos(yaw) + p[:, 2] * math.sin(yaw), p[:, 1], -p[:, 0] * math.sin(yaw) + p[:, 2] * math.cos(yaw)], 1) + c
            add(p[faces], 'thing', SOLID)
    tri = np.concatenate(parts).astype(np.float64)[..., [0, 2, 1]]     # the game's (x, up, z) to the island's (x, y, up)
    return tri, np.concatenate(roles), np.concatenate(kinds)


def plant_triangles(town):
    """(prop states, triangles (n, 3, 3) in the game's axes) of each plant of the town file: its prototype's solid part turned, sized and moved as the game's
    vertex shader does (shaders/plants.hlsli PlantTurn)."""
    for shape, states, _green, _petals, foot, yaw, size in town['plants']:
        _name, _wood, _tied, _pale, vert, idx, solid = town['plant_shapes'][shape]
        p = vert[idx[:solid], :3].astype(np.float64) * size
        c, s = math.cos(yaw), math.sin(yaw)
        yield states, np.stack([p[..., 0] * c + p[..., 2] * s, p[..., 1], -p[..., 0] * s + p[..., 2] * c], -1) + np.asarray(foot)


def samples(tri, label, step):
    """Points on each triangle no farther apart than `step`, one kept for each cell of `step` that a piece (`label`, one per triangle) has a point in:
    (points (m, 3), the piece of each). Without the thinning a strip of trim 5 cm wide gave a point every millimetre across it."""
    edge = np.linalg.norm(tri - np.roll(tri, 1, axis=1), axis=2).max(axis=1)
    n = np.clip(np.ceil(edge / step).astype(int), 1, 400)
    pts, own = [], []
    for k in np.unique(n):
        which = np.where(n == k)[0]
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij')
        keep = i + j <= k
        u, v = i[keep] / k, j[keep] / k
        w = np.stack([1 - u - v, u, v], 1)                              # the weights of the three corners
        for part in np.array_split(which, max(1, len(which) * len(w) // 4_000_000)):
            p = np.einsum('pc,tcx->tpx', w, tri[part]).reshape(-1, 3).astype(np.float32)
            lab = np.repeat(label[part], len(w))
            q = np.floor(p / step).astype(np.int64)
            key = ((q[:, 0] + 8192) << 28 | (q[:, 1] + 8192) << 14 | (q[:, 2] + 8192)) << 20 | lab
            _, first = np.unique(key, return_index=True)
            pts.append(p[first]); own.append(lab[first])
    pts, own = np.concatenate(pts), np.concatenate(own)
    q = np.floor(pts / step).astype(np.int64)                           # once more over all: two triangles of a piece share cells along their edge
    key = ((q[:, 0] + 8192) << 28 | (q[:, 1] + 8192) << 14 | (q[:, 2] + 8192)) << 20 | own
    _, first = np.unique(key, return_index=True)
    return pts[first], own[first]


def pieces_of(tri, kind):
    """A label for each triangle: -1 the terrain and the colliders (the ground is asked of the height field; a collider is never drawn), else the piece of
    drawn triangles that share corners, from 1."""
    label = np.full(len(tri), -1)
    drawn = np.where((kind == SOLID) | (kind == OVERLAY) | (kind == ART))[0]
    corners = np.round(tri[drawn].reshape(-1, 3), 3)                    # to a millimetre
    _, vid = np.unique(corners, axis=0, return_inverse=True)
    vid = vid.reshape(-1, 3)
    n = len(drawn)
    rows = np.repeat(np.arange(n), 3)                                   # a graph of triangles and corners: a triangle is joined to its three corners
    graph = coo_matrix((np.ones(3 * n), (rows, n + vid.ravel())), shape=(n + vid.max() + 1,) * 2)
    label[drawn] = connected_components(graph, directed=False)[1][:n] + 1
    return label


def points_of(tri, piece, step, known):
    """The points of all pieces (`samples`), piece after piece: (points (m, 3), the piece of each, the name of each piece from piece 1). The name is a hash of the
    piece's triangles. `known` keeps the points by that name: most pieces are the same in every moment, and only a new one is sampled."""
    order = np.argsort(piece, kind='stable')
    first = np.searchsorted(piece[order], np.arange(1, piece.max() + 2))
    shape = tri[order]
    names = [hashlib.blake2b(shape[i:j].tobytes(), digest_size=16).digest() for i, j in zip(first[:-1], first[1:])]
    new = np.array([name not in known for name in names])
    if new.any():
        pts, own = samples(tri[new[piece - 1]], piece[new[piece - 1]], step)
        pts = pts[np.argsort(own, kind='stable')]                       # in a piece they stay in the order of their cells
        end = np.cumsum(np.bincount(own, minlength=len(names) + 1))
        known.update((names[k - 1], pts[end[k - 1]:end[k]]) for k in np.flatnonzero(new) + 1)
    each = [known[name] for name in names]
    return np.concatenate(each), np.repeat(np.arange(1, len(each) + 1), [len(p) for p in each]), names


def touching(pts, piece, names, rules, known):
    """The pairs of pieces that touch: {(a, b): the point of a where b is nearest}, a < b, of what `points_of` gives. Pieces that share a cell of the grid, in one
    of four grids a quarter of a cell apart (two points within a quarter of a cell share a cell in one of them), are measured point to point.
    `known` keeps that point, or None, by the names of the two pieces: a pair is measured in the first moment that has it."""
    cell, step = rules['cell'], rules['sample']
    first = np.searchsorted(piece, np.arange(piece.max() + 2))
    codes = []
    for g in range(4):
        q = np.floor((pts + g * cell / 4) / cell).astype(np.int64)
        q -= q.min(0)
        _, ny, nz = q.max(0) + 1
        both = np.sort(((q[:, 0] * ny + q[:, 1]) * nz + q[:, 2]) * len(first) + piece)      # the cell and the piece in one number: one sort puts the pieces of a cell side by side
        at, who = np.divmod(both[np.append(True, both[1:] != both[:-1])], len(first))
        for k in range(1, 12):                                                      # (a cell with more than twelve pieces is not met)
            same = at[:-k] == at[k:]
            if not same.any():
                break
            codes.append(who[:-k][same] << 32 | who[k:][same])
    cand = np.unique(np.concatenate(codes)) if codes else np.zeros(0, np.int64)
    a, b = cand >> 32, cand & 0xffffffff
    reach = rules['reach'] + step / 2
    least, most = (f.reduceat(pts, first[1:-1]).astype(float) for f in (np.minimum, np.maximum))      # the box of each piece, from piece 1
    low, high = np.maximum(least[a - 1], least[b - 1]) - reach, np.minimum(most[a - 1], most[b - 1]) + reach      # where the two boxes of a pair meet
    slab = np.floor(pts[:, 0] / step).astype(int)                       # rises along the points of a piece: `samples` gives them in the order of their cells, x first
    west, east = np.floor(low[:, 0] / step) - 1, np.floor(high[:, 0] / step) + 2      # one slab more on each side, so that no rounding loses a point

    def between(k, i):
        """The points of piece k where the boxes of pair i meet. WHY the slabs first: a long wall has 100 000 points and hundreds of neighbours."""
        start, end = first[k], first[k + 1]
        start, end = start + np.searchsorted(slab[start:end], (west[i], east[i]))
        p = pts[start:end]
        return p[((p >= low[i]) & (p <= high[i])).all(1)]

    def nearest(a, b, i):
        pa, pb = between(a, i), between(b, i)
        if not len(pa) or not len(pb):
            return None
        if len(pa) * len(pb) <= 4096:
            d = np.linalg.norm(pa[:, None] - pb[None], axis=2).min(1)
        else:
            d, _ = cKDTree(pb).query(pa, k=1, distance_upper_bound=reach)
        return pa[int(d.argmin())].astype(float) if d.min() <= reach else None

    out = {}
    for i, (a, b) in enumerate(zip(a.tolist(), b.tolist())):
        pair = names[a - 1], names[b - 1]
        if pair not in known:
            known[pair] = nearest(a, b, i)
        if known[pair] is not None:
            out[(a, b)] = known[pair]
    return out


def held(n, touch, roots):
    """For each of n pieces whether it is carried: it is a root, or touches a piece that is carried."""
    if not touch:
        ok = np.zeros(n, bool); ok[list(roots)] = True
        return ok
    a, b = np.array(list(touch)).T
    _, label = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)
    return np.isin(label, label[list(roots)])


class Town:
    """The town in one prop state as the audit sees it: the triangles, their pieces, what touches what and what is carried.
    `known`: the points of the pieces and the pairs measured for another moment of the same town, to be used again (points_of, touching)."""

    def __init__(self, town, sea, H, state, rules=RULES, known=None):
        known = known or dict(points={}, pairs={})
        self.rules = rules
        self.tri, self.role, self.kind = town_triangles(town, state)
        self.piece = pieces_of(self.tri, self.kind)
        seen = self.piece > 0
        self.pts, self.pt_piece, names = points_of(self.tri[seen], self.piece[seen], rules['sample'], known['points'])
        self.n = int(self.piece.max()) + 1
        self.touch = touching(self.pts, self.pt_piece, names, rules, known['pairs'])
        self.first = np.searchsorted(self.pt_piece, np.arange(self.n + 1))
        self.low = np.full(self.n, np.inf); np.minimum.at(self.low, self.pt_piece, self.pts[:, 2])
        land = self.tri[(self.kind == TERRAIN) & (self.tri[:, :, 2].max(1) > T.SEA_FLOOR + 0.1)]      # the bed of the sea is one plane under the whole island
        name = hashlib.blake2b(land.tobytes(), digest_size=16).digest()
        if name not in known['points']:
            known['points'][name] = samples(land, np.zeros(len(land), int), rules['sample'])[0] if len(land) else np.zeros((0, 3))
        self.terrain = known['points'][name]                             # points of the ground as it is drawn
        self.wet = self.low < sea + 0.05                                 # in the water: a boat, a pile
        x, y = self.pts[:, 0], self.pts[:, 1]
        on = np.zeros(len(self.pts), bool)
        land = (x > T.X0) & (x < T.X1) & (y > T.Y0) & (y < T.Y1)
        on[land] = self.pts[land, 2] - T.surface(H, x[land], y[land]) <= rules['reach']
        self.grounded = np.zeros(self.n, bool); self.grounded[self.pt_piece[on]] = True      # on the ground, or in it
        tri_order = np.argsort(self.piece, kind='stable')
        self.tri_order = tri_order
        self.tri_first = np.searchsorted(self.piece[tri_order], np.arange(self.n + 1))
        self.piece_role = np.array([''] + [self.role[tri_order[self.tri_first[k]]] for k in range(1, self.n)])
        thing = self.piece_role == 'thing'                               # the box of a thing is where an act is, drawn by its look or not at all: it carries, and is not asked
        self.held = held(self.n, self.touch, list(np.flatnonzero(self.wet | self.grounded | thing)))
        self.near = {}
        for (a, b), p in self.touch.items():
            self.near.setdefault(a, []).append((b, p)); self.near.setdefault(b, []).append((a, p))

    def points(self, k):
        return self.pts[self.first[k]:self.first[k + 1]]

    def groups(self, which):
        """The pieces of `which` (a list) gathered into groups that touch each other."""
        which = list(which); at = {k: i for i, k in enumerate(which)}
        pairs = [(at[a], at[b]) for (a, b) in self.touch if a in at and b in at]
        if not which:
            return []
        if pairs:
            a, b = np.array(pairs).T
            _, label = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(which),) * 2), directed=False)
        else:
            label = np.arange(len(which))
        out = {}
        for k, g in zip(which, label):
            out.setdefault(int(g), []).append(k)
        return list(out.values())

    def describe(self, group):
        """(x, y, z of the lowest point, the size across, the roles, the triangles) of a group of pieces."""
        p = np.concatenate([self.points(k) for k in group])
        low = p[p[:, 2].argmin()]
        roles = sorted({self.piece_role[k] for k in group})
        if any(self.kind[self.tri_order[self.tri_first[k]]] == ART for k in group):
            roles.append('(art)')                                         # drawn by the art, not by the generator
        tris = int(sum(self.tri_first[k + 1] - self.tri_first[k] for k in group))
        return float(low[0]), float(low[1]), float(low[2]), float(np.linalg.norm(p.max(0) - p.min(0))), roles, tris


def in_the_air(tw):
    """Rule `stands`, the first half: the groups of drawn pieces that nothing carries down to the ground or the water."""
    return [tw.describe(g) for g in tw.groups(np.flatnonzero(~tw.held[1:]) + 1)]


def on_a_roof(tw, blds, floors=()):
    """Rule `stands`, the second half: loose things over the footprint of a house at the height of its eave or higher: (house, x, y, z, size, roles, triangles).
    Not on a roof that the plan names as a floor (`floors`, the tags of the houses: lots.QUAY_ROW walk, a terrace with a parapet, and the sheds, the second street), and not the
    art's own timber of a house (the rafters of a ruin are the house)."""
    r = tw.rules
    loose = [k for k in range(1, tw.n) if tw.held[k] and tw.piece_role[k] in r['loose']]
    out = []
    for g in tw.groups(loose):
        x, y, z, size, roles, tris = tw.describe(g)
        if size > r['small'] or '(art)' in roles:
            continue
        for b in blds:
            if b.get('tag') not in floors and z >= b['eave'] - r['roof'] and b['poly'].buffer(-0.2).contains(Point(x, y)):
                out.append((b.get('tag') or b['kind'], x, y, z, size, roles, tris))
                break
    return out


def in_a_wall(tw, blds):
    """Rule `seen`: loose things that lie wholly in the mass of a house of the plan, `buried` m or more behind its walls and under its eave: (house, x, y, z, size, roles, triangles). A
    house of the plan (kind 'house') has no room inside, so nothing of such a thing is seen; the buildings with a room are of other kinds, and the shops of spec.TRADES stand open.
    The mass is that of the walls: `poly`, the ground a fill house takes, stands along its street, up to 16 degrees off them (lots.fill_house)."""
    r = tw.rules
    loose = [k for k in range(1, tw.n) if tw.piece_role[k] in r['loose']]
    out = []
    masses = [(b, Polygon(frame(b['c'], b['w'], b['d'], b['t'])).buffer(-r['buried'])) for b in blds if b['kind'] == 'house' and b.get('tag') not in spec.TRADES]
    for g in tw.groups(loose):
        x, y, z, size, roles, tris = tw.describe(g)
        if '(art)' in roles:                                              # the art's own timber is the house
            continue
        p = np.concatenate([tw.points(k) for k in g])
        for b, mass in masses:
            if p[:, 2].max() < b['eave'] and contains_xy(mass, p[:, 0], p[:, 1]).all():
                out.append((b.get('tag') or b['kind'], x, y, z, size, roles, tris))
                break
    return out


def over_a_floor(tri, role, rooms, rules=RULES['floor']):
    """Rule `floors`: the rooms (solids/rooms.py) with something of the building or the ground drawn over their floor: (room, the share of the floor it covers, how high it lies)."""
    out = []
    lo, hi = rules['over']
    built = tri[np.isin(role, rules['built'])]
    n = np.cross(built[:, 1] - built[:, 0], built[:, 2] - built[:, 0])
    flat = np.abs(n[:, 2]) > 0.3 * np.linalg.norm(n, axis=1)               # no wall
    built, n = built[flat], n[flat]
    for r in rooms:
        x, y = np.meshgrid(np.arange(r.x0 + rules['step'] / 2, r.x1, rules['step']), np.arange(r.y0 + rules['step'] / 2, r.y1, rules['step']))
        top = np.zeros(x.shape)
        least, most = built.min(axis=1), built.max(axis=1)
        near = (most[:, 0] > r.x0) & (least[:, 0] < r.x1) & (most[:, 1] > r.y0) & (least[:, 1] < r.y1) & (most[:, 2] > r.floor + lo) & (least[:, 2] < r.floor + hi)
        for t, m in zip(built[near], n[near]):
            side = [(q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]) for p, q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))]
            z = t[0, 2] - ((x - t[0, 0]) * m[0] + (y - t[0, 1]) * m[1]) / m[2] - r.floor
            over = ((np.min(side, axis=0) >= 0) | (np.max(side, axis=0) <= 0)) & (z > lo) & (z < hi)
            top = np.where(over, np.maximum(top, z), top)
        if (top > 0).mean() > rules['share']:
            out.append((r.name, float((top > 0).mean()), float(top.max())))
    return out


def hung_lines(tw, ways):
    """Rule `hangs`: every line with (x, y, z of its middle, its length, the ends that nothing holds, its lowest height over a way under it or None)."""
    r = tw.rules['line']
    light = [k for k in range(1, tw.n) if tw.piece_role[k] in tw.rules['light']]
    out = []
    for g in tw.groups(light):
        p = np.concatenate([tw.points(k) for k in g]).astype(float)
        if len(p) < 3:
            continue
        c = p.mean(0)
        _, _s, vt = np.linalg.svd(p[:: max(1, len(p) // 4000)] - c, full_matrices=False)
        along = (p - c) @ vt[0]
        length = float(along.max() - along.min())
        across = float(np.abs((p - c) @ vt[1]).max() * 2)
        if length < r['long'] or length < r['thin'] * max(across, 0.05) or abs(vt[0][2]) > 0.5 or all(tw.grounded[k] for k in g):
            continue                                                       # (short, wide, upright, or lying on the ground: a rail of the slip)
        mine = set(g)
        ends = {-1: False, 1: False}
        for k in g:
            for other, at in tw.near.get(k, ()):
                if other in mine or not tw.held[other]:
                    continue
                a = float((at - c) @ vt[0])
                for side in (-1, 1):
                    if side * a >= side * (along.max() if side > 0 else along.min()) - r['end']:
                        ends[side] = True
        free = [tuple(np.round(c + vt[0] * (along.max() if side > 0 else along.min()), 1)) for side in (-1, 1) if not ends[side]]
        head = None
        for w in ways:
            if any(tw.grounded[k] for k in g):          # (a rail on posts stands beside the way: only what hangs is asked for the heads)
                continue
            d = np.hypot(p[:, None, 0] - w['p'][None, :, 0], p[:, None, 1] - w['p'][None, :, 1]) if len(p) * len(w['p']) < 4e6 else None
            if d is None:
                continue
            i = d.argmin(1)
            over = d[np.arange(len(p)), i] < w['w'] / 2
            dz = p[over, 2] - w['z'][i[over]]
            dz = dz[(dz > 0.5) & (dz < 6.0)]                               # (the line itself, not what stands on the way)
            if len(dz):
                head = min(head, float(dz.min())) if head is not None else float(dz.min())
        out.append((float(c[0]), float(c[1]), float(c[2]), length, free, head))
    return out


def low_over_ways(tw, ways):
    """Rule `view`: what hangs lower over a way than the camera that follows a body: (x, y, z of its lowest point over the way, its height over it, the size, the roles)."""
    lo, hi = tw.rules['view']
    p = tw.pts
    height = np.full(len(p), np.inf)                                       # of each drawn point over the way under it
    order = np.argsort(p[:, 0])                                            # from west to east: a way asks only the points between its two ends, not all of the town
    x, y = p[order, :2].astype(float).T
    for w in ways:
        line, z = np.asarray(w['p'], float), np.asarray(w['z'], float)
        (x0, y0), (x1, y1) = line.min(0) - w['w'], line.max(0) + w['w']
        ends = slice(np.searchsorted(x, x0, 'right'), np.searchsorted(x, x1, 'left'))
        near = order[ends][(y[ends] > y0) & (y[ends] < y1)]
        d, i = cKDTree(line).query(p[near, :2], distance_upper_bound=w['w'])      # farther than that is asked no more: it is not over the way
        over = d < w['w'] / 2
        dz = p[near[over], 2] - z[i[over]]
        dz[dz < 0.0] = np.inf                                              # under the way: another floor
        height[near[over]] = np.minimum(height[near[over]], dz)
    least = np.full(tw.n, np.inf); np.minimum.at(least, tw.pt_piece, height)
    hang = [k for k in range(1, tw.n) if lo < least[k] < hi and not tw.grounded[k]]
    standing = {k for k in range(1, tw.n) if least[k] <= lo}               # a stall, a post: what stands on the way is walked round
    out = []
    for g in tw.groups(hang):
        if any(other in standing for k in g for other, _at in tw.near.get(k, ())):
            continue
        x, y, z, size, roles, _tris = tw.describe(g)
        out.append((x, y, z, float(min(least[k] for k in g)), size, roles))
    return out


def flights(t, blds, plan):
    """Rule `steps`: for every flight of the plan (edges.plan_stairs_walls) what breaks the rule, as (way, treads, length, rise, findings). It measures the treads that are
    drawn (flights.laid)."""
    from .parts import blocks, flights as stairs
    r = RULES
    out = []
    for item in plan:
        if item[0] != 'flight':
            continue
        _, wid, p, z, width, clip, _houses = item
        tr = stairs.laid(plan, item, lambda x, y: T.surface(t['Hc'], x, y))
        a0, b0, a1, b1 = (np.array([getattr(x, k) for x in tr]) for k in ('a0', 'b0', 'a1', 'b1'))
        top = np.array([x.top for x in tr])
        mid = np.linalg.norm((a1 + b1) / 2 - (a0 + b0) / 2, axis=1)           # the going on the line, and at the two sides
        side = np.minimum(np.linalg.norm(a1 - a0, axis=1), np.linalg.norm(b1 - b0, axis=1))
        risers = np.diff(top)
        steps = mid[mid < r['landing']]                                       # (a tread longer than that is a landing)
        found = []
        if len(steps) and not (r['going'][0] <= steps.min() and steps.max() <= r['going'][1]):
            found.append('goings %.2f to %.2f m' % (steps.min(), steps.max()))
        if side.min() < r['inner']:
            found.append('%d treads narrower than %.2f m at a side (the least %.2f)' % (int((side < r['inner']).sum()), r['inner'], side.min()))
        if len(risers) and (risers.max() - risers.min() > r['even'] or not r['riser'][0] <= np.median(risers) <= r['riser'][1]):
            found.append('risers %.2f to %.2f m (median %.2f)' % (risers.min(), risers.max(), np.median(risers)))
        plain = blocks.flight_treads(p, z, width, lambda x, y: T.surface(t['Hc'], x, y), clip)
        wide = np.array([np.linalg.norm(x[0] - x[1]) for x in plain])         # (before they are drawn out to the walls: on a bend an edge is a slant between two walls, longer than the way is wide)
        step = np.diff(wide)[np.abs(np.diff(wide)) > 0.02]                    # the sides are lines: a flight narrows and widens, it does not zigzag
        if (np.diff(np.sign(step)) != 0).sum() > r['waist']:
            found.append('the width zigzags (%.1f to %.1f m, %d turns)' % (wide.min(), wide.max(), (np.diff(np.sign(step)) != 0).sum()))
        c = (a0 + b0 + a1 + b1) / 4
        inside = sum(bool(contains_xy(b['poly'], *(c[k] + (q[k] - c[k]) * 0.95))) for k in range(len(tr)) for q in (a0, b0, a1, b1)
                     for b in blds if b['eave'] > top[k] + 0.05)             # (a stair over a roof is on the house, not in it)
        if inside:
            found.append('%d corners of treads reach into a house' % inside)
        out.append((wid, len(tr), float(sum(mid)), float(top[-1] - top[0] + risers.mean() if len(risers) else 0.0), found))
    return out


def named(x, y, finds, reach=3.0):
    """The find nearest to (x, y) within `reach`, as 'id (district)', or the district of the nearest find."""
    best = min(finds, key=lambda f: math.hypot(f.xy[0] - x, f.xy[1] - y))
    d = math.hypot(best.xy[0] - x, best.xy[1] - y)
    return ('%s, %s' % (best.id, best.district)) if d <= reach else best.district


def findings(town, t, blds, plan, sea):
    """The findings of the eight rules, as lines of text, and their number by kind (GATE). The rules `stands`, `borne`, `footed`, `seen` and `hangs` are
    asked of each moment that is played on its own (checks.MOMENTS): a prop of one moment does not carry a prop of another. A finding of several
    moments is told once, with the moments it is found in."""
    out, count = [], dict(air=0, borne=0, foot=0, roof=0, wall=0, line=0, steps=0, floor=0, light=0, view=0)
    found = {}                                                             # (kind, line) -> the moments it is found in
    known = dict(points={}, pairs={})                                      # what the moments have in common is sampled and measured once
    for moment, state in MOMENTS:
        tw = Town(town, sea, t['Hc'], state, known=known)
        ls = hung_lines(tw, t["ways"])
        out.append('the town %s: %d pieces, %d pairs that touch, %d lines' % (moment, tw.n, len(tw.touch), len(ls)))
        for x, y, z, size, roles, tris in sorted(in_the_air(tw), key=lambda g: -g[3]):
            g = float(T.height_at(t['Hc'], x, y)) if T.X0 < x < T.X1 and T.Y0 < y < T.Y1 else float('nan')
            found.setdefault(('air', '    %7.1f %7.1f %6.1f  %4.1f m over the ground, %4.1f m across, %4d triangles of %s  (%s)' % (
                x, y, z, z - g, size, tris, '+'.join(roles), named(x, y, t['finds']))), []).append(moment)
        for area, reach, x, y, z, over, roles in borne.unborne(tw, t['Hc'], sea):
            found.setdefault(('borne', '    %7.1f %7.1f %6.1f  %4.1f m2 reach out %.1f m, %4.1f m over the ground, of %s  (%s)' % (
                x, y, z, area, reach, over, '+'.join(roles), named(x, y, t['finds']))), []).append(moment)
        for share, x, y, z, over, role in borne.unfooted(tw, t['Hc']):
            found.setdefault(('foot', '    %7.1f %7.1f %6.1f  %3d%% of its foot open, %4.1f m over the ground, of %s  (%s)' % (
                x, y, z, round(100 * share), over, role, named(x, y, t['finds']))), []).append(moment)
        for house, x, y, z, size, roles, tris in sorted(on_a_roof(tw, blds, {b.get('tag') for b in blds if b.get('walk') or b['kind'] == 'shed'})):
            found.setdefault(('roof', '    %7.1f %7.1f %6.1f  on %s, %4.1f m across, %4d triangles of %s  (%s)' % (
                x, y, z, house, size, tris, '+'.join(roles), named(x, y, t['finds']))), []).append(moment)
        for house, x, y, z, size, roles, tris in sorted(in_a_wall(tw, blds)):
            found.setdefault(('wall', '    %7.1f %7.1f %6.1f  in %s, %4.1f m across, %4d triangles of %s  (%s)' % (
                x, y, z, house, size, tris, '+'.join(roles), named(x, y, t['finds']))), []).append(moment)
        for x, y, z, length, free, head in ls:
            if free or (head is not None and head < tw.rules['line']['head']):
                found.setdefault(('line', '    %7.1f %7.1f %6.1f  %4.1f m long%s%s  (%s)' % (
                    x, y, z, length, ', free at ' + ' and '.join(str(tuple(float(v) for v in f)) for f in free) if free else '',
                    ', %.2f m over a way' % head if head is not None and head < tw.rules['line']['head'] else '', named(x, y, t['finds']))), []).append(moment)
        for x, y, z, high, size, roles in sorted(low_over_ways(tw, t["ways"])):
            found.setdefault(('view', '    %7.1f %7.1f %6.1f  %4.2f m over a way, %4.1f m across, of %s  (%s)' % (x, y, z, high, size, '+'.join(roles), named(x, y, t['finds']))), []).append(moment)
        for name, share, high in over_a_floor(tw.tri, tw.role, entered_rooms()):
            found.setdefault(('floor', '    %-13s %3d%% of its floor, up to %.2f m over it' % (name, round(100 * share), high)), []).append(moment)
        for x, y, z, ways in sight.unlit_junctions(t, drawn.Faces(tw.tri[tw.kind != COLLIDER])) if state == dlt.STORM else ():
            found.setdefault(('light', '    %7.1f %7.1f %6.1f  %s' % (x, y, z, ' + '.join(ways))), []).append(moment)
    for kind, title in (('air', 'stands: %d groups of pieces in the air'), ('borne', 'borne: %d places where something heavy reaches out over nothing'), ('foot', 'footed: %d posts whose foot hangs'),
                        ('roof', 'stands: %d loose things on a roof'),
                        ('wall', 'seen: %d loose things inside a wall'),
                        ('line', 'hangs: %d lines with a free end or under a head'),
                        ('view', 'view: %d things hang over a way under the eye that follows a body'),
                        ('floor', 'floors: %d rooms with a layer over their floor'),
                        ('light', 'led: %d meetings of ways with no light ahead')):
        lines = [(line, moments) for (k, line), moments in found.items() if k == kind]
        count[kind] = len(lines)
        out.append('  ' + title % len(lines))
        out.extend('%s  [%s]' % (line, ', '.join(moments)) for line, moments in lines)
    fl = flights(t, blds, plan)
    bad = [f for f in fl if f[4]]
    out.append('steps: %d flights, %d that break the rule' % (len(fl), len(bad)))
    for wid, n, length, rise, found in bad:
        out.append('    %-16s %3d treads, %5.1f m long, %5.1f m up: %s' % (wid, n, length, rise, '; '.join(found)))
    count['steps'] = len(bad)
    return out, count
