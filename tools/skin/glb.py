"""glb.py - reads and writes binary glTF 2 files (.glb, and .vrm, which is a .glb with VRM extensions) for the skin cooker.

Why its own reader and not tools/map/town/art.py's: a character file uses what the hand-made town never does: joints
stored as bytes or shorts, weights stored as normalized integers, interleaved buffer views and images inside the
binary chunk. The writer exists for the generated test figure (figure.py) and the tests, which build small files whose
every number is known.

Plain Python 3 and NumPy.
"""
import json
import struct

import numpy as np

COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
TYPES = {5120: "<i1", 5121: "<u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
FLOAT, UBYTE, USHORT, UINT = 5126, 5121, 5123, 5125


class GlbError(Exception):
    pass


def read(path):
    """(json, binary chunk) of a .glb or .vrm file."""
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 20:
        raise GlbError("%s is too short for a glTF binary" % path)
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2 or length != len(data):
        raise GlbError("%s is not a glTF 2 binary" % path)
    n, kind = struct.unpack_from("<I4s", data, 12)
    if kind != b"JSON":
        raise GlbError("%s: the first chunk is not JSON" % path)
    js = json.loads(data[20:20 + n])
    binary = b""
    if 20 + n + 8 <= len(data):
        m, kind2 = struct.unpack_from("<I4s", data, 20 + n)
        if kind2 != b"BIN\0":
            raise GlbError("%s: the second chunk is not BIN" % path)
        binary = data[28 + n:28 + n + m]
    return js, binary


def view_bytes(js, binary, index):
    """The bytes of a buffer view (an embedded image, for one)."""
    view = js["bufferViews"][index]
    if view.get("buffer", 0) != 0:
        raise GlbError("a buffer view outside the binary chunk")
    start = view.get("byteOffset", 0)
    return binary[start:start + view["byteLength"]]


def accessor(js, binary, index):
    """The values of an accessor as an array (count, components); normalized integers become floats 0 .. 1."""
    a = js["accessors"][index]
    if "sparse" in a:
        raise GlbError("accessor %d is sparse" % index)
    comp = COMPONENTS[a["type"]]
    dtype = np.dtype(TYPES[a["componentType"]])
    count = a["count"]
    if "bufferView" not in a:
        out = np.zeros((count, comp), dtype)
    else:
        view = js["bufferViews"][a["bufferView"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        size = comp * dtype.itemsize
        stride = view.get("byteStride", size)
        if stride == size:
            out = np.frombuffer(binary, dtype, count * comp, start).reshape(count, comp)
        else:  # interleaved: one element every `stride` bytes
            rows = np.frombuffer(binary, np.uint8, (count - 1) * stride + size, start)
            out = np.stack([rows[i * stride:i * stride + size].view(dtype) for i in range(count)])
    if a.get("normalized", False):
        out = out.astype(np.float64) / float(np.iinfo(dtype).max)
    return out


class Writer:
    """Builds one .glb: add arrays and images, then fill the json with the indices returned, then save."""

    def __init__(self):
        self.js = {"asset": {"version": "2.0", "generator": "DualLayer tools/skin"}, "buffers": [],
                   "bufferViews": [], "accessors": []}
        self.blob = bytearray()

    def _view(self, data):
        while len(self.blob) % 4:
            self.blob.append(0)
        self.js["bufferViews"].append({"buffer": 0, "byteOffset": len(self.blob), "byteLength": len(data)})
        self.blob += data
        return len(self.js["bufferViews"]) - 1

    def array(self, values, kind, component, normalized=False, minmax=False):
        """An accessor of `values` (count, components) stored as `component` (FLOAT, UBYTE, ...); its index."""
        values = np.asarray(values)
        dtype = np.dtype(TYPES[component])
        acc = {"bufferView": self._view(values.astype(dtype).tobytes()), "componentType": component,
               "count": int(values.shape[0]), "type": kind}
        if normalized:
            acc["normalized"] = True
        if minmax:
            acc["min"] = [float(v) for v in values.min(axis=0)]
            acc["max"] = [float(v) for v in values.max(axis=0)]
        self.js["accessors"].append(acc)
        return len(self.js["accessors"]) - 1

    def image(self, data, mime="image/png"):
        """An embedded image; its index in images."""
        self.js.setdefault("images", []).append({"bufferView": self._view(data), "mimeType": mime})
        return len(self.js["images"]) - 1

    def save(self, path):
        while len(self.blob) % 4:
            self.blob.append(0)
        self.js["buffers"] = [{"byteLength": len(self.blob)}]
        text = json.dumps(self.js, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        total = 12 + 8 + len(text) + 8 + len(self.blob)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, total))
            f.write(struct.pack("<I4s", len(text), b"JSON") + text)
            f.write(struct.pack("<I4s", len(self.blob), b"BIN\0") + bytes(self.blob))
