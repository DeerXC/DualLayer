"""The plan of the map (M) of both moments: a class for each cell of 1 m (water, cliff, building, street).
"""
import math

import numpy as np

import dlt
from island import spec, terrain as T

FLOOR_WAYS = ("pier", "slip", "shedroof", "church_in", "hallin")      # the ways whose floor is a solid (a deck, a roof, a room): they are streets on the plan, though a solid is a building


def plan_of(t, V, kinds, moments, rock, cell=1.0, box=(-80.0, -70.0, 80.0, 60.0)):
    """The plan of both moments for the map (M): a class for each cell. Water is the sea, a cliff is ground steeper than 53 degrees, a building is a solid with a face that looks up; the pier, the slip, the roofs of the sheds and the rooms
    that are ways are streets in the moments they are open in (the pier as far as B has it). The highest surface of a cell decides, but for those. The faces of
    the cliffs (`rock`, a flag for each triangle: parts/cliffs.py) are solids, but are the ground's: their cells are read from the height field as the ground's are."""
    x0, z0, x1, z1 = box
    nx, nz = int(math.ceil((x1 - x0) / cell)), int(math.ceil((z1 - z0) / cell))
    sheets = [np.zeros((nz, nx), np.uint8), np.zeros((nz, nx), np.uint8)]
    gx = x0 + (np.arange(nx) + 0.5) * cell; gz = z0 + (np.arange(nz) + 0.5) * cell
    H = t["Hc"]
    ix = np.clip(((gx - T.X0) / T.RES).astype(int), 0, T.NX - 1); iy = np.clip(((gz - T.Y0) / T.RES).astype(int), 0, T.NY - 1)
    h = H[np.ix_(iy, ix)]
    gy_, gx_ = np.gradient(H, T.RES)
    slope = np.hypot(gx_, gy_)[np.ix_(iy, ix)]
    ground_class = np.where(h < 0.0, dlt.PLAN_WATER, np.where(slope > 1.33, dlt.PLAN_CLIFF, np.where(t["paved"][np.ix_(iy, ix)] | t["stairm"][np.ix_(iy, ix)], dlt.PLAN_STREET, dlt.PLAN_EMPTY)))
    for s in sheets:
        s[:] = ground_class
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ny = np.abs(n[:, 1]) / np.maximum(ln, 1e-12)
    solid = np.isin(kinds, (dlt.SOLID, dlt.COLLIDER)) & (ny > 0.25) & (ln > 1e-9) & ~rock       # a collider is the solid of a piece that art draws
    order = np.argsort(V[:, :, 1].mean(axis=1), kind="stable")                         # the highest surface of a cell is the one the map shows
    for i in order[solid[order]]:
        p = V[i][:, [0, 2]]
        lo, hi = p.min(axis=0), p.max(axis=0)
        i0, i1 = max(int((lo[0] - x0) // cell), 0), min(int((hi[0] - x0) // cell), nx - 1)
        j0, j1 = max(int((lo[1] - z0) // cell), 0), min(int((hi[1] - z0) // cell), nz - 1)
        if i1 < i0 or j1 < j0:
            continue
        px, pz = np.meshgrid(x0 + (np.arange(i0, i1 + 1) + 0.5) * cell, z0 + (np.arange(j0, j1 + 1) + 0.5) * cell)
        d = (p[1][1] - p[2][1]) * (p[0][0] - p[2][0]) + (p[2][0] - p[1][0]) * (p[0][1] - p[2][1])
        if abs(d) < 1e-9:
            continue
        u = ((p[1][1] - p[2][1]) * (px - p[2][0]) + (p[2][0] - p[1][0]) * (pz - p[2][1])) / d
        v = ((p[2][1] - p[0][1]) * (px - p[2][0]) + (p[0][0] - p[2][0]) * (pz - p[2][1])) / d
        inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.0 + 1e-6)
        if not inside.any() and (hi - lo).max() <= cell:                                 # a triangle smaller than a cell: its cell
            inside[min(int(((lo[1] + hi[1]) / 2 - z0) // cell) - j0, j1 - j0), min(int(((lo[0] + hi[0]) / 2 - x0) // cell) - i0, i1 - i0)] = True
        for w, sheet in ((dlt.A, sheets[0]), (dlt.B, sheets[1])):
            if moments[i] & w:
                sheet[j0:j1 + 1, i0:i1 + 1][inside] = dlt.PLAN_BUILDING
    for w in t["ways"]:
        if w["id"] not in FLOOR_WAYS:
            continue
        for moment, sheet in (("A", sheets[0]), ("B", sheets[1])):
            if moment not in w["open"]:
                continue
            line = w["p"]
            if w["id"] == "pier" and moment == "B":
                line = line[:int((spec.PIER_LEN - spec.PIER_GAP) / 0.5)]
            r = w["w"] / 2
            for x, y in line[::2]:
                i0, i1 = int((x - r - x0) // cell), int((x + r - x0) // cell)
                j0, j1 = int((y - r - z0) // cell), int((y + r - z0) // cell)
                sheet[max(j0, 0):max(min(j1 + 1, nz), 0), max(i0, 0):max(min(i1 + 1, nx), 0)] = dlt.PLAN_STREET
    return cell, x0, z0, nx, nz, sheets[0], sheets[1]
