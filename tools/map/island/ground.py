"""The ground as something to draw: the map of its kinds, and its triangles (docs/DESIGN.md 7.13).

The colour of the ground is not in its triangles. The generator writes a map of the kinds of ground (`kinds`: grass, rock, the walls of the terraces, sand, earth,
paving, the stone of a stair, the quay) at land.GROUND['texel'] metres a texel into the town file, and the terrain's shader draws each kind's colour and cuts the edges
between kinds like a brush (shaders/models.hlsl GroundAlbedo). A colour for each triangle made every edge between two kinds the staircase of the 0.5 m cells.

A cell is two triangles split along its shorter diagonal. Level cells of one height (the quay, the squares, the roofs of the terraces, the sea bed) are merged into
rectangles, so the ground costs a fraction of its cells: the ground of the island is about half level.
"""
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from shapely import contains_xy
from shapely.geometry import LineString, Point, box

from . import carve, land as L, terrain as T

SQUARE_PAVED = box(3.5, -9.2, 26.5, -3.2)                 # the market square, paved
CHURCH_PAVED = ((-33.0, 4.0), 7.5)                         # the church square, paved: centre, radius
RING = 5.5                                                 # the ground is drawn this far out from the coast: there the sea bed is level (terrain.SEA_FLOOR)
KIND = {k: i for i, k in enumerate(L.GROUND['kinds'])}    # the number of each kind in the map


