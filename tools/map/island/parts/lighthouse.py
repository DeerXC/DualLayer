"""The lighthouse (docs/DESIGN.md 5.4, 7.13, 7.8): the landmark seen from the first frame, and, in B, the place of the keeper's log.

Three rooms stand over one another in it. A door in the east face, where the lighthouse road ends, opens on a ground room with a closed ceiling; under the lamp room is the keeper's room
(spec.KEEPER), and nothing is built between the two: that climb is a fade. A ladder goes from the keeper's room through a hatch into the lamp room, which has the great lamp on an open iron stand
(spec.LAMP; dark: the finale lights it), a glass wall with two doors to the gallery, and the gallery ring outside it with a rail. The walls are one solid surface, outside and in, tapering
from 4.2 m at the foot to 3.0 m at the gallery.
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from . import beacon
from .beacon import TEAL
from .blocks import tone
from .looks import CUBE, CYLINDER, INK, PAPER

STONE = (0.80, 0.72, 0.60)   # the warm dressed stone of the frames, the gallery and the stair
LIME = (0.92, 0.89, 0.82)    # the white lime of the shaft
DARK = (0.36, 0.31, 0.27)    # the bare stone of the shaft behind the arches, which lies in their shade
N = 18                       # sides of the tower (one side is the door: 1.46 m)
FINE = 4                     # how many each of them is cut into outside


def radius(z):
    """The outer radius at a height z over the floor of the ground room (4.2 m at the floor, 3.0 m at the lamp room, wider down into the crag)."""
    L = spec.LIGHT
    low = L['foot']
    return float(np.interp(z, [*(h for h, _ in low), -1.0, 3.0, 9.0, 11.0, L['top']], [*(r for _, r in low), L['r0'], 3.9, 3.4, 3.3, 3.0]))


def levels():
    return [*(h for h, _ in spec.LIGHT['foot']), -1.0, 0.0, 2.4, 3.0, 9.0, 11.0, 13.0, 16.0, spec.LIGHT['top']]


def face_triangles(a, b, c, d):
    """The triangles of a four-sided face; a side of no length gives none."""
    return [t for t in ((a, b, c), (a, c, d)) if min(math.dist(t[k], t[k - 1]) for k in range(3)) > 1e-4]


def shaft_side(p, b0, b1, za, zb):
    """A strip of the shaft's outside between two angles and two heights, `p` its points: the triangles of its lower part, which is bare stone under the walk of the stair (V3: dark behind
    the arches; white there read as sky), and the height at each angle where that part ends."""
    m0, m1 = (min(zb, max(za, beacon.S.line(math.degrees(b) % 360.0) - spec.LIGHT['floor'] - 0.12)) if 60.0 < math.degrees(b) % 360.0 < 340.0 else min(zb, max(za, 0.0)) for b in (b0, b1))
    return face_triangles(p(radius(za), b0, za), p(radius(za), b1, za), p(radius(m1), b1, m1), p(radius(m0), b0, m0)), m0, m1


def shell(mesh):
    """The tower: outer wall, inner wall, the door; solid. Outside it is cut finer than inside (FINE to a side): seen from the stair, a side of 1.4 m read as a prism."""
    L = spec.LIGHT
    x, y = spec.LIGHTHOUSE
    f = L['floor']
    zs = levels()
    door_i = int(round(L['door_deg'] / (360.0 / N))) % N
    with mesh.part('stone'):
        for i in range(N):
            a0, a1 = 2 * math.pi * i / N - math.pi / N, 2 * math.pi * (i + 1) / N - math.pi / N          # side i is centred on the angle of 360 i / N degrees
            for k in range(len(zs) - 1):
                za, zb = zs[k], zs[k + 1]
                if i == door_i and zb <= 2.4 + 1e-6 and za >= 0.0 - 1e-6:                            # the door: 2.4 m high
                    continue
                ro0, ro1 = radius(za), radius(zb)
                ri0, ri1 = ro0 - L['wall'], ro1 - L['wall']
                p = lambda r, a, z: (x + r * math.cos(a), y + r * math.sin(a), f + z)
                for j in range(FINE):
                    b0, b1 = a0 + (a1 - a0) * j / FINE, a0 + (a1 - a0) * (j + 1) / FINE
                    lower, m0, m1 = shaft_side(p, b0, b1, za, zb)                                                # outside: stone up to the walk of the stair, white over it
                    for corners in lower:
                        with mesh.part('masonry'):
                            mesh.tri(*corners, DARK, 0, 0.8)
                    for corners in face_triangles(p(radius(m0), b0, m0), p(radius(m1), b1, m1), p(ro1, b1, zb), p(ro1, b0, zb)):
                        mesh.tri(*corners, LIME, 0, 0.7)
                if za < -1.0:                                                                                      # (in the crag there is no room)
                    continue
                with mesh.collider():                                                                              # inside: drawn by the art (art/summit/lighthouse.py)
                    mesh.quad(p(ri0, a1, za), p(ri0, a0, za), p(ri1, a0, zb), p(ri1, a1, zb), LIME, 0, 0.8)
                    if za == -1.0:
                        mesh.quad(p(ri0, a0, za), p(ri0, a1, za), p(ro0, a1, za), p(ro0, a0, za), STONE, 0, 0.8)   # the wall's lower end, under the floor
        # the door: a lintel over it, and the reveals (the faces of the wall at its sides)
        a0, a1 = 2 * math.pi * door_i / N - math.pi / N, 2 * math.pi * (door_i + 1) / N - math.pi / N
        ro, ri = radius(2.4), radius(2.4) - L['wall']
        for z0, z1 in ((2.4, 3.0),):
            p = lambda r, a, z: (x + r * math.cos(a), y + r * math.sin(a), f + z)
            mesh.quad(p(ro, a0, 2.4), p(ro, a1, 2.4), p(ro, a1, 3.0), p(ro, a0, 3.0), STONE, 0, 0.7)
        with mesh.collider():
            for a in (a0, a1):
                mesh.quad((x + ri * math.cos(a), y + ri * math.sin(a), f), (x + ro * math.cos(a), y + ro * math.sin(a), f),
                          (x + ro * math.cos(a), y + ro * math.sin(a), f + 2.4), (x + ri * math.cos(a), y + ri * math.sin(a), f + 2.4), STONE, 0, 0.8)


def shaft_openings(mesh):
    """The door of the oil store on the landing (shut), and the windows: drawn on the shaft, a pane or planks and a frame of stone round them."""
    B = spec.BEACON
    a, half, spring = B['store']
    low = B['stair']['low']
    rows = [(a, half, low, low + spring, TEAL)] + [(*w, P['glass']) for w in B['windows']]
    for deg, w, sill, spring, col in rows:
        def on(u, z, out):
            r = radius(z)
            return beacon.S.tower_at(r + out, deg + math.degrees(u / r), spec.LIGHT['floor'] + z)
        turn = [math.pi * k / 8 for k in range(9)]
        line = [(w, sill)] + [(w * math.cos(t), spring + w * math.sin(t)) for t in turn] + [(-w, sill)]
        wide = [(w + 0.24, sill)] + [((w + 0.24) * math.cos(t), spring + (w + 0.24) * math.sin(t)) for t in turn] + [(-w - 0.24, sill)]
        with mesh.part('wood' if col is TEAL else 'glass', False):
            for p, q in zip(line, line[1:]):
                mesh.tri(on(0.0, sill, 0.05), on(*p, 0.05), on(*q, 0.05), col, 0, 0.6)
        with mesh.part('stone', False):
            for p, q, r, s in zip(line, wide, wide[1:], line[1:]):
                mesh.quad(on(*p, 0.09), on(*q, 0.09), on(*r, 0.09), on(*s, 0.09), STONE, 0, 0.8)
                mesh.quad(on(*q, 0.0), on(*r, 0.0), on(*r, 0.09), on(*q, 0.09), STONE, 0, 0.8)


def shaft_accents(mesh):
    """What breaks the plain lime of the shaft, drawn on it: two string courses of dressed stone, and a few ragged places where the lime has come off the stones under it (spec.BEACON `bands`, `bare`)."""
    f = spec.LIGHT['floor']
    def patch(a, b, z0, z1, out, col):
        """A stone in the round wall between two angles and two heights, its face `out` of it, with its edges."""
        def at(d, z, q):
            return beacon.S.tower_at(radius(z) + q, d, f + z)
        n = max(1, round((b - a) / 5.0))
        turn = [a + (b - a) * k / n for k in range(n + 1)]
        for p, q in zip(turn, turn[1:]):
            mesh.quad(at(p, z0, out), at(q, z0, out), at(q, z1, out), at(p, z1, out), col, 0, 0.7)
            mesh.quad(at(p, z1, out), at(q, z1, out), at(q, z1, -0.02), at(p, z1, -0.02), col, 0, 0.7)
            mesh.quad(at(q, z0, out), at(p, z0, out), at(p, z0, -0.02), at(q, z0, -0.02), col, 0, 0.7)
        if b - a < 359.0:
            mesh.quad(at(a, z0, -0.02), at(a, z0, out), at(a, z1, out), at(a, z1, -0.02), col, 0, 0.7)
            mesh.quad(at(b, z0, out), at(b, z0, -0.02), at(b, z1, -0.02), at(b, z1, out), col, 0, 0.7)
    rng = np.random.default_rng(41)
    with mesh.part('stone', False):
        for foot, high, out in spec.BEACON['bands']:
            patch(0.0, 360.0, foot, foot + 0.6 * high, 0.6 * out, STONE)
            patch(0.0, 360.0, foot + 0.6 * high, foot + high, out, tone(STONE, 1.05))
        for deg, half, foot, rows in spec.BEACON['bare']:
            for k in range(rows):
                reach = half * math.sqrt(max(0.1, 1.0 - ((k + 0.5) / rows * 2 - 1) ** 2))              # an oval of stones, each course ending where it likes
                d, end = deg - reach * rng.uniform(0.7, 1.1), deg + reach * rng.uniform(0.7, 1.1)
                while d < end:
                    wide = rng.uniform(5.0, 9.0)
                    patch(d, d + wide - 0.35, foot + 0.36 * k, foot + 0.36 * k + 0.335, 0.03, tone(STONE, rng.choice((0.86, 0.94, 1.0))))
                    d += wide


def strips(r, holes=(), cuts=None):
    """A round floor of radius `r` round the axis as strips that run east and west, each four corners (east, north) counter-clockwise from above. `holes`: the openings in it (x0, x1, y0, y1),
    each inside the round; a strip ends at a hole and goes on behind it. `cuts`: where one strip ends and the next
    begins; the art lays its boards with them. The first cut lies a little in from the edge of the round, where a strip would be a line."""
    if cuts is None:
        cuts = [-r * math.cos(math.pi * (k + 0.25) / 12.5) for k in range(13)]
    cuts = sorted({*cuts} | {y for h in holes for y in h[2:]})
    out = []
    for y0, y1 in zip(cuts, cuts[1:]):
        w0, w1 = (math.sqrt(max(0.0, r * r - y * y)) for y in (y0, y1))
        left = (-w0, -w1)
        for x0, x1, h0, h1 in sorted(holes):
            if h0 < 0.5 * (y0 + y1) < h1:
                out.append(((left[0], y0), (x0, y0), (x0, y1), (left[1], y1)))
                left = (x1, x1)
        out.append(((left[0], y0), (w0, y0), (w1, y1), (left[1], y1)))
    return out


def hatch():
    """The opening of the lamp room's floor: the hatch that the climber passes, and the ladder at its east side with room for a hand behind it."""
    x0, _x1, y0, y1 = spec.KEEPER['hatch']
    D = spec.KEEPER['ladder']
    return x0, D['x'] + 0.5 * D['thick'] + D['free'], y0, y1


