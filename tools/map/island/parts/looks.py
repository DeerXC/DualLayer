"""The looks of the things that change: what a box of a thing is drawn as, so that a crate is seen as a crate and a paper as a paper (docs/DESIGN.md 10.7).

A box of a thing (island/parts/q1.py things(): state, moment, material, centre, half, yaw, look) is what the game holds it to: what is solid, where E reaches, what moves. Its
look is only what is drawn in its place, as the render mesh of a game is apart from its collision shape: a few parts, each a cube, a sphere or a cylinder (the shapes the game
already draws, src/scene/SceneData.h), placed in the frame of the box. A box with no look is drawn as itself. A solid box keeps its look inside it, so that what is seen is
what stops the body; a mark or a paper is never solid, and its look may be larger than its box.

A part here is (shape, (u, v, w), (su, sv, sw), yaw, tilt, colour, glow) in the axes of the plan: u along the box's own x, v along its y (north), w up, from the centre of the box;
yaw turns the part round w, tilt round its own u. in_game() turns them into the game's axes (x, up, z) for the town file (tools/map/dlt.py, version 10).
"""
from .blocks import tone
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


LOOKS = {'crate': crate, 'crew list': crew_list, 'carving': carving}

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
