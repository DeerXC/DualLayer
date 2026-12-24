"""The prototypes of the plants (DESIGN 6.13), made in Blender: two or three shapes for each kind of land.PLANTS, each at its size 1. The game draws every plant of the
island as an instance of one of them (render/Plants.h); tools/map/town/plants.py reads the file.

    .\\tools\\blender.ps1 -Script art\\plants\\look.py            # writes art/plants_baked/plants.glb

A crown is a few masses (ellipsoids), as a painter blocks it in. Each mass is drawn twice: a closed core a little under its surface, which hides what lies behind the
crown, and cards of leaves over it. A card's normals are the mass's own at each of its corners, so a hundred cards take the light as the one round mass they
cover, in two or three flat steps, and their own tilt is not seen in the light. Rejected: the cards' own normals (every card a light of its own: a crown of
noise), and a smooth closed crown without cards (a clay model; its outline has no leaves).

Written: one node for each shape, named KIND_N, with up to three materials: "wood" (the trunk), "core" and "leaves"; the normals as said; the first texture coordinates
are the place in the leaf picture (leaves only; art/plants/leaves.py), the second hold how much of the sky the vertex sees in its u and what it is in its v (Part.corner).

The flowers and the climbers (land.FLOWERS) are made the same way: their masses lie against the plane of a wall or over a box, and a few round patches on their sunny side are
in flower. What lies in a patch, card or core, takes the colour of the flowers, so a plant is three to five masses of colour. Rejected: single flowers, which read as beads.
"""
import math
import os
import sys
from typing import Callable, NamedTuple

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "map", "island"))
import land                                    # noqa: E402  (tools/map/island/land.py PLANTS: the size of each kind's crown and how many shapes it has)

OUT = os.path.join(ROOT, "art", "plants_baked", "plants.glb")
TILES = dict(pine=(0, 0), olive=(1, 0), cypress=(2, 0), shrub=(3, 0), bougainvillea=(0, 1), ivy=(1, 1), geranium=(2, 1), bracts=(3, 1), umbels=(0, 2))      # the square of each kind of leaf and of flower in the leaf picture: column, row from the top
TILE = 0.25                                    # of the picture: the side of a square
INSET = 0.002                                  # of the picture: a card keeps this far inside its square, so a mip mixes in no other leaf
SMALL = 0.21                                   # metres: a mass under this has the plainer core
CORE = 0.66                                    # the core's size as a part of its mass
TRUNK_PIECES = 6                               # the pieces of a trunk from its foot to its fork
# for each kind: `card` the side of a card (m), `cover` how many times the cards cover the masses' surface, `tilt` how far a card leans off the
# surface (degrees, from and to: a card seen edge on is a line, so they lean every way), `up`: the leaf picture's top points up the crown
CARDS = dict(pine=dict(card=0.90, cover=3.4, tilt=(15, 50), up=False),
             olive=dict(card=0.66, cover=3.4, tilt=(15, 55), up=False),
             cypress=dict(card=0.60, cover=3.6, tilt=(10, 35), up=True),
             shrub=dict(card=0.44, cover=3.2, tilt=(15, 55), up=False),
             bougainvillea=dict(card=0.34, cover=3.0, tilt=(12, 50), up=False, leaves="bougainvillea", petals="bracts"),
             crest=dict(card=0.32, cover=3.0, tilt=(12, 50), up=False, leaves="bougainvillea", petals="bracts"),
             geraniums=dict(card=0.24, cover=2.8, tilt=(12, 50), up=False, leaves="geranium", petals="umbels"),
             geranium=dict(card=0.24, cover=2.8, tilt=(12, 50), up=False, leaves="geranium", petals="umbels"),
             ivy=dict(card=0.27, cover=2.8, tilt=(8, 32), up=False, leaves="ivy"),
             ivyfall=dict(card=0.22, cover=3.0, tilt=(8, 32), up=False, leaves="ivy"),
             creeper=dict(card=0.30, cover=2.6, tilt=(6, 26), up=False, leaves="ivy"),
             curtain=dict(card=0.24, head=0.14, cover=3.0, tilt=(8, 36), up=False, leaves="shrub", petals="umbels"),
             spires=dict(card=0.24, head=0.11, cover=3.2, tilt=(8, 30), up=True, leaves="cypress", petals="umbels"),
             carpet=dict(card=0.22, head=0.13, cover=2.8, tilt=(12, 50), up=False, leaves="shrub", petals="umbels"))
