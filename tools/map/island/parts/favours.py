"""The lantern at the lighthouse door (docs/DESIGN.md 10.6; spec.DOOR_LANTERN) and the things of two favours done in passing (8.6; spec.KEG, spec.DOOR_CANDLES): the keg outside the net loft, carried from the quay up to the roof over the
line that old storms left on the shed's wall, and the candles before the porch of the church, for which a lamp under glass is set. The third, the awning, is the fish shop's.

Each is a thing of the town file with a shut state, as the map has it, and an open one, as the player leaves it. Neither has a line of text: it is used
as a line of data/ties.tsv (src/scene/Ties.h), at the places given there. In the storm night the shut keg is broken down to its bottom, four staves and a hoop, and the candles are out.
"""
import math

import numpy as np

from .. import spec
from . import goods as G
from .beacon import COPPER
from .blocks import Frame, tone
from .fish_shop import stick
from .looks import CUBE, CYLINDER, SPHERE

IRON, ROPE, WAX, FLAME, GLASS = (0.16, 0.15, 0.16), (0.72, 0.64, 0.48), (0.90, 0.83, 0.66), (1.0, 0.78, 0.44), (0.80, 0.88, 0.88)
STONE, WET = (0.72, 0.66, 0.57), 0.72                       # everything of the storm night is painted darker (docs/DESIGN.md 6.2)


def _keg(high, wide):
    """A keg round the middle of its box: three rings of staves, the widest in the middle, four hoops, the rim and the lid that lies under it."""
    wood, third = tone(G.PLANK, 0.95), high / 3.0
    parts = [(CYLINDER, (0.0, 0.0, dw * third), (wide * w, wide * w, third), 0.0, 0.0, tone(wood, t), 0.0) for dw, w, t in ((-1, 0.90, 0.92), (0, 1.0, 1.0), (1, 0.90, 0.96))]
    parts += [(CYLINDER, (0.0, 0.0, w * high), (wide * r, wide * r, 0.03), 0.0, 0.0, IRON, 0.0) for w, r in ((-0.44, 0.93), (-0.17, 1.02), (0.17, 1.02), (0.44, 0.93))]
    return parts + [(CYLINDER, (0.0, 0.0, 0.5 * high), (0.76 * wide, 0.76 * wide, 0.006), 0.0, 0.0, tone(wood, 0.72), 0.0), (CYLINDER, (0.0, 0.0, 0.5 * high), (0.07, 0.07, 0.03), 0.0, 0.0, G.CREAM, 0.0)]


def _darker(parts, share=WET):
    return [(*p[:5], tone(p[5], share), p[6]) for p in parts]


def keg_thing(shed):
    """The keg: shut on the quay before the shed, open at the edge of its roof, in sight from the quay."""
    f, K = Frame(shed), spec.KEG
    half = (0.5 * K["wide"], 0.5 * K["wide"], 0.5 * K["high"])

    def box(state, moment, place, floor, parts):
        return state, moment, "keg", (*f.pt(*place), floor + half[2]), half, f.ang, parts
    keg = _keg(K["high"], K["wide"])
    x, y = f.pt(*K["low"])
    left = [(CUBE, (u, v, 0.012), (0.12, 0.56, 0.03), turn, 0.0, tone(G.PLANK, t), 0.0) for u, v, turn, t in ((-0.62, -0.15, 0.5, 0.85), (-0.98, -0.4, 1.9, 0.9), (-0.1, -0.42, 1.7, 0.75), (0.74, -0.3, 2.5, 0.8))]
    for k in range(9):                                                           # its bottom still stands, the staves broken off at one height and another
        a = 2.0 * math.pi * k / 9
        high = (0.24, 0.12, 0.30, 0.17, 0.10, 0.26, 0.14, 0.09, 0.20)[k]
        left.append((CUBE, (0.18 * math.cos(a), 0.18 * math.sin(a), 0.5 * high), (0.12, 0.03, high), a + 0.5 * math.pi, 0.0, tone(G.PLANK, 0.72 + 0.04 * (k % 3)), 0.0))
    left.append((CYLINDER, (0.0, 0.0, 0.05), (0.41, 0.41, 0.03), 0.0, 0.0, IRON, 0.0))
    r = 0.46 * K["wide"]
    for k in range(12):                                                          # a hoop of it, against the foot of the wall
        a, b = (2.0 * math.pi * (k + j) / 12 for j in (0, 1))
        p, q = ((0.36 + r * math.cos(c), 0.27 + 0.16 * math.sin(c), r + r * math.sin(c)) for c in (a, b))
        left.append(stick(CUBE, p, q, 0.028, IRON))
    boxes = [box(0, "A", K["low"], spec.QUAY_Z, keg), (0, "B", "keg", (x, y, spec.QUAY_Z + 0.012), (0.3, 0.3, 0.012), f.ang, left),
             box(1, "A", K["up"], spec.SHEDROOF_Z, keg), box(1, "B", K["up"], spec.SHEDROOF_Z, _darker(keg))]
    return dict(name="loft keg", verb="open", handle=(x, y, spec.QUAY_Z + 1.0), item="", after="", text="", boxes=boxes)


