"""The things that are seen from close by (docs/DESIGN.md 6.14) as parts of a look: a mesh of data/close.dlc, which art/close/bake.py writes, in place of a cube. A part has one colour,
so a thing has a part for each of its colours."""
import functools
import math
import pathlib
import struct

FILE = pathlib.Path(__file__).resolve().parents[4] / "data" / "close.dlc"
FIRST = 3                      # the shape of a part: 0 cube, 1 sphere, 2 cylinder, from here on the meshes of the file in its order. KEEP IN SYNC: src/scene/ThingLooks.h kFirstPiece


@functools.lru_cache(maxsize=None)
def close_meshes():
    """{name of a thing: [(shape, colour)]} of the file."""
    data, out, at, shape = FILE.read_bytes(), {}, 8, FIRST
    if data[:4] != b"DLC1":
        raise SystemExit("%s: not a file of art/close/bake.py" % FILE)
    for _ in range(struct.unpack_from("<I", data, 4)[0]):
        name, count = struct.unpack_from("<24sI", data, at)
        at += 28
        row = out.setdefault(name.rstrip(b"\0").decode(), [])
        for _run in range(count):
            r, g, b, vertices, triangles = struct.unpack_from("<3f2I", data, at)
            at += 20 + 24 * vertices + 12 * triangles
            row.append((shape, (r, g, b)))
            shape += 1
    return out


def count():
    """How many meshes the file has."""
    return sum(map(len, close_meshes().values()))


def close_look(name, at=(0.0, 0.0, 0.0), yaw=0.0, glow=0.0, tilt=0.0):
    """The thing `name` of the file as parts of a look, its middle at `at` in the frame of the box, turned by yaw, after a tilt round its own x (radians)."""
    return [(shape, tuple(map(float, at)), (1.0, 1.0, 1.0), yaw, tilt, colour, glow) for shape, colour in close_meshes()[name]]


def beside(box, turn, at):
    """The place `at` (plan axes) in the frame of a box with its middle at `box`, turned by `turn`."""
    dx, dy = at[0] - box[0], at[1] - box[1]
    ca, sa = math.cos(turn), math.sin(turn)
    return dx * ca + dy * sa, dy * ca - dx * sa, at[2] - box[2]
