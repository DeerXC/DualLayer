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

from .. import terrain as T, spec
from ..solids import gate as GS, hut as HS, office as OS
from ..mesh import P, plaster
from . import harbour, looks, prepare, scenes
from .blocks import centre_half, emit_block
from .houses import KIND_PLASTER
from .houses import windows, drawn, LIT_WINDOW

yf = T.quay_face
O = spec.OFFICE
QUAY_Z = spec.QUAY_Z
SILL_Z = OS.SILL_Z                      # the sill of the upper door and the floor of the upper room
HEAD = QUAY_Z + 0.6                    # the centre of the crate and the stone: 1.2 m on a quay that is 1 m over the sea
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


def things(walls, finds_):
    """The things that change, as dicts: name, verb, handle, boxes (state, moment, material, centre, half, yaw, and the name of a look of island/parts/looks.py: what is drawn in its place), item, after, text.
    `walls`: the faces a drawn mark is put on (world.wall_faces); `finds_` the table of finds as the island holds it (t['finds'], each at the height of its floor)."""
    A, B = 'A', 'B'
    both = 'AB'
    h = spec.CRATE['half']
    half = (h, h, h)
    stop = (*crate_xy(spec.CRATE['stop_x']), HEAD)
    head = (*crate_xy(spec.CRATE['head_x']), HEAD)                   # pushed by hand along the quay to the stop
    out = [dict(name='crate', verb='push', handle=(head[0], head[1], QUAY_Z + 1.0), item='', after='', text='THE CRATE RIDES THE OLD CRADLE ALONG THE QUAY.',
                boxes=[(0, A, 'crate', head, half, 0.0, 'crate'), (0, B, 'stone', head, half, 0.0, 'ballast'), (1, A, 'crate', stop, half, 0.0, 'crate'), (1, B, 'stone', stop, half, 0.0, 'ballast')])]
    d0, d1, y0, y1 = O['desk']
    paper = (0.5 * (d0 + d1), O['y0'] + 0.5 * (y0 + y1), QUAY_Z + O['desk_h'] + 0.03)
    out.append(dict(name='crew list', verb='take', handle=(paper[0], paper[1], QUAY_Z + 1.0), item='crew list', after='',
                    text='THE CREW LIST OF THE ALBA. THE LAST NAME IS MIRA.', boxes=[(0, A, 'paper', paper, (0.25, 0.18, 0.03), 0.0, 'crew list')]))
    kx, ky = KEEPER_XY
    wx, wy = spec.WINCH_XY
    a = spec.ALBA
    ax, ay = alba_centre()
    ahalf = 0.5 * (a['x1'] - a['x0'])
    deck = QUAY_Z + a['deck']
    wreck = (*spec.WRECK_XY, 0.0)
    moving = [(state, both, 'iron', *centre_half(b), 0.0, b.what) for state in (0, 1)
              for b in [GS.portcullis_at(state == 1)] + GS.weights(state == 1) + GS.chains(state == 1)]   # the portcullis down, its weights high; lifted, the weights dropped; their chains (rusted in B)
    out.append(dict(name='sea gate', verb='give', handle=(wx + 0.9, wy + 0.4, QUAY_Z + 1.0), item='crew list', after='', boxes=moving + [
        (0, A, 'keeper', (kx, ky, QUAY_Z + 0.9), (0.22, 0.3, 0.9), 0.0, 'keeper'),        # the lock keeper at his winch ...
        (1, A, 'keeper', (kx + 1.6, ky + 1.6, QUAY_Z + 0.9), (0.22, 0.3, 0.9), 0.0, 'keeper'),   # ... and aside when the gate is open
        (0, B, 'wreck', (wreck[0], wreck[1], 5.0), (0.14, 0.14, 5.0), 0.0, 'mast'),       # B before: the mast of the Alba outside the gate and her hull
        (0, B, 'wreck', (wreck[0] + 1.0, wreck[1] + 0.5, -0.1), (3.2, 1.0, 0.45), 0.5, 'hull'),
        (1, B, 'boat', (ax, ay, deck - 0.8), (ahalf, a['width'] / 2, 0.8), 0.0, 'hull'),  # B after: the Alba at her berth, afloat, her deck 0.2 m over the quay
        (1, B, 'wood', (ax + 1.0, ay, deck + 2.6), (0.12, 0.12, 2.6), 0.0, 'mast'),
        (1, B, 'wood', (ax - ahalf + 3.0, ay, deck + 0.9), (1.1, 1.8, 0.9), 0.0, 'cabin'),
        (1, B, 'mark', (ax + 3.5, ay, deck + 0.04), (0.14, 0.2, 0.04), 0.0, 'hatch')] + lit_south_windows(),
        text='THE LOCK KEEPER READS THE NAME. MIRA? HE OPENS THE GATE HIMSELF.|THE LOCK KEEPER STOPS YOU WITH A HAND. ORDERS FROM ABOVE: NOBODY PASSES TONIGHT.'))
    hx, hy, hz = prepare.hut_slot('shelf')                     # P3: in his box on the high shelf, there only while the box stands in B (Things.h `after` a big thing)
    floor = prepare.hut_frame()[1]
    lid = hz + 2 * spec.HUT_BOX['half'][1]
    out.append(dict(name="lock keeper's diary", verb='read', handle=(hx, hy, floor + 1.1), item='Q1', after='papers box', boxes=[(0, B, 'mark', (hx, hy, lid + 0.02), (0.12, 0.08, 0.02), 0.0, 'diary')],
                    text="THE LOCK KEEPERS DIARY: THE GATE WAS NOT OPENED THAT NIGHT. ORDERS FROM ABOVE. I DID NOT KNOW MIRA WAS ON THAT BOAT."))
    cx, cy = 0.5 * (O['x0'] + O['x1']) + 2.2, O['y0'] + 3.0
    on = SILL_Z + O['upper_room']['table'][4]                                # it lies on the harbourmaster's table
    out.append(dict(name='office copy', verb='read', handle=(cx, cy, SILL_Z + 1.0), item='Q1', after='', boxes=[(0, B, 'mark', (cx, cy, on + 0.05), (0.18, 0.25, 0.05), 0.0, 'crew list')],
                    text='THE OFFICE COPY OF THE CREW LIST OF THE ALBA, KEPT DRY. THE LAST NAME, IN A GIRLS HAND: MIRA.'))
    px, py = pier_end()
    out.append(dict(name='carving', verb='read', handle=(px, py + 1.2, QUAY_Z + 1.0), item='Q1', after='', boxes=[(0, A, 'mark', (px, py, QUAY_Z - 0.05), (0.12, 0.1, 0.1), 0.0, 'carving')],
                    text='CARVED ON THE LAST BOLLARD: DONT TELL FATHER. MIRA.'))       # a mark of A: in B it is read inside the circle of the lantern
    out.append(dict(name="alba's log", verb='read', handle=(ax + 3.5, ay, deck + 1.0), item='Q4', after='sea gate', boxes=[(0, B, 'mark', (ax + 3.5, ay, deck + 0.14), (0.05, 0.05, 0.02), 0.0, 'logbook')],
                    text='THE ALBAS LOG: NO LIGHT ON THE ISLAND. WE FELT OUR WAY BACK BY THE ROCKS.'))      # there when the gate has been opened, with the Alba
    out += read_things(walls, finds_)
    return out


