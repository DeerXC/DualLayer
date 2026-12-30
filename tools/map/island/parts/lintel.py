"""The second question on the island (docs/DESIGN.md 8.10): why could nobody get up?

The stall stair climbs from the market square to the hall lane between two houses, under a stone portal at their front on a level landing (a heavy thing is pushed on the level only).
Before the storm its lintel is cracked and held up by a timber prop (the mason will mend it after the fair); in the storm night the lintel has fallen, and broken steps and stones fill
the portal to its vault. What is made, and what is played (the things of the town file, src/scene/Things.h):

    lintel block   push the mason's handcart, a stack of stone on it, into its place beside the prop, where the mason closes the stack to the lintel: in the night the lintel stands on the stone,
                   the fill is gone and the stair is open (the short way from the market to the lanes); a cart nobody pushed lies on its side before the fill, its stones round it
    apple crate    the first plan: push a crate of the fair's apples under it: in the night its slats lie before the fill, the apples round them, and the fill stays

The lintel and the prop stand in the states before the storm, so they are a mesh of those states (town of_the_night). The town file has no mask for the night of a stair that was held
up, so what that night shows, the fill or the lintel, is the look of a thing's box. All sizes are those of spec (STALL, CART, SLIDE, CRUSHED) and the heights of 7.4: the fill is a wall,
the slats a step.
"""
import math

import numpy as np
from shapely.geometry import Point, Polygon

from .. import spec, terrain as T
from ..mesh import P
from . import goods as G, looks, pieces, streetside
from . import flights
from .blocks import tone
from .looks import CUBE, SPHERE

STONE = tuple(np.array(P['stone']) * 0.88)
TIMBER = tone(P['wood'], 0.8)
CRACK = (0.10, 0.085, 0.08)
LINTEL = (0.80, 0.755, 0.675)                   # the lintel's dressed stone


def portal_frame(t):
    """(centre xy, unit tangent up the stair, unit normal to its left, floor height, width) of the portal, from the carved stair."""
    w = next(x for x in t['ways'] if x['id'] == 'stallstair')
    i = int(spec.STALL['s'] / 0.5)
    p = w['p'][i]
    u = w['p'][i + 1] - w['p'][i - 1]
    u = u / np.linalg.norm(u)
    return p, u, np.array([-u[1], u[0]]), float(w['z'][i]), float(w['w'])


def at(f, a, b, z):
    """The island point at a along the stair and b across it, at height z."""
    p, u, n, _z, _w = f
    q = p + u * a + n * b
    return (float(q[0]), float(q[1]), float(z))


def jamb_courses():
    """The dressed blocks of a jamb from its foot up, one long and one short by turns, a joint between two: (the height of the middle, (along, across, up), colour) of each."""
    S = spec.STALL
    n = int(round(S['lintel_bottom'] / S['block']))
    high = S['lintel_bottom'] / n
    return [((k + 0.5) * high, (S['depth'] + 0.07 - 0.06 * (k % 2), S['jamb'] + 0.02, high - 0.025), tone(LINTEL, (1.0, 0.93, 1.05)[k % 3])) for k in range(n)]


def seat_foot():
    """How high a jamb stands in every state: over it are the courses that carry the lintel, which break with it (spec.SLIDE seat)."""
    return spec.STALL['lintel_bottom'] * (1 - spec.SLIDE['seat']['courses'] / len(jamb_courses()))


def jambs(mesh, t):
    """What stands at the portal whatever is done: its two jambs, up to the courses under the lintel. What stops a body goes up to the lintel's foot."""
    f = portal_frame(t)
    _p, u, _n, z, w = f
    S = spec.STALL
    ang = math.atan2(u[1], u[0])
    with mesh.part('stone', False):
        for sg in (-1, 1):
            b = sg * (w / 2 + S['jamb'] / 2)
            with mesh.collider():
                mesh.box(at(f, 0.0, b, z + 0.5 * (S['lintel_bottom'] - S['foot'])), (S['depth'], S['jamb'], S['lintel_bottom'] + S['foot']), ang, STONE)
            mesh.box(at(f, 0.0, b, z + 0.5 * (seat_foot() - S['foot'])), (S['depth'], S['jamb'], seat_foot() + S['foot']), ang, STONE, tone(P['stone'], 1.05))
            for middle, size, colour in jamb_courses()[:-spec.SLIDE['seat']['courses']]:
                mesh.box(at(f, 0.0, b, z + middle), size, ang, colour, tone(LINTEL, 1.05))


