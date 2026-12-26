"""The ground: one height field of land.RES cells, from the coast to the summit, and the tools that shape it (levelling, terraces).

The numbers are in land.py; this is the code. The ground is made in three stages (`ground`): the rock (the coast, the rise inland, the shelves of the districts,
the relief of ridges, gullies and tiers; rocks are set into what is steep, parts/beds.py), the terraces (dry-stone steps on the cultivated slopes and on the hillside between gentle ground and cliff), and the sea bed.
The ways, the squares and the buildings are cut into it afterwards (carve.py, world.py), and then the detail of the slopes is added off them (`detail`).
"""
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, map_coordinates
from shapely import contains_xy, distance, points
from shapely.geometry import LineString, Polygon
from skimage.draw import polygon as skpoly
from skimage.measure import find_contours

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


def surface(H, x, y):
    """The height of the drawn ground under points (arrays): between the four corners of the cell, as the ground's triangles lie (ground.triangles puts a
    vertex on every corner). `sample` gives the height of the cell's south-west corner alone, up to the cell's fall away from the ground: a tread or a
    stone put by it stood in the air or in the slope."""
    fx = np.clip((np.asarray(x, float) - X0) / RES, 0, NX - 1.001)
    fy = np.clip((np.asarray(y, float) - Y0) / RES, 0, NY - 1.001)
    ix, iy = fx.astype(int), fy.astype(int)
    u, v = fx - ix, fy - iy
    return (H[iy, ix] * (1 - u) * (1 - v) + H[iy, ix + 1] * u * (1 - v) + H[iy + 1, ix] * (1 - u) * v + H[iy + 1, ix + 1] * u * v)


def footing(ground, x, y, r):
    """What a tree or a stone whose foot reaches `r` m from (x, y) stands on: (the lowest of `ground` under it, how steep it lies across the foot in degrees).
    `ground(x, y)` gives the heights of arrays of points, as `surface` does. Put by the height of one point, a foot hangs on the low side of a slope."""
    turn = np.arange(8) * np.pi / 4
    z = ground(np.r_[x, x + r * np.cos(turn)], np.r_[y, y + r * np.sin(turn)])
    return float(z.min()), float(np.degrees(np.arctan2(z.max() - z.min(), 2.0 * r)))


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


def slope_factor(land):
    """Metres of height per metre inland from the nearest coast: cliffs north and west, gentle south and east."""
    s = L.SLOPE
    _, (iy, ix) = distance_transform_edt(land, return_indices=True)
    ang = np.arctan2(GY[iy, ix] - s['centre'][1], GX[iy, ix] - s['centre'][0])
    return gaussian_filter(np.interp(ang, np.array(s['angle']), np.array(s['rise'])), s['blur'])


def smooth(e0, e1, x):
    """0 below e0, 1 above e1, a smooth S between (the smoothstep of a shader)."""
    k = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return k * k * (3 - 2 * k)


def way_distance(skip=()):
    """Metres from every cell to the nearest planned way (the lines of ways.py, drawn by hand: this is before they are carved) or line of land.HOLDS, the ways in
    `skip` left out."""
    from . import ways as Wy
    pts = []
    for line in [d['pts'] for d in Wy.ways() if d['id'] not in skip and not d.get('aloft')] + L.HOLDS:
        p = np.asarray(line, float)
        n = max(2, int(np.ceil(np.hypot(*np.diff(p, axis=0).T).sum() / 0.5)))
        s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        t_ = np.linspace(0, s_[-1], n)
        pts.append(np.c_[np.interp(t_, s_, p[:, 0]), np.interp(t_, s_, p[:, 1])])
    pts = np.concatenate(pts)
    m = np.zeros(GX.shape, bool)
    ix = np.clip(np.rint((pts[:, 0] - X0) / RES).astype(int), 0, NX - 1)
    iy = np.clip(np.rint((pts[:, 1] - Y0) / RES).astype(int), 0, NY - 1)
    m[iy, ix] = True
    return distance_transform_edt(~m) * RES


