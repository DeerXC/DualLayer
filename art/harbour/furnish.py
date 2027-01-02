"""The pen that draws the furniture of the rooms (tools/map/island/furniture.py, DESIGN 6.9 One set of furniture) into a piece made by hand: the frame of the generator (goods.At) over a
kit.Builder. Each role and colour becomes a material of the piece, `name` in its name; the edges of a box are worn off, which the generator's are not.
"""
import math

from mathutils import Matrix, Vector

import kit
from island.parts import goods

# the start of a material's name that the cooker reads as the role (tools/map/town/art.py ROLE_OF)
START = {"wood": "timber", "trim": "trim", "cloth": "cloth", "iron": "iron", "lit": "lamp_glass", "glass": "glass", "sheet": "trim"}   # a sheet is thin and lies flat: it takes no occlusion map, whose texels are a tenth of it wide and drew an oval on it
SOFT = 0.012         # UNITS: metres worn off the edge of a board: it catches a line of light


class Pen(goods.At):
    """goods.At whose mesh is a Builder: at `o` in the Builder's frame, turned by `ang`."""

    def __init__(self, b, name, o, ang=0.0, tilt=0.0, axes=None, made=None):
        super().__init__(b, o, ang, tilt, axes)
        self.name, self.made = name, {} if made is None else made

    def sub(self, u, v, w, ang=0.0, tilt=0.0):
        return Pen(self.mesh, self.name, self.pt(u, v, w), ang, tilt, self.axes, self.made)

    def material(self, role, colour):
        key = (role, *(round(c, 3) for c in colour))
        if key not in self.made:
            self.made[key] = kit.flat("%s_%s_%02x%02x%02x" % (START[role], self.name, *(round(255 * c) for c in key[1:])), key[1:])
            if role == "sheet":
                self.made[key].name += "_sheet"
                self.made[key]["occlusion"] = False
        return self.made[key]

    def quad(self, role, a, b, c, d, col):
        self.mesh.quad(self.material(role, col), [Vector(self.pt(*p)) for p in (a, b, c, d)])

    def tri(self, role, a, b, c, col):
        self.mesh.quad(self.material(role, col), [Vector(self.pt(*p)) for p in (a, b, c)])

    def box(self, role, u0, u1, v0, v1, w0, w1, col):
        turn = Matrix([[*row, 0.0] for row in self.axes.tolist()] + [[0.0, 0.0, 0.0, 1.0]])
        middle = Matrix.Translation(self.pt(0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.5 * (w0 + w1)))
        soft, self.mesh.soft = self.mesh.soft, SOFT
        self.mesh.cube(self.material(role, col), middle @ turn, (u1 - u0, v1 - v0, w1 - w0))
        self.mesh.soft = soft

    def bar(self, role, a, b, r, col, n=5, r1=None):
        self.mesh.tube(self.material(role, col), self.pt(*a), self.pt(*b), r, n=n, r2=r1)

    def line(self, role, points, r, col, n=5):
        for p, q in zip(points, points[1:]):
            self.bar(role, p, q, r, col, n=n)
        for p in points[1:-1]:                                              # a ball in each bend: two tubes that meet at an angle leave a notch
            self.mesh.sphere(self.material(role, col), self.pt(*p), r, subdiv=1)


def round_names(pen):
    """The materials whose faces are drawn smooth: what is turned or lies soft."""
    return tuple(m.name for (role, *_), m in pen.made.items() if role == "trim")