ROUND = dict(pine=0.5, olive=0.5, cypress=0.95, shrub=0.5)                                    # how much of a normal is the whole crown's, the rest the mass's: the crown reads as one before its masses do
UNEVEN = 0.22                                  # each card's normals lean this much their own way, so the edge of the light runs along leaves
SHADE = (0.45, 1.0)                            # the sky seen at the underside of a mass low in the crown, and on top


# ---------------------------------------------------------------------------------------------------------------- the masses of a crown: (centre, radii) rows
def pine_masses(rng):
    """An umbrella pine: a flat dome of five or six masses round a higher middle one."""
    n = int(rng.integers(4, 6))
    turn = rng.uniform(0, 2 * math.pi)
    out = [((0.0, 0.0, 0.55), (1.15, 1.15, 0.72))]
    for k in range(n):
        a = turn + 2 * math.pi * (k + rng.uniform(-0.15, 0.15)) / n
        r = rng.uniform(0.95, 1.2)
        s = rng.uniform(0.85, 1.05)
        out.append(((r * math.cos(a), r * math.sin(a), rng.uniform(-0.1, 0.25)), (s, s, 0.62 * s)))
    return out


def olive_masses(rng):
    """An olive: loose round masses at several heights round an open middle."""
    turn = rng.uniform(0, 2 * math.pi)
    out = [((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 0.62), (0.72, 0.72, 0.62))]
    for k in range(4):
        a = turn + 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / 4
        r, s = rng.uniform(0.62, 0.85), rng.uniform(0.56, 0.74)
        out.append(((r * math.cos(a), r * math.sin(a), rng.uniform(-0.25, 0.3)), (s, s, 0.86 * s)))
    return out


def cypress_masses(rng):
    """A cypress: a spindle of long masses one over another, each a little off the axis."""
    out = []
    for z, r in ((0.9, 0.62), (2.1, 0.74), (3.4, 0.68), (4.7, 0.52), (5.9, 0.32)):
        s = r * rng.uniform(0.94, 1.06)
        out.append(((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), z), (s, s, 1.15)))
    return out


def shrub_masses(rng):
    """A shrub: a big mass and two or three smaller against it, all on the ground."""
    turn = rng.uniform(0, 2 * math.pi)
    out = [((0.0, 0.0, 0.30), (0.52, 0.52, 0.46))]
    n = int(rng.integers(2, 4))
    for k in range(n):
        a = turn + 2 * math.pi * (k + rng.uniform(-0.25, 0.25)) / n
        s = rng.uniform(0.32, 0.44)
        out.append(((0.5 * math.cos(a), 0.5 * math.sin(a), 0.55 * s), (s, s, 0.85 * s)))
    return out


MASSES = dict(pine=pine_masses, olive=olive_masses, cypress=cypress_masses, shrub=shrub_masses)


def fitted(masses, crown):
    """The masses moved and stretched so that together they fill the crown of land.PLANTS exactly: `r` from the trunk, from `base` to `top`."""
    c, r = np.array([m[0] for m in masses]), np.array([m[1] for m in masses])
    wide = max(float(np.hypot(p[0], p[1]) + q[0]) for p, q in zip(c, r))
    low, high = (c[:, 2] - r[:, 2]).min(), (c[:, 2] + r[:, 2]).max()
    across, up = crown["r"] / wide, (crown["top"] - crown["base"]) / (high - low)
    c = np.stack([c[:, 0] * across, c[:, 1] * across, crown["base"] + (c[:, 2] - low) * up], 1)
    return c, r * np.array([across, across, up])


# --------------------------------------------------------------------------------------------------------------------------------- the parts of a shape
class Part:
    """Triangles of one material: for every corner its place, normal, place in the leaf picture (u, v up), the sky it sees and what it is (0: wood, 1: leaves, 2: petals, and for a
    card a draw from 0 to 0.9 added: the storm tears off the cards of a low draw, shaders/plants.hlsli)."""

    def __init__(self):
        self.p, self.n, self.uv, self.sky, self.leaf = [], [], [], [], []

    def corner(self, p, n, uv, sky, leaf=0.0):
        self.p.append(tuple(p)); self.n.append(tuple(np.asarray(n) / np.linalg.norm(n))); self.uv.append(uv); self.sky.append(float(sky)); self.leaf.append(float(leaf))


