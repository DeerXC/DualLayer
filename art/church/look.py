"""The art of the church square (DESIGN 7.2, 8.4): the church and its porch, then the bell tower and the crypt, made in Blender over the plan's
solids (island/solids/church.py), with the harbour's kit and palette (art/harbour/kit.py).

tools/art/export.py imports this file and runs build_art() into an empty scene; a piece is looked at in the game's own picture (`tools/harbour.ps1 -Area
church -Only church -Shots`, docs/BUILD.md "Making a piece of the harbour").
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harbour"))                 # the kit
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, "..", "..", "tools", "map"))         # island.spec and island.solids (last: tools/map has a plan of its own)
import nave                 # noqa: E402
import tower                # noqa: E402
import under                # noqa: E402

PIECES = ("church", "porch", "tower", "belfry", "crypt", "cellar")


def build_art():
    """Every piece of the church square, into the open scene (tools/art/export.py calls this for the game); each object carries its piece's name."""
    import bpy

    def piece(name, build):
        before = set(bpy.data.objects)
        build()
        for ob in bpy.data.objects:
            if ob not in before:
                ob["piece"] = name
    piece("church", nave.build_church)
    piece("porch", nave.build_porch)
    piece("tower", tower.build_tower)
    piece("belfry", tower.build_belfry)
    piece("crypt", under.build_crypt)
    piece("cellar", under.build_cellar)
