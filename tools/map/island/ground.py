"""The ground as something to draw: the map of its kinds, and its triangles (docs/DESIGN.md 7.13).

The colour of the ground is not in its triangles. The generator writes a map of the kinds of ground (`kinds`: grass, rock, the walls of the terraces, sand, earth,
paving, the stone of a stair, the quay) at land.GROUND['texel'] metres a texel into the town file, and the terrain's shader draws each kind's colour and cuts the edges
between kinds like a brush (shaders/models.hlsl GroundAlbedo). A colour for each triangle made every edge between two kinds the staircase of the 0.5 m cells.

The triangles follow the ground (docs/DESIGN.md 7.13): a quadtree over the grid of heights keeps a square of 2, 4 ... land.MESH['top'] cells
whole where every point of the grid in it lies within land.MESH['error'] of two triangles across its corners, and splits it into four where not. No square lies
beside one less than half its size (a restricted quadtree), and a square beside smaller ones takes the midpoints of those sides and is drawn as a fan from its
centre, so every edge is shared by exactly two triangles: no crack, and no vertex in the middle of another triangle's edge (a T-junction).
"""
import numpy as np
import shapely
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, map_coordinates
from shapely import contains_xy
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring, unary_union
from shapely.strtree import STRtree

from . import carve, land as L, spec, terrain as T
from .solids import beacon

SQUARE_PAVED = box(*L.PAVED['square'])                     # the market square, paved
CHURCH_PAVED = L.PAVED['church']                           # the church square, paved: centre, radius
WALL_LEAN = 0.004                                          # metres a metre of height: the lean of the walls of a cut under a flight (under_flights)
RING = L.SEA_RING                                          # the ground is drawn this far out from the coast
KIND = {k: i for i, k in enumerate(L.GROUND['kinds'])}    # the number of each kind in the map


def way_masks(t):
    """Cells under a stair and cells under paving, from the ways of the plan (and the squares)."""
    paved = np.zeros(t['Hc'].shape, bool); stairm = np.zeros(t['Hc'].shape, bool)
    for w in t['ways']:
        if w.get('aloft'):
            continue
        ls = LineString(w['p']).buffer(w['w'] / 2 + 0.15)
        win = T.window(ls.bounds)
        (stairm if w['kind'] == 'stair' else paved)[win] |= contains_xy(ls, T.GX[win], T.GY[win])
    (cx, cy), r = CHURCH_PAVED
    paved |= contains_xy(SQUARE_PAVED, T.GX, T.GY) | (((T.GX - cx) ** 2 + (T.GY - cy) ** 2) < r * r) | t['quay']
    return paved, stairm


def texels():
    """(XF, YF): the centres of the texels of the map of kinds over land.BOX, arrays [iy, ix]: rows from the south, each row from the west."""
    s = L.GROUND['texel']
    nx = int(round((T.X1 - T.X0) / s)); ny = int(round((T.Y1 - T.Y0) / s))
    return np.meshgrid(T.X0 + (np.arange(nx) + 0.5) * s, T.Y0 + (np.arange(ny) + 0.5) * s)


