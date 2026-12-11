"""The ground: one height field of land.RES cells, from the coast to the summit, and the tools that shape it (levelling, terraces).

The numbers are in land.py; this is the code. The ground is made in three stages (`ground`): the rock (the coast, the rise inland, the shelves of the districts,
the texture of the stone), the terraces (dry-stone steps on the cultivated slopes and on the hillside between gentle ground and cliff), and the sea bed.
The ways, the squares and the buildings are cut into it afterwards (carve.py, world.py).
"""
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, zoom
from shapely import contains_xy
from shapely.geometry import Polygon
from skimage.draw import polygon as skpoly

from . import land as L
from .geo import chaikin

RES = L.RES
X0, X1, Y0, Y1 = L.BOX
NX = int((X1 - X0) / RES) + 1
NY = int((Y1 - Y0) / RES) + 1
GX, GY = np.meshgrid(X0 + np.arange(NX) * RES, Y0 + np.arange(NY) * RES)   # arrays [iy, ix]
SEA_FLOOR = L.SEA['floor']      # the sea bed is level below this depth (the town file draws it as one plane)


def quay_face(x):
    """y of the quay's front edge at x."""
    q = L.QUAY_FACE
    return q['y'] - q['bow'] * (x - q['at']) ** 2


def cell(x, y):
    """(iy, ix) of the grid cell under a point."""
    return int((y - Y0) / RES), int((x - X0) / RES)


def window(bounds, margin=0.0):
    """Slices (iy0:iy1, ix0:ix1) of the grid that cover a shapely bounds box, grown by margin."""
    minx, miny, maxx, maxy = bounds
    ix0 = max(0, int((minx - margin - X0) / RES)); ix1 = min(NX, int((maxx + margin - X0) / RES) + 2)
    iy0 = max(0, int((miny - margin - Y0) / RES)); iy1 = min(NY, int((maxy + margin - Y0) / RES) + 2)
    return slice(iy0, iy1), slice(ix0, ix1)


def sample(H, x, y):
    """Height under points (arrays), nearest cell."""
    ix = np.clip(((np.asarray(x) - X0) / RES).astype(int), 0, NX - 1)
    iy = np.clip(((np.asarray(y) - Y0) / RES).astype(int), 0, NY - 1)
    return H[iy, ix]


def height_at(H, x, y):
    """Height under one point."""
    return float(sample(H, np.array([x]), np.array([y]))[0])


def inside(poly, margin=0.0):
    """The cells of the grid inside a polygon (grown by margin)."""
    shape = poly.buffer(margin) if margin else poly
    out = np.zeros(GX.shape, bool)
    win = window(shape.bounds)
    out[win] = contains_xy(shape, GX[win], GY[win])
    return out


# ---------------------------------------------------------------------------------------------------- the rock

def coast_polygon():
    """The quay stays a smooth curve; the natural coast is rounded."""
    quay = [(x, quay_face(x)) for x in np.linspace(*L.QUAY_X, L.QUAY_POINTS)]
    return np.vstack([np.array(quay), chaikin(L.COAST, 2)])


def mask_from(poly):
    m = np.zeros((NY, NX), bool)
    rr, cc = skpoly((poly[:, 1] - Y0) / RES, (poly[:, 0] - X0) / RES, m.shape)
    m[rr, cc] = True
    return m