def round_floor(mesh, top, r, holes=()):
    """A floor of boards inside the wall, spec.LIGHT `slab` thick, its top at the height `top`: the top, the underside and the sides of its holes."""
    x, y = spec.LIGHTHOUSE
    low = top - spec.LIGHT['slab']
    for q in strips(r, holes):
        mesh.quad(*((x + u, y + v, top) for u, v in q), P['wood'], 0, 0.8)
        mesh.quad(*((x + u, y + v, low) for u, v in q[::-1]), tone(P['wood'], 0.8), 0, 0.8)
    for x0, x1, y0, y1 in holes:
        around = ((x0, y0), (x0, y1), (x1, y1), (x1, y0))                                    # clockwise: the sides look into the hole
        for (u0, v0), (u1, v1) in zip(around, around[1:] + around[:1]):
            mesh.quad((x + u0, y + v0, low), (x + u1, y + v1, low), (x + u1, y + v1, top), (x + u0, y + v0, top), tone(P['wood'], 0.85), 0, 0.8)


def upright(mesh, x0, x1, y0, y1, z0, z1, col):
    """An upright box between two corners in plan, metres from the axis."""
    x, y = spec.LIGHTHOUSE
    mesh.box((x + 0.5 * (x0 + x1), y + 0.5 * (y0 + y1), 0.5 * (z0 + z1)), (x1 - x0, y1 - y0, z1 - z0), 0.0, col)


