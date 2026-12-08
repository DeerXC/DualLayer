"""The people of the island as cards on one skeleton (docs/DESIGN.md 6.7): a look test, run as

    .\\tools\\blender.ps1 -Script art/people/cards.py -ScriptArgs build/art/people_cards.png

Every figure is a `Card` of numbers (height, build, age, garments, colours). `skeleton` turns the height into the joints of one skeleton of seventeen bones, the
same for the traveller and every person; `body` builds the garments as smooth closed tubes and ellipsoids round those joints, each bound to the bones it moves
with (a weight by height between two bones where a garment crosses a joint); `pose` turns a few bones, as the code of the game will each frame. A person of B is
the same card with `age` raised by twelve years: a stoop, grey hair, faded cloth. Nothing is drawn from a clip and no mesh is kept: this script is the source.

Space: Blender's, metres, Z up, a figure faces -Y (toward the camera).
"""
import math
import os
import sys
from dataclasses import dataclass, field, replace

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "harbour"))
import gamelight as GL  # noqa: E402
import kit  # noqa: E402

# ---------------------------------------------------------------------------------------------------- the skeleton
# each bone: name, parent, head and tail as shares of the height (x to the figure's left is +; a mirrored bone has .L and .R)
BONES = (
    ("pelvis", None, (0.0, 0.0, 0.53), (0.0, 0.0, 0.60)),
    ("spine", "pelvis", (0.0, 0.0, 0.60), (0.0, 0.0, 0.70)),
    ("chest", "spine", (0.0, 0.0, 0.70), (0.0, 0.0, 0.81)),
    ("neck", "chest", (0.0, 0.0, 0.81), (0.0, 0.0, 0.86)),
    ("head", "neck", (0.0, 0.0, 0.86), (0.0, 0.0, 0.99)),
    ("upper_arm.L", "chest", (0.115, 0.0, 0.80), (0.13, 0.0, 0.625)),
    ("forearm.L", "upper_arm.L", (0.13, 0.0, 0.625), (0.135, -0.01, 0.48)),
    ("hand.L", "forearm.L", (0.135, -0.01, 0.48), (0.135, -0.01, 0.43)),
    ("thigh.L", "pelvis", (0.055, 0.0, 0.53), (0.058, 0.0, 0.285)),
    ("shin.L", "thigh.L", (0.058, 0.0, 0.285), (0.06, 0.01, 0.045)),
    ("foot.L", "shin.L", (0.06, 0.01, 0.045), (0.06, -0.08, 0.01)),
)


def mirrored(bones):
    """The bones with every .L also as .R, x turned."""
    out = []
    for name, parent, h, t in bones:
        out.append((name, parent, h, t))
        if name.endswith(".L"):
            out.append((name[:-2] + ".R", parent[:-2] + ".R" if parent and parent.endswith(".L") else parent, (-h[0], h[1], h[2]), (-t[0], t[1], t[2])))
    return tuple(out)


SKELETON = mirrored(BONES)          # seventeen bones


@dataclass
class Card:
    """A figure as numbers. Colours are sRGB as the harbour's (mixed paler than they show: the grade of A pushes saturation)."""
    name: str
    height: float = 1.72
    build: float = 1.0               # the width of the body against a slim adult
    age: float = 35.0                # years: a stoop from 45 (whole at 65), grey hair from 48
    coat: tuple = (0.30, 0.34, 0.40)
    coat_len: float = 0.30           # share of the height where the coat ends (0.30: below the knee; 0.55: at the hip)
    coat_flare: float = 1.25         # the hem's width against the hips
    lining: tuple = None
    under: tuple = (0.24, 0.26, 0.34)    # the sleeves and trousers
    skin: tuple = (0.80, 0.62, 0.50)
    hair: tuple = (0.24, 0.18, 0.14)
    boots: tuple = (0.24, 0.17, 0.12)
    head: str = "bare"               # bare, cap, hood, scarf, knit
    beard: bool = False              # a short beard, grey with the hair
    head_col: tuple = (0.18, 0.20, 0.24)
    apron: tuple = None
    shawl: tuple = None
    belt: tuple = (0.30, 0.20, 0.13)
    hold: str = ""                   # lantern, paper_lantern, pot, net, keys
    pose: str = "stand"              # stand, hold_out, mend, hide
    faded: float = 0.0               # 0 .. 1: cloth toward grey (B)
    extra: dict = field(default_factory=dict)


