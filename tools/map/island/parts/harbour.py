"""The harbour: the pier, the gangway to the mole, the bollards, the slipway and its crane, the mole, the boats, the lamps of the quay and the lights of the
town; the sea gate; the harbour office and the lock keeper's hut, the two rooms of the harbour that are walked (docs/DESIGN.md 8.8).
"""
import functools
import math
import numpy as np

from .. import lots, terrain as T, spec
from ..geo import spline
from ..mesh import P, plaster
from ..solids import gate, hut as HS, office as OS
from . import goods, quayside
from .blocks import bollard, emit_block, emit_furniture, street_lamp, timber_pile, tone
from .boats import POST, cleats, moored, rope, tangent, turns
from .fair import crate_stack
from .houses import KIND_PLASTER, drawn, windows

yf = T.quay_face
O = spec.OFFICE
QUAY_Z = spec.QUAY_Z
IRON = (0.18, 0.17, 0.16)               # the rail of the office's stair

STONE_B = tuple(np.array(P['stone']) * 0.9)
TAR = (0.17, 0.14, 0.12)            # tarred timber: the piles of the pier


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


def quay_things(mesh):
    """What stands before the houses of the quay row (spec.QUAY_THINGS): the crates, the heaps of net and what stops a body of the benches, which the art draws; and the coils of rope by the bollards."""
    ends = {tag: (x0, x1) for x0, x1, _kind, _n, _roof, extra in lots.QUAY_ROW for tag in [extra.get('tag')]}
    rng = np.random.default_rng(53)
    for kind, house, u, out, long in spec.QUAY_THINGS:
        along, into, front = lots.quay_frame(0.5 * sum(ends[house]))
        x, y = front + u * along - out * into
        deep, high = spec.QUAY_BODY[kind]
        turn = math.atan2(along[1], along[0])
        if kind == 'net':
            goods.heaped_net(mesh, (x, y, QUAY_Z), turn, (long, deep, high), rng, goods.TANNED, goods.CORK)
        elif kind == 'crates':
            crate_stack(mesh, (x, y), turn, (long, deep), QUAY_Z, QUAY_Z + high, rng)
        else:
            with mesh.part('wood'), mesh.collider():
                mesh.box((x, y, QUAY_Z + 0.5 * high), (long, deep, high), turn, P['wood'])
    c = spec.QUAY_COILS
    for x in c['xs']:
        goods.coil(goods.At(mesh, (x + c['aside'][0], yf(x) + 0.7 + c['aside'][1], QUAY_Z)), c['r'], c['turns'], c['thick'], flat=True)


def roof_stair_body(mesh):
    """What stops a body of the stones beside the stair to the shed roofs: the buttress over the pit between the roof and the wall of the lane (quayside.roof_stair_sides)."""
    x0, x1, y0, y1, low, top = spec.QUAYSIDE['roof_stair']['pit']
    with mesh.part('stone'), mesh.collider():
        mesh.box(((x0 + x1) / 2, (y0 + y1) / 2, (low + top) / 2), (x1 - x0, y1 - y0, top - low), 0.0, P['stone'], bottom=False)


def pier_and_harbour(mesh, skip_bollards=()):
    """The pier, bollards, the slipway, the mole, and what stops a body of the pier's deck, the mole and the crane, whose planks, stones and timbers are parts/quayside.py's.
    `skip_bollards`: the x of the bollards that art draws (spec.ART)."""
    x0 = spec.PIER_X
    yface = yf(x0)
    L = spec.PIER_LEN

    def colour(part, k=1.0):
        """The look follows the stuff (spec.PIER_STUFF): raw timber pale, tarred timber black."""
        return tone({'raw timber': P['wood'], 'tarred timber': TAR}[spec.PIER_STUFF[part]], k)

    with mesh.part('wood'), mesh.collider():
        mesh.box((x0, yface - L / 2 - 0.2, 0.94), (2.4, L, 0.12), 0, colour('deck'))                       # the deck is one slab, its top the level of the quay
    with mesh.part('wood', False):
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
    gangway(mesh, spec.GANGWAY, spec.QUAY_Z + spec.QUAY_STONE['lip'], spec.MOLE_TOP)                    # the fair's, from the east end of the quay to the mole
    with mesh.part('stone'):
        sw = spec.SLIPWAY      # the slipway: a ramp down into the water
        head = yf(sw['at']) + 0.2
        mesh.quad((sw['x0'], head, sw['top']), (sw['x1'], head, sw['top']), (sw['x1'], head - sw['run'], sw['foot']), (sw['x0'], head - sw['run'], sw['foot']),
                  tuple(np.array(P['quay']) * 0.85), 0, 0.8)
        mol = spline(spec.MOLE, 60)      # the mole
        top, foot, wall = spec.MOLE_TOP, spec.MOLE_FOOT, spec.MOLE_WALL
    with mesh.part('stone'), mesh.collider():
        k = spec.QUAYSIDE['crane']
        mesh.cyl(k['at'], k['drum'], k['drum'], spec.QUAY_Z, spec.QUAY_Z + 0.5, STONE_B, n=10)
        mesh.box((*k['at'], (spec.QUAY_Z + k['head']) / 2), (0.36, 0.36, k['head'] - spec.QUAY_Z), 0.0, TAR)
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