def line_distance(pts):
    """Metres from every cell to a polyline."""
    return distance(LineString(pts), points(GX.ravel(), GY.ravel())).reshape(GX.shape)


def skeleton():
    """The lift of the ridges and the crag minus the cut of the gullies, in metres (DESIGN 7.13): where lines overlap, the strongest one counts."""
    k = L.SKELETON
    lift = np.zeros(GX.shape)
    for pts, top, reach in L.RIDGES:
        lift = np.maximum(lift, top * np.clip(1 - line_distance(pts) / reach, 0, 1) ** k['ridge_power'])
    cut = np.zeros(GX.shape)
    for pts, depth, reach in L.GULLIES:
        cut = np.maximum(cut, depth * np.clip(1 - line_distance(pts) / reach, 0, 1) ** k['gully_power'])
    c = L.CRAG
    crag = c['lift'] * np.clip(1 - np.hypot(GX - c['centre'][0], GY - c['centre'][1]) / c['radius'], 0, 1) ** c['power']
    return lift + crag - cut


def tiers(H, keep):
    """Short Hike tiers: the hillside as a few big level tops with steep risers, away from the ways (`keep`: 0 near a way, 1 far), the terrace fields and the lines of land.TIER_FREE."""
    t = L.TIERS
    fields = np.zeros(H.shape, bool)
    for pts, _rise in L.TERRACES:
        fields |= inside(Polygon(pts), t['fields'])
    soft = gaussian_filter(H, t['blur'])
    k = np.floor(soft / t['rise'])
    frac = soft / t['rise'] - k
    gy, gx = np.gradient(soft, RES)
    run = t['rise'] / np.maximum(np.hypot(gx, gy), t['min_slope'])     # the width of one tier in plan
    edge = smooth(run - t['wall'], run, frac * run)                     # 0 on the top, rising to 1 across the riser
    w = keep * ~fields * smooth(t['low'], t['high'], soft)
    for pts, reach in L.TIER_FREE:
        w = w * smooth(reach, reach + L.TIER_FADE, line_distance(pts))
    return H * (1 - w) + (k + edge) * t['rise'] * w


def rock(land, d_in, ways, ways_old):
    """Stage 1, the rock: the rise inland from the coast, under the top that the shelves allow, blurred into large forms (no noise); then the skeleton of ridges and
    gullies grown in from the shore and the tiers, each faded out near a planned way (`ways`: metres to the nearest one; the skeleton only near
    `ways_old`, the ways not yet drawn again with it, land.WITH_SKELETON)."""
    f, keep = L.SHELF_FIT, L.KEEP_WAYS
    rbf = RBFInterpolator(np.array([c[:2] for c in L.SHELVES]), np.array([c[2] for c in L.SHELVES], float), kernel='thin_plate_spline', smoothing=f['smoothing'])
    top = np.clip(rbf(np.stack([GX.ravel(), GY.ravel()], 1)).reshape(GX.shape), f['low'], f['high'])
    H = np.minimum(slope_factor(land) * np.power(d_in, L.SLOPE['power']), top)
    H = gaussian_filter(np.where(land, np.maximum(H, 0.0), 0.0), L.SKELETON['blur'])
    H = H + skeleton() * smooth(*keep['skeleton'], ways_old) * smooth(0.0, L.SKELETON['coast'], d_in)
    H = tiers(H, smooth(*keep['tiers'], ways))
    return np.where(land, H, 0.0)


