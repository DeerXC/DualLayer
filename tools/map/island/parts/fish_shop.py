"""What makes the lock keeper's hut the fish shop of the quay (docs/DESIGN.md 8.6, 6.12; spec.HUT shop): an awning over the window and the door of its east wall on
one wooden pole and one stay of iron, a bench of fish on ice under the window, and a wooden fish as long as a man over the water side of the corner, seen against the
sky from the whole west quay.

Drawn by the generator and not baked with the hut: the awning, the fish and the trays are those of the stalls (parts/goods.py), so the shop and the fair speak one
language. The bench stops the body; the pole is as thin as a stall's and is only drawn.

The awning is a favour (docs/DESIGN.md 8.6): on its pole alone the storm throws it into the window, tied to the old pile toward the water it stands: the
storm comes from there. The ring on the wall is on the lee side, and a rope to it goes slack. A strip of cloth over the wooden fish shows the wind, in sight of both (wind_cloth_thing). So before the storm it is
polygons (awning_whole), and in the storm night a thing of the town file (awning_things): shut, the pole lies through the broken pane and the cloth hangs in rags; open, whole.
"""
import math

import numpy as np

from .. import spec
from ..solids import hut as HS
from . import goods as G
from .aerial import rag
from ..mesh import BACKED, BOARD, below
from .blocks import timber_pile, tone
from .harbour import TAR
from .looks import CUBE, CYLINDER

S = spec.HUT['shop']
IRON, POLE = (0.15, 0.14, 0.15), tone(G.PLANK, 0.75)
FOOT = S['awning'][0] + 0.25              # the pole along the wall
RING = (1.1, 1.35)                        # the iron ring on the wall: along it, in the middle of the 0.8 m between the bench and the steps, where a body 0.7 m wide stands, and over the quay
KNOT = 1.3                                # over the quay, where the rope goes round the pole
CREAM = (0.95, 0.90, 0.78)
WHITE = (1.0, 0.98, 0.91)                 # the board behind the ring, which hangs in the shade
STRIPES = 11
PILE = TAR                                # as the piles of the pier
CLOTH = (0.80, 0.27, 0.17)                # the wind cloth: the one red by the shop
# the bearings the wind runs toward, degrees from north ([light ...] wind of config/default.ini), and how far under the level the cloth hangs then (radians)
NOON, EVENING = (110.0, 1.38), (63.0, 0.22)
REVEAL = 0.08                             # into the wall: before the pane and its bars, which art/harbour/hut.py draws at the back of a hole of 0.22


def wall_frame(mesh):
    """The frame of the east wall: u along it to the north, v into the wall, w over the quay."""
    return G.At(mesh, (HS.x(HS.HALF), HS.y(0.0), spec.QUAY_Z), math.pi / 2)


def fish_shop(mesh, rng):
    at = wall_frame(mesh)
    wall_ring(at)
    ice_bench(at, rng)
    hung_fish(mesh)
    mooring_post(at)


def wall_ring(at):
    """The ring on the wall that the awning can be tied to: a board in the awning's own blue and cream, so that the two belong together from across the quay, an iron
    plate and an eye, and the ring that hangs in it, dark on the cream."""
    u, w = RING
    at.box('wood', u - 0.21, u + 0.21, -0.025, 0.0, w - 0.29, w + 0.13, G.BLUE)          # its top is under the sill of the window
    at.box('wood', u - 0.16, u + 0.16, -0.035, -0.025, w - 0.24, w + 0.08, WHITE)
    at.box('iron', u - 0.06, u + 0.06, -0.05, -0.035, w + 0.03, w + 0.12, IRON)
    at.bar('iron', (u, -0.02, w + 0.09), (u, -0.10, w + 0.09), 0.025, IRON, n=5)
    turn = [(u + 0.13 * math.sin(a), -0.08, w - 0.02 + 0.13 * math.cos(a)) for a in np.linspace(0.0, 2.0 * math.pi, 15)]
    at.line('iron', turn, 0.026, IRON, n=6)


