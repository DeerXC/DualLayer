"""The door of the photo studio (docs/DESIGN.md 5.2, 8.11; spec.STUDIO): what a baked piece cannot be, because it changes.

The front, the windows and the dark room behind them are art/harbour/studio.py; the solid of the house (houses.house) is closed from wall to wall, so nobody walks in. The door is a
thing of the town file with no line of text, so no hand uses it: the finale swings it open with town::Things::Swing (src/scene/Things.h), the ending sets it open with Set, as the beats open the
tin box. Shut it is locked before the storm and forced open by the sea in the storm night; open it stands wide in every state.
What the sea left there in that night is a mark that stands only while the door has not been opened so (`after`): in the calm of the ending there is no mud and no shoe.
"""
import math

import numpy as np

from .. import lots, spec
from .blocks import tone
from .looks import CUBE, CYLINDER, SPHERE

S = spec.STUDIO
IRON = (0.20, 0.21, 0.23)
BLIND = (0.80, 0.75, 0.64)              # the blind behind the pane, drawn
MUD = (0.25, 0.20, 0.15)                 # wet mud
FILM, DRIED = (0.40, 0.35, 0.29), (0.47, 0.43, 0.38)      # silt dried thin on the stone, and the paler reach of the waves over it
# the bank of mud on the sill, from the hinge to the lock: u from the hole's west side, how far it comes out over the sill (v) and into the hall
SILL_MUD = ((0.03, -0.06, 0.10), (0.08, -0.13, 0.24), (0.14, -0.165, 0.37), (0.23, -0.18, 0.41), (0.31, -0.165, 0.38), (0.36, -0.12, 0.46), (0.42, -0.115, 0.61), (0.51, -0.15, 0.69), (0.60, -0.20, 0.66),
            (0.66, -0.205, 0.52), (0.71, -0.17, 0.48), (0.76, -0.10, 0.50), (0.83, -0.075, 0.42), (0.90, -0.08, 0.27), (0.97, -0.05, 0.12))
RAW = (0.74, 0.58, 0.38)                # the wood under the paint, where it broke
WATER = (0.15, 0.17, 0.17)
STORM_TONE = 0.72                       # what stands out in the storm night is painted darker, as the aerial is (parts/aerial.py pole)


def front():
    """(tangent, normal into the house, the front's middle) of the studio's front: the plan's of its house (lots.quay_frame)."""
    x0, x1 = next((r[0], r[1]) for r in lots.QUAY_ROW if r[5].get("tag") == S["tag"])
    return lots.quay_frame(0.5 * (x0 + x1))


def spot(u, v, z):
    """The island's (x, y, z) of a point of the studio: u along the front, v into the house, z over the quay."""
    t, n, c = front()
    p = c + u * t + v * n
    return float(p[0]), float(p[1]), spec.QUAY_Z + z


def turn():
    """The turn of the front about the vertical, radians."""
    t = front()[0]
    return math.atan2(t[1], t[0])


def in_darkroom(at):
    """The island's (x, y, z) of a point of the darkroom (spec.DARKROOM, the room's own metres)."""
    return spot(*(o + a for o, a in zip(spec.DARKROOM["origin"], at)))


def safelight():
    """The red lamp of the darkroom as the town file has a lamp, (x, y, z, range, colour, strength, flicker, the states it is dark in). WHY of the storm's state alone: in the
    evening the street lamps take all the places that the shader has (render/Lights.h kMaxLamps), and the finale draws the room in the calm night, which has that state."""
    L = spec.DARKROOM["lamp"]
    return (*in_darkroom(L["at"]), L["range"], L["colour"], L["strength"], 0.0, ("noon", "evening", "festival"))