def terrace(H, mask, rise):
    """Step the ground inside mask into terraces of `rise` metres: each tread is level, and the step from one to the next lies on a line of equal height of the
    blurred ground, where a dry-stone wall is built (parts/terraces.py, DESIGN 7.13). (H, the lines of the steps: (points (N, 2) of x, y with the higher tread on the left, the rise).)"""
    c = L.TERRACE
    soft = gaussian_filter(H, c['blur'])
    stepped = np.floor(soft / rise) * rise + c['lift']
    w = gaussian_filter(mask.astype(float), c['fade']) * mask          # fade in from the edge of the field
    lines = []
    if mask.any():
        for k in range(int(np.floor(soft[mask].min() / rise)) + 1, int(np.floor(soft[mask].max() / rise)) + 1):
            for rc in find_contours(soft, k * rise, mask=mask):        # (row, col) of the grid; a step is where `stepped` changes, so on this line
                if len(rc) < 2:
                    continue
                pts = np.stack([X0 + rc[:, 1] * RES, Y0 + rc[:, 0] * RES], 1)
                a, b = pts[0], pts[min(4, len(pts) - 1)]
                left = (a + b) / 2 + np.array([a[1] - b[1], b[0] - a[0]]) / max(np.hypot(*(b - a)), 1e-9) * RES
                if map_coordinates(soft, [[(left[1] - Y0) / RES], [(left[0] - X0) / RES]], order=1)[0] < k * rise:     # the higher tread on the left
                    pts = pts[::-1]
                lines.append((pts, rise))
    return H * (1 - w) + np.where(mask, stepped, H) * w, lines


def terraced_slopes(H, land, ways, formed):
    """Stage 2, the terraces: the fields of land.TERRACES, then the hillside of a middling slope. (H, the mask of the terraced cells, the lines of their steps.)"""
    terraced = np.zeros(H.shape, bool)
    steps = []
    for pts, rise in L.TERRACES:
        m = inside(Polygon(pts)) & land & (H > L.TERRACE['above'])
        H, lines = terrace(H, m, rise)
        terraced |= m
        steps += lines
    # The hillside is made into what a hill town is built on: ledges and cliffs, not a slope of 30 to 55 degrees. Where the base ground falls at a middling angle (too steep to walk or to
    # build on, too gentle to be a cliff) it is stepped into terraces (a level tread and a riser that is a wall), which leaves the cliffs and the gentle ground as they were.
    # (More than half of the land was in that middle before: it is what made the ground look like wax, and what the roads were cut across.)
    s = L.STEEP_TERRACE
    soft = gaussian_filter(H, s['blur'])
    gy_, gx_ = np.gradient(soft, RES)
    sl = np.degrees(np.arctan(np.hypot(gx_, gy_)))
    middle = land & (sl > s['lo']) & (sl < s['hi']) & (soft > s['above']) & ~terraced
    middle = gaussian_filter(middle.astype(float), s['grow']) > 0.5
    middle &= ~formed          # the new form has no even slope to step
    middle &= ways >= s['road_reach']          # the ground beside a road is left as it was: a road that was laid on a smooth slope would run along the foot of a new cliff
    H, lines = terrace(H, middle & land, s['rise'])
    terraced |= middle & land
    return H, terraced, steps + lines


def sea_bed(H, land, d_out):
    """Stage 3, the sea bed: falling from the coast to the level floor; the land never quite at the water."""
    s = L.SEA
    return np.where(land, np.maximum(H, s['land_min']), np.maximum(s['top'] - s['fall'] * d_out - s['curve'] * d_out ** 2, s['floor']))


def ground():
    """The ground before any way is cut into it: H (heights), land, the coast polygon, the distances to the coast, the terrace mask, the lines of the terraces' steps,
    and a copy of H that the ways and the houses do not cut (`uncut`: where the ground is still as the terraces left it)."""
    poly = coast_polygon()
    land = mask_from(poly)
    d_in = distance_transform_edt(land) * RES
    d_out = distance_transform_edt(~land) * RES
    ways = way_distance()
    from . import form
    new = form.share()
    H = rock(land, d_in, ways, way_distance(skip=L.WITH_SKELETON))
    H = H * (1 - new) + form.heights(land, d_in) * new
    H, terraced, steps = terraced_slopes(H, land, ways, new > 0)
    H = form.level_courts(H)
    H = sea_bed(H, land, d_out)
    return dict(Hc=H, land=land, d_out=d_out, terraced=terraced, steps=steps, uncut=H.copy())   # Hc: the ground as the ways and houses cut it (from here on); uncut: as made