def sea_gate(mesh):
    """What stops a body of the sea gate (solids/gate.py), whose stones and iron are parts/seagate.py's: the two piers with their caps, the girders between them, the stones between the quay's pier and the quay, and the rail before the winch; what moves is sea_gate_at's."""
    with mesh.part('stone'):
        for b in gate.piers() + gate.wing():
            emit_block(mesh, b, STONE_B)
    with mesh.part('iron'):
        for b in gate.girders() + gate.winch_rail():
            emit_block(mesh, b, P['dark'])


def sea_gate_at(mesh, raised):
    """What of the sea gate moves, as bodies: the leaf `raised` over its sill and the two counterweights. The leaf's goes on up to the top of the piers: down, its edge lies 0.7 m
    over the mole, and a body that leaps onto it would walk over the harbour's mouth."""
    leaf = gate.leaf(raised)
    with mesh.part('iron'), mesh.collider():
        for b in [leaf._replace(z1=max(leaf.z1, spec.SEA_GATE['pier']['top'])), *gate.weights(raised)]:
            emit_block(mesh, b, P['dark'])


def parapet_piece(mesh, c, length, ang, top, wall, first, last, col):
    """One segment of a piece of the mole's parapet, centred at c on the walk (top): the wall under a coping a hand wider and lighter, and where the piece begins
    or ends (first, last) a pier a little wider than the wall: what stops a body, drawn by parts/quayside.py parapet. The height is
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


def coping_front():
    """How far the walked edge of the quay, the front of its solid coping, stands out from terrain.quay_face (a boat moored along the quay lies beyond it)."""
    return spec.QUAY_STONE['front'] + spec.QUAY_STONE['proud']


def quay_stone(mesh):
    """What stops a body at the edge of the quay, whose stones are parts/quayside.py's: the coping, so the walked edge is its front (the ground's last cells, which fall to the sea over
    half a metre, lie under it, and a body on the lip stands level instead of sliding into the harbour), and the steps down to the water."""
    q = spec.QUAY_STONE
    with mesh.part('stone'), mesh.collider():
        for a, b in quayside.stretches(q['gaps'], *spec.QUAYSIDE['edge']):
            line = np.array([(x, yf(x) - q['front']) for x in np.linspace(a, b, max(2, int((b - a) / 0.5) + 1))])
            for p0, p1 in zip(line, line[1:]):
                d = p1 - p0; L = np.hypot(*d); u = d / L; nrm = np.array([u[1], -u[0]])
                m = (p0 + p1) / 2 + nrm * (q['proud'] - q['coping'] / 2)
                mesh.box((m[0], m[1], spec.QUAY_Z - 0.06 + q['lip'] / 2), (L + 0.02, q['coping'], 0.12 + q['lip']), math.atan2(d[1], d[0]), P['quay'])
        for c, z in quayside.water_steps(spec.QUAYSIDE):
            u, out = c[3] - c[0], c[1] - c[0]
            m = c.mean(axis=0)
            mesh.box((m[0], m[1], (z + q['foot']) / 2), (np.hypot(*u), np.hypot(*out), z - q['foot']), math.atan2(u[1], u[0]), P['quay'])


BOAT_SPOTS = [(-14, -33.0, 0.15), (-15.5, -37.0, 0.1), (17.2, -31.5, 0.2), (21, -34.5, 0.1), (29, -37.0, -0.25),      # clear of the stage and its public (spec.STAGE)
              (16, -39.2, 0.12), (35.5, -34.5, 0.0), (-10.2, -39.4, 0.3), (25, -39.8, -0.1), (32.5, -31.6, 0.0)]


FAIR = range(len(BOAT_SPOTS), len(BOAT_SPOTS) + len(spec.FAIR_BOATS))      # the numbers of the fair's boats, after the basin's
PILE_TURN = 0.15 + spec.ROPE['r']                                         # the radius of the turns on a pile of the pier


def day_spots(numbers):
    """(number, x, y, the way of the bow) of the boats of `numbers`, where they lie by day: in the basin, and after them the fair's along the pier, bow to the sea."""
    spots = BOAT_SPOTS + [(x, y, -math.pi / 2) for x, y in spec.FAIR_BOATS]
    return [(k, *spots[k]) for k in numbers]