def aged(card, years=12.0):
    """The same card twelve years later (B): older, so stooped and grey by the rules of `body` and `stoop_pose`, the cloth faded."""
    a = card.age + years
    grey = min(1.0, max(0.0, (a - 48.0) / 10.0))
    hair = tuple(h + (0.70 - h) * grey for h in card.hair)
    return replace(card, name=card.name + " (B)", age=a, hair=hair, faded=min(1.0, card.faded + 0.6), pose="stand")


def fade(c, f):
    """A cloth colour faded by `f` toward a pale grey of its own value."""
    g = sum(c) / 3.0
    return tuple(v + ((g * 1.08 + 0.06) - v) * f for v in c)


# ---------------------------------------------------------------------------------------------------- mesh pieces
class Piece:
    """One closed surface of a figure: its bmesh, its material and the rule of its weights (a bone, or a function of the vertex's rest place)."""

    def __init__(self, name, mat, bind):
        self.name, self.mat, self.bind = name, mat, bind
        self.bm = bmesh.new()

    def tube(self, rings, n=12):
        """A closed tube through `rings`: each (centre, rx, ry, up) with rx across (x) and ry front to back (y), the ring square to the line between its
        neighbours; capped at both ends."""
        bm = self.bm
        loops = []
        for k, (c, rx, ry) in enumerate(rings):
            c = Vector(c)
            a = Vector(rings[max(0, k - 1)][0]); b = Vector(rings[min(len(rings) - 1, k + 1)][0])
            d = (b - a).normalized() if (b - a).length > 1e-6 else Vector((0, 0, 1))
            side = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))
            u = (side - d * side.dot(d)).normalized()
            v = d.cross(u).normalized()
            if v.y > 0:
                v = -v
            loops.append([bm.verts.new(c + u * (rx * math.cos(t)) - v * (ry * math.sin(t))) for t in (2 * math.pi * i / n for i in range(n))])
        for la, lb in zip(loops, loops[1:]):
            for i in range(n):
                bm.faces.new((la[i], la[(i + 1) % n], lb[(i + 1) % n], lb[i]))
        for loop, rev in ((loops[0], True), (loops[-1], False)):
            mid = bm.verts.new(sum((p.co for p in loop), Vector()) / n)
            for i in range(n):
                f = (loop[i], loop[(i + 1) % n], mid)
                bm.faces.new(tuple(reversed(f)) if rev else f)
        return self

    def ball(self, centre, radii, segs=12, rings=8):
        """An ellipsoid."""
        r = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=1.0)
        for p in r["verts"]:
            p.co = Vector((p.co.x * radii[0], p.co.y * radii[1], p.co.z * radii[2])) + Vector(centre)
        return self

    def box(self, centre, size):
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        for p in r["verts"]:
            p.co = Vector((p.co.x * size[0], p.co.y * size[1], p.co.z * size[2])) + Vector(centre)
        return self


def by_height(*stops):
    """A weight rule: between stops (z, bone) the weight goes linearly from one bone to the next."""
    def rule(co):
        z = co.z
        if z <= stops[0][0]:
            return {stops[0][1]: 1.0}
        for (z0, b0), (z1, b1) in zip(stops, stops[1:]):
            if z <= z1:
                t = (z - z0) / max(z1 - z0, 1e-6)
                t = t * t * (3 - 2 * t)
                return {b0: 1.0 - t, b1: t} if b0 != b1 else {b0: 1.0}
        return {stops[-1][1]: 1.0}
    return rule


