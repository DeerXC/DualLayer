"""bake.py - writes data/close.dlc, the meshes of the things that are seen from close by (docs/DESIGN.md 6.14; things.py makes them):

    python art/close/bake.py            the whole file

The town file names a mesh by its place in this file (tools/map/island/parts/pieces.py), so the town is built again after it. Needs Pillow, numpy, scipy and
scikit-image; the game and the map read only the file.
Format (little-endian): "DLC1", the count of pieces (u32); each piece: its name (24 bytes, zeros after it), its count of runs (u32); each run, one colour of the piece:
the colour (3 floats, sRGB), the counts of vertices and triangles (u32), the vertices (place and normal, 6 floats, in the game's axes: x, y up, z), the corners (u32).
KEEP IN SYNC: src/render/ClosePieces.h."""
import pathlib
import struct

import numpy as np

import things

OUT = pathlib.Path(__file__).resolve().parents[2] / "data" / "close.dlc"


def run_of(parts):
    """The vertices and corners of one colour: corners that are the same in place and normal are one vertex."""
    V = np.vstack([v.reshape(-1, 3) for v, _n in parts])
    N = np.vstack([n.reshape(-1, 3) for _v, n in parts])
    both = np.hstack([np.round(V, 6), np.round(N, 3)])
    _, first, corners = np.unique(both, axis=0, return_index=True, return_inverse=True)
    rows = both[first][:, [0, 2, 1, 3, 5, 4]].astype("<f4")             # z up becomes y up: the axes of the other hand
    return rows, corners.reshape(-1, 3)[:, ::-1].astype("<u4")          # and a front face runs the other way round


def main():
    out, triangles = [b"DLC1", struct.pack("<I", len(things.MAKE))], 0
    for name, make in things.MAKE.items():
        piece = make()
        out.append(struct.pack("<24sI", name.encode(), len(piece.runs)))
        for colour, parts in piece.runs.items():
            rows, corners = run_of(parts)
            triangles += len(corners)
            out += [struct.pack("<3f2I", *colour, len(rows), len(corners)), rows.tobytes(), corners.tobytes()]
    data = b"".join(out)
    OUT.write_bytes(data)
    print("%s: %d pieces, %d triangles, %.2f MB" % (OUT.name, len(things.MAKE), triangles, len(data) / 1e6))


if __name__ == "__main__":
    main()
