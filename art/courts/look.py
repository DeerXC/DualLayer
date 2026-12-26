"""The art of the houses of the five courts (DESIGN 7.2), a piece for each house and a module for each court:

    east_c.py    sayo and ana on the east court, stall_w and stall_e to each side of the stall stair
    west.py      aji and buri
    mule.py      iwa and masu
    north.py     tobi and hamo on the north-west court, shira on the north-east

Each module has one function, build_house(tag, frame), which draws the house `tag` into the open scene; `frame` is its row of plan.py. All draw with parts.py, and with the
harbour's kit where that has the part. The solids (what stops the body and the camera), the eave and the kind of roof of a house are data: its row in
tools/map/island/directions.py.

Materials. The game paints a surface by the start of its material's name (tools/map/town/art.py ROLE_OF); a name with an unknown start is refused.
    wash, base                      plaster: the sweeps of a wide brush
    tile, roof                      roof: courses of tiles, drawn by the shader on every slope that is neither level nor upright; pot: the same clay
    stone, step, rubble, terrace    stone: speckled
    door, boards, timber, bench, trunk, crate       wood: bands along the longest side of the board
    trim, casing, paint, shutter    enamel on wood: shutters, frames, rails
    iron                            iron, a little rusty
    glass                           a window: lit or mirroring the sky; lamp_glass shines
    awning, cloth, rope             cloth, without a pattern; leaf, geranium: plants, without a pattern
Not for a house: ground and rock (the terrain's roles). House.M holds the usual ones (parts.py House); House.material(name, colour) makes another. Large faces take the
occlusion map when their name starts as in kit.MAPPED (wash, base, roof_under, step, door, store_door, rubble, terrace, boards). A colour is sRGB, one for a
material; the game fits it to each moment, so chroma over that of spec.PLAIN is cut down.

tools/art/export.py imports this file and runs build_art() into an empty scene.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harbour"))                 # the kit and the parts of a plain house (kit.py, planhouse.py)
sys.path.insert(0, HERE)                                                # first: this area's plan.py and parts.py, not the harbour's
sys.path.append(os.path.join(HERE, "..", "..", "tools", "map"))         # island.spec (last: tools/map has a plan of its own)
import plan                 # noqa: E402

PIECES = tuple(plan.FRAMES)


def build_art():
    """The houses of the courts, into the open scene; each object carries its house's tag as its piece."""
    import bpy
    import east_c
    import mule
    import north
    import west
    module = {tag: m for m, tags in ((east_c, ("sayo", "ana", "stall_w", "stall_e")), (west, ("aji", "buri")), (mule, ("iwa", "masu")), (north, ("tobi", "hamo", "shira")))
              for tag in tags}
    for tag, frame in plan.houses().items():
        before = set(bpy.data.objects)
        module[tag].build_house(tag, frame)
        for ob in bpy.data.objects:
            if ob not in before:
                ob["piece"] = tag
