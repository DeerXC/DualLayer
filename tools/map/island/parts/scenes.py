"""The scenes of the slice: what the rows of island/finds.py look like (docs/DESIGN.md 9).

A scene is a few low-poly props that tell what a person was doing (A) or what the storm and the years did (B), with no text. Big props (a stall, a table, barrels, a person) are
solid; small ones, cloth, planting and lights are only drawn. `dress` makes every scene of a moment; `scene_lamps` gives the lights of the scenes that have one.
"""
import math
import zlib

import numpy as np

from .. import spec
from ..geo import spline
from ..mesh import P
from .blocks import street_lamp, timber_pile, tone
from . import boats, harbour

# the cloaks of the people: muted (a person is a shape in a place, not a marker): the colours are those of the place, a little darker, so that the figure is read by its outline
COATS = dict(fisher=(0.30, 0.34, 0.40), boy=(0.62, 0.48, 0.30), woman=(0.52, 0.34, 0.34), elder=(0.40, 0.36, 0.32), keeper=(0.28, 0.34, 0.30), mason=(0.50, 0.46, 0.40), boatman=(0.22, 0.25, 0.28))
SKIN = (0.80, 0.64, 0.52)
GESTURE = dict(fisher='mend', boy='fish', woman='hand', elder='sit', keeper='lantern', mason='point')    # what each person is doing: the one gesture of the evening (A)
AWNING = dict(red=(0.82, 0.22, 0.18), blue=(0.2, 0.42, 0.58), gold=(0.92, 0.72, 0.22))
WARM = (1.0, 0.78, 0.46)


def box(mesh, role, x, y, z, sx, sy, sz, col, ang=0.0, solid=True, e=0.0, **kw):
    """A box standing on z (its base), centred on (x, y)."""
    with mesh.part(role, solid):
        mesh.box((x, y, z + sz / 2), (sx, sy, sz), ang, col, e=e, **kw)


def post(mesh, role, x, y, z, h, r, col, solid=False, n=8):
    with mesh.part(role, solid):
        mesh.cyl((x, y), r, r, z, z + h, col, n=n)


def glow(mesh, x, y, z, s=0.14, col=WARM):
    """A small light that is seen: a lit box (it is never stood on)."""
    box(mesh, 'lit', x, y, z, s, s, s, col, solid=False, e=1.0)


def person(mesh, x, y, z, moment, rng, coat='fisher', facing=0.0, **_):
    """A figure of A, built as a person is drawn: a cloak that is wide at the foot and narrows to the shoulders (a trapezoid in four rings), shoulders, a neck, a head with a hood or a hat, two
    arms, and one gesture that says what he is doing (mending a net, fishing, holding a hand out, sitting, holding a lantern, pointing). The figure faces `facing` (radians, from +y round
    to +x). Solid, so that he stands in the way as a person does: only the cloak is (a cylinder 0.55 m across at the foot).
    """
    col = COATS.get(coat, COATS['fisher'])
    g = GESTURE.get(coat, 'stand')
    ux, uy = math.sin(facing), math.cos(facing)                         # forward
    rx, ry = uy, -ux                                                    # to his right
    sit = g == 'sit'
    z0 = z + (0.0 if not sit else 0.0)
    with mesh.part('cloth', True):
        mesh.cyl((x, y), 0.30, 0.19, z0 + (0.42 if sit else 0.0), z0 + 0.85 if sit else z0 + 1.02, col, n=10)       # the cloak, wide at the foot
    with mesh.part('cloth', False):
        mesh.cyl((x, y), 0.19, 0.24, z0 + 1.02 if not sit else z0 + 0.85, z0 + 1.32 if not sit else z0 + 1.15, tone(col, 1.08), n=10)    # the chest and shoulders
        mesh.cyl((x, y), 0.07, 0.07, z0 + 1.32 if not sit else z0 + 1.15, z0 + 1.42 if not sit else z0 + 1.25, SKIN, n=6)           # the neck
        hz = (1.58 if not sit else 1.40)
        hx, hy = x + ux * 0.02, y + uy * 0.02                                                                                       # the head: three rings, a barrel of eight sides
        mesh.cyl((hx, hy), 0.075, 0.115, z0 + hz - 0.14, z0 + hz - 0.04, SKIN, n=8, k=0.7)
        mesh.cyl((hx, hy), 0.115, 0.125, z0 + hz - 0.04, z0 + hz + 0.06, SKIN, n=8, k=0.7)
        mesh.cyl((hx, hy), 0.125, 0.08, z0 + hz + 0.06, z0 + hz + 0.15, SKIN, n=8, k=0.7)
        if coat in ('fisher', 'mason', 'elder', 'boy', 'boatman'):                                                                              # a hat with a brim
            mesh.cyl((x, y), 0.20, 0.20, z0 + hz + 0.09, z0 + hz + 0.12, tone(col, 0.7), n=10)
            mesh.cyl((x, y), 0.12, 0.10, z0 + hz + 0.12, z0 + hz + 0.22, tone(col, 0.75), n=8)
        else:                                                                                                                        # a hood
            mesh.cyl((x - ux * 0.03, y - uy * 0.03), 0.16, 0.13, z0 + hz - 0.02, z0 + hz + 0.14, tone(col, 0.85), n=8)
        sh = z0 + (1.27 if not sit else 1.10)
        def arm(sx, up, fwd, out=0.0, r=0.045):
            """An arm from the shoulder (side sx = +1 right, -1 left), a tube to the hand: it goes `fwd` forward, `out` to the side and `up` up (negative: down)."""
            ax, ay = x + rx * sx * 0.22, y + ry * sx * 0.22
            hand = (ax + ux * fwd + rx * sx * out, ay + uy * fwd + ry * sx * out, sh + up)
            mesh.tube((ax, ay, sh), hand, r, r * 0.8, tone(col, 0.95), n=5)
            mesh.blob(np.array(hand), 0.05, 1.0, SKIN, rng, k=0.7, colvar=0.0)                  # the hand
        if g == 'mend':
            arm(+1, -0.50, 0.38, 0.06); arm(-1, -0.50, 0.38, 0.06)                      # both hands forward, low
        elif g == 'fish':
            arm(+1, 0.05, 0.55); arm(-1, -0.20, 0.30)                                  # a rod held out
            grip = (x + rx * 0.22 + ux * 0.55, y + ry * 0.22 + uy * 0.55, sh + 0.05)              # the rod, from the right hand
            mesh.tube(grip, (grip[0] + ux * 0.95, grip[1] + uy * 0.95, grip[2] + 0.95), 0.014, 0.008, (0.36, 0.28, 0.2), n=4)
        elif g == 'hand':
            arm(+1, -0.15, 0.55, 0.12); arm(-1, -0.6, 0.05, 0.05)                       # a hand held out, palm up
        elif g == 'point':
            arm(+1, 0.25, 0.55, 0.15); arm(-1, -0.6, 0.05, 0.05)                        # an arm raised and pointing
        elif g == 'lantern':
            arm(+1, -0.40, 0.45, 0.04); arm(-1, -0.6, 0.05, 0.05)
            mesh.box((x + ux * 0.45 + rx * 0.26, y + uy * 0.45 + ry * 0.26, z0 + 0.82), (0.12, 0.12, 0.16), 0.0, (1.0, 0.8, 0.45), e=1.0)   # the lantern in his hand
        else:
            arm(+1, -0.6, 0.05, 0.05); arm(-1, -0.6, 0.05, 0.05)
    if coat == 'keeper':
        glow(mesh, x + ux * 0.45 + rx * 0.26, y + uy * 0.45 + ry * 0.26, z0 + 0.82, 0.16)