def kinds(t):
    """The map of the kinds of ground: the number (KIND) of each texel's kind, uint8 [iy, ix]. Each rule paints over the ones before it: grass, rock where the ground is
    steep, grass on the gentle ground beside a way, the walls of the terraces, sand under the tide line, the earth paths, paving (the other ways, the courts and the squares), the quay, the stone of the stairs."""
    g = L.GROUND
    XF, YF = texels()
    s = g['texel']
    H = t['Hc']

    def at_texels(field):
        """A field of the grid of heights read at the centres of the texels, between its four nearest points (bilinear)."""
        return map_coordinates(np.asarray(field, float), ((YF - T.Y0) / T.RES, (XF - T.X0) / T.RES), order=1, mode='nearest')

    # the slope that says rock or grass is taken over metres (a rough slope alternated rock and grass cell by cell); the riser of a terrace is the ground's own slope
    gy, gx = np.gradient(gaussian_filter(H, g['slope_blur'] / T.RES), T.RES)
    smooth_slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    ly, lx = np.gradient(H, T.RES)
    slope = np.degrees(np.arctan(np.hypot(lx, ly)))
    k = np.full(XF.shape, KIND['grass'], np.uint8)
    k[at_texels(smooth_slope) > g['rock_slope']] = KIND['rock']
    # the slope of the cell that holds the texel: read between the points of the grid, the foot of a wall took half of the wall's slope
    own = np.pad(T.cell_slope(H), ((0, 1), (0, 1)))[np.clip(((YF - T.Y0) / T.RES).astype(int), 0, H.shape[0] - 1), np.clip(((XF - T.X0) / T.RES).astype(int), 0, H.shape[1] - 1)]
    verge = distance_transform_edt(~t['lane']) * T.RES < g['verge']
    k[(k == KIND['rock']) & (at_texels(verge) > 0.5) & (own < g['rock_slope'])] = KIND['grass']
    k[(at_texels(t['terraced']) > 0.5) & (at_texels(slope) > g['wall_slope'])] = KIND['wall']
    if 'terrace_walls' in t:                         # a step where no wall stands (beside a way that cut it) is a bank of grass: in the wall's grey it was a dark ribbon beside the olive path
        built = unary_union([LineString(pc['p']).buffer(g['wall_reach'], cap_style='flat') for pc in t['terrace_walls']])
        iy, ix = np.nonzero(k == KIND['wall'])
        bare = ~contains_xy(built, XF[iy, ix], YF[iy, ix])
        k[iy[bare], ix[bare]] = KIND['grass']
    k[at_texels(H) < g['sand_under']] = KIND['sand']

    def paint(shape, kind):
        """The texels inside a shapely shape take a kind (only those of its bounding box are tested)."""
        if shape.is_empty:
            return
        minx, miny, maxx, maxy = shape.bounds
        win = (slice(max(0, int((miny - T.Y0) / s)), max(0, int((maxy - T.Y0) / s) + 2)), slice(max(0, int((minx - T.X0) / s)), max(0, int((maxx - T.X0) / s) + 2)))
        k[win][contains_xy(shape, XF[win], YF[win])] = KIND[kind]

    ways = [w for w in t['ways'] if not w.get('aloft')]
    missing = set(g['earth'] + g['lanes']) - {w['id'] for w in ways}
    if missing:
        raise ValueError('land.GROUND names ways that are not in the plan: %s' % sorted(missing))
    for w in ways:                                   # earth: a little narrower than its way
        if w['id'] in g['earth']:
            paint(LineString(w['p']).buffer(w['w'] / 2 - g['earth_narrower']), 'earth')
    for w in ways:                                   # every other way that is not a stair, a little wider than the way: the sand of the lanes of the courts, the paving of the others
        if w['id'] not in g['earth'] and w['kind'] != 'stair':
            paint(LineString(w['p']).buffer(w['w'] / 2 + g['pave_wider']), 'lane' if w['id'] in g['lanes'] else 'paving')
    (cx, cy), r = CHURCH_PAVED
    paint(SQUARE_PAVED, 'paving'); paint(Point(cx, cy).buffer(r), 'paving')
    k[carve.quay_at(XF, YF)] = KIND['quay']
    for w in ways:                                   # the stone of a stair, over everything
        if w['id'] not in g['earth'] and w['kind'] == 'stair':
            stair = LineString(w['p'])
            stair = substring(stair, g['stair_ends'], stair.length - g['stair_ends'])           # not beyond its first and last stones, where it lay on the sand as a grey sheet
            paint(stair.buffer(w['w'] / 2 + g['pave_wider'], cap_style='flat', join_style='mitre'), 'stair')       # cut square at its ends: a round end lay before the first tread as a pale half disc
            for bank in g['banks']:                      # beside a bank the grass comes up to the steps: the stone past them ran down the slope in points
                paint(box(*bank).intersection(stair.buffer(w['w'] / 2 + g['pave_wider'])).difference(stair.buffer(w['w'] / 2 - g['bank_under'])), 'grass')
    for at in g['beside_steps']:
        paint(box(*at), 'lane')
    for at in g['before_doors']:
        paint(Polygon(at), 'paving')
    for c in L.COURTS.values():                 # beaten sand between the flags, up to the treads: the stone round the head of a stair lay in a court as a pale blotch
        paint(Polygon(c['at']), 'lane')
    if 'floors' in t:                                # the lighthouse's court: sand under and close round its flags alone, the ground past them stays the road's and the grass'
        court = Polygon(beacon.court_plan()).buffer(3.0)
        paint(unary_union([q for q, *_ in t['floors'][0] if court.contains(q)]).buffer(0.12), 'lane')
        mouth = spec.BEACON['paved']['mouth']
        paint(Polygon([beacon.tower_at(r, d, 0.0)[:2] for r, turn in ((spec.LIGHT['r0'], np.linspace(*mouth[:2], 7)), (mouth[2] - 1.0, np.linspace(*mouth[1::-1], 7))) for d in turn]), 'earth')
    (hx, hy), hw, hd = spec.HALL['c'], spec.HALL['w'], spec.HALL['d']                    # the floor of the hall is the ground itself: grass and rock showed along the foot of its walls
    paint(box(hx - hw / 2, hy - hd / 2, hx + hw / 2, hy + hd / 2), 'paving')
    if 'floors' in t:                                # the strips of grass at the houses of the courts
        paint(t['floors'][1], 'grass')
    if 'cliffs' in t:                                # the faces of the cliffs are drawn by this map (town): rock all over, whatever lies at their top
        cells = np.pad(t['cliffs']['cells'], ((0, 1), (0, 1)))
        k[cells[np.clip(((YF - T.Y0) / T.RES).astype(int), 0, cells.shape[0] - 1), np.clip(((XF - T.X0) / T.RES).astype(int), 0, cells.shape[1] - 1)]] = KIND['rock']
    for bank in [box(*bank) for bank in g['banks']] + [Polygon(filled) for filled in L.HOLLOWS['of']]:
        held = contains_xy(bank, XF, YF) & (k == KIND['rock'])
        k[held] = KIND['grass']
    if 'rock' in t:
        grass_at_foot(t, k, XF, YF)
    return k


