"""The island as the town of the game (data/town.dlt): every triangle with its moments, kind and material; the places and streets; the things of the first question;
the lamps, the overlooks and the plan of the map.

The island is built in x east, y north, z up; the game is x east, y up, z north (left-handed): (x, y, z) goes to (x, z, y). A triangle that is the same in A and in B
(the ground, a house) is written once with both moments; what the body can stand on is solid or terrain, what is only drawn (windows, planting, treads) is overlay.
"""
import functools
import math
from pathlib import Path

import numpy as np

import dlt
import moved
from island import ground as G, land as L, mesh as M, palette as P, spec, terrain as T, world
from island.parts import beds, church, edges, lighthouse, looks, prepare, q1, q2, q4, scenes

from . import art, png
from .materials import Materials, accent, fit, hex_colour, light_of
from .places import places_of, streets_of
from .plan import plan_of

MOMENT = {"A": dlt.A, "B": dlt.B, "AB": dlt.BOTH}
OVERLOOKED = ("stair head", "shed roofs view")      # views of the table of finds that spec.OVERLOOKS already has (overlooks 1 and 2)
ROOT = Path(__file__).resolve().parents[3]          # the repository: spec.ART names its files from there
SEA_BED_Z = T.SEA_FLOOR    # the floor under the sea beyond the ring of the ground: the level of the sea bed of the ring


def to_game(v):
    """Island coordinates (..., 3) to the game's: x, z up, y."""
    return np.asarray(v)[..., [0, 2, 1]]


