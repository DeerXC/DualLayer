"""The parts of the houses of the courts, shared by the modules of the courts (look.py): walls with real openings, roofs of any height and pitch, windows, doors, stairs,
timber galleries on brackets, balconies, loggias, a pergola, the stone at a wall's foot and before a door, and free shapes. What the harbour has already is imported from its kit.py, parts.py and planhouse.py; only what they lack is new here.

A house is drawn in its own frame, in metres: u along the front (0 in its middle, to the right as seen from the court), v into the house (0 the face of the front, out
of it negative), z over the floor of the court (0). Each of its four walls is a face with a frame of its own, in which u runs to the right as seen from outside
and v goes into the house: "front", "back", "end0" (the end at u < 0) and "end1". "house" is the frame of the house itself. A part takes the face it stands on.

    h = House(tag, frame, wash=(0.9, 0.8, 0.7), trim=(0.2, 0.4, 0.4), tile=(0.6, 0.4, 0.3))
    ops = [Opening("front", "door", 0.0, 0.14, 1.0, 2.25, depth=0.30), Opening("front", "window", 1.6, 3.9, 0.9, 1.4, depth=0.28)]
    body(h, ops)                   # the walls up into the gables with the openings cut, the plan's gabled roof (directions.py) with round tiles at its edges, its chimney
    entry(h, ops[0]); hood(h, 0.0, 1.36, 2.62); lamp(h, "front", 0.85, 2.05)      # the door as a place
    window(h, ops[1], shutters="open")
    gallery(h, "back", -1.4, 1.4, 2.9, 5.0, 0.9, 3, False); knee(h.on("back"), h.M, -1.3, 2.7, 0.85, 1.0); knee(h.on("back"), h.M, 1.3, 2.7, 0.85, 1.0)
    foot(h, "front", h.u0, h.u1, [(-0.68, 0.68)]); flags(h, h.u0, h.u1, 1.1)
    h.finish()                     # last: the drawn parts become objects

h.on(face) gives a kit.Builder: box, cube, quad, tube, sphere, plant in the face's frame, for anything that has no part here. Quads are anticlockwise as seen from
outside; only their outside is drawn. Another kind of roof: walls(h, ops) and roof(h), or hip, lean, flat with numbers of their own.
"""
import ast
import importlib.util
import math
import os
import random
from types import SimpleNamespace
from typing import NamedTuple

import bpy
from mathutils import Matrix, Vector

import kit
import planhouse

HERE = os.path.dirname(os.path.abspath(__file__))
REVEAL = planhouse.REVEAL           # how far a window lies back in the wall
STONE, RUBBLE, FLAG = (0.88, 0.83, 0.75), (0.85, 0.79, 0.71), (0.82, 0.76, 0.68)       # the light stone of frames and sills, of a wall's foot, of steps and flags
PANE_HIGH = (0.20, 0.30, 0.52)                                          # the top row of a painted window, a step lighter; the rows between are mixed
MORTAR, PANE = (0.48, 0.23, 0.17), (0.13, 0.20, 0.36)              # in the open ends of the tiles; a pane that is not lit, for a house whose windows are painted (dark_panes)
TILE_WIDE = 0.185                   # from the middle of one tile of an eave to the next


def _harbour_parts():
    """art/harbour/parts.py, by its path (this file has its name)."""
    spec_ = importlib.util.spec_from_file_location("harbour_parts", os.path.join(HERE, "..", "harbour", "parts.py"))
    module = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(module)
    return module


def _roles():
    """The starts of the names of the materials that the town file knows (tools/map/town/art.py ROLE_OF, read without its imports)."""
    tree = ast.parse(open(os.path.join(HERE, "..", "..", "tools", "map", "town", "art.py"), encoding="utf-8").read())
    table = next(n.value for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "ROLE_OF")
    return tuple(start for start, _role in ast.literal_eval(table))


harbour = _harbour_parts()          # corbel, landing, hood, railing, gate: harbour.railing(h.on("front"), h.M, posts, rails, 0.95)
ROLES = _roles()


# ---------------------------------------------------------------------------------------------------- the house
class Opening(NamedTuple):
    """A hole in a wall: its face, its kind ("window", "door", "loggia" or a word of the module's own), the u of its middle, the z of its foot, its width and its
    whole height; `arch`: a round head within that height; `depth`: how deep it goes into the wall; `out`: how far the wall stands before the face (a wing's)."""
    face: str
    kind: str
    u: float
    z: float
    w: float
    h: float
    arch: bool = False
    depth: float = REVEAL
    out: float = 0.0

    @property
    def spring(self):
        """The z where the round head starts, or the top of a square one."""
        return self.z + self.h - (self.w / 2 if self.arch else 0.0)


class House(planhouse.PlanHouse):
    """A house of the plan and its look. `p`: its row of plan.py; `wash`, `trim`, `tile`: the wall, its one contrast (doors, shutters) and the roof (sRGB). Has w, d (the
    footprint), foot (the lowest the walls go, negative), eave, ridge, over, storeys, storey (the height of a floor), rng (its own random numbers), and M, its materials:
    wash, tone (a step lighter), trim, door, roof, roof_under, ridge, base, course, cornice, quoin, frame (white), sill, stone, step, paint, casing, glass, iron,
    iron_grey, pot, timber, bench, boards. planhouse.py's parts take it too (bands, dormer): they read the same names."""

    def __init__(self, tag, p, wash, trim, tile=None, seed=1):
        low = p["pad"]
        chimney = p["chimney"] and dict(p["chimney"], top=p["chimney"]["top"] - low)
        super().__init__(tag, dict(p, foot=p["foot"] - low, pad=0.0, eave=p["eave"] - low, ridge=p["ridge"] - low, chimney=chimney), wash, trim, seed, [], tile=tile)
        self.frame = Matrix.Translation((0.0, 0.0, low)) @ self.frame
        self.low, self.pitch = p["low"], p["pitch"]
        self.rng = random.Random(seed)
        self.M = dict(planhouse.materials(self), timber=kit.flat("timber_" + tag, (0.42, 0.31, 0.22)), bench=kit.flat("bench_" + tag, (0.50, 0.40, 0.30)),
                      boards=kit.flat("boards_" + tag, (0.56, 0.44, 0.32)))
        self.M["stone"] = self.M["sill"] = self.material("stone_light", STONE)
        self.M["step"] = self.material("step_light", FLAG)
        for name, look, colour in (("mortar", "pot_mortar", MORTAR), ("blind", "cloth_blind", (0.98, 0.83, 0.55)), ("brass", "geranium_brass", (0.85, 0.64, 0.28))):
            self.M[name] = self.material(look, colour)
        self.builders = {}
        self.names = 0

    def material(self, name, colour, both=False):
        """A material of this house. `name` starts with the word its paint goes by (look.py); `both`: drawn from both sides (cloth)."""
        if not name.startswith(ROLES):
            raise ValueError("the material %s has no role: its name starts with one of %s" % (name, ", ".join(ROLES)))
        return kit.flat("%s_%s" % (name, self.tag), colour, both)

    def dark_panes(self, colour=PANE):
        """The windows drawn from here on have a painted pane. WHY paint and no glass: in the evening the glass of the game mirrors the bright band of the sky over the horizon."""
        self.M["glass"] = self.material("paint_pane", colour)
        self.M["pane_mid"] = self.material("paint_pane_mid", tuple((a + c) / 2 for a, c in zip(colour, PANE_HIGH)))
        self.M["pane_high"] = self.material("paint_pane_high", PANE_HIGH)

    def name(self, what):
        """A name for an object, used once."""
        self.names += 1
        return "%s_%s_%d_A" % (self.tag, what, self.names)

    def matrix(self, face, out=0.0):
        """The frame of a face in the house's frame, `out` metres before the wall."""
        return Matrix() if face == "house" else self.faces()[face][0] @ Matrix.Translation((0.0, -out, 0.0))

    def length(self, face):
        return self.faces()[face][1]

    def on(self, face, out=0.0):
        """The builder of a face (kit.Builder), `out` metres before the wall; finish() makes its objects."""
        key = (face, round(out, 4))
        if key not in self.builders:
            self.builders[key] = kit.Builder(self.frame @ self.matrix(face, out))
        return self.builders[key]

    def finish(self):
        """The objects of everything drawn with builders."""
        for (face, _out), b in self.builders.items():
            b.objects(self.name(face))
        self.builders = {}


