"""The rock of the island (docs/DESIGN.md 7.13): one closed skin of rock over the steep ground, cut in large planes. The plan's surface stays behind it, so a
gap can never show a hole.

    rock_blocks  the blocks of every bed: convex bodies, each a set of planes
    held_up  the blocks once each has rock or ground under it (hanging)
    field    how far each point of a lattice lies from the nearest block (under 0 inside), and which block that is
    leaves   a block near a way as the thinner leaves of its bed, each set back by its own depth
    skin     the surface of all blocks together as triangles, with sharp edges
    sky_seen     how much of the sky each corner sees
    Clearance   how far a point lies from what the rock keeps off, by its height
    put_back    with the blocks of the hill that was taken away beside a way
    Layered     the same with the leaves of the beds in it
    rock_of  all of it (Rock), as the town draws it

A cliff is broken as jointed rock breaks: a few thick beds with one dip run through the whole island; each bed is cut into blocks along its line of height; and every
front and every end is square to one of eight directions that all blocks share (heading). So neighbours lie in one plane or meet in a clean corner. A block's
front stands before the ground it covers, and what is left between two beds is a ledge. Marks under a metre are painted by shaders/rockface.hlsli.

The blocks are not drawn one by one. Their union is a field of distances, and dual contouring takes its surface: in each cell of the lattice that the surface
crosses one point is put where the planes that cross there meet (the least squares of their distances). Marching cubes would put points on the edges
of the cells alone and cut every edge of the rock off. The numbers are land.ROCKSKIN.
"""
from typing import NamedTuple

import numpy as np
import shapely
from shapely import contains_xy
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, label, map_coordinates, maximum, minimum, minimum_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import LineString
from skimage.measure import find_contours

from .. import land as L, terrain as T
from . import beacon
from .beds import at_grid


def bed_feet(rng):
    """(the feet of the beds, rising, whether each is a soft one): thick beds, and now and then a soft thin one between two of them, worn back under the next."""
    c = L.ROCKSKIN
    feet, soft = [c['span'][0]], []
    while feet[-1] < c['span'][1]:
        thin = bool(soft) and not soft[-1] and rng.random() < c['soft_share']
        feet.append(feet[-1] + rng.uniform(*(c['soft'] if thin else c['bed'])))
        soft.append(thin)
    return np.array(feet), np.array(soft)


def chance_at(what, k, p):
    """The chances of the place p in the bed k, for one use (`what`). WHY by the place: drawn one after the other from one row, they gave the whole island other rocks each time that the ground
    was changed in one place. In squares of 4 m, for a line of a bed that is longer by some centimetres has all its points moved a little."""
    x, y = np.floor((np.asarray(p) - (T.X0, T.Y0)) / 4.0).astype(int)
    return np.random.default_rng((L.ROCKSKIN['seed'], what, k, max(x, 0), max(y, 0)))


def heading(k):
    """(out, side): the unit vector out of a front of the joint direction k, one of eight that the whole island shares, and the one along it."""
    a = np.radians(L.ROCKSKIN['joints'] + 45.0 * k)
    return np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])


