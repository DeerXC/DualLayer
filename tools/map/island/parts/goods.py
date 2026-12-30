"""The goods of the fair and what they lie in: trays, crates, baskets, fish, fruit, loaves, nets, pots, cloth (docs/DESIGN.md 6.5).

A thing is known by its own outline and by one rich heap of it: a tray of fish on ice, a crate of apples. Each function draws one thing in a frame of its own
(`At`), and nothing here is solid: what stops the body is the box of the stall, the table or the crate, which its caller keeps as a collider. The colours of
fruit and flowers are of the role flower and those of cloth of the role trim, the two that keep the most chroma (island/palette.py): under the cap of the
other roles an orange was a grey stone.
"""
import math
from contextlib import nullcontext

import numpy as np

from .blocks import tone
from ..mesh import LANTERN, P, below

PLANK, CRATE, CRATE_BLUE = (0.62, 0.45, 0.30), (0.66, 0.50, 0.33), (0.44, 0.56, 0.62)     # the counter's boards; the crates' raw wood and the faded blue of the fish crates
WICKER, SACK, ROPE = (0.72, 0.56, 0.33), (0.78, 0.68, 0.50), (0.80, 0.68, 0.48)
ICE, SILVER = (0.90, 0.95, 0.97), (0.86, 0.90, 0.90)
FISH = ((0.24, 0.40, 0.54), (0.84, 0.40, 0.32), (0.36, 0.48, 0.44))                        # the backs of a mackerel, a red mullet and a bream
APPLE, ORANGE, LEMON, PLUM, TOMATO = (0.80, 0.18, 0.14), (0.95, 0.54, 0.12), (0.95, 0.84, 0.24), (0.46, 0.20, 0.40), (0.86, 0.24, 0.14)
LEAF, CABBAGE = (0.34, 0.54, 0.24), (0.54, 0.70, 0.34)
CRUST, CRUMB, CHEESE = (0.80, 0.52, 0.24), (0.90, 0.76, 0.50), (0.94, 0.78, 0.36)
GLASS_FLOATS = ((0.26, 0.56, 0.54), (0.34, 0.60, 0.42), (0.30, 0.48, 0.66))                 # the blown glass floats of the nets
CASK = (0.5, 0.36, 0.24)     # the staves of a barrel
CORK, NET, TANNED = (0.84, 0.50, 0.26), (0.34, 0.44, 0.40), (0.46, 0.36, 0.26)     # corks; a net, and one tanned with bark
GLAZE = ((0.24, 0.44, 0.62), (0.88, 0.84, 0.74), (0.74, 0.44, 0.28))                        # the potter's: blue, white, bare clay
BLOOMS = ((0.90, 0.40, 0.52), (0.95, 0.78, 0.30), (0.90, 0.88, 0.84), (0.62, 0.42, 0.74))
LAMP_PAPER = (1.0, 0.82, 0.48)                                                # a lantern's paper with the light in it: the yellow of the street lamps' glass
BLUE, RED, CREAM, GOLD = (0.22, 0.42, 0.58), (0.80, 0.24, 0.20), (0.95, 0.89, 0.74), (0.92, 0.70, 0.24)


def shade(colour, rng):
    """The colour or a darker shade of it: things of one kind differ a little, and each shade is a material of the town file, which holds 1024."""
    return tone(colour, (0.88, 1.04)[rng.integers(2)])


