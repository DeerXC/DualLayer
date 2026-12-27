"""jacket_cut.py - cuts the student's short jacket as pieces of cloth over a generated volume (docs/DESIGN.md 6.7).

    blender -b --python tools/skin/jacket_cut.py -- VOLUME.glb OUT.blend [--pictures DIR]

The volume gives only how far the cloth stands off the trunk; the lines of the pieces are those of the pattern,
data/character/student_jacket.toml. Every piece is a grid of quads: the trunk, two sleeves that grow out of the armholes, two
cuffs, the hem's band, the collar, the lapel, the front with its zip, a pocket, the yoke and four shaped seams.
OUT.blend holds them in the A pose, a named object each; jacket_fit.py binds them to the bones.
"""
import argparse
import math
import pathlib
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import jacket_shape as shape  # noqa: E402

SIDES = (1, -1)                     # her left, her right
ON_LINE = 2e-4                      # metres: a point this near a cutting line lies on it
SHARP = math.radians(50)            # two faces that meet at more than this have a hard edge
COLOURS = {"cloth": (0.42, 0.50, 0.64), "trim": (0.34, 0.41, 0.54), "lining": (0.62, 0.69, 0.78), "zip": (0.80, 0.82, 0.85)}
VIEWS = {"q1": -30, "q2": 35, "q3": 150, "left": 90, "w1": 0, "w3": 180}       # degrees the camera stands round her


# --- Blender: files, pictures

def arguments(description, names):
    """The command line after `--`: the files `names`, and the folder for pictures if any are wanted."""
    parser = argparse.ArgumentParser(description=description)
    for name in names:
        parser.add_argument(name, type=lambda path: str(pathlib.Path(path).resolve()))
    parser.add_argument("--pictures", type=lambda path: pathlib.Path(path).resolve())
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def studio(width, height):
    """Plain grey-room pictures of the scene with a new camera."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.view_settings.view_transform = "Standard"
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    lens = bpy.data.cameras.new("camera")
    lens.angle = math.radians(20)
    scene.camera = bpy.data.objects.new("camera", lens)
    scene.collection.objects.link(scene.camera)


def picture(path, yaw, middle, far, rise=0.10):
    """A picture of `middle` from `far` metres, `yaw` degrees round her from the front, the camera higher by `rise` of `far`."""
    scene = bpy.context.scene
    angle = math.radians(yaw)
    middle = Vector(middle)
    scene.camera.location = middle + Vector((math.sin(angle), -math.cos(angle), rise)) * far
    scene.camera.rotation_euler = (middle - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def load_volume(path):
    """The generated cloth as a tree for rays; its object is not kept."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    source = next(o for o in bpy.data.objects if o.type == "MESH")
    source.data.transform(source.matrix_world)
    tree = BVHTree.FromPolygons([v.co for v in source.data.vertices], [p.vertices for p in source.data.polygons])
    bpy.data.objects.remove(source)
    return tree


# --- the trunk

def farthest(volume, start, way, far=0.6):
    """The distance to the outermost cloth along a ray, None without any; the volume has an inner side too."""
    start, way = Vector(start), Vector(way).normalized()
    found = None
    travelled = 0
    for _ in range(6):
        hit = volume.ray_cast(start + way * travelled, way, far - travelled)
        if hit[0] is None:
            break
        travelled += hit[3] + 1e-4
        found = travelled
    return found


def hemline(p, turn):
    """The height of the hem at each azimuth `turn` (radians): highest on her right side, lowest at the zip."""
    zip_x, zip_z = p["zip"]["bottom"]
    zip_at = math.degrees(math.atan2(zip_x, p["hem"]["zip_depth"]))
    knots = np.array([[zip_at, zip_z], *p["hem"]["line"], [360 + zip_at, zip_z]])
    curve = shape.spline(knots / (400, 1), 400)                     # an azimuth counts little against a height
    azimuth = np.degrees(turn)
    azimuth = np.where(azimuth < zip_at, azimuth + 360, azimuth)
    return np.interp(azimuth, curve[:, 0] * 400, curve[:, 1])