def by_side(left, right, mid):
    """A weight rule for a skirt: the side of x follows that leg below `mid`, the pelvis above it."""
    def rule(co):
        leg = left if co.x > 0 else right
        t = min(1.0, max(0.0, (mid - co.z) / 0.25)) * min(1.0, abs(co.x) / 0.06) * 0.6
        return {"pelvis": 1.0 - t, leg: t} if t > 0 else {"pelvis": 1.0}
    return rule


# ---------------------------------------------------------------------------------------------------- one figure
def body(card, M):
    """The pieces of a card at rest: a list of Piece."""
    H = card.height
    W = card.build
    J = {name: (Vector(h) * H, Vector(t) * H) for name, _, h, t in SKELETON}
    def at(name, end=0):
        return J[name][end]
    stoop = min(1.0, max(0.0, (card.age - 45.0) / 20.0))
    out = []
    coat = M["coat"]
    hip_r = 0.105 * H * W
    # legs: the trousers to the ankle, the boot
    for s in ("L", "R"):
        leg = Piece("leg." + s, M["under"], by_height((at("shin." + s, 1).z, "shin." + s), (at("thigh." + s, 1).z - 0.03, "shin." + s), (at("thigh." + s, 1).z + 0.03, "thigh." + s)))
        h, k, a = at("thigh." + s), at("shin." + s), at("shin." + s, 1)
        leg.tube([(h + Vector((0, 0, 0.02)), 0.075 * H * W * 0.55, 0.08 * H * 0.55), (k, 0.05 * H * 0.55, 0.055 * H * 0.55), (a + Vector((0, 0, 0.03)), 0.034 * H * 0.6, 0.036 * H * 0.6)], n=10)
        out.append(leg)
        boot = Piece("boot." + s, M["boots"], "foot." + s)
        boot.ball(a + Vector((0, -0.045, -0.035)), (0.05 * H * 0.6, 0.11 * H * 0.55, 0.04 * H * 0.6), segs=10, rings=6)
        boot.tube([(a + Vector((0, 0.0, -0.03)), 0.038 * H * 0.6, 0.042 * H * 0.6), (a + Vector((0, 0.0, 0.06)), 0.036 * H * 0.6, 0.04 * H * 0.6)], n=10)
        out.append(boot)
    # the coat: from the shoulders to its hem, wide at the foot; the chest, the waist, the skirt bound by height and by side
    hem = card.coat_len * H
    waist = 0.58 * H
    chest = at("chest")
    sh = at("chest", 1)
    rings = [
        (Vector((0, 0.01 * H * stoop, sh.z + 0.01)), 0.085 * H * W, 0.06 * H * W),
        (Vector((0, 0.0, sh.z - 0.035 * H)), 0.118 * H * W, 0.075 * H * W),
        (Vector((0, 0.0, chest.z + 0.02 * H)), 0.112 * H * W, 0.08 * H * W),
        (Vector((0, 0.0, waist)), 0.090 * H * W, 0.066 * H * W),
        (Vector((0, 0.0, at("pelvis").z - 0.02 * H)), hip_r, 0.08 * H * W),
    ]
    if hem < at("pelvis").z - 0.06 * H:
        rings.append((Vector((0, 0.0, hem)), hip_r * card.coat_flare, 0.085 * H * W * card.coat_flare))
    torso = Piece("coat", coat, None)
    torso.tube(rings, n=16)
    skirt_rule = by_side("thigh.L", "thigh.R", at("pelvis").z - 0.05 * H)
    up_rule = by_height((at("pelvis").z, "pelvis"), (at("spine").z + 0.02, "spine"), (at("chest").z + 0.03, "chest"))
    torso.bind = lambda co: skirt_rule(co) if co.z < at("pelvis").z else up_rule(co)
    out.append(torso)
    if card.extra.get("cape"):                        # a cape from the shoulders to the hips, open at the front, over the arms
        cape = Piece("cape", coat, up_rule)
        top = sh.z + 0.005
        cape.tube([(Vector((0, 0.005, top)), 0.09 * H * W, 0.065 * H * W), (Vector((0, 0.008, top - 0.04 * H)), 0.15 * H * W, 0.092 * H * W),
                   (Vector((0, 0.012, (top + card.extra["cape"] * H) / 2)), 0.175 * H * W, 0.11 * H * W),
                   (Vector((0, 0.016, card.extra["cape"] * H)), 0.20 * H * W, 0.125 * H * W)], n=20)
        out.append(cape)
    if card.lining:                                   # the lining shows as a band at the hem
        band = Piece("lining", M["lining"], skirt_rule)
        band.tube([(Vector((0, 0, hem - 0.004)), hip_r * card.coat_flare * 0.995, 0.085 * H * W * card.coat_flare * 0.995),
                   (Vector((0, 0, hem + 0.025)), hip_r * card.coat_flare * 0.98, 0.085 * H * W * card.coat_flare * 0.98)], n=16)
        out.append(band)
    if card.apron:
        ap = Piece("apron", M["apron"], skirt_rule)
        ap.box(Vector((0, -0.08 * H * W, (waist + 0.30 * H) / 2)), (0.17 * H * W, 0.012, waist - 0.30 * H))
        out.append(ap)
    if card.belt:
        b = Piece("belt", M["belt"], "spine")
        b.tube([(Vector((0, 0, waist - 0.012)), 0.104 * H * W, 0.074 * H * W), (Vector((0, 0, waist + 0.016)), 0.104 * H * W, 0.074 * H * W)], n=16)
        out.append(b)
    if card.shawl:
        sw = Piece("shawl", M["shawl"], "chest")
        sw.tube([(Vector((0, 0, sh.z + 0.02)), 0.09 * H * W, 0.065 * H * W), (Vector((0, 0, sh.z - 0.05 * H)), 0.135 * H * W, 0.085 * H * W),
                 (Vector((0, -0.01, sh.z - 0.11 * H)), 0.12 * H * W, 0.085 * H * W)], n=16)
        out.append(sw)
    # arms: a sleeve on the upper arm and the forearm, a hand
    for s in ("L", "R"):
        u0, u1 = at("upper_arm." + s), at("upper_arm." + s, 1)
        f1 = at("forearm." + s, 1)
        cap = Piece("shoulder." + s, coat, by_height((u0.z - 0.06 * H, "upper_arm." + s), (u0.z, "chest")))     # the round of the shoulder over the sleeve
        cap.ball(u0 + Vector((0.004 * (1 if s == "L" else -1), 0, -0.016 * H)), (0.030 * H * W, 0.033 * H * W, 0.030 * H * W), segs=10, rings=6)
        out.append(cap)
        up = Piece("sleeve_up." + s, coat, "upper_arm." + s)
        up.tube([(u0 + Vector((0, 0, -0.01)), 0.032 * H * W, 0.034 * H * W), (u1, 0.027 * H * W, 0.029 * H * W)], n=10)
        out.append(up)
        fo = Piece("sleeve_fore." + s, coat, "forearm." + s)
        fo.tube([(u1 + (u1 - f1).normalized() * 0.02, 0.027 * H * W, 0.029 * H * W), (f1 + (u1 - f1).normalized() * 0.015, 0.023 * H * W, 0.024 * H * W)], n=10)
        out.append(fo)
        hand = Piece("hand." + s, M["skin"], "hand." + s)
        hand.ball(f1 + Vector((0, 0, -0.035 * H * 0.6)), (0.022 * H, 0.032 * H * 0.6, 0.045 * H * 0.6), segs=8, rings=6)
        out.append(hand)
    # the head: a neck, a head of few planes (a skull, a jaw, a nose), the hair or what covers it
    n0 = at("neck")
    hc = at("head") + Vector((0, -0.005 * H, 0.066 * H))
    HS = 1.18                                        # heads a little large, as a picture book draws them
    neck = Piece("neck", M["skin"], "neck")
    neck.tube([(n0 + Vector((0, 0, -0.01)), 0.03 * H, 0.032 * H), (at("neck", 1) + Vector((0, 0, 0.01)), 0.028 * H, 0.03 * H)], n=8)
    out.append(neck)
    head = Piece("head", M["skin"], "head")
    head.ball(hc, (0.056 * H * HS, 0.064 * H * HS, 0.072 * H * HS), segs=10, rings=7)
    head.ball(hc + Vector((0, -0.022 * H * HS, -0.04 * H * HS)), (0.042 * H * HS, 0.04 * H * HS, 0.03 * H * HS), segs=8, rings=5)
    head.ball(hc + Vector((0, -0.062 * H * HS, -0.010 * H * HS)), (0.010 * H * HS, 0.012 * H * HS, 0.018 * H * HS), segs=6, rings=4)     # the nose: one small plane-faced bump
    out.append(head)
    if card.beard:
        beard = Piece("beard", M["hair"], "head")
        beard.ball(hc + Vector((0, -0.03 * H * HS, -0.045 * H * HS)), (0.048 * H * HS, 0.042 * H * HS, 0.04 * H * HS), segs=10, rings=6)
        out.append(beard)
    if card.head in ("bare", "cap", "knit"):
        hair = Piece("hair", M["hair"], "head")
        hair.ball(hc + Vector((0, 0.008 * H * HS, 0.012 * H * HS)), (0.060 * H * HS, 0.066 * H * HS, 0.066 * H * HS), segs=10, rings=7)
        out.append(hair)
        for p in hair.bm.verts:                      # the hair leaves the face open: what is in front and low is pushed in behind the skin
            if p.co.y < hc.y - 0.02 * H * HS and p.co.z < hc.z + 0.03 * H * HS:
                p.co.y = hc.y + 0.01 * H * HS
    if card.head == "cap":
        cap = Piece("cap", M["head"], "head")
        cap.tube([(hc + Vector((0, 0, 0.035 * H * HS)), 0.062 * H * HS, 0.068 * H * HS), (hc + Vector((0, 0, 0.075 * H * HS)), 0.058 * H * HS, 0.064 * H * HS)], n=12)
        cap.box(hc + Vector((0, -0.07 * H * HS, 0.038 * H * HS)), (0.09 * H * HS, 0.05 * H * HS, 0.008 * H))
        out.append(cap)
    elif card.head == "knit":
        cap = Piece("knit", M["head"], "head")
        cap.ball(hc + Vector((0, 0.006 * H * HS, 0.035 * H * HS)), (0.062 * H * HS, 0.068 * H * HS, 0.055 * H * HS), segs=10, rings=6)
        out.append(cap)
    elif card.head in ("hood", "scarf"):
        hood = Piece("hood", M["head"], "head")
        r = 1.0 if card.head == "hood" else 0.92
        hood.ball(hc + Vector((0, 0.012 * H * HS, 0.012 * H * HS)), (0.072 * H * r * HS, 0.078 * H * r * HS, 0.08 * H * r * HS), segs=12, rings=8)
        for p in hood.bm.verts:                      # the opening for the face: the front pushed back to a rim
            if p.co.y < hc.y - 0.035 * H * HS and abs(p.co.z - hc.z + 0.01 * H) < 0.05 * H * HS and abs(p.co.x) < 0.045 * H * HS:
                p.co.y = hc.y - 0.035 * H * HS
        out.append(hood)
        if card.head == "hood":
            shade = Piece("face_shade", M["shade"], "head")      # the face in the shadow of the hood
            shade.ball(hc + Vector((0, -0.044 * H * HS, -0.004 * H * HS)), (0.042 * H * HS, 0.012 * H * HS, 0.05 * H * HS), segs=8, rings=6)
            out.append(shade)
    return out, J