def grass_at_foot(t, k, XF, YF):
    """Paints the strip of grass at the foot of the rock (land.GROUND `foot`) on the earth, the sand and the lanes of the map `k`. The grass (parts/grass.py) and the fallen stones
    (parts/boulders.py) grow and lie on it by their own rules."""
    f, s = L.GROUND['foot'], L.GROUND['texel']
    ground, skin = T.surface(t['Hc'], XF, YF), t['rock'].height(XF, YF)
    dist, (iy, ix) = distance_transform_edt(~((k == KIND['rock']) | (skin > ground + 0.1)), return_indices=True)
    foot = np.maximum(ground, skin)[iy, ix] - ground > f['above']                    # and not the brim over a drop
    lumps = gaussian_filter(np.random.default_rng(f['seed']).standard_normal(k.shape), f['size'] / s)
    wide = np.minimum(f['wide'] + f['wander'] * lumps / lumps.std(), f['most'])
    bare = np.isin(k, [KIND[name] for name in ('earth', 'sand', 'lane')])
    k[bare & foot & (wide > f['least']) & (dist * s <= wide)] = KIND['grass']


def drawn_as_rock(k, tris):
    """Which triangles of the ground (n, 3, 3; the island's axes) are rock that rocks may be set into (parts/beds.py, DESIGN 7.13): those whose middle the map of the
    kinds `k` draws as rock (the slope smoothed over metres, so ground of 25 to 35 degrees beside a cliff too: left to the shader it read as a smooth slope of
    the rock's colour), and those of grass steeper than a cliff's edge, but on the banks of land.GROUND. A way, a terrace's wall, the sand and the quay stay what the map draws them."""
    s = L.GROUND['texel']
    mid = tris.mean(axis=1)
    ix = np.clip(((mid[:, 0] - T.X0) / s).astype(int), 0, k.shape[1] - 1)
    iy = np.clip(((mid[:, 1] - T.Y0) / s).astype(int), 0, k.shape[0] - 1)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    steep = np.abs(n[:, 2]) < np.cos(np.radians(L.CLIFF['edge'])) * np.linalg.norm(n, axis=1)
    for x0, y0, x1, y1 in L.GROUND['banks']:
        steep &= ~((mid[:, 0] > x0) & (mid[:, 0] < x1) & (mid[:, 1] > y0) & (mid[:, 1] < y1))
    return (k[iy, ix] == KIND['rock']) | (steep & (k[iy, ix] == KIND['grass']))