def float_all(mesh, boats):
    for k, x, y, a in boats:
        moored(mesh, x, y, a, k)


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
        edge = path[int(np.argmax([y < yf(x) - spec.QUAY_STONE['front'] - spec.QUAY_STONE['proud'] for x, y in path]))]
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


def fair_ropes():
    """The ropes of the fair's boats, tied to the heads of the pier's piles: (the boat, where the rope leaves what stands, where it meets the boat, what builds it)."""
    return [(boat, line[0], line[-1], functools.partial(tie, post=pile, radius=PILE_TURN, line=line, end=end, sag=spec.ROPE['slack']))
            for boat in day_spots(FAIR) for pile, line, end in pier_moorings(*boat)]


def berth_ropes():
    """The ropes of the boats that were called back in time (spec.BERTHS), two for each, as fair_ropes: what lies on the quay lies still, up to the edge of the coping."""
    return [(boat, line[-2], line[-1], functools.partial(tie, post=(post, yf(post) + 0.7, line[0][2]), radius=spec.ROPE['round'], line=line, end=end, sag=spec.ROPE['sag']))
            for boat in berths() for post, line, end in zip(spec.BERTHS[boat[0]][2:], moorings(*boat), cleats(*boat[1:]))]


def swell(number):
    """The share of the everyday swell that the boat of this number takes (shaders/surge.hlsli SwellRide)."""
    return spec.FAIR_SWELL if number in FAIR else 1.0


def slipway_z(y):
    """The height of the slipway's surface at y (spec.SLIPWAY): the quay's height inland of its head, its slope seaward of it."""
    sw = spec.SLIPWAY
    head = yf(sw['at']) + 0.2
    return sw['top'] - (sw['top'] - sw['foot']) * float(np.clip((head - y) / sw['run'], 0.0, 1.0))


def lamp_spots():
    """(x, y) of each lamp of the quay (spec.QUAY_LAMPS)."""
    return [(x, yf(x) + back) for x, back in spec.QUAY_LAMPS['back'].items()]


def lamps(mesh, skip=()):
    """The posts of the lamps of the quay, but those that art draws (`skip`: their x); their light is town_lamps."""
    for x, y in lamp_spots():
        if x in skip:
            continue
        street_lamp(mesh, x, y, spec.QUAY_Z, spec.QUAY_LAMPS['height'], (1.0, 0.8, 0.45))


def stove_fire(mesh):
    """The fire behind the slots of the stove's door (furniture.stove) on the ground floor of the office, in the storm night alone (town/__init__.py of_the_night)."""
    s0, s1, front, *_ = spec.OFFICE['ground_room']['stove']
    y = spec.OFFICE['y0'] + front - 0.016
    for k in (-1, 0, 1):
        x = 0.5 * (s0 + s1) + 0.13 * (s1 - s0) * k
        mesh.quad((x - 0.02, y, QUAY_Z + 0.46), (x + 0.02, y, QUAY_Z + 0.46), (x + 0.02, y, QUAY_Z + 0.585), (x - 0.02, y, QUAY_Z + 0.585), (1.0, 0.7, 0.3), e=1.0)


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
    (s0, s1, front, *_), (before, up, reach, strength) = (O['ground_room'][k] for k in ('stove', 'fire'))
    out.append((0.5 * (s0 + s1), O['y0'] + front - before, QUAY_Z + up, reach, strength, 0.12, ('noon', 'evening', 'festival')))      # the fire in the stove of the ground floor
    out.append((*O['radio']['spill'], 0.0, ('noon', 'evening', 'festival')))       # and what of it falls onto the quay, seen when no street lamp burns; without a flicker, as the light of a window (src/scene/Lamps.h)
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
    for a_, b_, n_ in (((x1, y0), (x1, y1), (1.0, 0.0)), ((x0, y1), (x0, y0), (-1.0, 0.0))):      # (none on the north wall: it stands in the bank under the lane)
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
