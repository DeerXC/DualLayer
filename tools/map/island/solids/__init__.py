"""The solids of the hand-made buildings, written once (docs/ARCHITECTURE.md, Hand-made art): each building's module turns the plan's numbers (spec)
into blocks. The generator emits them as the building's colliders (parts/harbour.py and the like), and the building's look script in Blender draws its walls,
stones and timbers on the same blocks, so the art cannot drift from what the body walks on and no copy of the numbers is kept by hand.

A module here imports only spec and the standard library (Blender's Python has not the island's other modules, nor needs them).
"""
from collections import namedtuple

# An axis-aligned solid in the island's axes: its role (the material of the plan: plaster, stone, iron, wood, roof), what it is (for the art to find it),
# and its extent in x, y and z (metres; z over the sea).
Block = namedtuple("Block", "role what x0 x1 y0 y1 z0 z1")
