"""The large form of the island (DESIGN 7.13): one ridge, its spurs and the valleys between them, as lines drawn by hand with a height at each point
(land.FORM). The ground is the smoothest surface through those lines (a thin plate spline: it bends as little as the heights allow), held under the rise
from the coast. So a valley is a valley because its line lies lower than the ridges beside it, and no slope is even by chance: every height has a line."""
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt
from shapely import contains_xy
from shapely.geometry import Polygon

from . import land as L, terrain as T


def line_points(line, step):
    """The points (x, y, z) of a drawn line every `step` metres: the height runs evenly between two drawn points."""
    p = np.asarray(line, float)
    s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
    at = np.linspace(0.0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(at, s, p[:, k]) for k in range(3)], 1)


def heights(land_, d_in):
    """The heights of the form on the grid."""
    F = L.FORM
    pts = np.concatenate([line_points(line, F['step']) for line in F['lines'].values()])
    _, first = np.unique(np.round(pts[:, :2], 1), axis=0, return_index=True)      # two lines that meet share their point
    pts = pts[first]
    rbf = RBFInterpolator(pts[:, :2], pts[:, 2], kernel='thin_plate_spline', smoothing=F['smoothing'])
    top = rbf(np.stack([T.GX.ravel(), T.GY.ravel()], 1)).reshape(T.GX.shape)
    shore = T.slope_factor(land_) * np.power(d_in, L.SLOPE['power'])
    k = F['brow']                                                                 # the smooth minimum of the two: a brow of about `brow` m, not an edge
    H = 0.5 * (top + shore - np.sqrt((top - shore) ** 2 + k * k))
    return np.where(land_, np.maximum(H, L.SEA['land_min']), 0.0)


def level_courts(H):
    """Each court level at its height, eased into the slope round it: narrow where the court leans on the hill (a wall holds it), wide where the hill lets it."""
    for c in L.COURTS.values():
        inside = contains_xy(Polygon(c['at']), T.GX, T.GY)
        d = distance_transform_edt(~inside) * T.RES
        w = 1.0 - T.smooth(0.0, c['ease'], d)
        H = H * (1 - w) + c['z'] * w
    return H


def share():
    """How much of the new form each point of the grid has: 1 inside land.FORM_AT region past its `fade`, 0 outside."""
    A = L.FORM_AT
    inside = contains_xy(Polygon(A['region']), T.GX, T.GY)
    return T.smooth(0.0, A['fade'], distance_transform_edt(inside) * T.RES)


def hold_courts(t):
    """The courts level again once the ways are cut: the shoulder of a stair that ends at a court eased the ground before the doors beside it. The ways keep their heights, and
    the court is paved ground of the ways from then on (it reaches the edge of a flight, over the ground cut level beside it, which was a wedge between the court and the treads), so no rock or plant stands on it but a tree in its pit."""
    for c in L.COURTS.values():
        poly = Polygon(c['at'])
        T.flatten_poly(t, poly, c['z'], c['hold'], keep=t['lane'])
        inside = contains_xy(poly, T.GX, T.GY)
        t['lane'] |= inside
        t['paved'] |= inside & ~t['stairm']


def has(x, y):
    """Whether x, y (numbers or arrays) lie on the new form: no loose stone and no rock of the kit stands there, the ground is calm and its steep parts are drawn as plain rock."""
    return contains_xy(Polygon(L.FORM_AT['region']), x, y)
