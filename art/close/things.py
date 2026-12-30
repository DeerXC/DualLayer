"""things.py - the things that the story shows from close by (docs/DESIGN.md 6.14), by name. UNITS: metres; x to the right of the reader, y away, z up; the origin is the
middle of the thing's box in the town file, a thing on a wall looks to -y.

What is written on each is its text in data/text_ja.tsv in the words of the one who wrote it, and nothing that the text does not say."""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "animals"))
import form  # noqa: E402
import slide  # noqa: E402
from shapes import Piece, rings, rod, round_rect, sheet, slab, srgb, turned  # noqa: E402
from writing import Hand, ribbons, written  # noqa: E402

PAPER, OLD_PAPER, INK, PENCIL = srgb("bdb6a0"), srgb("b3a583"), srgb("1f2230"), srgb("35332f")
RED, BLUE, BRASS, STEEL = srgb("b23a2c"), srgb("3c5f8a"), srgb("c79a4e"), srgb("a9adaf")
TIN, TIN_DARK, CREAM, TIN_IN = srgb("a63f34"), srgb("8b332b"), srgb("e6d8b6"), srgb("9a968c")
GLAZE, GLAZE_IN = srgb("4f7394"), srgb("c9c4b5")

FATHER = Hand(size=.0230, pen=.0019, lean=.12, loose=.050, turn=4.0, swell=.45)
CLERK = Hand(size=.0205, pen=.0017, lean=.12, loose=.05, turn=3.5, swell=.30)
CHILD = Hand(size=.0235, pen=.0036, lean=0.0, loose=.075, turn=7.0, swell=.12, space=.92)
BRUSH = Hand(size=.0540, pen=.0058, lean=.02, loose=.02, turn=2.0, swell=.45)


def flat(_x, _y):
    return 0.0


def supper(eaten):
    """A place at the table: a bowl of soup on its plate, a spoon, a cup. Of the two on the cottage's table one is barely touched, the other `eaten` from, the spoon left in it."""
    p = Piece()
    p.add(turned(((.0, .002), (.070, .002), (.076, .0), (.080, .003), (.128, .0150), (.130, .0165), (.1285, .0180), (.080, .0070), (.074, .0055), (.0, .0055)), 48), GLAZE_IN)
    p.add(turned(((.1215, .0162), (.1245, .0171), (.1235, .0176), (.1205, .0167)), 48), BLUE)                    # a blue line round the plate
    p.add(turned(((.0, .006), (.034, .006), (.038, .0075), (.039, .012), (.062, .022), (.079, .040), (.0855, .058), (.0855, .0605), (.0840, .0615), (.0822, .0605)), 48), GLAZE)
    p.add(turned(((.0822, .0605), (.0805, .056), (.0745, .040), (.060, .026), (.0, .020)), 48), GLAZE_IN)
    high, wide = (.0330, .0665) if eaten else (.0458, .0755)
    p.add(turned(((wide + .0040, high + .0030), (wide, high + .0004), (.6 * wide, high), (.0, high)), 48), srgb("c9722f"))   # the soup, drawn up a little at the bowl
    for x, y, r, tone in ((.020, .018, .012, "dd9a48"), (-.030, .004, .010, "a9552a"), (.006, -.034, .009, "dd9a48"), (-.012, .038, .007, "6f8a3c"), (.044, -.014, .006, "6f8a3c"), (-.044, -.026, .007, "dd9a48")):
        p.add(turned(((r, -.0003), (.9 * r, .0009), (.5 * r, .0017), (.0, .0019)), 14, (.8 * x, .8 * y, high)), srgb(tone))    # what swims in it
    spoon = Piece()
    line = [(0, -.095, .0015), (0, -.06, .0022), (0, -.02, .0034), (0, .02, .0056), (0, .048, .0052)]
    spoon.add(rod(line, (.0034, .0030, .0024, .0022, .0030), 10), STEEL)
    t = np.linspace(0, 2 * np.pi, 25)[:-1]
    rows = [np.column_stack([r * .0195 * np.cos(t), .070 + r * .028 * np.sin(t), np.full(24, z)]) for r, z in ((.02, .0004), (.5, .0009), (.85, .0032), (1.0, .0062), (.97, .0067), (.8, .0044), (.45, .0022), (.02, .0017))]
    spoon.add(rings(rows), STEEL)
    if eaten:
        p.put(spoon, (.0462, -.0462, .0605), yaw=45, tilt=-21)
    else:
        p.put(spoon, (.175, -.005, 0), yaw=-6)
    p.put(cup(), (-.170, .060, 0), yaw=200)
    return p


