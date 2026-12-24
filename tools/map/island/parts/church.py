"""The church square on the island (docs/DESIGN.md 7.2, 7.8): the porch before the door of the church, with a flat roof 3.6 m up, and the tower, its
stair, its belfry and its bell (parts/tower.py); what the nave has besides its art: its windows from inside and its candles; the notice board under the porch and, in the storm night, the lists of names on it (docs/DESIGN.md 10.6).
"""
import math

import numpy as np

from .. import spec
from ..mesh import Mesh, P
from . import tower
from ..solids import church as CH
from .blocks import emit_block, tone
from .looks import CUBE, CYLINDER, INK, PAPER

STONE = tuple(np.array(P['stone']) * 0.92)
IRON, OAK = (0.20, 0.21, 0.23), (0.46, 0.34, 0.23)


def porch(mesh):
    """The porch (solids/church.py). Under the hand-made art (spec.ART church pieces 'porch') it is the art's collider."""
    with mesh.part('stone'):
        for bl in CH.porch_piers():                                                    # four piers (the wall of the church is the fifth side)
            emit_block(mesh, bl, STONE)
        r = CH.porch_roof()
        mesh.box((0.5 * (r.x0 + r.x1), 0.5 * (r.y0 + r.y1), 0.5 * (r.z0 + r.z1)), (r.x1 - r.x0, r.y1 - r.y0, r.z1 - r.z0), 0.0, STONE, tone(P['stone'], 1.05))


def church_static(mesh, t, blds):
    """Inside the bell tower: its floor, its stair, its belfry and its bell (parts/tower.py). Under the hand-made art (spec.ART church pieces
    'belfry') it is the art's collider."""
    b = next(x for x in blds if x['kind'] == 'tower')
    tower.floor(mesh, b)
    tower.stair(mesh, b)
    tower.belfry(mesh, b)


# ---------------------------------------------------------------------------------------------------- the nave

WAX, TIN = (0.84, 0.68, 0.42), (0.30, 0.23, 0.18)                                     # beeswax; the plates that stand behind the candles of the walls
FLAME = ((1.0, 0.94, 0.86), (1.0, 0.823, 0.58), (1.0, 0.7, 0.3))                    # a flame from its heart to its tip, all of the hue of the one warm accent


def side_windows():
    """The middles in x of the lancets of a long wall, as houses.church_walls places them."""
    side, long = spec.CHURCH_WINDOWS['side'], spec.CHURCH['w'] - 1.5
    n = max(side['least'], int(long / side['every']))
    return [CH.X0 + 0.75 + (k + 0.5) * long / n for k in range(n)]


def nave_panes(mesh):
    """The glass of the windows as the room sees it, behind the glass of the art (art/church/nave.py), which faces the outside. A pane of the plan is never lit (src/scene/TownBake.h):
    it shows the sky of the moment, so in the storm the windows glow amber from the square and are dark and cold from the room. The front has one light: the other's
    place is behind the tower."""
    W = spec.CHURCH_WINDOWS
    side, front, pad = W['side'], W['front'], spec.CHURCH_FLOOR
    deep = 0.5 * CH.TH + 0.01

    def pane(place, middle, outline):
        """A fan round `middle` over `outline`, points (along, up) anticlockwise as the room sees them."""
        for p, q in zip(outline, outline[1:] + outline[:1]):
            mesh.tri(place(*middle), place(*p), place(*q), P['glass'], 0.0, 0.2)

    def lancet(half, z0, z1):
        head = [(half * math.cos(math.pi * k / 8), z1 - half + half * math.sin(math.pi * k / 8)) for k in range(9)]
        return (0.0, 0.5 * (z0 + z1)), [(-half, z0), (half, z0)] + head
    with mesh.part('glass', False):
        for x in side_windows():
            pane(lambda a, z: (x - a, CH.Y0 + deep, pad + z), *lancet(side['half'], *side['z']))
            pane(lambda a, z: (x + a, CH.Y1 - deep, pad + z), *lancet(side['half'], *side['z']))
        cy = spec.CHURCH['c'][1]
        pane(lambda a, z: (CH.X1 - deep, cy - front['off'] - a, pad + z), *lancet(front['half'], *front['z']))
        up, r, _n = W['rose']
        ring = [(r * math.cos(2 * math.pi * k / 24), up + r * math.sin(2 * math.pi * k / 24)) for k in range(24)]
        pane(lambda a, z: (CH.X1 - deep, cy - a, pad + z), (0.0, up), ring)


