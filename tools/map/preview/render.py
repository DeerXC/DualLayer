"""A software renderer for the previews: triangles, one shadow map, ink lines, sky and sea. It is not the game's renderer:
the previews show shapes, light and sight, and are no test of the game's lighting or feel."""
import math
import cv2
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter

from island import terrain as T

@njit(cache=True)
def raster(sx, sy, zv, iw, W, H, ids, zbuf, bb0, bb1):
    """sx,sy: screen coords (N,3); zv: depth value, larger is closer (N,3); iw: perspective weights (N,3)."""
    n = sx.shape[0]
    for i in range(n):
        x0 = sx[i, 0]; y0 = sy[i, 0]; x1 = sx[i, 1]; y1 = sy[i, 1]; x2 = sx[i, 2]; y2 = sy[i, 2]
        minx = max(0, int(math.floor(min(x0, min(x1, x2)))))
        maxx = min(W - 1, int(math.ceil(max(x0, max(x1, x2)))))
        miny = max(0, int(math.floor(min(y0, min(y1, y2)))))
        maxy = min(H - 1, int(math.ceil(max(y0, max(y1, y2)))))
        if maxx < minx or maxy < miny: continue
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9: continue
        inv = 1.0 / den
        for y in range(miny, maxy + 1):
            py = y + 0.5
            for x in range(minx, maxx + 1):
                px = x + 0.5
                l0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) * inv
                l1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) * inv
                l2 = 1.0 - l0 - l1
                if l0 < -1e-5 or l1 < -1e-5 or l2 < -1e-5: continue
                z = l0 * zv[i, 0] + l1 * zv[i, 1] + l2 * zv[i, 2]
                if z > zbuf[y, x]:
                    zbuf[y, x] = z
                    ids[y, x] = i
                    a = l0 * iw[i, 0]; b = l1 * iw[i, 1]; c = l2 * iw[i, 2]
                    s = a + b + c
                    bb0[y, x] = a / s; bb1[y, x] = b / s

def look_at(eye, tgt, up=(0, 0, 1)):
    eye = np.array(eye, float); tgt = np.array(tgt, float)
    f = tgt - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return eye, f, r, u

def project_persp(V, eye, f, r, u, fov, aspect, near=0.15):
    d = V - eye[None, None, :]
    x = d @ r; y = d @ u; z = d @ f
    t = math.tan(math.radians(fov) / 2)
    ndcx = x / (z * t * aspect); ndcy = y / (z * t)
    return ndcx, ndcy, z

class Scene:
    def __init__(self, V, C, E, K, S, n_terr=0):
        self.V, self.C, self.E, self.K, self.S = V, C, E, K, S
        self.n_terr = n_terr      # the first n_terr triangles are the ground
        self.n = len(V)
        e1 = V[:, 1] - V[:, 0]; e2 = V[:, 2] - V[:, 0]
        nn = np.cross(e1, e2); l = np.linalg.norm(nn, axis=1, keepdims=True); l[l == 0] = 1
        self.N = (nn / l).astype(np.float32)
    def shadow_map(self, ldir, res=4096):
        # orthographic from the light; ldir points towards the light
        l = np.array(ldir, float); l /= np.linalg.norm(l)
        up = np.array([0, 0, 1.0]) if abs(l[2]) < 0.99 else np.array([0, 1.0, 0])
        r = np.cross(up, l); r /= np.linalg.norm(r); u = np.cross(l, r)
        lo = self.V.reshape(-1, 3)
        sel = lo[(np.abs(lo[:, 0]) < 90) & (np.abs(lo[:, 1]) < 80)]
        a = sel @ r; b = sel @ u; c = sel @ l
        self.sm = dict(r=r, u=u, l=l, a0=a.min() - 2, a1=a.max() + 2, b0=b.min() - 2, b1=b.max() + 2, c0=c.min() - 2, c1=c.max() + 2, res=res)
        s = self.sm
        pa = (self.V @ r - s['a0']) / (s['a1'] - s['a0']) * res
        pb = (self.V @ u - s['b0']) / (s['b1'] - s['b0']) * res
        pc = (self.V @ l - s['c0']) / (s['c1'] - s['c0'])
        ids = np.full((res, res), -1, np.int32); zb = np.full((res, res), -1e9, np.float32)
        b0 = np.zeros((res, res), np.float32); b1 = np.zeros((res, res), np.float32)
        raster(pa.astype(np.float32), pb.astype(np.float32), pc.astype(np.float32), np.ones_like(pa, dtype=np.float32), res, res, ids, zb, b0, b1)
        s['zb'] = zb
    def in_shadow(self, P, bias=0.004):
        s = self.sm; res = s['res']
        pa = ((P @ s['r'] - s['a0']) / (s['a1'] - s['a0']) * res).astype(int)
        pb = ((P @ s['u'] - s['b0']) / (s['b1'] - s['b0']) * res).astype(int)
        pc = (P @ s['l'] - s['c0']) / (s['c1'] - s['c0'])
        pa = np.clip(pa, 0, res - 1); pb = np.clip(pb, 0, res - 1)
        acc = 0.0
        for dx in (-1.5, 0, 1.5):
            for dy in (-1.5, 0, 1.5):
                zs = s['zb'][np.clip(pb + int(round(dy * 1.4)), 0, res - 1), np.clip(pa + int(round(dx * 1.4)), 0, res - 1)]
                acc = acc + (pc < zs - bias)
        return acc / 9.0

