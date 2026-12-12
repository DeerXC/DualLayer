"""The palette of each moment (docs/DESIGN.md 6.10, step 2 of "From the root"): the light and the colours of what things are made of, chosen together from the
target key frame (build/art/concept/keyframe/, 2026-12-11), so that one moment has a few hues and one warm accent instead of unrelated local colours graded afterwards.

Two halves, both read by the exporter (tools/map/town):

- `LIGHT`: the colours of the light that the town file carries (src/scene/Town.h Light). The sun and the bounce are a key-frame colour seen on the reference wall, divided by
  that wall's colour (what is left is the light that turns the wall into the key frame's colour), then scaled to a brightness of its own: the palette sets the hue, the
  brightness stays where the tests of the look hold it (tests/test_style.cpp TestLook). The sky's two colours are drawn as they are, and they also light the shade (6.10 step
  3: the game takes a part of them, [lighting] sky_light_a/b), so the shade has no colour of its own here.
- `ALBEDO`: how a colour of a material is fitted to the moment, in OKLab (a space where equal steps look equal, so lightness, chroma and hue can be moved apart): its lightness
  is kept (value before colour, 6.9), its hue is pulled part of the way to the nearest hue of the moment, its chroma is capped (a role of `chroma_of` a little higher), and a dark is pulled to the moment's deep
  blue-violet so that nothing is black (6.10). What shines (lamp glass, lit windows) keeps its lightness and takes `ACCENT`, the one warm hue.
"""

# --- the light. Hexes are the key frame's colours (sampled 2026-12-11, build/art/concept/PROGRESS.md "Key frame"); a level is a linear luminance (0.2126 R + 0.7152 G + 0.0722 B).
REFERENCE_WALL = "#E6D2BE"     # the pale lime wash the key-frame colours are read on: the light of a moment is what turns this wall into them

LIGHT = {
    "A": dict(
        sun=("#EB88B4", 0.45),         # lit walls, pink-magenta under the low sun; dimmer than the sun before the palette (0.78), so a lit wall is a mid value as in the key frame
        bounce=("#794CA1", 0.038),     # the light the ground throws back up: the violet of the key frame's shade (the sun's pink read as maroon in the shade)
        sky_top="#8F69DA",             # the sky overhead (the zenith of the sky shader); with a part of the horizon it lights the shade, the key frame's violet #794CA1
        horizon="#DCA3A4",             # the brightest band of the sky, and the colour of the fog: the key frame's #FABFC0 at its hue, darker (lum 0.44), so that
                                       # after the grade's contrast the band is L* about 75 and not white (6.10 step 3, the value plan)
        fog=0.0080, mist=0.0120),      # densities per metre: the fog of distance, the mist low over the sea ([lighting] mist_from, mist_depth); thick, so that
                                       # what is far takes the bright horizon and the planes part by value (6.10 step 5; it was 0.0020, 0.0018)
    "B": dict(
        sun=("#9AA8CC", 0.95),         # the moon: lit walls silver-blue
        bounce=("#506294", 0.072),     # the wet stone throws back a little of the moon
        sky_top="#13325E",             # deep navy overhead
        horizon="#2A4170",             # the band above the sea and the fog: navy (the sky turns to sky_top low, [lighting] sky_band_b)
        fog=0.0100, mist=0.0160),      # (it was 0.0036, 0.0036); the mist of B is lit by the moon ([lighting] mist_light_b)
}

# --- the colours of materials. Hues in degrees of OKLab (atan2(b, a)); chroma in OKLab units (0 grey, about 0.3 the most a screen shows).
ALBEDO = {
    "A": dict(
        hues=(15.0, 60.0, 140.0, 300.0),   # rose (terracotta, salmon), peach and ochre, sage (shutters, leaves), violet (slate, far stone)
        pull=0.4,                          # how far a hue moves toward the nearest of them (0 kept, 1 snapped): the shutters stay green, a little nearer the family
        chroma=0.050,                      # the most chroma a material keeps: the light of the moment says the hue, not the paint
        chroma_of=dict(trim=0.080),        # a role allowed more: the trim (doors, shutters at the eye), the one contrast of hue on a building (6.12), about a tenth of it
        dark=(0.42, 283.0, 0.035)),        # under this lightness a colour is mixed toward this hue at this chroma, all the way at black: the deep blue-violet of #27254E, never a warm black
    "B": dict(
        hues=(75.0, 265.0),                # what is left of the warm washes after twelve winters, and the blue of the night
        pull=0.6,
        chroma=0.020,
        lightness=0.80,                    # B is weathered and damp: every lightness is this much of A's (the moon's own colour does the rest)
        dark=(0.40, 262.0, 0.030)),        # the navy of #1B273A
}

# the one warm accent of each moment: lamp glass, lit windows and the lamps' light (6.2: lamp glass is the warmest thing in any view)
ACCENT = {"A": "#FDCE7A", "B": "#F7B470"}

# --- the colours of the kinds of ground in A (DESIGN 7.13, land.GROUND kinds), each fitted to both moments as a material is (tools/map/town/materials.py fit) and
# written into the town file with the map of the kinds. grass_high is the grass high on the island (greyer, land.GREYER), scrub its patches (land.SCRUB).
# Their values step evenly, so that each reads apart in B without colour (DESIGN 2, principle 11): scrub, grass, earth, paving, from dark to light (luminance after the fit, A
# 0.32, 0.52, 0.61, 0.67; B 0.23, 0.38, 0.45, 0.50; the scrub a large step under the grass: a smaller one did not show under the light of either moment). The earth of the paths outside the town (chosen 2026-12-12) is of A's ochre hue.
GROUND = dict(
    grass="#84894A", grass_high="#87876A", scrub="#425A2A",
    rock="#9E8570", wall="#B0A38C", sand="#8C8075",
    earth="#B8976E", paving="#C2A885", stair="#D6C7AB", quay="#CCB899",
)
