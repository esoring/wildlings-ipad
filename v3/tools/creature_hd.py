"""Wildlings in high resolution, part 1: painter with movable parts, faces and shared features (build time only).

A creature is placed in local units: x right, y down, origin on the ground below it. Movable parts are drawn inside
"bones" (head, tail, wings, legs, arms, ears); a pose turns, shifts or stretches them, so every animation frame is a
fresh drawing. The body plans are in creature_plans.py, the animations in creature_poses.py.
"""
import math
from contextlib import contextmanager

import hd
from hd import FAR, OUTLINE, mix, shade, spline

CW, CH = 112, 94                # canvas in design units
GX, GY = 58.0, 82.0             # ground point


def _lum(c):
    return c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11


class Painter:
    def __init__(self, sp, s, pose):
        self.sp, self.pose, self.size = sp, pose, s
        self.m = (s, 0.0, 0.0, s, GX, GY)
        self.ang = 0.0
        self.t = pose.get("t", 0.0)
        self.wave = None
        self.skin = "smooth"

    # -- coordinates ---------------------------------------------------------
    def xy(self, x, y):
        a, b, c, d, e, f = self.m
        return a * x + c * y + e, b * x + d * y + f

    def px(self, x, y):
        """Position in pixels, for eyes and other inks."""
        X, Y = self.xy(x, y)
        return X * self.sp.S, Y * self.sp.S

    def sc(self):
        a, b, c, d, _, _ = self.m
        return math.hypot(a, b), math.hypot(c, d)

    def r(self, v):
        a, b, c, d, _, _ = self.m
        return v * math.sqrt(abs(a * d - b * c))

    @contextmanager
    def bone(self, name, px, py):
        b = self.pose.get(name)
        if not b:
            yield
            return
        old = (self.m, self.ang)
        rot, sx, sy = b.get("rot", 0.0), b.get("sx", 1.0), b.get("sy", 1.0)
        ca, sa = math.cos(rot), math.sin(rot)
        a1, b1, c1, d1 = ca * sx, sa * sx, -sa * sy, ca * sy
        ex = px + b.get("dx", 0.0) - (a1 * px + c1 * py)
        ey = py + b.get("dy", 0.0) - (b1 * px + d1 * py)
        a, bb, c, d, e, f = self.m
        self.m = (a * a1 + c * b1, bb * a1 + d * b1, a * c1 + c * d1, bb * c1 + d * d1, a * ex + c * ey + e, bb * ex + d * ey + f)
        self.ang += rot
        yield
        self.m, self.ang = old

    def melt(self, x, y, r0, r1):
        """Blend area for limbs that grow out of the body."""
        X, Y = self.xy(x, y)
        return (X, Y, self.r(r0), self.r(r1))

    # -- shapes ------------------------------------------------------------------
    def E(self, cx, cy, rx, ry, m, rot=0.0, **kw):
        x, y = self.xy(cx, cy)
        sx, sy = self.sc()
        return self.sp.ell(x, y, rx * sx, ry * sy, m, rot=rot + self.ang, **kw)

    def C(self, x1, y1, x2, y2, r1, r2, m, **kw):
        a, b = self.xy(x1, y1)
        c, d = self.xy(x2, y2)
        return self.sp.cap(a, b, c, d, self.r(r1), self.r(r2), m, **kw)

    def waved(self, pts):
        if not self.wave or len(pts) < 3:
            return pts
        amp, ph = self.wave
        n = len(pts) - 1
        out = []
        for i, q in enumerate(pts):
            j = min(i, n - 1)
            dx, dy = pts[j + 1][0] - pts[j][0], pts[j + 1][1] - pts[j][1]
            ln = math.hypot(dx, dy) or 1.0
            k = (i / n) ** 1.3 * amp * math.sin(ph - 2.4 * i / n)
            out.append((q[0] - dy / ln * k, q[1] + dx / ln * k) + tuple(q[2:]))
        return out

    def T(self, pts, m, smooth=0, **kw):
        pts = self.waved(pts)
        if smooth:
            pts = spline(pts, smooth)
        return self.sp.chain([self.xy(q[0], q[1]) + (self.r(q[2]),) for q in pts], m, **kw)

    def G(self, pts, m, curve=False, **kw):
        if curve:
            pts = spline(pts, 5, closed=True)
        ax = kw.pop("axis", None)
        return self.sp.poly([self.xy(a, b) for a, b in pts], m, axis=None if ax is None else ax + self.ang, **kw)

    def B(self, x, y, w, h, m, r=1.5, e=2.4, **kw):
        cx, cy = self.xy(x + w / 2, y + h / 2)
        sx, sy = self.sc()
        w, h = w * sx, h * sy
        return self.sp.box(cx - w / 2, cy - h / 2, w, h, m, r=self.r(r), e=self.r(e), rot=self.ang, **kw)

    def DE(self, cx, cy, rx, ry, m, parts=None, rot=0.0, **kw):
        x, y = self.xy(cx, cy)
        sx, sy = self.sc()
        if m is not None and self.skin == "fur" and "rag" not in kw:
            kw["rag"] = 0.16
        self.sp.dell(x, y, rx * sx, ry * sy, m, parts, rot=rot + self.ang, **kw)

    def DG(self, pts, m, parts=None, **kw):
        self.sp.dpoly([self.xy(a, b) for a, b in pts], m, parts, **kw)

    def DC(self, x1, y1, x2, y2, r, m, parts=None, r2=None, **kw):
        a, b = self.xy(x1, y1)
        c, d = self.xy(x2, y2)
        self.sp.dcap(a, b, c, d, self.r(r), m, parts, r2=None if r2 is None else self.r(r2), **kw)

    def DL(self, pts, r, m=None, parts=None, tone=-1.0):
        self.sp.dline([self.xy(a, b) for a, b in pts], self.r(r), m, parts, tone)

    def soft(self, cx, cy, rx, ry, tone, parts=None, rot=0.0):
        """Gentle shading: a dimple (negative) or a swelling (positive)."""
        x, y = self.xy(cx, cy)
        sx, sy = self.sc()
        self.sp.dell(x, y, rx * sx, ry * sy, None, parts, rot=rot + self.ang, tone=tone, soft=True)


# ---------------------------------------------------------------------------
# faces
def _arc(cx, cy, rx, ry, a0, a1, rot=0.0, n=9):
    ca, sa = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / (n - 1)
        x, y = math.cos(a) * rx, math.sin(a) * ry
        out.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return out


def _lid(sp, cx, cy, rx, ry, yl, yr, line, wd=1.0):
    """Cut the eye above a slanted line (left height, right height, as fractions of ry) and draw the lid line."""
    if sp.dry:
        return
    import numpy as np
    a, b = max(0, int(cx - rx - 3)), min(sp.W, int(cx + rx + 4))
    c, d = max(0, int(cy - ry - 4)), min(sp.H, int(cy + ry + 4))
    X, Y = np.arange(a, b)[None, :] + 0.5, np.arange(c, d)[:, None] + 0.5
    e = ((X - cx) / (rx + 1.2)) ** 2 + ((Y - cy) / (ry + 1.2)) ** 2 <= 1
    f = np.clip((X - (cx - rx)) / (2 * rx), -0.12, 1.12)
    yy = cy + ry * (yl + (yr - yl) * f)
    o = sp.over[c:d, a:b]
    o[e & (Y < yy)] = 0
    wide = np.abs((X - cx) / (rx + 1.6)) <= 1
    o[wide & (np.abs(Y - yy) <= wd) & (((X - cx) / (rx + 2.2)) ** 2 + ((Y - cy) / (ry + 2.0)) ** 2 <= 1)] = line


def _eye(sp, cx, cy, w, h, style, st, ink, inner, rot):
    cx, cy = round(cx * 2) / 2, round(cy * 2) / 2
    rx, ry = max(1.6, w / 2), max(2.0, h / 2)
    lw = max(1.3, min(2.4, h * 0.11))
    K, W = ink["K"], ink["W"]
    if st == "closed":
        sp.iline(_arc(cx, cy, rx * 1.02, ry * 0.42, 0.12, math.pi - 0.12, rot), lw, K)
        return
    if st == "happy":
        sp.iline(_arc(cx, cy + ry * 0.35, rx * 1.02, ry * 0.75, math.pi + 0.25, 2 * math.pi - 0.25, rot), lw + 0.3, K)
        return
    if st == "hurt":
        s = -1 if inner > 0 else 1
        for k in (-1, 1):
            sp.iline([(cx + s * rx * 0.9, cy + k * ry * 0.55), (cx - s * rx * 0.75, cy)], lw + 0.2, K)
        return
    if style == "glow":
        sp.iell(cx, cy, rx, ry, ink["i"], rot)
        sp.iell(cx, cy, rx - 1.2, ry - 1.2, ink["I"], rot)
        sp.iell(cx, cy - ry * 0.05, rx * 0.58, ry * 0.62, ink["L"], rot)
        sp.iell(cx, cy - ry * 0.12, rx * 0.30, ry * 0.36, W, rot)
    elif style == "bug":
        sp.iell(cx, cy, rx * 1.12, ry, K, rot)
        sp.iell(cx, cy + ry * 0.12, rx * 1.12 - 1.2, ry - 1.3, ink["i"], rot)
        sp.iell(cx + rx * 0.1, cy + ry * 0.42, rx * 0.72, ry * 0.42, ink["I"], rot)
        n = max(2, int(rx / 2))
        for j in range(-n, n + 1):
            for i in range(-n, n + 1):
                x, y = cx + (i + (j % 2) * 0.5) * 2.6, cy + j * 2.3
                if ((x - cx) / (rx * 1.12 - 1.8)) ** 2 + ((y - cy) / (ry - 1.8)) ** 2 < 1 and (i + j) % 2 == 0:
                    sp.iell(x, y, 0.6, 0.6, K)
        sp.iell(cx - rx * 0.36, cy - ry * 0.42, max(1.0, rx * 0.30), max(1.0, ry * 0.22), W, rot)
    elif style == "dot":
        sp.iell(cx, cy, max(1.4, rx * 0.62), max(1.8, ry * 0.7), K, rot)
        sp.iell(cx - rx * 0.16, cy - ry * 0.26, max(0.7, rx * 0.2), max(0.8, ry * 0.2), W, rot)
    elif style == "sclera":
        sp.iell(cx, cy, rx * 1.08, ry, K, rot)
        sp.iell(cx, cy + 0.3, rx * 1.08 - 1.2, ry - 1.3, ink["S"], rot)
        ix = cx - rx * 0.22
        sp.iell(ix, cy + ry * 0.04, rx * 0.66, ry * 0.68, ink["i"], rot)
        sp.iell(ix, cy + ry * 0.24, rx * 0.52, ry * 0.42, ink["I"], rot)
        sp.iell(ix, cy + ry * 0.02, rx * 0.34, ry * 0.40, K, rot)
        sp.iell(ix - rx * 0.24, cy - ry * 0.30, max(0.9, rx * 0.24), max(1.0, ry * 0.22), W, rot)
    else:
        fierce = style == "fierce"
        sp.iell(cx, cy, rx, ry, K, rot)
        sp.iell(cx, cy + ry * 0.10, rx - 1.2, ry - 1.3, ink["i"], rot)
        sp.iell(cx, cy + ry * 0.32, (rx - 1.2) * 0.94, (ry - 1.3) * 0.68, ink["I"], rot)
        sp.iell(cx, cy + ry * 0.60, rx * 0.52, ry * 0.24, ink["L"], rot)
        if fierce:
            sp.iell(cx, cy + ry * 0.10, max(0.9, rx * 0.26), ry * 0.52, K, rot)
        else:
            sp.iell(cx, cy - ry * 0.02, rx * 0.46, ry * 0.50, K, rot)
        sp.iell(cx - rx * 0.32, cy - ry * (0.18 if fierce else 0.42), max(1.1, rx * (0.26 if fierce else 0.35)),
                max(1.1, ry * (0.20 if fierce else 0.27)), W, rot)
        if h > 8:
            sp.iell(cx + rx * 0.38, cy + ry * 0.40, max(0.8, rx * 0.16), max(0.8, ry * 0.12), W, rot)
    # lids
    if st == "half":
        _lid(sp, cx, cy, rx, ry, 0.02, 0.02, K, lw * 0.6)
    elif st == "angry" or style == "fierce":
        d = 0.10 if st == "angry" else 0.0
        a, b = -0.78 + d, -0.10 + d
        _lid(sp, cx, cy, rx, ry, a if inner > 0 else b, b if inner > 0 else a, K, lw * 0.75)
    elif style == "calm":
        _lid(sp, cx, cy, rx, ry, -0.42, -0.42, K, lw * 0.6)
    elif style == "sleepy":
        _lid(sp, cx, cy, rx, ry, -0.05, -0.05, K, lw * 0.6)
    else:
        sp.iline(_arc(cx, cy, rx + 0.4, ry + 0.2, math.pi * 1.10, math.pi * 1.90, rot), lw, K)