def fbm2(x, y, seed=0, oct=4):
    out = np.zeros_like(x); amp = 1.0; f = 1.0
    for o in range(oct):
        out += amp * (np.sin(x * f * 1.7 + seed * 3.1 + np.sin(y * f * 1.3 + o)) * np.sin(y * f * 1.9 - seed + np.sin(x * f * 0.9 + 2 * o)))
        amp *= 0.5; f *= 2.0
    return out / 1.9

def hash2(x, y):
    h = np.sin(x * 127.1 + y * 311.7) * 43758.5453
    return h - np.floor(h)

def sky(dirs, moment, sunv):
    z = np.clip(dirs[..., 2], -1, 1)
    sd = np.clip(dirs @ sunv, -1, 1)
    if moment == 'A':
        hor = np.array([1.00, 0.80, 0.66]); mid = np.array([0.92, 0.66, 0.74]); top = np.array([0.40, 0.46, 0.76])
        t1 = np.clip(z / 0.25, 0, 1)[..., None]; t2 = np.clip((z - 0.1) / 0.8, 0, 1)[..., None]
        c = hor * (1 - t1) + mid * t1
        c = c * (1 - t2) + top * t2
        c = c + np.array([1.0, 0.75, 0.40]) * (np.clip(sd, 0, 1) ** 24 * 0.9 + np.clip(sd, 0, 1) ** 4 * 0.25)[..., None]
        # soft clouds, lit from below
        az = np.arctan2(dirs[..., 1], dirs[..., 0])
        cl = fbm2(az * 6, z * 14, 5, 4)
        cm = np.clip((cl - 0.1) * 1.8, 0, 1) * np.clip(1 - z * 1.6, 0, 1) * np.clip(z * 8, 0, 1)
        c = c * (1 - cm[..., None] * 0.55) + np.array([1.0, 0.72, 0.62]) * cm[..., None] * 0.55 * (0.6 + 0.4 * np.clip(sd, 0, 1))[..., None]
        return c
    hor = np.array([0.30, 0.38, 0.52]); mid = np.array([0.14, 0.20, 0.36]); top = np.array([0.03, 0.05, 0.14])
    t1 = np.clip(z / 0.3, 0, 1)[..., None]; t2 = np.clip((z - 0.05) / 0.9, 0, 1)[..., None]
    c = hor * (1 - t1) + mid * t1
    c = c * (1 - t2) + top * t2
    c = c + np.array([0.55, 0.65, 0.95]) * (np.clip(sd, 0, 1) ** 40 * 1.2 + np.clip(sd, 0, 1) ** 6 * 0.18)[..., None]
    az = np.arctan2(dirs[..., 1], dirs[..., 0])
    cl = fbm2(az * 5, z * 11, 9, 4)
    cm = np.clip((cl - 0.0) * 1.6, 0, 1) * np.clip(1 - z * 1.2, 0, 1) * np.clip(z * 6, 0, 1)
    c = c * (1 - cm[..., None] * 0.6) + np.array([0.10, 0.13, 0.22]) * cm[..., None] * 0.6
    # a few stars high up
    hs = hash2(np.floor(az * 300), np.floor(z * 300))
    c = c + (hs > 0.9985)[..., None] * (z > 0.35)[..., None] * 0.8
    return c

