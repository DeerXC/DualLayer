"""The stalls of the fair (docs/DESIGN.md 6.5): three on the quay (finds, scenes.stall) and four on the market square (spec.SQUARE_STALLS), each known from afar
by the two colours of its awning and near by what it sells.

What stops the body is one box, the counter, and one at its end over the low stock, which is no step: both are kept as colliders and drawn as boards, trays and goods. Every
measure is spec.FAIR_STALL's.
"""
import math

import numpy as np

from .. import spec
from ..geo import spline
from ..mesh import BACKED, LANTERN, below
from . import goods as G
from .blocks import stop, tone

S = spec.FAIR_STALL
FISH, NETS, FRIED, FRUIT, BREAD, GREENS, CLOTH = 'fish', 'nets', 'fried', 'fruit', 'bread', 'greens', 'cloth'
COLOURS = dict(red=G.RED, blue=G.BLUE, gold=G.GOLD, green=(0.36, 0.52, 0.34))


def fair_stall(mesh, x, y, z, what, awning, rng, deep, high, lamp=False, foot=1):
    """A stall with the middle of its counter at (x, y) on the floor z, its front to the south: `what` it sells, the colour of its `awning`, the counter `deep` and
    `high`, whether a lit lantern hangs under it, and the end (-1 west, 1 east) its stock stands at."""
    body(mesh, x, y, z, deep, high, foot)
    trading(mesh, x, y, z, what, awning, rng, deep, high, lamp, foot)


def body(mesh, x, y, z, deep, high, foot):
    """What of a stall stops a body: its counter, and the low stock at one end."""
    with mesh.part('wood'), mesh.collider():
        mesh.box((x, y, z + 0.5 * high), (S['wide'], deep, high), 0.0, G.PLANK)
    u, v, su, sv, _h = S['stock']
    stop(mesh, x + foot * u, y + v, z, su, sv)


def trading(mesh, x, y, z, what, awning, rng, deep, high, lamp=False, foot=1):
    """What is drawn of a stall on the day of the fair."""
    at, wide = G.At(mesh, (x, y, z)), S['wide']
    counter(at, wide, deep, high, COLOURS[awning], rng)
    awning_roof(at, wide, COLOURS[awning], lamp)
    GOODS[what](at, wide, deep, high, rng)
    stock(at.sub(foot * S['stock'][0], S['stock'][1], 0.0), what, rng)


def blown(mesh, x, y, z, what, awning, rng, deep, high, foot, packed):
    """What is drawn of a stall of the market square in the storm night. The water did not come so high: the wind did, so the counter stands where it stood and stops a body as by day.
    `packed`: its people were putting the market away (docs/DESIGN.md 1.5) and had come to it; else its awning lies over the counter and its goods on the stones."""
    at, colour = G.At(mesh, (x, y, z)), tone(COLOURS[awning], 0.8)
    counter(at, S['wide'], deep, high, colour, rng)
    (put_away if packed else blown_down)(mesh, at, what, colour, rng, deep, high)
    _u, _v, su, sv, h = S['stock']
    c = at.sub(foot * S['stock'][0], S['stock'][1] + 0.5 * sv - 0.24, 0.0, 0.05)
    G.open_crate(c, su - 0.05, 0.42, h - 0.08, G.CRATE, rng)                                     # the stock at the end: its crate, empty, and another on its side before it
    G.open_crate(at.sub(foot * S['stock'][0], S['stock'][1] - 0.5 * sv + 0.2, 0.2, 0.2, 0.5 * math.pi), su - 0.1, 0.36, 0.34, G.CRATE, rng)


