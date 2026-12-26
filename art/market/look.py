"""The art of the market (DESIGN 7.2, 6.12): the market hall, the house across the closed path, the things of the square and the orchard, and the ground and the rock of the area.
The houses beside the stall stair belong to the east court (art/courts).

tools/art/export.py imports this file and runs build_art() into an empty scene; a piece is looked at in the game's own picture (`tools/harbour.ps1 -Area
market -Only hall -Shots`, docs/BUILD.md "Making a piece of the harbour"). The parts and the palette are the harbour's kit (art/harbour/kit.py), so
the market reads as one family with the quay.

A house of the plan is built in the frame of its front: u along the front (its middle 0), v in from the face of the front wall, z metres over the sea.
Its four walls are faces, each with a frame of its own in which the kit's parts are drawn as on a front: `front`, `back`, `end0` (the end at u < 0) and
`end1`. What a house has on each face is chosen here (the look); where it stands, how tall it is and its roof are the plan's.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harbour"))                 # the kit and the roof's colours (kit.py)
sys.path.insert(0, HERE)                                                # first: this area's plan.py, not the harbour's
sys.path.append(os.path.join(HERE, "..", "..", "tools", "map"))         # island.spec (last: tools/map has a plan of its own)
import plan                 # noqa: E402
import hall                 # noqa: E402
import ground               # noqa: E402
import terrain              # noqa: E402

from planhouse import (DOOR_H, FRAME, JITTER, REVEAL, SILL, WIN, PlanHouse, bands, body, build_house, door,  # noqa: E402,F401
                        opening_size, roof)


# the fallen house of the market (DESIGN 7.12), still standing: a narrow house of two floors across the way, its door on the south end
# toward the square; a warm sand lime, a rust trim (the warm one of the row, on a sand wall)
FALLEN_A = PlanHouse("fallen", plan.FALLEN, (0.90, 0.78, 0.60), (0.62, 0.40, 0.30), 61,
                     [("end1", "door", 0.0, 0), ("front", "window", -0.9, 0), ("front", "window", 0.9, 1), ("end1", "window", 0.0, 1),
                      ("back", "window", 0.0, 1), ("end0", "window", 0.0, 1)],
                     boxes=(1,))

PIECES = ("hall", "fallen", "square", "orchard", "ground", "rock")


def build_art():
    """Every piece of the market, into the open scene (tools/art/export.py calls this for the game); each object carries the name of its piece."""
    import bpy

    def piece(name, build):
        before = set(bpy.data.objects)
        build()
        for ob in bpy.data.objects:
            if ob not in before:
                ob["piece"] = name
    piece("hall", hall.build)
    piece("fallen", lambda: build_house(FALLEN_A))
    piece("square", ground.build_square)
    piece("orchard", ground.build_orchard)
    piece("ground", terrain.build_ground)
    piece("rock", terrain.build_rock)