def brushes(kinds, H=None):
    """How far the shader may move the edge at each texel, in whole centimetres (uint8 [iy, ix]): the smallest land.BRUSH of the kinds within reach of it (the largest
    brush and a texel). Each side of an edge then has the same brush, the smaller of its two kinds: the edge of a stair moves 4 cm into the grass and 4 cm into the
    stair. Had the shader taken the brush of the kind under each point, the grass beside a stair would reach 0.3 m into it and the stair only 4 cm into the grass."""
    s = L.GROUND['texel']
    reach = (max(L.BRUSH.values()) + s) / s                       # in texels
    out = np.full(kinds.shape, max(L.BRUSH.values()))
    for name, k in KIND.items():
        near = distance_transform_edt(kinds != k) <= reach
        out = np.where(near, np.minimum(out, L.BRUSH[name]), out)
    if H is not None:                                 # on steep ground an edge moved in plan runs metres up the face: a wedge of the other kind's colour
        gy, gx = np.gradient(H, T.RES)
        XF, YF = texels()
        slope = map_coordinates(np.degrees(np.arctan(np.hypot(gx, gy))), ((YF - T.Y0) / T.RES, (XF - T.X0) / T.RES), order=1, mode='nearest')
        out = np.where(slope > L.BRUSH_STEEP[0], np.minimum(out, L.BRUSH_STEEP[1]), out)
    return np.rint(out * 100).astype(np.uint8)


def worn(t, k):
    """Where the feet have worn the middle of a way (land.GROUND `worn`), bool [iy, ix]: on earth, paving and lanes, along the line of every way that is no stair. The shader draws
    it a tone lighter with a broken edge."""
    w, s = L.GROUND['worn'], L.GROUND['texel']
    XF, YF = texels()
    lumps = gaussian_filter(np.random.default_rng(w['seed']).standard_normal(k.shape), w['size'] / s)
    lumps /= lumps.std()
    out = np.zeros(k.shape, bool)
    for way in t['ways']:
        if way.get('aloft') or way['kind'] == 'stair':
            continue
        line = LineString(np.asarray(way['p'])[:, :2])
        x0, y0, x1, y1 = line.buffer(way['w']).bounds
        win = (slice(max(0, int((y0 - T.Y0) / s)), max(0, int((y1 - T.Y0) / s) + 2)), slice(max(0, int((x0 - T.X0) / s)), max(0, int((x1 - T.X0) / s) + 2)))
        off = shapely.distance(line, shapely.points(XF[win], YF[win]))
        out[win] |= off < way['w'] / 2 * (w['share'] + w['wander'] * lumps[win])
    return out & np.isin(k, [KIND[name] for name in ('earth', 'paving', 'lane')])


def _surface(corners, s):
    """The heights of the two triangles across the corners (a, b, c, d) of a square of s cells at its (s + 1) x (s + 1) points of the grid, [v, u], split along the
    diagonal over which the height changes less (as a single cell is)."""
    a, b, c, d = corners                                       # at (u, v) = (0, 0), (1, 0), (1, 1), (0, 1): u along x, v along y
    u = np.arange(s + 1)[None, :] / s; v = np.arange(s + 1)[:, None] / s
    if abs(a - c) < abs(b - d):                                # the diagonal a-c
        return np.where(u >= v, a + (b - a) * u + (c - b) * v, a + (c - d) * u + (d - a) * v)
    return np.where(u + v <= 1, a + (b - a) * u + (d - a) * v, c + (d - c) * (1 - u) + (b - c) * (1 - v))