def table_things():
    """What stands between the two places: a jug, a loaf with three cuts, the stick of the candle. The origin is the middle of the cloth."""
    p, glaze = Piece(), srgb("3f6a9c")
    jug = Piece()
    outside = ((.0, .003), (.044, .003), (.048, .0), (.052, .004), (.068, .030), (.080, .065), (.078, .100), (.066, .135), (.047, .168), (.040, .190), (.043, .215), (.054, .236), (.055, .2385), (.0525, .2395))
    inside = ((.0525, .2395), (.049, .236), (.037, .213), (.034, .190), (.0, .180))
    lip = [np.array([(x + .020 * max(0.0, z - .19) / .05 * np.exp(-(np.arctan2(y, -x) / .38) ** 2) * (-1), y, z) for x, y, z in part[0]]) for part in (turned(outside, 48), turned(inside, 48))]
    jug.add((lip[0], turned(outside, 48)[1]), glaze).add((lip[1], turned(inside, 48)[1]), GLAZE_IN)
    line = form.line_of([(.046, 0, .218, 1, 1), (.085, 0, .226, 1, 1), (.112, 0, .196, 1, 1), (.110, 0, .150, 1, 1), (.074, 0, .100, 1, 1)], 5)[:, :3]
    jug.add(rod(line, np.interp(np.linspace(0, 1, len(line)), (0, .5, 1), (.0085, .0068, .0085)), 12), glaze)
    p.put(jug, (-.55, .26, 0), yaw=-20)
    bread, crust, crumb = Piece(), srgb("b3702f"), srgb("d8b274")
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    x = np.sin(np.linspace(-.5 * np.pi, .5 * np.pi, 29))
    wide = .056 * np.maximum(1 - np.abs(x) ** 2.6, .0) ** .60 + .0006
    rows = [np.column_stack([np.full(32, .152 * a), w * np.cos(t), .034 * w / .056 + .038 * w / .056 * np.sin(t) * np.where(np.sin(t) < 0, .86, 1.0)]) for a, w in zip(x, wide)]
    bread.add(rings(rows, caps=(True, True)), crust, 70)
    for k in (-1, 0, 1):                                                                                          # a cut opens as the loaf rises: a leaf of crumb with an ear of crust beside it
        s = np.linspace(-1, 1, 13)
        cut_x, cut_y = .070 * k + .022 * s, .030 * s
        half = .0092 * np.sqrt(np.maximum(1 - s ** 2, 0)) + .0004
        w = np.interp(cut_x / .152, x, wide)
        up = .034 * w / .056 + .038 * w / .056 * np.sqrt(np.maximum(1 - (cut_y / w) ** 2, 0))
        bread.add(rings([np.array([(a - h, b, z - .004), (a - .5 * h, b, z + .0022), (a + .5 * h, b, z + .0022), (a + h, b, z - .004)]) for a, b, z, h in zip(cut_x, cut_y, up, half)], closed=False), crumb, 70)
    p.put(bread, (-.36, .11, 0), yaw=17)                                                                         # clear of the spoon of the place that was not touched
    p.add(turned(((.0, .002), (.056, .002), (.060, .0), (.064, .003), (.064, .0085), (.061, .0100), (.056, .0085), (.030, .0075), (.019, .012), (.0165, .022), (.020, .032), (.017, .042), (.0175, .050), (.030, .054), (.031, .0565), (.029, .058), (.015, .0565)), 40, (.2, 0, 0)), srgb("9a7a3c"))
    p.add(turned(((.0142, .050), (.0142, .150), (.0150, .160), (.0140, .166), (.0110, .167), (.0090, .163), (.0, .162)), 28, (.2, 0, 0)), srgb("c9c0a4"))
    for a, low in ((.6, .118), (2.9, .135), (4.4, .098)):                                                          # wax that ran down
        q = np.array([.2 + .0140 * np.cos(a), .0140 * np.sin(a)])
        p.add(rod([(*q, .162), (*q, .5 * (low + .162)), (*q, low), (*q, low - .005)], (.0022, .0026, .0036, .0012), 8), srgb("c9c0a4"))
    return p


def cup():
    p = Piece()
    p.add(turned(((.0, .003), (.027, .003), (.029, .0), (.0315, .003), (.0345, .020), (.0365, .055), (.0378, .088), (.0374, .0898), (.0362, .0898), (.0355, .088)), 40), GLAZE)
    p.add(turned(((.0355, .088), (.0342, .055), (.0322, .022), (.026, .008), (.0, .007)), 40), GLAZE_IN)
    p.add(turned(((.0345, .060), (.0338, .0597), (.0, .0597)), 40), srgb("7d4a2a"))                              # tea
    p.add(rod(form.line_of([(.0362, 0, .072, 1, 1), (.0500, 0, .0745, 1, 1), (.0610, 0, .062, 1, 1), (.0605, 0, .044, 1, 1), (.0520, 0, .030, 1, 1), (.0337, 0, .025, 1, 1)], 6)[:, :3], .0046, 12), GLAZE)
    return p