def candle_places():
    """(x, y, z of its foot, its height) of every candle of the nave (spec.CHURCH_CANDLES), no two neighbours as long; and of the brackets (x, y, z, the way to the wall in y)."""
    C, floor = spec.CHURCH_CANDLES, spec.CHURCH_FLOOR
    out = [(x, y, floor + up, 0.20 + 0.06 * (k % 3)) for k, (x, y, up) in enumerate(C['rows'] + C['stands'])]
    brackets = [(x, wall - side * C['out'], floor + C['high'], side) for x in C['brackets'] for wall, side in ((CH.Y0 + CH.TH, -1), (CH.Y1 - CH.TH, 1))]
    return out + [(x, y, z, 0.24) for x, y, z, _side in brackets], brackets


def nave_candles(mesh):
    """The candles, with their dishes and the iron brackets of the long walls, as they stand in every state."""
    candles, brackets = candle_places()
    with mesh.part('plaster', False):
        for x, y, z, high in candles:
            mesh.cyl((x, y), 0.032, 0.028, z, z + high, WAX, n=6)
    with mesh.part('iron', False):
        for x, y, z, _high in candles:
            mesh.cyl((x, y), 0.05, 0.075, z - 0.01, z + 0.02, IRON, n=8)
        for x, y, z, side in brackets:
            out = spec.CHURCH_CANDLES['out']
            mesh.box((x, y + side * 0.5 * out, z - 0.03), (0.03, out, 0.03), 0.0, IRON)
            mesh.box((x, y + side * (out - 0.012), z + 0.17), (0.20, 0.024, 0.62), 0.0, TIN)          # the plate behind it: the flame is seen on its dark, not on the lit wall
            mesh.cyl((x, y + side * (out - 0.012)), 0.10, 0.10, z + 0.47, z + 0.49, IRON, n=8)
        for x, y, up in spec.CHURCH_CANDLES['stands']:
            foot = spec.CHURCH_FLOOR + 0.03
            mesh.cyl((x, y), 0.016, 0.016, foot, foot + up, IRON, n=6)
            mesh.cyl((x, y), 0.15, 0.05, foot, foot + 0.06, IRON, n=8)


def nave_flames(part):
    """One part of every flame, from their hearts (0) to their tips (2), in the storm night alone (town/__init__.py of_the_night gives each its colour: FLAME)."""
    tall = spec.CHURCH_CANDLES['flame']
    rings = (((0.012, 0.0), (0.032, 0.28), (0.029, 0.42)), ((0.029, 0.42), (0.021, 0.60), (0.014, 0.74)), ((0.014, 0.74), (0.006, 0.89), (0.001, 1.0)))[part]
    mesh = Mesh()
    for x, y, z, high in candle_places()[0]:
        foot = z + high + 0.01
        for (r0, f0), (r1, f1) in zip(rings, rings[1:]):
            mesh.cyl((x, y), r0, r1, foot + f0 * tall, foot + f1 * tall, FLAME[part], n=6, cap=False, e=1.0)
    return mesh