def _allowed(P):
    """The error allowed for a square whose points of the grid have the heights P: land.MESH error, or sea_error when all of them lie under sea_under."""
    m = L.MESH
    return m['sea_error'] if P.max() < m['sea_under'] else m['error']


def _plain(H, whole, j, i, s):
    """True when the square of s cells whose first cell is [j, i] may be drawn whole (`whole`: the cells that may be in a square larger than one cell) and its
    two triangles are within the error allowed of every point of the grid in it."""
    if j + s > whole.shape[0] or i + s > whole.shape[1] or not whole[j:j + s, i:i + s].all():
        return False
    P = H[j:j + s + 1, i:i + s + 1]
    return np.abs(P - _surface((P[0, 0], P[0, s], P[s, s], P[s, 0]), s)).max() <= _allowed(P)


def _split(H, drawn, whole, j, i, s, out):
    """The squares (j, i, s) of the quadtree under the square at [j, i] of s cells, added to out: kept whole when plain, else split into four."""
    if j >= drawn.shape[0] or i >= drawn.shape[1]:
        return
    if s == 1:
        if drawn[j, i]:
            out.append((j, i, 1))
        return
    if _plain(H, whole, j, i, s):
        out.append((j, i, s))
        return
    h = s // 2
    for dj, di in ((0, 0), (0, h), (h, 0), (h, h)):
        _split(H, drawn, whole, j + dj, i + di, h, out)


def _sizes(squares, shape):
    """The side of the square that holds each cell, 0 where none does."""
    size = np.zeros(shape, np.int32)
    for j, i, s in squares:
        size[j:j + s, i:i + s] = s
    return size


def _beside(size, j, i, s):
    """The sizes of the squares along each side of the square (south, east, north, west) outside it: an array of s, or None at the edge of the grid."""
    ny, nx = size.shape
    return (size[j - 1, i:i + s] if j > 0 else None, size[j:j + s, i + s] if i + s < nx else None,
            size[j + s, i:i + s] if j + s < ny else None, size[j:j + s, i - 1] if i > 0 else None)


def _smaller_beside(size, j, i, s, than):
    """For each side (south, east, north, west): whether a square smaller than `than` cells lies beside it."""
    return [r is not None and ((r > 0) & (r < than)).any() for r in _beside(size, j, i, s)]


