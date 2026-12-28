"""What grows on the island and where (DESIGN 6.13): the trees of the groves, the few put by hand the shrubs at the foot of rock and walls and the plants in the pots of the squares, as rows of land.PLANTS'
kinds. Nothing is meshed here: the game draws each row as an instance of a prototype (tools/map/town/plants.py). All is drawn and none of it is stood on.
"""
import math
from typing import NamedTuple

import numpy as np
import shapely
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from .. import ground as G, land as L, sight, spec, terrain as T
from ..geo import length_along, seeded
from . import beacon, houses as houses_, terraces, tubs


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
    intact: bool = False    # True: gone in the storm night (it stands on what the storm broke)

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
        half = 0.5 * T.RES                                      # (a plant stands up to half a cell off its point)
        rock = np.max([t['rock'].height(T.GX + i, T.GY + j) for i in (-half, 0.0, half) for j in (-half, 0.0, half)], axis=0)
        self.soil = t['land'] & ~t['lane'] & ~t['hole'] & ~t['back'] & (rock < t['Hc'] + 0.05)
        self.walls = unary_union([b['poly'] for b in blds] + [beacon.taken()])
        self.ways = unary_union([LineString(w['p']).buffer(w['w'] / 2) for w in t['ways']])
        self.lines = [(LineString(w['p']), w['w'] / 2, length_along(w['p']), w['z']) for w in t['ways']]
        self.open = unary_union([Point(*spec.CHURCH_SQUARE).buffer(p['square']), Point(*spec.LIGHTHOUSE).buffer(p['lighthouse'])]
                                + [Point(*o['xy']).buffer(p['bench']) for o in t['overlooks'].values()] + [Point(*at).buffer(p['bench']) for at in L.LOOKOUT['at'].values()])
        self.finds = unary_union([Point(*f.xy).buffer(p['find']) for f in t['finds']])
        self.views = unary_union([LineString([a, b]).buffer(r) for a, b, r in spec.VIEWS])        # the lines of sight the houses keep off
        self.terraces = terraces.near(t['terrace_walls'] + t['cut_walls'], L.TERRACE_WALL['plant'])                # nor in a wall of the terraces, nor against its face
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
        if plant.kind != 'shrub' and self.in_a_way(at, r, base):
            return False
        if plant.kind != 'shrub' and (self.open.contains(at) or self.views.contains(at)):
            return False
        if any(math.hypot(q.x - plant.x, q.y - plant.y) < L.PLANTS['apart'] * (r + q.crown()[0]) and base < q.crown()[2] and top > q.crown()[1] for q in self.plants):
            return False
        return not any(sight.crosses(eye, target, plant.x, plant.y, r + L.PLANTS['sight'], top + L.PLANTS['sight']) for eye, target in self.sights)

    def in_a_way(self, at, r, base):
        """True when a crown at `at` comes over a way, or into the wall beside it, lower than a head may pass under it."""
        for line, half, along, z in self.lines:
            if line.distance(at) < half + r + L.PLANTS['beside'] and base < np.interp(line.project(at), along, z) + L.PLANTS['head']:
                return True
        return False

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


def grown(kind, key, x, y, z, turn, size, petals, rng):
    """A plant of land.FLOWERS, its shape and its green drawn from `rng`."""
    n = L.FLOWERS['kinds'][kind]
    return Plant(kind, key, float(x), float(y), float(z), turn, float(size), int(rng.integers(n['shapes'])), int(rng.integers(len(n['tints']))), petals)


def ways_of(t):
    """The ways as one area."""
    return unary_union([LineString(w['p']).buffer(w['w'] / 2) for w in t['ways']])


def borders(t, blds):
    """The low plants along the foot of a rock, or of a wall (land.FLOWERS borders): one draw for each place of a line, so a place left out moves no other."""
    b, out = L.FLOWERS['borders'], []
    ways, houses = ways_of(t), unary_union([h['poly'] for h in blds] + houses_.foot_outlines(t, blds))
    finds = unary_union([Point(*f.xy).buffer(b['find']) for f in t['finds']])
    for row in b['lines']:
        line = LineString(row['line'])
        for k in range(int(line.length / b['every']) + 1):
            rng = seeded(L.FLOWERS['seed'], 'border', row['name'], k)
            u, v, take, turn, size = rng.random(5)
            at = line.interpolate(k * b['every'])
            x, y = at.x + b['wander'] * (2 * u - 1), at.y + b['wander'] * (2 * v - 1)
            kind, petals = row['kinds'][k % len(row['kinds'])]
            least, most = row.get('size', b['size'])
            size = least + (most - least) * size
            z, steep = T.footing(lambda px, py: soil(t['Hc'], px, py), x, y, 0.2 * L.FLOWERS['kinds'][kind]['wide'] * size)    # (a wide one goes into the slope: none stands off it)
            p = Point(x, y)
            if take < b['gap'] or steep > b['steep'] or ways.distance(p) < b['way'] or houses.distance(p) < b['house'] or finds.contains(p):
                continue
            out.append(grown(kind, 'border %s %d' % (row['name'], k), x, y, z, 2 * math.pi * turn, size, petals, rng))
    return out