def seat_boxes(f):
    """(centre, half size) of the top of each jamb, with the end of the lintel on it: to the right of the way up, then to the left."""
    S = spec.STALL
    low, top = seat_foot(), S['lintel_top']
    return [(at(f, 0.0, sg * (f[4] / 2 + S['jamb'] / 2), f[3] + 0.5 * (low + top)), (S['depth'] / 2, S['jamb'] / 2, 0.5 * (top - low))) for sg in (-1, 1)]


def at_night(colour):
    """A colour of the jamb for a look that the storm night alone shows: as dark as the mesh it stands on."""
    return tuple(np.array(colour) * spec.SLIDE['seat']['night'])


def seat_look(half, shade=tuple):
    """The courses under the lintel where the portal stands, each colour through `shade`."""
    S = spec.STALL
    foot = seat_foot() + half[2]                                                                    # the middle of the box over the floor
    out = [(CUBE, (0.0, 0.0, 0.5 * (seat_foot() + S['lintel_bottom']) - foot), (S['depth'], S['jamb'], S['lintel_bottom'] - seat_foot()), 0.0, 0.0, shade(STONE), 0.0)]
    return out + [(CUBE, (0.0, 0.0, middle - foot), size, 0.0, 0.0, shade(colour), 0.0) for middle, size, colour in jamb_courses()[-spec.SLIDE['seat']['courses']:]]


def stall_treads(t, plan):
    """The treads of the stall stair as they are drawn (flights.laid). `plan`: the stairs and walls (edges.plan_stairs_walls)."""
    return flights.laid(plan, next(item for item in plan if item[0] == 'flight' and item[1] == 'stallstair'), lambda x, y: T.surface(t['Hc'], x, y))


def tread_top(treads, x, y, what):
    """The height of the tread that is drawn at (x, y): what lies on the stair lies on it. The landing is one long tread. `what`: the part that lies there; one that
    lies beside every tread stops the build."""
    for tr in treads:
        if Polygon([tr.a0, tr.b0, tr.b1, tr.a1]).covers(Point(x, y)):
            return tr.top
    raise SystemExit('%s of the thrown cart lies on no tread of the stall stair, at (%.2f, %.2f) (island/spec.py THROWN)' % (what, x, y))


def half_height(size, roll):
    """Half the height of a part of a look (a block, or a disc on its flat side) that is rolled about its length."""
    return 0.5 * (abs(math.cos(roll)) * size[2] + abs(math.sin(roll)) * size[1])


def lintel_box(f):
    """(centre, half size) of the lintel on its jambs."""
    S = spec.STALL
    return at(f, 0.0, 0.0, f[3] + 0.5 * (S['lintel_bottom'] + S['lintel_top'])), (S['depth'] / 2, f[4] / 2 + S['jamb'], 0.5 * (S['lintel_top'] - S['lintel_bottom']))


