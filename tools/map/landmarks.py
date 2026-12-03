"""landmarks.py - the buildings of the map that are not houses (docs/DESIGN.md 7.16): on the quay the customs house, the warehouse, the crane, the stalls, the net racks, the carts and the
hull on the slip; in the town the fish hall, the tavern, the market hall, the clock tower, the chapel, the mill, the tannery, the stage house of the theatre, the bell tower, the water tower;
and on the Rock the church and the tower; and the lighthouse of the headland. Each is made of the parts of house_study.py (reveals, sills, rings of blocks, shutters, tiles laid in rows).

Two kinds. A building of a box shape is made in a frame of its own: the front wall on z = 0 facing -z, x from 0 to its width, y from 0 at the sill, the body toward +z; the caller puts it
on the ground (town_view.frame_into) and it is listed in BUILDERS with its size. A tower is made in the world about a centre and a height, as `clock_tower`, `water_tower`, `lighthouse`,
`church_rock`, `tower_rock` and `bell_tower` are.

Every building has two moments: whole in A, ruined in B (a roof fallen in at one place, a flag a rag, a bell on the ground), and what each changes is in its docstring. Nothing here is the
model of the game.
"""
import math

import house_study as hs

h01 = hs.h01
TAU = 2.0 * math.pi


def use(S):
    hs.S = S
    return S


# ------------------------------------------------------------------------------------------------------------------------------------- walls
def arch_col(cx, w, y0, spring):
    return {"cx": cx, "w": w, "ops": [{"kind": "arch", "y0": y0, "spring": spring, "r": w / 2.0}]}


def rect_col(cx, w, y0, y1):
    return {"cx": cx, "w": w, "ops": [{"kind": "rect", "y0": y0, "y1": y1}]}


def face(S, side, w, d, y0, y1, cols, mat, t=0.6):
    """One of the four walls of a box building w x d, cut by `cols` (written in x for the front and the back, in z for the left and the right). side: front (z = 0), back (z = d),
    left (x = 0), right (x = w)."""
    use(S)
    m = S.mark()
    if side == "front":
        hs.wall(0.0, w, y0, y1, cols, mat, zf=0.0, t=t)
    elif side == "back":
        hs.wall(0.0, w, y0, y1, [dict(c, cx=w - c["cx"]) for c in cols], mat, zf=0.0, t=t)
        S.rot(m, (w / 2.0, 0.0, d / 2.0), (0, 1, 0), 180.0)
    elif side == "left":
        hs.wall(t, d - t, y0, y1, [dict(c, cx=d - c["cx"]) for c in cols], mat, zf=0.0, t=t)
        S.rot(m, (0, 0, 0), (0, 1, 0), 90.0)
        S.shift(m, (0, 0, d))
    else:
        hs.wall(t, d - t, y0, y1, cols, mat, zf=0.0, t=t)
        S.rot(m, (0, 0, 0), (0, 1, 0), -90.0)
        S.shift(m, (w, 0, 0))


def dress_arches(S, side, w, d, cols, zf=0.0):
    """The ring of blocks round every arch of `cols` on one side (built after the wall)."""
    use(S)
    m = S.mark()
    for c in cols:
        for op in c["ops"]:
            if op["kind"] == "arch":
                cx = c["cx"] if side in ("front", "right") else (w - c["cx"] if side == "back" else d - c["cx"])
                hs.voussoirs(cx, op["spring"], op["r"], zf)
    if side == "back":
        S.rot(m, (w / 2.0, 0.0, d / 2.0), (0, 1, 0), 180.0)
    elif side == "left":
        S.rot(m, (0, 0, 0), (0, 1, 0), 90.0)
        S.shift(m, (0, 0, d))
    elif side == "right":
        S.rot(m, (0, 0, 0), (0, 1, 0), -90.0)
        S.shift(m, (w, 0, 0))


def band(S, w, d, y, mat="stone", out=0.16, h=0.18):
    S.box(-out, w + out, y, y + h, -out, 0.0, mat)
    S.box(-out, w + out, y, y + h, d, d + out, mat)
    S.box(-out, 0.0, y, y + h, 0.0, d, mat)
    S.box(w, w + out, y, y + h, 0.0, d, mat)


def cornice(S, w, d, y, out=0.42, mat="stone"):
    S.prism_x([(-out, y), (-out, y + 0.14), (-out + 0.12, y + 0.26), (0.10, y + 0.30), (0.10, y)], -out, w + out, mat)
    S.prism_x([(d - 0.10, y), (d - 0.10, y + 0.30), (d + out - 0.12, y + 0.26), (d + out, y + 0.14), (d + out, y)], -out, w + out, mat)


def gable_roof(S, w, d, y, pitch, mat, mat2=None, damage=0, seed=0, eave=0.45):
    """A gable roof over a w x d body, the ridge along x, rows of tiles. damage 1: in B the front slope has fallen in at one place. Returns the height of the ridge."""
    use(S)
    zr = d / 2.0
    yr = y + (zr + eave) * pitch
    first = S.mark()
    hs.roof_gable(-0.3, w + 0.3, -eave, y, zr, yr, mat, rows=True)
    S.prism_x([(zr, yr), (d + eave, y), (d + eave, y - 0.13), (zr, yr - 0.13)], -0.3, w + 0.3, mat2 or mat)
    if damage:
        S.retag(first, "A")
        gx = 0.5 + max(0.0, w - 3.4) * h01(seed, 17)
        hs.roof_gable(-0.3, w + 0.3, -eave, y, zr, yr, mat, rows=True, gap=(gx, gx + 2.0 + h01(seed, 18)), world="B")
        S.prism_x([(zr, yr), (d + eave, y), (d + eave, y - 0.13), (zr, yr - 0.13)], -0.3, w + 0.3, mat2 or mat, "B")
        S.box(gx, gx + 2.0, y - 0.4, y + 0.1, 0.8, 3.2, "debris", "B")
    return yr


def hip_roof(S, w, d, y, h, mat, world="both", overhang=0.5):
    """A hipped roof: four sloping faces to a ridge (a pyramid when w = d)."""
    x0, x1, z0, z1 = -overhang, w + overhang, -overhang, d + overhang
    xa, xb = x0 + (d / 2.0 + overhang), x1 - (d / 2.0 + overhang)
    if xb < xa:
        xa = xb = w / 2.0
    zm, top = d / 2.0, y + h
    S.quad((x0, y, z0), (x1, y, z0), (xb, top, zm), (xa, top, zm), mat, world)
    S.quad((x1, y, z1), (x0, y, z1), (xa, top, zm), (xb, top, zm), mat, world)
    S.tri((x0, y, z1), (x0, y, z0), (xa, top, zm), mat, world)
    S.tri((x1, y, z0), (x1, y, z1), (xb, top, zm), mat, world)
    S.quad((x0, y - 0.15, z0), (x1, y - 0.15, z0), (x1, y, z0), (x0, y, z0), mat, world)


def circle_poly(cx, cy, r, n=24):
    return [(cx + r * math.cos(TAU * k / n), cy + r * math.sin(TAU * k / n)) for k in range(n)]


def clock_face(S, cx, cy, z, r, hour=10.1, minute=8.0):
    """A clock on a wall that faces -z: a disc, a ring of blocks, twelve ticks and the hands (stopped: the hour of the last evening)."""
    S.flat(circle_poly(cx, cy, r), (0, 0, z - 0.03), (1, 0, 0), (0, 1, 0), "cloth_cream")
    ring = circle_poly(cx, cy, r, 24)
    for k in range(24):
        a, b = ring[k], ring[(k + 1) % 24]
        S.box(min(a[0], b[0]) - 0.04, max(a[0], b[0]) + 0.04, min(a[1], b[1]) - 0.04, max(a[1], b[1]) + 0.04, z - 0.1, z - 0.02, "iron")
    for hr in range(12):
        a = TAU * hr / 12.0
        x, y = cx + 0.86 * r * math.sin(a), cy + 0.86 * r * math.cos(a)
        S.box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, z - 0.09, z - 0.03, "iron")
    for (L, ang, th) in ((0.6 * r, hour / 12.0 * TAU, 0.05), (0.85 * r, minute / 60.0 * TAU, 0.035)):
        m = S.mark()
        S.box(-th, th, 0.0, L, z - 0.12, z - 0.07, "iron")
        S.rot(m, (0, 0, z - 0.1), (0, 0, 1), -math.degrees(ang))
        S.shift(m, (cx, cy, 0))


def flag(S, x, y, z, length=2.2, mat="cloth_red"):
    S.cyl(x, z, 0.06, y, y + 4.6, 6, "wood")
    S.quad((x, y + 4.5, z), (x + length, y + 4.3, z + 0.3), (x + length, y + 3.5, z + 0.3), (x, y + 3.7, z), mat, "A")
    S.tri((x, y + 4.5, z), (x, y + 3.5, z), (x + 0.5, y + 3.2, z + 0.1), "cloth_cream", "B")


def sign_board(S, x, y, z, w=1.1, mat="cloth_blue"):
    """A hanging sign on an iron arm over a door (the wall faces -z)."""
    S.box(x - 0.03, x + 0.03, y, y + 0.06, z - 1.2, z, "iron")
    S.box(x - 0.55, x + 0.55, y - 0.07, y - 0.04, z - 0.04, z, "iron")
    S.box(x - w / 2, x + w / 2, y - 0.9, y - 0.2, z - 1.12, z - 1.06, mat)
    S.box(x - w / 2 - 0.04, x + w / 2 + 0.04, y - 0.94, y - 0.9, z - 1.14, z - 1.04, "wood")
    S.box(x - w / 2 - 0.04, x + w / 2 + 0.04, y - 0.2, y - 0.16, z - 1.14, z - 1.04, "wood")