def way_masks(t):
    """Cells under a stair and cells under paving, from the ways of the plan (and the squares)."""
    paved = np.zeros(t['Hc'].shape, bool); stairm = np.zeros(t['Hc'].shape, bool)
    for w in t['ways']:
        if w.get('underground'):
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
    steep, the walls of the terraces, sand under the tide line, the earth paths, paving (the other ways and the squares), the quay, the stone of the stairs."""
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
    k[(at_texels(t['terraced']) > 0.5) & (at_texels(slope) > g['wall_slope'])] = KIND['wall']
    k[at_texels(H) < g['sand_under']] = KIND['sand']

    def paint(shape, kind):
        """The texels inside a shapely shape take a kind (only those of its bounding box are tested)."""
        minx, miny, maxx, maxy = shape.bounds
        win = (slice(max(0, int((miny - T.Y0) / s)), max(0, int((maxy - T.Y0) / s) + 2)), slice(max(0, int((minx - T.X0) / s)), max(0, int((maxx - T.X0) / s) + 2)))
        k[win][contains_xy(shape, XF[win], YF[win])] = KIND[kind]

    ways = [w for w in t['ways'] if not w.get('underground')]
    missing = set(g['earth']) - {w['id'] for w in ways}
    if missing:
        raise ValueError('land.GROUND earth names ways that are not in the plan: %s' % sorted(missing))
    for w in ways:                                   # earth: a little narrower than its way
        if w['id'] in g['earth']:
            paint(LineString(w['p']).buffer(w['w'] / 2 - g['earth_narrower']), 'earth')
    for w in ways:                                   # paving: every other way that is not a stair, a little wider than the way
        if w['id'] not in g['earth'] and w['kind'] != 'stair':
            paint(LineString(w['p']).buffer(w['w'] / 2 + g['pave_wider']), 'paving')
    (cx, cy), r = CHURCH_PAVED
    paint(SQUARE_PAVED, 'paving'); paint(Point(cx, cy).buffer(r), 'paving')
    k[carve.quay_at(XF, YF)] = KIND['quay']
    for w in ways:                                   # the stone of a stair, over everything
        if w['id'] not in g['earth'] and w['kind'] == 'stair':
            paint(LineString(w['p']).buffer(w['w'] / 2 + g['pave_wider']), 'stair')
    return k


def brushes(kinds):
    """How far the shader may move the edge at each texel, in whole centimetres (uint8 [iy, ix]): the smallest land.BRUSH of the kinds within reach of it (the largest
    brush and a texel). Each side of an edge then has the same brush, the smaller of its two kinds: the edge of a stair moves 4 cm into the grass and 4 cm into the
    stair. Had the shader taken the brush of the kind under each point, the grass beside a stair would reach 0.3 m into it and the stair only 4 cm into the grass."""
    s = L.GROUND['texel']
    reach = (max(L.BRUSH.values()) + s) / s                       # in texels
    out = np.full(kinds.shape, max(L.BRUSH.values()))
    for name, k in KIND.items():
        near = distance_transform_edt(kinds != k) <= reach
        out = np.where(near, np.minimum(out, L.BRUSH[name]), out)
    return np.rint(out * 100).astype(np.uint8)


def _greedy_rects(mask, key):
    """Rectangles (i0, i1, j0, j1) covering mask, each of one key: runs along x, then grown along y while the run below is the same."""
    ny, nx = mask.shape
    used = ~mask.copy()
    rects = []
    for j in range(ny):
        i = 0
        row_used = used[j]
        while i < nx:
            if row_used[i]:
                i += 1; continue
            k = key[j, i]; i1 = i
            while i1 + 1 < nx and not row_used[i1 + 1] and key[j, i1 + 1] == k:
                i1 += 1
            j1 = j
            while j1 + 1 < ny and not used[j1 + 1, i:i1 + 1].any() and (key[j1 + 1, i:i1 + 1] == k).all():
                j1 += 1
            used[j:j1 + 1, i:i1 + 1] = True
            rects.append((i, i1, j, j1))
            i = i1 + 1
    return rects


def triangles(t):
    """The ground as triangles for the cells within RING of land: (V, the cell of each triangle). Level cells of one height are merged."""
    H = t['Hc']
    near = (t['d_out'] < RING)[:-1, :-1] & ~t['hole'][:-1, :-1]      # (a cell is taken out when its first corner is: the mouth of the cave, the stairwell of the crypt)
    z00 = H[:-1, :-1]; z10 = H[:-1, 1:]; z11 = H[1:, 1:]; z01 = H[1:, :-1]
    level = near & (np.maximum.reduce([z00, z10, z11, z01]) - np.minimum.reduce([z00, z10, z11, z01]) < 1e-4)
    key = np.rint(z00 * 50).astype(np.int64)                         # one key per height (2 cm)
    V, cell = [], []
    for (i0, i1, j0, j1) in _greedy_rects(level, np.where(level, key, -1)):
        x0 = T.X0 + i0 * T.RES; x1 = T.X0 + (i1 + 1) * T.RES; y0 = T.Y0 + j0 * T.RES; y1 = T.Y0 + (j1 + 1) * T.RES
        z = float(H[j0, i0])
        a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
        for tri in ((a, b, c), (a, c, d)):
            V.append(tri); cell.append(j0 * T.NX + i0)
    iy, ix = np.nonzero(near & ~level)
    za = H[iy, ix]; zb = H[iy, ix + 1]; zc = H[iy + 1, ix + 1]; zd = H[iy + 1, ix]
    x0 = T.X0 + ix * T.RES; y0 = T.Y0 + iy * T.RES; x1 = x0 + T.RES; y1 = y0 + T.RES
    A = np.stack([x0, y0, za], 1); Bq = np.stack([x1, y0, zb], 1); Cq = np.stack([x1, y1, zc], 1); D = np.stack([x0, y1, zd], 1)
    split = np.abs(za - zc) < np.abs(zb - zd)
    t1 = np.where(split[:, None, None], np.stack([A, Bq, Cq], 1), np.stack([A, Bq, D], 1))
    t2 = np.where(split[:, None, None], np.stack([A, Cq, D], 1), np.stack([Bq, Cq, D], 1))
    flat_v = np.array(V, np.float32).reshape(-1, 3, 3)
    V_all = np.concatenate([flat_v, t1.astype(np.float32), t2.astype(np.float32)])
    cell_all = np.concatenate([np.array(cell, np.int64), iy * T.NX + ix, iy * T.NX + ix])
    return V_all, cell_all
