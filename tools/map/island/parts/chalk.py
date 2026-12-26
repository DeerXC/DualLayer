"""Sora's chalk drawings (docs/DESIGN.md 7.7; spec.CHALK): five small ones on the walls of dead ends and corners, as high as a child reaches, in the chalks and the hand of the
drawing in her room (parts/home.py). They stand in every state: what she drew is there before the storm and after it.

A drawing is polygons on the wall; what the notebook makes of them, and the words, are the scene's.
"""
import math

import numpy as np

from .. import spec, terrain as T
from .blocks import tone
from .home import BLUE, BRICK, GREEN, OCHRE, SHADES, Wall, oval, scribble

PALE = {BLUE: (0.97, 0.96, 0.92), BRICK: (0.96, 0.60, 0.62), GREEN: (0.62, 0.86, 0.60), OCHRE: (0.98, 0.84, 0.36)}      # the same four sticks for a dark wall, the blue one white

# a line: its colour, its width, its points, in metres from the middle of the drawing's foot
PICTURES = dict(
    cat=[(OCHRE, 0.014, oval(0.02, 0.17, 0.17, 0.13)), (OCHRE, 0.012, [(-0.10, 0.10), (0.12, 0.12), (-0.11, 0.16), (0.15, 0.18), (-0.08, 0.22), (0.12, 0.24)]), (OCHRE, 0.014, oval(-0.17, 0.33, 0.092, 0.080)),
         (BRICK, 0.013, [(-0.245, 0.375), (-0.255, 0.475), (-0.19, 0.405)]), (BRICK, 0.013, [(-0.14, 0.405), (-0.085, 0.475), (-0.09, 0.37)]),
         (BLUE, 0.014, oval(-0.205, 0.345, 0.004, 0.012, 0.0, 300.0, 4)), (BLUE, 0.014, oval(-0.135, 0.345, 0.004, 0.012, 0.0, 300.0, 4)), (BRICK, 0.012, [(-0.18, 0.315), (-0.17, 0.305), (-0.16, 0.315)]),
         (BLUE, 0.008, [(-0.21, 0.31), (-0.31, 0.33)]), (BLUE, 0.008, [(-0.21, 0.30), (-0.31, 0.29)]), (BLUE, 0.008, [(-0.13, 0.31), (-0.035, 0.335)]), (BLUE, 0.008, [(-0.13, 0.30), (-0.03, 0.295)]),
         (OCHRE, 0.016, [(0.18, 0.13), (0.28, 0.17), (0.31, 0.28), (0.26, 0.38), (0.30, 0.45)]), *((OCHRE, 0.014, [(u, 0.06), (u - 0.005, 0.0), (u - 0.035, 0.0)]) for u in (-0.09, -0.03, 0.09, 0.15))],
    lighthouse=[(BLUE, 0.014, [(-0.12, 0.02), (-0.075, 0.42), (0.075, 0.42), (0.12, 0.02), (-0.12, 0.02)]), (BRICK, 0.013, scribble(-0.10, 0.10, 0.10, 0.17, 0.018)), (BRICK, 0.013, scribble(-0.08, 0.08, 0.26, 0.33, 0.018)),
                (BLUE, 0.013, [(-0.105, 0.43), (0.105, 0.43)]), (OCHRE, 0.015, [(-0.05, 0.44), (-0.05, 0.52), (0.05, 0.52), (0.05, 0.44)]), (OCHRE, 0.013, scribble(-0.035, 0.035, 0.45, 0.51, 0.015)),
                (BRICK, 0.014, [(-0.075, 0.525), (0.0, 0.60), (0.075, 0.525), (-0.075, 0.525)]), *((OCHRE, 0.011, [(s * 0.10, 0.48 + 0.02 * k), (s * 0.30, 0.48 + 0.07 * k)]) for s in (-1, 1) for k in (-1, 0, 1)),
                (BLUE, 0.013, [(-0.34, 0.0), (-0.28, 0.035), (-0.22, 0.0), (-0.16, 0.035), (-0.12, 0.01)]), (BLUE, 0.013, [(0.12, 0.01), (0.17, 0.035), (0.23, 0.0), (0.29, 0.035), (0.35, 0.0)])],
    camera=[(BLUE, 0.016, [(-0.22, 0.10), (-0.22, 0.38), (0.22, 0.385), (0.225, 0.10), (-0.22, 0.10)]), (BLUE, 0.014, [(-0.09, 0.385), (-0.07, 0.45), (0.07, 0.45), (0.09, 0.385)]), (BRICK, 0.015, oval(0.0, 0.24, 0.105, 0.105)),
            (BRICK, 0.012, oval(0.0, 0.24, 0.060, 0.060)), (BLUE, 0.013, oval(0.0, 0.24, 0.022, 0.022, n=8)), (OCHRE, 0.013, [(-0.19, 0.33), (-0.13, 0.33), (-0.13, 0.36), (-0.19, 0.36), (-0.19, 0.33)]), (BRICK, 0.016, [(0.14, 0.40), (0.19, 0.40)]),
            (GREEN, 0.012, [(-0.22, 0.34), (-0.30, 0.46), (-0.24, 0.57), (-0.05, 0.60), (0.14, 0.59), (0.28, 0.53), (0.30, 0.44), (0.22, 0.35)]),
            *((OCHRE, 0.011, [(0.17 + 0.05 * math.cos(a), 0.46 + 0.05 * math.sin(a)), (0.17 + 0.10 * math.cos(a), 0.46 + 0.10 * math.sin(a))]) for a in (0.2, 0.9, 1.6))],
    mum=[(BLUE, 0.013, oval(0.0, 0.62, 0.072, 0.080)), (BRICK, 0.010, oval(0.0, 0.615, 0.036, 0.036, 205.0, 335.0, 6)), (BLUE, 0.014, oval(-0.025, 0.635, 0.004, 0.012, 0.0, 300.0, 4)), (BLUE, 0.014, oval(0.025, 0.635, 0.004, 0.012, 0.0, 300.0, 4)),
         (BLUE, 0.020, [(-0.075, 0.46), (-0.095, 0.56), (-0.08, 0.68), (-0.02, 0.725), (0.04, 0.72), (0.085, 0.67), (0.095, 0.56), (0.08, 0.46)]), (OCHRE, 0.016, [(-0.03, 0.525), (-0.12, 0.17), (0.13, 0.16), (0.03, 0.525), (-0.03, 0.525)]),
         (OCHRE, 0.013, scribble(-0.075, 0.085, 0.19, 0.36, 0.028)), (BLUE, 0.013, [(-0.035, 0.16), (-0.04, 0.02), (-0.07, 0.01)]), (BLUE, 0.013, [(0.05, 0.16), (0.055, 0.02), (0.09, 0.01)]), (BLUE, 0.013, [(-0.04, 0.46), (-0.16, 0.56), (-0.21, 0.66)]),
         (BLUE, 0.013, [(0.04, 0.46), (0.10, 0.38), (0.045, 0.36)]), (BRICK, 0.014, [(-0.05, 0.33), (-0.05, 0.41), (0.05, 0.41), (0.05, 0.33), (-0.05, 0.33)]), (BRICK, 0.012, oval(0.0, 0.37, 0.022, 0.022, n=8)),
         (BRICK, 0.012, [(0.27, 0.53), (0.21, 0.60), (0.225, 0.645), (0.27, 0.62), (0.315, 0.645), (0.33, 0.60), (0.27, 0.53)])],
    small=[(BRICK, 0.016, [(0.08, 0.02), (0.08, 0.46), (0.31, 0.47), (0.31, 0.02)]), (BRICK, 0.013, scribble(0.105, 0.285, 0.04, 0.45, 0.034)), (BLUE, 0.012, oval(-0.12, 0.37, 0.058, 0.060)), (BRICK, 0.009, oval(-0.12, 0.365, 0.026, 0.026, 205.0, 335.0, 5)),
           (BLUE, 0.013, oval(-0.14, 0.38, 0.003, 0.009, 0.0, 300.0, 4)), (BLUE, 0.013, oval(-0.10, 0.38, 0.003, 0.009, 0.0, 300.0, 4)), (BLUE, 0.016, [(-0.175, 0.40), (-0.16, 0.435), (-0.125, 0.44), (-0.10, 0.425), (-0.075, 0.435), (-0.062, 0.39)]),
           (GREEN, 0.014, [(-0.16, 0.30), (-0.17, 0.13), (-0.06, 0.13), (-0.08, 0.30), (-0.16, 0.30)]), (GREEN, 0.012, scribble(-0.155, -0.075, 0.14, 0.29, 0.03)), (BLUE, 0.012, [(-0.08, 0.28), (0.03, 0.25)]), (BLUE, 0.012, [(-0.16, 0.28), (-0.25, 0.42)]),
           (BLUE, 0.012, [(-0.14, 0.13), (-0.145, 0.03), (-0.17, 0.02)]), (BLUE, 0.012, [(-0.09, 0.13), (-0.085, 0.03), (-0.06, 0.02)]), (OCHRE, 0.013, oval(-0.27, 0.53, 0.045, 0.045)),
           *((OCHRE, 0.011, [(-0.27 + 0.065 * math.cos(a), 0.53 + 0.065 * math.sin(a)), (-0.27 + 0.10 * math.cos(a), 0.53 + 0.10 * math.sin(a))]) for a in (0.3, 1.3, 2.3, 3.3, 4.3, 5.4))])