def lintel_look(half, shade=tuple):
    """The lintel, one dressed stone broken in two (spec.STALL crack): behind, the whole stone; before it, a skin `skin` m thick in two halves that stop at the crack, so the
    crack is an open gap with a dark ground and sides of its own. Its edges are chipped and turned with it; a band runs along the top and the foot of each half.
    Each colour goes through `shade`. A look has at most 32 parts (dlt.MAX_PARTS)."""
    S = spec.STALL
    middle, skin, chip, band = 0.5 * (S['lintel_bottom'] + S['lintel_top']), S['skin'], S['chip'], S['band']
    hu, hv, hw = half
    corners = [(b, h - middle, wide) for b, h, wide in S['crack']]
    out = [(CUBE, (0.5 * skin, 0.0, 0.0), (2 * hu - skin, 2 * hv, 2 * hw), 0.0, 0.0, tone(LINTEL, 0.94), 0.0),
           (CUBE, (0.35 - hu, corners[-1][0], -hw - 0.001), (0.6, corners[-1][2], 0.006), 0.0, 0.0, CRACK, 0.0)]                                     # it goes on along the underside
    for (b0, h0, w0), (b1, h1, w1) in zip(corners, corners[1:]):
        wide, long, turn = 0.5 * (w0 + w1), math.hypot(b1 - b0, h1 - h0), -math.atan2(h1 - h0, b1 - b0)
        b, h, square = 0.5 * (b0 + b1), 0.5 * (h0 + h1), ((h0 - h1) / long, (b1 - b0) / long)                                                        # the way square to the crack, to +b
        out.append((CUBE, (skin - hu - 0.01, b, h), (0.03, long, wide + chip), 0.0, turn, CRACK, 0.0))                                               # the dark ground of the gap
        for sg in (-1, 1):
            edge = (min if sg < 0 else max)(b0, b1) + sg * 0.5 * wide                                                                                # where the half stops: the chips close the rest
            out.append((CUBE, (0.5 * skin - hu, 0.5 * (edge + sg * hv), h), (skin, abs(sg * hv - edge), h0 - h1), 0.0, 0.0, LINTEL, 0.0))
            off = sg * 0.5 * (wide + chip)
            out.append((CUBE, (0.5 * skin - hu - 0.004, b + off * square[0], h + off * square[1]), (skin, long, chip), 0.0, turn, tone(LINTEL, 1.02), 0.0))
    for z, (at_b, _h, wide) in ((hw - 0.5 * band, corners[0]), (0.5 * band - hw, corners[-1])):
        for sg in (-1, 1):
            edge = at_b + sg * (wide + chip)
            out.append((CUBE, (-hu - 0.008, 0.5 * (edge + sg * hv), z), (0.03, abs(sg * hv - edge), band), 0.0, 0.0, tone(LINTEL, 1.09), 0.0))
    return [(*part[:5], shade(part[5]), *part[6:]) for part in out]


def prop_look(half):
    """The timber prop: a post on a sole, a plate under the lintel and two braces to it, the shape of a thing that holds and is no part of the door."""
    S = spec.STALL
    side, (wide, thick), (out, down) = S['prop_side'], S['prop_head'], S['prop_brace']
    top = half[2] - thick
    parts = [(CUBE, (0.0, 0.0, -0.5 * thick), (side, side, 2 * half[2] - thick), 0.0, 0.0, TIMBER, 0.0),
             (CUBE, (0.0, 0.0, half[2] - 0.5 * thick), (1.5 * side, wide, thick), 0.0, 0.0, tone(TIMBER, 1.15), 0.0),
             (CUBE, (0.0, 0.0, -half[2] + S['paved'] + 0.04), (2.0 * side, 2.0 * side, 0.08), 0.0, 0.0, tone(TIMBER, 1.15), 0.0)]
    for sg in (-1, 1):
        parts.append((CUBE, (0.0, sg * 0.5 * out, top - 0.5 * down), (0.55 * side, math.hypot(out, down), 0.55 * side), 0.0, -math.atan2(down, sg * out), tone(TIMBER, 0.9), 0.0))
    return parts


def masons_lantern(mesh, f):
    """The frame of the lantern the mason has hung on the prop, toward who comes up from the square (docs/DESIGN.md 8.10): in the evening the one light of the stair is at the thing that is about to fail."""
    a, b = spec.STALL['prop']
    return G.At(mesh, at(f, a - 0.5 * spec.STALL['prop_side'], b, f[3] + spec.STALL['prop_lantern']), math.atan2(f[1][1], f[1][0]) - 0.5 * math.pi)