# ---------------------------------------------------------------------------------------------------- walls
def walls(h, openings, box=None, mat=None, more=()):
    """A block of wall with its openings cut through its faces, its edges softened. `box`: (u0, u1, v0, v1, z0, z1) in the house's frame; left out, the footprint from
    under the ground to the eave. A wing or a tower is a second call with its own box and openings (Opening `out`); two blocks may overlap. `more`: other cutters, as kit.cut_block takes them."""
    u0, u1, v0, v1, z0, z1 = box or (h.u0, h.u1, 0.0, h.d, h.foot - 0.6, h.eave)
    cuts = list(more)
    for o in openings:
        fm = h.matrix(o.face, o.out)
        if o.arch:
            cuts += [(fm @ m, r) for m, r in kit.arch_cuts(o.u, o.w, o.spring, o.z, -0.5, o.depth)]
        else:
            cuts.append((fm @ Matrix.Translation((o.u, (o.depth - 0.5) / 2, o.z + o.h / 2)) @ Matrix.Diagonal((o.w, o.depth + 0.5, o.h, 1)), 0.0))
    ob = kit.cut_block(h.name("walls"), mat or h.M["wash"], h.frame, u0, u1, v0, v1, z0, z1, cuts)
    ob.modifiers.new("faces", "TRIANGULATE")                               # WHY: one face with many holes came out of the bevel with its holes closed
    ob.modifiers.move(len(ob.modifiers) - 1, 1)
    return ob


def row(face, kind, us, z, w, high, **more):
    """An Opening at each u of `us`, all alike."""
    return [Opening(face, kind, u, z, w, high, **more) for u in us]


def bands(h, face, openings=()):
    """The mouldings of the plain houses on a face (planhouse.bands, DESIGN 6.12): base course, a string course a floor, quoins, a cornice under an eave."""
    doors = [(o.u - o.w / 2, o.u + o.w / 2, o.z, o.z + o.h) for o in openings if o.face == face and o.kind == "door"]
    planhouse.bands(h.on(face), h.M, h, face, h.length(face), doors)


# ---------------------------------------------------------------------------------------------------- windows and doors
def _head(b, mat, o, v, cut=0.0):
    """The half disc that fills the round head of an opening at the depth v, looking out."""
    b.quad(mat, [(u, v, z) for u, z in kit.arch_points(o.u, o.spring, o.w / 2 - cut)])


