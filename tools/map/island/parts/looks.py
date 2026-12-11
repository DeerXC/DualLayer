"""The looks of the things that change: what a box of a thing is drawn as, so that a crate is seen as a crate and a paper as a paper (docs/DESIGN.md 10.7).

A box of a thing (island/parts/q1.py things(): state, moment, material, centre, half, yaw, look) is what the game holds it to: what is solid, where E reaches, what moves. Its
look is only what is drawn in its place, as the render mesh of a game is apart from its collision shape: a few parts, each a cube, a sphere or a cylinder (the shapes the game
already draws, src/scene/SceneData.h), placed in the frame of the box. A box with no look is drawn as itself. A solid box keeps its look inside it, so that what is seen is
what stops the body; a mark or a paper is never solid, and its look may be larger than its box.

A part here is (shape, (u, v, w), (su, sv, sw), yaw, tilt, colour, glow) in the axes of the plan: u along the box's own x, v along its y (north), w up, from the centre of the box;
yaw turns the part round w, tilt round its own u. in_game() turns them into the game's axes (x, up, z) for the town file (tools/map/dlt.py, version 10).
"""
from .blocks import tone
from .houses import LIT_WINDOW
from ..mesh import P

CUBE, SPHERE, CYLINDER = 0, 1, 2      # src/scene/SceneData.h ShapeKind (a cylinder stands along w: its size is (across, across, height))

WOOD = (0.58, 0.42, 0.27)
PAPER = (0.90, 0.86, 0.74)
INK = (0.16, 0.14, 0.16)


def crate(h):
    """The crate of the first question: a shipping crate of planks, its twelve edges battened in darker wood and a brace across the two faces that turn to the quay. The
    whole look lies inside the box (it is solid and pushed)."""
    hu, hv, hw = h
    t = 0.07                                                            # half the thickness of a batten
    out = [(CUBE, (0.0, 0.0, 0.0), (2 * hu - 0.06, 2 * hv - 0.06, 2 * hw - 0.06), 0.0, 0.0, WOOD, 0.0)]
    dark = tone(WOOD, 0.62)
    for su in (-1, 1):                                                  # the four upright edges
        for sv in (-1, 1):
            out.append((CUBE, (su * (hu - t), sv * (hv - t), 0.0), (2 * t, 2 * t, 2 * hw), 0.0, 0.0, dark, 0.0))
    for sw in (-1, 1):                                                  # the edges of the top and the foot
        for s in (-1, 1):
            out.append((CUBE, (0.0, s * (hv - t), sw * (hw - t)), (2 * hu - 4 * t, 2 * t, 2 * t), 0.0, 0.0, dark, 0.0))
            out.append((CUBE, (s * (hu - t), 0.0, sw * (hw - t)), (2 * t, 2 * hv - 4 * t, 2 * t), 0.0, 0.0, dark, 0.0))
    brace = ((2 * hv - 4 * t) ** 2 + (2 * hw - 4 * t) ** 2) ** 0.5
    for su in (-1, 1):                                                  # a brace from corner to corner on the faces of +u and -u (a turn round u: the tilt)
        out.append((CUBE, (su * (hu - t), 0.0, 0.0), (2 * t * 0.9, brace, 2 * t), 0.0, 0.785, dark, 0.0))
    return out


def crew_list(h):
    """The crew list on the desk of the office: three sheets a little askew, the top one written in lines of ink, tied with a red string; an ink pot and a pen beside."""
    hu, hv, hw = h
    base = -hw
    out = []
    for k, (du, dv, yaw) in enumerate(((0.01, -0.01, 0.06), (-0.01, 0.01, -0.04), (0.0, 0.0, 0.0))):
        out.append((CUBE, (du, dv, base + 0.004 + 0.006 * k), (2 * hu * 0.84, 2 * hv * 0.84, 0.005), yaw, 0.0, tone(PAPER, 0.92 + 0.04 * k), 0.0))
    top = base + 0.004 + 0.006 * 2 + 0.003
    for k in range(6):                                                  # the names, line under line
        length = 2 * hu * (0.62 if k < 5 else 0.30)
        out.append((CUBE, (-0.5 * (2 * hu * 0.62 - length), hv * 0.62 - 0.045 * k - 0.02, top), (length, 0.012, 0.002), 0.0, 0.0, INK, 0.0))
    out.append((CUBE, (hu * 0.30, 0.0, top), (0.02, 2 * hv * 0.88, 0.006), 0.0, 0.0, (0.66, 0.16, 0.14), 0.0))    # the string
    out.append((CYLINDER, (hu * 1.25, hv * 0.55, base + 0.035), (0.06, 0.06, 0.07), 0.0, 0.0, INK, 0.0))           # the ink pot
    out.append((CUBE, (hu * 1.15, -hv * 0.2, base + 0.01), (0.012, 0.20, 0.008), 0.5, 0.0, (0.86, 0.82, 0.70), 0.0))  # the pen
    return out