def table_supper(mesh, x, y, z, moment, rng, plates=2, **_):
    """A table laid for supper, with chairs; in B the candle burns, the cloth stained by the tide."""
    cloth = (0.88, 0.84, 0.76) if moment == 'A' else (0.56, 0.58, 0.60)
    box(mesh, 'wood', x, y, z, 1.4, 0.8, 0.74, tone(P['wood'], 0.9))
    box(mesh, 'cloth', x, y, z + 0.74, 1.46, 0.86, 0.03, cloth, solid=False)
    for k in range(plates):
        box(mesh, 'plaster', x - 0.45 + 0.45 * k, y, z + 0.77, 0.26, 0.26, 0.03, (0.92, 0.9, 0.84), solid=False)
    for sx in (-0.9, 0.9):
        box(mesh, 'wood', x + sx, y, z, 0.4, 0.4, 0.46, tone(P['wood'], 0.8), solid=False)
    if plates > 2:
        box(mesh, 'wood', x, y + 0.65, z, 0.4, 0.4, 0.46, tone(P['wood'], 0.8), solid=False)
    glow(mesh, x, y, z + 0.8, 0.09, (1.0, 0.7, 0.35))


def planters(mesh, x, y, z, moment, rng, wild=False, **_):
    """Pots of herbs and flowers, tidy in A; in B (wild) bushes in the pots, a vine on the wall."""
    wild = (moment == 'B') if wild is None else wild
    for k in range(4):
        px, py = x - 1.0 + 0.66 * k, y + rng.uniform(-0.25, 0.25)
        post(mesh, 'stone', px, py, z, 0.38, 0.22, (0.72, 0.42, 0.28), solid=False)
        with mesh.part('foliage', False):
            mesh.blob(np.array([px, py, z + (0.62 if wild else 0.52)]), 0.3 if wild else 0.22, 0.8, P['scrub'] if wild else P['olive'], rng, colvar=0.15)
        if not wild:
            box(mesh, 'cloth', px, py, z + 0.66, 0.1, 0.1, 0.1, [(0.9, 0.3, 0.4), (0.95, 0.8, 0.3), (0.9, 0.9, 0.9)][k % 3], solid=False)


def two_walls(x, y, walls, reach=6.0):
    """The faces of the walls to either side of (x, y): the nearest point on the outline of a building in each of the two half-planes of the line through (x, y) that is across the way
    to the nearest of them, i.e. what a line hung across a lane meets on its two sides. Returns ((x, y, nx, ny), (x, y, nx, ny)) or None."""
    sn = snap_to_wall(x, y, walls, reach=reach)
    if sn is None:
        return None
    n1 = np.array([sn[2], sn[3]])
    from shapely.geometry import LineString, Point
    here = Point(x, y)
    ray = LineString([(x, y), (x - n1[0] * 2 * reach, y - n1[1] * 2 * reach)])                  # straight across, away from the first wall
    best = None
    for poly in walls:
        hit = ray.intersection(poly.exterior)
        if hit.is_empty:
            continue
        pts = [hit] if hit.geom_type == 'Point' else list(getattr(hit, 'geoms', []))
        for p in pts:
            if p.geom_type != 'Point':
                continue
            d = here.distance(p)
            if d > 0.05 and (best is None or d < best[0]):                                        # (not the wall that the first end is on)
                best = (d, p)
    if best is None:
        return None
    sn2 = snap_to_wall(best[1].x, best[1].y, walls, reach=0.3)
    return (sn[:4], sn2[:4]) if sn2 is not None else None


def line_end(mesh, end, h, floor_at):
    """What holds one end of a line at height h: an iron hook on the face of its wall, or a wooden post from the floor under it (span_ends)."""
    ex, ey, nx, ny, is_post = end
    if is_post:
        zf = floor_at(ex, ey)
        post(mesh, 'wood', ex, ey, zf, h + 0.12 - zf, 0.045, tone(P['wood'], 0.8))
    else:
        on_wall(mesh, 'iron', ex, ey, h - 0.04, (nx, ny), 0.06, 0.1, 0.08, P['dark'])


