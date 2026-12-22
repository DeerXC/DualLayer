"""The grass of the town file (DESIGN 6.13): the tufts of island/parts/grass.py as the rows that the game uploads (dlt.GRASS_TUFT, src/render/Grass.h).
"""
import math

import numpy as np

import dlt

RADIUS = 0.25            # metres: KEEP IN SYNC: src/render/Grass.h kGrassRadius


def grass_of(tufts):
    """(how many tufts each square has, the rows) of a Tufts, which is sorted by square and order. The island's y is the game's z, so an angle from east toward north stays."""
    n = len(tufts.foot)
    rows = np.zeros(n, dlt.GRASS_TUFT)
    if not n:
        return np.zeros(0, np.uint32), rows
    rows["foot"], rows["height"] = tufts.foot[:, [0, 2, 1]], tufts.height
    rows["normal"], rows["tone"] = np.rint(127 * tufts.normal[:, [0, 2, 1]]), np.rint(127 * tufts.tone)
    rows["facing"] = np.rint(tufts.facing / (2 * math.pi) * 256).astype(int) % 256
    rows["lean"], rows["radius"], rows["order"] = (np.rint(255 * np.clip(v, 0.0, 1.0)) for v in (tufts.lean, tufts.radius / RADIUS, tufts.order))
    rows["seed"] = tufts.seed | np.where(tufts.ears, dlt.GRASS_EARS, 0) | np.where(tufts.bed, dlt.GRASS_BED, 0) | np.where(tufts.wild, dlt.GRASS_WILD, 0)
    starts = np.flatnonzero(np.r_[True, (np.diff(tufts.square, axis=0) != 0).any(axis=1)])
    return np.diff(np.r_[starts, n]).astype(np.uint32), rows