def pencil(long=.150):
    """Six sides of paint, the cut wood, the lead; its middle at the origin, along x."""
    p = Piece()
    t = np.arange(6) * np.pi / 3

    def ring(x, r):
        return np.column_stack([np.full(6, x), r * np.cos(t), r * np.sin(t)])
    p.add(rings([ring(-.5 * long, .0035), ring(.5 * long - .022, .0038)], caps=(True, False)), srgb("c8742c"), crease=20)
    p.add(rings([ring(.5 * long - .022, .0038), ring(.5 * long - .006, .0012)]), srgb("d9b27c"))
    p.add(rings([ring(.5 * long - .006, .0012), ring(.5 * long, .0002)]), INK)
    p.add(rings([ring(-.5 * long - .001, .0036), ring(-.5 * long + .010, .0040)], caps=(True, True)), BRASS)
    return p


def note():
    """Teru's: three rows down a sheet out of the log, folded once and opened again."""
    def on(x, y):
        return -.0030 + .0052 * abs(y / .105) ** 1.6 + .0035 * max(0.0, x / .075) ** 3 * max(0.0, y / .105) ** 2
    p = Piece()
    p.add(sheet(.150, .210, on, 16, 24), PAPER)
    p.add(ribbons([(np.linspace((x, -.092), (x, .092), 20), np.full(20, .00025)) for x in np.arange(-.0625, .07, .025)], on, .0006), srgb("cfc8ba"))
    p.add(ribbons(written(["ソラへ", "うちに", "いなさい。"], FATHER, (.0605, .086), down=True, gap=1.325, seed=4), on), PENCIL)
    p.add(ribbons(written(["父"], FATHER, (-.0395, -.030), down=True, seed=9), on), PENCIL)
    p.put(pencil(), (.036, -.074, .0062), yaw=32)
    return p


def tin_body(p, long, deep, high):
    low = -.5 * high
    corner, wall = .026, .0025

    def ring(inside, z):
        o = round_rect(long - 2 * inside, deep - 2 * inside, corner - min(inside, .02), 7)
        return np.column_stack([o, np.full(len(o), z)])
    top = low + high - .022
    p.add(rings([ring(.004, low), ring(.001, low + .002), ring(0, low + .005), ring(0, low + .030)], caps=(True, False)), TIN)
    p.add(rings([ring(-.0004, low + .030), ring(-.0004, low + .058)]), CREAM)
    for z in (.034, .054):
        p.add(rings([ring(-.0007, low + z), ring(-.0007, low + z + .002)]), BRASS)
    p.add(rings([ring(0, low + .058), ring(0, top - .003)]), TIN)
    p.add(rings([ring(0, top - .003), ring(-.0018, top - .0015), ring(-.0018, top + .0005), ring(0, top + .0018), ring(wall, top + .0015), ring(wall, top - .002)]), BRASS, crease=70)
    p.add(rings([ring(wall, top - .002), ring(wall, low + .008), ring(wall + .004, low + .005)], caps=(False, True)), TIN_IN)


def tin_lid(long, deep):
    """The lid, its top at z 0: a rim that is rolled, a step, a pressed line, and the slip of paper with a child's words."""
    p = Piece()

    def ring(inside, z, corner=.028):
        o = round_rect(long + .008 - 2 * inside, deep + .008 - 2 * inside, max(corner - inside, .004), 7)
        return np.column_stack([o, np.full(len(o), z)])
    p.add(rings([ring(.0012, -.0285), ring(-.0006, -.0285), ring(-.0014, -.0270), ring(-.0006, -.0252), ring(0, -.0250)]), BRASS, crease=70)
    p.add(rings([ring(0, -.0250), ring(0, -.0050), ring(.0015, -.0018), ring(.0045, 0), ring(.0150, 0), ring(.0170, .0016), ring(.0190, .0016)], caps=(False, False)), TIN)
    p.add(rings([ring(.0190, .0016), ring(.0235, .0016)]), CREAM)
    p.add(rings([ring(.0235, .0016), ring(.0255, .0016), ring(.0275, .0004), ring(.0500, .0004)], caps=(False, True)), TIN)
    p.add(_inward(rings([ring(.0012, -.0285), ring(.0012, -.0060), ring(.0060, -.0030)], caps=(False, True))), TIN_IN)

    def slip(x, y):
        return .0012 + .0022 * (abs(x) / .096) ** 4 * (1 if x > 0 else .4)
    p.add(sheet(.192, .046, slip, 20, 4), PAPER)
    p.add(ribbons(written(["おねえちゃんへ"], CHILD, (-.0775, .0125), seed=12), slip), BLUE)
    for x, turn in ((-.092, 12), (.092, -9)):                                                                     # two strips of tape
        tape = Piece().add(slab(.024, .014, 0, .0004, .001, .0001), srgb("d8cfa4"))
        p.put(tape, (x, 0, slip(x, 0) + .0002), yaw=80 + turn)
    return p