def _balance(squares, shape):
    """Split every square that lies beside one less than half its size, until none does (the restricted quadtree). (squares, the size map of _sizes)"""
    while True:
        size = _sizes(squares, shape)
        out, changed = [], False
        for j, i, s in squares:
            if s > 1 and any(_smaller_beside(size, j, i, s, s // 2)):
                h = s // 2
                out += [(j, i, h), (j, i + h, h), (j + h, i, h), (j + h, i + h, h)]
                changed = True
            else:
                out.append((j, i, s))
        squares = out
        if not changed:
            return squares, size


def _fan(j, i, s, finer):
    """The triangles of a square beside smaller ones, as points of the grid (j, i): a fan from its centre over its corners and the midpoints of the sides in
    `finer`, anticlockwise seen from above."""
    h = s // 2
    corners = ((j, i), (j, i + s), (j + s, i + s), (j + s, i))
    mids = ((j, i + h), (j + h, i + s), (j + s, i + h), (j + h, i))
    ring = []
    for k in range(4):
        ring.append(corners[k])
        if finer[k]:
            ring.append(mids[k])
    centre = (j + h, i + h)
    return [(centre, ring[k], ring[(k + 1) % len(ring)]) for k in range(len(ring))]


def _fan_error(H, j, i, s, tris):
    """The largest difference between the fan of a square and the points of the grid in it."""
    P = H[j:j + s + 1, i:i + s + 1]
    vv, uu = np.mgrid[0:s + 1, 0:s + 1].astype(float)
    worst = 0.0
    for tri in tris:
        (v0, u0), (v1, u1), (v2, u2) = [(p[0] - j, p[1] - i) for p in tri]
        det = (v1 - v0) * (u2 - u0) - (u1 - u0) * (v2 - v0)
        b1 = ((vv - v0) * (u2 - u0) - (uu - u0) * (v2 - v0)) / det
        b2 = ((v1 - v0) * (uu - u0) - (u1 - u0) * (vv - v0)) / det
        inside = (b1 >= -1e-9) & (b2 >= -1e-9) & (b1 + b2 <= 1 + 1e-9)
        z = P[v0, u0] + b1 * (P[v1, u1] - P[v0, u0]) + b2 * (P[v2, u2] - P[v0, u0])
        worst = max(worst, float(np.abs(z - P)[inside].max()))
    return worst


def squares(t):
    """The squares (j, i, s) of the mesh and, for each, its triangles as points of the grid. A fan is not the two triangles that _plain checked, so a square whose
    fan strays further than the error allowed is split and the quadtree balanced again, until none does."""
    H = t['Hc']
    drawn = (t['d_out'] < RING)[:-1, :-1] & ~t['hole'][:-1, :-1]     # (a cell is taken out when its first corner is: the cellar under its mound)
    rock = t['cliffs']['cells'] if 'cliffs' in t else np.zeros(drawn.shape, bool)
    drawn &= ~rock                                                     # the cliffs are faces of their own (parts/cliffs.py)
    whole = drawn & ~binary_dilation(rock, np.ones((3, 3), bool))     # a cell beside a cliff is a square of its own: the face shares its edges, and their points
    top = L.MESH['top']
    out = []
    for j in range(0, drawn.shape[0], top):
        for i in range(0, drawn.shape[1], top):
            _split(H, drawn, whole, j, i, top, out)
    while True:
        out, size = _balance(out, drawn.shape)
        kept, tris, again = [], [], False
        for j, i, s in out:
            finer = _smaller_beside(size, j, i, s, s)
            if not any(finer):
                a, b, c, d = (j, i), (j, i + s), (j + s, i + s), (j + s, i)
                if abs(H[a] - H[c]) < abs(H[b] - H[d]):               # along the diagonal over which the height changes less
                    tris.append([(a, b, c), (a, c, d)])
                else:
                    tris.append([(a, b, d), (b, c, d)])
                kept.append((j, i, s))
                continue
            fan = _fan(j, i, s, finer)
            if _fan_error(H, j, i, s, fan) > _allowed(H[j:j + s + 1, i:i + s + 1]):
                h = s // 2
                for dj, di in ((0, 0), (0, h), (h, 0), (h, h)):
                    _split(H, drawn, whole, j + dj, i + di, h, kept)
                again = True
                continue
            tris.append(fan)
            kept.append((j, i, s))
        out = kept
        if not again:
            return out, tris


def triangles(t):
    """The ground as triangles for the cells within RING of land, but the cliffs: (V, the first cell of the square that holds each triangle). Plain ground is
    drawn in larger squares; a vertex beside a wall of a terrace is moved in plan into the wall (t['slide']); a triangle with an edge on the outline of a cliff is
    split at the points of the rock face on that edge (`split`)."""
    H = t['Hc']
    sq, tris = squares(t)
    P = np.array([p for fan in tris for tri in fan for p in tri], np.int64).reshape(-1, 3, 2)     # (j, i) of each corner of each triangle
    DX, DY = t.get('slide', (np.zeros(H.shape), np.zeros(H.shape)))         # the vertices pulled into the walls of the terraces (parts/terraces.slide)
    V = np.stack([T.X0 + P[..., 1] * T.RES + DX[P[..., 0], P[..., 1]], T.Y0 + P[..., 0] * T.RES + DY[P[..., 0], P[..., 1]], H[P[..., 0], P[..., 1]]], -1)
    cell = np.repeat([j * T.NX + i for j, i, _s in sq], [len(fan) for fan in tris])
    if 'cliffs' in t and t['cliffs']['cuts']:
        V, cell = split(V, cell, P[..., 0] * T.NX + P[..., 1], t['cliffs']['cuts'])
    return V.astype(np.float32), cell


def under_flights(V, treads, deep):
    """The drawn ground cut out from under the flights of stairs (`treads`: the outline, the sides and the height of each, edges.flight_covers): (which triangles of V they cross, the
    triangles drawn in their place, the walls of the cut;
    those at the ends of a flight stand behind its risers and show only where a bank is higher). A tread is level with the ramp that the body walks at its middle only, so the ramp came through the back half
    of every tread. The part of a triangle under a tread lies `deep` under the ramp and under the tread, the rest stays on the triangle's plane. Two neighbours are cut
    at the same points of their common edge: no crack."""
    covers, sides, tops = zip(*treads)
    outline, tree = unary_union([c.buffer(0.01, join_style='mitre') for c in covers]).buffer(-0.01, join_style='mitre'), STRtree(covers)     # (a crack of some millimetres between two treads is no bank)
    beside = unary_union(sides).intersection(outline.boundary.buffer(0.012))
    shapely.prepare(outline)
    hit = shapely.area(shapely.intersection(shapely.polygons(V[..., :2].astype(np.float64)), outline)) > 1e-6
    if not hit.any():
        return hit, np.zeros((0, 3, 3)), np.zeros((0, 3, 3))
    out, edges = [], []
    for tri in V[hit].astype(np.float64):
        flat = Polygon(tri[:, :2])
        plane = np.linalg.solve(np.column_stack([tri[:, :2], np.ones(3)]), tri[:, 2])       # z = plane . (x, y, 1)
        lift = lambda xy: np.column_stack([xy, np.column_stack([xy, np.ones(len(xy))]) @ plane])
        faces = lambda part: [lift(np.asarray(f.exterior.coords)[:3]) for f in shapely.get_parts(shapely.constrained_delaunay_triangles(part))]
        out += faces(flat.difference(outline))
        for k in tree.query(flat):
            under = flat.intersection(covers[k])
            for low in faces(under):
                low[:, 2] = np.minimum(low[:, 2], tops[k]) - deep
                out.append(low)
            for piece in shapely.get_parts(under):
                if piece.geom_type == 'Polygon':
                    ring = lift(np.asarray(shapely.geometry.polygon.orient(piece).exterior.coords))    # anticlockwise: the cut lies left of each edge
                    edges += [(p, q, min(p[2], q[2], tops[k]) - deep) for p, q in zip(ring[:-1], ring[1:]) if np.hypot(*(q - p)[:2]) > 1e-6]
    a, b = np.array([p for p, _q, _foot in edges]), np.array([q for _p, q, _foot in edges])
    foot = np.array([f for _p, _q, f in edges])
    long = np.linalg.norm((b - a)[:, :2], axis=1)
    lines, rim = shapely.linestrings(np.stack([a[:, :2], b[:, :2]], 1)), outline.boundary.buffer(0.012)
    shapely.prepare(rim)
    near = np.flatnonzero(shapely.intersects(rim, lines))                                    # (asked first: it is quick, and to cut the others would give nothing)
    band = shapely.intersection(lines[near], rim)                                           # the stretches of each edge on the rim: the back of a step wider than
    pieces, of = shapely.get_parts(band, return_index=True)                                 # the next lies half inside, and left out whole it was a hole in the bank
    line = shapely.length(pieces) > 1e-9
    pieces, of = pieces[line], near[of[line]]
    ends = shapely.get_coordinates(pieces).reshape(-1, 2, 2)
    share = np.linalg.norm(ends - a[of, None, :2], axis=2) / long[of, None]
    whole = shapely.length(pieces) > long[of] - 1e-6
    keep = (shapely.length(pieces) > 0.03) | (whole & (shapely.distance(outline.boundary, shapely.points((a + b)[of, :2] / 2)) < 1e-6))       # (an edge that only crosses the rim is on it for a moment)
    share, of = np.sort(share[keep], axis=1), of[keep]
    a, b, foot = a[of] + (b - a)[of] * share[:, :1], a[of] + (b - a)[of] * share[:, 1:], foot[of]
    middle = shapely.points((a + b)[:, :2] / 2)
    at_end = shapely.distance(beside, middle) > 0.012
    along = (b - a)[:, :2] / np.linalg.norm((b - a)[:, :2], axis=1)[:, None]
    into = WALL_LEAN * np.stack([-along[:, 1], along[:, 0]], 1)                             # the foot leans into the cut: the ground is drawn from above. As far as the wall is high, or two
    behind = np.column_stack([-2.0 * into * at_end[:, None], np.zeros(len(a))])             # walls in one line, of two heights, would part in a hairline
    a, b = a + behind, b + behind
    a0, b0 = (np.column_stack([p[:, :2] + into * (p[:, 2] - foot)[:, None], foot]) for p in (a, b))
    walls = np.concatenate([np.stack([b0, a0, a], 1), np.stack([b0, a, b], 1)])             # seen from inside the cut
    return hit, np.array(out).reshape(-1, 3, 3), walls


def beside_walls(V, rules, cell):
    """The drawn ground beside the walls near the corners of the flights (`rules`: edges.bank_rules): (which triangles of V they reach, the finer triangles in their place). Each is cut in four until no edge
    is longer than `cell`, all of one size class alike, and its corners take the height of the rule, which is the ground's own at the rim."""
    hit = np.zeros(len(V), bool)
    flat = shapely.polygons(V[..., :2].astype(np.float64))
    for rule in rules:
        hit |= shapely.intersects(rule.near, flat)
    fine, of = V[hit].astype(np.float64), np.flatnonzero(hit)
    while len(fine) and np.linalg.norm((fine - np.roll(fine, 1, axis=1))[..., :2], axis=2).max() > cell:
        a, b, c = fine[:, 0], fine[:, 1], fine[:, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        fine, of = np.concatenate([np.stack(tri, 1) for tri in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]), np.tile(of, 4)
    was = fine[..., 2].copy()
    for rule in rules:
        fine[..., 2] = rule(fine[..., 0], fine[..., 1], fine[..., 2]).reshape(-1, 3)
    hit = np.bincount(of, np.abs(fine[..., 2] - was).max(axis=1) > 1e-3, len(V)) > 0                 # a triangle that nothing moved stays whole: its neighbour's corners on their edge lie on it
    return hit, fine[hit[of]]


def split(V, cell, ids, cuts):
    """The triangles with an edge in `cuts` (an edge on the outline of a cliff, by the numbers of its two points of the grid) as a fan from their middle over
    their corners and the points of the face on those edges, so that the ground and the face share every vertex (no T-junction, parts/cliffs.py). The middle of
    a flat triangle lies on it: the ground's surface is not changed. (V, cell)"""
    keys = [np.minimum(ids[:, a], ids[:, b]) * (T.NX * T.NY) + np.maximum(ids[:, a], ids[:, b]) for a, b in ((0, 1), (1, 2), (2, 0))]
    want = np.array([a * (T.NX * T.NY) + b for a, b in cuts], np.int64)
    hit = np.isin(keys[0], want) | np.isin(keys[1], want) | np.isin(keys[2], want)
    out_v, out_c = [V[~hit]], [cell[~hit]]
    for k in np.flatnonzero(hit):
        ring = []
        for e, (a, b) in enumerate(((0, 1), (1, 2), (2, 0))):
            ring.append(V[k, a])
            pts = cuts.get((min(ids[k, a], ids[k, b]), max(ids[k, a], ids[k, b])), [])
            ring += sorted((np.asarray(q) for q in pts), key=lambda q: np.hypot(*(q[:2] - V[k, a, :2])))
        mid = V[k].mean(0)
        out_v.append(np.array([(mid, ring[n], ring[(n + 1) % len(ring)]) for n in range(len(ring))]))
        out_c.append(np.full(len(ring), cell[k]))
    return np.concatenate(out_v), np.concatenate(out_c)