def trunk_rays(p, turn, hem):
    """Where the rays that measure the trunk start and go, each (rows, columns, 3), and the angle each row rises (rows).
    Up to the height of `middle` they go level from the spine; above, they all start there and rise."""
    trunk = p["trunk"]
    middle = np.array(trunk["middle"])
    columns = trunk["columns"]
    starts = []
    for t in np.linspace(0, 1, trunk["rows_low"] + 1):
        starts.append(np.stack([np.zeros(columns), np.full(columns, middle[1]), hem + (middle[2] - hem) * t], 1))
    starts += [np.tile(middle, (columns, 1))] * trunk["rows_high"]
    rising = np.radians(np.linspace(0, trunk["steepest"], trunk["rows_high"] + 1)[1:])
    rise = np.r_[np.zeros(trunk["rows_low"] + 1), rising]
    ways = []
    for angle in rise:
        level, up = math.cos(angle), math.sin(angle)
        ways.append(np.stack([np.sin(turn) * level, -np.cos(turn) * level, np.full(columns, up)], 1))
    return np.stack(starts), np.stack(ways), rise


def belongs_to_trunk(p, place):
    """Whether a place on the volume is trunk; the rest is arm or collar."""
    trunk = p["trunk"]
    side_x, side_z, slope = trunk["side"]
    edge = side_x - slope * (place[2] - side_z) - 0.003
    if place[2] > trunk["shoulder_side"][0]:
        edge = max(edge, trunk["shoulder_side"][1])
    return abs(place[0]) < edge and place[2] < trunk["measured_to"]


def measured_trunk(p, volume, turn, starts, ways, rise):
    """The trunk as the volume has it, (rows, columns, 3): distances along the rays, the gaps of the arms filled, smoothed."""
    distance = np.zeros(starts.shape[:2])
    known = np.zeros(starts.shape[:2], bool)
    for i in range(distance.shape[0]):
        for k in range(distance.shape[1]):
            far = farthest(volume, starts[i, k], ways[i, k])
            if far is not None and belongs_to_trunk(p, starts[i, k] + ways[i, k] * far):
                distance[i, k] = far
                known[i, k] = True
    print("jacket_cut: trunk measured on %d %% of its points" % round(known.mean() * 100))
    distance = shape.fill(distance, known, 6000)
    distance = shape.blur(distance, 24, slope=True)
    on_top = shape.smooth(rise, 0.5, 0.8)[:, None] * shape.smooth(abs(np.sin(turn)), 0.3, 0.8)[None]
    distance = distance + p["trunk"]["shoulder_lift"] * on_top
    return starts + ways * distance[..., None]


def largest_at_height(grid, measure):
    """For each point of the grid the largest `measure` among the points within 12 mm of its height."""
    heights = grid[..., 2]
    return np.array([[measure[np.abs(heights - z) < 0.012].max() for z in row] for row in heights])


def fitted_trunk(p, grid):
    """The measured trunk brought to the widths and depths of the pattern, eased before and after."""
    trunk = p["trunk"]
    for row in grid[:trunk["rows_low"] + 1]:                        # straight sides from the hem to the armhole
        row[:, 0] *= shape.along(row[:, 2].mean(), trunk["even_sides"]) / abs(row[:, 0]).max()
    x, y, z = np.moveaxis(grid, 2, 0)
    flat = 0.03 + (y - 0.03) * shape.along(z, trunk["even_back"])
    grid = shape.ease(np.stack([x, np.where(y > 0.03, flat, y), z], 2), 6)
    x, y, z = np.moveaxis(grid, 2, 0)
    x = x * (shape.along(z, trunk["half_width"]) / largest_at_height(grid, np.abs(x)))
    behind = y * shape.along(z, trunk["back_depth"]) / largest_at_height(grid, y)
    before = y * shape.along(z, trunk["front_share"])
    return shape.ease(np.stack([x, np.where(y > 0, behind, before), z], 2), 8)


