"""The harbour: the pier, the gangway to the mole, the bollards, the slipway and its crane, the mole, the boats, the lamps of the quay and the lights of the
town; the sea gate, shut; the harbour office and the lock keeper's hut, the two rooms of the harbour that are walked (docs/DESIGN.md 8.8).
"""
import math
import numpy as np

from .. import lots, terrain as T, spec
from ..geo import spline
from ..mesh import COLOUR_STEP, P, plaster
from ..solids import gate, hut as HS, office as OS
from . import looks
from .blocks import bollard, centre_half, emit_block, emit_furniture, street_lamp, timber_pile, tone
from .boats import POST, cleats, moored, rope, tangent, turns
from .houses import KIND_PLASTER, drawn, windows

yf = T.quay_face
O = spec.OFFICE
QUAY_Z = spec.QUAY_Z
IRON = (0.18, 0.17, 0.16)               # the rail of the office's stair

STONE_B = tuple(np.array(P['stone']) * 0.9)
TAR = (0.17, 0.14, 0.12)            # tarred timber: the piles of the pier
PLANK_TONES = (0, 1, 0, -1, 1, 0, 0, -1, 0, 1, -1)      # the planks of the pier, in turn: how many steps of a material's colour (mesh.COLOUR_STEP) lighter than the timber. In whole steps,
                                                          # because a colour between two is rounded to them channel by channel and turned one plank salmon, the next ochre


def gangway(mesh, g, za, zb, piles=True):
    """A gangway from g['a'] at the height `za` to g['b'] at `zb`: a deck of raw planks, on two piles in its middle or on none, with a rope on posts each side, lashed to two
    iron rings at its far end."""
    a, b = np.array(g['a']), np.array(g['b'])
    d = b - a
    L = float(np.hypot(*d)); u = d / L; side = np.array([-u[1], u[0]])
    ang, slope = math.atan2(d[1], d[0]), math.atan2(zb - za, L)
    raw = tone(P['wood'], 1.15)
    at = lambda s, o, dz=0.0: (*(a + u * s + side * o), za + (zb - za) * s / L + dz)
    mid = [at(L * f, o, -0.12) for f in (0.5,) for o in (-0.6, 0.6)]
    with mesh.part('wood'):
        mesh.box(at(L / 2, 0.0, -0.06), (L, g['width'], 0.12), ang, raw, tilt=(-slope, 0.0))
    with mesh.part('wood', False):
        for k in range(1, int(L / 0.4)):                                                        # the joints of the planks
            mesh.box(at(k * 0.4, 0.0, 0.003), (0.03, g['width'] - 0.04, 0.01), ang, tone(raw, 0.6), tilt=(-slope, 0.0))
        for o in (-g['width'] / 2 + 0.08, g['width'] / 2 - 0.08):                               # a post at each corner and a rope between them
            p0, p1 = at(0.15, o), at(L - 0.15, o)
            for p in (p0, p1):
                mesh.tube(p, (p[0], p[1], p[2] + 1.0), 0.05, 0.045, raw, n=6)
            mesh.tube((p0[0], p0[1], p0[2] + 0.95), (p1[0], p1[1], p1[2] + 0.95), 0.02, 0.02, (0.72, 0.62, 0.45), n=4)
        for p in mid if piles else ():
            timber_pile(mesh, p[0], p[1], -1.5, p[2], 0.11, raw)
    with mesh.part('iron', False):
        for o in (-0.5, 0.5):                                                                   # the rings it is lashed to
            p = at(L - 0.1, o, 0.02)
            mesh.tube((p[0], p[1], p[2]), (p[0] + u[0] * 0.12, p[1] + u[1] * 0.12, p[2]), 0.06, 0.06, P['dark'], n=6)


def quay_bodies(mesh):
    """What stops a body of the benches and the crates that the art draws before the houses of the quay row (spec.QUAY_THINGS)."""
    ends = {tag: (x0, x1) for x0, x1, _kind, _n, _roof, extra in lots.QUAY_ROW for tag in [extra.get('tag')]}
    with mesh.part('wood'), mesh.collider():
        for kind, house, u, out, long in spec.QUAY_THINGS:
            along, into, front = lots.quay_frame(0.5 * sum(ends[house]))
            x, y = front + u * along - out * into
            deep, high = spec.QUAY_BODY[kind]
            mesh.box((x, y, QUAY_Z + 0.5 * high), (long, deep, high), math.atan2(along[1], along[0]), P['wood'])


