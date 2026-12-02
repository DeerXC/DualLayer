"""shots.py - the town seen from every place of the plan at the height of the eye, in A and in B, as one sheet (`dlmap shots`).

A picture of each place (map_graph.NODES) from where a body would stand there (the floor of the moment at the place, the eye 1.55 m over it), looking along the first way that leaves
it, is drawn small by render3d.py, and all of them are laid out on one sheet: a row for each place, A on the left and B on the right, with its key, its name and the floor it stands
on. It is the look of the whole town in one picture, to be read before and after a change of the map: what the checks of `dlmap check` count is seen here. The town is the one of
the game (the six puzzle scenes in B before their acts); what is far from the eye or behind it is left out of each picture, so that a sheet of 69 places takes minutes and not an
hour. A sheet of two runs side by side (`--before FILE`) shows what a change did.

    python tools/dlmap.py shots [--only KEY ...] [--before FILE] [--out FILE]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import map_graph as mg  # noqa: E402
import puzzle_view as pv  # noqa: E402
import town_export as te  # noqa: E402
from render3d import Cam, Scene, render  # noqa: E402

EYE = 1.55            # UNITS: metres over the floor (Player::Settings::eyeHeight)
TILE = (400, 225)     # UNITS: pixels of one picture
FOV = 75.0            # UNITS: degrees, vertical
REACH = 90.0          # UNITS: metres: what is further from the eye is not drawn (the fog has taken most of it)
CONE = 72.0           # UNITS: degrees: the half angle round the look that is drawn (the picture is 66 degrees wide each side)
PITCH = -0.06         # UNITS: radians: the look is a little down, as a player walking looks
LABEL = 18            # UNITS: pixels of the band of text over a row
MOMENTS = (("A", "A", "A"), ("B", "B0", "B"))   # the label, the state of puzzle_view.filtered, the world of the renderer


def floors_of(world, moment):
    """The floors (faces that look up, solid or ground) of a moment of the town, to stand on."""
    S = world.S
    T = np.asarray(S.tris, np.float64)
    mats = np.asarray(S.mats).astype(str)
    keep = {"A": ("both", "A"), "B": ("both", "B", "B0")}[moment]
    w = np.isin(np.asarray(S.worlds), keep) & ~np.isin(mats, list(te.SOFT | te.WATER | te.SKIP)) & ~np.char.startswith(mats, "tread_")
    n, ln = te.normals(T)
    return te.Floors(T[w & (np.abs(n[:, 1]) > 0.6) & (ln > 1e-9)])          # either winding, as the game


def standpoint(floors, key):
    """Where the eye is at a place of the plan in a moment: (eye, the yaw it looks along, the floor or None when the moment has none there)."""
    x, z, y = mg.place(key)
    px, py, pz = te.stand_at(floors, x, z, y)
    found = floors.under(px, pz, py - 0.4, py + 0.4) is not None
    return (px, py + EYE, pz), te.yaw_toward(key), (py if found else None)


def near_scene(scene, eye, yaw):
    """The part of a scene that a picture from `eye` looking along `yaw` can show: in front of the eye and within REACH."""
    T = scene.T
    c = T.mean(axis=1)
    d = c - np.asarray(eye)
    fx, fz = math.sin(yaw), math.cos(yaw)
    dist = np.sqrt(np.einsum("ij,ij->i", d, d))
    ahead = (d[:, 0] * fx + d[:, 2] * fz) / np.maximum(np.hypot(d[:, 0], d[:, 2]), 1e-6)
    radius = np.sqrt(((T - c[:, None, :]) ** 2).sum(axis=2).max(axis=1))            # a big face near the eye is kept whatever the angle of its middle
    focal = 0.5 * TILE[1] / math.tan(math.radians(FOV / 2.0))
    seen = radius / np.maximum(dist, 1e-3) * focal > 0.6                             # smaller than about a pixel: not drawn
    keep = (dist < REACH) & seen & ((ahead > math.cos(math.radians(CONE))) | (dist < radius + 4.0))
    out = Scene()
    idx = np.where(keep)[0]
    out.tris = [scene.tris[i] for i in idx]
    out.mats = [scene.mats[i] for i in idx]
    out.worlds = ["both"] * len(idx)
    return out


def without_pictures(S, state):
    """One state of the town as a scene, without what only the pictures of the scenes have (the traveller, the lantern set down): the game has its own."""
    hidden = np.zeros(len(S.tris), bool)
    for first, end in getattr(S, "picture_only", []):
        hidden[first:end] = True
    keep = {"A": ("both", "A"), "B0": ("both", "B", "B0")}[state]
    out = Scene()
    idx = [i for i, w in enumerate(S.worlds) if w in keep and not hidden[i]]
    out.tris = [S.tris[i] for i in idx]
    out.mats = [S.mats[i] for i in idx]
    out.worlds = ["both"] * len(idx)
    out.T = np.asarray(out.tris, np.float64)
    return out


def picture(scene, world, eye, yaw):
    """One picture (an image of TILE) of a scene from `eye` along `yaw`."""
    fx, fz = math.sin(yaw) * math.cos(PITCH), math.cos(yaw) * math.cos(PITCH)
    cam = Cam(eye, (eye[0] + fx, eye[1] + math.sin(PITCH), eye[2] + fz), FOV, TILE[0], TILE[1])
    box = ((eye[0] - 32.0, eye[1] - 20.0, eye[2] - 32.0), (eye[0] + 32.0, eye[1] + 30.0, eye[2] + 32.0))   # shadows near the eye only
    im = render(near_scene(scene, eye, yaw), world, cam, pv.PAL, pv.KINDS, pv.EMISSIVE, ss=1, shadow_res=1024, shadow_box=box, fog=0.004, ink_fade=(60.0, 300.0))
    return Image.fromarray((np.clip(im, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8))


_SCENES = {}


def _init(scenes):
    """A worker of the pool: the scenes of the two moments, given once."""
    _SCENES.update(scenes)


def _draw(task):
    label, rworld, eye, yaw = task
    return np.asarray(picture(_SCENES[label], rworld, eye, yaw))


def sheet(world, keys, jobs=None, say=print):
    """The sheet of the places `keys`: an image, and the places where a moment has no floor (key, moment). The pictures are drawn by `jobs` processes (the processors
    less one by default: each picture is a few seconds of one processor)."""
    scenes = {label: without_pictures(world.S, state) for label, state, _ in MOMENTS}
    floors = {label: floors_of(world, label) for label, _, _ in MOMENTS}
    tasks, rows, missing = [], [], []
    for key in keys:
        heights = []
        for label, _, rworld in MOMENTS:
            eye, yaw, floor = standpoint(floors[label], key)
            if floor is None:
                missing.append((key, label))
            tasks.append((label, rworld, eye, yaw))
            heights.append("%s %s" % (label, "floor %.1f" % floor if floor is not None else "NO FLOOR"))
        x, z, _ = mg.place(key)
        rows.append("%-4s %s  (%.0f, %.0f)   %s" % (key, mg.NODES[key][0], x, z, "   ".join(heights)))
    jobs = max(1, (os.cpu_count() or 2) - 1) if jobs is None else max(1, jobs)
    t0 = time.time()
    images = []
    if jobs == 1:
        _init(scenes)
        for k, task in enumerate(tasks):
            images.append(_draw(task))
            if k % 2 == 1:
                say("  %d/%d places, %.0f s" % (k // 2 + 1, len(keys), time.time() - t0))
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=jobs, initializer=_init, initargs=(scenes,)) as pool:
            for k, im in enumerate(pool.map(_draw, tasks)):
                images.append(im)
                if k % 2 == 1 and (k // 2) % 10 == 9:
                    say("  %d/%d places, %.0f s" % (k // 2 + 1, len(keys), time.time() - t0))
    W, H = 2 * TILE[0] + 6, len(keys) * (TILE[1] + LABEL + 4)
    out = Image.new("RGB", (W, H), (24, 24, 28))
    draw = ImageDraw.Draw(out)
    for r, text in enumerate(rows):
        y0 = r * (TILE[1] + LABEL + 4)
        draw.text((4, y0 + 3), text, fill=(235, 225, 200))
        for c in range(2):
            out.paste(Image.fromarray(images[2 * r + c]), (c * (TILE[0] + 6), y0 + LABEL))
    say("  %d pictures in %.0f s with %d process(es)" % (len(tasks), time.time() - t0, jobs))
    return out, missing


def side_by_side(before, after):
    """Two sheets of the same places next to each other: before on the left, after on the right."""
    h = max(before.height, after.height)
    out = Image.new("RGB", (before.width + after.width + 12, h + 20), (12, 12, 14))
    ImageDraw.Draw(out).text((4, 4), "before", fill=(235, 225, 200))
    ImageDraw.Draw(out).text((before.width + 16, 4), "after", fill=(235, 225, 200))
    out.paste(before, (0, 20))
    out.paste(after, (before.width + 12, 20))
    return out