def mooring_post(at):
    """An old pile before the corner of the shop, on the side of the water, of the wood and the make of the pier's: it is one of the harbour's posts, nothing that points to itself."""
    u, out, high, r = S['post']
    x, y, z = at.pt(u, -out, 0.0)
    with at.mesh.part('wood'), at.mesh.collider():
        at.mesh.box((x, y, z + 0.5 * high), (2.0 * r, 2.0 * r, high), 0.0, POLE)
    with at.mesh.part('wood', False):
        timber_pile(at.mesh, x, y, z - 0.1, z + high, r, PILE)


def wind_cloth_thing():
    """The strip of cloth over the end of the bracket of the wooden fish, which no hand uses: at noon it hangs, in the evening the wind holds it out, and the storm has torn it off but for its hem. It is
    before her own work there, the same whatever she does, so the evening is where to look for the wind.
    WHY there: against the sky, and in sight of the ring and of the pile alike. On the pile it was a flag on the right answer."""
    high, long, wide = S['staff']
    x, y, z = bracket_end()
    top = np.array((x, y, z + high - 0.1))

    def box(moment, bearing, fall, length, shade, fork):
        parts = rag(top, math.radians(90.0 - bearing), fall, length, wide, tone(CLOTH, shade), fork=fork)
        look = [(shape, tuple(np.subtract(p, top)), size, turn, tilt, colour, glow) for shape, p, size, turn, tilt, colour, glow in parts]
        return 0, moment, 'awning', tuple(top), (0.03, 0.03, 0.10), 0.0, look
    return dict(name='wind cloth', verb='open', handle=(x, y, float(top[2]) - 0.6), item='', after='', text='',
                boxes=[box('noon', *NOON, long, 1.0, False), box('evening+festival', *EVENING, long, 1.0, False), box('B', *EVENING, 0.18, 0.72, True)])


def awning_whole(m):
    """The awning as it stands before the storm."""
    awning(wall_frame(m))


def awning(at):
    (u0, u1, w1, w0, out), n, parts = S['awning'], STRIPES, 4

    def top(f):
        """The point at the share f of the slope from the front to the wall: (v, w)."""
        return -out * (1.0 - f), w0 + (w1 - w0) * f - 0.24 * f * (1.0 - f)
    for k in range(n):
        p, q = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
        for j in range(parts):
            (va, wa), (vb, wb) = top(j / parts), top((j + 1) / parts)
            at.quad('trim', (p, va, wa), (q, va, wa), (q, vb, wb), (p, vb, wb), (G.BLUE, G.CREAM)[k % 2])
    G.valance(at.sub(0.5 * (u0 + u1), *top(0.0)), u1 - u0, S['scallop'], n, (G.BLUE, G.CREAM), hangs=BACKED, corners=True)
    at.bar('wood', (u0, -out + 0.03, w0 - 0.03), (u1, -out + 0.03, w0 - 0.03), 0.035, POLE, n=6)
    at.box('wood', u0, u1, -0.05, 0.0, w1 - 0.1, w1 + 0.02, POLE)
    for u in (u0 + 0.05, u1 - 0.05):
        at.bar('wood', (u, -out + 0.03, w0 - 0.03), (u, 0.0, w1 - 0.06), 0.025, POLE, n=6)
    foot = FOOT
    at.bar('wood', (foot, -out + 0.03, 0.0), (foot, -out + 0.03, w0 - 0.03), 0.05, POLE, n=8)
    at.bar('iron', (u1 - 0.05, -out + 0.03, w0 - 0.03), (u1 - 0.05, 0.0, w0 - 1.0), 0.018, IRON)
    G.barrel_lantern(at.sub(0.55 * u0 + 0.45 * u1, -0.5, w0 + 0.32), 0.11, lit=True, hangs=True)
    at.lathe('iron', foot, -out + 0.03, ((0.09, 0.0), (0.09, 0.05), (0.06, 0.09)), IRON, n=8)