# ---------------------------------------------------------------------------------------------------- held things
def held(card, M, J):
    """What the right hand holds, as pieces bound to it."""
    H = card.height
    hand = J["hand.R"][0] + Vector((0, 0, -0.035 * H * 0.6))
    out = []
    if card.hold == "lantern":
        p = Piece("lantern", M["brass"], "hand.R")
        p.tube([(hand + Vector((0, 0, -0.02)), 0.004, 0.004), (hand + Vector((0, 0, -0.07)), 0.004, 0.004)], n=4)
        p.box(hand + Vector((0, 0, -0.085)), (0.07, 0.07, 0.012))
        p.box(hand + Vector((0, 0, -0.205)), (0.08, 0.08, 0.012))
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p.box(hand + Vector((dx * 0.03, dy * 0.03, -0.145)), (0.008, 0.008, 0.11))
        out.append(p)
        g = Piece("lantern_glow", M["glow"], "hand.R")
        g.ball(hand + Vector((0, 0, -0.145)), (0.025, 0.025, 0.035), segs=8, rings=6)
        out.append(g)
    elif card.hold == "paper_lantern":
        p = Piece("paper_lantern", M["paper"], "hand.R")
        p.tube([(hand + Vector((0, 0, -0.01)), 0.003, 0.003), (hand + Vector((0, 0, -0.08)), 0.003, 0.003)], n=4)
        p.ball(hand + Vector((0, 0, -0.15)), (0.06, 0.06, 0.075), segs=10, rings=7)
        out.append(p)
    elif card.hold == "pot":
        p = Piece("pot", M["terracotta"], "hand.R")
        c = (J["hand.L"][0] + J["hand.R"][0]) / 2 + Vector((0, -0.07, -0.06))
        p.tube([(c + Vector((0, 0, -0.07)), 0.06, 0.06), (c + Vector((0, 0, 0.0)), 0.085, 0.085), (c + Vector((0, 0, 0.06)), 0.075, 0.075)], n=12)
        out.append(p)
        s = Piece("shoot", M["leaf"], "hand.R")
        s.ball(c + Vector((0, 0, 0.09)), (0.02, 0.02, 0.03), segs=6, rings=4)
        out.append(s)
    elif card.hold == "keys":
        p = Piece("keys", M["iron"], "spine")
        w = 0.58 * H
        p.tube([(Vector((0.09 * H, -0.04 * H, w - 0.01)), 0.02, 0.006), (Vector((0.09 * H, -0.045 * H, w - 0.07)), 0.02, 0.006)], n=6)
        out.append(p)
    elif card.hold == "net":
        p = Piece("net", M["net"], "hand.L")
        c = (J["hand.L"][0] + J["hand.R"][0]) / 2 + Vector((0, -0.12, -0.12))
        p.ball(c, (0.22, 0.08, 0.16), segs=10, rings=6)
        out.append(p)
    return out


