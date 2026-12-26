"""faceshade.py - the shade of the face, drawn (cook.py --look, [face_shade]; docs/DESIGN.md 6.7).

A modelled face lit by its own normals breaks into blotches, and lit by those of a sphere it is a ball. In drawn pictures
the shade on a face takes a few set shapes as the light walks round the head: a wedge beside the nose, the far cheek, and
for a while a lit triangle under the far eye. So the shapes are drawn, one mask for each of a few turns of the light
(KEYS), and joined into one picture that holds at each texel the turn of the light at which it falls into the shade.
Between two masks the edge moves by the signed distances to both (a distance field): at a texel d outside the first mask
and e inside the second the edge arrives d / (d + e) of the way. The pixel shader compares the light's turn with the
texel (shaders/character.hlsli FaceTurn): a clean drawn edge at any distance, for one texture read.

The masks are drawn on the face unrolled round the vertical axis of the head: degrees from its middle, + on the side the
light is on, and metres up. A light on the other side reads the picture mirrored, as VRoid's face is laid out mirrored.

The neck has no shade of its own either (`neck`): a soft stripe down each side by its round, the head's shadow from the
town's map in broken steps and the drawn one under the chin met there in three colours. The body's mask says where the
neck is, and there the shader lights it as a sheet that looks where the head does, in the light that falls
before her: what is left is the one drawn shadow (nagi.toml, the chin on the neck).
"""
import io

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

import cast

WIDE, LOW, HIGH = 180, 1.40, 1.68   # the unrolled face: degrees to each side, metres up
DEGREE, METRE = 5, 3600             # pixels to one degree, to one metre: both about 3.6 to a millimetre at the cheek

# (the light's turn from straight ahead in degrees, the line between shade and light from the chin up as (metres up, degrees):
# what lies on the far side of it is in the shade; more shade; light left in it)
KEYS = (
    (0, [(1.40, -100), (1.68, -100)], [], []),
    (25, [(1.40, -64), (1.45, -74), (1.50, -80), (1.68, -78)],
     [[(0, 1.4785), (-6, 1.4735), (-1, 1.4715)]], []),
    (48, [(1.40, -40), (1.44, -52), (1.475, -62), (1.50, -60), (1.54, -58), (1.68, -52)],
     [[(0, 1.483), (-3, 1.479), (-11, 1.4725), (-2, 1.4710)]], []),
    (68, [(1.40, -14), (1.430, -20), (1.447, -30), (1.462, -44), (1.490, -52), (1.505, -44), (1.53, -40), (1.56, -34), (1.68, -28)],
     [[(0, 1.500), (-4, 1.492), (-7, 1.480), (-15, 1.4715), (-3, 1.4690)]], []),
    (86, [(1.40, -6), (1.427, -7), (1.438, -4), (1.446, -7), (1.453, -3), (1.459, -2), (1.466, -7), (1.4715, -4), (1.4785, 3), (1.488, 1), (1.505, -4),
          (1.520, -12), (1.54, -16), (1.68, -20)], [],
     [[(-13, 1.4865), (-46, 1.4895), (-46, 1.478), (-36, 1.4575), (-22, 1.4690)]]),
    (104, [(1.40, 8), (1.430, 8), (1.446, 4), (1.456, 6), (1.466, 4), (1.4715, 5), (1.4785, 5), (1.490, 4), (1.505, 6), (1.53, 10), (1.68, 10)], [],
     [[(-24, 1.4860), (-41, 1.4875), (-34, 1.470)]]),
    (125, [(1.40, 32), (1.45, 38), (1.50, 44), (1.68, 36)], [[(6, 1.45), (14, 1.47), (10, 1.50), (0, 1.50), (0, 1.45)]], []),
    (155, [(1.40, 64), (1.50, 72), (1.68, 66)], [], []),
    (180, [(1.40, 181), (1.68, 181)], [], []),
)