def glazing(b, M, u, z, w, high, v, grid):
    """planhouse.panes; of painted panes (dark_panes) each row over the lowest is a little lighter: a leaf 1 mm before the pane, leaning as the pane of its row does."""
    planhouse.panes(b, M, u, z, w, high, v, grid=grid)
    (cols, rows), bar = grid, 0.045
    pw, ph = (w - bar * (cols + 1)) / cols, (high - bar * (rows + 1)) / rows
    for r in range(1, rows) if "pane_high" in M else ():
        lean = Matrix.Rotation(-math.radians(planhouse.spec.PLAIN["tilt"] * r), 4, "X")
        for k in range(cols):
            place = Matrix.Translation((u - w / 2 + bar + pw / 2 + k * (pw + bar), v + 0.02, z + bar + ph / 2 + r * (ph + bar))) @ lean
            b.quad(M["pane_high" if r == rows - 1 else "pane_mid"], [place @ Vector((s * pw / 2, -0.011, t * ph / 2)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def window(h, o, shutters=None, panes=(2, 3), sill=True, surround="tone", box=False):
    """A window in its opening: panes in white bars at the back of the hole (`panes` across and up), a stone sill, a flat frame of the material `surround` of h.M (None: bare), a
    glazed round head for an arch; `shutters`: "open", "shut" or None; `box`: geraniums under the sill."""
    b, M, high, v = h.on(o.face, o.out), h.M, o.spring - o.z, o.depth - 0.04
    glazing(b, M, o.u, o.z, o.w, high, v, grid=panes)
    if o.arch:
        _head(b, M["glass"], o, v)
        pts = kit.arch_points(o.u, o.spring, o.w / 2 - 0.02, n=10)
        for (ua, za), (uc, zc) in zip(pts, pts[1:]):
            b.tube(M["frame"], (ua, v, za), (uc, v, zc), 0.03, n=4)
        b.box(M["frame"], o.u - 0.022, o.u + 0.022, v - 0.03, v, o.spring, o.z + o.h)
    if sill:
        b.box(M["sill"], o.u - o.w / 2 - 0.10, o.u + o.w / 2 + 0.10, -0.10, o.depth, o.z - 0.08, o.z)
    if surround:
        frame(h, o, surround, 0.22 if o.arch else planhouse.FRAME)
    kit.shutters(b, M, o.u, o.z, o.w, high, o.depth, planhouse.FRAME, shutters, h.rng)
    if box:
        kit.flower_box(b, M, o.u, o.z)


def frame(h, o, mat="stone", wide=0.16, out=0.006):
    """A flat frame of the material `mat` of h.M round an opening, `out` proud of the wall; round a round head its ring, always 0.22 wide."""
    b, m = h.on(o.face, o.out), h.M[mat]
    a, c = o.u - o.w / 2, o.u + o.w / 2
    if o.arch:
        kit.arch_ring(b, dict(paint=m), o.u, o.w, o.spring, h.rng, keystone=False, foot=o.z)
        return
    top = o.z + o.h
    for u0, u1, z0, z1 in ((a - wide, a, o.z, top + wide), (c, c + wide, o.z, top + wide), (a, c, top, top + wide)):
        b.box(m, u0, u1, -out, 0.0, z0, z1)


def door(h, o, style="panel", light=0.0, surround="stone", steps=0):
    """A door at the back of its opening: "panel" (one leaf of two panels) or "plank" (two leaves of boards with iron straps), a round head of the same wood for an arch; `light`: the
    height of a row of panes over the leaf; a threshold; `steps`: stone steps from the court up to a foot over the floor (o.z > 0)."""
    b, M, v = h.on(o.face, o.out), h.M, o.depth - 0.10
    a, c, top = o.u - o.w / 2, o.u + o.w / 2, o.spring - light
    if light:
        glazing(b, M, o.u, top, o.w, light, v, grid=(3, 1))
    if style == "plank":
        kit.plank_doors(b, M, M["door"], a, c, v, o.z, top, h.rng)
    else:
        b.box(M["door"], a, c, v, v + 0.06, o.z, top)
        for z0, z1 in ((o.z + 0.2, o.z + 1.0), (o.z + 1.15, top - 0.15)):
            b.box(M["door"], a + 0.1, c - 0.1, v - 0.03, v, z0, z1)
        b.sphere(M["iron"], (c - 0.13, v - 0.06, o.z + 1.05), 0.035)
    if o.arch:
        _head(b, M["door"], o, v)
    if surround:
        frame(h, o, surround, 0.16, 0.04)
    b.box(M["step"], a - 0.1, c + 0.1, -0.30, o.depth, o.z - 0.12, o.z + 0.02)
    if steps:
        front_steps(h, o.face, o.u, o.w + 0.5, o.z, steps, out=o.out)


def front_steps(h, face, u, wide, z, n, tread=0.32, out=0.0):
    """`n` stone steps straight out from the wall, up from the floor of the court to z. More than 0.3 m high they need a box in directions.py `solids` too."""
    b = h.on(face, out)
    for k in range(n):
        b.box(h.M["step"], u - wide / 2, u + wide / 2, -tread * (n - k), 0.0, -0.3, z * (k + 1) / n)


# ---------------------------------------------------------------------------------------------------- roofs
def roof(h, **more):
    """The roof the plan has for this house (directions.py), by its kind, and its chimney; `more` goes to the kind's own function."""
    dict(gable=gable, hip=hip, lean=lean, flat=flat)[h.kind](h, **more)
    if h.chimney:
        chimney(h, h.chimney["u"], h.chimney["v"], h.chimney["side"], h.chimney["top"])


def _rect(h, rect):
    return rect or (h.u0, h.u1, 0.0, h.d)


def _height(eave, ridge, pitch, run, own):
    """(the eave, the top) of a roof whose slope runs `run` metres: the top given, or by the pitch (degrees), or the house's own."""
    if pitch is not None:
        return eave, eave + run * math.tan(math.radians(pitch))
    return eave, own if ridge is None else ridge


def rolls(b, mat, s0, s1, t0, t1, z0, z1, wide=0.21, r=0.075):
    """A row of half-round tile ends along an eave from s0 to s1, each from its lip (t0, z0) up the slope to (t1, z1): the wavy edge a tiled roof shows from below."""
    n = max(1, int(round((s1 - s0) / wide)))
    for k in range(n):
        s = s0 + (k + 0.5) * (s1 - s0) / n
        b.tube(mat, (s, t0, z0), (s, t1, z1), r, n=6)


def gable(h, rect=None, eave=None, ridge=None, pitch=None, over=None, along=None, shift=0.0, verge=None, tiles=True):
    """A gabled roof over `rect` (u0, u1, v0, v1; the footprint without it). Its height is `ridge` (z) or `pitch` (degrees), or the plan's. `over`: the overhang at the eaves,
    `verge`: at the gables (the same without it); `along`: the ridge along the front or from the front to the back; `shift`: the ridge off the middle, so
    that one side is long and low; `tiles`: round tile ends along the eaves. The gables are walls of the wash."""
    u0, u1, v0, v1 = _rect(h, rect)
    along = h.along if along is None else along
    o = h.over if over is None else over
    g = o if verge is None else verge
    L, D = ((u1 - u0) / 2, (v1 - v0) / 2) if along else ((v1 - v0) / 2, (u1 - u0) / 2)
    e, r = _height(h.eave if eave is None else eave, ridge, pitch, D + o, h.ridge)
    b = kit.Builder(h.frame @ Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, 0.0)) @ Matrix.Rotation(0.0 if along else math.pi / 2, 4, "Z"))
    M, a, c = h.M, -L - g, L + g
    planhouse.slab(b, M, [(a, -D - o, e), (c, -D - o, e), (c, shift, r), (a, shift, r)])
    planhouse.slab(b, M, [(c, D + o, e), (a, D + o, e), (a, shift, r), (c, shift, r)])
    b.box(M["ridge"], a - 0.05, c + 0.05, shift - 0.12, shift + 0.12, r + 0.04, r + 0.18)
    m0, m1 = (r - e) / (D + o + shift), (r - e) / (D + o - shift)            # the slopes of the two sides
    z0, z1 = e + m0 * o, e + m1 * o                                          # where they pass over the walls
    if tiles:
        rolls(b, M["roof"], a, c, -D - o - 0.05, -D - o + 0.4, e + 0.04, e + 0.09 + 0.4 * m0)
        rolls(b, M["roof"], a, c, D + o + 0.05, D + o - 0.4, e + 0.04, e + 0.09 + 0.4 * m1)
    side = [(-D, e - 0.05), (D, e - 0.05), (D, z1), (shift, r), (-D, z0)]
    b.quad(M["wash"], [(L, t, z) for t, z in side])
    b.quad(M["wash"], [(-L, t, z) for t, z in side[::-1]])
    b.quad(M["wash"], [(-L, 0.005 - D, e - 0.05), (L, 0.005 - D, e - 0.05), (L, 0.005 - D, z0), (-L, 0.005 - D, z0)])
    b.quad(M["wash"], [(L, D - 0.005, e - 0.05), (-L, D - 0.005, e - 0.05), (-L, D - 0.005, z1), (L, D - 0.005, z1)])
    b.objects(h.name("gable"))


def hip(h, rect=None, eave=None, ridge=None, pitch=None, over=None):
    """A hipped roof over `rect`: four slopes of one pitch, a ridge along the longer side (a point over a square). Numbers as for gable."""
    u0, u1, v0, v1 = _rect(h, rect)
    o = h.over if over is None else over
    w, d = u1 - u0, v1 - v0
    e, r = _height(h.eave if eave is None else eave, ridge, pitch, min(w, d) / 2 + o, h.ridge)
    n = SimpleNamespace(kind="hip", over=o, w=w, d=d, u0=-w / 2, u1=w / 2, eave=e, ridge=r)
    b = kit.Builder(h.frame @ Matrix.Translation(((u0 + u1) / 2, v0, 0.0)))
    planhouse.hip(b, h.M, n)
    z, a, c = e + (r - e) * o / (min(w, d) / 2 + o), -w / 2 + 0.005, w / 2 - 0.005           # the walls on up to the underside of the slopes
    for p, q in (((a, 0.005), (c, 0.005)), ((c, 0.005), (c, d - 0.005)), ((c, d - 0.005), (a, d - 0.005)), ((a, d - 0.005), (a, 0.005))):
        b.quad(h.M["wash"], [(*p, e - 0.05), (*q, e - 0.05), (*q, z), (*p, z)])
    b.objects(h.name("hip"))


def lean(h, rect=None, eave=None, ridge=None, pitch=None, over=None, low=None, high=None, tiles=True):
    """A roof of one slope over `rect`, its eave on the side `low` ("front", "back", "end0", "end1"; the plan's without it), rising to the other side, whose wall goes up with it.
    `high`: the overhang at the high side (`over` without it; 0 where it leans on a wall). `ridge`: the z of its top edge."""
    u0, u1, v0, v1 = _rect(h, rect)
    o = h.over if over is None else over
    oh = o if high is None else high
    side = low or h.low
    at, turn, wide, D = {"front": (((u0 + u1) / 2, v0), 0.0, u1 - u0, v1 - v0), "back": (((u0 + u1) / 2, v1), math.pi, u1 - u0, v1 - v0),
                         "end0": ((u0, (v0 + v1) / 2), -math.pi / 2, v1 - v0, u1 - u0), "end1": ((u1, (v0 + v1) / 2), math.pi / 2, v1 - v0, u1 - u0)}[side]
    L = wide / 2
    e, r = _height(h.eave if eave is None else eave, ridge, pitch, D + o + oh, h.ridge)
    m = (r - e) / (D + o + oh)
    b, M = kit.Builder(h.frame @ Matrix.Translation((*at, 0.0)) @ Matrix.Rotation(turn, 4, "Z")), h.M
    planhouse.slab(b, M, [(-L - o, -o, e), (L + o, -o, e), (L + o, D + oh, r), (-L - o, D + oh, r)])
    if tiles:
        rolls(b, M["roof"], -L - o, L + o, -o - 0.05, 0.4 - o, e + 0.04, e + 0.09 + 0.4 * m)
    z0, z1 = e + m * o, e + m * (o + D)
    end = [(0.0, e - 0.05), (D, e - 0.05), (D, z1), (0.0, z0)]
    b.quad(M["wash"], [(L, t, z) for t, z in end])
    b.quad(M["wash"], [(-L, t, z) for t, z in end[::-1]])
    b.quad(M["wash"], [(-L, 0.005, e - 0.05), (L, 0.005, e - 0.05), (L, 0.005, z0), (-L, 0.005, z0)])
    b.quad(M["wash"], [(L, D - 0.005, e - 0.05), (-L, D - 0.005, e - 0.05), (-L, D - 0.005, z1), (L, D - 0.005, z1)])
    b.objects(h.name("lean"))


def flat(h, rect=None, z=None, parapet=0.5, thick=0.2, coping="stone"):
    """A flat roof over `rect` at z (the eave without it): its floor, a parapet of the wash and a coping of the material `coping` of h.M."""
    u0, u1, v0, v1 = _rect(h, rect)
    z = h.eave if z is None else z
    b, floor = h.on("house"), h.material("terrace", (0.72, 0.60, 0.50))
    b.quad(floor, [(u0, v0, z + 0.02), (u1, v0, z + 0.02), (u1, v1, z + 0.02), (u0, v1, z + 0.02)])
    for a, c, f, k in ((u0, u1, v0, v0 + thick), (u0, u1, v1 - thick, v1), (u0, u0 + thick, v0 + thick, v1 - thick), (u1 - thick, u1, v0 + thick, v1 - thick)):
        b.box(h.M["wash"], a, c, f, k, z - 0.05, z + parapet)
        b.box(h.M[coping], a - 0.04, c + 0.04, f - 0.04, k + 0.04, z + parapet, z + parapet + 0.07)


def chimney(h, u, v, side, top, foot=None, cap="slab"):
    """A chimney with its middle at (u, v) of the house's frame, from `foot` (the eave without it) to `top`; `cap`: "slab", "pots" (two clay pots) or "house" (a little gabled roof
    on four legs)."""
    b, M, s = h.on("house"), h.M, side / 2
    foot = h.eave - 0.1 if foot is None else foot
    b.box(M["tone"], u - s, u + s, v - s, v + s, foot, top - 0.08)
    b.box(M["ridge"], u - s - 0.07, u + s + 0.07, v - s - 0.07, v + s + 0.07, top - 0.08, top)
    if cap == "pots":
        for k in (-1, 1):
            b.tube(M["pot"], (u + k * s * 0.5, v, top), (u + k * s * 0.5, v, top + 0.4), 0.11, n=8, r2=0.085)
    elif cap == "house":
        for i in (-1, 1):
            for k in (-1, 1):
                b.cube(M["tone"], Matrix.Translation((u + i * (s - 0.06), v + k * (s - 0.06), top + 0.11)), (0.12, 0.12, 0.22))
        e, o = top + 0.22, s + 0.08
        planhouse.slab(b, M, [(u - o, v - o, e), (u + o, v - o, e), (u + o, v, e + 0.25), (u - o, v, e + 0.25)], t=0.06)
        planhouse.slab(b, M, [(u + o, v + o, e), (u - o, v + o, e), (u - o, v, e + 0.25), (u + o, v, e + 0.25)], t=0.06)


# ---------------------------------------------------------------------------------------------------- timber and tiles
def beam(b, mat, p, q, wide, tall):
    """A squared timber from p to q, `wide` level and `tall` across that; for one that is not upright."""
    p, q = Vector(p), Vector(q)
    along = (q - p).normalized()
    side = along.cross(Vector((0, 0, 1))).normalized()
    m = Matrix((side, side.cross(along), along)).transposed()
    if m.determinant() < 0:
        m = Matrix((-side, side.cross(along), along)).transposed()
    m = m.to_4x4()
    m.translation = (p + q) / 2
    b.cube(mat, m, (wide, tall, (q - p).length))


def tile_end(b, M, at, up, deep=0.045, r=0.075, wall=0.017, n=8):
    """The open end of a round tile at `at`: its rim, the hollow behind it and the mortar set `deep` back."""
    across = up.cross(Vector((0, 0, 1))).normalized()
    high = across.cross(up)
    ring = [[at + up * d + (across * math.cos(t) + high * math.sin(t)) * q for t in (2 * math.pi * k / n for k in range(n))] for q, d in ((r, deep), (r, 0.0), (r - wall, 0.0), (r - wall, deep - 0.003))]
    for one, two in zip(ring, ring[1:]):
        for k in range(n):
            b.quad(M["roof"], [one[k], one[(k + 1) % n], two[(k + 1) % n], two[k]])
    b.quad(M["mortar"], ring[3])


def slope(b, M, e0, e1, r1, r0, verges=(True, True), full=False, wall=0.0):
    """A slope of tiles from its eave e0-e1 up to r0-r1 (anticlockwise from above): round tiles at the eave (`full`: the whole way up, for a small roof), a row of tiles along each
    verge, and rafter ends under the eave when the wall stands `wall` in from it."""
    e0, e1, r0, r1 = (Vector(p) for p in (e0, e1, r0, r1))
    planhouse.slab(b, M, [e0, e1, r1, r0])
    lift = Vector((0, 0, 0.10))
    n = max(2, round((e1 - e0).length / TILE_WIDE))
    for k in range(n):
        s = (k + 0.5) / n
        foot, head = e0.lerp(e1, s) + lift, r0.lerp(r1, s) + lift
        up = (head - foot).normalized()
        b.tube(M["roof"], foot - up * 0.03, head if full else foot + up * 0.44, 0.075, n=8, r2=0.066)
        tile_end(b, M, foot - up * 0.07, up)
    for on, foot, head in ((verges[0], e0, r0), (verges[1], e1, r1)):
        m = max(1, round((head - foot).length / 0.42)) if on else 0
        for k in range(m):
            b.tube(M["roof"], foot.lerp(head, k / m) + lift * 1.15, foot.lerp(head, (k + 1.12) / m) + lift, 0.088, n=9, r2=0.074)
    if wall:
        long = (e1 - e0).length
        m = max(2, round(long / 0.6))
        for k in range(m + 1):
            s = (0.12 + k * (long - 0.24) / m) / long
            foot, head = e0.lerp(e1, s), r0.lerp(r1, s)
            up, down = (head - foot).normalized(), Vector((0, 0, -0.075))
            beam(b, M["timber"], foot + up * 0.09 + down, foot + up * (wall * 1.3 + 0.1) + down, 0.09, 0.12)


def caps(b, M, p, q):
    """The half-round caps along a ridge from p to q."""
    p, q = Vector(p) + Vector((0, 0, 0.11)), Vector(q) + Vector((0, 0, 0.11))
    n = max(1, round((q - p).length / 0.42))
    for k in range(n):
        b.tube(M["ridge"], p.lerp(q, k / n), p.lerp(q, min(1.0, (k + 1.1) / n)), 0.145, n=8, r2=0.12)


def ridge_of(half, eave, pitch, over):
    """The z of the ridge over a span of 2 `half`, its slopes starting at `eave` at the edge of the overhang."""
    return eave + (half + over) * math.tan(math.radians(pitch))


def gabled(h, rect, eave, pitch, over, along, openings=(), verge=0.32, ends=(True, True), start=None, more=()):
    """A body with a gabled roof: its walls in one piece up into the gables, the openings cut anywhere in them. `rect` (u0, u1, v0, v1) in the house's frame; `along`: the ridge along the
    front; `ends`: which gables stand free (at the low and the high end of the ridge) and have a verge and a raking band; `start`: the front slope starts at
    this u, beside a cross gable; `more`: other cutters. Returns the z of the ridge."""
    u0, u1, v0, v1 = rect
    half, long = ((v1 - v0) / 2, u1 - u0) if along else ((u1 - u0) / 2, v1 - v0)
    top = ridge_of(half, eave, pitch, over)
    local = Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, 0.0)) @ Matrix.Rotation(0.0 if along else math.pi / 2, 4, "Z")
    cuts = [(local @ Matrix.Translation((0, 0, top + 0.03)) @ Matrix.Rotation(s * math.radians(pitch), 4, "X") @ Matrix.Translation((0, 0, 10)) @ Matrix.Diagonal((40, 40, 20, 1)), 0.0)
            for s in (-1, 1)]
    walls(h, openings, (u0, u1, v0, v1, h.foot - 0.6, top + 0.5), more=cuts + list(more))
    b, M, L = kit.Builder(h.frame @ local), h.M, long / 2
    a, c = -L - (verge if ends[0] else 0.0), L + (verge if ends[1] else 0.0)
    first = a if start is None else start - (u0 + u1) / 2
    slope(b, M, (first, -half - over, eave), (c, -half - over, eave), (c, 0, top), (first, 0, top), (ends[0] and start is None, ends[1]), wall=over)
    slope(b, M, (c, half + over, eave), (a, half + over, eave), (a, 0, top), (c, 0, top), ends[::-1], wall=over)
    caps(b, M, (a - 0.04, 0, top), (c + 0.04, 0, top))
    fall, spring = Vector((0, 0, -0.13)), eave + over * math.tan(math.radians(pitch))
    for on, s in zip(ends, (-L - 0.03, L + 0.03)):                         # the raking band under each verge
        for t in (-1, 1) if on else ():
            if t < 0 and s < 0 and start is not None:
                continue
            beam(b, M["cornice"], Vector((s, t * half, spring)) + fall, Vector((s, 0, top)) + fall, 0.07, 0.17)
    b.objects(h.name("roof"))
    return top