# ---------------------------------------------------------------------------------------------------- poses (the layers of the game, here fixed)
POSES = {
    # bone: (x, y, z) degrees, in the bone's own axes (y along the bone)
    "stand": {"upper_arm.L": (0, 0, 4), "upper_arm.R": (0, 0, -4)},
    "lantern": {"upper_arm.R": (-8, 0, -6), "forearm.R": (-28, 0, 0), "upper_arm.L": (0, 0, 4), "head": (6, 0, 0)},
    "hold_out": {"upper_arm.R": (-35, 0, -4), "forearm.R": (-40, 0, 0), "upper_arm.L": (-30, 0, 4), "forearm.L": (-45, 0, 0), "head": (8, 0, 0)},
    "mend": {"upper_arm.R": (-30, 0, -10), "forearm.R": (-70, 0, 0), "upper_arm.L": (-30, 0, 10), "forearm.L": (-70, 0, 0), "head": (18, 0, 0), "chest": (6, 0, 0)},
    "hide": {"upper_arm.R": (-20, 0, -8), "forearm.R": (-50, 0, 0), "upper_arm.L": (-25, 0, 10), "forearm.L": (-80, 0, 0), "head": (-6, 0, 12)},
    "keys": {"upper_arm.R": (-6, 0, -8), "forearm.R": (-20, 0, 0), "upper_arm.L": (0, 0, 6), "head": (4, 0, 0)},
}