def ladder(mesh, at, foot, head):
    """A ladder as a body meets it: a board as wide as its stiles, from its foot to its head. `at`: spec.KEEPER `ladder` or `up`."""
    D = spec.KEEPER['ladder']
    thin, half = 0.5 * D['thick'], D['stile'] + 0.5 * D['thick']
    upright(mesh, at['x'] - thin, at['x'] + thin, at['y'] - half, at['y'] + half, foot, head, P['wood'])


def climb():
    """Where she climbs from the keeper's room: her place before the ladder on its floor (spec.LIGHT `climb` from the rungs), and the place behind the ladder on the lamp room's floor
    that she steps off to; both (x, y, z) of the island."""
    x, y = spec.LIGHTHOUSE
    D = spec.KEEPER['ladder']
    return (x + D['x'] - spec.LIGHT['climb'], y + D['y'], spec.LIGHT['floor'] + spec.LIGHT['room'][0]), (x + D['x'] + 0.45, y + D['y'], spec.LIGHT_TOP)


def lower_rooms(mesh):
    """The ground room's ceiling with the foot of the ladder under it, and the keeper's room: its floor, the rail round the trap in it, the bed, the table, the casing of the weight, and the ladder up through the hatch."""
    L, K = spec.LIGHT, spec.KEEPER
    f = L['floor']
    low, high = (f + z for z in L['room'])
    with mesh.part('stone'):                                                                                 # the edge of the ground room's floor: the crag under it is cut away outside the wall (world.under_the_shaft)
        ring(mesh, *spec.LIGHTHOUSE, L['r0'] - L['wall'] - 0.9, radius(0.0) - 0.08, f - 0.4, f + 0.01, STONE, STONE)
    with mesh.part('wood'):
        round_floor(mesh, f + L['ground'] + L['slab'], radius(L['ground']) - L['wall'])
        ladder(mesh, K['up'], f, f + L['ground'])
        round_floor(mesh, low, radius(L['room'][0]) - L['wall'])
        ladder(mesh, K['ladder'], low, spec.LIGHT_TOP + K['ladder']['over'])
        for x0, x1, y0, y1, h in (K['bed'], K['table']):
            upright(mesh, x0, x1, y0, y1, low, low + h, P['wood'])
        s = K['shaft']
        upright(mesh, -s, s, -s, s, low, high, P['wood'])
    with mesh.part('iron'):
        hole_rail(mesh, K['trap'], K['trap'][1], low)                                                             # open to the room


