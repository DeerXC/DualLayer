"""The outside of the lighthouse as the body meets it (docs/DESIGN.md 7.13; the lines: solids/beacon.py): the walls of the court, the stair round the west side on its arches, the bench,
the brackets under the gallery, the lantern, and the rock that bears the piers. The tower itself is parts/lighthouse.py.
"""
import functools
import math

import numpy as np

from .. import land as L, spec
from ..mesh import P
from ..solids import beacon as S
from . import goods
from .blocks import tone

STONE = (0.76, 0.67, 0.54)    # the masonry of the stair and the court
PALE = (0.86, 0.79, 0.67)     # its parapets, copings and rings, a step lighter
ROCK = tuple(int(L.ROCK['crag'][i:i + 2], 16) / 255.0 for i in (1, 3, 5))      # the skin of the crag it stands in
BASE = tone(P['stone'], L.TERRACE_WALL['tone']['face'])                        # the laid stone under it, as every wall that holds a bank
COPPER = (0.46, 0.68, 0.60)
TEAL = (0.24, 0.50, 0.50)     # the painted doors
FRAME = (0.13, 0.27, 0.28)    # the frame of the lantern: the teal of the doors, dark, one family with its copper
VAULT = (0.88, 0.84, 0.74)    # the lining of its roof
RIB = (0.50, 0.62, 0.58)      # the ribs under the lining, near its tone: dark, they were a tangle behind the posts
RAIL = (0.90, 0.87, 0.80)
BRASS = (0.78, 0.60, 0.30)
X, Y = spec.LIGHTHOUSE
B, SEAM = spec.BEACON, 0.03   # SEAM: metres that a trim stands out of the face behind it


@functools.lru_cache(maxsize=1)
def calm():
    """In plan, the rock between the tower and the road, where the body of `shoulder` and the island's rock stand: the crag of the market's art and the loose rocks are left out in it."""
    from shapely.geometry import Polygon      # WHY in the function: Blender's Python, which the art is baked with, has no shapely, and it imports this module
    return Polygon(S.ring_of([(row[0], max(row[2], row[4])) for row in B['rock']] + [(row[0], B['crag']) for row in B['ledge'] if row[0] > B['rock'][-1][0]], 0.0))


def borne():
    """In plan, the body of `shoulder` alone."""
    from shapely.geometry import Polygon
    return Polygon(S.ring_of([(row[0], max(row[2], row[4])) for row in B['rock']], 0.0))


@functools.lru_cache(maxsize=1)
def taken():
    """What the lighthouse takes in plan: the tower, its court, the stair with its piers. No rock of the crag, stone or tuft stands in it."""
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union
    foot = Point(*spec.LIGHTHOUSE).buffer(spec.LIGHT['foot'][0][1])
    return unary_union([foot, Polygon(S.court_plan()), Polygon(S.stair_plan()), borne()])


def stands():
    """What the lighthouse takes in plan, each piece with the height of the ground it stands on: no rock over it comes near."""
    from shapely.geometry import Point, Polygon
    return [(Point(*spec.LIGHTHOUSE).buffer(spec.LIGHT['foot'][0][1]), S.FLOOR + B['skirt'][-1][1]), (Polygon(S.court_plan()), S.FLOOR),
            (Polygon(S.stair_plan()), S.FLOOR + B['feet'][0][2]), (borne(), S.FLOOR + B['rock'][-1][1])]


def swept(mesh, outline, a, b, col, extra=(), ends=True):
    """A bar turned from the azimuth a to b: `outline(deg)` gives its section there, (radius, height) of each corner, going round so that its faces look out."""
    turn = S.cuts(a, b, extra)
    rows = [[S.tower_at(r, d, z) for r, z in outline(d)] for d in turn]
    for p, q in zip(rows, rows[1:]):
        for k in range(len(p)):
            j = (k + 1) % len(p)
            mesh.quad(p[k], q[k], q[j], p[j], col, 0, 0.8)
    if ends:
        for row, back in ((rows[0], False), (rows[-1], True)):
            row = row[::-1] if back else row
            for k in range(1, len(row) - 1):
                mesh.tri(row[0], row[k], row[k + 1], col, 0, 0.8)