def _mouth(sp, cx, cy, m, style, st, ink, rot):
    """m: half width of a small mouth in pixels."""
    ca, sa = math.cos(rot), math.sin(rot)

    def q(pts):
        return [(cx + x * m * ca - y * m * sa, cy + x * m * sa + y * m * ca) for x, y in pts]

    L, D, G, W = ink["ml"], ink["md"], ink["mt"], ink["W"]
    lw = max(1.2, min(2.0, m * 0.24))
    teeth = style in ("fang", "fangs", "grin", "roar")
    if st in ("open", "roar"):
        k = 1.35 if st == "roar" else 1.0
        w, h = 1.05 * k, 1.25 * k
        pts = [(-w, -0.30), (-w * 0.92, 0.35 * k), (-w * 0.45, h * 0.86), (0, h), (w * 0.45, h * 0.86), (w * 0.92, 0.35 * k), (w, -0.30),
               (0, -0.12)]
        o = [(x * (1 + 0.9 / m), y + (0.9 / m if y > 0 else -0.9 / m)) for x, y in pts]
        sp.ipoly(q(spline(o, 4, closed=True)), L)
        sp.ipoly(q(spline(pts, 4, closed=True)), D)
        sp.iell(cx - h * 0.62 * m * sa, cy + h * 0.62 * m * ca, m * w * 0.55, m * h * 0.30, G, rot)
        if teeth or st == "roar" and style != "o":
            for s in (-1, 1):
                sp.ipoly(q([(s * w * 0.72, -0.20), (s * w * 0.38, -0.16), (s * w * 0.55, 0.42 * k)]), W)
        return
    if style == "open":
        _mouth(sp, cx, cy, m * 0.9, "smile", "open", ink, rot)
        return
    if style == "openS":
        _mouth(sp, cx, cy, m * 0.65, "smile", "open", ink, rot)
        return
    if style == "cat":
        sp.iline(q([(-0.95, -0.05), (-0.75, 0.32), (-0.35, 0.38), (0, -0.02), (0.35, 0.38), (0.75, 0.32), (0.95, -0.05)]), lw, L)
        return
    if style == "o":
        sp.iell(cx, cy, m * 0.42, m * 0.5, L, rot)
        sp.iell(cx, cy, m * 0.42 - 1, m * 0.5 - 1, D, rot)
        return
    curve = {"smile": (0.72, 0.42), "wide": (1.5, 0.62), "fang": (0.95, 0.30), "fangs": (1.05, 0.32), "grin": (1.25, 0.55),
             "flat": (0.7, 0.04), "tiny": (0.36, 0.14), "frown": (0.75, -0.35), "smirk": (0.95, 0.25)}.get(style, (0.72, 0.42))
    w, d = curve
    up_ = 0.35 if style == "smirk" else 0.0
    pts = []
    for i in range(9):
        t = -1 + i / 4.0
        pts.append((t * w, d * (1 - t * t) - (up_ * (t + 1) / 2)))
    if style == "grin":
        low = [(x, y + 0.34 * (1 - (x / w) ** 2)) for x, y in pts]
        sp.ipoly(q(pts + low[::-1]), W)
        sp.iline(q(low), lw, L)
        for x in (-0.6, -0.2, 0.2, 0.6):
            sp.iline(q([(x * w, d * (1 - x * x)), (x * w, d * (1 - x * x) + 0.30)]), 1.0, L)
    sp.iline(q(pts), lw, L)
    for s in ((-1,) if style in ("fang", "smirk") else (-1, 1) if style == "fangs" else ()):
        x = s * w * 0.55
        y = d * (1 - 0.3)
        sp.ipoly(q([(x - 0.20, y), (x + 0.20, y), (x, y + 0.52)]), W)


def face(sp, P, L, M, A):
    if A.get("no_face"):
        return
    hx, hy, hr = A["head"]
    pose = P.pose
    turn = A.get("turn", 0.3)
    cute = A["cute"]
    style = L.get("eyes") or A.get("eyes") or "round"
    es = L.get("es", 1.0) * A.get("es", 1.0)
    eye = tuple(L.get("eye") or (64, 54, 100))
    if _lum(eye) < 46:
        eye = mix(eye, (150, 140, 200), 0.18)
    head_mat = A.get("head_mat", M["c1"])
    dark = (20, 14, 32)
    r0 = sp.ramps[head_mat][0]
    ink = {"K": sp.ink("eyeK", dark), "W": sp.ink("white", (255, 255, 255)), "S": sp.ink("eyeS", (240, 242, 252)),
           "I": sp.ink("eyeI", mix(eye, (255, 255, 255), 0.08)), "i": sp.ink("eyei", mix(shade(eye, 0.55), dark, 0.25)),
           "L": sp.ink("eyeL", mix(eye, (255, 255, 255), 0.55)), "ml": sp.ink("mouthL", mix(r0, OUTLINE, 0.62)),
           "md": sp.ink("mouthD", (92, 26, 48)), "mt": sp.ink("mouthT", (238, 112, 132))}
    st = pose.get("eyes")
    fcx = hx - hr * 0.40 * turn
    if A.get("eyes_at"):
        centers = [P.px(x, y) for x, y in A["eyes_at"]]
        one = len(centers) == 1
    else:
        ey = hy - hr * 0.04 + A.get("eye_dy", 0.0) * hr
        gap = hr * (0.42 - 0.08 * turn) * A.get("eye_gap", 1.0) * L.get("gap", 1.0)
        centers = [P.px(fcx - gap, ey), P.px(fcx + gap, ey)]
        one = False
    S = sp.S
    R = P.r(hr) * S
    h = R * (0.50 + 0.14 * cute) * es * (1.0 if style in ("fierce", "calm") else 1.0)
    if A.get("eye_h"):
        h = P.r(A["eye_h"]) * S
    h = max(5.0, min(25.0, h))
    w = h * (0.84 if style in ("sclera", "bug") else 0.94 if style == "fierce" else 0.76)
    boxes = []
    for k, (cx, cy) in enumerate(centers):
        far = 0.86 if (k == 0 and turn > 0.2 and not one) else 1.0
        inner = 1 if (k == 0 and not one) or one else -1
        _eye(sp, cx, cy, w * far, h, style, st, ink, inner, P.ang)
        boxes.append((cx, cy, w * far, h, k))
    # cheeks
    hp = A["pid"].get("head")
    if cute > 0.35 and L.get("blush", A.get("blush", True)) and style not in ("glow", "bug") and hp:
        for (cx, cy, ww, hh, k) in boxes:
            x = cx + (-1 if k == 0 else 1) * ww * 0.72
            sp.dell(x / S, (cy + hh * 0.60) / S, R * 0.13 / S, R * 0.075 / S, M["blush"], {hp}, tone=0.25)
    # nose and mouth
    if A.get("nose"):
        nx, ny = P.px(*A["nose"])
        ni = sp.ink("nose", (34, 22, 42) if P.skin == "fur" else mix(r0, OUTLINE, 0.6))
        if P.skin == "fur":
            nw = max(1.7, R * 0.12)
            sp.iell(nx, ny, nw, nw * 0.74, ni, P.ang)
            if nw > 2:
                sp.iell(nx - nw * 0.3, ny - nw * 0.28, nw * 0.3, nw * 0.2, sp.ink("noseL", (128, 112, 140)))
        else:
            sp.iell(nx + 0.5, ny, max(0.9, R * 0.05), max(0.7, R * 0.035), ni, P.ang - 0.5)
    mstyle = L.get("mouth", A.get("mouth", "smile"))
    ms = pose.get("mouth")
    if mstyle and mstyle != "none":
        if A.get("mouth_at"):
            mx, my = P.px(*A["mouth_at"])
        else:
            mx, my = P.px(fcx, hy + hr * (0.42 + 0.08 * cute) + A.get("mouth_dy", 0.0) * hr)
        _mouth(sp, mx, my, max(3.2, R * 0.19), mstyle, ms, ink, P.ang)
        A["mouth_px"] = (mx, my)