def old_keg(mesh, shed):
    """The keg that is always on the roof, and beside it a beam over the edge with a sling for kegs on its rope, which hangs into the view of whoever stands on the
    quay: from there the two say where a keg belongs."""
    f, K = Frame(shed), spec.KEG
    x, y = f.pt(*K["old"])
    z, third, r, wood = spec.SHEDROOF_Z, K["high"] / 3.0, 0.5 * K["wide"], tone(G.PLANK, 0.92)
    with mesh.part("wood"):
        for k, (r0, r1) in enumerate(((0.86, 1.0), (1.0, 1.0), (1.0, 0.86))):
            mesh.cyl((x, y), r0 * r, r1 * r, z + k * third, z + (k + 1) * third, tone(wood, (0.92, 1.0, 0.96)[k]), n=12)
    with mesh.part("iron", False):
        for w, r1 in ((0.05, 0.90), (0.33, 1.02), (0.67, 1.02), (0.95, 0.90)):
            mesh.cyl((x, y), r1 * r, r1 * r, z + w * K["high"] - 0.015, z + w * K["high"] + 0.015, IRON, n=12)
    at = G.At(mesh, (*f.pt(K["sling"], 0.0), z), f.ang)
    at.bar('wood', (0.0, 0.9, 0.10), (0.0, -0.65, 0.34), 0.055, tone(G.PLANK, 0.6), n=6)          # the beam, its foot on the roof, a prop under it at the edge
    at.bar('wood', (0.0, 0.16, 0.0), (0.0, 0.16, 0.22), 0.05, tone(G.PLANK, 0.6), n=6)
    knot, hoop = -1.75, -2.25                                                                      # the rope's knot and the hoop under it, over a head on the quay
    at.bar('wood', (0.0, -0.6, 0.33), (0.0, -0.6, knot), 0.022, ROPE, n=5)
    ring = [(0.24 * math.cos(a), -0.6 + 0.24 * math.sin(a), hoop) for a in np.linspace(0.0, 2.0 * math.pi, 13)]
    for p, q in zip(ring, ring[1:]):
        at.bar('iron', p, q, 0.022, IRON, n=5)
    for p in ring[:-1:3]:
        at.bar('wood', (0.0, -0.6, knot), p, 0.018, ROPE, n=5)


def tide_line(mesh, shed):
    """The line of the highest storm on the front of the shed, at both sides of its gate: a thin waving crust of salt, and under it the wall's own colour, darker, down to its foot."""
    f, z, K = Frame(shed), spec.KEG["line"], spec.KEG
    wall = spec.PLAIN["walls"][spec.QUAY_LOOK["shed1"][0]]
    with mesh.part("plaster", False):
        for u0, u1, seed in K["marks"]:
            us = np.linspace(u0, u1, 13)
            top = z + 0.05 * np.sin(3.1 * us + seed) + 0.015 * np.sin(11.0 * us + 2.0 * seed)
            for a, b, za, zb in zip(us, us[1:], top, top[1:]):
                p, q = f.pt(a, -0.008), f.pt(b, -0.008)
                mesh.quad((*p, spec.QUAY_Z + K["foot"]), (*q, spec.QUAY_Z + K["foot"]), (*q, zb), (*p, za), tone(wall, 0.84))
                mesh.quad((*p, za), (*q, zb), (*q, zb + 0.04), (*p, za + 0.04), tone(wall, 1.16))


def _candles(lit):
    """Three candles of wax in a dish on a low block, round the middle of its box; a flame on each when they burn."""
    D = spec.DOOR_CANDLES
    top = 0.5 * D["high"]
    parts = [(CUBE, (0.0, 0.0, 0.0), (2 * D["half"], 2 * D["half"], D["high"]), 0.0, 0.0, STONE, 0.0), (CYLINDER, (0.0, 0.0, top + 0.012), (0.30, 0.30, 0.024), 0.0, 0.0, tone(IRON, 1.6), 0.0)]
    for u, v, long in ((-0.07, -0.02, 0.20), (0.06, 0.05, 0.14), (0.04, -0.08, 0.09)):
        parts.append((CYLINDER, (u, v, top + 0.024 + 0.5 * long), (0.055, 0.055, long), 0.0, 0.0, WAX, 0.0))
        if lit:
            parts.append((SPHERE, (u, v, top + 0.024 + long + 0.035), (0.03, 0.03, 0.07), 0.0, 0.0, FLAME, 1.0))
    return parts