def pier_and_harbour(mesh, skip_bollards=()):
    """The pier, bollards, the slipway and the crane, the mole.
    `skip_bollards`: the x of the bollards that art draws (spec.ART)."""
    x0 = spec.PIER_X
    yface = yf(x0)
    L = spec.PIER_LEN

    def colour(part, k=1.0):
        """The look follows the stuff (spec.PIER_STUFF): raw timber pale, tarred timber black."""
        return tone({'raw timber': P['wood'], 'tarred timber': TAR}[spec.PIER_STUFF[part]], k)

    with mesh.part('wood'):
        mesh.box((x0, yface - L / 2 - 0.2, 0.94), (2.4, L, 0.12), 0, colour('deck'))                       # the deck is one slab, its top the level of the quay
    with mesh.part('wood', False):
        for k in range(int(L / 0.45)):                                                                   # the planks, each its own tone, a dark joint after each
            y = yface - k * 0.45 - 0.24
            for y0, y1, c in ((y, y - 0.41, tuple(c + COLOUR_STEP * PLANK_TONES[k % len(PLANK_TONES)] for c in colour('deck'))), (y + 0.04, y, colour('deck', 0.6))):
                mesh.quad((x0 - 1.2, y1, 1.003), (x0 + 1.2, y1, 1.003), (x0 + 1.2, y0, 1.003), (x0 - 1.2, y0, 1.003), c)
        for sx in (-1.1, 1.1):                                                                           # a beam under each edge of the deck, on the heads of the piles
            mesh.box((x0 + sx, yface - L / 2 - 0.2, 0.8), (0.14, L, 0.16), 0, colour('stringers', 0.7))
        for k in range(0, int(L / 3.0) + 1):                                               # a bent every 3 m: two round piles and a cross of braces between them
            y = yface - k * 3.0
            for sx in (-1.1, 1.1):
                timber_pile(mesh, x0 + sx, y, -1.5, 0.88, 0.15, colour('bents'))
            for s in (-1.0, 1.0):
                mesh.tube((x0 - 1.1 * s, y, 0.7), (x0 + 1.1 * s, y, 0.15), 0.05, 0.05, colour('bents', 1.2), n=5)
    with mesh.part('iron', False):
        for x in np.arange(-20, 44, 6.5):      # bollards along the quay, but those that art draws (spec.ART)
            if float(x) not in skip_bollards:
                bollard(mesh, x, yf(x) + 0.7, spec.QUAY_Z, P['dark'])
        crane(mesh, 38.4, yf(41.5) + 1.4)
    gangway(mesh, spec.GANGWAY, spec.QUAY_Z + spec.QUAY_STONE['lip'], spec.MOLE_TOP)                    # the fair's, from the east end of the quay to the mole
    with mesh.part('stone'):
        sw = spec.SLIPWAY      # the slipway: a ramp down into the water
        head = yf(sw['at']) + 0.2
        mesh.quad((sw['x0'], head, sw['top']), (sw['x1'], head, sw['top']), (sw['x1'], head - sw['run'], sw['foot']), (sw['x0'], head - sw['run'], sw['foot']),
                  tuple(np.array(P['quay']) * 0.85), 0, 0.8)
        mol = spline(spec.MOLE, 60)      # the mole
        top, foot, wall = spec.MOLE_TOP, spec.MOLE_FOOT, spec.MOLE_WALL
        for i in range(len(mol) - 1):
            a, b = mol[i], mol[i + 1]
            d = b - a; Ln = np.hypot(*d); ang = math.atan2(d[1], d[0])
            m = (a + b) / 2
            mesh.box((m[0], m[1], (top + foot) / 2), (Ln + 0.1, spec.MOLE_WIDTH, top - foot), ang, STONE_B, tuple(np.array(P['pave']) * 0.95))
            if (i + wall['phase']) % wall['every'] >= wall['run']:
                continue      # a gap in the parapet: the sea is seen through it
            nrm = np.array([d[1], -d[0]]) / Ln      # parapet on the sea side
            if nrm[1] < 0:
                nrm = -nrm
            off = spec.MOLE_WIDTH / 2 - wall['thick'] / 2 - 0.05
            parapet_piece(mesh, m - nrm * off, Ln, ang, top, wall, (i - 1 + wall['phase']) % wall['every'] >= wall['run'],
                          (i + 1 + wall['phase']) % wall['every'] >= wall['run'], tone(STONE_B, 0.92 + 0.08 * (i % 2)))
        mesh.cyl((mol[0][0], mol[0][1]), 1.3, 1.1, top, 5.5, STONE_B, n=10)
    with mesh.part('stone', False):                                       # both faces of the mole in dressed courses, weed at the water, as the quay's face (quay_stone)
        q = spec.QUAY_STONE
        tang = np.gradient(mol, axis=0)
        side = np.c_[-tang[:, 1], tang[:, 0]] / np.hypot(tang[:, 0], tang[:, 1])[:, None]
        rng = np.random.default_rng(41)
        for s_ in (1.0, -1.0):
            line = mol + side * s_ * (spec.MOLE_WIDTH / 2 + 0.1)
            courses(mesh, line, q['foot'], top - 0.05, q['course'], q['block'], tone(STONE_B, 0.95), q['weed'], rng)
    with mesh.part('roof'):
        mesh.cone((mol[0][0], mol[0][1]), 1.6, 5.5, 7.2, P['slate'], n=10)