def prop_light(t):
    """Its light, as harbour.town_lamps gives a lamp: it burns in the evening alone, on the festival night the mason has gone to the quay and in the storm the prop is gone."""
    frame, light = masons_lantern(None, portal_frame(t)), spec.STREET_LANTERN
    return (*frame.pt(*streetside.FLAME), light['range'], light['intensity'], 0.08, ('festival', 'storm'))


def propped_lintel(mesh, t):
    """The lintel and its prop, as the noon, the evening and the festival have them (town of_the_night): drawn, and the solid of each."""
    f = portal_frame(t)
    ang = math.atan2(f[1][1], f[1][0])
    S = spec.STALL
    lintel = lintel_box(f)
    high = 0.5 * S['lintel_bottom']
    prop = (at(f, *S['prop'], f[3] + high), (0.5 * S['prop_side'], 0.5 * S['prop_side'], high))
    for role, (c, half), look in (('stone', lintel, lintel_look), ('wood', prop, prop_look)):
        with mesh.part(role, False):
            looks.to_mesh(mesh, c, half, ang, look(half))
        with mesh.collider(), mesh.part(role, True):
            mesh.box(c, tuple(2 * h for h in half), ang, STONE)
    streetside.bracket_lantern(masons_lantern(mesh, f))
    with mesh.part('stone', False):
        for c, half in seat_boxes(f):
            looks.to_mesh(mesh, c, half, ang, seat_look(half))


def cart_look(half, home=False):
    """The mason's handcart, inside its box: the bed, two wheels, the legs and the handle toward the one who pushes, and the stones on it, each a little out of line, a rope round them.
    `home`: under the lintel, the mason's last stone and the plate on them close the stack to it, both of new stone, paler than the rest (spec.CART new)."""
    C, lift = spec.CART, spec.STALL['paved'] - 0.01                               # the box stands on the ground a hair under its foot, the cart on the paving
    hu, hv, hw = half
    bed, thick = C['bed']
    across, wide, along = C['wheel']
    wood = tone(P['wood'], 1.05)

    def up(h):
        return h + lift - hw
    out = [(CUBE, (0.0, 0.0, up(bed - 0.5 * thick)), (2 * hu, 2 * hv - 2 * wide - 0.02, thick), 0.0, 0.0, wood, 0.0)]
    shaft = C['handle'] - bed
    for sg in (-1, 1):
        out += pieces.close_look('cart wheel', (along, sg * (hv - 0.5 * wide), up(0.5 * across)), tilt=0.5 * math.pi)
        out.append((CUBE, (-hu + 0.03 + 0.5 * C['lean'], sg * (hv - 0.10), up(0.5 * (bed + C['handle']))), (0.05, 0.05, math.hypot(shaft, C['lean'])), 0.5 * math.pi, math.atan2(C['lean'], shaft), wood, 0.0))
        out.append((CUBE, (-hu + 0.03 + C['lean'], sg * (hv - 0.10), up(0.5 * (bed - thick))), (0.05, 0.05, bed - thick), 0.0, 0.0, tone(wood, 0.75), 0.0))
    out.append((CUBE, (-hu + 0.03, 0.0, up(C['handle'])), (0.05, 2 * hv - 0.06, 0.05), 0.0, 0.0, tone(wood, 0.75), 0.0))

    def stone(which, foot, long, high, turn):
        return pieces.close_look('cart stone %s' % which, (hu - 0.5 * long - 0.02, 0.0, up(foot + 0.5 * high)), turn)

    foot = bed
    for k, (long, _broad, high, turn, _light) in enumerate(C['stones']):
        out += stone(k + 1, foot, long, high, turn)
        foot += high
    long, _broad, _high, turn, _light = C['stones'][-1]
    out += pieces.close_look('cart rope', (hu - 0.5 * long - 0.02, 0.0, up(C['rope'])), turn)
    if home:
        long, broad, thick = C['cap']
        under = spec.STALL['lintel_bottom'] - spec.STALL['paved']                     # the foot of the lintel, over the paving
        slong, _sbroad, turn = C['last']
        out += stone('last', foot, slong, C['last_high'], turn)
        out.append((CUBE, (-spec.STALL['under'], 0.0, up(under - 0.5 * thick)), (long, broad, thick), 0.0, 0.0, tone(P['stone'], C['new']), 0.0))
    return out