def nave_shelter(mesh):
    """What the people of the shelter have brought (spec.SHELTER), in the storm night: a crate with three folded blankets, a tied bedroll, a blanket hung over the back of a pew."""
    floor, red, blue, cream = spec.CHURCH_FLOOR + 0.03, (0.60, 0.26, 0.22), (0.30, 0.38, 0.52), (0.80, 0.72, 0.58)
    x, y = spec.SHELTER['crate']
    with mesh.collider():
        mesh.box((x, y, floor + 0.3), (0.62, 0.48, 0.6), 0.0, OAK)
    with mesh.part('wood', False):
        mesh.box((x, y, floor + 0.2), (0.60, 0.44, 0.4), 0.0, tone(OAK, 0.7))
        for k in range(3):                                       # its boards, a finger apart
            mesh.box((x, y, floor + 0.07 + 0.135 * k), (0.63, 0.47, 0.115), 0.0, OAK)
    with mesh.part('cloth', False):
        for k, colour in enumerate((blue, cream, red)):
            mesh.box((x + 0.01 * (k - 1), y, floor + 0.45 + 0.085 * k), (0.54 - 0.03 * k, 0.40 - 0.02 * k, 0.075), 0.05 * (k - 1), colour)
        bx, by = spec.SHELTER['roll']
        for half, r, colour in ((0.30, 0.135, (0.44, 0.45, 0.30)), (0.305, 0.07, (0.30, 0.31, 0.21))):      # the roll, and the turns of its cloth at the ends
            mesh.tube((bx - half, by, floor + 0.135), (bx + half, by, floor + 0.135), r, r, colour, n=12)
        for at in (-0.16, 0.16):                                 # its two straps
            mesh.tube((bx + at - 0.018, by, floor + 0.135), (bx + at + 0.018, by, floor + 0.135), 0.142, 0.142, OAK, n=12)
        mesh.box((bx, by - 0.06, floor + 0.006), (0.86, 0.50, 0.012), 0.0, tone(red, 0.8))           # the mat it lies on
        px, py = spec.SHELTER['pew']
        hung_blanket(mesh, px + 0.5 * spec.PEWS['deep'], py, spec.CHURCH_FLOOR + 0.02 + spec.PEWS['back'])


BLANKET, BANDS = (0.66, 0.34, 0.24), (0.84, 0.70, 0.48)


def hung_blanket(mesh, x, y, top, wide=0.74, cols=14):
    """A blanket over the back of a pew whose top edge runs along y at `top`: a sheet down both sides, its folds deeper toward the hem, the hem a wave, with two bands near it."""
    def at(u, down, side):
        """The point `u` (-0.5 .. 0.5) along it and `down` (0 .. 1) from the top to the hem of a side."""
        wave = math.sin(11.0 * u + 0.8 * side) + 0.5 * math.sin(23.0 * u + 1.7)
        long = (0.62 if side > 0 else 0.40) + 0.022 * wave + 0.05 * u
        return x + side * (0.052 + 0.016 * down * (1.2 + wave)), y + wide * u * (1.0 + 0.04 * down), top + 0.018 - long * down
    rows = (0.0, 0.25, 0.5, 0.72, 0.78, 0.84, 0.90, 1.0)
    for k in range(cols):
        u0, u1 = k / cols - 0.5, (k + 1) / cols - 0.5
        mesh.quad(at(u0, 0.0, -1), at(u0, 0.0, 1), at(u1, 0.0, 1), at(u1, 0.0, -1), BLANKET)
        for side in (-1, 1):
            for row, (d0, d1) in enumerate(zip(rows, rows[1:])):
                colour = BANDS if row in (3, 5) else BLANKET
                q = (at(u0, d1, side), at(u1, d1, side), at(u1, d0, side), at(u0, d0, side))
                mesh.quad(*(q if side > 0 else q[::-1]), colour)


def candle_lights():
    """The lights of the candles as the town file has them: (x, y, z, range, intensity, flicker, the states it is dark in), in the storm night alone."""
    C, floor = spec.CHURCH_CANDLES, spec.CHURCH_FLOOR
    lights = [(x, y, floor + up, reach, strength) for x, y, up, reach, strength in C['lights']]
    reach, strength, before = C['bracket_light']                             # `before` the flame, or the wall beside it would be the brightest thing of the room
    lights += [(x, y - side * before, z + 0.4, reach, strength) for x, y, z, side in candle_places()[1]]
    return [(*light, 0.10, ('noon', 'evening', 'festival')) for light in lights]