def sea_gate(mesh):
    """The two stone piers of the sea gate with their caps and the truss between them (solids/gate.py); the iron that hangs from them is gate_iron's."""
    with mesh.part('stone'):
        for b in gate.piers():
            emit_block(mesh, b, tone(STONE_B, 0.9 if b.what == 'cap' else 1.0))
    with mesh.part('iron'):
        for b in gate.truss():
            emit_block(mesh, b, (0.24, 0.22, 0.21))


def gate_iron(mesh):
    """The iron of the sea gate that the art does not draw, the gate shut (solids/gate.py): the portcullis down across the opening, the two counterweights high
    on the piers' harbour faces and the chains, each drawn as its look (parts/looks.py) and solid."""
    with mesh.part('iron'):
        for b in [gate.portcullis_down()] + gate.weights() + gate.chains():
            c, half = centre_half(b)
            looks.to_mesh(mesh, c, half, 0.0, b.what)


def courses(mesh, line, z0, z1, course, block, base, weed, rng):
    """Dressed stone along the polyline `line` (x, y points), from z0 to z1, in courses `course` m high of blocks about `block` m long, each course's joints halfway along the
    blocks of the one under it, each block its own tone of `base`, a little apart from its neighbours so that the joints read; under the line of the weed (z <= `weed`) darker and
    greener. Each block is 0.3 m deep, centred on the line."""
    seg = np.diff(line, axis=0)
    lens = np.hypot(seg[:, 0], seg[:, 1])
    along = np.concatenate([[0.0], np.cumsum(lens)])
    total = along[-1]

    def at(s):
        i = min(int(np.searchsorted(along, s, side='right')) - 1, len(seg) - 1)
        f = (s - along[i]) / max(lens[i], 1e-9)
        return line[i] + seg[i] * f, seg[i] / max(lens[i], 1e-9)

    z = z0
    k = 0
    while z < z1 - 1e-3:
        h = min(course, z1 - z)
        s = -block / 2 if k % 2 else 0.0
        while s < total:
            s0, s1 = max(s, 0.0), min(s + block * rng.uniform(0.8, 1.2), total)
            if s1 - s0 > 0.1:
                (p0, d), (p1, _) = at(s0), at(s1)
                m = (p0 + p1) / 2
                col = tone(base, rng.uniform(0.88, 1.06))
                if z + h <= weed + 1e-3:
                    col = tone((col[0] * 0.7, col[1] * 0.78, col[2] * 0.66), 0.75)
                mesh.box((m[0], m[1], z + h / 2), (np.hypot(*(p1 - p0)) - 0.03, 0.3, h - 0.03), math.atan2(d[1], d[0]), col)
            s += block * rng.uniform(0.8, 1.2)
        z += h
        k += 1