# --- the sleeves

def arm_axes(p, side):
    """The arm's axis on one side: the shoulder, the way down the arm, the ways up and out of it and to the back."""
    mirror = np.array([side, 1, 1])
    shoulder, wrist = np.array(p["sleeve"]["shoulder"]), np.array(p["sleeve"]["wrist"])
    down = (wrist - shoulder) / np.linalg.norm(wrist - shoulder)
    out = np.array([-down[2], 0, down[0]])
    return shoulder * mirror, down * mirror, out * mirror, np.array([0, 1.0, 0])


def arm_length(p):
    """Metres from the shoulder to the wrist."""
    return np.linalg.norm(np.array(p["sleeve"]["wrist"]) - np.array(p["sleeve"]["shoulder"]))


def tube_radius(t, table, round_):
    """The radius of a sleeve t metres down the axis, a little less on the side of the body."""
    return shape.along(t, table) * (1 - 0.07 * shape.smooth(-np.cos(round_), 0.2, 1))


def bend(p, t, out, back):
    """How far the arm's own middle lies off the straight axis, t (n) metres down it."""
    return np.outer(shape.along(t, p["sleeve"]["bend_out"]), out) + np.outer(shape.along(t, p["sleeve"]["bend_back"]), back)


def armhole_ring(p, trunk_tree, side, round_):
    """The armhole on the trunk, a point for each angle `round_` about the arm's axis, a millimetre off the cloth."""
    hole = p["armhole"]
    shoulder, _, out, back = arm_axes(p, side)
    ring = []
    for angle in np.linspace(0, 2 * np.pi, 240, endpoint=False):
        y, z = hole["y"] + hole["ry"] * math.sin(angle), hole["z"] + hole["rz"] * math.cos(angle)
        hit = trunk_tree.ray_cast(Vector((side * 0.5, y, z)), Vector((-side, 0, 0)), 1.0)
        if hit[0] is not None:
            ring.append(np.array(hit[0]) + np.array([side * 0.0012, 0, 0.0006]))
    ring = np.array(ring)
    print("jacket_cut: armhole %+d met the trunk at %d of 240 points" % (side, len(ring)))
    angles = np.unwrap(np.arctan2((ring - shoulder) @ back, (ring - shoulder) @ out))
    if angles[-1] < angles[0]:
        ring, angles = ring[::-1], angles[::-1]
    angles = np.r_[angles - 2 * np.pi, angles, angles + 2 * np.pi]   # three turns, so every angle has a neighbour on both sides
    ring = np.vstack([ring] * 3)
    return np.stack([np.interp(round_, angles, ring[:, k]) for k in range(3)], 1)


def sleeve(p, trunk_tree, side):
    """A sleeve, (rows, around, 3): the armhole carried down the arm and by degrees turned into a round tube."""
    rows, around = p["sleeve"]["rows"], p["sleeve"]["around"]
    round_ = np.linspace(0, 2 * np.pi, around, endpoint=False)
    shoulder, down, out, back = arm_axes(p, side)
    ways = np.cos(round_)[:, None] * out + np.sin(round_)[:, None] * back
    ring = armhole_ring(p, trunk_tree, side, round_)
    first = (ring - shoulder) @ down
    last = (p["sleeve"]["long"] - 0.02) * arm_length(p)
    grid = np.zeros((rows, around, 3))
    for i, share in enumerate(np.linspace(0, 1, rows)):
        t = first + share * (last - first)
        tube = shoulder + t[:, None] * down + tube_radius(t, p["sleeve"]["radius"], round_)[:, None] * ways
        tube += bend(p, t, out, back)
        fullness = p["sleeve"]["cap"] * (1 - shape.smooth(t, 0.03, 0.13)) * shape.smooth(np.cos(round_), 0, 1)
        tube += np.outer(fullness, out)
        carried = ring + (t - first)[:, None] * down
        turned = shape.smooth(share, 0.0, 0.55)
        grid[i] = carried * (1 - turned) + tube * turned
    return shape.ease(grid, 4)