class Crown(NamedTuple):
    """What the core and the cards of a crown ask of it: `light` (a point, its mass) its normal and the sky it sees there, `flowers` whether the point is in a patch of flowers, `fits`
    where a card may have its middle, `airy` how many of its last masses are heads of flowers: cards alone, without a core, so that they stay light and the green shows between them."""
    centres: np.ndarray
    radii: np.ndarray
    light: Callable
    flowers: Callable = lambda q: False
    fits: Callable = lambda q: True
    airy: int = 0


def tree(kind, centres, radii, crown):
    """The Crown of a kind of land.PLANTS."""
    return Crown(centres, radii, lambda q, k: (normal_at(q, k, centres, radii, crown, ROUND[kind]), sky_at(q, k, centres, radii, crown)))


def inside(point, centres, radii, skip, share):
    """True when the point lies in another mass than `skip`, drawn at `share` of its size."""
    return any(k != skip and (((point - c) / (r * share)) ** 2).sum() < 1.0 for k, (c, r) in enumerate(zip(centres, radii)))


def sky_at(point, k, centres, radii, crown):
    """How much of the sky a point of mass k sees: less on the underside of its mass and low in the crown."""
    in_mass = 0.5 + 0.5 * (point[2] - centres[k][2]) / radii[k][2]
    in_crown = (point[2] - crown["base"]) / (crown["top"] - crown["base"])
    return SHADE[0] + (SHADE[1] - SHADE[0]) * min(max(0.75 * in_mass + 0.35 * in_crown, 0.0), 1.0)


def normal_at(point, k, centres, radii, crown, share):
    """The normal of the crown at a point of mass k: between that of the mass and that of the one ellipsoid round the whole crown (`share` of it: ROUND)."""
    of_mass = (point - centres[k]) / radii[k] ** 2
    half = 0.5 * (crown["top"] - crown["base"])
    of_crown = (point - np.array([0.0, 0.0, crown["base"] + 0.8 * half])) / np.array([crown["r"], crown["r"], half]) ** 2      # (its centre a little low: the top is broad)
    return (1.0 - share) * of_mass / np.linalg.norm(of_mass) + share * of_crown / max(np.linalg.norm(of_crown), 1e-6)


def core(part, crown):
    """The closed cores: a ball of 80 triangles in each mass, 20 in a small one, without the triangles that lie in another."""
    balls = []
    for subdivisions in (1, 2):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
        balls.append([[np.array(v.co) for v in f.verts] for f in bm.faces])
        bm.free()
    centres, radii = crown.centres, crown.radii
    for k, (c, r) in enumerate(zip(centres[:len(centres) - crown.airy], radii)):
        for f in balls[int(max(r) > SMALL)]:
            corners = [c + CORE * r * v for v in f]
            if all(inside(q, centres, radii, k, CORE * 0.97) for q in corners):
                continue
            leaf = 2.0 if crown.flowers(np.mean(corners, axis=0)) else 1.0
            for q in corners:
                normal, sky = crown.light(q, k)
                part.corner(q, normal, (0.0, 0.0), sky, leaf)


def cards(part, look, crown, rng):
    """The cards of leaves: spread evenly over each mass (the golden angle), none where the mass lies in another, each a square that leans off the surface."""
    centres, radii = crown.centres, crown.radii
    leafy, leafy_radii = centres[:len(centres) - crown.airy], radii[:len(centres) - crown.airy]
    storm = np.random.default_rng(len(centres))                                  # its own draws, so the storm does not move a card
    for k, (c, r) in enumerate(zip(centres, radii)):
        area = 4 * math.pi * (((r[0] * r[1]) ** 1.6 + 2 * (r[0] * r[2]) ** 1.6) / 3) ** (1 / 1.6)       # of an ellipsoid (Thomsen)
        head = k >= len(centres) - crown.airy                                    # a small head of flowers: three or four small cards
        side = look["head"] if head else look["card"]
        n = max(3, int(round(look["cover"] * area / side ** 2))) if head else int(round(look["cover"] * area / side ** 2))
        for i in range(n):
            z = 1.0 - 2.0 * (i + 0.5) / n
            a = i * math.pi * (3.0 - math.sqrt(5.0)) + rng.uniform(-0.3, 0.3)
            way = np.array([math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z])
            at = c + 0.93 * r * way
            if (not head and inside(at, leafy, leafy_radii, k, 0.9)) or not crown.fits(at):
                continue
            flower = head or crown.flowers(at)
            column, row = TILES[look["petals"] if flower else look["leaves"]]
            u0, u1 = TILE * column + INSET, TILE * (column + 1) - INSET
            v0, v1 = 1.0 - TILE * (row + 1) + INSET, 1.0 - TILE * row - INSET    # Blender's v goes up, the picture's down (the exporter turns it round)
            leaf = (2.0 if flower else 1.0) + 0.9 * storm.random()
            face = way / r
            face /= np.linalg.norm(face)
            top = np.array([0.0, 0.0, 1.0]) if look["up"] else rng.normal(size=3)
            across = np.cross(top, face)
            if np.linalg.norm(across) < 1e-3:
                across = np.array([1.0, 0.0, 0.0])
            across /= np.linalg.norm(across)
            up = np.cross(face, across)
            lean = math.radians(rng.uniform(*look["tilt"])) * (1 if look["up"] or rng.random() < 0.5 else -1)
            up = up * math.cos(lean) + face * math.sin(lean)                    # the card turned about its own foot: its top stands off the mass
            own = UNEVEN * rng.normal(size=3)
            half = 0.5 * side * rng.uniform(0.85, 1.15)
            corners = [(at - half * across - half * up, (u0, v0)), (at + half * across - half * up, (u1, v0)),
                       (at + half * across + half * up, (u1, v1)), (at - half * across + half * up, (u0, v1))]
            for j in (0, 1, 2, 0, 2, 3):
                q, uv = corners[j]
                normal, sky = crown.light(q, k)
                part.corner(q, normal + own, uv, sky, leaf)


