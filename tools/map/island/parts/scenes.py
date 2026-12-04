"""The scenes of the slice: what the rows of island/finds.py look like (docs/DESIGN.md 9).

A scene is a few low-poly props that tell what a person was doing (A) or what the storm and the years did (B), with no text. Big props (a stall, a table, barrels, a person) are
solid; small ones, cloth, planting and lights are only drawn. `dress` makes every scene of a moment; `scene_lamps` gives the lights of the scenes that have one.
"""
import math

import numpy as np

from .. import spec
from ..geo import spline
from ..mesh import P
from .blocks import tone

COATS = dict(fisher=(0.28, 0.36, 0.46), boy=(0.78, 0.52, 0.22), woman=(0.70, 0.30, 0.34), elder=(0.46, 0.40, 0.34), keeper=(0.26, 0.36, 0.30), mason=(0.58, 0.52, 0.42))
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
    """A figure of A: a cloak, a head, a hat for some; solid, so that it stands in the way as a person does."""
    col = COATS.get(coat, COATS['fisher'])
    with mesh.part('cloth', True):
        mesh.cyl((x, y), 0.34, 0.2, z, z + 1.2, col, n=9)
    with mesh.part('plaster', False):
        mesh.blob(np.array([x, y, z + 1.42]), 0.17, 1.0, (0.84, 0.66, 0.52), rng, k=0.7, colvar=0.03)
    with mesh.part('cloth', False):
        mesh.cyl((x, y), 0.23, 0.2, z + 1.18, z + 1.3, tone(col, 0.8), n=9)
        if coat in ('fisher', 'mason', 'elder'):
            mesh.cyl((x, y), 0.26, 0.2, z + 1.56, z + 1.64, tone(col, 0.6), n=9)
    if coat == 'keeper':
        glow(mesh, x + 0.34 * math.sin(facing), y + 0.34 * math.cos(facing), z + 0.9, 0.16)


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


def washing_line(mesh, x, y, z, moment, rng, length=2.6, **_):
    for sx in (-length / 2, length / 2):
        post(mesh, 'wood', x + sx, y, z, 2.2, 0.04, tone(P['wood'], 0.8))
    for k in range(4):
        px = x - length / 2 + 0.4 + 0.55 * k
        with mesh.part('cloth', False):
            mesh.quad((px - 0.2, y, z + 1.95), (px + 0.2, y, z + 1.95), (px + 0.17, y + 0.02, z + 1.35), (px - 0.17, y + 0.02, z + 1.35),
                      [(0.92, 0.9, 0.86), (0.72, 0.3, 0.3), (0.3, 0.46, 0.7), (0.9, 0.8, 0.4)][k])


def nets_hung(mesh, x, y, z, moment, rng, span=3.0, **_):
    """Nets hung to dry from wall to wall across a lane: two curtains you duck under."""
    for k in range(2):
        px = x + 0.9 * k
        with mesh.part('cloth', False):
            mesh.quad((px, y - span / 2, z + 2.5), (px, y + span / 2, z + 2.5), (px + 0.03, y + span / 2 - 0.2, z + 1.85), (px - 0.03, y - span / 2 + 0.2, z + 1.85), (0.58, 0.52, 0.42))
        post(mesh, 'wood', px, y - span / 2, z, 2.6, 0.04, tone(P['wood'], 0.7))
        post(mesh, 'wood', px, y + span / 2, z, 2.6, 0.04, tone(P['wood'], 0.7))


def hooks_row(mesh, x, y, z, moment, rng, **_):
    for k in range(5):
        box(mesh, 'iron', x - 1.2 + 0.6 * k, y, z + 1.9, 0.07, 0.12, 0.07, tone(P['dark'], 1.8), solid=False)
    box(mesh, 'plaster', x, y, z + 1.0, 3.2, 0.04, 0.08, (0.44, 0.5, 0.52), solid=False)        # the tide line


def paper_lanterns(mesh, x, y, z, moment, rng, **_):
    pts = spline(spec.MOLE, 120)
    last = None
    for p in pts[::1]:
        if last is not None and math.hypot(p[0] - last[0], p[1] - last[1]) < 3.6:
            continue
        if not -25 < p[0] < 52:
            continue
        last = p
        glow(mesh, p[0], p[1] + 1.2, 2.3 + 1.1, 0.26, [(1.0, 0.45, 0.3), (1.0, 0.8, 0.4), (0.9, 0.5, 0.6)][int(abs(p[0])) % 3])