def body(h, openings, verge=0.32):
    """The body of a house with the gabled roof the plan has for it (directions.py: eave, pitch, over, along) and its chimney. Returns the z of the ridge."""
    if h.chimney:
        chimney(h, h.chimney["u"], h.chimney["v"], h.chimney["side"], h.chimney["top"], cap="pots")
    return gabled(h, (h.u0, h.u1, 0.0, h.d), h.eave, h.pitch, h.over, h.along, openings, verge)


def small_roof(h, face, u0, u1, low, high, out, base=0.0, verge=0.14):
    """A roof of whole round tiles that leans on a wall: from `high` on the wall down to `low`, `out` before a wall that stands `base` before the face."""
    b = h.on(face, base)
    slope(b, h.M, (u0 - verge, -out, low), (u1 + verge, -out, low), (u1 + verge, 0.0, high), (u0 - verge, 0.0, high), full=True)
    b.box(h.M["cornice"], u0 - verge, u1 + verge, -0.05, 0.0, high + 0.06, high + 0.2)


def gablet(h, face, u, half, eave, out, pitch=38.0, over=0.24, base=0.0):
    """A little gable of its own over a gallery that reaches `out` from a wall: two slopes of round tiles from `eave` over the gallery of 2 `half` with its middle at u, its face boarded in the
    colour of the joinery. Returns the z of its ridge."""
    M, tilt = h.M, math.tan(math.radians(pitch))
    top, wall = ridge_of(half, eave, pitch, over), eave + over * tilt
    r = kit.Builder(h.frame @ h.matrix(face, base) @ Matrix.Translation((u, 0.0, 0.0)))
    slope(r, M, (-half - over, 0.0, eave), (-half - over, -out - 0.22, eave), (0, -out - 0.22, top), (0, 0.0, top), (False, True), full=True)
    slope(r, M, (half + over, -out - 0.22, eave), (half + over, 0.0, eave), (0, 0.0, top), (0, -out - 0.22, top), (True, False), full=True)
    caps(r, M, (0, -out - 0.26, top), (0, 0.0, top))
    r.quad(M["trim"], [(-half, 0.06 - out, eave - 0.05), (half, 0.06 - out, eave - 0.05), (half, 0.06 - out, wall), (0, 0.06 - out, top), (-half, 0.06 - out, wall)])
    for s in (-1, 1):
        beam(r, M["trim"], (s * half, 0.03 - out, wall - 0.10), (0, 0.03 - out, top - 0.10), 0.08, 0.13)
    r.box(M["trim"], -0.05, 0.05, -out, 0.06 - out, eave, top - 0.1)
    r.objects(h.name("gablet"))
    return top