def stoop_pose(card):
    """The stoop of age (from 45, whole at 65), added to any pose: the chest and the neck bent forward, the head lifted to look ahead."""
    s = min(1.0, max(0.0, (card.age - 45.0) / 20.0))
    return {"spine": (10 * s, 0, 0), "chest": (14 * s, 0, 0), "neck": (8 * s, 0, 0), "head": (-18 * s, 0, 0)}


# ---------------------------------------------------------------------------------------------------- building into Blender
def materials(card):
    f = card.faded
    M = {
        "coat": kit.flat(card.name + " coat", fade(card.coat, f), vary=0.05, scale=6.0),
        "lining": kit.flat(card.name + " lining", fade(card.lining or card.coat, f)),
        "under": kit.flat(card.name + " under", fade(card.under, f), vary=0.04, scale=6.0),
        "skin": kit.flat(card.name + " skin", card.skin),
        "hair": kit.flat(card.name + " hair", card.hair),
        "boots": kit.flat(card.name + " boots", fade(card.boots, f * 0.5)),
        "head": kit.flat(card.name + " head", fade(card.head_col, f)),
        "apron": kit.flat(card.name + " apron", fade(card.apron or card.coat, f)),
        "shawl": kit.flat(card.name + " shawl", fade(card.shawl or card.coat, f)),
        "belt": kit.flat(card.name + " belt", fade(card.belt or card.coat, f * 0.5)),
        "shade": kit.flat(card.name + " shade", (0.05, 0.05, 0.07)),
        "brass": kit.flat("brass", (0.62, 0.46, 0.22)),
        "glow": glow_material(),
        "paper": kit.flat("paper lantern", (0.95, 0.72, 0.40)),
        "terracotta": kit.flat("terracotta", (0.66, 0.36, 0.24)),
        "leaf": kit.flat("leaf", (0.36, 0.52, 0.26)),
        "iron": kit.flat("iron", (0.22, 0.22, 0.24)),
        "net": kit.flat("net", (0.52, 0.48, 0.38), vary=0.1, scale=20.0),
    }
    return M