def parapet_piece(mesh, c, length, ang, top, wall, first, last, col):
    """One segment of a piece of the mole's parapet, centred at c on the walk (top): the wall under a coping a hand wider and lighter, and where the piece begins
    or ends (first, last) a pier a little wider than the wall, so that each piece reads as a built length of wall and not as a box. The height is
    MOLE_WALL's in every part: the coping is the top of the wall, not more on it."""
    h, t, cap = wall['height'], wall['thick'], wall['cap']
    mesh.box((c[0], c[1], top + (h - cap) / 2), (length + 0.1, t, h - cap), ang, col)
    mesh.box((c[0], c[1], top + h - cap / 2), (length + 0.1, t + 0.14, cap), ang, tone(P['pave'], 0.95))
    u = np.array([math.cos(ang), math.sin(ang)])
    for end, sign in ((first, -1.0), (last, 1.0)):
        if end:
            e = c + u * sign * (length / 2 - wall['pier'] / 2)
            mesh.box((e[0], e[1], top + (h - cap) / 2), (wall['pier'], t + 0.2, h - cap), ang, tone(col, 0.9))
            mesh.box((e[0], e[1], top + h - cap / 2), (wall['pier'] + 0.1, t + 0.3, cap), ang, tone(P['pave'], 0.9))


COPING_PROUD = 0.25    # the coping's front stands this far out from the dressed face (0.1 over the stone, 0.15 of overhang)


def coping_front():
    """How far the walked edge of the quay, the front of its solid coping, stands out from terrain.quay_face (a boat moored along the quay lies beyond it)."""
    return spec.QUAY_STONE['front'] + COPING_PROUD


def quay_stone(mesh, rng):
    """The dressed face of the quay: courses of stone in front of the ground's own face (which, cut from a grid of half-metre cells, is stepped), weed at the water, and a coping
    along its top over the stepped edge. The courses are only drawn; the coping is solid, so the walked edge is its front: the ground's last cells, which fall to the
    sea over half a metre, lie under it, and a body on the lip stands level instead of sliding into the harbour."""
    q = spec.QUAY_STONE
    xs = [(-24.0, 45.5)]
    for g0, g1 in q['gaps']:
        xs = [(a, b) for (a0, b0) in xs for (a, b) in ((a0, min(b0, g0)), (max(a0, g1), b0)) if b - a > 0.5]
    lines = [np.array([(x, yf(x) - q['front']) for x in np.linspace(a, b, max(2, int((b - a) / 0.5) + 1))]) for a, b in xs]
    with mesh.part('stone', False):
        for line in lines:
            courses(mesh, line, q['foot'], spec.QUAY_Z - 0.12, q['course'], q['block'], tone(P['quay'], 0.82), q['weed'], rng)
    with mesh.part('stone', True):
        for line in lines:
            for i in range(len(line) - 1):                              # the coping: a dressed lip over the edge, a little proud of the face
                p0, p1 = line[i], line[i + 1]
                d = p1 - p0; L = np.hypot(*d); u = d / L; nrm = np.array([u[1], -u[0]])
                m = (p0 + p1) / 2 + nrm * (COPING_PROUD - q['coping'] / 2)
                mesh.box((m[0], m[1], spec.QUAY_Z - 0.06 + q['lip'] / 2), (L + 0.02, q['coping'], 0.12 + q['lip']), math.atan2(d[1], d[0]), tone(P['quay'], 1.02), tone(P['quay'], 1.08))


BOAT_SPOTS = [(-14, -33.0, 0.15), (-15.5, -37.0, 0.1), (17.2, -31.5, 0.2), (21, -34.5, 0.1), (29, -37.0, -0.25),      # clear of the stage and its public (spec.STAGE)
              (13, -39.0, 0.12), (35.5, -34.5, 0.0), (-10.2, -39.4, 0.3), (25, -39.8, -0.1), (32.5, -31.6, 0.0)]


BOAT_COLOURS = [(0.78, 0.30, 0.22), (0.22, 0.42, 0.58), (0.88, 0.82, 0.68), (0.30, 0.50, 0.36), (0.9, 0.7, 0.2)]


FAIR = range(len(BOAT_SPOTS), len(BOAT_SPOTS) + len(spec.FAIR_BOATS))      # the numbers of the fair's boats, after the basin's
PILE_TURN = 0.15 + spec.ROPE['r']                                         # the radius of the turns on a pile of the pier


