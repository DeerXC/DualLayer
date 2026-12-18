"""The art of the plain houses (DESIGN 6.12, 7.12): the lot houses of the hall lane and the north lanes, the mule road's and the fill houses, each a
plain volume on the footprint, the eave and the roof of its building in the plan (plan.py, checked by test_art), drawn with the market's houses' parts
(art/harbour/planhouse.py) and the harbour's kit, so the whole town reads as one family.

Their look is a rule, not a hand list (they are many and plain; the hand goes to the rooms of the clues): the front's and the back's windows on a grid of
bays on every floor, one bay of the front for the door at the pad, the ends' windows on a grid of their own; the wall's colour and the roof's by building
in turn (spec.PLAIN walls, roofs: neighbours differ), a clear colour for the doors and the shutters drawn by the house's seed, shutters on one house in three.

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
    ends = max(1, int((d - 0.8) / BAY))                                  # the ends on a grid of their own: no large blank wall (DESIGN 6.12)
    vs = [-d / 2 + (k + 0.5) * d / ends for k in range(ends)]
    for level in range(n):
        for u in us:
            out.append(("back", "window", u, level))
        for v in vs:
            out.append(("end0", "window", v, level))
            out.append(("end1", "window", v, level))
    return out


def house(tag, p, k):
    """A plain house of the plan, its look drawn from its seed."""
    seed = 101 + 7 * k
    rng = random.Random(seed)
    P = spec.PLAIN
    wash, trim = P["walls"][k % len(P["walls"])], P["trims"][rng.randrange(len(P["trims"]))]
    ops = openings(p, rng)
    boxes = tuple(i for i, o in enumerate(ops) if o[0] == "front" and o[1] == "window" and o[3] >= 1 and rng.random() < 0.35)
    lamp = ("front", next(o[2] for o in ops if o[1] == "door") + 0.9, 0) if rng.random() < 0.4 else None
    h = PlanHouse(tag, p, wash, trim, seed, ops, boxes=boxes, lamp=lamp, tile=P["roofs"][k % len(P["roofs"])], shutters=k % P["shutters"] == 0)
    h.dormers = dormer_places(h)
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