def mask(line, shaded, lit):
    """One drawn mask: True in the shade."""
    size = (2 * WIDE * DEGREE, int((HIGH - LOW) * METRE))
    to = lambda turn, up: ((turn + WIDE) * DEGREE, (HIGH - up) * METRE)
    image = Image.new("1", size)
    draw = ImageDraw.Draw(image)
    draw.polygon([to(-WIDE - 5, LOW - 0.01)] + [to(t, y) for y, t in line] + [to(-WIDE - 5, HIGH + 0.01)], fill=1)
    for shape, value in [(s, 1) for s in shaded] + [(s, 0) for s in lit]:
        draw.polygon([to(t, y) for t, y in shape], fill=value)
    return np.asarray(image)


def turns(aside=0.0):
    """The light's turn (degrees) at which each pixel of the unrolled face falls into the shade. `aside`: degrees the edges near the
    middle of the face (the turns 48 to 104) lie farther out than drawn."""
    away = lambda turn: aside if 48 <= turn <= 104 else 0.0
    drawn = [(turn, mask([(up, at - away(turn)) for up, at in line], shaded, lit)) for turn, line, shaded, lit in KEYS]
    out = np.full(drawn[0][1].shape, 180.0)
    for (t0, a), (t1, b) in reversed(list(zip(drawn, drawn[1:]))):
        b = a | b                                                   # the shade only grows as the light goes round
        d = distance_transform_edt(~a) if a.any() else np.full(a.shape, 1e3)
        e = distance_transform_edt(b)
        between = b & ~a
        out[between] = (t0 + (t1 - t0) * d / (d + e))[between]
        out[a] = np.minimum(out[a], t0)
    return gaussian_filter(out, 2.0)


def add(cooked, images, name="Face_00_SKIN", lift=0.0, aside=0.0):
    """Makes the picture of the face's shade and puts it on its material as the mask (R: turn / 180). `lift`: metres this face's nose and
    mouth lie over those KEYS are drawn for; `aside` as in `turns`."""
    head = np.asarray(cooked["face_centre"], float)
    place, normal = cooked["positions"].astype(float), cooked["normals"].astype(float)
    r, c, v, size = cast.on_surface(cooked, images, name, np.concatenate((place, normal), 1))
    turn = np.degrees(np.arctan2(v[:, 0], v[:, 2] - (head[2] - 0.016)))
    table = turns(aside)
    column = np.clip(((turn + WIDE) * DEGREE).astype(int), 0, table.shape[1] - 1)
    row = np.clip(((HIGH + lift - v[:, 1]) * METRE).astype(int), 0, table.shape[0] - 1)
    at = table[row, column] * cast.smooth(-0.97, -0.85, v[:, 4])    # flat under the chin no light arrives
    picture, used = np.zeros(size), np.zeros(size, bool)
    picture[r, c] = at / 180.0
    used[r, c] = True
    near = distance_transform_edt(~used, return_distances=False, return_indices=True)
    data = io.BytesIO()
    Image.fromarray(np.round(255 * picture[tuple(near)]).astype(np.uint8)).convert("RGB").save(data, "PNG")
    images.append((data.getvalue(), "png"))
    for m in cooked["materials"]:
        if name in m["name"]:
            m["toon"]["mask_image"] = len(images) - 1
    print("faceshade: the shade of %d turns of the light on *%s*" % (len(KEYS), name))


def neck(cooked, images, name="Body_00_SKIN"):
    """Where the neck is, into the blue of the body's mask."""
    import cook  # it imports this module
    joints = cook.bind_globals(cooked["joints"])
    low = joints[[j["name"] for j in cooked["joints"]].index("neck")][3, 1]
    index = [m["toon"]["mask_image"] for m in cooked["materials"] if name in m["name"]][0]
    r, c, v, size = cast.on_surface(cooked, images, name, cooked["positions"].astype(float))
    share = cast.smooth(low - 0.045, low - 0.015, v[:, 1]) * cast.smooth(0.0, 0.01, 0.12 - np.abs(v[:, 0]))
    mask = np.asarray(Image.open(io.BytesIO(images[index][0])).convert("RGB")).copy()
    picture = cast.spread(*cast.gather(r, c, share, size))
    mask[..., 2] = np.round(255 * np.asarray(Image.fromarray(picture.astype(np.float32)).resize(mask.shape[1::-1])))
    data = io.BytesIO()
    Image.fromarray(mask).save(data, "PNG")
    images[index] = (data.getvalue(), "png")