def day_spots(numbers):
    """(number, x, y, the way of the bow) of the boats of `numbers`, where they lie by day: in the basin, and after them the fair's along the pier, bow to the sea."""
    spots = BOAT_SPOTS + [(x, y, -math.pi / 2) for x, y in spec.FAIR_BOATS]
    return [(k, *spots[k]) for k in numbers]


def float_all(mesh, boats):
    for k, x, y, a in boats:
        moored(mesh, x, y, a, BOAT_COLOURS[k % len(BOAT_COLOURS)], k)


def berths():
    """(number, x, y, the way of the bow) of the boats called back to the quay (spec.BERTHS): along its face."""
    along = lambda x: math.atan2(yf(x + 1.0) - yf(x - 1.0), 2.0)
    return [(k, x, yf(x) - off, along(x)) for k, (x, off, _s, _b) in spec.BERTHS.items()]


def moorings(k, x, y, a):
    """The two ropes of a boat at the quay, as points: from the turns on the bollard over the edge of the coping to the turns on the post at the stern and at the bow."""
    R, top = spec.ROPE, spec.QUAY_Z + spec.QUAY_STONE['lip']
    out = []
    for post, end, high in zip(spec.BERTHS[k][2:], cleats(x, y, a), R['high']):
        turn = np.array(tangent((post, yf(post) + 0.7), end, R['round']))
        end = (*tangent(end, turn, POST + R['r']), end[2])
        way = np.array(end[:2]) - turn
        way /= np.linalg.norm(way)
        s = np.linspace(0.0, 4.0, 401)[:, None]                         # to the outer edge of the coping, where the rope bends down
        path = turn + way * s
        edge = path[int(np.argmax([y < yf(x) - spec.QUAY_STONE['front'] - COPING_PROUD for x, y in path]))]
        out.append([(*turn, spec.QUAY_Z + high), (*edge, top + R['over']), end])
    return out


def pier_moorings(k, x, y, a):
    """The two ropes of a boat at the pier: (the head of the pile, the points from the turns on it to those on the post, the post)."""
    out = []
    for end in cleats(x, y, a):
        pile = (spec.PIER_X + math.copysign(1.1, x - spec.PIER_X), yf(spec.PIER_X) - 3.0 * round((yf(spec.PIER_X) - end[1]) / 3.0), 0.64)
        start = (*tangent(pile, end, PILE_TURN), pile[2])
        out.append((pile, [start, (*tangent(end, start, POST + spec.ROPE['r']), end[2])], end))
    return out


def tie(mesh, post, radius, line, end, sag):
    """A rope along the points `line` with its turns at both ends: round `post` (`radius` from its middle) and round the boat's post `end`."""
    turns(mesh, post, radius)
    turns(mesh, end, POST + spec.ROPE['r'])
    rope(mesh, line, sag)


def day_boats():
    """(boat, whether it lies there in the storm night too) of every boat before the storm, as day_spots has them. The outer ones of the basin and the fair's keep their place in the
    night of a mended aerial; those of spec.BERTHS are called back to the quay in it (berthed). Drawn, not stood on."""
    return [(boat, boat[0] not in spec.BERTHS) for boat in day_spots(range(len(BOAT_SPOTS) + len(spec.FAIR_BOATS)))]


def fair_ropes(mesh):
    """The ropes of the fair's boats, tied to the heads of the pier's piles."""
    for boat in day_spots(FAIR):
        for pile, line, end in pier_moorings(*boat):
            tie(mesh, pile, PILE_TURN, line, end, spec.ROPE['slack'])


def berthed(mesh):
    """The boats of spec.BERTHS in the storm night, called back in time: along the quay, each held by two ropes."""
    float_all(mesh, berths())
    for boat in berths():
        for post, line, end in zip(spec.BERTHS[boat[0]][2:], moorings(*boat), cleats(*boat[1:])):
            tie(mesh, (post, yf(post) + 0.7, line[0][2]), spec.ROPE['round'], line, end, spec.ROPE['sag'])


def slipway_z(y):
    """The height of the slipway's surface at y (spec.SLIPWAY): the quay's height inland of its head, its slope seaward of it."""
    sw = spec.SLIPWAY
    head = yf(sw['at']) + 0.2
    return sw['top'] - (sw['top'] - sw['foot']) * float(np.clip((head - y) / sw['run'], 0.0, 1.0))


