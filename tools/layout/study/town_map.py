"""town_map.py - the plan of the whole map drawn from its data (docs/DESIGN.md 7.16): `town_plan.png` (the places, the ways, the loops, the one-way drops, the ways of one moment, the sights)
and `town_levels.png` (the same places by height: one column for each district). The data and the checks are in map_graph.py; a change of the plan is a change of a line there and a picture
a few seconds later. The pictures need no model and no renderer: NumPy and matplotlib only. Not the game, and the positions are the plan's.

    python tools/layout/study/town_map.py [--out DIR]       draws the two sheets, prints the numbers and the checks of the plan (exit code 1 when one fails)
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import map_graph as mg  # noqa: E402

COLOUR = {"SF": "#2f6f9f", "W": "#2f8f4f", "E": "#a06a1c", "N": "#7a4fa0", "R": "#6a5a46"}
WALL = [(60, -62.5), (60, -50), (88, -22), (96, 12), (88, 38), (62, 58), (30, 64), (36, 78), (32, 98), (12, 106), (-6, 98), (-10, 74), (-20, 65), (-52, 58), (-74, 38), (-88, 10), (-88, -30), (-58, -56), (-58, -62.5)]
MARK = {"hub": ("o", 14), "puzzle": ("D", 9), "keeper": ("p", 12), "room": ("s", 7), "view": ("^", 9), "lure": ("*", 14), "roof": ("s", 8), "secret": ("h", 10), "link": ("o", 8),
        "gate": ("s", 8), "goal": ("*", 16), "start": ("X", 11), "node": ("o", 5)}
STYLE = {"walk": ("-", 1.6), "stair": ("-", 2.6), "lift": ("-", 3.0), "wall": ("-", 3.6), "roof": ((0, (3, 2)), 2.4), "gate": ("-", 1.6), "link": ((0, (6, 2, 1, 2)), 2.4),
         "drop": ("-", 1.8), "bonly": ((0, (1, 1.6)), 2.2), "aonly": ((0, (1, 1.6)), 2.2), "arcade": ((0, (5, 1.5)), 2.4)}


def edge_colour(a, b, kind):
    if kind in ("wall", "drop"):
        return "#d02828"
    if kind == "roof":
        return "#e0701a"
    if kind == "bonly":
        return "#13a0a8"
    if kind == "aonly":
        return "#e0a000"
    if kind in ("link", "arcade"):
        return "#4a3f35"
    if kind == "lift":
        return "#222222"
    da, db = mg.NODES[a][1], mg.NODES[b][1]
    return COLOUR[da if da == db else (db if da == "SF" else da)]


def draw_plan(path):
    fig, ax = plt.subplots(figsize=(13, 12), dpi=100)
    ax.set_aspect("equal")
    ax.set_xlim(-100, 112)
    ax.set_ylim(-134, 112)
    ax.set_facecolor("#efe6d6")
    ax.add_patch(Rectangle((-100, -134), 212, 72, color="#bcd3e0", zorder=0))
    ax.add_patch(Rectangle((-44, -81), 84, 18.5, color="#d8cdb3", zorder=0.5))
    ax.plot([p[0] for p in WALL + WALL[:1]], [p[1] for p in WALL + WALL[:1]], color="#6b5d52", lw=3, zorder=3)
    th = np.linspace(0, 2 * np.pi, 200)
    ax.fill(np.r_[13 * np.cos(th), 26 * np.cos(th[::-1])], np.r_[13 * np.sin(th), 26 * np.sin(th[::-1])], color="#a9c7d6", alpha=0.8, hatch="///", ec="#6f9fb5", lw=0, zorder=1)
    ax.add_patch(Circle((0, 0), 13, fc="#e5d8bd", ec="#6a5a46", lw=1.2, zorder=2))
    colours = ["#2f6f9f", "#2f8f4f", "#1fa0a0", "#a06a1c", "#7a4fa0", "#c22"]
    for (name, cycle, row, rule), c in zip(mg.LOOPS, colours):
        pts = [(mg.NODES[i][2], mg.NODES[i][3]) for i in cycle]
        ax.add_patch(Polygon(pts, fc=c, alpha=0.13, ec=c, lw=1.2, ls=(0, (4, 3)), zorder=2.5))
        cx, cz = np.mean([p[0] for p in pts]), np.mean([p[1] for p in pts])
        ax.text(cx, cz, name.split()[0], fontsize=14, color=c, fontweight="bold", ha="center", va="center", zorder=11)
    for (name, cycle, text), c in zip(mg.BIG_LOOPS, ("#d33", "#e08a00")):
        xs = [mg.NODES[i][2] for i in cycle] + [mg.NODES[cycle[0]][2]]
        zs = [mg.NODES[i][3] for i in cycle] + [mg.NODES[cycle[0]][3]]
        ax.plot(xs, zs, color=c, lw=10, alpha=0.15, zorder=2.6, solid_capstyle="round")
    for a, b, kind, moments, one in mg.EDGES:
        xa, za, _ = mg.place(a)
        xb, zb, _ = mg.place(b)
        ls, lw = STYLE[kind]
        c = edge_colour(a, b, kind)
        if kind == "drop":
            ax.add_patch(FancyArrowPatch((xa, za), (xb, zb), arrowstyle="-|>", mutation_scale=14, color=c, lw=lw, zorder=6, shrinkA=3, shrinkB=3))
        else:
            ax.plot([xa, xb], [za, zb], color=c, lw=lw, ls=ls, zorder=6, solid_capstyle="round")
        if kind == "gate":
            ax.plot([(xa + xb) / 2], [(za + zb) / 2], marker="|", color="k", ms=9, mew=2.2, zorder=7)
    for who, seen in mg.SIGHTS.items():
        for lm_ in seen:
            lx, lz = mg.LANDMARKS[lm_]
            ax.plot([mg.NODES[who][2], lx], [mg.NODES[who][3], lz], color="#6c7f9a", lw=0.8, ls=(0, (1, 2.2)), zorder=5)
    for lm_, (lx, lz) in mg.LANDMARKS.items():
        ax.plot([lx], [lz], marker="*", color="#f1b500", ms=12, mec="k", mew=0.5, zorder=8)
    levels = {"low": "#ffffff", "middle": "#d9d2c6", "high": "#9d948a"}
    for i, (name, d, x, z, y, kind) in mg.NODES.items():
        m, sz = MARK[kind]
        ax.plot([x], [z], marker=m, ms=sz, mfc=levels[mg.tier(y)], mec=COLOUR[d], mew=1.8, zorder=9)
        if kind in ("hub", "puzzle", "keeper", "goal", "start", "lure", "gate", "room", "view") and (kind != "view" or z < -62):
            ax.text(x + 2, z + 2, name, fontsize=6.8, zorder=10, bbox=dict(fc="white", ec="none", alpha=0.65, pad=0.6))
    for n_, (where, shows, before, why) in enumerate(mg.VISTAS, 1):                       # the reveals: a ring and a number
        wx, wz, _ = mg.place(where)
        ax.add_patch(Circle((wx, wz), 4.2, fc="none", ec="#d02828", lw=2.0, zorder=12))
        ax.text(wx + 5.0, wz - 6.0, "R%d" % n_, fontsize=9, color="#d02828", fontweight="bold", zorder=12)
    ax.set_title("DualLayer: the plan of the whole map (map_graph.py). R1-R5: the reveals. Red: wall walk and one-way drops; orange: roofs; teal: B only; gold: A only; dashes: ways through a building", fontsize=9, loc="left")
    ax.grid(color="#cdbfa6", lw=0.4, alpha=0.6)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def draw_levels(path):
    P = {"W": (-72, -19, 0), "SF": (-48, 50, 70), "R": (-20, 20, 175), "E": (27, 100, 227), "N": (-55, 66, 317)}
    east_wall = {"w0", "wa", "wb2", "wc"}

    def col(i):
        return "E" if i in east_wall else mg.NODES[i][1]

    def X(i):
        x0, x1, off = P[col(i)]
        return off + mg.NODES[i][2] - x0

    fig, ax = plt.subplots(figsize=(18, 7.5), dpi=100)
    ax.set_facecolor("#f4eee2")
    xmax = max(off + x1 - x0 for x0, x1, off in P.values())
    for lo, hi, c in ((-8, 0, "#bcd3e0"), (0, 14, "#efe3c8"), (14, 30, "#e6d6b6"), (30, 50, "#d9c6a0")):
        ax.add_patch(Rectangle((-8, lo), xmax + 16, hi - lo, color=c, alpha=0.55, zorder=0))
    for d, (x0, x1, off) in P.items():
        ax.add_patch(Rectangle((off - 4, -8), x1 - x0 + 8, 58, fc="none", ec=COLOUR[d], lw=1.4, ls="--"))
        ax.text(off + (x1 - x0) / 2, 48, mg.DISTRICTS[d], fontsize=13, color=COLOUR[d], fontweight="bold", ha="center")
    for a, b, kind, moments, one in mg.EDGES:
        ls, lw = STYLE[kind]
        c = edge_colour(a, b, kind)
        far = col(a) != col(b)
        ax.add_patch(FancyArrowPatch((X(a), mg.NODES[a][4]), (X(b), mg.NODES[b][4]), connectionstyle="arc3,rad=%s" % (-0.25 if far else 0.0),
                                     arrowstyle="-|>" if kind == "drop" else "-", mutation_scale=14, color=c, lw=lw, ls=ls, zorder=5))
    levels = {"low": "#ffffff", "middle": "#d9d2c6", "high": "#9d948a"}
    for i, (name, d, x, z, y, kind) in mg.NODES.items():
        m, sz = MARK[kind]
        ax.plot([X(i)], [y], marker=m, ms=sz, mfc=levels[mg.tier(y)], mec=COLOUR[d], mew=1.6, zorder=9)
        if kind in ("hub", "keeper", "goal", "start", "lure", "puzzle"):
            ax.text(X(i) + 1, y + 1.6, name, fontsize=6.4, zorder=10, bbox=dict(fc="white", ec="none", alpha=0.6, pad=0.5))
    ax.set_xlim(-8, xmax + 8)
    ax.set_ylim(-8, 50)
    ax.set_xticks([])
    ax.set_ylabel("height (m)")
    ax.set_title("DualLayer: the same places by height. A column for each district; low 0-14 m, middle 14-30 m, high 30-42 m", fontsize=10, loc="left")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main(argv):
    out = os.path.join(HERE, "..", "..", "..", "docs", "images", "study")
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    os.makedirs(out, exist_ok=True)
    draw_plan(os.path.join(out, "town_plan.png"))
    draw_levels(os.path.join(out, "town_levels.png"))
    return mg.main()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