def limb(part, points, radii, sides=7):
    """A round limb along `points` with a radius at each, open at both ends (they lie in the ground, in another limb or in a core). Two pieces that meet share one ring of
    corners, square to the mean of their directions, so a bend has no slit."""
    p = np.array(points, float)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    side = np.cross(p[-1] - p[0], (1.0, 0.0, 0.0) if abs(p[-1, 0] - p[0, 0]) < 0.9 * np.linalg.norm(p[-1] - p[0]) else (0.0, 1.0, 0.0))
    rings = []
    for d in way:
        u = side - (side @ d) * d                      # the same side for every ring, so the limb does not twist
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        rings.append([math.cos(2 * math.pi * k / sides) * u + math.sin(2 * math.pi * k / sides) * v for k in range(sides)])
    for i in range(len(p) - 1):
        low, high = (p[i], radii[i], rings[i]), (p[i + 1], radii[i + 1], rings[i + 1])
        for k in range(sides):
            n = (k + 1) % sides
            for (c, r, ring), j in ((low, k), (low, n), (high, n), (low, k), (high, n), (high, k)):
                part.corner(c + r * ring[j], ring[j], (0.0, 0.0), 0.8)


def trunk(part, kind, centres, crown, rng):
    """The wood: a trunk bent in one curve, closed at the fork, and for a tree with an open crown a limb into each mass."""
    w = land.PLANTS["kinds"][kind]["trunk"]
    if not w:
        return
    low = np.array([0.0, 0.0, -0.3])
    fork = np.array([rng.uniform(-1, 1) * w["bend"], rng.uniform(-1, 1) * w["bend"], w["fork"]])
    knee = np.array([-0.5 * fork[0], 0.4 * fork[1], 0.45 * w["fork"]])
    pull = 2.0 * knee - 0.5 * (low + fork)            # the middle point of the quadratic curve from low to fork that passes the knee half way
    steps = np.linspace(0.0, 1.0, TRUNK_PIECES + 1)
    curve = [(1 - t) ** 2 * low + 2 * t * (1 - t) * pull + t * t * fork for t in steps]
    tip = fork + 0.7 * w["r"] * (fork - pull) / np.linalg.norm(fork - pull)
    limb(part, curve + [tip], list(np.interp(steps, (0.0, 0.5, 1.0), (1.25 * w["r"], 0.95 * w["r"], 0.8 * w["r"]))) + [0.02 * w["r"]])
    for c in centres if w["limbs"] else centres[:1]:
        limb(part, [fork - 0.05 * w["fork"] * np.array([0, 0, 1]), c], [w["r"] * 0.6, w["r"] * 0.3], sides=5)