def cuff(p, side):
    """A cuff, (profile, around, 3): a band folded over the end of the sleeve, both its rims turned in."""
    round_ = np.linspace(0, 2 * np.pi, p["sleeve"]["around"], endpoint=False)
    shoulder, down, out, back = arm_axes(p, side)
    ways = np.cos(round_)[:, None] * out + np.sin(round_)[:, None] * back
    top = (p["sleeve"]["long"] - p["cuff"]["high"] - 0.012) * arm_length(p)
    end = (p["sleeve"]["long"] + 0.010) * arm_length(p)
    profile = [(top + 0.012, -0.003), (top, 0.0005), (top, 0.0032), (top + 0.0010, 0.0040), (top * 0.5 + end * 0.5, 0.0044),
               (end - 0.0010, 0.0045), (end, 0.0036), (end, 0.0012), (end - 0.004, 0.0004), (end - 0.034, -0.0035)]
    rings = []
    for t, lift in profile:
        middle = (shoulder + down * t) + bend(p, np.full(len(round_), t), out, back)
        rings.append(middle + (tube_radius(t, p["cuff"]["radius"], round_) + lift)[:, None] * ways)
    return np.stack(rings)


# --- places on the finished trunk and sleeves

def quads(rows, columns, closed, first=0):
    """The faces of a grid whose points are numbered row by row from `first`; `closed` joins the last column to the first."""
    faces = []
    for i in range(rows - 1):
        for k in range(columns if closed else columns - 1):
            beside = (k + 1) % columns
            row, above = first + i * columns, first + (i + 1) * columns
            faces.append((row + k, row + beside, above + beside, above + k))
    return faces


def tree_of(grids):
    """A tree for rays of several closed grids."""
    points, faces = [], []
    for grid in grids:
        faces += quads(*grid.shape[:2], True, len(points))
        points += [Vector(q) for q in grid.reshape(-1, 3)]
    return BVHTree.FromPolygons(points, faces)


def front(cloth, x, z, lift=0.0):
    """The point of the cloth seen from the front at x, z, `lift` metres off it along its normal; None beside the cloth.
    Just under the hem it is the cloth above, taken down to z."""
    ahead = Vector((0, 1, 0))
    place, normal, _, _ = cloth.ray_cast(Vector((x, -0.6, z)), ahead, 1.2)
    if place is None and z <= 1.12:
        for up in (0.003, 0.006, 0.010, 0.015, 0.022):
            place, normal, _, _ = cloth.ray_cast(Vector((x, -0.6, z + up)), ahead, 1.2)
            if place is not None:
                place = Vector((place.x, place.y, z))
                break
    if place is None:
        return None
    if normal.y >= 0:
        normal = -normal
    return np.array(place) + np.array(normal) * lift


def ribbon(cloth, line, across, profile, turned=1):
    """A narrow piece on the front, (profile, along, 3): at each place of `line` (n, 2) its profile [across, lift]."""
    return np.array([[front(cloth, *(q + across * aside * turned), lift) for q in line] for aside, lift in profile])


def on_trunk(trunk, azimuth, z, lift=0.0010):
    """Where the trunk passes the height z at an azimuth in degrees, `lift` metres off it."""
    columns = trunk.shape[1]
    at = (azimuth % 360) / 360 * columns
    column, share = int(at) % columns, at - int(at)
    line = trunk[:, column] * (1 - share) + trunk[:, (column + 1) % columns] * share
    passes = np.where((line[:-1, 2] <= z) & (line[1:, 2] > z))[0]
    i = passes[0] if len(passes) else len(line) - 2
    share = np.clip((z - line[i, 2]) / max(line[i + 1, 2] - line[i, 2], 1e-6), 0, 1)
    place = line[i] * (1 - share) + line[i + 1] * share
    outward = place - np.array([0, 0.01, place[2]])
    return place + outward / np.linalg.norm(outward) * lift


