"""What makes the lock keeper's hut the fish shop of the quay (docs/DESIGN.md 5.2, 6.12; spec.HUT shop): an awning over the window and the door of its east wall on
one wooden pole and one stay of iron, a bench of fish on ice under the window, and a wooden fish as long as a man over the water side of the corner, seen against the
sky from the whole west quay.

Drawn by the generator and not baked with the hut: the awning, the fish and the trays are those of the stalls (parts/goods.py), so the shop and the fair speak one
language. The bench stops the body; the pole is as thin as a stall's and is only drawn.
"""
import math

import numpy as np

from .. import spec
from ..solids import hut as HS
from . import goods as G
from .blocks import tone

S = spec.HUT['shop']
IRON, POLE = (0.15, 0.14, 0.15), tone(G.PLANK, 0.75)


def fish_shop(mesh, rng):
    """The shop in the frame of the east wall: u along it to the north, v into the wall, w over the quay."""
    at = G.At(mesh, (HS.x(HS.HALF), HS.y(0.0), spec.QUAY_Z), math.pi / 2)
    awning(at)
    ice_bench(at, rng)
    hung_fish(mesh)


def awning(at):
    (u0, u1, w1, w0, out), n, parts = S['awning'], 11, 4

    def top(f):
        """The point at the share f of the slope from the front to the wall: (v, w)."""
        return -out * (1.0 - f), w0 + (w1 - w0) * f - 0.24 * f * (1.0 - f)
    for k in range(n):
        p, q = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
        for j in range(parts):
            (va, wa), (vb, wb) = top(j / parts), top((j + 1) / parts)
            at.quad('trim', (p, va, wa), (q, va, wa), (q, vb, wb), (p, vb, wb), (G.BLUE, G.CREAM)[k % 2])
    G.valance(at.sub(0.5 * (u0 + u1), *top(0.0)), u1 - u0, S['scallop'], n, (G.BLUE, G.CREAM))
    at.bar('wood', (u0, -out + 0.03, w0 - 0.03), (u1, -out + 0.03, w0 - 0.03), 0.035, POLE, n=6)
    at.box('wood', u0, u1, -0.05, 0.0, w1 - 0.1, w1 + 0.02, POLE)
    for u in (u0 + 0.05, u1 - 0.05):
        at.bar('wood', (u, -out + 0.03, w0 - 0.03), (u, 0.0, w1 - 0.06), 0.025, POLE, n=6)
    foot = u0 + 0.25
    at.bar('wood', (foot, -out + 0.03, 0.0), (foot, -out + 0.03, w0 - 0.03), 0.05, POLE, n=8)
    at.bar('iron', (u1 - 0.05, -out + 0.03, w0 - 0.03), (u1 - 0.05, 0.0, w0 - 1.0), 0.018, IRON)
    G.barrel_lantern(at.sub(0.55 * u0 + 0.45 * u1, -0.5, w0 + 0.32), 0.11, lit=True)
    at.lathe('iron', foot, -out + 0.03, ((0.09, 0.0), (0.09, 0.05), (0.06, 0.09)), IRON, n=8)


def ice_bench(at, rng):
    u0, u1, a, b, high = S['bench']
    wide, deep = u1 - u0, b - a
    x0, y0, z0 = at.pt(u0, -b, 0.0)
    x1, y1, _ = at.pt(u1, -a, 0.0)
    with at.mesh.part('wood'), at.mesh.collider():
        at.mesh.box((0.5 * (x0 + x1), 0.5 * (y0 + y1), z0 + 0.5 * high), (abs(x1 - x0), abs(y1 - y0), high), 0.0, G.PLANK)
    c = at.sub(0.5 * (u0 + u1), -0.5 * (a + b), 0.0)
    for su in (-1, 1):
        for sv in (-1, 1):
            c.box('wood', *sorted((su * (0.5 * wide), su * (0.5 * wide - 0.07))), *sorted((sv * 0.5 * deep, sv * (0.5 * deep - 0.07))), 0.0, high - 0.1, POLE)
    c.box('wood', -0.5 * wide, 0.5 * wide, -0.5 * deep, 0.5 * deep, high - 0.2, high - 0.12, POLE)
    c.box('wood', -0.5 * wide, 0.5 * wide, -0.5 * deep, 0.5 * deep, 0.14, 0.18, tone(G.PLANK, 0.8))
    for k in (-1, 1):
        w = 0.5 * wide - 0.02
        t = c.sub(k * 0.25 * wide, 0.0, high - 0.06, 0.0, 0.16)
        G.tray(t, w, deep, 0.09, G.CRATE_BLUE, G.ICE)
        G.ice(t, w - 0.05, deep - 0.05, 0.05, rng)
        G.fish_row(t, w - 0.08, deep - 0.1, 0.06, 0 if k < 0 else 1, rng)
        G.card(t.sub(0.2 * w, 0.5 * deep, 0.14))
    G.basket(c.sub(-0.22, 0.0, 0.18), 0.17, 0.2)
    G.heap(c.sub(-0.22, 0.0, 0.18), 0.22, 0.22, 0.15, 0.05, (G.LEMON,), rng, long=1.25)
    G.glass_float(c.sub(0.24, 0.0, 0.18), 0.14, G.GLASS_FLOATS[0])


def hung_fish(mesh):
    """The wooden fish on its bracket: it hangs square to the quay, so whoever comes along the quay sees its whole flank."""
    out, w, long = S['sign']
    x, y = HS.x(HS.HALF) - 0.1, HS.y(0.0)
    f = G.At(mesh, (x, y, spec.QUAY_Z), axes=np.array([[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]))      # u out over the water, w up
    arm = w + 0.62
    f.bar('iron', (0.0, 0.0, arm), (out + 0.75, 0.0, arm), 0.03, IRON, n=6)
    f.bar('iron', (0.0, 0.0, arm - 0.75), (0.8, 0.0, arm), 0.022, IRON, n=6)
    for u in (out - 0.45, out + 0.35):
        f.bar('iron', (u, 0.0, arm), (u, 0.0, w + 0.18), 0.012, IRON, n=4)
    for s in (1.0, -1.0):                                                        # both flanks, each swollen to its own side
        side = G.At(mesh, f.pt(out, 0.0, w), axes=np.array([[0.0, 0.0, s], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]))
        G.fish(side, long, G.BLUE, G.CREAM)
