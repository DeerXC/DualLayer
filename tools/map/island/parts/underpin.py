"""What carries a building out over a cliff (docs/DESIGN.md 7.13, spec.UNDERPIN): piers of masonry that stand on the rock or the ground, or rake back to the rock where a way runs under them, and arches between them, of the family of the arches under
the lighthouse's stair. It stands where the rock ends behind the outer wall of the building and a way runs under the cliff, so that the rock itself cannot come out to the wall.
The rule `borne` of the audit of sense (island/borne.py) finds the places."""
import math

from .. import spec
from .beacon import PALE, STONE
from .blocks import tone


def underpin(mesh):
    """Every row of spec.UNDERPIN."""
    for row in spec.UNDERPIN['rows']:
        (x, y), turn = row['at'], math.radians(row['turn'])
        ca, sa = math.cos(turn), math.sin(turn)
        under_wall(mesh, row, lambda u, v, z: (x + u * ca - v * sa, y + u * sa + v * ca, z))


def under_wall(mesh, row, at):
    """The piers and the arches under one wall; `at(u, v, z)` is a point u along the wall, v back into the rock, at a height."""
    top, back = row['top'], row['deep']
    stone, dark = tone(STONE, 0.95), tone(STONE, 0.6)
    openings = [(u0, u1) for (_, u0, _), (u1, _, _) in zip(row['piers'], row['piers'][1:])]

    def block(u0, u1, v, z0, z1, front, under):
        """A block from v back into the rock: its front, its two sides and its underside; the rock and the block over it hide the rest."""
        mesh.quad(at(u0, v, z0), at(u1, v, z0), at(u1, v, z1), at(u0, v, z1), front, 0, 0.8)
        mesh.quad(at(u0, back, z0), at(u0, v, z0), at(u0, v, z1), at(u0, back, z1), front, 0, 0.8)
        mesh.quad(at(u1, v, z0), at(u1, back, z0), at(u1, back, z1), at(u1, v, z1), front, 0, 0.8)
        mesh.quad(at(u0, back, z0), at(u1, back, z0), at(u1, v, z0), at(u0, v, z0), under, 0, 0.8)

    with mesh.part('masonry'):
        for u0, u1, plain in row['piers']:
            foot = top - plain
            block(u0, u1, 0.0, foot, top, stone, dark)
            if row['rake'] is None:
                continue
            inward, down = row['rake']
            low = foot - down
            mesh.quad(at(u0, inward, low), at(u1, inward, low), at(u1, 0.0, foot), at(u0, 0.0, foot), stone, 0, 0.8)              # the rake
            mesh.quad(at(u0, back, low), at(u0, inward, low), at(u0, 0.0, foot), at(u0, back, foot), stone, 0, 0.8)               # and its two sides
            mesh.quad(at(u1, inward, low), at(u1, back, low), at(u1, back, foot), at(u1, 0.0, foot), stone, 0, 0.8)
            mesh.quad(at(u0, back, low), at(u1, back, low), at(u1, inward, low), at(u0, inward, low), dark, 0, 0.8)
        for u0, u1 in openings:
            mid, r = 0.5 * (u0 + u1), 0.5 * (u1 - u0)
            spring = top - spec.UNDERPIN['crown'] - r
            curve = [(mid - r * math.cos(math.pi * k / 12), spring + r * math.sin(math.pi * k / 12)) for k in range(13)]
            for (a, za), (b, zb) in zip(curve, curve[1:]):
                mesh.quad(at(a, 0.0, za), at(b, 0.0, zb), at(b, 0.0, top), at(a, 0.0, top), stone, 0, 0.8)          # the wall over the arch
                mesh.quad(at(a, back, za), at(b, back, zb), at(b, 0.0, zb), at(a, 0.0, za), dark, 0, 0.8)           # and its vault, back to the rock
    with mesh.part('stone', False):
        for u0, u1 in openings:
            voussoirs(mesh, at, 0.5 * (u0 + u1), 0.5 * (u1 - u0), top - spec.UNDERPIN['crown'] - 0.5 * (u1 - u0))
        high, out = row['course']
        block(row['along'][0] - out, row['along'][1] + out, -out, top - high, top, PALE, tone(PALE, 0.8))
        u0, u1 = row['along'][0] - out, row['along'][1] + out
        mesh.quad(at(u0, -out, top), at(u1, -out, top), at(u1, 0.0, top), at(u0, 0.0, top), PALE, 0, 0.8)            # its upper edge


def voussoirs(mesh, at, mid, r, spring, out=0.04, stones=9):
    """The ring of stones round an arch, `out` metres before the wall."""
    wide = r + spec.UNDERPIN['ring']
    on = lambda q, t, v: at(mid - q * math.cos(t), v, spring + q * math.sin(t))
    for k in range(stones):
        t0, t1 = math.pi * k / stones, math.pi * (k + 1) / stones
        col = tone(PALE, 0.94 + 0.06 * (k % 2))
        mesh.quad(on(r, t0, -out), on(r, t1, -out), on(wide, t1, -out), on(wide, t0, -out), col, 0, 0.8)
        mesh.quad(on(wide, t0, -out), on(wide, t1, -out), on(wide, t1, 0.0), on(wide, t0, 0.0), col, 0, 0.8)
        mesh.quad(on(r, t0, 0.0), on(r, t1, 0.0), on(r, t1, -out), on(r, t0, -out), col, 0, 0.8)