# ---------------------------------------------------------------------------
# reusable shapes
def flame(P, M, x, y, sz, lean=0.35, k=0.0, parts=None):
    """A living flame standing on (x, y); the pose clock makes it flicker."""
    t = P.t * 2 * math.pi + k * 2.1
    pid = None
    for n, f in enumerate((1.0, 0.68, 0.38)):
        s = sz * f * 1.12
        yy = y - sz * (1 - f) * 0.10
        sw = lambda a, ph: a * math.sin(t + ph + n * 0.7)
        pts = [(-0.28, 0.02), (-0.37, -0.22), (-0.24, -0.44), (-0.31 + sw(0.05, 1.0), -0.70 + sw(0.05, 0.4)),
               (-0.31 + sw(0.05, 1.0), -0.70 + sw(0.05, 0.4)), (-0.10, -0.60), (lean * 0.45 + sw(0.10, 0), -1.12 + sw(0.07, 2.0)),
               (lean * 0.45 + sw(0.10, 0), -1.12 + sw(0.07, 2.0)), (0.12, -0.62), (0.30 + sw(0.05, 2.4), -0.74 + sw(0.06, 3.1)),
               (0.30 + sw(0.05, 2.4), -0.74 + sw(0.06, 3.1)), (0.28, -0.46), (0.38, -0.22), (0.27, 0.03), (0.0, 0.12)]
        pts = [(x + a * s, yy + b * s) for a, b in pts]
        if n == 0:
            pid = P.G(pts, M["fire"][0], curve=True, bevel=False, bias=-0.05)
        else:
            P.DG(spline(pts, 4, closed=True), M["fire"][n], {pid})
    return pid


def leaf(P, m, x, y, length, ang, width=0.42, vein=True, **kw):
    pts = []
    for sgn, wf in ((-1, 1.0), (1, 0.82)):
        rng = range(9) if sgn < 0 else range(8, -1, -1)
        for i in rng:
            t = i / 8.0
            pts.append((t * length, sgn * math.sin(math.pi * t ** 0.8) * length * width * wf * (1.08 - 0.28 * t)))
    ca, sa = math.cos(ang), math.sin(ang)
    q = [(x + a * ca - b * sa, y + a * sa + b * ca) for a, b in pts]
    pid = P.G(q, m, **kw)
    if vein and length > 3:
        P.DL([(x + length * 0.08 * ca, y + length * 0.08 * sa), (x + length * 0.90 * ca, y + length * 0.90 * sa)], 0.16, None, {pid}, -0.6)
        for t in (0.32, 0.55, 0.74):
            for s in (-1, 1):
                bx, by = x + length * t * ca, y + length * t * sa
                a2 = ang + s * 0.75
                ln = length * width * 0.62 * (1 - t * 0.5)
                P.DL([(bx, by), (bx + math.cos(a2) * ln, by + math.sin(a2) * ln)], 0.1, None, {pid}, -0.35)
    return pid


def spike(P, m, x, y, length, ang, width=0.5, ridges=0, bend=0.0, **kw):
    """Horn, thorn, claw or crystal: base at (x, y), tip along ang."""
    kw.setdefault("cone", True)
    n = 6
    L_, R_ = [], []
    for i in range(n + 1):
        t = i / n
        a = ang + bend * t
        cx = x + math.cos(ang + bend * t * 0.5) * length * t
        cy = y + math.sin(ang + bend * t * 0.5) * length * t
        w = length * width * 0.5 * (1 - t) ** 0.82
        L_.append((cx + math.cos(a - math.pi / 2) * w, cy + math.sin(a - math.pi / 2) * w))
        R_.append((cx + math.cos(a + math.pi / 2) * w, cy + math.sin(a + math.pi / 2) * w))
    pid = P.G(L_ + R_[::-1], m, **kw)
    for i in range(ridges):
        t = (i + 1) / (ridges + 1.6)
        j = t * n
        k = int(j)
        f = j - k
        a = (L_[k][0] + (L_[k + 1][0] - L_[k][0]) * f, L_[k][1] + (L_[k + 1][1] - L_[k][1]) * f)
        b = (R_[k][0] + (R_[k + 1][0] - R_[k][0]) * f, R_[k][1] + (R_[k + 1][1] - R_[k][1]) * f)
        P.DL([a, b], 0.13, None, {pid}, -0.7)
    return pid


def crystal(P, m, x, y, length, ang, width=0.5, bias=0.0):
    """Faceted crystal: a lit face, a dark face and a bright edge."""
    ca, sa = math.cos(ang), math.sin(ang)
    w = length * width * 0.5

    def q(a, b):
        return (x + a * ca - b * sa, y + a * sa + b * ca)
    pid = P.G([q(0, -w * 0.8), q(length * 0.68, -w), q(length, 0), q(length * 0.68, w), q(0, w * 0.8)], m, bias=bias + 0.12, bevel=False,
              tilt=(-0.1, -0.2))
    P.DG([q(0, w * 0.10), q(length * 0.68, w * 0.18), q(length, 0), q(length * 0.68, w), q(0, w * 0.8)], None, {pid}, tone=-0.62)
    P.DG([q(length * 0.68, -w), q(length, 0), q(length * 0.68, w * 0.18)], None, {pid}, tone=0.30)
    P.DL([q(0, w * 0.10), q(length * 0.68, w * 0.18), q(length, 0)], 0.10, None, {pid}, 0.55)
    return pid


def feather(P, m, x, y, length, ang, width=0.24, **kw):
    pts = []
    for sgn in (-1, 1):
        rng = range(8) if sgn < 0 else range(7, -1, -1)
        for i in rng:
            t = i / 7.0
            w = length * width * (0.35 + 0.65 * math.sin(math.pi * min(1, t * 0.62 + 0.12))) * (1 if t < 0.86 else math.sqrt(max(0, 1 - ((t - 0.86) / 0.14) ** 2)))
            pts.append((t * length, sgn * w * 0.5))
    ca, sa = math.cos(ang), math.sin(ang)
    pid = P.G([(x + a * ca - b * sa, y + a * sa + b * ca) for a, b in pts], m, **kw)
    P.DL([(x, y), (x + ca * length * 0.92, y + sa * length * 0.92)], 0.12, None, {pid}, -0.55)
    return pid


def star4(sp, x, y, r, name, rgb):
    """Twinkling four-pointed star in pixels."""
    if r < 0.8:
        return
    c = sp.ink(name, rgb)
    q = r * 0.24
    sp.ipoly([(x, y - r), (x + q, y - q), (x + r, y), (x + q, y + q), (x, y + r), (x - q, y + q), (x - r, y), (x - q, y - q)], c)
    sp.iell(x, y, max(0.8, r * 0.26), max(0.8, r * 0.26), sp.ink("white", (255, 255, 255)))


# ---------------------------------------------------------------------------
# tails
def tail(P, L, M, A):
    t = L.get("tail")
    if not t:
        return
    tx, ty = A["tail"]
    with P.bone("tail", tx, ty):
        P.wave = P.pose.get("wave")
        _tail(P, L, M, A, t, tx, ty)
        P.wave = None


