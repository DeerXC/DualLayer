"""What grows on the island and where (DESIGN 6.13): the trees of the groves, the few put by hand the shrubs at the foot of rock and walls and the plants in the pots of the squares, as rows of land.PLANTS'
kinds. Nothing is meshed here: the game draws each row as an instance of a prototype (tools/map/town/plants.py). All is drawn and none of it is stood on.
"""
import math
from typing import NamedTuple

import numpy as np
import shapely
from scipy.ndimage import distance_transform_edt, gaussian_filter
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from .. import ground as G, land as L, sight, spec, terrain as T
from ..geo import seeded
from . import terraces, tubs


class Plant(NamedTuple):
    """One plant: an instance of a prototype."""
    kind: str
    key: str                # its grove and plot: the name tools/map/moved.py compares between two builds
    x: float
    y: float
    z: float                # the ground at its foot
    yaw: float              # radians about the vertical
    size: float             # times the prototype's
    shape: int              # which of the kind's prototypes
    tint: int               # which of the kind's greens
    petals: int = 0         # which of the kind's colours of flowers (land.FLOWERS)

    def crown(self):
        """(radius, base, top) of its crown: metres, the heights over the sea."""
        c = L.PLANTS['kinds'][self.kind]['crown']
        return c['r'] * self.size, self.z + c['base'] * self.size, self.z + c['top'] * self.size