def crane(mesh, cx, cy):
    """The hand crane over the slipway: a tarred mast on an iron foot, a jib braced from low on the mast out over the water, a stay from the
    mast head to the jib's tip, and a rope down from the tip to a block and a hook."""
    tar, rope = P['dark'], (0.32, 0.27, 0.22)
    top, tip = (cx, cy, 5.2), (cx + 3.0, cy, 5.3)
    mesh.cyl((cx, cy), 0.32, 0.26, 1.0, 1.25, tone(tar, 1.3), n=8)                       # the foot
    mesh.tube((cx, cy, 1.25), top, 0.17, 0.13, tar, n=8)                                  # the mast
    mesh.tube((cx + 0.12, cy, 2.6), tip, 0.1, 0.07, tar, n=6)                             # the jib
    mesh.tube(top, tip, 0.02, 0.02, rope, n=4, cap=False)                                 # the stay
    mesh.tube(tip, (tip[0], cy, 3.4), 0.015, 0.015, rope, n=4, cap=False)                # the rope
    mesh.box((tip[0], cy, 3.3), (0.14, 0.1, 0.22), 0, tone(tar, 1.4))                    # the block
    mesh.tube((tip[0], cy, 3.19), (tip[0] + 0.08, cy, 3.05), 0.02, 0.02, tone(tar, 1.4), n=4)   # the hook


def lamp_spots():
    """(x, y) of each lamp of the quay (spec.QUAY_LAMPS)."""
    q = spec.QUAY_LAMPS
    return [(float(x), yf(x) + q['back']) for x in np.arange(q['x0'], q['x1'], q['every'])]


def lamps(mesh, skip=()):
    """The posts of the lamps of the quay, but those that art draws (`skip`: their x); their light is town_lamps."""
    for x, y in lamp_spots():
        if x in skip:
            continue
        street_lamp(mesh, x, y, spec.QUAY_Z, spec.QUAY_LAMPS['height'], (1.0, 0.8, 0.45))


def town_lamps():
    """Lights of the town as (x, y, z, range, intensity, flicker, the nights it is dark: spec.LAMP_NIGHTS) (their colour is the warm accent of the palette, island/palette.py): the street lamps, the strings of the fair, the office."""
    out = []
    for x, y in lamp_spots():                                         # the light in the lantern of each lamp of the quay
        out.append((x, y, QUAY_Z + spec.QUAY_LAMPS['height'] + 0.21, 14.0, 18.0, 0.05, ('storm', 'festival') if x in spec.LAMP_NIGHTS['festival_dark'] else ('storm',)))
    for x in (-14.0, 0.0, 14.0, 28.0, 40.0):                          # the strings of fair lights over the quay
        out.append((x, yf(x) + 5.0, 4.4, 14.0, 18.0, 0.08, ('storm', 'evening') if x in spec.LAMP_NIGHTS['strings_dark'] else ('storm',)))
    out.append((*OS.room_lamp('ground_room'), 10.0, 12.0, 0.05, ('storm',)))      # the lamp over the desk of the ground floor
    x, depth, up, reach, strength = O['radio']['light']
    out.append((x, O['y0'] + depth, OS.SILL_Z + up, reach, strength, 0.04, ()))   # the dial of the radio upstairs, in every state (spec.LAMP_NIGHTS storm_lit)
    return out