def _lamp(floor, lit):
    """A lamp under glass on `floor` over the middle of the box: its iron foot, the globe round the flame, the lid with its ring."""
    parts = [(CYLINDER, (0.0, 0.0, floor + 0.03), (0.20, 0.20, 0.06), 0.0, 0.0, IRON, 0.0), (CYLINDER, (0.0, 0.0, floor + 0.19), (0.15, 0.15, 0.26), 0.0, 0.0, FLAME if lit else GLASS, 1.0 if lit else 0.0),
             (CYLINDER, (0.0, 0.0, floor + 0.34), (0.19, 0.19, 0.04), 0.0, 0.0, IRON, 0.0), (CYLINDER, (0.0, 0.0, floor + 0.385), (0.09, 0.09, 0.05), 0.0, 0.0, IRON, 0.0)]
    parts += [(CYLINDER, (0.085 * math.cos(a), 0.085 * math.sin(a), floor + 0.19), (0.014, 0.014, 0.28), 0.0, 0.0, IRON, 0.0) for a in (0.8, 2.4, 3.9, 5.5)]
    return parts


def _stopping(floor, high, side, parts):
    """The middle height, the half extents and the look of a block `high` on `floor` that stops a body as furniture does (spec.BLOCK): the box is what is solid, so it
    is taller than the block, and the parts, given from the middle of the block, go down in it."""
    down = 0.5 * (spec.BLOCK - high)
    return floor + 0.5 * spec.BLOCK, (side, side, 0.5 * spec.BLOCK), [(shape, (u, v, w - down), *rest) for shape, (u, v, w), *rest in parts]


def candles_thing():
    """The candles at both sides of the way into the porch, under the open sky, and the lamps under glass that wait beside the door: open, a lamp stands in the place of each dish."""
    D, h = spec.DOOR_CANDLES, spec.DOOR_CANDLES["high"]
    boxes = []
    for x, y in D["at"]:
        block = _candles(False)[:1]
        for state, moment, parts in ((0, "noon", _candles(False)), (0, "evening+festival", _candles(True)), (0, "B", _darker(_candles(False))),
                                     (1, "noon", block + _lamp(0.5 * h, False)), (1, "evening+festival", block + _lamp(0.5 * h, True)), (1, "B", _darker(block) + _lamp(0.5 * h, True))):
            z, half, look = _stopping(spec.CHURCH_Z, h, D["half"], parts)
            boxes.append((state, moment, "candles", (x, y, z), half, 0.0, look))
    for x, y in D["lamps"]:
        z, half, look = _stopping(spec.CHURCH_Z, 0.4, 0.1, _lamp(-0.2, False))
        boxes += [(0, moment, "candles", (x, y, z), half, 0.0, look) for moment in ("A", "B")]
    x, y = D["at"][0]
    return dict(name="door candles", verb="open", handle=(x, y, spec.CHURCH_Z + 1.0), item="", after="", text="", boxes=boxes)


def _open_lantern(lit):
    """A lantern without panes round the middle of its box: a dish, a candle, four thin bars, the lid that joins them and the ring it is carried by. Open at the sides, so the rain
    reaches the flame (tools/map/island/rules.py, a candle)."""
    D = spec.DOOR_LANTERN
    wide, foot, bar, r = D["wide"], -0.5 * D["tall"], 0.40 * D["wide"], 0.045                     # r: of the ring
    parts = [(CYLINDER, (0.0, 0.0, foot + 0.015), (wide, wide, 0.03), 0.0, 0.0, IRON, 0.0), (CYLINDER, (0.0, 0.0, foot + 0.085), (0.07, 0.07, 0.11), 0.0, 0.0, WAX, 0.0),
             (CYLINDER, (0.0, 0.0, foot + 0.275), (wide, wide, 0.02), 0.0, 0.0, IRON, 0.0), (CYLINDER, (0.0, 0.0, foot + 0.295), (0.5 * wide, 0.5 * wide, 0.025), 0.0, 0.0, IRON, 0.0)]
    parts += [(CYLINDER, (bar * math.cos(a), bar * math.sin(a), foot + 0.15), (0.014, 0.014, 0.25), 0.0, 0.0, IRON, 0.0) for a in (0.8, 2.4, 3.9, 5.5)]
    ring = [(0.0, r * math.sin(a), 0.5 * D["tall"] - r + r * math.cos(a)) for a in np.linspace(0.0, 2.0 * math.pi, 9)]
    parts += [stick(CYLINDER, p, q, 0.012, IRON) for p, q in zip(ring, ring[1:])]
    return parts + ([(SPHERE, (0.0, 0.0, foot + 0.175), (0.05, 0.05, 0.09), 0.0, 0.0, FLAME, 1.0)] if lit else [])


