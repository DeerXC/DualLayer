"""The rock faces of the cliffs (docs/DESIGN.md 7.13): the ground's cliffs are not drawn in the grid of 0.5 m cells (a sheet of thin
stretched triangles with a saw-tooth top), but as faces of their own, built from lines of equal height: beds of rock of land.CLIFF['bed'] that dip a little to
the east, lighter and darker, each with a dark seam at its foot, set back into the rock. The height field keeps the cliffs (the plan, the finds, the tests read
it); only the drawn ground leaves them out, and the face fills the hole it leaves, sharing every vertex of its edge.

    region      the cells of the cliffs: steep ground of some height, off the ways, the houses, the terraces and the sea
    faces       the faces as triangles, and the points of their edge that lie on an edge of the ground (ground.triangles splits the ground there)
    rock_faces  the faces as solids of role rock

How a face is made: every line of equal height of a bed's foot and of its seam's top is drawn over the cells of the cliff (on the grid, each point of such a
line lies on an edge of a cell, where the ground is a straight line, so its height is exact); the lines and the outline of the cells cut the cliff into bands,
each band is triangulated (a constrained Delaunay triangulation keeps the lines as edges), and each point gets the height of the ground where it lies. So a
triangle never crosses a bed: the faces are long facets along the beds, with no noise. The numbers are land.CLIFF.
"""
import numpy as np
import shapely
from scipy import ndimage as nd
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely.ops import unary_union
from skimage.measure import find_contours

from .. import land as L, terrain as T
from ..mesh import P
from .blocks import tone


def cell_corners(H):
    """The heights of the four corners of each cell [j, i]: (j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)."""
    return H[:-1, :-1], H[:-1, 1:], H[1:, 1:], H[1:, :-1]


def any_corner(m):
    """For each cell: whether any of its four corners is set in the mask m of the points of the grid."""
    return m[:-1, :-1] | m[:-1, 1:] | m[1:, 1:] | m[1:, :-1]


def cell_slope(H):
    """Degrees of the slope of each cell, from its corners."""
    a, b, c, d = cell_corners(H)
    gx = ((b - a) + (c - d)) / 2 / T.RES
    gy = ((d - a) + (c - b)) / 2 / T.RES
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def no_pinch(R):
    """R without two cells that touch only at a corner (their outline would pass twice through that point): the one to the north is taken out, until none is left."""
    R = R.copy()
    while True:
        p1 = R[:-1, :-1] & R[1:, 1:] & ~R[:-1, 1:] & ~R[1:, :-1]
        p2 = R[:-1, 1:] & R[1:, :-1] & ~R[:-1, :-1] & ~R[1:, 1:]
        if not (p1.any() or p2.any()):
            return R
        R[1:, 1:] &= ~p1
        R[1:, :-1] &= ~p2


def region(t, blds):
    """The cells of the cliffs, a mask [j, i] of the cells of the grid. A cliff is a group of cells steeper than `limit` (where the body cannot stand), grown
    over the steep ground round it (steeper than `edge` on the ground smoothed by `blur` cells: where the ground's map draws rock), that falls `drop` m or more
    and holds `cells` such cells. It keeps off the sea, the terraces (their walls are built), the cut of a cave, the ways (within `way` m) and the houses (within
    `house` m: where the ground meets a house is a step of its own, DESIGN 7.13)."""
    c = L.CLIFF
    H = t['Hc']
    seed = cell_slope(H) > c['limit']
    grow = cell_slope(gaussian_filter(H, c['blur'])) > c['edge']
    lane = nd.distance_transform_edt(~t['lane']) * T.RES < c['way']
    moved = (t['slide'][0] != 0) | (t['slide'][1] != 0)
    centres = (T.GX[:-1, :-1] + T.RES / 2, T.GY[:-1, :-1] + T.RES / 2)
    houses = unary_union([b['poly'].buffer(c['house']) for b in blds])
    ok = ((np.minimum.reduce(cell_corners(H)) > c['above']) & ~any_corner(t['terraced'] | t['hole'] | moved | lane | ~t['land']) &
          ~shapely.contains_xy(houses, *centres))
    R = no_pinch((seed | grow) & ok)
    lab, n = nd.label(R)
    if n == 0:
        return R
    ids = np.arange(1, n + 1)
    seeds = nd.sum(seed & R, lab, ids)
    drop = np.asarray(nd.maximum(np.maximum.reduce(cell_corners(H)), lab, ids)) - np.asarray(nd.minimum(np.minimum.reduce(cell_corners(H)), lab, ids))
    return np.isin(lab, ids[(seeds >= c['cells']) & (drop >= c['drop'])])


def outline(R):
    """The edges of the cells between a cell of R and one that is not, as segments ((x, y), (x, y)) on the grid."""
    Rp = np.pad(R, 1)
    jj, ii = np.nonzero(Rp[1:-1, 1:] != Rp[1:-1, :-1])          # on the line of points i, from row j to j + 1
    a = np.stack([T.X0 + ii * T.RES, T.Y0 + jj * T.RES], 1)
    out = [np.stack([a, a + [0.0, T.RES]], 1)]
    jj, ii = np.nonzero(Rp[1:, 1:-1] != Rp[:-1, 1:-1])          # on the line of points j, from column i to i + 1
    a = np.stack([T.X0 + ii * T.RES, T.Y0 + jj * T.RES], 1)
    out.append(np.stack([a, a + [T.RES, 0.0]], 1))
    return np.concatenate(out)