def office(mesh, rng):
    """The harbour office: its solids (solids/office.py: the walls with their two doors, the landing, the stair with its rail
    and screen, the floors, the desk, the hood, the roof) as its colliders, in the plan's colours, and the windows the plan paints."""
    x0, x1, y0, d = O['x0'], O['x1'], O['y0'], O['depth']
    y1 = y0 + d
    col = plaster((0.90, 0.80, 0.64), rng)
    shade = {'ground floor': 0.8}
    with mesh.part('plaster'):
        for b in OS.walls():
            emit_block(mesh, b, col)
    with mesh.part('stone'):
        for b in OS.landing() + OS.stair_solids():
            emit_block(mesh, b, P['stone'])
    centre, size, pitch = OS.hood()
    with mesh.part('roof'):
        mesh.box(centre, size, 0.0, P['roof'][2], tilt=(0.0, pitch))
    with mesh.part('iron'):
        for b in OS.rail():
            emit_block(mesh, b, IRON)
    with mesh.part('wood'):
        for b in OS.floors():
            emit_block(mesh, b, tuple(np.array(P['wood']) * shade.get(b.what, 1.0)))
    for b in OS.rooms():                                                     # the stove, the shelf, the table, the press, the chests
        with mesh.part(b.role):
            emit_furniture(mesh, b, IRON if b.role == 'iron' else tuple(np.array(P['wood']) * 0.7))
    slopes, gables = OS.roof()
    rcol = P['roof'][1]
    with mesh.part('roof'):
        mesh.quad(*slopes[0], rcol, 0, 0.9)
        mesh.quad(*slopes[1], tuple(np.array(rcol) * 0.97), 0, 0.9)
    with mesh.part('plaster'):
        for g in gables:
            mesh.tri(*g, col, 0, 0.8)
    glass = P['glass']
    for (xa, za, h) in O['windows']:                                         # windows on the south wall
        drawn(mesh, 'glass', (xa - 0.5, y0 - 0.04, za), (xa + 0.5, y0 - 0.04, za), (xa + 0.5, y0 - 0.04, za + h), (xa - 0.5, y0 - 0.04, za + h), glass, 0, 0.2, 0.3)
    lit_p = spec.HOUSE['window']['lit']
    for a_, b_, n_ in (((x1, y0), (x1, y1), (1.0, 0.0)), ((x1, y1), (x0, y1), (0.0, 1.0)), ((x0, y1), (x0, y0), (-1.0, 0.0))):
        windows(mesh, a_, b_, np.array(n_), QUAY_Z, 2, rng, lit_p, False, bay=2.4, ground_h=O['sill'], upper_h=O['sill'])


def hut(mesh, rng):
    """The lock keeper's hut (docs/DESIGN.md 8.8): its solids (solids/hut.py: the walls with the door in the east one, the floor 0.6 m over the
    quay, the two steps at the door, his bed and stove, the hip roof) as its colliders, in the plan's colours, and the windows the plan paints. His supper
    on the table is a scene of the finds."""
    col = plaster(KIND_PLASTER['hut'], rng)
    with mesh.part('plaster'):
        for b in HS.hut_walls():
            emit_block(mesh, b, col)
    with mesh.part('wood'):
        emit_block(mesh, HS.hut_floor(), col)
    with mesh.part('stone'):
        for b in HS.steps():
            emit_block(mesh, b, tuple(np.array(P['stone']) * 0.9))
    step, middle = spec.HUT['step'], HS.y(sum(spec.HUT['door']) / 2)
    with mesh.collider(), mesh.part('stone'):
        low = HS.FLOOR - step['rise']
        mesh.wedge((HS.x(HS.HALF + step['ramp']), middle), (HS.x(HS.HALF), middle), spec.HUT['door'][1] - spec.HUT['door'][0], low, HS.FLOOR, low, col)
    with mesh.part('wood'):
        for b in HS.furniture():
            emit_furniture(mesh, b, tuple(np.array(P['wood']) * 0.7) if b.what == 'bed' else IRON)
    rc = P['roof'][3]
    slopes, ends = HS.hut_roof()
    with mesh.part('roof'):
        for q in slopes:
            mesh.quad(*q, rc, 0, 0.9)
        for t in ends:
            mesh.tri(*t, rc, 0, 0.9)
    glass = (P['glass'], 0.0, 0.2, 0.3)
    for wall, m, w, z0, z1 in HS.hut_windows():
        if wall == 'south':
            yy = HS.y(0.0) - 0.02
            drawn(mesh, 'glass', (HS.x(m - w / 2), yy, z0), (HS.x(m + w / 2), yy, z0), (HS.x(m + w / 2), yy, z1), (HS.x(m - w / 2), yy, z1), *glass)
        else:
            xx = HS.x(HS.HALF) + 0.02
            drawn(mesh, 'glass', (xx, HS.y(m - w / 2), z0), (xx, HS.y(m + w / 2), z0), (xx, HS.y(m + w / 2), z1), (xx, HS.y(m - w / 2), z1), *glass)
