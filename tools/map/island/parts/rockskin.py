"""The rock of the island (docs/DESIGN.md 7.13): one closed skin of rock over the steep ground, cut in large planes. The plan's surface stays behind it, so a
gap can never show a hole.

    rock_blocks  the blocks of every bed: convex bodies, each a set of planes
    field    how far each point of a lattice lies from the nearest block (under 0 inside), and which block that is
    skin     the surface of all blocks together as triangles, with sharp edges
    sky_seen     how much of the sky each corner sees
    Clearance   how far a point lies from what the rock keeps off, by its height
    rock_of  all of it (Rock), as the town draws it

A cliff is built in the order a sculptor works: a few thick beds first, which run through the whole face and give it its long level lines; then each bed is
broken into blocks along its line of height, the joints of one bed never over those of the next; then each block loses its edges. A block's front stands
in front of every point of the ground it covers and leans back less than the ground does, so what is left between two beds is a ledge.

The blocks are not drawn one by one. Their union is a field of distances, and dual contouring takes its surface: in each cell of the lattice that the surface
crosses one point is put where the planes that cross there meet (the least squares of their distances). Marching cubes would put points on the edges
of the cells alone and cut every edge of the rock off. The numbers are land.ROCKSKIN.
"""
from typing import NamedTuple

import numpy as np
import shapely
from shapely import contains_xy
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates, maximum, minimum
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import LineString
from skimage.measure import find_contours

from .. import land as L, spec, terrain as T
from .beds import at_grid, wave


def bed_feet(rng):
    """The feet of the beds, rising, each bed thin or thick by chance: beds of one size read as ruled."""
    c = L.ROCKSKIN
    n = int((c['span'][1] - c['span'][0]) / c['thin'][0]) + 1
    size = np.where(rng.random(n) < c['thin_share'], rng.uniform(*c['thin'], n), rng.uniform(*c['bed'], n))
    at = c['span'][0] + np.concatenate([[0.0], np.cumsum(size)])
    return at[at < c['span'][1]]


def pieces(line, rng, thick, room):
    """A line cut into blocks: pairs of distances along it, each block as long as chance gives for a bed this thick; the last short rest joins its neighbour."""
    lo, hi = np.array(L.ROCKSKIN['long']) * (0.6 + 0.4 * thick / L.ROCKSKIN['bed'][1])
    at = [0.0]
    while at[-1] < line.length:
        at.append(at[-1] + rng.uniform(lo, hi))
    if len(at) > 2 and line.length - at[-2] < 0.5 * lo:
        at.pop(-2)
    at[-1] = line.length
    out = []
    for a, b in zip(at[:-1], at[1:]):                          # beside a way a long block is two
        near = room(np.array([line.interpolate(s).coords[0] for s in np.linspace(a, b, 5)])).min() < L.ROCKSKIN['near']
        half = a + (b - a) * rng.uniform(0.4, 0.6)
        out += [(a, half), (half, b)] if near and b - a > L.ROCKSKIN['near_long'] else [(a, b)]
    return out


def kept_front(far, along):
    """(d, b): the straight front d + b s that lies as far out as it may while it passes none of the points (along, far); its slope b within ROCKSKIN `swing`."""
    slopes = np.linspace(-1.0, 1.0, 21) * L.ROCKSKIN['swing']
    d = (far[None, :] - slopes[:, None] * along[None, :]).min(1)
    k = np.argmax(d - 1e-3 * np.abs(slopes))
    return d[k], slopes[k]


