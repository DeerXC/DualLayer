"""Small helpers on points and polylines in the plan (x east, y north)."""
import zlib

import numpy as np
from scipy.interpolate import splprep, splev


def cross2(a, b):
    """z of the cross product of two vectors of the plan (NumPy 2 no longer takes 2D vectors in np.cross)."""
    return a[0] * b[1] - a[1] * b[0]


def length_along(p):
    """Cumulative length along a polyline, starting at 0."""
    return np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


def densify(p, ds=0.5):
    """Points every ds metres along a polyline, keeping its corners."""
    out = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.hypot(*(b - a)) / ds))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


def resample(p, ds=0.5):
    """The polyline p sampled at equal arc length ds (the last point is kept, so the last step may be shorter): a slope is a height per metre of line, so the points must be a metre apart."""
    p = np.asarray(p, float)
    d = length_along(p)
    n = max(1, int(round(d[-1] / ds)))
    s = np.linspace(0.0, d[-1], n + 1)
    return np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])]


def smooth_line(p, s=0.6):
    """Round the corners of a polyline with a cubic spline (a line of three points or fewer is kept)."""
    if len(p) < 4:
        return p
    d = length_along(p)
    tck, _ = splprep([p[:, 0], p[:, 1]], u=d / d[-1], s=len(p) * s, k=3)
    x, y = splev(np.linspace(0, 1, max(8, int(d[-1] / 0.5))), tck)
    return np.c_[x, y]


def spline(pts, n):
    """n points on a cubic spline through pts."""
    arr = np.asarray(pts, float)
    tck, _ = splprep([arr[:, 0], arr[:, 1]], s=0, k=3)
    x, y = splev(np.linspace(0, 1, n), tck)
    return np.c_[x, y]


def chaikin(pts, n=3):
    """A polyline rounded by n passes of corner cutting (the ends are kept)."""
    p = np.array(pts, float)
    for _ in range(n):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        q.append(p[-1])
        p = np.array(q)
    return p


def frame(c, w, d, t):
    """The four corners of a rectangle with centre c, width w along the unit vector t and depth d along its left normal."""
    c = np.asarray(c, float); t = np.asarray(t, float); n = np.array([-t[1], t[0]])
    return [c - t * w / 2 - n * d / 2, c + t * w / 2 - n * d / 2, c + t * w / 2 + n * d / 2, c - t * w / 2 + n * d / 2]


def seeded(*key):
    """A random generator of its own for one thing, seeded by what the thing is (DESIGN 7.10): a name, a place ('%.1f %.1f'), a grid cell, a find id; never its index
    in a list and never a generator shared with other things, so that a change of the ground or of one house moves only what it touches. Names and places become their
    crc32, whole numbers (a grid cell, a seed of spec) stay as they are."""
    return np.random.default_rng([k if isinstance(k, (int, np.integer)) else zlib.crc32(str(k).encode()) for k in key])


def place(c):
    """The name of a place of the plan, to seed by (`seeded`): its x and y to a tenth of a metre."""
    return '%.1f %.1f' % (c[0], c[1])