def plots(name, cell, bounds=(T.X0, T.Y0, T.X1, T.Y1)):
    """The plots of a grid of the island, squares of `cell` m, each with a random generator of its own, seeded by the grove and the plot (geo.seeded), which draws everything in it. So a
    plant comes and goes with its own ground, and no other moves (DESIGN 7.10): with one generator for all, a draw skipped on one terrace moved every olive after
    it. Yields the name of the plot ('grove i j'), its south-west corner and the generator."""
    x0, y0, x1, y1 = bounds
    for i in range(int((x1 - x0) // cell)):
        for j in range(int((y1 - y0) // cell)):
            yield '%s %d %d' % (name, i, j), x0 + i * cell, y0 + j * cell, seeded(L.PLANTS['seed'], name, i, j)


def soil(H, x, y):
    """The height of the soil at points (arrays): the drawn ground, or the top of a terrace of the orchard, a solid that stands on ground cut down under it (roofs.orchard)."""
    z = T.surface(H, x, y)
    for o in spec.ORCHARD:
        z = np.where((x >= o['x0']) & (x <= o['x1']) & (y >= o['y0']) & (y <= o['y1']), o['top'], z)
    return z


def under(H, kind, x, y, size):
    """The footing of a plant (terrain.footing): the lowest soil under it and its slope: under the foot of a trunk; for a shrub, which has none, under the middle of its crown."""
    k = L.PLANTS['kinds'][kind]
    r = L.PLANTS['root'] if k['trunk'] else 0.5 * k['crown']['r'] * size
    return T.footing(lambda px, py: soil(H, px, py), x, y, r)


def make(H, kind, key, x, y, rng, size=None):
    """The plant of `kind` at (x, y): its turn, size, prototype and green drawn from `rng`."""
    k = L.PLANTS['kinds'][kind]
    drawn = float(rng.uniform(*k['size']))
    size = size or drawn
    z, _steep = under(H, kind, x, y, size)
    return Plant(kind, key, float(x), float(y), float(z), float(rng.uniform(0, 2 * math.pi)), size, int(rng.integers(k['shapes'])), int(rng.integers(len(k['tints']))))


class Room:
    """Where a plant may stand: the ground, what it keeps clear of, and the plants already there."""

    def __init__(self, t, blds):
        p = L.PLANTS
        self.t, self.plants = t, []
        self.slope = T.slope_of(t['Hc'])
        self.soil = t['land'] & ~t['paved'] & ~t['stairm'] & ~t['hole']
        self.walls = unary_union([b['poly'] for b in blds])
        self.ways = unary_union([LineString(w['p']).buffer(w['w'] / 2) for w in t['ways']])
        self.open = unary_union([Point(*spec.CHURCH_SQUARE).buffer(p['square']), Point(*spec.LIGHTHOUSE).buffer(p['lighthouse'])]
                                + [Point(*o['xy']).buffer(p['bench']) for o in t['overlooks'].values()])
        self.finds = unary_union([Point(*f.xy).buffer(p['find']) for f in t['finds']])
        self.views = unary_union([LineString([a, b]).buffer(r) for a, b, r in spec.VIEWS])        # the lines of sight the houses keep off
        self.terraces = terraces.near(t['terrace_walls'], L.TERRACE_WALL['plant'])                # nor in a wall of the terraces, nor against its face
        self.sights = sight.promised(t, blds)
        for shape in (self.walls, self.ways, self.open, self.finds, self.views):
            shapely.prepare(shape)

    def free(self, plant):
        """True when the plant fits: on soil its kind takes, clear of walls, ways, finds and other crowns, and in no line of sight that is promised."""
        k, at = L.PLANTS['kinds'][plant.kind], Point(plant.x, plant.y)
        iy, ix = T.cell(plant.x, plant.y)
        if not (0 <= iy < T.NY and 0 <= ix < T.NX) or not self.soil[iy, ix] or self.slope[iy, ix] > k['slope']:
            return False
        if self.walls.distance(at) < k['house'] or self.ways.distance(at) < k['way'] or self.finds.contains(at) or self.terraces.contains(at):
            return False
        if under(self.t['Hc'], plant.kind, plant.x, plant.y, plant.size)[1] > L.STEEP:
            return False
        r, base, top = plant.crown()
        if plant.kind != 'shrub' and (self.open.contains(at) or self.views.contains(at)):
            return False
        if any(math.hypot(q.x - plant.x, q.y - plant.y) < L.PLANTS['apart'] * (r + q.crown()[0]) and base < q.crown()[2] and top > q.crown()[1] for q in self.plants):
            return False
        return not any(sight.crosses(eye, target, plant.x, plant.y, r + L.PLANTS['sight'], top + L.PLANTS['sight']) for eye, target in self.sights)

    def add(self, plant):
        """Puts the plant if it fits; says whether it did."""
        fits = self.free(plant)
        if fits:
            self.plants.append(plant)
        return fits


def grow(t, blds):
    """Every plant of the island (a list of Plant): the trees put by hand, the groves, then the shrubs in the room that is left."""
    room = Room(t, blds)
    H = t['Hc']
    for k, (kind, x, y, size) in enumerate(L.PLANTS['placed']):
        room.add(make(H, kind, 'placed %d' % k, x, y, seeded(L.PLANTS['seed'], 'placed', k), size))
    for g in L.PLANTS['groves']:
        area = Polygon(g['area']) if g['area'] else None
        for key, x0, y0, rng in plots(g['name'], g['cell']):
            if rng.random() > g['keep']:
                continue
            for _ in range(L.PLANTS['tries']):                                  # the first place of a few that fits: the ground is small and broken
                x, y = x0 + g['cell'] * rng.random(), y0 + g['cell'] * rng.random()
                if any(math.hypot(x - bx, y - by) < r for bx, by, r in L.PLANTS['bare']):
                    continue
                if T.height_at(H, x, y) >= g['above'] and (area is None or area.contains(Point(x, y))) and room.add(make(H, g['kind'], key, x, y, rng)):
                    break
    shrubs(room)
    return room.plants + paved(t)


def paved(t):
    """The plants of the squares, in their pots, planters and pits (land.PLANTS tubs): the paving takes no other."""
    out = []
    for k, tub in enumerate(tubs.tubs(t)):
        for i, (x, y, z) in enumerate(tubs.roots(tub)):
            key = 'tub %d %d' % (k, i)
            out.append(make(t['Hc'], tub[0], key, x, y, seeded(L.PLANTS['seed'], 'tub', k, i), tub[1])._replace(z=float(z)))
    return out


def flowers(marks):
    """The flowers and the climbers (land.FLOWERS): those of the art, `marks` (kind, front, x, y, z, turn, size) of town/art.py, and those placed by hand. A front has one colour of flowers. A
    pot of the art may also hold a shrub of land.PLANTS."""
    f, out = L.FLOWERS, []
    for k, (kind, front, x, y, z, turn, size) in enumerate(marks):
        rng = seeded(f['seed'], front, kind, round(100 * (x - T.X0)), round(100 * z))
        n = f['kinds'].get(kind) or L.PLANTS['kinds'][kind]
        petals = int(seeded(f['seed'], front).integers(max(1, len(n.get('petals', ())))))
        out.append(Plant(kind, 'mark %d' % k, x, y, z, turn, size, int(rng.integers(n['shapes'])), int(rng.integers(len(n['tints']))), petals))
    for k, (kind, x, y, z, faces, size, petals) in enumerate(f['placed']):
        n, rng = f['kinds'][kind], seeded(f['seed'], 'placed', k)
        out.append(Plant(kind, 'placed %d' % k, x, y, z, math.radians(faces + 90.0), size, int(rng.integers(n['shapes'])), int(rng.integers(len(n['tints']))), petals))
    return out


def herbs(H, pots):
    """The plants of the scenes' pots (scenes.planters), (x, y, z, size) each, as shrubs."""
    return [make(H, 'shrub', 'herb %d' % k, x, y, seeded(L.PLANTS['seed'], 'herb', k), size)._replace(z=float(z)) for k, (x, y, z, size) in enumerate(pots)]


def habitat(room):
    """How likely a shrub is to grow at each cell, from 0 to 1, as one reads a slope: gentle enough to hold soil, at the foot of rock, of a wall or beside a way, where soil and
    water gather, and in patches with bare ground between them (land.PLANTS shrubs)."""
    s, t = L.PLANTS['shrubs'], room.t
    lo, hi = s['gentle']
    gentle = np.clip((hi - room.slope) / (hi - lo), 0.0, 1.0)

    def away(mask):
        """The distance in metres from each cell to the nearest one of the mask."""
        return distance_transform_edt(~mask) * T.RES

    kinds = G.kinds(t)
    each = int(round(T.RES / L.GROUND['texel']))                                          # the map of the kinds is finer than the grid
    rock = np.zeros(t['Hc'].shape, bool)
    seen = kinds[::each, ::each] == G.KIND['rock']
    rock[:seen.shape[0], :seen.shape[1]] = seen
    near = dict(rock=away(rock | t['hole']), wall=away(shapely.contains_xy(room.walls, T.GX, T.GY)), way=away(shapely.contains_xy(room.ways, T.GX, T.GY)))
    foot = np.max([weight * np.exp(-np.maximum(near[what] - L.PLANTS['kinds']['shrub'].get(what, 0.0), 0.0) / fall) for what, (fall, weight) in s['foot'].items()], axis=0)
    noise = gaussian_filter(np.random.default_rng(91).standard_normal(t['Hc'].shape), s['patch'] / T.RES)
    patch = np.clip(0.5 + 1.4 * noise / np.abs(noise).max(), 0.0, 1.0)
    return np.where(room.soil & (t['Hc'] > s['above']), gentle * foot * (s['bare'] + (1.0 - s['bare']) * patch), 0.0)


def shrubs(room):
    """At most one shrub in each square of the grid of land.PLANTS shrubs: at one of its places of habitat over `least`, the better ones likelier, kept with a chance that grows
    with the habitat there."""
    s, t = L.PLANTS['shrubs'], room.t
    chance = habitat(room)
    n = int(round(s['cell'] / T.RES))
    for i in range(T.NX // n):
        for j in range(T.NY // n):
            p = chance[j * n:(j + 1) * n, i * n:(i + 1) * n]
            w = np.where(p > s['least'], p, 0.0).ravel()
            if not w.any():
                continue
            rng = seeded(L.PLANTS['seed'], 'shrub', i, j)
            k = int(rng.choice(w.size, p=w / w.sum()))
            x, y = T.X0 + (i * n + k % n) * T.RES, T.Y0 + (j * n + k // n) * T.RES
            if rng.random() < s['often'] * w[k] / s['least']:
                room.add(make(t['Hc'], 'shrub', 'shrub %d %d' % (i, j), x, y, rng))