def ice_bench(at, rng):
    u0, u1, a, b, high = S['bench']
    wide, deep = u1 - u0, b - a
    x0, y0, z0 = at.pt(u0, -b, 0.0)
    x1, y1, _ = at.pt(u1, -a, 0.0)
    with at.mesh.part('wood'), at.mesh.collider():
        at.mesh.box((0.5 * (x0 + x1), 0.5 * (y0 + y1), z0 + 0.5 * high), (abs(x1 - x0), abs(y1 - y0), high), 0.0, G.PLANK)
    c = at.sub(0.5 * (u0 + u1), -0.5 * (a + b), 0.0)
    for su in (-1, 1):
        for sv in (-1, 1):
            c.box('wood', *sorted((su * (0.5 * wide), su * (0.5 * wide - 0.07))), *sorted((sv * 0.5 * deep, sv * (0.5 * deep - 0.07))), 0.0, high - 0.1, POLE)
    c.box('wood', -0.5 * wide, 0.5 * wide, -0.5 * deep, 0.5 * deep, high - 0.2, high - 0.12, POLE)
    c.box('wood', -0.5 * wide, 0.5 * wide, -0.5 * deep, 0.5 * deep, 0.14, 0.18, tone(G.PLANK, 0.8))
    for k in (-1, 1):
        w = 0.5 * wide - 0.02
        t = c.sub(k * 0.25 * wide, 0.0, high - 0.06, 0.0, 0.16)
        G.tray(t, w, deep, 0.09, G.CRATE_BLUE, G.ICE)
        G.ice(t, w - 0.05, deep - 0.05, 0.05, rng)
        G.fish_row(t, w - 0.08, deep - 0.1, 0.06, 0 if k < 0 else 1, rng)
        G.card(t.sub(0.2 * w, 0.5 * deep, 0.14))
    G.basket(c.sub(-0.15, 0.0, 0.18), 0.15, 0.2)
    G.heap(c.sub(-0.15, 0.0, 0.18), 0.19, 0.19, 0.15, 0.05, (G.LEMON,), rng, long=1.25)
    G.glass_float(c.sub(0.17, 0.0, 0.18), 0.13, G.GLASS_FLOATS[0])


def bracket_end():
    """The end of the bracket that the wooden fish hangs from, out over the water side of the corner."""
    out, w, _long = S['sign']
    return HS.x(HS.HALF) - 0.1, HS.y(0.0) - out - 0.75, spec.QUAY_Z + w + 0.62