def glow_material():
    if "glow" in bpy.data.materials:
        return bpy.data.materials["glow"]
    m = bpy.data.materials.new("glow")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*GL.lin((1.0, 0.78, 0.42)), 1.0)
    em.inputs["Strength"].default_value = 2.5
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def armature(card, at):
    """The skeleton of a card as an armature object at `at`."""
    H = card.height
    data = bpy.data.armatures.new(card.name + " skeleton")
    obj = bpy.data.objects.new(card.name + " skeleton", data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = at
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(TURN)))
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for name, parent, h, t in SKELETON:
        b = data.edit_bones.new(name)
        b.head = Vector(h) * H
        b.tail = Vector(t) * H
        if parent:
            b.parent = eb[parent]
        eb[name] = b
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def figure(card, at):
    """Builds a card at `at` (its feet), posed: an armature and one mesh per piece, each skinned to it by its rule."""
    M = materials(card)
    arm = armature(card, at)
    pieces, J = body(card, M)
    pieces += held(card, M, J)
    for pc in pieces:
        mesh = bpy.data.meshes.new(card.name + " " + pc.name)
        bmesh.ops.recalc_face_normals(pc.bm, faces=pc.bm.faces[:])        # every piece is closed: its faces turned outward, whatever the order of its rings
        pc.bm.to_mesh(mesh)
        pc.bm.free()
        for poly in mesh.polygons:
            poly.use_smooth = True
        mesh.materials.append(pc.mat)
        ob = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent = arm
        ob["moment"] = "AB"
        groups = {}
        for v in mesh.vertices:
            w = {pc.bind: 1.0} if isinstance(pc.bind, str) else pc.bind(v.co)
            for bone, x in w.items():
                if bone not in groups:
                    groups[bone] = ob.vertex_groups.new(name=bone)
                groups[bone].add([v.index], x, "REPLACE")
        mod = ob.modifiers.new("skin", "ARMATURE")
        mod.object = arm
    pose = dict(POSES.get(card.pose, POSES["stand"]))
    for bone, (x, y, z) in stoop_pose(card).items():
        px, py, pz = pose.get(bone, (0, 0, 0))
        pose[bone] = (px + x, py + y, pz + z)
    for bone, (x, y, z) in pose.items():
        pb = arm.pose.bones[bone]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((math.radians(x), math.radians(y), math.radians(z)))
    return arm