def lit_south_windows():
    """B after the gate (DESIGN 8.2): the two south windows of the lock keeper's hut lit too, beside the east one that is lit from the start (10.6): he is
    at home, waiting. A pane of light in each, just in front of the glass in its reveal (spec.HUT_LIT_PANE back from the outer face of the wall)."""
    out = []
    for wall, m, w, sill, top in HS.hut_windows():
        if wall == 'south':
            out.append((1, 'B', 'mark', (HS.x(m), HS.y(spec.HUT_LIT_PANE), 0.5 * (sill + top)), (w / 2, 0.01, (top - sill) / 2), 0.0, 'lit pane'))
    return out


def read_things(walls, finds_):
    """The marks of the table of finds (island/finds.py) that are read: a clue, a reward or a mark of the child with a line of its own, as things of the town file.

    A mark with a look (its `look`, island/parts/looks.py MOUNTS) is held as a prop is: a drawing on the face of the nearest of `walls` (world.wall_faces) within looks.WALL_REACH,
    turned to the reader (inside a room, on the inner face of its wall), at the height of a child's hand; a thing that lies or stands on the floor of its place. A drawing with no wall in reach stops the build, as a prop with nothing
    to hold it does. The handle stays where the table puts it: in front of the wall, where the body stands to read."""
    out = []
    for f in finds_:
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