def carving(h):
    """The last bollard of the pier, a squat post of tarred wood with an iron cap, and on the face that turns to the land the girl's words cut into it: pale strokes of fresh
    wood in two lines. The box is the mark under the bollard; the post stands on the deck over it."""
    deck = 0.05                                                         # the centre of the box lies 0.05 m under the top of the deck (q1.py things())
    post = (0.16, 0.16, 0.14)
    out = [(CYLINDER, (0.0, 0.0, deck + 0.30), (0.36, 0.36, 0.60), 0.0, 0.0, post, 0.0),
           (CYLINDER, (0.0, 0.0, deck + 0.62), (0.44, 0.44, 0.06), 0.0, 0.0, tone(P['dark'], 1.2), 0.0)]
    cut = (0.88, 0.76, 0.54)
    strokes = [(-0.09, 0.44, 0.022, 0.07), (-0.05, 0.44, 0.05, 0.016), (0.0, 0.44, 0.022, 0.07), (0.05, 0.44, 0.022, 0.07), (0.09, 0.45, 0.04, 0.016),
               (-0.07, 0.30, 0.05, 0.016), (-0.02, 0.30, 0.022, 0.06), (0.03, 0.30, 0.04, 0.016), (0.07, 0.30, 0.022, 0.06)]
    for du, w, su, sw in strokes:                                      # on the face of +v (north: the land), just proud of the round
        out.append((CUBE, (du, 0.185, deck + w), (su, 0.012, sw), 0.0, 0.0, cut, 0.0))
    return out


# ---------------------------------------------------------------------------------------------------- drawings in cells (chalk, letters, a mason's mark)

def cells(rows, cell, colour, glow=0.0, plane='wall', depth=0.006, at=0.0, centre=(0.0, 0.0)):
    """The '#' of `rows` (top row first) as parts: each run of a row is a strip, and a strip repeated in the rows under it grows into one rectangle (a ladder's rail is one part,
    not ten). plane 'wall': the drawing stands in the plane of u and w, `at` out along v; 'top': it lies in the plane of u and v, `at` up along w, its top row toward +v."""
    H, W = len(rows), max(len(r) for r in rows)
    runs = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            if row[c] == '#':
                c0 = c
                while c < len(row) and row[c] == '#':
                    c += 1
                runs.append((r, c0, c - 1))
            else:
                c += 1
    rects, open_ = [], {}
    for r in range(H + 1):
        here = {(c0, c1) for rr, c0, c1 in runs if rr == r}
        for key in list(open_):
            if key not in here:
                rects.append((open_.pop(key), r - 1, *key))
        for key in here:
            open_.setdefault(key, r)
    out = []
    for r0, r1, c0, c1 in rects:
        u = centre[0] + (0.5 * (c0 + c1 + 1) - 0.5 * W) * cell
        y = centre[1] + (0.5 * H - 0.5 * (r0 + r1 + 1)) * cell
        su, sy = (c1 - c0 + 1) * cell, (r1 - r0 + 1) * cell
        if plane == 'wall':
            out.append((CUBE, (u, at, y), (su, depth, sy), 0.0, 0.0, colour, glow))
        else:
            out.append((CUBE, (u, y, at), (su, sy, depth), 0.0, 0.0, colour, glow))
    return out


CHALK = (0.93, 0.92, 0.86)
CHALK_GLOW = 0.25                     # chalk reads in the moonlight of B and in the shade of a lane: a little light of its own
DRAWINGS = {
    'chalk 1': ["#.#.......#...",       # a house with a ladder and a star
                ".#.......#.#..",
                "#.#.....#...#.",
                ".......#######",
                "..#.#..#.....#",
                "..###..#.##..#",
                "..#.#..#.##..#",
                "..###..#######",
                "..#.#........."],
    'chalk 2': ["...#..........",       # the same house, a boat beside it
                "..#.#.........",
                ".#...#........",
                "#######.......",
                "#.....#....#..",
                "#.##..#....##.",
                "#######..#####",
                ".........####."],
    'chalk 3': ["...#.......#..",       # the house, the boat, and a tower now
                "..#.#.....###.",
                ".#...#....#.#.",
                "#######...#.#.",
                "#.##..#...#.#.",
                "#######...#.#.",
                "..#.......###.",
                "#####.........",
                ".###.........."],
    'chalk 4': ["..#..........",        # the tower, a stair, a door crossed out
                ".###.........",
                ".#.#.....#.#.",
                ".#.#......#..",
                ".#.#.....#.#.",
                ".#.#...#.....",
                ".#.#..##.###.",
                ".###.###.#.#."],
    'chalk 5': ["..#......",            # an arrow pointing down, and a small light
                "..#......",
                "..#...#..",
                "..#..###.",
                "#####.#..",
                ".###.....",
                "..#......"],
    'chalk map': ["############",       # the hideout: the tower, its stair, a cross under the stair
                  "#....#.....#",
                  "#...###....#",
                  "#...#.#.##.#",
                  "#...#.#.#..#",
                  "#...###.#.##",
                  "#........###",
                  "#......#.#.#",
                  "#.......#..#",
                  "#......#.#.#",
                  "############"],
    'names': ["###.##.####.###",        # the names of that night, line under line
              "...............",
              "##.#####.##.###",
              "...............",
              "####.###.##.#..",
              "...............",
              "###.####.#.####"],
    'mason mark': ["#######",          # a square with a cross, cut in the cap of his wall (cap_stone: on the floor, not a drawing on a wall)
                   "#..#..#",
                   "#..#..#",
                   "#######",
                   "#..#..#",
                   "#..#..#",
                   "#######"],
}


