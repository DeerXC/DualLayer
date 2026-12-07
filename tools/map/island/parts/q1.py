"""The first question on the island (docs/DESIGN.md 8.1 and 8.2): the heap of wreck, the harbour office, the crate and its stone, the gate and the Alba, and the marks.

What is played (the things of the town file, src/scene/Things.h; the route test proves them):
    T1  the heap of wreck across the quay shuts the way to the sea gate in B only (static boxes of B);
    T2  the ballast crate of A (the stone of B, 1.2 m) is pushed along the cradle to the front of the landing of the harbour office (4.0 m over the quay): in B its stair
        has fallen, and from the stone the marked edge of the landing is caught by a jump (DESIGN 3.7);
    T3  the pier has its last 4.6 m gone in B; the lantern set down at its end in A holds them (the game's own lantern);
    Q1  the crew list on the desk of the office (take, in A), the lock keeper at his winch (give: he opens the gate himself), the marks of the question (read).
Everything here is in island coordinates (x east, y north, z up); the exporter turns it into the game's.
"""
import math
import numpy as np

from .. import finds, terrain as T, spec
from ..mesh import P, plaster
from . import harbour, looks, prepare, scenes
from .blocks import Frame
from .houses import KIND_PLASTER
from .houses import windows, drawn, LIT_WINDOW

yf = T.quay_face
O = spec.OFFICE
WALL = O['wall']
QUAY_Z = spec.QUAY_Z
SILL_Z = QUAY_Z + O['sill']            # the sill of the upper door and the floor of the upper room
HEAD = QUAY_Z + 0.6                    # the centre of the crate and the stone: 1.2 m on a quay that is 1 m over the sea
GATE_X = spec.SEA_GATE_X
GATE_MID = 0.5 * sum(spec.GATE_Y)
KEEPER_XY = (spec.WINCH_XY[0] + 1.3, spec.WINCH_XY[1] + 0.4)
IRON = (0.18, 0.17, 0.16)               # the rail of the office's stair


# ---------------------------------------------------------------------------------------------------- the things

def crate_xy(x):
    """The place of the crate (and the stone) when it stands at x: on the cradle, its inner face just past the edge of the office's landing."""
    return (x, O['y0'] - spec.CRATE['out'])


def alba_centre():
    """The middle of the Alba's hull: along the west quay, inside the sea gate, her side 0.1 m off the front of the coping."""
    a = spec.ALBA
    x = 0.5 * (a['x0'] + a['x1'])
    return (x, yf(x) - harbour.coping_front() - a['width'] / 2 - 0.1)


