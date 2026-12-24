"""The lighthouse (docs/DESIGN.md 8.11, 5.2, 7.8): the landmark seen from the first frame, and, in B, the place of the keeper's log.

It is hollow. A door in the east face, where the lighthouse road ends, opens on a ground room; a stair winds round a central column (the newel, 0.9 m) up to the lamp room, four turns of
4.6 m (1.75 m from the axis, 1 m wide, 21 degrees); the lamp room has a floor with the opening over the last turn, the great lamp on the newel (dark: the finale lights it), a glass wall with a door
to the gallery, a gallery ring outside it with a rail. The walls are one solid surface, outside and in, tapering from 4.2 m at the foot to 3.0 m at the gallery.
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from .blocks import prism_along, tone
from .looks import CUBE, CYLINDER, INK, PAPER

STONE = (0.58, 0.56, 0.52)   # grey weathered stone: a white tower glowed against the night sky (DESIGN 6.3)
BAND = (0.78, 0.40, 0.30)
N = 18                       # sides of the tower (one side is the door: 1.46 m)


def radius(z):
    """The outer radius at a height z over the floor of the ground room (4.2 m at the foot, 3.0 m at the lamp room)."""
    L = spec.LIGHT
    return float(np.interp(z, [-1.0, 3.0, 9.0, 11.0, spec.LIGHT_TOP - L['floor']], [L['r0'], 3.9, 3.4, 3.3, 3.0]))


def on_round(p, r=0.0):
    """Whether something of radius `r` at each of the points `p` (n, 3) stands on the tower's round, its terrace from
    the axis to the coping, at the height of the floor or over it. The tower is no house of the plan, so what is
    scattered on the ground (boulders, the rocks of the crag, grass) does not know it and grew through its floor and its wall."""
    p = np.asarray(p, float).reshape(-1, 3)
    x, y = spec.LIGHTHOUSE
    L = spec.LIGHT
    return (np.hypot(p[:, 0] - x, p[:, 1] - y) < L['pad_r'] + r) & (p[:, 2] + r > L['floor'] - 0.02)


def levels():
    return [-1.0, 0.0, 2.4, 3.0, 9.0, 11.0, 13.0, 16.0, spec.LIGHT_TOP - spec.LIGHT['floor']]


def stair_line():
    """The centre line of the stair, (x, y, z), every 0.5 m: from `start_deg` (a quarter turn from the door, so that the door opens on a level floor and not on the side of the first step) round the newel, anticlockwise, four turns."""
    L = spec.LIGHT
    x, y = spec.LIGHTHOUSE
    n = int(round(2 * math.pi * L['stair_r'] * L['revs'] / 0.5))
    th = np.linspace(0.0, 2 * math.pi * L['revs'], n + 1) + math.radians(L['start_deg'])
    z = L['floor'] + np.linspace(0.0, L['revs'] * L['rise_rev'], n + 1)
    return np.c_[x + L['stair_r'] * np.cos(th), y + L['stair_r'] * np.sin(th)], z, th


def shell(mesh):
    """The tower: outer wall, inner wall, the door, the newel, the red band; solid."""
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
                col = BAND if 9.0 <= za < 11.0 else STONE
                p = lambda r, a, z: (x + r * math.cos(a), y + r * math.sin(a), f + z)
                mesh.quad(p(ro0, a0, za), p(ro0, a1, za), p(ro1, a1, zb), p(ro1, a0, zb), col, 0, 0.7)            # outside
                mesh.quad(p(ri0, a1, za), p(ri0, a0, za), p(ri1, a0, zb), p(ri1, a1, zb), tone(col, 0.9), 0, 0.8)  # inside
                if k == 0:
                    mesh.quad(p(ri0, a0, za), p(ri0, a1, za), p(ro0, a1, za), p(ro0, a0, za), STONE, 0, 0.8)       # the foot (under the floor)
        # the door: a lintel over it, and the reveals (the faces of the wall at its sides)
        a0, a1 = 2 * math.pi * door_i / N - math.pi / N, 2 * math.pi * (door_i + 1) / N - math.pi / N
        ro, ri = radius(2.4), radius(2.4) - L['wall']
        for z0, z1 in ((2.4, 3.0),):
            p = lambda r, a, z: (x + r * math.cos(a), y + r * math.sin(a), f + z)
            mesh.quad(p(ro, a0, 2.4), p(ro, a1, 2.4), p(ro, a1, 3.0), p(ro, a0, 3.0), STONE, 0, 0.7)
        for a in (a0, a1):
            mesh.quad((x + ri * math.cos(a), y + ri * math.sin(a), f), (x + ro * math.cos(a), y + ro * math.sin(a), f),
                      (x + ro * math.cos(a), y + ro * math.sin(a), f + 2.4), (x + ri * math.cos(a), y + ri * math.sin(a), f + 2.4), STONE, 0, 0.8)
        mesh.cyl((x, y), L['core'], L['core'], f - 1.0, spec.LIGHT_TOP + 0.2, tone(STONE, 0.95), n=14, k=0.8, capcol=tone(STONE, 1.05))       # the newel
        mesh.cyl((x, y), L['r0'] + 0.5, L['r0'] + 0.3, f - 3.0, f - 1.0, tone(STONE, 0.8), n=20, k=0.8)                                  # the foot of the rock
        rb, drop = L['base']                                                     # the terrace wall: battered rubble stone, a dressed coping flush with the floor
        mesh.cyl((x, y), rb, L['pad_r'], f - drop, f - 0.35, tone(STONE, 0.72), n=28, k=0.9, cap=False)
        mesh.cyl((x, y), L['pad_r'] + 0.06, L['pad_r'] + 0.06, f - 0.35, f - 0.02, tone(STONE, 1.05), n=28, k=0.7, cap=False, skip=(27, 0))   # open before the door (door_deg): the slope to it rises to the floor through here, and the coping stood 7 cm out of it, an edge without a top that stopped the body


def helix_stair(mesh):
    """The stair: a swept solid along the line, 1 m wide, 0.4 m thick, rising 4.6 m a turn; the treads drawn on it."""
    L = spec.LIGHT
    p, z, th = stair_line()
    with mesh.part('wood'):
        prism_along(mesh, p, z, -L['stair_w'] / 2, L['stair_w'] / 2, -0.4, 0.0, tone(P['wood'], 0.85), tone(P['wood'], 1.0), caps=False)
    with mesh.part('wood', False):
        for i in range(0, len(p), 1):
            u = np.array([math.cos(th[i]), math.sin(th[i])])
            c = p[i]
            mesh.box((c[0], c[1], z[i] + 0.02), (L['stair_w'] + 0.04, 0.05, 0.05), math.atan2(u[1], u[0]) , tone(P['wood'], 0.6))


def stair_point(deg, turn):
    """(x, y, z) on the stair where it is at `deg` degrees round the tower in turn number `turn` (0 the first, from `start_deg`): the places on it that the table of finds names (the window half way up)."""
    L = spec.LIGHT
    p, z, th = stair_line()
    want = math.radians(deg) + 2 * math.pi * turn
    base = math.radians(L['start_deg'])
    while want < base:
        want += 2 * math.pi
    i = int(np.argmin(np.abs(th - want)))
    return float(p[i][0]), float(p[i][1]), float(z[i])


def lamp_room(mesh):
    """The floor of the lamp room (a ring from the newel to the wall, with the opening over the last turn of the stair), the glass wall and its door, the gallery and its rail, the great lamp, the roof."""
    L = spec.LIGHT
    x, y = spec.LIGHTHOUSE
    top = spec.LIGHT_TOP
    r_in = radius(top - L['floor']) - L['wall']
    th_end = (math.radians(L['start_deg']) + 2 * math.pi * L['revs']) % (2 * math.pi)
    hole = math.radians(200.0)                                           # the opening: the last 200 degrees of the stair, so that the head clears the floor
    n = 36
    with mesh.part('wood'):
        # the floor is the part of the ring that is not over the stair: from th_end forward by 2 pi - hole
        span = 2 * math.pi - hole
        m = max(2, int(span / (2 * math.pi) * n))
        for i in range(m):
            a0 = th_end + span * i / m; a1 = th_end + span * (i + 1) / m
            q = lambda r, a, z: (x + r * math.cos(a), y + r * math.sin(a), z)
            mesh.quad(q(L['core'], a0, top), q(r_in, a0, top), q(r_in, a1, top), q(L['core'], a1, top), tone(P['wood'], 1.0), 0, 0.8)           # top
            mesh.quad(q(L['core'], a0, top - 0.4), q(L['core'], a1, top - 0.4), q(r_in, a1, top - 0.4), q(r_in, a0, top - 0.4), tone(P['wood'], 0.8), 0, 0.8)   # under
            mesh.quad(q(r_in, a0, top - 0.4), q(r_in, a1, top - 0.4), q(r_in, a1, top), q(r_in, a0, top), tone(P['wood'], 0.85), 0, 0.8)          # rim
        for a in (th_end, th_end + span):                                                                    # the two cut edges
            q = lambda r, z: (x + r * math.cos(a), y + r * math.sin(a), z)
            mesh.quad(q(L['core'], top), q(r_in, top), q(r_in, top - 0.4), q(L['core'], top - 0.4), tone(P['wood'], 0.8), 0, 0.8)
    gr = L['gallery_r']
    with mesh.part('stone'):
        ring(mesh, x, y, r_in - 0.02, gr, top - 0.4, top, tone(STONE, 0.9), tone(STONE, 1.0))        # the head of the wall and the gallery: one ring slab from the floor of the lamp room out to the rail (the stair comes up inside it)
    with mesh.part('iron'):                                                                                  # the rail of the gallery: a thin wall 1.0 m high
        mesh.cyl((x, y), gr - 0.05, gr - 0.05, top, top + 1.0, P['dark'], n=24, k=0.4, cap=False)
    with mesh.part('iron', False):                                                                           # its posts, drawn
        for k in range(24):
            a = 2 * math.pi * k / 24
            mesh.box((x + (gr - 0.1) * math.cos(a), y + (gr - 0.1) * math.sin(a), top + 0.5), (0.08, 0.08, 1.0), 0.0, P['dark'])
    with mesh.part('glass'):                                                                                 # the glass wall of the lamp room, with a door on the east and one on the west
        rg = 2.35
        for k in range(18):
            a0, a1 = 2 * math.pi * k / 18, 2 * math.pi * (k + 1) / 18
            if k in (0, 17, 8, 9):
                continue                                                                                     # a door: two sides open, 0.8 m. The one on the west is where the stair ends: the east one lies over the stair, 0.9 m up
            q = lambda a, z: (x + rg * math.cos(a), y + rg * math.sin(a), z)
            mesh.quad(q(a0, top), q(a1, top), q(a1, top + 2.4), q(a0, top + 2.4), P['glass'], 0, 0.2, 0.3)
    with mesh.part('iron', False):                                                                           # the frame of the glass: bars, drawn
        for k in range(18):
            a = 2 * math.pi * k / 18 + math.pi / 18
            mesh.box((x + 2.35 * math.cos(a), y + 2.35 * math.sin(a), top + 1.2), (0.1, 0.1, 2.4), 0.0, P['dark'])
    with mesh.part('iron'):
        mesh.cyl((x, y), 2.6, 2.6, top + 2.4, top + 2.6, P['dark'], n=24, k=0.4)
    with mesh.part('roof'):
        mesh.cone((x, y), 2.0, top + 2.6, top + 4.8, P['slate'], n=24, k=0.6)       # steep enough (48 degrees) that its tip is seen from the harbour below: the test of the first frame
    with mesh.part('iron', False):                                                                           # the great lamp: a lens on a stand on the newel, dark: the finale lights it
        mesh.cyl((x, y), 0.3, 0.25, top, top + 0.2, P['dark'], n=10)                              # the stand
        mesh.cyl((x, y), 0.9, 0.9, top + 0.2, top + 1.9, (0.74, 0.78, 0.8), n=14, k=0.2, cap=True)
        mesh.cyl((x, y), 0.35, 0.35, top + 0.2, top + 1.3, (0.9, 0.86, 0.6), n=10, k=0.2, cap=False)      # the burner inside the lens, up from its foot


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
    th = math.radians(spec.LIGHT['start_deg']) + 2 * math.pi * spec.LIGHT['revs']
    a = th + math.radians(145.0)                                         # on the floor ring, away from the opening and beside the west door (its sides end at 200 degrees)
    lx, ly = x + 1.9 * math.cos(a), y + 1.9 * math.sin(a)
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