def merge(sa, sb):
    """The union of the triangles of A and of B, each with the moments it is in. A triangle that is the same in both (the same corners, role and colour) is one."""
    def rows(s):
        V, C, _E, _K, _S, R, X = s
        return np.concatenate([np.rint(V.reshape(len(V), 9) * 1000).astype(np.int64), R[:, None].astype(np.int64), np.rint(C * 100).astype(np.int64), X[:, None].astype(np.int64)], axis=1)
    ra, rb = rows(sa), rows(sb)
    _, ia, inv = np.unique(np.concatenate([ra, rb]), axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    mask = np.zeros(len(ia), np.uint8)
    mask[inv[:len(ra)]] |= dlt.A
    mask[inv[len(ra):]] |= dlt.B
    both = [np.concatenate([a, b]) for a, b in zip(sa, sb)]
    return [x[ia] for x in both], mask


class Soup:
    """Triangles of the town with, for each, its material, kind and moments (lists that are joined at the end)."""

    def __init__(self):
        self.parts = []

    def add(self, V, ids, kind, moments):
        n = len(V)
        self.parts.append((np.asarray(V, np.float32).reshape(n, 3, 3), np.broadcast_to(np.asarray(ids, np.uint16), (n,)),
                           np.broadcast_to(np.asarray(kind, np.uint8), (n,)), np.broadcast_to(np.asarray(moments, np.uint8), (n,))))

    def arrays(self):
        return [np.concatenate([p[k] for p in self.parts]) for k in range(4)]


def sea(t, mats, soup):
    """The bed far out, the water of both moments, and the high tide over the rocks of the east cove (A only)."""
    x0, x1, y0, y1 = T.X0 - 15, T.X1 + 15, T.Y0 - 15, T.Y1 + 15
    z = SEA_BED_Z
    soup.add([[(x0, y0, z), (x1, y0, z), (x1, y1, z)], [(x0, y0, z), (x1, y1, z), (x0, y1, z)]], mats.plain("sea bed", (0.55, 0.50, 0.46)), dlt.TERRAIN, dlt.BOTH)
    water = mats.plain("water", (0.30, 0.48, 0.62))
    xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    quads = []
    for (a, b, c, d) in ((x0, y0, xm, ym), (xm, y0, x1, ym), (x0, ym, xm, y1), (xm, ym, x1, y1)):
        w = spec.WATER_Z
        quads += [[(a, b, w), (c, b, w), (c, d, w)], [(a, b, w), (c, d, w), (a, d, w)]]
    soup.add(quads, water, dlt.WATER, dlt.BOTH)
    soup.add(edges.tide(t), water, dlt.WATER, dlt.A)


def things_of(t, blds, mats):
    """The things of the town in the game's coordinates: the first question, the marks of the table of finds, the second question and the small favour."""
    out = []
    walls = world.wall_faces(blds, world.shared(t, blds).plan)          # the faces a drawn mark is put on
    for th in q1.things(walls, t["finds"]) + q2.stall_things(t) + church.church_things(t, blds) + q4.child_things(t, blds) + lighthouse.keeper_things(blds)[0]:
        boxes = [(state, MOMENT[moment], mats.thing(mat), (c[0], c[2], c[1]), (hf[0], hf[2], hf[1]), (rest[0] if rest else 0.0), looks.in_game(rest[1] if len(rest) > 1 else '', hf))
                 for state, moment, mat, c, hf, *rest in th["boxes"]]           # rest: the yaw, and the name of the look (island/parts/looks.py)
        h = th["handle"]
        out.append((th["name"], th["verb"], (h[0], h[2], h[1]), boxes, th["item"], th["after"], th["text"], looks.label(th["name"])))
    return out


SITES = {"soil": dlt.SOIL, "sun": dlt.SUN, "roof": dlt.ROOF, "wall": dlt.WALL, "sea": dlt.SEA}


def slots_of(mats):
    """The slots and the big things of preparing the future (island/parts/prepare.py) in the game's coordinates: (x, up, z), and a half of (length, thickness, width)."""
    slots, bigs = prepare.slots_and_bigs()
    out_slots = [(n, (at[0], at[2], at[1]), yaw, sum(SITES[s] for s in sites), spans) for n, at, yaw, sites, spans in slots]
    out_bigs = [(n, stuff, mats.thing(colour), half, home, looks.in_game(looks.BIG_LOOKS.get(n, ''), (half[0], half[2], half[1]))) for n, stuff, colour, half, home in bigs]   # a half of the game (x, up, z) is (u, w, v) of the plan
    for colour in prepare.TREE_COLOURS:                                # a seed that grows is drawn in these (Carry.h finds them by name)
        mats.thing(colour)
    return out_slots, out_bigs


def first_frame():
    """(yaw, pitch) of the first frame: between the bearing of the wreck and that of the lighthouse, looking a little up (docs/DESIGN.md 10.6)."""
    sx, sy, _sz = spec.FIRST_FRAME
    (lx, ly), (wx, wy) = spec.LIGHTHOUSE, spec.WRECK_XY
    return 0.5 * (math.atan2(wx - sx, wy - sy) + math.atan2(lx - sx, ly - sy)), spec.FIRST_FRAME_PITCH


def make_town(record=None):
    """The `dlt.TownFile` of the island. A dict given as `record` receives the snapshot of the island that moved.py compares between two builds."""
    t, blds = world.build_world()
    sh = world.shared(t, blds)
    out = dlt.TownFile(sea=-0.2)                                       # the game's sea lies 0.2 m under the water of the harbour: no two planes at one height
    for w in ("A", "B"):                                               # the light of each moment from its palette (island/palette.py)
        l = light_of(w)
        out.light[w] = (dlt.TO_LIGHT[w], l["sun"], l["sky_top"], l["horizon"], l["bounce"], l["fog"], l["mist"])
    mats = Materials(out)
    soup = Soup()
    gv, _cell = G.triangles(t)                                         # the ground: terrain of both moments, level cells merged, one material: its colour is
    ground = mats.plain("ground", hex_colour(P.GROUND["grass"]))       # the map of the kinds (ground_of), the material's only where a town has none
    kinds = G.kinds(t)
    rock_v, rock_c = beds.island_rock(t, gv, kinds, world.in_art_ground)                            # the rocks on the steep rock (parts/beds.py), solid
    in_art = world.in_art_ground(gv.mean(axis=1))                      # the art's ground: colliders, its rock of a material of its own (town/area.py)
    art_rock = in_art & G.drawn_as_rock(kinds, gv)
    soup.add(gv[~art_rock], ground, np.where(in_art[~art_rock], dlt.COLLIDER, dlt.TERRAIN), dlt.BOTH)
    soup.add(gv[art_rock], mats.plain("ground rock", hex_colour(P.GROUND["rock"])), dlt.COLLIDER, dlt.BOTH)
    faces = np.asarray(t["cliffs"]["tris"], np.float64)                # the faces of the cliffs are drawn as the ground is, smooth, by the map of the kinds
    faces = faces[~world.in_art_ground(faces.mean(axis=1))]            # (their colliders are world.objects'; an area of art draws its own rock)
    soup.add(faces, ground, dlt.TERRAIN, dlt.BOTH)
    n_ground = len(gv) + len(faces)
    out.ground = ground_of(t, kinds)
    objects_a, objects_b = (world.objects(t, blds, w, sh, art=art_triangles(w)) for w in ("A", "B"))
    if record is not None:
        record.update(moved.take(t, blds, sh, objects_a, objects_b, gv))
    (ov, oc, _oe, _ok, _os, orole, osolid), omask = merge(objects_a, objects_b)
    soup.add(ov, mats.many(orole, oc), np.select([osolid == M.COLLIDER, osolid == 1], [dlt.COLLIDER, dlt.SOLID], dlt.OVERLAY), omask)
    soup.add(rock_v, mats.many(np.full(len(rock_v), M.ROLE_ID["rock"]), rock_c), dlt.SOLID, dlt.BOTH)     # the rocks: they stop the body and the camera
    sea(t, mats, soup)
    art_ground(soup, ground)                                           # drawn instead of the ground under the art, through its shader (DESIGN 7.13)
    V, ids, kinds, moments = soup.arrays()
    rock = np.zeros(len(V), bool)                                      # the ground's: its colliders and the faces of the cliffs (parts/cliffs.py) are read on
    rock[:n_ground] = True                                             # the map from the height field, not as buildings
    rock[n_ground:n_ground + len(ov)] = orole == M.ROLE_ID["rock"]
    rock[n_ground + len(ov):n_ground + len(ov) + len(rock_v)] = True
    V = to_game(V).astype(np.float32)
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    keep = np.linalg.norm(n, axis=1) > 1e-9
    V, ids, kinds, moments, n, rock = V[keep], ids[keep], kinds[keep], moments[keep], n[keep], rock[keep]
    flip = np.isin(kinds, (dlt.TERRAIN, dlt.WATER)) & (n[:, 1] < 0)        # the ground and the water are drawn from above: their front faces up
    V[flip] = V[flip][:, [0, 2, 1]]
    out.add_triangles(V, moments, kinds, ids)
    fs = t["finds"]
    out.finds = fs                                                     # (not written: data/slice.csv is made from it, dlmap build)
    out.lamps = [(x, z, y, r, accent("A" if m == "A" else "B"), i, f, MOMENT[m]) for (x, y, z, r, i, f, m) in q1.town_lamps() + scenes.scene_lamps(fs, sh.marks) + scenes.room_lights(sh.room_lamps)]   # every lamp the warm accent of its moment (palette)
    out.places = places_of(t)
    out.streets = streets_of(t)
    out.things = things_of(t, blds, mats)
    out.slots, out.bigs = slots_of(mats)
    out.overlooks = [(o["text"], float(o["xy"][0]), float(o["z"]), float(o["xy"][1]), 40.0) for o in t["overlooks"].values()]
    out.overlooks += [(f.desc[:60], f.xy[0], f.z, f.xy[1], 40.0) for f in fs if f.kind == "view" and f.id not in OVERLOOKED]     # the views of the table of finds
    sx, sy, _sz = spec.FIRST_FRAME
    out.spawn = (sx, spec.QUAY_Z + 0.05, sy)
    out.yaw, out.pitch = first_frame()
    out.start = 1                                                      # the game starts in B (docs/DESIGN.md 10.6)
    out.plan = plan_of(t, V, kinds, moments, rock)
    art_of(out, mats)
    out.grips = [((float(a[0]), float(z), float(a[1])), (float(b[0]), float(b[1])), MOMENT[m]) for a, b, z, m in q1.grips()]   # island (x, y) to the game's (x, z)
    out.shots = [(name, (sh['eye'][0], sh['eye'][2], sh['eye'][1]), (sh['at'][0], sh['at'][2], sh['at'][1])) for name, sh in spec.SHOTS.items()]   # island (x, y, z) to the game's (x, up, z)
    return out


def ground_of(t, kinds):
    """The map of the kinds of ground and how the terrain's shader draws it (dlt.TownFile.ground, docs/DESIGN.md 7.13): the colour of each kind fitted to each
    moment as a material is, the numbers of land.py, and for each texel its kind and its brush. The map lies over land.BOX; the island's y is the game's z."""
    names = L.GROUND["kinds"] + ("grass_high", "scrub")
    col_a = [fit(hex_colour(P.GROUND[n]), "A") for n in names]
    col_b = [fit(hex_colour(P.GROUND[n]), "B") for n in names]
    slow = (*L.GREYER, L.SCRUB["size"], L.SCRUB["share"], L.BRUSH_WAVE, L.BLEND)
    return (L.GROUND["texel"], T.X0, T.Y0, col_a, col_b, slow, np.stack([kinds, G.brushes(kinds, t["Hc"])], axis=-1))


def art_ground(soup, ground):
    """The ground of the areas whose ground the art draws (spec.ART ground): the meshes of role grass of their pieces, added as terrain of the material
    `ground`, so the terrain's shader draws them with the map of the kinds as it draws the generator's ground (DESIGN 7.13); art_of leaves them out."""
    for area in spec.ART.values():
        for _name, meshes, _ao in art.baked(ROOT / area["baked"]):
            for m in meshes:
                if m.role == M.ROLE_ID["grass"]:
                    tris = m.positions[m.indices]
                    soup.add(tris, np.full(len(tris), ground, np.uint16), dlt.TERRAIN, m.moment)


@functools.lru_cache(maxsize=1)
def art_pieces():
    """The baked pieces of every area of spec.ART (art.baked), read once."""
    return [p for area in spec.ART.values() for p in art.baked(ROOT / area["baked"])]


def art_triangles(moment):
    """The triangles (n, 3, 3) that the art draws in a moment ('A' or 'B'), on the island's axes: the faces a prop hangs on (world.objects)."""
    moment = dlt.A if moment == "A" else dlt.B
    return np.concatenate([m.positions[m.indices] for _n, meshes, _ao in art_pieces() for m in meshes if m.moment & moment and m.role != M.ROLE_ID["grass"]])


def art_of(out, mats):
    """The art meshes of every area of spec.ART (docs/ARCHITECTURE.md, Hand-made art): drawn over what they replace, in the game's axes, and the town's one occlusion map, the
    maps of all their pieces packed together (town/art.py atlas), written to build/art/town_ao.png for `dlt.write` to put beside the town file."""
    pieces = art_pieces()
    rows, meshes = art.atlas(pieces)
    meshes = [m for m in meshes if m.role != M.ROLE_ID["grass"]]            # the art's ground is terrain (art_ground)
    sides = [png.read_grey(ao).shape[0] for _n, _m, ao in pieces if ao is not None]
    if sides:
        side, filled, mb = art.budget(sides)
        print("art: occlusion map %d x %d for %d pieces, %.0f%% filled, %.1f MB on the GPU (budget %d a side)" % (
            side, side, len(sides), 100 * filled, mb, spec.ART_MAP["side"]))
    materials = mats.many([m.role for m in meshes], [m.albedo for m in meshes]) if meshes else []    # one material for each role and colour, shared by every piece
    for m, material in zip(meshes, materials):
        out.art.append((m.moment, (dlt.ART_BOTH if m.both else 0) | (dlt.ART_MAPPED if m.mapped else 0), int(material), to_game(m.positions), to_game(m.normals), m.uvs,
                        m.indices[:, [0, 2, 1]]))          # the swap of y and z mirrors: a triangle wound the other way faces the same side
    if any(m.mapped for m in meshes):
        path = ROOT / "build" / "art" / dlt.ART_MAP
        path.parent.mkdir(parents=True, exist_ok=True)
        png.write_grey(path, rows)
        out.art_map = path