def hole_rail(mesh, hole, end, foot, thick=0.04):
    """A rail as high as the ladder's stiles round `hole` (x0, x1, y0, y1) on three sides: the two long ones and the one at the x `end`. A body does not walk over the hole."""
    x0, x1, y0, y1 = hole
    across = (end - thick, end) if end == x0 else (end, end + thick)
    for a in ((*across, y0 - thick, y1 + thick), (x0, x1, y0 - thick, y0), (x0, x1, y1, y1 + thick)):
        upright(mesh, *a, foot, foot + spec.KEEPER['ladder']['over'], P['dark'])


def rise():
    """Where she stands before the trap in the keeper's floor, coming up from the ground or going down (data/links.tsv): (x, y, z) of the island."""
    x, y = spec.LIGHTHOUSE
    u, v = spec.KEEPER['rise']
    return x + u, y + v, spec.LIGHT['floor'] + spec.LIGHT['room'][0]


def lamp_room(mesh):
    """The floor of the lamp room with the hatch in it, the gallery and its rail, the lantern (parts/beacon.py) and the great lamp on its stand: drawn are the rail and the lantern, the
    rest is what the body meets (art/summit/lighthouse.py draws it)."""
    L = spec.LIGHT
    x, y = spec.LIGHTHOUSE
    top = spec.LIGHT_TOP
    r_in = radius(L['top']) - L['wall']
    with mesh.part('wood'), mesh.collider():
        round_floor(mesh, top, r_in, (hatch(),))
    gr = L['gallery_r']
    with mesh.part('stone'), mesh.collider():
        ring(mesh, x, y, r_in - 0.02, gr, top - 0.4, top, tone(STONE, 0.9), tone(STONE, 1.0))        # the head of the wall and the gallery: one ring slab from the floor of the lamp room out to the rail
    with mesh.part('iron'), mesh.collider():                                                                 # the rail of the gallery: a thin wall 1.0 m high to the body, bars to the eye
        mesh.cyl((x, y), gr - 0.05, gr - 0.05, top, top + 1.0, P['dark'], n=24, k=0.4, cap=False)
    with mesh.part('iron', False):                                                                           # its posts, drawn
        for k in range(48):
            a = 2 * math.pi * k / 48
            wide = 0.08 if k % 4 == 0 else 0.03
            mesh.box((x + (gr - 0.1) * math.cos(a), y + (gr - 0.1) * math.sin(a), top + 0.5), (wide, wide, 1.0), a, P['dark'])
        for z in (0.12, 1.0):
            mesh.cyl((x, y), gr - 0.05, gr - 0.05, top + z - 0.04, top + z, P['dark'], n=48, k=0.4, cap=False)
            mesh.cyl((x, y), gr - 0.05, gr - 0.13, top + z, top + z, P['dark'], n=48, k=0.4, cap=False)
    beacon.lantern_house(mesh)
    G = spec.LAMP                                                                                            # the great lamp: a lens on an open stand, dark: the finale lights it. A body meets it as one drum
    with mesh.part('iron'), mesh.collider():
        mesh.cyl((x, y), G['r'], G['r'], top, top + G['lens'][2], P['dark'], n=14)
        x0, _x1, y0, y1, _foot, _head = G['case']
        upright(mesh, x0, -G['r'] + 0.05, y0, y1, top, top + G['hold'][1] + 0.05, P['dark'])                     # the housing of the clockwork and its axle (the crank itself turns: data/clockwork.tsv)
        hole_rail(mesh, hatch(), hatch()[0], top)                                                                 # open at the ladder