def _inward(mesh):
    V, F = mesh
    return V, F[:, [0, 2, 1]]


def camera():
    """Their mother's instant camera: a cream body with round edges, a dark face, the lens in its rings, the finder, the flash, a red button and a strap."""
    p, case = Piece(), srgb("2b2b30")
    p.add(slab(.122, .084, 0, .078, .010, .006), CREAM)
    p.add(slab(.108, .064, .078, .104, .012, .007), case)
    front = Piece()                                                                                                 # made lying, z toward the one who is taken
    front.add(slab(.112, .050, 0, .005, .008, .002), case)
    front.add(turned(((.030, .004), (.030, .016), (.0285, .0185), (.0255, .0185), (.0245, .0165)), 36), srgb("3b3b41"))
    front.add(turned(((.0245, .0165), (.0225, .0165), (.0215, .024), (.0195, .0252), (.0170, .0240)), 36), STEEL)
    front.add(turned(((.0170, .0240), (.0160, .0200), (.0, .0215)), 30), srgb("2f4a63"))
    front.add(turned(((.0040, .0226), (.0, .0232)), 12, (-.006, .006, 0)), srgb("dfeaf0"))
    front.add(slab(.026, .015, .004, .0070, .003, .001, (.036, .036)), srgb("dfe3e2"))
    front.add(slab(.018, .012, .004, .0070, .003, .001, (-.036, .036)), srgb("39505f"))
    p.put(front, (0, -.042, .046), tilt=90)
    p.add(turned(((.0075, .100), (.0075, .108), (.0062, .110), (.0, .1105)), 18, (.038, -.012, 0)), RED)
    p.add(slab(.090, .004, .012, .020, .001, .001, (0, -.0435)), srgb("55524c"))                                     # where the photo comes out
    return p


def photo(picture):
    """An instant photo, face up: white paper, wider under the picture. `picture`: bands of (from, to, colour) up the picture, of its side."""
    p = Piece().add(slab(.088, .107, 0, .0012, .002, .0004), srgb("efece2"))
    for low, high, colour in picture:
        p.add(rings([np.column_stack([o := np.array([(-.038, .010 + .076 * (low - .5)), (.038, .010 + .076 * (low - .5)), (.038, .010 + .076 * (high - .5)), (-.038, .010 + .076 * (high - .5))]), np.full(4, .0014)]),
                     np.column_stack([o * .999, np.full(4, .00141)])], caps=(False, True)), srgb(colour))
    return p


def first_photo():
    """The harbour at noon with the ferry: sky, clouds, the sea, the boat and its wake."""
    p = photo(((0.0, .52, "2f6f9e"), (.52, 1.0, "9ccbe2")))

    def blot(points, colour, up=.0016):
        q = np.array(points) * .076 + (0, .010)
        ring = [np.column_stack([q, np.full(len(q), up)]), np.column_stack([q.mean(axis=0) + .5 * (q - q.mean(axis=0)), np.full(len(q), up + .00002)])]
        p.add(rings(ring, caps=(False, True)), srgb(colour))
    for x, y, r in ((-.30, .20, .10), (-.18, .24, .13), (-.05, .19, .09), (.30, .33, .08), (.40, .30, .06)):
        t = np.linspace(0, 2 * np.pi, 17)[:-1]
        blot([(x + r * np.cos(a), y + .62 * r * np.sin(a)) for a in t], "f4f4ee")
    blot([(-.5, .02), (.5, .02), (.5, .075), (.32, .10), (.10, .055), (-.2, .085), (-.5, .05)], "6f9486", .0017)       # the far shore
    blot([(-.17, -.10), (.13, -.10), (.19, -.02), (-.20, -.02)], "f2efe6", .0018)
    blot([(-.10, -.02), (.09, -.02), (.09, .035), (-.10, .035)], "f2efe6", .0018)
    blot([(-.17, -.10), (.13, -.10), (.142, -.075), (-.177, -.075)], "a63f34", .0019)
    blot([(-.02, .035), (.03, .035), (.03, .085), (-.02, .085)], "3c5f8a", .0019)
    for x, y, w in ((-.36, -.12, .13), (-.30, -.18, .10), (.30, -.22, .12), (-.05, -.32, .15), (.18, -.38, .09)):
        blot([(x - w, y), (x, y - .012), (x + w, y), (x, y + .012)], "cfe4ea", .0018)
    return p


