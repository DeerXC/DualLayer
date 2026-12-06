"""The fourth question on the island (docs/DESIGN.md 8.5, 5.2): why was the lighthouse dark?

What is built (the lighthouse itself is parts/lighthouse.py):

    the cottage     the keeper's house on the summit, a room that is walked: a door on the north side from the keeper's path, the child's room with a bed and a desk and, on the wall, the chalk
                    map marked ひみつきち with the bell tower drawn (a clue, A); in B the roof is half down and the room is empty
    the bell stair  a flight of steps that goes down from the cemetery path into a trench, a landing at its foot, and in A the fair's crates stacked across the doorway of a stone cellar
                    under a mound: the crawl space (8.5). In A the child is behind the crates (not seen, not heard, not reachable); the child's paper lantern, burned out, lies at the foot of the crates.
                    In B the crates are rotted slats, and the floor of the cellar has fallen into the pit under it: the body at the doorway sees a floor of A only where the lantern's circle holds it
                    (set down on the landing, 3.5 m reach); without the lantern the cellar floor is 1.4 m down, a ledge to climb out of
    the clues       the keeper's log (lamp room, B: parts/lighthouse.py), the chalk map (A, the cottage), the child's lantern (A, at the crates), the blanket, the chalk drawings and the lantern with its
                    candle burnt out (B, in the cellar, on the floor that the lantern holds)
"""
import numpy as np
from shapely.geometry import box as sbox

from .. import spec, terrain as T
from ..mesh import P
from .blocks import Frame, tone

STONE = tuple(np.array(P['stone']) * 0.86)
PLASTER = (0.90, 0.82, 0.66)


def cellar_holes(t):
    """The cells of the ground inside the cellar (its room and the door in its front wall): the cellar is a hollow room under a mound, the ground must not be its floor. In B there is
    no floor there at all: a body that goes in without the lantern's floor falls and is put back at the start."""
    B = spec.BELLSTAIR
    x0, x1, y0, y1 = B['room']
    mask = np.zeros(t['Hc'].shape, bool)
    win = T.window((x0 - 0.1, B['landing'][1] - 0.1, x1 + 0.1, y1 + 0.1))
    from shapely import contains_xy
    mask[win] = contains_xy(sbox(x0 - 0.05, B['landing'][1] - 0.05, x1 + 0.05, y1 + 0.05), T.GX[win], T.GY[win])
    return mask


def cellar_faces():
    """The footprints of the walls of the cellar (as cellar() builds them: its back, its sides, the two pieces of its front either side of the door), for world.wall_faces."""
    from shapely.geometry import box as rect
    B = spec.BELLSTAIR
    x0, x1, y0, y1 = B['room']
    wall, fy0, door = 0.5, B['landing'][1], B['door']
    return [rect(x0 - wall, y1, x1 + wall, y1 + wall), rect(x0 - wall, fy0, x0, y1), rect(x1, fy0, x1 + wall, y1),
            rect(x0 - wall, fy0, B['x'] - door / 2, y0), rect(B['x'] + door / 2, fy0, x1 + wall, y0)]


def b_box(mesh, c, size, col, role='stone', solid=True):
    with mesh.part(role, solid):
        mesh.box(c, size, 0.0, col)


