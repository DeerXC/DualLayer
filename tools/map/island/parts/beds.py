"""The beds of the rock (docs/DESIGN.md 7.13): every piece of rock the island draws, the faces of the cliffs (parts/cliffs.py) and the ground that the map of the
kinds draws as rock (ground.drawn_as_rock), is drawn as beds of limestone that stand out of the plan's surface and are set back into it. The plan's surface stays
the collider, so what the body walks on and is stopped by does not change; the beds are drawn only.

    feet        the foot of every bed, from under the sea to over the summit, each bed its own thickness
    wave        the slow wave of the beds over the island, on the grid of heights
    level_of    the height of points measured across the beds: their height, the dip to the east and the wave
    breaks      the levels at which the drawn rock is cut: a bed's foot, its seam's top, and the two edges of its ledges
    bedded      the rock as drawn: the plan's triangles cut on those levels, each point pushed along the ground's normal by its bed's profile
    island_rock the island's rock and the drawn ground beside it, from the ground's triangles and the map of the kinds

How a bed is drawn. Cut on the levels of the breaks, every triangle of the rock lies in one band: a seam, a ledge or a bed. Each point is pushed along the normal
of the ground (blurred over `normal_blur` m) by a function of its level that is straight between two breaks: a seam `recess` m back into the rock, a bed out by
its most (`proud`, its own share of chance) times its profile: an even bed leans back (all of its most at its foot, `1 - lean` of it at its top), an odd one
overhangs (the other way round), so that beds side by side face the light differently (pushed out evenly they stayed parallel to the plan's face and took the
same light: a whole cliff read as one plane). A ledge is the `ledge` m of level where the push goes from a bed's to its seam's: a narrow face that is the
underside or the top of the bed, darker. A bed is pushed about the plan's surface, `centre` of its most taken off, so it stands out of the collider by about
0.2 m at most: the camera keeps 0.2 m off the collider (src/scene/TownPlayer.h CameraClearDistance), and beds 0.4 m out came between it and the body; on
the rock the body walks on, a foot sinks or floats by a few centimetres. The beds show on steep rock only (`gentle`: none under 35 degrees, all over 50):
on gentle rock the levels cross the ground's cells at a slant and cut them into a saw of facets, so a triangle of rock whose corners are all gentler than
`gentle`[0] stays ground, drawn by the shader with the ground's smooth normals in the rock's colour (drawn as rock without beds, flat-shaded, the knobs of the
slopes read as crumpled paper); its edge with the beds is an outline of them, where nothing moves.
Where the rock meets the drawn ground (a point on the outline of the rock) nothing moves, and the push grows in over `rim` m from there, so no bed stands up
out of the grass as a plate. The push is a function of a point's place, so two triangles that share a point move it the same way: no crack opens.

The beds are not even stripes: each bed is thin or thick by chance (`thin`, `thick`), its own most and its own tone, and the planes of the beds bend with a slow wave
of `wave` m over about `wave_size` m. The numbers are land.BEDS; the dip and the seam are land.CLIFF's.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

from .. import ground as G, land as L, terrain as T
from ..mesh import P
from .blocks import tone

_CACHE = {}


def feet():
    """The level of the foot of every bed, rising: each bed's thickness drawn once (the same beds every build), thin (BEDS thin) or thick (BEDS thick) by chance,
    `thin_share` of them thin: a thickness drawn evenly between 0.6 and 1.6 m read as ruled, beds of about one size."""
    if 'levels' not in _CACHE:
        b = L.BEDS
        rng = np.random.default_rng(b['seed'])
        lo, hi = b['span']
        n = int(np.ceil((hi - lo) / b['thin'][0])) + 1
        size = np.where(rng.random(n) < b['thin_share'], rng.uniform(*b['thin'], n), rng.uniform(*b['thick'], n))
        _CACHE['levels'] = lo + np.concatenate([[0.0], np.cumsum(size)])
        _CACHE['most'] = np.array([b['proud'][k % 2] for k in range(n + 1)]) + rng.uniform(0.0, b['proud'][2], n + 1)
        _CACHE['tone'] = rng.integers(0, len(b['tone']['beds']), n + 1)
    return _CACHE['levels']


def wave():
    """The wave of the beds at the points of the grid of heights [j, i]: smooth noise of BEDS wave_size, BEDS wave m at one standard deviation."""
    if 'wave' not in _CACHE:
        b = L.BEDS
        w = gaussian_filter(np.random.default_rng(b['seed'] + 1).standard_normal(T.GX.shape), b['wave_size'] / T.RES)
        _CACHE['wave'] = w / w.std() * b['wave']
    return _CACHE['wave']


def at_grid(field, x, y):
    """A field of the grid of heights read at points (x, y), between its four nearest points (bilinear)."""
    return map_coordinates(field, [(np.asarray(y) - T.Y0) / T.RES, (np.asarray(x) - T.X0) / T.RES], order=1, mode='nearest')


def level_of(p):
    """The level of points p (..., 3) across the beds: a bed's foot is a level of `feet`."""
    return p[..., 2] + L.CLIFF['dip'] * p[..., 0] + at_grid(wave(), p[..., 0], p[..., 1])