def things(walls):
    """The things that change, as dicts: name, verb, handle, boxes (state, moment, material, centre, half, yaw, and the name of a look of island/parts/looks.py: what is drawn in its place), item, after, text.
    `walls`: the faces a drawn mark is put on (world.wall_faces)."""
    A, B = 'A', 'B'
    both = 'AB'
    h = spec.CRATE['half']
    half = (h, h, h)
    head = (*crate_xy(spec.CRATE['head_x']), HEAD)
    stop = (*crate_xy(spec.CRATE['stop_x']), HEAD)
    out = [dict(name='crate', verb='push', handle=(head[0], head[1], QUAY_Z + 1.0), item='', after='', text='THE CRATE RIDES THE OLD CRADLE ALONG THE QUAY.',
                boxes=[(0, A, 'crate', head, half, 0.0, 'crate'), (0, B, 'stone', head, half, 0.0), (1, A, 'crate', stop, half, 0.0, 'crate'), (1, B, 'stone', stop, half, 0.0)])]
    d0, d1, y0, y1 = O['desk']
    paper = (0.5 * (d0 + d1), O['y0'] + 0.5 * (y0 + y1), QUAY_Z + O['desk_h'] + 0.03)
    out.append(dict(name='crew list', verb='take', handle=(paper[0], paper[1], QUAY_Z + 1.0), item='crew list', after='',
                    text='THE CREW LIST OF THE ALBA. THE LAST NAME IS MIRA.', boxes=[(0, A, 'paper', paper, (0.25, 0.18, 0.03), 0.0, 'crew list')]))
    kx, ky = KEEPER_XY
    wx, wy = spec.WINCH_XY
    a = spec.ALBA
    ax, ay = alba_centre()
    ahalf = 0.5 * (a['x1'] - a['x0'])
    deck = QUAY_Z + 0.2
    wreck = (*spec.WRECK_XY, 0.0)
    gate_half = (0.15, 0.5 * (spec.GATE_Y[1] - spec.GATE_Y[0]) - 1.5, 2.2)
    out.append(dict(name='sea gate', verb='give', handle=(wx + 0.9, wy + 0.4, QUAY_Z + 1.0), item='crew list', after='', boxes=[
        (0, both, 'iron', (GATE_X, GATE_MID, 1.6), gate_half, 0.0, 'portcullis'),         # the portcullis, down (rusted in B)
        (1, both, 'iron', (GATE_X, GATE_MID, 5.2), (0.15, gate_half[1], 0.5), 0.0, 'portcullis'),   # raised into the arch (stuck, in B)
        (0, A, 'keeper', (kx, ky, QUAY_Z + 0.9), (0.22, 0.3, 0.9), 0.0, 'keeper'),        # the lock keeper at his winch ...
        (1, A, 'keeper', (kx + 1.6, ky + 1.6, QUAY_Z + 0.9), (0.22, 0.3, 0.9), 0.0, 'keeper'),   # ... and aside when the gate is open
        (0, B, 'wreck', (wreck[0], wreck[1], 5.0), (0.14, 0.14, 5.0), 0.0, 'mast'),       # B before: the mast of the Alba outside the gate and her hull
        (0, B, 'wreck', (wreck[0] + 1.0, wreck[1] + 0.5, -0.1), (3.2, 1.0, 0.45), 0.5, 'hull'),
        (1, B, 'boat', (ax, ay, deck - 0.8), (ahalf, a['width'] / 2, 0.8), 0.0, 'hull'),  # B after: the Alba at her berth, afloat, her deck 0.2 m over the quay
        (1, B, 'wood', (ax + 1.0, ay, deck + 2.6), (0.12, 0.12, 2.6), 0.0, 'mast'),
        (1, B, 'wood', (ax - ahalf + 3.0, ay, deck + 0.9), (1.1, 1.8, 0.9), 0.0, 'cabin'),
        (1, B, 'mark', (ax + 3.5, ay, deck + 0.04), (0.14, 0.2, 0.04), 0.0, 'hatch')],
        text='THE LOCK KEEPER READS THE NAME. MIRA? HE OPENS THE GATE HIMSELF.|THE LOCK KEEPER STOPS YOU WITH A HAND. ORDERS FROM ABOVE: NOBODY PASSES TONIGHT.'))
    hx, hy, hz = prepare.hut_slot('shelf')                     # P3: in his box on the high shelf, there only while the box stands in B (Things.h `after` a big thing)
    floor = prepare.hut_frame()[1]
    lid = hz + 2 * spec.HUT_BOX['half'][1]
    out.append(dict(name="lock keeper's diary", verb='read', handle=(hx, hy, floor + 1.1), item='Q1', after='papers box', boxes=[(0, B, 'mark', (hx, hy, lid + 0.02), (0.12, 0.08, 0.02), 0.0, 'diary')],
                    text="THE LOCK KEEPERS DIARY: THE GATE WAS NOT OPENED THAT NIGHT. ORDERS FROM ABOVE. I DID NOT KNOW MIRA WAS ON THAT BOAT."))
    cx, cy = 0.5 * (O['x0'] + O['x1']) + 2.2, O['y0'] + 3.0
    out.append(dict(name='office copy', verb='read', handle=(cx, cy, SILL_Z + 1.0), item='Q1', after='', boxes=[(0, B, 'mark', (cx, cy, SILL_Z + 0.2), (0.18, 0.25, 0.05), 0.0, 'crew list')],
                    text='THE OFFICE COPY OF THE CREW LIST OF THE ALBA, KEPT DRY. THE LAST NAME, IN A GIRLS HAND: MIRA.'))
    px, py = pier_end()
    out.append(dict(name='carving', verb='read', handle=(px, py + 1.2, QUAY_Z + 1.0), item='Q1', after='', boxes=[(0, A, 'mark', (px, py, QUAY_Z - 0.05), (0.12, 0.1, 0.1), 0.0, 'carving')],
                    text='CARVED ON THE LAST BOLLARD: DONT TELL FATHER. MIRA.'))       # a mark of A: in B it is read inside the circle of the lantern
    out.append(dict(name="alba's log", verb='read', handle=(ax + 3.5, ay, deck + 1.0), item='Q4', after='sea gate', boxes=[(0, B, 'mark', (ax + 3.5, ay, deck + 0.14), (0.05, 0.05, 0.02), 0.0, 'logbook')],
                    text='THE ALBAS LOG: NO LIGHT ON THE ISLAND. WE FELT OUR WAY BACK BY THE ROCKS.'))      # there when the gate has been opened, with the Alba
    out += read_things(walls)
    return out