def tin(is_open):
    long, deep, high = .34, .25, .12                      # KEEP IN SYNC: tools/map/island/spec.py TIN_BOX size
    p = Piece()
    tin_body(p, long, deep, high)
    lid = tin_lid(long, deep)
    if not is_open:
        return p.put(lid, (0, 0, .5 * high - .0005))
    foot = -.5 * high
    p.put(lid, (.5 * long + .20, .045 - .012, foot + .128), tilt=72)
    p.put(camera(), (.080, .020, foot + .007))
    for k, picture in enumerate(((((0, .4, "6b6558"), (.4, 1, "a89f8a"))), ((0, .5, "9b6a4c"), (.5, 1, "d8b48c")), ((0, .45, "5c7064"), (.45, 1, "9fb3a4")))):
        p.put(photo(picture), (-.085 + .008 * k, -.020 + .012 * k, foot + .008 + .0022 * k), yaw=(7, -12, 17)[k])
    return p


def log_paper(clear):
    """A form of the harbour's radio room, filled in by the clerk on duty; the noise he drew as the needle did, the warning he wrote out."""
    def on(x, y):
        return .0004 + .0050 * max(0.0, (y + .06) / .27) ** 3 * (.5 + x / .30) + .0030 * max(0.0, -(x + .06) / .09) ** 2 * max(0.0, -y / .21)
    p = Piece()
    p.add(sheet(.300, .420, on, 18, 24), OLD_PAPER)
    rule = srgb("7d7055")
    rows = [.115 - .058 * k for k in range(6)]
    p.add(ribbons([(np.linspace((-.125, y), (.125, y), 14), np.full(14, .0006)) for y in rows + [.115 + .0]] + [(np.linspace((-.055, .115), (-.055, rows[-1]), 14), np.full(14, .0006))], on, .0007), rule)
    p.add(ribbons(written(["記録用紙"], Hand(size=.030, pen=.0030, lean=0.0, loose=.012, turn=.8, swell=.15, space=1.25), (-.072, .182), seed=3), on), INK)
    p.add(ribbons(written(["港務所"], Hand(size=.0165, pen=.0014, loose=.02, turn=1.0), (.073, .138), seed=5), on), INK)
    if not clear:
        rng = np.random.default_rng(6)
        for k, hour in enumerate(("17:30", "18:00", "19:00")):
            top = rows[k] - .014
            p.add(ribbons(written([hour], CLERK, (-.120, top), seed=20 + k), on), INK)
            p.add(ribbons(written(["雑音"], CLERK, (-.046, top), seed=30 + k), on), INK)
            x = np.linspace(.004, .118, 40)
            y = top - .010 + np.cumsum(rng.uniform(-1, 1, 40)) * .0008 + rng.uniform(-1, 1, 40) * .0070 * np.interp(x, (.004, .03, .08, .118), (.3, 1.0, .8, .25))
            p.add(ribbons([(np.stack([x, y], axis=1), np.full(40, .0009))], on), PENCIL)
        return p
    small = Hand(size=.0154, pen=.0018, lean=.06, loose=.03, turn=2.0, swell=.30)
    p.add(ribbons(written(["17:30"], CLERK, (-.120, rows[0] - .014), seed=20), on), INK)
    for k, words in enumerate(("本土より暴風警報", "上陸は深夜ごろ", "漁船はすべて呼び戻した", "祭りは九時まで")):
        p.add(ribbons(written([words], small, (-.046, rows[k] - .018), seed=40 + k), on), INK)
    p.add(ribbons([(np.array([(-.047, rows[0] - .040), (.02, rows[0] - .0408), (.070, rows[0] - .0395)]), np.full(3, .0012))], on), RED)
    return p


def upright(p):
    """A thing that was made lying, on a wall: what looked up looks to -y."""
    return Piece().put(p, tilt=90)


def notice():
    """The paper at the harbour office, written in haste with a brush; one corner has come loose."""
    w, h = .34, .46

    def on(x, y):
        return .0010 + .030 * max(0.0, (x / (.5 * w) + y / (-.5 * h) - 1.45)) ** 2
    p = Piece()
    p.add(sheet(w, h, on, 14, 18), OLD_PAPER)
    p.add(ribbons(written(["暴風警報"], BRUSH, (.140, .205), down=True, seed=2), on), RED)
    p.add(ribbons(written(["港を閉める", "船は出さぬこと"], Hand(size=.0420, pen=.0062, lean=.02, loose=.025, turn=2.0, swell=.45, space=1.0), (.056, .175), down=True, gap=1.45, seed=8), on), INK)
    p.add(ribbons(written(["港務所"], Hand(size=.020, pen=.0026, loose=.02, turn=1.5, swell=.4), (-.112, -.100), down=True, seed=9), on), INK)
    seal = [(np.array([(x0, y0), (x1, y1)]) + (-.122, -.190), np.full(2, .0014)) for x0, y0, x1, y1 in ((-.014, -.014, .014, -.014), (.014, -.014, .014, .014), (.014, .014, -.014, .014), (-.014, .014, -.014, -.014), (-.006, -.014, -.006, .014), (.005, -.014, .005, .014))]
    p.add(ribbons(seal, on, .0008), RED)
    for x, y in ((-.150, .212), (.150, .212), (-.150, -.212)):
        p.add(turned(((.0055, .001), (.0055, .0030), (.0035, .0048), (.0, .0052)), 14, (x, y, on(x, y))), BRASS)
    return upright(p)


