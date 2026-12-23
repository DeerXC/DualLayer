"""The parts library in Blender (docs/ARCHITECTURE.md, Hand-made art): the art of the parts whose solids are island/solids/parts.py, drawn from the
same numbers of spec and on the same blocks. What twelve years did to a part in B is a share of small pieces `missing` (bars, tiles), not a drawing of its
own per building.

Like the kit (kit.py), a part is built in the frame of its wall: u along the face, v into the wall (out of it negative), z over the sea. The numbers here
are of what is only drawn (the steps of a corbel, the radius of a bar); a number that a solid has comes from spec through the caller.
"""
import math

from mathutils import Matrix



def kept(rng, missing):
    """Whether a small piece of a part is still there: all of them when nothing is missing (and the random generator is not drawn)."""
    return missing <= 0.0 or rng.random() >= missing


def corbel(b, M, u, top, steps=(0.5, 0.35, 0.2), half=0.2, tall=0.3, narrow=0.03):
    """A stepped stone corbel under `top`, each step further out than the one under it (its first step as far out as its solid)."""
    for k, out in enumerate(steps):
        b.box(M["stone"], u - half + narrow * k, u + half - narrow * k, -out, 0.0, top - tall * (k + 1), top - tall * k)


def landing(b, M, slab, corbel_us, sill):
    """A stone landing on its solid (`slab`: u0, u1, v0, v1, z0, z1 in the wall's frame), on stepped corbels at `corbel_us`."""
    la, lb, v0, v1, z0, z1 = slab
    b.box(M["stone"], la, lb, v0, v1, z0, z1)
    for u in corbel_us:
        corbel(b, M, u, sill - (z1 - z0))


def hood(b, M, ha, hb, top, out, pitch, t, rng=None, missing=0.0):
    """A hood of half-round tiles over a door, from `top` on the wall down at `pitch` (radians) to `out` from it, on two timber struts."""
    low = top - out * math.tan(pitch)
    under = t / math.cos(pitch)
    b.quad(M["roof_under"], [(ha, 0.0, top - under), (ha, -out, low - under), (hb, -out, low - under), (hb, 0.0, top - under)])
    n = int((hb - ha) / 0.21)
    for k in range(n):                                                                                     # the tiles running down it, hollow and capped
        if not kept(rng, missing):
            continue
        u = ha + (k + 0.5) * (hb - ha) / n
        if k % 2 == 0:
            b.tube(M["tile"], (u, 0.0, top + 0.02), (u, -out - 0.03, low + 0.01), (hb - ha) / n * 0.62, n=6)
        else:
            b.tube(M["tile_b"], (u, 0.0, top + 0.06), (u, -out - 0.05, low + 0.05), (hb - ha) / n * 0.55, n=6)
    for u in (ha + 0.15, hb - 0.15):
        b.tube(M["timber"], (u, 0.0, top - 1.1), (u, -out + 0.3, low + 0.3 * math.tan(pitch) - under - 0.03), 0.06, n=6)


def stair(b, M, part, treads):
    """A stone stair hung on the wall (`treads` as solids/parts.py gives them): the treads and their worn noses."""
    out, tt = part["out"], part["t"]
    for a, c, top in treads:
        b.box(M["stone"], a + 0.005, c - 0.005, -out, 0.0, top - tt, top)
        b.box(M["step"], a + 0.005, c - 0.005, -out - 0.02, -out + 0.03, top - 0.05, top + 0.005)      # the worn nosing


def railing(b, M, posts, rails, h):
    """An iron railing: a post `h` high on each of `posts`, and a handrail `h` over each line of `rails` ((u, v, z), (u, v, z))."""
    for u, v, z in posts:
        b.tube(M["iron"], (u, v, z), (u, v, z + h), 0.015, n=5)
    for (ua, va, za), (uc, vc, zc) in rails:
        b.tube(M["iron"], (ua, va, za + h), (uc, vc, zc + h), 0.022, n=6)


def gate(b, M, line, z, top, rng=None, missing=0.0, step=0.11):
    """An iron gate or screen along `line` ((u0, v0), (u1, v1)) from z to `top`: bars with spear points every `step`, and three rails across them."""
    (u0, v0), (u1, v1) = line
    n = int(math.hypot(u1 - u0, v1 - v0) / step)
    for k in range(n + 1):
        if not kept(rng, missing):
            continue
        t = k / max(n, 1)
        u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
        b.tube(M["iron"], (u, v, z), (u, v, top - 0.1), 0.012, n=5)
        b.tube(M["iron"], (u, v, top - 0.1), (u, v, top), 0.02, n=4, r2=0.001)
    for zz in (z + 0.1, z + 1.2, top - 0.25):
        b.tube(M["iron"], (u0, v0, zz), (u1, v1, zz), 0.015, n=5)