def bar_section(r0, r1, low, high):
    """The section of a bar from the radius r0 to r1, from `low` to `high`, each a number or a function of the azimuth."""
    f = lambda v, d: v(d) if callable(v) else v
    return lambda d: ((f(r1, d), f(low, d)), (f(r1, d), f(high, d)), (f(r0, d), f(high, d)), (f(r0, d), f(low, d)))


def stair_feet():
    """The treads of the stair for the feet of the figures alone (town/__init__.py footings), as triangles."""
    s = B['stair']
    out = []
    for a, b, z in S.oil_treads():
        p, q, r, t = S.tower_at(s['bed'], a, z), S.tower_at(s['inner'], a, z), S.tower_at(s['inner'], b, z), S.tower_at(s['bed'], b, z)
        out += [(p, q, r), (p, r, t)]
    return np.array(out, np.float64)


def oil_stair(mesh):
    """The stair: the slope the body walks (the stones drawn over it are parts/beacon_steps.py), the parapet, the face with its arches, the piers and their stepped feet, the wall at the end of the landing."""
    s = B['stair']
    top, end, foot, r, inner, bed = s['top'], s['end'], s['foot'], s['r'], s['inner'], s['bed']
    out, within = S.outer, lambda d: S.outer(d) - (r - inner)                         # the outer face, the inner face of the parapet
    head, cap = (lambda d: line(d) + S.parapet_tops(d)[0]), (lambda d: line(d) + S.parapet_tops(d)[1])
    line, extra = S.line, [foot, *S.edges(), *(row[0] for row in s['wide'])]
    wide = math.degrees(S.END_WALL / r)
    walk = lambda d: ((within(d) + 0.02, line(d)), (bed, line(d)))
    with mesh.part('stone'):
        with mesh.collider():
            for a, b in zip(S.cuts(end, top, [foot]), S.cuts(end, top, [foot])[1:]):
                p, q = [S.tower_at(*pt[:1], a, pt[1]) for pt in walk(a)], [S.tower_at(*pt[:1], b, pt[1]) for pt in walk(b)]
                mesh.quad(p[0], q[0], q[1], p[1], PALE, 0, 0.8)
            swept(mesh, bar_section(bed, r, S.FLOOR - 0.6, S.FLOOR), top, top + s['over'], PALE)
            swept(mesh, bar_section(lambda d: within(d) - 0.05, lambda d: out(d) + 0.07, head, cap), end, top, PALE, extra)            # the coping
            swept(mesh, bar_section(bed, out, head, cap), end, end + wide, PALE)
        swept(mesh, bar_section(lambda d: out(d) - 0.02, lambda d: out(d) + 0.05, lambda d: line(d) - 0.14, lambda d: line(d) + 0.05), end, top, PALE, extra)                  # a band at the walk's height
        swept(mesh, bar_section(bed, out, s_low(S.LOW), head), end, end + wide, PALE)                                                      # the wall at the end of the landing
        for a, w, spring in S.stair_arches():                                                                                                   # the rings of the arches, drawn
            arch_ring(mesh, a, w, spring)
    with mesh.part('masonry'):
        turn = S.cuts(end, top, extra)
        for a, b in zip(turn, turn[1:]):
            m = S.soffit(0.5 * (a + b))
            za, zb = (S.soffit(a), S.soffit(b)) if m else (None, None)
            low = lambda d, z: z if z is not None else arch_spring(d) if m else S.FLOOR + pier_of(0.5 * (a + b))[2]
            la, lb = low(a, za), low(b, zb)
            mesh.quad(S.tower_at(within(b), b, line(b)), S.tower_at(within(a), a, line(a)), S.tower_at(within(a), a, head(a)), S.tower_at(within(b), b, head(b)), PALE, 0, 0.8)    # the parapet, inside
            mesh.quad(S.tower_at(out(a), a, la), S.tower_at(out(b), b, lb), S.tower_at(out(b), b, head(b)), S.tower_at(out(a), a, head(a)), STONE, 0, 0.8)                         # the face
            if m:
                mesh.quad(S.tower_at(r, b, lb), S.tower_at(r, a, la), S.tower_at(bed, a, la), S.tower_at(bed, b, lb), tone(STONE, 0.6), 0, 0.8)                                # the vault
        for a, b, z in B['feet']:
            low = S.FLOOR + z
            for d, back in ((a, True), (b, False)):                                                                                       # the two sides of a pier, up to the spring of the arch there
                high = line(d) if d in (end, top) else arch_spring(d)
                q = [S.tower_at(bed, d, low), S.tower_at(out(d), d, low), S.tower_at(out(d), d, high), S.tower_at(bed, d, high)]
                mesh.quad(*(q if back else q[::-1]), tone(STONE, 1.0 if d in (end, top) else 0.7), 0, 0.8)
            for f0, f1, rad, z0, z1 in S.foot_steps((a, b, z)):
                swept(mesh, bar_section(bed, rad, z0, z1), f0, f1, tone(STONE, 0.95))