SNAP = 2e-3      # of a cell: a point this near a line of the grid is on it (a line of a bed that passes a millimetre from a point of the grid passes through it)


def on_grid(x, y, H):
    """(x, y, z) of points that lie on the edges of cells: a point on a line of the grid takes the height of the ground along that line (a straight line between
    two points of the grid, as the ground's triangles draw it), a point of the grid its own height exactly; any other point the bilinear height."""
    u = (x - T.X0) / T.RES
    v = (y - T.Y0) / T.RES
    ui, vi = np.rint(u), np.rint(v)
    on_u, on_v = np.abs(u - ui) < SNAP, np.abs(v - vi) < SNAP
    x = np.where(on_u, T.X0 + ui * T.RES, x)                     # exactly on the grid, as the ground's vertices are
    y = np.where(on_v, T.Y0 + vi * T.RES, y)
    i0 = np.clip(np.where(on_u, ui, np.floor(u)).astype(int), 0, T.NX - 2)
    j0 = np.clip(np.where(on_v, vi, np.floor(v)).astype(int), 0, T.NY - 2)
    fu = np.where(on_u, 0.0, u - i0)
    fv = np.where(on_v, 0.0, v - j0)
    z = (H[j0, i0] * (1 - fu) * (1 - fv) + H[j0, i0 + 1] * fu * (1 - fv) + H[j0 + 1, i0] * (1 - fu) * fv + H[j0 + 1, i0 + 1] * fu * fv)
    z = np.where(on_u & on_v, H[j0, i0], z)
    return x, y, z


def lines(H, R):
    """The lines of equal height of the beds over the cells of R (the foot of each bed and the top of its seam), clipped to R, simplified within `simplify`."""
    c = L.CLIFF
    rows, cols = np.nonzero(R)
    j0, j1, i0, i1 = rows.min(), rows.max() + 2, cols.min(), cols.max() + 2
    f = (H + c['dip'] * T.GX)[j0:j1, i0:i1]
    out = []
    for k in range(int(np.floor(f.min() / c['bed'])), int(np.ceil(f.max() / c['bed'])) + 1):
        for level in (k * c['bed'], k * c['bed'] + c['seam']):
            for rc in find_contours(f, level):
                if len(rc) >= 2:
                    p = np.stack([T.X0 + (i0 + rc[:, 1]) * T.RES, T.Y0 + (j0 + rc[:, 0]) * T.RES], 1)
                    out.append(shapely.LineString(p).simplify(c['simplify']))
    return out


def faces(t, blds):
    """The rock faces: dict of cells (the mask of region), tris (N, 3, 3) and colour (N, 3) of their triangles, and cuts: for each edge of the ground on the
    outline of the cliffs, as the sorted pair of the numbers of its two points of the grid (j * NX + i), the points of the faces that lie inside it."""
    c = L.CLIFF
    H = t['Hc']
    R = region(t, blds)
    empty = dict(cells=R, tris=np.zeros((0, 3, 3)), colour=np.zeros((0, 3)), cuts={})
    if not R.any():
        return empty
    j, i = np.nonzero(R)
    cells = shapely.coverage_union_all(shapely.box(T.X0 + i * T.RES, T.Y0 + j * T.RES, T.X0 + (i + 1) * T.RES, T.Y0 + (j + 1) * T.RES))
    edge = outline(R)
    inside = shapely.intersection(shapely.MultiLineString(lines(H, R)), cells)
    bands = [p for p in shapely.get_parts(shapely.polygonize(shapely.get_parts(unary_union([inside, shapely.MultiLineString(list(edge))]))))
             if shapely.contains(cells, shapely.point_on_surface(p))]
    rock = P['rock']
    gy, gx = np.gradient(H, T.RES)
    tris, colour = [], []
    for band in bands:
        x, y, z = on_grid(*shapely.get_coordinates(shapely.point_on_surface(band)).T, H)
        level = (z + c['dip'] * x)[0] / c['bed']
        k = int(np.floor(level))
        col = tone(rock, c['tone']['seam'] if (level - k) * c['bed'] < c['seam'] else c['tone']['beds'][k % len(c['tone']['beds'])])
        tri = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(band)).tolist()).reshape(-1, 4, 2)[:, :3]
        x, y, z = on_grid(tri[..., 0], tri[..., 1], H)
        tri = np.stack([x, y, z], -1)
        same = (tri[:, 0, :2] == tri[:, 1, :2]).all(1) | (tri[:, 1, :2] == tri[:, 2, :2]).all(1) | (tri[:, 2, :2] == tri[:, 0, :2]).all(1)
        tris.append(tri[~same])                                # (two points a hair apart that are one point of the grid: a sliver with no area)
        colour.append(np.broadcast_to(col, (int((~same).sum()), 3)))
    tris, colour = np.concatenate(tris), np.concatenate(colour)
    cuts = cut_points(tris, R)
    tris, colour = split_flats(tris, H, colour)
    tris = recess(tris, cuts, edge, gx, gy)
    return dict(cells=R, tris=tris, colour=colour, cuts=cuts)