def drawing(name):
    """A drawing of DRAWINGS on the face of a wall: the box stands on the wall, its +v the way out of it (island/parts/q1.py read_things)."""
    return lambda h: cells(DRAWINGS[name], 0.05, CHALK, CHALK_GLOW, 'wall', 0.006, 0.004)


def cap_stone(h):
    """The cap stone of the mason's wall, his mark cut in its top: a square with a cross."""
    base = -h[2]
    out = [(CUBE, (0.0, 0.0, base + 0.06), (0.8, 0.36, 0.12), 0.0, 0.0, (0.72, 0.68, 0.60), 0.0)]
    return out + cells(DRAWINGS['mason mark'], 0.03, (0.30, 0.27, 0.24), 0.0, 'top', 0.004, base + 0.121)


def plaque(h):
    """A stone tablet set in the pier of the arch, its lines cut in it."""
    out = [(CUBE, (0.0, 0.01, 0.0), (0.52, 0.02, 0.34), 0.0, 0.0, (0.80, 0.76, 0.66), 0.0)]
    rows = ["##########", "..........", "####.#####", "..........", "#######..."]
    return out + cells(rows, 0.04, (0.30, 0.27, 0.24), 0.0, 'wall', 0.004, 0.022)


# ---------------------------------------------------------------------------------------------------- things that lie or stand on a floor (the box sits on the floor)

def name_board(h):
    """The Alba's name board on the mole: a plank bleached by the salt, her name in what is left of the paint."""
    hu, hv, hw = h
    base = -hw
    out = [(CUBE, (0.0, 0.0, base + 0.025), (1.3, 0.28, 0.05), 0.0, 0.0, (0.86, 0.84, 0.78), 0.0)]
    alba = [".#..#...##...#.",
            "#.#.#...#.#.#.#",
            "###.#...##..###",
            "#.#.#...#.#.#.#",
            "#.#.###.##..#.#"]
    return out + cells(alba, 0.04, (0.20, 0.24, 0.40), 0.0, 'top', 0.004, base + 0.052)


def book_open(base, w=0.46, d=0.32):
    """An open book lying on a surface at `base`: two pages, the spine, the writing."""
    out = [(CUBE, (0.0, 0.0, base + 0.01), (w + 0.03, d + 0.02, 0.02), 0.0, 0.0, (0.34, 0.20, 0.14), 0.0),       # the cover
           (CUBE, (-w / 4 - 0.005, 0.0, base + 0.03), (w / 2 - 0.01, d, 0.02), 0.0, 0.0, PAPER, 0.0),
           (CUBE, (w / 4 + 0.005, 0.0, base + 0.03), (w / 2 - 0.01, d, 0.02), 0.0, 0.0, PAPER, 0.0)]
    lines = ["#####.#####", "...........", "####..####.", "...........", "#####.###..", "...........", "###...#####"]
    return out + cells(lines, 0.02, INK, 0.0, 'top', 0.002, base + 0.041)


def book_stand(h):
    """A book open on a high stand (the order book of the harbour office, the keeper's log at the top of the light): a post, a top, the book."""
    hu, hv, hw = h
    base = -hw
    out = [(CYLINDER, (0.0, 0.0, base + 0.48), (0.08, 0.08, 0.96), 0.0, 0.0, tone(WOOD, 0.7), 0.0),
           (CYLINDER, (0.0, 0.0, base + 0.02), (0.36, 0.36, 0.04), 0.0, 0.0, tone(WOOD, 0.7), 0.0),
           (CUBE, (0.0, 0.0, base + 0.98), (0.56, 0.42, 0.04), 0.0, 0.0, tone(WOOD, 0.85), 0.0)]
    return out + book_open(base + 1.0)


def book_shut(colour, w=0.22, d=0.30, strap=False):
    def look(h):
        base = -h[2]
        out = [(CUBE, (0.0, 0.0, base + 0.025), (w, d, 0.05), 0.0, 0.0, colour, 0.0),
               (CUBE, (0.008, 0.0, base + 0.025), (w - 0.012, d - 0.03, 0.042), 0.0, 0.0, PAPER, 0.0)]      # the edge of the pages
        if strap:
            out.append((CUBE, (0.0, 0.0, base + 0.026), (w + 0.006, 0.03, 0.054), 0.0, 0.0, tone(colour, 0.6), 0.0))
        return out
    return look


def letter(h):
    """A letter never opened, half under the fallen nets of the loft: the envelope, its red seal, the net over it."""
    base = -h[2]
    out = [(CUBE, (0.05, 0.0, base + 0.004), (0.24, 0.16, 0.006), 0.15, 0.0, PAPER, 0.08),
           (CYLINDER, (0.07, 0.0, base + 0.009), (0.04, 0.04, 0.006), 0.0, 0.0, (0.62, 0.12, 0.10), 0.0)]
    net = (0.30, 0.32, 0.26)
    for k in range(4):                                                  # the net: cords one way and the other
        out.append((CUBE, (-0.18 + 0.07 * k, 0.0, base + 0.014), (0.01, 0.40, 0.01), 0.0, 0.0, net, 0.0))
        out.append((CUBE, (-0.08, -0.15 + 0.1 * k, base + 0.016), (0.30, 0.01, 0.01), 0.0, 0.0, net, 0.0))
    return out