def _tail(P, L, M, A, t, tx, ty):
    s = A.get("ts", 1.0) * L.get("tsz", 1.0)
    m = M[L.get("tc", "c1")]
    tip = M["c2"] if "tips" in A["pat"] else m
    fb = A.get("tail_bias", 0.0)
    fur = P.skin == "fur"
    if t == "taper":                  # thick at the root, for otters and kangaroos
        pts = [(tx - 1, ty + 1 * s, 3.4 * s), (tx + 5 * s, ty + 2.6 * s, 2.8 * s), (tx + 10 * s, ty + 0.5 * s, 2.0 * s), (tx + 14 * s, ty - 4.5 * s, 1.0 * s)]
        P.T(pts, m, smooth=6, bias=fb)
    elif t == "lyre":                 # two curled outer plumes with fine strings between them
        for k in (-1, 1):
            a = -0.62 + 0.52 * k
            pts = [(tx, ty, 1.3 * s)]
            for j in range(1, 9):
                f = j / 8.0
                aa = a + k * (1.15 * f - 1.9 * max(0, f - 0.72) * 2.2)
                pts.append((pts[-1][0] + math.cos(aa) * 3.0 * s, pts[-1][1] + math.sin(aa) * 3.0 * s, (1.35 - 0.5 * f) * s))
            P.T(pts, m if k < 0 else M["c1"], smooth=3, bias=fb - 0.1 * (k < 0))
            P.E(pts[-1][0], pts[-1][1], 1.9 * s, 1.9 * s, M["c3"])
        for a in (-0.95, -0.72, -0.50, -0.28):
            P.T([(tx, ty, 0.45 * s), (tx + math.cos(a) * 9 * s, ty + math.sin(a) * 9 * s, 0.42 * s), (tx + math.cos(a) * 19 * s, ty + math.sin(a) * 19 * s, 0.36 * s)], M["c2"], smooth=4, line=False)
    elif t == "horse":                # long flowing hair
        for k, (dy, ph, r) in enumerate(((0.0, 0.0, 2.6), (1.4, 0.8, 2.2), (-1.0, 1.7, 1.9))):
            P.wave = (1.6 * s, P.t * 2 * math.pi + ph)
            P.T([(tx - 0.5, ty, 1.6 * s), (tx + 4 * s, ty - 1.5 * s + dy, r * 1.15 * s), (tx + 8 * s, ty + 4 * s + dy, r * s), (tx + 9.5 * s, ty + 11 * s + dy, r * 0.7 * s), (tx + 13 * s, ty + 16 * s + dy, 0.4 * s)],
                M[L.get("tc", "c3")], smooth=6, join=k > 0, bias=fb - 0.05 * k)
    elif t == "thin":
        pts = [(tx, ty, 1.9 * s), (tx + 5 * s, ty - 2 * s, 1.5 * s), (tx + 9 * s, ty - 6 * s, 1.3 * s), (tx + 10 * s, ty - 11 * s, 1.3 * s)]
        q = P.waved(pts)
        pid = P.T(pts, m, smooth=6, bias=fb)
        ex, ey = q[-1][:2]
        if fur and not L.get("plain_tail"):
            P.E(ex, ey - 1.0 * s, 2.0 * s, 3.0 * s, tip if tip is not m else M["c2"], tuft=0.35, teeth=7, tphase=0.3, bias=fb)
        elif tip is not m:
            P.DE(ex, ey, 2.2 * s, 2.6 * s, tip, {pid})
    elif t == "long":
        pts = [(tx, ty, 2.1 * s), (tx + 6 * s, ty + 1 * s, 1.8 * s), (tx + 11 * s, ty - 3 * s, 1.6 * s), (tx + 12 * s, ty - 10 * s, 1.4 * s),
               (tx + 9 * s, ty - 14 * s, 1.5 * s)]
        q = P.waved(pts)
        pid = P.T(pts, m, smooth=6, bias=fb)
        if tip is not m:
            P.DE(q[-1][0], q[-1][1] + 0.5 * s, 2.6 * s, 2.8 * s, tip, {pid})
    elif t == "fluffy":
        pts = [(tx, ty, 2.6 * s), (tx + 4.5 * s, ty - 4 * s, 4.6 * s), (tx + 7.6 * s, ty - 9 * s, 4.7 * s), (tx + 9.4 * s, ty - 14 * s, 2.6 * s)]
        q = P.waved(pts)
        pid = P.T(pts, m, smooth=5, bias=fb)
        for k, (ax, ay, r) in enumerate(q[1:]):
            P.E(ax, ay, r * 1.02, r * 1.10, m, rot=0.55, join=True, bias=fb, tuft=0.24, teeth=10, tphase=0.2 + k * 0.3)
        ex, ey, r = q[-1]
        P.E(ex + 0.5 * s, ey - 1.6 * s, 2.0 * s, 3.2 * s, m, rot=0.35, join=True, bias=fb, tuft=0.3, teeth=6)
        if tip is not m:
            P.DE(ex - 0.3 * s, ey - 0.8 * s, 4.2 * s, 5.0 * s, tip, {pid}, rag=0.3)
        if "rings" in A["pat"]:
            for f in (0.30, 0.55, 0.80, 1.05):
                j = min(f * 3, 2.999)
                i = int(j)
                u = j - i
                a0, a1 = q[i], q[i + 1]
                P.DE(a0[0] + (a1[0] - a0[0]) * u, a0[1] + (a1[1] - a0[1]) * u, 0.95 * s, 6.4 * s, M[L.get("pm", "c3")], {pid}, rot=math.atan2(a1[1] - a0[1], a1[0] - a0[0]), rag=0.15)
    elif t == "curl":
        pts = [(tx, ty, 3.2 * s), (tx + 5 * s, ty - 3 * s, 4.2 * s), (tx + 8 * s, ty - 10 * s, 4.8 * s), (tx + 5 * s, ty - 17 * s, 4.6 * s),
               (tx - 1 * s, ty - 18 * s, 3.6 * s), (tx - 2 * s, ty - 14 * s, 2.6 * s)]
        pid = P.T(pts, m, smooth=6, bias=fb)
        if tip is not m:
            P.DE(tx - 1 * s, ty - 16 * s, 3.4 * s, 3.4 * s, tip, {pid})
    elif t == "flame":
        pts = [(tx, ty, 1.9 * s), (tx + 3 * s, ty - 1.4 * s, 1.7 * s), (tx + 6 * s, ty - 3 * s, 1.4 * s)]
        q = P.waved(pts)
        P.T(pts, m, smooth=5, bias=fb)
        flame(P, M, q[-1][0], q[-1][1] + 1.0 * s, 9.6 * s)
    elif t == "bolt":
        pts = [(tx - 1, ty + 1), (tx + 4 * s, ty - 4 * s), (tx + 2 * s, ty - 5 * s), (tx + 8 * s, ty - 12 * s),
               (tx + 11 * s, ty - 9 * s), (tx + 7 * s, ty - 8 * s), (tx + 9 * s, ty - 4 * s), (tx + 2 * s, ty + 2 * s)]
        P.G(pts, M[L.get("tc", "c3")], tilt=(-0.2, -0.3))
    elif t == "leaf":
        P.T([(tx, ty, 1.5 * s), (tx + 4 * s, ty - 3 * s, 1.2 * s)], m, bias=fb)
        leaf(P, M[L.get("tc2", "c2")], tx + 3.5 * s, ty - 2.5 * s, 11 * s, -0.9)
    elif t == "fin":
        P.T([(tx, ty, 2.7 * s), (tx + 3 * s, ty - 0.6 * s, 2.2 * s), (tx + 6 * s, ty - 1 * s, 1.7 * s)], m, bias=fb)
        fm = M[L.get("fc", "c2")]
        for a, ln in ((-0.78, 11.0), (0.50, 9.5)):
            pid = leaf(P, fm, tx + 4.6 * s, ty - 1 * s, ln * s, a, width=0.34, vein=False, tilt=(-0.1, -0.2))
            for k in (-0.22, 0.0, 0.22):
                P.DL([(tx + 5.6 * s, ty - 1 * s), (tx + 4.6 * s + math.cos(a + k) * ln * 0.82 * s, ty - 1 * s + math.sin(a + k) * ln * 0.82 * s)],
                     0.12, None, {pid}, -0.5)
    elif t == "club":
        P.T([(tx, ty, 2.6 * s), (tx + 6 * s, ty - 1 * s, 2.0 * s), (tx + 10 * s, ty - 4 * s, 1.8 * s)], m, smooth=5, bias=fb)
        P.E(tx + 12 * s, ty - 6 * s, 3.8 * s, 3.4 * s, M[L.get("tc2", "c3")])
    elif t == "feather":
        for k, a in enumerate((-0.55, -0.15, 0.2)):
            feather(P, M["c2"] if k == 1 else m, tx, ty, 11 * s, a, bias=fb - 0.12 * k)
    elif t == "stinger":
        pts = [(tx, ty, 2.8 * s), (tx + 6 * s, ty - 4 * s, 2.6 * s), (tx + 7 * s, ty - 12 * s, 2.4 * s), (tx + 2 * s, ty - 18 * s, 2.2 * s),
               (tx - 3 * s, ty - 18 * s, 2.0 * s)]
        q = spline(P.waved(pts), 2)
        for k, (ax, ay, r) in enumerate(q):
            P.E(ax, ay, r * 1.12, r * 1.05, m, bias=fb)
        ex, ey = q[-1][:2]
        P.E(ex - 1.0 * s, ey + 0.4 * s, 2.7 * s, 2.4 * s, m, bias=fb)
        spike(P, M[L.get("tc2", "c3")], ex - 2.4 * s, ey + 1.0 * s, 6.5 * s, 2.5, width=0.5, bend=-0.7)
    elif t == "crystal":
        P.T([(tx, ty, 1.8 * s), (tx + 5 * s, ty - 3 * s, 1.5 * s)], m, bias=fb)
        crystal(P, M["c3"], tx + 4 * s, ty - 3 * s, 10 * s, -0.95, width=0.5)
    elif t == "nub":
        P.E(tx + 1 * s, ty - 1 * s, 2.7 * s, 2.5 * s, tip, bias=fb, tuft=0.18 if fur else 0, teeth=9)
    elif t == "spade":
        pts = [(tx, ty, 3.0 * s), (tx + 8 * s, ty + 2 * s, 2.2 * s), (tx + 15 * s, ty - 2 * s, 1.6 * s), (tx + 18 * s, ty - 8 * s, 1.2 * s)]
        q = P.waved(pts)
        P.T(pts, m, smooth=6, bias=fb)
        ex, ey = q[-1][:2]
        P.G([(ex, ey + 3 * s), (ex - 3.4 * s, ey - 1.6 * s), (ex + 1 * s, ey - 7 * s), (ex + 4.2 * s, ey - 1.4 * s)], M[L.get("tc2", "c3")],
            tilt=(-0.2, -0.2), bulge=0.10)
    elif t == "wisp":
        P.T([(tx, ty, 4.0 * s), (tx + 5 * s, ty + 3 * s, 3.0 * s), (tx + 9 * s, ty + 1 * s, 2.0 * s), (tx + 10 * s, ty - 3 * s, 0.8 * s)], m,
            smooth=5, bias=fb + 0.1)
    elif t == "ribbon":
        for k, (dy, ph) in enumerate(((0, 0.0), (2.4, 1.1))):
            P.wave = (2.0 * s, P.t * 2 * math.pi + ph)
            P.T([(tx, ty + dy * 0.3, 1.5 * s), (tx + 6 * s, ty + (2 + dy) * s, 1.4 * s), (tx + 11 * s, ty + (-2 + dy) * s, 1.2 * s),
                 (tx + 15 * s, ty + (1 + dy) * s, 1.0 * s), (tx + 19 * s, ty + (-3 + dy) * s, 0.6 * s)], M[L.get("tc", "c2")], smooth=5,
                bias=fb - 0.12 * k)


