"""The church square on the island (docs/DESIGN.md 7.2, 7.8): the porch before the door of the church, with a flat roof 3.6 m up, and the tower, its
stair, its belfry and its bell (parts/tower.py); the notice board under the porch and, in the storm night, the lists of names on it (docs/DESIGN.md 10.6).
"""
import math

import numpy as np

from .. import spec
from ..mesh import P
from . import tower
from ..solids import church as CH
from .blocks import emit_block, tone
from .looks import CUBE, CYLINDER, INK, PAPER

STONE = tuple(np.array(P['stone']) * 0.92)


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


# ---------------------------------------------------------------------------------------------------- the notice board

BOARD = spec.CHURCH_BOARD
OAK = (0.46, 0.34, 0.23)
IRON = (0.20, 0.21, 0.23)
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