def washing_line(mesh, x, y, z, moment, rng, ends=None, floor_at=None, **_):
    """A line of washing from wall to wall, or between posts where there is no wall (`ends`, span_ends): a rope, the cloths hung along it, sagging a little."""
    if ends is None:
        return
    (ax_, ay_, nx1, ny1, _p1), (bx_, by_, nx2, ny2, _p2) = ends
    h = z + spec.HANG['at']['washing_line']
    for end in ends:
        line_end(mesh, end, h, floor_at)
    n = 12
    pts = []
    for k in range(n + 1):
        t = k / n
        pts.append((ax_ + (bx_ - ax_) * t + nx1 * 0.1 * (1 - t) + nx2 * 0.1 * t, ay_ + (by_ - ay_) * t + ny1 * 0.1 * (1 - t) + ny2 * 0.1 * t, h - 0.25 * 4 * t * (1 - t)))
    with mesh.part('cloth', False):
        for k in range(n):
            mesh.tube(pts[k], pts[k + 1], 0.01, 0.01, (0.4, 0.34, 0.26), n=4)
        cols = [(0.92, 0.9, 0.86), (0.72, 0.3, 0.3), (0.3, 0.46, 0.7), (0.9, 0.8, 0.4)]
        for k in range(1, n, 3):
            px, py, pz = pts[k]
            ux, uy = (bx_ - ax_), (by_ - ay_); L = max(np.hypot(ux, uy), 1e-6); ux, uy = ux / L, uy / L
            mesh.quad((px - ux * 0.2, py - uy * 0.2, pz), (px + ux * 0.2, py + uy * 0.2, pz), (px + ux * 0.17, py + uy * 0.17, pz - 0.6), (px - ux * 0.17, py - uy * 0.17, pz - 0.6), cols[(k // 3) % 4])


def nets_hung(mesh, x, y, z, moment, rng, ends=None, floor_at=None, **_):
    """Nets hung to dry across a lane: two curtains a body ducks under, each tied to a hook on a wall or to a post where there is none (`ends`, span_ends)."""
    if ends is None:
        return
    (ax_, ay_, nx1, ny1, p1), (bx_, by_, nx2, ny2, p2) = ends
    h = z + spec.HANG['at']['nets_hung']
    ux, uy = bx_ - ax_, by_ - ay_
    d = max(math.hypot(ux, uy), 1e-9)
    sx, sy = -uy / d, ux / d                                           # across the line: the second curtain hangs 0.9 m beside the first
    for k in range(2):
        off = 0.9 * k
        ax2, ay2 = ax_ + sx * off, ay_ + sy * off
        bx2, by2 = bx_ + sx * off, by_ + sy * off
        line_end(mesh, (ax2, ay2, nx1, ny1, p1), h, floor_at)
        line_end(mesh, (bx2, by2, nx2, ny2, p2), h, floor_at)
        with mesh.part('cloth', False):
            mesh.quad((ax2 + nx1 * 0.1, ay2 + ny1 * 0.1, h), (bx2 + nx2 * 0.1, by2 + ny2 * 0.1, h), (bx2 + nx2 * 0.1, by2 + ny2 * 0.1, h - 0.65), (ax2 + nx1 * 0.1, ay2 + ny1 * 0.1, h - 0.65), (0.58, 0.52, 0.42))


def hooks_row(mesh, x, y, z, moment, rng, facing=(0.0, -1.0), up=1.9, band=1.0, **_):
    """Five iron hooks in a row on a wall, `up` metres over the floor, and the tide line (B) as a band along it, `band` up: all on the face, along the wall
    (on a low wall beside a lane both are lower: the hooks would be over its top)."""
    ax, ay = -facing[1], facing[0]
    for k in range(5):
        u = -1.2 + 0.6 * k
        on_wall(mesh, 'iron', x + ax * u, y + ay * u, z + up, facing, 0.07, 0.12, 0.07, tone(P['dark'], 1.8))
    on_wall(mesh, 'plaster', x, y, z + band, facing, 3.2, 0.04, 0.08, (0.44, 0.5, 0.52))


def paper_lanterns(mesh, x, y, z, moment, rng, **_):
    """The fair's paper lanterns along the mole (A): poles on its harbour side, a rope strung between them that sags, and round lanterns hung from it,
    each on its own short string, so that nothing floats."""
    lt = spec.MOLE_LANTERNS
    pts = spline(spec.MOLE, 120)
    poles = []
    for i, p in enumerate(pts):
        if not lt['x'][0] < p[0] < lt['x'][1]:
            continue
        if poles and math.hypot(p[0] - poles[-1][0], p[1] - poles[-1][1]) < lt['span']:
            continue
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        nrm = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-9)
        if nrm[1] < 0:
            nrm = -nrm                                                    # toward the harbour
        poles.append(p + nrm * (spec.MOLE_WIDTH / 2 - 0.25))
    top = spec.MOLE_TOP + lt['pole']
    colours = [(1.0, 0.45, 0.3), (1.0, 0.8, 0.4), (0.9, 0.5, 0.6)]
    for k, q in enumerate(poles):
        post(mesh, 'wood', q[0], q[1], spec.MOLE_TOP, lt['pole'] + 0.1, 0.05, tone(P['wood'], 0.8))
        if k == 0:
            continue
        a = poles[k - 1]
        rope = []
        for j in range(9):                                               # the rope: a parabola, near enough to the catenary of a light rope
            t = j / 8
            rope.append((a[0] + (q[0] - a[0]) * t, a[1] + (q[1] - a[1]) * t, top - lt['sag'] * 4 * t * (1 - t)))
        with mesh.part('cloth', False):
            for j in range(8):
                mesh.tube(rope[j], rope[j + 1], 0.012, 0.012, (0.35, 0.3, 0.25), n=4, cap=False)
        for j in (3, 5):                                                 # two lanterns in each span, under the rope
            r = rope[j]
            with mesh.part('cloth', False):
                mesh.tube(r, (r[0], r[1], r[2] - 0.25), 0.006, 0.006, (0.35, 0.3, 0.25), n=3, cap=False)
            with mesh.part('lit', False):                                  # round in the middle, gathered at the ends
                c = colours[(k + j) % 3]
                mesh.cyl((r[0], r[1]), 0.08, 0.17, r[2] - 0.6, r[2] - 0.42, c, n=8, e=1.0)
                mesh.cyl((r[0], r[1]), 0.17, 0.08, r[2] - 0.42, r[2] - 0.25, c, n=8, e=1.0)


def nest(mesh, x, y, z, moment, rng, lift=0.0, along=0.0, **_):
    """Twigs and three birds in a row along the direction `along`, `lift` metres over the floor of the place: 0 on the stone itself, where the twigs lie anywhere; on a tie beam (spec.TIE)
    they stay on its width."""
    ux, uy = math.cos(along), math.sin(along)
    wide = 0.6 if lift == 0.0 else 0.04
    for k in range(5):
        s, c = rng.uniform(-0.6, 0.6), rng.uniform(-wide, wide)
        box(mesh, 'wood', x + ux * s - uy * c, y + uy * s + ux * c, z + lift, rng.uniform(0.3, 0.6), 0.06, 0.06, tone(P['wood'], 0.7),
            ang=along + (rng.uniform(0, 3) if lift == 0.0 else rng.uniform(-0.3, 0.3)), solid=False)
    for k in range(3):
        with mesh.part('plaster', False):
            mesh.blob(np.array([x + ux * (0.5 * k - 0.5), y + uy * (0.5 * k - 0.5), z + lift + 0.12]), 0.13, 0.8, (0.92, 0.92, 0.9), rng, colvar=0.03)


def ring_line(mesh, x, y, z, moment, rng, **_):
    """A ring in the walk of the mole with a line still tied to it, lying slack along the stone."""
    mooring_ring(mesh, x, y, z)
    pts = [(x, y, z + 0.04)] + [(x + 0.12 * math.sin(k * 1.3), y - 0.25 * k, z + 0.02) for k in range(1, 6)]
    with mesh.part('cloth', False):
        for a, b in zip(pts, pts[1:]):
            mesh.tube(a, b, 0.012, 0.012, (0.5, 0.46, 0.38), n=4, cap=False)


def mole_lamp(mesh, x, y, z, moment, rng, **_):
    """The harbour lamp on the mole: lit in A; in B its panes are dark and broken."""
    if moment == 'A':
        street_lamp(mesh, x, y, z, 2.6, WARM, 1.0)
    else:
        street_lamp(mesh, x, y, z, 2.6, (0.3, 0.34, 0.4), 0.0)


def stall(mesh, x, y, z, moment, rng, awning='red', **_):
    """A stall of the fair (A): a counter, four posts, a striped awning, goods."""
    col = AWNING[awning]
    box(mesh, 'wood', x, y, z, 2.2, 1.0, 1.0, tone(P['wood'], 0.95))
    for sx in (-1.0, 1.0):                                                                  # posts under both edges of the awning: it rests on them
        post(mesh, 'wood', x + sx, y - 0.68, z, 2.3, 0.05, tone(P['wood'], 0.8))
        post(mesh, 'wood', x + sx, y + 0.58, z, 2.7, 0.05, tone(P['wood'], 0.8))
    for k in range(4):
        with mesh.part('cloth', False):
            mesh.quad((x - 1.1 + k * 0.55, y - 0.7, z + 2.3), (x - 1.1 + (k + 1) * 0.55, y - 0.7, z + 2.3), (x - 1.1 + (k + 1) * 0.55, y + 0.6, z + 2.7),
                      (x - 1.1 + k * 0.55, y + 0.6, z + 2.7), col if k % 2 == 0 else (0.94, 0.9, 0.78))
    for k in range(3):
        box(mesh, 'wood', x - 0.6 + 0.6 * k, y, z + 1.0, 0.3, 0.3, 0.2, [(0.9, 0.6, 0.3), (0.5, 0.64, 0.4), (0.8, 0.4, 0.3)][k], solid=False)
    glow(mesh, x, y - 0.45, z + 2.15, 0.12)
    post(mesh, 'iron', x, y - 0.45, z + 2.21, 0.12, 0.01, P['dark'])                        # the lantern hangs from the awning


def barrels(mesh, x, y, z, moment, rng, **_):
    col = (0.5, 0.36, 0.24) if moment == 'A' else (0.62, 0.6, 0.56)
    for k in range(3):
        px = x + 0.7 * (k % 2) - 0.35
        py = y + 0.6 * (k // 2) * (1 if moment == 'A' else 0.4)
        with mesh.part('wood', True):
            mesh.cyl((px, py), 0.34, 0.3, z, z + 0.85 if moment == 'A' else z + 0.55, col, n=10)
        with mesh.part('iron', False):                                                      # a round hoop, a hair outside the staves
            mesh.cyl((px, py), 0.345, 0.34, z + 0.27, z + 0.33, P['dark'], n=10, cap=False)


def pile_marks(mesh, x, y, z, moment, rng, **_):
    """What lasts (DESIGN 10.7): four tarred piles of the old pier standing 1.2 m over the deck, worn round at the head, one with a hoop and a line still wound on it; and two posts
    of pale raw wood beside them rotted down to splintered stubs."""
    with mesh.part('iron', False):
        for k in range(4):
            px, py = x + 1.6 * (k % 2) - 0.8, y + 3.0 * (k // 2) - 1.5
            timber_pile(mesh, px, py, z - 0.4, z + 1.2 + rng.uniform(-0.1, 0.1), 0.15, harbour.TAR, rng, band=0.15 if k == 1 else None)
        px, py = x + 0.8, y - 1.5
        for h in (0.75, 0.83, 0.91):                                           # the line wound three times round the first pile on the east
            ring = [(px + 0.155 * math.cos(a), py + 0.155 * math.sin(a), z + h + 0.02 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)]
            for a, b in zip(ring, ring[1:]):
                mesh.tube(a, b, 0.012, 0.012, (0.5, 0.46, 0.38), n=5, cap=False)
    with mesh.part('wood', False):
        for k in range(2):
            timber_pile(mesh, x + 2.2 * k - 1.1, y + 4.2, z - 0.4, z + 0.12, 0.14, (0.55, 0.52, 0.44), rng, broken=True)


def mooring_ring(mesh, x, y, z):
    """An iron ring for a boat's line, as it is set in the stone of a quay: a plate let into the stone, a staple, and the ring standing in it."""
    with mesh.part('iron', False):
        mesh.box((x, y, z + 0.01), (0.2, 0.12, 0.04), 0.0, P['dark'])
        ring = [(x + 0.1 * math.cos(a), y, z + 0.13 + 0.1 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)]
        for a, b in zip(ring, ring[1:]):
            mesh.tube(a, b, 0.015, 0.015, P['dark'], n=4, cap=False)


def rings(mesh, x, y, z, moment, rng, **_):
    for k in range(3):
        mooring_ring(mesh, x + 2.4 * k, y, z)


def shelf(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'wood', x, y, z + 1.0, 1.6, 0.3, 0.06, tone(P['wood'], 0.7), solid=False)
    for k, col in enumerate([(0.2, 0.2, 0.22), (0.5, 0.64, 0.56), (0.7, 0.3, 0.3)]):
        box(mesh, 'wood', x - 0.5 + 0.5 * k, y, z + 1.06, 0.2, 0.2, 0.2, col, solid=False)


def lamp_stand(mesh, x, y, z, moment, rng, **_):
    post(mesh, 'iron', x, y, z, 1.6, 0.05, P['dark'])
    glow(mesh, x, y, z + 1.6, 0.22)


def rope_coil(mesh, x, y, z, moment, rng, **_):
    with mesh.part('cloth', False):
        mesh.cyl((x, y), 0.4, 0.4, z, z + 0.22, (0.28, 0.2, 0.14), n=10)
    box(mesh, 'wood', x + 0.9, y + 0.4, z, 0.12, 0.12, 0.3, (0.62, 0.6, 0.52), solid=False)


def brazier(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'wood', x - 1.0, y, z, 1.8, 0.45, 0.42, tone(P['wood'], 0.55))
    post(mesh, 'iron', x + 0.6, y, z, 0.7, 0.3, (0.2, 0.2, 0.22), solid=True)
    glow(mesh, x + 0.6, y, z + 0.75, 0.28, (1.0, 0.5, 0.22))


def cradle(mesh, x, y, z, moment, rng, **_):
    """The old cradle of the slipway: two rails laid on the slope of the slipway, from the quay down into the water."""
    with mesh.part('iron', False):
        for sx in (-0.8, 0.8):
            ya, yb = y + 3.3, y - 1.7
            mesh.box((x + sx, ya, harbour.slipway_z(ya) + 0.04), (0.1, 0.1, 0.08), 0.0, (0.3, 0.26, 0.24))            # the stop at the head of the rail
            pts = [(x + sx, yy, harbour.slipway_z(yy) + 0.04) for yy in np.linspace(ya, yb, 6)]
            for p0, p1 in zip(pts, pts[1:]):
                mesh.tube(p0, p1, 0.045, 0.045, (0.3, 0.26, 0.24), n=4)
    if moment == 'A':
        for k in range(2):
            plank_crate(mesh, x - 1.6 + 3.2 * k, y + 3.2, z, 1.1, (0.78, 0.66, 0.42))


def plank_crate(mesh, x, y, z, s, col):
    """A crate of planks standing on z, `s` on a side (the battened look of looks.crate, for a crate that is only scenery): the solid box, and drawn over it the battens of its frame round its edges, darker."""
    box(mesh, 'wood', x, y, z, s, s, s, col)
    b, dark = 0.07, tone(col, 0.62)
    with mesh.part('wood', False):
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):                                                              # the corner battens
                mesh.box((x + sx * (s / 2 - b / 2 + 0.01), y + sy * (s / 2 - b / 2 + 0.01), z + s / 2), (b, b, s), 0.0, dark)
        for zz in (z + b / 2, z + s - b / 2):                                                   # the rims at the foot and the top
            for ang in (0.0, math.pi / 2):
                for side in (-1.0, 1.0):
                    o = side * (s / 2 - b / 2 + 0.01)
                    cx, cy = (x, y + o) if ang == 0.0 else (x + o, y)
                    mesh.box((cx, cy, zz), (s + 0.02, b, b), ang, dark)


def cat_saucer(mesh, x, y, z, moment, rng, **_):
    if moment == 'A':
        with mesh.part('cloth', False):
            mesh.blob(np.array([x, y, z + 0.18]), 0.2, 0.7, (0.3, 0.28, 0.28), rng, colvar=0.04)
    else:
        box(mesh, 'stone', x, y, z, 0.24, 0.24, 0.04, (0.86, 0.84, 0.78), solid=False)


def boat_ribs(mesh, x, y, z, moment, rng, floor_at=None, **_):
    """The ribs of a boat left on the shore: its keel and ribs bedded in the sand and stones, driftwood beside them, a pool. Each piece is laid on the
    floor where it lies (`floor_at`): the shore slopes, and set at the height of the middle the far pieces stood off it."""
    floor_at = floor_at or (lambda px, py: z)
    for k in range(6):
        px = x - 1.5 + 0.6 * k
        box(mesh, 'wood', px, y, floor_at(px, y) + 0.1, 0.08, 1.3 - 0.1 * abs(k - 2.5), 0.1, tone(P['wood'], 0.5), solid=False, tilt=(0, 0.5))
    keel = [(x - 1.7, y, floor_at(x - 1.7, y) - 0.05), (x + 1.7, y, floor_at(x + 1.7, y) - 0.05)]
    with mesh.part('wood', False):
        mesh.tube(keel[0], keel[1], 0.08, 0.08, tone(P['wood'], 0.45), n=4)
    for k in range(3):
        px, py = x + 2.0 + k * 0.8, y + 1.2 - 0.5 * k
        box(mesh, 'wood', px, py, floor_at(px, py) - 0.08, 1.6, 0.18, 0.18, (0.6, 0.55, 0.48), ang=0.3 * k, solid=False)
    with mesh.part('plaster', False):
        mesh.quad((x - 5.0, y - 3.0, z + 0.05), (x - 3.0, y - 3.4, z + 0.05), (x - 2.6, y - 1.8, z + 0.05), (x - 4.6, y - 1.6, z + 0.05), (0.24, 0.4, 0.46))


def skiff(mesh, x, y, z, moment, rng, off=(0.0, 0.0), coat='boatman', facing=0.0, **_):
    """The boatman of the first minute (docs/DESIGN.md 10.6) standing in his skiff, which lies on the water (FLOAT) along the pier: a hull half under the water, its two sides
    and a thwart, all drawn and not stood on (the traveller does not step back into the boat); the man is solid, as every person is. The place of the find is on the pier edge,
    where he is heard and read (a find stands on a floor of the plan); the skiff lies `off` (metres) from it."""
    x, y = x + off[0], y + off[1]
    z += 0.15                                                           # the floor of the skiff over the water
    boats.skiff_hull(mesh, x, y, z - 0.05, math.pi / 2)
    person(mesh, x, y + 0.3, z, moment, rng, coat=coat, facing=facing)


def bench(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'wood', x, y, z + 0.42, 1.8, 0.45, 0.08, tone(P['wood'], 1.0))
    box(mesh, 'wood', x, y + 0.2, z + 0.5, 1.8, 0.06, 0.42, tone(P['wood'], 1.0), solid=False)       # the back, standing on the seat's back edge
    for sx in (-0.7, 0.7):
        box(mesh, 'wood', x + sx, y, z, 0.1, 0.4, 0.42, tone(P['wood'], 0.7), solid=False)


def trough(mesh, x, y, z, moment, rng, **_):
    """A stone trough and the iron pump at its end: a post on the ground, a spout over the water."""
    box(mesh, 'stone', x, y, z, 1.8, 0.6, 0.5, tone(P['stone'], 0.85))
    post(mesh, 'iron', x + 1.05, y, z, 0.95, 0.06, P['dark'])
    box(mesh, 'iron', x + 0.9, y, z + 0.72, 0.3, 0.05, 0.05, P['dark'], solid=False)


def stubs(mesh, x, y, z, moment, rng, **_):
    for k in range(4):
        post(mesh, 'wood', x + 0.5 * k - 0.75, y + rng.uniform(-0.3, 0.3), z, 0.25, 0.09, (0.78, 0.72, 0.6))
    box(mesh, 'cloth', x + 0.2, y, z, 0.5, 0.3, 0.04, (0.3, 0.24, 0.18), solid=False)


def net_mender(mesh, x, y, z, moment, rng, **_):
    with mesh.part('cloth', False):
        mesh.quad((x - 1.2, y - 1.0, z + 0.05), (x + 1.2, y - 1.0, z + 0.05), (x + 1.2, y + 0.9, z + 0.05), (x - 1.2, y + 0.9, z + 0.05), (0.56, 0.5, 0.4))
    box(mesh, 'wood', x + 0.6, y - 0.8, z, 0.5, 0.5, 0.45, tone(P['wood'], 0.8), solid=False)


def stone_pile(mesh, x, y, z, moment, rng, **_):
    for k in range(6):
        box(mesh, 'stone', x + rng.uniform(-0.7, 0.7), y + rng.uniform(-0.5, 0.5), z + 0.3 * (k // 3), rng.uniform(0.5, 0.8), rng.uniform(0.4, 0.6), 0.3, tone(P['stone'], rng.uniform(0.8, 1.0)),
            ang=rng.uniform(0, 3))


def crates(mesh, x, y, z, moment, rng, **_):
    for k in range(3):
        box(mesh, 'wood', x + 0.6 * (k % 2) - 0.3, y, z + 0.5 * (k // 2), 0.55, 0.55, 0.5, tone(P['wood'], 1.0 + 0.1 * k))
    with mesh.part('foliage', False):
        mesh.blob(np.array([x, y, z + 0.62]), 0.2, 0.5, (0.74, 0.28, 0.2), rng, colvar=0.1)


def on_wall(mesh, role, x, y, z, nrm, w, d, h, col, solid=False, e=0.0):
    """A box on the face of a wall: (x, y) is the point on the face, nrm its outward normal; the box is w wide along the wall, d deep (out of it), h high from z; its back is on the face."""
    nx, ny = nrm
    ang = math.atan2(nx, -ny)                                    # the long side along the wall
    cx, cy = x + nx * d / 2, y + ny * d / 2
    with mesh.part(role, solid):
        mesh.box((cx, cy, z + h / 2), (w, d, h), ang, col, e=e)


def shrine(mesh, x, y, z, moment, rng, facing=(0.0, -1.0), pier=False, **_):
    """A niche with a candle in a wall: a stone frame on the face of the wall, 0.7 m wide and 0.9 m high from 0.9 m over the floor, a dark recess in it, and the candle.
    `pier`: no wall there is as high as it (dress): it is a wayside shrine on a stone pier of its own from the floor, under a small cap."""
    if pier:
        on_wall(mesh, 'stone', x, y, z, facing, 0.8, 0.3, 1.86, tone(P['stone'], 0.82), solid=True)
        on_wall(mesh, 'stone', x - facing[0] * 0.05, y - facing[1] * 0.05, z + 1.86, facing, 0.94, 0.52, 0.1, tone(P['stone'], 0.95))
        x, y = x + facing[0] * 0.3, y + facing[1] * 0.3
    on_wall(mesh, 'stone', x, y, z + 0.9, facing, 0.7, 0.14, 0.9, tone(P['stone'], 0.9))
    on_wall(mesh, 'plaster', x + facing[0] * 0.14, y + facing[1] * 0.14, z + 1.1, facing, 0.4, 0.04, 0.4, (0.2, 0.18, 0.2))
    glow(mesh, x + facing[0] * 0.2, y + facing[1] * 0.2, z + 1.15, 0.1, (1.0, 0.72, 0.4))


def lemon_tree(mesh, x, y, z, moment, rng, **_):
    post(mesh, 'wood', x, y, z, 2.2, 0.12, (0.34, 0.26, 0.2))
    with mesh.part('foliage', False):
        mesh.blob(np.array([x, y, z + 2.6]), 1.1, 0.8, (0.34, 0.5, 0.3), rng, colvar=0.1)
    for k in range(5):                                                                      # lemons in the skin of the crown
        a, e = rng.uniform(0, 2 * math.pi), rng.uniform(-0.6, 0.5)
        box(mesh, 'cloth', x + 1.0 * math.cos(a) * math.cos(e), y + 1.0 * math.sin(a) * math.cos(e), z + 2.6 + 0.8 * math.sin(e) - 0.06, 0.12, 0.12, 0.12,
            (0.95, 0.85, 0.3), solid=False)


def ledger_desk(mesh, x, y, z, moment, rng, ang=0.0, **_):      # (the keyword against_wall of the table goes to **_)
    box(mesh, 'wood', x, y, z, 2.0, 0.7, 0.95, tone(P['wood'], 0.85), ang=ang)
    box(mesh, 'plaster', x, y, z + 0.95, 0.5, 0.35, 0.05, (0.9, 0.86, 0.74), ang=ang, solid=False)


def sign(mesh, x, y, z, moment, rng, facing=(0.0, -1.0), **_):
    """A shop sign on a bracket from a wall: an iron arm out of the face, a board hung from its end."""
    on_wall(mesh, 'iron', x, y, z + 2.3, facing, 0.06, 0.9, 0.06, P['dark'])
    on_wall(mesh, 'wood', x + facing[0] * 0.8, y + facing[1] * 0.8, z + 1.6, facing, 0.9, 0.05, 0.55, tone(P['wood'], 0.7))


def signpost(mesh, x, y, z, moment, rng, **_):
    """A shop sign on its own post, in the rubble where a shop stood: a post of timber, a board hung from an iron arm, slanted."""
    post(mesh, 'wood', x, y, z, 1.9, 0.06, tone(P['wood'], 0.5))
    box(mesh, 'iron', x + 0.35, y, z + 1.75, 0.7, 0.04, 0.04, P['dark'], solid=False)
    box(mesh, 'wood', x + 0.45, y, z + 1.4, 0.7, 0.05, 0.4, tone(P['wood'], 0.7), solid=False, ang=0.4)


def gate(mesh, x, y, z, moment, rng, floor_at=None, **_):
    """A gate of two posts, open (A) or off its hinges (B). Each post stands on the floor under itself: the orchard gate stands at a terrace's edge, its posts 0.66 m apart in height
    (from one floor for both, one post hung in the air, held only by an olive that happened to touch it)."""
    for sx in (-0.7, 0.7):
        post(mesh, 'wood', x + sx, y, floor_at(x + sx, y) if floor_at else z, 1.4, 0.07, tone(P['wood'], 0.8))
    if moment == 'A':
        box(mesh, 'wood', x - 0.7, y - 0.4, z + 0.3, 0.06, 0.8, 0.9, tone(P['wood'], 0.9), solid=False)
    else:
        box(mesh, 'wood', x, y, z + 0.05, 1.2, 0.6, 0.07, tone(P['wood'], 0.5), ang=0.4, solid=False)


def ladders_baskets(mesh, x, y, z, moment, rng, wild=False, **_):
    """A ladder and three baskets: in A the ladder stands leaning, its feet on the floor; in B (wild) it lies on the floor."""
    wild = (moment == 'B') if wild is None else wild
    if not wild:
        with mesh.part('wood', False):
            col = tone(P['wood'], 0.8)
            for sy in (-0.22, 0.22):                                                       # the two rails, from the floor up and over
                mesh.tube((x - 1.25, y + sy, z), (x - 0.6, y + sy, z + 2.3), 0.035, 0.03, col, n=4)
            for k in range(1, 7):                                                         # the rungs
                f = k / 7.0
                mesh.tube((x - 1.25 + 0.65 * f, y - 0.22, z + 2.3 * f), (x - 1.25 + 0.65 * f, y + 0.22, z + 2.3 * f), 0.02, 0.02, col, n=4)
    else:
        box(mesh, 'wood', x - 0.9, y, z + 0.1, 2.4, 0.5, 0.08, tone(P['wood'], 0.6), solid=False, ang=0.2)
    for k in range(3):
        post(mesh, 'wood', x + 0.5 * k, y + 0.6, z, 0.4, 0.22, (0.66, 0.54, 0.34) if not wild else (0.34, 0.44, 0.3), solid=False)


def well(mesh, x, y, z, moment, rng, **_):
    """A well in a court: a stone ring, a post and a beam, a bucket (A, on its rope: the rope is a line); dry in B, the bucket on the ground."""
    with mesh.part('stone', True):
        mesh.cyl((x, y), 0.8, 0.8, z, z + 0.85, tone(P['stone'], 0.9), n=12, capcol=tone(P['stone'], 0.6))
    for sx in (-0.7, 0.7):
        post(mesh, 'wood', x + sx, y, z + 0.8, 1.7, 0.06, tone(P['wood'], 0.75))
    box(mesh, 'wood', x, y, z + 2.45, 1.6, 0.1, 0.1, tone(P['wood'], 0.75), solid=False)
    if moment == 'A':
        box(mesh, 'wood', x, y, z + 1.6, 0.3, 0.3, 0.3, tone(P['wood'], 0.9), solid=False)
        box(mesh, 'cloth', x, y, z + 1.9, 0.02, 0.02, 0.55, (0.5, 0.44, 0.34), solid=False)
    else:
        box(mesh, 'wood', x + 1.1, y + 0.3, z, 0.3, 0.3, 0.3, tone(P['wood'], 0.55), ang=0.5, solid=False)


def beehives(mesh, x, y, z, moment, rng, **_):
    """Three straw hives on a stone bench (A: a hum, a beekeeper's veil on a peg); in B the hives are empty and the grass is long."""
    box(mesh, 'stone', x, y, z, 2.4, 0.6, 0.45, tone(P['stone'], 0.9))
    for k in range(3):
        with mesh.part('wood', False):
            mesh.cyl((x - 0.8 + 0.8 * k, y), 0.3, 0.12, z + 0.45, z + 0.95, (0.84, 0.7, 0.36) if moment == 'A' else (0.6, 0.56, 0.44), n=8, capcol=(0.8, 0.66, 0.34))


def oilskins(mesh, x, y, z, moment, rng, **_):
    """The keeper's oilskins on pegs by the door of the lighthouse: yellow and wet (A), stiff and white with salt (B)."""
    for k in range(3):
        px = x + 0.45 * k
        box(mesh, 'iron', px, y, z + 1.7, 0.05, 0.1, 0.05, P['dark'], solid=False)
        box(mesh, 'cloth', px, y - 0.05, z + 0.7, 0.34, 0.12, 1.0, (0.86, 0.7, 0.22) if moment == 'A' else (0.72, 0.72, 0.68), solid=False)


def pews(mesh, x, y, z, moment, rng, **_):
    """The pews of the nave (spec.PEWS): rows across it that face the altar in the west, on both sides of the aisle of the door's line; each a seat on
    its ends and a back. In B some are pushed askew by the people who sheltered here."""
    w = spec.PEWS
    c, wall = spec.CHURCH, spec.CHURCH['wall']
    y_s, y_n = c['c'][1] - c['d'] / 2 + wall + w['clear'], c['c'][1] + c['d'] / 2 - wall - w['clear']
    for k, cx in enumerate(w['rows']):
        for side, (a0, a1) in enumerate(((y_s, w['aisle'][0]), (w['aisle'][1], y_n))):
            cy, long = (a0 + a1) / 2, a1 - a0
            ang = 0.0
            if moment == 'B' and (k + side) % 3 == 0:
                ang = rng.choice((-1.0, 1.0)) * rng.uniform(0.12, 0.28)
            box(mesh, 'wood', cx, cy, z + w['seat'] - 0.3, w['deep'], long, 0.3, tone(P['wood'], 0.9), ang=ang)
            box(mesh, 'wood', cx + w['deep'] / 2, cy, z, 0.08, long, w['back'], tone(P['wood'], 0.82), ang=ang, solid=False)
            for end in (-1, 1):
                box(mesh, 'wood', cx + 0.02, cy + end * (long / 2 - 0.04), z, w['deep'] + 0.12, 0.08, w['back'] - 0.2, tone(P['wood'], 0.75), ang=ang, solid=False)


def altar(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'stone', x, y, z, 0.9, 2.0, 1.0, tone(P['stone'], 0.95))
    box(mesh, 'cloth', x, y, z + 1.0, 1.0, 2.1, 0.04, (0.88, 0.84, 0.76) if moment == 'A' else (0.55, 0.56, 0.6), solid=False)
    box(mesh, 'wood', x - 0.3, y, z + 1.04, 0.06, 0.06, 0.6, tone(P['wood'], 0.7), solid=False)       # a small cross standing on the cloth
    box(mesh, 'wood', x - 0.3, y, z + 1.44, 0.06, 0.3, 0.06, tone(P['wood'], 0.7), solid=False)


def tally(mesh, x, y, z, moment, rng, facing=(0.0, -1.0), **_):
    """The ringer's tally on the wall of the tower: rows of marks in fives, on the face of the wall."""
    ax, ay = -facing[1], facing[0]
    for r in range(3):
        for k in range(10):
            u = 0.12 * k + 0.12 * (k // 5)
            on_wall(mesh, 'plaster', x + ax * u, y + ay * u, z + 1.4 + 0.18 * r, facing, 0.03, 0.02, 0.12, (0.2, 0.17, 0.15))


def chair(mesh, x, y, z, moment, rng, **_):
    """The ringer's chair: a seat, a back, four legs; in B it stands where he left it."""
    box(mesh, 'wood', x, y, z + 0.4, 0.5, 0.5, 0.06, tone(P['wood'], 0.9), solid=False)
    box(mesh, 'wood', x - 0.22, y, z + 0.46, 0.05, 0.5, 0.7, tone(P['wood'], 0.9), solid=False)       # the back, from the seat up
    for sx in (-0.2, 0.2):
        for sy in (-0.2, 0.2):
            box(mesh, 'wood', x + sx, y + sy, z, 0.05, 0.05, 0.4, tone(P['wood'], 0.8), solid=False)


def candles(mesh, x, y, z, moment, rng, facing=(0.0, -1.0), pier=False, **_):
    """Candles burned down to their dishes, in a row on a ledge on a wall (a stone ledge on the face, 0.15 m deep; the lights of the nave are the thing `bell wheel`).
    `pier`: no wall there is as high as the ledge (dress): 'floor', the ledge is the top of a low stone bench from the floor; 'top', their floor is the top of
    a wall: they stand on it."""
    ax, ay = -facing[1], facing[0]
    up = 0.0 if pier == 'top' else 0.9                                  # on the top of a wall they stand on its stone, with no ledge
    if pier == 'floor':
        on_wall(mesh, 'stone', x + ax * 0.7, y + ay * 0.7, z, facing, 1.7, 0.18, 0.85, tone(P['stone'], 0.8))
    if pier != 'top':
        on_wall(mesh, 'stone', x + ax * 0.7, y + ay * 0.7, z + 0.85, facing, 1.8, 0.2, 0.05, tone(P['stone'], 0.9))
    for k in range(5):
        u = 0.35 * k
        on_wall(mesh, 'plaster', x + ax * u, y + ay * u, z + up, facing, 0.1, 0.1, 0.1 + 0.03 * (k % 3), (0.9, 0.88, 0.8))


def coffins(mesh, x, y, z, moment, rng, **_):
    """Stone coffins along the wall of the crypt."""
    for k in range(2):
        box(mesh, 'stone', x + 2.2 * k, y, z, 1.9, 0.7, 0.55, tone(P['stone'], 0.8))
        box(mesh, 'stone', x + 2.2 * k, y, z + 0.55, 1.9, 0.7, 0.08, tone(P['stone'], 0.7), solid=False)


BUILDERS = {k: v for k, v in dict(signpost=signpost, well=well, beehives=beehives, oilskins=oilskins, pews=pews, altar=altar, tally=tally, chair=chair, candles=candles, coffins=coffins, person=person, table_supper=table_supper, planters=planters, washing_line=washing_line, nets_hung=nets_hung, hooks_row=hooks_row,
                                  paper_lanterns=paper_lanterns, nest=nest, ring_line=ring_line, mole_lamp=mole_lamp, stall=stall, barrels=barrels, pile_marks=pile_marks,
                                  rings=rings, shelf=shelf, lamp_stand=lamp_stand, rope_coil=rope_coil, brazier=brazier, cradle=cradle, cat_saucer=cat_saucer,
                                  boat_ribs=boat_ribs, skiff=skiff, bench=bench, trough=trough, stubs=stubs, net_mender=net_mender, stone_pile=stone_pile, crates=crates,
                                  shrine=shrine, lemon_tree=lemon_tree, ledger_desk=ledger_desk, sign=sign, gate=gate, ladders_baskets=ladders_baskets).items()}

# the scenes that carry a light, and the moments it shines in (the light of the moment of the scene): prop -> (height, range, intensity)
LIT = dict(candles=(1.1, 5.0, 5.0), table_supper=(1.0, 6.0, 7.0), lamp_stand=(1.7, 9.0, 12.0), shrine=(1.3, 5.0, 6.0), brazier=(1.0, 9.0, 11.0), mole_lamp=(2.9, 12.0, 14.0))


# How a prop is held (the cure for things that float: where a prop is, is decided by what holds it, not by a number):
#   STAND  stands on a floor: a bench, a barrel, a table, a well, a person (the floor under its place, `ground`)
#   WALL   hangs on a wall: a niche, a shrine, a row of hooks, a sign, a tally, a lamp bracket: it is put on the face of the nearest wall (a building's outline, within 1.5 m of its place),
#          its back against the wall, turned to face out, at the height of its place over the floor that is at the foot of that wall; with no wall in reach it is not made (and the plan fails)
#   SPAN   hangs between two walls: washing, nets, a rope of lanterns: both ends are put on the faces of the two nearest walls on either side of the place, within 6 m
#   FLOAT  lies on the water of the harbour (spec.WATER_Z): a boat
STAND, WALL, SPAN, FLOAT = 'stand', 'wall', 'span', 'float'
PIER = ('shrine', 'candles')       # what stands on a stone pier of its own where no wall is as high as it: a wayside shrine, a ledge of candles
MOUNT = dict(shrine=WALL, sign=WALL, hooks_row=WALL, tally=WALL, candles=WALL, washing_line=SPAN, nets_hung=SPAN, skiff=FLOAT)


def snap_to_wall(x, y, walls, reach=1.5):
    """(x, y, nx, ny, d): the point on the outline of the nearest building to (x, y), the outward normal there, and the distance to it; None when there is no wall within `reach` metres.
    `walls` is a list of shapely polygons (the footprints of the buildings and the towers)."""
    from shapely.geometry import Point
    from shapely.ops import nearest_points
    best = None
    pt = Point(x, y)
    for poly in walls:
        d = poly.exterior.distance(pt)
        if d <= reach and (best is None or d < best[0]):
            best = (d, poly)
    if best is None:
        return None
    d, poly = best
    q = nearest_points(poly.exterior, pt)[0]
    c = poly.centroid
    n = np.array([q.x - c.x, q.y - c.y])
    # the normal of the edge that the point is on (not the direction from the centre: a long wall near a corner would lean): the two outline points either side of q
    ring = np.array(poly.exterior.coords)[:-1]
    k = int(np.argmin([LineString_dist(ring[i], ring[(i + 1) % len(ring)], q.x, q.y) for i in range(len(ring))]))
    e = ring[(k + 1) % len(ring)] - ring[k]
    nrm = np.array([e[1], -e[0]]); nrm = nrm / max(np.linalg.norm(nrm), 1e-9)
    if nrm @ n < 0:
        nrm = -nrm
    return float(q.x), float(q.y), float(nrm[0]), float(nrm[1]), float(d)


def span_ends(x, y, plan_ends, drawn, length):
    """The two ends of a line hung at (x, y): each (x, y, nx, ny, post). An end is the drawn face of the wall the plan gives it (`drawn(end)`, None where
    nothing is drawn at the line's height: a parapet, a wall the art draws elsewhere); an end without one is a post, and so is an end that the plan
    puts farther than the line is long. With one wall the post stands `length` from it, across the way; with none two posts stand `length` apart about the place."""
    a, b = plan_ends if plan_ends is not None else (None, None)
    if a is not None and b is not None and math.hypot(a[0] - b[0], a[1] - b[1]) < 0.5:
        b = None                                                             # (the same wall twice: the plan found none across)
    fa, fb = a and drawn(a), b and drawn(b)
    if fa and fb and math.hypot(fa[0] - fb[0], fa[1] - fb[1]) <= 2.5 * length:
        return (fa + (False,), fb + (False,))
    one = fa or fb
    if one:
        ox, oy, nx, ny = one
        return (one + (False,), (ox + nx * length, oy + ny * length, 0.0, 0.0, True))
    ux, uy = ((b[0] - a[0], b[1] - a[1]) if a is not None and b is not None else (1.0, 0.0))
    d = max(math.hypot(ux, uy), 1e-9)
    ux, uy = ux / d * length / 2, uy / d * length / 2
    return ((x - ux, y - uy, 0.0, 0.0, True), (x + ux, y + uy, 0.0, 0.0, True))


def LineString_dist(a, b, x, y):
    ab = b - a
    t = np.clip(((np.array([x, y]) - a) @ ab) / max(ab @ ab, 1e-12), 0.0, 1.0)
    return float(np.hypot(*(a + ab * t - np.array([x, y]))))


def dress(mesh, finds, moment, ground, walls=(), seed=40, faces=None):
    """Every scene of the moment, each with its own generator, so that a change to one leaves the others as they were.

    A scene is held in one of three ways (MOUNT): it stands on a floor, it hangs on a wall, or it spans between two walls. `ground(x, y, z)` is (x, y, z) of the nearest floor of the
    world (within 1.6 m of the place of the table, within spec.FIND_REACH of the height of what holds it, finds.settle); `walls` are the outlines of the buildings. A prop that has nothing to be held by is not made,
    and the name goes into the list that is returned, which the checks hold empty: a prop in the air or in the ground was the fault of 24 of 83, and a niche or a row of hooks 2 to 5 m
    from the nearest wall, in the air, was most of what the author saw (the table of finds gave the place in the lane, and a lane has no wall at its centre).
    """
    homeless = []
    hang = spec.HANG

    def drawn(sn, h):
        """The mount `sn` (x, y, nx, ny) at height h, on the face that is drawn there (drawn.Faces): the plan's outline is the collider's, and a
        wall that a piece of art draws stands a little behind it. None when nothing is drawn there."""
        if faces is None:
            return sn[:4]
        at = faces.on_wall(sn[0], sn[1], h, (sn[2], sn[3]), hang['out'], hang['reach'])
        return None if at is None else (at[0], at[1], sn[2], sn[3])
    for f in finds:
        if not (f.prop and moment in f.moments):
            continue
        how = MOUNT.get(f.prop, STAND)
        at = (f.xy[0], f.xy[1], spec.WATER_Z) if how == FLOAT else ground(f.xy[0], f.xy[1], f.z)
        if at is None:
            homeless.append(f.id)
            continue
        x, y, z = at
        args = dict(f.args)
        if how == WALL:
            sn = snap_to_wall(x, y, walls, reach=args.pop('reach', 1.6))
            plan_sn = sn
            sn = sn and drawn(sn, z + args.get('up', hang['at'].get(f.prop, 1.5)))
            if sn is None and f.prop in PIER:                                # no wall as high as it: it stands on a pier of its own, against the low wall if there is one
                low = plan_sn and drawn(plan_sn, z + hang['low'])
                top = None if low else plan_sn and drawn(plan_sn, z - hang['low'])   # its floor is the top of the wall itself (the cemetery's): it stands on it
                if top:
                    sn = (top[0] - top[2] * hang['in'], top[1] - top[3] * hang['in'], top[2], top[3])
                else:
                    sn = low or (x, y) + (tuple(plan_sn[2:4]) if plan_sn else (0.0, -1.0))
                args['pier'] = 'top' if top else 'floor'
            if sn is None:
                homeless.append(f.id + ' (no wall)')
                continue
            x, y = sn[0] + sn[2] * 0.03, sn[1] + sn[3] * 0.03
            args['facing'] = (sn[2], sn[3])                                  # the outward normal: the prop faces away from the wall
        elif how == SPAN:
            args['ends'] = span_ends(x, y, two_walls(x, y, walls), lambda e: drawn(e, z + hang['at'][f.prop]), args.get('length', args.get('span', hang['span'])))
        mesh.mark('prop', f.id, x, y, z)
        args['floor_at'] = lambda px, py, z=z: (ground(px, py, z, **spec.SCENE_FLOOR) or (px, py, z))[2]        # the floor under another point of the scene (a scene on a slope)
        BUILDERS[f.prop](mesh, x, y, z, moment, np.random.default_rng(seed + zlib.crc32(f.id.encode())), **args)   # by the name, not the place in the list: a new find shifts no other prop
    return homeless


def room_lamps(mesh, finds, faces, moment):
    """The lamps of the rooms (spec.ROOM_LAMPS) and of the key buildings' doors (spec.DOOR_LAMPS) in a moment: each a chain from the ceiling drawn over its place (a ray up: island/drawn.py), an iron cage
    and its glass, lit or dark. ((x, y, z of the light, lit) for each that hangs, the names of those with no ceiling). The rooms had no lamp of their own:
    a room 5 to 18 m from the nearest light read as a box (the author's review, 2026-12-14)."""
    R = spec.ROOM_LAMPS
    by = {f.id: f for f in finds}
    hung, none = [], []
    for name, at, (dx, dy), lit in R['rooms']:
        f = by[at]
        x, y, floor = f.xy[0] + dx, f.xy[1] + dy, f.z
        up = faces.first((x, y, floor + 1.0), (0.0, 0.0, 1.0), R['reach'])
        if up is None:
            none.append('%s lamp (no ceiling)' % name)
            continue
        top = floor + 1.0 + up
        z = min(floor + R['hang'], top - R['drop'])
        if z < floor + R['clear']:
            none.append('%s lamp (the ceiling is too low)' % name)
            continue
        with mesh.part('iron', False):
            mesh.box((x, y, (z + 0.3 + top) / 2), (0.025, 0.025, top - z - 0.3), 0.0, P['dark'])          # the chain, from the ceiling
        lantern(mesh, x, y, z, moment in lit)
        hung.append((x, y, z + 0.14, moment in lit))
    D = spec.DOOR_LAMPS
    for name, at, (dx, dy), (nx, ny), lit in D['doors']:                         # the pair at a key building's door, each on its bracket from the drawn wall
        z = by[at].z + D['height']
        for side in (-1, 1):
            px, py = dx - ny * side * D['aside'], dy + nx * side * D['aside']
            wall = faces.on_wall(px, py, z + 0.3, (nx, ny), D['out'], D['reach'])
            if wall is None:
                none.append('%s lantern (no wall)' % name)
                continue
            x, y = wall[0] + nx * D['arm'], wall[1] + ny * D['arm']
            with mesh.part('iron', False):
                mesh.box(((wall[0] + x) / 2, (wall[1] + y) / 2, z + 0.34), (D['arm'] + 0.06 if nx else 0.03, D['arm'] + 0.06 if ny else 0.03, 0.03), 0.0, P['dark'])
            lantern(mesh, x, y, z, moment in lit)
            hung.append((x, y, z + 0.14, moment in lit))
    return hung, none


def lantern(mesh, x, y, z, lit):
    """An iron cage with its glass, hung with its foot at z: a cap, a foot, four bars; the glass shines or is dark."""
    with mesh.part('iron', False):
        mesh.box((x, y, z + 0.29), (0.2, 0.2, 0.03), 0.0, P['dark'])
        mesh.box((x, y, z + 0.01), (0.16, 0.16, 0.03), 0.0, P['dark'])
        for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            mesh.box((x + sx * 0.075, y + sy * 0.075, z + 0.15), (0.02, 0.02, 0.27), 0.0, P['dark'])
    if lit:
        glow(mesh, x - 0.06, y - 0.06, z + 0.04, 0.12)
    else:
        box(mesh, 'glass', x - 0.06, y - 0.06, z + 0.04, 0.12, 0.12, 0.2, (0.3, 0.32, 0.34), solid=False)


def room_lights(hung):
    """The lights of the rooms' lamps as the town file has them, from what hangs in each moment (world.Shared.room_lamps): (x, y, z, range, intensity,
    flicker, moments), one for each lamp that burns."""
    R = spec.ROOM_LAMPS
    lit = {}
    for moment in 'AB':
        for x, y, z, on in hung[moment]:
            if on:
                lit[(x, y, z)] = lit.get((x, y, z), '') + moment
    return [(x, y, z, R['range'], R['intensity'], 0.08, m) for (x, y, z), m in lit.items()]


def scene_lamps(finds, marks):
    """The lights of the scenes, as the town file has them: (x, y, z, range, intensity, flicker, moments); their colour is the palette's accent. A light is where its scene was
    put (`marks`, world.Shared.marks: the props as dress mounted them, in the first moment of the find), not at the place of the table: a candle on a wall is lit on that wall."""
    at = {}
    for moment in 'AB':
        for kind, key, x, y, z in marks[moment]:
            if kind == 'prop':
                at.setdefault((key, moment), (x, y, z))
    out = []
    for f in finds:
        if f.prop in LIT:
            x, y, z = next(at[(f.id, m)] for m in f.moments if (f.id, m) in at)
            h, r, i = LIT[f.prop]
            out.append((x, y, z + h, r, i, 0.12, f.moments))
    return out