# ---------------------------------------------------------------------------------------------------- timber galleries
def knee(b, M, u, top, out, drop, wide=0.14):
    """A curved bracket of timber under a gallery: a post on the wall, an arm under the floor and a brace that bends between them."""
    b.box(M["timber"], u - wide / 2, u + wide / 2, -0.11, 0.02, top - drop, top)
    b.box(M["timber"], u - wide / 2, u + wide / 2, -out, 0.0, top - 0.14, top)
    pts = [(-0.06 - (out - 0.16) * (1 - math.cos(a)), top - drop + 0.10 + (drop - 0.18) * math.sin(a)) for a in (math.pi / 2 * k / 5 for k in range(6))]
    for (va, za), (vc, zc) in zip(pts, pts[1:]):
        beam(b, M["timber"], (u, va, za), (u, vc, zc), wide * 0.8, 0.13)


def bars(b, M, u, z, w, high, v, grid):
    """The white bars of a window with nothing behind them: the eye goes into the room."""
    cols, rows = grid
    for k in range(cols + 1):
        x = u - w / 2 + 0.02 + k * (w - 0.04) / cols
        b.box(M["frame"], x - 0.02, x + 0.02, v - 0.03, v + 0.03, z, z + high)
    for k in range(rows + 1):
        y = z + 0.02 + k * (high - 0.04) / rows
        b.box(M["frame"], u - w / 2, u + w / 2, v - 0.03, v + 0.03, y - 0.02, y + 0.02)


def blind(b, M, u, z, w, high, v, grid):
    """A window with a light blind (or the milk glass of h.M["milk"]) behind its bars: a light of the house (directions.py) in front of it makes it glow in the evening."""
    b.box(M["milk" if "milk" in M else "blind"], u - w / 2, u + w / 2, v + 0.03, v + 0.04, z, z + high)
    bars(b, M, u, z, w, high, v, grid)


def lit_panes(b, M, u, z, w, high, v, grid):
    """A window whose panes are flat and lit from the room behind, for what is pressed against the glass."""
    cols, rows = grid
    b.box(M["lit"], u - w / 2, u + w / 2, v + 0.03, v + 0.04, z, z + high)
    for k in range(cols + 1):
        x = u - w / 2 + 0.02 + k * (w - 0.04) / cols
        b.box(M["frame"], x - 0.02, x + 0.02, v - 0.03, v + 0.03, z, z + high)
    for k in range(rows + 1):
        y = z + 0.02 + k * (high - 0.04) / rows
        b.box(M["frame"], u - w / 2, u + w / 2, v - 0.03, v + 0.03, y - 0.02, y + 0.02)