def drawn_at(t, blds):
    """(name, Wall with its origin on the ground under the middle of the drawing, the height of its foot, pale chalks) of each: on the side of the house of that tag (or kind) which
    is nearest to its point."""
    out = []
    for name, house, x, y, foot, pale in spec.CHALK["at"]:
        p, best = np.array((x, y)), None
        b = next(b for b in blds if house in (b.get("tag"), b["kind"]))
        ring = np.asarray(b["poly"].exterior.coords)[:-1]
        for a, c in zip(ring, np.roll(ring, -1, 0)):
            u = (c - a) / np.linalg.norm(c - a)
            q = a + u * np.clip((p - a) @ u, 0.0, np.linalg.norm(c - a))
            n = np.array((u[1], -u[0]))
            n = n if (q - ring.mean(0)) @ n > 0 else -n
            if best is None or np.linalg.norm(p - q) < best[0]:
                best = (np.linalg.norm(p - q), q, n)
        _d, q, n = best
        out.append((name, Wall((*q, float(T.height_at(t["Hc"], *(q + 0.6 * n)))), (-n[1], n[0], 0.0), (n[0], n[1], 0.0)), foot, pale))
    return out


def dry_stroke(mesh, wall, foot, a, b, wide, colour, rng, out):
    """A piece of a line in dry chalk (spec.CHALK dry): two thin grains side by side that wander, are missed here and there and let the lime of the wall through."""
    d = spec.CHALK["dry"]
    across = np.array((a[1] - b[1], b[0] - a[0])) / max(float(np.linalg.norm(b - a)), 1e-6)
    for side in (-1, 1):
        if rng.random() < d["missed"]:
            continue
        p, q = (v + across * (0.42 * wide * side + rng.uniform(-d["drift"], d["drift"])) for v in (a, b))
        mixed = tuple(c + (w - c) * d["lime"] for c, w in zip(colour, (0.95, 0.92, 0.84)))
        wall.stroke(mesh, (p[0], p[1] + foot), (q[0], q[1] + foot), wide * rng.uniform(0.5, 0.95), tone(mixed, rng.choice(SHADES)), out)


def chalk_drawings(mesh, t, blds):
    """The lines, in pieces that thicken and thin; a later line lies a little over an earlier one."""
    C = spec.CHALK
    for k, (name, wall, foot, pale) in enumerate(drawn_at(t, blds)):
        rng = np.random.default_rng(70 + k)
        with mesh.part("trim", False):
            for j, (colour, wide, points) in enumerate(PICTURES[name]):
                for p, q in zip(points, points[1:]):
                    p, q = np.asarray(p, float), np.asarray(q, float)
                    n = max(1, round(np.linalg.norm(q - p) / C["piece"]))
                    for i in range(n):
                        a, b = p + (q - p) * (i - 0.06) / n, p + (q - p) * (i + 1.06) / n
                        if name in C["dry"]["names"]:
                            dry_stroke(mesh, wall, foot, a, b, wide, colour, rng, C["out"] + 0.00008 * j)
                            continue
                        wall.stroke(mesh, *((v[0], v[1] + foot) for v in (a, b)), 1.5 * wide * rng.uniform(0.65, 1.2), tone(PALE[colour] if pale else colour, rng.choice(SHADES)), C["out"] + 0.00008 * j)
