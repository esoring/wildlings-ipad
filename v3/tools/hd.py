"""High-resolution sprite rasteriser (build time only: numpy, scipy, Pillow).

Shapes are placed in design units and drawn at any scale. Every shape carries its surface normal, so it is lit as a
rounded volume; materials add a surface (fur, scales, feathers, rock, metal, ...). Pictures come out as symbolic
colour codes, so one drawing serves normal and rare colours.
"""
import colorsys
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

F = np.float32
TONES = 8
OUTLINE = (26, 18, 40)
_LV = (-0.52, -0.74, 0.62)
_n = math.sqrt(sum(v * v for v in _LV))
LX, LY, LZ = (v / _n for v in _LV)
FAR = -0.34
# light value -> tone 0..7 (4 is the plain colour)
_D = np.array([-0.75, -0.42, -0.12, 0.16, 0.44, 0.70, 0.87, 0.97], F)


# ---------------------------------------------------------------------------
# colour
def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t + 0.5) for i in range(3))


def _hshift(h, target, amt):
    d = ((target - h + 0.5) % 1.0) - 0.5
    return (h + d * amt) % 1.0


def _rgb(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return (int(r * 255 + 0.5), int(g * 255 + 0.5), int(b * 255 + 0.5))


def shade(c, f):
    if f >= 1:
        return tuple(min(255, int(v + (255 - v) * (f - 1))) for v in c[:3])
    return tuple(max(0, int(v * f)) for v in c[:3])


def ramp(c, glow=False):
    """Eight hue-shifted tones, violet-leaning in the shadow and warm in the light."""
    c = tuple(int(v) for v in c[:3])
    h, l, s = colorsys.rgb_to_hls(*(v / 255.0 for v in c))
    if glow:
        k = [(0, _rgb(_hshift(h, 0.98, 0.25), l * 0.66, min(1.0, s * 1.1))), (2, _rgb(_hshift(h, 0.98, 0.12), l * 0.84, s)),
             (4, c), (5.6, _rgb(_hshift(h, 0.14, 0.15), l + (1 - l) * 0.42, s * 0.95)),
             (7, _rgb(_hshift(h, 0.14, 0.25), l + (1 - l) * 0.80, s * 0.75))]
    else:
        chroma = (max(c) - min(c)) / 255.0
        grey = s < 0.12 or chroma < 0.09
        if grey:
            s = min(s, 0.14)
        dh = 0.68 if grey else _hshift(h, 0.70, 0.20)
        sh = 0.68 if grey else _hshift(h, 0.70, 0.09)
        lh = h if grey else _hshift(h, 0.13, 0.05)
        hh = h if grey else _hshift(h, 0.13, 0.12)
        k = [(0, _rgb(dh, l * 0.44, max(s, 0.16) if grey else min(1.0, s * 1.10 + 0.06))),
             (2, _rgb(sh, l * 0.72, max(s, 0.16) if grey else min(1.0, s * 1.06 + 0.04))),
             (4, c),
             (5.6, _rgb(lh, l + min(0.15, (1 - l) * 0.34), s * 0.95)),
             (7, _rgb(hh, l + min(0.34, (1 - l) * 0.68), s * 0.82))]
    out = []
    for t in range(TONES):
        for (a, ca), (b, cb) in zip(k, k[1:]):
            if a <= t <= b:
                out.append(mix(ca, cb, (t - a) / (b - a)))
                break
    return out


# ---------------------------------------------------------------------------
# surfaces: tileable value maps, sampled in the shape's own coordinates
T = 96


def _tile_add(a, y, x, v):
    a[int(y) % T, int(x) % T] = v


def _make_textures():
    rng = np.random.default_rng(4)
    tx = {}
    a = np.zeros((T, T), F)            # fur: short tapering strokes combed downwards
    for _ in range(330):
        x, y = rng.integers(0, T, 2)
        ln = rng.integers(3, 7)
        v = rng.choice((-1.0, 0.85))
        dx = rng.uniform(-0.6, 0.6)
        for i in range(ln):
            _tile_add(a, y + i, x + dx * i, v * (1.0 - 0.55 * i / ln))
            if i < ln * 0.45:
                _tile_add(a, y + i, x + dx * i + 1, v * 0.6)
    tx["fur"] = a
    yy, xx = np.mgrid[0:T, 0:T]

    def scallop(w, h, dark, light):
        row = yy // h
        cx = (xx + (row % 2) * (w // 2)) % w - w / 2 + 0.5
        cy = yy % h
        r = np.sqrt((cx / (w / 2)) ** 2 + (cy / h) ** 2)
        s = np.where(r > 0.98, dark, np.where(r > 0.72, 0.0, np.where((r < 0.4) & (cy > 1), light, light * 0.5)))
        s = np.where(cy == 0, dark * 0.6, s)
        return s.astype(F)
    tx["feather"] = scallop(12, 8, -1.0, 0.35)
    tx["scale"] = scallop(8, 6, -0.9, 0.45)
    tx["bigscale"] = scallop(16, 12, -1.1, 0.4)
    pts = rng.integers(0, T, (46, 2))
    best = np.full((T, T), 1e9, F)
    second = best.copy()
    val = np.zeros((T, T), F)
    for i, (py, px) in enumerate(pts):
        dy = np.minimum(abs(yy - py), T - abs(yy - py))
        dx = np.minimum(abs(xx - px), T - abs(xx - px))
        d = np.sqrt(dy * dy * 1.3 + dx * dx)
        k = d < best
        second = np.where(k, best, np.minimum(second, d))
        val[k] = rng.uniform(-0.8, 0.8)
        best = np.minimum(best, d)
    edge = second - best
    tx["rock"] = np.where(edge < 1.3, -1.5, np.where(edge < 2.6, val + 0.5, val)).astype(F)
    tx["ice"] = np.where(edge < 1.2, 1.1, val * 0.9).astype(F)
    b = np.zeros((T, T), F)
    b[:] = rng.uniform(-0.22, 0.22, (T, 1))
    tx["metal"] = b
    c = np.zeros((T, T), F)
    for x0 in range(0, T, 6):
        ph = rng.uniform(0, 6)
        for y in range(T):
            x = int(x0 + 1.4 * math.sin(y * 2 * math.pi / 32 + ph))
            _tile_add(c, y, x, -1.0 if (y // 11 + x0) % 4 else 0.0)
            _tile_add(c, y, x + 1, 0.5)
    tx["bark"] = c
    n = ndi.zoom(rng.uniform(-1, 1, (T // 6, T // 6)), 6, order=1, mode="grid-wrap", grid_mode=True)[:T, :T].astype(F)
    tx["skin"] = np.where(n > 0.45, 0.5, np.where(n < -0.5, -0.45, 0)).astype(F)
    lf = np.zeros((T, T), F)
    lf[(np.abs((yy % 16) - 8) < 1)] = -0.8
    lf[((xx + np.abs((yy % 16) - 8)) % 8) == 0] = -0.5
    tx["leaf"] = lf
    sp = np.zeros((T, T), F)
    k = rng.random((T, T))
    sp[k > 0.955] = 1.2
    sp[k < 0.05] = -0.7
    tx["speck"] = sp
    w = np.zeros((T, T), F)
    w[(xx + yy) % 4 == 0] = 0.3
    w[(xx - yy) % 4 == 0] = -0.3
    tx["cloth"] = w
    return tx


TEX = _make_textures()
# surface: (texture, strength in tones, gloss, extra)
SURF = {
    "smooth": (None, 0, 0.0), "fur": ("fur", 0.62, 0.0), "feather": ("feather", 0.62, 0.0), "scale": ("scale", 0.60, 0.10),
    "bigscale": ("bigscale", 0.6, 0.06), "rock": ("rock", 0.95, 0.0), "ice": ("ice", 0.8, 0.22), "metal": ("metal", 1.0, 0.30),
    "bark": ("bark", 0.8, 0.0), "skin": ("skin", 0.7, 0.06), "slime": (None, 0, 0.26), "chitin": (None, 0, 0.20),
    "leaf": ("leaf", 0.5, 0.04), "speck": ("speck", 0.7, 0.0), "cloth": ("cloth", 0.7, 0.0), "ghost": (None, 0, 0.0),
    "gloss": (None, 0, 0.16),
}


def spline(pts, steps=6, closed=False):
    """Catmull-Rom through points of any dimension."""
    n = len(pts[0])
    if closed:
        P = [pts[-1]] + list(pts) + [pts[0], pts[1]]
    else:
        P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(steps):
            t = k / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(n)))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def bulge_edges(pts, b, steps=5):
    """Turn straight polygon edges into shallow arcs; corners stay sharp."""
    n = len(pts)
    ax = sum(p[0] for p in pts) / n
    ay = sum(p[1] for p in pts) / n
    out = []
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        nx, ny = -dy, dx
        if (((x0 + x1) / 2 - ax) * nx + ((y0 + y1) / 2 - ay) * ny) < 0:
            nx, ny = -nx, -ny
        out.append((x0, y0))
        for k in range(1, steps):
            t = k / steps
            h = 4 * t * (1 - t) * b
            out.append((x0 + dx * t + nx * h, y0 + dy * t + ny * h))
    return out


class Canvas:
    def __init__(self, w=64, h=64, S=3.0, floor=None, dry=False):
        self.S = S
        self.dry = dry
        self.W, self.H = int(round(w * S)), int(round(h * S))
        self.X = ((np.arange(self.W) + 0.5) / S)[None, :].astype(F)
        self.Y = ((np.arange(self.H) + 0.5) / S)[:, None].astype(F)
        sh = (self.H, self.W)
        self.floor = self.H if floor is None else int(round(floor * S))
        self.mat = np.full(sh, -1, np.int32)
        self.lt = np.zeros(sh, F)
        self.ht = np.zeros(sh, F)
        self.pid = np.zeros(sh, np.int16)
        self.tu = np.zeros(sh, F)
        self.tv = np.zeros(sh, F)
        self.over = np.zeros(sh, np.int32)
        self.soft = np.zeros(sh, bool)          # where a limb melts into the body: no contour, no cast shadow
        self.part = 0
        self.ramps, self.glow, self.surf, self.names = [], [], [], []
        self.noline = set()
        self.inks = [None]
        self.ink_id = {}

    # -- colours -------------------------------------------------------------
    def material(self, color, glow=False, surf="smooth", name=None):
        self.ramps.append(ramp(color, glow))
        self.glow.append(glow)
        self.surf.append(surf)
        self.names.append(name or "m%d" % (len(self.ramps) - 1))
        return len(self.ramps) - 1

    def ink(self, name, rgb):
        if name not in self.ink_id:
            self.ink_id[name] = len(self.inks)
            self.inks.append((name, tuple(int(v) for v in rgb[:3])))
        return self.ink_id[name]

    # -- raster helpers --------------------------------------------------------
    def _part(self, join, line):
        if join and self.part:
            return self.part
        self.part += 1
        if not line:
            self.noline.add(self.part)
        return self.part

    def _box(self, x0, y0, x1, y1):
        S = self.S
        a, b = max(0, int(math.floor(x0 * S)) - 1), min(self.W, int(math.ceil(x1 * S)) + 2)
        c, d = max(0, int(math.floor(y0 * S)) - 1), min(self.floor, int(math.ceil(y1 * S)) + 2)
        if a >= b or c >= d:
            return None
        return np.s_[c:d, a:b]

    def _put(self, sl, k, m, d, h, p, join, u, v, blend=None):
        if join:
            k = k & ~((self.pid[sl] == p) & (self.ht[sl] >= h))
        self.soft[sl][k] = False
        if blend is not None:            # (x, y, r0, r1): melts into what lies below within r0, is itself beyond r1
            bx, by, r0, r1 = blend
            w = np.sqrt((self.X[:, sl[1]] - bx) ** 2 + (self.Y[sl[0]] - by) ** 2)
            w = np.clip((w - r0) / max(1e-3, r1 - r0), 0, 1)
            w = np.where(self.mat[sl] >= 0, w * w * (3 - 2 * w), 1.0)
            d = self.lt[sl] * (1 - w) + d * w
            self.soft[sl][k & (w < 0.97)] = True
            a = k & (w < 0.5)
            self.lt[sl][a] = d[a]
            self.mat[sl][a & (w > 0.12)] = m
            k = k & ~a
        self.mat[sl][k] = m
        self.pid[sl][k] = p
        for dst, src in ((self.lt, d), (self.ht, h), (self.tu, u), (self.tv, v)):
            dst[sl][k] = (np.broadcast_to(src, k.shape)[k]) if isinstance(src, np.ndarray) else src

    # -- solids ----------------------------------------------------------------
    def ell(self, cx, cy, rx, ry, m, rot=0.0, join=False, bias=0.0, line=True, puff=1.0, tuft=0.0, teeth=9, tphase=0.0, blend=None):
        p = self._part(join, line)
        if self.dry:
            return p
        e = 0.6 / self.S
        rx, ry = max(rx, e), max(ry, e)
        ca, sa = math.cos(rot), math.sin(rot)
        R = max(rx, ry) * (1 + tuft)
        sl = self._box(cx - R, cy - R, cx + R, cy + R)
        if sl is None:
            return p
        px, py = self.X[:, sl[1]] - cx, self.Y[sl[0]] - cy
        u = (px * ca + py * sa) / rx
        v = (py * ca - px * sa) / ry
        q = u * u + v * v
        if tuft:
            an = np.arctan2(v, u) / (2 * math.pi) * teeth + tphase
            f = an - np.floor(an)
            lim = 1 + tuft * np.where(f < 0.72, f / 0.72, (1 - f) / 0.28)
            q = q / (lim * lim)
        k = q <= 1.0
        qq = np.minimum(q, 1.0) * (puff * puff)
        w = np.sqrt(np.maximum(0, 1.0 - qq))
        d = (u * ca - v * sa) * puff * LX + (u * sa + v * ca) * puff * LY + w * LZ + bias
        self._put(sl, k, m, d, w * min(rx, ry), p, join, u * rx * self.S, v * ry * self.S, blend)
        return p

    def cap(self, x1, y1, x2, y2, r1, r2, m, join=False, bias=0.0, line=True, u0=0.0, blend=None):
        p = self._part(join, line)
        if self.dry:
            return p
        e = 0.62 / self.S
        r1, r2 = max(r1, e), max(r2, e)
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        R = max(r1, r2)
        sl = self._box(min(x1, x2) - R, min(y1, y2) - R, max(x1, x2) + R, max(y1, y2) + R)
        if sl is None:
            return p
        X, Y = self.X[:, sl[1]], self.Y[sl[0]]
        t = np.clip(((X - x1) * dx + (Y - y1) * dy) / l2, 0, 1) if l2 > 1e-9 else np.zeros((Y.shape[0], X.shape[1]), F)
        r = r1 + (r2 - r1) * t
        ex, ey = X - (x1 + dx * t), Y - (y1 + dy * t)
        q = (ex * ex + ey * ey) / (r * r)
        k = q <= 1.0
        w = np.sqrt(np.maximum(0, 1.0 - q))
        ln = math.sqrt(l2) if l2 > 1e-9 else 1.0
        side = (ex * -dy + ey * dx) / ln
        self._put(sl, k, m, (ex / r) * LX + (ey / r) * LY + w * LZ + bias, w * r, p, join, side * self.S, (u0 + t * ln) * self.S, blend)
        return p

    def chain(self, pts, m, join=False, bias=0.0, line=True, blend=None):
        p = self._part(join, line)
        if len(pts) == 1:
            x, y, r = pts[0]
            self.ell(x, y, r, r, m, join=True, bias=bias, blend=blend)
        u = 0.0
        for a, b in zip(pts, pts[1:]):
            self.cap(a[0], a[1], b[0], b[1], a[2], b[2], m, join=True, bias=bias, u0=u, blend=blend)
            u += math.hypot(b[0] - a[0], b[1] - a[1])
        return p

    def poly_mask(self, pts):
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        sl = self._box(min(xs), min(ys), max(xs), max(ys))
        if sl is None:
            return None, None
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        K = 4
        im = Image.new("L", (w * K, h * K), 0)
        ox, oy = sl[1].start, sl[0].start
        q = [((x * self.S - ox) * K, (y * self.S - oy) * K) for x, y in pts]
        ImageDraw.Draw(im).polygon(q, fill=255)
        a = np.asarray(im, np.uint16).reshape(h, K, w, K).sum((1, 3))
        return sl, a > 255 * K * K * 0.47

    def poly(self, pts, m, join=False, bias=0.0, line=True, tilt=(0.0, 0.0), cone=False, bevel=True, h=0.6, bulge=0.0,
             round_=0.55, axis=None):
        """A plate that swells towards its middle line."""
        p = self._part(join, line)
        if self.dry or len(pts) < 3:
            return p
        if bulge:
            pts = bulge_edges(pts, bulge)
        sl, k = self.poly_mask(pts)
        if sl is None or not k.any():
            return p
        nx, ny = tilt
        nz = 1.0
        cx = sum(q[0] for q in pts) / len(pts)
        cy = sum(q[1] for q in pts) / len(pts)
        if bevel:
            pad = np.pad(k, 1)
            dist = ndi.distance_transform_edt(pad)
            mx = dist.max()
            R = max(1.5, mx * (1.0 if cone else round_))
            gy, gx = np.gradient(ndi.gaussian_filter(dist, 0.8))
            dist, gy, gx = dist[1:-1, 1:-1], gy[1:-1, 1:-1], gx[1:-1, 1:-1]
            f = np.clip(1 - (dist - 0.5) / R, 0, 1)
            if cone:
                f = np.maximum(f, 0.55)
            f = f * (0.95 if cone else 0.85)
            nx = nx - gx * f
            ny = ny - gy * f
            nz = np.sqrt(np.maximum(0.06, 1 - np.minimum(0.94, f * f)))
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        d = (nx * LX + ny * LY + nz * LZ) / nn + bias
        a = axis if axis is not None else 0.0
        ca, sa = math.cos(a), math.sin(a)
        X, Y = self.X[:, sl[1]] - cx, self.Y[sl[0]] - cy
        self._put(sl, k, m, d if isinstance(d, np.ndarray) else np.full(k.shape, d, F), h, p, join,
                  (X * ca + Y * sa) * self.S, (Y * ca - X * sa) * self.S)
        return p

    def box(self, x, y, w, h, m, r=1.5, join=False, bias=0.0, line=True, e=2.0, rot=0.0, cx=None, cy=None):
        """Rounded box with bevelled edges; rot turns it around (cx, cy)."""
        p = self._part(join, line)
        if self.dry:
            return p
        mx, my = x + w / 2, y + h / 2
        R = math.hypot(w, h) / 2 + 0.5
        ca, sa = math.cos(rot), math.sin(rot)
        if cx is not None:
            dx, dy = mx - cx, my - cy
            mx, my = cx + dx * ca - dy * sa, cy + dx * sa + dy * ca
        sl = self._box(mx - R, my - R, mx + R, my + R)
        if sl is None:
            return p
        X, Y = self.X[:, sl[1]] - mx, self.Y[sl[0]] - my
        u, v = X * ca + Y * sa, Y * ca - X * sa
        ax, ay = np.abs(u) - w / 2 + r, np.abs(v) - h / 2 + r
        sd = np.sqrt(np.maximum(ax, 0) ** 2 + np.maximum(ay, 0) ** 2) + np.minimum(np.maximum(ax, ay), 0) - r
        k = sd <= 0
        fx = np.sign(u) * np.clip(1 - (w / 2 - np.abs(u)) / e, 0, 1)
        fy = np.sign(v) * np.clip(1 - (h / 2 - np.abs(v)) / e, 0, 1)
        nx, ny = fx * ca - fy * sa, fx * sa + fy * ca
        nn = np.sqrt(nx * nx + ny * ny + 1)
        self._put(sl, k, m, (nx * LX + ny * LY + LZ) / nn + bias, 1.0, p, join, u * self.S, v * self.S)
        return p

    # -- decals ------------------------------------------------------------------
    def _decal(self, sl, k, m, parts, tone):
        k = k & (self.mat[sl] >= 0)
        if parts is not None:
            q = np.zeros_like(k)
            for a in parts:
                q |= self.pid[sl] == a
            k = k & q
        if m is not None:
            self.mat[sl][k] = m
        if tone is not None:
            self.lt[sl][k] += np.broadcast_to(tone, k.shape)[k] if isinstance(tone, np.ndarray) else tone

    def dell(self, cx, cy, rx, ry, m, parts=None, rot=0.0, tone=None, rag=0.0, teeth=11, soft=False):
        if self.dry:
            return
        e = 0.5 / self.S
        rx, ry = max(rx, e), max(ry, e)
        ca, sa = math.cos(rot), math.sin(rot)
        R = max(rx, ry) * (1 + rag)
        sl = self._box(cx - R, cy - R, cx + R, cy + R)
        if sl is None:
            return
        px, py = self.X[:, sl[1]] - cx, self.Y[sl[0]] - cy
        u, v = (px * ca + py * sa) / rx, (py * ca - px * sa) / ry
        q = u * u + v * v
        if rag:
            an = np.arctan2(v, u) / (2 * math.pi) * teeth
            f = an - np.floor(an)
            f2 = an * 2.3 - np.floor(an * 2.3)
            lim = 1 + rag * (np.abs(f - 0.5) * 2 * 0.7 + np.abs(f2 - 0.5) * 0.6 - 0.3)
            q = q / (lim * lim)
        if soft and tone is not None:
            tone = (1 - np.minimum(q, 1)) * tone
        self._decal(sl, q <= 1.0, m, parts, tone)

    def dpoly(self, pts, m, parts=None, tone=None, bulge=0.0):
        if self.dry:
            return
        if bulge:
            pts = bulge_edges(pts, bulge)
        sl, k = self.poly_mask(pts)
        if sl is not None:
            self._decal(sl, k, m, parts, tone)

    def dcap(self, x1, y1, x2, y2, r, m, parts=None, tone=None, r2=None):
        if self.dry:
            return
        r2 = r if r2 is None else r2
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        R = max(r, r2)
        sl = self._box(min(x1, x2) - R, min(y1, y2) - R, max(x1, x2) + R, max(y1, y2) + R)
        if sl is None:
            return
        X, Y = self.X[:, sl[1]], self.Y[sl[0]]
        t = np.clip(((X - x1) * dx + (Y - y1) * dy) / l2, 0, 1) if l2 > 1e-9 else 0.0
        ex, ey = X - (x1 + dx * t), Y - (y1 + dy * t)
        rr = np.maximum(r + (r2 - r) * t, 0.5 / self.S)
        self._decal(sl, ex * ex + ey * ey <= rr * rr, m, parts, tone)

    def dline(self, pts, r, m, parts=None, tone=None):
        for a, b in zip(pts, pts[1:]):
            self.dcap(a[0], a[1], b[0], b[1], r, m, parts, tone)

    # -- inks: flat shapes drawn over everything (eyes, mouths, sparkles); positions in pixels ----
    def _ink(self, sl, k, ink, clip=False):
        if clip:
            k = k & (self.mat[sl] >= 0)
        self.over[sl][k] = ink

    def iell(self, cx, cy, rx, ry, ink, rot=0.0, clip=False, y0=None, y1=None):
        if self.dry:
            return
        ca, sa = math.cos(rot), math.sin(rot)
        R = max(rx, ry) + 1
        a, b = max(0, int(cx - R)), min(self.W, int(cx + R) + 2)
        c, d = max(0, int(cy - R)), min(self.H, int(cy + R) + 2)
        if a >= b or c >= d:
            return
        X, Y = np.arange(a, b)[None, :] + 0.5 - cx, np.arange(c, d)[:, None] + 0.5 - cy
        k = ((X * ca + Y * sa) / max(rx, 0.5)) ** 2 + ((Y * ca - X * sa) / max(ry, 0.5)) ** 2 <= 1
        if y0 is not None:
            k = k & (Y + cy >= y0)
        if y1 is not None:
            k = k & (Y + cy <= y1)
        self._ink(np.s_[c:d, a:b], k, ink, clip)

    def ipoly(self, pts, ink, clip=False):
        if self.dry:
            return
        S = self.S
        sl, k = self.poly_mask([(x / S, y / S) for x, y in pts])
        if sl is not None:
            self._ink(sl, k, ink, clip)

    def iline(self, pts, w, ink, clip=False):
        if self.dry:
            return
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            R = w / 2 + 1
            a, b = max(0, int(min(x1, x2) - R)), min(self.W, int(max(x1, x2) + R) + 2)
            c, d = max(0, int(min(y1, y2) - R)), min(self.H, int(max(y1, y2) + R) + 2)
            if a >= b or c >= d:
                continue
            X, Y = np.arange(a, b)[None, :] + 0.5, np.arange(c, d)[:, None] + 0.5
            dx, dy = x2 - x1, y2 - y1
            l2 = dx * dx + dy * dy
            t = np.clip(((X - x1) * dx + (Y - y1) * dy) / l2, 0, 1) if l2 > 1e-9 else 0.0
            k = (X - x1 - dx * t) ** 2 + (Y - y1 - dy * t) ** 2 <= (w / 2) ** 2 + 0.02
            self._ink(np.s_[c:d, a:b], k, ink, clip)

    def unink(self, sl):
        self.over[sl] = 0

    # -- final picture -------------------------------------------------------------
    def tone(self):
        """Tone 0..7 for every filled pixel."""
        d = self.lt.copy()
        solid = self.mat >= 0
        pid = self.pid
        glow = np.zeros(len(self.ramps) + 1, bool)
        glow[:len(self.glow)] = self.glow
        g = glow[self.mat]
        # parts in front throw a soft shadow down and to the right
        k = self.S / 3.0
        sh = np.zeros_like(d)
        hard = np.where(self.soft, 0, pid)
        for dy, dx, w in ((1, 1, 0.42), (2, 1, 0.38), (3, 2, 0.32), (4, 3, 0.25), (6, 4, 0.17), (8, 5, 0.09)):
            dy, dx = max(1, int(round(dy * k))), max(1, int(round(dx * k)))
            f = np.zeros_like(pid)
            f[dy:, dx:] = hard[:-dy, :-dx]
            sh = np.maximum(sh, np.where(f > pid, w, 0))
        d -= np.where(solid & ~g, sh, 0)
        t = np.interp(d, _D, np.arange(8, dtype=F)).astype(F)
        for i, name in enumerate(self.surf):
            tex, amp, gloss = SURF[name]
            if tex is None and not gloss and name != "ghost":
                continue
            m = self.mat == i
            if not m.any():
                continue
            if tex:
                s = TEX[tex]
                yy, xx = self.tv[m].astype(np.int32) % T, self.tu[m].astype(np.int32) % T
                t[m] += s[yy, xx] * amp
            dm = d[m]
            if name == "metal":
                t[m] = (t[m] - 3.5) * 1.18 + 3.4 + 1.9 * np.exp(-((dm - 0.02) / 0.06) ** 2)
            elif name in ("slime", "ghost"):
                t[m] = np.maximum(t[m], 2.1 + 1.6 * np.clip(-dm - 0.05, 0, 0.6))
            elif name == "ice":
                t[m] = np.maximum(t[m], 1.6)
            if gloss:
                t[m] += np.where(dm > 0.985 - gloss, 2.2, 0) + np.where(dm > 0.93 - gloss * 1.35, 0.7, 0)
        # reflected light along the shaded rim
        return np.clip(np.rint(t), 0, 7).astype(np.int16)

    def render(self):
        """(codes, table): code -> (name, rgb); 0 is clear."""
        solid = self.mat >= 0
        t = self.tone()
        nm = len(self.ramps)
        code = np.where(solid, 1 + self.mat * 12 + t, 0).astype(np.int32)
        pid = self.pid
        # contour on the part behind
        nol = np.zeros(self.part + 2, bool)
        for a in self.noline:
            nol[a] = True
        con = np.zeros_like(solid)
        hard = np.where(self.soft, 0, pid)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            f = np.roll(np.roll(hard, dy, 0), dx, 1)
            con |= (f > pid) & solid & ~nol[f] & ~self.soft
        code[con] = (1 + self.mat * 12 + 8)[con]
        inks = self.over > 0
        code[inks] = 100000 + self.over[inks]
        full = solid | inks
        # coloured outline, heavier on the shaded side
        m = np.where(solid, self.mat, 0)

        def nb(a, dy, dx):
            return np.roll(np.roll(a, dy, 0), dx, 1)
        ring = np.zeros_like(code)
        for kind, dirs in ((9, ((1, 0), (0, 1))), (10, ((-1, 0), (0, -1)))):   # 9: shaded side, 10: lit side
            for dy, dx in dirs:
                f = nb(full, dy, dx) & ~full & (ring == 0)
                f &= nb(solid, dy, dx)
                ring[f] = (1 + nb(m, dy, dx) * 12 + kind)[f]
                f = nb(inks & ~solid, dy, dx) & ~full & (ring == 0)
                ring[f] = -1
        code = np.where(ring > 0, ring, code)
        if self.S >= 2.2:
            r1 = ring > 0
            f = (nb(r1 & (ring % 12 == 10), 1, 0) | nb(r1 & (ring % 12 == 10), 0, 1)) & (code == 0)
            src = np.maximum(nb(np.where(ring % 12 == 10, ring, 0), 1, 0), nb(np.where(ring % 12 == 10, ring, 0), 0, 1))
            code[f] = (src + 1)[f]
        tab = {}
        for c in np.unique(code):
            if c > 0:
                tab[int(c)] = self.colour(int(c))
        code[code < 0] = 0
        return code, tab

    def colour(self, c):
        """(name, rgb) of a colour code; also valid on a dry canvas that repeated the same drawing."""
        if c >= 100000:
            return self.inks[c - 100000]
        mi, k = divmod(c - 1, 12)
        r = self.ramps[mi]
        if k < 8:
            rgb = r[k]
        elif k == 8:
            rgb = r[0] if self.glow[mi] else mix(r[0], OUTLINE, 0.30)
        else:
            rgb = mix(r[0], OUTLINE, ((0.55, 0.35, 0.62) if self.glow[mi] else (0.70, 0.46, 0.84))[k - 9])
        return "%s.%d" % (self.names[mi], k), rgb

    def image(self):
        """RGBA array for previews."""
        code, tab = self.render()
        out = np.zeros(code.shape + (4,), np.uint8)
        for c, (_, rgb) in tab.items():
            k = code == c
            out[k, :3] = rgb
            out[k, 3] = 255
        return out