class At:
    """A frame in the island's axes: u along, v back, w up from `o`, turned by `ang` about w and then tipped by `tilt` about u (its back up)."""

    def __init__(self, mesh, o, ang=0.0, tilt=0.0, axes=None):
        c, s, ct, st = math.cos(ang), math.sin(ang), math.cos(tilt), math.sin(tilt)
        turn = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]) @ np.array([[1.0, 0.0, 0.0], [0.0, ct, -st], [0.0, st, ct]])
        self.mesh, self.o, self.axes = mesh, np.asarray(o, float), turn if axes is None else axes @ turn

    def sub(self, u, v, w, ang=0.0, tilt=0.0):
        return At(self.mesh, self.pt(u, v, w), ang, tilt, self.axes)

    def hung(self, u, v, w):
        """The frame of a thing that hangs with its u up and its w toward the front (a fish by its tail)."""
        return At(self.mesh, self.pt(u, v, w), axes=self.axes @ np.array([[0.0, -1.0, 0.0], [0.0, 0.0, -1.0], [1.0, 0.0, 0.0]]))

    def pt(self, u, v, w):
        return tuple(self.o + self.axes @ np.array([u, v, w], float))

    def quad(self, role, a, b, c, d, col):
        with self.mesh.part(role, False):
            self.mesh.quad(self.pt(*a), self.pt(*b), self.pt(*c), self.pt(*d), col)

    def tri(self, role, a, b, c, col):
        with self.mesh.part(role, False):
            self.mesh.tri(self.pt(*a), self.pt(*b), self.pt(*c), col)

    def box(self, role, u0, u1, v0, v1, w0, w1, col):
        p = [(u, v, w) for w in (w0, w1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (0, 3, 2, 1)):
            self.quad(role, *(p[k] for k in f), col)

    def bar(self, role, a, b, r, col, n=5, r1=None):
        with self.mesh.part(role, False):
            self.mesh.tube(self.pt(*a), self.pt(*b), r, r if r1 is None else r1, col, n=n)

    def line(self, role, points, r, col, n=5):
        """mesh.Mesh.line in this frame, each stretch closed at its ends."""
        with self.mesh.part(role, False):
            self.mesh.line([self.pt(*p) for p in points], r, col, n=n, cap=True)

    def lathe(self, role, u, v, profile, col, n=10):
        """A turned thing about the upright at (u, v): `profile` its (radius, height) from the foot up."""
        ring = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
        for (r0, w0), (r1, w1) in zip(profile, profile[1:]):
            for (c0, s0), (c1, s1) in zip(ring, ring[1:]):
                a, b, c, d = (u + r0 * c0, v + r0 * s0, w0), (u + r0 * c1, v + r0 * s1, w0), (u + r1 * c1, v + r1 * s1, w1), (u + r1 * c0, v + r1 * s0, w1)
                if r1 < 1e-6:
                    self.tri(role, a, b, c, col)
                elif r0 < 1e-6:
                    self.tri(role, a, c, d, col)
                else:
                    self.quad(role, a, b, c, d, col)

    def ball(self, role, u, v, w, size, col, n=8, turn=0.0):
        """The upper part of an egg of half sizes `size` about (u, v, w), which lies in a heap: its underside is not seen and not made."""
        c, s = math.cos(turn), math.sin(turn)
        rows = [[(u + size[0] * ch * math.cos(a) * c - size[1] * ch * math.sin(a) * s, v + size[0] * ch * math.cos(a) * s + size[1] * ch * math.sin(a) * c, w + size[2] * sh)
                 for a in (2 * math.pi * k / n for k in range(n + 1))] for ch, sh in ((math.cos(e), math.sin(e)) for e in (-0.5, 0.1, 0.65))]
        for low, high in zip(rows, rows[1:]):
            for k in range(n):
                self.quad(role, low[k], low[k + 1], high[k + 1], high[k], col)
        for k in range(n):
            self.tri(role, rows[-1][k], rows[-1][k + 1], (u, v, w + size[2]), col)


# ---------------------------------------------------------------------------------------------------- what the goods lie in

def tray(at, wide, deep, high, wood, bed):
    """A shallow tray about the middle of its foot: four rims and the bed the goods lie on."""
    u, v, t = 0.5 * wide, 0.5 * deep, 0.02
    at.box('trim', -u + t, u - t, -v + t, v - t, 0.0, 0.5 * high, bed)
    for s in (-1, 1):
        at.box('wood', -u, u, *sorted((s * v, s * (v - t))), 0.0, high, wood)
        at.box('wood', *sorted((s * u, s * (u - t))), -v, v, 0.0, high, tone(wood, 0.88))


def open_crate(at, wide, deep, high, wood, rng, slats=3):
    """An open crate of slats round four corner posts, its inside dark."""
    u, v, t, step = 0.5 * wide, 0.5 * deep, 0.02, high / slats
    at.box('wood', -u + t, u - t, -v + t, v - t, 0.0, 0.7 * high, tone(wood, 0.4))
    for k in range(slats):
        w0, w1 = k * step + 0.012, (k + 1) * step - 0.012
        for s in (-1, 1):
            at.box('wood', -u, u, *sorted((s * v, s * (v - t))), w0, w1, shade(wood, rng))
            at.box('wood', *sorted((s * u, s * (u - t))), -v, v, w0, w1, shade(wood, rng))
    for su in (-1, 1):
        for sv in (-1, 1):
            at.box('wood', *sorted((su * (u + 0.006), su * (u - 0.05))), *sorted((sv * (v + 0.006), sv * (v - 0.05))), 0.0, high + 0.012, tone(wood, 0.7))


def basket(at, r, high, handle=False):
    """A round basket of three woven bands, wider at its rim."""
    for k in range(3):
        a, b = 0.8 + 0.2 * k / 3, 0.8 + 0.2 * (k + 1) / 3
        at.lathe('wood', 0.0, 0.0, ((a * r, k * high / 3), (b * r + 0.008, (k + 0.85) * high / 3), (b * r - 0.004, (k + 1) * high / 3)), tone(WICKER, (0.8, 1.0)[k % 2]), n=12)
    at.lathe('wood', 0.0, 0.0, ((r + 0.02, high - 0.02), (r + 0.02, high + 0.02), (r - 0.03, high + 0.02), (r - 0.03, 0.75 * high), (0.0, 0.75 * high)), tone(WICKER, 0.8), n=12)
    if handle:
        arc = [(r * math.cos(a), 0.0, high + 1.1 * r * math.sin(a)) for a in np.linspace(0.0, math.pi, 7)]
        at.line('wood', arc, 0.014, tone(WICKER, 0.8), n=4)


def sack(at, r, high, fill, role='flower'):
    """A sack with its neck rolled down round what it holds."""
    at.lathe('cloth', 0.0, 0.0, ((0.86 * r, 0.0), (1.08 * r, 0.3 * high), (0.94 * r, 0.8 * high)), SACK, n=9)
    at.lathe('cloth', 0.0, 0.0, ((1.04 * r, 0.74 * high), (1.1 * r, 0.86 * high), (0.98 * r, high), (0.8 * r, 0.94 * high)), tone(SACK, 1.08), n=9)
    at.ball(role, 0.0, 0.0, 0.88 * high, (0.86 * r, 0.86 * r, 0.24 * high), fill, n=9)


# ---------------------------------------------------------------------------------------------------- the goods

def heap(at, wide, deep, w, r, colours, rng, leaves=0.0, layers=2, long=1.0):
    """Fruit heaped on a bed `wide` by `deep` at height w: rows set close, each layer on the gaps of the one under it; `long`: a lemon is longer than wide."""
    for layer in range(layers):
        au, av = 0.5 * wide - r * (1.0 + 1.1 * layer), 0.5 * deep - r * (1.0 + 1.1 * layer)
        nu, nv = max(1, int(round(2 * au / (1.9 * r * long)))) if au > 0 else 0, max(1, int(round(2 * av / (1.9 * r)))) if av > 0 else 0
        for i in range(nu + 1 if nu else 0):
            for j in range(nv + 1 if nv else 0):
                u, v = -au + 2 * au * i / nu + rng.uniform(-0.12, 0.12) * r, -av + 2 * av * j / nv + rng.uniform(-0.12, 0.12) * r
                size = r * rng.uniform(0.92, 1.08)
                top = w + 0.6 * r + 0.85 * r * layer
                at.ball('flower', u, v, top, (size * long, size, size * 0.95), shade(colours[rng.integers(len(colours))], rng), n=7, turn=rng.uniform(0, 3) if long > 1 else 0.0)
                if rng.random() < leaves:
                    a, z = rng.uniform(0, 2 * math.pi), top + 0.92 * r
                    d, e = (1.5 * r * math.cos(a), 1.5 * r * math.sin(a)), (-0.45 * r * math.sin(a), 0.45 * r * math.cos(a))
                    at.quad('foliage', (u, v, z), (u + 0.5 * d[0] + e[0], v + 0.5 * d[1] + e[1], z + 0.4 * r), (u + d[0], v + d[1], z + 0.1 * r), (u + 0.5 * d[0] - e[0], v + 0.5 * d[1] - e[1], z + 0.4 * r), LEAF)


def fish(at, long, back, belly=SILVER):
    """A fish on its side, its head toward -u: the dark back, the silver belly, a forked tail, an eye. Its flank swells to a ridge along the middle."""
    L, H = long, 0.15 * long
    line = ((-0.5, 0.0, 0.0), (-0.38, 0.5, 0.55), (-0.16, 0.95, 0.9), (0.08, 0.85, 0.8), (0.28, 0.35, 0.4), (0.36, 0.16, 0.2))      # along the fish: half its height, the swell of its flank
    for (a, ha, sa), (b, hb, sb) in zip(line, line[1:]):
        mid = [(a * L, -0.15 * ha * H, 0.75 * sa * H), (b * L, -0.15 * hb * H, 0.75 * sb * H)]
        at.quad('trim', mid[0], mid[1], (b * L, hb * H, 0.0), (a * L, ha * H, 0.0), back)
        at.quad('trim', mid[0], mid[1], (b * L, -hb * H, 0.0), (a * L, -ha * H, 0.0), belly)
    for s in (-1, 1):
        at.tri('trim', (0.34 * L, 0.0, 0.1 * H), (0.5 * L, s * 0.8 * H, 0.05 * H), (0.44 * L, 0.0, 0.05 * H), tone(back, 0.8))
        at.tri('trim', (0.34 * L, s * 0.16 * H, 0.1 * H), (0.5 * L, s * 0.8 * H, 0.05 * H), (0.34 * L, 0.0, 0.1 * H), tone(back, 0.8))
    at.tri('trim', (-0.1 * L, 0.85 * H, 0.05 * H), (0.1 * L, 0.85 * H, 0.05 * H), (0.1 * L, 1.35 * H, 0.05 * H), tone(back, 0.8))                       # the fin on its back
    at.box('trim', -0.41 * L, -0.38 * L, 0.10 * H, 0.32 * H, 0.0, 0.66 * H, (0.10, 0.10, 0.12))


def fish_row(at, wide, deep, w, kind, rng):
    """A tray's bed of fish side by side, their heads to the front, one lying over the next."""
    n, long = int(wide / 0.085), min(0.94 * deep, 0.42)
    for k in range(n):
        u = -0.5 * wide + (k + 0.5) * wide / n
        fish(at.sub(u, rng.uniform(-0.02, 0.02), w + 0.012 * (k % 3), math.pi / 2 + rng.uniform(-0.1, 0.1)), long * rng.uniform(0.92, 1.0), shade(FISH[kind], rng))


def ice(at, wide, deep, w, rng):
    """Broken ice round the fish: blunt lumps along the front and the back of the tray."""
    for k in range(int(wide / 0.07)):
        for s in (-1, 1):
            at.ball('cloth', -0.5 * wide + 0.035 + 0.07 * k, s * (0.5 * deep - 0.03), w, (0.045, 0.035, rng.uniform(0.02, 0.045)), ICE, n=5, turn=rng.uniform(0, 3))


def loaf(at, long, wide, rng):
    """A long loaf with three cuts across its crust."""
    at.ball('flower', 0.0, 0.0, 0.3 * wide, (0.5 * long, 0.5 * wide, 0.42 * wide), shade(CRUST, rng), n=10)
    for k in (-1, 0, 1):
        at.box('flower', k * 0.22 * long - 0.012, k * 0.22 * long + 0.012, -0.24 * wide, 0.24 * wide, 0.6 * wide, 0.735 * wide - 0.03 * wide * abs(k), CRUMB)


def cheese(at, r, high, cut=True):
    """A wheel of cheese with a wedge out of it: the pale inside shows between the rind."""
    n = 14
    for k in range(3 if cut else 0, n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p, q = (r * math.cos(a), r * math.sin(a)), (r * math.cos(b), r * math.sin(b))
        at.quad('trim', (*p, 0.0), (*q, 0.0), (*q, high), (*p, high), tone(CHEESE, 0.82))
        at.tri('trim', (0.0, 0.0, high), (*p, high), (*q, high), CHEESE)
    for a in (2 * math.pi * 3 / n, 0.0) if cut else ():
        at.quad('trim', (0.0, 0.0, 0.0), (r * math.cos(a), r * math.sin(a), 0.0), (r * math.cos(a), r * math.sin(a), high), (0.0, 0.0, high), CREAM)


def cabbage(at, r):
    """A cabbage: a pale heart in a ring of loose leaves."""
    at.ball('foliage', 0.0, 0.0, 0.5 * r, (0.78 * r, 0.78 * r, 0.8 * r), CABBAGE, n=8)
    for k in range(6):
        a = 2 * math.pi * k / 6
        c, s = math.cos(a), math.sin(a)
        at.quad('foliage', (0.35 * r * c, 0.35 * r * s, 0.05), (0.9 * r * c - 0.55 * r * s, 0.9 * r * s + 0.55 * r * c, 0.5 * r), (1.15 * r * c, 1.15 * r * s, 0.95 * r), (0.9 * r * c + 0.55 * r * s, 0.9 * r * s - 0.55 * r * c, 0.5 * r), tone(LEAF, 1.04))


def carrots(at, n, rng):
    """A bunch of carrots, their leaves toward the back."""
    for k in range(n):
        u = 0.045 * (k - 0.5 * (n - 1))
        at.bar('flower', (u, 0.06, 0.03 + 0.02 * (k % 2)), (0.5 * u, -0.16, 0.02), 0.026, ORANGE, n=6, r1=0.005)
        for s in (-1, 1):
            at.tri('foliage', (u, 0.05, 0.03), (u + s * 0.07 + rng.uniform(-0.02, 0.02), 0.24, 0.08), (u + s * 0.01, 0.22, 0.05), LEAF)


def jug(at, high, col):
    """A jug with its handle."""
    at.lathe('trim', 0.0, 0.0, ((0.2 * high, 0.0), (0.34 * high, 0.28 * high), (0.3 * high, 0.55 * high), (0.16 * high, 0.78 * high), (0.22 * high, high), (0.16 * high, high), (0.0, 0.8 * high)), col)
    arc = [(0.16 * high + 0.24 * high * math.sin(a), 0.0, 0.62 * high - 0.3 * high * math.cos(a) + 0.02) for a in np.linspace(0.3, 2.8, 5)]
    at.line('trim', arc, 0.035 * high, col)


def bowl(at, r, col, fill=None):
    """A bowl, with `fill` in it to a finger under the rim."""
    at.lathe('trim', 0.0, 0.0, ((0.45 * r, 0.0), (0.85 * r, 0.3 * r), (r, 0.62 * r), (0.9 * r, 0.62 * r), (0.8 * r, 0.42 * r)), col)
    at.lathe('flower', 0.0, 0.0, ((0.84 * r, 0.46 * r), (0.0, 0.5 * r)), fill or tone(col, 0.7))


def plate(at, r, col=(0.93, 0.91, 0.86)):
    at.lathe('cloth', 0.0, 0.0, ((0.6 * r, 0.0), (r, 0.02), (0.72 * r, 0.012), (0.0, 0.012)), col, n=14)


def barrel(at):
    """A barrel of 0.84 m about the middle of `at`: the staves wider in the middle, the heads under their ends, four hoops."""
    at.lathe('wood', 0.0, 0.0, ((0.0, -0.36), (0.27, -0.36), (0.27, -0.42), (0.295, -0.42), (0.33, 0.0), (0.295, 0.42), (0.27, 0.42), (0.27, 0.36), (0.0, 0.36)), CASK, n=18)
    for h in (-0.37, -0.20, 0.15, 0.32):
        at.lathe('iron', 0.0, 0.0, ((0.338 - 0.083 * abs(h), h), (0.338 - 0.083 * abs(h + 0.05), h + 0.05)), P['dark'], n=18)


def coil(at, r, turns, thick, col=ROPE, flat=False):
    """A rope laid in rings, each a little inside the one under it; `flat`: each inside the last on the ground, round enough to be seen from above."""
    for t in range(turns):
        q, up = (r - 2.05 * thick * t, 0.0) if flat else (r - 0.35 * thick * t, 1.7 * t)
        ring = [(q * math.cos(a), q * math.sin(a), thick * (1.0 + up)) for a in np.linspace(0.3 * t, 0.3 * t + 2 * math.pi, 25 if flat else 13)]
        at.line('cloth', ring, thick, tone(col, (1.0, 0.88)[t % 2]))


def heaped_net(mesh, at, way, size, rng, colour, cork, every=0.15):
    """A net in a low heap at the point `at`: a mound in folds, half as long and half as wide as `size` says and so high, turned by `way`; the meshes over it as two families of cords,
    one `every` part of its radius, and its head rope round the foot with the corks on it. All of it is of the role wood: tanned cord, brown at night as planks are."""
    turns, rings = 28, 5
    long, wide, high = size
    ca, sa = math.cos(way), math.sin(way)

    def point(f, a, up=0.0):
        """The point of the mound at the share f of its radius and the angle a: folds run down it, deeper toward the foot."""
        edge = 1.0 + 0.10 * math.sin(3 * a + 1.0) + 0.05 * math.sin(7 * a)
        u, v = long * f * edge * math.cos(a), wide * f * edge * math.sin(a)
        return (at[0] + u * ca - v * sa, at[1] + u * sa + v * ca, at[2] + 0.02 + up + high * (1.0 - f ** 2.2) * (1.0 + 0.22 * f * math.sin(9 * a + 4 * f)))
    step = 2 * math.pi / turns
    with mesh.part('wood', False):
        for r in range(rings):
            f0, f1 = r / rings, (r + 1) / rings
            for k in range(turns):
                a, b = k * step, (k + 1) * step
                mesh.quad(point(f0, a), point(f1, a), point(f1, b), point(f0, b), tone(colour, 0.45))
        for d in np.arange(-0.9, 0.95, every):                                   # the cords: straight lines over the mound both ways, so that the meshes cross its top too
            reach = math.sqrt(max(1.0 - d * d, 0.0))
            for turn in (0.6, 0.6 + math.pi / 2):
                line = [(d * math.cos(turn) - e * math.sin(turn), d * math.sin(turn) + e * math.cos(turn)) for e in np.linspace(-reach, reach, 9)]
                mesh.line([point(math.hypot(u, v), math.atan2(v, u), 0.012) for u, v in line], 0.007, tone(colour, 1.25), n=3)
        for k in range(turns):
            mesh.tube(point(1.03, k * step, 0.01), point(1.03, (k + 1) * step, 0.01), 0.014, 0.014, tone(colour, 1.4), n=4, cap=False)
            if k % 3 == 0:
                mesh.blob(np.array(point(1.03, k * step, 0.025)), 0.045, 0.8, cork, rng, colvar=0.05)


def net(at, wide, long, sag=0.1, mesh_size=0.09, floats=0, colour=NET):
    """A net that hangs from the line from (-wide/2, 0, 0) to (wide/2, 0, 0): its cords cross in diamonds, corks along its head."""
    n, m = int(wide / mesh_size), int(long / mesh_size)

    def knot(i, j):
        s, t = i / n, j / m
        return (-0.5 * wide + wide * s, 0.03 * math.sin(9.0 * s + 2.0 * t), -sag * 4 * s * (1 - s) - long * t * (1.0 - 0.10 * math.sin(7.0 * s) ** 2))
    for i in range(n):
        for j in range(m):
            a, b = ((i, j), (i + 1, j + 1)) if (i + j) % 2 == 0 else ((i + 1, j), (i, j + 1))
            at.bar('cloth', knot(*a), knot(*b), 0.005, colour, n=3)
    at.line('cloth', [knot(i, 0) for i in range(n + 1)], 0.012, ROPE, n=4)
    for k in range(floats):
        u, v, w = knot((k + 0.5) * n / floats, 0)
        at.ball('flower', u, v, w - 0.015, (0.055, 0.04, 0.045), CORK, n=7)


def glass_float(at, r, col):
    """A blown glass float in the net of cord that ties it."""
    at.lathe('trim', 0.0, 0.0, [(r * math.sin(a), r - r * math.cos(a)) for a in np.linspace(0.0, math.pi, 7)], col, n=10)
    at.ball('cloth', -0.35 * r, -0.62 * r, 1.45 * r, (0.17 * r, 0.12 * r, 0.17 * r), (0.96, 0.98, 0.97), n=6)                                      # the light on it
    for turn in (0.0, math.pi / 2):
        ring = [(1.03 * r * math.sin(a) * math.cos(turn), 1.03 * r * math.sin(a) * math.sin(turn), r - 1.03 * r * math.cos(a)) for a in np.linspace(0.0, 2 * math.pi, 13)]
        at.line('cloth', ring, 0.05 * r, ROPE, n=3)


def bouquet(at, r, col, rng):
    """Cut flowers in a pail: leaves spread over its rim, blooms in a dome over them."""
    at.lathe('iron', 0.0, 0.0, ((0.62 * r, 0.0), (0.85 * r, 1.5 * r), (0.9 * r, 1.5 * r), (0.9 * r, 1.6 * r), (0.0, 1.5 * r)), (0.60, 0.64, 0.66), n=10)
    for k in range(9):
        a = 2 * math.pi * k / 9
        c, s = math.cos(a), math.sin(a)
        at.quad('foliage', (0.3 * r * c, 0.3 * r * s, 1.5 * r), (0.9 * r * c - 0.3 * r * s, 0.9 * r * s + 0.3 * r * c, 2.2 * r), (1.5 * r * c, 1.5 * r * s, 2.3 * r), (0.9 * r * c + 0.3 * r * s, 0.9 * r * s - 0.3 * r * c, 2.2 * r), shade(LEAF, rng))
    for k in range(13):
        a, q = 2.4 * k, 1.15 * r * math.sqrt(k / 13)
        at.ball('flower', q * math.cos(a), q * math.sin(a), 2.9 * r - 0.7 * q * q / r, (0.27 * r, 0.27 * r, 0.22 * r), shade(col, rng), n=6)


def garland(at, line, rng, blooms=BLOOMS, every=0.085):
    """A rope of leaves with a flower every `every` metres, along the points of `line`. Its leaves stand off on all sides, for a thin rope with flowers
    alone reads as a string of beads."""
    line = np.asarray(line, float)
    far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])

    def place(d):
        return np.array([np.interp(d, far, line[:, j]) for j in range(3)])
    at.line('foliage', [tuple(p) for p in line], 0.017, tone(LEAF, 0.7), n=4)
    for k, d in enumerate(np.arange(0.01, far[-1], every / 7)):
        o, along = place(d), place(d + 0.02) - place(d - 0.02)
        along /= max(np.linalg.norm(along), 1e-9)
        out = np.cross(along, (math.cos(2.4 * k), math.sin(2.4 * k), 0.35))
        out /= max(np.linalg.norm(out), 1e-9)
        tip, side = 0.050 * out + 0.034 * along, 0.019 * np.cross(out, along)
        at.quad('foliage', tuple(o), tuple(o + 0.5 * tip + side), tuple(o + tip), tuple(o + 0.5 * tip - side), shade(LEAF, rng))
    for d in np.arange(0.5 * every, far[-1], every):                          # by hand: no two flowers of one size, no order in their colours
        u, v, w = place(d + rng.uniform(-0.2, 0.2) * every)
        r = rng.uniform(0.025, 0.037)
        at.ball('flower', u, v - 0.014, w + 0.004, (r, 0.85 * r, r), blooms[rng.integers(len(blooms))], n=7)