def s_low(z):
    """A little under a height: what stands on a floor starts in it."""
    return z - 0.14


def pier_of(deg):
    """The pier (a row of spec.BEACON `feet`) at an azimuth."""
    return min(B['feet'], key=lambda f: abs(0.5 * (f[0] + f[1]) - deg))


def arch_spring(deg):
    """The height from which the arch nearest an azimuth springs."""
    return min(S.stair_arches(), key=lambda a: abs(a[0] - deg))[2]


def arch_ring(mesh, a, w, spring):
    """The ring of stones round an arch on the face of the stair, drawn a little out of it, and the plain stones it springs from."""
    r, depth = B['stair']['r'], B['crown'][1]
    n = 9
    def on(q, t, d):
        return S.tower_at(r + d, a + math.degrees(q * math.cos(t) / r), spring + q * math.sin(t))
    with mesh.part('stone', False):
        for k in range(n):
            t0, t1 = math.pi * k / n, math.pi * (k + 1) / n
            col = tone(PALE, 0.94 + 0.06 * (k % 2))
            mesh.quad(on(w, t0, SEAM), on(w + depth, t0, SEAM), on(w + depth, t1, SEAM), on(w, t1, SEAM), col, 0, 0.8)
            mesh.quad(on(w + depth, t0, 0), on(w + depth, t1, 0), on(w + depth, t1, SEAM), on(w + depth, t0, SEAM), col, 0, 0.8)


def court_walls(mesh):
    """The walls that hold the court with their parapets, a post at each end of them that goes down to the wall's own foot (it stands out of the wall: ended at the court, its foot hung over the ground outside), and the bench beside the door."""
    W, F = B['wall'], S.FLOOR
    edge = lambda d: S.value_at(B['court'], d)
    for a, b, foot in B['walls']:
        extra = [row[0] for row in B['court']]
        out = lambda d0, d1, z0, z1: (lambda d: ((edge(d) + d1, F + z0), (edge(d) + d1, F + z1), (edge(d) - d0, F + z1), (edge(d) - d0, F + z0)))
        with mesh.part('masonry'):
            swept(mesh, out(W['thick'], 0.0, foot, W['high']), a, b, STONE, extra)
        with mesh.part('stone'):
            with mesh.collider():                                             # the slabs on it are drawn by parts/beacon_steps.py
                swept(mesh, out(W['thick'] + 0.05, 0.08, W['high'], W['high'] + W['cap']), a, b, PALE, extra)
            for d in (a + 2.0, b - 2.0):
                w = math.degrees(0.27 / edge(d))
                swept(mesh, bar_section(edge(d) - W['thick'] - 0.09, edge(d) + 0.09, F + foot, F + 1.05), d - w, d + w, PALE)
    *spans, out_by, high = B['plinth']
    with mesh.part('stone', False):
        for a, b in spans:                                                    # the plain course at the foot of the shaft
            swept(mesh, bar_section(4.0, spec.LIGHT['r0'] - 0.08 + out_by, F - 0.05, F + high), a, b, PALE)
    a, b, deep, high = B['bench']
    wall = spec.LIGHT['r0'] - 0.15
    with mesh.part('stone'):
        swept(mesh, bar_section(wall, wall + deep, F + high - 0.12, F + high), a, b, PALE)
        for d in (a + 3.0, 0.5 * (a + b), b - 3.0):
            swept(mesh, bar_section(wall, wall + deep - 0.1, F - 0.05, F + high - 0.12), d - 1.8, d + 1.8, tone(PALE, 0.9))