def thrown_look(half, tread):
    """The cart on its side before the fill (spec.THROWN): the look of cart_look turned a quarter about its length, so that what stood over the ground lies toward the house, with one wheel under it
    and two of its stones fallen off the bed. `tread`: the top of the tread under it, over the foot of its box."""
    C, thrown = spec.CART, spec.THROWN
    hu, hv, _hw = C['half']
    bed, thick = C['bed']
    across, wide, along = C['wheel']
    wood = tone(P['wood'], 1.05)
    foot = thrown['foot']
    back = -hu + 0.03                                                             # the end of the handle, along the cart

    def up(h):
        return h + tread - half[2]
    out = [(CUBE, (0.0, foot + bed - 0.5 * thick, up(hv)), (2 * hu, thick, 2 * hv - 2 * wide - 0.02), 0.0, 0.0, wood, 0.0),
           *pieces.close_look('cart wheel', (along, foot + 0.5 * across, up(0.5 * wide))),
           (CUBE, (back, foot + C['handle'], up(hv)), (0.05, 0.05, 2 * hv - 0.06), 0.0, 0.0, tone(wood, 0.75), 0.0)]
    shaft = C['handle'] - bed
    for h in (0.10, 2 * hv - 0.10):
        out.append((CUBE, (back + 0.5 * C['lean'], foot + 0.5 * (bed + C['handle']), up(h)), (math.hypot(shaft, C['lean']), 0.05, 0.05), math.atan2(shaft, -C['lean']), 0.0, wood, 0.0))
        out.append((CUBE, (back + C['lean'], foot + 0.5 * (bed - thick), up(h)), (0.05, bed - thick, 0.05), 0.0, 0.0, tone(wood, 0.75), 0.0))
    for k, (a, b, h, turn, roll) in enumerate(thrown['lie']):
        out += pieces.close_look('thrown stone %d' % (k + 1), (a, b, up(h)), turn, tilt=roll)
    return out


def thrown_boxes(f, along, ang, z, treads):
    """The cart nobody pushed, in the storm night: the box of the cart on its side, on the place of the cart that stood there (Things::FindMovers: so it lies where the cart was left), and that of the
    stone that rolled away, with the wheel that leans on it. Each lies on the tread at its own place (`treads`: stall_treads)."""
    C, thrown, b0 = spec.CART, spec.THROWN, spec.STALL['cart_b']
    half = thrown['half']
    cart = at(f, along, b0, z + half[2] + 0.01)
    long, broad, high, _turn, _light = C['stones'][2]
    a, b, turn = thrown['loose']
    stone = at(f, along + a, b0 + b, 0.0)
    middle = tread_top(treads, *stone[:2], 'the loose stone') + 0.5 * (high - C['joint'])
    wa, wb, wturn, wroll = thrown['wheel']
    disc = (C['wheel'][0], C['wheel'][0], C['wheel'][1])
    rim = tread_top(treads, *at(f, along + wa, b0 + wb, 0.0)[:2], 'the loose wheel') + half_height(disc, wroll)      # the height of the wheel's middle
    c, s = math.cos(turn), math.sin(turn)
    du, dv = wa - a, wb - b                                                       # from the stone to the wheel, turned into the stone's frame
    look = pieces.close_look('thrown stone 3') + pieces.close_look('cart wheel', (du * c + dv * s, dv * c - du * s, rim - middle), wturn - turn, tilt=wroll)
    return [(0, 'B', 'block', cart, half, ang, thrown_look(half, tread_top(treads, *cart[:2], 'the box') - (cart[2] - half[2]))),
            (0, 'B', 'block', (*stone[:2], middle), (0.5 * long, 0.5 * broad, 0.5 * high), ang + turn, look)]


