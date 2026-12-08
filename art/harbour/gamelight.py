"""The light of the game in Blender, so that a look test shows the colours the game will show (docs/ARCHITECTURE.md, Hand-made art).

Every material ends in the group `GameLight`, which does what the town's pixel shader does in A (shaders/lighting.hlsli StyleShade and StyleGrade, with the numbers of
src/app/Gpu.cpp, src/render/LightingSettings.h and tools/map/dlt.py LIGHT):

    lit     = the sun in three tones of the cosine to it (none below 0.14, 0.46 from 0.14, all from 0.52), times its shadow
    sky     = the shade of A over a warm bounce from the ground, by how much the face looks up, times ambient_a
    colour  = albedo * sky * (toward the cool colour where the sun does not reach) * occlusion + albedo * the sun's colour * lit
              + the sun's colour * the rim of an edge seen edge-on
    fog     = the haze of A and the mist over the sea, by the distance, toward the horizon's colour and the glow round the sun
    then the grade of A: the contrast round middle grey, the darks toward blue and the lights toward warm, the saturation pushed,
    and the soft shoulder over the knee.

The sun lamp is white and of a strength that makes a white diffuse face square to it read 1 (CALIBRATION, measured in Eevee), so that the colour of the
diffuse surface is the cosine times the shadow; the world lights nothing but the camera's view of the sky. What the game also does and this does not: the painted
blotches of the stone, the clouds' shadows, the light shafts, the far haze's hue, the vignette, the pull of a very bright light to grey, the lamps. The
mist is taken at the point and at the eye, where the game takes three points between them. The ink line is Freestyle on silhouettes and creases.
"""
import math

import bpy
from mathutils import Vector


def lin(c):
    """sRGB (3) to linear, as batch_detail::SrgbToLinear (values over 1 follow the same curve)."""
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


SUN_ELEVATION = 14.0                                # tools/map/dlt.py A_SUN_ELEVATION, A_SUN_FROM: south-west and low
SUN_FROM = (-0.770, -0.638)                         # (x, z) of the game: (x, y) of the island
SUN = lin((1.06, 0.86, 0.64))                       # LIGHT["A"] colour; [lighting] sun_a = 1
AMBIENT = 0.85                                      # [lighting] ambient_a
SKY_UP = tuple(c * AMBIENT for c in lin((0.36, 0.27, 0.52)))         # LIGHT["A"] shade
SKY_DOWN = tuple(c * AMBIENT for c in lin((0.29, 0.22, 0.18)))       # Gpu.cpp warmBounce
COOL, COOL_AMOUNT = (0.72, 0.95, 1.50), 0.75        # StyleLookOf(0).cool, [lighting] cool
CONTRAST = 1.14                                     # StyleLookOf(0).contrast at [style] contrast 1
SATURATION = 1.0 + (1.12 - 1.0) * 1.2               # StyleLookOf(0).saturation at [style] saturation 1.2
LOW, LOW_AMOUNT = (0.88, 0.97, 1.28), 0.80          # the darks of the grade
HIGH, HIGH_AMOUNT = (1.06, 1.00, 0.90), 0.45        # the lights of the grade
ZENITH, HORIZON = lin((0.38, 0.54, 0.86)), lin((1.00, 0.74, 0.56))   # the sky of A behind the town (Gpu.cpp aZenith, LIGHT["A"] horizon)
INK = (0.10, 0.07, 0.06)                            # the warm brown-black ink of A (tests/test_style: dark, red over blue)
RIM = 0.28                                          # [lighting] rim; what keeps its own colour has all of it (the town does)
FOG = 0.0020                                        # LIGHT["A"] fog: per metre
MIST, MIST_BASE = 0.0018, -0.2 + 2.0                # Gpu.cpp mistDensity of A, mistBase = the sea (town/__init__.py) + 2 m; the mist thins over 19 m
SUN_SCATTER = 0.5                                   # [lighting] sun_scatter: the fog glows toward the sun
KNEE = 0.78                                         # [lighting] knee of the soft shoulder
CALIBRATION = 0.2544                                # what a white diffuse face square to a sun of strength 1 reads in Eevee 5.3
STEP_EDGE = 0.03                                    # the soft edge of a step of the sun, in cosine (the game takes it from the pixel's slope)