def bay_side(b, M, long, z0, z1, bays, glazed, grid):
    """One side of a gallery in a frame of its own (u from 0 to `long` as seen from outside, v 0 its outer face): posts, plate and rails; `glazed`: a panelled breast and panes of `grid`
    (across, up) over it, "lit" for lit_panes, "room" for bars without glass; else a rail of bars, and braces that round the head of each bay."""
    T, post = M["trim"], 0.11
    step = (long - post) / bays
    b.box(T, 0.0, long, 0.0, 0.12, z1 - 0.17, z1)
    b.box(T, 0.0, long, -0.03, 0.12, z0 - 0.03, z0 + 0.10)
    sill = z0 + (0.66 if glazed else 0.86)
    b.box(T, 0.0, long, -0.035, 0.12, sill - 0.05, sill + 0.03)
    for k in range(bays + 1):
        b.box(T, k * step, k * step + post, -0.01, 0.12, z0, z1)
    for k in range(bays):
        a, c = k * step + post, (k + 1) * step
        if glazed:
            b.box(T, a, c, 0.05, 0.09, z0, sill)
            b.box(T, a + 0.09, c - 0.09, 0.025, 0.05, z0 + 0.18, sill - 0.13)
            dict(lit=lit_panes, room=bars).get(glazed, glazing)(b, M, (a + c) / 2, sill + 0.03, c - a, z1 - 0.17 - sill - 0.03, 0.05, grid=grid)
        else:
            n = max(2, round((c - a) / 0.13))
            for i in range(1, n):
                x = a + (c - a) * i / n
                b.box(T, x - 0.02, x + 0.02, 0.03, 0.07, z0 + 0.08, sill - 0.04)
            r = min(0.34, (c - a) / 2)
            for x, s in ((a, 1), (c, -1)):                                     # the rounded head
                pts = [(x, z1 - 0.15)] + [(x + s * r * (1 - math.sin(t)), z1 - 0.17 - r * (1 - math.cos(t))) for t in (math.pi / 2 * i / 5 for i in range(6))]
                plate(b, T, pts, 0.02, 0.09)


def gallery(h, face, u0, u1, z0, z1, out, bays, glazed, base=0.0, grid=(2, 3), joists=True):
    """A storey of a gallery on a wall: its floor on joists, its front and its two returns (bay_side), a boarded ceiling. `base`: the wall stands so far before the face."""
    M, b = h.M, h.on(face, base)
    if glazed == "lit" and "lit" not in M:
        M["lit"] = h.material("lamp_glass_bay", (0.93, 0.84, 0.62))
    b.box(M["timber"], u0 + 0.02, u1 - 0.02, 0.02 - out, 0.02, z0 - 0.09, z0)
    b.box(M["timber"], u0 + 0.05, u1 - 0.05, 0.05 - out, 0.02, z1 - 0.05, z1)
    if joists:
        n = max(2, round((u1 - u0) / 0.5))
        for k in range(n + 1):
            u = u0 + 0.06 + (u1 - u0 - 0.12) * k / n
            b.box(M["timber"], u - 0.045, u + 0.045, -out - 0.07, 0.0, z0 - 0.21, z0 - 0.08)
    fm = h.frame @ h.matrix(face, base)
    for origin, turn, long, k in (((u0, -out, 0), 0.0, u1 - u0, bays), ((u0, 0, 0), -math.pi / 2, out, 1), ((u1, -out, 0), math.pi / 2, out, 1)):
        side = kit.Builder(fm @ Matrix.Translation(origin) @ Matrix.Rotation(turn, 4, "Z"))
        bay_side(side, M, long, z0, z1, k, glazed, grid)
        side.objects(h.name("gallery"))


# ---------------------------------------------------------------------------------------------------- the door as a place, the foot of a wall
def foot(h, face, a, c, gaps=(), high=0.40, base=0.0, low=-0.5):
    """The one stone base of a wall from u a to c: a row of large light stones, their tops uneven, 3 to 5 cm proud, open at the `gaps` (from, to)."""
    if "foot" not in h.M:
        h.M["foot"] = h.material("rubble_foot", RUBBLE)
    b, at = h.on(face, base), a
    for g0, g1 in sorted(gaps) + [(c, c)]:
        n = max(1, round((g0 - at) / 0.52)) if g0 - at > 0.08 else 0
        cuts = [at] + sorted(at + (g0 - at) * (k + h.rng.uniform(-0.22, 0.22)) / n for k in range(1, n)) + [g0]
        for x, y in zip(cuts, cuts[1:]) if n else ():
            top = high + h.rng.uniform(-0.07, 0.07)
            lean = h.rng.uniform(-0.025, 0.025)
            plate(b, h.M["foot"], [(x + 0.008, low), (y - 0.008, low), (y - 0.008, top + lean - 0.03), (y - 0.05, top + lean), (x + 0.05, top - lean), (x + 0.008, top - lean - 0.03)],
                  -h.rng.uniform(0.03, 0.05), 0.03)
        at = g1


def flags(h, u0, u1, deep, face="front", base=0.0):
    """Stone flags before a wall, in rows of unequal lengths."""
    if "flag" not in h.M:
        h.M["flag"] = h.material("stone_flag", FLAG)
    b, v, mat = h.on(face, base), -0.02, h.M["flag"]
    while v > -deep + 0.1:
        wide, u = h.rng.uniform(0.38, 0.5), u0 + h.rng.uniform(-0.25, 0.1)
        while u < u1:
            long = h.rng.uniform(0.5, 0.95)
            b.box(mat, u, u + long - 0.03, v - wide + 0.03, v, -0.2, 0.025 + h.rng.uniform(-0.006, 0.006))
            u += long
        v -= wide


def lamp(h, face, u, z, base=0.0):
    """A small lantern by a door on an iron arm."""
    b, M = h.on(face, base), h.M
    if "lamp" not in M:
        M["lamp"] = h.material("lamp_glass", kit.LAMP_GLASS)
    b.tube(M["iron"], (u, 0.0, z + 0.22), (u, -0.26, z + 0.30), 0.016, n=5)
    b.box(M["iron"], u - 0.05, u + 0.05, -0.02, 0.0, z + 0.12, z + 0.32)
    b.tube(M["lamp"], (u, -0.24, z - 0.02), (u, -0.24, z + 0.18), 0.065, n=6, r2=0.085)
    b.tube(M["iron"], (u, -0.24, z + 0.18), (u, -0.24, z + 0.29), 0.12, n=6, r2=0.02)
    b.tube(M["iron"], (u, -0.24, z - 0.05), (u, -0.24, z - 0.02), 0.075, n=6)


def hood(h, u, wide, low, out=0.8, face="front", base=0.0):
    """A little tiled roof over a door on two knees."""
    small_roof(h, face, u - wide / 2, u + wide / 2, low, low + out * 0.62, out, base, verge=0.08)
    for s in (-1, 1):
        knee(h.on(face, base), h.M, u + s * (wide / 2 - 0.12), low + 0.06, out - 0.12, 0.62, wide=0.09)


def entry(h, o, light=0.32):
    """A door and its one broad step."""
    door(h, o, light=light)
    h.on(o.face, o.out).box(h.M["step"], o.u - o.w / 2 - 0.3, o.u + o.w / 2 + 0.3, -0.31, 0.03, -0.2, o.z + 0.01)


