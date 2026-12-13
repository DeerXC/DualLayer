"""The art of the market (DESIGN 7.2, 6.12), the trial of the look made in Blender over the generator's plan: the houses of the market, each a plain
volume on the footprint, the eave and the roof of its building in the plan (plan.py holds the plan's numbers, checked against the plan by test_art).

tools/art/export.py imports this file and runs build_art() into an empty scene; a piece is looked at in the game's own picture (`tools/harbour.ps1 -Area
market -Only stall_w -Shots`, docs/BUILD.md "Making a piece of the harbour"). The parts and the palette are the harbour's kit (art/harbour/kit.py), so
the market reads as one family with the quay.

A house of the plan is built in the frame of its front: u along the front (its middle 0), v in from the face of the front wall, z metres over the sea.
Its four walls are faces, each with a frame of its own in which the kit's parts are drawn as on a front: `front`, `back`, `end0` (the end at u < 0) and
`end1`. What a house has on each face is chosen here (the look); where it stands, how tall it is and its roof are the plan's.
"""
import math
import os
import random
import sys

import numpy as np

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harbour"))                 # the kit and the roof's colours (office.py)
sys.path.insert(0, HERE)                                                # first: this area's plan.py, not the harbour's
sys.path.append(os.path.join(HERE, "..", "..", "tools", "map"))         # island.spec (last: tools/map has a plan of its own)
import kit                  # noqa: E402
import office               # noqa: E402
import plan                 # noqa: E402
import hall                 # noqa: E402
import ground               # noqa: E402
import props                # noqa: E402
import terrain              # noqa: E402
from island import spec     # noqa: E402

from planhouse import (DOOR_H, FRAME, JITTER, REVEAL, SILL, WIN, PlanHouse, bands, body, build_house, door,  # noqa: E402,F401
                        materials, opening_size, roof)


# the stall stair's west house (DESIGN 8.3): its front along the stair with the door at the pad, its south end on the square with the store of a stall
# keeper at the foot, at its east corner (west of it the ground rises toward the hall lane); a warm rose lime, the doors and shutters a sage across from it, about 0.2 under it in value
STALL_W = PlanHouse("stall_w", plan.HOUSES["stall_w"], (0.88, 0.70, 0.58), (0.50, 0.60, 0.50), 53,
                    [("front", "door", 1.0, 0), ("front", "window", -1.6, 0), ("front", "window", -1.6, 1), ("front", "window", 1.0, 1),
                     ("end0", "store", 0.85, "square"), ("end0", "window", 0.0, 0), ("end0", "window", 0.0, 1),
                     ("end1", "window", 0.0, 1), ("back", "window", -1.4, 1), ("back", "window", 1.4, 1)],
                    boxes=(1,), lamp=("end0", -0.2, "square"))
# the stall stair's east house: its front along the stair (west), the door at the pad; its south end toward the square, its back on the orchard; a pale
# ochre lime, the doors and shutters a cool grey blue (6.12: a cool trim on a warm wall)
STALL_E = PlanHouse("stall_e", plan.HOUSES["stall_e"], (0.92, 0.82, 0.62), (0.50, 0.58, 0.68), 59,
                    [("front", "door", -1.0, 0), ("front", "window", 1.6, 0), ("front", "window", 1.6, 1), ("front", "window", -1.0, 1),
                     ("end1", "window", 0.0, 0), ("end1", "window", 0.0, 1), ("end0", "window", 0.0, 1),
                     ("back", "window", -1.4, 1), ("back", "window", 1.4, 1)],
                    boxes=(2,))
# the fallen house of the market in A (DESIGN 7.12): a narrow house of two floors across the way that its rubble makes in B, its door on the south end
# toward the square; a warm sand lime, a rust trim (the warm one of the row, on a sand wall a step from the stall houses)
FALLEN_A = PlanHouse("fallen", plan.FALLEN, (0.90, 0.78, 0.60), (0.62, 0.40, 0.30), 61,
                     [("end1", "door", 0.0, 0), ("front", "window", -0.9, 0), ("front", "window", 0.9, 1), ("end1", "window", 0.0, 1),
                      ("back", "window", 0.0, 1), ("end0", "window", 0.0, 1)],
                     boxes=(1,), moments=("A",))
HOUSES = [STALL_W, STALL_E]




def build_fallen_b():
    """The fallen house in B (DESIGN 7.12): it slid down the slope; the stumps of its side walls line the way, each where the plan's solid stands
    (edges.fallen_house), its top broken in steps, and its rubble lies on the way, low, stones of its wall, shards of its roof. Nothing of timber is left
    (DESIGN 3.9, Rot)."""
    F, f = plan.FALLEN, spec.FALLEN_HOUSE
    h = FALLEN_A
    Mm = materials(h, "B")
    b = kit.Builder(h.frame)
    L, mid = F["w"], F["d"] / 2
    rng = random.Random(67)
    for sg in (-1, 1):                                                   # sg +1: the west side (the front, v < mid)
        v = mid - sg * (F["way_w"] / 2 + f["stump"])
        for k in range(4):
            u = L / 2 - (k + 0.5) * L / 4                                 # the way runs to -u (north): its stumps from the south end
            zz = F["stumps"][k]
            top = zz + f["stumps"][(k + (sg > 0)) % 2]
            a, c = u - (L / 4 - 0.2) / 2, u + (L / 4 - 0.2) / 2
            b.box(Mm["wash"], a, c, v - f["stump"] / 2, v + f["stump"] / 2, zz - 0.6, top - 0.25)
            cut = rng.uniform(0.25, 0.55)                                 # the broken top: two courses stepping down
            b.box(Mm["stone"], a, a + (c - a) * cut, v - f["stump"] / 2, v + f["stump"] / 2, top - 0.25, top)
            b.box(Mm["stone"], a + (c - a) * cut, c, v - f["stump"] / 2 + 0.03, v + f["stump"] / 2 - 0.03, top - 0.25, top - 0.12)
    for _ in range(46):                                                   # the rubble on the way, low enough to walk over as drawn
        u = rng.uniform(-L / 2, L / 2)
        v = mid + rng.uniform(-F["way_w"] / 2, F["way_w"] / 2)
        z = np.interp(L / 2 - u, (0.0, L), (F["stumps"][0], F["stumps"][-1]))
        s = rng.uniform(0.12, 0.28)
        mat = Mm["roof"] if rng.random() < 0.3 else (Mm["stone"] if rng.random() < 0.5 else Mm["wash"])
        b.cube(mat, Matrix.Translation((u, v, z + s * 0.2)) @ Matrix.Rotation(rng.uniform(0, math.pi), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, "X"),
               (s, s * rng.uniform(0.6, 1.0), s * 0.45))
    b.objects("fallen_B", moment="B")


PIECES = tuple(house.tag for house in HOUSES) + ("hall", "fallen", "square", "orchard", "stalls", "grass", "ground", "rock")


def build_art():
    """Every piece of the market, into the open scene (tools/art/export.py calls this for the game); each object carries the name of its piece."""
    import bpy

    def piece(name, build):
        before = set(bpy.data.objects)
        build()
        for ob in bpy.data.objects:
            if ob not in before:
                ob["piece"] = name
    for house in HOUSES:
        piece(house.tag, lambda house=house: build_house(house))
    piece("hall", hall.build)
    piece("fallen", lambda: (build_house(FALLEN_A), build_fallen_b()))
    piece("square", ground.build_square)
    piece("orchard", ground.build_orchard)
    piece("stalls", props.build_stalls)
    piece("grass", props.build_grass)
    piece("ground", terrain.build_ground)
    piece("rock", terrain.build_rock)
