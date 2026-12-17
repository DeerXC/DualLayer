"""The art of the summit (DESIGN 7.2, 8.11): the keeper's cottage, then the lighthouse, made in Blender over the plan's solids (island/solids), with the
harbour's kit and palette (art/harbour/kit.py), so the summit reads as one family with the quay and the market.

tools/art/export.py imports this file and runs build_art() into an empty scene; a piece is looked at in the game's own picture (`tools/harbour.ps1 -Area
summit -Only cottage -Shots`, docs/BUILD.md "Making a piece of the harbour").
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harbour"))                 # the kit
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, "..", "..", "tools", "map"))         # island.spec and island.solids (last: tools/map has a plan of its own)
import cottage              # noqa: E402
import lighthouse           # noqa: E402

PIECES = ("cottage", "lighthouse")


def build_art():
    """Every piece of the summit, into the open scene (tools/art/export.py calls this for the game); each object carries the name of its piece."""
    import bpy

    def piece(name, build):
        before = set(bpy.data.objects)
        build()
        for ob in bpy.data.objects:
            if ob not in before:
                ob["piece"] = name
    piece("cottage", cottage.build)
    piece("lighthouse", lighthouse.build)