def leaf(h, o, light=0.32, lit=False, step=True):
    """A door of one leaf: a frame round two upper panels and a lower one, 0.03 deep, a brass plate and handle; panes `light` high over it (`lit`: with a blind), its stone frame and one broad step."""
    b, M, v = h.on(o.face, o.out), h.M, o.depth - 0.10
    a, c, top = o.u - o.w / 2, o.u + o.w / 2, o.z + o.h - light
    (blind if lit else glazing)(b, M, o.u, top, o.w, light, v, grid=(3, 1))
    b.box(M["door"], a, c, v + 0.03, v + 0.07, o.z, top)
    s, m0, m1 = 0.12, o.z + 0.78, o.z + 0.95
    for u0, u1, z0, z1 in ((a, a + s, o.z, top), (c - s, c, o.z, top), (a + s, c - s, o.z, o.z + 0.2), (a + s, c - s, m0, m1), (a + s, c - s, top - 0.13, top), (o.u - 0.045, o.u + 0.045, m1, top - 0.13)):
        b.box(M["door"], u0, u1, v, v + 0.03, z0, z1)
    b.box(M["door"], a + s + 0.07, c - s - 0.07, v + 0.012, v + 0.03, o.z + 0.27, m0 - 0.07)
    b.box(M["brass"], c - 0.085, c - 0.035, v - 0.012, v, o.z + 0.93, o.z + 1.13)
    b.tube(M["brass"], (c - 0.06, v - 0.05, o.z + 1.05), (c - 0.06, v, o.z + 1.05), 0.013, n=6)
    b.tube(M["brass"], (c - 0.05, v - 0.05, o.z + 1.05), (c - 0.17, v - 0.05, o.z + 1.045), 0.013, n=6)
    frame(h, o, "stone", 0.16, 0.04)
    b.box(M["step"], a - 0.1, c + 0.1, -0.30, o.depth, o.z - 0.12, o.z + 0.02)
    if step:
        b.box(M["step"], a - 0.3, c + 0.3, -0.31, 0.03, -0.2, o.z + 0.01)


def arch_screen(h, o, v=0.12, base=0.16):
    """What stands in the shade of an arch at the ground (an Opening with `arch`, at least 1.6 wide): two leaves of boards, a pane to each side of them, a fanlight over them, a
    broad step `base` high, the ring of stone round it. `v`: how far the screen stands behind the wall's own face, not the opening's `out`."""
    b, M, half, spring = h.on(o.face), h.M, o.w / 2, o.spring
    leaf = half - 0.34
    kit.plank_doors(b, M, M["door"], o.u - leaf, o.u + leaf, v, base, spring + 0.12, h.rng)
    for s in (-1, 1):
        glazing(b, M, o.u + s * (half - 0.165), 0.75, 0.33, spring - 0.63, v, grid=(1, 2))
        b.box(M["trim"], *sorted((o.u + s * (leaf + 0.02), o.u + s * (half + 0.01))), v, v + 0.05, 0.1, 0.75)
        b.box(M["trim"], *sorted((o.u + s * (leaf - 0.01), o.u + s * (leaf + 0.06))), v - 0.05, v + 0.03, 0.1, spring + 0.12)
    b.box(M["trim"], o.u - half - 0.01, o.u + half + 0.01, v - 0.05, v + 0.03, spring + 0.10, spring + 0.20)
    fan = half - 0.20
    b.quad(M["glass"], [(u, v, z) for u, z in kit.arch_points(o.u, spring + 0.2, fan)])
    for a in (45, 90, 135):
        x, z = fan * math.cos(math.radians(a)), fan * math.sin(math.radians(a))
        b.tube(M["frame"], (o.u, v - 0.01, spring + 0.2), (o.u + x, v - 0.01, spring + 0.2 + z), 0.025, n=4)
    b.box(M["step"], o.u - half, o.u + half, -o.out - 0.02, 0.25, -0.2, base)
    frame(h, o, "stone")


# ---------------------------------------------------------------------------------------------------- stairs, balconies, loggias
def outside_stair(h, face, u0, u1, z, wide=1.0, landing=1.1, rail="iron", ground=0.0, out=0.0):
    """A stone stair along a wall, from u0 on the ground up to u1 at the height z (u1 < u0: it climbs to the left), and a landing `landing` long past u1; all of it solid down into
    the ground. `rail`: "iron", "wall" (a parapet of the wash that climbs with it) or None. It is drawn only: directions.py `solids` stops the body."""
    b, M = h.on(face, out), h.M
    n = max(2, int(round((z - ground) / 0.18)))
    go, rise, s = (u1 - u0) / n, (z - ground) / n, 1 if u1 > u0 else -1
    end = u1 + s * landing
    for k in range(n):
        a, c = sorted((u0 + go * k, u0 + go * (k + 1)))
        top = ground + rise * (k + 1)
        b.box(M["wash"], a, c, -wide, 0.0, ground - 0.4, top - 0.05)
        b.box(M["step"], a - 0.015, c + 0.015, -wide - 0.03, 0.0, top - 0.05, top)
    if landing:
        a, c = sorted((u1, end))
        b.box(M["wash"], a, c, -wide, 0.0, ground - 0.4, z - 0.06)
        b.box(M["step"], a - 0.015, c + 0.015, -wide - 0.03, 0.0, z - 0.06, z)
    if rail == "iron":
        v = 0.06 - wide
        posts = [(u0 + (u1 - u0) * f, v, ground + (z - ground) * f) for f in (0.02, 0.25, 0.5, 0.75, 1.0)] + ([(end - s * 0.06, v, z)] if landing else [])
        lines = [((u0, v, ground), (u1, v, z))] + ([((u1, v, z), (end, v, z)), ((end - s * 0.06, v, z), (end - s * 0.06, 0.0, z))] if landing else [])
        harbour.railing(b, M, posts, lines, 0.95)
    elif rail == "wall":
        line = [(u0, ground), (u1, z)] + ([(end, z)] if landing else [])
        plate(b, M["wash"], line + [(u, w + 0.85) for u, w in line[::-1]], -wide - 0.12, 0.0 - wide)
        for (ua, za), (uc, zc) in zip(line, line[1:]):
            b.tube(M["stone"], (ua, -wide - 0.06, za + 0.88), (uc, -wide - 0.06, zc + 0.88), 0.09, n=6)


def balcony(h, face, u0, u1, z, depth=0.8, kind="iron", out=0.0):
    """A balcony at the floor z, from u0 to u1: "iron" (kit.balcony: a stone slab, round bars, pots) or "timber" (boards on beams, a rail of square bars)."""
    b, M = h.on(face, out), h.M
    if kind == "iron":
        kit.balcony(b, M, u0, u1, z, depth)
        return
    for k in range(max(2, int(round((u1 - u0) / 0.8)) + 1)):                       # the beams out of the wall
        u = u0 + 0.1 + k * (u1 - u0 - 0.2) / max(1, int(round((u1 - u0) / 0.8)))
        b.box(M["timber"], u - 0.06, u + 0.06, -depth, 0.1, z - 0.2, z - 0.05)
    b.box(M["boards"], u0, u1, -depth - 0.04, 0.0, z - 0.05, z)
    v, top = 0.05 - depth, z + 0.95
    corners = [(u0 + 0.05, 0.0), (u0 + 0.05, v), (u1 - 0.05, v), (u1 - 0.05, 0.0)]
    for (ua, va), (uc, vc) in zip(corners, corners[1:]):
        for zz in (z + 0.1, top):
            b.box(M["timber"], min(ua, uc) - 0.035, max(ua, uc) + 0.035, min(va, vc) - 0.035, max(va, vc) + 0.035, zz - 0.035, zz + 0.035)
        n = max(1, int(math.hypot(uc - ua, vc - va) / 0.14))
        for k in range(n + 1):
            u, w = ua + (uc - ua) * k / n, va + (vc - va) * k / n
            b.box(M["timber"], u - 0.018, u + 0.018, w - 0.018, w + 0.018, z, top)


def loggia_openings(face, u, z, bays, bay=1.4, high=2.4, pier=0.35, depth=1.3, arch=True, out=0.0):
    """The openings of a loggia: `bays` of them, `bay` wide and `pier` apart, their middle at u, cut `depth` into the wall. They go to walls(), then to loggia()."""
    step = bay + pier
    return [Opening(face, "loggia", u + (k - (bays - 1) / 2) * step, z, bay, high, arch, depth, out) for k in range(bays)]


