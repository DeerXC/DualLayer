"""The parts library in Blender (docs/ARCHITECTURE.md, Hand-made art): the art of the parts whose solids are island/solids/parts.py, drawn from the
same numbers of spec and on the same blocks. Each part has both moments; what twelve years did to it in B is its `age` in spec ("fallen": gone, with
its scar, stubs and debris) and a share of small pieces `missing` (bars, tiles), not a drawing of its own per building.

Like the kit (kit.py), a part is built in the frame of its wall: u along the face, v into the wall (out of it negative), z over the sea. The numbers here
are of what is only drawn (the steps of a corbel, the radius of a bar); a number that a solid has comes from spec through the caller.
"""
import math

from mathutils import Matrix

from island.solids import parts as SP

standing = SP.standing      # one rule for both readers: whether a part stands in a moment


def kept(rng, missing):
    """Whether a small piece of a part is still there: all of them when nothing is missing (and the random generator is not drawn)."""
    return missing <= 0.0 or rng.random() >= missing


def ring(b, mat, u, v, z, r=0.12, bar=0.035):
    """An iron ring hanging flat against a face (in the u-z plane at v), its top at z: `r` its radius, `bar` the radius of its iron (a ring a hand
    goes through, seen from the quay below)."""
    pts = [(u + r * math.sin(2 * math.pi * k / 8), v - bar, z - r + r * math.cos(2 * math.pi * k / 8)) for k in range(9)]
    for a, c in zip(pts, pts[1:]):
        b.tube(mat, a, c, bar, n=5)


def corbel(b, M, u, top, steps=(0.5, 0.35, 0.2), half=0.2, tall=0.3, narrow=0.03):
    """A stepped stone corbel under `top`, each step further out than the one under it (its first step as far out as its solid)."""
    for k, out in enumerate(steps):
        b.box(M["stone"], u - half + narrow * k, u + half - narrow * k, -out, 0.0, top - tall * (k + 1), top - tall * k)


def landing(b, M, grip, slab, corbel_us, sill, worn=0.3, ring_every=0.7):
    """A stone landing on its solid (`slab`: u0, u1, v0, v1, z0, z1 in the wall's frame), its edge a grip of pale worn stone (`worn` deep into its top)
    with iron rings under it every `ring_every` metres (DESIGN 3.7), on stepped corbels at `corbel_us`."""
    la, lb, v0, v1, z0, z1 = slab
    lo, lt = -v0, z1 - z0
    b.box(M["stone"], la, lb, -lo + worn, v1, z0, z1)
    b.box(grip, la, lb, -lo - 0.004, -lo + worn, sill - lt - 0.004, sill + 0.004)                     # the grip: worn pale by hands, its edge
    n = max(2, int(round((lb - la) / ring_every)))
    for k in range(n):
        ring(b, M["iron"], la + (k + 0.5) * (lb - la) / n, -lo - 0.004, sill - lt - 0.02)
    for u in corbel_us:
        corbel(b, M, u, sill - lt)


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


def stair(b, M, part, treads, moment, rng, base, debris=None, gap=4):
    """A stone stair hung on the wall (`treads` as SP.treads gives them). Standing: the treads and their worn noses. Fallen: the scar of each tread on
    the wall, the stubs of the treads from `keep_from` up (one in `gap` gone too), and its slabs on the ground at `base`: `debris` (u, v, turn, tilt) where
    the building places them, else as many as a third of the treads, scattered in front of the stair."""
    out, tt = part["out"], part["t"]
    if standing(part, moment):
        for a, c, top in treads:
            b.box(M["stone"], a + 0.005, c - 0.005, -out, 0.0, top - tt, top)
            b.box(M["step"], a + 0.005, c - 0.005, -out - 0.02, -out + 0.03, top - 0.05, top + 0.005)      # the worn nosing
        return
    age = part["age"]
    for k, (a, c, top) in enumerate(treads):
        b.box(M["base"], a - 0.01, c + 0.01, -0.006, 0.0, top - tt - 0.03, top + 0.02)                     # the scar of the tread on the wall
        if k >= age["keep_from"] and k % gap != 1:
            reach = age["stub_out"] * rng.uniform(0.55, 1.0)
            stub = Matrix.Translation(((a + c) / 2, -reach / 2, top - tt / 2)) @ Matrix.Rotation(rng.uniform(-0.12, 0.05), 4, "X")
            b.cube(M["stone"], stub, (c - a - 0.02, reach, tt))
    if debris is None:
        debris = [(rng.uniform(treads[0][0], treads[-1][1]), rng.uniform(-2.2, -0.5), rng.uniform(-1.2, 1.2), rng.uniform(-0.18, 0.18))
                  for _ in range(len(treads) // 3)]
    for (u, v, yaw, tilt) in debris:
        slab = Matrix.Translation((u, v, base + 0.06 + abs(tilt) * 0.4)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "Y")
        b.cube(M["stone"], slab, (out * rng.uniform(0.6, 0.95), 0.24, 0.12))


def railing(b, M, posts, rails, h):
    """An iron railing: a post `h` high on each of `posts`, and a handrail `h` over each line of `rails` ((u, v, z), (u, v, z))."""
    for u, v, z in posts:
        b.tube(M["iron"], (u, v, z), (u, v, z + h), 0.015, n=5)
    for (ua, va, za), (uc, vc, zc) in rails:
        b.tube(M["iron"], (ua, va, za + h), (uc, vc, zc + h), 0.022, n=6)


def stumps(b, M, pts):
    """What a fallen railing leaves: the stumps of its posts, bent, at `pts`."""
    for u, v, z in pts:
        b.tube(M["iron"], (u, v, z), (u + 0.02, v, z + 0.14), 0.015, n=5)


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


def lock(b, M, u, z):
    """A gate shut: a board on it (the office: shut for the fair), a chain and its lock, beside a gate at `u` that stands on z."""
    b.box(M["paint"], u - 0.05, u - 0.04, -0.75, -0.3, z + 1.25, z + 1.6)
    b.tube(M["iron_grey"], (u - 0.06, -0.05, z + 1.1), (u - 0.06, -0.2, z + 1.0), 0.02, n=5)
    b.box(M["iron"], u - 0.09, u - 0.03, -0.25, -0.17, z + 0.88, z + 0.98)