def office(mesh, moment, rng):
    """The harbour office: its solids (solids/office.py: the walls with their two doors, the landing whose edge is the grip, the stair of A with its rail
    and gate, the floors, the desk, what fills the doors, the hood, the roof) as its colliders, in the plan's colours, and the windows the plan paints."""
    x0, x1, y0, d = O['x0'], O['x1'], O['y0'], O['depth']
    y1 = y0 + d
    col = plaster((0.90, 0.80, 0.64), rng)
    shade = {'ground floor': 0.8, 'barred': 0.9}
    with mesh.part('plaster'):
        for b in OS.walls():
            emit_block(mesh, b, col)
    with mesh.part('stone'):
        for b in OS.landing() + OS.stair_solids(moment):
            emit_block(mesh, b, P['stone'])
    centre, size, pitch = OS.hood()
    with mesh.part('roof'):
        mesh.box(centre, size, 0.0, P['roof'][2], tilt=(0.0, pitch))
    if moment == 'A':
        with mesh.part('iron'):
            for b in OS.rail(moment):
                emit_block(mesh, b, IRON)
    with mesh.part('wood'):
        for b in OS.floors():
            emit_block(mesh, b, tuple(np.array(P['wood']) * shade.get(b.what, 1.0)))
    for b in OS.rooms():                                                     # the stove, the shelf, the table, the press, the chests
        with mesh.part(b.role):
            emit_block(mesh, b, IRON if b.role == 'iron' else tuple(np.array(P['wood']) * 0.7))
    slopes, gables = OS.roof()
    rcol = P['roof'][1]
    with mesh.part('roof'):
        mesh.quad(*slopes[0], rcol, 0, 0.9)
        mesh.quad(*slopes[1], tuple(np.array(rcol) * 0.97), 0, 0.9)
    with mesh.part('plaster'):
        for g in gables:
            mesh.tri(*g, col, 0, 0.8)
    with mesh.part('wood'):
        for b in OS.doors(moment):
            emit_block(mesh, b, tuple(np.array(P['wood']) * shade[b.what]) if moment == 'A' else (0.30, 0.23, 0.17))
    glass = P['glass']
    for (xa, za, h) in O['windows']:                                         # windows on the south wall
        drawn(mesh, 'glass', (xa - 0.5, y0 - 0.04, za), (xa + 0.5, y0 - 0.04, za), (xa + 0.5, y0 - 0.04, za + h), (xa - 0.5, y0 - 0.04, za + h), glass, 0, 0.2, 0.3)
    lit_p = 0.1 if moment == 'A' else 0.17
    for a_, b_, n_ in (((x1, y0), (x1, y1), (1.0, 0.0)), ((x1, y1), (x0, y1), (0.0, 1.0)), ((x0, y1), (x0, y0), (-1.0, 0.0))):
        windows(mesh, a_, b_, np.array(n_), QUAY_Z, 2, rng, lit_p, False, bay=2.4, ground_h=O['sill'], upper_h=O['sill'])