def grid_level(H):
    """The level of the points of the grid of heights, whose heights are H (parts/cliffs.py draws its lines on it)."""
    return H + L.CLIFF['dip'] * T.GX + wave()


def breaks():
    """The levels at which the rock is cut, rising, and the push there (level, push), straight between two levels. A bed's foot is back in the rock by
    `recess`; over the seam the push comes out to the bed's foot. An even bed leans back from there to the next foot (its top is the next bed's seam); an odd
    bed overhangs out to `ledge` under its top, where a narrow shelf goes back to the next foot. A bed is pushed about the plan's surface (`centre` of its
    most taken off), not out of it."""
    b, c = L.BEDS, L.CLIFF
    ft = feet()
    most = _CACHE['most']
    out = []
    for k in range(len(ft) - 1):
        foot, top = ft[k], ft[k + 1]
        if k % 2 == 0:
            out += [(foot, -b['recess']), (foot + c['seam'], most[k] * (1.0 - b['centre']))]
        else:
            out += [(foot, -b['recess']), (foot + c['seam'], most[k] * (1.0 - b['lean'] - b['centre'])), (top - b['ledge'], most[k] * (1.0 - b['centre']))]
    return np.array(out)


def band_colour(lev, slope):
    """The colour of a triangle of the drawn rock from the level of its middle: the seam under a bed and the shelf on an overhanging bed dark, a bed in its own
    tone of the rock; on gentle rock (`slope`, degrees: steep) the plain rock."""
    b, c = L.BEDS, L.CLIFF
    ft = feet()
    k = np.clip(np.searchsorted(ft, lev, side='right') - 1, 0, len(ft) - 2)
    u = lev - ft[k]
    dark = (u < c['seam']) | ((k % 2 == 1) & (u > ft[k + 1] - ft[k] - b['ledge']))
    beds = np.array([tone(P['rock'], f) for f in b['tone']['beds']])
    col = np.where(dark[:, None], np.array(tone(P['rock'], b['tone']['ledge']))[None, :], beds[_CACHE['tone'][k]])
    w = steep(slope)[:, None]
    return col * w + np.array(P['rock'])[None, :] * (1.0 - w)


def foot_to_top(mid, H):
    """The value of the rock at the points `mid` (n, 3) by where each stands in the relief round it (land.BEDS `shade`): dark at the foot of a face, pale at
    its top, in `steps` even steps (each tone is a material of the town file). The foot and the top are the lowest and the highest ground within `reach`.
    One value from the foot of a cliff to its top read as a model of painted card (the critic of the ground's refit, 2026-12-14)."""
    from scipy.ndimage import maximum_filter, minimum_filter
    s = L.BEDS['shade']
    if 'relief' not in _CACHE:
        k = 2 * int(s['reach'] / T.RES) + 1
        _CACHE['relief'] = (minimum_filter(H, k), maximum_filter(H, k))
    lo, hi = (at_grid(f, mid[:, 0], mid[:, 1]) for f in _CACHE['relief'])
    rel = np.clip((mid[:, 2] - lo) / np.maximum(hi - lo, s['least']), 0.0, 1.0)
    rel = np.round(rel * (s['steps'] - 1)) / (s['steps'] - 1)
    return s['foot'] + (s['top'] - s['foot']) * rel