def portal(mesh):
    """The stone arch round the door of the court (V3): jambs of blocks, a ring of stones with its keystone, and in it a fanlight over the door. Drawn only; the lantern hangs in it (parts/favours.py)."""
    D = B['portal']
    half, spring, deep, r, n = D['half'], D['spring'], D['ring'], spec.LIGHT['r0'], 11
    def on(u, z, out):
        return X + math.sqrt(r * r - u * u) - 0.1 + out, Y + u, S.FLOOR + z
    def block(corners, out, col):
        face = [on(u, z, out) for u, z in corners]
        back = [on(u, z, -0.45) for u, z in corners]      # into the wall, which leans away from the stones: from beside the door the sky showed between them
        mesh.quad(*face, col, 0, 0.8)
        for k in range(4):
            j = (k + 1) % 4
            mesh.quad(back[k], back[j], face[j], face[k], tone(col, 0.92), 0, 0.8)
    with mesh.part('stone', False):
        for side in (-1, 1):
            for k in range(6):
                wide = deep + 0.12 * (k % 2)
                z0, z1 = spring * k / 6, spring * (k + 1) / 6
                row = [(side * half, z0), (side * (half + wide), z0), (side * (half + wide), z1), (side * half, z1)]
                block(row if side > 0 else row[::-1], D['out'] - 0.03 * (k % 2), tone(PALE, 0.95 + 0.05 * (k % 2)))
        for k in range(n):
            t0, t1 = math.pi * k / n, math.pi * (k + 1) / n
            key = 0.10 if k == n // 2 else 0.0
            block([(q * math.cos(t), spring + q * math.sin(t)) for q, t in ((half, t0), (half + deep + key, t0), (half + deep + key, t1), (half, t1))], D['out'] + 0.5 * key, tone(PALE, 0.95 + 0.05 * (k % 2)))
    with mesh.part('glass', False):
        for k in range(12):
            t0, t1 = math.pi * k / 12, math.pi * (k + 1) / 12
            mesh.tri(on(0.0, spring, 0.12), on(half * math.cos(t0), spring + half * math.sin(t0), 0.12), on(half * math.cos(t1), spring + half * math.sin(t1), 0.12), P['glass'], 0, 0.3)
    with mesh.part('wood', False):
        block([(-half, spring - 0.06), (half, spring - 0.06), (half, spring + 0.06), (-half, spring + 0.06)], 0.17, TEAL)
        for k in range(1, D['rays'] + 1):
            t = math.pi * k / (D['rays'] + 1)
            mesh.tube(on(0.0, spring, 0.14), on(half * math.cos(t), spring + half * math.sin(t), 0.14), 0.025, 0.025, TEAL, n=4)


def revolved(mesh, profile, col, inward=False):
    """A surface of revolution on the tower's axis from the foot of `profile` ((radius, height), ..) to its head, its faces out or `inward`."""
    turn = S.cuts(0.0, 360.0)
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        for a, b in zip(turn, turn[1:]):
            q = [S.tower_at(r0, a, z0), S.tower_at(r0, b, z0), S.tower_at(r1, b, z1), S.tower_at(r1, a, z1)]
            mesh.quad(*(q[::-1] if inward else q), col, 0, 0.6)


def vault(foot, low, rise, eye, n=24):
    """The profile of a dome: a quarter of an ellipse from the radius `foot` at the height `low` up to the radius `eye`. WHY so many
    rings: the sun falls in hard steps on flat faces, and on nine the edge of a step ran up and down the dome in blocks."""
    last = math.acos(eye / foot)
    return [(foot * math.cos(last * k / n), low + rise * math.sin(last * k / n)) for k in range(n + 1)]