def fronts_along(line, gx, gy, bed, room):
    """A line of equal height broken along the joints: (from, to, k), the stretches between two distances along it that one front of the direction k covers. A stretch ends
    where the slope turns to another of the eight directions, and at a joint `long` m or less from the last."""
    c = L.ROCKSKIN
    n = max(int(line.length / 0.5), 2)
    s = np.linspace(0.0, line.length, n + 1)
    q = shapely.get_coordinates(shapely.line_interpolate_point(line, s))
    down = -np.stack([at_grid(gx, q[:, 0], q[:, 1]), at_grid(gy, q[:, 0], q[:, 1])], 1)
    down /= np.maximum(np.linalg.norm(down, axis=1, keepdims=True), 1e-9)
    down = np.stack([gaussian_filter1d(down[:, d], c['turn'] / 0.5, mode='nearest') for d in range(2)], 1)
    k = np.rint((np.degrees(np.arctan2(down[:, 1], down[:, 0])) - c['joints']) / 45.0).astype(int) % 8
    cuts = [0, *(np.flatnonzero(k[1:] != k[:-1]) + 1), n]
    runs = [[i, j, k[i]] for i, j in zip(cuts[:-1], cuts[1:]) if j > i]
    while len(runs) > 1:                                       # a stretch too short for a front of its own goes to the longer neighbour
        i = min(range(len(runs)), key=lambda i: runs[i][1] - runs[i][0])
        if s[runs[i][1]] - s[runs[i][0]] >= c['least_long']:
            break
        beside = [j for j in (i - 1, i + 1) if 0 <= j < len(runs)]
        j = max(beside, key=lambda j: runs[j][1] - runs[j][0])
        runs[j] = [min(runs[i][0], runs[j][0]), max(runs[i][1], runs[j][1]), runs[j][2]]
        del runs[i]
    out = []
    for i, j, way in runs:
        a, end = s[i], s[j]
        rng = chance_at(0, bed, q[(i + j) // 2])
        while end - a > 1e-6:
            step = rng.uniform(*c['long'])
            if room(q[np.abs(s - a - 0.5 * step).argmin()][None]).min() < c['near']:
                step *= c['near_part']
            b = end if end - a - step < c['least_long'] else a + step
            out.append((a, b, int(way)))
            a = b
    return out


def front_of(line, a, b, k, z0, z1, H, fall, steep, room, stand):
    """Where the front of the stretch a .. b of a line stands: a dict of `mid`, `out`, `side`, `grown` (half its length), `reach` (metres from mid along out) and `fall` (what the ground falls a metre), or None where no rock fits.
    It lies before the ground that it covers; beside a way it steps back until it is clear, and there it may take one of the directions next to its own."""
    c = L.ROCKSKIN
    q = shapely.get_coordinates(shapely.line_interpolate_point(line, np.linspace(a, b, 9)))
    if at_grid(steep, q[:, 0], q[:, 1]).mean() < 0.55 or b - a < 0.8:
        return None
    mid = q[4]
    best = None
    for turn in (0, 1, -1):
        out, side = heading(k + turn)
        u = (q - mid) @ side
        centre, grown = mid + side * 0.5 * (u.max() + u.min()), 0.5 * np.ptp(u)
        if grown < 0.4:
            continue
        reach = ((q - centre) @ out).max() + c['proud']
        # the line is of the smoothed ground: at the foot of a sheer face it lies inside the hill, so the front goes at least to where the ground itself is as low
        ahead = np.arange(0.0, c['sheer'], 0.1)
        high = at_grid(H, *(centre + side * np.array([-0.5, 0.0, 0.5])[:, None, None] * grown + out * ahead[None, :, None]).reshape(-1, 2).T).reshape(3, -1) > z0 + 0.15 * (z1 - z0)
        reach = max(reach, np.median(np.logical_and.accumulate(high, axis=1).sum(1)) * 0.1 + c['proud']) + stand
        along = np.linspace(-grown, grown, 7)
        deeps = np.arange(-2.4, reach + 0.15, 0.15)
        free = room((centre + side * along[:, None, None] + out * deeps[None, :, None]).reshape(-1, 2), z1).reshape(len(along), -1) > 0.02
        begun = np.logical_or.accumulate(free, axis=1)         # (behind it, over the rock, there may be a way too)
        stop = begun & ~free
        far = np.where(stop.any(1), deeps[stop.argmax(1)] - 0.15, np.where(begun.any(1), reach + 0.15, -9.0))
        kept = far >= reach
        if not kept.all():
            fits = far > -1.2                                  # where it would have to go deeper it ends: an end that the field cuts along a curve is left as thin shards
            runs = np.split(np.arange(len(along)), np.flatnonzero(np.diff(fits.astype(int))) + 1)
            run = max((r for r in runs if fits[r[0]]), key=len, default=[])
            if len(run) < 3:
                continue
            reach = min(reach, far[run].min())
            centre, grown = centre + side * 0.5 * (along[run[0]] + along[run[-1]]), 0.5 * (along[run[-1]] - along[run[0]]) + 0.1
        lost = float(np.maximum((q - centre) @ out - reach, 0.0).mean()) + 0.15 * abs(turn)          # how far the ground stands out before it
        if best is None or lost < best[0]:
            best = (lost, dict(mid=centre, out=out, side=side, grown=grown, reach=reach, k=(k + turn) % 8, fall=float(at_grid(fall, q[:, 0], q[:, 1]).mean())))
        if turn == 0 and kept.all():
            break
    return None if best is None else best[1]


def leaf_rows(foot, top, rng):
    """The leaves of a bed: (from, to, back), the levels between which each lies and the metres it stands back. One answer for the whole bed, so a ledge runs on round every corner."""
    c = L.ROCKSKIN['leaf']
    at = [foot]
    while top - at[-1] > c['high'][1]:
        at.append(at[-1] + rng.uniform(*c['high']))
    if len(at) > 1 and top - at[-1] < c['high'][0]:
        at.pop()
    at.append(top)
    rows, last = [], None
    for a, b in zip(at[:-1], at[1:]):
        last = rng.choice([v for v in c['back'] if v != last])
        rows.append((a, b, last))
    return rows


def leaves(P, turned, bare, ahead, rows, cap, side, mid, grown, low, high, rng):
    """The planes P of one block (its front first, its cap, its foot) as those of its leaves. `turned`: the numbers of the planes that move back with the front: its worn and broken
    edges, and the fronts round a corner; `bare`: those of an end that no neighbour covers, which go back by leaves too; `ahead`: the metres that the front
    comes out first. `low`, `high`: the levels of its foot and its cap. The front keeps its direction in all of them: leaves turned each its own way read as rubble."""
    c = L.ROCKSKIN['leaf']
    up = cap[2]
    out = []
    for a, b, back in rows:
        a, b = max(a, low), min(b, high)
        if b - a < L.ROCKSKIN['cell']:
            continue
        hidden = min(0.5 * c['high'][0], b - a)                # a leaf that stands back goes on into its neighbours: two planes that nearly meet come out as teeth
        cuts = [-grown]
        while grown - cuts[-1] > c['long'][1]:
            cuts.append(cuts[-1] + rng.uniform(*c['long']))
        if len(cuts) > 1 and grown - cuts[-1] < c['long'][0]:
            cuts.pop()                                         # (a short rest at the end stood on the wall as a shard)
        cuts.append(grown)
        for k, (u0, u1) in enumerate(zip(cuts[:-1], cuts[1:])):
            Q = P.copy()
            gone = back == min(c['back']) and rng.random() < c['gone']
            behind = max(c['back']) if gone else back           # (one step for all: a narrower one than a cell of the lattice comes out as spikes)
            Q[turned, 3] += ahead - behind
            Q[bare, 3] -= behind
            on = hidden if gone or back > min(c['back']) else 0.0
            if b < high:
                Q[1, 3] = min(b + on, high) * up
            if a > low:
                Q[2, 3] = -max(a - on, low) * up
            s = np.array([*side, 0.0])
            ends = ([np.r_[-s, on - (side @ mid + u0)]] if k > 0 else []) + ([np.r_[s, on + side @ mid + u1]] if k < len(cuts) - 2 else [])
            if on == 0.0:                                      # its broken edges, each a plane between the two that meet there
                n, d = Q[0, :3], Q[0, 3]
                meet = [(cap, Q[1, 3], c['worn'][0]), (-cap, Q[2, 3], c['worn'][1]), *((e[:3], e[3], c['worn'][2]) for e in ends)]
                for other, level, worn in meet:
                    m = n + other
                    size = np.linalg.norm(m)
                    ends.append(np.r_[m / size, (d + level) / size - rng.uniform(*worn)])
            out.append(np.vstack([Q, *ends]) if ends else Q)
    return out


def rock_blocks(t, wanted, room):
    """The blocks: a dict of `planes` (list of (k, 4): n x - d, under 0 inside), `box` (n, 2, 3), `bed`, `var` (their shares of chance), and the leaves of all beds, rising, (n, 4): from, to, back, the bed. `wanted`: a mask of the points of
    the grid where rock may stand. `room`: as in field()."""
    c = L.ROCKSKIN
    H = t['Hc']
    Hb = gaussian_filter(H, c['blur'] / T.RES)
    gy, gx = np.gradient(Hb, T.RES)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    dip = np.array(c['dip'])                                   # metres that a bed rises to a metre east and north
    lift = -(dip[0] * T.GX + dip[1] * T.GY)                    # the level of a point is its height and this
    steep = wanted & (slope > c['steep'])
    lab, n = label(steep)                                      # a low step in a bank is no cliff: a few blocks alone there are rubble
    ids = np.arange(1, n + 1)
    tall = np.asarray(maximum(H, lab, ids)) - np.asarray(minimum(H, lab, ids)) > c['drop'] if n else np.zeros(0, bool)
    steep &= np.isin(lab, ids[tall])
    steepf = steep.astype(float)
    ways = minimum_filter(np.where(t['lane'] | t['quay'], H, np.inf), size=3)      # the height of a way at its points and beside them
    cap = np.array([-dip[0], -dip[1], 1.0]); cap /= np.linalg.norm(cap)
    feet, soft = bed_feet(np.random.default_rng(c['seed']))
    planes, boxes, bed, var, strata = [], [], [], [], []
    chip = np.random.default_rng(c['seed'] + 2)               # (its own chances: the beds stay as they are when the leaves change)
    for k, (foot, top) in enumerate(zip(feet[:-1], feet[1:])):
        thick = top - foot
        rows = leaf_rows(foot, top, chip)
        strata += [(a, b, back, k) for a, b, back in ([(foot, top, c['worn_back'])] if soft[k] else rows)]
        for rc in find_contours(Hb + lift, foot + 0.15 * thick):
            if len(rc) < 4:
                continue
            line = LineString(np.stack([T.X0 + rc[:, 1] * T.RES, T.Y0 + rc[:, 0] * T.RES], 1))
            level = lambda p: float(at_grid(lift, np.array([p[0]]), np.array([p[1]]))[0])
            fronts = []
            for a, b, way in fronts_along(line, gx, gy, k, lambda p: room(p, top - at_grid(lift, p[:, 0], p[:, 1]))):
                p = np.array(line.interpolate(0.5 * (a + b)).coords[0])
                z0 = foot - level(p)
                rng = chance_at(1, k, p)
                stand = -c['worn_back'] if soft[k] else rng.choice(c['stand'])
                fronts.append((front_of(line, a, b, way, z0, z0 + thick, H, np.hypot(gx, gy), steepf, room, stand), rng.random(6)))
            for i, (f, chance) in enumerate(fronts):
                if f is None:
                    continue
                own = chance_at(2, k, f['mid'])
                run = thick / max(f['fall'], 0.2)                                              # how far the ground goes back over the height of the bed
                steps = 2 if run > c['shelf'] and thick > 1.8 else 1                           # a thick bed on a gentler slope breaks into two steps, or its top is a terrace
                for rise, back_off in [(thick * k / steps, run * k / steps) for k in range(steps)]:
                    high = thick / steps
                    mid, out, side, grown, reach = f['mid'], f['out'], f['side'], f['grown'], f['reach']
                    z0 = foot - level(mid) + rise
                    z1 = z0 + high
                    reach -= back_off
                    deep = mid - out * np.array([[0.4], [1.0], [1.8], [2.6]])
                    q = np.concatenate([deep, deep + side * grown * 0.7, deep - side * grown * 0.7])
                    z1 = min(z1 + 0.05, at_grid(H, q[:, 0], q[:, 1]).max() + 0.08)
                    held = np.array([ways[T.cell(*p)] for p in q])            # a way right behind it is held by a wall, which shows over the rock
                    z1 = min(z1, held[held > z0].min(initial=np.inf) - c['kerb'])
                    if z1 - z0 < 0.35:
                        continue
                    tall = np.linspace(0.1, 0.9, 5) * (z1 - z0)
                    face = np.array([[*(mid + side * u + out * (reach - np.tan(np.radians(c['lean'])) * v)), z0 + v] for u in np.linspace(-0.9, 0.9, 9) * grown for v in tall])
                    if ((at_grid(H, face[:, 0], face[:, 1]) < face[:, 2]) & (room(face[:, :2], face[:, 2]) > 0.0)).mean() < c['shown']:
                        continue                               # (most of its front in the ground or cut off: what is left would lie on the plain face as chips)
                    back = np.radians(c['lean'])
                    n = np.array([*(out * np.cos(back)), np.sin(back)])
                    s3, o3, up = np.array([*side, 0.0]), np.array([*out, 0.0]), np.array([0.0, 0.0, 1.0])
                    front = np.array([*(mid + out * reach), z0])
                    P = [np.r_[n, n @ front], np.r_[cap, cap @ np.array([*mid, z1])]]
                    ahead = mid + out * np.array([[0.7], [1.4]])
                    lowest = rise == 0.0 and not (at_grid(steepf, ahead[:, 0], ahead[:, 1]) > 0.5).all()        # no bed stands before it: it goes down into the soil
                    lap = c['foot'] if lowest else c['lap']
                    P.append(np.r_[-cap, -cap @ np.array([*mid, z0 - lap])])                      # (level with the bed under it: two planes that nearly meet come out as teeth)
                    if not lowest:                                                             # its underside goes back into the rock: a lip thinner than the lattice comes out as a row of teeth
                        m = (o3 - up) / np.sqrt(2.0)
                        P.append(np.r_[m, m @ (front - up * 0.05)])
                    ends, bare = [grown, grown], []
                    for e, (sign, j) in enumerate(((1.0, i + 1), (-1.0, i - 1))):
                        beside = [fronts[m][0] for m in (i + 1, i - 1) if 0 <= m < len(fronts) and fronts[m][0] is not None]
                        beside = [g for g in beside if (g['mid'] - mid) @ side * sign > 0.0]
                        turned = beside[0] if beside and beside[0]['k'] != f['k'] else None
                        if turned is not None and turned['out'] @ side * sign > 0.1:           # an outer corner: the block ends in the plane of the next front, and the two make one edge
                            m = np.array([*(turned['out'] * np.cos(back)), np.sin(back)])
                            P.append(np.r_[m, m @ np.array([*(turned['mid'] + turned['out'] * (turned['reach'] - back_off)), z0])])
                            ends[e] = grown + 1.5
                        else:                                                                  # a joint: square to the front, a little past it so that neighbours run into each other
                            ends[e] = grown + (0.8 if turned is not None else 0.12)
                            if not any((mid + out * reach - g['mid'] - g['out'] * (g['reach'] - back_off)) @ out < 0.5 for g in beside):
                                bare.append(len(P))
                            P.append(np.r_[s3 * sign, s3 @ front * sign + ends[e]])
                        if turned is None:
                            broken = c['broken'] * (0.5 + chance[2 + e]) if chance[e] < c['broken_share'] else c['corner']      # few corners have lost a large piece, the others an edge
                            m = n + s3 * sign * (1.0 if chance[e] < c['broken_share'] else 0.8)
                            m /= np.linalg.norm(m)
                            P.append(np.r_[m, m @ (front + s3 * sign * ends[e]) - broken])
                    m = n + up                                                                 # the worn upper edge
                    m /= np.linalg.norm(m)
                    edge = front + up * (z1 - z0) - o3 * np.tan(back) * (z1 - z0)
                    P.append(np.r_[m, m @ edge - c['worn'] * (1.0 + (chance[4] < 0.2) * 1.5)])
                    r = max(ends) + 0.5
                    lo = np.minimum(mid - out * 3.2 - np.abs(side) * r, mid + out * (reach + 0.5) - np.abs(side) * r)
                    hi = np.maximum(mid - out * 3.2 + np.abs(side) * r, mid + out * (reach + 0.5) + np.abs(side) * r)
                    P = np.vstack([np.array(P), np.r_[-out, 0.0, -out @ (mid - out * 2.8)]])                # its back, deep in the ground
                    parts, shares = [P], [chance[5]]
                    free = room(face[:, :2], face[:, 2]).min()
                    if not soft[k] and free < c['leaf']['near']:
                        ahead = float(np.clip(free - 0.1, 0.0, c['leaf']['out']))
                        faces = [m for m in range(len(P)) if m != 1 and P[m, :3] @ n > 0.3]              # what looks out with the front goes back with it
                        parts = leaves(P, faces, bare, ahead, rows, cap, side, mid, max(ends), z0 - lap + level(mid), z1 + level(mid), own) or parts
                        shares = [chance[5] if m % 3 else own.random() for m in range(len(parts))]
                    for part, share in zip(parts, shares):
                        planes.append(part)
                        boxes.append([[*lo, z0 - lap - 0.3], [*hi, z1 + 0.8]])
                        bed.append(k)
                        var.append(share)
    return dict(planes=planes, box=np.array(boxes), bed=np.array(bed), var=np.array(var)), np.array(strata)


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


def hanging(F, lo, H):
    """A mask of the points of the lattice that lie in the underside of the rock farther than ROCKSKIN hang `over` m from rock or ground one point lower, or `under` m lower: a piece that
    nothing holds up. WHY both: an underside that slants back by 45 degrees has rock beside each of its points one point lower, however far it goes out."""
    h, c = L.ROCKSKIN['cell'], L.ROCKSKIN['hang']
    lower = (1, round(c['under'] / h))
    x, y = np.meshgrid((np.arange(F.shape[0]) + lo[0]) * h, (np.arange(F.shape[1]) + lo[1]) * h, indexing='ij')
    ground = at_grid(H, x.ravel(), y.ravel()).reshape(x.shape)
    out = np.zeros(F.shape, bool)
    for k in range(1, F.shape[2]):
        rock = (F[:, :, k] < 0) & (ground < (k + lo[2]) * h)
        if rock.any():
            holds = [(F[:, :, max(k - n, 0)] < 0) | (ground >= (k - n + lo[2]) * h) for n in lower]
            out[:, :, k] = rock & ~holds[0] & (np.max([distance_transform_edt(~m) for m in holds], axis=0) * h > c['over'])
    return out


def held_up(bl, room, H):
    """(bl, F, own, lo): the blocks with their field once each stands on something: the foot of one that hangs goes down, and one that finds nothing under it is left out."""
    c = L.ROCKSKIN['hang']
    turn = 0
    while True:                                                # (it ends: past `rounds` each turn takes a block away)
        F, own, lo = field(bl, room)
        bad = np.flatnonzero(np.bincount(own[hanging(F, lo, H)], minlength=len(bl['planes'])) >= c['few'])
        if not len(bad):
            return bl, F, own, lo
        if turn < c['rounds']:
            for i in bad:
                P = bl['planes'][i]
                P[P[:, 2] < -0.3, 3] += c['down']              # (its foot and the slopes of its underside)
                bl['box'][i, 0, 2] -= 1.5 * c['down']
        else:
            keep = np.setdiff1d(np.arange(len(bl['planes'])), bad)
            bl = dict(planes=[bl['planes'][i] for i in keep], box=bl['box'][keep], bed=bl['bed'][keep], var=bl['var'][keep])
        print("rock held up: round %d, %d blocks hung" % (turn, len(bad)))
        turn += 1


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
    hung: np.ndarray        # (n, 3) the points of its underside that nothing holds (hanging)

    def height(self, x, y):
        """The top of the rock at the nearest point of the lattice, -inf where there is none."""
        h = L.ROCKSKIN['cell']
        i, j = (np.rint((np.asarray(v, float) - o) / h).astype(int) for v, o in zip((x, y), self.at))
        on = (i >= 0) & (j >= 0) & (i < self.top.shape[0]) & (j < self.top.shape[1])
        return np.where(on, self.top[np.clip(i, 0, self.top.shape[0] - 1), np.clip(j, 0, self.top.shape[1] - 1)], -np.inf)


FAR = 8.0                                                      # metres: past them Clearance says 99


def beyond_its_ends(line, past):
    """The line with a straight piece of `past` m more at each end."""
    p = shapely.get_coordinates(line)
    a, b = p[0] - p[1], p[-1] - p[-2]
    return LineString([p[0] + a * past / np.linalg.norm(a), *p, p[-1] + b * past / np.linalg.norm(b)])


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
            keep_off(b['poly'], min(b['low'], ground(*b['poly'].centroid.coords[0])), c['house'])
        for w in t['ways']:
            for i in range(len(w['p']) - 1):
                body, level = LineString(w['p'][i:i + 2]).buffer(w['w'] / 2), min(w['z'][i:i + 2])
                for up, off in ((0.0, c['way']), *c['higher']):
                    keep_off(body, level + up, off)
        for shape, level in beacon.stands():
            keep_off(shape, level, c['house'])
        way = t['lane'] | t['quay']
        storey = ((H - self.low) / self.step).astype(int)
        for k in np.unique(storey[way]):
            keep(self.low + k * self.step, distance_transform_edt(~(way & (storey == k))) * T.RES - c['way'])
        for pc in t['cut_walls']:                              # (behind a wall of a cut its ledge stays free, and so does the ground before its face)
            line = LineString(pc['p'])
            before = beyond_its_ends(line, c['past']).buffer(-pc['front'], single_sided=True)       # (nor before the plane of its face past its ends: a block there hid the corner of the wall)
            body = line.buffer(c['wall'], cap_style='flat')    # (not past its ends: there the rock closes up to the wall, or a hollow stood open between the two)
            keep(float(np.min(pc['low'])), np.minimum(shapely.distance(body, points), shapely.distance(before, points)) - np.where(contains_xy(before, T.GX, T.GY), 0.2, 0.0))
        kept = [(f.xy, c['find']) for f in t['finds']] + [(o['xy'], c['seat']) for o in t['overlooks'].values()] + [(at, c['seat']) for at in L.LOOKOUT['at'].values()]
        kept += [((x, y), c['plant']) for _kind, x, y, _size in L.PLANTS['placed']]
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


def put_back(t, bl, strata):
    """The blocks `bl` and those of the hill that parts/setback.py took away beside a way (t['was'], the ground before it, over t['back']): a column of leaves in each square between
    the joints of the rock, up to the end of a leaf near the old ground. WHY not the ground's own shape: a slope of a grid has no edge, and a stepped brim is read as rock."""
    c = L.ROCKSKIN['leaf']
    dip = np.array(L.ROCKSKIN['dip'])
    cap = np.array([-dip[0], -dip[1], 1.0]); cap /= np.linalg.norm(cap)
    p = np.stack([T.GX[t['back']], T.GY[t['back']]], 1)
    was, now = t['was'][t['back']], t['Hc'][t['back']]
    out, side = heading(0)
    cells = np.floor(np.stack([p @ out, p @ side], 1) / c['joint']).astype(int)
    planes, box, bed, var = [], [], [], []

    def open_at(q, z):                                         # nothing of the hill stands beside a square there at the height z: the ground of before where it was taken away, the present one elsewhere
        return float(at_grid(t['was'], q[:1], q[1:])[0]) < z
    for cell in np.unique(cells, axis=0):
        on = (cells == cell).all(1)
        if on.sum() < 4:
            continue
        mid = (out * (cell[0] + 0.5) + side * (cell[1] + 0.5)) * c['joint']
        down = mid @ dip                                       # (the level of a point is its height less this)
        brim = strata[np.abs(strata[:, 1] - (np.quantile(was[on], c['brim']) - down)).argmin(), 1]
        foot = now[on].min() - down - 1.0
        rng = chance_at(4, 0, mid)
        half = 0.5 * c['joint'] + 0.02
        for a, b, back, k in strata[(strata[:, 1] > foot) & (strata[:, 1] <= brim)]:
            ends = [np.r_[n, 0.0, n @ mid + half - (min(back, c['cut']) if open_at(mid + n * c['joint'], b + down - 0.3) else 0.0)] for n in (out, -out, side, -side)]
            P = [np.r_[cap, b * cap[2]], np.r_[-cap, -(max(a, foot) - 0.3) * cap[2]], *ends]
            if b == brim or back == 0.0:                       # its worn edges
                for e in ends:
                    m = cap + e[:3]
                    size = np.linalg.norm(m)
                    P.append(np.r_[m / size, (P[0][3] + e[3]) / size - rng.uniform(*c['worn'][0])])
            planes.append(np.array(P))
            box.append([[*(mid - c['joint']), max(a, foot) + down - 0.8], [*(mid + c['joint']), b + down + 0.5]])
            bed.append(int(k))
            var.append(rng.random())
    if not planes:
        return bl
    return dict(planes=bl['planes'] + planes, box=np.concatenate([bl['box'], box]), bed=np.r_[bl['bed'], bed], var=np.r_[bl['var'], var])


class Layered:
    """The clearance `room` where the rock is cut off along it: the leaves of the beds (`strata`: from, to, back, the bed) go on through the cut, so it is a stack of ledges with worn edges. WHY: the
    distance to a way is a smooth field, and rock that ends where it does ended in one round wall, with no top to take the light. It only takes rock away: a way keeps its room."""

    def __init__(self, room, strata):
        self.room, self.strata = room, strata

    def back(self, p, z):
        """How far the leaf at the points p (n, 2), at the heights z, stands back."""
        c = L.ROCKSKIN['leaf']
        foot, top, back, _bed = self.strata.T
        back = np.minimum(back, c['cut'])
        z = np.broadcast_to(z, len(p))
        level = z - p @ np.array(L.ROCKSKIN['dip'])
        i = np.clip(np.searchsorted(foot, level, side='right') - 1, 0, len(foot) - 1)
        here, above = back[i], back[np.minimum(i + 1, len(foot) - 1)]
        worn = np.maximum(level - (top[i] - c['edge']), 0.0)   # its upper edge, cut off at 45 degrees where the next one stands farther back
        return np.where(above > here, np.minimum(here + worn, above), here)

    def __call__(self, p, z):
        free = self.room(p, z)
        near = free < 2.0
        if near.any():
            free = np.array(free)
            free[near] -= self.back(p[near], np.broadcast_to(z, len(p))[near])
        return free


def rock_of(t, room):
    """The rock of the island (Rock)."""
    c = L.ROCKSKIN
    H = t['Hc']
    bl, strata = rock_blocks(t, ~t['terraced'] & ~t['hole'] & t['land'], room)
    bl, room = put_back(t, bl, strata), Layered(room, strata)
    bl, F, own, lo = held_up(bl, room, H)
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
    level = n[:, 2] > c['green']
    wide = np.bincount(of, np.where(level, 0.5 * np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1), 0.0), len(bl['planes'])) > c['green_wide']
    green = level & ((bl['var'][of] < c['green_share']) | wide[of])               # (soil gathers on a wide ledge, always)
    inside = F < 0
    k = inside.shape[2] - 1 - inside[:, :, ::-1].argmax(axis=2)
    top = np.where(inside.any(axis=2), (k + lo[2]) * c['cell'] + np.minimum(-np.take_along_axis(F, k[:, :, None], 2)[:, :, 0], c['cell']), -np.inf)
    x, y = np.meshgrid((np.arange(top.shape[0]) + lo[0]) * c['cell'], (np.arange(top.shape[1]) + lo[1]) * c['cell'], indexing='ij')
    top = np.where(top > at_grid(H, x.ravel(), y.ravel()).reshape(top.shape), top, -np.inf)          # (under the ground it is no rock to stand on)
    print("rock skin: %d blocks, %d triangles" % (len(bl['planes']), len(tris)))
    return Rock(tris, n, tone, green, sky, top, (lo[0] * c['cell'], lo[1] * c['cell']), (np.argwhere(hanging(F, lo, H)) + lo) * c['cell'])