def read_things(walls):
    """The marks of the table of finds (island/finds.py) that are read: a clue, a reward or a mark of the child with a line of its own, as things of the town file.

    A mark with a look (its `look`, island/parts/looks.py MOUNTS) is held as a prop is: a drawing on the face of the nearest of `walls` (world.wall_faces) within looks.WALL_REACH,
    turned to the reader (inside a room, on the inner face of its wall), at the height of a child's hand; a thing that lies or stands on the floor of its place. A drawing with no wall in reach stops the build, as a prop with nothing
    to hold it does. The handle stays where the table puts it: in front of the wall, where the body stands to read."""
    out = []
    for f in finds.all_finds():
        if not f.read:
            continue
        x, y = f.xy
        z = f.z
        look = f.args.get('look', '')
        if f.kind == 'person' or f.args.get('coin'):    # a person's line: a mark the size of a coin at the feet, which the figure (or the leaves) hides
            boxes = [(0, m, 'mark', (x, y, z + 0.03), (0.02, 0.02, 0.02), 0.0) for m in ('A', 'B') if m in f.moments]
        elif look:
            how, half = looks.MOUNTS[look]
            if how == 'wall':
                sn = scenes.snap_to_wall(x, y, walls, reach=looks.WALL_REACH)
                if sn is None:
                    raise SystemExit('the mark %r has no wall within %.1f m for its drawing (island/finds.py)' % (f.id, looks.WALL_REACH))
                qx, qy, nx, ny, d = sn
                if (x - qx) * nx + (y - qy) * ny < 0.0:            # the reader stands inside the outline (a room): the drawing is on the inner face of the wall
                    nx, ny = -nx, -ny
                    step = min(looks.WALL_THICK, d - 0.2)
                    qx, qy = qx + nx * step, qy + ny * step
                at = (qx, qy, z + 1.1)                              # a child's hand
                yaw = math.atan2(-nx, ny)                           # its +v, the face of the drawing, toward the reader
            else:
                at, yaw = (x, y, z + half[2]), f.args.get('look_yaw', 0.0)
            boxes = [(0, m, 'mark', at, half, yaw, look) for m in ('A', 'B') if m in f.moments]
        else:
            boxes = [(0, m, 'mark', (x, y, z + 0.9), (0.16, 0.16, 0.05), 0.0) for m in ('A', 'B') if m in f.moments]
        out.append(dict(name=f.id, verb='read', handle=(x, y, z + 1.0), boxes=boxes, item=f.question, after=f.args.get('big', ''), text=f.read))   # big: there while that big thing stands in B
    return out


def pier_end():
    """(x, y) of the last bollard of the pier, in A."""
    return (spec.PIER_X, yf(spec.PIER_X) - spec.PIER_LEN + 0.2)


def lost_end():
    """(x, y) of the middle of the stretch of the pier that B has lost (spec.PIER_GAP): the lantern set down there holds all of it, and its circle (3.5 m) reaches over
    the broken end of B's deck, so that in B the held end is walked onto from the pier."""
    return (spec.PIER_X, yf(spec.PIER_X) - 0.2 - spec.PIER_LEN + spec.PIER_GAP / 2)


# ---------------------------------------------------------------------------------------------------- the pieces of the town