def cellar(mesh, moment):
    """The stone cellar under its mound, the crates of A across its back (or, in B, rotted slats thrown out on the landing), and its floor: a floor of A only."""
    B = spec.BELLSTAIR
    x0, x1, y0, y1 = B['room']
    z = B['floor']
    roof = B['roof']
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    wh = roof - (z - 0.9)
    zc = 0.5 * (roof + z - 0.9)
    wall = 0.5
    fy0 = B['landing'][1]                                                                                                  # the front wall, with the doorway, from here to the room
    b_box(mesh, (cx, y1 + wall / 2, zc), (x1 - x0 + 2 * wall, wall, wh), STONE)
    for xx in (x0 - wall / 2, x1 + wall / 2):
        b_box(mesh, (xx, 0.5 * (fy0 + y1), zc), (wall, y1 - fy0, wh), STONE)
    door = B['door']
    for (a0, a1) in ((x0 - wall, B['x'] - door / 2), (B['x'] + door / 2, x1 + wall)):
        b_box(mesh, (0.5 * (a0 + a1), 0.5 * (fy0 + y0), zc), (a1 - a0, y0 - fy0, wh), STONE)
    b_box(mesh, (B['x'], 0.5 * (fy0 + y0), 0.5 * (z + 2.2 + roof)), (door, y0 - fy0, roof - z - 2.2), STONE)                  # the lintel: the doorway is 2.2 m high
    b_box(mesh, (cx, 0.5 * (fy0 + y1 + wall), roof + 0.2), (x1 - x0 + 2 * wall, y1 + wall - fy0, 0.4), tone(STONE, 0.9))     # the roof of the mound
    with mesh.part('grass', False):
        mesh.box((cx, 0.5 * (fy0 + y1 + wall), roof + 0.43), (x1 - x0 + 2 * wall + 0.2, y1 + wall - fy0 + 0.2, 0.06), 0.0, tone(P['grass'], 0.85))
    cy0, cy1 = B['crates']
    if moment == 'A':
        # the floor: boards over the cellar, A only (in B the cellar floor has fallen, and the lantern's circle holds this one)
        b_box(mesh, (cx, 0.5 * (fy0 + cy1), z - 0.2), (x1 - x0, cy1 - fy0, 0.4), tone(P['wood'], 0.8), 'wood')
        for k in range(4):                                                                                                  # the crates of the fair, stacked across the back
            for j in range(2):
                b_box(mesh, (x0 + 0.4 + 0.8 * k, 0.5 * (cy0 + cy1), z + 0.4 + 0.8 * j), (0.78, cy1 - cy0 - 0.04, 0.76), tone(P['wood'], 0.95 + 0.06 * ((k + j) % 3)), 'wood')
        with mesh.part('cloth', False):                                                                                     # the child's paper lantern, burned out, at the foot of the crates
            mesh.cyl((B['x'] + 0.2, cy0 - 0.6), 0.16, 0.12, z, z + 0.3, (0.86, 0.82, 0.7), n=8)
    else:
        rng = np.random.default_rng(77)
        with mesh.part('wood', False):                                                                                      # B: slats and a hoop on the landing, thrown out by the sea
            for k in range(9):
                mesh.box((B['x'] + rng.uniform(-0.7, 0.7), rng.uniform(B['landing'][0], fy0 - 0.1), z + 0.02), (rng.uniform(0.4, 0.8), 0.1, 0.03), rng.uniform(0, 3), tone(P['wood'], 0.45))
        with mesh.part('cloth', False):                                                                                     # what the child left: a blanket, a lantern whose candle is burnt out (on the held floor)
            mesh.box((x0 + 0.9, cy0 - 0.8, z + 0.04), (1.1, 0.9, 0.06), 0.3, (0.52, 0.40, 0.30))
            mesh.cyl((x1 - 0.7, cy0 - 0.7), 0.14, 0.11, z, z + 0.26, (0.8, 0.76, 0.66), n=8)
        with mesh.part('plaster', False):                                                                                   # chalk drawings on the side wall
            for k in range(5):
                mesh.box((x0 + 0.02, cy0 - 1.6 + 0.45 * k, z + 1.0 + 0.15 * (k % 2)), (0.02, 0.3, 0.3), 0.0, (0.88, 0.86, 0.8))