def blown_down(mesh, at, what, colour, rng, deep, high):
    """The awning has come off its front posts and lies from the back ones over the counter and on the stones before it; the goods have rolled from under it."""
    u, dark, front = 0.5 * S['wide'] - 0.06, tone(G.PLANK, 0.7), 0.5 * deep + S['lip']
    back, top = S['back'][0], ((-u, 0.10, 2.0), (u, 0.24, 1.74))
    for s, (v, lean, w) in zip((-1, 1), ((back, top[0][1], top[0][2]), (back, top[1][1], top[1][2]))):       # the back posts, bent away from the wind; the rail still holds them together
        at.bar('wood', (s * u, v, 0.0), (s * u - 0.12, v + lean, w), S['post'], dark, n=4)
    at.bar('wood', (-u - 0.24, back + top[0][1], top[0][2] - 0.04), (u + 0.02, back + top[1][1], top[1][2] - 0.04), 0.03, dark, n=4)
    for v, turn, long in ((-front - 0.62, 0.08, 1.9), (-front - 0.30, -0.5, 1.3)):                           # the front ones on the ground
        a, c, d = (0.25 if long > 1.5 else -0.7), math.cos(turn), math.sin(turn)
        at.bar('wood', (a - 0.5 * long * c, v - 0.5 * long * d, 0.04), (a + 0.5 * long * c, v + 0.5 * long * d, 0.04), S['post'], dark, n=4)
    line = ((back + 0.17, 1.84), (0.56, 1.50), (0.30, high + 0.16), (-0.10, high + 0.05), (-front + 0.02, high + 0.035), (-front - 0.05, high - 0.16), (-front - 0.10, 0.42), (-front - 0.26, 0.09), (-front - 0.70, 0.03))
    fallen(mesh, at, line, colour, top=1.84, held=high + 0.1)
    colours = dict(fruit=(G.ORANGE, G.APPLE, G.LEMON), greens=(G.TOMATO, G.CABBAGE, G.TOMATO))[what]
    for k in range(26):                                                                                       # what rolled: near the cloth many, farther off a few, down the wind along the edge of the square: past it they would hang in the air
        far = rng.random() ** 2
        a, b, r = rng.uniform(-1.0, 1.0) + 0.9 * far, -front - 0.45 - 0.35 * far, rng.uniform(0.05, 0.06)
        at.ball('flower', a, b, 0.72 * r, (r, r, 0.95 * r), tone(colours[rng.integers(3)], 0.9), n=10)
    G.basket(at.sub(-0.95, -front - 0.5, 0.20, 0.7, 0.45 * math.pi), 0.2, 0.2)


def put_away(mesh, at, what, colour, rng, deep, high):
    """The goods are gone and a cloth is roped over the counter; of the awning the wind has left rags on the front rail."""
    u, v = 0.5 * S['wide'] - 0.06, 0.5 * deep + S['lip']
    posts(at, S['wide'])
    wet = tone(G.SACK, 0.72)
    over = ((v + 0.08, 0.52), (v + 0.08, high - 0.04), (v, high + 0.07), (0.1, high + 0.14), (-v, high + 0.07), (-v - 0.08, high - 0.04), (-v - 0.10, 0.60))      # clear of the cloth of the counter at both edges
    fallen(mesh, at, over, wet, top=high, held=0.60, ends=(-1.17, 1.17), plain=True)
    for a in (-0.62, 0.55):
        at.line('cloth', [(a, 1.04 * p, w + 0.03) for p, w in spline(over, 16)], 0.014, G.ROPE)
    (fv, fw), n = S['front'], S['stripes']
    for k, long in enumerate((0.9, 0.35, 0.0, 0.0, 1.05, 0.55, 0.0, 0.28, 0.0, 0.7, 0.4)):                  # the stripes that are left, each torn off at another length
        if not long:
            continue
        a, b = -u + 2 * u * k / n, -u + 2 * u * (k + 0.92) / n
        with mesh.hung(BACKED, at.axes @ np.array([0.0, -1.0, 0.0]), below(at.pt(a, fv, fw), at.pt(b, fv, fw)), own=at.pt(a, fv, fw)):
            for j in range(5):
                w0, w1 = (fw - 0.02 - long * f / 5 for f in (j, j + 1))
                slant = 0.12 * (j == 4) * (1 if k % 2 else -1)                                                # the torn end
                p = ((a, fv - 0.03, w0), (b, fv - 0.03, w0), (b, fv - 0.03, w1 + max(slant, 0.0)), (a, fv - 0.03, w1 - min(slant, 0.0)))
                at.quad('trim', *p, (colour, tone(G.CREAM, 0.8))[k % 2])
                at.quad('trim', *p[::-1], (colour, tone(G.CREAM, 0.8))[k % 2])