# ---------------------------------------------------------------------------
# ears and horns
def ears(P, L, M, A, front=False):
    e = L.get("ears")
    if not e:
        return
    hx, hy, hr = A["head"]
    turn = A.get("turn", 0.3)
    s = L.get("esz", 1.0)
    m = M[L.get("hc", "c1")]
    inner = M[L.get("ic", "pink" if e in ("pointy", "round", "long", "bat") else "c2")]
    tipm = M["c2"] if "tips" in A["pat"] else None
    fur = P.skin == "fur"
    if e == "floppy":
        if not front:
            return
        for k, side in enumerate((-1, 1)):
            x = hx + side * hr * 0.88 - turn * hr * 0.25
            with P.bone("ear%d" % k, x, hy - hr * 0.4):
                P.E(x, hy + hr * 0.12, hr * 0.30 * s, hr * 0.62 * s, m, rot=-0.35 * side, bias=FAR if side > 0 else 0.0)
        return
    if front:
        return
    low = L.get("horns") in ("antler", "bolt", "ox", "small", "spike", "crystal", "curl") and e in ("pointy", "round")
    for k, ang in enumerate((-2.72, -0.42) if low else (-2.25, -0.95)):
        bias = FAR * 0.6 if k == 0 and turn > 0.25 else 0.0
        ex = hx + math.cos(ang) * hr * 0.80 + turn * hr * 0.14
        ey = hy + math.sin(ang) * hr * 0.80
        out = ang + (0.35 if k == 1 else -0.35) * (0.3 if low else 1)
        with P.bone("ear%d" % k, ex, ey):
            if e in ("pointy", "bat"):
                big = e == "bat"
                L_ = hr * (1.3 if big else 0.98) * s
                if big:
                    tip = (ex + math.cos(out) * L_, ey + math.sin(out) * L_ - hr * 0.3)
                    wd = hr * 0.5
                else:
                    tip = (ex + math.cos(out + (0.25 if k == 0 else -0.25)) * L_, ey + math.sin(out) * L_ - hr * 0.2)
                    wd = hr * 0.42 * s
                bx, by = math.cos(ang + math.pi / 2) * wd, math.sin(ang + math.pi / 2) * wd
                pid = P.G([(ex - bx, ey - by), tip, (ex + bx, ey + by)], m, bias=bias, bulge=0.13)
                ix, iy = ex + (tip[0] - ex) * 0.10, ey + (tip[1] - ey) * 0.10
                P.DG([(ix - bx * 0.52, iy - by * 0.52), (ex + (tip[0] - ex) * 0.78, ey + (tip[1] - ey) * 0.78),
                      (ix + bx * 0.52, iy + by * 0.52)], inner, {pid}, bulge=0.13, tone=-0.28)
                if fur:      # a tuft of fur inside the ear
                    for f in (-0.28, 0.02, 0.30):
                        sx_, sy_ = ex + bx * f, ey + by * f
                        P.DL([(sx_, sy_), (sx_ + (tip[0] - ex) * 0.40, sy_ + (tip[1] - ey) * 0.40)], 0.22, M["c2"], {pid}, 0.1)
                if tipm is not None:
                    P.DE(tip[0], tip[1], hr * 0.34, hr * 0.36, tipm, {pid})
            elif e == "round":
                cx, cy = ex + math.cos(ang) * hr * 0.15, ey + math.sin(ang) * hr * 0.15
                pid = P.E(cx, cy, hr * 0.42 * s, hr * 0.42 * s, m, bias=bias)
                P.DE(cx + turn * hr * -0.05, cy + hr * 0.03, hr * 0.25 * s, hr * 0.26 * s, inner, {pid}, tone=-0.25, rag=0.0)
            elif e == "long":
                a = -math.pi / 2 + (0.28 if k == 1 else -0.22)
                L_ = hr * 1.62 * s
                ca, sa = math.cos(a), math.sin(a)
                bend = 0.25 if k == 1 else -0.15
                pts = [(ex, ey, hr * 0.24 * s), (ex + ca * L_ * 0.5, ey + sa * L_ * 0.5, hr * 0.31 * s),
                       (ex + ca * L_ + bend * hr * 0.6, ey + sa * L_, hr * 0.17 * s)]
                pid = P.T(pts, m, smooth=6, bias=bias)
                q = spline(pts, 6)
                for (x0, y0, r0), (x1, y1, r1) in zip(q[1:-2], q[2:-1]):
                    P.DC(x0, y0, x1, y1, r0 * 0.46, inner, {pid})
                if tipm is not None:
                    P.DE(pts[-1][0], pts[-1][1], hr * 0.34, hr * 0.44, tipm, {pid})
            elif e == "fin":
                a = ang + (0.6 if k == 1 else -0.6)
                L_ = hr * 1.05 * s
                pid = P.G([(ex, ey - hr * 0.28), (ex + math.cos(a - 0.12) * L_, ey + math.sin(a - 0.12) * L_),
                           (ex + math.cos(a + 0.2) * L_ * 0.74, ey + math.sin(a + 0.2) * L_ * 0.74 + hr * 0.12),
                           (ex + math.cos(a + 0.4) * L_ * 0.72, ey + math.sin(a + 0.4) * L_ * 0.72 + hr * 0.28), (ex, ey + hr * 0.32)],
                          M[L.get("fc", "c2")], bias=bias, tilt=(0.0, -0.3), bulge=0.05)
                for f in (-0.1, 0.22, 0.45):
                    P.DL([(ex, ey), (ex + math.cos(a + f) * L_ * 0.8, ey + math.sin(a + f) * L_ * 0.8 + hr * 0.1)], 0.14, None, {pid}, -0.55)
            elif e == "frill":
                a = ang + (0.6 if k == 1 else -0.6)
                for da in (-0.5, 0.0, 0.5):
                    aa = a + da * 0.8
                    x2, y2 = ex + math.cos(aa) * hr * 0.9 * s, ey + math.sin(aa) * hr * 0.9 * s
                    P.T([(ex, ey, hr * 0.12), ((ex + x2) / 2, (ey + y2) / 2 - hr * 0.04, hr * 0.13), (x2, y2, hr * 0.17)], M[L.get("fc", "c3")],
                        smooth=4, bias=bias)
                    for f in (0.45, 0.72):
                        px_, py_ = ex + (x2 - ex) * f, ey + (y2 - ey) * f
                        for sg in (-1, 1):
                            P.C(px_, py_, px_ + math.cos(aa + sg * 0.9) * hr * 0.2, py_ + math.sin(aa + sg * 0.9) * hr * 0.2, hr * 0.06, hr * 0.05,
                                M[L.get("fc", "c3")], join=True, bias=bias)
            elif e == "tuft":
                a = out - (0.15 if k == 1 else -0.15)
                for f, da in ((0.72, -0.35), (1.0, 0.0), (0.66, 0.35)):
                    feather(P, m, ex, ey, hr * 0.95 * s * f, a + da, width=0.36, bias=bias, join=f < 1)
            elif e == "leaf":
                leaf(P, M[L.get("ic", "c2")], ex, ey, hr * 1.25 * s, out - 0.2 * (1 if k == 1 else -1), bias=bias)
            elif e == "horn":
                spike(P, M["ivory"], ex, ey, hr * 0.7 * s, out, width=0.6, bias=bias, ridges=2)


def horns(P, L, M, A, front=False):
    h = L.get("horns")
    if not h:
        return
    hx, hy, hr = A["head"]
    turn = A.get("turn", 0.3)
    s = L.get("hsz", 1.0)
    m = M[L.get("horn_c", "ivory")]
    if h == "lyre":                      # two golden arms with glowing strings
        if front:
            return
        top_ = hy - hr * 2.35 * s
        fx = hx + turn * hr * 0.10
        for f in (-0.36, -0.12, 0.12, 0.36):
            P.T([(fx + f * hr * 0.9, hy - hr * 0.72, 0.30), (fx + f * hr * 1.25, top_ + hr * 0.42, 0.30)], M["halo"], line=False)
        for side in (-1, 1):
            q = [(fx + side * hr * 0.42, hy - hr * 0.66, hr * 0.17), (fx + side * hr * 1.05 * s, hy - hr * 1.10 * s, hr * 0.17), (fx + side * hr * 0.78 * s, hy - hr * 1.75 * s, hr * 0.14),
                 (fx + side * hr * 1.10 * s, top_, hr * 0.12), (fx + side * hr * 1.38 * s, top_ + hr * 0.22, hr * 0.09)]
            P.T(q, m, smooth=6, bias=FAR * 0.4 if side < 0 else 0.0)
        P.T([(fx - hr * 0.88 * s, top_ + hr * 0.42, hr * 0.09), (fx, top_ + hr * 0.52, hr * 0.09), (fx + hr * 0.88 * s, top_ + hr * 0.42, hr * 0.09)], m, smooth=5)
        return
    if h == "unicorn":
        if front:
            fx = hx - hr * 0.35 * turn
            spike(P, m, fx, hy - hr * 0.70, hr * 1.35 * s, -math.pi / 2 - 0.35, width=0.32, ridges=5)
        return
    if front:
        return
    for k, ang in enumerate((-2.05, -1.1)):
        bias = FAR * 0.6 if k == 0 and turn > 0.25 else 0.0
        ex = hx + math.cos(ang) * hr * 0.76 + turn * hr * 0.1
        ey = hy + math.sin(ang) * hr * 0.76
        side = -1 if k == 0 else 1
        if h == "small":
            spike(P, m, ex, ey, hr * 0.72 * s, ang + 0.1 * side, width=0.55, bias=bias, ridges=2, bend=0.25 * side)
        elif h == "spike":
            spike(P, m, ex, ey, hr * 1.2 * s, ang + 0.45 * side, width=0.40, bias=bias, ridges=3)
        elif h == "back":
            spike(P, m, ex + hr * 0.2, ey, hr * 1.4 * s, -0.75 - 0.25 * k, width=0.34, bias=bias, ridges=4, bend=0.45)
        elif h == "curl":
            pts = []
            for j in range(12):
                a = ang + side * (0.9 + j * 0.42)
                rr = hr * (0.52 - 0.025 * j) * s
                pts.append((ex + side * hr * 0.30 + math.cos(a) * rr, ey + hr * 0.28 + math.sin(a) * rr, max(0.6, hr * (0.27 - 0.018 * j) * s)))
            pid = P.T(pts, m, bias=bias)
            for q in pts[1:-1]:
                P.DE(q[0], q[1], 0.18, q[2] * 1.2, None, {pid}, tone=-0.45, rot=0.0)
        elif h == "ox":
            pts = [(ex, ey, hr * 0.26 * s), (ex + side * hr * 0.6 * s, ey - hr * 0.15 * s, hr * 0.2 * s),
                   (ex + side * hr * 0.92 * s, ey - hr * 0.85 * s, hr * 0.06 * s)]
            P.T(pts, m, smooth=7, bias=bias)
        elif h == "antler":
            q = [(ex, ey, hr * 0.14), (ex + side * hr * 0.30 * s, ey - hr * 0.7 * s, hr * 0.13), (ex + side * hr * 0.42 * s, ey - hr * 1.5 * s, hr * 0.07)]
            pid = P.T(q, m, smooth=6, bias=bias)
            for t, d, ln in ((0.35, 1.0, 0.62), (0.62, -0.75, 0.5), (0.80, 0.9, 0.5)):
                px_ = ex + side * hr * 0.36 * s * min(1, t * 1.6)
                py_ = ey - hr * 1.5 * s * t
                P.T([(px_, py_, hr * 0.10), (px_ + side * hr * ln * 0.6 * s * d, py_ - hr * 0.16 * s, hr * 0.085),
                     (px_ + side * hr * ln * s * d, py_ - hr * 0.52 * s, hr * 0.045)], m, smooth=5, join=True, bias=bias)
            if L.get("antler_leaves"):
                leaf(P, M[L.get("al", "c2")], q[-1][0], q[-1][1] + 1, hr * 0.8, -math.pi / 2 + side * 0.6, bias=bias)
                leaf(P, M[L.get("al", "c2")], ex + side * hr * 0.85 * s, ey - hr * 1.0 * s, hr * 0.6, -math.pi / 2 + side * 0.9, bias=bias)
        elif h == "crystal":
            crystal(P, M["c3"], ex, ey, hr * 1.15 * s, ang + 0.15 * side, width=0.46, bias=bias)
        elif h == "bolt":
            a = ang + 0.2 * side
            x1, y1 = ex + math.cos(a) * hr * 0.5 * s, ey + math.sin(a) * hr * 0.5 * s
            x2, y2 = x1 + side * hr * 0.35, y1 + hr * 0.05
            x3, y3 = x2 + math.cos(a) * hr * 0.6 * s, y2 + math.sin(a) * hr * 0.6 * s
            P.G([(ex - 1, ey), (x1, y1 - 1), (x2, y2 - 1), (x3, y3), (x2 - side * 1.2, y2 + 1.5), (x1 - side, y1 + 1.5), (ex + 1.4, ey + 1)],
                M[L.get("horn_c", "c3")], bias=bias)