class Nodes:
    """Short hands for building a node tree."""

    def __init__(self, tree):
        self.t = tree

    def new(self, kind, **inputs):
        n = self.t.nodes.new(kind)
        for k, v in inputs.items():
            self.set(n.inputs[k], v)
        return n

    def set(self, socket, v):
        if hasattr(v, "is_output") or hasattr(v, "links"):
            self.t.links.new(v, socket)
        else:
            socket.default_value = v

    def math(self, op, *operands):
        """A math node of one to three operands (MULTIPLY_ADD takes three)."""
        n = self.t.nodes.new("ShaderNodeMath"); n.operation = op
        for k, v in enumerate(operands):
            self.set(n.inputs[k], v)
        return n.outputs[0]

    def vmath(self, op, a, b=(0.0, 0.0, 0.0)):
        n = self.t.nodes.new("ShaderNodeVectorMath"); n.operation = op
        self.set(n.inputs[0], a); self.set(n.inputs[1], b)
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def scale(self, v, s):
        n = self.t.nodes.new("ShaderNodeVectorMath"); n.operation = "SCALE"
        self.set(n.inputs[0], v); self.set(n.inputs["Scale"], s)
        return n.outputs["Vector"]

    def mix(self, f, a, b):
        n = self.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
        self.set(n.inputs[0], f); self.set(n.inputs[6], (*a, 1.0) if isinstance(a, tuple) else a); self.set(n.inputs[7], (*b, 1.0) if isinstance(b, tuple) else b)
        return n.outputs[2]

    def smooth(self, x, lo, hi):
        n = self.t.nodes.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"
        self.set(n.inputs["Value"], x); n.inputs["From Min"].default_value = lo; n.inputs["From Max"].default_value = hi
        return n.outputs["Result"]

    def per_channel(self, op, c, b):
        sep = self.new("ShaderNodeSeparateColor"); self.set(sep.inputs[0], c)
        comb = self.new("ShaderNodeCombineColor")
        for k in range(3):
            self.set(comb.inputs[k], self.math(op, sep.outputs[k], b))
        return comb.outputs[0]


def to_sun():
    """The unit vector toward the sun of A in the island's axes."""
    e = math.radians(SUN_ELEVATION)
    h = math.hypot(*SUN_FROM)
    return (SUN_FROM[0] / h * math.cos(e), SUN_FROM[1] / h * math.cos(e), math.sin(e))