def ring(mesh, x, y, r0, r1, z0, z1, col, topcol, n=24):
    """A flat ring (an annulus) between two radii and two heights: top, bottom, the inner and the outer face."""
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        q = lambda r, a, z: (x + r * math.cos(a), y + r * math.sin(a), z)
        mesh.quad(q(r0, a0, z1), q(r1, a0, z1), q(r1, a1, z1), q(r0, a1, z1), topcol, 0, 0.8)
        mesh.quad(q(r0, a0, z0), q(r0, a1, z0), q(r1, a1, z0), q(r1, a0, z0), col, 0, 0.8)
        mesh.quad(q(r1, a0, z0), q(r1, a1, z0), q(r1, a1, z1), q(r1, a0, z1), col, 0, 0.8)
        mesh.quad(q(r0, a1, z0), q(r0, a0, z0), q(r0, a0, z1), q(r0, a1, z1), col, 0, 0.8)


def keeper_things(blds):
    """Teru's log in the lamp room in the storm night (DESIGN 8.11: its last line), as a thing of the town file."""
    x, y = spec.LIGHTHOUSE
    top = spec.LIGHT_TOP
    r, deg = spec.LIGHT['log']                                           # beside the west door (its sides end at 200 degrees)
    lx, ly = x + r * math.cos(math.radians(deg)), y + r * math.sin(math.radians(deg))
    return [dict(name="keeper's log", verb='read', handle=(lx, ly, top + 1.0), item='Q4', after='', boxes=[(0, 'B', 'mark', (lx, ly, top + 0.55), (0.28, 0.21, 0.55), 0.0, 'book stand')],
                 text="THE KEEPER'S LOG, THE LAST LINE: I WENT DOWN TO LOOK FOR SORA.")], (lx, ly)