def straw_hat(at, r):
    """A straw hat on its brim, with a ribbon."""
    at.lathe('cloth', 0.0, 0.0, ((r, 0.0), (0.98 * r, 0.012), (0.55 * r, 0.022), (0.50 * r, 0.09), (0.40 * r, 0.115), (0.0, 0.12)), (0.90, 0.78, 0.50), n=16)
    at.lathe('trim', 0.0, 0.0, ((0.57 * r, 0.020), (0.545 * r, 0.052)), BLUE, n=16)


def cloth_pile(at, wide, deep, colours, thick=0.045):
    """Folded cloth in a pile, each piece a little off the one under it."""
    for k, col in enumerate(colours):
        off = 0.012 * (k % 3 - 1)
        at.box('trim', -0.5 * wide + off, 0.5 * wide + off, -0.5 * deep - off, 0.5 * deep - off, k * thick, (k + 0.86) * thick, col)
        at.box('trim', -0.5 * wide + off + 0.004, 0.5 * wide + off - 0.004, -0.5 * deep - off + 0.01, 0.5 * deep - off, (k + 0.86) * thick, (k + 1) * thick, tone(col, 0.7))


def bolt(at, long, r, col):
    """A bolt of cloth on its side, its end showing the roll."""
    at.bar('trim', (-0.5 * long, 0.0, r), (0.5 * long, 0.0, r), r, col, n=12)
    for s in (-1, 1):
        for k, share in enumerate((0.72, 0.4)):
            at.bar('trim', (s * 0.5 * long, 0.0, r), (s * (0.5 * long + 0.003 * (k + 1)), 0.0, r), share * r, (tone(col, 0.7), CREAM)[k], n=12)