def stub(h):
    """The rotted stub of the timber prop: a dark post broken off, its top split, crumbs of wood round its foot."""
    base = -h[2]
    rot = (0.30, 0.22, 0.15)
    out = [(CUBE, (0.0, 0.0, base + 0.22), (0.18, 0.18, 0.44), 0.1, 0.0, rot, 0.0),
           (CUBE, (0.04, 0.03, base + 0.50), (0.08, 0.10, 0.14), 0.3, 0.0, tone(rot, 0.85), 0.0),
           (CUBE, (-0.05, -0.03, base + 0.47), (0.07, 0.09, 0.08), -0.2, 0.0, tone(rot, 0.85), 0.0)]
    for k, (du, dv) in enumerate(((0.2, 0.1), (-0.18, 0.15), (0.12, -0.2), (-0.22, -0.12), (0.26, -0.05))):
        out.append((CUBE, (du, dv, base + 0.02), (0.06, 0.04, 0.04), 0.7 * k, 0.0, tone(rot, 1.1), 0.0))
    return out


def note(h):
    """A note on a stake at the foot of the fair's steps: the stake, the paper, its lines, the nail."""
    base = -h[2]
    out = [(CUBE, (0.0, 0.0, base + 0.55), (0.06, 0.06, 1.1), 0.0, 0.0, tone(WOOD, 0.8), 0.0),
           (CUBE, (0.0, 0.035, base + 0.95), (0.22, 0.008, 0.28), 0.0, 0.0, PAPER, 0.08),
           (SPHERE, (0.0, 0.045, base + 1.07), (0.025, 0.025, 0.025), 0.0, 0.0, P['dark'], 0.0)]
    return out + cells(["######", "......", "#####.", "......", "####..", "......", "#####."], 0.03, INK, 0.0, 'wall', 0.003, 0.041, (0.0, base + 0.94))


def rope(h):
    """A thick tarred rope lying across the stones in a long S: lying cylinders (a cylinder is round, so it lies the same whichever way it was turned over)."""
    base = -h[2]
    tar = (0.12, 0.10, 0.08)
    out = []
    for k, (du, dv, yaw) in enumerate(((-0.9, 0.0, 0.3), (-0.45, 0.12, 0.0), (0.0, 0.12, -0.4), (0.4, -0.06, -0.2), (0.85, -0.12, 0.2))):
        out.append((CYLINDER, (du, dv, base + 0.05), (0.10, 0.10, 0.5), yaw + 1.5708, 1.5708, tar, 0.0))
    return out


def den(h):
    """The child's hideout under the bell stair: a blanket, a paper lantern burned down, two sheets with chalk drawings of a lighthouse."""
    base = -h[2]
    red = (0.50, 0.18, 0.16)
    out = [(CUBE, (0.0, 0.0, base + 0.02), (1.0, 0.7, 0.04), 0.1, 0.0, red, 0.0),
           (CUBE, (0.3, 0.2, base + 0.06), (0.4, 0.3, 0.05), 0.4, 0.0, tone(red, 0.85), 0.0)]
    out += lantern_paper(base + 0.04, (-0.35, 0.25), lit=False)
    for k, (du, dv, yaw) in enumerate(((-0.1, -0.2, 0.2), (0.2, -0.15, -0.3))):
        out.append((CUBE, (du, dv, base + 0.045), (0.2, 0.28, 0.004), yaw, 0.0, (0.30, 0.30, 0.34), 0.0))
        out.append((CUBE, (du, dv, base + 0.048), (0.02, 0.16, 0.003), yaw, 0.0, CHALK, CHALK_GLOW))      # the shaft of the light, drawn
        out.append((CUBE, (du, dv + 0.09, base + 0.048), (0.06, 0.04, 0.003), yaw, 0.0, CHALK, CHALK_GLOW))
    return out


def lantern_paper(base, at=(0.0, 0.0), lit=False):
    """A paper lantern standing at `at`: its round body, the dark rings top and foot, the wire of its handle."""
    u, v = at
    out = [(CYLINDER, (u, v, base + 0.15), (0.22, 0.22, 0.24), 0.0, 0.0, (0.92, 0.84, 0.66) if lit else (0.80, 0.74, 0.62), 0.6 if lit else 0.0),
           (CYLINDER, (u, v, base + 0.02), (0.16, 0.16, 0.04), 0.0, 0.0, (0.20, 0.14, 0.12), 0.0),
           (CYLINDER, (u, v, base + 0.28), (0.16, 0.16, 0.04), 0.0, 0.0, (0.20, 0.14, 0.12), 0.0),
           (CUBE, (u, v, base + 0.36), (0.01, 0.01, 0.12), 0.0, 0.0, P['dark'], 0.0)]
    return out


def paper_lantern(h):
    """The child's paper lantern, gone out, at the foot of the crates."""
    return lantern_paper(-h[2], (0.0, 0.0), lit=False)


def hatch(h):
    """A hatch in the deck of the Alba: dark boards in a frame."""
    hu, hv, hw = h
    out = [(CUBE, (0.0, 0.0, 0.0), (2 * hu, 2 * hv, 2 * hw), 0.0, 0.0, (0.24, 0.18, 0.13), 0.0)]
    for k in range(3):
        out.append((CUBE, (0.0, -hv * 0.66 + hv * 0.66 * k, hw + 0.002), (2 * hu * 0.9, 0.012, 0.004), 0.0, 0.0, (0.12, 0.09, 0.07), 0.0))
    return out