def edges_of_walls(t):
    """The tops that a plant can fall over: (its name, the points along the edge, the way out at each, the height of the edge, the height of the wall under it)."""
    c = L.TERRACE_WALL
    for piece in t['terrace_walls'] + t['cut_walls']:
        p = piece['p']
        d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        s = np.arange(0.5 * L.FLOWERS['falls']['every'], d[-1], L.FLOWERS['falls']['every'])
        n = -terraces.normals(p)                                                    # the upper tread is on the left of the line
        n = np.stack([np.interp(s, d, n[:, 0]), np.interp(s, d, n[:, 1])], 1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        q = np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1) + n * (c['front'] + c['overhang'])
        top = np.interp(s, d, piece['top'])
        yield 'terrace %.0f %.0f' % tuple(p[0]), q, n, top + c['cap'], top - np.interp(s, d, piece['low'])
    for o in spec.ORCHARD:
        x = np.arange(o['x0'] + 0.5 * L.FLOWERS['falls']['every'], o['x1'], L.FLOWERS['falls']['every'])
        q, n = np.stack([x, np.full(len(x), o['y0'])], 1), np.tile((0.0, -1.0), (len(x), 1))
        yield 'orchard %.0f' % o['y0'], q, n, np.full(len(x), o['top']), o['top'] - soil(t['Hc'], x, np.full(len(x), o['y0'] - 0.4))


def falls(t):
    """What hangs over the tops of the terrace walls beside a way (land.FLOWERS falls)."""
    f, out = L.FLOWERS['falls'], []
    ways = ways_of(t)
    finds = unary_union([Point(*w.xy).buffer(f['find']) for w in t['finds']])
    for name, q, n, top, high in edges_of_walls(t):
        for k in range(len(q)):
            rng = seeded(L.FLOWERS['seed'], 'fall', name, k)
            take, pick, size = rng.random(3)
            at = Point(*(q[k] + 0.3 * n[k]))
            if take > f['often'] or high[k] < f['least'] or not f['clear'] < ways.distance(at) < f['way'] or finds.contains(at):
                continue
            kind, petals = f['kinds'][int(pick * len(f['kinds']))]
            longest = f['reach'] * high[k] / -L.FLOWERS['kinds'][kind]['base']
            size = float(np.clip(longest * (0.8 + 0.2 * size), *f['size']))
            out.append(grown(kind, 'fall %s %d' % (name, k), *q[k], top[k], math.atan2(n[k, 1], n[k, 0]) + 0.5 * math.pi, size, petals, rng))
    return out


def ledges(t):
    """What grows on the ledges of the rock (land.FLOWERS ledges): a plant that stands where the rock is flat round it, and one that hangs where a ledge ends over a drop."""
    f, rock, cell, out = L.FLOWERS['ledges'], t['rock'], L.ROCKSKIN['cell'], []
    ways = ways_of(t)
    shapely.prepare(ways)
    around = np.array([(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)])
    n = int(round(f['cell'] / cell))
    bare = binary_dilation(t['back'], iterations=int(1.5 / T.RES))
    ground = T.surface(t['Hc'], *np.meshgrid(rock.at[0] + cell * np.arange(rock.top.shape[0]), rock.at[1] + cell * np.arange(rock.top.shape[1]), indexing='ij'))
    level = np.maximum(rock.top, ground)
    for i in range(1, rock.top.shape[0] // n - 1):
        for j in range(1, rock.top.shape[1] // n - 1):
            own = rock.top[i * n:(i + 1) * n, j * n:(j + 1) * n]
            if not np.isfinite(own).any():
                continue
            rng = seeded(L.FLOWERS['seed'], 'ledge', i, j)
            take, pick, size, turn = rng.random(4)
            if take > f['often']:
                continue
            order = rng.permutation(n * n)                                                   # the first place of the square that a plant can stand on
            for k in order:
                a, b = i * n + k // n, j * n + k % n
                z = rock.top[a, b]
                if not np.isfinite(z) or z < f['above'] or z < ground[a, b] + 0.15:
                    continue
                rise = level[a + around[:, 0], b + around[:, 1]] - z
                flat, falls_ = np.abs(rise) < f['flat'], rise < -f['drop']
                if not (flat.all() or (flat.sum() >= 4 and 2 <= falls_.sum() and (flat | falls_).all())):
                    continue
                x, y = rock.at[0] + a * cell, rock.at[1] + b * cell
                if bare[T.cell(x, y)]:                                                   # (the rock that stands right at a stair is left bare, to be seen)
                    continue
                if not f['clear'] <= ways.distance(Point(x, y)) <= f['near']:
                    continue
                key = 'ledge %d %d' % (i, j)
                scale = f['size'][0] + (f['size'][1] - f['size'][0]) * size
                if flat.all():
                    kind, petals = f['stands'][int(pick * len(f['stands']))]
                    if kind == 'shrub':
                        small = f['shrub'][0] + (f['shrub'][1] - f['shrub'][0]) * size
                        out.append(make(t['Hc'], kind, key, x, y, rng, small)._replace(z=float(z - 0.05)))
                    else:
                        out.append(grown(kind, key, x, y, z - 0.03, 2 * math.pi * turn, scale, petals, rng))
                else:
                    kind, petals = f['hangs'][int(pick * len(f['hangs']))]
                    way = around[falls_].sum(axis=0)
                    if not way.any():
                        continue
                    way = way / np.hypot(*way)
                    out.append(grown(kind, key, x + 0.5 * cell * way[0], y + 0.5 * cell * way[1], z, math.atan2(way[1], way[0]) + 0.5 * math.pi, scale, petals, rng))
                break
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