# ------------------------------------------------------------------------------------------------------- the flowers and the climbers (land.FLOWERS): a wall is y = 0, out is -y
def against(masses, patches=(), wall=True, out=0.30, airy=()):
    """The Crown of masses against a wall or over a box: rows (x, y, z, radius along the wall, out of it, up). `patches`: (x, y, z, radius) of the flowers, `airy`: more masses that are heads of flowers. Its normals are the masses'
    turned by `out` toward the open, so a climber takes the light of its wall with a few lumps; the sky it sees falls toward the wall and under a mass."""
    m = np.array([*masses, *airy], float)
    centres, radii = m[:, :3], m[:, 3:]
    f = np.array(patches, float).reshape(-1, 4)
    open_way = np.array([0.0, -0.85, 0.53]) if wall else np.array([0.0, 0.0, 1.0])

    def light(q, k):
        n = (q - centres[k]) / radii[k] ** 2
        n = (1.0 - out) * n / max(np.linalg.norm(n), 1e-6) + out * open_way
        in_mass = 0.5 + 0.5 * (q[2] - centres[k][2]) / radii[k][2]
        return n, SHADE[0] + (SHADE[1] - SHADE[0]) * min(max(0.35 + 0.65 * in_mass, 0.0), 1.0)

    return Crown(centres, radii, light, lambda q: bool((((f[:, :3] - q) ** 2).sum(axis=1) < f[:, 3] ** 2).any()),
                 (lambda q: q[1] < -0.02) if wall else (lambda q: True), len(airy))


def on_top(masses, picks, share, rng):
    """A patch of flowers on each of the masses `picks`: on its upper and outer side, `share` of its size."""
    out = []
    for k in picks:
        x, y, z, rx, ry, rz = masses[k]
        out.append((x + rng.uniform(-0.3, 0.3) * rx, y - 0.75 * ry, z + 0.45 * rz, share * max(rx, rz)))
    return out


def bougainvillea(wood, rng):
    """A bougainvillea on a wall: a bare twisted stem, then masses that grow wider toward the top and lean out there, most in flower at the crest and few low."""
    s = rng.choice((-1.0, 1.0))
    masses = [(0.10 * s, -0.12, 1.55, 0.28, 0.13, 0.50), (0.02 * s, -0.14, 2.35, 0.36, 0.16, 0.56), (0.30 * s, -0.16, 3.05, 0.48, 0.18, 0.50), (-0.22 * s, -0.17, 3.55, 0.50, 0.19, 0.46),
              (0.80 * s, -0.18, 3.75, 0.58, 0.20, 0.42), (-0.46 * s, -0.19, 4.10, 0.46, 0.21, 0.36), (0.30 * s, -0.24, 4.42, 0.66, 0.25, 0.42), (1.02 * s, -0.21, 4.34, 0.56, 0.23, 0.36),
              # sprays that hang from the crown, thin and unequal
              (1.34 * s, -0.16, 3.72, 0.20, 0.13, 0.52), (-0.84 * s, -0.15, 3.72, 0.17, 0.12, 0.46), (0.66 * s, -0.24, 3.18, 0.17, 0.12, 0.42)]
    masses = [tuple(np.array(m) + rng.uniform(-0.05, 0.05, 6) * (1, 0.2, 1, 1, 0.2, 1)) for m in masses]
    stem = [(0.09 * s * math.sin(0.85 * k), -0.07 - 0.006 * k, 0.28 * k - 0.1) for k in range(17)]
    limb(wood, stem, list(np.linspace(0.055, 0.025, 17)), sides=6)
    return against(masses, on_top(masses, (6, 7), 0.78, rng) + on_top(masses, (3, 1), 0.52, rng) + [(x, y - 0.06, z - 0.12, 0.36) for x, y, z, *_ in masses[8:11]])


def crest(wood, rng):
    """A bougainvillea that comes over the edge of a wall and falls: masses along the edge, and two tongues down the face."""
    s = rng.choice((-1.0, 1.0))
    masses = [(-0.62 * s, -0.12, 0.08, 0.40, 0.24, 0.24), (0.0, -0.18, 0.12, 0.50, 0.30, 0.27), (0.60 * s, -0.12, 0.06, 0.38, 0.24, 0.22), (-0.30 * s, -0.30, -0.28, 0.40, 0.24, 0.32),
              (0.36 * s, -0.24, -0.22, 0.34, 0.21, 0.26), (-0.42 * s, -0.24, -0.66, 0.26, 0.18, 0.28)]
    return against(masses, on_top(masses, (1, 3, 2), 0.80, rng) + on_top(masses, (5,), 0.7, rng))


