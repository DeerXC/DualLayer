"""The rock of the island from the plan to the files that the town reads (docs/DESIGN.md 7.13, docs/BUILD.md): python art/rock/make.py

    plan.py   what the ground is and where the blocks stand      field.py, tile.py   each tile of 12 m shaped by itself, two at a time; one whose ground has not changed is kept
    weld.py   the tiles as one mesh                              low.py (Blender)    thinned and unfolded       bake.py   its maps

After a change of the ground, a way or a wall run it again, then python tools/dlmap.py build.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from common import ROOT, WIDE, WORK, Plan

HERE = ROOT / 'art' / 'rock'


def run(*command):
    subprocess.run([str(c) for c in command], cwd=ROOT, check=True)


def tiles(D):
    """The corners of the tiles that a block stands in or beside."""
    b = D.blocks
    side = np.c_[-b[:, 3], b[:, 2]] * b[:, 6:7] / 2
    row, col = np.nonzero(D.steep)
    points = np.concatenate([np.c_[D.X0 + col * D.RES, D.Y0 + row * D.RES], b[:, :2], b[:, :2] - b[:, 2:4] * b[:, 7:8] / 2, b[:, :2] + side, b[:, :2] - side])
    corners = np.unique(np.floor(points / WIDE) * WIDE, axis=0)
    return [c for c in corners.tolist() if (abs(b[:, :2] - np.array(c) - WIDE / 2) < WIDE / 2 + 4).all(1).any()]


if __name__ == '__main__':
    run(sys.executable, HERE / 'plan.py')
    wanted = tiles(Plan())
    for folder in WORK.glob('tile_*'):                     # a tile that holds no rock any more
        if [float(q) for q in folder.name.split('_')[1:]] not in wanted:
            (folder / 'fine.npz').unlink(missing_ok=True)
            (folder / 'surface.npz').unlink(missing_ok=True)
            (folder / 'key').unlink(missing_ok=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda c: run(sys.executable, HERE / 'tile.py', *c), wanted))
    run(sys.executable, HERE / 'weld.py')
    run('powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ROOT / 'tools' / 'blender.ps1', '-Script', 'art/rock/low.py')
    run(sys.executable, HERE / 'bake.py')