def nest(mesh, x, y, z, moment, rng, **_):
    for k in range(5):
        box(mesh, 'wood', x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.6, 0.6), z + 0.9, rng.uniform(0.3, 0.6), 0.06, 0.06, tone(P['wood'], 0.7), ang=rng.uniform(0, 3), solid=False)
    for k in range(3):
        with mesh.part('plaster', False):
            mesh.blob(np.array([x + 0.5 * k - 0.5, y, z + 1.0]), 0.13, 0.8, (0.92, 0.92, 0.9), rng, colvar=0.03)


def ring_line(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'iron', x, y, z + 0.5, 0.2, 0.06, 0.2, P['dark'], solid=False)
    box(mesh, 'cloth', x, y - 0.5, z + 0.2, 0.02, 1.0, 0.02, (0.5, 0.46, 0.38), solid=False)


def mole_lamp(mesh, x, y, z, moment, rng, **_):
    post(mesh, 'iron', x, y, z, 2.6, 0.07, P['dark'])
    if moment == 'A':
        glow(mesh, x, y, z + 2.6, 0.34)
    else:
        box(mesh, 'glass', x, y, z + 2.6, 0.3, 0.3, 0.3, (0.3, 0.34, 0.4), solid=False)


def stall(mesh, x, y, z, moment, rng, awning='red', **_):
    """A stall of the fair (A): a counter, four posts, a striped awning, goods."""
    col = AWNING[awning]
    box(mesh, 'wood', x, y, z, 2.2, 1.0, 1.0, tone(P['wood'], 0.95))
    for sx in (-1.0, 1.0):
        post(mesh, 'wood', x + sx, y - 0.45, z, 2.3, 0.05, tone(P['wood'], 0.8))
    for k in range(4):
        with mesh.part('cloth', False):
            mesh.quad((x - 1.1 + k * 0.55, y - 0.7, z + 2.3), (x - 1.1 + (k + 1) * 0.55, y - 0.7, z + 2.3), (x - 1.1 + (k + 1) * 0.55, y + 0.6, z + 2.7),
                      (x - 1.1 + k * 0.55, y + 0.6, z + 2.7), col if k % 2 == 0 else (0.94, 0.9, 0.78))
    for k in range(3):
        box(mesh, 'wood', x - 0.6 + 0.6 * k, y, z + 1.0, 0.3, 0.3, 0.2, [(0.9, 0.6, 0.3), (0.5, 0.64, 0.4), (0.8, 0.4, 0.3)][k], solid=False)
    glow(mesh, x, y - 0.45, z + 2.15, 0.12)


