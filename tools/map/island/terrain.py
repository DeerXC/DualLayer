"""The ground: one height field of 0.5 m cells, from the coast to the summit, and the tools that shape it (levelling, terraces).

The rock is drawn by its coast and by shelves given as control heights (docs/DESIGN.md 7.2): cliffs on the north and west, a gentle slope to the harbour, a saddle
between the summit and the church headland. Dry-stone terraces (the macere of the Cinque Terre) step the cultivated slopes of the east and of the north face.
"""
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, zoom
from shapely import contains_xy
from shapely.geometry import Polygon
from skimage.draw import polygon as skpoly

from .geo import chaikin

RES = 0.5
X0, X1, Y0, Y1 = -85.0, 80.0, -70.0, 70.0
NX = int((X1 - X0) / RES) + 1
NY = int((Y1 - Y0) / RES) + 1
GX, GY = np.meshgrid(X0 + np.arange(NX) * RES, Y0 + np.arange(NY) * RES)   # arrays [iy, ix]


def quay_face(x):
    """y of the quay's front edge at x."""
    return -26.0 - 0.0035 * (x - 11.0) ** 2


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

QUAY_X = (-22.0, 44.0)
COAST = [(48, -31), (54, -29), (58, -25), (60, -18), (55, -12), (56, -6), (62, -2), (65, 6), (63, 16), (57, 26), (48, 34), (38, 41), (26, 47), (12, 52),
         (0, 54), (-12, 53), (-24, 49), (-38, 42), (-50, 32), (-60, 20), (-67, 8), (-70, -2), (-66, -12), (-58, -18), (-48, -22), (-38, -26), (-30, -29)]

# shelves and hills: (x, y, z), the districts of DESIGN 7.2 given as ground
CTRL = [
    (-4, 14, 38), (-10, 12, 36), (3, 12, 36), (-4, 20, 35), (-4, 12, 33), (6, 18, 33), (16, 12, 24), (-12, 16, 33), (-10, 12, 30), (4, 12, 30),     # the summit crag
    (0, -29, 1), (11, -27, 1), (25, -28, 1), (-10, -28, 1),                                                                                          # the harbour
    (0, -17, 3), (14, -16, 3.5), (28, -17, 3.5), (0, -9, 7.5), (14, -9, 7.8), (26, -10, 7.5),                                                        # the warehouses, the market
    (0, -2, 11.5), (14, -2, 11.5), (28, -4, 10), (-2, 4, 16), (12, 4, 15.5), (26, 2, 12.5), (-2, 0, 14), (12, 0, 13.5), (-12, 0, 17), (-14, -6, 12),
    (-4, 9, 21), (8, 9, 21), (-14, 9, 22),
    (42, -6, 8), (50, -14, 4), (46, 6, 10), (52, 14, 6), (40, 18, 12),                                                                               # the olive slope
    (8, 26, 26), (20, 24, 22), (32, 22, 18), (14, 34, 20), (28, 32, 15), (0, 30, 27), (-12, 28, 28),                                                 # the north lanes
    (6, 42, 10), (-8, 40, 10), (20, 42, 8),
    (-18, 8, 30), (-26, 6, 27), (-38, 6, 24.5), (-44, 12, 24), (-44, -2, 24), (-52, 6, 23),                                                          # the saddle, the church headland
    (-30, 20, 26), (-40, 22, 24), (-52, 18, 20), (-58, 8, 14), (-60, -4, 10), (-52, -10, 12),
    (-40, -10, 18), (-30, -12, 16), (-20, -12, 12), (-30, -20, 6), (-20, -20, 4), (-45, -18, 6),
    (-80, 0, -1), (0, 65, -1), (70, 0, -1), (0, -65, -1),                                                                                            # far points keep the field sane
]
SEA_FLOOR = -4.0      # the sea bed is level below this depth (the town file draws it as one plane)
_SLOPE_ANGLE = np.array([-np.pi, -2.4, -1.8, -1.2, -0.5, 0.0, 0.7, 1.4, 2.2, 3.0, np.pi])
_SLOPE_RISE = np.array([2.4, 1.2, 0.9, 0.9, 1.0, 1.0, 1.3, 2.6, 2.6, 2.4, 2.4])