# ---------------------------------------------------------------------------------------------------- the cards of the look test
TRAVELLER = Card("traveller", height=1.68, build=0.92, coat=(0.40, 0.46, 0.54), coat_len=0.22, coat_flare=1.55, lining=(0.72, 0.56, 0.30),
                 under=(0.20, 0.24, 0.32), head="hood", head_col=(0.36, 0.42, 0.50), hold="lantern", pose="lantern", belt=(0.36, 0.26, 0.16),
                 extra=dict(cape=0.42))
KEEPER = Card("lock keeper", height=1.76, build=1.12, age=48, beard=True, coat=(0.30, 0.38, 0.34), coat_len=0.26, coat_flare=1.15, under=(0.26, 0.24, 0.22),
              hair=(0.30, 0.24, 0.18), head="cap", head_col=(0.16, 0.18, 0.22), hold="keys", pose="keys")
FISHER = Card("fisherman", height=1.72, build=1.05, age=40, coat=(0.62, 0.66, 0.70), coat_len=0.55, under=(0.30, 0.34, 0.44),
              apron=(0.58, 0.44, 0.28), head="knit", head_col=(0.62, 0.22, 0.18), hold="net", pose="mend", skin=(0.74, 0.54, 0.40))
WOMAN = Card("seed woman", height=1.62, build=1.0, age=45, coat=(0.66, 0.40, 0.36), coat_len=0.05, coat_flare=1.35, under=(0.40, 0.30, 0.28),
             shawl=(0.86, 0.74, 0.52), head="scarf", head_col=(0.84, 0.70, 0.46), hold="pot", pose="hold_out", belt=None)
CHILD = Card("keeper's child", height=1.18, build=0.95, age=8, coat=(0.80, 0.62, 0.34), coat_len=0.34, coat_flare=1.2, lining=(0.70, 0.30, 0.24),
             under=(0.34, 0.40, 0.52), hair=(0.20, 0.14, 0.10), head="bare", hold="paper_lantern", pose="hide", belt=None)

LINEUP = (TRAVELLER, KEEPER, aged(KEEPER), FISHER, WOMAN, CHILD)
TURN = -30.0                       # degrees every figure is turned from the camera, so that the depth of a body and a stoop are seen


def build(out):
    sc = bpy.context.scene
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    GL.scene(sc)
    floor = bpy.data.meshes.new("quay")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=7.0)
    bm.to_mesh(floor); bm.free()
    floor.materials.append(kit.flat("quay stone", (0.62, 0.58, 0.52), vary=0.08, scale=1.5))
    sc.collection.objects.link(bpy.data.objects.new("quay", floor))
    gap = 1.25
    for k, card in enumerate(LINEUP):
        figure(card, Vector(((k - (len(LINEUP) - 1) / 2) * gap, 0.0, 0.0)))
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    cam.data.lens = 50
    cam.location = (0.0, -10.5, 1.6)
    cam.rotation_euler = Euler((math.radians(85.0), 0.0, 0.0))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 1920, 820
    sc.render.filepath = os.path.abspath(out)
    os.makedirs(os.path.dirname(sc.render.filepath), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print("cards: %d figures on one skeleton of %d bones -> %s" % (len(LINEUP), len(SKELETON), out))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    build(argv[0] if argv else "build/art/people_cards.png")