def rock_blocks(t, wanted, room):
    """The blocks: a dict of `planes` (list of (k, 4): n x - d, under 0 inside), `box` (n, 2, 3), `bed`, `var` (their shares of chance). `wanted`: a mask of the points of
    the grid where rock may stand. `room`: as in field(). A block near a way or a house turns and steps back until its own flat front is clear of it: cut off there by the
    field alone, the rock was a smooth wall that followed every bend of the way."""
    c = L.ROCKSKIN
    rng = np.random.default_rng(c['seed'])
    H = t['Hc']
    Hb = gaussian_filter(H, c['blur'] / T.RES)
    gy, gx = np.gradient(Hb, T.RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    lift = L.CLIFF['dip'] * T.GX + wave()                      # the beds dip and bend: the level of a point is its height and this
    steep = wanted & (slope > c['steep'])
    lab, n = label(steep)                                      # a low step in a bank is no cliff: a few blocks alone there are rubble
    ids = np.arange(1, n + 1)
    tall = np.asarray(maximum(H, lab, ids)) - np.asarray(minimum(H, lab, ids)) > c['drop'] if n else np.zeros(0, bool)
    steep &= np.isin(lab, ids[tall])
    push = gaussian_filter(rng.standard_normal(H.shape), c['bay'] / T.RES)
    push *= c['push'] / push.std()                             # bays and buttresses that all beds share
    feet = bed_feet(rng)
    planes, boxes, bed, var = [], [], [], []
    for k, (foot, top) in enumerate(zip(feet[:-1], feet[1:])):
        thick = top - foot
        for rc in find_contours(Hb + lift, foot + 0.15 * thick):
            if len(rc) < 4:
                continue
            line = LineString(np.stack([T.X0 + rc[:, 1] * T.RES, T.Y0 + rc[:, 0] * T.RES], 1))
            for a, b in pieces(line, rng, thick, lambda p: room(p, top - at_grid(lift, p[:, 0], p[:, 1]))):
                chance = rng.random(8)
                turn, lean, tilt = rng.normal(0.0, np.radians(c['true']), 3)
                q = np.array([line.interpolate(s).coords[0] for s in np.linspace(a, b, 9)])
                mid = q[4]
                at = lambda f, p: at_grid(f, np.atleast_2d(p)[:, 0], np.atleast_2d(p)[:, 1])
                if at(steep.astype(float), q).mean() < 0.55 or b - a < 0.8:
                    continue
                out = -np.array([at(gx, q).mean(), at(gy, q).mean()])
                out /= max(np.linalg.norm(out), 1e-9)
                side = np.array([-out[1], out[0]])
                chord = q[-1] - q[0]
                if np.linalg.norm(chord) > 0.6 * (b - a):      # the front runs along the chord; where the line bends back it looks down the slope
                    chord /= np.linalg.norm(chord)
                    side = chord * np.sign(chord @ side)
                    out = np.array([side[1], -side[0]])
                co, si = np.cos(turn), np.sin(turn)
                out, side = out * co + side * si, side * co - out * si
                grown = 0.5 * np.ptp((q - mid) @ side)
                reach = ((q - mid) @ out).max() + c['proud'] + at(push, mid)[0] + rng.uniform(*c['offset'])
                along = np.linspace(-grown, grown, 7)
                z0 = foot - at(lift, mid)[0]
                z1 = z0 + thick
                # the line is of the smoothed ground: at the foot of a sheer face it lies inside the hill, so the front goes at least to where the ground itself is as low
                ahead = np.arange(0.0, c['sheer'], 0.1)
                high = at(H, (mid + side * np.array([-0.5, 0.0, 0.5])[:, None, None] * grown + out * ahead[None, :, None]).reshape(-1, 2)).reshape(3, -1) > z0 + 0.15 * thick
                reach = max(reach, np.median(np.logical_and.accumulate(high, axis=1).sum(1)) * 0.1 + c['proud'])
                deeps = np.arange(-2.4, reach + 0.15, 0.15)
                free = room((mid + side * along[:, None, None] + out * deeps[None, :, None]).reshape(-1, 2), z1).reshape(len(along), -1) > 0.02
                begun = np.logical_or.accumulate(free, axis=1)                             # (behind it, over the rock, there may be a way too)
                stop = begun & ~free
                far = np.where(stop.any(1), deeps[stop.argmax(1)] - 0.15, np.where(begun.any(1), reach + 0.15, -9.0))
                if (far < reach).any():
                    fits = far > -1.2                                                      # (where it would have to go deeper the field cuts its end off)
                    if fits.sum() < 3:
                        continue
                    d, b1 = kept_front(np.minimum(far, reach + 0.15)[fits], along[fits])
                    reach = min(reach, d) - rng.uniform(*c['recess'])
                    swing = np.arctan(b1)
                    out, side = out * np.cos(swing) - side * np.sin(swing), side * np.cos(swing) + out * np.sin(swing)
                back = np.radians(np.clip(90.0 - at(slope, q).mean(), 0.0, 45.0)) * c['lean'] + lean * 0.6
                n = np.array([*(out * np.cos(back)), np.sin(back)])
                deep = mid - out * np.array([[0.4], [1.0], [1.8], [2.6]])
                crest = at(H, np.concatenate([deep, deep + side * (b - a) * 0.35, deep - side * (b - a) * 0.35])).max() + 0.08
                z1 = min(z1 + 0.1, crest)
                if z1 - z0 < 0.35:
                    continue
                foot3 = np.array([*mid, z0])
                front = foot3 + np.array([*(out * reach), 0.0])
                s3, up = np.array([*side, 0.0]), np.array([0.0, 0.0, 1.0])
                P = [np.r_[n, n @ front]]
                cap = up + np.array([*(out * (0.10 + 0.5 * tilt)), 0.0]) + s3 * tilt * 0.5
                cap /= np.linalg.norm(cap)
                P.append(np.r_[cap, cap @ np.array([*(mid + out * reach * 0.5), z1])])
                ahead = mid + out * np.array([[0.7], [1.4]])
                lowest = not (at(steep.astype(float), ahead) > 0.5).all()                  # no bed stands before it: it goes down into the soil
                lap = c['foot'] if lowest else c['lap']
                P.append(np.r_[-up, -(z0 - lap)])
                for sign, r in ((1.0, chance[0]), (-1.0, chance[1])):                      # its two ends, out of square, past the joint so that neighbours run into each other
                    e = s3 * sign + np.array([*(out * (r - 0.35) * 0.6), 0.0]) + up * (r - 0.5) * 0.2
                    e /= np.linalg.norm(e)
                    P.append(np.r_[e, e @ (front + s3 * sign * (grown + 0.25))])
                    m = n + e * (0.5 + r)                                                  # and the corner before it cut off
                    m /= np.linalg.norm(m)
                    P.append(np.r_[m, m @ (front + s3 * sign * (grown + 0.25) + up * thick * 0.5) - c['corner'] * (0.4 + r) * min(1.0, 0.5 * grown)])
                m = n + up * (0.7 + chance[2])                                             # the worn upper edge
                m /= np.linalg.norm(m)
                edge = front - n * 0.0 + up * (z1 - z0) - np.array([*(out * np.tan(back) * (z1 - z0)), 0.0])
                P.append(np.r_[m, m @ edge - c['worn'] * (0.3 + chance[3] ** 2 * 1.6)])
                if not lowest:
                    m = n - up * (0.5 + 0.6 * chance[4])                                   # and the lower one, under which the shade lies
                    m /= np.linalg.norm(m)
                    P.append(np.r_[m, m @ front - c['under'] * chance[5]])
                for _cut in range(rng.integers(*c['cuts']) if thick > c['thin'][1] else 0):                                 # large cuts across the front, in all directions: a few planes in place of one
                    m = n + s3 * rng.choice([-1.0, 1.0]) * rng.uniform(0.2, 0.55) + up * rng.uniform(-0.08, 0.16)
                    m /= np.linalg.norm(m)
                    P.append(np.r_[m, m @ (front + up * thick * rng.uniform(0.3, 0.7) + s3 * grown * rng.uniform(-0.6, 0.6)) + rng.uniform(-0.10, 0.10)])
                if thick > c['thin'][1] and room(q, z1).min() < c['near'] and z1 - z0 > 1.2:   # beside the walker one front of a thick bed is a blank wall: its upper part stands back, a ledge between
                    step = z0 + (z1 - z0) * (0.4 + 0.25 * chance[6])
                    inset = rng.uniform(*c['step'])
                    m = n + up * 0.9                                                       # (the worn edge of the ledge)
                    m /= np.linalg.norm(m)
                    lip = front + up * (step - z0) - np.array([*(out * np.tan(back) * (step - z0)), 0.0])
                    lower = np.array(P + [np.r_[cap, cap @ np.array([*(mid + out * reach * 0.5), step])], np.r_[m, m @ lip - c['worn'] * 0.5]])
                    upper = np.array(P)
                    upper[:, 3] -= upper[:, :3] @ np.array([*(out * inset), 0.0])             # the whole block moved back
                    both = (lower, upper)
                else:
                    both = (np.array(P),)
                r = grown + 0.9
                lo = np.minimum(mid - out * 3.2 - np.abs(side) * r, mid + out * (reach + 0.5) - np.abs(side) * r)
                hi = np.maximum(mid - out * 3.2 + np.abs(side) * r, mid + out * (reach + 0.5) + np.abs(side) * r)
                for body in both:
                    planes.append(np.vstack([body, np.r_[-out, 0.0, -out @ (mid - out * 2.8)]]))            # its back, deep in the ground
                    boxes.append([[*lo, z0 - lap - 0.3], [*hi, z1 + 0.8]])
                    bed.append(k)
                    var.append(chance[7])
    return dict(planes=planes, box=np.array(boxes), bed=np.array(bed), var=np.array(var))


def field(bl, room):
    """(F, own, origin): F [i, j, k] the distance of the points of a lattice of ROCKSKIN `cell` m from the blocks, own the number of the nearest. `room`: a Clearance; the
    rock is cut off where it is under 0."""
    h = L.ROCKSKIN['cell']
    lo = np.floor(bl['box'][:, 0].min(0) / h).astype(int) - 2
    hi = np.ceil(bl['box'][:, 1].max(0) / h).astype(int) + 3
    F = np.full(hi - lo, 9.0, np.float32)
    own = np.zeros(hi - lo, np.int32)
    for i, P in enumerate(bl['planes']):
        a = np.floor(bl['box'][i, 0] / h).astype(int) - lo
        b = np.ceil(bl['box'][i, 1] / h).astype(int) - lo + 1
        x, y, z = (np.arange(a[d], b[d]) + lo[d] for d in range(3))
        f = np.full((len(x), len(y), len(z)), -9.0, np.float32)
        for nx, ny, nz, d in P:
            np.maximum(f, (nx * h * x)[:, None, None] + (ny * h * y)[None, :, None] + (nz * h * z)[None, None, :] - d, out=f)
        S = np.s_[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
        near = f < F[S]
        F[S][near] = f[near]
        own[S][near] = i
    x, y = np.meshgrid((np.arange(F.shape[0]) + lo[0]) * h, (np.arange(F.shape[1]) + lo[1]) * h, indexing='ij')
    p = np.stack([x.ravel(), y.ravel()], 1)
    for k in range(F.shape[2]):
        np.maximum(F[:, :, k], -room(p, (k + lo[2]) * h).reshape(x.shape), out=F[:, :, k])
    return F, own, lo


def at_blocks(table, count, who, p):
    """(value, normal) of the block `who` (n,) at the points p (n, 3): the plane that decides there."""
    P = table[who]                                             # (n, k, 4)
    v = np.einsum('nkd,nd->nk', P[..., :3], p) - P[..., 3]
    v[np.arange(P.shape[1])[None, :] >= count[who][:, None]] = -np.inf
    k = v.argmax(1)
    r = np.arange(len(p))
    return v[r, k], P[r, k, :3]


def merged(key, v, idx, points, normals, h, lo):
    """(points, the number of the point of each crossing) with fewer points where the rock is flat: the cells of a cube of 2, then 4, then 8 cells a side share one point if it lies
    within ROCKSKIN `flat` m of every plane that crosses the cube. An edge or a corner of the rock keeps its points, since no other point fits its planes."""
    group = np.arange(len(key))                                # the point that each cell uses now
    whole = np.ones(len(key), bool)
    for size in (2, 4, 8):
        cube, of = np.unique((key + lo) // size, axis=0, return_inverse=True)
        of = of.reshape(-1)
        n = len(cube)
        ok = np.bincount(of, ~whole, n) == 0
        at = of[idx]
        total = np.bincount(at, minlength=n)[:, None]
        mass = np.stack([np.bincount(at, points[:, d], n) for d in range(3)], 1) / total
        dist = (normals * (points - mass[at])).sum(1)
        A = np.zeros((n, 3, 3)); r = np.zeros((n, 3))
        for i in range(3):
            r[:, i] = np.bincount(at, normals[:, i] * dist, n)
            for j in range(3):
                A[:, i, j] = np.bincount(at, normals[:, i] * normals[:, j], n)
        w = mass + np.linalg.solve(A + np.eye(3) * 0.03, r[..., None])[..., 0]
        off = np.zeros(n)
        np.maximum.at(off, at, np.abs((normals * (points - w[at])).sum(1)))
        low = cube * size * h
        ok &= (off < L.ROCKSKIN['flat']) & ((w > low - 0.05 * h) & (w < low + (size + 0.05) * h)).all(1)
        whole = ok[of]
        base = len(v)
        v = np.concatenate([v, w])
        group = np.where(whole, base + of, group)
    return v, group[idx]


def skin(bl, F, own, lo, room):
    """(triangles (n, 3, 3), the block of each): the surface where F is 0, by dual contouring."""
    h = L.ROCKSKIN['cell']
    count = np.array([len(P) for P in bl['planes']])
    table = np.zeros((len(count), count.max(), 4))
    for i, P in enumerate(bl['planes']):
        table[i, :len(P)] = P

    def value(who, p):
        va, na = at_blocks(table, count, who[:, 0], p)
        vb, nb = at_blocks(table, count, who[:, 1], p)
        v, n = np.where(va <= vb, va, vb), np.where((va <= vb)[:, None], na, nb)
        w = -room(p[:, :2], p[:, 2])
        cut = w > v
        if cut.any():
            q, z = p[cut, :2], p[cut, 2]
            g = -np.stack([room(q + [0.1, 0], z) - room(q - [0.1, 0], z), room(q + [0, 0.1], z) - room(q - [0, 0.1], z), room(q, z + 0.1) - room(q, z - 0.1)], 1)
            n = n.copy()
            n[cut] = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        return np.maximum(v, w), n, np.where(va <= vb, who[:, 0], who[:, 1])
    inside = F < 0
    cells, points, normals, quads, whose = [], [], [], [], []
    base = 0
    around = {0: [(0, 0, 0), (0, -1, 0), (0, -1, -1), (0, 0, -1)], 1: [(0, 0, 0), (0, 0, -1), (-1, 0, -1), (-1, 0, 0)], 2: [(0, 0, 0), (-1, 0, 0), (-1, -1, 0), (0, -1, 0)]}
    for axis in range(3):
        s0 = [slice(None)] * 3; s1 = [slice(None)] * 3
        s0[axis], s1[axis] = slice(None, -1), slice(1, None)
        e = np.argwhere(inside[tuple(s0)] != inside[tuple(s1)])
        step = np.eye(3, dtype=int)[axis]
        ina = inside[tuple(e.T)]
        a, b = (e + lo) * h, (e + step + lo) * h
        p_in, p_out = np.where(ina[:, None], a, b), np.where(ina[:, None], b, a)
        who = np.stack([own[tuple(e.T)], own[tuple((e + step).T)]], 1)
        for _ in range(8):                                     # where the edge meets the surface: halved until it is found
            m = 0.5 * (p_in + p_out)
            neg = value(who, m)[0] < 0
            p_in, p_out = np.where(neg[:, None], m, p_in), np.where(neg[:, None], p_out, m)
        p = 0.5 * (p_in + p_out)
        _v, n, w = value(who, p)
        ring = np.stack([e + np.array(o) for o in around[axis]], 1)              # the four cells round the edge
        ring = np.where(ina[:, None, None], ring, ring[:, ::-1])
        cells.append(ring.reshape(-1, 3)); points.append(np.repeat(p, 4, 0)); normals.append(np.repeat(n, 4, 0)); whose.append(w)
        quads.append(np.arange(base, base + 4 * len(e)).reshape(-1, 4))
        base += 4 * len(e)
    cells, points, normals = map(np.concatenate, (cells, points, normals))
    key, idx = np.unique(cells, axis=0, return_inverse=True)
    idx = idx.reshape(-1)
    n_cells = len(key)
    total = np.bincount(idx, minlength=n_cells)[:, None]
    mass = np.stack([np.bincount(idx, points[:, d], n_cells) for d in range(3)], 1) / total
    A = np.zeros((n_cells, 3, 3)); r = np.zeros((n_cells, 3))
    dist = (normals * (points - mass[idx])).sum(1)
    for i in range(3):
        r[:, i] = np.bincount(idx, normals[:, i] * dist, n_cells)
        for j in range(3):
            A[:, i, j] = np.bincount(idx, normals[:, i] * normals[:, j], n_cells)
    A += np.eye(3) * 0.03                                      # weak pull to the mean point: a flat cell has no single answer
    v = mass + np.linalg.solve(A, r[..., None])[..., 0]
    low = (key + lo) * h
    v = np.clip(v, low - 0.05 * h, low + 1.05 * h)
    v, idx = merged(key, v, idx, points, normals, h, lo)
    q = idx[np.concatenate(quads)]
    whose = np.concatenate(whose)
    P = v[q]

    def bend(a, b, c, d):                                      # how far the two halves of a quad face apart
        n1, n2 = np.cross(P[:, b] - P[:, a], P[:, c] - P[:, a]), np.cross(P[:, c] - P[:, a], P[:, d] - P[:, a])
        return (n1 * n2).sum(1) / np.maximum(np.linalg.norm(n1, axis=1) * np.linalg.norm(n2, axis=1), 1e-12)
    one = bend(0, 1, 2, 3) >= bend(1, 2, 3, 0)
    t1 = np.where(one[:, None], q[:, [0, 1, 2]], q[:, [1, 2, 3]])
    t2 = np.where(one[:, None], q[:, [0, 2, 3]], q[:, [1, 3, 0]])
    tri = np.concatenate([t1, t2]); whose = np.concatenate([whose, whose])
    tris = v[tri]
    ok = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1) > 1e-6
    return tris[ok], whose[ok]


def whole_pieces(tris, least):
    """A mask of the triangles (n, 3, 3) that hang together in a piece of at least `least` m2."""
    points, at = np.unique(np.round(tris.reshape(-1, 3), 3), axis=0, return_inverse=True)
    at = at.reshape(-1, 3)
    joined = coo_matrix((np.ones(2 * len(at)), (np.r_[at[:, 0], at[:, 1]], np.r_[at[:, 1], at[:, 2]])), (len(points), len(points)))
    piece = connected_components(joined, directed=False)[1][at[:, 0]]
    area = 0.5 * np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
    return np.bincount(piece, area)[piece] >= least


def sky_seen(F, lo, H, p, n):
    """How much of the sky the points p (m, 3) see, 0 .. 1: steps are taken out along the normal n (land.CONTACT); what the nearest rock or ground takes of the length of a step is lost."""
    from scipy.ndimage import map_coordinates
    c, h = L.CONTACT, L.ROCKSKIN['cell']
    lost = np.zeros(len(p))
    for step, weight in zip(c['steps'], c['weights']):
        q = p + n * step
        rock = map_coordinates(F, (q / h - lo).T, order=1, mode='nearest')
        ground = (q[:, 2] - at_grid(H, q[:, 0], q[:, 1])) * 0.6
        lost += weight * np.clip(1.0 - np.minimum(rock, ground) / step, 0.0, 1.0)
    return 1.0 - (1.0 - c['least']) * np.clip(lost, 0.0, 1.0)


class Rock(NamedTuple):
    """The rock as it is drawn and stood on."""
    tris: np.ndarray        # (n, 3, 3)
    normals: np.ndarray     # (n, 3)
    tones: np.ndarray       # (n,) parts of ROCKSKIN `colour`
    green: np.ndarray       # (n,) whether it is a ledge with grass
    sky: np.ndarray         # (n, 3) the sky each corner sees
    top: np.ndarray         # [i, j] the height of the rock over the points of its lattice in plan, -inf where there is none
    at: tuple               # (x, y) of top[0, 0]

    def height(self, x, y):
        """The top of the rock at the nearest point of the lattice, -inf where there is none."""
        h = L.ROCKSKIN['cell']
        i, j = (np.rint((np.asarray(v, float) - o) / h).astype(int) for v, o in zip((x, y), self.at))
        on = (i >= 0) & (j >= 0) & (i < self.top.shape[0]) & (j < self.top.shape[1])
        return np.where(on, self.top[np.clip(i, 0, self.top.shape[0] - 1), np.clip(j, 0, self.top.shape[1] - 1)], -np.inf)


FAR = 8.0                                                      # metres: past them Clearance says 99


class Clearance:
    """The metres in plan from a point to where no rock may stand (under 0 inside it), by the height of the point: what stands on ground above the point does not count, so
    rock may fill the cliff right under a house or a way."""

    def __init__(self, t, blds):
        c = L.ROCKSKIN
        H = t['Hc']
        self.step, self.low = c['storey'], float(H.min())
        self.clear = np.full((int(np.ceil((H.max() - self.low) / self.step)) + 2, *H.shape), 99.0)
        points = shapely.points(T.GX, T.GY)                    # (to the outlines themselves: between the points of the grid a wall is up to 0.35 m nearer)

        def keep(level, metres, at=np.s_[:, :]):
            k = np.clip(int(np.ceil((level - c['below'] - self.low) / self.step)), 0, len(self.clear) - 1)
            np.minimum(self.clear[k][at], metres, out=self.clear[k][at])

        def keep_off(shape, level, off):                       # (farther than `FAR` m nobody asks)
            x0, y0, x1, y1 = shape.bounds
            at = np.s_[max(0, int((y0 - FAR - T.Y0) / T.RES)):int((y1 + FAR - T.Y0) / T.RES) + 2, max(0, int((x0 - FAR - T.X0) / T.RES)):int((x1 + FAR - T.X0) / T.RES) + 2]
            keep(level, shapely.distance(shape, points[at]) - off, at)

        def ground(x, y):
            return float(at_grid(H, np.array([x]), np.array([y]))[0])
        for b in blds:
            keep_off(b['poly'], H[contains_xy(b['poly'], T.GX, T.GY)].min(initial=ground(*b['poly'].centroid.coords[0])), c['house'])
        for w in t['ways']:
            for i in range(len(w['p']) - 1):
                keep_off(LineString(w['p'][i:i + 2]).buffer(w['w'] / 2), min(w['z'][i:i + 2]), c['way'])
        way = t['lane'] | t['quay']
        storey = ((H - self.low) / self.step).astype(int)
        for k in np.unique(storey[way]):
            keep(self.low + k * self.step, distance_transform_edt(~(way & (storey == k))) * T.RES - c['way'])
        for pc in t['cut_walls']:                              # (behind a wall of a cut its ledge stays free, and so does the ground before its face)
            line = LineString(pc['p'])
            before = line.buffer(-pc['front'], single_sided=True)
            keep(float(np.min(pc['low'])), np.minimum(shapely.distance(line, points) - c['wall'], shapely.distance(before, points) - 0.2))
        kept = [(f.xy, c['find']) for f in t['finds']] + [(o['xy'], c['seat']) for o in t['overlooks'].values()] + [(at, c['seat']) for at in L.LOOKOUT['at'].values()]
        kept += [((x, y), c['plant']) for _kind, x, y, _size in L.PLANTS['placed']] + [(spec.LIGHTHOUSE, spec.LIGHT['r0'] + c['house'])]
        for (x, y, *_z), r in kept:
            keep(ground(x, y) - c['root'], np.hypot(T.GX - x, T.GY - y) - r)
        x, y = T.GX, T.GY
        for x0, y0, x1, y1 in L.OPEN_SLOTS:
            keep(self.low, np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0.0), np.maximum(np.maximum(y0 - y, y - y1), 0.0)) - 0.2)
        np.minimum.accumulate(self.clear, axis=0, out=self.clear)

    def __call__(self, p, z):
        """At the points p (n, 2), at the heights z (one or n)."""
        k = np.clip(np.ceil((np.broadcast_to(z, len(p)) - self.low) / self.step), 0, len(self.clear) - 1)
        return map_coordinates(self.clear, (k, (p[:, 1] - T.Y0) / T.RES, (p[:, 0] - T.X0) / T.RES), order=1, mode='nearest')

    def everywhere(self):
        """The points of the grid, what stands at any height counted."""
        return self.clear[-1]