def loggia(h, openings, rail=True, back="glass"):
    """What stands in each opening of a loggia: a stone floor, an iron rail at the front, and at the back a glazed door ("glass"), a wooden one ("door") or nothing (None)."""
    M = h.M
    for o in openings:
        b = h.on(o.face, o.out)
        a, c = o.u - o.w / 2, o.u + o.w / 2
        b.box(M["step"], a, c, -0.05, o.depth, o.z - 0.1, o.z + 0.015)
        if rail:
            harbour.railing(b, M, [(a + k * (c - a) / 8, 0.1, o.z) for k in range(1, 8)], [((a, 0.1, o.z), (c, 0.1, o.z)), ((a, 0.1, o.z - 0.85), (c, 0.1, o.z - 0.85))], 0.95)
        w, high = min(0.95, o.w - 0.3), min(2.05, o.spring - o.z)
        if back == "glass":
            glazing(b, M, o.u, o.z + 0.02, w, high, o.depth - 0.04, grid=(2, 4))
        elif back == "door":
            b.box(M["door"], o.u - w / 2, o.u + w / 2, o.depth - 0.06, o.depth, o.z, o.z + high)


# ---------------------------------------------------------------------------------------------------- the court before the house
def pergola(h, rect, top, posts="timber", vine=None, floor=0.0):
    """A pergola over `rect` (u0, u1, v0, v1 of the house's frame; v < 0 is the court), its beams at `top`: "timber" posts or white "pillars" at its corners (none at a corner that lies
    in the wall, v > -0.2), two beams, slats across; `vine`: a plant on its outer edge (land.FLOWERS kinds: "curtain", "ivyfall")."""
    u0, u1, v0, v1 = rect
    b, M = h.on("house"), h.M
    for u in (u0 + 0.12, u1 - 0.12):
        for v in (v0 + 0.12, v1 - 0.12):
            if v > -0.2:
                continue
            if posts == "timber":
                b.box(M["timber"], u - 0.07, u + 0.07, v - 0.07, v + 0.07, floor - 0.2, top)
            else:
                b.box(M["wash"], u - 0.17, u + 0.17, v - 0.17, v + 0.17, floor - 0.2, top - 0.08)
                b.box(M["stone"], u - 0.21, u + 0.21, v - 0.21, v + 0.21, top - 0.08, top)
    for v in (v0 + 0.12, v1 - 0.12):
        b.box(M["timber"], u0 - 0.15, u1 + 0.15, v - 0.06, v + 0.06, top, top + 0.15)
    n = max(2, int(round((u1 - u0) / 0.45)))
    for k in range(n + 1):
        u = u0 + k * (u1 - u0) / n
        b.box(M["timber"], u - 0.035, u + 0.035, v0 - 0.2, v1, top + 0.15, top + 0.24)
    if vine:
        for k in range(max(1, int((u1 - u0) / 1.6))):
            b.plant(vine, u0 + 0.9 + k * 1.6, v0, top + 0.25)


def bench(h, face, u, wide=1.4, kind="stone", z=0.0, out=0.0):
    """A bench against a wall: "stone" (a slab on two blocks), "wash" (built of the wall itself, a stone slab on it) or "slats" (kit.bench)."""
    b, M, a, c = h.on(face, out), h.M, u - wide / 2, u + wide / 2
    if kind == "slats":
        kit.bench(b, M, u, -0.3, z, 0.0, wide)
        return
    if kind == "wash":
        b.box(M["wash"], a + 0.03, c - 0.03, -0.42, 0.0, z - 0.2, z + 0.4)
    else:
        for x in (a + 0.12, c - 0.32):
            b.box(M["stone"], x, x + 0.2, -0.36, -0.04, z - 0.2, z + 0.4)
    b.box(M["stone"], a, c, -0.46, 0.0, z + 0.4, z + 0.48)


# ---------------------------------------------------------------------------------------------------- free shapes
def pot(h, u, out=0.0, size=0.8, z=0.0, wide=1.0):
    """A clay pot of geraniums at the foot of the front or at the height z, less than 0.3 m deep."""
    b = h.on("front", out)
    b.tube(h.M["pot"], (u, -0.18, z - 0.02), (u, -0.18, z + 0.26 * wide), 0.095 * wide, n=10, r2=0.135 * wide)
    b.tube(h.M["pot"], (u, -0.18, z + 0.24 * wide), (u, -0.18, z + 0.30 * wide), 0.15 * wide, n=10)
    b.plant("geranium", u, -0.18, z + 0.30 * wide, size)


def rail(b, M, u, w, z, high=0.5):
    """A low iron rail before a tall window."""
    a, c, v = u - w / 2 - 0.05, u + w / 2 + 0.05, -0.12
    for zz in (z + 0.05, z + high):
        b.tube(M["iron"], (a, v, zz), (c, v, zz), 0.017, n=5)
        for x in (a, c):
            b.tube(M["iron"], (x, v, zz), (x, 0.02, zz), 0.017, n=5)
    for k in range(1, 7):
        x = a + (c - a) * k / 7
        b.tube(M["iron"], (x, v, z + 0.05), (x, v, z + high), 0.010, n=4)


def stool(b, M, u, v, high=0.42):
    """A three-legged stool."""
    b.tube(M["bench"], (u, v, high - 0.04), (u, v, high), 0.15, n=10)
    for t in (0.4, 2.5, 4.6):
        b.tube(M["bench"], (u + 0.15 * math.cos(t), v + 0.13 * math.sin(t), -0.05), (u + 0.09 * math.cos(t), v + 0.09 * math.sin(t), high - 0.03), 0.018, n=5)


def prism(b, mat, outline, z0, z1):
    """An upright solid over an outline of (u, v) points, anticlockwise from above, from z0 to z1: a round corner, a bay, a slanting wall."""
    n = len(outline)
    b.quad(mat, [(u, v, z1) for u, v in outline])
    b.quad(mat, [(u, v, z0) for u, v in outline[::-1]])
    for k in range(n):
        p, q = outline[k], outline[(k + 1) % n]
        b.quad(mat, [(*p, z0), (*q, z0), (*q, z1), (*p, z1)])


def plate(b, mat, outline, v0, v1):
    """A solid with an outline of (u, z) points, in either order, from v0 (outside) to v1: a stepped gable, a curved parapet, a bracket."""
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(outline, list(outline[1:]) + [outline[0]]))
    pts = list(outline) if area > 0 else list(outline)[::-1]
    b.quad(mat, [(u, v0, z) for u, z in pts])
    b.quad(mat, [(u, v1, z) for u, z in pts[::-1]])
    for p, q in zip(pts, pts[1:] + pts[:1]):
        b.quad(mat, [(q[0], v0, q[1]), (p[0], v0, p[1]), (p[0], v1, p[1]), (q[0], v1, q[1])])


def mesh(h, mat, verts, faces, smooth=False, face="house", bevel=0.0):
    """Any mesh, from its points (u, v, z in the frame of `face`) and its faces (indices, anticlockwise from outside), as an object of its own; returned, so modifiers can be added
    (the exporter applies them). Every other object put into the scene goes into the piece too, if its material comes from h.material or h.M."""
    me = bpy.data.meshes.new(h.name("mesh"))
    me.from_pydata([Vector(p) for p in verts], [], faces)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(me.name, me)
    ob.matrix_world = h.frame @ h.matrix(face)
    bpy.context.scene.collection.objects.link(ob)
    if bevel:
        mod = ob.modifiers.new("soft", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
    return ob