# --- grids into meshes

def piece(name, grid, material, closed=False):
    """A new object of a grid (rows, columns, 3), its uv the cloth's measure in metres."""
    rows, columns = grid.shape[:2]
    across = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid, axis=1), axis=2).mean(0))]
    up = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid, axis=0), axis=2).mean(1))]
    all_round = across[-1] + np.linalg.norm(grid[:, 0] - grid[:, -1], axis=1).mean()
    across = np.r_[across, all_round]                               # a closed grid's last quads end here, not at 0
    uv = []
    for i in range(rows - 1):
        for k in range(columns if closed else columns - 1):
            uv += [across[k], up[i], across[k + 1], up[i], across[k + 1], up[i + 1], across[k], up[i + 1]]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(grid.reshape(-1, 3).tolist(), [], quads(rows, columns, closed))
    mesh.uv_layers.new(name="uv").data.foreach_set("uv", uv)
    mesh.materials.append(bpy.data.materials[material])
    for face in mesh.polygons:
        face.use_smooth = True
    made = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(made)
    return made


def spine(place):
    """The point of the body's axis a place on the trunk looks away from."""
    return Vector((0, 0, min(place.z, 1.30)))


def face_outward(made, centre=spine):
    """Turns the faces away from the body; `centre` gives for a place the point inside."""
    mesh = bmesh.new()
    mesh.from_mesh(made.data)
    bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces)
    outward = 0
    for face in mesh.faces:
        middle = face.calc_center_median()
        outward += (middle - centre(middle)).dot(face.normal) * face.calc_area()
    if outward < 0:
        bmesh.ops.reverse_faces(mesh, faces=mesh.faces)
    mesh.normal_update()
    mesh.to_mesh(made.data)
    mesh.free()


def split_along(mesh, value):
    """Cuts the faces of a mesh along the line where `value` (by vertex) is 0, so that every face lies on one side of it."""
    crossed = []
    for face in mesh.faces:
        values = [value[v] for v in face.verts]
        if min(values) < ON_LINE and max(values) > -ON_LINE:
            crossed.append(face)
    bmesh.ops.triangulate(mesh, faces=crossed)
    for edge in list(mesh.edges):
        a, b = edge.verts
        if value[a] * value[b] < 0 and min(abs(value[a]), abs(value[b])) > ON_LINE:
            _, new = bmesh.utils.edge_split(edge, a, value[a] / (value[a] - value[b]))
            value[new] = 0.0
    for v in mesh.verts:
        if abs(value[v]) <= ON_LINE:
            value[v] = 0.0
    for face in list(mesh.faces):
        on_line = [v for v in face.verts if value[v] == 0]
        both_sides = any(value[v] > 0 for v in face.verts) and any(value[v] < 0 for v in face.verts)
        if len(on_line) == 2 and both_sides:
            try:
                bmesh.utils.face_split(face, *on_line)
            except ValueError:                                      # the two are joined by an edge already
                pass


def clip(made, inside):
    """Cuts away the cloth where `inside`, a function of the place in metres from the cutting line, is below 0."""
    mesh = bmesh.new()
    mesh.from_mesh(made.data)
    value = {v: inside(v.co) for v in mesh.verts}
    split_along(mesh, value)
    cut_off = []
    for face in mesh.faces:
        values = [value[v] for v in face.verts]
        if min(values) < 0 and sum(values) < 0:
            cut_off.append(face)
    bmesh.ops.delete(mesh, geom=cut_off, context="FACES")
    bmesh.ops.delete(mesh, geom=[v for v in mesh.verts if not v.link_faces], context="VERTS")
    mesh.to_mesh(made.data)
    mesh.free()