# ---------------------------------------------------------------------------------------------------- the tin box

TIN, BRASS, TIN_IN = (0.62, 0.25, 0.21), (0.78, 0.62, 0.34), (0.52, 0.50, 0.46)      # a red biscuit tin with a cream band and a brass rim
CREAM, CASE = (0.88, 0.82, 0.68), (0.17, 0.17, 0.19)
WHITE = (0.92, 0.91, 0.86)
PICTURES = ((0.42, 0.40, 0.36), (0.62, 0.42, 0.30), (0.36, 0.44, 0.40))                # what the photos lower in the pile show at their edge
SKY, SEA = (0.62, 0.79, 0.88), (0.16, 0.40, 0.60)              # N1: the harbour at noon with the ferry
PHOTO = (0.088, 0.107)                                                                # UNITS: metres: an instant photo, its white frame
PHOTO_GLOW = 0.30                                                                     # noon's light in the first photo (docs/DESIGN.md 5.1, beat 8)


def lid(u, v, w, tilt):
    """The lid of the tin with its band, its rim and the paper slip with a line for her sister, its middle at (u, v, w), turned `tilt` round its long side."""
    long, deep, _h = spec.TIN_BOX["size"]
    n, up = (math.sin(tilt), math.cos(tilt)), (math.cos(tilt), -math.sin(tilt))         # (v, w) of its normal, and of its depth toward +v

    def at(du, along, off):
        return u + du, v + along * up[0] + off * n[0], w + along * up[1] + off * n[1]
    out = [(CUBE, at(0, 0, 0), (long + 0.012, deep + 0.012, 0.028), 0.0, tilt, TIN, 0.0), (CUBE, at(0, 0, -0.012), (long + 0.018, deep + 0.018, 0.008), 0.0, tilt, BRASS, 0.0),
           (CUBE, at(0, 0, 0.015), (long - 0.05, deep - 0.05, 0.004), 0.0, tilt, CREAM, 0.0), (CUBE, at(0, 0, 0.016), (long - 0.07, deep - 0.07, 0.004), 0.0, tilt, tone(TIN, 1.1), 0.0),
           (CUBE, at(0.0, -0.01, 0.019), (0.17, 0.07, 0.003), 0.0, tilt, PAPER, 0.0)]
    return out + [(CUBE, at(-0.055 + 0.022 * k, -0.01, 0.021), (0.013, 0.024 + 0.006 * (k % 2), 0.002), 0.0, tilt, INK, 0.0) for k in range(6)]


def photo(u, v, w, yaw, picture, glow=0.0):
    """An instant photo that lies face up: the white frame, wider under the picture, and the picture."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    d = 0.010                                                                          # the picture is off the frame's middle, toward its top
    return [(CUBE, (u, v, w), (*PHOTO, 0.0015), yaw, 0.0, WHITE, 0.5 * glow), (CUBE, (u - d * sa, v + d * ca, w + 0.0012), (0.076, 0.076, 0.001), yaw, 0.0, picture, glow)]


def camera(u, v, w):
    """Their mother's instant camera, standing on the floor of the tin: the body, its dark face, the lens to the front, the finder and the flash on top, the button."""
    return [(CUBE, (u, v, w + 0.045), (0.125, 0.10, 0.09), 0.0, 0.0, CREAM, 0.0), (CUBE, (u, v - 0.052, w + 0.052), (0.115, 0.008, 0.06), 0.0, 0.0, CASE, 0.0),
            (CYLINDER, (u, v - 0.068, w + 0.05), (0.056, 0.056, 0.03), 0.0, 0.5 * math.pi, CASE, 0.0), (CYLINDER, (u, v - 0.084, w + 0.05), (0.034, 0.034, 0.004), 0.0, 0.5 * math.pi, (0.42, 0.52, 0.60), 0.0),
            (CUBE, (u, v + 0.01, w + 0.105), (0.115, 0.07, 0.032), 0.0, 0.0, CASE, 0.0), (CUBE, (u - 0.03, v - 0.027, w + 0.106), (0.036, 0.006, 0.02), 0.0, 0.0, (0.80, 0.82, 0.82), 0.0),
            (CYLINDER, (u + 0.045, v - 0.03, w + 0.095), (0.016, 0.016, 0.012), 0.0, 0.0, (0.72, 0.24, 0.18), 0.0)]