# dry-stone terraces: (polygon, the rise of one terrace in metres); the steps follow the slope, their walls are the risers
TERRACES = [
    (Polygon([(34, -4), (46, -8), (54, 0), (55, 14), (48, 22), (38, 22), (36, 12)]), 1.5),          # the olive terraces on the east slope
    (Polygon([(-20, 39), (-6, 40.5), (14, 40), (26, 37), (32, 33), (28, 43), (12, 47), (-6, 47), (-20, 45)]), 1.4),     # the gardens of the north face
    (Polygon([(-62, 15), (-56, 15), (-44, 17), (-38, 24), (-30, 36), (-38, 40), (-50, 31), (-60, 21)]), 1.5),          # the vineyard under the cemetery
    (Polygon([(-8, 20), (-2, 26), (14, 27), (22, 22), (16, 16), (6, 24), (-4, 22)]), 1.2),                             # the keeper's gardens over the upper lane
]


def coast_polygon():
    """The quay stays a smooth curve; the natural coast is rounded."""
    quay = [(x, quay_face(x)) for x in np.linspace(*QUAY_X, 23)]
    return np.vstack([np.array(quay), chaikin(COAST, 2)])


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
    _, (iy, ix) = distance_transform_edt(land, return_indices=True)
    ang = np.arctan2(GY[iy, ix] - 6.0, GX[iy, ix] + 4.0)
    return gaussian_filter(np.interp(ang, _SLOPE_ANGLE, _SLOPE_RISE), 8)


def terrace(H, mask, rise, wall=0.35):
    """Step the ground inside mask into terraces of `rise` metres: each tread is level, each riser is a wall `wall` m wide (in plan) at its outer edge."""
    soft = gaussian_filter(H, 2.0)
    k = np.floor(soft / rise)
    frac = soft / rise - k
    gy, gx = np.gradient(soft, RES)
    run = rise / np.maximum(np.hypot(gx, gy), 0.05)                # the width of one terrace in plan
    edge = np.clip((frac * run - (run - wall)) / wall, 0.0, 1.0)     # 0 on the tread, rising to 1 across the wall
    stepped = (k + edge) * rise + 0.15
    w = gaussian_filter(mask.astype(float), 3.0) * mask             # fade in from the edge of the field
    return H * (1 - w) + np.where(mask, stepped, H) * w


def road_corridor(land, reach=3.5):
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


def ground():
    """The ground before any way is cut into it: H (heights), land, the coast polygon, the distances to the coast, the terrace mask."""
    poly = coast_polygon()
    land = mask_from(poly)
    d_in = distance_transform_edt(land) * RES
    d_out = distance_transform_edt(~land) * RES
    rbf = RBFInterpolator(np.array([c[:2] for c in CTRL]), np.array([c[2] for c in CTRL], float), kernel='thin_plate_spline', smoothing=2.0)
    top = np.clip(rbf(np.stack([GX.ravel(), GY.ravel()], 1)).reshape(GX.shape), 0.5, 40)
    H = np.minimum(slope_factor(land) * np.power(d_in, 0.9), top)
    H = np.where(land, np.maximum(H, 0.0), 0.0)
    gy, gx = np.gradient(gaussian_filter(H, 1.5), RES)           # rock texture, stronger where the ground is steep
    steep = np.clip(np.hypot(gx, gy) / 1.2, 0, 1)
    H = H + np.where(land, fbm(H.shape, 7, 3, 10) * (0.3 + 1.6 * steep) * np.clip(H / 3, 0, 1), 0)
    H = gaussian_filter(H, 1.3)
    terraced = np.zeros(H.shape, bool)
    for shape, rise in TERRACES:
        m = inside(shape) & land & (H > 3.0)
        H = terrace(H, m, rise)
        terraced |= m
    # The hillside is made into what a hill town is built on: ledges and cliffs, not a slope of 30 to 55 degrees. Where the base ground falls at a middling angle (28 to 55 degrees: too steep to
    # walk or to build on, too gentle to be a cliff) it is stepped into terraces of 1.7 m (a level tread and a riser that is a wall), which leaves the cliffs and the gentle ground as they were.
    # (More than half of the land was in that middle before: it is what made the ground look like wax, and what the roads were cut across.)
    soft = gaussian_filter(H, 2.0)
    gy_, gx_ = np.gradient(soft, RES)
    sl = np.degrees(np.arctan(np.hypot(gx_, gy_)))
    middle = land & (sl > 28.0) & (sl < 56.0) & (soft > 3.0) & ~terraced
    middle = gaussian_filter(middle.astype(float), 2.0) > 0.5
    middle &= ~road_corridor(land)                          # the ground beside a road is left as it was: a road that was laid on a smooth slope would run along the foot of a new cliff
    H = terrace(H, middle & land, 1.7)
    terraced |= middle & land
    H = np.where(land, np.maximum(H, 0.05), np.maximum(-1.0 - 0.5 * d_out - 0.04 * d_out ** 2, SEA_FLOOR))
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