def thicken(made, thickness, lining=False):
    """Gives the cloth an inner side; with `lining` that side has the lining's colour."""
    modifier = made.modifiers.new("thickness", "SOLIDIFY")
    modifier.thickness = thickness
    modifier.offset = -1
    modifier.use_rim = True
    if lining:
        made.data.materials.append(bpy.data.materials["lining"])
        modifier.material_offset = 1
    bpy.context.view_layer.objects.active = made
    made.select_set(True)
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def lining_beside(made):
    """Moves the uv of the lining above that of the outer side: another colour needs another place in the picture."""
    uv = made.data.uv_layers["uv"].data
    heights = [corner.uv.y for corner in uv]
    up = max(heights) - min(heights) + 0.010
    for face in made.data.polygons:
        if face.material_index == 1:
            for corner in face.loop_indices:
                uv[corner].uv.y += up


def harden_edges(made):
    """Marks the edges between two faces at a large angle, so that a fold is not lit as a round."""
    mesh = bmesh.new()
    mesh.from_mesh(made.data)
    for edge in mesh.edges:
        edge.smooth = not (len(edge.link_faces) == 2 and edge.calc_face_angle(0) > SHARP)
    mesh.to_mesh(made.data)
    mesh.free()


# --- the pieces

def make_trunk(p, trunk):
    """The trunk, cut open at the neck and at both armholes."""
    outline = shape.opening(p["opening"])

    def neck(place):
        before = shape.outside(place.x, place.z, outline) if place.y < 0.03 else 1
        return min(before, p["trunk"]["neck_back"] - place.z) + 0.002

    def armholes(place):
        if abs(place.x) > 0.075 and place.z > 1.15:
            return shape.oval(place.y, place.z, p["armhole"], -0.004)
        return 1

    made = piece("trunk", trunk, "cloth", closed=True)
    face_outward(made)
    clip(made, neck)
    clip(made, armholes)
    thicken(made, p["cloth"]["thick"])


def make_sleeve(p, grid, side):
    """A sleeve and its cuff."""
    shoulder, down, _, _ = arm_axes(p, side)

    def axis(place):
        return Vector(shoulder + down * float(np.dot(np.array(place) - shoulder, down)))

    made = piece("sleeve%d" % side, grid, "cloth", closed=True)
    face_outward(made, axis)
    thicken(made, p["cloth"]["thick"])
    face_outward(piece("cuff%d" % side, cuff(p, side), "trim", closed=True), axis)


def make_hem_band(p, trunk, hem, outward):
    """The band round the hem, on the trunk's own columns; `outward` (columns, 3) is level."""
    low = p["trunk"]["rows_low"]
    middle = p["trunk"]["middle"][2]
    band = []
    for up, lift in p["hem"]["band"]:
        row = []
        for k in range(trunk.shape[1]):
            z = hem[k] + up
            at = np.clip((z - hem[k]) / (middle - hem[k]) * low, 0, low - 1e-6)
            i = int(at)
            place = trunk[i, k] * (1 - at + i) + trunk[i + 1, k] * (at - i)
            place[2] = z
            row.append(place + outward[k] * lift)
        band.append(row)
    band = np.array(band)
    for _ in range(3):
        level = band[..., :2]
        band[..., :2] = 0.5 * level + 0.25 * (np.roll(level, 1, 1) + np.roll(level, -1, 1))
    face_outward(piece("hemband", band, "trim", closed=True))


def make_collar(p, cloth, trunk):
    """The standing collar: a surface between its foot on the trunk and its free edge."""
    collar = p["collar"]
    foot = [front(cloth, *q) for q in collar["foot_front"]]
    edge = [front(cloth, *q) for q in collar["edge_front"]]
    for azimuth, z, lean in collar["edge_back"]:
        place = on_trunk(trunk, azimuth, collar["foot_z"])
        foot.append(place)
        edge.append(np.array([place[0] * lean, 0.01 + (place[1] - 0.01) * (lean + 0.03), z]))
    foot, edge = shape.spline(foot, 90), shape.spline(edge, 90)
    rows = []
    for t in np.linspace(0, 1, 8):
        row = foot * (1 - t) + edge * t
        outward = row - np.array([0, 0.03, 0])
        outward[:, 2] = 0
        outward /= np.maximum(np.linalg.norm(outward, axis=1, keepdims=True), 1e-6)
        rows.append(row + outward * (collar["bulge"] * math.sin(math.pi * t)))
    made = piece("collar", np.array(rows), "trim")
    face_outward(made)
    thicken(made, collar["thick"], lining=True)
    lining_beside(made)