EPS = 0.01      # m of level: a corner this near a level is taken to lie on it, so no sliver is cut off beside it (the faces of the cliffs are drawn on the levels
#                 already, parts/cliffs.py); its push is reckoned at that level, a centimetre off


def slice_levels(tris, lev, at):
    """The triangles (n, 3, 3) with the levels of their corners `lev` (n, 3), cut at every level of `at`: a triangle that a level crosses becomes three, one on
    one side and two on the other. The point where a level crosses an edge is reckoned from the edge's two ends in one order (the lower in x, y, z first), so
    two triangles that share the edge make the very same point. A corner on a level is on the side above it. (tris, lev)"""
    for L_ in at:
        lev = np.where(np.abs(lev - L_) < EPS, L_, lev)                              # a corner on the level is on it: no sliver is cut off beside it
        hit = (lev.max(1) > L_) & (lev.min(1) < L_)
        if not hit.any():
            continue
        above = lev >= L_
        n_above = above.sum(1)
        t, lv, ab = tris[hit], lev[hit], above[hit]
        lone = np.where(n_above[hit] == 1, np.argmax(ab, 1), np.argmin(ab, 1))      # the corner alone on its side
        order = (lone[:, None] + np.arange(3)[None, :]) % 3                         # turned so that it is the first: the winding is kept
        t = np.take_along_axis(t, order[:, :, None], 1)
        lv = np.take_along_axis(lv, order, 1)
        q1, q2 = crossing(t[:, 0], t[:, 1], lv[:, 0], lv[:, 1], L_), crossing(t[:, 0], t[:, 2], lv[:, 0], lv[:, 2], L_)
        p0, p1, p2 = t[:, 0], t[:, 1], t[:, 2]
        ql = np.full(len(t), L_)
        new = np.concatenate([np.stack([p0, q1, q2], 1), np.stack([q1, p1, p2], 1), np.stack([q1, p2, q2], 1)])
        nl = np.concatenate([np.stack([lv[:, 0], ql, ql], 1), np.stack([ql, lv[:, 1], lv[:, 2]], 1), np.stack([ql, lv[:, 2], ql], 1)])
        tris, lev = np.concatenate([tris[~hit], new]), np.concatenate([lev[~hit], nl])
    return tris, lev


def crossing(a, b, la, lb, level):
    """The point where `level` crosses each edge a-b (levels la, lb), reckoned from the lower end of the edge (lexical order of x, y, z)."""
    swap = (a[:, 0] > b[:, 0]) | ((a[:, 0] == b[:, 0]) & ((a[:, 1] > b[:, 1]) | ((a[:, 1] == b[:, 1]) & (a[:, 2] > b[:, 2]))))
    a2, b2 = np.where(swap[:, None], b, a), np.where(swap[:, None], a, b)
    la2, lb2 = np.where(swap, lb, la), np.where(swap, la, lb)
    f = (level - la2) / (lb2 - la2)
    return a2 + (b2 - a2) * f[:, None]


SLIVER = 2e-6   # m^2, twice a triangle's area: a drawn triangle thinner than this is left out (in the game's 32-bit floats it may turn over; Blender drops it)


def keys(p):
    """A point to the 0.01 mm, to know it again in another triangle."""
    return [tuple(q) for q in np.round(p.reshape(-1, 3), 5).tolist()]


