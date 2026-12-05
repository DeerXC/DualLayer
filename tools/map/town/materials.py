"""The materials of the town file: a role and a colour of A make one; B is what the moon makes of A (docs/CONVENTIONS.md: one palette, B derived).
"""
import numpy as np

from island import mesh as M

# the colour of what a thing is made of (sRGB in A); in B it is what the moon makes of it, unless it has a colour of its own
THING_COLOURS = {"crate": ((0.62, 0.44, 0.24), None), "stone": ((0.72, 0.66, 0.56), None), "paper": ((0.93, 0.90, 0.80), None), "keeper": ((0.35, 0.38, 0.52), None),
                 "iron": ((0.24, 0.22, 0.21), None), "wreck": ((0.34, 0.26, 0.19), (0.30, 0.23, 0.17)), "boat": ((0.60, 0.36, 0.22), None), "wood": ((0.52, 0.37, 0.22), None),
                 "mark": ((0.96, 0.86, 0.55), (0.74, 0.70, 0.50)),
                 "block": ((0.76, 0.70, 0.60), None), "rubble": ((0.58, 0.54, 0.48), (0.30, 0.31, 0.34)), "slats": ((0.5, 0.36, 0.22), (0.2, 0.18, 0.17)), "stain": ((0.3, 0.22, 0.16), (0.08, 0.08, 0.1)),
                 "plank": ((0.80, 0.68, 0.50), None), "tar": ((0.14, 0.12, 0.11), None),
                 "pot": ((0.72, 0.42, 0.28), None), "box": ((0.42, 0.3, 0.2), None), "olive": ((0.36, 0.28, 0.2), None), "leaves": ((0.46, 0.56, 0.34), None),
                 "cleat": ((0.86, 0.66, 0.22), (0.50, 0.42, 0.22)), "rope": ((0.20, 0.15, 0.10), (0.12, 0.11, 0.10)), "wheel": ((0.86, 0.66, 0.22), (0.46, 0.40, 0.24)),
                 "lamp": ((1.0, 0.78, 0.44), (1.0, 0.78, 0.44), False, True)}      # the fourth and fifth numbers of a colour: it shines in A, in B


def moon(a):
    """What the moon makes of a colour of A: darker, bluer, a little of the sky in it."""
    a = np.asarray(a, float)
    return tuple(np.clip(a * 0.52 + np.array([0.02, 0.06, 0.15]) * 0.9 + 0.12 * np.array([0.0, 0.05, 0.12]), 0.0, 1.0))


class Materials:
    """The materials of the file: a role and a colour of A make one (the colour is rounded, so that the cells of the ground and the plasters of the houses are a few hundred)."""

    def __init__(self, out):
        self.out = out
        self.count = {}

    def many(self, roles, cols, step=M.COLOUR_STEP):
        """The material index for each (role, colour) row, made as needed."""
        key = np.concatenate([np.asarray(roles, np.int64)[:, None], np.rint(np.asarray(cols, float) / step).astype(np.int64)], axis=1)
        uniq, inv = np.unique(key, axis=0, return_inverse=True)
        made = []
        for row in uniq:
            role = M.ROLES[row[0]]
            n = self.count[role] = self.count.get(role, 0) + 1
            a = tuple(float(c) for c in np.clip(row[1:] * step, 0, 1))
            lit = role == "lit"
            made.append(self.out.add_material("%s %d" % (role, n), a, a if lit else moon(a), lit, lit))
        return np.asarray(made, np.uint16)[inv.reshape(-1)]

    def plain(self, name, a, b=None):
        return self.out.add_material(name, a, b or moon(a))

    def thing(self, name):
        a, b, *shines = THING_COLOURS[name]
        return self.out.add_material(name, a, b or moon(a), *(shines or (False, False)))