def geraniums(wood, rng):
    """A box of geraniums, 1 m long: a row of round masses over it, and three thin ones that hang before its front."""
    masses = [(x, rng.uniform(-0.03, 0.03), 0.12 + rng.uniform(-0.02, 0.04), 0.17, 0.16, 0.17) for x in (-0.40, -0.20, 0.01, 0.21, 0.40)]
    for x, long in ((-0.36, 0.20), (-0.02, 0.13), (0.29, 0.24)):                                   # what hangs before the box: thin, of unequal length
        masses.append((x + rng.uniform(-0.05, 0.05), -0.16, 0.05 - 0.5 * long, 0.10, 0.06, 0.6 * long))
    patches = [(x + rng.uniform(-0.03, 0.03), -0.07, 0.27, 0.165) for x in (-0.36, -0.04, 0.31)]
    return against(masses, patches, wall=False)


def geranium(wood, rng):
    """A geranium in a pot: a round head of four masses with three heads of flowers over it."""
    turn = rng.uniform(0, 2 * math.pi)
    ring = [(math.cos(turn + 2.1 * k), math.sin(turn + 2.1 * k)) for k in range(3)]
    masses = [(0.0, 0.0, 0.22, 0.17, 0.17, 0.18)] + [(0.13 * c, 0.13 * s, 0.13, 0.15, 0.15, 0.15) for c, s in ring]
    return against(masses, [(0.13 * c, 0.13 * s, 0.30, 0.13) for c, s in ring], wall=False)


def ivy(wood, rng):
    """Ivy on a wall: thin wide masses that lie on it on a stem, and runners that go out over the bare wall."""
    s = rng.choice((-1.0, 1.0))
    masses = [(0.0, -0.04, 0.22, 0.24, 0.05, 0.26), (-0.30 * s, -0.04, 0.70, 0.38, 0.07, 0.38), (0.36 * s, -0.04, 0.58, 0.28, 0.06, 0.28), (0.12 * s, -0.04, 1.20, 0.44, 0.08, 0.40),
              (-0.50 * s, -0.04, 1.45, 0.30, 0.07, 0.36), (-0.12 * s, -0.04, 1.85, 0.32, 0.07, 0.36), (0.52 * s, -0.04, 1.40, 0.22, 0.06, 0.26)]
    for x, z, way, long in ((-0.55, 1.80, 1.9, 0.75), (-0.10, 2.10, 1.5, 0.60), (0.50, 1.60, 1.2, 0.70), (0.62, 1.10, 0.3, 0.40), (-0.62, 0.95, 2.9, 0.42), (0.45, 0.45, 0.1, 0.45)):
        for k in range(3):                                                       # a runner over the wall: thin masses in a line, with bare wall to each side
            along = (k + 0.5) * long / 3
            r = 0.105 - 0.022 * k
            masses.append((s * (x + along * math.cos(way)), -0.03, z + along * math.sin(way), r + 0.08 * abs(math.cos(way)), 0.045, r + 0.08 * abs(math.sin(way))))
    limb(wood, [(0.02, -0.03, -0.2), (0.05 * s, -0.03, 0.4), (-0.05 * s, -0.03, 1.0)], [0.03, 0.025, 0.02], sides=5)
    return against(masses, out=0.45)


def ivyfall(wood, rng):
    """Ivy that hangs from an edge or a pot: a small head and four strands of unequal length."""
    s = rng.choice((-1.0, 1.0))
    masses = [(0.0, -0.04, 0.05, 0.26, 0.14, 0.12)]
    for x, long in ((-0.20 * s, 0.85), (0.02, 0.55), (0.18 * s, 0.68), (-0.08 * s, 0.38)):
        for k in range(3):                                                       # a strand: three masses, each thinner than the one over it
            part = 0.17 * long
            masses.append((x + 0.03 * k * math.copysign(1.0, x), -0.15 + 0.01 * k, -0.02 - (2 * k + 0.6) * part, 0.105 - 0.026 * k, 0.07 - 0.015 * k, 1.35 * part))
    return against(masses, out=0.45)