def rim(tris):
    """The points on the outline of a set of triangles: the ends of the edges that only one of them has. A set of the keys of those points."""
    k = keys(tris)
    count = {}
    for n in range(len(tris)):
        for a, b in ((0, 1), (1, 2), (2, 0)):
            e = (k[3 * n + a], k[3 * n + b])
            e = e if e[0] <= e[1] else (e[1], e[0])
            count[e] = count.get(e, 0) + 1
    return {p for e, c in count.items() if c == 1 for p in e}


def steep(slope):
    """How much of the beds rock of this slope (degrees) shows: none under BEDS gentle[0], all over gentle[1]. On gentle rock the levels cross the ground's
    cells of 0.5 m at a slant, and the beds cut them into a saw of facets (the mule road, the market: round 2 of game shots)."""
    return T.smooth(*L.BEDS['gentle'], slope)


def normal(p, H):
    """The ground's normal blurred over BEDS normal_blur m at points p (n, 3), and its slope in degrees."""
    Hb = gaussian_filter(H, L.BEDS['normal_blur'] / T.RES)
    gy, gx = np.gradient(Hb, T.RES)
    n = np.stack([at_grid(-gx, p[:, 0], p[:, 1]), at_grid(-gy, p[:, 0], p[:, 1]), np.ones(len(p))], 1)
    slope = np.degrees(np.arccos(1.0 / np.linalg.norm(n, axis=1)))
    return n / np.linalg.norm(n, axis=1, keepdims=True), slope


def push(p, lev, outline, H, clear=None):
    """How far each point p (n, 3) of the drawn rock moves: (n, 3) the offsets, along the ground's normal by the push of its level, grown in from the rock's
    outline (`outline`: the points on it, (n,) bool) and by `clear` (a grid of 0 to 1: built_clear)."""
    b = L.BEDS
    n, slope = normal(p, H)
    br = breaks()
    d = np.interp(lev, br[:, 0], br[:, 1]) * steep(slope)
    if clear is not None:
        d *= at_grid(clear, p[:, 0], p[:, 1])
    if outline.any():
        dist, _ = cKDTree(p[outline]).query(p)
        d *= T.smooth(0.0, b['rim'], dist)
    return n * d[:, None]


def bedded(ground, rocky, faces, H, art=None, clear=None):
    """The rock as drawn, and the drawn ground that meets it. `ground`: the ground's triangles (n, 3, 3); `rocky`: those the rock draws (a mask); `faces`: the
    rock faces of the cliffs (m, 3, 3); `art`: for points, whether an area of art draws the rock there itself (left out here); `clear`: push. Returns (rock triangles, their
    colours, the ground's other triangles), the ground's triangles that have an edge on the rock's outline split at the rock's points on it, so the two share
    every vertex (no T-junction)."""
    art = (lambda pts: np.zeros(len(pts), bool)) if art is None else art
    plan = np.concatenate([ground[rocky & ~art(ground.mean(axis=1))], faces[~art(faces.mean(axis=1))]]).astype(np.float64)
    if not len(plan):
        return np.zeros((0, 3, 3)), np.zeros((0, 3)), ground[~rocky]
    lev = level_of(plan)
    br = breaks()[:, 0]
    tris, lev = slice_levels(plan, lev, br[(br > lev.min()) & (br < lev.max())])
    area = np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
    tris, lev = tris[area > 1e-12], lev[area > 1e-12]                      # (the third triangle of a cut through a corner has no area)
    edge = rim(tris)
    p = tris.reshape(-1, 3)
    on = np.array([k in edge for k in keys(p)])
    moved = (p + push(p, lev.reshape(-1), on, H, clear)).reshape(-1, 3, 3)
    nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    colour = band_colour(lev.mean(1), np.degrees(np.arccos(np.clip(np.abs(nrm[:, 2]) / np.linalg.norm(nrm, axis=1), 0.0, 1.0))))
    colour = colour * foot_to_top(tris.mean(1), H)[:, None]
    keep = np.linalg.norm(np.cross(moved[:, 1] - moved[:, 0], moved[:, 2] - moved[:, 0]), axis=1) > SLIVER
    _u, first = np.unique(np.round(p[on], 5), axis=0, return_index=True)          # each point of the outline once (two a hair apart are one)
    return moved[keep], colour[keep], tee(ground[~rocky].astype(np.float64), p[on][first])