def heap_rows():
    """The solid of the heap (T1): rows across the quay, each a box from x a to b, its middle at y, `h` deep, its top zt (up to 0.3 m under the heap's height);
    the posts bedded in it, (x, y) each. The same numbers every time (a seeded generator), so the hand-made heap (art/harbour/plan.py) copies them."""
    rng = np.random.default_rng(10)
    x0, x1 = spec.HEAP['x0'], spec.HEAP['x1']
    top = QUAY_Z + spec.HEAP['height']
    n = 9
    h = 7.5 / n
    rows = []
    for k in range(n):
        a = x0 + float(rng.uniform(0.0, 0.8)); b = x1 - float(rng.uniform(0.0, 0.8))
        xm = 0.5 * (a + b)
        rows.append(dict(a=a, b=b, y=yf(xm) - 0.3 + (k + 0.5) * h, h=h + 0.06, zt=top - float(rng.uniform(0.0, 0.3))))
    rng = np.random.default_rng(11)
    posts = [(0.5 * (x0 + x1) + float(rng.uniform(-2, 2)), 0.0) for _ in range(6)]
    posts = [(x, yf(x) + float(rng.uniform(0.5, 5.8))) for x, _ in posts]
    return rows, posts


def heap(mesh):
    """T1, B only: masts, planks and stone across the whole quay between the sea gate and the start: 3 m over it, no top. The boxes are the wall; the planks over them are drawn."""
    rng = np.random.default_rng(10)
    x0, x1 = spec.HEAP['x0'], spec.HEAP['x1']
    top = QUAY_Z + spec.HEAP['height']
    rows, posts = heap_rows()
    for k, r in enumerate(rows):
        xm = 0.5 * (r['a'] + r['b'])
        with mesh.part('debris' if k % 2 else 'wood'):
            mesh.box((xm, r['y'], 0.5 * (QUAY_Z - 0.1 + r['zt'])), (r['b'] - r['a'], r['h'], r['zt'] - QUAY_Z + 0.1), 0.0, P['wood'] if k % 2 else (0.55, 0.52, 0.48))
    with mesh.part('wood', False):
        for _ in range(70):
            x = 0.5 * (x0 + x1) + rng.uniform(-2.6, 2.6); y = yf(x) + rng.uniform(0.2, 6.2)
            h = 3.0 * (1 - abs(x - 0.5 * (x0 + x1)) / 3.2) * rng.uniform(0.5, 1.0) + 0.2
            mesh.box((x, y, QUAY_Z + h * rng.uniform(0.4, 1.1)), (rng.uniform(2.0, 6.0), rng.uniform(0.15, 0.4), rng.uniform(0.15, 0.35)), rng.uniform(0, math.pi), tuple(np.array(P['wood']) * rng.uniform(0.7, 1.3)),
                     tilt=(rng.uniform(-0.4, 0.4), rng.uniform(-0.5, 0.5)))
    with mesh.part('wood', False):
        for x, y in posts:
            mesh.cyl((x, y), 0.45, 0.45, top - 0.3, top + 0.6, (0.3, 0.25, 0.22), n=8)      # bedded in the heap, whose top is up to 0.3 m under `top`


def stair_treads():
    """The treads of the office's stair (A): (x from, x to, top z), from the foot to the landing, each rising sill / n."""
    n, foot, land = O['stair_n'], O['stair_foot'], O['landing'][0]
    run, rise = (land - foot) / n, O['sill'] / n
    return [(foot + k * run, foot + (k + 1) * run, QUAY_Z + rise * (k + 1)) for k in range(n)]