def fill_boxes(f, ang):
    """What fell, as the two boxes that close the portal, toward the square and toward the lane; each is drawn as its half of the heap (art/close/slide.py)."""
    F = spec.SLIDE
    (hu, hv, hw), z = F['half'], f[3] + F['middle']
    return [(0, 'B', 'rubble', at(f, 0.5 * sg * hu, 0.0, z), (0.5 * hu, hv, hw), ang, pieces.close_look(name)) for sg, name in ((-1, 'slide square'), (1, 'slide lane'))]


def crate_look(half):
    """The crate of apples (art/close/slide.py apple_crate) on the paving: the ground that carries its box is under that."""
    return pieces.close_look('apple crate', (0.0, 0.0, spec.STALL['paved'] - half[2]))


def slats_look():
    """The slats of the crushed crate and the apples that rolled out of it."""
    C = spec.CRUSHED
    wide, thick = C['slat']
    foot = -C['half'][2]
    out = [(CUBE, (a, b, foot + thick * (0.5 + 0.9 * k)), (long, wide, thick), turn, 0.0, tone(P['wood'], (0.75, 0.6)[k % 2]), 0.0) for k, (a, b, long, turn) in enumerate(C['slats'])]
    return out + [(SPHERE, (a, b, foot + 0.5 * C['apple']), (C['apple'],) * 3, 0.0, 0.0, (0.56, 0.12, 0.10), 0.0) for a, b in C['apples']]


def stall_things(t, plan):
    """The things of the question, as dicts for the town file (island coordinates: half is (along x, along y, up) of the box). `plan`: the stairs and walls (edges.plan_stairs_walls)."""
    f = portal_frame(t)
    _p, u, _n, z, _w = f
    S = spec.STALL
    ang = math.atan2(u[1], u[0])
    start = S['under'] - S['back']                                                # on the landing in front of the place, turned as it will stand
    # --- the mason's handcart
    half = spec.CART['half']
    high = z + half[2] + 0.01
    px, py, _ = at(f, start - half[0], S['cart_b'], z)                                # it is taken by its handle
    over, over_half = lintel_box(f)
    cart = dict(name='lintel block', verb='push', handle=(px, py, z + 1.0), item='', after='',
                text='THE MASON LAYS THE LAST STONE. THAT WILL HOLD.', boxes=[
        (0, 'A', 'block', at(f, start, S['cart_b'], high), half, ang, cart_look(half)),
        *thrown_boxes(f, start, ang, z, stall_treads(t, plan)),
        *fill_boxes(f, ang),
        *((0, 'B', 'stone', c, half, ang, pieces.close_look(name)) for (c, half), name in zip(seat_boxes(f), ('seat right', 'seat left'))),
        (1, 'AB', 'block', at(f, S['under'], S['cart_b'], high), half, ang, cart_look(half, home=True)),
        (1, 'B', 'stone', over, over_half, ang, lintel_look(over_half, at_night)),                                       # in the night the lintel stands
        *((1, 'B', 'stone', c, half, ang, seat_look(half, at_night)) for c, half in seat_boxes(f)),
    ])
    # --- the first plan: a crate of apples
    box = (0.27, 0.27, 0.27)
    ax, ay, _ = at(f, start - box[0], S['crate_b'], z)                             # as the cart, from the side of the square
    slats = spec.CRUSHED['half']
    apples = dict(name='apple crate', verb='push', handle=(ax, ay, z + 1.0), item='', after='',
                  text='THE CRATE STANDS UNDER THE LINTEL. THE MASON SHAKES HIS HEAD: IT WILL NOT HOLD.', boxes=[
        (0, 'AB', 'crate', at(f, start, S['crate_b'], z + 0.27), box, ang, crate_look(box)),
        (1, 'A', 'crate', at(f, S['under'], S['crate_b'], z + 0.27), box, ang, crate_look(box)),
        (1, 'B', 'slats', at(f, S['slats'], S['crate_b'], z + S['paved'] + slats[2]), slats, ang, slats_look())])
    return [cart, apples]