# ---------------------------------------------------------------------------------------------------- the detail of the slopes

def slope_of(H):
    """Degrees of the slope of a height field at each point of the grid."""
    gy, gx = np.gradient(H, RES)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def off(mask, fade):
    """0 on the grid's mask, 1 beyond `fade` (from, to) metres of it, a smooth S between (the detail and the beds keep off what is built with it)."""
    return smooth(*fade, distance_transform_edt(~mask) * RES) if mask.any() else np.ones(mask.shape)


def detail(t, art):
    """The relief under the skeleton's scale (DESIGN 7.13, the detail of the slopes), added to t['Hc'] once the ways are cut and the houses stand: a swell
    of the ground of about land.DETAIL waves (each a size in metres and a height, one standard deviation of smooth noise), on the gentle ground only (faded
    out from `gentle` degrees of the ground's slope, blurred over a metre): on steeper ground it made new rock, whose cells the beds cut into facets, and
    knobs of rock made slabs beside the ways (game shots, 2026-12-13); the boulders (parts/boulders.py) are the rock in the grass. Before, the slopes were
    smooth at every scale under about 5 m, and the quadtree kept them as large flat squares.

    It fades out where the plan holds the ground: in from `way` m (from, to) off the cells of a way (paved, a stair, a square, the quay), `house` m off a
    house (t['footprint']), `terrace` m off a field of terraces (the treads keep their level), `art` m off an area whose ground a piece of art was
    modelled on (`art`: for points (n, 2), whether they lie in one), and over `shore` m of
    height at the coast. So every way, square and house keeps its height; the finds are placed on the ground afterwards."""
    d = L.DETAIL
    H = t['Hc']
    rng = np.random.default_rng(d['seed'])
    field = np.zeros(H.shape)
    for size, height in d['waves']:
        w = gaussian_filter(rng.standard_normal(H.shape), size / RES)
        field += w / w.std() * height

    weight = (off(t['lane'] | t['quay'], d['way']) * off(t['footprint'], d['house']) * off(t['terraced'], d['terrace']) *
              off(art(np.stack([GX.ravel(), GY.ravel()], 1)).reshape(H.shape), d['art']) *
              smooth(*d['shore'], H) * t['land'] * (1.0 - smooth(*d['gentle'], slope_of(gaussian_filter(H, 1.0 / RES)))))
    H += field * weight
    return weight


# ---------------------------------------------------------------------------------------------------- levelling

def cell_corners(H):
    """The heights of the four corners of each cell [j, i]: (j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)."""
    return H[:-1, :-1], H[:-1, 1:], H[1:, 1:], H[1:, :-1]


def cell_slope(H):
    """Degrees of the slope of each cell, from its corners."""
    a, b, c, d = cell_corners(H)
    gx = ((b - a) + (c - d)) / 2 / RES
    gy = ((d - a) + (c - b)) / 2 / RES
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def cut_terraces(t):
    """Take the ground that was cut or filled by more than land.TERRACE_CUT m, and the points next to it, out of the terraces. WHY: a riser of a terrace gets no face of rock
    (parts/cliffs.py), and the cut of the market square through the hillside was drawn in cells of 0.5 m, a row of spikes."""
    t['terraced'] &= ~binary_dilation(np.abs(t['Hc'] - t['uncut']) > L.TERRACE_CUT, np.ones((3, 3)))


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
    cut out of the ground (the cellar under its mound: `t['hole']`): they are not ground, and a wall that went down to the floor of a room under it would close the room."""
    win = window(poly.buffer(reach + 0.2).bounds)
    m = contains_xy(poly.buffer(reach), GX[win], GY[win])
    if hole is not None:
        m = m & ~hole[win]
    h = H[win][m]
    return float(h.min()) if h.size else None