def laid_forward(y, times):
    """Depths eased `times`, but never moved back: the lapel spans a hollow of the trunk and does not sink into it."""
    for _ in range(times):
        up, down = np.vstack([y[:1], y[:-1]]), np.vstack([y[1:], y[-1:]])
        left, right = np.hstack([y[:, :1], y[:, :-1]]), np.hstack([y[:, 1:], y[:, -1:]])
        y = np.minimum(y, 0.5 * y + 0.125 * (up + down + left + right))
    return y


def make_lapel(p, cloth):
    """The lapel, between its fold line and its free edge; its point is a corner of the grid."""
    lapel = p["lapel"]
    across, along, to_point = 15, 46, 32
    fold = shape.spline(lapel["fold"], along)
    low = shape.spline(lapel["edge_low"], to_point)
    high = shape.spline(lapel["edge_high"], along - to_point + 1)
    edge = np.vstack([low, high[1:]])
    share = np.linspace(0, 1, across)[:, None]
    grid = np.zeros((across, along, 3))
    for i, t in enumerate(share[:, 0]):
        for k in range(along):
            x, z = fold[k] * (1 - t) + edge[k] * t
            place = front(cloth, x, z)
            grid[i, k] = (x, np.nan, z) if place is None else place
    y = grid[..., 1]
    y = laid_forward(np.where(np.isnan(y), np.nanmax(y), y), 14)
    width = np.linalg.norm(edge - fold, axis=1)
    rolled = lapel["roll"] * np.sin(np.pi * np.clip(share * 0.78, 0, 1)) * shape.smooth(width, 0.0, 0.06)[None]
    grid[..., 1] = y - (lapel["lift"] + rolled + lapel["lift_edge"] * share)
    made = piece("lapel", grid, "lining")
    face_outward(made)
    thicken(made, lapel["thick"])


def make_front(p, cloth):
    """The front's edge as a flat fold, the zip beside it, and the zip's pull."""
    table = p["zip"]
    top, bottom = np.array(table["top"]), np.array(table["bottom"])
    share = np.linspace(0, 1, 26)[:, None]
    line = top * (1 - share) + bottom * share
    line[-1, 1] += 0.002
    across = np.array([bottom[1] - top[1], -(bottom[0] - top[0])])  # square to the zip, toward her right
    across = across / np.linalg.norm(across)
    high, fall, half = table["lowest"]
    for name, profile, material in (("placket", table["placket"], "cloth"), ("zip", table["teeth"], "zip")):
        grid = ribbon(cloth, line, across, profile)
        x = grid[..., 0]
        lowest = np.where(x < bottom[0], high - fall * (x + half) / (2 * half), bottom[1]) + 0.0005
        grid[..., 2] = np.maximum(grid[..., 2], lowest)
        face_outward(piece(name, grid, material))
    make_pull(p, front(cloth, *(top * (1 - table["pull_at"]) + bottom * table["pull_at"] + across * -0.0020), 0.0052))


def make_pull(p, place):
    """The zip's pull at `place`: a small plate, its two faces closed by a ring drawn nearly to a point."""
    half = p["zip"]["pull"]
    outline = half + [[-x, z] for x, z in half[::-1]]
    plate = np.array([[place + np.array([x, y, z]) for x, z in outline] for y in (0, -0.0016)])
    behind, before = plate[:1], plate[1:]
    caps = [face * 0.02 + face.mean(1, keepdims=True) * 0.98 for face in (behind, before)]
    middle = Vector(place + np.array([0, -0.0008, -0.014]))
    made = piece("zippull", np.concatenate([caps[0], plate, caps[1]]), "zip", closed=True)
    face_outward(made, lambda _: middle)