def gallery_edge(mesh):
    """What bears the gallery: a ring of stone round the neck of the shaft, slender brackets over it, and the moulded edge they carry. Drawn only: no body comes there."""
    L, top = spec.LANTERN, spec.LIGHT_TOP
    K = L['brackets']
    with mesh.part('stone', False):
        edge = [(r, top + z) for r, z in L['cornice']]
        under = next(k for k, (p, q) in enumerate(zip(edge, edge[1:])) if q[1] == p[1] and q[0] > p[0])
        for k, (p, q) in enumerate(zip(edge, edge[1:])):                                       # its underside dark: in the tone of the brackets it swallowed them from the quay
            revolved(mesh, [p, q], tone(STONE, 0.55) if k == under else PALE)
        half = 0.5 * K['wide']
        for k in range(K['n']):
            a = 360.0 * (k + 0.5) / K['n']
            side = [[S.tower_at(r, a + math.degrees(u / r), top + z) for r, z in K['line']] for u in (-half, half)]
            for p in range(len(K['line'])):
                q = (p + 1) % len(K['line'])
                mesh.quad(side[0][p], side[0][q], side[1][q], side[1][p], tone(PALE, 0.95), 0, 0.8)
            for line in (side[0][::-1], side[1]):                                              # its two cheeks, fans from the corner at the wall under the slab
                for p in range(len(line)):
                    corner = line[-1] if line is side[1] else line[0]
                    tri = (corner, line[p], line[(p + 1) % len(line)])
                    if min(math.dist(tri[m], tri[m - 1]) for m in range(3)) > 1e-4:
                        mesh.tri(*tri, tone(PALE, 0.95), 0, 0.8)


def lantern_house(mesh):
    """The lantern: a low wall, eight posts with two rings across them, a gutter, and a ribbed dome of copper, half a ball over a ribbed vault, with its vent, a ball and a
    lightning rod. A door stands open on the east and on the west. The clear panes are drawn
    by the game (src/scene/Lamps.h AddPanes): the glass of the town is dark and whole, and here the lens and the sky are seen through it."""
    L, top = spec.LANTERN, spec.LIGHT_TOP
    r, posts, (deep, wide) = L['r'], L['posts'], L['post']
    up = lambda profile: [(q, top + z) for q, z in profile]
    around = lambda section, a=0.0, b=360.0: swept(mesh, bar_section(*section[:2], top + section[2], top + section[3]), a, b, section[4], ends=b - a < 360.0)
    with mesh.part('glass'), mesh.collider():                                                  # the panes stop the body: 18 sides, open under the heads of the doors
        for k in range(18):
            low, head = top + (L['door'] if k in (0, 17, 8, 9) else 0.0), top + L['inner'][1]
            mesh.quad(*(S.tower_at(r, 20.0 * q, z) for q, z in ((k, low), (k + 1, low), (k + 1, head), (k, head))), P['glass'], 0, 0.2, 0.3)
    half = len(posts) // 2
    with mesh.part('stone', False):
        for a, b in ((posts[0], posts[half - 1]), (posts[half], posts[-1])):
            around((r - 0.11, r + 0.13, 0.0, 0.14, tone(PALE, 0.95)), a, b)
            around((r - 0.11, r + 0.07, 0.14, L['sill'] - 0.10, PALE), a, b)
            around((r - 0.15, r + 0.15, L['sill'] - 0.10, L['sill'], tone(PALE, 1.06)), a, b)
    with mesh.part('iron', False):
        for k, a in enumerate(posts):
            foot = 0.0 if k % half in (0, half - 1) else L['sill']                             # the four beside a door stand on the floor
            mesh.box(S.tower_at(r - 0.02, a, top + 0.5 * (foot + L['head'])), (deep, wide, L['head'] - foot), math.radians(a), FRAME)
        for ring in (L['door'], L['ring']):
            around((r - 0.06, r + 0.035, ring, ring + 0.06, FRAME))
        around((L['inner'][0] - 0.02, L['eave'][0][0], L['head'], L['eave'][1][1], FRAME))
        revolved(mesh, up(L['eave']), FRAME)
    (dr, dz, rise), eye = L['dome'], L['eye']
    skin, under = up(vault(dr, dz, rise, eye)), up(vault(*L['inner'], eye))
    crown, (vr, vz) = skin[-1][1], L['vent']
    # WHY trim: a surface of the role roof is drawn with courses of tiles, which on the copper were blocks with a jagged edge
    with mesh.part('trim'):
        revolved(mesh, skin, COPPER)
        revolved(mesh, [(vr, crown - 0.05), (vr, crown + vz), (vr + 0.10, crown + vz + 0.02), (vr + 0.10, crown + vz + 0.07), (0.14, crown + vz + 0.17), (0.07, crown + vz + 0.24)], COPPER)
        revolved(mesh, under, VAULT, inward=True)
    with mesh.part('trim', False):
        for a in posts:                                                                        # a rib on each post, over the copper and under the vault
            for line, out, thick, col in ((skin, 0.01, 0.040, tone(COPPER, 0.86)), (under, -0.02, 0.035, RIB)):
                mesh.line([S.tower_at(q + out, a, z) for q, z in line], thick, col, n=6)
        for k in range(12):                                                                    # the slots of the vent
            mesh.box(S.tower_at(vr, 30.0 * k, crown + 0.5 * vz), (0.02, 0.06, 0.6 * vz), math.radians(30.0 * k), tone(COPPER, 0.45))
    with mesh.part('iron', False):
        revolved(mesh, [(eye - 0.10, under[-1][1] - 0.06), (eye + 0.04, under[-1][1] - 0.10), (eye + 0.06, under[-1][1] + 0.02)], BRASS)
        b = L['ball']
        ball = crown + vz + 0.20 + b
        revolved(mesh, [(b * math.cos(t), ball + b * math.sin(t)) for t in (math.pi * (k / 8 - 0.5) for k in range(9))], BRASS)
        mesh.tube(S.tower_at(0.0, 0.0, ball), S.tower_at(0.0, 0.0, ball + 1.90), 0.045, 0.014, FRAME, n=6)


