"""The lighthouse (docs/DESIGN.md 5.4, 7.13, 7.8): the landmark seen from the first frame, and, in B, the place of the keeper's log.

Three rooms stand over one another in it. A door in the east face, where the lighthouse road ends, opens on a ground room with a closed ceiling; under the lamp room is the keeper's room
(spec.KEEPER), and nothing is built between the two: that climb is a fade. A ladder goes from the keeper's room through a hatch into the lamp room, which has the great lamp on an open iron stand
(spec.LAMP; dark: the finale lights it), a glass wall with two doors to the gallery, and the gallery ring outside it with a rail. The walls are one solid surface, outside and in, tapering
on one curve from 4.2 m at the foot to 2.8 m at the gallery (spec.LIGHT `shaft`).
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from . import beacon, pieces
from .beacon import TEAL
from .blocks import tone

STONE = (0.80, 0.72, 0.60)   # the warm dressed stone of the frames, the gallery and the stair
LIME = (0.92, 0.89, 0.82)    # the white lime of the shaft
DARK = tuple(0.66 * c for c in STONE)      # the bare stone of the shaft behind the arches, of one family with them, which lies in their shade
N = 18                       # sides of the tower (one side is the door: 1.46 m)
FINE = 4                     # how many each of them is cut into outside


def radius(z):
    """The outer radius at a height z over the floor of the ground room: a slope that eases upward, wider down into the crag."""
    knots = (*spec.LIGHT['foot'], *spec.LIGHT['shaft'])
    return float(np.interp(z, [h for h, _ in knots], [r for _, r in knots]))


def levels():
    return sorted({*(h for h, _ in (*spec.LIGHT['foot'], *spec.LIGHT['shaft'])), 2.4, 13.0, 16.0})


def face_triangles(a, b, c, d):
    """The triangles of a four-sided face; a side of no length gives none."""
    return [t for t in ((a, b, c), (a, c, d)) if min(math.dist(t[k], t[k - 1]) for k in range(3)) > 1e-4]


def seam(deg):
    """How high over the floor the bare stone of the shaft ends and the lime begins: under the walk of the stair, at the floor where there is no stair."""
    deg %= 360.0
    return beacon.S.line(deg) - spec.LIGHT['floor'] - 0.12 if 60.0 < deg < 340.0 else 0.0


def shaft_side(p, b0, b1, za, zb):
    """A strip of the shaft's outside between two angles and two heights, `p` its points: the triangles of its lower part, which is bare stone under the walk of the stair (darker than
    the arches; white there read as sky), and the height at each angle where that part ends."""
    m0, m1 = (min(zb, max(za, seam(math.degrees(b)))) for b in (b0, b1))
    return face_triangles(p(radius(za), b0, za), p(radius(za), b1, za), p(radius(m1), b1, m1), p(radius(m0), b0, m0)), m0, m1


def widening(z):
    """How much the outer radius grows per metre up at a height z (it shrinks: below 0): one curve through the levels, where the wall itself has a new slope at each."""
    zs = levels()
    return float(np.interp(z, zs, np.gradient([radius(h) for h in zs], zs)))


def skin():
    """(the triangles (n, 3, 3) of the tower's outside, their normals (n, 3, 3) of the corners, True where they are bare stone (n)). The lime is drawn as art, for the normals: they go round the tower
    and up its curve. With one normal to a face the light ended on the faces' sides, and at each level, where the slope of the wall changes, that line stepped aside by a whole face."""
    (x, y), f, zs = spec.LIGHTHOUSE, spec.LIGHT['floor'], levels()
    door_i = int(round(spec.LIGHT['door_deg'] / (360.0 / N))) % N
    places, bare = [], []                                                                     # a corner is (radius, angle, height over the floor)
    p = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
    for i in range(N):
        a0, a1 = 2 * math.pi * i / N - math.pi / N, 2 * math.pi * (i + 1) / N - math.pi / N          # side i is centred on the angle of 360 i / N degrees
        for za, zb in zip(zs, zs[1:]):
            if i == door_i and zb <= 2.4 + 1e-6 and za >= 0.0 - 1e-6:                            # the door: 2.4 m high
                continue
            for j in range(FINE):
                b0, b1 = a0 + (a1 - a0) * j / FINE, a0 + (a1 - a0) * (j + 1) / FINE
                lower, m0, m1 = shaft_side(p, b0, b1, za, zb)                                    # stone up to the walk of the stair, white over it
                upper = face_triangles(p(radius(m0), b0, m0), p(radius(m1), b1, m1), p(radius(zb), b1, zb), p(radius(zb), b0, zb))
                places += lower + upper
                bare += [True] * len(lower) + [False] * len(upper)
    tris = np.asarray(places, float)
    out = tris[..., :2] / np.linalg.norm(tris[..., :2], axis=2, keepdims=True)
    normals = np.concatenate([out, -np.vectorize(widening)(tris[..., 2])[..., None]], axis=2)
    return tris + (x, y, f), normals / np.linalg.norm(normals, axis=2, keepdims=True), np.asarray(bare)


def lime():
    """(the triangles, their normals) of the white part of the tower's outside (skin)."""
    tris, normals, bare = skin()
    return tris[~bare], normals[~bare]


def shell(mesh):
    """The tower: outer wall, inner wall, the door; solid. Outside it is cut finer than inside (FINE to a side): seen from the stair, a side of 1.4 m read as a prism. Its lime is drawn as art (lime)."""
    L = spec.LIGHT
    x, y = spec.LIGHTHOUSE
    f = L['floor']
    zs = levels()
    door_i = int(round(L['door_deg'] / (360.0 / N))) % N
    tris, _normals, bare = skin()
    with mesh.part('masonry'):                                                                 # the bare stone: its joints are drawn on polygons alone, and it stands in the shade
        for corners in tris[bare]:
            mesh.tri(*map(tuple, corners), DARK, 0, 0.8)
    with mesh.collider():
        for corners in tris[~bare]:
            mesh.tri(*map(tuple, corners), LIME, 0, 0.7)
    with mesh.part('stone'):
        for i in range(N):
            a0, a1 = 2 * math.pi * i / N - math.pi / N, 2 * math.pi * (i + 1) / N - math.pi / N
            for k in range(len(zs) - 1):
                za, zb = zs[k], zs[k + 1]
                if i == door_i and zb <= 2.4 + 1e-6 and za >= 0.0 - 1e-6:                            # the door: 2.4 m high
                    continue
                ro0 = radius(za)
                ri0, ri1 = ro0 - L['wall'], radius(zb) - L['wall']
                p = lambda r, a, z: (x + r * math.cos(a), y + r * math.sin(a), f + z)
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


def shaft_openings(mesh, room=False):
    """The door of the oil store on the landing (shut), and the windows: drawn on the shaft, a pane or planks and a frame of stone round them. `room`: the two of the keeper's room alone,
    which are left out else: they are drawn from the outer side only (town.of_the_night), or the pane stands before the view of the room behind it."""
    B = spec.BEACON
    a, half, spring = B['store']
    low = B['stair']['low']
    rows = [(a, half, low, low + spring, TEAL)] + [(*w, P['glass']) for w in B['windows']]
    for deg, w, sill, spring, col in rows:
        if (sill > spec.LIGHT['room'][0]) != room:
            continue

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
    """What breaks the plain lime of the shaft, drawn on it: string courses of dressed stone in two steps (spec.BEACON `bands`), and one that follows the walk of the stair, where the lime meets the bare stone (`seam`)."""
    f, turn = spec.LIGHT['floor'], [5.0 * k for k in range(73)]
    def course(foot, high, out, col, turn=turn):
        """A ring of stone `out` of the round wall, `foot` its lower edge at an azimuth, with its edges."""
        def at(d, up, q):
            return beacon.S.tower_at(radius(foot(d) + up) + q, d, f + foot(d) + up)
        for p, q in zip(turn, turn[1:]):
            for (u0, r0), (u1, r1) in (((0.0, -0.02), (0.0, out)), ((0.0, out), (high, out)), ((high, out), (high, -0.02))):
                mesh.quad(at(p, u0, r0), at(q, u0, r0), at(q, u1, r1), at(p, u1, r1), col, 0, 0.7)
    with mesh.part('stone', False):
        for foot, high, out in spec.BEACON['bands']:
            course(lambda _d: foot, 0.6 * high, 0.6 * out, STONE)
            course(lambda _d: foot + 0.6 * high, 0.4 * high, out, tone(STONE, 1.05))
        high, out = spec.BEACON['seam']
        course(lambda d: seam(d) - 0.5 * high, high, out, STONE, [a for a in turn if 60.0 < a < 340.0])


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
    """The ground room's ceiling with the foot of the ladder under it, and the keeper's room: its floor, the rail round the trap in it, the bed, the table, the box of the weight under the ceiling, and the ladder up through the hatch."""
    L, K = spec.LIGHT, spec.KEEPER
    f = L['floor']
    low, high = (f + z for z in L['room'])
    with mesh.part('stone'):                                                                                 # the edge of the ground room's floor: the crag under it is cut away outside the wall (world.under_the_shaft)
        ring(mesh, *spec.LIGHTHOUSE, L['r0'] - L['wall'] - 0.9, radius(0.0) - 0.08, f - 0.4, f + 0.01, STONE, STONE)
    with mesh.part('wood'):
        round_floor(mesh, f + L['ground'] + L['slab'], radius(L['ground']) - L['wall'])
        ladder(mesh, K['up'], f, f + L['ground'])
        (u, v), r = K['spare']['at'], K['spare']['r']
        mesh.cyl((spec.LIGHTHOUSE[0] + u, spec.LIGHTHOUSE[1] + v), r, r, f, f + K['spare']['high'], P['wood'], n=12)
        round_floor(mesh, low, radius(L['room'][0]) - L['wall'])
        ladder(mesh, K['ladder'], low, spec.LIGHT_TOP + K['ladder']['over'])
        for x0, x1, y0, y1, h in (K['bed'], K['table']):
            upright(mesh, x0, x1, y0, y1, low, low + h, P['wood'])
        s, down = K['shaft']
        upright(mesh, -s, s, -s, s, high - down, high, P['wood'])
    with mesh.part('iron'):
        hole_rail(mesh, K['trap'], K['trap'][1], low)                                                             # open to the room


def hole_rail(mesh, hole, end, foot, thick=0.04):
    """A rail as high as the ladder's stiles round `hole` (x0, x1, y0, y1) on three sides: the two long ones and the one at the x `end`. A body does not walk over the hole."""
    x0, x1, y0, y1 = hole
    across = (end - thick, end) if end == x0 else (end, end + thick)
    for a in ((*across, y0 - thick, y1 + thick), (x0, x1, y0 - thick, y0), (x0, x1, y1, y1 + thick)):
        upright(mesh, *a, foot, foot + spec.KEEPER['ladder']['over'], P['dark'])


def rise():
    """Where she stands before the trap in the keeper's floor, coming up from the ground (data/links.tsv): (x, y, z) of the island."""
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
    with mesh.part('iron'), mesh.collider():                                                                 # the rail of the gallery: a thin wall 1.0 m high to the body
        mesh.cyl((x, y), gr - 0.05, gr - 0.05, top, top + 1.0, P['dark'], n=24, k=0.4, cap=False)
    beacon.gallery_rail(mesh)
    beacon.lantern_house(mesh)
    G = spec.LAMP                                                                                            # the great lamp: a lens on an open stand, dark: the finale lights it. A body meets it as one drum
    with mesh.part('iron'), mesh.collider():
        mesh.cyl((x, y), G['r'], G['r'], top, top + G['rings'][4][1], P['dark'], n=14)
        mesh.cyl((x, y), G['rings'][5][2], G['rings'][-1][3], top + G['rings'][5][0], top + G['rings'][-1][1], P['dark'], n=14)       # its prisms, over her head: the camera alone meets them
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

PHOTO_GLOW = 0.30                                                                     # noon's light in the first photo (docs/DESIGN.md 5.1, beat 8)


def tin_looks(is_open):
    """The looks of the tin on the gallery's floor, from the middle of its box: shut, or open with its lid against the parapet beside it, the camera and the photos in it, N1 on top of
    them (art/close/things.py)."""
    if not is_open:
        return [pieces.close_look("tin shut")]
    foot = -0.5 * spec.TIN_BOX["size"][2]
    return [pieces.close_look("tin open"), pieces.close_look("first photo", (-0.082, -0.030, foot + 0.0165), -0.08, PHOTO_GLOW)]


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