def creeper(wood, rng):
    """A tall climber on a blank wall: from a broad foot six fingers of leaves fan out flat over it, each on its own stem and of its own height, with the wall between them. The stems go on under the foot, since the
    ground at a wall falls beside a stair. Rejected: a few
    round masses on two stems, and one closed sheet; both read as a small tree before the wall."""
    s, turn = rng.choice((-1.0, 1.0)), rng.uniform(0.0, 6.0)
    masses = [(s * x, -0.09, z, 0.24, 0.10, r) for x, z, r in ((-0.85, 0.16, 0.18), (-0.52, 0.26, 0.26), (-0.18, 0.32, 0.30), (0.18, 0.30, 0.28), (0.54, 0.24, 0.24), (0.88, 0.14, 0.17))]
    #         where a finger leaves the foot, how far out it goes, its height, half its width
    for k, (x, away, top, wide) in enumerate(((-0.60, -1.10, 2.15, 0.23), (-0.36, -0.66, 3.55, 0.27), (-0.10, -0.12, 2.75, 0.22), (0.14, 0.34, 4.20, 0.29), (0.38, 0.86, 3.25, 0.25), (0.62, 1.02, 1.80, 0.21))):
        top *= rng.uniform(0.93, 1.03)

        def on(f):
            """The place at the part f of the finger: it goes out faster near its tip, in a slow bend."""
            return s * (x + away * f ** 1.5 + 0.09 * math.sin(5.0 * f + turn + 2.0 * k)), 0.3 + (top - 0.3) * f

        n = int(round(top / 0.24))
        for j in range(n):
            f = (j + 0.5) / n
            r = wide * (0.62 + 0.55 * math.sin(math.pi * min(1.25 * f, 1.0)) - 0.42 * f ** 2) * rng.uniform(0.82, 1.12)
            px, pz = on(f)
            masses.append((px + rng.uniform(-0.04, 0.04), -0.05 - 0.10 * r, pz, r, 0.07, 0.19 if r > 0.13 else 0.16))
            if j % 3 == k % 3 and 0.3 < f < 0.9:                                  # a side shoot, so no finger has an even edge
                way = rng.choice((-1.0, 1.0))
                masses.append((px + way * (r + 0.09), -0.05, pz + 0.10, 0.12, 0.055, 0.10))
        limb(wood, [(*on(f)[:1], -0.045, on(f)[1] - (1.7 if f == 0.0 else 0.0)) for f in (0.0, 0.25, 0.5, 0.75, 0.95)], [0.042, 0.034, 0.028, 0.022, 0.012], sides=5)
    return against(masses, out=0.72)


def florets(masses, on, count, size, rng, out=(0.0, -0.75, 0.55)):
    """Small heads of flowers over the masses `on`: `count` on each, spread over the side that looks `out`, with leaves between them."""
    way, more = np.array(out) / np.linalg.norm(out), []
    for k in on:
        x, y, z, *r = masses[k]
        for i in range(count):
            d = way + 0.75 * rng.normal(size=3)
            q = np.array((x, y, z)) + 1.02 * np.array(r) * d / np.linalg.norm(d)
            f = size * rng.uniform(0.75, 1.2)
            more.append((*q, f, f, 0.85 * f))
    return more


def curtain(wood, rng):
    """What falls over the top of a wall: a low head along the edge and strands of unequal length down the face, the longest off the middle, with small heads of flowers near the edge."""
    s = rng.choice((-1.0, 1.0))
    masses = [(x * s, -0.06 + rng.uniform(-0.03, 0.03), 0.07, 0.24, 0.17, rng.uniform(0.12, 0.17)) for x in (-0.78, -0.42, -0.05, 0.33, 0.70)]
    heads = len(masses)
    for x, long in ((-0.88, 0.42), (-0.62, 0.86), (-0.34, 1.22), (-0.06, 0.72), (0.18, 0.98), (0.46, 0.50), (0.72, 0.68), (0.92, 0.28)):
        long *= rng.uniform(0.85, 1.05)
        n = max(2, int(round(long / 0.26)))
        for k in range(n):
            r = 0.155 - 0.075 * k / n
            masses.append((s * (x + 0.02 * k), -0.20 + 0.02 * k / n, 0.02 - (k + 0.5) * long / n, r, 0.10 - 0.03 * k / n, 0.66 * long / n))
    picks = [0, 2, 3] + [k for k in range(heads, len(masses)) if masses[k][2] > -0.6]
    return against(masses, out=0.40, airy=florets(masses, [picks[i] for i in rng.permutation(len(picks))[:9]], 3, 0.055, rng))


