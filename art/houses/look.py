"""The art of the plain houses (DESIGN 6.12, 7.12): the lot houses of the hall lane and the north lanes, the mule road's and the fill houses, each a
plain volume on the footprint, the eave and the roof of its building in the plan (plan.py, checked by test_art), drawn with the market's houses' parts
(art/harbour/planhouse.py) and the harbour's kit, so the whole town reads as one family.

Their look is a rule, not a hand list (they are many and plain; the hand goes to the rooms of the clues): the front's windows on a grid of bays, one bay
for the door at the pad, the back's windows on the upper floors, a window on each end deep enough for one; a wash and a contrast of hue for the doors
and shutters from the palette of 6.12 (a cool trim on a warm wall, a warm one on a cool), drawn by the house's seed.

tools/art/export.py imports this file and runs build_art() into an empty scene (`tools/harbour.ps1 -Area houses -Only halllane2 -Shots`).
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harbour"))                 # the kit, the house's parts and the roof's colours
sys.path.insert(0, HERE)                                                # first: this area's plan.py, not the harbour's
sys.path.append(os.path.join(HERE, "..", "..", "tools", "map"))         # island.spec (last: tools/map has a plan of its own)
import plan                 # noqa: E402
from planhouse import PlanHouse, build_house, dormer_places    # noqa: E402
from island import spec    # noqa: E402

# (wash, trim) of 6.12: warm limes with a cool trim, and two cool or pale ones with a warm trim
PALETTE = (((0.90, 0.80, 0.62), (0.50, 0.58, 0.68)), ((0.88, 0.70, 0.58), (0.50, 0.60, 0.50)), ((0.92, 0.84, 0.70), (0.42, 0.56, 0.58)),
           ((0.90, 0.76, 0.52), (0.46, 0.54, 0.64)), ((0.84, 0.82, 0.76), (0.62, 0.40, 0.30)), ((0.80, 0.84, 0.82), (0.64, 0.50, 0.32)),
           ((0.86, 0.72, 0.64), (0.44, 0.56, 0.50)))
BAY = 1.9                          # the least width of a bay of the front's grid


def openings(p, rng):
    """The openings of a plain house by the rule: (face, kind, u, level) as PlanHouse takes them."""
    w, d, n = p["w"], p["d"], p["storeys"]
    bays = max(1, int((w - 0.8) / BAY))
    us = [-w / 2 + (k + 0.5) * w / bays for k in range(bays)]
    door_u = us[rng.randrange(bays)]
    out = [("front", "door", door_u, 0)]
    for level in range(n):
        for u in us:
            if level == 0 and abs(u - door_u) < 0.5:
                continue
            out.append(("front", "window", u, level))
    for level in range(1, n):
        for k, u in enumerate(us):
            if bays < 3 or k % 2 == 0:
                out.append(("back", "window", u, level))
        if d >= 4.0:
            out.append(("end0", "window", 0.0, level))
            out.append(("end1", "window", 0.0, level))
    return out


def house(tag, p, k):
    """A plain house of the plan, its look drawn from its seed."""
    seed = 101 + 7 * k
    rng = random.Random(seed)
    wash, trim = PALETTE[rng.randrange(len(PALETTE))]
    ops = openings(p, rng)
    boxes = tuple(i for i, o in enumerate(ops) if o[0] == "front" and o[1] == "window" and o[3] >= 1 and rng.random() < 0.35)
    lamp = ("front", next(o[2] for o in ops if o[1] == "door") + 0.9, 0) if rng.random() < 0.4 else None
    h = PlanHouse(tag, p, wash, trim, seed, ops, boxes=boxes, lamp=lamp, tile=spec.PLAIN["roofs"][k % len(spec.PLAIN["roofs"])])   # by building, so neighbours
    h.dormers = dormer_places(h)                                                                                                      # in a row differ
    return h


HOUSES = [house(tag, plan.HOUSES[tag], k) for k, tag in enumerate(sorted(plan.HOUSES))]
PIECES = tuple(h.tag for h in HOUSES)


def build_art():
    """Every plain house, into the open scene; each object carries its house's tag as its piece."""
    import bpy

    def piece(name, build):
        before = set(bpy.data.objects)
        build()
        for ob in bpy.data.objects:
            if ob not in before:
                ob["piece"] = name
    for h in HOUSES:
        piece(h.tag, lambda h=h: build_house(h))