def thrown(mesh, x, y, z, what, awning, rng, deep, high):
    """What the wave left of a stall (the storm night): the water came from the harbour, so the counter lies on its back toward the house, two of the posts lean over it with the awning
    fallen across, and what it sold is a line on the stones before the wall: trays, a crate on its side, weed and rope. What stops the body is the counter alone."""
    at, wide, colour = G.At(mesh, (x, y, z), 0.07), S['wide'], COLOURS[awning]
    back = 0.35
    stop(mesh, x, y + back + 0.5 * high, z, wide, high, ang=0.07)
    counter(at.sub(0.0, back, 0.5 * deep, 0.0, -0.5 * math.pi), wide, deep, high, tone(colour, 0.8), rng)
    dark = tone(G.PLANK, 0.7)
    for u0, u1, v1, w1 in ((-0.95, -1.25, 1.05, 1.55), (0.95, 0.55, 1.15, 1.25)):                    # the posts, broken at the foot
        at.bar('wood', (u0, -0.15, 0.03), (u1, v1, w1), S['post'], dark, n=4)
    fallen(mesh, at, ((1.25, 1.42), (0.75, 1.12), (0.25, 1.06), (-0.15, 0.70), (-0.42, 0.14), (-0.80, 0.03)), tone(colour, 0.8))          # the cloth over them, wet: in one sag from the posts to the stones
    wood = G.CRATE_BLUE
    for u, v, turn, tilt in ((-1.75, -0.55, 0.5, 0.0), (1.55, -0.25, -0.35, 0.18)):                   # trays, empty
        G.tray(at.sub(u, v, 0.05 if tilt else 0.0, turn, tilt), 0.68, 0.46, 0.09, wood, tone(wood, 0.7))
    G.open_crate(at.sub(1.75, 0.95, 0.24, 0.4, 0.5 * math.pi), 0.55, 0.42, 0.34, wood, rng)
    G.coil(at.sub(-1.75, 0.7, 0.0), 0.22, 3, 0.03)
    G.heaped_net(mesh, at.pt(0.55, -1.0, 0.0), 0.2, (1.1, 0.55, 0.30) if what != NETS else (1.9, 0.9, 0.3), rng, (0.20, 0.27, 0.20) if what != NETS else G.NET, G.CORK)
    if what == NETS:
        for u, v, r, k in ((-0.75, -0.95, 0.16, 0), (1.5, -0.95, 0.14, 1)):
            G.glass_float(at.sub(u, v, 0.0), r, G.GLASS_FLOATS[k])