def office(mesh, moment, rng):
    """The harbour office: two rooms, the door of the ground floor (open in A, a beam across it in B), the upper door on a stone landing 4.0 m over the quay (barred in
    A, open in B), and the stone stair hung on the front up to the landing: shut by a gate at its foot in A, lost in B (its stubs are only drawn, by the art)."""
    x0, x1, y0, d = O['x0'], O['x1'], O['y0'], O['depth']
    y1 = y0 + d
    zb = QUAY_Z - 0.3
    eave = QUAY_Z + O['height']
    col = plaster((0.90, 0.80, 0.64), rng)
    stone = P['stone']
    d0, d1 = O['door']; u0, u1 = O['upper']
    door_top = QUAY_Z + O['door_h']; up_top = SILL_Z + O['upper_h']
    slab_top = SILL_Z; slab_bot = SILL_Z - O['slab']

    def block(xa, xb, ya, yb, za, zt, c):
        mesh.box((0.5 * (xa + xb), 0.5 * (ya + yb), 0.5 * (za + zt)), (xb - xa, yb - ya, zt - za), 0.0, c)
    with mesh.part('plaster'):
        block(x0, d0, y0, y0 + WALL, zb, eave, col)                             # the south wall, on the back edge of the quay, with its two doors
        block(d0, d1, y0, y0 + WALL, door_top, eave, col)
        block(d1, u0, y0, y0 + WALL, zb, eave, col)
        block(u0, u1, y0, y0 + WALL, zb, SILL_Z, col)
        block(u0, u1, y0, y0 + WALL, up_top, eave, col)
        block(u1, x1, y0, y0 + WALL, zb, eave, col)
        block(x0, x1, y1 - WALL, y1, zb, eave, col)                             # north, west and east
        block(x0, x0 + WALL, y0 + WALL, y1 - WALL, zb, eave, col)
        block(x1 - WALL, x1, y0 + WALL, y1 - WALL, zb, eave, col)
    la, lb = O['landing']
    lo, lt = O['landing_out'], O['landing_t']
    with mesh.part('stone'):
        block(la, lb, y0 - lo, y0, SILL_Z - lt, SILL_Z, stone)                  # the landing (both moments): its outer edge is the grip
        for xc in (la + 0.35, lb - 0.35):                                       # on two corbels
            block(xc - 0.2, xc + 0.2, y0 - 0.5, y0, SILL_Z - lt - 0.9, SILL_Z - lt, stone)
        if moment == 'A':
            for a, b, top in stair_treads():                                    # A: the treads hung on the wall, each resting on the one below
                block(a, b, y0 - O['stair_out'], y0, top - O['tread_t'], top, stone)
    ha, hb = O['hood']                                                          # the hood over the upper door (both moments), on the hoist's brackets
    hp, ho, ht = math.radians(O['hood_pitch']), O['hood_out'], 0.12
    with mesh.part('roof'):
        mesh.box((0.5 * (ha + hb), y0 - 0.5 * ho, SILL_Z + O['hood_z'] - 0.5 * ho * math.tan(hp) - 0.5 * ht), (hb - ha, ho / math.cos(hp), ht), 0.0, P['roof'][2],
                 tilt=(0.0, hp))
    if moment == 'A':
        rail = 0.05
        with mesh.part('iron'):
            for a, b, top in stair_treads():                                    # A: the rail along the open side of the stair and the landing
                block(a, b, y0 - O['stair_out'], y0 - O['stair_out'] + rail, top, top + O['rail_h'], IRON)
            block(la, lb, y0 - lo, y0 - lo + rail, SILL_Z, SILL_Z + O['rail_h'], IRON)
            block(la, la + rail, y0 - lo, y0 - O['stair_out'], SILL_Z, SILL_Z + O['rail_h'], IRON)
            foot, out, gate = O['stair_foot'], O['stair_out'], QUAY_Z + O['gate_h']
            block(foot - rail, foot, y0 - out, y0, QUAY_Z, gate, IRON)                         # A: the gate at the foot, shut, and its screen along the first treads
            block(foot, stair_treads()[O['screen'] - 1][1], y0 - out, y0 - out + rail, QUAY_Z, gate, IRON)
    with mesh.part('wood'):
        block(x0 + WALL, x1 - WALL, y0 + WALL, y1 - WALL, slab_bot, slab_top, P['wood'])                                  # the floor of the upper room
        mesh.box((0.5 * (x0 + x1), 0.5 * (y0 + y1), QUAY_Z + 0.01), (x1 - x0 - 2 * WALL, d - 2 * WALL, 0.02), 0.0, tuple(np.array(P['wood']) * 0.8))   # the floor of the ground floor
        k0, k1, a, b = O['desk']
        mesh.box((0.5 * (k0 + k1), y0 + 0.5 * (a + b), QUAY_Z + O['desk_h'] / 2), (k1 - k0, b - a, O['desk_h']), 0.0, P['wood'])                       # the desk
    pitch = math.radians(O['pitch']); ov = O['eave_out']
    hh = (0.5 * d + ov) * math.tan(pitch)
    ym = 0.5 * (y0 + y1)
    rcol = P['roof'][1]
    with mesh.part('roof'):
        mesh.quad((x0 - ov, y0 - ov, eave), (x1 + ov, y0 - ov, eave), (x1 + ov, ym, eave + hh), (x0 - ov, ym, eave + hh), rcol, 0, 0.9)
        mesh.quad((x1 + ov, y1 + ov, eave), (x0 - ov, y1 + ov, eave), (x0 - ov, ym, eave + hh), (x1 + ov, ym, eave + hh), tuple(np.array(rcol) * 0.97), 0, 0.9)
    with mesh.part('plaster'):
        for xx in (x0, x1):
            mesh.tri((xx, y0, eave), (xx, y1, eave), (xx, ym, eave + 0.5 * d * math.tan(pitch)), col, 0, 0.8)
    if moment == 'A':
        with mesh.part('wood'):
            mesh.box((0.5 * (u0 + u1), y0 + 0.5 * WALL, 0.5 * (SILL_Z + up_top)), (u1 - u0, WALL, O['upper_h']), 0.0, tuple(np.array(P['wood']) * 0.9))   # A: the upper door is barred
    else:
        with mesh.part('wood'):
            mesh.box((0.5 * (d0 + d1), y0 - 0.1, QUAY_Z + 0.5 * O['door_h']), (d1 - d0 - 0.1, 0.6, O['door_h']), 0.0, (0.30, 0.23, 0.17))             # B: the door and a beam have fallen across the ground door
    glass = P['glass']
    for (xa, za, h) in O['windows']:                                         # windows on the south wall
        drawn(mesh, 'glass', (xa - 0.5, y0 - 0.04, za), (xa + 0.5, y0 - 0.04, za), (xa + 0.5, y0 - 0.04, za + h), (xa - 0.5, y0 - 0.04, za + h), glass, 0, 0.2, 0.3)
    lit_p = 0.1 if moment == 'A' else 0.17
    for a_, b_, n_ in (((x1, y0), (x1, y1), (1.0, 0.0)), ((x1, y1), (x0, y1), (0.0, 1.0)), ((x0, y1), (x0, y0), (-1.0, 0.0))):
        windows(mesh, a_, b_, np.array(n_), QUAY_Z, 2, rng, lit_p, False, bay=2.4, ground_h=O['sill'], upper_h=O['sill'])