def plaque():
    """The tablet on the pier of the arch: a moulded frame of stone, the words cut in the slab, the mason's square with a cross under them."""
    p, stone, slab_stone, cut = Piece(), srgb("7a766b"), srgb("98917f"), srgb("3a362e")

    def ring(inside, z):
        o = round_rect(.54 - 2 * inside, .36 - 2 * inside, max(.012 - .5 * inside, .002), 4)
        return np.column_stack([o, np.full(len(o), z)])
    p.add(rings([ring(0, -.020), ring(0, .012), ring(.004, .019), ring(.010, .022), ring(.022, .022), ring(.029, .018), ring(.034, .011)]), stone, crease=35)
    p.add(rings([ring(.034, .011), ring(.040, .011), ring(.044, .015), ring(.060, .015)], caps=(False, True)), slab_stone, crease=35)

    def on(_x, _y):
        return .0152
    chisel = Hand(size=.056, pen=.0046, lean=0.0, loose=.004, turn=.3, swell=.65, space=1.08)
    small = Hand(size=.0360, pen=.0036, lean=0.0, loose=.004, turn=.3, swell=.65, space=1.06)
    lines = written(["市場の広間"], chisel, (-.150, .118), seed=2) + written(["まぐさ石は"], small, (-.150, .036), seed=3) + written(["石の柱に載る"], small, (-.150, -.020), seed=4)
    mark = [(np.array([(x0, y0), (x1, y1)]) * .020 + (.168, -.092), np.full(2, .0022)) for x0, y0, x1, y1 in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1), (0, -1, 0, 1), (-1, 0, 1, 0))]
    p.add(ribbons([(q + (.0011, -.0012), w) for q, w in lines + mark], on, .0002), srgb("b9b29f"))                   # the lit lower lip of the cut
    p.add(ribbons(lines + mark, on, .0005), cut)
    return upright(p)


def envelope(front=True, seed=1):
    """A letter in its envelope: a red edge, a stamp and the name. The back shows its flap."""
    p = Piece().add(slab(.165, .115, -.0016, .0016, .003, .0010), PAPER)

    def on(_x, _y):
        return .0017
    if not front:
        flap = [(np.array([(-.080, .055), (0, -.006), (.080, .055)]), np.full(3, .0005))]
        p.add(ribbons(flap, on, .0002), srgb("a79f8c"))
        return p
    for x in np.arange(-.072, .08, .018):                                                                          # stripes of red and blue on its edge
        for y in (-.0545, .0545):
            p.add(ribbons([(np.array([(x - .003, y), (x + .003, y)]), np.full(2, .0016))], on, .0001), RED if round(x / .018) % 2 else BLUE)
    p.add(slab(.024, .030, .0012, .0021, .001, .0002, (.062, .032)), srgb("e9e3d2"))
    p.add(slab(.019, .025, .0012, .0023, .001, .0002, (.062, .032)), srgb("6f93ad"))
    p.add(ribbons([(np.array([(.055, .026), (.060, .037), (.064, .029), (.069, .036)]), np.full(4, .0008))], on, .0010), PAPER)
    p.add(ribbons(written(["ナギへ"], Hand(size=.0330, pen=.0034, lean=.02, loose=.03, turn=2.5, swell=.25, space=.86), (-.046, .016), seed=seed), on), INK)
    return p


