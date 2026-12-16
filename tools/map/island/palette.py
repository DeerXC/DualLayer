"""The palette of each moment (docs/DESIGN.md 6.2, 6.3): the light of the moment and the colours of what things are made of. The light gives the moment; the
buildings give the colour.

Two halves, both read by the exporter (tools/map/town):

- `LIGHT`: the colours of the light that the town file carries (src/scene/Town.h Light). The sun and the bounce are each given as the colour the reference wall takes
  under them, divided by that wall's colour (what is left is the light itself), then scaled to a brightness of its own: the palette sets the hue, the brightness
  stays where the tests of the look hold it (tests/test_style.cpp TestLook). The sky's two colours are drawn as they are, and the zenith also lights the shade
  (the game takes a part of it, [lighting] sky_light_a/b), so the shade has no colour of its own here.
- `ALBEDO`: how a colour of a material is fitted to the moment, in OKLab (a space where equal steps look equal, so lightness, chroma and hue can be moved apart): its lightness
  is kept and its hue is its own (6.2: each building one clear hue); only its chroma is capped (a role of `chroma_of` a little higher). What shines (lamp glass, lit
  windows) keeps its lightness and takes `ACCENT`, the one warm hue.
"""

# --- the light. A hex is the colour the reference wall takes under the light (those of B are the key frame's, sampled 2026-12-11); a level is a linear luminance
# (0.2126 R + 0.7152 G + 0.0722 B).
REFERENCE_WALL = "#E6D2BE"     # the pale lime wash the colours of the light are read on: the light of a moment is what turns this wall into them

LIGHT = {
    "A": dict(
        sun=("#F6C79F", 0.45),         # the gold-orange light of the sunset (6.2): alone on a neutral surface it is OKLab hue 65 at a chroma of 0.04 (at L 0.8); its
                                       # level is the one the tests hold. To tune by eye in Part C
        bounce=("#F6C79F", 0.038),     # the light the ground throws back up: the sun's own gold, at a level of its own (the shade stays violet: the zenith lights most of it)
        sky_top="#8F69DA",             # the sky overhead (the zenith of the sky shader), violet (6.2): with [lighting] sky_light_a it lights the shade
        horizon="#DCA3A4",             # the band of the sky over the horizon, and the colour of the fog
        fog=0.0023, mist=0.0023),      # densities per metre: the fog of distance, the mist low over the sea ([lighting] mist_from, mist_depth). Where the mist lies
                                       # (the harbour, where the game opens) the two make 0.0046, so the fog is half at ln 2 / 0.0046 = 150 m and the near and middle
                                       # ground are clear (6.3); over the mist the fog alone is half at 300 m. To tune by eye in Part C
    "B": dict(
        sun=("#9AA8CC", 0.95),         # the moon: lit walls silver-blue
        bounce=("#506294", 0.072),     # the wet stone throws back a little of the moon
        sky_top="#13325E",             # deep navy overhead
        horizon="#2A4170",             # the band above the sea and the fog: navy (the sky turns to sky_top low, [lighting] sky_band_b)
        fog=0.0023, mist=0.0023),      # as in A; the mist of B is lit by the moon ([lighting] mist_light_b)
}

# --- the colours of materials. Chroma in OKLab units (0 grey, about 0.3 the most a screen shows).
ALBEDO = {
    "A": dict(
        chroma=0.050,                      # the most chroma a material keeps (Part C sets the caps by role of 6.2)
        chroma_of=dict(trim=0.080)),       # a role allowed more: the trim (doors, shutters at the eye), the one contrast of hue on a building (6.12), about a tenth of it
    "B": dict(
        chroma=0.020,
        lightness=0.80),                   # B is weathered and damp: every lightness is this much of A's (the moon's own colour does the rest)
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