def barrel_lantern(at, r, col=LAMP_PAPER, long=1.25, lit=False, hangs=False):
    """A lantern of coloured paper hung from the frame's origin: a barrel between two dark rings, a tassel. `lit`: its paper shines (a glass of the lamps, no light of its own); `hangs`: it swings in the wind."""
    h = 2 * r * long
    with at.mesh.hung(LANTERN, None, below(at.pt(0.0, 0.0, 0.0))) if hangs else nullcontext():
        at.bar('iron', (0.0, 0.0, 0.0), (0.0, 0.0, -0.12), 0.006, P['dark'], n=3)
        shape = [(0.5, 0.0), (0.86, 0.16), (1.0, 0.38), (1.0, 0.62), (0.86, 0.84), (0.5, 1.0)]
        for (a, s), (b, t) in zip(shape, shape[1:]):
            at.lathe('lit' if lit else 'trim', 0.0, 0.0, ((a * r, -0.12 - h * (1.0 - s)), (b * r, -0.12 - h * (1.0 - t))), col, n=12)
        for w in (-0.12, -0.12 - h):
            at.lathe('iron', 0.0, 0.0, ((0.52 * r, w - 0.015), (0.52 * r, w + 0.015), (0.0, w + 0.015)), P['dark'], n=12)
        at.bar('trim', (0.0, 0.0, -0.13 - h), (0.0, 0.0, -0.24 - h), 0.012, GOLD, n=4, r1=0.02)


