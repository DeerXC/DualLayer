"""The palette of each moment (docs/DESIGN.md 6.2): the colours of what things are made of. The light of a moment is the game's (config/default.ini [light.*],
src/render/LightingSet.h); the light gives the moment, the buildings give the colour.

Read by the exporter (tools/map/town):

- `ALBEDO`: how a colour of a material is fitted to the moment, in OKLab (a space where equal steps look equal, so lightness, chroma and hue can be moved apart): its lightness
  is kept and its hue is its own (6.2: each building one clear hue); only its chroma is capped (a role of `chroma_of` a little higher; a role of `turn_of` has its hue turned). What shines (lamp glass, lit
  windows) keeps its lightness and takes `ACCENT`, the one warm hue.
"""

# --- the colours of materials. Chroma in OKLab units (0 grey, about 0.3 the most a screen shows).
ALBEDO = {
    "A": dict(
        cool=dict(role="plaster", hue=285.0, wide=90.0, keep=0.1),      # a plaster of this hue (degrees) keeps this part of its chroma, one `wide` degrees off all of it: the blue of
                                           # the shade and the grade push a pale lilac to a strong violet, the one loud wall of the harbour
        chroma=0.050,                      # the most chroma a material keeps (6.2; the roles below have caps of their own)
        chroma_of=dict(trim=0.080,         # roles allowed more: the trim (doors, shutters at the eye), the one contrast of hue on a building (6.12), about a tenth of it;
                       wood=0.065,         # planks, doors and crates: a warm brown in every light (6.2), so that the clear night's blue leaves them brown (6.11)
                       wood_in=0.088, limewash=0.075,      # indoors, in the shade of the room: the planks and furniture, and the wall, cloth and leather
                       roof=0.100,         # the roofs, dark and saturated (6.2: 0.06 to 0.10)
                       foliage=0.090, flower=0.150)),      # leaves, and petals: the only strong colour of the island (6.2)
    "B": dict(
        cool=dict(role="plaster", hue=285.0, wide=90.0, keep=0.1),
        chroma=0.020,
        chroma_of=dict(sculpted=0.006, wood=0.045, wood_in=0.060, limewash=0.035, foliage=0.036, flower=0.060),      # plants keep the ratio to the rest that they have in A; wood has more: the night's blue light on a brown leaves a grey of it, and of 0.045 a grey brown
        turn_of=dict(wood=20.0),           # degrees of hue toward yellow: the same light draws a brown toward red
        lightness=0.80,                    # B is weathered and damp: every lightness is this much of A's (the moon's own colour does the rest)
        wet_of=dict(sculpted=0.80)),       # and a role the rain soaks this much of that again: under the warm lamps the bare rock stood there pale and dry
}

# the one warm accent of each moment: lamp glass, lit windows and the lamps' light (6.2: lamp glass is the warmest thing in any view)
ACCENT = {"A": "#FDCE7A", "B": "#F7B470"}

# --- the colours of the kinds of ground in A (DESIGN 7.13, land.GROUND kinds), each fitted to both moments as a material is (tools/map/town/materials.py fit) and
# written into the town file with the map of the kinds. grass_high is the grass high on the island (greyer, land.GREYER), scrub its patches (land.SCRUB).
# Their values step evenly, so that each reads apart in B without colour (DESIGN 2, principle 11): scrub, grass, earth, paving, from dark to light (luminance after the fit, A
# 0.32, 0.52, 0.61, 0.67; B 0.23, 0.38, 0.45, 0.50; the scrub a large step under the grass: a smaller one did not show under the light of either moment). The earth of the paths outside the town (chosen 2026-12-12) is of A's ochre hue;
# its share of colour is half of what is meant to be seen, for the reason given for the lanes below.
GROUND = dict(
    grass="#84894A", grass_high="#87876A", scrub="#425A2A",
    rock="#A0937F", wall="#B0A38C", sand="#8C8075",
    earth="#988A77", paving="#C2A885", stair="#8F8A80", quay="#B8A485",
    lane="#8F8A80",
)
# The sand of the lanes and the courts is nearly grey here. The light of the noon multiplies red, green and blue by 2.3, 2.1 and 2.0 and the grade pushes the colour by 1.32, while
# red already reaches the shoulder: a sand of the ochre hue came out as orange as a roof, and a darker one more orange still. The ground beside the steps of a stair is the same
# sand (pale stone there was a blotch round their heads). In B, whose light has no such push, both keep the colour of a paving, a step lighter than the grass.
GROUND_B = dict(earth="#B8976E", lane="#C2A885", stair="#D6C7AB")