def fallen(mesh, at, points, colour, top=1.2, held=0.0, ends=(-1.25, 1.05), plain=False):
    """An awning that came down, wet, along the line `points` of (v, w), from u `ends[0]` to `ends[1]`, in its stripes (`plain`: a cloth of one colour). What lies on the stones or at the height `held` is
    held by its own weight, and so is what hangs at `top`; between them the wind gets under it."""
    n, (first, last) = 21, ends
    line = [(float(a), float(b)) for a, b in spline(points, 16)]
    fold = lambda u, j: 0.05 * math.sin(5.0 * u + 0.35 * j) + 0.025 * math.sin(11.0 * u - 0.5 * j) - 0.10 * (u + 1.25) * max(1.0 - j / 9.0, 0.0)
    sag = (lambda u, j: 0.018 * math.sin(5.0 * u + 0.35 * j)) if held else fold                      # what lies on a counter follows it

    def slack(p):
        """How far a point is from what holds the cloth."""
        up = min(max((p[2] - at.o[2] - held) / (top - held), 0.0), 1.0)
        return S['slack'] * 4.0 * up * (1.0 - up)
    with mesh.hung(BACKED, at.axes @ np.array([0.0, -1.0, 0.0]), slack, own=at.pt(0.0, 0.0, 0.0)):
        for k in range(n):
            a, b = first + (last - first) * k / n, first + (last - first) * (k + 1) / n
            for j, ((va, wa), (vb, wb)) in enumerate(zip(line, line[1:])):
                p, q = [(u, va, max(wa + sag(u, j), 0.02)) for u in (a, b)], [(u, vb, max(wb + sag(u, j + 1), 0.02)) for u in (b, a)]
                col = colour if plain else (colour, tone(G.CREAM, 0.8))[k // 3 % 2]
                at.quad('trim', *p, *q, col)
                at.quad('trim', *(p + q)[::-1], col)


def counter(at, wide, deep, high, colour, rng):
    """The counter: upright boards in a frame of posts and rails, each its own tone, a top of four planks that stands out over them, a scalloped cloth along its front."""
    u, v, t = 0.5 * wide, 0.5 * deep, 0.025
    at.box('wood', -u + 0.04, u - 0.04, -v + 0.04, v - 0.04, 0.0, high - 0.06, tone(G.PLANK, 0.35))
    for a, b, n, across in ((-u, u, 11, False), (-v, v, 5, True)):
        for s in (-1, 1):
            for k in range(n):
                p, q = a + (b - a) * k / n + 0.006, a + (b - a) * (k + 1) / n - 0.006
                side = sorted((s * (u if across else v), s * ((u if across else v) - t)))
                shade = G.shade(G.PLANK, rng)
                at.box('wood', *((*side, p, q) if across else (p, q, *side)), 0.05, high - 0.05, shade)
    for su in (-1, 1):
        for sv in (-1, 1):
            at.box('wood', *sorted((su * (u + 0.015), su * (u - 0.07))), *sorted((sv * (v + 0.015), sv * (v - 0.07))), 0.0, high - 0.05, tone(G.PLANK, 0.7))
    for w in (0.06, high - 0.2):
        at.box('wood', -u - 0.02, u + 0.02, -v - 0.022, v + 0.022, w, w + 0.07, tone(G.PLANK, 0.7))
    out = S['lip']
    for k in range(4):
        a, b = -v - out + (2 * v + 2 * out) * k / 4, -v - out + (2 * v + 2 * out) * (k + 1) / 4
        at.box('wood', -u - out + 0.012 * (k % 2), u + out - 0.012 * ((k + 1) % 2), a + 0.004, b - 0.004, high - 0.05, high, G.shade(G.PLANK, rng))
    G.valance(at.sub(0.0, -v - out - 0.004, high - 0.012), wide + 2 * out, S['cloth'], 9, (colour, G.CREAM), hangs=BACKED)
    for s in (-1, 1):
        G.valance(at.sub(s * (u + out + 0.004), 0.0, high - 0.012, s * math.pi / 2), deep + 2 * out, S['cloth'], 4, (colour, G.CREAM), hangs=BACKED)


def posts(at, wide):
    """The four posts of an awning with their rails and braces."""
    (v0, w0), (v1, w1), r = S['front'], S['back'], S['post']
    u = 0.5 * wide - 0.06
    dark = tone(G.PLANK, 0.7)
    for s in (-1, 1):
        for v, w in ((v0, w0), (v1, w1)):
            at.box('wood', s * u - r, s * u + r, v - r, v + r, 0.0, w, dark)
            at.box('wood', s * u - 1.6 * r, s * u + 1.6 * r, v - 1.6 * r, v + 1.6 * r, 0.0, 0.10, dark)
            at.bar('wood', (s * u, v, w - 0.36), (s * (u - 0.3), v, w - 0.05), 0.022, dark, n=4)
        at.bar('wood', (s * u, v0, w0 - 0.04), (s * u, v1, w1 - 0.04), 0.028, dark, n=4)
    for v, w in ((v0, w0), (v1, w1)):
        at.box('wood', -u - 0.12, u + 0.12, v - 0.028, v + 0.028, w - 0.08, w - 0.02, dark)


def awning_roof(at, wide, colour, lamp):
    """The frame, and the awning over it: stripes that sag between the front rail and the back one, a scallop at the end of each."""
    (v0, w0), (v1, w1), u = S['front'], S['back'], 0.5 * wide - 0.06
    posts(at, wide)
    n, parts, half = S['stripes'], 5, 0.5 * wide + S['over']
    a, b = v0 - S['over'], v1 + S['over']

    def top(f):
        """The point of the awning at the share f of its slope: (v, w)."""
        return a + (b - a) * f, w0 + (w1 - w0) * (a + (b - a) * f - v0) / (v1 - v0) + 0.015 - S['sag'] * 4 * f * (1 - f)
    for k in range(n):
        p, q = -half + 2 * half * k / n, -half + 2 * half * (k + 1) / n
        for j in range(parts):
            (va, wa), (vb, wb) = top(j / parts), top((j + 1) / parts)
            at.quad('trim', (p, va, wa), (q, va, wa), (q, vb, wb), (p, vb, wb), (colour, G.CREAM)[k % 2])
    G.valance(at.sub(0.0, *top(0.0)), 2 * half, S['scallop'], n, (colour, G.CREAM), hangs=BACKED, corners=True)          # (the rail is a hand behind it)
    for s in (-1, 1):                                                          # the awning's sides hang a hand over the rails
        for j in range(parts):
            (va, wa), (vb, wb) = top(j / parts), top((j + 1) / parts)
            corner, under = at.pt(s * half, *top(0.0)), below(at.pt(s * half, va, wa), at.pt(s * half, vb, wb))
            with at.mesh.hung(BACKED, at.axes @ np.array([float(s), 0.0, 0.0]), lambda p: under(p) * min(1.0, math.dist(p[:2], corner[:2]) / 0.35), own=at.pt(s * half, 0.0, 0.0)):
                at.quad('trim', (s * half, va, wa), (s * half, vb, wb), (s * half, vb, wb - 0.12), (s * half, va, wa - 0.12), (colour, G.CREAM)[j % 2])
    for s in (-1, 1):                                                          # a small lit lantern of the fair at each end of the front rail: a row of them hid the goods
        G.barrel_lantern(at.sub(s * (u - 0.2), v0 + 0.02, w0 - 0.08), 0.075, long=1.1, lit=True, hangs=True)
    if lamp:
        with at.mesh.hung(LANTERN, None, below(at.pt(0.0, v0 + 0.02, w0 - 0.08))):
            at.bar('iron', (0.0, v0 + 0.02, w0 - 0.08), (0.0, v0 + 0.02, w0 - 0.2), 0.006, (0.12, 0.11, 0.12), n=3)
            for w in (w0 - 0.475, w0 - 0.215):
                at.lathe('iron', 0.0, v0 + 0.02, ((0.055, w), (0.055, w + 0.018), (0.0, w + 0.018)), (0.12, 0.11, 0.12))
            x, y, z = at.pt(0.0, v0 + 0.02, w0 - 0.46)
            with at.mesh.part('lit', False):
                for (h0, r0), (h1, r1) in (((0.0, 0.05), (0.05, 0.085)), ((0.05, 0.085), (0.20, 0.085)), ((0.20, 0.085), (0.25, 0.05))):
                    at.mesh.cyl((x, y), r0, r1, z + h0, z + h1, G.LAMP_PAPER, n=10, cap=False, e=0.9)


# ---------------------------------------------------------------------------------------------------- what each sells

def show(at, wide, deep, high, n=3):
    """The frames of the `n` trays that lean toward the buyer along the front of the counter, on the ledger board that tips them, with their width and depth."""
    w, d = (wide - 0.1) / n, S['tray'] * deep
    at.box('wood', -0.5 * wide + 0.05, 0.5 * wide - 0.05, -0.5 * deep + d - 0.08, -0.5 * deep + d - 0.03, high, high + S['lean'] * d - 0.02, tone(G.PLANK, 0.7))
    lean = math.atan(S['lean'])
    return [at.sub(-0.5 * wide + 0.05 + (k + 0.5) * w, -0.5 * deep + 0.5 * d - 0.02, high + 0.5 * S['lean'] * d, 0.0, lean) for k in range(n)], w - 0.03, d


def fish_stall(at, wide, deep, high, rng):
    frames, w, d = show(at, wide, deep, high)
    for k, f in enumerate(frames):
        G.tray(f, w, d, 0.09, G.CRATE_BLUE, G.ICE)
        G.ice(f, w - 0.05, d - 0.04, 0.05, rng)
        G.fish_row(f, w - 0.1, d - 0.08, 0.06, k, rng)
        G.card(f.sub(0.28 * w, 0.5 * d - 0.02, 0.12))
    for k in range(5):                                                          # the day's best on hooks over the back
        u = -0.7 + 0.35 * k
        v, w = S['back'][0] - 0.02, S['back'][1] - 0.05
        at.bar('iron', (u, v, w), (u, v, 1.90), 0.005, (0.2, 0.2, 0.2), n=3)
        G.fish(at.hung(u, v, 1.72), 0.44, tone(G.FISH[k % 3], 1.04))
    G.basket(at.sub(-0.8, 0.28, high), 0.2, 0.22)
    G.heap(at.sub(-0.8, 0.28, high), 0.26, 0.26, 0.17, 0.05, (G.LEMON,), rng, leaves=0.3, long=1.25)
    G.jug(at.sub(0.82, 0.32, high), 0.3, G.GLAZE[0])


def net_stall(at, wide, deep, high, rng):
    for k, (u, v, r) in enumerate(((-0.78, -0.26, 0.17), (-0.42, -0.3, 0.14), (-0.62, 0.06, 0.16), (-0.12, -0.24, 0.17), (-0.25, 0.1, 0.13))):
        G.glass_float(at.sub(u, v, high), r, G.GLASS_FLOATS[k % 3])
    G.coil(at.sub(0.35, -0.2, high), 0.24, 4, 0.032)
    G.coil(at.sub(0.84, 0.12, high), 0.2, 5, 0.024, G.CORK)
    G.net(at.sub(-0.15, 0.58, S['back'][1] - 0.12), 1.7, 1.35, 0.12, 0.12, floats=9)
    for k in range(9):                                                          # painted corks on a string along the front
        at.ball('flower', 0.62 + 0.055 * (k % 3), -0.42 + 0.06 * (k // 3), high + 0.03, (0.045, 0.045, 0.05), (G.CORK, G.RED, G.CREAM)[k // 3], n=7)
    G.bolt(at.sub(0.35, 0.3, high, 0.1), 0.6, 0.07, G.NET)


def fried_stall(at, wide, deep, high, rng):
    """Fried fish: the iron pan on its brazier, a rack of fish on skewers, plates, lemons."""
    p = at.sub(-0.62, -0.05, high)
    p.lathe('iron', 0.0, 0.0, ((0.2, 0.0), (0.27, 0.16), (0.24, 0.16), (0.2, 0.1), (0.0, 0.1)), (0.22, 0.20, 0.20), n=12)
    p.lathe('iron', 0.0, 0.0, ((0.24, 0.2), (0.34, 0.29), (0.32, 0.29), (0.23, 0.22), (0.0, 0.22)), (0.16, 0.15, 0.17), n=14)
    p.bar('iron', (0.3, -0.1, 0.27), (0.62, -0.26, 0.36), 0.018, (0.16, 0.15, 0.17))
    for k in range(4):
        G.fish(p.sub(0.02, -0.15 + 0.1 * k, 0.235, 0.3), 0.32, G.CRUST, G.CRUMB)
    r = at.sub(0.42, -0.22, high, 0.0, math.atan(S['lean']))
    G.tray(r, 0.86, 0.46, 0.06, G.CRATE, (0.93, 0.90, 0.82))
    for k in range(8):
        f = r.sub(-0.35 + 0.1 * k, 0.03, 0.05, math.pi / 2 + rng.uniform(-0.08, 0.08))
        G.fish(f, 0.34, G.shade(G.CRUST, rng), G.CRUMB)
        f.bar('wood', (-0.16, 0.0, 0.015), (-0.25, 0.0, 0.015), 0.006, G.CRUMB, n=3)
    for k in range(6):
        G.plate(at.sub(0.05, 0.3, high + 0.02 * k), 0.13)
    G.basket(at.sub(0.42, 0.3, high), 0.17, 0.16)
    G.heap(at.sub(0.42, 0.3, high), 0.24, 0.24, 0.12, 0.05, (G.LEMON,), rng, leaves=0.4, long=1.25)
    G.jug(at.sub(0.86, 0.28, high), 0.32, G.GLAZE[1])


def fruit_stall(at, wide, deep, high, rng):
    frames, w, d = show(at, wide, deep, high)
    for f, colour, r, long in zip(frames, (G.ORANGE, G.APPLE, G.LEMON), (0.058, 0.055, 0.05), (1.0, 1.0, 1.25)):
        G.tray(f, w, d, 0.11, G.CRATE, tone(colour, 0.7))
        G.heap(f, w - 0.05, d - 0.05, 0.05, r, (colour,), rng, leaves=0.12, long=long)
        G.card(f.sub(0.22 * w, 0.5 * d - 0.03, 0.2))
    G.basket(at.sub(-0.66, 0.3, high), 0.24, 0.24, handle=True)
    G.heap(at.sub(-0.66, 0.3, high), 0.34, 0.34, 0.19, 0.045, (G.PLUM,), rng)
    G.open_crate(at.sub(0.5, 0.32, high), 0.7, 0.36, 0.22, G.CRATE, rng)
    G.heap(at.sub(0.5, 0.32, high), 0.62, 0.3, 0.17, 0.055, (G.LEMON, G.ORANGE), rng, leaves=0.2)


def bread_stall(at, wide, deep, high, rng):
    frames, w, d = show(at, wide, deep, high, 2)
    G.tray(frames[0], w, d, 0.07, G.CRATE, (0.92, 0.88, 0.78))
    for k in range(7):
        G.loaf(frames[0].sub(-0.5 * w + 0.12 + 0.128 * k, 0.0, 0.04, math.pi / 2 + rng.uniform(-0.1, 0.1)), 0.86 * d, 0.13, rng)
    G.cheese(at.sub(0.34, -0.26, high), 0.22, 0.15)
    G.cheese(at.sub(0.84, -0.28, high), 0.18, 0.11, False)
    G.cheese(at.sub(0.84, -0.28, high + 0.11), 0.15, 0.10)
    G.basket(at.sub(-0.66, 0.28, high), 0.25, 0.2)
    for k in range(5):
        G.loaf(at.sub(-0.66 + 0.09 * (k - 2), 0.28, high + 0.17 + 0.03 * (k % 2), 1.2 + 0.15 * k), 0.4, 0.11, rng)
    for k in range(4):
        G.jug(at.sub(0.05 + 0.27 * k, 0.32, high), 0.26 + 0.04 * (k % 2), G.GLAZE[k % 3])


def green_stall(at, wide, deep, high, rng):
    frames, w, d = show(at, wide, deep, high)
    G.tray(frames[0], w, d, 0.1, G.CRATE, tone(G.LEAF, 0.6))
    for k in range(6):
        G.cabbage(frames[0].sub(-0.2 + 0.2 * (k % 3), -0.14 + 0.26 * (k // 3), 0.05, 0.9 * k), 0.125)
    G.tray(frames[1], w, d, 0.1, G.CRATE, tone(G.TOMATO, 0.5))
    G.heap(frames[1], w - 0.05, d - 0.05, 0.05, 0.055, (G.TOMATO,), rng, leaves=0.25)
    G.tray(frames[2], w, d, 0.1, G.CRATE, tone(G.LEAF, 0.6))
    for k in range(4):
        G.carrots(frames[2].sub(-0.24 + 0.16 * k, -0.02, 0.05 + 0.02 * (k % 2), rng.uniform(-0.15, 0.15)), 4, rng)
    for k in range(5):
        G.bouquet(at.sub(-0.84 + 0.42 * k, 0.36, high), 0.13, G.BLOOMS[k % 4], rng)


def cloth_stall(at, wide, deep, high, rng):
    for k, (u, v) in enumerate(((-0.78, -0.3), (-0.28, -0.32), (0.22, -0.3))):
        G.cloth_pile(at.sub(u, v, high, 0.06 * (k - 1)), 0.42, 0.36, ((G.BLUE, G.CREAM, G.BLUE, (0.62, 0.74, 0.80)), (G.RED, G.GOLD, G.CREAM), (G.CREAM, (0.44, 0.60, 0.50), G.CREAM, G.GOLD, G.RED))[k])
    for k, col in enumerate((G.GOLD, G.BLUE, G.RED)):
        G.bolt(at.sub(0.75, -0.36 + 0.17 * k, high, 0.04 * k), 0.5, 0.08, col)
    G.bolt(at.sub(0.75, -0.27, high + 0.14), 0.5, 0.08, G.CREAM)
    for k, col in enumerate(((0.62, 0.74, 0.80), G.RED, G.CREAM, G.GOLD)):        # lengths hung from the back rail, in folds
        u0 = -0.86 + 0.44 * k
        for j in range(8):
            a, b = u0 + 0.05 * j, u0 + 0.05 * (j + 1)
            va, vb = 0.50 + 0.03 * (j % 2), 0.50 + 0.03 * ((j + 1) % 2)
            at.quad('trim', (a, 0.6, S['back'][1] - 0.1), (b, 0.6, S['back'][1] - 0.1), (b, vb, 1.32 + 0.1 * (k % 2)), (a, va, 1.32 + 0.1 * (k % 2)), tone(col, (1.0, 0.88)[j % 2]))


GOODS = {FISH: fish_stall, NETS: net_stall, FRIED: fried_stall, FRUIT: fruit_stall, BREAD: bread_stall, GREENS: green_stall, CLOTH: cloth_stall}


def stock(at, what, rng):
    """What waits at the stall's end, inside the foot of the box that stops a body there: a crate and a sack or a basket, of the goods of the stall."""
    _u, _v, su, sv, h = S['stock']
    wood = G.CRATE_BLUE if what in (FISH, NETS, FRIED) else G.CRATE
    c = at.sub(0.0, 0.5 * sv - 0.24, 0.0, 0.05)
    G.open_crate(c, su - 0.05, 0.42, h - 0.08, wood, rng)
    if what in (FISH, FRIED):
        G.ice(c, su - 0.1, 0.38, h - 0.14, rng)
        G.fish_row(c, su - 0.12, 0.36, h - 0.12, 0, rng)
    elif what == NETS:
        for k in range(3):
            G.glass_float(c.sub(-0.17 + 0.17 * k, 0.0, h - 0.24), 0.1, G.GLASS_FLOATS[k])
    elif what == CLOTH:
        G.cloth_pile(c.sub(0.0, 0.0, h - 0.2), su - 0.14, 0.32, (G.CREAM, G.BLUE, G.GOLD))
    else:
        colour = {FRUIT: G.APPLE, BREAD: G.CRUST, GREENS: G.TOMATO}[what]
        G.heap(c, su - 0.1, 0.36, h - 0.15, 0.055, (colour,), rng, leaves=0.15)
    f = at.sub(-0.06, -0.5 * sv + 0.22, 0.0)
    if what in (NETS, FISH):
        G.coil(f, 0.2, 5, 0.03)
    elif what == CLOTH:
        G.basket(f, 0.2, 0.24)
        for k in range(3):
            G.bolt(f.sub(-0.08 + 0.08 * k, 0.0, 0.2, 1.3 + 0.2 * k), 0.3, 0.045, (G.RED, G.CREAM, G.BLUE)[k])
    else:
        G.sack(f, 0.18, 0.32, {FRIED: G.LEMON, FRUIT: G.PLUM, BREAD: G.CRUMB, GREENS: (0.86, 0.72, 0.46)}[what])