# ---------------------------------------------------------------------------------------------------- the notice board

BOARD = spec.CHURCH_BOARD
LIT = (1.0, 0.78, 0.44)                                          # what shines: the warm accent of every light (town/materials.py "lamp")
WARM = (1.0, 0.93, 0.81)                                         # the lantern's light on the paper
SHEET_GLOW = (0.08, 0.30)                                        # the sheets' own light at the far end of the board and beside its lantern: no lamp of the town is spent on it


def on_board(u, out, w):
    """The place on the island's axes u metres along the board from its middle, `out` in front of the middle of its panel, w over the paving."""
    x, y = BOARD["c"]
    a = math.radians(BOARD["turn"])
    return x + u * math.cos(a) + out * math.sin(a), y + u * math.sin(a) - out * math.cos(a), spec.CHURCH_Z + w


def board(mesh):
    """The board as it stands in every state: two posts, the panel of boards in its frame, a small roof of two slopes, and the programme of the festival on its left."""
    a, w, t, post = math.radians(BOARD["turn"]), BOARD["w"], BOARD["thick"], BOARD["post"]
    low, high = BOARD["low"], BOARD["high"]
    long, deep, over = BOARD["roof"]

    def piece(u, out, z, size, colour, tilt=None):
        mesh.box(on_board(u, out, z), size, a, colour, tilt=(0.0, tilt) if tilt else None)
    with mesh.part('wood'):
        for side in (-1, 1):
            piece(side * 0.5 * (w - post), 0.0, 0.5 * (high + over), (post, post, high + over), tone(OAK, 0.85))
        piece(0.0, 0.0, 0.5 * (low + high), (w - 2 * post, t, high - low), OAK)
    with mesh.part('wood', False):
        for z in (low, high):
            piece(0.0, 0.01, z, (w - 2 * post, t + 0.03, 0.07), tone(OAK, 0.8))
        piece(0.0, 0.0, high + 0.5 * over, (w - 2 * post, t, over + 0.07), tone(OAK, 0.75))      # the board that closes the gap between the frame and the ridge
        piece(0.0, 0.0, 0.35, (w - 2 * post, 0.05, 0.08), tone(OAK, 0.8))
        rise = math.atan2(over, 0.5 * deep)
        for side in (-1, 1):                                     # the two slopes, from the ridge down to the front and the back
            piece(0.0, side * 0.25 * deep, high + over + 0.06, (long, 0.5 * deep / math.cos(rise) + 0.03, 0.03), tone(OAK, 0.7), side * rise)
    with mesh.part('cloth', False):                              # the programme: a sheet of the festival's colours
        piece(-0.36, 0.5 * t + 0.004, high - 0.34, (0.20, 0.006, 0.30), (0.90, 0.84, 0.68))
        for under, wide, colour in ((0.235, 0.16, (0.74, 0.30, 0.24)), (0.30, 0.13, (0.30, 0.42, 0.58)), (0.345, 0.15, (0.35, 0.32, 0.30)), (0.38, 0.12, (0.35, 0.32, 0.30)), (0.415, 0.14, (0.35, 0.32, 0.30))):
            piece(-0.36, 0.5 * t + 0.008, high - under, (wide, 0.004, 0.022), colour)