def sewn(a, b, reach=0.35):
    """As `below` a line from a to b, for a cloth whose ends are sewn to the next one: held at them, whole from `reach` metres on."""
    under, a, b = below(a, b), np.asarray(a, float), np.asarray(b, float)
    return lambda p: under(p) * min(1.0, math.dist(p[:2], a[:2]) / reach, math.dist(p[:2], b[:2]) / reach)


def valance(at, wide, long, count, colours, parts=4, hangs=None, corners=False):
    """Cloth in `count` round scallops along a board or an awning, from u -wide/2 to wide/2 at the frame's origin, `long` at the middle of each. `hangs`: CLOTH or BACKED (mesh.py), it moves in the wind;
    `corners`: its ends are sewn to the cloth round the corner."""
    a, b, way = at.pt(-0.5 * wide, 0.0, 0.0), at.pt(0.5 * wide, 0.0, 0.0), at.axes @ np.array([0.0, -1.0, 0.0])
    with at.mesh.hung(hangs, way, (sewn if corners else below)(a, b)) if hangs else nullcontext():
        for k in range(count):
            for j in range(parts):
                f0, f1 = j / parts, (j + 1) / parts
                (u0, d0), (u1, d1) = ((-0.5 * wide + wide * (k + f) / count, long * (0.45 + 0.55 * math.sin(math.pi * f))) for f in (f0, f1))
                out0, out1 = -0.03 * math.sin(math.pi * f0), -0.03 * math.sin(math.pi * f1)
                at.quad('trim', (u0, 0.0, 0.0), (u1, 0.0, 0.0), (u1, out1, -d1), (u0, out0, -d0), colours[k % len(colours)])


def card(at, col=(0.95, 0.93, 0.86)):
    """A price card on a stick, its writing two strokes."""
    at.bar('wood', (0.0, 0.0, -0.08), (0.0, 0.0, 0.1), 0.006, tone(PLANK, 0.7), n=3)
    at.box('cloth', -0.065, 0.065, -0.006, 0.0, 0.08, 0.18, col)
    at.box('cloth', -0.045, 0.03, -0.009, -0.006, 0.14, 0.155, (0.18, 0.16, 0.2))
    at.box('trim', -0.045, 0.045, -0.009, -0.006, 0.10, 0.12, RED)