def red_leaf(shade):
    """The parts of the leaf, its u from the middle with the hinge at -u, its outer side at -v, its z from its foot: under the lock two panels with a
    letter slot over them, over it a pane with its blind drawn and the knob."""
    D = S["door"]
    w, h, t = D["u"][1] - D["u"][0] - 0.03, D["h"] - 0.03, D["t"]
    red, dark = D["colour"], tone(D["colour"], 0.80)

    def box(u0, u1, z0, z1, thick, colour):
        return (CUBE, (0.5 * (u0 + u1), 0.0, 0.5 * (z0 + z1)), (u1 - u0, thick, z1 - z0), 0.0, 0.0, tone(colour, shade), 0.0)
    a, b, lock, top = -0.5 * w, 0.5 * w, D["lock"], h - 0.14
    # WHY slabs with the panels laid on them, 3 mm proud: stiles and rails round each panel are three parts more in every box, and a look has few places near the eye
    under = [box(a, b, 0.0, lock, t, red), box(a + 0.12, -0.05, 0.22, lock - 0.16, 1.12 * t, dark), box(0.05, b - 0.12, 0.22, lock - 0.16, 1.12 * t, dark), box(-0.14, 0.14, lock - 0.10, lock - 0.06, 1.12 * t, IRON)]
    over = [box(a, b, lock, h, t, red), box(a + 0.12, b - 0.12, lock, top, 1.12 * t, BLIND), box(-0.015, 0.015, lock, top, 1.3 * t, red), box(a + 0.12, b - 0.12, 1.55, 1.58, 1.3 * t, red),
            (CYLINDER, (b - 0.065, 0.0, lock + 0.06), (0.05, 0.05, t + 0.10), 0.0, 0.5 * math.pi, tone(IRON, 1.6 * shade), 0.0)]
    return (0.0, lock, under), (lock, h, over)


def forced(parts):
    """The parts of the leaf as the sea left it: the upper hinge torn out, so it leans on its lower free corner; the knob gone and the stile splintered round the lock; mud under the
    line of the water. Every part turns round that corner in the plane of the leaf: turned a quarter, a part tilts round its own u, the way through the leaf."""
    D = S["door"]
    w, lean = D["u"][1] - D["u"][0] - 0.03, math.radians(D["askew"])
    out = []
    for shape, (u, v, z), (su, sv, sz), yaw, tilt, colour, glow in parts:
        if shape == CYLINDER:
            continue
        if z + 0.5 * sz < S["mud"]:
            colour = tuple(0.45 * np.array(colour) + 0.55 * np.array(MUD))
        du, across = u - 0.5 * w, (sv, su, sz)
        out.append((shape, (0.5 * w + du * math.cos(lean) + z * math.sin(lean), v, z * math.cos(lean) - du * math.sin(lean)), across, 0.5 * math.pi, -lean, colour, glow))
    return out


def splinters(z):
    """Raw wood where the lock broke out of the stile: two points round height z of the leaf."""
    D = S["door"]
    edge = 0.5 * (D["u"][1] - D["u"][0] - 0.03) + z * math.sin(math.radians(D["askew"]))
    return [(CUBE, (edge - 0.03 + 0.012 * (k % 3), 0.0, z + dz), (1.25 * D["t"], 0.028, long), 0.5 * math.pi, turn_, RAW, 0.0)
            for k, (dz, long, turn_) in enumerate(((-0.10, 0.30, 0.12), (0.12, 0.28, -0.16)))]


def leaf_boxes(state, moment, degrees):
    """The leaf turned `degrees` into the house round its hinge, as two boxes of the thing, under and over the lock. WHY two: a box keeps its look farther the bigger it is
    (Things.h LookDistance), and the whole leaf as one was drawn part by part as far as the market, over the 512 parts near an eye."""
    D = S["door"]
    w, hinge = D["u"][1] - D["u"][0] - 0.03, D["u"][0] + 0.015
    a = math.radians(degrees)
    broken = (state, moment) == (0, "B")
    out = []
    for z0, z1, parts in red_leaf(STORM_TONE if moment == "B" else 1.0):
        mid = 0.5 * (z0 + z1)
        c = spot(hinge + 0.5 * w * math.cos(a), D["deep"] + 0.5 * w * math.sin(a), 0.03 + mid)
        if broken:
            parts = forced(parts) + (splinters(D["lock"]) if z0 > 0.0 else [])
        look = [(shape, (u, v, z - mid), *rest) for shape, (u, v, z), *rest in parts]
        out.append((state, moment, "studio leaf", c, (0.5 * w, 0.5 * D["t"], 0.5 * (z1 - z0)), turn() + a, look))
    return out