def suzu_bag():
    """Her bag of cloth, stood open: the cloth sags between its corners, a hem goes round the mouth, the strap has fallen over the front; letters in it."""
    wide, deep, high = .34, .17, .20                      # along y, along x, up. KEEP IN SYNC: tools/map/island/spec.py SUZU_BAG size
    canvas, dark, inside = srgb("7f94a0"), srgb("5f7481"), srgb("3d4a52")
    p = Piece()
    t = np.linspace(0, 2 * np.pi, 49)[:-1]

    def ring(share, z, sag=0.0, fold=0.0):
        x, y = np.cos(t), np.sin(t)
        k = (np.abs(x) ** 3.2 + np.abs(y) ** 3.2) ** (-1 / 3.2)
        ripple = 1 + fold * np.sin(7 * t + 2.2) * (.4 + .6 * np.abs(np.cos(t)))
        return np.column_stack([.5 * deep * share * k * x * ripple, .5 * wide * share * k * y * (1 + .4 * (ripple - 1)), z - sag * (1 - np.abs(k * y) ** 2)])
    p.add(rings([ring(.86, 0), ring(.95, .003), ring(1.0, .014), ring(1.03, .05, 0, .02), ring(1.01, .095, .002, .035), ring(.97, .14, .008, .05), ring(.95, .178, .018, .05)], caps=(True, False)), canvas)
    p.add(rings([ring(.95, .178, .018, .05), ring(.965, .180, .018, .05), ring(.965, .200, .022, .05), ring(.945, .203, .022, .05), ring(.915, .200, .022, .05)]), dark)
    p.add(rings([ring(.915, .200, .022, .05), ring(.90, .15, .010, .04), ring(.88, .075)], caps=(False, True)), inside)
    stitch = ring(.968, .183, .018, .05)
    for a in range(0, 48, 1):
        b = stitch[(a + 1) % 48]
        p.add(rod([stitch[a] * .75 + b * .25, stitch[a] * .25 + b * .75], .0007, 4), srgb("b9c4c6"))
    x0 = .5 * deep
    line = [(x0 - .004, .122, .188), (x0 + .012, .125, .160), (x0 + .020, .128, .100), (x0 + .040, .138, .030), (x0 + .075, .140, .008), (.205, .134, .006), (.243, .115, .0062), (.250, .060, .0062), (.252, .0, .0062), (.250, -.060, .0062), (.243, -.112, .0062), (.205, -.134, .006),
            (x0 + .070, -.142, .008), (x0 + .036, -.138, .030), (x0 + .018, -.130, .100), (x0 + .012, -.125, .160), (x0 - .004, -.122, .188)]
    q = form.line_of([(*a, 1, 1) for a in line], 5)[:, :3]
    way = np.gradient(q, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    across = np.cross(way, np.where(np.abs(way[:, 2:3]) > .6, (1.0, 0, 0), (0, 0, 1.0)))
    across /= np.linalg.norm(across, axis=1, keepdims=True)
    for k in range(1, len(across)):
        if across[k] @ across[k - 1] < 0:
            across[k] = -across[k]
    thick = np.cross(across, way)
    p.add(rings([np.array([a + .009 * s + .0030 * u, a + .0115 * s, a + .009 * s - .0030 * u, a - .009 * s - .0030 * u, a - .0115 * s, a - .009 * s + .0030 * u]) for a, s, u in zip(q, across, thick)], caps=(True, True)), dark)
    for side in (-1, 1):
        ringed = [(x0 + .004, side * .124 + .013 * np.cos(a), .172 + .013 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 17)]
        p.add(rod(ringed, .0019, 8), BRASS)
    for k, (u, v, w, lean) in enumerate(((-.046, .020, .150, 3), (-.032, .000, .143, -3), (-.018, .015, .148, 1), (-.002, -.010, .138, -6), (.016, .040, .132, 9))):
        p.put(_standing(envelope(True, seed=k + 5), lean), (u, v, w))
    return p


def _standing(p, lean):
    """A letter that stands in the bag on its long side, its face to +x, `lean` degrees off."""
    return Piece().put(Piece().put(Piece().put(p, yaw=lean), tilt=78), yaw=90)


def clothes():
    """What she changed out of, folded: a skirt, a blouse with a wide collar, the ribbon; +x is toward the one who looks."""
    p, navy, white = Piece(), srgb("35425f"), srgb("c4c1b6")

    def fold(z, high, long, wide, colour, turn=0.0, layers=3):
        q = Piece()
        for k in range(layers):
            low = z + high * k / layers
            q.add(slab(long - .006 * (k % 2), wide - .008 * ((k + 1) % 2), low, low + high / layers + .001, .022, .49 * high / layers, (.002 * (k % 2), 0), 6, 4), colour)
        p.put(q, yaw=turn)
    fold(0, .066, .30, .35, navy, 1.5, 4)
    for k in range(7):                                                                                              # the pleats on the skirt's top
        p.add(rod([(-.135, -.140 + .046 * k, .0675), (.0, -.138 + .046 * k, .0683), (.135, -.140 + .046 * k, .0675)], .0024, 6), srgb("2a354e"))
    fold(.067, .050, .27, .31, white, -2.0, 3)
    top = .1185
    for s in (-1, 1):                                                                                               # the collar, two leaves
        o = np.array([(-.118, .034 * s), (-.055, .031 * s), (.042, .003 * s), (.020, .062 * s), (-.030, .122 * s), (-.118, .134 * s)])[::s]
        rows = [np.column_stack([o.mean(axis=0) + f * (o - o.mean(axis=0)), np.full(6, z)]) for f, z in ((1.0, top - .001), (1.0, top + .0016), (.97, top + .0028))]
        p.add(rings(rows, caps=(False, True)), navy, crease=30)
        f = o.mean(axis=0) + .84 * (o - o.mean(axis=0))
        p.add(ribbons([(np.vstack([f, f[:1]]), np.full(7, .0011))], lambda _x, _y: top + .0029, .0002), white)
    bow = [("body", form.tube([(.045, .0, top + .010, .010, .009), (.045, .024 * s, top + .013, .013, .009), (.047, .050 * s, top + .014, .021, .010), (.047, .068 * s, top + .012, .016, .007)], (1, 0, 0)), .008, False) for s in (-1, 1)]
    bow += [("body", form.ball((.045, 0, top + .013), (.013, .012, .011)), .004, False)]
    v, _n, f, _t = form.Skin(bow, .0030).mesh(700)
    p.add((v, f), RED, 80)
    for s in (-1, 1):
        tail = form.line_of([(.050, .008 * s, top + .010, 1, 1), (.075, .018 * s, top + .006, 1, 1), (.100, .034 * s, top + .0052, 1, 1), (.122, .040 * s, top + .0045, 1, 1)], 4)[:, :3]
        w = np.linspace(.007, .013, len(tail))
        rows = [np.array([a + (0, k, 0), a + (0, k, .0014), a + (0, -k, .0014), a + (0, -k, 0)]) for a, k in zip(tail, w)]
        p.add(rings(rows, caps=(True, True)), RED, 30)
    return p


def shoes():
    """Her brown loafers side by side, the toes to +x; the soles on z 0."""
    p, leather, sole = Piece(), srgb("6d4630"), srgb("2f2520")
    for s, turn in ((-1, 5), (1, -3)):
        one = Piece()
        upper = [("body", form.tube([(-.088, 0, .040, .027, .034), (-.040, 0, .036, .030, .031), (.020, .002 * s, .031, .036, .025), (.070, .003 * s, .026, .037, .019), (.100, .002 * s, .023, .026, .014)], (0, 1, 0)), 0.0, False),
                 (None, form.tube([(-.078, 0, .085, .021, .046), (-.030, 0, .082, .023, .046), (.010, 0, .082, .016, .038)], (0, 1, 0)), .006, True),
                 (None, form.ball((0, 0, -.092), (.4, .4, .1)), .002, True)]
        v, _n, f, _t = form.Skin(upper, .0032).mesh(1500)
        one.add((v, f), leather, 80)
        o = np.array([(-.110, .010), (-.100, .023), (-.060, .027), (0, .031), (.055, .037), (.098, .028), (.114, .008)])
        o = np.vstack([o[::-1] * (1, -1), o])[::-1]
        rows = [np.column_stack([o * k, np.full(len(o), z)]) for k, z in ((.98, 0), (1.0, .002), (1.0, .009), (.985, .011))]
        if (np.roll(o, -1, 0)[:, 1] * o[:, 0] - np.roll(o, -1, 0)[:, 0] * o[:, 1]).sum() < 0:
            rows = [r[::-1] for r in rows]
        one.add(rings(rows, caps=(True, True)), sole, 30)
        one.add(slab(.104, .040, .034, .0395, .019, .002, (-.042, 0)), srgb('7f6248'))                                  # the inner sole, seen in its mouth
        one.add(rod([(.030, -.036, .030), (.034, -.022, .049), (.036, 0, .0555), (.034, .022, .049), (.030, .036, .030)], .0042, 8), srgb("573625"))
        p.put(one, (0, .050 * s, 0), yaw=turn)
    return p


# in the order of the file; the town file knows a piece by its place here (tools/map/island/parts/looks.py PIECES), so a new one goes to the end
MAKE = {"note": note, "supper": lambda: supper(False), "supper eaten": lambda: supper(True), "tin shut": lambda: tin(False), "tin open": lambda: tin(True), "first photo": first_photo, "log noise": lambda: log_paper(False), "log clear": lambda: log_paper(True),
        "notice": notice, "plaque": plaque, "suzu bag": suzu_bag, "letter": envelope, "clothes": clothes, "shoes": shoes, "table things": table_things,
        "slide square": lambda: slide.fallen()[0], "slide lane": lambda: slide.fallen()[1], "cart stone 1": lambda: slide.dressed(0), "cart stone 2": lambda: slide.dressed(1),
        "cart stone 3": lambda: slide.dressed(2), "cart stone last": lambda: slide.dressed(3), "cart wheel": slide.cart_wheel, "apple crate": slide.apple_crate,
        "thrown stone 1": lambda: slide.dressed(0, True), "thrown stone 2": lambda: slide.dressed(1, True), "thrown stone 3": lambda: slide.dressed(2, True), "prop stub": slide.prop_stub,
        "seat right": lambda: slide.seat(0), "seat left": lambda: slide.seat(1), "cart rope": slide.cart_rope}