def rock_of(t, room):
    """The rock of the island (Rock)."""
    c = L.ROCKSKIN
    H = t['Hc']
    bl = rock_blocks(t, ~t['terraced'] & ~t['hole'] & t['land'], room)
    F, own, lo = field(bl, room)
    tris, of = skin(bl, F, own, lo, room)
    over = tris[..., 2] - at_grid(H, tris[..., 0].ravel(), tris[..., 1].ravel()).reshape(-1, 3)
    seen = (over > -0.05).any(1)
    tris, of = tris[seen], of[seen]
    keep = whole_pieces(tris, c['least'])                      # (no splinters: the corner of a block that comes out of the ground by itself)
    tris, of = tris[keep], of[keep]
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    sky = sky_seen(F, lo, H, (tris + n[:, None] * 0.02).reshape(-1, 3), np.repeat(n, 3, 0)).reshape(-1, 3)
    bed_tone = np.random.default_rng(c['seed'] + 1).choice(c['tones'], bl['bed'].max() + 1)[bl['bed'][of]]
    tone = bed_tone * (1.0 + c['spread'] * (np.rint(bl['var'][of] * 4) / 4 - 0.5)) * (1.0 + c['facing'] * np.rint(n[:, 2] * 3) / 3)
    green = (n[:, 2] > c['green']) & (bl['var'][of] < c['green_share'])
    inside = F < 0
    k = inside.shape[2] - 1 - inside[:, :, ::-1].argmax(axis=2)
    top = np.where(inside.any(axis=2), (k + lo[2]) * c['cell'] + np.minimum(-np.take_along_axis(F, k[:, :, None], 2)[:, :, 0], c['cell']), -np.inf)
    x, y = np.meshgrid((np.arange(top.shape[0]) + lo[0]) * c['cell'], (np.arange(top.shape[1]) + lo[1]) * c['cell'], indexing='ij')
    top = np.where(top > at_grid(H, x.ravel(), y.ravel()).reshape(top.shape), top, -np.inf)          # (under the ground it is no rock to stand on)
    print("rock skin: %d blocks, %d triangles" % (len(bl['planes']), len(tris)))
    return Rock(tris, n, tone, green, sky, top, (lo[0] * c['cell'], lo[1] * c['cell']))