def column(S, x, z, y0, y1, r=0.34, base=True):
    if base:
        S.cyl(x, z, r * 1.35, y0, y0 + 0.28, 10, "stone")
    S.cyl(x, z, r, y0 + (0.28 if base else 0.0), y1 - 0.3, 10, "stone_b")
    S.cyl(x, z, r * 1.4, y1 - 0.3, y1, 10, "stone")


def shutters_for(S, cols, y0, y1, zf, st, seed, lit):
    use(S)
    for k, c in enumerate(cols):
        sh = st["shutters"][int(h01(seed, k, 2) * len(st["shutters"])) % len(st["shutters"])]
        mode = ("open", "closed", "hang")[int(h01(seed, k, 3) * 3) % 3] if h01(seed, k, 4) < 0.8 else "open"
        hs.window_set(c["cx"], y0, y1, c["w"], zf, sh, lit=h01(seed, k, 5) < lit, shut=mode)


def pick(st, seed, k=1):
    return st["plasters"][int(h01(seed, k) * len(st["plasters"])) % len(st["plasters"])]


# ------------------------------------------------------------------------------------------------------------------------------------- the quay
def customs_house(S, w, d, seed, st):
    """The customs house: a hall of arches on its front, a floor of offices over it with a balcony and a clock in a pediment, a flag. A: open, flag out; B: the roof fallen in at one place,
    the flag a rag, the shutters hanging. 20 x 9 m."""
    use(S)
    nb = 5
    bw = w / nb
    cols = [arch_col((k + 0.5) * bw, bw - 1.05, 0.0, 3.0) for k in range(nb)]
    top1 = 4.9
    S.box(0.0, w, 0.0, 0.3, -0.2, d, "stone_dark")
    face(S, "front", w, d, 0.0, top1, cols, "stone", t=0.8)
    dress_arches(S, "front", w, d, cols)
    S.box(0.0, w, 0.0, top1, 3.6, 4.0, "plaster_pale")
    for k in range(nb):
        cx = (k + 0.5) * bw
        S.box(cx - 0.8, cx + 0.8, 0.0, 2.3, 3.55, 3.62, "door")
    S.box(0.0, w, 0.0, 0.05, 0.0, 3.6, "ground")
    S.box(0.0, w, top1, top1 + 0.05, 0.0, d, "stone_dark")
    for sx in (0.0, w - 0.6):
        S.box(sx, sx + 0.6, 0.0, top1 + 3.7, 0.0, d, "plaster_pale")
    S.box(0.0, w, 0.0, top1 + 3.7, d - 0.5, d, "plaster_pale")
    S.box(0.0, w, 0.0, top1 + 3.7, 3.6, 4.1, "plaster_pale")
    upper = [rect_col((k + 0.5) * bw, 1.0, top1 + 1.0, top1 + 2.9) for k in range(nb)]
    face(S, "front", w, d, top1, top1 + 3.7, upper, "plaster_pale", t=0.6)
    shutters_for(S, upper, top1 + 1.0, top1 + 2.9, 0.0, st, seed, 0.3)
    S.box(-0.1, w + 0.1, top1 - 0.05, top1 + 0.2, -0.3, 0.0, "stone")
    c = upper[nb // 2]["cx"]
    S.box(c - 1.3, c + 1.3, top1 - 0.02, top1 + 0.08, -1.1, 0.0, "stone")
    hs.balcony_rail(c, 1.3, top1 + 0.08, 1.1, 0.0)
    cornice(S, w, d, top1 + 3.7)
    yr = gable_roof(S, w, d, top1 + 3.95, 0.34, "roof", "roof2", damage=1, seed=seed, eave=0.5)
    pw = bw * 1.15
    S.prism_z([(c - pw / 2, top1 + 3.95), (c, top1 + 5.9), (c + pw / 2, top1 + 3.95)], -0.2, 0.6, "plaster_pale")
    S.prism_z([(c - pw / 2 - 0.15, top1 + 3.95), (c, top1 + 6.05), (c + pw / 2 + 0.15, top1 + 3.95), (c + pw / 2, top1 + 3.95), (c, top1 + 5.9), (c - pw / 2, top1 + 3.95)], -0.28, -0.2, "stone")
    clock_face(S, c, top1 + 4.55, -0.28, 0.6)
    flag(S, c, top1 + 5.9, 0.25)
    for k in range(2):
        hs.chimney(1.6 + (w - 3.2) * k, d * 0.55, yr - 1.8, yr + 1.0)
    for k in range(3):
        hs.crate(1.4 + k * (w - 2.8) / 2.0, 1.8, 0.7, y=0.05)
    return top1 + 3.95


def warehouse(S, w, d, seed, st):
    """A warehouse of the quay: a long low building with a wide arched door for every 5 m, a hoist beam over the middle one with a pulley and a rope, a gable roof. A: the doors stand open
    on crates and barrels; B: boarded, the roof fallen in. 16 x 8 m."""
    use(S)
    nb = max(2, int(w // 5.4))
    bw = w / nb
    cols = [arch_col((k + 0.5) * bw, bw - 2.2, 0.0, 2.7) for k in range(nb)]
    H = 4.6
    S.box(0.0, w, 0.0, 0.3, -0.15, d, "stone_dark")
    face(S, "front", w, d, 0.0, H, cols, pick(st, seed), t=0.7)
    dress_arches(S, "front", w, d, cols)
    S.box(0.0, w, 0.0, H, d - 0.6, d, "plaster_grey")
    S.box(0.0, 0.7, 0.0, H, 0.0, d, "plaster_grey")
    S.box(w - 0.7, w, 0.0, H, 0.0, d, "plaster_grey")
    S.box(0.0, w, 0.0, 0.06, 0.0, d, "interior")
    for k in range(nb):
        cx = (k + 0.5) * bw
        ww = bw - 2.2
        S.box(cx - ww / 2, cx + ww / 2, 0.0, 2.7, 0.55, 0.7, "door", "A")
        S.box(cx - ww / 2, cx + ww / 2, 0.0, 2.7 + ww / 2, 0.22, 0.30, "wood_old", "B")
        for j in range(5):
            S.box(cx - ww / 2, cx + ww / 2, 0.3 + j * 0.62, 0.4 + j * 0.62, 0.12, 0.24, "wood", "B")
        if k % 2 == 0:
            hs.barrel(cx - ww / 2 + 0.5, 1.0, "A")
            hs.crate(cx + ww / 2 - 0.5, 1.1, 0.7, y=0.05, world="A")
    cm = (nb // 2 + 0.5) * bw
    S.box(cm - 0.18, cm + 0.18, H - 0.2, H + 1.0, -0.15, 0.1, "wood")
    S.box(cm - 0.1, cm + 0.1, H + 0.55, H + 0.7, -1.9, 0.1, "wood")
    S.cyl(cm, -1.7, 0.18, H + 0.35, H + 0.38, 10, "iron")
    S.box(cm - 0.015, cm + 0.015, H - 1.3, H + 0.4, -1.72, -1.68, "rope")
    S.box(cm - 0.2, cm + 0.2, H - 1.6, H - 1.3, -1.9, -1.5, "wood", "A")
    return gable_roof(S, w, d, H + 0.15, 0.36, "roof", "roof2", damage=1, seed=seed)


def slip_hull(S, x, z, L=9.0):
    """A hull on a slip: blocks, a keel and ribs, and planking on the lower half. A: half planked by the shipwright; B: the frame stands bare and a tree grows in it."""
    use(S)
    y0 = 0.9
    wid = 0.2 * L + 0.8
    for k in range(-3, 4):
        S.box(x - 1.2, x + 1.2, 0.0, 0.5, z + k * L / 7.0 - 0.25, z + k * L / 7.0 + 0.25, "wood_old")
    S.box(x - 0.08, x + 0.08, y0, y0 + 0.3, z - L / 2, z + L / 2, "wood")
    for k in range(-5, 6):
        zk = z + k * L / 11.0
        sh = 1.0 - (abs(k) / 6.0) ** 2
        for sx in (-1, 1):
            S.box(x + sx * wid * sh * 0.5 - 0.05, x + sx * wid * sh * 0.5 + 0.05, y0 + 0.1, y0 + 1.5 * (0.5 + 0.5 * sh), zk - 0.04, zk + 0.04, "wood")
        S.box(x - wid * sh * 0.5, x + wid * sh * 0.5, y0 + 0.05, y0 + 0.13, zk - 0.04, zk + 0.04, "wood")
    for j in range(4):
        S.box(x - wid * 0.5 + j * 0.06, x - wid * 0.5 + j * 0.06 + 0.05, y0 + 0.2 + j * 0.3, y0 + 0.5 + j * 0.3, z - L * 0.45, z + L * 0.45, "wood", "A")
        S.box(x + wid * 0.5 - j * 0.06 - 0.05, x + wid * 0.5 - j * 0.06, y0 + 0.2 + j * 0.3, y0 + 0.5 + j * 0.3, z - L * 0.45, z + L * 0.45, "wood", "A")
    S.cyl(x, z + 0.5, 0.9, y0 + 0.2, y0 + 2.4, 7, "leaf_dark", "B", r1=0.2)
    for k in range(3):
        zk = z - L * 0.3 + k * L * 0.3
        S.box(x + wid * 0.5 + 0.9, x + wid * 0.5 + 1.0, 0.0, 3.0, zk - 0.05, zk + 0.05, "wood")
        S.box(x + wid * 0.5 - 0.1, x + wid * 0.5 + 1.0, 2.0, 2.08, zk - 0.05, zk + 0.05, "wood")
    S.box(x + wid * 0.5 - 0.1, x + wid * 0.5 + 1.0, 2.0, 2.08, z - L * 0.4, z + L * 0.4, "wood")


def cargo_crane(S, x, z, yaw=0.0):
    """A wooden crane of the quay: a post, a jib braced by a strut, a rope with a crate on the hook, a treadwheel at its foot. A: a crate hangs; B: the jib is broken short."""
    m = S.mark()
    S.box(-0.35, 0.35, 0.0, 6.0, -0.35, 0.35, "wood")
    S.box(-0.6, 0.6, 0.0, 0.5, -0.6, 0.6, "stone_dark")
    mj = S.mark()
    S.box(-0.12, 0.12, 5.7, 5.95, -0.2, 6.4, "wood")
    S.box(-0.1, 0.1, 5.95, 6.6, 0.0, 0.2, "wood")
    m2 = S.mark()
    S.box(-0.08, 0.08, 3.6, 5.8, 0.4, 0.55, "wood")
    S.rot(m2, (0, 3.6, 0.4), (1, 0, 0), -38.0)
    S.box(-0.012, 0.012, 3.9, 5.95, 6.2, 6.23, "rope", "A")
    hs.crate(0.0, 6.2, 0.7, y=3.1, world="A")
    S.cyl(0.0, -1.3, 1.5, 0.0, 0.5, 14, "wood_old")
    S.cyl(0.0, -1.3, 1.4, 0.5, 0.6, 14, "iron", r1=1.4)
    S.retag(mj, "A")
    S.box(-0.12, 0.12, 5.7, 5.95, -0.2, 2.2, "wood", "B")
    S.rot(m, (0, 0, 0), (0, 1, 0), yaw)
    S.shift(m, (x, 0, z))


def fish_stall(S, x, z, yaw, seed):
    """A stall: four posts, a striped awning, a table with baskets of fish. B: the awning is a rag."""
    m = S.mark()
    cloth = ("cloth_red", "cloth_blue", "cloth_ochre")[int(h01(seed, 1) * 3) % 3]
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.box(sx * 1.2 - 0.04, sx * 1.2 + 0.04, 0.0, 2.3 + 0.15 * (sz > 0), sz * 0.8 - 0.04, sz * 0.8 + 0.04, "wood")
    S.quad((-1.4, 2.5, -0.9), (1.4, 2.5, -0.9), (1.4, 2.7, 0.95), (-1.4, 2.7, 0.95), cloth, "A")
    S.quad((-1.4, 2.5, -0.9), (1.4, 2.5, -0.9), (1.4, 2.0, 0.0), (-1.4, 2.0, 0.0), "cloth_cream", "A")
    S.tri((-1.4, 2.5, -0.9), (-0.3, 2.45, -0.9), (-0.8, 2.0, -0.5), cloth, "B")
    S.box(-1.1, 1.1, 0.8, 0.9, -0.5, 0.5, "wood")
    S.box(-1.0, 1.0, 0.0, 0.8, -0.4, -0.3, "wood_old")
    for k in range(3):
        S.cyl(-0.7 + 0.7 * k, 0.0, 0.26, 0.9, 1.05, 8, "wood_old", "A", r1=0.3)
        S.cyl(-0.7 + 0.7 * k, 0.0, 0.2, 1.05, 1.12, 8, "cloth_blue", "A", r1=0.2)
    S.rot(m, (0, 0, 0), (0, 1, 0), yaw)
    S.shift(m, (x, 0, z))


def net_rack(S, x, z, yaw, L=4.0):
    """A rack with a net drying on it. B: the net is a heap."""
    m = S.mark()
    for sx in (-1, 1):
        S.box(sx * L / 2 - 0.06, sx * L / 2 + 0.06, 0.0, 2.6, -0.06, 0.06, "wood")
    S.box(-L / 2, L / 2, 2.4, 2.5, -0.05, 0.05, "wood")
    for k in range(int(L / 0.3)):
        xk = -L / 2 + 0.3 * (k + 0.5)
        S.box(xk - 0.012, xk + 0.012, 0.6, 2.4, -0.02, 0.02, "rope", "A")
    for j in range(5):
        S.box(-L / 2, L / 2, 0.6 + j * 0.36, 0.63 + j * 0.36, -0.02, 0.02, "rope", "A")
    S.box(-L / 2 + 0.4, L / 2 - 0.4, 0.0, 0.5, -0.5, 0.4, "rope", "B")
    S.rot(m, (0, 0, 0), (0, 1, 0), yaw)
    S.shift(m, (x, 0, z))


def cart(S, x, z, yaw):
    """A hand cart with barrels (A only)."""
    m = S.mark()
    S.box(-1.0, 1.0, 0.55, 0.65, -0.6, 0.6, "wood")
    for sx in (-1, 1):
        S.box(sx * 1.0 - 0.04, sx * 1.0 + 0.04, 0.65, 1.2, -0.6, 0.6, "wood")
    S.box(-1.0, 1.0, 0.65, 1.2, -0.62, -0.58, "wood")
    for sz in (-1, 1):
        S.box(-1.1, 1.1, 0.35, 0.45, sz * 0.66 - 0.03, sz * 0.66 + 0.03, "wood_old")
    S.box(-0.05, 0.05, 0.0, 0.8, -0.75, -0.65, "wood_old")
    S.box(-0.05, 0.05, 0.0, 0.8, 0.65, 0.75, "wood_old")
    for k in range(3):
        hs.barrel(0.3, -0.3 + 0.35 * k, "A")
    S.rot(m, (0, 0, 0), (0, 1, 0), yaw)
    S.shift(m, (x, 0, z))


# ------------------------------------------------------------------------------------------------------------------------------------- the town
def tavern(S, w, d, seed, st):
    """The Lantern tavern: three floors, an arched door in the middle with a hanging sign, two windows on each side, a balcony over the door, tables and stools in front, a pergola of vine
    on two posts. A: green vine, lit windows; B: dry sticks, dark, the sign a board. 9 x 8 m."""
    use(S)
    mat = pick(st, seed)
    cx = w / 2.0
    top = [4.0, 7.2, 10.4]
    S.box(0.0, w, 0.0, 0.3, -0.15, d, "stone_dark")
    cols = [arch_col(cx, 1.5, 0.0, 2.3), rect_col(w * 0.15, 1.0, 1.0, 2.8), rect_col(w * 0.85, 1.0, 1.0, 2.8), rect_col(w * 0.33, 0.9, 1.0, 2.8), rect_col(w * 0.67, 0.9, 1.0, 2.8)]
    face(S, "front", w, d, 0.0, top[0], cols, mat, t=0.7)
    dress_arches(S, "front", w, d, cols[:1])
    S.box(cx - 0.62, cx + 0.62, 0.0, 2.3, 0.5, 0.62, "door")
    shutters_for(S, cols[1:], 1.0, 2.8, 0.0, st, seed, 0.5)
    for f in (1, 2):
        up = [rect_col(w * (0.15 + 0.175 * k), 0.95, top[f - 1] + 0.9, top[f - 1] + 2.4) for k in range(5)]
        face(S, "front", w, d, top[f - 1], top[f], up, mat, t=0.6)
        shutters_for(S, up, top[f - 1] + 0.9, top[f - 1] + 2.4, 0.0, st, seed + f, 0.4)
        band(S, w, d, top[f - 1] - 0.05, "stone", 0.14, 0.2)
    for sx in (0.0, w - 0.6):
        S.box(sx, sx + 0.6, 0.0, top[2], 0.0, d, mat)
    S.box(0.0, w, 0.0, top[2], d - 0.6, d, mat)
    S.box(0.0, w, 0.0, top[2], 0.5, 1.0, "interior")
    S.box(cx - 1.4, cx + 1.4, top[0] - 0.02, top[0] + 0.08, -1.0, 0.0, "stone")
    hs.balcony_rail(cx, 1.4, top[0] + 0.08, 1.0, 0.0)
    cornice(S, w, d, top[2])
    yr = gable_roof(S, w, d, top[2] + 0.3, 0.55, st["roof"], st["roof2"], damage=1, seed=seed)
    hs.chimney(1.2, d * 0.6, yr - 1.8, yr + 1.0)
    sign_board(S, cx + 2.0, 3.5, 0.0, 1.0, "cloth_red")
    for k in range(2):
        xk = cx - 2.2 + 3.0 * k
        S.cyl(xk, -1.9, 0.5, 0.0, 0.05, 10, "wood")
        S.cyl(xk, -1.9, 0.05, 0.0, 0.8, 5, "wood")
        S.cyl(xk, -1.9, 0.55, 0.8, 0.86, 10, "wood")
        for sx in (-1, 1):
            S.cyl(xk + sx * 0.8, -1.9, 0.2, 0.0, 0.46, 6, "wood")
    for sx in (-1, 1):
        S.box(cx + sx * 4.2 - 0.05, cx + sx * 4.2 + 0.05, 0.0, 2.7, -2.9, -2.8, "wood")
    S.box(cx - 4.3, cx + 4.3, 2.6, 2.7, -2.9, 0.0, "wood")
    for kk in range(10):
        S.box(cx - 4.3 + kk * 0.9, cx - 4.3 + kk * 0.9 + 0.05, 2.7, 2.78, -2.9, 0.0, "leaf", "A")
    return yr


def fish_hall(S, w, d, seed, st):
    """The fish hall: a roof of tiles on eight stone columns over a floor of stone with tables, hung with lanterns. A: fish on the tables; B: the roof has a hole. 12 x 7 m."""
    use(S)
    S.box(-0.4, w + 0.4, 0.0, 0.35, -0.4, d + 0.4, "stone")
    S.box(0.0, w, 0.35, 0.4, 0.0, d, "ground")
    nx = 4
    for r in range(2):
        for k in range(nx):
            column(S, 0.9 + k * (w - 1.8) / (nx - 1), 0.9 + r * (d - 1.8), 0.4, 3.9, r=0.3)
    for k in range(nx):
        xk = 0.9 + k * (w - 1.8) / (nx - 1)
        S.box(xk - 0.18, xk + 0.18, 3.9, 4.2, 0.6, d - 0.6, "wood")
    for r in range(2):
        S.box(0.6, w - 0.6, 3.9, 4.2, 0.9 + r * (d - 1.8) - 0.18, 0.9 + r * (d - 1.8) + 0.18, "wood")
    yr = gable_roof(S, w, d, 4.2, 0.45, "roof", "roof2", damage=1, seed=seed, eave=0.6)
    for k in range(3):
        xk = 1.7 + k * (w - 3.4) / 2.0
        S.box(xk - 0.9, xk + 0.9, 0.4, 1.25, d / 2.0 - 0.4, d / 2.0 + 0.4, "stone")
        S.box(xk - 0.9, xk + 0.9, 1.25, 1.33, d / 2.0 - 0.45, d / 2.0 + 0.45, "stone_b")
        for j in range(4):
            S.box(xk - 0.7 + j * 0.45, xk - 0.7 + j * 0.45 + 0.34, 1.33, 1.42, d / 2.0 - 0.25, d / 2.0 + 0.25, "cloth_blue", "A")
    for k in range(3):
        S.box(w / 2.0 - 3.5 + 3.5 * k - 0.01, w / 2.0 - 3.5 + 3.5 * k + 0.01, 3.2, 3.9, 0.2, 0.22, "iron")
        S.cyl(w / 2.0 - 3.5 + 3.5 * k, 0.3, 0.16, 2.9, 3.2, 6, "lantern", "A", r1=0.18)
    return yr


def arcaded_hall(S, w, d, seed, st):
    """The market hall of the west: a hall of arches whose ground floor is open on both long sides (a way through, with a row of columns), an upper floor with shuttered windows, a hipped
    roof with a lantern. A: stalls under the arches and the carpenters' scaffold at one end; B: the roof fallen at the corner. 15 x 10 m."""
    use(S)
    nbays = 4
    bw = w / nbays
    cols = [arch_col((k + 0.5) * bw, bw - 1.1, 0.0, 3.3) for k in range(nbays)]
    top1 = 5.0
    S.box(0.0, w, 0.0, 0.25, -0.2, d + 0.2, "stone_dark")
    for side in ("front", "back"):
        face(S, side, w, d, 0.0, top1, cols, "stone", t=0.8)
        dress_arches(S, side, w, d, cols)
    for sx in (0.0, w - 0.7):
        S.box(sx, sx + 0.7, 0.0, top1 + 3.6, 0.0, d, "stone")
    S.box(0.0, w, 0.0, 0.06, 0.0, d, "ground")
    for k in range(nbays - 1):
        for r in range(2):
            column(S, (k + 1) * bw, d * (r + 1) / 3.0, 0.0, top1)
    S.box(0.0, w, top1, top1 + 0.12, 0.0, d, "stone_dark")
    upper = [rect_col((k + 0.5) * bw, 1.0, top1 + 1.0, top1 + 2.8) for k in range(nbays)]
    for side in ("front", "back"):
        face(S, side, w, d, top1, top1 + 3.6, upper, pick(st, seed, 3), t=0.6)
    shutters_for(S, upper, top1 + 1.0, top1 + 2.8, 0.0, st, seed, 0.3)
    band(S, w, d, top1 - 0.08, "stone", 0.2, 0.26)
    cornice(S, w, d, top1 + 3.6)
    yr = top1 + 3.9
    hip_roof(S, w, d, yr, 3.6, "roof", overhang=0.55)
    S.box(w / 2 - 1.1, w / 2 + 1.1, yr + 3.2, yr + 4.6, d / 2 - 1.1, d / 2 + 1.1, "plaster_pale")
    for k in range(4):
        S.box(w / 2 - 0.35 + (k - 1.5) * 0.45, w / 2 - 0.35 + (k - 1.5) * 0.45 + 0.3, yr + 3.5, yr + 4.3, d / 2 - 1.13, d / 2 - 1.08, "glass")
    m = S.mark()
    hip_roof(S, 2.2, 2.2, yr + 4.6, 1.4, "roof", overhang=0.3)
    S.shift(m, (w / 2 - 1.1, 0, d / 2 - 1.1))
    S.box(0.0, w, yr + 2.4, yr + 3.3, d - 1.8, d - 0.2, "interior", "B")
    for k in range(3):                                                                                    # stalls under the arches in A
        xk = 2.3 + k * 4.8
        S.box(xk - 1.0, xk + 1.0, 0.0, 0.9, d * 0.5 - 0.4, d * 0.5 + 0.4, "wood", "A")
        S.box(xk - 1.2, xk + 1.2, 2.3, 2.38, d * 0.5 - 0.6, d * 0.5 + 0.6, ("cloth_red", "cloth_blue", "cloth_ochre")[k], "A")
    return yr + 6.0


def scaffold(S, x, z, w, d, h, world="A"):
    """A scaffold of raw timber along a wall (posts, ledgers, putlogs, boards, a ladder): the carpenters' scaffold of the market hall, in A only."""
    n = max(1, int(w / 2.2))
    for k in range(n + 1):
        xk = x + k * w / n
        S.box(xk - 0.06, xk + 0.06, 0.0, h, z - 0.06, z + 0.06, "wood", world)
        S.box(xk - 0.05, xk + 0.05, 0.0, h, z + d - 0.05, z + d + 0.05, "wood", world)
    for lv in range(1, int(h / 2.4) + 1):
        y = lv * 2.4
        S.box(x, x + w, y, y + 0.08, z - 0.05, z + 0.05, "wood", world)
        S.box(x, x + w, y, y + 0.08, z + d - 0.05, z + d + 0.05, "wood", world)
        for kk in range(int(w / 0.5)):
            S.box(x + kk * 0.5, x + kk * 0.5 + 0.45, y + 0.08, y + 0.16, z, z + d, "wood_old", world)
    for k in range(int(h / 0.45)):
        S.box(x + 0.15, x + 0.45, k * 0.45, k * 0.45 + 0.05, z + d - 0.2, z + d + 0.2, "wood", world)


def chapel(S, w, d, seed, st):
    """The chapel of the weavers: a nave with a gable to the street, a bell gable with a bell, a round window, a porch on two columns, a door (the loom seen through it in A). 7 x 10 m. B: the
    bell is gone and the porch roof is down."""
    use(S)
    S.box(-0.3, w + 0.3, 0.0, 0.4, -2.6, d + 0.3, "stone_dark")
    cols = [arch_col(w / 2.0, 1.9, 0.4, 3.0)]
    face(S, "front", w, d, 0.4, 6.0, cols, "plaster_pale", t=0.7)
    dress_arches(S, "front", w, d, cols)
    S.box(w / 2.0 - 0.95, w / 2.0 + 0.95, 0.4, 3.0, 0.55, 0.7, "door", "B")
    S.box(w / 2.0 - 0.95, w / 2.0 + 0.95, 0.4, 3.0, 0.55, 0.7, "interior", "A")
    for sx in (0.0, w - 0.6):
        S.box(sx, sx + 0.6, 0.4, 6.0, 0.0, d, "plaster_pale")
    S.box(0.0, w, 0.4, 6.0, d - 0.6, d, "plaster_pale")
    S.prism_z([(0.0, 6.0), (w / 2.0, 9.0), (w, 6.0)], 0.0, 0.8, "plaster_pale")
    S.flat(circle_poly(w / 2.0, 6.9, 0.7), (0, 0, -0.04), (1, 0, 0), (0, 1, 0), "glass_lit", "A")
    S.flat(circle_poly(w / 2.0, 6.9, 0.7), (0, 0, -0.04), (1, 0, 0), (0, 1, 0), "glass", "B")
    ring = circle_poly(w / 2.0, 6.9, 0.78, 16)
    for k in range(16):
        a, b = ring[k], ring[(k + 1) % 16]
        S.box(min(a[0], b[0]) - 0.05, max(a[0], b[0]) + 0.05, min(a[1], b[1]) - 0.05, max(a[1], b[1]) + 0.05, -0.12, -0.02, "stone")
    for sx in (-1, 1):
        column(S, w / 2.0 + sx * 1.6, -1.7, 0.4, 3.6, r=0.22)
    S.box(w / 2.0 - 2.1, w / 2.0 + 2.1, 3.6, 3.9, -2.4, 0.2, "stone")
    mp = S.mark()
    S.prism_z([(w / 2.0 - 2.4, 3.9), (w / 2.0, 5.4), (w / 2.0 + 2.4, 3.9)], -2.4, -0.1, "roof")
    S.retag(mp, "A")
    S.prism_z([(w / 2.0 - 2.4, 3.9), (w / 2.0 - 0.4, 4.9), (w / 2.0 - 0.4, 3.9)], -2.4, -0.1, "roof", "B")
    S.prism_z([(-0.4, 5.9), (w / 2.0, 9.0), (w + 0.4, 5.9), (w + 0.4, 5.75), (w / 2.0, 8.85), (-0.4, 5.75)], 0.0, d + 0.4, "roof")
    S.box(w / 2.0 - 1.1, w / 2.0 + 1.1, 9.0, 11.0, 0.1, 0.7, "plaster_pale")
    S.prism_z([(w / 2.0 - 1.1, 11.0), (w / 2.0, 12.2), (w / 2.0 + 1.1, 11.0)], 0.1, 0.7, "plaster_pale")
    S.cyl(w / 2.0, 0.4, 0.28, 9.6, 10.4, 8, "wood_old", "A", r1=0.14)
    S.box(w / 2.0 - 0.02, w / 2.0 + 0.02, 12.2, 13.0, 0.35, 0.45, "iron")
    S.box(w / 2.0 - 0.3, w / 2.0 + 0.3, 12.8, 12.86, 0.37, 0.43, "iron")
    return 12.2


def mill(S, w, d, seed, st):
    """A watermill: a plastered house with a wheel on its end over a stone-lined channel; the wheel is two rings of twenty-four blocks with twelve paddles and spokes. A: the channel is
    full; B: it is silt. 9 x 8 m (the wheel is on the right end)."""
    use(S)
    H = 5.2
    cols = [rect_col(w * 0.3, 1.0, 1.2, 3.0), arch_col(w * 0.72, 1.5, 0.0, 2.2)]
    S.box(-0.3, w + 0.3, 0.0, 0.3, -0.3, d + 0.3, "stone_dark")
    face(S, "front", w, d, 0.0, H, cols, "plaster_b", t=0.7)
    dress_arches(S, "front", w, d, cols[1:])
    shutters_for(S, cols[:1], 1.2, 3.0, 0.0, st, seed, 0.2)
    S.box(0.0, w, 0.0, H, d - 0.6, d, "plaster_b")
    S.box(0.0, 0.6, 0.0, H, 0.0, d, "plaster_b")
    S.box(w - 0.6, w, 0.0, H, 0.0, d, "plaster_b")
    cornice(S, w, d, H, 0.4)
    yr = gable_roof(S, w, d, H + 0.3, 0.5, "roof_dark", "roof_dark", damage=1, seed=seed, eave=0.5)
    hs.chimney(w * 0.2, d * 0.5, yr - 1.4, yr + 1.1)
    wx, R, cy, cz = w + 0.9, 2.4, 2.6, d * 0.45
    for sd in (-0.55, 0.55):
        for k in range(24):
            a0, a1 = TAU * k / 24, TAU * (k + 1) / 24
            x0, y0_, x1, y1_ = R * math.cos(a0), R * math.sin(a0), R * math.cos(a1), R * math.sin(a1)
            S.box(wx + sd - 0.05, wx + sd + 0.05, cy + min(y0_, y1_) - 0.07, cy + max(y0_, y1_) + 0.07, cz + min(x0, x1) - 0.07, cz + max(x0, x1) + 0.07, "wood")
    for k in range(12):
        a = TAU * k / 12 + 0.2
        mm = S.mark()
        S.box(wx - 0.6, wx + 0.6, cy + R - 0.06, cy + R + 0.08, cz - 0.28, cz + 0.28, "wood")
        S.rot(mm, (wx, cy, cz), (1, 0, 0), math.degrees(a))
        mm2 = S.mark()
        S.box(wx - 0.04, wx + 0.04, cy, cy + R, cz - 0.04, cz + 0.04, "wood_old")
        S.rot(mm2, (wx, cy, cz), (1, 0, 0), math.degrees(a))
    S.box(wx - 0.7, wx + 0.7, cy - 0.15, cy + 0.15, cz - 0.15, cz + 0.15, "iron")
    S.box(w - 0.2, w + 2.4, 0.0, 0.5, -0.6, d + 0.6, "stone_wall")
    S.box(w, w + 1.9, 0.5, 0.52, 0.0, d, "water", "A")
    S.box(w, w + 1.9, 0.5, 0.58, 0.0, d, "silt", "B")
    return yr


def tannery(S, w, d, seed, st):
    """The tannery: a shed open on its front with a row of posts, hides stretched on frames in the yard, three round vats. A: hides hang red and brown; B: the frames stand empty and the vats
    are dry pits. 16 x 8 m (the yard is in front)."""
    use(S)
    S.box(0.0, w, 0.0, 0.12, -6.0, d, "stone_dark")
    S.box(0.0, w, 0.0, 3.6, d - 0.7, d, "plaster_brick")
    for sx in (0.0, w - 0.7):
        S.box(sx, sx + 0.7, 0.0, 3.6, 0.0, d, "plaster_brick")
    for k in range(5):
        xk = 0.7 + k * (w - 1.4) / 4.0
        S.box(xk - 0.15, xk + 0.15, 0.0, 3.5, 0.2, 0.5, "wood")
    S.box(0.0, w, 3.4, 3.7, 0.0, 0.7, "wood")
    yr = gable_roof(S, w, d, 3.7, 0.55, "roof_dark", "roof_dark", damage=1, seed=seed, eave=0.7)
    for k in range(5):
        xk, z = 1.2 + k * (w - 2.4) / 4.0, -2.4
        for sx in (-0.9, 0.84):
            S.box(xk + sx, xk + sx + 0.06, 0.0, 2.4, z - 0.03, z + 0.03, "wood")
        S.box(xk - 0.9, xk + 0.9, 2.3, 2.4, z - 0.03, z + 0.03, "wood")
        S.box(xk - 0.9, xk + 0.9, 0.2, 0.26, z - 0.03, z + 0.03, "wood")
        S.box(xk - 0.8, xk + 0.8, 0.3, 2.3, z - 0.02, z + 0.02, ("cloth_ochre", "plaster_brick", "cloth_red", "wood_old", "cloth_ochre")[k], "A")
    for k in range(3):
        S.cyl(1.8 + k * 3.2, -5.0, 1.2, 0.0, 0.9, 12, "wood")
        S.cyl(1.8 + k * 3.2, -5.0, 1.12, 0.6, 0.62, 12, "puddle", "A")
        S.cyl(1.8 + k * 3.2, -5.0, 1.12, 0.5, 0.52, 12, "debris", "B")
    return yr


def theatre_stage(S, w, d, seed, st):
    """The stage house of the theatre (the scaenae frons): a wall of three storeys facing the seats, arcaded at the stage level, with paired columns and niches above, a pediment and a cornice;
    the awning poles stand in front. A: the awning of cloth is stretched over the stage; B: a few rags on the poles. 24 x 5 m, the front toward -z (the caller turns it to the seats)."""
    use(S)
    nb = 5
    bw = w / nb
    S.box(0.0, w, 0.0, 0.9, -1.0, d + 0.6, "stone")
    cols = [arch_col((k + 0.5) * bw, bw - 1.4, 0.9, 4.0) for k in range(nb)]
    face(S, "front", w, d, 0.9, 6.6, cols, "stone_b", t=0.9)
    dress_arches(S, "front", w, d, cols)
    S.box(0.0, w, 0.9, 6.6, 0.8, d, "interior")
    S.box(0.0, w, 6.6, 6.9, -0.4, d, "stone")
    up = [rect_col((k + 0.5) * bw, 1.2, 7.4, 9.6) for k in range(nb)]
    face(S, "front", w, d, 6.9, 10.8, up, "plaster_pale", t=0.7)
    for k in range(nb):
        cx = (k + 0.5) * bw
        for sx in (-1, 1):
            column(S, cx + sx * 1.15, -0.5, 6.9, 10.6, r=0.2, base=False)
        hs.lintel(cx, 1.2, 9.6, 0.0)
        S.box(cx - 0.55, cx + 0.55, 7.4, 9.5, 0.1, 0.5, "stone_dark")
    cornice(S, w, d, 10.8, 0.6)
    S.prism_z([(w / 2 - 4.5, 11.1), (w / 2, 13.6), (w / 2 + 4.5, 11.1)], -0.3, d + 0.2, "plaster_pale")
    S.prism_z([(w / 2 - 4.8, 11.1), (w / 2, 13.9), (w / 2 + 4.8, 11.1), (w / 2 + 4.5, 11.1), (w / 2, 13.6), (w / 2 - 4.5, 11.1)], -0.5, -0.3, "stone")
    S.quad((0.0, 10.8, -0.4), (w, 10.8, -0.4), (w, 10.2, -7.0), (0.0, 10.2, -7.0), "cloth_cream", "A")
    for x in (0.2, w - 0.2):
        S.box(x - 0.1, x + 0.1, 0.9, 10.3, -7.1, -6.9, "wood")
    S.quad((0.0, 10.2, -7.0), (w, 10.2, -7.0), (w, 9.5, -7.0), (0.0, 9.5, -7.0), "cloth_red", "A")
    S.tri((0.0, 10.8, -0.4), (2.5, 10.7, -0.4), (1.0, 9.9, -3.0), "cloth_cream", "B")
    S.tri((w, 10.8, -0.4), (w - 3.0, 10.7, -0.4), (w - 1.4, 9.7, -3.4), "cloth_cream", "B")
    return 13.9


def land_gate(S, w, d, top=6.0, depth=18.0, blen=8.0):
    """The land gate: a gatehouse of two drum towers with a wall block between them that is cut by an arched passage 5 m wide and 5.5 m high with a portcullis and a second arch at the back,
    a breast with merlons over it, banners and the bridge over the ditch. Local frame: the outer face on z = 0, x from 0 to w, y = 0 at the floor of the passage (the ground inside),
    `top` the height of the wall walk over it, `depth` that of the floor of the ditch under it, `blen` the clear width of the ditch.
    A: the portcullis is down and the bridge is drawn up against the gate on its chains: the gate is shut; B: the portcullis is up, the roofs of the towers are gone, and the bridge lies
    broken in the ditch, so that the passage opens on a drop. Nothing leads out of the town by it."""
    use(S)
    pw, r = 5.0, 4.4
    gt = max(top, 7.4)
    cxL, cxR, cm = r, w - r, w / 2.0
    cols = [arch_col(cm, pw, 0.0, 3.0)]
    S.box(0.0, w, -depth - 1.0, 0.0, 0.0, d, "stone_dark")                            # the footing, down to the floor of the ditch
    for side in ("front", "back"):
        face(S, side, w, d, 0.0, gt, cols, "stone_wall", t=1.2)
        dress_arches(S, side, w, d, cols)
    S.box(0.4, cm - pw / 2.0 - 0.3, 0.0, gt, 0.6, d - 0.6, "interior")
    S.box(cm + pw / 2.0 + 0.3, w - 0.4, 0.0, gt, 0.6, d - 0.6, "interior")
    S.box(cm - pw / 2.0 - 0.3, cm + pw / 2.0 + 0.3, 5.6, gt, 0.6, d - 0.6, "interior")
    S.box(cm - pw / 2.0, cm + pw / 2.0, 0.0, 0.05, 0.0, d, "ground")
    for x in (cm - pw / 2.0 - 0.1, cm + pw / 2.0 + 0.1):                              # the walls of the passage
        S.box(x - 0.1, x + 0.1, 0.0, 5.6, 0.6, d - 0.6, "stone_b")
    for j in range(8):                                                                # the portcullis: down in A, up in B
        xk = cm - pw / 2.0 + 0.3 + j * (pw - 0.6) / 7.0
        S.box(xk - 0.04, xk + 0.04, 0.0, 5.2, 1.0, 1.1, "iron", "A")
        S.box(xk - 0.04, xk + 0.04, 4.4, 5.8, 1.0, 1.1, "iron", "B")
    for jj in range(5):
        S.box(cm - pw / 2.0 + 0.2, cm + pw / 2.0 - 0.2, 0.4 + 1.1 * jj, 0.48 + 1.1 * jj, 1.0, 1.1, "iron", "A")
    for sx, cx in ((-1, cxL), (1, cxR)):                                              # the drum towers
        ty = gt + 8.0
        S.cyl(cx, d / 2.0, r, -depth - 1.0, ty, 12, "stone_wall")
        S.cyl(cx, d / 2.0, r + 0.5, ty, ty + 0.55, 12, "stone")
        S.cyl(cx, d / 2.0, r + 0.2, ty + 0.55, ty + 1.3, 12, "stone_wall")
        for k in range(12):                                                           # merlons round the top
            a = 2 * math.pi * k / 12.0
            S.box(cx + (r + 0.1) * math.cos(a) - 0.3, cx + (r + 0.1) * math.cos(a) + 0.3, ty + 1.3, ty + 2.3, d / 2.0 + (r + 0.1) * math.sin(a) - 0.3, d / 2.0 + (r + 0.1) * math.sin(a) + 0.3, "stone_wall")
        S.cyl(cx, d / 2.0, r + 0.2, ty + 2.3, ty + 6.4, 12, "roof", "A", r1=0.25)
        S.cyl(cx, d / 2.0, r * 0.6, ty + 2.3, ty + 3.0, 12, "roof_dark", "B", r1=r * 0.25)
        for j in range(3):
            ang = math.radians(-90.0 + (j - 1) * 38.0)
            S.box(cx + (r + 0.02) * math.cos(ang) - 0.17, cx + (r + 0.02) * math.cos(ang) + 0.17, 2.6 + 3.3 * j, 4.2 + 3.3 * j,
                  d / 2.0 + (r + 0.02) * math.sin(ang) - 0.17, d / 2.0 + (r + 0.02) * math.sin(ang) + 0.17, "glass")
    S.box(cxL - 0.4, cxR + 0.4, gt, gt + 0.4, -0.5, d + 0.3, "stone")                 # the walk over the gate with its breast and merlons
    S.box(cxL, cxR, gt + 0.4, gt + 1.4, -0.5, -0.05, "stone_wall")
    for k in range(int((cxR - cxL) / 1.8)):
        S.box(cxL + 0.4 + k * 1.8, cxL + 0.4 + k * 1.8 + 0.9, gt + 1.4, gt + 2.5, -0.5, -0.05, "stone_wall")
    for z in (-0.52, d + 0.3):
        S.quad((cm - 1.0, gt - 0.2, z), (cm + 1.0, gt - 0.2, z), (cm + 1.0, gt - 3.0, z), (cm - 1.0, gt - 3.0, z), "banner_n")
    # the bridge: drawn up in A; in B a stump at the sill and the rest broken in the ditch
    S.box(cm - pw / 2.0 + 0.1, cm + pw / 2.0 - 0.1, 0.0, 5.0, -0.42, -0.22, "wood", "A")
    for jj in range(5):
        S.box(cm - pw / 2.0 + 0.05, cm + pw / 2.0 - 0.05, 0.3 + jj * 1.0, 0.4 + jj * 1.0, -0.46, -0.4, "iron", "A")
    for sx in (-1, 1):
        S.box(cm + sx * (pw / 2.0 - 0.3) - 0.03, cm + sx * (pw / 2.0 - 0.3) + 0.03, 5.0, gt - 0.3, -0.6, -0.54, "iron", "A")
    S.box(cm - pw / 2.0 + 0.1, cm + pw / 2.0 - 0.1, -0.35, -0.1, -1.6, 0.0, "wood_old", "B")
    for j, (z0, z1, tilt) in enumerate(((-3.6, -1.7, 18.0), (-5.6, -3.7, -26.0), (-7.2, -5.8, 41.0))):
        m = S.mark()
        S.box(cm - pw / 2.0 + 0.1, cm + pw / 2.0 - 0.1, -depth + 0.3, -depth + 0.55, z0, z1, "wood_old", "B")
        S.rot(m, (cm, -depth + 0.4, (z0 + z1) / 2.0), (1, 0, 0), tilt)
        S.shift(m, (0.0, 0.5 * j, 0.0))
    S.box(cm - pw / 2.0 - 0.6, cm + pw / 2.0 + 0.6, -depth - 0.5, -0.8, -blen - 3.0, -blen, "stone_dark")                 # the abutment across the ditch, level with the road
    S.box(cm - pw / 2.0 - 0.6, cm + pw / 2.0 + 0.6, -0.9, -0.78, -blen - 3.0, -blen, "ground")
    return gt + 14.4


BUILDERS = {
    "customs": (customs_house, 20.0, 9.0),
    "warehouse": (warehouse, 16.0, 8.0),
    "tavern": (tavern, 9.0, 8.0),
    "fish_hall": (fish_hall, 12.0, 7.0),
    "market_hall": (arcaded_hall, 15.0, 10.0),
    "chapel": (chapel, 7.0, 10.0),
    "mill": (mill, 9.0, 8.0),
    "tannery": (tannery, 16.0, 8.0),
    "theatre_stage": (theatre_stage, 24.0, 5.0),
}


# ------------------------------------------------------------------------------------------------------------------------------------- towers, made in the world
def octagon_shell(S, cx, cz, apothem, y0, y1, cols, mat, t=0.7, cols_by_face=None, core=True):
    """A shaft of eight faces from y0 to y1, each cut by `cols` (a list of openings written about the face centre), with a core of dark stone inside."""
    use(S)
    fw = 2.0 * apothem * math.tan(math.radians(22.5))
    if core:
        S.cyl(cx, cz, apothem * 0.93 / math.cos(math.radians(22.5)), y0, y1, 8, "interior")
    for k in range(8):
        cc = cols_by_face(k) if cols_by_face else cols
        m = S.mark()
        hs.wall(-fw / 2.0, fw / 2.0, y0, y1, cc, mat, zf=-apothem, t=t)
        S.rot(m, (0, 0, 0), (0, 1, 0), 45.0 * k + 22.5)
        S.shift(m, (cx, 0, cz))


def octagon_ring(S, cx, cz, r, y0, y1, mat="stone"):
    S.cyl(cx, cz, r / math.cos(math.radians(22.5)), y0, y1, 8, mat)


def spire(S, cx, cz, r, y0, h, mat, n=8, world="both"):
    S.cyl(cx, cz, r / math.cos(math.radians(180.0 / n)), y0, y0 + h, n, mat, world, r1=0.06)


def cone_roof(S, cx, cz, r, y0, h, mat, n=10, world="both", r1=0.12):
    S.cyl(cx, cz, r, y0, y0 + h, n, mat, world, r1=r1)


def clock_tower(S, cx, cz, y0, fwd):
    """The clock tower of the west: a square tower of 6.4 m and 25 m with an arched way through its foot (the way from the plaza to the garden lane, along `fwd`), string courses, slits, a
    clock on two faces, an open belfry of four arches with a bell, a cornice on brackets and a pyramid roof with a vane. In B the roof is open at one corner. Built about (cx, cz)."""
    use(S)
    yaw = math.degrees(math.atan2(fwd[0], fwd[1]))
    w = d = 6.4
    m0 = S.mark()
    H = 19.0
    pw = 2.9
    pc = [arch_col(w / 2.0, pw, 0.0, 2.7)]
    S.box(0.4, (w - pw) / 2.0 - 0.1, 0.0, 5.0, 0.4, d - 0.4, "interior")
    S.box((w + pw) / 2.0 + 0.1, w - 0.4, 0.0, 5.0, 0.4, d - 0.4, "interior")
    S.box(0.4, w - 0.4, 3.4, H, 0.4, d - 0.4, "interior")
    S.box(0.0, w, 0.0, 0.05, 0.0, d, "ground")
    for side in ("front", "back"):
        face(S, side, w, d, 0.0, 5.0, pc, "stone", t=1.0)
        dress_arches(S, side, w, d, pc)
    for side in ("left", "right"):
        face(S, side, w, d, 0.0, 5.0, [], "stone", t=0.8)
    S.box(0.0, w, 3.3, 3.5, 0.0, d, "stone_dark")
    ys = [5.0, 9.4, 14.0]
    for k in range(len(ys)):
        y1 = ys[k + 1] if k + 1 < len(ys) else H
        yb = ys[k]
        for side in ("front", "back", "left", "right"):
            cols = [arch_col((w if side in ("front", "back") else d) / 2.0, 0.7, yb + 1.0, yb + 2.0 + 0.7 * (k == 0))]
            if k == 1 and side == "front":
                cols = [rect_col(w / 2.0, 1.1, yb + 0.9, yb + 2.5)]
            face(S, side, w, d, yb, y1, cols, "plaster_pale", t=0.7)
        band(S, w, d, yb - 0.1, "stone", 0.22, 0.3)
    clock_face(S, w / 2.0, 11.4, 0.0, 1.35)
    mb = S.mark()
    clock_face(S, w / 2.0, 11.4, 0.0, 1.35)
    S.rot(mb, (w / 2.0, 0.0, d / 2.0), (0, 1, 0), 180.0)
    yb = H
    band(S, w, d, yb, "stone", 0.35, 0.4)
    bel = [arch_col(w / 2.0, 3.0, yb + 0.5, yb + 3.0)]
    for side in ("front", "back", "left", "right"):
        face(S, side, w, d, yb + 0.4, yb + 4.8, bel, "stone_b", t=0.8)
        dress_arches(S, side, w, d, bel)
    S.box(0.0, w, yb + 0.4, yb + 0.5, 0.0, d, "stone_dark")
    S.cyl(w / 2.0, d / 2.0, 0.85, yb + 1.4, yb + 2.7, 12, "wood_old", r1=0.35)
    cornice(S, w, d, yb + 4.8, 0.5)
    for k in range(5):
        xk = 0.4 + k * (w - 0.8) / 4.0
        S.box(xk - 0.12, xk + 0.12, yb + 4.45, yb + 4.8, -0.38, 0.0, "stone")
        S.box(xk - 0.12, xk + 0.12, yb + 4.45, yb + 4.8, d, d + 0.38, "stone")
    mr = S.mark()
    hip_roof(S, w, d, yb + 5.1, 6.4, "roof", overhang=0.7)
    S.retag(mr, "A")
    hip_roof(S, w, d, yb + 5.1, 6.4, "roof", "B", overhang=0.7)
    S.box(w - 2.2, w + 0.8, yb + 5.2, yb + 7.5, d - 2.0, d + 0.8, "interior", "B")
    S.cyl(w / 2.0, d / 2.0, 0.06, yb + 11.4, yb + 13.6, 6, "iron")
    S.box(w / 2.0 - 0.6, w / 2.0 + 0.6, yb + 12.9, yb + 13.1, d / 2.0 - 0.02, d / 2.0 + 0.02, "iron")
    S.shift(m0, (-w / 2.0, 0.0, -d / 2.0))
    S.rot(m0, (0, 0, 0), (0, 1, 0), yaw)
    S.shift(m0, (cx, y0, cz))
    return H + 11.5


def water_tower(S, cx, cz, y0):
    """The water tower of the east: a stone shaft of eight faces with arched slits, a wooden tank banded with iron on it, a conical roof, an overflow pipe, the lockmaster's door at the foot.
    A: the tank is full; B: the staves have sprung and the tank is open on one side."""
    use(S)
    ap = 3.0
    octagon_shell(S, cx, cz, ap, y0 - 1.0, y0 + 10.0, [], "stone_wall", t=0.7,
                  cols_by_face=lambda k: [arch_col(0.0, 0.85, y0 + 5.2, y0 + 6.6)] if k % 2 == 0 else [arch_col(0.0, 0.85, y0 + 7.8, y0 + 9.0)])
    octagon_ring(S, cx, cz, ap + 0.35, y0 + 4.3, y0 + 4.7)
    octagon_ring(S, cx, cz, ap + 0.55, y0 + 10.0, y0 + 10.5)
    m = S.mark()
    S.box(-0.9, 0.9, y0, y0 + 2.6, -ap - 0.05, -ap + 0.7, "door")
    S.prism_x([(-ap - 0.1, y0 + 2.6), (-ap - 0.1, y0 + 2.9), (-ap + 0.5, y0 + 3.2), (-ap + 0.5, y0 + 2.6)], -1.1, 1.1, "stone")
    S.rot(m, (0, 0, 0), (0, 1, 0), 22.5)
    S.shift(m, (cx, 0, cz))
    S.cyl(cx, cz, 4.7, y0 + 10.5, y0 + 15.5, 16, "wood")
    for k in range(3):
        S.cyl(cx, cz, 4.78, y0 + 11.0 + 1.9 * k, y0 + 11.2 + 1.9 * k, 16, "iron")
    S.cyl(cx, cz, 4.9, y0 + 15.5, y0 + 15.9, 16, "stone")
    cone_roof(S, cx, cz, 5.0, y0 + 15.9, 4.2, "roof", 16, r1=0.18)
    S.cyl(cx, cz, 0.06, y0 + 20.0, y0 + 22.0, 6, "iron")
    S.cyl(cx + 3.3, cz, 0.25, y0 + 4.5, y0 + 10.8, 8, "iron")
    S.box(cx + 3.0, cx + 4.2, y0 + 4.2, y0 + 4.6, cz - 0.4, cz + 0.4, "iron")
    S.box(cx + 1.5, cx + 5.0, y0 + 12.0, y0 + 15.4, cz - 1.8, cz + 1.8, "interior", "B")
    return y0 + 22.0


def lighthouse(S, cx, cz, y0, house_y=None):
    """The lighthouse of the headland: a round tower of white stone tapering to the gallery, three tiers of slits, a gallery with a rail, a lantern room of iron and glass, a roof with a ball
    and a vane, and the keeper's house with a chimney. A: the lantern is lit; B: dark. 30 m."""
    use(S)
    ap = 3.3
    S.cyl(cx, cz, 5.4, y0 - 3.0, y0 + 1.2, 12, "stone_wall")
    S.cyl(cx, cz, 4.9, y0 + 1.2, y0 + 1.7, 12, "stone")
    S.cyl(cx, cz, ap, y0 + 1.7, y0 + 21.0, 12, "plaster_pale", r1=2.35)
    for k in range(3):
        yy = y0 + 4.0 + 5.2 * k
        S.cyl(cx, cz, ap - 0.8 * (yy - y0) / 19.0 * 0.5 + 0.18, yy, yy + 0.24, 12, "stone")
        for a in (0, 120, 240):
            ang = math.radians(a + 30 * k)
            rr = ap - 0.82 * (yy + 1.0 - y0) / 19.0 * 0.5
            S.box(cx + rr * math.sin(ang) - 0.2, cx + rr * math.sin(ang) + 0.2, yy + 0.5, yy + 1.8, cz + rr * math.cos(ang) - 0.2, cz + rr * math.cos(ang) + 0.2, "glass")
    S.cyl(cx, cz, 3.2, y0 + 21.0, y0 + 21.5, 12, "stone")
    S.cyl(cx, cz, 3.3, y0 + 21.5, y0 + 21.7, 12, "iron")
    for k in range(16):
        a = TAU * k / 16
        S.box(cx + 3.1 * math.cos(a) - 0.03, cx + 3.1 * math.cos(a) + 0.03, y0 + 21.7, y0 + 22.7, cz + 3.1 * math.sin(a) - 0.03, cz + 3.1 * math.sin(a) + 0.03, "iron")
    S.cyl(cx, cz, 3.1, y0 + 22.6, y0 + 22.75, 16, "iron")
    S.cyl(cx, cz, 2.0, y0 + 21.7, y0 + 25.0, 12, "lantern", "A")
    S.cyl(cx, cz, 2.0, y0 + 21.7, y0 + 25.0, 12, "glass", "B")
    for k in range(12):
        a = TAU * k / 12
        S.box(cx + 2.02 * math.cos(a) - 0.05, cx + 2.02 * math.cos(a) + 0.05, y0 + 21.7, y0 + 25.0, cz + 2.02 * math.sin(a) - 0.05, cz + 2.02 * math.sin(a) + 0.05, "iron")
    S.cyl(cx, cz, 2.5, y0 + 25.0, y0 + 25.4, 12, "iron")
    cone_roof(S, cx, cz, 2.5, y0 + 25.4, 2.6, "roof", 12, r1=0.1)
    S.cyl(cx, cz, 0.28, y0 + 27.9, y0 + 28.3, 8, "iron")
    S.cyl(cx, cz, 0.05, y0 + 28.3, y0 + 30.0, 5, "iron")
    hx, hz = cx - 11.0, cz + 4.0
    hy = y0 if house_y is None else house_y                      # the floor of the keeper's house: its own ground, and a footing of stone down to it on the slope below
    S.box(hx - 4.4, hx + 4.4, hy - 8.0, hy, hz - 3.4, hz + 3.4, "stone_wall")
    S.box(hx - 4.0, hx + 4.0, hy, hy + 3.6, hz - 3.0, hz + 3.0, "plaster_pale")
    S.prism_x([(hz - 3.5, hy + 3.6), (hz, hy + 5.9), (hz + 3.5, hy + 3.6)], hx - 4.4, hx + 4.4, "roof")
    S.box(hx - 0.5, hx + 0.5, hy, hy + 2.0, hz - 3.04, hz - 2.95, "door")
    for sx in (-2.2, 2.2):
        S.box(hx + sx - 0.4, hx + sx + 0.4, hy + 1.2, hy + 2.4, hz - 3.04, hz - 2.95, "glass_lit", "A")
        S.box(hx + sx - 0.4, hx + sx + 0.4, hy + 1.2, hy + 2.4, hz - 3.04, hz - 2.95, "glass", "B")
    S.box(hx + 2.0, hx + 2.8, hy + 3.6, hy + 6.2, hz - 0.4, hz + 0.4, "stone")
    return y0 + 30.0


def bell_tower(S, cx, cz, y0, h=6.0):
    """The night bell tower on the cliff: an octagonal shaft with slits, a belfry of eight arches with a bell, a stone spire. B: the bell has fallen and lies at the foot."""
    use(S)
    ap = 2.2
    octagon_shell(S, cx, cz, ap, y0 - 1.5, y0 + h, [], "plaster_pale", t=0.6, cols_by_face=lambda k: [arch_col(0.0, 0.5, y0 + 3.0, y0 + 4.2)] if k % 2 == 0 else [])
    octagon_ring(S, cx, cz, ap + 0.3, y0 + h, y0 + h + 0.4)
    octagon_shell(S, cx, cz, ap - 0.1, y0 + h + 0.4, y0 + h + 4.2, [], "stone_b", t=0.5, cols_by_face=lambda k: [arch_col(0.0, 1.3, y0 + h + 0.9, y0 + h + 2.9)], core=False)
    S.cyl(cx, cz, 0.45, y0 + h + 1.2, y0 + h + 2.5, 10, "wood_old", "A", r1=0.2)
    S.cyl(cx + 2.8, cz, 0.45, y0 - 0.2, y0 + 0.9, 10, "wood_old", "B", r1=0.2)
    octagon_ring(S, cx, cz, ap + 0.4, y0 + h + 4.2, y0 + h + 4.6)
    spire(S, cx, cz, ap + 0.4, y0 + h + 4.6, 4.0, "slate", 8)          # short: the town has one highest thing, the mast of the Rock (docs/DESIGN.md 7.16)
    S.cyl(cx, cz, 0.05, y0 + h + 8.6, y0 + h + 9.6, 5, "iron")
    return y0 + h + 9.6


def church_rock(S, cx, cz, y0):
    """The church of the Rock: an octagon of stone with eight arched windows, string courses, buttresses on four faces, a ribbed drum, a dome with a lantern. B: the lantern is gone and one
    rib of the dome is open."""
    use(S)
    ap = 5.4
    octagon_shell(S, cx, cz, ap, y0, y0 + 10.0, [], "stone_wall", t=0.8,
                  cols_by_face=lambda k: [arch_col(0.0, 1.1, y0 + 3.0, y0 + 5.6)] if k % 2 == 0 else [arch_col(0.0, 0.8, y0 + 4.0, y0 + 6.0)])
    octagon_ring(S, cx, cz, ap + 0.3, y0 + 7.6, y0 + 8.0)
    octagon_ring(S, cx, cz, ap + 0.5, y0 + 10.0, y0 + 10.6)
    for k in range(0, 8, 2):                                                                              # buttresses on four faces
        m = S.mark()
        S.prism_x([(-ap, y0), (-ap, y0 + 8.4), (-ap - 0.3, y0 + 8.4), (-ap - 1.0, y0 + 4.0), (-ap - 1.0, y0)], -0.45, 0.45, "stone")
        S.rot(m, (0, 0, 0), (0, 1, 0), 45.0 * k + 22.5)
        S.shift(m, (cx, 0, cz))
    S.cyl(cx, cz, ap * 0.8, y0 + 10.6, y0 + 12.6, 16, "stone_b")
    S.cyl(cx, cz, ap * 0.8, y0 + 12.6, y0 + 17.2, 16, "roof", r1=0.9)
    S.cyl(cx, cz, 1.0, y0 + 17.2, y0 + 19.6, 8, "plaster_pale", "A")
    S.cyl(cx, cz, 1.2, y0 + 19.6, y0 + 20.0, 8, "stone", "A")
    cone_roof(S, cx, cz, 1.1, y0 + 20.0, 1.8, "roof", 8, "A", 0.05)
    S.cyl(cx, cz, 0.05, y0 + 21.8, y0 + 23.2, 5, "iron", "A")
    S.box(cx + 1.0, cx + 4.0, y0 + 13.0, y0 + 16.0, cz - 1.5, cz + 1.5, "interior", "B")
    return y0 + 23.2


MAST_LAMP_Y = 47.2   # UNITS: metres over the foot of the tower: the middle of the three lamps of the signal mast
MAST_YARD = 4.8      # UNITS: metres from the mast to the lamp at each end of its yard


def tower_rock(S, cx, cz, y0):
    """The tower of the Rock: an octagonal shaft of 7 m across and 29 m high of pale stone with five bands, slits in rows, a belfry of eight arches with the bell, a stone spire and the mast
    of the three lamps (A: dark glass lamps; B: the spire broken at the top and the mast leaning). The mast is the one thing that the whole town sees."""
    use(S)
    ap = 3.5
    octagon_shell(S, cx, cz, ap, y0, y0 + 24.0, [], "plaster_pale", t=0.7,
                  cols_by_face=lambda k: [arch_col(0.0, 0.55, y0 + 4.0 + 5.0 * j, y0 + 5.2 + 5.0 * j) for j in range(4)] if k % 2 == 0
                  else [rect_col(0.0, 0.5, y0 + 6.5 + 5.0 * j, y0 + 7.7 + 5.0 * j) for j in range(3)])
    for j in range(1, 5):
        octagon_ring(S, cx, cz, ap + 0.18, y0 + 5.0 * j - 0.15, y0 + 5.0 * j + 0.15)
    octagon_ring(S, cx, cz, ap + 0.5, y0 + 24.0, y0 + 24.5)
    octagon_shell(S, cx, cz, ap - 0.15, y0 + 24.5, y0 + 29.0, [], "stone_b", t=0.5, cols_by_face=lambda k: [arch_col(0.0, 1.8, y0 + 25.2, y0 + 27.6)], core=False)
    S.cyl(cx, cz, 0.7, y0 + 25.4, y0 + 26.9, 10, "wood_old")
    octagon_ring(S, cx, cz, ap + 0.5, y0 + 29.0, y0 + 29.5)
    ms = S.mark()
    spire(S, cx, cz, ap + 0.5, y0 + 29.5, 9.0, "slate", 8)
    S.retag(ms, "A")
    S.cyl(cx, cz, ap + 0.5, y0 + 29.5, y0 + 35.0, 8, "slate", "B", r1=0.9)
    # the mast, its yard and its lamps are "mast" and "mast_glass": drawn and not solid (no body is ever there, and a ray to a lamp must not stop at the lamp)
    S.cyl(cx, cz, 0.12, y0 + 38.5, y0 + 49.0, 6, "mast", "A")
    S.cyl(cx, cz, 0.14, y0 + 35.0, y0 + 49.0, 6, "mast", "B")
    S.box(cx - MAST_YARD - 0.6, cx + MAST_YARD + 0.6, y0 + MAST_LAMP_Y + 1.8, y0 + MAST_LAMP_Y + 2.0, cz - 0.08, cz + 0.08, "mast")    # the yard of the three lamps
    for dx in (-MAST_YARD, 0.0, MAST_YARD):                                    # the lamps hang from it; the game draws them as its emblems (they light up)
        S.cyl(cx + dx, cz, 0.9, y0 + MAST_LAMP_Y - 0.9, y0 + MAST_LAMP_Y + 0.9, 8, "mast_glass")
        S.cyl(cx + dx, cz, 0.05, y0 + MAST_LAMP_Y + 0.9, y0 + MAST_LAMP_Y + 1.8, 4, "mast")
    return y0 + 49.0