def render(scene, cam, moment, W=1600, H=900, ss=2, fov=55, sunv=None, fog=None, rain=False, seed=1, hgrid=None):
    eye, f, r, u = cam
    Ws, Hs = W * ss, H * ss
    aspect = W / H
    V = scene.V
    ndcx, ndcy, z = project_persp(V, eye, f, r, u, fov, aspect)
    ok = (z > 0.12).all(1)
    sx = ((ndcx * 0.5 + 0.5) * Ws).astype(np.float32); sy = ((0.5 - ndcy * 0.5) * Hs).astype(np.float32)
    zv = (1.0 / np.maximum(z, 1e-3)).astype(np.float32); iw = zv.copy()
    # drop triangles behind the near plane
    idx = np.nonzero(ok & (np.abs(sx - Ws / 2).max(1) < Ws * 3) & (np.abs(sy - Hs / 2).max(1) < Hs * 3))[0]
    ids = np.full((Hs, Ws), -1, np.int32); zb = np.full((Hs, Ws), -1e9, np.float32)
    b0 = np.zeros((Hs, Ws), np.float32); b1 = np.zeros((Hs, Ws), np.float32)
    raster(sx[idx], sy[idx], zv[idx], iw[idx], Ws, Hs, ids, zb, b0, b1)
    ids = np.where(ids >= 0, idx[np.clip(ids, 0, len(idx) - 1)], -1)
    hit = ids >= 0
    # ray directions for every pixel
    tt = math.tan(math.radians(fov) / 2)
    xs = ((np.arange(Ws) + 0.5) / Ws * 2 - 1) * tt * aspect; ys = (1 - (np.arange(Hs) + 0.5) / Hs * 2) * tt
    dirs = f[None, None, :] + xs[None, :, None] * r[None, None, :] + ys[:, None, None] * u[None, None, :]
    dirs = dirs / np.linalg.norm(dirs, axis=2, keepdims=True)
    img = np.zeros((Hs, Ws, 3), np.float32)
    sv = np.array(sunv, float); sv /= np.linalg.norm(sv)
    if moment == 'A':
        sun_col = np.array([1.15, 0.72, 0.38]) * 1.5; amb_top = np.array([0.42, 0.40, 0.62]); amb_bot = np.array([0.46, 0.30, 0.24])
        fogc = np.array([0.95, 0.74, 0.70]); fogd = 0.0017 if fog is None else fog
    else:
        sun_col = np.array([0.40, 0.52, 0.86]) * 0.85; amb_top = np.array([0.20, 0.26, 0.42]); amb_bot = np.array([0.10, 0.12, 0.18])
        fogc = np.array([0.20, 0.27, 0.40]); fogd = 0.0075 if fog is None else fog
    # ---- surfaces
    yy, xx = np.nonzero(hit)
    tid = ids[yy, xx]
    a = b0[yy, xx][:, None]; b = b1[yy, xx][:, None]; c = 1 - a - b
    Vt = scene.V[tid]
    P = a * Vt[:, 0] + b * Vt[:, 1] + c * Vt[:, 2]
    Nn = scene.N[tid].copy()
    if hgrid is not None and scene.n_terr > 0:
        if not hasattr(scene, 'ng'):
            hs = gaussian_filter(hgrid, 1.3)
            gy_, gx_ = np.gradient(hs, T.RES)
            ng = np.stack([-gx_, -gy_, np.ones_like(gx_)], -1); ng /= np.linalg.norm(ng, axis=-1, keepdims=True)
            scene.ng = ng.astype(np.float32)
        isT = tid < scene.n_terr
        ixx = np.clip(((P[:, 0] - T.X0) / T.RES).astype(int), 0, T.NX - 1); iyy = np.clip(((P[:, 1] - T.Y0) / T.RES).astype(int), 0, T.NY - 1)
        Nn[isT] = scene.ng[iyy[isT], ixx[isT]]
    d = dirs[yy, xx]
    flip = (Nn * d).sum(1) > 0
    Nn[flip] *= -1
    col = scene.C[tid].copy(); em = scene.E[tid]; kk = scene.K[tid]
    # cobbles and treads on the paved ground
    pv = (np.abs(kk - 0.92) < 0.01) | (np.abs(kk - 0.94) < 0.01)
    if pv.any():
        cu = P[:, 0] / 0.55; cv_ = P[:, 1] / 0.55
        row = np.floor(cv_); cu = cu + (row % 2) * 0.5
        fx = cu - np.floor(cu); fy = cv_ - row
        lines = ((fx < 0.07) | (fy < 0.07)).astype(np.float32)
        hh_ = hash2(np.floor(cu), row)
        col = np.where(pv[:, None], col * (1 - 0.17 * lines[:, None]) * (1 + 0.10 * (hh_[:, None] - 0.5)), col)
    # paint: low and high frequency variation by world position
    n1 = fbm2(P[:, 0] * 0.9, P[:, 1] * 0.9 + P[:, 2] * 0.9, 1, 3)
    n2 = hash2(np.floor(P[:, 0] * 4), np.floor(P[:, 1] * 4) + np.floor(P[:, 2] * 4))
    col = col * (1 + (0.07 * n1 + 0.035 * (n2 - 0.5))[:, None] * np.where(kk[:, None] > 0.3, 1.0, 0.4))
    # shadow
    ndl = np.clip(Nn @ sv, 0, 1)
    sh = scene.in_shadow(P + Nn * 0.22, bias=(0.0012 + 0.010 * (1 - ndl)).astype(np.float32))
    sh = np.where(ndl < 0.06, 0.0, sh)
    lit = ndl * (1 - sh)
    amb = amb_bot[None] * (0.5 - 0.5 * Nn[:, 2:3]) + amb_top[None] * (0.5 + 0.5 * Nn[:, 2:3])
    # cavity: darken near the ground
    if hgrid is not None:
        ix = np.clip(((P[:, 0] - T.X0) / T.RES).astype(int), 0, T.NX - 1); iy = np.clip(((P[:, 1] - T.Y0) / T.RES).astype(int), 0, T.NY - 1)
        hag = P[:, 2] - hgrid[iy, ix]
        ao = np.clip(0.62 + 0.38 * np.clip(hag / 1.6, 0, 1), 0, 1)
        ao = np.where(kk > 0.95, 1.0, ao)
    else:
        ao = 1.0
    # shadow side takes a cool tint
    shade = amb * (ao[:, None] if hasattr(ao, 'shape') else ao) * (1.0 + 0.0 * lit[:, None])
    direct = sun_col[None] * lit[:, None]
    # soft toon step: three-step banding blended with the smooth value for a painted look
    lum = lit
    band = np.round(lum * 3.0) / 3.0
    lum2 = 0.55 * lum + 0.45 * band
    direct = sun_col[None] * (lum2 * (1 - sh))[:, None]
    colr = col * (shade + direct)
    colr = np.where((em > 0.5)[:, None], col * 1.5 + 0.15, colr)
    # B: wet ground reflects the sky a little
    if moment == 'B':
        refl = np.clip(Nn[:, 2], 0, 1) ** 4 * 0.16
        colr += (np.array([0.30, 0.40, 0.62])[None] * refl[:, None]) * (kk[:, None] > 0.5)
    # sun-lit rim on plaster in A
    dist = np.linalg.norm(P - eye[None], axis=1)
    fogf = 1 - np.exp(-fogd * dist)
    # height fog: thicker low down
    fogf = np.clip(fogf * (1.0 + 0.5 * np.exp(-np.clip(P[:, 2], 0, 50) / 10.0)), 0, 0.9)
    colr = colr * (1 - fogf[:, None]) + fogc[None] * fogf[:, None]
    img[yy, xx] = colr
    # ---- sky and sea for everything that is not a surface, and water over the sea floor
    def sea_shade(dd, org, depth):
        # ray-plane z=0
        t = -org[:, 2] / np.minimum(dd[:, 2], -1e-4)
        p = org + dd * t[:, None]
        w1 = fbm2(p[:, 0] * 0.35, p[:, 1] * 0.35, 3, 3) / (1 + t / 250.0); w2 = fbm2(p[:, 0] * 1.4 + 3, p[:, 1] * 1.4, 4, 2) / (1 + t / 40.0) ** 2
        nx = 0.06 * w1 + 0.025 * w2; ny = 0.06 * fbm2(p[:, 0] * 0.35 + 9, p[:, 1] * 0.35 + 1, 6, 3) / (1 + t / 250.0) + 0.025 * fbm2(p[:, 0] * 1.4, p[:, 1] * 1.4 + 5, 8, 2) / (1 + t / 40.0) ** 2
        nrm = np.stack([nx, ny, np.ones_like(nx)], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        refl = dd - 2 * (dd * nrm).sum(1, keepdims=True) * nrm
        refl[:, 2] = np.abs(refl[:, 2])
        fres = 0.04 + 0.96 * (1 - np.clip(-(dd * nrm).sum(1), 0, 1)) ** 5
        sk = sky(refl, moment, sv)
        if moment == 'A':
            shallow = np.array([0.28, 0.62, 0.58]); deep = np.array([0.05, 0.22, 0.36])
        else:
            shallow = np.array([0.10, 0.22, 0.30]); deep = np.array([0.02, 0.05, 0.12])
        k = 1 - np.exp(-np.maximum(depth, 0.1) * 0.28)
        body = shallow[None] * (1 - k[:, None]) + deep[None] * k[:, None]
        cc = body * (1 - fres[:, None]) + sk * fres[:, None] * 1.0
        # glint
        hv = (sv[None] + (-dd)); hv /= np.linalg.norm(hv, axis=1, keepdims=True)
        sp = np.clip((hv * nrm).sum(1), 0, 1) ** (90 if moment == 'A' else 260)
        cc = cc + (np.array([1.0, 0.8, 0.5]) if moment == 'A' else np.array([0.6, 0.7, 1.0]))[None] * (sp * (1.6 if moment == 'A' else 1.3))[:, None]
        # foam where the water is thin
        foam = np.clip(1 - depth / 0.55, 0, 1) * (0.5 + 0.5 * np.sin(p[:, 0] * 2.1 + p[:, 1] * 1.3 + w1 * 6)) ** 2
        cc = cc + foam[:, None] * (0.55 if moment == 'A' else 0.28)
        dist = t
        ff = np.clip(1 - np.exp(-fogd * dist * 0.9), 0, 0.95)
        return cc * (1 - ff[:, None]) + fogc[None] * ff[:, None]
    # underwater floor
    pz = np.zeros(hit.shape, np.float32); pz[yy, xx] = P[:, 2]
    sel = hit & (pz < 0.0)
    uy, ux = np.nonzero(sel)
    if len(uy):
        dd = dirs[uy, ux]
        # depth of the floor under the surface along the view
        pw = np.zeros(hit.shape + (3,), np.float32); pw[yy, xx] = P
        depth = -pw[uy, ux, 2]
        org = np.tile(eye[None], (len(uy), 1))
        cs = sea_shade(dd, org, depth * 1.0 + 0.2)
        # keep a hint of the floor
        floor = img[uy, ux]
        img[uy, ux] = cs * 0.9 + floor * 0.10 * np.exp(-depth * 0.5)[:, None]
    ny_, nx_ = np.nonzero(~hit)
    dd = dirs[ny_, nx_]
    below = dd[:, 2] < -1e-3
    out = np.zeros((len(ny_), 3), np.float32)
    if below.any():
        org = np.tile(eye[None], (int(below.sum()), 1))
        out[below] = sea_shade(dd[below], org, np.full(int(below.sum()), 30.0))
    if (~below).any():
        sk = sky(dd[~below], moment, sv)
        out[~below] = sk
    # horizon haze
    zz = dd[:, 2]
    hz = np.exp(-np.abs(zz) * 28)[:, None]
    out = out * (1 - hz * 0.6) + fogc[None] * hz * 0.6
    img[ny_, nx_] = out
    # ---- ink lines from depth / normal discontinuities
    depth_img = np.where(hit, 1.0 / np.maximum(zb, 1e-6), 1e4).astype(np.float32)
    nimg = np.zeros((Hs, Ws, 3), np.float32); nimg[yy, xx] = Nn
    edge = np.zeros((Hs, Ws), np.float32)
    for (dy, dx) in ((0, 1), (1, 0)):
        d0 = depth_img[:Hs - dy, :Ws - dx]; d1 = depth_img[dy:, dx:]
        rel = np.abs(d0 - d1) / np.minimum(d0, d1)
        dn = (nimg[:Hs - dy, :Ws - dx] * nimg[dy:, dx:]).sum(2)
        e = (rel > 0.035) | ((dn < 0.45) & (rel < 0.02) & hit[:Hs - dy, :Ws - dx] & hit[dy:, dx:])
        edge[:Hs - dy, :Ws - dx] = np.maximum(edge[:Hs - dy, :Ws - dx], e)
        edge[dy:, dx:] = np.maximum(edge[dy:, dx:], e * 0.0)
    # thicken a little, then soften
    edge = cv2.GaussianBlur(edge, (0, 0), 0.7 * ss / 2)
    edge = np.clip(edge * 1.6, 0, 1)
    line = np.array([0.16, 0.10, 0.14]) if moment == 'A' else np.array([0.02, 0.03, 0.07])
    # lines fade with distance so far things stay quiet
    far = np.clip(1 - (np.where(hit, 1 / np.maximum(zb, 1e-6), 400) / 260.0), 0.15, 1.0)
    img = img * (1 - (edge * far * 0.78)[..., None]) + line[None, None] * (edge * far * 0.78)[..., None]
    # glow from lit windows and lamps
    emi = np.zeros((Hs, Ws), np.float32); emi[yy, xx] = (em > 0.5) * np.clip(34.0 / np.maximum(dist, 1.0), 0.12, 1.0) * np.where(em > 0.95, 1.0, 0.45)
    if emi.any():
        g1 = cv2.GaussianBlur(emi, (0, 0), 6 * ss / 2) * 2.2
        g2 = cv2.GaussianBlur(emi, (0, 0), 18 * ss / 2) * 1.8
        img = img + (g1 + g2)[..., None] * (np.array([1.0, 0.62, 0.28]) * (0.5 if moment == 'A' else 1.0))[None, None]
    # downsample
    out = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    # grade and a soft vignette
    gamma = 1 / 2.2
    out = np.clip(out, 0, 1.6)
    if moment == 'A':
        out = out / (1 + 0.18 * out)  # soft shoulder
    else:
        out = out / (1 + 0.35 * out)
    out = np.clip(out, 0, 1) ** gamma
    yv, xv = np.mgrid[0:H, 0:W]
    vig = 1 - 0.22 * (((xv / W - 0.5) * 1.6) ** 2 + ((yv / H - 0.5) * 1.6) ** 2)
    out = out * vig[..., None]
    if rain:
        rng = np.random.default_rng(seed)
        layer = np.zeros((H, W), np.float32)
        for _ in range(int(W * H / 2600)):
            x0 = rng.integers(0, W); y0 = rng.integers(0, H); L = rng.integers(10, 34)
            cv2.line(layer, (int(x0), int(y0)), (int(x0 - L * 0.22), int(y0 + L)), float(rng.uniform(0.15, 0.5)), 1, cv2.LINE_AA)
        out = out + layer[..., None] * np.array([0.65, 0.72, 0.9])[None, None] * 0.55
    return np.clip(out, 0, 1)