def tin_looks(is_open):
    """The looks of the tin on the gallery's floor, from the middle of its box: shut in one, or open in two (a look has at most 32 parts): the tin with its lid against the
    parapet beside it, and the camera and the photos in it."""
    long, deep, high = spec.TIN_BOX["size"]
    foot = -0.5 * high
    wall = 0.006
    if not is_open:
        return [[(CUBE, (0, 0, -0.010), (long, deep, high - 0.02), 0.0, 0.0, TIN, 0.0), (CUBE, (0, 0, -0.012), (long + 0.004, deep + 0.004, 0.030), 0.0, 0.0, CREAM, 0.0)] + lid(0.0, 0.0, 0.5 * high - 0.004, 0.0)]
    out = [(CUBE, (0, 0, foot + 0.004), (long, deep, 0.008), 0.0, 0.0, TIN_IN, 0.0)]
    for s in (-1, 1):
        for at, size in (((s * 0.5 * (long - wall), 0.0), (wall, deep)), ((0.0, s * 0.5 * (deep - wall)), (long - 2 * wall, wall))):
            out.append((CUBE, (*at, -0.005), (*size, high - 0.01), 0.0, 0.0, TIN, 0.0))
    for s in (-1, 1):                                                                   # the cream band, as it is on the shut one
        out += [(CUBE, (s * 0.5 * long, 0.0, -0.012), (0.004, deep + 0.004, 0.030), 0.0, 0.0, CREAM, 0.0), (CUBE, (0.0, s * 0.5 * deep, -0.012), (long + 0.004, 0.004, 0.030), 0.0, 0.0, CREAM, 0.0)]
    for v in (-0.5 * deep, 0.5 * deep):                                                 # the brass of its rim, front and back
        out.append((CUBE, (0.0, v, 0.5 * high - 0.012), (long + 0.004, 0.010, 0.006), 0.0, 0.0, BRASS, 0.0))
    out += lid(0.5 * long + 0.20, 0.045, foot + 0.128, math.radians(-72.0))
    inside = camera(0.08, 0.02, foot + 0.008)
    for k, picture in enumerate(PICTURES):
        inside += photo(-0.085 + 0.008 * k, -0.02 + 0.012 * k, foot + 0.05 + 0.006 * k, (0.12, -0.2, 0.3)[k], picture)
    u, v, w = -0.082, -0.03, foot + 0.074                                                # N1 on top of them
    inside += photo(u, v, w, -0.08, SKY, PHOTO_GLOW)
    for dv, h, wide, colour in ((-0.008, 0.040, 0.076, SEA), (0.004, 0.006, 0.020, WHITE), (-0.016, 0.0025, 0.034, SKY)):
        inside.append((CUBE, (u + 0.004, v + dv, w + 0.002 + 0.0004 * (colour != SEA)), (wide, h, 0.001), -0.08, 0.0, colour, PHOTO_GLOW))
    return [out, inside]


def tin_things():
    """The tin box of the storm night as a thing of the town file. No hand uses it (a thing with no line of text): the beats open it (src/scene/Things.h Set). A mark, so it
    stops no foot on the narrow gallery and is not on the map."""
    r, deg = spec.TIN_BOX["at"]
    long, deep, high = spec.TIN_BOX["size"]
    a = math.radians(deg)
    x, y = spec.LIGHTHOUSE
    c = (x + r * math.cos(a), y + r * math.sin(a), spec.LIGHT_TOP + 0.5 * high)
    boxes = [(state, "B", "tin", c, (0.5 * long, 0.5 * deep, 0.5 * high), a + 0.5 * math.pi, look) for state in (0, 1) for look in tin_looks(state == 1)]
    return [dict(name="tin box", verb="read", handle=c, boxes=boxes, item="", after="", text="")]