def hut_room(mesh, b, moment, rng):
    """The lock keeper's hut (docs/DESIGN.md 8.2, 9.2) as a room that is walked: a floor 0.6 m over the quay with a step at its door on the east side, walls over 2.6 m, a hip roof. His
    supper on the table (A) and his shelf of drowned things (B) are scenes of the table of finds."""
    f = Frame(b)
    h = b['w'] / 2
    z0 = b['pad']; z1 = z0 + 3.0
    col = plaster(KIND_PLASTER['hut'], rng)
    col = col if moment == 'A' else tuple(np.array(col) * 0.62)
    door = (1.6, 2.8)
    with mesh.part('plaster'):
        f.box(mesh, -h, h, 0.0, b['d'], 0.4, z0, col)                                                  # the floor, down to the ground
        f.box(mesh, -h, h, 0.0, 0.4, z0, z1, col)                                                      # south
        f.box(mesh, -h, h, b['d'] - 0.4, b['d'], z0, z1, col)                                          # north
        f.box(mesh, -h, -h + 0.4, 0.4, b['d'] - 0.4, z0, z1, col)                                      # west
        f.box(mesh, h - 0.4, h, 0.4, door[0], z0, z1, col)                                             # east, with the door between
        f.box(mesh, h - 0.4, h, door[1], b['d'] - 0.4, z0, z1, col)
        f.box(mesh, h - 0.4, h, door[0], door[1], z0 + 2.2, z1, col)
    with mesh.part('stone'):
        f.box(mesh, h, h + 0.9, door[0] - 0.1, door[1] + 0.1, 0.4, z0 - 0.3, tuple(np.array(P['stone']) * 0.9))     # the step at the door: 0.3 m, then 0.3 m
    with mesh.part('roof'):
        rc = P['roof'][3]
        r0, r1 = f.pt(-1.0, b['d'] / 2), f.pt(1.0, b['d'] / 2)
        e0 = [f.pt(-h - 0.4, -0.4), f.pt(h + 0.4, -0.4), f.pt(h + 0.4, b['d'] + 0.4), f.pt(-h - 0.4, b['d'] + 0.4)]
        hh = 1.4
        for i in range(4):
            a, c2 = e0[i], e0[(i + 1) % 4]
            mid = (a + c2) / 2
            tgt = r0 if np.linalg.norm(mid - r0) < np.linalg.norm(mid - r1) else r1
            mesh.tri((*a, z1), (*c2, z1), (*tgt, z1 + hh), rc if moment == 'A' else tuple(np.array(rc) * 0.6), 0, 0.9)
    lit = moment == 'B'                                                                                # B: his windows are lit, seen past the heap from the pier (10.6)
    with mesh.part('glass', False):
        for u in (-1.2, 1.0):
            p = f.pt(u, -0.02)
            mesh.quad((p[0] - 0.4, p[1], z0 + 1.0), (p[0] + 0.4, p[1], z0 + 1.0), (p[0] + 0.4, p[1], z0 + 2.1), (p[0] - 0.4, p[1], z0 + 2.1),
                      LIT_WINDOW if lit else P['glass'], 1.0 if lit else 0.0, 0.2, 0.0 if lit else 0.3)