def game_light_group():
    """The node group GameLight: Albedo (linear colour), Occlusion (0 .. 1) -> Shader (an emission of the colour the game shows)."""
    if "GameLight" in bpy.data.node_groups:
        return bpy.data.node_groups["GameLight"]
    g = bpy.data.node_groups.new("GameLight", "ShaderNodeTree")
    g.interface.new_socket("Albedo", in_out="INPUT", socket_type="NodeSocketColor")
    occ = g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat"); occ.default_value = 1.0
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    N = Nodes(g)
    gin = N.new("NodeGroupInput"); gout = N.new("NodeGroupOutput")
    albedo, occlusion = gin.outputs["Albedo"], gin.outputs["Occlusion"]
    # the sun: the cosine times the shadow, read from a white diffuse face, then in three tones
    s2r = N.new("ShaderNodeShaderToRGB", Shader=N.new("ShaderNodeBsdfDiffuse", Color=(1, 1, 1, 1)).outputs[0])
    x = N.new("ShaderNodeSeparateColor", Color=s2r.outputs["Color"]).outputs[0]
    lit = N.math("ADD", N.math("MULTIPLY", N.smooth(x, 0.14 - STEP_EDGE / 2, 0.14 + STEP_EDGE / 2), 0.46),
                 N.math("MULTIPLY", N.smooth(x, 0.52 - STEP_EDGE / 2, 0.52 + STEP_EDGE / 2), 0.54))
    # the sky light by how much the face looks up, cooler where the sun does not reach
    up = N.new("ShaderNodeSeparateXYZ", Vector=N.new("ShaderNodeNewGeometry").outputs["Normal"]).outputs["Z"]
    sky = N.mix(N.math("MULTIPLY_ADD", up, 0.5, 0.5), SKY_DOWN, SKY_UP)
    sky = N.vmath("MULTIPLY", sky, N.mix(N.math("MULTIPLY", N.math("SUBTRACT", 1.0, lit), COOL_AMOUNT), (1.0, 1.0, 1.0), COOL))
    ambient = N.scale(N.vmath("MULTIPLY", albedo, sky), occlusion)
    sun = N.scale(N.vmath("MULTIPLY", albedo, SUN), lit)
    c = N.vmath("ADD", ambient, sun)
    # the rim: an edge seen edge-on, more where the light falls on it, none on a floor (lighting.hlsli RimTerm)
    geo = N.new("ShaderNodeNewGeometry")
    n, to_eye = geo.outputs["Normal"], geo.outputs["Incoming"]
    edge = N.math("POWER", N.math("SUBTRACT", 1.0, N.math("MAXIMUM", N.vmath("DOT_PRODUCT", n, to_eye), 0.0)), 3.0)
    toward = N.math("MULTIPLY_ADD", N.math("MAXIMUM", N.vmath("DOT_PRODUCT", n, to_sun()), 0.0), 0.7, 0.3)
    not_floor = N.math("SUBTRACT", 1.0, N.math("MINIMUM", N.math("MULTIPLY", N.math("ABSOLUTE", up), 1.25), 1.0))
    rim = N.math("MULTIPLY", N.math("MULTIPLY", N.math("MULTIPLY", edge, toward), not_floor), N.math("MULTIPLY_ADD", lit, 0.6, 0.4))
    c = N.vmath("ADD", c, N.scale(SUN, N.math("MULTIPLY", rim, RIM)))
    # the fog: the haze and the mist by the distance, toward the horizon and the glow round the sun (models.hlsl SceneFog)
    metres = N.new("ShaderNodeCameraData").outputs["View Distance"]
    z = N.new("ShaderNodeSeparateXYZ", Vector=geo.outputs["Position"]).outputs["Z"]
    low = N.math("MULTIPLY_ADD", N.math("SUBTRACT", 1.0, N.smooth(z, MIST_BASE, MIST_BASE + 19.0)), 0.5, 0.5)
    density = N.math("MULTIPLY_ADD", low, MIST, FOG)
    fog = N.math("SUBTRACT", 1.0, N.math("EXPONENT", N.math("MULTIPLY", N.math("MULTIPLY", metres, density), -1.0)))
    toward_sun = N.math("MAXIMUM", N.vmath("DOT_PRODUCT", N.scale(to_eye, -1.0), to_sun()), 0.0)
    haze = N.vmath("ADD", HORIZON, N.scale(SUN, N.math("MULTIPLY", N.math("POWER", toward_sun, 6.0), SUN_SCATTER)))
    c = N.mix(fog, c, haze)
    # the grade of A
    c = N.per_channel("MULTIPLY", N.per_channel("POWER", N.per_channel("DIVIDE", c, 0.18), CONTRAST), 0.18)
    grey = (0.2126, 0.7152, 0.0722)
    lum = N.vmath("DOT_PRODUCT", c, grey)
    low_w = N.math("MULTIPLY", N.math("SUBTRACT", 1.0, N.smooth(lum, 0.0, 0.30)), LOW_AMOUNT)
    c = N.vmath("MULTIPLY", c, N.mix(low_w, (1.0, 1.0, 1.0), LOW))
    high_w = N.math("MULTIPLY", N.smooth(lum, 0.30, 1.1), HIGH_AMOUNT)
    c = N.vmath("MULTIPLY", c, N.mix(high_w, (1.0, 1.0, 1.0), HIGH))
    after = N.vmath("DOT_PRODUCT", c, grey)
    after3 = N.new("ShaderNodeCombineXYZ")
    for k in range(3):
        N.set(after3.inputs[k], after)
    c = N.vmath("ADD", after3.outputs[0], N.scale(N.vmath("SUBTRACT", c, after3.outputs[0]), SATURATION))
    # the soft shoulder: a colour whose brightest channel is over the knee is bent toward 1, its hue kept (lighting.hlsli SoftShoulder)
    sep = N.new("ShaderNodeSeparateXYZ", Vector=c)
    peak = N.math("MAXIMUM", N.math("MAXIMUM", sep.outputs[0], sep.outputs[1]), sep.outputs[2])
    over = N.math("MAXIMUM", N.math("SUBTRACT", peak, KNEE), 0.0)
    bent = N.math("ADD", KNEE, N.math("MULTIPLY", 1.0 - KNEE, N.math("DIVIDE", over, N.math("ADD", over, 1.0 - KNEE))))
    kept = N.math("ADD", N.math("MINIMUM", peak, KNEE), N.math("SUBTRACT", bent, KNEE))             # the peak itself under the knee, bent over it
    c = N.scale(c, N.math("DIVIDE", kept, N.math("MAXIMUM", peak, 1e-4)))
    em = N.new("ShaderNodeEmission", Color=c, Strength=1.0)
    N.set(gout.inputs["Shader"], em.outputs[0])
    return g