def mud_line(mesh):
    """What the water left on the stone, a mesh of the storm's state (town of_the_night): on the wall at both sides of the door a film of silt, flat, up to a line that rises and falls a
    little, a paler hand's breadth over it; on the sill one bank of mud with a broken edge. WHY a mesh and no look of the thing: the surge came in that night whoever opened the door, and
    a look has no shape with a broken edge and costs places near the eye."""
    D, z = S["door"], S["mud"]
    out = -0.029                                                                                   # before the face of the base course, with no edge of its own to cast a line
    with mesh.part("trim", False):
        for u0, u1, seed in ((-2.70, D["u"][0] - S["casing"], 5), (D["u"][1] + S["casing"], 2.70, 6)):
            us = np.linspace(u0, u1, 15)
            line = z - 0.04 + 0.022 * np.sin(1.9 * us + seed) + 0.010 * np.sin(6.1 * us + 2 * seed)
            for a, b, za, zb in zip(us, us[1:], line, line[1:]):
                mesh.quad(spot(a, out, 0.0), spot(b, out, 0.0), spot(b, out, zb), spot(a, out, za), FILM)
                mesh.quad(spot(a, out, za), spot(b, out, zb), spot(b, out, zb + 0.05), spot(a, out, za + 0.05), DRIED)
    with mesh.part("wood", False):                                                                 # mud keeps its brown as wood does; the stone's trim turns it to slate
        columns = [[spot(D["u"][0] + u, v, h) for v, h in ((front, 0.034), (front + 0.04, 0.045), (0.5 * (front + back), 0.060), (back - 0.03, 0.045), (back, 0.033))]
                   for u, front, back in SILL_MUD]
        for p, q in zip(columns, columns[1:]):
            for k in range(len(p) - 1):
                mesh.quad(p[k], q[k], q[k + 1], p[k + 1], tone(MUD, 1.5 if k in (0, 3) else 1.3))


def threshold():
    """What the sea carried to the door and left: water standing on the floor inside, weed, two planks, and one shoe on the paving. One box: far off each box is
    an object, whatever is in it."""
    D, H = S["door"], S["hall"]
    um, z = 0.5 * (D["u"][0] + D["u"][1]), 0.05
    look = [(CUBE, (0.5 * (H["u"][0] + H["u"][1]) - um, 0.5 * (0.30 + H["counter"][0]), 0.0), (H["u"][1] - H["u"][0] - 0.05, H["counter"][0] - 0.30, 0.012), 0.0, 0.0, WATER, 0.0)]
    for u, v, yaw, long in ((0.10, -0.30, 0.30, 0.90), (-0.10, 0.12, -0.65, 0.66)):                       # planks of a boat or a stall, one over the sill
        look.append((CUBE, (u, v, 0.0 if v < 0 else 0.05), (long, 0.13, 0.025), yaw, 0.0, (0.40, 0.33, 0.26), 0.0))
    for u, v, yaw in ((-0.34, -0.10, 0.5), (0.30, -0.08, 2.4)):      # ribbons of weed
        look.append((SPHERE, (u, v, 0.02), (0.30, 0.035, 0.018), yaw, 0.0, (0.14, 0.21, 0.13), 0.0))
    look += lost_shoe(0.02 - um, -0.92, 0.038 - z)
    return (0, "B", "mud", spot(um, 0.0, z), (0.45, 0.30, 0.02), turn(), look)


def lost_shoe(u, v, z):
    """One small shoe of a child as parts round (u, v, z), on its side of the quay as the water set it down: 16 cm, open at the top."""
    yellow, sole = (0.70, 0.55, 0.24), (0.76, 0.74, 0.68)
    look = [(SPHERE, (0.0, 0.0, -0.028), (0.170, 0.064, 0.018), 0.0, 0.0, sole, 0.0), (SPHERE, (0.040, 0.0, -0.012), (0.080, 0.060, 0.046), 0.0, 0.0, yellow, 0.0),
            (CUBE, (-0.026, 0.0, -0.004), (0.090, 0.058, 0.042), 0.0, 0.0, yellow, 0.0), (CUBE, (-0.022, 0.0, 0.012), (0.066, 0.042, 0.012), 0.0, 0.0, (0.22, 0.16, 0.12), 0.0)]
    c, d = math.cos(0.6), math.sin(0.6)
    return [(shape, (u + c * a - d * b, v + d * a + c * b, z + h), size, 0.6, tilt, colour, glow) for shape, (a, b, h), size, _yaw, tilt, colour, glow in look]


def door_things():
    """The door as a thing of the town file: state 0 locked (A) and forced by the sea (B), state 1 opened from inside, in both; and what the sea left before it (8.11 Restraint)."""
    D = S["door"]
    boxes = [b for how in ((0, "A", 0.0), (0, "B", D["forced"]), (1, "A", D["open"]), (1, "B", D["open"])) for b in leaf_boxes(*how)]
    left = threshold()
    return [dict(name="studio door", verb="open", handle=tuple(map(float, boxes[0][3])), boxes=boxes, item="", after="", text=""),
            dict(name="studio storm", verb="read", handle=left[3], boxes=[left], item="", after="!studio door", text="")]