def lantern_place(mesh):
    """What of the lantern's two places is always there: the stone in the open, and over the door the hood, and under its end, beside the door, the hook. The hook is as high as she reaches
    (spec.DOOR_LANTERN), so it is on an arm from the wall with a strut under it: from the hood it was a rod of 1.3 m."""
    D, floor = spec.DOOR_LANTERN, spec.LIGHT["floor"]
    x, y = D["at"]
    with mesh.part("stone", False):
        mesh.cyl((x, y), D["r"], 0.92 * D["r"], floor - 0.02, floor + D["high"], STONE, n=12)
    with mesh.collider(), mesh.part("stone"):                                      # thinner than it looks (spec.DOOR_LANTERN), and as high as the lantern on it: she climbed onto its rim
        mesh.cyl((x, y), D["solid"] + 0.02, D["solid"] + 0.02, floor - 0.02, floor + D["high"] + D["tall"], STONE, n=8)
    slab, z = D["hood"], floor + D["hood_at"][1]
    hx, hy = spec.LIGHTHOUSE[0] + D["hood_at"][0], spec.LIGHTHOUSE[1]
    with mesh.part("stone"):
        mesh.box((hx, hy, z), tuple(2 * s for s in slab), 0.0, tone(STONE, 0.8))
    x0, x1, y0, y1, foot, head = hx - slab[0], hx + slab[0] + 0.04, hy - slab[1] - 0.04, hy + slab[1] + 0.04, z + slab[2], z + slab[2] + D["rise"]
    with mesh.part("roof", False):                                                 # a lean-to of copper on the slab, as the lantern's roof, with standing seams
        mesh.quad((x0, y0, head), (x1, y0, foot + 0.05), (x1, y1, foot + 0.05), (x0, y1, head), COPPER, 0, 0.7)
        mesh.quad((x1, y0, foot - 0.06), (x1, y1, foot - 0.06), (x1, y1, foot + 0.05), (x1, y0, foot + 0.05), tone(COPPER, 0.8), 0, 0.7)
        mesh.quad((x0, y0, foot - 0.06), (x1, y0, foot - 0.06), (x1, y0, foot + 0.05), (x0, y0, head), tone(COPPER, 0.8), 0, 0.7)
        mesh.quad((x1, y1, foot - 0.06), (x0, y1, foot - 0.06), (x0, y1, head), (x1, y1, foot + 0.05), tone(COPPER, 0.8), 0, 0.7)
        for k in range(7):
            y = y0 + (y1 - y0) * k / 6
            mesh.tube((x0, y, head + 0.01), (x1, y, foot + 0.06), 0.025, 0.025, tone(COPPER, 0.9), n=5)
    with mesh.part("stone", False):                                                # and two brackets of three stones, each shorter than the one over it
        for side in (-1, 1):
            for k, (far, low) in enumerate(((0.92, 0.17), (0.66, 0.17), (0.40, 0.17))):
                mesh.box((x0 + 0.5 * far, hy + 0.85 * side * slab[1], z - slab[2] - (k + 0.5) * low), (far, 0.20, low), 0.0, tone(STONE, 1.0 - 0.05 * k))
    u, v, up = D["hook"]
    back, r = u - 0.06, 0.011                                                      # the drop to the hook is nearer the wall than the ring
    wall, arm = spec.LIGHTHOUSE[0] + spec.LIGHT["r0"] - 0.40, up + D["arm"]        # wall: 0.1 in it, as beside the door it turns away
    line = [(wall, arm), (back, arm), (back, up + 0.03), (u - 0.04, up - 0.01), (u, up - 0.018), (u + 0.022, up - 0.008)]     # a short tip: a longer one came out of her fist
    with mesh.part("iron", False):
        for (a, za), (b, zb) in zip(line, line[1:]):
            mesh.tube((a, v, floor + za), (b, v, floor + zb), r, r, IRON, n=6)
        mesh.tube((wall, v, floor + up), (0.5 * (wall + back) + 0.1, v, floor + arm), 0.8 * r, 0.8 * r, IRON, n=6)


def lantern_thing():
    """The lantern alone, on its stone in the open; open, on the hook beside the lighthouse door. Its handle is where she stands to hang it. The box is thinner than the look: it is what stops the body."""
    D, floor = spec.DOOR_LANTERN, spec.LIGHT["floor"]
    half = (D["solid"], D["solid"], 0.5 * D["tall"])
    places = ((*D["at"], floor + D["high"] + half[2]), (*D["hook"][:2], floor + D["hook"][2] - half[2]))
    boxes = []
    for state, place in enumerate(places):
        for moment, lit in (("noon", False), ("evening+festival", True), ("B", state == 1)):
            shade = _darker if moment == "B" else list
            boxes.append((state, moment, "candles", place, half, 0.0, shade(_open_lantern(lit))))
    return dict(name="door lantern", verb="open", handle=(*D["stand"], floor + 1.2), item="", after="", text="", boxes=boxes)