# ---------------------------------------------------------------------------------------------------- the gate, the lock keeper, the Alba (the boxes are solid: the looks stay inside)

IRON = (0.22, 0.21, 0.21)


def portcullis(h):
    """The portcullis of the sea gate: upright bars and three bands across, down or raised into the arch."""
    hu, hv, hw = h
    out = []
    n = max(2, int(2 * hv / 0.45))
    for k in range(n + 1):
        v = -hv + 0.06 + (2 * hv - 0.12) * k / n
        out.append((CYLINDER, (0.0, v, 0.0), (min(0.12, 2 * hu), min(0.12, 2 * hu), 2 * hw), 0.0, 0.0, IRON, 0.0))
    for w in ((-0.75, 0.0, 0.75) if hw > 0.8 else (0.0,)):
        out.append((CUBE, (0.0, 0.0, w * hw), (2 * hu, 2 * hv, 0.12), 0.0, 0.0, tone(IRON, 0.85), 0.0))
    return out


def weight(h):
    """A counterweight of the sea gate: a cast iron block, a band round its top and an eye for the chain."""
    hu, hv, hw = h
    return [(CUBE, (0.0, 0.0, -0.06), (2 * hu, 2 * hv, 2 * hw - 0.12), 0.0, 0.0, IRON, 0.0),
            (CUBE, (0.0, 0.0, hw - 0.1), (2 * hu + 0.04, 2 * hv + 0.04, 0.14), 0.0, 0.0, tone(IRON, 0.8), 0.0),
            (CYLINDER, (0.0, 0.0, hw - 0.01), (0.1, 0.1, 0.06), 0.0, 0.0, tone(IRON, 0.8), 0.0)]


def chain(h):
    """A chain of the sea gate: links along its length, each turned a quarter from the last."""
    hu, hv, hw = h
    n = max(1, min(30, int(2 * hw / 0.12)))      # at most 30 links (a look has at most 32 parts, dlt.MAX_PARTS): a long chain has longer links
    return [(CUBE, (0.0, 0.0, -hw + (k + 0.5) * 2 * hw / n), (0.05 if k % 2 else 0.015, 0.015 if k % 2 else 0.05, 2 * hw / n * 0.95), 0.0, 0.0, IRON, 0.0)
            for k in range(n)]


def keeper(h):
    """The lock keeper, a figure in the box that stands in the way: a long coat wide at the foot, shoulders, his arms down, his head, a cap."""
    hu, hv, hw = h
    base = -hw
    coat = (0.24, 0.30, 0.28)
    r = min(hu, hv)
    out = [(CYLINDER, (0.0, 0.0, base + 0.55), (2 * r, 2 * r, 1.1), 0.0, 0.0, coat, 0.0),
           (CYLINDER, (0.0, 0.0, base + 1.30), (2 * r * 0.85, 2 * r * 0.85, 0.40), 0.0, 0.0, tone(coat, 1.1), 0.0),
           (SPHERE, (0.0, 0.0, base + 2 * hw - 0.17), (0.24, 0.26, 0.26), 0.0, 0.0, (0.80, 0.64, 0.52), 0.0),
           (CYLINDER, (0.0, 0.0, base + 2 * hw - 0.04), (0.28, 0.28, 0.06), 0.0, 0.0, (0.14, 0.16, 0.20), 0.0)]
    for su in (-1, 1):
        out.append((CUBE, (su * r * 0.95, 0.0, base + 1.10), (0.08, 0.10, 0.62), 0.0, 0.0, tone(coat, 0.9), 0.0))
    return out


def mast(h):
    """A mast: a round spar, iron bands on it."""
    hu, hv, hw = h
    d = 2 * min(hu, hv)
    out = [(CYLINDER, (0.0, 0.0, 0.0), (d * 0.85, d * 0.85, 2 * hw), 0.0, 0.0, (0.30, 0.24, 0.18), 0.0)]
    for k in range(3):
        out.append((CYLINDER, (0.0, 0.0, -hw * 0.5 + hw * 0.5 * k), (d, d, 0.06), 0.0, 0.0, IRON, 0.0))
    return out


def hull(h):
    """A hull: the dark planked body, the lighter deck and a rail along each side, and the bow drawn in toward +u in two steps."""
    hu, hv, hw = h
    dark = (0.22, 0.18, 0.15)
    out = [(CUBE, (-0.18 * hu, 0.0, -0.05 * hw), (1.64 * hu, 2 * hv, 1.9 * hw), 0.0, 0.0, dark, 0.0),
           (CUBE, (0.76 * hu, 0.0, -0.05 * hw), (0.24 * hu, 1.4 * hv, 1.9 * hw), 0.0, 0.0, dark, 0.0),
           (CUBE, (0.94 * hu, 0.0, 0.0), (0.12 * hu, 0.7 * hv, 2 * hw), 0.0, 0.0, dark, 0.0),
           (CUBE, (-0.18 * hu, 0.0, 0.92 * hw), (1.6 * hu, 1.8 * hv, 0.08), 0.0, 0.0, (0.52, 0.42, 0.30), 0.0)]
    for sv in (-1, 1):
        out.append((CUBE, (-0.18 * hu, sv * (hv - 0.05), hw - 0.06), (1.62 * hu, 0.1, 0.12), 0.0, 0.0, tone(dark, 1.4), 0.0))
    return out