def barrels(mesh, x, y, z, moment, rng, **_):
    col = (0.5, 0.36, 0.24) if moment == 'A' else (0.62, 0.6, 0.56)
    for k in range(3):
        px = x + 0.7 * (k % 2) - 0.35
        py = y + 0.6 * (k // 2) * (1 if moment == 'A' else 0.4)
        with mesh.part('wood', True):
            mesh.cyl((px, py), 0.34, 0.3, z, z + 0.85 if moment == 'A' else z + 0.55, col, n=10)
        box(mesh, 'iron', px, py, z + 0.3, 0.7, 0.7, 0.05, P['dark'], solid=False)


def pile_marks(mesh, x, y, z, moment, rng, **_):
    for k in range(4):
        post(mesh, 'iron', x + 1.6 * (k % 2) - 0.8, y + 3.0 * (k // 2) - 1.5, z - 0.4, 1.6, 0.14, (0.08, 0.08, 0.1))
    for k in range(2):
        post(mesh, 'wood', x + 2.2 * k - 1.1, y + 4.2, z - 0.4, 0.5, 0.14, (0.55, 0.52, 0.44))


def rings(mesh, x, y, z, moment, rng, **_):
    for k in range(3):
        box(mesh, 'iron', x + 2.4 * k, y, z + 0.2, 0.22, 0.05, 0.22, P['dark'], solid=False)


def shelf(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'wood', x, y, z + 1.0, 1.6, 0.3, 0.06, tone(P['wood'], 0.7), solid=False)
    for k, col in enumerate([(0.2, 0.2, 0.22), (0.5, 0.64, 0.56), (0.7, 0.3, 0.3)]):
        box(mesh, 'wood', x - 0.5 + 0.5 * k, y, z + 1.06, 0.2, 0.2, 0.2, col, solid=False)


def stove(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'iron', x, y, z, 0.7, 0.6, 0.9, (0.2, 0.2, 0.22))
    post(mesh, 'iron', x, y, z + 0.9, 1.4, 0.06, (0.2, 0.2, 0.22))
    box(mesh, 'iron', x - 0.1, y, z + 0.9, 0.3, 0.3, 0.25, (0.62, 0.5, 0.3), solid=False)
    if moment == 'A':
        glow(mesh, x + 0.37, y, z + 0.4, 0.1, (1.0, 0.5, 0.2))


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
    for sx in (-0.8, 0.8):
        box(mesh, 'iron', x + sx, y + 0.8, z + 0.03, 0.1, 5.0, 0.08, (0.3, 0.26, 0.24), solid=False)
    if moment == 'A':
        for k in range(2):
            box(mesh, 'wood', x - 1.6 + 3.2 * k, y + 3.2, z, 1.1, 1.1, 1.1, (0.78, 0.66, 0.42))


def cat_saucer(mesh, x, y, z, moment, rng, **_):
    if moment == 'A':
        with mesh.part('cloth', False):
            mesh.blob(np.array([x, y, z + 0.18]), 0.2, 0.7, (0.3, 0.28, 0.28), rng, colvar=0.04)
    else:
        box(mesh, 'stone', x, y, z, 0.24, 0.24, 0.04, (0.86, 0.84, 0.78), solid=False)


def boat_ribs(mesh, x, y, z, moment, rng, **_):
    for k in range(6):
        box(mesh, 'wood', x - 1.5 + 0.6 * k, y, z + 0.5, 0.08, 1.3 - 0.1 * abs(k - 2.5), 0.1, tone(P['wood'], 0.5), solid=False, tilt=(0, 0.5))
    box(mesh, 'wood', x, y, z + 0.15, 3.4, 0.14, 0.14, tone(P['wood'], 0.45), solid=False)
    for k in range(3):
        box(mesh, 'wood', x + 2.0 + k * 0.8, y + 1.2 - 0.5 * k, z, 1.6, 0.18, 0.18, (0.6, 0.55, 0.48), ang=0.3 * k, solid=False)
    with mesh.part('plaster', False):
        mesh.quad((x - 5.0, y - 3.0, z + 0.05), (x - 3.0, y - 3.4, z + 0.05), (x - 2.6, y - 1.8, z + 0.05), (x - 4.6, y - 1.6, z + 0.05), (0.24, 0.4, 0.46))


def bench(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'wood', x, y, z + 0.42, 1.8, 0.45, 0.08, tone(P['wood'], 1.0))
    box(mesh, 'wood', x, y + 0.25, z + 0.8, 1.8, 0.06, 0.42, tone(P['wood'], 1.0), solid=False)
    for sx in (-0.7, 0.7):
        box(mesh, 'wood', x + sx, y, z, 0.1, 0.4, 0.42, tone(P['wood'], 0.7), solid=False)


def trough(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'stone', x, y, z, 1.8, 0.6, 0.5, tone(P['stone'], 0.85))
    box(mesh, 'iron', x + 1.1, y, z + 0.6, 0.14, 0.05, 0.14, P['dark'], solid=False)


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


def shrine(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'stone', x, y, z + 0.9, 0.7, 0.3, 0.9, tone(P['stone'], 0.9), solid=False)
    box(mesh, 'plaster', x, y - 0.05, z + 1.1, 0.4, 0.3, 0.4, (0.2, 0.18, 0.2), solid=False)
    glow(mesh, x, y - 0.1, z + 1.15, 0.1, (1.0, 0.72, 0.4))


def lemon_tree(mesh, x, y, z, moment, rng, **_):
    post(mesh, 'wood', x, y, z, 2.2, 0.12, (0.34, 0.26, 0.2))
    with mesh.part('foliage', False):
        mesh.blob(np.array([x, y, z + 2.6]), 1.1, 0.8, (0.34, 0.5, 0.3), rng, colvar=0.1)
    for k in range(5):
        box(mesh, 'cloth', x + rng.uniform(-0.8, 0.8), y + rng.uniform(-0.8, 0.8), z + 2.2 + rng.uniform(0, 0.9), 0.12, 0.12, 0.12, (0.95, 0.85, 0.3), solid=False)


def ledger_desk(mesh, x, y, z, moment, rng, ang=0.0, **_):
    box(mesh, 'wood', x, y, z, 2.0, 0.7, 0.95, tone(P['wood'], 0.85), ang=ang)
    box(mesh, 'plaster', x, y, z + 0.95, 0.5, 0.35, 0.05, (0.9, 0.86, 0.74), ang=ang, solid=False)


def sign(mesh, x, y, z, moment, rng, **_):
    post(mesh, 'wood', x, y, z, 1.4, 0.06, tone(P['wood'], 0.5))
    box(mesh, 'wood', x, y, z + 1.0, 0.9, 0.06, 0.4, tone(P['wood'], 0.7), solid=False, ang=0.4)


def gate(mesh, x, y, z, moment, rng, **_):
    for sx in (-0.7, 0.7):
        post(mesh, 'wood', x + sx, y, z, 1.4, 0.07, tone(P['wood'], 0.8))
    if moment == 'A':
        box(mesh, 'wood', x - 0.7, y - 0.4, z + 0.3, 0.06, 0.8, 0.9, tone(P['wood'], 0.9), solid=False)
    else:
        box(mesh, 'wood', x, y, z + 0.05, 1.2, 0.6, 0.07, tone(P['wood'], 0.5), ang=0.4, solid=False)


def ladders_baskets(mesh, x, y, z, moment, rng, wild=False, **_):
    wild = (moment == 'B') if wild is None else wild
    box(mesh, 'wood', x - 0.9, y, z + 1.2, 0.08, 0.5, 2.4, tone(P['wood'], 0.8), tilt=(0.3, 0), solid=False) if not wild else \
        box(mesh, 'wood', x - 0.9, y, z + 0.1, 2.4, 0.5, 0.08, tone(P['wood'], 0.6), solid=False, ang=0.2)
    for k in range(3):
        post(mesh, 'wood', x + 0.5 * k, y + 0.6, z, 0.4, 0.22, (0.66, 0.54, 0.34) if not wild else (0.34, 0.44, 0.3), solid=False)


def loft_dressing(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'wood', x, y, z, 0.9, 0.5, 0.4, tone(P['wood'], 0.8), solid=False)                     # a stool and a mending basket
    post(mesh, 'wood', x + 1.0, y, z, 0.3, 0.2, (0.66, 0.54, 0.34))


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
    """The benches of the nave: three rows on each side of the aisle (y 3.2 to 4.8). In B some are pushed aside and one is on its side."""
    for side in (-1, 1):
        for k in range(3):
            cx = x + 1.8 * (k - 1)
            cy = y + side * 2.0
            ang = 0.0
            if moment == 'B' and (k + side) % 3 == 0:
                ang, cy = rng.uniform(-0.25, 0.25), cy + side * 0.25
            box(mesh, 'wood', cx, cy, z + 0.2, 1.5, 0.5, 0.25, tone(P['wood'], 0.9), ang=ang)
            box(mesh, 'wood', cx, cy + side * 0.28, z + 0.45, 1.5, 0.08, 0.7, tone(P['wood'], 0.85), ang=ang, solid=False)


def altar(mesh, x, y, z, moment, rng, **_):
    box(mesh, 'stone', x, y, z, 0.9, 2.0, 1.0, tone(P['stone'], 0.95))
    box(mesh, 'cloth', x, y, z + 1.0, 1.0, 2.1, 0.04, (0.88, 0.84, 0.76) if moment == 'A' else (0.55, 0.56, 0.6), solid=False)
    box(mesh, 'wood', x - 0.6, y, z + 1.6, 0.1, 0.1, 1.2, tone(P['wood'], 0.7), solid=False)


def tally(mesh, x, y, z, moment, rng, **_):
    """The ringer's tally on the wall of the tower: rows of marks in fives."""
    for r in range(3):
        for k in range(10):
            box(mesh, 'plaster', x, y + 0.12 * k + 0.12 * (k // 5), z + 1.4 + 0.18 * r, 0.03, 0.03, 0.12, (0.2, 0.17, 0.15), solid=False)


def chair(mesh, x, y, z, moment, rng, **_):
    """The ringer's chair: a seat, a back, four legs; in B it stands where he left it."""
    box(mesh, 'wood', x, y, z + 0.4, 0.5, 0.5, 0.06, tone(P['wood'], 0.9), solid=False)
    box(mesh, 'wood', x - 0.22, y, z + 0.75, 0.05, 0.5, 0.7, tone(P['wood'], 0.9), solid=False)
    for sx in (-0.2, 0.2):
        for sy in (-0.2, 0.2):
            box(mesh, 'wood', x + sx, y + sy, z, 0.05, 0.05, 0.4, tone(P['wood'], 0.8), solid=False)


def candles(mesh, x, y, z, moment, rng, **_):
    """Candles burned down to their dishes, in a row on a ledge (the lights of the nave are the thing `bell wheel`)."""
    for k in range(5):
        box(mesh, 'plaster', x + 0.35 * k, y, z + 0.9, 0.1, 0.1, 0.1 + 0.03 * (k % 3), (0.9, 0.88, 0.8), solid=False)


def coffins(mesh, x, y, z, moment, rng, **_):
    """Stone coffins along the wall of the crypt."""
    for k in range(2):
        box(mesh, 'stone', x + 2.2 * k, y, z, 1.9, 0.7, 0.55, tone(P['stone'], 0.8))
        box(mesh, 'stone', x + 2.2 * k, y, z + 0.55, 1.9, 0.7, 0.08, tone(P['stone'], 0.7), solid=False)


BUILDERS = {k: v for k, v in dict(well=well, beehives=beehives, oilskins=oilskins, pews=pews, altar=altar, tally=tally, chair=chair, candles=candles, coffins=coffins, person=person, table_supper=table_supper, planters=planters, washing_line=washing_line, nets_hung=nets_hung, hooks_row=hooks_row,
                                  paper_lanterns=paper_lanterns, nest=nest, ring_line=ring_line, mole_lamp=mole_lamp, stall=stall, barrels=barrels, pile_marks=pile_marks,
                                  rings=rings, shelf=shelf, stove=stove, lamp_stand=lamp_stand, rope_coil=rope_coil, brazier=brazier, cradle=cradle, cat_saucer=cat_saucer,
                                  boat_ribs=boat_ribs, bench=bench, trough=trough, stubs=stubs, net_mender=net_mender, stone_pile=stone_pile, crates=crates,
                                  shrine=shrine, lemon_tree=lemon_tree, ledger_desk=ledger_desk, sign=sign, gate=gate, ladders_baskets=ladders_baskets,
                                  loft_dressing=loft_dressing).items()}

# the scenes that carry a light, and the moments it shines in (the light of the moment of the scene): prop -> (height, range, intensity)
LIT = dict(candles=(1.1, 5.0, 5.0), table_supper=(1.0, 6.0, 7.0), lamp_stand=(1.7, 9.0, 12.0), shrine=(1.3, 5.0, 6.0), brazier=(1.0, 9.0, 11.0), mole_lamp=(2.9, 12.0, 14.0), stove=(0.6, 6.0, 7.0))


def dress(mesh, finds, moment, seed=40):
    """Every scene of the moment, each with its own generator, so that a change to one leaves the others as they were."""
    for i, f in enumerate(finds):
        if f.prop and moment in f.moments:
            BUILDERS[f.prop](mesh, f.xy[0], f.xy[1], f.z, moment, np.random.default_rng(seed + i), **f.args)


def scene_lamps(finds):
    """The lights of the scenes, as the town file has them: (x, y, z, range, colour, intensity, flicker, moments)."""
    out = []
    for f in finds:
        if f.prop in LIT:
            h, r, i = LIT[f.prop]
            out.append((f.xy[0], f.xy[1], f.z + h, r, WARM, i, 0.12, f.moments))
    return out