# ---------------------------------------------------------------------------
# things on the back, wings
def back(P, L, M, A):
    x = L.get("x", ())
    pts = A.get("back", [])
    bs = A.get("bs", 1.0)
    if "spikes" in x or "plates" in x:
        plates = "plates" in x
        m = M[L.get("sc", "c2" if plates else "ivory")]
        if len(pts) >= 2 and len(pts) < 5:      # more, smaller spikes along the back
            q = spline([(a, b) for a, b in pts], 2)
        else:
            q = pts
        for k, (bx, by) in enumerate(q):
            f = 1.0 - 0.45 * abs(k / max(1, len(q) - 1) - 0.4)
            ln = (6.2 if plates else 5.2) * bs * f
            if plates:
                P.G([(bx - ln * 0.5, by + 1.4), (bx - ln * 0.18, by - ln * 0.62), (bx + ln * 0.22, by - ln * 0.95), (bx + ln * 0.55, by - ln * 0.2),
                     (bx + ln * 0.42, by + 1.6)], m, bias=-0.04 * k, bulge=0.06)
            else:
                spike(P, m, bx, by + 1, ln, -math.pi / 2 + 0.35, width=0.62, bias=-0.04 * k, bend=0.25, ridges=1)
    if "crystals" in x:
        q = spline([(a, b) for a, b in pts], 2) if len(pts) > 1 else pts
        for k, (bx, by) in enumerate(q):
            crystal(P, M["c3"], bx, by + 1.8, (8.6 if k % 2 == 0 else 5.4) * bs, -math.pi / 2 + 0.35 - 0.28 * (k % 3), width=0.42, bias=-0.03 * k)
    if "back_flames" in x:
        for k, (bx, by) in enumerate(pts):
            flame(P, M, bx, by + 1.5, 7.0 * bs, k=k)
    if "fin" in x and len(pts) >= 2:
        (ax, ay), (bx, by) = pts[0], pts[-1]
        top = ((ax + bx) / 2 + 2, min(ay, by) - 8 * bs)
        pid = P.G([(ax, ay + 1), (top[0] - 2.4, top[1] + 2.4), top, (bx + 1, by - 3), (bx + 3, by + 1)], M[L.get("fc", "c2")], tilt=(-0.2, -0.2),
                  bulge=0.05)
        for f in (0.2, 0.45, 0.7):
            P.DL([(ax + (bx - ax) * f, ay + 1), (ax + (top[0] + 1.5 - ax) * (0.4 + f * 0.85), top[1] + 1 + f * 3)], 0.14, None, {pid}, -0.5)
    if "sail" in x and len(pts) >= 2:
        (ax, ay), (bx, by) = pts[0], pts[-1]
        h = min(ay, by) - 11
        rim = [(ax + 0.5, ay - 8), ((ax * 2 + bx) / 3 + 0.5, h - 0.4), ((ax + bx * 2) / 3 + 0.5, h + 0.2), (bx + 0.5, by - 8)]
        q = [(ax, ay + 1)]
        for i, r in enumerate(rim):
            q.append(r)
            if i < 3:
                n = rim[i + 1]
                q.append(((r[0] + n[0]) / 2, (r[1] + n[1]) / 2 + 1.6))
        pid = P.G(q + [(bx + 2, by + 1)], M[L.get("fc", "c3")], tilt=(-0.1, -0.3))
        for i, r in enumerate(rim):
            f = (i + 0.4) / 3.6
            P.DL([(ax + (bx - ax) * f, ay + 1 + (by - ay) * f), r], 0.3, M["c1"], {pid}, 0.0)
    if "tree" in x and pts:
        bx, by = pts[len(pts) // 2]
        P.C(bx, by + 2, bx + 1, by - 9, 2.2, 1.5, M["bark"])
        cm = M[L.get("crown_c", "leaf")]
        for k, (dx, dy, rx, ry) in enumerate(((-4, -10, 4.6, 4.2), (6.4, -10, 4.6, 4.2), (1, -13, 6.6, 5.8), (1.4, -18, 4.6, 3.9), (-2.6, -15, 4, 3.6), (4.8, -15, 4, 3.6))):
            P.E(bx + dx, by + dy, rx, ry, cm, tuft=0.14, teeth=9, tphase=k * 0.31, join=k > 0)
        if L.get("fruit"):
            for fx_, fy_ in ((-3, -12), (4.6, -11), (1, -17), (6.6, -14)):
                P.E(bx + fx_, by + fy_, 1.25, 1.25, M[L["fruit"]])
    if "volcano" in x and pts:
        bx, by = pts[len(pts) // 2]
        pid = P.G([(bx - 9.5, by + 3), (bx - 6.4, by - 3), (bx - 3.4, by - 9), (bx + 4.4, by - 9), (bx + 7.4, by - 3), (bx + 10.5, by + 3)], M["c2"],
                  tilt=(-0.2, -0.3), bulge=-0.03)
        for f, w in ((-2.0, 0.5), (1.6, 0.6), (3.8, 0.4)):
            P.DL([(bx + f * 0.6, by - 8.4), (bx + f, by - 5), (bx + f * 1.5, by - 1.5)], w, M["fire"][1], {pid}, 0.0)
        P.E(bx + 0.5, by - 9, 3.9, 1.3, M["fire"][1])
        flame(P, M, bx + 0.5, by - 8.6, 6.4)
    if "coral" in x and pts:
        for k, (bx, by) in enumerate(pts[:3]):
            c = M["c3"]
            tx, ty = bx + (k - 1) * 1.8, by - 8 - (k % 2) * 2
            P.T([(bx, by + 1, 1.5), ((bx + tx) / 2 + 0.4, by - 3.5, 1.25), (tx, ty, 0.9)], c, smooth=5)
            for f, d in ((0.45, 1), (0.6, -1), (0.8, 1)):
                sx, sy = bx + (tx - bx) * f, by - (by - ty) * f
                P.T([(sx, sy, 0.95), (sx + d * 1.8, sy - 0.9, 0.85), (sx + d * 2.6, sy - 2.8, 0.7)], c, smooth=4, join=True)
    if "shell_dome" in x:              # a water lily in bloom
        bx, by, rx, ry = A["body"]
        t = P.t * 2 * math.pi
        y0 = by - ry * 0.72
        for ring, (n, ln, spread) in enumerate(((7, 11.5, 1.25), (6, 10.0, 0.95), (4, 8.0, 0.55))):
            for k in range(n):
                f = -1 + 2 * k / (n - 1)
                leaf(P, M["c3"], bx + 1 + f * 2.5, y0 + 1 + ring * 0.5, ln, -math.pi / 2 + f * spread + 0.02 * math.sin(t + k), width=0.36, bias=0.02 + 0.10 * ring - 0.10 * abs(f))
        P.E(bx + 1, y0 - 2.5, 2.2, 1.7, M["gold"])
    if "cloud" in x:
        bx, by, rx, ry = A["body"]
        for k, (cx_, cy_, r_) in enumerate(((bx + rx * 0.7, by - ry * 0.4, ry * 0.55), (bx + rx * 0.95, by + ry * 0.2, ry * 0.5),
                                            (bx + rx * 0.25, by - ry * 0.62, ry * 0.5), (bx - rx * 0.15, by - ry * 0.75, ry * 0.46))):
            P.E(cx_, cy_ + 0.25 * math.sin(P.t * 6.283 + k), r_, r_ * 0.9, M["cloud"], join=k > 0)
    wings(P, L, M, A)


def plates_on(P, pid, cx, cy, rx, ry, m):
    """Hexagon-like plates on a dome."""
    for (fx, fy, fr) in ((-0.62, 0.05, 0.22), (-0.30, -0.45, 0.25), (0.12, -0.02, 0.29), (0.34, -0.58, 0.22), (0.66, -0.08, 0.22),
                         (-0.22, 0.46, 0.24), (0.36, 0.48, 0.22)):
        q = []
        for i in range(6):
            a = i * math.pi / 3 + 0.3
            q.append((cx + (fx + math.cos(a) * fr) * rx, cy + (fy + math.sin(a) * fr) * ry))
        P.DG(q, None, {pid}, tone=-0.55)
        q = [(cx + fx * rx + (a - cx - fx * rx) * 0.84, cy + fy * ry + (b - cy - fy * ry) * 0.84) for a, b in q]
        P.DG(q, m, {pid}, tone=0.72)


WINGS = ("wings_bat", "wings_feather", "wings_insect", "wings_leaf", "wings_fairy", "wings_jet")


def wings(P, L, M, A, sides=(1, -1)):
    wk = next((k for k in WINGS if k in L.get("x", ())), None)
    if not wk:
        return
    wx, wy = A.get("wing", A.get("back", [(0, -20)])[0])
    s = A.get("ws", 1.0) * L.get("wsz", 1.0)
    m = M[L.get("wc", "c1")]
    mem = M[L.get("wm", "c2")]
    for side in sides:
        bias = FAR if side == 1 else 0.0
        with P.bone("wingR" if side == 1 else "wingL", wx, wy):
            if wk == "wings_bat":
                ox = (18 if side == 1 else -16) * s
                oy = 17 * s
                wr = (wx + ox * 0.36, wy - oy * 1.02)
                tips = [(wx + ox * 1.02, wy - oy * 0.80), (wx + ox * 0.98, wy - oy * 0.22), (wx + ox * 0.66, wy + oy * 0.18)]
                q = [(wx, wy + 1), wr, tips[0], (wx + ox * 0.80, wy - oy * 0.44), tips[1], (wx + ox * 0.66, wy - oy * 0.10), tips[2],
                     (wx + ox * 0.36, wy + oy * 0.06), (wx + ox * 0.06, wy + oy * 0.28)]
                pid = P.G(q, mem, bias=bias, tilt=(0.0, -0.2), round_=0.3)
                for tp in tips:
                    for a, b in ((0.0, 0.0),):
                        P.DL([(wr[0] + 0.5, wr[1] + 1), ((wr[0] + tp[0]) / 2 + ox * 0.03, (wr[1] + tp[1]) / 2 + 0.6), (tp[0], tp[1])], 0.5, None, {pid}, -0.45)
                P.T([(wx, wy, 1.3 * s), (wx + ox * 0.14, wy - oy * 0.55, 1.15 * s), (wr[0], wr[1], 0.95 * s)], m, smooth=5, bias=bias, line=False)
                for tp in tips:
                    P.T([(wr[0], wr[1], 0.75), ((wr[0] + tp[0]) / 2 + ox * 0.03, (wr[1] + tp[1]) / 2 - 0.3, 0.6), (tp[0], tp[1], 0.42)], m, smooth=5,
                        bias=bias, line=False)
                spike(P, M["ivory"], wr[0], wr[1] + 0.3, 2.6 * s, -math.pi / 2 - 0.4 * side, width=0.5, bias=bias)
            elif wk == "wings_feather":
                ox = 17 * (A.get("wing_ox") or {1: 1.0, -1: -0.8})[side] * s
                oy = (18 if side == 1 else 20) * s
                sg = 1 if ox > 0 else -1
                span = math.hypot(ox * 0.95, oy * 0.62)
                wr = (wx + ox * 0.34, wy - oy * 0.84)
                fold = P.pose.get("fold", 0.0)
                n = 8
                for i in range(n):          # flight feathers, outermost first
                    f = i / (n - 1)
                    bx, by = wr[0] + (wx + ox * 0.16 - wr[0]) * f, wr[1] + (wy - oy * 0.02 - wr[1]) * f * 0.86
                    a = -0.72 + f * 1.42 + fold * (0.7 - f)
                    ln = span * (0.98 - 0.40 * f + 0.10 * math.sin(f * math.pi))
                    feather(P, mem, bx, by, ln, a if sg > 0 else math.pi - a, width=0.25, bias=bias - 0.06 * (i % 2))
                for i in range(6):          # coverts
                    f = i / 5.0
                    bx, by = wr[0] + (wx + ox * 0.10 - wr[0]) * f, wr[1] + (wy - wr[1]) * f * 0.88
                    a = -0.62 + f * 1.30 + fold * (0.5 - f)
                    feather(P, m, bx, by, span * (0.56 - 0.12 * f), a if sg > 0 else math.pi - a, width=0.36, bias=bias + 0.03 * (i % 2))
                q = [(wx - ox * 0.06, wy + oy * 0.10), (wx - ox * 0.06, wy - oy * 0.22), (wx + ox * 0.08, wy - oy * 0.58), (wx + ox * 0.24, wy - oy * 0.90),
                     (wx + ox * 0.42, wy - oy * 0.96), (wx + ox * 0.50, wy - oy * 0.78), (wx + ox * 0.36, wy - oy * 0.46), (wx + ox * 0.26, wy - oy * 0.16),
                     (wx + ox * 0.22, wy + oy * 0.10)]
                P.G(spline(q, 4, closed=True), m, bias=bias + 0.06, tilt=(-0.1, -0.15), round_=0.9)
            elif wk == "wings_insect":
                ox = 12 * s if side == 1 else -10 * s
                for (dx, dy, rx, ry, rt, bb) in ((0.75, -2, 3.5, 6, 1.0, 0.1), (0.55, -8, 4.5, 9, 0.55, 0.2)):
                    pid = P.E(wx + ox * dx, wy + dy * s, rx * s, ry * s, M["glass"], rot=rt * side, bias=bias + bb, puff=0.5)
                    P.DL([(wx + ox * 0.08, wy), (wx + ox * dx * 1.35, wy + dy * 1.7 * s)], 0.22, M[L.get("wm", "c2")], {pid}, 0.0)
                    for k in (0.4, 0.62, 0.84):
                        cx_, cy_ = wx + ox * dx * 1.3 * k, wy + dy * 1.65 * s * k
                        P.DL([(cx_, cy_), (cx_ + ox * 0.22, cy_ + 2.0 * s)], 0.14, M[L.get("wm", "c2")], {pid}, 0.0)
            elif wk == "wings_leaf":
                leaf(P, M[L.get("wc", "c2")], wx, wy, 15 * s, -math.pi / 2 - 0.55 * side - (0.1 if side == 1 else 0), width=0.36, bias=bias)
            elif wk == "wings_fairy":
                ox = 9 * s if side == 1 else -8 * s
                P.E(wx + ox, wy - 6 * s, 4.5 * s, 6.5 * s, M["glass"], rot=0.6 * side, bias=bias + 0.15, puff=0.5)
                P.E(wx + ox * 0.8, wy + 1 * s, 3.2 * s, 4.0 * s, M["glass"], rot=1.2 * side, bias=bias + 0.1, puff=0.5)
            else:
                ox = 12 * s if side == 1 else -10 * s
                P.G([(wx, wy - 2 * s), (wx + ox, wy - 9 * s), (wx + ox * 1.05, wy - 6 * s), (wx + ox * 0.3, wy + 3 * s)], m, bias=bias, tilt=(0.0, -0.3))


# ---------------------------------------------------------------------------
# around the head
def prehead(P, L, M, A):
    x = L.get("x", ())
    hx, hy, hr = A["head"]
    t = P.t * 2 * math.pi
    if "mane" in x:
        m = M[L.get("mc", "c2")]
        hot = L.get("mc") is None and "FIRE" in A.get("types", ()) and False
        for k, (a, r) in enumerate(((2.2, 0.52), (0.9, 0.62), (0.1, 0.70), (-0.75, 0.70), (-1.6, 0.66), (-2.4, 0.58))):
            sway = 0.03 * math.sin(t + k)
            P.E(hx + math.cos(a + sway) * hr * 0.92 + hr * 0.28, hy + math.sin(a + sway) * hr * 0.88 + hr * 0.16, hr * r, hr * r * 0.95, m, join=k > 0,
                bias=-0.05, tuft=0.34, teeth=9, tphase=k * 0.37)
    if "horsemane" in x:                # hair along the neck, blowing back
        m = M[L.get("mc", "c3")]
        px_, py_ = A.get("hp", (hx + hr, hy + hr))
        for k in range(6):
            f = k / 5.0
            ax_, ay_ = hx + hr * 0.25 + (px_ - hx + hr * 0.55) * f, hy - hr * 0.85 + (py_ - hy + hr * 0.75) * f
            P.wave = (hr * 0.16, t + k * 0.8)
            P.T([(ax_, ay_, hr * 0.30), (ax_ + hr * 0.75, ay_ + hr * 0.10, hr * 0.27), (ax_ + hr * 1.35, ay_ + hr * 0.42, hr * 0.17), (ax_ + hr * 1.75, ay_ + hr * 0.40, hr * 0.04)], m, smooth=5, join=k > 0,
                bias=-0.03 * k)
            P.wave = None
    if "petalmane" in x or "leafmane" in x:
        lf = "leafmane" in x
        for k in range(11):
            a = 2.55 - k * 0.42
            rr = 0.80 + 0.10 * (k % 2)
            leaf(P, M[("c3", "c2")[k % 2 if lf else 0]], hx + math.cos(a) * hr * rr + hr * 0.26, hy + math.sin(a) * hr * rr + hr * 0.22, hr * (0.80 if k % 2 else 0.98), a + 0.04 * math.sin(t + k),
                 width=0.50 if not lf else 0.42, bias=-0.06 * (k % 2))
    if "collar" in x:
        m = M[L.get("mc", "c2")]
        for k, a in enumerate((0.3, 0.8, 1.35, 1.9, 2.4)):
            P.E(hx + math.cos(a) * hr * 0.8 + hr * 0.2, hy + math.sin(a) * hr * 0.75 + hr * 0.2, hr * 0.42, hr * 0.38, m, join=k > 0, tuft=0.30, teeth=8,
                tphase=k * 0.4)
    if "mohawk" in x:
        m = M[L.get("mc", "c3")]
        for k, a in enumerate((-2.2, -1.75, -1.3, -0.85)):
            spike(P, m, hx + math.cos(a) * hr * 0.8, hy + math.sin(a) * hr * 0.8, hr * 0.75, a - 0.3, width=0.7)
    if "hair" in x:
        m = M[L.get("mc", "c2")]
        P.E(hx + hr * 0.1, hy - hr * 0.25, hr * 1.12, hr * 0.92, m)
        P.E(hx + hr * 0.75, hy + hr * 0.4, hr * 0.5, hr * 0.8, m, join=True)
    if "petals" in x:
        m = M[L.get("pc", "c3")]
        for ring, (n, r0, ln) in enumerate(((9, 0.62, 1.05), (8, 0.55, 0.82))):
            for k in range(n):
                a = k * 2 * math.pi / n + 0.2 + ring * 0.35 + 0.02 * math.sin(t + k)
                leaf(P, m, hx + math.cos(a) * hr * r0, hy + math.sin(a) * hr * r0, hr * ln, a, width=0.42, bias=(-0.12 if a < 1.4 else 0.0) + 0.10 * ring)
    if "crest" in x:
        m = M[L.get("cc", "c3")]
        for k, (a, ln) in enumerate(((-1.95, 0.9), (-1.7, 1.25), (-1.35, 1.6), (-0.95, 1.25))):
            feather(P, m, hx + math.cos(a) * hr * 0.70, hy + math.sin(a) * hr * 0.70, hr * ln, a + 0.80 + 0.04 * math.sin(t + k), width=0.32)
    if "flame_head" in x:
        flame(P, M, hx + hr * 0.2, hy - hr * 0.45, hr * 1.55)
    if "leaf_crown" in x:
        for k, a in enumerate((-2.0, -1.4, -0.9)):
            leaf(P, M[L.get("lc", "c2")], hx + math.cos(a) * hr * 0.85, hy + math.sin(a) * hr * 0.85, hr * 0.95, a - 0.1, width=0.4)
    ears(P, L, M, A)
    horns(P, L, M, A)


def head_features(P, L, M, A):
    x = L.get("x", ())
    hx, hy, hr = A["head"]
    turn = A.get("turn", 0.3)
    hp = A["pid"].get("head")
    fcx = hx - hr * 0.40 * turn
    if "mask" in A["pat"]:
        P.DE(fcx, hy - hr * 0.05, hr * 0.92, hr * 0.36, M[L.get("mk", "dark")], {hp})
    if "face" in A["pat"]:
        P.DE(fcx, hy + hr * 0.55, hr * 0.72, hr * 0.5, M["c2"], {hp})
    if "blaze" in A["pat"]:
        P.DG([(fcx - hr * 0.18, hy - hr), (fcx + hr * 0.18, hy - hr), (fcx + hr * 0.1, hy - hr * 0.1), (fcx - hr * 0.1, hy - hr * 0.1)], M["c2"], {hp})
    if "cheeks" in x:
        for k in (-1, 1):
            P.DE(fcx + k * hr * 0.62, hy + hr * 0.32, hr * 0.20, hr * 0.18, M[L.get("ckc", "c3")], {hp}, rag=0.0)
    if "gem" in x:
        g = M[L.get("gc", "c3")]
        cy = hy - hr * 0.55
        pid = P.G([(fcx, cy - hr * 0.25), (fcx + hr * 0.2, cy), (fcx, cy + hr * 0.25), (fcx - hr * 0.2, cy)], g, tilt=(-0.4, -0.4), bevel=False)
        P.DG([(fcx, cy - hr * 0.25), (fcx + hr * 0.2, cy), (fcx, cy + hr * 0.25)], None, {pid}, tone=-0.55)


def top(P, L, M, A, sp):
    """Drawn last: things in front of the head."""
    x = L.get("x", ())
    hx, hy, hr = A["head"]
    turn = A.get("turn", 0.3)
    fcx = hx - hr * 0.40 * turn
    t = P.t * 2 * math.pi
    ears(P, L, M, A, front=True)
    horns(P, L, M, A, front=True)
    if "leaf_head" in x:
        P.C(hx + hr * 0.05, hy - hr * 0.85, hx + hr * 0.15, hy - hr * 1.25, hr * 0.12, hr * 0.1, M["leafd"])
        leaf(P, M[L.get("lc", "c2")], hx + hr * 0.1, hy - hr * 1.15, hr * 0.85, -2.6 + 0.08 * math.sin(t), width=0.46, bias=-0.15)
        leaf(P, M[L.get("lc", "c2")], hx + hr * 0.15, hy - hr * 1.2, hr * 1.15, -0.65 + 0.08 * math.sin(t + 0.6), width=0.46)
    if "sprout" in x:
        P.C(hx, hy - hr * 0.9, hx + hr * 0.05, hy - hr * 1.35, hr * 0.09, hr * 0.08, M["leafd"])
        leaf(P, M["leaf"], hx, hy - hr * 1.3, hr * 0.66, -2.7 + 0.10 * math.sin(t), width=0.48, bias=-0.15)
        leaf(P, M["leaf"], hx + hr * 0.05, hy - hr * 1.3, hr * 0.78, -0.5 + 0.10 * math.sin(t + 0.8), width=0.48)
    if "flower" in x:
        cx_, cy_ = hx + hr * 0.45, hy - hr * 0.8
        for k in range(5):
            a = k * 2 * math.pi / 5 - math.pi / 2
            P.E(cx_ + math.cos(a) * hr * 0.32, cy_ + math.sin(a) * hr * 0.32, hr * 0.27, hr * 0.21, M[L.get("pc", "c3")], rot=a, join=False)
        P.E(cx_, cy_, hr * 0.17, hr * 0.17, M["gold"])
    if "crown" in x:
        cw = hr * 0.58
        cx, cy = fcx + hr * 0.1, hy - hr * 0.90
        q = [(cx - cw, cy + 1), (cx - cw * 1.08, cy - hr * 0.55), (cx - cw * 0.5, cy - hr * 0.20), (cx, cy - hr * 0.68), (cx + cw * 0.5, cy - hr * 0.20),
             (cx + cw * 1.08, cy - hr * 0.55), (cx + cw, cy + 1)]
        pid = P.G(q, M["gold"], tilt=(-0.2, -0.3), round_=0.35)
        P.DL([(cx - cw, cy + 0.2), (cx + cw, cy + 0.2)], 0.14, None, {pid}, -0.6)
        for px_, py_ in ((cx - cw * 1.06, cy - hr * 0.55), (cx, cy - hr * 0.68), (cx + cw * 1.06, cy - hr * 0.55)):
            P.E(px_, py_, hr * 0.10, hr * 0.10, M["c3"])
        P.E(cx, cy + 0.2 - hr * 0.10, hr * 0.12, hr * 0.12, M["c3"], line=False)
    if "halo" in x:
        cx, cy = hx + hr * 0.1, hy - hr * 1.48 + hr * 0.05 * math.sin(t)
        n = 28
        for part, m in ((0, M["halo"]),):
            pts = []
            for i in range(n + 1):
                a = i * 2 * math.pi / n
                pts.append((cx + math.cos(a) * hr * 0.80, cy + math.sin(a) * hr * 0.24, hr * 0.075))
            P.T(pts, m)
    if "antenna" in x:
        for k, side in enumerate((-1, 1)):
            bx, by = hx + side * hr * 0.35 + turn * hr * 0.1, hy - hr * 0.85
            sw = 0.10 * hr * math.sin(t + k)
            tx, ty = bx + side * hr * 0.5 + sw, by - hr * 0.95
            P.T([(bx, by, 0.72), ((bx + tx) / 2 - side * 0.3, (by + ty) / 2, 0.6), (tx, ty, 0.5)], M["dark"], smooth=5, bias=FAR * 0.5 if side > 0 else 0)
            P.E(tx, ty, hr * 0.21, hr * 0.21, M[L.get("ac", "c3")])
    if "antennae" in x:
        for k, side in enumerate((-1, 1)):
            bx, by = hx + side * hr * 0.3 + turn * hr * 0.1, hy - hr * 0.8
            sw = 0.10 * hr * math.sin(t + k)
            P.T([(bx, by, 0.72), (bx + side * hr * 0.25, by - hr * 0.7, 0.6), (bx + side * hr * 0.75 + sw, by - hr * 1.05, 0.55),
                 (bx + side * hr * 1.0 + sw, by - hr * 0.85, 0.7)], M["dark"], smooth=5)
    if "tusks" in x:
        for k in (-1, 1):
            spike(P, M["ivory"], fcx + k * hr * 0.32, hy + hr * 0.55, hr * 0.72, math.pi / 2 + k * 0.05, width=0.42, bend=-0.3 * k)
    if "whiskers" in x:
        c = sp.ink("whisk", (236, 232, 224))
        for k in (-1, 1):
            for j, a in enumerate((-0.18, 0.12)):
                x0, y0 = fcx + k * hr * 0.50, hy + hr * (0.34 + 0.13 * j)
                a2 = a + 0.05 * math.sin(t + j)
                sp.iline([P.px(x0, y0), P.px(x0 + k * hr * 0.62, y0 + a2 * hr)], 1.0, c)
    if "headband" in x:
        hp = A["pid"].get("head")
        bm = M[L.get("bc", "c3")]
        P.DC(hx - hr * 1.0, hy - hr * 0.42, hx + hr, hy - hr * 0.5, hr * 0.15, bm, {hp})
        for dy, ph in ((0.0, 0.0), (0.18, 1.0)):
            P.wave = (hr * 0.14, t + ph)
            P.T([(hx + hr * 0.95, hy - hr * 0.45, 0.9), (hx + hr * 1.4, hy + hr * (-0.25 + dy), 0.8), (hx + hr * 1.75, hy + hr * (-0.05 + dy), 0.7),
                 (hx + hr * 2.05, hy + hr * (0.12 + dy * 1.4), 0.5)], bm, smooth=5)
            P.wave = None
    if "bow" in x:
        bx, by = hx + hr * 0.55, hy - hr * 0.8
        for s in (-1, 1):
            P.G([(bx, by), (bx + s * hr * 0.48, by - hr * 0.35), (bx + s * hr * 0.42, by), (bx + s * hr * 0.48, by + hr * 0.3)], M[L.get("bc", "c3")],
                bulge=0.08)
        P.E(bx, by, hr * 0.13, hr * 0.15, M[L.get("bc", "c3")])
    if "visor" in x:
        hp = A["pid"].get("head")
        P.DE(fcx, hy - hr * 0.05, hr * 0.85, hr * 0.3, M["visor"], {hp}, rag=0)
    if "notes" in x:                    # little floating notes
        c, c2_ = sp.ink("note", tuple(L.get("note", (255, 214, 96)))), sp.ink("noteK", (70, 46, 88))
        for k, (dx, dy) in enumerate(((-1.55, -0.55), (1.35, -1.25))):
            f = 0.5 + 0.5 * math.sin(t + k * 2.6)
            X, Y = P.px(hx + dx * hr, hy + dy * hr - f * 2.0)
            u = sp.S * 0.62
            for col, g in ((c2_, 1.0), (c, 0.0)):
                sp.iell(X, Y, u * 2.0 + g, u * 1.5 + g, col, -0.35)
                sp.iline([(X + u * 1.6, Y), (X + u * 1.6, Y - u * 5.2)], 1.6 + 2 * g, col)
                sp.iline([(X + u * 1.6, Y - u * 5.2), (X + u * 3.4, Y - u * 3.6)], 2.0 + 2 * g, col)
    if "sparkle" in x:
        g = A.get("bounds", (-20, -48, 20, -6))
        rgb = L.get("spark", (255, 236, 150))
        for k, (px_, py_) in enumerate(((g[0], g[1] + 7), (g[2], g[1] + 3), (g[2] + 1, g[3] - 6), (g[0] + 3, g[3] - 2))):
            f = 0.5 + 0.5 * math.sin(t + k * 1.7)
            X, Y = P.px(px_, py_)
            star4(sp, X, Y, (1.6 + 5.4 * f) * sp.S / 3, "spark", rgb)


def pattern_body(P, L, M, A):
    pat = A["pat"]
    bp = {A["pid"]["body"]} if A["pid"].get("body") else None
    if bp is None:
        return
    bx, by, rx, ry = A["body"]
    pm = M[L.get("pm", "c2")]
    if "belly" in pat and A.get("belly"):
        ex, ey, erx, ery = A["belly"]
        P.DE(ex, ey, erx, ery, pm, bp, tone=A.get("belly_tone"))
        if P.skin in ("scale", "bigscale", "skin") and A.get("belly_lines"):
            for k in range(-3, 4):
                P.DL([(ex - erx, ey + k * ery * 0.28), (ex, ey + k * ery * 0.28 + 0.4), (ex + erx, ey + k * ery * 0.28)], 0.12, None, bp, -0.35)
    if "chest" in pat:
        P.DE(bx - rx * 0.62, by + ry * 0.05, rx * 0.42, ry * 0.75, pm, bp)
    if "stripes" in pat:
        for k in range(4):
            cx = bx - rx * 0.30 + k * rx * 0.32
            P.DG([(cx - 1.0, by - ry - 1), (cx + 1.5, by - ry - 1), (cx + 1.2, by - ry * 0.35), (cx + 0.2, by + ry * 0.22), (cx - 0.2, by - ry * 0.3)], pm, bp)
    if "spots" in pat:
        for (fx, fy, fr) in ((-0.35, -0.45, 0.16), (0.12, -0.6, 0.18), (0.52, -0.3, 0.15), (0.1, -0.05, 0.12), (-0.6, 0.0, 0.11), (0.38, 0.12, 0.09),
                             (-0.12, -0.78, 0.09), (0.72, -0.02, 0.08)):
            P.DE(bx + fx * rx, by + fy * ry, max(0.7, fr * rx), max(0.6, fr * rx * 0.85), pm, bp, rag=0.1)
    if "saddle" in pat:
        P.DE(bx + rx * 0.15, by - ry * 0.75, rx * 0.55, ry * 0.45, pm, bp)
    if "bands" in pat:
        for k in range(4):
            P.DE(bx - rx * 0.6 + k * rx * 0.42, by, rx * 0.11, ry * 1.1, pm, bp, rag=0.05)
    if "rings" in pat and L.get("tail") != "fluffy":
        for k in range(3):
            P.DE(bx, by - ry * 0.5 + k * ry * 0.5, rx * 1.1, ry * 0.1, pm, bp, rag=0.0)