def cottage(mesh, b, moment, rng):
    """The keeper's cottage as a room that is walked (docs/DESIGN.md 8.5, 7.2)."""
    f = Frame(b)
    h = b['w'] / 2
    z0 = b['pad']
    z1 = z0 + spec.COTTAGE['wall']
    col = tuple(np.array(PLASTER) * (1.0 if moment == 'A' else 0.62))
    door = (-0.7, 0.7)
    D = b['d']
    with mesh.part('plaster'):
        f.box(mesh, -h, h, 0.0, D, z0 - 1.2, z0, col)
        f.box(mesh, -h, h, 0.0, 0.4, z0, z1, col)                                  # south (the back: the door is on the north)
        f.box(mesh, -h, -h + 0.4, 0.4, D - 0.4, z0, z1, col)
        f.box(mesh, h - 0.4, h, 0.4, D - 0.4, z0, z1, col)
        for (a, c) in ((-h, door[0]), (door[1], h)):
            f.box(mesh, a, c, D - 0.4, D, z0, z1, col)
        f.box(mesh, door[0], door[1], D - 0.4, D, z0 + 2.3, z1, col)
    with mesh.part('paving'):
        f.box(mesh, -h + 0.4, h - 0.4, 0.4, D - 0.4, z0 - 0.05, z0, (0.6, 0.5, 0.4))
    with mesh.part('roof'):
        rc = P['roof'][1]
        if moment == 'A':
            hh = 1.5
            e = [f.pt(-h - 0.4, -0.4), f.pt(h + 0.4, -0.4), f.pt(h + 0.4, D + 0.4), f.pt(-h - 0.4, D + 0.4)]
            r0, r1 = f.pt(-h - 0.4, D / 2), f.pt(h + 0.4, D / 2)
            mesh.quad((*e[0], z1), (*e[1], z1), (*r1, z1 + hh), (*r0, z1 + hh), rc, 0, 0.9)
            mesh.quad((*e[2], z1), (*e[3], z1), (*r0, z1 + hh), (*r1, z1 + hh), tone(rc, 0.95), 0, 0.9)
        else:                                                                       # B: one slope has come down; the other leans on the north wall
            hh = 1.5
            e = [f.pt(-h - 0.4, D / 2), f.pt(h + 0.4, D / 2), f.pt(h + 0.4, D + 0.4), f.pt(-h - 0.4, D + 0.4)]
            mesh.quad((*e[3], z1 + 0.6), (*e[2], z1 + 0.6), (*e[1], z1 + hh), (*e[0], z1 + hh), tone(rc, 0.7), 0, 0.9)
    with mesh.part('wood', False):                                                   # the tie beams, wall to wall on the tops of the side walls (in B one is under the sky)
        for v in spec.COTTAGE['ties']:
            f.box(mesh, -h, h, v - spec.TIE / 2, v + spec.TIE / 2, z1, z1 + spec.TIE, tone(P['wood'], 0.7 if moment == 'A' else 0.4))
    # the child's room: a bed along the west wall, a desk, a chair, the chalk map on the south wall
    with mesh.part('wood'):
        f.box(mesh, -h + 0.5, -h + 1.9, 0.6, 2.0, z0, z0 + 0.45, tone(P['wood'], 0.8))
    with mesh.part('cloth', False):
        f.box(mesh, -h + 0.55, -h + 1.85, 0.65, 1.95, z0 + 0.45, z0 + 0.58, (0.5, 0.64, 0.7) if moment == 'A' else (0.3, 0.34, 0.38))
    with mesh.part('wood'):
        f.box(mesh, h - 1.5, h - 0.5, 0.6, 1.5, z0, z0 + 0.75, tone(P['wood'], 0.95))
    with mesh.part('plaster', False):                                                                       # the chalk map: a board of dark slate on the wall, with marks in chalk
        f.box(mesh, -0.8, 0.8, 0.4, 0.46, z0 + 1.0, z0 + 2.0, (0.2, 0.22, 0.22))
        for k in range(6):
            f.box(mesh, -0.6 + 0.22 * k, -0.4 + 0.22 * k + 0.1, 0.46, 0.49, z0 + 1.2 + 0.12 * (k % 3), z0 + 1.3 + 0.12 * (k % 3), (0.92, 0.9, 0.84))
    with mesh.part('glass', False):
        for u in (-1.5, 1.5):
            p = f.pt(u, 0.38)
            mesh.quad((p[0] - 0.4, p[1], z0 + 1.0), (p[0] + 0.4, p[1], z0 + 1.0), (p[0] + 0.4, p[1], z0 + 2.1), (p[0] - 0.4, p[1], z0 + 2.1), P['glass'], 0, 0.2, 0.3)


def static(mesh, t, blds, moment):
    """The cottage room, the cellar of the bell stair, and what stands round them."""
    cot = next(b for b in blds if b['kind'] == 'cottage')
    cottage(mesh, cot, moment, np.random.default_rng(51))
    cellar(mesh, moment)


def child_things(t, blds):
    """The things of the question that are not marks of the table of finds: the child's lantern at the foot of the crates (A: read, gone out)."""
    B = spec.BELLSTAIR
    cy0 = B['crates'][0]
    z = B['floor']
    return [dict(name="child's lantern", verb='read', handle=(B['x'] + 0.2, cy0 - 0.6, z + 1.0), item='Q4', after='',
                 boxes=[(0, 'A', 'mark', (B['x'] + 0.2, cy0 - 0.6, z + 0.2), (0.11, 0.11, 0.2), 0.0, 'paper lantern')],
                 text='A PAPER LANTERN, GONE OUT, AT THE FOOT OF THE CRATES. SOMEONE SMALL HAS BEEN HERE.')]


def cellar_lantern_spot():
    """(x, y, z): where the lantern is set down in A to hold the floor of the cellar in B: on the floor of the cellar, a step from the crates at its back (the circle of 3.5 m reaches back to the doorway)."""
    B = spec.BELLSTAIR
    return B['x'] - 0.8, B['crates'][0] - 0.3, B['floor']