def finish(material, albedo_socket, occlusion=True):
    """Ends a material in GameLight: `albedo_socket` (a colour output of its tree), with the screen-space occlusion of Eevee standing for the occlusion that the
    pipeline bakes into the colour attribute."""
    nt = material.node_tree
    N = Nodes(nt)
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    grp = N.new("ShaderNodeGroup"); grp.node_tree = game_light_group()
    N.set(grp.inputs["Albedo"], albedo_socket)
    if occlusion:
        ao = N.new("ShaderNodeAmbientOcclusion", Distance=0.8)
        N.set(grp.inputs["Occlusion"], N.math("MULTIPLY_ADD", ao.outputs["AO"], 0.75, 0.25))
    N.set(nt.nodes["Material Output"].inputs["Surface"], grp.outputs["Shader"])


def scene(sc):
    """The sun, the sky behind the town, the ink and the colour management of a look test."""
    for name in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = name
            break
        except TypeError:
            continue
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 1.0 / CALIBRATION; sun.data.color = (1, 1, 1); sun.data.angle = math.radians(1.0)
    sun.rotation_euler = (-Vector(to_sun())).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky"); sc.world = world; world.use_nodes = True
    N = Nodes(world.node_tree)
    z = N.new("ShaderNodeSeparateXYZ", Vector=N.new("ShaderNodeTexCoord").outputs["Generated"]).outputs["Z"]
    col = N.mix(N.math("POWER", N.math("MAXIMUM", z, 0.0), 0.6), HORIZON, ZENITH)
    camera_only = N.new("ShaderNodeLightPath").outputs["Is Camera Ray"]
    bg = world.node_tree.nodes["Background"]
    N.set(bg.inputs["Color"], col)
    N.set(bg.inputs["Strength"], camera_only)
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = 1.3
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    ls = vl.freestyle_settings.linesets[0] if vl.freestyle_settings.linesets else vl.freestyle_settings.linesets.new("ink")
    ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
    vl.freestyle_settings.crease_angle = math.radians(125.0)          # a fold of 55 degrees or more ([lines] crease)
    if ls.linestyle is None:                                           # an empty file's line set comes without a style
        ls.linestyle = bpy.data.linestyles.new("ink")
    ls.linestyle.color = INK
    ls.linestyle.thickness = 1.3