def hung_fish(mesh):
    """The wooden fish on its bracket: it hangs square to the quay, so whoever comes along the quay sees its whole flank."""
    out, w, long = S['sign']
    x, y = HS.x(HS.HALF) - 0.1, HS.y(0.0)
    f = G.At(mesh, (x, y, spec.QUAY_Z), axes=np.array([[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]))      # u out over the water, w up
    arm = w + 0.62
    f.bar('iron', (0.0, 0.0, arm), (out + 0.75, 0.0, arm), 0.03, IRON, n=6)
    x, y, z = bracket_end()
    mesh.tube((x, y, z), (x, y, z + S['staff'][0]), 0.022, 0.018, IRON, n=6)      # the staff of the wind cloth
    f.bar('iron', (0.0, 0.0, arm - 0.75), (0.8, 0.0, arm), 0.022, IRON, n=6)
    with mesh.hung(BOARD, (1.0, 0.0), below(f.pt(0.0, 0.0, arm))):
        for u in (out - 0.45, out + 0.35):
            f.bar('iron', (u, 0.0, arm), (u, 0.0, w + 0.18), 0.012, IRON, n=4)
        for s in (1.0, -1.0):                                                    # both flanks, each swollen to its own side
            side = G.At(mesh, f.pt(out, 0.0, w), axes=np.array([[0.0, 0.0, s], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]))
            G.fish(side, long, G.BLUE, G.CREAM)


def stick(shape, p, q, wide, colour):
    """A part of a look from p to q of the wall's frame, `wide` across: a part's own height is turned round its u toward its v (parts/looks.py)."""
    d = np.subtract(q, p)
    long = float(np.linalg.norm(d))
    return shape, tuple(0.5 * np.add(p, q)), (wide, wide, long), math.atan2(-d[0], d[1]), math.acos(d[2] / long), colour, 0.0


def _in_wall(u, w, wide, high, turn, colour, v=-0.02, thick=0.012):
    """A part of a look that lies flat before the wall, turned by `turn` in the wall's own plane."""
    return CUBE, (u, v, w), (thick, wide, high), 0.5 * math.pi, turn, colour, 0.0


def _board():
    """The board on the wall that the cloth is nailed to."""
    u0, u1, w1, _w0, _out = S['awning']
    return CUBE, (0.5 * (u0 + u1), -0.035, w1 - 0.04), (u1 - u0, 0.07, 0.14), 0.0, 0.0, tone(G.PLANK, 1.1), 0.0


def _whole_parts():
    """The awning in the storm night, tied down, as two looks: its cloth without the sag, a round scallop at the end of each stripe; its timber and
    the band over the upper halves of the scallops."""
    u0, u1, w1, w0, out = S['awning']
    wide, fall, slope = (u1 - u0) / STRIPES, math.atan2(w1 - w0, out), math.hypot(w1 - w0, out)
    front, hem = (-out + 0.03, w0 - 0.03), 0.45 * S['scallop']
    cloth = []
    for k in range(STRIPES):
        u, colour = u0 + wide * (k + 0.5), (G.BLUE, G.CREAM)[k % 2]
        cloth += [(CUBE, (u, -0.5 * out, 0.5 * (w0 + w1)), (wide, slope, 0.02), 0.0, -fall, colour, 0.0),
                  (CYLINDER, (u, -out - 0.01, w0 - hem), (wide, 2.0 * (S['scallop'] - hem), 0.015), 0.0, 0.5 * math.pi, colour, 0.0)]
    timber = [_board(), stick(CYLINDER, (FOOT, front[0], 0.0), (FOOT, *front), 0.10, POLE), stick(CYLINDER, (u0, *front), (u1, *front), 0.07, POLE),
              (CYLINDER, (FOOT, front[0], 0.03), (0.18, 0.18, 0.06), 0.0, 0.0, IRON, 0.0),
              stick(CYLINDER, (u0 + 0.05, *front), (u0 + 0.05, 0.0, w1 - 0.06), 0.05, POLE), stick(CYLINDER, (u1 - 0.05, *front), (u1 - 0.05, 0.0, w1 - 0.06), 0.05, POLE),
              stick(CYLINDER, (u1 - 0.05, *front), (u1 - 0.05, 0.0, w0 - 1.0), 0.036, IRON)]
    bands = [(CUBE, (u0 + wide * (k + 0.5), -out - 0.02, w0 - 0.5 * hem + 0.02), (wide, 0.02, hem + 0.04), 0.0, 0.0, (G.BLUE, G.CREAM)[k % 2], 0.0) for k in range(STRIPES)]
    return cloth, timber + bands


def _torn_parts():
    """The awning that nobody tied, as two looks: the pole through the pane and the broken glass; the board with rags of the cloth, and the rail and what fell on the stones."""
    u0, u1, w1, _w0, out = S['awning']
    _wall, mid, broad, sill, top = next(w for w in HS.hut_windows() if w[0] == 'east')
    sill, top = sill - spec.QUAY_Z, top - spec.QUAY_Z
    heart, wide = 0.5 * (sill + top), (u1 - u0) / STRIPES
    foot = np.array((-0.3, -1.2, 0.0))                                            # it slid toward the wall and along it as it fell, so it leans to an eye on the quay; as long as it stood, so its head is in the room
    way = np.array((mid, 0.0, heart)) - foot
    head = foot + way / np.linalg.norm(way) * S['awning'][3]
    pane, hole = (0.62, 0.72, 0.78), (broad, top - sill)
    crash = [stick(CYLINDER, foot, head, 0.10, POLE), (CUBE, (mid, REVEAL + 0.012, heart), (hole[0], 0.012, hole[1]), 0.0, 0.0, (0.05, 0.06, 0.08), 0.0)]
    for su, sw, size in ((-0.5, 0.36, 0.20), (0.5, 0.42, 0.15), (-0.5, -0.30, 0.15), (0.5, -0.36, 0.21), (0.10, 0.5, 0.19), (-0.22, -0.5, 0.21)):
        crash.append(_in_wall(mid + su * hole[0], heart + sw * hole[1], size, size, 0.25 * math.pi, pane, REVEAL))        # teeth of glass: squares on their corner, half in the wall
    for u, v, turn in ((0.62, -0.72, 0.3), (0.95, -0.80, 1.1), (1.15, -0.62, 2.0), (0.80, -0.95, 0.7), (1.25, -0.92, 1.6)):
        crash.append((CUBE, (u, v, 0.008), (0.09, 0.05, 0.008), turn, 0.0, pane, 0.0))
    under, cloth = w1 - 0.11, [_board()]
    for k, long, lean in ((0, 0.8, 0.10), (1, 0.40, -0.06), (4, 0.6, 0.08), (5, 0.35, 0.14), (9, 0.45, -0.10), (10, 1.0, 0.05)):    # rags, each to a point; none long over the door
        u, colour = u0 + wide * (k + 0.5), tone((G.BLUE, G.CREAM)[k % 2], 0.85)
        cloth += [_in_wall(u + 0.5 * long * math.sin(lean), under - 0.5 * long, 0.8 * wide, long, lean, colour, -0.05),
                  _in_wall(u + long * math.sin(lean), under - long, 0.566 * wide, 0.566 * wide, 0.25 * math.pi + lean, colour, -0.05)]
    a, b = np.array((0.4, -out - 0.55, 0.035)), np.array((2.3, -out - 0.15, 0.035))
    turn = math.atan2(b[1] - a[1], b[0] - a[0])
    cloth.append(stick(CYLINDER, a, b, 0.07, POLE))
    for f, long, k in ((0.2, 0.46, 0), (0.38, 0.34, 1), (0.56, 0.52, 0)):                                                  # cloth that fell, bent over the rail
        at = a + (b - a) * f
        for side in (-1.0, 1.0):
            reach = 0.5 * long
            cloth.append((CUBE, (at[0] - side * reach * math.sin(turn), at[1] + side * reach * math.cos(turn), 0.045), (0.31, long, 0.012), turn, side * math.atan2(0.07, long),
                          tone((G.BLUE, G.CREAM)[k], 0.8), 0.0))
    return crash, cloth


def awning_things():
    """The awning of the storm night, which no hand uses there: the day sets it open when it was tied to the ring. Its boxes are the board on the wall, over every head."""
    u0, u1, w1, _w0, _out = S['awning']
    at = wall_frame(None)
    mid = (0.5 * (u0 + u1), -0.025, w1 - 0.04)
    half = (0.5 * (u1 - u0), 0.025, 0.06)

    def box(state, parts):
        look = [(shape, tuple(np.subtract(p, mid)), size, turn, tilt, tone(colour, 0.72), glow) for shape, p, size, turn, tilt, colour, glow in parts]
        return state, 'B', 'awning', at.pt(*mid), half, math.pi / 2, look
    return [dict(name='awning night', verb='open', handle=at.pt(FOOT, -S['awning'][4], KNOT), item='', after='', text='',
                 boxes=[box(0, parts) for parts in _torn_parts()] + [box(1, parts) for parts in _whole_parts()])]
