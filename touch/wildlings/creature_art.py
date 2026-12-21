"""Creature sprites, version 3: crisp 64x64 pixel art drawn entirely in code.

How a Wildling is drawn
  * A body plan (quad, biped, bird, serpent, ...) places simple 3D-ish
    primitives: ellipsoids, tapered tubes, flat plates and boxes.
  * Every primitive is rasterised straight into a 64x64 grid together with its
    surface normal. The normal picks one of five colours from a hue-shifted
    ramp (violet-leaning shadows, warm highlights), so each part reads as a
    rounded volume lit from the top left.
  * Where a part overlaps another, the part behind it gets a 1-pixel contour,
    and the whole sprite gets a coloured outline (dark versions of its own
    colours instead of flat black).
  * Eyes and mouths are stamped from small hand-made pixel templates, so faces
    stay crisp at every size.
Species data only names the plan, colours and features (see data/species.py).
Public API: creature(), white_silhouette(), creature_canvas(), footprint().
"""
import colorsys
import math

import pygame

W = 64                      # canvas size in art pixels
GX, GY = 32.0, 60.0         # ground anchor: feet stand on row 60
OUTLINE = (26, 18, 40)
_LV = (-0.52, -0.74, 0.62)  # light from the top left, towards the viewer
_n = math.sqrt(sum(v * v for v in _LV))
LX, LY, LZ = (v / _n for v in _LV)
BANDS = (-0.34, 0.20, 0.69, 0.93)   # light thresholds between the 5 ramp colours
FAR = -0.34                 # extra shade for parts on the far side of the body
_cache = {}


# ---------------------------------------------------------------------------
# colour
def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t + 0.5) for i in range(3))


def _hshift(h, target, amt):
    d = ((target - h + 0.5) % 1.0) - 0.5
    return (h + d * amt) % 1.0