def make_pocket(p, cloth):
    """The slanted pocket: a short zip and a welt on either side of it."""
    pocket = p["pocket"]
    way = np.array(pocket["way"])
    line = np.linspace(0, 1, 14)[:, None] * way + np.array(pocket["start"])
    across = np.array([way[1], -way[0]]) / np.hypot(*way)
    face_outward(piece("zip_pocket", ribbon(cloth, line, across, pocket["teeth"]), "zip"))
    for side in SIDES:
        face_outward(piece("seam_pocket%d" % side, ribbon(cloth, line, across, pocket["welt"], side), "trim"))


def make_yoke(p, trunk):
    """The yoke's fold across the back, ended at the armholes."""
    yoke = p["yoke"]
    rows = []
    for z, lift in yoke["fold"]:
        row = []
        for azimuth in np.linspace(*yoke["from_to"], 50):
            hangs = yoke["arch"] * math.cos(math.radians(azimuth - 180) * 2) - yoke["arch"]
            row.append(on_trunk(trunk, azimuth, z + hangs, lift))
        rows.append(row)
    made = piece("yoke", np.array(rows), "cloth")
    clip(made, lambda q: shape.oval(q.y, q.z, p["armhole"], -0.003) if abs(q.x) > 0.075 else 1)
    face_outward(made)


def make_seams(p, trunk):
    """The four shaped seams from the armholes to the hem, each a lapped fold as the yoke's."""
    for name in ("seam_fr", "seam_fl", "seam_bl", "seam_br"):
        line = shape.spline(np.array(p["seams"][name]) / (400, 1), 44) * (400, 1)
        rows = []
        for aside, lift in p["seams"]["fold"]:
            degrees = aside / 0.0021                                # a degree round the trunk is about 2.1 mm
            rows.append([on_trunk(trunk, azimuth + degrees, z, lift) for azimuth, z in line])
        made = piece(name, np.array(rows), "cloth")
        clip(made, lambda q: shape.oval(q.y, q.z, p["armhole"], -0.002))
        face_outward(made)


def main():
    args = arguments("Cuts the student's jacket over a generated volume.", ("volume", "out"))
    p = shape.pattern()
    volume = load_volume(args.volume)
    turn = np.linspace(0, 2 * np.pi, p["trunk"]["columns"], endpoint=False)
    hem = hemline(p, turn)
    starts, ways, rise = trunk_rays(p, turn, hem)
    trunk = fitted_trunk(p, measured_trunk(p, volume, turn, starts, ways, rise))
    trunk_tree = tree_of([trunk])
    sleeves = {side: sleeve(p, trunk_tree, side) for side in SIDES}
    cloth = tree_of([trunk, *sleeves.values()])

    for name, colour in COLOURS.items():
        bpy.data.materials.new(name).diffuse_color = (*colour, 1)
    make_trunk(p, trunk)
    for side in SIDES:
        make_sleeve(p, sleeves[side], side)
    make_hem_band(p, trunk, hem, ways[0])
    make_collar(p, cloth, trunk)
    make_lapel(p, cloth)
    make_front(p, cloth)
    make_pocket(p, cloth)
    make_yoke(p, trunk)
    make_seams(p, trunk)

    triangles = 0
    for made in bpy.context.scene.objects:
        harden_edges(made)
        triangles += sum(len(face.vertices) - 2 for face in made.data.polygons)
    print("jacket_cut: %d pieces, %d triangles" % (len(bpy.context.scene.objects), triangles))
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=args.out)
    if args.pictures:
        args.pictures.mkdir(parents=True, exist_ok=True)
        studio(800, 620)
        for name, yaw in VIEWS.items():
            picture(args.pictures / (name + ".png"), yaw, (0, 0.01, 1.245), 1.75, 0.12)


if __name__ == "__main__":
    main()