def cabin(h):
    """The deckhouse of the Alba: its walls, a roof, the door and two windows."""
    hu, hv, hw = h
    out = [(CUBE, (0.0, 0.0, -0.05), (2 * hu, 2 * hv, 2 * hw - 0.1), 0.0, 0.0, (0.48, 0.38, 0.28), 0.0),
           (CUBE, (0.0, 0.0, hw - 0.05), (2 * hu, 2 * hv, 0.1), 0.0, 0.0, (0.28, 0.22, 0.18), 0.0),
           (CUBE, (hu - 0.01, 0.0, -0.25), (0.02, 0.6, 1.1), 0.0, 0.0, (0.22, 0.16, 0.12), 0.0)]
    for sv in (-1, 1):
        out.append((CUBE, (0.0, sv * (hv - 0.01), 0.3), (0.5, 0.02, 0.35), 0.0, 0.0, (0.70, 0.74, 0.80), 0.1))
    return out


# ---------------------------------------------------------------------------------------------------- the market and the bell (solid boxes: inside)

def stone_block(h):
    """A cut block of stone waiting to be set, a rope sling round it: the stone, the two bands of rope."""
    hu, hv, hw = h
    stone = (0.70, 0.66, 0.58)
    out = [(CUBE, (0.0, 0.0, 0.0), (2 * hu - 0.02, 2 * hv - 0.02, 2 * hw - 0.02), 0.0, 0.0, stone, 0.0)]
    for su in (-0.5, 0.5):
        out.append((CUBE, (su * hu, 0.0, 0.0), (0.05, 2 * hv, 2 * hw), 0.0, 0.0, (0.52, 0.42, 0.28), 0.0))
    return out


def ballast(h):
    """The stone of the ballast crate in B (DESIGN 3.9, a heap: the box has rotted, the stone stays): rubble packed in the crate's shape, its stones of a few
    tones, and the crate's two iron bands, rusted, still round it, so that it reads as what was left of the crate of A. The whole look lies inside the box (it is solid)."""
    hu, hv, hw = h
    out = [(CUBE, (0.0, 0.0, 0.0), (2 * hu - 0.1, 2 * hv - 0.1, 2 * hw - 0.1), 0.0, 0.0, (0.40, 0.38, 0.35), 0.0)]   # the packed core, dark between the stones
    tones = ((0.74, 0.70, 0.62), (0.62, 0.60, 0.56), (0.80, 0.76, 0.66), (0.56, 0.52, 0.47))
    k = 0
    for w in (-0.72, -0.24, 0.24, 0.72):                                # four courses of four stones of uneven size, each a little turned; a turned stone's
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):             # corner stays inside the bands (at most 0.75 of the half, turned 0.2)
            size = (hu * (0.75 - 0.10 * (k % 3)), hv * (0.72 - 0.08 * (k % 2)), hw * (0.42 - 0.06 * ((k + 1) % 3)))
            lift = 0.04 * ((k * 5) % 3 - 1)
            out.append((CUBE, (su * hu * 0.5, sv * hv * 0.5, w * hw + lift), size, 0.1 * ((k * 7) % 5 - 2), 0.0, tones[k % 4], 0.0))
            k += 1
    rust = (0.62, 0.30, 0.12)                                           # a warm rust, so that it still reads as iron under the moon
    for w in (-0.48, 0.48):                                             # the two iron bands round it, on the four faces, outside every stone
        for su in (-1, 1):
            out.append((CUBE, (su * (hu - 0.015), 0.0, w * hw), (0.03, 2 * hv, 0.09), 0.0, 0.0, rust, 0.0))
            out.append((CUBE, (0.0, su * (hv - 0.015), w * hw), (2 * hu, 0.03, 0.09), 0.0, 0.0, rust, 0.0))
    return out


def lit_pane(h):
    """A window lit from inside (B after the gate, q1.lit_south_windows): a pane of the warm light of a lit window, glowing, the size of its box."""
    hu, hv, hw = h
    return [(CUBE, (0.0, 0.0, 0.0), (2 * hu, 2 * hv, 2 * hw), 0.0, 0.0, LIT_WINDOW, 1.0)]