def gallery_rail(mesh):
    """The rail of the gallery as it is seen (what stops the body is a whole ring, parts/lighthouse.py): slender posts with a ball, a hand rail and two thin bars, pale, so that it stays behind the lantern and the sea is seen through it."""
    R, top, r = spec.LANTERN['rail'], spec.LIGHT_TOP, spec.LIGHT['gallery_r'] - 0.09
    with mesh.part('iron', False):
        for k in range(R['n']):
            a = R['first'] + 360.0 * k / R['n']
            mesh.tube(S.tower_at(r, a, top), S.tower_at(r, a, top + 0.05), 0.07, 0.05, RAIL, n=8)
            mesh.tube(S.tower_at(r, a, top), S.tower_at(r, a, top + R['high']), 0.030, 0.024, RAIL, n=8, cap=False)
            for d0, d1, q0, q1 in ((-0.05, 0.0, 0.026, 0.05), (0.0, 0.05, 0.05, 0.012)):
                mesh.tube(S.tower_at(r, a, top + R['high'] + 0.075 + d0), S.tower_at(r, a, top + R['high'] + 0.075 + d1), q0, q1, RAIL, n=8)
        turn = S.cuts(0.0, 360.0)
        for z, thick in (*((z, 0.016) for z in R['bars']), (R['high'], 0.040)):
            mesh.line([S.tower_at(r, d, top + z) for d in turn], thick, RAIL, n=8)


def outside(mesh):
    """All of it but the lantern, which stands with the lamp room (parts/lighthouse.py)."""
    oil_stair(mesh)
    court_walls(mesh)
    gallery_edge(mesh)
    portal(mesh)
    keepers_things(mesh)