def _rgb(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return (int(r * 255 + 0.5), int(g * 255 + 0.5), int(b * 255 + 0.5))


def ramp(c, glow=False):
    """Deep shadow, shadow, base, light, highlight - hue-shifted like a hand-picked palette."""
    c = tuple(int(v) for v in c[:3])
    h, l, s = colorsys.rgb_to_hls(*(v / 255.0 for v in c))
    if glow:
        return [_rgb(_hshift(h, 0.98, 0.25), l * 0.70, min(1.0, s * 1.1)),
                _rgb(_hshift(h, 0.98, 0.10), l * 0.86, s),
                c,
                _rgb(_hshift(h, 0.14, 0.15), l + (1 - l) * 0.45, s * 0.95),
                _rgb(_hshift(h, 0.14, 0.25), l + (1 - l) * 0.78, s * 0.75)]
    chroma = (max(c) - min(c)) / 255.0
    grey = s < 0.12 or chroma < 0.09
    if grey:
        s = min(s, 0.14)
    dh = 0.68 if grey else _hshift(h, 0.70, 0.17)
    sh = 0.68 if grey else _hshift(h, 0.70, 0.08)
    lh = h if grey else _hshift(h, 0.13, 0.05)
    hh = h if grey else _hshift(h, 0.13, 0.10)
    ss = max(s, 0.16) if grey else min(1.0, s * 1.08 + 0.04)
    return [
        _rgb(dh, l * 0.52, max(s, 0.14) if grey else min(1.0, s * 1.12 + 0.06)),
        _rgb(sh, l * 0.75, ss),
        c,
        _rgb(lh, l + min(0.16, (1 - l) * 0.32), s * 0.95),
        _rgb(hh, l + min(0.34, (1 - l) * 0.64), s * 0.80),
    ]


def shade(c, f):
    if f >= 1:
        return tuple(min(255, int(v + (255 - v) * (f - 1))) for v in c[:3])
    return tuple(max(0, int(v * f)) for v in c[:3])


# ---------------------------------------------------------------------------
# raster
def _poly_pixels(pts, floor):
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(floor - 1, int(math.ceil(max(ys))))
    n = len(pts)
    out = []
    for y in range(y0, y1 + 1):
        cy = y + 0.5
        cr = []
        for k in range(n):
            ax, ay = pts[k]
            bx, by = pts[(k + 1) % n]
            if (ay <= cy < by) or (by <= cy < ay):
                cr.append(ax + (cy - ay) * (bx - ax) / (by - ay))
        cr.sort()
        for k in range(0, len(cr) - 1, 2):
            xa = max(0, int(math.ceil(cr[k] - 0.5)))
            xb = min(W - 1, int(math.floor(cr[k + 1] - 0.5)))
            for x in range(xa, xb + 1):
                out.append((x, y))
    return out


class Sprite:
    """A 64x64 grid of (material, light, height, part) cells."""

    def __init__(self, floor=GY):
        n = W * W
        self.mat = [-1] * n
        self.lt = [0.0] * n
        self.ht = [0.0] * n
        self.pid = [0] * n
        self.part = 0
        self.ramps = []
        self.glow = []
        self.noline = set()
        self.over = {}
        self.floor = int(floor)

    def material(self, color, glow=False):
        self.ramps.append(ramp(color, glow))
        self.glow.append(glow)
        return len(self.ramps) - 1

    def _part(self, join, line):
        if join and self.part:
            return self.part
        self.part += 1
        if not line:
            self.noline.add(self.part)
        return self.part

    def _bbox(self, x0, y0, x1, y1):
        return (max(0, int(math.floor(x0))), max(0, int(math.floor(y0))),
                min(W - 1, int(math.ceil(x1))), min(self.floor - 1, int(math.ceil(y1))))

    def _put(self, i, m, d, h, p, join):
        if join and self.pid[i] == p and self.ht[i] >= h:
            return
        self.mat[i] = m
        self.lt[i] = d
        self.ht[i] = h
        self.pid[i] = p

    # -- solid primitives -------------------------------------------------
    def ell(self, cx, cy, rx, ry, m, rot=0.0, join=False, bias=0.0, line=True, puff=1.0):
        p = self._part(join, line)
        rx, ry = max(rx, 0.62), max(ry, 0.62)
        ca, sa = math.cos(rot), math.sin(rot)
        R = max(rx, ry) + 1
        x0, y0, x1, y1 = self._bbox(cx - R, cy - R, cx + R, cy + R)
        hr = min(rx, ry)
        for y in range(y0, y1 + 1):
            py = y + 0.5 - cy
            row = y * W
            for x in range(x0, x1 + 1):
                px = x + 0.5 - cx
                u = (px * ca + py * sa) / rx
                v = (py * ca - px * sa) / ry
                q = u * u + v * v
                if q > 1.0:
                    continue
                if puff != 1.0:
                    u *= puff
                    v *= puff
                    q *= puff * puff
                w = math.sqrt(1.0 - q)
                nx = u * ca - v * sa
                ny = u * sa + v * ca
                self._put(row + x, m, nx * LX + ny * LY + w * LZ + bias, w * hr, p, join)
        return p

    def cap(self, x1, y1, x2, y2, r1, r2, m, join=False, bias=0.0, line=True):
        p = self._part(join, line)
        r1, r2 = max(r1, 0.72), max(r2, 0.72)
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        R = max(r1, r2) + 1
        x0, y0, xb, yb = self._bbox(min(x1, x2) - R, min(y1, y2) - R, max(x1, x2) + R, max(y1, y2) + R)
        for y in range(y0, yb + 1):
            py = y + 0.5
            row = y * W
            for x in range(x0, xb + 1):
                px = x + 0.5
                t = ((px - x1) * dx + (py - y1) * dy) / l2 if l2 > 1e-9 else 0.0
                t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                r = r1 + (r2 - r1) * t
                ex = px - (x1 + dx * t)
                ey = py - (y1 + dy * t)
                q = (ex * ex + ey * ey) / (r * r)
                if q > 1.0:
                    continue
                w = math.sqrt(1.0 - q)
                self._put(row + x, m, (ex / r) * LX + (ey / r) * LY + w * LZ + bias, w * r, p, join)
        return p

    def chain(self, pts, m, join=False, bias=0.0, line=True):
        """A smooth tube through (x, y, radius) points."""
        p = self._part(join, line)
        if len(pts) == 1:
            x, y, r = pts[0]
            self.ell(x, y, r, r, m, join=True, bias=bias)
        for a, b in zip(pts, pts[1:]):
            self.cap(a[0], a[1], b[0], b[1], a[2], b[2], m, join=True, bias=bias)
        return p

    def poly(self, pts, m, join=False, bias=0.0, line=True, tilt=(0.0, 0.0), cone=False, bevel=True, h=0.6):
        p = self._part(join, line)
        pix = _poly_pixels(pts, self.floor)
        if not pix:
            return p
        S = set(pix)
        nx, ny = tilt
        nn = math.sqrt(nx * nx + ny * ny + 1)
        d0 = (nx * LX + ny * LY + LZ) / nn + bias
        cx = sum(q[0] for q in pix) / len(pix) + 0.5
        for (x, y) in pix:
            d = d0
            if cone:
                d += 0.26 if x + 0.5 < cx else -0.30
            if bevel:
                r_, l_, d_, u_ = (x + 1, y) in S, (x - 1, y) in S, (x, y + 1) in S, (x, y - 1) in S
                if (not r_ and l_) or (not d_ and u_):
                    d -= 0.42
                elif (not l_ and r_) or (not u_ and d_):
                    d += 0.24
            self._put(y * W + x, m, d, h, p, join)
        return p

    def box(self, x, y, w, h, m, r=1.5, join=False, bias=0.0, line=True, e=2.4):
        p = self._part(join, line)
        x0, y0, x1, y1 = self._bbox(x, y, x + w, y + h)
        for yy in range(y0, y1 + 1):
            py = yy + 0.5
            for xx in range(x0, x1 + 1):
                px = xx + 0.5
                if not (x <= px <= x + w and y <= py <= y + h):
                    continue
                dl, dr, dt, db = px - x, x + w - px, py - y, y + h - py
                if r > 0 and min(dl, dr) < r and min(dt, db) < r:
                    ox = r - min(dl, dr)
                    oy = r - min(dt, db)
                    if ox * ox + oy * oy > r * r:
                        continue
                nx = -max(0.0, 1 - dl / e) + max(0.0, 1 - dr / e)
                ny = -max(0.0, 1 - dt / e) + max(0.0, 1 - db / e)
                nn = math.sqrt(nx * nx + ny * ny + 1)
                self._put(yy * W + xx, m, (nx * LX + ny * LY + LZ) / nn + bias, 1.0, p, join)
        return p

    # -- decals: recolour or retone pixels that already exist ----------------
    def _decal(self, cells, m, parts, tone):
        for i in cells:
            if self.mat[i] < 0:
                continue
            if parts is not None and self.pid[i] not in parts:
                continue
            if m is not None:
                self.mat[i] = m
            if tone:
                self.lt[i] += tone

    def dell(self, cx, cy, rx, ry, m, parts=None, rot=0.0, tone=None):
        rx, ry = max(rx, 0.5), max(ry, 0.5)
        ca, sa = math.cos(rot), math.sin(rot)
        R = max(rx, ry) + 1
        x0, y0, x1, y1 = self._bbox(cx - R, cy - R, cx + R, cy + R)
        cells = []
        for y in range(y0, y1 + 1):
            py = y + 0.5 - cy
            for x in range(x0, x1 + 1):
                px = x + 0.5 - cx
                u = (px * ca + py * sa) / rx
                v = (py * ca - px * sa) / ry
                if u * u + v * v <= 1.0:
                    cells.append(y * W + x)
        self._decal(cells, m, parts, tone)

    def dpoly(self, pts, m, parts=None, tone=None):
        self._decal([y * W + x for (x, y) in _poly_pixels(pts, self.floor)], m, parts, tone)

    def dcap(self, x1, y1, x2, y2, r, m, parts=None, tone=None):
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        x0, y0, xb, yb = self._bbox(min(x1, x2) - r - 1, min(y1, y2) - r - 1, max(x1, x2) + r + 1,
                                    max(y1, y2) + r + 1)
        cells = []
        for y in range(y0, yb + 1):
            for x in range(x0, xb + 1):
                px, py = x + 0.5, y + 0.5
                t = ((px - x1) * dx + (py - y1) * dy) / l2 if l2 > 1e-9 else 0.0
                t = 0.0 if t < 0 else (1.0 if t > 1 else t)
                ex, ey = px - (x1 + dx * t), py - (y1 + dy * t)
                if ex * ex + ey * ey <= r * r:
                    cells.append(y * W + x)
        self._decal(cells, m, parts, tone)

    # -- direct pixels -----------------------------------------------------
    def dot(self, x, y, col):
        x, y = int(x), int(y)
        if 0 <= x < W and 0 <= y < W:
            self.over[y * W + x] = col

    def undot(self, x, y):
        self.over.pop(int(y) * W + int(x), None)

    def color_at(self, x, y):
        """Colour a cell would get from shading alone (for blending face details)."""
        x, y = int(x), int(y)
        if not (0 <= x < W and 0 <= y < W):
            return None
        i = y * W + x
        m = self.mat[i]
        if m < 0:
            return None
        d = self.lt[i]
        b0, b1, b2, b3 = BANDS
        k = 0 if d < b0 else 1 if d < b1 else 2 if d < b2 else 3 if d < b3 else 4
        return self.ramps[m][k]

    # -- final image -------------------------------------------------------
    def render(self):
        n = W * W
        mat, lt, pid = self.mat, self.lt, self.pid
        b0, b1, b2, b3 = BANDS
        idx = [0] * n
        for i in range(n):
            if mat[i] >= 0:
                d = lt[i]
                idx[i] = 0 if d < b0 else 1 if d < b1 else 2 if d < b2 else 3 if d < b3 else 4
        # tidy stray single pixels inside a part (keeps shading clusters clean)
        for y in range(1, W - 1):
            for x in range(1, W - 1):
                i = y * W + x
                m = mat[i]
                if m < 0:
                    continue
                p = pid[i]
                nb = (i - 1, i + 1, i - W, i + W)
                if all(pid[j] == p and mat[j] == m for j in nb):
                    ks = [idx[j] for j in nb]
                    if idx[i] not in ks:
                        idx[i] = max(set(ks), key=ks.count)
        col = [None] * n
        for i in range(n):
            if mat[i] >= 0:
                col[i] = self.ramps[mat[i]][idx[i]]
        # contour where a part sits in front of another
        line = list(col)
        for i in range(n):
            m = mat[i]
            if m < 0:
                continue
            p = pid[i]
            x = i % W
            for j in (i - 1 if x > 0 else -1, i + 1 if x < W - 1 else -1, i - W, i + W):
                if 0 <= j < n and mat[j] >= 0 and pid[j] > p and pid[j] not in self.noline:
                    r = self.ramps[m]
                    line[i] = r[0] if self.glow[m] else _mix(r[0], OUTLINE, 0.35)
                    break
        col = line
        for i, c in self.over.items():
            col[i] = c
        # coloured outline around the whole sprite
        out = list(col)
        for i in range(n):
            if col[i] is not None:
                continue
            x, y = i % W, i // W
            lit = dark = None
            if x < W - 1 and col[i + 1] is not None:
                lit = i + 1
            if y < W - 1 and col[i + W] is not None:
                lit = lit if lit is not None else i + W
            if x > 0 and col[i - 1] is not None:
                dark = i - 1
            if y > 0 and col[i - W] is not None:
                dark = dark if dark is not None else i - W
            j = dark if dark is not None else lit
            if j is None:
                continue
            m = mat[j]
            base = self.ramps[m][0] if m >= 0 else OUTLINE
            if m >= 0 and self.glow[m]:
                out[i] = _mix(base, OUTLINE, 0.35 if dark is None else 0.55)
            else:
                out[i] = _mix(base, OUTLINE, 0.52 if dark is None else 0.74)
        surf = pygame.Surface((W, W), pygame.SRCALPHA)
        for i, c in enumerate(out):
            if c is not None:
                surf.set_at((i % W, i // W), c)
        return surf


# ---------------------------------------------------------------------------
# local coordinates: x right, y down, origin on the ground under the creature,
# everything scaled by the species size
class Painter:
    def __init__(self, sp, s):
        self.sp = sp
        self.s = s

    def x(self, v):
        return GX + v * self.s

    def y(self, v):
        return GY + v * self.s

    def r(self, v):
        return v * self.s

    def E(self, cx, cy, rx, ry, m, **kw):
        return self.sp.ell(self.x(cx), self.y(cy), self.r(rx), self.r(ry), m, **kw)

    def C(self, x1, y1, x2, y2, r1, r2, m, **kw):
        return self.sp.cap(self.x(x1), self.y(y1), self.x(x2), self.y(y2), self.r(r1), self.r(r2), m, **kw)

    def T(self, pts, m, **kw):
        return self.sp.chain([(self.x(a), self.y(b), self.r(c)) for a, b, c in pts], m, **kw)

    def G(self, pts, m, **kw):
        return self.sp.poly([(self.x(a), self.y(b)) for a, b in pts], m, **kw)

    def B(self, x, y, w, h, m, **kw):
        return self.sp.box(self.x(x), self.y(y), self.r(w), self.r(h), m, **kw)

    def DE(self, cx, cy, rx, ry, m, parts=None, **kw):
        self.sp.dell(self.x(cx), self.y(cy), self.r(rx), self.r(ry), m, parts, **kw)

    def DG(self, pts, m, parts=None, **kw):
        self.sp.dpoly([(self.x(a), self.y(b)) for a, b in pts], m, parts, **kw)

    def DC(self, x1, y1, x2, y2, r, m, parts=None, **kw):
        self.sp.dcap(self.x(x1), self.y(y1), self.x(x2), self.y(y2), self.r(r), m, parts, **kw)


def _spline(pts, steps=6):
    """Catmull-Rom through (x, y, r) points."""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(steps):
            t = k / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(3)))
    out.append(pts[-1])
    return out


def _rot(x, y, a):
    ca, sa = math.cos(a), math.sin(a)
    return x * ca - y * sa, x * sa + y * ca


# ---------------------------------------------------------------------------
# faces: small hand-made templates (K dark, W shine, I iris, i dark iris,
# S white of the eye, G glow core)
EYES = {
    "round": {
        2: ["WK", "KK"],
        3: ["WK", "KK", "KI"],
        4: ["KWK", "KKK", "KKK", "KII"],
        5: [".KK.", "KWKK", "KKKK", "KKIK", ".KI."],
        6: [".KK.", "KWWK", "KWKK", "KKKK", "KKIK", ".KI."],
        7: [".KKK.", "KWWKK", "KWWKK", "KKKKK", "KKKIK", "KKIIK", ".KKK."],
    },
    "glow": {
        2: ["GI", "II"],
        3: ["GI", "GI", "II"],
        4: [".I.", "IGI", "IGI", ".I."],
        5: [".II.", "IGGI", "IGGI", "IIGI", ".II."],
        6: [".II.", "IGGI", "IGGI", "IGGI", "IIII", ".II."],
        7: [".III.", "IGGGI", "IGGGI", "IGGGI", "IIGGI", "IIIII", ".III."],
    },
    "bug": {
        2: ["WK", "KI"],
        3: [".KK", "WiK", "KKi"],
        4: [".KK.", "WiKK", "KKiK", ".KK."],
        5: [".KKK.", "KWiKK", "KiKiK", "KKiKK", ".KKK."],
        6: [".KKK.", "KWiKK", "KiKiK", "KKiKK", "KiKiK", ".KKK."],
        7: [".KKK.", "KWiKK", "KiKiK", "KKiKK", "KiKiK", "KKiKK", ".KKK."],
    },
    "sclera": {
        2: ["SK", "KK"],
        3: ["SS", "SK", "SK"],
        4: [".KK.", "KSWK", "KSKK", ".KK."],
        5: [".KKK.", "KSWKK", "KSKKK", "KSSSK", ".KKK."],
        6: [".KKK.", "KSSWK", "KSSKK", "KSSKK", "KSSSK", ".KKK."],
        7: [".KKKK.", "KSSWKK", "KSSKKK", "KSSKKK", "KSSSSK", "KSSSSK", ".KKKK."],
    },
    "dot": {
        2: ["K", "K"],
        3: ["K", "K", "K"],
        4: ["KK", "KK"],
        5: ["KK", "KK", "KK"],
        6: ["WK", "KK", "KK"],
        7: [".K.", "KWK", "KKK", ".K."],
    },
}
HAPPY = {2: [".K.", "K.K"], 3: [".KK.", "K..K"], 4: [".KK.", "K..K"], 5: [".KKK.", "K...K"]}
MOUTHS = {
    "smile": ["L.L", ".L."],
    "wide": ["L...L", ".LLL."],
    "cat": ["L.L.L", ".L.L."],
    "open": ["LLLL", "LMTL", ".LL."],
    "openS": ["LL", "TL"],
    "fang": ["LLL", "F.."],
    "fangs": ["LLLL", "F..F"],
    "grin": ["LLLLL", ".F.F."],
    "o": [".L.", "LML", ".L."],
    "flat": ["LLL"],
    "frown": [".L.", "L.L"],
    "tiny": ["L"],
    "smirk": ["..L", "LL."],
}


def _stamp(sp, tpl, x0, y0, pal, mirror=False):
    for r, row in enumerate(tpl):
        if mirror:
            row = row[::-1]
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            col = pal.get(ch)
            if col is not None:
                sp.dot(x0 + c, y0 + r, col)


def _face(sp, P, L, M, A):
    if A.get("no_face"):
        return
    hx, hy, hr = A["head"]
    X, Y, R = P.x(hx), P.y(hy), P.r(hr)
    turn = A.get("turn", 0.3)
    cute = A["cute"]
    style = L.get("eyes") or A.get("eyes") or "round"
    es = L.get("es", 1.0) * A.get("es", 1.0)
    eye = tuple(L.get("eye") or (64, 54, 100))
    head_mat = A.get("head_mat", M["c1"])
    lid = _mix(sp.ramps[head_mat][0], OUTLINE, 0.45)
    pal = {"K": (22, 16, 34), "W": (255, 255, 255), "I": eye, "i": shade(eye, 0.6), "S": (246, 246, 252),
           "G": _mix(eye, (255, 255, 255), 0.75)}
    if style == "glow":
        pal["I"] = eye
        pal["K"] = shade(eye, 0.55)
    if A.get("eyes_at"):
        centers = [(P.x(x), P.y(y)) for x, y in A["eyes_at"]]
    else:
        fcx = X - R * 0.40 * turn
        ey = Y - R * 0.04 + A.get("eye_dy", 0.0) * R
        gap = R * (0.40 - 0.08 * turn) * A.get("eye_gap", 1.0) * L.get("gap", 1.0)
        if A.get("eyes_n", 2) == 2:
            centers = [(fcx - gap, ey), (fcx + gap, ey)]
        else:
            centers = [(X - R * 0.45, ey)]
    h = int(round(R * (0.40 + 0.16 * cute) * es))
    h = max(2, min(7, h))
    if A.get("eye_h"):
        h = A["eye_h"]
    boxes = []
    for k, (cx, cy) in enumerate(centers):
        if style in ("happy", "closed"):
            tpl = HAPPY[min(5, max(2, h))] if style == "happy" else ["KKK" if h >= 4 else "KK"]
        else:
            tpl = EYES.get(style, EYES["round"]).get(h) or EYES["round"][h]
            if style in ("fierce", "calm", "sleepy"):
                tpl = EYES["round"][h]
        w = len(tpl[0])
        x0 = int(round(cx - w / 2.0))
        y0 = int(round(cy - len(tpl) / 2.0))
        _stamp(sp, tpl, x0, y0, pal)
        boxes.append((x0, y0, w, len(tpl), k))
    # lids: fierce eyes slant down toward the middle, calm eyes are half closed
    if style in ("fierce", "calm", "sleepy"):
        for (x0, y0, w, hh, k) in boxes:
            inner_right = (k == 0) if len(boxes) == 2 else True
            for c in range(-1, w + 1):
                if style == "fierce":
                    f = (c + 1) / (w + 1)
                    if not inner_right:
                        f = 1 - f
                    cut = int(round(f * max(1, hh // 2)))
                elif style == "calm":
                    cut = max(1, hh // 3)
                else:
                    cut = max(1, hh // 2)
                for r in range(0, cut):
                    sp.undot(x0 + c, y0 + r)
                if 0 <= c < w or style == "fierce":
                    sp.dot(x0 + c, y0 + cut - 1, lid)
    # cheeks
    if cute > 0.35 and L.get("blush", A.get("blush", True)) and style not in ("glow", "bug"):
        pink = (255, 136, 160)
        for (x0, y0, w, hh, k) in boxes:
            bx = x0 - 2 if k == 0 else x0 + w
            by = y0 + hh
            for dx in (0, 1):
                base = sp.color_at(bx + dx, by)
                if base is not None:
                    sp.dot(bx + dx, by, _mix(base, pink, 0.6))
    # mouth
    mstyle = L.get("mouth", A.get("mouth", "smile"))
    if mstyle and mstyle != "none" and mstyle in MOUTHS:
        tpl = MOUTHS[mstyle]
        if A.get("mouth_at"):
            mx, my = P.x(A["mouth_at"][0]), P.y(A["mouth_at"][1])
        else:
            fcx = X - R * 0.40 * turn
            mx, my = fcx, Y + R * (0.40 + 0.08 * cute) + A.get("mouth_dy", 0.0) * R
        w = len(tpl[0])
        mline = _mix(sp.ramps[head_mat][0], OUTLINE, 0.55)
        _stamp(sp, tpl, int(round(mx - w / 2.0)), int(round(my)), {"L": mline, "T": (236, 108, 130),
                                                                    "M": (92, 30, 52), "F": (252, 252, 246)})
    if A.get("nose"):
        nx, ny = A["nose"]
        sp.dot(P.x(nx), P.y(ny), (34, 24, 44))
        if A.get("nose_w", 1) > 1:
            sp.dot(P.x(nx) + 1, P.y(ny), (34, 24, 44))


# ---------------------------------------------------------------------------
# flames, leaves, stars and other reusable shapes (local coordinates)
def _flame(P, M, x, y, sz, lean=0.35, parts=None):
    """A three-layer flame standing on (x, y)."""
    pid = None
    for k, f in enumerate((1.0, 0.66, 0.36)):
        r = sz * f * 0.62
        cy = y - sz * (1 - f) * 0.30
        pts = []
        for i in range(11):
            a = math.pi * i / 10.0
            pts.append((x + math.cos(a) * r, cy - r * 0.2 + math.sin(a) * r * 0.85))
        pts += [(x - r * 1.05, cy - r * 0.9), (x - r * 0.45, cy - r * 1.3), (x - r * 0.35 + lean * sz * 0.15, cy - r * 2.0),
                (x + lean * sz * 0.4, cy - r * 3.0), (x + r * 0.55, cy - r * 1.5), (x + r * 1.0, cy - r * 0.8)]
        if k == 0:
            pid = P.G(pts, M["fire"][0], bevel=False, bias=0.0)
        else:
            P.DG(pts, M["fire"][k], parts={pid})
    return pid


def _leaf(P, m, x, y, length, ang, width=0.42, **kw):
    """A leaf from (x, y) pointing along angle ang (radians, screen space)."""
    pts = []
    for i in range(9):
        t = i / 8.0
        wv = math.sin(t * math.pi) * length * width * (1.1 - 0.3 * t)
        pts.append((t * length, -wv))
    for i in range(8, -1, -1):
        t = i / 8.0
        wv = math.sin(t * math.pi) * length * width * 0.8 * (1.1 - 0.3 * t)
        pts.append((t * length, wv))
    pts = [(x + px * math.cos(ang) - py * math.sin(ang), y + px * math.sin(ang) + py * math.cos(ang))
           for px, py in pts]
    return P.G(pts, m, **kw)


def _spike(P, m, x, y, length, ang, width=0.5, **kw):
    bx, by = math.cos(ang + math.pi / 2) * length * width * 0.5, math.sin(ang + math.pi / 2) * length * width * 0.5
    tip = (x + math.cos(ang) * length, y + math.sin(ang) * length)
    kw.setdefault("cone", True)
    return P.G([(x - bx, y - by), tip, (x + bx, y + by)], m, **kw)


def _star(sp, x, y, col, big=False):
    """Little sparkle drawn straight into the pixels."""
    pts = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]
    if big:
        pts += [(2, 0), (-2, 0), (0, 2), (0, -2)]
    for dx, dy in pts:
        sp.dot(x + dx, y + dy, col if (dx, dy) != (0, 0) else (255, 255, 255))


# ---------------------------------------------------------------------------
# features grouped by when they are drawn
def _tail(P, L, M, A):
    t = L.get("tail")
    if not t:
        return
    tx, ty = A["tail"]
    s = A.get("ts", 1.0) * L.get("tsz", 1.0)
    m = M[L.get("tc", "c1")]
    tip = M["c2"] if "tips" in A["pat"] else m
    fb = A.get("tail_bias", 0.0)
    if t == "thin":
        pid = P.T([(tx, ty, 1.8 * s), (tx + 5 * s, ty - 2 * s, 1.5 * s), (tx + 9 * s, ty - 6 * s, 1.3 * s),
                   (tx + 10 * s, ty - 11 * s, 1.4 * s)], m, bias=fb)
        if tip is not m:
            P.DE(tx + 10 * s, ty - 11 * s, 2.2 * s, 2.6 * s, tip, {pid})
    elif t == "long":
        pts = [(tx, ty, 2.0 * s), (tx + 6 * s, ty + 1 * s, 1.7 * s), (tx + 11 * s, ty - 3 * s, 1.5 * s),
               (tx + 12 * s, ty - 10 * s, 1.4 * s), (tx + 9 * s, ty - 14 * s, 1.5 * s)]
        pid = P.T(_spline(pts, 3), m, bias=fb)
        if tip is not m:
            P.DE(tx + 9.5 * s, ty - 13.5 * s, 2.4 * s, 2.4 * s, tip, {pid})
    elif t == "fluffy":
        pid = P.E(tx + 4 * s, ty - 5 * s, 4.6 * s, 7.0 * s, m, rot=0.55, bias=fb)
        P.E(tx + 8 * s, ty - 11 * s, 4.0 * s, 4.6 * s, m, rot=0.3, join=True, bias=fb)
        if tip is not m:
            P.DE(tx + 8.5 * s, ty - 12.5 * s, 3.6 * s, 3.4 * s, tip, {pid})
    elif t == "curl":
        pts = [(tx, ty, 3.2 * s), (tx + 5 * s, ty - 3 * s, 4.2 * s), (tx + 8 * s, ty - 10 * s, 4.8 * s),
               (tx + 5 * s, ty - 17 * s, 4.6 * s), (tx - 1 * s, ty - 18 * s, 3.6 * s), (tx - 2 * s, ty - 14 * s, 2.6 * s)]
        pid = P.T(_spline(pts, 3), m, bias=fb)
        if tip is not m:
            P.DE(tx - 1 * s, ty - 16 * s, 3.4 * s, 3.4 * s, tip, {pid})
    elif t == "fans":
        for k, a in enumerate((-1.25, -0.75, -0.25)):
            ex, ey = tx + math.cos(a) * 9 * s, ty + math.sin(a) * 9 * s
            pid = P.C(tx, ty, ex, ey, 2.2 * s, 3.6 * s, m, bias=fb - 0.1 * (2 - k))
            P.E(ex, ey, 3.4 * s, 3.4 * s, m, join=True, bias=fb)
            if tip is not m:
                P.DE(ex + math.cos(a) * 1.5 * s, ey + math.sin(a) * 1.5 * s, 2.8 * s, 2.8 * s, tip, {pid})
    elif t == "flame":
        P.T([(tx, ty, 1.8 * s), (tx + 4 * s, ty - 3 * s, 1.6 * s)], m, bias=fb)
        _flame(P, M, tx + 6 * s, ty - 3 * s, 8.5 * s)
    elif t == "bolt":
        pts = [(tx - 1, ty + 1), (tx + 4 * s, ty - 4 * s), (tx + 2 * s, ty - 5 * s), (tx + 8 * s, ty - 12 * s),
               (tx + 11 * s, ty - 9 * s), (tx + 7 * s, ty - 8 * s), (tx + 9 * s, ty - 4 * s), (tx + 2 * s, ty + 2 * s)]
        P.G(pts, M[L.get("tc", "c3")], tilt=(-0.2, -0.3))
    elif t == "leaf":
        P.T([(tx, ty, 1.5 * s), (tx + 4 * s, ty - 3 * s, 1.2 * s)], m, bias=fb)
        _leaf(P, M[L.get("tc2", "c2")], tx + 3.5 * s, ty - 2.5 * s, 11 * s, -0.9)
    elif t == "fin":
        P.T([(tx, ty, 2.6 * s), (tx + 5 * s, ty - 1 * s, 1.8 * s)], m, bias=fb)
        P.G([(tx + 4 * s, ty - 1 * s), (tx + 12 * s, ty - 8 * s), (tx + 10 * s, ty - 1 * s), (tx + 12 * s, ty + 5 * s)],
            M[L.get("fc", "c2")], tilt=(-0.1, -0.2))
    elif t == "club":
        pid = P.T([(tx, ty, 2.6 * s), (tx + 6 * s, ty - 1 * s, 2.0 * s), (tx + 10 * s, ty - 4 * s, 1.8 * s)], m, bias=fb)
        P.E(tx + 12 * s, ty - 6 * s, 3.8 * s, 3.4 * s, M[L.get("tc2", "c3")])
    elif t == "feather":
        c = M[L.get("tc", "c1")]
        for k, a in enumerate((-0.55, -0.15, 0.2)):
            ex, ey = tx + math.cos(a) * 11 * s, ty + math.sin(a) * 11 * s
            P.G([(tx, ty - 1.5 * s), (ex, ey - 2 * s), (ex + 1.5 * s, ey + 0.5 * s), (tx, ty + 1.5 * s)],
                M["c2"] if k == 1 else c, bias=fb - 0.12 * k)
    elif t == "stinger":
        pts = [(tx, ty, 2.6 * s), (tx + 6 * s, ty - 4 * s, 2.4 * s), (tx + 7 * s, ty - 12 * s, 2.2 * s),
               (tx + 2 * s, ty - 18 * s, 2.0 * s), (tx - 3 * s, ty - 18 * s, 1.8 * s)]
        P.T(_spline(pts, 3), m, bias=fb)
        _spike(P, M[L.get("tc2", "c3")], tx - 3.5 * s, ty - 18 * s, 6 * s, 2.3, width=0.7)
    elif t == "crystal":
        P.T([(tx, ty, 1.8 * s), (tx + 5 * s, ty - 3 * s, 1.5 * s)], m, bias=fb)
        _spike(P, M["c3"], tx + 4 * s, ty - 3 * s, 10 * s, -0.95, width=0.7)
    elif t == "nub":
        P.E(tx + 1 * s, ty - 1 * s, 2.6 * s, 2.4 * s, tip, bias=fb)
    elif t == "spade":
        pid = P.T(_spline([(tx, ty, 3.0 * s), (tx + 8 * s, ty + 2 * s, 2.2 * s), (tx + 15 * s, ty - 2 * s, 1.6 * s),
                           (tx + 18 * s, ty - 8 * s, 1.3 * s)], 3), m, bias=fb)
        P.G([(tx + 18 * s, ty - 5 * s), (tx + 15 * s, ty - 10 * s), (tx + 19 * s, ty - 15 * s),
             (tx + 22 * s, ty - 9 * s)], M[L.get("tc2", "c3")], tilt=(-0.2, -0.2))
    elif t == "wisp":
        pts = [(tx, ty, 4.0 * s), (tx + 5 * s, ty + 3 * s, 3.0 * s), (tx + 9 * s, ty + 1 * s, 2.0 * s),
               (tx + 10 * s, ty - 3 * s, 1.0 * s)]
        P.T(_spline(pts, 3), m, bias=fb + 0.1)
    elif t == "ribbon":
        pts = [(tx, ty, 1.4 * s), (tx + 6 * s, ty + 2 * s, 1.3 * s), (tx + 11 * s, ty - 2 * s, 1.1 * s),
               (tx + 15 * s, ty + 1 * s, 1.0 * s), (tx + 19 * s, ty - 3 * s, 0.9 * s)]
        P.T(_spline(pts, 3), M[L.get("tc", "c2")], bias=fb)


def _ears(P, L, M, A, front=False):
    e = L.get("ears")
    if not e:
        return
    hx, hy, hr = A["head"]
    turn = A.get("turn", 0.3)
    s = L.get("esz", 1.0)
    m = M[L.get("hc", "c1")]
    inner = M[L.get("ic", "pink" if e in ("pointy", "round", "long", "bat") else "c2")]
    tipm = M["c2"] if "tips" in A["pat"] else None
    if e == "floppy":
        if not front:
            return
        for k, side in enumerate((-1, 1)):
            x = hx + side * hr * 0.88 - turn * hr * 0.25
            P.E(x, hy + hr * 0.12, hr * 0.30 * s, hr * 0.62 * s, m, rot=-0.35 * side, bias=FAR if side > 0 else 0.0)
        return
    if front:
        return
    for k, ang in enumerate((-2.25, -0.95)):
        bias = FAR * 0.6 if k == 0 and turn > 0.25 else 0.0
        ex = hx + math.cos(ang) * hr * 0.80 + turn * hr * 0.14
        ey = hy + math.sin(ang) * hr * 0.80
        out = ang + (0.35 if k == 1 else -0.35)
        if e == "pointy":
            L_ = hr * 0.95 * s
            tip = (ex + math.cos(out + (0.25 if k == 0 else -0.25)) * L_, ey + math.sin(out) * L_ - hr * 0.2)
            bx, by = math.cos(ang + math.pi / 2) * hr * 0.40 * s, math.sin(ang + math.pi / 2) * hr * 0.40 * s
            pid = P.G([(ex - bx, ey - by), tip, (ex + bx, ey + by)], m, bias=bias)
            ix, iy = ex + (tip[0] - ex) * 0.12, ey + (tip[1] - ey) * 0.12
            P.DG([(ix - bx * 0.45, iy - by * 0.45), (ex + (tip[0] - ex) * 0.72, ey + (tip[1] - ey) * 0.72),
                  (ix + bx * 0.45, iy + by * 0.45)], inner, {pid})
            if tipm is not None:
                P.DE(tip[0], tip[1], hr * 0.32, hr * 0.32, tipm, {pid})
        elif e == "round":
            pid = P.E(ex + math.cos(ang) * hr * 0.15, ey + math.sin(ang) * hr * 0.15, hr * 0.40 * s, hr * 0.40 * s, m,
                      bias=bias)
            P.DE(ex + math.cos(ang) * hr * 0.18, ey + math.sin(ang) * hr * 0.18, hr * 0.22 * s, hr * 0.22 * s, inner,
                 {pid})
        elif e == "long":
            a = -math.pi / 2 + (0.28 if k == 1 else -0.22)
            L_ = hr * 1.55 * s
            x2, y2 = ex + math.cos(a) * L_, ey + math.sin(a) * L_
            pid = P.C(ex, ey, x2, y2, hr * 0.26 * s, hr * 0.24 * s, m, bias=bias)
            P.E(x2, y2, hr * 0.25 * s, hr * 0.30 * s, m, join=True, bias=bias)
            P.DC(ex + math.cos(a) * hr * 0.3, ey + math.sin(a) * hr * 0.3, x2, y2, hr * 0.11 * s, inner, {pid})
            if tipm is not None:
                P.DE(x2, y2, hr * 0.3, hr * 0.34, tipm, {pid})
        elif e in ("fin", "frill"):
            a = ang + (0.6 if k == 1 else -0.6)
            if e == "fin":
                L_ = hr * 0.95 * s
                tip = (ex + math.cos(a) * L_, ey + math.sin(a) * L_)
                P.G([(ex, ey - hr * 0.25), tip, (ex + math.cos(a) * L_ * 0.55, ey + math.sin(a) * L_ * 0.55 + hr * 0.3),
                     (ex, ey + hr * 0.3)], M[L.get("fc", "c2")], bias=bias, tilt=(0.0, -0.3))
            else:
                for j, da in enumerate((-0.5, 0.0, 0.5)):
                    aa = a + da * 0.8
                    x2, y2 = ex + math.cos(aa) * hr * 0.85 * s, ey + math.sin(aa) * hr * 0.85 * s
                    P.C(ex, ey, x2, y2, hr * 0.12, hr * 0.2, M[L.get("fc", "c3")], bias=bias)
        elif e == "tuft":
            L_ = hr * 0.75 * s
            a = out - (0.15 if k == 1 else -0.15)
            tip = (ex + math.cos(a) * L_, ey + math.sin(a) * L_ - hr * 0.15)
            bx, by = math.cos(ang + math.pi / 2) * hr * 0.28, math.sin(ang + math.pi / 2) * hr * 0.28
            P.G([(ex - bx, ey - by), tip, (ex + bx, ey + by)], m, bias=bias, cone=True)
        elif e == "bat":
            L_ = hr * 1.3 * s
            tip = (ex + math.cos(out) * L_, ey + math.sin(out) * L_ - hr * 0.3)
            bx, by = math.cos(ang + math.pi / 2) * hr * 0.5, math.sin(ang + math.pi / 2) * hr * 0.5
            pid = P.G([(ex - bx, ey - by), tip, (ex + bx, ey + by)], m, bias=bias)
            ix, iy = ex + (tip[0] - ex) * 0.15, ey + (tip[1] - ey) * 0.15
            P.DG([(ix - bx * 0.5, iy - by * 0.5), (ex + (tip[0] - ex) * 0.75, ey + (tip[1] - ey) * 0.75),
                  (ix + bx * 0.5, iy + by * 0.5)], inner, {pid})
        elif e == "leaf":
            _leaf(P, M[L.get("ic", "c2")], ex, ey, hr * 1.2 * s, out - 0.2 * (1 if k == 1 else -1), bias=bias)
        elif e == "horn":       # little nubs, e.g. for dragons
            _spike(P, M["ivory"], ex, ey, hr * 0.7 * s, out, width=0.6, bias=bias)


def _horns(P, L, M, A, front=False):
    h = L.get("horns")
    if not h:
        return
    hx, hy, hr = A["head"]
    turn = A.get("turn", 0.3)
    s = L.get("hsz", 1.0)
    m = M[L.get("horn_c", "ivory")]
    if h == "unicorn":
        if front:
            fx = hx - hr * 0.35 * turn
            _spike(P, m, fx, hy - hr * 0.72, hr * 1.25 * s, -math.pi / 2 - 0.35, width=0.38)
        return
    if front:
        return
    for k, ang in enumerate((-2.05, -1.1)):
        bias = FAR * 0.6 if k == 0 and turn > 0.25 else 0.0
        ex = hx + math.cos(ang) * hr * 0.78 + turn * hr * 0.1
        ey = hy + math.sin(ang) * hr * 0.78
        side = -1 if k == 0 else 1
        if h == "small":
            _spike(P, m, ex, ey, hr * 0.62 * s, ang + 0.2 * side, width=0.62, bias=bias)
        elif h == "spike":
            _spike(P, m, ex, ey, hr * 1.1 * s, ang + 0.45 * side, width=0.45, bias=bias)
        elif h == "back":
            _spike(P, m, ex + hr * 0.2, ey, hr * 1.25 * s, -0.55 - 0.25 * k, width=0.4, bias=bias)
        elif h == "curl":
            pts = []
            for j in range(9):
                a = ang + side * j * 0.42
                rr = hr * (0.42 - 0.03 * j) * s
                cx_ = ex + side * hr * 0.25 + math.cos(a + side * 0.9) * hr * 0.42 * s
                cy_ = ey + hr * 0.25 + math.sin(a + side * 0.9) * hr * 0.42 * s
                pts.append((cx_, cy_, max(0.8, rr * 0.75)))
            P.T(pts, m, bias=bias)
        elif h == "ox":
            pts = [(ex, ey, hr * 0.26 * s), (ex + side * hr * 0.6 * s, ey - hr * 0.15 * s, hr * 0.2 * s),
                   (ex + side * hr * 0.85 * s, ey - hr * 0.75 * s, hr * 0.1 * s)]
            P.T(_spline(pts, 3), m, bias=bias)
        elif h == "antler":
            base = (ex, ey)
            top = (ex + side * hr * 0.45 * s, ey - hr * 1.45 * s)
            P.T([(base[0], base[1], hr * 0.14), (ex + side * hr * 0.2 * s, ey - hr * 0.7 * s, hr * 0.13),
                 (top[0], top[1], hr * 0.1)], m, bias=bias)
            for t, d in ((0.45, 1.0), (0.8, -0.6)):
                px_ = ex + side * hr * 0.25 * s * t * 2
                py_ = ey - hr * 1.45 * s * t
                P.C(px_, py_, px_ + side * hr * 0.55 * s * d, py_ - hr * 0.42 * s, hr * 0.1, hr * 0.08, m,
                    join=True, bias=bias)
            if L.get("antler_leaves"):
                _leaf(P, M["c2"], top[0], top[1], hr * 0.8, -math.pi / 2 + side * 0.6, bias=bias)
        elif h == "crystal":
            _spike(P, M["c3"], ex, ey, hr * 1.0 * s, ang + 0.15 * side, width=0.55, bias=bias, tilt=(-0.3, -0.3))
        elif h == "bolt":
            a = ang + 0.2 * side
            x1, y1 = ex + math.cos(a) * hr * 0.5 * s, ey + math.sin(a) * hr * 0.5 * s
            x2, y2 = x1 + side * hr * 0.35, y1 + hr * 0.05
            x3, y3 = x2 + math.cos(a) * hr * 0.6 * s, y2 + math.sin(a) * hr * 0.6 * s
            P.G([(ex - 1, ey), (x1, y1 - 1), (x2, y2 - 1), (x3, y3), (x2 - side * 1.2, y2 + 1.5), (x1 - side, y1 + 1.5),
                 (ex + 1.4, ey + 1)], M[L.get("horn_c", "c3")], bias=bias)


def _back(P, L, M, A):
    """Features behind the body: spikes, wings, flames, crystals, trees..."""
    x = L.get("x", ())
    pts = A.get("back", [])
    if "spikes" in x or "plates" in x:
        m = M[L.get("sc", "c2" if "plates" in x else "ivory")]
        for k, (bx, by) in enumerate(pts):
            ln = (5.5 if "plates" in x else 4.5) * A.get("bs", 1.0) * (1.0 if k != len(pts) - 1 else 0.85)
            _spike(P, m, bx, by + 1, ln, -math.pi / 2 + 0.35, width=0.95 if "plates" in x else 0.75,
                   bias=-0.05 * k)
    if "crystals" in x:
        for k, (bx, by) in enumerate(pts):
            ln = 7.0 * A.get("bs", 1.0) * (1.0 - 0.12 * (k % 2))
            _spike(P, M["c3"], bx, by + 1.5, ln, -math.pi / 2 + 0.25 - 0.2 * (k % 2), width=0.6, tilt=(-0.4, -0.4),
                   cone=True)
    if "back_flames" in x:
        for k, (bx, by) in enumerate(pts):
            _flame(P, M, bx, by + 1.5, 6.5 * A.get("bs", 1.0))
    if "fin" in x:
        if len(pts) >= 2:
            (ax, ay), (bx, by) = pts[0], pts[-1]
            P.G([(ax, ay + 1), ((ax + bx) / 2 + 1, min(ay, by) - 7 * A.get("bs", 1.0)), (bx + 3, by + 1)],
                M[L.get("fc", "c2")], tilt=(-0.2, -0.2))
    if "sail" in x:
        if len(pts) >= 2:
            (ax, ay), (bx, by) = pts[0], pts[-1]
            P.G([(ax, ay + 1), (ax + 1, ay - 8), ((ax + bx) / 2, min(ay, by) - 11), (bx - 1, by - 8), (bx + 2, by + 1)],
                M[L.get("fc", "c3")], tilt=(-0.1, -0.3))
    if "tree" in x and pts:
        bx, by = pts[len(pts) // 2]
        P.C(bx, by + 2, bx + 1, by - 9, 2.0, 1.4, M["bark"])
        cm = M[L.get("crown_c", "leaf")]
        P.E(bx + 1, by - 13, 7.0, 6.0, cm, puff=0.85)
        P.E(bx - 4, by - 10, 4.0, 3.6, cm, join=True)
        P.E(bx + 6, by - 10, 4.0, 3.6, cm, join=True)
        P.E(bx + 1, by - 18, 4.2, 3.4, cm, join=True)
        if L.get("fruit"):
            for fx_, fy_ in ((-2, -14), (4, -12), (1, -18)):
                P.E(bx + fx_, by + fy_, 1.2, 1.2, M[L["fruit"]])
    if "volcano" in x and pts:
        bx, by = pts[len(pts) // 2]
        P.G([(bx - 9, by + 2), (bx - 3, by - 9), (bx + 4, by - 9), (bx + 10, by + 2)], M["c2"], tilt=(-0.2, -0.3))
        P.E(bx + 0.5, by - 9, 3.6, 1.4, M["fire"][1])
        _flame(P, M, bx + 0.5, by - 9, 5.0)
    if "coral" in x and pts:
        for k, (bx, by) in enumerate(pts[:3]):
            c = M["c3"]
            top = (bx + (k - 1) * 1.5, by - 7 - (k % 2) * 2)
            P.T([(bx, by + 1, 1.4), (top[0], top[1], 1.0)], c)
            P.C(bx + (k - 1) * 0.6, by - 3, bx + (k - 1) * 0.6 + 3, by - 6, 0.9, 0.8, c, join=True)
    if "shell_dome" in x:
        bx, by, rx, ry = A["body"]
        pid = P.E(bx + 1, by - ry * 0.45, rx * 0.95, ry * 1.1, M["c3"])
        P.DE(bx + 1, by - ry * 0.45, rx * 0.55, ry * 0.62, M["c2"], {pid})
    if "cloud" in x:
        bx, by, rx, ry = A["body"]
        for k, (cx_, cy_, r_) in enumerate(((bx + rx * 0.7, by - ry * 0.4, ry * 0.55), (bx + rx * 0.95, by + ry * 0.2, ry * 0.5),
                                            (bx - rx * 0.1, by - ry * 0.75, ry * 0.5))):
            P.E(cx_, cy_, r_, r_ * 0.9, M["cloud"], join=k > 0)
    _wings(P, L, M, A)


def _wings(P, L, M, A):
    x = L.get("x", ())
    wk = None
    for k in ("wings_bat", "wings_feather", "wings_insect", "wings_leaf", "wings_fairy", "wings_jet"):
        if k in x:
            wk = k
    if not wk:
        return
    wx, wy = A.get("wing", A.get("back", [(0, -20)])[0])
    s = A.get("ws", 1.0) * L.get("wsz", 1.0)
    m = M[L.get("wc", "c1")]
    mem = M[L.get("wm", "c2")]
    for k, side in enumerate((1, -1)):
        bias = FAR if side == 1 else 0.0
        if wk == "wings_bat":
            ox = (17 if side == 1 else -15) * s
            oy = 16 * s
            wr = (wx + ox * 0.38, wy - oy * 1.0)
            tips = [(wx + ox * 1.0, wy - oy * 0.72), (wx + ox * 0.92, wy - oy * 0.12), (wx + ox * 0.55, wy + oy * 0.22)]
            pts = [(wx, wy + 1), wr, tips[0], (wx + ox * 0.80, wy - oy * 0.42), tips[1], (wx + ox * 0.62, wy - oy * 0.05),
                   tips[2], (wx + ox * 0.30, wy + oy * 0.12), (wx + ox * 0.08, wy + oy * 0.25)]
            P.G(pts, mem, bias=bias, tilt=(0.0, -0.2))
            P.C(wx, wy, wr[0], wr[1], 1.1 * s, 0.9, m, bias=bias, line=False)
            for tp in tips:
                P.C(wr[0], wr[1], tp[0], tp[1], 0.75, 0.6, m, bias=bias, line=False)
            P.sp.dot(P.x(wr[0]) - (1 if side < 0 else 0), P.y(wr[1]) - 1, _mix(P.sp.ramps[m][2], OUTLINE, 0.5))
        elif wk == "wings_feather":
            ox = (16 if side == 1 else 16 * A.get("near_ox", -0.8)) * s
            oy = (17 if side == 1 else 19) * s
            wr = (wx + ox * 0.35, wy - oy * 0.95)
            tip = (wx + ox * 1.0, wy - oy * 0.80)
            pts = [(wx, wy + 1), wr, tip, (wx + ox * 0.97, wy - oy * 0.46), (wx + ox * 0.84, wy - oy * 0.50),
                   (wx + ox * 0.80, wy - oy * 0.18), (wx + ox * 0.66, wy - oy * 0.25), (wx + ox * 0.58, wy + oy * 0.05),
                   (wx + ox * 0.45, wy - oy * 0.04), (wx + ox * 0.32, wy + oy * 0.16), (wx + ox * 0.08, wy + oy * 0.14)]
            pid = P.G(pts, mem, bias=bias, tilt=(0.0, -0.25))
            P.DG([(wx, wy + 1), wr, (wx + ox * 0.78, wy - oy * 0.86), (wx + ox * 0.62, wy - oy * 0.52),
                  (wx + ox * 0.28, wy - oy * 0.22), (wx + ox * 0.06, wy + oy * 0.06)], m, {pid})
            for f in (0.84, 0.66, 0.45):
                P.DC(wx + ox * (f - 0.06), wy - oy * (0.5 if f > 0.8 else 0.25 if f > 0.6 else 0.05),
                     wx + ox * (f - 0.18), wy - oy * (0.62 if f > 0.8 else 0.42 if f > 0.6 else 0.25), 0.5, None,
                     {pid}, tone=-0.55)
        elif wk == "wings_insect":
            ox = 12 * s if side == 1 else -10 * s
            pid = P.E(wx + ox * 0.55, wy - 8 * s, 4.5 * s, 9 * s, M["glass"], rot=0.55 * side, bias=bias + 0.2,
                      puff=0.5)
            P.E(wx + ox * 0.75, wy - 2 * s, 3.5 * s, 6 * s, M["glass"], rot=1.0 * side, bias=bias + 0.1, puff=0.5)
            P.DC(wx + ox * 0.1, wy - 1 * s, wx + ox * 0.85, wy - 15 * s, 0.4, M[L.get("wm", "c2")], {pid})
        elif wk == "wings_leaf":
            _leaf(P, M[L.get("wc", "c2")], wx, wy, 15 * s, -math.pi / 2 - 0.55 * side - (0.1 if side == 1 else 0),
                  width=0.36, bias=bias)
        elif wk == "wings_fairy":
            ox = 9 * s if side == 1 else -8 * s
            P.E(wx + ox, wy - 6 * s, 4.5 * s, 6.5 * s, M["glass"], rot=0.6 * side, bias=bias + 0.15, puff=0.5)
            P.E(wx + ox * 0.8, wy + 1 * s, 3.2 * s, 4.0 * s, M["glass"], rot=1.2 * side, bias=bias + 0.1, puff=0.5)
        elif wk == "wings_jet":
            ox = 12 * s if side == 1 else -10 * s
            P.G([(wx, wy - 2 * s), (wx + ox, wy - 9 * s), (wx + ox * 1.05, wy - 6 * s), (wx + ox * 0.3, wy + 3 * s)],
                m, bias=bias, tilt=(0.0, -0.3))


def _prehead(P, L, M, A):
    x = L.get("x", ())
    hx, hy, hr = A["head"]
    if "mane" in x:
        m = M[L.get("mc", "c2")]
        for k, (a, r) in enumerate(((-2.4, 0.62), (-1.6, 0.7), (-0.75, 0.66), (0.1, 0.6), (0.9, 0.55), (2.2, 0.5))):
            P.E(hx + math.cos(a) * hr * 0.95 + hr * 0.25, hy + math.sin(a) * hr * 0.9 + hr * 0.15, hr * r, hr * r * 0.9,
                m, join=k > 0, bias=-0.05)
    if "collar" in x:
        m = M[L.get("mc", "c2")]
        for k, a in enumerate((0.3, 1.0, 1.7, 2.4)):
            P.E(hx + math.cos(a) * hr * 0.8 + hr * 0.2, hy + math.sin(a) * hr * 0.75 + hr * 0.2, hr * 0.42, hr * 0.36,
                m, join=k > 0)
    if "mohawk" in x:
        m = M[L.get("mc", "c3")]
        for k, a in enumerate((-2.2, -1.75, -1.3, -0.85)):
            _spike(P, m, hx + math.cos(a) * hr * 0.8, hy + math.sin(a) * hr * 0.8, hr * 0.75, a - 0.3, width=0.7)
    if "hair" in x:
        m = M[L.get("mc", "c2")]
        P.E(hx + hr * 0.1, hy - hr * 0.25, hr * 1.12, hr * 0.92, m)
        P.E(hx + hr * 0.75, hy + hr * 0.4, hr * 0.5, hr * 0.8, m, join=True)
    if "petals" in x:
        m = M[L.get("pc", "c3")]
        for k in range(8):
            a = k * math.pi / 4 + 0.2
            _leaf(P, m, hx + math.cos(a) * hr * 0.7, hy + math.sin(a) * hr * 0.7, hr * 0.9, a, width=0.55,
                  bias=-0.1 if k in (0, 1, 7) else 0.0)
    if "crest" in x:
        m = M[L.get("cc", "c3")]
        for k, (a, ln) in enumerate(((-1.75, 1.25), (-1.35, 1.55), (-0.95, 1.2))):
            _spike(P, m, hx + math.cos(a) * hr * 0.72, hy + math.sin(a) * hr * 0.72, hr * ln, a + 0.95, width=0.40)
    if "flame_head" in x:
        _flame(P, M, hx + hr * 0.2, hy - hr * 0.55, hr * 1.25)
    if "leaf_crown" in x:
        for k, a in enumerate((-2.0, -1.4, -0.9)):
            _leaf(P, M[L.get("lc", "c2")], hx + math.cos(a) * hr * 0.85, hy + math.sin(a) * hr * 0.85, hr * 0.95,
                  a - 0.1, width=0.4)
    _ears(P, L, M, A)
    _horns(P, L, M, A)


def _head_features(P, L, M, A):
    """Decals and pieces that sit on the head, drawn before the face."""
    x = L.get("x", ())
    hx, hy, hr = A["head"]
    turn = A.get("turn", 0.3)
    hp = A["pid"].get("head")
    fcx = hx - hr * 0.40 * turn
    if "mask" in A["pat"]:
        P.DE(fcx, hy - hr * 0.05, hr * 0.9, hr * 0.34, M[L.get("mk", "dark")], {hp})
    if "face" in A["pat"]:
        P.DE(fcx, hy + hr * 0.55, hr * 0.72, hr * 0.5, M["c2"], {hp})
    if "blaze" in A["pat"]:
        P.DG([(fcx - hr * 0.18, hy - hr), (fcx + hr * 0.18, hy - hr), (fcx + hr * 0.1, hy - hr * 0.1),
              (fcx - hr * 0.1, hy - hr * 0.1)], M["c2"], {hp})
    if "cheeks" in x:
        for k in (-1, 1):
            P.DE(fcx + k * hr * 0.62, hy + hr * 0.32, hr * 0.22, hr * 0.2, M[L.get("ckc", "c3")], {hp})
    if "gem" in x:
        P.G([(fcx, hy - hr * 0.78), (fcx + hr * 0.2, hy - hr * 0.55), (fcx, hy - hr * 0.33),
             (fcx - hr * 0.2, hy - hr * 0.55)], M[L.get("gc", "c3")], tilt=(-0.4, -0.4))


def _top(P, L, M, A, sp):
    """Things drawn last: crowns, leaves on the head, sparkles, antennae, horns in front."""
    x = L.get("x", ())
    hx, hy, hr = A["head"]
    turn = A.get("turn", 0.3)
    fcx = hx - hr * 0.40 * turn
    _ears(P, L, M, A, front=True)
    _horns(P, L, M, A, front=True)
    if "leaf_head" in x:
        P.C(hx + hr * 0.05, hy - hr * 0.85, hx + hr * 0.15, hy - hr * 1.25, hr * 0.12, hr * 0.1, M["leafd"])
        _leaf(P, M[L.get("lc", "c2")], hx + hr * 0.15, hy - hr * 1.2, hr * 1.05, -0.65, width=0.48)
        _leaf(P, M[L.get("lc", "c2")], hx + hr * 0.1, hy - hr * 1.15, hr * 0.8, -2.6, width=0.48, bias=-0.15)
    if "sprout" in x:
        P.C(hx, hy - hr * 0.9, hx + hr * 0.05, hy - hr * 1.35, hr * 0.09, hr * 0.08, M["leafd"])
        _leaf(P, M["leaf"], hx + hr * 0.05, hy - hr * 1.3, hr * 0.7, -0.5, width=0.5)
        _leaf(P, M["leaf"], hx, hy - hr * 1.3, hr * 0.6, -2.7, width=0.5, bias=-0.15)
    if "flower" in x:
        cx_, cy_ = hx + hr * 0.45, hy - hr * 0.8
        for k in range(5):
            a = k * 2 * math.pi / 5 - math.pi / 2
            P.E(cx_ + math.cos(a) * hr * 0.32, cy_ + math.sin(a) * hr * 0.32, hr * 0.26, hr * 0.26,
                M[L.get("pc", "c3")], join=k > 0)
        P.E(cx_, cy_, hr * 0.17, hr * 0.17, M["gold"])
    if "crown" in x:
        cw = hr * 0.55
        cy_ = hy - hr * 0.92
        pts = [(fcx + hr * 0.1 - cw, cy_ + 1), (fcx + hr * 0.1 - cw, cy_ - hr * 0.55), (fcx + hr * 0.1 - cw * 0.5, cy_ - hr * 0.22),
               (fcx + hr * 0.1, cy_ - hr * 0.62), (fcx + hr * 0.1 + cw * 0.5, cy_ - hr * 0.22),
               (fcx + hr * 0.1 + cw, cy_ - hr * 0.55), (fcx + hr * 0.1 + cw, cy_ + 1)]
        P.G(pts, M["gold"], tilt=(-0.2, -0.3))
    if "halo" in x:
        P.E(hx + hr * 0.1, hy - hr * 1.45, hr * 0.85, hr * 0.28, M["halo"], line=False)
        P.DE(hx + hr * 0.1, hy - hr * 1.45, hr * 0.5, hr * 0.12, M["c1"], {sp.part}, tone=-9)
    if "antenna" in x:
        for k, side in enumerate((-1, 1)):
            bx_ = hx + side * hr * 0.35 + turn * hr * 0.1
            by_ = hy - hr * 0.85
            tx_, ty_ = bx_ + side * hr * 0.5, by_ - hr * 0.95
            P.C(bx_, by_, tx_, ty_, 0.7, 0.6, M["dark"], bias=FAR * 0.5 if side > 0 else 0)
            P.E(tx_, ty_, hr * 0.2, hr * 0.2, M[L.get("ac", "c3")])
    if "antennae" in x:   # long curly bug antennae
        for k, side in enumerate((-1, 1)):
            bx_ = hx + side * hr * 0.3 + turn * hr * 0.1
            by_ = hy - hr * 0.8
            pts = [(bx_, by_, 0.75), (bx_ + side * hr * 0.25, by_ - hr * 0.7, 0.7),
                   (bx_ + side * hr * 0.75, by_ - hr * 1.0, 0.7)]
            P.T(_spline(pts, 3), M["dark"])
    if "tusks" in x:
        for k in (-1, 1):
            tx_ = fcx + k * hr * 0.32
            _spike(P, M["ivory"], tx_, hy + hr * 0.55, hr * 0.6, math.pi / 2 + k * 0.15, width=0.55)
    if "whiskers" in x:
        sp_ = P.sp
        for k in (-1, 1):
            bx_ = int(round(P.x(fcx + k * hr * 0.55)))
            by_ = int(round(P.y(hy + hr * 0.42)))
            for j in range(3):
                sp_.dot(bx_ + k * (j + 1), by_ - (1 if j == 2 else 0), (240, 236, 226))
    if "headband" in x:
        hp = A["pid"].get("head")
        P.DC(hx - hr * 1.0, hy - hr * 0.42, hx + hr, hy - hr * 0.5, hr * 0.14, M[L.get("bc", "c3")], {hp})
        P.T([(hx + hr * 0.95, hy - hr * 0.45, 0.8), (hx + hr * 1.5, hy - hr * 0.2, 0.7), (hx + hr * 1.9, hy + hr * 0.2, 0.6)],
            M[L.get("bc", "c3")])
    if "bow" in x:
        bx_, by_ = hx + hr * 0.55, hy - hr * 0.8
        P.G([(bx_, by_), (bx_ - hr * 0.45, by_ - hr * 0.35), (bx_ - hr * 0.45, by_ + hr * 0.3)], M[L.get("bc", "c3")])
        P.G([(bx_, by_), (bx_ + hr * 0.45, by_ - hr * 0.35), (bx_ + hr * 0.45, by_ + hr * 0.3)], M[L.get("bc", "c3")],
            join=True)
    if "visor" in x:
        hp = A["pid"].get("head")
        P.DE(fcx, hy - hr * 0.05, hr * 0.85, hr * 0.3, M["visor"], {hp})
    if "sparkle" in x:
        g = A.get("bounds", (10, 10, 54, 54))
        for (px_, py_, big) in ((g[0] - 2, g[1] + 6, True), (g[2] + 2, g[1] + 2, False), (g[2] + 3, g[3] - 8, True)):
            _star(sp, px_, py_, L.get("spark", (255, 236, 150)), big)


def _pattern_body(P, L, M, A):
    pat = A["pat"]
    bp = {A["pid"]["body"]} if A["pid"].get("body") else None
    if bp is None:
        return
    bx, by, rx, ry = A["body"]
    pm = M[L.get("pm", "c2")]
    if "belly" in pat and A.get("belly"):
        ex, ey, erx, ery = A["belly"]
        P.DE(ex, ey, erx, ery, pm, bp)
    if "chest" in pat:
        P.DE(bx - rx * 0.62, by + ry * 0.05, rx * 0.42, ry * 0.75, pm, bp)
    if "stripes" in pat:
        for k in range(3):
            cx_ = bx - rx * 0.15 + k * rx * 0.38
            P.DG([(cx_ - 1.2, by - ry - 1), (cx_ + 1.4, by - ry - 1), (cx_ + 0.6, by + ry * 0.1), (cx_ - 0.2, by + ry * 0.1)],
                 pm, bp)
    if "spots" in pat:
        for (fx, fy, fr) in ((-0.35, -0.45, 0.17), (0.12, -0.6, 0.2), (0.52, -0.3, 0.16), (0.1, -0.05, 0.13),
                             (-0.6, 0.0, 0.12)):
            P.DE(bx + fx * rx, by + fy * ry, max(1.0, fr * rx), max(1.0, fr * rx * 0.85), pm, bp)
    if "saddle" in pat:
        P.DE(bx + rx * 0.15, by - ry * 0.75, rx * 0.55, ry * 0.45, pm, bp)
    if "bands" in pat:
        for k in range(4):
            cx_ = bx - rx * 0.6 + k * rx * 0.42
            P.DE(cx_, by, rx * 0.11, ry * 1.1, pm, bp)
    if "rings" in pat:
        for k in range(3):
            cy_ = by - ry * 0.5 + k * ry * 0.5
            P.DE(bx, cy_, rx * 1.1, ry * 0.1, pm, bp)


# ---------------------------------------------------------------------------
# body plans: each places the parts and fills in the anchor dict A
def _leg(P, M, x, ytop, lw, m, bias=0.0, toe=-0.9, foot_m=None, foot=True, A=None):
    pid = P.C(x, ytop, x - 0.4, -lw * 0.9, lw * 1.05, lw * 0.85, m, bias=bias)
    if foot:
        P.E(x + toe, -lw * 0.75, lw * 1.3, lw * 0.78, m, join=True, bias=bias)
    if foot_m is not None:
        P.DE(x + toe, -lw * 0.55, lw * 1.5, lw * 0.9, foot_m, {pid})
    if A is not None:
        A.setdefault("legs", []).append(pid)
    return pid


def _qleg(P, M, x, ytop, lw, m, bias=0.0, foot_m=None, A=None, lean=-0.6):
    """A tapered leg from inside the body down to a round paw."""
    xb = x + lean
    pid = P.C(x, ytop, xb, -lw * 0.8, lw * 1.08, lw * 0.78, m, bias=bias)
    P.E(xb - lw * 0.3, -lw * 0.62, lw * 1.08, lw * 0.64, m, join=True, bias=bias)
    if foot_m is not None:
        P.DE(xb - lw * 0.3, -lw * 0.9, lw * 1.4, lw * 1.0, foot_m, {pid})
    if A is not None:
        A.setdefault("legs", []).append(pid)
    return pid


def plan_quad(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bl = 29 * b.get("bl", 1.0)
    bh = 16.5 * b.get("bh", 1.0)
    ll = 7.5 * b.get("ll", 1.0)
    lw = 3.2 * b.get("lw", 1.0)
    hr = 9.5 * b.get("hr", 1.0) * (1 + 0.32 * cute)
    sn = b.get("sn", 0.45)
    neck = b.get("neck", 0.0)
    bx, by = 3.5, -(ll + bh * 0.5)
    fx, rx_ = bx - bl * 0.27, bx + bl * 0.27
    hx = bx - bl * 0.44 - neck * 3
    hy = by - bh * 0.30 - hr * 0.68 - neck * hr * 1.0
    A.update(head=(hx, hy, hr), turn=b.get("turn", 0.45 - 0.3 * cute), body=(bx, by, bl / 2, bh / 2),
             back=[(bx - bl * 0.18, by - bh * 0.47), (bx + bl * 0.06, by - bh * 0.5), (bx + bl * 0.3, by - bh * 0.42)],
             tail=(bx + bl * 0.45, by - bh * 0.16), belly=(bx - bl * 0.06, by + bh * 0.4, bl * 0.36, bh * 0.28),
             wing=(bx + bl * 0.05, by - bh * 0.4))
    leg_m = M[L.get("lc", "c1")]
    foot_m = M[L["fm"]] if L.get("fm") else (M["c2"] if "socks" in A["pat"] else None)
    _tail(P, L, M, A)
    _back(P, L, M, A)
    for x, ln in ((fx + 2.4, -0.4), (rx_ + 2.4, 0.3)):
        _qleg(P, M, x, by + bh * 0.1, lw * 0.95, leg_m, bias=FAR, foot_m=foot_m, A=A, lean=ln)
    A["pid"]["body"] = P.E(bx, by, bl / 2, bh / 2, M["c1"], rot=-0.06)
    P.E(bx - bl * 0.27, by + bh * 0.04, bl * 0.25, bh * 0.56, M["c1"], join=True)
    _pattern_body(P, L, M, A)
    if cute < 0.5 and b.get("haunch", 1):
        hp = P.E(rx_ + 1.2, by + bh * 0.08, bl * 0.18, bh * 0.38, M["c1"], rot=0.25)
        A.setdefault("legs", []).append(hp)
    _qleg(P, M, fx, by + bh * 0.3, lw, leg_m, foot_m=foot_m, A=A, lean=-0.5)
    _qleg(P, M, rx_, by + bh * 0.3, lw, leg_m, foot_m=foot_m, A=A, lean=0.2)
    if neck > 0:
        P.C(bx - bl * 0.32, by - bh * 0.1, hx + hr * 0.25, hy + hr * 0.35, bh * 0.36, hr * 0.5, M["c1"])
    _prehead(P, L, M, A)
    hp = P.E(hx, hy, hr * 1.04, hr * 0.96, M[L.get("hc", "c1")])
    A["pid"]["head"] = hp
    if sn > 0:
        turn = A["turn"]
        snx = hx - hr * (0.38 + 0.45 * turn) - hr * 0.22 * sn
        sny = hy + hr * 0.30
        P.E(snx, sny, hr * (0.34 + 0.3 * sn), hr * (0.30 + 0.05 * sn), M[L.get("snc", L.get("hc", "c1"))],
            join=True, puff=0.9)
        if "muzzle" in A["pat"]:
            P.DE(snx + hr * 0.05, sny + hr * 0.08, hr * (0.36 + 0.3 * sn), hr * 0.3, M["c2"], {hp})
        A["nose"] = (snx - hr * (0.30 + 0.28 * sn), sny - hr * 0.18)
        A["mouth_at"] = (snx + hr * 0.05, sny + hr * 0.05)
        A.setdefault("mouth", "smile")
    _head_features(P, L, M, A)


def plan_biped(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 9.5 * b.get("bw", 1.0)
    bh = 12.0 * b.get("bh", 1.0)
    ll = 5.5 * b.get("ll", 1.0)
    hr = 9.5 * b.get("hr", 1.0) * (1 + 0.22 * cute)
    turn = b.get("turn", 0.22)
    bx, by = 1.5, -(ll + bh)
    hx, hy = bx - turn * 3, by - bh * 0.78 - hr * 0.62 - b.get("neck", 0) * 3
    if b.get("nohead"):
        hx, hy, hr = bx, by - bh * 0.25, bw * 0.85
    A.update(head=(hx, hy, hr), turn=turn, body=(bx, by, bw, bh), tail=(bx + bw * 0.7, by + bh * 0.45),
             back=[(bx + bw * 0.3, by - bh * 0.75), (bx + bw * 0.65, by - bh * 0.35)], wing=(bx + bw * 0.25, by - bh * 0.55),
             belly=(bx - bw * 0.12, by + bh * 0.18, bw * 0.62, bh * 0.66))
    _tail(P, L, M, A)
    _back(P, L, M, A)
    am = M[L.get("ac", "c1")]
    arm = b.get("arm", 1.0)
    hand_m = M[L["gc"]] if L.get("gc") else am
    hand_r = 2.6 * arm * (1.5 if L.get("gc") else 1.0)
    # far arm and leg
    if arm:
        P.C(bx + bw * 0.78, by - bh * 0.42, bx + bw * 1.12, by + bh * 0.2, 2.4 * arm, 2.0 * arm, am, bias=FAR)
        P.E(bx + bw * 1.15, by + bh * 0.28, hand_r, hand_r * 0.95, hand_m, join=not L.get("gc"), bias=FAR)
    leg_m = M[L.get("lc", "c1")]
    foot_m = M[L["fm"]] if L.get("fm") else (M["c2"] if "socks" in A["pat"] else None)
    _leg(P, M, bx + bw * 0.42, by + bh * 0.5, 2.9 * b.get("lw", 1.0), leg_m, bias=FAR, toe=-1.3, foot_m=foot_m, A=A)
    A["pid"]["body"] = P.E(bx, by, bw, bh, M["c1"])
    _pattern_body(P, L, M, A)
    _leg(P, M, bx - bw * 0.42, by + bh * 0.55, 3.1 * b.get("lw", 1.0), leg_m, toe=-1.3, foot_m=foot_m, A=A)
    if L.get("scarf") or "scarf" in L.get("x", ()):
        sc = M[L.get("sfc", "c3")]
        P.C(bx - bw * 0.9, by - bh * 0.78, bx + bw * 0.9, by - bh * 0.72, 2.0, 2.0, sc)
        P.T([(bx + bw * 0.7, by - bh * 0.7, 1.6), (bx + bw * 1.4, by - bh * 0.4, 1.5), (bx + bw * 1.9, by - bh * 0.55, 1.3)],
            sc)
    if not b.get("nohead"):
        _prehead(P, L, M, A)
        A["pid"]["head"] = P.E(hx, hy, hr * 1.02, hr * 0.96, M[L.get("hc", "c1")])
        sn = b.get("sn", 0)
        if sn:
            snx, sny = hx - hr * (0.35 + 0.45 * turn), hy + hr * 0.32
            P.E(snx, sny, hr * (0.3 + 0.25 * sn), hr * 0.28, M[L.get("snc", L.get("hc", "c1"))], join=True)
            A["nose"] = (snx - hr * (0.25 + 0.25 * sn), sny - hr * 0.15)
            A["mouth_at"] = (snx + hr * 0.05, sny + hr * 0.05)
        if b.get("beak"):
            bk = b["beak"]
            P.G([(hx - hr * 0.55, hy + hr * 0.05), (hx - hr * (0.75 + 0.5 * bk), hy + hr * 0.3),
                 (hx - hr * 0.5, hy + hr * 0.55)], M[L.get("bkc", "c3")], tilt=(-0.2, -0.2))
            A["mouth"] = "none"
        _head_features(P, L, M, A)
    else:
        A["pid"]["head"] = A["pid"]["body"]
        _prehead(P, L, M, A)
    # near arm in front
    if arm:
        P.C(bx - bw * 0.78, by - bh * 0.42, bx - bw * 1.15, by + bh * 0.18, 2.6 * arm, 2.2 * arm, am)
        P.E(bx - bw * 1.18, by + bh * 0.26, hand_r, hand_r * 0.95, hand_m, join=not L.get("gc"))
        if "claws" in L.get("x", ()):
            for k in range(3):
                _spike(P, M["ivory"], bx - bw * 1.18 - 1.5 + k * 1.4, by + bh * 0.26 + hand_r * 0.7, 2.4, 1.75,
                       width=0.6)
        if "blades" in L.get("x", ()):
            _spike(P, M["c3"], bx - bw * 1.1, by + bh * 0.1, 13 * arm, -2.3, width=0.35, tilt=(-0.4, -0.4))


def plan_bird(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    adult = cute < 0.45 and not b.get("round")
    bl = (27 if adult else 24) * b.get("bl", 1.0)
    bh = (15 if adult else 16) * b.get("bh", 1.0)
    ll = (7.5 if adult else 6.5) * b.get("ll", 1.0)
    hr = (6.9 if adult else 8.0) * b.get("hr", 1.0) * (1 + 0.32 * cute)
    bx, by = 3.0, -(ll + bh * 0.5)
    if adult:
        hx, hy = bx - bl * 0.42, by - bh * 0.80 - hr * 0.55
    else:
        hx, hy = bx - bl * 0.36, by - bh * 0.62 - hr * 0.35
    A["adult"] = adult
    turn = b.get("turn", 0.5)
    A.update(head=(hx, hy, hr), turn=turn, body=(bx, by, bl / 2, bh / 2),
             tail=(bx + bl * 0.40, by + bh * 0.05), back=[(bx - bl * 0.1, by - bh * 0.5), (bx + bl * 0.2, by - bh * 0.4)],
             wing=(bx + bl * 0.10, by - bh * 0.40), belly=(bx - bl * 0.2, by + bh * 0.1, bl * 0.3, bh * 0.38),
             mouth="none", ws=1.25 * b.get("ws", 1.0), near_ox=-0.45)
    # tail feathers
    tm = M[L.get("tc", "c1")]
    tx, ty = A["tail"]
    tl = 11 * b.get("tl", 1.0)
    P.G([(tx - 2, ty - 3), (tx + tl, ty - 2 - tl * 0.25), (tx + tl * 1.05, ty + 1), (tx + tl * 0.8, ty + 3),
         (tx - 1, ty + 3)], tm, tilt=(0.1, -0.2))
    if L.get("tail"):
        _tail(P, L, M, A)
    _back(P, L, M, A)
    lm = M[L.get("lc", "c3")]
    for k, x in enumerate((bx + 2.5, bx - 2.0)):
        bias = FAR if k == 0 else 0.0
        P.C(x, by + bh * 0.3, x - 0.6, -1.2, 1.1, 0.9, lm, bias=bias)
        P.G([(x - 3.6, 0), (x - 0.6, -2.0), (x + 1.6, 0)], lm, bias=bias, join=True)
    A["pid"]["body"] = P.E(bx, by, bl / 2, bh / 2, M["c1"], rot=-0.40 if adult else -0.32)
    if adult:
        P.T([(bx - bl * 0.26, by - bh * 0.18, bh * 0.36), (hx + hr * 0.25, hy + hr * 0.35, hr * 0.70)], M["c1"],
            join=True)
    _pattern_body(P, L, M, A)
    if not b.get("spread"):
        wm = M[L.get("wc", "c1")]
        pid = P.E(bx + bl * 0.13, by - bh * 0.02, bl * 0.34, bh * 0.34, wm, rot=0.32, bias=-0.06)
        P.G([(bx + bl * 0.26, by - bh * 0.2), (bx + bl * 0.66, by + bh * 0.22), (bx + bl * 0.25, by + bh * 0.3)], wm,
            join=True, bias=-0.1)
        if L.get("wm"):
            P.DE(bx + bl * 0.32, by + bh * 0.12, bl * 0.2, bh * 0.16, M[L["wm"]], {pid}, rot=0.3)
    _prehead(P, L, M, A)
    hp = P.E(hx, hy, hr, hr * 0.95, M[L.get("hc", "c1")])
    A["pid"]["head"] = hp
    bk = b.get("beak", 0.6)
    bm = M[L.get("bkc", "c3")]
    if b.get("hook"):
        P.G([(hx - hr * 0.7, hy - hr * 0.1), (hx - hr * (0.95 + 0.6 * bk), hy + hr * 0.05),
             (hx - hr * (1.0 + 0.6 * bk), hy + hr * 0.45), (hx - hr * 0.75, hy + hr * 0.35), (hx - hr * 0.55, hy + hr * 0.45)],
            bm, tilt=(-0.2, -0.3))
    else:
        P.G([(hx - hr * 0.68, hy - hr * 0.02), (hx - hr * (0.82 + 0.62 * bk), hy + hr * 0.24),
             (hx - hr * 0.62, hy + hr * 0.48)], bm, tilt=(-0.2, -0.3))
    _head_features(P, L, M, A)


def plan_serpent(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    th = b.get("th", 1.0)
    hr = 7.5 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    rise = b.get("rise", 1.0)
    ctrl = [(27, -2, 1.4 * th), (20, -4.5, 3.6 * th), (10, -5.5, 5.8 * th), (-1, -6, 6.6 * th),
            (-8, -13 * rise, 6.2 * th), (-9, -23 * rise, 5.4 * th), (-7, -30 * rise, 4.8 * th)]
    path = _spline(ctrl, 4)
    hx, hy = -10.0, -33 * rise - hr * 0.2
    A.update(head=(hx, hy, hr), turn=b.get("turn", 0.55), body=(4, -8, 14, 6), tail=(26, -2),
             back=[(14, -10), (4, -12), (-6, -19 * rise)])
    _back(P, L, M, A)
    pid = P.T(path, M["c1"])
    A["pid"]["body"] = pid
    if "underside" in A["pat"] or "belly" in A["pat"]:
        for i in range(0, len(path) - 1, 2):
            (x1, y1, r1), (x2, y2, _) = path[i], path[i + 1]
            dx, dy = x2 - x1, y2 - y1
            n = math.hypot(dx, dy) or 1
            nx, ny = -dy / n, dx / n
            if ny < 0 or (abs(ny) < 0.3 and nx > 0):
                nx, ny = -nx, -ny
            P.DE(x1 + nx * r1 * 0.55, y1 + ny * r1 * 0.55, r1 * 0.62, r1 * 0.62, M["c2"], {pid})
    if "bands" in A["pat"] or "rings" in A["pat"]:
        for i in range(3, len(path) - 4, 5):
            x1, y1, r1 = path[i]
            P.DE(x1, y1, r1 * 0.38, r1 * 1.05, M[L.get("pm", "c3")], {pid}, rot=0.3)
    if "fins" in L.get("x", ()):
        for i in (6, 12, 18):
            if i < len(path):
                x1, y1, r1 = path[i]
                _spike(P, M[L.get("fc", "c2")], x1, y1 - r1 * 0.6, 5.5, -math.pi / 2 + 0.45, width=0.8)
    _prehead(P, L, M, A)
    hp = P.E(hx, hy, hr * 1.12, hr * 0.92, M[L.get("hc", "c1")])
    A["pid"]["head"] = hp
    sn = b.get("sn", 0.6)
    if sn:
        snx, sny = hx - hr * (0.75 + 0.3 * sn), hy + hr * 0.25
        P.E(snx, sny, hr * (0.45 + 0.25 * sn), hr * 0.38, M[L.get("hc", "c1")], join=True, puff=0.9)
        A["nose"] = (snx - hr * (0.4 + 0.2 * sn), sny - hr * 0.15)
        A["mouth_at"] = (snx + hr * 0.15, sny + hr * 0.12)
    _head_features(P, L, M, A)


def plan_fish(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bl = 26 * b.get("bl", 1.0)
    bh = 18 * b.get("bh", 1.0)
    bx, by = 1.0, -24.0 * b.get("alt", 1.0)
    hr = bh * 0.52
    A.update(head=(bx - bl * 0.22, by - bh * 0.05, hr), turn=0.85, body=(bx, by, bl / 2, bh / 2), float=True,
             tail=(bx + bl * 0.42, by), back=[(bx - bl * 0.1, by - bh * 0.48), (bx + bl * 0.15, by - bh * 0.45)],
             eyes_at=[(bx - bl * 0.27, by - bh * 0.12)], mouth_at=(bx - bl * 0.46, by + bh * 0.08),
             mouth=L.get("mouth", "o"), blush=False)
    fm = M[L.get("fc", "c2")]
    tx = bx + bl * 0.40
    P.G([(tx - 2, by - 2), (tx + bl * 0.36, by - bh * 0.55), (tx + bl * 0.26, by), (tx + bl * 0.36, by + bh * 0.55),
         (tx - 2, by + 2)], fm, tilt=(0.0, -0.2))
    P.G([(bx - bl * 0.18, by - bh * 0.42), (bx + bl * 0.02, by - bh * 0.95), (bx + bl * 0.28, by - bh * 0.4)], fm,
        tilt=(0.0, -0.3), bias=-0.1)
    _back(P, L, M, A)
    pid = P.E(bx, by, bl / 2, bh / 2, M["c1"])
    A["pid"]["body"] = A["pid"]["head"] = pid
    if "belly" in A["pat"] or "underside" in A["pat"]:
        P.DE(bx - bl * 0.05, by + bh * 0.35, bl * 0.42, bh * 0.25, M["c2"], {pid})
    if "stripes" in A["pat"]:
        for k in range(2):
            cx_ = bx - bl * 0.05 + k * bl * 0.25
            P.DE(cx_, by, bl * 0.06, bh * 0.6, M[L.get("pm", "c3")], {pid})
    if "spots" in A["pat"]:
        for (fx, fy) in ((0.05, -0.25), (0.25, 0.05), (-0.05, 0.15)):
            P.DE(bx + fx * bl, by + fy * bh, 1.4, 1.4, M[L.get("pm", "c3")], {pid})
    P.G([(bx - bl * 0.05, by + bh * 0.08), (bx + bl * 0.2, by + bh * 0.28), (bx + bl * 0.02, by + bh * 0.38)], fm,
        tilt=(0.0, -0.1))
    if "lure" in L.get("x", ()):
        P.T([(bx - bl * 0.25, by - bh * 0.45, 0.7), (bx - bl * 0.4, by - bh * 0.9, 0.7), (bx - bl * 0.6, by - bh * 0.7, 0.7)],
            M["dark"])
        P.E(bx - bl * 0.62, by - bh * 0.6, 2.2, 2.2, M["glowc3"])


def plan_blob(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 13 * b.get("bw", 1.0)
    bh = 11.5 * b.get("bh", 1.0)
    fl = L.get("float") or b.get("float")
    by = -(bh * 0.95) - (14 if fl else 0)
    bx = 0.0
    A.update(head=(bx - 0.5, by - bh * 0.12, bh * 0.85), turn=b.get("turn", 0.15), body=(bx, by, bw, bh),
             tail=(bx + bw * 0.8, by + bh * 0.3), back=[(bx - bw * 0.35, by - bh * 0.85), (bx + bw * 0.1, by - bh * 0.95),
                                                       (bx + bw * 0.55, by - bh * 0.75)], float=bool(fl),
             wing=(bx + bw * 0.3, by - bh * 0.4), belly=(bx - 1, by + bh * 0.3, bw * 0.6, bh * 0.5))
    _tail(P, L, M, A)
    _back(P, L, M, A)
    if b.get("feet", 1) and not fl:
        for k, x in enumerate((bx + bw * 0.45, bx - bw * 0.45)):
            P.E(x - 1, -2.0, 3.4, 2.2, M[L.get("lc", "c1")], bias=FAR if k == 0 else 0.0)
    _prehead(P, L, M, A)
    pid = P.E(bx, by, bw, bh, M["c1"], puff=0.92)
    A["pid"]["body"] = A["pid"]["head"] = pid
    _pattern_body(P, L, M, A)
    if "drip" in L.get("x", ()):
        for (fx, ln) in ((-0.55, 3.5), (0.1, 5.0), (0.6, 3.0)):
            P.C(bx + fx * bw, by + bh * 0.6, bx + fx * bw, by + bh * 0.6 + ln, 1.6, 1.3, M["c1"], join=True)
    if b.get("arms"):
        for k, side in enumerate((1, -1)):
            P.E(bx + side * bw * 0.98, by + bh * 0.2, 2.8, 2.4, M["c1"], bias=FAR if side > 0 else 0.0,
                join=False)
    if "shell" in L.get("x", ()):
        sp = P.E(bx + bw * 0.25, by - bh * 0.3, bw * 0.75, bh * 0.8, M["c3"])
        P.DE(bx + bw * 0.25, by - bh * 0.3, bw * 0.45, bh * 0.5, M["c2"], {sp})
        P.DE(bx + bw * 0.25, by - bh * 0.3, bw * 0.2, bh * 0.22, M["c3"], {sp})
    _head_features(P, L, M, A)


def plan_golem(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 14 * b.get("bw", 1.0)
    bh = 13 * b.get("bh", 1.0)
    by = -8 - bh
    bx = 0.5
    head = b.get("head", 1)
    hr = 6.5 * b.get("hr", 1.0)
    hx, hy = bx - 1, by - bh * 0.75 - hr * 0.35
    if not head:
        hx, hy, hr = bx - 1, by - bh * 0.25, bw * 0.6
    A.update(head=(hx, hy, hr), turn=0.15, body=(bx, by, bw, bh), tail=(bx + bw, by + bh * 0.4),
             back=[(bx - bw * 0.6, by - bh * 0.8), (bx, by - bh * 1.0), (bx + bw * 0.6, by - bh * 0.8)],
             wing=(bx + bw * 0.3, by - bh * 0.6), belly=(bx - 1, by + bh * 0.25, bw * 0.55, bh * 0.55))
    _tail(P, L, M, A)
    _back(P, L, M, A)
    lm = M[L.get("lc", "c1")]
    P.C(bx + bw * 0.62, by + bh * 0.5, bx + bw * 0.6, -3.5, 4.2, 4.0, lm, bias=FAR)
    P.C(bx + bw * 0.98, by - bh * 0.45, bx + bw * 1.25, by + bh * 0.55, 4.4, 4.0, M["c1"], bias=FAR)
    P.E(bx + bw * 1.28, by + bh * 0.78, 5.0, 4.6, M[L.get("gc", "c1")], bias=FAR)
    if head:
        _prehead(P, L, M, A)
        A["pid"]["head"] = P.E(hx, hy, hr * 1.05, hr, M[L.get("hc", "c1")])
    pid = P.E(bx, by, bw, bh, M["c1"], puff=0.9)
    P.E(bx - bw * 0.55, by - bh * 0.62, bw * 0.55, bh * 0.45, M["c1"], join=True)
    P.E(bx + bw * 0.55, by - bh * 0.62, bw * 0.55, bh * 0.45, M["c1"], join=True)
    A["pid"]["body"] = pid
    if not head:
        A["pid"]["head"] = pid
        _prehead(P, L, M, A)
    _pattern_body(P, L, M, A)
    if "cracks" in L.get("x", ()) or "runes" in L.get("x", ()):
        gm = M["glowc3"]
        if "cracks" in L.get("x", ()):
            for seg in (((-0.5, -0.2), (-0.2, 0.1), (-0.35, 0.45)), ((0.25, -0.45), (0.45, -0.1), (0.3, 0.3)),
                        ((0.0, 0.15), (0.12, 0.5))):
                for (a, c) in zip(seg, seg[1:]):
                    P.DC(bx + a[0] * bw, by + a[1] * bh, bx + c[0] * bw, by + c[1] * bh, 0.7, gm, {pid})
        else:
            for (a, c) in (((-0.55, -0.1), (-0.25, -0.1)), ((-0.4, -0.3), (-0.4, 0.15)), ((0.2, 0.0), (0.55, 0.0)),
                           ((0.38, -0.25), (0.38, 0.25)), ((-0.1, 0.35), (0.15, 0.35))):
                P.DC(bx + a[0] * bw, by + a[1] * bh, bx + c[0] * bw, by + c[1] * bh, 0.7, gm, {pid})
    if "rocks" in L.get("x", ()):
        for (fx, fy, fr) in ((-0.5, 0.1, 0.18), (0.4, 0.3, 0.15), (0.1, -0.35, 0.14), (-0.2, 0.55, 0.12)):
            P.DE(bx + fx * bw, by + fy * bh, fr * bw, fr * bw * 0.8, M["c2"], {pid}, tone=-0.15)
    P.C(bx - bw * 0.6, by + bh * 0.5, bx - bw * 0.62, -3.5, 4.4, 4.2, lm)
    P.C(bx - bw * 0.98, by - bh * 0.45, bx - bw * 1.25, by + bh * 0.55, 4.6, 4.2, M["c1"])
    P.E(bx - bw * 1.3, by + bh * 0.8, 5.4, 5.0, M[L.get("gc", "c1")])
    _head_features(P, L, M, A)


def plan_wisp(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    r = 10.5 * b.get("r", 1.0)
    bx, by = 0.0, -27.0 * b.get("alt", 1.0)
    A.update(head=(bx, by + r * 0.1, r * 0.95), turn=0.1, body=(bx, by, r, r), float=True,
             tail=(bx + r * 0.4, by + r * 0.75), back=[(bx - r * 0.4, by - r * 0.85), (bx + r * 0.3, by - r * 0.9)],
             wing=(bx + r * 0.2, by - r * 0.2))
    m = M["c1"]
    tip = b.get("tip", 1.0)
    if tip:
        pts = [(bx - r * 0.2, by - r * 0.2, r * 0.85), (bx + r * 0.25, by - r * 1.05, r * 0.55 * tip),
               (bx + r * 0.75, by - r * 1.55, r * 0.28 * tip), (bx + r * 1.15, by - r * 1.6, r * 0.12)]
        P.T(_spline(pts, 3), m, bias=0.1)
    P.T(_spline([(bx, by + r * 0.4, r * 0.7), (bx + r * 0.6, by + r * 0.95, r * 0.4), (bx + r * 1.1, by + r * 0.85, r * 0.2),
                 (bx + r * 1.3, by + r * 0.55, r * 0.1)], 3), m, join=True, bias=0.05)
    _back(P, L, M, A)
    _prehead(P, L, M, A)
    pid = P.E(bx, by, r, r * 0.98, m, join=True, puff=0.85)
    A["pid"]["body"] = A["pid"]["head"] = pid
    P.DE(bx - r * 0.15, by + r * 0.05, r * 0.6, r * 0.6, M["c2"], {pid})
    if b.get("arms"):
        for side in (1, -1):
            P.E(bx + side * r * 1.25, by + r * 0.35, 2.4, 2.2, m, bias=FAR if side > 0 else 0.1)
    _head_features(P, L, M, A)


def plan_plant(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    kind = b.get("kind", "bulb")
    if kind == "mushroom":
        sw, sh = 8.0 * b.get("bw", 1.0), 10.5 * b.get("bh", 1.0)
        cw, ch = 17 * b.get("cw", 1.0), 10.5 * b.get("ch", 1.0)
        sx, sy = 0.0, -sh - 1
        A.update(head=(sx, sy + sh * 0.1, sh * 0.85), turn=0.12, body=(sx, sy, sw, sh),
                 back=[(sx - cw * 0.4, sy - sh - ch * 0.6), (sx + cw * 0.3, sy - sh - ch * 0.7)],
                 wing=(sx + 2, sy - 4), tail=(sx + sw, sy + 3))
        _back(P, L, M, A)
        for k, x in enumerate((sx + sw * 0.5, sx - sw * 0.5)):
            P.E(x - 1, -1.8, 3.0, 2.0, M["c2"], bias=FAR if k == 0 else 0.0)
        stem = P.E(sx, sy, sw, sh, M["c2"], puff=0.9)
        A["pid"]["body"] = A["pid"]["head"] = stem
        cy = sy - sh * 0.95
        cap = P.E(sx + 0.5, cy, cw, ch, M["c1"])
        P.DE(sx + 0.5, cy + ch * 0.55, cw * 0.95, ch * 0.45, M["gill"], {cap})
        if "spots" in A["pat"]:
            for (fx, fy, fr) in ((-0.45, -0.35, 0.18), (0.15, -0.55, 0.22), (0.55, -0.15, 0.15), (-0.1, -0.05, 0.12)):
                P.DE(sx + fx * cw, cy + fy * ch, fr * cw, fr * cw * 0.8, M[L.get("pm", "c3")], {cap})
        A["head"] = (sx, sy + sh * 0.25, sh * 0.8)
        _head_features(P, L, M, A)
        return
    if kind == "cactus":
        bw, bh = 7.5 * b.get("bw", 1.0), 14 * b.get("bh", 1.0)
        bx, by = 0.0, -bh - 1
        A.update(head=(bx, by - bh * 0.35, bw * 1.05), turn=0.1, body=(bx, by, bw, bh), tail=(bx + bw, by),
                 back=[(bx, by - bh)], wing=(bx, by))
        for k, x in enumerate((bx + bw * 0.5, bx - bw * 0.5)):
            P.E(x - 1, -1.8, 3.2, 2.0, M["c1"], bias=FAR if k == 0 else 0.0)
        P.T([(bx + bw * 0.8, by + 1, 2.6), (bx + bw * 1.6, by, 2.6), (bx + bw * 1.7, by - 6, 2.4)], M["c1"], bias=FAR)
        pid = P.T([(bx, by + bh * 0.85, bw), (bx, by - bh * 0.55, bw)], M["c1"])
        A["pid"]["body"] = A["pid"]["head"] = pid
        P.T([(bx - bw * 0.8, by + 3, 2.6), (bx - bw * 1.7, by + 2, 2.6), (bx - bw * 1.8, by - 5, 2.4)], M["c1"])
        for (fx, fy) in ((-0.6, 0.5), (0.5, 0.2), (-0.3, -0.2), (0.6, 0.75), (-0.7, 0.05), (0.2, 0.6)):
            P.sp.dot(P.x(bx + fx * bw), P.y(by + fy * bh), (250, 240, 200))
        if "flower" in L.get("x", ()):
            for k in range(5):
                a = k * 2 * math.pi / 5 - math.pi / 2
                P.E(bx + 1 + math.cos(a) * 2.2, by - bh * 0.95 + math.sin(a) * 2.2, 1.8, 1.8, M["c3"], join=k > 0)
        _head_features(P, L, M, A)
        return
    # bulb: a round plant body on little root feet with leaves on top
    bw, bh = 13 * b.get("bw", 1.0), 12 * b.get("bh", 1.0)
    bx, by = 0.0, -bh - 2.5
    A.update(head=(bx, by + bh * 0.05, bh * 0.9), turn=0.15, body=(bx, by, bw, bh), tail=(bx + bw * 0.8, by + bh * 0.3),
             back=[(bx - bw * 0.3, by - bh * 0.85), (bx + bw * 0.3, by - bh * 0.85)], wing=(bx, by - bh * 0.5))
    lm = M[L.get("lc", "c2")]
    for k, a in enumerate((-2.35, -0.8)):
        _leaf(P, lm, bx + math.cos(a) * bw * 0.4, by - bh * 0.7, 13 * b.get("leaf", 1.0), a, width=0.42,
              bias=FAR * 0.5 if k == 1 else 0.0)
    _back(P, L, M, A)
    for k, x in enumerate((bx + bw * 0.45, bx - bw * 0.45)):
        P.C(x, by + bh * 0.6, x - 1, -1.0, 1.8, 1.4, M["root"], bias=FAR if k == 0 else 0.0)
        P.E(x - 1.5, -1.3, 2.6, 1.4, M["root"], join=True, bias=FAR if k == 0 else 0.0)
    _prehead(P, L, M, A)
    pid = P.E(bx, by, bw, bh, M["c1"], puff=0.92)
    A["pid"]["body"] = A["pid"]["head"] = pid
    _pattern_body(P, L, M, A)
    if b.get("arms"):
        for side in (1, -1):
            _leaf(P, lm, bx + side * bw * 0.9, by + bh * 0.2, 7, 0.4 if side > 0 else math.pi - 0.4, width=0.45,
                  bias=FAR if side > 0 else 0.0)
    _head_features(P, L, M, A)


def plan_turtle(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    sw = 15 * b.get("bw", 1.0)
    sh = 10.5 * b.get("bh", 1.0)
    hr = 6.5 * b.get("hr", 1.0) * (1 + 0.35 * cute)
    bx, by = 3.0, -6.0 - sh * 0.5
    hx, hy = bx - sw * 0.92, by + sh * 0.05 - b.get("neck", 0.3) * 6
    A.update(head=(hx, hy, hr), turn=0.5, body=(bx, by - sh * 0.35, sw, sh),
             back=[(bx - sw * 0.45, by - sh * 0.85), (bx, by - sh * 1.0), (bx + sw * 0.45, by - sh * 0.85)],
             tail=(bx + sw * 0.95, by + sh * 0.3), wing=(bx, by - sh * 0.6))
    skin = M["sk"] if "sk" in L else M["c2"]
    _tail(P, L, M, A) if L.get("tail") else P.E(bx + sw * 0.98, by + sh * 0.45, 2.6, 1.8, skin)
    for x in (bx - sw * 0.45 + 2.5, bx + sw * 0.5 + 2.5):
        P.C(x, by + sh * 0.3, x, -2.2, 3.2, 3.0, skin, bias=FAR)
        P.E(x - 0.8, -2.0, 3.8, 2.2, skin, join=True, bias=FAR)
    P.E(bx, by + sh * 0.35, sw * 0.95, sh * 0.42, skin)
    _back(P, L, M, A)
    shell = P.E(bx, by - sh * 0.25, sw, sh, M["c1"], puff=0.95)
    A["pid"]["body"] = shell
    P.DE(bx, by + sh * 0.62, sw * 1.05, sh * 0.2, M[L.get("rim", "c3")], {shell})
    if "plates" not in L.get("x", ()):
        for (fx, fy) in ((-0.42, -0.25), (0.05, -0.55), (0.5, -0.25), (0.05, 0.1), (-0.45, 0.2), (0.5, 0.25)):
            P.DE(bx + fx * sw, by - sh * 0.25 + fy * sh, sw * 0.17, sh * 0.2, M["c1"], {shell}, tone=0.28)
    for x in (bx - sw * 0.45, bx + sw * 0.5):
        P.C(x, by + sh * 0.45, x - 0.4, -2.2, 3.4, 3.2, skin)
        P.E(x - 1.2, -2.0, 4.0, 2.3, skin, join=True)
    P.C(bx - sw * 0.6, by + sh * 0.15, hx + hr * 0.3, hy + hr * 0.3, 3.6, 3.2, skin)
    _prehead(P, L, M, A)
    A["pid"]["head"] = P.E(hx, hy, hr * 1.05, hr * 0.95, M[L.get("hc", "sk" if "sk" in L else "c2")])
    A["head_mat"] = M[L.get("hc", "sk" if "sk" in L else "c2")]
    _head_features(P, L, M, A)


def plan_crab(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 13 * b.get("bw", 1.0)
    bh = 8.0 * b.get("bh", 1.0)
    bx, by = 2.0, -7.0 - bh * 0.5
    A.update(head=(bx - 2, by - bh * 0.1, bh * 0.95), turn=0.25, body=(bx, by, bw, bh),
             back=[(bx - bw * 0.4, by - bh * 0.85), (bx + bw * 0.1, by - bh), (bx + bw * 0.55, by - bh * 0.8)],
             tail=(bx + bw, by), wing=(bx + 2, by - bh), eyes_at=[(bx - bw * 0.45, by - bh * 1.55), (bx + bw * 0.05, by - bh * 1.6)],
             mouth_at=(bx - bw * 0.25, by + bh * 0.15), mouth=L.get("mouth", "smile"), blush=False, eye_h=3)
    m = M["c1"]
    for k in range(3):
        x0 = bx + bw * (0.1 + 0.28 * k)
        P.T([(x0, by + 1, 1.3), (x0 + 4, by - 2, 1.1), (x0 + 6, -0.5, 0.9)], m, bias=FAR)
    # far claw
    P.C(bx - bw * 0.5, by - bh * 0.4, bx - bw * 1.0, by - bh * 1.2, 2.0, 1.8, m, bias=FAR)
    P.E(bx - bw * 1.08, by - bh * 1.55, 4.0, 3.2, M[L.get("cl", "c1")], rot=-0.4, bias=FAR)
    _back(P, L, M, A)
    for (ex, ey) in A["eyes_at"]:
        P.C(ex + 1, by - bh * 0.5, ex, ey + 1.5, 1.0, 1.0, m)
        P.E(ex, ey, 2.4, 2.5, M["white"], join=False)
    pid = P.E(bx, by, bw, bh, m, puff=0.9)
    A["pid"]["body"] = A["pid"]["head"] = pid
    if "belly" in A["pat"]:
        P.DE(bx, by + bh * 0.55, bw * 0.75, bh * 0.4, M["c2"], {pid})
    if "spikes" in L.get("x", ()) and False:
        pass
    for k in range(3):
        x0 = bx - bw * 0.15 + bw * 0.28 * k
        P.T([(x0, by + bh * 0.4, 1.4), (x0 - 2.5, by + bh * 0.2 + 2, 1.2), (x0 - 3.5, -0.5, 1.0)], m)
    # near claw: big pincer
    cl = M[L.get("cl", "c1")]
    P.C(bx - bw * 0.7, by + bh * 0.1, bx - bw * 1.15, by - bh * 0.1, 2.4, 2.2, m)
    cs = b.get("claw", 1.0)
    cx, cy = bx - bw * 1.3, by - bh * 0.35
    P.E(cx, cy, 5.2 * cs, 4.2 * cs, cl, rot=-0.35)
    P.G([(cx - 3 * cs, cy - 2 * cs), (cx - 9 * cs, cy - 7 * cs), (cx - 7.5 * cs, cy - 1.5 * cs)], cl, join=True)
    P.G([(cx - 3 * cs, cy + 1.5 * cs), (cx - 8.5 * cs, cy + 0.5 * cs), (cx - 4 * cs, cy + 3.8 * cs)], cl, join=True)


def plan_frog(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 13 * b.get("bw", 1.0)
    bh = 9.5 * b.get("bh", 1.0)
    bx, by = 2.0, -bh * 0.95
    er = 3.6 * b.get("er", 1.0) * (1 + 0.2 * cute)
    e1, e2 = (bx - bw * 0.55, by - bh * 0.85), (bx + bw * 0.1, by - bh * 0.95)
    A.update(head=(bx - bw * 0.25, by - bh * 0.2, bh * 0.9), turn=0.3, body=(bx, by, bw, bh),
             back=[(bx - bw * 0.2, by - bh * 0.9), (bx + bw * 0.4, by - bh * 0.8)], tail=(bx + bw, by),
             wing=(bx + 2, by - bh * 0.6), eyes_at=[e1, e2], es=1.15,
             mouth_at=(bx - bw * 0.62, by + bh * 0.05), mouth=L.get("mouth", "wide"))
    m = M["c1"]
    P.E(bx + bw * 0.7, by + bh * 0.35, 5.0, 4.4, m, bias=FAR)
    _back(P, L, M, A)
    pid = P.E(bx, by, bw, bh, m, puff=0.9)
    A["pid"]["body"] = A["pid"]["head"] = pid
    for (ex, ey) in (e2, e1):
        P.E(ex, ey, er, er, m, join=True)
    if "belly" in A["pat"] or "throat" in A["pat"]:
        P.DE(bx - bw * 0.35, by + bh * 0.5, bw * 0.55, bh * 0.45, M["c2"], {pid})
    _pattern_body(P, L, M, A)
    P.E(bx + bw * 0.55, by + bh * 0.4, 5.5, 4.6, m, rot=0.4)
    P.E(bx + bw * 0.25, -1.6, 4.2, 1.8, m, join=True)
    P.C(bx - bw * 0.5, by + bh * 0.4, bx - bw * 0.7, -1.2, 1.6, 1.4, m)
    P.E(bx - bw * 0.78, -1.3, 2.6, 1.4, m, join=True)


def plan_dragon(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw = 9.5 * b.get("bw", 1.0)
    bh = 12.5 * b.get("bh", 1.0)
    ll = 7.0 * b.get("ll", 1.0)
    hr = 7.6 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    neck = b.get("neck", 1.0)
    bx, by = 3.0, -(ll + bh * 0.9)
    hx, hy = bx - bw * 0.9 - 3 * neck, by - bh * 0.85 - hr * 0.9 - 5 * neck
    A.update(head=(hx, hy, hr), turn=b.get("turn", 0.5), body=(bx, by, bw, bh), tail=(bx + bw * 0.6, by + bh * 0.55),
             back=[(bx + bw * 0.1, by - bh * 0.85), (bx + bw * 0.65, by - bh * 0.45)], wing=(bx + bw * 0.25, by - bh * 0.6),
             belly=(bx - bw * 0.35, by + bh * 0.15, bw * 0.55, bh * 0.75), ws=1.25 * b.get("ws", 1.0), bs=1.1)
    if not L.get("tail"):
        L = dict(L, tail="spade" if not cute > 0.5 else "thin")
    _tail(P, L, M, A)
    _back(P, L, M, A)
    m = M["c1"]
    lw = 3.4 * b.get("lw", 1.0)
    P.E(bx + bw * 0.55, by + bh * 0.45, bw * 0.45, bh * 0.38, m, bias=FAR)
    _leg(P, M, bx + bw * 0.6, by + bh * 0.6, lw, m, bias=FAR, toe=-1.6)
    if b.get("arms", 1):
        P.C(bx - bw * 0.4, by - bh * 0.35, bx - bw * 0.2, by + bh * 0.15, 1.8, 1.6, m, bias=FAR)
    A["pid"]["body"] = P.E(bx, by, bw, bh, m, rot=0.25)
    if "belly" in A["pat"]:
        P.DE(*A["belly"], M["c2"], {A["pid"]["body"]}, rot=0.25)
        for k in range(4):
            P.DE(A["belly"][0] + 0.5 * k, A["belly"][1] - bh * 0.5 + k * bh * 0.32, bw * 0.5, 0.45, M["c2"],
                 {A["pid"]["body"]}, tone=-0.35)
    P.E(bx - bw * 0.15, by + bh * 0.55, bw * 0.5, bh * 0.4, m, rot=0.2)
    _leg(P, M, bx - bw * 0.25, by + bh * 0.7, lw * 1.05, m, toe=-1.6)
    P.C(bx - bw * 0.65, by - bh * 0.55, hx + hr * 0.4, hy + hr * 0.4, bw * 0.48, hr * 0.55, m)
    if b.get("arms", 1):
        P.C(bx - bw * 0.7, by - bh * 0.3, bx - bw * 1.05, by + bh * 0.15, 1.9, 1.6, m)
        if "claws" in L.get("x", ()) or True:
            for k in range(2):
                _spike(P, M["ivory"], bx - bw * 1.1 - 1 + k * 1.6, by + bh * 0.2 + 1.2, 2.2, 1.9, width=0.7)
    _prehead(P, L, M, A)
    hp = P.E(hx, hy, hr * 1.05, hr * 0.9, M[L.get("hc", "c1")])
    A["pid"]["head"] = hp
    sn = b.get("sn", 0.8)
    snx, sny = hx - hr * (0.75 + 0.25 * sn), hy + hr * 0.28
    P.E(snx, sny, hr * (0.5 + 0.25 * sn), hr * 0.42, M[L.get("hc", "c1")], join=True, puff=0.9)
    A["nose"] = (snx - hr * (0.45 + 0.2 * sn), sny - hr * 0.2)
    A["mouth_at"] = (snx + hr * 0.1, sny + hr * 0.15)
    A.setdefault("mouth", "fang")
    _head_features(P, L, M, A)


def plan_mech(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    s = b.get("bs", 1.0)
    bw, bh = 16 * s * b.get("bw", 1.0), 13 * s * b.get("bh", 1.0)
    ll = 7 * b.get("ll", 1.0)
    bx, by = -bw / 2 + 1, -ll - bh
    hw, hh = 14 * s * b.get("hw", 1.0), 11 * s * b.get("hh", 1.0)
    hx, hy = bx + bw / 2 - hw / 2 - 1, by - hh + 1.5
    A.update(head=(hx + hw / 2, hy + hh / 2, hh * 0.62), turn=0.1, body=(bx + bw / 2, by + bh / 2, bw / 2, bh / 2),
             back=[(bx + bw * 0.3, by + 1), (bx + bw * 0.75, by + 1)], tail=(bx + bw, by + bh * 0.7),
             wing=(bx + bw * 0.6, by + bh * 0.3), eyes=L.get("eyes", "glow"), mouth=L.get("mouth", "none"))
    m = M["c1"]
    _tail(P, L, M, A)
    _back(P, L, M, A)
    P.C(bx + bw * 0.75, by + bh * 0.8, bx + bw * 0.75, -2.5, 2.6, 2.4, M["c2"], bias=FAR)
    P.B(bx + bw * 0.75 - 3.4, -4.2, 6.6, 4.2, m, r=1.2, bias=FAR)
    P.C(bx + bw, by + 3, bx + bw + 3, by + bh * 0.8, 2.2, 2.0, M["c2"], bias=FAR)
    P.B(bx + bw + 0.5, by + bh * 0.75, 5.5, 5.0, m, r=1.5, bias=FAR)
    if "antenna" in L.get("x", ()):
        pass
    pid = P.B(bx, by, bw, bh, m, r=2.5)
    A["pid"]["body"] = pid
    P.DE(bx + bw * 0.5, by + bh * 0.5, bw * 0.28, bh * 0.28, M["glowc3"], {pid})
    P.C(bx + bw * 0.25, by + bh * 0.8, bx + bw * 0.25, -2.5, 2.8, 2.6, M["c2"])
    P.B(bx + bw * 0.25 - 4.0, -4.4, 7.2, 4.4, m, r=1.2)
    hp = P.B(hx, hy, hw, hh, M[L.get("hc", "c1")], r=3.0)
    A["pid"]["head"] = hp
    P.sp.dot(P.x(hx + 1.5), P.y(hy + 1.5), (250, 250, 255))
    if "visor" in L.get("x", ()) or b.get("visor", 1):
        P.B(hx + 2, hy + hh * 0.3, hw - 4, hh * 0.42, M["visor"], r=1.5, line=True)
    P.C(bx, by + 3, bx - 3.5, by + bh * 0.8, 2.4, 2.2, M["c2"])
    P.B(bx - 7, by + bh * 0.75, 6.0, 5.4, m, r=1.5)
    A["head"] = (hx + hw / 2, hy + hh * 0.48, hh * 0.55)
    _head_features(P, L, M, A)


def plan_jelly(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    bw, bh = 13 * b.get("bw", 1.0), 11 * b.get("bh", 1.0)
    bx, by = 0.0, -31.0 * b.get("alt", 1.0)
    A.update(head=(bx, by + bh * 0.1, bh * 0.85), turn=0.1, body=(bx, by, bw, bh), float=True,
             back=[(bx - bw * 0.3, by - bh * 0.9), (bx + bw * 0.3, by - bh * 0.9)], tail=(bx + bw, by),
             wing=(bx, by - bh * 0.3))
    tm = M[L.get("tc", "c2")]
    n = b.get("tentacles", 5)
    for k in range(n):
        x0 = bx - bw * 0.7 + k * (bw * 1.4 / (n - 1))
        far = k % 2 == 1
        pts = [(x0, by + bh * 0.4, 1.6)]
        for j in range(1, 6):
            pts.append((x0 + math.sin(j * 1.3 + k) * 1.8, by + bh * 0.4 + j * 3.4 * b.get("tl", 1.0), 1.5 - j * 0.15))
        P.T(_spline(pts, 2), tm, bias=FAR * 0.6 if far else 0.0)
    _back(P, L, M, A)
    pid = P.E(bx, by, bw, bh, M["c1"], puff=0.85, bias=0.08)
    A["pid"]["body"] = A["pid"]["head"] = pid
    P.DE(bx, by + bh * 0.75, bw * 1.05, bh * 0.32, M["c2"], {pid})
    for (fx, fy) in ((-0.5, -0.45), (0.45, -0.3)):
        P.DE(bx + fx * bw, by + fy * bh, 1.6, 1.4, M["c3"], {pid})
    _head_features(P, L, M, A)


def plan_worm(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    n = b.get("seg", 4)
    r = 5.2 * b.get("r", 1.0)
    hr = 6.8 * b.get("hr", 1.0) * (1 + 0.25 * cute)
    xs = [20 - i * (r * 1.45) for i in range(n)]
    hx, hy = xs[-1] - r * 1.4, -r - hr * 0.65 - b.get("lift", 1.0) * 3
    A.update(head=(hx, hy, hr), turn=0.3, body=((xs[0] + xs[-1]) / 2, -r, (xs[0] - xs[-1]) / 2 + r, r),
             back=[(x, -2 * r) for x in xs[1::2]], tail=(xs[0] + r, -r), wing=(xs[len(xs) // 2], -r * 2))
    _back(P, L, M, A)
    for k, x in enumerate(xs):
        y = -r - math.sin(k * 1.2) * 0.8 - (k / max(1, n - 1)) * 1.5
        if b.get("legs", 1):
            P.E(x - 1, -0.9, 1.6, 1.2, M[L.get("lc", "dark")], bias=FAR)
            P.E(x - 3.5, -0.9, 1.4, 1.1, M[L.get("lc", "dark")])
        cm = M["c1"] if not ("bands" in A["pat"] and k % 2) else M[L.get("pm", "c2")]
        pid = P.E(x, y, r * (1.0 + 0.04 * k), r * (1.0 + 0.04 * k), cm, puff=0.95)
        if "spots" in A["pat"]:
            P.DE(x + r * 0.1, y - r * 0.4, r * 0.32, r * 0.28, M[L.get("pm", "c3")], {pid})
        if "belly" in A["pat"]:
            P.DE(x - r * 0.1, y + r * 0.7, r * 0.8, r * 0.38, M["c2"], {pid})
        if k == 0:
            A["pid"]["body"] = pid
    P.C(xs[-1], -r, hx + hr * 0.3, hy + hr * 0.5, r * 0.85, hr * 0.6, M["c1"])
    _prehead(P, L, M, A)
    A["pid"]["head"] = P.E(hx, hy, hr * 1.05, hr, M[L.get("hc", "c1")])
    _head_features(P, L, M, A)


def plan_snail(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    sr = 11 * b.get("sr", 1.0)
    hr = 6.5 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    hx, hy = -12.0, -12.0 - b.get("lift", 1.0) * 2
    A.update(head=(hx, hy, hr), turn=0.25, body=(-2, -4, 15, 4), tail=(14, -3),
             back=[(1, -14 - sr), (8, -10 - sr * 0.8)], wing=(4, -14))
    foot = M["ft"] if "ft" in L else M["c2"]
    P.E(-1, -3.2, 15.5, 3.4, foot, puff=0.9)
    P.E(13, -2.4, 4.0, 2.4, foot, join=True)
    for k, side in enumerate((1, -1)):
        bx_ = hx + side * hr * 0.35 + 1
        P.C(bx_, hy - hr * 0.6, bx_ + side * 2.0 + 1, hy - hr * 1.65, 0.85, 0.75, foot, bias=FAR * 0.5 if side > 0 else 0)
        P.E(bx_ + side * 2.0 + 1, hy - hr * 1.75, 1.6, 1.6, M[L.get("ac", "c3")])
    P.C(-6, -3, hx + 1, hy + 2, 4.5, 4.2, foot)
    A["pid"]["head"] = P.E(hx, hy, hr, hr * 0.95, foot)
    A["head_mat"] = foot
    _back(P, L, M, A)
    cx, cy = 4.0, -4 - sr * 0.95
    shell = P.E(cx, cy, sr, sr, M["c1"])
    A["pid"]["body"] = shell
    for k, f in enumerate((0.72, 0.44, 0.2)):
        P.DE(cx - sr * (0.08 * k), cy + sr * 0.06 * k, sr * f, sr * f, M["c2"] if k % 2 == 0 else M["c1"], {shell})
    if "moss" in L.get("x", ()):
        for (fx, fy, fr) in ((-0.5, -0.65, 0.35), (0.2, -0.85, 0.3), (0.65, -0.45, 0.28)):
            P.DE(cx + fx * sr, cy + fy * sr, fr * sr, fr * sr * 0.7, M["leaf"], {shell})
    if "crystals" in L.get("x", ()):
        pass
    _head_features(P, L, M, A)


def plan_moth(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    ws = 1.0 * b.get("ws", 1.0)
    bx, by = 0.0, -27.0 * b.get("alt", 1.0)
    hr = 5.6 * b.get("hr", 1.0) * (1 + 0.35 * cute)
    hx, hy = bx - 0.5, by - 7 - hr * 0.4
    A.update(head=(hx, hy, hr), turn=0.12, body=(bx, by, 5, 8), float=True, back=[(bx, by - 4)],
             tail=(bx + 1, by + 8), wing=(bx, by - 3))
    fw = M[L.get("wc", "c1")]
    hw = M[L.get("hw", L.get("wc", "c1"))]
    butterfly = b.get("butterfly", 0)
    for k, side in enumerate((1, -1)):
        bias = FAR if side == 1 else 0.0
        sx = side
        # forewing
        if butterfly:
            pts = [(bx, by - 3), (bx + sx * 8 * ws, by - 17 * ws), (bx + sx * 17 * ws, by - 16 * ws),
                   (bx + sx * 18 * ws, by - 8 * ws), (bx + sx * 4, by + 1)]
        else:
            pts = [(bx, by - 3), (bx + sx * 10 * ws, by - 14 * ws), (bx + sx * 19 * ws, by - 12 * ws),
                   (bx + sx * 15 * ws, by - 3 * ws), (bx + sx * 4, by + 1)]
        pid = P.G(pts, fw, bias=bias, tilt=(0.0, -0.15))
        ex, ey = bx + sx * (12 if not butterfly else 12.5) * ws, by - 10 * ws
        if "eyespots" in A["pat"] or "eyespots" in L.get("x", ()):
            P.DE(ex, ey, 3.0 * ws, 3.0 * ws, M["c3"], {pid})
            P.DE(ex, ey, 1.4 * ws, 1.4 * ws, M["dark"], {pid})
        if "bands" in A["pat"]:
            P.DC(bx + sx * 3, by - 2, bx + sx * 15 * ws, by - 13 * ws, 1.1, M["c2"], {pid})
        if "tips" in A["pat"]:
            P.DE(bx + sx * 17 * ws, by - 13 * ws, 3.5 * ws, 3.0 * ws, M["c2"], {pid})
        # hindwing
        pts = [(bx + sx * 1, by), (bx + sx * 12 * ws, by + 2 * ws), (bx + sx * 11 * ws, by + 9 * ws),
               (bx + sx * 4 * ws, by + 10 * ws)]
        if b.get("tails"):
            pts.insert(3, (bx + sx * 9 * ws, by + 16 * ws))
        pid2 = P.G(pts, hw, bias=bias - 0.08, tilt=(0.0, -0.1))
        if "spots" in A["pat"]:
            P.DE(bx + sx * 7 * ws, by + 4 * ws, 1.8, 1.8, M["c3"], {pid2})
    body = P.T([(bx, by - 4, 3.6), (bx + 0.5, by + 3, 3.2), (bx + 1, by + 9, 2.0)], M[L.get("bc", "c2")])
    A["pid"]["body"] = body
    if "rings" in A["pat"] or "bands" in A["pat"]:
        for k in range(3):
            P.DE(bx + 0.4 * k, by + 1 + k * 2.6, 3.4, 0.55, M["dark"], {body})
    _prehead(P, L, M, A)
    A["pid"]["head"] = P.E(hx, hy, hr * 1.02, hr * 0.95, M[L.get("hc", "c2")])
    A["head_mat"] = M[L.get("hc", "c2")]
    for side in (-1, 1):
        bx_ = hx + side * hr * 0.4
        if b.get("feather_ant", 1):
            pts = [(bx_, hy - hr * 0.7), (bx_ + side * 5, hy - hr * 1.6), (bx_ + side * 6.5, hy - hr * 1.3),
                   (bx_ + side * 1.4, hy - hr * 0.6)]
            P.G(pts, M[L.get("ac", "dark")], bevel=False)
        else:
            P.T([(bx_, hy - hr * 0.7, 0.7), (bx_ + side * 4, hy - hr * 1.7, 0.6)], M["dark"])
            P.E(bx_ + side * 4, hy - hr * 1.75, 1.2, 1.2, M[L.get("ac", "dark")])
    _head_features(P, L, M, A)


def _spider(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    ab = 9.5 * b.get("ab", 1.0)
    ax, ay = 8.0, -(6 + ab * 0.85)
    cr = ab * 0.62 * (1 + 0.25 * cute)
    cx, cy = ax - ab * 1.15, ay + ab * 0.35
    A.update(head=(cx, cy, cr), turn=0.25, body=(ax, ay, ab, ab * 0.85),
             back=[(ax - ab * 0.3, ay - ab * 0.8), (ax + ab * 0.3, ay - ab * 0.75)], tail=(ax + ab, ay),
             wing=(ax, ay - ab * 0.5), eyes=L.get("eyes", "round"), blush=False)
    lm = M[L.get("lc", "c1")]
    kn = b.get("knee", 1.0)
    for k in range(4):
        rx_ = cx + 1 + k * 1.2
        P.T([(rx_, cy, 1.0), (rx_ + 4 + k * 2.5, cy - 7 * kn - (k % 2) * 1.5, 0.9), (rx_ + 7 + k * 3.2, -0.6, 0.75)], lm,
            bias=FAR)
    _back(P, L, M, A)
    pid = P.E(ax, ay, ab, ab * 0.85, M[L.get("abc", "c1")], rot=-0.2)
    A["pid"]["body"] = pid
    if "spots" in A["pat"] or "mark" in A["pat"]:
        P.DE(ax + ab * 0.15, ay - ab * 0.2, ab * 0.32, ab * 0.26, M[L.get("pm", "c2")], {pid})
        P.DE(ax + ab * 0.5, ay + ab * 0.1, ab * 0.18, ab * 0.15, M[L.get("pm", "c2")], {pid})
    if "stripes" in A["pat"]:
        for k in range(3):
            P.DE(ax - ab * 0.2 + k * ab * 0.4, ay, ab * 0.1, ab * 0.8, M[L.get("pm", "c2")], {pid}, rot=-0.3)
    _prehead(P, L, M, A)
    A["pid"]["head"] = P.E(cx, cy, cr * 1.05, cr * 0.95, M[L.get("hc", "c1")])
    if b.get("fangs", 1):
        for k in (-1, 1):
            _spike(P, M[L.get("fc", "c3")], cx - cr * 0.35 + k * 1.4, cy + cr * 0.75, cr * 0.5, math.pi / 2 + 0.2 * k,
                   width=0.7)
    A["mouth"] = "none"
    for k in range(4):
        rx_ = cx + k * 1.3 - 0.5
        P.T([(rx_, cy + 1, 1.05), (rx_ - 3 - k * 0.4 + (k - 1.5) * 2.5, cy - 6 * kn - (k % 2) * 1.6, 0.95),
             (rx_ - 6 + (k - 1.5) * 4.5, -0.6, 0.8)], lm)
    _head_features(P, L, M, A)
    if b.get("extra_eyes", 1):
        hx, hy, hr = A["head"]
        for k in (-1, 1):
            P.sp.dot(P.x(hx - hr * 0.1 + k * hr * 0.55), P.y(hy - hr * 0.62), (230, 40, 60))


def _mantis(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    hr = 5.2 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    ax, ay = 8.0, -11.0
    tx0, ty0, tx1, ty1 = -1.0, -9.5, -4.5, -22.0
    hx, hy = tx1 - 1.5, ty1 - hr * 0.6
    A.update(head=(hx, hy, hr), turn=0.2, body=(ax, ay, 10, 4.5), back=[(ax - 3, ay - 4), (ax + 4, ay - 4)],
             tail=(ax + 10, ay - 3), wing=(ax - 4, ay - 4), eyes=L.get("eyes", "round"),
             eyes_at=[(hx - hr * 0.62, hy - hr * 0.15), (hx + hr * 0.55, hy - hr * 0.2)], es=1.1, blush=False,
             mouth_at=(hx - hr * 0.1, hy + hr * 0.45), mouth=L.get("mouth", "tiny"))
    m = M["c1"]
    lm = M[L.get("lc", "c1")]
    for x0, x1 in ((tx0 + 2, tx0 + 6), (ax - 2, ax + 3)):
        P.T([(x0, ay + 2, 0.9), (x1, ay - 3, 0.85), (x1 + 2.5, -0.6, 0.75)], lm, bias=FAR)
    _back(P, L, M, A)
    pid = P.E(ax, ay, 10.5, 4.6, m, rot=-0.28)
    A["pid"]["body"] = pid
    if "bands" in A["pat"] or "stripes" in A["pat"]:
        for k in range(3):
            P.DE(ax - 2 + k * 3.5, ay - 1 - k, 0.6, 4.6, M[L.get("pm", "c2")], {pid}, rot=-0.3)
    if "folded" in L.get("x", ()):
        P.DE(ax - 1, ay - 2, 9, 2.6, M[L.get("wc", "c2")], {pid}, rot=-0.3)
    for x0, x1 in ((tx0, tx0 - 4), (ax - 4, ax - 7)):
        P.T([(x0, ay + 2, 1.0), (x1, ay - 3, 0.95), (x1 - 2, -0.6, 0.8)], lm)
    P.T([(tx0, ty0, 2.8), (tx1, ty1, 2.2)], m)
    P.C(tx1 + 1, ty1 + 4, tx1 + 4, ty1 + 2, 1.5, 1.3, m, bias=FAR)
    _spike(P, M[L.get("sc", "c3")], tx1 + 4, ty1 + 2, 9, -1.15, width=0.32, bias=FAR, tilt=(-0.4, -0.4))
    _prehead(P, L, M, A)
    hp = P.G([(hx - hr * 1.15, hy - hr * 0.45), (hx + hr * 1.1, hy - hr * 0.55), (hx + hr * 0.3, hy + hr * 0.85),
              (hx - hr * 0.35, hy + hr * 0.85)], M[L.get("hc", "c1")], tilt=(0.0, -0.2))
    A["pid"]["head"] = hp
    P.T([(tx1 - 0.5, ty1 + 3.5, 1.6), (tx1 - 5.5, ty1 + 6.5, 1.4)], m)
    _spike(P, M[L.get("sc", "c3")], tx1 - 5.5, ty1 + 6.5, 11, -1.85, width=0.3, tilt=(-0.4, -0.4))
    for k in (-1, 1):
        P.T([(hx + k * hr * 0.3, hy - hr * 0.5, 0.6), (hx + k * hr * 0.9 + 2, hy - hr * 1.9, 0.55)], M["dark"])
    _head_features(P, L, M, A)


def plan_bug(P, L, M, A):
    b, cute = L.get("b", {}), A["cute"]
    kind = b.get("kind", "beetle")
    if kind == "spider":
        return _spider(P, L, M, A)
    if kind == "mantis":
        return _mantis(P, L, M, A)
    ab = 9.5 * b.get("ab", 1.0)
    hr = 5.8 * b.get("hr", 1.0) * (1 + 0.35 * cute)
    ll = 4.5 * b.get("ll", 1.0)
    ax, ay = 8.0, -(ll + ab * 0.72)
    if kind == "spider":
        ab *= 1.15
        ax, ay = 9.0, -(ll + ab * 0.85)
    tx, ty = ax - ab * 0.95, ay + ab * 0.15
    tr = ab * 0.48
    hx, hy = tx - tr * 0.9 - hr * 0.55, ty - hr * 0.35 - b.get("lift", 0.0) * 4
    if kind == "mantis":
        hx, hy = tx - tr * 0.4, ty - tr - hr * 1.2
    A.update(head=(hx, hy, hr), turn=0.3, body=(ax, ay, ab, ab * 0.72),
             back=[(ax - ab * 0.4, ay - ab * 0.65), (ax + ab * 0.2, ay - ab * 0.7)], tail=(ax + ab * 0.9, ay),
             wing=(ax - ab * 0.2, ay - ab * 0.5), eyes=L.get("eyes", "bug" if cute < 0.5 else "round"))
    lm = M[L.get("lc", "dark")]
    nlegs = 4 if kind == "spider" else 3
    # far legs
    for k in range(nlegs):
        x0 = tx + k * 3.2 - 1
        P.T([(x0 + 1.5, ty, 0.9), (x0 + 4.5, ty - 4.5 * b.get("knee", 1.0), 0.85), (x0 + 6.5, -0.6, 0.8)], lm, bias=FAR)
    if L.get("tail"):
        _tail(P, L, M, A)
    _back(P, L, M, A)
    am = M[L.get("abc", "c1")]
    pid = P.E(ax, ay, ab, ab * 0.72, am, rot=-0.12)
    A["pid"]["body"] = pid
    if "stripes" in A["pat"] or "bands" in A["pat"]:
        for k in range(3):
            P.DE(ax - ab * 0.1 + k * ab * 0.35, ay, ab * 0.09, ab * 0.75, M[L.get("pm", "c2")], {pid}, rot=-0.2)
    if "spots" in A["pat"]:
        for (fx, fy) in ((-0.25, -0.35), (0.3, -0.4), (0.05, 0.05), (0.55, 0.05)):
            P.DE(ax + fx * ab, ay + fy * ab, ab * 0.15, ab * 0.13, M[L.get("pm", "c2")], {pid})
    if "shell" in L.get("x", ()) or kind == "beetle":
        P.DC(ax - ab * 0.3, ay - ab * 0.68, ax + ab * 0.55, ay + ab * 0.2, 0.45, M["dark"], {pid}, tone=-0.5)
    if kind == "mantis":
        P.C(tx + tr * 0.4, ty, hx + hr * 0.4, hy + hr * 0.6, tr * 0.75, hr * 0.5, M["c1"])
    else:
        P.E(tx, ty, tr, tr * 0.9, M["c1"])
    _prehead(P, L, M, A)
    hp = P.E(hx, hy, hr, hr * 0.95, M[L.get("hc", "c1")])
    A["pid"]["head"] = hp
    if b.get("mandibles", 0):
        for k in (-1, 1):
            _spike(P, M["dark"], hx - hr * 0.6, hy + hr * 0.55 + k * 0.8, hr * 0.75, math.pi + 0.5 * k, width=0.55)
    if b.get("horn"):
        hl = b["horn"]
        pts = [(hx - hr * 0.3, hy - hr * 0.6), (hx - hr * 0.9, hy - hr * (1.1 + hl)), (hx - hr * (1.6 + 0.5 * hl), hy - hr * (1.5 + hl)),
               (hx - hr * 1.0, hy - hr * (0.95 + hl * 0.6)), (hx - hr * 0.85, hy - hr * 0.3)]
        P.G(pts, M[L.get("horn_c", "c3")], tilt=(-0.3, -0.3), cone=True)
    if not ("eyes_at" in A):
        A["eye_dy"] = -0.1
    # near legs
    for k in range(nlegs):
        x0 = tx + k * 3.4 - 2
        P.T([(x0 + 1, ty + 1, 1.0), (x0 - 1.5, ty - 3.5 * b.get("knee", 1.0), 0.95), (x0 - 3.0, -0.6, 0.85)], lm)
    if kind == "mantis" or b.get("scythes"):
        for k, side in enumerate((1, -1)):
            P.T([(tx - 1, ty - 1, 1.2), (tx - 5, ty - 6, 1.1)], M["c1"], bias=FAR if side > 0 else 0.0)
            _spike(P, M[L.get("sc", "c3")], tx - 5, ty - 6, 10, 1.3 + 0.3 * side, width=0.3, tilt=(-0.4, -0.4),
                   bias=FAR if side > 0 else 0.0)
    if b.get("pincers"):
        for k, side in enumerate((1, -1)):
            cx_, cy_ = hx - hr * 1.1, hy + hr * 0.4 + side * 2.5
            P.C(hx - hr * 0.4, hy + hr * 0.5, cx_, cy_, 1.3, 1.2, M["c1"], bias=FAR if side > 0 else 0.0)
            P.E(cx_ - 2, cy_, 3.0, 2.2, M["c1"], bias=FAR if side > 0 else 0.0)
            P.G([(cx_ - 3, cy_ - 1), (cx_ - 6.5, cy_ - 3), (cx_ - 4.5, cy_ + 0.5)], M["c1"], join=True)
    _head_features(P, L, M, A)


def plan_flyer(P, L, M, A):
    """Hovering creatures with big wings (bats, little dragons in flight)."""
    b, cute = L.get("b", {}), A["cute"]
    bw, bh = 8 * b.get("bw", 1.0), 8.5 * b.get("bh", 1.0)
    bx, by = 0.0, -27.0 * b.get("alt", 1.0)
    hr = 7.5 * b.get("hr", 1.0) * (1 + 0.3 * cute)
    hx, hy = bx - 0.5, by - bh * 0.6 - hr * 0.45
    if b.get("headless"):
        hx, hy, hr = bx, by, bw * 0.95
    A.update(head=(hx, hy, hr), turn=0.12, body=(bx, by, bw, bh), float=True, wing=(bx, by - bh * 0.25),
             back=[(bx, by - bh * 0.8)], tail=(bx + bw * 0.5, by + bh * 0.8), ws=1.3 * b.get("ws", 1.0))
    if "wings_bat" not in L.get("x", ()) and "wings_feather" not in L.get("x", ()):
        L = dict(L, x=tuple(L.get("x", ())) + ("wings_bat",))
    _tail(P, L, M, A)
    _back(P, L, M, A)
    for k, side in enumerate((1, -1)):
        P.C(bx + side * bw * 0.35, by + bh * 0.6, bx + side * bw * 0.45, by + bh * 1.25, 1.1, 0.9, M["dark"],
            bias=FAR if side > 0 else 0.0)
    pid = P.E(bx, by, bw, bh, M["c1"], puff=0.92)
    A["pid"]["body"] = pid
    _pattern_body(P, L, M, A)
    if b.get("headless"):
        A["pid"]["head"] = pid
        _prehead(P, L, M, A)
    else:
        _prehead(P, L, M, A)
        A["pid"]["head"] = P.E(hx, hy, hr * 1.04, hr * 0.96, M[L.get("hc", "c1")])
    _head_features(P, L, M, A)


def plan_star(P, L, M, A):
    """A plump five-pointed star standing on two points (or floating)."""
    b, cute = L.get("b", {}), A["cute"]
    R = 14.0 * b.get("r", 1.0)
    ri = R * (0.58 if cute > 0.4 else 0.5)
    fl = L.get("float") or b.get("float")
    cx, cy = 0.0, -(R * 0.81 + 0.6) - (12 if fl else 0)
    ta = b.get("spin", -0.12)
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5 + ta
        rr = R if k % 2 == 0 else ri
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    A.update(head=(cx, cy + R * 0.06, R * 0.44), turn=0.0, body=(cx, cy, R * 0.6, R * 0.6), float=bool(fl),
             tail=(cx + R * 0.7, cy), back=[(cx - R * 0.3, cy - R * 0.6), (cx + R * 0.3, cy - R * 0.6)],
             wing=(cx + R * 0.3, cy - R * 0.4), mouth_at=(cx, cy + R * 0.3))
    _back(P, L, M, A)
    pid = P.G(pts, M["c1"], tilt=(-0.25, -0.35))
    A["pid"]["body"] = A["pid"]["head"] = pid
    inner = [(cx + (x - cx) * 0.62, cy + (y - cy) * 0.62) for x, y in pts]
    P.DG(inner, M["c2"], {pid})
    if "spots" in A["pat"]:
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5 + ta
            P.DE(cx + math.cos(a) * R * 0.74, cy + math.sin(a) * R * 0.74, 1.2, 1.2, M["c3"], {pid})
    _prehead(P, L, M, A)
    _head_features(P, L, M, A)


PLANS = {
    "quad": plan_quad, "biped": plan_biped, "bird": plan_bird, "serpent": plan_serpent, "fish": plan_fish,
    "blob": plan_blob, "golem": plan_golem, "wisp": plan_wisp, "plant": plan_plant, "turtle": plan_turtle,
    "crab": plan_crab, "frog": plan_frog, "dragon": plan_dragon, "mech": plan_mech, "jelly": plan_jelly,
    "worm": plan_worm, "snail": plan_snail, "moth": plan_moth, "bug": plan_bug, "flyer": plan_flyer,
    "star": plan_star,
}
FLOATERS = {"fish", "wisp", "jelly", "moth", "flyer"}


# ---------------------------------------------------------------------------
class _Mats(dict):
    """Material table; a raw (r, g, b) colour used as a key becomes a material on demand."""

    def __init__(self, sp, *a):
        super().__init__(*a)
        self.sp = sp

    def __missing__(self, key):
        if isinstance(key, (tuple, list)) and len(key) >= 3:
            m = self.sp.material(tuple(int(v) for v in key[:3]))
            self[tuple(key)] = m
            return m
        raise KeyError(key)


def _materials(sp, L):
    c1 = tuple(L["c1"])
    c2 = tuple(L.get("c2") or shade(c1, 1.3))
    c3 = tuple(L.get("c3") or (240, 200, 80))
    M = _Mats(sp, {
        "c1": sp.material(c1), "c2": sp.material(c2), "c3": sp.material(c3),
        "dark": sp.material(_mix(shade(c1, 0.42), (40, 30, 56), 0.5)),
        "ivory": sp.material((238, 228, 204)), "white": sp.material((244, 244, 250)),
        "pink": sp.material(L.get("pink", (246, 152, 172))), "gold": sp.material((250, 206, 84)),
        "leaf": sp.material((104, 184, 76)), "leafd": sp.material((70, 130, 60)),
        "bark": sp.material((132, 94, 62)), "root": sp.material(L.get("root", (150, 110, 74))),
        "gill": sp.material(shade(c2, 0.82)), "cloud": sp.material((246, 248, 255)),
        "glass": sp.material(L.get("glass", (214, 236, 255))),
        "visor": sp.material(L.get("visor_c", (90, 230, 255)), glow=True),
        "halo": sp.material((255, 236, 150), glow=True),
        "glowc3": sp.material(c3, glow=True),
        "fire": [sp.material(L.get("fire1", (246, 98, 40)), glow=True),
                 sp.material(L.get("fire2", (255, 168, 54)), glow=True),
                 sp.material(L.get("fire3", (255, 236, 150)), glow=True)],
    })
    if L.get("glow1"):
        M["c1"] = sp.material(c1, glow=True)
    for k in ("sk", "ft", "ex1", "ex2"):
        if L.get(k):
            M[k] = sp.material(tuple(L[k]))
    return M


def render_look(L):
    """Draw a look spec into a 64x64 surface."""
    plan = L.get("plan", "blob")
    size = L.get("size", 0.8)
    cute = L.get("cute")
    if cute is None:
        cute = max(0.0, min(1.0, (0.80 - size) / 0.24))
    floating = plan in FLOATERS or L.get("float")
    sp = Sprite(floor=W if floating else GY)
    P = Painter(sp, size)
    M = _materials(sp, L)
    pat = L.get("pat") or ()
    if isinstance(pat, str):
        pat = (pat,)
    A = {"cute": float(cute), "pid": {}, "pat": tuple(pat)}
    PLANS[plan](P, L, M, A)
    _face(sp, P, L, M, A)
    _top(P, L, M, A, sp)
    A["float"] = bool(floating or A.get("float"))
    return sp.render(), A


# ---------------------------------------------------------------------------
# public API
def _species_look(species):
    from .data.species import SPECIES
    return SPECIES[species]["look"]


def creature_canvas(species):
    key = ("canvas", species)
    if key not in _cache:
        img, A = render_look(_species_look(species))
        _cache[key] = img
        _cache[("anchor", species)] = A
    return _cache[key]


def footprint(species):
    """(centre x, feet y, width) as fractions of the sprite, plus whether it floats."""
    key = ("foot", species)
    if key not in _cache:
        img = creature_canvas(species)
        A = _cache[("anchor", species)]
        m = pygame.mask.from_surface(img, 10)
        rects = m.get_bounding_rects()
        r = rects[0].unionall(rects[1:]) if rects else pygame.Rect(0, 0, W, W)
        feet = (r.bottom if A["float"] else GY + 1) / W
        _cache[key] = (r.centerx / W, feet, r.w / W, A["float"])
    return _cache[key]


def _resize(img, size):
    w = img.get_width()
    if size == w:
        return img
    if size % w == 0:
        return pygame.transform.scale(img, (size, size))
    if size < w and w % size == 0:
        return pygame.transform.scale(img, (size, size))
    f = -(-size // w)
    big = pygame.transform.scale(img, (w * f, w * f))
    return pygame.transform.smoothscale(big, (size, size))


def creature(species, size=256, flip=False, silhouette=False):
    key = ("cr", species, size, flip, silhouette)
    if key not in _cache:
        img = _resize(creature_canvas(species), size)
        if flip:
            img = pygame.transform.flip(img, True, False)
        if silhouette:
            m = pygame.mask.from_surface(img)
            img = m.to_surface(setcolor=(40, 40, 56, 255), unsetcolor=(0, 0, 0, 0))
        _cache[key] = img
    return _cache[key]


def creature_icon(species, size=64, max_f=None, bottom=False):
    """Menu portrait: the sprite cropped to its pixels and scaled by a whole number so it fills
    a size x size box and stays crisp (small Wildlings no longer look tiny in lists).
    max_f caps the zoom for big views; bottom=True stands it on the box's lower edge."""
    key = ("icon", species, size, max_f, bottom)
    if key not in _cache:
        img = creature_canvas(species)
        rects = pygame.mask.from_surface(img, 10).get_bounding_rects()
        r = rects[0].unionall(rects[1:]) if rects else pygame.Rect(0, 0, W, W)
        side = max(r.w, r.h) + 2
        sq = pygame.Rect(0, 0, side, side)
        sq.center = r.center
        crop = pygame.Surface((side, side), pygame.SRCALPHA)
        crop.blit(img, (0, 0), sq)
        f = max(1, size // side)
        if max_f:
            f = min(f, max_f)
        out = pygame.transform.scale(crop, (side * f, side * f))
        if side * f < size * 0.7 and not max_f:   # tiny result: a smooth final step fills the box
            out = _resize(crop, size)
        canvas = pygame.Surface((size, size), pygame.SRCALPHA)
        if bottom:
            m = pygame.mask.from_surface(out, 10).get_bounding_rects()
            body = m[0].unionall(m[1:]) if m else out.get_rect()
            canvas.blit(out, (size // 2 - body.centerx, size - body.bottom))
        else:
            canvas.blit(out, out.get_rect(center=(size // 2, size // 2)))
        _cache[key] = canvas
    return _cache[key]


def white_silhouette(species, size=256, flip=False):
    key = ("crw", species, size, flip)
    if key not in _cache:
        img = creature(species, size, flip)
        m = pygame.mask.from_surface(img)
        _cache[key] = m.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
    return _cache[key]


def warm(species_list):
    """Render sprites ahead of time (used while a battle intro flashes)."""
    for sp in species_list:
        creature_canvas(sp)