def fbm(shape, seed, octaves=4, base=14):
    """Fractal noise of the grid's shape, about -1 to 1."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape); amp = 1.0; tot = 0.0
    for o in range(octaves):
        n = max(2, int(base * 2 ** o))
        small = rng.standard_normal((n, int(n * shape[1] / shape[0]) + 2))
        out += amp * zoom(small, (shape[0] / small.shape[0], shape[1] / small.shape[1]), order=3)[:shape[0], :shape[1]]
        tot += amp; amp *= 0.5
    return out / tot


def slope_factor(land):
    """Metres of height per metre inland from the nearest coast: cliffs north and west, gentle south and east."""
    s = L.SLOPE
    _, (iy, ix) = distance_transform_edt(land, return_indices=True)
    ang = np.arctan2(GY[iy, ix] - s['centre'][1], GX[iy, ix] - s['centre'][0])
    return gaussian_filter(np.interp(ang, np.array(s['angle']), np.array(s['rise'])), s['blur'])


def rock(land, d_in):
    """Stage 1, the rock: the rise inland from the coast, under the top that the shelves allow, with the texture of the stone (stronger where the ground is steep)."""
    f, r = L.SHELF_FIT, L.ROCK
    rbf = RBFInterpolator(np.array([c[:2] for c in L.SHELVES]), np.array([c[2] for c in L.SHELVES], float), kernel='thin_plate_spline', smoothing=f['smoothing'])
    top = np.clip(rbf(np.stack([GX.ravel(), GY.ravel()], 1)).reshape(GX.shape), f['low'], f['high'])
    H = np.minimum(slope_factor(land) * np.power(d_in, L.SLOPE['power']), top)
    H = np.where(land, np.maximum(H, 0.0), 0.0)
    gy, gx = np.gradient(gaussian_filter(H, r['slope_blur']), RES)
    steep = np.clip(np.hypot(gx, gy) / r['steep'], 0, 1)
    H = H + np.where(land, fbm(H.shape, r['seed'], r['octaves'], r['base']) * (r['amount'] + r['steep_amount'] * steep) * np.clip(H / r['fade'], 0, 1), 0)
    return gaussian_filter(H, r['blur'])


def terrace(H, mask, rise):
    """Step the ground inside mask into terraces of `rise` metres: each tread is level, each riser is a wall TERRACE['wall'] m wide (in plan) at its outer edge."""
    c = L.TERRACE
    soft = gaussian_filter(H, c['blur'])
    k = np.floor(soft / rise)
    frac = soft / rise - k
    gy, gx = np.gradient(soft, RES)
    run = rise / np.maximum(np.hypot(gx, gy), c['min_slope'])         # the width of one terrace in plan
    edge = np.clip((frac * run - (run - c['wall'])) / c['wall'], 0.0, 1.0)     # 0 on the tread, rising to 1 across the wall
    stepped = (k + edge) * rise + c['lift']
    w = gaussian_filter(mask.astype(float), c['fade']) * mask          # fade in from the edge of the field
    return H * (1 - w) + np.where(mask, stepped, H) * w


def road_corridor(land, reach):
    """The cells within `reach` metres of a planned way (the lines of ways.py, drawn by hand: this is before they are carved), where the base ground is not terraced."""
    from . import ways as Wy
    pts = []
    for d in Wy.ways():
        p = np.asarray(d['pts'], float)
        n = max(2, int(np.ceil(np.hypot(*np.diff(p, axis=0).T).sum() / 0.5)))
        s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        t_ = np.linspace(0, s_[-1], n)
        pts.append(np.c_[np.interp(t_, s_, p[:, 0]), np.interp(t_, s_, p[:, 1])])
    pts = np.concatenate(pts)
    m = np.zeros(land.shape, bool)
    ix = np.clip(np.rint((pts[:, 0] - X0) / RES).astype(int), 0, land.shape[1] - 1)
    iy = np.clip(np.rint((pts[:, 1] - Y0) / RES).astype(int), 0, land.shape[0] - 1)
    m[iy, ix] = True
    return distance_transform_edt(~m) * RES < reach


def terraced_slopes(H, land):
    """Stage 2, the terraces: the fields of land.TERRACES, then the hillside of a middling slope. (H, the mask of the terraced cells.)"""
    terraced = np.zeros(H.shape, bool)
    for pts, rise in L.TERRACES:
        m = inside(Polygon(pts)) & land & (H > L.TERRACE['above'])
        H = terrace(H, m, rise)
        terraced |= m
    # The hillside is made into what a hill town is built on: ledges and cliffs, not a slope of 30 to 55 degrees. Where the base ground falls at a middling angle (too steep to walk or to
    # build on, too gentle to be a cliff) it is stepped into terraces (a level tread and a riser that is a wall), which leaves the cliffs and the gentle ground as they were.
    # (More than half of the land was in that middle before: it is what made the ground look like wax, and what the roads were cut across.)
    s = L.STEEP_TERRACE
    soft = gaussian_filter(H, s['blur'])
    gy_, gx_ = np.gradient(soft, RES)
    sl = np.degrees(np.arctan(np.hypot(gx_, gy_)))
    middle = land & (sl > s['lo']) & (sl < s['hi']) & (soft > s['above']) & ~terraced
    middle = gaussian_filter(middle.astype(float), s['grow']) > 0.5
    middle &= ~road_corridor(land, s['road_reach'])          # the ground beside a road is left as it was: a road that was laid on a smooth slope would run along the foot of a new cliff
    H = terrace(H, middle & land, s['rise'])
    terraced |= middle & land
    return H, terraced


def sea_bed(H, land, d_out):
    """Stage 3, the sea bed: falling from the coast to the level floor; the land never quite at the water."""
    s = L.SEA
    return np.where(land, np.maximum(H, s['land_min']), np.maximum(s['top'] - s['fall'] * d_out - s['curve'] * d_out ** 2, s['floor']))


def ground():
    """The ground before any way is cut into it: H (heights), land, the coast polygon, the distances to the coast, the terrace mask."""
    poly = coast_polygon()
    land = mask_from(poly)
    d_in = distance_transform_edt(land) * RES
    d_out = distance_transform_edt(~land) * RES
    H = rock(land, d_in)
    H, terraced = terraced_slopes(H, land)
    H = sea_bed(H, land, d_out)
    return dict(H=H, Hc=H, land=land, poly=poly, d_in=d_in, d_out=d_out, terraced=terraced)


# ---------------------------------------------------------------------------------------------------- levelling

def flatten_poly(t, poly, z, margin=1.6, reach=None, keep=None):
    """Level ground at z inside poly, easing out over `margin` metres, on land only (`reach`: how far past the polygon the ground may change; `keep`: cells not changed)."""
    H = t['Hc']
    win = window(poly.buffer(margin + 1 if reach is None else reach).bounds)
    d = distance_transform_edt(~contains_xy(poly, GX[win], GY[win])) * RES
    w = np.clip(1 - d / margin, 0, 1); w = w * w * (3 - 2 * w)
    sub = H[win]
    free = t['land'][win] if keep is None else t['land'][win] & ~keep[win]
    H[win] = np.where(free, sub * (1 - w) + z * w, sub)


def ground_min(H, poly, reach=0.8, hole=None):
    """Lowest ground under a footprint and within `reach` metres round it (so the walls reach down to it); None when the footprint holds no cell. `hole` is the mask of the cells that are
    cut out of the ground (the mouth of a cave, a tunnel: `t['hole']`): they are not ground, and a wall that went down to the floor of a tunnel under it would close the tunnel."""
    win = window(poly.buffer(reach + 0.2).bounds)
    m = contains_xy(poly.buffer(reach), GX[win], GY[win])
    if hole is not None:
        m = m & ~hole[win]
    h = H[win][m]
    return float(h.min()) if h.size else None