def keepers_things(mesh):
    """What the keeper leaves by the wall of the court (spec.BEACON `oil`, `rope`): two cans of oil and a coil of rope, heavy enough for a night of wind. Drawn only."""
    for k, (deg, r) in enumerate(B['oil']):
        x, y, z = S.tower_at(r, deg, S.FLOOR + 0.015)
        w, high, tin = 0.15 - 0.02 * k, 0.40 - 0.08 * k, (TEAL, (0.62, 0.36, 0.22))[k]
        with mesh.part('iron', False):
            mesh.cyl((x, y), w, w, z, z + high, tin, n=12)
            mesh.cyl((x, y), w + 0.008, w + 0.008, z + 0.8 * high, z + 0.8 * high + 0.03, tone(tin, 0.75), n=12)
            mesh.cyl((x, y), w, 0.045, z + high, z + high + 0.10, tone(tin, 0.9), n=12)
            mesh.cyl((x, y), 0.045, 0.045, z + high + 0.10, z + high + 0.15, P['dark'], n=8)
            mesh.tube((x - 0.10, y, z + high + 0.07), (x, y, z + high + 0.21), 0.012, 0.012, P['dark'], n=5)
            mesh.tube((x, y, z + high + 0.21), (x + 0.10, y, z + high + 0.07), 0.012, 0.012, P['dark'], n=5)
    goods.coil(goods.At(mesh, S.tower_at(B['rope'][1], B['rope'][0], S.FLOOR + 0.015)), 0.34, 3, 0.026)


def shoulder(mesh):
    """The base that bears the piers, one body of laid stone in large faces: from beside the road up to the seats of the feet (spec.BEACON `rock`)."""
    # Its foot turns away from the road faster than its top, so the face between them winds: in one tall row of flat faces the two triangles of a side looked two ways, and the light went round
    # the base in stripes. In low rows each face turns a little from the one below it. (More sides alone leave the stripes: both edges keep their directions.)
    given, make = np.array(B['rock']), B['rock_faces']
    turn = np.linspace(given[0, 0], given[-1, 0], make['sides'] + 1)
    lean = np.linspace(0.0, 1.0, make['rows'] + 1)
    rows = [[S.tower_at(r, d, S.FLOOR + z) for r, z in ((r0, z0), *((r0 + u * (r1 - r0), z0 + (make['upright'] + (1.0 - make['upright']) * u) * (z1 - z0)) for u in lean), (r1, 0.6 * z2 + 0.4 * z1), (r1 - 0.12, z2), (B['stair']['bed'], z2))]
            for d, z0, r0, z1, r1, z2 in np.stack([turn, *(np.interp(turn, given[:, 0], k) for k in given.T[1:])], 1)]
    with mesh.part('masonry'):
        for p, q in zip(rows, rows[1:]):
            for k in range(len(p) - 1):
                mesh.tri(p[k], q[k], q[k + 1], BASE, 0, 0.9)
                mesh.tri(p[k], q[k + 1], p[k + 1], BASE, 0, 0.9)
        for row, back in ((rows[0], False), (rows[-1], True)):
            low = S.tower_at(B['stair']['bed'], (B['rock'][-1] if back else B['rock'][0])[0], row[0][2])
            face = [low, *row]
            face = face[::-1] if back else face
            for k in range(1, len(face) - 1):
                mesh.tri(face[0], face[k], face[k + 1], BASE, 0, 0.9)
    rng = np.random.default_rng(23)
    with mesh.part('rock', False):                                            # loose stones on the ledge between the piers, half sunk
        for d, r, size in B['rubble']:
            x, y, z = S.tower_at(r, d, S.ground_top(d))
            foot = [(x + size * q * math.cos(t), y + size * q * math.sin(t)) for t, q in ((2 * math.pi * (k + rng.uniform(-0.25, 0.25)) / 5, rng.uniform(0.45, 0.62)) for k in range(5))]
            high = size * rng.uniform(0.45, 0.7)
            head = [(x + 0.62 * (u - x), y + 0.62 * (v - y), z + high * rng.uniform(0.85, 1.1)) for u, v in foot]
            for k in range(5):
                j = (k + 1) % 5
                mesh.quad((*foot[k], z - 0.1), (*foot[j], z - 0.1), head[j], head[k], tone(ROCK, L.ROCK['tones'][k % 3]), 0, 0.9)
                mesh.tri(head[k], head[j], (x, y, z + high), tone(ROCK, 1.05), 0, 0.9)
