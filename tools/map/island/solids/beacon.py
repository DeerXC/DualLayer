"""The outside of the lighthouse (DESIGN 7.13; spec.BEACON, spec.LANTERN): the court before its door, the stair on arches down round the west side to the landing and the
door of the oil store, the rock that bears its piers, the ring of small arches under the gallery and the lantern.

Everything is turned round the axis of the tower, so a point is (radius, degrees, height): degrees from the east, counter-clockwise, heights over the sea. The generator
(parts/beacon.py) emits these lines as solids; the art draws its stones on the same ones.
"""
import math

from .. import spec

B = spec.BEACON
S = B["stair"]
X, Y = spec.LIGHTHOUSE
FLOOR = spec.LIGHT["floor"]
LOW = FLOOR + S["low"]
END_WALL = S["end_wall"]        # metres: how thick the wall at the end of the landing is
STEP = 2.0                      # degrees: how fine a turned face is cut


def tower_at(r, deg, z):
    """The point of the island at a radius, an azimuth and a height."""
    a = math.radians(deg)
    return X + r * math.cos(a), Y + r * math.sin(a), z


def value_at(rows, deg, col=1):
    """The value of column `col` of a table of rows (degrees, value, ..) at `deg`, on the straight line between two rows; the first or the last value outside them."""
    if deg <= rows[0][0]:
        return rows[0][col]
    for p, q in zip(rows, rows[1:]):
        if deg <= q[0]:
            return p[col] + (q[col] - p[col]) * (deg - p[0]) / (q[0] - p[0])
    return rows[-1][col]


def cuts(a, b, extra=()):
    """The azimuths from a to b, every STEP degrees, with those of `extra` that lie between."""
    n = max(1, math.ceil((b - a) / STEP))
    return sorted({a + (b - a) * k / n for k in range(n + 1)} | {e for e in extra if a < e < b})


def line(deg):
    """The height of the walk at an azimuth: the slope of the flight, on which the body goes, or the landing."""
    return LOW - S["low"] * min(1.0, max(0.0, (deg - S["foot"]) / (S["top"] - S["foot"])))


def outer(deg):
    """The outer face of the stair and the landing at an azimuth: the end of the landing goes farther out."""
    return S["r"] + value_at(S["wide"], deg)


def parapet_tops(deg):
    """The parapet over the walk at an azimuth: (the head of its wall, the head of its coping), lower on the landing."""
    down = S["sill"] * min(1.0, max(0.0, (S["foot"] + 4.0 - deg) / 4.0))
    return S["parapet"][0] - down, S["parapet"][1] - down


def walk():
    """The line of the way (ways.py `beaconstair`): from the court down the flight and on to the end of the landing, a body's width before the wall there."""
    r = B["walk"][0]
    a, b = S["top"], S["end"] + 6.5
    n = math.ceil((a - b) / STEP)
    return [tower_at(r, a + (b - a) * k / n, 0.0)[:2] for k in range(n + 1)]


def level_part():
    """The landing along that line, (from, to) in metres."""
    r = B["walk"][0]
    return r * math.radians(S["top"] - S["foot"]), r * math.radians(S["top"] - S["end"])


def oil_treads():
    """The treads: (from, to in degrees, height). A tread lies half a riser over the slope at its lower edge and half a riser under it at its upper one, as the treads of the plan's stairs."""
    n = S["steps"]
    rise, turn = -S["low"] / n, (S["top"] - S["foot"]) / n
    return [(S["foot"] + turn * (k - 0.5), min(S["foot"] + turn * (k + 0.5), S["top"]), LOW + rise * k) for k in range(1, n + 1)]


def stair_arches():
    """The arches under the stair: (its middle in degrees, half its width in metres at the outer face, the height it springs from). The ring of its stones keeps `crown` under the walk:
    on the flight the walk is a slope, so the arch hangs lower by the length of that slope."""
    under, ring = B["crown"]
    slope = -S["low"] / (math.radians(S["top"] - S["foot"]) * S["r"])
    return [(a, w, line(a) - under - (w + ring + 0.24) * (math.hypot(1.0, slope) if a > S["foot"] else 1.0)) for a, w in B["arches"]]


def soffit(deg):
    """The height of the underside of an arch at an azimuth; None in a pier."""
    for a, w, spring in stair_arches():
        u = math.radians(deg - a) * S["r"]
        if abs(u) < w - 1e-6:
            return spring + math.sqrt(w * w - u * u)
    return None


def edges():
    """The azimuths where a pier ends and an arch begins."""
    return [a + s * math.degrees(w / S["r"]) for a, w, _ in stair_arches() for s in (-1, 1)]


def foot_steps(pier):
    """The stepped foot of a pier (a row of spec.BEACON `feet`), from the top down: (from, to in degrees, radius, bottom, top)."""
    a, b, z = pier
    F = B["foot"]
    out = []
    for k in range(F["steps"]):
        d = F["wider"] * (k + 1)
        turn = math.degrees(d / S["r"])
        top = FLOOR + z + F["high"] * (F["steps"] - k)
        out.append((a - turn, b + turn, S["r"] + d, top - F["high"], top))
    return out


def ring_of(pairs, inner):
    """The outline in plan of a sector: its outer edge by the rows (degrees, radius), back at the radius `inner`."""
    a, b = pairs[0][0], pairs[-1][0]
    turn = cuts(a, b, [p[0] for p in pairs])
    return [tower_at(value_at(pairs, d), d, 0.0)[:2] for d in turn] + [tower_at(inner, d, 0.0)[:2] for d in reversed(turn)]


def court_plan():
    """The outline of the level court, from the axis out (it holds the ground room of the tower too)."""
    return ring_of(B["court"], 0.0)


def stair_plan():
    """The outline of all that the stair takes in plan with its piers' feet and the rock's seat for them: no rock of the crag, stone or tuft stands in it."""
    a, b = S["end"] - 3.0, S["top"] + 3.0
    return ring_of(((a, S["r"] + 0.55), (b, S["r"] + 0.55)), 3.5)


def ground_top(deg):
    """The highest ground against the tower at an azimuth from the end of the court round the west to the head of the stair: the skirt where the stair is not, else the rock or the ledge under the stair."""
    d = deg if deg >= B["skirt"][0][0] else deg + 360.0
    return FLOOR + (value_at(B["skirt"], d) if d < S["end"] else value_at([(row[0], row[5]) for row in B["rock"]] + [(row[0], row[2]) for row in B["ledge"] if row[0] > B["rock"][-1][0]], d))