def built_clear(t):
    """A grid of how far the beds may stand out: 0 on a way's cells (paved, a stair, a square, the quay) and a house's, all beyond BEDS `way` and `house` m
    (from, to) of them. Beds standing out at full beside a way or a wall stood as spikes and slabs at the path's edge, through a plinth and over the
    hand-made rock of the slipway (the whole-map check, 2026-12-13). Where it is 0 the ground is not drawn as beds at all but by the terrain's shader (island_rock): drawn flat on the plan's
    surface the beds still showed the ground's cells as plates, where the shader's smooth normals had shown a bank."""
    b = L.BEDS
    return T.off(t['lane'] | t['quay'], b['way']) * T.off(t['footprint'], b['house'])


def island_rock(t, gv, kinds, art):
    """The island's rock as drawn: (rocky, rock, colour, ground). `gv`: the ground's triangles (ground.triangles); `rocky`: those the rock draws over, the
    colliders under it (ground.drawn_as_rock by the map of the kinds `kinds`); `rock`, `colour`: the beds over them and over the faces of the cliffs; `ground`:
    the ground's other triangles, split where they meet the rock (bedded). `art`: for points (n, 2 or 3), whether an area of art draws its own rock there
    (world.in_art_ground): the beds leave it out."""
    gv = np.asarray(gv, np.float64)
    rocky = G.drawn_as_rock(kinds, gv)
    clear = built_clear(t)
    p = gv.reshape(-1, 3)
    rocky &= art(gv.mean(axis=1)) | ((steep(normal(p, t['Hc'])[1]) * at_grid(clear, p[:, 0], p[:, 1])).reshape(-1, 3) > 0).any(1)  # gentle rock and the rock
    rock, colour, ground = bedded(gv, rocky, np.asarray(t['cliffs']['tris'], np.float64), t['Hc'], art, clear)          # beside a way: ground, by the shader
    keep = np.linalg.norm(np.cross(ground[:, 1] - ground[:, 0], ground[:, 2] - ground[:, 0]), axis=1) > SLIVER      # a fan over points in a line has
    return rocky, rock, colour, ground[keep]                                                                     # some with no area


def tee(tris, pts):
    """The triangles (n, 3, 3) with points of `pts` inside one of their edges (not at its ends) as fans from their middle over their corners and those points,
    so that they share those points as vertices with the rock beside them."""
    if not len(pts):
        return tris
    tree = cKDTree(pts)
    out, fans = [], []
    hits = np.zeros(len(tris), bool)
    for e, (a, b) in enumerate(((0, 1), (1, 2), (2, 0))):
        mid = (tris[:, a] + tris[:, b]) / 2
        half = np.linalg.norm(tris[:, b] - tris[:, a], axis=1) / 2
        hits |= np.array([len(r) > 0 for r in tree.query_ball_point(mid, half + 1e-6)])
    out.append(tris[~hits])
    for t in tris[hits]:
        ring = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ring.append(t[a])
            ab = t[b] - t[a]
            ln = np.linalg.norm(ab)
            on = []
            for q in pts[tree.query_ball_point((t[a] + t[b]) / 2, ln / 2 + 1e-6)]:
                f = np.dot(q - t[a], ab) / (ln * ln)
                if 1e-6 < f < 1 - 1e-6 and np.linalg.norm(t[a] + ab * f - q) < 1e-5:
                    on.append((f, q))
            ring += [q for _f, q in sorted(on, key=lambda x: x[0])]
        if len(ring) == 3:
            out.append(t[None])
            continue
        m = t.mean(0)
        fans.append(np.array([(m, ring[k], ring[(k + 1) % len(ring)]) for k in range(len(ring))]))
    return np.concatenate(out + fans)