def hut(mesh, moment, rng):
    """The lock keeper's hut (docs/DESIGN.md 8.1 P3, 8.2): its solids (solids/hut.py: the walls with the door in the east one, the floor 0.6 m over the
    quay, the two steps at the door, his bed and stove, the hip roof) as its colliders, in the plan's colours, and the windows the plan paints. B: his
    windows are lit, seen past the heap from the pier (10.6). His supper on the table (A) and his shelf of drowned things (B) are scenes of the finds."""
    col = plaster(KIND_PLASTER['hut'], rng)
    col = col if moment == 'A' else tuple(np.array(col) * 0.62)
    with mesh.part('plaster'):
        for b in HS.hut_walls():
            emit_block(mesh, b, col)
    with mesh.part('wood'):
        emit_block(mesh, HS.hut_floor(), col)
    with mesh.part('stone'):
        for b in HS.steps():
            emit_block(mesh, b, tuple(np.array(P['stone']) * 0.9))
    with mesh.part('wood'):
        for b in HS.furniture():
            emit_block(mesh, b, tuple(np.array(P['wood']) * 0.7) if b.what == 'bed' else IRON)
    rc = P['roof'][3] if moment == 'A' else tuple(np.array(P['roof'][3]) * 0.6)
    slopes, ends = HS.hut_roof()
    with mesh.part('roof'):
        for q in slopes:
            mesh.quad(*q, rc, 0, 0.9)
        for t in ends:
            mesh.tri(*t, rc, 0, 0.9)
    lit = moment == 'B'
    glass = (LIT_WINDOW if lit else P['glass'], 1.0 if lit else 0.0, 0.2, 0.0 if lit else 0.3)
    for wall, m, w, z0, z1 in HS.hut_windows():
        if wall == 'south':
            yy = HS.y(0.0) - 0.02
            drawn(mesh, 'glass', (HS.x(m - w / 2), yy, z0), (HS.x(m + w / 2), yy, z0), (HS.x(m + w / 2), yy, z1), (HS.x(m - w / 2), yy, z1), *glass)
        else:
            xx = HS.x(HS.HALF) + 0.02
            drawn(mesh, 'glass', (xx, HS.y(m - w / 2), z0), (xx, HS.y(m + w / 2), z0), (xx, HS.y(m + w / 2), z1), (xx, HS.y(m - w / 2), z1), *glass)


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
    (la, lb), y = O['landing']['x'], O['y0'] - O['landing']['out']
    return [((la, y), (lb, y), SILL_Z, 'B')]


def town_lamps():
    """Lights of the town as (x, y, z, range, intensity, flicker, moment) (their colour is the warm accent of the palette, island/palette.py): the street lamps of both moments, the strings of the fair (A), the office."""
    out = []
    for x, y in harbour.lamp_spots():                                 # the lamps of the quay stand in both moments: the light in their lantern (not in B's broken one)
        lit = 'A' if x in spec.QUAY_LAMPS['dark_b'] else 'AB'
        out.append((x, y, QUAY_Z + spec.QUAY_LAMPS['height'] + 0.21, 14.0, 18.0, 0.05, lit))
    for x in (-14.0, 0.0, 14.0, 28.0, 40.0):                          # A: the strings of fair lights over the quay
        out.append((x, yf(x) + 5.0, 4.4, 14.0, 18.0, 0.08, 'A'))
    out.append((*OS.room_lamp('ground_room'), 10.0, 12.0, 0.05, 'A'))                          # A: the lamp over the desk of the ground floor
    out.append((*OS.room_lamp('upper_room'), 10.0, 14.0, 0.05, 'B'))                           # B: the lamp on the table upstairs: someone is still here
    out.append((*HS.lamp(), 12.0, 14.0, 0.05, 'B'))                                       # B: the lamp over the lock keeper's door
    return out