def cut_points(tris, R):
    """The points of the faces that lie inside an edge of the outline of R (not at its ends), by that edge: {(a, b): [(x, y, z)]}, a < b the numbers of
    the two points of the grid that end it."""
    p = tris.reshape(-1, 3)
    u, v = (p[:, 0] - T.X0) / T.RES, (p[:, 1] - T.Y0) / T.RES
    on_u, on_v = np.abs(u - np.rint(u)) < SNAP, np.abs(v - np.rint(v)) < SNAP
    Rp = np.pad(R, 1)
    cuts = {}
    for k in np.flatnonzero(on_u ^ on_v):
        if on_u[k]:                                            # on the line of points i, between rows j and j + 1: the cells (j, i - 1) and (j, i)
            i, j = int(np.rint(u[k])), int(np.floor(v[k]))
            if Rp[j + 1, i] == Rp[j + 1, i + 1]:
                continue
            a, b = j * T.NX + i, (j + 1) * T.NX + i
        else:                                                  # on the line of points j, between columns i and i + 1: the cells (j - 1, i) and (j, i)
            i, j = int(np.floor(u[k])), int(np.rint(v[k]))
            if Rp[j, i + 1] == Rp[j + 1, i + 1]:
                continue
            a, b = j * T.NX + i, j * T.NX + i + 1
        pts = cuts.setdefault((a, b), {})
        pts[(round(p[k, 0], 6), round(p[k, 1], 6))] = tuple(p[k])
    return {e: list(pts.values()) for e, pts in cuts.items()}


def split_flats(tris, H, colour):
    """A triangle whose three corners lie on one line of a bed is level (it cuts across a bend of the line): one larger than `flat` m^2 is split in three at its
    middle, which takes the height of the ground there, so that no level shelf stands in a cliff for the body to climb. (tris, colour)"""
    c = L.CLIFF
    z = tris[..., 2]
    e1, e2 = tris[:, 1, :2] - tris[:, 0, :2], tris[:, 2, :2] - tris[:, 0, :2]
    area = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    flat = (z.max(1) - z.min(1) < 1e-3) & (area > c['flat'])
    if not flat.any():
        return tris, colour
    m = tris[flat].mean(1)
    _x, _y, mz = on_grid(m[:, 0] + 1e-4, m[:, 1] + 1e-4, H)        # (off the lines of the grid: the bilinear height)
    m[:, 2] = mz
    a, b, cc = tris[flat, 0], tris[flat, 1], tris[flat, 2]
    new = np.concatenate([np.stack([a, b, m], 1), np.stack([b, cc, m], 1), np.stack([cc, a, m], 1)])
    return np.concatenate([tris[~flat], new]), np.concatenate([colour[~flat], np.tile(colour[flat], (3, 1))])


def recess(tris, cuts, edge, gx, gy):
    """The top of each seam set back `recess` m into the rock (uphill, level) where the rock is a cliff (faded in from `edge` to `limit` degrees), so that the bed
    over it stands a little proud and casts a line of shadow. A point
    on the outline of the cliffs (`cuts`, the ends of the segments of `edge`) stays where it is: it is a vertex of the ground."""
    c = L.CLIFF
    p = tris.reshape(-1, 3).copy()
    level = (p[:, 2] + c['dip'] * p[:, 0] - c['seam']) / c['bed']
    fixed = {(round(q[0], 6), round(q[1], 6)) for pts in cuts.values() for q in pts} | {(round(x, 6), round(y, 6)) for x, y in edge.reshape(-1, 2)}
    sel = (np.abs(level - np.rint(level)) < 1e-6) & np.array([(round(x, 6), round(y, 6)) not in fixed for x, y in p[:, :2]])
    u, v = (p[sel, 0] - T.X0) / T.RES, (p[sel, 1] - T.Y0) / T.RES
    g = np.stack([map_coordinates(gx, [v, u], order=1), map_coordinates(gy, [v, u], order=1)], 1)
    steep = np.degrees(np.arctan(np.linalg.norm(g, axis=1)))
    k = T.smooth(c['edge'], c['limit'], steep)[:, None]          # only on the cliff itself: on gentler rock the push folded the face over its neighbours
    p[sel, :2] += g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9) * c['recess'] * k
    return p.reshape(-1, 3, 3)


def rock_faces(mesh, cliffs, pick):
    """The faces as solids of role rock, in both moments: the body stands where they are gentle enough, and is stopped where they are not. `pick`: which
    of the faces (a mask)."""
    with mesh.part('rock', True):
        for tri, col, on in zip(cliffs['tris'], cliffs['colour'], pick):
            if not on:
                continue
            mesh.tri(tuple(map(float, tri[0])), tuple(map(float, tri[1])), tuple(map(float, tri[2])), tuple(map(float, col)))
