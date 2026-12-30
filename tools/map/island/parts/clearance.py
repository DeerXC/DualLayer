"""How far the rock of the cliffs keeps off the ways, the houses and what else stands on the island (docs/DESIGN.md 7.13). art/rock/plan.py shapes the rock by it, the boulders lie
outside it, and tests/test_island.py holds the baked rock against it. The metres are land.ROCK `clear`.
"""
import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, map_coordinates
from shapely import contains_xy
from shapely.geometry import LineString

from .. import land as L, terrain as T
from . import beacon
from .beds import at_grid

FAR = 8.0                                                      # metres: past them Clearance says 99


def beyond_its_ends(line, past):
    """The line with a straight piece of `past` m more at each end."""
    p = shapely.get_coordinates(line)
    a, b = p[0] - p[1], p[-1] - p[-2]
    return LineString([p[0] + a * past / np.linalg.norm(a), *p, p[-1] + b * past / np.linalg.norm(b)])


class Clearance:
    """The metres in plan from a point to where no rock may stand (under 0 inside it), by the height of the point: what stands on ground above the point does not count, so
    rock may fill the cliff right under a house or a way."""

    def __init__(self, t, blds):
        c = L.ROCK['clear']
        H = t['Hc']
        self.step, self.low = c['storey'], float(H.min())
        self.clear = np.full((int(np.ceil((H.max() - self.low) / self.step)) + 2, *H.shape), 99.0)
        points = shapely.points(T.GX, T.GY)                    # (to the outlines themselves: between the points of the grid a wall is up to 0.35 m nearer)

        def keep(level, metres, at=np.s_[:, :]):
            k = np.clip(int(np.ceil((level - c['below'] - self.low) / self.step)), 0, len(self.clear) - 1)
            np.minimum(self.clear[k][at], metres, out=self.clear[k][at])

        def keep_off(shape, level, off):                       # (farther than `FAR` m nobody asks)
            x0, y0, x1, y1 = shape.bounds
            at = np.s_[max(0, int((y0 - FAR - T.Y0) / T.RES)):int((y1 + FAR - T.Y0) / T.RES) + 2, max(0, int((x0 - FAR - T.X0) / T.RES)):int((x1 + FAR - T.X0) / T.RES) + 2]
            keep(level, shapely.distance(shape, points[at]) - off, at)

        def ground(x, y):
            return float(at_grid(H, np.array([x]), np.array([y]))[0])
        for b in blds:
            keep_off(b['poly'], min(b['low'], ground(*b['poly'].centroid.coords[0])), c['house'])
        for w in t['ways']:
            for i in range(len(w['p']) - 1):
                body, level = LineString(w['p'][i:i + 2]).buffer(w['w'] / 2), min(w['z'][i:i + 2])
                for up, off in ((0.0, c['way']), *c['higher']):
                    keep_off(body, level + up, off)
        for shape, level in beacon.stands():
            keep_off(shape, level, c['house'])
        way = t['lane'] | t['quay']
        storey = ((H - self.low) / self.step).astype(int)
        for k in np.unique(storey[way]):
            keep(self.low + k * self.step, distance_transform_edt(~(way & (storey == k))) * T.RES - c['way'])
        for pc in t['cut_walls']:                              # (behind a wall of a cut its ledge stays free, and so does the ground before its face)
            line = LineString(pc['p'])
            before = beyond_its_ends(line, c['past']).buffer(-pc['front'], single_sided=True)       # (nor before the plane of its face past its ends: a block there hid the corner of the wall)
            body = line.buffer(c['wall'], cap_style='flat')    # (not past its ends: there the rock closes up to the wall, or a hollow stood open between the two)
            keep(float(np.min(pc['low'])), np.minimum(shapely.distance(body, points), shapely.distance(before, points)) - np.where(contains_xy(before, T.GX, T.GY), 0.2, 0.0))
        for f in t['finds']:                                   # (by the height of what holds it: the ground right under a room may be the foot of a cliff)
            keep(max(ground(*f.xy), f.z) - c['root'], np.hypot(T.GX - f.xy[0], T.GY - f.xy[1]) - c['find'])
        kept = [(o['xy'], c['seat']) for o in t['overlooks'].values()] + [(at, c['seat']) for at in L.LOOKOUT['at'].values()]
        kept += [((x, y), c['plant']) for _kind, x, y, _size in L.PLANTS['placed']]
        for (x, y, *_z), r in kept:
            keep(ground(x, y) - c['root'], np.hypot(T.GX - x, T.GY - y) - r)
        x, y = T.GX, T.GY
        for x0, y0, x1, y1 in L.OPEN_SLOTS:
            keep(self.low, np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0.0), np.maximum(np.maximum(y0 - y, y - y1), 0.0)) - 0.2)
        np.minimum.accumulate(self.clear, axis=0, out=self.clear)

    def __call__(self, p, z):
        """At the points p (n, 2), at the heights z (one or n)."""
        k = np.clip(np.ceil((np.broadcast_to(z, len(p)) - self.low) / self.step), 0, len(self.clear) - 1)
        return map_coordinates(self.clear, (k, (p[:, 1] - T.Y0) / T.RES, (p[:, 0] - T.X0) / T.RES), order=1, mode='nearest')

    def everywhere(self):
        """The points of the grid, what stands at any height counted."""
        return self.clear[-1]
