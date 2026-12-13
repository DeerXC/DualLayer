"""The rock faces of the cliffs (docs/DESIGN.md 7.13): the ground's cliffs are not drawn in the grid of 0.5 m cells (a sheet of thin
stretched triangles with a saw-tooth top), but as faces of their own, built from the lines of the beds (parts/beds.py). The height field keeps the cliffs (the
plan, the finds, the tests read it); only the drawn ground leaves them out, and the face fills the hole it leaves, sharing every vertex of its edge. The faces
are the plan's surface of the rock: colliders, not drawn; parts/beds.py draws the beds over them.

    region      the cells of the cliffs: steep ground of some height, off the ways, the houses, the terraces and the sea
    faces       the faces as triangles, and the points of their edge that lie on an edge of the ground (ground.triangles splits the ground there)
    rock_faces  the faces as colliders of role rock

How a face is made: every line of a level of the beds (a bed's foot, its seam's top, the edges of its ledges: beds.breaks) is drawn over the cells of the cliff
(on the grid, each point of such a line lies on an edge of a cell, where the ground is a straight line, so its height is exact); the lines and the outline of
the cells cut the cliff into bands, each band is triangulated (a constrained Delaunay triangulation keeps the lines as edges), and each point gets the height
of the ground where it lies. So a triangle never crosses a level of the beds, and the drawn rock finds the faces already cut. The numbers are land.CLIFF.
"""
import numpy as np
import shapely
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from shapely.ops import unary_union
from skimage.measure import find_contours

from .. import land as L, terrain as T
from ..mesh import P
from . import beds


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
    """The lines of the beds over the cells of R (the levels of beds.breaks: a bed's foot, its seam's top, the edges of its ledges), clipped to R, simplified
    within `simplify`: the drawn rock is cut on the same levels (parts/beds.py), so it finds the face already cut."""
    c = L.CLIFF
    rows, cols = np.nonzero(R)
    j0, j1, i0, i1 = rows.min(), rows.max() + 2, cols.min(), cols.max() + 2
    f = beds.grid_level(H)[j0:j1, i0:i1]
    at = beds.breaks()[:, 0]
    out = []
    for level in at[(at > f.min()) & (at < f.max())]:
        for rc in find_contours(f, level):
            if len(rc) >= 2:
                p = np.stack([T.X0 + (i0 + rc[:, 1]) * T.RES, T.Y0 + (j0 + rc[:, 0]) * T.RES], 1)
                out.append(shapely.LineString(p).simplify(c['simplify']))
    return out


def faces(t, blds):
    """The rock faces: dict of cells (the mask of region), tris (N, 3, 3) of their triangles, and cuts: for each edge of the ground on the outline of the
    cliffs, as the sorted pair of the numbers of its two points of the grid (j * NX + i), the points of the faces that lie inside it."""
    H = t['Hc']
    R = region(t, blds)
    empty = dict(cells=R, tris=np.zeros((0, 3, 3)), cuts={})
    if not R.any():
        return empty
    j, i = np.nonzero(R)
    cells = shapely.coverage_union_all(shapely.box(T.X0 + i * T.RES, T.Y0 + j * T.RES, T.X0 + (i + 1) * T.RES, T.Y0 + (j + 1) * T.RES))
    edge = outline(R)
    inside = shapely.intersection(shapely.MultiLineString(lines(H, R)), cells)
    bands = [p for p in shapely.get_parts(shapely.polygonize(shapely.get_parts(unary_union([inside, shapely.MultiLineString(list(edge))]))))
             if shapely.contains(cells, shapely.point_on_surface(p))]
    tris = []
    for band in bands:
        tri = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(band)).tolist()).reshape(-1, 4, 2)[:, :3]
        x, y, z = on_grid(tri[..., 0], tri[..., 1], H)
        tri = np.stack([x, y, z], -1)
        same = (tri[:, 0, :2] == tri[:, 1, :2]).all(1) | (tri[:, 1, :2] == tri[:, 2, :2]).all(1) | (tri[:, 2, :2] == tri[:, 0, :2]).all(1)
        tris.append(tri[~same])                                # (two points a hair apart that are one point of the grid: a sliver with no area)
    tris = weld(np.concatenate(tris))
    cuts = cut_points(tris, R)
    return dict(cells=R, tris=split_flats(tris, H), cuts=cuts)


WELD = 1.5e-3   # m: two points of the faces nearer than this are one (two lines of the beds that meet the outline almost together left slivers between them)


def weld(tris):
    """The triangles with every group of points nearer than WELD to each other made one point (the one on most lines of the grid, so a point on the outline
    stays on it), and the triangles with no area left out (folded to a line by the weld, or three points in a line on the outline)."""
    p = tris.reshape(-1, 3)
    u, inv = np.unique(p, axis=0, return_inverse=True)
    rep = np.arange(len(u))
    for a, b in sorted(cKDTree(u[:, :2]).query_pairs(WELD)):
        ra, rb = rep[a], rep[b]
        while rep[ra] != ra:
            ra = rep[ra]
        while rep[rb] != rb:
            rb = rep[rb]
        if ra != rb:
            grid = lambda k: int(np.abs((u[k, 0] - T.X0) / T.RES - np.rint((u[k, 0] - T.X0) / T.RES)) < SNAP) + int(np.abs((u[k, 1] - T.Y0) / T.RES - np.rint((u[k, 1] - T.Y0) / T.RES)) < SNAP)
            keep, drop = (ra, rb) if grid(ra) >= grid(rb) else (rb, ra)
            rep[drop] = keep
    for k in range(len(rep)):
        r = k
        while rep[r] != r:
            r = rep[r]
        rep[k] = r
    ids = rep[inv.reshape(-1)].reshape(-1, 3)
    t = u[ids]
    ok = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-9          # (three points in a line: no area, nothing is left open)
    return t[ok]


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


def split_flats(tris, H):
    """A triangle whose three corners lie on one line of a bed is level (it cuts across a bend of the line): one larger than `flat` m^2 is split in three at its
    middle, which takes the height of the ground there, so that no level shelf stands in a cliff for the body to climb."""
    c = L.CLIFF
    z = tris[..., 2]
    e1, e2 = tris[:, 1, :2] - tris[:, 0, :2], tris[:, 2, :2] - tris[:, 0, :2]
    area = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
    flat = (z.max(1) - z.min(1) < 1e-3) & (area > c['flat'])
    if not flat.any():
        return tris
    m = tris[flat].mean(1)
    _x, _y, mz = on_grid(m[:, 0] + 1e-4, m[:, 1] + 1e-4, H)        # (off the lines of the grid: the bilinear height)
    m[:, 2] = mz
    a, b, cc = tris[flat, 0], tris[flat, 1], tris[flat, 2]
    return np.concatenate([tris[~flat], np.stack([a, b, m], 1), np.stack([b, cc, m], 1), np.stack([cc, a, m], 1)])


def rock_faces(mesh, cliffs):
    """The faces as colliders of role rock, in both moments: the body stands where they are gentle enough, and is stopped where they are not. They are not
    drawn: the beds drawn over them are parts/beds.py's."""
    col = tuple(map(float, P['rock']))
    with mesh.collider(), mesh.part('rock', True):
        for tri in cliffs['tris']:
            mesh.tri(tuple(map(float, tri[0])), tuple(map(float, tri[1])), tuple(map(float, tri[2])), col)