def name_list(u, z, w, h, names, seed):
    """One list on the board: a sheet with a heading and `names` lines, a name and a mark behind it, written by many hands: no two lines as long."""
    near = min(1.0, max(0.0, 0.5 + u / BOARD["w"]))
    glow = SHEET_GLOW[0] + (SHEET_GLOW[1] - SHEET_GLOW[0]) * near
    paper = tone(tuple(p * c for p, c in zip(PAPER, WARM)), (0.74 + 0.18 * near) * (1.0 - 0.05 * (seed % 3)))
    front = -0.5 * BOARD["thick"] - 0.012 - 0.004 * (seed % 3)   # the sheets lie over one another at their edges
    out = [(CUBE, (u, front, z), (w, 0.005, h), 0.0, 0.0, paper, glow), (CUBE, (u, front - 0.004, z + 0.5 * h - 0.035), (0.6 * w, 0.003, 0.018), 0.0, 0.0, INK, 0.0),
           (CUBE, (u + 0.01, front - 0.006, z + 0.5 * h - 0.012), (0.014, 0.010, 0.014), 0.0, 0.0, (0.66, 0.22, 0.16), 0.0)]      # the pin that holds it
    step = (h - 0.10) / names
    for k in range(names):
        n = (seed * 5 + k * 7) % 11 / 10.0                       # 0 .. 1, in no order
        long = w * (0.30 + 0.26 * n)
        left = u - 0.42 * w + 0.02 * ((k * 3 + seed) % 3)
        zk = z + 0.5 * h - 0.075 - (k + 0.4) * step
        out.append((CUBE, (left + 0.5 * long, front - 0.004, zk), (long, 0.003, 0.013), 0.0, 0.0, INK, 0.0))
        if (k + seed) % 4:                                       # a mark behind the name; every fourth has none yet
            out.append((CUBE, (u + 0.32 * w, front - 0.004, zk), ((0.14 + 0.10 * (k % 2)) * w, 0.003, 0.011), 0.0, 0.0, tone(INK, 1.6), 0.0))
    return out


def board_lantern():
    """A storm lantern on the right post, under the roof: what the lists are read by."""
    u, v, z = 0.5 * BOARD["w"] - 0.05, -0.15, BOARD["high"] - 0.25
    bars = [(CUBE, (u + a * 0.055, v + b * 0.055, z), (0.014, 0.014, 0.15), 0.0, 0.0, IRON, 0.0) for a in (-1, 1) for b in (-1, 1)]
    return bars + [(CUBE, (u, v, z), (0.10, 0.10, 0.14), 0.0, 0.0, LIT, 1.0), (CUBE, (u, v, z - 0.08), (0.13, 0.13, 0.025), 0.0, 0.0, IRON, 0.0),
            (CUBE, (u, v, z + 0.08), (0.14, 0.14, 0.02), 0.0, 0.0, IRON, 0.0), (CYLINDER, (u, v, z + 0.16), (0.012, 0.012, 0.12), 0.0, 0.0, IRON, 0.0),
            (CUBE, (u, 0.5 * v, z + 0.22), (0.02, 0.2, 0.02), 0.0, 0.0, IRON, 0.0)]


# the line of the board (its Japanese in data/text_ja.tsv)
NAMES = "THE LISTS ON THE CHURCH BOARD: THE NAMES OF THOSE WHO HAVE NOT COME BACK."


def board_things():
    """The lists of names of the storm night, as a mark to read of the town file (scene/Things.h). The board itself is of the town and stands in every state."""
    z = 0.5 * (BOARD["low"] + BOARD["high"])
    places = ((-0.17, z - 0.03, 0.27, 0.62, 9, 1), (0.12, z + 0.05, 0.27, 0.56, 8, 2), (0.368, z - 0.12, 0.195, 0.42, 5, 3))
    looks = [[part for s in some for part in name_list(*s)] for some in (places[:1], places[1:])]
    looks[0] += board_lantern()

    def on_box(part):                                            # from the paving to the middle of the box
        shape, (u, v, w), *rest = part
        return (shape, (u, v, w - z), *rest)
    half = (0.5 * BOARD["w"] - BOARD["post"], 0.02, 0.5 * (BOARD["high"] - BOARD["low"]))
    boxes = [(0, "B", "mark", on_board(0.0, 0.0, z), half, math.radians(BOARD["turn"]), [on_box(p) for p in look]) for look in looks]
    return [dict(name="church board", verb="read", handle=on_board(0.0, 0.5, 1.0), boxes=boxes, item="", after="", text=NAMES)]