def hut_and_winch(mesh):
    """The winch of the sea gate on the west quay (iron, beside the lock keeper's place)."""
    wx, wy = spec.WINCH_XY
    with mesh.part('iron'):
        mesh.box((wx, wy, QUAY_Z + 0.5), (0.6, 0.6, 1.0), 0.0, (0.24, 0.22, 0.21))
    with mesh.part('iron', False):
        mesh.box((wx, wy, QUAY_Z + 1.06), (0.9, 0.12, 0.12), 0.0, (0.24, 0.22, 0.21))      # the handle, on the drum


def grips():
    """The marked ledges of the harbour (docs/DESIGN.md 3.7): ((x0, y0), (x1, y1), top z, moments) along the top edge of each. The outer edge of the office's landing,
    in B (in A its rail stands over it, and the stair goes up)."""
    (la, lb), y = O['landing'], O['y0'] - O['landing_out']
    return [((la, y), (lb, y), SILL_Z, 'B')]


def town_lamps():
    """Lights of the town as (x, y, z, range, colour, intensity, flicker, moment): the street lamps of both moments, the strings of the fair (A), the office."""
    warm = (1.0, 0.76, 0.46)
    out = []
    for x, y in harbour.lamp_spots():                                 # the lamps of the quay stand in both moments: the light in their lantern
        out.append((x, y, QUAY_Z + spec.QUAY_LAMPS['height'] + 0.21, 14.0, warm, 18.0, 0.05, 'AB'))
    for x in (-14.0, 0.0, 14.0, 28.0, 40.0):                          # A: the strings of fair lights over the quay
        out.append((x, yf(x) + 5.0, 4.4, 14.0, warm, 18.0, 0.08, 'A'))
    xm = 0.5 * (O['x0'] + O['x1'])
    out.append((xm, O['y0'] + 3.0, QUAY_Z + 2.2, 10.0, warm, 12.0, 0.05, 'A'))                  # A: a lamp on the ground floor
    out.append((xm - 1.0, O['y0'] + 3.0, SILL_Z + 1.4, 10.0, warm, 14.0, 0.05, 'B'))             # B: a lit window upstairs: someone is still here
    out.append((spec.HUT['c'][0] + 3.5, spec.HUT['c'][1] + 0.5, 2.6, 12.0, warm, 14.0, 0.05, 'B'))      # B: a lamp at the hut of the lock keeper
    return out