def apple_crate(h):
    """A crate of the fair, its top row of apples showing over the boards."""
    hu, hv, hw = h
    lower = (hu, hv, hw - 0.04)
    out = [(c[0], (c[1][0], c[1][1], c[1][2] - 0.04), *c[2:]) for c in crate(lower)]
    for k, (du, dv) in enumerate(((-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (0.0, 0.0))):
        out.append((SPHERE, (du * hu * 0.9, dv * hv * 0.9, hw - 0.04), (0.08, 0.08, 0.08), 0.0, 0.0, (0.72, 0.16, 0.12), 0.0))
    return out


ROPE = (0.42, 0.34, 0.22)


def rope_bead(h):
    """One length of a rope that hangs or lies: round (a chain of these reads as the rope)."""
    d = 2 * min(h)
    return [(SPHERE, (0.0, 0.0, 0.0), (d, d, d), 0.0, 0.0, ROPE, 0.0)]


def coil_of_rope(h):
    """A coil of rope: three rings stacked, each a short wide drum."""
    hu, hv, hw = h
    d = 2 * min(hu, hv)
    n = 3
    return [(CYLINDER, (0.0, 0.0, -hw + (2 * hw) * (k + 0.5) / n), (d * (1.0 - 0.08 * k), d * (1.0 - 0.08 * k), 2 * hw / n * 0.9), 0.0, 0.0, tone(ROPE, 1.0 - 0.06 * k), 0.0)
            for k in range(n)]


def rope_drop(h):
    """A rope hanging straight down."""
    hu, hv, hw = h
    return [(CYLINDER, (0.0, 0.0, 0.0), (0.07, 0.07, 2 * hw), 0.0, 0.0, ROPE, 0.0)]


GOLD = (0.90, 0.70, 0.24)


def cleat(h):
    """The gold cleat on the porch: a foot and the two horns the rope is made fast on."""
    hu, hv, hw = h
    return [(CUBE, (0.0, 0.0, -hw * 0.5), (2 * hu * 0.6, 2 * hv * 0.4, hw), 0.0, 0.0, GOLD, 0.15),
            (CUBE, (0.0, 0.0, hw * 0.35), (2 * hu * 0.5, 2 * hv, hw * 0.5), 0.0, 0.0, GOLD, 0.15)]


def wheel(h):
    """The gold wheel of the bell, low on the wall: a disc seen edge on from the side (its axle along u), four spokes across it, a little proud of its faces and inside its rim, the hub. A spoke is a bar along v turned round u:
    the four together are the same seen from either side, so the sign of the turn does not matter."""
    hu, hv, hw = h
    r = min(hv, hw)
    out = [(CYLINDER, (0.0, 0.0, 0.0), (2 * r, 2 * r, 2 * hu * 0.4), 1.5708, 1.5708, tone(GOLD, 0.8), 0.15),
           (CYLINDER, (0.0, 0.0, 0.0), (0.16, 0.16, 2 * hu), 1.5708, 1.5708, GOLD, 0.2)]
    for k in range(4):
        out.append((CUBE, (0.0, 0.0, 0.0), (2 * hu * 0.5, 2 * r * 0.9, 0.06), 0.0, 0.785 * k, GOLD, 0.2))
    return out


# ---------------------------------------------------------------------------------------------------- the big things of preparing the future (carried in both hands)

def plank(colour, grain):
    """A plank: the board, its grain in long thin strips along it, darker ends; a tarred one shows its nail heads."""
    def look(h):
        hu, hv, hw = h
        out = [(CUBE, (0.0, 0.0, 0.0), (2 * hu - 0.04, 2 * hv, 2 * hw), 0.0, 0.0, colour, 0.0)]
        for su in (-1, 1):
            out.append((CUBE, (su * (hu - 0.02), 0.0, 0.0), (0.04, 2 * hv, 2 * hw), 0.0, 0.0, tone(colour, 0.7), 0.0))
        for k in range(3):
            out.append((CUBE, (0.0, -hv * 0.5 + hv * 0.5 * k, hw - 0.002), (2 * hu * 0.9, 0.012, 0.006), 0.0, 0.0, grain, 0.0))
        return out
    return look


def olive_pot(h):
    """The woman's pot of earth with her olive seed just showing: a body of terracotta, its wider shoulder and rim, the dark earth, a green shoot."""
    hu, hv, hw = h
    r = min(hu, hv)
    clay = (0.70, 0.40, 0.26)
    base = -hw
    return [(CYLINDER, (0.0, 0.0, base + 0.16), (1.5 * r, 1.5 * r, 0.32), 0.0, 0.0, clay, 0.0),
            (CYLINDER, (0.0, 0.0, base + 0.42), (1.85 * r, 1.85 * r, 0.20), 0.0, 0.0, tone(clay, 1.06), 0.0),
            (CYLINDER, (0.0, 0.0, base + 0.55), (2 * r, 2 * r, 0.06), 0.0, 0.0, tone(clay, 0.9), 0.0),
            (CYLINDER, (0.0, 0.0, base + 0.53), (1.7 * r, 1.7 * r, 0.03), 0.0, 0.0, (0.22, 0.16, 0.12), 0.0),
            (SPHERE, (0.0, 0.0, base + 0.57), (0.05, 0.05, 0.05), 0.0, 0.0, (0.40, 0.58, 0.24), 0.0)]


def papers_box(h):
    """The lock keeper's box of papers: a wooden box, its lid a little proud of it, two dark straps and a brass clasp."""
    hu, hv, hw = h
    wood = (0.46, 0.32, 0.20)
    out = [(CUBE, (0.0, 0.0, -0.02), (2 * hu - 0.02, 2 * hv - 0.02, 2 * hw - 0.04), 0.0, 0.0, wood, 0.0),
           (CUBE, (0.0, 0.0, hw - 0.02), (2 * hu, 2 * hv, 0.04), 0.0, 0.0, tone(wood, 1.15), 0.0),
           (CUBE, (0.0, -hv, hw * 0.4), (0.06, 0.02, 0.08), 0.0, 0.0, GOLD, 0.2)]
    for su in (-0.55, 0.55):
        out.append((CUBE, (su * hu, 0.0, 0.0), (0.04, 2 * hv + 0.004, 2 * hw + 0.004), 0.0, 0.0, (0.18, 0.12, 0.10), 0.0))
    return out


LOOKS = {'crate': crate, 'crew list': crew_list, 'carving': carving, 'plaque': plaque, 'name board': name_board, 'book stand': book_stand,
         'logbook': book_shut((0.28, 0.20, 0.14)), 'diary': book_shut((0.22, 0.26, 0.20), 0.16, 0.22, strap=True), 'letter': letter, 'stub': stub, 'note': note,
         'rope': rope, 'den': den, 'paper lantern': paper_lantern, 'hatch': hatch, 'portcullis': portcullis, 'weight': weight, 'chain': chain, 'keeper': keeper, 'mast': mast, 'hull': hull,
         'cabin': cabin, 'stone block': stone_block, 'ballast': ballast, 'lit pane': lit_pane, 'apple crate': apple_crate, 'rope bead': rope_bead, 'rope coil': coil_of_rope, 'rope drop': rope_drop,
         'cleat': cleat, 'wheel': wheel, 'cap stone': cap_stone, 'plank raw': plank((0.74, 0.62, 0.46), (0.56, 0.44, 0.30)),
         'plank tarred': plank((0.10, 0.09, 0.08), (0.20, 0.18, 0.16)), 'olive pot': olive_pot, 'papers box': papers_box, **{k: drawing(k) for k in DRAWINGS if k != 'mason mark'}}

BIG_LOOKS = {'raw plank': 'plank raw', 'tarred plank': 'plank tarred', 'olive pot': 'olive pot', 'papers box': 'papers box'}   # the look of each big thing (prepare.py)

WALL_REACH = 2.5                      # metres from the place of a mark to the wall its drawing is on
WALL_THICK = 0.42                     # metres from the outline of a building to the inner face of its wall (the walls of the rooms are 0.4 m)

# How a mark of the table of finds is held (island/parts/q1.py read_things): on the face of the nearest wall, at the height of a child's hand, or on the floor of its place;
# and the half size of its box. A mark with no look keeps the plate it had.
MOUNTS = {**{k: ('wall', (0.38, 0.02, 0.28)) for k in DRAWINGS if k != 'mason mark'}, 'cap stone': ('floor', (0.4, 0.18, 0.06)), 'plaque': ('wall', (0.26, 0.02, 0.17)),
          'name board': ('floor', (0.65, 0.14, 0.03)), 'book stand': ('floor', (0.28, 0.21, 0.55)), 'letter': ('floor', (0.12, 0.08, 0.02)),
          'stub': ('floor', (0.1, 0.1, 0.28)), 'note': ('floor', (0.11, 0.05, 0.55)), 'rope': ('floor', (1.0, 0.2, 0.05)), 'den': ('floor', (0.5, 0.35, 0.05)),
          'paper lantern': ('floor', (0.11, 0.11, 0.2)), 'logbook': ('floor', (0.11, 0.15, 0.025))}

# What each thing is called on the screen, over the key of its prompt (src/render/Hud.h): a noun in English, the key of its Japanese in data/text_ja.tsv. The name of a
# thing is how the files know it ('chalk 3'); the label is what the player is told it is. Every thing has one (town/__init__.py things_of() stops on a thing without).
LABELS = {
    'crate': 'crate', 'crew list': 'crew list', 'sea gate': 'lock keeper', "lock keeper's diary": 'diary', 'office copy': 'copy of the crew list', 'carving': 'carving',
    "alba's log": "ship's log", 'boatman': 'boatman', 'fisherman': 'fisherman', 'name board': 'name board', 'mole boy': 'boy', 'fair crowd': 'two women',
    'seed woman': 'woman', 'olive words': 'old woman', 'order book': 'order book', 'corner man': 'old man', 'mira letter': 'letter', 'keeper searching': 'keeper',
    'mason': 'mason', 'prop stub': 'rotten prop', 'hall arch': 'arch', 'mason wall': 'wall', 'steps note': 'note', 'tarred rope': 'tarred rope', 'ringer': 'bell ringer',
    'crypt names': 'names on the wall', 'chalk map': 'chalk map', 'crawl space': 'hideout', 'well woman': 'woman', 'lintel block': 'stone block',
    'apple crate': 'apple crate', 'bell rope': 'bell rope', 'bell wheel': 'gold wheel', "child's lantern": 'paper lantern', "keeper's log": "keeper's log",
    **{f'chalk {k}': 'chalk drawing' for k in range(1, 6)},
}


def label(name):
    """The label of the thing `name`; a thing without one stops the build (a prompt would show the name the files use)."""
    if name not in LABELS:
        raise SystemExit('the thing %r has no label in island/parts/looks.py LABELS' % name)
    return LABELS[name]


def in_game(name, half):
    """The parts of the look `name` for a box of half size `half` (plan axes), in the game's axes for the town file: [] for no look."""
    if not name:
        return []
    out = []
    for shape, (u, v, w), (su, sv, sw), yaw, tilt, colour, glow in LOOKS[name](half):
        out.append((shape, (u, w, v), (su, sw, sv), yaw, tilt, tuple(colour), glow))
    return out