def spires(wood, rng):
    """A tuft with upright spikes of flowers over it: low leaves that stand up, and eleven thin spikes of unequal height, each a column of small heads that ends in a point."""
    masses = [(0.0, 0.0, 0.17, 0.21, 0.19, 0.19), (0.20, 0.05, 0.12, 0.17, 0.15, 0.15), (-0.19, -0.05, 0.12, 0.17, 0.15, 0.15)]
    turn, airy = rng.uniform(0, 2 * math.pi), []
    for k in range(11):
        a, r = turn + 2.4 * k, 0.03 + 0.028 * k
        tall = rng.uniform(0.62, 0.88) * (1.0 - 0.022 * k)
        foot, tip = np.array((0.7 * r * math.cos(a), 0.6 * r * math.sin(a), 0.1)), np.array((1.35 * r * math.cos(a), 1.1 * r * math.sin(a), tall))
        limb(wood, [foot, 0.5 * (foot + tip), tip], [0.008, 0.007, 0.004], sides=3)
        for j in range(5):
            f = 0.46 + 0.125 * j
            airy.append((*(foot + f * (tip - foot)), 0.040 - 0.006 * j, 0.040 - 0.006 * j, 0.055))
    return against(masses, wall=False, airy=airy)


def carpet(wood, rng):
    """A mat that spreads over the ground from the foot of a rock: flat masses of unequal size, thin at its rim, small heads of flowers scattered over some of them."""
    masses = [(0.0, 0.0, 0.10, 0.36, 0.30, 0.17)]
    turn = rng.uniform(0, 2 * math.pi)
    for k in range(7):
        a, r = turn + 2.4 * k, 0.24 + 0.055 * k
        w = rng.uniform(0.17, 0.27)
        masses.append((1.1 * r * math.cos(a), 0.72 * r * math.sin(a), 0.05, w, 0.85 * w, rng.uniform(0.08, 0.13)))
    return against(masses, wall=False, airy=florets(masses, (0, 0, 2, 5, 6), 4, 0.05, rng, out=(0.0, -0.2, 1.0)))


CLIMBERS = dict(bougainvillea=bougainvillea, crest=crest, geraniums=geraniums, geranium=geranium, ivy=ivy, ivyfall=ivyfall, creeper=creeper, curtain=curtain, spires=spires, carpet=carpet)


# ---------------------------------------------------------------------------------------------------------------------------------- into Blender, and out
def add_object(name, parts):
    """One object with a material for each part that has triangles, its corner normals and its two sets of coordinates."""
    used = [(m, p) for m, p in parts if p.p]
    corners = [q for _m, p in used for q in p.p]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], [(k, k + 1, k + 2) for k in range(0, len(corners), 3)])
    for m, _p in used:
        mesh.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    mesh.polygons.foreach_set("material_index", [i for i, (_m, p) in enumerate(used) for _ in range(len(p.p) // 3)])
    mesh.uv_layers.new(name="leaf").data.foreach_set("uv", [x for _m, p in used for uv in p.uv for x in uv])
    mesh.uv_layers.new(name="sky").data.foreach_set("uv", [x for _m, p in used for s, leaf in zip(p.sky, p.leaf) for x in (s, leaf)])
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.normals_split_custom_set([n for _m, p in used for n in p.n])
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    return len(mesh.polygons)


def written(kind, i, wood, solid, leaves):
    total = add_object("%s_%d" % (kind, i), (("wood", wood), ("core", solid), ("leaves", leaves)))
    print("plants: %s_%d  %d triangles (%d cards)" % (kind, i, total, len(leaves.p) // 6))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for kind, plant in land.PLANTS["kinds"].items():
        for i in range(1, plant["shapes"] + 1):
            rng = np.random.default_rng([i, *map(ord, kind)])
            wood, solid, leaves = Part(), Part(), Part()
            centres, radii = fitted(MASSES[kind](rng), plant["crown"])
            trunk(wood, kind, centres, plant["crown"], rng)
            crown = tree(kind, centres, radii, plant["crown"])
            core(solid, crown)
            cards(leaves, dict(CARDS[kind], leaves=kind), crown, rng)
            written(kind, i, wood, solid, leaves)
    for kind, plant in land.FLOWERS["kinds"].items():
        for i in range(1, plant["shapes"] + 1):
            rng = np.random.default_rng([i, *map(ord, kind)])
            wood, solid, leaves = Part(), Part(), Part()
            crown = CLIMBERS[kind](wood, rng)
            core(solid, crown)
            cards(leaves, CARDS[kind], crown, rng)
            written(kind, i, wood, solid, leaves)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_normals=True, export_texcoords=True, export_materials="EXPORT", export_yup=True)
    print("plants: %s, %.0f KB" % (os.path.relpath(OUT, ROOT), os.path.getsize(OUT) / 1024))


main()
